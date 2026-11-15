# -*- coding: utf-8 -*-
"""ext0（設計役・段 0 = 形と数だけ・建てない）: 盤面 B「ハロー・ベイスン」の増築の仮の形。
   design_c2nc.make() の盤面を読み込み（1 文字も変えない）、その上に 中州 2 + 入口の橋 2 + 可動橋（サードストレートブリッジ）2 を足した Board を返す。

   🔴 既存のファイルへ書かない:
      design_c2nc.make(routes=True) は c2nb_route.save_cache() で tools/c2n/designer/c2nb_routes_cache.json（追跡ファイル）へ書く。
      → この台本は import の直後に RT.CACHE を作業 dir へ向け替える（既存の中身を作業 dir へ写してから読む = 経路は引き直さない）。
      出力（glb・図・数）は呼ぶ側が作業 dir を渡す（run.py <この台本> <作業 dir>）。

   置き方の案（EXT0_PLAN）:
      R  = 既定 = 参照どおり（180° 回転）: 中州 = 南東（青の側）+ 北西（赤の側）/ 橋 = 南西（青の側）+ 北東（赤の側）
      MW = 別案（鏡映 y → −y）: 中州 = 南西 + 北西（西 = 日の側）/ 橋 = 南東 + 北東
      ME = 別案（鏡映 y → −y）: 中州 = 南東 + 北東 / 橋 = 南西 + 北西
   橋の姿（EXT0_BRIDGE）: down = 倒れた姿（書き出しの框）/ up = 立った姿（終盤まで）
   py -3 -X utf8 -B tools/c2n/kit/run.py tools/c2n/ext0/design_ext0.py <作業 dir> --no-render   （数と図だけ）"""
import contextlib
import io
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C2N = os.path.dirname(HERE)
KIT = os.path.join(C2N, "kit")
DES = os.path.join(C2N, "designer")
for p in (KIT, DES):
    if p not in sys.path:
        sys.path.insert(0, p)

WORK = os.environ.get("EXT0_WORK") or os.path.join(os.environ.get("TEMP", HERE), "claude", "dc90ace8c32ba409",
                                                    "9275d9ef-9828-4311-8e27-9ea194115cc7", "scratchpad", "lc1", "ext0")
os.makedirs(WORK, exist_ok=True)

import c2nb_route as RT  # noqa: E402

_SRC_CACHE = RT.CACHE
_MY_CACHE = os.path.join(WORK, "routes_cache_ext0.json")
if not os.path.exists(_MY_CACHE) and os.path.exists(_SRC_CACHE):
    shutil.copyfile(_SRC_CACHE, _MY_CACHE)          # 読むだけ（元のファイルは開いて写すだけ）
RT.CACHE = _MY_CACHE                                 # 🔴 以後の load_cache / save_cache は作業 dir

import c2n_kit as K  # noqa: E402
import design_c2nc as C  # noqa: E402
import design_default as D  # noqa: E402

G = K.G
Z_ROAD, Z_PLAZA, Z_TER, TH, Z_ARENA = C.Z_ROAD, C.Z_PLAZA, D.Z_TER, D.TH, C.Z_ARENA

