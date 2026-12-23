# -*- coding: utf-8 -*-
"""x5_grade — 盤面 B の試合中の色の仕上げ（L-A の後処理 + LUT）を、エンジンの PostProcessCombineLUTs.usf と同じ順で解く = 下見の色をゲームに合わせるための物。
   grade(線形の色 n×3) → 画面の色 0〜1 / ungrade(画面の色) → 線形（33³ の逆の表を 1 回だけ作って控える）。
   値の出どころ = tools/ue/cpp_src/XGear/XGearTuning.h の LA::CC（FilmSlope .84 / Toe .50 / Shoulder .26 / BlackClip 0 / WhiteClip .04 / 彩度 1.22 / コントラスト 1.08 / 影の利得 / 明部の彩度 1.05 / LUT .8）
使い方:  py -3 -X utf8 tools/vfx/x5_grade.py check     … 行って戻る誤差・白の材の枚（cal1）から光を戻した時に、基の明るさによらず同じ値になるか"""
import hashlib
import math
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
CACHE = "C:/xgear_tools/vfx_x2/look/x5_ungrade_%s.npy"


def _tun():
    """値は字で写さず、ゲームの表から読む"""
    s = open(ROOT + "/tools/ue/cpp_src/XGear/XGearTuning.h", encoding="utf-8").read(); i = s.index("constexpr float FilmSlope        = "); b = s[i:i + 3200]
    g = lambda n: float(re.search(r"\b%s\s*=\s*(-?[\d.]+)f?" % n, b).group(1))
    return dict(slope=g("FilmSlope"), toe=g("FilmToe"), sh=g("FilmShoulder"), bc=g("FilmBlackClip"), wc=g("FilmWhiteClip"), sat=g("Saturation"), con=g("Contrast"), sg=(g("ShadowGainR"), g("ShadowGainG"), g("ShadowGainB")), hs=g("HighlightSat"), lut=g("LutIntensity"))


T = _tun()
AP1_XYZ = np.array([[0.6624541811, 0.1340042065, 0.1561876870], [0.2722287168, 0.6740817658, 0.0536895174], [-0.0055746495, 0.0040607335, 1.0103391003]])
XYZ_AP1 = np.linalg.inv(AP1_XYZ)
AP0_XYZ = np.array([[0.9525523959, 0.0, 0.0000936786], [0.3439664498, 0.7281660966, -0.0721325464], [0.0, 0.0, 1.0088251844]])
XYZ_AP0 = np.linalg.inv(AP0_XYZ)
S_XYZ = np.array([[0.4123907993, 0.3575843394, 0.1804807884], [0.2126390059, 0.7151686788, 0.0721923154], [0.0193308187, 0.1191947798, 0.9505321522]])
D60_65 = np.array([[0.9872240000, -0.0061132700, 0.0159533000], [-0.0075983600, 1.0018600000, 0.0053301900], [0.0030725700, -0.0050959500, 1.0816800000]])
AP1_S = np.linalg.inv(S_XYZ) @ D60_65 @ AP1_XYZ
S_AP1 = np.linalg.inv(AP1_S)
YV = AP1_XYZ[1]
WIDE = np.array([[0.5441691, 0.2395926, 0.1666943], [0.2394656, 0.7021530, 0.0583814], [-0.0023439, 0.0361834, 1.0552183]])
EXPAND = XYZ_AP1 @ WIDE @ AP1_S
_A02 = XYZ_AP1 @ AP0_XYZ; _A20 = XYZ_AP0 @ AP1_XYZ
BLUE = _A02 @ np.array([[0.9404372683, -0.0183068787, 0.0778696104], [0.0083786969, 0.8286599939, 0.1629613092], [0.0005471261, -0.0008833746, 1.0003362486]]) @ _A20
BLUEI = _A02 @ np.array([[1.06318, 0.0233956, -0.0865726], [-0.0106337, 1.20632, -0.19569], [-0.000590887, 0.00105248, 0.999538]]) @ _A20


def _curve(x):
    sl, toe_, sh, bc, wc = T["slope"], T["toe"], T["sh"], T["bc"], T["wc"]; ts = 1 + bc - toe_; ss = 1 + wc - sh
    if toe_ > .8:
        tm = (1 - toe_ - .18) / sl + math.log10(.18)
    else:
        bt = (.18 + bc) / ts - 1; tm = math.log10(.18) - .5 * math.log((1 + bt) / (1 - bt)) * (ts / sl)
    sm = (1 - toe_) / sl - tm; shm = sh / sl - sm; lc = np.log10(np.maximum(x, 1e-9)); st = sl * (lc + sm)
    to = -bc + (2 * ts) / (1 + np.exp((-2 * sl / ts) * (lc - tm))); so = (1 + wc) - (2 * ss) / (1 + np.exp((2 * sl / ss) * (lc - shm)))
    to = np.where(lc < tm, to, st); so = np.where(lc > shm, so, st); t = np.clip((lc - tm) / (shm - tm), 0, 1); t = 1 - t if shm < tm else t; t = (3 - 2 * t) * t * t
    return np.maximum(0, to + (so - to) * t)


def _cc(c, sat, con, gain):
    y = (c @ YV)[..., None]; c = np.maximum(0, y + (c - y) * sat); return np.power(c / .18, con) * .18 * np.asarray(gain)


_LUT = None


def _lut(g):
    global _LUT
    if _LUT is None:
        from PIL import Image
        a = np.asarray(Image.open(ROOT + "/data/look/LUT_CC_v1.png").convert("RGB")).astype(float) / 255; _LUT = a.reshape(16, 16, 16, 3).transpose(1, 0, 2, 3)      # [b][g][r]
    p = np.clip(g, 0, 1) * 15; i = np.minimum(p.astype(int), 14); f = p - i; o = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[..., 0] if dr else 1 - f[..., 0]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 2] if db else 1 - f[..., 2]); o = o + w[..., None] * _LUT[i[..., 2] + db, i[..., 1] + dg, i[..., 0] + dr]
    return o


