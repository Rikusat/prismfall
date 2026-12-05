import re, io, sys
d, log = sys.argv[1], sys.argv[2]
st = open(d + "/states.txt", encoding="utf-8").read().split(",")
cur = None; ev = {}
for ln in io.open(log, encoding="utf-8", errors="replace"):
    m = re.search(r"\[CC-FRAME\] A/B → B(\d+):", ln)
    if m: cur = st[int(m.group(1))]; continue
    m = re.search(r"\[CC-AIM\] 手元の弾の向き yaw ([-\d.]+) pitch ([-\d.]+) ｜ 画面の揺れ（見えに足した分）yaw ([-\d.]+) pitch ([-\d.]+) roll ([-\d.]+) ｜ 揺れの口 ([\d.]+) × 設定 ([\d.]+)", ln)
    if m and cur: ev.setdefault(cur, []).append(tuple(float(x) for x in m.groups()))
allv = []
for k, v in ev.items():
    sh = [x for x in v if abs(x[2]) + abs(x[3]) + abs(x[4]) > 1e-4]
    ys = sorted(set((x[0], x[1]) for x in v))
    mx = max([max(abs(x[2]), abs(x[3]), abs(x[4])) for x in v] or [0])
    print("%-14s 撃った %2d 発・うち揺れている最中 %2d 発（揺れの最大 %.3f°）・向きの種類 %d %s・口 %.0f × 設定 %.0f" % (k, len(v), len(sh), mx, len(ys), ys[:2], v[0][5], v[0][6]))
    allv += [(x[0], x[1]) for x in v]
print("全部の弾の向きの種類:", sorted(set(allv)))
