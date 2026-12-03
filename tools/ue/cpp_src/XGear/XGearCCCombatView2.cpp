// XGearCCCombatView2 — P1 VFX 第 1 段（docs/78 §5z-8・§5z-9）: 撃破の見せ場・当たった所の光（見せ弾の器の続き）。
//   🔴 見えだけ（当たり無し・影無し・複製なし）。敵の機体に付く物は、呼ぶ側が見通しの門と透明の門を通してから呼ぶ。
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

// 撃破 = 溜め（倒れた姿が白熱して 60 ms 止まり、少し縮む）→ 砕ける（閃光・輪・機体の部品・薄い剥片）→ 余韻（塵・昇る火の粉・床の光の跡・残骸）
void AXGearCCCombatView::AddKill2(const AXGearCCPawn* Victim, int32 LocalTeam)
{
	UWorld* W = GetWorld();
	if (!W || !Victim) { return; }
	LoadWreckAssets();
	LoadP3Assets();   // 機体が割れた部品（素材つきの版の効果は読まない）
	const FVector Ctr = Victim->GetActorLocation();
	const float Hold = (XGearCCFeel::Bits(W) & 2) != 0 ? 0.06f : 0.02f;   // 止まりの口が切 = 溜めをほぼ無しに
	AddWreckAt(Victim, LocalTeam, Ctr, Hold);
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FHitResult Fh;
	const bool bFloor = W->LineTraceSingleByObjectType(Fh, Ctr + FVector(0.f, 0.f, 60.f), Ctr - FVector(0.f, 0.f, 400.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCKill2), false));
	FKillPend K;
	K.Floor = bFloor ? FVector(Fh.ImpactPoint) : (Ctr - FVector(0.f, 0.f, 40.f));
	K.VTeam = Victim->Team; K.LTeam = LocalTeam; K.T = Hold;
	KillPend.Add(K);
	++NKill2;
}

// 当たった所の光: 機体と同じ形の写し（半透明）に、当たった点から広がって冷める光の材を掛ける。機体に付いて動く。重い一撃で止まっている間は光も止まる
void AXGearCCCombatView::AddHullGlow(const AXGearCCPawn* Victim, const FVector& HitW, int32 ShooterTeam, int32 Weight)
{
	UWorld* W = GetWorld();
	if (!W || !Victim || !Victim->Body || !Victim->Body->GetStaticMesh() || XGearCCFx2::Neg()) { return; }
	if (!bFx2Loaded) { return; }
	if (!GlowMat) { return; }
	const float Now = W->GetTimeSeconds();
	float& Next = GlowNext.FindOrAdd(Victim);
	if (Weight < 2 && Now < Next) { ++NGlowGate; return; }   // 連射で光りっぱなしにしない（機体ごとに 0.08 秒に 1 回・重砲は必ず）
	Next = Now + 0.08f;
	if (GlowNext.Num() > 64) { for (auto It = GlowNext.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } } }
	int32 Gi = -1;
	UStaticMeshComponent* G = TakeComp(GlowPool, Gi, 8);
	if (!G || Gi < 0) { return; }
	while (GlowMids.Num() <= Gi) { GlowMids.Add(nullptr); }
	if (!GlowMids[Gi]) { GlowMids[Gi] = UMaterialInstanceDynamic::Create(GlowMat, this); G->SetForceDisableNanite(true); }
	UMaterialInstanceDynamic* Mid = GlowMids[Gi];
	if (!Mid) { return; }
	G->SetStaticMesh(Victim->Body->GetStaticMesh());
	for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, Mid); }
	const FTransform Bt = Victim->Body->GetComponentTransform();
	G->SetWorldTransform(Bt);
	G->SetVisibility(true);
	static const float Dur[3] = { 0.10f, 0.14f, 0.22f }, Rad[3] = { 70.f, 120.f, 240.f };
	const int32 Wt = FMath::Clamp(Weight, 0, 2);
	FGlow Gl;
	Gl.Comp = Gi; Gl.P = Victim; Gl.HitLocal = Bt.InverseTransformPosition(HitW); Gl.Dur = Dur[Wt]; Gl.Rad = Rad[Wt];
	// 色 = 白熱 → 暖かい白（チームの色にしない: 前の版で「撃った側の色で光らせる」と敵味方を取り違えた = docs/92 §6.6）
	Mid->SetVectorParameterValue(TEXT("Col"), FLinearColor(1.f, 0.80f, 0.55f));
	Mid->SetScalarParameterValue(TEXT("Rad"), Gl.Rad);
	Mid->SetScalarParameterValue(TEXT("T"), 0.f);
	Mid->SetVectorParameterValue(TEXT("Hit"), FLinearColor(float(HitW.X), float(HitW.Y), float(HitW.Z), 0.f));
	Glows.Add(Gl);
	++NGlow;
}

