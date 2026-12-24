# -*- coding: utf-8 -*-
"""RI1 段 2c A4: 重さの 1 本を読む。段ごとの frame / GPU ms・30 秒の窓の最低 fps・GPU の温度と周波数と電力・ほかのプロセスの CPU と書いた量を、同じ段の時刻で並べる。
使い方: py -3 -X utf8 w4_rep.py <shot のフォルダ> [--json <出力>]"""
import csv
import datetime as dt
import io
import json
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
D = sys.argv[1].rstrip("/\\")
log = io.open(D + "/ue.log", encoding="utf-8", errors="replace").read().splitlines()
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
SEQ = re.compile(r"\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+)")
PW = re.compile(r"\[PERFW2\] t=(\d+) frames=(\d+) sec=([\d.]+) fps=([\d.]+) frame_ms=([\d.]+) game_ms=([\d.]+) render_ms=([\d.]+) gpu_ms=([\d.]+) h33=(\d+) h100=(\d+)")


def ts(ln):
    m = TS.match(ln)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = map(int, m.groups())
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000)


stages, wins = [], []
for ln in log:
    m = SEQ.search(ln)
    if m and ts(ln):
        t1 = ts(ln)
        sec = float(m.group(4))
        stages.append(dict(n=int(m.group(1)), var=m.group(2), frames=int(m.group(3)), sec=sec, frame=float(m.group(5)), game=float(m.group(6)), render=float(m.group(7)), gpu=float(m.group(8)), t0=t1 - dt.timedelta(seconds=sec), t1=t1))
    m = PW.search(ln)
    if m and ts(ln):
        t1 = ts(ln)
        wins.append(dict(t=int(m.group(1)), fps=float(m.group(4)), frame=float(m.group(5)), game=float(m.group(6)), gpu=float(m.group(8)), h33=int(m.group(9)), h100=int(m.group(10)), t0=t1 - dt.timedelta(seconds=float(m.group(3))), t1=t1))

# GPU の控え（nvidia-smi・手元の時刻 = JST → UTC へ）
gpu = []
try:
    for r in csv.reader(io.open(D + "/gpu.csv", encoding="utf-8", errors="replace")):
        if len(r) < 6 or not r[0][:4].isdigit():
            continue
        t = dt.datetime.strptime(r[0].strip()[:23], "%Y/%m/%d %H:%M:%S.%f") - dt.timedelta(hours=9)
        f = [re.sub(r"[^\d.]", "", x) for x in r[1:]]
        gpu.append((t, float(f[0] or 0), float(f[1] or 0), float(f[2] or 0), float(f[3] or 0), float(f[4] or 0)))
except FileNotFoundError:
    pass

# プロセスの控え（UTC の時刻だけ = 日付はログの日付）
proc = defaultdict(list)
try:
    day = stages[0]["t0"].date() if stages else dt.date.today()
    for r in csv.DictReader(io.open(D + "/proc.csv", encoding="ascii", errors="replace")):
        try:
            t = dt.datetime.combine(day, dt.datetime.strptime(r["utc"], "%H:%M:%S.%f").time())
            proc[(r["pid"], r["name"])].append((t, int(r["cpu_ms"]), int(r["write_bytes"] or 0)))
        except (ValueError, KeyError):
            continue
except FileNotFoundError:
    pass


def span(rows, t0, t1):
    a = [x for x in rows if t0 <= x[0] <= t1]
    return a


def gpu_avg(t0, t1):
    a = span(gpu, t0, t1)
    if not a:
        return None
    n = len(a)
    return dict(n=n, temp=sum(x[1] for x in a) / n, temp_max=max(x[1] for x in a), mhz=sum(x[2] for x in a) / n, mhz_min=min(x[2] for x in a), watt=sum(x[3] for x in a) / n, util=sum(x[4] for x in a) / n, mem=max(x[5] for x in a))


