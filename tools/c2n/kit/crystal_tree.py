# -*- coding: utf-8 -*-
"""C-4H 段 7: サブ拠点の芯 = 台座の上に放射状に生える結晶の樹（docs/78 §5c.5・Ric 2026-11-18）。
   参照 = concept/ref/CORE_CONQUEST/sub_crystal_ref.JPG（赤丸）/ sub_crystal_ref.mp4。比は参照の画素の線で測った物（tools/look/c4h/subtree7/ref_numbers.txt）。
   形の作り = 結晶 v2（crystal_gen2）の凸の多面体・面の表・濃淡・型をそのまま使う（新しい形の決まりは足さない = 材は前のまま解ける）。

   部品（H = 台座の上面 → 中心の棘の先・比は H を 1 とする）:
     柱（mast）      = 台座から襟の中まで立つ細い結晶（太さ 0.073 H = 参照の柱 0.062〜0.073 H の上）
     中心の棘（center）= 襟の中から H まで（根元の太さ 0.10 H）
     襟（collar）     = 柱の環（参照の盃の形: 縁の上 0.53 H・外の半径 0.070 H）= 状態の色の類 ISL_<中州>_MARK_T<段>（結晶ではない・発光の材）
     心臓（heart）    = 扇の出る所（0.20〜0.26 H）の短い刃の冠 + 柱を包む縦の棘（参照の濃い刃と HC）
     扇（fan）        = 心臓から上へ開く棘: 外 / 中 / 内 / 中くらい の 4 群（参照の投影の角 ±49°・先端の高さ 0.60〜0.73 H・長さ 0.36〜0.88 H）
     根元（root）     = 台座の上の群れ。🔴 帯の決まりに合わせて置く（下）
   🔴 帯の決まり（当たりを足さない）: 樹は当たり無し（見えだけ）。床 + CLEAR_M より下にある結晶の部分（頂点と、辺が床 + CLEAR_M の面を切る点）は
     全部 台座の八角（当たり・r 3.0）の内 = 機体・カメラの来る所に結晶を出さない。外れたら書き出しを止める（build の SystemExit）。
     CLEAR_M = 一番大きい OPERATOR の追いカメラの最高（下へ照準 −45°・ブースト全開でアーム + 0.4 m: 0.15 + 0.63 + 0.45 + 5.20 × sin 45° = 4.91 m）
               + 余裕 0.39 m（アームの球 0.14 + 近い面 0.10 + 追いの遅れ）= 5.3 m。照準を上へ向けるとアームは +2° で止まりカメラは下がる（1.06 m）。
   🔴 鏡映: 北西の樹 = 南西の樹の y の鏡映（同じ種・同じ形）= 青と赤の公平（光・影も鏡映）。
   🔴 面の表: 樹の結晶の行は表の末尾へ足す（前の行の番号を変えない = 前の結晶の glb はバイト一致）。色の番号 CID = 5。
   段（xgear.CCSubTree = 段・0 = 樹を出さない）: 同じ形の倍率（本数・角・比は同じ）。根元の群れだけは台座（大きさが変わらない）と帯の決まりで段ごとに合わせ直す。"""
import math

import numpy as np

import cc_scenery_gen as G
import crystal_gen2 as C2

TIERS = {1: 13.0, 2: 19.0, 3: 28.0, 4: 36.0, 5: 44.0, 6: 54.0}     # 段 → H（m）= 台座の上面 → 中心の棘の先（T1 = 参照の台座と樹の比・T2 = × 1.5・T3 = × 2.15 =「華やか」の候補）。🔴 T4〜T6 = Ric 2026-11-23（docs/78 §5o-3「樹を大きく・遠目から色が分かる」）の候補 = 同じ形の倍率（T3 × 1.29・1.57・1.93）
TIER_DEFAULT = 2                         # 推し（tools/look/c4h/subtree_report7.md）= C++ の xgear.CCSubTree の既定に写す
CLEAR_M = 5.3                            # 床からこの高さより下の結晶の部分は台座の八角の内（式 = 上の頭書き・C++ XGearCCPawn.cpp の ApplyCameraCfg / TickAim）
CID = 5                                  # 面の表の色の番号（18 の make_gem_mat(cid 5) = コアの状態の色の作り・芯の光なし）
SEED = 7307
PHASE_DEG = 52.0                         # 樹の向き（南西の中州の樹の局所の方位の始まり）= tree_phase.py: 框 ④（参照と同じ向き = 入口の軸から 25° ずらした ψ 113.6°）から見た投影の並びが参照に最も近い（差 1.6°）
EDGE_TOL = 0.01                          # 帯の検査の許し m

