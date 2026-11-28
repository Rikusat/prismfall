import sys, io, copy
_o = sys.stdout; sys.stdout = io.StringIO()
import hq, k1, k11
sys.stdout = _o
J = hq.J
S = copy.deepcopy(k1.S); S["target_lufs"] = -16.5
def show(tag, c, tgt=-16.5):
    s2 = copy.deepcopy(S); s2["target_lufs"] = tgt; s2["cands"] = {"A": c}
    ys = []
    print("##", tag)
    for v in range(3):
        y, m, b = hq.ev(s2, "A", v, show=False); ys.append(y)
        print("  v%d lufs %.2f | form low %.2f sub %.1f pun %.2f rise %.1f t20 %.0f | FILE low %.2f pun %.2f gap %.2f | b20 %d o63 %.0f o125 %.0f sd %.1f harm %.1f sub%% %.0f pure %.2f tr %.1f %+.1f | tp %.1f | W %s | C %s" % (
            v, m["file_lufs"], m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["file_low_db"], m["file_punch_db"], m["punch_db"] - m["low_db"], m["bands20"], m["oct63_db"], m["oct125_db"],
            m["small_drop"], m["harm_db"], m["sub_pct"], m["pure"], m["train_depth_db"], m["train_gain_lu"], m["am"]["tpeak"], [x[2] for x in b], m["cfail"]))
    print("  corr", " ".join("%.2f/%.2f" % (J.spec_corr(ys[i], ys[j], 44100), J.wave_corr(ys[i], ys[j])) for i in range(3) for j in range(i + 1, 3)))
    return ys
if __name__ == "__main__":
    show("base @-16.5", k11.tAf())
    for sh in ([[0, 0], [3, 0], [7, -4], [14, -4], [30, 0]], [[0, -3], [14, -3], [30, 0]], [[0, 0], [2, 0], [6, -5], [16, -5], [34, 0]]):
        c = k11.tAf(); c["post"] = {"shape_db": sh}
        show("shape %s" % sh, c)
