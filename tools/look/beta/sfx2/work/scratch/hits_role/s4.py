from lab import run
from s3 import *
def sB(jg=-2, rg=-3, bg=-3, sg=-9, cg=-12, kg=-12, wet=-12, L=236, harm=-8):
    return {"layers": [
        {"role": "core", "src": JAR, "var": [WIN, "glass-wall-collapse"], "trim_ms": [0, 230], "decay_ms": 60, "lpf": 9000, "gain_db": jg},
        {"role": "body", "src": ROCK, "trim_ms": [0, 200], "pitch_st": -14, "decay_ms": 60, "var_st": 1.0, "gain_db": rg},
        {"role": "body", "src": CBLAST, "trim_ms": [0, 150], "lpf": 300, "hold_ms": 22, "decay_ms": 28, "var_st": 1.2, "gain_db": bg},
        {"role": "body", "syn": "sub", "f0": 66, "f1": 58, "glide_ms": 25, "decay_ms": 28, "len_ms": 130, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "syn": "ring", "f": 2150, "ratios": [1.0, 1.47, 2.09, 2.56], "decay_ms": 80, "len_ms": 220, "spread": 0.05, "gain_db": cg},
        {"role": "top", "syn": "crackle", "rate": 300, "band": [3000, 8000], "decay_ms": 70, "len_ms": 200, "off_ms": 10, "gain_db": kg}],
        "room": {"t60_ms": 220, "wet_db": wet, "pre_ms": 10, "hpf": 400, "lpf": 5500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20}, "post": {"harsh_cut_db": 3}}
def sC(cg=0, sg=-8, ng=-8, tg=-7, wet=-12, L=236, harm=-8, cd=40):
    return {"layers": [
        {"role": "core", "src": SCB, "var": [CBLAST, ICB], "trim_ms": [0, 220], "hold_ms": 10, "decay_ms": cd, "lpf": 5000, "gain_db": cg},
        {"role": "body", "syn": "sub", "f0": 70, "f1": 60, "glide_ms": 25, "decay_ms": 30, "len_ms": 140, "h2": 0.35, "drive": 0.6, "gain_db": sg},
        {"role": "body", "syn": "noise", "band": [300, 1400], "decay_ms": 65, "len_ms": 220, "attack_ms": 1.0, "gain_db": ng},
        {"role": "top", "src": TILE, "trim_ms": [2, 240], "hpf": 1500, "decay_ms": 90, "gain_db": tg},
        {"role": "top", "syn": "crackle", "rate": 220, "band": [2500, 7500], "decay_ms": 80, "len_ms": 210, "off_ms": 15, "gain_db": -13}],
        "room": {"t60_ms": 230, "wet_db": wet, "pre_ms": 10, "hpf": 400, "lpf": 5500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20}, "post": {}}
if __name__ == "__main__":
    run("sB", S, sB(), False)
    run("sC", S, sC(), False)
