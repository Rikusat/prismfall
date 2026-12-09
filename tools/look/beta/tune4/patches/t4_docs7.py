# -*- coding: utf-8 -*-
# tune4 監査 e の軽い物（文と台帳と道具・UE なし）。1 回だけ当てる台本
#   軽-e1: 台帳の KillCall の見張り = ヘッダの許しを外し、UPROPERTY の行を除く・複合の代入（|= ^= &= *= など）も拾う + 陰性対照 2 つ（_T37 ヘッダの ^=・_T38 |=）
#   軽-e2: 名前の訂正（776 = 影分身の狙いの揺れ〔DecoyAct〕・1171 = 衛星攻撃 v2 の予告の散らす点の角〔TickBarrages〕）・docs/86 §6 の書く所に BeginPlay
#   軽-e3: 「替えた瞬間の 1 つの撃破」→「替えた後の、チームごとの最初の撃破」（文。口の説明は C++ の次のビルドで）
#   軽-e4: 台帳の note（欠けた時は 4 欄が別の包みになりうる）
#   軽-e5: Iris に替える日の注意（docs/59 C-380 へ）
import io
import json
import re

# ---- 台帳 ----
p = "data/cc_net_registry.json"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
d = json.loads(s)
w = [x for x in d["server_only_writes"] if x["name"].startswith("チームの撃破の知らせ")][0]
old_pat = json.dumps(w["pattern"], ensure_ascii=False)
new_pat = r'^(?!.*\bUPROPERTY\b).*?(?:(\+\+|--)\s*[\w>.\-]*\bKillCall(Seq|N|Killer|On)\b|(?:^|[^\w])KillCall(Seq|N|Killer|On)\s*(=[^=]|[-+*/|&^]=|\+\+|--))'
assert s.count(old_pat) == 1
s = s.replace(old_pat, json.dumps(new_pat, ensure_ascii=False))
a = '    "XGearCCTeamState\\\\.cpp",' + nl + '    "XGearCCTeamState\\\\.h"' + nl
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '    "XGearCCTeamState\\\\.cpp"' + nl)
oldn = "4 欄は同じアクタの同じ回りの配りに載る。"
assert s.count(oldn) == 4, s.count(oldn)
s = s.replace(oldn, "Seq・N・Killer は同じ刻みに書く = 欠けが無ければ同じ包み（欠けの送り直しより先に同じチームの次の撃破が届くと、変わらなかった欄は前の値のまま = 段〔自分 / 味方〕を取り違える事がある・二重と無音にはならない・前の複製では構造体の時も同じ = 監査 tune4_e (a)）。On は器ができた時と、撃破の刻みに口が変わっていた時だけ変わる。")
d = json.loads(s)
rx = re.compile(new_pat)
for t, want in [("Kts->KillCallN = 0;", True), ("++Kts->KillCallSeq;", True), ("KillCallSeq = uint8(KillCallSeq + 1);", True), ("K->KillCallOn ^= 1;", True), ("K->KillCallSeq |= 1;", True),
                ("if (Kts->KillCallSeq != SndKcSeq)", False), ("SndKcSeq = Kts->KillCallSeq;", False), ("const bool bTeamOn = Kts && Kts->KillCallOn != 0;", False),
                ("Kts->KillCallKiller.Get() == Me", False), ("void TeamKillCall(AXGearCCPawn* From);", False), ("if (From) { ++From->CCStats.Kills; TeamKillCall(From); }", False),
                ("Ts->ServerKillCall(From, N);", False), ("Ts->ServerKillCallOn(true);", False), ("DOREPLIFETIME(AXGearCCTeamState, KillCallSeq);", False),
                ("\tUPROPERTY(Replicated) uint8 KillCallSeq = 0;                     // 通し番号", False), ("\tUPROPERTY(Replicated) uint8 KillCallOn = 0;", False)]:
    assert bool(rx.search(t)) == want, t
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("registry ok")

