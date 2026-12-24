# -*- coding: utf-8 -*-
"""x5_build — VFX の磨き込み（docs/96 §6.16・RI1）の網と絵を作る。numpy と scipy だけ・UE の外で走る

使い方:  py -3 -X utf8 tools/vfx/x5_build.py <出す場所> [名前,名前…] [--force] [--check]
出す物:  <出す場所>/T_X2_<名>.png（絵 7 枚）・<名>.f32 / <名>.i32（網 = 頂点 18 個の数と三角の番号）・spk.npz（杭の面の式）・x5_manifest.json
UE の側:  30_build_cc_vfx2.py が読む（材の式 = x5_shaders.py）

省略（docs/52 の 3 つの条件）: ① 鍵 = このファイル + x2_meshes.py + wall_crest.py の中身の sha256 + 組の名前（時刻や在る無しでは決めない）
② 省いた後に、出した物そのものの sha256 を帳面と突き合わせる ③ 省いた組は必ず 1 行出す。--force = 全部作り直す
頂点 18 個 = 位置 3・法線 3・UV0〜UV3（2 つずつ）・色 4。色は「画素で読みたい値」を書いておき、出す時に sRGB → 線形にする（UE は頂点の色を sRGB に直して 8 bit で持つ）
"""
import hashlib
import json
import math
import os
import random
import runpy
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
VFX = HERE if os.path.exists(HERE + "/x2_meshes.py") else "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx"
FIELD_CM = 1400.0      # 場の半径（docs/100 §12.3 = 14 m）
FILM_K = .40            # 床の膜の起伏の倍率（板氷が主 = 膜は低く）
MAC_HALF = 1440.0      # 場ぜんたいの下書きの半分の長さ（絵 1 枚 = 28.8 m）


# ════ 小さい道具 ════
def blur_box(a, r):
    """継ぎ目をまたぐ箱ぼかし 3 回"""
    for _ in range(3):
        for ax in (0, 1):
            k = 2 * r + 1
            c = np.cumsum(np.concatenate([np.take(a, range(-r - 1, 0), axis=ax), a, np.take(a, range(0, r), axis=ax)], axis=ax), axis=ax, dtype=np.float64)
            a = ((np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k).astype(np.float32)
    return a


def noise2(x, y, seed):
    g = np.random.default_rng(seed).random((256, 256)).astype(np.float32)
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)

    def a(i, j):
        return g[np.mod(j, 256), np.mod(i, 256)]
    return (a(xi, yi) * (1 - fx) + a(xi + 1, yi) * fx) * (1 - fy) + (a(xi, yi + 1) * (1 - fx) + a(xi + 1, yi + 1) * fx) * fy


def fbm2(x, y, o, seed):
    s = 0; a = .5; w = 0
    for i in range(o):
        s = s + a * noise2(x * 2 ** i + 17.3 * i, y * 2 ** i + 9.1 * i, seed + i); w += a; a *= .5
    return s / w


def nz1(x, seed):
    g = np.random.default_rng(seed).random(512); i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return g[i % 512] * (1 - f) + g[(i + 1) % 512] * f


def vn1(t, seed, n):
    """角度の向きに繰り返す 1 次の雑音（n = 1 周の山の数）"""
    g = np.random.default_rng(seed).random(n); x = (t / (2 * math.pi)) % 1.0 * n; i = int(x) % n; f = x - int(x); f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[(i + 1) % n] * f


def n3(v):
    v = np.array(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


# ════ 絵 1: 砕けた氷の細かい粒（継ぎ目なし・1 枚 = 2.4 m）════
def pile(N, S, seed, counts, sink):
    """多面体（面の式の集まり）を何千個も積んで、上から見た高さ・面の向き・番号・境・厚みを焼く"""
    rng = np.random.default_rng(seed); px = S / N
    Z = lambda v=0.0: np.full((N, N), v, np.float32)
    H, NX, NY, NZ, ID, ED, SZ, FC = Z(), Z(), Z(), Z(1.0), Z(), Z(1.0), Z(), Z()
    for cnt, r0, r1, flat in counts:
        for _ in range(cnt):
            r = r0 * (r1 / r0) ** (rng.random() ** 1.6); K = rng.integers(9, 15) if r > .03 else 7
            n = rng.normal(size=(K, 3)); n /= np.linalg.norm(n, axis=1, keepdims=True)
            n[0] = np.array([rng.normal() * .35, rng.normal() * .35, 1.0]); n[0] /= np.linalg.norm(n[0])
            sc = np.array([1.0, rng.uniform(.55, 1.0), rng.uniform(.45, 1.0) * flat]); an = rng.uniform(0, 2 * np.pi); ca, sa = np.cos(an), np.sin(an)
            R = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.0]]); n = (n / sc) @ R.T; ln = np.linalg.norm(n, axis=1, keepdims=True); n = n / ln
            d = (r * rng.uniform(.62, 1.0, size=K) / ln[:, 0]).astype(np.float32); cx, cy = rng.random(2) * S; cz = r * (rng.uniform(.1, 1.0) - sink)
            w = int(np.ceil(r * 1.75 / px)) + 1; ix = int(cx / px); iy = int(cy / px)
            gx = (np.arange(ix - w, ix + w + 1) + .5) * px - cx; gy = (np.arange(iy - w, iy + w + 1) + .5) * px - cy; X, Y = np.meshgrid(gx, gy)
            up = n[:, 2] > 1e-3; dn = n[:, 2] < -1e-3
            zu = np.stack([(d[k] - n[k, 0] * X - n[k, 1] * Y) / n[k, 2] for k in np.where(up)[0]])
            zl = np.max(np.stack([(d[k] - n[k, 0] * X - n[k, 1] * Y) / n[k, 2] for k in np.where(dn)[0]]), axis=0) if dn.any() else np.full_like(X, -9.0)
            o = np.sort(zu, axis=0); zt = o[0]; am = np.argmin(zu, axis=0); ok = zt > np.maximum(zl, -9.0); z = zt + cz
            JX, JY = np.meshgrid(np.mod(np.arange(ix - w, ix + w + 1), N), np.mod(np.arange(iy - w, iy + w + 1), N)); m = ok & (z > H[JY, JX]) & (z > 0)
            if not m.any():
                continue
            nn = n[np.where(up)[0]][am]; a, b = JY[m], JX[m]
            H[a, b] = z[m]; NX[a, b] = nn[..., 0][m]; NY[a, b] = nn[..., 1][m]; NZ[a, b] = nn[..., 2][m]; ID[a, b] = rng.random(); FC[a, b] = np.mod(am[m] * .381966 + rng.random(), 1.0)
            e2 = (o[1] - o[0]) if len(o) > 1 else np.full_like(o[0], 1.0); ED[a, b] = np.minimum(e2, zt - np.maximum(zl, -cz))[m] / r; SZ[a, b] = r
    return dict(H=H, NX=NX, NY=NY, NZ=NZ, ID=ID, ED=ED, SZ=SZ, FC=FC)


def g_slush(out):
    """X5SlA = (高さ, 法線 x, 法線 y, 粒の番号) / X5SlB = (くぼみの暗さ, 縁の照り, 面の乱数, 粒の大きさ)"""
    P = pile(1024, 2.4, 11, ((40, .050, .085, .8), (420, .026, .055, .85), (2600, .012, .028, .9), (15000, .005, .013, 1.0)), .42); H = P["H"]; ao = np.ones_like(H)
    for r, k, w in ((3, 60., .45), (8, 34., .55), (22, 20., .6)):
        ao *= 1 - w * np.clip((blur_box(H, r) - H) * k, 0, 1)
    return [out.tex("X5SlA", np.stack([np.clip(H / .085, 0, 1), P["NX"] * .5 + .5, P["NY"] * .5 + .5, P["ID"]], -1)),
            out.tex("X5SlB", np.stack([ao, np.exp(-P["ED"] * 9.), P["FC"], np.clip(P["SZ"] / .06, 0, 1)], -1))]


# ════ 絵 2: 氷の中の割れ目（継ぎ目なし 7.2 m・中心の星形 9 m）════
def crack_tex(ctr):
    """R = 割れ目の芯 / G = 割れ目の面（片側へほどける白い膜）/ B = 気泡と細い傷 / A = 板ごとの深さ。長い割れ目が先に走り、短い割れ目がそれに突き当たって止まる（蜂の巣にしない）"""
    from scipy.ndimage import distance_transform_edt, gaussian_filter, label
    S = 900.0 if ctr else 720.0; N = 2048; PX = S / N; r = np.random.default_rng(17 if ctr else 41); G = 360; occ = np.full((G, G), -1, np.int32); gc = S / G; cracks = []

    def run(x, y, a, L, lev, stop, own):
        k = len(cracks); P = [(x, y)]; h = a; kink = r.uniform(60, 160); d = 0.0; cv = r.normal(0, .0012)
        while d < L:
            h += cv * 3 + r.normal(0, .035 if lev < 2 else .07); kink -= 3
            if kink < 0:
                h += r.choice([-1, 1]) * r.uniform(.10, .38); kink = r.uniform(50, 170); cv = r.normal(0, .0012)
            x, y = x + 3 * math.cos(h), y + 3 * math.sin(h); d += 3; P.append((x, y)); i, j = int((x % S) / gc) % G, int((y % S) / gc) % G; o = occ[j, i]
            if d > 9 and o >= 0 and o != k and o != own and r.random() < stop:
                break
        if d < (120 if lev == 0 else 24):
            return None
        for (x, y) in P:
            occ[int((y % S) / gc) % G, int((x % S) / gc) % G] = k
        cracks.append(dict(P=np.array(P), lev=lev, L=d, side=r.choice([-1, 1]), D=r.uniform(*((34, 78) if lev == 0 else ((16, 46) if lev == 1 else (0, 5)))), w=r.uniform(*((1.5, 2.6) if lev == 0 else ((.8, 1.4) if lev == 1 else (.35, .6))))))
        return k
    if ctr:
        H = S / 2; m = 9
        for q in range(m):
            a = 2 * math.pi * (q + r.uniform(-.28, .28)) / m; run(H + 16 * math.cos(a), H + 16 * math.sin(a), a, r.uniform(190, 415), 0, 0.0, -1)
        for R0, cnt in ((58, 5), (128, 6), (225, 6), (330, 4)):              # 同心の弧: 放射の割れ目の間を渡る・全周はつながない
            for q in range(cnt):
                a0 = r.uniform(0, 6.283); L = R0 * r.uniform(.45, 1.0); n = int(L / 3); P = []; R = R0 * r.uniform(.86, 1.14); dr = r.normal(0, .10)
                for i in range(n):
                    a = a0 + i * 3 / R0; R += dr + r.normal(0, .35); P.append((H + R * math.cos(a), H + R * math.sin(a)))
                if n > 8:
                    cracks.append(dict(P=np.array(P), lev=1, L=L, side=r.choice([-1, 1]), D=r.uniform(16, 44), w=r.uniform(.8, 1.5)))
    else:
        for q in range(6):
            run(r.uniform(0, S), r.uniform(0, S), q * math.pi / 6 * r.choice([1, -1]) + r.normal(0, .35), r.uniform(520, 1000), 0, .35, -1)
    n0 = len(cracks)
    for q in range(30 if ctr else 26):
        ci = r.integers(0, n0); c = cracks[ci]; m = r.integers(3, len(c["P"]) - 3); p = c["P"][m]; dv = c["P"][m + 1] - c["P"][m - 1]; a = math.atan2(dv[1], dv[0]) + r.choice([-1, 1]) * r.uniform(.85, 1.6)
        run(p[0], p[1], a, r.uniform(90, 330), 1, .85, ci)
    n1 = len(cracks)
    for q in range(70):
        ci = r.integers(0, n1); c = cracks[ci]; m = r.integers(3, len(c["P"]) - 3); p = c["P"][m]; dv = c["P"][m + 1] - c["P"][m - 1]; a = math.atan2(dv[1], dv[0]) + r.choice([-1, 1]) * r.uniform(.4, 1.3)
        run(p[0], p[1], a, r.uniform(24, 110), 2, .9, ci)
    core, sheet, wall, hair = (np.zeros((N, N), np.float32) for _ in range(4))

    def splat(T, x, y, w):
        u, v = (x % S) / PX - .5, (y % S) / PX - .5; i, j = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i, v - j
        for di, dj, ww in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)), (0, 1, (1 - fu) * fv), (1, 1, fu * fv)):
            np.add.at(T, ((j + dj) % N, (i + di) % N), w * ww)
    for k, c in enumerate(cracks):
        P = c["P"]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); q = np.arange(0, s[-1], PX * .45); x, y = np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])
        x = x + (nz1(q / 5.5, k) - .5) * 1.6; y = y + (nz1(q / 5.5, k + 999) - .5) * 1.6; tx, ty = np.gradient(x), np.gradient(y); l = np.hypot(tx, ty) + 1e-9; nx, ny = -ty / l, tx / l
        tp = np.clip(np.minimum(q, s[-1] - q) / (s[-1] * .30), 0, 1) ** .6; wd = c["w"] * (.35 + .65 * tp) * (.45 + 1.0 * nz1(q / 21., k + 77)); am = np.clip(nz1(q / 60., k + 5) * 1.7 - .30, .10, 1)
        T = core if c["lev"] < 2 else hair; nw = max(int(c["w"] / PX) + 1, 2)
        for o in np.linspace(-1, 1, nw * 2 + 1):
            splat(T, x + nx * o * wd * .5, y + ny * o * wd * .5, (1 - abs(o)) ** .7 * am * (.9 if c["lev"] < 2 else .6))
        if c["lev"] < 2:
            splat(wall, x, y, np.ones_like(x))
        if c["D"] > 1:                                                    # 片側へほどける膜 = 細い筋が、長さも濃さもむらで伸びる
            for rep in range(3 if c["lev"] == 0 else 2):
                tl = c["D"] * (.25 + .95 * nz1(q / 17., k + 31 + rep) * nz1(q / 2.2, k + 63 + rep)) * tp; al = (.25 + .75 * nz1(q / 34., k + 90 + rep)) * am; tilt = r.uniform(-.5, .5)
                dx, dy = c["side"] * nx + tilt * tx / l, c["side"] * ny + tilt * ty / l
                for u in np.linspace(0, 1, 110):
                    splat(sheet, x + dx * tl * u, y + dy * tl * u, (1 - u) ** 1.6 * al * tl / 110 * .52)
    gw = lambda a, s_: gaussian_filter(a, s_, mode="wrap")
    core = np.clip(gw(core, .55) * .55, 0, 1); hair = np.clip(gw(hair, .5) * .5, 0, 1); sheet = 1 - np.exp(-(gw(sheet, 1.4) * .55 + gw(sheet, 7.) * .75) * 1.10)
    wm = gw(wall, 1.6) > .02; lb, n = label(~wm); par = list(range(n + 1))                                                   # 板 = 割れ目で区切られた所（継ぎ目をまたいで同じ番号）

    def fd(a):
        while par[a] != a:
            a = par[a]
        return a
    for i in range(N):
        for a, b in ((lb[i, 0], lb[i, -1]), (lb[0, i], lb[-1, i])):
            if a and b:
                par[fd(a)] = fd(b)
    tn = np.random.default_rng(9).random(n + 1); m = np.array([tn[fd(i)] for i in range(n + 1)], np.float32); m[0] = -1; pl = m[lb]; big = np.pad(pl, 40, mode="wrap")
    ix = distance_transform_edt(big < 0, return_distances=False, return_indices=True); pl = gw(big[ix[0], ix[1]][40:-40, 40:-40], .8)
    yy, xx = np.mgrid[-14:15, -14:15]; bub = np.zeros((N, N), np.float32)                                                   # 気泡 = 群れになって上がってくる白い粒
    for c in range(26):
        cx, cy, cr = r.uniform(0, S), r.uniform(0, S), r.uniform(12, 46)
        for q in range(int(r.uniform(7, 34))):
            a = r.uniform(0, 6.283); d = cr * r.random() ** .7; R = r.uniform(.30, 1.0) * (1.9 if r.random() < .12 else 1.0) / PX; x, y = (cx + d * math.cos(a)) / PX, (cy + d * math.sin(a)) / PX; fx, fy = x - int(x), y - int(y)
            e = np.hypot(xx - fx, yy - fy) / max(R, 1.0); b = np.clip((1 - e) * R + .5, 0, 1) * (.35 + .65 * np.clip(e, 0, 1) ** 3); J, I = (int(y) + yy) % N, (int(x) + xx) % N; bub[J, I] = np.maximum(bub[J, I], b * r.uniform(.4, 1.0))
    A = np.stack([core, sheet, np.clip(bub + hair * .8, 0, 1), pl], -1)
    return A.reshape(1024, 2, 1024, 2, 4).mean((1, 3))


def g_crack(out):
    return [out.tex("X5Crk", crack_tex(False))]


def g_ctr(out):
    return [out.tex("X5Ctr", crack_tex(True))]


def g_facet(out):
    """X5Fct = 壁の奥の面（継ぎ目なし・1 枚 = 5.6 m）: RG 面の傾き / B 稜線までの近さ / A 面の明るさ"""
    from scipy.spatial import Delaunay
    S = 560.; N = 1024; r = np.random.default_rng(5); P = []
    while len(P) < 34:
        p = r.uniform(0, S, 2)
        if all(np.hypot(*(np.abs(p - q) - S * (np.abs(p - q) > S / 2))) > 62 for q in P):
            P.append(p)
    P = np.array(P); Q = np.concatenate([P + np.array([i, j]) * S for i in (-1, 0, 1) for j in (-1, 0, 1)]); hid = np.tile(np.arange(len(P)), 9); dep = r.uniform(-1, 1, len(P)); D = Delaunay(Q)
    yy, xx = np.mgrid[0:N, 0:N]; pt = np.stack([(xx + .5) * S / N, (yy + .5) * S / N], -1).reshape(-1, 2); tr = D.simplices[D.find_simplex(pt)]; A, B, C = Q[tr[:, 0]], Q[tr[:, 1]], Q[tr[:, 2]]
    za, zb, zc = (dep[hid[tr[:, i]]] * 46 for i in range(3)); e1, e2 = B - A, C - A; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    gx = ((zb - za) * e2[:, 1] - (zc - za) * e1[:, 1]) / det; gy = ((zc - za) * e1[:, 0] - (zb - za) * e2[:, 0]) / det

    def dl(p, a, b):
        u = b - a
        return np.abs((p[:, 0] - a[:, 0]) * u[:, 1] - (p[:, 1] - a[:, 1]) * u[:, 0]) / np.hypot(u[:, 0], u[:, 1])
    d = np.minimum(np.minimum(dl(pt, A, B), dl(pt, B, C)), dl(pt, C, A)); key = np.sort(hid[tr], 1); rn = np.modf(np.abs(np.sin(key @ np.array([12.9898, 78.233, 37.719])) * 43758.5453))[0]
    im = np.stack([np.clip(.5 + gx * .42, 0, 1), np.clip(.5 + gy * .42, 0, 1), np.clip(np.exp(-d / 1.7) + .25 * np.exp(-d / 7.), 0, 1), rn], -1).reshape(N, N, 4)
    return [out.tex("X5Fct", im)]


