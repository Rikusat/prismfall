# -*- coding: utf-8 -*-
"""C-2P 段 1: 盤面 B「ハロー・ベイスン」の増築（Ric の判定 2026-11-15・docs/78 §5c.4）。土台 = design_c2nc.py（読み込んで作り変える・c2nc は 1 文字も変えない）。
   build() が盤面の全部を返す。変えた所:
     コア = 結晶の輪（内部をくり抜く）: 内部 r 31・輪 r 31〜39・地上の入口 4（北・南・東・西・幅 12m）・台 2 段は無くす・内部が制圧エリア。
            闘技場の低い遮蔽 8 は外し、内部の対角に 4 つ置く。空の光の輪 A / B と床の光の線は置き直す。
     中州 2（西 = 南西〔青の側〕・北西〔赤の側〕）+ 入口の橋 + 宙に浮くレリックの置き場（B.relics）。
     可動橋 2（東 = 南東〔青の側〕・北東〔赤の側〕）: 葉は倒れた姿で書く（類 BR_<名>_LEAF ほか）・回す軸は B.bridges。先の端 r 20（落とし口の真下 = 内部の床）。
     外環ほかの縁 = 縁石（高さ 0.10m = 浮き 0.15m より低い・当たり無し・類 KERB）+ 今の縁の白い線（外環は元から在る）。見える腰壁は設計では置かない。
     場所 = 案 B: kind sub は中州 2 つ・今の東西の広場は kind court。
   約束（実装役の kit / C++ とつなぐ形）= B.bridges・B.placeholders・B.relics・B.isles・B.class_info・B.loops_extra（design_c2p.md の先頭を見ること）。
   検査の行 = [C2P-…]（make() が印字・B.c2p_lines）。環境変数 C2P_FAST=1 で重い検査（影・赤の側の経路）を飛ばす。
   🔴 経路の覚え書き = tools/c2n/designer/c2p_routes_cache.json（c2nb_routes_cache.json には触れない = design_c2nc.make(routes=False) を呼ぶ）。"""
import contextlib
import io
import json
import math
import os
import sys

H_ = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(H_), "kit")
for _p in (KIT, H_):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import numpy as np  # noqa: E402
import c2n_kit as K  # noqa: E402
import design_default as D  # noqa: E402
import design_c2nc as C  # noqa: E402
import c2nb_route as RT  # noqa: E402
import crystal_gen as CG  # noqa: E402
import cc_proc as CP  # noqa: E402
import c2p_tools as T  # noqa: E402
import n1_light as NL  # noqa: E402

G = K.G
th = T.th
Z_ROAD, Z_PLAZA, Z_TER, TH, Z_ARENA = C.Z_ROAD, C.Z_PLAZA, D.Z_TER, D.TH, C.Z_ARENA
BOARD_LABEL = "盤面 B（ハロー・ベイスン・増築 C-2P）"
SPOKES = D.SPOKES
STATE_COL, STATE_EK, ZONE_EK = C.STATE_COL, C.STATE_EK, C.ZONE_EK
CACHE = os.path.join(H_, "c2p_routes_cache.json")
# 🔴 β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o-6）: 渓谷 = 盤面の左手（西 = サブ拠点の側）・遠景の山（R1 = 1,600 m〜）より手前の空いた雲の上。
#    片側の台地 CC_FAR_CANYON_01 を 2 つ（1 つを 180° 回して崖の面を向かい合わせる）+ 崩れたかけら CC_FAR_CANYON_02 を谷の口の手前に。当たり無し・影なし（tools/c2n/kit/cc_stage7.py）。
#    谷の軸 = 放射の向き（真西 = 夕日の向き）= コアからも両方の拠点からも谷の口が見える。西の近い台地（方位 161°・199°・520 m・半径 52 m）の外（口 = 600 m）。
#    u = 資産の倍率（長さ 0.977 u・厚み 0.388 u・高さ 0.386 u）。flip_face = 資産の崖の面が逆の側だった時の口（枚で確かめる）。水と滝は PV 用だけ（C++ xgear.CCPv）
CANYON = {"u": 380.0, "axis_az": 180.0, "mouth_r": 600.0, "gap_mouth": 120.0, "gap_back": 70.0, "z_bottom": -66.0, "taper": True, "flip_face": False,
          "cloud_z": -60.0, "chunks": [{"x": -572.0, "y": -100.0, "u": 100.0, "yaw": 20.0, "z_bottom": -58.0}]}      # 崩れたかけら = 谷の口の脇（南の壁の端の前）
# 🔴 p249（Ric 2026-11-23・docs/80 13.19「天空に建てられた採掘場」）: スタジアムの外の近い岩を床（z 0）より下げる = 縁の結晶の群れと、それを載せる崖・岩を、形はそのまま
#    この m だけ下げる（崖の頂 +3.8〜+9.5 → −32〜−26.5 m = 雲海から少し岩肌が見える）。目印の遺跡は今の高さのまま（cc_slots が下だけ岩の台を残す）。0 = 前の高さ
RIM_DROP = 36.0
ROLES = K.ROLES
# 結晶 v2 の浮きの検査（crystal_gen2._float_check）が設計の台本から読む地面の道具 = design_c2nc の物をそのまま渡す
_ground_index, _ground_below, _ground_above, SUPPORT_SKIP = C._ground_index, C._ground_below, C._ground_above, C.SUPPORT_SKIP

# ================================================================ 値（1 か所）
P = {
    # ---- コア（結晶の輪）
    "core_ri": 31.0,           # 内部の半径（= 制圧エリア）
    "core_ro": 39.0,           # 輪の外の半径（輪の厚み 8m・外の回廊 = 39〜50 = 11m）
    "core_ent_w": 12.0,        # 地上の入口の幅（4 つ・北 / 南 / 東 / 西）
    "core_h": 44.0,            # いちばん高い結晶の長さ（頂 z ≈ 32）。前の山 = 41.8m
    "core_edge_h": 20.0,       # 入口の脇の結晶の長さ
    "notch_len": 19.0,         # 葉の下（採掘の切り欠き）の結晶の長さの上限
    "notch_half": 8.0,         # 切り欠きの半幅（葉の中心線から）
    "core_cov_r": 17.0,        # 内部の低い遮蔽 4（対角・接線の向き・10 × 2 × 1.8m）
    "ringA": (14.0, 0.7, 3.0),     # 空の光の輪 A（白）= 半径・管・輪の頂からの高さ
    "ringB": (42.0, 1.2, 12.0),    # 空の光の輪 B（制圧の印）= 半径（輪の外 + 3m）・管・高さ z
    # ---- 中州（置き方 MW = 西に 2 つ）
    "isl_r_c": 162.0, "isl_ang": 219.0, "isl_R": 26.0, "isl_zone_r": 18.0,
    "ent_ang": 233.0, "ent_w": 12.0, "ent_r0": 212.0,
    # ---- 🔴 C-4H 段 5: リグの周回の道（試しの道 = 走れる面・柵・当たりは変えない）。外環の縁の周回は柵の面から「一番幅の広い機体の半幅 + 0.3 m」以上
    #      （OPERATOR 幅 3.20 = 半幅 1.60 → 1.9 m）。前 = 縁から 1.5 m（210.5 / 219.5）= 柵の面から 1.15 m = ASSAULT（半幅 1.02）の前提だった
    #      （build 38: OPERATOR が ring_in で柵に 14,801 回当たり、縁の折れの角で止まった = 台帳 C-323）
    "loop_ring_in_r": 211.5, "loop_ring_out_r": 218.5,
    "loop_isl_orbit": 19.0, "loop_isl_lane": 1.6,      # 中州の周回 = 中州の中心からの半径（前 20.0）・入口の車線の横のずれ（前 3.0）= 入口の角の柵まで 1.33 → 2.06 m
    "isl_cov_d": 13.0, "isl_cov": (6.0, 2.0, 1.8),
    "ped_r": 3.0, "ped_h": 1.2, "relic_h": 6.0, "relic_r": 1.25, "relic_zc": 6.0, "halo_R": 4.5, "halo_tube": 0.35,
    # ---- 可動橋（置き方 MW = 東に 2 本）。葉の作り（1 枚・幅 10m・折れ 7.5° + 3.8°）は段 0 のまま・先の端だけ r 28.5 → 20
    "tb_ang": 325.0, "tb_rh": 197.0, "tb_apron_w": 24.0, "tb_w": 10.0, "tb_thick": 1.6,
    "tb_slope": 7.5, "tb_kink_r": 78.0, "tb_slope2": 3.8, "tb_tip_r": 20.0,
    "tb_head": (18.0, 9.0), "tb_hatch": (5.0, 5.0, 6.0), "tb_tower": (5.0, 5.0, 26.0, 9.5),
    "tb_rest_r": 150.0, "tb_saddle_r": 78.0, "tb_parapet": 1.2,
    "tb_up_deg": 82.5, "tb_fall_sec": 20.0,      # 🔴 値として持つだけ（倒れる時刻・規則は C-3）
    "chute_bottom": 3.0,       # 鎖の筒の下端 = 床 + 3m
    # ---- 縁
    "kerb_h": 0.10, "kerb_w": 0.45,
}

# ================================================================ 材の表（design_c2nc.MATS + 増築の類）
MATS = dict(C.MATS)
_STONE = {"base": [0.42, 0.40, 0.47], "rough": 0.60, "metal": 0.0, "glow": None}
MATS["SUB"] = dict(MATS["SUB"], words="frosted crystal way-marker glowing neutral white-lavender from inside (whole body emissive; neutral, not tinted by capture)")
MATS["KERB"] = dict(_STONE, base=[0.46, 0.44, 0.52], words="low pale grey-violet kerb stone along a deck edge (procedural, 0.10 m tall, no collision)")
MATS["PH_STONE"] = dict(_STONE, words="placeholder stone (box / slab) for a part to be ordered; no collision")
MATS["PH_SOLID"] = dict(_STONE, words="placeholder stone (box) for a touchable part to be ordered; collision = this box")
MATS["PH_RELIC"] = dict(C.MATS["RELIC"], words="placeholder marker where RELIC_01 is placed in engine (not built from this mesh)")
# 🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ③「雲から生えているのは意匠と異なります」+ 近くの四角い岩をざらざらした岩へ）:
#    結晶の台の箱（陰の結晶列 shade_rock 8 × 4 m・衛星の crys_rock 7 × 5 m = 直方体）を類 CLIFF から類 CRYS_PED へ分ける（材・当たり無し・検査の B.solids は前のまま）。
#    見え = cc_stage2 の荒い岩（s8_ped）。xgear.LB のビット 32768 が入（既定）= 箱を隠して岩を出す / 切 = 前の見え（箱）。PED_SPLIT = False で前の類（CLIFF）へ戻る（content 18）
PED_SPLIT = True
PED_BOXES = ("shade_rock", "crys_rock")
# 🔴 β 橋と撮影（Ric 2026-11-27・docs/80 §13.21 の判定「鉛筆型の結晶 12 本を全部消す」）: 土台（design_c2nc）の標 = 中継の標 relay_pylon 4・衛星の尖塔 sat_spire 4・サブ拠点の標 sub_mark 4
#    （c2n_kit.Board.pillar = 多角柱・先が尖る・類 RELAY / RES / SUB）を作らせない = 見え・当たり（B.solids）・射線の遮りが一緒に消える。c2nc は 1 文字も変えない。
#    戻す = PENCILS = True にして content を建て直す（18 = 約 20 分）。走れる面・経路・場所の行は触らない（柱は走れる面の外 = 道の脇 1.1 m 以上）。
PENCILS = False
PENCIL_NAMES = ("sub_mark", "relay_pylon", "sat_spire")
# 🔴 tune6（Ric 2026-12-11 03:04・03:24・docs/78 §5z-31）: 石積みの低い壁（遮蔽 = 置き場 cover・笠石の付いた低い壁）の撤去。
#    Ric「走行の邪魔になるのと道路脇については接着が甘くチープ」。例外 =「コアクリスタル内部の複数の遮蔽物は残してください」= core_cov の 4 基は今のまま。
#    外す = 中央レーン lane_cov1・lane_cov2（各 2）・サブ拠点 sub_cov（2）・側面 flank_cov（4）・中州 isle_cov（3 × 2）= 16 基。
#    作らせない物 = 当たりの箱（B.solids）・手続きの見え（類 COVER の面取りの箱）・置き場 cover の記録（→ cc_stage2 の s2_cover・s3_cover の資産も出ない = どのビットでも戻らない）。
#    土台（design_c2nc）は 1 文字も変えない。資産のファイル（CC_COVER_*・CC_WALL_FLUSH_*）は消さない。経路・場所・框の行は触らない（引き直さない）。
#    戻す = LOWWALLS = True にして content を建て直す（17・18 = 約 20 分）。
LOWWALLS = False
LOWWALL_NAMES = ("lane_cov", "sub_cov", "flank_cov", "isle_cov")      # 外す置き場の名前の頭
LOWWALL_KEEP = ("core_cov",)                                           # 残す（コアの内部）
# 🔴 tune6 段 2（Ric 2026-12-11 03:04・docs/78 §5z-31）: コアの結晶を囲む輪 2 本 = 電光の輪（ネオン管 = 細く白く飛んだ芯 + 色のにじみ）。
#    輪 A（頂の上・半径 14 m）と輪 B（輪の外を巻く・半径 42 m・高さ 12 m）の位置と半径は前のまま。足す物 = 光のにじみを描く半透明の殻（類 NEON_A・NEON_B = 輪と同じ軸の太い管・当たり無し・影無し）。
#    前の輪 A（白い管）は類 GLOW_W から類 RINGA へ分ける（形と色は前と同じ）= C++ が xgear.CCCoreRing で前の輪（RINGA・MARK・MARK2）と電光の輪（NEON_*）を出し分ける。
#    NEON_RINGS = False で前の類の並び（輪 A = GLOW_W・殻なし）へ戻る（content 18）。値 = (殻の半径 m, 白い芯の半径 m)
NEON_RINGS = True
NEON_SHELL = {"A": (1.5, 0.14), "B": (2.4, 0.20)}
if NEON_RINGS:
    MATS["RINGA"] = dict(MATS["GLOW_W"], words="sky ring A above the crown apex: thin white emissive tube (the look before the neon rings; hidden in engine while the neon rings are on)")
    for _n in ("A", "B"):
        MATS["NEON_%s" % _n] = {"base": [0.0, 0.0, 0.0], "emis": [0.28, 0.63, 0.99], "ek": 1.0, "glow": None,
                                "words": "neon ring %s around the core crystal: additive glow shell around the ring axis (white-hot thin core + coloured bleed; colour set in engine from the capture state)" % _n}
