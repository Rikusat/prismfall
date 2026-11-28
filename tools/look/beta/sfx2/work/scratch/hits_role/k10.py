from lab import run
from k9 import *
if __name__ == "__main__":
    run("tA10", S, mk2(0, (14, 26), 8, 34), True)
    run("tA10 hg-3.5 sg0.5", S, mk2(0, (14, 26), 8, 34, hg=-3.5, sg=0.5), True)
