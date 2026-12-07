# -*- coding: utf-8 -*-
# 段 1e（xgear.CCTune のビット 4）: オペレーターの低空飛行と着地の直し。
#   ① コアから 85 m の内 = 床 + 4 m（85 → 97 m で 12 m へ）・飛行禁止の円をやめる（飛び始められる・降りられる）
#   ② 飛行の床 = 走れる面だけ（遮蔽・台座・柵の天板を床に数えない = 物の上で高さが変わらない・物の上に降りない）
#   ③ 降りる柱の確かめ = 梁の箱だけでなく、走れる面でない物ぜんぶ（遮蔽の当たりだけの箱 = 台本 28 が名指しした原因）
#   ④ 結晶の輪の帯（r 30.5〜41.5 m）= 入口 4 つの ±12° の外では、飛んでいる機体は入れない（台本 29 = 床 + 4 m 台に東側のすき間）
#   ⑤ 自動の降下の諦め 8 → 3 秒・自動の着地の秒 FlyAutoT を持ち主の欄へ（前の監査の宿題）
#   運動は cvar を読まない = 機体が配られたビット（GameState）から数を入れる（飛行禁止の円と同じ道）。既定の xgear.CCTune = 63（bot = 64 は段 1 の終わりに）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---- Tuning.h ----
s = load("XGearCCTuning.h")
s = ins_after(s, "constexpr float CloneYawRefDps = 150.f;", [
    "// オペレーターの低空飛行と着地（ビット 4）。数は機体が運動へ入れる（運動は cvar を読まない = 両側で同じ定数）",
    "constexpr float FlyLowRM = 85.f, FlyLowBlendM = 12.f, FlyLowHeightM = 4.f;   // コアから 85 m の内 = 床 + 4 m・85 → 97 m の間で 12 m へなめらかに",
    "constexpr float FlyRingInM = 30.5f, FlyRingOutM = 41.5f, FlyRingHalfDeg = 12.f;   // 結晶の輪の帯: 入口 4 つ（盤面の 0・90・180・270°）の ±12° の外では、飛んでいる機体は帯に入れない",
    "constexpr float FlyAutoGiveUpSec = 3.f;                        // 自動の降下が着かない時に諦める秒（前 8）",
])
save("XGearCCTuning.h", s)

# ---- Net.h: FlyAutoT（持ち主だけ）----
s = load("XGearCCNet.h")
s = ins_after(s, "UPROPERTY() float LandY = 0.f;", ["UPROPERTY() float FlyAutoT = 0.f;   // 🔴 docs/78 §5z-15（前の監査の宿題 = docs/83 §13.15）: 自動の着地の秒（持ち主だけ = 踏み直しの土台に入る）"], nth=0)
s = ins_after(s, "UPROPERTY() float LandY = 0.f;", ["UPROPERTY() float FlyAutoT = 0.f;"], nth=1)
save("XGearCCNet.h", s)

# ---- Movement.h ----
s = load("XGearCCMovement.h")
s = ins_after(s, "int32 FlyUnstucks = 0;", [
    "// 🔴 docs/78 §5z-15・§5z-16（xgear.CCTune のビット 4）: 低空飛行と着地の直し。機体が配られたビットから入れる（運動は cvar を読まない）",
    "bool bFlyTune = false;",
    "float FlyLowRCm = 8500.f, FlyLowBlendCm = 1200.f, FlyLowHCm = 400.f;   // コアからこの内 = 低空・この幅で高空へ・低空の高さ",
    "float FlyRingInCm = 3050.f, FlyRingOutCm = 4150.f, FlyRingHalfDeg = 12.f;   // 結晶の輪の帯と入口の半角",
    "float FlyGiveUpSec = 3.f;",
    "int32 FlyRingStops = 0;                    // 証人: 輪の帯で止めた刻み",
    "float FlyHeightAtCm(const FVector& P) const;                                   // その位置の飛ぶ高さ（床から）",
    "bool FlyRingBlocked(const FVector2D& P) const;                                // 輪の帯の中で、入口の外",
    "bool FlyWalkFloor(const FVector& P, float YawDeg, int32 MinHit, float& OutZ) const;   // 足元 3 × 3 点のうち「走れる面」の数が MinHit 以上",
    "bool FlyColumnBlocked(const FVector& P, float InFloorZCm, float MarginCm) const;      // 降りる柱に、走れる面でない物",
])
save("XGearCCMovement.h", s)

