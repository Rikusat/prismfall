# -*- coding: utf-8 -*-
"""C-2N-E: 幾何の部品の手続き生成（Ric 裁定 2026-11-08・docs/78 §5b）= 遮蔽・柱・橋脚の細部・門・柵の見え。

  🔴 見えない当たりを作らない: どの形も、当たり（設計の箱・TRIM の柱と門・柵の箱）を内に含むように作る。ずれる量は下の数で持つ。
     遮蔽 = 設計の箱そのものを面取りする（面取りの分だけ当たりが見え方の外へ出る = CHAMFER_C の楔）。
     柱 = 当たりの柱（一辺 2.83m の菱形）を面が含むよう 45° に置く（下の pylon_visual）。門 = 箱の当たり（塔 8 × 7 × 44・梁 8 × 30 × 4）を形が含む。
  🔴 発注の言葉（tools/c2n/order_c2nc.md §4）をそのまま形にする: 遮蔽 "chamfered edges / thin dark gunmetal edge trims / thin white emissive inlay line"・柱 "square tapered shaft, flat top, thin dark gunmetal bands"・
     橋脚 "a few horizontal course lines, a flared capital"・門 "two massive stone towers joined by a pointed arch, flat tower tops, thin dark gunmetal bands"（城の語彙 = 狭間・切石積みは足さない = C-171）
  材の類（表は 1 つ = design_c2nc.MATS）: 石 = 元の類（COVER / TRIM）・ガンメタ = GUNMETAL・白い線 = GLOW_W。盤面の座標 m（x 東・y 北・z 上）。
"""
import math

import c2n_kit as K

CHAMFER_C = 0.06       # 遮蔽の面取り（m）= 当たりの箱から見え方の外へ出る楔の脚の長さ（10 × 2 × 1.8 の箱で 0.16%・6 × 2 × 1.8 で 0.19% = 1% の内）
LINE_H = 0.05          # 白い線の高さ（m）
LINE_DROP = 0.05       # 面取りの下の端から白い線までの間（m）
LINE_LIFT = 0.004      # 線を面から浮かせる量（m）= z ファイティングを避ける（見え方の外 0.4cm = 当たりは増やさない）
FENCE_H = 1.2          # 柵の見えの高さ（m）= 設計の 1.2m（design_n1 §1.2 ⑥）・機体の高さ（0.15〜1.0m）より上
FENCE_FOOT = 2.0       # 柵の見えの下（走る面から下へ）= 土手道の厚み（1.5〜2m）を隠す
RAIL_POST = 0.16       # 手すりの柱の断面（m）
RAIL_STEP = 2.2        # 柱の間隔（m）= 機体の幅 2m より狭い = 機体が縁に触れる所には必ず柱か横桟が見える
RAIL_TOP = (0.14, 0.12)   # 上の手すり（高さ・奥行き m）= 床 + 1.06〜1.2m
RAIL_MID = (0.08, 0.07)   # 中桟（高さ・奥行き m）= 床 + 0.50〜0.58m（機体の高さの帯の中）
RAIL_KICK = (0.10, 0.07)  # 足元の横桟（高さ・奥行き m）= 床 + 0.15〜0.25m（機体の下の端 0.15m の高さ）


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def qf(m, a, b, c, d, n):
    """四角形（n = 外向きの目安で巻きをそろえる。quad_flat は (b−a)×(c−a) が表）"""
    if _dot(_cross(_sub(b, a), _sub(c, a)), n) >= 0.0:
        m.quad_flat(a, b, c, d)
    else:
        m.quad_flat(d, c, b, a)


def tf(m, a, b, c, n):
    if _dot(_cross(_sub(b, a), _sub(c, a)), n) >= 0.0:
        m.tri_flat(a, b, c)
    else:
        m.tri_flat(c, b, a)


