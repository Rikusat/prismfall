#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFrameRec.h"   // LOAD1（計器）
#include "XGearCCVfx.h"   // 🔴 段 6 c: Niagara の効果の層
#include "Components/BoxComponent.h"
#include "XGearCCCfg.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCWall.h"
#include "XGearCCDrone.h"
#include "XGearCCTeamState.h"
#include "GameFramework/PlayerController.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "Engine/StaticMeshSocket.h"   // p237: 部品の機体の原点
#include "XGearCCExt.h"   // 🔴 段 6: 倒れてくる先の外形
#include "XGearCCSound.h"  // 🔴 段 6: 仮の音（自機の弾）
#include "XGearCCFx2.h"    // P1 VFX 第 1 段（docs/78 §5z-8）
#include "ProceduralMeshComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"   // docs/93 P1: 残骸・白い写し
#include "Engine/StaticMesh.h"
#include "NiagaraComponent.h"                // docs/93 P1: 弾の帯
#include "XGearCCVfxCap.h"                 // RI1 VFX の磨き込み: 見えの連写の口（出荷の版 = 何もしない）
#include "Materials/MaterialInterface.h"

using namespace XGearCC;

AXGearCCCombatView::AXGearCCCombatView()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = false;
	Mesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Tracers"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Mesh->bUseAsyncCooking = false;
}

AXGearCCCombatView* AXGearCCCombatView::Get(UWorld* W)
{
	if (!W || W->GetNetMode() == NM_DedicatedServer) { return nullptr; }
	for (TActorIterator<AXGearCCCombatView> It(W); It; ++It) { return *It; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return W->SpawnActor<AXGearCCCombatView>(AXGearCCCombatView::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
}

void AXGearCCCombatView::AddShot(AXGearCCPawn* Shooter, const FVector& Origin, const FVector& BaseDir, int32 Weapon)
{
	// 🔴 段 6: 仮の音 = 自機の弾だけ（人が操る機体 = bot の弾では鳴らない・前の決まり = 定位しない。🔴 2026-12-08 = 音の空間で自機の位置から鳴る = docs/97 §8b）
	if (Shooter && XGearCCSound::LogOn())
	{
		const bool bMine = !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled();
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-SHOT] %s 撃った機体 %s（人が操る %d・手元 %d・役 %d）"), bMine ? TEXT("自機の弾 = 鳴らす") : TEXT("他の機体の弾 = 鳴らさない"),
		       *Shooter->GetName(), Shooter->IsPlayerControlled() ? 1 : 0, Shooter->IsLocallyControlled() ? 1 : 0, int32(Shooter->RoleIdx));
	}
	const bool bSndOwn = Shooter && !Shooter->bIsDecoy && Shooter->IsLocallyControlled() && Shooter->IsPlayerControlled();   // 自機の弾（主射撃の音・音の第 2 段の出来事が同じ条件を読む）
	if (bSndOwn)
	{
		XGearCCSound::Play((Shooter->RoleIdx == 1 && (XGearCCCfg::TuneOf(GetWorld()) & 1) != 0 && XGearCCSound::TuneSfx()) ? XGearCCSound::EId::ShotShotgun : XGearCCSound::EId(int32(XGearCCSound::EId::ShotAssault) + FMath::Clamp(int32(Shooter->RoleIdx), 0, 4)));   // 🔴 段 3: 重散弾の音
		// 🔴 音の第 2 段（口 2 の時だけ・見えだけ）: 撃ち始めの溜めの唸り = 前の自機の弾から間があいていたら同じ刻みに鳴らす（弾は待たせない）・撃ち終わりの尾は音の Tick が数える
		XGearCCSound::NoteOwnShot(GetWorld(), Shooter, FMath::Clamp(int32(Shooter->RoleIdx), 0, 4), Weapon);
	}
	else if (Shooter)
	{
		// 🔴 β 音（2026-11-28）: 味方の分身の弾 = 味方だけに届く器の分身の一覧で見分ける（敵の分身は鳴らさない = 敵の本物の弾も鳴らないので、音で本物と見分けられない）
		const AXGearCCTeamState* TsD = XGearCCSound::IsNew() ? AXGearCCTeamState::Get(GetWorld(), XGearCCCfg::LocalTeam(GetWorld())) : nullptr;
		if (TsD && TsD->Decoys.Contains(Shooter)) { XGearCCSound::Play(XGearCCSound::EId::DecoyShot, 1.f, &Origin, XGearCCSound::FOld::None()); }
		else { XGearCCSound::NoteOtherShot(); }
	}
	const int32 WI = FMath::Clamp(Weapon, 0, RoleCount() - 1);
	const int32 TuneV = XGearCCCfg::TuneOf(GetWorld());   // 🔴 docs/78 §5z-15: 配られたビット（武器の行）
	XGearCCFx2::SetTune(TuneV);
	const FWeapon& W = XGearCCCfg::WeaponOf(WI, TuneV);
	if (Shooter && WI == 1 && (TuneV & 1) != 0 && XGearCCFx2::TuneLook(GetWorld()) && TnShots.Num() < 12)
	{
		// 🔴 docs/78 §5z-15 段 2: 重散弾の砲口（見えだけ・撃った出来事から）
		FTnShot Ts7; Ts7.Pos = Origin; Ts7.Dir = BaseDir.GetSafeNormal(); Ts7.Team = Shooter->Team; Ts7.T0 = GetWorld()->GetTimeSeconds(); Ts7.bOwn = bSndOwn;
		TnShots.Add(Ts7);
	}
	const FRotator Base = BaseDir.Rotation();
	const bool bLocal = Shooter && Shooter->IsLocallyControlled();
	const bool bFx2 = XGearCCFx2::On(GetWorld());
	if (bSndOwn) { XGearCCFeel::Mark(TEXT("shot"), TEXT("sound")); XGearCCFeel::Mark(TEXT("shot"), TEXT("light")); XGearCCFeel::AimLog(GetWorld(), BaseDir); }   // 同じ呼び出し = 同じコマ（証人）
	if (Shooter && bFx2) { XGearCCFx2::Muzzle(GetWorld(), Shooter, Origin, BaseDir, Shooter->Team, XGearCCCfg::LocalTeam(GetWorld()), WI, bSndOwn); XGearCCFeel::Recoil(Shooter, WI); }
	else if (Shooter && XGearCCVfx::On(GetWorld())) { XGearCCVfx::Muzzle(GetWorld(), Origin, BaseDir, Shooter->Team, XGearCCCfg::LocalTeam(GetWorld()), WI, 0.f); }   // 🔴 段 6 c: 砲口の光
	for (int32 i = 0; i < W.Count; ++i)
	{
		FTracer T;
		T.Pos = Origin;
		T.Dir = PelletDir(W, i, Base);
		T.Dir0 = T.Dir;
		T.Weapon = WI;
		T.Team = Shooter ? Shooter->Team : 0;
		T.bLocalOwn = bLocal;
		T.bSndOwn = bSndOwn;
		T.Shooter = Shooter;
		T.Fx = bFx2 ? XGearCCFx2::TracerBegin(GetWorld(), T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(GetWorld()), WI)
		            : XGearCCVfx::TracerBegin(GetWorld(), T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(GetWorld()), WI);   // docs/93 P1 ②（口が切 = nullptr）
		Tracers.Add(T);
		if (bLocal) { ++LocalShots; }
	}
}

// 🔴 PKG1（網の監査 pkg1b 破 A-1・N-10 の目）: 前の VFX の道（xgear.CCFxSet 0）の、見せ弾が機体に当たった所の効果にも、新しい道（下の bShow）と同じ門を掛ける。
//    前 = 門なし = 見通しの無い敵・透明の敵に味方の弾が当たった所に効果が出た（位置を光で教える）。xgear.CCFxSet は Cheat の印の無い口 = 配る版でも ini で届く道だった。
//    計器 [CC-VFX-OLDHIT] = 前の道で機体に当たった数・門の外の数（理由ごと）・出した数・止めた数。0 = 前の作り（門なし = 再現用・Cheat の印 = 配る版では置けない）
//    + 監査 pkg1c 破-1: 同じ前の道の「当たった機体の白い写し」（AddHitFlash）にも透明の門（見通しの門は AddHitFlash の中に前から在る）
static int32 GXGearCCVfxOldHitGate = 1;
static FAutoConsoleVariableRef CVarXGearCCVfxOldHitGate(TEXT("xgear.CCVfxOldHitGate"), GXGearCCVfxOldHitGate, TEXT("CC PKG1（監査 pkg1b 破 A-1）: 前の VFX の道（xgear.CCFxSet 0）の機体への当たりの効果に、透明の門と見通しの門を掛ける。1 = 既定 / 0 = 前の作り（門なし = 再現用）"), ECVF_Cheat);
static int32 GCCOldHitPawn = 0, GCCOldHitOut = 0, GCCOldHitShownOut = 0, GCCOldHitHeld = 0;
static int32 GCCOldHitWhy[3] = { 0, 0, 0 };            // 門の外の理由: 倒れた・透明・見通し（透明を先に数える）
static int32 GCCOldFlashGoneShown = 0, GCCOldFlashGoneHeld = 0;   // 白い写し（AddHitFlash）を透明の機体に 出した・止めた（監査 pkg1c 破-1）
static double GCCOldHitLogT = -99.;
static int32 GXGearCCVfxFoeLos = 1;
static FAutoConsoleVariableRef CVarXGearCCVfxFoeLos(TEXT("xgear.CCVfxFoeLos"), GXGearCCVfxFoeLos,
	TEXT("CC: 敵の機体の上の状態の効果に、頭上の印と同じ条件（印つき or 船体の点への見通し）を掛ける（1 = 既定 / 0 = 前の作り = 条件なし = 監査 段 6 c B-1 の陰性対照）"), ECVF_Cheat);