# ════ 凸の多面体の道具（かけらと杭）════
def clip_poly(faces, n, d):
    """凸の多面体（面 = 点の並び）を n·x <= d で切る"""
    o = []; cap = []
    for f in faces:
        ds = [n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d for p in f]
        if max(ds) <= 1e-9:
            o.append(f); continue
        g = []; m = len(f)
        for i in range(m):
            a, b = f[i], f[(i + 1) % m]; da, db = ds[i], ds[(i + 1) % m]
            if da <= 0:
                g.append(a)
            if (da < 0 < db) or (db < 0 < da):
                t = da / (da - db); q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t); g.append(q); cap.append(q)
        if len(g) >= 3:
            o.append(g)
    if len(cap) >= 3:
        c = [sum(p[i] for p in cap) / len(cap) for i in range(3)]; u = (1, 0, 0) if abs(n[0]) < .8 else (0, 1, 0)
        t1 = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]); l = math.sqrt(sum(x * x for x in t1)); t1 = tuple(x / l for x in t1)
        t2 = (n[1] * t1[2] - n[2] * t1[1], n[2] * t1[0] - n[0] * t1[2], n[0] * t1[1] - n[1] * t1[0]); pts = []
        for p in cap:
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > 1e-10 for q in pts):
                pts.append(p)
        if len(pts) >= 3:
            pts.sort(key=lambda p: math.atan2(sum((p[i] - c[i]) * t2[i] for i in range(3)), sum((p[i] - c[i]) * t1[i] for i in range(3)))); o.append(pts)
    return o


def box(a, b, c):
    P = [(sx * a, sy * b, sz * c) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    return [[P[i] for i in f] for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]


def chunk(rng, r, ncut, asp):
    """割れた氷のかけら 1 個（中心 0・おおよその半径 r）"""
    f = box(r * asp[0], r * asp[1], r * asp[2])
    for _ in range(ncut):
        z = rng.uniform(-1, 1); a = rng.uniform(0, 2 * math.pi); s = math.sqrt(1 - z * z); n = (s * math.cos(a), s * math.sin(a), z)
        sup = max(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] for g in f for p in g); f2 = clip_poly(f, n, sup * rng.uniform(.42, .84))
        if len(f2) >= 4:
            f = f2
    return f


def wedge(rng, r, asp):
    """小さいかけら = 4〜5 面の楔"""
    n = 3 if rng.random() < .5 else 4; a0 = rng.uniform(0, 6.283); z0 = -r * asp[2]; ring = []
    for k in range(n):
        a = a0 + 2 * math.pi * (k + rng.uniform(-.25, .25)) / n; q = r * rng.uniform(.75, 1.1); ring.append((q * math.cos(a), q * asp[1] * math.sin(a), z0))
    b = rng.uniform(0, 6.283); lo = r * rng.uniform(.1, .7); h = r * asp[2] * rng.uniform(.9, 1.5); t1 = (lo * math.cos(b), lo * math.sin(b), h); F = [ring]
    if n == 4 and rng.random() < .6:
        t2 = (t1[0] + r * .45 * math.cos(b + 1.6), t1[1] + r * .45 * math.sin(b + 1.6), h * rng.uniform(.6, 1.0)); F += [[ring[0], ring[1], t1], [ring[1], ring[2], t2, t1], [ring[2], ring[3], t2], [ring[3], ring[0], t1, t2]]
    else:
        F += [[ring[k], ring[(k + 1) % n], t1] for k in range(n)]
    return F


def rot(yaw, tilt, tdir):
    cy, sy = math.cos(yaw), math.sin(yaw); Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.]]); ax = np.array([-math.sin(tdir), math.cos(tdir), 0.]); c, s = math.cos(tilt), math.sin(tilt); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return (np.eye(3) + s * K + (1 - c) * K @ K) @ Rz


class Buf:
    """かけらの網: 位置・平らな法線・UV0 かけらの中心 xy・UV1（中心 z, 乱数）・UV2（縁までの cm, 大きさ cm）・UV3（面の乱数, 種類 + 向き）・色 = 丸めた法線（0〜1）+ 1"""
    def __init__(s):
        s.v = []; s.t = []; s.n = 0

    def add(s, faces, M, pos, rnd, size, kind, fan, rng):
        P = [np.array(f) @ M.T + pos for f in faces]; keyn = {}; Ns = []
        for f in P:
            c = f.mean(0); nrm = np.zeros(3)
            for i in range(len(f)):
                nrm += np.cross(f[i] - c, f[(i + 1) % len(f)] - c)
            l = np.linalg.norm(nrm)
            if l < 1e-12:
                Ns.append(None); continue
            nrm /= l
            if (c - pos) @ nrm < 0:
                nrm = -nrm
            Ns.append(nrm)
            for p in f:
                keyn.setdefault(tuple(np.round(p, 4)), []).append(nrm)
        for f, nrm in zip(P, Ns):
            if nrm is None or f[:, 2].max() < 0.0:            # 床の下に埋もれた面は描かない
                continue
            c = f.mean(0); fr = rng.random(); m = len(f); sm = [np.sum(keyn[tuple(np.round(p, 4))], 0) for p in f]; sm = [q / max(np.linalg.norm(q), 1e-9) for q in sm]; base = s.n
            if fan:
                ap = min(abs(np.linalg.norm(np.cross(f[(i + 1) % m] - f[i], c - f[i]))) / max(np.linalg.norm(f[(i + 1) % m] - f[i]), 1e-9) for i in range(m))
                s.v.append((*c, *nrm, pos[0], pos[1], pos[2], rnd, ap, size, fr, kind, *(nrm * .5 + .5), 1.)); s.n += 1
            for p, q in zip(f, sm):
                s.v.append((*p, *nrm, pos[0], pos[1], pos[2], rnd, 0., size, fr, kind, *(q * .5 + .5), 1.)); s.n += 1

            def tri(a, b, d):                                # 向き（外から見て時計回り = UE の表）をそろえる
                A, B, D = (np.array(s.v[k][:3]) for k in (a, b, d)); s.t += [a, d, b] if np.cross(B - A, D - A) @ nrm > 0 else [a, b, d]
            if fan:
                for i in range(m):
                    tri(base, base + 1 + i, base + 1 + (i + 1) % m)
            else:
                for i in range(1, m - 1):
                    tri(base, base + i, base + i + 1)


class HMap:
    """床に積もった高さ（cm・升 4 cm）"""
    def __init__(s, half=1520., cell=4.):
        s.c = cell; s.h = half; s.n = int(2 * half / cell); s.a = np.zeros((s.n, s.n), np.float32)

    def ix(s, x):
        return int((x + s.h) / s.c)

    def rest(s, x, y, r):
        k = max(int(r * .55 / s.c), 0); i, j = s.ix(x), s.ix(y); w = s.a[max(j - k, 0):j + k + 1, max(i - k, 0):i + k + 1]
        return float(w.mean() * .55 + w.max() * .45) if w.size else 0.

    def put(s, x, y, r, top):
        k = int(r / s.c) + 1; i, j = s.ix(x), s.ix(y); ys, xs = np.mgrid[max(j - k, 0):min(j + k + 1, s.n), max(i - k, 0):min(i + k + 1, s.n)]
        d = np.hypot((xs + .5) * s.c - s.h - x, (ys + .5) * s.c - s.h - y) / max(r, 1e-6); z = top * np.clip(1.15 - d * d, 0, 1) ** .5
        w = s.a[ys[0, 0]:ys[-1, 0] + 1, xs[0, 0]:xs[0, -1] + 1]; np.maximum(w, np.where(d < 1.05, z, 0), out=w)


def spike_rec():
    """今の杭の配置（ice_spikes3・seed 23）= 規則の効き始め 1.40 秒の元（飛び出す時刻の中央値）。ここは変えない"""
    X = runpy.run_path(VFX + "/x2_meshes.py"); rec = []; X["ice_spikes3"](23, rec); c = lambda a: a * 100 if abs(a) < 20 else a
    return [dict(q, bx=c(q["u"]), by=c(q["v"])) for q in rec]


def slab_faces(rng, L, W, h):
    """割れた板氷 1 枚（中心 0・+x = 先）: 辺ごとに傾きの違う 5〜8 角・上の面は 2〜4 枚に割れて少しずつ傾く・角の欠け。🔴 一定の幅の面取りは付けない（皿・タイル・飴に見える = 第 1 周の批評）。返り = 面の並び"""
    for _ in range(8):
        f = box(L * .5, W * .5, h * .5); n = rng.randint(5, 8); a0 = rng.uniform(0, 6.283)
        for k in range(n):                                   # 横の面: 外へ 12 度 〜 内へ 34 度
            a = a0 + 2 * math.pi * (k + rng.uniform(-.32, .32)) / n; ph = math.radians(rng.uniform(-12, 34)); c, sn = math.cos(a), math.sin(a); f = clip_poly(f, (c * math.cos(ph), sn * math.cos(ph), math.sin(ph)), math.hypot(L * .5 * c, W * .5 * sn) * rng.uniform(.68, 1.02) * math.cos(ph))
        for k in range(rng.randint(2, 4)):                   # 上の面: 3〜14 度ずつ違う向きの割れ口
            a = rng.uniform(0, 6.283); t = math.radians(rng.uniform(3, 14)); q = (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)); f = clip_poly(f, q, q[0] * L * rng.uniform(-.2, .2) + q[1] * W * rng.uniform(-.2, .2) + q[2] * h * rng.uniform(.18, .5))
        for k in range(rng.choice([0, 1, 1, 2])):            # 角の欠け
            a = rng.uniform(0, 6.283); t = math.radians(rng.uniform(38, 64)); q = (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)); f = clip_poly(f, q, max(q[0] * p[0] + q[1] * p[1] + q[2] * p[2] for g in f for p in g) - rng.uniform(.05, .16) * L)
        if len(f) >= 6:
            return f
    return box(L * .4, W * .4, h * .4)


def smo(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def arms(x, y, spk=()):
    """砕けた氷の積もり方 0〜1: 中心から外へ広がる帯（外ほど幅が広い・まっすぐにしない）。間 = 濡れた膜が見える所。縁と杭のまわりは濃い"""
    x = np.asarray(x, float); y = np.asarray(y, float); r = np.hypot(x, y) + 1e-6; k = (250. + .30 * r) / 92.; w1 = fbm2(x / 230 + 7.1, y / 230 + 3.3, 2, 91) - .5; w2 = fbm2(x / 230 + 31.7, y / 230 + 11.9, 2, 93) - .5
    n = fbm2(x / r * k + 40 + w1 * 1.5, y / r * k + 40 + w2 * 1.5, 3, 95); m = fbm2(x / 95 + 3., y / 95 + 5., 2, 97); d = np.clip((n * .78 + m * .22 - .455) / .15, 0, 1); d = d * d * (3 - 2 * d)
    d = np.maximum(d, smo(1185, 1330, r) * (.62 + .38 * smo(.35, .6, m)))
    for (sx, sy, rm, tier) in spk:
        q = np.maximum(np.hypot(x - sx, y - sy) - rm * .8, 0) / {0: 74., 1: 40., 2: 24.}[tier]; d = np.maximum(d, np.exp(-q * q) * {0: 1., 1: .9, 2: .7}[tier])
    return d * (.45 + .55 * smo(40, 170, r))


class ArmGrid:
    """arms の値を 5 cm の格子に焼いておく（1 点ずつ式を解くと遅い）"""
    def __init__(s, spk=()):
        g = np.arange(-1500, 1500, 5.) + 2.5; X, Y = np.meshgrid(g, g); s.a = arms(X, Y, spk)

    def __call__(s, x, y):
        i, j = int((x + 1500) / 5), int((y + 1500) / 5); return float(s.a[min(max(j, 0), 599), min(max(i, 0), 599)])


def slab_layout(spk, seed=21):
    """かけらの板の置き場（22〜92 cm = docs/96 §6.13「板が大きすぎる → 砕けたかけら」）: 縁の 1 周（先 = 14.0 m のまわり）→ 杭のまわり（杭が割って出た形・先が立つ）→ 帯の中（大 → 中 → 小・先に置いた物の上へ積む）。
    返り = (x, y, 向き, L, W, h, 先の高さ, 種類, 積もった分の高さ)"""
    rng = random.Random(seed); o = []; G = {}; HM = HMap(); CE = 110.; AG = ArmGrid()

    def free(x, y, a, L, W, kr, kt):
        c, sn = math.cos(a), math.sin(a); i, j = int(x // CE), int(y // CE)
        for jj in (j - 1, j, j + 1):
            for ii in (i - 1, i, i + 1):
                for (x2, y2, L2, W2) in G.get((ii, jj), ()):
                    dx, dy = x - x2, y - y2; u = (dx * c + dy * sn) / (.5 * (L + L2) * kr); w = (-dx * sn + dy * c) / (.5 * (W + W2) * kt)
                    if u * u + w * w < 1.:
                        return False
        return True

    def put(x, y, a, L, W, h, Ht, kd, zs):
        o.append((x, y, a, L, W, h, Ht, kd, zs)); G.setdefault((int(x // CE), int(y // CE)), []).append((x, y, L, W))
        for u in (-.28, 0., .28):
            HM.put(x + math.cos(a) * L * u, y + math.sin(a) * L * u, W * .5, zs + h * .8 + max(Ht - h, 0) * (u + .5))
    a = 0.
    while a < 2 * math.pi - .01:                             # 縁の 1 周: 先がそろわない（13.76〜14.26 m）・大きさも高さもむら
        L = 20. + 92. * rng.random() ** 1.9; W = L * rng.uniform(.56, .95); tip = min(max(rng.gauss(1398, 13), 1376), 1424); da = a + rng.gauss(0, .30); x = tip * math.cos(a) - math.cos(da) * L * .5; y = tip * math.sin(a) - math.sin(da) * L * .5
        h = 4.2 + 7.6 * min(L / 80., 1.2); put(x, y, da, L, W, h * rng.uniform(.75, 1.35), rng.uniform(5, 9) + L * rng.uniform(.02, .16), 1, 0.); a += W * rng.uniform(.55, .88) / 1400.
    for (sx, sy, rm, tier) in spk:                           # 杭のまわり: 床を割って出た形（杭から外へ・先が立つ）
        n = {0: rng.randint(9, 12), 1: rng.randint(5, 7), 2: rng.randint(2, 4)}[tier]; a0 = rng.uniform(0, 6.283); lo, hi = {0: (40, 82), 1: (28, 50), 2: (22, 34)}[tier]
        for k in range(n):
            a = a0 + 2 * math.pi * (k + rng.uniform(-.28, .28)) / n; L = rng.uniform(lo, hi); W = L * rng.uniform(.46, .72); d = rm * .55 + L * rng.uniform(.42, .66); x, y = sx + d * math.cos(a), sy + d * math.sin(a); tip = math.hypot(x + math.cos(a) * L * .5, y + math.sin(a) * L * .5)
            if tip < 1400 and free(x, y, a, L, W, .5, .60):
                put(x, y, a, L, W, (3.2 + 4.2 * L / 80.) * rng.uniform(.85, 1.25), L * rng.uniform(.17, .34) + 3., 2, 0.)
    for lo, hi, n, kr, kt, pw in ((60, 104, 900, .86, .96, 1.7), (30, 60, 3600, .74, .90, 1.15)):       # 帯の中: 大 → 中（34 cm より小さい物は layout の塊 = 平らな小片は紙に見える）
        for k in range(n):
            a = rng.uniform(0, 2 * math.pi); d = 1348 * math.sqrt(rng.uniform(.0015, 1.)); x, y = d * math.cos(a), d * math.sin(a)
            if rng.random() > AG(x, y) ** pw * .92 + .02:
                continue
            L = rng.uniform(lo, hi) * (.72 + .28 * min(d / 700., 1.)); W = L * rng.uniform(.58, .97); da = a + rng.gauss(0, .9)
            if d - L * .5 < 10 or math.hypot(x + math.cos(da) * L * .5, y + math.sin(da) * L * .5) > 1392 or any(math.hypot(x - q2[0], y - q2[1]) < q2[2] * .55 for q2 in spk) or not free(x, y, da, L, W, kr, kt):
                continue
            zs = min(HM.rest(x, y, W * .6) * .60, 12. if d > 260 else 4.); h = (5.0 + 8.5 * L / 80.) * rng.uniform(.7, 1.4); tl = rng.uniform(.03, .14) if rng.random() < .55 else rng.uniform(.16, .42)
            put(x, y, da, L, W, h, min(h * .9 + L * tl, (24. if d > 300 else 12.) - zs), 0, zs)
    return o


def slab_base(h, x, y):
    """板の下の床の高さ（膜の網の式と同じ）"""
    i = min(max(int((x + MAC_HALF) / (2 * MAC_HALF) * h.shape[1]), 0), h.shape[1] - 1); j = min(max(int((y + MAC_HALF) / (2 * MAC_HALF) * h.shape[0]), 0), h.shape[0] - 1); return float(h[j, i]) * FILM_K + 1.0


def slab_mesh(sl, hf, seed=33):
    """板氷の網（18 の数）: 位置・平らな法線・UV0 中心 xy・UV1（板の乱数, 向き 0〜1）・UV2（内 0 → 先 1, この辺までの cm）・UV3（面の種類 0 上 / 1 面取り / 2 横, 長さ cm）・色（面の乱数, 厚みの 0 下〜1 上, 先の高さ ÷ 30, いちばん近い杭の飛び出す時刻）"""
    rng = random.Random(seed); V = []; T = []; sp = spike_rec(); P0 = np.array([(q["bx"], q["by"]) for q in sp]); te = np.array([q["te"] for q in sp])
    for (x, y, a, L, W, h, Ht, kd, zs) in sl:
        f = slab_faces(rng, L, W, h); zr = max(h * .82, 2.6); tau = math.asin(min(max((Ht - zr) / L, .012), .40)); zb = slab_base(hf, x, y) + zs; ro = math.radians(rng.gauss(0, 2.6 if kd else 5.0)); ct, st = math.cos(tau), math.sin(tau); cr, sr = math.cos(ro), math.sin(ro); ca, sa = math.cos(a), math.sin(a)
        Rt = np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]]); Rr = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]); Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.]]); M = Rz @ Rt @ Rr; cz = zb + zr + L * .5 * st - h * .5 * ct; pos = np.array([x, y, cz]); rnd = rng.random()
        near = float(te[((P0 - np.array([x, y])) ** 2).sum(1).argmin()]) if kd == 2 else 1.2; an = (a % (2 * math.pi)) / (2 * math.pi)
        for g in f:
            q = np.array(g); c = q.mean(0); nr = np.zeros(3)
            for i in range(len(q)):
                nr += np.cross(q[i] - c, q[(i + 1) % len(q)] - c)
            l = np.linalg.norm(nr)
            if l < 1e-6:
                continue
            nr /= l
            if nr @ c < 0:
                nr = -nr
            if nr[2] < -.5:                                  # 底は描かない
                continue
            fk = 0 if nr[2] > .95 else (1 if nr[2] > .36 else 2); w = q @ M.T + pos; nw = M @ nr; cw = w.mean(0)
            if w[:, 2].max() < .2:
                continue
            fr = rng.random(); m = len(q); at = lambda p, d: (p[0] / L + .5, d, fk, L, fr, min(max(p[2] / h + .5, 0), 1), min(Ht / 30., 1), (near - 1.2) / .4)

            def vt(pw, pl_, d):
                e = at(pl_, d); V.append((*pw, *nw, x, y, rnd, an, *e)); return len(V) - 1

            def tri(i0, i1, i2):
                A, B, D = (np.array(V[k][:3]) for k in (i0, i1, i2)); T.extend([i0, i2, i1] if np.cross(B - A, D - A) @ nw > 0 else [i0, i1, i2])
            if fk == 0:                                      # 上の面 = 中心の扇（三角ごとに頂点を分ける = 縁までの長さが正しい）
                for i in range(m):
                    p, r2 = q[i], q[(i + 1) % m]; ap = np.linalg.norm(np.cross(r2 - p, c - p)) / max(np.linalg.norm(r2 - p), 1e-9)
                    if ap < 1e-3 or np.linalg.norm(r2 - p) < 1e-3:
                        continue
                    tri(vt(cw, c, ap), vt(w[i], p, 0.), vt(w[(i + 1) % m], r2, 0.))
            else:
                wm = min(max(np.linalg.norm(np.cross(p - q[i], n3(q[(i + 1) % m] - q[i]))) for p in q) for i in range(m) if np.linalg.norm(q[(i + 1) % m] - q[i]) > 1e-3) if fk == 1 else 0.
                b = [vt(w[i], q[i], wm if fk == 1 else (h * .5 - q[i][2])) for i in range(m)]
                for i in range(1, m - 1):
                    tri(b[0], b[i], b[i + 1])
    return np.array(V, float), np.array(T, np.uint32)


