# -*- coding: utf-8 -*-
"""STATE.md（tools/look/c4h/STATE.md）に 1 行足す。 py -3 -X utf8 tools/look/cc_final/state_add.py "<行>" [--head "<見出し>"]"""
import os
import sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "look", "c4h", "STATE.md")
args = sys.argv[1:]
head = None
if "--head" in args:
    i = args.index("--head")
    head = args[i + 1]
    args = args[:i] + args[i + 2:]
with open(p, "a", encoding="utf-8", newline="\n") as fh:
    if head:
        fh.write("\n" + head + "\n")
    for a in args:
        fh.write(a + "\n")
print("ok state +%d" % len(args))
