import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
d = os.path.join(ROOT, "assets/audio/cc/new2_shots")
print("## 芯の層だけの版どうしの相関")
for s in D["sounds"]:
    if int(s.get("variants", 1)) < 3:
        continue
    L = s["cands"][s["pick"]]["layers"][0]
    ys = [R2.make_layer(L, v, np.random.default_rng(1000 * v + 17))[0] for v in range(3)]
    out = []
    for i in range(3):
        for j in range(i + 1, 3):
            out.append("%d↔%d スペクトル %.2f 波形 %.2f" % (i, j, J2.spec_corr(ys[i], ys[j], FS), J2.wave_corr(ys[i], ys[j])))
    print("  %-14s %s" % (s["name"], " / ".join(out)))
print("## 連射の 3 秒の真の最大（C6）")
for s in D["sounds"]:
    if not s.get("rate_hz"):
        continue
    j = s["jitter"]
    for sfx in ([""] + (["_b", "_c"] if int(s.get("variants", 1)) >= 3 else [])):
        y = J2.rd(os.path.join(d, s["name"] + sfx + ".wav"))[0]
        tr, T = W.train(y, FS, float(s["rate_hz"]), float(j["pitch_pct"]), float(j["vol_db"]))
        print("  %-18s %.4g 発/秒: 真の最大 %.2f dBTP（1 発 %.2f）" % (s["name"] + sfx, s["rate_hz"], R1.true_peak_db(tr), R1.true_peak_db(y)))
