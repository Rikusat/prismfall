import glob, os, sys
import numpy as np
from PIL import Image
S = os.path.dirname(os.path.abspath(__file__))
def fr(d, n, s):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))
    return c[0] if len(c) == 1 else None
old = os.path.join(os.path.dirname(S), "lb0", "c1")
new = os.path.join(S, "g2")
print("| frame | LB 0 (new build) vs C-2N-G build: mean abs diff /255 | px diff > 8 | same-run repeat (old A vs A2) mean | px > 8 |")
for n in ("vf", "va", "xcv", "xhp", "d3m", "d3mR", "xcr", "xck", "xcc", "m2", "d2m", "d6", "v3", "xgw", "xrc"):
    a, b, a2 = fr(old, n, "A"), fr(new, n, "B1"), fr(old, n, "A2")
    if not a or not b:
        continue
    A = np.asarray(Image.open(a).convert("RGB")).astype(np.int16); B = np.asarray(Image.open(b).convert("RGB")).astype(np.int16)
    d = np.abs(A - B).max(-1)
    A2 = np.asarray(Image.open(a2).convert("RGB")).astype(np.int16) if a2 else A
    d2 = np.abs(A - A2).max(-1)
    print("| %s | %.3f | %.3f%% | %.3f | %.3f%% |" % (n, np.abs(A - B).mean(), 100 * (d > 8).mean(), np.abs(A - A2).mean(), 100 * (d2 > 8).mean()))