MATS["CRYS_PED"] = dict(C.MATS["CLIFF"], words="square stone pedestal under a crystal cluster (procedural box; hidden in engine when the rough rock assets stand in its place)")
for _n in ("NE", "SE"):
    MATS["BR_%s_LEAF" % _n] = dict(_STONE, words="movable bridge leaf: pale grey-violet stone deck, girders and harvest platform (drawn lowered; rotated in engine)")
    MATS["BR_%s_LEAFV" % _n] = dict(C.MATS["GUNMETAL"], words="movable bridge leaf dressing: dark rails and ribs (rotates with the leaf, no collision)")
    MATS["BR_%s_BAR" % _n] = dict(_STONE, words="bar gate at the hinge (exists while the leaf is up or moving; collision)")
    MATS["BR_%s_CHUTE" % _n] = dict(C.MATS["GUNMETAL"], words="chain chute walls under the hatches (exists while the leaf is down; collision)")
for _n in ("SW", "NW"):
    MATS["ISL_%s_MARK" % _n] = dict(C.MATS["MARK"], words="capture-state light ring around the floating relic of the sub islet (state of this islet)")
    MATS["ISL_%s_ZONE" % _n] = dict(C.MATS["ZONE"], words="capture-zone floor line of the sub islet (state of this islet)")
NEW_CLASSES = [k for k in MATS if k not in C.MATS]
# 類ごとの扱い（実装役の kit / C++ が読む）: collide = 当たり・walk = 走れる・moves = 一緒に回る橋・when = 在る姿・placeholder = 仮の形
CLASS_INFO = {
    "KERB": {"collide": False, "walk": False}, "PH_STONE": {"collide": False, "walk": False, "placeholder": True},
    "PH_SOLID": {"collide": True, "walk": False, "placeholder": True}, "PH_RELIC": {"collide": False, "walk": False, "placeholder": True, "hide_in_engine": True},
    "CRYS_PED": {"collide": False, "walk": False},      # 🔴 β: 結晶の台の箱（前の類 CLIFF と同じ = 当たり無し）
}
for _n in ("NE", "SE"):
    CLASS_INFO["BR_%s_LEAF" % _n] = {"collide": True, "walk": True, "moves": _n, "when": "always"}
    CLASS_INFO["BR_%s_LEAFV" % _n] = {"collide": False, "walk": False, "moves": _n, "when": "always"}
    CLASS_INFO["BR_%s_BAR" % _n] = {"collide": True, "walk": False, "moves": None, "when": "up_or_moving"}
    CLASS_INFO["BR_%s_CHUTE" % _n] = {"collide": True, "walk": False, "moves": None, "when": "down"}
for _n in ("SW", "NW"):
    CLASS_INFO["ISL_%s_MARK" % _n] = {"collide": False, "walk": False, "state_of": "isle_%s" % _n}
    CLASS_INFO["ISL_%s_ZONE" % _n] = {"collide": False, "walk": False, "state_of": "isle_%s" % _n}
if NEON_RINGS:
    CLASS_INFO["RINGA"] = {"collide": False, "walk": False, "no_shadow": True}


def look_for(state, mark_mode):
    look = C.look_for(state, mark_mode)
    keep = ("base", "rough", "metal", "emis", "ek", "cloud", "sat", "val", "t0", "t1", "mist")
    for k in NEW_CLASSES + ["SUB"]:
        look["mats"][k] = {kk: vv for kk, vv in MATS[k].items() if kk in keep}
    return look


# ================================================================ 橋の幾何（段 0 と同じ式・先の端だけ変えた）
def bridge_geom(ang, phi_deg=None):
    """根元の方位 ang の橋。phi = 葉の主部の仰角°（None = 倒れた姿 = 7.5°）。先の部は主部から (7.5 − 3.8)° 下へ折れている（1 つの剛体）"""
    s1, s2 = P["tb_slope"], P["tb_slope2"]
    phi = math.radians(s1 if phi_deg is None else phi_deg)
    phi2 = phi - math.radians(s1 - s2)
    rh, rk, rt = P["tb_rh"], P["tb_kink_r"], P["tb_tip_r"]
    rhat = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    that = (-rhat[1], rhat[0])
    L1 = (rh - rk) / math.cos(math.radians(s1))
    L2 = (rk - rt) / math.cos(math.radians(s2))

    def frame(p):
        return ((-rhat[0] * math.cos(p), -rhat[1] * math.cos(p), math.sin(p)), (rhat[0] * math.sin(p), rhat[1] * math.sin(p), math.cos(p)))
    (u, n), (u2, n2) = frame(phi), frame(phi2)
    v = T._cross(n, u)
    hinge = (rhat[0] * rh, rhat[1] * rh, Z_ROAD)
    kink = tuple(hinge[k] + u[k] * L1 for k in range(3))
    tip = tuple(kink[k] + u2[k] * L2 for k in range(3))
    return {"ang": ang, "rhat": rhat, "that": that, "L1": L1, "L2": L2, "L": L1 + L2, "u": u, "v": v, "n": n, "u2": u2, "n2": n2,
            "hinge": hinge, "kink": kink, "tip": tip}


def deck_z(r):
    """倒れた姿の床板の上面の高さ（半径 r）"""
    rk = P["tb_kink_r"]
    z = Z_ROAD + (P["tb_rh"] - max(r, rk)) * math.tan(math.radians(P["tb_slope"]))
    return z if r >= rk else z + (rk - r) * math.tan(math.radians(P["tb_slope2"]))


def leaf_profile(phi_deg, step=0.5):
    """葉の主部の仰角 phi のときの下面の点 [(半径, 下面の z)]"""
    g = bridge_geom(0.0, phi_deg)
    out = []
    for (o, uu, nn, L) in ((g["hinge"], g["u"], g["n"], g["L1"]), (g["kink"], g["u2"], g["n2"], g["L2"])):
        k = 0.0
        while k <= L:
            pt = tuple(o[i] + uu[i] * k - nn[i] * P["tb_thick"] for i in range(3))
            out.append((math.hypot(pt[0], pt[1]), pt[2]))
            k += step
    return out


def mesh(B, cls):
    if cls not in B.M:
        B.M[cls] = G.Mesh(cls)
    return B.M[cls]


def bipyramid(m, cx, cy, zc, h, r, sides=6, waist=0.42):
    zb, zt, zw = zc - h / 2, zc + h / 2, zc - h / 2 + h * waist
    ring = [(cx + r * math.cos(2 * math.pi * k / sides), cy + r * math.sin(2 * math.pi * k / sides), zw) for k in range(sides)]
    for k in range(sides):
        a, b = ring[k], ring[(k + 1) % sides]
        m.tri_flat(a, b, (cx, cy, zt))
        m.tri_flat(b, a, (cx, cy, zb))


def torus_at(B, cls, cx, cy, z, R, r_tube, seg=60, sides=8):
    m = mesh(B, cls)
    Pt = [[(cx + (R + r_tube * math.cos(2 * math.pi * j / sides)) * math.cos(2 * math.pi * i / seg),
            cy + (R + r_tube * math.cos(2 * math.pi * j / sides)) * math.sin(2 * math.pi * i / seg),
            z + r_tube * math.sin(2 * math.pi * j / sides)) for j in range(sides)] for i in range(seg)]
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(sides):
            j2 = (j + 1) % sides
            m.quad_flat(Pt[i][j], Pt[i2][j], Pt[i2][j2], Pt[i][j2])


# ================================================================ コア = 結晶の輪
def crown_profile(a_deg, r_mid, notch_angs):
    """方位 a の結晶の長さの上限。象限の真ん中が高く、入口の脇が低い。葉の下（notch）は低く切る"""
    u = (a_deg % 90.0) / 90.0
    H = P["core_edge_h"] + (P["core_h"] - P["core_edge_h"]) * (math.sin(math.pi * u) ** 0.8)
    for na in notch_angs:
        lat = abs(r_mid * math.sin(math.radians(a_deg - na)))
        if abs(((a_deg - na + 180.0) % 360.0) - 180.0) < 60.0 and lat < P["notch_half"] + 3.5:
            H = min(H, P["notch_len"])
    return H


ROUTE_CLEAR = 3.2     # m: clearance of planned routes from walkable edges and solids (was the tool default 2.0)


