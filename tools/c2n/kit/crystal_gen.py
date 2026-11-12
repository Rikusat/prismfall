# -*- coding: utf-8 -*-
"""C-2N-C: CORE CONQUEST の結晶の手続き生成（群生とコアの山）。

  Ric 裁定（2026-11-07）: ai 3D studio の結晶は使わない。CC が手続き生成している結晶を磨いて参照（v3）に近づける。
  「多面体のポリゴン表現は十分」= 面を細かくしない。足すのは 形の幅・群れの階層・1 群ごとの違い。

  - crystal(): 結晶 1 本 = 六角柱 + 尖った先端。断面は不揃いな六角形（頂点ごとに半径と角度を揺らす）・先細り・先端は軸から少しずらす。
               面ごとの法線（Mesh.tri_flat）= 稜線は真っ直ぐ。根元は床の下へ少し埋める（浮かない）。
  - cluster(): 群れ = 大（中心の 1〜3 本）・中（周りに外へ開いて）・小（根元に密集して大きく傾く）の 3 段。外ほど大きく傾く = 外へ開く（v3 の群生の組み方）。
  - mountain(): コアの山 = 中心の 1 本が最も高く、外の輪ほど低い（包絡 = 円錐）。根元に小さな結晶の帯。
               y の鏡映で作る（青と赤から同じ形に見える = 陣営の公平）。🔴 床から 1.2m より下の部分は足元の円（r_foot）の内に収める
               （制圧エリアの環に結晶が出ない = 機体が当たらない）。
  乱数 = cc_scenery_gen.Rng（xorshift = 版が変わっても同じ列）。群れ 1 つにつき種 1 つ = 種が違えば形が違う。
"""
import math

import cc_scenery_gen as G   # Mesh・Rng だけを使う（盤面 A の生成器の関数は呼ばない = 盤面 A は変わらない）


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _norm(v):
    L = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / L, v[1] / L, v[2] / L)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


TIP_STATS = {"n": 0, "lengthened": 0, "gain": 0.0}     # 先端の規則が実際に変えた数（[C2NC-TIP]・設計の make() の頭で 0 に戻す）

# ================================================================ L-B 段 1: 結晶 v2 の「中の濃淡」（Ric 2026-11-12・docs/82 §5.2b）
#   濃淡 = 0（下限 = 淡いラベンダー・内部が柔らかい）〜 1（上限 = 濃い紫・内部の層がはっきり）。材（18 の GEM_HLSL）がこの値から 中の濃さ・層のコントラスト・彩度 を決める。
#   🔴 乱数でなく場所で決まる（同じ場所 = 同じ濃淡）。どこに濃い物を置くか（設計）:
#     外周の群生（rim）= 濃い: 遠くから明るい空と雲海を背に見る物 = 濃い紫の影絵 + 照りで、盤面の縁取りと奥行きの手がかりになる
#     門の頭（rim_gate）= やや濃い / 衛星（satellite）= 中 / ハローの上・遮蔽の岩の上（halo_top・shade = 遊ぶ面の目の高さ）= 中（コアとチーム色と張り合わない・近くで層が読める）
#     空洞（cavity_low・outer_cavity = 低く陰になる所）= 淡い: 暗がりで自ら光って見える（暗い所を黒く沈めない）
#     西（太陽の側・x < 0）ほど濃く、東（暗い側）ほど淡い（± RICH_WEST）: 西は逆光と照りで濃さが映える / 東は淡く明るい結晶が暗い側の下限を支える。
#       🔴 青と赤の写し（y の鏡）では変わらない（x だけで決まる = 陣営の公平）
#     群れの中: 大 = +・中 = 0・小 = −・転がる両頭 = −−（足元の淡い小さな結晶から、濃い大きな結晶が立つ）
#     コアの山: 軸の上（中心）= 最も濃く層がはっきり（盤面の焦点・状態の色が最も深く出る）→ 足元の縁へ淡く（柔らかく光る裾）
RICH_KIND = {"rim": 0.70, "rim_gate": 0.62, "satellite": 0.55, "halo_top": 0.50, "pylon_crown": 0.50, "shade": 0.42, "outer_cavity": 0.34, "cavity_low": 0.28}
RICH_KIND_DEFAULT = 0.50
RICH_SCALE = 0.80         # 🔴 Ric 2026-11-13（docs/80 §13.12）: 全体的に濃度を落とす = 群生の濃淡を一律 × 0.80（いちばん濃い群れ 1.00 → 0.80）
RICH_WEST = 0.28          # 西ほど濃く: + RICH_WEST × clamp(−x ÷ RICH_X_REF, −1, 1)
RICH_X_REF = 230.0        # 外周の群生の半径（m）
RICH_TIER = {"L": 0.14, "M": 0.0, "S": -0.14, "D": -0.22, "C": 0.0}
RICH_CORE = (0.95, 0.30)  # コア: 軸の上 → 足元の縁


