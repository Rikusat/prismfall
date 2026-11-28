from lab import run
import hits_gen as G
from hits_gen import *
from d7 import S
PLATE = "armor-plate-dropped-on-a-padded-mat"; LATCH = "armored-target-defeated-panel-latch"; HATCH = "armored-hatch-latch-dogs-engage"; CRACK = "armor-break-dry-crack-and-scrape"
CARDOOR = "car-door-shut-inside"; ESB = "energy-shield-block"; BEI = "bright-energy-impact-on-armor"; CBLAST = "compact-blast"; ICB = "indoor-concussion-blast"
def hull(fs_, g, d, h2=0.12, L=190, off=0):
    return [{"role": "body", "syn": "sub", "f0": f, "decay_ms": d, "len_ms": L, "h2": h2, "attack_ms": 1.0, "off_ms": off, "gain_db": g} for f in fs_]
def mkA(off=2, hg=-3, hf=(190, 228, 266), hd=42, sg=-6, tg=-5, rg=-11, kg=0, cg=-6, wet=-17, L=245, harm=-12):
    return {"layers": [
             {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 40], "hpf": 350, "lpf": 6000, "decay_ms": 4, "gain_db": kg},
             {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 150], "lpf": 1400, "hold_ms": 25, "decay_ms": 22, "gain_db": cg}]
             + hull(hf, hg, hd, off=off) + [
             {"role": "body", "syn": "sub", "f0": 72, "f1": 63, "glide_ms": 25, "decay_ms": 30, "len_ms": 140, "h2": 0.25, "drive": 0.4, "gain_db": sg},
             {"role": "top", "src": ANVIL, "trim_ms": [18, 240], "hpf": 500, "decay_ms": 60, "gain_db": tg},
             {"role": "top", "syn": "ring", "f": 690, "decay_ms": 80, "len_ms": 220, "spread": 0.04, "gain_db": rg}],
         "room": {"t60_ms": 200, "wet_db": wet, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40}, "post": {}}
def mkB(ag=-6, lg=-8, pg=0, dg=-3, sg=-8, tg=-14, pp=5, dp=7, wet=-17, L=245, harm=-10, pd=34):
    return {"layers": [
             {"role": "core", "src": ANVIL, "trim_ms": [18, 240], "hpf": 300, "decay_ms": 55, "gain_db": ag},
             {"role": "core", "src": LATCH, "var": [HATCH, CRACK], "trim_ms": [0, 120], "decay_ms": 30, "gain_db": lg},
             {"role": "body", "src": PLATE, "trim_ms": [75, 260], "pitch_st": pp, "lpf": 600, "hold_ms": 15, "decay_ms": pd, "var_st": 1.0, "gain_db": pg},
             {"role": "body", "src": CARDOOR, "trim_ms": [17, 200], "pitch_st": dp, "lpf": 500, "hold_ms": 10, "decay_ms": pd, "var_st": 1.0, "gain_db": dg},
             {"role": "body", "syn": "sub", "f0": 74, "f1": 65, "glide_ms": 25, "decay_ms": 30, "len_ms": 140, "h2": 0.25, "drive": 0.4, "gain_db": sg},
             {"role": "top", "src": PANEL, "trim_ms": [0, 220], "hpf": 1500, "decay_ms": 55, "gain_db": tg}],
         "room": {"t60_ms": 190, "wet_db": wet, "pre_ms": 6, "hpf": 450, "lpf": 5500},
         "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40}, "post": {}}
def mkC(eg=-4, bg=0, tg=-9, kg=-13, wet=-16, L=245, harm=-5, bl=330, bh=25, bd=24):
    return {"layers": [
             {"role": "core", "src": ESB, "trim_ms": [8, 200], "decay_ms": 40, "gain_db": eg},
             {"role": "body", "src": CBLAST, "var": [CONC, ICB], "trim_ms": [0, 150], "lpf": bl, "hold_ms": bh, "decay_ms": bd, "gain_db": bg},
             {"role": "top", "src": BEI, "trim_ms": [28, 230], "hpf": 500, "decay_ms": 50, "gain_db": tg},
             {"role": "top", "syn": "crackle", "rate": 500, "band": [2200, 7000], "decay_ms": 35, "len_ms": 120, "gain_db": kg}],
         "room": {"t60_ms": 200, "wet_db": wet, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40}, "post": {}}
if __name__ == "__main__":
    import sys
    w = sys.argv[1] if len(sys.argv) > 1 else "ABC"
    if "A" in w: run("A off2", S, mkA(), True)
    if "B" in w: run("B", S, mkB(), True)
    if "C" in w: run("C", S, mkC(), True)
