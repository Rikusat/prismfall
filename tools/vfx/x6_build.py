# -*- coding: utf-8 -*-
"""x6_build — VFX の本作成・1 回目（docs/96 §6.25・Rb 2026-12-28）の網と絵を作る。numpy と scipy だけ・UE の外で走る

使い方:  py -3 -X utf8 tools/vfx/x6_build.py <出す場所> [名前,名前…] [--force] [--check]
出す物:  <出す場所>/T_X2_<名>.png（絵）・<名>.f32 / <名>.i32（網 = 頂点 18 個の数と三角の番号）・x6_manifest.json
UE の側:  34_build_cc_vfx6.py が読む（材の式 = x6_shaders.py・下見 = x6_look.py）
題材:    A 防御崩し（構え → 破甲）/ B ゲートインパクトと制圧 2 倍 / C 加速パネル 味方・敵

省略（docs/52 の 3 つの条件）: ① 鍵 = その組の関数と、このファイルの小さい道具の中身の sha256 ② 省いた後に、出した物そのものの sha256 を帳面と突き合わせる ③ 省いた組は必ず 1 行出す。--force = 全部作り直す
頂点 18 個 = 位置 3・法線 3・UV0〜UV3（2 つずつ）・色 4（x5_build.py と同じ決まり。色は「画素で読みたい値」を書いておく）
"""
import hashlib
import inspect
import json
import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
sys.path.insert(0, HERE)


# ════ 小さい道具 ════
def fftn(N, beta, seed, lo=1.0, hi=None, ax=1.0, ay=1.0, M=None):
    """継ぎ目の無い雑音（周波数の側で作る）。平均 0・標準偏差 1。ax・ay = 向きごとの伸び（大きいほど、その向きに短い）"""
    M = M or N; g = np.random.default_rng(seed); f = np.fft.fft2(g.standard_normal((M, N)))
    ky = np.fft.fftfreq(M) * M; kx = np.fft.fftfreq(N) * N; k = np.sqrt((kx[None, :] / ax) ** 2 + (ky[:, None] / ay) ** 2)
    a = np.where(k < lo, 0.0, np.maximum(k, 1e-6) ** (-beta))
    if hi:
        a = a * np.exp(-(k / hi) ** 4)
    r = np.fft.ifft2(f * a).real
    return (r - r.mean()) / r.std()


def flat(a):
    """0〜1 に均す（順位）"""
    o = np.argsort(np.argsort(a.ravel(), kind="stable"), kind="stable").astype(np.float64); return (o / (o.size - 1)).reshape(a.shape)


def norm(a, lo=2.0, hi=98.0):
    p, q = np.percentile(a, [lo, hi]); return np.clip((a - p) / (q - p), 0, 1)


