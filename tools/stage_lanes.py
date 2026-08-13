"""
PRISMFALL A-7 ステップ2 — レーングラフ（HANDOFF §6.1）

**bpy に依存しない**。Blender 内（stage_build.py）からも、Blender 抜きの検証からも
同じコードを読む＝レーンの形の**単一真実源**。

■ なぜレーンを先に引くのか（§6.0・再検討しない）
    旧: クラスタを散らす → 「隙間」がレーンになる       → 直線性を制御できない
    新: レーンを先に曲線で引く → 「レーン以外」を埋める → 直線性を設計で決められる
  実験済み: 障害物を 203→253 に増やしても最長見通しは 80.5 m までしか下がらなかった。
  MIN_GAP 2.40 のレーンは定義上どこにでも空くので、**増やす方向では効かない**。

■ 主レーン（放射・4本）— 直線ではなく螺旋
    r(t) = R_CORE + (R_OUTER - R_CORE) * t        t in [0, 1]
    th(t) = th0 + SWIRL * t                       SWIRL の符号は隣接レーンで交互(+,-,+,-)
  t=0→1 で 31° ねじれるので**接線方向が連続的に変わり、レーンに沿った長い直線が取れない**。
  符号を交互にすることで**レーン間の隙間も直線化しない**。

■ 連絡レーン（リング方向）— 🔴 途切れさせる / v0.9.3 で方位の決め方を改訂
  全周がつながる環状レーンを作らない（環状レーンが 90 m 直線の主因だった）ので、
  弧は 6 本だけ置く。
  🔴 **端点を固定角度で書かない。螺旋がそのリングを横切る方位から算出する。**
     旧仕様（r=29 に [0-60][120-180][240-300] 等の固定角）では、螺旋の交差方位
     （SWIRL から一意に決まる）と噛み合わず、6本中2本がどの螺旋にも触れない
     **孤立した島**になった。実測: レーンが**島5つ**に割れ、**258 m² が到達不能**。
     → 弧は「隣接する2本の螺旋を結ぶ」形で定義し、全弧が必ず橋渡しになるようにした。

■ 距離判定について（§6.2「解析的に計算する」）
  レーンをラスタ化して数えるのではなく、**点と線分の最短距離を厳密に**計算する。
  曲線は折れ線に分割するが、分割は**サジッタ（弦の最大ふくらみ）が SAGITTA_MAX 以下**に
  なる細かさで行い、その誤差上限を `lane_field().sagitta_max` として報告できるようにする。
  誤差はグリッド 0.25 m / MARGIN 0.35 に対して桁違いに小さいので、判定は実質厳密。
"""

import math

# --- レーンの形（HANDOFF §6.1 の確定値） ----------------------------------- #
R_CORE = 14.0          # 中核の縁。主レーンはここから始まる
R_OUTER = 50.0         # 外周（= ARENA_R）
SWIRL = 0.75           # rad ≈ 43.0°（v0.9.5 で 0.55→0.75・Ric 許容上限）
N_SPIRAL = 4           # 主レーン本数（90° 間隔）
# SWIRL の符号配列（v0.9.5 / Ric 裁定 2026-08-13）。
#   🔴 旧 (+,-,+,-) は「隣接で交互」だが、**対向ペア(0-2 / 1-3)が同符号**になるため
#      交差方位の差が**どの半径でも厳密に 180°**になり、中核を貫く直線が両方の門を抜けた。
#   (+,-,-,+) にすると対向ペアの符号が逆になり、方位差が 180° から 2s ぶん外れる
#      （s = SWIRL * t * 180/pi、t=(r-R_CORE)/(R_OUTER-R_CORE)）。
SWIRL_SIGNS = (+1.0, -1.0, -1.0, +1.0)

LANE_W = 2.40          # レーン幅。SWEEP_WORST 2.1476 に 11.7% の余裕
MARGIN = 0.35          # レーン側の安全余裕。判定グリッド対角 0.354 以上を取る
GRID = 0.25            # 占有グリッド。0.5 では粗すぎて実効幅が 2.40 を割る（Ric 指摘）

