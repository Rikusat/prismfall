# -*- coding: utf-8 -*-
"""r4/fixes.md を判定の出力から作る（前 = 第 4 ラウンドの材料 = r3/*_after・C9 の数は試しの台が直す前の new2 で測った数）。"""
import json
import os
import re
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
sys.path.insert(0, REPO + "/tools/audio")
import xgear_sfx_analyze as A  # noqa: E402

B = {r["name"]: r["m"] for r in json.load(open(REPO + "/tools/look/beta/sfx2/r3/judge2_after.json", encoding="utf-8"))["rows"]}
Aj = json.load(open(REPO + "/tools/look/beta/sfx2/r4/judge2_after.json", encoding="utf-8"))
Af = {r["name"]: r["m"] for r in Aj["rows"]}
J1a = json.load(open(REPO + "/tools/look/beta/sfx2/r4/judge1on2_after.json", encoding="utf-8"))
NEW2 = REPO + "/assets/audio/cc/new2"
_rm = open(REPO + "/tools/look/beta/sfx2/r4/remix_after.md", encoding="utf-8").read().splitlines()
W11T = re.findall(r"\| ([0-9]+ / [0-9]+) = ", next(l for l in _rm if l.startswith("| **W11** K 重み")))[-1]
W12T = [c.strip() for c in next(l for l in _rm if l.startswith("| **W12**")).split("|")][3]
C9_0 = {"beam_stun": (46.3, 560), "canopy": (48.3, 528), "wall_push": (60.9, 498)}   # 前 = 直す前の new2（試しの台の出力）


def c9(n):
    y, fs = A.load(os.path.join(NEW2, n + ".wav"))
    m = A.metrics(y, fs)
    return 100.0 * m["sustain"], m["centroid"], m["attack_ms"]


def f(n, k, d=2):
    return ("%%.%df → **%%.%df**" % (d, d)) % (B[n][k], Af[n][k])


st, cn, wl = c9("beam_stun"), c9("canopy"), c9("wall_push")
L = ["# 第 4 ラウンドの直し（前 → 後）— 音の第 2 段", "",
     "- 批評（Opus 5.5 の記憶の無い 3 体・種 41・写しの手がかり除く・材料に C9 の重心と山の後の力・連射の重ねた谷を足した最初のラウンド）= `critic_A.md`・`critic_B.md`・`critic_C.md`・集計 `critics_summary.md`。陰性対照 A 2/2・B 4/4・C 6/6・崩しの誤り 0。**第 2 段の音の平均 = A 8.01・B 8.04・C 6.96 → 7.67**（r3 8.01）・第 1 段の音 4.97（r3 4.62）= 生の上がり −0.34・差の上がり −0.69。",
     "- 🔴 **下がった理由 = 物差しのぶれ**（`drift_r3_r4.md` = `xgear_sfx_drift2.py`）: 第 3 ラウンドの後に直した 7 個 −0.31・**直していない 30 個（音は同じ）−0.34** = 音が悪くなったのではない。r2 → r3 も同じ形（直した 9 個 +0.09・直していない 28 個 +0.18）。直しの効き（直した − 直していない）は −0.09・+0.03 = もう物差しのぶれより小さい。",
     "- 機械の判定: 前（`../r3/*_after`）= 攻めの線 0・守りの線 0・W11 138 / 138・W12 −21.7 → 後 = **攻めの線 %d・守りの線 %d・W11 %s・W12 %s dBFS・連射の重ねた谷 ✅**。" % (Aj["fails"], J1a["fails"], W11T, W12T),
     "- 数は判定の道具と第 1 段の道具（`xgear_sfx_analyze.metrics`）の出力（`../work/scratch/mk_fixes_r4.py`）。🔴 音は耳で聞いていない。", "",
     "| # | 指摘（役・影響度）| 直し | 前 → 後 |", "|---:|---|---|---|"]
