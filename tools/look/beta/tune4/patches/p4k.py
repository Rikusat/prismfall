# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: 網の監査 round f の直し（tools/look/cc_final/net_audit_tune4_f.md）。1 回だけ当てる台本
#   D-1 分身を割った知らせ = PopDecoy で数え、割った本人から分身へ見通しが在るか本人のチームの印が付いている時だけ（見送った数の計器）
#   D-2 状態の札はビット 1・2 だけで読む（ビット 4 = ドローンの接近は札に出さない）
#   D-3 透明の音を敵に聞かせる距離・大きさ = チートの口 + コードで上限（15 m・−12 dB）
#   L-1 敵のドローンの音 = カメラからの見通しの内だけ / L-2 ビット 4 に戻りの幅 2 m / 計器: ビット 4 だけのフレーム・重い 1 フレームの名指し
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, rep, ins_after, ins_before, sub_line, del_line

# ---- D-1: 数える所を Rules の ApplyDamage から Skills の PopDecoy へ ----
n = "XGearCCRules.cpp"
s = load(n)
s = del_line(s, "if (From && XGearCCCfg::RoleMisfire() && Now() >= From->MisfireNextT) { ++From->MisfireN;")
save(n, s)

n = "XGearCCSkills.cpp"
s = load(n)
s = ins_after(s, "if (By) { MarkFor(Decoy->Team, By, Skill::CloneMarkSec); }   // 撃った敵に 3 秒の印（分身の側のチームに見える）", [
    "// 🔴 docs/78 §5z-26（tune4 の 2 つ目の追記）+ 網の監査 f D-1: 分身を割った本人への知らせ（持ち主だけの NetSkill.MisfireSeq へ写す）= 割った本人から分身へ見通しが在った時か、",
    "//    本人のチームの印が付いた分身だけ（見ていれば元から読める事だけ = 爆風・ドローン・衛星攻撃で見えない所の分身を割っても知らせない）。割れ方は問わない（全部この関数を通る）",
    "if (By && !By->bIsDecoy && XGearCCCfg::RoleMisfire())",
    "{",
    "\tconst AXGearCCTeamState* Tb = TeamSt[FMath::Clamp(int32(By->Team), 0, 1)].Get();",
    "\tconst bool bLos = HasLos(GetWorld(), By, Decoy), bMark = Tb && Tb->IsMarked(Decoy, Now());",
    "\tstatic int32 NMfCount = 0, NMfCd = 0, NMfSkip = 0;",
    "\tif (!bLos && !bMark) { ++NMfSkip; }",
    "\telse if (Now() < By->MisfireNextT) { ++NMfCd; }",
    "\telse { ++By->MisfireN; By->MisfireNextT = Now() + XGearCCCfg::RoleMisfireCd(); ++NMfCount; }",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-NET] t=%.2f 分身を割った本人 %s: %s（見通し %d・印 %d）｜ 累計 知らせた %d・間隔の内 %d・見えない割れ方で見送った %d\"), MatchT(), *By->GetName(),",
    "\t       (!bLos && !bMark) ? TEXT(\"見送った\") : TEXT(\"数えた\"), bLos ? 1 : 0, bMark ? 1 : 0, NMfCount, NMfCd, NMfSkip);",
    "}",
])
# L-2: ビット 4 に戻りの幅（入 = 25 m 未満・切 = 27 m を越えた時）
s = sub_line(s, "FMath::Square(XGearCCCfg::DroneWarnM() * 100.f)) { Seen |= 4; }", "FMath::Square(XGearCCCfg::DroneWarnM() * 100.f)",
             "FMath::Square((XGearCCCfg::DroneWarnM() + (((P->NetSkill.SeenBits & 4) != 0) ? 2.f : 0.f)) * 100.f)")
