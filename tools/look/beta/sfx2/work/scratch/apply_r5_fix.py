# -*- coding: utf-8 -*-
"""第 5 ラウンドの直し + 最後の敵対役の音の指摘を、設計の正（data/audio/specs2_parts/*.json）へ当てる。試しの台（fix_r2_try.py mods16〜20）で決めた形と同じ。"""
import glob
import io
import json
import os

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
TAG = "（第 7 版 = 批評の第 5 ラウンドと最後の敵対役の直し）"
CRY = {"role": "top", "syn": "ring", "f": 3300, "ratios": [1.0, 1.5, 2.18], "decay_ms": 90, "len_ms": 160, "spread": 0.04, "gain_db": -18.0, "off_ms": 3}
MODS = {
    "hit_dealt": ([["8", "decay_ms", 230], ["8", "len_ms", 250], ["bus", "len_ms", 240], ["bus", "gate_tail_ms", 30]],
                  "機体の金属の鳴りの尾を 150 → 230 ms・長さ 193 → 234 ms = アサルトの発砲（179 ms）との長さの比 1.06 → 1.29（C8 の線 1.25 の外）・発砲とのスペクトルの相関 0.621 → 0.513・包絡 0.976 → 0.889（役 C 1 高「当たったかを音で読めない」・敵対役 1-4）。頭の余白 0.22 → 0.86 dB・W5 の余白 0.5 → 1.2 dB。🔴 試して落とした = 胴を 150〜300 Hz へ上げる（敵対役 2-2 = W2 の rise が 10 ms で割れた）"),
    "hit_surface": ([["+", "", CRY]],
                    "小さな結晶の澄んだ鳴り（3.3 kHz・90 ms・−18 dB）= §0「石と結晶」の結晶（役 C 12）・2 kHz より上 5.4 → 7.4%・重心 693 → 759 Hz（石の線 900 Hz の内）。🔴 試して落とした = 120 Hz より下を絞る（役 B 4 = 石の C9「低 ≥ 35%」と W1 を割った）"),
    "fly_up": ([["bus", "len_ms", 380], ["0", "trim_ms", [880, 1260]], ["1", "dur", 0.38], ["2", "dur", 0.38], ["3", "len_ms", 360], ["4", "len_ms", 360]],
               "浮く推進を 308 → 367 ms へ伸ばす = スコープ（287 ms）との長さの比 1.08 → 1.27（役 C 3）。光の線は −6 dB まで 18 ms・山の後 69% で満たす。🔴 試して落とした = スコープを詰める（第 1 段の C1「技の長さ 300〜600 ms」を割った）"),
    "shot_support": ([["room", "wet_db", -11.0], ["room", "t60_ms", 300], ["2", "gain_db", -14.0], ["2", "len_ms", 110]],
                     "短い空間の尾 = t20 70 → 90 ms（役 A 9）・2 kHz の澄んだ線を −3 dB・110 ms に（敵対役 2-6 = 胴より長く残る純音の連打）"),
    "shot_tail_assault": ([["1", "gain_db", -14.0], ["2", "decay_ms", 150.0], ["2", "len_ms", 420]],
                          "尾の低い唸り −3 dB = 300 Hz より下 61 → 44%（敵対役 2-1 = 撃ち間に低音が休まない）・高い弾けの減衰を延ばして t20 230 ms を保つ（W4 の尾の線 200〜600）"),
    "shot_spin_support": ([["1", "noise", 0.5], ["1", "band", [800, 4000]]],
                          "上がる唸りを 1 本の線でなく帯の通る雑音の上がりへ（敵対役 1-9 = おもちゃの「チャージ音」の形）"),
    "armor_break": ([["1", "noise", 0.5]], "前打ちの上がる唸りを雑音寄りに（敵対役 1-9）"),
    "shot_jammer": ([["1", "fade_out_ms", 40]], "低い胴の終わりに 40 ms の減衰（敵対役 1-8 = 低音の塊が縦の縁で切れる継ぎ目）"),
    "recovery_field": ([["4", "fade_out_ms", 120]], "低い胴の終わりに 120 ms の減衰（敵対役 1-8 = 0.68 秒で低音が切れる継ぎ目）"),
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
        s["r5_fix"] = why
        done.add(s["name"])
        changed = True
    if changed:
        nl = "\r\n" if "\r\n" in raw else "\n"
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1).replace("\n", nl) + nl)
        print("ok", os.path.basename(p))
assert done == set(MODS), set(MODS) - done
print("当てた", len(done))
