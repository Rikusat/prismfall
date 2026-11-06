# -*- coding: utf-8 -*-
"""C-2N-B: 走行の框で「ある類の物が画面の何 % に写るか」を描かずに出す解析の計器（描いた型抜きと並べる 2 通り目）。
   ① 対象の類の三角形だけを框へ射影して奥行きバッファに塗る（各画素 = 対象のいちばん手前の面の奥行き）
   ② 各画素の光線を、カメラから対象の面の 1m 手前まで 0.5m おきに進め、遮る物に当たれば見えない:
      地面 = 走れる面のラスタ（高さ）+ 遮るもの（B.solids の足元の多角形の頂の高さ）/ 浮いた板 = 走れない台の板（水道橋の 8 弧など）の下と上の高さ
   🔴 数えない物（描いた型抜きとの差になる）: 結晶の群生・橋脚・縁の岩・遠景・空の光の輪（対象でないとき）= 細い物と遠い物
   既定の解像度 = 型抜きと同じ 800 × 450。"""
import math

import numpy as np
from PIL import Image, ImageDraw

import c2n_kit as K


def _poly_mask(X, Y, pts):
    inside = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        cond = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / ((y2 - y1) if y2 != y1 else 1e-12) + x1)
        inside ^= cond
    return inside


class Scene:
    """遮る物の格子（1m）: hf = 地面の高さ（走れる面と遮るものの頂の高い方）/ slab = 浮いた板（下・上）"""

    def __init__(self, B, skip_solids=("core",), slab_names=("halo_",), extra_hf=None):
        R = B._R
        self.B, self.res, self.x0, self.y0, self.nx, self.ny = B, R["res"], R["x0"], R["y0"], R["nx"], R["ny"]
        # 浮いた板の分だけ格子を広げる（水道橋は走れる面の外形の内なので広げなくてよい）
        hf = np.where(R["top"] > -1e8, R["top"], -1e9).astype(np.float64)
        X, Y = np.meshgrid(self.x0 + (np.arange(self.nx) + 0.5) * self.res, self.y0 + (np.arange(self.ny) + 0.5) * self.res)
        for s in B.solids:
            if s["name"].startswith(tuple(skip_solids)):
                continue
            m = _poly_mask(X, Y, s["pts"])
            hf = np.where(m, np.maximum(hf, s["z1"]), hf)
        if extra_hf is not None:
            hf = np.maximum(hf, extra_hf(X, Y))
        self.hf = hf
        lo = np.full(hf.shape, 1e9)
        hi = np.full(hf.shape, -1e9)
        for d in B.decks:
            if d["walk"] or not d["name"].startswith(tuple(slab_names)) or d["kind"] != "ring":
                continue
            g = d["geom"]
            Rr = np.hypot(X - g[0], Y - g[1])
            A = (np.degrees(np.arctan2(Y - g[1], X - g[0])) - g[4]) % 360.0
            m = (Rr >= g[2]) & (Rr <= g[3]) & (A <= (g[5] - g[4]) + 1e-6)
            z = d["z"](g[0], g[1])
            lo = np.where(m, np.minimum(lo, z - 2.0), lo)      # 水道橋の床板 = 厚さ 2m（design: thick=2.0）
            hi = np.where(m, np.maximum(hi, z), hi)
        self.slab_lo, self.slab_hi = lo, hi

    def blocked(self, P):
        """P = (N, 3) の点 → 遮る物の中か"""
        i = ((P[:, 0] - self.x0) / self.res).astype(np.int64)
        j = ((P[:, 1] - self.y0) / self.res).astype(np.int64)
        inb = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
        out = np.zeros(len(P), bool)
        ii, jj, zz = i[inb], j[inb], P[inb, 2]
        out[inb] = (self.hf[jj, ii] > zz) | ((self.slab_lo[jj, ii] <= zz) & (zz <= self.slab_hi[jj, ii]))
        return out


def _rays(cam, W, H):
    fwd, right, up = K.cam_basis(cam)
    fwd, right, up = np.array(fwd), np.array(right), np.array(up)
    th = math.tan(math.radians(cam["hfov"]) / 2)
    u = (np.arange(W) + 0.5) / W * 2 - 1
    v = 1 - (np.arange(H) + 0.5) / H * 2
    U, V = np.meshgrid(u, v)
    d = fwd[None, None, :] + U[..., None] * th * right[None, None, :] + V[..., None] * th * (H / W) * up[None, None, :]
    return d / np.linalg.norm(d, axis=2, keepdims=True), fwd


