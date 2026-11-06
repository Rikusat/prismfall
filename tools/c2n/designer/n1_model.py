# -*- coding: utf-8 -*-
"""C-2N 第 1 段の計算（最終）: 盤面 N1（既定）の配置 → 面積・経路・対称・影。
🔴 向き: 青 = 拠点 A = 6 時（南）/ 赤 = 拠点 B = 0 時（北）/ 太陽 = 9 時（西）・仰角 32°。
座標: m・原点 = コア・x 東・y 北・角度 = 東 0 反時計回り。写し: (mx, my) = 1 で x → −x / y → −y も置く。
"""
import math, sys, json
import numpy as np
from n1_layout import grid, erode, dijkstra, pull, plen, los, to_idx, route, D, ROLES
from arcgeom import arc_through

SUN_EL = 32.0

def th_pt(r, th):
    t = math.radians(th); return (r * math.cos(t), r * math.sin(t))

# 側面の道（青の西 = 南西の衛星へ）の円弧: 弦の膨らみ 8m（外 = 西）
P1 = (-9.4, -180.0); P2 = th_pt(108, 235)
_d = (P2[0] - P1[0], P2[1] - P1[1]); _n = math.hypot(*_d)
OUTW = (-_d[1] / _n, _d[0] / _n) if (-_d[1] / _n) < 0 else (_d[1] / _n, -_d[0] / _n)
FC, FR, FA0, FA1, FCH, FL = arc_through(P1, P2, 8.0, OUTW)
SHADE_T = (0.30, 0.43, 0.56, 0.70)   # 衛星 0 → 拠点 1。空洞に置ける区間 t 0.28〜0.77（走れる面と重ならない）
SHADE_H = 9.0
SPOKES = [(90, 24), (270, 24), (0, 16), (180, 16), (55, 14), (125, 14), (235, 14), (305, 14)]  # (向き, 幅)