def others(t0, t1):
    """段の間の、UE の外のプロセスの CPU（コア・秒 ÷ 秒 = 何コアぶんか）と書いた MB。上の 4 つ"""
    out = []
    tot_cpu = tot_w = 0.0
    for (pid, name), rows in proc.items():
        a = span(rows, t0, t1)
        if len(a) < 2:
            continue
        secs = (a[-1][0] - a[0][0]).total_seconds()
        if secs <= 0:
            continue
        cpu = (a[-1][1] - a[0][1]) / 1000.0 / secs
        w = (a[-1][2] - a[0][2]) / 1048576.0
        ue = name.lower().startswith("unrealeditor") or name.lower().startswith("xgear5")
        if not ue and name not in ("System Idle Process", "Idle"):
            tot_cpu += cpu
            tot_w += w
        out.append((cpu, w, name, pid, ue))
    top = sorted([x for x in out if not x[4]], key=lambda x: -x[0])[:4]
    topw = sorted([x for x in out if not x[4]], key=lambda x: -x[1])[:2]
    ue_cpu = sum(x[0] for x in out if x[4])
    return dict(cpu=tot_cpu, write=tot_w, ue_cpu=ue_cpu, top=[(x[2], round(x[0], 2)) for x in top if x[0] >= 0.02], topw=[(x[2], round(x[1], 1)) for x in topw if x[1] >= 1.0])


print("== %s ｜ 段 %d・窓 %d・GPU の控え %d 行・プロセスの控え %d 個" % (D[-28:], len(stages), len(wins), len(gpu), len(proc)))
res = dict(dir=D, stages=[], wins=[])
for s in stages:
    g = gpu_avg(s["t0"], s["t1"])
    o = others(s["t0"], s["t1"]) if proc else None
    print("  段 %d 口 %-9s frame %.3f・game %.3f・gpu %.3f ms（%.1f fps）" % (s["n"], s["var"], s["frame"], s["game"], s["gpu"], 1000.0 / s["frame"]), end="")
    if g:
        print(" ｜ GPU %.0f℃（最高 %.0f）・%.0f MHz（最低 %.0f）・%.0f W・使用 %.0f %%" % (g["temp"], g["temp_max"], g["mhz"], g["mhz_min"], g["watt"], g["util"]), end="")
    if o:
        print(" ｜ UE の外 CPU %.2f コア・書き %.0f MB %s %s" % (o["cpu"], o["write"], o["top"], o["topw"]), end="")
    print()
    res["stages"].append(dict(n=s["n"], var=s["var"], frame=s["frame"], game=s["game"], gpu=s["gpu"], g=g, o=o))
for w in wins:
    g = gpu_avg(w["t0"], w["t1"])
    o = others(w["t0"], w["t1"]) if proc else None
    print("  窓 t=%3d fps %.2f・frame %.3f・game %.3f・gpu %.3f ms・h33 %d・h100 %d" % (w["t"], w["fps"], w["frame"], w["game"], w["gpu"], w["h33"], w["h100"]), end="")
    if g:
        print(" ｜ %.0f℃・%.0f MHz・%.0f W" % (g["temp"], g["mhz"], g["watt"]), end="")
    if o:
        print(" ｜ 外 CPU %.2f・書き %.0f MB" % (o["cpu"], o["write"]), end="")
    print()
    res["wins"].append(dict(t=w["t"], fps=w["fps"], frame=w["frame"], game=w["game"], gpu=w["gpu"], h33=w["h33"], h100=w["h100"], g=g, o=o))
if wins:
    mn = min(wins, key=lambda w: w["fps"])
    print("  30 秒の窓の最低 = %.2f fps（t=%d）%s" % (mn["fps"], mn["t"], "✅ 線 75 の内" if mn["fps"] >= 75.0 else "🔴 線 75 を下回る"))
    res["min_fps"] = mn["fps"]
    res["min_t"] = mn["t"]
x5 = [ln for ln in log if "[CC-X5] 磨き込み" in ln]
if x5:
    print("  計器: " + x5[-1].split("[CC-X5]")[-1].strip()[:420])
    res["x5"] = x5[-1].split("[CC-X5]")[-1].strip()
wl = [ln for ln in log if "リグ wall" in ln or "[CC-VFX] 壁" in ln or "結晶の壁" in ln]
print("  壁のリグの行 %d" % len(wl))
res["wall_rows"] = len(wl)
if "--json" in sys.argv:
    json.dump(res, io.open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
