# -*- coding: utf-8 -*-
"""C-2N 設計役の計算（第 1 段）: 盤面 N1 の配置 → 走れる面の格子 → 経路（ダイクストラ + 見通しで引き締め）→ 帯・対称・面積。
道具（リポジトリ）は使わない・何も書き換えない。出力 = このフォルダの中だけ。
🔴 向き（Ric 追記 3）: 青 = 拠点 A = 6 時（南・y < 0）/ 赤 = 拠点 B = 0 時（北・y > 0）/ 太陽 = 9 時（西）。
座標: m・原点 = コア・x 東・y 北。角度 = 東 0・反時計回り。
写し: 行の末尾の (mx, my) = 1 なら x → −x / y → −y の写しも置く（両方 1 なら 4 つ）。陣営の公平 = y → −y。形の左右 = x → −x。
"""
import math, heapq, sys, json
import numpy as np

def th_pt(r, th):
    t = math.radians(th)
    return (r * math.cos(t), r * math.sin(t))

# ---------------------------------------------------------------- 配置（N1 既定）— 南西の 1/4 と軸の上だけを書く
def build_N1(outer_walk=True):
    W, C = [], []
    # コアと広場（中心）
    W.append(("disc", "plaza", 0, 0, 50, 0, 0))
    C.append(("cdisc", "core", 0, 0, 7, 34, 0, 0))
    # 広場の低い遮蔽 = 8 つの口の軸の上（r 34・長さ 10・厚さ 2・高さ 1.8）。角度は 270（青の中央）・180（西のサブ拠点）・235（南西の斜め）を書き写しで 8 つ
    for th in (270, 180, 235):
        x, y = th_pt(34, th)
        mx = 1 if th in (235,) else (0 if th == 270 else 1)
        my = 1 if th in (235, 270) else 0
        C.append(("cbox", f"plaza_cov_{th}", x, y, 10, 2, th + 90, 1.8, mx, my))
    # 中央レーン（青 = 南）: x ±12・y −176〜−46。遮蔽は軸の上（両側を通れる）
    W.append(("rect", "lane_c", -12, -176, 12, -46, 0, 1))
    C.append(("cbox", "lane_c_cov1", 0, -146, 10, 2, 0, 1.8, 0, 1))
    C.append(("cbox", "lane_c_cov2", 0, -78, 10, 2, 0, 1.8, 0, 1))
    # 中環 R=108・幅 14
    W.append(("arc", "ring_mid", 0, 0, 101, 115, 0, 360, 0, 0))
    # 中継（中央レーンと中環の辻）・サブ拠点（東西の軸）・斜めの衛星
    W.append(("disc", "relay", 0, -108, 16, 0, 1))
    W.append(("disc", "sub", -108, 0, 18, 1, 0))
    C.append(("cbox", "sub_cov", -95, 0, 12, 2, 90, 1.8, 1, 0))
    x, y = th_pt(108, 235)
    W.append(("disc", "sat", x, y, 16, 1, 1))
    # 放射: 斜め（235°）と東西の軸
    x0, y0 = th_pt(46, 235); x1, y1 = th_pt(110, 235)
    W.append(("line", "spoke_d", x0, y0, x1, y1, 14, 1, 1))
    W.append(("rect", "spoke_ew", -92, -8, -46, 8, 1, 0))
    # 拠点 A（青）
    W.append(("disc", "base", 0, -196, 26, 0, 1))
    C.append(("cdisc", "base_spire", 0, -210, 4, 26, 0, 1))
    # 拠点 → 斜めの衛星（側面の道）: 南西の衛星へ（x → −x で南東へ）
    sx, sy = th_pt(108, 235)
    W.append(("line", "flank", -9.4, -180, sx, sy, 14, 1, 1))
    # 外環 R=215・幅 12・東西の門・門へ出る軸の道
    if outer_walk:
        W.append(("arc", "ring_out", 0, 0, 209, 221, 0, 360, 0, 0))
        W.append(("disc", "gate", -215, 0, 18, 1, 0))
        W.append(("rect", "spoke_ew_out", -200, -6, -120, 6, 1, 0))
    return W, C

