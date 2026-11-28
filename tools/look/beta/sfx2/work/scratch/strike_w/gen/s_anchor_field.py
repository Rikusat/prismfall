# -*- coding: utf-8 -*-
from common import L, S, sound
A = {"intent": "重い鉄の扉の打ちを芯に = 格子が床に落ちる一打 + 鉄の樽の胴 + 鎖の走り + 縫い止める低い唸り（脈つき）",
     "layers": [
        L("core", "heavy-metal-door-slam", gain_db=0, decay_ms=130, hold_ms=90),
        S("body", "sub", f0=50, f1=44, glide_ms=80, decay_ms=45, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=4, off_ms=38),
        L("body", "steel-drum-burst", off_ms=36, gain_db=1, decay_ms=300, hold_ms=100),
        S("body", "whine", f0=205, f1=150, len_ms=900, trem_hz=11, trem_depth=0.55, noise=0.12, band=[300, 1800], amp="down", curve=0.8, gain_db=-9, off_ms=50, fade_in_ms=40, fade_out_ms=200),
        L("top", "anchor-links-jump-over-bow-roller", trim_ms=[850, 1420], off_ms=70, hpf=500, gain_db=-7, fade_in_ms=8, decay_ms=200, hold_ms=120),
        S("top", "ring", f=112, ratios=[1.0, 2.14, 3.41, 5.2, 7.7], decay_ms=420, len_ms=900, gain_db=-12, off_ms=40),
     ],
     "room": {"t60_ms": 520, "wet_db": -9, "pre_ms": 16, "hpf": 300, "lpf": 4000},
     "bus": {"harm_db": -1, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 1000},
     "post": {"limit_max_db": 10}}
B = {"intent": "鋼の隔壁の向こうの圧を芯に = 低く籠もった一打 + 掛け金が噛む金属 + 格子の低い鳴りが長く残る",
     "layers": [
        L("core", "blast-behind-a-heavy-steel-bulkhead", gain_db=0, decay_ms=120, hold_ms=40, lpf=1200),
        S("body", "sub", f0=46, f1=41, glide_ms=90, decay_ms=85, h2=0.8, h3=0.5, drive=1.0, len_ms=500, gain_db=-6),
        L("top", "armored-hatch-latch-dogs-engage", trim_ms=[650, 818], off_ms=4, gain_db=-7),
        L("top", "loose-tailgate-slams-after-curb-drop", off_ms=180, gain_db=-4, hpf=200, decay_ms=200, hold_ms=60),
        S("top", "ring", f=98, ratios=[1.0, 2.76, 5.40, 8.93, 13.3], decay_ms=600, len_ms=1000, gain_db=-9),
     ],
     "room": {"t60_ms": 560, "wet_db": -11, "pre_ms": 18, "hpf": 300, "lpf": 3800},
     "bus": {"harm_db": -3, "drive": 1.4, "high_shelf": [1200, 6], "len_ms": 1000},
     "post": {"limit_max_db": 10}}
C = {"intent": "エネルギーの格子が落ちる = 電源が落ちる唸りの録音を芯に + 鉄の樽の破裂の胴 + 鉄どうしの衝突のきしみ",
     "layers": [
        L("core", "fictional-arc-blade-emergency-power-down", trim_ms=[340, 1200], gain_db=-3, fade_in_ms=2),
        L("body", "steel-drum-burst", gain_db=1, decay_ms=260, hold_ms=80),
        S("body", "sub", f0=52, f1=45, glide_ms=80, decay_ms=80, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=1),
        L("top", "truck-metal-collision", gain_db=-8, hpf=400, decay_ms=260, hold_ms=60),
        S("top", "whine", f0=240, f1=170, len_ms=800, trem_hz=16, trem_depth=0.6, noise=0.2, band=[400, 2500], amp="down", gain_db=-13, off_ms=40, fade_out_ms=200),
     ],
     "room": {"t60_ms": 500, "wet_db": -11, "pre_ms": 14, "hpf": 300, "lpf": 4200},
     "bus": {"harm_db": -3, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 1000},
     "post": {"limit_max_db": 10}}
SOUND = sound("anchor_field", "アンカーフィールド（ディフェンダー F）", "ult", 1, -16, 7000, 1000, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
