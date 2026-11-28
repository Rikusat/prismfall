from lab import run
import d9, d13, s3, s6, k1, k11, k13, q1, q3, q4, z1, z5
if __name__ == "__main__":
    run("dealt B", d9.S, d13.B3(pt=83, ct=23, rg=-5, rd=100, at=27), False)
    run("taken B", k1.S, k11.tB(sg=-10, cg=-5, harm=-3, dp=8, xg=-5, drive=2.0, ag=-6), False)
    run("taken C", k1.S, k13.tC3(et=12, bg=-4, sg=-9, eg=0, kg=-2, harm=-4), False)
    run("kill B", q1.S, q4.qB(harm=-4, cg=-1), False)
    run("kill C", q1.S, q4.qC(harm=-2, sg=-9), False)
    run("killed B", z1.S, z5.zB(xg=-1, cg=-8, bg=2), False)
    run("killed C", z1.S, z5.zC(sg=-9, harm=0, ng=-7), False)
