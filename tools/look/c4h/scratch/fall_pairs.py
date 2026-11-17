# -*- coding: utf-8 -*-
"""[CC-FALL] の落ち始め・着地を機体ごとに時刻順に並べ、対にならない物を名指す（読むだけ）。
args: UE ログ"""
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P = sys.argv[1]
rx = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]\[\s*(\d+)\].*?\[CC-FALL\] (落ち始め|着地の 1 秒後|着地|縁へ戻った|挟まりを解いた|落ちる途中で支えられている) (\S+)(.*)$")
rig = re.compile(r"\[(CC-HATCH-RIG|CC-RIG)\] (.{0,90})")
ev = []
for raw in open(P, encoding="utf-8", errors="replace"):
    m = rx.match(raw)
    if m:
        ev.append((m.group(1), int(m.group(2)), m.group(3), m.group(4), m.group(5).strip()))
        continue
    r = rig.search(raw)
    if r and ("試し" in r.group(2) or "段" in r.group(2) or "開始" in r.group(2)):
        ts = raw[1:24]
        ev.append((ts, -1, "RIG", r.group(1), r.group(2)))
n_start = sum(1 for e in ev if e[2] == "落ち始め")
n_land = sum(1 for e in ev if e[2] == "着地")
print(f"落ち始め {n_start} / 着地 {n_land}")
state = {}
anom = []
for i, (ts, fr, kind, who, rest) in enumerate(ev):
    if kind == "落ち始め":
        if state.get(who) == "falling":
            anom.append((i, "落ち始めが 2 回続いた", ts, fr, who, rest))
        state[who] = "falling"
    elif kind == "着地":
        if state.get(who) != "falling":
            anom.append((i, "落ち始めの無い着地", ts, fr, who, rest))
        state[who] = "landed"
for i, why, ts, fr, who, rest in anom:
    print(f"🔴 {why}: {ts} frame {fr} {who} {rest[:200]}")
    lo, hi = max(0, i - 6), min(len(ev), i + 3)
    for j in range(lo, hi):
        e = ev[j]
        mark = ">>" if j == i else "  "
        print(f"   {mark} {e[0]} [{e[1]}] {e[2]} {e[3]} {e[4][:150]}")
print("END")