# 連絡レーン（v0.9.3 改訂 / Ric 承認 2026-08-13）
#   🔴 旧仕様は「固定角度で置く」だった（r=29 に [0-60][120-180][240-300] 等）。
#      しかし螺旋がそのリングを横切る方位は SWIRL から一意に決まるため**噛み合わず**、
#      6本中2本がどの螺旋にも触れない**孤立した島**になった（実測: 島5つ / 到達不能 258 m²）。
#      → 弧は固定角度をやめ、**螺旋の交差点どうしを結ぶ**ように定義し直す。
#   ARC_LINKS = (半径, 始点となる主レーン, 終点となる主レーン)
#      端点の方位は `spiral_theta_at()` で**算出**する。角度をハードコードしない＝
#      SWIRL や半径を変えても弧が自動で追随する（噛み合わせが壊れない）。
ARC_LINKS = [
    (29.0, 0, 1),   # 隣接どうしを結ぶ
    (29.0, 2, 3),
    (46.0, 0, 1),
    (46.0, 2, 3),
    (29.0, 1, 2),   # 横移動を成立させる橋渡し（残りの隙間を埋める）
    (46.0, 3, 0),   # 0° をまたぐ
]

SAGITTA_MAX = 0.004    # 折れ線近似の許容ふくらみ(m)。GRID/MARGIN に対し桁違いに小さくする


def _seg_count(length, radius):
    """サジッタが SAGITTA_MAX 以下になる分割数。sagitta ≈ L^2 / (8R)。"""
    if radius <= 0:
        return 2
    l_max = math.sqrt(8.0 * radius * SAGITTA_MAX)
    return max(2, int(math.ceil(length / l_max)))


def spiral_points(index, n=None):
    """主レーン index (0..3) の中心線。符号は隣接で交互。"""
    th0 = index * (2.0 * math.pi / N_SPIRAL)
    sign = SWIRL_SIGNS[index % len(SWIRL_SIGNS)]
    dr = R_OUTER - R_CORE
    # 弧長 ≈ ∫ sqrt(dr^2 + (r*SWIRL)^2) dt を粗く見積もって分割数を決める
    approx_len = math.hypot(dr, R_OUTER * SWIRL)
    if n is None:
        n = _seg_count(approx_len, R_CORE)      # 最小曲率半径側で安全に取る
    pts = []
    for i in range(n + 1):
        t = i / n
        r = R_CORE + dr * t
        th = th0 + sign * SWIRL * t
        pts.append((r * math.cos(th), r * math.sin(th)))
    return pts


def spiral_theta_at(index, radius):
    """主レーン index が半径 radius を横切る方位[rad]。**弧の端点はここから算出する。**

    r(t) = R_CORE + (R_OUTER - R_CORE)*t を t について解いて th(t) に入れるだけ。
    角度を書き下さないので、SWIRL や半径を変えても弧が自動で追随する。
    """
    t = (radius - R_CORE) / (R_OUTER - R_CORE)
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    sign = SWIRL_SIGNS[index % len(SWIRL_SIGNS)]
    return index * (2.0 * math.pi / N_SPIRAL) + sign * SWIRL * t


def arc_points(radius, a0, a1, n=None):
    """連絡レーン（円弧セグメント）の中心線。a0/a1 は rad。

    a0 → a1 は**前方向（反時計回り）**に回る。0° をまたぐ弧もこれで自然に繋がる。
    """
    da = (a1 - a0) % (2.0 * math.pi)
    if n is None:
        n = _seg_count(da * radius, radius)
    return [(radius * math.cos(a0 + da * i / n),
             radius * math.sin(a0 + da * i / n)) for i in range(n + 1)]


def lane_polylines():
    """レーン中心線の一覧。[{name, kind, pts}] を返す（描画・検査で共用）。"""
    out = []
    for i in range(N_SPIRAL):
        out.append({"name": "spiral%d" % i, "kind": "spiral", "pts": spiral_points(i)})
    for radius, ia, ib in ARC_LINKS:
        a0, a1 = spiral_theta_at(ia, radius), spiral_theta_at(ib, radius)
        out.append({"name": "arc%.0f_s%d-s%d" % (radius, ia, ib), "kind": "arc",
                    "links": (ia, ib), "radius": radius,
                    "span_deg": round(math.degrees((a1 - a0) % (2.0 * math.pi)), 2),
                    "pts": arc_points(radius, a0, a1)})
    return out


# --- 距離場（点 → 最寄りレーン中心線の距離を厳密に） ------------------------ #

