from lab import run
from z3 import *
def zB(xg=2, bg=0, sg=-4, cg=-4, og=-8, gg=-4, t0=115, wet=-12, L=600, harm=-4, drive=1.2):
    # 機体が壊れる = 装甲の割れ（頭）→ 砲の録音の低い打撃 + 車の衝突の金属とガラス → 盾の過負荷の落ち（沈む）
    return {"layers": [
        {"role": "core", "src": CRACK, "trim_ms": [0, 320], "lpf": 6000, "gain_db": xg},
        {"role": "core", "src": "car-crash-metal-glass", "trim_ms": [40, 560], "off_ms": t0 - 20, "hpf": 250, "lpf": 6000, "decay_ms": 160, "hold_ms": 60, "gain_db": cg},
        {"role": "body", "src": CANNON, "trim_ms": [0, 300], "lpf": 450, "pitch_st": 4, "hold_ms": 30, "decay_ms": 55, "off_ms": t0, "gain_db": bg},
        {"role": "body", "syn": "sub", "f0": 58, "f1": 47.5, "glide_ms": 120, "decay_ms": 60, "len_ms": 380, "h2": 0.3, "drive": 0.5, "attack_ms": 8.0, "off_ms": t0, "gain_db": sg},
        {"role": "body", "src": "energy-shield-overload-collapse", "trim_ms": [330, 800], "lpf": 900, "off_ms": t0 + 40, "fade_in_ms": 40, "decay_ms": 140, "gain_db": og},
        {"role": "top", "src": GWC, "trim_ms": [2, 480], "hpf": 1800, "decay_ms": 150, "off_ms": t0 - 10, "gain_db": gg}],
        "room": {"t60_ms": 500, "wet_db": wet, "pre_ms": 14, "hpf": 400, "lpf": 5000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 60, "drive": drive}, "post": {"limit_max_db": 9}}
def zC(xg=0, bg=0, sg=-5, ng=-10, jg=-2, t0=110, wet=-12, L=600, harm=-3, drive=1.2):
    # 爆圧が芯 = 結晶の割れ（頭）→ ガラスごしの爆発の録音の低い山 → 自作の低い雑音が沈む
    return {"layers": [
        {"role": "core", "src": JAR, "trim_ms": [0, 440], "lpf": 7000, "gain_db": xg},
        {"role": "core", "src": "explosion-through-plate-glass-shower", "trim_ms": [40, 640], "off_ms": t0 - 20, "lpf": 2500, "hold_ms": 60, "decay_ms": 120, "gain_db": bg},
        {"role": "body", "syn": "sub", "f0": 60, "f1": 49, "glide_ms": 120, "decay_ms": 60, "len_ms": 380, "h2": 0.35, "drive": 0.6, "attack_ms": 8.0, "off_ms": t0, "gain_db": sg},
        {"role": "body", "syn": "noise", "band": [70, 420], "decay_ms": 170, "len_ms": 460, "attack_ms": 30.0, "off_ms": t0 + 20, "gain_db": ng},
        {"role": "top", "src": WIN, "trim_ms": [0, 480], "hpf": 2000, "decay_ms": 140, "off_ms": t0 - 10, "gain_db": jg}],
        "room": {"t60_ms": 500, "wet_db": wet, "pre_ms": 14, "hpf": 400, "lpf": 5000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 60, "drive": drive}, "post": {"limit_max_db": 9}}
def zAf(**k):
    d = dict(drive=1.2, jg=3, xg=0, gg=-2, lf=(176, 222, 268), lg=-0.5, sg=-1.5, wg=-12, harm=-4, ig=-6, ld=50, sd=60)
    d.update(k)
    return zA3(**d)
if __name__ == "__main__":
    run("zAf", S, zAf(), False)
    run("zB", S, zB(), False)
    run("zC", S, zC(), False)