def mx_row(r):
    k = r[0]
    if k == "disc":   return (k, r[1] + "_x", -r[2], r[3], r[4], 0, 0)
    if k == "rect":   return (k, r[1] + "_x", -r[4], r[3], -r[2], r[5], 0, 0)
    if k == "line":   return (k, r[1] + "_x", -r[2], r[3], -r[4], r[5], r[6], 0, 0)
    if k == "arc":    return (k, r[1] + "_x", -r[2], r[3], r[4], r[5], 180 - r[7], 180 - r[6], 0, 0)
    if k == "cdisc":  return (k, r[1] + "_x", -r[2], r[3], r[4], r[5], 0, 0)
    if k == "cbox":   return (k, r[1] + "_x", -r[2], r[3], r[4], r[5], 180 - r[6], r[7], 0, 0)
def my_row(r):
    k = r[0]
    if k == "disc":   return (k, r[1] + "_y", r[2], -r[3], r[4], 0, 0)
    if k == "rect":   return (k, r[1] + "_y", r[2], -r[5], r[4], -r[3], 0, 0)
    if k == "line":   return (k, r[1] + "_y", r[2], -r[3], r[4], -r[5], r[6], 0, 0)
    if k == "arc":    return (k, r[1] + "_y", r[2], -r[3], r[4], r[5], -r[7], -r[6], 0, 0)
    if k == "cdisc":  return (k, r[1] + "_y", r[2], -r[3], r[4], r[5], 0, 0)
    if k == "cbox":   return (k, r[1] + "_y", r[2], -r[3], r[4], r[5], -r[6], r[7], 0, 0)

def expand(rows):
    out = []
    for r in rows:
        mx, my = r[-2], r[-1]
        out.append(r)
        if mx: out.append(mx_row(r))
        if my: out.append(my_row(r))
        if mx and my: out.append(my_row(mx_row(r)))
    return out

# ---------------------------------------------------------------- 格子
def grid(res, ext=245.0):
    n = int(round(2 * ext / res))
    xs = -ext + (np.arange(n) + 0.5) * res
    X, Y = np.meshgrid(xs, xs)  # 行 = y・列 = x
    return X, Y, xs

def paint(rows, X, Y, kind="walk"):
    M = np.zeros(X.shape, dtype=bool)
    for r in rows:
        k = r[0]
        if kind == "walk" and k == "disc":
            _, nm, cx, cy, rr, *_ = r
            M |= (X - cx) ** 2 + (Y - cy) ** 2 <= rr * rr
        elif kind == "walk" and k == "rect":
            _, nm, x0, y0, x1, y1, *_ = r
            M |= (X >= min(x0, x1)) & (X <= max(x0, x1)) & (Y >= min(y0, y1)) & (Y <= max(y0, y1))
        elif kind == "walk" and k == "line":
            _, nm, x0, y0, x1, y1, w, *_ = r
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
            px, py = x0 + t * dx, y0 + t * dy
            M |= (X - px) ** 2 + (Y - py) ** 2 <= (w / 2) ** 2
        elif kind == "walk" and k == "arc":
            _, nm, cx, cy, ri, ro, t0, t1, *_ = r
            R = np.hypot(X - cx, Y - cy)
            T = (np.degrees(np.arctan2(Y - cy, X - cx)) + 360) % 360
            if (t1 - t0) >= 360:
                inarc = np.ones_like(R, dtype=bool)
            else:
                a0, a1 = t0 % 360, t1 % 360
                inarc = ((T >= a0) & (T <= a1)) if a0 <= a1 else ((T >= a0) | (T <= a1))
            M |= (R >= ri) & (R <= ro) & inarc
        elif kind == "cover" and k == "cdisc":
            _, nm, cx, cy, rr, h, *_ = r
            M |= (X - cx) ** 2 + (Y - cy) ** 2 <= rr * rr
        elif kind == "cover" and k == "cbox":
            _, nm, cx, cy, L, T_, ang, h, *_ = r
            a = math.radians(ang)
            u = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a)
            v = -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
            M |= (np.abs(u) <= L / 2) & (np.abs(v) <= T_ / 2)
    return M

