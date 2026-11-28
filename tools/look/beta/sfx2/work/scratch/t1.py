# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
spec = {"name": "shot_assault", "target_lufs": -23.5, "lpf_hz": 11000, "pri": 3, "jitter": {"pitch_pct": 4, "vol_db": 1.0}}
def A(sub_g=-6, core_decay=30, f0=64, h2=0.3, h3=0.0, harm=-8, core_hpf=0, top_g=-10, cr_g=-12, wet=-14, L=190, core_trim=(0,140), drive=0.5, sub_decay=22, kn_g=-3, kn_f=205, kn_h2=0.5, kn_decay=20, core_g=0, core_lpf=0):
    layers = [
        {"role": "core", "src": "arcade-drum-fed-support-gun-close-dry-report", "trim_ms": list(core_trim), "hold_ms": 8, "decay_ms": core_decay, "gain_db": core_g, "hpf": core_hpf, "lpf": core_lpf},
        {"role": "body", "syn": "sub", "f0": f0, "f1": f0*0.9, "glide_ms": 30, "decay_ms": sub_decay, "len_ms": 110, "h2": h2, "h3": h3, "drive": drive, "gain_db": sub_g},
        {"role": "body", "syn": "sub", "f0": kn_f, "f1": kn_f*0.85, "glide_ms": 25, "decay_ms": kn_decay, "len_ms": 100, "h2": kn_h2, "h3": 0.25, "drive": 0.8, "gain_db": kn_g},
        {"role": "top", "src": "electrical-arc-snap", "trim_ms": [0, 90], "hpf": 2200, "decay_ms": 25, "gain_db": top_g},
        {"role": "top", "syn": "crackle", "rate": 500, "band": [2500, 8500], "decay_ms": 30, "len_ms": 90, "gain_db": cr_g},
    ]
    return {"layers": layers, "room": {"t60_ms": 130, "wet_db": wet, "pre_ms": 6, "hpf": 400, "lpf": 5500}, "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 40}}
for kw in [dict(), dict(kn_g=0), dict(kn_g=0, sub_g=-9), dict(kn_g=0, top_g=-6, cr_g=-9), dict(kn_g=2, sub_g=-6, top_g=-6, cr_g=-9, core_hpf=120), dict(kn_g=0, kn_f=240, sub_g=-5, top_g=-7, cr_g=-10), dict(kn_g=0, kn_f=180, sub_g=-7, top_g=-7, cr_g=-10)]:
    print(kw); run(spec, A(**kw))