s = sub_line(s, "{ Seen |= 4; } }   /* 🔴 docs/78 §5z-26: 4 = ドローンに狙われて近い（持ち主だけ）*/", "/* 🔴 docs/78 §5z-26: 4 = ドローンに狙われて近い（持ち主だけ）*/",
             "/* 🔴 docs/78 §5z-26: 4 = ドローンに狙われて近い（持ち主だけ・入 25 m 未満 / 切 27 m 越え = 監査 f L-2）*/")
save(n, s)

# ---- D-2: 状態の札はビット 1・2 だけ ----
n = "XGearCCHUDLook.cpp"
s = load(n)
s = sub_line(s, "if (!Me->bDead && ((Me->StatusBits & 15) != 0 || Me->NetSkill.SeenBits != 0))", "Me->NetSkill.SeenBits != 0", "(Me->NetSkill.SeenBits & 3) != 0")
s = sub_line(s, "if (Me->NetSkill.SeenBits != 0) { Rows.Add({", "if (Me->NetSkill.SeenBits != 0)", "if ((Me->NetSkill.SeenBits & 3) != 0)")
s = sub_line(s, "if (Me->NetSkill.SeenBits != 0) { Its.Add({ 4, -1.f }); }", "if (Me->NetSkill.SeenBits != 0)", "if ((Me->NetSkill.SeenBits & 3) != 0)")
s = ins_before(s, "if (!Me->bDead && ((Me->StatusBits & 15) != 0 || (Me->NetSkill.SeenBits & 3) != 0))", [
    "// 🔴 網の監査 f D-2（tune4 の 2 つ目の追記）: 札はビット 1（印）・2（ドローンが張り付いた）だけ = 4（ドローンに狙われて近い・docs/78 §5z-26）は音だけ（札の文と中身が合わない・Ric の判定 ④ の外）",
])
save(n, s)

# ---- D-3・L-1・計器 ----
n = "XGearCCSoundRole.cpp"
s = load(n)
s = rep(s, 'FAutoConsoleVariableRef CVarRoleCloakFoeDb(TEXT("xgear.CCRoleCloakFoeDb"), GXGearCCRoleCloakFoeDb, TEXT("CC docs/78 §5z-26: 透明の間の音を敵が聞く時の差 dB（既定 −12）"));',
        'FAutoConsoleVariableRef CVarRoleCloakFoeDb(TEXT("xgear.CCRoleCloakFoeDb"), GXGearCCRoleCloakFoeDb, TEXT("CC docs/78 §5z-26: 透明の間の音を敵が聞く時の差 dB（既定 −12・🔴 −12 より大きくできない = 網の監査 f D-3）"), ECVF_Cheat);')
s = rep(s, 'FAutoConsoleVariableRef CVarRoleCloakFoeM(TEXT("xgear.CCRoleCloakFoeM"), GXGearCCRoleCloakFoeM, TEXT("CC docs/78 §5z-26: 透明の間の音が敵に届く距離 m（既定 15・2 m の内は −12 dB のまま）"));',
        'FAutoConsoleVariableRef CVarRoleCloakFoeM(TEXT("xgear.CCRoleCloakFoeM"), GXGearCCRoleCloakFoeM, TEXT("CC docs/78 §5z-26: 透明の間の音が敵に届く距離 m（既定 15・🔴 15 より長くできない = 網の監査 f D-3）"), ECVF_Cheat);')
s = rep(s, "const float Kf = DistK(Pp, Lp, 2.f, FMath::Max(2.5f, GXGearCCRoleCloakFoeM)) * FMath::Pow(10.f, FMath::Min(0.f, GXGearCCRoleCloakFoeDb) / 20.f);",
        "const float Kf = DistK(Pp, Lp, 2.f, FMath::Clamp(GXGearCCRoleCloakFoeM, 2.5f, 15.f)) * FMath::Pow(10.f, FMath::Min(-12.f, GXGearCCRoleCloakFoeDb) / 20.f);   // 🔴 網の監査 f D-3: 上限をコードで固定（15 m・−12 dB）")
