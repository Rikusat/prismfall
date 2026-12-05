import re, io, sys
d, log = sys.argv[1], sys.argv[2]
st = open(d + "/states.txt", encoding="utf-8").read().split(",")
cur = None; ev = {}
for ln in io.open(log, encoding="utf-8", errors="replace"):
    m = re.search(r"\[CC-FRAME\] A/B → B(\d+):", ln)
    if m: cur = st[int(m.group(1))]; continue
    m = re.search(r"\[CC-MARK\] (\w+) (\w+) フレーム (\d+)", ln)
    if m and cur: ev.setdefault(cur, []).append((m.group(1), m.group(2), int(m.group(3))))
for k, v in ev.items():
    f0 = v[0][2]; print(k, " ".join("%s.%s+%d" % (a, b, f - f0) for a, b, f in v))