def build(outer_walk=False):
    W, C, O = [], [], []   # 走れる面 / 遮蔽（機体を止める）/ 影を落とす物（走れない立体・見えのため）
    W.append(("disc", "plaza", 0, 0, 50, 0, 0))
    C.append(("cdisc", "core", 0, 0, 7, 30, 0, 0))
    O.append(("odisc", "core_spire", 0, 0, 7, 0, 30, 0, 0))
    O.append(("odisc", "core_crown", 0, 0, 12, 14, 24, 0, 0))
    for th in (270, 180, 235):
        x, y = th_pt(34, th)
        C.append(("cbox", f"plaza_cov_{th}", x, y, 10, 2, th + 90, 1.8, 1 if th != 270 else 0, 1 if th != 180 else 0))
    W.append(("rect", "lane_c", -12, -176, 12, -46, 0, 1))
    C.append(("cbox", "lane_c_cov1", 0, -146, 10, 2, 0, 1.8, 0, 1))
    C.append(("cbox", "lane_c_cov2", 0, -78, 10, 2, 0, 1.8, 0, 1))
    W.append(("arc", "ring_mid", 0, 0, 101, 115, 0, 360, 0, 0))
    W.append(("disc", "relay", 0, -108, 16, 0, 1))
    O.append(("odisc", "relay_pylon", 16, -98, 1.0, 0, 8, 1, 1))   # 辻の四隅の空洞（走れる面の外）
    W.append(("disc", "sub", -108, 0, 18, 1, 0))
    C.append(("cbox", "sub_cov", -95, 0, 10, 2, 90, 1.8, 1, 0))
    O.append(("odisc", "sub_mark", -128, 0, 1.5, 0, 16, 1, 0))     # サブ拠点の広場の外（空洞）
    x, y = th_pt(108, 235)
    W.append(("disc", "sat", x, y, 16, 1, 1))
    xs_, ys_ = th_pt(127, 235)                                      # 衛星の広場の外（空洞）
    O.append(("odisc", "sat_spire", xs_, ys_, 1.5, 0, 12, 1, 1))
    x0, y0 = th_pt(46, 235); x1, y1 = th_pt(110, 235)
    W.append(("line", "spoke_d", x0, y0, x1, y1, 14, 1, 1))
    W.append(("rect", "spoke_ew", -92, -8, -46, 8, 1, 0))
    W.append(("disc", "base", 0, -196, 26, 0, 1))
    C.append(("cdisc", "base_spire", 0, -210, 4, 26, 0, 1))
    O.append(("odisc", "base_spire", 0, -210, 4, 0, 26, 0, 1))
    # 側面の道 = 環の弧
    W.append(("arc", "flank", FC[0], FC[1], FR - 7, FR + 7, FA0, FA1, 1, 1))
    # 側面の道の中ほどの低い遮蔽: 外側寄り（内側に 7.5m の通り道）・半径方向に 6m・厚さ 2m
    C.append(("cbox", "flank_cov", *th_pt_c(FC, FR + 3.5, (FA0 + FA1) / 2), 6, 2, (FA0 + FA1) / 2, 1.8, 1, 1))
    # 胸壁: 側面の道の内側の縁（r = FR−7 の内側 1m）・高さ 1.8m・弧の 8%〜92%（両端 = 拠点の出口と衛星の口は開ける）
    C.append(("carc", "flank_parapet", FC[0], FC[1], FR - 8.5, FR - 7, FA0 + (FA1 - FA0) * 0.08, FA0 + (FA1 - FA0) * 0.92, 1.8, 1, 1))
    # 陰の結晶列: 側面の道の内側（中心 FC の側）に 6 群・弧に沿って 8m × 4m・高さ 10m
    for k, t in enumerate(SHADE_T):
        a = FA0 + (FA1 - FA0) * t
        cx, cy = th_pt_c(FC, FR - 7 - 4.5, a)
        O.append(("obox", f"shade_cr{k}", cx, cy, 8, 4, a + 90, -14, SHADE_H, 1, 1))   # 段丘 z −14 から地上 9m（影に効くのは地上の部分）
    # ハローの水道橋（r 75〜81・床板 10〜12m）= 8 つの口の間の 8 弧。口の幅 + 6m を空ける
    gaps = []
    for th, w in SPOKES:
        half = math.degrees((w / 2 + 3) / 78)
        gaps.append((th - half, th + half))
        for sgn in (-1, 1):
            O.append(("odisc", f"pylon_{th}_{sgn}", *th_pt(78, th + sgn * (half + 1.2)), 2.0, 0, 22, 0, 0))
    gaps.sort()
    for i in range(len(gaps)):
        a0 = gaps[i][1]; a1 = gaps[(i + 1) % len(gaps)][0]
        if a1 < a0: a1 += 360
        O.append(("oarc", f"halo_arc_{i}", 0, 0, 75, 81, a0, a1, 10, 12, 0, 0))
    if outer_walk:
        W.append(("arc", "ring_out", 0, 0, 209, 221, 0, 360, 0, 0))
        W.append(("disc", "gate", -215, 0, 18, 1, 0))
        W.append(("rect", "spoke_ew_out", -200, -6, -120, 6, 1, 0))
    return W, C, O

def th_pt_c(C, r, th):
    t = math.radians(th); return (C[0] + r * math.cos(t), C[1] + r * math.sin(t))

def mxr(r):
    k = r[0]; n = r[1] + "_x"
    if k == "disc":  return (k, n, -r[2], r[3], r[4], 0, 0)
    if k == "rect":  return (k, n, -r[4], r[3], -r[2], r[5], 0, 0)
    if k == "line":  return (k, n, -r[2], r[3], -r[4], r[5], r[6], 0, 0)
    if k in ("arc",):  return (k, n, -r[2], r[3], r[4], r[5], 180 - r[7], 180 - r[6], 0, 0)
    if k == "cdisc": return (k, n, -r[2], r[3], r[4], r[5], 0, 0)
    if k == "cbox":  return (k, n, -r[2], r[3], r[4], r[5], 180 - r[6], r[7], 0, 0)
    if k == "carc":  return (k, n, -r[2], r[3], r[4], r[5], 180 - r[7], 180 - r[6], r[8], 0, 0)
    if k == "odisc": return (k, n, -r[2], r[3], r[4], r[5], r[6], 0, 0)
    if k == "obox":  return (k, n, -r[2], r[3], r[4], r[5], 180 - r[6], r[7], r[8], 0, 0)
    if k == "oarc":  return (k, n, -r[2], r[3], r[4], r[5], 180 - r[7], 180 - r[6], r[8], r[9], 0, 0)
