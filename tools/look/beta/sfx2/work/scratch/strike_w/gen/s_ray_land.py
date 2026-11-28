# -*- coding: utf-8 -*-
from common import L, S, sound
A = {"intent": "落雷の録音の割れを芯に = 頭の割れ + 低い胴 → 光の成分（ガラスの面が砕けて散る録音 + 高い澄んだ鳴りの線 + 結晶の欠片）+ 装甲に当たる光の一打の鳴り",
     "layers": [
        L("core", "thunder-at-a-quarry-floor-sharp-clap-and-return", trim_ms=[14, 700], fade_in_ms=2, gain_db=0, decay_ms=70, hold_ms=60),
        S("body", "sub", f0=60, f1=50, glide_ms=50, decay_ms=40, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=3.6),
        S("body", "sub", f0=205, f1=176, glide_ms=40, decay_ms=40, h2=0.4, h3=0.2, drive=1.0, len_ms=350, gain_db=0),
        L("top", "bright-energy-impact-on-armor", gain_db=-10, decay_ms=70, hold_ms=330),
        L("top", "glass-wall-collapse", gain_db=-3, lpf=7000),
        S("top", "crackle", rate=900, band=[1800, 7000], decay_ms=90, len_ms=350, gain_db=-6),
        L("body", "flash-charge-explosion-empty-corridor", gain_db=-14, hpf=160, decay_ms=120, hold_ms=60),
        L("top", "glass-guard-screen-hard-impact-and-scatter", off_ms=8, hpf=1500, gain_db=-5, decay_ms=160, hold_ms=140),
        S("top", "ring", f=2350, ratios=[1.0, 1.41, 1.93, 2.6], decay_ms=280, len_ms=500, gain_db=-7, spread=0.01),
     ],
     "room": {"t60_ms": 450, "wet_db": -12, "pre_ms": 12, "hpf": 350, "lpf": 5000},
     "bus": {"harm_db": -1, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 700},
     "post": {"limit_max_db": 10}}
B = {"intent": "閃光の爆ぜる録音を芯に = 光の柱が落ちる一打 + ガラスの雨 + 高い結晶の鳴り",
     "layers": [
        L("core", "flash-charge-explosion-empty-corridor", gain_db=0, decay_ms=90, hold_ms=60),
        S("body", "sub", f0=56, f1=48, glide_ms=60, decay_ms=60, h2=0.8, h3=0.5, drive=1.2, len_ms=450, gain_db=0),
        S("body", "sub", f0=188, f1=164, glide_ms=40, decay_ms=55, h2=0.4, h3=0.2, drive=1.0, len_ms=350, gain_db=-5),
        L("top", "explosion-through-plate-glass-shower", trim_ms=[40, 740], off_ms=30, hpf=400, gain_db=-2, decay_ms=70, hold_ms=310),
        S("top", "ring", f=1480, ratios=[1.0, 1.52, 2.31, 3.47], decay_ms=500, len_ms=600, gain_db=-12, spread=0.02),
        S("top", "crackle", rate=600, band=[2000, 7000], decay_ms=70, len_ms=300, gain_db=-12),
     ],
     "room": {"t60_ms": 480, "wet_db": -10, "pre_ms": 14, "hpf": 350, "lpf": 5000},
     "bus": {"harm_db": -3, "drive": 1.4, "high_shelf": [2500, 4], "len_ms": 700},
     "post": {"limit_max_db": 10}}
C = {"intent": "光の一打を芯に = 装甲に当たる明るいエネルギーの録音 + 山の落雷の低い胴 + 電気の弧の弾け",
     "layers": [
        L("core", "bright-energy-impact-on-armor", trim_ms=[30, 700], fade_in_ms=1, gain_db=-2, decay_ms=70, hold_ms=320),
        L("body", "thunder-on-an-exposed-alpine-spur-sharp-clap-and-return", trim_ms=[14, 700], fade_in_ms=2, gain_db=0, decay_ms=100, hold_ms=60),
        S("body", "sub", f0=64, f1=54, glide_ms=50, decay_ms=60, h2=0.8, h3=0.5, drive=1.3, len_ms=450, gain_db=2),
        S("body", "sub", f0=220, f1=190, glide_ms=40, decay_ms=50, h2=0.4, h3=0.2, drive=1.0, len_ms=350, gain_db=-8),
        L("top", "decommissioned-conduit-arc", gain_db=-12),
        S("top", "noise", band=[1200, 6000], decay_ms=45, len_ms=250, gain_db=-10),
     ],
     "room": {"t60_ms": 420, "wet_db": -13, "pre_ms": 10, "hpf": 350, "lpf": 5500},
     "bus": {"harm_db": -4, "drive": 1.4, "high_shelf": [2500, 3], "len_ms": 700},
     "post": {"limit_max_db": 10}}
SOUND = sound("ray_land", "サテライトレイ 着弾", "ult", 1, -16, 8000, 700, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