def slab_shadow(V, T, keep=.82):
    """板氷の影だけの軽い網 X5SlabS: 大きい板だけ（底の面積の合計の keep まで）、いちばん外の頂点の凸の包み。頂点は元の頂点の写し = 材の押し出しで板と一緒に動く。見える板 X5Slab は影を落とさない（影の描き直しが約 1/8 の三角で済む）"""
    g = np.random.default_rng(3); k = np.round(V[:, 6:8], 2); _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.reshape(-1); o = np.argsort(inv, kind="stable"); cut = np.flatnonzero(np.diff(inv[o])) + 1; G = np.split(o, cut); ar = np.array([np.ptp(V[i, 0]) * np.ptp(V[i, 1]) for i in G]); od = np.argsort(-ar); big = od[:int(np.searchsorted(np.cumsum(ar[od]), keep * ar.sum())) + 1]
    D = np.array([(math.cos(a), math.sin(a), z) for z in (-.9, .9) for a in np.arange(5) * 2 * math.pi / 5 + (.3 if z > 0 else .9)], float); V2 = []; T2 = []
    for q in big:
        i = G[q]; P = V[i, :3]; c = P.mean(0); x = P - c; w, e = np.linalg.eigh(x.T @ x); loc = (x @ e) / np.maximum(np.abs(x @ e).max(0), 1e-6); ex = sorted({int(np.argmax(loc @ d)) for d in D})
        Q = P[ex]; pts = []
        for a, p_ in zip(ex, Q):                              # 同じ場所の写しは 1 つに
            if all(np.linalg.norm(p_ - P[b]) > .6 for b in pts):
                pts.append(a)
        Q = P[pts] + g.normal(size=(len(pts), 3)) * 1e-2; b0 = len(V2); V2 += [V[i[a]] for a in pts]; n = len(pts); c = Q.mean(0)
        for a in range(n):
            for b in range(a + 1, n):
                for d in range(b + 1, n):
                    m = np.cross(Q[b] - Q[a], Q[d] - Q[a]); l = np.linalg.norm(m)
                    if l < 1e-6:
                        continue
                    h = (Q - Q[a]) @ (m / l)
                    if (h < 1e-6).all() or (h > -1e-6).all():
                        T2 += [b0 + a, b0 + b, b0 + d] if (h > -1e-6).all() else [b0 + a, b0 + d, b0 + b]      # 巻きが法線と逆 = UE の表
    return np.array(V2, float), np.array(T2, np.uint32), len(big)


