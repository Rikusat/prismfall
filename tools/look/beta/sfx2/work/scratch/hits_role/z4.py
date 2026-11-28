from lab import run
from z3 import *
if __name__ == "__main__":
    run("zA4 d0.8", S, zA3(drive=0.8, jg=3, xg=0, gg=-2, lf=(176, 222, 268), lg=-2, sg=-3, wg=-12, harm=-4, ig=-3), False)
    run("zA4 d1.2 sg-2", S, zA3(drive=1.2, jg=3, xg=0, gg=-2, lf=(176, 222, 268), lg=-1, sg=-2, wg=-14, harm=-4, ig=-4, ld=50, sd=60), False)
