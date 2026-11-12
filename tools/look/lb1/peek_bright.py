import glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
import lb_gap as G
d = sys.argv[1]
idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
def fr(n, s): return glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))[0]
for n in sys.argv[3].split(","):
    cm = G.class_map(fr(n, sys.argv[2]), (1600, 900))
    mask = cm == idx["CRYSTAL"]
    for s in sys.argv[4].split(","):
        rgb = np.asarray(Image.open(fr(n, s)).convert("RGB"))
        L, _ = G.lstar(rgb)
        v = L[mask]
        top = rgb[mask][np.argsort(v)[-200:]]
        print(n, s, "px", int(mask.sum()), "L* p99 %.1f p99.9 %.1f max %.1f" % (np.percentile(v, 99), np.percentile(v, 99.9), v.max()),
              "n>=90 %d n>=93 %d n>=96 %d" % ((v >= 90).sum(), (v >= 93).sum(), (v >= 96).sum()), "top200 mean rgb", top.mean(0).round(0), "max rgb", rgb[mask].max(0))