void AXGearCCCombatView::Tick(float DeltaSeconds)
{
	XGearCCFrameRec::FScope RecSc(TEXT("cv_tick"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CombatView_Tick);
	X2End();   // 素材の回: 前のフレームに置かれなかったメッシュの効果を消す
	X5End();   // 🔴 RI1 VFX の磨き込みの器
	X6End();   // 🔴 VFX の本作成・1 回目の器
	FrPawns.Reset(); FrWalls.Reset(); FrDrones.Reset();
	if (UWorld* Wf = GetWorld())
	{
		for (TActorIterator<AXGearCCPawn> It(Wf); It; ++It) { FrPawns.Add(*It); }
		for (TActorIterator<AXGearCCWall> It(Wf); It; ++It) { FrWalls.Add(*It); }
		for (TActorIterator<AXGearCCDrone> It(Wf); It; ++It) { FrDrones.Add(*It); }
	}
	XGearCCVfx::LogStat(GetWorld(), 10.f);   // 🔴 段 6 c: [CC-VFX]
	XGearCCVfx::StageTick(GetWorld(), DeltaSeconds);
	if (XGearCCVfx::On(GetWorld()))
	{
		// 🔴 段 6 c（docs/92 §6.3）: 状態 4 つ = 機体の上に 0.4 秒ごと（全員に見える欄 StatusBits だけを読む = 影分身も本物と同じ）/ 区画 = 出た瞬間に 1 回
		UWorld* Wv = GetWorld();
		const float Tn = Wv->GetTimeSeconds();
		const int32 Ltv = XGearCCCfg::LocalTeam(Wv);
		const bool bUnkV = XGearCCCfg::LocalUnknown(Wv);   // 🔴 RI1 段 3（C-458）: 手元の機体が届く前は全部 敵 = 見通しの門へ
		for (AXGearCCPawn* Pv : FrPawns)
		{
			if (Pv->bDead || Pv->IsLookGone() || Pv->StatusBits == 0 || Pv->MaxHP <= 0.f) { continue; }   // 🔴 監査 β §5t 破-2: 透明は部品の隠し
			if (XGearCCFx2::Gap(Wv)) { continue; }   // 技の抜けを埋める回（G7 G8 G11 G13）: 状態は機体の写しの面と輪で描く（XGearCCCombatView6.cpp）= 段 6 c の粒は出さない
			float& Nx = VfxStatusNext.FindOrAdd(Pv);
			if (Tn < Nx) { continue; }
			Nx = Tn + 0.4f;
			XGearCCCfg::NoMeNote(GetWorld(), 4, Pv->Team, !(bUnkV || Pv->Team != Ltv));
			if (bUnkV || Pv->Team != Ltv)
			{
				// 🔴 監査 段 6 c B-1: 敵 = 頭上の印と同じ条件（印つき or カメラから船体の箱の中の点が見える）。見通しの無い敵の上に効果を出すと、壁越しに位置と状態が分かる
				const bool bSeen = XGearCCVfx::FoeSeen(Wv, Pv, Ltv);   // 🔴 段 7: 物差しは 1 つ（撃破の効果・撃破の印と同じ関数）
				if (bSeen) { ++VfxFoeSeenN; } else { ++VfxFoeHiddenN; }
				if (!bSeen && GXGearCCVfxFoeLos != 0) { ++VfxFoeSkippedN; continue; }
				if (!bSeen) { ++VfxFoeHiddenShownN; }
			}
			for (int32 k = 0; k < 4; ++k) { if ((Pv->StatusBits & (1 << k)) || (k == 1 && (Pv->StatusBits & 128))) { XGearCCVfx::Status(Wv, Pv->GetActorLocation() + FVector(0.f, 0.f, 110.f), k); } }
		}
		if (Tn - VfxLosLogT >= 10.f)
		{
			VfxLosLogT = Tn;
			for (auto Itk = VfxStatusNext.CreateIterator(); Itk; ++Itk) { if (!Itk.Key().IsValid()) { Itk.RemoveCurrent(); } }   // 監査 段 6 c C-8: 消えた機体の鍵を掃除
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-LOS] 敵の状態の効果（xgear.CCVfxFoeLos %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d"),
			       GXGearCCVfxFoeLos, VfxFoeSeenN, VfxFoeHiddenN, VfxFoeHiddenShownN, VfxFoeSkippedN);
			int32 Ks = 0, Kh = 0, Khs = 0, Kk = 0, Kc = 1;
			XGearCCVfx::KillLosStat(Ks, Kh, Khs, Kk, Kc);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-LOS] 敵の撃破の効果（xgear.CCVfxKillLos %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d"),
			       Kc, Ks, Kh, Khs, Kk);
			int32 Hs = 0, Hh = 0, Hhs = 0, Hk = 0, Ha = 0, Hc = 1;
			XGearCCVfx::HitLosStat(Hs, Hh, Hhs, Hk, Ha, Hc);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-LOS] 当たった機体の白い光（xgear.CCVfxHitLos %d）: 味方 %d ｜ 敵 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d"),
			       Hc, Ha, Hs, Hh, Hhs, Hk);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-LOS] 敵のスキルの効果（残光・回復の輪と＋・xgear.CCVfxFoeLos %d・xgear.CCFxP1 %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d"),
			       GXGearCCVfxFoeLos, XGearCCCfg::FxP1(), SkFoeSeenN, SkFoeHiddenN, SkFoeHiddenShownN, SkFoeSkippedN);
		}
		if (const AXGearCCGameState* GSf = AXGearCCGameState::Get(Wv))
		{
			for (const FXGearCCField& Fd : GSf->Fields)
			{
				const uint32 Key = XGearCCFieldKey(Fd);
				if (Fd.Kind < 1 || Fd.Kind > 3) { continue; }   // 監査 段 6 c C-3: 効果は 回復・アンカー・天蓋 だけ（4 = レイの前触れ・5 = 衝撃の輪には出さない）
				if (VfxSeenFields.Contains(Key) || GSf->Now() >= Fd.EndTime) { continue; }
				VfxSeenFields.Add(Key);
				if (VfxSeenFields.Num() > 512) { VfxSeenFields.Reset(); VfxSeenFields.Add(Key); }
				// 🔴 RI1 段 1（docs/96 §6.8・設計 §3.2 の #19）: この前の道の粒（NS_CC_Field_*）は、新しい道の効果（XGearCCCombatView3.cpp の Sk_Heal・Sk_Anchor・Sk_Canopy）と
				//    同じ瞬間に二重に出ていた = xgear.CCFxRi 1 では出さない（0 = 今の見え = 出す）
				if (XGearCCFx2::RiLook(Wv) || XGearCCFx2::Plain(Wv)) { ++NRiFieldSkip; XGearCCFx2::PlainNote(22); continue; }   // 🔴 外しの回 22: 輪郭だけの菱形の粒（元 5）を出さない（新しい道の Sk_Heal・Sk_Canopy が同じ瞬間に出ている）
				XGearCCVfx::Field(Wv, FVector(Fd.Pos), int32(Fd.Kind), Fd.R, int32(Fd.Team), Ltv);
				++NRiFieldOld;
			}
		}
	}
	Super::Tick(DeltaSeconds);
	UWorld* W = GetWorld();
	if (!W) { return; }
	XGearCCVfxCap::Tick(W, DeltaSeconds);
	if (!bWreckLoaded && XGearCCVfx::On(W))
	{
		// docs/93 P1（p201）: 先読み = 効果の系 + 残骸と写しの材。材は、カメラの前に見えない大きさで 1 秒描いて用意させる
		XGearCCVfx::Preload(W);
		LoadWreckAssets();
		FVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;
		if (APlayerController* PCw = W->GetFirstPlayerController()) { PCw->GetPlayerViewPoint(Cp, Cr); }
		const FVector At = Cp + Cr.Vector() * 600.f;
		UMaterialInterface* Wm[7] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get(), WreckGlassA.Get(), WreckGlassF.Get() };   // p251: 剥片の材も用意させる
		for (int32 k = 0; k < 7 && WreckMesh; ++k)
		{
			int32 Ci = -1;
			UStaticMeshComponent* C = Wm[k] ? TakeComp(ChunkPool, Ci, 28) : nullptr;
			if (!C) { continue; }
			C->SetStaticMesh(WreckMesh);
			C->SetMaterial(0, Wm[k]);
			FChunk Ck; Ck.Comp = Ci; Ck.Pos = At + FVector(0.f, 0.f, float(k) * 2.f); Ck.Scale = 0.002f; Ck.Life = 1.0f; Ck.bRest = true;
			C->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);
			C->SetWorldScale3D(FVector(Ck.Scale));
			C->SetVisibility(true);
			Chunks.Add(Ck);
		}
	}
	if (bWreckLoaded && !bP3Loaded && (XGearCCCfg::FxP1() & 16) != 0 && XGearCCVfx::On(W)) { LoadP3Assets(); }   // p248: 16 の位が入になった時だけ（試合の頭でも・部屋で入れた時でも）
	TickWreck(DeltaSeconds);   // docs/93 P1 ①
	TickFx2(DeltaSeconds);     // P1 VFX 第 1 段
	TickX2Field(DeltaSeconds);   // 素材の回・第 3 段: 場の出来事のメッシュの層
	TickGap(DeltaSeconds);       // 技の VFX の抜けを埋める回（Ric 2026-12-06・XGearCCCombatView6.cpp）
	TickX5();                    // 🔴 RI1 VFX の磨き込み: 壁の破片と計器（XGearCCCombatView9.cpp）
	TickX6();                    // 🔴 VFX の本作成・1 回目: 衝撃・パネル・計器（XGearCCCombatView10.cpp）
	TickX3(DeltaSeconds);        // 🔴 RI1 段 1: X3 の見え（スローフィールド・回復の弾 = 口からだけ・XGearCCCombatView8.cpp）
	if (!Mid && !bMidTried)
	{
		bMidTried = true;   // 🔴 LOAD1: 1 回だけ試す（製品の版の梱包に無かった時 = 348 秒で 52,235 回 読み直していた）
		// 🔴 段 4: CC の材（21_build_cc_view_emissive.py）。前の M_XG_VertexEmissive は発光のピンが繋がっていなかった = 帯も見せ弾も黒い面だった
		if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive")))
		{
			Mid = UMaterialInstanceDynamic::Create(Base, this);
			Mid->SetScalarParameterValue(TEXT("EmissiveMul"), ViewHdrK);   // 🔴 段 4: 頂点色（1.0 で頭打ち）× この倍率 = 本当の光の強さ
			Mid->SetScalarParameterValue(TEXT("OpacityMul"), 1.f);
		}
		else { UE_LOG(LogTemp, Error, TEXT("[CC-VIEW] 🔴 帯と見せ弾の材が無い（M_XG_CCViewEmissive）= 梱包の「必ず Cook する置き場」に /Game/XGear/Materials が要る（tools/ue/pkg_config.py --cook-cc-mats）")); }
	}
	// ---- 進める（サーバーの弾と同じ式: 速さ・誘導・射程。味方の機体は通り抜ける）----
	TArray<AActor*> TeamActors[2];
	for (AXGearCCPawn* Pf : FrPawns) { TeamActors[FMath::Clamp(Pf->Team, 0, 1)].Add(Pf); }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	Obj.AddObjectTypesToQuery(ECC_Pawn);
	for (int32 i = Tracers.Num() - 1; i >= 0; --i)
	{
		FTracer& T = Tracers[i];
		const FWeapon& Wp = XGearCCCfg::WeaponOf(T.Weapon, XGearCCCfg::TuneOf(W));
		if (Wp.HomingDegPerSec > 0.f)
		{
			float BestCos = FMath::Cos(FMath::DegreesToRadians(Wp.HomingConeDeg));
			FVector Want = FVector::ZeroVector;
			for (AActor* E : TeamActors[1 - FMath::Clamp(T.Team, 0, 1)])
			{
				const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
				if (!P || P->bDead) { continue; }
				const FVector To = (P->GetActorLocation() - T.Pos).GetSafeNormal();
				const float C = FVector::DotProduct(To, T.Dir0);
				if (C > BestCos) { BestCos = C; Want = To; }
			}
			if (!Want.IsZero())
			{
				const float MaxRad = FMath::DegreesToRadians(Wp.HomingDegPerSec) * DeltaSeconds;
				const float Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(T.Dir, Want), -1.f, 1.f));
				T.Dir = (Ang <= MaxRad) ? Want : FMath::Lerp(T.Dir, Want, MaxRad / FMath::Max(Ang, 1e-4f)).GetSafeNormal();
			}
		}
		if (Wp.HomingDegPerSec > 0.f && T.Fx.IsValid())
		{
			// docs/93 P1 ②（p205）: 誘導の弾は曲がる = 筋（真っすぐ飛ぶ粒）を 0.07 秒ごとに今の位置・今の向きで出し直す
			T.FxAge += DeltaSeconds;
			if (T.FxAge >= 0.07f) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); T.Fx = XGearCCFx2::On(W) ? XGearCCFx2::TracerBegin(W, T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon) : XGearCCVfx::TracerBegin(W, T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon); T.FxAge = 0.f; }
		}
		const float Step = Wp.SpeedMps * 100.f * DeltaSeconds;
		const FVector A = T.Pos, B = T.Pos + T.Dir * Step;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCTracer), false);
		Q.AddIgnoredActors(TeamActors[FMath::Clamp(T.Team, 0, 1)]);
		FHitResult Hit;
		bool bGone = false;
		// 🔴 段 4 波 2: 見せ弾も、敵の天蓋の面で止まる（サーバーと同じ式）
		FVector B2 = B;
		bool bCanopy = false, bDeploy = false;
		FVector CanopyC = FVector::ZeroVector; int32 CanopyTeam = 0;
		if (const AXGearCCGameState* GSc = AXGearCCGameState::Get(W))
		{
			for (const FXGearCCField& Fd : GSc->Fields)
			{
				if (Fd.Kind != 3 || int32(Fd.Team) == T.Team || GSc->Now() >= Fd.EndTime) { continue; }
				const FVector Cc(Fd.Pos);
				const float Rc = Fd.R * 100.f;
				const FVector Mv = A - Cc, Dv = B2 - A;
				const float Cq = float(Mv.SizeSquared()) - Rc * Rc;
				if (Cq <= 0.f) { continue; }
				const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));
				const float Disc = Bq * Bq - Aq * Cq;
				if (Aq < 1.f || Disc < 0.f) { continue; }
				const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;
				if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; bCanopy = true; CanopyC = Cc; CanopyTeam = int32(Fd.Team); }
			}
			// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 D-4）: 見せ弾も、敵の置く物（区画 9・10）の小さい球で止まる（サーバーの RdmDeployBallHit と同じ式・同じ定数）
			if ((GSc->RuleRi & 32) != 0)
			{
				const float Rd = Rdm::DeployBallRM * 100.f;
				for (const FXGearCCField& Fd : GSc->Fields)
				{
					if ((Fd.Kind != 9 && Fd.Kind != 10) || int32(Fd.Team) == T.Team || GSc->Now() >= Fd.EndTime) { continue; }
					const FVector Cc = FVector(Fd.Pos) + FVector(0.f, 0.f, Rdm::DeployBallUpM * 100.f);
					const FVector Mv = A - Cc, Dv = B2 - A;
					const float Cq = float(Mv.SizeSquared()) - Rd * Rd;
					if (Cq <= 0.f) { continue; }
					const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));
					const float Disc = Bq * Bq - Aq * Cq;
					if (Aq < 1.f || Disc < 0.f) { continue; }
					const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;
					if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; bCanopy = false; bDeploy = true; }
				}
			}
		}
		if (bDeploy && !W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))
		{
			FFlash Fc;
			Fc.Pos = B2; Fc.Team = T.Team; Fc.R = 40.f;
			if (XGearCCFx2::Plain(W)) { XGearCCFx2::Impact(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, XGearCCFx2::Stone, 0); } else   // 🔴 外しの回: 前の道の着弾（元 3 の薄い剥片）でなく、ほかの面と同じ新しい着弾
			if (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, false, 0.f); } else
			Flashes.Add(Fc);
			if (T.bSndOwn) { XGearCCSound::NoteOwnSurfaceHit(W, B2); }
			if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); }
			Tracers.RemoveAtSwap(i);
			continue;
		}
		if (!bDeploy && !W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q) && bCanopy)
		{
			FFlash Fc;
			Fc.Pos = B2; Fc.Team = T.Team; Fc.R = 60.f;
			GapCanopyHit(B2, CanopyC);   // 技の抜けを埋める回 G15: 天蓋の面の波紋
			if (XGearCCFx2::On(W)) { XGearCCFx2::Impact(W, B2, (B2 - CanopyC).GetSafeNormal(), T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, XGearCCFx2::Shield, CanopyTeam); } else
			if (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, B2, -T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, false, 0.f); } else
			Flashes.Add(Fc);
				if (T.bSndOwn) { XGearCCSound::NoteOwnSurfaceHit(W, B2); }   // 音の第 2 段: 自機の弾が敵の天蓋の面で止まった = 面に当たった（見えだけ）
				if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); }
			Tracers.RemoveAtSwap(i);
			continue;
		}
		if (Hit.bBlockingHit)
		{
			const AXGearCCPawn* P = Cast<AXGearCCPawn>(Hit.GetActor());
			if (T.bLocalOwn && P && !P->bDead) { ++LocalHits; }   // 手元では当たって見えた（ダメージは付けない）
			if (P && P->IsLocallyControlled() && P->IsPlayerControlled()) { GapTracerHitMeT = W->GetTimeSeconds(); }   // 技の抜けを埋める回 G14: 自機への当たり = 見せ弾（技の当たりと見分ける）
			if (T.bSndOwn && !P) { XGearCCSound::NoteOwnSurfaceHit(W, Hit.ImpactPoint); }   // 音の第 2 段: 自機の弾が機体でない面で止まった（機体に当たった音はサーバーの当たりで別に鳴る = ここでは鳴らさない）
			const bool bFx2h = XGearCCFx2::On(W);
			if (T.bSndOwn && P && !P->bDead) { XGearCCFeel::Mark(TEXT("hit"), bFx2h ? TEXT("burst") : TEXT("light")); }   // C-360: 手元の見せ弾が相手に当たったコマ（新しい効果では「着弾の閃光」= 手元の予測。機体の光は当たりの知らせの瞬間 = XGearCCFeel::Confirm）
			if (P && !P->bDead && !bFx2h && (XGearCCCfg::FxP1() & 2) != 0 && XGearCCVfx::On(W))   // docs/93 P1 ②: 当たった機体が一瞬 白く光る
			{
				// 🔴 PKG1（網の監査 pkg1c 破-1・N-10 の目・docs/86 §6「敵の手元は機体を描かない」）: 透明の機体には白い写しを出さない（見通しの門は AddHitFlash の中に在る・透明の門が無かった）
				if (P->IsLookGone())
				{
					if (GXGearCCVfxOldHitGate != 0) { ++GCCOldFlashGoneHeld; } else { ++GCCOldFlashGoneShown; AddHitFlash(P); }
				}
				else { AddHitFlash(P); }
			}
			FFlash F;
			F.Pos = Hit.ImpactPoint;
			F.Team = T.Team;
			F.R = (Wp.SplashRM > 0.f) ? Wp.SplashRM * 100.f : (P ? 70.f : 40.f);
			if (bFx2h)
			{
				// P1 VFX 第 1 段: 当たった物の素材で着弾を変える。機体 = 見通しの門と透明の門の内側だけ（見えない敵の位置を光で教えない = 基準 M18）
				const int32 Ltv = XGearCCCfg::LocalTeam(W);
				int32 Surf = XGearCCFx2::SurfaceOf(Hit), ShTeam = 0;
				bool bShow = true, bX6Bk = false;   // bX6Bk = 構え（防御崩し）の弾が機体に当たった
				if (const AXGearCCWall* Wl = Cast<AXGearCCWall>(Hit.GetActor())) { ShTeam = int32(Wl->Team); }
				if (P)
				{
					bShow = !P->bDead && !P->IsLookGone() && XGearCCVfx::HitFlashGate(W, P, Ltv);
					if (bShow && (P->AltBits & 2) != 0)
					{
						// ディフェンダーのバリア（全員に届く旗と向き）: 弾の来た向きが照準の向き ±55° の内 = 守りの面の波紋（サーバーの式と同じ読み・見えだけ）
						FVector Dv = A - P->GetActorLocation(); Dv.Z = 0.0;
						const float Yd = FMath::RadiansToDegrees(FMath::Atan2(float(Dv.Y), float(Dv.X)));
						if (FMath::Abs(FMath::FindDeltaAngleDegrees(float(P->AltYaw8) * 360.f / 256.f, Yd)) <= XGearCC::Alt::BarrierHalfDeg) { Surf = XGearCCFx2::Shield; ShTeam = P->Team; }
					}
					if (bShow)
					{
						static const float Wf[3] = { 0.12f, 0.34f, 1.0f };
						const int32 Wt = XGearCCFx2::Weight(T.Weapon);
						XGearCCFeel::Flinch(P, T.Dir, Wf[Wt] * (Surf == XGearCCFx2::Shield ? 0.4f : 1.f));
						if (Surf == XGearCCFx2::Hull) { bX6Bk = X6HitNote(P, FVector(Hit.ImpactPoint), T.Shooter.Get()); }   // 🔴 VFX の本作成・1 回目: 破甲の割れ目は、見えた弾が当たった所から広がる（門の内側だけ）
						if (Surf == XGearCCFx2::Hull && !T.bSndOwn) { AddHullGlow(P, Hit.ImpactPoint, T.Team, Wt, bX6Bk ? T.Shooter.Get() : nullptr); }   // 人が操る手元の機体の弾 = 機体の光は当たりの知らせの瞬間に出す（音・印・数字と同じフレーム = C-360）
					}
				}
				const bool bMineHit = P && P->IsLocallyControlled() && P->IsPlayerControlled();   // 自機への当たり = カメラの近く → 軽い版まで（重さは揺れとのけぞりが運ぶ）
				FVector HitN = P ? FVector(-T.Dir) : FVector(Hit.ImpactNormal);
				if (const AXGearCCWall* Wn = Cast<AXGearCCWall>(Hit.GetActor()))
				{
					// 🔴 壁の面の向きは壁から読む（当たりの法線は、弾の 1 歩が壁の中から始まった回に上や横を向いた = 面に貼る波紋が寝て見えない回が在った: 同じ版の 2 本の撮影で片方だけ写らない = r2・r4）
					const FVector Fw = Wn->GetActorForwardVector();
					HitN = (FVector::DotProduct(Fw, FVector(-T.Dir)) >= 0.0) ? Fw : -Fw;
				}
				FVector HitPos = Hit.ImpactPoint;
				if (bShow && XGearCCFx2::DefMesh(W))
				{
					if (P && Surf == XGearCCFx2::Shield)
					{
						// 素材の回: 膜 = 機体の中心の球（半径 240 cm = tools/vfx/x2_meshes.py の SHL_R）。弾の道を当たった点から来た向きへ戻り、球と交わる点 = 盾の上の当たった所
						const FVector Cs = P->GetActorLocation() + FVector(0.f, 0.f, 30.f);
						const FVector Dn = FVector(T.Dir).GetSafeNormal();
						const FVector Oc = FVector(Hit.ImpactPoint) - Cs;
						const double Bq = FVector::DotProduct(Oc, Dn), Cq = Oc.SizeSquared() - 240.0 * 240.0;
						const double Disc = Bq * Bq - Cq;
						if (XGearCCFx2::ShieldForm() == 0)
						{
							// Ric 2026-12-05: 板の形 = 弾の道と板の面（機体の前 BarrierAheadM・法線 = 照準の向き）の交わる点
							const FVector Fwp = FRotator(0.f, float(P->AltYaw8) * 360.f / 256.f, 0.f).Vector();
							const double Den = FVector::DotProduct(Dn, Fwp);
							if (FMath::Abs(Den) > 0.05) { const double Tq = FVector::DotProduct(Oc - Fwp * double(Alt::BarrierAheadM * 100.f), Fwp) / Den; if (Tq > 0.0 && Tq < 700.0) { HitPos = FVector(Hit.ImpactPoint) - Dn * Tq; } }
						}
						else if (Disc > 0.0) { const double Sq = Bq + FMath::Sqrt(Disc); if (Sq > 0.0 && Sq < 700.0) { HitPos = FVector(Hit.ImpactPoint) - Dn * Sq; } }
						HitN = -Dn;
						XGearCCFx2::ShieldHit(W, P, HitPos);
					}
					else if (const AXGearCCWall* Wh = Cast<AXGearCCWall>(Hit.GetActor())) { XGearCCFx2::ShieldHit(W, Wh, Hit.ImpactPoint); }
				}
				// docs/78 §5z-13: 盾ごしの相手を破裂で隠さない = 盾に当たった破裂の重さの上限（口 1 = 軽い版 / 2 = いちばん小さい版）。当たった点 = 相手の真ん中（controls.md §5-4）
				const int32 ShCap = (P && Surf == XGearCCFx2::Shield && XGearCCFx2::DefMesh(W)) ? XGearCCFx2::ShieldHitLook().Cap : 2;
				if (bShow && !bX6Bk) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, FMath::Min(bMineHit ? 1 : 2, ShCap)); }   // 構えの弾が機体に当たった時は、紫の当たりと割れ目（XGearCCCombatView10.cpp の ReAt・BkAt）が受け持つ = ふつうの着弾は出さない（砂色の破片が割れ目の始まりを隠す）
				if (bShow && P && Surf == XGearCCFx2::Shield) { XGearCCSound::RoleBarrierBlock(W, P, HitPos); }   // 🔴 3 つ目の追記（docs/78 §5z-27）: バリアが弾を止めた音（当たった位置・見えている弾だけ）
				if (bShow && Wp.SplashRM > 0.f) { GapBlast(Hit.ImpactPoint, Hit.ImpactNormal, T.Team, Wp.SplashRM); }   // 技の抜けを埋める回 G20: 爆風の範囲（規則の半径）
			}
			else
			{
				bool bOldShow = true;
				if (P)
				{
					const bool bIn = !P->bDead && !P->IsLookGone() && XGearCCVfx::HitFlashGate(W, P, XGearCCCfg::LocalTeam(W));   // 新しい道と同じ門（透明・見通し）
					++GCCOldHitPawn;
					if (!bIn) { ++GCCOldHitOut; ++GCCOldHitWhy[P->bDead ? 0 : (P->IsLookGone() ? 1 : 2)]; if (GXGearCCVfxOldHitGate != 0) { bOldShow = false; ++GCCOldHitHeld; } else { ++GCCOldHitShownOut; } }
					const double NowOh = W->GetTimeSeconds();
					if (NowOh - GCCOldHitLogT > 5.0 || NowOh < GCCOldHitLogT - 1.0)   // 5 秒に 1 行（世界が替わって時刻が戻った時も出す）
					{
						GCCOldHitLogT = NowOh;
						UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-OLDHIT] 前の VFX の道: 機体への当たり %d・門の外 %d（倒れた %d・透明 %d・見通し %d ｜ 門の外で出した %d・止めた %d）｜ 白い写し: 透明の機体に出した %d・止めた %d ｜ xgear.CCVfxOldHitGate %d"), GCCOldHitPawn, GCCOldHitOut, GCCOldHitWhy[0], GCCOldHitWhy[1], GCCOldHitWhy[2], GCCOldHitShownOut, GCCOldHitHeld, GCCOldFlashGoneShown, GCCOldFlashGoneHeld, GXGearCCVfxOldHitGate);
					}
				}
				if (bOldShow)
				{
					if (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, Hit.ImpactPoint, Hit.ImpactNormal, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, P != nullptr, Wp.SplashRM); } else
					Flashes.Add(F);
				}
			}
			bGone = true;
		}
		else
		{
			T.Pos = B;
			T.Travel += Step / 100.f;
			if (T.Travel >= Wp.RangeM) { bGone = true; }
		}
		if (bGone) { if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); } Tracers.RemoveAtSwap(i); }
	}
	for (int32 i = Flashes.Num() - 1; i >= 0; --i)
	{
		Flashes[i].T += DeltaSeconds;
		if (Flashes[i].T >= 0.12f) { Flashes.RemoveAtSwap(i); }
	}
	// 🔴 段 4: 帯（ビーム）と区画が在る間は描く
	bool bSkillGeom = false;
	const int32 LocalTeamEarly = XGearCCCfg::LocalTeam(W);
	const bool bUnkEarly = XGearCCCfg::LocalUnknown(W);
	XGearCCCfg::NoMeTick(W, DeltaSeconds);   // 🔴 RI1 段 3（C-458）の計器（開発の版だけ・クライアントだけ）
	const AXGearCCGameState* GSv = AXGearCCGameState::Get(W);
	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }
	// 🔴 段 6（17 項の 17）: 倒れる橋の床の印 = 終盤の 20 秒前（4:40）から、橋が倒れ切るまで
	bool bBridgeMark = false;
	if (GSv && GSv->MatchStartTime >= 0.f && XGearCCExt::NumBridges() > 0 && XGearCCExt::FallRule() != 0 && GSv->Phase != EXGearCCPhase::Ended)
	{
		const float El = GSv->Elapsed();
		bool bAnyUp = false;
		for (int32 b = 0; b < XGearCCExt::NumBridges(); ++b) { if (XGearCCExt::BridgeUpFrac(b) > 0.01f) { bAnyUp = true; } }
		bBridgeMark = (El >= GSv->EndgameAtSec - 20.f) && bAnyUp;
		if (bBridgeMark) { bSkillGeom = true; }
	}
	// 🔴 段 4 波 2: 壁の下見（手元の自機がディフェンダーで Q を押している間）
	const AXGearCCPawn* MeV = nullptr;
	if (const APlayerController* PCv = W->GetFirstPlayerController()) { MeV = Cast<AXGearCCPawn>(PCv->GetPawn()); }
	const bool bWallPreview = MeV && MeV->Move && MeV->RoleIdx == 1 && MeV->Move->bSkillQ && !MeV->bDead && !(GSv && (GSv->Rule5t & 4) != 0);   // 🔴 §5t: 進む壁 = 下見は無い（押すと進む）
	if (bWallPreview) { bSkillGeom = true; }
	TArray<const AXGearCCWall*> WallsV;
	for (AXGearCCWall* Wf2 : FrWalls) { WallsV.Add(Wf2); }
	if (WallsV.Num() > 0) { bSkillGeom = true; }
	// 🔴 docs/78 §5t: ディフェンダーのバリアの板（全員に見える欄 AltBits・AltYaw8 = 隠れている機体〔透明・倒れた〕には描かない）
	TArray<const AXGearCCPawn*> BarrierV;
	for (AXGearCCPawn* Bt : FrPawns) { if ((Bt->AltBits & 2) != 0 && !Bt->bDead && !Bt->IsLookGone()) { BarrierV.Add(Bt); } }
	if (BarrierV.Num() > 0) { bSkillGeom = true; }
	const bool bX2Sh = TickX2Shields(DeltaSeconds, BarrierV);   // 素材の回: 六角の盾のメッシュ（出した = 下の前の板は描かない）
	const bool bX2Sk = XGearCCFx2::On2(W, 2) && !XGearCCFx2::Neg() && X2Ready();   // 崩した版（陰性対照）= メッシュの層を出さない
	const bool bGapX2 = XGearCCFx2::Gap(W) && X2Ready();   // 技の抜けを埋める回（Ric 2026-12-06）: G1〜G6（リペアの帯・道 2・スキャン・ドローン 2）は作ってあった新しい版を既定でも出す / xgear.CCFxGap 0 = 前の線
	const bool bTnF = bGapX2 && XGearCCFx2::TuneLook(W) && TuneReady();   // 🔴 docs/78 §5z-15・§5z-17 段 2: 回復フィールド・防弾ドーム・衛星攻撃の予告・加速パネルは XGearCCCombatView7.cpp が描く
	const bool bX2Beam = bX2Sk || bGapX2;
	//   // 素材の回・第 2 段: 区画・ビーム・道・ドローンをメッシュで描く（資産が無ければ前の線のまま）
	const bool bX2Wall = XGearCCFx2::DefMesh(W);                 // 素材の回: 壁 = 切り子の結晶の板（XGearCCWall が描く）= 前の面と縁の線は描かない
	// 🔴 監査 β P3b 3 巡目 B-2: 敵の機体に付く効果（残光・回復の輪と「＋」）= 頭上の印と同じ見通しの門（物差しは 1 つ = XGearCCVfx::FoeSeen）。機体ごとに 0.2 秒 覚える
	auto SkGate = [&](const AXGearCCPawn* Q) -> bool
	{
		if (Q) { XGearCCCfg::NoMeNote(W, 5, Q->Team, !bUnkEarly && Q->Team == LocalTeamEarly); }
		if (!Q || (!bUnkEarly && Q->Team == LocalTeamEarly)) { return true; }   // 🔴 RI1 段 3（C-458）
		const float Tq = W->GetTimeSeconds();
		if (SkSeenCache.Num() > 64) { SkSeenCache.Reset(); }
		TPair<float, bool>& C = SkSeenCache.FindOrAdd(Q);
		if (Tq >= C.Key)
		{
			C.Key = Tq + 0.2f;
			const bool bS = XGearCCVfx::FoeSeen(W, Q, LocalTeamEarly);
			if (bS) { ++SkFoeSeenN; C.Value = true; }
			else { ++SkFoeHiddenN; if (GXGearCCVfxFoeLos != 0) { ++SkFoeSkippedN; C.Value = false; } else { ++SkFoeHiddenShownN; C.Value = true; } }
		}
		return C.Value;
	};
	// ════ p252: スキルごとの効果（xgear.CCFxP1 のビット 8）。読むのは、このクライアントが今 受け取っている物だけ（機体の位置・区画・味方の印）════
	const bool bS2v = XGearCCFx2::On(W, 2);   // P1 VFX 第 2 段: 前からの線の見えを、チームの色みが残る明るさへ（× 7〜12 は昼の露出で白い線に写った = 誰の技か読めない）
	const bool bSk8 = ((XGearCCCfg::FxP1() & 8) != 0 || XGearCCFx2::On(W, 2)) && XGearCCVfx::On(W);   // P1 VFX 第 2 段: 前に作ったスキルごとの線の見え（ビット 8・既定は切だった）を、第 2 段では入れる
	if (bSk8)
	{
		// ① ブレードラッシュ: 位置の差から速さを読む（0.12 秒の窓 = 30 /s で届く他機の姿でも 1 フレームの跳ねで誤らない）
		for (int32 Ti = 0; Ti < 2; ++Ti)
		{
			for (AActor* E : TeamActors[Ti])
			{
				const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
				if (!P || P->RoleIdx != 0) { continue; }
				FRushWin& Rw = RushWin.FindOrAdd(P);
				const FVector NowP = P->GetActorLocation();
				Rw.Cool = FMath::Max(0.f, Rw.Cool - DeltaSeconds);
				if (!Rw.bInit || P->bDead) { Rw.bInit = true; Rw.P0 = NowP; Rw.T = 0.f; continue; }
				Rw.T += DeltaSeconds;
				if (Rw.T >= 0.12f)
				{
					const float DistM = float(FVector::Dist2D(Rw.P0, NowP)) / 100.f;
					const float Spd = DistM / Rw.T;
					if (Spd > 45.f && DistM < 14.f && Rw.Cool <= 0.f)   // 突進 = 63 m/s（22 m ÷ 0.35 秒）。14 m 超の跳び = 置き直し・復帰
					{
						Rw.Cool = 1.5f;
						if (!SkGate(P)) { Rw.P0 = NowP; Rw.T = 0.f; continue; }   // 🔴 B-2: 見通しの無い敵の突進は描かない
						FSkillFx Fx; Fx.Kind = 1; Fx.Pos = Rw.P0; Fx.Pos2 = NowP; Fx.Team = P->Team; Fx.Dur = 0.60f; Fx.Pawn = P;
						SkillFx.Add(Fx);
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] ブレードラッシュの残光: %s（チーム %d）・窓の速さ %.0f m/s（線 45）"), *P->GetName(), P->Team, Spd);
					}
					Rw.P0 = NowP; Rw.T = 0.f;
				}
			}
		}
		// ③ リコンスキャン: 味方にだけ届く印のうち HP つき（= スキャンの印）の終わりの時刻が伸びた = 今 かけた
		const AXGearCCTeamState* Ts8 = AXGearCCTeamState::Get(W, LocalTeamEarly);
		if (Ts8 && GSv)
		{
			float MaxEnd = 0.f;
			for (const FXGearCCMark& M : XGearCCJam::Marks(Ts8)) { if (M.TargetHP >= 0) { MaxEnd = FMath::Max(MaxEnd, M.EndTime); } }
			if (MaxEnd > ScanMarkEnd + 1.5f && MaxEnd - GSv->Now() > Skill::ScanSec - 1.0f)
			{
				for (AActor* E : TeamActors[FMath::Clamp(LocalTeamEarly, 0, 1)])
				{
					const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
					if (!P || P->RoleIdx != 3 || P->bDead) { continue; }   // 監査 3 巡目 L-1: 分身の欄（サーバーだけ）は読まない
					FSkillFx Fx; Fx.Kind = 2; Fx.Pos = P->GetActorLocation(); Fx.Team = P->Team; Fx.Dur = 0.80f; Fx.R = Skill::ScanRM; Fx.Pawn = P;   // r2: 出した機体（縁の閃き）
					SkillFx.Add(Fx);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] リコンスキャンの輪: %s から r %.0f m（味方の印の終わり %.1f → %.1f）"), *P->GetName(), Skill::ScanRM, ScanMarkEnd, MaxEnd);
					break;
				}
			}
			ScanMarkEnd = FMath::Max(ScanMarkEnd, MaxEnd);
		}
		// ② サテライトレイ: 前触れの区画を覚え、終わりの時刻を越えた瞬間に 1 回（区画が配列から消える刻みに依らない）
		if (GSv)
		{
			for (const FXGearCCField& Fd : GSv->Fields)
			{
				if (Fd.Kind != 4 || GSv->Now() >= Fd.EndTime) { continue; }
				const uint32 Key = HashCombine(GetTypeHash(FVector(Fd.Pos)), GetTypeHash(Fd.EndTime));
				if (!RayPending.Contains(Key)) { FSkillFx Fx; Fx.Kind = 3; Fx.Pos = FVector(Fd.Pos); Fx.Team = int32(Fd.Team); Fx.Dur = 0.55f; Fx.R = Fd.R; Fx.T = Fd.EndTime; RayPending.Add(Key, Fx); }
			}
			for (auto It = RayPending.CreateIterator(); It; ++It)
			{
				const float EndT = It.Value().T;
				if (GSv->Now() < EndT) { continue; }
				if (GSv->Now() - EndT < 0.5f)
				{
					FSkillFx Fx = It.Value(); Fx.T = 0.f;
					if (!XGearCCFx2::On(W, 2)) { SkillFx.Add(Fx); }   // 第 2 段では新しい着弾が出る = 前の光の板（近くで画面を白く覆った）は出さない
					if (!XGearCCFx2::On(W, 2)) { XGearCCVfx::Hit(W, Fx.Pos, FVector::UpVector, Fx.Team, LocalTeamEarly, 1, false, Fx.R); }   // 当たりの欠片（重い弾の当たりの系）。第 2 段では新しい着弾（Sk_Ray_Strike）が出る = 重ねない
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] サテライトレイの着弾: (%.0f, %.0f) r %.1f m（終わりの時刻から %.2f 秒）"), Fx.Pos.X, Fx.Pos.Y, Fx.R, GSv->Now() - EndT);
				}
				It.RemoveCurrent();
			}
		}
	}
	else if (SkillFx.Num() > 0 || RayPending.Num() > 0) { SkillFx.Reset(); RayPending.Reset(); }
	for (int32 i = SkillFx.Num() - 1; i >= 0; --i)
	{
		FSkillFx& Fx = SkillFx[i];
		Fx.T += DeltaSeconds;
		if (Fx.Kind == 1 && Fx.T < 0.40f && Fx.Pawn.IsValid() && !Fx.Pawn->bDead && SkGate(Fx.Pawn.Get())) { Fx.Pos2 = Fx.Pawn->GetActorLocation(); }   // 突進の間は先が機体に付く
		if (Fx.T >= Fx.Dur) { SkillFx.RemoveAtSwap(i); }
	}
	if (SkillFx.Num() > 0) { bSkillGeom = true; }
	TArray<const AXGearCCDrone*> DronesV;
	for (AXGearCCDrone* Dt2 : FrDrones) { DronesV.Add(Dt2); }
	if (DronesV.Num() > 0) { bSkillGeom = true; }
	const AXGearCCTeamState* TsV = AXGearCCTeamState::Get(W, LocalTeamEarly);
	if (TsV && TsV->Lands.Num() > 0) { bSkillGeom = true; }
	for (AActor* E : TeamActors[0]) { const AXGearCCPawn* P = Cast<AXGearCCPawn>(E); if (P && (P->BeamAlly || P->BeamFoe)) { bSkillGeom = true; } }
	for (AActor* E : TeamActors[1]) { const AXGearCCPawn* P = Cast<AXGearCCPawn>(E); if (P && (P->BeamAlly || P->BeamFoe)) { bSkillGeom = true; } }
	// ---- 描く（1 枚の手続きメッシュ）----
	if (Tracers.Num() == 0 && Flashes.Num() == 0 && !bSkillGeom)
	{
		if (bHadGeom) { Mesh->ClearAllMeshSections(); bHadGeom = false; }
		return;
	}
	FVector CamP = FVector::ZeroVector;
	FRotator CamR = FRotator::ZeroRotator;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
	const int32 LocalTeam = XGearCCCfg::LocalTeam(W);
	TArray<FVector> V;
	TArray<int32> Tri;
	TArray<FVector> Nrm;
	TArray<FVector2D> UV;
	TArray<FLinearColor> Col;
	TArray<FProcMeshTangent> Tan;
	auto Quad = [&](const FVector& P0, const FVector& P1, const FVector& Side, const FLinearColor& C0, const FLinearColor& C1)
	{
		const int32 B0 = V.Num();
		V.Add(P0 - Side); V.Add(P0 + Side); V.Add(P1 + Side); V.Add(P1 - Side);
		// 🔴 段 4: 色 × 光の強さ（1 より上）で渡された物を、材の倍率で割って入れる（不透明度は 1 で頭打ち）
		const FLinearColor A0(C0.R / ViewHdrK, C0.G / ViewHdrK, C0.B / ViewHdrK, FMath::Min(C0.A, 1.f)), A1(C1.R / ViewHdrK, C1.G / ViewHdrK, C1.B / ViewHdrK, FMath::Min(C1.A, 1.f));
		Col.Add(A0); Col.Add(A0); Col.Add(A1); Col.Add(A1);
		for (int32 k = 0; k < 4; ++k) { Nrm.Add(FVector::UpVector); UV.Add(FVector2D::ZeroVector); Tan.Add(FProcMeshTangent(1.f, 0.f, 0.f)); }
		Tri.Append({ B0, B0 + 1, B0 + 2, B0, B0 + 2, B0 + 3, B0, B0 + 2, B0 + 1, B0, B0 + 3, B0 + 2 });   // 両面
	};
	// 🔴 段 6 b: 先細りの面（両端の幅が違う）。カメラの近くで板に見えないように、幅は画面の上の角で頭打ちにする（xgear.CCFxLook 1）
	const bool bFx = XGearCCCfg::FxLook() != 0;
	auto QuadT = [&](const FVector& P0, const FVector& P1, const FVector& S0, const FVector& S1, const FLinearColor& C0, const FLinearColor& C1)
	{
		const int32 B0 = V.Num();
		V.Add(P0 - S0); V.Add(P0 + S0); V.Add(P1 + S1); V.Add(P1 - S1);
		const FLinearColor A0(C0.R / ViewHdrK, C0.G / ViewHdrK, C0.B / ViewHdrK, FMath::Min(C0.A, 1.f)), A1(C1.R / ViewHdrK, C1.G / ViewHdrK, C1.B / ViewHdrK, FMath::Min(C1.A, 1.f));
		Col.Add(A0); Col.Add(A0); Col.Add(A1); Col.Add(A1);
		for (int32 k = 0; k < 4; ++k) { Nrm.Add(FVector::UpVector); UV.Add(FVector2D::ZeroVector); Tan.Add(FProcMeshTangent(1.f, 0.f, 0.f)); }
		Tri.Append({ B0, B0 + 1, B0 + 2, B0, B0 + 2, B0 + 3, B0, B0 + 2, B0 + 1, B0, B0 + 3, B0 + 2 });
	};
	// 🔴 外しの回: 途切れた輪（点線の 1 つ = 3 節・両端は透けて消える = 角のある板に見えない）。1 つの描画に束ねる
	auto DashRing = [&](const FVector& Cn, float RCm, int32 Nd, float Duty, float HalfH, const FLinearColor& Cc, float Spin, float Jit)
	{
		const float Tj = FMath::FloorToFloat(W->GetTimeSeconds() * 24.f);
		for (int32 k = 0; k < Nd; ++k)
		{
			const float Ab = 6.2831853f * float(k) / float(Nd) + Spin, Aw = 6.2831853f * Duty / float(Nd);
			const float Rk = RCm * (1.f + Jit * (FMath::Frac(FMath::Abs(FMath::Sin(float(k) * 12.9898f + Tj * 78.233f)) * 43758.5f) - 0.5f));
			static const float U[4] = { 0.f, 0.25f, 0.75f, 1.f }, Al[4] = { 0.f, 1.f, 1.f, 0.f };
			FVector Pd = Cn + FVector(FMath::Cos(Ab), FMath::Sin(Ab), 0.f) * Rk;
			for (int32 s = 1; s < 4; ++s)
			{
				const float As = Ab + Aw * U[s];
				const FVector Cu = Cn + FVector(FMath::Cos(As), FMath::Sin(As), 0.f) * Rk;
				Quad(Pd, Cu, FVector(0.f, 0.f, HalfH), FLinearColor(Cc.R, Cc.G, Cc.B, Cc.A * Al[s - 1]), FLinearColor(Cc.R, Cc.G, Cc.B, Cc.A * Al[s]));
				Pd = Cu;
			}
		}
	};
	for (const FTracer& T : Tracers)
	{
		const FWeapon& Wp = XGearCCCfg::WeaponOf(T.Weapon, XGearCCCfg::TuneOf(GetWorld()));
		const FLinearColor Tc = XGearCCCfg::TeamColor(T.Team, LocalTeam);
		const FLinearColor Head = FLinearColor(Tc.R * 0.5f + 0.5f, Tc.G * 0.5f + 0.5f, Tc.B * 0.5f + 0.5f, 1.f) * Wp.TracerGlow;   // 先は白に寄せる（芯）
		const FLinearColor Tail = FLinearColor(Tc.R, Tc.G, Tc.B, 1.f) * (Wp.TracerGlow * 0.15f);
		float Len = FMath::Min(Wp.SpeedMps * 100.f * Wp.TracerSec, FMath::Max(T.Travel * 100.f, 30.f));
		if (T.Fx.IsValid()) { continue; }   // docs/93 P1 ②（p205）: 筋（Niagara）が出ている弾 = 四角を描かない（r1 = 色の無い白い板が残って見えた）
		const FVector P1 = T.Pos, P0 = T.Pos - T.Dir * Len;
		const FVector Side = FVector::CrossProduct(T.Dir, (CamP - P1).GetSafeNormal()).GetSafeNormal() * (Wp.TracerWidthM * 50.f);
		if (bFx)
		{
			const FVector S1 = Side.GetSafeNormal() * FMath::Min(Wp.TracerWidthM * 50.f, FMath::Max(1.5f, float(FVector::Dist(CamP, P1)) * 0.006f));
			QuadT(P0, P1, S1 * 0.12f, S1, Tail, Head);   // 尾は細く = 板でなく弾の形
		}
		else { Quad(P0, P1, Side, Tail, Head); }
	}
	for (const FFlash& F : Flashes)
	{
		const float K = 1.f - F.T / 0.12f;
		const FLinearColor Tc = XGearCCCfg::TeamColor(F.Team, LocalTeam);
		const FLinearColor C = FLinearColor(Tc.R * 0.4f + 0.6f, Tc.G * 0.4f + 0.6f, Tc.B * 0.4f + 0.6f, 1.f) * (10.f * K);
		const FVector Right = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y), Up = FRotationMatrix(CamR).GetUnitAxis(EAxis::Z);
		const float R = F.R * (0.4f + 0.6f * (1.f - K));
		if (bFx)
		{
			// 4 本の先細りの光条（カメラの近くでは小さく = 四角い塊に見えない）
			const float Rc = FMath::Min(R, FMath::Max(8.f, float(FVector::Dist(CamP, F.Pos)) * 0.045f));
			const FLinearColor C0(C.R * 0.2f, C.G * 0.2f, C.B * 0.2f, C.A);
			QuadT(F.Pos, F.Pos + Up * Rc, Right * (Rc * 0.11f), FVector::ZeroVector, C, C0);
			QuadT(F.Pos, F.Pos - Up * Rc, Right * (Rc * 0.11f), FVector::ZeroVector, C, C0);
			QuadT(F.Pos, F.Pos + Right * Rc, Up * (Rc * 0.11f), FVector::ZeroVector, C, C0);
			QuadT(F.Pos, F.Pos - Right * Rc, Up * (Rc * 0.11f), FVector::ZeroVector, C, C0);
		}
		else
		{
			Quad(F.Pos - Up * R, F.Pos + Up * R, Right * (R * 0.18f), C, C);   // 十字の火花（球を描かない）
			Quad(F.Pos - Right * R, F.Pos + Right * R, Up * (R * 0.18f), C, C);
		}
	}
	// 🔴 段 4: 帯。リペア = 緑の弧（出し手と相手の間を上へふくらむ弧でつなぐ = docs/88 S6）/ スタン = 琥珀の直線
	if (bSkillGeom)
	{
		const float Tm = W->GetTimeSeconds();
		for (int32 Tmi = 0; Tmi < 2; ++Tmi)
		{
			for (AActor* E : TeamActors[Tmi])
			{
				const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
				if (!P || P->bDead) { continue; }
				if (const AXGearCCPawn* A = P->BeamAlly)
				{
					const float Hb = (bGapX2 && !bX2Sk) ? 30.f : 60.f;   // 技の抜けを埋める回 r2: + 60 cm の端は自機の上に浮いて「照準の十字から出る」に見えた（批評）= 船体の上面
					// 🔴 技の抜けを埋める回 r4: 自機の端は「照準の点から出る・照準の点で終わる」に見えた（批評 r3）= 画面の位置から置いた自機の差（XGearCCCombatView6.cpp の OwnAt）
					const APawn* MeB = W->GetFirstPlayerController() ? W->GetFirstPlayerController()->GetPawn() : nullptr;
					const bool bOwnOff = (bGapX2 && !bX2Sk) && bGapOwnOff;
					const FVector P0 = (bOwnOff && P == MeB) ? P->GetActorLocation() + GapOwnOff[0] : P->GetActorLocation() + FVector(0.f, 0.f, Hb);
					const FVector P2 = (bOwnOff && A == MeB) ? A->GetActorLocation() + GapOwnOff[1] : A->GetActorLocation() + FVector(0.f, 0.f, bOwnOff ? 8.f : Hb);   // r5: 先は味方の船体（上へ抜けた）
					const FVector P1 = (P0 + P2) * 0.5f + FVector(0.f, 0.f, 0.18f * float(FVector::Dist(P0, P2)));
					const FLinearColor G = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * (bS2v ? (3.0f + 0.8f * FMath::Sin(Tm * 9.f)) : (9.f + 3.f * FMath::Sin(Tm * 9.f)));
					if (bSk8)
					{
						// p252 ⑥: 出し手の足元の緑の輪 + 相手の上の「＋」（docs/89 §4.3）
						FLinearColor Gr(G.R * 0.55f, G.G * 0.55f, G.B * 0.55f, 0.6f);
						const FVector Cf0 = P->GetActorLocation() - FVector(0.f, 0.f, 30.f);
						FVector Pr = Cf0 + FVector(160.f, 0.f, 0.f);
						const bool bRingOk = SkGate(P), bPlusOk = SkGate(A);   // 🔴 B-2: 敵の出し手の輪・敵の相手の「＋」は見通しの門の内
						if (bX2Beam && bRingOk && !(bGapX2 && !bX2Sk)) { X2Draw((uint64(GetTypeHash(P)) << 8) | 3, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Cf0 - FVector(0.f, 0.f, 6.f), FVector(1.7f)), FLinearColor(0.10f, 1.f, 0.32f, 0.8f), 14.f, 0.6f, 1.f, 0.5f); }
						for (int32 k = 1; !bX2Beam && bRingOk && k <= 24; ++k)
						{
							const float Ang = 6.2831853f * float(k) / 24.f;
							const FVector Cu = Cf0 + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * 160.f;
							Quad(Pr, Cu, FVector(0.f, 0.f, 8.f), Gr, Gr);
							Pr = Cu;
						}
						const FVector CamRt = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y), CamUp = FRotationMatrix(CamR).GetUnitAxis(EAxis::Z);
						const FVector Pc = A->GetActorLocation() + FVector(0.f, 0.f, 200.f + 10.f * FMath::Sin(Tm * 4.f));
						if (bPlusOk && !bGapX2)   // 技の抜けを埋める回 G9: 相手の「＋」は昇る「＋」の粒と受ける輪（XGearCCCombatView6.cpp）
						{
							Quad(Pc - CamRt * 24.f, Pc + CamRt * 24.f, CamUp * 6.f, G, G);
							Quad(Pc - CamUp * 24.f, Pc + CamUp * 24.f, CamRt * 6.f, G, G);
						}
					}
					if (bX2Beam)
					{
						const bool bGapB = bGapX2 && !bX2Sk;
						DrawX2Beam((uint64(GetTypeHash(P)) << 8) | 1, P0, P2, FLinearColor(0.10f, 1.f, 0.32f, 1.f), bGapB ? ((P == MeB) ? 44.f : 72.f) : 110.f, 0.f, 1.f, (bGapB ? 0.09f : 0.18f) * float(FVector::Dist(P0, P2)), bGapB ? 0.65f : 0.f);   // r5: 芯の無いもやの帯（批評 r4）= 細く・白みを減らす
						// 技の抜けを埋める回 r2: 「白い結晶の壁の前で溶ける・味方に降りて見えない」（批評）= 同じ弧の芯の一本（P1 = 2）
						if (bGapB) { DrawX2Beam((uint64(GetTypeHash(P)) << 8) | 4, P0, P2, FLinearColor(0.22f, 0.85f, 0.34f, 1.f), (P == MeB) ? 22.f : 36.f, 2.f, 1.f, 0.09f * float(FVector::Dist(P0, P2)), 0.85f); }   // r4: 白っぽい薄緑の煙（批評 r3）= 濃い緑・白みを減らす   // r3: 芯を太く・色で（淡いミントのらせんが白い結晶に溶けた）
					}   // 技の抜けを埋める回 G1: 既定では前の線と同じ弧の高さ・白みを減らす（明るい背景で淡く写った）   // 素材の回: 2 本の縒りが流れる帯（弧）
					FVector Prev = P0;
					for (int32 k = 1; !bX2Beam && k <= 12; ++k)
					{
						const float U = float(k) / 12.f;
						const FVector Cur = FMath::Lerp(FMath::Lerp(P0, P1, U), FMath::Lerp(P1, P2, U), U);
						const float Dn = float(FVector::Dist(CamP, Cur));
						const FVector Side = FVector::CrossProduct((Cur - Prev).GetSafeNormal(), (CamP - Cur).GetSafeNormal()).GetSafeNormal() * (bFx ? FMath::Min(14.f, FMath::Max(1.5f, Dn * 0.007f)) : 14.f);
						if (bFx)
						{
							// 外 = 淡い緑・芯 = 明るい細い線。カメラの近くは暗く（画面を切る板にしない）
							const float Kn = FMath::Clamp(Dn / 900.f, 0.30f, 1.f);
							const FLinearColor Gd(G.R * 0.28f * Kn, G.G * 0.28f * Kn, G.B * 0.28f * Kn, 1.f), Gc(G.R * 0.9f * Kn, G.G * 0.9f * Kn, G.B * 0.9f * Kn, 1.f);
							Quad(Prev, Cur, Side, Gd, Gd);
							Quad(Prev, Cur, Side * 0.32f, Gc, Gc);
						}
						else { Quad(Prev, Cur, Side, G, G); }
						Prev = Cur;
					}
				}
				if (const AXGearCCPawn* F = P->BeamFoe)
				{
					const FVector P0 = P->GetActorLocation() + FVector(0.f, 0.f, 60.f), P2 = F->GetActorLocation() + FVector(0.f, 0.f, 60.f);
					const bool bStunned = (F->StatusBits & 1) != 0;
					const FLinearColor Am = FLinearColor(1.f, 0.62f, 0.12f, 1.f) * (bS2v ? (bStunned ? 4.6f : 2.8f) : (bStunned ? 16.f : 8.f));
					const FVector Side = FVector::CrossProduct((P2 - P0).GetSafeNormal(), (CamP - P2).GetSafeNormal()).GetSafeNormal()
					                     * FMath::Min(bStunned ? 12.f : 7.f, bFx ? FMath::Max(1.5f, float(FMath::PointDistToSegment(CamP, P0, P2)) * 0.007f) : 100.f);
					const bool bStun2 = bX2Sk && XGearCCFx2::Stun2() != 0;
					if (bStun2) { DrawX2Beam((uint64(GetTypeHash(P)) << 8) | 2, P0, P2, FLinearColor(1.f, 0.62f, 0.12f, 1.f), bStunned ? 170.f : 120.f, 1.f, bStunned ? 1.f : 0.5f, 0.f); }
					else
					if (bSk8 && !(bGapX2 && !bX2Sk))   // 技の抜けを埋める回 r2: 細い折れ線 1 本は「デバッグの線」に見えた（批評）= 主は XGearCCCombatView6.cpp の稲妻の帯
					{
						// p252 ⑦: 稲妻の折れ線（麻痺で振れが大きい・1/24 秒ごとに形が変わる）
						const FVector Dn = P2 - P0;
						const FVector Perp = Side.GetSafeNormal();
						const int32 Nz = FMath::Clamp(int32(Dn.Size() / 180.0), 4, 14);
						const float Tz = FMath::FloorToFloat(Tm * 24.f);
						FVector Pz = P0;
						for (int32 k = 1; k <= Nz; ++k)
						{
							const float J = (k == Nz) ? 0.f : (FMath::Frac(FMath::Sin(float(k) * 12.9898f + Tz * 78.233f) * 43758.5f) - 0.5f) * 2.f * (bStunned ? 34.f : 20.f);
							const FVector Cu = P0 + Dn * (float(k) / float(Nz)) + Perp * J;
							Quad(Pz, Cu, Side, Am, Am);
							Pz = Cu;
						}
					}
					else if (!(bGapX2 && !bX2Sk)) { Quad(P0, P2, Side, Am, Am); }
				}
			}
		}
		// 区画 = 床の輪（回復 = 緑）。面を塗らない = 線だけ（軽さ）
		if (GSv)
		{
			if (bX2Sk) { DrawX2Fields(GSv, LocalTeam, CamP); }   // 素材の回: 区画（回復・アンカー・天蓋・レイの前触れ・衝撃・道）はメッシュで描く
			else if (bGapX2) { DrawX2Fields(GSv, LocalTeam, CamP, (1u << 6) | (bTnF ? 0u : (1u << 3))); }
			if (bTnF && !bX2Sk) { DrawTuneFields(GSv, LocalTeam, CamP); }   // 技の抜けを埋める回: 道（G2 G3）と天蓋（G15 の波紋の器）は既定でもメッシュで
			// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 E）: 置く物（ノイズビーコン 9・監視センサー 10）と補修キットの仮の見え = 線の帯だけ（面を塗らない・薄い菱形の結晶片を使わない・
			//    チームの色は本体の上の小さい輪だけ）。弾の当たりの球（上 0.8 m・半径 0.9 m）の中に本体が収まる大きさ。絵は設計ディレクターが作る
			if ((GSv->RuleRi & 32) != 0)
			{
				const float Tw5 = W->GetTimeSeconds();
				auto RingH = [&](const FVector& Cn, float Rcm, float ThCm, const FLinearColor& Cc, int32 Seg)
				{
					FVector Pv = Cn + FVector(Rcm, 0.f, 0.f);
					for (int32 k = 1; k <= Seg; ++k)
					{
						const float Az = 2.f * PI * float(k) / float(Seg);
						const FVector Pn = Cn + FVector(FMath::Cos(Az), FMath::Sin(Az), 0.f) * Rcm;
						Quad(Pv, Pn, FVector(0.f, 0.f, ThCm), Cc, Cc);
						Pv = Pn;
					}
				};
				auto Post = [&](const FVector& A0, const FVector& A1, float ThCm, const FLinearColor& Cc)
				{
					const FVector Sd = FVector::CrossProduct((A1 - A0).GetSafeNormal(), (CamP - A0).GetSafeNormal()).GetSafeNormal() * ThCm;
					Quad(A0, A1, Sd, Cc, Cc);
				};
				const AXGearCCTeamState* Ts5 = AXGearCCTeamState::Get(W, LocalTeam);
				for (const FXGearCCField& Fd : GSv->Fields)
				{
					if ((Fd.Kind != 9 && Fd.Kind != 10) || GSv->Now() >= Fd.EndTime) { continue; }
					const bool bBea = (Fd.Kind == 9), bMineD = (int32(Fd.Team) == LocalTeam);
					FLinearColor Cd = (bBea ? FLinearColor(1.f, 0.24f, 0.85f, 1.f) : FLinearColor(1.f, 0.52f, 0.10f, 1.f)) * 2.2f;
					Cd.A = 0.85f;
					const FVector B0(Fd.Pos);
					const FVector Hd = B0 + FVector(0.f, 0.f, bBea ? 165.f : 120.f);
					if (bBea)
					{
						Post(B0, Hd, 6.f, Cd);                                   // 短い柱
						RingH(Hd, 38.f, 7.f, Cd, 12);                            // 頭の輪
						RingH(B0 + FVector(0.f, 0.f, 80.f), 60.f, 3.f, Cd, 12);  // 胴の輪
					}
					else
					{
						const float Y0 = FMath::DegreesToRadians(Fd.Yaw);
						for (int32 l = 0; l < 3; ++l) { const float Az = Y0 + 2.f * PI * float(l) / 3.f; Post(B0 + FVector(FMath::Cos(Az), FMath::Sin(Az), 0.f) * 55.f, Hd - FVector(0.f, 0.f, 20.f), 4.f, Cd); }   // 三脚
						RingH(Hd, 34.f, 5.f, Cd, 12);                            // 頭の円盤（輪 2 本）
						RingH(Hd, 18.f, 5.f, Cd, 8);
					}
					{
						const FLinearColor Tc5 = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
						FLinearColor Ct5 = FLinearColor(Tc5.R, Tc5.G, Tc5.B, 1.f) * 2.0f;
						Ct5.A = 0.9f;
						RingH(Hd + FVector(0.f, 0.f, 34.f), 10.f, 5.f, Ct5, 6);   // 持ち主の印（相対色）
					}
					if (bBea || bMineD)   // 範囲の輪: ビーコン = 両チームに見える / センサー = 置いた側だけ
					{
						FLinearColor Cr5 = Cd;
						Cr5.A = 0.38f;
						RingH(B0 + FVector(0.f, 0.f, 6.f), Fd.R * 100.f, 5.f, Cr5, 56);
						const float Ph = FMath::Frac((Tw5 - Fd.StartTime) * (bBea ? 0.5f : 1.0f));
						FLinearColor Cp5 = Cd;
						Cp5.A = 0.30f * (1.f - Ph);
						RingH(B0 + FVector(0.f, 0.f, 6.f), Fd.R * 100.f * (0.08f + 0.92f * (1.f - FMath::Square(1.f - Ph))), 4.f, Cp5, 40);   // 広がる輪（減速）
					}
					if (!bBea && bMineD && Ts5)   // センサーが捉えた敵へ細い線（置いた側だけ・届いている味方だけの器から）
					{
						FLinearColor Cl5 = Cd;
						Cl5.A = 0.55f;
						for (const TObjectPtr<AXGearCCPawn>& E : XGearCCJam::Seen(Ts5))
						{
							if (!E || E->bDead || FVector::DistSquared2D(E->GetActorLocation(), B0) > FMath::Square(Fd.R * 100.f)) { continue; }
							Post(Hd, E->GetActorLocation(), 2.5f, Cl5);
							++NDeployLink;
						}
					}
					++NDeployDrawn;
				}
				// ---- 補修キットの「直った」: 変わり目を拾う ----
				for (TActorIterator<AXGearCCWall> Itw(W); Itw; ++Itw)
				{
					int32 Sum = 0, Nn = 0;
					for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { if ((Itw->Mask & (1 << i)) != 0) { Sum += int32(Itw->Hp8[i]); ++Nn; } }
					int32* Pv = KitWallHp.Find(*Itw);
					if (Pv && Sum >= *Pv + 40 && Nn > 0)
					{
						FKitFx Fx; Fx.Pos = Itw->GetActorLocation(); Fx.Yaw = Itw->GetActorRotation().Yaw; Fx.HalfW = 2.5f * Skill::WallNodeWM * 100.f; Fx.T0 = Tw5;
						KitFx.Add(Fx); ++NKitFxWall;
					}
					if (Pv) { *Pv = Sum; } else { if (KitWallHp.Num() > 64) { KitWallHp.Reset(); } KitWallHp.Add(*Itw, Sum); }
				}
				for (const FXGearCCField& Fd : GSv->Fields)
				{
					if (Fd.Kind != 3) { continue; }
					const uint32 Kk = XGearCCFieldKey(Fd);
					float* Pe = KitDomeEnd.Find(Kk);
					if (Pe && Fd.EndTime > *Pe + 0.5f)
					{
						FKitFx Fx; Fx.Pos = FVector(Fd.Pos); Fx.R = Fd.R * 100.f; Fx.T0 = Tw5; Fx.bDome = true;
						KitFx.Add(Fx); ++NKitFxDome;
					}
					if (Pe) { *Pe = Fd.EndTime; } else { if (KitDomeEnd.Num() > 64) { KitDomeEnd.Reset(); } KitDomeEnd.Add(Kk, Fd.EndTime); }
				}
				// ---- 描く: 淡い氷の水色の横の線 2 本が、下から上へ 0.45 秒で走る（現れる = 減速・消える = 薄くなる）----
				for (int32 i = KitFx.Num() - 1; i >= 0; --i)
				{
					const FKitFx& Fx = KitFx[i];
					const float Kt = (Tw5 - Fx.T0) / 0.45f;
					if (Kt < 0.f || Kt >= 1.25f) { KitFx.RemoveAtSwap(i); continue; }
					for (int32 l = 0; l < 2; ++l)
					{
						const float Kl = Kt - 0.25f * float(l);
						if (Kl < 0.f || Kl > 1.f) { continue; }
						const float Ke = 1.f - FMath::Square(1.f - Kl);
						FLinearColor Ck = FLinearColor(0.80f, 0.95f, 1.f, 1.f) * 2.4f;
						Ck.A = 0.85f * (1.f - Kl);
						if (Fx.bDome)
						{
							const float Zz = Fx.R * 0.96f * Ke;
							RingH(Fx.Pos + FVector(0.f, 0.f, Zz - 30.f), FMath::Sqrt(FMath::Max(Fx.R * Fx.R - Zz * Zz, 1.f)), 7.f, Ck, 40);
						}
						else
						{
							const float Yk = FMath::DegreesToRadians(Fx.Yaw);
							const FVector Rt5(-FMath::Sin(Yk), FMath::Cos(Yk), 0.f);
							const FVector Cz = Fx.Pos + FVector(0.f, 0.f, Skill::WallHeightM * 100.f * Ke);
							Quad(Cz - Rt5 * Fx.HalfW, Cz + Rt5 * Fx.HalfW, FVector(0.f, 0.f, 6.f), Ck, Ck);
						}
					}
				}
				if (Tw5 - RdmViewLogT >= 10.f)
				{
					RdmViewLogT = Tw5;
					UE_LOG(LogTemp, Warning, TEXT("[CC-RDM-VIEW] 置く物を描いた 延べ %d コマ・センサーの線 延べ %d ｜ 補修キットの見え 壁 %d・天蓋 %d（いま %d）"), NDeployDrawn, NDeployLink, NKitFxWall, NKitFxDome, KitFx.Num());
				}
			}
			for (const FXGearCCField& Fd : GSv->Fields)
			{
				if (bX2Sk) { break; }
				if (bGapX2 && Fd.Kind == 6) { continue; }   // 技の抜けを埋める回: 道はメッシュで描いた（天蓋は前の線の見えのまま + 波紋の層 = G15）
				if (GSv->Now() >= Fd.EndTime) { continue; }   // 終わった区画は描かない（配り直しが届く前でも）
				if (Fd.Kind == 9 || Fd.Kind == 10) { continue; }   // 🔴 RI1 段 5a: 置く物（ビーコン・センサー）は自分の見えが描く（既定の輪を出さない）
				if (Fd.Kind == 5 && !FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f) && X6On(2)) { continue; }   // 🔴 VFX の本作成・1 回目: 衝撃は TickX6 が描く（太さが一定の古い輪を重ねない）。ジャミングパルスは前のまま
				if (Fd.Kind == 1 && int32(Fd.Team) != LocalTeam && XGearCCFx2::Plain(W))
				{
					// 🔴 外しの回 4: 敵の回復フィールドの縁 = 途切れた帯（持ち主の色。味方の縁 = 切れ目の無い帯 = XGearCCCombatView7.cpp）
					const FX2Seen* Sn1 = X2FieldSeen.Find(XGearCCFieldKey(Fd));
					const float Oa1 = FMath::Clamp((Fd.EndTime - GSv->Now()) / 0.40f, 0.f, 1.f);
					const FLinearColor Tf1 = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
					DashRing(FVector(Fd.Pos.X, Fd.Pos.Y, (Sn1 ? Sn1->FloorZ : float(Fd.Pos.Z) - 60.f) + 18.f), Fd.R * 100.f, 30, 0.60f, 8.5f, FLinearColor(Tf1.R * 2.0f, Tf1.G * 2.0f, Tf1.B * 2.0f, 0.95f * Oa1), W->GetTimeSeconds() * 0.05f, 0.f);
				}
				if (bTnF && (Fd.Kind == 1 || Fd.Kind == 3 || Fd.Kind == 7 || (Fd.Kind == 4 && Fd.StartTime > 0.f))) { continue; }   // 🔴 段 2: 新しい見えが描く
				if (Fd.Kind == 8 && bGapX2 && X3Ready()) { continue; }   // 🔴 RI1 段 2: スローフィールドは X3 の見え（XGearCCCombatView8.cpp の TickX3Real）が描く
				const float Dur4 = (Fd.StartTime > 0.f) ? FMath::Max(Fd.EndTime - Fd.StartTime, 0.1f) : Skill::RayWindupSec;   // 🔴 docs/78 §5z-15: 衛星攻撃の予告は自分の長さを持つ（StartTime > 0）
				// 区画の色: 1 回復 = 緑 / 2 アンカー = 琥珀 / 3 天蓋 = 置いた側の色
				const FLinearColor Tcf = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
				FLinearColor C = ((Fd.Kind == 2) ? FLinearColor(1.f, 0.55f, 0.15f, 1.f) : ((Fd.Kind == 3) ? FLinearColor(Tcf.R * 0.6f + 0.4f, Tcf.G * 0.6f + 0.4f, Tcf.B * 0.6f + 0.4f, 1.f) : FLinearColor(0.15f, 1.f, 0.35f, 1.f))) * 5.f;
				C.A = 0.45f;   // 薄い帯（手前の機体を隠さない）
				if (bS2v) { C = ((Fd.Kind == 1) ? FLinearColor(0.10f, 1.f, 0.32f, 1.f) : FLinearColor(Tcf.R, Tcf.G, Tcf.B, 1.f)) * 1.5f; C.A = 0.50f * (0.78f + 0.22f * FMath::Sin(W->GetTimeSeconds() * 3.1f)); }   // 第 2 段: 回復 = 緑・ほかは置いた側の色
				if (Fd.Kind == 8) { C = FLinearColor(0.78f, 0.93f, 1.f, 1.f) * 2.f; C.A = 0.50f; }   // 🔴 RI1 段 2: X3 の見えが無い時の控えの輪 = 中立の氷の色（チームの色は場の飾りに使わない）・半径 = 判定の 14 m
				// 🔴 docs/78 §5z-15: 加速パネル（仮の見え = 段 2 で作る）= 四角の縁（判定の形）+ 前を指す山形 2 つ。置いた側の色・敵のパネルは薄く
				if (Fd.Kind == 7)
				{
					const bool bMineP = int32(Fd.Team) == LocalTeam;
					FLinearColor Cp = FLinearColor(Tcf.R * 0.8f + 0.1f, Tcf.G * 0.8f + 0.1f, Tcf.B * 0.8f + 0.1f, 1.f) * (bMineP ? 2.0f : 1.0f);
					Cp.A = bMineP ? 0.60f : 0.28f;
					const float Yp = FMath::DegreesToRadians(Fd.Yaw);
					const FVector Dp(FMath::Cos(Yp), FMath::Sin(Yp), 0.f), Pp(-Dp.Y, Dp.X, 0.f);
					const FVector Cn = FVector(Fd.Pos) - FVector(0.f, 0.f, 45.f);
					const float Hl = Fd.Len * 50.f, Hwp = Fd.R * 100.f;
					const FVector UpP(0.f, 0.f, 8.f);
					Quad(Cn - Dp * Hl + Pp * Hwp, Cn + Dp * Hl + Pp * Hwp, UpP, Cp, Cp);
					Quad(Cn - Dp * Hl - Pp * Hwp, Cn + Dp * Hl - Pp * Hwp, UpP, Cp, Cp);
					Quad(Cn - Dp * Hl - Pp * Hwp, Cn - Dp * Hl + Pp * Hwp, UpP, Cp, Cp);
					Quad(Cn + Dp * Hl - Pp * Hwp, Cn + Dp * Hl + Pp * Hwp, UpP, Cp, Cp);
					const float Php = FMath::Frac(W->GetTimeSeconds() * 1.2f);
					for (int32 c = 0; c < 2; ++c)
					{
						const float Ac = -Hl * 0.6f + Hl * 0.9f * FMath::Frac(Php + 0.5f * float(c));
						const FVector Tip = Cn + Dp * (Ac + Hl * 0.35f);
						Quad(Cn + Dp * Ac + Pp * (Hwp * 0.6f), Tip, UpP, Cp, Cp);
						Quad(Cn + Dp * Ac - Pp * (Hwp * 0.6f), Tip, UpP, Cp, Cp);
					}
					continue;
				}
				if (Fd.Kind == 6)
				{
					// 🔴 docs/78 §5t: 追い風の道（仮の見え = 磨きは Fable）= 長方形の縁 + 進む向きへ流れる山形。置いた側の色・効き始める前は薄い
					const bool bLive = GSv->Now() >= Fd.StartTime;
					FLinearColor Cr = FLinearColor(Tcf.R * 0.8f + 0.1f, Tcf.G * 0.8f + 0.1f, Tcf.B * 0.8f + 0.1f, 1.f) * (bLive ? 2.2f : 1.2f);   // 枚 vfx1: × 7 は白い帯に写った = チームの色が残る明るさへ
					Cr.A = bLive ? 0.60f : 0.30f;
					const float Yr = FMath::DegreesToRadians(Fd.Yaw);
					const FVector Dw(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), Pw(-Dw.Y, Dw.X, 0.f);
					const FVector S0 = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);
					const float Lr = Fd.Len * 100.f, Hw = Fd.R * 100.f;
					const FVector UpR(0.f, 0.f, 8.f);
					Quad(S0 + Pw * Hw, S0 + Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw, S0 - Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw, S0 + Pw * Hw, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw + Dw * Lr, S0 + Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					const float Ph = FMath::Frac(W->GetTimeSeconds() * 1.5f);
					for (float A = 200.f * Ph; A < Lr - 150.f; A += 400.f)
					{
						const FVector Tip = S0 + Dw * (A + 150.f);
						Quad(S0 + Dw * A + Pw * (Hw * 0.55f), Tip, UpR, Cr, Cr);
						Quad(S0 + Dw * A - Pw * (Hw * 0.55f), Tip, UpR, Cr, Cr);
					}
					continue;
				}
				if (Fd.Kind == 5)
				{
					// ゲートインパクトの衝撃の輪（置いた側の色・0.45 秒）
					C = FLinearColor(Tcf.R * 0.5f + 0.5f, Tcf.G * 0.5f + 0.5f, Tcf.B * 0.5f + 0.5f, 1.f) * 12.f;
					C.A = 0.9f;
				}
				if (Fd.Kind == 4)
				{
					// サテライトレイの前触れ = 赤い輪。着弾が近づくほど明るい
					const float Kt = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f);
					C = FLinearColor(1.f, 0.28f, 0.18f, 1.f) * (4.f + 10.f * Kt);
					C.A = 0.5f + 0.4f * Kt;
				}
				if (bS2v && Fd.Kind == 5) { C = FLinearColor(Tcf.R, Tcf.G, Tcf.B, 1.f) * 3.0f; C.A = 0.85f; }
				if (bS2v && Fd.Kind == 4) { const float Kt2 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f); C = FLinearColor(Tcf.R, Tcf.G, Tcf.B, 1.f) * (1.1f + 1.3f * Kt2); C.A = 0.45f + 0.3f * Kt2; }
				if (bS2v && Fd.Kind == 4 && Fd.StartTime > 0.f)
				{
					// 🔴 docs/78 §5z-15・§5z-16（仮の見え）: 衛星攻撃の予告 = 自分に効く物（相手のチームの物）は赤・味方の物は自チームの色で薄く
					const float Kt3 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f);
					if (int32(Fd.Team) != LocalTeam) { C = FLinearColor(1.f, 0.22f, 0.14f, 1.f) * (1.4f + 1.6f * Kt3); C.A = 0.55f + 0.35f * Kt3; }
					else { C = FLinearColor(Tcf.R, Tcf.G, Tcf.B, 1.f) * 0.9f; C.A = 0.22f; }
				}
				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);   // 機体の原点の少し下 = 床の上に立つ帯（高さ 0.5 m）
				if (Fd.Kind == 4)
				{
					// 落ちてくる先の細い光の線（床の点から真上へ）
					const FVector U0 = Ct + FVector(0.f, 0.f, 30.f), U1 = Ct + FVector(0.f, 0.f, 6000.f);
					const FVector SdU = FVector::CrossProduct(FVector::UpVector, (CamP - U0).GetSafeNormal()).GetSafeNormal() * 10.f;
					Quad(U0, U1, bS2v ? SdU * 0.4f : SdU, C, C);   // 第 2 段: 細く（自機に落ちる時、画面の真ん中の太い棒に写った）
				}
				if (Fd.Kind == 3)
				{
					// 天蓋 = 半球の骨（3 本の弧）。面は塗らない（中が見える・軽い）
					for (int32 m = 0; m < 3; ++m)
					{
						const float Az = 3.14159265f * float(m) / 3.f;
						const FVector Hd(FMath::Cos(Az), FMath::Sin(Az), 0.f);
						FVector Pv = Ct + Hd * (Fd.R * 100.f);
						for (int32 k = 1; k <= 16; ++k)
						{
							const float El = 3.14159265f * float(k) / 16.f;
							const FVector Cu = Ct + Hd * (FMath::Cos(El) * Fd.R * 100.f) + FVector(0.f, 0.f, FMath::Sin(El) * Fd.R * 100.f);
							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 8.f;
							Quad(Pv, Cu, Sd, C, C);
							Pv = Cu;
						}
					}
				}
				if (bSk8 && !bS2v && Fd.Kind == 5)   // 第 2 段では出さない（前の線の見え = 白い四角の欠片に写った。衝撃と波の見えは Sk_Impact / Sk_Pulse）
				{
					// p252 ④: ゲートインパクト（r 14 m）とジャミングパルス（r 16 m）を描き分ける。区画の長さ 0.45 秒の中で広がる
					const bool bPulse = FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f);
					const float K5 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / 0.45f, 0.f, 1.f);
					const float Rr = Fd.R * 100.f * (0.25f + 0.75f * (1.f - FMath::Square(1.f - K5)));
					FLinearColor Cc = bPulse ? FLinearColor(0.72f, 0.52f, 1.f, 1.f) * 11.f : C;   // ジャミング = 封印の紫
					Cc.A = 0.9f * (1.f - 0.5f * K5);
					const FLinearColor Cd(Cc.R * 0.35f, Cc.G * 0.35f, Cc.B * 0.35f, Cc.A * 0.6f);
					const int32 Ns = bPulse ? 44 : 14;
					const float Tj = FMath::FloorToFloat(W->GetTimeSeconds() * 30.f);
					for (int32 k = 0; k < Ns; ++k)
					{
						if (bPulse && (k % 2) == 1) { continue; }   // 破線
						const float A0 = 6.2831853f * float(k) / float(Ns), A1 = 6.2831853f * float(k + 1) / float(Ns);
						const FVector D0(FMath::Cos(A0), FMath::Sin(A0), 0.f), D1(FMath::Cos(A1), FMath::Sin(A1), 0.f);
						const float Jit = bPulse ? 1.f + 0.05f * (FMath::Frac(FMath::Sin(float(k) * 12.9898f + Tj * 78.233f) * 43758.5f) - 0.5f) : 1.f;   // ジャミング = 揺らぐ
						Quad(Ct + D0 * (Rr * Jit), Ct + D1 * (Rr * Jit), FVector(0.f, 0.f, bPulse ? 10.f : 18.f), Cc, Cc);
						if (!bPulse)
						{
							Quad(Ct + D0 * (Rr * 0.80f), Ct + D1 * (Rr * 0.80f), FVector(0.f, 0.f, 6.f), Cd, Cd);   // 内の輪
							const FVector Sd = FVector::CrossProduct(D0, FVector::UpVector) * 6.f;
							QuadT(Ct + D0 * (Rr * 0.50f), Ct + D0 * Rr, Sd * 0.25f, Sd, Cd, Cc);                    // 外へ走る割れ目
						}
						else if ((k % 4) == 0)
						{
							const FVector Sd = FVector::CrossProduct(D0, FVector::UpVector) * 5.f;
							QuadT(Ct + D0 * (Rr * Jit), Ct + D0 * (Rr * 0.86f), Sd, Sd * 0.2f, Cc, Cd);             // 内へ向くとげ
						}
					}
					continue;
				}
				if (bSk8 && Fd.Kind == 3)
				{
					// p252 ⑤: 天蓋 = 格子の網（経線を 3 本 足して 6 本・緯線 2 本）
					for (int32 m = 0; m < 3; ++m)
					{
						const float Az = 3.14159265f * (float(m) + 0.5f) / 3.f;
						const FVector Hd(FMath::Cos(Az), FMath::Sin(Az), 0.f);
						FVector Pv = Ct + Hd * (Fd.R * 100.f);
						for (int32 k = 1; k <= 16; ++k)
						{
							const float El = 3.14159265f * float(k) / 16.f;
							const FVector Cu = Ct + Hd * (FMath::Cos(El) * Fd.R * 100.f) + FVector(0.f, 0.f, FMath::Sin(El) * Fd.R * 100.f);
							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 6.f;
							Quad(Pv, Cu, Sd, C, C);
							Pv = Cu;
						}
					}
					for (int32 l = 1; l <= 2; ++l)
					{
						const float El = FMath::DegreesToRadians(30.f * float(l));
						const float Rl = FMath::Cos(El) * Fd.R * 100.f, Zl = FMath::Sin(El) * Fd.R * 100.f;
						FVector Pv = Ct + FVector(Rl, 0.f, Zl);
						for (int32 k = 1; k <= 36; ++k)
						{
							const float A = 6.2831853f * float(k) / 36.f;
							const FVector Cu = Ct + FVector(FMath::Cos(A) * Rl, FMath::Sin(A) * Rl, Zl);
							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 6.f;
							Quad(Pv, Cu, Sd, C, C);
							Pv = Cu;
						}
					}
				}
				if (bS2v && Fd.Kind >= 1 && Fd.Kind <= 5 && !(Fd.Kind == 5 && XGearCCFx2::Plain(W)))   // 🔴 外しの回 20: 衝撃と波は XGearCCCombatView7.cpp の輪が描く（三角の板 48 枚を出さない） // 敵役の 1 手: 範囲の端 = 立つ結晶の欠片を主役に（衝撃と波 = 種類 5 も・広がる半径に沿う）
				{
					// P1 VFX 第 2 段 r3: 範囲の縁に立つ短い結晶の刃（追いカメラの低い視点では、床の帯は地平の線 1 本にしか見えなかった = 範囲の端が読めない）。
					// 続く間ずっと在る・ゆっくり脈打つ・終わりの 0.5 秒で縮む（透明度だけで消えない）。レイの前触れは、着弾が近づくほど伸びる
					const int32 Ns = (Fd.Kind == 4) ? 24 : 48;
					const float K5s = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / 0.45f, 0.f, 1.f);
					const float Rs = (Fd.Kind == 5) ? Fd.R * 100.f * (0.25f + 0.75f * (1.f - FMath::Square(1.f - K5s))) : Fd.R * 100.f;
					const float Tw8 = W->GetTimeSeconds();
					const float EndK = FMath::Clamp((Fd.EndTime - GSv->Now()) / 0.5f, 0.f, 1.f);
					const float GrowK = (Fd.Kind == 5) ? (0.35f + 0.65f * FMath::Sin(K5s * 3.14159265f)) : ((Fd.Kind == 4) ? (0.25f + 0.75f * FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f)) : EndK * (2.f - EndK));
					for (int32 k = 0; k < Ns; ++k)
					{
						const float A = 6.2831853f * (float(k) + 0.5f) / float(Ns);
						const float Hh = FMath::Frac(FMath::Abs(FMath::Sin(float(k) * 12.9898f + float(Fd.Pos.X) * 0.0131f) * 43758.5453f));
						const float Pl = 0.80f + 0.20f * FMath::Sin(Tw8 * 2.4f + float(k) * 1.7f);
						const FVector Dv(FMath::Cos(A), FMath::Sin(A), 0.f), Tg(-FMath::Sin(A), FMath::Cos(A), 0.f);
						const FVector B0 = Ct + Dv * Rs;
						const float Nk = FMath::Clamp((float(FVector::Dist(CamP, B0)) - 350.f) / 600.f, 0.f, 1.f);   // カメラのすぐ横の刃は巨大な板に写った（確かめの画）= 3.5 m より近い刃は描かない・9.5 m から先は全部
						if (Nk <= 0.01f) { continue; }
						const float Hc = (130.f + 240.f * Hh) * Pl * GrowK;   // r5・敵役: 縮めた画（390 px）で写らなかった = 太く高く
						const FLinearColor Sc0(C.R * 1.3f, C.G * 1.3f, C.B * 1.3f, FMath::Min(C.A + 0.3f, 0.95f) * Nk), Sc1(C.R * 0.3f, C.G * 0.3f, C.B * 0.3f, 0.f);
						QuadT(B0, B0 + FVector(0.f, 0.f, Hc) - Dv * (14.f * Hh), Tg * (22.f + 24.f * Hh), Tg * 2.0f, Sc0, Sc1);
					}
				}
				if (bS2v && Fd.Kind == 5 && FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f) && XGearCCFx2::Plain(W))
				{
					// 🔴 外しの回 20: ジャミングパルス = 途切れた細い輪 3 本が、遅れて追いながら広がる（広がりの式は前の板と同じ 0.25 → 1 倍・減速。輪ごとに高さを変える = 低い追いカメラでも 3 本と分かる・小さく揺れる = 電波の乱れ）
					const float K5p = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / 0.45f, 0.f, 1.f);
					for (int32 j = 0; j < 3; ++j)
					{
						const float D5 = 0.16f * float(j), Kj = FMath::Clamp((K5p - D5) / (1.f - D5), 0.f, 1.f);
						if (Kj <= 0.f) { continue; }
						const float Aj = (1.f - 0.18f * float(j)) * (1.f - FMath::Square(FMath::Clamp((Kj - 0.55f) / 0.45f, 0.f, 1.f)));
						DashRing(Ct + FVector(0.f, 0.f, 34.f * float(j)), Fd.R * 100.f * (0.25f + 0.75f * (1.f - FMath::Square(1.f - Kj))), 20, 0.58f, 5.f - 1.f * float(j), FLinearColor(Tcf.R * 3.f, Tcf.G * 3.f, Tcf.B * 3.f, 0.95f * Aj), ((j & 1) ? -1.f : 1.f) * (0.35f * float(j) + Kj * 0.25f), 0.025f);
					}
				}
				if (Fd.Kind == 4 && Fd.StartTime > 0.f)
				{
					// 🔴 docs/78 §5z-15（仮の見え）: 内へ締まる輪 = 着弾の瞬間に中心で閉じる（あと何秒かが形で読める）
					const float Kc = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Dur4, 0.f, 1.f);
					const float Ri = Fd.R * 100.f * (1.f - Kc * Kc);
					FVector Pv = Ct + FVector(Ri, 0.f, 0.f);
					for (int32 k = 1; k <= 32; ++k)
					{
						const float A = 6.2831853f * float(k) / 32.f;
						const FVector Cu = Ct + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * Ri;
						Quad(Pv, Cu, FVector(0.f, 0.f, 7.f), C, C);
						Pv = Cu;
					}
				}
				FVector Prev = Ct + FVector(Fd.R * 100.f, 0.f, 0.f);
				for (int32 k = 1; k <= 48; ++k)
				{
					const float A = 6.2831853f * float(k) / 48.f;
					const FVector Cur = Ct + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * (Fd.R * 100.f);
					Quad(Prev, Cur, FVector(0.f, 0.f, bS2v ? 7.f : 14.f), C, C);   // 第 2 段: 帯は細く（地平の線 1 本に見えた = 端は立つ欠片で読む）
					Prev = Cur;
				}
			}
		}
	}
	// ════ 🔴 docs/78 §5t: ディフェンダーのバリア（仮の見え = 磨きは Fable）= 照準の向きの前に立つ六角の板（チームの色の縁 + 薄い面）════
	for (const AXGearCCPawn* Bp : BarrierV)
	{
		if (bX2Sh) { break; }
		const float Yaw = float(Bp->AltYaw8) * 360.f / 256.f;
		const FVector Fw = FRotator(0.f, Yaw, 0.f).Vector(), Rt(-Fw.Y, Fw.X, 0.f), UpB(0.f, 0.f, 1.f);
		const FVector C0 = Bp->GetActorLocation() + Fw * (Alt::BarrierAheadM * 100.f) + FVector(0.f, 0.f, 30.f);
		const float Hw = Alt::BarrierWM * 50.f, Hh = Alt::BarrierHM * 50.f;
		const FLinearColor Tb = XGearCCCfg::TeamColor(Bp->Team, LocalTeam);
		FLinearColor Face = bS2v ? FLinearColor(Tb.R, Tb.G, Tb.B, 1.f) * 1.6f : FLinearColor(Tb.R * 0.6f + 0.4f, Tb.G * 0.6f + 0.4f, Tb.B * 0.6f + 0.4f, 1.f) * 2.5f;
		Face.A = 0.18f;
		FLinearColor Edge = bS2v ? FLinearColor(Tb.R, Tb.G, Tb.B, 1.f) * 3.0f : FLinearColor(Tb.R * 0.5f + 0.5f, Tb.G * 0.5f + 0.5f, Tb.B * 0.5f + 0.5f, 1.f) * 9.f;
		Edge.A = 0.85f;
		// 面 = 真ん中の四角 + 左右の三角（六角）
		Quad(C0 - UpB * Hh, C0 + UpB * Hh, Rt * (Hw * 0.55f), Face, Face);
		QuadT(C0 - Rt * (Hw * 0.55f), C0 - Rt * Hw, UpB * Hh, FVector::ZeroVector, Face, Face);
		QuadT(C0 + Rt * (Hw * 0.55f), C0 + Rt * Hw, UpB * Hh, FVector::ZeroVector, Face, Face);
		// 縁 = 六角の 6 辺
		const FVector Pt[6] = { C0 - Rt * Hw, C0 - Rt * (Hw * 0.55f) + UpB * Hh, C0 + Rt * (Hw * 0.55f) + UpB * Hh, C0 + Rt * Hw, C0 + Rt * (Hw * 0.55f) - UpB * Hh, C0 - Rt * (Hw * 0.55f) - UpB * Hh };
		for (int32 k = 0; k < 6; ++k)
		{
			const FVector& Pa = Pt[k];
			const FVector& Pb = Pt[(k + 1) % 6];
			const FVector Sd = FVector::CrossProduct(Fw, (Pb - Pa).GetSafeNormal()).GetSafeNormal() * 4.f;
			Quad(Pa, Pb, Sd, Edge, Edge);
		}
	}
	// ════ p252: スキルごとの効果の、時間で消える物（突進の残光・スキャンの輪・サテライトレイの着弾）と、壁の切り子の線 ════
	if (bSk8)
	{
		const FVector UpV = FVector::UpVector;
		for (const FSkillFx& Fx : SkillFx)
		{
			const float K = FMath::Clamp(Fx.T / FMath::Max(Fx.Dur, 0.01f), 0.f, 1.f);
			const FLinearColor Tc = XGearCCCfg::TeamColor(Fx.Team, LocalTeam);
			if (Fx.Kind == 1 && bS2v) { continue; }   // 第 2 段: 突進の前の跡（床と平行の大きい刃）は出さない = カメラの横を通ると画面の 1/4 を桃色の板が埋めた。突進の見えは Sk_Dash
			if (Fx.Kind == 1)
			{
				const FVector A0 = Fx.Pos + FVector(0.f, 0.f, 55.f), B0 = Fx.Pos2 + FVector(0.f, 0.f, 55.f);
				if (FVector::DistSquared(A0, B0) < FMath::Square(80.f)) { continue; }
				const FVector Ax = (B0 - A0).GetSafeNormal();
				const FVector RtV = FVector::CrossProduct(UpV, Ax).GetSafeNormal();
				FLinearColor Cm = bS2v ? FLinearColor(Tc.R, Tc.G, Tc.B, 1.f) * (2.8f * (1.f - K)) : FLinearColor(Tc.R * 0.7f + 0.3f, Tc.G * 0.7f + 0.3f, Tc.B * 0.7f + 0.3f, 1.f) * (11.f * (1.f - K));
				Cm.A = 0.85f * (1.f - K);
				const FLinearColor C0(Cm.R * 0.15f, Cm.G * 0.15f, Cm.B * 0.15f, 0.f);
				if (!bS2v) { QuadT(A0, B0, RtV * 4.f, RtV * 46.f, C0, Cm); }   // 床と平行の刃（機体の側が太い）。第 2 段では出さない = カメラの横を通ると画面の 1/4 を板が埋めた
				QuadT(A0, B0, UpV * 2.f, UpV * (bS2v ? 26.f : 34.f), C0, Cm);    // 縦の刃
				for (int32 s = -1; s <= 1 && !bS2v; s += 2)
				{
					const FLinearColor Cs(Cm.R * 0.55f, Cm.G * 0.55f, Cm.B * 0.55f, Cm.A * 0.7f);
					Quad(A0 + RtV * (float(s) * 88.f) + Ax * 140.f, B0 + RtV * (float(s) * 88.f) - Ax * 70.f, UpV * 3.f, C0, Cs);   // 脇の速度の線
				}
			}
			else if (Fx.Kind == 2)
			{
				const float Ke = 1.f - FMath::Square(1.f - K);
				const float Rr = Fx.R * 100.f * Ke;
				const FVector Ct = Fx.Pos - FVector(0.f, 0.f, 30.f);
				if (bX2Sk || bGapX2)
				{
				// 素材の回・第 2 段: 索敵の波 = 範囲まで減速して広がるメッシュの輪 2 本（前 = 欠けた白い線の輪が 1 コマ）
					const uint64 Kq = (uint64(0x53) << 56) | (uint64(&Fx - SkillFx.GetData()) << 4);
					const FLinearColor Tq(Tc.R, Tc.G, Tc.B, 1.f);
					X2Draw(Kq | 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct, FVector(FMath::Max(Rr, 60.f) / 100.f)), Tq, 72.f, 2.5f, 1.f - K * K, 1.f);
					X2Draw(Kq | 2, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct, FVector(FMath::Max(Rr * 0.72f, 40.f) / 100.f)), Tq, 48.f, 0.f, 0.6f * FMath::Square(1.f - K), 0.f);
					if (bGapX2 && !bX2Sk)
					{
						// 技の抜けを埋める回 G4: 低い追いカメラからは床の輪が地平の線 1 本にしかならず、前の白い線より淡かった = 波の前に立つ低い光の幕（減速して広がり、低くなって消える）
						const float Hm = 1.6f * (1.f - K) * (1.f - K);
						// r2: 歯の幕は「音の波形の図」に見えた（批評）= 縁の明るい柔らかい光の壁（Column_N）
						(void)Hm;   // r3: 光の壁（Column_N）は写らなかった = 光の杭の輪（XGearCCCombatView6.cpp の ScanPickets）
						// r2: 「自機からの発し・出どころが無い」（批評）= 出た所に立つ光の柱（0.4 秒）+ 近くで速く広がる輪（0.35 秒）
						const float Ag = Fx.T;
						if (Ag < 0.40f)
						{
								// 🔴 r2 の下見: 光の柱（Column_N）はカメラの近く 4.5 m で消える材 = 自機の柱は写らなかった → 出した機体の縁が閃く（0.3 秒）+ 床の輪を翼の外（3 m）から
								if (const AXGearCCPawn* Sp = Fx.Pawn.Get(); Sp && !Sp->IsLocallyControlled())   // r3: 自機は押した瞬間に XGearCCCombatView6.cpp が出す（重ねない）
								{
									if (Sp->Body && Sp->Body->GetStaticMesh() && Ag < 0.30f) { X2DrawSM(Kq | 6, Sp->Body->GetStaticMesh(), TEXT("HullFx_N"), Sp->Body->GetComponentTransform(), Tq, 0.f, 6.f, 1.f - FMath::Square(Ag / 0.30f), 0.f); }
									{ }   // r3: 柱（Column_N）は写らなかった = 縁の閃き（Kq | 6）だけ
								}
								const float Kn = FMath::Clamp(Ag / 0.35f, 0.f, 1.f);
								X2Draw(Kq | 5, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Ct + FVector(0.f, 0.f, 6.f), FVector(3.0f + 9.0f * (1.f - (1.f - Kn) * (1.f - Kn) * (1.f - Kn)))), Tq, 24.f, 3.f, 1.f - Kn * Kn, 1.f);
						}
					}
					continue;
				}
				FLinearColor Cr = FLinearColor(Tc.R * 0.5f + 0.5f, Tc.G * 0.5f + 0.5f, Tc.B * 0.5f + 0.5f, 1.f) * (7.f * (1.f - K));
				Cr.A = 0.75f * (1.f - K);
				FVector Pv = Ct + FVector(Rr, 0.f, 0.f);
				for (int32 k = 1; k <= 72; ++k)
				{
					const float A = 6.2831853f * float(k) / 72.f;
					const FVector Dn(FMath::Cos(A), FMath::Sin(A), 0.f);
					const FVector Cu = Ct + Dn * Rr;
					Quad(Pv, Cu, FVector(0.f, 0.f, 9.f), Cr, Cr);
					if (k % 6 == 0) { const FVector Sd = FVector::CrossProduct(Dn, UpV) * 6.f; Quad(Ct + Dn * (Rr - 320.f), Cu, Sd, Cr, Cr); }   // 目盛り（30° ごと・内へ 3.2 m）
					Pv = Cu;
				}
			}
			else if (Fx.Kind == 3)
			{
				const FVector Ct = Fx.Pos - FVector(0.f, 0.f, 30.f);
				const float Fd1 = 1.f - K;
				FLinearColor Cr = FLinearColor(1.f, 0.28f, 0.18f, 1.f) * (20.f * Fd1);
				Cr.A = 0.9f * Fd1;
				FLinearColor Cw = FLinearColor(1.f, 0.92f, 0.82f, 1.f) * (26.f * Fd1);
				Cw.A = Fd1;
				const FVector U0 = Ct + FVector(0.f, 0.f, 20.f), U1 = Ct + FVector(0.f, 0.f, 6000.f);
				const FVector SdU = FVector::CrossProduct(UpV, (CamP - U0).GetSafeNormal()).GetSafeNormal() * (Fx.R * 100.f * 0.34f * Fd1 + 6.f);
				QuadT(U0, U1, SdU, SdU * 0.25f, Cr, FLinearColor(Cr.R * 0.3f, Cr.G * 0.3f, Cr.B * 0.3f, Cr.A * 0.4f));   // 光の柱（細くなって消える）
				QuadT(U0, U1, SdU * 0.30f, SdU * 0.08f, Cw, FLinearColor(Cw.R * 0.3f, Cw.G * 0.3f, Cw.B * 0.3f, Cw.A * 0.4f));   // 白い芯
				const float Rr = Fx.R * 100.f * (0.55f + 0.65f * (1.f - FMath::Square(1.f - K)));
				for (int32 k = 0; k < 16; ++k)
				{
					const float A0 = 6.2831853f * float(k) / 16.f, A1 = 6.2831853f * float(k + 1) / 16.f;
					const FVector D0(FMath::Cos(A0), FMath::Sin(A0), 0.f), D1(FMath::Cos(A1), FMath::Sin(A1), 0.f);
					Quad(Ct + D0 * Rr, Ct + D1 * Rr, FVector(0.f, 0.f, 6.f + 20.f * Fd1), Cr, Cr);   // 床の多角形の輪
					if (k % 2 == 0) { const FVector Sd = FVector::CrossProduct(D0, UpV) * 7.f; QuadT(Ct + D0 * (Rr * 0.35f), Ct + D0 * Rr, Sd * 0.3f, Sd, FLinearColor(Cr.R * 0.3f, Cr.G * 0.3f, Cr.B * 0.3f, Cr.A * 0.5f), Cr); }   // 割れ目
				}
			}
		}
		// ⑧ 結晶の壁: 節ごとの切り子の線（表と裏に Λ 形の稜 + 頂の山）。箱の大きさは変えない
		if (WallsV.Num() > 0 && !bX2Wall)
		{
			const AXGearCCGameState* GSw8 = AXGearCCGameState::Get(W);
			const float Now8 = GSw8 ? GSw8->Now() : W->GetTimeSeconds();
			for (const AXGearCCWall* Wl : WallsV)
			{
				const float Gk = FMath::Clamp((Now8 - (Wl->SolidTime - Skill::WallGrowSec)) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);
				if (Gk <= 0.02f) { continue; }
				const FLinearColor Tw = XGearCCCfg::TeamColor(Wl->Team, LocalTeam);
				const FLinearColor Cf = bS2v ? FLinearColor(Tw.R, Tw.G, Tw.B, 1.f) * 2.6f : FLinearColor(Tw.R * 0.6f + 0.4f, Tw.G * 0.6f + 0.4f, Tw.B * 0.6f + 0.4f, 1.f) * 4.5f;
				const float Yr = FMath::DegreesToRadians(float(Wl->GetActorRotation().Yaw));
				const FVector Rt2(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f), Fw2(FMath::Cos(Yr), FMath::Sin(Yr), 0.f);
				const FVector Hw = Rt2 * (Skill::WallNodeWM * 50.f), Ht = Fw2 * (Skill::WallThickM * 50.f), Uh(0.f, 0.f, Skill::WallHeightM * 100.f * Gk);
				auto LineF = [&](const FVector& La, const FVector& Lb)
				{
					const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 3.5f;
					Quad(La, Lb, Sd, Cf, Cf);
				};
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
				{
					if ((Wl->Mask & (1 << i)) == 0) { continue; }
					const FVector Cn = Wl->GetActorLocation() + AXGearCCWall::NodeOffsetCm(i, float(Wl->GetActorRotation().Yaw)) + FVector(0.f, 0.f, 4.f);
					const float Sh = ((i * 37) % 5 - 2) * 0.09f;   // 節ごとに稜の位置をずらす（同じ形の並びにしない）
					for (int32 s = -1; s <= 1; s += 2)
					{
						const FVector Fo = Ht * float(s) * 1.02f;
						const FVector BL = Cn - Hw + Fo, BR = Cn + Hw + Fo;
						const FVector Apex = Cn + Hw * Sh + Fo + Uh * 0.985f;
						const FVector MidP = Cn + Hw * (Sh * 0.5f) + Fo + Uh * 0.55f;
						if (bS2v)
						{
							// 第 2 段 r4: 線の檻に見えた → 節ごとに三角の結晶の面（下が濃く、頂が明るい）+ 脇の低い結晶 + 稜の線 2 本
							const FLinearColor Fa(Cf.R * 0.50f, Cf.G * 0.50f, Cf.B * 0.50f, 0.26f), Fb(Cf.R * 1.25f, Cf.G * 1.25f, Cf.B * 1.25f, 0.70f);
							const float Sg = (Sh >= 0.f) ? -1.f : 1.f;
							QuadT(Cn + Fo + Uh * 0.02f, Apex, Hw * 0.98f, FVector::ZeroVector, Fa, Fb);
							QuadT(Cn + Hw * (0.48f * Sg) + Fo + Uh * 0.02f, Cn + Hw * (0.56f * Sg) + Fo + Uh * (0.50f + 0.4f * FMath::Abs(Sh)), Hw * 0.46f, FVector::ZeroVector, Fa, Fb);
							LineF(BL + Uh * 0.02f, Apex); LineF(BR + Uh * 0.02f, Apex);
						}
						else
						{
							LineF(BL + Uh * 0.18f, MidP); LineF(BR + Uh * 0.30f, MidP); LineF(MidP, Apex);   // Λ 形の稜
							LineF(BL + Uh * 0.80f, Apex); LineF(BR + Uh * 0.72f, Apex);                   // 頂の山
						}
					}
				}
			}
		}
	}
	// 🔴 段 4 波 2: 結晶の壁の縁（置いた側の色の線）。前触れの間 = 床の枠だけ・生える 0.6 秒 = 下から伸びる
	if (WallsV.Num() > 0 && !bX2Wall)
	{
		const AXGearCCGameState* GSw = AXGearCCGameState::Get(W);
		const float NowW = GSw ? GSw->Now() : W->GetTimeSeconds();
		auto Line = [&](const FVector& La, const FVector& Lb, const FLinearColor& Lc)
		{
			const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 5.f;
			Quad(La, Lb, Sd, Lc, Lc);
		};
		for (const AXGearCCWall* Wl : WallsV)
		{
			const float Gk = FMath::Clamp((NowW - (Wl->SolidTime - Skill::WallGrowSec)) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);
			const FLinearColor Tw = XGearCCCfg::TeamColor(Wl->Team, LocalTeam);
			const FLinearColor Cw2 = bS2v ? FLinearColor(Tw.R, Tw.G, Tw.B, 1.f) * 3.0f : FLinearColor(Tw.R * 0.7f + 0.3f, Tw.G * 0.7f + 0.3f, Tw.B * 0.7f + 0.3f, 1.f) * 7.f;
			const float Yr2 = FMath::DegreesToRadians(float(Wl->GetActorRotation().Yaw));
			const FVector Rt2(-FMath::Sin(Yr2), FMath::Cos(Yr2), 0.f), Fw2(FMath::Cos(Yr2), FMath::Sin(Yr2), 0.f);
			const FVector Hw2 = Rt2 * (Skill::WallNodeWM * 50.f), Ht2 = Fw2 * (Skill::WallThickM * 50.f), Up2(0.f, 0.f, FMath::Max(4.f, Skill::WallHeightM * 100.f * Gk));
			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
			{
				if ((Wl->Mask & (1 << i)) == 0) { continue; }
				const FVector Cn2 = Wl->GetActorLocation() + AXGearCCWall::NodeOffsetCm(i, float(Wl->GetActorRotation().Yaw)) + FVector(0.f, 0.f, 4.f);
				const FVector P00 = Cn2 - Hw2 - Ht2, P01 = Cn2 + Hw2 - Ht2, P11 = Cn2 + Hw2 + Ht2, P10 = Cn2 - Hw2 + Ht2;
				Line(P00, P01, Cw2); Line(P01, P11, Cw2); Line(P11, P10, Cw2); Line(P10, P00, Cw2);
				if (Gk > 0.f && !bS2v)   // 第 2 段: 箱の枠（上の四角と縦の 4 本）は描かない = 床の枠と結晶の面で読む
				{
					Line(P00 + Up2, P01 + Up2, Cw2); Line(P01 + Up2, P11 + Up2, Cw2); Line(P11 + Up2, P10 + Up2, Cw2); Line(P10 + Up2, P00 + Up2, Cw2);
					Line(P00, P00 + Up2, Cw2); Line(P01, P01 + Up2, Cw2); Line(P11, P11 + Up2, Cw2); Line(P10, P10 + Up2, Cw2);
				}
			}
		}
	}
	// 🔴 段 6（17 項の 17）: 倒れる橋の床の印（倒れてくる先の外形を床に沿って = 4 m ごとに下へ線を引き、動かない床の面に置く）
	if (bBridgeMark)
	{
		if (!bBridgeMarkBuilt)
		{
			bBridgeMarkBuilt = true;
			BridgeMarkPts.Reset();
			FCollisionObjectQueryParams Ob;
			Ob.AddObjectTypesToQuery(ECC_WorldStatic);
			FCollisionQueryParams Qb(SCENE_QUERY_STAT(XGearCCBridgeMark), false);
			int32 NPt = 0, NMiss = 0;
			for (int32 b = 0; b < XGearCCExt::NumBridges(); ++b)
			{
				TArray<FVector2D> Poly;
				TArray<FVector> Pts;
				FVector2D Pv0, Sp0;
				float L0 = 0.f, Hw0 = 0.f;
				if (!XGearCCExt::BridgeFallOutline(b, Poly) || !XGearCCExt::BridgeFallFrame(b, Pv0, Sp0, L0, Hw0)) { BridgeMarkPts.Add(Pts); continue; }
				const float Zt = XGearCCExt::BridgeLeafZCm(b, 0.f, 0.f) + 3000.f;   // 倒れ切った葉の高さ + 30 m から下へ
				for (int32 k = 0; k < Poly.Num(); ++k)
				{
					const FVector2D Pa = Poly[k], Pb = Poly[(k + 1) % Poly.Num()];
					const int32 Ns = FMath::Max(1, FMath::CeilToInt(float(FVector2D::Distance(Pa, Pb)) / 400.f));
					for (int32 j = 0; j < Ns; ++j)
					{
						const FVector2D Q = FMath::Lerp(Pa, Pb, float(j) / float(Ns));
						TArray<FHitResult> Hs;
						W->LineTraceMultiByObjectType(Hs, FVector(Q.X, Q.Y, Zt), FVector(Q.X, Q.Y, Zt - 12000.f), Ob, Qb);
						bool bGot = false;
						for (const FHitResult& Hb : Hs)
						{
							if (Hb.GetComponent() && Hb.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }   // 立った葉・倒れる葉は飛ばす
							Pts.Add(Hb.ImpactPoint + FVector(0.f, 0.f, 15.f));
							bGot = true;
							break;
						}
						if (bGot) { ++NPt; } else { ++NMiss; Pts.Add(FVector(Q.X, Q.Y, -1.e7f)); }   // 床が無い（空洞）= 線を切る印
					}
				}
				BridgeMarkPts.Add(Pts);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] 倒れる橋の床の印を作った（橋 %d・床の点 %d・床の無い点 %d）"), BridgeMarkPts.Num(), NPt, NMiss);
		}
		if (!bBridgeMarkLogged && GSv)
		{
			bBridgeMarkLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] t=%.2f 倒れる橋の床の印を出した（終盤まで %.1f 秒）"), GSv->Elapsed(), GSv->EndgameAtSec - GSv->Elapsed());
		}
		const FLinearColor Cm = FLinearColor(1.f, 0.72f, 0.25f, 1.f) * 7.f;   // 警告の色（麻痺の線と同じ琥珀）
		for (const TArray<FVector>& Pts : BridgeMarkPts)
		{
			for (int32 k = 0; k < Pts.Num(); ++k)
			{
				const FVector Pa = Pts[k], Pb = Pts[(k + 1) % Pts.Num()];
				if (Pa.Z < -1.e6f || Pb.Z < -1.e6f || FMath::Abs(Pa.Z - Pb.Z) > 300.f) { continue; }   // 床が無い・段がある所は線を引かない
				const FVector Sd = FVector::CrossProduct((Pb - Pa).GetSafeNormal(), FVector::UpVector).GetSafeNormal() * 18.f;
				Quad(Pa, Pb, Sd, Cm, Cm);
			}
		}
	}
	// 🔴 段 4 波 3: 着地の予定（味方だけに届く器）= 床の輪 + 機体からの線
	if (TsV && !bGapX2)   // 技の抜けを埋める回 G12: 着地の予定は床の輪・円・柱・輪の列（XGearCCCombatView6.cpp）
	{
	for (const FXGearCCLandPlan& Lp : TsV->Lands)
		{
			if (!Lp.Who) { continue; }
			FLinearColor Cl = FLinearColor(1.f, 1.f, 1.f, 1.f) * 6.f;
			Cl.A = 0.8f;
			const FVector Lc = FVector(Lp.Pos) + FVector(0.f, 0.f, 10.f);
			FVector Pv = Lc + FVector(250.f, 0.f, 0.f);
			for (int32 k = 1; k <= 24; ++k)
			{
				const float A = 6.2831853f * float(k) / 24.f;
				const FVector Cu = Lc + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 250.f;
				Quad(Pv, Cu, FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 12.f, Cl, Cl);
				Pv = Cu;
			}
			const FVector Wp = Lp.Who->GetActorLocation();
			const FVector Sd = FVector::CrossProduct((Lc - Wp).GetSafeNormal(), (CamP - Lc).GetSafeNormal()).GetSafeNormal() * 4.f;
			Quad(Wp, Lc, Sd, Cl, Cl);
		}
	}
	// 🔴 段 4 波 3: 追尾ドローン = 菱形の骨（チームの色・張り付いている間は明るい）
	for (const AXGearCCDrone* Dr : DronesV)
	{
		if (bX2Sk || bGapX2) { DrawX2Drone(Dr, LocalTeam); continue; }   // 技の抜けを埋める回 G5 G6: 既定でも結晶のドローン
		const FLinearColor Td = XGearCCCfg::TeamColor(Dr->Team, LocalTeam);
		const FLinearColor Cd = bS2v ? FLinearColor(Td.R, Td.G, Td.B, 1.f) * (Dr->bAttached ? 3.4f : 2.6f) : FLinearColor(Td.R * 0.6f + 0.4f, Td.G * 0.6f + 0.4f, Td.B * 0.6f + 0.4f, 1.f) * (Dr->bAttached ? 12.f : 7.f);
		const FVector Dp = Dr->GetActorLocation();
		const float Rd = 55.f;
		const FVector Ax[3] = { FVector(Rd, 0.f, 0.f), FVector(0.f, Rd, 0.f), FVector(0.f, 0.f, Rd) };
		for (int32 a = 0; a < 3; ++a)
		{
			for (int32 b = a + 1; b < 3; ++b)
			{
				for (int32 sa = -1; sa <= 1; sa += 2)
				{
					for (int32 sb = -1; sb <= 1; sb += 2)
					{
						const FVector La = Dp + Ax[a] * float(sa), Lb = Dp + Ax[b] * float(sb);
						const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 4.f;
						Quad(La, Lb, Sd, Cd, Cd);
					}
				}
			}
		}
	}
	if (bWallPreview)
	{
		// 壁の下見: 置き場の床に節の板（白 = 生える・赤 = 生えない）。置き場の式はサーバーと同じ関数
		FVector Cw = FVector::ZeroVector;
		float Yw = 0.f;
		uint8 Mk = 0;
		if (AXGearCCWall::FindPlace(W, MeV, MeV->Move->FireYawDeg, MeV->Move->FirePitchDeg, MeV->Move->bSkOptV, Cw, Yw, Mk))
		{
			const float Yr = FMath::DegreesToRadians(Yw);
			const FVector Rt(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f), Fw(FMath::Cos(Yr), FMath::Sin(Yr), 0.f);
			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
			{
				FLinearColor Cp = ((Mk & (1 << i)) != 0) ? FLinearColor(0.6f, 0.9f, 1.f, 1.f) * 6.f : FLinearColor(1.f, 0.15f, 0.1f, 1.f) * 6.f;
				Cp.A = 0.8f;
				const FVector Cn = Cw + AXGearCCWall::NodeOffsetCm(i, Yw) + FVector(0.f, 0.f, 6.f);
				const FVector Hw = Rt * (Skill::WallNodeWM * 50.f - 8.f);
				Quad(Cn - Hw, Cn + Hw, Fw * (Skill::WallThickM * 50.f), Cp, Cp);
			}
		}
	}
	{ TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_MeshSection); Mesh->CreateMeshSection_LinearColor(0, V, Tri, Nrm, UV, Col, Tan, false); }
	if (Mid) { Mesh->SetMaterial(0, Mid); }
	bHadGeom = true;
}

