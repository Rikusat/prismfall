# -*- coding: utf-8 -*-
"""r2/fixes.md を判定の出力から作る（数は json から写す）。"""
import json
import os
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
sys.path.insert(0, REPO + "/tools/audio")
import numpy as np  # noqa: E402
import xgear_sfx_analyze as A  # noqa: E402

B = {r["name"]: r["m"] for r in json.load(open(REPO + "/tools/look/beta/sfx2/r1/judge2_after.json", encoding="utf-8"))["rows"]}
Aj = json.load(open(REPO + "/tools/look/beta/sfx2/r2/judge2_after.json", encoding="utf-8"))
Af = {r["name"]: r["m"] for r in Aj["rows"]}
Bc = {c[2].split(" ")[0] + c[0]: c for c in json.load(open(REPO + "/tools/look/beta/sfx2/r1/judge2_after.json", encoding="utf-8"))["cross"]}
J1a = json.load(open(REPO + "/tools/look/beta/sfx2/r2/judge1on2_after.json", encoding="utf-8"))
RM = json.load(open(REPO + "/tools/look/beta/sfx2/r2/remix_after.json", encoding="utf-8"))
BU = json.load(open(REPO + "/tools/look/beta/sfx2/r2/burst_after.json", encoding="utf-8"))
BU0 = json.load(open(REPO + "/tools/look/beta/sfx2/r2/burst_after_nocut.json", encoding="utf-8"))
NEW2 = REPO + "/assets/audio/cc/new2"
import re  # noqa: E402
_rm = open(REPO + "/tools/look/beta/sfx2/r2/remix_after.md", encoding="utf-8").read().splitlines()
_w11 = next(l for l in _rm if l.startswith("| **W11** K 重み"))
_w12 = next(l for l in _rm if l.startswith("| **W12**"))
W11T = "%s（%s）" % (re.findall(r"\| ([0-9]+ / [0-9]+) = ", _w11)[-1], "✅" if _w11.rstrip().endswith("✅ |") else "🔴")
_c = [c.strip() for c in _w12.split("|")]
W12T = "%s dBFS（線 %s・%s）" % (_c[3], _c[4].split("=")[-1].strip(), "✅" if "✅" in _c[5] else "🔴")


def sim(x, z):
    yx, fx = A.load(os.path.join(NEW2, x + ".wav"))
    yz, fz = A.load(os.path.join(NEW2, z + ".wav"))
    return float(np.corrcoef(A.mel_profile(yx, fx), A.mel_profile(yz, fz))[0, 1]), float(np.corrcoef(A.env600(yx, fx), A.env600(yz, fz))[0, 1])


def f(n, k, d=2):
    return ("%%.%df → **%%.%df**" % (d, d)) % (B[n][k], Af[n][k])


S = {("hit_dealt", "shot_assault"): (0.684, 0.976), ("hit_surface", "hit_dealt"): (0.499, 0.955), ("anchor_field", "recovery_field"): (0.931, 0.686), ("impact", "mirage"): (0.924, 0.876)}   # 前 = 試しの台が今の new2 を写す前に測った数
L = ["# 第 2 ラウンドの直し（前 → 後）— 音の第 2 段", "",
     "- 批評（Opus 5.5 の記憶の無い 3 体・種 21・写しの手がかり除く）= `critic_A.md`・`critic_B.md`・`critic_C.md`・集計 `critics_summary.md`。陰性対照 A 2/2・B 4/4・C 6/6。**第 2 段の音の平均 = A 8.18・B 7.76・C 7.62 → 7.85**（第 1 段の音 4.86）= ラウンドの表 `../rounds.md` で「生の平均」横ばい・「差」横ばいでない = 割れた → 第 3 ラウンドへ。",
     "- 機械の判定: 前（このラウンドの材料 = `../r1/*_after`）= 攻めの線 0・守りの線 0・W11 138 / 138・W12 ✅ → 後（`judge2_after.md`・`judge1on2_after.md`・`remix_after.md`）= **攻めの線 %d・守りの線 %d・W11 %s・W12 %s**（`remix_after.md` の行）。" % (
         Aj["fails"], J1a["fails"], W11T, W12T),
     "- 直したのは影響度の上位 5 件（CRITERIA2 §4-5）。数は判定の道具の出力（このファイルは `mk_fixes_r2.py` = 写しの台で json から作った）。🔴 音は耳で聞いていない。", "",
     "| # | 指摘（役・影響度）| 直し | 前 → 後 |", "|---:|---|---|---|"]