def richness(kind, x, tier):
    """群生の結晶 1 本の濃淡 0〜1（種類・群れの置き場の x・群れの中の段で決まる）"""
    v = RICH_KIND.get(kind, RICH_KIND_DEFAULT) + RICH_WEST * max(-1.0, min(1.0, -x / RICH_X_REF)) + RICH_TIER.get(tier, 0.0)
    return RICH_SCALE * max(0.0, min(1.0, v))


def richness_core(d_frac):
    """コアの結晶 1 本の濃淡 0〜1（d_frac = 軸からの水平の距離 ÷ 足元の半径）"""
    return max(0.0, min(1.0, RICH_CORE[0] + (RICH_CORE[1] - RICH_CORE[0]) * max(0.0, min(1.0, d_frac))))


def axis_from(tilt_deg, yaw_deg):
    """軸 = 鉛直から tilt° 傾け、yaw°（盤面の向き = x 東 = 0・反時計回り）の向きへ倒す"""
    tl, yw = math.radians(tilt_deg), math.radians(yaw_deg)
    return (math.sin(tl) * math.cos(yw), math.sin(tl) * math.sin(yw), math.cos(tl))


def crystal(m, base, axis, length, r0, rng, taper=None, tip=None, irregular=0.22, sides=6, bury=None, symmetric=False):
    """結晶 1 本。base = 根元の中心（床の高さ）・axis = 単位の軸・length = 根元から先端まで・r0 = 根元の太さ（半径）。
       戻り = 頂点の z の最大（先端）"""
    ax = _norm(axis)
    up = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.99 else (1.0, 0.0, 0.0)
    e1 = _norm(_cross(ax, up))
    e2 = _cross(ax, e1)
    taper = rng.r(0.0, 0.32) if taper is None else taper
    tip = rng.r(0.16, 0.34) if tip is None else tip
    # 🔴 C-2N-C 敵対的レビュー 9: 太くした結晶で先端が短いと「屋根の低い家」「牛乳パック」に見えた → 先端の長さを肩の太さに合わせる
    #    6 回目は「先端 ≥ 1.6 × 肩の半径」= 肩の径より低い屋根のまま = ほとんど変わらなかった（再点検 = 変わらない）
    #    → 7 回目: 先端 ≥ 2.6 × 肩の半径（= 肩の径の 1.3 倍）・全長の 6 割まで。乱数を引く回数は変えない（位置・長さ・傾き・群れの記述子は同じ）
    t0_ = tip
    tip = max(tip, min(0.6, 2.6 * r0 * (1.0 - taper) / max(length, 1e-6)))
    TIP_STATS["n"] += 1
    if tip > t0_ + 1e-9:
        TIP_STATS["lengthened"] += 1
        TIP_STATS["gain"] += (tip - t0_) * length
    bury = (0.35 * r0 + 0.05) if bury is None else bury
    rot = rng.r(0.0, 2.0 * math.pi / sides)
    if symmetric:
        rad = [1.0] * sides
        ang = [2.0 * math.pi * k / sides for k in range(sides)]
    else:
        rad = [1.0 + irregular * rng.r(-1.0, 1.0) for _ in range(sides)]
        ang = [rot + 2.0 * math.pi * (k + rng.r(-0.12, 0.12)) / sides for k in range(sides)]
    lb = length * (1.0 - tip)

    def ring(t_, scale):
        c = tuple(base[i] + ax[i] * t_ for i in range(3))
        return [tuple(c[i] + r0 * scale * rad[k] * (math.cos(ang[k]) * e1[i] + math.sin(ang[k]) * e2[i]) for i in range(3))
                for k in range(sides)]
    lo = ring(-bury, 1.0 + 0.04)
    hi = ring(lb, 1.0 - taper)
    if symmetric:
        off1 = off2 = 0.0
    else:
        off1, off2 = rng.r(-0.30, 0.30) * r0, rng.r(-0.30, 0.30) * r0      # 先端を軸からずらす（±0.18 → ±0.30 = 斜めにそがれた先が混じる・レビュー 9）
    apex = tuple(base[i] + ax[i] * length + off1 * e1[i] + off2 * e2[i] for i in range(3))
    # 頂点の色 = 根元 → 先端の段（0 = 根元 / 先細りの始まり = 1 − tip / 1 = 先端）= 材が「下が暗く上が明るい」を作る（docs/80 §7.3）
    # 🔴 C-2N-G（結晶の質感 = 芯のパララックス）: 色の G / B / A = 軸の向き（yaw / pitch・盤面の座標）と根元の太さ r0 ÷ 8m、
    #    頂点の座標の組 = 軸の足（頂点から軸へ下ろした足）までのずれ o（盤面の座標 m）と軸の長さ（根元の埋めた端 → 先端）。
    #    材は画素ごとに「視線と軸の距離」を解く = 芯が面の奥に見え、視点を動かすと面の中でずれる（頂点の色の R = 段は前のまま）
    yaw_ = math.atan2(ax[1], ax[0]) % (2.0 * math.pi)
    pit_ = math.asin(max(-1.0, min(1.0, ax[2])))
    gba = (yaw_ / (2.0 * math.pi), (pit_ + math.pi / 2.0) / math.pi, min(1.0, r0 / 8.0))
    c_lo, c_hi, c_ap = (0.0,) + gba, (1.0 - tip,) + gba, (1.0,) + gba
    a0 = tuple(base[i] - ax[i] * bury for i in range(3))     # 軸の原点 = 根元の埋めた端
    L_tot = length + bury

    def uv_of(v, t_):
        f = tuple(a0[i] + ax[i] * (t_ + bury) for i in range(3))
        return (f[0] - v[0], f[1] - v[1], f[2] - v[2], L_tot)
    uv_lo = [uv_of(v, -bury) for v in lo]
    uv_hi = [uv_of(v, lb) for v in hi]
    uv_ap = uv_of(apex, length)
    # 🔴 L-B 段 1（結晶 v2）: 結晶 1 本ごとの記録（柱の下の輪・上の輪・先端・軸・長さ・太さ）= crystal_gen2 が同じ置き場・同じ軸・同じ柱の面から v2 の形を作る。
    #    形・乱数の引き方・三角形は変えない（記録を足すだけ = 前の glb はバイト一致）。k = このメッシュの中の何本目か / cl = 何個目の群れか
    rec_ = getattr(m, "REC", None)
    if rec_ is None:
        rec_ = m.REC = []
    rec_.append({"lo": lo, "hi": hi, "apex": apex, "ax": ax, "a0": a0, "bury": bury, "L": length, "r0": r0, "sym": bool(symmetric),
                 "cl": getattr(m, "REC_CL", 0), "k": len(rec_)})
    for k in range(sides):
        k2 = (k + 1) % sides
        m.tri_flat(lo[k], lo[k2], hi[k2], cols=(c_lo, c_lo, c_hi), uvs=(uv_lo[k], uv_lo[k2], uv_hi[k2]))      # = quad_flat(lo[k], lo[k2], hi[k2], hi[k]) の 2 枚
        m.tri_flat(lo[k], hi[k2], hi[k], cols=(c_lo, c_hi, c_hi), uvs=(uv_lo[k], uv_hi[k2], uv_hi[k]))
        m.tri_flat(hi[k], hi[k2], apex, cols=(c_hi, c_hi, c_ap), uvs=(uv_hi[k], uv_hi[k2], uv_ap))
    return apex[2]