# ================================================================ 増築の値（1 か所・ext0_calc.py と図はここを読む）
P = {
    # ---- 中州（サブ拠点）
    "isl_r_c": 162.0,          # 中心の半径 = 中環の外の縁 115 と外環の内の縁 209 の中点
    "isl_ang": 321.0,          # 中心の方位（南東）。参照の 4 つの読みの平均 = r 159.7・314.7°。読みのばらつき（21 m）の内で 18 m ずらし、今の結晶が床に掛からない所へ
    "isl_R": 26.0,             # 床の半径（拠点の円 r 26 と同じ・参照の丸の横の差し渡し 50〜62m = 半径 25〜31m の内）
    "isl_zone_r": 18.0,        # 制圧の環の半径（今のサブ拠点の広場 r 18 と同じ）
    "ent_ang": 307.0,          # 入口の橋の根元（外環）の方位 = 中州の方位から自陣の拠点の側へ 14°（参照 = 7〜16°）
    "ent_w": 12.0,             # 入口の橋の幅（外環・門の道と同じ 12m）
    "ent_r0": 212.0,           # 入口の橋の外の端（外環の帯 209〜221 の中 = 重ねてつなぐ）
    "isl_cov_d": 13.0,         # 遮蔽の中心 = 中州の中心から 13m（制圧の環の中）
    "isl_cov": (6.0, 2.0, 1.8),  # 遮蔽の箱（長さ・厚み・高さ）= 今の遮蔽 CC_COVER_LOW_06 と同じ
    "ped_r": 3.0, "ped_h": 1.2,  # レリックの台座（当たりあり = 中心の遮蔽を兼ねる）
    "relic_h": 6.0, "relic_r": 1.25, "relic_zc": 6.0,   # 宙に浮くレリック（RELIC_01 の比 0.38 : 1 : 0.42 を高さ 6m に）= 下端 z 5.0・上端 z 11.0
    "halo_R": 4.5, "halo_tube": 0.35,                   # レリックの光の輪（制圧の印 = コアの輪 B と同じ言葉）
    # ---- 可動橋（サードストレートブリッジ）
    "tb_ang": 215.0,           # 根元の方位（南西。参照の 2 本の回転の平均 34.4° / 214.4° → 水道橋の上の結晶 27.9° / 41.5° の真ん中 34.7°）
    "tb_rh": 197.0,            # 軸（心棒）の半径 = 積み替えの台の内の縁
    "tb_apron_w": 24.0,        # 積み替えの台の幅（外環の内の縁 209 → 197 の 12m × 24m）
    "tb_w": 10.0,              # 葉（桁）の幅
    "tb_thick": 1.6,           # 葉の厚み（床板の上面から下面。桁は床の上に出して腰壁を兼ねる）。2.0 だと水道橋の欄干の頭 z 13.5 に r 81 で当たる
    "tb_slope": 7.5,           # 葉の主部（軸 → 折れ点）の倒れた姿の勾配°（今の坂 7.9° の内）
    "tb_kink_r": 78.0,         # 葉の折れ点 = ハローの水道橋の上の受け台（r 78）
    "tb_slope2": 3.8,          # 葉の先の部（折れ点 → 先）の勾配° = 先の床板が光の輪 B（管の下端 z 22.7）の 3.7 m 下で止まる
    "tb_tip_r": 28.5,          # 先の端の半径（光の輪 B の外の縁 25.2 から 3.3m 外）
    "tb_head": (18.0, 9.0),    # 先の採取台（接線 18m × 半径 9m）
    "tb_hatch": (5.0, 5.0, 6.0),   # 落とし口（接線 5 × 半径 5m・中心の接線の位置 ±6m）
    "tb_tower": (5.0, 5.0, 26.0, 9.5),   # 軸の塔（5 × 5 × 26m・軸の線の上・接線 ±9.5m）
    "tb_rest_r": 150.0,        # 受けの塔（外の空洞）
    "tb_saddle_r": 78.0,       # 受け台（ハローの水道橋の上）
    "tb_parapet": 1.2,         # 橋の縁の腰壁
    "tb_up_deg": 90.0,         # 立った姿
}


