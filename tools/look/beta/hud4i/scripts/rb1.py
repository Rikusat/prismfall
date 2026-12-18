# -*- coding: utf-8 -*-
"""HUD4i: RUNBOOK_Ric.md に確認部屋の順（BP190〜BP194）を足す（BP189 の行の後ろ）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/RUNBOOK_Ric.md"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
lines = s.split("\n")
idx = [i for i, l in enumerate(lines) if l.startswith("| BP189 |")]
assert len(idx) == 1, idx
assert not any(l.startswith("| BP190 |") for l in lines)
add = [
    "| BP190 | 🔴 HUD4i（Ric 2026-12-18・docs/78 §5z-55・報告 `tools/look/beta/hud4i/REPORT_hud4i.md`）: 開発の版の確認部屋で、細い円の真上（12 時）= `M`（全体の地図）の丸の縁と出撃の輪・右下のミニマップの丸の縁・作戦会議の秒読みの輪とポインターの輪（`xgear.CCHudMock 5`）| 線が**切れていない**。比べ = `xgear.CCH4ArcClose 0`（前 = 1 px の切れ目）↔ `1.5`（既定）。継ぎ目の 1 画素が周りより明るく / 暗く見えないか（測り = 最大 14 階調・前の切れ目は最大 179 階調）。画 = `tools/look/beta/hud4i/img/fix1_arc_close.png` |",
    "| BP191 | 同: 節の丸の中（左上の味方の列・左の撃破の札・左下の自分の板・右下のミニマップの枠・右上の品の枠の、線の角に付く小さな丸）| 丸の中に**細い線が無い**（前 = 薄い線が丸の中を横切っていた。夜の空の前で見えやすい）。切り替えの口は無い（部品の絵を直した）= 前の見えは画 `img/fix2_node_hairline.png`。🔴 ストアで選んだ品の枠（光る枠）の丸は触っていない（丸の中に光が入る）|",
    "| BP192 | 同: 本当に倒された時のリスポーンの画面（確認部屋で的に倒される。見本の場面 `xgear.CCHudMock 3` では出ない）| 画面の下の真ん中（「リスポーンします」の上の辺り）に、**オレンジ色のにじみ（古い板）が無い**。比べ = `xgear.CCH4DeadOld 1`（前）↔ `0`（既定）。画 = `img/fix3_dead_old_plate.png` |",
    "| BP193 | 同: 試合に入って**最初に** `R`（ストア）→ 品を左クリックで長押し | **最初の長押しから**輪（水色の弧）が満ちる（前 = 開発の版だけ、その起動で初めての輪が数フレーム出なかった。製品の版は前から出る）。前の作りで見る = 起動の行に `-ExecCmds=\"xgear.CCH4RadialEnsure 0\"`（🔴 起動の後に替えても戻らない = 影は 1 度揃うとそのまま）|",
    "| BP194 | 同: 対戦の形（HUD4h の BP180 と同じ起動の行）で、**クライアントで入った側**が敵を倒す | 撃破の印（砕ける結晶）が、倒した瞬間に相手の位置に出て、**約 1.8 秒**で薄れて消える（CC の測り = 出るまで 0.10〜0.21 秒・出ている 1.65〜1.73 秒）。🔴 依頼の「3 秒」とは合わない = 作りは 1.8 秒（3 秒 = 行を選ぶ窓）。3 秒にするかは Ric の判断（REPORT §4）。相手がカメラの後ろへ回ると、そこで消える |",
]
lines[idx[0] + 1:idx[0] + 1] = add
s = "\n".join(lines)
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok", idx[0] + 1)