# ---- 参照の比（H = 1）。ref_001 の画素の線（台座の上面 y 315・中心の棘の先の推定 371 px = 枠の外・幅の細りから）→ subtree7/ref_numbers.txt
HEART_H = (0.20, 0.26)          # 扇の棘が出る高さ（参照: 軸の線に交わる高さ 0.17〜0.28・中央 0.23）
MEDIUM_H = (0.26, 0.34)         # 中くらいの棘が出る高さ（参照 L4 0.28・R4 0.22・R5 0.35 = 軸のすぐ脇）
COLLAR_TOP = 0.53               # 襟の縁の上（参照 196 px = 0.53）
COLLAR_BOT = 0.43               # 襟の盃の下（参照 155〜165 px = 0.42〜0.45）
COLLAR_ROUT = 0.070             # 襟の外の半径（参照 52 px の径 = 0.070）
COLLAR_TUBE = 0.012             # 縁の管の半径
MAST_R = 0.0365                 # 柱の半径（参照の柱の幅 = 23 px〔y 246〜264 の行の明るい並び〕〜 27 px〔目の読み〕= 0.062〜0.073 H → 上の値 = 根元の束に埋もれない）
MAST_TOP = 0.62                 # 柱の先（襟と中心の棘の中に隠す）
CENTER_R = 0.050                # 中心の棘の根元の半径（参照 36 px = 0.097）
CENTER_BASE = 0.47              # 中心の棘の根元（襟の盃の中）
# 扇: (群, 本数, 傾き°, 長さ ÷ H, 長さ ÷ 太さ, 型, 濃淡)。傾き = 真の角（投影の角はこれより小さい = 向こう / 手前へ倒れた棘は鉛直に寄って見える）
#   本数と外の傾き = tree_fan_search.py（参照の「見える長い棘の別の向き 7・包絡 48.4°」に最も近い 1 つ = 外 5・中 3・内 3・外 47〜52°）
FAN = (("outer", 5, (47.0, 52.0), (0.62, 0.78), (20.0, 26.0), ("taper", "taper", "needle", "point"), 0.50),
       ("middle", 3, (33.0, 40.0), (0.80, 0.88), (18.0, 24.0), ("taper", "taper", "point", "needle"), 0.55),
       ("inner", 3, (15.0, 22.0), (0.66, 0.74), (16.0, 22.0), ("taper", "point", "point"), 0.60),
       ("medium", 5, (6.0, 28.0), (0.36, 0.50), (11.0, 15.0), ("point", "chisel", "taper"), 0.55))
HEART = {"n": 6, "tilt": (60.0, 74.0), "len": (0.17, 0.24), "asp": (4.5, 6.5), "kinds": ("tabular", "chisel", "tabular"), "rich": 0.95}
SHEATH = {"n": 3, "tilt": (3.0, 7.0), "len": (0.25, 0.28), "h": 0.21, "r": 0.045, "asp": (10.0, 12.0), "rich": 0.75}
# 根元: 台座の上に立つ。目標 = 参照の根元 8 本（投影の角 28〜44° の立った棘 = 先の高さ 0.16〜0.21 H・横 0.13〜0.29 H / 61〜77° の低い棘 = 0.05〜0.15 H・横 0.30〜0.33 H）。
#   根元の位置は台座の上（台座は段に依らず r 3.0 = m で書く）。🔴 帯の決まりで直す: 立った束 = 先に傾きを起こす（帯の上で開く）/ 裾 = 先に縮める（台座の上に伏せる）
#   = 参照の「床の上へ低く張り出す棘」は Ric の決まり（根元は台座の上・床を圧迫しない）が勝つ → 台座の上の短い裾になる（報告 §1・§3）
ROOT = {"tall": {"n": 5, "r0": (0.4, 1.6), "tilt": (26.0, 44.0), "len_h": (0.26, 0.34), "asp": (9.0, 13.0)},
        "skirt": {"n": 6, "r0": (1.0, 2.2), "tilt": (55.0, 75.0), "len_h": (0.20, 0.33), "asp": (7.0, 10.0)},
        "rich": 0.40, "kinds": ("point", "taper", "chisel", "broken", "point")}
