# -*- coding: utf-8 -*-
from ht3s import *
def score2(R, wc, sc):
    hard = 0; bad = 0.0
    for m, b in R:
        hard += len(b) + len(m["cfail"])
        bad += max(0, 5.6 - m["bright_pct"]) * 2.0 + max(0, 105 - m["t20_ms"]) / 5 + max(0, m["t20_ms"] - 240) / 10
        bad += max(0, m["train_gain_lu"] - 1.4) * 8 + max(0, m["file_punch_db"] + 6.45) * 12 + max(0, -10.7 - m["punch_db"]) * 6
        bad += max(0, m["file_low_db"] + 8.97) * 12 + max(0, -12.88 - m["low_db"]) * 12 + max(0, m["file_lufs"] + 16.18) * 12 + max(0, -16.6 - m["file_lufs"]) * 5
        bad += max(0, m["rise_ms"] - 6) * 0.5 + max(0, -2.75 - m["small_drop"]) * 5 + max(0, -17.5 - m["sub_db"]) * 2 + max(0, m["sub_pct"] - 51) * 0.5 + max(0, -5.5 - m["harm_db"]) * 2
        bad += max(0, -18.5 - min(m["oct_db"][0:7])) * 1.0 + max(0, 20 - m["train_depth_db"]) + max(0, m["harsh_pct"] - 40) * 0.3 + max(0, m["am"]["tpeak"] + 1.15) * 10 + max(0, m["am"]["audible_ms"] - 236) * 0.5
    bad += max(0, wc - 0.75) * 30 + max(0, 0.93 - sc) * 30
    obj = max(abs(m["file_low_db"] + 9.07) for m, b in R) + 0.3 * max(abs(m["file_punch_db"] + 6.6) for m, b in R)
    return (round(hard * 10 + bad, 3), round(obj, 3))
if __name__ == "__main__":
    st = [{"sg": 0, "sf": 58, "so": 2.0, "hf": [215], "ho": [4.3], "hg": -1.7, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 600, "pg": -7.0, "pp": 3, "cg": -12.1, "kg": -6.3, "khpf": 300, "xg": 1, "xhpf": 900, "xd": 80, "lg": -5, "lhpf": 1200, "ld": 110, "wet": -8, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.0, "order": 0}]
    st.append(dict(st[0], order=1)); st.append(dict(st[0], order=2)); st.append(dict(st[0], order=3)); st.append(dict(st[0], sg=0.3, wet=-7))
    search(S, mk, st, mutate, score2, int(sys.argv[2]), seed=int(sys.argv[1]))
