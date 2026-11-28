# -*- coding: utf-8 -*-
from vc import *
CANNON = "armored-arcade-cannon-low-report-and-hull-ring"; SCATTER = "pump-scattergun-close-dry-report"; CONC = "close-concussion-wave"; REVOLVER = "heavy-frame-revolver-close-dry-report"
PLATE = "armor-plate-dropped-on-a-padded-mat"; CRACK = "armor-break-dry-crack-and-scrape"; LATCH = "armored-target-defeated-panel-latch"; HATCH = "armored-hatch-latch-dogs-engage"; CARDOOR = "car-door-shut-inside"
S = {"name": "hit_taken", "label": "当てられた", "group": "hit", "pri": 1, "target_lufs": -16.25, "lpf_hz": 7000, "len_ms": 232, "rate_hz": 6,
     "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def mk(sg=0.0, sf=60, so=0.0, hf=(215,), ho=(3.0,), hg=-3.0, md=70, mlen=70, mfade=30, dg=-4.0, dp=8, dd=30, dlpf=600, pg=-8.0, pp=3, cg=-10.0, chold=30, cd=14, kg=-8.0, khpf=600,
       xg=-2.0, xhpf=1500, xd=60, lg=-8.0, lhpf=1200, ld=50, wet=-11.0, t60=200, rhpf=350, rlpf=5000, L=232, gate=25, harm=-12.0, drive=1.0, h2=0.08, order=0, base=SCATTER, var=(CONC, CANNON), vst=1.0, rgn=-40.0, rsrc=CANNON, rl=150, rh=40, rdc=14, rvst=2.5, rpitch=0):
    hull = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": h2, "attack_ms": 1.0, "off_ms": o, "gain_db": hg} for f, o in zip(hf, ho)]
    sub = {"role": "body", "syn": "sub", "f0": sf, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": 0.3, "drive": 0.5, "attack_ms": 2.0, "off_ms": so, "gain_db": sg}
    tick = {"role": "core", "src": base, "var": list(var), "trim_ms": [0, 40], "hpf": khpf, "lpf": 5000, "decay_ms": 5, "fade_out_ms": 12, "gain_db": kg}
    lows = {"role": "core", "src": base, "var": list(var), "trim_ms": [0, 110], "lpf": 450, "hold_ms": chold, "decay_ms": cd, "fade_out_ms": 25, "gain_db": cg}
    door = {"role": "body", "src": CARDOOR, "trim_ms": [23, 180], "pitch_st": dp, "lpf": dlpf, "hold_ms": 10, "decay_ms": dd, "fade_out_ms": 30, "var_st": vst, "gain_db": dg}
    plate = {"role": "body", "src": PLATE, "trim_ms": [80, 260], "pitch_st": pp, "lpf": 900, "hold_ms": 10, "decay_ms": 40, "fade_out_ms": 30, "var_st": vst, "gain_db": pg}
    crack = {"role": "top", "src": CRACK, "trim_ms": [0, 200], "hpf": xhpf, "decay_ms": xd, "fade_out_ms": 40, "gain_db": xg}
    latch = {"role": "top", "src": LATCH, "trim_ms": [0, 200], "hpf": lhpf, "decay_ms": ld, "fade_out_ms": 40, "gain_db": lg}
    rsub = {"role": "body", "src": rsrc, "trim_ms": [0, 130], "pitch_st": rpitch, "lpf": rl, "hold_ms": rh, "decay_ms": rdc, "fade_out_ms": 30, "var_st": rvst, "gain_db": rgn}
    subs = ([sub] if sg > -30 else []) + ([rsub] if rgn > -30 else [])
    layers = [tick, lows] + hull + subs + [door, plate, crack, latch]
    if order == 1: layers = [tick, lows, door] + hull + subs + [plate, crack, latch]
    if order == 2: layers = [tick, lows] + subs + [plate] + hull + [door, crack, latch]
    if order == 3: layers = [tick, lows, crack, latch] + subs + hull + [door, plate]
    return {"layers": layers,
            "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 10, "hpf": rhpf, "lpf": rlpf},
            "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": gate, "drive": drive}, "post": {}}
if __name__ == "__main__":
    b = {"sg": 0, "sf": 58, "so": 1.83, "hf": [215], "ho": [3.32], "hg": -0.7, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 600, "pg": -7.5, "pp": 3, "cg": -11.8, "kg": -7.2, "khpf": 600, "xg": 1, "xhpf": 900, "xd": 80, "lg": -5, "lhpf": 2000, "ld": 110, "wet": -8, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.0, "order": 0, "vst": 1.5}
    for tag, k in (("rsub0 sg-6", dict(rgn=0, sg=-6)), ("rsub0 nosyn", dict(rgn=1, sg=-40)), ("rsub CONC", dict(rgn=1, sg=-40, rsrc=CONC)), ("rsub0 sg-3", dict(rgn=-2, sg=-3))):
        R, wc, sc, ys = ev3(S, mk(**dict(b, **k))); line(tag, R, wc)
