import sys, glob, os
import numpy as np
from PIL import Image
d, n, a, b, out = sys.argv[1:6]
def fr(s):
    return glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s)))[0]
A = np.asarray(Image.open(fr(a)).convert("RGB")).astype(np.float32)
B = np.asarray(Image.open(fr(b)).convert("RGB")).astype(np.float32)
la, lb = A.mean(-1), B.mean(-1)
df = lb - la
print("mean diff %.2f  frac |d|>6: %.3f  darker>6: %.3f brighter>6: %.3f" % (df.mean(), (abs(df) > 6).mean(), (df < -6).mean(), (df > 6).mean()))
vis = np.zeros_like(A)
vis[..., 0] = np.clip(-df * 8, 0, 255)      # red = darker in b
vis[..., 1] = np.clip(df * 8, 0, 255)       # green = brighter in b
vis[..., 2] = la * 0.4
top = np.concatenate([A, B], 1)
bot = np.concatenate([vis, np.zeros_like(vis)], 1)
Image.fromarray(np.concatenate([top, bot], 0).astype(np.uint8)).resize((1600, 900)).save(out)
