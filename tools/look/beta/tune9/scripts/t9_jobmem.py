# -*- coding: utf-8 -*-
"""tune9 段 1: UE のジョブごとの最小の空き（Ric の決まり = 毎回 REPORT に書く）= 見張りの記録（mon.csv）を、ジョブの始めと終わりの時刻で切って数える。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_jobmem.py <見張りの dir> <ジョブの一覧.txt> [--md 表.md]

  ジョブの一覧 = 行「<札> HH:MM:SS」（始め）と「<札> end HH:MM:SS」（終わり）。空き = free_phys_mb の最小・コミット = commit_mb の最大（上限 commit_limit_mb）。
"""
import argparse
import csv
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def sec(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mon")
    ap.add_argument("jobs")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    rows = []
    with io.open(os.path.join(a.mon, "mon.csv"), encoding="utf-8", errors="replace") as f:
        rd = csv.reader(f)
        hd = next(rd)
        i_t, i_f, i_c, i_l, i_ue = hd.index("time"), hd.index("free_phys_mb"), hd.index("commit_mb"), hd.index("commit_limit_mb"), hd.index("ue_n")
        day, prev = 0.0, -1.0   # 🔴 tune9 段 2: 時刻だけの列 = 日付をまたいだら 1 日足す（23:58 → 00:06 のジョブが組めなかった）
        for r in rd:
            try:
                t = sec(r[i_t])
                if prev >= 0.0 and t + day < prev - 43200.0:
                    day += 86400.0
                prev = t + day
                rows.append((t + day, float(r[i_f]), float(r[i_c]), float(r[i_l]), int(float(r[i_ue] or 0))))
            except (ValueError, IndexError):
                continue
    jobs, st = [], {}
    jday, jprev = 0.0, -1.0   # ジョブの表も同じ（ファイルの順 = 時刻の順）
    for ln in io.open(a.jobs, encoding="utf-8"):
        p = ln.split()
        if len(p) not in (2, 3):
            continue
        try:
            t = sec(p[-1])
        except ValueError:
            continue
        if jprev >= 0.0 and t + jday < jprev - 43200.0:
            jday += 86400.0
        jprev = t + jday
        if len(p) == 2:
            st[p[0]] = t + jday
        elif p[1] == "end" and p[0] in st:
            jobs.append((p[0], st.pop(p[0]), t + jday))
    out = ["| ジョブ | 時間 | UE の数（最大）| 空きの最小 MB | コミットの最大 / 上限 MB |", "|---|---|---|---|---|"]
    for tag, t0, t1 in jobs:
        w = [r for r in rows if t0 <= r[0] <= t1]
        if not w:
            out.append("| %s | %.0f 秒 | — | 未測定（見張りの行なし）| — |" % (tag, t1 - t0))
            continue
        out.append("| %s | %.0f 秒 | %d | %.0f | %.0f / %.0f |" % (tag, t1 - t0, max(r[4] for r in w), min(r[1] for r in w), max(r[2] for r in w), w[0][3]))
    txt = "\n".join(out)
    print(txt)
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write(txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
