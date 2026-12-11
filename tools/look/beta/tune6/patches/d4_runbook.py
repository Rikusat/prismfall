# -*- coding: utf-8 -*-
# tune6 段 4 の記録: RUNBOOK_Ric.md の BP 群に BP64〜BP71（HUD の全刷新・照準 v5）を足す（BP63 の行の次・足すだけ）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "RUNBOOK_Ric.md")
s = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
L = s.split(nl)
i = [k for k, l in enumerate(L) if l.startswith("| BP63 |")]
assert len(i) == 1 and not any(l.startswith("| BP64 |") for l in L)
ROWS = [
    "| BP64 | 🔴 tune6 段 4（Ric 2026-12-11・報告 `tools/look/beta/tune6/REPORT_tune6.md` §4）: bot の試合に入る（HUD の全刷新は既定で入っている = `xgear.CCHud3 1`）。自チーム青と赤（`xgear.CCTeamColor 1` / `2`）| 上の中央（得点の板・コアの印 3 つ・制圧の棒）・左上（味方の列・その下のキルログ）・左下（自分のパネル = HP と SHIELD の棒だけ・SHIELD は 0% のまま）が、完成の画に近いか。自チームがいつも左か。字（Chakra Petch 斜体）が読めるか。並べた画 = `hud3/h3_goal_compare.jpg` |",
    "| BP65 | 同: **前の HUD 全体へ戻す** = `xgear.CCHud3 0`（すぐ切り替わる・照準と印も前の絵・字も前の書体）| 戻るか。新しい方が良いか。並べた画 = `hud3/h3_old_new.jpg` |",
    "| BP66 | 同: 照準の大きさ = `xgear.CCHudXhair5 0.35`（既定 = 画の 0.35 = 幅 1600 で約 90 px）。例 `0.30` / `0.40` / `0.45` | 5 ロールそれぞれで、的が見やすい大きさか。敵に重ねた時に敵を隠さないか。当たった時の反応（色・揺れ）は前のまま。拡大の画 = `hud3/v5_xhair_marks.jpg` |",
    "| BP67 | 同: 枠の下の暗い板の濃さ = `xgear.CCHud3Back 0.60`（既定）。例 `0.40` / `0.80` / `0`（敷かない）| 明るい床と白い結晶の前で、字と枠が沈まないか。濃すぎて盤面を隠さないか |",
    "| BP68 | 同: 倒される（敵の中へ入る）| 復帰待ちの輪（自チームの色・上から時計回りに満ちる）・輪の中の残り秒・「RESPAWN」・輪の上の自分のロールの印。真ん中の撃破の札が**出ない**か（声と音はそのまま）。輪の向きを逆にする（残りの分だけ光る）= `xgear.CCHud3Ring 1` |",
    "| BP69 | 同: 終盤の暗闇の中（確認部屋で `xgear.CCDarkNow 2` か、試合の残り 1:40 から）| 暗闇の中で HUD が明るすぎないか。下げる案 = `xgear.CCHudDarkDim 0.7`（既定 1.0 = 変えない・板と字と線だけ下がる・照準と敵の印は下げない）。並べた画 = `hud3/h3_dark_dim.jpg` |",
    "| BP70 | 同: 味方が 4 行になった時の見え（5 対 5 の下見 = 起動の引数に `xgear.CCTeamSize 5`・編成は前の物 = ジャマーなし）| 味方の列が 4 行になり、キルログがその分下へずれるだけか。画 = `hud3/h3_5v5_4rows.jpg` |",
    "| BP71 | 同: 右上とスキルの列の上 | **空いている**か（Redeem の部品は取り込んだだけで出していない）|",
]
L[i[0] + 1:i[0] + 1] = ROWS
io.open(P, "w", encoding="utf-8", newline="").write(nl.join(L))
print("d4 ok")