RICH = {"mast": 0.70, "center": 0.80}


def _ax(tilt_deg, az_deg):
    t, a = math.radians(tilt_deg), math.radians(az_deg)
    return np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)])


def _crystal(O, ax, L, asp, kind, seed, bury_k, rich, part):
    """結晶 1 本（局所の座標 = 台座の上面の中心が原点）。form_local の面 → O からの面。L = 根元 → 先の長さ m"""
    s = L / asp
    rng = G.Rng(seed)
    Pl, K = C2.form_local(rng, asp, kind, bury_k)
    P = C2._world(Pl, ax, s)
    return {"O": np.asarray(O, np.float64), "ax": ax, "s": s, "L": L, "kind": kind, "P": P, "typ": K, "seed": seed % 251,
            "tier": "T", "tilt": math.degrees(math.acos(max(-1.0, min(1.0, ax[2])))), "bury": bury_k * s, "rich": rich, "part": part}


def _verts(c):
    """結晶の頂点（局所）と面（多角形）"""
    faces = C2.polyhedron(c["P"])
    V = np.concatenate([pts for _fi, pts in faces]) + c["O"][None, :]
    return V, faces


def _inside_poly(pts, poly, tol=EDGE_TOL):
    """点（x, y）が凸の多角形（反時計回り）の内か（tol だけ外を許す）"""
    P = np.asarray(poly)
    n = len(P)
    ok = np.ones(len(pts), bool)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        e = b - a
        nn = np.array([e[1], -e[0]]) / max(1e-12, float(np.hypot(*e)))      # 外向き（反時計回りの多角形）
        ok &= ((pts[:, :2] - a[None, :]) @ nn) <= tol
    return ok


def low_part(c, z_cut, faces=None):
    """結晶のうち z < z_cut の部分の頂点（凸 = 頂点 + 辺が z_cut の面を切る点）。戻り = (k, 3)"""
    faces = faces if faces is not None else C2.polyhedron(c["P"])
    out = []
    for _fi, pts in faces:
        Q = pts + c["O"][None, :]
        n = len(Q)
        for k in range(n):
            a, b = Q[k], Q[(k + 1) % n]
            if a[2] < z_cut:
                out.append(a)
            if (a[2] - z_cut) * (b[2] - z_cut) < 0:
                t = (z_cut - a[2]) / (b[2] - a[2])
                out.append(a + (b - a) * t)
    return np.array(out) if out else np.zeros((0, 3))


def _band_ok(c, oct_local, clear_local, bottom_local):
    """帯の決まり（局所）: z < clear_local の部分は八角の内・どこも台座の底より上"""
    V, faces = _verts(c)
    if V[:, 2].min() < bottom_local + 0.05:
        return False
    lp = low_part(c, clear_local, faces)
    return True if len(lp) == 0 else bool(_inside_poly(lp, oct_local).all())


def oct_local_poly(r=3.0, sides=8):
    """台座の八角（設計の B.pillar と同じ = 頂点が方位 0°・45°…）の局所の多角形"""
    return np.array([(r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides)) for k in range(sides)])


