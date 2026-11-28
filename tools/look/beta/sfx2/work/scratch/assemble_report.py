# -*- coding: utf-8 -*-
"""scratch: auto tables + hand-written sections -> one text (scratch work/energy_report.txt; optional destination as argv[1])."""
import io, os, sys
SPD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SPD)
import report_hand as H
W = os.path.join(SPD, "work")
auto = io.open(os.path.join(W, "report_auto.md"), encoding="utf-8").read()
c8 = io.open(os.path.join(W, "report_c8.md"), encoding="utf-8").read()
NL = chr(10)
txt = auto + H.H34 + NL + c8 + H.H67
io.open(os.path.join(W, "energy_report.txt"), "w", encoding="utf-8").write(txt)
print(len(txt), txt.count(NL))
if len(sys.argv) > 1:
    io.open(sys.argv[1], "w", encoding="utf-8").write(txt)
    print("wrote", sys.argv[1])
