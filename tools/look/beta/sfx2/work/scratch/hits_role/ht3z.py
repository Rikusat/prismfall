# -*- coding: utf-8 -*-
from ht3q import *
def score4(R, wc, sc):
    s = score3(R, wc, sc)
    extra = sum(max(0, m["sub_pct"] - 51.5) * 1.0 + max(0, m["file_low_db"] + 8.95) * 10 + max(0, -9.2 - m["file_low_db"]) * 10 + max(0, -12.9 - m["low_db"]) * 20 + max(0, m["file_punch_db"] + 6.45) * 10 for m, b in R)
    obj = abs(R[0][0]["file_punch_db"] + 6.6) + 0.5 * max(abs(m["file_punch_db"] + 6.6) for m, b in R)
    return (round(s[0] + extra, 3), round(obj, 3))
if __name__ == "__main__":
    b = {"sg": 0, "sf": 58, "so": 2.66, "hf": [190, 228, 266], "ho": [3.51, 3.51, 3.51], "hg": -6.5, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 900, "pg": -7.5, "pp": 5, "cg": -14.3, "kg": -7.5, "khpf": 600, "xg": 1, "xhpf": 900, "xd": 60, "lg": -5, "lhpf": 2000, "ld": 110, "wet": -8.5, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.5, "order": 2, "vst": 1.0}
    st = [dict(b), dict(b, hf=[180, 216, 252]), dict(b, hf=[176, 214, 256]), dict(b, hf=[184, 226, 262]), dict(b, sg=-0.5, hg=-6.2), dict(b, hf=[180, 216, 252], sg=-0.5, hg=-6.2)]
    search(S, mk, st, mutate3, score4, int(sys.argv[2]), seed=int(sys.argv[1]))