// ════ docs/93 P1 ①（倒れる絵）: 倒れた姿の白い写し + 床に残る残骸。見えだけ（当たり無し・影無し・規則に触れない） ════
//   出す所 = XGearCCVfx::KillPawn の見通しの門の内側（倒れた瞬間に 1 回）。機体そのものは今までどおりその場で隠れる。
UStaticMeshComponent* AXGearCCCombatView::TakeComp(TArray<TObjectPtr<UStaticMeshComponent>>& Pool, int32& OutIdx, int32 Max)
{
	for (int32 i = 0; i < Pool.Num(); ++i) { if (Pool[i] && !Pool[i]->IsVisible()) { OutIdx = i; return Pool[i]; } }
	if (Pool.Num() >= Max) { OutIdx = -1; return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetupAttachment(GetRootComponent());
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetVisibility(false);
	C->RegisterComponent();
	OutIdx = Pool.Add(C);
	return C;
}

void AXGearCCCombatView::AddWreck(const AXGearCCPawn* Victim, int32 LocalTeam)
{
	UWorld* W = GetWorld();
	if (!W || !Victim) { return; }
	LoadWreckAssets();
	const FVector Ctr = Victim->GetActorLocation();
	AddWreckAt(Victim, LocalTeam, Ctr);
}

void AXGearCCCombatView::LoadWreckAssets()
{
	if (bWreckLoaded) { return; }
	{
		bWreckLoaded = true;
		WreckMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckMatA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_A.M_CC_Vfx_ShardMesh_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_F.M_CC_Vfx_ShardMesh_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		// p251: 薄い半透明の剥片（content 22 v27）。無ければ前の破片で出す（名指しする）
		WreckMesh2 = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard2.SM_CC_VfxShard2"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckGlassA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardGlass_A.M_CC_Vfx_ShardGlass_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckGlassF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardGlass_F.M_CC_Vfx_ShardGlass_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!WreckMesh2 || !WreckGlassA || !WreckGlassF) { UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 薄い剥片の資産が無い（メッシュ %d・材 %d / %d）= 前の破片で出す・content の工程 22 を回す"), WreckMesh2 ? 1 : 0, WreckGlassA ? 1 : 0, WreckGlassF ? 1 : 0); }
		// 写し = チームの色の濃い光（白い写しは白い結晶に溶けた = r1a の枚）
		GhostMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_Ghost_A.M_CC_Vfx_Ghost_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GhostMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_Ghost_F.M_CC_Vfx_Ghost_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WhiteMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!WhiteMat) { UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 当たりの白い光の材が無い（M_CC_VfxWhite）= 当たった機体は光らない・content の工程 22 を回す")); }   // p220（監査 M-2）
		if (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・写し %d / %d）= content の工程 22 を回す"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0, GhostMatF ? 1 : 0);
		}
	}
}

