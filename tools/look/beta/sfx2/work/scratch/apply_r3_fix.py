# -*- coding: utf-8 -*-
"""第 3 ラウンドの直しを設計の正（data/audio/specs2_parts/*.json）へ当てる。試しの台（fix_r2_try.py mods10〜11・opt_one.py c_hd4 の d）で決めた形と同じ。"""
import glob
import io
import json
import os

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
TAG = "（第 5 版 = 批評の第 3 ラウンドの直し）"
SLAM2 = {"role": "top", "src": "heavy-metal-door-slam", "off_ms": 480, "hpf": 300, "decay_ms": 90, "gain_db": -9.0}
CRACK = {"role": "top", "src": "concrete-fountain-rim-hard-impact-and-scatter", "hpf": 1800, "decay_ms": 140, "gain_db": -8.0}
CHIME = {"role": "top", "syn": "ring", "f": 1960, "ratios": [1.0, 1.5, 2.0], "decay_ms": 380, "len_ms": 800, "off_ms": 80, "spread": 0.01, "gain_db": -13.0}
SNAP = {"role": "top", "syn": "noise", "band": [3000, 8000], "decay_ms": 6, "len_ms": 12, "attack_ms": 0.3, "gain_db": -6.0}
MODS = {
    "hit_dealt": ([["2", "gain_db", 1.8], ["0", "gain_db", 3.5], ["7", "gain_db", -2.0], ["6", "gain_db", 0.8], ["1", "gain_db", -6.0]],
                  "金床の録音（2 kHz より上の本物の金属の鳴り）+2.8 dB・パネルの留め金 −1.5 dB・芯の頭 +2 dB・芯の低い層 +3 dB = 2 kHz より上 11.1 → 13.1%（アサルトの発砲 12.0% より上 = §0「発砲より重い衝撃 + 金属」・役 C 1）。🔴 頭の余白 0.38 → 0.22 dB（金属の上の帯は K 重みで大きく数えられ、揃え直しで頭が下がる = 引き換え）。🔴 試して落とした = 1.6 kHz の鳴り（基音が 2 kHz より下 = 明るさがかえって下がる）"),
    "anchor_field": ([["4", "gain_db", -4.0], ["+", "", SLAM2], ["1", "gain_db", 4.5]],
                     "鎖の走り +3 dB・480 ms に 2 段目の鉄の打ち（縫い止める = 据わる 2 段の形）・低い胴 +0.5 dB で余白を保つ = 鉄と鎖のアンカー ↔ 石と土のインパクト（役 C 2）。2 kHz より上 9.6 → 11.2%（インパクト 5.3%）。🔴 試して落とした = 鉄の鳴りを大きく・胴を小さく（W1・W7 を割った）"),
    "impact": ([["4", "gain_db", -5.0], ["+", "", CRACK], ["1", "gain_db", 3.6]],
               "石の縁が割れる録音（2 kHz より上・頭）と瓦礫の崩れ +2 dB = 石と土の衝撃・低い胴 +0.6 dB で余白を保つ（役 C 2）"),
    "mirage": ([["2", "f", 2360], ["3", "f", 2502], ["4", "f", 2652], ["5", "f", 2810], ["6", "f", 2980], ["7", "f", 3158]],
               "6 体の像の澄んだ鳴りを 1 オクターブ上（1.2〜1.6 → 2.4〜3.2 kHz）= 明るい像・2 kHz より上 8.6 → 17.5%（回復 7.0%）= 回復の区画と分ける（役 C 3 = 第 2 ラウンドの直しで 2 つの胴をそろえた副作用）。🔴 試して落とした = 弾けの粒・放電の録音を足す（まばらで力が小さく、明るさが動かない）"),
    "recovery_field": ([["4", "gain_db", 0.0], ["+", "", CHIME]],
                       "澄んだ癒やしの鳴り（1.96 kHz・3 本・380 ms）を薄く足す = 回復の澄んだ横線・118 Hz の胴 +1.5 dB で W1 の余白を戻す（−16.17 → −15.99）（役 C 3）"),
    "shot_operator": ([["room", "t60_ms", 380], ["1", "gain_db", 0.9], ["0", "decay_ms", 120], ["+", "", SNAP]],
                      "頭に 12 ms の鋭い割れ（3〜8 kHz・5 kHz より上 0.72 → 1.24%）・芯の減衰 88 → 120 ms と部屋 300 → 380 ms で尾を伸ばす（t20 150 → 170 = 窓 150〜400 の下の端から離す）・胴 +0.7 dB で W6 の真ん中（ディフェンダーと 1.8・アサルトと 1.7 dB）（役 A 6・役 C 6）"),
    "shot_jammer": ([["bus", "len_ms", 215], ["2", "decay_ms", 130], ["4", "decay_ms", 150], ["4", "len_ms", 190], ["room", "t60_ms", 330], ["1", "gain_db", -12.0], ["0", "gain_db", -5.8]],
                    "いちばん軽く鋭い = 尾を詰めた（長さ 287 → 208 ms・t20 190 → 170 ms = オペレーターより長くない）・胴と芯 +1 dB 前後で W1・W2 の余白を保つ（役 C 7）"),
}
done = set()
for p in sorted(glob.glob(REPO + "/data/audio/specs2_parts/*.json")):
    raw = io.open(p, encoding="utf-8", newline="").read()
    d = json.loads(raw)
    changed = False
    for s in d["sounds"]:
        if s["name"] not in MODS:
            continue
        ops, why = MODS[s["name"]]
        c = s["cands"][s["pick"]]
        for where, key, val in ops:
            if where == "bus":
                c.setdefault("bus", {})[key] = val
            elif where == "room":
                c.setdefault("room", {})[key] = val
            elif where == "+":
                c["layers"].append(dict(val))
            else:
                c["layers"][int(where)][key] = val
        s["pick_why"] = TAG + why + "。" + s.get("pick_why", "")
        s["r3_fix"] = why
        done.add(s["name"])
        changed = True
    if changed:
        nl = "\r\n" if "\r\n" in raw else "\n"
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1).replace("\n", nl) + nl)
        print("ok", os.path.basename(p))
assert done == set(MODS), set(MODS) - done
print("当てた", len(done))