def erode(M, rad_cells):
    out = M.copy()
    R = int(math.ceil(rad_cells))
    H, Wd = M.shape
    P = np.zeros((H + 2 * R, Wd + 2 * R), dtype=bool)
    P[R:R + H, R:R + Wd] = M
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            if dx * dx + dy * dy <= rad_cells * rad_cells:
                out &= P[R + dy:R + dy + H, R + dx:R + dx + Wd]
    return out

# ---------------------------------------------------------------- 経路（16 近傍ダイクストラ → 見通しで引き締め）
NB = [(dx, dy, math.hypot(dx, dy)) for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2)
      if (dx, dy) != (0, 0) and not (abs(dx) == 2 and abs(dy) == 2) and not ((abs(dx) == 2 and dy == 0) or (abs(dy) == 2 and dx == 0))]

def to_idx(x, y, xs, res):
    return int(round((y - xs[0]) / res)), int(round((x - xs[0]) / res))

def dijkstra(P, src, target_mask):
    H, Wd = P.shape
    dist = np.full(P.shape, 1e18)
    prev = np.full(P.shape + (2,), -1, dtype=np.int32)
    si, sj = src
    if not P[si, sj]:
        ii, jj = np.where(P)
        k = np.argmin((ii - si) ** 2 + (jj - sj) ** 2)
        si, sj = int(ii[k]), int(jj[k])
    dist[si, sj] = 0
    pq = [(0.0, si, sj)]
    while pq:
        d, i, j = heapq.heappop(pq)
        if d > dist[i, j]:
            continue
        if target_mask[i, j]:
            path = [(i, j)]
            while (i, j) != (si, sj):
                i, j = prev[i, j]; i, j = int(i), int(j)
                path.append((i, j))
            return d, path[::-1]
        for dx, dy, c in NB:
            ni, nj = i + dy, j + dx
            if 0 <= ni < H and 0 <= nj < Wd and P[ni, nj]:
                if abs(dx) == 2 or abs(dy) == 2:
                    a1 = (i + (dy // 2 if abs(dy) == 2 else 0), j + (dx // 2 if abs(dx) == 2 else 0))
                    a2 = (i + (dy if abs(dy) == 1 else 0), j + (dx if abs(dx) == 1 else 0))
                    if not (P[a1] and P[a2]):
                        continue
                nd = d + c
                if nd < dist[ni, nj]:
                    dist[ni, nj] = nd; prev[ni, nj] = (i, j)
                    heapq.heappush(pq, (nd, ni, nj))
    return None, None

def los(P, a, b, step=0.25):
    (i0, j0), (i1, j1) = a, b
    n = int(max(abs(i1 - i0), abs(j1 - j0)) / step) + 1
    for k in range(n + 1):
        t = k / n
        if not P[int(round(i0 + (i1 - i0) * t)), int(round(j0 + (j1 - j0) * t))]:
            return False
    return True

def pull(P, path):
    out = [path[0]]; k = 0
    while k < len(path) - 1:
        far = k + 1
        for m in range(len(path) - 1, k, -1):
            if los(P, path[k], path[m]):
                far = m; break
        out.append(path[far]); k = far
    return out

def plen(pts, res):
    return sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1)) * res

ROLES = [("ASSAULT", 12.5, 5.0), ("OPERATOR", 11.0, 4.4), ("SUPPORT", 10.0, 4.0), ("DEFENDER", 9.0, 3.6)]
def D(L, v, a, corr=1.0):
    return 8.0 + corr * (L / v + v / (2 * a))

