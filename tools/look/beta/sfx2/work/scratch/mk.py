# -*- coding: utf-8 -*-
"""断片 data/audio/specs2_parts/shots.json を書く（設計の元 = この py・scratchpad）。tuned_<名前>.json があれば候補を差し替える。"""
import json, os, sys
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "shots.json")
G = -8.0   # 全部の層に掛ける下げ = 後の処理の「大きさを合わせる」の足し引きを 0 dB の近くにする


def off(layers, d=G):
    for L in layers:
        L["gain_db"] = round(L.get("gain_db", 0.0) + d, 2)
    return layers


def snd(name, label, lufs, lpf, ln, rate, jit, variants, cands, pri=3):
    d = {"name": name, "label": label, "group": "shot", "pri": pri, "target_lufs": lufs, "lpf_hz": lpf, "len_ms": ln}
    if rate:
        d["rate_hz"] = rate
        d["jitter"] = jit
    d["variants"] = variants
    d["pick"] = "A"
    d["cands"] = cands
    d["pick_why"] = ""
    d["open"] = ""
    return d


S = []
# ================================================================ shot_defender（重砲・1.25 発/秒・いちばん重い）
S.append(snd("shot_defender", "主射撃（ディフェンダー・重砲）", -22.0, 9000, 400, 1.25, {"pitch_pct": 3, "vol_db": 0.8}, 3, {
    "A": {"intent": "砲の録音を芯に: 装甲車の砲の低い発砲と車体の鳴り + 47 Hz の胴 + 150 Hz の叩き + 車体の板の鳴り（310 Hz・非整数比）+ 短い部屋",
          "layers": off([
              {"role": "core", "src": "armored-arcade-cannon-low-report-and-hull-ring", "var": ["mounted-arcade-autocannon-close-dry-report", "twin-hunting-scattergun-close-dry-report"],
               "trim_ms": [0, 380], "hold_ms": 25, "decay_ms": 95, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 47, "f1": 43, "glide_ms": 60, "decay_ms": 62, "len_ms": 300, "h2": 0.5, "h3": 0.3, "drive": 1.0, "gain_db": -4},
              {"role": "body", "syn": "sub", "f0": 150, "f1": 141, "glide_ms": 40, "decay_ms": 46, "len_ms": 240, "h2": 0.5, "h3": 0.2, "drive": 0.8, "gain_db": -5},
              {"role": "top", "syn": "ring", "f": 310, "ratios": [1.0, 2.32, 3.91, 5.63], "decay_ms": 150, "len_ms": 360, "spread": 0.03, "gain_db": -12},
              {"role": "top", "syn": "noise", "band": [1400, 5200], "decay_ms": 34, "len_ms": 160, "gain_db": -9},
          ]),
          "room": {"t60_ms": 280, "wet_db": -12, "pre_ms": 10, "hpf": 320, "lpf": 4200},
          "bus": {"harm_db": -8, "len_ms": 400, "gate_tail_ms": 60}},
    "B": {"intent": "金属の打撃を芯に: 重い鉄の扉の打ち + 52 Hz の胴 + 鍛冶の金床の録音の鳴り + 低い板の鳴り（262 Hz）",
          "layers": off([
              {"role": "core", "src": "heavy-metal-door-slam", "var": ["loose-tailgate-slams-after-curb-drop", "steel-drum-burst"], "trim_ms": [15, 395], "hold_ms": 30, "decay_ms": 80, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 52, "f1": 47, "glide_ms": 50, "decay_ms": 58, "len_ms": 280, "h2": 0.6, "h3": 0.35, "drive": 1.1, "gain_db": -5},
              {"role": "top", "src": "blacksmith-anvil-strike", "trim_ms": [0, 300], "hpf": 500, "lpf": 5000, "decay_ms": 90, "gain_db": -8},
              {"role": "top", "syn": "ring", "f": 262, "ratios": [1.0, 2.58, 4.2, 6.1], "decay_ms": 130, "len_ms": 340, "spread": 0.03, "gain_db": -13},
              {"role": "top", "syn": "noise", "band": [1200, 4500], "decay_ms": 28, "len_ms": 140, "gain_db": -10},
          ]),
          "room": {"t60_ms": 260, "wet_db": -12, "pre_ms": 9, "hpf": 340, "lpf": 4000},
          "bus": {"harm_db": -7, "len_ms": 395, "gate_tail_ms": 60}},
    "C": {"intent": "衝撃波の録音を芯に: 近い圧の波 + 44 Hz の胴 + 135 Hz の叩き + 散弾銃の録音の割れ（高い側だけ）+ 低い鳴り（228 Hz）",
          "layers": off([
              {"role": "core", "src": "close-concussion-wave", "var": ["small-tank-like-arcade-hull-rupture", "derelict-boxcar-single-concussive-blast"], "trim_ms": [0, 380], "hold_ms": 30, "decay_ms": 90, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 44, "f1": 40, "glide_ms": 70, "decay_ms": 66, "len_ms": 300, "h2": 0.55, "h3": 0.3, "drive": 0.9, "gain_db": -6},
              {"role": "body", "syn": "sub", "f0": 135, "f1": 126, "glide_ms": 40, "decay_ms": 44, "len_ms": 230, "h2": 0.5, "h3": 0.25, "drive": 0.7, "gain_db": -6},
              {"role": "top", "src": "pump-scattergun-close-dry-report", "trim_ms": [0, 200], "hpf": 900, "decay_ms": 40, "gain_db": -6},
              {"role": "top", "syn": "ring", "f": 228, "ratios": [1.0, 2.2, 3.6, 5.9], "decay_ms": 140, "len_ms": 350, "spread": 0.03, "gain_db": -13},
          ]),
          "room": {"t60_ms": 300, "wet_db": -12, "pre_ms": 11, "hpf": 300, "lpf": 4000},
          "bus": {"harm_db": -7, "len_ms": 400, "gate_tail_ms": 60}},
}))
# ================================================================ shot_operator（1 発/秒・重く締まった精密な一発）
S.append(snd("shot_operator", "主射撃（オペレーター・精密な一発）", -22.5, 10000, 340, 1.0, {"pitch_pct": 3, "vol_db": 0.8}, 3, {
    "A": {"intent": "ライフルの録音を芯に: 鋭い割れ + 58→50 Hz に沈む胴 + 金床の録音の鳴り + 澄んだ金属の鳴り（830 Hz）",
          "layers": off([
              {"role": "core", "src": "marksman-rifle-close-dry-report", "var": ["antique-long-rifle-close-dry-report", "heavy-frame-revolver-close-dry-report"], "trim_ms": [0, 320], "hold_ms": 14, "decay_ms": 62, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 58, "f1": 50, "glide_ms": 80, "decay_ms": 55, "len_ms": 260, "h2": 0.45, "h3": 0.25, "drive": 0.8, "gain_db": -5},
              {"role": "body", "syn": "sub", "f0": 176, "f1": 168, "glide_ms": 30, "decay_ms": 36, "len_ms": 200, "h2": 0.4, "h3": 0.2, "drive": 0.6, "gain_db": -7},
              {"role": "top", "src": "blacksmith-anvil-strike", "trim_ms": [0, 280], "hpf": 900, "decay_ms": 80, "gain_db": -7},
              {"role": "top", "syn": "ring", "f": 830, "ratios": [1.0, 2.76, 5.4, 8.93], "decay_ms": 120, "len_ms": 300, "spread": 0.02, "gain_db": -14},
          ]),
          "room": {"t60_ms": 230, "wet_db": -13, "pre_ms": 9, "hpf": 380, "lpf": 5000},
          "bus": {"harm_db": -8, "len_ms": 340, "gate_tail_ms": 50}},
    "B": {"intent": "鋼の響きのある拳銃の録音を芯に: 短い割れと鋼の返り + 62→54 Hz の胴 + 鋼板の跳弾の録音の鳴り + 高い鳴り（1150 Hz）",
          "layers": off([
              {"role": "core", "src": "arcade-heavy-revolver-close-steel-report", "var": ["long-slide-target-pistol-close-dry-report", "damped-arcade-sidearm-close-dry-report"], "trim_ms": [0, 320], "hold_ms": 12, "decay_ms": 70, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 62, "f1": 54, "glide_ms": 70, "decay_ms": 52, "len_ms": 250, "h2": 0.5, "h3": 0.3, "drive": 0.9, "gain_db": -3},
              {"role": "body", "syn": "sub", "f0": 190, "f1": 180, "glide_ms": 30, "decay_ms": 34, "len_ms": 190, "h2": 0.35, "h3": 0.2, "drive": 0.6, "gain_db": -6},
              {"role": "top", "src": "arcade-ricochet-on-hanging-steel-panel", "trim_ms": [0, 260], "hpf": 1200, "lpf": 7000, "decay_ms": 70, "gain_db": -9},
              {"role": "top", "syn": "ring", "f": 1150, "ratios": [1.0, 2.41, 4.6, 7.3], "decay_ms": 100, "len_ms": 280, "spread": 0.02, "gain_db": -15},
          ]),
          "room": {"t60_ms": 220, "wet_db": -13, "pre_ms": 8, "hpf": 400, "lpf": 5200},
          "bus": {"harm_db": -8, "len_ms": 335, "gate_tail_ms": 50}},
    "C": {"intent": "エネルギーの録音を芯に: 坑道の中の切れたエネルギーの一発 + 54→47 Hz の胴 + 170 Hz の叩き + 弾ける粒 + 鳴り（960 Hz）",
          "layers": off([
              {"role": "core", "src": "clipped-energy-shot-in-a-tunnel", "var": ["portal-snap-closed", "sci-fi-barricade-power-loss"], "trim_ms": [50, 370], "hold_ms": 20, "decay_ms": 66, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 54, "f1": 47, "glide_ms": 80, "decay_ms": 56, "len_ms": 260, "h2": 0.5, "h3": 0.3, "drive": 0.9, "gain_db": -4},
              {"role": "body", "syn": "sub", "f0": 170, "f1": 160, "glide_ms": 30, "decay_ms": 30, "len_ms": 180, "h2": 0.5, "h3": 0.25, "drive": 0.8, "gain_db": -5},
              {"role": "top", "syn": "crackle", "rate": 500, "band": [2200, 8000], "decay_ms": 50, "len_ms": 160, "gain_db": -6},
              {"role": "top", "syn": "ring", "f": 960, "ratios": [1.0, 2.2, 3.9, 6.8], "decay_ms": 110, "len_ms": 290, "spread": 0.02, "gain_db": -14},
          ]),
          "room": {"t60_ms": 240, "wet_db": -13, "pre_ms": 9, "hpf": 360, "lpf": 4800},
          "bus": {"harm_db": -7, "len_ms": 340, "gate_tail_ms": 50}},
}))
# ================================================================ shot_assault（パルス砲・8 発/秒）
S.append(snd("shot_assault", "主射撃（アサルト・パルス砲）", -23.5, 11000, 190, 8, {"pitch_pct": 4, "vol_db": 1.0}, 3, {
    "A": {"intent": "機関砲の録音を芯に: ドラム給弾の支援火器の頭の割れ + 64 Hz の短い胴 + 205 Hz の叩き（ドッ）+ 電弧のざらつきと弾ける粒",
          "layers": off([
              {"role": "core", "src": "arcade-drum-fed-support-gun-close-dry-report", "var": ["patrol-autocarbine-close-dry-report", "security-submachine-gun-close-dry-report"],
               "trim_ms": [0, 140], "hold_ms": 8, "decay_ms": 30, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 64, "f1": 58, "glide_ms": 30, "decay_ms": 22, "len_ms": 110, "h2": 0.3, "drive": 0.5, "gain_db": -6},
              {"role": "body", "syn": "sub", "f0": 205, "f1": 198, "glide_ms": 25, "decay_ms": 20, "len_ms": 100, "h2": 0.5, "h3": 0.25, "drive": 0.8, "gain_db": -3},
              {"role": "top", "src": "electrical-arc-snap", "trim_ms": [0, 110], "hpf": 2000, "decay_ms": 40, "gain_db": -2},
              {"role": "top", "syn": "crackle", "rate": 700, "band": [2600, 8500], "decay_ms": 38, "len_ms": 110, "gain_db": -5},
          ]),
          "room": {"t60_ms": 140, "wet_db": -13, "pre_ms": 6, "hpf": 400, "lpf": 5500},
          "bus": {"harm_db": -8, "len_ms": 190, "gate_tail_ms": 40}},
    "B": {"intent": "金属の打撃を芯に: 車体の扉の閉まる低い打ち + 72 Hz の胴 + 履帯の張りの弾ける金属の録音 + 非整数比の鳴り（1380 Hz）",
          "layers": off([
              {"role": "core", "src": "car-door-shut-inside", "var": ["closing-an-iron-stove-damper", "drive-fence-stake"], "trim_ms": [0, 130], "hold_ms": 10, "decay_ms": 26, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 72, "f1": 66, "glide_ms": 24, "decay_ms": 20, "len_ms": 100, "h2": 0.45, "h3": 0.2, "drive": 0.7, "gain_db": -7},
              {"role": "top", "src": "armored-track-tensioner-snaps-once", "trim_ms": [0, 90], "hpf": 1500, "decay_ms": 30, "gain_db": -3},
              {"role": "top", "syn": "ring", "f": 1380, "ratios": [1.0, 2.41, 3.87, 6.2], "decay_ms": 45, "len_ms": 120, "spread": 0.03, "gain_db": -12},
              {"role": "top", "syn": "crackle", "rate": 500, "band": [3000, 9000], "decay_ms": 30, "len_ms": 90, "gain_db": -8},
          ]),
          "room": {"t60_ms": 120, "wet_db": -12, "pre_ms": 5, "hpf": 450, "lpf": 6000},
          "bus": {"harm_db": -7, "len_ms": 185, "gate_tail_ms": 40}},
    "C": {"intent": "エネルギーの録音を芯に: 盾が受ける低いエネルギーの打ち + 58 Hz の胴 + 電弧の録音の弾け + 上の帯の雑音と粒",
          "layers": off([
              {"role": "core", "src": "energy-shield-block", "var": ["bright-energy-impact-on-armor", "energy-shield-collapse"], "trim_ms": [10, 150], "hold_ms": 10, "decay_ms": 28, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 58, "f1": 53, "glide_ms": 35, "decay_ms": 24, "len_ms": 110, "h2": 0.6, "h3": 0.35, "drive": 0.9, "gain_db": -5},
              {"role": "top", "src": "decommissioned-conduit-arc", "trim_ms": [0, 60], "hpf": 1200, "gain_db": -2},
              {"role": "top", "syn": "noise", "band": [900, 5000], "decay_ms": 26, "len_ms": 100, "gain_db": -9},
              {"role": "top", "syn": "crackle", "rate": 900, "band": [3200, 9500], "decay_ms": 42, "len_ms": 120, "gain_db": -7},
          ]),
          "room": {"t60_ms": 150, "wet_db": -13, "pre_ms": 7, "hpf": 380, "lpf": 5000},
          "bus": {"harm_db": -6, "len_ms": 195, "gate_tail_ms": 40}},
}))
# ================================================================ shot_support（6 発/秒・締まった打撃 + 澄んだ光の粒）
S.append(snd("shot_support", "主射撃（サポート・ニードル）", -24.0, 12000, 170, 6, {"pitch_pct": 3, "vol_db": 1.0}, 3, {
    "A": {"intent": "コイル式カービンの録音を芯に: 締まった短い割れ + 98 Hz の小さな胴 + 澄んだ光の粒（2350 Hz の非整数比の鳴り）+ 光の弾け",
          "layers": off([
              {"role": "core", "src": "sci-fi-coil-carbine-close-dry-report", "var": ["pocket-backup-pistol-close-dry-report", "pump-scattergun-close-dry-report"], "trim_ms": [0, 120], "hold_ms": 6, "decay_ms": 24, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 98, "f1": 92, "glide_ms": 20, "decay_ms": 18, "len_ms": 90, "h2": 0.4, "h3": 0.2, "drive": 0.5, "gain_db": -8},
              {"role": "top", "syn": "ring", "f": 2350, "ratios": [1.0, 1.47, 2.09, 2.83], "decay_ms": 46, "len_ms": 140, "spread": 0.04, "gain_db": -5},
              {"role": "top", "src": "optical-pulse-snap", "trim_ms": [0, 90], "hpf": 1600, "decay_ms": 30, "gain_db": -6},
              {"role": "top", "syn": "crackle", "rate": 260, "band": [3500, 10000], "decay_ms": 50, "len_ms": 130, "gain_db": -9},
          ]),
          "room": {"t60_ms": 150, "wet_db": -12, "pre_ms": 6, "hpf": 500, "lpf": 7000},
          "bus": {"harm_db": -8, "len_ms": 170, "gate_tail_ms": 40}},
    "B": {"intent": "結晶（ガラス）の割れの録音を芯に: 硬い割れの頭 + 105 Hz の胴 + 230 Hz の叩き + 澄んだ鳴り（3100 Hz）",
          "layers": off([
              {"role": "core", "src": "jar-shatter-on-tile", "var": ["window-glass-shatter", "icicle-drop-onto-stone"], "trim_ms": [0, 110], "hold_ms": 5, "decay_ms": 28, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 105, "f1": 99, "glide_ms": 20, "decay_ms": 17, "len_ms": 90, "h2": 0.35, "drive": 0.5, "gain_db": -2},
              {"role": "body", "syn": "sub", "f0": 230, "f1": 222, "glide_ms": 20, "decay_ms": 15, "len_ms": 80, "h2": 0.4, "h3": 0.2, "drive": 0.6, "gain_db": -3},
              {"role": "top", "syn": "ring", "f": 3100, "ratios": [1.0, 1.34, 1.81, 2.52], "decay_ms": 50, "len_ms": 140, "spread": 0.04, "gain_db": -8},
              {"role": "top", "syn": "noise", "band": [700, 3000], "decay_ms": 16, "len_ms": 70, "gain_db": -8},
          ]),
          "room": {"t60_ms": 140, "wet_db": -12, "pre_ms": 5, "hpf": 550, "lpf": 7500},
          "bus": {"harm_db": -8, "len_ms": 165, "gate_tail_ms": 40}},
    "C": {"intent": "エネルギーの筒がはまる録音を芯に: 機械の締まった掛かり + 92 Hz の胴 + 212 Hz の叩き + 結晶を拾う音の粒 + 鳴り（2700 Hz）",
          "layers": off([
              {"role": "core", "src": "energy-cell-seating", "var": ["modular-prop-empty-cradle-latch", "arcade-revolver-prop-cylinder-latches-shut"], "trim_ms": [10, 120], "hold_ms": 5, "decay_ms": 26, "gain_db": 0},
              {"role": "body", "syn": "sub", "f0": 92, "f1": 87, "glide_ms": 22, "decay_ms": 19, "len_ms": 90, "h2": 0.45, "h3": 0.2, "drive": 0.6, "gain_db": -2},
              {"role": "body", "syn": "sub", "f0": 212, "f1": 204, "glide_ms": 20, "decay_ms": 16, "len_ms": 80, "h2": 0.4, "h3": 0.2, "drive": 0.6, "gain_db": -3},
              {"role": "top", "src": "crystal-pickup-tick", "trim_ms": [0, 130], "decay_ms": 44, "gain_db": -7},
              {"role": "top", "syn": "ring", "f": 2700, "ratios": [1.0, 1.52, 2.3, 3.1], "decay_ms": 42, "len_ms": 130, "spread": 0.04, "gain_db": -9},
          ]),
          "room": {"t60_ms": 150, "wet_db": -12, "pre_ms": 6, "hpf": 500, "lpf": 7000},
          "bus": {"harm_db": -8, "len_ms": 170, "gate_tail_ms": 40}},
}))


