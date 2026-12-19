# DIST1: exe の中の字の数（UTF-16 の「字そのもの = 後ろが 0」と、部分の数）
import sys, io
names = sys.argv[2].split(",")
for p in sys.argv[3:]:
    b = open(p, "rb").read()
    print("== %s（%.1f MB）" % (p, len(b) / 1e6))
    for n in names:
        u = n.encode("utf-16-le")
        ex = b.count(u + b"\x00\x00")
        sub = b.count(u)
        asc = b.count(n.encode("ascii") + b"\x00")
        print("  %-24s 字そのもの %d ｜ 部分 %d ｜ ASCII %d" % (n, ex, sub, asc))
