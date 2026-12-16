# -*- coding: utf-8 -*-
"""HUD4e: xgear.CCHudSeq の段ごとに、段の真ん中の枚（m_NNN）を 1 枚選んで写す。
  枚の時刻 = ue.log の「[CC-FLOW-RIG] 枚 …m_NNN.png」の行の時刻 + 0.4 秒（撮影の遅れ）/ 段の始まり = 「[CC-HUD-SEQ] 実秒 … （段 i）」の行の時刻。
  段の始まりから 1.2 秒より後・次の段の始まりの 0.8 秒より前の枚のうち、真ん中の物。
  使い方: py -3 -X utf8 seq_pick.py <撮影の dir> <出力の dir> [名前,名前,…]（段の順の名前）"""
import os
import re
import shutil
import sys
from datetime import datetime

D, O = sys.argv[1], sys.argv[2]
NAMES = sys.argv[3].split(",") if len(sys.argv) > 3 else None
os.makedirs(O, exist_ok=True)


def logt(s):
    m = re.match(r"\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]", s)
    if not m:
        return None
    y, mo, d, h, mi, se, ms = (int(x) for x in m.groups())
    return datetime(y, mo, d, h, mi, se, ms * 1000).timestamp()


shots, steps = [], {}
for ln in open(os.path.join(D, "ue.log"), encoding="utf-8", errors="replace"):
    if "[CC-FLOW-RIG] 枚" in ln:
        m = re.search(r"(m_\d+)\.png", ln)
        t = logt(ln)
        if m and t:
            shots.append((t + 0.4, m.group(1)))
    elif "[CC-HUD-SEQ] 実秒" in ln:
        m = re.search(r"（段 (\d+)）", ln)
        t = logt(ln)
        if m and t:
            steps.setdefault(int(m.group(1)), t)
ks = sorted(steps)
for i, k in enumerate(ks):
    t0 = steps[k] + 1.2
    t1 = (steps[ks[i + 1]] - 0.8) if i + 1 < len(ks) else t0 + 2.5
    c = [n for (t, n) in shots if t0 <= t <= t1 and os.path.exists(os.path.join(D, n + ".png"))]
    nm = NAMES[k] if NAMES and k < len(NAMES) else "step%02d" % k
    if not c:
        print("段 %d（%s）: 枚 無し" % (k, nm))
        continue
    pick = c[len(c) // 2]
    shutil.copy(os.path.join(D, pick + ".png"), os.path.join(O, nm + ".png"))
    print("段 %d（%s）: %s（候補 %d）" % (k, nm, pick, len(c)))