def _tri_cols(src, t):
    """src の三角形 t（I の先頭の添字）の 3 頂点の色（色の無いメッシュなら None）"""
    if not src.C:
        return None
    return tuple(src.C[src.I[t + q]] for q in range(3))


def _tri_uvs(src, t):
    """src の三角形 t の 3 頂点の座標の組（C-2N-G・無いメッシュなら None）"""
    if not getattr(src, "UV", None):
        return None
    return tuple(src.UV[src.I[t + q]] for q in range(3))


def _mirror_extra(cl, uv, sx, sy):
    """鏡映した頂点の色（軸の向き yaw）と座標の組（軸へのずれ o）を写す: x の鏡 = o.x → −o.x・yaw → π − yaw / y の鏡 = o.y → −o.y・yaw → −yaw"""
    if sx > 0 and sy > 0:
        return cl, uv
    cl2 = uv2 = None
    if cl:
        cl2 = []
        for c in cl:
            yaw = c[1] * 2.0 * math.pi
            if sx < 0:
                yaw = math.pi - yaw
            if sy < 0:
                yaw = -yaw
            cl2.append((c[0], (yaw % (2.0 * math.pi)) / (2.0 * math.pi), c[2], c[3]))
        cl2 = tuple(cl2)
    if uv:
        uv2 = tuple((sx * u[0], sy * u[1], u[2], u[3]) for u in uv)
    return cl2, uv2


