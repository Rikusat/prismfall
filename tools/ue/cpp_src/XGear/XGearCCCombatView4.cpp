// XGearCCCombatView4 — P1 VFX 第 3 段（docs/78 §5z-9）: 場の効果（xgear.CCFxSet ≥ 3）。
//   制圧の光・得点の合図・跳ね橋・復帰と出撃・決着・場の息づかい。
//   🔴 見えだけ・網に足す物 0: 読むのは、どの機械にも今 届いている物の変わり目だけ
//      （GameState の CoreOwner / SubOwner / CapTeam / Progress / bCoreContested / ScoreA・B / Phase / Winner / BridgeFallTime・機体の bDead・橋の今の角）。
//   🔴 色: 持ち主・勝った側が読める物（制圧した・進み・得点・復帰・決着）= そのチームの色。場そのものの光（中立に戻った・争い・橋・漂う粒）= 琥珀と石の色（青と赤を使わない）。
//   🔴 敵の機体に付く物（復帰・出撃）は、見通しの門（XGearCCVfx::FoeSeen）と透明の門（IsLookGone）を通す。拠点・橋は全員に見えている物 = 門は要らない。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCBoard.h"
#include "XGearCCExt.h"
#include "XGearCCGameState.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "NiagaraComponent.h"   // 🔴 tune9 段 1（docs/78 §5z-35）: コアの粒の数え（[CC-MOTE]）
#include "NiagaraSystem.h"
#include "RHI.h"   // 🔴 tune9 段 1: [CC-MOTE] の GPU の時間（RHIGetGPUFrameCycles）

#if !UE_BUILD_SHIPPING
// 撮る・確かめる口: 場の効果を 1 つだけ出す（規則は動かさない）。十の位 = 拠点（0 コア・1〜2 副拠点）・一の位 = 1 取った（味方）/ 2 取った（相手）/ 3 中立に戻った / 4 得点の節目 / 5 リードの入れ替わり / 6 決着（味方の勝ち）/ 7 決着（相手の勝ち）/ 8 制圧の進み / 9 争い
static int32 GXGearCCFxFieldTest = 0;
static FAutoConsoleVariableRef CVarXGearCCFxFieldTest(TEXT("xgear.CCFxFieldTest"), GXGearCCFxFieldTest, TEXT("CC 場の効果を 1 つだけ出す（確かめ用・出したら 0 に戻る）。十の位 = 拠点・一の位 = 種類（1〜9）"), ECVF_Cheat);
#endif
// 🔴 tune9 段 1（Ric 2026-12-13 09:35・docs/78 §5z-35「コアクリスタル内での煌めき演出の削除」）: 場の息づかい（Fd_Mote = 漂う琥珀の粒）をコアの近くで出さない
static int32 GXGearCCCoreMote = 0, GXGearCCMoteLog = 0;
static FAutoConsoleVariableRef CVarXGearCCCoreMote(TEXT("xgear.CCCoreMote"), GXGearCCCoreMote, TEXT("CC tune9（docs/78 §5z-35・§5z-36）: コアの近くの場の息づかい。0 = 漂う粒（Fd_Mote）も拠点の脈（Fd_Breath = 琥珀の床の輪 + 昇る粒 14）も出さない（既定 = Ric 2026-12-13）/ 1 = 両方 出す（前）/ 2 = 漂う粒だけ 出す / 3 = 脈だけ 出す。副拠点の近くは前のまま"));
// 🔴 tune9 段 2（docs/78 §5z-36 の 2）: 値 → 漂う粒・脈（1 = 前の両方は値の意味を変えない = RUNBOOK の「xgear.CCCoreMote 1 = 前」のまま）
static bool CoreMoteOn() { return GXGearCCCoreMote == 1 || GXGearCCCoreMote == 2; }
static bool CoreBreathOn() { return GXGearCCCoreMote == 1 || GXGearCCCoreMote == 3; }
static FAutoConsoleVariableRef CVarXGearCCMoteLog(TEXT("xgear.CCMoteLog"), GXGearCCMoteLog, TEXT("CC tune9 計器: 1 = 1 秒ごとに [CC-MOTE]（動いている漂う粒の部品の数・粒の数の上限 = 部品 × 14・カメラからコアまで）"), ECVF_Cheat);   // 診断だけ

