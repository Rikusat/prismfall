# -*- coding: utf-8 -*-
"""素材の回（docs/78 §5z-10・C-371）: 効果の絵（コマ送りの粒・繰り返しの模様）を手続きで描く。真実源はこのファイル 1 つ（PNG は git に入れない = 毎回ここから描く・種は固定）。
   py -3 -X utf8 tools/vfx/x2_textures.py <出力の置き場> [名前,名前…]      → <置き場>/T_X2_<名前>.png と、下見の並べた画 _sheet_<名前>.jpg
   読む所 = tools/ue/30_build_cc_vfx2.py（外の Python でこれを走らせてから UE に取り込む）。

   絵の決まり（材が読む・全部 sRGB でない数として読む）:
     Noise   512²  繰り返す: R = むら（雲）/ G = 割れ目（細胞の境の線）/ B = 流れの筋（U の向きに長い）/ A = きらめきの点
     Burst   1024² 8 × 8 コマ: 結晶の破裂。R = 熱（白熱 1 → 冷 0）/ G = 欠片と刃の体 / B = 火の粉 / A = 不透明度
     BurstH  1024² 8 × 8 コマ: 重い破裂（刃が多い・割れた輪が走る）。同じ 4 つ
     Dust    1024² 8 × 8 コマ: 塵のかたまりが膨らんでちぎれる。R = 濃さ / G = 上からの光 / B = 右からの光 / A = 不透明度
     Arc     1024 × 512 8 段: 稲妻の筋（U = 長さ）。R = 芯 / G = にじみ / B = 枝 / A = 不透明度
     Glint   256²  4 × 4: きらめきの形 16 種（十字・菱・欠けた星）。R = 形 / A = 不透明度
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")


def _fade(t):
    return t * t * (3.0 - 2.0 * t)


def vnoise(x, y, period, seed):
    """繰り返す値の雑音（period の格子で繰り返す）。x・y = 格子の単位"""
    rs = np.random.RandomState(seed)
    g = rs.rand(period, period).astype(np.float32)
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    xf = _fade(x - xi); yf = _fade(y - yi)
    x0 = xi % period; x1 = (xi + 1) % period; y0 = yi % period; y1 = (yi + 1) % period
    a = g[y0, x0]; b = g[y0, x1]; c = g[y1, x0]; d = g[y1, x1]
    return (a + (b - a) * xf) + ((c + (d - c) * xf) - (a + (b - a) * xf)) * yf


def fbm(u, v, base, octs, seed, gain=0.5):
    """u・v = 0〜1（繰り返す）"""
    out = np.zeros_like(u, dtype=np.float32); amp = 1.0; tot = 0.0; p = base
    for o in range(octs):
        out += amp * vnoise(u * p, v * p, p, seed + o * 17)
        tot += amp; amp *= gain; p *= 2
    return out / tot


def fbm_free(x, y, octs, seed, gain=0.5, lac=2.0):
    """繰り返さない雑音（コマ送りの絵の中で使う）。x・y = 任意の座標"""
    out = np.zeros_like(x, dtype=np.float32); amp = 1.0; tot = 0.0; f = 1.0
    for o in range(octs):
        out += amp * vnoise(x * f + 64.0, y * f + 64.0, 256, seed + o * 31)
        tot += amp; amp *= gain; f *= lac
    return out / tot


def voronoi_edge(u, v, n, seed):
    """繰り返す細胞の境までの距離（0 = 境の線の上）"""
    rs = np.random.RandomState(seed)
    px = rs.rand(n, n).astype(np.float32); py = rs.rand(n, n).astype(np.float32)
    x = u * n; y = v * n
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    d1 = np.full(u.shape, 9.0, np.float32); d2 = np.full(u.shape, 9.0, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx = (xi + ox) % n; cy = (yi + oy) % n
            fx = (xi + ox) + px[cy, cx] - x; fy = (yi + oy) + py[cy, cx] - y
            d = np.sqrt(fx * fx + fy * fy)
            nd1 = np.minimum(d1, d); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = nd1
    return d2 - d1


def voronoi_cell(u, v, n, seed):
    """繰り返す細胞: 境までの距離（0 = 境の線の上）と、細胞ごとの乱数（0〜1）"""
    rs = np.random.RandomState(seed)
    px = rs.rand(n, n).astype(np.float32); py = rs.rand(n, n).astype(np.float32); pid = rs.rand(n, n).astype(np.float32)
    x = u * n; y = v * n
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    d1 = np.full(u.shape, 9.0, np.float32); d2 = np.full(u.shape, 9.0, np.float32); idr = np.zeros(u.shape, np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx = (xi + ox) % n; cy = (yi + oy) % n
            fx = (xi + ox) + px[cy, cx] - x; fy = (yi + oy) + py[cy, cx] - y
            d = np.sqrt(fx * fx + fy * fy)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            idr = np.where(near, pid[cy, cx], idr)
            d1 = np.minimum(d1, d)
    return d2 - d1, idr


def tex_cell(N=512):
    """段 2（防弾ドーム）: R = 細かい目の線（1 枚に 18 個）/ G = 大きい骨の線（1 枚に 5 個）/ B = 細かい目ごとの乱数 / A = 細かい目の縁の光（線から内へ薄れる）"""
    v, u = np.mgrid[0:N, 0:N].astype(np.float32) / N
    e1, id1 = voronoi_cell(u, v, 18, 21)
    e2, _ = voronoi_cell(u, v, 5, 33)
    r = np.clip(1.0 - e1 / 0.085, 0, 1) ** 1.3
    g = np.clip(1.0 - e2 / 0.045, 0, 1) ** 1.2
    a = np.clip(1.0 - e1 / 0.42, 0, 1) ** 2.0
    return np.stack([r, g, id1, a], axis=-1)


def tex_noise(N=512):
    v, u = np.mgrid[0:N, 0:N].astype(np.float32) / N
    r = fbm(u, v, 4, 5, 11)
    r = np.clip((r - 0.22) / 0.56, 0, 1)
    e = voronoi_edge(u, v, 7, 5)
    e2 = voronoi_edge(u, v, 15, 9)
    g = np.clip(1.0 - e / 0.07, 0, 1) ** 1.5 * 0.85 + np.clip(1.0 - e2 / 0.05, 0, 1) ** 2 * 0.35
    g = np.clip(g, 0, 1)
    # 流れの筋: U に長い = V の周波数を高く
    b = np.zeros_like(u); amp = 1.0; tot = 0.0
    for o, (pu, pv) in enumerate(((2, 16), (4, 32), (8, 64))):
        rs = np.random.RandomState(40 + o)
        gq = rs.rand(pv, pu).astype(np.float32)
        x = u * pu; y = v * pv
        xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
        xf = _fade(x - xi); yf = _fade(y - yi)
        a = gq[yi % pv, xi % pu]; bb = gq[yi % pv, (xi + 1) % pu]; c = gq[(yi + 1) % pv, xi % pu]; d = gq[(yi + 1) % pv, (xi + 1) % pu]
        b += amp * ((a + (bb - a) * xf) + ((c + (d - c) * xf) - (a + (bb - a) * xf)) * yf)
        tot += amp; amp *= 0.55
    b = np.clip((b / tot - 0.30) / 0.45, 0, 1) ** 1.6
    # きらめきの点
    rs = np.random.RandomState(77)
    a = np.zeros((N, N), np.float32)
    for _ in range(420):
        cx, cy, rad, k = rs.rand() * N, rs.rand() * N, 1.2 + rs.rand() * 2.6, 0.4 + 0.6 * rs.rand()
        x0, x1 = int(cx - rad * 3), int(cx + rad * 3) + 1; y0, y1 = int(cy - rad * 3), int(cy + rad * 3) + 1
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dd = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (rad * rad)) * k
        a[np.ix_(np.arange(y0, y1) % N, np.arange(x0, x1) % N)] = np.maximum(a[np.ix_(np.arange(y0, y1) % N, np.arange(x0, x1) % N)], dd)
    return np.stack([r, g, b, np.clip(a, 0, 1)], axis=-1)


def _frames(grid, cell, fn):
    N = grid * cell
    out = np.zeros((N, N, 4), np.float32)
    ys, xs = np.mgrid[0:cell, 0:cell].astype(np.float32)
    px = (xs + 0.5) / cell * 2.0 - 1.0; py = (ys + 0.5) / cell * 2.0 - 1.0
    nf = grid * grid
    for i in range(nf):
        t = i / (nf - 1)
        fr = fn(px, py, t)
        # コマの縁 3 画素で 0 へ（隣のコマへにじまない）
        m = np.clip(np.minimum(np.minimum(xs, cell - 1 - xs), np.minimum(ys, cell - 1 - ys)) / 3.0, 0, 1)
        fr = fr * m[..., None]
        r, c = divmod(i, grid)
        out[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = fr
    return out


def _eo(t):
    t = np.clip(t, 0, 1); return 1.0 - (1.0 - t) ** 3


def _ei(t):
    t = np.clip(t, 0, 1); return t * t


def make_burst(seed, nblade, ring, heavy):
    rs = np.random.RandomState(seed)
    ang = np.sort(rs.rand(nblade) * 2 * math.pi)
    ang += rs.uniform(-0.12, 0.12, nblade)
    ln = 0.42 + 0.50 * rs.rand(nblade) ** 0.8
    wd = (0.050 + 0.060 * rs.rand(nblade)) * (1.25 if heavy else 1.0)
    die = 0.34 + 0.30 * rs.rand(nblade)          # 刃ごとの消える時刻（2 巡目: 終わりまで残ると、縮む薄い星の札に見えた = 早く欠けて、欠片と火の粉だけ残る）
    spin = rs.uniform(-0.10, 0.10, nblade)
    nemb = 46 if heavy else 30
    ea = rs.rand(nemb) * 2 * math.pi; ev = 0.45 + 0.55 * rs.rand(nemb); es = 0.010 + 0.016 * rs.rand(nemb); ed = 0.45 + 0.5 * rs.rand(nemb); eph = rs.rand(nemb) * 6.28
    # 欠片（刃の先からちぎれて飛ぶ小さい三角）
    nsh = 26 if heavy else 14
    sa = rs.rand(nsh) * 2 * math.pi; sv = 0.45 + 0.55 * rs.rand(nsh); ss = 0.030 + 0.050 * rs.rand(nsh); srot = rs.rand(nsh) * 6.28; sw = rs.uniform(2.0, 7.0, nsh) * rs.choice([-1, 1], nsh)

    def fn(px, py, t):
        r = np.sqrt(px * px + py * py) + 1e-6
        th = np.arctan2(py, px)
        body = np.zeros_like(px); heat = np.zeros_like(px); edge = np.zeros_like(px)
        grow = 0.30 + 0.70 * _eo(t / 0.14)
        nz = fbm_free(px * 5.0 + 3.0, py * 5.0 - 2.0, 3, seed + 5)
        nz2 = fbm_free(px * 13.0, py * 13.0, 2, seed + 9)
        for k in range(nblade):
            a = ang[k] + spin[k] * t
            dth = np.arctan2(np.sin(th - a), np.cos(th - a))
            life = np.clip((die[k] - t) / 0.22, 0, 1)
            L = ln[k] * (grow + 0.22 * _eo(t / 0.9)) * (0.80 + 0.20 * life)
            # 刃 = 根元が太く先が鋭い。根元から食われていく（時間で根元の欠けが外へ進む）
            bt = np.clip((t - 0.10) / 0.50, 0, 1)
            base = ln[k] * (0.04 + 0.98 * bt * bt * (3.0 - 2.0 * bt))
            along = np.clip((r - base) / np.maximum(L - base, 1e-3), 0, 1)
            inb = (r >= base) & (r <= L)
            w = wd[k] * (1.0 - along) ** 0.85 * (0.55 + 0.45 * life) + 0.004
            lat = np.abs(dth) * r
            prof = np.clip(1.0 - lat / w, 0, 1) * inb                      # 刃の断面: 軸 1 → 縁 0
            # 縁の欠け（雑音で食う）
            er = np.clip((nz + 0.25 - 0.9 * _ei((t - 0.25) / 0.75) + 0.5 * (1 - along)) * 3.0, 0, 1)
            facet = np.where(dth > 0, 1.0, 0.70)                           # 面の割り: 軸の片側が暗い（結晶の 2 つの面）
            lk = life ** 0.5
            body = np.maximum(body, prof * er * facet * lk)
            edge = np.maximum(edge, np.clip(prof * 7.0, 0, 1) * np.clip(er * 2.0, 0, 1) * np.clip(life * 4.0, 0, 1))
            # 白熱 = 刃の根元の軸だけ・すぐ冷める（刃の全体を白くしない = 1 巡目は白い切り紙に見えた）
            heat = np.maximum(heat, np.clip(prof * 1.6 - 0.5, 0, 1) * er * np.clip(1.0 - t / 0.20, 0, 1) * np.clip(1.0 - along * 2.4, 0, 1))
        # 芯の白熱（多角の光・すぐ縮む）
        fl = 1.0 - _eo((t - 0.02) / 0.30)
        cr = (0.15 if heavy else 0.12) * (0.5 + 0.5 * _eo(t / 0.05)) * (0.18 + 0.82 * fl)
        seg = 2 * math.pi / 4   # r2: 丸い白い玉に見えた = 小さい菱形
        pc = r * np.cos(np.mod(th + 100 * seg + 0.3, seg) - seg / 2)
        core = np.clip(1.0 - (pc - cr * 0.78) / (cr * 0.22 + 1e-3), 0, 1)
        body = np.maximum(body, core * (0.3 + 0.7 * fl))
        edge = np.maximum(edge, np.clip(core * 5.0, 0, 1) * np.clip(fl * 4.0, 0, 1))
        heat = np.maximum(heat, np.clip(core * 1.5 - 0.35, 0, 1) * np.clip(fl * 1.4, 0, 1))
        # 割れた輪
        if ring:
            R = 0.16 + 0.70 * _eo(t / 0.42) + 0.06 * t
            thick = 0.050 * (1.0 - 0.7 * _ei(t)) * np.clip((0.85 - t) / 0.3, 0, 1)
            gap = np.clip((fbm_free(np.cos(th) * 2.2 + 9.0, np.sin(th) * 2.2 + 4.0, 2, seed + 21) - 0.30 - 0.35 * t) * 6.0, 0, 1)
            rg = np.clip(1.0 - np.abs(r - R) / np.maximum(thick, 1e-3), 0, 1) * gap
            body = np.maximum(body, rg * 0.8)
            edge = np.maximum(edge, np.clip(rg * 4.0, 0, 1))
        # 欠片
        for k in range(nsh):
            tt = np.clip((t - 0.10) / 0.90, 0, 1)
            rr = 0.20 + sv[k] * 0.70 * _eo(tt)
            cx, cy = rr * math.cos(sa[k]), rr * math.sin(sa[k])
            rot = srot[k] + sw[k] * tt
            qx = (px - cx) * math.cos(rot) + (py - cy) * math.sin(rot); qy = -(px - cx) * math.sin(rot) + (py - cy) * math.cos(rot)
            s = ss[k] * (1.0 - 0.6 * _ei(tt)) * (1.0 if t > 0.10 else 0.0)
            tri = np.clip(1.0 - (np.abs(qx) * 2.4 + np.abs(qy) + np.maximum(qy, 0) * 1.6) / max(s, 1e-4), 0, 1)
            tri = np.clip(tri * 4.0, 0, 1) * np.clip((1.0 - tt) * 3.0, 0, 1)
            body = np.maximum(body, tri * np.where(qx > 0, 0.85, 0.55))
            edge = np.maximum(edge, tri)
        # 火の粉
        emb = np.zeros_like(px)
        for k in range(nemb):
            tt = np.clip(t / ed[k], 0, 1)
            rr = 0.10 + ev[k] * 0.82 * _eo(tt)
            cx, cy = rr * math.cos(ea[k]), rr * math.sin(ea[k])
            d2 = (px - cx) ** 2 + (py - cy) ** 2
            tw = 0.6 + 0.4 * math.sin(eph[k] + t * 40.0)
            emb = np.maximum(emb, np.exp(-d2 / (es[k] * es[k])) * (1.0 - tt) ** 0.7 * tw)
        alpha = np.clip(np.maximum(edge, emb * 0.9), 0, 1)
        alpha = alpha * np.clip(1.15 - r, 0, 1) ** 0.5
        return np.stack([np.clip(heat, 0, 1), np.clip(body, 0, 1), np.clip(emb, 0, 1), alpha], axis=-1)

    return fn


def make_dust(seed):
    def fn(px, py, t):
        # 膨らむ（減速）+ 少し昇る。内側から食われてちぎれる
        Rg = 0.26 + 0.62 * _eo(t / 0.55)
        cy = 0.10 - 0.16 * t
        wx = fbm_free(px * 2.2 + 7.0, py * 2.2 + t * 0.9, 3, seed) - 0.5
        wy = fbm_free(px * 2.2 - 3.0, py * 2.2 + 5.0 + t * 0.7, 3, seed + 3) - 0.5
        qx = (px + wx * 0.75 * Rg) / Rg; qy = (py - cy + wy * 0.75 * Rg) / (Rg * 0.92)
        r = np.sqrt(qx * qx + qy * qy)
        n1 = fbm_free((px + wx * 0.55) * 3.2 + 11.0, (py + wy * 0.55) * 3.2 + t * 1.6, 4, seed + 7)
        n2 = fbm_free((px + wx * 0.3) * 8.0, (py + wy * 0.3) * 8.0 + t * 2.4, 3, seed + 13)
        rad = np.clip(1.0 - r, 0, 1)
        rad = rad * rad * (3.0 - 2.0 * rad)
        dens = rad * (0.20 + 1.70 * (n1 * 0.70 + n2 * 0.30))
        th = 0.10 + 0.82 * _ei((t - 0.08) / 0.92)
        m = np.clip((dens - th) / 0.50, 0, 1)
        m = m * m * (3 - 2 * m)
        # 光（濃さを高さと見て勾配から）
        h = np.clip(dens - th, -0.2, 0.8)
        gy, gx = np.gradient(h)
        scale = px.shape[0] / 24.0
        top = np.clip(0.55 - gy * scale * 1.0 + (n2 - 0.5) * 0.25, 0, 1)
        right = np.clip(0.55 + gx * scale * 1.0 + (n2 - 0.5) * 0.25, 0, 1)
        a = m * np.clip((1.0 - t) * 5.0, 0, 1) ** 0.6
        return np.stack([m, top, right, a], axis=-1)
    return fn


def tex_arc(W=1024, H=512, rows=8, seed=3):
    out = np.zeros((H, W, 4), np.float32)
    rh = H // rows
    xs = np.arange(W, dtype=np.float32) / W
    ys = (np.arange(rh, dtype=np.float32) + 0.5) / rh * 2.0 - 1.0
    for rw in range(rows):
        rs = np.random.RandomState(seed + rw * 13)
        # 折れ線の道（中点のずらしを重ねる）。両端は 0
        n = 129
        path = np.zeros(n, np.float32)
        step = n - 1; amp = 0.55
        while step > 1:
            half = step // 2
            for i in range(half, n - 1, step):
                path[i] = (path[i - half] + path[i + half]) / 2 + rs.uniform(-amp, amp)
            amp *= 0.70; step = half
        env = np.sin(np.linspace(0, math.pi, n)) ** 0.5
        path *= env * 0.50
        yline = np.interp(xs, np.linspace(0, 1, n), path)
        d = np.abs(ys[:, None] - yline[None, :])
        wob = 0.75 + 0.25 * np.sin(xs * 40.0 + rw)
        core = np.clip(1.0 - d / (0.045 * wob[None, :]), 0, 1) ** 1.3
        glow = np.exp(-(d / 0.20) ** 1.4)
        br = np.zeros_like(core)
        for b in range(4):
            x0 = rs.uniform(0.12, 0.8); ln = rs.uniform(0.07, 0.18); dirn = rs.choice([-1.0, 1.0]); sl = rs.uniform(0.9, 2.2)
            seg = (xs >= x0) & (xs <= x0 + ln)
            tt = np.clip((xs - x0) / ln, 0, 1)
            yb = np.interp(x0, xs, yline) + dirn * sl * (xs - x0) + 0.05 * np.sin(tt * 30.0 + b)
            db = np.abs(ys[:, None] - yb[None, :])
            br = np.maximum(br, np.clip(1.0 - db / (0.030 * (1.0 - tt[None, :]) + 0.006), 0, 1) * seg[None, :])
        endf = np.clip(xs / 0.03, 0, 1) * np.clip((1 - xs) / 0.03, 0, 1)
        a = np.clip(np.maximum(np.maximum(core, br * 0.9), glow * 0.55), 0, 1) * endf[None, :]
        edge = np.clip((1.0 - np.abs(ys)) / 0.12, 0, 1)[:, None]
        out[rw * rh:(rw + 1) * rh] = np.stack([core * endf[None, :], glow * endf[None, :], br, a], axis=-1) * edge[..., None]
    return out


def tex_glint(N=256, grid=4, seed=9):
    cell = N // grid
    rs = np.random.RandomState(seed)
    out = np.zeros((N, N, 4), np.float32)
    ys, xs = np.mgrid[0:cell, 0:cell].astype(np.float32)
    px = (xs + 0.5) / cell * 2 - 1; py = (ys + 0.5) / cell * 2 - 1
    for i in range(grid * grid):
        rot = rs.rand() * math.pi
        qx = px * math.cos(rot) + py * math.sin(rot); qy = -px * math.sin(rot) + py * math.cos(rot)
        kind = i % 4
        la, lb = 0.85, (0.85 if kind == 0 else 0.38 if kind == 1 else 0.6)
        wa, wb = 0.05 + 0.03 * rs.rand(), 0.05 + 0.03 * rs.rand()
        ray_a = np.clip(1 - np.abs(qy) / (wa * np.clip(1 - np.abs(qx) / la, 0, 1) + 1e-4), 0, 1) * (np.abs(qx) < la)
        ray_b = np.clip(1 - np.abs(qx) / (wb * np.clip(1 - np.abs(qy) / lb, 0, 1) + 1e-4), 0, 1) * (np.abs(qy) < lb)
        dia = np.clip(1 - (np.abs(qx) + np.abs(qy)) / (0.22 if kind != 3 else 0.42), 0, 1)
        sh = np.clip(np.maximum(np.maximum(ray_a, ray_b), dia * 1.6), 0, 1)
        if kind == 3:   # 欠けた星 = 片側を雑音で欠く
            sh = sh * np.clip((fbm_free(px * 3 + i, py * 3, 2, seed + i) - 0.25) * 5.0, 0, 1)
        r, c = divmod(i, grid)
        out[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = np.stack([sh, sh, sh, sh], axis=-1)
    return out


def tex_plus(N=256, grid=2, seed=13):
    """「＋」の粒（回復・技の抜けを埋める回）: 結晶の切り子の十字 4 種（腕の先へ細る・芯が明るい・薄い光の暈）"""
    cell = N // grid
    rs = np.random.RandomState(seed)
    out = np.zeros((N, N, 4), np.float32)
    ys, xs = np.mgrid[0:cell, 0:cell].astype(np.float32)
    px = (xs + 0.5) / cell * 2 - 1; py = (ys + 0.5) / cell * 2 - 1
    rr = np.sqrt(px * px + py * py)
    for i in range(grid * grid):
        L = 0.70 + 0.08 * rs.rand(); w = 0.20 + 0.04 * (i % 2)

        def arm(a, b):
            # 太さのそろった腕（星 = きらめきと見分ける）+ 先を面取りした端 + 縁の明るい線（結晶の切り子）
            t = np.clip(np.abs(a) / L, 0, 1)
            ww = w * (1 - 0.12 * t * t)
            across = np.abs(b) / (ww + 1e-4)
            tip = np.clip((L - np.abs(a)) / 0.10, 0, 1) * np.clip((L - np.abs(a) + ww * 0.6 - np.abs(b) * 0.6) / 0.06, 0, 1)
            body = np.clip((1 - across) / 0.12, 0, 1)
            rim = np.clip(1 - np.abs(across - 0.82) / 0.16, 0, 1) * 0.35
            return np.clip(body * (0.70 + 0.30 * (1 - across)) + rim, 0, 1) * tip
        sh = np.maximum(arm(px, py), arm(py, px))
        facet = 0.78 + 0.22 * np.sign(px * py + 1e-6) * (i % 2 == 0)   # 切り子 = 4 つの象限で明るさが違う
        core = np.clip(1 - rr / 0.30, 0, 1)
        halo = np.clip(1 - rr / 0.95, 0, 1) ** 3 * 0.22
        v = np.clip(np.maximum(sh ** 0.8 * facet, halo) + core * 0.35, 0, 1)
        r, c = divmod(i, grid)
        out[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = np.stack([v, v, v, v], axis=-1)
    return out


# ════ RI1 段 1d（docs/96 §6.13「氷のつぶて感・シャーベット状の氷」）: 砕けた氷の床の絵 2 枚 ════
#   作り方 = かけら（3〜6 角の平たい多角形・傾き・厚み・縁の面取り）を本当に何千枚も積み重ねて、いちばん上の面を焼く（升目の模様・写真は使わない = 自前の手続き）
def _poly_stamp(H, NX, NY, RN, ED, cx, cy, rad, nside, rot, tx, ty, base, thick, bev, rnd, rs, squash):
    """かけら 1 枚を、上に在る所だけ書く（端は反対の側へ回る = 継ぎ目なし）。単位 = 画素・H = 高さ"""
    N = H.shape[0]
    R = int(math.ceil(rad * 1.25)) + 2
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    fx, fy = cx - math.floor(cx), cy - math.floor(cy)
    dx = xx - fx; dy = yy - fy
    ca, sa = math.cos(rot), math.sin(rot)
    u = (dx * ca + dy * sa); v = (-dx * sa + dy * ca) / squash
    d = np.full(u.shape, 1e9, np.float32)
    a0 = rs.uniform(0, 2 * math.pi)
    for k in range(nside):
        a = a0 + 2 * math.pi * (k + rs.uniform(-0.28, 0.28)) / nside
        d = np.minimum(d, rad * rs.uniform(0.62, 1.0) - (u * math.cos(a) + v * math.sin(a)))
    ins = d > 0
    if not ins.any():
        return
    b = np.clip(d / bev, 0, 1)
    h = base + dx * tx + dy * ty + thick * (b - 1.0) * 0.6
    ix = (np.arange(-R, R + 1) + int(math.floor(cx))) % N; iy = (np.arange(-R, R + 1) + int(math.floor(cy))) % N
    g = np.ix_(iy, ix)
    up = ins & (h > H[g])
    if not up.any():
        return
    gy, gx = np.gradient(d)
    gl = np.sqrt(gx * gx + gy * gy) + 1e-6
    rimk = (1.0 - b)                                   # 縁の面取り = 外へ傾く
    nx = -tx * 1.0 - gx / gl * rimk * 0.95; ny = -ty * 1.0 - gy / gl * rimk * 0.95
    for A, val in ((H, h), (NX, nx), (NY, ny), (RN, np.full(h.shape, rnd, np.float32)), (ED, d)):
        t = A[g]; t[up] = val[up]; A[g] = t


def tex_icegrit(N=1024, seed=41):
    """砕けた氷のかけらの山（継ぎ目なし・1 枚 = 4 m の床 = 1 画素 3.9 mm）。
       R・G = 面の傾き（0.5 = 平ら。面ごとに平ら + 縁の面取り）/ B = 縁の照り（かけらの縁の細い明るい線 + 高い所ほど明るい）/ A = かけらごとの乱数 0.12〜1（0 = かけらの無い所）"""
    rs = np.random.RandomState(seed)
    H = np.full((N, N), -1e6, np.float32); NX = np.zeros((N, N), np.float32); NY = np.zeros((N, N), np.float32); RN = np.zeros((N, N), np.float32); ED = np.zeros((N, N), np.float32)
    cm = N / 400.0                                     # 1 cm の画素
    # 濃い所と薄い所（渦の寄り = ゆるい波で、かけらの集まる所を決める）
    ys, xs = np.mgrid[0:N, 0:N] / float(N) * 2 * math.pi
    w1 = np.sin(xs + 1.3 * np.sin(2 * ys + 0.7)) + np.sin(2 * xs - ys + 1.1 * np.cos(xs + 2.0)) + 0.7 * np.sin(3 * ys + 2 * xs + 1.7 * np.sin(ys))
    dens = (w1 - w1.min()) / (w1.max() - w1.min())

    def put(n, lo, hi, dmin, dpow, base, tilt, thick, sq=(0.55, 1.0)):
        k = 0; tries = 0
        while k < n and tries < n * 12:
            tries += 1
            cx, cy = rs.uniform(0, N, 2)
            if rs.uniform(0, 1) > dmin + (1 - dmin) * dens[int(cy) % N, int(cx) % N] ** dpow:
                continue
            r = (lo + (hi - lo) * rs.uniform(0, 1) ** 1.8) * 0.5 * cm
            a = rs.uniform(0, 2 * math.pi); t = tilt * rs.uniform(0.15, 1.0)
            _poly_stamp(H, NX, NY, RN, ED, cx, cy, r, int(rs.randint(3, 7)), rs.uniform(0, 2 * math.pi), t * math.cos(a), t * math.sin(a),
                        base + rs.uniform(0, 1) * 3.0 * cm + r * 0.35, thick * cm, max(1.3, 0.14 * r), rs.uniform(0, 1), rs, rs.uniform(*sq))
            k += 1
    # 下から上へ: 細かい砕け（地）→ 中くらい → 大きめ（少し）→ 上に散る細かい粒
    put(5200, 2.5, 6.5, 0.20, 1.2, 0.0, 0.50, 0.8)
    put(1500, 7.0, 13.0, 0.14, 1.4, 1.5 * cm, 0.50, 1.5)
    put(620, 13.0, 24.0, 0.07, 1.6, 4.0 * cm, 0.42, 2.4)
    put(420, 3.0, 6.0, 0.08, 1.6, 11.0 * cm, 0.70, 0.9)
    cov = H > -1e5
    hh = np.where(cov, H, np.nan); lo, hi = np.nanpercentile(hh, 2), np.nanpercentile(hh, 98)
    hn = np.where(cov, np.clip((H - lo) / (hi - lo), 0, 1), 0.0)
    edge = np.where(cov, np.clip(1.0 - ED / (0.62 * cm), 0, 1), 0.0)
    # 隣り合うかけらの段の影（下のかけらが、上のかけらのすぐ脇で暗い）
    big = np.maximum.reduce([np.roll(np.where(cov, H, lo), (dy, dx), (0, 1)) for dx in (-3, 0, 3) for dy in (-3, 0, 3)])
    occ = np.clip((big - np.where(cov, H, lo)) / (5.0 * cm), 0, 1)
    out = np.zeros((N, N, 4), np.float32)
    out[..., 0] = np.clip(0.5 + 0.5 * np.clip(NX, -1, 1), 0, 1); out[..., 1] = np.clip(0.5 + 0.5 * np.clip(NY, -1, 1), 0, 1)
    out[..., 2] = np.clip((0.22 + 0.48 * hn) * (1.0 - 0.75 * occ) + 0.55 * edge * (1.0 - 0.6 * occ), 0, 1)
    out[..., 3] = np.where(cov, 0.12 + 0.88 * RN, 0.0)
    out[~cov] = (0.5, 0.5, 0.0, 0.0)
    return out


def tex_icenet(N=1024, seed=57):
    """下の層のひびの網目（継ぎ目なし・1 枚 = 5 m）。R = 太いひび（30〜90 cm の目・太さに強弱・所々で途切れる）/ G = 細いひび（8〜25 cm の目）/ B = 薄く凍った膜のむら（白い曇り）/ A = 濃い所の地図（渦のゆるい寄り）"""
    from scipy.spatial import cKDTree
    rs = np.random.RandomState(seed)
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32)
    px = xs / N; py = ys / N
    # 目をゆがめる（直線の升目に見せない）
    wx = 0.018 * np.sin(2 * math.pi * (2 * py + 0.3 * np.sin(2 * math.pi * px))) + 0.010 * np.sin(2 * math.pi * (5 * py - 2 * px))
    wy = 0.018 * np.sin(2 * math.pi * (2 * px + 0.4 * np.sin(2 * math.pi * py))) + 0.010 * np.sin(2 * math.pi * (4 * px + 3 * py))
    P = np.stack([(px + wx).ravel() % 1.0, (py + wy).ravel() % 1.0], -1)

    def lines(n, wid, brk, sd):
        r2 = np.random.RandomState(sd); c = r2.uniform(0, 1, (n, 2))
        C = np.concatenate([c + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        ix = np.tile(np.arange(n), 9)
        dd, ii = cKDTree(C).query(P, k=3)
        cc = np.sqrt(((C[ii[:, 0]] - C[ii[:, 1]]) ** 2).sum(1))
        e = ((dd[:, 1] ** 2 - dd[:, 0] ** 2) / np.maximum(2 * cc, 1e-6)).reshape(N, N)     # 境目の線までの本当の距離
        pair = np.minimum(ix[ii[:, 0]], ix[ii[:, 1]]) * 7919 + np.maximum(ix[ii[:, 0]], ix[ii[:, 1]])
        h = np.modf(np.sin(pair * 12.9898) * 43758.5453)[0]; h = np.abs(h).reshape(N, N)     # 継ぎ目 1 本ごとの乱数 = 太さと途切れ
        w = wid * (0.45 + 1.1 * h) / N
        ln = np.clip(1.0 - e / np.maximum(w, 1e-5), 0, 1) ** 0.8
        return ln * (h > brk) * (0.45 + 0.55 * h), e
    a, ea = lines(110, 7.0, 0.10, 3)
    b, eb = lines(1500, 4.2, 0.28, 4)
    b2, _ = lines(420, 4.0, 0.35, 5)
    from scipy.ndimage import gaussian_filter
    fr = np.zeros((N, N), np.float32); am = 1.0
    for sg in (90.0, 44.0, 21.0, 10.0, 5.0, 2.4):                                # ぼかした乱数の重ね（端は反対の側へ回る）・折り返し = 霜の筋
        nz = gaussian_filter(rs.normal(0, 1, (N, N)).astype(np.float32), sg, mode="wrap"); nz /= nz.std()
        fr += am * (1.0 - np.abs(nz) * 0.9)
        am *= 0.66
    lo, hi = np.percentile(fr, 1), np.percentile(fr, 99)
    fr = np.clip((fr - lo) / (hi - lo), 0, 1)
    tx, ty = 2 * math.pi * px, 2 * math.pi * py
    w1 = np.sin(tx + 1.3 * np.sin(2 * ty + 0.7)) + np.sin(2 * tx - ty + 1.1 * np.cos(tx + 2.0)) + 0.7 * np.sin(3 * ty + 2 * tx + 1.7 * np.sin(ty))
    w1 = (w1 - w1.min()) / (w1.max() - w1.min())
    glow = np.clip(1.0 - ea * N / 34.0, 0, 1) ** 2 * 0.35                       # 太いひびのまわりの光のにじみ
    out = np.stack([np.clip(a + glow, 0, 1), np.clip(np.maximum(b, b2 * 0.9), 0, 1), fr, w1], -1)
    return out.astype(np.float32)


def tex_icecell(N=1024, seed=73):
    """割れて寄り集まった小さな氷の面（継ぎ目なし・1 枚 = 7 m・1 画素 6.8 mm）。目の大きさ = 8〜55 cm（所々で急に細かくなる）。
       R = 面の中の明るさの坂（傾いた面 = 片側が明るい）/ G = 境目の線（1 本ごとに太さと強さが違う）/ B = 面ごとの乱数 / A = 境目のまわりの柔らかい光 + 面の中の細いひび"""
    from scipy.spatial import cKDTree
    rs = np.random.RandomState(seed)
    M = 7.0                                             # 1 枚の大きさ m
    # 目の大きさの地図: 所々に細かい所（半径 0.5〜1.1 m の寄り）・ほかは粗い
    spots = [(rs.uniform(0, M), rs.uniform(0, M), rs.uniform(0.45, 1.05)) for _ in range(13)]

    def size_at(x, y):
        k = 0.0
        for (sx, sy, sr) in spots:
            dx = abs(x - sx); dx = min(dx, M - dx); dy = abs(y - sy); dy = min(dy, M - dy)
            k = max(k, math.exp(-(dx * dx + dy * dy) / (sr * sr)))
        return 0.40 * (1 - k) + 0.105 * k
    pts = []; grid = {}
    cs = 0.11

    def near(x, y, r):
        n = int(math.ceil(r / cs)); gx, gy = int(x / cs), int(y / cs); G = int(round(M / cs))
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                for (qx, qy) in grid.get(((gx + i) % G, (gy + j) % G), ()):
                    dx = abs(x - qx); dx = min(dx, M - dx); dy = abs(y - qy); dy = min(dy, M - dy)
                    if dx * dx + dy * dy < r * r:
                        return True
        return False
    G = int(round(M / cs))
    for _ in range(60000):
        x, y = rs.uniform(0, M, 2); r = size_at(x, y) * rs.uniform(0.34, 1.0)
        if near(x, y, r):
            continue
        pts.append((x, y)); grid.setdefault((int(x / cs) % G, int(y / cs) % G), []).append((x, y))
    c = np.array(pts) / M; n = len(c)
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32)
    px = xs / N; py = ys / N
    wx = 0.006 * np.sin(2 * math.pi * (3 * py + 0.3 * np.sin(2 * math.pi * 2 * px))); wy = 0.006 * np.sin(2 * math.pi * (3 * px + 0.4 * np.sin(2 * math.pi * 2 * py)))
    P = np.stack([(px + wx).ravel() % 1.0, (py + wy).ravel() % 1.0], -1)
    C = np.concatenate([c + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); ix = np.tile(np.arange(n), 9)
    # 重みつきの割り方（点ごとに押す強さが違う = 蜂の巣のようにそろわない）。近い 9 点で決める
    nn = cKDTree(C).query(c, k=2)[0][:, 1]
    wg = (nn * rs.uniform(0.0, 0.95, n)) ** 2; wg = np.tile(wg, 9)
    d0, i0 = cKDTree(C).query(P, k=9)
    pw = d0 ** 2 - wg[i0]
    od = np.argsort(pw, axis=1); ii = np.take_along_axis(i0, od, 1); pw = np.take_along_axis(pw, od, 1); dd = np.take_along_axis(d0, od, 1)
    e = np.full(len(P), 9.0); pr = np.zeros(len(P))
    for k in range(1, 6):
        cc = np.sqrt(((C[ii[:, 0]] - C[ii[:, k]]) ** 2).sum(1))
        ek = (pw[:, k] - pw[:, 0]) / np.maximum(2 * cc, 1e-6)
        a, b = np.minimum(ix[ii[:, 0]], ix[ii[:, k]]), np.maximum(ix[ii[:, 0]], ix[ii[:, k]])
        up = ek < e
        e = np.where(up, ek, e); pr = np.where(up, a * 7919.0 + b, pr)
    h = np.abs(np.modf(np.sin(pr * 12.9898) * 43758.5453)[0])                                  # 境目 1 本ごとの乱数
    cell = ix[ii[:, 0]]
    rn = rs.uniform(0, 1, n); an = rn * 2 * math.pi                                             # 傾きの向き = 乱数そのもの（材が同じ式で読む）
    dlt = P - C[ii[:, 0]]
    rad = np.zeros(n); np.maximum.at(rad, cell, dd[:, 0])
    ramp = 0.5 + 0.5 * (dlt[:, 0] * np.cos(an[cell]) + dlt[:, 1] * np.sin(an[cell])) / np.maximum(rad[cell], 1e-5)
    em = e * M * 100.0                                                                          # 境目までの距離 cm
    wd = 0.55 + 1.15 * h ** 1.5                                                                 # 線の太さ cm
    line = np.clip(1.25 - em / wd, 0, 1) * (0.45 + 0.55 * h)
    glow = np.exp(-em / 3.4) * (0.25 + 0.75 * h)
    # 面の中の細いひび（別の細かい目の境・途切れ途切れ）
    c2 = rs.uniform(0, 1, (2600, 2)); C2 = np.concatenate([c2 + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); ix2 = np.tile(np.arange(2600), 9)
    d2, i2 = cKDTree(C2).query(P, k=2)
    e2 = (d2[:, 1] ** 2 - d2[:, 0] ** 2) / np.maximum(2 * np.sqrt(((C2[i2[:, 0]] - C2[i2[:, 1]]) ** 2).sum(1)), 1e-6) * M * 100.0
    h2 = np.abs(np.modf(np.sin((np.minimum(ix2[i2[:, 0]], ix2[i2[:, 1]]) * 7919.0 + np.maximum(ix2[i2[:, 0]], ix2[i2[:, 1]])) * 12.9898) * 43758.5453)[0])
    hair = np.clip(1.2 - e2 / 0.6, 0, 1) * (h2 > 0.62) * h2 * 0.75
    out = np.stack([np.clip(ramp, 0, 1), line, rn[cell], np.clip(np.maximum(glow * 0.85, hair), 0, 1)], -1).reshape(N, N, 4)
    return out.astype(np.float32)


TEXS = {
    "IceCell": lambda: tex_icecell(),   # RI1 段 1d: 割れて寄り集まった小さな氷の面
    "IceGrit": lambda: tex_icegrit(),   # RI1 段 1d: 砕けた氷のかけらの山
    "IceNet": lambda: tex_icenet(),     # RI1 段 1d: 下の層のひびの網目
    "Plus": lambda: tex_plus(),
    "Noise": lambda: tex_noise(512),
    "Cell": lambda: tex_cell(512),   # 段 2: 防弾ドームの細胞の目
    "Burst": lambda: _frames(8, 128, make_burst(21, 9, False, False)),
    "BurstH": lambda: _frames(8, 128, make_burst(33, 15, False, True)),   # r2: 割れた輪は「手で引いた弧」に見えた = 外す
    "Dust": lambda: _frames(8, 128, make_dust(5)),
    "Arc": lambda: tex_arc(),
    "Glint": lambda: tex_glint(),
}


def sheet(img, name, outdir):
    """下見: RGB と A を横に並べる（A は灰色）"""
    h, w = img.shape[:2]
    rgb = (np.clip(img[..., :3], 0, 1) * 255).astype(np.uint8)
    a = (np.clip(img[..., 3], 0, 1) * 255).astype(np.uint8)
    im = Image.new("RGB", (w * 2, h))
    im.paste(Image.fromarray(rgb), (0, 0)); im.paste(Image.fromarray(a).convert("RGB"), (w, 0))
    k = 1560 / im.width
    if k < 1:
        im = im.resize((1560, int(im.height * k)), Image.LANCZOS)
    im.save(os.path.join(outdir, "_sheet_%s.jpg" % name), quality=88)


def main():
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    want = sys.argv[2].split(",") if len(sys.argv) > 2 else list(TEXS)
    for nm in want:
        img = TEXS[nm]()
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(outdir, "T_X2_%s.png" % nm))
        sheet(img, nm, outdir)
        print("ok T_X2_%s %d × %d" % (nm, img.shape[1], img.shape[0]))


if __name__ == "__main__":
    main()
