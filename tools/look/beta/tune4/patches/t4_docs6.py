# -*- coding: utf-8 -*-
# tune4 t4_1g の後: 器の知らせを平たい欄 4 つにした = 台帳・網の道具の陰性対照・docs/86・docs/97 を新しい名前へ。1 回だけ当てる台本
import io
import json
import re

# ---- 台帳 ----
p = "data/cc_net_registry.json"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
d0 = json.loads(s)
old = [x for x in d0["replicated"] if x["name"] == "AXGearCCTeamState::KillCall"][0]
i = s.index('   "name": "AXGearCCTeamState::KillCall",')
i = s.rindex("  {", 0, i)
j = s.index("  },", i) + len("  },")
why = "🔴 USTRUCT にしない（型を 1 つ足すと UE のオブジェクトの通し番号がずれ、試合の計算の GetUniqueID() の余りが変わって同じ種の試合が変わる = tune4 の実験 x5）。"
ents = []
for nm, what in (("KillCallSeq", "通し番号（撃破のたびに +1・1〜255 を回る・0 = まだ無い）"),
                 ("KillCallN", "チームの連続の数（1〜）"),
                 ("KillCallKiller", "撃破した味方の機体（本物の機体の指し先 = 敵に届くと分身と本物の見分けになる）"),
                 ("KillCallOn", "サーバーがチームの共有で配っている印（xgear.CCVoKillTeam）= 手元はこの印に従う")):
    rate = ("器ができた時（BeginPlay）と撃破のたび（サーバーの口を読み直し、変わった時だけ書く・ForceNetUpdate）" if nm == "KillCallOn"
            else "チームの誰かが敵を撃破したとき（ForceNetUpdate）")
    note = ("🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせの 1 欄 = " + what + "。4 欄は同じアクタの同じ回りの配りに載る。"
            "書くのはサーバーだけ（UXGearCCRules::TeamKillCall → XGearCCTeamState.cpp の ServerKillCall・ServerKillCallOn・BeginPlay）。"
            "手元は通し番号の変わり目で撃破の音の型を鳴らすだけ（音だけ = 試合の状態を変えない）。敵のクライアントにはアクタごと届かない（N-10）。" + why)
    ents.append(nl.join(["  {",
                         '   "name": ' + json.dumps("AXGearCCTeamState::" + nm, ensure_ascii=False) + ",",
                         '   "to": ' + json.dumps(old["to"], ensure_ascii=False) + ",",
                         '   "rate": ' + json.dumps(rate, ensure_ascii=False) + ",",
                         '   "note": ' + json.dumps(note, ensure_ascii=False),
                         "  }"]))
s = s[:i] + ("," + nl).join(ents) + "," + s[j:]   # 前の項（末尾の「},」まで）を 4 項に替える
# members
a = '    "Spotted",' + nl + '    "KillCall"' + nl
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '    "Spotted",' + nl + '    "KillCallSeq",' + nl + '    "KillCallN",' + nl + '    "KillCallKiller",' + nl + '    "KillCallOn"' + nl)
# server_only_writes
d = json.loads(s)
w = [x for x in d["server_only_writes"] if x["name"].startswith("チームの撃破の知らせ")][0]
old_pat = json.dumps(w["pattern"], ensure_ascii=False)
new_pat = r'(\+\+|--)\s*[\w>.\-]*\bKillCall(Seq|N|Killer|On)\b|(^|[^\w])KillCall(Seq|N|Killer|On)\s*(=[^=]|\+=|-=|\+\+|--)'
assert s.count(old_pat) == 1
s = s.replace(old_pat, json.dumps(new_pat, ensure_ascii=False))
a = '   "allow_files": [' + nl + '    "XGearCCTeamState\\\\.cpp"' + nl + '   ]' + nl + '  },' + nl + '  {' + nl + '   "name": "撃破の列（KillFeed）",'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '   "allow_files": [' + nl + '    "XGearCCTeamState\\\\.cpp",' + nl + '    "XGearCCTeamState\\\\.h"' + nl + '   ]' + nl + '  },' + nl + '  {' + nl + '   "name": "撃破の列（KillFeed）",')
d = json.loads(s)
rx = re.compile(new_pat)
for t, want in [("Kts->KillCallN = 0;", True), ("++Kts->KillCallSeq;", True), ("KillCallSeq = uint8(KillCallSeq + 1);", True), ("if (Kts->KillCallSeq != SndKcSeq)", False),
                ("SndKcSeq = Kts->KillCallSeq;", False), ("Ts->KillCallOn = 1;", True), ("Kts->KillCallKiller.Get() == Me", False),
                ("void TeamKillCall(AXGearCCPawn* From);", False), ("if (From) { ++From->CCStats.Kills; TeamKillCall(From); }", False),
                ("Ts->ServerKillCall(From, N);", False), ("Ts->ServerKillCallOn(true);", False), ("DOREPLIFETIME(AXGearCCTeamState, KillCallSeq);", False),
                ("SndKcSeq = Kts ? Kts->KillCallSeq : 0;", False)]:
    assert bool(rx.search(t)) == want, t
