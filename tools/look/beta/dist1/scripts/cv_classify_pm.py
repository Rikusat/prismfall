# -*- coding: utf-8 -*-
"""HUD4l 手順 2（見えの確かめ）: クライアントの OS の枚（net_hand.ps1 の shot 行 = 手元の時刻）を、ログの [CC-HUD-SEQ]（xgear.LAClient を替えた時刻・UTC）で
  「直す前（0）」「直した後（1）」に振り分ける（推測しない = 時刻で）。替えた直後 0.25 秒の内の枚は「境目」として使わない。
  使い方: py -3 -X utf8 cv_classify.py <net_hand の置き場>"""
import datetime
import os
import re
import sys

d = sys.argv[1]
nh = open(os.path.join(d, "net_hand.txt"), encoding="utf-8-sig", errors="replace").read().splitlines()
lg = open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().splitlines()
day = None
sw = []   # (UTC → 手元の時刻, 値)
for ln in lg:
    m = re.match(r"\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]", ln)
    if not m:
        continue
    t = datetime.datetime(*[int(x) for x in m.groups()[:6]], int(m.group(7)) * 1000) + datetime.timedelta(hours=9)
    day = t.date()
    m2 = re.search(r"\[CC-HUD-SEQ\] 実秒 ([0-9.]+) → xgear\.CCProxyMotion (\d)（段 (\d+)）", ln)
    if m2:
        sw.append((t, int(m2.group(2)), int(m2.group(3))))
    m3 = re.search(r"\[LA\] 世代 (\d+) ｜ モード (.+?) ｜", ln)   # 🔴 「CC 盤面 B」は字の間に空き 2 つ（前の型は CC の行を落とした）
    if m3:
        print("ログ %s [LA] 世代 %s モード %s ｜ %s" % (t.strftime("%H:%M:%S.%f")[:-3], m3.group(1), m3.group(2), ln.split("読み戻し）:")[-1][:150] if "読み戻し" in ln else ""))
print("切り替え %d 回: %s" % (len(sw), " ".join("%s→%d" % (t.strftime("%H:%M:%S.%f")[:-3], v) for t, v, _k in sw[:30])))
out = []
for ln in nh:
    m = re.match(r"shot t=([0-9.]+) (\S+) .* (\d{2}):(\d{2}):(\d{2})\.(\d{3})$", ln)
    if not m or day is None:
        continue
    t = datetime.datetime.combine(day, datetime.time(int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)) * 1000))
    prev = [x for x in sw if x[0] <= t]
    if not prev:
        st = "切り替えの前"
    else:
        last = prev[-1]
        dt = (t - last[0]).total_seconds()
        st = ("ProxyMotion %d（替えて %.2f 秒）" % (last[1], dt)) + ("・🔴 境目" if dt < 0.25 else "")
    out.append((m.group(2), st))
    print("%s ｜ %s ｜ %s" % (m.group(2), t.strftime("%H:%M:%S.%f")[:-3], st))
