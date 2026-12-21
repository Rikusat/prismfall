# -*- coding: utf-8 -*-
"""RI1 段 1d: RUNBOOK_Ric.md に確認部屋の行 BP216〜BP221 を足し、段 1c の BP212〜BP215 に判定済みの印を付ける（1 回だけ・2 回目は断る）。
命令 = 窓つきで起こした 1 行（C:/xgear_tools/ri1s1d/room_<札>/command.txt）を 1 字ずつ写す。
使い方: py -3 -X utf8 runbook_s1d.py"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RB = r"C:\Users\佐藤　陸\prismfall\prismfall\RUNBOOK_Ric.md"
R = "C:/xgear_tools/ri1s1d/"


def cmd(tag):
    s = io.open(R + "room_%s/command.txt" % tag, encoding="utf-8-sig").read().strip()
    assert s.startswith('"C:\\Program Files\\Epic Games\\UE_5.7\\Engine\\Binaries\\Win64\\UnrealEditor.exe" "C:\\UE\\XGear5\\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log -ExecCmds="'), tag
    assert s.endswith('"') and "\n" not in s, tag
    return "`" + s + "`"


txt = io.open(RB, encoding="utf-8").read()
if "| BP216 |" in txt:
    print("🔴 BP216 がもう在る = 足さない")
    sys.exit(1)
lines = txt.split("\n")
idx = [i for i, l in enumerate(lines) if l.startswith("| BP215 |")]
assert len(idx) == 1, idx
J = "（**判定済み** Ric 2026-12-21 02:17・docs/96 §6.13 → 段 1d の %s）"
marks = {"BP212": ("BP216", "🔴 RI1 段 1c"), "BP213": ("BP218", "🔴 RI1 段 1c"), "BP214": ("BP217 = 細い筋を既定に入れた", "🔴 RI1 段 1c"), "BP215": ("BP221", "RI1 段 1c")}
for i, l in enumerate(lines):
    for bp, (to, head) in marks.items():
        p = "| %s | " % bp
        if l.startswith(p):
            assert l[len(p):].startswith(head), (bp, l[:80])
            lines[i] = p + (J % to) + "RI1 段 1c" + l[len(p) + len(head):]
new = [
    "| BP216 | 🔴 RI1 段 1d（Ric 2026-12-21 05:10・報告 `tools/look/beta/ri1/REPORT_ri1_s1d.md` §3 ①）: **縁どりの無い奥の手（シャーベットの床）**（cmd に貼る・1 行 = 1 回の Enter・何も押さずに見る・窓が黒い間は起動の途中 20〜60 秒・自機が中心で 9.5 秒ごとに出る・19 秒ごとに 自チーム〔赤い杭〕↔ 敵チーム〔青い杭〕が自動で入れ替わる）: "
    + cmd("f1") + " | 床のふちにチームの色の輪の線が無いこと（自チームも敵チームも）・範囲の端がシャーベットの広がりだけで読めるか・細かい粒と砕けたかけらとひびの網目で「氷のつぶて感」が出たか。床を横切る細い桃色の線は盤面の床の線（場が無い時も在る） |",
    "| BP217 | 🔴 RI1 段 1d（報告 §3 ②）: **壁（Q）の新しい形**（cmd に貼る・1 行 = 1 回の Enter・壁が 12 秒ごとに 1 枚・22 m 先に立つ・W で近づける）: "
    + cmd("w2") + " | 三角に割った結晶の連なり・頂の波・端ほど低い形・面ごとの明暗と縁の照りと内の光で存在感が戻ったか。合格なら新しい形を既定に入れ、HUD の画素の基準を 1 回だけ登録し直す |",
    "| BP218 | 🔴 RI1 段 1d（報告 §3 ③）: **回復のロックの印**（cmd に貼る・1 行 = 1 回の Enter・3.5 秒ごとに左の味方へ飛ぶ・斜めから見る置き方・自チーム青）: "
    + cmd("h4") + " | 丸い破線の輪が無く、四角（角の印）だけになったか・印と弾の行き先が機体の真ん中になったか（前は約 0.9 m 上の名札の高さ）。照準の丸（いつもの HUD）は触っていない |",
    "| BP219 | RI1 段 1d（報告 §3・**見たい時だけ**）: **壁の今の形 ↔ 新しい形**（cmd に貼る・24 秒ごとに 2 枚ずつ入れ替わる = 新しい形 2 枚 → 今の形 2 枚 → …）: "
    + cmd("w3") + " | 前の形と並べて見たい時だけ |",
    "| BP220 | RI1 段 1d（報告 §3・**見たい時だけ**）: **割れた節を自分で抜ける**（cmd に貼る・壁が固まって 0.5 秒後に真ん中の 1 枚が割れる・W で走って隙間を抜ける。CC は 1 台 70 / 70・サーバー + クライアント 45 / 45 で閉じた）: "
    + cmd("w4") + " | 割れた所で止められずに抜けられるか（見えない壁が残っていないか）を手で確かめたい時だけ |",
    "| BP221 | RI1 段 1d（報告 §3・**見たい時だけ**）: 重さと並べた画 = `C:\\xgear_tools\\ri1s1d\\cmp\\` の `weight_field_1c_1d.jpg`（切・段 1c・段 1d と ms・止めた姿）・`weight_field_particles_s1d.jpg`（粒込み / 粒なしと ms・昼と夜・実時間） | 床の重さ（粒込み + 0.33 ms・線 0.15 の外）を受けるか・粒を減らしてよいか |",
]
lines[idx[0] + 1:idx[0] + 1] = new
out = "\n".join(lines)
io.open(RB, "w", encoding="utf-8", newline="").write(out)
chk = io.open(RB, encoding="utf-8").read()
for bp in ("BP212", "BP213", "BP214", "BP215", "BP216", "BP217", "BP218", "BP219", "BP220", "BP221"):
    n = sum(1 for l in chk.split("\n") if l.startswith("| %s | " % bp))
    print(bp, n, "行", "✅" if n == 1 else "🔴")
print("判定済みの印", chk.count("（**判定済み** Ric 2026-12-21 02:17・docs/96 §6.13"))
