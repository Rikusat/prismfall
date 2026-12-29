// XGearCCCombatView10 — VFX の本作成・1 回目（X6・Rb 2026-12-28・docs/96 §6.22〜§6.25・docs/78 §5z-80・合格の基準 = tools/look/beta/ri1/STATE_vfx_r1.md）
//   描き方だけを新しくした 3 つ: A 防御崩し（構え → 破甲）/ B ゲートインパクトの衝撃と制圧 2 倍 / C 加速パネル（味方・敵）と加速の尾
//   網と絵と材 = 工程 34（tools/ue/34_build_cc_vfx6.py ← tools/vfx/x6_build.py・x6_shaders.py）。前の見え（X2・X5）の網・材・器には触らない。
//   🔴 見えだけ: 規則・当たり・配る情報・bot・音に触らない。時刻と範囲は規則の数（Skill::BreakBuffSec・BreakSec・ImpactRM・ImpactFxSec・ImpactCapSec・Tune::PanelArmSec）を読むだけ。
//   🔴 戻す口 = xgear.CCFxR1（1 = 新しい見え = 既定 / 0 = 前の回〔外しの回〕の見え）。資産が足りない組は、その組だけ前の見えで描く（X6Ready）。
//   🔴 N-10（分身と透明の見分けが漏れない）:
//      ① 敵に付く物は見通しの門（TickGap の Seen）を通った時だけ描く ② 始まりの時刻と割れ目の真ん中は、同じチーム・同じ役・同じ名札の機体どうしで同じ（X6First・X6Center）
//      ③ 旗は透明の間も進める（描くのは見えている時だけ）= 透明が解けた本物だけが 0 から始まり直さない ④ 当たった所 = 見通しの門を通って見えた弾だけ（X6HitNote）
#include "XGearCCCombatView.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "XGearCCFx2.h"
#include "XGearCCProbe.h"   // 旗 XGEAR_WITH_PROBE（配る版 = 0）
#include "XGearCCTuning.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

namespace
{
#if XGEAR_WITH_PROBE
	int32 GFxR1 = 1;
	FAutoConsoleVariableRef CVarFxR1(TEXT("xgear.CCFxR1"), GFxR1,
		TEXT("CC VFX の本作成・1 回目（Rb 2026-12-28・docs/96 §6.24）: 防御崩し（構えと破甲）・ゲートインパクトと制圧 2 倍・加速パネルと加速の尾。1 = 新しい見え（既定）/ 0 = 前の回（外しの回）の見え。規則・当たり・範囲・長さ・音は変わらない"), ECVF_Default);
	int32 GX6Skip = 0;
	FAutoConsoleVariableRef CVarX6Skip(TEXT("xgear.CCFxR1Skip"), GX6Skip,
		TEXT("CC VFX の本作成・1 回目（開発の版だけ・重さと画素の切り分け用）: 描かない層のビット。1 構えの弧 / 2 構えの床の光 / 4 構えの船体の照り返し / 8 砲口のレンズ / 16 破甲の割れ目 / 32 破甲の当たり / 64 破甲の床の光 / 128 衝撃の壁 / 256 衝撃の床 / 512 衝撃のほこり / 1024 制圧の弧 / 2048 制圧の床 / 4096 パネルの装置 / 8192 パネルの床の光 / 16384 パネルの膜と柱 / 32768 加速の尾 / 65536 灯 / 131072 初めて見た機体の写し（陰性対照） / 262144 = 描く層は減らさず、影分身の尾が元の速さを読む時の見通しの門を外す（陰性対照） / 1048576 = 描く層は減らさず、衝撃の床の当てはめを記録する / 2097152 = 噴きの口の場所の記録 / 4194304 = 自分でない機体の加速の尾の数の記録"), ECVF_Cheat);
#else
	const int32 GFxR1 = 1, GX6Skip = 0;   // [配る版で閉じた口] xgear.CCFxR1
#endif
	enum EX6Lay { LArc = 0, LArcFl, LRim, LLens, LCrack, LHit, LPool, LWall, LWFl, LDust, LCap, LCapFl, LPad, LPadFl, LPadFx, LTail, LLamp, LFirst };
	float E3(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }
	uint64 K6(uint32 Obj, uint32 Layer, uint32 Kind = 0x5A) { return (uint64(Kind) << 56) | (uint64(Obj & 0xFFFFFF) << 8) | uint64(Layer & 0xFF); }   // X6 の器の鍵（0x5A 機体・0x5B パネル・0x5C 衝撃・0x5D 先に用意）
	const FLinearColor Vio6(0.42f, 0.16f, 1.f, 1.f);   // 防御崩しの紫（前の見えと同じ色）
	const FLinearColor Warm6(1.f, 0.74f, 0.44f, 1.f);   // 🔴 加速パネルと加速の尾 = 温かい白 1 つ（Rb 2026-12-28 23:27「外縁などへのチーム色の付与は不要」= だれの物でも・だれが見ても同じ。tools/vfx/x6_look.py の WARM と同じ数）
	const float KRelSec = 0.16f;    // 構えが撃って解けた時の、ほどけて消える長さ 秒
	const float KCloseSec = 0.45f;  // 割れ目が閉じる長さ 秒（破甲の 4 秒の終わりの内側 = 見えている長さは規則のまま）
	const float KTailJump = 9000.f;   // この速さ（cm/秒）を越えた動き = 置き直し・瞬間移動 = 尾を曲げない（跳ぶ前の居場所も使わない）
	const float KTailOut = 0.26f;   // 加速が終わった後の、尾が細って消える長さ 秒
	const float KReSec = 0.50f;     // 構えの弾の当たりの小さい山の長さ 秒
	const float KGateSec = 1.25f;   // 衝撃の余韻まで 秒（壁は規則の見えの長さ 0.45 秒。床の光とほこりは前の見えの粒と同じ 約 1.1 秒）
	const float KPadOut = 0.32f;    // 区画の列から消えたパネル（4 枚目で押し出された・掃除）が畳まれる長さ 秒
	float Far6(const FVector& Cam, const FVector& P, float MaxK = 2.4f) { return FMath::Clamp(float(FVector::Dist(Cam, P)) / 800.f, 1.f, MaxK); }   // 遠いほど大きく（前の見えと同じ決まり）
}

bool AXGearCCCombatView::X6On(int32 Bit) { return GFxR1 != 0 && XGearCCFx2::Plain(GetWorld()) && (X6Ready() & Bit) != 0; }

