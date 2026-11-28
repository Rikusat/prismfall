# -*- coding: utf-8 -*-
from common import L, S, sound
A = {"intent": "推進の点火の録音を芯に = 蹴り出す低い一打 + 噴く尾 + 光の刃の振り抜き（機体が飛び出す）",
     "layers": [
        L("core", "arcade-missile-compact-ignition-snap", gain_db=0, decay_ms=110, hold_ms=90),
        S("body", "sub", f0=66, f1=58, glide_ms=40, decay_ms=38, h2=0.6, h3=0.6, drive=1.0, len_ms=260, gain_db=-3),
        L("top", "energy-blade-swing", gain_db=-5, off_ms=10),
        S("top", "ring", f=430, ratios=[1.0, 2.76, 5.40, 8.93], decay_ms=110, len_ms=300, gain_db=-14),
     ],
     "room": {"t60_ms": 200, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -4, "len_ms": 380},
     "post": {}}
B = {"intent": "刃の一振りの録音を芯に = 短く太い空気の裂け + 重い刃を抜く金属の擦れ + 低い蹴り",
     "layers": [
        L("core", "light-blade-swish", gain_db=0),
        L("top", "magnetic-sheath-heavy-blade-draw", trim_ms=[0, 330], gain_db=-5, off_ms=6, decay_ms=110, hold_ms=120),
        S("body", "sub", f0=70, f1=60, glide_ms=40, decay_ms=38, h2=0.6, h3=0.6, drive=1.0, len_ms=260, gain_db=-4, off_ms=4),
        S("top", "whine", f0=260, f1=780, len_ms=300, amp="down", curve=0.6, noise=0.3, band=[600, 5000], gain_db=-12),
     ],
     "room": {"t60_ms": 200, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -4, "len_ms": 380},
     "post": {}}
C = {"intent": "筒の中のエネルギーの一発の録音を芯に = うなりが膨らんで押し出す + 空気の圧の一打 + 弾ける粒",
     "layers": [
        L("core", "clipped-energy-shot-in-a-tunnel", trim_ms=[36, 420], fade_in_ms=4, gain_db=0, decay_ms=120, hold_ms=140),
        L("body", "pneumatic-launcher-practice-report", gain_db=-4, decay_ms=90, hold_ms=60),
        S("body", "sub", f0=62, f1=56, glide_ms=40, decay_ms=40, h2=0.6, h3=0.6, drive=1.0, len_ms=260, gain_db=-5, off_ms=40),
        S("top", "crackle", rate=500, band=[2000, 8000], decay_ms=80, len_ms=260, gain_db=-12),
     ],
     "room": {"t60_ms": 200, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -4, "len_ms": 380},
     "post": {}}
SOUND = sound("rush", "ブレードラッシュ（アサルト Q）", "skill", 2, -22, 8500, 380, {"pitch_pct": 1.5, "vol_db": 0.5}, {"A": A, "B": B, "C": C})
