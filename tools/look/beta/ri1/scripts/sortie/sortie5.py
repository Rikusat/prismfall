# -*- coding: utf-8 -*-
"""D: 出撃の 1 つ目 + 2 つ目のコマの和（段 5c の「20〜87 ms」と同じ数え方）を、起動の時の空きのメモリと、作り直した後の 1 本目かどうかで分ける"""
import io, re, statistics, datetime
src = io.open("D:/xgear_tools/vfx_off/dev/sortie2.py", encoding="utf-8").read().split("\nrec.sort()")[0]; exec(src)
rec.sort(); n = {}; R = []
for utc, f, m, shot, last in rec:
    n[last] = n.get(last, 0) + 1; L = parse(f); k = next(i for i, x in enumerate(L) if "相 = 試合（出撃）" in x[2]); f0 = L[k][1]; d = {}; prev = None
    for i in range(k, min(len(L), k + 900)):
        if prev is None or L[i][1] != prev[1]:
            if prev: d[(prev[1] - f0) % 1000] = ((L[i][1] - prev[1]) % 1000, 1000 * (L[i][0] - prev[0]))
            prev = (L[i][0], L[i][1])
            if (L[i][1] - f0) % 1000 >= 6: break
    a, b = d.get(0), d.get(1)
    if not a or a[0] != 1: continue
    s = a[1] + (b[1] / b[0] if b else 0); own = max(a[1], b[1] / b[0] if b else 0) > 250   # 250 ms 超え = 撮ったコマ自身
    h = io.open(f, encoding="utf-8", errors="replace").read(3000000); mm = re.search(r"LogMemory: Physical Memory:\s*[\d.]+ MB used,\s*([\d.]+) MB free", h); fr = float(mm.group(1)) / 1024 if mm else -1
    p2 = d.get(2); R.append((utc, f, s, fr, n[last] == 1 and last > 0, shot, own, (p2[1] / p2[0]) if p2 else 0))
print("数えたラン %d 本（うち、撮ったコマ自身が 2 コマの中に在る %d 本は除く）" % (len(R), sum(r[6] for r in R)))
R = [r for r in R if not r[6]]
def row(nm, v):
    x = [r[2] for r in v]
    if x: print("%-40s %3d 本 ｜ 2 コマの和 中央値 %.0f ms・幅 %.0f〜%.0f ｜ 45 ms 以上 %d 本" % (nm, len(x), statistics.median(x), min(x), max(x), sum(y >= 45 for y in x)))
row("作り直した後の 1 本目", [r for r in R if r[4]])
for lo, hi in ((0, 5.0), (5.0, 5.6), (5.6, 6.2), (6.2, 7.0), (7.0, 9)): row("2 本目から・起動の時の空き %.1f〜%.1f GB" % (lo, hi), [r for r in R if not r[4] and lo <= r[3] < hi])
row("2 本目から・出撃の近くで撮った（空き 6.2 GB 以上）", [r for r in R if not r[4] and r[5] and r[3] >= 6.2]); row("2 本目から・撮らない（空き 6.2 GB 以上）", [r for r in R if not r[4] and not r[5] and r[3] >= 6.2])
print("--- 45 ms 以上の全部")
for r in R:
    if r[2] >= 45: print("%s %-34s %.0f ms ｜ 空き %.2f GB ｜ %s%s" % (datetime.datetime.fromtimestamp(r[0]).strftime("%m-%d %H:%M"), r[1].replace("D:/xgear_tools/", "").replace("/ue.log", "")[-34:], r[2], r[3], "作り直した後の 1 本目" if r[4] else "", "・撮った" if r[5] else ""))
print("--- 3 つ目のコマが 38 ms 以上: " + "・".join("%s %.0f" % (r[1].split("/")[-2], r[7]) for r in R if r[7] >= 38))
