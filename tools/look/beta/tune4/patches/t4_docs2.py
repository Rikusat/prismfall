# -*- coding: utf-8 -*-
# tune4 監査 b の軽い物（道具と文）: 比べる道具 2 つを新しい数の行の形へ・台帳の rate と正規表現（軽-5・軽-6）・docs/86 に 1 文（軽-4）。1 回だけ当てる台本
import io
import json
import re

# ---- 比べる道具 2 つ ----
for p in ("tools/net/xgear_entry_check.py", "tools/net/xgear_teamkill_check.py"):
    s = io.open(p, encoding="utf-8").read()
    a = r"・同じ回りにまとまって届いた撃破 (\d+) ｜ 自分の撃破 (\d+) 回の"
    assert s.count(a) == 1, p
    s = s.replace(a, r"・同じ回りにまとまって届いた撃破 (\d+)（うち味方名義で自分の撃破が入っていた (\d+)）・止まっていた間の知らせを飲んだ (\d+) ｜ 自分の撃破 (\d+) 回の")
    if "entry" in p:
        a = "        on, heard, mg, miss = c[0], [c[1 + i] + c[5 + i] for i in range(4)], c[11], c[13]\n"
        assert s.count(a) == 1
        s = s.replace(a, "        on, heard, mg, inally, stale, miss = c[0], [c[1 + i] + c[5 + i] for i in range(4)], c[11], c[12], c[13], c[15]\n")
        a = "sum(heard) + mg == sum(mine) and c[10] == 0 and miss == 0\n"
        assert s.count(a) == 1
        s = s.replace(a, "sum(heard) + mg == sum(mine) and c[10] == 0 and miss == 0 and stale == 0\n        ownin += inally\n")
        a = "    tot = own = dead = merged = 0\n"
        assert s.count(a) == 1
        s = s.replace(a, "    tot = own = dead = merged = ownin = 0\n")
        a = '    R.append((merged >= 1, "証人: 同じ回りにまとまって届いた撃破 ≥ 1'
        assert s.count(a) == 1
        s = s.replace(a, '    R.append((ownin >= 1, "証人: 味方名義のまとまった知らせに自分の撃破が入っていた ≥ 1（人の機体 → 味方の順で同じ刻み = 自分の撃破として 1 回 鳴らす）", "%d 回" % ownin))\n' + a)
    else:
        a = "on, own, ally, dead, off, mg, nown, avg, lo, hi, miss = c[0], c[1:5], c[5:9], c[9], c[10], c[11], c[12], c[13], c[14], c[15], c[16]"
        assert s.count(a) == 1
        s = s.replace(a, "on, own, ally, dead, off, mg, inally, stale, nown, avg, lo, hi, miss = c[0], c[1:5], c[5:9], c[9], c[10], c[11], c[12], c[13], c[14], c[15], c[16], c[17], c[18]")
        a = '                R.append((dead >= 1, "証人: 自分が倒れている間に鳴らした型 ≥ 1", "%d 回" % dead))\n'
        assert s.count(a) == 1
        s = s.replace(a, a + '                R.append((inally >= 1, "証人: 味方名義のまとまった知らせに自分の撃破が入っていた ≥ 1（リグの段 4）", "%d 回" % inally))\n')
        a = '            R.append((miss == 0, "自分の撃破で、チームの知らせが 1 秒の内に来なかった 0", "%d" % miss))\n'
        assert s.count(a) == 1
        s = s.replace(a, '            # 監査 tune4_b 判-1: 「来なかった」は、撃破の知らせ（届かない事がある口）が落ちた・遅れた時に、音が正しくても +1 になりうる = 従の行（音の数は上の 2 行が主）\n' + a +
                      '            R.append((stale == 0, "HUD が止まっていた間に飲んだ知らせ 0", "%d" % stale))\n')
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("checkers ok")

# ---- 台帳 ----
p = "data/cc_net_registry.json"
s = io.open(p, encoding="utf-8", newline="").read()
d = json.loads(s)
old_rate = [x for x in d["replicated"] if x["name"] == "AXGearCCTeamState::KillCall"][0]["rate"]
old_pat = [x for x in d["server_only_writes"] if x["name"].startswith("チームの撃破の知らせ")][0]["pattern"]
new_rate = "チームの誰かが敵を撃破したとき（ForceNetUpdate）。印 On はサーバーの口 xgear.CCVoKillTeam が変わったときだけ（変わった時もすぐ配る = ForceNetUpdate）"
new_pat = r'(\+\+|--)\s*[\w>.\-]*\bKillCall(\.(Seq|N|Killer|On))?\b|(^|[^\w])KillCall(\.(Seq|N|Killer|On))?\s*(=[^=]|\+=|-=|\+\+|--)'
a, b = json.dumps(old_rate, ensure_ascii=False), json.dumps(old_pat, ensure_ascii=False)
assert s.count(a) == 1 and s.count(b) == 1, (s.count(a), s.count(b))
s = s.replace(a, json.dumps(new_rate, ensure_ascii=False)).replace(b, json.dumps(new_pat, ensure_ascii=False))
json.loads(s)
rx = re.compile(new_pat)
for t, want in [("Kts->KillCall.N = 0;", True), ("++Kts->KillCall.Seq;", True), ("KillCall.Seq = uint8(KillCall.Seq + 1);", True), ("if (Kts->KillCall.Seq != SndKcSeq)", False),
                ("SndKcSeq = Kts->KillCall.Seq;", False), ("Ts->KillCall = X;", True), ("Kts->KillCall.Killer.Get() == Me", False),
                ("void TeamKillCall(AXGearCCPawn* From);", False), ("if (From) { ++From->CCStats.Kills; TeamKillCall(From); }", False),
                ("Ts->ServerKillCall(From, N);", False), ("Ts->ServerKillCallOn(true);", False), ("DOREPLIFETIME(AXGearCCTeamState, KillCall);", False)]:
    assert bool(rx.search(t)) == want, t
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("registry ok")

# ---- docs/86 ----
p = "docs/86_CC_Network_Design.md"
s = io.open(p, encoding="utf-8", newline="").read()
a = "= 前の形〔本人だけ・手元の数〕）。"
assert s.count(a) == 1
s = s.replace(a, a + "器が手元に届いていない間も前の道（本人の数）で鳴らす = 黙って無音にしない。印は試合の前に決める（試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある = 監査 tune4_b 無-2・二-2）。")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs86 ok")
