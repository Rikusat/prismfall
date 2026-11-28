from lab import run
import hits_gen as G
from hits_gen import *
S = G.hit_dealt()
def mk(cg=-5, clpf=320, chold=30, cd=22, hg=0, hf=195, hd=48, hr=(1.0, 1.21, 1.38), tg=-9, rg=-15, wet=-17, L=245, harm=-12, t60=200, td=60, kg=0, kd=4, khpf=350, klpf=6000, sg=-8, sf=72, sd=30):
    c = {"layers": [
             {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 40], "hpf": khpf, "lpf": klpf, "decay_ms": kd, "gain_db": kg},
             {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 150], "lpf": clpf, "hold_ms": chold, "decay_ms": cd, "gain_db": cg},
             {"role": "body", "syn": "ring", "f": hf, "ratios": list(hr), "decay_ms": hd, "len_ms": 200, "spread": 0.05, "gain_db": hg},
             {"role": "body", "syn": "sub", "f0": sf, "f1": sf*0.88, "glide_ms": 25, "decay_ms": sd, "len_ms": 140, "h2": 0.25, "drive": 0.4, "gain_db": sg},
             {"role": "top", "src": ANVIL, "trim_ms": [18, 240], "hpf": 500, "decay_ms": td, "gain_db": tg},
             {"role": "top", "syn": "ring", "f": 690, "decay_ms": 80, "len_ms": 220, "spread": 0.04, "gain_db": rg},
         ],
         "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40},
         "post": {}}
    return c
if __name__ == "__main__":
    run("base", S, mk(), True)
    run("tops+3", S, mk(tg=-6, rg=-12), True)