# L-1: 敵のドローン = カメラからの見通しの内だけ（打ち上げの瞬間に操る機体の位置を壁越しに出さない）
s = rep(s, """		AXGearCCDrone* Dn = *It;
		if (!IsValid(Dn) || !Dn->GetRootComponent()) { continue; }
		const FVector Dp = Dn->GetActorLocation();""", """		AXGearCCDrone* Dn = *It;
		if (!IsValid(Dn) || !Dn->GetRootComponent()) { continue; }
		const FVector Dp = Dn->GetActorLocation();
		if (Me && int32(Dn->Team) != int32(Me->Team) && !SeeFromCam(W, Dp, Me, Dn)) { ++GFoeDroneBlocked; continue; }   // 🔴 網の監査 f L-1: 敵のドローン = カメラからの見通しの内だけ（狙われた本人の知らせ = SeenBits 4 は壁越しのまま）""")
s = rep(s, "	bool IsServerW(const UWorld* W) { return W && W->GetNetMode() == NM_DedicatedServer; }", """	bool IsServerW(const UWorld* W) { return W && W->GetNetMode() == NM_DedicatedServer; }
	int32 GFoeDroneBlocked = 0, GBit4Only = 0, GSpawnFrame = 0, GHeavyLogged = 0;
	/** カメラから点へ、盤面の動かない物（WorldStatic）で塞がれていないか（網の監査 f L-1）*/
	bool SeeFromCam(UWorld* W, const FVector& P, const AActor* Ign1, const AActor* Ign2)
	{
		APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->PlayerCameraManager) { return true; }
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCRoleSee), false, Ign1);
		if (Ign2) { Q.AddIgnoredActor(Ign2); }
		return !W->LineTraceTestByObjectType(PC->PlayerCameraManager->GetCameraLocation(), P, Obj, Q);
	}""")
# 計器: 部品を作った数（重い 1 フレームの名指し）・ビット 4 だけのフレーム（D-2 の札の外）
s = rep(s, "		++GOneN[int32(R)];\n		if (XGearCCSound::LogOn())\n		{\n			UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-EV] t=%.3f 一発 %s（%s）",
        "		++GOneN[int32(R)];\n		++GSpawnFrame;\n		if (XGearCCSound::LogOn())\n		{\n			UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-EV] t=%.3f 一発 %s（%s）")
s = rep(s, "				F.AC = AC;\n				F.bSpawned = true;", "				F.AC = AC;\n				F.bSpawned = true;\n				++GSpawnFrame;")
s = rep(s, "		if ((Me->NetSkill.SeenBits & 4) != 0)\n		{", "		if ((Me->NetSkill.SeenBits & 4) != 0 && (Me->NetSkill.SeenBits & 3) == 0) { ++GBit4Only; }   // 網の監査 f D-2 の計器: 札に出ないビット 4 だけのフレーム\n		if ((Me->NetSkill.SeenBits & 4) != 0)\n		{")
s = rep(s, "	GPerfSum += Ms; GPerfMax = FMath::Max(GPerfMax, Ms); ++GPerfN;",
        "	GPerfSum += Ms; GPerfMax = FMath::Max(GPerfMax, Ms); ++GPerfN;\n"
        "	if (Ms > 0.5 && GHeavyLogged < 20) { ++GHeavyLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE-PERF] t=%.3f 重い 1 フレーム %.3f ms ｜ このフレームに作った音の部品 %d・ループの枠 %d・向きの部品 %d\"), Now, Ms, GSpawnFrame, GSlots.Num(), GFx.Num()); }\n"
        "	GSpawnFrame = 0;")
s = rep(s, "・ドームに入った %d（膜を掛けた %d）｜ 透明の音", "・ドームに入った %d（膜を掛けた %d）・見通しの外の敵のドローン %d フレーム・札に出ないビット 4 だけ %d フレーム ｜ 透明の音")
s = rep(s, "GMembEnter, GMembApplied, GFoeCloakPlayed", "GMembEnter, GMembApplied, GFoeDroneBlocked, GBit4Only, GFoeCloakPlayed")
save(n, s)
commit()