def th(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def plan_sites(plan):
    """置き方の案 → [(名前, 中州の方位, 入口の方位, 陣営の側)], [(名前, 橋の方位, 陣営の側)]。陣営の側 = 近い拠点（A = 青 = 南）"""
    ia, ea, ba = P["isl_ang"], P["ent_ang"], P["tb_ang"]
    if plan == "R":      # 180° 回転
        isl = [("SE", ia, ea, "A"), ("NW", ia + 180.0, ea + 180.0, "B")]
        brs = [("SW", ba, "A"), ("NE", ba + 180.0, "B")]
    elif plan == "MW":   # 鏡映: 中州 = 西 / 橋 = 東
        isl = [("SW", 540.0 - ia, 540.0 - ea, "A"), ("NW", ia + 180.0, ea + 180.0, "B")]
        brs = [("SE", 540.0 - ba, "A"), ("NE", ba + 180.0, "B")]
    elif plan == "ME":   # 鏡映: 中州 = 東 / 橋 = 西
        isl = [("SE", ia, ea, "A"), ("NE", 360.0 - ia, 360.0 - ea, "B")]
        brs = [("SW", ba, "A"), ("NW", 360.0 - ba, "B")]
    else:
        raise ValueError(plan)
    return [(n, a % 360.0, e % 360.0, t) for n, a, e, t in isl], [(n, a % 360.0, t) for n, a, t in brs]


# ---------------------------------------------------------------- 形の道具（向きのある箱 = 外向きの面）
def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    L = math.sqrt(sum(v * v for v in a))
    return tuple(v / L for v in a)


def obox(m, c, u, v, w, hu, hv, hw):
    """中心 c・右手系の直交軸 (u, v, w = u × v)・半分の寸法。6 面を外向き（反時計回り）で書く"""
    def pt(su, sv, sw):
        return tuple(c[k] + su * hu * u[k] + sv * hv * v[k] + sw * hw * w[k] for k in range(3))
    m.quad_flat(pt(-1, -1, 1), pt(1, -1, 1), pt(1, 1, 1), pt(-1, 1, 1))        # +w
    m.quad_flat(pt(-1, -1, -1), pt(-1, 1, -1), pt(1, 1, -1), pt(1, -1, -1))    # −w
    m.quad_flat(pt(1, -1, -1), pt(1, 1, -1), pt(1, 1, 1), pt(1, -1, 1))        # +u
    m.quad_flat(pt(-1, -1, -1), pt(-1, -1, 1), pt(-1, 1, 1), pt(-1, 1, -1))    # −u
    m.quad_flat(pt(-1, 1, -1), pt(-1, 1, 1), pt(1, 1, 1), pt(1, 1, -1))        # +v
    m.quad_flat(pt(-1, -1, -1), pt(1, -1, -1), pt(1, -1, 1), pt(-1, -1, 1))    # −v


def seg_box(m, a, b, half):
    """2 点を結ぶ細い箱（鎖・梁）"""
    d = tuple(b[k] - a[k] for k in range(3))
    L = math.sqrt(sum(x * x for x in d))
    u = tuple(x / L for x in d)
    ref = (0.0, 0.0, 1.0) if abs(u[2]) < 0.95 else (1.0, 0.0, 0.0)
    v = _norm(_cross(ref, u))
    w = _cross(u, v)
    obox(m, tuple((a[k] + b[k]) / 2 for k in range(3)), u, v, w, L / 2, half, half)


def bipyramid(m, cx, cy, zc, h, r, sides=6, waist=0.42):
    """宙に浮くレリックの仮の形（上下に尖った多角の塊・胴のいちばん太い所 = 下から waist）"""
    zb, zt, zw = zc - h / 2, zc + h / 2, zc - h / 2 + h * waist
    ring = [(cx + r * math.cos(2 * math.pi * k / sides), cy + r * math.sin(2 * math.pi * k / sides), zw) for k in range(sides)]
    for k in range(sides):
        a, b = ring[k], ring[(k + 1) % sides]
        m.tri_flat(a, b, (cx, cy, zt))
        m.tri_flat(b, a, (cx, cy, zb))


# ---------------------------------------------------------------- 橋の幾何（数の真実源 = ここ。ext0_calc.py が同じ関数を読む）
def bridge_geom(ang, phi_deg=None):
    """根元の方位 ang の橋。phi = 葉の主部の仰角°（None = 倒れた姿）。先の部は主部から (slope − slope2) だけ下へ折れている（葉は 1 つの剛体）。
       戻り = 軸・折れ点・先の点、向き、長さ"""
    s1, s2 = P["tb_slope"], P["tb_slope2"]
    phi = math.radians(s1 if phi_deg is None else phi_deg)
    phi2 = phi - math.radians(s1 - s2)
    rh, rk, rt = P["tb_rh"], P["tb_kink_r"], P["tb_tip_r"]
    rhat = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    that = (-rhat[1], rhat[0])
    L1 = (rh - rk) / math.cos(math.radians(s1))
    L2 = (rk - rt) / math.cos(math.radians(s2))

    def frame(p):
        u = (-rhat[0] * math.cos(p), -rhat[1] * math.cos(p), math.sin(p))       # 葉の向き（軸 → 先）
        n = (rhat[0] * math.sin(p), rhat[1] * math.sin(p), math.cos(p))         # 床板の上面の法線（立つと外環の側を向く）
        return u, n
    u, n = frame(phi)
    u2, n2 = frame(phi2)
    v = _cross(n, u)                                                            # 幅の向き（u × v = n）
    hinge = (rhat[0] * rh, rhat[1] * rh, Z_ROAD)
    kink = tuple(hinge[k] + u[k] * L1 for k in range(3))
    tip = tuple(kink[k] + u2[k] * L2 for k in range(3))
    return {"ang": ang, "rhat": rhat, "that": that, "phi": math.degrees(phi), "phi2": math.degrees(phi2), "span": rh - rt, "L1": L1, "L2": L2, "L": L1 + L2,
            "u": u, "v": v, "n": n, "u2": u2, "n2": n2, "hinge": hinge, "kink": kink, "tip": tip}


def deck_z(r):
    """倒れた姿の床板の上面の高さ（半径 r）"""
    rk = P["tb_kink_r"]
    if r >= rk:
        return Z_ROAD + (P["tb_rh"] - r) * math.tan(math.radians(P["tb_slope"]))
    return Z_ROAD + (P["tb_rh"] - rk) * math.tan(math.radians(P["tb_slope"])) + (rk - r) * math.tan(math.radians(P["tb_slope2"]))


def leaf_profile(phi_deg, step=0.5):
    """葉の主部の仰角が phi のときの、葉の下面の点の並び [(半径, 下面の z)]（倒れる間のすき間の確かめ）"""
    g = bridge_geom(0.0, phi_deg)
    out = []
    for (o, uu, nn, L) in ((g["hinge"], g["u"], g["n"], g["L1"]), (g["kink"], g["u2"], g["n2"], g["L2"])):
        k = 0.0
        while k <= L:
            pt = tuple(o[i] + uu[i] * k - nn[i] * P["tb_thick"] for i in range(3))
            out.append((math.hypot(pt[0], pt[1]), pt[2]))
            k += step
    return out


def island_geom(ang, ent_ang):
    cx, cy = th(P["isl_r_c"], ang)
    sx, sy = th(P["ent_r0"], ent_ang)
    dx, dy = cx - sx, cy - sy
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    ex, ey = cx - ux * (P["isl_R"] - 3.0), cy - uy * (P["isl_R"] - 3.0)       # 入口の橋の内の端（円の中へ 3m 重ねる）
    # 外環の内の縁 r 209 を橋の中心線が横切る点
    b_, c_ = 2 * (sx * ux + sy * uy), sx * sx + sy * sy - 209.0 ** 2
    t = (-b_ - math.sqrt(max(0.0, b_ * b_ - 4 * c_))) / 2 if c_ > 0 else 0.0     # 外から内へ最初に r 209 を横切る所
    rx, ry = sx + ux * max(0.0, t), sy + uy * max(0.0, t)
    return {"c": (cx, cy), "s": (sx, sy), "e": (ex, ey), "u": (ux, uy), "head": math.degrees(math.atan2(uy, ux)) % 360.0,
            "ring_pt": (rx, ry), "gap_len": math.hypot(cx - rx, cy - ry) - P["isl_R"], "root_to_center": math.hypot(cx - rx, cy - ry)}


# ---------------------------------------------------------------- 増築を足す
def add_island(B, name, ang, ent_ang, team):
    g = island_geom(ang, ent_ang)
    cx, cy = g["c"]
    R = P["isl_R"]
    B.deck_disc("isle_%s" % name, cx, cy, R, z=Z_PLAZA, depth=Z_PLAZA - Z_TER, mat="PLAZA")
    (sx, sy), (ex, ey) = g["s"], g["e"]
    B.deck_line("isle_ent_%s" % name, sx, sy, ex, ey, P["ent_w"], z0=Z_ROAD, thick=TH, mat="ROAD", mirror=False)
    B.piers(*g["ring_pt"], cx - g["u"][0] * R, cy - g["u"][1] * R, -TH, Z_TER, 16, 10, 2.5, mirror=False, mat="PIER")
    nx_, ny_ = -g["u"][1], g["u"][0]
    for sg in (-1, 1):
        o = sg * (P["ent_w"] / 2 - 0.6)
        B.glow_line(g["ring_pt"][0] + nx_ * o, g["ring_pt"][1] + ny_ * o, cx - g["u"][0] * R + nx_ * o, cy - g["u"][1] * R + ny_ * o,
                    Z_ROAD, w=0.25, mat="GLOW_W", mirror=False)
    B.glow_arc(cx, cy, R - 0.6, 0, 360, Z_PLAZA, w=0.25, mat="GLOW_W")
    B.glow_arc(cx, cy, P["isl_zone_r"], 0, 360, Z_PLAZA, w=0.5, mat="ZONE")
    # 遮蔽 3 = 入口の軸の上（道から中心への直線の見通しを切る）+ ±120°
    back = math.degrees(math.atan2(-g["u"][1], -g["u"][0]))     # 中心 → 入口の向き
    L_, T_, h_ = P["isl_cov"]
    covs = []
    for k, da in enumerate((0.0, 120.0, -120.0)):
        a = back + da
        x, y = cx + P["isl_cov_d"] * math.cos(math.radians(a)), cy + P["isl_cov_d"] * math.sin(math.radians(a))
        B.box("isle_cov_%s_%d" % (name, k), x, y, L_, T_, h_, a + 90.0, Z_PLAZA, "COVER", mirror=False, solid=True)
        covs.append((x, y, (a + 90.0) % 360.0))
    # レリックの台座（当たり）+ 宙に浮くレリック + 光の輪
    B.pillar("isle_ped_%s" % name, cx, cy, P["ped_r"], P["ped_h"], z=Z_PLAZA, sides=8, tip=0.0, mat="CRADLE", mirror=False, solid=True)
    bipyramid(B.M["RELIC"], cx, cy, P["relic_zc"], P["relic_h"], P["relic_r"])
    C.torus_seg(B, "MARK", P["relic_zc"], P["halo_R"], P["halo_tube"], 0.0, 360.0, seg=60)
    # torus_seg は原点のまわりに書く → その分の頂点を中州へずらす
    m = B.M["MARK"]
    n_new = 60 * 8 * 6
    for i in range(len(m.P) - n_new, len(m.P)):
        p = m.P[i]
        m.P[i] = (p[0] + cx, p[1] + cy, p[2])
    B.site("isle_%s" % name, "sub", cx, cy, team="N", label="中州 %s（%s の側）" % (name, {"A": "青", "B": "赤"}[team]))
    B.labels.append(("中州 %s" % name, (cx, cy, 13.0)))
    return dict(g, name=name, ang=ang, ent_ang=ent_ang, team=team, covers=covs)


def add_bridge(B, name, ang, team, state):
    up = state == "up"
    g = bridge_geom(ang, P["tb_up_deg"] if up else None)
    rhat, that, u, v, n, hinge, L = g["rhat"], g["that"], g["u"], g["v"], g["n"], g["hinge"], g["L"]
    rh = P["tb_rh"]
    # 積み替えの台（走れる面・平ら）= 外環の内の縁 → 軸
    B.deck_line("tb_apron_%s" % name, rhat[0] * 209.6, rhat[1] * 209.6, rhat[0] * rh, rhat[1] * rh, P["tb_apron_w"],
                z0=Z_ROAD, thick=TH, mat="PLAZA", mirror=False)
    B.box("tb_apron_pier_%s" % name, rhat[0] * (rh + 6.0), rhat[1] * (rh + 6.0), 10.0, 18.0, -TH - Z_TER, ang, Z_TER, "PIER", mirror=False, solid=False)
    # 軸の塔 2（当たりあり）
    tw, tt, th_, toff = P["tb_tower"]
    piv = []
    for sg in (-1, 1):
        x, y = hinge[0] + that[0] * sg * toff + rhat[0] * (tw / 2), hinge[1] + that[1] * sg * toff + rhat[1] * (tw / 2)
        B.box("tb_tower_%s_%d" % (name, sg), x, y, tw, tt, th_, ang, Z_ROAD, "TRIM", mirror=False, solid=True)
        B.box("tb_tower_foot_%s_%d" % (name, sg), x, y, tw + 1.0, tt + 1.0, Z_ROAD - TH - Z_TER, ang, Z_TER, "PIER", mirror=False, solid=False)
        piv.append((x, y, Z_ROAD + th_))
    # 天秤の腕（吊り梁）+ 釣り合い重り + 鎖（仮の形・当たり無し）
    psi = math.radians(72.0 if up else -12.0)
    e = (-rhat[0] * math.cos(psi), -rhat[1] * math.cos(psi), math.sin(psi))
    mt = B.M["TRIM"]
    lat = (that[0], that[1], 0.0)
    for sg, pv in zip((-1, 1), piv):
        a_in = tuple(pv[k] + e[k] * 20.0 for k in range(3))
        a_out = tuple(pv[k] - e[k] * 10.0 for k in range(3))
        seg_box(mt, a_out, a_in, 0.8)
        cw = (a_out[0], a_out[1], a_out[2] - 4.0)
        obox(B.M["PIER"], cw, (rhat[0], rhat[1], 0.0), (that[0], that[1], 0.0), (0.0, 0.0, 1.0), 2.2, 2.2, 3.0)
        seg_box(B.M["GUNMETAL"], a_out, (cw[0], cw[1], cw[2] + 3.0), 0.18)
        att = tuple(hinge[k] + u[k] * 24.0 + lat[k] * sg * (P["tb_w"] / 2 - 0.3) + n[k] * 0.3 for k in range(3))
        seg_box(B.M["GUNMETAL"], a_in, att, 0.18)
    # 葉 = 主部（軸 → 折れ点）+ 先の部（折れ点 → 採取台）。床板の上面が軸の線を通る
    hw, ht = P["tb_w"] / 2, P["tb_thick"] / 2
    head_t, head_r = P["tb_head"]
    u2, n2, kink, L1, L2 = g["u2"], g["n2"], g["kink"], g["L1"], g["L2"]
    ph = P["tb_parapet"] / 2
    Lh = head_r / math.cos(math.radians(P["tb_slope2"]))
    Lj = L2 - Lh                                                       # 先の部のうち採取台の手前まで
    for (o, uu, nn, LL) in ((hinge, u, n, L1), (kink, u2, n2, Lj)):
        c0 = tuple(o[k] + uu[k] * LL / 2 - nn[k] * ht for k in range(3))
        obox(B.M["BRIDGE"], c0, uu, v, nn, LL / 2, hw, ht)
        for sg in (-1, 1):
            cc = tuple(o[k] + uu[k] * LL / 2 + v[k] * sg * (hw - 0.25) + nn[k] * ph for k in range(3))
            obox(B.M["WALL"], cc, uu, v, nn, LL / 2, 0.25, ph)                              # 腰壁（葉の両縁）
            cc = tuple(o[k] + uu[k] * LL / 2 + v[k] * sg * 1.5 + nn[k] * 0.06 for k in range(3))
            obox(B.M["GUNMETAL"], cc, uu, v, nn, LL / 2, 0.12, 0.06)                        # 軌条 2 本
    c1 = tuple(kink[k] + u2[k] * (Lj + Lh / 2) - n2[k] * ht for k in range(3))
    # 採取台（落とし口 2 つを残して 3 枚の板 + 前後の帯）
    ht_w, hr, ho = P["tb_hatch"]
    for (a0, a1) in ((-head_t / 2, -(ho + ht_w / 2)), (-(ho - ht_w / 2), ho - ht_w / 2), (ho + ht_w / 2, head_t / 2)):
        cc = tuple(c1[k] + v[k] * (a0 + a1) / 2 for k in range(3))
        obox(B.M["BRIDGE"], cc, u2, v, n2, Lh / 2, (a1 - a0) / 2, ht)
    fr = (Lh - hr / math.cos(math.radians(P["tb_slope2"]))) / 2
    for sg in (-1, 1):
        for so in (-1, 1):
            cc = tuple(c1[k] + u2[k] * sg * (Lh / 2 - fr / 2) + v[k] * so * ho for k in range(3))
            obox(B.M["BRIDGE"], cc, u2, v, n2, fr / 2, ht_w / 2, ht)
    cc = tuple(kink[k] + u2[k] * (L2 - 0.3) + n2[k] * 0.8 for k in range(3))
    obox(B.M["WALL"], cc, u2, v, n2, 0.3, head_t / 2, 0.8)                                 # 車止め（先の端・高さ 1.6m）
    for sg in (-1, 1):
        cc = tuple(kink[k] + u2[k] * (Lj + 0.25) + v[k] * sg * (hw + (head_t / 2 - hw) / 2) + n2[k] * ph for k in range(3))
        obox(B.M["WALL"], cc, u2, v, n2, 0.25, (head_t / 2 - hw) / 2, ph)                  # 採取台の後ろの縁（葉の外側）
        cc = tuple(kink[k] + u2[k] * (Lj + Lh / 2) + v[k] * sg * (head_t / 2 - 0.25) + n2[k] * ph for k in range(3))
        obox(B.M["WALL"], cc, u2, v, n2, Lh / 2, 0.25, ph)                                 # 採取台の横の縁
    out = dict(g, name=name, team=team, state=state, towers=[(p[0], p[1]) for p in piv])
    # 受けの塔（外の空洞）+ 受け台（水道橋の上）= 立った姿のときも在る（空の受け = 予告）
    rr = P["tb_rest_r"]
    z_top = deck_z(rr) - P["tb_thick"]
    B.box("tb_rest_%s" % name, rhat[0] * rr, rhat[1] * rr, 4.0, 4.0, z_top - Z_TER, ang, Z_TER, "PIER", mirror=False, solid=True)
    rs = P["tb_saddle_r"]
    zs = deck_z(rs) - P["tb_thick"]
    B.box("tb_saddle_%s" % name, rhat[0] * rs, rhat[1] * rs, 4.0, P["tb_w"], zs - 12.0, ang, 12.0, "TRIM", mirror=False, solid=False)
    out.update(rest_top=z_top, saddle_h=zs - 12.0)
    if up:
        # 閂（見える柵）= 軸の線の上・葉が載り切るまで閉じる
        B.box("tb_gate_%s" % name, hinge[0] + rhat[0] * 0.6, hinge[1] + rhat[1] * 0.6, 0.8, P["tb_w"] + 4.0, 1.2, ang, Z_ROAD, "WALL", mirror=False, solid=True)
    else:
        # 落とし口の下の鎖の筒 4 本 + 着地の印（闘技場の床）
        zh = deck_z(P["tb_tip_r"] + head_r / 2)
        pads = []
        for so in (-1, 1):
            hx = rhat[0] * (P["tb_tip_r"] + head_r / 2) + that[0] * so * ho
            hy = rhat[1] * (P["tb_tip_r"] + head_r / 2) + that[1] * so * ho
            for da, db in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                px, py = hx + rhat[0] * da * hr / 2 + that[0] * db * ht_w / 2, hy + rhat[1] * da * hr / 2 + that[1] * db * ht_w / 2
                seg_box(B.M["GUNMETAL"], (px, py, zh - P["tb_thick"]), (px, py, Z_ARENA + 3.0), 0.15)
            for zz in (Z_ARENA + 3.0, Z_ARENA + 11.0, Z_ARENA + 19.0):
                for (d0, d1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                    p0 = (hx + rhat[0] * d0[0] * hr / 2 + that[0] * d0[1] * ht_w / 2, hy + rhat[1] * d0[0] * hr / 2 + that[1] * d0[1] * ht_w / 2, zz)
                    p1 = (hx + rhat[0] * d1[0] * hr / 2 + that[0] * d1[1] * ht_w / 2, hy + rhat[1] * d1[0] * hr / 2 + that[1] * d1[1] * ht_w / 2, zz)
                    seg_box(B.M["GUNMETAL"], p0, p1, 0.12)
            B.glow_arc(hx, hy, 3.0, 0, 360, Z_ARENA, w=0.4, mat="GLOW_W")
            pads.append((hx, hy))
        out.update(pads=pads, hatch_z=zh)
    B.site("tb_%s" % name, "gate", rhat[0] * (rh + 6.0), rhat[1] * (rh + 6.0), team="N", label="可動橋 %s（%s の側）" % (name, {"A": "青", "B": "赤"}[team]))
    B.labels.append(("可動橋 %s" % name, (rhat[0] * 120.0, rhat[1] * 120.0, (deck_z(120.0) if not up else 60.0) + 6.0)))
    return out


def add_mist_standin(B):
    """盤面の下の霧の層の仮の形（設計の B.mist の半径と高さ【事実】= 232m・z −14.05）。描く道具は霧の材を描かないので、雲の類の円盤で代える"""
    mi = getattr(B, "mist", None)
    if not mi:
        return
    m = B.M["CLOUD"]
    for k in range(96):
        a0, a1 = 2 * math.pi * k / 96, 2 * math.pi * (k + 1) / 96
        m.tri_flat((0.0, 0.0, mi["z"] + 0.02), (mi["r"] * math.cos(a0), mi["r"] * math.sin(a0), mi["z"] + 0.02),
                   (mi["r"] * math.cos(a1), mi["r"] * math.sin(a1), mi["z"] + 0.02))


def extend(B, plan, bridge, cams=True, mist=True):
    """読み込んだ盤面 B の上に増築を足す（B は design_c2nc.make() の戻り・または ext0_calc.light_clone の写し）"""
    B.name = "design_ext0_%s_%s" % (plan, bridge)
    B.title = "EXT0 増築の仮の形（置き方 %s・橋 %s）" % (plan, {"down": "倒れた姿", "up": "立った姿"}[bridge])
    isl, brs = plan_sites(plan)
    B.ext0 = {"plan": plan, "bridge": bridge, "islands": [], "bridges": []}
    n_solid0 = len(B.solids)
    for name, ang, ea, team in isl:
        B.ext0["islands"].append(add_island(B, name, ang, ea, team))
    for name, ang, team in brs:
        B.ext0["bridges"].append(add_bridge(B, name, ang, team, bridge))
    B.ext0["new_solids"] = [s_["name"] for s_ in B.solids[n_solid0:]]
    if mist:
        add_mist_standin(B)
    B.raster()
    if cams:
        add_cams(B)
    return B


def make(plan=None, bridge=None, routes=False, quiet=True, cams=True, mist=True):
    plan = (plan or os.environ.get("EXT0_PLAN", "R")).upper()
    bridge = (bridge or os.environ.get("EXT0_BRIDGE", "down")).lower()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        B = C.make(routes=routes, quiet=True)
    B.base_lines = buf.getvalue()
    extend(B, plan, bridge, cams=cams, mist=mist)
    if not quiet:
        print(B.title)
    return B


def add_cams(B):
    """框: 走行の框（カメラ 1.45m）。名前は x で始める（kit の框と混ぜない）"""
    e = B.ext0
    for k, i in enumerate(e["islands"]):
        # (b) 外環の入口（橋の根元の 6m 外環側）から中州を見る
        px, py = i["ring_pt"][0] - i["u"][0] * 3.0, i["ring_pt"][1] - i["u"][1] * 3.0
        B.drive_cam("x_ent_%s" % i["name"], px, py, i["head"], label="外環の入口 → 中州 %s" % i["name"], pair=False)
    for b in e["bridges"]:
        rhat = b["rhat"]
        yaw_in = (b["ang"] + 180.0) % 360.0
        # (c1) 積み替えの台の外環寄り（r 207）から橋の根元を見る
        B.drive_cam("x_root_%s" % b["name"], rhat[0] * 207.0, rhat[1] * 207.0, yaw_in, label="橋の根元（積み替えの台）→ コア %s" % b["name"], pair=False)
        # 外環を走りながら（橋の 40m 手前・接線の向き）
        a2 = b["ang"] + math.degrees(40.0 / 215.0)
        x2, y2 = th(215.0, a2)
        B.drive_cam("x_ring_%s" % b["name"], x2, y2, (a2 - 90.0) % 360.0, label="外環を走る（橋の 40m 手前）%s" % b["name"], pair=False)
        if b["state"] == "down":
            # (c2) 橋の上（軸から 60%）からコアを見る
            rr = P["tb_rh"] - 0.60 * b["span"]
            B.drive_cam("x_deck_%s" % b["name"], rhat[0] * rr, rhat[1] * rr, yaw_in, z_floor=deck_z(rr), label="倒れた橋の上（60%%）→ コア %s" % b["name"], pair=False)
            rr = P["tb_tip_r"] + 14.0
            B.drive_cam("x_head_%s" % b["name"], rhat[0] * rr, rhat[1] * rr, yaw_in, z_floor=deck_z(rr), label="採取台の手前 → コア %s" % b["name"], pair=False)
        # (d) 闘技場（橋の反対側・r 46）から橋の先を見上げる
        B.drive_cam("x_arena_%s" % b["name"], -rhat[0] * 46.0, -rhat[1] * 46.0, b["ang"], z_floor=Z_ARENA, label="闘技場（反対側 r 46）→ 橋の先 %s" % b["name"], pair=False)
    # 青の出撃点から青の側の橋の根元の向き / 赤も
    for b in e["bridges"]:
        sy = -184.0 if b["team"] == "A" else 184.0
        hx, hy = b["hinge"][0], b["hinge"][1]
        B.drive_cam("x_base_%s" % b["name"], 0.0, sy, math.degrees(math.atan2(hy - sy, hx)) % 360.0, label="出撃点 → 自陣の側の橋 %s" % b["name"], pair=False)


def build():
    return make()


if __name__ == "__main__":
    B = make(quiet=False)
    for i in B.ext0["islands"]:
        print("中州 %s 中心 (%.1f, %.1f) 入口の向き %.1f° 橋の長さ（外環の内の縁 → 中州の縁）%.1f m" % (i["name"], i["c"][0], i["c"][1], i["head"], i["gap_len"]))
    for b in B.ext0["bridges"]:
        print("橋 %s 軸 (%.1f, %.1f, %.2f) 先 (%.1f, %.1f, %.2f) 長さ %.1f m" % (b["name"], *b["hinge"], *b["tip"], b["L"]))
