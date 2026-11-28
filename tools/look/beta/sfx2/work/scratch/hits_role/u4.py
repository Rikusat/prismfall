import sys, io, copy, itertools, time
_o = sys.stdout; sys.stdout = io.StringIO()
import hq, k1
sys.stdout = _o
from u2 import tP
J = hq.J
S = copy.deepcopy(k1.S); S["target_lufs"] = -16.5
def ev3(c):
    s2 = copy.deepcopy(S); s2["cands"] = {"A": c}
    R = []; ys = []
    for v in range(3):
        y, m, b = hq.ev(s2, "A", v, show=False); ys.append(y)
        R.append((m, b))
    wc = max(J.wave_corr(ys[i], ys[j]) for i in range(3) for j in range(i + 1, 3))
    return R, wc
def line(tag, R, wc):
    nf = sum(len(b) + len(m["cfail"]) for m, b in R) + (1 if wc > 0.80 else 0)
    print("%-44s F%d wc %.2f | low %s | pun %s | FILE low %s pun %s | rise %s t20 %s sub %s sd %s | %s" % (tag, nf, wc,
          "/".join("%.2f" % m["low_db"] for m, b in R), "/".join("%.2f" % m["punch_db"] for m, b in R),
          "/".join("%.2f" % m["file_low_db"] for m, b in R), "/".join("%.2f" % m["file_punch_db"] for m, b in R),
          "/".join("%.1f" % m["rise_ms"] for m, b in R), "/".join("%.0f" % m["t20_ms"] for m, b in R), "/".join("%.1f" % m["sub_db"] for m, b in R), "/".join("%.1f" % m["small_drop"] for m, b in R),
          ";".join(x[0] for m, b in R for x in b)))
    sys.stdout.flush()
if __name__ == "__main__":
    t0 = time.time()
    for mlen, mfade in ((84, 34), (90, 38)):
        for hf, ho, hg in (((190, 270), (2.0, 2.0), -3), ((190, 232, 274), (2.0, 2.0, 2.0), -4.5)):
            for kg, tg, rg in ((-10, -5, -9), (-5, -4, -7)):
                c = tP(md=200, mlen=mlen, mfade=mfade, hf=hf, ho=ho, hg=hg, kg=kg, tg=tg, rg=rg, xg=-3)
                R, wc = ev3(c)
                line("mlen%d f%d hf%s kg%d tg%d rg%d" % (mlen, mfade, len(hf), kg, tg, rg), R, wc)
    print("sec", time.time() - t0)
