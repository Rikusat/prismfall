# -*- coding: utf-8 -*-
"""HUD4l: RUNBOOK_Ric.md の BP198 を「見なくてよい（判定済み）」にし、その後に BP199（直したクライアントと確認部屋の見比べ）・BP200（遠くの縁の帯を遊びの中で見る）・
  BP201（ロールと赤の場面の基準の前後の画）を足す。起動の命令は 1 行 = 1 回の Enter（cmd に貼る）。2 度当てると止まる。"""
import io
import sys

P = r"C:\Users\佐藤　陸\prismfall\prismfall\RUNBOOK_Ric.md"
t = io.open(P, encoding="utf-8").read()
if "| BP199 |" in t:
    sys.exit("🔴 もう在る（BP199）")
ED = r'"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe" "C:\UE\XGear5\XGear5.uproject"'
SRV = ED + r' /Game/XGear/Maps/XGear_CCK_HaloB -server -nullrhi -unattended -nosplash -log -port=7787 -log=XGearNet_server.log -ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60 -ExecCmds="xgear.CCMatch 1, xgear.CCBots 1"'
CLI = ED + r' 127.0.0.1:7787 -game -nosplash -log=XGearNet_client.log'
ROOM = ED + r' /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log'
old_head = "| BP198 | 🔴 HUD4k（Ric の判断待ち・直していない = REPORT §10 の 1）: "
assert t.count(old_head) == 1
t = t.replace(old_head, "| BP198 | ✅ 見なくてよい（Ric 2026-12-19 に判定済み = そろえる・docs/78 §5z-59 → HUD4l で直した = BP199 で見る）。前の行: 🔴 HUD4k（Ric の判断待ち・直していない = REPORT §10 の 1）: ")
i = t.index("| BP198 |")
j = t.index("\n", i)
rows = [
    "| BP199 | 🔴 HUD4l（Ric 2026-12-19・docs/78 §5z-59「そろえる」・報告 `tools/look/beta/hud4l/REPORT_hud4l.md` §2）: **直した対戦のクライアントの見えを、確認部屋と見比べる**。"
    "① サーバー（bot の試合）= `" + SRV + "` ② 15 秒ほど待ってからクライアント = `" + CLI + "` ③ 両方の窓を閉じた後に確認部屋 = `" + ROOM + "` → `1` → `Enter` → 作戦会議 → 試合。"
    "出撃した所で `Ctrl`（ブレーキ）を押したままにすると止まる = 同じ景色（照準の上にコアの印と「184 m」）で見比べやすい"
    " | クライアントの色が確認部屋と同じ（空と遠くの建物の色が濃い・機体の縁の光のにじみ・色の表）。CC の測り = 同じ所・同じ空の時刻で、帯の色の平均の差 0.5 階調以内（前 = 最大 16 階調）。並べた画 = `tools/look/beta/hud4l/img/field_4way_l2.jpg`（A 前 / A' 後 / B 確認部屋 / D Ric の画）。"
    "前の見えと比べる = クライアントで `F2` → `xgear.LAClient 0`（前）↔ `xgear.LAClient 3`（後・既定）・`1` = 色の仕上げだけ（Lumen は前のまま）。"
    "🔴 重さ: クライアントは前の見えより**軽くなった**（1920×1080・往復 100 ms・bot あり = 58.7 → 95.5 fps・3 本 36 段）= 前はクライアントだけ Lumen（光の回り込みと映り込み）を描いていた。"
    "🔴 そろっていない物（報告の「Ric が決めること」）= ほかの機体の傾き・足元の灯の強弱はクライアントでは出ない（その値をクライアントへ配っていない）。光の尾は確認部屋でも出ない（`xgear.CCTrail 0` = Ric 2026-11-22）。窓はクライアント = 枠なしの全画面 1920×1080・確認部屋 = 1600×900 |",
    "| BP200 | 🔴 HUD4l（Ric = 直さない・まず見る・報告 §3）: **遠くの縁の暗い帯が、遊びの中で見えるか**。確認部屋 = `" + ROOM + "` → `1` → `Enter` → 作戦会議 → 試合。"
    "出撃した所で `Ctrl`（ブレーキ）を押したまま止まり、まっすぐ前（照準の上にコアの印・その下に小さなひし形と「184 m」の字）を見る"
    " | 見る所 = 小さなひし形の左右に伸びる**床の遠い縁の細い横線**（奥の建物の足元・約 184 m 先・1600×900 の窓で x 770〜850・y 345〜356 の辺り）。画 = `tools/look/beta/hud4l/img/band_place_day.jpg`（黄の枠）。"
    "何が起きるか（CC の測り = 時間を止めた同じ瞬間の枚）: 止まっている景色では、**68 コマごとに、続けて 3 コマだけ**線が 20〜25 階調 暗くなる（90〜95 fps で 約 0.7 秒に 1 回・1 回 約 0.03 秒）= 細い線の小さなまたたき。"
    "🔴 HUD4k で書いた「17 コマに 1 回」は、撮りの項目（4 コマおき）で数えた周期だった = 訂正。動いている時に見えるかは未測定（これを Ric が見る）。"
    "比べたい時だけ: `F2` → `r.AntiAliasingMethod 1`（輪郭の処理を FXAA に = 帯は消える・縁がぎざぎざになる）→ 戻す = `r.AntiAliasingMethod 4` か起動し直し（製品の設定は変えていない） |",
    "| BP201 | 🔴 HUD4l（報告 §4）: **画素の基準の前と後の画**（ゲームではなく画を開く）。ロールの 4 組 = `tools/look/beta/hud4l/img/role_prevnew_role1_red.jpg`〜`role4_red.jpg`・HUD の赤の 2 場面 = `prevnew_day_hud_red.jpg`・`prevnew_night_kill_red.jpg`・変わる途中の並び = `red_course_day_hud_red.jpg`・`red_course_night_kill_red.jpg`"
    " | 変わったのは**赤へ色を替える場面の、床の遠い縁の細い線の色だけ**（前 = 青紫が残る / 後 = 赤）。理由 = 前の基準は「色を替えて 3 コマ後」の枚 = 輪郭の処理（TSR）が前のコマの色を覚えていて、細い線がまだ移る途中だった。今は 67 コマ後の落ち着いた色。"
    "ほかの場面（ロールの 8 場面・HUD の 18 場面）は塊の和 0。ゲームの見えは変えていない（撮り方の基準だけ） |",
]
t = t[:j + 1] + "\n".join(rows) + "\n" + t[j + 1:]
io.open(P, "w", encoding="utf-8", newline="\n").write(t)
print("✅ BP198 を判定済みに・BP199〜BP201 を足した")
