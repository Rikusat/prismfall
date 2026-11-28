# -*- coding: utf-8 -*-
from hd3r import *
import numpy as np
b = {"hf": [190, 228, 266], "ho": [1.5, 1.5, 1.5], "hg": -4.2, "sg": -1.2, "sf": 66, "so": 0.04, "md": 80, "mlen": 56, "mfade": 28, "kg": -1.5, "cg": -9.0, "cd": 8, "ag": -1, "ahpf": 2000, "ad": 90, "tg": -0.5, "thpf": 800, "td": 130, "tsrc": LATCH, "rg": -9.5, "rf": 2300, "rd": 95, "wet": -9, "t60": 400, "L": 198, "harm": -20.0, "drive": 0.6, "order": 1, "khpf": 350, "rhpf": 2200}
for tag, k in (("mlen60 f32", dict(mlen=60, mfade=32)), ("tg+0.5 ag0 hg-3.9", dict(tg=0.5, ag=0, hg=-3.9, sg=-0.9)), ("mlen60 f32 tg0 hg-4.0", dict(mlen=60, mfade=32, tg=0.0, hg=-4.0, sg=-1.0)), ("td160 thpf800 tg0", dict(td=160, tg=0.0, hg=-4.0, sg=-1.0))):
    R, wc, sc, ys = ev3(S, mk(**dict(b, **k))); line(tag, R, wc)
    for y in ys:
        fl = 20 * np.log10(np.maximum(W.rms_flow(y, 44100, 0.010), 1e-6)); print("     flow:", " ".join("%.0f" % v for v in fl[:20] - fl.max()))
