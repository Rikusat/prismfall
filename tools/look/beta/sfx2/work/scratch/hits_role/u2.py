from u1 import show, S
from hits_gen import *
PLATE = "armor-plate-dropped-on-a-padded-mat"; CRACK = "armor-break-dry-crack-and-scrape"
def tP(hf=(190, 270), ho=(2.0, 2.0), hg=-3, md=120, mlen=78, mfade=34, sg=-2, sf=58, so=2.0, kg=-10, cg=-10, chold=40, cd=14, tg=-5, xg=-1, xd=80, rg=None, wet=-17, L=296, harm=-9, drive=1.0, t60=240, post=None, ha=1.0, h2=0.15):
    hull = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": h2, "attack_ms": ha, "off_ms": o, "gain_db": hg} for f, o in zip(hf, ho)]
    return {"layers": [
        {"role": "core", "src": SCATTER, "var": [CONC, CANNON], "trim_ms": [0, 40], "hpf": 300, "lpf": 5000, "decay_ms": 5, "gain_db": kg},
        {"role": "core", "src": SCATTER, "var": [CONC, CANNON], "trim_ms": [0, 180], "lpf": 1200, "hold_ms": chold, "decay_ms": cd, "gain_db": cg}]
        + hull + [
        {"role": "body", "syn": "sub", "f0": sf, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": 0.3, "drive": 0.5, "attack_ms": 2.0, "off_ms": so, "gain_db": sg},
        {"role": "top", "src": PLATE, "trim_ms": [80, 300], "hpf": 400, "decay_ms": 70, "gain_db": tg},
        {"role": "top", "syn": "ring", "f": 430, "decay_ms": 110, "len_ms": 280, "spread": 0.04, "gain_db": (tg - 4) if rg is None else rg},
        {"role": "top", "src": CRACK, "trim_ms": [0, 220], "hpf": 1500, "decay_ms": xd, "gain_db": xg}],
        "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 10, "hpf": 350, "lpf": 4500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20, "drive": drive}, "post": post or {}}
if __name__ == "__main__":
    show("tP base", tP())
    show("tP 3 modes 186/236/286", tP(hf=(186, 236, 286), ho=(2.0, 2.0, 2.0), hg=-4.5))
    show("tP md200 mlen70", tP(md=200, mlen=72, mfade=30))
