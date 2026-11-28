# -*- coding: utf-8 -*-
from hd3s import *
def score2(R, wc, sc):
    hard = 0; bad = 0.0
    for m, b in R:
        hard += len(b) + len(m["cfail"])
        bad += max(0, 10.8 - m["bright_pct"]) * 2.0 + max(0, 120 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 160) / 10 + max(0, m["low_t20_ms"] - 55) / 5
        bad += max(0, m["train_gain_lu"] - 1.85) * 8 + max(0, -18.05 - m["file_low_db"]) * 10 + max(0, -10.5 - m["punch_db"]) * 6 + max(0, m["rise_ms"] - 5) * 0.5
        bad += max(0, -2.6 - m["small_drop"]) * 5 + max(0, -20.5 - m["sub_db"]) * 2 + max(0, m["sub_pct"] - 50) * 0.3 + max(0, m["pure"] - 0.36) * 10 + max(0, m["sweep_oct"] - 0.2) * 4
        bad += max(0, abs(m["file_lufs"] + 23.5) - 0.6) * 5 + max(0, m["harsh_pct"] - 38) * 0.3 + max(0, m["high_pct"] - 11) * 0.5 + max(0, -5.0 - m["harm_db"]) * 2
        bad += max(0, -18.0 - min(m["oct_db"][1:7])) * 1.0 + max(0, 22 - m["train_depth_db"]) + max(0, m["file_low_db"] + 15.4) * 5
    bad += max(0, wc - 0.74) * 25 + max(0, 0.94 - sc) * 30
    obj = -min(m["file_low_db"] for m, b in R)
    return (round(hard * 10 + bad, 3), round(obj, 3))
if __name__ == "__main__":
    st = [{"hf": [190, 228, 266], "ho": [1.5, 1.5, 1.5], "hg": -4.5, "sg": -1.5, "sf": 62, "so": 0.04, "md": 80, "mlen": 56, "mfade": 28, "kg": -1.5, "cg": -9.5, "cd": 12, "ag": -1, "ahpf": 2000, "ad": 90, "tg": -2.0, "thpf": 800, "td": 130, "tsrc": LATCH, "rg": -10, "rf": 2300, "rd": 90, "wet": -9, "t60": 400, "L": 194, "harm": -19.5, "drive": 0.6, "order": 1, "khpf": 350, "rhpf": 2200}]
    st.append(dict(st[0], kg=0.0, ag=0.0)); st.append(dict(st[0], kg=0.5, rg=-8, rd=110))
    search(S, mk, st, mutate, score2, int(sys.argv[2]), seed=int(sys.argv[1]))
