# -*- coding: utf-8 -*-
"""完成フェーズ 段 3（tools/look/cc_final/s3_plan.md §1 の 6・7・8）:
   - 拠点の安全地帯（docs/89 §13.4-15）: 敵は入れない（運動の刻みの終わりで区画の縁へ押し戻す = 両側で同じ式・盤面の表から）・
     外からの弾は区画で消える・区画の中からは撃てない・自陣の区画で 200 HP/s 回復
   - 可動橋を配る（段 2 の A-6）: GameState の BridgeFallTime（倒れ始めたサーバーの時刻）→ 角 = 時刻の関数（サーバーもクライアントも同じ式）
   - 仮のチームの印（docs/89 §6）+ HP の棒: HUD が機体の頭上に菱形（相対色）と棒を描く。敵は見通しが在るときだけ（壁越しに位置を漏らさない）"""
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
    ("	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };\n",
     "	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };\n"
     "	// 🔴 段 3（docs/89 §13.4-15）: 拠点の安全地帯の半径 m（拠点の site から。出撃点 5 つ = 中心から 12〜18.4 m を包む）。運動の刻みが読む = 両側で同じ定数\n"
     "	constexpr float BaseZoneRM = 26.f;\n"
     "	constexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）\n"),
])

# ══════ 運動: 相手の拠点の区画に入れない ══════
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	bool bFrozen = false;          // 🔴 段 3: 動けない",
     "	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画（機体が盤面の表とチームから入れる = 設定・両側で同じ）。試合のときだけ効く\n"
     "	bool bZonesOn = false;\n"
     "	int32 NEnemyBase = 0;\n"
     "	FVector2D EnemyBaseCm[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };\n"
     "	float EnemyBaseRCm = 2600.f;\n"
     "	int32 ZoneHits = 0;            // 区画の縁で押し戻された刻み（累計・証人）\n"
     "	bool bFrozen = false;          // 🔴 段 3: 動けない"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("			bFallSupported = false;\n			bFallTipping = false;\n		}\n	}\n	Velocity.Z = 0.f;\n}\n",
     "			bFallSupported = false;\n			bFallTipping = false;\n		}\n	}\n"
     "	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し、内向きの速度を消す（サーバーも予測も同じ式）\n"
     "	if (bZonesOn)\n"
     "	{\n"
     "		for (int32 Zi = 0; Zi < NEnemyBase && Zi < 2; ++Zi)\n"
     "		{\n"
     "			const FVector L = UpdatedComponent->GetComponentLocation();\n"
     "			const FVector2D D(L.X - EnemyBaseCm[Zi].X, L.Y - EnemyBaseCm[Zi].Y);\n"
     "			const float Dist = D.Size();\n"
     "			if (Dist < EnemyBaseRCm && Dist > 1.f)\n"
     "			{\n"
     "				const FVector2D N = D / Dist;\n"
     "				UpdatedComponent->SetWorldLocation(FVector(EnemyBaseCm[Zi].X + N.X * EnemyBaseRCm, EnemyBaseCm[Zi].Y + N.Y * EnemyBaseRCm, L.Z), false, nullptr, ETeleportType::TeleportPhysics);\n"
     "				const float Vn = Velocity.X * N.X + Velocity.Y * N.Y;\n"
     "				if (Vn < 0.f) { Velocity.X -= N.X * Vn; Velocity.Y -= N.Y * Vn; }\n"
     "				++ZoneHits;\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	Velocity.Z = 0.f;\n}\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）\n",
     "	float FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）\n	int32 ZonesTeam = -99;            // 運動へ相手の拠点の区画を入れたときのチーム（変わったら入れ直す）\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);\n",
     "	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる\n"
     "	if (Move)\n"
     "	{\n"
     "		Move->bZonesOn = (MaxHP > 0.f);\n"
     "		if (Move->bZonesOn && ZonesTeam != Team)\n"
     "		{\n"
     "			ZonesTeam = Team;\n"
     "			Move->NEnemyBase = 0;\n"
     "			Move->EnemyBaseRCm = BaseZoneRM * M2Cm;\n"
     "			if (const UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld()))\n"
     "			{\n"
     "				for (const FXGearCCSite& S : Bz->Sites)\n"
     "				{\n"
     "					if (S.Kind == TEXT(\"base\") && S.Team >= 0 && S.Team != Team && Move->NEnemyBase < 2)\n"
     "					{\n"
     "						const FVector Wp = UXGearCCBoard::MapToWorld(S.P);\n"
     "						Move->EnemyBaseCm[Move->NEnemyBase++] = FVector2D(Wp.X, Wp.Y);\n"
     "					}\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);\n"),
])

