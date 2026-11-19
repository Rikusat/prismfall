# -*- coding: utf-8 -*-
"""段 4 波 1 の続き（p40 の後に当てる）= 相談役の指摘の取り込み:
   1. 押した瞬間は刻みの中で留める（Movement の SkillEdge・前の刻みの押しは状態の欄）= サーバーが 1 フレームに何刻み使っても落ちない
   2. 敵対の効果の口 CanHarm 1 つ（誤射なし・自分の物で自分は傷つかない・拠点の安全地帯）= ApplyDamage と状態の付与（スタンビーム）の両方が通る
   3. 麻痺は射撃も止める（docs/89 = 舵・ブースト・射撃・スキル）= サーバーも見せ弾も
   4. 照合: サーバーが決めた切り替え（動けない・降下・麻痺・速さの倍率）の戻しを別に数える + 陰性対照（xgear.CCNetNoSkillCmp）
   5. 試し: xgear.CCNetAutoSkill（クライアントの自機が Q・F・E を周期で押す）・xgear.CCSkillProbe（4 Hz の行 [CC-SKILLV] = 速さ・状態・EN・上り下りのバイト）
   6. 道具: サーバーだけの組に XGearCCSkills"""
import io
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
    ("X(bool, bStun) X(bool, bNoBoost)", "X(bool, bStun) X(bool, bNoBoost) X(bool, bPrevSkQ) X(bool, bPrevSkE) X(bool, bPrevSkF) X(bool, bPrevSkAlt)"),
    ("	bool bNoBoost = false;         // ブースト不可\n",
     "	bool bNoBoost = false;         // ブースト不可\n"
     "	bool bPrevSkQ = false, bPrevSkE = false, bPrevSkF = false, bPrevSkAlt = false;   // 前の刻みの押し（状態の欄）\n"
     "	uint8 SkillEdge = 0;           // 押した瞬間の留め（1 Q / 2 E / 4 F / 8 右クリック）= 刻みが立てる・サーバーの規則が読んで消す\n"
     "	bool bTestNoSkillCmp = false;  // 試し（陰性対照）: スキルの欄（麻痺・速さの倍率・ブースト不可）の照合を外す\n"),
    ("	float NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;",
     "	int64 NetCorrSwitch = 0;             // 戻しのうち、サーバーが決めた切り替え（動けない・降下・麻痺・速さの倍率）が控えと違っていた物\n"
     "	float NetCorrSwitchMaxCm = 0.f, NetCorrOtherMaxCm = 0.f;\n"
     "	float NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep) { ApplyInput(FrozenKeep); } };\n",
     "	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep) { ApplyInput(FrozenKeep); } };\n"
     "	// 🔴 段 4: スキルの押した瞬間は刻みの中で留める（規則はフレームごと = サーバーは 1 フレームに 2 刻み以上使う。フレームで比べると短い押しが落ちる）\n"
     "	if (bSkillQ && !bPrevSkQ) { SkillEdge |= 1; }\n"
     "	if (bSkillE && !bPrevSkE) { SkillEdge |= 2; }\n"
     "	if (bSkillF && !bPrevSkF) { SkillEdge |= 4; }\n"
     "	if (bSkillAlt && !bPrevSkAlt) { SkillEdge |= 8; }\n"
     "	bPrevSkQ = bSkillQ; bPrevSkE = bSkillE; bPrevSkF = bSkillF; bPrevSkAlt = bSkillAlt;\n"),
    ("	if (PosErr <= 5.f && YawErr <= 0.5f && bSkillSame && MineFlags == (S.Flags & (64 | 4 | 128)))",
     "	const bool bSwitch = !bSkillSame || MineFlags != (S.Flags & (64 | 4 | 128));   // サーバーが決めた切り替え（動けない・降下・麻痺・速さの倍率・ブースト不可）\n"
     "	const bool bSwitchSeen = bTestNoSkillCmp ? ((MineFlags & (64 | 4)) != (S.Flags & (64 | 4))) : bSwitch;   // 陰性対照: スキルの欄の照合を外す\n"
     "	if (PosErr <= 5.f && YawErr <= 0.5f && !bSwitchSeen)"),
    ("	NetCorrWinMaxCm = FMath::Max(NetCorrWinMaxCm, OutShiftCm);\n",
     "	NetCorrWinMaxCm = FMath::Max(NetCorrWinMaxCm, OutShiftCm);\n"
     "	if (bSwitch) { ++NetCorrSwitch; NetCorrSwitchMaxCm = FMath::Max(NetCorrSwitchMaxCm, OutShiftCm); }\n"
     "	else { NetCorrOtherMaxCm = FMath::Max(NetCorrOtherMaxCm, OutShiftCm); }\n"),
])

