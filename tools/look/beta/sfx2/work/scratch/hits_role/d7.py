from lab import run
import hits_gen as G
from hits_gen import *
S = G.hit_dealt()
def hull(fs_, g, d, h2=0.12, L=190, drive=0.0):
    return [{"role": "body", "syn": "sub", "f0": f, "decay_ms": d, "len_ms": L, "h2": h2, "drive": drive, "attack_ms": 1.0, "gain_db": g} for f in fs_]
def mk(cg=-6, clpf=1400, chold=25, cd=22, hg=-3, hf=(176, 218, 262), hd=50, tg=-7, rg=-12, wet=-17, L=245, harm=-12, t60=200, td=60, kg=0, kd=4, khpf=350, klpf=6000, sg=-7, sf=72, sd=30, core=CANNON, var=(SCATTER, AUTOCAN), post=None, tsrc=ANVIL, ttrim=(18, 240)):
    c = {"layers": [
             {"role": "core", "src": core, "var": list(var), "trim_ms": [0, 40], "hpf": khpf, "lpf": klpf, "decay_ms": kd, "gain_db": kg},
             {"role": "core", "src": core, "var": list(var), "trim_ms": [0, 150], "lpf": clpf, "hold_ms": chold, "decay_ms": cd, "gain_db": cg}]
             + hull(hf, hg, hd) + [
             {"role": "body", "syn": "sub", "f0": sf, "f1": sf*0.88, "glide_ms": 25, "decay_ms": sd, "len_ms": 140, "h2": 0.25, "drive": 0.4, "gain_db": sg},
             {"role": "top", "src": tsrc, "trim_ms": list(ttrim), "hpf": 500, "decay_ms": td, "gain_db": tg},
             {"role": "top", "syn": "ring", "f": 690, "decay_ms": 80, "len_ms": 220, "spread": 0.04, "gain_db": rg},
         ],
         "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40},
         "post": post or {}}
    return c
if __name__ == "__main__":
    import sys
    run("base", S, mk(), True)
    run("hg-1 sg-5 cg-8", S, mk(hg=-1, sg=-5, cg=-8), True)