# ---- 網の道具の陰性対照 2 つ ----
p = "tools/net/xgear_net_audit.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
a = '{ ++K->KillCallSeq; }'
i = s.index(a)
j = s.index(nl, i) + len(nl)
add = ('            ("n1_server_only_writes", "XGearCCTeamState.h", "' + chr(92) + 'ninline void _T37(AXGearCCTeamState* K) { K->KillCallOn ^= 1; }' + chr(92) + 'n"),   # 🔴 tune4 監査 e 軽-e1: ヘッダの中の書き込み・^=' + nl +
       '            ("n1_server_only_writes", "XGearCCHUD.cpp", "' + chr(92) + 'nstatic void _T38(AXGearCCTeamState* K) { K->KillCallSeq |= 1; }' + chr(92) + 'n"),   # 🔴 tune4 監査 e 軽-e1: 複合の代入' + nl)
s = s[:j] + add + s[j:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("audit tool ok")

# ---- 文 ----
EDITS = {
    "docs/86_CC_Network_Design.md": [
        ("（`XGearCCSkills.cpp` のドローンの位相 `% 97`・撃つ向き `% 7`）",
         "（`XGearCCSkills.cpp` の影分身の狙いの揺れの位相 `% 97`〔DecoyAct〕・衛星攻撃 v2 の予告の散らす点の角 `% 7`〔TickBarrages〕。監査 tune4_e で名前を訂正）"),
        ("書くのは `XGearCCTeamState.cpp` の `ServerKillCall`・`ServerKillCallOn` だけ（台帳の server_only_writes）",
         "書くのは `XGearCCTeamState.cpp` の `ServerKillCall`・`ServerKillCallOn`・`BeginPlay` だけ（どれもサーバー・台帳の server_only_writes）"),
        ("試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある = 監査 tune4_b 無-2・二-2）。",
         "試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない・二重に鳴る事がある = 監査 tune4_b 無-2・二-2・tune4_e (b)。印は撃破の刻みに書き直すため、窓は時間でなく「その撃破 1 つ」）。"),
    ],
    "docs/97_SFX_Record.md": [
        ("試合の前に入れる（試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある）。",
         "試合の前に入れる（試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない・二重に鳴る事がある）。"),
    ],
    "docs/59_Candidate_Ledger.md": [
        ("試合の計算でその余りを使う所（`XGearCCSkills.cpp` のドローンの位相 `GetUniqueID() % 97`・撃つ向きの角 `% 7`）",
         "試合の計算でその余りを使う所（`XGearCCSkills.cpp:776` 影分身の狙いの揺れの位相 `GetUniqueID() % 97`〔DecoyAct〕・`:1171` 衛星攻撃 v2 の予告の散らす点の角 `% 7`〔TickBarrages〕= 監査 tune4_e で名前を訂正。並べる順・同じかどうか・鍵に使う所は、番号が一様にずれても変わらない）"),
        ("⑦ サーバーの口 `xgear.CCVoKillTeam` を試合中に替えると、替えた瞬間の 1 つの撃破が鳴らない・二重に鳴る事がある（試合の前に入れる = 口の説明と docs/97 §8e に書いた）",
         "⑦ サーバーの口 `xgear.CCVoKillTeam` を試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない（1→0・計器に出ない）・二重に鳴る（0→1）事がある（試合の前に入れる = 口の説明と docs/97 §8e に書いた。窓を時間の幅に戻す案 = 口の変わった時の呼び戻しでサーバーの器の全部に印を書く = 監査 tune4_e 軽-e3）"),
        ("⑩ 監査 c 軽-c1: 飲んだ知らせは「飲んだ回」で数える（跳びの数ではない）。",
         "⑩ 監査 c 軽-c1: 飲んだ知らせは「飲んだ回」で数える（跳びの数ではない）"
         "⑪ 監査 e 軽-e5: 届き方（4 欄が別の包みになるのは欠けた時だけ）と、器を味方だけに配る守り（関係の関数 `IsNetRelevantFor`）は、前の複製（`iris=\"0\"`）が前提。Iris の橋は `IsNetRelevantFor` を呼ばない = Iris に替える時は、ゲート teamkill の「敵の器 0」を先に確かめ直す"
         "⑫ 監査 e (a): 撃破の包みが欠けて、送り直しより先に同じチームの次の撃破が届くと、段（自分 / 味方）を取り違える事がある（二重・無音にはならない・構造体の時から同じ）。"),
    ],
}
for p, pairs in EDITS.items():
    s = io.open(p, encoding="utf-8", newline="").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:50], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print(p, "ok")