// 組ごとに「資産が全部読めたか」（使う時に初めて読む）。1 防御崩し / 2 衝撃と制圧 2 倍 / 4 パネルと尾
int32 AXGearCCCombatView::X6Ready()
{
	if (X6ReadyBits < 0)
	{
		X6ReadyBits = 0;
		auto All = [&](std::initializer_list<const TCHAR*> Ms, std::initializer_list<const TCHAR*> Mt) { bool b = true; for (const TCHAR* N : Ms) { b = (X2LoadMesh(N) != nullptr) && b; } for (const TCHAR* N : Mt) { b = (X2LoadMat(N) != nullptr) && b; } return b; };
		if (All({ TEXT("X6Arc"), TEXT("X6Lens"), TEXT("X6Hit"), TEXT("X5Quad"), TEXT("X6Hull_0"), TEXT("X6Hull_1"), TEXT("X6Hull_2"), TEXT("X6Hull_3"), TEXT("X6Hull_4") },
		        { TEXT("X6Arc_N"), TEXT("X6ArcFloor_N"), TEXT("X6ArcRim_N"), TEXT("X6Lens_N"), TEXT("X6Crack_N"), TEXT("X6Hit_N"), TEXT("X6Pool_N") })) { X6ReadyBits |= 1; }
		if (All({ TEXT("X6Ring"), TEXT("X6Dust"), TEXT("X6Cap"), TEXT("X5Quad"), TEXT("X6Hull_0") }, { TEXT("X6Wall_N"), TEXT("X6WFloor_N"), TEXT("X6Dust_N"), TEXT("X6Cap_N"), TEXT("X6CapFloor_N"), TEXT("X6ArcRim_N") })) { X6ReadyBits |= 2; }
		if (All({ TEXT("X6Pad"), TEXT("X6PadFx"), TEXT("X6Tail"), TEXT("X5Quad") }, { TEXT("X6Pad_N"), TEXT("X6PadFx_N"), TEXT("X6PadFloor_N"), TEXT("X6Tail_N"), TEXT("X6TailFloor_N") })) { X6ReadyBits |= 4; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 本作成 1 回目の資産（1 防御崩し / 2 衝撃と制圧 2 倍 / 4 パネルと尾）: 読めた組 %d / 7%s ｜ 口 xgear.CCFxR1 %d"), X6ReadyBits, X6ReadyBits == 7 ? TEXT("") : TEXT(" 🔴 足りない組は前の見えで描く（content の工程 34）"), GFxR1);
	}
	return X6ReadyBits;
}

// 1 つ描く（その フレームに置いた物だけ見える）。Bs = 境界の倍率（材が網を動かす物）。戻り = 材の口（足りない数は呼ぶ側が足す）
UMaterialInstanceDynamic* AXGearCCCombatView::X6Draw(int32 Lay, uint64 Key, const TCHAR* MeshN, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, float Bs, int32 SortPri)
{
	if (((GX6Skip >> Lay) & 1) != 0) { return nullptr; }
	UStaticMesh* Sm = X2LoadMesh(MeshN);
	UMaterialInterface* Mat = X2LoadMat(MatN);
	if (!Sm || !Mat) { return nullptr; }
	FX2Inst* I = X6Insts.Find(Key);
	if (!I)
	{
		int32 Ci = -1;
		for (int32 i = 0; i < X6Pool.Num(); ++i) { if (X6Pool[i] && !X6Pool[i]->IsVisible() && X6Pool[i]->GetStaticMesh() == Sm && X6PoolMat.IsValidIndex(i) && X6PoolMat[i] == Mat) { Ci = i; break; } }   // 同じ網と材の空きを先に = 描画の状態の作り直しを減らす
		UStaticMeshComponent* Cn = (Ci >= 0) ? X6Pool[Ci].Get() : TakeComp(X6Pool, Ci, 192);   // 192 = 全員と分身の 破甲 + 制圧 2 倍 + パネル 6 枚 + 尾 が重なっても足りる数（足りないと後から来た機体の印だけ欠ける = N-10）。要る時に 1 つずつ作る
		if (!Cn || Ci < 0) { ++NX6Full; return nullptr; }
		while (X6PoolMids.Num() <= Ci) { X6PoolMids.Add(nullptr); X6PoolMat.Add(nullptr); }
		Cn->SetAffectDistanceFieldLighting(false);
		Cn->SetAffectDynamicIndirectLighting(false);
		Cn->SetVisibility(true);
		I = &X6Insts.Add(Key);
		I->Comp = Ci;
	}
	UStaticMeshComponent* C = X6Pool[I->Comp];
	if (!C) { return nullptr; }
	if (C->GetStaticMesh() != Sm) { C->SetStaticMesh(Sm); }
	if (!X6PoolMids[I->Comp] || X6PoolMat[I->Comp] != Mat)
	{
		X6PoolMids[I->Comp] = UMaterialInstanceDynamic::Create(Mat, this);
		X6PoolMat[I->Comp] = Mat;
		C->SetMaterial(0, X6PoolMids[I->Comp]);
	}
	if (!FMath::IsNearlyEqual(C->BoundsScale, Bs)) { C->SetBoundsScale(Bs); }
	if (C->TranslucencySortPriority != SortPri) { C->SetTranslucentSortPriority(SortPri); }
	if (!C->GetComponentTransform().Equals(T, 1.e-3f)) { C->SetWorldTransform(T); }
	I->Frame = X6Frame;
	UMaterialInstanceDynamic* M = X6PoolMids[I->Comp];
	if (M)
	{
		static const FName NCol(TEXT("Col")), N0(TEXT("P0")), N1(TEXT("P1")), N2(TEXT("P2")), N3(TEXT("P3"));
		M->SetVectorParameterValue(NCol, Col);
		M->SetScalarParameterValue(N0, P0); M->SetScalarParameterValue(N1, P1); M->SetScalarParameterValue(N2, P2); M->SetScalarParameterValue(N3, P3);
	}
	++NX6Draw;
	if (Lay >= 0 && Lay < UE_ARRAY_COUNT(NX6Lay)) { ++NX6Lay[Lay]; }
	return M;
}

// このコマに置かれなかった物を隠す（後で置く物が済んだ所 = X6Late の終わりと、次のコマの頭 = X6End）
void AXGearCCCombatView::X6Hide()
{
	for (auto It = X6Insts.CreateIterator(); It; ++It)
	{
		if (It.Value().Frame == X6Frame) { continue; }
		if (X6Pool.IsValidIndex(It.Value().Comp) && X6Pool[It.Value().Comp]) { X6Pool[It.Value().Comp]->SetVisibility(false); }
		It.RemoveCurrent();
	}
	for (FX5Lamp& Lp : X6Lamps)
	{
		if (Lp.Key == 0 || Lp.Frame == X6Frame) { continue; }
		if (UPointLightComponent* L = Lp.L.Get()) { L->SetVisibility(false); }
		Lp.Key = 0;
	}
}

// 前のフレームに置かれなかった物を隠して、次のコマへ（X5End と同じ時に呼ぶ）
void AXGearCCCombatView::X6End()
{
	if (((GX6Skip >> 21) & 1) != 0)   // 計器: 前のコマの描きが終わった後（このコマの刻みの前）の胴の場所
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		if (const AXGearCCPawn* P = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr) { if (P->Body && (P->StatusBits & 32) != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 描いた後 コマ %llu ｜ 箱 X %.1f ｜ 胴 %.1f Z %.1f"), uint64(GFrameCounter), P->GetActorLocation().X, P->Body->GetComponentLocation().X, P->Body->GetComponentLocation().Z); } }
	}
	X6Hide();
	++X6Frame;
}

// 影なしの点の灯（同時に 4 つまで）= 技の光が、まわりの床・船体・壁を本当に照らす。強さは今の太陽に合わせる（昼 1 / 夜 約 0.2 = X5Lamp と同じ決まり）
// 推進口（機体の真ん中から 前 + ・横 ・上 cm ・半径 ・左右の開き ・船体の原点の高さ。役ごと = 船体の網を真後ろから描いて測った。下見 tools/vfx/x6_look.py の NOZ・BZ と同じ数）
struct FNoz6 { float X, Y, Z, R, Sep, Bz; };
static const FNoz6 KNoz6[5] = { { -76.f, 2.5f, -2.5f, 12.5f, 0.f, -34.f }, { -62.f, 0.f, -6.f, 9.5f, 31.f, -23.f }, { -36.f, 0.f, 5.f, 12.f, 0.f, -23.f }, { -12.f, 0.f, 27.f, 12.f, 0.f, -23.f }, { -104.f, 0.f, 22.f, 9.5f, 16.5f, -23.f } };

void AXGearCCCombatView::X6Lamp(uint64 Key, const FVector& Pos, const FLinearColor& Col, float Cd, float RadiusCm, float Spec)
{
	UWorld* W = GetWorld();
	if (((GX6Skip >> LLamp) & 1) != 0 || !W || Cd <= 0.05f || Key == 0) { return; }
	const float Tw = float(W->GetTimeSeconds());
	if (Tw - X6LampT >= 0.5f || Tw < X6LampT)
	{
		X6LampT = Tw;
		float Lux = -1.f;
		for (TActorIterator<ADirectionalLight> It(W); It; ++It) { if (const ULightComponent* D = It->GetLightComponent()) { if (D->IsVisible()) { Lux = FMath::Max(Lux, D->Intensity); } } }
		X6LampK = (Lux < 0.f) ? 1.f : FMath::Clamp(FMath::Sqrt(Lux / 40.f), 0.10f, 1.25f);
	}
	FX5Lamp* S = nullptr;
	for (FX5Lamp& Lp : X6Lamps) { if (Lp.Key == Key && Lp.L.IsValid()) { S = &Lp; break; } }
	if (!S) { for (FX5Lamp& Lp : X6Lamps) { if (Lp.Key == 0 && Lp.L.IsValid()) { S = &Lp; break; } } }
	if (!S)
	{
		if (X6Lamps.Num() >= 4) { ++NX6Lamp[1]; return; }
		UPointLightComponent* Ln = NewObject<UPointLightComponent>(this);
		Ln->SetupAttachment(GetRootComponent());
		Ln->SetUsingAbsoluteLocation(true);
		Ln->SetMobility(EComponentMobility::Movable);
		Ln->SetCastShadows(false);
		Ln->SetIntensityUnits(ELightUnits::Candelas);
		Ln->bUseInverseSquaredFalloff = true;
		Ln->SetSourceRadius(24.f);
		Ln->SetVisibility(false);
		Ln->RegisterComponent();
		FX5Lamp Nl; Nl.L = Ln;
		S = &X6Lamps[X6Lamps.Add(Nl)];
	}
	UPointLightComponent* L = S->L.Get();
	if (!L) { return; }
	L->SetWorldLocation(Pos);
	if (S->Key != Key) { L->SetLightColor(Col); L->SetSpecularScale(Spec); }   // Spec 0 = つやのあるガラスに灯の玉（縦長の白い錠剤）を映さない
	if (S->Key != Key || !FMath::IsNearlyEqual(S->Rad, RadiusCm, 1.f)) { L->SetAttenuationRadius(RadiusCm); S->Rad = RadiusCm; }
	L->SetIntensity(Cd * X6LampK);
	L->SetVisibility(true);
	S->Key = Key; S->Frame = X6Frame;
	++NX6Lamp[0];
}

// 今 描かれている船体の番号（0〜4・網の名前で見る = 役と船体がそろわない時〔試しの口で役だけ替えた時〕も、推進口や膜が船体に合う）。知らない船体 = -1
static int32 X6HullIdx(const AXGearCCPawn* P)
{
	static const FName KHull[5] = { FName(TEXT("CC_ASSAULT_01_ai")), FName(TEXT("CC_DEFENDER_01_ai")), FName(TEXT("CC_SUPPORT_01_ai")), FName(TEXT("CC_OPERATOR_01_ai")), FName(TEXT("CC_JAMMER_01_ai")) };
	if (!P || !P->Body || !P->Body->GetStaticMesh()) { return -1; }
	const FName Hn = P->Body->GetStaticMesh()->GetFName();
	for (int32 k = 0; k < 5; ++k) { if (KHull[k] == Hn) { return k; } }
	return -1;
}
static const FNoz6& X6Noz(const AXGearCCPawn* P) { const int32 k = X6HullIdx(P); return KNoz6[k >= 0 ? k : FMath::Clamp(P->RoleIdx, 0, 4)]; }

// 船体の形の膜（役ごと・X6Hull_0〜4 = 船体の元の網から作った）に材を載せる。面から少し離すのは材の側
UMaterialInstanceDynamic* AXGearCCCombatView::X6Film(int32 Lay, const AXGearCCPawn* P, uint32 KeyLay, const TCHAR* MatN, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 SortPri)
{
	static const TCHAR* const KFilm[5] = { TEXT("X6Hull_0"), TEXT("X6Hull_1"), TEXT("X6Hull_2"), TEXT("X6Hull_3"), TEXT("X6Hull_4") };
	const int32 k = X6HullIdx(P);
	return k >= 0 ? X6Draw(Lay, K6(P->GetUniqueID(), KeyLay), KFilm[k], MatN, P->Body->GetComponentTransform(), Col, P0, P1, P2, P3, 1.1f, SortPri) : nullptr;   // 知らない船体（仮の箱）= 描かない
}

// 見えた弾が機体に当たった所（見せ弾 = XGearCCCombatView.cpp の bShow の中 = 倒れ・透明・見通しの門を通った時だけ呼ばれる）。破甲の割れ目は、ここから広がる
bool AXGearCCCombatView::X6HitNote(const AXGearCCPawn* P, const FVector& HitW, const AXGearCCPawn* Shooter)
{
	FGapPawn* G = P ? GapP.Find(P) : nullptr;
	if (!G || !GetWorld() || !P->Body) { return false; }
	const float Tw = float(GetWorld()->GetTimeSeconds());
	G->X6.LastW = HitW - P->GetActorLocation();
	G->X6.LastYaw = float(P->GetActorRotation().Yaw);
	G->X6.LastT = Tw;
	// 構えている機体の弾 = 規則は、当たるたびに破甲を 4 秒へ戻す（XGearCCCombat.cpp）。旗 16 は全員に配られる物・この道は当たった機体の門の内側だけ = 新しく教える事は無い（同じコマに割れ目が出る）
	const bool bBrk = X6On(1) && Shooter && !Shooter->bDead && (Shooter->StatusBits & 16) != 0;
	if (bBrk)
	{
		G->X6.BkRe = Tw;
		if (FGapPawn* Gs = GapP.Find(Shooter)) { Gs->X6.StHot = Tw; }
		// 当たった所の小さい山（旗が届く前の 1 発目・割れ目が開いた後の当て直し）。当たりの箱の角は船体の外の空中 = 船体の箱の 80 % の楕円の内へ寄せる
		const FVector Ex6 = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(134.f, 85.f, 36.f);
		const FQuat Yq = FRotator(0.f, P->GetActorRotation().Yaw, 0.f).Quaternion();
		FVector Lw = Yq.UnrotateVector(HitW - P->GetActorLocation());
		const float Kn = FMath::Sqrt(FMath::Square(float(Lw.X / Ex6.X)) + FMath::Square(float(Lw.Y / Ex6.Y)));
		if (Kn > 0.80f) { Lw.X *= 0.80f / Kn; Lw.Y *= 0.80f / Kn; }
		const FTransform Bt = P->Body->GetComponentTransform();
		G->X6.ReI ^= 1;
		G->X6.ReL[G->X6.ReI] = Bt.InverseTransformPositionNoScale(P->GetActorLocation() + X5VisOff(P) + Yq.RotateVector(Lw));
		G->X6.ReN[G->X6.ReI] = Bt.InverseTransformVectorNoScale(Yq.RotateVector((FVector(Lw.X, Lw.Y, 0.f).GetSafeNormal() + FVector(0.0, 0.0, 0.45)).GetSafeNormal()));
		G->X6.ReAt[G->X6.ReI] = Tw;
	}
	return bBrk;
}

// 割れ目の真ん中を決める（船体の絵の部品の軸・cm）。🔴 本物と分身で同じ所にする = 同じ名札の組の中で、いちばん新しい「見えた当たり」（0.6 秒の内）か、先に決めた仲間の値を使う。無ければ名札で決まる所（撃った側の向きを教えない）
void AXGearCCCombatView::X6Center(const AXGearCCPawn* P, FX6Pawn& X, float Tw, const FVector& Ext)
{
	FVector D(1.f, 0.35f, 0.f); float Hz = 14.f, NewT = -99.f; const FX6Pawn* Same = nullptr;
	for (const TPair<TWeakObjectPtr<const AXGearCCPawn>, FGapPawn>& It : GapP)
	{
		const AXGearCCPawn* C = It.Key.Get();
		if (!C || !It.Value.bInit || C->Team != P->Team || C->RoleIdx != P->RoleIdx || C->NameTag != P->NameTag) { continue; }
		const FX6Pawn& Y = It.Value.X6;
		if (C != P && Y.bBk && Tw - Y.BkAt < 0.6f && (!Same || Y.bCtr)) { Same = &Y; }
		if (Y.LastT > NewT && Tw - Y.LastT < 0.6f) { NewT = Y.LastT; D = FRotator(0.f, -Y.LastYaw, 0.f).RotateVector(Y.LastW); Hz = FMath::Clamp(float(Y.LastW.Z), 2.f, 26.f); }
	}
	if (Same && (Same->bCtr || NewT < 0.f)) { X.HitL = Same->HitL; X.HitN = Same->HitN; X.Seed = Same->Seed; X.bCtr = Same->bCtr; return; }
	const uint32 Hh = GetTypeHash(P->NameTag);
	if (NewT < 0.f) { const float A = 0.45f * (float(Hh % 1000u) / 500.f - 1.f); D = FVector(FMath::Cos(A), FMath::Sin(A), 0.f); }
	D.Z = 0.f; if (!D.Normalize()) { D = FVector(1.f, 0.f, 0.f); }
	// 船体の箱の 62 % の楕円の上の点（下見 x6_look.py の crack と同じ式）。面の向き = その向き + 上へ少し
	const float Ea = float(Ext.X) * 0.62f, Eb = float(Ext.Y) * 0.62f;
	const float Kr = 1.f / FMath::Sqrt(FMath::Square(float(D.X) / Ea) + FMath::Square(float(D.Y) / Eb) + 1.e-9f);
	const FVector Lp(D.X * Kr, D.Y * Kr, Hz);                                // 機体の軸（前 = +X）
	const FQuat Yq = FRotator(0.f, P->GetActorRotation().Yaw, 0.f).Quaternion();
	const FTransform Bt = P->Body->GetComponentTransform();
	X.HitL = Bt.InverseTransformPositionNoScale(P->GetActorLocation() + X5VisOff(P) + Yq.RotateVector(Lp));
	X.HitN = Bt.InverseTransformVectorNoScale(Yq.RotateVector(FVector(D.X, D.Y, 0.45f).GetSafeNormal()));
	X.Seed = (0.16f + 0.18f * float((Hh / 7u) % 100u) * 0.01f) * ((Hh & 1u) ? 1.f : -1.f);   // 太い裂け目 1 本が、翼から翼へ少し傾いて走る向き（±9〜19 度・名札で決まる = 本物と分身で同じ）
	X.bCtr = NewT >= 0.f;   // 見えた当たりから決めた（真でない間は、始めの 0.12 秒だけ決め直す = 弾の絵が当たるより先に旗が届いた時）
	if (X.bCtr) { ++NX6Ctr[0]; } else if (Tw - X.BkAt < 0.001f) { ++NX6Ctr[1]; }
}

// 加速中か: 自分の機体 = 手元の先読み（加速の残り = 踏んだ刻みから）／ ほかの機体 = 配られた旗 32 だけ（分身かどうか・運動の中身は読まない）。🔴 網の監査（net_audit_vfxr1_panel.md §6）: 自分の旗は往復の遅れだけ後に届く
static bool X6Boost(const AXGearCCPawn* P, bool bOwn)
{
	if (!P || P->bDead) { return false; }
	return (bOwn && P->Move) ? P->Move->PanT > 0.f : (P->StatusBits & 32) != 0;
}
// 初めて見た機体（影分身が出た・途中から入った）: 同じ名札の本物（か先に写した分身）の始まりの時刻・真ん中を丸ごと写す。居なければ「もう始まっている」姿から（0 から始まり直さない）
void AXGearCCCombatView::X6First(const AXGearCCPawn* P, FX6Pawn& X, const FX6Pawn* Src, float Tw)
{
	if (!P || ((GX6Skip >> LFirst) & 1) != 0) { return; }
	if (Src) { X = *Src; X.LastT = -9.f; X.bFz = false; X.FzFr = 0; X.BornVel = FVector::ZeroVector; X.BornT = -9.f; X.BornSrc.Reset(); ++NX6Ctr[2]; return; }   // 足元の床は自分の所で測り直す。元の速さは呼び手（GapFirst）が入れる
	const uint16 S6 = P->bDead ? uint16(0) : P->StatusBits;
	if (S6 & 16) { X.bSt = true; X.StAt = Tw - 1.f; }
	if (S6 & 32) { X.bBo = true; X.BoAt = Tw - 1.f; }
	if (S6 & 8) { X.bBk = true; X.BkAt = Tw - 1.f; X6Center(P, X, Tw, P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(134.f, 85.f, 36.f)); }
}

bool AXGearCCCombatView::X6BornCopy() { return ((GX6Skip >> LFirst) & 1) == 0; }

// 足元の床の高さと傾き（1 フレームに 1 回だけ測る。構え・破甲・加速・制圧 2 倍が同じ値を使う）
void AXGearCCCombatView::X6Floor(FX6Pawn& X, const FVector& Vp, float HalfZ, float Dt)
{
	if (X.FzFr == GFrameCounter) { return; }
	const bool bNew = !X.bFz || X.FzFr + 3 < GFrameCounter;                                                  // しばらく測っていない = なめらかにつながない
	X.FzFr = GFrameCounter;
	FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FHitResult H;
	const bool bHit = GetWorld()->LineTraceSingleByObjectType(H, Vp + FVector(0.f, 0.f, 60.f), Vp - FVector(0.f, 0.f, 420.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCX6Floor), false));
	const float Fz = bHit ? float(H.ImpactPoint.Z) : float(Vp.Z) - HalfZ - 20.f;                             // 床から 3.5 m より高い所を飛んでいる = 機体のすぐ下に付ける
	const FVector Fn = (bHit && H.ImpactNormal.Z > 0.5f) ? FVector(H.ImpactNormal) : FVector::UpVector;
	if (bNew || FMath::Abs(Fz - X.Fz) > 90.f) { X.Fz = Fz; X.Fn = Fn; }
	else { const float A = 1.f - FMath::Exp(-Dt * 26.f); X.Fz = FMath::Lerp(X.Fz, Fz, A); X.Fn = FMath::Lerp(X.Fn, Fn, A).GetSafeNormal(); }
	X.bFz = true;
}

// ════ 機体ごと（TickGap の機体の回りから、毎フレーム）: A 構え → 破甲 ／ C 加速の尾 ════
void AXGearCCCombatView::X6PawnTick(const AXGearCCPawn* P, FGapPawn& G, bool bVis, bool bOwn, float Tw, const FVector& CamP, const FRotator& CamR, int32 LocalTeam)
{
	if (!P || !P->Body) { return; }
	using namespace XGearCC;
	FX6Pawn& X = G.X6;
	const uint16 S6 = P->bDead ? uint16(0) : P->StatusBits;   // 🔴 透明の間も旗のまま進める（描くのは bVis の時だけ）
	const FVector Ext = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(134.f, 85.f, 36.f);
	const bool bSt = (S6 & 16) != 0, bBk = (S6 & 8) != 0, bBo = X6Boost(P, bOwn);
	if (bSt && !X.bSt) { X.bSt = true; X.StAt = X.StRe = Tw; X.StSh = 0.f; }
	else if (!bSt && X.bSt) { X.bSt = false; X.StEnd = Tw; }
	if (bBk && !X.bBk) { X.bBk = true; X.BkAt = Tw; X.BkCl = -9.f; X.bCtr = false; X6Center(P, X, Tw, Ext); }
	else if (bBk && !X.bCtr && Tw - X.BkAt < 0.12f) { X6Center(P, X, Tw, Ext); }
	else if (!bBk && X.bBk) { X.bBk = false; X.BkEnd = Tw; }
	if (bBo && !X.bBo) { X.bBo = true; X.BoAt = Tw; X.BoLen = 0.f; X.BoBend = 0.f; X.BoDist = 0.f; X.BoYaw = (G.Vel.IsNearlyZero() || G.Vel.SizeSquared2D() > FMath::Square(KTailJump)) ? float(P->GetActorRotation().Yaw) : float(G.Vel.Rotation().Yaw); }
	else if (!bBo && X.bBo) { X.bBo = false; X.BoEnd = Tw; }
	// 構えの間にもう 1 つ買った（規則 = 残りを 6 秒に戻す）= 弧を開いた姿に戻す。自分 = 持ち主だけに届く「使った回数」が進んだ所で ／ ほかの機体 = 旗だけなので、6 秒を過ぎても旗が在る所で（それまでは縮んだ姿で残す = 効いているのに消えない）
	if (bOwn)
	{
		constexpr uint8 KBrkUse = 4;   // 品の番号 3（防御崩し・番号は変えない決まり = XGearCCTuning.h の品の表）+ 1
		const uint8 Us = P->NetSkill.RdmUseSeq;
		if (X.bSeq && Us != X.UseSeq && P->NetSkill.RdmUseItem == KBrkUse && X.bSt) { X.StRe = Tw; }
		X.UseSeq = Us; X.bSeq = true;
	}
	if (X.bSt && Tw - X.StRe > Skill::BreakBuffSec + 0.25f) { X.StRe = Tw; }
	if (X.bSt || Tw - X.StEnd < KRelSec)
	{
		// 最後の 1 秒で縮む（合図は前のまま）。縮みかけに買い足した = なめらかに開き直す
		const float ShT = FMath::Min(FMath::Clamp((X.bSt ? Tw : X.StEnd) - X.StRe - (Skill::BreakBuffSec - 1.f), 0.f, 1.f), bOwn ? 1.f : 0.84f);
		X.StSh = (ShT >= X.StSh) ? ShT : FMath::Max(ShT, X.StSh - FMath::Clamp(float(GetWorld()->GetDeltaSeconds()), 0.f, 0.1f) * 5.f);
	}
	const float StAgo = X.bSt ? 0.f : Tw - X.StEnd, BkAgo = X.bBk ? 0.f : Tw - X.BkEnd, BoAgo = X.bBo ? 0.f : Tw - X.BoEnd;
	const bool bDrSt = (X.bSt || (StAgo >= 0.f && StAgo < KRelSec)) && X6On(1);
	const bool bDrBk = (X.bBk || (BkAgo >= 0.f && BkAgo < 0.12f)) && X6On(1);
	const bool bDrBo = (X.bBo || (BoAgo >= 0.f && BoAgo < KTailOut)) && X6On(4);
	const bool bDrRe = FMath::Max(X.ReAt[0], X.ReAt[1]) > Tw - KReSec && X6On(1);
	if (bDrBk)
	{
		// 割れ目の閉じ具合（見えない間も進める）。残り = 自分は配られた終わりの時刻（持ち主だけに届く）／ ほかの機体は旗だけ → 始まりか、見えた当て直しから 4 秒と見込む。見込みを 0.30 秒 過ぎても旗が在る = 見えない所で当て直された → 旗が落ちるまで開いたまま
		float Rem = FMath::Max(X.BkAt, X.BkRe) + Skill::BreakSec - Tw;
		if (bOwn && P->NetSkill.BreakUntil > 0.f) { if (const AXGearCCGameState* Gs = AXGearCCGameState::Get(GetWorld())) { Rem = P->NetSkill.BreakUntil - Gs->Now(); } }
		const float Dc = FMath::Clamp(float(GetWorld()->GetDeltaSeconds()), 0.f, 0.1f);
		if (X.bBk && Rem < -0.30f) { if (Rem + Dc >= -0.30f) { ++NX6Ctr[4]; } Rem = Skill::BreakSec; }
		// 🔴 計器は嘘をつかない（網の監査 net_audit_vfxr1_look2.md 気づき 1）: ほかの機体は、旗が在る間は 0.80 で止める = 見えない所で当て直された破甲を「終わった」と見せない。旗が落ちた所で閉じ切る
		const float Tg = X.bBk ? FMath::Min((KCloseSec - Rem) / KCloseSec, bOwn ? 1.f : 0.80f) : 1.f;
		if (Tg >= X.BkCl) { X.BkCl = X.bBk ? Tg : FMath::Min(1.f, FMath::Max(X.BkCl, 0.f) + Dc / 0.10f); }   // 旗が先に落ちた = 0.10 秒で閉じ切る
		else { X.BkCl = FMath::Max(Tg, X.BkCl - Dc * 6.f); }                                               // 閉じかけに当て直された = なめらかに開く
	}
	if (!bVis || !(bDrSt || bDrBk || bDrBo || bDrRe)) { X.bFz = false; return; }

	// 足元の床（毎フレーム測る = TickGap の 0.15 秒ごとの値では、坂を走る時に印が段になって跳ぶ）
	const FVector Vp = P->GetActorLocation() + X5VisOff(P);
	const float Dt = FMath::Clamp(float(GetWorld()->GetDeltaSeconds()), 0.f, 0.1f);
	X6Floor(X, Vp, float(Ext.Z), Dt);
	const FQuat Tilt = FQuat::FindBetweenNormals(FVector::UpVector, X.Fn);
	const FVector Bf(Vp.X, Vp.Y, X.Fz);
	const uint32 Id = P->GetUniqueID();
	const float Rh = FMath::Max(float(Ext.X), float(Ext.Y)), Sz = bOwn ? 1.f : Far6(CamP, Vp);

	// ── A 構え: 床の紫の光 → 船体の腹の照り返し → 機首の両脇から後ろへ流れ落ちる光の束 2 本 → 砲口のレンズ（最後の 1 秒で縮む）──
	if (bDrSt)
	{
		const float Age = Tw - X.StAt, Rel = X.bSt ? 0.f : FMath::Clamp(StAgo / KRelSec, 0.f, 1.f);
		const float Sh = X.StSh, P1 = FMath::Lerp(Sh, 1.f, E3(Rel)), P2 = 1.f - Rel * Rel;
		const FVector Aim = bOwn ? CamR.Vector() : P->GetActorForwardVector();
		const FQuat Yq = Tilt * FRotator(0.f, float(Aim.Rotation().Yaw), 0.f).Quaternion();
		const FLinearColor Ex(float(Ext.X), float(Ext.Y), float(Ext.Z), Rh * (bOwn ? 1.194f : 1.119f)), Mv(0.f, 0.f, 0.f, bOwn ? 1.f : 1.15f * FMath::Pow(Sz, 0.55f));
		static const FName NEx(TEXT("Ex")), NMv(TEXT("Mv")), NHf(TEXT("Hf"));
		auto Vec = [&](UMaterialInstanceDynamic* M, const FLinearColor& V) { if (M) { M->SetVectorParameterValue(NEx, Ex); M->SetVectorParameterValue(NMv, V); } };
		const float Own = bOwn ? 1.f : 0.f;
		// 当てた瞬間、光は弾に乗って敵へ渡る = 自分の構えを一時だけ弱め、当てるのをやめると戻る。当て続けても明滅しない（追い掛け）。構えの 6 秒と旗は変えない
		if (bOwn) { const float Tg6 = (Tw - X.StHot < 0.40f) ? 1.f : 0.f; X.StDim += (Tg6 - X.StDim) * (1.f - FMath::Exp(-Dt * (Tg6 > X.StDim ? 16.f : 2.8f))); }
		const float Kd = bOwn ? 1.f - 0.46f * X.StDim : 1.f, Kl = bOwn ? 1.f - 0.30f * X.StDim : 1.f;
		if (UMaterialInstanceDynamic* M = X6Draw(LArcFl, K6(Id, 1), TEXT("X5Quad"), TEXT("X6ArcFloor_N"), FTransform(Yq, Bf + X.Fn * 1.2f, FVector(4.2f, 4.2f, 1.f)), Vio6, Age, P1, P2 * Kd, Own, 1.f, -2)) { Vec(M, Mv); M->SetScalarParameterValue(NHf, 420.f); }
		Vec(X6Film(LRim, P, 2, TEXT("X6ArcRim_N"), Vio6, Age, P1, P2 * Kd, Own, -1), Mv);
		Vec(X6Draw(LArc, K6(Id, 3), TEXT("X6Arc"), TEXT("X6Arc_N"), FTransform(Yq, Bf), Vio6, Age, P1, P2 * Kd, Own, 2.2f, 0), Mv);
		const FVector Mz = P->MuzzleWorld(Aim) + X5VisOff(P);
		const FMatrix Ax = FRotationMatrix::MakeFromXY(Aim, FVector::CrossProduct(FVector::UpVector, Aim).GetSafeNormal());
		Vec(X6Draw(LLens, K6(Id, 4), TEXT("X6Lens"), TEXT("X6Lens_N"), FTransform(Ax.ToQuat(), Mz - Aim * (bOwn ? 8.f : 20.f) - Ax.GetUnitAxis(EAxis::Z) * (bOwn ? 11.f : 6.f)), Vio6, Age, P1, P2 * Kl, Own, 3.2f, 1), FLinearColor(0.f, 0.f, 0.f, bOwn ? 2.50f : 2.60f * FMath::Pow(Sz, 0.32f)));   // 砲口の少し手前・下 = 船首に付いた光の渦（照準の近くに輪を浮かせると「2 つ目の照準」に読まれる = 批評 1 巡目）
		if (bOwn) { X6Lamp(K6(Id, 5), Mz - Aim * 70.f - FVector(0.f, 0.f, 18.f), Vio6, 9.f * E3(Age / 0.3f) * (1.f - 0.6f * P1) * P2 * Kd * (0.88f + 0.12f * FMath::Sin(Tw * 13.f)), 330.f); }
	}

	// ── A 構えの弾の当たり: 当たった所の小さい山（白熱した芯・丸い火花・薄い霧）= ふつうの着弾の代わり。割れ目を開けた 1 発は、下の大きい山が受け持つ ──
	if (bDrRe)
	{
		const FTransform Bt = P->Body->GetComponentTransform();
		static const FName NMv(TEXT("Mv"));
		for (int32 i = 0; i < 2; ++i)
		{
			const float Ar = Tw - X.ReAt[i];
			if (Ar < 0.f || Ar >= KReSec || (X.bBk && X.ReAt[i] > X.BkAt - 0.06f && X.ReAt[i] < X.BkAt + 0.10f)) { continue; }
			const FVector N6 = Bt.TransformVectorNoScale(X.ReN[i]).GetSafeNormal(), Yv = FVector::CrossProduct(FVector::UpVector, N6).GetSafeNormal();
			if (UMaterialInstanceDynamic* M = X6Draw(LHit, K6(Id, 13 + i), TEXT("X6Hit"), TEXT("X6Hit_N"), FTransform(FRotationMatrix::MakeFromXY(N6, Yv).ToQuat(), Bt.TransformPositionNoScale(X.ReL[i]) + N6 * 4.f), Vio6, Ar * 1.3f, 0.f, 1.f, 0.f, 2.6f, 2)) { M->SetVectorParameterValue(NMv, FLinearColor(1.f, 0.f, 0.f, 0.95f * (bOwn ? 0.8f : Sz))); }   // Mv.x = 1 = 船体の後ろの漏れる光は描かない
		}
	}

	// ── A 破甲: 当たった点から広がる割れ目（船体の膜）+ 当たった瞬間の山（0.75 秒まで）+ 床の紫の光。終わりの 0.45 秒で閉じる ──
	if (bDrBk)
	{
		const float Age = Tw - X.BkAt;
		const float Cl = FMath::Clamp(X.BkCl, 0.f, 1.f), P2 = X.bBk ? 1.f : FMath::Clamp(1.f - BkAgo / 0.12f, 0.f, 1.f);
		const float ReK = (X.BkRe > X.BkAt + 0.06f) ? 0.40f * FMath::Exp(-FMath::Max(Tw - X.BkRe, 0.f) / 0.11f) : 0.f;   // 当て直されるたびに、割れ目がもう一度 熱くなる（始めの山の 4 割）
		const FTransform Bt = P->Body->GetComponentTransform();
		static const FName NHit(TEXT("Hit")), NHn(TEXT("Hn")), NMv(TEXT("Mv")), NEc(TEXT("Ec"));
		FVector Cl6 = X.HitL, Cn6 = X.HitN;
		if (bOwn)
		{
			// 自分の機体だけ: 船首の割れ目は後ろの自分の目から見えない → 当たった側へ寄せた背中の上に、自分の目の向きから投げる（下見 x6_look.py の OWNC と同じ。自分の画面だけ）
			const FQuat Yq = FRotator(0.f, P->GetActorRotation().Yaw, 0.f).Quaternion();
			const float Sd = Yq.UnrotateVector(Bt.TransformVectorNoScale(X.HitN)).Y >= 0.0 ? 1.f : -1.f;
			Cl6 = Bt.InverseTransformPositionNoScale(Vp + Yq.RotateVector(FVector(-0.254f * Ext.X, 0.21f * Sd * Ext.Y, 0.67f * Ext.Z)));
			Cn6 = Bt.InverseTransformVectorNoScale(Yq.RotateVector(FVector(-0.82f, 0.16f * Sd, 0.55f).GetSafeNormal()));
		}
		if (UMaterialInstanceDynamic* M = X6Film(LCrack, P, 8, TEXT("X6Crack_N"), Vio6, Age, X.BkCl, P2, bOwn ? 1.f : 0.f, 1))
		{
			// 割れ目の柄を読む面 = 船体を包む楕円（船体の箱の 62 %・部品の軸 = 右・前・上。最後の数 = 楕円の真ん中の高さ）。船体の細かい面へ投げると砂嵐になる
			M->SetVectorParameterValue(NEc, FLinearColor(float(Ext.Y) * 0.62f, float(Ext.X) * 0.62f, 34.f, -X6Noz(P).Bz));
			M->SetVectorParameterValue(NMv, FLinearColor(ReK, 0.f, 0.f, 0.f));
			M->SetVectorParameterValue(NHit, FLinearColor(float(Cl6.X), float(Cl6.Y), float(Cl6.Z), X.Seed));
			M->SetVectorParameterValue(NHn, FLinearColor(float(Cn6.X), float(Cn6.Y), float(Cn6.Z), Rh * (bOwn ? 1.79f : 2.31f)));
		}
		const FVector Hw = Bt.TransformPositionNoScale(X.HitL), Nw = Bt.TransformVectorNoScale(X.HitN).GetSafeNormal();
		// 当たった瞬間の山（芯の光・丸い火花・薄い霧）+ 船体の後ろから漏れる光（破甲の間ずっと・割れ目と一緒に閉じる）。自分の機体 = 当たった所の山は 0.75 秒で消し、漏れる光は背中の割れ目に付ける
		auto Hit6 = [&](uint32 Lk, const FVector& At, const FVector& N6, float P1h, float P3h)
		{
			const FVector Yv = FVector::CrossProduct(FVector::UpVector, N6).GetSafeNormal();
			if (UMaterialInstanceDynamic* M = X6Draw(LHit, K6(Id, Lk), TEXT("X6Hit"), TEXT("X6Hit_N"), FTransform(FRotationMatrix::MakeFromXY(N6, Yv).ToQuat(), At + N6 * 4.f), Vio6, Age, P1h, P2, P3h, 2.6f, 2)) { M->SetVectorParameterValue(NMv, FLinearColor(0.f, 0.f, 0.f, bOwn ? 0.8f : Sz)); }
		};
		if (!bOwn) { Hit6(9, Hw, Nw, X.BkCl, 0.f); }
		else
		{
			if (Age < 0.75f) { Hit6(9, Hw, Nw, (Age - 0.30f) / 0.45f, 0.f); }
			Hit6(12, Bt.TransformPositionNoScale(Cl6), Bt.TransformVectorNoScale(Cn6).GetSafeNormal(), X.BkCl, 1.f);
		}
		const float Lt6 = FMath::SmoothStep(-2.6f, 0.f, X.BkCl), Bq6 = FMath::Frac((Age + 0.9f * Lt6 * Lt6) / 0.80f);   // 割れ目の光の脈（材 X6Crack の bt6 と同じ式）= 床の光も一緒に打つ
		const float Pu6 = FMath::Exp(-Bq6 * 4.2f) * FMath::SmoothStep(0.f, 0.05f, Bq6) * FMath::SmoothStep(0.35f, 0.7f, Age);
		const float Pl = (0.9f * FMath::Exp(-FMath::Max(Age - 0.04f, 0.f) / 0.12f) + (0.24f + 0.50f * Pu6) * (1.f - Cl)) * P2;
		X6Draw(LPool, K6(Id, 10), TEXT("X5Quad"), TEXT("X6Pool_N"), FTransform(Tilt, FVector(Hw.X, Hw.Y, X.Fz) + X.Fn * 1.1f, FVector(1.9f, 1.9f, 1.f)), Vio6, Pl, 0.f, 1.f, 1.f, 1.f, -2);
		// 当たった瞬間だけ（長く残すと船体の広い面が藤色の塗りに見える）
		//   🔴 N-10（net_audit_vfxr1_look3.md 残り 2）: 灯の席は 4 つ = 足りない時は、後から来た機体（影分身）の分だけ欠ける → 同じ名札の機体が、手元でほかにも見えている組には、だれにも付けない
		const float Cd11 = 46.f * FMath::Exp(-FMath::Max(Age - 0.03f, 0.f) / 0.06f);
		if (Sz < 2.2f && Cd11 > 0.05f)
		{
			const bool bAl11 = !XGearCCCfg::LocalUnknown(GetWorld()) && P->Team == LocalTeam;
			bool bTw11 = false;
			for (const TPair<TWeakObjectPtr<const AXGearCCPawn>, FGapPawn>& It : GapP)
			{
				const AXGearCCPawn* C = It.Key.Get();
				if (C && C != P && !C->bDead && !C->IsLookGone() && C->Team == P->Team && C->RoleIdx == P->RoleIdx && C->NameTag == P->NameTag && (bAl11 || (It.Value.SeenNext > 0.f && It.Value.bSeen))) { bTw11 = true; break; }
			}
			if (bTw11) { ++NX6Ctr[5]; }
			else { X6Lamp(K6(Id, 11), Hw + Nw * 34.f, FLinearColor(0.42f, 0.16f, 1.f), Cd11, 420.f); }
		}
	}

	// ── C 加速の尾: 翼の後ろへ流れる光 2 本 + 薄い空気の揺れ（速いほど長い = 前の見えと同じ式。曲がる時は、通ってきた道に沿う）──
	if (bDrBo)
	{
		// 🔴 N-10（tools/look/cc_final/net_audit_vfxr1_look.md 破り 1）: 機体の速さは位置の差で測る = 生まれたばかりの影分身は 0 から始まり、分身の尾だけ遅れて短かった。元の速さを 0.22 秒まで使い、0.35 秒までに自分の速さへ移る。その間は曲がりも変えない（写した値のまま）
		//    🔴 形 A の測り（12-30・nr2_a）: 生まれた瞬間の速さを写したままでは、踏んだ直後（速さが伸びる途中）に分身を出した時、分身の尾だけ最大 0.46 倍に短かった = 元の機体の「いま画面に見えている速さ」を毎コマ読む。
		//    元が透明・倒れ（IsLookGone）になったら読まない = 見えない機体の事を分身の尾で教えない（N-10）
		//    🔴 3 回目の監査（net_audit_vfxr1_look3.md 破り 1）: 元が敵で、手元の見通しの外（物陰）に居る間も読まない = 物陰の本物が止まった・曲がった事を、見えている分身の尾が教えていた。読まない間は最後の値のまま
		const float BornK = FMath::SmoothStep(0.22f, 0.35f, Tw - X.BornT);
		int32 BornRd = 0;   // 計器: 0 = 読む時期でない / 1 = 読んだ / 2 = 元が見えない（読まない）/ 3 = 元が居ない・倒れ・透明
		if (BornK < 1.f && Tw >= X.BornT)
		{
			const AXGearCCPawn* Bs = X.BornSrc.Get();
			const FGapPawn* Gs = (Bs && !Bs->bDead && !Bs->IsLookGone()) ? GapP.Find(Bs) : nullptr;
			const bool bBs = Gs && ((!XGearCCCfg::LocalUnknown(GetWorld()) && Bs->Team == LocalTeam) || (Gs->SeenNext > 0.f && Gs->bSeen));
			BornRd = !Gs ? 3 : (bBs ? 1 : 2);
			if (bBs || (Gs && ((GX6Skip >> 18) & 1) != 0)) { X.BornVel = Gs->Vel; }   // 262144 = 陰性対照（見通しの門を外す = 直す前の動き）
		}
		(void)BornRd;   // 記録の出ない版で「使わない変数」にしない
		const FVector Vm = (BornK >= 1.f || Tw < X.BornT) ? G.Vel : FMath::Lerp(X.BornVel, G.Vel, double(BornK));
		float Sp = float(Vm.Size2D()) / 100.f;
		if (Sp * 100.f > KTailJump) { Sp = 0.f; X.BoYaw = float(P->GetActorRotation().Yaw); X.BoBend = 0.f; }
		const float A = 1.f - FMath::Exp(-Dt * 12.f);
		if (Sp > 3.f) { X.BoYaw += FMath::FindDeltaAngleDegrees(X.BoYaw, float(Vm.Rotation().Yaw)) * A; }
		X.BoLen = FMath::Lerp(X.BoLen, FMath::Clamp(Sp * 0.30f, 2.5f, 9.f) * 100.f, A);
		X.BoDist += Sp * 100.f * Dt;   // 進んだ距離 cm = 床の光の筋を世界に貼り付ける（機体が進んだ分だけ後ろへ流れる）
		const FQuat Yq = Tilt * FRotator(0.f, X.BoYaw, 0.f).Quaternion();
		{
			// 0.25 秒前に居た所が、まっすぐ後ろからどれだけ横へずれているか → 尾の先の曲がり（生まれて 0.25 秒は居場所の控えが無い = 写した曲がりのまま）
			float Bend = 0.f, BestD = 0.09f;
			FVector Hn = Vp; float Tn = Tw;   // 新しい方からたどり、跳んだ所で止める
			for (int32 j = 1; j <= 6 && j <= G.HI; ++j)
			{
				const int32 k = (G.HI - j) % 6;
				if (G.HT[k] < 0.f || FVector::DistSquared2D(G.HPos[k], Hn) > FMath::Square(KTailJump * FMath::Max(Tn - G.HT[k], 0.02f))) { break; }
				Hn = G.HPos[k]; Tn = G.HT[k];
				const float Da = FMath::Abs(Tw - G.HT[k] - 0.25f);
				if (Da >= BestD) { continue; }
				const FVector D = FRotator(0.f, -X.BoYaw, 0.f).RotateVector(G.HPos[k] - Vp);
				if (D.X > -60.f) { continue; }
				BestD = Da; Bend = float(D.Y) * FMath::Square(X.BoLen / FMath::Max(float(-D.X), 100.f));
			}
			if (BornK >= 1.f || Tw < X.BornT) { X.BoBend = FMath::Lerp(X.BoBend, FMath::Clamp(Bend, -0.45f * X.BoLen, 0.45f * X.BoLen), 1.f - FMath::Exp(-Dt * 9.f)); }
		}
		const float P2 = FMath::SmoothStep(3.5f, 7.f, Sp) * (bOwn ? 0.85f : 1.f);
		if (!bOwn && ((GX6Skip >> 22) & 1) != 0)   // 計器（xgear.CCFxR1Skip 4194304）: 加速の尾の数を機体ごとに（影分身と本物の 3 機が同じか = 監査の破り 1）
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 尾の数 コマ %llu t=%.4f ｜ %s #%u ｜ 速さ %.2f ｜ 長さ %.0f ｜ 強さ %.3f ｜ 曲がり %.0f ｜ 生まれてから %.3f ｜ 始まりから %.3f ｜ 元 %d ｜ 尾の向き %.1f ｜ 動く向き %.1f ｜ 自分の速さ %.2f"), uint64(GFrameCounter), Tw, *P->NameTag, Id, Sp, X.BoLen, P2, X.BoBend, Tw - X.BornT, Tw - X.BoAt, BornRd, FRotator::NormalizeAxis(X.BoYaw), float(G.Vel.Rotation().Yaw), float(G.Vel.Size2D()) / 100.f);
		}
		if (P2 > 0.01f)
		{
			if (UMaterialInstanceDynamic* M = X6Draw(LTail, K6(Id, 16), TEXT("X6Tail"), TEXT("X6Tail_N"), FTransform(Yq, Bf), Warm6, Tw - X.BoAt, X.bBo ? 0.f : FMath::Clamp(BoAgo / KTailOut, 0.f, 1.f), P2, bOwn ? 1.f : 0.f, 5.f, 0))
			{
				static const FName NEx(TEXT("Ex")), NMv(TEXT("Mv")), NNz(TEXT("Nz")), NNd(TEXT("Nd"));
				M->SetVectorParameterValue(NEx, FLinearColor(float(Ext.X), float(Ext.Y), float(Vp.Z) - X.Fz, X.BoLen));
				M->SetVectorParameterValue(NMv, FLinearColor(X.BoBend, bOwn ? 1.f : 0.f, 0.f, bOwn ? 1.f : FMath::Pow(Sz, 0.8f)));
				// 推進口からの噴き（主）: 口は船体に付いている = 船体の向きのまま後ろへ。離れるほど、通ってきた道の向きへ曲がる（材の側）
				const FNoz6& Nq = X6Noz(P);
				const FTransform Bt = P->Body->GetComponentTransform();
				const FVector Nw = Bt.TransformPositionNoScale(FVector(-Nq.Y, Nq.X, Nq.Z - Nq.Bz)), Nb = Bt.TransformVectorNoScale(FVector(0.f, -1.f, 0.f)).GetSafeNormal();
				const FVector Nl = Yq.UnrotateVector(Nw - Bf), Nd = Yq.UnrotateVector(Nb);
				const FLinearColor Vz(float(Nl.X), float(Nl.Y), float(Nl.Z), Nq.R), Vd(float(Nd.X), float(Nd.Y), float(Nd.Z), Nq.Sep);
				M->SetVectorParameterValue(NNz, Vz);
				M->SetVectorParameterValue(NNd, Vd);
				// 床へ落ちる噴きの光と、濡れた床の映り込み（副）: 尾と同じ門の内 = 見えている機体だけ（N-10）
				if (UMaterialInstanceDynamic* Mf = X6Draw(LTail, K6(Id, 18), TEXT("X5Quad"), TEXT("X6TailFloor_N"), FTransform(Yq, Bf + X.Fn * 1.2f, FVector(4.2f, 4.2f, 1.f)), Warm6, Tw - X.BoAt, X.bBo ? 0.f : FMath::Clamp(BoAgo / KTailOut, 0.f, 1.f), P2, bOwn ? 1.f : 0.f, 1.f, -2))
				{
					static const FName NHf(TEXT("Hf"));
					Mf->SetScalarParameterValue(NHf, 420.f);
					Mf->SetVectorParameterValue(NEx, FLinearColor(float(Ext.X), float(Ext.Y), float(Vp.Z) - X.Fz, X.BoLen));
					Mf->SetVectorParameterValue(NMv, FLinearColor(X.BoBend, bOwn ? 1.f : 0.f, X.BoDist, bOwn ? 1.f : FMath::Pow(Sz, 0.8f)));
					Mf->SetVectorParameterValue(NNz, Vz); Mf->SetVectorParameterValue(NNd, Vd);
				}
				if (bOwn && ((GX6Skip >> 21) & 1) != 0)   // 計器（xgear.CCFxR1Skip 2097152）: 噴きの口の場所の突き合わせ
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 口の場所 コマ %llu t=%.4f ｜ 箱 X %.1f ｜ 見えの根 %.1f ｜ 胴 %.1f Z %.1f 傾き %.2f ｜ 口 X %.1f Z %.1f ｜ 部品 X %.1f + 相対 %.1f ｜ 目 X %.1f"), uint64(GFrameCounter), Tw,
					       P->GetActorLocation().X, P->VisRoot ? P->VisRoot->GetComponentLocation().X : 0., Bt.GetLocation().X, Bt.GetLocation().Z, P->Body->GetComponentRotation().Pitch, Nw.X, Nw.Z, Bf.X, Nl.X, CamP.X);
				}
				// 噴きの照り返しを自分の機体の後ろの面へ落とす（自分の画面の自分の機体だけ。ほかの機体には灯を置かない = 灯の数を増やさない・気配を漏らさない）
				if (bOwn) { const float To = Tw - X.BoAt; X6Lamp(K6(Id, 17), Nw + Nb * 58.f, Warm6, (18.f + 32.f * FMath::Exp(-FMath::Max(To - 0.08f, 0.f) / 0.24f)) * FMath::Clamp(To / 0.05f, 0.f, 1.f) * (X.bBo ? 1.f : FMath::Clamp(1.f - BoAgo / KTailOut, 0.f, 1.f)) * P2, 300.f, 0.5f); }
			}
		}
	}
}