def build_crown(B, seed=71):
    """結晶の輪（y の鏡映で作る = 陣営の公平）。結晶 1 本 = crystal_gen.crystal（前の山と同じ生成器）。戻り = 数"""
    ri, ro, w2 = P["core_ri"], P["core_ro"], P["core_ent_w"] / 2
    rmid = (ri + ro) / 2
    notch = [P["tb_ang"] % 360.0, (360.0 - P["tb_ang"]) % 360.0]          # 南東と北東（北半分で作るので北東だけ効く）
    notch_n = [a for a in notch if 0.0 < a < 180.0]
    rng = G.Rng(seed)
    FC = 1.2                                                              # 床からこの高さより下は輪の帯と入口の外に収める
    specs = []                                                            # (d, a_deg, L, r0, tilt, yaw_abs_deg)

    def fit(d, a, L, r0, tilt, yaw):
        """帯と入口の外に収める。収まらなければ None"""
        r0 = min(r0, (ro - ri - 0.5) / 2.6 - 0.05)
        lean = FC * math.tan(math.radians(tilt))
        ar = math.radians(a)
        rad = math.cos(math.radians(yaw) - ar) * lean                    # 傾きの半径の向きの成分（外が正）
        lo, hi = ri + 0.25 + r0 * 1.3 + max(0.0, -rad), ro - 0.25 - r0 * 1.3 - max(0.0, rad)
        if lo > hi:
            return None
        d = max(lo, min(hi, d))
        x, y = d * math.cos(ar), d * math.sin(ar)
        need = w2 + 0.35 + r0 * 1.3 + lean
        if abs(x) < need or y < need:                                     # 北の入口（|x| < 6）・東西の入口（|y| < 6。北半分なので y > 0）
            return None
        H = crown_profile(a, rmid, notch_n)
        L = min(L, H)
        return (d, a, L, r0, tilt, yaw)
    # 入口の脇の結晶（門の柱）= 入口の縁から 0.35m に胴の面が来る太さ 1.2m・ほぼ鉛直 → 入口の幅が床の高さで 12.7m に決まる
    for q0 in (0.0, 90.0):
        for d in (ri + 2.2, rmid, ro - 2.2):
            off = math.degrees(math.asin((w2 + 0.35 + 1.2 * 1.3 + 0.06) / d))
            for a in (q0 + off, q0 + 90.0 - off):
                L = P["core_edge_h"] * rng.r(0.62, 1.0) * (1.0 if d == rmid else 0.7)
                s = fit(d, a, L, 1.2, rng.r(0.0, 2.0), a + (90.0 if (a - q0) < 45.0 else -90.0))
                if s:
                    specs.append(s)
    for q0 in (0.0, 90.0):
        # 大: 帯の真ん中の列
        n_big = 7
        for k in range(n_big):
            a = q0 + 90.0 * (k + 0.5 + rng.r(-0.22, 0.22)) / n_big
            H = crown_profile(a, rmid, notch_n)
            L = H * rng.r(0.84, 1.0)
            s = fit(rmid + rng.r(-0.6, 0.6), a, L, L * rng.r(0.085, 0.105), rng.r(1.0, 6.0), a + rng.r(-40.0, 40.0))
            if s:
                specs.append(s)
        # 中: 内の列（内へ少し傾く）と外の列（外へ傾く）
        for row, d0, inward in (("in", ri + 2.3, True), ("out", ro - 2.3, False)):
            n = int((d0 * math.pi / 2) / 2.5)
            for k in range(n):
                a = q0 + 90.0 * (k + 0.5 + rng.r(-0.3, 0.3)) / n
                H = crown_profile(a, rmid, notch_n)
                L = max(5.0, H * rng.r(0.26, 0.56))
                tilt = rng.r(0.0, 7.0) if inward else rng.r(5.0, 17.0)
                yaw = a + (180.0 if inward else 0.0) + rng.r(-35.0, 35.0)
                s = fit(d0 + rng.r(-0.5, 0.5), a, L, max(0.9, min(2.0, L * rng.r(0.10, 0.14))), tilt, yaw)
                if s:
                    specs.append(s)
        # 小: 根元の塊（内と外の面の前）
        for _ in range(int(rng.r(15.0, 19.99))):
            ac = q0 + rng.r(0.06, 0.94) * 90.0
            inward = rng.u() < 0.5
            for _k in range(int(rng.r(2.0, 4.99))):
                a = ac + rng.r(-3.5, 3.5)
                u = rng.u()
                L = 1.5 + 5.0 * u * u
                tilt = rng.r(18.0, 46.0)
                yaw = a + (180.0 if inward else 0.0) + rng.r(-30.0, 30.0)
                s = fit((ri + 1.0) if inward else (ro - 1.0), a, L, L * rng.r(0.12, 0.2), tilt, yaw)
                if s:
                    specs.append(s)

    def covered(specs_, a):
        """方位 a の半径の線（帯の中）が、床 + 0.6m の高さでどれかの結晶の胴に当たるか"""
        ar = math.radians(a)
        for (d, a2, L, r0, tilt, yaw) in specs_:
            if abs(((a2 - a + 180.0) % 360.0) - 180.0) > 12.0 or L < 1.2:
                continue
            sh = 0.6 * math.tan(math.radians(tilt))
            cx = d * math.cos(math.radians(a2)) + sh * math.cos(math.radians(yaw))
            cy = d * math.sin(math.radians(a2)) + sh * math.sin(math.radians(yaw))
            lat = abs(-cx * math.sin(ar) + cy * math.cos(ar))
            alo = cx * math.cos(ar) + cy * math.sin(ar)
            if lat <= 0.72 * r0 and ri - 0.5 <= alo <= ro + 0.5:
                return True
        return False
    # 輪を閉じる: 当たらない方位に、低く太い結晶を足す
    n_fill = 0
    a_lo = math.degrees(math.asin((w2 + 1.1) / rmid))
    for _pass in range(4):
        for q0 in (0.0, 90.0):
            a = q0 + a_lo
            while a <= q0 + 90.0 - a_lo:
                if not covered(specs, a):
                    H = crown_profile(a, rmid, notch_n)
                    r0f = (rng.r(1.5, 1.9), 1.3, 1.0, 0.9)[_pass]
                    s = fit(rmid + (rng.r(-1.2, 1.2) if _pass == 0 else 0.0), a, min(H, rng.r(7.0, 11.0)), r0f, rng.r(0.0, 4.0) if _pass == 0 else 0.0, a)
                    if s:
                        specs.append(s)
                        n_fill += 1
                a += 0.6 if _pass == 0 else 0.3
    open_n = tot_n = 0
    for q0 in (0.0, 90.0):
        a = q0 + a_lo
        while a <= q0 + 90.0 - a_lo:
            tot_n += 1
            open_n += 0 if covered(specs, a) else 1
            a += 0.3
    # 形を書く（北半分 → y の鏡映）
    tmp = G.Mesh("tmp_crown")
    top = Z_ARENA
    for (d, a, L, r0, tilt, yaw) in specs:
        ax = CG.axis_from(tilt, yaw)
        top = max(top, CG.crystal(tmp, (d * math.cos(math.radians(a)), d * math.sin(math.radians(a)), Z_ARENA), ax, L, r0, rng))
    m = B.M["CORE"]
    for t_ in range(0, len(tmp.I), 3):
        a_, b_, c_ = (tmp.P[tmp.I[t_ + q]] for q in range(3))
        cl, uv = CG._tri_cols(tmp, t_), CG._tri_uvs(tmp, t_)
        m.tri_flat(a_, b_, c_, cols=cl, uvs=uv)
        cl2, uv2 = CG._mirror_extra(cl, uv, 1.0, -1.0)
        m.tri_flat((c_[0], -c_[1], c_[2]), (b_[0], -b_[1], b_[2]), (a_[0], -a_[1], a_[2]),
                   cols=(cl2[2], cl2[1], cl2[0]) if cl2 else None, uvs=(uv2[2], uv2[1], uv2[0]) if uv2 else None)
    m.REC_CORE = {"x": 0.0, "y": 0.0, "r_foot": ro * 1.25}      # 濃淡（crystal_gen.richness_core）= 軸からの距離 ÷ (輪の外 × 1.25) → 内の面 0.56・外の面 0.43
    sink = CG._rec_sink(m)
    for r_ in getattr(tmp, "REC", []):
        sink.append(CG._rec_xf(r_, lambda p: p, lambda a: a, 0))
        sink.append(CG._rec_xf(r_, lambda p: (p[0], -p[1], p[2]), lambda a: (a[0], -a[1], a[2]), 0))
    # 当たりの見当（経路・射線の検算用）= 4 つの弧の柱（入口の縁は軸に平行）
    for nm, sx, sy in (("NE", 1, 1), ("NW", -1, 1), ("SW", -1, -1), ("SE", 1, -1)):
        ao, ai = math.asin(w2 / ro), math.asin(w2 / ri)
        pts = [(ro * math.cos(ao + (math.pi / 2 - 2 * ao) * k / 16), ro * math.sin(ao + (math.pi / 2 - 2 * ao) * k / 16)) for k in range(17)]
        pts += [(ri * math.cos(math.pi / 2 - ai - (math.pi / 2 - 2 * ai) * k / 16), ri * math.sin(math.pi / 2 - ai - (math.pi / 2 - 2 * ai) * k / 16)) for k in range(17)]
        pts = [(sx * x, sy * y) for x, y in pts]
        B.solids.append({"name": "core_ring_%s" % nm, "pts": K._ccw(pts), "z0": Z_ARENA, "z1": top, "core": True})
    V = np.array(m.P)
    rr = np.hypot(V[:, 0], V[:, 1])
    low = V[:, 2] < Z_ARENA + FC
    gap = low & (rr > ri - 2.0) & (rr < ro + 2.0) & ((np.abs(V[:, 0]) < w2) | (np.abs(V[:, 1]) < w2))
    return {"n": 2 * len(specs), "n_half": len(specs), "n_fill": 2 * n_fill, "tris": len(m.I) // 3, "apex": top, "height": top - Z_ARENA,
            "low_r_min": float(rr[low].min()), "low_r_max": float(rr[low].max()), "gap_low_verts": int(gap.sum()),
            "open": open_n, "open_tot": tot_n, "specs": specs}


# ================================================================ 中州
def island_geom(ang, ent_ang):
    cx, cy = th(P["isl_r_c"], ang)
    sx, sy = th(P["ent_r0"], ent_ang)
    dist = math.hypot(cx - sx, cy - sy)
    ux, uy = (cx - sx) / dist, (cy - sy) / dist
    b_, c_ = 2 * (sx * ux + sy * uy), sx * sx + sy * sy - 209.0 ** 2
    t = (-b_ - math.sqrt(max(0.0, b_ * b_ - 4 * c_))) / 2 if c_ > 0 else 0.0
    rx, ry = sx + ux * max(0.0, t), sy + uy * max(0.0, t)
    return {"c": (cx, cy), "s": (sx, sy), "e": (cx - ux * (P["isl_R"] - 3.0), cy - uy * (P["isl_R"] - 3.0)), "u": (ux, uy),
            "head": math.degrees(math.atan2(uy, ux)) % 360.0, "ring_pt": (rx, ry), "gap_len": math.hypot(cx - rx, cy - ry) - P["isl_R"]}


