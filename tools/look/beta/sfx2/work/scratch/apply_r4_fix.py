# -*- coding: utf-8 -*-
"""第 4 ラウンドの直しを設計の正（data/audio/specs2_parts/*.json）へ当てる。試しの台（fix_r2_try.py mods13〜15）で決めた形と同じ。"""
import glob
import io
import json
import os

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
TAG = "（第 6 版 = 批評の第 4 ラウンドの直し）"
CRK = {"role": "top", "syn": "crackle", "rate": 160, "band": [2000, 8000], "decay_ms": 240, "len_ms": 300, "off_ms": 250, "gain_db": -5.0}


def shimmer(attack, decay, length):
    return {"role": "top", "syn": "noise", "band": [3000, 8000], "attack_ms": attack, "decay_ms": decay, "len_ms": length, "gain_db": -11.0}


MODS = {
    "beam_stun": ([["2", "dur", 0.36], ["3", "dur", 0.36], ["1", "gain_db", -20.0], ["0", "gain_db", 1.0], ["+", "", CRK], ["bus", "len_ms", 580]],
                  "掴んだ後の電気の弾け（2〜8 kHz・250 ms から 300 ms）と放電・牽引の録音を 0.21 → 0.36 秒へ・掴む前の充電の音 −12 dB = 山の後の力 46.3 → 61.1%（§0 の光とエネルギーの技 = C9 の光を E6 の「最大の後の力 ≥ 60%」の側で満たす・役 C 1）。ざらつく電気 = 澄んだリペアと分ける（重心 540 対 705 Hz）"),
    "canopy": ([["4", "f", 1480], ["5", "gain_db", -10.0]],
               "六角の殻の鳴りを 740 → 1480 Hz（1 オクターブ上 = 結晶と光の殻）・弾け +4 dB = 重心 528 → 673 Hz（進む壁 483 Hz と離す・役 C 2）"),
    "wall_push": ([["3", "gain_db", -5.0]],
                  "石の上を擦って進む録音 +3 dB = 石の擦れ（天蓋の結晶と光の殻と分ける・役 C 2）"),
    "shot_tail_support": ([["2", "gain_db", 1.0], ["1", "gain_db", -35.0]],
                          "鳴りの線（1.9 kHz）をほぼ消し、弾け +9.75 dB = 平らさ 0.05 → 0.23・2 kHz より上 14.5 → 24.0%（アサルトの尾 21.9% より上 = 主射撃の明るさの順と同じ向き・役 C 11）= 鳴りでなく放電"),
    "scope_in": ([["+", "", shimmer(20, 200, 260)]], "3〜8 kHz の薄いきらめき = 2 kHz より上 2.1 → 3.5%（E8「重くても鈍くしない」・役 A 8）"),
    "road": ([["+", "", shimmer(40, 220, 360)]], "3〜8 kHz の薄いきらめき = 2 kHz より上 2.0 → 3.4%（E8・役 A 8）"),
    "scan": ([["+", "", shimmer(20, 220, 400)]], "3〜8 kHz の薄いきらめき = 2 kHz より上 2.75 → 5.1%（E8・役 A 8）"),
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
            elif where == "+":
                c["layers"].append(dict(val))
            else:
                c["layers"][int(where)][key] = val
        s["pick_why"] = TAG + why + "。" + s.get("pick_why", "")
        s["r4_fix"] = why
        done.add(s["name"])
        changed = True
    if changed:
        nl = "\r\n" if "\r\n" in raw else "\n"
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1).replace("\n", nl) + nl)
        print("ok", os.path.basename(p))
assert done == set(MODS), set(MODS) - done
print("当てた", len(done))
