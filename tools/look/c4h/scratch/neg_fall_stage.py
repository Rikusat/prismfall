# -*- coding: utf-8 -*-
"""C-4H 段 4: 降下の行の「段の境で切れた」の陰性対照（書き換えたログ）。
  py -3 -X utf8 neg_fall_stage.py <段の境で切れた 2 件を含むログ（cck run1 build 38）> <出力 dir>
  ① そのまま = ✅（段の境で切れた 2）
  ② 切れた 2 件の落ち始めの時刻を 6 秒早める = 段の境の 6 秒より前 = 着地しない = ❌
  ③ 段の始まりの行（[CC-SLOPE|CORE|RIG] 開始）を全部消す = 境が無い = 前と同じく着地しない = ❌
  ④ 切れた 2 件の後ろ（同じ機体）に着地の行を足す = 普通の対 = ✅（切れた 0）"""
import datetime as dt
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
L = io.open(src, encoding="utf-8", errors="replace").read().split("\n")
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
STAGE = re.compile(r"\[CC-(SLOPE|CORE|RIG)\] 開始")


def ts(l):
    m = TS.match(l)
    return dt.datetime(*[int(x) for x in m.groups()[:6]], int(m.group(7)) * 1000) if m else None


def fmt(t):
    return "[%04d.%02d.%02d-%02d.%02d.%02d:%03d]" % (t.year, t.month, t.day, t.hour, t.minute, t.second, t.microsecond // 1000)


# 切れた 2 件 = 段の始まりの 4 秒以内の落ち始めで、その後に同じ機体の着地が無いもの（読み手と同じ規則で探す）
cut_idx = []
open_ = {}
for i, l in enumerate(L):
    if STAGE.search(l):
        for who, (j, t0) in open_.items():
            if (ts(l) - t0).total_seconds() <= 4.0:
                cut_idx.append(j)
        open_.clear()
        continue
    m = re.search(r"\[CC-FALL\] (落ち始め|着地(?= )|縁へ戻った) (\S+)", l)
    if m:
        if m.group(1) == "落ち始め":
            open_[m.group(2)] = (i, ts(l))
        else:
            open_.pop(m.group(2), None)
print("切れた落ち始め = %d 行（%s）" % (len(cut_idx), ", ".join(re.search(r"落ち始め (\S+)", L[j]).group(1) for j in cut_idx)))
assert len(cut_idx) == 2, "🔴 標本のログに切れた 2 件が無い"

cases = {}
cases["1_as_is"] = L
c2 = list(L)
for j in cut_idx:
    t = ts(c2[j]) - dt.timedelta(seconds=6)
    c2[j] = fmt(t) + c2[j][TS.match(c2[j]).end():]
cases["2_start_6s_earlier"] = c2
cases["3_no_stage_lines"] = [l for l in L if not STAGE.search(l)]
c4 = list(L)
for j in sorted(cut_idx, reverse=True):
    who = re.search(r"落ち始め (\S+)", c4[j]).group(1)
    t = ts(c4[j]) + dt.timedelta(milliseconds=50)
    c4.insert(j + 1, fmt(t) + "[  0]LogTemp: Warning: [CC-FALL] 着地 %s ｜ 足した行（陰性対照 ④）" % who)
cases["4_landing_added"] = c4
want = {"1_as_is": "✅", "2_start_6s_earlier": "❌", "3_no_stage_lines": "❌", "4_landing_added": "✅"}
ok_all = True
for nm, lines in cases.items():
    p = os.path.join(out, "neg_stage_%s.log" % nm)
    io.open(p, "w", encoding="utf-8").write("\n".join(lines))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", "cck", "--log", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    row = [x for x in (r.stdout or "").splitlines() if "降下は落とし口" in x]
    got = "✅" if row and "✅" in row[0] else ("❌" if row and "❌" in row[0] else "?")
    good = got == want[nm]
    ok_all &= good
    msg = row[0].split("｜", 1)[1][:150] if row and "｜" in row[0] else (row[0][-150:] if row else "行が無い")
    print("%s %s: 期待 %s / 出た %s ｜ %s" % ("✅" if good else "🔴", nm, want[nm], got, msg.strip()))
print("陰性対照: %s" % ("✅ 4 / 4" if ok_all else "🔴 期待と違う"))