def _frame(x0, y0, yaw):
    """局所 (u, v, z) → 盤面の点 / 局所の向き → 盤面の向き"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def pt(u, v, z):
        return (x0 + u * c - v * s, y0 + u * s + v * c, z)

    def vec(du, dv, dz):
        return (du * c - dv * s, du * s + dv * c, dz)
    return pt, vec


def _variants_box(cx, cy, yaw, sym, mirror):
    seen, out = set(), []
    for sx, sy, suf in K._variants(K._sym(sym, mirror)):
        x0, y0 = sx * cx, sy * cy
        yw = K._map_ang(yaw, sx, sy)
        key = (round(x0, 2), round(y0, 2), round(yw % 180.0, 1))
        if key in seen:
            continue
        seen.add(key)
        out.append((x0, y0, yw, suf))
    return out


def chamfered_box(B, cx, cy, L, T, h, yaw, z, body, trim, glow, c=CHAMFER_C, skirt=0.0, mirror=False, sym=None):
    """面取りした箱 = 石の面 + ガンメタの縁（面取りの面）+ 上の縁のすぐ下の白い線（4 面を一周）。形の写しは B.box と同じ規則。
       skirt = 底を床の下へ伸ばす量（坂の上の遮蔽 = 低い側の床と箱の底のすきまを隠す。見えだけ）"""
    n_tri0 = 0
    for x0, y0, yw, _suf in _variants_box(cx, cy, yaw, sym, mirror):
        _chamfered_one(B, x0, y0, L, T, h, yw, z, body, trim, glow, c, skirt)
    return n_tri0


def _chamfered_one(B, x0, y0, L, T, h, yw, z, body, trim, glow, c, skirt):
    mb, mt, mg = B._mesh(body), B._mesh(trim), B._mesh(glow)
    pt, vec = _frame(x0, y0, yw)
    a, b = L / 2.0, T / 2.0
    zt, zc, zb = z + h, z + h - c, z - skirt
    # ---- 石の面（側面 4 + 天面）
    for su in (1, -1):
        qf(mb, pt(su * a, -b + c, zb), pt(su * a, b - c, zb), pt(su * a, b - c, zc), pt(su * a, -b + c, zc), vec(su, 0, 0))
    for sv in (1, -1):
        qf(mb, pt(-a + c, sv * b, zb), pt(a - c, sv * b, zb), pt(a - c, sv * b, zc), pt(-a + c, sv * b, zc), vec(0, sv, 0))
    qf(mb, pt(-a + c, -b + c, zt), pt(a - c, -b + c, zt), pt(a - c, b - c, zt), pt(-a + c, b - c, zt), (0, 0, 1))
    # ---- ガンメタの縁（縦の面取り 4・上の面取り 4・角の三角 4）
    for su in (1, -1):
        for sv in (1, -1):
            qf(mt, pt(su * a, sv * (b - c), zb), pt(su * (a - c), sv * b, zb), pt(su * (a - c), sv * b, zc), pt(su * a, sv * (b - c), zc), vec(su, sv, 0))
            tf(mt, pt(su * a, sv * (b - c), zc), pt(su * (a - c), sv * b, zc), pt(su * (a - c), sv * (b - c), zt), vec(su, sv, 1))
    for su in (1, -1):
        qf(mt, pt(su * a, -b + c, zc), pt(su * a, b - c, zc), pt(su * (a - c), b - c, zt), pt(su * (a - c), -b + c, zt), vec(su, 0, 1))
    for sv in (1, -1):
        qf(mt, pt(-a + c, sv * b, zc), pt(a - c, sv * b, zc), pt(a - c, sv * (b - c), zt), pt(-a + c, sv * (b - c), zt), vec(0, sv, 1))
    # ---- 白い線（面取りのすぐ下を一周・面から浮かせる = 当たりの箱の外へ 0.4cm）
    z0, z1 = zc - LINE_DROP - LINE_H, zc - LINE_DROP
    e = LINE_LIFT
    for su in (1, -1):
        qf(mg, pt(su * (a + e), -b + c, z0), pt(su * (a + e), b - c, z0), pt(su * (a + e), b - c, z1), pt(su * (a + e), -b + c, z1), vec(su, 0, 0))
    for sv in (1, -1):
        qf(mg, pt(-a + c, sv * (b + e), z0), pt(a - c, sv * (b + e), z0), pt(a - c, sv * (b + e), z1), pt(-a + c, sv * (b + e), z1), vec(0, sv, 0))


def _frustum(m, pt, vec, z0, w0_u, w0_v, z1, w1_u, w1_v):
    """四角い錐台の側面（底 z0 の半幅 w0_*・頂 z1 の半幅 w1_*）"""
    for su, sv, a0, b0, a1, b1 in ((1, 0, w0_u, w0_v, w1_u, w1_v), (-1, 0, w0_u, w0_v, w1_u, w1_v), (0, 1, w0_u, w0_v, w1_u, w1_v), (0, -1, w0_u, w0_v, w1_u, w1_v)):
        if su:
            p = [pt(su * a0, -b0, z0), pt(su * a0, b0, z0), pt(su * a1, b1, z1), pt(su * a1, -b1, z1)]
            n = vec(su, 0, (a0 - a1) / max(1e-6, z1 - z0))
        else:
            p = [pt(-a0, sv * b0, z0), pt(a0, sv * b0, z0), pt(a1, sv * b1, z1), pt(-a1, sv * b1, z1)]
            n = vec(0, sv, (b0 - b1) / max(1e-6, z1 - z0))
        qf(m, p[0], p[1], p[2], p[3], n)


def _cap(m, pt, a, b, z):
    qf(m, pt(-a, -b, z), pt(a, -b, z), pt(a, b, z), pt(-a, b, z), (0, 0, 1))


def _ring_face(m, pt, A, B_, a, b, z, nz):
    """帯の上下の小口 = 外の矩形（A, B_）と内の矩形（a, b）の間の輪（軸の中を通る面を作らない = 面が内側に残らない）"""
    for sg in (1, -1):
        qf(m, pt(sg * a, -b, z), pt(sg * A, -B_, z), pt(sg * A, B_, z), pt(sg * a, b, z), (0, 0, nz))
        qf(m, pt(-a, sg * b, z), pt(a, sg * b, z), pt(A, sg * B_, z), pt(-A, sg * B_, z), (0, 0, nz))


def _collar(m, pt, vec, zc, tall, a, b, proud):
    """四角い帯（ガンメタの帯）: 側面 + 上下の小口（輪）。軸の断面（a, b）の内は通らない"""
    z0, z1 = zc - tall / 2.0, zc + tall / 2.0
    A, B_ = a + proud, b + proud
    _frustum(m, pt, vec, z0, A, B_, z1, A, B_)
    _ring_face(m, pt, A, B_, a, b, z1, 1)
    _ring_face(m, pt, A, B_, a, b, z0, -1)


def pylon_visual(B, x, y, stone="TRIM", trim="GUNMETAL", z_base=-14.0, z_shaft=-4.0, z_top=14.0, w_bot=4.0, w_top=3.0):
    """口の柱 = 発注の比率 1:1:4.5（4 × 4 × 18m）のオベリスク。台 z_base〜z_shaft（石の柱の台）+ 細る軸 z_shaft〜z_top（頂は平ら）+ ガンメタの帯 3 本。
       🔴 yaw = 45°: 当たりの柱（TRIM の 4 角柱 = 盤面の軸に頂点が乗る菱形・内接の半幅 1.41m）を面が含むよう、当たりと同じ向きへ回す（頂の半幅 1.5 ≥ 1.41 = 見えない当たり 0）"""
    ms, mt = B._mesh(stone), B._mesh(trim)
    pt, vec = _frame(x, y, 45.0)
    h0, h1 = w_bot / 2.0, w_top / 2.0
    # 台
    _frustum(ms, pt, vec, z_base, h0, h0, z_shaft, h0, h0)
    # 軸（細る）・平らな頂（冠の結晶は頂を突き抜けて生える = crystal_gen のまま）
    _frustum(ms, pt, vec, z_shaft, h0, h0, z_top, h1, h1)
    _cap(ms, pt, h1, h1, z_top)
    # ガンメタの帯（軸の幅に合わせる）
    for zc in (z_shaft + 0.5, 3.0, 8.5):
        t = (zc - z_shaft) / (z_top - z_shaft)
        hw = h0 + (h1 - h0) * t
        _collar(mt, pt, vec, zc, 0.24, hw, hw, 0.05)


def pier_details(B, s, stone="TRIM", trim="GUNMETAL"):
    """ハローの橋脚（3 × 3 × 24m = 発注の比率 1:1:8 = PX の箱のまま・形は変えない）の細部 = 発注の言葉の "a few horizontal course lines, a flared capital with short arch springers"。
       s = 橋脚の置く物の記録（x, y, z = 底, yaw = 半径の向き, H）。細部は箱の外へ足すだけ（箱の形 PX_HALO_PIER_PIER は前と同じ）"""
    ms, mt = B._mesh(stone), B._mesh(trim)
    pt, vec = _frame(s["x"], s["y"], s["yaw"])
    z_top = s["z"] + s["H"]
    hw = s["L"] / 2.0
    # 横の目地（ガンメタの細い帯 3 本）
    for zc in (z_top - 19.0, z_top - 13.0, z_top - 7.0):
        _collar(mt, pt, vec, zc, 0.16, hw, hw, 0.03)
    # 頭の張り出し（錐台 → 平らな頂）
    zc0, zc1 = z_top - 2.6, z_top - 0.7
    wc = hw + 0.32
    _frustum(ms, pt, vec, zc0, hw, hw, zc1, wc, wc)
    _frustum(ms, pt, vec, zc1, wc, wc, z_top, wc, wc)
    _cap(ms, pt, wc, wc, z_top)
    # アーチの起点（弧の向き = 局所の v の両側へ短く張り出す楔。床板の下に収める）
    for sv in (1, -1):
        v0, v1 = wc * sv, (wc + 1.5) * sv
        u_w = hw * 0.8
        zb0, zb1 = z_top - 1.9, z_top - 0.8      # 根元の下端 → 先の下端（先ほど浅い）
        P = [(v0, zb0), (v1, zb1), (v1, z_top), (v0, z_top)]
        qf(ms, pt(-u_w, P[0][0], P[0][1]), pt(u_w, P[0][0], P[0][1]), pt(u_w, P[1][0], P[1][1]), pt(-u_w, P[1][0], P[1][1]), vec(0, 0.3 * sv, -1))   # 下面
        qf(ms, pt(-u_w, P[1][0], P[1][1]), pt(u_w, P[1][0], P[1][1]), pt(u_w, P[2][0], P[2][1]), pt(-u_w, P[2][0], P[2][1]), vec(0, sv, 0))            # 先の面
        for su in (1, -1):
            qf(ms, pt(su * u_w, P[0][0], P[0][1]), pt(su * u_w, P[1][0], P[1][1]), pt(su * u_w, P[2][0], P[2][1]), pt(su * u_w, P[3][0], P[3][1]), vec(su, 0, 0))


def rim_gate_visual(B, x=-237.0, stone="TRIM", trim="GUNMETAL", sym="x", half_w=4.0, tower_y=(8.0, 15.0), z_bot=-20.0, z_top=24.0, spring_z=10.0, apex_z=20.0, n_arc=8):
    """外環の門（30 × 8 × 24m）= 発注の言葉 "two massive stone towers joined by a pointed arch at the top, flat tower tops, thin dark gunmetal bands"（城の語彙を足さない = C-171）。
       形の位置と寸法 = 当たりの箱（塔 x ±4・y ±8〜±15・z −20〜24 / 梁 z 20〜24）を内に含む: 塔は箱そのまま・梁の下の開口の頂 = 20m（当たりの梁の下の面）。見えない当たり 0"""
    ms, mt = B._mesh(stone), B._mesh(trim)
    for sx, _sy, _suf in K._variants(sym):
        xc = sx * x
        # ---- 塔 2（箱そのまま）+ ガンメタの帯
        for sy in (1, -1):
            yc = sy * (tower_y[0] + tower_y[1]) / 2.0
            hw_t = (tower_y[1] - tower_y[0]) / 2.0
            pt, vec = _frame(xc, yc, 0.0)
            _frustum(ms, pt, vec, z_bot, half_w, hw_t, z_top, half_w, hw_t)
            _cap(ms, pt, half_w, hw_t, z_top)
            for zc in (0.8, 9.0, 17.5, 22.6):
                _collar(mt, pt, vec, zc, 0.3, half_w, hw_t, 0.06)
        # ---- 梁 = 尖った開口の上のアーチ（y−z の面の多角形 → x へ押し出し）。開口の左右 = 塔の内の面 y = ±8・頂 = apex_z（当たりの梁の下の面 20m）
        y_in = tower_y[0]
        ang_arcs = _pointed_arc(y_in, spring_z, apex_z, n_arc)
        outline = [(-y_in, z_top)] + [(y_, z_) for y_, z_ in ang_arcs] + [(y_in, z_top)]
        # 多角形の 2D の並びを反時計回り（y 右・z 上）へ
        poly2d = list(reversed(outline)) if _signed_area(outline) < 0 else outline
        tris = K._ear_clip(poly2d)
        for sf, xf in ((1, xc + half_w), (-1, xc - half_w)):
            for t in tris:
                a, b, c = (poly2d[i] for i in t)
                tf(ms, (xf, a[0], a[1]), (xf, b[0], b[1]), (xf, c[0], c[1]), (sf, 0, 0))
        # 梁の上の面（塔の頭の高さ = 平ら）・開口の内の面（アーチの下の面）
        qf(ms, (xc - half_w, -y_in, z_top), (xc + half_w, -y_in, z_top), (xc + half_w, y_in, z_top), (xc - half_w, y_in, z_top), (0, 0, 1))
        for k in range(len(ang_arcs) - 1):
            (y0, z0), (y1, z1) = ang_arcs[k], ang_arcs[k + 1]
            # 開口の面は下向き（開口の中心 = y 0・下へ）
            nz = -abs(y1 - y0)
            ny = z1 - z0
            n = (0.0, ny if (ny * (y0 + y1)) < 0 else -ny, nz)
            qf(ms, (xc - half_w, y0, z0), (xc + half_w, y0, z0), (xc + half_w, y1, z1), (xc - half_w, y1, z1), n)
        # 開口の縁のガンメタの帯（アーチの正面と背面の縁 = 細い帯）
        for xf, sg in ((xc + half_w + 0.03, 1), (xc - half_w - 0.03, -1)):
            for k in range(len(ang_arcs) - 1):
                (y0, z0), (y1, z1) = ang_arcs[k], ang_arcs[k + 1]
                dy, dz = y1 - y0, z1 - z0
                L_ = max(1e-6, math.hypot(dy, dz))
                # 帯 = 開口の縁から内へ 0.35m（アーチの面の中へ）
                ox, oz = 0.35 * (-dz) / L_, 0.35 * (dy) / L_
                if (oz < 0.0):
                    ox, oz = -ox, -oz
                qf(mt, (xf, y0, z0), (xf, y1, z1), (xf, y1 + ox, z1 + oz), (xf, y0 + ox, z0 + oz), (sg, 0, 0))


def _signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def _pointed_arc(y_in, z_s, z_a, n):
    """尖った開口の縁（左の端 (−y_in, z_s) → 頂 (0, z_a) → 右の端 (y_in, z_s)）。左半分 = 中心を右へずらした円弧（頂で折れる = 尖る）"""
    # 円の中心 (c, z_s)・半径 R が (−y_in, z_s) と (0, z_a) を通る: (y_in + c)² = c² + H² → c = (H² − y_in²) / (2 y_in)
    H = z_a - z_s
    c = (H * H - y_in * y_in) / (2.0 * y_in)
    R = y_in + c
    a0 = math.atan2(0.0, -y_in - c)      # 左の端の角
    a1 = math.atan2(H, -c)               # 頂の角
    if a0 < a1:
        a0 += 2.0 * math.pi
    left = []
    for k in range(n + 1):
        t = k / float(n)
        a = a0 + (a1 - a0) * t
        left.append((c + R * math.cos(a), z_s + R * math.sin(a)))
    left[0] = (-y_in, z_s)
    left[-1] = (0.0, z_a)
    right = [(-y_, z_) for y_, z_ in reversed(left[:-1])]
    return left + right


def fence_wall(B, seg, stone="WALL", trim="GUNMETAL"):
    """柵の見え（走れる面の縁の 1 枚の箱）= 箱と同じ足跡（長さ・厚み・向き）・内の面（走れる側）= 当たりの内の面。
       高さ = 床 + FENCE_H（機体の高さ 0.15〜1.0m の上）・下 = 床 − FENCE_FOOT。床は箱の両端の走れる面の高さ（seg の z_a・z_b）= 坂に沿う。
       🔴 当たりは変えない（柵の箱は別のまま）= これは見えだけ。"""
    ms, mt = B._mesh(stone), B._mesh(trim)
    a = math.radians(seg["yaw"])
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux            # 左 = 走れる側（export_ue.fences と同じ向き）
    h = seg["len"] / 2.0
    t = seg["thick"] / 2.0
    cx, cy = seg["cx"], seg["cy"]
    za, zb = seg["z_a"], seg["z_b"]
    P = {}
    for ks, sg_u in ((0, -1), (1, 1)):
        for kn, sg_n in ((0, 1), (1, -1)):     # kn 0 = 内（走れる側）・1 = 外
            x_ = cx + ux * h * sg_u + nx * t * sg_n
            y_ = cy + uy * h * sg_u + ny * t * sg_n
            P[(ks, kn)] = (x_, y_)
    def V(ks, kn, z):
        return (P[(ks, kn)][0], P[(ks, kn)][1], z)
    ztop = lambda ks: (za if ks == 0 else zb) + FENCE_H        # noqa: E731
    zbot = lambda ks: (za if ks == 0 else zb) - FENCE_FOOT     # noqa: E731
    # 内の面・外の面・両端の小口・天面（天面の外寄りの半分をガンメタで縁取る = 面取りの言葉）
    qf(ms, V(0, 0, zbot(0)), V(1, 0, zbot(1)), V(1, 0, ztop(1)), V(0, 0, ztop(0)), (nx, ny, 0))
    qf(ms, V(0, 1, zbot(0)), V(1, 1, zbot(1)), V(1, 1, ztop(1)), V(0, 1, ztop(0)), (-nx, -ny, 0))
    qf(ms, V(0, 1, zbot(0)), V(0, 0, zbot(0)), V(0, 0, ztop(0)), V(0, 1, ztop(0)), (-ux, -uy, 0))
    qf(ms, V(1, 0, zbot(1)), V(1, 1, zbot(1)), V(1, 1, ztop(1)), V(1, 0, ztop(1)), (ux, uy, 0))
    qf(mt, V(0, 0, ztop(0)), V(1, 0, ztop(1)), V(1, 1, ztop(1)), V(0, 1, ztop(0)), (0, 0, 1))


def _box_local(m, P, u0, u1, n0, n1, za0, za1, zb0, zb1):
    """長手 u（0〜1 の割合）× 奥行き n（内の面からの距離 m）× 高さ（端 a の za0〜za1 / 端 b の zb0〜zb1 = 坂に沿う）の箱。P(u_frac, n, z) → 盤面の点"""
    def V(u, n, z0, z1, top):
        z = (z0 if not top else z1)
        return P(u, n, z)
    corners = {}
    for ui, u in ((0, u0), (1, u1)):
        za = za0 + (zb0 - za0) * u
        zt = za1 + (zb1 - za1) * u
        for ni, n in ((0, n0), (1, n1)):
            corners[(ui, ni, 0)] = P(u, n, za)
            corners[(ui, ni, 1)] = P(u, n, zt)
    c = corners
    up = (0.0, 0.0, 1.0)
    qf(m, c[(0, 0, 1)], c[(1, 0, 1)], c[(1, 1, 1)], c[(0, 1, 1)], up)
    qf(m, c[(0, 0, 0)], c[(1, 0, 0)], c[(1, 0, 1)], c[(0, 0, 1)], P.inward)
    qf(m, c[(0, 1, 0)], c[(1, 1, 0)], c[(1, 1, 1)], c[(0, 1, 1)], P.outward)
    qf(m, c[(0, 0, 0)], c[(0, 1, 0)], c[(0, 1, 1)], c[(0, 0, 1)], P.back)
    qf(m, c[(1, 0, 0)], c[(1, 1, 0)], c[(1, 1, 1)], c[(1, 0, 1)], P.fwd)


class _SegFrame:
    """柵の箱 1 枚の局所: u = 長手の割合（0 = 端 a・1 = 端 b）・n = 内の面（走れる側）から外へ m"""

    def __init__(self, seg):
        a = math.radians(seg["yaw"])
        self.ux, self.uy = math.cos(a), math.sin(a)
        self.nx, self.ny = -self.uy, self.ux          # 左 = 走れる側
        self.h = seg["len"] / 2.0
        self.t = seg["thick"] / 2.0
        self.cx, self.cy = seg["cx"], seg["cy"]
        self.inward = (self.nx, self.ny, 0.0)
        self.outward = (-self.nx, -self.ny, 0.0)
        self.back = (-self.ux, -self.uy, 0.0)
        self.fwd = (self.ux, self.uy, 0.0)

    def __call__(self, u, n, z):
        s = -self.h + 2.0 * self.h * u
        d = self.t - n                                  # 内の面 = +t（走れる側）
        return (self.cx + self.ux * s + self.nx * d, self.cy + self.uy * s + self.ny * d, z)


def fence_rail(B, seg, trim="GUNMETAL", glow="GLOW_W"):
    """柵の見え（手すり）= 細い柱 + 上の手すり + 中桟。内の面（走れる側の縁 = 当たる面）に沿って立てる = 当たる面の位置が見える・向こうは見通せる。
       🔴 当たりは変えない（柵の箱は別のまま）。体積では箱の大半が見えの外（柱のすきま）= 名指しする（cc_invisible_check）"""
    m = B._mesh(trim)
    P = _SegFrame(seg)
    za, zb = seg["z_a"], seg["z_b"]
    L = seg["len"]
    n_post = max(2, int(round(L / RAIL_STEP)) + 1)
    pw = RAIL_POST / max(1e-6, L)                       # 柱の幅（割合）
    for k in range(n_post):
        u = min(max(k / float(n_post - 1), pw / 2.0), 1.0 - pw / 2.0)
        _box_local(m, P, u - pw / 2.0, u + pw / 2.0, 0.0, RAIL_POST, za, za + FENCE_H, zb, zb + FENCE_H)
    _box_local(m, P, 0.0, 1.0, 0.0, RAIL_TOP[1], za + FENCE_H - RAIL_TOP[0], za + FENCE_H, zb + FENCE_H - RAIL_TOP[0], zb + FENCE_H)
    _box_local(m, P, 0.0, 1.0, 0.0, RAIL_MID[1], za + 0.50, za + 0.50 + RAIL_MID[0], zb + 0.50, zb + 0.50 + RAIL_MID[0])
    _box_local(m, P, 0.0, 1.0, 0.0, RAIL_KICK[1], za + 0.15, za + 0.15 + RAIL_KICK[0], zb + 0.15, zb + 0.15 + RAIL_KICK[0])
    # 🔴 C-2N-E 敵対的レビュー 9: 手すりが「描画の継ぎ目」の線にしか見えなかった → 上の手すりの天面に細い白い発光の線（道の縁の光の線と同じ言葉 = 縁の合図）
    mg = B._mesh(glow)
    w0, w1 = 0.5 * RAIL_TOP[1] - 0.025, 0.5 * RAIL_TOP[1] + 0.025
    qf(mg, P(0.0, w0, za + FENCE_H + 0.004), P(1.0, w0, zb + FENCE_H + 0.004), P(1.0, w1, zb + FENCE_H + 0.004), P(0.0, w1, za + FENCE_H + 0.004), (0.0, 0.0, 1.0))
    return n_post
