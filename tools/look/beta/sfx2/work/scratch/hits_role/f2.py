from lab import run
import sys, io
_o = sys.stdout; sys.stdout = io.StringIO()
import d9, d13, k1, k13
sys.stdout = _o
run("dealt C", d9.S, d9.mkC(eg=-2, tg=-6, kg=-10, wet=-14, harm=-3, bd=30), True)
run("dealt B", d9.S, d13.B3(pt=83, ct=23, rg=-5, rd=100, at=27), True)
run("taken C", k1.S, k13.tC3(et=12, bg=-4, sg=-9, eg=0, kg=-2, harm=-4), True)
