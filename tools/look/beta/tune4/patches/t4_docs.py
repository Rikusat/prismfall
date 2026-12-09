# -*- coding: utf-8 -*-
# tune4 監査 a 軽-2（台帳に KillCall の書き込みの守り）・直-1（docs/86 §10.3 と §6 を今の形へ）。1 回だけ当てる台本
import io
import json
import re

# ---- 台帳 ----
p = "data/cc_net_registry.json"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
a = "  {" + nl + '   "name": "撃破の列（KillFeed）",'
assert s.count(a) == 1
pat = r'(^|[^\w])KillCall(\.(Seq|N|Killer|On))?\s*(=[^=]|\+=|-=|\+\+|--)'   # 監査役の案は「->」「.」の後ろだけ = 裸の書き込みも拾う形に広げた
new = ("  {" + nl + '   "name": "チームの撃破の知らせ（KillCall）",' + nl + '   "pattern": ' + json.dumps(pat) + "," + nl +
       '   "allow_files": [' + nl + "    " + json.dumps("XGearCCTeamState" + chr(92) + ".cpp") + nl + "   ]" + nl + "  }," + nl)
s = s.replace(a, new + a)
b = "チームの連続の撃破の知らせ（通し番号 Seq・チームの数 N・撃破した味方の機体 Killer）。"
assert s.count(b) == 1
s = s.replace(b, "チームの連続の撃破の知らせ（通し番号 Seq・チームの数 N・撃破した味方の機体 Killer・サーバーがチームの共有で配っている印 On）。")
b = "口 xgear.CCVoKillTeam 0 = 書かない（前 = 本人だけ・手元の数）"
assert s.count(b) == 1
s = s.replace(b, "口 xgear.CCVoKillTeam 0（サーバー）= 印 On が 0・知らせを書かない（前 = 本人だけ・手元の数。手元は印に従う）")
d = json.loads(s)
assert any(x["name"].startswith("チームの撃破の知らせ") for x in d["server_only_writes"])
rx = re.compile(pat)
for t, want in [("Kts->KillCall.N = 0;", True), ("KillCall.Seq = uint8(KillCall.Seq + 1);", True), ("if (Kts->KillCall.Seq != SndKcSeq)", False),
                ("SndKcSeq = Kts->KillCall.Seq;", False), ("Ts->KillCall = X;", True), ("if (KillCall.On != V) { KillCall.On = V; }", True),
                ("Kts->KillCall.Killer.Get() == Me", False), ("UPROPERTY(Replicated) FXGearCCKillCall KillCall;", False)]:
    assert bool(rx.search(t)) == want, t
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("registry ok")

# ---- docs/86 ----
p = "docs/86_CC_Network_Design.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
a = "連続キルは撃破した本人の手元で、サーバーの撃破の知らせから数える。"
assert s.count(a) == 1
s = s.replace(a, a + nl + nl +
    "🔴 **tune4（2026-12-09・docs/78 §5z-24・監査 tune4_a 直-1）で上の 2 つを改めた**: 「口と複製の変数は足さない」「連続キルは撃破した本人の手元で数える」は tune3 までの形。"
    "tune4 から、連続の撃破の数は**サーバーの規則がチームごとに数え**（`UXGearCCRules::TeamKillCall`・チームの最後の撃破から `xgear.CCVoKillChainSec` 秒の内 = +1・撃破した本人が倒されても戻さない）、"
    "**味方だけに配る器の複製の変数 `AXGearCCTeamState::KillCall`**（通し番号 Seq・数 N・撃破した機体 Killer・印 On）で配る。"
    "手元は通し番号の変わり目で撃破の音の型を鳴らすだけ（音と計器だけ・試合の状態を変えない）。"
    "型を鳴らす源は 1 つ = 器の通し番号（撃破の知らせ `ClientHit` の側は計器だけ = 待ち切れで鳴らす道は持たない）。"
    "チームの共有が効いているかは手元の口でなく**サーバーの印 On** で決まる（`xgear.CCVoKillTeam 0` をサーバーに = 印 0・知らせを書かない = 前の形〔本人だけ・手元の数〕）。"
    "口（RPC）は足していない。環境音は前のまま手元の音だけ。")
a = "| 人ごとの成績（制圧の秒・与ダメ・回復）|"
assert s.count(a) == 1
i = s.index(a)
j = s.index("\n", i) + 1
s = s[:j] + ("| チームの連続の撃破の知らせ（`AXGearCCTeamState::KillCall` = Seq・N・Killer・On）| 🔴 tune4（docs/78 §5z-24）= 撃破した側のチームだけ（器ごと敵のクライアントに届かない）。"
             "Killer は本物の機体の指し先 = 敵に届くと分身と本物の見分けになる。N と時刻は全員向けの撃破の列から数えられる物。"
             "書くのは `XGearCCTeamState.cpp` の `ServerKillCall`・`ServerKillCallOn` だけ（台帳の server_only_writes）|" + nl) + s[j:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("docs86 ok")