def kerb_box(B, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.3:
        return
    mesh(B, "KERB")
    B.box("kerb", (x0 + x1) / 2, (y0 + y1) / 2, L, P["kerb_w"], P["kerb_h"], math.degrees(math.atan2(y1 - y0, x1 - x0)), Z_ROAD, "KERB", mirror=False, solid=False)


def add_island(B, name, ang, ent_ang, team):
    g = island_geom(ang, ent_ang)
    (cx, cy), R = g["c"], P["isl_R"]
    B.deck_disc("isle_%s" % name, cx, cy, R, z=Z_PLAZA, depth=Z_PLAZA - Z_TER, mat="PLAZA")
    (sx, sy), (ex, ey) = g["s"], g["e"]
    B.deck_line("isle_ent_%s" % name, sx, sy, ex, ey, P["ent_w"], z0=Z_ROAD, thick=TH, mat="ROAD", mirror=False)
    rimx, rimy = cx - g["u"][0] * R, cy - g["u"][1] * R
    B.piers(g["ring_pt"][0], g["ring_pt"][1], rimx, rimy, -TH, Z_TER, 16, 10, 2.5, mirror=False, mat="PIER")
    nx_, ny_ = -g["u"][1], g["u"][0]
    for sg in (-1, 1):
        o = sg * (P["ent_w"] / 2 - 0.6)
        B.glow_line(g["ring_pt"][0] + nx_ * o, g["ring_pt"][1] + ny_ * o, rimx + nx_ * o, rimy + ny_ * o, Z_ROAD, w=0.25, mat="GLOW_W", mirror=False)
        o2 = sg * (P["ent_w"] / 2 - P["kerb_w"] / 2)
        kerb_box(B, g["ring_pt"][0] + nx_ * o2 + g["u"][0] * 0.6, g["ring_pt"][1] + ny_ * o2 + g["u"][1] * 0.6, rimx + nx_ * o2 + g["u"][0] * 0.4, rimy + ny_ * o2 + g["u"][1] * 0.4)
    B.glow_arc(cx, cy, R - 0.6, 0, 360, Z_PLAZA, w=0.25, mat="GLOW_W")
    mesh(B, "ISL_%s_ZONE" % name)
    B.glow_arc(cx, cy, P["isl_zone_r"], 0, 360, Z_PLAZA, w=0.5, mat="ISL_%s_ZONE" % name)
    # 縁石（入口の橋の口を除く円周）
    back = math.degrees(math.atan2(-g["u"][1], -g["u"][0]))
    half = math.degrees(math.asin((P["ent_w"] / 2) / R)) + 0.5
    mesh(B, "KERB")
    B.deck_ring("kerb_isle_%s" % name, cx, cy, R - P["kerb_w"], R, back + half, back + 360.0 - half, z=Z_PLAZA + P["kerb_h"], thick=P["kerb_h"] + 0.3, mat="KERB", walk=False)
    # 遮蔽 3（今の CC_COVER_LOW_06 と同じ箱・当たりは箱・見えは面取りの箱）
    L_, T_, h_ = P["isl_cov"]
    covs = []
    for k, da in enumerate((0.0, 120.0, -120.0)):
        a = back + da
        covs.append((cx + P["isl_cov_d"] * math.cos(math.radians(a)), cy + P["isl_cov_d"] * math.sin(math.radians(a)), (a + 90.0) % 360.0))
    if LOWWALLS:
        with B.slot("cover", key="CC_COVER_LOW_06", mode="collide_only"):
            for k, (x, y, yaw) in enumerate(covs):
                B.box("isle_cov_%s_%d" % (name, k), x, y, L_, T_, h_, yaw, Z_PLAZA, "COVER", mirror=False, solid=True)
        with B.slot("cover", mode="render", record=False):
            for (x, y, yaw) in covs:
                CP.chamfered_box(B, x, y, L_, T_, h_, yaw, Z_PLAZA, "COVER", "GUNMETAL", "GLOW_W")
    else:
        # 🔴 tune6: 中州の遮蔽 3 基を作らせない（当たり・見え・置き場の記録とも）。置く予定だった位置は覚える（前と後の画・数の突き合わせ）
        B.lowwall_cut = list(getattr(B, "lowwall_cut", [])) + ["isle_cov_%s_%d" % (name, k) for k in range(len(covs))]
    # レリックの台座（仮の形・当たり）+ 置き場の印（UE で RELIC_01 を置く）+ 光の輪
    mesh(B, "PH_SOLID")
    B.pillar("isle_ped_%s" % name, cx, cy, P["ped_r"], P["ped_h"], z=Z_PLAZA, sides=8, tip=0.0, mat="PH_SOLID", mirror=False, solid=True)
    bipyramid(mesh(B, "PH_RELIC"), cx, cy, P["relic_zc"], P["relic_h"], P["relic_r"])
    torus_at(B, "ISL_%s_MARK" % name, cx, cy, P["relic_zc"], P["halo_R"], P["halo_tube"])
    B.site("isle_%s" % name, "sub", cx, cy, team="N", label="中州 %s（%s の側）" % (name, {"A": "青", "B": "赤"}[team]))
    B.labels.append(("中州 %s" % name, (cx, cy, 11.0)))
    B.relics.append({"name": "relic_%s" % name, "x": cx, "y": cy, "z": P["relic_zc"], "h": P["relic_h"], "team_side": team})
    B.placeholders.append({"cls": "PH_SOLID", "name": "isle_ped_%s" % name, "what": "レリックの台座", "order": "E2 CC_RELIC_PLINTH_01", "at": [cx, cy, Z_PLAZA]})
    B.placeholders.append({"cls": "PH_RELIC", "name": "relic_%s" % name, "what": "宙に浮くレリックの置き場（UE で RELIC_01 を置く・この形は出さない）", "order": "RELIC_01（今ある資産）", "at": [cx, cy, P["relic_zc"]]})
    out = dict(g, name=name, ang=ang, ent_ang=ent_ang, team=team, covers=covs)
    B.isles.append({"name": "isle_%s" % name, "x": cx, "y": cy, "r": R, "zone_r": P["isl_zone_r"], "team_side": team,
                    "mark": ["ISL_%s_MARK" % name], "zone": ["ISL_%s_ZONE" % name], "entry_ring_pt": list(g["ring_pt"]), "entry_heading": g["head"]})
    return out


# ================================================================ 可動橋
def add_bridge(B, name, ang, team):
    g = bridge_geom(ang)
    rhat, that, u, v, n, hinge = g["rhat"], g["that"], g["u"], g["v"], g["n"], g["hinge"]
    u2, n2, kink, L1, L2 = g["u2"], g["n2"], g["kink"], g["L1"], g["L2"]
    rh = P["tb_rh"]
    LEAF, LEAFV, BAR, CHUTE = (mesh(B, "BR_%s_%s" % (name, k)) for k in ("LEAF", "LEAFV", "BAR", "CHUTE"))
    PH, PHS = mesh(B, "PH_STONE"), mesh(B, "PH_SOLID")
    ph = B.placeholders
    # ---- 積み替えの台（走れる・平ら）と縁の線・縁石
    B.deck_line("tb_apron_%s" % name, rhat[0] * 209.6, rhat[1] * 209.6, rhat[0] * rh, rhat[1] * rh, P["tb_apron_w"], z0=Z_ROAD, thick=TH, mat="PLAZA", mirror=False)
    B.box("tb_apron_pier_%s" % name, rhat[0] * (rh + 6.0), rhat[1] * (rh + 6.0), 10.0, 18.0, -TH - Z_TER, ang, Z_TER, "PIER", mirror=False, solid=False)
    hw_a = P["tb_apron_w"] / 2
    for sg in (-1, 1):
        o = sg * (hw_a - 0.6)
        B.glow_line(rhat[0] * 209.0 + that[0] * o, rhat[1] * 209.0 + that[1] * o, rhat[0] * (rh + 0.6) + that[0] * o, rhat[1] * (rh + 0.6) + that[1] * o, Z_ROAD, w=0.25, mat="GLOW_W", mirror=False)
        o2 = sg * (hw_a - P["kerb_w"] / 2)
        kerb_box(B, rhat[0] * 208.6 + that[0] * o2, rhat[1] * 208.6 + that[1] * o2, rhat[0] * (rh + 0.2) + that[0] * o2, rhat[1] * (rh + 0.2) + that[1] * o2)
    # ---- 軸の塔 2（仮の形・当たりあり）
    tw, tt_, th_, toff = P["tb_tower"]
    piv = []
    for sg in (-1, 1):
        x, y = hinge[0] + that[0] * sg * toff + rhat[0] * (tw / 2), hinge[1] + that[1] * sg * toff + rhat[1] * (tw / 2)
        B.box("tb_tower_%s_%d" % (name, sg), x, y, tw, tt_, th_, ang, Z_ROAD, "PH_SOLID", mirror=False, solid=True)
        B.box("tb_tower_foot_%s_%d" % (name, sg), x, y, tw + 1.0, tt_ + 1.0, Z_ROAD - TH - Z_TER, ang, Z_TER, "PIER", mirror=False, solid=False)
        piv.append((x, y, Z_ROAD + th_))
        ph.append({"cls": "PH_SOLID", "name": "tb_tower_%s_%d" % (name, sg), "what": "軸の塔", "order": "E4 CC_TB_TOWER_01（2 段）", "at": [x, y, Z_ROAD]})
    # ---- 天秤の腕・釣り合い重り・吊りの鎖（仮の形・当たり無し・倒れた姿の向き）。巻き上げ機の小屋
    psi = math.radians(-12.0)
    e = (-rhat[0] * math.cos(psi), -rhat[1] * math.cos(psi), math.sin(psi))
    lat = (that[0], that[1], 0.0)
    for sg, pv in zip((-1, 1), piv):
        a_in = tuple(pv[k] + e[k] * 20.0 for k in range(3))
        a_out = tuple(pv[k] - e[k] * 10.0 for k in range(3))
        T.seg_box(PH, a_out, a_in, 0.8)
        cw = (a_out[0], a_out[1], a_out[2] - 4.0)
        T.obox(PH, cw, (rhat[0], rhat[1], 0.0), lat, (0.0, 0.0, 1.0), 2.2, 2.2, 3.0)
        T.seg_box(PH, a_out, (cw[0], cw[1], cw[2] + 3.0), 0.18)
        ph.append({"cls": "PH_STONE", "name": "tb_beam_%s_%d" % (name, sg), "what": "天秤の腕（倒れた姿の向きで固定。立った姿では回る = 段 1 は動かさない）", "order": "E5 CC_TB_LIFTBEAM_01（3 節）", "at": list(pv)})
        ph.append({"cls": "PH_STONE", "name": "tb_cw_%s_%d" % (name, sg), "what": "釣り合い重り", "order": "E6 CC_TB_COUNTERWEIGHT_01", "at": list(cw)})
    wx, wy = hinge[0] + rhat[0] * 6.0 + that[0] * (hw_a + 4.5), hinge[1] + rhat[1] * 6.0 + that[1] * (hw_a + 4.5)
    B.box("tb_winch_%s" % name, wx, wy, 8.0, 6.0, 6.0 - Z_TER, ang, Z_TER, "PH_STONE", mirror=False, solid=False)
    ph.append({"cls": "PH_STONE", "name": "tb_winch_%s" % name, "what": "巻き上げ機の小屋（台の脇・走れる面の外・段丘から立つ）", "order": "E9 CC_TB_WINCH_01", "at": [wx, wy, Z_ROAD]})
    # ---- 葉（倒れた姿）= 主部 + 先の部 + 採取台。床板の上面が軸の線を通る
    hw, ht = P["tb_w"] / 2, P["tb_thick"] / 2
    head_t, head_r = P["tb_head"]
    ph_ = P["tb_parapet"] / 2
    Lh = head_r / math.cos(math.radians(P["tb_slope2"]))
    Lj = L2 - Lh
    for (o, uu, nn, LL) in ((hinge, u, n, L1), (kink, u2, n2, Lj)):
        T.obox(LEAF, tuple(o[k] + uu[k] * LL / 2 - nn[k] * ht for k in range(3)), uu, v, nn, LL / 2, hw, ht)
        for sg in (-1, 1):
            T.obox(LEAF, tuple(o[k] + uu[k] * LL / 2 + v[k] * sg * (hw - 0.25) + nn[k] * ph_ for k in range(3)), uu, v, nn, LL / 2, 0.25, ph_)      # 桁（腰壁 1.2m）
            T.obox(LEAFV, tuple(o[k] + uu[k] * LL / 2 + v[k] * sg * 1.5 + nn[k] * 0.06 for k in range(3)), uu, v, nn, LL / 2, 0.12, 0.06)          # 軌条
        k_ = 2.5
        while k_ < LL:                                                                                                                              # 肋（床板の下・5m ごと）
            T.obox(LEAFV, tuple(o[k] + uu[k] * k_ - nn[k] * (2 * ht + 0.45) for k in range(3)), uu, v, nn, 0.3, hw, 0.45)
            k_ += 5.0
    c1 = tuple(kink[k] + u2[k] * (Lj + Lh / 2) - n2[k] * ht for k in range(3))
    ht_w, hr, ho = P["tb_hatch"]
    for (a0, a1) in ((-head_t / 2, -(ho + ht_w / 2)), (-(ho - ht_w / 2), ho - ht_w / 2), (ho + ht_w / 2, head_t / 2)):
        T.obox(LEAF, tuple(c1[k] + v[k] * (a0 + a1) / 2 for k in range(3)), u2, v, n2, Lh / 2, (a1 - a0) / 2, ht)
    fr = (Lh - hr / math.cos(math.radians(P["tb_slope2"]))) / 2
    for sg in (-1, 1):
        for so in (-1, 1):
            T.obox(LEAF, tuple(c1[k] + u2[k] * sg * (Lh / 2 - fr / 2) + v[k] * so * ho for k in range(3)), u2, v, n2, fr / 2, ht_w / 2, ht)
    T.obox(LEAF, tuple(kink[k] + u2[k] * (L2 - 0.3) + n2[k] * 0.8 for k in range(3)), u2, v, n2, 0.3, head_t / 2, 0.8)                                # 車止め 1.6m
    for sg in (-1, 1):
        T.obox(LEAF, tuple(kink[k] + u2[k] * (Lj + 0.25) + v[k] * sg * (hw + (head_t / 2 - hw) / 2) + n2[k] * ph_ for k in range(3)), u2, v, n2, 0.25, (head_t / 2 - hw) / 2, ph_)
        T.obox(LEAF, tuple(kink[k] + u2[k] * (Lj + Lh / 2) + v[k] * sg * (head_t / 2 - 0.25) + n2[k] * ph_ for k in range(3)), u2, v, n2, Lh / 2, 0.25, ph_)
    # ---- 閂（立っている間と倒れる間・当たり）
    bx, by = hinge[0] + rhat[0] * 0.6, hinge[1] + rhat[1] * 0.6
    T.obox(BAR, (bx, by, Z_ROAD + 0.6), (rhat[0], rhat[1], 0.0), lat, (0.0, 0.0, 1.0), 0.4, (P["tb_w"] + 4.0) / 2, 0.6)
    # ---- 受けの塔（外の空洞）・受け台（水道橋の上）= 動かない・仮の形・当たり無し
    rr = P["tb_rest_r"]
    z_top = deck_z(rr) - P["tb_thick"]
    B.box("tb_rest_%s" % name, rhat[0] * rr, rhat[1] * rr, 4.0, 4.0, z_top - Z_TER, ang, Z_TER, "PH_STONE", mirror=False, solid=True)
    ph.append({"cls": "PH_STONE", "name": "tb_rest_%s" % name, "what": "受けの塔（外の空洞）", "order": "#40〜#43 の橋脚の組", "at": [rhat[0] * rr, rhat[1] * rr, z_top]})
    rs = P["tb_saddle_r"]
    zs = deck_z(rs) - P["tb_thick"]
    B.box("tb_saddle_%s" % name, rhat[0] * rs, rhat[1] * rs, 4.0, P["tb_w"], zs - 12.0, ang, 12.0, "PH_STONE", mirror=False, solid=False)
    ph.append({"cls": "PH_STONE", "name": "tb_saddle_%s" % name, "what": "受け台（ハローの水道橋の上）", "order": "E10 CC_TB_SADDLE_01", "at": [rhat[0] * rs, rhat[1] * rs, 12.0]})
    # ---- 落とし口の下の鎖の筒（倒れた姿のときだけ・筒の壁 4 枚 = 当たり）+ 着地の印
    r_h = P["tb_tip_r"] + head_r / 2
    zh = deck_z(r_h)
    drops, zb = [], Z_ARENA + P["chute_bottom"]
    for so in (-1, 1):
        hx, hy = rhat[0] * r_h + that[0] * so * ho, rhat[1] * r_h + that[1] * so * ho
        zc_, hh_ = (zh - P["tb_thick"] + zb) / 2, (zh - P["tb_thick"] - zb) / 2
        # 🔴 実装役（実走 slope2a）: 筒の壁の芯を落とし口の縁に置くと、壁の頭が縁の内側へ 7.5cm 出て棚になる = 機体が床板の厚み 1.6m ぶん落ちた所で
        #    その棚に載って止まった（高さ 18.11m = 床板の下面 + 船体の半高）。筒の内面を縁の 0.30m 外へ（床板の穴の壁は 3.8° 傾く = 下面で 0.11m ずれる分も含む）
        cm_ = 0.30
        for (ua, ub, off, half_w) in (((rhat[0], rhat[1], 0.0), lat, hr / 2 + cm_ + 0.075, ht_w / 2 + cm_ + 0.15),
                                      ((rhat[0], rhat[1], 0.0), lat, -(hr / 2 + cm_ + 0.075), ht_w / 2 + cm_ + 0.15)):
            T.obox(CHUTE, (hx + ua[0] * off, hy + ua[1] * off, zc_), ua, ub, (0.0, 0.0, 1.0), 0.075, half_w, hh_)
        for off in (ht_w / 2 + cm_ + 0.075, -(ht_w / 2 + cm_ + 0.075)):
            T.obox(CHUTE, (hx + lat[0] * off, hy + lat[1] * off, zc_), (rhat[0], rhat[1], 0.0), lat, (0.0, 0.0, 1.0), hr / 2 + cm_ + 0.15, 0.075, hh_)
        B.glow_arc(hx, hy, 3.0, 0, 360, Z_ARENA, w=0.4, mat="GLOW_W")
        drops.append({"x": hx, "y": hy, "z_top": zh, "z_floor": Z_ARENA, "size": [hr, ht_w], "chute_bottom_z": zb})
    for cls_, what_, od_ in (("BR_%s_LEAF" % name, "葉（床板・桁・採取台・車止め）", "床板 = 手続き生成 / 桁の節 E8・車止め E11"), ("BR_%s_LEAFV" % name, "葉の軌条と肋", "E8 CC_TB_RIB_01（肋）"),
                             ("BR_%s_BAR" % name, "閂", "未発注（新 E13 CC_TB_BAR_01）"), ("BR_%s_CHUTE" % name, "鎖の筒（壁 4 枚）", "E7 CC_TB_CHAIN_01 + 手続きの面")):
        ph.append({"cls": cls_, "name": cls_, "what": what_, "order": od_, "at": list(hinge)})
    apron = (rhat[0] * (rh + 6.0), rhat[1] * (rh + 6.0))
    B.site("br_%s" % name, "bridge", apron[0], apron[1], team="N", label="可動橋 %s（%s の側）" % (name, {"A": "青", "B": "赤"}[team]))
    B.labels.append(("可動橋 %s" % name, (rhat[0] * 120.0, rhat[1] * 120.0, deck_z(120.0) + 6.0)))
    gu = bridge_geom(ang, 90.0)
    B.bridges.append({
        "name": name, "team": team, "pivot": [hinge[0], hinge[1], hinge[2]], "axis": [that[0], that[1], 0.0], "up_deg": P["tb_up_deg"], "fall_sec": P["tb_fall_sec"],
        "leaf": ["BR_%s_LEAF" % name], "leafv": ["BR_%s_LEAFV" % name], "bar": ["BR_%s_BAR" % name], "chute": ["BR_%s_CHUTE" % name], "drops": drops,
        "ang": ang, "width": P["tb_w"], "clear_width": P["tb_w"] - 1.0, "length": g["L"], "tip_down": list(g["tip"]), "tip_up": list(gu["tip"]),
        "path": [[apron[0], apron[1], Z_ROAD], list(hinge), list(kink), [rhat[0] * r_h, rhat[1] * r_h, zh]], "apron": [apron[0], apron[1]],
        "head": {"r0": P["tb_tip_r"], "r1": P["tb_tip_r"] + head_r, "tangent": head_t}})
    return dict(g, name=name, team=team, towers=[(p_[0], p_[1]) for p_ in piv], drops=drops, hatch_z=zh, apron=apron)


# ================================================================ 縁石（外環の内縁・外縁）
def ring_kerbs(B):
    """外環（r 209〜221）の内縁・外縁に低い縁石。縁の外が走れる面（拠点・門・中州の入口・積み替えの台）の所は置かない。戻り = 置いた長さ m"""
    R = B._R
    res = R["res"]
    walk = R["top"] > -1e8

    def on(x, y):
        return RT.z_at(B, x, y) is not None
    mesh(B, "KERB")
    tot = {}
    for nm, r_test, r0, r1 in (("in", 208.4, 209.0, 209.0 + P["kerb_w"]), ("out", 221.6, 221.0 - P["kerb_w"], 221.0)):
        free = [not on(*th(r_test, 0.25 * k)) for k in range(1440)]
        runs, k = [], 0
        if all(free):
            runs = [(0.0, 360.0)]
        else:
            start = next(i for i in range(1440) if not free[i])
            k = 0
            while k < 1440:
                i = (start + k) % 1440
                if free[i]:
                    k0 = k
                    while k < 1440 and free[(start + k) % 1440]:
                        k += 1
                    runs.append((0.25 * (start + k0) + 0.4, 0.25 * (start + k) - 0.4))
                else:
                    k += 1
        L = 0.0
        for n_, (a0, a1) in enumerate(runs):
            if a1 - a0 < 0.5:
                continue
            B.deck_ring("kerb_ring_%s_%d" % (nm, n_), 0, 0, r0, r1, a0, a1, z=Z_ROAD + P["kerb_h"], thick=P["kerb_h"] + 0.3, mat="KERB", walk=False, step_deg=1.0)
            L += math.radians(a1 - a0) * (r0 + r1) / 2
        tot[nm] = (L, len(runs))
    return tot


# ================================================================ 周回（足す分）
def _arc(r, a0, a1, step=4.0, cx=0.0, cy=0.0):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / (n - 1))), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / (n - 1)))) for k in range(n)]


