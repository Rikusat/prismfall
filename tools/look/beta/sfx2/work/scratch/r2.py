# -*- coding: utf-8 -*-
"""批評の第 1 ラウンドの直し = 残した候補の作りを書き換える（tuned_*.json・"_" で始まる鍵 = 探しの幅 = 断片には書かない）。"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))


def ld(n):
    return json.load(open(os.path.join(HERE, "tuned_%s.json" % n), encoding="utf-8"))


def sv(n, T):
    json.dump(T, open(os.path.join(HERE, "tuned_%s.json" % n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------- shot_defender A: 自作の鳴り（310 Hz の線）→ 装甲の板の録音。層の終わりを長い下りに
T = ld("shot_defender"); c = T["A"]; L = c["layers"]
c["intent"] = "砲の録音を芯に: 装甲車の砲の低い発砲と車体の鳴り + 47 Hz の胴 + 150 Hz の叩き + 装甲の板が鳴る録音（機体の金属・自作の鳴りは使わない）+ 発砲の息 + 短い部屋"
L[0].update({"decay_ms": 80, "_dr": [50, 105], "fade_out_ms": 40, "gain_db": -7.5})
L[1].update({"decay_ms": 45, "_dr": [30, 70], "fade_out_ms": 30})
L[2].update({"decay_ms": 45, "_dr": [25, 60], "fade_out_ms": 30, "gain_db": -22.0})
L[3] = {"role": "top", "src": "armor-plate-dropped-on-a-padded-mat", "trim_ms": [73, 340], "hpf": 180, "decay_ms": 90, "_dr": [50, 115], "fade_out_ms": 50, "gain_db": -12.0}
L[4].update({"decay_ms": 40, "_dr": [20, 70], "fade_out_ms": 30, "gain_db": -20.0})
c["room"].update({"t60_ms": 240, "_tr": [120, 300]})
sv("shot_defender", T)

# ---------------- shot_operator A: 録音の芯を上げる・金床の録音を鳴りの主に・自作の鳴りは頭の後で減る
T = ld("shot_operator"); c = T["A"]; L = c["layers"]
c["intent"] = "ライフルの録音を芯に: 鋭い割れ + 58→50 Hz に沈む胴 + 176 Hz の叩き + 金床の録音の鳴り（金属の鳴りの主）+ 頭だけの短い鳴り（830 Hz・45 ms で減る）"
L[0].update({"decay_ms": 75, "_dr": [45, 88], "fade_out_ms": 40, "gain_db": -11.0})
L[1].update({"decay_ms": 45, "_dr": [30, 65], "fade_out_ms": 30})
L[2].update({"decay_ms": 25, "_dr": [15, 45], "fade_out_ms": 25})
L[3].update({"hpf": 700, "decay_ms": 70, "_dr": [40, 100], "fade_out_ms": 40, "gain_db": -15.0})
L[4].update({"decay_ms": 40, "_dr": [20, 55], "len_ms": 220, "fade_out_ms": 50, "gain_db": -20.0})
c["room"].update({"t60_ms": 180, "wet_db": -16.0, "_tr": [100, 260]})
sv("shot_operator", T)

# ---------------- shot_assault A: 電弧の録音を足す・弾ける高い成分を上げる・300 Hz より上の短い尾
T = ld("shot_assault"); c = T["A"]; L = c["layers"]
c["intent"] = "機関砲の録音を芯に: ドラム給弾の支援火器の頭の割れ + 64 Hz の短い胴 + 205 Hz の叩き（ドッ）+ 導管の放電の録音の弾け + 電弧のざらつき + 弾ける粒 + 300 Hz より上だけの短い部屋"
L[0].update({"decay_ms": 38, "_dr": [20, 45], "fade_out_ms": 30})
L[1].update({"_dr": [12, 26]})
L[2].update({"_dr": [12, 26]})
arc = {"role": "top", "src": "decommissioned-conduit-arc", "trim_ms": [0, 60], "hpf": 1500, "fade_out_ms": 15, "gain_db": -10.0}
L[3].update({"decay_ms": 40, "_dr": [20, 60], "fade_out_ms": 25, "gain_db": -13.0})
L[4].update({"decay_ms": 45, "_dr": [20, 70], "fade_out_ms": 25, "gain_db": -12.0})
c["layers"] = [L[0], L[1], L[2], arc, L[3], L[4]]
c["room"].update({"t60_ms": 200, "_tr": [100, 260]})
sv("shot_assault", T)

# ---------------- shot_support A: 澄んだ光の粒（鳴り）を主に・雑音の粒を引く
T = ld("shot_support"); c = T["A"]; L = c["layers"]
c["intent"] = "コイル式カービンの録音を芯に: 締まった短い割れ + 98 Hz の小さな胴 + 澄んだ光の粒（2350 Hz からの非整数比の鳴り = 高域の線）+ 光の弾け"
L[0].update({"decay_ms": 30, "_dr": [18, 40], "fade_out_ms": 25})
L[1].update({"decay_ms": 12, "_dr": [8, 22]})
L[2].update({"decay_ms": 45, "_dr": [35, 70], "len_ms": 150, "fade_out_ms": 40, "gain_db": -11.0})
L[3].update({"_dr": [12, 35], "fade_out_ms": 20})
L[4].update({"decay_ms": 30, "_dr": [15, 50], "fade_out_ms": 20, "gain_db": -18.0})
c["room"].update({"t60_ms": 160, "_tr": [80, 200]})
sv("shot_support", T)

# ---------------- shot_tail_assault A: 低い唸りを短く（低音の尾 ≤ 230 ms）
T = ld("shot_tail_assault"); c = T["A"]; L = c["layers"]
c["intent"] = "導管の放電の録音（続く弾け）+ 沈んでいく太い唸り 175→78 Hz（250 ms で消える = 次の発砲の下に低音を残さない）+ 散っていく粒"
L[0].update({"_dr": [120, 240], "fade_out_ms": 60})
L[1].update({"len_ms": 250, "fade_out_ms": 90})
L[2].update({"_dr": [80, 200], "fade_out_ms": 60})
sv("shot_tail_assault", T)

# ---------------- shot_spin_support A / decoy_shot B は数だけ（探しの目当てで動かす）
T = ld("shot_spin_support"); c = T["A"]
c["layers"][1]["gain_db"] = -15.0   # 澄んだ唸り 240→560 を上げる
c["layers"][2]["gain_db"] = -17.0   # 低い支えを下げる
c["layers"][3]["gain_db"] = -19.0
sv("shot_spin_support", T)
print("r2 done")
