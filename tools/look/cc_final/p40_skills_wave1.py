# -*- coding: utf-8 -*-
"""完成フェーズ 段 4 波 1（tools/look/cc_final/s4_plan.md）: スキルの土台 + サポート（Q リペアビーム ★・E スタンビーム ★・F リカバリーフィールド・特性 自己修復）。
   - 入力: Q・E・F・右クリック（Bits の 32 / 64 / 128 と Bits2 の 1）= 番号つきの入力の列に乗る
   - 運動の状態の欄: SpeedK（速さの倍率 = 減速・バフ・0.01 刻み）・bStun（麻痺 = 舵・ブースト・照準へ舵が止まる）・bNoBoost。刻みの間だけ効かせる。持ち主へは NetOwn（Flags の 128・Flags2・SpeedPct）
   - 機体の複製: StatusBits（全員 = 見え）・BeamAlly / BeamFoe（全員 = 帯の見え）・NetSkill（持ち主だけ = EN・奥の手）
   - 試合の状態: Fields（区画 = 位置・半径・終わる時刻・種類・チーム）
   - サーバー: XGearCCSkills.cpp（規則の一部）。ダメージ +15%（リペアビームの相手）は ApplyDamage の口で
   - 見え: 帯（リペア = 緑の弧 / スタン = 琥珀の直線）と区画の輪を AXGearCCCombatView が描く。HUD = EN・奥の手・状態
   - 台本 4（xgear.CCRuleTest 4）+ 道具 tools/net/xgear_skill_check.py"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs, allow_multi=()):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1 and not (old in allow_multi and c >= 1):
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


# ══════ 表 ══════
fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	constexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）\n",
     "	constexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）\n"
     "	// 🔴 完成フェーズ 段 4（docs/89 §4）: スキルの数。Ric が遊んでから直す（全部ここ）\n"
     "	namespace Skill\n"
     "	{\n"
     "		// 共通\n"
     "		constexpr float EnRegenWaitSec = 1.5f, EnRegenPerSec = 12.f;   // EN: 1.5 秒使わないと 12 /s で戻る\n"
     "		constexpr float UltPerAmount = 40.f;                           // 与ダメ・回復 40 ごとに奥の手 +1\n"
     "		// サポート\n"
     "		constexpr float BeamEnPerSec = 20.f;\n"
     "		constexpr float RepairConeDeg = 15.f, RepairRangeM = 32.f, RepairBreakM = 34.f, RepairLosSec = 0.5f;\n"
     "		constexpr float RepairHps = 90.f, RepairDamageK = 1.15f, RepairSpeedK = 1.10f;\n"
     "		constexpr float StunConeDeg = 12.f, StunRangeM = 28.f, StunOffSec = 0.3f, StunSlowK = 0.70f;\n"
     "		constexpr float StunHoldSec = 0.8f, StunMaxSec = 1.5f, StunImmuneSec = 5.f;\n"
     "		constexpr float RecoverFieldRM = 14.f, RecoverFieldSec = 8.f, RecoverFieldHps = 120.f;\n"
     "		constexpr float SelfRepairWaitSec = 5.f, SelfRepairHps = 25.f;\n"
     "	}\n"),
])

# ══════ 網の構造体 ══════
OWN_FLAGS = "	UPROPERTY() float DropT = 0.f;\n	UPROPERTY() uint8 Flags = 0;      // 1 点火中 / 2 ブーストの鍵 / 4 降下中 / 8 支えられている / 16 縁から滑っている / 32 挟まりの滑らせ\n"
fix(os.path.join(X, "XGearCCNet.h"), [
    (OWN_FLAGS, OWN_FLAGS +
     "	UPROPERTY() uint8 Flags2 = 0;     // 🔴 段 4: 1 ブースト不可（Flags の 64 = 動けない・128 = 麻痺）\n"
     "	UPROPERTY() uint8 SpeedPct = 100; // 🔴 段 4: 速さの倍率 %（減速・バフ・0.01 刻み = 運動の状態の SpeedK）\n"),
    ("	UPROPERTY() int16 FirePitch = 0;  // 撃つ向きのピッチ × 100（0.01° 刻み・±90°）\n",
     "	UPROPERTY() int16 FirePitch = 0;  // 撃つ向きのピッチ × 100（0.01° 刻み・±90°）\n"
     "	UPROPERTY() uint8 Bits2 = 0;      // 🔴 段 4: 1 右クリック（Bits の 32 = Q・64 = E・128 = F）\n"),
    ("// 全員に配る姿（他機の補間に要る物だけ）\n",
     "// 🔴 段 4: 持ち主だけに配るスキルの計器（docs/86 §6 = 敵の EN・奥の手は配らない）\n"
     "USTRUCT()\n"
     "struct FXGearCCNetSkill\n"
     "{\n"
     "	GENERATED_BODY()\n"
     "	UPROPERTY() uint8 EN = 100;       // 0〜100\n"
     "	UPROPERTY() uint8 Ult = 0;        // 奥の手のたまり 0〜100\n"
     "	UPROPERTY() uint8 Charges = 0;    // 回数のあるスキルの残り（壁）\n"
     "	UPROPERTY() float ReadyQ = 0.f;   // 再使用が明けるサーバーの時刻\n"
     "	UPROPERTY() float ReadyE = 0.f;\n"
     "};\n"
     "\n"
     "// 🔴 段 4: 区画（床に出る範囲の技 = 全員に見える）。試合の状態（GameState）が配る\n"
     "USTRUCT()\n"
     "struct FXGearCCField\n"
     "{\n"
     "	GENERATED_BODY()\n"
     "	UPROPERTY() FVector_NetQuantize Pos = FVector::ZeroVector;\n"
     "	UPROPERTY() float R = 0.f;        // 半径 m\n"
     "	UPROPERTY() float EndTime = 0.f;  // 終わるサーバーの時刻\n"
     "	UPROPERTY() uint8 Kind = 0;       // 1 回復（リカバリーフィールド）\n"
     "	UPROPERTY() int8 Team = 0;\n"
     "};\n"
     "\n"
     "// 全員に配る姿（他機の補間に要る物だけ）\n"),
], allow_multi=(OWN_FLAGS,))

# ══════ 運動 ══════
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(float, FireYawDeg) X(float, FirePitchDeg)", "X(float, FireYawDeg) X(float, FirePitchDeg) X(float, SpeedK)"),
    ("X(bool, bFrozen) X(bool, bFire)", "X(bool, bFrozen) X(bool, bFire) X(bool, bSkillQ) X(bool, bSkillE) X(bool, bSkillF) X(bool, bSkillAlt) X(bool, bStun) X(bool, bNoBoost)"),
    ("	bool bFire = false;\n	float FireYawDeg = 0.f, FirePitchDeg = 0.f;   // 撃つ向き（世界のヨー・ピッチ。砲口から照準の先へ）\n",
     "	bool bFire = false;\n	float FireYawDeg = 0.f, FirePitchDeg = 0.f;   // 撃つ向き（世界のヨー・ピッチ。砲口から照準の先へ）\n"
     "	bool bSkillQ = false, bSkillE = false, bSkillF = false, bSkillAlt = false;   // 🔴 段 4: スキルの入力（Q・E・F・右クリック）= 刻みが運ぶ・サーバーの規則が読む\n"
     "	// 🔴 段 4: スキルが運動に効かせる物（サーバーの規則が書く = 状態の欄・持ち主へ配る）\n"
     "	float SpeedK = 1.f;            // 速さの倍率（減速・バフ・0.01 刻み）\n"
     "	bool bStun = false;            // 麻痺 = 舵・ブースト・照準へ舵が止まる（前後は効く）\n"
     "	bool bNoBoost = false;         // ブースト不可\n"),
    ("		bool bFire = false;\n		float FireYawDeg = 0.f, FirePitchDeg = 0.f;\n		uint32 Seq = 0;\n",
     "		bool bFire = false;\n		float FireYawDeg = 0.f, FirePitchDeg = 0.f;\n		bool bSkillQ = false, bSkillE = false, bSkillF = false, bSkillAlt = false;\n		uint32 Seq = 0;\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	In.bFire = bFire; In.FireYawDeg = FireYawDeg; In.FirePitchDeg = FirePitchDeg;\n",
     "	In.bFire = bFire; In.FireYawDeg = FireYawDeg; In.FirePitchDeg = FirePitchDeg;\n	In.bSkillQ = bSkillQ; In.bSkillE = bSkillE; In.bSkillF = bSkillF; In.bSkillAlt = bSkillAlt;\n"),
    ("	bFire = In.bFire; FireYawDeg = In.FireYawDeg; FirePitchDeg = In.FirePitchDeg;\n",
     "	bFire = In.bFire; FireYawDeg = In.FireYawDeg; FirePitchDeg = In.FirePitchDeg;\n	bSkillQ = In.bSkillQ; bSkillE = In.bSkillE; bSkillF = In.bSkillF; bSkillAlt = In.bSkillAlt;\n"),
    ("		B.bFrozen = (S.Flags & 64) != 0;\n", "		B.bFrozen = (S.Flags & 64) != 0;\n		B.bStun = (S.Flags & 128) != 0;\n		B.bNoBoost = (S.Flags2 & 1) != 0;\n		B.SpeedK = float(S.SpeedPct) / 100.f;\n"),
    ("	const uint8 MineFlags = (Mine.bFrozen ? 64 : 0) | (Mine.bDropping ? 4 : 0);\n"
     "	if (PosErr <= 5.f && YawErr <= 0.5f && MineFlags == (S.Flags & (64 | 4)))",
     "	const uint8 MineFlags = (Mine.bFrozen ? 64 : 0) | (Mine.bDropping ? 4 : 0) | (Mine.bStun ? 128 : 0);\n"
     "	const bool bSkillSame = (FMath::RoundToInt(Mine.SpeedK * 100.f) == int32(S.SpeedPct)) && (Mine.bNoBoost == ((S.Flags2 & 1) != 0));   // 🔴 段 4: 速さの倍率・ブースト不可も控えと比べる\n"
     "	if (PosErr <= 5.f && YawErr <= 0.5f && bSkillSame && MineFlags == (S.Flags & (64 | 4 | 128)))"),
    ("	if (bFrozenStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }\n"
     "	ON_SCOPE_EXIT { if (bFrozenStep) { ApplyInput(FrozenKeep); } };\n",
     "	if (bFrozenStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }\n"
     "	// 🔴 段 4: スキルが運動に効かせる物（状態の欄）= この刻みの間だけ: 麻痺（舵・ブースト・照準へ舵が止まる）・ブースト不可・速さの倍率（最高速とブーストの最高速に掛ける）\n"
     "	const bool bSkillStep = bStun || bNoBoost;\n"
     "	if (bStun) { Steer = 0.f; bBoost = false; bAimSteer = false; }\n"
     "	if (bNoBoost) { bBoost = false; }\n"
     "	const float KeepVMax = VMaxMps, KeepBoostVMax = BoostVMaxMps;\n"
     "	if (!FMath::IsNearlyEqual(SpeedK, 1.f)) { VMaxMps *= SpeedK; BoostVMaxMps *= SpeedK; }\n"
     "	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep) { ApplyInput(FrozenKeep); } };\n"),
    ("	bFire = false;\n	bBoosting = false;", "	bFire = false;\n	bSkillQ = false; bSkillE = false; bSkillF = false; bSkillAlt = false;\n	bBoosting = false;"),
])

# ══════ 機体 ══════
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("#include \"XGearCCPawn.generated.h\"\n",
     "#include \"XGearCCPawn.generated.h\"\n"
     "\n"
     "// 🔴 完成フェーズ 段 4: スキルのサーバーの側の状態（機体ごと・配らない = 規則 XGearCCSkills.cpp だけが読み書きする）\n"
     "struct FXGearCCSkillState\n"
     "{\n"
     "	float EN = 100.f, ENIdleT = 0.f;          // 押し続ける技の資源\n"
     "	float Ult = 0.f, UltAcc = 0.f;            // 奥の手のたまり・この回りに足す分\n"
     "	bool bPrevQ = false, bPrevE = false, bPrevF = false, bPrevAlt = false;\n"
     "	TWeakObjectPtr<class AXGearCCPawn> BeamAlly, BeamFoe;\n"
     "	float BeamLosT = 0.f, StunOffT = 0.f, StunHoldT = 0.f, StunActiveT = -1.f;\n"
     "	// 受ける側\n"
     "	float StunImmuneT = 0.f, SilenceT = 0.f;\n"
     "	float LastHurtTime = -1000.f;             // 最後に被弾したサーバーの時刻\n"
     "	bool bDmgBuff = false;                    // 与ダメ +15%（リペアビームで繋がれている）\n"
     "	// この回りに集める効果（毎回り戻す）\n"
     "	bool bStunTick = false, bDmgBuffTick = false, bSpeedBuffTick = false;\n"
     "	float SlowKTick = 1.f;\n"
     "};\n"),
    ("	// ---- 🔴 段 3: 主射撃 ----\n",
     "	// ---- 🔴 段 4: スキル ----\n"
     "	FXGearCCSkillState Sk;            // サーバーの側の状態（配らない）\n"
     "	UPROPERTY(Replicated) uint8 StatusBits = 0;                      // 全員（見え）: 1 麻痺 / 2 減速 / 4 封印\n"
     "	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> BeamAlly;          // 全員（帯の見え）: リペアビームの相手\n"
     "	UPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> BeamFoe;           // 全員（帯の見え）: スタンビームの相手\n"
     "	UPROPERTY(Replicated) FXGearCCNetSkill NetSkill;                 // 🔴 持ち主だけ: EN・奥の手・再使用\n"
     "	// ---- 🔴 段 3: 主射撃 ----\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	DOREPLIFETIME(AXGearCCPawn, HP);\n",
     "	DOREPLIFETIME(AXGearCCPawn, HP);\n	DOREPLIFETIME(AXGearCCPawn, StatusBits);\n	DOREPLIFETIME(AXGearCCPawn, BeamAlly);\n	DOREPLIFETIME(AXGearCCPawn, BeamFoe);\n"
     "	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetSkill, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）\n"),
    ("		N.FirePitch = int16(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000));\n",
     "		N.FirePitch = int16(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000));\n"
     "		N.Bits |= (In.bSkillQ ? 32 : 0) | (In.bSkillE ? 64 : 0) | (In.bSkillF ? 128 : 0);\n"
     "		N.Bits2 = (In.bSkillAlt ? 1 : 0);\n"),
    ("		In.FirePitchDeg = float(FMath::Clamp(int32(N.FirePitch), -9000, 9000)) / 100.f;\n",
     "		In.FirePitchDeg = float(FMath::Clamp(int32(N.FirePitch), -9000, 9000)) / 100.f;\n"
     "		In.bSkillQ = (N.Bits & 32) != 0;\n		In.bSkillE = (N.Bits & 64) != 0;\n		In.bSkillF = (N.Bits & 128) != 0;\n		In.bSkillAlt = (N.Bits2 & 1) != 0;\n"),
    ("	NetState.Flags = NetOwn.Flags;\n", "	NetState.Flags = NetOwn.Flags;\n	NetState.Flags2 = NetOwn.Flags2;\n	NetState.SpeedPct = NetOwn.SpeedPct;\n"),
    ("		NetOwn.Flags = NetState.Flags;\n", "		NetOwn.Flags = NetState.Flags;\n		NetOwn.Flags2 = NetState.Flags2;\n		NetOwn.SpeedPct = NetState.SpeedPct;\n"),
    ("| (Move->bWedgeSlide ? 32 : 0) | (Move->bFrozen ? 64 : 0);\n",
     "| (Move->bWedgeSlide ? 32 : 0) | (Move->bFrozen ? 64 : 0) | (Move->bStun ? 128 : 0);\n"
     "		NetState.Flags2 = (Move->bNoBoost ? 1 : 0);\n"
     "		NetState.SpeedPct = uint8(FMath::Clamp(FMath::RoundToInt(Move->SpeedK * 100.f), 0, 255));\n"),
    ("	Move->bFire = bWant && !bDead;\n",
     "	Move->bFire = bWant && !bDead;\n"
     "	// 🔴 段 4: スキルの入力（Q・E・F・右クリック）。押している間 = 真（立ち上がりはサーバーが入力の列で見る）\n"
     "	Move->bSkillQ = PC->IsInputKeyDown(EKeys::Q);\n"
     "	Move->bSkillE = PC->IsInputKeyDown(EKeys::E);\n"
     "	Move->bSkillF = PC->IsInputKeyDown(EKeys::F);\n"
     "	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n"),
])

# ══════ 試合の状態: 区画 ══════
fix(os.path.join(X, "XGearCCGameState.h"), [
    ("#include \"GameFramework/PlayerController.h\"\n", "#include \"GameFramework/PlayerController.h\"\n#include \"XGearCCNet.h\"\n"),
    ("	UPROPERTY(Replicated) float BridgeFallTime = -1.f;",
     "	UPROPERTY(Replicated) TArray<FXGearCCField> Fields;    // 🔴 段 4: 区画（床に出る範囲の技 = 全員に見える）\n	UPROPERTY(Replicated) float BridgeFallTime = -1.f;"),
])
fix(os.path.join(X, "XGearCCGameState.cpp"), [
    ("	DOREPLIFETIME(AXGearCCGameState, BridgeFallTime);\n", "	DOREPLIFETIME(AXGearCCGameState, BridgeFallTime);\n	DOREPLIFETIME(AXGearCCGameState, Fields);\n"),
])

# ══════ 規則 ══════
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickBases(float Dt);\n",
     "	void TickBases(float Dt);\n"
     "	// ---- スキル（XGearCCSkills.cpp）----\n"
     "	void TickSkills(float Dt);\n"
     "	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan);\n"
     "	AXGearCCPawn* PickByAim(AXGearCCPawn* P, bool bAlly, float ConeDeg, float RangeM, bool bFallbackLowHp) const;\n"
     "	float Heal(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From);\n"
     "	TArray<TWeakObjectPtr<AXGearCCPawn>> FieldOwners;   // GS->Fields と同じ並び（回復の奥の手のたまりの持ち主）\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	TickBases(Dt);\n", "	TickBases(Dt);\n	TickSkills(Dt);\n"),
    ("	const float Dealt = FMath::Min(Amount, Target->HP);\n",
     "	if (From && From->Sk.bDmgBuff) { Amount *= Skill::RepairDamageK; }   // 🔴 段 4: リペアビームで繋がれている = 与ダメ +15%\n"
     "	const float Dealt = FMath::Min(Amount, Target->HP);\n"
     "	Target->Sk.LastHurtTime = Now();\n"
     "	if (From) { From->Sk.UltAcc += Dealt / Skill::UltPerAmount; }   // 与ダメ 40 ごとに奥の手 +1\n"),
    ("	GS->BridgeFallTime = -1.f;\n	PreEndTime = Now() + GXGearCCPreSec;\n", "	GS->BridgeFallTime = -1.f;\n	GS->Fields.Reset();\n	FieldOwners.Reset();\n	PreEndTime = Now() + GXGearCCPreSec;\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 4 && InPlay())\n"
     "	{\n"
     "		// 台本 4（スキル 波 1 = サポート）: コアの内部に A のアサルト（A0）・A のサポート（S）・B の 1 機（B0）を置き、S の入力を台本で入れる。\n"
     "		//   3 秒 = 置く・A0 の HP を 300 に / 4〜7 秒 = S が Q を押す（リペアビーム）/ 10 秒〜 = S が B0 を狙って E を押し続ける（スタンビーム）/ 20 秒 = S の奥の手を満にして F\n"
     "		TArray<AXGearCCPawn*> A, B;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { (P->Team == 0 ? A : B).Add(P); } }\n"
     "		AXGearCCPawn* S = nullptr;\n"
     "		AXGearCCPawn* A0 = nullptr;\n"
     "		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 2 && !S) { S = P; } else if (!A0) { A0 = P; } }\n"
     "		if (!S || !A0 || B.Num() < 1 || !S->Move) { return; }\n"
     "		AXGearCCPawn* B0 = B[0];\n"
     "		const float T = GS->Elapsed();\n"
     "		float ZF = 0.f;\n"
     "		const bool bLevel = S->InteriorFloorZM(ZF);\n"
     "		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };\n"
     "		auto AimAt = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - S->GetActorLocation()).Rotation(); S->Move->FireYawDeg = R.Yaw; S->Move->FirePitchDeg = R.Pitch; };\n"
     "		auto Mark = [&](const TCHAR* What) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ A0 の HP %.1f・S の EN %.1f・奥の手 %.1f・B0 の麻痺 %d・速さの倍率 %.2f\"), T, TestStep, What, A0->HP, S->Sk.EN, S->Sk.Ult, B0->Move->bStun ? 1 : 0, B0->Move->SpeedK); ++TestStep; };\n"
     "		if (TestStep == 0 && T >= 3.f) { Put(A0, 8.f, 0.f, 0.f); Put(S, 8.f, 10.f, 0.f); Put(B0, -8.f, 10.f, 0.f); A0->HP = 300.f; S->Sk.LastHurtTime = Now(); Mark(TEXT(\"置いた・A0 の HP を 300 に\")); }\n"
     "		else if (TestStep == 1 && T >= 4.f) { Mark(TEXT(\"S が Q を押す（リペアビーム）\")); }\n"
     "		else if (TestStep == 2 && T >= 6.f) { Mark(TEXT(\"2 秒 当てた所\")); }\n"
     "		else if (TestStep == 3 && T >= 7.f) { Mark(TEXT(\"S が Q を離す\")); }\n"
     "		else if (TestStep == 4 && T >= 10.f) { Mark(TEXT(\"S が B0 を狙って E を押す（スタンビーム）\")); }\n"
     "		else if (TestStep == 5 && T >= 10.5f) { Mark(TEXT(\"0.5 秒 当てた所（減速だけ）\")); }\n"
     "		else if (TestStep == 6 && T >= 11.5f) { Mark(TEXT(\"1.5 秒 当てた所（麻痺の途中）\")); }\n"
     "		else if (TestStep == 7 && T >= 13.f) { Mark(TEXT(\"3 秒 当てた所（麻痺は切れている・免疫）\")); }\n"
     "		else if (TestStep == 8 && T >= 16.f) { Mark(TEXT(\"S が E を離した後\")); }\n"
     "		else if (TestStep == 9 && T >= 20.f) { S->Sk.Ult = 100.f; A0->HP = 300.f; S->Sk.LastHurtTime = Now(); Mark(TEXT(\"奥の手を満にして F（リカバリーフィールド）・A0 の HP を 300 に\")); }\n"
     "		else if (TestStep == 10 && T >= 22.f) { Mark(TEXT(\"区画の 2 秒後\")); }\n"
     "		else if (TestStep == 11 && T >= 30.f) { Mark(TEXT(\"台本の終わり\")); }\n"
     "		// 入力（刻みが読む欄へ直に = 置いてあるだけの機体は Local の役）\n"
     "		S->Move->bSkillQ = (T >= 4.f && T < 7.f);\n"
     "		S->Move->bSkillE = (T >= 10.f && T < 15.f);\n"
     "		S->Move->bSkillF = (T >= 20.f && T < 20.5f);\n"
     "		if (T >= 4.f && T < 7.f) { AimAt(A0); }\n"
     "		if (T >= 10.f && T < 15.f) { AimAt(B0); }\n"
     "		return;\n"
     "	}\n"),
])

# ══════ 見え: 帯と区画の輪 ══════
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("#include \"XGearCCCfg.h\"\n", "#include \"XGearCCCfg.h\"\n#include \"XGearCCGameState.h\"\n"),
    ("	// ---- 描く（1 枚の手続きメッシュ）----\n	if (Tracers.Num() == 0 && Flashes.Num() == 0)\n	{\n",
     "	// 🔴 段 4: 帯（ビーム）と区画が在る間は描く\n"
     "	bool bSkillGeom = false;\n"
     "	const AXGearCCGameState* GSv = AXGearCCGameState::Get(W);\n"
     "	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }\n"
     "	for (AActor* E : TeamActors[0]) { const AXGearCCPawn* P = Cast<AXGearCCPawn>(E); if (P && (P->BeamAlly || P->BeamFoe)) { bSkillGeom = true; } }\n"
     "	for (AActor* E : TeamActors[1]) { const AXGearCCPawn* P = Cast<AXGearCCPawn>(E); if (P && (P->BeamAlly || P->BeamFoe)) { bSkillGeom = true; } }\n"
     "	// ---- 描く（1 枚の手続きメッシュ）----\n	if (Tracers.Num() == 0 && Flashes.Num() == 0 && !bSkillGeom)\n	{\n"),
    ("	Mesh->CreateMeshSection_LinearColor(0, V, Tri, Nrm, UV, Col, Tan, false);\n",
     "	// 🔴 段 4: 帯。リペア = 緑の弧（出し手と相手の間を上へふくらむ弧でつなぐ = docs/88 S6）/ スタン = 琥珀の直線\n"
     "	if (bSkillGeom)\n"
     "	{\n"
     "		const float Tm = W->GetTimeSeconds();\n"
     "		for (int32 Tmi = 0; Tmi < 2; ++Tmi)\n"
     "		{\n"
     "			for (AActor* E : TeamActors[Tmi])\n"
     "			{\n"
     "				const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);\n"
     "				if (!P || P->bDead) { continue; }\n"
     "				if (const AXGearCCPawn* A = P->BeamAlly)\n"
     "				{\n"
     "					const FVector P0 = P->GetActorLocation() + FVector(0.f, 0.f, 60.f), P2 = A->GetActorLocation() + FVector(0.f, 0.f, 60.f);\n"
     "					const FVector P1 = (P0 + P2) * 0.5f + FVector(0.f, 0.f, 0.18f * float(FVector::Dist(P0, P2)));\n"
     "					const FLinearColor G = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * (9.f + 3.f * FMath::Sin(Tm * 9.f));\n"
     "					FVector Prev = P0;\n"
     "					for (int32 k = 1; k <= 12; ++k)\n"
     "					{\n"
     "						const float U = float(k) / 12.f;\n"
     "						const FVector Cur = FMath::Lerp(FMath::Lerp(P0, P1, U), FMath::Lerp(P1, P2, U), U);\n"
     "						const FVector Side = FVector::CrossProduct((Cur - Prev).GetSafeNormal(), (CamP - Cur).GetSafeNormal()).GetSafeNormal() * 14.f;\n"
     "						Quad(Prev, Cur, Side, G, G);\n"
     "						Prev = Cur;\n"
     "					}\n"
     "				}\n"
     "				if (const AXGearCCPawn* F = P->BeamFoe)\n"
     "				{\n"
     "					const FVector P0 = P->GetActorLocation() + FVector(0.f, 0.f, 60.f), P2 = F->GetActorLocation() + FVector(0.f, 0.f, 60.f);\n"
     "					const bool bStunned = (F->StatusBits & 1) != 0;\n"
     "					const FLinearColor Am = FLinearColor(1.f, 0.72f, 0.25f, 1.f) * (bStunned ? 16.f : 8.f);\n"
     "					const FVector Side = FVector::CrossProduct((P2 - P0).GetSafeNormal(), (CamP - P2).GetSafeNormal()).GetSafeNormal() * (bStunned ? 12.f : 7.f);\n"
     "					Quad(P0, P2, Side, Am, Am);\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "		// 区画 = 床の輪（回復 = 緑）。面を塗らない = 線だけ（軽さ）\n"
     "		if (GSv)\n"
     "		{\n"
     "			for (const FXGearCCField& Fd : GSv->Fields)\n"
     "			{\n"
     "				const FLinearColor C = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * 5.f;\n"
     "				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 80.f);\n"
     "				FVector Prev = Ct + FVector(Fd.R * 100.f, 0.f, 0.f);\n"
     "				for (int32 k = 1; k <= 48; ++k)\n"
     "				{\n"
     "					const float A = 6.2831853f * float(k) / 48.f;\n"
     "					const FVector Cur = Ct + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * (Fd.R * 100.f);\n"
     "					Quad(Prev, Cur, FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 18.f, C, C);\n"
     "					Prev = Cur;\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	Mesh->CreateMeshSection_LinearColor(0, V, Tri, Nrm, UV, Col, Tan, false);\n"),
])

# ══════ HUD: EN・奥の手・状態 ══════
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("			// 🔴 仮のチームの印（docs/89 §6）",
     "			// 🔴 段 4: 持ち主の計器（EN・奥の手）と自分の状態。形は段 6 で作り直す\n"
     "			if (!Me->bDead)\n"
     "			{\n"
     "				Mid(0.955f, FString::Printf(TEXT(\"EN %d   奥の手 %d%%%s\"), int32(Me->NetSkill.EN), int32(Me->NetSkill.Ult), Me->NetSkill.Ult >= 100 ? TEXT(\"（F）\") : TEXT(\"\")),\n"
     "				    Me->NetSkill.Ult >= 100 ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(0.8f, 0.9f, 1.f));\n"
     "				if (Me->StatusBits != 0)\n"
     "				{\n"
     "					Mid(0.60f, FString::Printf(TEXT(\"%s%s%s\"), (Me->StatusBits & 1) ? TEXT(\"麻痺 \") : TEXT(\"\"), (Me->StatusBits & 2) ? TEXT(\"減速 \") : TEXT(\"\"), (Me->StatusBits & 4) ? TEXT(\"封印\") : TEXT(\"\")),\n"
     "					    FLinearColor(1.f, 0.72f, 0.25f));\n"
     "				}\n"
     "			}\n"
     "			// 🔴 仮のチームの印（docs/89 §6）"),
])

# ══════ 台帳 ══════
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
RATE = "変わったとき（エンジンの上限 120 /s）"
for n, to, note in (("StatusBits", "全員", "状態の旗（見え）: 麻痺・減速・封印"), ("BeamAlly", "全員", "リペアビームの相手（帯の見え）"), ("BeamFoe", "全員", "スタンビームの相手（帯の見え）"),
                    ("NetSkill", "持ち主だけ（COND_OwnerOnly）", "EN・奥の手・回数・再使用の明ける時刻。🔴 敵に配らない（N-10）")):
    k = "AXGearCCPawn::" + n
    if k not in have:
        reg["replicated"].append({"name": k, "to": to, "rate": RATE, "note": note})
if "AXGearCCGameState::Fields" not in have:
    reg["replicated"].append({"name": "AXGearCCGameState::Fields", "to": "全員", "rate": "変わったとき・上限 10 /s", "note": "区画（床に出る範囲の技）= 位置・半径・終わる時刻・種類・チーム"})
reg["team_only"] = sorted(set(reg["team_only"]) | {"NetSkill"})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "スキル" not in r["checks"]:
        r["checks"] += " ｜ スキルのビット（Q・E・F・右クリック）は入力に乗る。発動の可否（EN・奥の手・封印・麻痺・撃破・動けない・射程・見通し）は全部サーバー（XGearCCSkills.cpp）"
names = {e["name"] for e in reg["server_only_writes"]}
SRV = ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCCombat\\.cpp", "XGearCCSkills\\.cpp"]
for e in reg["server_only_writes"]:
    if "XGearCCSkills\\.cpp" not in e["allow_files"] and e["name"] in ("HP", "撃破（bDead）", "HP の上限（MaxHP）", "動けない（bFrozen）", "試合の状態（GameState の欄）"):
        e["allow_files"].append("XGearCCSkills\\.cpp")
if "麻痺・速さの倍率（運動の状態）" not in names:
    reg["server_only_writes"].append({"name": "麻痺・速さの倍率（運動の状態）", "pattern": "(->|\\.)(bStun|bNoBoost|SpeedK)\\s*=[^=]", "allow_files": SRV + ["XGearCCMovement\\.cpp"]})
    reg["server_only_writes"].append({"name": "状態の旗・帯の相手（機体の複製）", "pattern": "(->|\\.)(StatusBits|BeamAlly|BeamFoe)\\s*=[^=]", "allow_files": SRV})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p40")
