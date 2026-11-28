# -*- coding: utf-8 -*-
import json, os
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "hits.json")

CANNON = "armored-arcade-cannon-low-report-and-hull-ring"
SCATTER = "pump-scattergun-close-dry-report"
AUTOCAN = "mounted-arcade-autocannon-close-dry-report"
REVOLVER = "heavy-frame-revolver-close-dry-report"
CONC = "close-concussion-wave"
ANVIL = "blacksmith-anvil-strike"
PANEL = "arcade-ricochet-on-hanging-steel-panel"
DOOR = "heavy-metal-door-slam"


def hit_dealt():
    A = {"intent": "砲の録音の低い打撃を芯に（短く切る）+ 金床の録音 + 板の鳴り = 重い弾が装甲を叩く",
         "layers": [
             {"role": "core", "src": CANNON, "var": [SCATTER, AUTOCAN], "trim_ms": [0, 150], "lpf": 2600, "hold_ms": 8, "decay_ms": 34, "gain_db": 0},
             {"role": "body", "syn": "sub", "f0": 84, "f1": 72, "glide_ms": 30, "decay_ms": 38, "len_ms": 150, "h2": 0.35, "h3": 0.12, "drive": 0.6, "gain_db": -5},
             {"role": "top", "src": ANVIL, "trim_ms": [18, 220], "hpf": 500, "decay_ms": 55, "gain_db": -7},
             {"role": "top", "syn": "ring", "f": 690, "decay_ms": 70, "len_ms": 180, "spread": 0.04, "gain_db": -15},
         ],
         "room": {"t60_ms": 170, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": -9, "len_ms": 190, "gate_tail_ms": 40},
         "post": {}}
    B = {"intent": "金属の打撃を芯に（金床 + 鉄の扉）+ 自作の低い胴 = 鉄を叩く硬い音が前",
         "layers": [
             {"role": "core", "src": ANVIL, "trim_ms": [18, 220], "decay_ms": 60, "gain_db": -3},
             {"role": "core", "src": DOOR, "var": ["car-door-shut-inside", "room-door-slam"], "trim_ms": [22, 200], "lpf": 900, "decay_ms": 40, "gain_db": 0},
             {"role": "body", "syn": "sub", "f0": 92, "f1": 78, "glide_ms": 25, "decay_ms": 36, "len_ms": 150, "h2": 0.4, "drive": 0.8, "gain_db": -2},
             {"role": "top", "src": PANEL, "trim_ms": [0, 200], "hpf": 900, "decay_ms": 50, "gain_db": -10},
         ],
         "room": {"t60_ms": 150, "wet_db": -16, "pre_ms": 6, "hpf": 450, "lpf": 5500},
         "bus": {"harm_db": -8, "len_ms": 185, "gate_tail_ms": 40},
         "post": {}}
    C = {"intent": "エネルギーの着弾の録音を芯に + 衝撃波の録音の低域 + 弾ける粒 = 光の弾が装甲で弾ける",
         "layers": [
             {"role": "core", "src": "energy-shield-block", "trim_ms": [8, 200], "decay_ms": 45, "gain_db": -2},
             {"role": "body", "src": CONC, "var": [SCATTER, REVOLVER], "trim_ms": [0, 150], "lpf": 500, "decay_ms": 36, "hold_ms": 6, "gain_db": 0},
             {"role": "top", "src": "bright-energy-impact-on-armor", "trim_ms": [28, 220], "hpf": 700, "decay_ms": 50, "gain_db": -8},
             {"role": "top", "syn": "crackle", "rate": 500, "band": [2200, 7000], "decay_ms": 35, "len_ms": 120, "gain_db": -14},
         ],
         "room": {"t60_ms": 160, "wet_db": -15, "pre_ms": 8, "hpf": 400, "lpf": 5000},
         "bus": {"harm_db": -8, "len_ms": 190, "gate_tail_ms": 40},
         "post": {}}
    return {"name": "hit_dealt", "label": "当てた", "group": "hit", "pri": 2, "target_lufs": -23.5, "lpf_hz": 9000, "len_ms": 190,
            "rate_hz": 8, "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "pick": "A",
            "cands": {"A": A, "B": B, "C": C}, "pick_why": "", "open": ""}


def build():
    return {"sounds": [hit_dealt()]}


if __name__ == "__main__":
    D = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(D, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", OUT, len(D["sounds"]))
