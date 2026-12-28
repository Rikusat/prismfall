# -*- coding: utf-8 -*-
"""D: 出撃の瞬間（[CC-RULE] t=0.00 相 = 試合（出撃））の前後のフレームの間隔を、ログの時刻とフレームの番号から読む。sortie.py [--show <道の一部>]"""
import re, glob, sys, io, os, datetime
P = re.compile(r'^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]\[\s*(\d+)\](.*)$')
def parse(f):
    o = []
    for l in io.open(f, encoding="utf-8", errors="replace"):
        m = P.match(l)
        if m:
            y, mo, d, h, mi, s, ms, fr = map(int, m.groups()[:8]); t = datetime.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp(); o.append((t, fr, m.group(9)))
    return o
def main():
    show = sys.argv[sys.argv.index("--show") + 1] if "--show" in sys.argv else None
    fs = []
    for r in ("D:/xgear_tools/ri1s5c", "D:/xgear_tools/vfx_off"):
        for n in ("ue.log", "server.log", "client.log"): fs += glob.glob(r + "/*/" + n) + glob.glob(r + "/gates/*/" + n) + glob.glob(r + "/*/*/" + n)
    fs = sorted(set(f.replace("\\", "/") for f in fs)); out = []
    for f in fs:
        if show and show not in f: continue
        L = parse(f)
        k = next((i for i, x in enumerate(L) if "相 = 試合（出撃）" in x[2]), None)
        if k is None: continue
        f0 = L[k][1]; fr = []
        for i in range(max(0, k - 60), min(len(L), k + 900)):
            if not fr or fr[-1][1] != L[i][1]: fr.append([L[i][0], L[i][1], i, i])
            else: fr[-1][3] = i
        j = next(i for i, x in enumerate(fr) if x[2] <= k <= x[3])
        seq = []
        for a, b in zip(fr[j-1:j+7], fr[j:j+8]):
            n = (b[1] - a[1]) % 1000; seq.append((1000 * (b[0] - a[0]), n))
        big = max((s[0] / max(s[1], 1) for s in seq[:5]), default=0)
        out.append((f, " ".join("%.0f%s" % (d, "" if n == 1 else "/%d" % n) for d, n in seq), big))
        if show:
            for a, b in zip(fr[j-1:j+6], fr[j:j+7]):
                print("--- フレーム %d → %d: %.0f ms" % (a[1], b[1], 1000 * (b[0] - a[0])))
                for i in range(a[2], b[2]):
                    nx = L[i+1][0] if i + 1 < len(L) else L[i][0]
                    print("   +%4.0f ms（次まで %3.0f）%s" % (1000 * (L[i][0] - a[0]), 1000 * (nx - L[i][0]), L[i][2][:170]))
    for f, s, b in sorted(out, key=lambda x: -x[2]): print("%5.0f | %s | %s" % (b, s, f.replace("D:/xgear_tools/", "")))
main()
