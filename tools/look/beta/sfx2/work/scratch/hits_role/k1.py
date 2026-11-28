from lab import run
from hits_gen import *
from d9 import PLATE, CARDOOR, ESB, BEI, CBLAST, ICB, LATCH, CRACK
S = {"name": "hit_taken", "label": "当てられた", "group": "hit", "pri": 1, "target_lufs": -16, "lpf_hz": 7000, "len_ms": 290,
     "rate_hz": 6, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def hull(fs_, g, d, offs, h2=0.15, L=230):
    return [{"role": "body", "syn": "sub", "f0": f, "decay_ms": d, "len_ms": L, "h2": h2, "attack_ms": 1.0, "off_ms": o, "gain_db": g} for f, o in zip(fs_, offs)]
def tA(kg=-3, cg=-3, hg=-3, hf=(176, 216, 262), ho=(1.0, 2.2, 3.4), hd=50, sg=-4, sf=58, sd=36, tg=-10, wet=-17, L=296, harm=-10, drive=0.0, t60=240, gate=20, post=None, clpf=1200, chold=30, cd=26):
    return {"layers": [
        {"role": "core", "src": CONC, "var": [SCATTER, CANNON], "trim_ms": [0, 40], "hpf": 300, "lpf": 5000, "decay_ms": 5, "gain_db": kg},
        {"role": "core", "src": CONC, "var": [SCATTER, CANNON], "trim_ms": [0, 180], "lpf": clpf, "hold_ms": chold, "decay_ms": cd, "gain_db": cg}]
        + hull(hf, hg, hd, ho) + [
        {"role": "body", "syn": "sub", "f0": sf, "f1": sf * 0.86, "glide_ms": 30, "decay_ms": sd, "len_ms": 170, "h2": 0.3, "drive": 0.5, "off_ms": 1.0, "gain_db": sg},
        {"role": "top", "src": PLATE, "trim_ms": [80, 300], "hpf": 400, "decay_ms": 70, "gain_db": tg},
        {"role": "top", "syn": "ring", "f": 430, "decay_ms": 110, "len_ms": 280, "spread": 0.04, "gain_db": tg - 4}],
        "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 10, "hpf": 350, "lpf": 4500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": gate, "drive": drive}, "post": post or {}}
if __name__ == "__main__":
    run("tA", S, tA(), True)
    run("tA drive1.5", S, tA(drive=1.5), False)