// ════ B 制圧 2 倍（6 秒）: 足元を速く回る短い弧 2 本 + 床から昇る流れ。最後の 1/4 の瞬きは前の見えのまま（弧の長さで残りの秒を出さない）════
void AXGearCCCombatView::X6CapDraw(const AXGearCCPawn* P, FGapPawn& G, bool bOwn, float Tw, float Age, float Rem, float Bl, const FLinearColor& Tc, const FVector& CamP)
{
	if (!P) { return; }
	const FVector Ext = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(134.f, 85.f, 36.f), Vp = P->GetActorLocation() + X5VisOff(P);
	FX6Pawn& X = G.X6;
	X6Floor(X, Vp, float(Ext.Z), FMath::Clamp(float(GetWorld()->GetDeltaSeconds()), 0.f, 0.1f));
	const FVector B(Vp.X, Vp.Y, X.Fz);
	const float Rh = FMath::Max(float(Ext.X), float(Ext.Y)), Sz = bOwn ? 1.f : Far6(CamP, B), Own = bOwn ? 1.f : 0.f;
	const float P2 = FMath::Clamp(Rem / 0.30f, 0.f, 1.f);                     // 終わりの 0.30 秒 = 輪が外へほどけて散る（全部の長さ 6 秒は同じ）
	const FQuat Yq = FQuat::FindBetweenNormals(FVector::UpVector, X.Fn) * FRotator(0.f, float(P->GetActorRotation().Yaw), 0.f).Quaternion();   // 床の傾きに沿う ・ 弧は船体に沿う楕円
	const float Ph6 = float(GetTypeHash(P->NameTag) % 628u) * 0.01f;   // 名札ごとに回り始めをずらす（全員がそろって回らない。分身は同じ名札 = 本物と同じ）
	const float Bl6 = FMath::Lerp(0.62f, 1.f, FMath::Clamp((Bl - 0.35f) / 0.65f, 0.f, 1.f));   // 最後の 1/4 の瞬き = 時刻は前のまま・弱い時も 0.62 まで（0.35 だと「印が消えた」と読まれる = 批評 1 巡目）
	const float Ar6 = FMath::SmoothStep(0.34f, 0.9f, Age);   // ゲートインパクトの壁が通り過ぎてから出す（同時に出すと目が弧へ移る = 批評 1 巡目）
	const FLinearColor Ex(float(Ext.X), float(Ext.Y), float(Ext.Z), Rh * (bOwn ? 1.08f : 1.22f)), Mv(Ph6, FMath::Clamp(1.10f * float(Ext.Y) / (1.08f * Rh), bOwn ? 0.86f : 0.84f, 1.f), bOwn ? 26.f : 15.f, FMath::Pow(Sz, 0.8f));
	static const FName NEx(TEXT("Ex")), NMv(TEXT("Mv")), NHf(TEXT("Hf"));
	const uint32 Id = P->GetUniqueID();
	if (UMaterialInstanceDynamic* M = X6Draw(LCapFl, K6(Id, 32), TEXT("X5Quad"), TEXT("X6CapFloor_N"), FTransform(Yq, B + X.Fn * 1.3f, FVector(4.8f, 4.8f, 1.f)), Tc, Age, Bl6, P2, Own, 1.f, -2)) { M->SetVectorParameterValue(NEx, Ex); M->SetVectorParameterValue(NMv, Mv); M->SetScalarParameterValue(NHf, 480.f); }   // 4.8 m = 床の目地の光が外から足元へ集まる所まで
	if (UMaterialInstanceDynamic* M = X6Draw(LCap, K6(Id, 33), TEXT("X6Cap"), TEXT("X6Cap_N"), FTransform(Yq, B), Tc, Age, Bl6, P2, Own, 2.2f, 0)) { M->SetVectorParameterValue(NEx, Ex); M->SetVectorParameterValue(NMv, Mv); }
	if (!bOwn && Ar6 > 0.01f) { if (UMaterialInstanceDynamic* M = X6Film(LRim, P, 34, TEXT("X6ArcRim_N"), Tc, Age, 0.f, 0.55f * Bl6 * P2 * Ar6, Own, -1)) { M->SetVectorParameterValue(NEx, Ex); M->SetVectorParameterValue(NMv, Mv); } }
}