def _rec_xf(r, fp, fa, cl):
    """記録 1 本を写す（fp = 点の写像 / fa = 軸の写像）。k・長さ・太さは同じ = 鏡映の対は同じ種から同じ v2 の形になる（陣営の公平）"""
    return {"lo": [fp(p) for p in r["lo"]], "hi": [fp(p) for p in r["hi"]], "apex": fp(r["apex"]), "ax": fa(r["ax"]), "a0": fp(r["a0"]),
            "bury": r["bury"], "L": r["L"], "r0": r["r0"], "sym": r["sym"], "cl": cl, "k": r["k"]}


def _rec_sink(m):
    rec = getattr(m, "REC", None)
    if rec is None:
        rec = m.REC = []
    return rec


def cluster(m, x, y, z, size, rng, opening=1.0, density=1.0, tilt_max=None, roots=None, reach=None, kind=None):
    """結晶の群れ 1 つ（種 = rng）。size = 最も高い結晶の長さ m。戻り = (頂の z, 群れの記述子)
       記述子 = 群れの形の数（同じ形の繰り返しを数える計器が読む）"""
    tm = 1.0 if tilt_max is None else tilt_max / 28.0       # 旧の tilt_max（既定 28°）との比 = 外への開き
    # 🔴 reach = 根元の広がりの上限 m（台の上に乗る群れ = 台の上面の内に根元を収める）。小の外端 0.44 × size を reach に縮める（全段に同じ比）
    #    = C-2N-C の [C2NC-FLOAT]: 柱の冠（幅 2.8m の柱の上・群れの大きさ 6.5m）の根元 230 本のうち 196 本が柱の外で宙に浮いていた
    kd = 1.0 if reach is None else min(1.0, reach / (0.44 * size))
    parts = []
    top = z
    m.REC_CL = getattr(m, "REC_CL", -1) + 1      # L-B 段 1: 記録の群れの番号（このメッシュの中の何個目か）
    # 🔴 L-B 段 1（結晶 v2）: 群れの記録（置き場・大きさ・種 = 乱数を引く前の状態・根元の広がりの上限）= crystal_gen2 が同じ置き場・同じ大きさで群れを 0 から組む
    recc_ = getattr(m, "RECC", None)
    if recc_ is None:
        recc_ = m.RECC = []
    recc_.append({"x": x, "y": y, "z": z, "size": size, "seed": int(rng.s), "opening": opening, "density": density, "tilt_max": tilt_max, "reach": reach,
                  "sx": 1.0, "sy": 1.0, "kind": kind})      # kind = 群れの種類（設計の crys の kind・縁 = "rim"）= 濃淡の規則（richness）が読む

    def put(d, a, L, r0, tilt, yaw_jit):
        nonlocal top
        d = d * kd
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        yaw = math.degrees(a) + yaw_jit
        t = crystal(m, (px, py, z), axis_from(tilt, yaw), L, r0, rng)
        top = max(top, t)
        parts.append((round(d / size, 3), round(L / size, 3), round(r0 / size, 4), round(tilt, 1)))
        if roots is not None:
            roots.append((px, py, r0))      # 根元の点（[C2NC-FLOAT] = 根元が地面に乗っているか）

    a0 = rng.r(0.0, 2.0 * math.pi)
    nL = 1 + (1 if rng.u() < 0.55 else 0) + (1 if rng.u() < 0.25 else 0)
    for i in range(nL):
        a = a0 + 2.0 * math.pi * i / nL + rng.r(-0.6, 0.6)
        d = 0.0 if i == 0 else size * rng.r(0.05, 0.15)
        L = size * (rng.r(0.9, 1.0) if i == 0 else rng.r(0.62, 0.85))
        put(d, a, L, L * rng.r(0.08, 0.16), (rng.r(0.0, 7.0) if i == 0 else rng.r(6.0, 15.0)) * opening * tm, rng.r(-20, 20))
    # 🔴 C-2N-C の 1 回目の框: 小 = 群れの径の 0.62 まで散って大きく傾き「草の上の棒」に見えた（v3 = 根元に密集）→ 根元へ寄せた
    #    （中 0.42 → 0.34・小 0.12〜0.62 → 0.10〜0.44・小の傾き 22〜62° → 20〜52°）
    #    🔴 2 回目の框: v3 の結晶は太い（幅 ÷ 長さ ≈ 0.25〜0.35）→ 太さの幅を広げた（半径 ÷ 長さ: 大 0.085〜0.13 → 0.08〜0.16 / 中 0.09〜0.14 → 0.09〜0.17 / 小 0.10〜0.18 → 0.11〜0.20）
    #       乱数を引く回数は同じ = 位置・長さ・傾きは変わらない（太さだけ）
    nM = max(2, int(round(rng.r(3.0, 7.0) * density)))
    for i in range(nM):
        a = a0 + 2.0 * math.pi * (i + rng.r(-0.35, 0.35)) / nM
        f = rng.r(0.25, 1.0)
        d = size * 0.34 * f
        L = size * rng.r(0.30, 0.62) * (1.05 - 0.35 * f)
        put(d, a, L, L * rng.r(0.09, 0.17), (10.0 + 26.0 * f + rng.r(-6.0, 6.0)) * opening * tm, rng.r(-22, 22))
    nS = max(3, int(round(rng.r(6.0, 16.0) * density)))
    for i in range(nS):
        a = rng.r(0.0, 2.0 * math.pi)
        f = math.sqrt(rng.u())
        d = size * (0.10 + 0.34 * f)
        L = size * rng.r(0.06, 0.20)
        put(d, a, L, L * rng.r(0.11, 0.20), (20.0 + 32.0 * f + rng.r(-8.0, 8.0)) * opening * tm, rng.r(-30, 30))
    return top, sorted(parts, key=lambda p: -p[1])


