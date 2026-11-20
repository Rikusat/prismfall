# -*- coding: utf-8 -*-
"""Ric 2026-11-20 ③: HUD で外した 5 つ（docs/89 §7.1・§7.3）のうち、新しく配る値が要る物の器と配り方 + 定位置（見た目の判断はしない）。
   器と配り方（N-規則）:
     ・撃破の列（右上）= GameState::KillFeed（全員・撃破のときだけ・最後の 6 行・名札・チーム・サーバーの時刻 = N-5）。分身が割れるのは撃破でない = 行に出ない
     ・地図（右下）の「見えている敵だけ」= TeamState::Spotted（味方だけ = N-10・4 回/秒・変わったとき）= 味方の誰かから 60 m の内で見通しが通る敵・または印の付いた敵
       盤面の形（拠点・コア・サブ拠点・範囲）と味方の位置は手元に在る = 配らない
     ・スキルの残り秒（下中央）= 持ち主だけの NetSkill の ReadyQ / ReadyE を全ロールで埋める（今まで天蓋だけ）。アサルトの突進は手元の運動（DashCdT）
     ・被弾の向きの弧（照準の周り）= 機体の HitFrom（持ち主だけ = COND_OwnerOnly・当たったとき・撃った機体の位置と番号）
     ・制圧の輪（照準の周り）= 配る値は要らない（手元の位置と盤面の表で内部か・進みは GameState）
   台帳 = 複製の欄 3 つ・サーバーだけが書く形 3 つ・味方だけの名前 2 つ・道具の陰性対照 3 つ。"""
import io
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


# ---------------------------------------------------------------- 型
rel = os.path.join(X, "XGearCCNet.h")
p, crlf, s = load(rel)
a = "\n// 🔴 監査 段 6 B-1: リザルトの個人の表の 1 行"
assert s.count(a) == 1
s = s.replace(a, "\n// 🔴 段 6 ③: 撃破の列の 1 行（全員・GameState::KillFeed）\nUSTRUCT()\nstruct FXGearCCKillRow\n{\n	GENERATED_BODY()\n"
                 "	UPROPERTY() FString Killer;\n	UPROPERTY() FString Victim;\n	UPROPERTY() int8 KillerTeam = -1;\n	UPROPERTY() int8 VictimTeam = -1;\n	UPROPERTY() float Time = 0.f;   // サーバーの時刻\n};\n"
                 "\n// 🔴 段 6 ③: 被弾の向き（持ち主だけ・機体の HitFrom）\nUSTRUCT()\nstruct FXGearCCHitFrom\n{\n	GENERATED_BODY()\n"
                 "	UPROPERTY() FVector_NetQuantize Origin = FVector::ZeroVector;   // 撃った機体の位置\n	UPROPERTY() uint8 Serial = 0;   // 当たるたびに進む（8 ビットで回る）\n};\n" + a)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> TabRows;",
        "	UPROPERTY(Replicated) TArray<FXGearCCKillRow> KillFeed;    // 🔴 段 6 ③: 撃破の列（全員・撃破のときだけ・最後の 6 行）\n"
        "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> TabRows;", rel)
save(p, crlf, s)
print("ok", rel)
rel = os.path.join(X, "XGearCCGameState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCGameState, TabRows);\n", "	DOREPLIFETIME(AXGearCCGameState, TabRows);\n	DOREPLIFETIME(AXGearCCGameState, KillFeed);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep(s, "	float StatCapAcc = 0.f, StatHealAcc = 0.f;",
        "	UPROPERTY(Replicated) FXGearCCHitFrom HitFrom;   // 🔴 段 6 ③: 被弾の向き（持ち主だけ・当たったとき）\n"
        "	float StatCapAcc = 0.f, StatHealAcc = 0.f;", rel)
save(p, crlf, s)
print("ok", rel)
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME_CONDITION(AXGearCCPawn, CCStats, COND_OwnerOnly);",
        "	DOREPLIFETIME_CONDITION(AXGearCCPawn, HitFrom, COND_OwnerOnly);   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）\n"
        "	DOREPLIFETIME_CONDITION(AXGearCCPawn, CCStats, COND_OwnerOnly);", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTeamState.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;",
        "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Spotted;   // 🔴 段 6 ③: 地図の「見えている敵」（味方だけ・4 回/秒・変わったとき）\n"
        "	UPROPERTY(Replicated) TArray<TObjectPtr<AXGearCCPawn>> Decoys;", rel)
