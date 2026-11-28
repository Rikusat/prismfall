# -*- coding: utf-8 -*-
from ht3r import *
b = {"sg": 0, "sf": 58, "so": 1.83, "hf": [215], "ho": [3.32], "hg": -0.7, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 600, "pg": -7.5, "pp": 3, "cg": -11.8, "kg": -7.2, "khpf": 600, "xg": 1, "xhpf": 900, "xd": 80, "lg": -5, "lhpf": 2000, "ld": 110, "wet": -8, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.0, "order": 0, "vst": 1.5}
res = []
for order in (0, 1, 2, 3):
    for f in range(198, 262, 6):
        p = dict(b, hf=[f], order=order)
        R, wc, sc, ys = ev3(S, mk(**p))
        s = score2(R, wc, sc)
        res.append((wc, s[0], order, f))
        print("order %d f %d wc %.2f sc %.1f low %s pun %s rise %s" % (order, f, wc, s[0], "/".join("%.2f" % m["low_db"] for m, _ in R), "/".join("%.2f" % m["file_punch_db"] for m, _ in R), "/".join("%.1f" % m["rise_ms"] for m, _ in R)))
        sys.stdout.flush()