assert [x["name"] for x in d["replicated"] if "KillCall" in x["name"]] == ["AXGearCCTeamState::KillCallSeq", "AXGearCCTeamState::KillCallN", "AXGearCCTeamState::KillCallKiller", "AXGearCCTeamState::KillCallOn"]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("registry ok")

# ---- 網の道具の陰性対照 ----
p = "tools/net/xgear_net_audit.py"
s = io.open(p, encoding="utf-8", newline="").read()
for a, b in (("{ K->KillCall.N = 0; }", "{ K->KillCallN = 0; }"), ("{ ++K->KillCall.Seq; }", "{ ++K->KillCallSeq; }")):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("audit tool ok")

# ---- docs/86・docs/97 ----
for p, pairs in (("docs/86_CC_Network_Design.md", (
        ("| チームの連続の撃破の知らせ（`AXGearCCTeamState::KillCall` = Seq・N・Killer・On）|",
         "| チームの連続の撃破の知らせ（`AXGearCCTeamState` の `KillCallSeq`・`KillCallN`・`KillCallKiller`・`KillCallOn`）|"),
        ("**味方だけに配る器の複製の変数 `AXGearCCTeamState::KillCall`**（通し番号 Seq・数 N・撃破した機体 Killer・印 On）で配る。",
         "**味方だけに配る器の複製の変数 4 つ**（`AXGearCCTeamState` の `KillCallSeq` 通し番号・`KillCallN` 数・`KillCallKiller` 撃破した機体・`KillCallOn` 印）で配る。🔴 **USTRUCT にしない** = 型を 1 つ足すと UE のオブジェクトの通し番号（`GetUniqueID()`）がずれ、試合の計算にその余りを使う所（`XGearCCSkills.cpp` のドローンの位相 `% 97`・撃つ向き `% 7`）が変わって同じ種の試合が変わる（tune4 の実験 x5 = docs/59 C-381）。"),
        ("（`xgear.CCVoKillTeam 0` をサーバーに = 印 0・知らせを書かない = 前の形〔本人だけ・手元の数〕）。",
         "（`xgear.CCVoKillTeam 0` をサーバーに = 印 0・知らせを書かない = 前の形〔本人だけ・手元の数〕。印は器ができた時〔BeginPlay〕と撃破のたびに書く = 規則の毎刻みには足さない）。"))),
        ("docs/97_SFX_Record.md", (
        ("サーバー → 味方だけに配る器（`AXGearCCTeamState::KillCall` = 通し番号・数・撃破した機体・印 On）。",
         "サーバー → 味方だけに配る器（`AXGearCCTeamState` の欄 4 つ = `KillCallSeq` 通し番号・`KillCallN` 数・`KillCallKiller` 撃破した機体・`KillCallOn` 印。🔴 USTRUCT にしない = docs/59 C-381）。"),
        ("`xgear.CCRigKill2Lag ±秒` = 段 1 の撃破の知らせを後に（+）/ 先に（−）。",
         "`xgear.CCRigKill2Lag ±秒` = 段 1 の撃破の知らせを後に（+）/ 先に（−）。|Lag| は 1.3 秒未満で使う（それより大きいと段 2 の後になる = 監査 tune4_d 軽-d3）。")))):
    s = io.open(p, encoding="utf-8", newline="").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print(p, "ok")