def mountain(m, x, y, z, r_foot, height, rng, foot_clear=1.2):
    """コアの山（y の鏡映で作る = 陣営の公平）。r_foot = 足元の半径・height = 床から頂まで。
       🔴 床から foot_clear m より下の部分は r_foot の内に収める（制圧エリアの環に出ない）。戻り = 頂の z"""
    tmp = G.Mesh("tmp_core")
    top = z
    # 中心の 1 本（鏡映しても同じ形 = 断面を揃える）
    top = max(top, crystal(tmp, (x, y, z), (0.0, 0.0, 1.0), height, height * 0.075, rng, taper=0.12, tip=0.26, symmetric=True))
    # 輪: (半径の割合, 半周の本数, 高さの割合の幅)
    rings = ((0.13, 3, 0.80), (0.26, 5, 0.66), (0.40, 7, 0.52), (0.54, 9, 0.38), (0.68, 11, 0.26), (0.82, 13, 0.16))
    half = []   # 半周（y ≥ 0）の結晶の指定 → y の鏡映で写す
    for k, (f, n, hk) in enumerate(rings):
        for j in range(n):
            a = math.pi * (j + 0.5 + rng.r(-0.3, 0.3)) / n          # (0, π) = y > 0 の側（軸の上に置かない = 写しが重ならない）
            d = r_foot * f * rng.r(0.9, 1.08)
            L = height * hk * rng.r(0.82, 1.12) * (1.0 + 0.08 * math.sin(3.0 * a + k))
            tilt = 3.0 + 22.0 * f + rng.r(-4.0, 5.0)                  # 外ほど外へ傾く（冠のように開かない = 最大でも約 30°）
            r0 = L * rng.r(0.085, 0.13)
            half.append((d, a, L, r0, tilt, rng.r(-18.0, 18.0)))
    # 根元の小さな結晶 = 塊で置く（外へ大きく傾く）。🔴 C-2N-C 敵対的レビュー 4: 等間隔・同じ半径（届く限りの 0.9〜1.0）・同じ長さの 26 本が
    #   「歯車の歯」「同じ弾丸の列」に見えた（真上から同心円の目盛）→ 塊 7〜10 個を半周のでたらめな角度に・塊ごとに 2〜5 本・半径 0.55〜1.0 × 届く限り・
    #   長さは小が多く大が少ない（1.5〜9m）
    n_cl = int(rng.r(7.0, 10.99))
    for _ in range(n_cl):
        ac = rng.r(0.04, 0.96) * math.pi
        for _k in range(int(rng.r(2.0, 5.99))):
            a = ac + rng.r(-0.10, 0.10)
            u = rng.u()
            L = 1.5 + 7.5 * u * u
            tilt = rng.r(22.0, 58.0)
            r0 = L * rng.r(0.11, 0.2)
            dmax = r_foot - 0.3 - r0 * 1.25 - foot_clear * math.tan(math.radians(tilt))
            d = max(0.0, dmax * rng.r(0.55, 1.0))
            half.append((d, a, L, r0, tilt, rng.r(-30.0, 30.0)))
    for (d, a, L, r0, tilt, yj) in half:
        ax = axis_from(tilt, math.degrees(a) + yj)
        # 足元の検査: 床から foot_clear の高さでの軸の水平の広がり + 太さが r_foot を越えるなら内へ寄せる
        reach = d + foot_clear * math.tan(math.radians(tilt)) + r0 * 1.25
        if reach > r_foot - 0.3:
            d = max(0.0, d - (reach - (r_foot - 0.3)))
        t = crystal(tmp, (x + d * math.cos(a), y + d * math.sin(a), z), ax, L, r0, rng)
        top = max(top, t)
    # y の鏡映（中心の 1 本は鏡映しない = 2 重にしない）: 中心の 1 本の三角形の数 = 6 面 × 3 = 18
    n_center = 18 * 3
    for t_ in range(0, len(tmp.I), 3):
        a_, b_, c_ = (tmp.P[tmp.I[t_ + q]] for q in range(3))
        cl = _tri_cols(tmp, t_)
        uv = _tri_uvs(tmp, t_)
        m.tri_flat(a_, b_, c_, cols=cl, uvs=uv)
        if t_ >= n_center:
            cl2, uv2 = _mirror_extra(cl, uv, 1.0, -1.0)
            m.tri_flat((c_[0], 2 * y - c_[1], c_[2]), (b_[0], 2 * y - b_[1], b_[2]), (a_[0], 2 * y - a_[1], a_[2]),
                       cols=(cl2[2], cl2[1], cl2[0]) if cl2 else None, uvs=(uv2[2], uv2[1], uv2[0]) if uv2 else None)
    # L-B 段 1: 記録（中心の 1 本 = そのまま 1 つ / ほか = そのまま + y の鏡映）
    m.REC_CORE = {"x": x, "y": y, "r_foot": r_foot}      # コアの軸と足元の半径 = 濃淡の規則（richness_core）が読む
    sink = _rec_sink(m)
    for i_, r_ in enumerate(getattr(tmp, "REC", [])):
        sink.append(_rec_xf(r_, lambda p: p, lambda a: a, 0))
        if i_ > 0:
            sink.append(_rec_xf(r_, lambda p: (p[0], 2 * y - p[1], p[2]), lambda a: (a[0], -a[1], a[2]), 0))
    return top


