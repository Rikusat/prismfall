# -*- coding: utf-8 -*-
"""HUD4l: 網の監査 hud4l の N-13（形 A・往復 100 ms）の行を、gwn.sh / gwa.sh のラン（xgear.LAClient を 20 秒ごとに替えた）から取り出す。
  監査 hud4l2 §4.4 の直しを入れた（頭 3 秒の行を黙って捨てない = 別の列・札ごとの数・「(既)」は「上書きなし」と書く・最後の切り替えの後も「尾」として数える）。
  1 クライアントの [LA]（モードと読み戻しの値）・[LA-CLIENT]（Lumen の 2 つ）を、切り替えの時刻の順に並べる
  2 窓ごとの自機の戻し（[CC-NETCAUSE] 戻し）を札ごとに・頭 3 秒の行は別の列・長いフレーム（[CC-NETQ] 自機の長いフレーム = 50 ms 超 / 100 ms 超）・作らなかった入力の増え
  3 サーバーの [LA] の行（窓で変わらない事）
  使い方: py -3 -X utf8 n13_rows.py <net_run の dir> [<dir> ...]"""
import collections
import datetime
import os
import re
import sys


def ts(ln):
    m = re.match(r"\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]", ln)
    return datetime.datetime(*[int(x) for x in m.groups()[:6]], int(m.group(7)) * 1000) if m else None


HEAD = 3.0
tot = collections.defaultdict(lambda: collections.Counter())
for d in sys.argv[1:]:
    print("==", d)
    cl = open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace").read().splitlines()
    sv = open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace").read().splitlines()
    sw, la, lc, rb, lf, nq = [], [], [], [], [], []
    trail = set()
    for ln in cl:
        t = ts(ln)
        if t is None:
            continue
        m = re.search(r"\[CC-HUD-SEQ\] 実秒 [0-9.]+ → xgear\.LAClient (\d+)（段 (\d+)）", ln)
        if m:
            sw.append((t, m.group(1)))
        m = re.search(r"\[LA\] 世代 \d+ ｜ モード (.+?) ｜.*?彩度 (\S+) ｜ ブルーム (\S+?)・.*?SSR の強さ (\S+) ｜ LUT (\S+)", ln)
        if m:
            g = [x.replace("(既)", "上書きなし ") for x in m.groups()]
            la.append((t, g))
        m = re.search(r"\[LA-CLIENT\] .*?Allow → (\d)・r\.Lumen\.Reflections\.Allow → (\d)", ln)
        if m:
            lc.append((t, m.groups()))
        m = re.search(r"\[CC-NETCAUSE\] 戻し t=([0-9.]+) .*? cm=([0-9.]+) 札=(\S+)", ln)
        if m:
            rb.append((t, float(m.group(2)), m.group(3)))
        m = re.search(r"\[CC-NETQ\] 自機の長いフレーム \d+: (\d+) ms", ln)
        if m:
            lf.append((t, int(m.group(1))))
        m = re.search(r"\[CC-NETQ\] 自機 .*?作らなかった入力 (\d+)", ln)
        if m:
            nq.append((t, int(m.group(1))))
        if "[LA-TRAIL] CC 自機" in ln:
            trail.add(ln.split("｜")[1].strip() if "｜" in ln else "?")

    def val(t):
        p = [v for (tt, v) in sw if tt <= t]
        return p[-1] if p else "前"
    print("1. クライアントの [LA]（時刻・その時の口・モード・彩度・ブルーム・SSR・LUT）: %d 行" % len(la))
    for t, g in la[:4]:
        print("   %s 口 %s ｜ %s" % (t.strftime("%H:%M:%S"), val(t), " ・ ".join(g)))
    print("   [LA-CLIENT] %d 行: %s" % (len(lc), " / ".join("口 %s → %s・%s" % (val(t), a, b) for t, (a, b) in lc[:6])))
    print("   [LA-TRAIL] の中身: %s" % sorted(trail))
    print("2. 窓ごと（頭 %.0f 秒は別の列）: 口 ｜ 戻し 本体 / 頭 ｜ 札ごと（本体）｜ 長いフレーム > 50 ms / > 100 ms ｜ 作らなかった入力の増え" % HEAD)
    edges = sw + [(None, None)]
    for i in range(len(sw)):
        t0, v = sw[i]
        t1 = sw[i + 1][0] if i + 1 < len(sw) else None
        name = "窓 %2d" % i if t1 is not None else "尾   "
        a = t0 + datetime.timedelta(seconds=HEAD)
        body = [r for r in rb if a <= r[0] and (t1 is None or r[0] < t1)]
        head = [r for r in rb if t0 <= r[0] < a]
        lfw = [x for x in lf if t0 <= x[0] and (t1 is None or x[0] < t1)]
        nq0 = [n for (tt, n) in nq if tt <= t0]
        nq1 = [n for (tt, n) in nq if t1 is None or tt < t1]
        dn = (nq1[-1] if nq1 else 0) - (nq0[-1] if nq0 else 0)
        lab = collections.Counter(r[2] for r in body)
        print("   %s 口 %s ｜ %3d / %2d ｜ %s ｜ %d / %d ｜ %d" % (name, v, len(body), len(head), dict(lab), sum(1 for x in lfw if x[1] > 50), sum(1 for x in lfw if x[1] > 100), dn))
        if t1 is None:
            continue
        c = tot[v]
        c["窓"] += 1
        c["本体"] += len(body)
        c["頭"] += len(head)
        c["50ms"] += sum(1 for x in lfw if x[1] > 50)
        c["100ms"] += sum(1 for x in lfw if x[1] > 100)
        for k, n in lab.items():
            c["札:" + k] += n
    print("3. サーバーの [LA] の行: %d 行 ｜ %s ｜ [LA-CLIENT] %d 行" % (sum(1 for l in sv if "[LA] 世代" in l), " / ".join(sorted(set(re.sub(r".*\[LA\] (世代 \d+ ｜ モード .+? ｜).*", r"\1", l) for l in sv if "[LA] 世代" in l))), sum(1 for l in sv if "[LA-CLIENT]" in l)))
print("== まとめ（口ごと・窓の和・尾は入れない）")
for v, c in sorted(tot.items()):
    labs = {k[2:]: n for k, n in c.items() if k.startswith("札:")}
    print("  口 %s ｜ 窓 %d ｜ 戻し 本体 %d・頭 %d ｜ 札 %s ｜ 長いフレーム > 50 ms %d・> 100 ms %d" % (v, c["窓"], c["本体"], c["頭"], labs, c["50ms"], c["100ms"]))