void AXGearCCCombatView::LoadP3Assets()
{
	// p248: 素材つきの版（xgear.CCFxP1 の 16 の位）の物 = 効果 22 個 + 機体が割れた部品。16 の位が切の間は読まない（前は切でも試合の頭で読んでいた）
	if (bP3Loaded) { return; }
	{
		bP3Loaded = true;
		const double T0p = FPlatformTime::Seconds();
		if ((XGearCCCfg::FxP1() & 16) != 0) { XGearCCVfx::PreloadP3(GetWorld()); }
		// p237: 機体が割れた部品（content 22 の UXGearCCVfxBuild::BuildAssets が作る・ロールごとに 7 個）
		PartMeshes.Reset();
		PartRoleFirst.Reset();
		int32 NPartMiss = 0;
		for (int32 r = 0; r < XGearCC::RoleCount(); ++r)
		{
			PartRoleFirst.Add(PartMeshes.Num());
			for (int32 k = 0; k < 7; ++k)
			{
				const FString N = FString::Printf(TEXT("SM_CC_Part_%s_%d"), XGearCC::Roles[r].Key, k);
				if (UStaticMesh* Pm = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX/%s.%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet)) { PartMeshes.Add(Pm); } else { ++NPartMiss; }
			}
		}
		PartRoleFirst.Add(PartMeshes.Num());
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] 機体が割れた部品（p237・p248 = 16 の位が入のときだけ読む）: 読めた %d 個・無い %d 個（ロール %d × 7）・効果と合わせて %.0f ms%s"), PartMeshes.Num(), NPartMiss, XGearCC::RoleCount(),
		       (FPlatformTime::Seconds() - T0p) * 1000.0, NPartMiss > 0 ? TEXT(" ｜ 🔴 無いロールは前のかけらで出す（content の工程 22 を回す）") : TEXT(""));
	}
}