// パネルの下の床の傾き（置いた時に 1 回・5 本の線）= 坂に置いた時も、薄い板が床に沿う。段の縁や穴に掛かる時は水平のまま
// ════ 機体に付く見えを後で置く ════
//   🔴 N-10: 見通しの門（bVis）は TickGap で見た物のまま。その後の刻みで透明になった・倒れた機体は描かない（前より 1 コマ早く消える）。6 m を越えて跳んだ機体（置き直し・瞬間移動）も、このコマは描かない = 跳んだ先をその場で光で教えない（次のコマからは、見通しの控え = 最長 0.2 秒ごとの測りで決まる）
void AXGearCCCombatView::X6LateAdd(const AXGearCCPawn* P, bool bVis, bool bOwn, bool bCap, float Age, float Rem, float Bl, const FLinearColor& Tc)
{
	if (!P) { return; }
	if (!X6LateH.IsValid()) { X6LateH = FWorldDelegates::OnWorldPostActorTick.AddUObject(this, &AXGearCCCombatView::X6Late); }
	FX6Late& L = X6LateQ.AddDefaulted_GetRef();
	L.P = P; L.At = P->GetActorLocation(); L.bVis = bVis; L.bOwn = bOwn; L.bCap = bCap; L.Age = Age; L.Rem = Rem; L.Bl = Bl; L.Tc = Tc;
}