# ---- Movement.cpp ----
s = load("XGearCCMovement.cpp")
FN = '''// ════ 🔴 docs/78 §5z-15・§5z-16（xgear.CCTune のビット 4）: 低空飛行と着地の直し ════
//   位置から決まる数だけ（時刻・cvar・自機かどうかを読まない = サーバーと予測が同じ判定）
float UXGearCCMovement::FlyHeightAtCm(const FVector& P) const
{
	const float D = float(FVector2D::Distance(FVector2D(P.X, P.Y), NoFlyCm));
	const float K = FMath::Clamp((D - FlyLowRCm) / FMath::Max(FlyLowBlendCm, 1.f), 0.f, 1.f);
	return FMath::Lerp(FlyLowHCm, XGearCC::Skill::FlyHeightM * 100.f, K * K * (3.f - 2.f * K));
}

bool UXGearCCMovement::FlyRingBlocked(const FVector2D& P) const
{
	const FVector2D D(P.X - NoFlyCm.X, P.Y - NoFlyCm.Y);
	const float R = float(D.Size());
	if (R <= FlyRingInCm || R >= FlyRingOutCm) { return false; }
	const float Ang = FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(float(D.Y)), FMath::Abs(float(D.X))));   // 0〜90°（入口 = 盤面の 0・90・180・270° = 世界の ±X・±Y）
	return FMath::Min(Ang, 90.f - Ang) > FlyRingHalfDeg;
}

static bool XGearCCFlyWalkActor(const AActor* A)
{
	// 走れる面の類（建材の表の walk_classes）= 床の線が当たった物の印で見分ける
	static const FName Walk[5] = { FName(TEXT("CCK_CLS_ARENA")), FName(TEXT("CCK_CLS_ROAD")), FName(TEXT("CCK_CLS_PLAZA")), FName(TEXT("CCK_CLS_BASE_A")), FName(TEXT("CCK_CLS_BASE_B")) };
	if (!A) { return false; }
	for (const FName& T : A->Tags) { for (const FName& Wk : Walk) { if (T == Wk) { return true; } } }
	return false;
}

bool UXGearCCMovement::FlyWalkFloor(const FVector& P, float YawDeg, int32 MinHit, float& OutZ) const
{
	// 飛行の床 = 走れる面だけ。遮蔽・台座・柵・結晶の天板（線に写る物）は床に数えない = その上で高さが変わらない・その上に降りない
	const UWorld* W = GetWorld();
	if (!W) { return false; }
	const FVector Fwd = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCFlyWalk), false, GetOwner());
	const float Top = float(P.Z) + HalfHeightCm + 60.f;
	int32 N = 0;
	float ZMax = -1e9f, ZC = -1e9f;
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			const FVector Q = P + Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
			FHitResult H;
			if (!W->LineTraceSingleByChannel(H, FVector(Q.X, Q.Y, Top), FVector(Q.X, Q.Y, Top - 5000.f), ECC_Visibility, Params)) { continue; }
			if (H.ImpactNormal.Z < 0.5f || H.ImpactPoint.Z > P.Z || !XGearCCFlyWalkActor(H.GetActor())) { continue; }
			++N;
			ZMax = FMath::Max(ZMax, float(H.ImpactPoint.Z));
			if (i == 1 && j == 1) { ZC = float(H.ImpactPoint.Z); }
		}
	}
	if (N < MinHit) { return false; }
	OutZ = (ZC > -1e8f) ? ZC : ZMax;
	return true;
}

bool UXGearCCMovement::FlyColumnBlocked(const FVector& P, float InFloorZCm, float MarginCm) const
{
	// 降りる柱（今の高さ → 床 + 浮き + 半高）を、機体の足跡がどの向きでも入る箱で掃く。走れる面でない物（遮蔽の当たりだけの箱・柵・台座・梁の箱・壁）が在れば「降りられない」。
	//   🔴 原因（台本 28）: 前の確かめは梁の箱（印 CC_HALOCOL）だけ = 床の線に写らない遮蔽の箱の上を着地の点に選び、降下が箱の天板で 8 秒止まった
	UWorld* W = GetWorld();
	if (!W) { return false; }
	const float Rh = FMath::Sqrt(HalfLenCm * HalfLenCm + HalfWidCm * HalfWidCm) + MarginCm;
	const float EndZ = InFloorZCm + HoverCm() + HalfHeightCm + 6.f;
	if (P.Z <= EndZ + 1.f) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	Obj.AddObjectTypesToQuery(ECC_Destructible);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyCol), false, GetOwner());
	TArray<FHitResult> Hits;
	W->SweepMultiByObjectType(Hits, P, FVector(P.X, P.Y, EndZ), FQuat::Identity, Obj, FCollisionShape::MakeBox(FVector(Rh, Rh, HalfHeightCm)), Q);
	for (const FHitResult& H : Hits) { if (!XGearCCFlyWalkActor(H.GetActor())) { return true; } }
	return false;
}

'''
s = rep(s, "bool UXGearCCMovement::FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const" + NL, FN + "bool UXGearCCMovement::FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const" + NL)
# FlyFloorBelow / FlyClearAt の枝
s = ins_before(s, "// 🔴 地上の運動と同じ床の読み（SampleFloor = 足元 3 × 3 点）。9 点のうち 5 点以上が床 = 降りられる床", [
    "if (bFlyTune) { return FlyWalkFloor(P, YawDeg, 5, OutZ); }   // 🔴 docs/78 §5z-15: 走れる面だけ",
])
s = ins_before(s, "// その点の足元 9 点が全部床 + 前後左右 3 m の 4 点も床で、高さの差が 0.6 m の内", [
    "if (bFlyTune)",
    "{",
    TAB + "// 🔴 docs/78 §5z-15: 走れる面だけ 9 点 + 前後左右 3 m も走れる面 + 降りる柱に物が無い",
    TAB + "float Zc = 0.f;",
    TAB + "if (!FlyWalkFloor(P, YawDeg, 9, Zc)) { return false; }",
    TAB + "static const float OffT[4][2] = { { 300.f, 0.f }, { -300.f, 0.f }, { 0.f, 300.f }, { 0.f, -300.f } };",
    TAB + "for (int32 i = 0; i < 4; ++i)",
    TAB + "{",
    TAB + TAB + "float Zo = 0.f;",
    TAB + TAB + "if (!FlyWalkFloor(P + FVector(OffT[i][0], OffT[i][1], 0.f), YawDeg, 5, Zo) || FMath::Abs(Zo - Zc) > 60.f) { return false; }",
    TAB + "}",
    TAB + "if (FlyColumnBlocked(P, Zc, FlyBeamMarginCm)) { return false; }",
    TAB + "OutZ = Zc;",
    TAB + "return true;",
    "}",
])
# FlyPointAllowed: 輪の帯
s = ins_after(s, "// 降りに行ってよい点: コアの円の外・盤面の境界の内・敵の拠点の区画の外", [
    "if (bFlyTune && FlyRingBlocked(P)) { return false; }   // 🔴 docs/78 §5z-16: 結晶の輪の帯（入口の外）へは降りに行かない",
])
# 飛行禁止の円の内か（引っ掛かりの網は、コアの円の内では前のとおり働かない）
s = sub_line(s, "const bool bInNoFly = bNoFlyOn && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm;",
             "const bool bInNoFly = bNoFlyOn && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm;",
             "const bool bInNoFly = bNoFlyOn && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm; const bool bInCoreR = bFlyTune && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm;   // 🔴 §5z-15: 飛行禁止はやめたが、落とし口の降下の間は引っ掛かりの網を働かせない（監査 B-3 のまま）")
