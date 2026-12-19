# -*- coding: utf-8 -*-
"""DIST1 手順 4: OS の枚（net_hand の shot 行 = 手元の時刻）ごとに、その瞬間のクライアントの他機の傾き（[LA-MOTION]・ログの UTC 時刻 + 9 時間）を並べる。
  使い方: py -3 -X utf8 shot_roll.py <net_hand の置き場> [傾きの線 12]"""
import re, sys, os, datetime

d = sys.argv[1]
th = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0
R = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\].*\[LA-MOTION\] gt=\S+ wall=\S+ (\S+) team=(\d) net=(\d) px=(\d) roll=([-0-9.]+)")
rows = []
for ln in open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
    m = R.search(ln)
    if not m or m.group(10) != "3":
        continue
    g = [int(x) for x in m.groups()[:7]]
    t = datetime.datetime(g[0], g[1], g[2], g[3], g[4], g[5], g[6] * 1000) + datetime.timedelta(hours=9)
    rows.append((t, m.group(8), int(m.group(9)), int(m.group(11)), float(m.group(12))))
SH = re.compile(r"shot t=(\S+) (\S+) .* (\d\d):(\d\d):(\d\d)\.(\d{3})")
day = rows[0][0].date() if rows else datetime.date.today()
for ln in open(os.path.join(d, "net_hand.txt"), encoding="utf-8-sig", errors="replace"):
    m = SH.search(ln)
    if not m:
        continue
    ts = datetime.datetime.combine(day, datetime.time(int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)) * 1000))
    near = {}
    for t, tag, team, px, roll in rows:
        dt = abs((t - ts).total_seconds())
        if dt <= 0.06 and (tag not in near or dt < near[tag][0]):
            near[tag] = (dt, team, px, roll)
    if not near:
        continue
    pxs = {v[2] for v in near.values()}
    big = ["%s(%s)%+.0f°" % (k, "敵" if v[1] == 1 else "味", v[3]) for k, v in sorted(near.items(), key=lambda kv: -abs(kv[1][3])) if abs(v[3]) >= th]
    print("%s ｜ 口 %s ｜ 傾き ≥ %.0f°: %s" % (m.group(2), "/".join(str(p) for p in sorted(pxs)), th, " ・ ".join(big) if big else "—"))