void AXGearCCCombatView::X6Late(UWorld* W, ELevelTick Type, float Dt)
{
	if (!W || W != GetWorld()) { return; }
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X6Late);
	const float Tw = float(W->GetTimeSeconds());
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (const APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
	for (const FX6Late& L : X6LateQ)
	{
		const AXGearCCPawn* P = L.P.Get();
		FGapPawn* G = P ? GapP.Find(P) : nullptr;
		if (!G) { continue; }
		const bool bV = L.bVis && !P->bDead && !P->IsLookGone() && (L.bOwn || FVector::DistSquared(P->GetActorLocation(), L.At) < FMath::Square(600.f));
		if (!L.bCap) { X6PawnTick(P, *G, bV, L.bOwn, Tw, CamP, CamR, Lt); }
		else if (bV) { X6CapDraw(P, *G, L.bOwn, Tw, L.Age, L.Rem, L.Bl, L.Tc, CamP); }
	}
	X6LateQ.Reset();
	// 当たった所の白い光（機体の写し）も、船体の今の場所へ（押し飛ばされる間、1 コマ前の場所に白い殻が残って見えた）。口 0 = 前のまま
	if (GFxR1 != 0)
	{
		for (int32 i = Glows.Num() - 1; i >= 0; --i)
		{
			const FGlow& G = Glows[i];
			UStaticMeshComponent* C = GlowPool.IsValidIndex(G.Comp) ? GlowPool[G.Comp].Get() : nullptr;
			const AXGearCCPawn* P = G.P.Get();
			if (!C || !P || !P->Body || !C->IsVisible()) { continue; }
			if (P->bDead || P->IsLookGone()) { C->SetVisibility(false); Glows.RemoveAtSwap(i); continue; }   // 🔴 N-10: この後の刻みで透明になった・倒れた機体の写しは、このコマで隠す（前は 1 コマ残った）。行も外す = 同じ部品を次に取った新しい光を、古い行の片付けが消さない
			const FTransform Bt = P->Body->GetComponentTransform();
			if (C->GetComponentTransform().Equals(Bt, 1.e-3f)) { continue; }
			C->SetWorldTransform(Bt);
			if (UMaterialInstanceDynamic* Gm = GlowMids.IsValidIndex(G.Comp) ? GlowMids[G.Comp].Get() : nullptr) { const FVector Hw = Bt.TransformPosition(G.HitLocal); Gm->SetVectorParameterValue(TEXT("Hit"), FLinearColor(float(Hw.X), float(Hw.Y), float(Hw.Z), 0.f)); }
		}
	}
	X6Hide();   // このコマに置かれなかった部品と灯を隠す = この後の刻みで透明になった・倒れた機体の、前のコマの見えを残さない
}
static void X6Plane(UWorld* W, const FVector& Ct, float YawDeg, float HalfL, float HalfW, float& OutZ, FVector& OutN)
{
	FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams Qp(SCENE_QUERY_STAT(XGearCCX6Plane), false);
	auto Tr = [&](const FVector& P, float& Z) { FHitResult H; if (!W->LineTraceSingleByObjectType(H, P + FVector(0.f, 0.f, 90.f), P - FVector(0.f, 0.f, 600.f), Obj, Qp)) { return false; } Z = float(H.ImpactPoint.Z); return true; };
	OutZ = float(Ct.Z) - 40.f; OutN = FVector::UpVector;
	if (!Tr(Ct, OutZ)) { return; }
	const FRotator Yr(0.f, YawDeg, 0.f);
	float Z[4];
	static const FVector2D Of[4] = { FVector2D(1.f, 0.f), FVector2D(-1.f, 0.f), FVector2D(0.f, 1.f), FVector2D(0.f, -1.f) };
	for (int32 k = 0; k < 4; ++k)
	{
		const FVector P = FVector(Ct.X, Ct.Y, OutZ) + Yr.RotateVector(FVector(Of[k].X * HalfL * 0.8f, Of[k].Y * HalfW * 0.8f, 0.f));
		if (!Tr(P, Z[k]) || FMath::Abs(Z[k] - OutZ) > HalfL * 0.45f) { return; }
	}
	if (FMath::Abs(Z[0] + Z[1] - 2.f * OutZ) > 12.f || FMath::Abs(Z[2] + Z[3] - 2.f * OutZ) > 12.f) { return; }   // 段・折れ目 = 平らな面でない
	OutN = Yr.RotateVector(FVector(-(Z[0] - Z[1]) / (1.6f * HalfL), -(Z[2] - Z[3]) / (1.6f * HalfW), 1.f)).GetSafeNormal();
}

