# -*- coding: utf-8 -*-
"""壁の面をまたいだ数（割れた所 / 端の外 / 生きている節）・割れた所の道・bot の止まっていた秒を、試合の記録から数える。"""
import io, re, sys, glob, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in sys.argv[1:]:
    t = io.open(p, encoding="utf-8", errors="replace").read()
    L = t.splitlines()
    thru = [l for l in L if "壁の面をまたいだ" in l]
    k = collections.Counter()
    for l in thru:
        who = "人" if "（人・" in l else "bot"
        kind = "割れた所" if "= 割れた節の所" in l else ("🔴生きている節" if "生きている節・横" in l else "端の外")
        k[(who, kind)] += 1
    gaps = [l for l in L if "壁の割れた所: 節" in l]
    nouse = sum(1 for l in gaps if "使わない" in l)
    drop = [l for l in L if "固まる前に、機体と重なる節が落ちた" in l]
    stops = [l for l in L if "進む壁が止まった" in l]
    pinned = sum(1 for l in stops if "押せない" in l)
    nodes = collections.Counter(re.findall(r"残りの節 (\d)・固まる", "\n".join(stops)))
    brk = sum(1 for l in L if "節が割れた" in l or "節を割った" in l)
    print(p.split("/")[-3] if "batch" in p else p, "| 壁", len(stops), "（押せないで止まった", pinned, "）| 止まった時の節", dict(sorted(nodes.items())), "| 固まる前に落ちた", len(drop), "| 割れた所", len(gaps), "（使わない", nouse, "）| またいだ", dict(k))
