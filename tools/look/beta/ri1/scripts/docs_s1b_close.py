# -*- coding: utf-8 -*-
"""RI1 段 1b の締めの記録: 報告の命令の行を窓つきで起こした command.txt から写す（1 字ずつ同じ）・RUNBOOK BP208〜BP210・HANDOFF・台帳 C-424 / C-425・GATES（docs/96 は Ric が置く文書 = CC は書き足さない）。
  2 回当てると落ちる（同じ行が 2 つにならない）= 行の数を assert で確かめる。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"
D = "C:/xgear_tools/ri1s1b/"


def rd(p):
    return io.open(p, encoding="utf-8-sig", newline="").read()


def wr(p, s, nl):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))


def load(p):
    raw = rd(R + p)
    nl = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), nl


def one(s, a, p):
    assert s.count(a) == 1, (p, a[:50], s.count(a))


cmd = {k: rd(D + "room_%s/command.txt" % t).strip() for k, t in (("F", "f2"), ("FB", "f2c"), ("H13", "h13c"), ("H15", "h15c"))}
for k, v in cmd.items():
    assert v.startswith('"C:\\Program Files\\Epic Games') and v.endswith('"') and "\n" not in v, k
assert cmd["FB"] == cmd["F"].replace("xgear.CCTeamColor 2", "xgear.CCTeamColor 1")
assert cmd["H15"] == cmd["H13"].replace("xgear.CCRiHealK 1.3", "xgear.CCRiHealK 1.5")

# --- 報告 ---
p = "tools/look/beta/ri1/REPORT_ri1_s1b.md"
s, nl = load(p)
for k in ("F", "H13", "H15"):
    one(s, "{CMD_%s}" % k, p)
    s = s.replace("{CMD_%s}" % k, cmd[k])
wr(R + p, s, nl)
print("ok", p)

# --- RUNBOOK ---
p = "RUNBOOK_Ric.md"
s, nl = load(p)
assert "| BP208 |" not in s
a5, a6 = "| BP205 | 🔴 RI1 段 1（", "| BP206 | 🔴 RI1 段 1（"
one(s, a5, p); one(s, a6, p)
s = s.replace(a5, "| BP205 | （🔴 段 1b で **BP208 に置き換え** = この行は手で起こすと自機が 2 m/s で前へ進み続ける）RI1 段 1（")
s = s.replace(a6, "| BP206 | （🔴 段 1b で **BP209・BP210 に置き換え** = 同じ）RI1 段 1（")
ls = s.split("\n")
i7 = [i for i, x in enumerate(ls) if x.startswith("| BP207 |")]
assert len(i7) == 1
rows = [
    "| BP208 | 🔴 RI1 段 1b（Ric 2026-12-20・報告 `tools/look/beta/ri1/REPORT_ri1_s1b.md` §3 ①）: **スローフィールドの杭**（cmd に貼る・1 行 = 1 回の Enter・何も押さずに見る・起動 20〜30 秒・9.5 秒ごとに 16 m 前へ出る・味方 2 機が杭の中・自チーム赤）: `%s` | 杭が結晶に見えるか・チームの色に寄っているか（奥の白〜紫のコアの結晶と見分けがつくか）・終わりに砕けるか・**中の機体が読めるか**。見たい時だけ = 行の中の `xgear.CCTeamColor 2` を `1` にすると自チーム青 |" % cmd["F"],
    "| BP209 | 🔴 RI1 段 1b（報告 §3 ②）: **回復の弾 1.3 倍**（cmd に貼る・1 行 = 1 回の Enter・3.5 秒ごとに 15 m 前の同じ味方へ飛ぶ・自チーム青・試合の始めの 3 秒だけ中央の上に HUD の合図が重なる = 2 発目から見る）: `%s` | 拍動が体ぜんぶの動きに見えるか（縮みながら進む → 開きながら漂う・糸が遅れる）・画が浮いていないか・大きさ |" % cmd["H13"],
    "| BP210 | 🔴 RI1 段 1b（報告 §3 ②）: **回復の弾 1.5 倍**（BP209 と同じ形・大きさだけ違う）: `%s` | **1.3 倍と 1.5 倍のどちらが良いか**（CC の推し = 1.3） |" % cmd["H15"],
    "| BP211 | RI1 段 1b（報告 §3 ③・**見たい時だけ**）: 段 1 と並べた画（同じ秒・上 = 段 1 / 下 = 段 1b）= `C:\\xgear_tools\\ri1s1b\\cmp\\s1_vs_s1b_field.jpg`・`s1_vs_s1b_heal.jpg` | 段 1 から良くなったか |",
]
ls[i7[0] + 1:i7[0] + 1] = rows
wr(R + p, "\n".join(ls), nl)
print("ok", p)

# --- HANDOFF ---
p = "HANDOFF.md"
s, nl = load(p)
a = "> Last updated: **2026-12-20 朝（RI1 段 1 = VFX の土台と見本 2 つ）"
one(s, a, p)
s = s.replace(a, "> Last updated: **2026-12-20 夕（RI1 段 1b = 見えの直し）・前 = 2026-12-20 朝（RI1 段 1 = VFX の土台と見本 2 つ）")
b = "> 🔴 **現在地（2026-12-20 朝 / RI1 段 1 = 済んで"
one(s, b, p)
now = ("> 🔴 **現在地（2026-12-20 夕 / RI1 段 1b（見えの直しだけ）= 済んで Ric の確認部屋の判定待ち・Fable 5.2・枝 main・開発の版のビルド b10・content b8・梱包はし直していない）**: "
       "報告 = `tools/look/beta/ri1/REPORT_ri1_s1b.md`。スローフィールドの杭（網 `IceSpikes2`・材 `IceSpike2` = コアの結晶の作りを当てた・自チームの色）と回復の弾（`DrawX3Heal2` = 傘が立つ・拍動・糸・透ける材）を作り直した。段 1 の見えは `xgear.CCRiDemoOld 1`（開発の版）で戻る。"
       "批評 = 同じ批評役の中で 杭 3.25 → 3.85・弾 3.28 → 4.24（線 4.5 には届かない）・🔴 「機体を隠さない」は 0 / 3（台帳 C-424）。ゲート = 同じ種 8 / 8・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チーム撃破 15 / 15・盤面 B 最小 88.0 fps・HUD の画素の基準 20 / 20。"
       "重さ = 材だけ 場 + 0.13・弾 − 0.03 ms / 粒込み 場 + 0.32・弾 + 0.09 ms。"
       "🔴 確認部屋の行は RUNBOOK BP208〜BP211（BP205・BP206 は置き換え = 手の起動は走行の型 1 で自機が進む・台帳 C-425）。ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1b.sh <札> <種類>`・作業の置き場 `C:\\xgear_tools\\ri1s1b\\`（git の外）。"
       "Ric が決めること = 弾の大きさ 1.3 / 1.5・杭の隠れ・線に届かない見えの扱い。次 = Ric の判定 → 段 2（規則）。`C:\\xgear_tools\\incoming\\` の `XGEAR_HUD4_role_items_v2.zip`・`XGEAR_HUD4_skill_icons_ri1.zip` は解いていない（段 2・段 5 で取り込む）。C: の空き 32 GB。")
s = s.replace(b, now + "\n>\n" + b)
wr(R + p, s, nl)
print("ok", p)

# --- 台帳 ---
p = "docs/59_Candidate_Ledger.md"
s, nl = load(p)
assert "### C-424" not in s
s = s.rstrip("\n") + "\n\n" + "\n".join([
    "### C-424 [見え = RI1 段 1b 2026-12-20・持ち越し] **杭と回復の弾は批評の線 4.5 に届いていない（3.85・4.24）・杭が後ろの機体を隠す（採点の 3 人とも「閉じていない」）**",
    "",
    "- 元 = `tools/look/beta/ri1/REPORT_ri1_s1b.md` §2・§5、`CRIT_s1b_r2.md`。C-423（段 1 の 3.86・4.10）の続き = 段 1b の中の同じ批評役の比べでは 杭 3.25 → 3.85・弾 3.28 → 4.24。",
    "- 残り: 杭 = 赤 × 桃色の床で赤白の縞に見える・続く 8 秒が同じ絵・欠片が四角い・🔴 太い束が 16 m 前の機体に重なる（輪郭の残り 0.51・直す前 0.33 = `scripts/mach_win.py`）/ 弾 = 昼の白い建物の前で薄い・当たりの輪が細い・赤い床の上で糸と輪が橙に寄る。",
    "- 敵役は Ric の 3 つの課題（動き・馴染み・大きさ）のうち 2 つを「閉じていない」とした（採点の 3 人は 3 / 3「閉じた」）。",
    "- 最後の直し（すぐ後ろ 5 m 以内に物が在る所だけ杭の面を透かす・糸を太く = ビルド b10）は批評を通していない。",
    "- 閉じる条件 = Ric の確認部屋（RUNBOOK BP208〜BP210）の判定。隠れを直すなら材 `IceSpike2` の `lerp(0.36, 1.0, nearb)` の 0.36 を下げる（1 つの数）。",
    "",
    "### C-425 [道具 = RI1 段 1b 2026-12-20・直した] **確認部屋の行を道具のランだけで確かめていた = 手で起こすと走行の型が 1 で自機が 2 m/s で前へ進む**",
    "",
    "- 段 1 の BP205・BP206 は、道具のラン（`-XGearNoSavedSettings` = 走行の型 0）では自機が止まり、手の起動（型 1）では `xgear.CCIdleFwd 0` でも進み続けた。`xgear.CCProtoIdle 0` でも止まらない（測った = 2.00 m/s）。",
    "- 直し = 行に `xgear.CCMoveKind 0`・`xgear.CCBots 0`（味方は動かない仮配置）・`xgear.CCRiDemoAt x:y:向き`（自機を置く）を入れ、同じ行を `tools/look/beta/ri1/scripts/room_test.ps1` で窓つきで起こして窓の画で確かめる（自機の速さ 0.00 m/s・相手は毎回 15.3 m の同じ味方）。",
    "- 起動は 20〜30 秒で揺れる（撮る時刻を決め打ちすると空振りする）・試合の始めの 3 秒は中央の上に HUD の合図が出る。",
    "",
])
wr(R + p, s, nl)
print("ok", p)

# --- GATES ---
p = "tools/look/beta/board/GATES.md"
s, nl = load(p)
assert "g1b.sh" not in s
s = s.rstrip("\n") + "\n\n" + "\n".join([
    "🔴 2026-12-20（RI1 段 1b・`tools/look/beta/ri1/REPORT_ri1_s1b.md` §4）: ゲートの 1 段は `bash tools/look/beta/ri1/scripts/g1b.sh <札> <種類>`（`g1.sh` の写し・置き場 `C:\\xgear_tools\\ri1s1b\\`）。",
    "- 🔴 撮る命令（-ExecCmds）は約 8,000 字で後ろが切れる = `xgear.CCShotPair 17` を `xgear.CCShotList` の前に書き、一覧は短く分ける（切れると名前つきの枚が 0）。",
    "- 🔴 確認部屋の行は `tools/look/beta/ri1/scripts/room_test.ps1 -Tag <札> -Cmds \"<-ExecCmds の中身の全部>\"` で窓つきで起こし、窓の画（`C:\\xgear_tools\\ri1s1b\\room_<札>\\`）で確かめてから RUNBOOK に写す（`command.txt` = 起こした 1 行）。手の起動は走行の型 1 = 道具のランと自機の動きが違う（台帳 C-425）。",
    "- 機体を隠さないかの物差し = `scripts/mach_win.py <場の一式の dir>`（杭なしの枚との差・機体の窓）。拍動 = `scripts/pulse_px.py <dir> pn|pk|po`。",
    "",
])
wr(R + p, s, nl)
print("ok", p)