def s2l(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def l2s(c):
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055)


def smo(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def grade(lin):
    c = np.maximum(np.asarray(lin, float), 0) @ S_AP1.T; y = np.maximum(c @ YV, 1e-9); ch = c / y[..., None]; d = ((ch - 1) ** 2).sum(-1); e = (1 - np.exp2(-4 * d)) * (1 - np.exp2(-4 * y * y)); c = c + (c @ EXPAND.T - c) * e[..., None]
    y = c @ YV; ws = 1 - smo(0, .09, y); wh = smo(.5, 1., y); wm = 1 - ws - wh; one = (1., 1., 1.)
    c = _cc(c, T["sat"], T["con"], T["sg"]) * ws[..., None] + _cc(c, T["sat"], T["con"], one) * wm[..., None] + _cc(c, T["sat"] * T["hs"], T["con"], one) * wh[..., None]
    c = c + (c @ BLUE.T - c) * .6; c = np.maximum(c, 0)
    y = (c @ YV)[..., None]; k = np.maximum(0, y + (c - y) * .96); k = _curve(k); y = (k @ YV)[..., None]; k = np.maximum(0, y + (k - y) * .93)
    c = k + (k @ BLUEI.T - k) * .6; f = np.clip(np.maximum(c @ AP1_S.T, 0), 0, 1); g = l2s(f); g = g * (1 - T["lut"]) + _lut(g) * T["lut"]
    return np.clip(g, 0, 1)


_INV = None


def _solve(tgt):
    """画面の色 → 線形（対数の上で、数の傾きで寄せる）"""
    x = np.log(np.maximum(s2l(tgt), 1e-4) * .8 + 1e-4); best = x.copy(); be = np.full(len(x), 1e9); lam = 1.
    for it in range(60):
        f = grade(np.exp(x)); r = f - tgt; e = (r * r).sum(-1); m = e < be; best[m] = x[m]; be[m] = e[m]; J = np.zeros((len(x), 3, 3)); h = 1e-3
        for k in range(3):
            q = x.copy(); q[:, k] += h; J[:, :, k] = (grade(np.exp(q)) - f) / h
        A = np.einsum("nki,nkj->nij", J, J) + np.eye(3) * 2e-5; b = np.einsum("nki,nk->ni", J, r); d = np.linalg.solve(A, b[..., None])[..., 0]; x = np.clip(x - np.clip(d, -.6, .6) * lam, -12, 3.2)
    return np.exp(best), np.sqrt(be)


def ungrade(srgb):
    global _INV
    N = 41
    if _INV is None:
        k = hashlib.sha256((repr(sorted(T.items())) + hashlib.sha256(open(ROOT + "/data/look/LUT_CC_v1.png", "rb").read()).hexdigest() + "v2").encode()).hexdigest()[:10]; p = CACHE % k
        if os.path.exists(p):
            _INV = np.load(p)
        else:
            g = np.linspace(0, 1, N); B, G, R = np.meshgrid(g, g, g, indexing="ij"); x, e = _solve(np.stack([R, G, B], -1).reshape(-1, 3)); _INV = np.log(np.maximum(x, 1e-5)).reshape(N, N, N, 3); os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, _INV)
    s = np.asarray(srgb, float); p = np.clip(s, 0, 1) * (N - 1); i = np.minimum(p.astype(int), N - 2); f = p - i; o = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (f[..., 0] if dr else 1 - f[..., 0]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 2] if db else 1 - f[..., 2]); o = o + w[..., None] * _INV[i[..., 2] + db, i[..., 1] + dg, i[..., 0] + dr]
    return np.exp(o)


if __name__ == "__main__":
    import time
    print("値", T); t = time.time(); rng = np.random.default_rng(3); a = rng.random((20000, 3)) * .8 + .1; b = grade(ungrade(a)); e = np.abs(a - b).max(-1); print("逆の表 %.1f 秒 ｜ 画面 → 線形 → 画面のずれ（255 段）: 中央 %.2f・90 %% %.2f・最大 %.1f" % (time.time() - t, *(np.percentile(e, [50, 90, 100]) * 255)))
    print("灰 0.18 / 0.5 / 1 / 4 →", (grade(np.array([[.18] * 3, [.5] * 3, [1.] * 3, [4.] * 3])) * 255).round().astype(int).tolist())
    from PIL import Image
    D = "C:/xgear_tools/ri1vfx/cap/cal1/"
    if os.path.exists(D):
        im = {k: np.asarray(Image.open(D + "F1_%04d.jpg" % i).convert("RGB")).astype(float) / 255 for i, k in ((4, .125), (2, .25), (1, .5), (3, 1.))}; H, W = im[.5].shape[:2]; bx = (slice(int(.62 * H), int(.98 * H)), slice(int(.70 * W), int(.99 * W))); alb = np.array([.86, .93, .98]); q = {k: ungrade(v[bx].reshape(-1, 3)) / k / alb for k, v in im.items()}; o = np.argsort(q[.25] @ [.2126, .7152, .0722]); n = len(o)
        for a, z in ((0, .05), (.05, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .95), (.95, 1.)):
            print("明るさの順 %3d〜%3d %% の光 ÷ 基の色: " % (a * 100, z * 100) + " | ".join("KB%.3f %s" % (k, q[k][o[int(a * n):int(z * n)]].mean(0).round(2)) for k in (.125, .25, .5, 1.)))
