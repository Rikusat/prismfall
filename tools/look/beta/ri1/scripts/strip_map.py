# -*- coding: utf-8 -*-
"""RI1 段 1: 実時間の撮りの枚ごとに、場を出してからの秒・弾を出してからの秒・陰性対照の口の値を、ログの時刻から割り当てる（UE なし）。
使い方: py -3 -X utf8 strip_map.py <撮りの dir> [--pick]   → 表（--pick = 並べる画に使う枚の名前だけを出す）"""
import re
import sys
import io

d = sys.argv[1]
log = io.open(d + "/ue.log", encoding="utf-8", errors="replace").read().splitlines()
TS = re.compile(r"^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]")


def sec(line):
    m = TS.match(line)
    if not m:
        return None
    h, mi, s, ms = int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7))
    return int(m.group(3)) * 86400 + h * 3600 + mi * 60 + s + ms / 1000.0


field, heal, neg, shots = [], [], [], []
for ln in log:
    t = sec(ln)
    if t is None:
        continue
    if "[CC-X3] スローフィールドの見え" in ln:
        field.append(t)
    elif "[CC-X3] 回復の弾の見え" in ln:
        heal.append(t)
    elif "[CC-HUD-SEQ]" in ln:
        m = re.search(r"xgear\.CCRiDemoNeg (\d)", ln)
        if m:
            neg.append((t, int(m.group(1))))
    else:
        m = re.search(r"\[CC-FLOW-RIG\] 枚 .*?(m_\d+)\.png", ln)
        if m:
            shots.append((t, m.group(1)))


def last(lst, t):
    v = None
    for x in lst:
        if x <= t:
            v = x
    return v


rows = []
for t, name in shots:
    f, h = last(field, t), last(heal, t)
    n = 0
    for tt, v in neg:
        if tt <= t:
            n = v
    # 場を出した時の口の値（場の粒は出た時の口で決まらない = 描くたびに見る。ここでは枚の時の値）
    rows.append((name, None if f is None else t - f, None if h is None else t - h, n))
if "--pick" not in sys.argv:
    print("枚 %d・場を出した %d 回・弾 %d 回・口の切り替え %d 回" % (len(rows), len(field), len(heal), len(neg)))
    for name, fa, ha, n in rows:
        print("%s 場 %5s 秒 ｜ 弾 %5s 秒 ｜ 陰性 %d" % (name, "-" if fa is None else "%.2f" % fa, "-" if ha is None else "%.2f" % ha, n))
else:
    # 並べる画に使う枚: 場の歳が 目当ての秒 にいちばん近い枚を、陰性 0 と 1 で 1 枚ずつ
    want = [float(v) for v in sys.argv[sys.argv.index("--pick") + 1].split(",")]
    kind = sys.argv[sys.argv.index("--pick") + 2] if len(sys.argv) > sys.argv.index("--pick") + 2 else "f"
    for n in (0, 1):
        for w in want:
            best = None
            for name, fa, ha, nn in rows:
                a = fa if kind == "f" else ha
                if nn != n or a is None:
                    continue
                if best is None or abs(a - w) < abs(best[1] - w):
                    best = (name, a)
            if best:
                print("%d %.2f %s %.2f" % (n, w, best[0], best[1]))
