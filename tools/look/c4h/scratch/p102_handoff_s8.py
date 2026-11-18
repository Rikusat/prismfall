# -*- coding: utf-8 -*-
"""C-4H 段 8: HANDOFF に段 8 の「現在地」を積み、段 7 の塊を判定済みにする。ゲートの行は引数で渡す。
   py -3 -X utf8 p102_handoff_s8.py "<ゲートの行>" """
import os
import sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
gate = sys.argv[1]
p = os.path.join(REPO, "HANDOFF.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
old = "> 🔴 **現在地（2026-11-19 未明 / C-4H 段 7 = "
assert s.count(old) == 1
new = """> 🔴 **現在地（2026-11-19 / C-4H 段 8 = Ric の AC 群の判定の反映〔樹 28 m・カメラだけの柱・体の状態の色・主色の数え方・基準の登録し直し〕+ 5 つ目のロール「ジャマー」と新しい機体 3 体 = 「3 体に乗れて、樹の見えの基準を登録したところ」で止まっている・Ric の AD 群の判定待ち）**
> **やった事**: ① 樹 28 m（T3）= 統制ラン +0.03 / +0.04 ms（線の内・自機は東の外環 = 遠い所）② カメラだけの柱（`xgear.CCCamPillar`・Camera のチャンネルだけ Block・証人 `[CC-CAMPILLAR]`）③ 体の状態の色 = 既定 ④ 主色 = 自機の窓を除く（`xgear_cc_freeze.py`・陰性対照 `--neg-main`）⑤ ロール 5 つ（JAMMER = 表の末尾・仮の値 1.0）⑥ 機体: 前の DEFENDER_01 → JAMMER_01・DEFENDER_NEW → DEFENDER_01・SUPPORT_01（水平に起こした = Ric の答え・`PITCH_FIX` +33°）⑦ 大きさ = 画面の幅をオペレーターにそろえた（推し・0.98 / 0.905 / 1.054）⑧ CLAUDE.md §8 に「選択画面で止まらない決まり」（Ric 2026-11-19）。正典 = docs/83 §12.6・docs/84 §12。
> **数**: カメラの柱 = Camera 2 / 2 止まる・弾と機体は素通り・切ると素通り / 主色 0.529（窓なし 0.502）/ 大きさ（ra・rb）= 幅 ±1%・ディフェンダーは高さ 2.3 倍・面積 3.4〜3.6 倍 / 🔴 チーム色 = 新しいディフェンダーは赤の灯でも体の 92〜98% が青（C-344）。
> **ゲート**: """ + gate + """
> **推しで進めた物**: 大きさ（戻す = `RoleHullK` 1.00 / `xgear.CCRoleHullK`）・ジャマーの仮の値・基準の登録（框 vd に新しいサポートの bot ≒ 60 画素・戻す = scratch c4h7/baseline_registered_b49）。**Ric に決めてもらう物**: RUNBOOK AD 群の 2 つ（チームの見分け C-344・背の高いディフェンダー C-346）。報告 = `REPORT_C4H_8.txt`。
> **判定の後**: 決まった物を入れる → 見えが変われば基準を登録し直す → 盤面 B 全段 × 1。ジャマーのスキル = C-4。🔴 **ネットワーク（docs/85 → docs/86）は Ric が始めると言うまで止まる**。
> **道具**: 大きさ = `bash tools/look/c4h/c4h8/run_ride8.sh <dir> sweep|table` → `tools/look/c4h/c4h5/ride_size.py`（🔴 框のリグは B の状態ごとに A を掛け直す = 状態ごとにロールを書く）/ チーム色 = `run_color_row.sh` → `color_row_measure.py` / カメラの柱 = `tools/look/c4h/c4h7/run_pillar.sh` / 機体 = `tools/look/c4h/apply_gears8.py`（--check / --revert / --verify-ue）・`tools/cc_gear_intake.py`（`FRONT_BY_EYE`・`PITCH_FIX`）。
> 🔴 **罠**: `gears/` のファイル名が登録簿 = 置いた glb は次の content で取り込まれる（向きを決める前に回さない）/ 鍵を使い回すと UE に前の網が残る（02 は在れば取り込まない）/ conform の extras を全機に書くと sha が変わる / 色の帯の赤はマゼンタ（機体の発光）を含めない。
>
> ✅ 判定済み（Ric 2026-11-19 の AC 群 =「クオリティ素晴らしい」→ 上の段 8）・**現在地（2026-11-19 未明 / C-4H 段 7 = """
s = s.replace(old, new)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p102")
