import sys, os, json, warnings
warnings.filterwarnings("ignore")
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_analyze as A
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
CC = os.path.join(ROOT, "assets", "audio", "cc")
def c8(p1, p2):
    y1, y2 = A.load(os.path.join(CC, p1)), A.load(os.path.join(CC, p2))
    a1, a2 = A.metrics(*y1)["audible_ms"], A.metrics(*y2)["audible_ms"]
    rs = float(np.corrcoef(A.mel_profile(*y1), A.mel_profile(*y2))[0, 1]); re_ = float(np.corrcoef(A.env600(*y1), A.env600(*y2))[0, 1])
    dr = max(a1, a2) / min(a1, a2)
    print("%s ↔ %s r_spec %.3f r_env %.3f ratio %.2f %s" % (p1, p2, rs, re_, dr, "CLOSE" if (rs >= .95 and re_ >= .90 and dr <= 1.25) else ""))
for a, b in [("cand2/beam_stun__A.wav", "new2_strike/decoy_out.wav"), ("cand2/beam_stun__B.wav", "new2_strike/decoy_out.wav"), ("cand2/beam_stun__C.wav", "new2_strike/decoy_out.wav"),
             ("new2_energy/beam_repair.wav", "new2_strike/wall_push.wav"), ("new2_energy/beam_repair.wav", "cand2/wall_push__B.wav"), ("new2_energy/beam_repair.wav", "cand2/wall_push__A.wav"), ("new2_energy/beam_repair.wav", "cand2/wall_push__C.wav"),
             ("cand2/road__B.wav", "cand2/cloak_on__B.wav"), ("cand2/road__A.wav", "cand2/cloak_on__A.wav"), ("cand2/beam_repair__B.wav", "cand2/scan__B.wav"),
             ("new2_energy/mirage.wav", "new2_strike/anchor_field.wav"), ("new2_energy/mirage.wav", "new2_strike/impact.wav"), ("new2_energy/mirage.wav", "new2_energy/recovery_field.wav"), ("new2_energy/drone.wav", "new2_strike/canopy.wav")]:
    c8(a, b)
