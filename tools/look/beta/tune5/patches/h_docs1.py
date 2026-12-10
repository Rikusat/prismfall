# -*- coding: utf-8 -*-
# Ric 2026-12-10 17:30〜17:52（試合中の HUD = クロスヘアと敵の印の差し替え）の文（ゲートに依らない分）: RUNBOOK BP38〜BP41（確認部屋で Ric が見る順）
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
rel = "RUNBOOK_Ric.md"
t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
crlf = "\r\n" in t
L = t.replace("\r\n", "\n").split("\n")
hits = [i for i, l in enumerate(L) if l.startswith("| BP37 | ")]
assert len(hits) == 1 and not any(l.startswith("| BP38 | ") for l in L)
L[hits[0] + 1:hits[0] + 1] = [
    "| BP38 | 🔴 Ric 2026-12-10 の追記（試合中の HUD の部品）①: 確認部屋か試合で、ロールを 5 つ切り替える | **照準が自分のロールの形**になっているか（アサルト = 輪 + 長い十字 / ディフェンダー = 太い弧 4 つ + 点の輪 / サポート = 輪 + ＋ / オペレーター = 目盛り + 左右の弧 / ジャマー = 三角 4 つ）。狙いの点が分かるか・敵の機体を隠さないか・当てた時の印や右クリックの線は前のまま出るか。大きさ = `xgear.CCHudXhairK 1.2`（既定 1.0）。前の線の照準へ = `xgear.CCHudMatchParts 0` |",
    "| BP39 | 同 ②: 敵を見る（近い敵・遠い敵）| 頭上の印が**相手のロールの印つきの盾**になっているか（前 = 赤い逆三角 + 八角の紋章）。近い = 大きめ・遠い = 小さめで、遠くても役の印が読めるか。当てた時（2 秒）とスキャン中だけ、印の下に体力の棒が出るか（出る条件は前のまま）。大きさ = `xgear.CCHudMarkK 1.2`（既定 1.0）|",
    "| BP40 | 同 ③: 色の決め方（🔴 Ric が決めること）| 既定 = **画面の色の決まりに合わせる**（自分の照準 = 青の絵・相手の印 = 赤の絵 = 機体の光と括弧と同じ色。今のゲームは「自分のチーム = 青・相手 = 赤」の相対色で、自機は必ずチーム A）。Ric の文の「赤チームなら赤の照準・青チームの敵は青の印」の見え = `xgear.CCHudTeamArt 2`（絵だけ逆）で確かめられる。チームの番号で決める = `xgear.CCHudTeamArt 1`（A = 青・B = 赤 = 今は既定と同じ見え）。並べた画 = `tools/look/beta/tune5/hud/hud_parts_near.jpg`・`hud_parts_far.jpg` |",
    "| BP41 | 同 ④: 明るい床（白い石）と暗い所の両方で | 照準と印が背景に沈まないか（絵の光は半透明 = 暗い下敷きを足してある）。下敷きの濃さ = `xgear.CCHudPartShadow 0.8`（既定・0 = 下敷きなし = 絵のまま）。⚠ 赤のサポートと赤のオペレーターの照準は、原本の絵の端で光が少し切れている（既定の色では使わない絵）|",
]
out = "\n".join(L)
io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(out.replace("\n", "\r\n") if crlf else out)
print("written", rel)