def make_extra_loops(B):
    """足す周回（閉じた折れ線）。戻り = [{"name", "pts", "drops", "level", "kind"}]。drops = 「この点で落ちる」点の番号 / level = 点ごとの層（0 = 地上・1 = 葉の上）"""
    e = B.ext
    out = []
    # 外環の内縁・外縁（縁から 1.5m 内側）。内縁は拠点の尖塔（(0, ±210)・r 4）を内へよける
    pin = []
    for k in range(240):
        a = 1.5 * k
        d = min(abs(((a - 90.0 + 180.0) % 360.0) - 180.0), abs(((a - 270.0 + 180.0) % 360.0) - 180.0))
        r = P["loop_ring_in_r"] - (9.5 * (0.5 + 0.5 * math.cos(math.pi * d / 5.5)) if d < 5.5 else 0.0)
        pin.append(th(r, a))
    out.append({"name": "ring_in", "pts": pin, "kind": "edge"})
    out.append({"name": "ring_out", "pts": [th(P["loop_ring_out_r"], 3.0 * k) for k in range(120)], "kind": "edge"})
    # 中州を出入りする周回（青の側 = 南西。赤の側 = y の鏡映）: 拠点の円 → 外環（内の車線）→ 入口 → 中州を左回り → 入口 → 外環（外の車線）→ 拠点の円で折り返す
    i = next(q for q in e["islands"] if q["team"] == "A")
    (cx, cy), u = i["c"], i["u"]
    rt_ = (u[1], -u[0])                                                # 入る向きの右
    ea = i["ent_ang"]

    def loc(al, la):
        return (cx + u[0] * al + rt_[0] * la, cy + u[1] * al + rt_[1] * la)
    orbit = [loc(-P["loop_isl_orbit"] * math.cos(math.radians(ps)), P["loop_isl_orbit"] * math.sin(math.radians(ps))) for ps in range(55, 306, 25)]
    ring_in_pt = (i["s"][0] + rt_[0] * P["loop_isl_lane"], i["s"][1] + rt_[1] * P["loop_isl_lane"])        # 外環の帯の中（r 212 のあたり）で入口の車線へ乗る
    ring_out_pt = (i["s"][0] - rt_[0] * P["loop_isl_lane"], i["s"][1] - rt_[1] * P["loop_isl_lane"])
    pts = _arc(212.5, 264.0, ea + 4.5, 4.0)                            # 拠点の西 → 入口の手前（内の車線・方位は減る）
    pts += [ring_in_pt, loc(-P["isl_R"], P["loop_isl_lane"])] + orbit + [loc(-P["isl_R"], -P["loop_isl_lane"]), ring_out_pt]
    pts += _arc(217.5, ea + 1.5, 274.5, 4.0)                           # 外の車線で拠点へ戻る
    pts += [(15.5, -205.0)] + _arc(14.0, 0.0, 180.0, 30.0, 0.0, -196.0) + [(-16.5, -205.0)]
    out.append({"name": "isle_SW", "pts": pts, "kind": "isle"})
    out.append({"name": "isle_NW", "pts": [(x, -y) for x, y in pts], "kind": "isle"})
    # 橋 → 落とし口 → 内部 → 東の入口 → 東の坂 → 門前の広場 → 門の道 → 東の門 → 外環 → 積み替えの台（青の側 = 南東。赤の側 = 鏡映）
    b = next(q for q in e["bridges"] if q["team"] == "A")
    rhat = b["rhat"]
    d0 = min(b["drops"], key=lambda d: abs(d["y"]))                    # 東の入口に近い方の落とし口
    leaf = [(b["hinge"][0], b["hinge"][1]), (b["kink"][0], b["kink"][1]), (rhat[0] * (P["tb_tip_r"] + 12.0), rhat[1] * (P["tb_tip_r"] + 12.0)), (d0["x"], d0["y"])]
    ground = [(d0["x"], d0["y"]), (27.0, -2.5), (35.0, -2.5), (43.0, -3.0), (50.0, -3.5), (70.0, -3.5), (89.0, -4.0), (97.0, -6.5), (108.0, -7.0), (122.0, -3.0), (160.0, -3.0), (198.0, -3.0), (207.0, -7.0)]
    ground += _arc(212.5, -4.0, b["ang"] - 360.0 + 3.5, 4.0) + [(rhat[0] * 206.0, rhat[1] * 206.0)]
    pts = leaf + ground[1:]
    lv = [1] * len(leaf) + [0] * (len(ground) - 1)
    out.append({"name": "bridge_SE", "pts": pts, "kind": "bridge", "drops": [len(leaf) - 1], "level": lv})
    out.append({"name": "bridge_NE", "pts": [(x, -y) for x, y in pts], "kind": "bridge", "drops": [len(leaf) - 1], "level": lv})
    return out


def loop_check(B, lp, edge_m=1.3, clear_m=2.0):
    """地上の点（level 0）が走れる面の上（縁から edge_m）・当たりから clear_m 以上か。戻り = (だめな標本の数, 標本の数, 最初のだめな点)"""
    R = B._R
    res = R["res"]
    walk = R["top"] > -1e8
    pts, lv = lp["pts"], lp.get("level") or [0] * len(lp["pts"])
    bad = n = 0
    first = None
    sol = [s["pts"] for s in B.solids]
    for k in range(len(pts)):
        k2 = (k + 1) % len(pts)
        if lv[k] or lv[k2]:
            continue
        (ax, ay), (bx, by) = pts[k], pts[k2]
        L = math.hypot(bx - ax, by - ay)
        for s in range(int(L) + 1):
            t = s / max(L, 1e-6)
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            n += 1
            ok = True
            for dx, dy in ((0, 0), (edge_m, 0), (-edge_m, 0), (0, edge_m), (0, -edge_m)):
                i_, j_ = int((x + dx - R["x0"]) / res), int((y + dy - R["y0"]) / res)
                if not (0 <= i_ < R["nx"] and 0 <= j_ < R["ny"] and walk[j_, i_]):
                    ok = False
            if ok:
                for q in sol:
                    xs = [p_[0] for p_ in q]
                    ys = [p_[1] for p_ in q]
                    if x < min(xs) - clear_m or x > max(xs) + clear_m or y < min(ys) - clear_m or y > max(ys) + clear_m:
                        continue
                    m_ = len(q)
                    dmin = min(_seg_d(x, y, q[c], q[(c + 1) % m_]) for c in range(m_))
                    if dmin < clear_m or bool(K._poly_mask(np.array([[x]]), np.array([[y]]), q)[0, 0]):
                        ok = False
                        break
            if not ok:
                bad += 1
                first = first or (round(x, 1), round(y, 1))
    return bad, n, first


def _seg_d(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / L2))
    return math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))


