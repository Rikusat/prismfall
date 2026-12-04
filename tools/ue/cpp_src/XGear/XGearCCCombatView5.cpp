// XGearCCCombatView5 — 素材の回（docs/78 §5z-10・C-371）: 専用のメッシュで出す効果（xgear.CCFxSet ≥ 5）。
//   🔴 見えだけ・網に足す物 0: 読むのは全員に届いている欄（AltBits・AltYaw8）と、手元の見せ弾の当たり。当たり・ダメージ・機体の動きは変えない。
//   ディフェンダーの膜（右クリック）= 六角の蜂の巣の目が並ぶ、丸く張り出した盾（SM_X2_HexShield・M_X2_HexShield_A / _F）。
//     形 = 機体の中心の球の一部（半径 2.05 m・弦 3.4 m = 前の板の幅）・左右は照準の向き ±55° = サーバーが当たりを 70% 減らす角（XGearCC::Alt::BarrierHalfDeg）と同じ = 見え = 判定。
//     張る = 目が中心から外へ順に組み上がる（0.30 秒・行き過ぎて戻る）/ 解く = 外から中心へ縮んで消える（0.16 秒）/ 被弾 = 当たった点から波紋が走る（材）。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

bool AXGearCCCombatView::TickX2Shields(float Dt, const TArray<const AXGearCCPawn*>& BarrierV)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X2Shields);
	UWorld* W = GetWorld();
	const bool bOn = W && XGearCCFx2::On2(W, 2);
	if (!bOn)
	{
		if (X2Shields.Num() > 0)
		{
			for (const FX2Shield& S : X2Shields) { if (X2ShieldPool.IsValidIndex(S.Comp) && X2ShieldPool[S.Comp]) { X2ShieldPool[S.Comp]->SetVisibility(false); } }
			X2Shields.Reset();
		}
		return false;
	}
	if (X2ShieldLoad == 0)
	{
		X2ShieldMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX2/SM_X2_HexShield.SM_X2_HexShield"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldMatA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X2_HexShield_A.M_X2_HexShield_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X2_HexShield_F.M_X2_HexShield_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldLoad = (X2ShieldMesh && X2ShieldMatA && X2ShieldMatF) ? 1 : -1;
		if (X2ShieldLoad < 0) { UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 六角の盾の資産が無い（SM_X2_HexShield %d・M_X2_HexShield_A %d・_F %d）= 前の板で出す・content の工程 30 を回す"), X2ShieldMesh ? 1 : 0, X2ShieldMatA ? 1 : 0, X2ShieldMatF ? 1 : 0); }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 六角の盾の資産を読んだ（面 %d）"), X2ShieldMesh->GetNumTriangles(0)); }
	}
	if (X2ShieldLoad < 0) { return false; }
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	for (FX2Shield& S : X2Shields) { S.bSeen = false; }
	for (const AXGearCCPawn* Bp : BarrierV)
	{
		FX2Shield* E = X2Shields.FindByPredicate([&](const FX2Shield& S) { return S.P.Get() == Bp; });
		if (!E)
		{
			int32 Ci = -1;
			UStaticMeshComponent* C = TakeComp(X2ShieldPool, Ci, 10);
			if (!C || Ci < 0) { continue; }
			while (X2ShieldMids.Num() <= Ci) { X2ShieldMids.Add(nullptr); X2ShieldMidTeam.Add(-1); }
			C->SetStaticMesh(X2ShieldMesh);
			C->SetVisibility(true);   // 器の空きの印 = 見えていない事 → すぐ見える側へ
			FX2Shield N;
			N.P = Bp; N.Comp = Ci;
			X2Shields.Add(N);
			E = &X2Shields.Last();
			++NX2ShieldUp;
		}
		E->bSeen = true;
		E->Yaw = float(Bp->AltYaw8) * 360.f / 256.f;
		E->Loc = Bp->GetActorLocation() + FVector(0.f, 0.f, 30.f);
		E->bAlly = Bp->Team == Lt;
		E->bOwn = Bp->IsLocallyControlled() && Bp->IsPlayerControlled();
	}
	for (int32 i = X2Shields.Num() - 1; i >= 0; --i)
	{
		FX2Shield& S = X2Shields[i];
		UStaticMeshComponent* C = X2ShieldPool.IsValidIndex(S.Comp) ? X2ShieldPool[S.Comp].Get() : nullptr;
		const AXGearCCPawn* P = S.P.Get();
		const bool bGone = !P || P->bDead || P->IsLookGone();
		if (!S.bSeen && !bGone) { S.Loc = P->GetActorLocation() + FVector(0.f, 0.f, 30.f); }   // 解く間も機体に付いて動く
		S.Open = S.bSeen ? FMath::Min(1.f, S.Open + Dt / 0.30f) : FMath::Max(0.f, S.Open - Dt / 0.16f);
		if (!C || (!S.bSeen && (S.Open <= 0.f || bGone)))
		{
			if (C) { C->SetVisibility(false); }
			X2Shields.RemoveAtSwap(i);
			continue;
		}
		const int8 Want = S.bAlly ? 1 : 0;
		if (!X2ShieldMids[S.Comp] || X2ShieldMidTeam[S.Comp] != Want)
		{
			X2ShieldMids[S.Comp] = UMaterialInstanceDynamic::Create(S.bAlly ? X2ShieldMatA.Get() : X2ShieldMatF.Get(), this);
			X2ShieldMidTeam[S.Comp] = Want;
			C->SetMaterial(0, X2ShieldMids[S.Comp]);
			S.HitSerial = MAX_uint32;
		}
		UMaterialInstanceDynamic* M = X2ShieldMids[S.Comp];
		C->SetWorldLocationAndRotation(S.Loc, FRotator(0.f, S.Yaw, 0.f));
		if (M)
		{
			M->SetScalarParameterValue(TEXT("Open"), S.Open);
			M->SetScalarParameterValue(TEXT("OwnK"), S.bOwn ? 0.55f : 1.f);   // 持ち主の画面 = 盾ごしに敵と照準を読む = 面も線も薄く
			FLinearColor H[4];
			const uint32 Ser = XGearCCFx2::ShieldHits(P, H);
			if (Ser != S.HitSerial)
			{
				S.HitSerial = Ser;
				static const TCHAR* Hn[4] = { TEXT("Hit0"), TEXT("Hit1"), TEXT("Hit2"), TEXT("Hit3") };
				for (int32 k = 0; k < 4; ++k) { M->SetVectorParameterValue(Hn[k], H[k]); }
			}
		}
	}
	const float Now = W->GetTimeSeconds();
	if (Now - X2LogT >= 10.f)
	{
		X2LogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 素材の回: 六角の盾 いま %d 枚・張った %d 回・器 %d / 10"), X2Shields.Num(), NX2ShieldUp, X2ShieldPool.Num());
	}
	return true;
}