a0, b0 = BU["assault"], BU0["assault"]
L.append("| 1 | 連射の谷（B 11 低・見積もり）= 撃ち始めの唸りと撃ち終わりの尾の低音が谷を埋める | 新しい計器 `xgear_sfx_burst2.py`（唸り・尾を重ねた連射に W8 の線を当てる）で測る → 🔴 **アサルトの撃ち始めが線を割っていた**（今までの機械の W8 は弾だけの連射を測っていた）。唸りの 300 Hz より下だけを弾の間で −18 dB 沈める（低音の脈・`bus.low_pulse`）+ UE で撃ち直しに尾を 40 ms で消す（`xgear.CCSfxTailCut 0.04`・0 = 前の形） | アサルトの撃ち始めの谷 12.5 → **%.1f dB**（線 14）・サポート 21.9 → %.1f（直していない）/ 尾の始まりから 0.05 秒の撃ち直し 15.0 → %.1f（音だけ）→ **%.1f dB**（UE の消し）/ 形の low（W1）%s / UE の録音 = 消した 12 回とも弾と同じ時刻・消した後の谷 = 対照と同じ（`tailcut_ue.md`・🔴 消さない方の差は +1.7 dB = bot の撃ち直しが遅い） |" % (
    a0["start_spin_min"], BU["support"]["start_spin_min"], b0["refire_min"]["0.05"], a0["refire_min"]["0.05"], f("shot_spin_assault", "low_db")))
L.append("| 2 | W1・W2 の余白が 0.2〜0.6 dB（A 4・5・12 中〜低）| 主射撃 2（オペレーター・アサルト）・撃破・ray_land の低い胴と芯を少し上げる。W6 の順の差・W5・W7 を線の内に保つ量まで | オペレーター low %s / アサルト low %s・頭 %s / 撃破 low %s・40〜120 Hz %s / ray_land low %s・40〜120 Hz %s（t20 %s ms = 線 300 を保つ）|" % (
    f("shot_operator", "low_db"), f("shot_assault", "low_db"), f("shot_assault", "punch_db"), f("kill", "low_db"), f("kill", "sub_db"), f("ray_land", "low_db"), f("ray_land", "sub_db"), f("ray_land", "t20_ms", 0)))
s1 = sim("hit_dealt", "shot_assault")
L.append("| 3 | 当てた ↔ アサルトの発砲がほぼ同じ形（C 4 中）= 金属の横線が画で見えない | 機体の金属の鳴りを 2.3 kHz の小さな鳴り → 2.0 kHz からの 4 本の非整数比の鳴り（2.0・2.9・4.2・5.7 kHz・150 ms で消える = スペクトログラムの横線・明るい金属）へ。低い胴と頭も上げて W1・W2 を保つ。🔴 試して落とした = ① 鋼に弾が当たる録音（発砲とのスペクトルの相関 0.684 → 0.855 = かえって近づく）② 1.25 kHz からの鳴り（上の層が暗くなり、批評役 C の数で面の着弾に近づいた = 一度当てて、やり直した）| 発砲とのスペクトルの相関 0.684 → **%.3f**・包絡の相関 0.976 → %.3f（🔴 包絡はほぼ動かない = 低い一打と減衰が形を決めている）/ 2〜5 kHz %s %%・5 kHz より上 %s %% / low %s・頭 %s（頭の余白 0.45 → 0.38 dB = 薄くなった）・純音 %s |" % (
    s1[0], s1[1], f("hit_dealt", "harsh_pct"), f("hit_dealt", "high_pct"), f("hit_dealt", "low_db"), f("hit_dealt", "punch_db"), f("hit_dealt", "pure")))
