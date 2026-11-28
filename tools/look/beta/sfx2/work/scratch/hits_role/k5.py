from lab import run
from hits_gen import *
from d9 import PLATE, CRACK
from k1 import S
def tA5(kg=-8, cg=-6, hg=-3, hf=(196, 232, 268), ho=(1.0, 2.2, 3.4), hd=46, ha=1.0, sg=1, sf=58, sd=34, tg=-4, xg=1, wet=-17, L=296, harm=-6, drive=0.6, t60=240,
        base=SCATTER, var=(CONC, CANNON), clpf=1200, chold=30, cd=26, xhpf=1500, post=None):
    hull = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": hd, "len_ms": 230, "h2": 0.15, "attack_ms": ha, "off_ms": o, "gain_db": hg} for f, o in zip(hf, ho)]
    return {"layers": [
        {"role": "core", "src": base, "var": list(var), "trim_ms": [0, 40], "hpf": 300, "lpf": 5000, "decay_ms": 5, "gain_db": kg},
        {"role": "core", "src": base, "var": list(var), "trim_ms": [0, 180], "lpf": clpf, "hold_ms": chold, "decay_ms": cd, "gain_db": cg}]
        + hull + [
        {"role": "body", "syn": "sub", "f0": sf, "f1": sf * 0.86, "glide_ms": 30, "decay_ms": sd, "len_ms": 170, "h2": 0.3, "drive": 0.5, "off_ms": 1.0, "gain_db": sg},
        {"role": "top", "src": PLATE, "trim_ms": [80, 300], "hpf": 400, "decay_ms": 70, "gain_db": tg},
        {"role": "top", "syn": "ring", "f": 430, "decay_ms": 110, "len_ms": 280, "spread": 0.04, "gain_db": tg - 4},
        {"role": "top", "src": CRACK, "trim_ms": [0, 200], "hpf": xhpf, "decay_ms": 45, "gain_db": xg}],
        "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 10, "hpf": 350, "lpf": 4500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20, "drive": drive}, "post": post or {}}
if __name__ == "__main__":
    run("tA5", S, tA5(), True)
    run("tA5 ha3", S, tA5(ha=3.0, kg=-10), True)