namespace
{
	// 盤面の XY の真上から下へ引いて、最初に当たる面（拠点の結晶の頂・床）
	FVector TopAt(UWorld* W, const FVector2D& WorldXY, float FromCm = 9000.f, float ToCm = -4000.f)
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult H;
		const FVector A(WorldXY.X, WorldXY.Y, FromCm), B(WorldXY.X, WorldXY.Y, ToCm);
		if (W->LineTraceSingleByObjectType(H, A, B, Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCFx4Top), false))) { return FVector(H.ImpactPoint); }
		return FVector(WorldXY.X, WorldXY.Y, 0.f);
	}
	const FRotator UpRot4(90.f, 0.f, 0.f);
}

void AXGearCCCombatView::TickFx4(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TickFx4);
	UWorld* W = GetWorld();
	if (!W || !XGearCCFx2::On(W, 3)) { FdInit = false; FdInitT = -1.f; return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
	if (!GS || !Bd) { return; }
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	const float Now = W->GetTimeSeconds();
	const int8 Own[3] = { GS->CoreOwner, GS->SubOwner0, GS->SubOwner1 };
	const int8 Cap[3] = { GS->CoreCapTeam, GS->SubCapTeam0, GS->SubCapTeam1 };
	const float Prog[3] = { GS->CoreProgress, GS->SubProgress0, GS->SubProgress1 };
	const int32 StA = FMath::FloorToInt(GS->ScoreA / 50.f), StB = FMath::FloorToInt(GS->ScoreB / 50.f);

	if (!FdInit)
	{
		// 盤面の見え（当たりの在る床と結晶）が立つまで待つ = コアの真上から引いて何かに当たるまで（網の監査 第 3 段 判-B: クライアントで先に走ると、拠点の高さが試合じゅう 0 のままになる）。10 秒 待っても当たらなければ進む
		if (FdInitT < 0.f) { FdInitT = Now; }
		{
			FVector2D C0 = FVector2D::ZeroVector;
			for (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT("core")) { C0 = S.P; break; } }
			const FVector Cw0 = UXGearCCBoard::MapToWorld(C0);
			FCollisionObjectQueryParams Obj0; Obj0.AddObjectTypesToQuery(ECC_WorldStatic);
			FHitResult H0;
			const bool bHit0 = W->LineTraceSingleByObjectType(H0, FVector(Cw0.X, Cw0.Y, 9000.f), FVector(Cw0.X, Cw0.Y, -4000.f), Obj0, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCFx4Init), false));
			if (!bHit0 && Now - FdInitT < 10.f) { return; }
		}
		// 最初の刻み: 今の状態を覚えるだけ（途中から見始めた時に、済んだ出来事を出さない）
		FdInit = true;
		FdSites.Reset();
		FdFloor.Reset();
		FVector2D Core = FVector2D::ZeroVector;
		TArray<FVector2D> Subs;
		for (const FXGearCCSite& S : Bd->Sites)
		{
			if (S.Kind == TEXT("core")) { Core = S.P; }
			else if (S.Kind == TEXT("sub") && Subs.Num() < 2) { Subs.Add(S.P); }
		}
		const FVector Cw = UXGearCCBoard::MapToWorld(Core);
		// 頂 = 真ん中の真上から最初に当たる面（遠くからの合図）/ 床 = 真ん中から 9 m 横の床（区画の中・真ん中の結晶を避ける）
		// 🔴 r2 の下見: 真上から引いた「頂」は結晶のてっぺん（数十 m 上）= 追いカメラの視界の上の外で、得点とリードの光の柱が 1 つも写らなかった。
		//    → 拠点の効果は床の高さ（盤面の基準 z = 0）から立ち上げる。区画の床 = 3 m の高さから下へ引く（中の層の床にも当たる）
		FdSites.Add(FVector(Cw.X, Cw.Y, 0.f));
		FdFloor.Add(TopAt(W, FVector2D(Cw.X, Cw.Y - 900.f), 300.f, -1200.f));
		for (const FVector2D& Sp : Subs) { const FVector Sw = UXGearCCBoard::MapToWorld(Sp); FdSites.Add(FVector(Sw.X, Sw.Y, 0.f)); FdFloor.Add(TopAt(W, FVector2D(Sw.X, Sw.Y - 900.f), 300.f, -1200.f)); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 場の効果の拠点: %d 個・コアの床 z %.0f cm・副拠点の床 z %.0f / %.0f cm"), FdSites.Num(), FdFloor[0].Z, FdFloor.Num() > 1 ? FdFloor[1].Z : 0.0, FdFloor.Num() > 2 ? FdFloor[2].Z : 0.0);
		for (int32 i = 0; i < 3; ++i) { FdOwner[i] = Own[i]; FdCapNext[i] = 0.f; }
		FdStep[0] = StA; FdStep[1] = StB;
		FdLead = (GS->ScoreA > GS->ScoreB + 0.5f) ? 0 : ((GS->ScoreB > GS->ScoreA + 0.5f) ? 1 : -1);
		FdPhase = uint8(GS->Phase);
		FdBridge.Reset();
		FdDead.Reset();
		FdBack.Reset();
		FdMoteNext = Now + 1.f;
		return;
	}

	// 自分の近くの床の点（カメラの前 16 m）= 拠点が遠い・見えない時にも、場の出来事が自分の周りで分かる
	FVector CamN = FVector::ZeroVector; FRotator RotN = FRotator::ZeroRotator;
	if (APlayerController* PCn = W->GetFirstPlayerController()) { PCn->GetPlayerViewPoint(CamN, RotN); }
	auto NearPt = [&]() -> FVector
	{
		const FVector Fn = CamN + FRotator(0.f, RotN.Yaw, 0.f).Vector() * 1600.f;
		return TopAt(W, FVector2D(Fn.X, Fn.Y), float(CamN.Z) + 100.f, float(CamN.Z) - 1500.f) + FVector(0.f, 0.f, 30.f);
	};