def _fit(make, tilt, L, mode, oct_local, clear_local, bottom_local, tilt_min=6.0, L_min=0.5):
    """帯の決まりに収まるまで形を直す（決まった順・乱数を引かない）。make(tilt, L) → 結晶。
       mode = "steep"（先に傾きを 2° ずつ起こす → 長さを 0.92 倍ずつ）/ "short"（先に長さを縮める → 傾きを起こす）。戻り = (結晶 or None, 傾き, 長さ, 回数)"""
    t, l = tilt, L
    for k in range(120):
        c = make(t, l)
        if _band_ok(c, oct_local, clear_local, bottom_local):
            return c, t, l, k
        if mode == "steep":
            if t > tilt_min:
                t = max(tilt_min, t - 2.0)
            elif l > L_min:
                l *= 0.92
            else:
                return None, t, l, k
        else:
            if l > L_min:
                l = max(L_min, l * 0.92)
            elif t > tilt_min:
                t = max(tilt_min, t - 2.0)
            else:
                return None, t, l, k
    return None, t, l, 120


def tree_local(H, oct_local, clear_local, bottom_local, seed=SEED, phase=PHASE_DEG):
    """樹 1 本（局所: 台座の上面の中心 = 原点・z 上）。戻り = (結晶の一覧, 襟の寸法, 合わせの記録)。
       乱数は形の目標（傾き・長さ・方位・型）を引くだけ = 段（H）が違っても同じ順に同じ数を引く（帯で直した量だけが段で違う）"""
    rng = G.Rng(seed)
    out = []
    rec = {"fit": [], "dropped": []}
    sd = seed * 7919
    fitargs = (oct_local, clear_local, bottom_local)

    def put(part, O_of, az, tilt0, L0, asp, kind, seed_i, bury_of, rich, mode, L_min):
        mk = lambda t, l: _crystal(O_of(t, l), _ax(t, az), l, asp, kind, seed_i, bury_of(t), rich, part)      # noqa: E731
        c, t, l, k = _fit(mk, tilt0, L0, mode, *fitargs, L_min=L_min)
        if c is None:
            rec["dropped"].append({"part": part, "az": round(az, 1)})
            return
        out.append(c)
        if k:
            rec["fit"].append({"part": part, "az": round(az, 1), "tilt0": round(tilt0, 1), "tilt": round(t, 1), "L0": round(L0, 2), "L": round(l, 2), "steps": k})

    # ---- 柱（台座の中から襟の中まで）・中心の棘（襟の盃の中 → H）= 軸の上（帯に掛からない = 台座の上面の内）
    bury_m = 0.45
    Lm = MAST_TOP * H + bury_m
    out.append(_crystal((0.0, 0.0, -bury_m), np.array([0.0, 0.0, 1.0]), Lm, Lm / (MAST_R * H), "point", sd + 1, 0.02, RICH["mast"], "mast"))
    z0 = CENTER_BASE * H
    Lc = H - z0
    out.append(_crystal((0.0, 0.0, z0), np.array([0.0, 0.0, 1.0]), Lc, Lc / (CENTER_R * H), "taper", sd + 2, 0.10, RICH["center"], "center"))
    # ---- 扇: 方位 = 黄金角で群をまたいで散らす（同じ群が並ばない）
    gold = 137.50776
    k_all = 0
    for (grp, n, tl, ln, asp, kinds, rich) in FAN:
        for i in range(n):
            az = phase + gold * k_all + rng.r(-8.0, 8.0)
            k_all += 1
            tilt = rng.r(*tl)
            L = rng.r(*ln) * H
            # 中くらいの棘 = 参照の L4・R4・R5（軸に交わる高さ 0.22〜0.35 H・軸のすぐ脇から立つ）/ 長い棘 = 心臓（0.20〜0.26 H）の脇から（乱数を引く回数は同じ）
            he = rng.r(*(MEDIUM_H if grp == "medium" else HEART_H)) * H
            ro = rng.r(*((0.005, 0.015) if grp == "medium" else (0.020, 0.040))) * H
            kind = kinds[min(len(kinds) - 1, int(rng.r(0.0, float(len(kinds)))))]
            a_ = rng.r(*asp)
            O = np.array([ro * math.cos(math.radians(az)), ro * math.sin(math.radians(az)), he])
            put("fan_" + grp, lambda t, l, O=O: O, az, tilt, L, a_, kind, sd + 100 + k_all, lambda t: 0.6, rich, "steep", 0.30 * H)
    # ---- 心臓の冠（短い刃）+ 柱を包む縦の棘
    for i in range(HEART["n"]):
        az = phase + 30.0 + 360.0 * i / HEART["n"] + rng.r(-14.0, 14.0)
        tilt = rng.r(*HEART["tilt"])
        L = rng.r(*HEART["len"]) * H
        he = rng.r(0.19, 0.25) * H
        a_ = rng.r(*HEART["asp"])
        kind = HEART["kinds"][i % len(HEART["kinds"])]
        O = np.array([0.02 * H * math.cos(math.radians(az)), 0.02 * H * math.sin(math.radians(az)), he])
        put("heart", lambda t, l, O=O: O, az, tilt, L, a_, kind, sd + 300 + i, lambda t: 0.5, HEART["rich"], "short", 0.6)
    for i in range(SHEATH["n"]):
        az = phase + 60.0 + 360.0 * i / SHEATH["n"] + rng.r(-10.0, 10.0)
        O = np.array([SHEATH["r"] * H * math.cos(math.radians(az)), SHEATH["r"] * H * math.sin(math.radians(az)), SHEATH["h"] * H])
        L = rng.r(*SHEATH["len"]) * H
        tilt = rng.r(*SHEATH["tilt"])
        a_ = rng.r(*SHEATH["asp"])
        put("sheath", lambda t, l, O=O: O, az, tilt, L, a_, "point", sd + 400 + i, lambda t: 0.3, SHEATH["rich"], "short", 0.6)
    # ---- 根元の群れ（台座の上・台座の大きさは段に依らない = m）: 立った束 = 先に傾きを起こす（長さを保って帯の上で開く）/ 裾 = 先に縮める（台座の上に伏せる）
    for grp in ("tall", "skirt"):
        g = ROOT[grp]
        for i in range(g["n"]):
            az = phase + 15.0 + 360.0 * (i + rng.r(-0.3, 0.3)) / g["n"] + (180.0 / g["n"] if grp == "skirt" else 0.0)
            r0 = rng.r(*g["r0"])
            tilt0 = rng.r(*g["tilt"])
            L0 = rng.r(*g["len_h"]) * H
            a_ = rng.r(*g["asp"])
            kind = ROOT["kinds"][min(len(ROOT["kinds"]) - 1, int(rng.r(0.0, float(len(ROOT["kinds"])))))]
            O = np.array([r0 * math.cos(math.radians(az)), r0 * math.sin(math.radians(az)), 0.0])
            put("root_" + grp, lambda t, l, O=O: O, az, tilt0, L0, a_, kind, sd + 500 + (0 if grp == "tall" else 50) + i,
                lambda t: min(2.4, 0.35 + math.tan(math.radians(t))), ROOT["rich"], "steep" if grp == "tall" else "short", 0.6)
    collar = {"z_bot": COLLAR_BOT * H, "z_top": COLLAR_TOP * H, "r_out": COLLAR_ROUT * H, "tube": COLLAR_TUBE * H, "r_cup_bot": 1.35 * MAST_R * H,
              "r_cup_top": (COLLAR_ROUT - 2.0 * COLLAR_TUBE + 0.004) * H}
    return out, collar, rec


