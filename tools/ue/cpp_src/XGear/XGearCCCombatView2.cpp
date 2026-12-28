// XGearCCCombatView2 — P1 VFX 第 1 段（docs/78 §5z-8・§5z-9）: 撃破の見せ場・当たった所の光（見せ弾の器の続き）。
//   🔴 見えだけ（当たり無し・影無し・複製なし）。敵の機体に付く物は、呼ぶ側が見通しの門と透明の門を通してから呼ぶ。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCWall.h"
#include "XGearCCGameState.h"
#include "XGearCCTuning.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

// 撃破 = 溜め（倒れた姿が白熱して 60 ms 止まり、少し縮む）→ 砕ける（閃光・輪・機体の部品・薄い剥片）→ 余韻（塵・昇る火の粉・床の光の跡・残骸）
void AXGearCCCombatView::AddKill2(const AXGearCCPawn* Victim, int32 LocalTeam)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_AddKill2);
	UWorld* W = GetWorld();
	if (!W || !Victim) { return; }
	LoadWreckAssets();
	LoadP3Assets();   // 機体が割れた部品（素材つきの版の効果は読まない）
	const FVector Ctr = Victim->GetActorLocation();
	const float Hold = (XGearCCFeel::Bits(W) & 2) != 0 ? 0.09f : 0.02f;   // 止まりの口が切 = 溜めをほぼ無しに（r1: 60 ms の溜めは誰にも見えなかった → 90 ms + 吸い込まれる光）
	AddWreckAt(Victim, LocalTeam, Ctr, Hold);
	if (Hold > 0.05f) { XGearCCFx2::KillCharge(W, Ctr + FVector(0.f, 0.f, 30.f), Victim->Team, LocalTeam); }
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
void AXGearCCCombatView::AddHullGlow(const AXGearCCPawn* Victim, const FVector& HitW, int32 ShooterTeam, int32 Weight, const AXGearCCPawn* Shooter)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_AddHullGlow);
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
	UMaterialInstanceDynamic* Gm = GlowMids[Gi];
	if (!Gm) { return; }
	G->SetStaticMesh(Victim->Body->GetStaticMesh());
	for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, Gm); }
	const FTransform Bt = Victim->Body->GetComponentTransform();
	G->SetWorldTransform(Bt);
	G->SetVisibility(true);
	static const float Dur[3] = { 0.12f, 0.15f, 0.24f }, Rad[3] = { 60.f, 95.f, 150.f };   // r1: 12 m 先で「機体は光も変わらない」→ 広く・少し長く（230 は機体じゅうを白く覆った = r2 の下見 cu）
	const int32 Wt = FMath::Clamp(Weight, 0, 2);
	FGlow Gl;
	Gl.Comp = Gi; Gl.P = Victim; Gl.HitLocal = Bt.InverseTransformPosition(HitW); Gl.Dur = Dur[Wt] * (XGearCCFx2::On2(W, 1) ? 0.62f : 1.f); Gl.Rad = Rad[Wt];   // 素材の回の敵役 5: 白い光が遅く長い（0.24 秒）→ 0.15 秒（決まり 80〜150 ms）
	// 色 = 白熱 → 暖かい白（チームの色にしない: 前の版で「撃った側の色で光らせる」と敵味方を取り違えた = docs/92 §6.6）
	// 🔴 VFX の本作成・1 回目: 構え（防御崩し）の弾 = 紫（白のままだと、割れ目が開く最初の数コマが灰色の塊に隠れた）。旗 16 は全員に配られる物。重い一撃（撃破・大技）は白のまま
	const bool bBrk = Weight < 2 && Shooter && !Shooter->bDead && (Shooter->StatusBits & 16) != 0 && X6On(1);
	Gm->SetVectorParameterValue(TEXT("Col"), bBrk ? FLinearColor(0.62f, 0.22f, 1.f) : FLinearColor(1.f, 0.90f, 0.82f));   // 暖かい白（前の 1.0 / 0.80 / 0.55 は青い機体の上でクリーム色に見えた）
	Gm->SetScalarParameterValue(TEXT("Rad"), Gl.Rad * (XGearCCFx2::On2(W, 1) ? 1.15f : 1.f));
	{ static const float RimK[3] = { 0.30f, 0.50f, 0.85f }; const bool bOwnV = Victim->IsLocallyControlled() && Victim->IsPlayerControlled(); Gm->SetScalarParameterValue(TEXT("Rim"), RimK[Wt] * (bOwnV ? 0.75f : 1.35f) * (XGearCCFx2::On2(W, 1) ? 0.34f : 1.f)); }   // 素材の回 r1: 機体の全体が一様に白くなって見えた = 縁を弱く・当たった点を広く   // r3: 敵は遠くて縁の光が読めない・自機は近くて全身が銀白に見えた   // 機体の縁の白熱（r2: 撃たれた機体が何も起きていないように見える）
	Gm->SetScalarParameterValue(TEXT("T"), 0.f);
	Gm->SetVectorParameterValue(TEXT("Hit"), FLinearColor(float(HitW.X), float(HitW.Y), float(HitW.Z), 0.f));
	Glows.Add(Gl);
	++NGlow;
}