def myr(r):
    k = r[0]; n = r[1] + "_y"
    if k == "disc":  return (k, n, r[2], -r[3], r[4], 0, 0)
    if k == "rect":  return (k, n, r[2], -r[5], r[4], -r[3], 0, 0)
    if k == "line":  return (k, n, r[2], -r[3], r[4], -r[5], r[6], 0, 0)
    if k == "arc":   return (k, n, r[2], -r[3], r[4], r[5], -r[7], -r[6], 0, 0)
    if k == "cdisc": return (k, n, r[2], -r[3], r[4], r[5], 0, 0)
    if k == "cbox":  return (k, n, r[2], -r[3], r[4], r[5], -r[6], r[7], 0, 0)
    if k == "carc":  return (k, n, r[2], -r[3], r[4], r[5], -r[7], -r[6], r[8], 0, 0)
    if k == "odisc": return (k, n, r[2], -r[3], r[4], r[5], r[6], 0, 0)
    if k == "obox":  return (k, n, r[2], -r[3], r[4], r[5], -r[6], r[7], r[8], 0, 0)
    if k == "oarc":  return (k, n, r[2], -r[3], r[4], r[5], -r[7], -r[6], r[8], r[9], 0, 0)
def expand(rows):
    out = []
    for r in rows:
        mx, my = r[-2], r[-1]
        out.append(r)
        if mx: out.append(mxr(r))
        if my: out.append(myr(r))
        if mx and my: out.append(myr(mxr(r)))
    return out

def fp(r, X, Y):
    """足元の形（2D）のマスク"""
    k = r[0]
    if k in ("disc", "cdisc", "odisc"):
        return (X - r[2]) ** 2 + (Y - r[3]) ** 2 <= r[4] ** 2
    if k == "rect":
        return (X >= min(r[2], r[4])) & (X <= max(r[2], r[4])) & (Y >= min(r[3], r[5])) & (Y <= max(r[3], r[5]))
    if k == "line":
        _, nm, x0, y0, x1, y1, w, *_ = r
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
        return (X - (x0 + t * dx)) ** 2 + (Y - (y0 + t * dy)) ** 2 <= (w / 2) ** 2
    if k in ("arc", "oarc", "carc"):
        cx, cy, ri, ro, t0, t1 = r[2], r[3], r[4], r[5], r[6], r[7]
        R = np.hypot(X - cx, Y - cy)
        T = (np.degrees(np.arctan2(Y - cy, X - cx)) + 360) % 360
        if (t1 - t0) >= 360:
            ina = np.ones_like(R, dtype=bool)
        else:
            a0, a1 = t0 % 360, t1 % 360
            ina = ((T >= a0) & (T <= a1)) if a0 <= a1 else ((T >= a0) | (T <= a1))
        return (R >= ri) & (R <= ro) & ina
    if k in ("cbox", "obox"):
        cx, cy, L, Tk, ang = r[2], r[3], r[4], r[5], r[6]
        a = math.radians(ang)
        u = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a)
        v = -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
        return (np.abs(u) <= L / 2) & (np.abs(v) <= Tk / 2)
    raise ValueError(k)

def zr(r):
    k = r[0]
    if k == "cdisc": return (0.0, r[5])
    if k == "cbox":  return (0.0, r[7])
    if k == "carc":  return (0.0, r[8])
    if k == "odisc": return (r[5], r[6])
    if k == "obox":  return (r[7], r[8])
    if k == "oarc":  return (r[8], r[9])

def shade_mask(occ, X, Y, res, sun_az_deg=180.0, el=SUN_EL):
    """太陽（方位 sun_az・仰角 el）の影。z=0 の点 P から太陽へ向かう光線が、高さ [z0, z1] の柱に当たるか。
    水平の進み u ∈ [z0/tan, z1/tan] の範囲で、足元の形を太陽と逆向きにずらして重ねる。"""
    S = np.zeros(X.shape, dtype=bool)
    sx, sy = math.cos(math.radians(sun_az_deg)), math.sin(math.radians(sun_az_deg))
    te = math.tan(math.radians(el))
    for r in occ:
        z0, z1 = zr(r)
        if z1 <= 0.3:
            continue
        F = fp(r, X, Y)
        if not F.any():
            continue
        u0, u1 = max(z0, 0.0) / te, z1 / te
        n = max(2, int((u1 - u0) / (res * 0.5)) + 1)
        for k in range(n + 1):
            u = u0 + (u1 - u0) * k / n
            # P が影 ⇔ P + u·(sx, sy) が足元 F の中 ⇔ F を −u·(sx, sy) ずらした所に P
            di = -u * sy / res; dj = -u * sx / res
            ii, jj = int(round(di)), int(round(dj))
            S |= np.roll(np.roll(F, ii, axis=0), jj, axis=1)
    return S

