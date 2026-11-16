# -*- coding: utf-8 -*-
import io, re, sys
from collections import defaultdict
ev = []
cur = None
for line in io.open(sys.argv[1], encoding="utf-8", errors="replace"):
    if "[CC-SHADE]" not in line:
        continue
    m = re.search(r"\[CC-SHADE\] 点 (\S+) \((-?\d+), (-?\d+)\) (.*)", line)
    if m:
        if cur is None:
            cur = {}
        cur[(m.group(1), int(m.group(2)), int(m.group(3)))] = m.group(4).strip()
        continue
    if "[CC-SHADE] xgear.CCShade" in line:
        if cur is not None:
            ev.append(cur)
        cur = None
        # points are logged BEFORE the summary line of the same evaluation
if cur is not None:
    ev.append(cur)
print("evaluations with points:", len(ev), [len(e) for e in ev])
def kind(v):
    if v.startswith("走れる面が見つからない"):
        return "X"
    return "S" if "｜ 影 ｜" in v else "L"
keys = set()
for e in ev:
    keys |= set(e)
for k in sorted(keys):
    ks = [kind(e[k]) if k in e else "-" for e in ev]
    if len(set(ks)) > 1:
        print(k, "".join(ks))
        for i, e in enumerate(ev):
            if k in e:
                print("    ev%d: %s" % (i + 1, e[k][:400]))
# mirror mismatches in ev1
for i, e in enumerate(ev):
    mm = []
    for (side, x, y), v in e.items():
        if side != "青":
            continue
        o = e.get(("赤", x, -y))
        a, b = kind(v), (kind(o) if o else "-")
        if a != b:
            mm.append(((x, y), a, b))
    print("ev%d mirror mismatches:" % (i + 1), mm)
