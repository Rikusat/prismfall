import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
out = {}
for s in D["sounds"]:
    if int(s.get("variants", 1)) < 3:
        continue
    for k in sorted(s["cands"]):
        c = s["cands"][k]
        ys, fails, names = [], [], []
        for v in range(3):
            y, m, res = run(s, c, v, verbose=False)
            ys.append(y)
            bad = [r[0] for r in res if not r[1]]
            fails.append(len(bad)); names += ["版%d %s" % (v, b) for b in bad]
        cw = max(J2.wave_corr(ys[i], ys[j]) for i in range(3) for j in range(i + 1, 3))
        cs = min(J2.spec_corr(ys[i], ys[j], FS) for i in range(3) for j in range(i + 1, 3))
        nc = sum(1 for i in range(3) for j in range(i + 1, 3) if not (J2.spec_corr(ys[i], ys[j], FS) >= 0.90 and J2.wave_corr(ys[i], ys[j]) <= 0.80))
        out["%s__%s" % (s["name"], k)] = {"fails": fails, "corr_fail": nc, "wave_max": cw, "spec_min": cs, "names": names}
        print("%-18s %s%s 版ごとの不合格 %s + 相関の不合格 %d（スペクトル最小 %.2f・波形最大 %.2f）%s" % (s["name"], k, "*" if k == s["pick"] else " ", fails, nc, cs, cw, " ／ ".join(names)))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vfail.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
