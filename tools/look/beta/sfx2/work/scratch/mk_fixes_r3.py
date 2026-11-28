# -*- coding: utf-8 -*-
"""r3/fixes.md を判定の出力から作る（数は json から写す・前 = 第 3 ラウンドの材料 = r2/*_after）。"""
import json
import os
import re
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
sys.path.insert(0, REPO + "/tools/audio")
import numpy as np  # noqa: E402
import xgear_sfx_analyze as A  # noqa: E402

B = {r["name"]: r["m"] for r in json.load(open(REPO + "/tools/look/beta/sfx2/r2/judge2_after.json", encoding="utf-8"))["rows"]}
Aj = json.load(open(REPO + "/tools/look/beta/sfx2/r3/judge2_after.json", encoding="utf-8"))
Af = {r["name"]: r["m"] for r in Aj["rows"]}
J1a = json.load(open(REPO + "/tools/look/beta/sfx2/r3/judge1on2_after.json", encoding="utf-8"))
NEW2 = REPO + "/assets/audio/cc/new2"
_rm = open(REPO + "/tools/look/beta/sfx2/r3/remix_after.md", encoding="utf-8").read().splitlines()
_w11 = next(l for l in _rm if l.startswith("| **W11** K 重み"))
_w12 = next(l for l in _rm if l.startswith("| **W12**"))
W11T = re.findall(r"\| ([0-9]+ / [0-9]+) = ", _w11)[-1]
W12T = [c.strip() for c in _w12.split("|")][3]
cross = {c[2]: c[1] for c in Aj["cross"]}
w6 = [c[2] for c in Aj["cross"] if c[0] == "W6 順"]
SIM0 = {("impact", "anchor_field"): (0.957, 0.789), ("mirage", "recovery_field"): (0.903, 0.646), ("hit_dealt", "hit_taken"): (0.758, 0.954), ("hit_dealt", "shot_assault"): (0.636, 0.974),
        ("impact", "mirage"): (0.923, 0.871), ("anchor_field", "mirage"): (0.962, 0.794)}   # 前 = 試しの台が直す前の new2 で測った数（fix_r2_try.py の出力）


def sim(x, z):
    yx, fx = A.load(os.path.join(NEW2, x + ".wav"))
    yz, fz = A.load(os.path.join(NEW2, z + ".wav"))
    return float(np.corrcoef(A.mel_profile(yx, fx), A.mel_profile(yz, fz))[0, 1]), float(np.corrcoef(A.env600(yx, fx), A.env600(yz, fz))[0, 1])


def f(n, k, d=2):
    return ("%%.%df → **%%.%df**" % (d, d)) % (B[n][k], Af[n][k])


def s_(x, z):
    a0 = SIM0[(x, z)]
    a1 = sim(x, z)
    return "スペクトル %.3f → **%.3f**・包絡 %.3f → %.3f" % (a0[0], a1[0], a0[1], a1[1])


L = ["# 第 3 ラウンドの直し（前 → 後）— 音の第 2 段", "",
     "- 批評（Opus 5.5 の記憶の無い 3 体・種 31・写しの手がかり除く）= `critic_A.md`・`critic_B.md`・`critic_C.md`・集計 `critics_summary.md`。陰性対照 A 2/2・B 4/4・C 6/6・崩しの誤り 0（集計の道具を直した後）。**第 2 段の音の平均 = A 8.31・B 8.38・C 7.34 → 8.01**（第 1 段の音 4.62）= `../rounds.md` で「生の平均」+0.16 横ばい・「差」+0.39 横ばいでない = また割れた → 第 4 ラウンドへ。",
     "- 機械の判定: 前（このラウンドの材料 = `../r2/*_after`）= 攻めの線 0・守りの線 0・W11 138 / 138・W12 −21.6 → 後（`judge2_after.md`・`judge1on2_after.md`・`remix_after.md`・`burst_after.md`）= **攻めの線 %d・守りの線 %d・W11 %s・W12 %s dBFS・連射の始めと終わりを重ねた谷 ✅**。" % (Aj["fails"], J1a["fails"], W11T, W12T),
     "- 直したのは影響度の上位 5 件（CRITERIA2 §4-5）。大事な音どうしの取り違え（当てた ↔ 当てられた・敵の奥の手どうし）は「試合で困る」に入れて上に置いた。数は判定の道具の出力（このファイルは `../work/scratch/mk_fixes_r3.py` で json から作った）。🔴 音は耳で聞いていない。", "",
     "| # | 指摘（役・影響度）| 直し | 前 → 後 |", "|---:|---|---|---|"]
L.append("| 1 | 当てたの指紋が当てられたと発砲に重なる・§0「発砲より重い衝撃 + 金属」の 2 kHz より上が発砲より少ない（C 1 中）| 金床の録音（本物の金属の鳴り・2 kHz より上）を上げ、パネルの留め金を下げ、芯の頭と低い層を上げる。🔴 試して落とした = 1.6 kHz の鳴り（基音が 2 kHz より下 = 明るさがかえって下がった・頭が線を割った）| 2 kHz より上 %s %%（アサルトの発砲 %.1f %%）/ 当てられたと %s / 発砲と %s / 頭 %s（🔴 余白 0.38 → 0.22 dB = 引き換え）|" % (
    f("hit_dealt", "bright_pct", 1), Af["shot_assault"]["bright_pct"], s_("hit_dealt", "hit_taken"), s_("hit_dealt", "shot_assault"), f("hit_dealt", "punch_db")))