s = sub_line(s, "FlyStuckT = (!bFlying && !bInNoFly && bDropping && (bFallSupported || DropT > 2.5f)) ? (FlyStuckT + Dt) : 0.f;", "(!bFlying && !bInNoFly && bDropping", "(!bFlying && !bInNoFly && !bInCoreR && bDropping")
# 自動の降下の諦め
s = sub_line(s, "else if (bAutoLand && FlyAutoT > 8.f && Cur.Z > FlyBaseZCm + HoverCm() + HalfHeightCm + 6.f)", "FlyAutoT > 8.f", "FlyAutoT > (bFlyTune ? FlyGiveUpSec : 8.f)")
# 到着の柱の確かめ
s = sub_line(s, "if (bAnyFloor && XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), Cur, Zf, HalfLenCm, HalfWidCm, HalfHeightCm, 10.f)) { bAutoLand = false; FlyGraceT = 0.5f; ++FlyAutoGiveUps; }",
             "XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), Cur, Zf, HalfLenCm, HalfWidCm, HalfHeightCm, 10.f)", "(bFlyTune ? FlyColumnBlocked(Cur, Zf, 10.f) : XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), Cur, Zf, HalfLenCm, HalfWidCm, HalfHeightCm, 10.f))")
# 高さ
s = sub_line(s, "WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + (bFlyDesc ? 0.f : Skill::FlyHeightM * 100.f) + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);",
             "(bFlyDesc ? 0.f : Skill::FlyHeightM * 100.f)", "(bFlyDesc ? 0.f : FlyHNow)")
