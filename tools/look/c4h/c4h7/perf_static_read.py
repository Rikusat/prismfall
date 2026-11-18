# -*- coding: utf-8 -*-
"""C-4H 段 7: 据え置きの框の費用（run_perf_static.sh のログ）= [PERFW2]（30 秒の窓・終わりの時刻 = ログの時刻）を、
   [CC-FRAME] A/B の状態の切り替えの時刻で区切った区間へ割り当てる（窓の全体が区間の内 + 切り替えの後 3 秒より後に始まる物だけ）。
   py -3 -X utf8 perf_static_read.py <dir>
   出す物 = 状態（xgear.CCSubTree の値）ごとの GPU / frame の平均・窓の数・樹なしとの差。樹なしの区間どうしの差 = 繰り返しの幅（陰性対照）。"""
import datetime
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
D = sys.argv[1]
TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")
ST = re.compile(r"\[CC-FRAME\] A/B → (A2?|B\d+): .*?xgear\.CCSubTree (-?\d+)")
PW = re.compile(r"\[PERFW2\] t=(\d+) frames=(\d+) sec=([\d.]+) fps=([\d.]+) frame_ms=([\d.]+) game_ms=([\d.]+) render_ms=([\d.]+) gpu_ms=([\d.]+) h33=(\d+) h100=(\d+)")
END = re.compile(r"\[CC-FRAME\] 終了")


def ts(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


states, wins, t_end = [], [], None
for line in io.open(os.path.join(D, "XGear5.log"), encoding="utf-8", errors="replace"):
    t = ts(line)
    if t is None:
        continue
    m = ST.search(line)
    if m:
        states.append((t, m.group(1), int(m.group(2))))
        continue
    m = PW.search(line)
    if m:
        g = m.groups()
        wins.append((t, float(g[2]), float(g[4]), float(g[7]), float(g[3])))
        continue
    if END.search(line) and t_end is None:
        t_end = t
if not states:
    sys.exit("状態の切り替えの行が無い")
bounds = [(states[i][0], states[i + 1][0] if i + 1 < len(states) else (t_end or states[i][0] + 70.0), states[i][1], states[i][2]) for i in range(len(states))]
by = {}
rows = []
for (t0, t1, lab, sub) in bounds:
    got = [w for w in wins if (w[0] - w[1]) >= t0 + 3.0 and w[0] <= t1]
    rows.append((lab, sub, len(got), sum(w[3] for w in got) / len(got) if got else None, sum(w[2] for w in got) / len(got) if got else None,
                 min((w[4] for w in got), default=None)))
    if got:
        by.setdefault(sub, []).append((sum(w[3] for w in got) / len(got), sum(w[2] for w in got) / len(got)))
out = ["[PERF-STATIC] 区間（状態の切り替え → 次の切り替え）ごとの [PERFW2]（窓の全体が区間の内・切り替えの 3 秒後より後に始まる窓だけ）"]
for (lab, sub, n, gpu, fr, mn) in rows:
    out.append("  %-3s xgear.CCSubTree %2d: 窓 %d ｜ GPU %s ms・frame %s ms・最低 fps %s" % (
        lab, sub, n, "%.2f" % gpu if gpu is not None else "—", "%.2f" % fr if fr is not None else "—", "%.1f" % mn if mn is not None else "—"))
off = by.get(0, [])
if off:
    g0 = sum(x[0] for x in off) / len(off)
    f0 = sum(x[1] for x in off) / len(off)
    wid = (max(x[0] for x in off) - min(x[0] for x in off)) if len(off) > 1 else None
    out.append("[PERF-STATIC] 樹なし（%d 区間）: GPU %.2f ms・frame %.2f ms ｜ 繰り返しの幅（樹なしの区間どうしの GPU の最大 − 最小）= %s" % (
        len(off), g0, f0, "%.2f ms" % wid if wid is not None else "未測定（区間 1 つ）"))
    for sub in sorted(k for k in by if k != 0):
        xs = by[sub]
        g = sum(x[0] for x in xs) / len(xs)
        f = sum(x[1] for x in xs) / len(xs)
        out.append("[PERF-STATIC] 段 %d（%d 区間）: GPU %.2f ms（樹なしとの差 %+.2f）・frame %.2f ms（%+.2f）｜ 区間ごとの GPU %s" % (
            sub, len(xs), g, g - g0, f, f - f0, " / ".join("%.2f" % x[0] for x in xs)))
io.open(os.path.join(D, "perf_static.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
