# -*- coding: utf-8 -*-
# tune9 段 1: 網の監査 s1 の L4（台帳の MoveKind の行 = 関数の返りの書き込みも数える + 陰性対照）・L7（台帳の rate の文）・問い 2 (c)（遊ぶ起動に設定のファイルを付けた時も型 1 を明示）
import io
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "data", "cc_net_registry.json")
d = json.loads(io.open(P, encoding="utf-8").read())
n = 0
for e in d["server_only_writes"]:
    if "MoveKind" in e.get("pattern", ""):
        e["pattern"] = r"(\bG\w*|\))\s*->\s*MoveKind\s*(=[^=]|\+=|-=|\+\+|--)|(\+\+|--)\s*\bG\w*\s*->\s*MoveKind"
        e["allow_files"] = [r"XGearCCGameMode\.(cpp|h)", r"XGearCCRules\.cpp", r"XGearCCGameState\.h"]
        e["note"] = "GameState の欄を指す名前（GS・GSm…）と関数の返り（AXGearCCGameState::Get(W)->）を数える。運動の写し Move->MoveKind は別物（直前が Move = 数えない）= 監査 tune9 s1 L4"
        n += 1
assert n == 1, n
m = 0
for e in d["replicated"]:
    if e["name"] == "AXGearCCGameState::MoveKind":
        e["rate"] = "変わったとき（試合の始めに 1 回 = 規則の Begin・規則の無い世界は世界の時刻 1 秒の時点で 1 回）= 1 バイト"
        m += 1
assert m == 1, m
for e in d["server_only_writes"]:
    assert not any(ord(c) < 0x20 for c in e.get("pattern", "")), e["name"]
io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")

A = os.path.join(ROOT, "tools", "net", "xgear_net_audit.py")
s = io.open(A, encoding="utf-8").read()
k = '            ("n14_move_role_gate", "XGearCCMovement.cpp",'
assert s.count(k) == 1
add = ('            ("n1_server_only_writes", "XGearCCHUD.cpp", "\\nstatic void _T45(UWorld* W) { AXGearCCGameState::Get(W)->MoveKind = 1; }\\n"),   '
       '# 🔴 tune9 段 1（監査 s1 L4）: 関数の返りから GameState の走行の型を手元のファイルが書く\n')
s = s.replace(k, add + k)
io.open(A, "w", encoding="utf-8").write(s)

R = os.path.join(ROOT, "tools", "xgear_ready.py")
r = io.open(R, encoding="utf-8").read()
k2 = '''        _ex = ([
            "xgear.Shell 0"] if a.nomenu else []) + ([a.exec_extra] if a.exec_extra else [])'''
assert r.count(k2) == 1
r = r.replace(k2, '''        # 🔴 tune9 段 1（網の監査 tune9 s1 の問い 2 (c)）: 設定のファイルを付けた遊ぶ起動は -XGearSettingsFile= を持つ = 走行の型の自動の見分けが「道具のラン = 型 0」になる
        #   → 遊ぶ起動では型 1（既定）を口で明示する（--exec-extra の xgear.CCMoveKind が後に来れば、そちらが勝つ）
        _ex = (["xgear.CCMoveKind 1"] if a.settings_file else []) + ([
            "xgear.Shell 0"] if a.nomenu else []) + ([a.exec_extra] if a.exec_extra else [])''')
io.open(R, "w", encoding="utf-8").write(r)
print("ok")