def layout(mh, seed=7, sl=()):
    """かけらを床に積む。mh = 起伏（None = 吹き寄せの上の散らばりを置かない = 1 回目）"""
    rng = random.Random(seed); H = HMap(); B = Buf(); S = Buf(); info = []; spk = [(q["bx"], q["by"], q["rm"], q["tier"]) for q in spike_rec()]

    def place(x, y, r, kind, tmax=.6, sink=.35, flat=None):
        if math.hypot(x, y) < 60:
            return
        big = r > 8.0; asp = (1.0, rng.uniform(.6, .95), rng.uniform(.13, .22)) if flat else (1.0, rng.uniform(.46, .95), rng.uniform(.30, .82))
        f = chunk(rng, r, rng.randint(5, 7) if r > 13 else rng.randint(3, 5), asp) if big else (chunk(rng, r, rng.randint(2, 3), asp) if r > 6.5 else wedge(rng, r, asp))
        z0 = H.rest(x, y, r) * (.62 if kind == 0 else 1.); hh = r * asp[2]; z = z0 + hh * (1 - 2 * sink); tilt = abs(rng.gauss(0, tmax * .5)); td = rng.uniform(0, 2 * math.pi)
        if flat:
            td = math.atan2(y, x) + math.pi + rng.gauss(0, .5); tilt = abs(rng.gauss(tmax, tmax * .4)); z = z0 * .7 + r * math.sin(tilt) * .55
        M = rot(rng.uniform(0, 2 * math.pi), tilt, td); (B if big else S).add(f, M, np.array([x, y, z]), rng.random(), r, kind, big, rng); H.put(x, y, r * .85, min(z + hh * .8, 46.)); info.append((x, y, r, kind))
    for (x, y, a, L, W, h, Ht, kd, zs) in sl:                # 1) 板氷（slab_mesh）の上に積もるように、先に高さだけ書く
        for u in (-.32, -.1, .12, .34):
            H.put(x + math.cos(a) * L * u, y + math.sin(a) * L * u, W * .42, zs + max(h * .82 + (Ht - h * .82) * (u + .5) + 1.0, 1.5) / 1.07)
    for (sx, sy, rm, tier) in spk:                           # 2) 杭の根元の山
        rr = {0: 1.0, 1: .62, 2: .42}[tier]
        for k in range({0: 62, 1: 22, 2: 9}[tier]):
            a = rng.uniform(0, 2 * math.pi); d = rm * .8 + abs(rng.gauss(0, 1)) * 40 * rr; r = (2.8 + 12.5 * rng.random() ** 2.4) * (.6 + .4 * rr); place(sx + d * math.cos(a), sy + d * math.sin(a), r, 2, tmax=.7, sink=.28)
    for k in range(900):                                     # 3) 縁の盛り上がり: 端 14.0 m をかけらの輪郭で読ませる（高さはむら = 線に見せない）
        a = rng.uniform(0, 2 * math.pi); am = .35 + .95 * vn1(a, 3, 23) * (.5 + .5 * vn1(a, 9, 61) * 2); r = (2.8 + 12 * rng.random() ** 2.6) * min(am, 1.15); d = 1400 - r * .9 - abs(rng.gauss(0, 1)) * 42 * (.6 + .6 * am)
        if rng.random() > am:
            continue
        place(d * math.cos(a), d * math.sin(a), r, 3, tmax=.7, sink=.30)
    if mh is not None:                                       # 4) 砕けた塊: 帯の中に積もる（大 → 小・互いに少しだけ食い込む）→ 細かい粒（すき間と上・濡れた膜の上は ぽつぽつ）
        AG = ArmGrid(); G = {}; CE = 40.
        for lo, hi, n, kk, pw in ((17., 29., 520, 1.10, 2.0), (9.5, 17., 3600, 1.02, 1.5), (6.2, 9.5, 11000, .98, 1.15), (4.0, 6.2, 19000, .96, .90)):
            for k in range(n):
                a = rng.uniform(0, 2 * math.pi); d = 1392 * math.sqrt(rng.uniform(.004, .98)); x, y = d * math.cos(a), d * math.sin(a); g = AG(x, y)
                if rng.random() > g ** pw * .95 + .012:
                    continue
                r = rng.uniform(lo, hi) * (.75 + .25 * min(d / 600., 1.)); i, j = int(x // CE), int(y // CE)
                if d + r > 1392 or any((x - x2) ** 2 + (y - y2) ** 2 < (kk * (r + r2)) ** 2 for jj in (j - 1, j, j + 1) for ii in (i - 1, i, i + 1) for (x2, y2, r2) in G.get((ii, jj), ())):
                    continue
                G.setdefault((i, j), []).append((x, y, r)); place(x, y, r, 0, tmax=.9, sink=.24)
        for k in range(2600):
            a = rng.uniform(0, 2 * math.pi); d = 1392 * math.sqrt(rng.uniform(.006, .98)); x, y = d * math.cos(a), d * math.sin(a)
            if rng.random() > .10 + .62 * AG(x, y) ** 1.3:
                continue
            place(x, y, 2.4 + 2.4 * rng.random() ** 1.8, 0, tmax=.8, sink=.30)
    return B, S, H, info


def macro(Hc, kr=.55, spk=()):
    """場ぜんたいの下書き（28.8 m 四方）: 起伏・縁・ひび。返り = (高さ cm, 縁までの距離 cm, 絵 A, 絵 B, 縁の数)"""
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_fill_holes, distance_transform_edt, gaussian_filter, map_coordinates
    from scipy.spatial import cKDTree
    N = 1024; HALF = MAC_HALF; PX = 2 * HALF / N; yy, xx = np.mgrid[0:N, 0:N]; X = (xx + .5) * PX - HALF; Y = (yy + .5) * PX - HALF; D = np.hypot(X, Y); TH = np.arctan2(Y, X); r = np.random.default_rng(12)
    hp = map_coordinates(Hc, [(Y + 1520) / 4 - .5, (X + 1520) / 4 - .5], order=1, mode="constant"); wx = (fbm2(X / 90, Y / 90, 3, 5) - .5) * 70; wy = (fbm2(X / 90 + 40, Y / 90, 3, 6) - .5) * 70; h = np.zeros((N, N))
    for k in range(230):                                     # 吹き寄せの山（長さ 1.0〜2.8 m・高さ 5〜17 cm）= 中心から外へ・外側ほど多い・1 つずつ置く（中心へ集まる筋を作らない）
        a = r.uniform(-np.pi, np.pi); d = 1330 * math.sqrt(r.uniform(.055, 1.0)); L = r.uniform(50, 140); W = L * r.uniform(.28, .5); hh = kr * r.uniform(5, 15) * (.55 + .45 * d / 1330); da = a + r.normal(0, .35); cx, cy = d * math.cos(a), d * math.sin(a); R0 = L * 1.5
        i0, i1 = max(int((cx - R0 + HALF) / PX), 0), min(int((cx + R0 + HALF) / PX) + 1, N); j0, j1 = max(int((cy - R0 + HALF) / PX), 0), min(int((cy + R0 + HALF) / PX) + 1, N)
        x = X[j0:j1, i0:i1] + wx[j0:j1, i0:i1] - cx; y = Y[j0:j1, i0:i1] + wy[j0:j1, i0:i1] - cy; u = (x * math.cos(da) + y * math.sin(da)) / L; v = (-x * math.sin(da) + y * math.cos(da)) / W
        q = np.clip(1 - np.sqrt((u * (1 + .25 * u)) ** 2 + v ** 2), 0, 1); b = hh * (q * (2 - q)) ** 1.15; w = h[j0:j1, i0:i1]; w[...] = np.where(b > 0, np.maximum(w, b) + .28 * np.minimum(w, b), w)
    h += np.clip(D / 420 - .55, 0, 1) * (3.2 * fbm2(X / 48, Y / 48, 3, 31) + 1.2); h = h + gaussian_filter(np.minimum(hp, 12), 6) * .25
    im = Image.new("L", (N * 2, N * 2), 0); dr = ImageDraw.Draw(im); T = lambda x, y: ((x + HALF) / PX * 2, (y + HALF) / PX * 2); dr.ellipse([*T(-1345, -1345), *T(1345, 1345)], fill=255)
    for k in range(430):                                     # 縁 = とがったかけらの輪郭の和（14.0 m ± 0.3）
        a = 2 * np.pi * (k + r.uniform(0, 1)) / 430; s = r.uniform(14, 46); tip = min(max(r.normal(1400, 11), 1376), 1428); w = s * r.uniform(.45, .9); da = a + r.normal(0, .3); m = r.integers(0, 3)
        tx, ty = tip * math.cos(a), tip * math.sin(a); ux, uy = math.cos(da), math.sin(da); px_, py_ = -uy, ux
        P = [(tx, ty), (tx - ux * s + px_ * w, ty - uy * s + py_ * w), (tx - ux * s * 2.4, ty - uy * s * 2.4), (tx - ux * s * .8 - px_ * w, ty - uy * s * .8 - py_ * w)]
        if m == 0:
            P.insert(1, (tx - ux * s * .2 + px_ * w * .7, ty - uy * s * .2 + py_ * w * .7))
        dr.polygon([T(*p) for p in P], fill=255)
    mk = (np.asarray(im, np.float32) / 255).reshape(N, 2, N, 2).mean((1, 3)) > .5; mk = binary_fill_holes(mk) | (D < 1372); bd = (distance_transform_edt(mk) - distance_transform_edt(~mk)) * PX; h = np.maximum(h, 0) * np.clip(bd / 26., 0, 1) ** .55
    pts = []                                                 # ひび: 板の境 + 中心から走る星形
    while len(pts) < 860:
        q = r.uniform(-1480, 1480, 2); mn = 50 + 48 * r.random()
        if all((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 > mn * mn for p in pts):
            pts.append(q)
    pts = np.array(pts); wx1 = (fbm2(X / 34, Y / 34, 2, 61) - .5) * 24; wy1 = (fbm2(X / 34 + 50, Y / 34, 2, 62) - .5) * 24; q = np.stack([X + wx1, Y + wy1], -1).reshape(-1, 2); dd, ii = cKDTree(pts).query(q, k=2); p1, p2 = pts[ii[:, 0]], pts[ii[:, 1]]
    e = (np.abs(((q - (p1 + p2) / 2) * (p2 - p1)).sum(1)) / np.linalg.norm(p2 - p1, axis=1)).reshape(N, N); cid = np.random.default_rng(1).random(len(pts))[ii[:, 0]].reshape(N, N); im2 = Image.new("L", (N * 2, N * 2), 0); d2 = ImageDraw.Draw(im2)

    def branch(x, y, a, L, w, dep):
        n = int(L / 22)
        for i in range(n):
            a += r.normal(0, .22); x2, y2 = x + 22 * math.cos(a), y + 22 * math.sin(a); d2.line([T(x, y), T(x2, y2)], fill=255, width=max(int(w * (1 - i / n) + .6), 1)); x, y = x2, y2
            if dep < 2 and r.random() < .24:
                branch(x, y, a + r.choice([-1, 1]) * r.uniform(.4, .9), L * (1 - i / n) * .5, w * .6, dep + 1)
    for k in range(11):
        branch(0, 0, 2 * np.pi * (k + r.uniform(-.3, .3)) / 11, r.uniform(260, 620), 3.4, 0)
    star = gaussian_filter(np.asarray(im2, np.float32).reshape(N, 2, N, 2).mean((1, 3)) / 255, .55); crack = np.maximum(np.exp(-(e / 1.8) ** 2) * np.clip(1.5 * fbm2(X / 120, Y / 120, 2, 71) - .2, 0, 1), np.clip(star * 1.6, 0, 1)); crack = np.clip(crack + .45 * gaussian_filter(crack, 3.0), 0, 1)
    gy, gx = np.gradient(h, PX); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); shade = np.clip(1 - gaussian_filter(np.minimum(hp, 30), 1.6) / 13., 0, 1); flow = np.clip(arms(X, Y, spk) * .82 + .18 * fbm2(X / 60, Y / 60, 3, 81), 0, 1)
    glw = np.zeros((N, N))                                  # 杭への近さ 0〜1（大きい杭ほど遠くまで）= 杭の中の光が、まわりの氷へにじむ
    for (sx, sy, rm, tier) in spk:
        glw = 1. - (1. - glw) * (1. - {0: .95, 1: .74, 2: .46}[tier] * np.exp(-(np.maximum(np.hypot(X - sx, Y - sy) - rm * .55, 0) / {0: 112., 1: 64., 2: 34.}[tier]) ** 1.25))
    A = np.stack([glw, -gx * nz * .5 + .5, -gy * nz * .5 + .5, np.clip(bd / 80. + .5, 0, 1)], -1); Bm = np.stack([crack, shade, cid, flow], -1)
    k = np.digitize(TH, np.linspace(-np.pi, np.pi, 361)); er = np.array([D[(k == i) & mk].max() for i in range(1, 361)])
    return h, bd, A, Bm, dict(edge_min=round(float(er.min()), 1), edge_max=round(float(er.max()), 1), edge_mean=round(float(er.mean()), 1), edge_out_35cm=round(float((abs(er - FIELD_CM) > 35).mean()), 4), hmax=round(float(h.max()), 1))


FILM_RINGS = (0, 40, 90, 150, 220, 300, 380, 460, 540, 620, 700, 780, 850, 920, 990, 1050, 1110, 1170, 1220, 1265, 1300, 1330, 1355, 1378, 1400, 1440)


def film(h, nseg=200):
    """床の膜の網 = 起伏を持った輪 25 × 200。UV0 = 場所 ÷ 1400"""
    from scipy.ndimage import map_coordinates
    N = h.shape[0]; v = []; t = []

    def vt(x, y):
        z = float(map_coordinates(h, [[(y + MAC_HALF) / (2 * MAC_HALF) * N - .5], [(x + MAC_HALF) / (2 * MAC_HALF) * N - .5]], order=1)[0]); v.append((x, y, z * FILM_K + 1.0, 0, 0, 1, x / 1400, y / 1400, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)); return len(v) - 1
    c = vt(0, 0); prev = None
    for r in FILM_RINGS[1:]:
        row = [vt(r * math.cos(2 * math.pi * i / nseg), r * math.sin(2 * math.pi * i / nseg)) for i in range(nseg)]
        for i in range(nseg):
            j = (i + 1) % nseg; t += [c, row[i], row[j]] if prev is None else [prev[i], row[i], row[j], prev[i], row[j], prev[j]]
        prev = row
    return np.array(v, float), np.array(t, np.uint32)


def chunk_kind(V):
    """UV3.y = 種類（整数）+ 杭の飛び出しで跳ねる向き（0〜0.95 = 1 周）。種類 2（杭の根元）だけ、いちばん近い杭から外への向き"""
    spk = np.array([(q["bx"], q["by"]) for q in spike_rec()]); c = V[:, 6:8]; d = ((c[:, None, :] - spk[None]) ** 2).sum(-1); j = d.argmin(1); o = c - spk[j]
    an = np.where(np.hypot(o[:, 0], o[:, 1]) > 1.0, np.arctan2(o[:, 1], o[:, 0]), np.arctan2(c[:, 1], c[:, 0])); an = np.mod(an, 2 * math.pi) / (2 * math.pi) * .95
    V[:, 13] = np.round(V[:, 13]) + an
    te = np.array([q["te"] for q in spike_rec()]); V[:, 17] = np.clip((te[j] - 1.2) / 0.4, 0, 1); return V      # 色の A = いちばん近い杭が飛び出す秒（1.2 + 0.4 × A）= かけらが跳ねる合図


def g_ice(out):
    """床: 起伏の絵 X5MacA / X5MacB・膜の網 X5Film・かけらの網 X5ChunkB / X5ChunkS。1 回目 = 山だけ積む → 起伏 → その起伏で散らばりまで積む → 起伏を焼き直す"""
    spk = [(q["bx"], q["by"], q["rm"], q["tier"]) for q in spike_rec()]; sl = slab_layout(spk); _, _, H0, _ = layout(None, sl=sl); h0, _, _, _, _ = macro(H0.a, spk=spk); B, S, H, info = layout(h0, sl=sl); h, bd, A, Bm, st = macro(H.a, spk=spk)
    V, T = slab_mesh(sl, h); tipr = np.hypot(V[:, 0], V[:, 1]); Ls = np.array([q[3] for q in sl]); st.update(slabs=len(sl), slab_L=[round(float(v), 1) for v in np.percentile(Ls, [10, 50, 90, 100])], slab_tris=len(T) // 3, slab_out=round(float(tipr.max()), 1), slab_top=round(float(V[:, 2].max()), 1)); o = [out.tex("X5MacA", A), out.tex("X5MacB", Bm), out.mesh("X5Film", *film(h)), out.mesh("X5Slab", V, T)]; VS, TS, nS = slab_shadow(V, T); o += [out.mesh("X5SlabS", VS, TS), out.mesh("X5SlabNn", VS, TS)]; st.update(shadow_slabs=nS, shadow_tris=len(TS) // 3)
    if tipr.max() > FIELD_CM + 35:
        raise SystemExit("🔴 板氷の先が 14.0 + 0.35 m の外へ出た: %.1f" % tipr.max())
    for nm, b in (("X5ChunkB", B), ("X5ChunkS", S)):
        V = chunk_kind(np.array(b.v, float)); o.append(out.mesh(nm, V, np.array(b.t, np.uint32)))
    st.update(chunks=len(info)); out.note("ice", st)
    if st["edge_out_35cm"] > 0:
        raise SystemExit("🔴 床の端が 14.0 ± 0.35 m の外へ出た: %s" % st)
    return o


# ════ 杭 ════
NP = 14


def poly_vol(f):
    """凸の多面体の体積と重心"""
    c = np.mean([p for g in f for p in g], 0); v = 0.; m = np.zeros(3)
    for g in f:
        q = np.array(g, float) - c
        for i in range(1, len(q) - 1):
            w = abs(np.dot(q[0], np.cross(q[i], q[i + 1]))) / 6; v += w; m += w * (q[0] + q[i] + q[i + 1]) / 4
    return v, c + m / max(v, 1e-9)


def spike_shards(out, pol, seed=29):
    """場の終わりに杭が割れて落ちる塊: 杭 1 本の形そのものを平面で割る（割れた瞬間の輪郭 = 立っていた杭と同じ）。
    UV0 = (いちばん近い縁までの距離 cm, 杭の番号 × 4 + 種類 0 外の面・1 割れ口・2 細かい欠片) / UV1 = 塊の中心 xy（場の中の場所）/ UV2 = (中心 z, 塊の乱数) / UV3 = (杭の乱数 rs, 塊の半径 cm) / 色 = 回る軸 + 面の乱数"""
    g = np.random.default_rng(seed); V = []; T = []; cnt = [0, 0, 0]; nt = {0: (10, 15), 1: (6, 9), 2: (3, 5)}

    def face(q, kd, si, c3, r0, rs, R, axc, o):
        """面 1 枚 = 重心からの扇（縁までの距離を持つ）。o = 根元の場所"""
        q = np.array(q, float); m = q.mean(0); n = np.zeros(3)
        for i in range(len(q)):
            n += np.cross(q[i] - m, q[(i + 1) % len(q)] - m)
        l = np.linalg.norm(n)
        if l < 1e-3:
            return
        n /= l; n = n if np.dot(n, m - c3) > 0 else -n; rn = g.random()
        for i in range(len(q)):
            A, B = q[i], q[(i + 1) % len(q)]; e = np.linalg.norm(B - A)
            if e < .05:
                continue
            d = np.linalg.norm(np.cross(m - A, B - A)) / e; b = len(V); tr = [(m, d), (A, 0.), (B, 0.)]
            if np.dot(np.cross(A - m, B - m), n) < 0:
                tr = [tr[0], tr[2], tr[1]]
            for p, dd in tr:
                V.append([*(p + o), *n, dd, si * 4 + kd, c3[0] + o[0], c3[1] + o[1], c3[2], r0, rs, R, *axc, rn])
            T.append([b, b + 2, b + 1])                      # UE の表 = 巻きが法線と逆
    for si, q, faces, P, a, h, r, rs in pol:
        o = np.array([q["bx"], q["by"], 0.]); L = [clip_poly([list(map(tuple, f)) for f in faces], (0., 0., -1.), 2.)]; tier = q["tier"]; want = int(g.integers(*nt[tier])); tries = 0
        while len(L) < want and tries < 90:
            tries += 1; vs = [poly_vol(f)[0] for f in L]; k = int(np.argmax(np.array(vs) * g.uniform(.55, 1., len(vs)))); X = np.array([p for f in L[k] for p in f]); c = X.mean(0); x = X - c; w, v = np.linalg.eigh(x.T @ x)
            n = n3(v[:, 2] + n3(g.normal(size=3)) * g.uniform(.25, 1.05)); d = float(n @ (c + x[g.integers(len(x))] * g.uniform(-.38, .38))); U = clip_poly(L[k], tuple(n), d); W = clip_poly(L[k], tuple(-n), -d)
            if len(U) < 4 or len(W) < 4 or min(poly_vol(U)[0], poly_vol(W)[0]) < .10 * vs[k]:
                continue
            L[k:k + 1] = [U, W]
        for f in L:
            _, c3 = poly_vol(f); R = max(np.linalg.norm(np.array(p) - c3) for u in f for p in u); r0 = g.random(); axc = n3(g.normal(size=3)) * .5 + .5; cnt[0] += 1
            for u in f:
                m = np.mean(u, 0); un = np.array(u, float); nn = np.zeros(3)
                for i in range(len(un)):
                    nn += np.cross(un[i] - m, un[(i + 1) % len(un)] - m)
                nn /= max(np.linalg.norm(nn), 1e-9); old = any(abs(abs(float(nn @ pn)) - 1.) < 1e-3 and abs(float(pn @ m) - pd) < .05 for pn, pd in P); face(u, 0 if old else 1, si, c3, r0, rs, R, axc, o)
        for _ in range({0: 26, 1: 10, 2: 4}[tier]):         # 細かい欠片 = 割れ目から散る
            z = h * g.random() ** 1.3; e = n3(np.cross(a, g.normal(size=3))); c3 = a * z + e * r * g.uniform(.2, .8) * (1. - .55 * z / h); s_ = 2.2 + (9. if tier == 0 else 5.5) * g.random() ** 2.2; r0 = g.random(); axc = n3(g.normal(size=3)) * .5 + .5; cnt[1] += 1
            if c3[2] < 3.:
                continue
            Q = [c3 + n3(np.array(u) + g.normal(size=3) * .35) * s_ * g.uniform(.6, 1.35) for u in ((1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1))]
            for u in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
                face([Q[i] for i in u], 2, si, np.mean(Q, 0), r0, rs, s_, axc, o)
    out.note("shd", dict(pieces=cnt[0], chips=cnt[1], tris=len(T))); return out.mesh("X5Shd", np.array(V, float), np.array(T, np.uint32))


def g_spike(out, seed=5):
    """1 本ずつ形の違う凸の多面体（不揃いな 5〜7 面の柱 + 偏った先 + 欠け）。配置・背・時刻は今のまま。UV0 = (番号 + 根元 0.01〜先 0.99 の割合) / UV1 = 軸 xy / UV2 = (長さ, 飛び出す時刻) / UV3 = (先の形の乱数, 乱数)"""
    rng = random.Random(seed); V = []; T = []; S = []; A = []; PL = []; nob = 0; rec = spike_rec(); pol = []
    for si, q in enumerate(rec):
        a = n3(q["ax"]); h = float(q["hh"]); r = float(q["br"]) * float(q["rmx"]); te = float(q["te"]); e1 = n3(np.cross([0, 0, 1.0] if abs(a[2]) < .98 else [1.0, 0, 0], a)); e2 = np.cross(a, e1)
        n = rng.choice([5, 6, 6, 6, 7]) if q["tier"] < 2 else rng.choice([4, 5, 6]); a0 = rng.uniform(0, 6.283); P = []
        for g in [a0 + 2 * math.pi * (k + rng.uniform(-.22, .22)) / n for k in range(n)]:                       # 柱の面: 少しすぼまる・広い面と狭い面
            el = math.atan2(r * rng.uniform(.10, .34), h); d = r * rng.uniform(.70, 1.0); P.append(((math.cos(g) * e1 + math.sin(g) * e2) * math.cos(el) + a * math.sin(el), d * math.cos(el)))
        off = rng.uniform(0, 6.283); ox, oy = r * rng.uniform(.05, .38) * math.cos(off), r * rng.uniform(.05, .38) * math.sin(off); ap = a * h + e1 * ox + e2 * oy
        ys = float(q["ysh"]) * rng.uniform(.62, .92); k = rng.choice([3, 4, 4, 5]) if q["tier"] < 2 else 3; b0 = rng.uniform(0, 6.283)
        for i in range(k):                                   # 先の面: 頂を通る・急さが不揃い
            g = b0 + 2 * math.pi * (i + rng.uniform(-.25, .25)) / k; el = math.atan2(r * rng.uniform(.75, 1.15), h - ys); nn = (math.cos(g) * e1 + math.sin(g) * e2) * math.cos(el) + a * math.sin(el); P.append((nn, float(nn @ ap)))
        for i in range(2 if q["tier"] == 0 else (1 if rng.random() < .6 else 0)):      # 欠け（斜めの切り口）
            g = rng.uniform(0, 6.283); el = math.radians(rng.uniform(18, 42)); u = math.cos(g) * e1 + math.sin(g) * e2; nn = u * math.cos(el) + a * math.sin(el); zc = h * rng.uniform(.35, .72); rr = r * (.86 if zc < ys else .86 * (h - zc) / max(h - ys, 1)); P.append((nn, float(nn @ (a * zc + u * rr * rng.uniform(.80, .95)))))
        P.append((-a, 30.0)); R = np.stack([e1, e2, a]); faces = [[tuple(np.array(p) @ R) for p in g] for g in box(r * 2.2, r * 2.2, h * 1.6)]; rs = rng.random()
        for nn, d in P:
            faces = clip_poly(faces, tuple(nn), d)
        pol.append((si, q, faces, [(np.array(nn, float), float(d)) for nn, d in P], a, h, r, rs))
        for g in faces:
            g = np.array(g); c = g.mean(0); nrm = np.zeros(3)
            for i in range(len(g)):
                nrm += np.cross(g[i] - c, g[(i + 1) % len(g)] - c)
            l = np.linalg.norm(nrm)
            if l < 1e-6:
                continue
            nrm /= l
            if nrm @ (c - a * h * .3) < 0:
                nrm = -nrm
            if nrm @ a < -.9:                                # 底は描かない
                continue
            b = len(V)
            for p in g:
                V.append((q["bx"] + p[0], q["by"] + p[1], p[2], *nrm, si + .01 + .98 * min(max(math.hypot(q["bx"], q["by"]) / FIELD_CM, 0), 1), float(np.clip(p @ a / h, -.2, 1.1)), a[0], a[1], h, te, 0, rs, 1, 1, 1, 1))
            for i in range(1, len(g) - 1):
                T += [b, b + i + 1, b + i] if np.cross(g[i] - g[0], g[i + 1] - g[0]) @ nrm > 0 else [b, b + i, b + i + 1]
        if len(P) == NP + 1:                                 # 面が 15 枚の杭 = いちばん最後の底（床の下 30 cm）だけを式の表に入れない（形は切ってある・中の光の道にだけ効く）
            P.pop(); nob += 1
        if len(P) > NP:
            raise SystemExit("🔴 杭 %d: 面が %d 枚（上限 %d）" % (si, len(P), NP))
        while len(P) < NP:
            P.append((np.zeros(3), 1e4))
        S.append((q["bx"], q["by"], r, h)); A.append((a[0], a[1], te, rs)); PL += [(*nn, d) for nn, d in P]
    med = float(np.median([x[2] for x in A])); out.note("spike", dict(n=len(S), te_median=round(med, 4), hmax=round(max(x[3] for x in S), 1), no_bottom=nob))
    if abs(med - 1.40) > .005:
        raise SystemExit("🔴 杭の飛び出しの中央値が %.3f 秒（規則 = 1.40）" % med)
    return [out.mesh("X5Spike", np.array(V, float), np.array(T, np.uint32)), out.mesh("X5SpikeNn", np.array(V, float), np.array(T, np.uint32)), spike_shards(out, pol), out.npz("spk", S=np.array(S, np.float32), A=np.array(A, np.float32), PL=np.array(PL, np.float32))]


# ════ 金のオーラ ════
def g_od(out, NM=2, NH=4, NB=6, NF=7, NE=96, NT=16):
    """主の光 2 本（厚みのある筒）+ そこから伸びる炎のたてがみ 4 枚 + 巻きつく帯 6 本 + 流れる細い線 7 本 + 押した瞬間の舌 16 枚 + 火の粉 96 枚。形は全部 材の押し出しが決める。UV0 = (尾 0 → 頭 1, 幅 か 筒の回り) / UV1 = (番号, 乱数) / UV2 = (種類 0 巻きつく帯・1 火の粉・2 細い線・3 舌・4 主の筒・5 たてがみ, 乱数) / UV3 = 乱数 2 つ"""
    r = random.Random(131); V = []; T = []

    def strip(kind, k, n, ns, nw, bias=1.0):
        b = len(V); idn = k / n; q = [round(r.random() * 1000) / 1000 for _ in range(4)]
        for i in range(ns + 1):
            s = i / ns
            for j in range(nw + 1):
                a = 6.283 * idn + 3 * s; V.append([240 * math.cos(a), 240 * math.sin(a), -60 + 260 * s, math.cos(a), math.sin(a), 0, s, (j / nw) ** bias, float(k), q[0], kind, q[1], q[2], q[3], 1, 1, 1, 1])
        for i in range(ns):
            for j in range(nw):
                p = b + i * (nw + 1) + j; w = p + nw + 1; T.extend([[p, w, w + 1], [p, w + 1, p + 1]])
    for kind, n, ns, nw, bias in ((5, NH, 76, 7, 1.0), (4, NM, 72, 14, 1.0), (0, NB, 52, 2, 1.0), (2, NF, 26, 2, 1.0), (3, NT, 16, 4, 1.0), (1, NE, 1, 1, 1.0)):
        for k in range(n):
            strip(kind, k, n, ns, nw, bias)
    return [out.mesh("X5Od", np.array(V, float), np.array(T, np.uint32), loose=True), out.mesh("X5Ell", *ellipsoid()), out.mesh("X5Quad", *quad())]


def ellipsoid(n=20, m=12, sx=330., sy=280., sz=210.):
    V = []; T = []
    for j in range(m + 1):
        ph = math.pi * j / m
        for i in range(n + 1):
            th = 2 * math.pi * i / n; d = (math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)); V.append([d[0] * sx, d[1] * sy, d[2] * sz, *d, i / n, j / m, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1])
    for j in range(m):
        for i in range(n):
            p = j * (n + 1) + i; q = p + n + 1; T.extend([[p, q, q + 1], [p, q + 1, p + 1]])
    return np.array(V, float), np.array(T, np.uint32)


def quad():
    """床の四角（半分 = 100 cm・倍率で大きさを決める）"""
    return np.array([[x * 100, y * 100, 0, 0, 0, 1, (x + 1) / 2, (y + 1) / 2] + [0] * 6 + [1] * 4 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float), np.array([[0, 1, 2], [0, 2, 3]], np.uint32)


# ════ 回復の弾 ════
def bell(s, a, c):
    """見えの式の写し（辺の長さを測るためだけ）"""
    sm = min(s, 1.0); Rr = (1.08 - .34 * c); H = .80 + .42 * c; r = Rr * math.sin(sm * 1.50) / math.sin(1.50); x = H * math.cos(sm * 1.50)
    if s > 1:
        x -= (s - 1) * 1.15; r *= 1 - (s - 1) * .25
    return np.array([x * 100, r * 100 * math.cos(a), r * 100 * math.sin(a)])


def g_jelly(out, M=8, NTH=7, NSH=30):
    """+X = 頭。傘: UV0 = (s 頂 0〜縁 1〜裾 1.3, 角度) UV1 = 辺までの距離 a, b UV2 = (種類 0, c) UV3 = (面の乱数, 殻 0 外・1 外の裏・2 中・3 内) 色 = 辺の種類 / 3 芯 / 4 糸 / 5 欠片 / 6 にじみ"""
    rng = random.Random(23); V = []; T = []

    def tri(pts, shell, lat, rnd):
        P = [bell(s, a, .35) for s, a in pts]; ar = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])); h = [ar / max(np.linalg.norm(P[(i + 2) % 3] - P[(i + 1) % 3]), 1e-6) for i in range(3)]; b = len(V); ri = min(1. / max(sum(1. / max(x, 1e-6) for x in h), 1e-6), 45.) / 100.; sc = sum(q[0] for q in pts) / 3; ac = math.floor((sum(q[1] for q in pts) / 3 / (2 * math.pi) + 1.) * 512 + .5) + .1 + .8 * rnd
        for i, (s, a) in enumerate(pts):
            e = [0., 0., 0.]; e[i] = h[i]; V.append([*P[i], 1, 0, 0, s, a / (2 * math.pi), e[0], e[1], .3 * sc, e[2], ac, shell + ri, *lat, 1])
        T.append([b, b + 1, b + 2])
    rows = [0., .31, .64, 1.]
    for shell in (0, 2, 3):
        m = M if shell < 2 else (6 if shell == 2 else 5); rr = rows if shell < 2 else ([0., .46, 1.] if shell == 2 else [0., .55, 1.]); off = .5 if shell == 3 else 0.; an = lambda i, j: 2 * math.pi * (j + off + (i % 2) * .5) / m; w = math.pi / m
        jt = {(p, q): (rng.uniform(-1, 1), rng.uniform(-1, 1)) for p in range(len(rr)) for q in range(m)}; top = rng.uniform(.04, .09); nw = m * 2; wr = lambda a: a
        # 頂点を不ぞろいに動かす（そろった三角の並び = 測地線ドームに見える）。縁（s = 1）は角だけ動かす = 縁の線が 1 本で通る
        vt = lambda p, q, turn=0.: (rr[p] + (jt[p, q % m][0] * .055 if 0 < p < len(rr) - 1 else 0.), an(p, q) + jt[p, q % m][1] * w * (.42 if p else 0.))
        for j in range(m):
            tri([(0., an(1, j) + w), vt(1, j), vt(1, j + 1)], shell, (0., 1., 1.), rng.random())
        for i in range(1, len(rr) - 1):
            for j in range(m):                               # 上の段の頂点 (i, j) の両わきに下の段の頂点が 1 つずつ
                k0 = j - 1 if i % 2 == 0 else j; lo = [k for k in range(-2, m + 3) if abs(an(i + 1, k) - (an(i, j) - w)) < 1e-6][0]; A, B_, C_ = vt(i, j), vt(i + 1, lo), vt(i + 1, lo + 1); D = vt(i, j + 1)
                tri([A, B_, C_], shell, (0., 1., 1.), rng.random()); tri([A, C_, D], shell, (1., 0., 1.), rng.random())
        if shell < 2:                                        # 裾 = 1 本おきに長さの違う尖り
            i = len(rr) - 1
            for j in range(m):
                A, B_ = vt(i, j), vt(i, j + 1); tri([A, (1. + (.24, .13, .19, .11, .26, .15, .21, .10)[j % 8], (A[1] + B_[1]) / 2 + rng.uniform(-.1, .1)), B_], shell, (1., 0., 1.), rng.random())
    SEG = 26
    for k in range(NTH):
        b = len(V); q = rng.random()
        for i in range(SEG + 1):
            for j in range(3):
                V.append([-300 * i / SEG, 60 * math.cos(k), 60 * math.sin(k), 0, 0, 1, i / SEG, j / 2, float(k), round(q, 3), 4, 0, 0, 0, 1, 1, 1, 1])
        for i in range(SEG):
            for j in range(2):
                p = b + i * 3 + j; T.extend([[p, p + 3, p + 4], [p, p + 4, p + 1]])
    for k in range(NSH):
        b = len(V); q = [round(rng.random(), 3) for _ in range(4)]
        for i in range(3):
            V.append([-200, 100, 0, 0, 0, 1, float(i), 0, float(k), q[0], 5, q[1], q[2], q[3], float(i == 0), float(i == 1), float(i == 2), 1])
        T.append([b, b + 1, b + 2])
    b = len(V)
    for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        V.append([0, x * 100, y * 100, 1, 0, 0, x, y, 0, 0, 6, 0, 0, 0, 1, 1, 1, 1])
    T.extend([[b, b + 1, b + 2], [b, b + 2, b + 3]])
    def gem(o, ax, L, r, m, idn):                            # しべ 1 本 = 両端の尖った細長い結晶（頭側 = 太い）。UV0 = (長さの割合, 番号) UV1 / UV2.y = 辺までの距離 UV2.x = 7 UV3 = (面の乱数, 本の乱数) 色 = 線を描く辺
        ax = n3(ax); h0 = np.array([0, 0, 1.]) if abs(ax[2]) < .8 else np.array([0, 1., 0]); e1 = n3(np.cross(h0, ax)); e2 = np.cross(ax, e1); q = round(rng.random(), 3); a0 = rng.uniform(0, 6.283); ring = lambda t, k: [o + ax * (L * t) + (e1 * math.cos(a0 + 2 * math.pi * i / m) + e2 * math.sin(a0 + 2 * math.pi * i / m)) * (r * k * (1 + .22 * math.sin(i * 2.4 + idn))) for i in range(m)]
        A, B2, a, z = ring(.16, 1.), ring(.58, .80), o, o + ax * L; tris = []
        for i in range(m):
            j2 = (i + 1) % m; f = round(rng.random(), 3); tris += [((a, A[j2], A[i]), (0., .16, .16), (1., 1., 1.), round(rng.random(), 3)), ((A[i], A[j2], B2[j2]), (.16, .16, .58), (1., 0., 1.), f), ((A[i], B2[j2], B2[i]), (.16, .58, .58), (1., 1., 0.), f), ((B2[i], B2[j2], z), (.58, .58, 1.), (1., 1., 1.), round(rng.random(), 3))]
        for P, us, lat, f in tris:
            ar = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])); b = len(V)
            for i in range(3):
                e = [0., 0., 0.]; e[i] = ar / max(np.linalg.norm(P[(i + 2) % 3] - P[(i + 1) % 3]), 1e-6); V.append([*P[i], 1, 0, 0, us[i], idn / 16., e[0], e[1], 7, e[2], f, q, *lat, 1])
            T.append([b, b + 1, b + 2])
    gem(np.array([66., 0, 0]), np.array([-1., .02, .02]), 168., 12.5, 6, 0)
    for k in range(8):
        a = 6.283 * (k + rng.uniform(-.25, .25)) / 8; ra = 15. + 11. * (k % 2) + rng.uniform(-2, 3); u = np.array([0, math.cos(a), math.sin(a)]); gem(np.array([46. - 20. * (k % 2) + rng.uniform(-6, 6), 0, 0]) + u * ra, np.array([-1., 0, 0]) + u * rng.uniform(.16, .36), (118., 78., 98., 66., 126., 72., 88., 80.)[k] * rng.uniform(.92, 1.08), rng.uniform(5.2, 8.4), 5, k + 1)
    V = np.array(V, float); T = np.array(T, np.uint32); key = -V[T].mean(1)[:, 0]; kd = V[T[:, 0], 10]
    key = np.where(kd == 6, -1e6, np.where(kd == 7, -1e5 + key, np.where(kd == 3, -40., key))); T = T[np.argsort(key, kind="stable")]           # にじみ → 頂に近い殻 → 縁
    return [out.mesh("X5Jelly", V, T, loose=True)]