def place(c, T, sy):
    """局所の結晶 → 盤面（T = 台座の上面の中心・sy = −1 で y の鏡映）"""
    m = (1.0, sy)
    P = np.concatenate([c["P"][:, :3] * np.array([1.0, sy, 1.0])[None, :], c["P"][:, 3:4]], 1)
    O = np.array([c["O"][0], sy * c["O"][1], c["O"][2]]) + T
    ax = np.array([c["ax"][0], sy * c["ax"][1], c["ax"][2]])
    d = dict(c)
    d.update({"O": O, "ax": ax, "P": P, "mirror": m})
    d.pop("faces", None)
    return d


def collar_mesh(m, col, T, segs=24, tseg=32, tside=8):
    """襟（状態の色の類）= 盃（閉じた円錐台）+ 縁の輪（トーラス）。T = 台座の上面の中心（盤面）。鏡映しても同じ形（回転体）"""
    cx, cy, cz = T
    z0, z1 = cz + col["z_bot"], cz + col["z_top"] - col["tube"]
    r0, r1 = col["r_cup_bot"], col["r_cup_top"]
    ring0 = [(cx + r0 * math.cos(2 * math.pi * k / segs), cy + r0 * math.sin(2 * math.pi * k / segs), z0) for k in range(segs)]
    ring1 = [(cx + r1 * math.cos(2 * math.pi * k / segs), cy + r1 * math.sin(2 * math.pi * k / segs), z1) for k in range(segs)]
    for k in range(segs):
        k2 = (k + 1) % segs
        m.quad_flat(ring0[k], ring0[k2], ring1[k2], ring1[k])
        m.tri_flat(ring1[k], ring1[k2], (cx, cy, z1))
        m.tri_flat(ring0[k2], ring0[k], (cx, cy, z0))
    R, rt = col["r_out"] - col["tube"], col["tube"]
    zc = z1
    Pt = [[(cx + (R + rt * math.cos(2 * math.pi * j / tside)) * math.cos(2 * math.pi * i / tseg),
            cy + (R + rt * math.cos(2 * math.pi * j / tside)) * math.sin(2 * math.pi * i / tseg),
            zc + rt * math.sin(2 * math.pi * j / tside)) for j in range(tside)] for i in range(tseg)]
    for i in range(tseg):
        i2 = (i + 1) % tseg
        for j in range(tside):
            j2 = (j + 1) % tside
            m.quad_flat(Pt[i][j], Pt[i2][j], Pt[i2][j2], Pt[i][j2])


