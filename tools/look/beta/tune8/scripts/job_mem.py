# -*- coding: utf-8 -*-
"""tune8 3 回目（Ric 2026-12-12「UE のジョブ中の最小の空きを毎回 REPORT に書く」）: メモリの門の記録と見張りの記録から、ジョブごとの最小の空きを出す（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/job_mem.py <見張りのフォルダ> [<始めの時刻 HH:MM:SS>]

  ジョブ = メモリの門の 1 行（C:/xgear_tools/tune8/mem_gate.log）から次の行まで。その間で UnrealEditor が 1 個以上 動いていた秒の、空きの物理メモリの最小・中央・コミットの最大。
  同じ日の時刻だけで突き合わせる（見張りの記録の行は時刻だけ = 日をまたぐ時は始めの時刻を渡す）。
"""
import csv
import io
import re
import sys


def sec(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def main():
    mon = sys.argv[1].rstrip("/\\") + "/mon.csv"
    t_from = sec(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    rows = []
    with io.open(mon, encoding="utf-8", errors="replace") as f:
        r = csv.reader(f)
        h = next(r)
        ix = {k: i for i, k in enumerate(h)}
        for row in r:
            if len(row) <= ix["ue_n"]:
                continue
            try:
                rows.append((sec(row[0]), float(row[ix["free_phys_mb"]]), float(row[ix["commit_mb"]]), int(row[ix["ue_n"]] or 0)))
            except ValueError:
                pass
    gates = []
    for l in io.open("C:/xgear_tools/tune8/mem_gate.log", encoding="utf-8"):
        m = re.match(r"(\d\d)-(\d\d) (\d\d:\d\d:\d\d) (.*?) (✅|🔴)", l)
        if m and m.group(1) == "12" and m.group(2) == "12" and sec(m.group(3)) >= t_from:
            gates.append((sec(m.group(3)), m.group(3), m.group(4).strip()))
    if not rows or not gates:
        print("記録が無い")
        return 1
    t_end = rows[-1][0]
    print("| 始め | ジョブ（門の札）| UE が動いていた秒 | 空きの最小 MB | 空きの中央 MB | コミットの最大 MB |")
    worst = (99999.0, "")
    for i, (t0, ts, tag) in enumerate(gates):
        t1 = gates[i + 1][0] if i + 1 < len(gates) else t_end + 1
        seg = [x for x in rows if t0 <= x[0] < t1 and x[3] >= 1]
        if not seg:
            continue
        fr = sorted(x[1] for x in seg)
        print("| %s | %s | %d | %.0f | %.0f | %.0f |" % (ts, tag, len(seg), fr[0], fr[len(fr) // 2], max(x[2] for x in seg)))
        if fr[0] < worst[0]:
            worst = (fr[0], "%s %s" % (ts, tag))
    print("いちばん低かった = %.0f MB（%s）" % worst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
