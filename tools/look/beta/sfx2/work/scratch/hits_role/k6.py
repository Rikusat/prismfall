from lab import run
from k5 import *
if __name__ == "__main__":
    run("tA6", S, tA5(harm=-9, drive=1.0, cg=-7, tg=-5), True)
    run("tA6 hd42", S, tA5(harm=-9, drive=1.0, cg=-7, tg=-5, hd=42, sd=30, hg=-2.5), True)
