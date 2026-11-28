# -*- coding: utf-8 -*-
import sys, os, json
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import numpy as np
import xgear_sfx_judge2 as J, xgear_sfx_weight as W, xgear_sfx_analyze as AN, xgear_sfx_render2 as R2, xgear_sfx_render as R1
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/hits.json"), encoding="utf-8"))
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets/audio/cc/new2_hits")
Y = {}
for s in D["sounds"]:
    n = s["name"]
    for vi in range(int(s.get("variants", 1))):
        p = os.path.join(d, n + R2.VAR_SUFFIX[vi] + ".wav")
        y, fs = J.rd(p); Y[(n, vi)] = y
        roles, rec = R2.n_layers(s["cands"][s["pick"]])
        m, res = J.judge_one(n, y, fs, roles, len(rec), s.get("jitter"))
        am = AN.metrics(y, fs)
        fl = 20 * np.log10(np.maximum(W.rms_flow(y, fs, 0.010), 1e-6))
        ex = ""
        if "train_depth_db" in m:
            out, T = W.train(y, fs, J.LINES[n]["rate"], 4.0, 1.0)
            ex = " | 谷 %.1f 底 %.0f −1発 %+.2f 連打TP %.1f" % (m["train_depth_db"], m["train_trough_db"], m["train_gain_lu"], R1.true_peak_db(out))
        print("%s %s F%d | low %.2f sub %.2f pun %.2f rise %.1f t20 %.0f lt20 %.0f | FILE lufs %.2f low %.2f pun %.2f tp %.1f | b20 %d o63 %.1f o125 %.1f pure %.2f sw %.2f harm %.1f sd %.1f sub%% %.0f | >2k %.1f 2-5k %.1f >5k %.1f lo<250 %.0f cen %.0f flat %.2f | aud %.0f pk10 %.0f%s" % (
            n, "abc"[vi], sum(1 for x in res if not x[1]), m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"], m["file_lufs"], m["file_low_db"], m["file_punch_db"], am["tpeak"],
            m["bands20"], m["oct63_db"], m["oct125_db"], m["pure"], m["sweep_oct"], m["harm_db"], m["small_drop"], m["sub_pct"], m["bright_pct"], m["harsh_pct"], m["high_pct"], 100 * am["lo"], am["centroid"], am["flat"], am["audible_ms"], am["peak_ms"], ex))
        if n == "killed":
            print("   killed flow:", " ".join("%.0f" % v for v in fl[:44]), "| head %.1f hill %.1f (%.0f ms) 1ms の最大 %.0f ms" % (fl[:2].max(), fl[6:].max(), 10 * (6 + int(np.argmax(fl[6:]))), m["peak_at_ms"]))
    nv = int(s.get("variants", 1))
    if nv > 1:
        print("   版どうし:", " ".join("%.2f/%.2f" % (J.spec_corr(Y[(n, i)], Y[(n, j)], 44100), J.wave_corr(Y[(n, i)], Y[(n, j)])) for i in range(nv) for j in range(i + 1, nv)))
fl = {n: W.measure(Y[(n, 0)], 44100, n) for n in ("hit_dealt", "hit_surface", "hit_taken", "kill", "killed")}
print("FILE low (a):", {k: round(v["low_db"], 2) for k, v in fl.items()}, "punch:", {k: round(v["punch_db"], 2) for k, v in fl.items()})
for x, z in (("hit_dealt", "hit_surface"), ("hit_dealt", "hit_taken"), ("hit_surface", "hit_taken"), ("kill", "killed")):
    a, b = Y[(x, 0)], Y[(z, 0)]
    ma, mb = AN.mel_profile(a, 44100), AN.mel_profile(b, 44100); ea, eb = AN.env600(a, 44100), AN.env600(b, 44100); k = min(len(ea), len(eb))
    print("%s ↔ %s: r_spec %.3f r_env %.3f" % (x, z, float(np.corrcoef(ma, mb)[0, 1]), float(np.corrcoef(ea[:k], eb[:k])[0, 1])))