#if !UE_BUILD_SHIPPING
	if (GXGearCCFxFieldTest != 0 && FdSites.Num() > 0)
	{
		const int32 Tt = GXGearCCFxFieldTest;
		GXGearCCFxFieldTest = 0;
		const FVector Pt = FdSites[FMath::Clamp(Tt / 10, 0, FdSites.Num() - 1)] + FVector(0.f, 0.f, 10.f);
		const FVector Pfl = FdFloor[FMath::Clamp(Tt / 10, 0, FdFloor.Num() - 1)] + FVector(0.f, 0.f, 40.f);
		switch (Tt % 10)
		{
		case 1: XGearCCFx2::Field(W, TEXT("Fd_Capture"), Pt, UpRot4, true, 0); XGearCCFx2::Field(W, TEXT("Fd_Zone"), Pfl, UpRot4, true, 0); break;
		case 2: XGearCCFx2::Field(W, TEXT("Fd_Capture"), Pt, UpRot4, false, 0); XGearCCFx2::Field(W, TEXT("Fd_Zone"), Pfl, UpRot4, false, 0); break;
		case 3: XGearCCFx2::Field(W, TEXT("Fd_Lost"), Pt, UpRot4, true, 1); XGearCCFx2::Field(W, TEXT("Fd_ZoneLost"), Pfl, UpRot4, true, 1); break;
		case 4: XGearCCFx2::Field(W, TEXT("Fd_Score"), Pt + FVector(0.f, 0.f, 30.f), UpRot4, true, 4); XGearCCFx2::Field(W, TEXT("Fd_NearScore"), NearPt(), UpRot4, true, 4); break;
		case 5: XGearCCFx2::Field(W, TEXT("Fd_Lead"), Pt + FVector(0.f, 0.f, 30.f), UpRot4, true, 5); XGearCCFx2::Field(W, TEXT("Fd_NearLead"), NearPt(), UpRot4, true, 5); break;
		case 6: case 7:
		{
			XGearCCFx2::Field(W, TEXT("Fd_End"), Pt, UpRot4, (Tt % 10) == 6, 10);
			FVector CamE = FVector::ZeroVector; FRotator RotE = FRotator::ZeroRotator;
			if (APlayerController* PCe = W->GetFirstPlayerController()) { PCe->GetPlayerViewPoint(CamE, RotE); }
			const FVector Fe = CamE + FRotator(0.f, RotE.Yaw, 0.f).Vector() * 2000.f;
			XGearCCFx2::Field(W, TEXT("Fd_ZoneEnd"), TopAt(W, FVector2D(Fe.X, Fe.Y), float(CamE.Z) + 100.f, float(CamE.Z) - 1500.f) + FVector(0.f, 0.f, 30.f), UpRot4, (Tt % 10) == 6, 10);
			break;
		}
		case 8: XGearCCFx2::Field(W, TEXT("Fd_CapTick"), Pt, UpRot4, true, 2); break;
		case 9: XGearCCFx2::Field(W, TEXT("Fd_Contest"), Pt, UpRot4, true, 3); break;
		default: break;
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 場の効果の確かめの口: %d（拠点 %d・頂 z %.0f cm）"), Tt, Tt / 10, Pt.Z);
	}
#endif

	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_Capture");
	// ---- 1. 制圧（取った・中立に戻った・進んでいる・争っている）----
	for (int32 i = 0; i < FdSites.Num() && i < 3; ++i)
	{
		const FVector P = FdSites[i] + FVector(0.f, 0.f, 10.f);
		if (Own[i] != FdOwner[i])
		{
			const FVector Pf = FdFloor[i] + FVector(0.f, 0.f, 40.f);
			if (Own[i] >= 0) { XGearCCFx2::Field(W, TEXT("Fd_Capture"), P, UpRot4, int32(Own[i]) == Lt, 0); XGearCCFx2::Field(W, TEXT("Fd_Zone"), Pf, UpRot4, int32(Own[i]) == Lt, 0); }
			else { XGearCCFx2::Field(W, TEXT("Fd_Lost"), P, UpRot4, true, 1); XGearCCFx2::Field(W, TEXT("Fd_ZoneLost"), Pf, UpRot4, true, 1); }
			// 拠点から 30 m より遠くに居る時は、自分の周りにも（拠点の所の光は遠くからは小さい）
			if (FVector::DistSquared2D(FdFloor[i], CamN) > FMath::Square(3000.0))
			{
				if (Own[i] >= 0) { XGearCCFx2::Field(W, TEXT("Fd_NearCap"), NearPt(), UpRot4, int32(Own[i]) == Lt, 0); }
				else { XGearCCFx2::Field(W, TEXT("Fd_NearLost"), NearPt(), UpRot4, true, 1); }
			}
			FdOwner[i] = Own[i];
		}
		if (Cap[i] >= 0 && Now >= FdCapNext[i])
		{
			FdCapNext[i] = Now + FMath::Lerp(0.90f, 0.40f, FMath::Clamp(Prog[i], 0.f, 1.f));   // 進むほど間が詰まる（等間隔にしない）
			XGearCCFx2::Field(W, TEXT("Fd_CapTick"), P, UpRot4, int32(Cap[i]) == Lt, 2);
			XGearCCFx2::Field(W, TEXT("Fd_ZoneTick"), FdFloor[i] + FVector(0.f, 0.f, 40.f), UpRot4, int32(Cap[i]) == Lt, 2);
		}
	}
	if (GS->bCoreContested && FdSites.Num() > 0 && Now >= FdContestNext)
	{
		FdContestNext = Now + 0.6f;
		XGearCCFx2::Field(W, TEXT("Fd_Contest"), FdSites[0] + FVector(0.f, 0.f, 10.f), UpRot4, true, 3);
	}

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_Score");
	// ---- 2. 得点の節目（50 P ごと）・リードの入れ替わり ----
	if (FdSites.Num() > 0)
	{
		const FVector Pc = FdSites[0] + FVector(0.f, 0.f, 10.f);
		if (StA > FdStep[0]) { XGearCCFx2::Field(W, TEXT("Fd_Score"), Pc, UpRot4, Lt == 0, 4); XGearCCFx2::Field(W, TEXT("Fd_NearScore"), NearPt(), UpRot4, Lt == 0, 4); }
		if (StB > FdStep[1]) { XGearCCFx2::Field(W, TEXT("Fd_Score"), Pc, UpRot4, Lt == 1, 4); XGearCCFx2::Field(W, TEXT("Fd_NearScore"), NearPt(), UpRot4, Lt == 1, 4); }
		FdStep[0] = StA; FdStep[1] = StB;
		const int32 Lead = (GS->ScoreA > GS->ScoreB + 0.5f) ? 0 : ((GS->ScoreB > GS->ScoreA + 0.5f) ? 1 : FdLead);
		if (Lead != FdLead)
		{
			if (FdLead >= 0 && GS->Phase != EXGearCCPhase::PreMatch && GS->Phase != EXGearCCPhase::Ended) { XGearCCFx2::Field(W, TEXT("Fd_Lead"), Pc, UpRot4, Lead == Lt, 5); XGearCCFx2::Field(W, TEXT("Fd_NearLead"), NearPt(), UpRot4, Lead == Lt, 5); }
			FdLead = Lead;
		}
	}

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_Bridge");
	// ---- 3. 跳ね橋（倒れている間の軋み・倒れ切った瞬間の塵）----
	{
		const int32 Nb = XGearCCExt::NumBridges();
		if (FdBridge.Num() != Nb) { FdBridge.Init(-1.f, Nb); }
		bool bCreak = false;
		for (int32 b = 0; b < Nb; ++b)
		{
			const float Up = XGearCCExt::BridgeUpFrac(b);
			if (Up < 0.f) { continue; }
			const float Prev = FdBridge[b];
			FdBridge[b] = Up;
			if (Prev < 0.f) { continue; }
			FVector2D Piv, Dir; float LenCm = 0.f, HalfW = 0.f;
			if (!XGearCCExt::BridgeFallFrame(b, Piv, Dir, LenCm, HalfW)) { continue; }
			if (Prev > 0.02f && Up <= 0.02f)
			{
				// 倒れ切った: 先と真ん中に塵（石の重さ = 長く残る）
				// 高さ = 倒れ切った葉の下面（真上から引くと、橋の上の門や塔の頂に当たった = 2 度目の撮影で塵が空に出た）
				for (const float Ak : { 0.94f, 0.45f, 0.20f, 0.06f })   // 橋は長い（177 m）= 根元の近く（10 m・35 m）にも塵
				{
					const FVector2D Xy = Piv + Dir * (LenCm * Ak);
					const float Lz = XGearCCExt::BridgeLeafZCm(b, LenCm * Ak, 0.f);
					const FVector Pb = (FMath::Abs(Lz) < 3000.f) ? FVector(Xy.X, Xy.Y, Lz + 90.f) : FVector(Xy.X, Xy.Y, 90.f);
					UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 橋 %d が倒れ切った: 塵の位置 (%.0f, %.0f, %.0f) cm・葉の下面 z %.0f・長さ %.0f cm"), b, Pb.X, Pb.Y, Pb.Z, Lz, LenCm);
					XGearCCFx2::Field(W, TEXT("Fd_Bridge_Land"), Pb, UpRot4, true, 6);
				}
			}
			else if (Up > 0.02f && Up < Prev - 0.0001f && Now >= FdCreakNext)
			{
				// 倒れている間: 軸の所から塵と火花が落ちる
				bCreak = true;
				const float Cz = XGearCCExt::BridgeLeafZCm(b, 60.f, 0.f);
				const FVector2D Cxy = Piv + Dir * 60.f;
				XGearCCFx2::Field(W, TEXT("Fd_Bridge_Creak"), (FMath::Abs(Cz) < 3000.f) ? FVector(Cxy.X, Cxy.Y, Cz + 260.f) : FVector(Cxy.X, Cxy.Y, 260.f), UpRot4, true, 7);
			}
		}
		if (bCreak) { FdCreakNext = Now + 1.1f; }
	}

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_Pawns");
	// ---- 4. 復帰（倒れていた機体が戻った）・出撃（秒読みが終わった）----
	const bool bSortie = FdPhase == uint8(EXGearCCPhase::PreMatch) && GS->Phase == EXGearCCPhase::Playing;
	int32 NSortieAdd = 0;
	for (AXGearCCPawn* P : FrPawns)
	{
		bool* Was = FdDead.Find(P);
		const bool bBack = Was && *Was && !P->bDead;
		if (!Was) { FdDead.Add(P, P->bDead); } else { *Was = P->bDead; }
		if (!(bBack || bSortie) || P->bDead) { continue; }
		// 🔴 戻った刻みには出さない（網の監査 第 3 段 直-1）: 離れたクライアントでは、ほかの機体の姿は 0.1 秒 遅れて置かれる = 戻った刻みの位置は「倒れた所」。
		//    → 0.22 秒後に、その時の位置・透明・見通しで決めて出す（1 台・親でも同じ道 = 機械で見えを分けない）
		FFdBack Bk; Bk.P = P; Bk.At = Now + (bBack ? 0.14f : 0.f);   // クライアントの他機の姿の遅れ = 0.1 秒（0.22 秒は「現れた後の飾り」に見えた = r2） Bk.Slot = bBack ? 8 : 9;
		FdBack.Add(Bk);
		if (!bBack) { ++NSortieAdd; }
	}
	for (int32 i = FdBack.Num() - 1; i >= 0; --i)
	{
		if (Now < FdBack[i].At) { continue; }
		AXGearCCPawn* P = FdBack[i].P.Get();
		const int32 Sl = FdBack[i].Slot;
		FdBack.RemoveAtSwap(i);
		if (!P || P->bDead || P->IsLookGone()) { continue; }
		XGearCCCfg::NoMeNote(W, 7, P->Team, !(XGearCCCfg::LocalUnknown(W) || P->Team != Lt));
		if ((XGearCCCfg::LocalUnknown(W) || P->Team != Lt) && !XGearCCVfx::FoeSeen(W, P, Lt)) { continue; }   // 🔴 RI1 段 3（C-458）
		const FVector Fl = TopAt(W, FVector2D(P->GetActorLocation().X, P->GetActorLocation().Y), float(P->GetActorLocation().Z) + 60.f, float(P->GetActorLocation().Z) - 600.f);
		XGearCCFx2::Field(W, TEXT("Fd_Respawn"), Fl + FVector(0.f, 0.f, 6.f), UpRot4, P->Team == Lt, Sl);
	}
	for (auto It = FdDead.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_End");
	// ---- 5. 決着（勝った側の色・コアの上）----
	if (GS->Phase == EXGearCCPhase::Ended && FdPhase != uint8(EXGearCCPhase::Ended) && FdSites.Num() > 0)
	{
		const FVector Pe = FdSites[0] + FVector(0.f, 0.f, 10.f);
		if (GS->Winner == 0 || GS->Winner == 1)
		{
			XGearCCFx2::Field(W, TEXT("Fd_End"), Pe, UpRot4, int32(GS->Winner) == Lt, 10);
			// 自分の居る所の周りにも（コアが見えない所に居ても決着が分かる）= カメラの前 14 m の床
			FVector CamE = FVector::ZeroVector; FRotator RotE = FRotator::ZeroRotator;
			if (APlayerController* PCe = W->GetFirstPlayerController()) { PCe->GetPlayerViewPoint(CamE, RotE); }
			const FVector Fe = CamE + FRotator(0.f, RotE.Yaw, 0.f).Vector() * 2000.f;
			XGearCCFx2::Field(W, TEXT("Fd_ZoneEnd"), TopAt(W, FVector2D(Fe.X, Fe.Y), float(CamE.Z) + 100.f, float(CamE.Z) - 1500.f) + FVector(0.f, 0.f, 30.f), UpRot4, int32(GS->Winner) == Lt, 10);
		}
		else { XGearCCFx2::Field(W, TEXT("Fd_Lost"), Pe, UpRot4, true, 10); }
	}
	if (FdPhase != uint8(GS->Phase))
	{
		// 証人の行（相の変わり目ごとに 1 行）= 本物の試合で出撃と決着の効果の枝を通ったか
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 場: 相 %d → %d ｜ 出撃の効果の予約 %d 機・決着 %s（勝ち %d）"), int32(FdPhase), int32(GS->Phase), NSortieAdd,
		       (GS->Phase == EXGearCCPhase::Ended) ? TEXT("出した") : TEXT("-"), int32(GS->Winner));
	}
	FdPhase = uint8(GS->Phase);

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx4_Breath");
	// ---- 6. 場の息づかい（拠点の上に漂う琥珀の粒・1.6 秒ごと・カメラから 140 m の内だけ）----
	if (Now >= FdMoteNext)
	{
		FdMoteNext = Now + 1.2f;
		FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
		if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
		// 拠点から 110 m の内に居る時、自分の前 12 m の辺りに漂う（拠点の真上に置いた粒は、60 m 先で 1〜2 画素だった = r1 で写らなかった）
		bool bNearSite = false;
		// 🔴 tune9 段 1（docs/78 §5z-35）: 拠点の一覧の 0 番 = コアを外す（xgear.CCCoreMote 1 = 前 = コアでも出す）。副拠点（1 番から）は前のまま
		for (int32 Si = CoreMoteOn() ? 0 : 1; Si < FdFloor.Num(); ++Si) { if (FVector::DistSquared2D(FdFloor[Si], CamP) <= FMath::Square(11000.0)) { bNearSite = true; break; } }   // 🔴 段 2: 漂う粒だけの口
		const UXGearCCBoard* BdM = UXGearCCBoard::Get(W);
		const double CoreKeepR = 100.0 * double((BdM ? BdM->ZoneRM : 20.f) + 15.f);   // コアの区画の半径 + 15 m の内 = 出さない（盤面 A は副拠点がコアから 100 m = 一覧から外すだけでは残る）
		const bool bCamInCore = !CoreMoteOn() && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], CamP) <= CoreKeepR * CoreKeepR;
		if (bCamInCore) { bNearSite = false; }
		if (bNearSite)
		{
			// 3 か所（前 9〜19 m・左右へ振る）= 1 点から湧いた塊に見せない。乱数は使わない（時刻で回す）
			const FVector Fw = FRotator(0.f, CamR.Yaw, 0.f).Vector(), Rt(-Fw.Y, Fw.X, 0.f);
			for (int32 m = 0; m < 2; ++m)
			{
				const float Ph = Now * 0.83f + float(m) * 3.1416f;
				const FVector Mp = CamP + Fw * (1400.f + 500.f * FMath::Sin(Ph * 1.7f)) + Rt * (900.f * FMath::Sin(Ph));
				if (!CoreMoteOn() && FdSites.Num() > 0 && FVector::DistSquared2D(FdSites[0], Mp) <= CoreKeepR * CoreKeepR) { continue; }   // 🔴 tune9 段 1: 粒の出る点がコアの近く = 出さない
				XGearCCFx2::Field(W, TEXT("Fd_Mote"), FVector(Mp.X, Mp.Y, CamP.Z - 60.f + 120.f * FMath::Cos(Ph * 1.3f)), UpRot4, true, 11);
			}
		}
		// 拠点のゆっくりした脈（3.6 秒ごと・カメラから 140 m の内の拠点）
		if (Now >= FdBreathNext)
		{
			FdBreathNext = Now + 1.8f;   // r4: 3.6 秒ごとでは 2 秒の場面に 1 回も写らなかった
			for (int32 Si = CoreBreathOn() ? 0 : 1; Si < FdFloor.Num(); ++Si) { const FVector& S = FdFloor[Si]; if (FVector::DistSquared2D(S, CamP) <= FMath::Square(14000.0)) { XGearCCFx2::Field(W, TEXT("Fd_Breath"), S + FVector(0.f, 0.f, 40.f), UpRot4, true, 11); } }   // 🔴 tune9 段 1（docs/78 §5z-35）: コアの拠点（0 番）の脈 = 琥珀の輪 + 星形の粒（コアの中）を出さない。副拠点は前のまま
		}
	}
	if (GXGearCCMoteLog != 0)
	{
		// 🔴 tune9 段 1 の計器（docs/78 §5z-35）: 動いている漂う粒の部品の数（Fd_Mote の資産の部品）= 粒の数の上限は部品 × 14（1 部品 = 14 粒を 1 回出して 2.5〜4 秒）
		static double MoteLogAt = -10.0;
		static double MoteFrSum = 0.0, MoteGpuSum = 0.0, MoteFrMax = 0.0; static int32 MoteFrN = 0;
		MoteFrSum += double(Dt) * 1000.0; MoteGpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); MoteFrMax = FMath::Max(MoteFrMax, double(Dt) * 1000.0); ++MoteFrN;
		if (Now < MoteLogAt - 1.0) { MoteLogAt = -10.0; }   // 世界を開き直した（時計が 0 へ戻る）
		if (Now - MoteLogAt >= 1.0)
		{
			MoteLogAt = Now;
			int32 NMote = 0, NBreath = 0, NAll = 0;
			for (TObjectIterator<UNiagaraComponent> It; It; ++It)
			{
				if (It->GetWorld() != W || !It->IsActive()) { continue; }
				++NAll;
				if (const UNiagaraSystem* Sy = It->GetAsset()) { if (Sy->GetName().Contains(TEXT("Fd_Mote"))) { ++NMote; } else if (Sy->GetName().Contains(TEXT("Fd_Breath"))) { ++NBreath; } }
			}
			FVector CamL = FVector::ZeroVector; FRotator CamLR = FRotator::ZeroRotator;
			if (APlayerController* PCl = W->GetFirstPlayerController()) { PCl->GetPlayerViewPoint(CamL, CamLR); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-MOTE] t=%.1f 漂う粒の部品 %d（粒 ≤ %d）・脈の部品 %d（粒 ≤ %d）・動いている Niagara の部品 %d ｜ カメラからコアまで %.1f m・コアの粒 %s ｜ この 1 秒: フレーム %d・平均 %.2f ms（最大 %.1f）・GPU %.2f ms"), Now, NMote, NMote * 14, NBreath, NBreath * 14, NAll,
			       FdSites.Num() > 0 ? float(FVector::Dist2D(FdSites[0], CamL)) / 100.f : -1.f, (GXGearCCCoreMote == 1) ? TEXT("漂う粒と脈を出す（前）") : (GXGearCCCoreMote == 2) ? TEXT("漂う粒だけ出す") : (GXGearCCCoreMote == 3) ? TEXT("脈だけ出す") : TEXT("出さない（既定）"),
			       MoteFrN, MoteFrN > 0 ? MoteFrSum / MoteFrN : 0.0, MoteFrMax, MoteFrN > 0 ? MoteGpuSum / MoteFrN : 0.0);
			MoteFrSum = 0.0; MoteGpuSum = 0.0; MoteFrMax = 0.0; MoteFrN = 0;
		}
	}
	TRACE_CPUPROFILER_EVENT_MANUAL_END();
}
