# -*- coding: utf-8 -*-
from vc import *
CANNON = "armored-arcade-cannon-low-report-and-hull-ring"; SCATTER = "pump-scattergun-close-dry-report"; AUTOCAN = "mounted-arcade-autocannon-close-dry-report"
ANVIL = "blacksmith-anvil-strike"; HATCH = "armored-hatch-latch-dogs-engage"; LATCH = "armored-target-defeated-panel-latch"; CRACK = "armor-break-dry-crack-and-scrape"; PANEL = "arcade-ricochet-on-hanging-steel-panel"
S = {"name": "hit_dealt", "label": "当てた", "group": "hit", "pri": 2, "target_lufs": -23.5, "lpf_hz": 9000, "len_ms": 200, "rate_hz": 8,
     "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def mk(hf=(190, 266), ho=(1.5, 1.5), hg=-3.0, sg=-3.0, sf=72, so=0.0, md=200, mlen=62, mfade=30, kg=-6, cg=-10, chold=20, cd=12, clpf=450,
       ag=-3, ahpf=1200, ad=45, tg=-6, thpf=1500, td=45, tsrc=HATCH, rg=-12, rf=2300, rd=55, wet=-14, t60=180, rhpf=500, rlpf=7000, L=198, gate=20, harm=-12, drive=0.6, h2=0.08, order=0, khpf=350):
    hull = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": h2, "attack_ms": 1.0, "off_ms": o, "gain_db": hg} for f, o in zip(hf, ho)]
    sub = {"role": "body", "syn": "sub", "f0": sf, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": 0.25, "drive": 0.4, "attack_ms": 2.0, "off_ms": so, "gain_db": sg}
    tick = {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 40], "hpf": khpf, "lpf": 7000, "decay_ms": 4, "fade_out_ms": 12, "gain_db": kg}
    lows = {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 90], "lpf": clpf, "hold_ms": chold, "decay_ms": cd, "fade_out_ms": 20, "gain_db": cg}
    anv = {"role": "top", "src": ANVIL, "trim_ms": [24, 200], "hpf": ahpf, "decay_ms": ad, "fade_out_ms": 30, "gain_db": ag}
    top = {"role": "top", "src": tsrc, "trim_ms": [0, 190], "hpf": thpf, "decay_ms": td, "fade_out_ms": 30, "gain_db": tg}
    ring = {"role": "top", "syn": "ring", "f": rf, "ratios": [1.0, 1.31, 1.72, 2.36], "decay_ms": rd, "len_ms": 190, "fade_out_ms": 40, "spread": 0.04, "gain_db": rg}
    layers = [tick, lows] + hull + [sub, anv, top, ring]
    if order == 1: layers = [tick, lows, anv] + hull + [sub, top, ring]
    if order == 2: layers = [tick, lows, sub] + hull + [anv, top, ring]
    if order == 3: layers = [tick, lows, top, anv] + hull[::-1] + [sub, ring]
    return {"layers": layers,
            "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 8, "hpf": rhpf, "lpf": rlpf},
            "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": gate, "drive": drive}, "post": {}}
if __name__ == "__main__":
    for tag, k in (("base", {}), ("tops+3", dict(ag=0, tg=-3, rg=-9)), ("sub+2 hull-1", dict(sg=-1, hg=-4, ag=0, tg=-3, rg=-9))):
        R, wc, sc, ys = ev3(S, mk(**k)); line(tag, R, wc)