L.append("| 1 | スタンビームが光の印を外す（C 1 中）= −6 dB まで 1 ms・山の後の力 46.3%%（C9 の光 = 立ち上がり ≥ 15 ms か 山の後 ≥ 60%%）| 掴んだ後の電気の弾けと放電・牽引の録音を延ばし、掴む前の充電の音を下げる = E6 の「山の後 ≥ 60%%」の側で満たす。ざらつく電気でリペアの澄んだ光と分ける。🔴 機械の C9 はスタンビームとドローンを測っていなかった（第 1 段の表で言葉が none）= 下の「Ric が決めること」| 山の後の力 %.1f → **%.1f %%**・重心 %.0f → %.0f Hz（リペア 705 Hz）/ low %s |" % (C9_0["beam_stun"][0], st[0], C9_0["beam_stun"][1], st[1], f("beam_stun", "low_db")))
L.append("| 2 | 天蓋 ↔ 進む壁が近い（C 2 中）= 重心 528 / 498 Hz・長さの比 1.14・どちらも 63 Hz が最大の帯 | 天蓋 = 六角の殻の鳴りを 1 オクターブ上（結晶と光の殻）+ 弾け / 進む壁 = 石の上を擦って進む録音 +3 dB | 重心 天蓋 %.0f → **%.0f** Hz・進む壁 %.0f → **%.0f** Hz / 2 kHz より上 天蓋 %s %% |" % (C9_0["canopy"][1], cn[1], C9_0["wall_push"][1], wl[1], f("canopy", "bright_pct", 1)))
L.append("| 3 | サポートの放電の尾が鳴りの線（C 11 低）= 平らさ 0.05・2 kHz より上 14.5%%（アサルトの尾 21.9%% より暗い = 主射撃の明るさの順と逆）| 鳴りの線をほぼ消し、弾けを強める | 平らさ %s・2 kHz より上 %s %%（アサルトの尾 %.1f %%）|" % (f("shot_tail_support", "flat"), f("shot_tail_support", "bright_pct", 1), Af["shot_tail_assault"]["bright_pct"]))
L.append("| 4 | 重い版なのに上が薄い（A 8 低）= スコープ・道・スキャンの 2 kHz より上 2.0〜2.75%%（E8「重くても鈍くしない」）| 3〜8 kHz の薄いきらめき | 2 kHz より上 スコープ %s %%・道 %s %%・スキャン %s %% |" % (f("scope_in", "bright_pct", 2), f("road", "bright_pct", 2), f("scan", "bright_pct", 2)))
L += ["", "## 直さなかった指摘（理由つき）", "",
      "| 指摘 | 理由（試した数）|", "|---|---|",
      "| アサルトの撃ち始めの谷 19.9 → 25 dB を目安（B 6 中）| 線（W8 = 14 dB）は余白 5.9 dB で通る。唸りの胴を −3 dB しても 20.3・低音の脈を深く広くしても 20.4 = 動かない（谷の底は弾の自分の残りで決まっている）。25 dB は批評役の目安で線ではない |",
      "| ドローンが光の印を外す（C 8 低）= −6 dB まで 2 ms・山の後の力 34% | 山の後の回転翼の唸りを延ばしても 37.7% にしか上がらず、リペアビームと C8 の近すぎる組（r_spec 0.956・r_env 0.924・長さの比 1.02）に入った = 戻した。ドローンは第 1 段の表で言葉が none（光でない）= 光の線を当てるかは Ric が決める |",
      "| 当てた ↔ 当てられた（C 3 中 = 2 kHz より上を 20% 前後へ）| 第 3 ラウンドで 11.1 → 13.1% にした時点で頭の余白が 0.38 → 0.22 dB（金属の上の帯は K 重みで大きく数えられる）= これ以上は W2 を割る見込み。批評役 A は同じ音の頭の余白の薄さを指摘している（A 7）= 逆向きの 2 つ |",
      "| アンカーの頭が遅い（C 9 低 = −6 dB まで 37 ms）| 第 3 ラウンドの試しで頭を締めるとインパクトと C8 の近すぎる組（r_spec 0.955・r_env 0.939）に入った = 今のずれた二打が聞き分けを担っている |",
      "| ディフェンダーの余白・40〜120 Hz がオペレーターより少ない（A 6・C 7）| W1 の低音と W10 の小さなスピーカーの際（第 2・第 3 ラウンドの表）|",
      "| 分身の弾の尾がほぼ無い（A 9 低）/ 道の溜めと山の位置（B 10 低）| 上位 5 件の外。道は溜め 250 ms に山 260 ms（C2 の ±50 の内 = 機械は通る・批評役は rise で読んだ）|", ""]
open(REPO + "/tools/look/beta/sfx2/r4/fixes.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
