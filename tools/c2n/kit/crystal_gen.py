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
        off1, off2 = rng.r(-0.18, 0.18) * r0, rng.r(-0.18, 0.18) * r0
    apex = tuple(base[i] + ax[i] * length + off1 * e1[i] + off2 * e2[i] for i in range(3))
    # 頂点の色 = 根元 → 先端の段（0 = 根元 / 先細りの始まり = 1 − tip / 1 = 先端）= 材が「下が暗く上が明るい」を作る（docs/80 §7.3）
    c_lo, c_hi, c_ap = (0.0, 0.0, 0.0, 1.0), (1.0 - tip,) * 3 + (1.0,), (1.0, 1.0, 1.0, 1.0)
    for k in range(sides):
        k2 = (k + 1) % sides
        m.tri_flat(lo[k], lo[k2], hi[k2], cols=(c_lo, c_lo, c_hi))      # = quad_flat(lo[k], lo[k2], hi[k2], hi[k]) の 2 枚
        m.tri_flat(lo[k], hi[k2], hi[k], cols=(c_lo, c_hi, c_hi))
        m.tri_flat(hi[k], hi[k2], apex, cols=(c_hi, c_hi, c_ap))
    return apex[2]


def _tri_cols(src, t):
    """src の三角形 t（I の先頭の添字）の 3 頂点の色（色の無いメッシュなら None）"""
    if not src.C:
        return None
    return tuple(src.C[src.I[t + q]] for q in range(3))


def cluster(m, x, y, z, size, rng, opening=1.0, density=1.0, tilt_max=None):
    """結晶の群れ 1 つ（種 = rng）。size = 最も高い結晶の長さ m。戻り = (頂の z, 群れの記述子)
       記述子 = 群れの形の数（同じ形の繰り返しを数える計器が読む）"""
    tm = 1.0 if tilt_max is None else tilt_max / 28.0       # 旧の tilt_max（既定 28°）との比 = 外への開き
    parts = []
    top = z

    def put(d, a, L, r0, tilt, yaw_jit):
        nonlocal top
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        yaw = math.degrees(a) + yaw_jit
        t = crystal(m, (px, py, z), axis_from(tilt, yaw), L, r0, rng)
        top = max(top, t)
        parts.append((round(d / size, 3), round(L / size, 3), round(r0 / size, 4), round(tilt, 1)))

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
    # 根元の小さな結晶の帯（外へ大きく傾く）
    for j in range(26):
        a = math.pi * (j + 0.5 + rng.r(-0.4, 0.4)) / 26
        L = rng.r(2.0, 6.5)
        tilt = rng.r(28.0, 55.0)
        r0 = L * rng.r(0.12, 0.2)
        dmax = r_foot - 0.3 - r0 * 1.25 - foot_clear * math.tan(math.radians(tilt))
        d = dmax * rng.r(0.9, 1.0)
        half.append((d, a, L, r0, tilt, rng.r(-25.0, 25.0)))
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
        m.tri_flat(a_, b_, c_, cols=cl)
        if t_ >= n_center:
            m.tri_flat((c_[0], 2 * y - c_[1], c_[2]), (b_[0], 2 * y - b_[1], b_[2]), (a_[0], 2 * y - a_[1], a_[2]),
                       cols=(cl[2], cl[1], cl[0]) if cl else None)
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
        cl = _tri_cols(tmp, t)
        if flip:
            m.tri_flat(c2, b2, a2, cols=(cl[2], cl[1], cl[0]) if cl else None)
        else:
            m.tri_flat(a2, b2, c2, cols=cl)
    return res