# ================================================================ 盤面
def make(state=None, mark_mode=None, quiet=False, fast=None):
    fast = (os.environ.get("C2P_FAST", "0") == "1") if fast is None else fast
    state = C.STATE if state is None else state
    mark_mode = C.MARK_MODE if mark_mode is None else mark_mode
    lines = []
    # ---- 土台（design_c2nc.make）を、コアの輪 A と闘技場の遮蔽 8 を作らせずに呼ぶ。経路は引かせない（c2nb の覚え書きへ書かせない）
    o_torus, o_box, o_cb = K.Board.torus, K.Board.box, CP.chamfered_box

    lowwall_cut, lowwall_cb = [], []

    def box_f(self, name, *a, **k):
        if str(name).startswith("plaza_cov"):
            return None
        if (not LOWWALLS) and str(name).startswith(LOWWALL_NAMES):
            # 🔴 tune6: 土台の遮蔽（中央レーン・サブ拠点・側面）を作らせない。鏡映の写し（sym）の数だけ数える
            lowwall_cut.extend([str(name) + s_ for s_ in {"xy": ("", "_mx", "_my", "_mxy"), "x": ("", "_mx"), "y": ("", "_my")}.get(k.get("sym"), ("",))])
            return None
        if PED_SPLIT and str(name) in PED_BOXES:
            # 🔴 β（docs/80 13.20 ③）: 結晶の台の箱 = 類 CRYS_PED（box の 8 番目の引数 mat。位置・寸法・solid は前のまま）
            mesh(self, "CRYS_PED")      # 新しい類のメッシュ（Board の CLASSES に無い）
            if len(a) >= 8:
                a = tuple(a[:7]) + ("CRYS_PED",) + tuple(a[8:])
            else:
                k = dict(k, mat="CRYS_PED")
        return o_box(self, name, *a, **k)

    def cb_f(B_, cx, cy, L, T_, h, yaw, z, *a, **k):
        if abs(z - Z_ARENA) < 1e-9:
            return None
        if (not LOWWALLS) and a and a[0] == "COVER":
            lowwall_cb.append((round(cx, 2), round(cy, 2)))      # 🔴 tune6: 土台の遮蔽の手続きの見え（面取りの箱・類 COVER）も作らせない
            return None
        return o_cb(B_, cx, cy, L, T_, h, yaw, z, *a, **k)
    K.Board.torus, K.Board.box, CP.chamfered_box = (lambda self, *a, **k: None), box_f, cb_f
    o_pillar = K.Board.pillar
    pencil_cut = []

    def pillar_f(self, name, *a, **k):
        if (not PENCILS) and str(name) in PENCIL_NAMES:
            pencil_cut.append(str(name))      # 🔴 β: 鉛筆型の結晶（標）を作らせない（見え・当たりとも）
            return None
        return o_pillar(self, name, *a, **k)
    K.Board.pillar = pillar_f
    o_rim_crys = C.rim_crys

    def rim_crys_f(B_, R, n, offset, h, n_per, seed, z=0.0, **k):
        return o_rim_crys(B_, R, n, offset, h, n_per, seed, z=z - RIM_DROP, **k)      # p249: 縁の結晶の群れ（と台の柱・崖の錨）を下げる。乱数の列は同じ = 位置と形は前のまま
    C.rim_crys = rim_crys_f
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            B = C.make(state=state, mark_mode=mark_mode, routes=False, quiet=True)
    finally:
        K.Board.torus, K.Board.box, CP.chamfered_box = o_torus, o_box, o_cb
        K.Board.pillar = o_pillar
        C.rim_crys = o_rim_crys
    B.pencil_cut = list(pencil_cut)
    assert PENCILS or sorted(set(pencil_cut)) == sorted(PENCIL_NAMES), "🔴 β: 鉛筆型の標 3 種（%s）のうち作らせなかったのは %s = 土台の名前が変わった" % (PENCIL_NAMES, pencil_cut)
    assert PENCILS or not [s_["name"] for s_ in B.solids if s_["name"].startswith(PENCIL_NAMES)], "🔴 β: 鉛筆型の標の当たりが残っている"
    lowwall_cut = sorted(set(lowwall_cut))      # 土台は盤面を 2 回組む（同じ名前が 2 回来る）= 名前で数える
    lowwall_cb = sorted(set(lowwall_cb))
    B.lowwall_cut = list(lowwall_cut)
    assert LOWWALLS or (len(lowwall_cut) == 10 and len(lowwall_cb) == 4), "🔴 tune6: 土台の遮蔽 10 基（中央レーン 4・サブ拠点 2・側面 4）のうち作らせなかったのは %d 基（%s）・見えの箱の呼び出し %d（4 のはず）= 土台の名前が変わった" % (len(lowwall_cut), lowwall_cut, len(lowwall_cb))
    assert LOWWALLS or not [s_["name"] for s_ in B.solids if s_["name"].startswith(LOWWALL_NAMES)], "🔴 tune6: 外したはずの遮蔽の当たりが残っている"
    B.rim_meta = dict(getattr(B, "rim_meta", None) or {}, rim_drop=RIM_DROP)      # p249: cc_slots が崖の底・遺跡の台を決める
    old = {"core": dict(B.c2nb["core"]), "core_tris": len(B.M["CORE"].I) // 3, "core_n": len(getattr(B.M["CORE"], "REC", []) or []),
           "r_in": B.c2nb["r_in"], "r_out": B.c2nb["r_out"], "ringA": B.c2nb["ringA"], "ringB": B.c2nb["ringB"], "walk": float((B._R["top"] > -1e8).sum())}
    B.name = "design_c2p"
    B.title = "C2P（盤面 B の増築 = コアの輪・中州 2・可動橋 2）"
    B.bridges, B.placeholders, B.relics, B.isles = [], [], [], []
    # ---- 前のコア（山・台 2 段・光の輪 B・床の線・闘技場の床の環）を外す
    for cls in ("CORE", "CRADLE", "MARK", "MARK2", "ZONE", "ARENA"):
        B.M[cls] = G.Mesh(cls)
    B.decks = [d for d in B.decks if d["name"] not in ("plaza", "core_dais", "core_dais2")]
    B.solids = [s for s in B.solids if s["name"] != "core"]
    ri, ro = P["core_ri"], P["core_ro"]
    # ---- 闘技場の床（1 枚の円・段差なし）と結晶の輪
    B.deck_disc("plaza", 0, 0, 50, z=Z_ARENA, thick=0.4, mat="ARENA")
    cm = build_crown(B)
    # 内部の低い遮蔽 4（対角・接線の向き）
    cx_, cy_ = th(P["core_cov_r"], 225.0)
    with B.slot("cover", key="CC_COVER_LOW_10", mode="collide_only"):
        B.box("core_cov", cx_, cy_, 10.0, 2.0, 1.8, 315.0, Z_ARENA, "COVER", sym="xy")
    with B.slot("cover", mode="render", record=False):
        CP.chamfered_box(B, cx_, cy_, 10.0, 2.0, 1.8, 315.0, Z_ARENA, "COVER", "GUNMETAL", "GLOW_W", sym="xy")
    # 空の光の輪: A = 空洞の上（白）/ B = 輪の外を巻く低い輪（制圧の印・8 区画）
    ringA = (cm["apex"] + P["ringA"][2], P["ringA"][0], P["ringA"][1])
    ringB = (P["ringB"][2], P["ringB"][0], P["ringB"][1])
    neon_info = {}
    if NEON_RINGS:
        # 🔴 tune6 段 2: 前の輪 A = 自分の類（形は前と同じ）+ 電光の殻 2 本（輪の軸のまわりの太い管・12 角 = 殻の内接の半径 0.966）
        mesh(B, "RINGA")
        B.torus(0, 0, ringA[0], ringA[1], ringA[2], mat="RINGA")
        for nm_, (z_, R_, _t) in (("A", ringA), ("B", ringB)):
            sh_, co_ = NEON_SHELL[nm_]
            torus_at(B, "NEON_%s" % nm_, 0.0, 0.0, z_, R_, sh_, seg=(120 if nm_ == "A" else 200), sides=12)
            neon_info["NEON_%s" % nm_] = {"collide": False, "walk": False, "no_shadow": True,
                                         "neon_ring": {"ring": nm_, "z": round(z_, 4), "R": R_, "shell": sh_, "core": co_, "tube_before": _t}}
    else:
        B.torus(0, 0, ringA[0], ringA[1], ringA[2], mat="GLOW_W")
    for k in range(8):
        C.torus_seg(B, "MARK" if k % 2 == 0 else "MARK2", ringB[0], ringB[1], ringB[2], 45.0 * k, 45.0 * (k + 1))
    # 床の光の線（制圧の印）: 内部の縁（輪の内の面の前）・輪の外の面の前・入口の敷居
    w2 = P["core_ent_w"] / 2
    for q0 in (0.0, 90.0, 180.0, 270.0):
        for rr_, w_ in ((ri - 0.8, 0.5), (ro + 0.8, 0.4)):
            aa = math.degrees(math.asin((w2 + 0.3) / rr_))
            B.glow_arc(0, 0, rr_, q0 + aa, q0 + 90.0 - aa, Z_ARENA, w=w_, mat="ZONE")
        ux_, uy_ = math.cos(math.radians(q0)), math.sin(math.radians(q0))
        for rr_ in (ri - 0.8, ro + 0.8):
            B.glow_line(ux_ * rr_ - uy_ * w2, uy_ * rr_ + ux_ * w2, ux_ * rr_ + uy_ * w2, uy_ * rr_ - ux_ * w2, Z_ARENA, w=0.4, mat="ZONE", mirror=False)
    # 🔴 実装役（状態の読みの直し）: 輪の形のコア = 芯の光（状態の色）を輪の真ん中の円へ（18 の結晶 v2 の材が読む）。ring_mid が無い設計 = 軸の柱（前の作り）
    B.core = {"x": 0.0, "y": 0.0, "z": Z_ARENA, "h": cm["apex"] - Z_ARENA, "ring_mid": (ri + ro) / 2, "ring_r": 10.0, "ring_k": 1.0}
    # ---- 場所: 案 B = 今の東西の広場は court・sub は中州
    for s in B.sites:
        if s["kind"] == "sub":
            s["kind"], s["name"], s["label"] = "court", {"subW": "courtW", "subE": "courtE"}[s["name"]], s["label"].replace("サブ拠点", "門前の広場")
    B.labels = [(("門前の広場" + lab[len("サブ拠点"):]) if lab.startswith("サブ拠点") else lab, pt) for lab, pt in B.labels if lab not in ("コア", "制圧エリア")]
    B.labels += [("コア（結晶の輪）", (0, 0, cm["apex"] + 6)), ("制圧エリア = 内部", (0.0, -18.0, Z_ARENA + 2.0))]
    # ---- 中州 2（西）・可動橋 2（東）
    B.ext = {"islands": [], "bridges": []}
    ia, ea, ba = P["isl_ang"], P["ent_ang"], P["tb_ang"]
    B.ext["islands"].append(add_island(B, "SW", ia, ea, "A"))
    B.ext["islands"].append(add_island(B, "NW", 360.0 - ia, 360.0 - ea, "B"))
    B.ext["bridges"].append(add_bridge(B, "SE", ba, "A"))
    B.ext["bridges"].append(add_bridge(B, "NE", 360.0 - ba, "B"))
    B.look = look_for(state, mark_mode)
    B.canyon = dict(CANYON)      # 🔴 渓谷（cc_stage7 が読む）
    B.class_info = dict(CLASS_INFO, **neon_info)      # tune6 段 2: 電光の殻の寸法（輪の高さは頂の高さから決まる = ここで足す）
    B.raster()
    kerb = ring_kerbs(B)
    B.raster()
    # ---- 経路（青の側。赤は陣営の写し）。覚え書き = c2p_routes_cache.json
    cache = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    n_cache0 = len(cache)
    # implementer (gate run 1): routes planned with 2.0 m clearance + string pulling hug the fence corners; the pursuit rig cuts ~1.8 m more -> 1-3 fence grazes per route
    #   (flank A 21.05 s vs B 20.27 s = +3.8%). Plan with ROUTE_CLEAR (hull half width 1.0 + corner cut 1.8 + 0.4).
    Pm, _, _ = RT.free_grid(B, clearance=ROUTE_CLEAR)
    sx_, sy_ = th(108, 235)
    B.route_info = {}
    for nm, st, vias, kind, sp in (("center", (0.0, -184.0), [], "main", "base"), ("flank_W", (-7.0, -184.0), [(sx_, sy_)], "flank", "base"),
                                   ("flank_E", (7.0, -184.0), [(-sx_, sy_)], "flank", "base"), ("fwd_sub", (-108.0, 0.0), [], "fwd", "fwd"),
                                   ("outer_W", (-7.0, -184.0), [th(215, 225), (-215.0, 0.0)], "outer", "base")):
        pts, L2, hit = RT.route(B, Pm, st, vias, ri, cache=cache, name="c2p/" + nm)
        B.route(nm, pts, kind=kind, spawn=sp)
        B.route_info[nm] = {"L2d": L2, "cached": hit, "start": st, "vias": vias}
    ctx = T.grid_ctx(B, ROUTE_CLEAR)
    isl_a = next(q for q in B.ext["islands"] if q["team"] == "A")
    isl_b = next(q for q in B.ext["islands"] if q["team"] == "B")
    br_a = next(q for q in B.ext["bridges"] if q["team"] == "A")

    def zpt(i):
        return (i["c"][0] - i["u"][0] * P["isl_zone_r"], i["c"][1] - i["u"][1] * P["isl_zone_r"])
    ext_routes = [("sub_own", (-7.0, -184.0), isl_a["c"], P["isl_zone_r"], "sub"), ("sub_core", zpt(isl_a), "CORE", ri, "sub"),
                  ("core_sub_enemy", (0.0, 0.0), isl_b["c"], P["isl_zone_r"], "sub"), ("bridge_root", (7.0, -184.0), br_a["apron"], 3.0, "bridge")]
    rl = {}
    for nm, st, gl, gr, kind in ext_routes:
        L3, L2, pts2, sm = T.route_pp(B, ctx, st, gl, gr, cache, "c2p/A/" + nm)
        B.route(nm, RT._densify_z(B, pts2), kind=kind, spawn="ext")
        rl[nm] = [L3, None]
        if not fast:
            st_b = (st[0], -st[1])
            gl_b = gl if gl == "CORE" else (gl[0], -gl[1])
            rl[nm][1] = T.route_pp(B, ctx, st_b, gl_b, gr, cache, "c2p/B/" + nm)[0]
    if len(cache) != n_cache0:
        io.open(CACHE, "w", encoding="utf-8", newline="\n").write(json.dumps(cache, ensure_ascii=False))
    # ---- 周回（足す分）= B.loops_extra（今の 8 本 = export_ue.make_loops が口の坂から作る物のまま）
    B.loop_arena_r = (44.5, 45.0, 44.0, 45.5, 46.0)        # 坂の周回の闘技場の弧 = 輪の外の回廊（r 39〜50）の中
    # 🔴 実装役（実走 slope2a）: 口の直線 → 回廊の弧 の直角の折れを円弧で丸める半径の候補 m（今の旋回半径 11.6m の機体が手前から曲がり始める道）。
    #    丸めないと、対角の口（輪に入口が無い向き）から入る機体が内へ膨らんで結晶の輪に触れた（壁 47 回・継ぎ目 9.4cm）
    B.loop_fillet_r = (12.0, 10.0, 8.0)
    # 🔴 実装役: 経路の到達 = 終点から 3m の内（前 = 原点から zone_r の内。自陣側サブへ・相手側サブへ・橋の根元へ の経路はコアで終わらない）
    B.route_arrive = "end"
    B.loops_extra = make_extra_loops(B)
    # ---- 框（今の框は残す。足す框は p_ で始める）
    add_cams(B)
    # ---- export_ue が読む値
    B.plaza = (0.0, 0.0, 50.0)
    B.zone_r, B.zone_r_in, B.core_base_r, B.fall_z = ri, 0.0, ro, -10.0
    B.c2nb.update({"core_h": cm["height"], "core": {"apex": cm["apex"], "height": cm["height"], "half": ro, "tris": cm["tris"]}, "r_in": 0.0, "r_out": ri,
                   "r_cov": P["core_cov_r"], "zone_w": ri, "ringA": ringA, "ringB": ringB, "zone_area_formula": math.pi * ri * ri})
    B.c2p_specs = cm["specs"]
    B.c2p = {"P": P, "crown": {k: v for k, v in cm.items() if k != "specs"}, "old": old, "ringA": ringA, "ringB": ringB, "kerb": kerb, "routes": rl}
    # ---- 検査の行
    lines += checks(B, cm, old, kerb, rl, fast)
    B.c2p_lines = lines
    if not quiet:
        for ln in lines:
            print(ln)
    # 🔴 tune6: 遮蔽の撤去の確かめ（外した 16 基・残した 4 基 = コアの内部）
    _cov_left = sorted(s_["name"] for s_ in B.solids if "_cov" in s_["name"])
    assert LOWWALLS or (len(getattr(B, "lowwall_cut", [])) == 16 and len(_cov_left) == 4 and all(n_.startswith(LOWWALL_KEEP) for n_ in _cov_left)), "🔴 tune6: 遮蔽の撤去 = 外した %d 基（16 のはず）・残った当たり %s（core_cov の 4 基のはず）" % (len(getattr(B, "lowwall_cut", [])), _cov_left)
    B.lowwall_keep = list(_cov_left)
    return B


def add_cams(B):
    e = B.ext
    ia, ib = e["islands"][0], e["islands"][1]
    ba = next(q for q in e["bridges"] if q["team"] == "A")
    B.drive_cam("p_isle_ent", ia["ring_pt"][0] - ia["u"][0] * 3.0, ia["ring_pt"][1] - ia["u"][1] * 3.0, ia["head"], label="外環の入口 → 中州（青の側 = 南西）")
    B.drive_cam("p_isle_in", ia["c"][0] - ia["u"][0] * 21.0, ia["c"][1] - ia["u"][1] * 21.0, ia["head"], label="中州の中（入口の橋の口）→ レリック")
    rh_ = ba["rhat"]
    yaw_in = (ba["ang"] + 180.0) % 360.0
    B.drive_cam("p_br_root", rh_[0] * 207.0, rh_[1] * 207.0, yaw_in, label="橋の根元（積み替えの台・青の側 = 南東）→ コア")
    rr = P["tb_rh"] - 0.6 * (P["tb_rh"] - P["tb_tip_r"])
    B.drive_cam("p_br_leaf", rh_[0] * rr, rh_[1] * rr, yaw_in, z_floor=deck_z(rr), label="倒れた葉の上（軸から 60%）→ コア")
    rr = P["tb_tip_r"] + 15.0
    B.drive_cam("p_br_head", rh_[0] * rr, rh_[1] * rr, yaw_in, z_floor=deck_z(rr), label="採取台の手前 → 内部の上")
    B.drive_cam("p_core_in", 0.0, -20.0, 90.0, z_floor=Z_ARENA, label="内部（南寄り）→ 北の入口")
    B.drive_cam("p_core_chute", -6.0, -8.0, math.degrees(math.atan2(-14.0 + 8.0, 20.0 + 6.0)) % 360.0, z_floor=Z_ARENA, label="内部 → 青の側の橋の鎖の筒（南東）")
    B.drive_cam("p_core_front", 0.0, -60.0, 90.0, label="コアの外（南の坂の上）→ 南の入口の正面")
    B.drive_cam("p_core_corr", 44.5 * math.cos(math.radians(250.0)), 44.5 * math.sin(math.radians(250.0)), 340.0, z_floor=Z_ARENA, label="輪の外の回廊（南西）→ 南の入口の脇")
    ex, ey = th(220.0, 200.0)
    B.drive_cam("p_edge_out", ex, ey, 20.0, label="外環の外縁に背を向けた機体（カメラは縁の外 r 223）", pair=False)
    ex, ey = th(210.0, 200.0)
    B.drive_cam("p_edge_in", ex, ey, 200.0, label="外環の内縁に背を向けた機体（カメラは内の空洞の上 r 207）", pair=False)


