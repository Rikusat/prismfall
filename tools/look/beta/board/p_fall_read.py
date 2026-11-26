# -*- coding: utf-8 -*-
"""β 橋と撮影（Ric 2026-11-27）: 橋が倒れる 20 秒を通した fps を読む（p_fall.sh の出力 = UE のログ + csvprofile の表）。
   時刻合わせ = ログの時刻（ms）: 「Capture started」= 表の 1 行目 / 「相 = 終盤（橋が倒れ始める」= 倒れ始め。表の FrameTime を足して実時間に直す。
   窓 = 倒れる前の 20 秒・倒れる 20 秒（fall_sec）・倒れた後の 20 秒。窓ごとに: フレーム数・平均 fps・1 秒ごとの fps の最小・最悪の 1 フレーム ms・33 ms 超の数。
   陰性対照ではなく証人 = ログの「倒れ始め」の行と、表の時刻の合計がログの終わりの時刻と合うか（ずれ秒）を出す。
   py -3 -X utf8 tools/look/beta/board/p_fall_read.py C:/xgear_tools/ui/fall_<札> [fall_sec = 20]"""
import csv
import datetime
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = sys.argv[1]
FALL = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)


t_csv = t_fall = t_last = None
perfw = []
for ln in io.open(os.path.join(D, "ue.log"), encoding="utf-8", errors="replace"):
    t = ts(ln)
    if t is None:
        continue
    t_last = t
    if t_csv is None and "LogCsvProfiler" in ln and "Capture started" in ln:
        t_csv = t
    if t_fall is None and "[CC-RULE]" in ln and "相 = 終盤" in ln:
        t_fall = t
        print("[FALL] 証人（ログ）: %s" % ln.strip()[:150])
    if "[PERFW2]" in ln:
        m = re.search(r"t=(\d+) .*fps=([\d.]+)", ln)
        if m:
            perfw.append((t, int(m.group(1)), float(m.group(2))))
if t_csv is None or t_fall is None:
    print("🔴 [FALL] ログに csvprofile の始まり（%s）か 倒れ始め（%s）の行が無い = 未測定" % (t_csv, t_fall))
    sys.exit(2)
off = (t_fall - t_csv).total_seconds()
p = sorted(glob.glob(os.path.join(D, "*.csv")))[-1]
r = csv.reader(io.open(p, encoding="utf-8", errors="replace"))
hdr = next(r)
fi = hdr.index("FrameTime")
gi = hdr.index("GPUTime") if "GPUTime" in hdr else None
ti = hdr.index("GameThreadTime") if "GameThreadTime" in hdr else None
fr = []
t = 0.0
for row in r:
    if len(row) <= fi:
        continue
    try:
        ft = float(row[fi])
    except ValueError:
        continue
    g = float(row[gi]) if gi is not None and len(row) > gi and row[gi] else 0.0
    gt = float(row[ti]) if ti is not None and len(row) > ti and row[ti] else 0.0
    fr.append((t, ft, g, gt))
    t += ft / 1000.0
tot = t
print("[FALL] 表 = %s ｜ フレーム %d・合計 %.1f 秒 ｜ ログの csvprofile の始まり → 最後の行 = %.1f 秒（ずれ %+.1f 秒 = 表が切られた分も含む）｜ 倒れ始め = 表の %.2f 秒目"
      % (os.path.basename(p), len(fr), tot, (t_last - t_csv).total_seconds(), tot - (t_last - t_csv).total_seconds(), off))


def win(name, a, b):
    sel = [(x[0], x[1], x[2], x[3]) for x in fr if a <= x[0] < b]
    if not sel or tot < b - 0.5:
        print("[FALL] %s（表の %.1f〜%.1f 秒）= 未測定（表が %.1f 秒までしか無い）" % (name, a, b, tot))
        return None
    n = len(sel)
    sec = sum(x[1] for x in sel) / 1000.0
    bins = {}
    for x in sel:
        k = int(x[0] - a)
        bins.setdefault(k, [0, 0.0])
        bins[k][0] += 1
        bins[k][1] += x[1] / 1000.0
    per = [v[0] / v[1] for k, v in sorted(bins.items()) if v[1] > 0.5]
    worst = max(x[1] for x in sel)
    h33 = sum(1 for x in sel if x[1] > 33.3)
    print("[FALL] %s（表の %.1f〜%.1f 秒）: フレーム %d ｜ 平均 %.1f fps（%.2f ms・GPU %.2f・ゲーム %.2f）｜ 1 秒ごとの fps 最小 %.1f・中央 %.1f ｜ 最悪の 1 フレーム %.1f ms・33 ms 超 %d"
          % (name, a, b, n, n / sec, 1000.0 * sec / n, sum(x[2] for x in sel) / n, sum(x[3] for x in sel) / n, min(per), sorted(per)[len(per) // 2], worst, h33))
    return min(per)


win("倒れる前の %.0f 秒" % FALL, off - FALL, off)
m = win("倒れる %.0f 秒　　" % FALL, off, off + FALL)
win("倒れた後の %.0f 秒" % FALL, off + FALL, off + 2 * FALL)
for (tw, tt, fps) in perfw:
    a = (tw - t_csv).total_seconds()
    print("[FALL] 参考 [PERFW2] 30 秒の窓: 表の %.0f〜%.0f 秒 = %.2f fps%s" % (a - 30.0, a, fps, "（倒れる 20 秒に掛かる）" if a - 30.0 < off + FALL and a > off else ""))
if m is not None:
    print("[FALL] 結論: 倒れる %.0f 秒を通した 1 秒ごとの fps の最小 = %.1f（線 ≥ 75 %s）" % (FALL, m, "✅" if m >= 75.0 else "🔴"))
