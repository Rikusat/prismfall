from lab import run
from k5 import *
def tAf(**k):
    d = dict(harm=-9, drive=1.0, cg=-7, tg=-5, ho=(1.0, 2.2, 5.2), hg=-3.2, xg=2)
    d.update(k)
    return tA5(**d)
def tB(dg=0, cg=-4, sg=-2, ag=-4, xg=0, wet=-16, L=296, harm=-8, drive=1.0, dp=6):
    # 機体の中で聞く打撃 = 車の扉を閉める録音（室内の胴）を芯に + 砲の録音の低域 + 装甲板
    return {"layers": [
        {"role": "core", "src": "car-door-shut-inside", "trim_ms": [23, 260], "pitch_st": dp, "hold_ms": 12, "decay_ms": 40, "var_st": 1.0, "gain_db": dg},
        {"role": "body", "src": CANNON, "var": [REVOLVER, CONC], "trim_ms": [0, 180], "lpf": 900, "hold_ms": 30, "decay_ms": 28, "gain_db": cg},
        {"role": "body", "syn": "sub", "f0": 60, "f1": 52, "glide_ms": 30, "decay_ms": 34, "len_ms": 170, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "src": PLATE, "trim_ms": [80, 300], "hpf": 400, "decay_ms": 70, "gain_db": ag},
        {"role": "top", "src": CRACK, "trim_ms": [0, 200], "hpf": 1500, "decay_ms": 45, "gain_db": xg}],
        "room": {"t60_ms": 240, "wet_db": wet, "pre_ms": 10, "hpf": 350, "lpf": 4500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20, "drive": drive}, "post": {}}
def tC(eg=-2, bg=0, sg=-4, wg=-12, kg=-6, wet=-15, L=296, harm=-6, drive=1.0):
    # エネルギーの盾に当たる録音を芯に + 室内の爆圧の録音の低域 + 電気の弾け
    return {"layers": [
        {"role": "core", "src": "energy-shield-block", "trim_ms": [8, 280], "decay_ms": 60, "gain_db": eg},
        {"role": "body", "src": "indoor-concussion-blast", "var": [CONC, "compact-blast"], "trim_ms": [0, 200], "lpf": 320, "hold_ms": 34, "decay_ms": 26, "gain_db": bg},
        {"role": "body", "syn": "sub", "f0": 62, "f1": 54, "glide_ms": 30, "decay_ms": 34, "len_ms": 170, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "syn": "crackle", "rate": 420, "band": [1800, 6000], "decay_ms": 50, "len_ms": 180, "gain_db": kg},
        {"role": "top", "src": "energy-shield-collapse", "trim_ms": [140, 380], "hpf": 600, "decay_ms": 80, "gain_db": wg}],
        "room": {"t60_ms": 240, "wet_db": wet, "pre_ms": 10, "hpf": 350, "lpf": 4500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20, "drive": drive}, "post": {}}
if __name__ == "__main__":
    import sys
    w = sys.argv[1] if len(sys.argv) > 1 else "ABC"
    if "A" in w: run("tAf", S, tAf(), True)
    if "B" in w: run("tB", S, tB(), False)
    if "C" in w: run("tC", S, tC(), False)
