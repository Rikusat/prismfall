# -*- coding: utf-8 -*-
"""RI1 段 1d の締め: HANDOFF.md の更新日の行に段 1d を足し、現在地の行を段 1c の行の前に 1 つ足す（1 回だけ・2 回目は断る）。
使い方: py -3 -X utf8 handoff_s1d.py"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P = r"C:\Users\佐藤　陸\prismfall\prismfall\HANDOFF.md"
t = io.open(P, encoding="utf-8").read()
if "RI1 段 1d（見えの直し 3 回目" in t:
    print("🔴 もう足してある")
    sys.exit(1)
OLD_LU = "> Last updated: **2026-12-21 未明（RI1 段 1c = 見えの直し 2 回目・停電と枠切れをまたいだ）・前 = "
assert t.count(OLD_LU) == 1
t = t.replace(OLD_LU, "> Last updated: **2026-12-21 昼（RI1 段 1d = 見えの直し 3 回目 + 壁の当たりの不具合）・前 = 2026-12-21 未明（RI1 段 1c = 見えの直し 2 回目・停電と枠切れをまたいだ）・前 = ")
OLD_NOW = "> 🔴 **現在地（2026-12-21 未明 / RI1 段 1c（見えの直しだけ）"
assert t.count(OLD_NOW) == 1
NEW = ("> 🔴 **現在地（2026-12-21 昼 / RI1 段 1d（見えの直し 3 回目 + 壁の当たりの不具合）= 済んで Ric の確認部屋の判定待ち・Opus 5.5・枝 main・開発の版のビルド d9・content cont_d5b・梱包はし直していない）**: "
       "報告 = `tools/look/beta/ri1/REPORT_ri1_s1d.md`・途中の状態 = `STATE_s1d.md`。回復のロックの印 = 四角だけ・行き先 = 機体の中心（床から 0.62 m）/ 奥の手の床 = シャーベット（層 5 つ + 3D のかけら・縁のチーム色の輪の線は無し = Ric 05:10）/ 壁（Q）= 細い筋を既定・杭の筋も同じ決まり・**新しい形は口の後ろ**（`xgear.CC5t` のビット 128・既定 切 = Ric が合格したら既定へ + HUD の画素の基準を 1 回だけ登録し直す）。"
       "**壁の当たりの不具合を直した**（元 = 進む壁の押し出しが固まった後も左右対称の半幅で続いていた・台帳 C-430・前の式へ戻す = `xgear.CC5t 111`）。🔴 規則が変わった = 同じ種の基準は z4_det_<字>（段 1d の規則）・前の口で z3。"
       "批評（1 回）= 壁の新しい形 4.53（線を越えた）・床 3.90・弾 4.15（台帳 C-438）。ゲート = 同じ種 8 / 8 + 前の口 2 / 2・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チーム撃破 15 / 15・盤面 B 最小 88.0 fps・HUD の画素の基準 20 / 20 + 陰性対照・描かないサーバー 0 行。"
       "重さ = 床の粒込み + 0.33 ms（線 0.15 の外）・いちばん重い場面 + 0.58 ms・最低 85 fps。確認部屋 = RUNBOOK BP216〜BP221。Ric が決めること = 見えの合否・端の高さ 2.10 m・床の重さ・線に届かない残り・撮影の控え `_archive`（36 フォルダ 2.5 GB）を消してよいか。"
       "ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1d.sh <札> <種類>`・置き場 `C:\\xgear_tools\\ri1s1d\\gates\\`。次 = Ric の判定 → 新しい形を既定へ + 段 2（規則）。`C:\\xgear_tools\\incoming\\` の zip 2 つと `XGEAR_UI_title_v2\\` は触っていない。C: の空き 26 GB。\n>\n")
t = t.replace(OLD_NOW, NEW + OLD_NOW)
io.open(P, "w", encoding="utf-8", newline="").write(t)
c = io.open(P, encoding="utf-8").read()
print("段 1d の現在地", c.count("RI1 段 1d（見えの直し 3 回目 + 壁の当たりの不具合）= 済んで"), "・段 1c の現在地", c.count(OLD_NOW), "・更新日", c.count("2026-12-21 昼（RI1 段 1d"))
