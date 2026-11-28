# -*- coding: utf-8 -*-
from common import L, S, sound
PRE = 200
A = {"intent": "氷の裂ける録音を芯に = 硬い粒の前打ち → 上がる澄んだ音 → 裂けて固まる一打（低い胴つき）+ 澄んだ硬い鳴りが残る",
     "layers": [
        L("top", "jar-shatter-on-tile", trim_ms=[0, 80], gain_db=0, fade_out_ms=30),
        S("top", "whine", f0=1250, f1=2500, len_ms=165, off_ms=32, amp="up", curve=1.4, gain_db=-17, fade_in_ms=10, fade_out_ms=12),
        L("core", "crevasse-ice-break", off_ms=PRE, gain_db=-5, decay_ms=110, hold_ms=40, hpf=250),
        S("body", "sub", f0=68, f1=62, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=PRE, gain_db=0),
        S("top", "ring", f=1568, ratios=[1.0, 1.47, 2.09, 2.56, 3.71], decay_ms=240, len_ms=300, off_ms=PRE + 2, gain_db=1, spread=0.01),
        L("top", "icicle-drop-onto-stone", off_ms=PRE, gain_db=-4),
     ],
     "room": {"t60_ms": 260, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5500},
     "bus": {"harm_db": -1, "high_shelf": [2000, 2], "len_ms": 500},
     "post": {}}
B = {"intent": "ガラスの割れを芯に = 割れる硬い一打 + 重い鉄の扉の低い胴（短く切る）+ 高い澄んだ鳴り 2 本",
     "layers": [
        L("top", "plate-glass-partition-first-piece-gives-way", trim_ms=[0, 60], gain_db=3, fade_out_ms=25),
        S("top", "whine", f0=1500, f1=3000, len_ms=165, off_ms=32, amp="up", curve=1.4, gain_db=-18, fade_in_ms=10, fade_out_ms=12),
        L("core", "jar-shatter-on-tile", off_ms=PRE, gain_db=-4),
        L("body", "heavy-metal-door-slam", off_ms=PRE - 40, lpf=380, gain_db=3, decay_ms=30, hold_ms=75, fade_in_ms=30),
        S("body", "sub", f0=64, f1=58, glide_ms=30, decay_ms=22, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=PRE, gain_db=1),
        S("top", "ring", f=2093, ratios=[1.0, 1.34, 1.81, 2.67], decay_ms=260, len_ms=300, off_ms=PRE + 2, gain_db=-3, spread=0.01),
        S("top", "ring", f=1046, ratios=[1.0, 2.76, 5.4], decay_ms=180, len_ms=300, off_ms=PRE + 2, gain_db=-8),
     ],
     "room": {"t60_ms": 240, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5500},
     "bus": {"harm_db": -1, "len_ms": 500},
     "post": {}}
C = {"intent": "凍った面に当たる硬い一打を芯に = 石と氷が締まる + 低い自作の胴 + 低めの澄んだ鳴り（重い結晶）",
     "layers": [
        L("top", "wrought-iron-hook-against-stone", trim_ms=[0, 70], gain_db=3, fade_out_ms=30),
        S("top", "whine", f0=900, f1=1800, len_ms=165, off_ms=32, amp="up", curve=1.4, gain_db=-17, fade_in_ms=10, fade_out_ms=12),
        L("core", "frozen-shallow-pool-hard-impact-and-scatter", trim_ms=[150, 560], off_ms=PRE - 8, gain_db=-4, fade_in_ms=6, decay_ms=120, hold_ms=60, hpf=250),
        S("body", "sub", f0=72, f1=64, glide_ms=30, decay_ms=24, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=PRE, gain_db=2),
        S("top", "ring", f=1175, ratios=[1.0, 1.5, 2.25, 3.37, 4.2], decay_ms=260, len_ms=300, off_ms=PRE + 2, gain_db=1, spread=0.01),
        L("top", "stone-cairn-first-piece-gives-way", trim_ms=[0, 60], off_ms=PRE, gain_db=-12),
     ],
     "room": {"t60_ms": 260, "wet_db": -15, "pre_ms": 8, "hpf": 500, "lpf": 5500},
     "bus": {"harm_db": -4, "high_shelf": [2000, 5], "len_ms": 500},
     "post": {}}
SOUND = sound("crystal_grow", "壁が止まって固まる", "skill", 2, -22, 6000, 500, {"pitch_pct": 1.5, "vol_db": 0.5}, {"A": A, "B": B, "C": C})