class LaneField:
    """レーン中心線までの最短距離を返す。線分バケット索引で高速化してある。

    `dist(x, y)` は**点と線分の厳密な最短距離**（折れ線化の誤差 <= sagitta_max）。
    `is_lane(x, y)` が「そのセルはレーン側＝障害物を置かない」の唯一の判定。
    """

    def __init__(self, polylines=None, bucket=2.0):
        self.polylines = polylines if polylines is not None else lane_polylines()
        self.bucket = bucket
        self.sagitta_max = SAGITTA_MAX
        self.lane_half = LANE_W / 2.0
        self.keep_out = self.lane_half + MARGIN        # ここより近い所には置かない
        self.segs = []
        for pl in self.polylines:
            pts = pl["pts"]
            for a, b in zip(pts, pts[1:]):
                self.segs.append((a[0], a[1], b[0], b[1]))
        self._index = {}
        for si, (x0, y0, x1, y1) in enumerate(self.segs):
            gx0, gx1 = sorted((int(math.floor(x0 / bucket)), int(math.floor(x1 / bucket))))
            gy0, gy1 = sorted((int(math.floor(y0 / bucket)), int(math.floor(y1 / bucket))))
            for gx in range(gx0, gx1 + 1):
                for gy in range(gy0, gy1 + 1):
                    self._index.setdefault((gx, gy), []).append(si)

    @staticmethod
    def _pt_seg(px, py, x0, y0, x1, y1):
        dx, dy = x1 - x0, y1 - y0
        d2 = dx * dx + dy * dy
        if d2 <= 1e-18:
            return math.hypot(px - x0, py - y0)
        t = ((px - x0) * dx + (py - y0) * dy) / d2
        t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
        return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))

    def dist(self, px, py, cap=None):
        """最寄りレーン中心線までの距離。cap を超えることが確定したら cap を返す（枝刈り）。"""
        b = self.bucket
        gx, gy = int(math.floor(px / b)), int(math.floor(py / b))
        best = float("inf")
        rings = 1 if cap is None else max(1, int(math.ceil(cap / b)) + 1)
        seen = set()
        for rx in range(-rings, rings + 1):
            for ry in range(-rings, rings + 1):
                for si in self._index.get((gx + rx, gy + ry), ()):
                    if si in seen:
                        continue
                    seen.add(si)
                    d = self._pt_seg(px, py, *self.segs[si])
                    if d < best:
                        best = d
        if best == float("inf"):
            # 近傍バケットに線分が無い＝十分遠い。全探索せずに全線分から求める（稀）
            for s in self.segs:
                d = self._pt_seg(px, py, *s)
                if d < best:
                    best = d
        return best

    def is_lane(self, px, py):
        """レーン側か（＝障害物を置いてはいけないか）。"""
        return self.dist(px, py, cap=self.keep_out * 1.5) <= self.keep_out


def lane_field():
    return LaneField()


# --- レーングラフそのものの検査（充填前に方式を確かめる） ------------------- #

def lane_cells(field=None, arena_r=R_OUTER, grid=GRID):
    """レーン側セルの集合を 0.25 m グリッドで作る。返り値は set[(ix, iy)]。"""
    field = field or lane_field()
    n = int(math.ceil(arena_r / grid))
    cells = set()
    for ix in range(-n, n + 1):
        x = (ix + 0.5) * grid
        for iy in range(-n, n + 1):
            y = (iy + 0.5) * grid
            if math.hypot(x, y) > arena_r:
                continue
            if field.is_lane(x, y):
                cells.add((ix, iy))
    return cells


def connectivity(cells, grid=GRID, core_r=R_CORE, arena_r=R_OUTER):
    """中核 ↔ 外周が**レーンのみで**到達可能か（4近傍の連結成分で判定）。

    中核の縁（r <= core_r + 1）に触れるレーンセルから塗り広げ、
    外周（r >= arena_r - 2）に到達できれば連結。**袋小路は I-2 違反で見通しより重い**。
    """
    def rr(c):
        return math.hypot((c[0] + 0.5) * grid, (c[1] + 0.5) * grid)

    starts = [c for c in cells if rr(c) <= core_r + 1.0]
    goals = set(c for c in cells if rr(c) >= arena_r - 2.0)
    seen, stack = set(starts), list(starts)
    while stack:
        ix, iy = stack.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (ix + dx, iy + dy)
            if c in cells and c not in seen:
                seen.add(c)
                stack.append(c)
    # レーン全体が何個の島に割れているかも見る（孤立した弧＝入れないポケット）
    comps, unseen = [], set(cells)
    while unseen:
        s = unseen.pop()
        comp, st = {s}, [s]
        while st:
            ix, iy = st.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (ix + dx, iy + dy)
                if c in unseen:
                    unseen.discard(c)
                    comp.add(c)
                    st.append(c)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    reached = seen & goals
    return {
        "core_to_outer": bool(reached),
        "start_cells": len(starts),
        "goal_cells": len(goals),
        "reached_goal_cells": len(reached),
        "reachable_cells": len(seen),
        "lane_cells": len(cells),
        "components": len(comps),
        "component_sizes": [len(c) for c in comps[:8]],
    }


