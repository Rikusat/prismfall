# -*- coding: utf-8 -*-
"""HUD4k 手順 3: 暗い帯の測りの項目の一覧（撮る口 17 の xgear.CCShotList）を作る。
  使い方: py -3 -X utf8 band_list.py <型> [<回数>]
    onoff N   = HUD あり（項目 a00…）と HUD なし（h00… = xgear.CCHud=0）を交互に N 組
    ab <cvar=値+cvar=値> N = 何も置かない項目（b00…）と、その cvar を置いた項目（x00…）を交互に N 組（HUD は両方とも切る）
    multi <名前:cvar=値+…,名前:cvar=値,…> N = 何も置かない項目と、各条件を順に N 巡（HUD は切る）
"""
import sys

kind = sys.argv[1]
if kind == "onoff":
    n = int(sys.argv[2])
    items = []
    for i in range(n):
        items.append("a%02d@" % i)
        items.append("h%02d@xgear.CCHud=0" % i)
elif kind == "ab":
    kv = sys.argv[2]
    n = int(sys.argv[3])
    items = []
    for i in range(n):
        items.append("b%02d@xgear.CCHud=0" % i)
        items.append("x%02d@xgear.CCHud=0+%s" % (i, kv))
elif kind == "multi":
    conds = [c.split(":", 1) for c in sys.argv[2].split(",")]
    n = int(sys.argv[3])
    items = []
    for i in range(n):
        items.append("b%02d@xgear.CCHud=0" % i)
        for nm, kv in conds:
            items.append("%s%02d@xgear.CCHud=0+%s" % (nm, i, kv))
elif kind == "blocks":
    # blocks <名前:cvar=値+…,名前:…> N = 何も置かない塊（ba・bb・…）N 枚 → 条件の塊 N 枚 → 何も置かない塊 N 枚 → 次の条件 …（A-B-A・HUD は切る）
    conds = [c.split(":", 1) for c in sys.argv[2].split(",")]
    n = int(sys.argv[3])
    items = ["ba%02d@xgear.CCHud=0" % i for i in range(n)]
    for j, (nm, kv) in enumerate(conds):
        items += ["%s%02d@xgear.CCHud=0+%s" % (nm, i, kv) for i in range(n)]
        items += ["b%s%02d@xgear.CCHud=0" % (chr(ord("b") + j), i) for i in range(n)]
else:
    raise SystemExit("型?")
print("/".join(items))
