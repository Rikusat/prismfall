# -*- coding: utf-8 -*-
from common import L, S, sound
HIT = 300   # 殻が落ち着く所（お手本の見えの山 300 ms・第 1 段の山 350 ms）
A = {"intent": "エネルギーの盾が受ける録音を芯に = 点火の前打ち → 半球が育つ低い唸り → 六角の殻が張る一打（低い胴 + 六角の鳴り）",
     "layers": [
        L("top", "energy-cell-seating", trim_ms=[14, 80], gain_db=3, fade_out_ms=25),
        S("body", "whine", f0=110, f1=330, len_ms=HIT, amp="up", curve=1.3, gain_db=-11, fade_in_ms=20, fade_out_ms=20),
        L("core", "energy-shield-block", off_ms=HIT, gain_db=-2, decay_ms=110, hold_ms=60),
        S("body", "sub", f0=62, f1=56, glide_ms=30, decay_ms=45, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT + 2, gain_db=-4),
        S("top", "ring", f=740, ratios=[1.0, 1.5, 2.0, 2.67, 3.56], decay_ms=160, len_ms=200, off_ms=HIT + 2, gain_db=-5),
        S("top", "crackle", rate=400, band=[2000, 7000], decay_ms=60, len_ms=180, off_ms=HIT, gain_db=-14),
     ],
     "room": {"t60_ms": 240, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {}}
B = {"intent": "脚が開いて噛む機械の録音を芯に = 掛け金の前打ち → 伸びる機構の唸り → 骨組みが止まる硬い一打（機体から天蓋が生える）",
     "layers": [
        L("top", "armored-hatch-latch-dogs-engage", trim_ms=[0, 60], gain_db=3, fade_out_ms=25),
        S("body", "whine", f0=90, f1=250, len_ms=HIT - 10, amp="up", curve=1.2, noise=0.25, band=[500, 3000], trem_hz=28, trem_depth=0.3, gain_db=-11, fade_in_ms=20, fade_out_ms=20),
        L("core", "drone-landing-gear-deploy", trim_ms=[0, 230], off_ms=HIT - 12, gain_db=0, decay_ms=90, hold_ms=60),
        S("body", "sub", f0=58, f1=52, glide_ms=30, decay_ms=35, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT + 2, gain_db=-4),
        L("top", "drone-landing-gear-deploy", trim_ms=[410, 520], off_ms=HIT + 20, hpf=800, gain_db=-8),
        S("top", "ring", f=880, ratios=[1.0, 2.76, 5.40], decay_ms=120, len_ms=200, off_ms=HIT + 2, gain_db=-12),
     ],
     "room": {"t60_ms": 240, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {}}
C = {"intent": "電源の落ちる録音を逆さに = 力が立ち上がって殻になる（吸い上がる唸り → 張る一打）+ 盾の録音の胴",
     "layers": [
        L("top", "armored-track-tensioner-snaps-once", trim_ms=[0, 50], gain_db=3, fade_out_ms=20),
        L("core", "sci-fi-barricade-power-loss", rev=True, trim_ms=[1200, 1500], gain_db=0, fade_in_ms=60, fade_out_ms=12),
        L("body", "energy-shield-block", off_ms=HIT - 4, gain_db=-3, lpf=900, decay_ms=90, hold_ms=50),
        S("body", "sub", f0=66, f1=58, glide_ms=30, decay_ms=35, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-5),
        S("top", "ring", f=660, ratios=[1.0, 1.5, 2.25, 3.0, 4.5], decay_ms=170, len_ms=200, off_ms=HIT, gain_db=-8),
        S("top", "noise", band=[1500, 6000], decay_ms=50, len_ms=160, off_ms=HIT, gain_db=-14),
     ],
     "room": {"t60_ms": 240, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 500},
     "post": {}}
SOUND = sound("canopy", "天蓋（ディフェンダー E）", "skill", 2, -22, 8500, 600, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