def g_hit(out, N0=40, N2=44, SEG=56, NH=8, NR=4, NS=26, NA=4):
    """当たり: UV2.x = 0 破片 / 1 輪と幕 / 2 昇る粒 / 3 床の光 / 4 巻き付く糸 / 5 昇る光の弧（先と尾の細い筒）"""
    rg = random.Random(7); V = []; T = []; q3 = lambda: [round(rg.random(), 3) for _ in range(4)]
    for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        V.append([x * 330, y * 330, 4, 0, 0, 1, x, y, 0, 0, 3, 0, 0, 0, 1, 1, 1, 1])
    T.extend([[0, 1, 2], [0, 2, 3]])
    for c in range(2):
        b = len(V)
        for i in range(SEG + 1):
            for j in range(NH):
                V.append([0, 0, 0, 1, 0, 0, i / SEG, j / (NH - 1), c, 0, 1, 0, 0, 0, 1, 1, 1, 1])
        for i in range(SEG):
            for j in range(NH - 1):
                p = b + i * NH + j; T.extend([[p, p + NH, p + NH + 1], [p, p + NH + 1, p + 1]])
    for k in range(NR):
        q = q3(); b = len(V)
        for i in range(NS + 1):
            for j in range(2):
                V.append([0, 0, 0, 0, 0, 1, i / NS, j, k, q[0], 4, q[1], q[2], q[3], 1, 1, 1, 1])
        for i in range(NS):
            p = b + 2 * i; T.extend([[p, p + 1, p + 3], [p, p + 3, p + 2]])
    for k in range(NA):                                      # 弧 = 筒（UV0 = 尾 0 → 頭 1, 断面の角）
        b = len(V)
        for i in range(57):
            for j in range(13):
                V.append([0, 0, 0, 0, 0, 1, i / 56, j / 12, k, 0, 5, 0, 0, 0, 1, 1, 1, 1])
        for i in range(56):
            for j in range(12):
                p = b + i * 13 + j; T.extend([[p, p + 13, p + 14], [p, p + 14, p + 1]])
    for (n, kd) in ((N0, 0), (N2, 2)):
        for k in range(n):
            q = q3(); b = len(V)
            for (u, v) in ((1, 0), (0, 1), (0, 0)):
                V.append([0, 0, 0, 0, 0, 1, u, v, k, q[0], kd, q[1], q[2], q[3], 1, 1, 1, 1])
            T.append([b, b + 1, b + 2])
    return [out.mesh("X5Hit", np.array(V, float), np.array(T, np.uint32), loose=True)]


# ════ 冷気と粉（場の副と地の層）・弾の飛んだ跡・弾の出る瞬間と溜め ════
def _quad(V, T, uv1, kind, r1, r2, r3, a=1.0):
    """板 1 枚: UV0 = 角（-1〜1）・場所は材の押し出しが決める（UV1 = 中心 か 番号）"""
    b = len(V)
    for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        V.append([uv1[0] if kind != 9 else 0, uv1[1] if kind != 9 else 0, 10, 0, 0, 1, u, v, uv1[0], uv1[1], kind, r1, r2, r3, 1, 1, 1, a])
    T.extend([[b, b + 1, b + 2], [b, b + 2, b + 3]])


def g_vap(out, NC=52, NF=120, NM=170, NG=96):
    """場の冷気と粉: UV2.x = 0 床を這う冷気 / 1 凍る波の先の粉 / 2 杭の根元の粉 / 3 漂う氷の粒 / 4 溜め（中心へ集まる細い光）/ 5 凍る瞬間の閃き / 6 杭が飛び出す時に飛び散る氷のかけら。UV1 = 中心 cm・UV2.y と UV3 = 乱数・色 A = 杭の飛び出す時刻 (te - 1.2) ÷ 0.4"""
    rg = random.Random(41); V = []; T = []; q = lambda: [round(rg.random(), 3) for _ in range(3)]; rec = [k for k in spike_rec() if k["tier"] == 0 or (k["tier"] == 1 and rg.random() < .45)]; big = [(k["bx"], k["by"]) for k in rec if k["tier"] == 0]
    for k in range(NC):                                      # 這う冷気: 半分は縁のそば・半分は大きい杭のそば
        if k % 2 and big:
            bx, by = big[(k // 2) % len(big)]; a = rg.uniform(0, 6.283); d = rg.uniform(60, 190); x, y = bx + math.cos(a) * d, by + math.sin(a) * d
        else:
            a = 2.39996 * k + rg.uniform(-.3, .3); d = FIELD_CM * rg.uniform(.58, .95); x, y = math.cos(a) * d, math.sin(a) * d
        l = math.hypot(x, y); m = min(1.0, FIELD_CM * .95 / max(l, 1)); _quad(V, T, (round(x * m, 1), round(y * m, 1)), 0, *q())
    for k in range(NF):                                      # 凍る波の先
        a = 2.39996 * k; d = FIELD_CM * (.10 + .86 * math.sqrt((k + .5) / NF)); _quad(V, T, (round(math.cos(a) * d, 1), round(math.sin(a) * d, 1)), 1, *q())
    for k in rec:                                            # 杭の根元の粉
        for j in range(10 if k["tier"] == 0 else 5):
            a = rg.uniform(0, 6.283); d = float(k["br"]) * float(k["rmx"]) * rg.uniform(.6, 1.3); _quad(V, T, (round(k["bx"] + math.cos(a) * d, 1), round(k["by"] + math.sin(a) * d, 1)), 2, *q(), a=min(max((float(k["te"]) - 1.2) / .4, 0), 1))
    for k in rec:                                            # 飛び散る氷のかけら（放物線・床で消える）
        for j in range(9 if k["tier"] == 0 else 4):
            a = rg.uniform(0, 6.283); d = float(k["br"]) * float(k["rmx"]) * rg.uniform(.3, .9); _quad(V, T, (round(k["bx"] + math.cos(a) * d, 1), round(k["by"] + math.sin(a) * d, 1)), 6, *q(), a=min(max((float(k["te"]) - 1.2) / .4, 0), 1))
    for k in range(NM):
        a = rg.uniform(0, 6.283); d = FIELD_CM * .97 * math.sqrt(rg.random()); _quad(V, T, (round(math.cos(a) * d, 1), round(math.sin(a) * d, 1)), 3, *q())
    for k in range(NG):
        a = 2.39996 * k; _quad(V, T, (round(math.cos(a) * 100, 1), round(math.sin(a) * 100, 1)), 4, *q())
    _quad(V, T, (0.0, 0.0), 5, .5, .5, .5); out.note("vap", dict(quads=len(T) // 2, spikes=len(rec)))
    return [out.mesh("X5Vap", np.array(V, float), np.array(T, np.uint32), loose=True)]


def _strip(V, T, n, id_, kind, r, a=1.0):
    b = len(V)
    for i in range(n + 1):
        for j in range(2):
            V.append([0, 0, 0, 0, 0, 1, round(i / n, 5), j, id_, r[0], kind, r[1], r[2], r[3], 1, 1, 1, a])
    for i in range(n):
        p = b + 2 * i; T.extend([[p, p + 1, p + 3], [p, p + 3, p + 2]])


def g_wake(out, NT=7, NS=150, NV=2, NM=46):
    """弾の飛んだ跡: UV2.x = 0 細い光の糸 / 1 薄い膜の帯 / 2 置いて行かれる粒。UV0 = (後ろへの割合, 幅)。道 = 材の数 A0〜A7（いま → 0.5 秒前の場所）"""
    rg = random.Random(23); V = []; T = []; q = lambda: [round(rg.random(), 3) for _ in range(4)]
    for k in range(NT):
        _strip(V, T, NS, k, 0, q())
    for k in range(NV):
        _strip(V, T, NS, k, 1, q())
    for k in range(NM):
        a = q(); _quad(V, T, (k, a[0]), 2, a[1], a[2], a[3])
    return [out.mesh("X5Wake", np.array(V, float), np.array(T, np.uint32), loose=True)]


def g_cast(out, NP_=15, SEG=72, NK=34, NT=8, NS=18):
    """弾の出る瞬間と溜め（+X = 撃つ向き）: UV2.x = 0 開く花びらの結晶 / 1 よじれた輪 2 本 / 2 前へ散る火の粉 / 3 閃き / 4 溜め = 巻き込まれる糸 / 5 溜めの小さな結晶（正二十面体）"""
    rg = random.Random(29); V = []; T = []; q = lambda: [round(rg.random(), 3) for _ in range(4)]
    for k in range(NP_):                                     # 細い結晶 = 両端のとがった四角の柱（8 つの面）
        a = q()
        for f in range(4):
            for tip in (0.0, 1.0):
                b = len(V)
                for (u, v) in ((tip, 0), (.30, -1), (.30, 1)):
                    V.append([0, 0, 0, 0, 0, 1, u, v, k * 4 + f, a[0], 0, a[1], a[2], a[3], 1, 1, 1, 1])
                T.append([b, b + 1, b + 2] if tip > .5 else [b, b + 2, b + 1])
    for c in range(2):
        _strip(V, T, SEG, c, 1, q())
    for k in range(NK):
        a = q(); _quad(V, T, (k, a[0]), 2, a[1], a[2], a[3])
    _quad(V, T, (0, 0), 3, .5, .5, .5)
    for k in range(NT):
        _strip(V, T, NS, k, 4, q())
    g = (1 + 5 ** .5) / 2; P = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float); P /= np.linalg.norm(P[0])
    for f in ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)):
        b = len(V); a = q(); n = P[list(f)].mean(0); n /= np.linalg.norm(n)
        for i, (u, v) in zip(f, ((1, 0), (0, 1), (0, 0))):
            V.append([*(P[i] * 100), *n, u, v, 0, a[0], 5, a[1], a[2], a[3], 1, 1, 1, 1])
        T.append([b, b + 1, b + 2])
    return [out.mesh("X5Cast", np.array(V, float), np.array(T, np.uint32), loose=True)]


# ════ 壁 ════
HALF, WN, NN = 700.0, 280.0, 5


JAG = (3.0, 8.6, 1.2, 6.4, 9.6, 2.2, 7.4, 0.8, 5.2, 9.0, 1.8, 6.8)      # 割れ口の形（隣が割れて無くなった側）: 高さ 44 cm ごとの引っこみ cm（0〜10 = 当たりと見えの差 ±10 cm の中）。🔴 材の式 WALL の表 jg5 と同じ並び


def jag(z, k):
    """割れ口の引っこみ cm = 折れ線（節の境の番号と前 / 後ろで始まりをずらす）。k = 境の番号 × 5 + 後ろの面なら 3"""
    u = max(z, 0.) / 44.; i = int(u); return JAG[(i + k) % 12] + (JAG[(i + 1 + k) % 12] - JAG[(i + k) % 12]) * (u - i)


def g_wall(out, seed=11, BEV=9.0, R=560.0):
    """節 5 つ（原点 = 節の中心・床の高さ）。頂の表 = 当たりと同じ wall_crest.py。UV0 = 辺までの距離 a, b / UV1 = (c, 面の乱数) / UV2 = 辺の明るさ a, b / UV3 = (類 1 前・0 後ろ・0.75 稜・0.25 端・0.5 床の光, 辺の明るさ c) / 色 = (乱数, 頂までの割合, 端の左右・固まる順, 節の番号 ÷ 4)"""
    X = runpy.run_path(VFX + "/x2_meshes.py"); WC = runpy.run_path(VFX + "/wall_crest.py"); NOTCH, CELLS, PK, HG = WC["NOTCH"], WC["CELLS"], WC["peaks"](), WC["height"]; rg = random.Random(seed); H = lambda y: HG(y / 100.) * 100.; P = []; allv = []

    def dep(up):
        return 60. - rg.uniform(1., 11.), (1. if up else -1.) * rg.uniform(34., 80.)

    def add(y, z, up, kd):                                   # (y, z, 前 = (奥行き, 仮の出っ張り), 後ろ, 種類)
        P.append((y, z, dep(up), dep(not up), kd)); return len(P) - 1
    border = []
    for b in range(NN + 1):
        y = -HALF + b * WN; h = H(y) - BEV; fr = (.52,) if h < 330 else ((.40,) if b % 2 else (.60,)); en = 0. if 0 < b < NN else (-1. if b == 0 else 1.); fr = fr if en == 0. else (.27, .62); ox = (0.,) * 4 if en == 0. else (en * 8., -en * 7., en * 6.5, -en * 8.)      # ox = 端の折れ（外へ + 内へ −・cm）
        border.append([add(y + ox[0], 0., b % 2 == 0, "f")] + [add(y + ox[1 + i], h * (f + rg.uniform(-.03, .03)), (b + i) % 2 == 1, "m") for i, f in enumerate(fr)] + [add(y + ox[3], h, b % 2 == 0, "n")])
    wt = {}

    def ew(i, j):
        k = (min(i, j), max(i, j))
        if k not in wt:
            wt[k] = rg.uniform(.10, 1.0) ** 1.6
        return wt[k]
    res = []
    for nd in range(NN):
        y0 = -HALF + nd * WN; y1 = y0 + WN; ks = [k for k in range(len(CELLS)) if CELLS[k][0] == nd]; ids = list(border[nd]) + list(border[nd + 1]); cr = [border[nd][-1]]
        for k in ks:
            i = add(PK[k][0] * 100, PK[k][1] * 100 - BEV, True, "p"); ids.append(i); cr.append(i)
            if k != ks[-1]:
                i = add(NOTCH[k + 1][0] * 100, NOTCH[k + 1][1] * 100 - BEV, False, "n"); ids.append(i); cr.append(i)
        cr.append(border[nd + 1][-1]); ids.append(add(y0 + WN * (.5 + rg.uniform(-.10, .10)), 0., nd % 2 == 1, "f"))
        for k in ks:                                         # 中の点 = 歯 1 つに 1〜2 個
            py, pz = PK[k][0] * 100, PK[k][1] * 100
            for f in ((.66, .30) if pz > 420 and CELLS[k][1] > 1.5 else (.50,)):
                y = min(max(py + rg.uniform(-34, 34) + (28 if f < .4 else -10) * (1 if k % 2 else -1), y0 + 62), y1 - 62); z = (H(y) - BEV) * (f + rg.uniform(-.05, .05))
                if all((y - P[q][0]) ** 2 + (z - P[q][1]) ** 2 > 74. ** 2 for q in ids):
                    ids.append(add(y, z, rg.random() < .5, "m"))
        poly = [(P[i][0], P[i][1]) for i in cr] + [(y1, 0.), (y0, 0.)]
        tri = [tuple(ids[q] for q in t) for t in X["_delaunay"]([(P[i][0], P[i][1]) for i in ids]) if X["_in_poly"](poly, sum(P[ids[q]][0] for q in t) / 3, sum(P[ids[q]][1] for q in t) / 3)]; V = []; T = []; yc = (y0 + y1) / 2

        def put(A, B, C, nv, rnd, kind, rnd2, w=(0., 0., 0.), sd=0., d3=None):
            A, B, C = (np.array(q, float) for q in (A, B, C)); ar = np.linalg.norm(np.cross(B - A, C - A)); h = d3 or (ar / max(np.linalg.norm(C - B), 1e-6), ar / max(np.linalg.norm(C - A), 1e-6), ar / max(np.linalg.norm(B - A), 1e-6)); b = len(V)
            for i, q in enumerate((A, B, C)):
                e = [0., 0., 0.]; e[i] = h[i]
                if d3:
                    e = list(d3)
                V.append([*q, *nv, e[0], e[1], e[2], rnd, w[0], w[1], kind, w[2], rnd2, min(max(q[2] / max(H(q[1] + yc), 1.), 0.), 1.), sd, nd / 4.])
            T.append([b, b + 1, b + 2])
        for front in (1, 0):
            sg = 1. if front else -1.; q = 2 if front else 3
            for t in tri:
                pa, pb, pc = [(sg * P[i][q][0], P[i][0] - yc, P[i][1]) for i in t]; va, vb, vc = [np.array((sg * (60. + P[i][q][1]), P[i][0] - yc, P[i][1])) for i in t]; nv = n3(np.cross(vb - va, vc - va)); nv = nv if nv[0] * sg > 0 else -nv
                w = (ew(t[1], t[2]), ew(t[0], t[2]), ew(t[0], t[1])); zc = (pa[2] + pb[2] + pc[2]) / 1500.      # 面の重心の高さ（固まる順）
                if front:
                    put(pa, pb, pc, nv, rg.random(), 1., rg.random(), w, zc)
                else:
                    put(pa, pc, pb, nv, rg.random(), 0., rg.random(), (w[0], w[2], w[1]), zc)
            fl = sorted([i for i in ids if P[i][4] == "f"], key=lambda i: P[i][0])
            for i, j in zip(fl, fl[1:]):                     # 床の下 35 cm の裾（坂や段で下に隙間が見えない）
                A, B = (sg * P[i][q][0], P[i][0] - yc, 0.), (sg * P[j][q][0], P[j][0] - yc, 0.); C, D = (B[0], B[1], -35.), (A[0], A[1], -35.); r1, r2 = rg.random(), rg.random()
                put(A, B, C, (sg, 0, 0), r1, float(front), r2, d3=(99., 99., 99.)); put(A, C, D, (sg, 0, 0), r1, float(front), r2, d3=(99., 99., 99.))
        for t3 in T:                                          # 面の重心の横の位置 = 当たりの光が「面ごと」に渡る（類の欄 = 類 + 2 × (y + 150)）
            cy = round(sum(V[q][1] for q in t3) / 3.)
            for q in t3:
                V[q][12] += 2. * (cy + 150.)
        for i, j in zip(cr, cr[1:]):
            a, b = P[i], P[j]; ca, cb = (0., a[0] - yc, a[1] + BEV), (0., b[0] - yc, b[1] + BEV); sl = math.atan2(b[1] - a[1], b[0] - a[0])
            for front in (1, 0):
                sg = 1. if front else -1.; q = 2 if front else 3; ea, eb = (sg * a[q][0], a[0] - yc, a[1]), (sg * b[q][0], b[0] - yc, b[1]); nv = n3((sg * .55, -math.sin(sl), math.cos(sl))); r1, r2 = rg.random(), rg.random(); put(ea, eb, cb, nv, r1, .75, r2, (.8, 0., .9)); put(ea, cb, ca, nv, r1, .75, r2, (.8, .0, 0.))
        for bi, yb, sd in ((nd, -WN / 2, 0.), (nd + 1, WN / 2, 1.)):
            if bi not in (0, NN):
                continue
            col = [P[i] for i in border[bi]]; nv0 = -1. if sd < .5 else 1.
            for a, b in zip(col, col[1:]):
                ya5, yb5 = a[0] - yc, b[0] - yc; A, B, C, D = (a[2][0], ya5, a[1]), (-a[3][0], ya5, a[1]), (-b[3][0], yb5, b[1]), (b[2][0], yb5, b[1]); t = rg.uniform(-.55, .55); put(A, B, C, n3((t, nv0, .35)), rg.random(), .25, rg.random(), (.6, .4, .3), sd); put(A, C, D, n3((-t, nv0, -.1)), rg.random(), .25, rg.random(), (.3, .6, .4), sd)
            a = col[-1]; yb5 = a[0] - yc; put((a[2][0], yb5, a[1]), (-a[3][0], yb5, a[1]), (0., yb5, a[1] + BEV), n3((0., nv0, .2)), rg.random(), .25, rg.random(), (.8, .8, .3), sd)

        # 割れ口 = 前の面と後ろの面を結ぶ、刻んだ割れ面（類 0.35 = 隣が割れて無くなった側だけ見える）。前と後ろの辺は式の切り取りと同じ折れ線・中ほどの 2 本は出入りする
        def xat(y, z, front):                                 # 面の上の奥行き（節の中の座標 y）
            sg = 1. if front else -1.; q = 2 if front else 3; best = None
            for t in tri:
                a, b, c = [np.array((P[i][0] - yc, P[i][1])) for i in t]; M = np.array([b - a, c - a]).T; dt = np.linalg.det(M)
                if abs(dt) < 1e-6:
                    continue
                u, v = np.linalg.solve(M, np.array((y, z)) - a); e = max(-u, -v, u + v - 1.)
                if best is None or e < best[0]:
                    best = (e, sg * (P[t[0]][q][0] * (1 - u - v) + P[t[1]][q][0] * u + P[t[2]][q][0] * v))
            return best[1]
        for bi, sd in ((nd, 0.), (nd + 1, 1.)):
            if bi in (0, NN):
                continue                                      # 壁の自然な端 = 今までの蓋
            s_ = 1. if sd < .5 else -1.; yb = -s_ * WN / 2; top = H(yb + yc) - BEV; zs = [44. * i for i in range(int(top / 44.) + 1)]; zs = zs + [top] if top - zs[-1] > 12. else zs[:-1] + [top]; rows = []
            for q, z in enumerate(zs):
                yf, yk = yb + s_ * jag(z, bi * 5), yb + s_ * jag(z, bi * 5 + 3); xf, xk = xat(yf, z, True), xat(yk, z, False); o1, o2 = rg.uniform(-7., 10.), rg.uniform(-7., 10.)
                if q == len(zs) - 1:
                    o1, o2 = rg.uniform(1., 6.), rg.uniform(1., 6.)
                rows.append([np.array((xf, yf, z)), np.array((xf * .36 + rg.uniform(-9, 9), yb + s_ * o1, z + rg.uniform(-14, 14) * (0 < q < len(zs) - 1))), np.array((xk * .36 + rg.uniform(-9, 9), yb + s_ * o2, z + rg.uniform(-14, 14) * (0 < q < len(zs) - 1))), np.array((xk, yk, z))])
            for a, b in zip(rows, rows[1:]):
                for c in range(3):
                    A, B, C, D = a[c], a[c + 1], b[c + 1], b[c]
                    for t3 in (((A, B, C), (A, C, D)) if rg.random() < .5 else ((A, B, D), (B, C, D))):
                        nv = n3(np.cross(t3[1] - t3[0], t3[2] - t3[0])); nv = nv if nv[1] * -s_ > 0 else -nv; put(*t3, nv, rg.random(), .35, rg.random(), (.5, .5, .5), sd)
            for q in range(9):                                # 割れ口から外へ残った小さな刃（出っ張りは 10 cm まで = 当たりと見えの差の中）
                z = top * (q + rg.uniform(.15, .85)) / 9.; f = min(int(z / 44.), len(rows) - 2); u = (z - rows[f][0][2]) / max(rows[f + 1][0][2] - rows[f][0][2], 1.); u = min(max(u, 0.), 1.); fr = q % 3 != 1; e = 0 if fr else 3
                bs = rows[f][e] * (1 - u) + rows[f + 1][e] * u; h_ = rg.uniform(9., 26.); w_ = rg.uniform(8., 20.) * (1. if fr else -1.); tip = np.array((bs[0] - w_ * rg.uniform(.1, .6), yb - s_ * rg.uniform(4.5, 9.6), z + h_ * rg.uniform(.3, 1.1)))
                Q = [bs + np.array((0., 0., -h_ * .55)), bs + np.array((0., s_ * 2., h_ * .55)), np.array((bs[0] - w_, yb + s_ * 4., z))]
                for i3, j3 in ((0, 1), (1, 2), (2, 0)):
                    nv = n3(np.cross(Q[j3] - Q[i3], tip - Q[i3])); mid = (Q[0] + Q[1] + Q[2]) / 3.; nv = nv if np.dot(nv, (Q[i3] + Q[j3] + tip) / 3. - mid) > 0 else -nv; put(Q[i3], Q[j3], tip, nv, rg.random(), .35, rg.random(), (.9, .9, .4), sd)
            pt = np.array((0., yb, top + BEV)); a = rows[-1]
            for c in range(3):
                nv = n3(np.cross(a[c + 1] - a[c], pt - a[c])); nv = nv if nv[1] * -s_ > 0 else -nv; put(a[c], a[c + 1], pt, nv, rg.random(), .35, rg.random(), (.5, .5, .5), sd)

        def band(a, b, ua, ub, nr=7):
            k0 = len(V)
            for r in range(nr + 1):
                u = R * (r / nr) ** 1.5
                for (x, y, dx, dy, w) in ((*a, ua), (*b, ub)):
                    V.append([x + dx * u, y + dy * u, 6.0, 0, 0, 1, u, w, 999., .5, dx, dy, .5, 0., .5, 0., .5, nd / 4.])
            for r in range(nr):
                q = k0 + r * 2; T.extend([[q, q + 1, q + 3], [q, q + 3, q + 2]])
        for sg in (1., -1.):
            for j in range(4):
                ya, yb = -WN / 2 + WN * j / 4., -WN / 2 + WN * (j + 1) / 4.; band((sg * 52., ya, sg, 0.), (sg * 52., yb, sg, 0.), ya + yc, yb + yc)
        for on, yb, dr in ((nd == 0, -WN / 2, -1.), (nd == NN - 1, WN / 2, 1.)):
            if not on:
                continue
            band((-52., yb, 0., dr), (52., yb, 0., dr), yb + yc - 52., yb + yc + 52.)
            for sg in (1., -1.):
                for j in range(4):
                    a0, a1 = math.pi / 2 * j / 4., math.pi / 2 * (j + 1) / 4.; band((sg * 52., yb, sg * math.cos(a0), dr * math.sin(a0)), (sg * 52., yb, sg * math.cos(a1), dr * math.sin(a1)), yb + yc + 52. + 20 * j, yb + yc + 72. + 20 * j)
        res.append(out.mesh("X5Wall_%d" % nd, np.array(V, float), np.array(T, np.uint32))); allv.append((yc, np.array(V, float), np.array(T, int)))
    res.append(out.tex("X5WlR", wall_pic(allv, H, n3((.35, .62, .70))))); return res


def wall_pic(allv, H, kl, W=1024, Hh=384, ss=2):
    """床に映す壁の絵（横 14.4 m × 縦 5.2 m・上が頂）: R = 面の明るさ（面の中ほどほど深い）/ G = 稜線 / B = 壁の在る所 / A = 頂の淡さ"""
    w, h = W * ss, Hh * ss; im = np.zeros((h, w, 4)); Y = (np.arange(w) + .5) / w * 1440. - 720.; Z = (1. - (np.arange(h) + .5) / h) * 520.; crest = np.array([H(y) if abs(y) <= HALF else 0. for y in Y]); im[..., 2] = Z[:, None] < crest[None]; im[..., 0] = .62; im[..., 1] = np.exp(-((Z[:, None] - crest[None] + 5.) / 5.) ** 2) * .8; ss_ = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    for yc, V, T in allv:
        for t in T:
            q = V[t]
            if q[0, 12] < 1.5 or abs(q[0, 12] % 2. - 1.) > .01 or q[:, 2].min() < -1.:
                continue
            u = (q[:, 1] + yc + 720.) / 1440. * w; v = (1. - q[:, 2] / 520.) * h; x0, x1, y0, y1 = int(max(u.min(), 0)), int(min(u.max() + 2, w)), int(max(v.min(), 0)), int(min(v.max() + 2, h)); X_, Y_ = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            dt = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2])
            if abs(dt) < 1e-6:
                continue
            a = ((v[1] - v[2]) * (X_ - u[2]) + (u[2] - u[1]) * (Y_ - v[2])) / dt; b = ((v[2] - v[0]) * (X_ - u[2]) + (u[0] - u[2]) * (Y_ - v[2])) / dt; L = np.stack([a, b, 1 - a - b]); ok = L.min(0) >= 0; e = L * np.array([q[0, 6], q[1, 7], q[2, 8]])[:, None, None]; k = e.argmin(0); d = e.min(0); we = np.array([q[0, 10], q[0, 11], q[0, 13]])[k]
            s5 = np.clip(.30 + .50 * float(np.dot(q[0, 3:6], kl)) + .60 * (q[0, 14] - .5), 0, 1) * (.98 - .46 * ss_(3., 54., d)); ln = np.exp(-(d / 2.6) ** 2) * (.30 + .70 * ss_(.42, .80, we)); r = im[y0:y1, x0:x1]; r[..., 0] = np.where(ok, s5, r[..., 0]); r[..., 1] = np.where(ok, ln, r[..., 1]); r[..., 3] = np.where(ok, ss_(.58, 1., Z[y0:y1, None] / np.maximum(crest[None, x0:x1], 1.)), r[..., 3])
    return im.reshape(Hh, ss, W, ss, 4).mean((1, 3))


