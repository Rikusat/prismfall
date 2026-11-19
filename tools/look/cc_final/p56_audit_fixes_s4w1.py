# -*- coding: utf-8 -*-
"""監査役の段 4 波 1 の報告（tools/look/cc_final/net_audit_stage4_w1.md = 直してから 2 件）の直し:
   B-1 スタンビーム: 敵対の効果の口（CanHarm）が偽なら、0.3 秒の猶予なしで切る（繋いだ後に相手か自分が自陣の拠点の区画へ入ると、最長 0.3 秒 減速と麻痺が効いていた）
   B-2 狙う向きも刻みの中で留める（SkAimYawDeg・SkAimPitchDeg = スキルのビットが立っている刻みの撃つ向き）。規則はそこを読む
       （前は、フレームの最後の入力の向き = 短い押しでは省かれて 0 になりえた）。+ 離した瞬間も留める（SkillEdge の 16 / 32 / 64 / 128 = 波 2 の壁）
   判断できない 6: 別の麻痺の途中の相手には、麻痺を始めない（最長 1.5 秒を越えて続けて掛からない）
   残り: 出撃の瞬間に溜まった押しを消す / 終了で見えの欄を畳む / Sk を Begin・復帰・後から入った機体で戻す / 終わった区画は描かない / 拠点の区画の半径の直書き
   台帳と道具: 見張りの型 4 つ + 広げる 2 つ・team_only の名前・陰性対照の例
   D-6: 通信量の予算は docs/86 §9（§8 は不正への備え）
   + 試し xgear.CCNetAutoSkill 2 = 人の操作の重い側（照準へ舵 入・射撃を押したまま・照準を振り続ける）= 上りの量を測る"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	uint8 SkillEdge = 0;           // 押した瞬間の留め（1 Q / 2 E / 4 F / 8 右クリック）= 刻みが立てる・サーバーの規則が読んで消す\n",
     "	uint8 SkillEdge = 0;           // 押した瞬間の留め（1 Q / 2 E / 4 F / 8 右クリック）・離した瞬間（16 Q / 32 E / 64 F / 128 右クリック）= 刻みが立てる・サーバーの規則が読んで消す\n"
     "	float SkAimYawDeg = 0.f, SkAimPitchDeg = 0.f;   // 🔴 スキルのビットが立っていた最後の刻みの撃つ向き（規則はここを読む = フレームの最後の入力を読まない）\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	bPrevSkQ = bSkillQ; bPrevSkE = bSkillE; bPrevSkF = bSkillF; bPrevSkAlt = bSkillAlt;\n",
     "	if (!bSkillQ && bPrevSkQ) { SkillEdge |= 16; }\n"
     "	if (!bSkillE && bPrevSkE) { SkillEdge |= 32; }\n"
     "	if (!bSkillF && bPrevSkF) { SkillEdge |= 64; }\n"
     "	if (!bSkillAlt && bPrevSkAlt) { SkillEdge |= 128; }\n"
     "	// 🔴 監査 段 4 波 1 の B-2: 向きも刻みの中で留める（スキルのビットが立っている刻み = 向きが包みに乗っている刻み）\n"
     "	if (bSkillQ || bSkillE || bSkillF || bSkillAlt) { SkAimYawDeg = FireYawDeg; SkAimPitchDeg = FirePitchDeg; }\n"
     "	bPrevSkQ = bSkillQ; bPrevSkE = bSkillE; bPrevSkF = bSkillF; bPrevSkAlt = bSkillAlt;\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("		return FRotator(P->Move->FirePitchDeg, P->Move->FireYawDeg, 0.f).Vector();\n",
     "		return FRotator(P->Move->SkAimPitchDeg, P->Move->SkAimYawDeg, 0.f).Vector();   // 🔴 刻みの中で留めた向き（監査 B-2）\n"),
    ("		const bool bAimOn = CanHarm(P, F) && To.Size()", "		const bool bHarm = CanHarm(P, F);   // 🔴 監査 B-1: 敵対の効果の口が偽なら、猶予なしで切る（拠点の安全地帯）\n		const bool bAimOn = bHarm && To.Size()"),
    ("		if (F->bDead || K.StunOffT >= Skill::StunOffSec)\n", "		if (F->bDead || !bHarm || K.StunOffT >= Skill::StunOffSec)\n"),
    ("F->bDead ? TEXT(\"相手が倒れた\") : TEXT(\"照準が外れた\"));", "F->bDead ? TEXT(\"相手が倒れた\") : (!bHarm ? TEXT(\"拠点の安全地帯\") : TEXT(\"照準が外れた\")));"),
    ("			if (K.StunActiveT < 0.f && K.StunHoldT >= Skill::StunHoldSec && F->Sk.StunImmuneT <= 0.f)\n",
     "			if (K.StunActiveT < 0.f && K.StunHoldT >= Skill::StunHoldSec && F->Sk.StunImmuneT <= 0.f && !F->Move->bStun)   // 別の麻痺の途中なら始めない（続けて掛からない）\n"),
    ("		const bool bWasStun = P->Move->bStun;\n", ""),
    ("		(void)bWasStun;\n", ""),
    ("void UXGearCCRules::TickSkills(float Dt)\n{\n",
     "void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)\n"
     "{\n"
     "	if (!P) { return; }\n"
     "	const float U = P->Sk.Ult;\n"
     "	P->Sk = FXGearCCSkillState();\n"
     "	if (bKeepUlt) { P->Sk.Ult = U; }\n"
     "	P->StatusBits = 0;\n"
     "	P->BeamAlly = nullptr;\n"
     "	P->BeamFoe = nullptr;\n"
     "	if (P->Move) { P->Move->SkillEdge = 0; P->Move->bStun = false; P->Move->bNoBoost = false; P->Move->SpeedK = 1.f; }\n"
     "}\n"
     "\n"
     "void UXGearCCRules::ClearSkillView()\n"
     "{\n"
     "	// 終了・始め直し: 見えの欄と運動に効く状態を畳む（TickSkills は試合の相でしか回らない = 最後の値のまま残っていた）\n"
     "	UWorld* W = GetWorld();\n"
     "	if (!W) { return; }\n"
     "	for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { ResetSkill(*It, true); }\n"
     "	if (GS) { GS->Fields.Reset(); }\n"
     "	FieldOwners.Reset();\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickSkills(float Dt)\n{\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	int32 RuleTestMode() const;\n", "	int32 RuleTestMode() const;\n	void ResetSkill(AXGearCCPawn* P, bool bKeepUlt);   // スキルのサーバーの側の状態と見えの欄を戻す\n	void ClearSkillView();                             // 全機 + 区画\n"),
    ("FVector2D::Distance(MapXY, BaseXY[Team]) <= 26.f; }", "FVector2D::Distance(MapXY, BaseXY[Team]) <= XGearCC::BaseZoneRM; }"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("#include \"XGearCCBoard.h\"\n#include \"XGearCCBoard.h\"\n", "#include \"XGearCCBoard.h\"\n"),
    ("	GS->MatchStartTime = Now();\n	SetFrozenAll(false);\n",
     "	GS->MatchStartTime = Now();\n	SetFrozenAll(false);\n"
     "	// 🔴 監査 段 4 波 1: 出撃の秒読みの間に溜まった押し（刻みは秒読みの間も留める）を消す = 押していないのに出撃の瞬間にスキルが出ない\n"
     "	for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Move) { P->Move->SkillEdge = 0; } } }\n"),
    ("	GS->Winner = int8(Win);\n	SetFrozenAll(true);\n", "	GS->Winner = int8(Win);\n	SetFrozenAll(true);\n	ClearSkillView();   // 🔴 終了で見えの欄（帯・状態・区画）を畳む\n"),
    ("		P->PlaceAt(H.XY, H.Yaw);\n		P->HP = P->MaxHP;\n		P->SetDead(false);\n",
     "		P->PlaceAt(H.XY, H.Yaw);\n		P->HP = P->MaxHP;\n		P->SetDead(false);\n		ResetSkill(P, true);   // 復帰: EN・繋がり・状態を戻す（奥の手のたまりは持ち越す）\n"),
    ("		P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n		P->HP = P->MaxHP;\n		P->SetDead(false);\n		if (P->Move) { P->Move->bFrozen = !InPlay(); }\n",
     "		P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n		P->HP = P->MaxHP;\n		P->SetDead(false);\n		ResetSkill(P, false);\n		if (P->Move) { P->Move->bFrozen = !InPlay(); }\n"),
    ("	GS->Fields.Reset();\n	FieldOwners.Reset();\n	PreEndTime = Now() + GXGearCCPreSec;\n", "	ClearSkillView();\n	for (const FHome& H : Homes) { ResetSkill(H.P.Get(), false); }\n	PreEndTime = Now() + GXGearCCPreSec;\n"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("			for (const FXGearCCField& Fd : GSv->Fields)\n			{\n", "			for (const FXGearCCField& Fd : GSv->Fields)\n			{\n				if (GSv->Now() >= Fd.EndTime) { continue; }   // 終わった区画は描かない（配り直しが届く前でも）\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	bool bPrevQ = false, bPrevE = false, bPrevF = false, bPrevAlt = false;\n", ""),
])
fix(os.path.join(X, "XGearCCNet.h"), [("docs/86 §8 の線 4 KB/s", "docs/86 §9 の線 4 KB/s")])
fix(os.path.join(X, "XGearCCSimStat.h"), [
    ("	bool NetAutoSkill();", "	int32 NetAutoSkillMode();            // 1 = スキルを周期で押す / 2 = 人の操作の重い側（照準へ舵 入・射撃を押したまま・照準を振り続ける = 上りの量を測る）\n	bool NetAutoSkill();"),
])
fix(os.path.join(X, "XGearCCSimStat.cpp"), [
    ("bool XGearCCSimStat::NetAutoSkill() { return GXGearCCNetAutoSkill != 0; }\n",
     "bool XGearCCSimStat::NetAutoSkill() { return GXGearCCNetAutoSkill == 1; }\nint32 XGearCCSimStat::NetAutoSkillMode() { return GXGearCCNetAutoSkill; }\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("入力の包みの差分の形（docs/86 §8）", "入力の包みの差分の形（docs/86 §9）"),
    ("	Move->FireYawDeg = R.Yaw;\n	Move->FirePitchDeg = R.Pitch;\n}\n",
     "	Move->FireYawDeg = R.Yaw;\n	Move->FirePitchDeg = R.Pitch;\n"
     "	if (XGearCCSimStat::NetAutoSkillMode() == 2)\n"
     "	{\n"
     "		// 試し（段 4・上りの量の重い側）: 照準へ舵 入・射撃を押したまま・照準を振り続ける（狙う向き 3 B + 撃つ向き 4 B が毎刻み変わる）\n"
     "		const float Tm = GetWorld()->GetTimeSeconds();\n"
     "		const float Sw = FMath::Fmod(Tm * 40.f, 360.f);\n"
     "		Move->bSkillQ = false; Move->bSkillE = false; Move->bSkillF = false; Move->bSkillAlt = false;\n"
     "		Move->bFire = !bDead;\n"
     "		Move->FireYawDeg = Sw;\n"
     "		Move->FirePitchDeg = 5.f * FMath::Sin(Tm * 3.f);\n"
     "		Move->bAimSteer = true;\n"
     "		Move->AimWorldYawDeg = Sw;\n"
     "		if (Move->AimSteerFullDeg <= 0.f) { Move->AimSteerFullDeg = 30.f; }\n"
     "	}\n"
     "}\n"),
])

# ---- 台帳と道具 ----
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
SRV4 = ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCCombat\\.cpp", "XGearCCSkills\\.cpp"]
names = {e["name"] for e in reg["server_only_writes"]}
ADD = [
    {"name": "スキルのサーバーの側の状態（Sk）", "pattern": "(->|\\.)Sk\\.\\w+\\s*(=[^=]|\\+=|-=|\\*=)", "allow_files": SRV4},
    {"name": "持ち主の計器（NetSkill）", "pattern": "(->|\\.)NetSkill\\.\\w+\\s*(=[^=]|\\+=|-=)", "allow_files": ["XGearCCRules\\.cpp", "XGearCCSkills\\.cpp"]},
    {"name": "区画（GameState の Fields）", "pattern": "(->|\\.)Fields\\.(Add|Emplace|Insert|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)\\w*\\s*\\(", "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCSkills\\.cpp"]},
    {"name": "押した瞬間の留め（SkillEdge）", "pattern": "(->|\\.)SkillEdge\\s*(=[^=]|\\|=|&=)", "allow_files": ["XGearCCSkills\\.cpp", "XGearCCMovement\\.cpp", "XGearCCRules\\.cpp"]},
]
for e in ADD:
    if e["name"] not in names:
        reg["server_only_writes"].append(e)
for e in reg["server_only_writes"]:
    if e["name"] == "麻痺・速さの倍率（運動の状態）":
        e["pattern"] = "(->|\\.)(bStun|bNoBoost|SpeedK)\\s*(=[^=]|\\|=|&=|\\*=)"
    if e["name"] == "状態の旗・帯の相手（機体の複製）":
        e["pattern"] = "(->|\\.)(StatusBits|BeamAlly|BeamFoe)\\s*(=[^=]|\\|=|&=)"
reg["team_only"] = sorted(set(reg["team_only"]) | {"^EN$", "^Ult$", "Energy", "Charges", "^Ready[QEF]$", "SkillState"})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove":
        r["checks"] = r["checks"].replace("省くのはサーバーの刻みが読まない欄だけ）", "省くのは「照準へ舵が切の狙う向き」と「射撃もスキルも無い入力の撃つ向き」= サーバーの刻みが読まない欄だけ。スキルの向きは刻みの中で留めた欄 SkAimYawDeg・SkAimPitchDeg を規則が読む）")
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
fix("tools/net/xgear_net_audit.py", [
    ("            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\",", "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T7(AXGearCCPawn* P) { P->Move->bStun = false; }\\n\"),\n            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\","),
])
print("ok p56")
