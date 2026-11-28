# -*- coding: utf-8 -*-
from common import L, S, sound
HIT = 105   # 短い溜めの後に押し出す（第 1 段の山 = 150 ms・お手本の見えの山 ≤ 200 ms）
A = {"intent": "氷と岩の録音を芯に = 岩の一打の前打ち → 結晶の壁が押し出される低い一打 → 床を擦って進む氷のきしみ（第 1 段の向きを重く）",
     "layers": [
        L("top", "rock-pile-impact", trim_ms=[0, 70], gain_db=0, fade_out_ms=30),
        L("core", "frosted-pond-ice-debris-shifted-under-load", trim_ms=[128, 700], off_ms=HIT - 12, pitch_st=-3, gain_db=0, fade_in_ms=6, decay_ms=220, hold_ms=160),
        S("body", "sub", f0=54, f1=48, glide_ms=40, decay_ms=60, h2=0.6, h3=0.6, drive=1.0, len_ms=300, off_ms=HIT, gain_db=-5),
        L("body", "armored-crawler-slow-pivot-on-stone", trim_ms=[360, 800], off_ms=HIT + 10, gain_db=-8, fade_in_ms=20, decay_ms=160, hold_ms=120, lpf=3000),
     ],
     "room": {"t60_ms": 260, "wet_db": -11, "pre_ms": 10, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 560},
     "post": {}}
B = {"intent": "石の上で向きを変える重い履帯の録音を芯に = 機体が壁を押し出す重いうなり + 石臼の擦れ + 低い一打",
     "layers": [
        L("top", "stone-cairn-first-piece-gives-way", trim_ms=[0, 60], gain_db=0, fade_out_ms=25),
        L("core", "armored-crawler-slow-pivot-on-stone", trim_ms=[350, 900], off_ms=70, gain_db=0, fade_in_ms=35, decay_ms=200, hold_ms=140),
        S("body", "sub", f0=50, f1=45, glide_ms=40, decay_ms=48, h2=0.6, h3=0.6, drive=1.0, len_ms=300, off_ms=HIT + 5, gain_db=-3),
        L("top", "millstone-first-turn", trim_ms=[280, 720], off_ms=HIT, hpf=700, gain_db=-9, fade_in_ms=15, decay_ms=200, hold_ms=120),
     ],
     "room": {"t60_ms": 260, "wet_db": -14, "pre_ms": 10, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 560},
     "post": {}}
C = {"intent": "油圧で持ち上げる録音を芯に = 押す力の低い一打とうなり + 石の台を鉄が擦る音（機械が壁を押す）",
     "layers": [
        L("core", "tractor-hydraulic-lift-raising", trim_ms=[0, 560], gain_db=0, decay_ms=260, hold_ms=380),
        L("top", "iron-pan-dragged-on-a-stone-hob", trim_ms=[126, 620], off_ms=40, gain_db=1, fade_in_ms=6, decay_ms=200, hold_ms=140),
        S("body", "sub", f0=56, f1=50, glide_ms=40, decay_ms=45, h2=0.6, h3=0.6, drive=1.0, len_ms=300, off_ms=22, gain_db=-5),
        S("top", "noise", band=[1500, 6000], decay_ms=120, len_ms=400, off_ms=60, gain_db=-16),
     ],
     "room": {"t60_ms": 260, "wet_db": -14, "pre_ms": 10, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 560},
     "post": {}}
SOUND = sound("wall_push", "進む壁 押し出す（ディフェンダー Q）", "skill", 2, -22, 8000, 560, {"pitch_pct": 1.5, "vol_db": 0.5}, {"A": A, "B": B, "C": C})