L.append("| 2 | インパクト ↔ アンカーが近い = 敵の奥の手どうし（C 2 中）| アンカー = 鉄と鎖（鎖の走り +3 dB・480 ms に 2 段目の鉄の打ち）/ インパクト = 石と土（石の縁が割れる録音・瓦礫の崩れ +2 dB）。低い胴を 0.5 dB 上げて W1・W7 の余白を保つ。🔴 試して落とした = 鉄の鳴りを大きく・胴を小さく（W1・W7 を割った）| 2 kHz より上 アンカー %s %%・インパクト %s %% / %s（🔴 機械の近さはほとんど動いていない = 2 段目の打ちと鎖の走りは画と耳で読む）/ low アンカー %s・インパクト %s |" % (
    f("anchor_field", "bright_pct", 1), f("impact", "bright_pct", 1), s_("impact", "anchor_field"), f("anchor_field", "low_db"), f("impact", "low_db")))
L.append("| 3 | ミラージュ ↔ 回復が近い = 敵の奥の手どうし（C 3 中・🔴 第 2 ラウンドの直し 5 で 2 つの胴をそろえた副作用）| ミラージュ = 6 体の像の鳴りを 1 オクターブ上（明るい像）/ 回復 = 澄んだ癒やしの鳴り（1.96 kHz）を薄く・胴を戻す。🔴 試して落とした = ミラージュに弾けの粒・放電の録音（まばらで明るさが動かない）| 2 kHz より上 ミラージュ %s %%・回復 %s %% / %s / インパクトとも %s |" % (
    f("mirage", "bright_pct", 1), f("recovery_field", "bright_pct", 1), s_("mirage", "recovery_field"), s_("impact", "mirage")))
L.append("| 4 | 遅い主射撃の尾が窓の下の端・オペレーターの鋭い割れが弱い・ジャマーの尾がオペレーターより長い（A 5・6 高〜・C 6・7 低）| オペレーター = 頭に 12 ms の鋭い割れ（3〜8 kHz）・芯の減衰と部屋で尾を伸ばす / ジャマー = 尾を詰め、胴と芯で W1・W2 を保つ / ディフェンダー = 今のまま（下）| オペレーター t20 %s ms・5 kHz より上 %s %% / ジャマー 長さ %s ms・t20 %s ms・low %s・頭 %s |" % (
    f("shot_operator", "t20_ms", 0), f("shot_operator", "high_pct", 2), f("shot_jammer", "dur_ms", 0), f("shot_jammer", "t20_ms", 0), f("shot_jammer", "low_db"), f("shot_jammer", "punch_db")))
L.append("| 5 | W6 の順の余白が細い（A・C 5 低）| ディフェンダー（−15.1）とアサルト（−18.5）の間 3.4 dB にオペレーターを真ん中に置く（両側 1.7 dB が限り = ディフェンダーは W1 と W10 の際で上げられない・アサルトを下げると重さが減る）| %s |" % (" / ".join(w6[:2])))
L += ["", "材料の直し（音は変えていない）: ① 連射の表 `trains.md` に「唸りを重ねた連射の谷」「尾の後に撃ち直した谷」（役 B「材料に無い」）② 全部の項目に C9 の「重心 Hz」「最大の後の力 %」（役 C「材料に無い」）。唸り・尾は第 2 段にしか無い音（材料に 1 行ずつ）= 目隠しは変わらない。", "",
      "## 直さなかった指摘（理由つき）", "",
      "| 指摘 | 理由 |", "|---|---|",
      "| ディフェンダーの尾（A 5 = t20 170・窓 150〜400 の下寄り → 220〜300）| 部屋の尾を強くしても t20 は動かず（尾が最大の −20 dB より下で消える）、W1 の低音が線を割った（−13.0）= W1（低音）と W10（小さなスピーカー）の際に居る（第 2 ラウンドの表）= 今のまま |",
      "| 被弾の余白（A 4・B 11 = 低音 +0.2・頭 +0.4・小さなスピーカー +0.27）| 第 2 ラウンドの表のとおり 2 つの指摘が逆向き（12 案で確かめた）= 今のまま |",
      "| 全体が大きくなった（B 8 中 =「今は直さない」）| W12 −21.7 dBFS（線 −11.2 の内）・W11 138 / 138。役 B 自身が「次に低音を足す時は溜まりと中央の大きさを一緒に出す」と書いた = 第 4 ラウンドの直しから表に足す |",
      "| 面の着弾に結晶が無い（C 8 低）| 第 2 ラウンドで結晶の鳴りを足すと第 1 段の C9（石 = 重心 ≤ 900 Hz）を割った。今の重心 693 Hz = 石の線の内。上位 5 件の外 |",
      "| 技・右クリックの胴の層がそろう（C 9 低）| 上位 5 件の外・C8 の近すぎる組は 0（判定の道具）|",
      "| 奥の手の段の余白 +0.1 LU（A 12 低）| 段の目標の表（被弾 −16 / 奥の手 −16〜−17）が重なる所 = 表を動かすのは Ric（報告に書く）|", ""]
open(REPO + "/tools/look/beta/sfx2/r3/fixes.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))