# ================================================================ 検査
def checks(B, cm, old, kerb, rl, fast):
    L = []
    ri, ro, w2 = P["core_ri"], P["core_ro"], P["core_ent_w"] / 2
    R = B._R
    walk = R["top"] > -1e8
    Xg, Yg = T.grid_xy(B)
    rr = np.hypot(Xg, Yg)
    blk = np.zeros(walk.shape, bool)
    for s in B.solids:
        if s["name"].startswith(("core_ring", "core_cov")):
            blk |= K._poly_mask(Xg, Yg, s["pts"])
    a_in = float(((rr <= ri) & walk & ~blk).sum())
    L.append("[C2P-CORE] 内部 = 半径 %.0f m・床 %.0f m²（式 %.0f）・遮蔽 4 を除く %.0f m² = 10 機で 1 機 %.0f m²（前の制圧エリア r %.1f〜%.0f = %.0f m²・1 機 %.0f）｜ 輪 = r %.0f〜%.0f（厚み %.0f m）・外の回廊 %.0f m ｜ 入口 4（北・南・東・西）幅 %.0f m" % (
        ri, float(((rr <= ri) & walk).sum()), math.pi * ri * ri, a_in, a_in / 10.0, old["r_in"], old["r_out"], math.pi * (old["r_out"] ** 2 - old["r_in"] ** 2), math.pi * (old["r_out"] ** 2 - old["r_in"] ** 2) / 10.0,
        ri, ro, ro - ri, 50.0 - ro, P["core_ent_w"]))
    turn = 11.6
    L.append("[C2P-CORE] 旋回の円（半径 %.1f m【事実・XGearCCTuning の式。実測 10.9〜11.3】）: 内部に 2 つ並ぶ（直径 %.1f × 2 = %.1f ≤ 内部の直径 %.0f %s）・遮蔽（r %.0f〜%.0f）と輪の間 %.0f m = 輪に沿う周回（半径 %.1f）は回れる %s・外の回廊 %.0f m ≥ 旋回の半径 %s" % (
        turn, 2 * turn, 4 * turn, 2 * ri, "✅" if 4 * turn <= 2 * ri else "🔴", P["core_cov_r"] - 1, P["core_cov_r"] + 1, ri - P["core_cov_r"] - 1,
        (ri + P["core_cov_r"] + 1) / 2, "✅" if (ri + P["core_cov_r"] + 1) / 2 >= turn else "🔴", 50.0 - ro, "✅" if 50.0 - ro >= 10.9 else "🔴（実測の下限 10.9 より狭い）"))
    L.append("[C2P-CORE] 結晶 %d 本（鏡映を含む・うち輪を閉じるために足した %d 本）・三角形 %d（前の山 %d 本・%d 枚）・頂 z %.1f（床から %.1f m・前 %.1f m）｜ 床 + 1.2m より下の頂点: r %.2f〜%.2f（帯 %.0f〜%.0f の内 %s）・入口の幅の内 %d 点 %s ｜ 輪の閉じ（方位 0.3° おき・床 + 0.6m で半径の線が結晶に当たらない方位）%d / %d %s" % (
        cm["n"], cm["n_fill"], cm["tris"], old["core_n"], old["core_tris"], cm["apex"], cm["height"], old["core"]["height"], cm["low_r_min"], cm["low_r_max"], ri, ro,
        "✅" if cm["low_r_min"] >= ri and cm["low_r_max"] <= ro else "🔴", cm["gap_low_verts"], "✅" if cm["gap_low_verts"] == 0 else "🔴", cm["open"], cm["open_tot"], "✅" if cm["open"] == 0 else "🔴"))
    # 入口の軸から内部が見える割合（機体の帯・射程 66m・外の点 = 入口の軸の上 r 45〜100）
    free = (rr <= ri) & walk & ~blk
    cells = np.argwhere(free)[::5]
    occ = [s["pts"] for s in B.solids if s["name"].startswith(("core_ring", "core_cov"))]
    src = [(sx * r_, sy * r_) for r_ in (45.0, 60.0, 80.0) for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [(sx * 44.5 * 0.7071, sy * 44.5 * 0.7071) for sx in (1, -1) for sy in (1, -1)]
    seen = np.zeros(len(cells), bool)
    for (px, py) in src:
        for c, (j, i) in enumerate(cells):
            if seen[c]:
                continue
            x, y = float(Xg[j, i]), float(Yg[j, i])
            if math.hypot(x - px, y - py) > 66.0:
                continue
            if not any(_seg_hits(px, py, x, y, q) for q in occ):
                seen[c] = True
    L.append("[C2P-SIGHT] 内部の床のうち、外（入口の軸の上 r 45 / 60 / 80 の 12 点 + 回廊の対角 4 点）から射程 66 m で見通せる割合 %.1f%%（当たり = 輪の 4 つの弧 + 遮蔽 4 の柱で近似・標本 %d）= 残りは外から見えない【導】" % (
        100.0 * seen.mean(), len(cells)))
    # 橋
    g = bridge_geom(P["tb_ang"])
    gu = bridge_geom(P["tb_ang"], 90.0)
    V = np.array(B.M["CORE"].P)
    for b in B.ext["bridges"]:
        al = V[:, 0] * b["rhat"][0] + V[:, 1] * b["rhat"][1]
        la = np.abs(V[:, 0] * b["that"][0] + V[:, 1] * b["that"][1])
        hw = np.where(al <= P["tb_tip_r"] + P["tb_head"][1], P["tb_head"][0] / 2, P["tb_w"] / 2)
        sel = (al >= P["tb_tip_r"] - 0.5) & (al <= 50.0) & (la <= hw + 0.3)
        under = np.array([deck_z(float(a_)) - P["tb_thick"] for a_ in al[sel]]) - V[sel, 2] if sel.any() else np.array([99.0])
        side = (al >= P["tb_tip_r"] - 0.5) & (al <= 50.0) & (la > hw + 0.3) & (la <= hw + 3.0) & (V[:, 2] > np.array([deck_z(float(a_)) for a_ in al]) - P["tb_thick"])
        d_ok = all(math.hypot(d["x"], d["y"]) + math.hypot(*d["size"]) / 2 <= ri - 1.0 for d in b["drops"])
        L.append("[C2P-BRIDGE] 橋 %s（方位 %.0f°・%s の側）: 落とし口 2 = r %.1f・床 z %.2f → 内部の床 z %.1f = %.1f m（自由落下 %.2f s）・筒の外の角 r ≤ %.1f < 内部 %.0f %s ｜ 葉の下の結晶との上下のすき間 最小 %.2f m %s・葉の脇 3 m の内で葉より高い結晶の頂点 %d 点" % (
            b["name"], b["ang"], {"A": "青", "B": "赤"}[b["team"]], math.hypot(b["drops"][0]["x"], b["drops"][0]["y"]), b["hatch_z"], Z_ARENA, b["hatch_z"] - Z_ARENA,
            math.sqrt(2 * (b["hatch_z"] - Z_ARENA) / 9.8), max(math.hypot(d["x"], d["y"]) + math.hypot(*d["size"]) / 2 for d in b["drops"]), ri, "✅ 真下は内部" if d_ok else "🔴",
            float(under.min()), "✅" if under.min() >= 1.0 else "🔴", int(side.sum())))
    rA, rB = B.c2p["ringA"], B.c2p["ringB"]
    gapB = deck_z(rB[1]) - P["tb_thick"] - (rB[0] + rB[2])
    low = {"mid": 1e9, "halo": 1e9, "rail": 1e9, "ringB": 1e9, "floor": 1e9}
    for a in np.arange(90.0, P["tb_slope"] - 0.01, -0.5):
        for (r_, z_) in leaf_profile(float(a)):
            for key, (ra, rb, zs) in (("mid", (101.0, 115.0, 0.05)), ("halo", (75.0, 81.0, 12.0)), ("rail", (75.0, 81.0, 13.5)),
                                      ("ringB", (rB[1] - rB[2], rB[1] + rB[2], rB[0] + rB[2])), ("floor", (P["tb_tip_r"], 50.0, Z_ARENA))):
                if ra <= r_ <= rb:
                    low[key] = min(low[key], z_ - zs)
    L.append("[C2P-BRIDGE] 葉 = 長さ %.1f m（主部 %.1f + 先の部 %.1f・前 169.6）・先の端 r %.1f・床板 z %.2f ｜ 立った頂 z %.1f m・影 %.0f m（前 169.6 / 271）｜ 倒れる間の下面のすき間の最小: 中環 %.2f・水道橋の上面 %.2f・欄干の頭 %.2f・光の輪 B の管の頭 %.2f（倒れた姿 %.2f）・闘技場の床 %.2f m ｜ 光の輪 A（R %.0f + 管 %.1f = %.1f）< 先の端 r %.1f %s" % (
        g["L"], g["L1"], g["L2"], P["tb_tip_r"], deck_z(P["tb_tip_r"]), gu["tip"][2], gu["tip"][2] / T.TAN_EL, low["mid"], low["halo"], low["rail"], low["ringB"], gapB, low["floor"],
        rA[1], rA[2], rA[1] + rA[2], P["tb_tip_r"], "✅" if rA[1] + rA[2] < P["tb_tip_r"] - 1.0 else "🔴"))
    # 走れる面・対称
    a_new = float(walk.sum())
    a_blk = float((walk & blk).sum())
    L.append("[C2P-WALK] 走れる面の格子（1 m）: 前 %.0f → 後 %.0f m²（+%.0f）｜ うち結晶の輪と内部の遮蔽の下 %.0f m²（床は 1 枚の円 = 当たりで入れない）→ 入れる面 %.0f m² ｜ 葉 2 本（2 層目・格子の外）≈ %.0f m²" % (
        old["walk"], a_new, a_new - old["walk"], a_blk, a_new - a_blk, 2 * ((P["tb_rh"] - P["tb_tip_r"] - P["tb_head"][1]) * (P["tb_w"] - 1.0) + P["tb_head"][0] * P["tb_head"][1] - 2 * P["tb_hatch"][0] * P["tb_hatch"][1])))
    sy_, sx_ = int((walk != walk[::-1, :]).sum()), int((walk != walk[:, ::-1]).sum())
    sol_y = _solid_sym(B)
    L.append("[C2P-SYM] 鏡映 y → −y の不一致: 走れる面 %d セル %s・当たりの柱の足元 %d セル %s ｜ 鏡映 x → −x の不一致 %d セル（東 = 橋・西 = 中州 = 設計どおり）" % (
        sy_, "✅" if sy_ == 0 else "🔴", sol_y, "✅" if sol_y == 0 else "🔴", sx_))
    L.append("[C2P-EDGE] 外環の縁: 白い線は元から内縁・外縁の 2 本（r 209.6・220.4）= 足さない ｜ 縁石（高さ %.2f m < 浮き 0.15 m・幅 %.2f m・当たり無し）= 内縁 %.0f m（%d 区間）・外縁 %.0f m（%d 区間）= 縁の外が走れる面の所（拠点・門・中州の入口・積み替えの台）は置かない ｜ 中州 2・入口の橋 2・積み替えの台 2 = 縁の線 + 縁石" % (
        P["kerb_h"], P["kerb_w"], kerb["in"][0], kerb["in"][1], kerb["out"][0], kerb["out"][1]))
    # 場所・経路
    kinds = {}
    for s in B.sites:
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
    L.append("[C2P-SITE] 場所の行 %d（%s）= 前 13 → 後 %d: sub 2 行は中州（isle_SW・isle_NW）・前の sub 2 行は court（courtW・courtE）・bridge 2 行（br_SE・br_NE）を足した" % (
        len(B.sites), "・".join("%s %d" % kv for kv in sorted(kinds.items())), len(B.sites)))
    N = B.numbers()
    for r in N["routes"]:
        if r["team"] == "A":
            L.append("[C2P-ROUTE] %-15s %6.1f m・最大勾配 %.1f° ｜ 到達 A/O/S/D %s s%s" % (
                r["name"], r["L"], r["slope_max"], " / ".join("%.1f" % x["travel"] for x in r["roles"]),
                "" if r["off_walk_frac"] == 0 else " ｜ 🔴 走れる面の外 %.1f%%" % (100 * r["off_walk_frac"])))
    for s in N["symmetry"]:
        if abs(s["diff"]) > 1e-9:
            L.append("[C2P-ROUTE] 🔴 対称 %s 青 %.1f / 赤 %.1f" % (s["name"], s["A"], s["B"]))
    if not fast:
        L.append("[C2P-ROUTE] 赤の側を別に引いた長さとの差（鏡映でなく引き直し）: %s" % " / ".join("%s %+.2f%%" % (k, 100 * (v[1] / v[0] - 1)) for k, v in rl.items()))
    br = next(q for q in B.bridges if q["team"] == "A")
    Lr = rl["bridge_root"][0] + 6.0
    Lb = g["L"] - P["tb_head"][1] / 2 / math.cos(math.radians(P["tb_slope2"]))
    L.append("[C2P-ROUTE] 橋の道のり（書けなかった所 = 葉の上と落下は経路の道具の外 → B.bridges[].path と drops）: 出撃点 → 根元 %.1f + 軸まで 6 + 葉の上 %.1f = %.1f m ｜ 到達 A/O/S/D %s s（坂の上の速さ = 平地と同じ【仮定】）+ 落下 %.2f s" % (
        Lr - 6.0, Lb, Lr + Lb, " / ".join("%.1f" % T.tt(Lr + Lb, v, a) for _, v, a in ROLES), math.sqrt(2 * (br["drops"][0]["z_top"] - Z_ARENA) / 9.8)))
    B.raster(res=0.5)
    for lp in B.loops_extra:
        bad, n, first = loop_check(B, lp, edge_m=1.0 if lp["kind"] == "edge" else 1.3)
        Ln = sum(math.hypot(lp["pts"][(k + 1) % len(lp["pts"])][0] - lp["pts"][k][0], lp["pts"][(k + 1) % len(lp["pts"])][1] - lp["pts"][k][1]) for k in range(len(lp["pts"])))
        L.append("[C2P-LOOP] %-10s %d 点・%.0f m・地上の標本 %d のうち 縁から 1.3 m / 当たりから 2.0 m の内 %d %s%s%s" % (
            lp["name"], len(lp["pts"]), Ln, n, bad, "✅" if bad == 0 else "🔴", (" 最初 %s" % (first,)) if bad else "", (" ｜ 落ちる点 = %s 番・葉の上の点 %d" % (lp["drops"], sum(lp["level"]))) if lp.get("drops") else ""))
    B.raster()
    L += turn_table(a_in)
    if not fast:
        L += sight_variants(B, cells, Xg, Yg)
        L += fairness(B)
    return L


def _seg_hits(ax, ay, bx, by, poly):
    n = len(poly)
    for k in range(n):
        (cx, cy), (dx, dy) = poly[k], poly[(k + 1) % n]
        d1 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        d2 = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        d3 = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx)
        d4 = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx)
        if (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0):
            return True
    return False


