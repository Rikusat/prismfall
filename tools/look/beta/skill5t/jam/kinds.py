# -*- coding: utf-8 -*-
# [CC-SKILL] / [CC-ALT] などの行の「種類」（数・名前を伏せた形）を数え、例を 1 つずつ出す
import collections
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
p = sys.argv[1]
tags = sys.argv[2].split(",") if len(sys.argv) > 2 else ["CC-SKILL", "CC-ALT"]
c = collections.Counter()
ex = {}
for l in io.open(p, encoding="utf-8", errors="replace"):
    for t in tags:
        k = "[%s]" % t
        if k in l:
            body = l[l.index(k):].strip()
            shape = re.sub(r"XGearCCPawn_\d+", "P", body)
            shape = re.sub(r"[-+]?\d+(\.\d+)?", "#", shape)
            shape = shape[:90]
            c[shape] += 1
            if shape not in ex:
                ex[shape] = body[:300]
for s, n in c.most_common():
    print("%5d %s" % (n, ex[s]))
