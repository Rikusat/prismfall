# -*- coding: utf-8 -*-
# 1 本のサーバーログのタグ（[XX-YY]）の数を数える
import collections
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
p = sys.argv[1]
c = collections.Counter()
ex = {}
for l in io.open(p, encoding="utf-8", errors="replace"):
    for m in re.finditer(r"\[([A-Z0-9]+(?:-[A-Z0-9]+)*)\]", l):
        t = m.group(1)
        c[t] += 1
        if t not in ex:
            ex[t] = l.strip()[:400]
for t, n in c.most_common():
    print("%6d %s" % (n, t))
print("----- examples")
for t, n in c.most_common():
    print("[%s] %s" % (t, ex[t]))
