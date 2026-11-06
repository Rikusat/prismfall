# -*- coding: utf-8 -*-
"""C-2N 既定案 N1「ハロー・ベイスン」（design_n1.md §1・§10・§11）を道具に写す。build() が c2n_kit.Board を返す。
   🔴 向き（追記 3）: 青 = 拠点 A = 南 6 時 / 赤 = 拠点 B = 北 0 時 / 太陽 = 西 9 時（sun_az 180）・仰角 32°。
   形 = 左右上下対称（南西の 1/4 + 軸の上を書き、sym で写す）。陣営の写し = B.team_mirror = "y"。
   N1 = 走れる面は全部 z 0（描画の z-fighting を避けるため 0.05〜0.12 の差だけ付ける）。高さは走れない物で出す。
   make("N2") = 別案（コア広場を −6m・8 本の口を坂）= design_alt.py から呼ぶ。make(..., giant=True) = 西の巨大構造を入れた 1 枚（Ric の裁定の候補）。

   🔴 直し 2（2026-11-07・design_n1.md §11）:
     規則 = 材の表は 1 つ（MATS = LOOK["mats"]）。描く値・発注のプロンプトの材の言葉・UE の値はこの表から導く（order_fix2.py が表から書く）。
     (1) 構造物（遮蔽・胸壁・口の柱・水道橋・橋脚・崖・炉座）= 淡い灰菫の石（暗い金属は細い縁取りだけ）
     (2) コアと結晶 = 体ごと内側から光る（描いた見え = 建てる物）。コアの色 = 菫（チームの青・赤から色相を離す）
     (3) 走れない所に結晶の群生（水道橋の上・口の柱の頭・衛星のまわり・空洞の下・外の空洞）= CRYSTALS に記録・規則を自分で検査
     (4) 遠景 = 切れ目のある峰の列（R1・R2）+ 雲海に浮かぶ距離の違う台地（滝つき）+ 縁の岩を減らし結晶を増やす
     (5) 外の水道橋の環 = 切れ目のある廃墟の弧（細い梁・高さが弧ごとに違う・結晶が覆う）= 道に見せない
     (6) 拠点の点光 = 使わない（チーム色は拠点の床と尖塔の発光で読ませる）
     (7)(8) 框 d2m・d3m・d6・d7 = fix2_cams.py（直し 1 の設計と共有）"""
import math
import os
import sys

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kit")
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c2n_kit as K  # noqa: E402
import fix2_cams as FX  # noqa: E402

G = K.G

# ---- 第 1 段の数（design_n1.md §1.2）----
# 側面の道（青の西）の円弧。🔴 批評 1 ラウンドの直し 2（2a）: 外へ 8m 膨らませた弧 → 内（中央レーン側）へ 4m 膨らませた弧。
#   拠点寄りの 40% でコアが画面の中（向きの差 27〜38°）に入る。外へ膨らませた弧では道のどこでも 47〜50° = 画角の外だった（R11）
#   内の縁 = 中心から遠い側（R + 7）。拠点側の端 = 角 21.19°・衛星側の端 = 38.53°
FC, FR, FA0, FA1 = (-335.83, -306.55), 350.10, 21.19, 38.53
FA_BASE, FA_SAT = 21.19, 38.53
FC_R0 = ((111.80, -49.57), 178.05, 192.62, 227.10)                 # 直す前（外へ 8m）の弧 = 記録
SPOKES = [(90, 24), (270, 24), (0, 16), (180, 16), (55, 14), (125, 14), (235, 14), (305, 14)]   # 口の向き・幅
HALO_ARCS = [(8.08, 47.65), (62.35, 78.98), (101.02, 117.65), (132.35, 171.92), (188.08, 227.65),
             (242.35, 258.98), (281.02, 297.65), (312.35, 351.92)]
# 陰の結晶列: 内へ膨らませた弧では空洞が狭く、置ける区間は弧の t 0.40〜0.60（衛星 0 → 拠点 1）= 2 群。
#   走行の框 d2 / d3（拠点から 15%）からコアへの線にかからない（結晶 −10.7° / −15.6° ± 5〜7° に対しコア −28.6°）
SHADE = [(-24.99, -121.79, 120.73), (-19.54, -131.28, 118.99)]
SHADE_R0 = [(-41.55, -114.55, 292.96), (-36.00, -126.34, 297.45), (-29.55, -137.65, 301.93), (-21.64, -149.23, 306.76)]
Z_TER = -14.0          # 空洞の下の段丘
Z_CLOUD = -60.0        # 雲海
TH = 1.5               # 土手道の床の厚み
ZONE_REACH = 86.0      # 制圧エリアの縁（r 20）+ 射程 66m = 射線の計器（§2.2）が届く半径

# ---- 直し 2 (5): 外の水道橋の環 = 切れ目のある廃墟の弧（南西の 1/4 の角度・sym xy で 4 つに写す）
#   切れ目 = 滝の角（195・225・255°）・拠点の円（270° ± 4.7° が r 209〜221 に重なる）・東西の軸（180° = サブ拠点から外を見る向き）
OUTER_R = 215.0
OUTER_SEGS = [(186.5, 192.0, 7.5), (198.0, 222.0, 4.5), (228.0, 252.0, 8.5), (258.0, 263.5, 5.5)]   # (角 0, 角 1, 梁の上の高さ z)

# ---- 直し 2 (4): 遠景
#   R1 / R2 = 切れ目のある峰の列（北西の 1/4 で作り xy で写す = 西 / 東の框が鏡像の景色を見る）。切れ目 = 南北の軸（90 = コアの真後ろが遠くまで開ける）+ 中の 2 か所。
#   東西の軸（180）は切らない = 西の峰（150〜210）が d6（東のサブ拠点 → 西）のコアの背に立つ（逆光の空だけを背にしない）。
#   格子の線が軸（90・180）の上にある（n_theta が 4 の倍数）ので、1/4 を写した継ぎ目は切れ目が無くても閉じる
R1_NOTCH = (90.0, 118.0, 150.0)
R1_SCALE = ((90.0, 118.0, 1.05), (118.0, 150.0, 1.60), (150.0, 180.0, 1.15))      # 峰ごとの高さの倍率（尾根の高さに変化）
R2_NOTCH = (90.0, 132.0)
R2_SCALE = ((90.0, 132.0, 1.35), (132.0, 180.0, 1.10))
R3_NOTCH = (90.0,)
R3_SCALE = ((90.0, 180.0, 1.0),)
#   雲海に浮かぶ台地（北西の 1/4・xy で 4 つ）: (方位°, 距離 m, 頂 z, 半径 m, 辺の数, 滝の本数)
MESAS = [(103.0, 640.0, 36.0, 70.0, 9, 1), (128.0, 980.0, 58.0, 115.0, 11, 2), (161.0, 520.0, 10.0, 52.0, 8, 1),
         (143.0, 1420.0, 92.0, 160.0, 12, 1), (112.0, 1250.0, 60.0, 95.0, 10, 0)]