save(p, crlf, s)
print("ok", rel)
rel = os.path.join(X, "XGearCCTeamState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCTeamState, AllyTabRows);\n", "	DOREPLIFETIME(AXGearCCTeamState, AllyTabRows);\n	DOREPLIFETIME(AXGearCCTeamState, Spotted);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則: 撃破の列・被弾の向き・見えている敵
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	void TickTabRows();\n",
        "	void TickTabRows();\n	void TickSpotted();   // 🔴 段 6 ③: 地図の「見えている敵」（味方だけの器）\n	float SpotT = 0.f;\n	int32 SpotLogged = 0;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	Target->HP -= Dealt;\n",
        "	Target->HP -= Dealt;\n"
        "	if (From && From != Target && Dealt > 0.f) { Target->HitFrom.Origin = From->GetActorLocation(); Target->HitFrom.Serial += 1; }   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）\n", rel)
s = rep(s, "		++Target->CCStats.Deaths;\n	}\n",
        "		++Target->CCStats.Deaths;\n	}\n"
        "	{\n"
        "		// 🔴 段 6 ③: 撃破の列（全員・最後の 6 行）\n"
        "		FXGearCCKillRow Kr;\n"
        "		Kr.Killer = From ? From->NameTag : FString(TEXT(\"—\"));\n"
        "		Kr.Victim = Target->NameTag;\n"
        "		Kr.KillerTeam = From ? int8(From->Team) : int8(-1);\n"
        "		Kr.VictimTeam = int8(Target->Team);\n"
        "		Kr.Time = Now();\n"
        "		GS->KillFeed.Add(Kr);\n"
        "		while (GS->KillFeed.Num() > 6) { GS->KillFeed.RemoveAt(0); }\n"
        "	}\n", rel)
s = rep(s, "	TickTabRows();         // 🔴 docs/78 §5k-3: 試合中の得点表\n",
        "	TickTabRows();         // 🔴 docs/78 §5k-3: 試合中の得点表\n	TickSpotted();         // 🔴 段 6 ③: 地図の見えている敵\n", rel)
s = s.rstrip("\n") + "\n" + r'''
// ════ 🔴 段 6 ③: 地図の「見えている敵」= 味方の誰かから 60 m の内で見通しが通る敵・または印の付いた敵（味方だけの器・4 回/秒）════
void UXGearCCRules::TickSpotted()
{
	SpotT += GetWorld()->GetDeltaSeconds();
	if (SpotT < 0.25f) { return; }
	SpotT = 0.f;
	constexpr float SpotRangeCm = 6000.f;
	int32 NSeen[2] = { 0, 0 };
	for (int32 t = 0; t < 2; ++t)
	{
		AXGearCCTeamState* Ts = TeamSt[t].Get();
		if (!Ts) { continue; }
		TArray<TObjectPtr<AXGearCCPawn>> Cur;
		for (TActorIterator<AXGearCCPawn> E(GetWorld()); E; ++E)
		{
			if (E->Team == t || E->bDead || E->MaxHP <= 0.f) { continue; }
			bool bSeen = Ts->IsMarked(*E, Now());
			for (TActorIterator<AXGearCCPawn> A(GetWorld()); A && !bSeen; ++A)
			{
				if (A->Team != t || A->bDead || A->bIsDecoy || A->MaxHP <= 0.f) { continue; }
				const FVector Pa = A->GetActorLocation() + FVector(0.f, 0.f, 80.f), Pe = E->GetActorLocation() + FVector(0.f, 0.f, 80.f);
				if (FVector::DistSquared(Pa, Pe) > FMath::Square(SpotRangeCm)) { continue; }
				FHitResult Hr;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(CCSpot), false);
				Q.AddIgnoredActor(*A);
				Q.AddIgnoredActor(*E);
				bSeen = !GetWorld()->LineTraceSingleByChannel(Hr, Pa, Pe, ECC_Visibility, Q);
			}
			if (bSeen) { Cur.Add(*E); }
		}
		NSeen[t] = Cur.Num();
		if (Cur != Ts->Spotted) { Ts->Spotted = Cur; }
	}
	if (++SpotLogged % 40 == 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-SPOT] t=%.2f 見えている敵（味方だけの器）A %d・B %d"), MatchT(), NSeen[0], NSeen[1]); }
}
'''
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- スキルの残り秒（持ち主だけ・全ロール）
rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "		P->NetSkill.ReadyE = K.CanopyReadyAt;\n",
        "		// 🔴 段 6 ③: スキルの残り秒（持ち主だけ）= 役ごとの再使用が明けるサーバーの時刻。ビーム（EN）は 0・突進は手元の運動（DashCdT）・壁は回数\n"
        "		switch (P->RoleIdx)\n"
        "		{\n"
        "		case 0: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = K.BreakReadyAt; break;\n"
        "		case 1: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = K.CanopyReadyAt; break;\n"
        "		case 3: P->NetSkill.ReadyQ = K.ScanReadyAt; P->NetSkill.ReadyE = K.DroneReadyAt; break;\n"
        "		case 4: P->NetSkill.ReadyQ = K.CloneReadyAt; P->NetSkill.ReadyE = K.PulseReadyAt; break;\n"
        "		default: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = 0.f; break;\n"
        "		}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- HUD
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "	void DrawTabBoard(class AXGearCCPawn* Me);",
        "	void DrawMatchExtras(class AXGearCCPawn* Me);   // 🔴 段 6 ③: 撃破の列・地図・被弾の向き・制圧の輪（定位置だけ）\n"
        "	uint8 HitSerialSeen = 0;\n	bool bHitSerialInit = false;\n	float HitDirT = -9.f;\n	FVector HitDirFrom = FVector::ZeroVector;\n	int32 ExtrasLogged = 0;\n"
        "	void DrawTabBoard(class AXGearCCPawn* Me);", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "	ON_SCOPE_EXIT { DrawTabBoard(Me); };",
        "	DrawMatchExtras(Me);   // 🔴 段 6 ③\n	ON_SCOPE_EXIT { DrawTabBoard(Me); };", rel)
