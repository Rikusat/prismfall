# -*- coding: utf-8 -*-
# docs/78 §5z-29 段 3 = C-381（同じ種の試合が UE の型の数でずれる）の直し。
#   原因 = 試合の計算で UE のオブジェクトの通し番号（GetUniqueID）を使う所がある。型（USTRUCT など）を 1 つ足すと番号が全部ずれる = 余り（% 97・% 7）が変わって別の試合になる。
#   直し = 試合の中で決まる番号 DetSerial（機体 = 試合の始めに並べた順 1〜・分身 = 作った順 1001〜・サーバーだけの普通のメンバー = 複製しない・UE の型を足さない）を、
#          値に効く 2 か所（影分身の狙いの揺れの位相・衛星攻撃 v2 の散らす点の角）と、番号の大小で並べる 3 か所（衛星攻撃の対象・チームの HP の表・台本）に使う。
#          同じ番号どうし（番号を振っていない機体）は前のとおり通し番号の大小（一様にずれても順は変わらない）。
#   口 xgear.CCDetSerial 1（既定）/ 0 = 前の作り（通し番号）= 前の基準（z_det_g〜q）と突き合わせる用。
#   🔴 試合の結果が変わる = 基準 8 本を作り直す（前の基準は消さない）。
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL = tp.NL
p = tp.load("XGearCCPawn.h")
p = tp.ins_after(p, "	bool bIsDecoy = false;", [
    "int32 DetSerial = 0;              // 🔴 C-381（docs/78 §5z-29）: 試合の中で決まる番号（サーバーだけ・複製しない）= 機体 = 試合の始めに並べた順 1〜 / 分身 = 作った順 1001〜 / 0 = 振っていない。UE の通し番号の代わりに試合の計算で使う",
])
tp.save("XGearCCPawn.h", p)

h = tp.load("XGearCCRules.h")
h = tp.ins_after(h, "	int32 DecoysMade = 0, DecoysPopped = 0, Silenced = 0;", [
    "int32 DetDecoySerial = 0;   // 🔴 C-381: 分身に振る番号（試合の始めに 0 へ・作るたびに +1）",
])
tp.save("XGearCCRules.h", h)

r = tp.load("XGearCCRules.cpp")
r = tp.rep(r, "	Homes.Reset();", "	Homes.Reset();" + NL + "	DetDecoySerial = 0;   // 🔴 C-381: 分身の番号は試合ごとに数え直す")
r = tp.rep(r, "		Homes.Add(H);", "		Homes.Add(H);" + NL + "		P->DetSerial = Homes.Num();   // 🔴 C-381: 機体の番号 = 並べた順（1〜）", cnt=2)
tp.save("XGearCCRules.cpp", r)

s = tp.load("XGearCCSkills.cpp")
s = tp.ins_after(s, "static int32 GXGearCCDecoyTell = 0;", [
    "// 🔴 C-381（docs/78 §5z-29・Ric 2026-12-10）: 試合の計算に UE のオブジェクトの通し番号を使わない（型を 1 つ足すだけで同じ種の試合がずれた）。",
    "//    1 = 試合の中で決まる番号 DetSerial（既定）/ 0 = 前の作り（GetUniqueID）= 前の基準（z_det_g〜q）と突き合わせる用",
    "static int32 GXGearCCDetSerial = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCDetSerial(TEXT(\"xgear.CCDetSerial\"), GXGearCCDetSerial,",
    "	TEXT(\"CC C-381: 試合の計算の番号。1 = 試合の中で決まる番号（既定・機体 = 並べた順・分身 = 作った順）/ 0 = 前の作り（UE のオブジェクトの通し番号 = 型の数でずれる）\"));",
    "static uint32 XGearCCDetNum(const AXGearCCPawn* P) { return (GXGearCCDetSerial != 0) ? uint32(P->DetSerial) : P->GetUniqueID(); }",
    "static bool XGearCCDetLess(const AXGearCCPawn& A, const AXGearCCPawn& B)",
    "{",
    "	if (GXGearCCDetSerial != 0 && A.DetSerial != B.DetSerial) { return A.DetSerial < B.DetSerial; }",
    "	return A.GetUniqueID() < B.GetUniqueID();   // 同じ番号（振っていない機体）・口 0 = 通し番号の大小（一様にずれても順は同じ）",
    "}",
])
s = tp.rep(s, "	DecoyList.Add(D);", "	D->DetSerial = 1000 + (++DetDecoySerial);   // 🔴 C-381: 分身の番号 = 作った順（1001〜）" + NL + "	DecoyList.Add(D);")
s = tp.rep(s, "float(D->GetUniqueID() % 97)", "float(XGearCCDetNum(D) % 97)")
s = tp.rep(s, "53.f * float(T->GetUniqueID() % 7)", "53.f * float(XGearCCDetNum(T) % 7)")
s = tp.rep(s, "Out.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetUniqueID() < B.GetUniqueID(); });",
           "Out.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return XGearCCDetLess(A, B); });   // 🔴 C-381")
s = tp.rep(s, "L.Sort([](const FXGearCCTeamHP& A, const FXGearCCTeamHP& B) { return A.Who->GetUniqueID() < B.Who->GetUniqueID(); });",
           "L.Sort([](const FXGearCCTeamHP& A, const FXGearCCTeamHP& B) { return XGearCCDetLess(*A.Who, *B.Who); });   // 🔴 C-381")
s = tp.rep(s, "Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetUniqueID() < B.GetUniqueID(); });",
           "Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return XGearCCDetLess(A, B); });   // 🔴 C-381")
tp.save("XGearCCSkills.cpp", s)

REG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "data", "cc_net_registry.json"))
g = io.open(REG, encoding="utf-8", newline="").read()
anchor = '   "name": "被弾の向き（HitFrom）",'
assert g.count(anchor) == 1
i = g.index(anchor)
j = g.rfind("{", 0, i)
entry = ('{\n   "name": "同じ種の番号（DetSerial・DetDecoySerial = サーバーだけ・複製しない = C-381）",\n'
         '   "pattern": "(->|\\\\.|^|[^\\\\w>.])Det(Decoy)?Serial\\\\s*(=[^=]|\\\\+=|-=|\\\\+\\\\+|--)|(\\\\+\\\\+|--)\\\\s*[\\\\w.>()\\\\-]*Det(Decoy)?Serial",\n'
         '   "allow_files": [\n    "XGearCCRules\\\\.cpp",\n    "XGearCCSkills\\\\.cpp",\n    "XGearCCPawn\\\\.h",\n    "XGearCCRules\\\\.h"\n   ]\n  },\n  ')
g = g[:j] + entry + g[j:]
tp.commit()
io.open(REG, "w", encoding="utf-8", newline="").write(g)
print("registry entry added")
