# -*- coding: utf-8 -*-
"""HUD4l: 網の監査 hud4l の N-13（形 A・往復 100 ms）の行を、gwn.sh のラン（xgear.LAClient を 20 秒ごとに替えた）から取り出す。
  1 クライアントの [LA]（モードと読み戻しの値）・[LA-CLIENT]（Lumen の 2 つ）を、切り替えの時刻の順に並べる
  2 窓ごとの自機の戻し（[CC-NETCAUSE] 戻し の行の数と cm）を、その時の xgear.LAClient の値ごとにまとめる
  3 サーバーの [LA] の行（窓で変わらない事）
  使い方: py -3 -X utf8 n13_rows.py <net_run の dir> [<dir> ...]"""
import datetime
import os
import re
import statistics as st
import sys


def ts(ln):
    m = re.match(r"\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]", ln)
    return datetime.datetime(*[int(x) for x in m.groups()[:6]], int(m.group(7)) * 1000) if m else None


tot = {}
for d in sys.argv[1:]:
    print("==", d)
    cl = open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().splitlines()
    sv = open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read().splitlines()
    sw, la, lc, rb, trail = [], [], [], [], []
    for ln in cl:
        t = ts(ln)
        if t is None:
            continue
        m = re.search(r"\[CC-HUD-SEQ\] 実秒 [0-9.]+ → xgear\.LAClient (\d+)（段 (\d+)）", ln)
        if m:
            sw.append((t, m.group(1)))
        m = re.search(r"\[LA\] 世代 \d+ ｜ モード (.+?) ｜.*?彩度 (\S+) ｜ ブルーム (\S+?)・.*?SSR の強さ (\S+) ｜ LUT (\S+)", ln)
        if m:
            la.append((t, m.groups()))
        m = re.search(r"\[LA-CLIENT\] .*?Allow → (\d)・r\.Lumen\.Reflections\.Allow → (\d)", ln)
        if m:
            lc.append((t, m.groups()))
        m = re.search(r"\[CC-NETCAUSE\] 戻し t=([0-9.]+) .*? cm=([0-9.]+) 札=(\S+)", ln)
        if m:
            rb.append((t, float(m.group(2)), m.group(3)))
        if "[LA-TRAIL] CC 自機" in ln:
            trail.append(ln.split("[LA-TRAIL] ")[-1][:40])

    def val(t):
        p = [v for (tt, v) in sw if tt <= t]
        return p[-1] if p else "前"
    print("1. クライアントの [LA]（時刻・その時の口・モード・彩度・ブルーム・SSR・LUT）:")
    for t, g in la:
        print("   %s 口 %s ｜ %s" % (t.strftime("%H:%M:%S"), val(t), " ・ ".join(g)))
    print("   [LA-CLIENT] Lumen（回り込み・映り込み）: %s" % " / ".join("%s 口 %s → %s・%s" % (t.strftime("%H:%M:%S"), val(t), a, b) for t, (a, b) in lc))
    print("   [LA-TRAIL] の中身の種類: %s" % sorted(set(x.split("｜")[1].strip() if "｜" in x else x for x in trail)))
    # 窓 = 切り替えから次の切り替えまで（頭 3 秒を捨てる）
    print("2. 窓ごとの自機の戻し（[CC-NETCAUSE] 戻し）:")
    for i, (t0, v) in enumerate(sw):
        t1 = sw[i + 1][0] if i + 1 < len(sw) else None
        if t1 is None:
            break
        a = t0 + datetime.timedelta(seconds=3)
        rows = [r for r in rb if a <= r[0] < t1]
        sec = (t1 - a).total_seconds()
        cm = [r[1] for r in rows]
        tot.setdefault(v, []).append((len(rows), sec, sum(cm), max(cm) if cm else 0.0))
        print("   窓 %2d 口 %s ｜ %.0f 秒 ｜ 戻し %d 回・平均 %.1f cm・最大 %.1f cm ｜ 札 %s" % (i, v, sec, len(rows), st.mean(cm) if cm else 0.0, max(cm) if cm else 0.0,
              sorted(set(r[2] for r in rows))))
    print("3. サーバーの [LA] の行: %d 行 ｜ %s" % (sum(1 for l in sv if "[LA] 世代" in l), " / ".join(sorted(set(re.sub(r".*\[LA\] (世代 \d+ ｜ モード .+? ｜).*", r"\1", l) for l in sv if "[LA] 世代" in l)))))
print("== まとめ（口ごと・窓の和）")
for v, rows in sorted(tot.items()):
    n = sum(r[0] for r in rows)
    s = sum(r[1] for r in rows)
    print("  口 %s ｜ 窓 %d・%.0f 秒 ｜ 戻し %d 回（10 秒あたり %.2f 回）・平均 %.1f cm・最大 %.1f cm" % (v, len(rows), s, n, n / s * 10 if s else 0, sum(r[2] for r in rows) / n if n else 0, max(r[3] for r in rows)))