s = rep(s, "					else if (Me->RoleIdx == 1 && k == 0) { Why = FString::Printf(TEXT(\"残り %d 回\"), int32(Me->NetSkill.Charges)); }\n",
        "					else if (Me->RoleIdx == 1 && k == 0) { Why = FString::Printf(TEXT(\"残り %d 回\"), int32(Me->NetSkill.Charges)); }\n"
        "					else\n"
        "					{\n"
        "						// 🔴 段 6 ③: 残り秒（持ち主だけの ReadyQ / ReadyE = サーバーの時刻・突進は手元の運動）\n"
        "						const float Rem = (k == 0 && Me->RoleIdx == 0) ? (Me->Move ? Me->Move->DashCdT : 0.f) : ((k == 0 ? Me->NetSkill.ReadyQ : Me->NetSkill.ReadyE) - GSm->Now());\n"
        "						if (Rem > 0.05f) { Why = FString::Printf(TEXT(\"%.1f 秒\"), Rem); }\n"
        "					}\n", rel)
EXTRAS = r'''
// ════ 🔴 段 6 ③: 撃破の列（右上）・地図（右下）・被弾の向きと制圧の輪（照準の周り）= 定位置だけ（見た目の判断はしない）════
void AXGearCCHUD::DrawMatchExtras(AXGearCCPawn* Me)
{
	const AXGearCCGameState* G = AXGearCCGameState::Get(GetWorld());
	if (!Canvas || !Me || !G || Me->MaxHP <= 0.f) { return; }
	if (XGearCCFlow::Stage() == XGearCCFlow::EStage::RoleSelect || XGearCCFlow::Stage() == XGearCCFlow::EStage::Result) { return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	const float Now = G->Now();
	auto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)
	{
		FCanvasTextItem T(FVector2D(Xp, Yp), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	auto Tile = [&](float Xp, float Yp, float Wp, float Hp, const FLinearColor& C)
	{
		FCanvasTileItem Ti(FVector2D(Xp, Yp), FVector2D(Wp, Hp), C);
		Ti.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Ti);
	};
	// ---- 右上: 撃破の列（8 秒以内）----
	int32 NFeed = 0;
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && NFeed < 5; --i)
	{
		const FXGearCCKillRow& K = G->KillFeed[i];
		if (Now - K.Time > 8.f) { continue; }
		const float Yp = H * (0.03f + 0.035f * float(NFeed++));
		Text(W * 0.74f, Yp, K.Killer, K.KillerTeam >= 0 ? XGearCCCfg::TeamColor(K.KillerTeam, Mine) : FLinearColor::White);
		Text(W * 0.84f, Yp, TEXT("✕"), FLinearColor(0.9f, 0.9f, 0.9f));
		Text(W * 0.86f, Yp, K.Victim, XGearCCCfg::TeamColor(K.VictimTeam, Mine));
	}
	// ---- 右下: 地図（盤面の範囲・拠点・コア・サブ拠点・味方・見えている敵だけ）----
	int32 NSpot = 0;
	if (const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld()))
	{
		const FVector2D Bm = B->BoundsMin, BM = B->BoundsMax, Sz = BM - Bm;
		if (Sz.X > 1.f && Sz.Y > 1.f)
		{
			const float Mw = W * 0.18f, Mh = Mw * float(Sz.Y / Sz.X), Mx = W * 0.81f, My = H * 0.97f - Mh;
			Tile(Mx, My, Mw, Mh, FLinearColor(0.03f, 0.04f, 0.06f, 0.7f));
			auto ToMap = [&](const FVector2D& P) { return FVector2D(Mx + Mw * float((P.X - Bm.X) / Sz.X), My + Mh * float(1.0 - (P.Y - Bm.Y) / Sz.Y)); };
			auto Dot = [&](const FVector2D& P, float R, const FLinearColor& C) { const FVector2D Q = ToMap(P); Tile(Q.X - R, Q.Y - R, 2.f * R, 2.f * R, C); };
			for (const FXGearCCSite& St : B->Sites)
			{
				if (St.Kind == TEXT("base")) { Dot(St.P, 4.f * Sc, St.Team >= 0 ? XGearCCCfg::TeamColor(St.Team, Mine) * 0.7f : FLinearColor::Gray); }
				else if (St.Kind == TEXT("sub")) { Dot(St.P, 3.f * Sc, FLinearColor(0.8f, 0.8f, 0.8f, 0.9f)); }
			}
			Dot(FVector2D::ZeroVector, 4.f * Sc, FLinearColor(1.f, 0.85f, 0.4f, 0.95f));   // コア（盤面の中心）
			const AXGearCCTeamState* MyTs = nullptr;
			for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { MyTs = *It; } }
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (It->Team == Mine && !It->bDead && It->MaxHP > 0.f && *It != Me) { Dot(It->MapXY(), 2.5f * Sc, XGearCCCfg::TeamColor(Mine, Mine)); }
			}
			if (MyTs) { for (const TObjectPtr<AXGearCCPawn>& E : MyTs->Spotted) { if (E) { Dot(E->MapXY(), 2.5f * Sc, XGearCCCfg::TeamColor(1 - Mine, Mine)); ++NSpot; } } }
			Dot(Me->MapXY(), 3.f * Sc, FLinearColor::White);
		}
	}
	// ---- 照準の周り: 被弾の向き（持ち主だけの HitFrom・1 秒）----
	const FVector2D Cn(W * 0.5f, H * 0.5f);
	if (!bHitSerialInit) { bHitSerialInit = true; HitSerialSeen = Me->HitFrom.Serial; }
	if (Me->HitFrom.Serial != HitSerialSeen) { HitSerialSeen = Me->HitFrom.Serial; HitDirT = GetWorld()->GetTimeSeconds(); HitDirFrom = Me->HitFrom.Origin; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 被弾の向き（持ち主だけ）= 撃った機体の位置 (%.0f, %.0f)"), HitDirFrom.X / 100.f, HitDirFrom.Y / 100.f); }
	if (GetWorld()->GetTimeSeconds() - HitDirT < 1.f)
	{
		float CamYaw = Me->GetActorRotation().Yaw;
		if (APlayerController* PCx = GetOwningPlayerController()) { if (PCx->PlayerCameraManager) { CamYaw = PCx->PlayerCameraManager->GetCameraRotation().Yaw; } }
		const FVector D = HitDirFrom - Me->GetActorLocation();
		const float Rel = FMath::DegreesToRadians(FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) - CamYaw);
		const float R0 = H * 0.08f, R1 = H * 0.11f;
		const FVector2D Dir(FMath::Sin(Rel), -FMath::Cos(Rel));   // 画面の上 = 前
		DrawLine(Cn.X + Dir.X * R0, Cn.Y + Dir.Y * R0, Cn.X + Dir.X * R1, Cn.Y + Dir.Y * R1, FLinearColor(1.f, 0.35f, 0.3f), 5.f);
	}
	// ---- 照準の周り: 制圧の輪（コアの内部に居る間・進み = GameState）----
	if (const UXGearCCBoard* B2 = UXGearCCBoard::Get(GetWorld()))
	{
		const bool bIn = !Me->bDead && Me->MapXY().Size() <= B2->ZoneRM && !(Me->Move && Me->Move->bFlying);
		if (bIn && G->CoreCapTeam >= 0)
		{
			const int32 Seg = 32, Nf = FMath::Clamp(FMath::RoundToInt(G->CoreProgress * float(Seg)), 0, Seg);
			const float Rr = H * 0.06f;
			const FLinearColor Rc = XGearCCCfg::TeamColor(G->CoreCapTeam, Mine);
			for (int32 k = 0; k < Nf; ++k)
			{
				const float A0 = 2.f * PI * float(k) / float(Seg), A1 = 2.f * PI * float(k + 1) / float(Seg);
				DrawLine(Cn.X + FMath::Sin(A0) * Rr, Cn.Y - FMath::Cos(A0) * Rr, Cn.X + FMath::Sin(A1) * Rr, Cn.Y - FMath::Cos(A1) * Rr, Rc, 3.f);
			}
		}
	}
	if (++ExtrasLogged % 600 == 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 段 6 ③ の定位置: 撃破の列 %d 行（8 秒以内）・地図の見えている敵 %d・被弾の向き %s"), NFeed, NSpot, (GetWorld()->GetTimeSeconds() - HitDirT < 1.f) ? TEXT("出ている") : TEXT("—")); }
}
'''
s = s.rstrip("\n") + "\n" + EXTRAS
if "#include \"Camera/PlayerCameraManager.h\"" not in s:
    s = rep(s, "#include \"XGearCCSound.h\"  // 🔴 段 6: 仮の音\n", "#include \"XGearCCSound.h\"  // 🔴 段 6: 仮の音\n#include \"Camera/PlayerCameraManager.h\"\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {r["name"] for r in reg["replicated"]}
adds = [
    {"name": "AXGearCCGameState::KillFeed", "to": "全員", "rate": "撃破のときだけ（最後の 6 行）", "note": "🔴 段 6 ③: 撃破の列（名札・チーム・サーバーの時刻 = N-5）。分身が割れるのは撃破でない = 行に出ない。書くのは規則の Kill だけ"},
    {"name": "AXGearCCTeamState::Spotted", "to": "味方だけ（アクタの IsNetRelevantFor）", "rate": "4 回/秒に計算・変わったとき", "note": "🔴 段 6 ③: 地図の見えている敵（味方の誰かから 60 m の内で見通しが通る・または印）。敵のクライアントにはアクタごと届かない（N-10）"},
    {"name": "AXGearCCPawn::HitFrom", "to": "持ち主だけ（COND_OwnerOnly）", "rate": "当たったとき", "note": "🔴 段 6 ③: 被弾の向き（撃った機体の位置・番号）。書くのは規則の ApplyDamage だけ"},
]
for a in adds:
    if a["name"] not in names:
        reg["replicated"].append(a)
for nm in ("Spotted", "HitFrom"):
    if nm not in reg["team_only"]:
        reg["team_only"].append(nm)
on = {r["name"] for r in reg["server_only_writes"]}
w_adds = [
    {"name": "撃破の列（KillFeed）", "pattern": "(->|\\.)KillFeed\\.(Add|AddDefaulted|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])KillFeed\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=)", "allow_files": ["XGearCCRules\\.cpp"]},
    {"name": "見えている敵（Spotted）", "pattern": "(->|\\.)Spotted\\.(Add|AddDefaulted|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])Spotted\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=)", "allow_files": ["XGearCCRules\\.cpp"]},
    {"name": "被弾の向き（HitFrom）", "pattern": "(->|\\.|^|[^\\w>.])HitFrom(\\.\\w+)?\\s*(=[^=]|\\+=|-=|\\+\\+|--)|(\\+\\+|--)\\s*[\\w.>()\\-]*HitFrom\\.", "allow_files": ["XGearCCRules\\.cpp", "XGearCCSkills\\.cpp"]},
]
for a in w_adds:
    if a["name"] not in on:
        reg["server_only_writes"].append(a)
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

rel = os.path.join("tools", "net", "xgear_net_audit.py")
p, crlf, s = load(rel)
s = rep(s, "            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\", \"\\nvoid _T18() { DOREPLIFETIME(AXGearCCGameState, AllyTabRows); }\\n\"),   # 味方の全部の欄を全員へ\n",
        "            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\", \"\\nvoid _T18() { DOREPLIFETIME(AXGearCCGameState, AllyTabRows); }\\n\"),   # 味方の全部の欄を全員へ\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T19(AXGearCCGameState* G) { G->KillFeed.Reset(); }\\n\"),   # 🔴 段 6 ③\n"
        "            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\", \"\\nvoid _T20() { DOREPLIFETIME(AXGearCCGameState, Spotted); }\\n\"),   # 見えている敵を全員へ\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T21(AXGearCCPawn* P) { P->HitFrom.Serial = 0; }\\n\"),\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p122")