def smo(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lic(n, vx, vy, L=26, h=1.0):
    """流れに沿って雑音をならす = 煙の細い筋"""
    from scipy.ndimage import map_coordinates
    H, W = n.shape; m = np.hypot(vx, vy) + 1e-9; vx = vx / m; vy = vy / m; Y0, X0 = np.mgrid[0:H, 0:W].astype(np.float64); s = n.astype(np.float64).copy(); w = 1.0
    for d in (1, -1):
        X, Y = X0.copy(), Y0.copy()
        for i in range(L):
            a = map_coordinates(vx, [Y, X], order=1, mode="grid-wrap"); b = map_coordinates(vy, [Y, X], order=1, mode="grid-wrap"); X += d * h * a; Y += d * h * b; k = 0.5 + 0.5 * math.cos(math.pi * (i + 1) / (L + 1)); s += k * map_coordinates(n, [Y, X], order=1, mode="grid-wrap"); w += k
    return s / w


def quant(x):
    return round(x * 1000) / 1000


# ════ 絵 ════
def g_wsp(out, N=512, seed=61):
    """煙の絵（上下左右がつながる）: R = もこもこした濃さ / G = 流れに沿う細い筋 / B = ほどける順（0〜1 に均した）/ A = ゆるい大きな濃淡（均した）"""
    psi = fftn(N, 2.6, seed, lo=1.5, hi=9); gy, gx = np.gradient(psi); k = np.hypot(gx, gy).mean(); vx, vy = 1.0 + .95 * gy / k, -.95 * gx / k      # ならした流れ（U の向き）+ 渦 = 目玉の形の輪を作らない
    big = fftn(N, 1.9, seed + 1, lo=1.5, hi=40); warp = fftn(N, 2.2, seed + 2, lo=2, hi=14); warq = fftn(N, 2.2, seed + 3, lo=2, hi=14)
    from scipy.ndimage import map_coordinates
    Y, X = np.mgrid[0:N, 0:N].astype(np.float64)
    a = fftn(N, 1.35, seed + 4, lo=3, hi=90); a = map_coordinates(a, [Y + 16 * warp, X + 16 * warq], order=1, mode="grid-wrap"); b = map_coordinates(fftn(N, 1.2, seed + 5, lo=8, hi=130), [Y + 9 * warq, X + 9 * warp], order=1, mode="grid-wrap")
    bil = np.abs(a) ** .8 * .66 + np.abs(b) ** .8 * .30; bil = norm(bil + .26 * big, 3, 99)      # 明るい塊と暗い筋目 = もこもこ
    w1 = lic(fftn(N, .55, seed + 6, lo=10, hi=190), vx, vy, 34); w2 = lic(fftn(N, .55, seed + 7, lo=6, hi=90), vx, vy, 46); wis = norm(norm(w1, 40, 99.6) * .65 + norm(w2, 35, 99.5) * .55 + .10 * big, 8, 99.7) ** 1.25
    er = flat(.9 * bil + .75 * wis + .35 * norm(big) + .25 * norm(b)); return [out.tex("X6Wsp", np.dstack([bil, wis, er, flat(big + .5 * warp)]))]


def g_mst(out, N=512, seed=83):
    """もやの幕の絵（上下左右がつながる・細かい筋を持たない）: R = やわらかい幕のひだ（U の向きに流れる）/ G = 雲の濃淡 / B = ほどける順（均した・なめらか）/ A = 細い筋（まばら）"""
    psi = fftn(N, 3.0, seed, lo=1.5, hi=7); gy, gx = np.gradient(psi); k = np.hypot(gx, gy).mean(); vx, vy = 1.0 + .70 * gy / k, -.70 * gx / k; big = fftn(N, 2.1, seed + 1, lo=1.5, hi=20); w1 = fftn(N, 2.4, seed + 2, lo=1.5, hi=9); w2 = fftn(N, 2.4, seed + 3, lo=1.5, hi=9)
    from scipy.ndimage import map_coordinates
    Y, X = np.mgrid[0:N, 0:N].astype(np.float64); vl = lic(fftn(N, 1.0, seed + 4, lo=4, hi=34), vx, vy, 70, 1.5); fi = lic(fftn(N, .7, seed + 5, lo=8, hi=80), vx, vy, 56, 1.2); cl = map_coordinates(fftn(N, 1.9, seed + 6, lo=2, hi=48), [Y + 26 * w1, X + 26 * w2], order=1, mode="grid-wrap")
    vl = (vl - vl.mean()) / vl.std(); fi = (fi - fi.mean()) / fi.std(); return [out.tex("X6Mst", np.dstack([norm(vl + .45 * big, 2, 99.3), norm(cl + .35 * vl, 2, 99), flat(.85 * cl + .62 * vl + .55 * big), norm(fi, 55, 99.7) ** 1.15]))]


def g_veil(out, N=512, seed=191):
    """立ちのぼるもやの筋の絵（上下左右がつながる・V の増える向き = 上）: R = やわらかい筋（まばら・中に細い筋を持つ）/ G = 細い筋 / B = ほどける順（均した）/ A = 大きな濃淡"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    z = lambda a: (a - a.mean()) / a.std(); f = fftn; psi = f(N, 2.55, seed, lo=1.6, hi=12); gy, gx = np.gradient(psi); k = np.hypot(gx, gy).mean(); m = np.hypot(gx, gy) / k; q = np.tanh(m * .62) / np.maximum(m, 1e-6); vx, vy = .42 + q * gy / k, 1.0 - q * gx / k      # 上へ昇りながら横へなびく流れ
    br = lic(f(N, 1.5, seed + 1, lo=3, hi=18, ax=1.3, ay=.8), vx, vy, 30, 3.0); md = lic(f(N, 1.0, seed + 2, lo=9, hi=46, ax=1.3, ay=.8), vx, vy, 30, 2.4); fi = lic(f(N, .7, seed + 3, lo=20, hi=110, ax=1.3, ay=.8), vx, vy, 26, 2.0)
    big = z(f(N, 2.2, seed + 4, lo=1, hi=8, ax=1.2, ay=.8)); cl = z(f(N, 1.55, seed + 5, lo=4, hi=90)); w1 = f(N, 2.0, seed + 6, lo=5, hi=40); w2 = f(N, 2.0, seed + 7, lo=5, hi=40); Y, X = np.mgrid[0:N, 0:N].astype(float); wp = lambda a, e: z(map_coordinates(a, [Y + e * w1, X + e * w2], order=1, mode="grid-wrap")); br, md, fi = wp(br, 6), wp(md, 3.5), wp(fi, 2)
    r = smo(-.7, 2.1, br + .40 * big + .22 * cl); d = norm(.8 * md + .45 * cl, 6, 99.5); e = norm(fi + .3 * cl, 8, 99.6); a = r ** 1.25 * (.22 + .78 * d ** 1.15) * (.55 + .45 * e)
    return [out.tex("X6Veil", np.dstack([np.clip(a / np.percentile(a, 99.7), 0, 1), np.clip(r ** .8 * norm(fi + .25 * md, 45, 99.7) ** 1.35, 0, 1), flat(.75 * br + .60 * md + .22 * fi + .45 * big + .35 * cl), norm(big + .35 * br + .35 * cl, 2, 99)]))]


def g_flo(out, W=1024, H=256, seed=33):
    """流れる光の筋（U の向き = 進む向き・頭が明るく尾が長い・上下左右がつながる）: R = はっきりした筋 / G = 太くやわらかい筋 / B = ほどける順（均した）/ A = 髪の毛ほどの細い筋"""
    r = np.random.default_rng(seed); Y = (np.arange(H) + .5) / H

    def st(n, lmin, lmax, tmin, tmax, bend, hd=.035, pw=1.5, gam=1.5):
        im = np.zeros((H, W))
        for _ in range(n):
            L = W * np.exp(r.uniform(np.log(lmin), np.log(lmax))); m = int(L); k = np.arange(m) / max(m - 1, 1); q = 1 - k      # k = 0 尾 → 1 頭
            I = (k ** gam) * np.clip(q / hd, 0, 1) ** .6 * r.uniform(.45, 1.0); t = np.exp(r.uniform(np.log(tmin), np.log(tmax))) * (.25 + .75 * k ** .7)
            v0 = r.random(); vc = v0 + r.normal(0, bend) * (k - .5) + .4 * bend * np.sin(k * 5 + r.uniform(0, 6.28)); d = Y[:, None] - vc[None, :]; d -= np.round(d); e = np.exp(-np.abs(d / t[None, :]) ** pw) * I[None, :]; ix = (int(r.random() * W) + np.arange(m)) % W; im[:, ix] = 1 - (1 - im[:, ix]) * (1 - np.clip(e, 0, 1))
        return im
    a = st(74, .14, .62, .0050, .0150, .012); b = st(26, .30, .85, .022, .062, .014, hd=.10, gam=1.0); c = st(170, .10, .55, .0016, .0036, .014)
    return [out.tex("X6Flo", np.dstack([np.clip(a, 0, 1), np.clip(b, 0, 1), flat(b + .8 * a + .35 * c + .4 * norm(fftn(W, 1.6, seed + 1, lo=2, hi=40, ax=.25, ay=1., M=H))), np.clip(c, 0, 1)]))]


CRK_SPAN = 0.040      # 割れ目の縁までの距離を持つ幅（絵の辺 = 1）。R = 0.5 − 距離 ÷ (2 × これ)
CRK_W = 0.036         # G = 割れ目の幅の半分 ÷ これ


def crack_segs(kb=1.0):
    """割れ目の形（硬い殻が割れた線）: 当たった所の小さい欠け + 左下から右上へ走る幹 1 本（折れるたびに片側へ枝が出て、枝も 1 度だけ分かれる）+ 欠けの上の小さい殻の面 1 枚。点は手で置いた（乱数で作ると、向かい合う線が十字・X の字・くもに見える）。
    太さ = 幹の根元が太く先へ細る・枝は 11 m 先でも消えない幅を残す。向き = 幹の先は (0.975, −0.222) と (−0.975, 0.222)（x6_shaders.py の CRACK の遠くの間引きが同じ数を持つ）。
    返り = 線 (x0, y0, x1, y1, 幅の半分 0, 1, 届く順 0, 1) / 線の先（面の区切りを外へ延ばす元）/ 欠けの多角形とその幅の半分"""
    A = [(0, 0, .0215), (.050, .018, .0190), (.098, -.022, .0165), (.150, -.012, .0140), (.205, -.062, .0110), (.268, -.058, .0080), (.330, -.100, .0040)]; L = [(0, 0, .0215), (-.046, -.022, .0175), (-.094, .016, .0150), (-.150, .010, .0120), (-.198, .058, .0092), (-.262, .060, .0062), (-.318, .100, .0032)]      # 幹の右半分・左半分
    br = [(A, 1, [(.060, .078, .0118), (.028, .124, .0092), (.052, .180, .0060), (.040, .235, .0030)]), (A, 2, [(.082, -.078, .0112), (.112, -.128, .0085), (.096, -.182, .0050)]), (A, 3, [(.188, .036, .0092), (.182, .088, .0066), (.215, .130, .0034)]), (A, 4, [(.196, -.115, .0072), (.226, -.158, .0036)]),
          (L, 1, [(-.040, -.080, .0112), (-.078, -.118, .0086), (-.074, -.172, .0056), (-.108, -.215, .0028)]), (L, 2, [(-.090, .072, .0100), (-.124, .112, .0074), (-.112, .165, .0040)]), (L, 3, [(-.184, -.034, .0080), (-.178, -.082, .0056), (-.214, -.118, .0028)]), (L, 4, [(-.206, .112, .0064), (-.240, .146, .0030)])]      # （親・親の何番目の折れ目から・点）
    sub = [(0, 1, [(-.022, .148, .0060), (-.040, .196, .0030)]), (4, 1, [(-.128, -.128, .0054), (-.160, -.166, .0028)]), (1, 0, [(.030, -.098, .0072), (-.012, -.096, .0062), (-.040, -.080, .0070)])]      # （何番目の枝の・何番目の折れ目から・点）。最後の 1 本 = 欠けの上の殻の面を閉じる線
    S = []; tips = []

    def run(P, r):
        rs = [r]
        for (x0, y0, w0), (x1, y1, w1) in zip(P, P[1:]):
            d = math.hypot(x1 - x0, y1 - y0); S.append((x0, y0, x1, y1, w0, w1, r / .5, (r + d) / .5)); r += d; rs.append(r)
        a, b = P[-2], P[-1]; tips.append((b[0], b[1], math.atan2(b[1] - a[1], b[0] - a[0]))); return rs
    R = {id(t): run(t, 0.) for t in (A, L)}; done = []
    for par, i, P in br:
        Q = [(par[i][0], par[i][1], P[0][2] * 1.05 * kb)] + [(x, y, w * kb) for x, y, w in P]; done.append((Q, run(Q, R[id(par)][i])))
    for k, i, P in sub:
        q, rs = done[k]; run([(q[i + 1][0], q[i + 1][1], P[0][2] * 1.05 * kb)] + [(x, y, w * kb) for x, y, w in P], rs[i + 1])
    return S, tips, [(-.032, -.006), (-.016, -.026), (.012, -.018), (.034, -.004), (.030, .022), (.006, .028), (-.020, .018)], .022


def g_crk(out, N=1024, seed=9):
    """割れ目の絵（中心 = 当たった所・1 枚 = 半径 1 の倍率 2 倍）: R = 割れ目の縁までの距離（0.5 = 縁・大きいほど内側）/ G = そこの幅の半分（縁の外で 0 へ）/ B = 届く順（0 中心 → 1 先・線に沿う長さ）/ A = 割れた面の傾き（0.5 = 平ら・暗い側 / 明るい側。割れ目と、線の先を外へ延ばした線で区切られた面ごとに違う）"""
    from scipy import ndimage
    S, tips, pg, hw = crack_segs(); ax = (np.arange(N) + .5) / N - .5; best = np.full((N, N), 9.0); G = np.zeros((N, N)); B = np.ones((N, N))
    for q in S:
        x0, y0, x1, y1, w0, w1, o0, o1 = q; m = CRK_SPAN + max(w0, w1); i0, i1 = np.searchsorted(ax, [min(x0, x1) - m, max(x0, x1) + m]); j0, j1 = np.searchsorted(ax, [min(y0, y1) - m, max(y0, y1) + m])
        if i1 <= i0 or j1 <= j0:
            continue
        X = ax[None, i0:i1]; Y = ax[j0:j1, None]; dx, dy = x1 - x0, y1 - y0; t = np.clip(((X - x0) * dx + (Y - y0) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1); d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy); w = w0 + (w1 - w0) * t
        e = d - w; k = e < best[j0:j1, i0:i1]; best[j0:j1, i0:i1][k] = e[k]; G[j0:j1, i0:i1][k] = w[k]; B[j0:j1, i0:i1][k] = (o0 + (o1 - o0) * t)[k]
    X, Y = np.meshgrid(ax, ax); r = np.hypot(X, Y); K = 2; im = Image.new("L", (N * K, N * K), 0); ImageDraw.Draw(im).polygon([((x + .5) * N * K, (y + .5) * N * K) for x, y in pg], fill=255); F = np.asarray(im.resize((N, N), Image.BOX)) > 127
    e = (ndimage.distance_transform_edt(~F) - ndimage.distance_transform_edt(F)) / N; k = e < best; best[k] = e[k]; G[k] = min(hw, CRK_W); B[k] = np.minimum(B[k], r[k] / .5)
    nr = best < CRK_SPAN * 1.1; w = nr.astype(float); G = np.where(nr, ndimage.gaussian_filter(G * w, 5) / np.maximum(ndimage.gaussian_filter(w, 5), 1e-4), 0.); fd = np.clip(1.0 - (best - .25 * CRK_SPAN) / (.70 * CRK_SPAN), 0, 1); G = G * fd * fd * (3 - 2 * fd)      # 幅は縁の外で 0 へ（材は「距離 − 幅の足し」で読む = 外まで幅が残ると黒い塊になる）
    M = 512; im = Image.new("L", (M, M), 0); dr = ImageDraw.Draw(im); px = lambda x, y: ((x + .5) * M, (y + .5) * M)
    for q in S:
        dr.line([px(q[0], q[1]), px(q[2], q[3])], fill=255, width=2)
    for x, y, an in tips:
        dr.line([px(x, y), px(x + math.cos(an) * .8, y + math.sin(an) * .8)], fill=255, width=2)
    lab, n = ndimage.label(np.asarray(im) == 0); rg = np.random.default_rng(seed + 5); H = np.zeros((M, M)); C = np.zeros((M, M)); am = (np.arange(M) + .5) / M - .5; Xm, Ym = np.meshgrid(am, am); sg = 1
    for k in range(1, n + 1):
        W = lab == k
        if W.sum() < 60:
            continue
        inn = W & (np.hypot(Xm, Ym) < .42); cx, cy = (Xm[inn].mean(), Ym[inn].mean()) if inn.any() else (0, 0); an = math.atan2(cy, cx) + rg.normal(0, .5); sg = -sg; tilt = sg * rg.uniform(.35, .62); v = tilt * .6 + np.clip(((Xm - cx) * math.cos(an) + (Ym - cy) * math.sin(an)) * 2.0 * np.sign(tilt), -.35, .35); H[W] = v[W]; C[W] = 1
    for _ in range(6):      # 区切りの線の上は、まわりの面の値で埋める
        S0 = np.zeros((M, M)); S1 = np.zeros((M, M))
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            S0 += np.roll(H * C, d, (0, 1)); S1 += np.roll(C, d, (0, 1))
        k = (C == 0) & (S1 > 0); H[k] = S0[k] / S1[k]; C[k] = 1
    H = np.asarray(Image.fromarray(H.astype(np.float32), "F").resize((N, N), Image.BILINEAR), float) * np.clip((.42 - r) / .16, 0, 1)
    j = .0008 * norm(fftn(N, .9, seed + 9, lo=12, hi=220)) * 2 - .0008; best = best + j      # 縁の細かい欠け
    out.note("割れ目の線", len(S)); out.note("割れた面", n); return [out.tex("X6Crk", np.dstack([np.clip(.5 - best / (2 * CRK_SPAN), 0, 1), np.clip(G / CRK_W, 0, 1), np.clip(B, 0, 1), np.clip(.5 + .5 * H, 0, 1)]))]


# ════ 網の部品 ════
class B:
    """帯と板の束。UV0 = (長さ 0〜1, 幅 0〜1) / UV1 = (番号, 乱数) / UV2 = (種類, 乱数) / UV3 = (乱数, 乱数)。形は全部 材の押し出しが決める（仮の場所を散らす）"""

    def __init__(s, seed):
        s.V = []; s.T = []; s.r = random.Random(seed)

    def strip(s, kind, k, ns, nw, n=1, box=(200., 200., 100.)):
        b = len(s.V); q = [quant(s.r.random()) for _ in range(4)]; a0 = 6.283 * k / max(n, 1)
        for i in range(ns + 1):
            for j in range(nw + 1):
                u = i / ns; a = a0 + 2.6 * u; s.V.append([box[0] * math.cos(a), box[1] * math.sin(a), box[2] * (u + .2 * j / nw), 0, 0, 1, u, j / nw, float(k), q[0], float(kind), q[1], q[2], q[3], 1, 1, 1, 1])
        for i in range(ns):
            for j in range(nw):
                p = b + i * (nw + 1) + j; w = p + nw + 1; s.T += [[p, w, w + 1], [p, w + 1, p + 1]]

    def done(s, out, nm):
        return out.mesh(nm, np.array(s.V, float), np.array(s.T, np.uint32), loose=True)


def g_arc(out):
    """構え: 種類 0 = 主の束（左右 × 3 本）/ 1 = 絡む細い糸（左右 × 8）/ 2 = 丸い火花 30 / 3 = 薄いにじみ（左右 1 枚ずつ）。左右 = 番号の偶奇"""
    b = B(71)
    for k in range(2):
        b.strip(3, k, 40, 6, 2)
    for k in range(6):
        b.strip(0, k, 84, 8, 6)
    for k in range(16):
        b.strip(1, k, 48, 2, 16)
    for k in range(30):
        b.strip(2, k, 1, 1, 30)
    return [b.done(out, "X6Arc")]


def g_lens(out):
    """砲口のレンズ: 種類 3 = 円い板（背景を曲げる・芯のにじみ。輪郭の線は描かない）/ 0 = 奥行きの違う切れ切れの三日月 3 / 1 = 左右の弧の先から芯へ吸い込まれる糸 14（左右 7 本ずつ）"""
    b = B(72); b.strip(3, 0, 64, 10, 1)
    for k in range(14):
        b.strip(1, k, 34, 2, 14)
    for k in range(3):
        b.strip(0, k, 72, 2, 3)
    return [b.done(out, "X6Lens")]


def g_hit(out):
    """破甲: 種類 0 = 当たった瞬間の芯の光 / 1 = 丸い火花 46 / 2 = 薄い霧 10 / 4 = 船体の後ろから漏れる光（終わりまで）"""
    b = B(73)
    b.strip(4, 0, 4, 4, 1)
    for k in range(10):
        b.strip(2, k, 4, 4, 10)
    b.strip(0, 0, 4, 4, 1)
    for k in range(46):
        b.strip(1, k, 3, 1, 46)
    return [b.done(out, "X6Hit")]


def g_ring(out, NS=128):
    """圧の壁の入れ物 = 輪の箱（断面 = 四角）。UV0 = (角 0〜1, 断面の角の番号) / UV1 = (外 1・内 0, 上 1・下 0)。中は材が歩いて濃さを足す"""
    V = []; T = []; C = ((0, 0), (1, 0), (1, 1), (0, 1))
    for i in range(NS + 1):
        a = 2 * math.pi * i / NS
        for j, (o, h) in enumerate(C):
            r = 300 + 120 * o; V.append([r * math.cos(a), r * math.sin(a), 120 * h, math.cos(a), math.sin(a), 0, i / NS, j / 3, o, h, 0, 0, 0, 0, 1, 1, 1, 1])
    for i in range(NS):
        for j in range(4):
            p, q = i * 4 + j, i * 4 + (j + 1) % 4; T += [[p, p + 4, q + 4], [p, q + 4, q]]
    return [out.mesh("X6Ring", np.array(V, float), np.array(T, np.uint32))]


def g_dust(out):
    """圧の壁の副: 種類 1 = 丸い火花 70 / 3 = 上へちぎれる霧 44（低い土ぼこりと、中心へ引かれる流れは床の材 X6WFloor が描く）"""
    b = B(74)
    for k in range(44):
        b.strip(3, k, 2, 2, 44)
    for k in range(70):
        b.strip(1, k, 6, 1, 70)      # 放つ前は、同じ板を渦の道に沿って曲げて「吸い込まれる光の筋」に使う = 6 つに割る
    return [b.done(out, "X6Dust")]


def g_cap(out):
    """制圧 2 倍: 種類 0 = 足元を速く回る短い弧の胴 2 / 3 = 弧に絡んで真ん中で交差する細い糸 5 × 2 / 1 = 弧の後ろかららせんに巻き上がる細い糸 4 × 2 と、昇る薄い幕 1 × 2 / 2 = 小さい光の粒 22"""
    b = B(75)
    for k in range(2):
        b.strip(0, k, 60, 6, 2)
    for k in range(10):
        b.strip(3, k, 48, 2, 10)
    for k in range(10):
        b.strip(1, k, 40, 6 if k % 5 == 4 else 1, 10)      # 5 本ごとの最後の 1 枚 = 昇る薄い幕（曲がるので縦も割る）
    for k in range(22):
        b.strip(2, k, 1, 1, 22)
    return [b.done(out, "X6Cap")]


def g_pad(out):
    """加速パネルの薄い発進装置 6 × 6 m（X = 進む向き・cm・床から 8.8 cm まで。盤面の白い線 = 床 +4 cm がガラスの上へ突き抜けないよう、縁の裾のほかを ZU だけ上げる）= 面取りした金属の枠（断面 8 点・角は斜めに落とす）+ 光の溝 + 四隅の留め + 小さい灯り + ガラスの面。
    UV0 = (辺に沿う長さ m, 枠の断面の位置 0〜1) / UV1 = (x ÷ 300, y ÷ 300) = 開く前の場所 / UV2 = (種類 0 枠・1 ガラス・2 光の溝・3 灯り・4 留め・5 留めの輪の光, 外の縁からの幅 cm) / UV3 = (辺の番号, 乱数)
    開く動き（材の押し出し）が正しく曲がるよう、|x| か |y| = 250 の所に必ず頂点を置く"""
    V = []; T = []; BR = 250.0; ZU = 3.2

    def face(P, uv, kd, w, k=0, rd=0.0):
        """平らな多角形（扇）。P = 場所の並び・uv = 場所ごとの UV0。面の向きは面ごと（上か外を向く）"""
        P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-9:
            n = np.cross(P[2] - P[0], P[3] - P[0])
        n /= max(np.linalg.norm(n), 1e-9); fl = n[2] < -1e-6 or (abs(n[2]) <= 1e-6 and n[:2] @ P[:, :2].mean(0) < 0)
        if fl:
            n = -n
        b = len(V); c = n * .5 + .5
        for p, q, ww in zip(P, uv, w if hasattr(w, "__len__") else [w] * len(P)):
            V.append([p[0], p[1], p[2], n[0], n[1], n[2], q[0], q[1], p[0] / 300., p[1] / 300., float(kd), ww, float(k), rd, c[0], c[1], c[2], 1.])
        for i in range(1, len(P) - 1):
            t = [b, b + i, b + i + 1]; T.append(t if fl else [t[0], t[2], t[1]])      # 表 = 描く側（ゲームの網の決まり = 右ねじの逆）

    def loop(w, z, cut):
        """外の縁から w 入った、角を cut 落とした四角の輪（辺ごとに ±250 の所にも点）→ 場所と、辺に沿う長さ"""
        a = 300.0 - w; c = max(cut, 0.0); P = [(a, -a + c), (a, -BR), (a, BR), (a, a - c), (a - c, a), (BR, a), (-BR, a), (-a + c, a), (-a, a - c), (-a, BR), (-a, -BR), (-a, -a + c), (-a + c, -a), (-BR, -a), (BR, -a), (a - c, -a)]; return [(x, y, z) for x, y in P]
    prof = [(w, z + (ZU if w else 0)) for w, z in [(0, .2), (6.5, 4.4), (12.5, 4.4), (14.0, 3.0), (18.0, 3.0), (19.5, 4.4), (29.0, 4.4), (36.5, 1.3)]]; kinds = [0, 0, 0, 2, 0, 0, 0]
    for m in range(len(prof) - 1):
        (w0, z0), (w1, z1) = prof[m], prof[m + 1]; A, D = loop(w0, z0, 34 - .586 * w0), loop(w1, z1, 34 - .586 * w1); n = len(A)
        for i in range(n):
            j = (i + 1) % n; sd = (i // 4) % 4; ax = 1 if sd % 2 == 0 else 0; g = lambda p: p[ax] / 100.
            face([A[i], A[j], D[j], D[i]], [(g(A[i]), m / 7.), (g(A[j]), m / 7.), (g(D[j]), (m + 1) / 7.), (g(D[i]), (m + 1) / 7.)], kinds[m], [w0, w0, w1, w1], sd)
    gs = [-263.5, -BR, -225., -150., -50., 50., 150., 225., BR, 263.5]      # ガラス（±225 = 流れの動きの記録を、前後の端 38 cm でなだらかに 0 へ落とすための頂点。急に切れると、隣の小さい灯りが残像の処理で欠ける）
    for i in range(9):
        for j in range(9):
            face([(gs[i], gs[j], 1.3 + ZU), (gs[i + 1], gs[j], 1.3 + ZU), (gs[i + 1], gs[j + 1], 1.3 + ZU), (gs[i], gs[j + 1], 1.3 + ZU)], [(gs[i] / 100, gs[j] / 100), (gs[i + 1] / 100, gs[j] / 100), (gs[i + 1] / 100, gs[j + 1] / 100), (gs[i] / 100, gs[j + 1] / 100)], 1, 40.)
    for c in range(4):      # 四隅の留め（八角の台 + 光の輪 + 真ん中の低い台）
        cx, cy = (1 if c & 1 else -1) * 272., (1 if c & 2 else -1) * 272.
        def ring(r0, z0, r1, z1, kd, m=16, ph=.0):
            for i in range(m):
                a0, a1 = 2 * math.pi * (i + ph) / m, 2 * math.pi * (i + 1 + ph) / m; q = lambda r, a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z + (ZU if z > .5 else 0)); face([q(r0, a0, z0), q(r0, a1, z0), q(r1, a1, z1), q(r1, a0, z1)], [(a0, r0 / 40), (a1, r0 / 40), (a1, r1 / 40), (a0, r1 / 40)], kd, [r0, r0, r1, r1], c)
        ring(29.8, .3, 25.6, 5.6, 4, 8, .5); ring(25.6, 5.6, 18.4, 5.6, 4, 8, .5); ring(19.8, 5.62, 16.8, 5.2, 4, 16); ring(16.8, 5.2, 14.0, 5.2, 5, 24); ring(14.0, 5.2, 12.3, 5.7, 4, 24); face([(cx + 12.3 * math.cos(2 * math.pi * i / 12), cy + 12.3 * math.sin(2 * math.pi * i / 12), 5.7 + ZU) for i in range(12)], [(.5 + .3 * math.cos(2 * math.pi * i / 12), .5 + .3 * math.sin(2 * math.pi * i / 12)) for i in range(12)], 4, 10., c)
    for e in range(2):      # 前後の辺の小さい灯り（2 つずつ）: 少し沈んだ四角 + ふち
        for u in (-205., 205.):
            x = (1 if e else -1) * 275.8
            for hx, hy, z in ((4.6, 15.0, 4.55 + ZU), (3.0, 13.2, 4.75 + ZU)):      # どちらも種類 3。台は UV が 0〜1 の外 = 灯りの照りだけが乗る
                qx, qy = .5 * hx / 3.0, .5 * hy / 13.2; face([(x - hx, u - hy, z), (x + hx, u - hy, z), (x + hx, u + hy, z), (x - hx, u + hy, z)], [(.5 - qx, .5 - qy), (.5 + qx, .5 - qy), (.5 + qx, .5 + qy), (.5 - qx, .5 + qy)], 3, 24., e)
    for sd in range(4):      # 枠の留めねじ
        for u in (-215., -120., -30., 60., 150., 235.):
            w = 275.8; p = [(w, u), (-u, w), (-w, -u), (u, -w)][sd]
            if sd % 2 == 0 and abs(abs(u) - 205) < 32:
                continue
            face([(p[0] + 1.9 * math.cos(math.pi * i / 3), p[1] + 1.9 * math.sin(math.pi * i / 3), 4.75 + ZU) for i in range(6)], [(.5, .5)] * 6, 4, 24., sd, .5)
    return [out.mesh("X6Pad", np.array(V, float), np.array(T, np.uint32))]


def g_padfx(out):
    """加速パネルの光: 種類 0 = 長い辺の低い光の膜 2 / 1 = 四隅の光の柱 4 / 2 = 柱の中を昇る光の粒 28 / 3 = 踏んだ時に機体の後ろへ残る尾 2（同じ網を機体の側でも使う）"""
    b = B(77)
    for k in range(2):
        b.strip(0, k, 40, 8, 2)
    for k in range(4):
        b.strip(1, k, 20, 10, 4)
    for k in range(28):
        b.strip(2, k, 1, 1, 28)
    return [b.done(out, "X6PadFx")]


def g_tail(out):
    """加速中の尾: 種類 0 = 翼の端の光の帯 2 / 1 = 翼の後ろの縁から出る細い糸 12 / 2 = 空気の揺れの帯 1 / 3 = 踏んだ瞬間に画面の外寄りを流れる細い線 10（自機だけ）/ 4 = 推進口からの噴き 2（口が 1 つの機体は 1 本）/ 5 = 推進口の中の光 2"""
    b = B(78)
    b.strip(2, 0, 24, 8, 1)
    for k in range(2):
        b.strip(0, k, 48, 6, 2)
    for k in range(12):
        b.strip(1, k, 40, 1, 12)
    for k in range(10):
        b.strip(3, k, 4, 2, 10)
    for k in range(2):
        b.strip(4, k, 28, 6, 2)
    for k in range(2):
        b.strip(5, k, 2, 2, 2)
    return [b.done(out, "X6Tail")]


TOOLS = (fftn, flat, norm, smo, lic, quant, B)
def hull_files():
    import x5_build as XB
    return [XB.AIP % n for n, _, _ in XB.HULLS]


def g_hull(out):
    """船体の全面の膜 X6Hull_0〜4（機体の元の glb から = 描かれる機体の面とぴったり同じ形）。位置 = 資産の座標・UV0 = (x, y)・UV1.x = z（ゲームの cm = 資産 × 倍率）・法線と色 = なめらかな法線（押し出しの向き）。面の向きは材が画素で求める
    前の回の失敗 = 粗い写しの面に描くと、本物の面の内に沈んで白い染みになった"""
    import x5_build as XB
    r = []
    for k, (n, sc, _) in enumerate(XB.HULLS):
        V, T, N = XB.glb_mesh(XB.AIP % n); u, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True); T = inv.reshape(-1)[T]; A = np.cross(u[T[:, 1]] - u[T[:, 0]], u[T[:, 2]] - u[T[:, 0]]); ln = np.linalg.norm(A, axis=1); ok = ln > 2e-3; T = T[ok]; A = A[ok]; sg = np.sign((A * N[ok]).sum(1)); A = A * sg[:, None]
        S = np.zeros_like(u)
        for c in range(3):
            np.add.at(S, T[:, c], A)
        S /= np.maximum(np.linalg.norm(S, axis=1), 1e-9)[:, None]; F = np.zeros((len(u), 18), np.float32); F[:, 0:3] = u; F[:, 3:6] = S; F[:, 6:8] = u[:, :2] * sc; F[:, 8] = u[:, 2] * sc; F[:, 14:17] = S * .5 + .5; F[:, 17] = 1.; T = np.where(sg[:, None] > 0, T[:, [0, 2, 1]], T); r.append(out.mesh("X6Hull_%d" % k, F, T)); out.note("X6Hull_%d" % k, "%s 三角 %d（捨てた %d）" % (n, len(T), int((~ok).sum())))
    return r


GROUPS = dict(wsp=(g_wsp, ["T:X6Wsp"], ()), mst=(g_mst, ["T:X6Mst"], (lic,)), veil=(g_veil, ["T:X6Veil"], (lic,)), flo=(g_flo, ["T:X6Flo"], ()), crk=(g_crk, ["T:X6Crk"], (crack_segs,)), arc=(g_arc, ["X6Arc"], ()), lens=(g_lens, ["X6Lens"], ()), hit=(g_hit, ["X6Hit"], ()), ring=(g_ring, ["X6Ring"], ()), dust=(g_dust, ["X6Dust"], ()), cap=(g_cap, ["X6Cap"], ()), pad=(g_pad, ["X6Pad"], ()), padfx=(g_padfx, ["X6PadFx"], ()), tail=(g_tail, ["X6Tail"], ()), hull=(g_hull, ["X6Hull_%d" % k for k in range(5)], (), hull_files))


# ════ 出す・確かめる ════
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


class Out:
    def __init__(s, d):
        s.d = d; s.st = {}

    def note(s, k, v):
        s.st[k] = v

    def tex(s, nm, a):
        from PIL import Image
        p = "%s/T_X2_%s.png" % (s.d, nm); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(p); return ("T:" + nm, os.path.basename(p), sha(p), "%d×%d" % (a.shape[1], a.shape[0]))

    def mesh(s, nm, V, T, loose=False):
        """🔴 面積 0 の三角は UE の網作りが捨てる。loose = 形を材の押し出しが決める網 = 仮の場所を散らして面積を持たせる"""
        V = np.array(V, np.float32).reshape(-1, 18); T = np.array(T, np.uint32).reshape(-1)
        if not np.isfinite(V).all() or T.max() >= len(V):
            raise SystemExit("🔴 %s: 数でない値か、範囲の外の番号" % nm)

        def zero():
            P = V[T.reshape(-1, 3), :3].astype(np.float64); return np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) <= 1e-3
        z = int(zero().sum())
        if loose and z:
            i = np.unique(T.reshape(-1, 3)[zero()]); V[i, :3] += np.random.default_rng(3).uniform(-18, 18, (len(i), 3)).astype(np.float32)
        if zero().any():
            raise SystemExit("🔴 %s: 面積 0 の三角が %d" % (nm, int(zero().sum())))
        c = np.clip(V[:, 14:17], 0, 1); V[:, 14:17] = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        V.tofile("%s/%s.f32" % (s.d, nm)); T.astype(np.int32).tofile("%s/%s.i32" % (s.d, nm)); h = hashlib.sha256(V.tobytes() + T.astype(np.int32).tobytes()).hexdigest(); return (nm, nm + ".f32", h, "頂点 %d・三角 %d" % (len(V), len(T) // 3))


def key_of(g):
    h = hashlib.sha256()
    for f in TOOLS + (Out.tex, Out.mesh, GROUPS[g][0]) + GROUPS[g][2]:
        h.update(inspect.getsource(f).encode("utf-8"))
    for p in (GROUPS[g][3]() if len(GROUPS[g]) > 3 else ()):      # 読む元の物（glb）も鍵に入れる
        h.update(sha(p).encode())
    h.update(repr((CRK_SPAN, CRK_W)).encode()); h.update(g.encode()); return h.hexdigest()


def verify(d, r):
    """出した物そのものを読み直して、帳面の sha と比べる"""
    for nm, fn, h, _ in r["out"]:
        p = "%s/%s" % (d, fn)
        if not os.path.exists(p):
            return "無い: " + fn
        if nm[:2] == "T:":
            g = sha(p)
        else:
            q = "%s/%s.i32" % (d, nm)
            if not os.path.exists(q):
                return "無い: " + nm + ".i32"
            g = hashlib.sha256(open(p, "rb").read() + open(q, "rb").read()).hexdigest()
        if g != h:
            return "中身が違う: " + fn
    return ""


def work(a):
    g, d = a; t = time.time(); o = Out(d); r = GROUPS[g][0](o)
    if [x[0] for x in r] != GROUPS[g][1]:
        raise SystemExit("🔴 %s: 出した物の一覧が表と違う %s" % (g, [x[0] for x in r]))
    return g, dict(key=key_of(g), out=[list(x) for x in r], stat=o.st, sec=round(time.time() - t, 1))


def build(d, want=None, force=False):
    os.makedirs(d, exist_ok=True); mf = d + "/x6_manifest.json"; man = json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else {}; todo = []; names = set(want or [])
    for g in [g for g in man if g not in GROUPS]:
        print("帳面から外す %s（表に無い組）" % g); del man[g]
    for g, q in GROUPS.items():
        outs = q[1]
        if names and not (g in names or names & {x.split(":")[-1] for x in outs}):
            continue
        why = "--force" if force else ("帳面に無い" if g not in man else ("鍵が違う（元が変わった）" if man[g]["key"] != key_of(g) else verify(d, man[g])))
        if why:
            print("作る %-6s（%s）" % (g, why)); todo.append(g)
        else:
            print("省く %-6s（鍵が同じ・出した物 %d 個の中身も帳面と同じ）" % (g, len(man[g]["out"])))
    if todo:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=min(len(todo), 6)) as ex:
            for g, r in ex.map(work, [(g, d) for g in todo]):
                man[g] = r; print("%-6s %5.1f 秒 ｜ %s %s" % (g, r["sec"], " / ".join("%s %s" % (x[0], x[3]) for x in r["out"]), r["stat"] or ""))
    json.dump(man, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = [(g, verify(d, man[g])) for g in man if verify(d, man[g])]
    if bad:
        print("🔴 出した物が帳面と合わない:", bad); return 1
    print("✅ X6 の網と絵: 作った %d 組・全部で %d 組" % (len(todo), len(man))); return 0


def load_mesh(d, nm):
    return np.fromfile("%s/%s.f32" % (d, nm), np.float32).reshape(-1, 18), np.fromfile("%s/%s.i32" % (d, nm), np.int32)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        raise SystemExit(__doc__)
    if "--check" in sys.argv:
        m = json.load(open(a[0] + "/x6_manifest.json", encoding="utf-8")); b = [(g, verify(a[0], m[g])) for g in m if verify(a[0], m[g])]; k = [g for g in m if g not in GROUPS or m[g]["key"] != key_of(g)] + [g for g in GROUPS if g not in m]; print("🔴 %s" % b if b else "✅ %d 組とも帳面と同じ" % len(m), "・元が変わった組 %s" % k if k else ""); raise SystemExit(1 if b or k else 0)
    raise SystemExit(build(a[0], a[1].split(",") if len(a) > 1 else None, "--force" in sys.argv))
