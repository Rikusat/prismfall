# -*- coding: utf-8 -*-
"""段 4 波 2 その 1: ディフェンダー Q ★ 結晶の壁（アクタ = XGearCCWall.h/.cpp）+ 特性 守りの構え + 台本 6。
   - 入力: Q を押している間 = 下見（手元だけ）・右クリックの押した瞬間 = 向きを 90° 回す・Q を離した瞬間 = 置く（刻みが留めた SkillEdge の 16・向きは留めた SkAim*）
   - 置き場 = AXGearCCWall::FindPlace（8〜35 m・床の無い節 / 段の違う節 / 動く物の上の節は生えない）
   - 固まる = 置いて 1.0 秒後（前触れ 0.4 + 生える 0.6）・崩れる = 固まって 8 秒後・2 回分（1 回 12 秒）
   - 弾: サーバーの弾の線が節の箱に当たる → 敵の弾だけ節を削る（味方の弾は止まるが削らない = 推し）。節の HP = 1 枚 1,200（推し）
   - 特性: 自チームが持つコアの内部に居る間、受けるダメージ −15%"""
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


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		constexpr float SelfRepairWaitSec = 5.f, SelfRepairHps = 25.f;\n",
     "		constexpr float SelfRepairWaitSec = 5.f, SelfRepairHps = 25.f;\n"
     "		// ディフェンダー\n"
     "		constexpr float WallNodeWM = 2.8f, WallThickM = 1.2f, WallHeightM = 5.f;   // 節 1 枚（5 枚で幅 14 m）\n"
     "		constexpr float WallNodeHP = 1200.f;                                       // 🔴 推し = 1 枚ずつ 1,200（全体で 1,200 だと主射撃 1 人で 1 枚 0.9 秒）\n"
     "		constexpr float WallRangeMinM = 8.f, WallRangeMaxM = 35.f;\n"
     "		constexpr float WallWindupSec = 0.4f, WallGrowSec = 0.6f, WallLifeSec = 8.f;\n"
     "		constexpr int32 WallChargeN = 2;\n"
     "		constexpr float WallRechargeSec = 12.f;\n"
     "		constexpr float GuardDamageK = 0.85f;                                      // 守りの構え: 自チームのコアの内部で受けるダメージ\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	bool bStunArmed = false;",
     "	int32 WallCharges = 2;                    // ディフェンダー: 壁の残り回数\n"
     "	float WallRechargeT = 0.f;\n"
     "	bool bWallVertical = false;               // 下見の向き（右クリックで 90° 回す）\n"
     "	bool bStunArmed = false;"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n",
     "	void TickSupport(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	void TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	int32 WallsPlaced = 0;       // 証人（台本）\n"
     "	int64 WallHits = 0;\n"
     "	float WallDamage = 0.f;\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）\n",
     "	if (!CanHarm(From, Target)) { return 0.f; }   // 🔴 敵対の効果の口（スキルの状態の付与も同じ関数を通る）\n"
     "	if (Target->RoleIdx == 1 && int32(GS->CoreOwner) == Target->Team && InCore(Target)) { Amount *= Skill::GuardDamageK; }   // 🔴 段 4 波 2: 守りの構え\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 6 && InPlay())\n"
     "	{\n"
     "		// 台本 6（スキル 波 2 = ディフェンダーの壁）: コアの内部に A のディフェンダー（D）と B の 1 機（B0）を 30 m 離して置く。\n"
     "		//   4.0〜4.5 秒 = D が B0 の向き・下向き 4° で Q（下見）→ 離して置く / 6〜13 秒 = B0 が D を撃ち続ける（壁が止める → 節が割れた後は D に当たる）\n"
     "		//   20.0〜20.5 秒 = 2 枚目 / 22〜32 秒 = B0 が D へ向かって走る（壁で止まる → 崩れた後に進む）\n"
     "		TArray<AXGearCCPawn*> A, B;\n"
     "		AXGearCCPawn* Human = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }\n"
     "		AXGearCCPawn* D = nullptr;\n"
     "		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 1) { D = P; break; } }\n"
     "		if (!D || B.Num() < 1 || !D->Move) { return; }\n"
     "		AXGearCCPawn* B0 = B[0];\n"
     "		const float T = GS->Elapsed();\n"
     "		float ZF = 0.f;\n"
     "		const bool bLevel = D->InteriorFloorZM(ZF);\n"
     "		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };\n"
     "		auto Mark = [&](const TCHAR* What)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ D の HP %.1f・壁の残り %d・置いた壁 %d・壁に当たった弾 %lld（削った %.0f）・B0 と D の間隔 %.1f m・B0 の速さ %.1f\"), T, TestStep, What,\n"
     "			       D->HP, D->Sk.WallCharges, WallsPlaced, WallHits, WallDamage, float(FVector::Dist2D(B0->GetActorLocation(), D->GetActorLocation())) / 100.f, B0->Move ? B0->Move->FwdSpeedMps : 0.f);\n"
     "			++TestStep;\n"
     "		};\n"
     "		auto PutAll = [&]() { Put(D, 14.f, 0.f, 180.f); Put(B0, -16.f, 0.f, 0.f); if (Human) { Put(Human, 26.f, 7.f, 180.f); } B0->SetDrive(0.f, 0.f, true); };\n"
     "		auto AimD = [&]() { const FRotator R = (B0->GetActorLocation() - D->GetActorLocation()).Rotation(); D->Move->FireYawDeg = R.Yaw; D->Move->FirePitchDeg = -4.f; };\n"
     "		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT(\"置いた\")); }\n"
     "		else if (TestStep == 1 && T >= 4.6f) { Mark(TEXT(\"D が Q を 0.5 秒 押して離した後\")); }\n"
     "		else if (TestStep == 2 && T >= 5.9f) { Mark(TEXT(\"固まった後・B0 が撃ち始める前\")); }\n"
     "		else if (TestStep == 3 && T >= 8.f) { Mark(TEXT(\"B0 が 2 秒 撃った所（壁が止めている = D の HP は満）\")); }\n"
     "		else if (TestStep == 4 && T >= 13.f) { Mark(TEXT(\"B0 が 7 秒 撃った所（節が割れた後は D に当たる）\")); }\n"
     "		else if (TestStep == 5 && T >= 17.f) { PutAll(); Mark(TEXT(\"壁が崩れた後・12 秒で 1 回分 戻る\")); }\n"
     "		else if (TestStep == 6 && T >= 21.7f) { Mark(TEXT(\"2 枚目が固まった後・B0 が走り始める前\")); }\n"
     "		else if (TestStep == 7 && T >= 27.f) { Mark(TEXT(\"B0 が 5 秒 D へ向かって走った所（壁で止まる）\")); }\n"
     "		else if (TestStep == 8 && T >= 33.f) { Mark(TEXT(\"壁が崩れた後に 3 秒（B0 は進む）\")); B0->SetDrive(0.f, 0.f, true); }\n"
     "		else if (TestStep == 9 && T >= 34.f) { Mark(TEXT(\"台本の終わり\")); }\n"
     "		D->Move->bSkillQ = (T >= 4.f && T < 4.5f) || (T >= 20.f && T < 20.5f);\n"
     "		if (T >= 3.9f && T < 21.f) { AimD(); }\n"
     "		// B0 の射撃（6〜13 秒）: D を狙う\n"
     "		if (B0->Move)\n"
     "		{\n"
     "			B0->Move->bFire = (T >= 6.f && T < 13.f);\n"
     "			const FRotator Rb = (D->GetActorLocation() - B0->GetActorLocation()).Rotation();\n"
     "			B0->Move->FireYawDeg = Rb.Yaw; B0->Move->FirePitchDeg = Rb.Pitch;\n"
     "		}\n"
     "		if (T >= 22.f && T < 33.f && TestStep >= 7) { B0->SetDrive(1.f, 0.f, false); }\n"
     "		else if (T >= 22.f && T < 33.f) { B0->SetDrive(1.f, 0.f, false); }\n"
     "		return;\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("#include \"XGearCCTuning.h\"\n", "#include \"XGearCCTuning.h\"\n#include \"XGearCCWall.h\"\n"),
    ("void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)\n",
     "void UXGearCCRules::TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	const float T = MatchT();\n"
     "	// 回数（2 回分・1 回 12 秒）\n"
     "	if (K.WallCharges < Skill::WallChargeN)\n"
     "	{\n"
     "		K.WallRechargeT += Dt;\n"
     "		if (K.WallRechargeT >= Skill::WallRechargeSec) { ++K.WallCharges; K.WallRechargeT = (K.WallCharges < Skill::WallChargeN) ? (K.WallRechargeT - Skill::WallRechargeSec) : 0.f; }\n"
     "	}\n"
     "	// ---- Q ★ 結晶の壁: 押した = 下見の始め（向きを横に戻す）・下見の間の右クリック = 90° 回す・離した = 置く ----\n"
     "	if ((Edge & 1) != 0) { K.bWallVertical = false; }\n"
     "	if (P->Move->bSkillQ && (Edge & 8) != 0) { K.bWallVertical = !K.bWallVertical; }\n"
     "	if (bCan && (Edge & 16) != 0)\n"
     "	{\n"
     "		FVector C = FVector::ZeroVector;\n"
     "		float Yaw = 0.f;\n"
     "		uint8 Mask = 0;\n"
     "		if (K.WallCharges <= 0)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（回数が無い）\"), T, *P->GetName());\n"
     "		}\n"
     "		else if (!AXGearCCWall::FindPlace(W, P, P->Move->SkAimYawDeg, P->Move->SkAimPitchDeg, K.bWallVertical, C, Yaw, Mask))\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（床が無い・動く物の上）\"), T, *P->GetName());\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			FActorSpawnParameters SP;\n"
     "			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
     "			if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), C, FRotator(0.f, Yaw, 0.f), SP))\n"
     "			{\n"
     "				const float Solid = Now() + Skill::WallWindupSec + Skill::WallGrowSec;\n"
     "				Wl->ServerInit(P->Team, Solid, Solid + Skill::WallLifeSec, Mask);\n"
     "				--K.WallCharges;\n"
     "				++WallsPlaced;\n"
     "				int32 Nn = 0;\n"
     "				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { Nn += (Mask >> i) & 1; }\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の壁 %s → 置いた（%s・節 %d 枚・機体から %.1f m・固まる t=%.2f・崩れる t=%.2f・残り %d 回）\"), T, *P->GetName(),\n"
     "				       K.bWallVertical ? TEXT(\"縦\") : TEXT(\"横\"), Nn, float(FVector::Dist2D(C, P->GetActorLocation())) / 100.f, T + Skill::WallWindupSec + Skill::WallGrowSec,\n"
     "				       T + Skill::WallWindupSec + Skill::WallGrowSec + Skill::WallLifeSec, K.WallCharges);\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)\n"),
    ("		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 2) { TickSupport(P, Dt, bCan, Edge); }\n",
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 2) { TickSupport(P, Dt, bCan, Edge); }\n"
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); }\n"),
    ("		P->NetSkill.Ult = uint8(FMath::FloorToInt(FMath::Clamp(K.Ult, 0.f, 100.f)));\n",
     "		P->NetSkill.Ult = uint8(FMath::FloorToInt(FMath::Clamp(K.Ult, 0.f, 100.f)));\n"
     "		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("#include \"XGearCCTuning.h\"\n", "#include \"XGearCCTuning.h\"\n#include \"XGearCCWall.h\"\n"),
    ("			SplashAt(Hit.ImpactPoint, Pr, T);\n",
     "			if (AXGearCCWall* Wl = Cast<AXGearCCWall>(Hit.GetActor()))\n"
     "			{\n"
     "				// 🔴 段 4 波 2: 結晶の壁の節（敵の弾だけ削る・味方の弾は止まるだけ）\n"
     "				bool bBroke = false;\n"
     "				const float Dw = Wl->DamageNode(Hit.GetComponent(), Wp.Damage, Pr.Team, bBroke);\n"
     "				if (Dw > 0.f) { ++WallHits; WallDamage += Dw; }\n"
     "				if (bBroke) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の壁の節が割れた（残りの節のビット %d）\"), MatchT(), int32(Wl->Mask)); }\n"
     "			}\n"
     "			SplashAt(Hit.ImpactPoint, Pr, T);\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("		if (Now >= EndTime || (bMaskDecided && Mask == 0)) { Destroy(); return; }\n",
     "		if (Now >= EndTime || (bMaskDecided && Mask == 0))\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の壁が崩れた（%s）\"), GS ? GS->Elapsed() : 0.f, (Now >= EndTime) ? TEXT(\"時間\") : TEXT(\"節が全部割れた\"));\n"
     "			Destroy();\n"
     "			return;\n"
     "		}\n"),
])

# ---- 台帳・許可表 ----
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
for n, note in (("SolidTime", "壁が固まるサーバーの時刻"), ("EndTime", "壁が崩れるサーバーの時刻"), ("Mask", "節の生死 5 ビット"), ("Hp8", "節の HP の段（見え）"), ("Team", "置いた側")):
    k = "AXGearCCWall::" + n
    if k not in have:
        reg["replicated"].append({"name": k, "to": "全員", "rate": "変わったとき・上限 10 /s", "note": "結晶の壁（docs/89 §4.2）: " + note})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
fix("tools/xgear_cc_guard.py", [
    ("CC_CLASSES = {\"XGearCCGameMode\", \"XGearCCPawn\",", "CC_CLASSES = {\"XGearCCWall\", \"XGearCCGameMode\", \"XGearCCPawn\","),
])
print("ok p59")