void AXGearCCCombatView::AddWreckAt(const AXGearCCPawn* Victim, int32 LocalTeam, const FVector& Ctr, float HoldSec)
{
	UWorld* W = GetWorld();
	if (!W || !Victim) { return; }
	// 床 = 真下へ 4 m（動かない物だけ）。無い（空洞の上・飛行中・橋の葉の上）= 落ちて消える枝
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FHitResult Fh;
	const bool bFloor = W->LineTraceSingleByObjectType(Fh, Ctr + FVector(0.f, 0.f, 60.f), Ctr - FVector(0.f, 0.f, 400.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCWreck), false));
	const float FloorZ = bFloor ? float(Fh.ImpactPoint.Z) : 0.f;
	// 白い写し（倒れた瞬間の姿・0.12 秒）
	bool bGhost = false;
	if (GhostMat && GhostMatF && Victim->Body && Victim->Body->GetStaticMesh())
	{
		int32 Gi = -1;
		if (UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 12))
		{
			G->SetStaticMesh(Victim->Body->GetStaticMesh());
			for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, Victim->Team == LocalTeam ? GhostMat.Get() : GhostMatF.Get()); }
			const FTransform Bt = Victim->Body->GetComponentTransform();
			G->SetWorldTransform(Bt);
			G->SetVisibility(true);
			FGhost Gh; Gh.Comp = Gi; Gh.T = 0.f; Gh.Scale0 = Bt.GetScale3D();
			G->SetForceDisableNanite(HoldSec > 0.f);   // 溜めの写し = Nanite を外す（写しの材は Nanite で描けず、既定の材で描かれていた = c2 のログ）。前の版（HoldSec 0）は前のまま
			if (HoldSec > 0.f) { Gh.Life = HoldSec; Gh.Grow = -0.035f; }   // P1 VFX 第 1 段: 溜め = 白熱した姿が 60 ms 止まり、少し縮む（その後に砕ける）
			Ghosts.Add(Gh);
			bGhost = true;
		}
	}
	// 残骸 7 個（見えだけの乱数 = 規則にも記録の行にも触れない）
	int32 NChunks = 0;
	// p237（xgear.CCFxP1 のビット 16）: その機体が割れた部品 7 個 = 機体の材のまま・元の位置から外へ飛ぶ・床に残る
	bool bParts = false;
	if (((XGearCCCfg::FxP1() & 16) != 0 || HoldSec > 0.f) && Victim->Body && Victim->Body->GetStaticMesh() && Victim->RoleIdx >= 0 && PartRoleFirst.IsValidIndex(Victim->RoleIdx + 1))
	{
		const int32 P0 = PartRoleFirst[Victim->RoleIdx], P1 = PartRoleFirst[Victim->RoleIdx + 1];
		if (P1 - P0 >= 3)
		{
			bParts = true;
			const FTransform Bt = Victim->Body->GetComponentTransform();
			const FVector BodyC = Victim->Body->Bounds.Origin;
			FRandomStream Rs(int32(GetTypeHash(Victim->GetName()) ^ uint32(W->GetTimeSeconds() * 977.f)));
			for (int32 k = P0; k < P1; ++k)
			{
				UStaticMesh* Pm = PartMeshes[k].Get();
				int32 Ci = -1;
				UStaticMeshComponent* C = Pm ? TakeComp(ChunkPool, Ci, 28) : nullptr;
				if (!C) { continue; }
				FVector Off = FVector::ZeroVector;
				if (const UStaticMeshSocket* Sk = Pm->FindSocket(FName(TEXT("MechOrigin")))) { Off = -Sk->RelativeLocation; }   // 機体の原点から見た部品の重心
				C->SetStaticMesh(Pm);
				for (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, Victim->Body->GetMaterial(0)); }
				C->SetOverlayMaterial(Victim->TeamRimMID ? Victim->TeamRimMID.Get() : Victim->OutlineMID.Get());   // P1 VFX: 新しい輪郭線の既定では色の殻が無い = 輪郭線の材を重ねる（r3: 残骸が黒い塊でどちらのチームか読めない）   // p246: 倒れた機体の色の殻を部品にも（どちらのチームが倒れたかが残る・部品は Nanite でない = 重ね描きが描かれる）
				FChunk Ck;
				Ck.Comp = Ci;
				Ck.bPart = true;
				Ck.Pos = Bt.TransformPosition(Off);
				Ck.Rot = Bt.Rotator();
				Ck.Scale3 = Bt.GetScale3D();
				Ck.Scale = 1.f;
				FVector Out = (Ck.Pos - BodyC);
				Out.Z = 0.f;
				Out = Out.IsNearlyZero(1.f) ? FVector(FMath::Cos(float(k) * 0.9f), FMath::Sin(float(k) * 0.9f), 0.f) : Out.GetSafeNormal();
				Ck.Vel = Out * Rs.FRandRange(220.f, 560.f) + FVector(0.f, 0.f, Rs.FRandRange(260.f, 560.f));
				Ck.Spin = FRotator(Rs.FRandRange(-300.f, 300.f), Rs.FRandRange(-220.f, 220.f), Rs.FRandRange(-300.f, 300.f));
				Ck.Life = bFloor ? Rs.FRandRange(4.5f, 5.5f) : 1.4f;
				Ck.bFloor = bFloor; Ck.FloorZ = FloorZ;
				const FVector Ex = Pm->GetBounds().BoxExtent * Ck.Scale3;
				Ck.HalfCm = float(FMath::Max(4.0, FMath::Min3(Ex.X, Ex.Y, Ex.Z)));
				Ck.Delay = HoldSec; Ck.bEase = HoldSec > 0.f;
				C->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);
				C->SetWorldScale3D(Ck.Scale3);
				C->SetVisibility(true);
				Chunks.Add(Ck);
				++NChunks;
			}
		}
	}
	if (bParts && XGearCCFx2::Plain(W)) { XGearCCFx2::PlainNote(23); }   // 🔴 外しの回 23: 機体の部品 7 個だけ（横に混ぜていた薄い三角の欠片 4 個を出さない）
	else if (WreckMesh && WreckMatA && WreckMatF)   // p246: 部品が出る時も、結晶の欠片を 4 個 混ぜる（部品だけでは暗くて読めなかった）
	{
		FRandomStream Rs(int32(GetTypeHash(Victim->GetName()) ^ uint32(W->GetTimeSeconds() * 977.f)));
		for (int32 k = 0; k < (bParts ? 4 : 7); ++k)
		{
			int32 Ci = -1;
			UStaticMeshComponent* C = TakeComp(ChunkPool, Ci, 28);
			if (!C) { break; }
			const bool bGlass = XGearCCCfg::FxShard() != 0 && WreckMesh2 && WreckGlassA && WreckGlassF;   // p251: 薄い半透明の剥片
			const bool bX1 = HoldSec > 0.f && bGlass && X1ShardMesh && X1ShardA && X1ShardF;   // P1 VFX: 新しい撃破 = 薄い三角の欠片（前の六角の板は太い縁取りの塊に見えた = r2）
			C->SetStaticMesh(bX1 ? X1ShardMesh.Get() : (bGlass ? WreckMesh2.Get() : WreckMesh.Get()));
			C->SetOverlayMaterial(nullptr);
			C->SetMaterial(0, bX1 ? (Victim->Team == LocalTeam ? X1ShardA.Get() : X1ShardF.Get()) : (bGlass ? (Victim->Team == LocalTeam ? WreckGlassA.Get() : WreckGlassF.Get()) : (Victim->Team == LocalTeam ? WreckMatA.Get() : WreckMatF.Get())));
			FChunk Ck;
			Ck.Comp = Ci;
			const float Ang = (float(k) + Rs.FRandRange(-0.35f, 0.35f)) * (2.f * PI / 7.f);
			const FVector Out(FMath::Cos(Ang), FMath::Sin(Ang), 0.f);
			Ck.Pos = Ctr + Out * Rs.FRandRange(30.f, 90.f) + FVector(0.f, 0.f, Rs.FRandRange(10.f, 60.f));
			Ck.Vel = Out * Rs.FRandRange(260.f, 680.f) + FVector(0.f, 0.f, Rs.FRandRange(280.f, 640.f));
			Ck.Rot = FRotator(Rs.FRandRange(0.f, 360.f), Rs.FRandRange(0.f, 360.f), Rs.FRandRange(0.f, 360.f));
			Ck.Spin = FRotator(Rs.FRandRange(-520.f, 520.f), Rs.FRandRange(-360.f, 360.f), Rs.FRandRange(-520.f, 520.f));
			Ck.Scale = Rs.FRandRange(1.0f, 1.9f);
			Ck.Life = bFloor ? Rs.FRandRange(4.5f, 5.5f) : 1.4f;   // r1 = 1.6 秒後に倒れた場所へ残る物が小さい → 大きく長く
			Ck.bFloor = bFloor; Ck.FloorZ = FloorZ;
			if (bX1) { Ck.bPart = true; Ck.HalfCm = 9.f; }   // 薄い三角の欠片は寝かせない（平たい網を床に寝かせると、低いカメラから線にしか見えなかった = r3 の下見）
			if (bGlass) { Ck.Scale3 = bX1 ? FVector(Ck.Scale * 0.75f) : (HoldSec > 0.f ? FVector(Ck.Scale * 2.6f, Ck.Scale * 0.62f, Ck.Scale) : FVector(Ck.Scale * 1.5f, Ck.Scale, Ck.Scale)); Ck.bWide = true; }   // p251b: 薄い剥片 = 幅を 1.5 倍（P1 VFX: 細長く = 楕円の円盤に見えない）
			Ck.Delay = HoldSec; Ck.bEase = HoldSec > 0.f;
			C->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);
			C->SetWorldScale3D(HoldSec > 0.f ? FVector(0.001) : (bGlass ? Ck.Scale3 : FVector(Ck.Scale)));   // 溜めの間は見せない（部品を返さない = 見えのまま極小）
			C->SetVisibility(true);
			Chunks.Add(Ck);
			++NChunks;
		}
	}
	XGearCCVfx::NoteWreck(bFloor, NChunks, bGhost);
}

