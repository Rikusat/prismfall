# -*- coding: utf-8 -*-
"""x6_post — 下見（x6_look.py）の後処理を速く: 合成 → にじみ → 試合の色（x5_grade）を numba で。1920×1080 の 1 枚 = 約 0.1 秒（前 = 約 9 秒）。
使い方:  py -3 -X utf8 tools/vfx/x6_post.py check   … x5_grade.grade / ungrade とのずれ（255 段）を数える"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
sys.path.insert(0, HERE)
import x5_grade as G
from numba import njit, prange

NL, LO, HI = 81, -11.0, 6.0      # 線形の色の対数（2 を底）の表の目盛り
_FW = None


def _fwd():
    """grade を 81³ の表に焼く（1 回だけ・控える）"""
    global _FW
    if _FW is None:
        import hashlib
        k = hashlib.sha256((repr(sorted(G.T.items())) + hashlib.sha256(open(G.ROOT + "/data/look/LUT_CC_v1.png", "rb").read()).hexdigest() + "f1" + str((NL, LO, HI))).encode()).hexdigest()[:10]; p = "C:/xgear_tools/vfx_x2/look/x6_grade_%s.npy" % k
        if os.path.exists(p):
            _FW = np.load(p)
        else:
            g = np.exp2(np.linspace(LO, HI, NL)) - np.exp2(LO); B, Gg, R = np.meshgrid(g, g, g, indexing="ij"); _FW = G.grade(np.stack([R, Gg, B], -1).reshape(-1, 3)).reshape(NL, NL, NL, 3).astype(np.float32); np.save(p, _FW)
    return _FW


@njit(parallel=True, fastmath=True, cache=True)
def _tri(src, lut, n, lo, hi, mode, out):
    """mode 0 = 入力は 0〜1 の目盛り / 1 = 入力は線形の色（対数で引く）。出 = lut の値"""
    H, W = src.shape[0], src.shape[1]; e0 = 2.0 ** lo; k = (n - 1) / (hi - lo)
    for y in prange(H):
        for x in range(W):
            p0 = np.zeros(3, np.float32); i0 = np.zeros(3, np.int32)
            for c in range(3):
                v = src[y, x, c]
                q = (np.log2(max(v, 0.0) + e0) - lo) * k if mode == 1 else min(max(v, 0.0), 1.0) * (n - 1)
                q = min(max(q, 0.0), n - 1.0001); i = int(q); i0[c] = i; p0[c] = q - i
            for c in range(3):
                s = 0.0
                for d in range(8):
                    b, g, r = d >> 2, (d >> 1) & 1, d & 1
                    w = (p0[2] if b else 1 - p0[2]) * (p0[1] if g else 1 - p0[1]) * (p0[0] if r else 1 - p0[0])
                    s += w * lut[i0[2] + b, i0[1] + g, i0[0] + r, c]
                out[y, x, c] = s


@njit(parallel=True, fastmath=True, cache=True)
def _comp(raw, bg, lin, br):
    H, W = raw.shape[0], raw.shape[1]
    for y in prange(H):
        for x in range(W):
            a = min(max(raw[y, x, 3], 0.0), 1.0)
            for c in range(3):
                v = raw[y, x, c] + bg[y, x, c] * (1.0 - a); lin[y, x, c] = v; br[y, x, c] = min(max(v - max(bg[y, x, c], 1.0), 0.0), 6.0)


@njit(parallel=True, fastmath=True, cache=True)
def _down(a, q, out):
    for y in prange(out.shape[0]):
        for x in range(out.shape[1]):
            for c in range(3):
                s = 0.0
                for j in range(q):
                    for i in range(q):
                        s += a[y * q + j, x * q + i, c]
                out[y, x, c] = s / (q * q)


@njit(parallel=True, fastmath=True, cache=True)
def _addup(lin, b, q, k):
    H, W = lin.shape[0], lin.shape[1]; h, w = b.shape[0], b.shape[1]
    for y in prange(H):
        fy = min(max((y + 0.5) / q - 0.5, 0.0), h - 1.0001); iy = int(fy); fy -= iy
        for x in range(W):
            fx = min(max((x + 0.5) / q - 0.5, 0.0), w - 1.0001); ix = int(fx); ux = fx - ix
            for c in range(3):
                lin[y, x, c] += k * ((b[iy, ix, c] * (1 - ux) + b[iy, ix + 1, c] * ux) * (1 - fy) + (b[iy + 1, ix, c] * (1 - ux) + b[iy + 1, ix + 1, c] * ux) * fy)


def ungrade(srgb):
    """画面の色（0〜1・H×W×3）→ 線形"""
    G.ungrade(np.zeros((1, 1, 3))); o = np.empty(srgb.shape, np.float32); _tri(srgb.astype(np.float32), G._INV.astype(np.float32), G._INV.shape[0], 0.0, 1.0, 0, o); return np.exp(o)


def grade8(lin):
    o = np.empty(lin.shape, np.float32); _tri(lin.astype(np.float32), _fwd(), NL, LO, HI, 1, o); return (np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8)


def post(raw, bg, bloom=0.12):
    """raw = 効果（H×W×4・乗算済み）/ bg = 後ろの画の線形の色。にじみの元 = 描いた後 − 描く前"""
    from scipy.ndimage import gaussian_filter
    raw = raw.astype(np.float32); H, W = raw.shape[:2]; lin = np.empty((H, W, 3), np.float32); br = np.empty((H, W, 3), np.float32); _comp(raw, bg, lin, br)
    if bloom > 0 and br.max() > 0:
        for sg, k, q in ((W / 320., .5, 2), (W / 90., .3, 8), (W / 30., .2, 8)):
            d = np.empty((H // q, W // q, 3), np.float32); _down(br, q, d); d = gaussian_filter(d, (sg / q, sg / q, 0), mode="nearest"); _addup(lin, d, q, bloom * k)
    return grade8(lin)


if __name__ == "__main__":
    import time
    sys.stdout.reconfigure(encoding="utf-8"); rng = np.random.default_rng(5); a = np.exp2(rng.uniform(-9, 4.5, (400, 500, 1)) + rng.normal(0, 1.1, (400, 500, 3))).astype(np.float32); t = time.time(); f = grade8(a); t1 = time.time(); e = np.abs(f.astype(float) - G.grade(a) * 255); print("grade の表のずれ（255 段）: 中央 %.2f・99 %% %.2f・最大 %.2f ｜ 焼く + 引く %.2f 秒" % (np.median(e), np.percentile(e, 99), e.max(), t1 - t))
    s = rng.random((400, 500, 3)); u = ungrade(s); v = G.ungrade(s); e = np.abs(np.log(u) - np.log(v)); print("ungrade のずれ（対数）: 最大 %.4f" % e.max())
    r = np.zeros((1080, 1920, 4), np.float16); r[300:500, 400:900] = 3; b = np.full((1080, 1920, 3), .3, np.float32); post(r, b); t = time.time(); post(r, b); print("1 枚 %.2f 秒" % (time.time() - t))