// 広い輪（ゲートインパクト = 半径 14 m）の床の面: 近い面を元に、半径 4.5 m と 9 m の 16 か所の床を拾って傾きを当てはめる（段・縁・物の上は外す）。Dev = 当てはめた面から床までのずれの最小・最大 cm（半径 4.5・9・14 m の 24 か所のうち拾えた所）。見えだけ
static int32 X6PlaneWide(UWorld* W, const FVector& Ct, float& OutZ, FVector& OutN, float Dev[2])
{
	X6Plane(W, Ct, 0.f, 300.f, 300.f, OutZ, OutN);
	FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams Qp(SCENE_QUERY_STAT(XGearCCX6PlaneW), false);
	FVector P[24]; bool bHit[24];
	static const float Rr[3] = { 450.f, 900.f, 1400.f };
	const FVector C(Ct.X, Ct.Y, OutZ);
	for (int32 k = 0; k < 24; ++k)
	{
		const float A = 2.f * PI * float(k % 8) / 8.f + 0.2f * float(k / 8);
		const float X = FMath::Cos(A) * Rr[k / 8], Y = FMath::Sin(A) * Rr[k / 8], Zp = -(OutN.X * X + OutN.Y * Y) / FMath::Max(OutN.Z, 0.2f);
		FHitResult H; const FVector Q = C + FVector(X, Y, Zp);
		bHit[k] = W->LineTraceSingleByObjectType(H, Q + FVector(0.f, 0.f, 80.f), Q - FVector(0.f, 0.f, 120.f), Obj, Qp) && H.ImpactNormal.Z > 0.75f;
		P[k] = bHit[k] ? FVector(X, Y, float(H.ImpactPoint.Z) - OutZ) : FVector::ZeroVector;
	}
	for (int32 It = 0; It < 2; ++It)
	{
		double Sxx = 0, Sxy = 0, Syy = 0, Sxz = 0, Syz = 0; int32 Nn = 0;
		for (int32 k = 0; k < 16; ++k)
		{
			if (!bHit[k]) { continue; }
			const double E = P[k].Z + (OutN.X * P[k].X + OutN.Y * P[k].Y) / FMath::Max(double(OutN.Z), 0.2);
			if (FMath::Abs(E) > (It == 0 ? 14.0 + 0.045 * P[k].Size2D() : 9.0 + 0.012 * P[k].Size2D())) { continue; }
			Sxx += P[k].X * P[k].X; Sxy += P[k].X * P[k].Y; Syy += P[k].Y * P[k].Y; Sxz += P[k].X * P[k].Z; Syz += P[k].Y * P[k].Z; ++Nn;
		}
		const double Dt = Sxx * Syy - Sxy * Sxy;
		if (Nn < 6 || Dt < 1.0) { break; }                                             // 拾えた所が少ない = 近い面のまま
		OutN = FVector(-(Sxz * Syy - Syz * Sxy) / Dt, -(Syz * Sxx - Sxz * Sxy) / Dt, 1.0).GetSafeNormal();
	}
	int32 Nh = 0; Dev[0] = 0.f; Dev[1] = 0.f;
	for (int32 k = 0; k < 24; ++k) { if (!bHit[k]) { continue; } const float E = float(P[k].Z + (OutN.X * P[k].X + OutN.Y * P[k].Y) / FMath::Max(double(OutN.Z), 0.2)); Dev[0] = FMath::Min(Dev[0], E); Dev[1] = FMath::Max(Dev[1], E); ++Nh; }
	return Nh;
}

