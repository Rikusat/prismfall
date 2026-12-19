# -*- coding: utf-8 -*-
"""RI1 段 1 の締めの記録の直し: 重さの最初の表は撮りの引っかかりを数えていた（+ 0.37 → 測り直し + 0.13）・確認部屋 ② の命令（味方を 4.5 秒後に止める）"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def patch(p, pairs):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:50], s.count(a))
        s = s.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p, len(pairs))


patch("docs/59_Candidate_Ledger.md", [
    ("**見本 2 つの見えは批評の線 4.5 に届いていない（3.86・4.10）・続く間の場が + 0.37 ms（線 0.15）**",
     "**見本 2 つの見えは批評の線 4.5 に届いていない（3.86・4.10）・場の重さ = 材だけ + 0.13 ms / 粒込みの実時間 + 0.28 ms**"),
    ("重さ = 止めた姿で 場の出 + 0.08・**場の続く姿 + 0.37**・弾 − 0.02 ms（各 n = 4・順を逆にした 2 本つき・`tools/look/beta/ri1/data/weight_s1.txt`）。止めた理由 = C: の空き 20 GB（線 15）。Ric が決める = 段 2 の頭で作りの足しをまとめて直すか（杭 58 → 40 本前後で重さも測り直す）。",
     "重さ = 止めた姿（材だけ）で 場の出 + 0.10・場の続く姿 + 0.13（+ 0.05〜+ 0.17・線 0.15）・弾 − 0.03 ms / 粒込みで出し続けた実時間 = 場 + 0.28（+ 0.18〜+ 0.48）・弾 + 0.09 ms（各 n = 4・順を入れ替えた 2 本つき・`tools/look/beta/ri1/data/weight_s1.txt`）。🔴 最初の表（続く姿 + 0.37 = 線越え）は間違い = 60 秒ごとの撮りが 2 本とも「続く姿」の段の頭（+ 3 秒）に落ち、撮りの引っかかり（約 0.3 秒）を数えていた。見直しで見つけ、撮りを測る段の外へ出し、ほかの機体の居ない場面で測り直した。**学び = `xgear.CCHudSeq` の重さの測りでは、撮りの間隔を測る窓の全長より長くする（`[CC-FLOW-RIG] 枚` の時刻を段の境と突き合わせる）**。止めた理由 = C: の空き 20 GB（線 15）。Ric が決める = 段 2 の頭で作りの足しをまとめて直すか。"),
])
patch("HANDOFF.md", [
    ("🔴 届いていない = 批評の線 4.5（3.86・4.10）・続く間の場 + 0.37 ms（線 0.15）・光の粒が画素で見えない（台帳 C-421〜C-423）。",
     "🔴 届いていない = 批評の線 4.5（3.86・4.10）・光の粒が画素で見えない（台帳 C-421〜C-423）。重さ = 材だけ + 0.13 ms（線の内）・粒込みの実時間 + 0.28 ms。梱包の中身 (a) を今のコードで読むと X3 の資産 22 個が DIST1 の梱包に無い（梱包していない = 次に梱包する段で通す）。"),
    ("C: の空き 26 GB。", "C: の空き 24 GB。"),
])
raw = io.open(R + "RUNBOOK_Ric.md", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
k = [i for i, ln in enumerate(lines) if ln.startswith("| BP206 |")]
assert len(k) == 1
a = 'xgear.CCRiDemoLoop 2"`'
assert lines[k[0]].count(a) == 1
lines[k[0]] = lines[k[0]].replace(a, 'xgear.CCRiDemoLoop 2, xgear.CCHudSeqVar xgear.CCBotFreeze, xgear.CCHudSeqSec 4.5, xgear.CCHudSeq -1:0"`（味方は走り出して 4.5 秒後に止まる = 3 発目から 17 m 前の同じ味方へ飛ぶ）')
io.open(R + "RUNBOOK_Ric.md", "w", encoding="utf-8", newline="").write("\n".join(lines).replace("\n", nl))
print("ok RUNBOOK")
patch("tools/look/beta/board/GATES.md", [
    ("→ `seq_w.py <ue.log> <順を逆にした ue.log>`。",
     "→ `seq_w.py <ue.log> <順を逆にした ue.log>`。🔴 撮りの間隔（`s1_shot.sh` の 4 番目の引数）は測る窓の全長より長く（止めた姿 13 段 × 20 秒 = 285・実時間 9 段 × 40 秒 = 385）・ほかの機体なし（`xgear.CCBots 0, xgear.CCDummies 0`）。撮りが段の頭に落ちると、その段だけ + 0.3 ms 重く出る（最初の表で間違えた = 台帳 C-423）。"),
])
patch("tools/look/beta/ri1/REPORT_ri1_s1.md", [
    ("2 発目（起動の約 7 秒後）は 6 m 先の味方 = いちばん大きく見える。", "2 発目は 6 m 先の味方 = いちばん大きく見える。"),
])
print("done")
