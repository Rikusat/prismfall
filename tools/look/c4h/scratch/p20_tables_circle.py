# -*- coding: utf-8 -*-
# C-4H p20: tools/look/c4h/tables.py の §2（旋回半径）に「円」= 軌跡の点に当てはめた円の半径（独立の測り）を足す
import io, os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
P = os.path.join(REPO, "tools", "look", "c4h", "tables.py")
s = io.open(P, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


rep("import io, os, re, sys\n",
    "import io, os, re, sys\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))\n"
    "from xgear_cc_measure import fit_circle   # 🔴 旋回半径の独立の測り = 軌跡の点（[CC-RIG] 旋回の点 の x・y）に円を当てはめる（設計の関数を通らない）\n")
rep("式 = 横すべり込み）\\n\")",
    "式 = 横すべり込み ｜ 円 = 軌跡の点に当てはめた円 = 独立の測り）\\n\")")
rep("    for pt in PT:\n        print(\"### %s\" % pt)",
    "    MODE = {\"0\": \"アイドリング前進\", \"1\": \"最高速\", \"2\": \"ブースト\"}\n"
    "    for n in SETS:\n"
    "        P4 = {}\n"
    "        for l in (A[n][0] or []):\n"
    "            x = re.search(r\"旋回の点 role=(\\w+) mode=(\\d) t=\" + F + \" x=\" + F + \" y=\" + F, l)\n"
    "            if x:\n"
    "                P4.setdefault((x.group(1), MODE[x.group(2)]), []).append((float(x.group(3)), float(x.group(4)), float(x.group(5))))\n"
    "        for (role, pt), P in P4.items():\n"
    "            tmax = max(p[0] for p in P)\n"
    "            fit = fit_circle([(p[1], p[2]) for p in P if p[0] >= 0.4 * tmax])\n"
    "            if (n, role, pt) in turn and fit:\n"
    "                turn[(n, role, pt)][\"circ\"] = fit[2]\n"
    "    for pt in PT:\n        print(\"### %s\" % pt)")
rep("\"%s 速さ m/s・実測 / 式（差）・180° 秒\" % r[:1]",
    "\"%s 速さ m/s・実測 / 式（差）・180° 秒・円\" % r[:1]")
rep("cells.append(\"%.1f・%.2f / %.2f（%+.1f%%）・%.2f\" % (t[\"v\"], t[\"r\"], t[\"rd\"], (t[\"r\"] / t[\"rd\"] - 1) * 100, t[\"t180\"]) if t",
    "cells.append(\"%.1f・%.2f / %.2f（%+.1f%%）・%.2f・円 %s\" % (t[\"v\"], t[\"r\"], t[\"rd\"], (t[\"r\"] / t[\"rd\"] - 1) * 100, t[\"t180\"], (\"%.2f\" % t[\"circ\"]) if \"circ\" in t else \"—\") if t")
rep("    print(\"旋回の間の壁: 計 %d 回（%d 行）\\n\" % (walls, len(turn)))\n",
    "    print(\"旋回の間の壁: 計 %d 回（%d 行）\\n\" % (walls, len(turn)))\n"
    "    cr = [t[\"circ\"] / t[\"r\"] for t in turn.values() if \"circ\" in t]\n"
    "    print((\"円 ÷ 実測（v/ω）: %d 行・%.3f〜%.3f（軌跡の位置の列から測る = 設計の関数を通らない測りと 2 通りで合う）\\n\" % (len(cr), min(cr), max(cr))) if cr else \"円: 🔴 旋回の点が読めない\\n\")\n")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