s = ins_before(s, "WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + (bFlyDesc ? 0.f : FlyHNow) + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);", [
    "const float FlyHNow = bFlyTune ? FlyHeightAtCm(Cur + FVector(Delta.X, Delta.Y, 0.f)) : Skill::FlyHeightM * 100.f;   // 🔴 docs/78 §5z-15: 低空の区域（位置の関数）。切 = 前の定数そのまま",
])
# 輪の帯の押し戻し（飛行禁止の円の押し戻しの後ろ）
s = ins_before(s, "// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し、内向きの速度を消す（サーバーも予測も同じ式）", [
    "// 🔴 docs/78 §5z-16（ビット 4）: 結晶の輪の帯 = 入口 4 つの外では、飛んでいる機体は入れない（来た側の縁へ戻す・縁に沿っては動ける）",
    "if (bFlying && bFlyTune)",
    "{",
    TAB + "const FVector Lr = UpdatedComponent->GetComponentLocation();",
    TAB + "if (FlyRingBlocked(FVector2D(Lr.X, Lr.Y)))",
    TAB + "{",
    TAB + TAB + "const FVector2D Dr(Lr.X - NoFlyCm.X, Lr.Y - NoFlyCm.Y);",
    TAB + TAB + "const float Rn = float(Dr.Size());",
    TAB + TAB + "const float Rp = float(FVector2D(Cur.X - NoFlyCm.X, Cur.Y - NoFlyCm.Y).Size());   // この刻みの始まりの半径",
    TAB + TAB + "const bool bOutSide = (Rp >= FlyRingOutCm - 1.f) || (Rp > FlyRingInCm + 1.f && (Rn - FlyRingInCm) > (FlyRingOutCm - Rn));",
    TAB + TAB + "const float Rt = bOutSide ? FlyRingOutCm : FlyRingInCm;",
    TAB + TAB + "const FVector2D Nr = Dr / FMath::Max(Rn, 1.f);",
    TAB + TAB + "UpdatedComponent->SetWorldLocation(FVector(NoFlyCm.X + Nr.X * Rt, NoFlyCm.Y + Nr.Y * Rt, Lr.Z), false, nullptr, ETeleportType::TeleportPhysics);",
    TAB + TAB + "const float Vn = float(Velocity.X * Nr.X + Velocity.Y * Nr.Y);",
    TAB + TAB + "if ((bOutSide && Vn < 0.f) || (!bOutSide && Vn > 0.f)) { Velocity.X -= Nr.X * Vn; Velocity.Y -= Nr.Y * Vn; }",
    TAB + TAB + "++FlyRingStops;",
    TAB + "}",
    "}",
])
# 網の状態 → 踏み直しの土台
s = sub_line(s, "B.FlyBaseZCm = S.FlyBaseZ; B.FlyEN = S.FlyEN; B.FlyGraceT = S.FlyGraceT; B.LandXCm = S.LandX; B.LandYCm = S.LandY;", "B.LandYCm = S.LandY;", "B.LandYCm = S.LandY; B.FlyAutoT = S.FlyAutoT;")
save("XGearCCMovement.cpp", s)

