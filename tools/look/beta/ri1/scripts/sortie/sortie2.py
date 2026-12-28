# -*- coding: utf-8 -*-
"""D: 出撃の後の 5 コマのうち一番長い物を、2 つの条件で分けて数える。(a) 出撃の前後 0.6 秒に画面を撮ったか (b) ビルド / 資産を作り直した後の何本目か"""
import sys, glob, os, io, re, datetime, statistics
sys.argv = ["x"]
src = io.open("D:/xgear_tools/vfx_off/dev/sortie.py", encoding="utf-8").read().replace("\nmain()\n", "\n"); exec(src)
B = []   # 作り直した時刻
for p in glob.glob("D:/xgear_tools/ri1s5c/gj_build_*.done") + glob.glob("D:/xgear_tools/vfx_off/gj_build_*.done") + glob.glob("D:/xgear_tools/vfx_off/gj_cont_*.done") + glob.glob("D:/xgear_tools/vfx_off/gj_*cont*.done"):
    B.append(os.path.getmtime(p))
B = sorted(set(B)); fs = []
for r in ("D:/xgear_tools/ri1s5c", "D:/xgear_tools/vfx_off"):
    fs += glob.glob(r + "/*/ue.log") + glob.glob(r + "/*/*/ue.log")
rec = []
for f in sorted(set(x.replace("\\", "/") for x in fs)):
    L = parse(f); k = next((i for i, x in enumerate(L) if "相 = 試合（出撃）" in x[2]), None)
    if k is None: continue
    t0, f0 = L[k][0], L[k][1]; utc = L[0][0] + 9 * 3600   # ログは UTC
    seen = []; prev = None
    for i in range(k, min(len(L), k + 900)):
        if prev is None or L[i][1] != prev[1]:
            if prev: seen.append((1000 * (L[i][0] - prev[0]) / max((L[i][1] - prev[1]) % 1000, 1), (prev[1] - f0) % 1000, L[i-1][2][:90], 1000 * (L[i][0] - L[i-1][0])))
            prev = (L[i][0], L[i][1])
            if (L[i][1] - f0) % 1000 >= 6: break
    shot = any(abs(x[0] - t0) < 0.6 and ("Tracing Screenshot" in x[2] or "[SHOT]" in x[2] or "HighResShot" in x[2] or "[CC-SHOT" in x[2]) for x in L)
    b = [x for x in B if x < utc + 5]; last = b[-1] if b else 0
    m = max(seen) if seen else (0, 0, "", 0); rec.append([utc, f, m, shot, last])
rec.sort(); n = {}
for r in rec:
    n[r[4]] = n.get(r[4], 0) + 1; r.append(n[r[4]])
g = {}
for r in rec:
    key = ("撮った" if r[3] else "撮らない", "作り直した後の 1 本目" if r[5] == 1 else "2 本目から"); g.setdefault(key, []).append(r)
for k in sorted(g):
    v = [x[2][0] for x in g[k]]; print("%s ・ %s: %d 本 ・ 一番長いコマの中央値 %.0f ms ・ 幅 %.0f〜%.0f ・ 25 ms 以上 %d 本" % (k[0], k[1], len(v), statistics.median(v), min(v), max(v), sum(x >= 25 for x in v)))
print()
for r in rec:
    if r[2][0] >= 25 or r[5] == 1: print("%s %s 後の %2d 本目 %5.0f ms（出撃から %d コマ目）%s ← %s（この行の後 %.0f ms）" % (datetime.datetime.fromtimestamp(r[0]).strftime("%m-%d %H:%M"), "撮" if r[3] else "・", r[5], r[2][0], r[2][1], r[1].replace("D:/xgear_tools/", ""), re.sub(r"LogTemp: (Warning|Error): ", "", r[2][2])[:70], r[2][3]))
