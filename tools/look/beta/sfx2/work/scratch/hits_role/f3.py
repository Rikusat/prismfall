from lab import run
import sys, io
_o = sys.stdout; sys.stdout = io.StringIO()
import z1, z5
sys.stdout = _o
run("killed A", z1.S, z5.zAf(), False)
run("killed B", z1.S, z5.zB(xg=-1, cg=-8, bg=2), False)
run("killed C", z1.S, z5.zC(sg=-9, harm=0, ng=-7), False)
