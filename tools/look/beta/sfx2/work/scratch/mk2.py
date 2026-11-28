# -*- coding: utf-8 -*-
"""連射の始め（溜めの唸り）と終わり（放電の尾）の 4 つ。"""
G = -10.0


def off(layers, d=G):
    for L in layers:
        L["gain_db"] = round(L.get("gain_db", 0.0) + d, 2)
    return layers


def snd(name, label, lufs, lpf, ln, cands):
    return {"name": name, "label": label, "group": "shot", "pri": 3, "target_lufs": lufs, "lpf_hz": lpf, "len_ms": ln, "variants": 1, "pick": "A", "cands": cands, "pick_why": "", "open": ""}


RAMP = {"ramp": True, "ramp_start_db": -15.0, "ramp_curve": 1.15, "fade_in_ms": 12}
SPIN = []
# ---------------------------------------------------------------- shot_spin_assault（太い上がり調子・320 ms）
SPIN.append(snd("shot_spin_assault", "連射の始め（アサルト・溜めの唸り）", -27.0, 9000, 320, {
    "A": {"intent": "電気の刃の録音（電源の落ちる所）を逆に回して上がり調子に + 太い唸り 82→185 Hz（脈 26 Hz・ざらつき）+ 上の帯の細い唸り",
          "layers": off([
              {"role": "core", "src": "fictional-arc-blade-emergency-power-down", "rev": True, "trim_ms": [380, 700], "fade_in_ms": 20, "gain_db": 0},
              {"role": "body", "syn": "whine", "f0": 82, "f1": 185, "len_ms": 320, "trem_hz": 26, "trem_depth": 0.35, "noise": 0.18, "band": [500, 3500], "curve": 1.3, "amp": "up", "gain_db": -2},
              {"role": "top", "syn": "whine", "f0": 700, "f1": 1900, "len_ms": 320, "noise": 0.55, "band": [1800, 7000], "curve": 1.5, "amp": "up", "gain_db": -12},
          ]),
          "bus": {"harm_db": -9, "len_ms": 320, "gate_tail_ms": 30}, "post": dict(RAMP)},
    "B": {"intent": "ドローンの充電の接点の録音（満ちていく所）+ 太い唸り 70→160 Hz（脈 32 Hz）+ まばらな粒",
          "layers": off([
              {"role": "core", "src": "drone-docked-charge-contact", "trim_ms": [210, 530], "fade_in_ms": 20, "gain_db": 0},
              {"role": "body", "syn": "whine", "f0": 70, "f1": 160, "len_ms": 320, "trem_hz": 32, "trem_depth": 0.4, "noise": 0.12, "band": [400, 3000], "curve": 1.2, "amp": "up", "gain_db": -3},
              {"role": "top", "syn": "noise", "band": [1500, 6500], "attack_ms": 200, "decay_ms": 400, "len_ms": 320, "gain_db": -14},
          ]),
          "bus": {"harm_db": -9, "len_ms": 320, "gate_tail_ms": 30}, "post": dict(RAMP)},
    "C": {"intent": "装甲の砲塔のモーターの録音（回り始め）+ 低い胴の唸り 95→210 Hz + 電弧のざらつき",
          "layers": off([
              {"role": "core", "src": "armored-elevation-motor-free-play", "trim_ms": [0, 320], "fade_in_ms": 20, "gain_db": 0},
              {"role": "body", "syn": "whine", "f0": 95, "f1": 210, "len_ms": 320, "trem_hz": 22, "trem_depth": 0.3, "noise": 0.1, "band": [600, 3000], "curve": 1.4, "amp": "up", "gain_db": -4},
              {"role": "top", "src": "electrical-arc-loop", "trim_ms": [0, 320], "hpf": 1800, "gain_db": -14},
          ]),
          "bus": {"harm_db": -9, "len_ms": 320, "gate_tail_ms": 30}, "post": dict(RAMP)},
}))
# ---------------------------------------------------------------- shot_spin_support（澄んだ上がり調子・280 ms）
SPIN.append(snd("shot_spin_support", "連射の始め（サポート・溜めの唸り）", -27.0, 10000, 280, {
    "A": {"intent": "磁気の鞘から刃を引く録音（金属が滑って澄む所）+ 澄んだ唸り 240→560 Hz + 低い支えの唸り 120→200 Hz",
          "layers": off([
              {"role": "core", "src": "magnetic-sheath-heavy-blade-draw", "trim_ms": [0, 280], "fade_in_ms": 15, "gain_db": 0},
              {"role": "top", "syn": "whine", "f0": 240, "f1": 560, "len_ms": 280, "curve": 1.2, "amp": "up", "gain_db": -6},
              {"role": "body", "syn": "whine", "f0": 92, "f1": 160, "len_ms": 280, "trem_hz": 18, "trem_depth": 0.2, "curve": 1.6, "amp": "up", "gain_db": -3},
              {"role": "top", "syn": "noise", "band": [2200, 7500], "attack_ms": 200, "decay_ms": 400, "len_ms": 280, "gain_db": -14},
          ]),
          "bus": {"harm_db": -10, "len_ms": 280, "gate_tail_ms": 30}, "post": dict(RAMP)},
    "B": {"intent": "盾が崩れる録音を逆に回して満ちる形に + 澄んだ唸り 280→660 Hz + 低い支えの唸り 135→215 Hz",
          "layers": off([
              {"role": "core", "src": "energy-shield-collapse", "rev": True, "trim_ms": [330, 610], "fade_in_ms": 15, "gain_db": 0},
              {"role": "top", "syn": "whine", "f0": 280, "f1": 660, "len_ms": 280, "curve": 1.3, "amp": "up", "gain_db": -6},
              {"role": "body", "syn": "whine", "f0": 100, "f1": 170, "len_ms": 280, "curve": 1.6, "amp": "up", "gain_db": -4},
              {"role": "top", "syn": "noise", "band": [1800, 6500], "attack_ms": 200, "decay_ms": 400, "len_ms": 280, "gain_db": -14},
          ]),
          "bus": {"harm_db": -10, "len_ms": 280, "gate_tail_ms": 30}, "post": dict(RAMP)},
    "C": {"intent": "小さな送風のモーターの立ち上がりの録音 + 高く澄んだ唸り 330→780 Hz + 結晶の鳴りが育つ雑音",
          "layers": off([
              {"role": "core", "src": "small-vent-motor-startup", "trim_ms": [330, 610], "fade_in_ms": 15, "gain_db": 0},
              {"role": "top", "syn": "whine", "f0": 330, "f1": 780, "len_ms": 280, "curve": 1.1, "amp": "up", "gain_db": -6},
              {"role": "top", "syn": "noise", "band": [2500, 8000], "attack_ms": 200, "decay_ms": 400, "len_ms": 280, "gain_db": -15},
          ]),
          "bus": {"harm_db": -10, "len_ms": 280, "gate_tail_ms": 30}, "post": dict(RAMP)},
}))
# ---------------------------------------------------------------- shot_tail_assault（太い放電の尾・420 ms）
SPIN.append(snd("shot_tail_assault", "連射の終わり（アサルト・放電の尾）", -26.0, 10000, 420, {
    "A": {"intent": "導管の放電の録音（続く弾け）+ 沈んでいく太い唸り 175→78 Hz + 散っていく粒",
          "layers": off([
              {"role": "core", "src": "decommissioned-conduit-arc", "trim_ms": [95, 500], "decay_ms": 170, "gain_db": 0},
              {"role": "body", "syn": "whine", "f0": 175, "f1": 78, "len_ms": 400, "trem_hz": 34, "trem_depth": 0.45, "noise": 0.2, "band": [400, 2500], "curve": 0.8, "amp": "down", "gain_db": -1},
              {"role": "top", "syn": "crackle", "rate": 240, "band": [2200, 8000], "decay_ms": 170, "len_ms": 400, "gain_db": -6},
          ]),
          "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 450, "lpf": 5500},
          "bus": {"harm_db": -9, "len_ms": 420, "gate_tail_ms": 60}},
    "B": {"intent": "主電源の継電器が切れる録音（低い落ち）+ 電弧のざらつき + 散っていく粒",
          "layers": off([
              {"role": "core", "src": "hardware-mains-relay-power-off", "trim_ms": [100, 520], "decay_ms": 180, "gain_db": 0},
              {"role": "top", "src": "electrical-arc-snap", "trim_ms": [0, 400], "hpf": 1200, "decay_ms": 150, "gain_db": -4},
              {"role": "top", "syn": "crackle", "rate": 180, "band": [2500, 8500], "decay_ms": 180, "len_ms": 400, "gain_db": -8},
          ]),
          "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 450, "lpf": 5500},
          "bus": {"harm_db": -8, "len_ms": 420, "gate_tail_ms": 60}},
    "C": {"intent": "障壁の電源が落ちる録音 + 装甲の空気の抜ける録音（冷える）+ 低い沈み 150→70 Hz",
          "layers": off([
              {"role": "core", "src": "sci-fi-barricade-power-loss", "trim_ms": [60, 480], "decay_ms": 180, "gain_db": 0},
              {"role": "top", "src": "armored-suspension-pressure-bleed", "trim_ms": [100, 500], "hpf": 900, "decay_ms": 160, "gain_db": -4},
              {"role": "body", "syn": "whine", "f0": 150, "f1": 70, "len_ms": 400, "curve": 0.8, "amp": "down", "gain_db": -6},
          ]),
          "room": {"t60_ms": 220, "wet_db": -14, "pre_ms": 8, "hpf": 450, "lpf": 5500},
          "bus": {"harm_db": -8, "len_ms": 420, "gate_tail_ms": 60}},
}))
# ---------------------------------------------------------------- shot_tail_support（澄んだ放電の尾・380 ms）
SPIN.append(snd("shot_tail_support", "連射の終わり（サポート・放電の尾）", -26.0, 11000, 380, {
    "A": {"intent": "盾が崩れる録音（澄んで消える所）+ 澄んだ鳴りの余韻（1900 Hz・非整数比）+ まばらな光の粒 + 低い支え 190→120 Hz",
          "layers": off([
              {"role": "core", "src": "energy-shield-collapse", "trim_ms": [150, 540], "decay_ms": 170, "gain_db": 0},
              {"role": "top", "syn": "ring", "f": 1900, "ratios": [1.0, 1.5, 2.24, 3.02], "decay_ms": 190, "len_ms": 380, "spread": 0.03, "gain_db": -8},
              {"role": "top", "syn": "crackle", "rate": 110, "band": [3000, 9500], "decay_ms": 170, "len_ms": 360, "gain_db": -10},
              {"role": "body", "syn": "whine", "f0": 190, "f1": 120, "len_ms": 360, "curve": 0.9, "amp": "down", "gain_db": -5},
          ]),
          "room": {"t60_ms": 240, "wet_db": -13, "pre_ms": 8, "hpf": 500, "lpf": 7000},
          "bus": {"harm_db": -10, "len_ms": 380, "gate_tail_ms": 60}},
    "B": {"intent": "ガラスの粒が散る録音 + 沈んでいく澄んだ唸り 520→250 Hz + 低い支え 170→115 Hz",
          "layers": off([
              {"role": "core", "src": "arcade-glass-cluster-scattering", "trim_ms": [120, 500], "decay_ms": 170, "gain_db": 0},
              {"role": "top", "syn": "whine", "f0": 520, "f1": 250, "len_ms": 370, "curve": 0.8, "amp": "down", "gain_db": -3},
              {"role": "body", "syn": "whine", "f0": 150, "f1": 95, "len_ms": 360, "curve": 0.9, "amp": "down", "gain_db": -3},
          ]),
          "room": {"t60_ms": 240, "wet_db": -13, "pre_ms": 8, "hpf": 500, "lpf": 7000},
          "bus": {"harm_db": -10, "len_ms": 380, "gate_tail_ms": 60}},
    "C": {"intent": "門が閉じる録音（吸い込まれて消える）+ 高い鳴りの余韻（2450 Hz）+ 低い支え 200→130 Hz",
          "layers": off([
              {"role": "core", "src": "portal-snap-closed", "trim_ms": [180, 560], "decay_ms": 170, "gain_db": 0},
              {"role": "top", "syn": "ring", "f": 2450, "ratios": [1.0, 1.41, 2.05, 2.77], "decay_ms": 170, "len_ms": 370, "spread": 0.03, "gain_db": -9},
              {"role": "body", "syn": "whine", "f0": 160, "f1": 100, "len_ms": 360, "curve": 0.9, "amp": "down", "gain_db": -4},
          ]),
          "room": {"t60_ms": 240, "wet_db": -13, "pre_ms": 8, "hpf": 500, "lpf": 7000},
          "bus": {"harm_db": -10, "len_ms": 380, "gate_tail_ms": 60}},
}))