# ---- Pawn.cpp ----
s = load("XGearCCPawn.cpp")
s = sub_line(s, "Move->bNoFlyOn = true;", "Move->bNoFlyOn = true;", "Move->bFlyTune = (XGearCCCfg::TuneOf(GetWorld()) & 4) != 0;   /* 🔴 docs/78 §5z-15: 配られたビット（両側で同じ）*/ Move->bNoFlyOn = !Move->bFlyTune;   // 低空飛行 = 飛行禁止の円をやめる")
s = ins_after(s, "Move->NoFlyRCm = Skill::FlyNoFlyRM * 100.f;", [
    "Move->FlyLowRCm = Tune::FlyLowRM * 100.f; Move->FlyLowBlendCm = Tune::FlyLowBlendM * 100.f; Move->FlyLowHCm = Tune::FlyLowHeightM * 100.f;",
    "Move->FlyRingInCm = Tune::FlyRingInM * 100.f; Move->FlyRingOutCm = Tune::FlyRingOutM * 100.f; Move->FlyRingHalfDeg = Tune::FlyRingHalfDeg; Move->FlyGiveUpSec = Tune::FlyAutoGiveUpSec;",
])
s = sub_line(s, "NetState.FlyBaseZ = NetOwn.FlyBaseZ; NetState.FlyEN = NetOwn.FlyEN; NetState.FlyGraceT = NetOwn.FlyGraceT; NetState.LandX = NetOwn.LandX; NetState.LandY = NetOwn.LandY;", "NetState.LandY = NetOwn.LandY;", "NetState.LandY = NetOwn.LandY; NetState.FlyAutoT = NetOwn.FlyAutoT;")
s = sub_line(s, "NetState.FlyBaseZ = Move->FlyBaseZCm; NetState.FlyEN = Move->FlyEN; NetState.FlyGraceT = Move->FlyGraceT; NetState.LandX = Move->LandXCm; NetState.LandY = Move->LandYCm;", "NetState.LandY = Move->LandYCm;", "NetState.LandY = Move->LandYCm; NetState.FlyAutoT = Move->FlyAutoT;")
s = sub_line(s, "NetOwn.FlyBaseZ = NetState.FlyBaseZ; NetOwn.FlyEN = NetState.FlyEN; NetOwn.FlyGraceT = NetState.FlyGraceT; NetOwn.LandX = NetState.LandX; NetOwn.LandY = NetState.LandY;", "NetOwn.LandY = NetState.LandY;", "NetOwn.LandY = NetState.LandY; NetOwn.FlyAutoT = NetState.FlyAutoT;")
save("XGearCCPawn.cpp", s)

# ---- Cfg ----
s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 59;", "static int32 GXGearCCTune = 59;", "static int32 GXGearCCTune = 63;")
s = sub_line(s, "static int32 GXGearCCTune = 63;", "段 1d: 16 ジャマーの分身", "段 1d: 16 ジャマーの分身 / 段 1e: 4 低空飛行と着地")
save("XGearCCCfg.cpp", s)

# ---- bot（最小の対応）: 飛ぶ・降りるの半径の決まりを外す（低空の区域では壁を越えられない = 壁が前に在るから飛ぶ、は 97 m より外だけ）----
s = load("XGearCCBotBrain.cpp")
s = sub_line(s, "const bool bWant = !Me.bInOwnBase && Me.Pos.Size() > 52.f && ((M.Objective == ORetreat && Me.HurtAgo < 2.f) || bWallAhead);",
             "Me.Pos.Size() > 52.f && ((M.Objective == ORetreat && Me.HurtAgo < 2.f) || bWallAhead);",
             "Me.Pos.Size() > (bT4 ? 0.f : 52.f) && ((M.Objective == ORetreat && Me.HurtAgo < 2.f) || (bWallAhead && (!bT4 || Me.Pos.Size() > 97.f)));")
s = ins_before(s, "const bool bWant = !Me.bInOwnBase && Me.Pos.Size() > (bT4 ? 0.f : 52.f)", [
    "const bool bT4 = (W.BitsTune & 4) != 0;   // 🔴 docs/78 §5z-15: 低空飛行（コアの近くでも飛べる・低空の区域では壁を越えられない）",
])
s = sub_line(s, "if ((!bWant && M.FlyT >= 2.f) || Me.FlyEn < 25.f || Me.Pos.Size() < 50.f)", "Me.Pos.Size() < 50.f)", "(!bT4 && Me.Pos.Size() < 50.f))")
save("XGearCCBotBrain.cpp", s)

