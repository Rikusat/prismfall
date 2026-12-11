# -*- coding: utf-8 -*-
# tune8: RUNBOOK_Ric.md の確認部屋の項（BP89〜BP98）を BP88 の後へ足す。前の行（BP78 = CCOpFix・BP79〜BP87 = tune7 の試作）は消さず、頭に「tune8 で変わった」を書き足す。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "RUNBOOK_Ric.md")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
lines = s.split(NL)
i88 = [i for i, l in enumerate(lines) if l.startswith("| BP88 |")]
assert len(i88) == 1, i88
assert not any(l.startswith("| BP89 |") for l in lines)
rows = [
    "| BP89 | 🔴 tune8 段 A（Ric 2026-12-12 00:34・報告 `tools/look/beta/tune8/REPORT_tune8.md`）: 5 ロールで出撃（確認部屋の数字キーで役を替える）| **照準と自機が重なっていない**か（カメラを上げた視点が全ロールの既定 = `xgear.CCCamUpSet 1`・上げ幅 A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m）。オペレーターだけ空きが小さい。並べた画 = `tune8/hud/view_5roles.jpg` |",
    "| BP90 | 同: **H** を押す | 押すたびに 上げた視点 ↔ 前の視点（tune7 までの視点）。画面に字は出ない（ログに 1 行）。同じ事 = `xgear.CCCamViewLow 1 / 0`。上げ幅を変える = `xgear.CCRoleCamUp \"A:D:S:O:J\"`（例 `0.15:0.35:0.30:0.57:0.20` = オペレーターもほかと同じ空き）。オペレーターとジャマーだけ上げる（tune7 の CCOpFix 1）= `xgear.CCCamUpSet 2`・上げない = `0` |",
    "| BP91 | 🔴 同: 確認部屋の「落とし口の練習」のキー | **H → G（仮）**へ移した（H を視点の切り替えに空けた）。G を押すたびに次の落とし口の 40 m 手前へ置かれる |",
    "| BP92 | 同: 左下のパネル・味方の列・キルログ・名札のデフォルメの機体 | **アサルト = 桃と銀の機体・ジャマー = 青紫のとげの機体**（v6 = 入れ替わりを直した）。実際の機体と合っているか。前の画 = `xgear.CCHudChibiVer 5`。並べた画 = `tune8/hud/chibi_v6_vs_hull.jpg` |",
    "| BP93 | 同: 倒される | 復帰の輪の**上の中央**に、**自分を倒した敵のデフォルメの機体**が、**倒した敵のチームの色の枠**で出るか（青の敵に倒された = 青枠）。輪と数字に被っていないか。輪の中に敵の印が残っていないか（近い敵で残っていたのを直した）。前 = `xgear.CCHud3Killer 1`（tune7 = ひし形の印・自チームの色の枠）/ `0`。画 = `tune8/hud/ring_mark.jpg` |",
    "| BP94 | 🔴 tune8 段 B = 操作の試作の 2 回目: **`xgear.CCProto 1`**（切る = `0`）| 既定の組が替わった（組 3）: 無操作 = 牛歩 2.0 m/s / **W = 今の操作と同じ速さと加速**（アサルト 18.75 m/s）/ **Space = 押している間ずっと・速いほど強く押す**（アサルト 約 2 秒で 33.75 m/s）/ Ctrl = ブレーキ / Shift・壁の跳ね返り = tune7 のまま。浮きと滑り = tune7 の強い組のまま |",
    "| BP95 | 同: 組を 1 行で | `xgear.CCProtoSet 4`（おとなしい = 伸び 0.25・上限 × 1.5 = アサルト 28.1 m/s）/ `3`（既定 = 0.5・× 1.8 = 33.75）/ `5`（強い = 1.0・× 2.2 = 41.25）。**tune7 の既定へ戻す = `xgear.CCProtoSet 1`**（0・2 = tune7 のおとなしい・強い）|",
    "| BP96 | 同: 数の口（−1 = 組の値）| `xgear.CCProtoFbGain`（速いほど強くなる分・0 = 一定）・`xgear.CCProtoCap`（速さの上限 = 役の最高速 × これ・**0 = 上限なし** = 天井 60 m/s）・`xgear.CCProtoFbBase`（止まっている時の押す力 = 役の加速 × これ・既定 1.0）・`xgear.CCProtoBounceMax`（跳ね返りで戻る速さの上限 m/s・既定 16・999 = 無し）。「循環」を長く感じたい時の例 = `xgear.CCProtoFbBase 0.5` + `xgear.CCProtoFbGain 1.5`。tune7 からの口（滑り `CCProtoSlide`・浮き `CCProtoLift`・跳ね返り `CCProtoBounce` ほか）は BP85 のまま。表とグラフ = 報告 §B-2・`tune8/proto/push_graph.jpg` |",
    "| BP97 | 同: 速くなった分の確かめ | 外環の縁へ Space で突っ込む（**落ちない**か・跳ね返りが強すぎないか = 戻る速さは 16 m/s まで）/ 最高速でアサルトの Q（突進の間だけ 27 m/s へ落ちる = 今回は合わせていない）/ **G（仮）→ Space で落とし口へ**（最高速で口へ入るとどうなるか = CC は測れていない）/ 敵の拠点の手前の見えない壁は跳ね返らず止まる |",
    "| BP98 | 🔴 「Space を長押ししていれば定期的にブーストが入る」| 今の操作（`xgear.CCProto 0`）= 長押しでは 1 回だけ（アサルト 2.4 秒で切れ、離すまで入らない）。試作 = 押している間ずっと。**周期で入る仕組みは見つからなかった = 作っていない**（報告 §0 の 2・§B-0）。どの形を指していたかを教えてほしい |",
]
lines[i88[0] + 1:i88[0] + 1] = rows
# 前の行に、tune8 で変わった事を書き足す
for (key, add) in (("| BP78 |", " 🔴 tune8: 既定が替わった = カメラを上げた視点が全ロールの既定（BP89・`xgear.CCCamUpSet 1`）。この行の `xgear.CCOpFix` は残っている（`xgear.CCCamUpSet 0` にした上で使う）|"),
                   ("| BP79 |", " 🔴 tune8: 既定の組が 3 に替わった（BP94）。この行の数（牛歩 1.5・W 13.1）は tune7 の既定 = `xgear.CCProtoSet 1` の時の物 |"),
                   ("| BP84 |", " 🔴 tune8: 組 0・1・2 = tune7 のまま残っている。新しい組 = 3・4・5（BP95）|")):
    hit = [i for i, l in enumerate(lines) if l.startswith(key)]
    assert len(hit) == 1, (key, hit)
    l = lines[hit[0]].rstrip()
    assert l.endswith("|") and "🔴 tune8:" not in l
    lines[hit[0]] = l[:-1].rstrip() + add
io.open(P, "w", encoding="utf-8", newline="").write(NL.join(lines))
print("d1 ok")
