# -*- coding: utf-8 -*-
"""HUD4k: OS の側から撮った枚（net_hand.txt の時刻）を、ログの [CC-SKY] の行（壁の時計 ↔ 試合の経過）で試合の時刻へ写す。
  使い方: py -3 -X utf8 shot_time.py <置き場> [<狙う試合の秒 = 129>]
"""
import datetime as dt
import glob
import os
import re
import sys

d = sys.argv[1]
want = float(sys.argv[2]) if len(sys.argv) > 2 else 129.0
logp = [p for p in (os.path.join(d, "client.log"), os.path.join(d, "solo.log")) if os.path.exists(p)][0]
pts = []
for ln in open(logp, encoding="utf-8", errors="replace"):
    m = re.match(r"\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\].*\[CC-SKY\] 流れの時刻 ([0-9.]+) 秒.*試合の経過 ([0-9.]+) 秒", ln)
    if m:
        y, mo, da, h, mi, s, ms = [int(x) for x in m.groups()[:7]]
        t = dt.datetime(y, mo, da, h, mi, s, ms * 1000) + dt.timedelta(hours=9)   # ログは UTC
        pts.append((t, float(m.group(9))))
if not pts:
    print("🔴 [CC-SKY] の行が無い")
    sys.exit(1)
# 試合の時計は実時間と同じ速さ = 最後の点から外へ伸ばす
best = None
for ln in open(os.path.join(d, "net_hand.txt"), encoding="utf-8-sig"):
    m = re.match(r"shot t=([0-9.]+) (\S+) .* (\d\d):(\d\d):(\d\d)\.(\d{3})", ln)
    if not m:
        continue
    h, mi, s, ms = [int(x) for x in m.groups()[2:]]
    w = pts[0][0].replace(hour=h, minute=mi, second=s, microsecond=ms * 1000)
    ref = min(pts, key=lambda p: abs((p[0] - w).total_seconds()))
    mt = ref[1] + (w - ref[0]).total_seconds()
    print("%s 試合の経過 %.1f 秒（残り %d:%02d）" % (m.group(2), mt, int((480 - mt) // 60), int((480 - mt) % 60)))
    if best is None or abs(mt - want) < abs(best[1] - want):
        best = (m.group(2), mt)
print("狙い %.1f 秒にいちばん近い枚 = %s（%.1f 秒）" % (want, best[0], best[1]))