void AXGearCCCombatView::TickWreck(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TickWreck);
	for (int32 i = Ghosts.Num() - 1; i >= 0; --i)
	{
		FGhost& G = Ghosts[i];
		UStaticMeshComponent* C = GhostPool.IsValidIndex(G.Comp) ? GhostPool[G.Comp].Get() : nullptr;
		G.T += Dt;
		if (!C || G.T >= G.Life) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }
		C->SetWorldScale3D(G.Scale0 * (1.f + G.Grow * (G.T / G.Life)));   // 撃破 = 0.2 秒で 22% ふくらむ / 当たり = 0.07 秒で 3%
	}
	for (int32 i = Chunks.Num() - 1; i >= 0; --i)
	{
		FChunk& K = Chunks[i];
		UStaticMeshComponent* C = ChunkPool.IsValidIndex(K.Comp) ? ChunkPool[K.Comp].Get() : nullptr;
		if (C && K.Delay > 0.f) { K.Delay -= Dt; continue; }   // P1 VFX 第 1 段: 溜めの間は元の位置のまま
		K.T += Dt;
		if (!C || K.T >= K.Life) { if (C) { C->SetVisibility(false); } Chunks.RemoveAtSwap(i); continue; }
		const float Half = K.bPart ? K.HalfCm : (K.bWide ? 3.f : 11.f) * K.Scale;   // p251b: 薄い剥片は厚さ 5 cm   // 寝た欠片の半分の厚み（p237: 部品 = 箱のいちばん薄い向き）
		if (!K.bRest)
		{
			K.Vel.Z -= (K.bEase ? 2400.f : 980.f) * Dt;   // P1 VFX: 新しい撃破の欠片は重く落ちる（r1: 1 秒たっても宙に浮いていた）
			K.Pos += K.Vel * Dt;
			K.Rot += K.Spin * Dt;
			if (K.bFloor && K.Pos.Z <= K.FloorZ + Half)
			{
				K.Pos.Z = K.FloorZ + Half;
				if (K.Vel.Z < -140.f) { K.Vel.Z = -K.Vel.Z * 0.26f; K.Vel.X *= 0.55f; K.Vel.Y *= 0.55f; K.Spin = K.Spin * 0.45f; }   // 1 回 跳ねる
				else
				{
					K.Vel.Z = 0.f;
					const float Fr = FMath::Max(0.f, 1.f - 7.f * Dt);
					K.Vel.X *= Fr; K.Vel.Y *= Fr;
					if (!K.bPart) { K.Rot.Pitch = FMath::FInterpTo(K.Rot.Pitch, 90.f, Dt, 14.f); }   // 寝かせる（長い軸を床へ）。p237: 部品は止まった向きのまま
					K.Spin = FRotator::ZeroRotator;
					if (K.Vel.Size2D() < 12.f) { K.bRest = true; if (!K.bPart) { K.Rot.Pitch = 90.f; } }
				}
			}
		}
		const float Fade0 = FMath::Clamp((K.Life - K.T) / 0.45f, 0.f, 1.f);   // 終わりの 0.45 秒で縮んで消える
		const float Fade = K.bEase ? (1.f - FMath::Square(1.f - Fade0)) : Fade0;   // P1 VFX 第 1 段: 消える = 加速（等速に縮まない）
		C->SetWorldLocationAndRotation(K.Pos, K.Rot);
		C->SetWorldScale3D((K.bPart || K.bWide) ? K.Scale3 * Fade : FVector(K.Scale * Fade));
	}
}