def route(P, xs, res, pts, X, Y, zone_r=20.0, end=None):
    total, poly = 0.0, []
    cur = to_idx(pts[0][0], pts[0][1], xs, res)
    legs = list(pts[1:]) + [end if end is not None else "ZONE"]
    for tgt_pt in legs:
        if tgt_pt == "ZONE":
            tgt = (X ** 2 + Y ** 2 <= zone_r ** 2) & P
        else:
            tgt = ((X - tgt_pt[0]) ** 2 + (Y - tgt_pt[1]) ** 2 <= 9.0) & P
        d, path = dijkstra(P, cur, tgt)
        if path is None:
            return None, None
        pp = pull(P, path)
        total += plen(pp, res)
        poly += pp if not poly else pp[1:]
        cur = path[-1]
    return total, poly

if __name__ == "__main__":
    plan = sys.argv[1] if len(sys.argv) > 1 else "N1"
    outer = plan not in ("N1v",)
    Wr, Cr = build_N1(outer_walk=outer)
    Wr = expand(Wr); Cr = expand(Cr)
    X5, Y5, xs5 = grid(0.5)
    walk5 = paint(Wr, X5, Y5, "walk"); cov5 = paint(Cr, X5, Y5, "cover")
    free5 = walk5 & ~cov5
    area = free5.sum() * 0.25
    print(f"[{plan}] 走れる面 {area:,.0f} m²（1 機 {area/10:,.0f} m²）・遮蔽の足元 {(walk5 & cov5).sum()*0.25:,.0f} m²・遮蔽の数 {len(Cr)}")
    R5 = np.hypot(X5, Y5)
    groups = [("コア広場 r≤50", R5 <= 50), ("広場の外〜中環の内 50<r<101", (R5 > 50) & (R5 < 101)),
              ("中環の帯 101≤r≤124（衛星込み）", (R5 >= 101) & (R5 <= 124)), ("中環の外〜外環の内 124<r<209", (R5 > 124) & (R5 < 209)),
              ("外環の帯 r≥209", R5 >= 209)]
    for g, m in groups:
        print(f"   {g:34s} {(free5 & m).sum()*0.25:9,.0f} m²")
    zone = (R5 <= 20) & free5; plaza = (R5 <= 50) & free5
    print(f"   制圧エリア（r 7〜20）{zone.sum()*0.25:,.0f} m² / 広場 {plaza.sum()*0.25:,.0f} m² → 10 機で 1 機 {plaza.sum()*0.25/10:,.0f} m²")
    ii, jj = np.where(free5)
    print(f"   外形 x {xs5[jj.min()]:.1f}〜{xs5[jj.max()]:.1f} / y {xs5[ii.min()]:.1f}〜{xs5[ii.max()]:.1f}")
    # 対称の検査（格子の上）: y → −y と x → −x
    fy = np.flipud(free5); fx = np.fliplr(free5)
    print(f"   対称（格子）: y→−y で不一致 {np.sum(fy != free5)} セル / x→−x で不一致 {np.sum(fx != free5)} セル（0.5m 格子）")

    res = 1.0
    X, Y, xs = grid(res)
    free = paint(Wr, X, Y, "walk") & ~paint(Cr, X, Y, "cover")
    P = erode(free, 2.0 / res)
    print(f"   通れるセル（2m あけ・1m 格子）{P.sum():,}")
    RT = {}
    def show(name, pts):
        L, poly = route(P, xs, res, pts, X, Y)
        if L is None:
            print(f"   {name:30s} 経路なし"); return None
        RT[name] = (L, poly)
        ds = " / ".join(f"{D(L, v, a):5.2f}" for _, v, a in ROLES)
        dc = " / ".join(f"{D(L, v, a, 1.085):5.2f}" for _, v, a in ROLES)
        print(f"   {name:30s} {L:6.1f} m  D(A/O/S/D) {ds} s ｜ +8.5% 補正 {dc} s")
        return L
    def leg(name, a, b):
        L, poly = route(P, xs, res, [a], X, Y, end=b)
        if L is None:
            print(f"   {name:30s} 経路なし"); return None
        RT[name] = (L, poly)
        ds = " / ".join(f"{(L / v + v / (2 * aa)):5.1f}" for _, v, aa in ROLES)
        print(f"   {name:30s} {L:6.1f} m  走行(A/O/S/D) {ds} s")
        return L
    print("  -- 青（拠点 A・南）")
    Lc = show("青 中央", [(0, -184)])
    Lw = show("青 西の側面（南西の衛星）", [(-7, -184), th_pt(108, 235)])
    Le = show("青 東の側面（南東の衛星）", [(7, -184), th_pt(108, 305)])
    show("中継 S → 制圧エリア", [(0, -108)])
    show("サブ拠点 W → 制圧エリア", [(-108, 0)])
    show("南西の衛星 → 制圧エリア", [th_pt(108, 235)])
    leg("青 拠点 → サブ拠点 W", (-7, -184), (-108, 0))
    leg("青 拠点 → 南西の衛星", (-7, -184), th_pt(108, 235))
    if outer:
        leg("青 拠点 → 西の門（外環）", (-7, -184), (-215, 0))
    leg("青 拠点 → 赤 拠点（中央）", (0, -184), (0, 184))
    print("  -- 赤（拠点 B・北）= y → −y の写し")
    Lc_B = show("赤 中央", [(0, 184)])
    Lw_B = show("赤 西の側面（北西の衛星）", [(-7, 184), th_pt(108, 125)])
    Le_B = show("赤 東の側面（北東の衛星）", [(7, 184), th_pt(108, 55)])
    leg("赤 拠点 → サブ拠点 W", (-7, 184), (-108, 0))
    print(f"   対称（青/赤）: 中央 {Lc:.1f}/{Lc_B:.1f}（{100*(Lc_B-Lc)/Lc:+.2f}%）・西 {Lw:.1f}/{Lw_B:.1f}（{100*(Lw_B-Lw)/Lw:+.2f}%）・東 {Le:.1f}/{Le_B:.1f}（{100*(Le_B-Le)/Le:+.2f}%）")
    print(f"   左右（西/東）: 青 {Lw:.1f}/{Le:.1f}（{100*(Le-Lw)/Lw:+.2f}%）")
    print(f"   側面の遠回り: 西 +{100*(Lw/Lc-1):.1f}% / 東 +{100*(Le/Lc-1):.1f}%")
    out = {k: [[float(xs[j]), float(xs[i])] for i, j in v[1]] for k, v in RT.items()}
    with open(f"routes_{plan}.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    try:
        from PIL import Image, ImageDraw
        S = 2; n = int(490 * S)
        a = np.zeros(walk5.shape + (3,), dtype=np.uint8)
        a[:] = (18, 16, 30)
        a[walk5] = (90, 86, 120)
        a[walk5 & cov5] = (220, 130, 60)
        a[(R5 <= 20) & free5] = (60, 140, 200)
        img = Image.fromarray(a[::-1, :, :]).resize((n, n), Image.NEAREST)
        d = ImageDraw.Draw(img)
        def px(x, y): return ((x + 245) * S, (245 - y) * S)
        cols = {"青 中央": (255, 255, 255), "青 西の側面（南西の衛星）": (255, 230, 120), "青 東の側面（南東の衛星）": (120, 200, 255),
                "赤 中央": (255, 120, 120)}
        for k, (L, poly) in RT.items():
            c = cols.get(k)
            if c:
                d.line([px(xs[j], xs[i]) for i, j in poly], fill=c, width=3)
        # 太陽の向き（西）
        d.text((10, n // 2), "SUN (W)", fill=(255, 220, 120))
        img.save(f"top_{plan}.png")
        print(f"   図 top_{plan}.png")
    except Exception as e:
        print("図なし", e)