def mirrored_place(m, build_local, x0, y0, sx_mirror=False, sy_mirror=False):
    """build_local(mesh) が原点のまわりに作った形を (x0, y0) へ置く。sx / sy_mirror = その軸で鏡映（巻き方も反転）"""
    tmp = G.Mesh("tmp")
    res = build_local(tmp)
    flip = sx_mirror != sy_mirror
    sx = -1.0 if sx_mirror else 1.0
    sy = -1.0 if sy_mirror else 1.0
    for t in range(0, len(tmp.I), 3):
        a, b, c = (tmp.P[tmp.I[t + q]] for q in range(3))
        a2, b2, c2 = ((x0 + sx * p[0], y0 + sy * p[1], p[2]) for p in (a, b, c))
        cl, uv = _mirror_extra(_tri_cols(tmp, t), _tri_uvs(tmp, t), sx, sy)
        if flip:
            m.tri_flat(c2, b2, a2, cols=(cl[2], cl[1], cl[0]) if cl else None, uvs=(uv[2], uv[1], uv[0]) if uv else None)
        else:
            m.tri_flat(a2, b2, c2, cols=cl, uvs=uv)
    # L-B 段 1: 記録を置いた先の座標へ写す（群れの番号は置いた先のメッシュで通し）
    recs = getattr(tmp, "REC", None)
    if recs:
        sink = _rec_sink(m)
        base_cl = getattr(m, "REC_NCL", 0)
        for r_ in recs:
            sink.append(_rec_xf(r_, lambda p: (x0 + sx * p[0], y0 + sy * p[1], p[2]), lambda a: (sx * a[0], sy * a[1], a[2]), base_cl + r_["cl"]))
        m.REC_NCL = base_cl + 1 + max(r_["cl"] for r_ in recs)
    for rc_ in (getattr(tmp, "RECC", None) or []):
        sinkc = getattr(m, "RECC", None)
        if sinkc is None:
            sinkc = m.RECC = []
        sinkc.append(dict(rc_, x=x0 + sx * rc_["x"], y=y0 + sy * rc_["y"], sx=sx * rc_["sx"], sy=sy * rc_["sy"]))
    return res