def clip2(poly, n, d):
    o = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; fa, fb = np.dot(n, a) - d, np.dot(n, b) - d
        if fa <= 0:
            o.append(a)
        if fa * fb < 0:
            o.append(a + (b - a) * (fa / (fa - fb)))
    return o


def clipt(poly, n, d, tag):
    """半平面 n·p ≤ d で凸多角形を切る。poly = [(点, その点から始まる辺の札)]・新しい辺には tag"""
    o = []; m = len(poly)
    for i in range(m):
        (a, ta), (b, _) = poly[i], poly[(i + 1) % m]; fa, fb = np.dot(n, a) - d, np.dot(n, b) - d
        if fa <= 0:
            o.append((a, ta))
            if fb > 0:
                o.append((a + (b - a) * (fa / (fa - fb)), tag))
        elif fb <= 0:
            o.append((a + (b - a) * (fa / (fa - fb)), ta))
    return [o[i] for i in range(len(o)) if np.linalg.norm(o[(i + 1) % len(o)][0] - o[i][0]) > 1e-3]


def g_brk(out, seed=5):
    """壁の節が割れる網（2026-12-24 作り直し）: 当たった点から放射の割れ目が走り、長いくさびが斜めに折れる = 先の尖った細長い破片。近いほど細かい。
    破片の外の面は壁の面そのもの（稜線をまたいで持っていく・壁の材と同じ値）= 割れても同じ結晶に見える。
    UV0 = 辺までの距離 a, b / UV1 = (c, 破片の縁までの距離) / UV2 = (中心 y と乱数 2, 中心 z と面の乱数) / UV3 = (中心 x・種類・前か・乱数, 半径 + 1000 × 節)・色 = (稜の明るさ 3 つ, 頂までの割合)。
    種類 0 外の面・1 割れ口（a = 厚みの割合 0 外 → 1 中・b = 辺に沿う cm・c = 厚み cm）・2 裏の面・3 細かい欠片・4 光の粉・5 閃き・6 きらめき（4〜6 は四角・色の r・g = 角の場所）。
    当たった点 = 節の真ん中・高さ 1.4 m（式の中の IMP と同じ・機体の弾の高さ）"""
    WC = runpy.run_path(VFX + "/wall_crest.py"); HG = WC["height"]; g = np.random.default_rng(seed); res = []; cnt = []; imp = np.array([0., 140.])

    def area(q):
        x = np.array(q); return abs(np.sum(x[:, 0] * np.roll(x[:, 1], -1) - np.roll(x[:, 0], -1) * x[:, 1])) / 2

    def two(q, n, o):
        return [h for h in (clip2(q, n, np.dot(n, o)), clip2(q, -n, -np.dot(n, o))) if len(h) >= 3 and area(h) > 1.]

    def crack(box, M, k):                                     # 割れ目の地図
        todo = [box]; a0 = g.uniform(0, math.pi)
        for i in range(M):                                    # 当たった点を通る長い線
            a = a0 + math.pi * (i + g.uniform(-.30, .30)) / M; n = np.array([-math.sin(a), math.cos(a)]); todo = [h for q in todo for h in two(q, n, imp + n * g.normal(0, 1.6))]
        done = []
        while todo:
            q = todo.pop(); x = np.array(q); c = x.mean(0); e = c - imp; d = np.linalg.norm(e); e = e / max(d, 1e-6); t = np.array([-e[1], e[0]]); lr, lt = np.ptp(x @ e), np.ptp(x @ t); tg = (90. + 4300. * min(d / 270., 1.5) ** 1.45) * k * math.exp(g.normal(0, .55))
            if area(q) <= max(tg, 60.) or len(done) + len(todo) > 230:
                done.append(q); continue
            if lr > lt * g.uniform(1.25, 2.9):                # 長い = 斜めに折る（向きは円に沿う線から ±35°）
                a = math.radians(g.normal(0, 22)); n = e * math.cos(a) + t * math.sin(a); o = c + e * (lr * g.uniform(-.26, .16))
            else:                                             # 太い = もう 1 本、当たった点のそばから走る線で割る
                o = c + t * (lt * g.uniform(-.20, .20)); f = o - (imp + t * g.normal(0, 3. + .07 * d)); f = f / max(np.linalg.norm(f), 1e-6); n = np.array([-f[1], f[0]])
            h = two(q, n, o)
            if len(h) < 2 or min(area(h[0]), area(h[1])) < 32.:
                done.append(q); continue
            todo += h
        return done

    class Grab:                                               # 壁の網の面をそのまま受け取る（割れた瞬間も、同じ面・同じ調子に見える）
        F = {}

        def mesh(s, nm, V, T, loose=False):
            s.F[int(nm[-1])] = (V, T); return nm

        def tex(s, nm, a):
            return nm
    G = Grab(); g_wall(G)
    for nd in range(NN):
        yc = -HALF + nd * WN + WN / 2; V = []; T = []; npc = 0; WV, WT = G.F[nd]

        def pk(c, R, kd, fr, rnd, rn2, r0):
            q = lambda v, k, m: float(min(max(int(round(v * k)), 0), m)); return [q(c[1] + 256., 4., 2047) + 2048. * q(rn2, 255., 255), q(c[2], 4., 4095) + 4096. * q(rnd, 255., 255), q(c[0] + 128., 2., 511) + 512. * kd + 4096. * fr + 8192. * q(r0, 31., 31), min(R, 990.) + 1000. * nd]

        def tri(P3, D, E, kd, fr, c, R, rnd, rn2, r0, w=(0., 0., 0.), nw=None):      # 点 3 つ・縁までの距離・e（3 つずつ）
            A, B, C = P3; m = n3(np.cross(B - A, C - A)); o = [0, 1, 2]
            if np.linalg.norm(np.cross(B - A, C - A)) < 1e-3:
                return
            if np.dot(m, (A + B + C) / 3 - c) < 0 if nw is None else np.dot(m, nw) < 0:
                o = [0, 2, 1]; m = -m
            b = len(V); k4 = pk(c, R, kd, fr, rnd, rn2, r0)
            for i in o:
                q = P3[i]; V.append([*q, *(m if nw is None else nw), *E[i][:2], E[i][2], D[i], *k4, *w, min(max(q[2] / max(HG(min(max((q[1] + yc) / 100., -7.), 7.)) * 100., 1.), 0.), 1.)])
            T.append([b, b + 2, b + 1])                       # 🔴 UE の表 = 巻きが法線と逆（杭・かけらと同じ）
        for fr, M, k in ((1., 8, 1.), (0., 5, 2.6)):          # 前の殻 / 後ろの殻（粗く）
            fs = [WV[t] for t in WT if WV[t][0, 12] >= 1.5 and abs(WV[t][0, 12] % 2. - fr) < .01 and WV[t][:, 2].min() > -1.]; s0 = 1. if fr > .5 else -1.; ec = {}
            for i, W3 in enumerate(fs):
                for j in range(3):
                    ec.setdefault(tuple(sorted((tuple(np.round(W3[j, 1:3], 1)), tuple(np.round(W3[(j + 1) % 3, 1:3], 1))))), []).append((i, j))
            rim = {v[0] for v in ec.values() if len(v) == 1}; pl = []
            for W3 in fs:
                fn = np.cross(W3[1, :3] - W3[0, :3], W3[2, :3] - W3[0, :3]); fd = np.dot(fn, W3[0, :3]); Mi = np.linalg.inv(np.array([W3[1, 1:3] - W3[0, 1:3], W3[2, 1:3] - W3[0, 1:3]]).T); pl.append((fn, fd, Mi))
            zt = max(W3[:, 2].max() for W3 in fs) + 5.
            for cell in crack([np.array(q, float) for q in ((-WN / 2 - 1, -1.), (WN / 2 + 1, -1.), (WN / 2 + 1, zt), (-WN / 2 - 1, zt))], M, k):
                cc = np.mean(cell, 0); hp = []                # 破片の辺 = 半平面（外向き）
                for i in range(len(cell)):
                    a, b = cell[i], cell[(i + 1) % len(cell)]; n = np.array([(b - a)[1], -(b - a)[0]]); n = n / max(np.linalg.norm(n), 1e-9); n = -n if np.dot(n, cc - a) > 0 else n; hp.append((n, np.dot(n, a)))
                sub = []; seg = []
                for i, W3 in enumerate(fs):
                    q = [(W3[j, 1:3].copy(), ("f", i, j)) for j in range(3)]
                    for h, (n, d) in enumerate(hp):
                        q = clipt(q, n, d, ("c", h))
                        if len(q) < 3:
                            break
                    if len(q) >= 3 and area([p_ for p_, _ in q]) > .8:
                        sub.append((i, q)); seg += [(q[j][0], q[(j + 1) % len(q)][0]) for j in range(len(q)) if q[j][1][0] == "c" or (q[j][1][1], q[j][1][2]) in rim]
                if not sub:
                    continue
                Ar = [area([p_ for p_, _ in q]) for _, q in sub]; c2 = sum(np.mean([p_ for p_, _ in q], 0) * w_ for (_, q), w_ in zip(sub, Ar)) / sum(Ar); xf = lambda i, p_: (pl[i][1] - pl[i][0][1] * p_[0] - pl[i][0][2] * p_[1]) / pl[i][0][0]; R = max(np.linalg.norm(p_ - c2) for _, q in sub for p_, _ in q); th = min(max(R * .30, 3.5), 16.) * g.uniform(.8, 1.25); sh = g.uniform(.80, .95); tl = g.uniform(-.25, .25, 2); r0 = g.random()
                xo = sum(np.mean([xf(i, p_) for p_, _ in q]) * w_ for (i, q), w_ in zip(sub, Ar)) / sum(Ar); c3 = np.array([xo - s0 * th * .5, *c2]); inn = lambda i, p_: np.array([xf(i, p_) - s0 * (th + np.dot(tl, p_ - c2) * .35), *(c2 + (p_ - c2) * sh)]); ci = np.array([xo - s0 * th * 1.35, *c2]); npc += 1

                def ds(p_):                                   # 破片の縁までの距離
                    r = 1e9
                    for a, b in seg:
                        u = b - a; r = min(r, np.linalg.norm(p_ - a - u * min(max(np.dot(p_ - a, u) / max(np.dot(u, u), 1e-9), 0.), 1.)))
                    return r
                for (i, q) in sub:
                    W3 = fs[i]; Mi = pl[i][2]; h3 = (W3[0, 6], W3[1, 7], W3[2, 8]); w3 = (W3[0, 10], W3[0, 11], W3[0, 13]); nw = W3[0, 3:6]; rnd, rn2 = W3[0, 9], W3[0, 14]

                    def ev(p_):
                        u, v = Mi @ (p_ - W3[0, 1:3]); return ((1 - u - v) * h3[0], u * h3[1], v * h3[2])
                    P_ = [p_ for p_, _ in q]; m = np.mean(P_, 0); ring = []
                    for j in range(len(q)):                   # 縁までの距離が折れる所で辺を分ける
                        st = [(P_[j], ds(P_[j])), (P_[(j + 1) % len(q)], ds(P_[(j + 1) % len(q)]))]
                        for _ in range(3):
                            nx = [st[0]]
                            for (a, da), (b, db) in zip(st, st[1:]):
                                h = (a + b) / 2; dh = ds(h)
                                if abs(dh - (da + db) / 2) > .5 and np.linalg.norm(b - a) > 4.:
                                    nx.append((h, dh))
                                nx.append((b, db))
                            st = nx
                        ring += st[:-1]
                    dm = ds(m)
                    for j in range(len(ring)):
                        (a, da), (b, db) = ring[j], ring[(j + 1) % len(ring)]; X3 = [np.array([xf(i, m), *m]), np.array([xf(i, a), *a]), np.array([xf(i, b), *b])]; tri(X3, (dm, da, db), (ev(m), ev(a), ev(b)), 0., fr, c3, R, rnd, rn2, r0, w3, nw)
                    for j in range(len(q)):                   # 割れ口（厚みの面）+ 裏の面
                        if not (q[j][1][0] == "c" or (q[j][1][1], q[j][1][2]) in rim):
                            continue
                        a, b = P_[j], P_[(j + 1) % len(q)]; A, B, C, D = np.array([xf(i, a), *a]), np.array([xf(i, b), *b]), inn(i, b), inn(i, a); L = np.linalg.norm(b - a); r1, r2 = g.random(), g.random(); en = n3(np.cross(B - A, C - A)); en = en if np.dot(en, (A + B + C + D) / 4 - c3) > 0 else -en
                        tri([A, B, C], (0., 0., th), ((0., 0., th), (0., L, th), (1., L, th)), 1., fr, c3, R, r1, r2, r0, nw=en); tri([A, C, D], (0., th, th), ((0., 0., th), (1., L, th), (1., 0., th)), 1., fr, c3, R, r1, r2, r0, nw=en)
                        tri([ci, D, C], (np.linalg.norm(c2 - (a + b) / 2) * .8, 0., 0.), ((0., 0., th),) * 3, 2., fr, c3, R, r2, r1, r0)
        ns = npc
        for _ in range(96):                                   # 細かい欠片 = 割れ目から噴き出す針（割れるまでは大きさ 0）
            d = 210. * g.random() ** 1.5; a = g.uniform(0, 2 * math.pi); c2 = imp + np.array([math.cos(a), math.sin(a) * 1.15]) * d
            if not (abs(c2[0]) < WN / 2 - 8 and 10 < c2[1] < HG((c2[0] + yc) / 100.) * 100. - 12):
                continue
            L = 3.5 + 13. * g.random() ** 2.4; e = n3(g.normal(size=3)); f = n3(np.cross(e, g.normal(size=3))); h = np.cross(e, f); c3 = np.array([g.uniform(-40, 40), *c2]); r0 = g.random(); Q = [c3 + e * L, c3 - e * L * .7 + f * L * .30, c3 - e * L * .55 - f * L * .24 + h * L * .10, c3 - e * L * .2 + h * L * .26]
            for q in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
                tri([Q[q[0]], Q[q[1]], Q[q[2]]], (L * .3, 0., 0.), ((0., 0., 0.),) * 3, 3., 1., c3, L, g.random(), g.random(), r0)
            npc += 1

        def quad3(kd, c3, R, r0):                             # カメラへ向く四角（向きは式が決める）= 両面
            b = len(V); k4 = pk(c3, R, kd, 1., .5, .5, r0)
            for q in range(4):
                V.append([*c3, 1, 0, 0, 0., 0., 0., 0., *k4, (0., 1., 1., 0.)[q], (0., 0., 1., 1.)[q], .5, .5])
            T.extend([[b, b + 1, b + 2], [b, b + 2, b + 3], [b, b + 2, b + 1], [b, b + 3, b + 2]])
        for q in range(7):                                    # 光の粉（曇り）= 当たった点のまわり
            a = g.uniform(0, 6.283); quad3(4., np.array([g.uniform(-25, 25), *(imp + np.array([math.cos(a), math.sin(a)]) * g.uniform(10, 90))]), g.uniform(62, 118), g.random()); npc += 1
        for q in range(46):                                   # きらめき = 小さな光の点（種類 6）
            a = g.uniform(0, 6.283); quad3(6., np.array([g.uniform(-30, 30), *(imp + np.array([math.cos(a), math.sin(a)]) * (8. + 120. * g.random() ** 1.6))]), 2.2 + 5.5 * g.random() ** 3, g.random()); npc += 1
        quad3(5., np.array([0., *imp]), 190., g.random()); npc += 1
        cnt.append((ns, npc, len(T))); res.append(out.mesh("X5Brk_%d" % nd, np.array(V, float), np.array(T, np.uint32), loose=True))
    out.note("brk", dict(shards=[c[0] for c in cnt], all=[c[1] for c in cnt], tris=[c[2] for c in cnt])); return res