PACK = [1.0, 2.0, 2.1547, 2.4142, 2.7013, 3.0, 3.0, 3.3048, 3.6131, 3.8130, 3.9238, 4.0296, 4.2361, 4.3284, 4.5213, 4.6154, 4.7920, 4.8637, 4.8637, 5.1223]


def pack_count(r_in, R):
    """radius-R circles that fit in a disc of radius r_in (known optimal packings up to 20; above that an area estimate, marked ~)"""
    q = r_in / R
    n = 0
    for k, v in enumerate(PACK):
        if q >= v - 1e-9:
            n = k + 1
    if q > PACK[-1]:
        return int(0.78 * q * q), "~"
    return n, ""


def turn_arc_max(lane_to_face, half_gap=6.0, hull=1.0, margin=0.5):
    """largest turn radius that takes a craft from a lane (lane_to_face m outside the wall face, moving along the wall) through a 90 deg turn into the gap"""
    use = half_gap - hull - margin
    best = 0.0
    r = 2.0
    while r <= 60.0:
        c = 1.0 - (lane_to_face - hull) / r
        if -1.0 <= c <= 1.0:
            sn = math.sqrt(max(0.0, 1.0 - c * c))
            if (r - use) - r * sn <= half_gap - hull:
                best = r
        r += 0.25
    return best


def turn_table(a_in):
    """C-2P: the sizes are not tied to today's turn radius 11.6 m. For R = 11.6 / 8 / 6 / 4: circles that fit, area per craft over one turn circle, crossing vs one full turn, entry pass"""
    ri, ro = P["core_ri"], P["core_ro"]
    L = []
    rmax_corr = turn_arc_max((50.0 + ro) / 2 - ro)
    rmax_out = turn_arc_max(47.5 - ro)
    rmax_isle_in, rmax_isle_out = turn_arc_max(212.5 - 209.0), turn_arc_max(217.5 - 209.0)
    a_isle = (math.pi * P["isl_R"] ** 2 - (3 if LOWWALLS else 0) * P["isl_cov"][0] * P["isl_cov"][1] - math.pi * P["ped_r"] ** 2)      # tune6: 中州の遮蔽を外した = 床の面積から引かない
    vmax = ROLES[0][1]
    L.append("[C2P-TURN] sizes vs turn radius R (today: R 11.6 m by the formula v / omega, measured 10.9-11.3; speeds 12.5 / 11 / 10 / 9 m/s = today's handling, to be re-measured when the handling changes)")
    L.append("[C2P-TURN] core interior r %.0f (floor %.0f m2 without covers): U-turn inside needs r >= 2R + 1 | entry w %.0f m: a 90 deg turn from the corridor lane fits up to R %.1f m (mid lane) / %.1f m (outer lane r 47.5); straight in from the N/S/E/W ramps = no turn | islet r %.0f: entry from the ring lane fits up to R %.1f (inner lane) / %.1f (outer lane)" % (
        ri, a_in, P["core_ent_w"], rmax_corr, rmax_out, P["isl_R"], rmax_isle_in, rmax_isle_out))
    for R in (11.6, 8.0, 6.0, 4.0):
        n, ap = pack_count(ri - 1.0, R)
        ni, api = pack_count(P["isl_R"] - 1.0, R)
        ratio = (a_in / 10.0) / (math.pi * R * R)
        v_gap = vmax * min(1.0, rmax_corr / R)
        L.append("[C2P-TURN] R %4.1f m: core interior = turn circles %s%d (10 craft) | area per craft / one turn circle = %.2f (accepted boards at R 11.6: board A 1.35, zone of C-2N-C 1.53, N1 plaza 1.78) | crossing (62 m) / one full turn = %.2f | U-turn room r - (2R + 1) = %+.1f m | entry from the corridor at full speed %s (R limit %.1f m -> %.1f m/s if R scales with speed) || islet = turn circles %s%d, area per craft (5) / turn circle = %.2f" % (
            R, ap, n, ratio, (2 * ri) / (2 * math.pi * R), ri - (2 * R + 1), "yes" if R <= rmax_corr else "no", rmax_corr, v_gap, api, ni, (a_isle / 5.0) / (math.pi * R * R)))
    for nm, v, a in ROLES:
        L.append("[C2P-TURN] crossing the interior end to end (62 m) %-9s %.1f s at %.1f m/s (today's handling)" % (nm, 62.0 / v, v))
    return L


def sight_variants(B, cells, Xg, Yg):
    """入口の幅・内部の遮蔽・中心の芯を変えたときに、外から見通せる内部の床の割合（当たりは柱で近似・建てた形は既定だけ）"""
    ri, ro = P["core_ri"], P["core_ro"]
    src = [(sx * r_, sy * r_) for r_ in (45.0, 60.0, 80.0) for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    cov = [s["pts"] for s in B.solids if s["name"].startswith("core_cov")]
    out = []
    for lab, w, use_cov, heart in (("w 10", 10.0, True, 0.0), ("w 12 = default", 12.0, True, 0.0), ("w 14", 14.0, True, 0.0), ("w 12 no covers", 12.0, False, 0.0), ("w 12 + centre block r 4", 12.0, True, 4.0)):
        occ = list(cov) if use_cov else []
        w2 = w / 2
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            ao, ai = math.asin(w2 / ro), math.asin(w2 / ri)
            pts = [(ro * math.cos(ao + (math.pi / 2 - 2 * ao) * k / 12), ro * math.sin(ao + (math.pi / 2 - 2 * ao) * k / 12)) for k in range(13)]
            pts += [(ri * math.cos(math.pi / 2 - ai - (math.pi / 2 - 2 * ai) * k / 12), ri * math.sin(math.pi / 2 - ai - (math.pi / 2 - 2 * ai) * k / 12)) for k in range(13)]
            occ.append([(sx * x, sy * y) for x, y in pts])
        if heart > 0:
            occ.append(T.ngon(0.0, 0.0, heart))
        seen = n = 0
        for (j, i) in cells[::2]:
            x, y = float(Xg[j, i]), float(Yg[j, i])
            if heart > 0 and math.hypot(x, y) < heart:
                continue
            n += 1
            for (px, py) in src:
                if math.hypot(x - px, y - py) <= 66.0 and not any(_seg_hits(px, py, x, y, q) for q in occ):
                    seen += 1
                    break
        out.append("%s: %.1f%%" % (lab, 100.0 * seen / max(1, n)))
    return ["[C2P-SIGHT] variants (visible share of the interior floor from the 12 points on the entry axes, range 66 m): " + " / ".join(out)]


def _solid_sym(B):
    Xg, Yg = T.grid_xy(B)
    m = np.zeros(Xg.shape, bool)
    for s in B.solids:
        m |= K._poly_mask(Xg, Yg, s["pts"])
    return int((m != m[::-1, :]).sum())


def fairness(B):
    """光の公平: 影の割合の青と赤の差（今ある物 + 増築・葉は立った姿 / 倒れた姿）と、自陣側の橋を登る向きの照度"""
    L = []
    occ0 = [(s["pts"], s["z0"], s["z1"]) for s in B.solids if s["z1"] > 0.3 and not s["name"].startswith("core_ring")]
    for c in B.crys:
        for sx, sy in D._variants("xy")[:c["copies"]]:
            occ0.append((T.ngon(sx * c["x"], sy * c["y"], max(1.0, c["spread"])), c["z"], c["top"]))
    for sgn in (1, -1):
        for (d, a, Ln, r0, tilt, yaw) in B.c2p_specs:
            occ0.append((T.ngon(d * math.cos(math.radians(a)), sgn * d * math.sin(math.radians(a)), r0, 6), Z_ARENA, Z_ARENA + Ln * math.cos(math.radians(tilt))))
    for r_ in B.relics:
        occ0.append((T.ngon(r_["x"], r_["y"], P["relic_r"], 6), r_["z"] - r_["h"] / 2, r_["z"] + r_["h"] / 2))
    up, dn = [], []
    for b in B.ext["bridges"]:
        ang, rhat = b["ang"], b["rhat"]
        gu = bridge_geom(ang, 90.0)
        rh = P["tb_rh"]
        lean = rh - math.hypot(gu["tip"][0], gu["tip"][1])
        up.append((T.rect_poly(rhat[0] * (rh - 0.8), rhat[1] * (rh - 0.8), P["tb_thick"], P["tb_w"], ang), Z_ROAD, gu["kink"][2]))
        rm = rh - (P["tb_thick"] + lean) / 2
        up.append((T.rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_thick"] + lean, P["tb_w"], ang), gu["kink"][2], gu["tip"][2]))
        up.append((T.rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_thick"] + lean, P["tb_head"][0], ang), gu["tip"][2] - P["tb_head"][1], gu["tip"][2]))
        r, r_end = rh, P["tb_tip_r"] + P["tb_head"][1]
        while r > r_end + 1e-6:
            r2 = max(r_end, r - 5.0)
            dn.append((T.rect_poly(rhat[0] * (r + r2) / 2, rhat[1] * (r + r2) / 2, r - r2, P["tb_w"], ang), deck_z(r) - P["tb_thick"], deck_z(r2) + P["tb_parapet"]))
            r = r2
        rm = P["tb_tip_r"] + P["tb_head"][1] / 2
        dn.append((T.rect_poly(rhat[0] * rm, rhat[1] * rm, P["tb_head"][1], P["tb_head"][0], ang), deck_z(r_end) - P["tb_thick"], deck_z(P["tb_tip_r"]) + 1.6))
    Xg, Yg = T.grid_xy(B)
    walk = B._R["top"] > -1e8
    rr = np.hypot(Xg, Yg)
    by = {}
    for d in B.decks:
        if d["walk"]:
            by[d["name"]] = by.get(d["name"], np.zeros(walk.shape, bool)) | T.deck_mask(d, Xg, Yg)

    def U(pre):
        m = np.zeros(walk.shape, bool)
        for k, v in by.items():
            if k == pre or k.startswith(pre + "_m") or k.startswith(pre + "_"):
                m |= v
        return m & walk
    S, N = Yg < 0, Yg > 0
    reg = [("中央レーン", U("lane_c") | U("ramp_c")), ("側面の道", U("flank")), ("中環", U("ring_mid")), ("輪の外の回廊", walk & (rr <= 50) & (rr > P["core_ro"])),
           ("内部", walk & (rr <= P["core_ri"])), ("外環", U("outer_ring")), ("拠点", U("baseA") | U("baseB")), ("中州", U("isle")), ("積み替えの台", U("tb_apron"))]
    rows, worst = [], 0.0
    for lab, occ in (("今 + 増築（葉なし）", occ0), ("葉が立った姿", occ0 + up), ("葉が倒れた姿", occ0 + dn)):
        Sh = T.shade(B, occ)
        parts = []
        for nm, m in reg:
            a, b = m & S, m & N
            pa, pb = 100.0 * (Sh & a).sum() / max(1, a.sum()), 100.0 * (Sh & b).sum() / max(1, b.sum())
            worst = max(worst, abs(pb - pa))
            parts.append("%s %.1f / %.1f" % (nm, pa, pb))
        rows.append("[C2P-FAIR] 影の割合 %%（青 = 南半分 / 赤 = 北半分）%s: %s" % (lab, "・".join(parts)))
    L += rows
    ev = []
    for b in B.ext["bridges"]:
        hd = (b["ang"] + 180.0) % 360.0
        ev.append((b["team"], NL.E_vert((hd + 180.0) % 360.0) / NL.E_vert(180.0), abs(((hd - 180.0 + 180.0) % 360.0) - 180.0)))
    ev.sort()
    L.append("[C2P-FAIR] 影の割合の青と赤の差の最大 %.2f ポイント %s ｜ 自陣側の橋を登る向きに正対する面の照度（西面 = 1）青 %.2f / 赤 %.2f（比 %.2f %s）・太陽の水平の角 青 %.0f° / 赤 %.0f°【導・近似】" % (
        worst, "✅" if worst < 0.05 else "🔴", ev[0][1], ev[1][1], ev[1][1] / ev[0][1], "✅" if abs(ev[1][1] / ev[0][1] - 1) < 1e-6 else "🔴", ev[0][2], ev[1][2]))
    return L


def build():
    return make()


if __name__ == "__main__":
    make()
