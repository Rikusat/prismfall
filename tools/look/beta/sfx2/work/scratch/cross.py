# -*- coding: utf-8 -*-
"""scratch (read-only on other groups' wavs): C8 between my picks (new2_energy) and whatever stage-2 wavs of the other members of the same C8 set exist
(cand2/<name>__X.wav and new2_*/<name>.wav). Falls back to stage-1 (new/) for members that have no stage-2 file yet."""
import sys, os, glob
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import warnings
warnings.filterwarnings("ignore")
import xgear_sfx_analyze as A
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CC = os.path.join(ROOT, "assets", "audio", "cc")
MINE = "beam_repair beam_stun scan drone scope_in barrier_on road fly_up cloak_on ray_warn recovery_field mirage".split()
SETS = {"技": ["rush", "armor_break", "impact", "wall_push", "canopy", "anchor_field", "beam_repair", "beam_stun", "recovery_field", "scan", "drone", "ray_warn", "decoy_out", "jam_pulse", "mirage"],
        "右": ["scope_in", "barrier_on", "road", "fly_up", "cloak_on"]}
tot = 0
for sn, ns in SETS.items():
    mine = [(n, os.path.join(CC, "new2_energy", n + ".wav")) for n in ns if n in MINE]
    oth = []
    for n in ns:
        if n in MINE:
            continue
        fs_ = sorted(glob.glob(os.path.join(CC, "cand2", n + "__*.wav"))) + [p for p in sorted(glob.glob(os.path.join(CC, "new2_*", n + ".wav"))) if "new2_energy" not in p]
        if not fs_:
            fs_ = [os.path.join(CC, "new", n + ".wav")]
        oth += [(n, p) for p in fs_]
    rows = []
    for n1, p1 in mine:
        y1 = A.load(p1); m1 = A.metrics(*y1)["audible_ms"]
        for n2, p2 in oth:
            y2 = A.load(p2); m2 = A.metrics(*y2)["audible_ms"]
            rs = float(np.corrcoef(A.mel_profile(*y1), A.mel_profile(*y2))[0, 1]); re_ = float(np.corrcoef(A.env600(*y1), A.env600(*y2))[0, 1])
            dr = max(m1, m2) / min(m1, m2)
            tag = os.path.relpath(p2, CC).replace("\\", "/")
            rows.append((rs + re_, n1, tag, rs, re_, dr, rs >= 0.95 and re_ >= 0.90 and dr <= 1.25))
    rows.sort(reverse=True)
    bad = [r for r in rows if r[6]]
    tot += len(bad)
    print("C8 %s: 私の残した音 ↔ ほかの群（在る物）= 近すぎる組 %d / %d" % (sn, len(bad), len(rows)))
    for r in rows[:8] + [b for b in bad if b not in rows[:8]]:
        print("   %s ↔ %s r_spec %.2f r_env %.2f 長さ比 %.2f %s" % (r[1], r[2], r[3], r[4], r[5], "🔴" if r[6] else ""))
print("total", tot)
