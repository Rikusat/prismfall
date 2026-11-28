from u4 import *
from u7 import mk7
import numpy as np
W = hq.W
def anat(c, v=0):
    s2 = copy.deepcopy(S); s2["cands"] = {"A": c}
    y, m, b = hq.ev(s2, "A", v, show=False)
    fs = 44100; pad = int(0.25 * fs)
    lo = W.band(y, fs, None, 300)[pad:pad + len(y)]; hi = y - lo
    n = 441
    def flow(z, step=110):
        cc = np.concatenate([[0], np.cumsum(z * z)]); idx = np.arange(0, len(z) - n, step); return 10 * np.log10((cc[idx + n] - cc[idx]) / n + 1e-12)
    f, fl, fh = flow(y), flow(lo), flow(hi)
    print("v%d low %.2f pun %.2f FILE low %.2f pun %.2f | punch at %.1f ms" % (v, m["low_db"], m["punch_db"], m["file_low_db"], m["file_punch_db"], np.argmax(f) * 2.5))
    print("  full:", " ".join("%.1f" % x for x in f[::2][:22]))
    print("  low :", " ".join("%.1f" % x for x in fl[::2][:22]))
    print("  high:", " ".join("%.1f" % x for x in fh[::2][:22]))
if __name__ == "__main__":
    c = mk7(ho=(3.0, 3.4), rg=-5, wet=-13, xg=-7, xd=150, tg=-8, drive=1.6, hg=-3, sg=-2, md=1000, mlen=84, mfade=34)
    anat(c, 0); anat(c, 1)