def pedestals(B):
    """設計の台座の当たり（isle_ped_<中州>）と中州の行 → [{isle, T（上面の中心）, poly（盤面の八角）, z0, z1, sy}]。南西（陣営 A）= 元・北西 = y の鏡映"""
    isles = {i["name"].split("_", 1)[1]: i for i in (getattr(B, "isles", None) or [])}
    out = []
    for s in B.solids:
        if not s["name"].startswith("isle_ped_"):
            continue
        nm = s["name"][len("isle_ped_"):]
        pts = np.array(s["pts"], np.float64)
        c = pts.mean(0)
        isl = isles.get(nm)
        assert isl is not None and abs(isl["x"] - c[0]) < 1e-6 and abs(isl["y"] - c[1]) < 1e-6, "🔴 台座 %s が中州の中心に無い" % nm
        out.append({"isle": nm, "T": np.array([c[0], c[1], float(s["z1"])]), "poly": pts, "z0": float(s["z0"]), "z1": float(s["z1"]),
                    "team": isl.get("team_side"), "r": float(np.max(np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1])))})
    out.sort(key=lambda q: q["isle"])
    base = [q for q in out if q["team"] == "A"]
    assert len(out) == 2 and len(base) == 1, "🔴 中州の台座が 2 つ（陣営 A が 1 つ）でない: %s" % [q["isle"] for q in out]
    b, o = base[0], [q for q in out if q["team"] != "A"][0]
    assert abs(b["T"][0] - o["T"][0]) < 1e-6 and abs(b["T"][1] + o["T"][1]) < 1e-6 and abs(b["T"][2] - o["T"][2]) < 1e-9, "🔴 2 つの台座が y の鏡映でない"
    for q in out:
        q["sy"] = 1.0 if q is b else -1.0
    return out