// docs/93 P1 ②（p205）: 当たった機体が 0.07 秒 白く光る（docs/92 §6.3「当たった機体が 1〜2 コマ白く光る」）= 機体の姿の白い写し。見えだけ。
//   敵 = 見通しの門（XGearCCVfx::FoeSeen）の内側・機体ごとに 0.12 秒に 1 回（連射で光りっぱなしにしない）。
void AXGearCCCombatView::AddHitFlash(const AXGearCCPawn* Victim)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_AddHitFlash);
	UWorld* W = GetWorld();
	if (!W || !Victim || !WhiteMat || !Victim->Body || !Victim->Body->GetStaticMesh()) { return; }
	const float Now = W->GetTimeSeconds();
	float& Next = HitFlashNext.FindOrAdd(const_cast<AXGearCCPawn*>(Victim));
	if (Now < Next) { return; }
	Next = Now + 0.12f;
	if (HitFlashNext.Num() > 64) { for (auto It = HitFlashNext.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } } }
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	if (!XGearCCVfx::HitFlashGate(W, Victim, Lt)) { return; }   // p220: 門 + 計器（機体ごとの 0.12 秒の間引きの後の数）
	int32 Gi = -1;
	UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 12);
	if (!G) { return; }
	G->SetStaticMesh(Victim->Body->GetStaticMesh());
	for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, WhiteMat); }
	const FTransform Bt = Victim->Body->GetComponentTransform();
	G->SetWorldTransform(Bt);
	G->SetVisibility(true);
	FGhost Gh; Gh.Comp = Gi; Gh.T = 0.f; Gh.Scale0 = Bt.GetScale3D() * 1.01f; Gh.Life = 0.07f; Gh.Grow = 0.03f;
	Ghosts.Add(Gh);
}

