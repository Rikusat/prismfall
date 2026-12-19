# DIST1: RUNBOOK_Ric.md に BP202〜BP204 を足す（BP201 の後）+ 報告の字 2 か所（heredoc は逆斜線が化ける = ファイルで回す）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"
p = R + r"\tools\look\beta\dist1\REPORT_dist1.md"
s = io.open(p, encoding="utf-8").read()
for a, b in (("GPU +0.30 ms（傾く機体を描く分 = 確認部屋と同じ重さ）", "GPU +0.30 ms（読み = 傾く機体を描く分・確認部屋では前から払っている重さ）"),
             ("を、読んだ後に消した（2 回とも）", "を、読んだ後に消した（毎回）")):
    if a in s:
        s = s.replace(a, b, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

p = R + r"\RUNBOOK_Ric.md"
s = io.open(p, encoding="utf-8").read()
nl = "\r\n" if "\r\n" in s else "\n"
lines = s.split(nl)
if any(l.startswith("| BP202 |") for l in lines):
    print("BP202 は在る = 足さない")
    raise SystemExit(0)
idx = [i for i, l in enumerate(lines) if l.startswith("| BP201 |")]
assert len(idx) == 1
E = r'"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe" "C:\UE\XGear5\XGear5.uproject"'
DIST = r"C:\xgear_tools\dist1\stage_dist\Windows\XGear5.exe"
OLD = r"C:\xgear_tools\hud4l\stage_dist\Windows\XGear5.exe"
rows = [
    "| BP202 | 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60「そろえる」・報告 `tools/look/beta/dist1/REPORT_dist1.md` §4）: **対戦のクライアントで、ほかの機体の傾き・機首の上下を確認部屋と見比べる**（cmd に貼る）。"
    "① サーバー（bot の試合）= `" + E + " /Game/XGear/Maps/XGear_CCK_HaloB -server -nullrhi -unattended -nosplash -log -port=7787 -log=XGearNet_server.log "
    "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60 -ExecCmds=\"xgear.CCMatch 1, xgear.CCBots 1\"` "
    "② 15 秒ほど待ってから配る版のクライアント = `" + DIST + " -XGearJoin=127.0.0.1:7787` "
    "③ 両方を閉じた後に確認部屋 = `" + DIST + "` → `1` → `Enter` → `1` → `Space`。"
    "前（傾かない）と比べる = ② の代わりに開発の版のクライアント `" + E + " 127.0.0.1:7787 -game -nosplash -log=XGearNet_client.log` で `F2` → `xgear.CCProxyMotion 0`（`1` = 後・既定）"
    " | 曲がる機体が右へ曲がれば右へ倒れ、加速で機首が沈む（確認部屋の bot と同じ）。CC の測り = 同じ機体のサーバーの値との差の平均 傾き 6.10° → 0.61°・機首 1.68° → 0.59°。"
    "足元の灯は確認部屋の bot も一定（0.80 倍）= そのまま（REPORT の Ric が決めること 2）。画 = `tools/look/beta/dist1/img/proxy_motion_compare.jpg`・`mot_roll_NOX.png` |",
    "| BP203 | 🔴 DIST1（報告 §3f）: **丸ごとの梱包の配る版（計器なし）をタイトルから試合まで**（cmd に貼る）: `" + DIST + "` → `1` → `Enter` → `1` → `Space`"
    " | BP185〜BP188・BP196 と同じ物が同じに出る（タイトル・試合の用意・作戦会議・試合の HUD4・M の地図・リスポーン・撃破の知らせ・R のストアの長押しの輪）。"
    "色の仕上げ（彩度・ブルーム・色の表）あり・映り込みの Lumen は切れたまま。CC の測り = 梱包の中身 (a)(b) ✅・製品の版の 20 場面 + ロール 12 場面 ✅ |",
    "| BP204 | 🔴 DIST1（報告 §3a）: **窓を閉じた時にプロセスが消えるまで**（cmd に貼る・タスクマネージャーの「詳細」で `XGear5-Win64-Shipping.exe` を見ながら）。"
    "① 直した配る版 = `" + DIST + "` → 遊んで × で閉じる ② 比べ（前の終わり方）= `" + DIST + " -XGearSlowExit` ③ 前の配る版 = `" + OLD + "`"
    " | ① は約 1 秒で消える。② は 14〜17 秒・③ は 30〜37 秒 残る（CC の測り）。① の後の次の起動も前と同じ速さで画が出る（CC の測り = 差なし）|",
]
for r in reversed(rows):
    lines.insert(idx[0] + 1, r)
io.open(p, "w", encoding="utf-8", newline="").write(nl.join(lines))
print("✅ BP202〜BP204 を足した")