def band_check_world(cs, ped, clear_m, z_floor):
    """盤面の座標で帯の決まりを検査: z < z_floor + clear_m の部分（頂点 + 辺が切る点）が台座の八角の内か。戻り = dict"""
    zc = z_floor + clear_m
    n_out = n_pts = 0
    r_max = 0.0
    worst = None
    Tc = ped["T"]
    poly = np.array([p for p in ped["poly"]])
    # 八角を反時計回りに
    ang = np.arctan2(poly[:, 1] - Tc[1], poly[:, 0] - Tc[0])
    poly = poly[np.argsort(ang)]
    z_min = 1e9
    for c in cs:
        faces = C2.polyhedron(c["P"])
        lp = low_part(c, zc, faces)
        V = np.concatenate([pts for _fi, pts in faces]) + c["O"][None, :]
        z_min = min(z_min, float(V[:, 2].min()))
        if len(lp) == 0:
            continue
        n_pts += len(lp)
        ok = _inside_poly(lp, poly)
        r = np.hypot(lp[:, 0] - Tc[0], lp[:, 1] - Tc[1])
        r_max = max(r_max, float(r.max()))
        if (~ok).any():
            n_out += int((~ok).sum())
            k = int(np.argmax(np.where(~ok, r, -1)))
            if worst is None or r[k] > worst[0]:
                worst = (float(r[k]), float(lp[k][2]), c.get("part"))
    return {"z_cut": zc, "n_low_pts": n_pts, "n_out": n_out, "r_max_low": r_max, "worst": worst, "z_min": z_min, "below_floor": z_min < ped["z0"] + 0.05 - 1e-9}