# ════ 出す・省く ════
HULLS = [("ASSAULT", 2.736, 9), ("DEFENDER", 2.245, 9), ("SUPPORT", 2.041, 9), ("OPERATOR", 3.245, 10), ("JAMMER", 3.437, 10)]      # 船体の網の名・ゲームの倍率（[CC-GEAR] の行）・氷の房の数
AIP = os.path.dirname(os.path.dirname(VFX)) + "/assets/ai_processed/CC_%s_01_ai.glb"


def glb_mesh(p):
    """整えた後の船体の glb → UE の資産の座標（x, z, y × 100 cm）の頂点・三角（外から見た向きの法線つき）"""
    b = open(p, "rb").read(); off = 12; js = bn = None
    while off < len(b):
        n, t = int.from_bytes(b[off:off + 4], "little"), int.from_bytes(b[off + 4:off + 8], "little"); d = b[off + 8:off + 8 + n]; off += 8 + n; js = json.loads(d) if t == 0x4E4F534A else js; bn = d if t == 0x004E4942 else bn
    CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(i):
        a = js["accessors"][i]; v = js["bufferViews"][a["bufferView"]]; ty = CT[a["componentType"]]; nc = NC[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride") or np.dtype(ty).itemsize * nc
        return np.ndarray((a["count"], nc), ty, bn, o, (st, np.dtype(ty).itemsize)).copy()

    def mat(n):
        if "matrix" in n:
            return np.array(n["matrix"], float).reshape(4, 4).T
        M = np.eye(4); x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1, 1, 1])); M[:3, 3] = n.get("translation", [0, 0, 0]); return M
    V = []; T = []; base = [0]

    def walk(i, M):
        n = js["nodes"][i]; M = M @ mat(n)
        if "mesh" in n:
            for pr in js["meshes"][n["mesh"]]["primitives"]:
                v = acc(pr["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]; V.append(v); T.append(acc(pr["indices"]).reshape(-1, 3).astype(np.int64) + base[0]); base[0] += len(v)
        for c in n.get("children", []):
            walk(c, M)
    for r in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    V = np.concatenate(V); T = np.concatenate(T); N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); return V[:, [0, 2, 1]] * 100., T, N[:, [0, 2, 1]]


def shard(rng, L, r):
    """小さな氷 1 本（根元 0・先が +z）: 5〜6 面の柱が少しすぼまり、偏った先で終わる"""
    n = rng.choice([5, 5, 6]); a0 = rng.uniform(0, 6.283); q = [(a0 + 2 * math.pi * (k + rng.uniform(-.24, .24)) / n, r * rng.uniform(.78, 1.08)) for k in range(n)]; sh = L * rng.uniform(.56, .80)
    A = [(d * math.cos(a), d * math.sin(a), -.16 * L) for a, d in q]; B = [(.84 * d * math.cos(a), .84 * d * math.sin(a), sh * rng.uniform(.90, 1.10)) for a, d in q]; o = rng.uniform(0, 6.283); tp = (.42 * r * math.cos(o), .42 * r * math.sin(o), L)
    F = [[B[k], B[(k + 1) % n], tp] for k in range(n)]
    for k in range(n):      # 側の面は 4 点が同じ面に無い = 三角 2 枚に分ける
        F += [[A[k], A[(k + 1) % n], B[(k + 1) % n]], [A[k], B[(k + 1) % n], B[k]]]
    return F


def rime(k, seed=17):
    """船体 1 機ぶんの霜: 房の中心（上から見える縁の所・離して選ぶ）から広がる霜の膜（船体の面そのもの）+ 房の氷 3〜5 本と小粒 + はがれて流れる欠片。長さはゲームの cm で決め、位置は資産の座標で書く"""
    nm, s, NC_ = HULLS[k]; V, T, N = glb_mesh(AIP % nm); Q = V * s; rng = random.Random(seed + k); nr = np.random.default_rng(seed + k); ar = np.linalg.norm(N, axis=1) * .5 * s * s; nt = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    # 上から見た高さの地図（3 cm の升）
    pi = nr.choice(len(T), 160000, p=ar / ar.sum()); r1, r2 = np.sqrt(nr.random(len(pi))), nr.random(len(pi)); P = Q[T[pi, 0]] * (1 - r1)[:, None] + Q[T[pi, 1]] * (r1 * (1 - r2))[:, None] + Q[T[pi, 2]] * (r1 * r2)[:, None]; Np = nt[pi]
    lo = Q.min(0) - 24.; ij = ((P[:, :2] - lo[:2]) / 3.).astype(int); W, H = ((Q.max(0) + 24. - lo) / 3.).astype(int)[:2] + 1; HM = np.full((W, H), -1e3); np.maximum.at(HM, (ij[:, 0], ij[:, 1]), P[:, 2])
    top = P[:, 2] > HM[ij[:, 0], ij[:, 1]] - 3.; c = np.nonzero(top & (Np[:, 2] > .10))[0]; c = c[nr.permutation(len(c))[:5000]]
    di = [(x, y) for x in range(-4, 5) for y in range(-4, 5) if 1 < math.hypot(x, y) <= 4.2]; low = np.zeros(len(c))
    for x, y in di:                                          # 縁らしさ = 12 cm の内で 8 cm より低い（または何も無い）升の割合
        low += HM[np.clip(ij[c, 0] + x, 0, W - 1), np.clip(ij[c, 1] + y, 0, H - 1)] < P[c, 2] - 8.
    e = low / len(di); w = .15 + np.clip((e - .15) / .45, 0, 1); sel = [int(np.argmax(w + .3 * nr.random(len(c))))]; dist = np.linalg.norm(P[c] - P[c[sel[0]]], axis=1)
    while len(sel) < NC_:                                    # 離れていて、縁に近い所を順に
        j = int(np.argmax(np.minimum(dist, 75.) * w ** .6)); sel.append(j); dist = np.minimum(dist, np.linalg.norm(P[c] - P[c[j]], axis=1))
    Cc = P[c[sel]]; mid = Q.mean(0); b = Buf(); fwd = np.array([0., 1., 0.]); order = nr.permutation(NC_); npc = 0; Sp, Sn, Sd = sharp_edges(Q, T, nt); lift = np.array([0, 0, 500.])
    rad = np.linalg.norm((Cc - mid)[:, :2], axis=1); hero = set(np.argsort(-rad)[:4].tolist()); zcap = Q[:, 2].max() + 5.
    for q in range(NC_):                                     # 房 = 船体の峰から生えた結晶の群れ: 主 1 本・中 3〜4 本・小 5〜7 本 + 根元に半分埋まった氷の塊。端の 4 つの房を大きく（輪郭で読める）
        ts = .02 + .34 * order[q] / max(NC_ - 1, 1); o = Cc[q] - mid; o[2] = 0; o /= max(np.linalg.norm(o), 1e-6); dd_ = np.linalg.norm(Sp - Cc[q], axis=1); nb = np.nonzero((dd_ < 20.) & (Sn[:, 2] > -.35))[0]; hr = q in hero
        if len(nb) < 4:
            nb = np.argsort(dd_)[:12]
        pr = np.exp(-dd_[nb] / 7.); pr /= pr.sum(); lean = o * (.75 if hr else .28) + np.array([0, 0, rng.uniform(.05, .22)]) - fwd * rng.uniform(.25, .55); j0 = int(nb[np.argmin(dd_[nb])]); m4 = rng.randint(3, 4); n5 = 1 + m4 + rng.randint(5, 7)
        for i in range(n5):
            j = j0 if i == 0 else int(nr.choice(nb, p=pr)); big = i == 0; md = i <= m4
            L = rng.uniform(16., 23.) if big and hr else rng.uniform(11., 15.) if big else rng.uniform(6.5, 11.) * (1.15 if hr else 1.) if md else rng.uniform(3.0, 5.6); L *= 1. - .30 * min(dd_[j] / 20., 1.)
            ax = Sn[j] * .75 + lean + nr.normal(0, .08 if big else .24 if md else .40, 3); ax /= np.linalg.norm(ax); L = min(L, max((zcap - Sp[j][2]) / max(ax[2], .12), 2.6)); r = max(L * (rng.uniform(.150, .195) if md else rng.uniform(.19, .27)), .7); h = np.array([1., 0, 0]) if abs(ax[0]) < .8 else np.array([0, 1., 0]); e1 = np.cross(h, ax); e1 /= np.linalg.norm(e1); M = np.stack([e1, np.cross(ax, e1), ax], 1)
            b.add(shard(rng, L, r), M, Sp[j] + lift, round(rng.random(), 3), L, 5 + min(ts * 2., .94), True, rng); npc += 1
        near = np.nonzero(np.linalg.norm(P - Cc[q], axis=1) < 11.)[0]; near = near[Np[near, 2] > .0]
        for i in range(8 if len(near) else 0):               # 根元の氷の塊（面に半分埋まる）
            j = int(rng.choice(list(near))); r = rng.uniform(1.6, 3.6); b.add(wedge(rng, r, (1., rng.uniform(.6, 1.), rng.uniform(.35, .65))), rot(rng.uniform(0, 6.283), rng.uniform(0, .9), rng.uniform(0, 6.283)), P[j] + lift, round(rng.random(), 3), r * 2., 5 + min(ts * 2., .94), True, rng); npc += 1
    for i in range(24):                                      # はがれて後ろへ流れる欠片（ふだんは畳んである）
        j = rng.choice(list(c[:900])); r = rng.uniform(1.1, 2.6); M = rot(rng.uniform(0, 6.283), rng.uniform(0, 2.6), rng.uniform(0, 6.283)); b.add(wedge(rng, r, (1., rng.uniform(.5, .9), rng.uniform(.4, .9))), M, P[j] + np.array([0, 0, 500.]), round(rng.random(), 3), r, 6 + .5 * rng.random(), False, rng)
    B = np.array(b.v, float); Tb = np.array(b.t, np.int64); B[:, 2] -= 500.; B[:, 8] -= 500.      # +500 = Buf の「床の下は描かない」を避けるための仮の持ち上げ
    B[:, 0:3] /= s; B[:, 6:9] /= s
    # 霜の膜 = 房から 40〜52 cm の内の船体の面（向こうを向いた面は除く）を 0.4 cm 浮かせる。UV3.x = 出っ張り具合 0 平ら 〜 1 峰・先
    from scipy.spatial import cKDTree
    ky = [tuple(x) for x in np.round(V, 3)]; acc_ = {}
    for t, n, a_ in zip(T, nt, ar):
        for i in t:
            acc_[ky[i]] = acc_.get(ky[i], 0) + n * a_
    sm = np.array([acc_.get(x, np.array([0, 0, 1.])) for x in ky]); sm /= np.maximum(np.linalg.norm(sm, axis=1), 1e-9)[:, None]; dv = 34. + 12. * np.array([rng.random() for _ in range(NC_)]); dq0 = (np.linalg.norm(Q[:, None] - Cc[None], axis=2) / dv).min(1); keep = (dq0[T].min(1) < 1.35) & (nt[:, 2] > -.45); Tk = T[keep]; Nk = nt[keep]
    A_, B_, C_ = V[Tk[:, 0]], V[Tk[:, 1]], V[Tk[:, 2]]; cr = np.cross(B_ - A_, C_ - A_); fl = np.einsum("ij,ij->i", cr, Nk) > 0; Tk[fl] = Tk[fl][:, [0, 2, 1]]; Tk = Tk[np.linalg.norm(cr, axis=1) > 2e-3]; used = np.unique(Tk); re = np.full(len(V), -1); re[used] = np.arange(len(used))
    Q2, S2, Tf = subdiv(Q[used], sm[used], re[Tk], 7.0); dq = np.linalg.norm(Q2[:, None] - Cc[None], axis=2) / dv; ci = dq.argmin(1); dd = dq.min(1); tso = .02 + .34 * order / max(NC_ - 1, 1); keep = dd[Tf].min(1) < 1.30; Tf = Tf[keep]; used = np.unique(Tf); re = np.full(len(Q2), -1); re[used] = np.arange(len(used)); Tf = re[Tf]; Q2, S2, dd, ci = Q2[used], S2[used], dd[used], ci[used]
    sb = nr.choice(len(P), 50000, replace=False); Ps = P[sb]; dk, ik = cKDTree(Ps).query(Q2, k=72, distance_upper_bound=9.); okk = dk < 9.; Pe = np.concatenate([Ps, np.zeros((1, 3))]); dr = (Pe[ik] - Q2[:, None]) / np.maximum(np.where(okk, dk, 1.), .5)[..., None]; cv = -np.where(okk, (dr * S2[:, None]).sum(2), 0.).sum(1) / np.maximum(okk.sum(1), 1); ed_ = np.clip((cv - .10) / .34, 0, 1)      # 出っ張り具合（9 cm の内の船体の点がどれだけ下に在るか）= 峰と先ほど 1
    F = np.zeros((len(Q2), 18)); F[:, 0:3] = (Q2 + S2 * .4) / s; F[:, 3:6] = S2; F[:, 6:9] = Q2; F[:, 9] = tso[ci]; F[:, 10] = dd; F[:, 11] = np.clip(S2[:, 2], 0, 1); F[:, 12] = ed_; F[:, 13] = 4.; F[:, 14:17] = S2 * .5 + .5; F[:, 17] = 1.
    return F, Tf.reshape(-1), B, Tb, dict(hull=nm, coat=int(len(Tf)), ice=npc, ice_tris=len(Tb) // 3, ridge=[round(float(np.percentile(ed_, q)), 2) for q in (10, 50, 90)], tip=round(float(((B[:, 2] * s).max()) - Q[:, 2].max()), 1))


def g_frost(out, N=1024, TILE=80., seed=41):
    """霜の結晶の羽（窓の霜）: 種から主の枝が伸び、60 度の横枝が並び、その間が後から埋まる。R = 高さ（枝の峰 + 埋まり）/ G = 伸びる順 0 早い 〜 1 遅い（面積でそろえた = しきい値がそのまま覆う割合）/ BA = 高さの傾き。1 枚 = 80 cm・継ぎ目なし"""
    rng = np.random.default_rng(seed); px = N / TILE; Tm = np.full((N, N), 9.0); Rg = np.zeros((N, N))

    def seg(a, b, w0, w1, t0, t1, ext, fill):
        """a → b の枝 1 本（cm）: 峰の高さと、埋まる時刻を書き足す"""
        lo = np.floor((np.minimum(a, b) - ext) * px).astype(int); hi = np.ceil((np.maximum(a, b) + ext) * px).astype(int); X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]), indexing="ij"); p = np.stack([(X + .5) / px - a[0], (Y + .5) / px - a[1]], -1); e = b - a; L2 = max(float(e @ e), 1e-9)
        u = np.clip((p @ e) / L2, 0, 1); d = np.hypot(p[..., 0] - u * e[0], p[..., 1] - u * e[1]); w = w0 + (w1 - w0) * u; ix, iy = X % N, Y % N
        np.minimum.at(Tm, (ix, iy), t0 + (t1 - t0) * u + d * fill); np.maximum.at(Rg, (ix, iy), np.clip(1. - d / w, 0, 1) ** .8 * np.clip(w / .30, .35, 1.))
    sd = []
    while len(sd) < 15:                                      # 種 = 継ぎ目をまたいで離す
        c = rng.uniform(0, TILE, 2)
        if all(np.hypot(*(((c - q + TILE / 2) % TILE) - TILE / 2)) > 13. for q in sd):
            sd.append(c)
    for c in sd:
        a0 = rng.uniform(0, 6.283); n = int(rng.integers(4, 7))
        for k in range(n):
            a = a0 + 6.2832 * (k + rng.uniform(-.22, .22)) / n; L = rng.uniform(9., 22.); cu = rng.uniform(-.030, .030); p = c.copy(); st = 1.15; m = int(L / st); sgn = 1
            for i in range(m):                               # 主の枝（ゆるく曲がる）
                q = p + st * np.array([math.cos(a), math.sin(a)]); u = i / m; seg(p, q, .52 * (1 - .72 * u) + .06, .52 * (1 - .72 * (u + 1 / m)) + .06, .62 * u, .62 * (u + 1 / m), 2.6, .30)
                for sg in (sgn, -sgn):                       # 横枝 = 葉の形に長さが変わる
                    ln = (1.2 + 6.4 * math.sin(math.pi * min(u * 1.08 + .10, 1.)) ** .9) * rng.uniform(.62, 1.1)
                    if ln < 1.2 or rng.random() < .10:
                        continue
                    b = a + sg * math.radians(rng.uniform(50, 64)); r0 = p + (q - p) * rng.uniform(.1, .9); r1 = r0 + ln * np.array([math.cos(b), math.sin(b)]); tt = .62 * u + .05; seg(r0, r1, .30, .07, tt, tt + ln * .050, 1.6, .34)
                    if ln > 3.4:                             # もう 1 段の小枝
                        for j in range(1, int(ln / .95)):
                            f = j * .95 / ln; l2 = (1 - f) * rng.uniform(.7, 1.7)
                            for s2 in (1, -1):
                                bb = b + s2 * math.radians(rng.uniform(50, 64)); g0 = r0 + (r1 - r0) * f; g1 = g0 + l2 * np.array([math.cos(bb), math.sin(bb)]); seg(g0, g1, .16, .05, tt + ln * f * .050 + .03, tt + ln * f * .050 + .03 + l2 * .06, .9, .40)
                p = q; a += cu + rng.uniform(-.025, .025); sgn = -sgn
    o = np.argsort(np.argsort(Tm.reshape(-1), kind="stable"), kind="stable").reshape(N, N) / (N * N - 1.); g = rng.random((N, N)); g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(np.roll(g, 1, 0), 1, 1)) / 4.
    H = .60 * Rg + .34 * (1. - o) + .10 * (g - .5); H = (H * 2 + np.roll(H, 1, 0) + np.roll(H, -1, 0) + np.roll(H, 1, 1) + np.roll(H, -1, 1)) / 6.; gx = (np.roll(H, -2, 0) - np.roll(H, 2, 0)) * .9; gy = (np.roll(H, -2, 1) - np.roll(H, 2, 1)) * .9
    out.note("frs", dict(ridge=round(float((Rg > .3).mean()), 3), unreached=round(float((Tm > 8).mean()), 3), slope_p95=round(float(np.percentile(np.hypot(gx, gy), 95)), 3)))
    A = np.stack([H, o, gx + .5, gy + .5], -1); return [out.tex("X5Frs", np.transpose(A, (1, 0, 2)))]


