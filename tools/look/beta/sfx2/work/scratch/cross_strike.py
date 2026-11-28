# -*- coding: utf-8 -*-
"""scratch (read-only on other groups' wavs): my picks vs the picks of the other groups (new2_*/), + hit_taken LUFS + mtimes. Writes work/cross_strike.json."""
import sys, os, glob, warnings, json, time
warnings.filterwarnings("ignore")
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_analyze as A
import xgear_sfx_weight as W
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SPD = os.path.dirname(os.path.abspath(__file__))
CC = os.path.join(ROOT, "assets", "audio", "cc")
SET = ["rush", "armor_break", "impact", "wall_push", "canopy", "anchor_field", "decoy_out", "jam_pulse", "ray_land", "crystal_grow"]
mine = "beam_repair beam_stun scan drone ray_warn recovery_field mirage".split()
oth = [p for p in sorted(glob.glob(os.path.join(CC, "new2_*", "*.wav"))) if "new2_energy" not in p and os.path.basename(p)[:-4] in SET and os.path.basename(p)[:-4] != "crystal_grow"]
rows = []
for n in mine:
    y1 = A.load(os.path.join(CC, "new2_energy", n + ".wav")); a1 = A.metrics(*y1)["audible_ms"]
    for p in oth:
        y2 = A.load(p); a2 = A.metrics(*y2)["audible_ms"]
        rs = float(np.corrcoef(A.mel_profile(*y1), A.mel_profile(*y2))[0, 1]); re_ = float(np.corrcoef(A.env600(*y1), A.env600(*y2))[0, 1])
        dr = max(a1, a2) / min(a1, a2)
        rows.append({"a": n, "b": os.path.basename(p)[:-4], "r_spec": rs, "r_env": re_, "ratio": dr, "close": bool(rs >= .95 and re_ >= .90 and dr <= 1.25), "margin": max(0.95 - rs, 0.90 - re_, dr - 1.25)})
rows.sort(key=lambda r: r["margin"])
mt = sorted(set(time.strftime("%H:%M", time.localtime(os.path.getmtime(p))) for p in oth))
ht = os.path.join(CC, "new2_hits", "hit_taken.wav")
info = {"n_other": len(oth), "others": [os.path.basename(p)[:-4] for p in oth], "mtimes": mt}
if os.path.isfile(ht):
    y, fs = A.load(ht)
    m = W.measure(y, fs, "")
    info["hit_taken"] = {"lufs": m["lufs"], "low_db": m["low_db"], "punch_db": m["punch_db"], "mtime": time.strftime("%H:%M", time.localtime(os.path.getmtime(ht)))}
ul = {}
for n in ("ray_warn", "recovery_field", "mirage"):
    y, fs = A.load(os.path.join(CC, "new2_energy", n + ".wav"))
    ul[n] = W.measure(y, fs, "")["lufs"]
info["ult_lufs"] = ul
json.dump({"info": info, "rows": rows}, open(os.path.join(SPD, "work", "cross_strike.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(info)
print(sum(r["close"] for r in rows), "close /", len(rows))
for r in rows[:8]:
    print("%s ↔ %s r_spec %.2f r_env %.2f 長さ比 %.2f 余白 %.2f" % (r["a"], r["b"], r["r_spec"], r["r_env"], r["ratio"], r["margin"]))