def build(B, tab, meshes, emit=C2.emit, tiers=None, clear_m=CLEAR_M):
    """盤面 B に樹の類（SUBTREE_<中州>_T<段>）と襟の類（ISL_<中州>_MARK_T<段>）を足す。面の表 tab の末尾へ行を足す。
       戻り = (build.json の crystal2["subtree"] に入れる dict, 行の一覧)"""
    tiers = TIERS if tiers is None else tiers
    peds = pedestals(B)
    info = {"tiers": {str(k): v for k, v in tiers.items()}, "default": TIER_DEFAULT, "clear_m": clear_m, "cid": CID, "seed": SEED, "phase_deg": PHASE_DEG,
            "classes": {}, "isles": [q["isle"] for q in peds], "tier0": ["ISL_%s_MARK" % q["isle"] for q in peds]}
    lines = []
    bad = []
    row0 = len(tab.rows)
    for tier, H in sorted(tiers.items()):
        p0 = peds[0]
        oct_l = np.array([(p[0] - p0["T"][0], p[1] - p0["T"][1]) for p in p0["poly"]])
        oct_l = oct_l[np.argsort(np.arctan2(oct_l[:, 1], oct_l[:, 0]))]
        clear_l = p0["z0"] + clear_m - p0["T"][2]
        bottom_l = p0["z0"] - p0["T"][2]
        local, col, rec = tree_local(H, oct_l, clear_l, bottom_l)
        for q in peds:
            cls = "SUBTREE_%s_T%d" % (q["isle"], tier)
            m = B.M[cls] = G.Mesh(cls)
            meshes.append(m)
            ws = [place(c, q["T"], q["sy"]) for c in local]
            n_t = 0
            r_first = len(tab.rows)
            for c in ws:
                n_t += emit(m, tab, c, CID)
            bc = band_check_world(ws, q, clear_m, q["z0"])
            V = np.array(m.P)
            apex = float(V[:, 2].max())
            rr = np.hypot(V[:, 0] - q["T"][0], V[:, 1] - q["T"][1])
            info["classes"][cls] = {"isle": q["isle"], "tier": tier, "H": H, "crystals": len(ws), "tris": n_t, "rows": [r_first, len(tab.rows) - 1],
                                    "apex_z": round(apex, 3), "crown_r": round(float(rr.max()), 3), "band": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in bc.items() if k != "worst"},
                                    "band_worst": bc["worst"], "parts": {p: sum(1 for c in ws if c["part"] == p) for p in sorted({c["part"] for c in ws})}}
            if bc["n_out"] or bc["below_floor"]:
                bad.append(cls)
            cm = "ISL_%s_MARK_T%d" % (q["isle"], tier)
            mm = B.M[cm] = G.Mesh(cm)
            collar_mesh(mm, col, q["T"])
            info["classes"][cm] = {"isle": q["isle"], "tier": tier, "collar": {k: round(v, 3) for k, v in col.items()}, "tris": len(mm.I) // 3,
                                   "z_top": round(q["T"][2] + col["z_top"], 3)}
            lines.append("[SUBTREE] %s: H %.1f m・頂 z %.2f・樹の差し渡しの半径 %.2f m・結晶 %d 本（%s）・三角形 %d・面の表の行 %d〜%d ｜ 襟 %s = z %.2f〜%.2f・外の半径 %.2f m・三角形 %d" % (
                cls, H, apex, float(rr.max()), len(ws), "・".join("%s %d" % kv for kv in info["classes"][cls]["parts"].items()), n_t, r_first, len(tab.rows) - 1,
                cm, q["T"][2] + col["z_bot"], q["T"][2] + col["z_top"], col["r_out"], len(mm.I) // 3))
            lines.append("[SUBTREE-BAND] %s: 床 + %.1f m（z %.2f）より下の部分 %d 点が台座の八角の外 %d 点 %s ｜ その部分の軸からの最大 %.2f m（八角の頂点 r %.2f）｜ いちばん低い頂点 z %.2f（台座の底 %.3f %s）%s" % (
                cls, clear_m, bc["z_cut"], bc["n_low_pts"], bc["n_out"], "✅" if bc["n_out"] == 0 else "🔴", bc["r_max_low"], q["r"], bc["z_min"], q["z0"],
                "✅" if not bc["below_floor"] else "🔴 台座の底より下", ("" if bc["worst"] is None else " ｜ 🔴 最悪 r %.2f m・z %.2f・%s" % bc["worst"])))
        parts_fit = {}
        for r_ in rec["fit"]:
            parts_fit[r_["part"]] = parts_fit.get(r_["part"], 0) + 1
        lines.append("[SUBTREE-FIT] 段 %d（H %.1f m）: 帯に合わせて直した結晶 %d 本（%s・傾きを起こした %d・縮めた %d）・置けずに外した %d 本" % (
            tier, H, len(rec["fit"]), "・".join("%s %d" % kv for kv in sorted(parts_fit.items())) or "なし",
            sum(1 for r in rec["fit"] if r["tilt"] < r["tilt0"] - 1e-9), sum(1 for r in rec["fit"] if r["L"] < r["L0"] - 1e-9), len(rec["dropped"])))
        info.setdefault("fit", {})[str(tier)] = rec
    # 鏡映の検査: 北西の頂点 = 南西の頂点の y の鏡映（同じ段・同じ並び）
    mirr = 0.0
    for tier in sorted(tiers):
        a = np.array(B.M["SUBTREE_%s_T%d" % (peds[0]["isle"], tier)].P)
        b = np.array(B.M["SUBTREE_%s_T%d" % (peds[1]["isle"], tier)].P)
        if peds[0]["sy"] < 0:
            a, b = b, a
        # 頂点の集まり（重なりを 1 つに）で比べる: 鏡映した面は扇の分け方の始まりの頂点が違う = 三角形の並びは違っても面は同じ
        am = np.unique(np.round(a * np.array([1.0, -1.0, 1.0]), 4), axis=0)
        bm = np.unique(np.round(b, 4), axis=0)
        if am.shape != bm.shape:
            mirr = max(mirr, 99.0)
            continue
        mirr = max(mirr, float(np.abs(am - bm).max()))
    info["mirror_dev_m"] = mirr
    info["rows"] = [row0, len(tab.rows) - 1]
    lines.append("[SUBTREE-MIRROR] 北西の樹 = 南西の樹の y の鏡映: 頂点の違いの最大 %.6f m %s ｜ 面の表の行 %d〜%d（前の行 0〜%d は変えない）" % (
        mirr, "✅" if mirr <= 1e-6 else "🔴", row0, len(tab.rows) - 1, row0 - 1))
    info["lines"] = lines
    info["bad"] = bad
    return info, lines
