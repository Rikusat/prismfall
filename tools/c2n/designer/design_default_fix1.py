# -*- coding: utf-8 -*-
"""C-2N 既定案 N1「ハロー・ベイスン」（design_n1.md §1）を道具に写す。build() が c2n_kit.Board を返す。
   🔴 向き（追記 3）: 青 = 拠点 A = 南 6 時 / 赤 = 拠点 B = 北 0 時 / 太陽 = 西 9 時（sun_az 180）・仰角 32°。
   形 = 左右上下対称（南西の 1/4 + 軸の上を書き、sym で写す）。陣営の写し = B.team_mirror = "y"。
   N1 = 走れる面は全部 z 0（描画の z-fighting を避けるため 0.05〜0.12 の差だけ付ける）。高さは走れない物で出す。
   make("N2") = 別案（コア広場を −6m・8 本の口を坂）= design_alt.py から呼ぶ。make(..., giant=True) = 西の巨大構造を入れた 1 枚（Ric の裁定の候補）。"""
import math
import os
import sys

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kit")
sys.path.insert(0, KIT)
import c2n_kit as K  # noqa: E402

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


def make(variant="N1", giant=False):
    n2 = (variant == "N2")
    B = K.Board("design_alt" if n2 else "design_default",
                "別案 N2「クレーター」" if n2 else "既定案 N1「ハロー・ベイスン」")
    B.team_mirror = "y"
    B.facts = ("青の拠点 = 南（手前・6 時）・赤の拠点 = 北（奥・0 時）・太陽 = 西（9 時・仰角 32°）・"
               + ("コア広場は 6m 沈んだ闘技場（8 本の口が坂）" if n2 else "走れる面はすべて平ら")
               + "・道は空洞の上の土手道・高さ 8m の壁は無い（縁は低い柵）")
    PZ = -6.0 if n2 else 0.0          # コア広場の高さ
    zr, zl, zj, zp, zb = 0.05, 0.06, 0.08, 0.10, 0.12   # 道・環・辻の広場・コア広場・拠点（重なりの描き分け）

    # ---------------- 台地・段丘・雲海（見えだけ）
    B.deck_disc("plateau", 0, 0, 226, z=Z_TER - 0.5, depth=-Z_CLOUD + Z_TER + 0.5 + 2, mat="CLIFF", walk=False)
    B.deck_disc("terrace", 0, 0, 205, z=Z_TER, depth=0.4, mat="GRASS", walk=False)
    B.cloud(Z_CLOUD, 14000.0)

    # ---------------- 走れる面
    # コア広場（N2 = −6m の闘技場）・台地の上の円い島
    B.deck_disc("plaza", 0, 0, 50, z=PZ + zp, depth=(PZ + zp) - Z_TER, mat="PLAZA")
    # 中央レーン（南北）
    if not n2:
        B.deck_line("lane_c", 0, -176, 0, -46, 24, z0=zr, thick=TH, mat="ROAD", sym="y")
        B.piers(0, -176, 0, -46, -TH, Z_TER, 16, 22, 2.5, mat="PIER", sym="y")
    else:
        B.deck_line("lane_c", 0, -176, 0, -92, 24, z0=zr, thick=TH, mat="ROAD", sym="y")
        B.piers(0, -176, 0, -92, -TH, Z_TER, 16, 22, 2.5, mat="PIER", sym="y")
        B.deck_line("ramp_c", 0, -92, 0, -48, 24, z0=zr, z1=PZ + zp, thick=TH, mat="ROAD", sym="y")
    # 中環 R 108（幅 14）
    B.deck_ring("ring_mid", 0, 0, 101, 115, 0, 360, z=zl, thick=TH, mat="ROAD")
    for (a0, a1) in [(0, 360)]:
        arc_piers(B, "ring_pier", 0, 0, 108, a0, a1, 18, 12, 2.5, -TH, Z_TER)
    # 辻の広場: 中継（南北）・サブ拠点（東西）・衛星（斜め）= 段丘から立つ円い島
    B.deck_disc("relay", 0, -108, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="y")
    B.deck_disc("sub", -108, 0, 18, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="x")
    sx_, sy_ = th(108, 235)
    B.deck_disc("sat", sx_, sy_, 16, z=zj, depth=zj - Z_TER, mat="PLAZA", sym="xy")
    # 放射の口: 斜め（235°）・東西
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
        B.deck_line("ramp_ew", -92, 0, -48, 0, 16, z0=zr, z1=PZ + zp, thick=TH, mat="ROAD", sym="x")   # サブ拠点の円に 2m 重ねる（隙間を作らない）
    # 拠点（床はチームの色 = 写しで作らない）
    B.deck_disc("baseA", 0, -196, 26, z=zb, depth=zb - Z_TER, mat="BASE_A")
    B.deck_disc("baseB", 0, 196, 26, z=zb, depth=zb - Z_TER, mat="BASE_B")
    # 側面の道（環の弧・4 本）
    B.deck_ring("flank", FC[0], FC[1], FR - 7, FR + 7, FA0, FA1, z=zr, thick=TH, mat="ROAD", sym="xy")
    arc_piers(B, "flank_pier", FC[0], FC[1], FR, FA0 + 2, FA1 - 2, 16, 12, 2.5, -TH, Z_TER, sym="xy")

    # ---------------- 遮蔽（高さ 1.8m）と胸壁
    for ang, sym in ((270, "y"), (180, "x"), (235, "xy")):
        x, y = th(34, ang)
        B.box("plaza_cov", x, y, 10, 2, 1.8, ang + 90, PZ + zp, "COVER", sym=sym)
    B.box("lane_cov1", 0, -146, 10, 2, 1.8, 0, zr, "COVER", sym="y")
    # 2 つ目の遮蔽: N1 = y −78（平ら）/ N2 = 坂の上（y −78 の床の高さに置く）
    z_cov2 = zr if not n2 else zr + ((PZ + zp) - zr) * (92 - 78) / 44.0
    B.box("lane_cov2", 0, -78, 10, 2, 1.8, 0, z_cov2, "COVER", sym="y")
    B.box("sub_cov", -95, 0, 10, 2, 1.8, 90, zj, "COVER", sym="x")
    fa = FA_SAT + (FA_BASE - FA_SAT) * 0.35   # 側面の道の衛星寄り 35%・外側（中心寄り = R − 3.5）
    fx, fy = arcpt(FR - 3.5, fa)
    B.box("flank_cov", fx, fy, 6, 2, 1.8, fa, zr, "COVER", sym="xy")
    pa0, pa1 = FA0 + (FA1 - FA0) * 0.08, FA0 + (FA1 - FA0) * 0.92
    B.arc_boxes("parapet", FC[0], FC[1], FR + 7.75, pa0, pa1, 11, 7.8, 1.5, 1.8, z=zr, mat="WALL", sym="xy")   # 内の縁 = R + 7

    # ---------------- コア（台 r 7・結晶の山 30m・冠 r ≈ 10・RELIC）と空の光の輪
    B.deck_disc("core_dais", 0, 0, 7, z=PZ + 1.2, depth=1.1, mat="CRADLE", walk=False)
    # 🔴 直し 1（1a）: コアを盤面で最も高い結晶の山に = 芯 30 → 55m・台の半径 7.5 → 8.3（足元は r 7.5 以内 = 制圧エリア r 7〜20 を食わない）・輪の結晶 8 → 10
    B.core_spire(0, 0, PZ + 1.2, 55, 8.3, 10, seed=7, sym="xy")
    G.crystal(B.M["RELIC"], 0.0, 0.0, PZ + 12.0, 6.0, 0.8, 0.0, 0.0, sides=6, tip=0.3)
    # 空の光の輪: A = コアの中ほどを巻く（z 36・R 30）/ B = 頂の上（z 60・R 44）
    B.torus(0, 0, PZ + 36, 30, 0.7, mat="GLOW_W")
    B.torus(0, 0, PZ + 60, 44, 0.9, mat="GLOW_W")

    # ---------------- ハローの水道橋（8 弧・床板 10〜12m・走れない）と口の柱 16
    for k, (a0, a1) in enumerate(HALO_ARCS):
        B.deck_ring("halo_%d" % k, 0, 0, 75, 81, a0, a1, z=12.0, thick=2.0, mat="BRIDGE", walk=False)
        B.glow_arc(0, 0, 78, a0, a1, 12.0, w=1.2, mat="GLOW_W")
        arc_piers(B, "halo_pier", 0, 0, 78, a0, a1, 14, 3, 3, 10.0, Z_TER)
    for ang, w in SPOKES:
        half = math.degrees((w / 2 + 3) / 78.0)
        for sg in (-1, 1):
            x, y = th(78, ang + sg * (half + 1.2))
            B.pillar("pylon", x, y, 2.0, 14 - Z_TER, z=Z_TER, sides=4, tip=0.12, mat="TRIM", mirror=False)   # 直し 1: 22 → 14m（コアと高さを競わない）

    # ---------------- 標（サブ拠点・中継・衛星）と拠点の尖塔
    B.pillar("sub_mark", -128, 0, 1.5, 16 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="SUB", sym="x")
    B.pillar("relay_pylon", 16, -98, 1.0, 8 - Z_TER, z=Z_TER, sides=4, tip=0.25, mat="RELAY", sym="xy")
    px, py = th(127, 235)
    B.pillar("sat_spire", px, py, 1.5, 12 - Z_TER, z=Z_TER, sides=6, tip=0.35, mat="RES", sym="xy")
    # 拠点の尖塔: 青を作り、赤は y → −y の鏡像（形まで鏡映・材だけ違う）
    tmp = G.Mesh("tmp")
    G.crystal_cluster(tmp, 0.0, -210.0, zb, 7, 6.0, 16.0, 3.2, G.Rng(41), 18.0)   # 直し 1: 26 → 16m
    for t in range(0, len(tmp.I), 3):
        a, b, c = (tmp.P[tmp.I[t + k]] for k in range(3))
        B.M["GLOW_A"].tri_flat(a, b, c)
        B.M["GLOW_B"].tri_flat((c[0], -c[1], c[2]), (b[0], -b[1], b[2]), (a[0], -a[1], a[2]))
    for nm, cy in (("spireA", -210.0), ("spireB", 210.0)):
        B.solids.append({"name": nm, "pts": [(4 * math.cos(2 * math.pi * k / 8), cy + 4 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                         "z0": zb, "z1": 16.0})

    # ---------------- 陰の結晶列（側面の道の内側の空洞・段丘から地上 9m）= 西の太陽の影が東の道に落ちる
    for k, (cx, cy, yaw) in enumerate(SHADE):
        B.box("shade_rock", cx, cy, 8, 4, (-2.0) - Z_TER, yaw, Z_TER, "CLIFF", sym="xy")

        def one(m, cx=cx, cy=cy, k=k):
            G.crystal_cluster(m, cx, cy, -2.0, 7, 7.0, 11.0, 3.4, G.Rng(60 + k), 22.0)
        mirror_mesh(B, "CRYSTAL", one, "xy")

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

    # ---------------- 外環の水道橋（見えだけ = 走れる面に数えない）・滝・縁・雲から立つ岩・遠景
    B.deck_ring("outer_aq", 0, 0, 209, 221, 0, 360, z=0.0, thick=2.0, mat="PIER", walk=False)   # 下位 1c: 走れる環より暗い材
    arc_piers(B, "outer_pier", 0, 0, 215, 0, 360, 16, 10, 3, -2.0, Z_TER - 0.5)
    for ang in (15.0, 45.0, 75.0):
        x, y = th(227, ang)
        B.waterfall(x, y, -2.0, Z_CLOUD, 10.0, ang + 90.0, sym="xy")
    B.rim_ring(226, 56, (14, 45), (-2, 18), (16, 30), (12, 22), Z_CLOUD, seed=21, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 36, (45, 105), (-8, 14), (20, 36), (16, 28), Z_CLOUD, seed=22, tiers=2, mat="ROCK", sym="xy")
    B.rim_ring(226, 16, (200, 700), (-10, 30), (10, 20), (8, 16), Z_CLOUD, seed=24, tiers=1, mat="ROCK", sym="xy")
    B.rim_crystals(226, 16, (25, 75), (15, 25), (5, 8), seed=23, z=4.0, mat="CRYSTAL", skip_axes=(0, 90, 180, 270), sym="xy")
    B.far_ring("R1", 1600, 2200, -120, 70, 190, 720, 14, 31, "RIDGE1", sym="y")   # 第 1 段の 0.9〜1.3km は上空から「火口の壁」に見えた → 離して頂を比例で上げる（走行の框の仰角は同じ）
    B.far_ring("R2", 2800, 3600, -150, 200, 380, 540, 10, 32, "RIDGE2", sym="y")
    B.far_ring("R3", 5000, 6500, -200, 520, 900, 360, 8, 33, "RIDGE3", sym="y")
    if giant:
        # 候補（Ric の裁定・既定の絵には入れない）: 遠景の巨大構造（壊れた輪の機械）を 3.5km・方位 120° と 240°（y → −y の対 = 陣営の公平）に。
        # 真西（太陽の方位）だと v3 の構図にも走行の框にも入らない（方位が向きから 83° と 90° 離れる）ため、候補の絵では 30° 北 / 南へ振った
        m = B.M["RIDGE2"]
        for ang in (120.0, 240.0):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            cx0, cy0, cz0, Rr = 3500.0 * ca, 3500.0 * sa, 520.0, 380.0
            tx, ty = -sa, ca          # 輪の面 = 盤面の中心から見て正面
            for k in range(48):
                if 0.62 < k / 48 < 0.70:
                    continue          # 壊れた所
                a0_, a1_ = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
                p_ = [(cx0 + Rr * math.cos(t_) * tx, cy0 + Rr * math.cos(t_) * ty, cz0 + Rr * math.sin(t_)) for t_ in (a0_, a1_)]
                q_ = [(cx0 + (Rr - 70) * math.cos(t_) * tx, cy0 + (Rr - 70) * math.cos(t_) * ty, cz0 + (Rr - 70) * math.sin(t_)) for t_ in (a0_, a1_)]
                m.quad_flat(q_[0], q_[1], p_[1], p_[0])
                m.quad_flat(p_[0], p_[1], q_[1], q_[0])
            for sg in (-1.0, 1.0):
                B.box("giant_leg", cx0 + sg * 300 * tx, cy0 + sg * 300 * ty, 80, 80, 330, ang, -200, "RIDGE2", mirror=False, solid=False)

    # ---------------- 灯（昼は弱い = 拠点の色だけ）
    B.light("baseA", 0, -210, 14, (0.2, 0.45, 1.0), 400000, mirror=True, rgb_b=(1.0, 0.2, 0.3))

    # ---------------- 場所・出撃点・経路・主戦場
    B.site("core", "core", 0, 0, label="コア")
    B.site("baseA", "base", 0, -196, "A", label="拠点 青", mirror=True, label_b="拠点 赤")
    B.site("subW", "sub", -108, 0, label="サブ拠点 西")
    B.site("subE", "sub", 108, 0, label="サブ拠点 東")
    B.site("relayS", "relay", 0, -108, label="中継", sym="y")
    B.site("resSW", "res", sx_, sy_, label="衛星（資源）", sym="xy")
    for x in (0, -7, 7, -14, 14):
        B.spawn("A", x, -184, 90.0)

    def z_on(x, y):
        """経路の点の高さ（N2 の坂）"""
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
    w_pts = [(-7.0, -184.0), (-37.5, -120.5), (-38.5, -118.5), (-60.5, -90.5), (-28.5, -30.5), (-26.5, -26.5), (-25.5, -24.5), (-14.5, -13.5)]   # 内へ膨らませた弧の上の最短（1m 格子・2m あけ）
    if n2:      # 坂の始まりと終わりを経路の点に足す（勾配を数で見る）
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

    # ---------------- 空と光（design_n1.md §3b。値は描いて合わせる = 第 2 段の表）
    B.look = dict(LOOK)
    B.raster()

    # ---------------- 框
    # 下位 1b: 真南からだと赤の拠点がコアの真後ろ（大きくしたコアと光の輪で隠れる）→ 南南西（真南から西へ 25°）から中心を見る。水平線は上から約 19% のまま
    B.free_cam("v3", (-180, -390, 150), -15.0, 65.2, 75.0, kind="v3")
    B.free_cam("top", (0, 0, 900), -90.0, 90.0, 60.0, kind="aerial", ortho=860.0)
    B.drive_cam("d1", 0.0, -184.0, 90.0, label="青の出撃点 → 北")
    # 直し 2: 側面の道の拠点から 15%（弧の接線の向き）= コアが画面の中（向きの差 28.6°）。直す前 = 中ほど (∓42.6, −138.2)・119.9° / 60.1°
    B.drive_cam("d2", -15.5, -165.3, 113.8, label="西の側面（明るい道）・拠点から 15%", side="W")
    B.drive_cam("d3", 15.5, -165.3, 66.2, label="東の側面（暗い道）・拠点から 15%", side="E")
    B.drive_cam("d4", -7.5, -82.0, 90.0, label="中央レーン・コアから 82m（動画の構図・遮蔽の脇）")
    sx5, sy5 = th(100, 235)
    B.drive_cam("d5", sx5, sy5, 55.0, label="南西の衛星で向き直った所 → コア（側面の道の 2 本目の脚）")
    B.labels = [("コア", (0, 0, PZ + 56)), ("拠点 青", (0, -196, 4)), ("拠点 赤", (0, 196, 4)), ("サブ拠点 西", (-108, 0, 3)),
                ("サブ拠点 東", (108, 0, 3)), ("中継", (0, -108, 3)), ("衛星（資源）", (sx_, sy_, 3)),
                ("明るい道（西）", (-42.6, -138.2, 3)), ("暗い道（東）", (42.6, -138.2, 3)), ("水道橋の環", (-78.0, 0.0, 13))]
    return B


# 空と光（第 2 段で描いて合わせた値。初期値 = design_n1.md §3b の目標を Blender の単位へ写した推定）
LOOK = {
    "sun_az": 180.0, "sun_el": 32.0, "sun_strength": 4.0, "sun_color": [1.0, 0.82, 0.73],
    # 🔴 直し 3（1e）: 空を道より明るく（天頂 L* 42 → 55 以上）・太陽側の地平を暖かく強く・霞を薄く明るく（山の日向と影が読める）・雲海を日に照らす
    "sky_zenith": [0.26, 0.27, 0.70], "sky_horizon_sun": [1.15, 0.90, 0.78], "sky_horizon_anti": [0.42, 0.44, 0.78],
    "sky_grad_top": 0.55, "sun_glow": [1.0, 0.84, 0.66], "sun_glow_pow": 4.0, "sun_glow_k": 1.8, "sky_strength": 1.0,
    "fog_density": 0.00022, "fog_start": 80.0, "fog_color": [0.60, 0.57, 0.80], "fog_max": 0.85,
    "cloud_lo": [0.66, 0.62, 0.78], "cloud_hi": [1.0, 0.98, 1.0], "cloud_scale": 0.0035,
    "exposure": -0.9,
    "mats": {
        "ROAD": {"base": [0.20, 0.19, 0.24], "rough": 0.30, "metal": 0.0},
        "PLAZA": {"base": [0.14, 0.135, 0.17], "rough": 0.18, "metal": 0.0},
        "BRIDGE": {"base": [0.22, 0.21, 0.27], "rough": 0.45, "metal": 0.2},
        "PIER": {"base": [0.18, 0.17, 0.22], "rough": 0.6, "metal": 0.1},
        "WALL": {"base": [0.20, 0.19, 0.25], "rough": 0.45, "metal": 0.2},
        "COVER": {"base": [0.20, 0.19, 0.25], "rough": 0.45, "metal": 0.2},
        "TRIM": {"base": [0.28, 0.27, 0.34], "rough": 0.4, "metal": 0.5},
        "CLIFF": {"base": [0.22, 0.20, 0.25], "rough": 0.9, "metal": 0.0},
        "GRASS": {"base": [0.12, 0.15, 0.11], "rough": 0.9, "metal": 0.0},
        "RIDGE1": {"base": [0.34, 0.31, 0.40], "rough": 0.95, "metal": 0.0},
        "RIDGE2": {"base": [0.40, 0.37, 0.47], "rough": 0.95, "metal": 0.0},
        "RIDGE3": {"base": [0.46, 0.43, 0.54], "rough": 0.95, "metal": 0.0},
        "ROCK": {"base": [0.22, 0.20, 0.25], "rough": 0.9, "metal": 0.0},
        "CRYSTAL": {"base": [0.20, 0.11, 0.40], "rough": 0.15, "metal": 0.0, "emis": [0.55, 0.25, 1.0], "ek": 1.0},
        "CORE": {"base": [0.02, 0.06, 0.30], "rough": 0.1, "metal": 0.0, "emis": [0.03, 0.40, 1.0], "ek": 1.52},
        "BASE_A": {"base": [0.05, 0.11, 0.34], "rough": 0.3, "metal": 0.2, "emis": [0.12, 0.40, 1.0], "ek": 0.55},
        "BASE_B": {"base": [0.34, 0.05, 0.10], "rough": 0.3, "metal": 0.2, "emis": [1.0, 0.12, 0.28], "ek": 0.62},   # 赤の床は青より暗く見える = まわりとの差を揃える値
        "GLOW_A": {"emis": [0.10, 0.35, 1.0], "ek": 1.6},   # 青は AgX で明るい所の彩度が落ちやすい = 赤（1.9）と L* を揃える値
        "GLOW_B": {"emis": [1.0, 0.10, 0.25], "ek": 1.9},
        "GLOW_W": {"emis": [0.55, 0.85, 1.0], "ek": 3.0},
    },
}


def build():
    return make("N1")
