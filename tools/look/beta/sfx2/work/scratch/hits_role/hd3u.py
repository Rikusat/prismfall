# -*- coding: utf-8 -*-
from hd3r import *
b = {"hf": [190, 228, 266], "ho": [1.5, 1.5, 1.5], "hg": -4.2, "sg": -1.2, "sf": 66, "so": 0.04, "md": 80, "mlen": 56, "mfade": 28, "kg": -1.5, "cg": -9.0, "cd": 8, "ag": -1, "ahpf": 2000, "ad": 90, "tg": -0.5, "thpf": 800, "td": 130, "tsrc": LATCH, "rg": -10, "rf": 2300, "rd": 75, "wet": -9, "t60": 400, "L": 198, "harm": -20.0, "drive": 0.6, "order": 1, "khpf": 350, "rhpf": 2200}
import numpy as np
for tag, k in (("L198", {}), ("rd95 rg-9.5", dict(rd=95, rg=-9.5)), ("wet-8", dict(wet=-8)), ("rd110 rg-10 wet-8.5", dict(rd=110, wet=-8.5)), ("ad110 rd95", dict(ad=110, rd=95))):
    R, wc, sc, ys = ev3(S, mk(**dict(b, **k))); line(tag, R, wc)
    for y in ys[:1]:
        fl = 20 * np.log10(np.maximum(W.rms_flow(y, 44100, 0.010), 1e-6)); print("     flow v0:", " ".join("%.0f" % v for v in fl[:20] - fl.max()))
