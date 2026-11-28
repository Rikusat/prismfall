# -*- coding: utf-8 -*-
from common import L, S, sound
PRE = 180   # 前打ち → 刃の光が灯り始める。打撃の山は 200 ms（お手本の見えの山 300 ± 100）
HIT = 202
A = {"intent": "鍛冶の金床の打ちを芯に = 装填の掛け金の前打ち → 刃が灯る唸り → 鋼を打つ硬い一打 + 低い胴（破甲の刃）",
     "layers": [
        L("top", "energy-cell-seating", trim_ms=[14, 80], gain_db=5, fade_out_ms=25),
        S("top", "whine", f0=420, f1=1100, len_ms=160, off_ms=30, amp="up", curve=1.5, noise=0.15, band=[800, 4000], gain_db=-16, fade_in_ms=10, fade_out_ms=14),
        L("top", "energy-blade-ignite", off_ms=PRE, gain_db=-9, decay_ms=140, hold_ms=120),
        L("core", "blacksmith-anvil-strike", off_ms=HIT - 18, gain_db=-2),
        L("body", "armor-plate-dropped-on-a-padded-mat", trim_ms=[70, 330], off_ms=HIT - 4, gain_db=-10, fade_in_ms=3),
        S("body", "sub", f0=66, f1=58, glide_ms=30, decay_ms=40, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-3),
     ],
     "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
B = {"intent": "装甲の板が落ちる録音を芯に = 張りが弾ける前打ち → 重い板の一打（低く鈍い鉄）+ 重い刃を抜く擦れ",
     "layers": [
        L("top", "armored-track-tensioner-snaps-once", trim_ms=[0, 70], gain_db=4, fade_out_ms=25),
        S("top", "whine", f0=300, f1=900, len_ms=160, off_ms=30, amp="up", curve=1.5, noise=0.2, band=[600, 3500], gain_db=-16, fade_in_ms=10, fade_out_ms=14),
        L("core", "armor-plate-dropped-on-a-padded-mat", trim_ms=[366, 800], off_ms=HIT - 6, gain_db=-3, fade_in_ms=3),
        S("body", "sub", f0=60, f1=54, glide_ms=30, decay_ms=32, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-3),
        L("top", "magnetic-sheath-heavy-blade-draw", trim_ms=[20, 270], off_ms=PRE, gain_db=-8, fade_in_ms=20, decay_ms=100, hold_ms=120),
        S("top", "ring", f=520, ratios=[1.0, 2.76, 5.40, 8.93], decay_ms=140, len_ms=250, off_ms=HIT, gain_db=-12),
     ],
     "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
C = {"intent": "装甲に当たる明るいエネルギーの録音を芯に = 掛け金の前打ち → 光の刃が噛む一打（鳴りが伸びる）+ 低い胴 + 電気の粒",
     "layers": [
        L("top", "armored-hatch-latch-dogs-engage", trim_ms=[0, 60], gain_db=4, fade_out_ms=25),
        S("top", "whine", f0=500, f1=1500, len_ms=160, off_ms=30, amp="up", curve=1.5, gain_db=-18, fade_in_ms=10, fade_out_ms=14),
        L("core", "bright-energy-impact-on-armor", trim_ms=[26, 300], off_ms=HIT - 4, gain_db=-3, fade_in_ms=2, decay_ms=110, hold_ms=90),
        S("body", "sub", f0=70, f1=62, glide_ms=30, decay_ms=30, h2=0.6, h3=0.6, drive=1.0, len_ms=220, off_ms=HIT, gain_db=-1),
        L("body", "service-truck-bumper-hits-steel-bollard", off_ms=HIT - 50, gain_db=-8),
        S("top", "crackle", rate=500, band=[2500, 8000], decay_ms=70, len_ms=220, off_ms=HIT, gain_db=-12),
     ],
     "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 400, "lpf": 5000},
     "bus": {"harm_db": -3, "len_ms": 450},
     "post": {}}
SOUND = sound("armor_break", "アーマーブレイク（アサルト E）", "skill", 2, -22, 8500, 450, {"pitch_pct": 1, "vol_db": 0.3}, {"A": A, "B": B, "C": C})