void AXGearCCCombatView::TickFx2(float Dt)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	XGearCCFx2::Tick(W, Dt);
	XGearCCFeel::LogStat(W, 10.f);
	if (!XGearCCFx2::On(W)) { return; }
	if (!bFx2Loaded)
	{
		bFx2Loaded = true;
		XGearCCFx2::Preload(W);
		LoadP3Assets();
		GlowMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X1_HullGlow.M_X1_HullGlow"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!GlowMat) { UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 当たった所の光の材が無い（M_X1_HullGlow）= 機体は光らない・content の工程 30 を回す")); }
	}
	// 撃破: 溜めが済んだら砕ける
	for (int32 i = KillPend.Num() - 1; i >= 0; --i)
	{
		KillPend[i].T -= Dt;
		if (KillPend[i].T > 0.f) { continue; }
		XGearCCFx2::KillBurst(W, KillPend[i].Floor, KillPend[i].VTeam, KillPend[i].LTeam);
		KillPend.RemoveAtSwap(i);
	}
	// 当たった所の光: 機体に付いて動く・止まっている間は進めない
	for (int32 i = Glows.Num() - 1; i >= 0; --i)
	{
		FGlow& G = Glows[i];
		UStaticMeshComponent* C = GlowPool.IsValidIndex(G.Comp) ? GlowPool[G.Comp].Get() : nullptr;
		UMaterialInstanceDynamic* Mid = GlowMids.IsValidIndex(G.Comp) ? GlowMids[G.Comp].Get() : nullptr;
		const AXGearCCPawn* P = G.P.Get();
		const bool bGone = !C || !Mid || !P || !P->Body || P->bDead || P->IsLookGone();
		if (!bGone && !XGearCCFeel::Stopped(P)) { G.T += Dt; }
		if (bGone || G.T >= G.Dur) { if (C) { C->SetVisibility(false); } Glows.RemoveAtSwap(i); continue; }
		const FTransform Bt = P->Body->GetComponentTransform();
		C->SetWorldTransform(Bt);
		const FVector Hw = Bt.TransformPosition(G.HitLocal);
		Mid->SetVectorParameterValue(TEXT("Hit"), FLinearColor(float(Hw.X), float(Hw.Y), float(Hw.Z), 0.f));
		Mid->SetScalarParameterValue(TEXT("T"), FMath::Clamp(G.T / FMath::Max(G.Dur, 0.01f), 0.f, 1.f));
	}
	const float Now = W->GetTimeSeconds();
	if (Now - Fx2LogT >= 10.f)
	{
		Fx2LogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 機体: 当たった所の光 %d 回（連射の間引き %d・いま %d・器 %d / 8）｜ 撃破の見せ場 %d 回（溜めを待っている %d）｜ 残骸の部品 いま %d"),
		       NGlow, NGlowGate, Glows.Num(), GlowPool.Num(), NKill2, KillPend.Num(), Chunks.Num());
	}
}