s2 = sim("hit_surface", "hit_dealt")
L.append("| 4 | 面の着弾 ↔ 当てたの上の層が同じ（C 6 中）= 平らさ 0.13 / 0.13・2〜5 kHz 7.5 / 9.0・5 kHz より上 2.0 / 2.2 | 石の砕け（400〜2000 Hz のまばらな粒）と中域の雑音を上げ、ガラスの上の層と 2.5〜8 kHz の粒を 4 dB 下げた = 暗くざらつく石（当てた = 明るい金属と逆の向き）・長さ 236 → 220 ms。🔴 試して落とした = 結晶の澄んだ鳴り（第 1 段の C9「石 = 重心 ≤ 900 Hz」を割った）| 当てたとのスペクトルの相関 0.499 → **%.3f**・包絡 0.955 → %.3f / 2〜5 kHz %s %%（当てた %.2f）・5 kHz より上 %s %%（当てた %.2f）・平らさ %s（当てた %.2f）/ low %s・頭 %s / 長さ %s ms |" % (
    s2[0], s2[1], f("hit_surface", "harsh_pct"), Af["hit_dealt"]["harsh_pct"], f("hit_surface", "high_pct"), Af["hit_dealt"]["high_pct"], f("hit_surface", "flat"), Af["hit_dealt"]["flat"], f("hit_surface", "low_db"), f("hit_surface", "punch_db"), f("hit_surface", "dur_ms", 0)))
s3, s4 = sim("anchor_field", "recovery_field"), sim("impact", "mirage")
L.append("| 5 | 奥の手の帯がそろった・回復 ↔ アンカーが近い（C 5 中）| 包む 2 つ（回復・ミラージュ）の低音を腹（72・84 Hz）→ 胴（118・110 Hz）へ。回復は芯の録音の 300 Hz より下を 180 ms で消える層に分けた。🔴 試して落とした = アンカーの頭を締める（インパクトと C8 の近すぎる組 r_spec 0.955・r_env 0.939 に入った = 今のずれた二打が聞き分けを担っている）| 40〜120 Hz の割合 回復 %s %%・ミラージュ %s %%（アンカー %.1f %%）/ 形の sub 回復 %s・ミラージュ %s（線 −26）/ 回復 ↔ アンカー r_spec %.3f・r_env 0.686 → %.3f |" % (
    f("recovery_field", "sub_pct", 1), f("mirage", "sub_pct", 1), Af["anchor_field"]["sub_pct"], f("recovery_field", "sub_db"), f("mirage", "sub_db"), s3[0], s3[1]))
L += ["", "材料の直し（音は変えていない）: 批評役 B 12「前打ちの無い技の山が遅い」= 材料に第 1 段の C2 の数が無く、別の数（10 → 90% の rise）で読んだ。機械の C2（−6 dB に届くまで ≤ 80 ms）は天蓋 8・バリア 25・進む壁 1 ms で通っている（頭から山の −6 dB の内・後ろにもう 1 段大きい山がある形）→ 第 3 ラウンドの材料から items.md に「頭の無音 ms」「−6 dB まで ms」の 2 列を足す（`xgear_sfx_packet2.py`）。", "",
      "## 直さなかった指摘（理由つき）", "",
      "| 指摘 | 理由（試した数）|", "|---|---|",
      "| 被弾の余白（A 3 = W1 の低音 +0.2・頭 +0.4 → +1 dB / B = 小さなスピーカー +0.27・40〜120 Hz +2.1）| 🔴 **2 つの指摘が逆向き**。12 案を書き出して版 3 つの最小で比べた: 低い胴を上げると W1 は広がるが W10 の小さなスピーカーが割れる（例 low +0.60 / 小さなスピーカー −0.37）、胴の鳴り（190〜266 Hz）を上げると W10 は広がるが大きさの揃え直しで W1 が割れる（low −0.01 / +0.34）。今の音（low +0.11・小さなスピーカー +0.27・純音 +0.03）が両方を通る所 = 今のまま |",
      "| ディフェンダーの下降 0.32（A 6・線 0.35）| 下降は周波数の格子（43 Hz）の 2 つの山の比 = 0.00 か 0.32 か 0.58 に跳ぶ段の数（純音 0.28・おもちゃ形 0 = ピュンの形ではない）。低音の倍音（harm）で 0.00 にできるが、小さなスピーカーの余白が 0.34 → 0.04 に削れる = 今のまま |",
      "| ジャマーの技 ↔ 結晶の技がそろう（C 12 低）| 影響度が低い（上位 5 件の外）= 次のラウンドの材料に出る |",
      "| 全体が大きくなった（B 10 低）| W12 の低音の溜まり −21.5 dBFS（線 −11.0 の内）・W11 138 / 138 = 線の内。面の着弾は長さを 220 ms へ（4 の直し）|",
      "| 奥の手の段の余白 +0.1 LU（A 12 低）| 段の目標の表（被弾 −16 / 奥の手 −16〜−17）が重なる所 = 表を動かすのは Ric（報告に書く）|", ""]
open(REPO + "/tools/look/beta/sfx2/r2/fixes.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))