fix(os.path.join(X, "XGearCCRules.h"), [
    ("	float Heal(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From);\n",
     "	float Heal(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From);\n"
     "	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	// 🔴 敵対の効果の口（ダメージ・減速・麻痺・封印・押し出し…の全部が通る）: 誤射なし・自分の物で自分は傷つかない・拠点の安全地帯（中へ効かない・中から効かせない）\n"
     "	bool CanHarm(const AXGearCCPawn* From, const AXGearCCPawn* Target) const;\n"
     "	int32 RuleTestMode() const;\n"
     "	int32 SkillTestPh = 0;\n"),
    ("	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan);\n", ""),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("float UXGearCCRules::ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind)\n{\n",
     "int32 UXGearCCRules::RuleTestMode() const { return GXGearCCRuleTest; }\n"
     "\n"
     "bool UXGearCCRules::CanHarm(const AXGearCCPawn* From, const AXGearCCPawn* Target) const\n"
     "{\n"
     "	if (!Target || Target->bDead) { return false; }\n"
     "	if (From && (From == Target || From->Team == Target->Team)) { return false; }   // 味方への誤射なし・自分の物で自分は傷つかない\n"
     "	// 🔴 docs/89 §13.4-15（監査 B-3）: 拠点の安全地帯 = 外からは中に効かない・中から外へも効かない\n"
     "	if (Target->InOwnBaseZone() || (From && From->InOwnBaseZone())) { return false; }\n"
     "	return true;\n"
     "}\n"
     "\n"
     "float UXGearCCRules::ApplyDamage(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From, const TCHAR* Kind)\n{\n"),
    ("	if (From && (From == Target || From->Team == Target->Team)) { return 0.f; }   // 味方への誤射なし・自分の物で自分は傷つかない\n"
     "	// 🔴 監査 B-3（docs/89 §13.4-15）: 拠点の安全地帯 = 外からの弾・爆風は中に効かない・中から外へも効かない。ダメージの口はここ 1 つ = スキルにも同じく効く\n"
     "	if (Target->InOwnBaseZone() || (From && From->InOwnBaseZone())) { return 0.f; }\n",
     "	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("		const bool bCan = P->Move->bFire && !P->InOwnBaseZone();", "		const bool bCan = P->Move->bFire && !P->Move->bStun && !P->InOwnBaseZone();"),
])

fix(os.path.join(X, "XGearCCSimStat.h"), [
    ("	bool NetAutoFire();",
     "	bool NetAutoSkill();                 // xgear.CCNetAutoSkill（1 = 手元の自機が 12 秒の周期で Q・F・E を押す = 段 4 の入力の道の証人）\n"
     "	bool SkillProbe();                   // xgear.CCSkillProbe（1 = 手元の自機が 4 Hz で [CC-SKILLV] の行を出す）\n"
     "	bool NoSkillCmp();                   // xgear.CCNetNoSkillCmp（1 = 陰性対照: スキルの欄の照合を外す）\n"
     "	bool NetAutoFire();"),
])
fix(os.path.join(X, "XGearCCSimStat.cpp"), [
    ("bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }\n",
     "bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }\n"
     "static int32 GXGearCCNetAutoSkill = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCNetAutoSkill(TEXT(\"xgear.CCNetAutoSkill\"), GXGearCCNetAutoSkill,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 4）: 1 = 手元の自機が、試合の時計の 12 秒の周期で Q（0.5〜2.5 秒）・F（10.0〜10.3 秒）・E（11.0〜11.8 秒）を押す。既定 0\"));\n"
     "bool XGearCCSimStat::NetAutoSkill() { return GXGearCCNetAutoSkill != 0; }\n"
     "static int32 GXGearCCSkillProbe = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCSkillProbe(TEXT(\"xgear.CCSkillProbe\"), GXGearCCSkillProbe,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 4）: 1 = 手元の自機が 4 Hz で [CC-SKILLV]（速さ・ヨー・状態・EN・奥の手・戻し・上り下りのバイト）を出す。既定 0\"));\n"
     "bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }\n"
     "static int32 GXGearCCNetNoSkillCmp = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCNetNoSkillCmp(TEXT(\"xgear.CCNetNoSkillCmp\"), GXGearCCNetNoSkillCmp,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 4・陰性対照）: 1 = 自機の照合で、スキルの欄（麻痺・速さの倍率・ブースト不可）を比べない。既定 0\"));\n"
     "bool XGearCCSimStat::NoSkillCmp() { return GXGearCCNetNoSkillCmp != 0; }\n"),
])

fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	TMap<TWeakObjectPtr<AXGearCCPawn>, float> HitSeen;", "	float SkillProbeT = 0.f;          // 試しの行 [CC-SKILLV] の間隔\n	TMap<TWeakObjectPtr<AXGearCCPawn>, float> HitSeen;"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#include \"XGearCCSimStat.h\"\n", "#include \"XGearCCSimStat.h\"\n#include \"XGearCCGameState.h\"\n#include \"Engine/NetDriver.h\"\n"),
    ("	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n",
     "	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n"
     "	if (XGearCCSimStat::NetAutoSkill())\n"
     "	{\n"
     "		// 試し（段 4）: 試合の時計の 12 秒の周期で押す（サーバーの台本 5 の 減速 3〜6・麻痺 8〜9.5 と重ならない所）\n"
     "		const AXGearCCGameState* GSa = AXGearCCGameState::Get(GetWorld());\n"
     "		const float Ct = (GSa && GSa->MatchStartTime >= 0.f) ? FMath::Fmod(GSa->Elapsed(), 12.f) : -1.f;\n"
     "		Move->bSkillQ = (Ct >= 0.5f && Ct < 2.5f);\n"
     "		Move->bSkillF = (Ct >= 10.f && Ct < 10.3f);\n"
     "		Move->bSkillE = (Ct >= 11.f && Ct < 11.8f);\n"
     "	}\n"),
    ("				const bool bCanFire = Move->bFire && !InOwnBaseZone();", "				const bool bCanFire = Move->bFire && !Move->bStun && !InOwnBaseZone();"),
    ("	if (NetLogT >= 5.f)\n	{\n		NetLogT = 0.f;\n",
     "	Move->bTestNoSkillCmp = XGearCCSimStat::NoSkillCmp();\n"
     "	if (Want == EM::ClientOwn && XGearCCSimStat::SkillProbe())\n"
     "	{\n"
     "		SkillProbeT += Dt;\n"
     "		if (SkillProbeT >= 0.25f)\n"
     "		{\n"
     "			SkillProbeT = 0.f;\n"
     "			const AXGearCCGameState* GSp = AXGearCCGameState::Get(GetWorld());\n"
     "			const UNetDriver* ND = GetWorld()->GetNetDriver();\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILLV] t=%.2f 速さ %.2f ヨー %.2f ｜ 状態 %d・倍率 %.2f・麻痺 %d ｜ EN %d・奥の手 %d・区画 %d ｜ 戻し %lld（切り替え %lld・最大 %.1f cm ｜ ほか 最大 %.1f cm）・跳んだ %lld ｜ 押し Q%d E%d F%d ｜ 上り %d B/s・下り %d B/s\"),\n"
     "			       GSp ? GSp->Elapsed() : 0.f, Move->FwdSpeedMps, float(GetActorRotation().Yaw), int32(StatusBits), Move->SpeedK, Move->bStun ? 1 : 0, int32(NetSkill.EN), int32(NetSkill.Ult), GSp ? GSp->Fields.Num() : 0,\n"
     "			       Move->NetCorr, Move->NetCorrSwitch, Move->NetCorrSwitchMaxCm, Move->NetCorrOtherMaxCm, int64(NetHardSnaps), Move->bSkillQ ? 1 : 0, Move->bSkillE ? 1 : 0, Move->bSkillF ? 1 : 0,\n"
     "			       ND ? int32(ND->OutBytesPerSecond) : -1, ND ? int32(ND->InBytesPerSecond) : -1);\n"
     "		}\n"
     "	}\n"
     "	if (NetLogT >= 5.f)\n	{\n		NetLogT = 0.f;\n"),
])

fix("tools/net/xgear_net_audit.py", [
    ("    SERVER_ONLY = (\"XGearCCGameMode\", \"XGearCCRules\", \"XGearCCCombat.\", \"XGearCCBot\")",
     "    SERVER_ONLY = (\"XGearCCGameMode\", \"XGearCCRules\", \"XGearCCCombat.\", \"XGearCCSkills\", \"XGearCCBot\")"),
])
print("ok p41")