def sharp_edges(Q, T, nt, deg=38.):
    """船体の尖った縁（凸の折れ目）を 1.2 cm ごとの点で: 場所・外向き・向き"""
    _, w = np.unique(np.round(Q, 2), axis=0, return_inverse=True); w = w.reshape(-1); t = w[T]; E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); R = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); f = np.tile(np.arange(len(T)), 3); E.sort(1); o = np.lexsort((E[:, 1], E[:, 0])); E, R, f = E[o], R[o], f[o]
    i = np.nonzero((E[1:] == E[:-1]).all(1))[0]; f1, f2 = f[i], f[i + 1]; c = Q[T].mean(1); cs = (nt[f1] * nt[f2]).sum(1); cv = ((c[f2] - c[f1]) * nt[f1]).sum(1) < 0; k = cv & (cs < math.cos(math.radians(deg))) & (cs > -.98); i, f1, f2 = i[k], f1[k], f2[k]; P0, P1 = Q[R[i, 0]], Q[R[i, 1]]; n = nt[f1] + nt[f2]; n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    S = []; M = []; D = []
    for a, b, m in zip(P0, P1, n):
        l = np.linalg.norm(b - a); z = max(int(l / 1.2), 1); u = (np.arange(z) + .5) / z; S.append(a + (b - a) * u[:, None]); M.append(np.repeat(m[None], z, 0)); D.append(np.repeat(((b - a) / max(l, 1e-6))[None], z, 0))
    return np.concatenate(S), np.concatenate(M), np.concatenate(D)


def subdiv(Q, N, T, lmax):
    """長い辺の真ん中で割る（隣どうしが同じ辺を同じ所で割る = すき間が出ない）。戻り = 頂点・法線・三角"""
    Q = [tuple(x) for x in Q]; N = [np.array(x) for x in N]; T = [tuple(int(v) for v in t) for t in T]
    for _ in range(5):
        mid = {}; O = []; n = 0

        def m(a, b):
            k = (a, b) if a < b else (b, a)
            if math.dist(Q[a], Q[b]) <= lmax:
                return -1
            if k not in mid:
                mid[k] = len(Q); Q.append(tuple((Q[a][i] + Q[b][i]) * .5 for i in range(3))); v = N[a] + N[b]; N.append(v / max(np.linalg.norm(v), 1e-9))
            return mid[k]
        for a, b, c in T:
            p, q, r = m(a, b), m(b, c), m(c, a); k = (p >= 0) + (q >= 0) + (r >= 0); n += k > 0
            if k == 0:
                O.append((a, b, c))
            elif k == 3:
                O += [(a, p, r), (p, b, q), (r, q, c), (p, q, r)]
            elif k == 2:
                while r >= 0 and (p < 0 or q < 0):          # 割らない辺を c–a に回す
                    a, b, c, p, q, r = b, c, a, q, r, p
                O += [(p, b, q), (a, p, q), (a, q, c)]
            else:
                while p < 0:
                    a, b, c, p, q, r = b, c, a, q, r, p
                O += [(a, p, c), (p, b, c)]
        T = O
        if not n:
            break
    return np.array(Q), np.array(N), np.array(T, np.int64)


def g_rime(out):
    """場で遅い機体の霜（船体 5 機ぶん）"""
    r = []
    for k in range(5):
        F, Tf, V, T, st = rime(k); out.note("X5Rime_%d" % k, st); r.append(out.mesh("X5Rime_%d" % k, V, T)); r.append(out.mesh("X5Frst_%d" % k, F, Tf))
    return r


def g_rnd(out, N=256, seed=71):
    """3 次元の雑音を絵 1 枚読みで引く表: R = 白い雑音・G(u, v) = R(u + 37, v + 239)（1 段上の断面）・B と A = 別の白い雑音（B も A も同じずらし無し）。🔴 圧縮しない・段を作らない（33 の X5_RAW）"""
    g = np.random.default_rng(seed); r = np.floor(g.random((N, N)) * 256) / 255.; r = np.clip(r, 0, 1); q = np.roll(np.roll(r, -37, 1), -239, 0); return [out.tex("X5Rnd", np.dstack([r, q, g.random((N, N)), g.random((N, N))]))]


def g_sws(out, W=1024, H=256, seed=23):
    """光の帯の筋の絵（U の向きに流れる・左右がつながる）: R = 細く鋭い光の筋 / G = 太い筋の体 / B = ほどける順（0〜1 に均した・U へ長い筋の形）/ A = ゆるい大きな濃淡（0〜1 に均した）"""
    r = np.random.default_rng(seed); X = np.arange(W); Y = (np.arange(H) + .5) / H

    def strokes(n, lmin, lmax, tmin, tmax, bend, pw=2.0):
        im = np.zeros((H, W), np.float64)
        for _ in range(n):
            u0 = r.random() * W; L = W * np.exp(r.uniform(np.log(lmin), np.log(lmax))); m = int(L); k = np.arange(m) / max(m - 1, 1); v0 = r.random(); am = r.normal(0, bend); ph = r.uniform(0, 6.28)
            vc = v0 + am * (k - .5) + .35 * am * np.sin(k * 5 + ph); t = np.exp(r.uniform(np.log(tmin), np.log(tmax))) * (np.sin(np.pi * np.clip(k, 0, 1) ** .72) ** .9 + .02); I = r.uniform(.35, 1.) * np.sin(np.pi * k ** .72) ** .6
            d = (Y[:, None] - vc[None, :]); d -= np.round(d); q = np.exp(-np.abs(d / t[None, :]) ** pw) * I[None, :]; ix = (int(u0) + np.arange(m)) % W; im[:, ix] = 1 - (1 - im[:, ix]) * (1 - np.clip(q, 0, 1))
        return im

    def flat(a):
        o = np.argsort(np.argsort(a.ravel(), kind="stable"), kind="stable").astype(np.float64); return (o / (o.size - 1)).reshape(a.shape)
    fine = strokes(230, .10, .55, .0016, .0060, .05); body = strokes(70, .20, .70, .016, .060, .07); mid = strokes(120, .14, .5, .006, .020, .06); big = strokes(16, .35, .8, .09, .20, .10)
    rr = np.clip(fine * .85 + mid * .30, 0, 1); dis = flat(body * 1.0 + mid * .55 + fine * .25 + big * .8); return [out.tex("X5Sws", np.dstack([rr, np.clip(body * .75 + mid * .4, 0, 1), dis, flat(big + .25 * body)]))]


def g_flat(out):
    """床の地図の仮の絵（平ら・全部が床）= 場ごとの地図が測り終わるまでと、地図の無い時に使う"""
    return [out.tex("X5Flat", np.broadcast_to(np.array([0., 1., 0., 1.]), (4, 4, 4)))]


GROUPS = dict(frost=(g_frost, ["T:X5Frs"]), rime=(g_rime, ["%s_%d" % (n, k) for k in range(5) for n in ("X5Rime", "X5Frst")]), flat=(g_flat, ["T:X5Flat"]), rnd=(g_rnd, ["T:X5Rnd"]), sws=(g_sws, ["T:X5Sws"]), slush=(g_slush, ["T:X5SlA", "T:X5SlB"]), crack=(g_crack, ["T:X5Crk"]), ctr=(g_ctr, ["T:X5Ctr"]), facet=(g_facet, ["T:X5Fct"]), ice=(g_ice, ["T:X5MacA", "T:X5MacB", "X5Film", "X5Slab", "X5SlabS", "X5SlabNn", "X5ChunkB", "X5ChunkS"]),
              spike=(g_spike, ["X5Spike", "X5SpikeNn", "X5Shd", "Z:spk"]), od=(g_od, ["X5Od", "X5Ell", "X5Quad"]), jelly=(g_jelly, ["X5Jelly"]), hit=(g_hit, ["X5Hit"]), vap=(g_vap, ["X5Vap"]), wake=(g_wake, ["X5Wake"]), cast=(g_cast, ["X5Cast"]), wall=(g_wall, ["X5Wall_%d" % i for i in range(5)] + ["T:X5WlR"]), brk=(g_brk, ["X5Brk_%d" % i for i in range(5)]))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def key_of(g):
    h = hashlib.sha256()
    for f in (os.path.abspath(__file__), VFX + "/x2_meshes.py", VFX + "/wall_crest.py"):
        h.update(open(f, "rb").read())
    for f in ([AIP % q[0] for q in HULLS] if g == "rime" else []):      # 船体の形が変わったら作り直す
        h.update(open(f, "rb").read())
    h.update(g.encode()); return h.hexdigest()


class Out:
    def __init__(s, d):
        s.d = d; s.st = {}

    def note(s, k, v):
        s.st[k] = v

    def tex(s, nm, a):
        from PIL import Image
        p = "%s/T_X2_%s.png" % (s.d, nm); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(p); return ("T:" + nm, os.path.basename(p), sha(p), "%d×%d" % (a.shape[1], a.shape[0]))

    def npz(s, nm, **k):
        """🔴 np.savez は中に時刻を持つ = 同じ中身でも sha が変わる → 生の数で出す（並び = S・A・PL・float32）"""
        p = "%s/%s.f32" % (s.d, nm); a = np.concatenate([np.asarray(k[q], np.float32).reshape(-1) for q in ("S", "A", "PL")]); a.tofile(p); return ("Z:" + nm, os.path.basename(p), sha(p), "S %d・A %d・PL %d" % (len(k["S"]), len(k["A"]), len(k["PL"])))

    def mesh(s, nm, V, T, loose=False):
        """🔴 面積 0 の三角は UE の網作り（UXGearCCVfxBuild::BuildMesh）が捨てる。幅や場所を材の押し出しが決める網（loose）= 仮の場所を散らして面積を持たせる（材は「行き先 − 仮の場所」を返すので見えには出ない）。ほかの網 = ここで捨てて数を出す"""
        V = np.array(V, np.float32).reshape(-1, 18); T = np.array(T, np.uint32).reshape(-1)
        if not np.isfinite(V).all() or T.max() >= len(V):
            raise SystemExit("🔴 %s: 数でない値か、範囲の外の番号" % nm)

        def flat():
            P = V[T.reshape(-1, 3), :3].astype(np.float64); return np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) <= 1e-3
        z = int(flat().sum())
        if loose and z:
            i = np.unique(T.reshape(-1, 3)[flat()]); V[i, :3] += np.random.default_rng(3).uniform(-18, 18, (len(i), 3)).astype(np.float32)
            if flat().any():
                raise SystemExit("🔴 %s: 仮の場所を散らしても面積 0 の三角が %d" % (nm, int(flat().sum())))
        elif z:
            T = T.reshape(-1, 3)[~flat()].reshape(-1)
        c = np.clip(V[:, 14:17], 0, 1); V[:, 14:17] = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        V.tofile("%s/%s.f32" % (s.d, nm)); T.astype(np.int32).tofile("%s/%s.i32" % (s.d, nm)); h = hashlib.sha256(V.tobytes() + T.astype(np.int32).tobytes()).hexdigest(); return (nm, nm + ".f32", h, "頂点 %d・三角 %d%s" % (len(V), len(T) // 3, ("・仮の場所を散らした三角 %d" if loose else "・捨てた面積 0 の三角 %d") % z if z else ""))


def verify(d, r):
    """出した物そのものを読み直して、帳面の sha と比べる"""
    for nm, fn, h, _ in r["out"]:
        p = "%s/%s" % (d, fn)
        if not os.path.exists(p):
            return "無い: " + fn
        if nm[:2] in ("T:", "Z:"):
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
    os.makedirs(d, exist_ok=True); mf = d + "/x5_manifest.json"; man = json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else {}; todo = []; names = set(want or [])
    for g, (_, outs) in GROUPS.items():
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
    print("✅ X5 の網と絵: 作った %d 組・全部で %d 組" % (len(todo), len(man))); return 0


def load_mesh(d, nm):
    return np.fromfile("%s/%s.f32" % (d, nm), np.float32).reshape(-1, 18), np.fromfile("%s/%s.i32" % (d, nm), np.int32)


def load_spk(d):
    a = np.fromfile(d + "/spk.f32", np.float32); n = len(a) // (4 + 4 + 4 * NP); return dict(S=a[:4 * n].reshape(-1, 4), A=a[4 * n:8 * n].reshape(-1, 4), PL=a[8 * n:].reshape(-1, 4))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        raise SystemExit(__doc__)
    if "--check" in sys.argv:
        m = json.load(open(a[0] + "/x5_manifest.json", encoding="utf-8")); b = [(g, verify(a[0], m[g])) for g in m if verify(a[0], m[g])]; k = [g for g in m if m[g]["key"] != key_of(g)]; print("🔴 %s" % b if b else "✅ %d 組とも帳面と同じ" % len(m), "・🔸 元が変わった組 %s" % k if k else ""); raise SystemExit(1 if b or k else 0)
    raise SystemExit(build(a[0], a[1].split(",") if len(a) > 1 else None, "--force" in sys.argv))
