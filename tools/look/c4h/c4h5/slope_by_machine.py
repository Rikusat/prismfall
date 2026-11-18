# -*- coding: utf-8 -*-
"""C-4H 段 5: 盤面 B の全段のログから、坂の周回・コアの内部の機体ごとの行（役割・周回の道・周回・stall・落下・壁の回数）を並べる。
  py -3 -X utf8 tools/look/c4h/c4h5/slope_by_machine.py <UE のログ> [--loops ring_in,ring_out,isle_SW,isle_NW]
台帳 C-323 の確かめ = OPERATOR が外環の縁の周回で柵に当たった回数（build 38 = ring_in 14,801・ring_out 772）。"""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
log = sys.argv[1]
want = sys.argv[sys.argv.index("--loops") + 1].split(",") if "--loops" in sys.argv else None
pat = re.compile(r"\[CC-(SLOPE|CORE)\] 機体 (XGearCCPawn_\d+) 役割 ([A-Z]+) 周回 (\S+) ｜ 周回 ([\d.]+) 回.*?stall (\d+)・落下 (\d+).*?壁 (\d+) 回")
rows = []
for l in io.open(log, encoding="utf-8", errors="replace"):
    m = pat.search(l)
    if m:
        rows.append(m.groups())
print("機体の行 %d" % len(rows))
for kind, who, role, loop, laps, st, fall, wall in rows:
    if want and loop not in want:
        continue
    print("  %-5s %-16s %-8s %-15s 周回 %6s ｜ stall %s・落下 %s ｜ 壁 %s 回" % (kind, who, role, loop, laps, st, fall, wall))
by = {}
for kind, who, role, loop, laps, st, fall, wall in rows:
    b = by.setdefault(role, [0, 0, 0, 0])
    b[0] += 1; b[1] += int(st); b[2] += int(fall); b[3] += int(wall)
print("役割ごと（行・stall・落下・壁）: " + " / ".join("%s %d・%d・%d・%d" % (r, *v) for r, v in sorted(by.items())))