def th(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def arcpt(r, a):
    return (FC[0] + r * math.cos(math.radians(a)), FC[1] + r * math.sin(math.radians(a)))


def _variants(sym):
    out = [(1, 1)]
    if sym in ("x", "xy"):
        out.append((-1, 1))
    if sym in ("y", "xy"):
        out.append((1, -1))
    if sym == "xy":
        out.append((-1, -1))
    return out


def mirror_mesh(B, mat, build_fn, sym):
    """build_fn(mesh) で 1 つ作り、sym の写しを頂点ごと鏡映して足す（形まで鏡像 = 光の公平の計器を濁さない）"""
    tmp = G.Mesh("tmp")
    build_fn(tmp)
    dst = B.M[mat]
    for sx, sy in _variants(sym):
        flip = (sx * sy) < 0
        for t in range(0, len(tmp.I), 3):
            a, b, c = (tmp.P[tmp.I[t + k]] for k in range(3))
            a2, b2, c2 = ((sx * p[0], sy * p[1], p[2]) for p in (a, b, c))
            if flip:
                dst.tri_flat(c2, b2, a2)
            else:
                dst.tri_flat(a2, b2, c2)


def arc_piers(B, name, cx, cy, r, a0, a1, spacing, w, T, z_top, z_bot, mat="PIER", sym=None):
    """環の弧の下の橋脚（弧に沿って spacing おき・半径の向きに長さ w）"""
    L = r * math.radians(a1 - a0)
    n = max(1, int(L // spacing))
    for k in range(n):
        a = a0 + (a1 - a0) * (k + 0.5) / n
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        B.box(name, x, y, w, T, z_top - z_bot, a, z_bot, mat, mirror=False, solid=False, sym=sym)


# ---------------------------------------------------------------- 直し 2 の形の道具（設計ファイルの中 = 計器は触らない）
def crystals(B, kind, x, y, z, n, h_lo, h_hi, spread, seed, tilt=28.0, rock=None, sym="xy"):
    """結晶の群生 1 つ（南西の 1/4 の位置で書き、sym で頂点ごと鏡映）。rock = (長さ, 厚さ, 向き°, z の下) = 下に崖の岩の台。
       B.crys に記録する（種類・位置・頂の高さ）= 規則の検査と発注の数"""
    top = [z]

    def one(m):
        top[0] = G.crystal_cluster(m, x, y, z, n, h_lo, h_hi, spread, G.Rng(seed), tilt)
    mirror_mesh(B, "CRYSTAL", one, sym)
    if rock:
        L, T, yaw, zb = rock[:4]
        solid = rock[4] if len(rock) > 4 else False      # 陰の結晶の台だけ直し 1 と同じく遮る物（走行の框の解析の証人）に数える
        B.box("shade_rock" if kind == "shade" else "crys_rock", x, y, L, T, z - zb, yaw, zb, "CLIFF", mirror=False, solid=solid, sym=sym)
    nsym = len(_variants(sym))
    B.crys.append({"kind": kind, "x": x, "y": y, "z": z, "top": top[0], "spread": spread, "n": n, "copies": nsym, "rock": bool(rock)})
    return top[0]


def far_massifs(B, name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed, mat, notches, scales, notch_in, notch_out):
    """遠景の山並みの輪を「切れ目のある峰の列」にする: ridge_ring2 を切れ目（notch_min 0 = 雲の下まで切る）付きで作り、
       北西の 1/4（x ≤ 0・y ≥ 0）だけ残して峰ごとに高さを掛け、xy で頂点ごと鏡映（軸の継ぎ目は切れ目の底 = 雲の下）"""
    m, info = G.ridge_ring2(name, r_in, r_out, base_z, peak_lo, peak_hi, n_theta, n_r, seed,
                            notch_axes=notches, notch_in=notch_in, notch_out=notch_out, notch_min=0.0)

    def scale_at(a):
        for a0, a1, s in scales:
            if a0 - 1e-6 <= a <= a1 + 1e-6:
                return s
        return 1.0

    def build(tmp):
        for t in range(0, len(m.I), 3):
            a, b, c = (m.P[m.I[t + k]] for k in range(3))
            cx, cy = (a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0
            if cx > 0.0 or cy < 0.0:
                continue
            ang = math.degrees(math.atan2(cy, cx))
            s = scale_at(ang)
            tmp.tri_flat(*[(p[0], p[1], base_z + (p[2] - base_z) * s) for p in (a, b, c)])
    mirror_mesh(B, mat, build, "xy")
    info["scales"] = [s for _, _, s in scales]
    return info


def mesa(B, mat, az, dist, z_top, rad, nside, seed, n_falls, z_bot=-80.0):
    """雲海に浮かぶ台地（崖の側面 + 平らに近い頂 + 盤面を向く側に滝）。北西の 1/4 の方位で書き xy で写す"""
    cx, cy = th(dist, az)
    rng = G.Rng(seed)
    angs = [2 * math.pi * (k + rng.r(-0.25, 0.25)) / nside for k in range(nside)]
    rads = [rad * rng.r(0.78, 1.12) for _ in range(nside)]
    zmid = z_bot + (z_top - z_bot) * rng.r(0.55, 0.75)

    def ring(z, k_r):
        return [(cx + r * k_r * math.cos(a), cy + r * k_r * math.sin(a), z) for a, r in zip(angs, rads)]

    def build(m):
        lo, mid, hi = ring(z_bot, 1.08), ring(zmid, 1.0), ring(z_top, 0.9)
        for A, Bb in ((lo, mid), (mid, hi)):
            for k in range(nside):
                k2 = (k + 1) % nside
                m.quad_flat(A[k], A[k2], Bb[k2], Bb[k])
        apex = (cx, cy, z_top + rad * 0.06)
        for k in range(nside):
            m.tri_flat(hi[k], hi[(k + 1) % nside], apex)
    mirror_mesh(B, mat, build, "xy")
    # 滝: 盤面（原点）を向く縁から雲海へ（2 本目は ±25° ずらす）
    a0 = math.degrees(math.atan2(-cy, -cx))
    for j in range(n_falls):
        a = a0 + (0.0 if j == 0 else 25.0 * (1 if j % 2 else -1))
        fx, fy = cx + rad * 0.9 * math.cos(math.radians(a)), cy + rad * 0.9 * math.sin(math.radians(a))
        B.waterfall(fx, fy, z_top - 1.0, Z_CLOUD, max(8.0, rad * 0.16), a + 90.0, sym="xy")
    B.far_items.append({"kind": "mesa", "az": az, "dist": dist, "z_top": z_top, "rad": rad, "falls": n_falls})


def outer_arcade(B, seed=71):
    """(5) 外の水道橋の環 = 廃墟の弧: 橋脚（3 × 3m）を 13m おきに立て、上に細い梁（幅 2.4m）を渡す。梁は所々で落ちている（道の上面を続けない）。
       弧ごとに高さが違い、橋脚の頭の所々に結晶が覆う。走れない（walk=False の面すら持たない = 箱だけ）"""
    rng = G.Rng(seed)
    info = {"piers": 0, "beams": 0, "beam_len": 0.0, "spans": 0}
    for (a0, a1, ztop) in OUTER_SEGS:
        L = OUTER_R * math.radians(a1 - a0)
        n = max(2, int(L // 13.0) + 1)
        angs = [a0 + (a1 - a0) * k / (n - 1) for k in range(n)]
        for k, a in enumerate(angs):
            x, y = th(OUTER_R, a)
            zt = ztop + rng.r(-0.6, 0.6)
            B.box("outer_pier", x, y, 3.0, 3.0, zt - (Z_TER - 0.5), a, Z_TER - 0.5, "PIER", mirror=False, solid=False, sym="xy")
            info["piers"] += 4
            if k < n - 1:
                info["spans"] += 4
            if k < n - 1 and rng.u() > 0.30:          # 梁 = 約 7 割だけ残る（落ちた区間が道に見せない）
                am = (a + angs[k + 1]) / 2.0
                xm, ym = th(OUTER_R, am)
                span = OUTER_R * math.radians(angs[k + 1] - a)
                B.box("outer_beam", xm, ym, span, 2.4, 1.4, am + 90.0, zt - 1.4, "PIER", mirror=False, solid=False, sym="xy")
                info["beams"] += 4
                info["beam_len"] += 4 * span
            if rng.u() < 0.45:                        # 結晶が覆う
                crystals(B, "outer_arcade", x, y, zt - 0.3, 5, 2.5, rng.r(5.0, 9.0), 1.8, seed * 13 + k + int(a * 7), tilt=34.0)
    info["arc_deg"] = 4 * sum(a1 - a0 for a0, a1, _ in OUTER_SEGS)
    info["top_area"] = info["beam_len"] * 2.4
    B.outer_info = info


def build_checks(B):
    """直し 2 の規則を自分で検査して印を出す（計器ではなく設計の規則）:
       ① 制圧エリアの射線が届く半径（r < 86m）で、走れる面より上（z > 0）へ出る結晶は構造物の上（2m 以上の高さ）の物だけ
       ② 結晶の群生の足元が走れる面に重ならない（ラスタで足元 + 広がり + 1m の円を見る）
       ③ 外側（西の道の西）の結晶の影が西の道に落ちないか（影の長さ = 高さ × 1.60・東へ）= 明るい道の仕組みを壊さない"""
    R = B._R
    res = R["res"]
    out = []
    bad = 0

    def walk_at(x, y):
        i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
        return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["top"][j, i] > -1e8

    for c in B.crys:
        for sx, sy in _variants("xy")[:c["copies"]]:
            x, y = sx * c["x"], sy * c["y"]
            r = math.hypot(x, y)
            on_struct = c["z"] >= 2.0
            if c["top"] > B.walk_low and r < ZONE_REACH and not on_struct:
                bad += 1
                out.append("🔴 ① %s (%.1f, %.1f) r %.1f・頂 z %.1f = 射線の届く半径で走れる面（最も低い所 z %.1f）より上" % (c["kind"], x, y, r, c["top"], B.walk_low))
            if c["z"] < 2.0:
                rr = c["spread"] + 1.0
                hit = any(walk_at(x + rr * math.cos(2 * math.pi * k / 12), y + rr * math.sin(2 * math.pi * k / 12)) for k in range(12)) or walk_at(x, y)
                if hit and c["kind"] == "shade":
                    out.append("  ② 参考: %s (%.1f, %.1f) の足元 + 広がり + 1m の円が走れる面に触れる（直し 1 から受け継いだ位置・動かしていない）" % (c["kind"], x, y))
                elif hit:
                    bad += 1
                    out.append("🔴 ② %s (%.1f, %.1f) の足元が走れる面に重なる" % (c["kind"], x, y))
    # ③ 影: 側面の道に落ちる結晶の影（東へ 1.6 × 頂の高さ）。西の道（青の南西・赤の北西）に落ちる = 明るい道の仕組みを濁す
    def flank_side(x, y):
        for sy in (1, -1):
            for sx, side in ((1, "W"), (-1, "E")):
                rx, ry = sx * x - FC[0], sy * y - FC[1]
                rr, aa = math.hypot(rx, ry), math.degrees(math.atan2(ry, rx))
                if FR - 7 <= rr <= FR + 7 and FA0 <= aa <= FA1:
                    return side
        return None
    hits = {"W": [], "E": []}
    for c in B.crys:
        if c["top"] <= 0.0 or c["kind"] == "shade":
            continue
        for sx, sy in _variants("xy")[:c["copies"]]:
            x, y = sx * c["x"], sy * c["y"]
            Ls = 1.6 * c["top"]
            n = int(Ls) + 1
            found = None
            for k in range(n + 1):
                px = x + Ls * k / max(n, 1)
                for dy in (-c["spread"], 0.0, c["spread"]):
                    f = flank_side(px, y + dy)
                    if f:
                        found = f
                        break
                if found:
                    break
            if found:
                hits[found].append("%s(%.0f,%.0f)" % (c["kind"], x, y))
    if hits["W"]:
        bad += len(hits["W"])
        out.append("🔴 ③ 西の側面の道（明るい道）に影が落ちる新しい結晶: %s" % ", ".join(hits["W"]))
    out.append("[C2N-CRYS] 結晶の群生 %d 個（写しを含む）・種類別 %s ｜ 規則の違反 %d ｜ 影が側面の道に落ちる 西 %d / 東 %d（東 = 暗い道の仕組みの側）" % (
        sum(c["copies"] for c in B.crys),
        {k: sum(c["copies"] for c in B.crys if c["kind"] == k) for k in sorted(set(c["kind"] for c in B.crys))},
        bad, len(hits["W"]), len(hits["E"])))
    B.check_lines = out
    return out


def make(variant="N1", giant=False, outer="arcade"):
    n2 = (variant == "N2")
    B = K.Board("design_alt" if n2 else "design_default",
                "別案 N2「クレーター」" if n2 else "既定案 N1「ハロー・ベイスン」")
    B.team_mirror = "y"
    B.crys = []
    B.far_items = []
    B.facts = ("青の拠点 = 南（手前・6 時）・赤の拠点 = 北（奥・0 時）・太陽 = 西（9 時・仰角 32°）・"
               + ("コア広場は 6m 沈んだ闘技場（8 本の口が坂）" if n2 else "走れる面はすべて平ら")
               + "・道は空洞の上の土手道・高さ 8m の壁は無い（縁は低い柵）")
    PZ = -6.0 if n2 else 0.0          # コア広場の高さ
    zr, zl, zj, zp, zb = 0.05, 0.06, 0.08, 0.10, 0.12   # 道・環・辻の広場・コア広場・拠点（重なりの描き分け）
    B.walk_low = min(PZ + zp, zr) - 0.05      # 規則 ①: 射線の届く半径の結晶はこの高さより上へ出さない（N1 = 0・N2 = 闘技場の床 −5.9）

    # ---------------- 台地・段丘・雲海（見えだけ）
    B.deck_disc("plateau", 0, 0, 226, z=Z_TER - 0.5, depth=-Z_CLOUD + Z_TER + 0.5 + 2, mat="CLIFF", walk=False)
    B.deck_disc("terrace", 0, 0, 223, z=Z_TER, depth=0.4, mat="GRASS", walk=False)   # 直し 2: 205 → 223（台地の縁の帯 r 205〜226 を苔で覆う = 淡い石の帯が真上から外周の道に見えない）
    B.cloud(Z_CLOUD, 14000.0)

    # ---------------- 走れる面（直し 1 から変えていない）
    B.deck_disc("plaza", 0, 0, 50, z=PZ + zp, depth=(PZ + zp) - Z_TER, mat="PLAZA")
    if not n2:
        B.deck_line("lane_c", 0, -176, 0, -46, 24, z0=zr, thick=TH, mat="ROAD", sym="y")
        B.piers(0, -176, 0, -46, -TH, Z_TER, 16, 22, 2.5, mat="PIER", sym="y")
    else:
        B.deck_line("lane_c", 0, -176, 0, -92, 24, z0=zr, thick=TH, mat="ROAD", sym="y")
        B.piers(0, -176, 0, -92, -TH, Z_TER, 16, 22, 2.5, mat="PIER", sym="y")
        B.deck_line("ramp_c", 0, -92, 0, -48, 24, z0=zr, z1=PZ + zp, thick=TH, mat="ROAD", sym="y")
    B.deck_ring("ring_mid", 0, 0, 101, 115, 0, 360, z=zl, thick=TH, mat="ROAD")
    for (a0, a1) in [(0, 360)]:
        arc_piers(B, "ring_pier", 0, 0, 108, a0, a1, 18, 12, 2.5, -TH, Z_TER)
    B.deck_disc("relay", 0, -108, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="y")
    B.deck_disc("sub", -108, 0, 18, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="x")
    sx_, sy_ = th(108, 235)
    B.deck_disc("sat", sx_, sy_, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="xy")
    if not n2:
        a, b = th(46, 235), th(110, 235)
        B.deck_line("spoke_d", a[0], a[1], b[0], b[1], 14, z0=zr, thick=TH, mat="ROAD", sym="xy")
        B.piers(a[0], a[1], b[0], b[1], -TH, Z_TER, 16, 12, 2.5, mat="PIER", sym="xy")
        B.deck_line("spoke_ew", -92, 0, -46, 0, 16, z0=zr, thick=TH, mat="ROAD", sym="x")
        B.piers(-92, 0, -46, 0, -TH, Z_TER, 16, 14, 2.5, mat="PIER", sym="x")
    else:
        a, b, c = th(48, 235), th(92, 235), th(110, 235)
        B.deck_line("spoke_d_flat", b[0], b[1], c[0], c[1], 14, z0=zr, thick=TH, mat="ROAD", sym="xy")
        B.deck_line("ramp_d", b[0], b[1], a[0], a[1], 14, z0=zr, z1=PZ + zp, thick=TH, mat="ROAD", sym="xy")
        B.deck_line("ramp_ew", -92, 0, -48, 0, 16, z0=zr, z1=PZ + zp, thick=TH, mat="ROAD", sym="x")
    B.deck_disc("baseA", 0, -196, 26, z=zb, depth=zb - Z_TER, mat="BASE_A")
    B.deck_disc("baseB", 0, 196, 26, z=zb, depth=zb - Z_TER, mat="BASE_B")
    B.deck_ring("flank", FC[0], FC[1], FR - 7, FR + 7, FA0, FA1, z=zr, thick=TH, mat="ROAD", sym="xy")
    arc_piers(B, "flank_pier", FC[0], FC[1], FR, FA0 + 2, FA1 - 2, 16, 12, 2.5, -TH, Z_TER, sym="xy")

    # ---------------- 遮蔽（高さ 1.8m）と胸壁（形は直し 1 のまま・材は表 = 淡い灰菫の石）
    for ang, sym in ((270, "y"), (180, "x"), (235, "xy")):
        x, y = th(34, ang)
        B.box("plaza_cov", x, y, 10, 2, 1.8, ang + 90, PZ + zp, "COVER", sym=sym)
    B.box("lane_cov1", 0, -146, 10, 2, 1.8, 0, zr, "COVER", sym="y")
    z_cov2 = zr if not n2 else zr + ((PZ + zp) - zr) * (92 - 78) / 44.0
    B.box("lane_cov2", 0, -78, 10, 2, 1.8, 0, z_cov2, "COVER", sym="y")
    B.box("sub_cov", -95, 0, 10, 2, 1.8, 90, zj, "COVER", sym="x")
    fa = FA_SAT + (FA_BASE - FA_SAT) * 0.35
    fx, fy = arcpt(FR - 3.5, fa)
    B.box("flank_cov", fx, fy, 6, 2, 1.8, fa, zr, "COVER", sym="xy")
    pa0, pa1 = FA0 + (FA1 - FA0) * 0.08, FA0 + (FA1 - FA0) * 0.92
    B.arc_boxes("parapet", FC[0], FC[1], FR + 7.75, pa0, pa1, 11, 7.8, 1.5, 1.8, z=zr, mat="WALL", sym="xy")

    # ---------------- コア（形・寸法は直し 1 のまま = n6 は Ric の裁定へ。色と発光の書き方だけ (2)）
    B.deck_disc("core_dais", 0, 0, 7, z=PZ + 1.2, depth=1.1, mat="CRADLE", walk=False)
    B.core_spire(0, 0, PZ + 1.2, 55, 8.3, 10, seed=7, sym="xy")
    G.crystal(B.M["RELIC"], 0.0, 0.0, PZ + 12.0, 6.0, 0.8, 0.0, 0.0, sides=6, tip=0.3)
    B.torus(0, 0, PZ + 36, 30, 0.7, mat="GLOW_W")
    B.torus(0, 0, PZ + 60, 44, 0.9, mat="GLOW_W")

    # ---------------- ハローの水道橋（8 弧・床板 10〜12m・走れない）と口の柱 16（形は直し 1 のまま）
    for k, (a0, a1) in enumerate(HALO_ARCS):
        B.deck_ring("halo_%d" % k, 0, 0, 75, 81, a0, a1, z=12.0, thick=2.0, mat="BRIDGE", walk=False)
        B.glow_arc(0, 0, 78, a0, a1, 12.0, w=1.2, mat="GLOW_W")
        arc_piers(B, "halo_pier", 0, 0, 78, a0, a1, 14, 3, 3, 10.0, Z_TER)
    pylons_sw = []
    for ang, w in SPOKES:
        half = math.degrees((w / 2 + 3) / 78.0)
        for sg in (-1, 1):
            x, y = th(78, ang + sg * (half + 1.2))
            B.pillar("pylon", x, y, 2.0, 14 - Z_TER, z=Z_TER, sides=4, tip=0.12, mat="TRIM", mirror=False)
            if x < -0.01 and y < -0.01:
                pylons_sw.append((x, y))
    # (3) 結晶: 水道橋の上（南西の 2 弧 = 写しで 8 弧すべて）・口の柱の頭（写しで 16 本すべて）= 射線の帯（z 0.15〜1.0）より上
    for k, a in enumerate((194.0, 207.9, 221.5, 250.7)):
        x, y = th(78.0, a)
        crystals(B, "halo_top", x, y, 12.0, 6, 3.5, 8.0 if k != 1 else 10.0, 2.2, 300 + k)
    for k, (x, y) in enumerate(sorted(set((round(x, 3), round(y, 3)) for x, y in pylons_sw))):
        crystals(B, "pylon_crown", x, y, 10.8, 5, 3.0, 6.5, 1.5, 320 + k, tilt=30.0)

    # ---------------- 標（サブ拠点・中継・衛星）と拠点の尖塔
    B.pillar("sub_mark", -128, 0, 1.5, 16 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="SUB", sym="x")
    B.pillar("relay_pylon", 16, -98, 1.0, 8 - Z_TER, z=Z_TER, sides=4, tip=0.25, mat="RELAY", sym="xy")
    px, py = th(127, 235)
    B.pillar("sat_spire", px, py, 1.5, 12 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="RES", sym="xy")
    tmp = G.Mesh("tmp")
    G.crystal_cluster(tmp, 0.0, -210.0, zb, 7, 6.0, 16.0, 3.2, G.Rng(41), 18.0)
    for t in range(0, len(tmp.I), 3):
        a, b, c = (tmp.P[tmp.I[t + k]] for k in range(3))
        B.M["GLOW_A"].tri_flat(a, b, c)
        B.M["GLOW_B"].tri_flat((c[0], -c[1], c[2]), (b[0], -b[1], b[2]), (a[0], -a[1], a[2]))
    for nm, cy in (("spireA", -210.0), ("spireB", 210.0)):
        B.solids.append({"name": nm, "pts": [(4 * math.cos(2 * math.pi * k / 8), cy + 4 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                         "z0": zb, "z1": 16.0})

    # ---------------- 陰の結晶列（側面の道の内側の空洞・段丘から地上 9m）= 西の太陽の影が東の道に落ちる（直し 1 のまま）
    for k, (cx, cy, yaw) in enumerate(SHADE):
        crystals(B, "shade", cx, cy, -2.0, 7, 7.0, 11.0, 3.4, 60 + k, tilt=22.0, rock=(8, 4, yaw, Z_TER, True))

    # ---------------- (3) 結晶: 衛星のまわり（r ≥ 86 = 地上へ出してよい）・空洞の下（r < 86 = 走れる面より下）・外の空洞（西の道から影が届かない距離）
    for k, (da, dd, zb_, hh, rk) in enumerate(((100.0, 25.0, -3.0, 9.0, True), (15.0, 25.0, -3.0, 8.5, True),
                                                (200.0, 26.0, Z_TER, 19.0, False), (250.0, 26.0, Z_TER, 18.0, False))):
        x, y = sx_ + dd * math.cos(math.radians(da)), sy_ + dd * math.sin(math.radians(da))
        crystals(B, "satellite", x, y, zb_, 7, hh * 0.45, hh, 3.0, 340 + k, tilt=24.0,
                 rock=(7, 5, da, Z_TER) if rk else None)
    for k, a in enumerate((208.0, 249.0)):
        x, y = th(66.0, a)
        crystals(B, "cavity_low", x, y, Z_TER, 9, 5.0, 13.2 + min(PZ, 0.0), 3.4, 360 + k, tilt=22.0)   # N2 = 闘技場の床（−6）より下
    for k, (x, y, hh) in enumerate(((-52.0, -178.0, 18.0), (-72.0, -150.0, 21.0), (-98.0, -122.0, 20.0))):
        crystals(B, "outer_cavity", x, y, Z_TER, 8, hh * 0.45, hh, 4.0, 370 + k, tilt=24.0)

    # ---------------- 床の光の線（白 = GLOW_W）と陣地の線（青 / 赤）
    for r in (20.0, 34.0, 49.4):
        B.glow_arc(0, 0, r, 0, 360, PZ + zp, w=0.5 if r == 20.0 else 0.3, mat="GLOW_W")
    B.glow_arc(0, 0, 101.6, 0, 360, zl, w=0.25, mat="GLOW_W")
    B.glow_arc(0, 0, 114.4, 0, 360, zl, w=0.25, mat="GLOW_W")
    B.glow_arc(FC[0], FC[1], FR - 6.4, FA0, FA1, zr, w=0.25, mat="GLOW_W", sym="xy")
    B.glow_arc(FC[0], FC[1], FR + 6.4, FA0, FA1, zr, w=0.25, mat="GLOW_W", sym="xy")
    for sgn in (-1, 1):
        x = sgn * 11.4
        B.glow_line(x, -176, x, -108, zr, w=0.3, mat="GLOW_A", mirror=False)
        B.glow_line(x, 176, x, 108, zr, w=0.3, mat="GLOW_B", mirror=False)
        if not n2:
            B.glow_line(x, -108, x, -50, zr, w=0.25, mat="GLOW_W", sym="y")
        else:
            B.glow_line(x, -108, x, -92, zr, w=0.25, mat="GLOW_W", sym="y")
    for r in (14.0, 22.0):
        B.glow_arc(0, -196, r, 0, 360, zb, w=0.5, mat="GLOW_A")
        B.glow_arc(0, 196, r, 0, 360, zb, w=0.5, mat="GLOW_B")

    # ---------------- (5) 外の水道橋の環 = 切れ目のある廃墟の弧（見えだけ）・滝は切れ目から
    if outer == "walk":
        # N1R（Ric の裁定 R2 の材料・既定の絵には入れない）: 外環も走れる面（r 209〜221）+ 東西の門の広場 r 18 + サブ拠点 → 門の道（幅 12）= design_n1.md §1.4
        B.deck_ring("outer_ring", 0, 0, 209, 221, 0, 360, z=zr, thick=2.0, mat="ROAD")
        arc_piers(B, "outer_pier", 0, 0, 215, 0, 360, 16, 10, 3, zr - 2.0, Z_TER - 0.5)
        B.deck_disc("gate", -215, 0, 18, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="x")
        B.deck_line("gate_road", -200, 0, -120, 0, 12, z0=zr, thick=TH, mat="ROAD", sym="x")
        B.piers(-200, 0, -120, 0, -TH, Z_TER, 16, 10, 2.5, mat="PIER", sym="x")
        B.glow_arc(0, 0, 209.6, 0, 360, zr, w=0.25, mat="GLOW_W")
        B.glow_arc(0, 0, 220.4, 0, 360, zr, w=0.25, mat="GLOW_W")
    else:
        outer_arcade(B)
    for ang in (15.0, 45.0, 75.0):
        x, y = th(227, ang)
        B.waterfall(x, y, -2.0, Z_CLOUD, 10.0, ang + 90.0, sym="xy")
    # ---------------- (4) 縁: 岩を減らし（56 + 36 → 32 + 20）結晶を増やす（16 → 32 群）・雲から立つ岩の柱は 16 のまま
    B.rim_ring(226, 32, (14, 45), (-2, 18), (16, 30), (12, 22), Z_CLOUD, seed=21, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 20, (45, 105), (-8, 14), (20, 36), (16, 28), Z_CLOUD, seed=22, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 16, (200, 700), (-10, 30), (10, 20), (8, 16), Z_CLOUD, seed=24, tiers=1, mat="ROCK", sym="xy")
    B.rim_out = B.rim_crystals(226, 32, (20, 70), (14, 26), (5, 8), seed=23, z=4.0, mat="CRYSTAL", skip_axes=(0, 90, 180, 270), sym="xy")
    # ---------------- (4) 遠景: R1・R2 = 切れ目のある峰の列（高さに変化）/ R3 = 地平の山脈 / 雲海に浮かぶ台地（滝つき）
    B.far_info = {
        "R1": far_massifs(B, "R1", 1600, 2200, -120, 70, 190, 720, 14, 31, "RIDGE1", R1_NOTCH, R1_SCALE, 4.0, 9.0),
        "R2": far_massifs(B, "R2", 2800, 3600, -150, 200, 380, 540, 10, 32, "RIDGE2", R2_NOTCH, R2_SCALE, 3.0, 8.0),
        "R3": far_massifs(B, "R3", 5000, 6500, -200, 520, 900, 360, 8, 33, "RIDGE3", R3_NOTCH, R3_SCALE, 1.5, 5.0),
    }
    for k, (az, dist, ztop, rad, ns, nf) in enumerate(MESAS):
        mesa(B, "RIDGE1", az, dist, ztop, rad, ns, 500 + k, nf)
    if giant:
        m = B.M["RIDGE2"]
        for ang in (120.0, 240.0):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            cx0, cy0, cz0, Rr = 3500.0 * ca, 3500.0 * sa, 520.0, 380.0
            tx, ty = -sa, ca
            for k in range(48):
                if 0.62 < k / 48 < 0.70:
                    continue
                a0_, a1_ = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
                p_ = [(cx0 + Rr * math.cos(t_) * tx, cy0 + Rr * math.cos(t_) * ty, cz0 + Rr * math.sin(t_)) for t_ in (a0_, a1_)]
                q_ = [(cx0 + (Rr - 70) * math.cos(t_) * tx, cy0 + (Rr - 70) * math.cos(t_) * ty, cz0 + (Rr - 70) * math.sin(t_)) for t_ in (a0_, a1_)]
                m.quad_flat(q_[0], q_[1], p_[1], p_[0])
                m.quad_flat(p_[0], p_[1], q_[1], q_[0])
            for sg in (-1.0, 1.0):
                B.box("giant_leg", cx0 + sg * 300 * tx, cy0 + sg * 300 * ty, 80, 80, 330, ang, -200, "RIDGE2", mirror=False, solid=False)

    # ---------------- (6) 灯: 拠点の点光は使わない（§11.6）= チーム色は拠点の床（BASE_A / BASE_B）と尖塔・線（GLOW_A / GLOW_B）の発光で読ませる

    # ---------------- 場所・出撃点・経路・主戦場（直し 1 から変えていない）
    B.site("core", "core", 0, 0, label="コア")
    B.site("baseA", "base", 0, -196, "A", label="拠点 青", mirror=True, label_b="拠点 赤")
    B.site("subW", "sub", -108, 0, label="サブ拠点 西")
    B.site("subE", "sub", 108, 0, label="サブ拠点 東")
    B.site("relayS", "relay", 0, -108, label="中継", sym="y")
    B.site("resSW", "res", sx_, sy_, label="衛星（資源）", sym="xy")
    for x in (0, -7, 7, -14, 14):
        B.spawn("A", x, -184, 90.0)

    def z_on(x, y):
        if not n2:
            return zr
        r = math.hypot(x, y)
        if r <= 50:
            return PZ + zp
        if r >= 90:
            return zr
        return PZ + zp + (zr - (PZ + zp)) * (r - 50) / 40.0

    def R(pts):
        out = []
        for i, (x, y) in enumerate(pts):
            out.append((x, y, zb if i == 0 else z_on(x, y)))
        return out
    c_pts = [(0.0, -184.0), (-7.5, -144.5), (-7.5, -27.5), (-3.5, -19.5)]
    w_pts = [(-7.0, -184.0), (-37.5, -120.5), (-38.5, -118.5), (-60.5, -90.5), (-28.5, -30.5), (-26.5, -26.5), (-25.5, -24.5), (-14.5, -13.5)]
    if n2:
        c_pts = [(0.0, -184.0), (-7.5, -144.5), (-7.5, -92.0), (-7.5, -50.0), (-7.5, -27.5), (-3.5, -19.5)]
        w_pts = [(-7.0, -184.0), (-37.5, -120.5), (-38.5, -118.5), (-60.5, -90.5), (-52.4, -75.3), (-28.5, -30.5), (-26.5, -26.5), (-25.5, -24.5), (-14.5, -13.5)]
    B.route("center", R(c_pts), kind="main")
    B.route("flank_W", R(w_pts), kind="flank")
    B.route("flank_E", R([(-x, y) for x, y in w_pts]), kind="flank")
    f_pts = [(-108.0, 0.0), (-95.5, -7.5), (-91.5, -5.5), (-38.5, -5.5), (-34.5, -7.5), (-19.5, -3.5)]
    if n2:
        f_pts = [(-108.0, 0.0), (-95.5, -7.5), (-91.5, -5.5), (-50.0, -5.5), (-38.5, -5.5), (-34.5, -7.5), (-19.5, -3.5)]
    B.route("fwd_sub", [(x, y, zj if i == 0 else z_on(x, y)) for i, (x, y) in enumerate(f_pts)], kind="fwd", spawn="fwd")
    B.plaza = (0.0, 0.0, 50.0)

    # ---------------- 空と光（材の表 MATS を含む = 単一の表）
    B.look = dict(LOOK)
    B.raster()
    for ln in build_checks(B):
        print(ln)

    # ---------------- 框
    B.free_cam("v3", (-180, -390, 150), -15.0, 65.2, 75.0, kind="v3")
    B.free_cam("top", (0, 0, 900), -90.0, 90.0, 60.0, kind="aerial", ortho=860.0)
    B.drive_cam("d1", 0.0, -184.0, 90.0, label="青の出撃点 → 北")
    B.drive_cam("d2", -15.5, -165.3, 113.8, label="西の側面（明るい道）・拠点から 15%", side="W")
    B.drive_cam("d3", 15.5, -165.3, 66.2, label="東の側面（暗い道）・拠点から 15%", side="E")
    B.drive_cam("d4", -7.5, -82.0, 90.0, label="中央レーン・コアから 82m（動画の構図・遮蔽の脇）")
    sx5, sy5 = th(100, 235)
    B.drive_cam("d5", sx5, sy5, 55.0, label="南西の衛星で向き直った所 → コア（側面の道の 2 本目の脚）")
    FX.add(B)                                   # 直し 2: d2m・d3m（弧の 50% = 西 / 東の主な計器）・d6（東のサブ拠点 → 西）・d7（南東の衛星 → コア）
    B.labels = [("コア", (0, 0, PZ + 56)), ("拠点 青", (0, -196, 4)), ("拠点 赤", (0, 196, 4)), ("サブ拠点 西", (-108, 0, 3)),
                ("サブ拠点 東", (108, 0, 3)), ("中継", (0, -108, 3)), ("衛星（資源）", (sx_, sy_, 3)),
                ("明るい道（西）", (-42.6, -138.2, 3)), ("暗い道（東）", (42.6, -138.2, 3)), ("水道橋の環", (-78.0, 0.0, 13))]
    return B


# ---------------------------------------------------------------- 🔴 材の表（単一の表 = 描く値・発注のプロンプト・UE の値の元）
#   base = 線形 RGB の反射率（Blender の Base Color = UE の Base Color と同じ線形）・rough・metal・emis（発光の色・線形）・ek（強さ = 道具の単位）
#   glow = "body"（体ごと内側から光る）/ "strip"（細い発光の筋・それ自体が光る面）/ "floor"（床全体が弱く光る）/ None
#   words = 発注のプロンプトの材の言葉（order_fix2.py がこの言葉をそのままプロンプトに入れる）
MATS = {
    # 走る面（発注しない = 手続き生成）
    "ROAD":   {"base": [0.20, 0.19, 0.24], "rough": 0.30, "metal": 0.0, "glow": None, "words": "mid-dark grey-violet stone paving"},
    "PLAZA":  {"base": [0.14, 0.135, 0.17], "rough": 0.18, "metal": 0.0, "glow": None, "words": "dark smooth grey-violet stone floor"},
    "FLOOR":  {"base": [0.20, 0.19, 0.24], "rough": 0.30, "metal": 0.0, "glow": None, "words": "mid-dark grey-violet stone paving"},
    "GRASS":  {"base": [0.12, 0.15, 0.11], "rough": 0.90, "metal": 0.0, "glow": None, "words": "low-saturation olive moss"},
    # 🔴 (1) 構造物 = 淡い灰菫の石（v3 の明るい石）。暗い金属は細い縁取りだけ（面の 10% 以下）
    "COVER":  {"base": [0.42, 0.40, 0.48], "rough": 0.55, "metal": 0.0, "glow": None,
               "words": "pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims"},
    "WALL":   {"base": [0.42, 0.40, 0.48], "rough": 0.60, "metal": 0.0, "glow": None,
               "words": "pale grey-violet stone (light lavender-grey, not dark) with only thin dark gunmetal edge trims"},
    "TRIM":   {"base": [0.44, 0.42, 0.50], "rough": 0.50, "metal": 0.0, "glow": None,
               "words": "pale grey-violet stone (light lavender-grey, not dark) with thin dark gunmetal bands"},
    "BRIDGE": {"base": [0.42, 0.40, 0.47], "rough": 0.60, "metal": 0.0, "glow": None,
               "words": "pale grey-violet stone (light lavender-grey, not dark)"},
    "PIER":   {"base": [0.40, 0.38, 0.45], "rough": 0.70, "metal": 0.0, "glow": None,
               "words": "pale weathered grey-violet stone (light lavender-grey, not dark)"},
    "CLIFF":  {"base": [0.36, 0.33, 0.39], "rough": 0.90, "metal": 0.0, "glow": None,
               "words": "light grey-violet rock with sparse low-saturation moss"},
    "CRADLE": {"base": [0.40, 0.38, 0.46], "rough": 0.50, "metal": 0.0, "glow": None,
               "words": "pale grey-violet stone dais with thin dark gunmetal inlay bands"},
    # 🔴 (2) コアと結晶 = 体ごと内側から光る（発光は体全体・縁と筋はさらに明るく）。コア = 菫（チームの青 267°・赤 359° から色相を離す）
    "CORE":   {"base": [0.05, 0.0, 0.26], "rough": 0.25, "metal": 0.0, "emis": [0.50, 0.19, 1.0], "ek": 1.72, "glow": "body",
               "words": "opaque violet crystal whose whole body glows violet-white from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter"},
    "CRYSTAL": {"base": [0.20, 0.11, 0.40], "rough": 0.15, "metal": 0.0, "emis": [0.55, 0.25, 1.0], "ek": 1.25, "glow": "body",
                "words": "opaque violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive, not only the edges), facet edges brighter"},
    "RELIC":  {"base": [0.90, 0.70, 0.30], "rough": 0.25, "metal": 1.0, "emis": [1.0, 0.75, 0.35], "ek": 2.0, "glow": "body",
               "words": "existing RELIC_01 (gold) - not ordered"},
    # チーム色（資産は中立の白で発光・UE で染める）
    "BASE_A": {"base": [0.05, 0.11, 0.34], "rough": 0.30, "metal": 0.2, "emis": [0.12, 0.40, 1.0], "ek": 1.0, "glow": "floor",
               "words": "team-tinted emissive floor (procedural)"},
    "BASE_B": {"base": [0.34, 0.05, 0.10], "rough": 0.30, "metal": 0.2, "emis": [1.0, 0.12, 0.28], "ek": 1.12, "glow": "floor",
               "words": "team-tinted emissive floor (procedural)"},
    "GLOW_A": {"base": [0.0, 0.0, 0.0], "emis": [0.10, 0.35, 1.0], "ek": 1.6, "glow": "body",
               "words": "frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine)"},
    "GLOW_B": {"base": [0.0, 0.0, 0.0], "emis": [1.0, 0.10, 0.25], "ek": 1.9, "glow": "body",
               "words": "frosted crystal glowing neutral white from inside (whole body emissive; tinted to team color in engine)"},
    "GLOW_W": {"base": [0.0, 0.0, 0.0], "emis": [0.55, 0.85, 1.0], "ek": 3.0, "glow": "strip", "words": "thin white emissive inlay line"},
    "GLOW_V": {"base": [0.0, 0.0, 0.0], "emis": [0.62, 0.30, 1.0], "ek": 5.0, "glow": "strip", "words": "thin violet emissive inlay line"},
    # 標（中立の発光）
    "SUB":    {"base": [0.36, 0.33, 0.45], "rough": 0.35, "metal": 0.0, "emis": [0.60, 0.50, 1.0], "ek": 1.5, "glow": "body",
               "words": "frosted crystal glowing neutral white-lavender from inside (whole body emissive; tinted to team color in engine when captured)"},
    "RELAY":  {"base": [0.36, 0.33, 0.45], "rough": 0.35, "metal": 0.0, "emis": [0.40, 0.80, 1.0], "ek": 1.5, "glow": "body",
               "words": "crystal blade glowing pale cyan-white from inside (whole body emissive)"},
    "RES":    {"base": [0.30, 0.18, 0.50], "rough": 0.20, "metal": 0.0, "emis": [0.62, 0.30, 1.0], "ek": 1.4, "glow": "body",
               "words": "violet crystal whose whole body glows violet from inside (the entire crystal volume is emissive), facet edges brighter"},
    # 盤面の外
    "ROCK":   {"base": [0.30, 0.27, 0.31], "rough": 0.90, "metal": 0.0, "glow": None, "words": "grey-violet rock with low-saturation olive and ochre moss"},
    "RIDGE1": {"base": [0.34, 0.31, 0.40], "rough": 0.95, "metal": 0.0, "glow": None, "words": "grey-violet rock (distant, hazy)"},
    "RIDGE2": {"base": [0.40, 0.37, 0.47], "rough": 0.95, "metal": 0.0, "glow": None, "words": "pale weathered grey-violet stone and metal (distant, hazy)"},
    "RIDGE3": {"base": [0.46, 0.43, 0.54], "rough": 0.95, "metal": 0.0, "glow": None, "words": "pale grey-violet rock (very distant, hazy)"},
    "CLOUD":  {"base": [0.86, 0.84, 0.92], "rough": 1.0, "metal": 0.0, "cloud": True, "glow": None, "words": "procedural"},
    "WATER":  {"base": [0.75, 0.85, 1.0], "rough": 0.20, "metal": 0.0, "emis": [0.70, 0.85, 1.0], "ek": 0.6, "glow": "body", "words": "VFX"},
}

# 空と光（第 2 段で描いて合わせた値。直し 1 = 空・霧・露出 / 直し 2 = 材の表）
LOOK = {
    "sun_az": 180.0, "sun_el": 32.0, "sun_strength": 4.0, "sun_color": [1.0, 0.82, 0.73],
    "sky_zenith": [0.26, 0.27, 0.70], "sky_horizon_sun": [1.15, 0.90, 0.78], "sky_horizon_anti": [0.42, 0.44, 0.78],
    "sky_grad_top": 0.55, "sun_glow": [1.0, 0.84, 0.66], "sun_glow_pow": 4.0, "sun_glow_k": 1.8, "sky_strength": 1.0,
    "fog_density": 0.00022, "fog_start": 80.0, "fog_color": [0.60, 0.57, 0.80], "fog_max": 0.85,
    "cloud_lo": [0.66, 0.62, 0.78], "cloud_hi": [1.0, 0.98, 1.0], "cloud_scale": 0.0035,
    "exposure": -0.9,
    # 描く道具（bl_render.py）に渡すのは base・rough・metal・emis・ek・cloud だけ（glow・words は表の説明 = order_fix2.py が読む）
    "mats": {k: {kk: vv for kk, vv in v.items() if kk in ("base", "rough", "metal", "emis", "ek", "cloud")} for k, v in MATS.items()},
}


def build():
    return make("N1")
