# -*- coding: utf-8 -*-
# tune7: RUNBOOK_Ric.md の確認部屋の項（BP72〜BP88）= HUD の直し・デフォルメの画・オペレーターの対策・操作の試作（口の入れ方と 3 つの組・数の口・見る順）。足すだけ
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "RUNBOOK_Ric.md")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
k = "| BP71 | 同: 右上とスキルの列の上 | **空いている**か（Redeem の部品は取り込んだだけで出していない）|"
assert s.count(k) == 1 and "BP72" not in s
ROWS = [
    "| BP72 | 🔴 tune7 段 A（Ric 2026-12-11 17:21・報告 `tools/look/beta/tune7/REPORT_tune7.md`）: bot の試合に入る。自チーム青と赤（`xgear.CCTeamColor 1` / `2`）| **枠の色が自チームの色**か（赤の時 = 味方の列・キルログの線・左下のパネル・復帰の輪の受けが赤）。前（いつも青）= `xgear.CCHud3TeamFrame 0`。並べた画 = `tune7/hud/h3_goal_8c.jpg` |",
    "| BP73 | 同: 上の中央 | 制圧の棒の下の**砂時計が無い**か。戻す = `xgear.CCHud3Hourglass 1` |",
    "| BP74 | 同: 照準 | 大きさが**前の半分**（既定 `xgear.CCHudXhair5 0.175` = 幅 1600 で約 45 px）。5 ロールで見失わないか。前の大きさ = `0.35` |",
    "| BP75 | 同: 左下の自分のパネル | ひし形の受けが左へ寄り、板が **Q のスキルの手前の余白まで**伸び、HP と SHIELD の棒が長いか。角の切り欠きが潰れていないか。前の形 = `xgear.CCHud3Panel 0` |",
    "| BP76 | 同: デフォルメの機体の画（味方の列・自分のパネル・キルログ・味方の頭上の名札）| 4 か所とも、ひし形の枠の線が絵の縁に乗っているか。**キルログ（約 24 px）と名札（約 31 px）で役の見分けが付くか**。場所ごとに今のひし形の印へ戻す = `xgear.CCHudChibi` のビット（1 味方の列 / 2 パネル / 4 キルログ / 8 名札・既定 15）: 例 `xgear.CCHudChibi 3` = キルログと名札だけ v5 の印 / `0` = 全部 v5 の印。画 = `tune7/hud/chibi_places.jpg` |",
    "| BP77 | 同: 倒される | 復帰の輪の**上に離れた**ひし形の印 = **自分を倒した敵のロールの印（敵チームの色）**。輪に被っていないか。落下など相手が居ない時は印が出ない。前（自分のロールの印を輪の上の端に）= `xgear.CCHud3Killer 0` |",
    "| BP78 | 🔴 tune7 段 A-7: オペレーター（とジャマー）で照準と自機の重なりを見る。対策を 1 行で切り替える = `xgear.CCOpFix 0`（今）/ `1`（① カメラを上げる = オペレーター 0.40 m・ジャマー 0.20 m）/ `3`（③ 照準の近くだけ自機を透かす）/ `4`（① + ③）| どれが狙いやすいか。飛んで見下ろした時も。③ は透かしている間 自機の輪郭線が消える（副作用）。並べた画 = `tune7/hud/op_fix_compare.jpg`。細かい数 = `xgear.CCRoleCamUp 0:0:0:0.4:0.2`（A:D:S:O:J の m）・`xgear.CCHullHoleR0 0.035`・`xgear.CCHullHoleR1 0.110`・`xgear.CCHullHoleMin 0`（真ん中に残す濃さ）。② 着弾点の印は作っていない（今の弾は直線 = 印が照準に重なる・報告 §A-7）|",
    "| BP79 | 🔴 tune7 段 B = 操作の試作（人が乗る自分の機体だけ・bot と網は今のまま）: **入れる = `xgear.CCProto 1`**（切る = `0` = 今の操作へすぐ戻る）| 入れた瞬間から: 無操作 = 牛歩（1.5 m/s）/ W = 加速（アサルト 13.1 m/s）/ S = 後退 / **Ctrl = ブレーキ**（B は効かない）/ **Space = 押している間ずっとブースト**（残量なし）/ Shift = 前と同じ（機体は直進・照準は自由・離すと照準へ向き直る）|",
    "| BP80 | 同: Space を押したまま、照準を左右へ振る | 機体の向きは照準へ向くが、**進む向きはすぐには変わらず滑る**か（カーリング・ドリフト）。滑りが足りない / 多すぎるなら BP84 の組か `xgear.CCProtoSlide`（小さい = よく滑る・既定 1.2）|",
    "| BP81 | 同: Space を押したまま Shift を押し、照準を横へ向けて撃つ → Shift を離す | 押している間 = まっすぐ進みながら横へ撃てるか。離すと照準の向きへ向き直るか。向き直りの速さ = `xgear.CCProtoReturnK`（離した後 0.6 秒の舵の利きの倍率・既定 1.0・例 1.5）|",
    "| BP82 | 同: Space を押したまま壁へ当たる | **跳ね返る**か。跳ね返った後に向きを立て直しやすいか（Ric の「重要」）。Space を離して当たると跳ね返らない（前の壁の応答）。強さ = `xgear.CCProtoBounce`（0〜1・既定 0.55）。補助 = `xgear.CCProtoAssist`（ビット: 1 跳ね返った直後 0.45 秒は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵 × 1.5 / 8 続けて跳ね返るほど下限を上げる・既定 15・`0` = 補助なし）|",
    "| BP83 | 同: 外環の縁へ Space で突っ込む・斜めに滑って当たる | **落ちない**か（縁の落下止めで跳ね返る / 沿って滑る）。落とし口は今までどおり落ちる |",
    "| BP84 | 同: 3 つの組を 1 行で = `xgear.CCProtoSet 0`（おとなしい）/ `1`（既定）/ `2`（強い）| 滑り・押す力・行き着く速さ・跳ね返りがまとめて変わる。どの組が近いか。数は報告 §B の表 |",
    "| BP85 | 同: 数の口（どれも −1 = 組の値）| `xgear.CCProtoIdle`（牛歩 m/s）・`xgear.CCProtoNormK`（通常の最高速 = 役の最高速 × これ）・`xgear.CCProtoAccK`（W の加速）・`xgear.CCProtoThrust`（ブーストの押す力 m/s²）・`xgear.CCProtoBoostK`（ブーストの行き着く速さ = 役の最高速 × これ）・`xgear.CCProtoLift`（浮く高さ cm・見た目だけ）・`xgear.CCProtoSlide`（滑り）・`xgear.CCProtoBrakeK`（ブレーキの効き）・`xgear.CCProtoBounce`（跳ね返り）・`xgear.CCProtoBounceMin`（跳ね返る当たりの下限 m/s）・`xgear.CCProtoReturnK`（Shift を離した時の向き直り）・`xgear.CCProtoTurnK`（舵の利き）・`xgear.CCProtoCoast`（キーを離した後に落ちる率）|",
    "| BP86 | 同: Space を押している間のカメラと音 | 画角が広がりアームが少し伸びブラーが強まる（今のブーストの見えをそのまま出している）。押しっぱなしで気になるなら `xgear.CCProtoBoostFx 0`。**ブーストの音は鳴らない**（今の音は「残量が減った時」に鳴る作り = 残量なしでは鳴らない・作り直しは別の回）|",
    "| BP87 | 同: ロールの動きとの重なり | オペレーターの飛行中・落とし口の降下中・アサルトの突進の 0.35 秒 = 今の式のまま（滑らない）。飛行中は Space だけでも前へ進む。ディフェンダーのバリア・ジャマーの透明・サポートのビームは今までどおり。🔴 ジャマーの分身は試作の滑りを持たない（本体だけ滑る = 見分けられる・試作の間の既知の欠け）|",
    "| BP88 | 🔴 デフォルメの画を差し替える時（ディレクターが新しい版を渡した時）| `assets/ui/core_conquest/hud_chibi/XGEAR_HUD_chibi_<役>.png` を置き換え → `py -3 -X utf8 tools/ui/xgear_ui_prep.py` → content 25（`bash tools/look/beta/board/run_ready.sh <名前> --field cc --skip-pull --skip-build --content 25 --no-launch --kill`）。ビルドは要らない（画の数が 5 のまま）。ひし形の外に画素が在れば道具が切って印字する |",
]
s = s.replace(k, k + NL + NL.join(ROWS))
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d1_runbook ok", s.count("| BP7"), s.count("| BP8"))