def depth_buffer(B, cam, classes, W=800, H=450):
    """対象の類の三角形を射影して、各画素のいちばん手前の奥行き（カメラの前向きの距離）。写らない画素 = inf"""
    fwd, right, up = (np.array(v) for v in K.cam_basis(cam))
    th = math.tan(math.radians(cam["hfov"]) / 2)
    loc = np.array(cam["loc"])
    zbuf = np.full((H, W), np.inf)
    for cls in classes:
        m = B.M[cls]
        if not m.I:
            continue
        P = np.array(m.P, dtype=np.float64) - loc
        zf = P @ fwd
        xn = (P @ right) / np.maximum(zf, 1e-6) / th
        yn = (P @ up) / np.maximum(zf, 1e-6) / (th * H / W)
        px, py = (xn + 1) / 2 * W, (1 - yn) / 2 * H
        I = np.array(m.I, dtype=np.int64).reshape(-1, 3)
        for a, b, c in I:
            if zf[a] <= 0.05 or zf[b] <= 0.05 or zf[c] <= 0.05:
                continue
            xs, ys = (px[a], px[b], px[c]), (py[a], py[b], py[c])
            x0, x1 = max(0, int(math.floor(min(xs)))), min(W - 1, int(math.ceil(max(xs))))
            y0, y1 = max(0, int(math.floor(min(ys)))), min(H - 1, int(math.ceil(max(ys))))
            if x0 > x1 or y0 > y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-12:
                continue
            l1 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            l2 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            l3 = 1 - l1 - l2
            inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if not inside.any():
                continue
            # 遠近の補間（1/z を補間）
            iz = l1 / zf[a] + l2 / zf[b] + l3 / zf[c]
            z = 1.0 / np.maximum(iz, 1e-9)
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = inside & (z < sub)
            sub[upd] = z[upd]
    return zbuf


def visible_frac(B, cam, classes, scene, W=800, H=450, step=0.5, chunk=4000, return_mask=False):
    """対象の類が画面の何 %（遮る物で隠れた画素を除く）。戻り = {frac, frac_raw, rows(上から %), cols(左から %)}"""
    zbuf = depth_buffer(B, cam, classes, W, H)
    cov = np.isfinite(zbuf)
    raw = float(cov.mean())
    if not cov.any():
        return {"frac": 0.0, "frac_raw": 0.0, "rows": None, "cols": None} if not return_mask else ({"frac": 0.0, "frac_raw": 0.0, "rows": None, "cols": None}, cov)
    dirs, fwd = _rays(cam, W, H)
    loc = np.array(cam["loc"])
    jj, ii = np.nonzero(cov)
    vis = np.ones(len(jj), bool)
    for s in range(0, len(jj), chunk):
        J, I = jj[s:s + chunk], ii[s:s + chunk]
        D = dirs[J, I]                                   # (n, 3)
        t_end = zbuf[J, I] / np.maximum(D @ fwd, 1e-6) - 1.0
        nmax = int(np.max(t_end) / step) + 1
        blk = np.zeros(len(J), bool)
        for k in range(1, nmax + 1):
            t = k * step
            act = (t < t_end) & ~blk
            if not act.any():
                break
            P = loc[None, :] + t * D[act]
            hit = scene.blocked(P)
            idx = np.nonzero(act)[0]
            blk[idx[hit]] = True
        vis[s:s + chunk] = ~blk
    m = np.zeros(cov.shape, bool)
    m[jj[vis], ii[vis]] = True
    out = {"frac": float(m.mean()), "frac_raw": raw}
    if m.any():
        y, x = np.nonzero(m)
        out["rows"] = [round(100 * y.min() / H, 1), round(100 * y.max() / H, 1)]
        out["cols"] = [round(100 * x.min() / W, 1), round(100 * x.max() / W, 1)]
    else:
        out["rows"] = out["cols"] = None
    return (out, m) if return_mask else out


def save_mask(m, path):
    Image.fromarray((m * 255).astype(np.uint8)).save(path)