def measure_lane_width(field=None, samples=400):
    """レーンの実効幅を**実測**する（仮定しない / §6.4 罠1）。

    中心線に沿って法線方向へ走査し、`is_lane` が真である帯の幅を測る。
    グリッド量子化の影響も含めた「実際に空く幅」を返す。
    """
    field = field or lane_field()
    step = GRID / 2.0
    widths = []
    for pl in field.polylines:
        pts = pl["pts"]
        idxs = range(0, len(pts) - 1, max(1, (len(pts) - 1) // samples))
        for i in idxs:
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L <= 1e-9:
                continue
            nx, ny = -dy / L, dx / L                       # 法線
            cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
            w = 0.0
            for sgn in (1.0, -1.0):
                d = step
                while d < LANE_W * 3:
                    if not field.is_lane(cx + nx * sgn * d, cy + ny * sgn * d):
                        break
                    d += step
                w += d - step
            widths.append({"lane": pl["name"], "at": (round(cx, 2), round(cy, 2)), "w": w})
    ws = [w["w"] for w in widths]
    worst = min(widths, key=lambda r: r["w"]) if widths else None
    return {
        "min_m": round(min(ws), 4) if ws else None,
        "mean_m": round(sum(ws) / len(ws), 4) if ws else None,
        "samples": len(ws),
        "worst_at": worst["at"] if worst else None,
        "worst_lane": worst["lane"] if worst else None,
    }


def lane_junctions(field=None):
    """各連絡弧が**2本の螺旋を実際に橋渡しできているか**を実測する。

    セルが溶けあう条件は「中心線の距離 <= 2*keep_out」（両側の保護帯が重なる）。
    v0.9.3 改訂前は最寄り1本しか見ておらず、**橋渡しになっていない弧**（片側だけに
    触れるスパー / どちらにも触れない孤立）を見逃した。両端それぞれで測る。
    """
    field = field or lane_field()
    pls = field.polylines
    spirals = {p["name"]: p for p in pls if p["kind"] == "spiral"}
    touch = 2.0 * field.keep_out
    out = []
    for a in pls:
        if a["kind"] != "arc":
            continue
        gaps = {}
        for nm, b in spirals.items():
            gaps[nm] = min(LaneField._pt_seg(p[0], p[1], q0[0], q0[1], q1[0], q1[1])
                           for p in a["pts"][::2] for q0, q1 in zip(b["pts"], b["pts"][1:]))
        ia, ib = a["links"]
        ga, gb = gaps["spiral%d" % ia], gaps["spiral%d" % ib]
        out.append({"arc": a["name"], "span_deg": a["span_deg"],
                    "len_m": round(math.radians(a["span_deg"]) * a["radius"], 2),
                    "gap_a_m": round(ga, 3), "gap_b_m": round(gb, 3),
                    "bridges": bool(ga <= touch and gb <= touch),
                    "touching": sorted(n for n, g in gaps.items() if g <= touch)})
    return out


def to_svg(path, field=None, arena_r=R_OUTER):
    """レーングラフを SVG で描く（外部依存なし・充填前に方式を目で確かめるため）。"""
    field = field or lane_field()
    S, pad = 8.0, 20.0
    size = arena_r * 2 * S + pad * 2

    def px(x, y):
        return (pad + (x + arena_r) * S, pad + (arena_r - y) * S)

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" '
             'viewBox="0 0 %.0f %.0f"><rect width="100%%" height="100%%" fill="#0b0d14"/>' % (size, size, size, size)]
    rings = sorted(set(r for r, _a, _b in ARC_LINKS))
    for r, col in [(arena_r, "#3a4258"), (R_CORE, "#6b4ea8")] + [(r, "#232a3a") for r in rings]:
        cx, cy = px(0, 0)
        parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1"/>'
                     % (cx, cy, r * S, col))
    # レーン幅の帯（keep_out）を先に薄く、中心線を上に
    for pl in field.polylines:
        d = " ".join(("M %.1f %.1f" if i == 0 else "L %.1f %.1f") % px(*p) for i, p in enumerate(pl["pts"]))
        parts.append('<path d="%s" fill="none" stroke="#1e5f8f" stroke-opacity="0.45" '
                     'stroke-width="%.1f" stroke-linecap="round"/>' % (d, field.keep_out * 2 * S))
        parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.6"/>'
                     % (d, "#7fd4ff" if pl["kind"] == "spiral" else "#ffc46b"))
    parts.append('<text x="%.0f" y="%.0f" fill="#8fa0c0" font-family="monospace" font-size="13">'
                 'PRISMFALL lane graph — spirals x%d (swirl %.2frad, alternating) + arcs x%d / '
                 'lane %.2fm + margin %.2fm</text>'
                 % (pad, size - 6, N_SPIRAL, SWIRL, len(ARC_LINKS), LANE_W, MARGIN))
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(parts))
    return path
