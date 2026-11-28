# -*- coding: utf-8 -*-
"""scratch: print env600 (10 ms dB, 60 frames) and mel profile (64 bands -> 16 groups) of wav files."""
import sys, os
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import warnings
warnings.filterwarnings("ignore")
import xgear_sfx_analyze as A
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for a in sys.argv[1:]:
    p = a if os.path.isabs(a) else os.path.join(ROOT, "assets", "audio", "cc", a)
    y, fs = A.load(p)
    e = A.env600(y, fs)
    mp = A.mel_profile(y, fs)
    g = [mp[i:i + 4].mean() for i in range(0, 64, 4)]
    print(a)
    print("   env: " + " ".join("%d" % round(v) for v in e[:50]))
    print("   mel16: " + " ".join("%d" % round(v - max(g)) for v in g))
