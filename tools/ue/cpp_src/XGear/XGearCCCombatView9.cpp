// XGearCCCombatView9 — RI1 VFX の磨き込み（X5・Rb 2026-12-23 02:19・docs/96 §6.16・設計 tools/look/beta/ri1/STATE_vfx.md）
//   描き方だけを新しくした 4 つ: スローフィールド（床・かけら・杭）/ オーバードライブの金のオーラ / 回復の弾と当たり / 壁の割れ（壁そのものは XGearCCWall.cpp が網と材を替える）
//   網と材 = 工程 33（tools/ue/33_build_cc_vfx5.py ← tools/vfx/x5_build.py・x5_shaders.py）。前の見えの網・材・器（X2Pool）には触らない。
//   🔴 見えだけ: 規則・網・当たり・bot に触らない。時刻（杭の飛び出し 1.40 秒・弾の道と着く時刻・4 + 1.5 秒）は前と同じ物を読む。
//   🔴 戻す口 = xgear.CCRiVfx（ビット 1 床と杭 / 2 オーラ / 4 回復の弾 / 8 壁）。資産が無い組は、その組だけ前の見えで描く（X5Ready）。
#include "XGearCCCombatView.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"   // 見通しの物差し（FoeSeen）= 計器
#include "XGearCCTuning.h"
#include "XGearCCStake.h"
#include "XGearCCWall.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace
{
	int32 GRiVfx = 15;   // 🔴 RI1 段 2c（Rb 2026-12-25 01:29 = 4 つとも合格・壁の新しい見えを既定に）: 前 = 7
	FAutoConsoleVariableRef CVarRiVfx(TEXT("xgear.CCRiVfx"), GRiVfx,
		TEXT("CC RI1 VFX の磨き込みの見え（ビット 1 スローフィールドの床と杭 / 2 オーバードライブの金のオーラ / 4 回復の弾 / 8 壁）。既定 15 = 4 つとも新しい見え（Rb 2026-12-25）。7 = 壁だけ今までの見え / 0 = 全部 段 2b までの見え（規則・網・判定は変わらない）"));
	// 🔴 RI1 段 3（Rb 2026-12-25 09:2x・docs/96 §6.18）: スローフィールドの床の氷の膜。既定 0 = 描かない（約 −0.6 ms・画でほとんど見分けが付かない）。1 = 前の見え（膜あり = Rb 01:29 の合格の見え）
	// 🔴 RI1 段 5b B（Rb 2026-12-27・docs/96 §6.18）: スローフィールドの軽い床。場が 2 つ以上 見えている時に、カメラにいちばん近い場のほかの細かい層を間引く（杭・霜・板氷・大きいかけらは変えない）
	int32 GX5Lite = 0;
	FAutoConsoleVariableRef CVarX5Lite(TEXT("xgear.CCRiLite"), GX5Lite,
		TEXT("CC RI1 段 5b: スローフィールドの軽い床（見えだけ）。0 = 間引かない（段 5a までの形）/ 1 = カメラにいちばん近い場のほかは、小さいかけらを描かない / 2 = いちばん近い場のほかは、小さいかけらと冷気と粉を描かない / 3 = 全部の場で小さいかけらを描かない。杭・霜・板氷・大きいかけらは変わらない（規則・網・判定も変わらない）"));
	int32 GX5LiteFarN = 0, GX5LiteNearN = 0, GX5LiteSwapN = 0;   // 計器: 遠い場として描いた回り・近い場として描いた回り・近い ⇄ 遠い が入れ替わった回数
	int32 GX5Film = 0;
	FAutoConsoleVariableRef CVarX5Film(TEXT("xgear.CCRiFilm"), GX5Film,
		TEXT("CC RI1 段 3: スローフィールドの床の氷の膜。0 = 描かない（既定・Rb 2026-12-25）/ 1 = 描く（前の見え）。杭・かけら・板氷・冷気・霜は変わらない（規則・網・判定も変わらない）"));
#if !UE_BUILD_SHIPPING
	int32 GX5Skip = 0;
	FAutoConsoleVariableRef CVarX5Skip(TEXT("xgear.CCRiVfxSkip"), GX5Skip,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・重さと画素の切り分け用）: 描かない層のビット。1 床の面 / 2 大きいかけら / 4 小さいかけら / 8 杭 / 16 冷気と粉 / 32 オーラの帯 / 64 オーラの光の塊 / 128 オーラの床 / 256 弾の体 / 512 当たりの体 / 1024 当たりの光 / 2048 壁の破片 / 4096 板氷 / 8192 弾の跡 / 16384 弾の出る瞬間と溜め / 32768 機体の霜 / 65536 = 自機の所を薄くしない / 131072 = 初めて見た機体の霜を 0 から伸ばす（前の作り = 影分身が見分けられる = 陰性対照）/ 262144 = 初めて見た機体へ麻痺明けの免疫などの始まりを写さない（同じく陰性対照）"), ECVF_Cheat);
	int32 GX5Sh = 512;
	FAutoConsoleVariableRef CVarX5Sh(TEXT("xgear.CCRiVfxShadow"), GX5Sh,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・重さと画素の切り分け用）: 影を落とす層のビット。512 = 影だけの軽い網（杭と板氷・Nanite・既定）。1 杭 / 2 大きいかけら / 4 壁の破片 / 8 板氷 = 見える網が落とす前の作り（前の既定 = 9）。0 = 影なし。1024 を足す = 影の網の高さを段にしない。2048 を足す = 板氷の影を前の時刻で（氷が届く前から出る = 直す前）"), ECVF_Cheat);
	int32 GX5Map = 1;
	FAutoConsoleVariableRef CVarX5Map(TEXT("xgear.CCRiVfxMap"), GX5Map,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・見比べ用）: 1 = 氷を床の形に沿わせ、床の無い所には張らない（既定）。0 = 平らな円のまま"), ECVF_Cheat);
	int32 GX5Lamp = 1;
	FAutoConsoleVariableRef CVarX5Lamp(TEXT("xgear.CCRiVfxLamp"), GX5Lamp,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・見比べと重さの切り分け用）: 1 = 技の光が床と機体を照らす灯を点ける（影なし・同時 6 つまで・既定）。0 = 点けない"), ECVF_Cheat);
	int32 GX5Op = 2;
	FAutoConsoleVariableRef CVarX5Op(TEXT("xgear.CCRiVfxOpaque"), GX5Op,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・重さと画の比べ用）: 2 = 後ろに機体が居る杭とカメラのそばの杭だけ半透明・ほかは不透明（既定・軽い）。0 = 杭を全部 半透明。1 = 全部 不透明"), ECVF_Cheat);
	int32 GX5Shell = 1;
	FAutoConsoleVariableRef CVarX5Shell(TEXT("xgear.CCRiVfxShell"), GX5Shell,
		TEXT("CC RI1 VFX の磨き込み（開発の版だけ・画の比べ用）: 回復の弾の体 1 = 網の殻（既定・縁が明るく中が薄い）/ 0 = 第 4 周の 3 段の入れ子（1 画素ごとに解く）"), ECVF_Cheat);
#else
	const int32 GX5Skip = 0, GX5Sh = 512, GX5Op = 2, GX5Map = 1, GX5Lamp = 1, GX5Shell = 1;
#endif
#if !UE_BUILD_SHIPPING
	// 材の数を試合の途中で上書きする口（開発の版だけ・見えの調子を 1 本のランで並べて選ぶため）。「材の名前の一部:数の名前」で 1 つの材だけにも掛かる
	struct FX5Ov { FString Mat; FName Par; float V = 0.f; };
	TArray<FX5Ov> GX5Ov;
	int32 GX5OvGen = 0;
	FAutoConsoleCommand CmdX5Set(TEXT("xgear.CCX5Set"), TEXT("CC RI1 VFX の磨き込み（開発の版だけ）: xgear.CCX5Set <数の名前 | 材:数の名前> <値> = 新しい見え（X5）の材の数を上書き。xgear.CCX5Set clear = 全部戻す"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A)
		{
			if (A.Num() < 2) { GX5Ov.Reset(); ++GX5OvGen; UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 材の数の上書きを全部 戻した")); return; }
			FX5Ov O; FString L, R1;
			if (A[0].Split(TEXT(":"), &L, &R1)) { O.Mat = L; O.Par = FName(*R1); } else { O.Par = FName(*A[0]); }
			O.V = FCString::Atof(*A[1]);
			for (int32 i = GX5Ov.Num() - 1; i >= 0; --i) { if (GX5Ov[i].Par == O.Par && GX5Ov[i].Mat == O.Mat) { GX5Ov.RemoveAt(i); } }
			GX5Ov.Add(O);
			UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 材の数の上書き: %s = %.4f（今 %d 個）"), *A[0], O.V, GX5Ov.Num());
		}));
#endif
	float Eo3(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }
	uint64 VK(uint32 Obj, uint32 Layer) { return (uint64(0x59) << 56) | (uint64(Obj & 0xFFFFFF) << 8) | uint64(Layer & 0xFF); }   // X5 の器の鍵（器が別 = X2 の鍵とぶつからない）
	const float KBrkSec = 1.45f;   // 破片の長さ 秒
	const float KFlrSec = 0.90f;   // 割れた後に、床に落ちた壁の光と映り込みが残る長さ 秒（破片が落ち切るまで）
	const float KMeltSec = 0.11f;  // 割れの始めに、割れる直前の壁の見えを重ねて溶かす長さ 秒
}

int32 XGearCCFx2::RiVfx() { return GRiVfx; }
int32 XGearCCFx2::RiVfxSkip() { return GX5Skip; }

bool AXGearCCCombatView::X5On(int32 Bit) { return (GRiVfx & Bit) != 0 && (X5Ready() & Bit) != 0; }

// 組ごとに「資産が全部読めたか」（使う時に初めて読む）。戻り = 読めた組のビット
int32 AXGearCCCombatView::X5Ready()
{
	if (X5ReadyBits < 0)
	{
		X5ReadyBits = 0;
		auto All = [&](std::initializer_list<const TCHAR*> Ms, std::initializer_list<const TCHAR*> Mt) { bool b = true; for (const TCHAR* N : Ms) { b = (X2LoadMesh(N) != nullptr) && b; } for (const TCHAR* N : Mt) { b = (X2LoadMat(N) != nullptr) && b; } return b; };
		if (All({ TEXT("X5Film"), TEXT("X5Slab"), TEXT("X5SlabS"), TEXT("X5SlabNn"), TEXT("X5SpikeNn"), TEXT("X5ChunkB"), TEXT("X5ChunkS"), TEXT("X5Spike"), TEXT("X5Shd"), TEXT("X5Vap") }, { TEXT("X5Film_N"), TEXT("X5Slab_N"), TEXT("X5Chunk_N"), TEXT("X5Spike_N"), TEXT("X5SpikeO_N"), TEXT("X5ShM_N"), TEXT("X5Shd_N"), TEXT("X5Vap_N") })) { X5ReadyBits |= 1; }
		if (All({ TEXT("X5Od"), TEXT("X5Ell"), TEXT("X5Quad") }, { TEXT("X5Od_N"), TEXT("X5OdGlow_N"), TEXT("X5OdPool_N"), TEXT("X5OdRim_N") })) { X5ReadyBits |= 2; }
		if (All({ TEXT("X5Jelly"), TEXT("X5Hit"), TEXT("X5Ell"), TEXT("X5Wake"), TEXT("X5Cast") }, { TEXT("X5JShell_N"), TEXT("X5Jelly_N"), TEXT("X5JBody_N"), TEXT("X5JHit_N"), TEXT("X5JGlow_N"), TEXT("X5Wake_N"), TEXT("X5Cast_N"), TEXT("X5JRim_N") })) { X5ReadyBits |= 4; }
		if (All({ TEXT("X5Wall_0"), TEXT("X5Wall_1"), TEXT("X5Wall_2"), TEXT("X5Wall_3"), TEXT("X5Wall_4"), TEXT("X5Brk_0"), TEXT("X5Brk_1"), TEXT("X5Brk_2"), TEXT("X5Brk_3"), TEXT("X5Brk_4") }, { TEXT("X5Wall_A"), TEXT("X5Wall_F"), TEXT("X5Brk_A"), TEXT("X5Brk_F") })) { X5ReadyBits |= 8; }
		if (All({ TEXT("X5Rime_0"), TEXT("X5Rime_1"), TEXT("X5Rime_2"), TEXT("X5Rime_3"), TEXT("X5Rime_4"), TEXT("X5Frst_0"), TEXT("X5Frst_1"), TEXT("X5Frst_2"), TEXT("X5Frst_3"), TEXT("X5Frst_4") }, { TEXT("X5Rime_N"), TEXT("X5Frst_N") })) { X5ReadyBits |= 16; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 磨き込みの資産（1 床と杭 / 2 オーラ / 4 回復の弾 / 8 壁 / 16 機体の霜）: 読めた組 %d / 31%s ｜ 口 xgear.CCRiVfx %d"), X5ReadyBits, X5ReadyBits == 31 ? TEXT("") : TEXT(" 🔴 足りない組は前の見えで描く（content の工程 33）"), GRiVfx);
	}
	return X5ReadyBits;
}

// 1 つ描く。Fl = 1 影を落とす / 2 三角を遠い順に並べる（半透明の立体）/ 4 形が止まっている / 8 影だけ（画には描かない）。Bs = 境界の倍率（材が網を動かす物）
UMaterialInstanceDynamic* AXGearCCCombatView::X5Draw(uint64 Key, const TCHAR* MeshN, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 Fl, float Bs, int32 SortPri)
{
	UStaticMesh* Sm = X2LoadMesh(MeshN);
	UMaterialInterface* Mat = X2LoadMat(MatN);
	if (!Sm || !Mat) { return nullptr; }
	FX2Inst* I = X5Insts.Find(Key);
	if (!I)
	{
		int32 Ci = -1;
		// 同じ網を持っている空きを先に取る（網の付け替え = 描画の状態の作り直しを減らす）
		for (int32 i = 0; i < X5Pool.Num(); ++i) { if (X5Pool[i] && !X5Pool[i]->IsVisible() && X5Pool[i]->GetStaticMesh() == Sm) { Ci = i; break; } }
		UStaticMeshComponent* Cn = (Ci >= 0) ? X5Pool[Ci].Get() : TakeComp(X5Pool, Ci, 96);   // 96 = 両チームの場 + 全員と分身の霜 + オーラ + 弾が重なっても足りる数（足りないと、後から来た分身の霜だけ欠ける = 監査 2 巡目 気づき 3）。要る時に 1 つずつ作る
		if (!Cn || Ci < 0) { ++NX5Full; return nullptr; }
		while (X5PoolMids.Num() <= Ci) { X5PoolMids.Add(nullptr); X5PoolMat.Add(nullptr); }
		Cn->SetAffectDistanceFieldLighting(false);        // 🔴 距離場の陰（空の光のさえぎり）から外す: 材が網を動かして隠している間も、元の網の形（半径 14 m の円）で床が茶色く暗くなっていた
		Cn->SetAffectDynamicIndirectLighting(false);
		Cn->SetVisibility(true);
		I = &X5Insts.Add(Key);
		I->Comp = Ci;
	}
	UStaticMeshComponent* C = X5Pool[I->Comp];
	if (!C) { return nullptr; }
	if (C->GetStaticMesh() != Sm) { C->SetStaticMesh(Sm); }
	if (!X5PoolMids[I->Comp] || X5PoolMat[I->Comp] != Mat)
	{
		X5PoolMids[I->Comp] = UMaterialInstanceDynamic::Create(Mat, this);
		X5PoolMat[I->Comp] = Mat;
		C->SetMaterial(0, X5PoolMids[I->Comp]);
	}
	const bool bSh = (Fl & 1) != 0, bTri = (Fl & 2) != 0;
	const bool bStp = (Fl & 12) == 12 && (GX5Sh & 1536) == 512;   // 影だけの網（杭と板氷）= 段で伸び縮みする
	const EShadowCacheInvalidationBehavior Sb = (Fl & 4) ? ((bStp || (GX5Sh & 32)) ? EShadowCacheInvalidationBehavior::Static : EShadowCacheInvalidationBehavior::Rigid) : EShadowCacheInvalidationBehavior::Auto;   // 4 = 形が止まっている = 影を使い回す（材の押し出しが在ると、動いていなくても毎フレーム影を描き直していた = 場 1 つで GPU 約 0.5 ms）
	if (C->ShadowCacheInvalidationBehavior != Sb) { C->ShadowCacheInvalidationBehavior = Sb; if (bSh) { C->MarkRenderStateDirty(); } }
	if (C->CastShadow != bSh) { C->SetCastShadow(bSh); }
	const bool bSo = (Fl & 8) != 0;
	const bool bVo = (Fl & 4) == 0 || bTri || (GX5Sh & 256) != 0;   // 形が止まった不透明の物は「動きの向き」を描かない（描かなければ、画面の奥行きとカメラの動きから正しく出る）。半透明の杭は要る。見比べ = xgear.CCRiVfxShadow に 256 を足すと前の描き方
	if (bool(C->bWorldPositionOffsetWritesVelocity) != bVo) { C->bWorldPositionOffsetWritesVelocity = bVo; C->MarkRenderStateDirty(); }
	if (C->bRenderInMainPass == bSo) { C->SetRenderInMainPass(!bSo); C->SetRenderInDepthPass(!bSo); }
	if (C->bSortTriangles != bTri) { C->bSortTriangles = bTri; C->MarkRenderStateDirty(); }
	if (!FMath::IsNearlyEqual(C->BoundsScale, Bs)) { C->SetBoundsScale(Bs); }
	if (C->TranslucencySortPriority != SortPri) { C->SetTranslucentSortPriority(SortPri); }
	if (!C->GetComponentTransform().Equals(T, 1.e-3f) || (GX5Sh & 64) != 0) { C->SetWorldTransform(T); if (bStp) { C->MarkRenderStateDirty(); } }   // 動いていない物は置き直さない（置き直すと影の控えも捨てられる）
	I->Frame = X5Frame;
	UMaterialInstanceDynamic* M = X5PoolMids[I->Comp];
	if (M)
	{
#if !UE_BUILD_SHIPPING
		while (X5PoolGen.Num() <= I->Comp) { X5PoolGen.Add(0); }
		if (X5PoolGen[I->Comp] != GX5OvGen) { M->ClearParameterValues(); X5PoolGen[I->Comp] = GX5OvGen; }
#endif
		M->SetVectorParameterValue(TEXT("Col"), Col);
		M->SetScalarParameterValue(TEXT("P0"), P0);
		M->SetScalarParameterValue(TEXT("P1"), P1);
		M->SetScalarParameterValue(TEXT("P2"), P2);
		M->SetScalarParameterValue(TEXT("P3"), P3);
#if !UE_BUILD_SHIPPING
		for (const FX5Ov& O : GX5Ov) { if (O.Mat.IsEmpty() || FString(MatN).Contains(O.Mat)) { M->SetScalarParameterValue(O.Par, O.V); } }
#endif
	}
	++NX5Draw;
	return M;
}

// 前のフレームに置かれなかった物を隠す（X2End と同じ時に呼ぶ）
void AXGearCCCombatView::X5End()
{
	for (auto It = X5Insts.CreateIterator(); It; ++It)
	{
		if (It.Value().Frame == X5Frame) { continue; }
		if (X5Pool.IsValidIndex(It.Value().Comp) && X5Pool[It.Value().Comp]) { X5Pool[It.Value().Comp]->SetVisibility(false); }
		It.RemoveCurrent();
	}
	for (FX5Lamp& Lp : X5Lamps)
	{
		if (Lp.Key == 0 || Lp.Frame == X5Frame) { continue; }
		if (UPointLightComponent* L = Lp.L.Get()) { L->SetVisibility(false); }
		Lp.Key = 0;
	}
	++X5Frame;
}

void AXGearCCCombatView::X5Lamp(uint64 Key, const FVector& Pos, const FLinearColor& Col, float Cd, float RadiusCm)
{
	UWorld* W = GetWorld();
	if (GX5Lamp == 0 || !W || Cd <= 0.05f || Key == 0) { return; }
	const float Tw = float(W->GetTimeSeconds());
	if (Tw - X5LampT >= 0.5f || Tw < X5LampT)   // 今の太陽の明るさ（昼 40 lx・夜 2 lx）→ 灯の倍率。昼に合わせた灯は夜に強すぎる
	{
		X5LampT = Tw;
		float Lux = -1.f;
		for (TActorIterator<ADirectionalLight> It(W); It; ++It) { if (const ULightComponent* D = It->GetLightComponent()) { if (D->IsVisible()) { Lux = FMath::Max(Lux, D->Intensity); } } }
		const float K = (Lux < 0.f) ? 1.f : FMath::Clamp(FMath::Sqrt(Lux / 40.f), 0.10f, 1.25f);
		if (FMath::Abs(K - X5LampK) > 0.05f || X5LampLux < 0.f) { UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 灯の倍率 %.2f（太陽 %.2f lx）"), K, Lux); }
		X5LampK = K; X5LampLux = FMath::Max(Lux, 0.f);
	}
	FX5Lamp* S = nullptr;
	for (FX5Lamp& Lp : X5Lamps) { if (Lp.Key == Key && Lp.L.IsValid()) { S = &Lp; break; } }
	if (!S) { for (FX5Lamp& Lp : X5Lamps) { if (Lp.Key == 0 && Lp.L.IsValid()) { S = &Lp; break; } } }
	if (!S)
	{
		if (X5Lamps.Num() >= 6) { ++NX5Lamp[1]; return; }
		UPointLightComponent* Ln = NewObject<UPointLightComponent>(this);
		Ln->SetupAttachment(GetRootComponent());
		Ln->SetUsingAbsoluteLocation(true);
		Ln->SetMobility(EComponentMobility::Movable);
		Ln->SetCastShadows(false);
		Ln->SetIntensityUnits(ELightUnits::Candelas);
		Ln->bUseInverseSquaredFalloff = true;
		Ln->SetSourceRadius(22.f);
		Ln->SetSpecularScale(0.7f);
		Ln->SetVisibility(false);
		Ln->RegisterComponent();
		FX5Lamp Nl; Nl.L = Ln;
		S = &X5Lamps[X5Lamps.Add(Nl)];
	}
	UPointLightComponent* L = S->L.Get();
	if (!L) { return; }
	L->SetWorldLocation(Pos);
	if (S->Key != Key) { L->SetLightColor(Col); }
	if (S->Key != Key || !FMath::IsNearlyEqual(S->Rad, RadiusCm, 1.f)) { L->SetAttenuationRadius(RadiusCm); S->Rad = RadiusCm; }
	L->SetIntensity(Cd * X5LampK);
	L->SetVisibility(true);
	S->Key = Key; S->Frame = X5Frame;
	++NX5Lamp[0];
}

// 杭が後ろの機体を隠さない: 見えている機体（自機・倒れた物・透明の物を除く = 隠れた相手の場所を教えない。影分身は本物と同じに扱う）のうち、敵 → 味方・近い順の 4 台の場所を材へ渡す。
//   🔴 網の監査（VFX の磨き込み 1 巡目・破-1 = N-10）: 敵は見通しの門（TickGap が 0.2 秒ごとに測る XGearCCVfx::FoeSeen）を通った時だけ。前は遮蔽の裏の敵の所まで薄くなり、穴がその方位を教えた。
//      まだ測っていない敵（SeenNext 0）も渡さない（bSeen の初めの値は true）。味方の影と同じ決まり（docs/86 §6）。陰性対照の口 = xgear.CCVfxFoeLos 0
//   材 = その機体へ向かう視線の上だけ薄くする（いつもは濃いまま）
void AXGearCCCombatView::X5Holes(UMaterialInstanceDynamic* M, const FVector& Fld, float Rcm, int32 LocalTeam)
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!M || !PC) { return; }
	FVector Cp; FRotator Cr;
	PC->GetPlayerViewPoint(Cp, Cr);
	const AActor* Me = PC->GetViewTarget();
	struct FHole { float D; FLinearColor V; };
	TArray<FHole, TInlineAllocator<16>> C;
	const bool bUnkL = XGearCCCfg::LocalUnknown(GetWorld());   // 🔴 RI1 段 3（C-458）: 手元の機体が届く前は全部 敵 = 見通しの門を通った機体だけ
	for (const AXGearCCPawn* P : FrPawns)
	{
		if (!P || P == Me || P->bDead || P->IsLookGone() || P->IsHidden()) { continue; }
		const FVector L = P->GetActorLocation();
		const float Dc = float(FVector::Dist2D(Cp, L));
		if (Dc < float(FVector::Dist2D(Cp, Fld)) - Rcm || Dc > 9000.f) { continue; }   // 場より手前 = 杭はその機体の後ろ
		const bool bAllyX = !bUnkL && P->Team == LocalTeam;
		XGearCCCfg::NoMeNote(GetWorld(), 2, P->Team, bAllyX);
		if (!bAllyX)
		{
			const FGapPawn* G = GapP.Find(P);
			if (!G || G->SeenNext <= 0.f || !G->bSeen) { ++NX5Hole[1]; continue; }
			++NX5Hole[0];
#if !UE_BUILD_SHIPPING
			if (G->SeenNext - float(GetWorld()->GetTimeSeconds()) > 0.195f && !XGearCCVfx::FoeSeen(GetWorld(), P, LocalTeam)) { ++NX5Hole[2]; }   // 計器: 門を測ったコマに、生の見通しで数え直す
#endif
		}
		C.Add({ Dc + (bAllyX ? 1.0e5f : 0.f), FLinearColor(float(L.X), float(L.Y), float(L.Z), FMath::Max(P->HullLenM, P->HullWidM) * 50.f * 0.92f) });
	}
	C.Sort([](const FHole& A, const FHole& B) { return A.D < B.D; });
	static const FName Hn[4] = { FName(TEXT("H0")), FName(TEXT("H1")), FName(TEXT("H2")), FName(TEXT("H3")) };
	for (int32 k = 0; k < 4; ++k) { M->SetVectorParameterValue(Hn[k], k < C.Num() ? C[k].V : FLinearColor(0.f, 0.f, 0.f, 0.f)); }
	// 自機（H4）: カメラと自機の間に立つ杭も、自機の所だけ薄くする。確認部屋の牛歩（場の中で 1.2 m/s）では、杭が数秒 自機の半分を隠していた = 決まり「自機を隠さない」
	const AXGearCCPawn* const MeP = Cast<AXGearCCPawn>(Me);
	FLinearColor Own(0.f, 0.f, 0.f, 0.f);
	if (MeP && !MeP->bDead && !MeP->IsHidden() && (GX5Skip & 65536) == 0 && float(FVector::Dist2D(Cp, Fld)) < Rcm + 600.f)
	{
		const FVector L = MeP->GetActorLocation();
		Own = FLinearColor(float(L.X), float(L.Y), float(L.Z), FMath::Max(MeP->HullLenM, MeP->HullWidM) * 50.f * 0.92f);
	}
	static const FName NOwn(TEXT("H4"));
	M->SetVectorParameterValue(NOwn, Own);
}

// ════ 床の地図（見えだけ・規則は読まない）: 場の四角 30 × 30 m を 48 × 48 の線で上から測る。出してから 0.18 秒で測り終える（氷が見え始めるのは 0.25 秒）
//   値 = R 場の床からの高さの差 cm・G 床が在る 1 / 無い 0（効く高さの幅 = XGearCCStake と同じ・急な面は床と見ない・0.5 m より高い段の縁は切る = 氷が崖を伝って伸びない）
UTexture2D* AXGearCCCombatView::X5FloorMap(const FX3Field& F, float Age)
{
	static constexpr int32 N = 48;
	static constexpr float Cell = 3000.f / float(N);
	UWorld* W = GetWorld();
	if (!X5FlatTex) { X5FlatTex = LoadObject<UTexture2D>(nullptr, TEXT("/Game/XGear/VFX2/T_X2_X5Flat.T_X2_X5Flat"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	if (!W || GX5Map == 0 || F.Rm <= 0.f) { return X5FlatTex; }
	const float Tw = float(W->GetTimeSeconds()), S = F.Rm / 14.f;
	int32 Ix = -1, Free = -1;
	for (int32 i = 0; i < X5Maps.Num(); ++i)
	{
		const FX5Map& Q = X5Maps[i];
		if (Q.Rm == F.Rm && FMath::Abs(Q.Yaw - F.YawDeg) < 0.01f && Q.Pos.Equals(F.Pos, 1.0)) { Ix = i; break; }
		if (Free < 0 && (Tw - Q.Tw > 1.f || Tw < Q.Tw)) { Free = i; }
	}
	if (Ix < 0)
	{
		if (Free < 0 && X5Maps.Num() < 6) { Free = X5Maps.AddDefaulted(); X5MapTex.Add(nullptr); }
		if (Free < 0) { return X5FlatTex; }   // 同時に 6 つより多い場 = 平らのまま
		Ix = Free;
		FX5Map& Nw = X5Maps[Ix];
		Nw = FX5Map(); Nw.Pos = F.Pos; Nw.Yaw = F.YawDeg; Nw.Rm = F.Rm; Nw.H.SetNumZeroed(N * N); Nw.Ok.SetNumZeroed(N * N);
	}
	FX5Map& M = X5Maps[Ix];
	M.Tw = Tw;
	if (M.bFin) { return (M.bFlat || !X5MapTex[Ix]) ? X5FlatTex.Get() : X5MapTex[Ix].Get(); }
	const double T0 = FPlatformTime::Seconds();
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Qp(SCENE_QUERY_STAT(XGearCCX5Map), false);
	for (const AXGearCCWall* Wl : FrWalls) { if (Wl) { Qp.AddIgnoredActor(Wl); } }   // 結晶の壁は床と見ない
	const FRotator Yr(0.f, F.YawDeg, 0.f);
	const float Lo = -XGearCCStake::BelowM * 100.f - 15.f, Hi = XGearCCStake::AboveM * 100.f - 15.f;   // 機体の底の高さの幅 − 浮く高さ 15 cm
	const int32 Cap = Age > 0.25f ? 600 : FMath::Max(200, FMath::CeilToInt(float(N * N) * W->GetDeltaSeconds() / 0.18f));
	for (int32 q = 0; M.Done < N * N && q < Cap; ++M.Done)
	{
		const float Lx = (float(M.Done % N) + 0.5f) * Cell - 1500.f, Ly = (float(M.Done / N) + 0.5f) * Cell - 1500.f;
		if (Lx * Lx + Ly * Ly > 1560.f * 1560.f) { M.Ok[M.Done] = 2; continue; }   // 円の外の角 = 測らない
		++q; ++M.Lines;
		const FVector P = FVector(F.Pos) + Yr.RotateVector(FVector(Lx * S, Ly * S, 0.f));
		for (const float Up : { Hi + 15.f, 60.f })   // 上の階の床や高い物の中から始まった時は、低い所から測り直す
		{
			FHitResult Hr;
			if (!W->LineTraceSingleByObjectType(Hr, P + FVector(0.f, 0.f, Up), P + FVector(0.f, 0.f, Lo), Obj, Qp)) { break; }
			if (Hr.bStartPenetrating) { continue; }
			const float Dz = float(Hr.ImpactPoint.Z - F.Pos.Z);
			if (Hr.ImpactNormal.Z > 0.6 && Dz > Lo && Dz < Hi) { M.Ok[M.Done] = 1; M.H[M.Done] = Dz / S; }
			break;
		}
	}
	++M.Frames;
	if (M.Done >= N * N)
	{
		M.bFin = true;
		// 塀の上など、狭くて離れた面には張らない: 高さの段 50 cm 以内でつながる面ごとに、3 × 3 の升（約 1.9 m 四方）が 1 つも入らなければ「床が無い」と同じにする
		int32 NNarrow = 0;
		{
			TArray<int32> Lab; Lab.Init(-1, N * N);
			TArray<int32> Cells;
			for (int32 s0 = 0; s0 < N * N; ++s0)
			{
				if (M.Ok[s0] != 1 || Lab[s0] >= 0) { continue; }
				Cells.Reset(); Cells.Add(s0); Lab[s0] = s0;
				for (int32 q = 0; q < Cells.Num(); ++q)
				{
					const int32 i = Cells[q], x = i % N, y = i / N;
					const int32 Nb[4] = { x > 0 ? i - 1 : i, x < N - 1 ? i + 1 : i, y > 0 ? i - N : i, y < N - 1 ? i + N : i };
					for (const int32 j : Nb) { if (M.Ok[j] == 1 && Lab[j] < 0 && FMath::Abs(M.H[j] - M.H[i]) <= 50.f) { Lab[j] = s0; Cells.Add(j); } }
				}
				bool bWide = false;
				for (const int32 i : Cells)
				{
					const int32 x = i % N, y = i / N;
					if (x < 1 || y < 1 || x > N - 2 || y > N - 2) { continue; }
					bool bAll = true;
					for (int32 dy = -1; dy <= 1 && bAll; ++dy) { for (int32 dx = -1; dx <= 1; ++dx) { if (Lab[i + dy * N + dx] != s0) { bAll = false; break; } } }
					if (bAll) { bWide = true; break; }
				}
				if (!bWide) { for (const int32 i : Cells) { M.Ok[i] = 0; M.H[i] = 0.f; } NNarrow += Cells.Num(); }
			}
		}
		TArray<float> G; G.SetNumZeroed(N * N);
		int32 NIn = 0, NOk = 0, NStep = 0; float Mn = 0.f, Mx = 0.f;
		for (int32 y = 0; y < N; ++y) { for (int32 x = 0; x < N; ++x)
		{
			const int32 i = y * N + x;
			const float Lx = (float(x) + 0.5f) * Cell - 1500.f, Ly = (float(y) + 0.5f) * Cell - 1500.f;
			const bool bIn = Lx * Lx + Ly * Ly <= 1400.f * 1400.f;
			NIn += bIn ? 1 : 0;
			if (M.Ok[i] != 1) { continue; }
			NOk += bIn ? 1 : 0; Mn = FMath::Min(Mn, M.H[i]); Mx = FMath::Max(Mx, M.H[i]); G[i] = 1.f;
			const int32 Nb[4] = { x > 0 ? i - 1 : i, x < N - 1 ? i + 1 : i, y > 0 ? i - N : i, y < N - 1 ? i + N : i };
			for (const int32 j : Nb) { if (M.Ok[j] == 1 && FMath::Abs(M.H[j] - M.H[i]) > 50.f) { G[i] = 0.42f; ++NStep; break; } }
		} }
		// 床の無い升の高さ = 隣の平均で埋める（縁で氷が下へ引かれない）。円の外の角 = 隣と同じ扱い
		for (int32 k = 0; k < 5; ++k)
		{
			const TArray<uint8> Ok0 = M.Ok;
			for (int32 y = 0; y < N; ++y) { for (int32 x = 0; x < N; ++x)
			{
				const int32 i = y * N + x;
				if (Ok0[i] == 1 || Ok0[i] == 3) { continue; }
				float Sh = 0.f, Sg = 0.f; int32 n = 0;
				const int32 Nb[4] = { x > 0 ? i - 1 : i, x < N - 1 ? i + 1 : i, y > 0 ? i - N : i, y < N - 1 ? i + N : i };
				for (const int32 j : Nb) { if (Ok0[j] == 1 || Ok0[j] == 3) { Sh += M.H[j]; Sg += G[j]; ++n; } }
				if (n > 0) { M.H[i] = Sh / float(n); if (Ok0[i] == 2) { G[i] = Sg / float(n); } M.Ok[i] = 3; }
			} }
		}
		M.bFlat = (NOk == NIn) && NStep == 0 && Mx - Mn < 2.f;
		if (!M.bFlat)
		{
			UTexture2D* Tx = X5MapTex[Ix];
			if (!Tx)
			{
				Tx = UTexture2D::CreateTransient(N, N, PF_FloatRGBA);
				if (Tx) { Tx->SRGB = false; Tx->Filter = TF_Bilinear; Tx->AddressX = TA_Clamp; Tx->AddressY = TA_Clamp; Tx->NeverStream = true; Tx->CompressionSettings = TC_HDR; }
				X5MapTex[Ix] = Tx;
			}
			if (Tx && Tx->GetPlatformData() && Tx->GetPlatformData()->Mips.Num() > 0)
			{
				FTexture2DMipMap& Mip = Tx->GetPlatformData()->Mips[0];
				if (FFloat16Color* D = static_cast<FFloat16Color*>(Mip.BulkData.Lock(LOCK_READ_WRITE))) { for (int32 i = 0; i < N * N; ++i) { D[i] = FFloat16Color(FLinearColor(M.H[i], G[i], 0.f, 1.f)); } }
				Mip.BulkData.Unlock();
				Tx->UpdateResource();
			}
		}
		M.Ms += (FPlatformTime::Seconds() - T0) * 1000.0;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 床の地図: 場 (%.0f, %.0f, %.0f) ｜ 円の内で床の在る升 %d / %d ｜ 高さの差 %.0f〜%.0f cm ｜ 段の縁の升 %d・狭い面で外した升 %d ｜ 線 %d 本・%d コマ・合わせて %.2f ms%s"),
		       F.Pos.X, F.Pos.Y, F.Pos.Z, NOk, NIn, Mn, Mx, NStep, NNarrow, M.Lines, M.Frames, M.Ms, M.bFlat ? TEXT(" ｜ 平ら = 仮の絵のまま") : TEXT(""));
		return (M.bFlat || !X5MapTex[Ix]) ? X5FlatTex.Get() : X5MapTex[Ix].Get();
	}
	M.Ms += (FPlatformTime::Seconds() - T0) * 1000.0;
	return X5FlatTex;
}

// ════ スローフィールド: 床の面（起伏の網・凍る霜の針 → 割れた氷 → 割れ目から欠けて消える）+ 本物の形のかけら（大・小）+ 杭 ════
void AXGearCCCombatView::DrawX5Field(uint32 Obj, const FX3Field& F, float Age, int32 LocalTeam, bool bNeg)
{
	const float EndAge = Age - F.Life, Ek = EndAge > 0.f ? EndAge : -1.f, Yr = FMath::DegreesToRadians(F.YawDeg);
	const FLinearColor Tc0 = XGearCCCfg::TeamColor(F.Team, LocalTeam), Tc(Tc0.R, Tc0.G, Tc0.B, F.Team == LocalTeam ? 1.f : 0.f);   // A = 自分のチームの場（夜と真っ暗の照準の周りの氷を淡くする = 照準と場が同じ色になるのは自分の場だけ）
	const FTransform T(FRotator(0.f, F.YawDeg, 0.f), FVector(F.Pos) + FVector(0.f, 0.f, 6.f), FVector(F.Rm / 14.f));   // +6 cm = 床に描いた白い線（盤面の線 = 床から +4 cm）が氷の膜（いちばん低い所 1 cm）の上へ出ない高さ
	UTexture2D* Fm = X5FloorMap(F, Age);
	auto Mp = [Fm](UMaterialInstanceDynamic* M) { if (M && Fm) { M->SetTextureParameterValue(TEXT("FMap"), Fm); } return M; };
	// 🔴 RI1 段 5b B: 軽い床 = この場で描かない層（xgear.CCRiVfxSkip と同じビット: 4 小さいかけら / 16 冷気と粉）。
	//    「いちばん近い場」= 前のコマでカメラにいちばん近かった場の距離 + 幅の内（近い → 遠い は +4 m を越えた時・遠い → 近い は +0.5 m の内 = まん中でコマごとに入れ替わらない）
	int32 Lk = 0;
	if (GX5Lite != 0)
	{
		static TMap<uint32, uint8> SFar;
		static uint64 SFr = 0; static float SMinPrev = 1.e12f, SMinCur = 1.e12f;
		if (SFr != GFrameCounter) { SFr = GFrameCounter; SMinPrev = SMinCur; SMinCur = 1.e12f; }
		FVector Cp = F.Pos; FRotator Cr = FRotator::ZeroRotator;
		if (const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr) { PC->GetPlayerViewPoint(Cp, Cr); }
		const float D = float(FVector::Dist2D(Cp, FVector(F.Pos)));
		SMinCur = FMath::Min(SMinCur, D);
		uint8& Far = SFar.FindOrAdd(Obj);
		const uint8 Was = Far;
		if (Age < 0.05f || SMinPrev > 1.e11f) { Far = (D > SMinPrev + 50.f && SMinPrev < 1.e11f) ? 1 : 0; }
		else if (Far == 0 && D > SMinPrev + 400.f) { Far = 1; }
		else if (Far != 0 && D < SMinPrev + 50.f) { Far = 0; }
		if (Was != Far && Age >= 0.05f) { ++GX5LiteSwapN; }
		if (Far != 0) { ++GX5LiteFarN; } else { ++GX5LiteNearN; }
		Lk = (GX5Lite == 3) ? 4 : (Far != 0 ? (GX5Lite == 2 ? (4 | 16) : (GX5Lite == 1 ? 4 : 0)) : 0);
	}
	if ((GX5Skip & 1) == 0 && GX5Film != 0) { Mp(X5Draw(VK(Obj, 1), TEXT("X5Film"), TEXT("X5Film_N"), T, Tc, Age, Ek, 1.f, Yr, Age > 0.40f ? 4 : 0, 1.05f, 0)); }
	if (bNeg) { return; }   // 陰性対照（xgear.CCRiDemoNeg 1）= 床の面だけ
	const int32 Still = (Age > 1.95f && Ek < 0.f && (GX5Sh & 16) == 0) ? 4 : 0;   // 凍り終わり（いちばん遅い板 = 1.75 秒）〜終わりの始まり = 形が動かない。見比べ = xgear.CCRiVfxShadow に 16 を足すと前の描き方
	// 影 = 影だけの軽い網 2 つ（杭・大きい板氷・Nanite）が落とす。前は見える網（Nanite でない）が落としていて、1 つでも在ると影のための別の描き方が動き、約 0.24 ms が固定で掛かっていた。生えるのと終わりは高さを縮めて合わせる
	if ((GX5Sh & 512) != 0 && Ek < 0.40f)
	{
		const float Sc = F.Rm / 14.f, Out = Ek < 0.f ? 1.f : 1.f - FMath::Square(FMath::Clamp(Ek / 0.36f, 0.f, 1.f));
		auto Shd = [&](uint32 Lay, const TCHAR* Nm, float Gk)
		{
			// 高さは 3 段（0.38・0.72・1.0）。毎コマ伸ばすと、エンジンは止まった後も 100 コマ「動く物」として影を毎コマ描き直す（場が生える間と終わりに +0.5 ms だった）
			const float Gz = (GX5Sh & 1024) ? Gk : (Gk < 0.11f ? 0.f : (Gk < 0.54f ? 0.38f : (Gk < 0.95f ? 0.72f : 1.f)));
			if (Gz > 0.03f) { X5Draw(VK(Obj, Lay), Nm, TEXT("X5ShM_N"), FTransform(T.GetRotation(), T.GetLocation(), FVector(Sc, Sc, Sc * Gz)), Tc, Age, Ek, 1.f, Yr, 1 | 4 | 8, 1.f, 0); }
		};
		if ((GX5Skip & 8) == 0) { Shd(16, TEXT("X5SpikeNn"), FMath::SmoothStep(1.22f, 1.60f, Age) * Out); }
		// 板氷の影は、氷の波が縁まで届いた時に 1 度で出し、終わりが始まったら先に消す（波より先に高さだけ伸ばすと、氷の無い床に黒い影だけが並んだ = 0.66〜1.30 秒と 8.3 秒）
		if ((GX5Skip & 4096) == 0) { Shd(17, TEXT("X5SlabNn"), (GX5Sh & 2048) ? FMath::SmoothStep(0.45f, 1.45f, Age) * Out : ((Age > 1.32f && Ek < 0.f) ? 1.f : 0.f)); }
	}
	if ((GX5Skip & 4096) == 0)   // 重なる板氷。影は、大きい板だけの軽い網 X5SlabS（三角 約 1/10・同じ材の押し出しで一緒に動く）が落とす
	{
		Mp(X5Draw(VK(Obj, 5), TEXT("X5Slab"), TEXT("X5Slab_N"), T, Tc, Age, Ek, 1.f, Yr, ((GX5Sh & 128) ? 1 : 0) | Still, 1.10f, 0));
		if ((GX5Sh & 8) != 0) { Mp(X5Draw(VK(Obj, 8), TEXT("X5SlabS"), TEXT("X5Slab_N"), T, Tc, Age, Ek, 1.f, Yr, 1 | 8 | Still, 1.10f, 0)); }
	}
	if ((GX5Skip & 2) == 0) { Mp(X5Draw(VK(Obj, 2), TEXT("X5ChunkB"), TEXT("X5Chunk_N"), T, Tc, Age, Ek, 1.f, Yr, ((GX5Sh & 2) ? 1 : 0) | Still, 1.15f, 0)); }
	if (((GX5Skip | Lk) & 4) == 0) { Mp(X5Draw(VK(Obj, 3), TEXT("X5ChunkS"), TEXT("X5Chunk_N"), T, Tc, Age, Ek, 1.f, Yr, Still, 1.15f, 0)); }
	if ((GX5Skip & 8) == 0 && Ek >= 0.f) { if (UMaterialInstanceDynamic* M = Mp(X5Draw(VK(Obj, 7), TEXT("X5Shd"), TEXT("X5Shd_N"), T, Tc, Age, Ek, 1.f, Yr, (GX5Sh & 1) ? 1 : 0, 1.35f, 0))) { X5Holes(M, F.Pos, F.Rm * 100.f, LocalTeam); } }   // 終わり: 杭が、立っていた形のまま塊に割れて落ちる
	if ((GX5Skip & 8) == 0 && Age > 0.30f && Ek < 0.52f)
	{
		// 杭 126 本。後ろに機体が居る杭とカメラのすぐそばの杭だけ半透明（Sel 1）・ほかは不透明（Sel 2 = 重なった奥の杭を塗り直さない = 半分の重さ）。どちらに入るかは材の押し出しが杭ごとに決める（2 つの網で同じ式 = 必ず片方だけに出る）。終わりは、薄れて塊へ替わっている杭だけが半透明（同じ式が決める）
		const bool bHy = GX5Op == 2;
		static const FName NSel(TEXT("Sel"));
		auto Put = [&](uint32 Lay, bool bOp, float Sel)
		{
			UMaterialInstanceDynamic* M = Mp(X5Draw(VK(Obj, Lay), TEXT("X5Spike"), bOp ? TEXT("X5SpikeO_N") : TEXT("X5Spike_N"), T, Tc, Age, Ek, 1.f, Yr, ((GX5Sh & 1) ? 1 : 0) | (bOp ? 0 : 2) | ((bOp && Age > 1.95f && (GX5Sh & 16) == 0) ? 4 : Still), 1.10f, 0));
			if (M) { M->SetScalarParameterValue(NSel, Sel); X5Holes(M, F.Pos, F.Rm * 100.f, LocalTeam); }
		};
		if (bHy || GX5Op == 1) { Put(9, true, bHy ? 2.f : 0.f); }
		if (GX5Op != 1) { Put(4, false, bHy ? 1.f : 0.f); }
	}
	if (((GX5Skip | Lk) & 16) == 0) { Mp(X5Draw(VK(Obj, 6), TEXT("X5Vap"), TEXT("X5Vap_N"), T, Tc, Age, Ek, 1.f, Yr, 0, 1.25f, 1)); ++NX5Lay[0]; }   // 冷気と粉: 溜めの筋 → 凍る瞬間の閃き → 波の先と杭の根元のしぶき → 床を這う冷気と漂う粒（杭の後に描く）
}

// ════ オーバードライブの金のオーラ: うねって回る帯と火の粉 + 厚みで積む光の塊 + 床の渦 ════
bool AXGearCCCombatView::DrawX5Od(uint32 Slot, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, const FVector& Vel, float Age, float EndK, bool bOwn, const FVector& CamP)
{
	const FLinearColor Gold(1.f, 0.62f, 0.16f, 1.f);
	const float DistM = float(FVector::Dist(CamP, Loc)) / 100.f;
	const float Wide = bOwn ? 1.f : 1.f + 1.5f * FMath::Clamp((DistM - 14.f) / 36.f, 0.f, 1.f), Own = bOwn ? 1.f : 0.f;
	const FRotator Yr(0.f, YawDeg, 0.f);
	const FVector Vl = Yr.UnrotateVector(Vel) / 100.f;   // 機体の向きで見た速さ m/s（帯が後ろへ流れる）
	const float Vk = FMath::Min(1.f, 40.f / FMath::Max(float(Vl.Size()), 1.f));   // 置き直しの跳びで帯が伸び切らない
	const FLinearColor Ex(float(HalfCm.X), float(HalfCm.Y), float(HalfCm.Z), Wide), Vv(float(Vl.X) * Vk, float(Vl.Y) * Vk, float(Vl.Z) * Vk * 0.5f, 0.f);
	auto Put = [&](UMaterialInstanceDynamic* M) { if (M) { M->SetVectorParameterValue(TEXT("Ex"), Ex); M->SetVectorParameterValue(TEXT("Vel"), Vv); } return M != nullptr; };
	bool bOk = true;
	if (bFloor && (GX5Skip & 128) == 0) { X5Draw(VK(Slot, 10), TEXT("X5Quad"), TEXT("X5OdPool_N"), FTransform(Yr, FVector(Loc.X, Loc.Y, FloorZ + 4.f), FVector(3.3f, 3.3f, 1.f)), Gold, Age, EndK, 1.f, Own, 0, 1.f, -1); }
	if ((GX5Skip & 64) == 0) { bOk = Put(X5Draw(VK(Slot, 11), TEXT("X5Ell"), TEXT("X5OdGlow_N"), FTransform(Yr, Loc, FVector::OneVector), Gold, Age, EndK, 1.f, Own, 0, 1.2f, 0)) && bOk; }
	if ((GX5Skip & 32) == 0) { bOk = Put(X5Draw(VK(Slot, 12), TEXT("X5Od"), TEXT("X5Od_N"), FTransform(Yr, Loc, FVector::OneVector), Gold, Age, EndK, 1.f, Own, 0, 24.f, 1)) && bOk; }
	if (DistM < 34.f)   // 金の光が床と船体を舐めて回る（主の光の道の式 = 材の OD_PATH の hd と同じ）
	{
		const float T0 = Age + 0.10f * (1.f - FMath::Exp(-FMath::Max(Age, 0.f) / 0.050f)), Hd = 3.4f * T0 + 3.8f * (1.f - FMath::Exp(-T0 / 0.15f)), Fd = FMath::Square(FMath::Clamp(1.f - EndK * 1.4f, 0.f, 1.f)) * FMath::Clamp(Age / 0.06f, 0.f, 1.f) * (1.f + 1.2f * FMath::Exp(-Age * 7.f));
		const int32 Ln = bOwn ? 2 : 1;
		for (int32 k = 0; k < Ln; ++k)
		{
			const float Th = float(k) * PI + 0.9f - (Hd - 0.7f);
			// 敵と味方の灯は、船体から離して床のそばに置く = 床は照らすが、機体のチームの色の線を金で白く飛ばさない
			const FVector Lp = bOwn ? FVector(FMath::Cos(Th) * (HalfCm.X + 28.f), FMath::Sin(Th) * (HalfCm.Y + 44.f), HalfCm.Z * (0.45f + 0.70f * FMath::Sin(Th + (k > 0 ? 0.9f : -0.9f))))
				: FVector(FMath::Cos(Th) * (HalfCm.X + 46.f), FMath::Sin(Th) * (HalfCm.Y + 62.f), -HalfCm.Z * 0.60f);
			X5Lamp(VK(Slot, 13 + k), Loc + Yr.RotateVector(Lp), FLinearColor(1.f, 0.60f, 0.17f, 1.f), (k == 0 ? (bOwn ? 34.f : 20.f) : 13.f) * Fd, k == 0 ? 380.f : 260.f);
		}
	}
	return bOk;
}

// ════ 回復の弾: 飛ぶ間（クラゲの体 1 つの網）と、当たり（相手の機体を包む光 + ほどける殻と輪）。戻り = まだ描く物が在るか ════
bool AXGearCCCombatView::DrawX5Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, const FVector& To, float Dn, const FVector& Pos, const FVector& Dir, float U, float KSz, bool bNeg, const FVector4f* Wk)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	const float HitAge = Tt - H.Dur;
	const FVector Up(0.f, 0.f, 1.f);
	FVector Cp = To; FRotator Cr = FRotator::ZeroRotator;
	if (const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr) { PC->GetPlayerViewPoint(Cp, Cr); }
	// 照準の窓: 自分に掛かる時（自分へ来る弾・自分の回復の光）は、画面の真ん中 = 照準のまわりを透かす
	const APlayerController* PcA = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const FVector Af = Cr.Vector();
	const FLinearColor Aim(float(Af.X), float(Af.Y), float(Af.Z), (PcA && H.To.IsValid() && (PcA->GetPawn() == H.To.Get() || PcA->GetViewTarget() == H.To.Get())) ? 1.f : 0.f);
	// 飛んだ跡: らせんの光の糸と薄い膜（通った所の 8 点を結ぶ）。当たった後は 0.42 秒で消える
	if (HitAge < 0.42f && !bNeg && (GX5Skip & 8192) == 0)
	{
		float Far = 0.f;
		for (int32 k = 0; k < 8; ++k) { Far = FMath::Max(Far, FVector3f(Wk[k].X, Wk[k].Y, Wk[k].Z).Size()); }
		const UStaticMesh* Sm = X2LoadMesh(TEXT("X5Wake"));
		const float Sr = Sm ? FMath::Max(float(Sm->GetBounds().SphereRadius), 5.f) : 20.f;
		const float Bs = FMath::CeilToFloat((Far + 260.f) / Sr / 12.f) * 12.f;   // 網は 1 点に畳んである = 境界は跡の長さで決める（12 倍ずつ = 毎フレーム変えない）
		// 弾が自分へ向かって来る時（受ける側）は、糸と膜が正面で 1 つに重なって緑の塊になる → 向かって来るほど薄く（体だけで見せる）
		const float Face = float(FVector::DotProduct(Dir, (Cp - Pos).GetSafeNormal()));
		const float Wf = (1.f - 0.92f * FMath::SmoothStep(0.20f, 0.75f, Face)) * (1.f - 0.80f * FMath::SmoothStep(0.55f, 0.95f, -Face));   // 撃った側（離れて行く）も同じ理由で薄く
		if (UMaterialInstanceDynamic* M = X5Draw(VK(Obj, 23), TEXT("X5Wake"), TEXT("X5Wake_N"), FTransform(FRotator::ZeroRotator, H.From, FVector::OneVector), Lime, Tt, FMath::Max(HitAge, 0.f), Wf, 0.f, 0, Bs, 0))
		{
			static const FName An[8] = { FName(TEXT("A0")), FName(TEXT("A1")), FName(TEXT("A2")), FName(TEXT("A3")), FName(TEXT("A4")), FName(TEXT("A5")), FName(TEXT("A6")), FName(TEXT("A7")) };
			for (int32 k = 0; k < 8; ++k) { M->SetVectorParameterValue(An[k], FLinearColor(Wk[k].X, Wk[k].Y, Wk[k].Z, Wk[k].W)); }
			++NX5Lay[1];
		}
	}
	// 出る瞬間（0.46 秒）: 機首に付いて動く（走りながら撃っても後ろへ置いて行かれない）
	if (Tt < 0.46f && !bNeg && (GX5Skip & 16384) == 0)
	{
		const AXGearCCPawn* Sp = H.Src.Get();
		const FVector Mz = Sp ? Sp->GetActorLocation() + X5VisOff(Sp) + Sp->GetActorForwardVector() * 170.f + FVector(0.f, 0.f, 70.f) : H.From;
		const FVector Fd = FVector(To.X - Mz.X, To.Y - Mz.Y, 0.f).GetSafeNormal();
		X5Draw(VK(Obj, 24), TEXT("X5Cast"), TEXT("X5Cast_N"), FTransform(Fd.IsNearlyZero() ? FRotator::ZeroRotator : Fd.Rotation(), Mz, FVector::OneVector), Lime, Tt, 0.f, 1.f, 0.f, 0, 4.f, 1);
		++NX5Lay[2];
	}
	// 体: 飛ぶ間と、当たって 0.22 秒（網の殻がほどけて相手に被さる）。第 4 周の体（口 0）は 0.36 秒
	if (HitAge < (GX5Shell ? 0.22f : 0.36f) && (GX5Skip & 256) == 0)
	{
		// 体の向き = 進む向き（+X）・ゆっくり巻く。大きさ = 1.0 が傘の半径 1 m
		const FVector Fx = Dir, Rt = FVector::CrossProduct(Up, Fx).GetSafeNormal(), Uz = FVector::CrossProduct(Fx, Rt);
		const float An = Tt * 0.7f;
		const FVector Ay = Rt * FMath::Cos(An) + Uz * FMath::Sin(An);
		const FMatrix Rm = FRotationMatrix::MakeFromXY(Fx, Ay);
		const float Sz = 0.85f * KSz * (0.70f + 0.30f * FMath::Clamp(U / 0.25f, 0.f, 1.f)) * (1.f + 0.30f * FMath::SmoothStep(0.55f, 1.f, U));   // 着く直前に膨らんで相手の機体を包む（前 = 0.75 倍へ縮み、当たる 0.2 秒前に船体の中へ消えて何も見えなかった）
		// 糸の遅れ = 0.12 秒前の向きと今の向きの差（曲がる時に外へ振れる）
		H.Trail.Add(FVector4f(float(Dir.X), float(Dir.Y), float(Dir.Z), Tw));
		if (H.Trail.Num() > 40) { H.Trail.RemoveAt(0, H.Trail.Num() - 40); }
		FVector Old = Dir;
		for (int32 i = H.Trail.Num() - 1; i >= 0; --i) { if (Tw - H.Trail[i].W >= 0.12f) { Old = FVector(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z); break; } }
		const FVector Lw = (Old - Dir) * -160.f, Ll = Rm.InverseTransformVector(Lw);
		const FTransform Bt(Rm.ToQuat(), HitAge <= 0.f ? Pos : To, FVector(Sz));
		const float Gr = FMath::Lerp(0.40f, 1.f, Eo3(Tt / 0.24f));   // 手元で育った結晶（DrawX5Charge の終わりの大きさ）から始めて膨らむ
		auto Pk = [&](UMaterialInstanceDynamic* M) { if (M) { M->SetVectorParameterValue(TEXT("Aim"), FLinearColor(Aim.R, Aim.G, Aim.B, Aim.A * 0.75f)); M->SetVectorParameterValue(TEXT("Lag"), FLinearColor(float(Ll.X), float(Ll.Y), float(Ll.Z), 0.f)); } };
		if (GX5Shell) { Pk(X5Draw(VK(Obj, 20), TEXT("X5Jelly"), TEXT("X5JShell_N"), Bt, Lime, Tt, FMath::Clamp(HitAge / 0.22f, 0.f, 1.f), 1.f, Gr, 2, 3.0f, 1)); }
		else if (UMaterialInstanceDynamic* M = X5Draw(VK(Obj, 26), TEXT("X5Ell"), TEXT("X5JBody_N"), Bt, Lime, Tt, FMath::Clamp(HitAge / 0.36f, 0.f, 1.f), 1.f, Gr, 0, 1.1f, 1)) { M->SetVectorParameterValue(TEXT("Aim"), FLinearColor(Aim.R, Aim.G, Aim.B, Aim.A * 0.75f)); }
		if (UMaterialInstanceDynamic* M = (GX5Shell || HitAge >= 0.22f) ? nullptr : X5Draw(VK(Obj, 20), TEXT("X5Jelly"), TEXT("X5Jelly_N"), Bt, Lime, Tt, FMath::Clamp(HitAge / 0.22f, 0.f, 1.f), 1.f, Gr, 2, 3.0f, FVector::DotProduct(Dir, Pos - Cp) > 0.0 ? 2 : 0)) { M->SetVectorParameterValue(TEXT("Aim"), FLinearColor(Aim.R, Aim.G, Aim.B, Aim.A * 0.75f)); M->SetVectorParameterValue(TEXT("Lag"), FLinearColor(float(Ll.X), float(Ll.Y), float(Ll.Z), 0.f)); }
	}
	if (HitAge <= 0.f && !bNeg) { X5Lamp(VK(Obj, 25), Pos - Dir * 20.f, Lime, 46.f * Eo3(Tt / 0.15f) * (0.75f + 0.25f * FMath::Sin(Tt * 10.47f)), 480.f); }   // 弾が近くの床と機体を黄緑に照らす
	if (HitAge <= 0.f) { return true; }
	if (HitAge > 1.05f) { return false; }
	// 当たり: 相手の機体を包む光 + 上と下から巻く光の糸と欠片。遠いほど線を太く・着いた光を強く（6 m → 20 m で 1 → 2.3 倍 = 撃った側からも読める）
	const AXGearCCPawn* Tp = H.To.Get();
	const float Yaw = Tp ? float(Tp->VisRoot ? Tp->VisRoot->GetComponentRotation().Yaw : Tp->GetActorRotation().Yaw) : 0.f;
	const float Fk = 1.f + 1.3f * FMath::Clamp((float(FVector::Dist(Cp, To)) / 100.f - 6.f) / 14.f, 0.f, 1.f);
	const FLinearColor Ex = Tp ? FLinearColor(Tp->HullLenM * 50.f, Tp->HullWidM * 50.f, Tp->HullHgtM * 50.f, Fk) : FLinearColor(134.5f, 85.5f, 36.f, Fk);
	const FRotator Yr(0.f, Yaw, 0.f);
	auto Put = [&](UMaterialInstanceDynamic* M) { if (M) { M->SetVectorParameterValue(TEXT("Ex"), Ex); } };
	if ((GX5Skip & 1024) == 0) { Put(X5Draw(VK(Obj, 21), TEXT("X5Ell"), TEXT("X5JGlow_N"), FTransform(Yr, To, FVector::OneVector), Lime, HitAge, 0.f, 1.f, 0.f, 0, 1.2f, 0)); }
	if ((GX5Skip & 512) == 0 && !bNeg) { UMaterialInstanceDynamic* Mh = X5Draw(VK(Obj, 22), TEXT("X5Hit"), TEXT("X5JHit_N"), FTransform(Yr, FVector(To.X, To.Y, To.Z - Dn), FVector::OneVector), Lime, HitAge, 0.f, 1.f, 0.f, 0, 3.0f, 1); Put(Mh); if (Mh) { Mh->SetVectorParameterValue(TEXT("Aim"), Aim); } }
	if (Tp && !Tp->IsLookGone() && (GX5Skip & 1024) == 0) { DrawX5HullRim(Tp, 0xE3, TEXT("X5JRim_N"), Lime, Ex, HitAge, 0.f, 0.f); }   // 船体の峰を下から上へ昇る光（白く塗りつぶさない = 機体の色と模様が残る）
	if (!bNeg) { X5Lamp(VK(Obj, 25), To + FVector(0.f, 0.f, FMath::Lerp(-10.f, 130.f, Eo3(HitAge / 0.6f)) - 30.f), Lime, 36.f * FMath::Square(FMath::Clamp(1.f - HitAge / 0.95f, 0.f, 1.f)), 480.f); }
	return true;
}

// 船体の網の形の膜（役ごと・X5Frst_0〜4）に光る材を載せる。面から少し離すのは材の側（RIM_WPO）
bool AXGearCCCombatView::DrawX5HullRim(const AXGearCCPawn* P, uint32 Layer, const TCHAR* Mat, const FLinearColor& Col, const FLinearColor& Ex, float Age, float EndK, float Own)
{
	if (!P || (X5ReadyBits & 16) == 0 || !P->Body || !P->Body->GetStaticMesh()) { return false; }
	static const FName KHull[5] = { FName(TEXT("CC_ASSAULT_01_ai")), FName(TEXT("CC_DEFENDER_01_ai")), FName(TEXT("CC_SUPPORT_01_ai")), FName(TEXT("CC_OPERATOR_01_ai")), FName(TEXT("CC_JAMMER_01_ai")) };
	static const TCHAR* const KFilm[5] = { TEXT("X5Frst_0"), TEXT("X5Frst_1"), TEXT("X5Frst_2"), TEXT("X5Frst_3"), TEXT("X5Frst_4") };
	const FName Hn = P->Body->GetStaticMesh()->GetFName();
	int32 R = -1;
	for (int32 k = 0; k < 5; ++k) { if (KHull[k] == Hn) { R = k; break; } }
	if (R < 0) { return false; }
	UMaterialInstanceDynamic* M = X5Draw(VK(P->GetUniqueID(), Layer), KFilm[R], Mat, P->Body->GetComponentTransform(), Col, Age, EndK, 1.f, Own, 0, 1.1f, 0);
	if (M) { M->SetVectorParameterValue(TEXT("Ex"), Ex); }
	return M != nullptr;
}

bool AXGearCCCombatView::DrawX5OdRim(const AXGearCCPawn* P, const FVector& HalfCm, float Age, float EndK, bool bOwn)
{
	if ((GX5Skip & 64) != 0) { return false; }
	return DrawX5HullRim(P, 0xE2, TEXT("X5OdRim_N"), FLinearColor(1.f, 0.62f, 0.16f, 1.f), FLinearColor(float(HalfCm.X), float(HalfCm.Y), float(HalfCm.Z), 1.f), Age, EndK, bOwn ? 1.f : 0.f);
}

// 初めて見た機体の霜の始まり（影分身が出た・途中から入った）。
//   🔴 網の監査（VFX の磨き込み 1 巡目・破-2 = N-10）: 前は「初めて見た時」から霜が伸びた = 出たばかりの分身だけ霜が 0 から伸び、伸び切ったままの 1 機が本物と読めた（約 0.9 秒）。
//      解けかけ（旗が切れて 0.62 秒）と噛んだ瞬間の光も同じ = 本物にだけ残った。
//   = 同じチーム・同じ役・同じ名札の機体（= 本物か、先に写した分身）の霜の状態（始まり・解けた時刻・噛んだ時刻・流れ）を丸ごと写す。居なければ伸び切った姿から。戻す = 開発の版で xgear.CCRiVfxSkip 131072
void AXGearCCCombatView::X5RimeFirst(const AXGearCCPawn* P, FGapPawn& G, float Tw)
{
	if (!P || (GX5Skip & 131072) != 0) { return; }
	auto IsOn = [](const AXGearCCPawn* X) { return (X->StatusBits & 128) != 0 && (X->StatusBits & 1) == 0; };   // DrawX5Rime の bOn と同じ
	const AXGearCCPawn* Q = nullptr; const FGapPawn* S = nullptr;
	for (const TPair<TWeakObjectPtr<const AXGearCCPawn>, FGapPawn>& It : GapP)   // 役も見る = 名札が空の時・重なる時（人と bot が同じ名）にも本物を取り違えない（1 チームに同じ役は 1 機）
	{
		const AXGearCCPawn* X = It.Key.Get();
		if (!X || X == P || !It.Value.bInit || X->Team != P->Team || X->RoleIdx != P->RoleIdx || X->NameTag != P->NameTag) { continue; }
		Q = X; S = &It.Value;
		break;
	}
	const bool bFade = S && !S->bRime && Tw - S->RimeEnd >= 0.f && Tw - S->RimeEnd < 0.62f;
	if (IsOn(P)) { G.bRime = true; G.RimeEnd = -9.f; G.RimeAt = !S ? Tw - 2.f : ((S->bRime || bFade) ? S->RimeAt : Tw); }
	else if (bFade) { G.RimeAt = S->RimeAt; G.RimeEnd = S->RimeEnd; }
	else if (S && S->bRime && !IsOn(Q)) { G.RimeAt = S->RimeAt; G.RimeEnd = Tw; }   // 本物の旗がこのコマで切れた（本物を見る番が後）
	else { return; }
	if (S) { G.RimeBite = S->RimeBite; G.Vel = S->Vel; }   // 流れも写す（分身は生まれて 0.05 秒 = 速さを測るまで、欠片が流れなかった）
#if !UE_BUILD_SHIPPING
	UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 初めて見た機体の霜: %s（名札 %s・チーム %d）= 旗 %d・始まりから %.2f 秒・解けてから %.2f 秒 ｜ 写した元 %s"), *P->GetName(), *P->NameTag, int32(P->Team), IsOn(P) ? 1 : 0, Tw - G.RimeAt, G.bRime ? -1.f : Tw - G.RimeEnd, Q ? *Q->GetName() : TEXT("無し（伸び切った姿から）"));
#endif
}

// ════ 場で遅い機体の霜: 船体の形の網（役ごと・X5Rime_0〜4）に沿って霜が広がり、縁から小さな氷が生える → 解けると砕けて落ちる（0.6 秒）。
//   bOn = 旗 128（場の上か、出て 2 秒）。色は中立の氷（チームの色を使わない）。毎秒 40 が噛むたびに（0.5 秒ごと）氷が内から光る ════
bool AXGearCCCombatView::DrawX5Rime(const AXGearCCPawn* P, FGapPawn& G, bool bOn, bool bVis, bool bOwn, float Tw, const FVector& CamP)
{
	if (!P || !X5On(1) || (X5ReadyBits & 16) == 0 || (XGearCCCfg::RiLook() & 1) == 0) { return false; }
	if (bOn && !G.bRime) { G.bRime = true; G.RimeAt = Tw; G.RimeEnd = -9.f; }
	else if (!bOn && G.bRime) { G.bRime = false; G.RimeEnd = Tw; }
	const float End = G.bRime ? -1.f : Tw - G.RimeEnd;
	if (!G.bRime && (End < 0.f || End > 0.62f)) { return false; }
	if (!bVis || !P->Body || !P->Body->GetStaticMesh() || (GX5Skip & 32768) != 0) { return G.bRime; }
	static const FName KHull[5] = { FName(TEXT("CC_ASSAULT_01_ai")), FName(TEXT("CC_DEFENDER_01_ai")), FName(TEXT("CC_SUPPORT_01_ai")), FName(TEXT("CC_OPERATOR_01_ai")), FName(TEXT("CC_JAMMER_01_ai")) };
	static const TCHAR* const KRime[2][5] = { { TEXT("X5Rime_0"), TEXT("X5Rime_1"), TEXT("X5Rime_2"), TEXT("X5Rime_3"), TEXT("X5Rime_4") }, { TEXT("X5Frst_0"), TEXT("X5Frst_1"), TEXT("X5Frst_2"), TEXT("X5Frst_3"), TEXT("X5Frst_4") } };   // 細い氷の針 / 船体の面に沿う透けた霜
	const FName Hn = P->Body->GetStaticMesh()->GetFName();
	int32 R = -1;
	for (int32 k = 0; k < 5; ++k) { if (KHull[k] == Hn) { R = k; break; } }
	if (R < 0) { return false; }   // 知らない船体（仮の箱）= 前の見え
	const FTransform Bt = P->Body->GetComponentTransform();
	const float Far = bOwn ? 1.f : FMath::Clamp(float(FVector::Dist(CamP, Bt.GetLocation())) / 700.f, 1.f, 2.0f);   // 遠いほど氷を大きく（15 m で 2 倍）= 遠くでも形で読める
	const float Ba = Tw - G.RimeBite, Bite = (Ba >= 0.f && Ba < 0.6f) ? FMath::Min(Ba / 0.03f, 1.f) * FMath::Exp(-Ba / 0.13f) : 0.f;
	const FVector Vl = Bt.InverseTransformVectorNoScale(G.Vel) / 100.0;
	for (int32 k = 0; k < 2; ++k)
	{
		UMaterialInstanceDynamic* M = X5Draw(VK(P->GetUniqueID(), 0xE0 + k), KRime[k][R], k == 0 ? TEXT("X5Rime_N") : TEXT("X5Frst_N"), Bt, FLinearColor(0.40f, 0.70f, 1.f, 1.f), Tw - G.RimeAt, End, Bite, Far, 0, k == 0 ? 3.0f : 1.1f, 0);
		if (!M) { continue; }
		M->SetScalarParameterValue(TEXT("Sc"), float(Bt.GetScale3D().X));
		M->SetVectorParameterValue(TEXT("Vel"), FLinearColor(float(Vl.X), float(Vl.Y), float(Vl.Z), 0.f));
	}
	++NX5Rime[0];
	return G.bRime;
}

bool AXGearCCCombatView::FieldBite(const AXGearCCPawn* Me, const AXGearCCPawn* Target, float Damage)
{
	if (!Me || !Target || !X5On(1) || (X5ReadyBits & 16) == 0 || (XGearCCCfg::RiLook() & 1) == 0) { return false; }
	if (Me->RoleIdx != 1 || (Target->StatusBits & 128) == 0 || Damage < 14.f || Damage > 23.f) { return false; }   // 毎秒 40 を 0.5 秒ごとにまとめた 20（重散弾の 1 粒 = 26 とは別）
	if (FGapPawn* G = GapP.Find(Target)) { G->RimeBite = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f; ++NX5Rime[1]; }
	return true;
}

// 回復の弾の溜め（撃つ本人の手元だけ）: 機首の 1.5 m 前・照準の下。押している間 = 小さな結晶が回りながら光の糸を巻き込む
void AXGearCCCombatView::DrawX5Charge(const AXGearCCPawn* P, float Held, float Gone)
{
	if (!P || (GX5Skip & 16384) != 0) { return; }
	const FRotator Yr(0.f, float(P->VisRoot ? P->VisRoot->GetComponentRotation().Yaw : P->GetActorRotation().Yaw), 0.f);
	// 離したら 0.07 秒で弾の出る場所（機首の 1.7 m 前・0.7 m 上 = DrawX5Heal の出る瞬間）へ飛び込み、弾に替わる
	const float Go = FMath::Clamp(Gone / 0.07f, 0.f, 1.f), Ge = Go * Go;
	const FVector C = P->GetActorLocation() + X5VisOff(P) + Yr.RotateVector(FMath::Lerp(FVector(150.f, 0.f, 18.f), FVector(170.f, 0.f, 70.f), Ge));
	X5Draw(VK(689, 24), TEXT("X5Cast"), TEXT("X5Cast_N"), FTransform(Yr, C, FVector(1.f + 0.30f * Ge)), FLinearColor::FromSRGBColor(FColor(178, 255, 72)), -1.f, FMath::Max(Held, 0.001f), 1.f - FMath::SmoothStep(0.05f, 0.11f, Gone), 0.f, 0, 4.f, 0);
	// 3 段の結晶を手元で育てる（離した弾は同じ大きさから始まる。体が網の殻へ替わる所は、撃ち出しの閃きが隠す）
	X5Draw(VK(689, 26), TEXT("X5Ell"), TEXT("X5JBody_N"), FTransform(Yr.Quaternion() * FQuat(FVector::ForwardVector, Held * 0.7f), C, FVector(0.77f)), FLinearColor::FromSRGBColor(FColor(178, 255, 72)), FMath::Max(Held, 0.001f), 0.f, 1.f - FMath::SmoothStep(0.03f, 0.08f, Gone), 0.06f + 0.34f * Eo3(Held / 0.32f), 0, 1.1f, 1);
	++NX5Lay[3];
}

// 見えている機体（VisRoot = 刻みの間を補った位置 + 網の戻しの段差の慣らし）と、規則の位置の差
FVector AXGearCCCombatView::X5VisOff(const AXGearCCPawn* P)
{
	return (P && P->VisRoot) ? P->VisRoot->GetComponentLocation() - P->GetActorLocation() : FVector::ZeroVector;
}

// ════ 壁の割れ: 節の形のままの厚い破片が、弾の来た側の反対へ飛んで落ちる（Gen 1 = 寿命の終わりに自分の重さで崩れる）════
void AXGearCCCombatView::AddX5Break(const FVector& NodeFloor, float YawDeg, int32 Node, int32 Team, float Push, float Gen, AXGearCCWall* Wl, uint8 Before)
{
	if (X5Brks.Num() >= 15) { X5Brks.RemoveAt(0); }
	FX5Brk B; B.Pos = NodeFloor; B.Yaw = YawDeg; B.Node = FMath::Clamp(Node, 0, 4); B.Team = Team; B.Push = Push; B.Gen = Gen; B.T0 = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f; B.Id = X5BrkSeq++;
	// 割れる直前の壁の見え（端・当たりの波・固まり具合）を控える = 始めの 0.11 秒、同じ場所に重ねて溶かす。壁の節の板は、このコマで隠す
	B.EdL = B.Node == 0 ? 0.50f : ((Before & (1 << (B.Node - 1))) ? 0.f : 1.f); B.EdR = B.Node == 4 ? 0.50f : ((Before & (1 << (B.Node + 1))) ? 0.f : 1.f);
	if (Wl) { B.Ph = Wl->ViewPhase(); XGearCCFx2::ShieldHits(Wl, B.Hit); Wl->ViewTook(B.Node); }
	X5Brks.Add(B); ++NX5Brk;
}

// 飛ぶ向き = 弾の当たった面の反対。いちばん新しい当たり（1.5 秒より後・この節の幅の内）が壁の前の面なら後ろへ・無ければ「相手は壁の前に居る」と見て後ろへ
float AXGearCCCombatView::X5PushOf(const AXGearCCWall* Wl, const FVector& NodeFloor) const
{
	if (!Wl || !GetWorld()) { return -1.f; }
	const float Tw = float(GetWorld()->GetTimeSeconds());
	const FVector Fw = Wl->GetActorForwardVector(), Rt = Wl->GetActorRightVector();
	FLinearColor H[4];
	XGearCCFx2::ShieldHits(Wl, H);
	float Best = -1.f, Out = -1.f;
	for (const FLinearColor& Q : H)
	{
		if (Q.A < 0.f || Tw - Q.A > 1.5f || Q.A <= Best) { continue; }
		const FVector D = FVector(Q.R, Q.G, Q.B) - NodeFloor;
		const float X = float(FVector::DotProduct(D, Fw));
		if (FMath::Abs(float(FVector::DotProduct(D, Rt))) > 180.f || FMath::Abs(X) < 5.f) { continue; }
		Best = Q.A; Out = X > 0.f ? -1.f : 1.f;
	}
	return Out;
}

void AXGearCCCombatView::TickX5()
{
	const float Tw = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;
	const int32 Lt = XGearCCCfg::LocalTeam(GetWorld());
	// 先に用意する: 技が在る試合（口 xgear.CCRi ≠ 0）の始めに、資産を読み、材と網の組を 1 つずつ、カメラの前に見えない大きさで 2.5 秒描く
	//   = 初めて使った瞬間の「読み込みの引っかかり」と「描画の準備が済むまで出ない・別の材で出る」を無くす（2026-12-23 の 1 回目の撮りで見つけた）
	if (X5WarmT < -50.f && GRiVfx != 0 && (XGearCCCfg::RiOf(GetWorld()) & 7) != 0) { X5WarmT = Tw; const double T0 = FPlatformTime::Seconds(); X5Ready(); UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 先に用意: 資産を読んだ %.0f ms ｜ 材と網の組を 2.5 秒描く"), (FPlatformTime::Seconds() - T0) * 1000.0); }
	// 🔴 RI1 段 2c: 壁（ビット 8）は今の試合の技（口 xgear.CCRi が 0 でも出る）= 壁の組だけ、技の口を待たずに先に用意する
	if (X5WarmWallT < -50.f && (GRiVfx & 8) != 0) { X5WarmWallT = Tw; const double T0 = FPlatformTime::Seconds(); X5Ready(); UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 先に用意（壁）: 資産を読んだ %.0f ms ｜ 壁の材と網の組を 2.5 秒描く"), (FPlatformTime::Seconds() - T0) * 1000.0); }
	const bool bWarmAll = Tw >= X5WarmT && Tw - X5WarmT < 2.5f, bWarmWall = Tw >= X5WarmWallT && Tw - X5WarmWallT < 2.5f;
	if (bWarmAll || bWarmWall)
	{
		struct FWp { const TCHAR* M; const TCHAR* T; int32 Sh; int32 Bit; };   // 網・材・影・組のビット（xgear.CCRiVfx と同じ）
		static const FWp Wp[] = { { TEXT("X5Film"), TEXT("X5Film_N"), 0, 1 }, { TEXT("X5Slab"), TEXT("X5Slab_N"), 1, 1 }, { TEXT("X5ChunkS"), TEXT("X5Chunk_N"), 1, 1 }, { TEXT("X5Spike"), TEXT("X5Spike_N"), 1, 1 }, { TEXT("X5Spike"), TEXT("X5SpikeO_N"), 0, 1 }, { TEXT("X5SpikeNn"), TEXT("X5ShM_N"), 9, 1 }, { TEXT("X5Shd"), TEXT("X5Shd_N"), 1, 1 }, { TEXT("X5Vap"), TEXT("X5Vap_N"), 0, 1 }, { TEXT("X5Rime_0"), TEXT("X5Rime_N"), 0, 1 }, { TEXT("X5Frst_0"), TEXT("X5Frst_N"), 0, 1 },
			{ TEXT("X5Od"), TEXT("X5Od_N"), 0, 2 }, { TEXT("X5Ell"), TEXT("X5OdGlow_N"), 0, 2 }, { TEXT("X5Quad"), TEXT("X5OdPool_N"), 0, 2 }, { TEXT("X5Frst_0"), TEXT("X5OdRim_N"), 0, 2 },
			{ TEXT("X5Jelly"), TEXT("X5JShell_N"), 0, 4 }, { TEXT("X5Jelly"), TEXT("X5Jelly_N"), 0, 4 }, { TEXT("X5Hit"), TEXT("X5JHit_N"), 0, 4 }, { TEXT("X5Ell"), TEXT("X5JGlow_N"), 0, 4 }, { TEXT("X5Ell"), TEXT("X5JBody_N"), 0, 4 }, { TEXT("X5Wake"), TEXT("X5Wake_N"), 0, 4 }, { TEXT("X5Cast"), TEXT("X5Cast_N"), 0, 4 }, { TEXT("X5Frst_0"), TEXT("X5JRim_N"), 0, 4 },
			{ TEXT("X5Wall_2"), TEXT("X5Wall_A"), 0, 8 }, { TEXT("X5Wall_2"), TEXT("X5Wall_F"), 0, 8 }, { TEXT("X5Brk_2"), TEXT("X5Brk_A"), 0, 8 }, { TEXT("X5Brk_2"), TEXT("X5Brk_F"), 0, 8 } };
		FVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;
		if (const APlayerController* PCw = GetWorld()->GetFirstPlayerController()) { PCw->GetPlayerViewPoint(Cp, Cr); }
		for (int32 k = 0; k < UE_ARRAY_COUNT(Wp); ++k)
		{
			if ((X5ReadyBits & Wp[k].Bit) == 0 || (GRiVfx & Wp[k].Bit) == 0 || !(bWarmAll || (bWarmWall && Wp[k].Bit == 8))) { continue; }
			X5Draw(VK(0xFFFF00u + uint32(k), 0xF0), Wp[k].M, Wp[k].T, FTransform(FRotator::ZeroRotator, Cp + Cr.Vector() * 700.f + FVector(0.f, 0.f, float(k) * 2.f), FVector(0.0015f)), FLinearColor(0.1f, 0.1f, 0.1f, 1.f), 0.02f, 0.f, 0.f, 0.f, Wp[k].Sh, 1.f, 0);
		}
	}
	static const TCHAR* const KWal[5] = { TEXT("X5Wall_0"), TEXT("X5Wall_1"), TEXT("X5Wall_2"), TEXT("X5Wall_3"), TEXT("X5Wall_4") };
	static const FName KHit[4] = { FName(TEXT("Hit0")), FName(TEXT("Hit1")), FName(TEXT("Hit2")), FName(TEXT("Hit3")) };
	static const TCHAR* const KBrk[5] = { TEXT("X5Brk_0"), TEXT("X5Brk_1"), TEXT("X5Brk_2"), TEXT("X5Brk_3"), TEXT("X5Brk_4") };
	for (int32 i = X5Brks.Num() - 1; i >= 0; --i)
	{
		const FX5Brk& B = X5Brks[i];
		const float A = Tw - B.T0;
		if (A < 0.f || A > KBrkSec) { X5Brks.RemoveAt(i); continue; }
		if (A < KMeltSec && (GX5Skip & 2048) == 0)   // 割れる直前の壁の見え = 0.03 秒から薄れて 0.11 秒で消える（割れの絵は 0.055 秒で現れる）
		{
			if (UMaterialInstanceDynamic* M = X5Draw(VK(0x10000u + (B.Id & 0xFFFF), 1), KWal[B.Node], B.Team == Lt ? TEXT("X5Wall_A") : TEXT("X5Wall_F"), FTransform(FRotator(0.f, B.Yaw, 0.f), B.Pos, FVector::OneVector), FLinearColor::White, 0.f, 0.f, 0.f, 0.f, 2, 1.f, -1))
			{
				M->SetScalarParameterValue(TEXT("Phase"), -1.f - B.Ph); M->SetScalarParameterValue(TEXT("Grow"), 1.f); M->SetScalarParameterValue(TEXT("Flash"), 0.f);   // −1 − 段 = 床を描かない（床は下で別に残す）
				M->SetScalarParameterValue(TEXT("EdgeL"), B.EdL); M->SetScalarParameterValue(TEXT("EdgeR"), B.EdR); M->SetScalarParameterValue(TEXT("Fade"), 1.f - FMath::SmoothStep(0.03f, KMeltSec, A));
				for (int32 k = 0; k < 4; ++k) { M->SetVectorParameterValue(KHit[k], B.Hit[k]); }
			}
		}
		if (A < KFlrSec && (GX5Skip & 2048) == 0)   // 床の光と映り込みだけ（段 3）= 破片が落ち切るまで残し、加速して消す
		{
			if (UMaterialInstanceDynamic* M = X5Draw(VK(0x10000u + (B.Id & 0xFFFF), 2), KWal[B.Node], B.Team == Lt ? TEXT("X5Wall_A") : TEXT("X5Wall_F"), FTransform(FRotator(0.f, B.Yaw, 0.f), B.Pos, FVector::OneVector), FLinearColor::White, 0.f, 0.f, 0.f, 0.f, 0, 1.f, -2))
			{
				M->SetScalarParameterValue(TEXT("Phase"), 3.f); M->SetScalarParameterValue(TEXT("Grow"), 1.f); M->SetScalarParameterValue(TEXT("Flash"), 0.f);
				M->SetScalarParameterValue(TEXT("EdgeL"), B.EdL); M->SetScalarParameterValue(TEXT("EdgeR"), B.EdR); M->SetScalarParameterValue(TEXT("Fade"), 1.f - FMath::Square(A / KFlrSec));
			}
		}
		if ((GX5Skip & 2048) == 0) { X5Draw(VK(0x10000u + (B.Id & 0xFFFF), 0), KBrk[B.Node], B.Team == Lt ? TEXT("X5Brk_A") : TEXT("X5Brk_F"), FTransform(FRotator(0.f, B.Yaw, 0.f), B.Pos, FVector::OneVector), FLinearColor::White, A, B.Gen, B.Push, 0.f, 2 | ((GX5Sh & 4) ? 1 : 0), 4.0f, 0); }
	}
	if (NX5Draw > 0 && (Tw - X5LogT >= 10.f || Tw < X5LogT))
	{
		X5LogT = Tw;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X5] 磨き込みの見え（口 %d・読めた組 %d）: 描いた %d・今の部品 %d / 器 %d・器が足りない %d ｜ 壁の割れ %d（今 %d）｜ 描いた回り: 冷気 %d・弾の跡 %d・出る瞬間 %d・溜め %d ｜ 機体の霜 %d（噛む光 自機 %d・相手 %d） ｜ 杭の穴の敵: 渡した %d・見通しが無くて渡さない %d・見通しが無いのに渡した（0 が要る） %d"), GRiVfx, X5ReadyBits, NX5Draw, X5Insts.Num(), X5Pool.Num(), NX5Full, NX5Brk, X5Brks.Num(), NX5Lay[0], NX5Lay[1], NX5Lay[2], NX5Lay[3], NX5Rime[0], NGapBite, NX5Rime[1], NX5Hole[0], NX5Hole[1], NX5Hole[2]);
		if (GX5Lite != 0 || GX5LiteFarN + GX5LiteNearN > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-X5-LITE] 軽い床（口 %d）: 遠い場として描いた回り %d・いちばん近い場として描いた回り %d・近い ⇄ 遠い の入れ替わり %d 回"), GX5Lite, GX5LiteFarN, GX5LiteNearN, GX5LiteSwapN); }
	}
}
