# -*- coding: utf-8 -*-
# Ric 2026-12-10 20:05 の追記 2（試合中の HUD の変更）の文（ゲートに依らない分）: RUNBOOK BP42〜BP46（確認部屋で Ric が見る順）
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
rel = "RUNBOOK_Ric.md"
t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
crlf = "\r\n" in t
L = t.replace("\r\n", "\n").split("\n")
hits = [i for i, l in enumerate(L) if l.startswith("| BP41 | ")]
assert len(hits) == 1 and not any(l.startswith("| BP42 | ") for l in L)
L[hits[0] + 1:hits[0] + 1] = [
    "| BP42 | 🔴 Ric 2026-12-10 20:05 の追記 2 ②: 左下の自分のパネル | 窓の大きい印と左上の札の小さい印が、**ひし形の枠 + 自分のロールの印**（自分のチームの色）になっているか。大きさは前の印と同じくらいか。前へ = `xgear.CCHudSelfMark 0` |",
    "| BP43 | 同 ③: 敵を倒す・倒される | キルログが**左の味方の列の下**に出るか（右上は空く）。倒した側と倒された側の印が、ロールの印 + それぞれのチームの色か。味方の列・ほかの表示と重ならないか（味方が 4 人の時・5 行出た時）。前へ = `xgear.CCHudFeedLeft 0`（右上へ）・`xgear.CCHudFeedMark 0`（前の印）。画 = `tools/look/beta/tune5/hud/hud2_feed.jpg`・`hud2_full.jpg` |",
    "| BP44 | 同 ④-1: 右クリックを押したまま（5 ロール）| スキルの列の右の丸が**右クリックの資源の残量 %**（4 役 = 左下の雷の棒と同じ EN・オペレーター = 飛行の EN）として減り、離すと戻るか。奥の手の % は F の枠の真ん中に出る（丸から移した）。前へ = `xgear.CCHudRingAlt 0`（丸 = 奥の手）。🔴 雷の棒と丸は同じ物を 2 か所に出している = どちらかを別の用へ回すかは Ric が決める |",
    "| BP45 | 同 ④-2: 奥の手（F）の枠 | 🔴 「残り秒」は**作っていない**（溜まり方が時間だけでない = +1 /s・コアの内部 +2 /s・与ダメと回復 40 ごとに +1 = 秒に直せない）。今 = F の枠に % と満ちる扇。秒で見せたい時の案は報告に書いた（Ric が決める）|",
    "| BP46 | 同 ④-3: 右クリックを押す・離す | 右クリックの枠が、押している間 少し沈む（7% 縮む + 少し暗く）か。押した時に 0.1 秒で沈み、離すと 0.15 秒で戻るか（強すぎ・弱すぎ）。前へ = `xgear.CCHudAltPress 0`。画 = `tools/look/beta/tune5/hud/hud2_skillrow.jpg` |",
]
out = "\n".join(L)
io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(out.replace("\n", "\r\n") if crlf else out)
print("written", rel)
