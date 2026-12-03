# -*- coding: utf-8 -*-
"""P1 VFX（2026-12-03）: p_fx.sh の出力（相 0 = 命令 A・相 1 = 命令 B。下の「前」= 相 0・「新」= 相 1 と読む）。元 = p_sfx_read.py: p_sfx.sh の出力（UE のログ + csvprofile の表）から、前の音 ↔ 新しい音 の重さを同じランの A-B-A で読む。
   時刻合わせ = ログの時刻: 「Capture started」= 表の 1 行目。表の FrameTime を足して実時間に直す（p_fall_read.py と同じ）。
   相 = [CC-SOUND-PERF] の「→ xgear.CCSfxSet N」の行の時刻で切る。入れ替えた直後の 2 秒は数えない（入れ替えの揺れ）。
   証人 = 相の数・相ごとのフレーム数・表の時刻の合計とログの終わりの時刻のずれ。
   py -3 -X utf8 tools/look/beta/board/p_sfx_read.py C:/xgear_tools/ui/sfx_<札>"""
import csv, datetime, glob, io, os, re, sys, statistics as st
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = sys.argv[1]
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
def ts(line):
    m = TS.match(line)
    if not m: return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)
t_csv = t_last = None
tog = []
mem = []
for ln in io.open(os.path.join(D, "ue.log"), encoding="utf-8", errors="replace"):
    t = ts(ln)
    if t is None: continue
    t_last = t
    if t_csv is None and "LogCsvProfiler" in ln and "Capture started" in ln: t_csv = t
    m = re.search(r"\[CC-FX-PERF\] 試合の時計 ([0-9.]+) 秒.*?相 (\d)", ln)
    if m: tog.append((t, int(m.group(2)), float(m.group(1))))   # 口の値のまま（下で 新 = 大きい方・前 = 小さい方 に直す = 音の第 3 段の 3 ↔ 2 も読む）
    if "[CC-SOUND-PERF] 新しい音の資産のメモリ" in ln: mem.append(ln.strip()[ln.find("[CC-SOUND-PERF]"):][:220])
if t_csv is None or not tog:
    print("🔴 時刻合わせの行が無い（Capture started %s・入れ替え %d 行）" % (t_csv, len(tog))); sys.exit(1)
vals_seen = sorted({v for _, v, _ in tog})
NEWV, OLDV = vals_seen[-1], vals_seen[0]
print("[FX-PERF] 口 新 = xgear.CCSfxSet %d・前 = %d（入れ替えで見た値 %s）" % (NEWV, OLDV, vals_seen))
tog = [(t, 1 if v == NEWV else 0, mt) for t, v, mt in tog]
C = sorted(glob.glob(os.path.join(D, "*.csv")))[-1]
rows = list(csv.reader(io.open(C, encoding="utf-8", errors="replace")))
H = rows[0]
ix = {k: H.index(k) for k in ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime", "Exclusive/GameThread/Audio", "Exclusive/AllWorkers/Audio") if k in H}
acc = 0.0
ph = {0: [], 1: []}
nph = {0: set(), 1: set()}
for r in rows[1:]:
    if len(r) < len(H) - 5: continue
    try: ft = float(r[ix["FrameTime"]])
    except (ValueError, IndexError): continue
    acc += ft
    tw = t_csv + datetime.timedelta(milliseconds=acc)
    cur = None
    for k, (t, v, mt) in enumerate(tog):
        if tw >= t: cur = (k, t, v)
    if cur is None: continue
    k, t0, v = cur
    if (tw - t0).total_seconds() < 2.0: continue
    vals = {}
    for name, i in ix.items():
        try: vals[name] = float(r[i])
        except (ValueError, IndexError): vals[name] = None
    ph[v].append(vals); nph[v].add(k)
drift = (t_last - (t_csv + datetime.timedelta(milliseconds=acc))).total_seconds()
print("[FX-PERF] 証人: 入れ替え %d 回・相 前 %d / 新 %d・フレーム 前 %d / 新 %d・表の時刻の合計とログの終わりのずれ %.1f 秒" % (len(tog), len(nph[0]), len(nph[1]), len(ph[0]), len(ph[1]), drift))
def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
out = []
for name in ix:
    a = [x[name] for x in ph[0] if x.get(name) is not None]
    b = [x[name] for x in ph[1] if x.get(name) is not None]
    if not a or not b: continue
    out.append("| %s | %.3f | %.3f | %+.3f | %.2f | %.2f | %+.2f |" % (name, st.mean(a), st.mean(b), st.mean(b) - st.mean(a), q(a, 0.95), q(b, 0.95), q(b, 0.95) - q(a, 0.95)))
print("| 列（ms）| 前の音 平均 | 新しい音 平均 | 差 | 前 p95 | 新 p95 | 差 |")
print("|---|---:|---:|---:|---:|---:|---:|")
print("\n".join(out))
for m in mem: print(m)