# ================================================================ shot_jammer（2 発/秒・いちばん軽く鋭い）・decoy_shot（同じ系統をさらに細く）
def jam(thin=False):
    p = 4.0 if thin else 0.0          # 分身の弾 = 同じ系統を高く・細く
    bd = 4 if thin else 0             # 胴を下げる
    k = 0.62 if thin else 1.0         # 短く
    fk = 1.25 if thin else 1.0
    ln = 200 if thin else 300
    A = {"intent": ("電弧の録音を芯に（ジャマーの A と同じ系統を高く・細く・短く）" if thin else "電弧の録音を芯に: 導管の放電の弾け（扇に開く火花 = 続く小さな弾け）+ 118 Hz の小さな胴 + 電弧のざらつき + 長く散る粒"),
         "layers": off([
             {"role": "core", "src": "decommissioned-conduit-arc", "var": ["hard-shell-energy-cell-cracks-loose", "armor-break-dry-crack-and-scrape"], "trim_ms": [0, round(250 * k)], "pitch_st": p, "decay_ms": round(110 * k), "gain_db": 0},
             {"role": "body", "syn": "sub", "f0": round(118 * fk), "f1": round(110 * fk), "glide_ms": 20, "decay_ms": round(26 * k), "len_ms": 120, "h2": 0.5, "h3": 0.25, "drive": 0.6, "gain_db": -1 - bd},
             {"role": "body", "syn": "noise", "band": [140, 520], "decay_ms": round(22 * k), "len_ms": 100, "gain_db": -6 - bd},
             {"role": "top", "src": "electrical-arc-snap", "trim_ms": [0, round(260 * k)], "hpf": 1500, "pitch_st": p, "decay_ms": round(90 * k), "gain_db": -6},
             {"role": "top", "syn": "crackle", "rate": 420, "band": [2400, 9000], "decay_ms": round(120 * k), "len_ms": round(280 * k), "gain_db": -9},
         ]),
         "room": {"t60_ms": 140 if thin else 200, "wet_db": -13, "pre_ms": 7, "hpf": 600, "lpf": 7000},
         "bus": {"harm_db": -8, "len_ms": ln, "gate_tail_ms": 50}}
    B = {"intent": ("小さな拳銃の録音を芯に（ジャマーの B と同じ系統を高く・細く・短く）" if thin else "小さな拳銃の録音を芯に: 乾いた弾け + 126 Hz の小さな胴 + 電弧のざらつき（長め）+ 鋼の格子に散る火花"),
         "layers": off([
             {"role": "core", "src": "compact-arcade-pistol-dry-snap", "var": ["arcade-sidearm-pop", "light-revolver-shot"], "trim_ms": [0, 120], "pitch_st": p, "decay_ms": round(40 * k), "gain_db": 0},
             {"role": "body", "syn": "sub", "f0": round(126 * fk), "f1": round(118 * fk), "glide_ms": 20, "decay_ms": round(24 * k), "len_ms": 110, "h2": 0.45, "h3": 0.2, "drive": 0.6, "gain_db": -3 - bd},
             {"role": "top", "src": "electrical-arc-snap", "trim_ms": [0, round(280 * k)], "hpf": 1300, "pitch_st": p, "decay_ms": round(100 * k), "gain_db": -2},
             {"role": "top", "src": "spark-shower-across-steel-grating", "trim_ms": [0, round(280 * k)], "hpf": 2500, "decay_ms": round(110 * k), "gain_db": -9},
             {"role": "top", "syn": "crackle", "rate": 300, "band": [2800, 9500], "decay_ms": round(100 * k), "len_ms": round(260 * k), "gain_db": -10},
         ]),
         "room": {"t60_ms": 130 if thin else 190, "wet_db": -13, "pre_ms": 6, "hpf": 650, "lpf": 7500},
         "bus": {"harm_db": -8, "len_ms": ln - 5, "gate_tail_ms": 50}}
    C = {"intent": ("金属の弾ける録音を芯に（ジャマーの C と同じ系統を高く・細く・短く）" if thin else "金属の弾ける録音を芯に: 履帯の張りが弾ける鋭い金属 + 110 Hz の小さな胴 + 鳴り（1900 Hz）+ 散る粒"),
         "layers": off([
             {"role": "core", "src": "armored-track-tensioner-snaps-once", "var": ["arcade-ricochet-on-hanging-steel-panel", "arcade-round-snaps-through-old-plywood"], "trim_ms": [0, round(270 * k)], "pitch_st": p, "decay_ms": round(120 * k), "gain_db": 0},
             {"role": "body", "syn": "sub", "f0": round(110 * fk), "f1": round(103 * fk), "glide_ms": 20, "decay_ms": round(28 * k), "len_ms": 120, "h2": 0.5, "h3": 0.3, "drive": 0.7, "gain_db": -1 - bd},
             {"role": "body", "syn": "noise", "band": [150, 600], "decay_ms": round(20 * k), "len_ms": 90, "gain_db": -6 - bd},
             {"role": "top", "syn": "ring", "f": round(1900 * fk), "ratios": [1.0, 1.71, 2.9, 4.4], "decay_ms": round(70 * k), "len_ms": round(240 * k), "spread": 0.04, "gain_db": -12},
             {"role": "top", "syn": "crackle", "rate": 500, "band": [2600, 9000], "decay_ms": round(110 * k), "len_ms": round(270 * k), "gain_db": -8},
         ]),
         "room": {"t60_ms": 140 if thin else 210, "wet_db": -13, "pre_ms": 7, "hpf": 600, "lpf": 7000},
         "bus": {"harm_db": -8, "len_ms": ln + 5, "gate_tail_ms": 50}}
    return {"A": A, "B": B, "C": C}


S.append(snd("shot_jammer", "主射撃（ジャマー・アーク散弾）", -25.0, 11000, 300, 2, {"pitch_pct": 3, "vol_db": 1.0}, 3, jam(False)))
S.append(snd("decoy_shot", "分身の弾（味方の分身だけ）", -28.0, 7500, 200, 2, {"pitch_pct": 4, "vol_db": 1.0}, 1, jam(True)))

try:
    from mk2 import SPIN
    S += SPIN
except ImportError:
    pass

if __name__ == "__main__":
    for s in S:
        tp = os.path.join(HERE, "tuned_%s.json" % s["name"])
        if os.path.isfile(tp):
            T = json.load(open(tp, encoding="utf-8"))
            for k in T:
                s["cands"][k] = T[k]
        mp = os.path.join(HERE, "meta_%s.json" % s["name"])
        if os.path.isfile(mp):
            s.update(json.load(open(mp, encoding="utf-8")))
    def _strip(o):
        if isinstance(o, dict):
            return {k: _strip(v) for k, v in o.items() if not k.startswith("_")}
        if isinstance(o, list):
            return [_strip(x) for x in o]
        return o
    S = _strip(S)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"sounds": S}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", OUT, len(S))
