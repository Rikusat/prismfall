# -*- coding: utf-8 -*-
from common import L, S, sound
PRE = 215
HIT = 217
A = {"intent": "導管の放電の録音を芯に = 電気の弾けの前打ち → 乱れが育つ → 弾ける放電の束と広い帯の電気のざらつき + 短い低い胴 + 電源が落ちる低い唸り（16 m の輪の電気の弾け）",
     "layers": [
        L("top", "decommissioned-conduit-arc", trim_ms=[0, 50], gain_db=4, fade_out_ms=20),
        S("top", "whine", f0=180, f1=520, len_ms=185, off_ms=28, amp="up", curve=1.4, noise=0.6, band=[1500, 5500], trem_hz=40, trem_depth=0.6, gain_db=-10, fade_in_ms=10, fade_out_ms=12),
        L("core", "decommissioned-conduit-arc", trim_ms=[96, 520], off_ms=HIT, gain_db=2),
        S("body", "sub", f0=74, f1=64, glide_ms=30, decay_ms=32, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-7),
        L("body", "survey-drone-bay-loses-power", trim_ms=[40, 300], off_ms=HIT - 2, lpf=600, gain_db=-10, fade_in_ms=4, decay_ms=60, hold_ms=60),
        S("top", "crackle", rate=700, band=[2000, 6000], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-1),
        S("top", "noise", band=[300, 7500], decay_ms=90, len_ms=260, off_ms=HIT, gain_db=-6),
     ],
     "room": {"t60_ms": 220, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {"harsh_cut_db": 4}}
B = {"intent": "盾が過負荷で落ちる録音を芯に = 弧の前打ち → 低く膨らんで弾ける一打（重いエネルギー）+ 放電の粒",
     "layers": [
        L("top", "electrical-arc-snap", trim_ms=[0, 50], gain_db=4, fade_out_ms=20),
        S("top", "whine", f0=150, f1=420, len_ms=185, off_ms=28, amp="up", curve=1.4, noise=0.5, band=[1200, 5000], trem_hz=34, trem_depth=0.6, gain_db=-14, fade_in_ms=10, fade_out_ms=12),
        L("core", "energy-shield-overload-collapse", trim_ms=[334, 700], off_ms=HIT - 4, gain_db=-4, fade_in_ms=3, decay_ms=110, hold_ms=90),
        S("body", "sub", f0=70, f1=60, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-3),
        L("top", "decommissioned-conduit-arc", trim_ms=[96, 400], off_ms=HIT + 6, gain_db=-1),
     ],
     "room": {"t60_ms": 220, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {"harsh_cut_db": 4}}
C = {"intent": "充電の接点が噛む録音を芯に = 装填の前打ち → 接点が鳴る低い唸りの一打（電気の胴）+ 弧の弾け + 粒",
     "layers": [
        L("top", "energy-cell-seating", trim_ms=[14, 70], gain_db=4, fade_out_ms=20),
        S("top", "whine", f0=220, f1=640, len_ms=185, off_ms=28, amp="up", curve=1.4, noise=0.5, band=[1500, 5500], trem_hz=46, trem_depth=0.6, gain_db=-14, fade_in_ms=10, fade_out_ms=12),
        L("core", "drone-docked-charge-contact", trim_ms=[272, 600], off_ms=HIT - 8, gain_db=-6, fade_in_ms=3, decay_ms=90, hold_ms=70),
        L("top", "electrical-arc-snap", off_ms=HIT, gain_db=0, decay_ms=120, hold_ms=120),
        S("body", "sub", f0=78, f1=66, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.2, len_ms=220, off_ms=HIT, gain_db=-4),
        S("top", "crackle", rate=600, band=[2000, 6000], decay_ms=80, len_ms=240, off_ms=HIT, gain_db=-11),
     ],
     "room": {"t60_ms": 220, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {"harsh_cut_db": 4}}
SOUND = sound("jam_pulse", "ジャミングパルス（ジャマー E）", "skill", 2, -22, 8000, 500, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
