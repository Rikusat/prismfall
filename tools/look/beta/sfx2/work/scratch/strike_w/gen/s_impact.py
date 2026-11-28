# -*- coding: utf-8 -*-
from common import L, S, sound
A = {"intent": "録音の衝撃波を芯に = 圧の一打 + 床を伝う衝撃の録音の胴 → 石の粉 → 床を走る崩れの尾（第 1 段の向きを重く）",
     "layers": [
        L("core", "close-concussion-wave", gain_db=0),
        S("body", "sub", f0=54, f1=46, glide_ms=70, decay_ms=45, h2=0.8, h3=0.5, drive=1.2, len_ms=500, gain_db=3),
        L("body", "distant-impact-through-a-floor", gain_db=-3),
        L("top", "masonry-dust-blast", off_ms=12, gain_db=-3, hpf=180),
        L("top", "stone-rubble-slide-after-collapse", trim_ms=[40, 760], off_ms=90, hpf=350, gain_db=-7, fade_in_ms=30, decay_ms=260, hold_ms=120),
        S("top", "ring", f=196, ratios=[1.0, 2.32, 3.86, 5.9], decay_ms=220, len_ms=600, gain_db=-12),
     ],
     "room": {"t60_ms": 420, "wet_db": -8, "pre_ms": 14, "hpf": 300, "lpf": 4200},
     "bus": {"harm_db": -3, "drive": 1.8, "high_shelf": [2500, 4], "len_ms": 900},
     "post": {"limit_max_db": 10}}
B = {"intent": "採石場の爆ぜる岩を芯に = 岩盤が割れて落ちる（低い転がりが長く続く）+ 岩の山の打ち",
     "layers": [
        L("core", "deep-quarry-explosion-rock-slap", trim_ms=[30, 930], gain_db=0, decay_ms=140, hold_ms=120),
        S("body", "sub", f0=48, f1=42, glide_ms=90, decay_ms=80, h2=0.8, h3=0.5, drive=1.0, len_ms=500, gain_db=-2),
        L("body", "distant-impact-through-a-floor", off_ms=40, gain_db=-4),
        L("top", "rock-pile-impact", off_ms=38, gain_db=-6),
        L("top", "stone-cairn-progressive-collapse", trim_ms=[40, 800], off_ms=60, gain_db=-5, decay_ms=300, hold_ms=100),
     ],
     "room": {"t60_ms": 480, "wet_db": -11, "pre_ms": 18, "hpf": 300, "lpf": 4000},
     "bus": {"harm_db": -2, "drive": 1.4, "high_shelf": [2500, 7], "len_ms": 900},
     "post": {"limit_max_db": 10}}
C = {"intent": "機体が床を打つ = 装甲の砲の低い一打と胴の鳴りを芯に + 土の噴き上がり + 荷台の鉄の打ち + 低い金属の鳴り",
     "layers": [
        L("core", "armored-arcade-cannon-low-report-and-hull-ring", gain_db=0, decay_ms=380, hold_ms=60),
        L("body", "dirt-mound-eruption", off_ms=6, gain_db=-6, decay_ms=200, hold_ms=160, hpf=120),
        S("body", "sub", f0=58, f1=50, glide_ms=60, decay_ms=70, h2=0.8, h3=0.5, drive=1.4, len_ms=500, gain_db=-4),
        L("body", "loose-tailgate-slams-after-curb-drop", off_ms=4, gain_db=1, decay_ms=120, hold_ms=80),
        S("top", "ring", f=148, ratios=[1.0, 2.76, 5.40, 8.93], decay_ms=260, len_ms=700, gain_db=-12),
        S("top", "noise", band=[900, 4500], decay_ms=60, len_ms=300, gain_db=-12),
     ],
     "room": {"t60_ms": 400, "wet_db": -10, "pre_ms": 12, "hpf": 300, "lpf": 4500},
     "bus": {"harm_db": 0, "drive": 2.0, "high_shelf": [2500, 3], "len_ms": 900},
     "post": {"limit_max_db": 10}}
SOUND = sound("impact", "ゲートインパクト（アサルト F）", "ult", 1, -16, 7000, 900, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