void AXGearCCCombatView::TickFx2(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TickFx2);
	UWorld* W = GetWorld();
	if (!W) { return; }
	XGearCCFx2::Tick(W, Dt);
	XGearCCFeel::LogStat(W, 10.f);
	TickFx3(Dt);   // 第 2 段（スキル）: xgear.CCFxSet ≥ 2 の間だけ動く
	TickFx4(Dt);   // 第 3 段（場）: xgear.CCFxSet ≥ 3 の間だけ動く
	if (!XGearCCFx2::On(W)) { return; }
	if (!bFx2Loaded)
	{
		bFx2Loaded = true;
		XGearCCFx2::Preload(W);
		LoadP3Assets();
		GlowMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X1_HullGlow.M_X1_HullGlow"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X1ShardMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX2/SM_X1_Shard.SM_X1_Shard"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X1ShardA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X1_Shard_A.M_X1_Shard_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X1ShardF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X1_Shard_F.M_X1_Shard_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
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
	// 壁の節が割れた（全員に届く節のビットが落ちた・固まった後・寿命の前）/ 天蓋が割れた（区画が寿命の前に消えた）= 重い一撃の効果（見えだけ）
	if (const AXGearCCGameState* GSb = AXGearCCGameState::Get(W))
	{
		const float NowS = GSb->Now();
		const int32 Ltb = XGearCCCfg::LocalTeam(W);
		for (AXGearCCWall* Wl : FrWalls)
		{
			uint8* Prev = WallMaskSeen.Find(Wl);
			if (!Prev) { WallMaskSeen.Add(Wl, Wl->Mask); continue; }
			const uint8 Before = *Prev, Lost = uint8(*Prev & ~Wl->Mask);
			*Prev = Wl->Mask;
			if (Lost == 0 || NowS < Wl->SolidTime || NowS > Wl->EndTime - 0.05f) { continue; }
			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
			{
				if ((Lost & (1 << i)) == 0) { continue; }
				const FVector Np = Wl->GetActorLocation() + Wl->GetActorRightVector() * (float(i - 2) * XGearCC::Skill::WallNodeWM * 100.f) + FVector(0.f, 0.f, AXGearCCWall::NodeTopCm(i, Wl->IsCrest()) * 0.5f);   // 節の高さの真ん中（前の形 = 2.5 m）
				if (Wl->IsCrest() && X5On(8))   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 8）: 節の形のままの厚い破片 = 撃った側の反対へ飛ぶ
				{
					const FVector Nf = Wl->GetActorLocation() + Wl->GetActorRightVector() * (float(i - 2) * XGearCC::Skill::WallNodeWM * 100.f);
					AddX5Break(Nf, float(Wl->GetActorRotation().Yaw), i, int32(Wl->Team), X5PushOf(Wl, Nf), 0.f, Wl, Before);
					XGearCCFeel::NearBlast(W, Np, 18.f, 0.5f);
				}
				else { XGearCCFx2::Shatter(W, Np, Wl->GetActorForwardVector(), int32(Wl->Team), Ltb, 0); }
				if (XGearCCFx2::DefMesh(W)) { XGearCCFx2::ShieldHit(W, Wl, Np); }   // 素材の回: 割れた所から、残った節の面に波紋が走る
				++NBreakWall;
			}
		}
		for (auto It = WallMaskSeen.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
		TSet<uint32> Live;
		for (const FXGearCCField& Fd : GSb->Fields)
		{
			if (Fd.Kind != 3) { continue; }
			const uint32 Key = XGearCCFieldKey(Fd);   // 🔴 RI1 段 5a: 鍵は 1 つの関数（天蓋 = 終わりの時刻なし）
			Live.Add(Key);
			if (FCanopy* Cs = CanopySeen.Find(Key)) { Cs->End = Fd.EndTime; }   // 補修キットで終わりが延びた = 同じ天蓋のまま・終わりだけ追う（延びた後に弾で割れた時も割れの絵が出る）
			else { FCanopy C; C.Pos = FVector(Fd.Pos); C.R = Fd.R; C.Team = int32(Fd.Team); C.End = Fd.EndTime; CanopySeen.Add(Key, C); }
		}
		for (auto It = CanopySeen.CreateIterator(); It; ++It)
		{
			if (Live.Contains(It.Key())) { continue; }
			if (NowS < It.Value().End - 0.20f) { XGearCCFx2::Shatter(W, It.Value().Pos + FVector(0.f, 0.f, 60.f), FVector::UpVector, It.Value().Team, Ltb, 1); ++NBreakCanopy; }
			It.RemoveCurrent();
		}
	}
	// 当たった所の光: 機体に付いて動く・止まっている間は進めない
	for (int32 i = Glows.Num() - 1; i >= 0; --i)
	{
		FGlow& G = Glows[i];
		UStaticMeshComponent* C = GlowPool.IsValidIndex(G.Comp) ? GlowPool[G.Comp].Get() : nullptr;
		UMaterialInstanceDynamic* Gm = GlowMids.IsValidIndex(G.Comp) ? GlowMids[G.Comp].Get() : nullptr;
		const AXGearCCPawn* P = G.P.Get();
		const bool bGone = !C || !Gm || !P || !P->Body || P->bDead || P->IsLookGone();
		if (!bGone && !XGearCCFeel::Stopped(P)) { G.T += Dt; }
		if (bGone || G.T >= G.Dur) { if (C) { C->SetVisibility(false); } Glows.RemoveAtSwap(i); continue; }
		const FTransform Bt = P->Body->GetComponentTransform();
		C->SetWorldTransform(Bt);
		const FVector Hw = Bt.TransformPosition(G.HitLocal);
		Gm->SetVectorParameterValue(TEXT("Hit"), FLinearColor(float(Hw.X), float(Hw.Y), float(Hw.Z), 0.f));
		Gm->SetScalarParameterValue(TEXT("T"), FMath::Clamp(G.T / FMath::Max(G.Dur, 0.01f), 0.f, 1.f));
	}
	const float Now = W->GetTimeSeconds();
	if (Now - Fx2LogT >= 10.f)
	{
		Fx2LogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 機体: 当たった所の光 %d 回（連射の間引き %d・いま %d・器 %d / 8）｜ 撃破の見せ場 %d 回（溜めを待っている %d）｜ 残骸の部品 いま %d ｜ 割れた: 壁の節 %d・天蓋 %d"),
		       NGlow, NGlowGate, Glows.Num(), GlowPool.Num(), NKill2, KillPend.Num(), Chunks.Num(), NBreakWall, NBreakCanopy);
	}
}