// ════ 毎フレーム: 先に用意 / B 衝撃 / C パネル / 計器 ════
void AXGearCCCombatView::TickX6()
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X6);
	UWorld* W = GetWorld();
	if (!W) { return; }
	using namespace XGearCC;
	const float Tw = float(W->GetTimeSeconds());
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	const bool bUnkX = XGearCCCfg::LocalUnknown(W);   // 手元の機体が届く前は全部 敵 = 見通しの門へ（RI1 段 3・C-458）
	// 先に用意する（X5 と同じ）: 試合の始めに資産を読み、材と網の組を 2.5 秒、カメラの前に見えない大きさで描く = 初めて使った瞬間の引っかかりと「別の材で出る」を無くす
	if (X6WarmT < -50.f && GFxR1 != 0) { X6WarmT = Tw; const double T0 = FPlatformTime::Seconds(); X6Ready(); UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 先に用意: 資産を読んだ %.0f ms ｜ 材と網の組を 2.5 秒描く"), (FPlatformTime::Seconds() - T0) * 1000.0); }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	const AXGearCCPawn* Me = nullptr;
	if (const APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); Me = Cast<AXGearCCPawn>(PC->GetPawn()); }
	if (Tw >= X6WarmT && Tw - X6WarmT < 2.5f)
	{
		struct FWp { const TCHAR* M; const TCHAR* T; int32 Bit; };
		static const FWp Wp[] = { { TEXT("X6Arc"), TEXT("X6Arc_N"), 1 }, { TEXT("X5Quad"), TEXT("X6ArcFloor_N"), 1 }, { TEXT("X6Hull_0"), TEXT("X6ArcRim_N"), 1 }, { TEXT("X6Lens"), TEXT("X6Lens_N"), 1 }, { TEXT("X6Hull_0"), TEXT("X6Crack_N"), 1 }, { TEXT("X6Hit"), TEXT("X6Hit_N"), 1 }, { TEXT("X5Quad"), TEXT("X6Pool_N"), 1 },
			{ TEXT("X6Ring"), TEXT("X6Wall_N"), 2 }, { TEXT("X5Quad"), TEXT("X6WFloor_N"), 2 }, { TEXT("X6Dust"), TEXT("X6Dust_N"), 2 }, { TEXT("X6Cap"), TEXT("X6Cap_N"), 2 }, { TEXT("X5Quad"), TEXT("X6CapFloor_N"), 2 },
			{ TEXT("X6Pad"), TEXT("X6Pad_N"), 4 }, { TEXT("X5Quad"), TEXT("X6PadFloor_N"), 4 }, { TEXT("X6PadFx"), TEXT("X6PadFx_N"), 4 }, { TEXT("X6Tail"), TEXT("X6Tail_N"), 4 }, { TEXT("X5Quad"), TEXT("X6TailFloor_N"), 4 } };
		for (int32 k = 0; k < UE_ARRAY_COUNT(Wp); ++k)
		{
			if ((X6Ready() & Wp[k].Bit) == 0) { continue; }
			X6Draw(LFirst, K6(uint32(k), 0xF0, 0x5D), Wp[k].M, Wp[k].T, FTransform(FQuat::Identity, CamP + CamR.Vector() * 700.f + FVector(0.f, 0.f, float(k) * 2.f), FVector(0.0015f)), FLinearColor(0.1f, 0.1f, 0.1f, 1.f), 0.02f, 0.f, 0.f, 0.f, 1.f, 0);
		}
	}
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	static const FName NEx(TEXT("Ex")), NCn(TEXT("Cn")), NHf(TEXT("Hf")), NPh(TEXT("Ph")), NArm(TEXT("Arm")), NHit(TEXT("Hit")), NHit2(TEXT("Hit2")), NHit3(TEXT("Hit3"));
	if (GS && (GFxR1 != 0 || X6Pads.Num() > 0))
	{
		const float NowS = GS->Now();
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind == 5 && NowS < Fd.EndTime && !FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f))
			{
				// ゲートインパクトの衝撃（半径 14 m）。ジャミングパルス（16 m）は前の見えのまま
				const uint32 Fk = XGearCCFieldKey(Fd);
				if (X6Gates.ContainsByPredicate([&](const FX6Gate& Q) { return Q.Fk == Fk; })) { continue; }
				FX6Gate Q; Q.Fk = Fk; Q.Id = X6Seq++; Q.Team = int32(Fd.Team); Q.R = Fd.R * 100.f;
				const float El = Skill::ImpactFxSec - (Fd.EndTime - NowS);
				Q.T0 = (El > 0.25f) ? Tw - El : Tw;                                     // 届くのが少し遅れても、始めのコマ（引かれる → 立ち上がる）から見せる
				float Fz = 0.f, Dev[2]; FVector Fn;
				[[maybe_unused]] const int32 Nf = X6PlaneWide(W, FVector(Fd.Pos), Fz, Fn, Dev);
				Q.Ct = FVector(Fd.Pos.X, Fd.Pos.Y, Fz); Q.Fn = Fn;
#if XGEAR_WITH_PROBE
				if ((GX6Skip & (1 << 20)) != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 衝撃の床 (%.0f, %.0f, %.0f): 傾き %.2f° ・ 面からのずれ %.0f 〜 %.0f cm ・ 拾えた所 %d / 24"), Q.Ct.X, Q.Ct.Y, Q.Ct.Z, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Fn.Z), -1.f, 1.f))), Dev[0], Dev[1], Nf); }
#endif
				Q.bOwn = Me && Me->Team == Q.Team && Me->RoleIdx == 0 && FVector::DistSquared2D(Me->GetActorLocation(), Q.Ct) < FMath::Square(250.f);
				X6Gates.Add(Q);
				++NX6Ev[0];
			}
			else if (Fd.Kind == 7 && NowS < Fd.EndTime)
			{
				const uint32 Fk = XGearCCFieldKey(Fd);
				FX6Pad* Pd = X6Pads.Find(Fk);
				if (!Pd)
				{
					Pd = &X6Pads.Add(Fk);
					Pd->Id = X6Seq++; Pd->Yaw = Fd.Yaw; Pd->SeenTw = Tw; Pd->HalfL = Fd.Len * 50.f; Pd->HalfW = Fd.R * 100.f;
					const float T0 = NowS - Fd.StartTime;
					Pd->Lag = (T0 > 0.f && T0 < 0.30f) ? T0 : 0.f;                       // 届いた時にもう始まっていた分 = 0.30 秒かけて追い付く（開く動きを頭から見せて、効き始めの見えは規則に合わせる）
					float Fz = 0.f; FVector Fn;
					X6Plane(W, FVector(Fd.Pos), Fd.Yaw, Pd->HalfL, Pd->HalfW, Fz, Fn);
					Pd->Ct = FVector(Fd.Pos.X, Fd.Pos.Y, Fz);
					Pd->Q = FQuat::FindBetweenNormals(FVector::UpVector, Fn) * FRotator(0.f, Fd.Yaw, 0.f).Quaternion();
					++NX6Ev[1];
				}
				Pd->Frame = X6Frame;
				Pd->T = FMath::Max(NowS - Fd.StartTime - Pd->Lag * (1.f - FMath::Clamp((Tw - Pd->SeenTw) / 0.30f, 0.f, 1.f)), 0.f);
				Pd->Arm = FMath::Clamp((NowS - Fd.StartTime) / Tune::PanelArmSec, 0.f, 1.f);
				const float Rm = Fd.EndTime - NowS;                                       // 寿命の終わり = 0.40 秒で畳む。4 枚目で終わりの時刻が後から決まった板（0.30 秒前に届く）= 届いた所から終わりまでで畳む（途中から始めない）
				if (Rm >= 0.40f) { Pd->EndRm = 0.f; Pd->End = 0.f; }
				else { if (Pd->EndRm <= 0.f) { Pd->EndRm = FMath::Max(Rm, 0.05f); } Pd->End = 1.f - FMath::Clamp(Rm / Pd->EndRm, 0.f, 1.f); }
			}
		}
		// B 衝撃: 床の光 → 圧の壁（規則の見えの長さ 0.45 秒）→ 低い土ぼこりと火花（余韻）
		for (int32 i = X6Gates.Num() - 1; i >= 0; --i)
		{
			const FX6Gate& Q = X6Gates[i];
			const float Age = Tw - Q.T0;
			if (Age < -0.01f || Age > KGateSec) { X6Gates.RemoveAt(i); continue; }
			if (!X6On(2)) { continue; }
			const FLinearColor C0 = XGearCCCfg::TeamColor(Q.Team, Lt), Tc(C0.R, C0.G, C0.B, 1.f), Ex(Q.R, Skill::ImpactFxSec, 0.f, 0.f);
			const FQuat Rq = FQuat::FindBetweenNormals(FVector::UpVector, Q.Fn);
			const float Own = Q.bOwn ? 1.f : 0.f;
			if (UMaterialInstanceDynamic* M = X6Draw(LWFl, K6(Q.Id, 1, 0x5C), TEXT("X5Quad"), TEXT("X6WFloor_N"), FTransform(Rq, Q.Ct + Q.Fn * 1.0f, FVector(Q.R * 0.01057f, Q.R * 0.01057f, 1.f)), Tc, Age, 0.f, 1.f, Own, 1.f, -2)) { M->SetVectorParameterValue(NEx, Ex); M->SetScalarParameterValue(NHf, Q.R * 1.057f); }
			if (Age < Skill::ImpactFxSec) { if (UMaterialInstanceDynamic* M = X6Draw(LWall, K6(Q.Id, 2, 0x5C), TEXT("X6Ring"), TEXT("X6Wall_N"), FTransform(Rq, Q.Ct), Tc, Age, 0.f, 1.f, Own, 4.2f, 0)) { M->SetVectorParameterValue(NEx, Ex); M->SetVectorParameterValue(NCn, FLinearColor(float(Q.Ct.X), float(Q.Ct.Y), float(Q.Ct.Z), 0.f)); } }
			if (UMaterialInstanceDynamic* M = X6Draw(LDust, K6(Q.Id, 3, 0x5C), TEXT("X6Dust"), TEXT("X6Dust_N"), FTransform(Rq, Q.Ct), Tc, Age, 0.f, 1.f, Own, 8.5f, 1)) { M->SetVectorParameterValue(NEx, Ex); }
			X6Lamp(K6(Q.Id, 4, 0x5C), Q.Ct + FVector(0.f, 0.f, 90.f), Tc, 72.f * FMath::Clamp((Age - 0.040f) / 0.015f, 0.f, 1.f) * FMath::Exp(-FMath::Max(Age - 0.055f, 0.f) / 0.036f), 700.f);      // 出た瞬間の白熱の山だけ（長く残すと床の全部が一色になる）
		}
		// C パネル: 床のにじむ光 → 薄い発進装置（不透明）→ 長辺の光の膜と四隅の柱（案 B）。🔴 Rb 2026-12-28 23:27: だれの物でも・だれが見ても同じ 1 つの見え = 持ち主のチームを読まない
		for (auto It = X6Pads.CreateIterator(); It; ++It)
		{
			FX6Pad& Pd = It.Value();
			if (Pd.Frame != X6Frame)   // 区画の列から消えた（4 枚目で押し出された・掃除）= 畳んで消す
			{
				if (Pd.GoneTw < 0.f) { Pd.GoneTw = Tw; Pd.EndAt = Pd.End; }
				const float U = (Tw - Pd.GoneTw) / KPadOut;
				if (U >= 1.f || Tw < Pd.GoneTw || Pd.EndAt >= 1.f) { It.RemoveCurrent(); continue; }
				Pd.End = FMath::Lerp(Pd.EndAt, 1.f, U); Pd.T += FMath::Max(float(W->GetDeltaSeconds()), 0.f);
			}
			if (!X6On(4)) { continue; }
			const float T = Pd.T, Ta = Tune::PanelArmSec;
			const float Ph = 2.f * (0.35f * T + 0.55f * ((T < Ta) ? 0.5f * T * T / Ta : T - 0.5f * Ta));   // 流れの位相（前の見えの波と同じ式 = 効き始めると速くなる）
			// 踏んだ: 加速中の機体（どちらのチームでも）が、板の上に入って来た = 機体ごとに 1 回（板から出るまで）
			//   🔴 網の監査（tools/look/cc_final/net_audit_vfxr1_panel.md §6）: ① 板の上に居る事は、見えない間も透明の間も数えておく = 後から見えた時に光らせない ② 初めて見た回りにもう板の上に居た機体（影分身が出た・途中から入った）は光らせない = 分身だけが光る事が無い
			//      ③ 手元の機体が届く前は全部 敵 = 見通しの門へ ④ 光は機体ごと（3 つまで）= 本物と分身が一緒に踏んでも同じ。灯は板に 1 つで、踏んだ所の真ん中
			if (Pd.GoneTw < 0.f)
			{
				Pd.On.RemoveAll([Tw](const FX6Ride& R) { return Tw - R.Tw > 0.25f || Tw < R.Tw || !R.P.IsValid(); });
				for (const AXGearCCPawn* P : FrPawns)
				{
					if (!P || P->bDead) { continue; }
					const FVector D = Pd.Q.UnrotateVector(P->GetActorLocation() + X5VisOff(P) - Pd.Ct);
					if (FMath::Abs(D.X) > Pd.HalfL + 40.f || FMath::Abs(D.Y) > Pd.HalfW + 20.f || D.Z > 250.f || D.Z < -60.f) { continue; }
					const FGapPawn* G = GapP.Find(P);
					if (!G || !G->bInit) { continue; }
					FX6Ride* Rd = Pd.On.FindByPredicate([P](const FX6Ride& R) { return R.P.Get() == P; });
					if (!Rd) { FX6Ride Rn; Rn.P = P; Rn.bLit = Rn.bBorn = Tw - G->InitT < 0.001f; Rd = &Pd.On[Pd.On.Add(Rn)]; }
					Rd->Tw = Tw;
					const FVector2D Hp(FMath::Clamp(float(D.X), -240.f, 240.f), FMath::Clamp(float(D.Y), -240.f, 240.f));
					if (!Rd->bLit && X6Boost(P, P == Me && P->IsPlayerControlled()))
					{
						Rd->bLit = true;
						// 🔴 N-10（net_audit_vfxr1_look.md 破り 2 の (c)）: 踏んですぐ影分身を出すと、敵の画面では分身が先に板の上へ出て、少し遅れて着く本物だけが光った = 同じ名札の機体がこの板の上で生まれた組は、だれも光らせない
						const bool bTwin = Pd.On.ContainsByPredicate([P](const FX6Ride& R) { const AXGearCCPawn* C = R.P.Get(); return R.bBorn && C && C != P && C->Team == P->Team && C->RoleIdx == P->RoleIdx && C->NameTag == P->NameTag; });
						if (bTwin) { ++NX6Ctr[3]; }
						const bool bSee = !bTwin && !P->IsLookGone() && ((!bUnkX && P->Team == Lt) || (G->SeenNext > 0.f && G->bSeen));   // N-10: 見通しの無い敵が踏んだ事を、光で教えない（板の持ち主でなく、踏んだ機体で見る = 自分の板を敵が踏む事がある）
						if (bSee)
						{
							FX6Hit* Hs = &Pd.Hit[0];
							for (FX6Hit& Q : Pd.Hit) { if (Q.T < Hs->T) { Hs = &Q; } }   // いちばん古い席
							Hs->P = P; Hs->T = Tw; Hs->At = Hp; ++NX6Ev[2];   // 🔴 N-10（破り 2）: 光は踏んだ所に残す（前は 0.35 秒 機体を追った = 透明になった敵の居場所と、分身との違いを教えた）
						}
					}
				}
			}
			float HitK = 0.f, LmK = 0.f; FVector2D LmP = FVector2D::ZeroVector; double LmW = 0.0;   // 踏んだ瞬間 = 板のまわりの床も明るくなる / 灯の強さと所
			for (const FX6Hit& Q : Pd.Hit)
			{
				const float Ha = Tw - Q.T;
				if (Ha < 0.f || Ha >= 0.8f) { continue; }
				const float In6 = FMath::Clamp(Ha / 0.03f, 0.f, 1.f), Lk = In6 * FMath::Exp(-Ha / 0.12f);
				HitK = FMath::Max(HitK, In6 * FMath::Exp(-Ha / 0.16f)); LmK = FMath::Max(LmK, Lk); LmP += Q.At * double(Lk); LmW += double(Lk);
			}
			auto HitV = [&](int32 k) { const FX6Hit& Q = Pd.Hit[k]; const float Ha = Tw - Q.T; return (Ha >= 0.f && Ha < 1.5f) ? FLinearColor(float(Q.At.X), float(Q.At.Y), Ha, 1.f) : FLinearColor(0.f, 0.f, 9.f, 0.f); };
			const FVector Sc(Pd.HalfL / 300.f, Pd.HalfW / 300.f, 1.f);
			const FVector Up = Pd.Q.GetUpVector();
			if (UMaterialInstanceDynamic* M = X6Draw(LPadFl, K6(Pd.Id, 1, 0x5B), TEXT("X5Quad"), TEXT("X6PadFloor_N"), FTransform(Pd.Q, Pd.Ct + Up * 0.6f + Pd.Q.GetForwardVector() * (60.0 * Sc.X), FVector(6.9f * Sc.X, 6.9f * Sc.Y, 1.f)), Warm6, T, Pd.End, 1.f + 0.9f * HitK, 1.f, 1.f, -2)) { M->SetScalarParameterValue(NHf, 690.f); M->SetScalarParameterValue(NPh, Ph); }
			if (UMaterialInstanceDynamic* M = X6Draw(LPad, K6(Pd.Id, 2, 0x5B), TEXT("X6Pad"), TEXT("X6Pad_N"), FTransform(Pd.Q, Pd.Ct, Sc), Warm6, T, Pd.End, 1.f, 1.f, 1.1f, 0)) { M->SetScalarParameterValue(NPh, Ph); M->SetScalarParameterValue(NArm, Pd.Arm); M->SetVectorParameterValue(NHit, HitV(0)); M->SetVectorParameterValue(NHit2, HitV(1)); M->SetVectorParameterValue(NHit3, HitV(2)); }
			if (UMaterialInstanceDynamic* M = X6Draw(LPadFx, K6(Pd.Id, 3, 0x5B), TEXT("X6PadFx"), TEXT("X6PadFx_N"), FTransform(Pd.Q, Pd.Ct, Sc), Warm6, T, Pd.End, 1.f, 1.f, 8.5f, 0)) { M->SetScalarParameterValue(NPh, Ph); }
			if (LmK > 0.012f && LmW > 1.e-4) { X6Lamp(K6(Pd.Id, 4, 0x5B), Pd.Ct + Pd.Q.RotateVector(FVector(LmP.X / LmW, LmP.Y / LmW, 22.f)), FLinearColor(1.f, 0.82f, 0.60f), 46.f * LmK, 420.f, 0.f); }
		}
	}
	else { X6Gates.Reset(); }
	if (NX6Draw > 0 && (Tw - X6LogT >= 10.f || Tw < X6LogT))
	{
		X6LogT = Tw;
		UE_LOG(LogTemp, Warning, TEXT("[CC-X6] 本作成 1 回目の見え（xgear.CCFxR1 %d・読めた組 %d）: 描いた %d・今の部品 %d / 器 %d・器が足りない %d ｜ 構え: 弧 %d・床 %d・照り返し %d・レンズ %d ｜ 破甲: 割れ目 %d・当たり %d・床 %d ｜ 衝撃: 出た %d・壁 %d・床 %d・ほこり %d ｜ 制圧 2 倍: 弧 %d・床 %d ｜ パネル: 出た %d・装置 %d・床 %d・膜と柱 %d・踏んだ %d ｜ 尾 %d ｜ 灯 %d（上限で見送り %d）｜ 割れ目の真ん中: 見えた当たりから %d・名札から %d・写した %d ｜ 組で見送り %d・見えない当て直し %d・灯の組で見送り %d"),
		       GFxR1, X6ReadyBits, NX6Draw, X6Insts.Num(), X6Pool.Num(), NX6Full, NX6Lay[LArc], NX6Lay[LArcFl], NX6Lay[LRim], NX6Lay[LLens], NX6Lay[LCrack], NX6Lay[LHit], NX6Lay[LPool], NX6Ev[0], NX6Lay[LWall], NX6Lay[LWFl], NX6Lay[LDust], NX6Lay[LCap], NX6Lay[LCapFl],
		       NX6Ev[1], NX6Lay[LPad], NX6Lay[LPadFl], NX6Lay[LPadFx], NX6Ev[2], NX6Lay[LTail], NX6Lamp[0], NX6Lamp[1], NX6Ctr[0], NX6Ctr[1], NX6Ctr[2], NX6Ctr[3], NX6Ctr[4], NX6Ctr[5]);
	}
}
