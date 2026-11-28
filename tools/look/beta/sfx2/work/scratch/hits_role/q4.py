from lab import run
from q3 import *
LATCH = "armored-target-defeated-panel-latch"
def qB(xg=0, pg=-4, cg=-2, sg=-4, gg=-2, rg=-8, wet=-11, L=500, harm=-8, drive=0.8):
    return {"layers": [
        {"role": "core", "src": CRACK, "trim_ms": [0, 341], "gain_db": xg},
        {"role": "core", "src": LATCH, "trim_ms": [0, 300], "decay_ms": 90, "gain_db": pg},
        {"role": "body", "src": CANNON, "trim_ms": [0, 260], "lpf": 500, "hold_ms": 30, "decay_ms": 45, "gain_db": cg},
        {"role": "body", "syn": "sub", "f0": 64, "f1": 55, "glide_ms": 30, "decay_ms": 42, "len_ms": 200, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "src": GWC, "trim_ms": [2, 480], "hpf": 2500, "decay_ms": 150, "gain_db": gg},
        {"role": "top", "syn": "ring", "f": 2600, "ratios": [1.0, 1.34, 1.83], "decay_ms": 170, "len_ms": 480, "spread": 0.03, "gain_db": rg}],
        "room": {"t60_ms": 420, "wet_db": wet, "pre_ms": 12, "hpf": 500, "lpf": 7000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 25, "drive": drive}, "post": {}}
def qC(ig=0, jg=-2, sg=-6, rg=-6, wet=-11, L=520, harm=-6, drive=0.8, it=176):
    return {"layers": [
        {"role": "core", "src": ICE, "trim_ms": [it, 700], "hold_ms": 40, "decay_ms": 70, "lpf": 3000, "gain_db": ig},
        {"role": "body", "syn": "sub", "f0": 60, "f1": 52, "glide_ms": 30, "decay_ms": 42, "len_ms": 200, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "src": JAR, "trim_ms": [0, 440], "hpf": 1500, "gain_db": jg},
        {"role": "top", "syn": "ring", "f": 2500, "ratios": [1.0, 1.34, 1.83, 2.41], "decay_ms": 180, "len_ms": 500, "spread": 0.03, "gain_db": rg},
        {"role": "top", "syn": "crackle", "rate": 160, "band": [3000, 9000], "decay_ms": 160, "len_ms": 420, "off_ms": 30, "gain_db": -12}],
        "room": {"t60_ms": 420, "wet_db": wet, "pre_ms": 12, "hpf": 500, "lpf": 7000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 25, "drive": drive}, "post": {}}
if __name__ == "__main__":
    run("qA3 rd190", S, qA3(lg=-1.5, ub=-4.5, wg=0, r1=-3, r2=-5, drive=0.8, rd=190), False)
    run("qB", S, qB(), False)
    run("qC", S, qC(), False)