# ---- 台本 28: 直しの後の線（走査 = 0・止まらずに降りる）+ 低空の高さと輪の規則の台本 33 ----
s = load("XGearCCRules.cpp")
T33 = r'''	if (GXGearCCRuleTest == 33 && InPlay())
	{
		// 台本 33（docs/78 §5z-15・§5z-16・低空飛行）: O = オペレーターの bot
		//   ① 東の道（110, 0）から西へ飛ぶ: 97 → 85 m で高さ 12 → 4 m・ハローの梁（r 75〜82 m）の下を通る・東の入口（0°）から内部へ入る（飛行禁止の押し戻し 0）
		//   ② 輪の帯の規則: 点の表（帯の中 × 入口の外 = 止める / 入口の内・帯の外 = 止めない）+ 東側のすき間の方位（35°）へ外から飛ぶ → 輪の外の縁 41.5 m で止まる
		//   ③ 内部（前の飛行禁止の円の中）で飛び始めて、降りる
		AXGearCCPawn* O = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (!O)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 33: オペレーターの bot が居ない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		UXGearCCMovement* M = O->Move;
		static float AltAt = -1.f, HAt[6] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f }, RMin = 1e9f; static int32 NoFly0 = 0, Ring0 = 0, Lands0 = 0, Starts0 = 0; static bool bInFly = false;
		M->bSkillAlt = (AltAt >= 0.f && T >= AltAt && T < AltAt + 0.1f);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const float Rm = float(O->MapXY().Size());
		const float Hm = (float(O->GetActorLocation().Z) - M->FlyBaseZCm - M->HoverCm() - M->HalfHeightCm) / 100.f;   // 船底の、基準の床からの高さ
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(112.f, 0.f), 180.f); O->SetDrive(0.f, 0.f, true);
			AltAt = T + 0.3f; NoFly0 = M->FlyNoFlyHits; Ring0 = M->FlyRingStops;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ①: 盤面 112, 0 から西へ飛ぶ（ビット %d・低空 %d）"), T, RTune, M->bFlyTune ? 1 : 0);
		}
		else if (TestStep == 1)
		{
			M->FlyEN = 100.f;
			if (T >= 4.5f) { O->SetDrive(1.f, 0.f, false); } else { O->SetDrive(0.f, 0.f, true); }
			static const float Rs[6] = { 105.f, 91.f, 78.f, 60.f, 36.f, 20.f };
			for (int32 k = 0; k < 6; ++k) { if (HAt[k] < 0.f && M->bFlying && Rm <= Rs[k]) { HAt[k] = Hm; } }
			if (M->bFlying && Rm < 28.f) { bInFly = true; }
			if (T >= 16.f)
			{
				++TestStep;
				O->SetDrive(0.f, 0.f, true);
				const bool b = M->bFlyTune && HAt[0] > 10.5f && HAt[2] > 3.f && HAt[2] < 5.2f && HAt[3] > 3.f && HAt[3] < 5.2f && bInFly && M->FlyNoFlyHits == NoFly0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ① 高さ（船底・基準の床から）: 105 m で %.1f・91 m で %.1f・78 m（梁の下）で %.1f・60 m で %.1f・36 m（輪）で %.1f・20 m（内部）で %.1f m ｜ 飛んだまま内部へ入った %d・飛行禁止の押し戻し +%d・輪で止めた +%d・今の中心からの距離 %.1f m %s"), T,
				       HAt[0], HAt[1], HAt[2], HAt[3], HAt[4], HAt[5], bInFly ? 1 : 0, M->FlyNoFlyHits - NoFly0, M->FlyRingStops - Ring0, Rm, Ok(b));
				// ② 点の表
				auto Bl = [&](float R, float Deg) { const float A = FMath::DegreesToRadians(Deg); const FVector Wp = UXGearCCBoard::MapToWorld(FVector2D(R * FMath::Cos(A), R * FMath::Sin(A)), 0.f); return M->FlyRingBlocked(FVector2D(Wp.X, Wp.Y)) ? 1 : 0; };
				const int32 B1 = Bl(36.f, 35.f), B2 = Bl(36.f, 325.f), B3 = Bl(36.f, 5.f), B4 = Bl(36.f, 95.f), B5 = Bl(36.f, 180.f), B6 = Bl(50.f, 35.f), B7 = Bl(25.f, 35.f), B8 = Bl(36.f, 135.f);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 33 ② 輪の帯の表（1 = 止める）: 36 m・35° %d / 36 m・325° %d / 36 m・135° %d ｜ 入口: 36 m・5° %d / 95° %d / 180° %d ｜ 帯の外: 50 m・35° %d / 25 m・35° %d %s"),
				       B1, B2, B8, B3, B4, B5, B6, B7, Ok(B1 == 1 && B2 == 1 && B8 == 1 && B3 == 0 && B4 == 0 && B5 == 0 && B6 == 0 && B7 == 0));
				// ② 動き: 35° の方位の 47 m（輪の外）へ、飛んだ姿で置いて中心へ向かう
				const float A35 = FMath::DegreesToRadians(35.f);
				const FVector Wp = UXGearCCBoard::MapToWorld(FVector2D(47.f * FMath::Cos(A35), 47.f * FMath::Sin(A35)), 450.f);
				O->SetActorLocationAndRotation(Wp, FRotator(0.f, UXGearCCBoard::MapYawToWorld(215.f), 0.f), false, nullptr, ETeleportType::TeleportPhysics);
				M->StopNow();
				M->bFlying = true; M->bAutoLand = false; M->bFlyDesc = false; M->bFlyGraced = false; M->FlyGraceT = 0.f; M->bDropping = false;
				M->FlyBaseZCm = float(Wp.Z) - M->FlyLowHCm - M->HoverCm() - M->HalfHeightCm;
				RMin = 1e9f; Ring0 = M->FlyRingStops;
			}
		}
		else if (TestStep == 2)
		{
			M->FlyEN = 100.f;
			O->SetDrive(1.f, 0.f, false);
			RMin = FMath::Min(RMin, Rm);
			if (T >= 20.f)
			{
				++TestStep;
				O->SetDrive(0.f, 0.f, true);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ② 35° のすき間へ外から飛ぶ: 中心にいちばん近づいた %.1f m（輪の外の縁 %.1f m で止まる）・輪で止めた刻み +%d・機体の高さ z %.2f m %s"), T, RMin, M->FlyRingOutCm / 100.f, M->FlyRingStops - Ring0,
				       float(O->GetActorLocation().Z) / 100.f, Ok(RMin >= M->FlyRingOutCm / 100.f - 0.3f && M->FlyRingStops > Ring0));
				// ③ 内部で飛び始める
				M->bFlying = false; M->bAutoLand = false; M->bFlyDesc = false; M->FlyGraceT = 0.f;
				O->PlaceAtLevel(FVector2D(0.f, -22.f), 90.f, -5.9f);
				Starts0 = M->FlyStarts; Lands0 = M->FlyLands; AltAt = T + 0.5f;
			}
		}
		else if (TestStep == 3 && T >= 22.5f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ③ 内部（中心から %.1f m）で飛び始める: 飛んでいる %d・始めた +%d・船底の高さ %.1f m %s"), T, Rm, M->bFlying ? 1 : 0, M->FlyStarts - Starts0, Hm, Ok(M->bFlying && M->FlyStarts == Starts0 + 1 && Hm > 3.f && Hm < 5.2f));
			AltAt = T + 0.3f;   // もう一度 右クリック = 降りる
		}
		else if (TestStep == 4 && T >= 26.f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ③ 内部で降りる: 飛んでいる %d・降りた +%d・やめた %d・戻した %d %s"), T, M->bFlying ? 1 : 0, M->FlyLands - Lands0, M->FlyAutoGiveUps, M->FlyUnstucks, Ok(!M->bFlying && M->FlyLands == Lands0 + 1));
		}
		return true;
	}
'''
s = rep(s, "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()", T33 + "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()")
save("XGearCCRules.cpp", s)
commit()