# ══════ 規則: 拠点（弾・回復）と橋 ══════
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void AdoptLateJoiners();\n", "	void AdoptLateJoiners();\n	void TickBases(float Dt);\n	FVector2D BaseXY[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };\n	bool bBase[2] = { false, false };\n	bool InBase(int32 Team, const FVector2D& MapXY) const { return Team >= 0 && Team < 2 && bBase[Team] && FVector2D::Distance(MapXY, BaseXY[Team]) <= 26.f; }\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"sub\") && SubXY.Num() < 2) { SubXY.Add(S.P); } }\n",
     "		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"sub\") && SubXY.Num() < 2) { SubXY.Add(S.P); } }\n"
     "		for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"base\") && S.Team >= 0 && S.Team < 2) { BaseXY[S.Team] = S.P; bBase[S.Team] = true; } }\n"),
    ("	GS->Winner = -1;\n	PreEndTime = Now() + GXGearCCPreSec;\n", "	GS->Winner = -1;\n	GS->BridgeFallTime = -1.f;\n	PreEndTime = Now() + GXGearCCPreSec;\n"),
    ("	// 🔴 可動橋を倒し始める。今は開発の口（サーバーの cvar）= クライアントには届かない（段 2 の A-6 = 指令 + 始まった時刻を GameState で配る、がまだ）\n"
     "	if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\"))) { CvBr->SetWithCurrentPriority(2); }\n",
     "	GS->BridgeFallTime = Now();   // 🔴 可動橋が倒れ始めた時刻（サーバーの時刻）を配る = 角は時刻の関数（XGearCCExt::SetNetBridge・両側で同じ式）\n"),
    ("	TickRespawn();\n	TickCombat(Dt);\n", "	TickRespawn();\n	TickBases(Dt);\n	TickCombat(Dt);\n"),
    ("void UXGearCCRules::AdoptLateJoiners()\n{\n",
     "void UXGearCCRules::TickBases(float Dt)\n"
     "{\n"
     "	// 自陣の拠点の区画で回復（docs/89 §2: 200 HP/s）\n"
     "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
     "	{\n"
     "		AXGearCCPawn* P = *It;\n"
     "		if (P->bDead || P->HP >= P->MaxHP || !InBase(P->Team, P->MapXY())) { continue; }\n"
     "		P->HP = FMath::Min(P->MaxHP, P->HP + BaseHealPerSec * Dt);\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::AdoptLateJoiners()\n{\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("		if (P->Move->bFire && P->FireCredit >= Wp.Interval)\n		{\n",
     "		if (P->Move->bFire && P->FireCredit >= Wp.Interval && !InBase(P->Team, P->MapXY()))   // 🔴 拠点の区画の中からは撃てない（docs/89 §13.4-15）\n		{\n"),
    ("			Pr.Pos = B;\n			Pr.Travel += Step / 100.f;\n			if (Pr.Travel >= Wp.RangeM) { bGone = true; }\n",
     "			Pr.Pos = B;\n			Pr.Travel += Step / 100.f;\n			if (Pr.Travel >= Wp.RangeM) { bGone = true; }\n"
     "			if (InBase(1 - FMath::Clamp(Pr.Team, 0, 1), FVector2D(float(B.X) / 100.f, -float(B.Y) / 100.f))) { bGone = true; }   // 🔴 相手の拠点の区画に入った弾は消える（中に効かない）\n"),
])

# ══════ GameState: 橋 ══════
fix(os.path.join(X, "XGearCCGameState.h"), [
    ("	UPROPERTY(Replicated) int8 Winner = -1;                // −1 = 未定 / 0 = A / 1 = B / 2 = 引き分け\n",
     "	UPROPERTY(Replicated) int8 Winner = -1;                // −1 = 未定 / 0 = A / 1 = B / 2 = 引き分け\n"
     "	UPROPERTY(Replicated) float BridgeFallTime = -1.f;     // 🔴 段 3: 可動橋が倒れ始めたサーバーの時刻（< 0 = 立っている）。角 = 時刻の関数\n"),
])
fix(os.path.join(X, "XGearCCGameState.cpp"), [
    ("	DOREPLIFETIME(AXGearCCGameState, Winner);\n", "	DOREPLIFETIME(AXGearCCGameState, Winner);\n	DOREPLIFETIME(AXGearCCGameState, BridgeFallTime);\n"),
])
fix(os.path.join(X, "XGearCCExt.h"), [
    ("	void Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params);\n",
     "	void Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params);\n"
     "	// 🔴 段 3: 試合のときの可動橋 = 配られた時刻から角を決める（bOn = 試合が動いている / SecSinceFall < 0 = 立っている）。Tick の前に呼ぶ\n"
     "	void SetNetBridge(bool bOn, float SecSinceFall);\n"),
])
fix(os.path.join(X, "XGearCCExt.cpp"), [
    ("void XGearCCExt::Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params)\n",
     "namespace { bool GNetBridgeOn = false; float GNetBridgeSec = -1.f; }\n"
     "void XGearCCExt::SetNetBridge(bool bOn, float SecSinceFall)\n{\n	GNetBridgeOn = bOn;\n	GNetBridgeSec = SecSinceFall;\n}\n\n"
     "void XGearCCExt::Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params)\n"),
    ("	// ---- 可動橋 ----\n	if (GBridges.Num() > 0)\n	{\n",
     "	// ---- 可動橋 ----\n"
     "	if (GBridges.Num() > 0 && GNetBridgeOn)\n"
     "	{\n"
     "		// 🔴 段 3: 試合 = 角はサーバーの時刻の関数（倒れ始めてからの秒）。手元の経過時間も開発の cvar も使わない（N-5）\n"
     "		for (FBridge& Br : GBridges)\n"
     "		{\n"
     "			const float Sec = (GXGearCCBridgeSec > 0.f) ? GXGearCCBridgeSec : Br.FallSec;\n"
     "			Br.AnimT = -1.f;\n"
     "			Br.Angle = (GNetBridgeSec < 0.f) ? Br.UpDeg : FMath::Lerp(Br.UpDeg, 0.f, Profile(FMath::Clamp(GNetBridgeSec / FMath::Max(Sec, 0.01f), 0.f, 1.f)));\n"
     "			ApplyBridge(W, Br);\n"
     "			ApplyArms(W, Br);\n"
     "		}\n"
     "		GLastCmd = -99;   // 試合が終わって開発の口に戻ったら、姿を置き直す\n"
     "	}\n"
     "	else if (GBridges.Num() > 0)\n	{\n"),
])
NETBR = ("	{\n"
         "		// 🔴 段 3: 試合のときの可動橋 = 配られた時刻から（規則の側もクライアントも同じ読み）\n"
         "		const AXGearCCGameState* GSb = AXGearCCGameState::Get(GetWorld());\n"
         "		const bool bNetBr = GSb && GSb->MatchStartTime >= 0.f;\n"
         "		XGearCCExt::SetNetBridge(bNetBr, (bNetBr && GSb->BridgeFallTime >= 0.f) ? GSb->Now() - GSb->BridgeFallTime : -1.f);\n"
         "	}\n")
fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);", NETBR + "	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);"),
])
fix(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);", NETBR + "	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);"),
])

# ══════ HUD: 仮のチームの印と HP の棒 ══════
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）\n",
     "			// 🔴 仮のチームの印（docs/89 §6）: 機体の頭上に菱形（相対色）+ HP の棒。敵は見通しが在るときだけ（壁越しに位置を漏らさない）\n"
     "			{\n"
     "				FVector CamP = FVector::ZeroVector;\n"
     "				FRotator CamR = FRotator::ZeroRotator;\n"
     "				if (APlayerController* PCm = GetOwningPlayerController()) { PCm->GetPlayerViewPoint(CamP, CamR); }\n"
     "				FCollisionObjectQueryParams ObjW;\n"
     "				ObjW.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
     "				{\n"
     "					const AXGearCCPawn* Ot = *It;\n"
     "					if (Ot == Me || Ot->bDead || Ot->MaxHP <= 0.f) { continue; }\n"
     "					const FVector Top = Ot->GetActorLocation() + FVector(0.f, 0.f, 230.f);\n"
     "					const float DistM = float(FVector::Dist(CamP, Top)) / 100.f;\n"
     "					if (DistM > 260.f) { continue; }\n"
     "					const bool bAlly = (Ot->Team == Me->Team);\n"
     "					if (!bAlly)\n"
     "					{\n"
     "						FHitResult Hv;\n"
     "						FCollisionQueryParams Qv(SCENE_QUERY_STAT(XGearCCMarkLOS), false);\n"
     "						if (GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 60.f), ObjW, Qv)) { continue; }\n"
     "					}\n"
     "					const FVector Sp = Project(Top);\n"
     "					if (Sp.Z <= 0.f || Sp.X < 0.f || Sp.X > W || Sp.Y < 0.f || Sp.Y > H) { continue; }\n"
     "					const FLinearColor Tc = XGearCCCfg::TeamColor(Ot->Team, Me->Team);\n"
     "					const float R = H * FMath::Clamp(0.011f * 40.f / FMath::Max(DistM, 20.f), 0.005f, 0.011f);\n"
     "					DrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, 2.5f); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, 2.5f);\n"
     "					DrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, 2.5f); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, 2.5f);\n"
     "					const float Bw = H * 0.045f, Bh = H * 0.005f, Bx = Sp.X - Bw * 0.5f, By = Sp.Y - R - Bh * 2.2f;\n"
     "					DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);\n"
     "					DrawRect(Tc, Bx, By, Bw * FMath::Clamp(Ot->HP / Ot->MaxHP, 0.f, 1.f), Bh);\n"
     "				}\n"
     "			}\n"
     "			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）\n"),
])

rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
if not any(r["name"] == "AXGearCCGameState::BridgeFallTime" for r in reg["replicated"]):
    reg["replicated"].append({"name": "AXGearCCGameState::BridgeFallTime", "to": "全員", "rate": "変わったとき・上限 10 /s（AInfo の既定 = コードで未指定）", "note": "可動橋が倒れ始めたサーバーの時刻（< 0 = 立っている）= 角は時刻の関数（N-5）"})
for e in reg["server_only_writes"]:
    if e["name"] == "試合の状態（GameState の欄）" and "BridgeFallTime" not in e["pattern"]:
        e["pattern"] = e["pattern"].replace("|Winner)", "|Winner|BridgeFallTime)")
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p35")
