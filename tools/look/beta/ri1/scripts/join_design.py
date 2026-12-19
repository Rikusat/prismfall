# -*- coding: utf-8 -*-
"""RI1: 節ごとに書いた下書き（tools/look/beta/ri1/parts/NN_*.md）を番号の順に 1 本にまとめて DESIGN_ri1.md を作る。
  使い方: py -3 -X utf8 join_design.py   （下書きは消さない = 消すのは親が git rm で）"""
import glob
import io
import os
import re

R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\ri1"
parts = sorted(glob.glob(os.path.join(R, "parts", "*.md")))
out = []
for p in parts:
    s = io.open(p, encoding="utf-8").read().rstrip() + "\n"
    out.append(s)
txt = "\n".join(out)
io.open(os.path.join(R, "DESIGN_ri1.md"), "w", encoding="utf-8", newline="\n").write(txt)
heads = re.findall(r"^## .*$", txt, flags=re.M)
print("✅ DESIGN_ri1.md ｜ 下書き %d 個・%d 行・%d 字" % (len(parts), txt.count("\n"), len(txt)))
for h in heads:
    print("  ", h[:70])
# 節の番号の飛びと、§12 の問いの番号の指し先を確かめる
nums = [int(m) for m in re.findall(r"^## (\d+)\.", txt, flags=re.M)]
print("節の番号:", nums, "✅ 0〜12 が 1 つずつ" if nums == list(range(0, 13)) else "🔴 飛びか重なり")
qs = sorted(set(int(m) for m in re.findall(r"^\| \*\*(\d+)\*\* \|", txt, flags=re.M)))
refs = sorted(set(int(m) for m in re.findall(r"§12 の問い (\d+)", txt)))
print("問いの番号:", qs, "｜ 本文が指す番号:", refs, "✅" if set(refs) <= set(qs) else "🔴 指し先が無い")
