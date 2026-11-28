import sys, os
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_raw as RW
import xgear_sfx_analyze as A
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for src, dur in (("portal-unfold", None), ("portal-unfold", 1.0), ("portal-unfold", 0.5), ("energy-shield-overload-collapse", 0.9), ("healing-spell-bloom", 0.55), ("healing-spell-bloom", None)):
    lay = {"id": src}
    if dur: lay["durationSec"] = dur
    y, fs, _ = RW.render_design({"id": "t", "layers": [lay]})
    e = A.env_db(y, fs, 50); e = e - e.max()
    print(src, dur, "%.0f ms" % (1000 * len(y) / fs), " ".join("%d" % round(v) for v in e[:36]))
