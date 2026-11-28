# -*- coding: utf-8 -*-
from kd3r import *
b = {"kg": 3.5, "kf": [200, 280], "klen": 24, "kfade": 12, "jg": 4.0, "xg": -1.5, "ng": -4.5, "t0": 105, "ig": -11.5, "lf": [196, 276], "lg": -4.5, "md": 60, "mlen": 76, "mfade": 36, "la": 6.0, "sg": 2, "sd": 50, "wg": -21.0, "gg": -3.5, "wet": -12.0, "t60": 400, "L": 615, "harm": -3.5, "drive": 2.4}
for tag, k in (("sg0.5 lg-4 wg-17 sd60", dict(sg=0.5, lg=-4.0, wg=-17, sd=60)), ("sg0 lg-3.5 wg-17 sd60", dict(sg=0.0, lg=-3.5, wg=-17, sd=60)), ("sg-0.5 lg-3.5 wg-16 sd70 harm-2.5", dict(sg=-0.5, lg=-3.5, wg=-16, sd=70, harm=-2.5)), ("sg0 lg-3.5 wg-17 sd60 kg4", dict(sg=0.0, lg=-3.5, wg=-17, sd=60, kg=4.0))):
    m, bb, e, w2, y = ev(dict(b, **k)); show(tag, m, bb, e, w2)
    print("    flow:", " ".join("%.0f" % v for v in e["flow"][:44]), "| aud %.0f sc %s lo%% %.0f cen %.0f" % (m["am"]["audible_ms"], score2(m, bb, e, w2), 100 * m["am"]["lo"], m["am"]["centroid"]))