def main(plan="N1"):
    outer = plan == "N1R"
    Wr, Cr, Or = build(outer_walk=outer)
    Wr, Cr, Or = expand(Wr), expand(Cr), expand(Or)
    res5 = 0.5
    X5, Y5, xs5 = grid(res5)
    walk5 = np.zeros(X5.shape, dtype=bool)
    named = {}
    for r in Wr:
        m = fp(r, X5, Y5); walk5 |= m; named.setdefault(r[1], m)
    cov5 = np.zeros(X5.shape, dtype=bool)
    for r in Cr:
        cov5 |= fp(r, X5, Y5)
    free5 = walk5 & ~cov5
    R5 = np.hypot(X5, Y5)
    area = free5.sum() * res5 ** 2
    print(f"[{plan}] 走れる面 {area:,.0f} m²（1 機 {area/10:,.0f} m²）・遮蔽 {len(Cr)} 基（足元 {(walk5 & cov5).sum()*res5**2:,.0f} m²）・影を落とす立体 {len(Or)}")
    for g, m in (("コア広場 r≤50", R5 <= 50), ("広場の外〜中環の内 50<r<101", (R5 > 50) & (R5 < 101)),
                 ("中環の帯 101≤r≤124", (R5 >= 101) & (R5 <= 124)), ("中環の外 124<r<209", (R5 > 124) & (R5 < 209)), ("外環の帯 r≥209", R5 >= 209)):
        print(f"   {g:30s} {(free5 & m).sum()*res5**2:9,.0f} m²")
    zone = (R5 <= 20) & free5
    plaza = (R5 <= 50) & free5
    print(f"   制圧エリア {zone.sum()*res5**2:,.0f} m² ｜ 広場 {plaza.sum()*res5**2:,.0f} m² → 10 機で 1 機 {plaza.sum()*res5**2/10:,.0f} m²")
    ii, jj = np.where(free5)
    print(f"   外形（走れる面）x {xs5[jj.min()]:.1f}〜{xs5[jj.max()]:.1f} / y {xs5[ii.min()]:.1f}〜{xs5[ii.max()]:.1f}")
    print(f"   対称（0.5m 格子）: y→−y の不一致 {np.sum(np.flipud(free5) != free5)} セル / x→−x の不一致 {np.sum(np.fliplr(free5) != free5)} セル")
    print(f"   側面の道の弧: 中心 ({FC[0]:.2f}, {FC[1]:.2f})・R {FR:.2f}（幅 14 → {FR-7:.2f}〜{FR+7:.2f}）・角 {FA0:.2f}→{FA1:.2f}°・弧長 {FL:.1f} m（弦 {FCH:.1f}）")

    # 影（太陽 = 西・仰角 32°）と、δ = ±1° のずれ
    regions = {
        "青 西の側面の道": named["flank"], "青 東の側面の道": named["flank_x"],
        "赤 西の側面の道": named["flank_y"], "赤 東の側面の道": named["flank_x_y"],
        "青 中央レーン": named["lane_c"], "赤 中央レーン": named["lane_c_y"],
        "広場（r≤50）": (R5 <= 50) & free5, "制圧エリア": zone,
        "青 拠点": named["base"], "赤 拠点": named["base_y"],
        "サブ拠点 W（西）": named["sub"], "サブ拠点 E（東）": named["sub_x"],
    }
    for az, lab in ((180.0, "δ 0°"), (181.0, "δ +1°"), (179.0, "δ −1°")):
        S = shade_mask(Or + Cr, X5, Y5, res5, az, SUN_EL)
        S &= free5
        tot = free5.sum()
        print(f"   影（{lab}）: 走れる面の {100*S.sum()/tot:.1f}% が影")
        for nm, m in regions.items():
            mm = m & free5
            print(f"      {nm:18s} 影 {100*(S & mm).sum()/max(1, mm.sum()):5.1f}%")
        if az == 180.0:
            S0 = S
    # 図
    try:
        from PIL import Image, ImageDraw
        a = np.zeros(walk5.shape + (3,), dtype=np.uint8); a[:] = (16, 14, 28)
        oc = np.zeros(walk5.shape, dtype=bool)
        for r in Or: oc |= fp(r, X5, Y5)
        a[oc & ~walk5] = (70, 50, 110)
        a[free5] = (150, 145, 175)
        a[S0] = (90, 86, 112)
        a[walk5 & cov5] = (230, 140, 60)
        a[oc & walk5] = (190, 120, 255)
        a[zone & ~S0] = (90, 170, 230); a[zone & S0] = (55, 105, 150)
        img = Image.fromarray(a[::-1, :, :]).resize((980, 980), Image.NEAREST)
        d = ImageDraw.Draw(img)
        d.text((8, 470), "SUN W 32deg", fill=(255, 220, 120))
        d.text((470, 950), "BLUE (A) 6", fill=(120, 180, 255)); d.text((470, 20), "RED (B) 0", fill=(255, 120, 120))
        img.save(f"top_{plan}_shade.png")
        print(f"   図 top_{plan}_shade.png")
    except Exception as e:
        print("図なし", e)

    # 経路（1m 格子・2m あけ）
    res = 1.0
    X, Y, xs = grid(res)
    walk = np.zeros(X.shape, dtype=bool)
    for r in Wr: walk |= fp(r, X, Y)
    cov = np.zeros(X.shape, dtype=bool)
    for r in Cr: cov |= fp(r, X, Y)
    P = erode(walk & ~cov, 2.0)
    RT = {}
    def show(name, pts, end=None):
        L, poly = route(P, xs, res, pts, X, Y, end=end)
        if L is None:
            print(f"   {name:30s} 経路なし"); return None
        RT[name] = (L, poly)
        if end is None:
            ds = " / ".join(f"{D(L, v, a):5.2f}" for _, v, a in ROLES)
            dc = " / ".join(f"{D(L, v, a, 1.085):5.2f}" for _, v, a in ROLES)
            print(f"   {name:30s} {L:6.1f} m ｜ D(A/O/S/D) {ds} s ｜ +8.5% {dc} s")
        else:
            ds = " / ".join(f"{(L / v + v / (2 * a)):5.1f}" for _, v, a in ROLES)
            print(f"   {name:30s} {L:6.1f} m ｜ 走行(A/O/S/D) {ds} s")
        return L
    print("  -- 経路（出撃点 → 制圧エリアの縁 r=20）")
    Lc = show("青 中央", [(0, -184)])
    Lw = show("青 西の側面（南西の衛星）", [(-7, -184), th_pt(108, 235)])
    Le = show("青 東の側面（南東の衛星）", [(7, -184), th_pt(108, 305)])
    Lc2 = show("赤 中央", [(0, 184)])
    Lw2 = show("赤 西の側面（北西の衛星）", [(-7, 184), th_pt(108, 125)])
    Le2 = show("赤 東の側面（北東の衛星）", [(7, 184), th_pt(108, 55)])
    show("中継 S → 制圧エリア", [(0, -108)])
    show("サブ拠点 W → 制圧エリア", [(-108, 0)])
    show("南西の衛星 → 制圧エリア", [th_pt(108, 235)])
    show("青 拠点 → サブ拠点 W", [(-7, -184)], end=(-108, 0))
    show("青 拠点 → サブ拠点 E", [(7, -184)], end=(108, 0))
    show("赤 拠点 → サブ拠点 W", [(-7, 184)], end=(-108, 0))
    show("青 拠点 → 南西の衛星", [(-7, -184)], end=th_pt(108, 235))
    show("青 拠点 → 赤 拠点", [(0, -184)], end=(0, 184))
    if outer:
        show("青 拠点 → 西の門（外環）", [(-7, -184)], end=(-215, 0))
    print(f"   対称 青/赤: 中央 {Lc:.1f}/{Lc2:.1f}（{100*(Lc2/Lc-1):+.2f}%）・西 {Lw:.1f}/{Lw2:.1f}（{100*(Lw2/Lw-1):+.2f}%）・東 {Le:.1f}/{Le2:.1f}（{100*(Le2/Le-1):+.2f}%）")
    print(f"   左右 西/東（青）: {Lw:.1f}/{Le:.1f}（{100*(Le/Lw-1):+.2f}%）｜ 側面の遠回り 西 +{100*(Lw/Lc-1):.1f}% / 東 +{100*(Le/Lc-1):.1f}%")
    with open(f"routes_{plan}.json", "w", encoding="utf-8") as f:
        json.dump({k: [[float(xs[j]), float(xs[i])] for i, j in v[1]] for k, v in RT.items()}, f, ensure_ascii=False)
    # 経路の折れ線（第 2 段の route 行の素）
    for k in ("青 中央", "青 西の側面（南西の衛星）", "青 東の側面（南東の衛星）"):
        if k in RT:
            pts = RT[k][1]
            print(f"   route {k}: " + " ; ".join(f"{xs[j]:.0f},{xs[i]:.0f}" for i, j in pts))
    return Wr, Cr, Or

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "N1")
