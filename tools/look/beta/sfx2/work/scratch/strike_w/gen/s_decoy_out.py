# -*- coding: utf-8 -*-
from common import L, S, sound
PRE = 260
HIT = 262
A = {"intent": "門が閉じる録音を芯に = 空気の裂けの前打ち → 下がりながら育つ電気の揺らぎ → 像が分かれる低い吸い込みの一打 + うなる 2 本の鳴り + 電気の弾け（屈折の揺らぎ・ジャマーの電気の印）",
     "layers": [
        L("top", "light-blade-swish", trim_ms=[0, 50], hpf=250, gain_db=2, fade_out_ms=20),
        S("top", "whine", f0=1300, f1=420, len_ms=228, off_ms=28, amp="up", curve=1.4, trem_hz=26, trem_depth=0.6, noise=0.35, band=[1800, 6500], gain_db=-8, fade_in_ms=10, fade_out_ms=12),
        L("core", "portal-snap-closed", trim_ms=[284, 640], off_ms=HIT - 6, gain_db=0, fade_in_ms=6),
        S("body", "sub", f0=60, f1=52, glide_ms=30, decay_ms=36, h2=0.6, h3=0.6, drive=1.0, len_ms=200, off_ms=HIT, gain_db=-3),
        L("body", "shadow-spell-cast", trim_ms=[20, 220], off_ms=HIT - 4, pitch_st=-2, gain_db=-5, fade_in_ms=4, decay_ms=70, hold_ms=60),
        S("top", "ring", f=990, ratios=[1.0, 1.07, 2.0, 2.14], decay_ms=120, len_ms=180, off_ms=HIT, gain_db=-12),
        L("top", "decommissioned-conduit-arc", trim_ms=[96, 330], off_ms=HIT + 4, gain_db=3),
        S("top", "crackle", rate=500, band=[2500, 8000], decay_ms=70, len_ms=180, off_ms=HIT, gain_db=-4),
     ],
     "room": {"t60_ms": 200, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
B = {"intent": "荷を放す機構の録音を芯に = 装填の前打ち → 2 体を切り離す低く丸い一打 + 網のはじける粒（機体から分身が外れる）",
     "layers": [
        L("top", "energy-cell-seating", trim_ms=[14, 70], gain_db=3, fade_out_ms=20),
        S("top", "whine", f0=240, f1=560, len_ms=228, off_ms=28, amp="up", curve=1.4, trem_hz=14, trem_depth=0.6, gain_db=-14, fade_in_ms=10, fade_out_ms=12),
        L("core", "cargo-drone-net-release", trim_ms=[0, 190], off_ms=HIT - 22, gain_db=0, decay_ms=70, hold_ms=60),
        S("body", "sub", f0=64, f1=56, glide_ms=30, decay_ms=36, h2=0.6, h3=0.6, drive=1.0, len_ms=200, off_ms=HIT, gain_db=-3),
        L("top", "cargo-drone-net-release", trim_ms=[280, 440], off_ms=HIT + 20, hpf=1500, gain_db=-7),
        S("top", "ring", f=830, ratios=[1.0, 1.06, 1.5, 1.59], decay_ms=110, len_ms=170, off_ms=HIT, gain_db=-13),
     ],
     "room": {"t60_ms": 200, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
C = {"intent": "気閘が途中で止まる録音を芯に = 張りが弾ける前打ち → 空気が抜けて像が剥がれる一打 + 影の低い胴",
     "layers": [
        L("top", "armored-track-tensioner-snaps-once", trim_ms=[0, 50], gain_db=6, fade_out_ms=20),
        S("top", "whine", f0=360, f1=820, len_ms=228, off_ms=28, amp="up", curve=1.4, trem_hz=22, trem_depth=0.6, noise=0.2, band=[1000, 5000], gain_db=-14, fade_in_ms=10, fade_out_ms=12),
        L("core", "airlock-cycle-interrupted", trim_ms=[316, 520], off_ms=HIT - 6, gain_db=-3, fade_in_ms=4),
        L("body", "shadow-spell-cast", trim_ms=[20, 220], off_ms=HIT - 4, pitch_st=-2, gain_db=-3, fade_in_ms=4, decay_ms=70, hold_ms=60),
        S("body", "sub", f0=58, f1=50, glide_ms=30, decay_ms=36, h2=0.6, h3=0.6, drive=1.0, len_ms=200, off_ms=HIT, gain_db=-4),
        S("top", "crackle", rate=300, band=[2500, 8000], decay_ms=60, len_ms=160, off_ms=HIT, gain_db=-14),
     ],
     "room": {"t60_ms": 200, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
SOUND = sound("decoy_out", "影分身（ジャマー Q）", "skill", 2, -22, 8500, 450, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
