// XGearCCCombatView6 — 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md の G1〜G36）。
//   🔴 見えだけ・網に足す物 0: 読むのは、そのクライアントに今 届いている欄（StatusBits・BeamAlly / BeamFoe・区画・壁とドローンのアクタ・味方の器の Lands / Marks）と、
//      持ち主だけに届く欄（自分の画面だけの物 = UseE・UseQ・AltLockUntil・被弾の向き）と、手元の見せ弾。規則から読む物（衝撃・レイ・回復の区画・免疫・道の上）は規則と同じ式。
//   🔴 敵の機体に付く物は見通しの門（XGearCCVfx::FoeSeen・xgear.CCVfxFoeLos）と透明の門（IsLookGone）を通す。当たり・ダメージ・機体の動き・操作は変えない。
//   口 = xgear.CCFxGap（既定 1）。0 = 一覧の時の見え（ここは何も描かない = 前の線と効果が出る）。乱数 = GapRng（試合の乱数と別の流れ）。
//   決まり（xgear-vfx-motion-rules）: 3 つの層（主・副・地）/ 溜め → 動き → 余韻 / 位置と大きさに等速を使わない / 色 = docs/92 §2（麻痺 琥珀・減速 水色・封印 紫・破甲 橙赤・回復 緑）
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCDrone.h"
#include "XGearCCWall.h"
#include "XGearCCGameState.h"
#include "XGearCCTeamState.h"
#include "XGearCCTuning.h"
#include "XGearCCSound.h"   // 🔴 段 3: 機体とスキルの調整の新しい音（見えと同じ刻み）
#include "XGearCCBoard.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ScopeExit.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36「アサルトの E スキル使用時や状態異常時に機体をかたどったもや」）:
//    もや = 機体の写し（材 /Game/XGear/VFX2/M_X2_HullFx_N・Nanite を切った粗いメッシュを面から 5〜9 cm 外へ・半透明の柄と縁）= 演出（2026-12-06 技の抜けを埋める回の「面」の層・
//    2026-12-08 tune1 段 2 の E の紫のオーラ）。0 = 状態（破甲・減速・麻痺・封印・免疫）とアサルトの E のオーラで写しを描かない（既定）/ 1 = 前（描く）。
//    ほかの写し（アサルトの Q の金・回復の区画・巡回する分身・飛んでいる相手の縁・残像・当たった所の光）と資産は前のまま。形の層（板・霜・稲妻・輪と鎖・欠片）と HUD の状態の行は前のまま
static int32 GXGearCCFxStatusShell = 0;
static FAutoConsoleVariableRef CVarXGearCCFxStatusShell(TEXT("xgear.CCFxStatusShell"), GXGearCCFxStatusShell,
	TEXT("CC tune9 段 2（docs/78 §5z-36）: 状態（破甲・減速・麻痺・封印・免疫）とアサルトの E の紫のオーラで、機体の写し（M_X2_HullFx_N = 機体の形のもや）を 0 = 描かない（既定）/ 1 = 前（描く）。見えだけ"));

namespace
{
	float GEo(float t) { t = FMath::Clamp(t, 0.f, 1.f); const float u = 1.f - t; return 1.f - u * u * u; }   // 減速（現れる）
	float GEi(float t) { t = FMath::Clamp(t, 0.f, 1.f); return t * t; }                                     // 加速（消える）
	// 🔴 r2: 免疫は珊瑚色に写り、破甲（橙赤）・赤のチームと紛れた（批評）= 白金へ
	// 🔴 r3: 免疫の白金は「灰緑の薄片・枯れ葉」に濁った（批評）= 金。減速の結晶・封印の面は明るい背景で淡く溶けた = 濃い版（D）
	const FLinearColor CStun(1.f, 0.62f, 0.12f, 1.f), CSlow(0.55f, 0.85f, 1.f, 1.f), CSeal(0.72f, 0.52f, 1.f, 1.f), CBreak(1.f, 0.52f, 0.30f, 1.f), CHeal(0.10f, 1.f, 0.32f, 1.f), CImmune(1.f, 0.82f, 0.30f, 1.f);
	const FLinearColor CSlowD(0.22f, 0.68f, 1.f, 1.f), CSealD(0.55f, 0.24f, 1.f, 1.f), CBreakH(1.8f, 0.92f, 0.50f, 1.f);
	// 🔴 r4: 破甲の板・構えの欠片は「黄土・ベージュの札」に写った（批評 r3）= 濃い橙赤（密な結晶は濃い面 + 明るい稜で読む）
	const FLinearColor CBreakP(1.25f, 0.30f, 0.08f, 1.f);
	// 🔴 r4: 封印の鎖・楔は低いカメラから「横へ伸びる薄い紫の翼」に写った（g4_c1 の下見）= 濃い紫
	const FLinearColor CSealK(0.42f, 0.10f, 0.95f, 1.f);
	// 🔴 r5: 着地を指す 5 秒の翼の灯は「麻痺の琥珀と同じ色」に読まれた（批評 r4）= 白銀
	const FLinearColor CEnergy(0.92f, 0.93f, 0.97f, 1.f);
	// 🔴 docs/78 §5z-15・§5z-17 段 2: 突進の金（白金寄り・麻痺の琥珀より白い）/ 構えの紫（赤紫寄り・封印の青い紫と分ける）/ 破甲の割れ目（色を付けない = 白に近い薄紫）
	const FLinearColor CGoldA(1.f, 0.68f, 0.14f, 1.f), CAuraP(0.30f, 0.09f, 1.f, 1.f), CBreakW(0.90f, 0.88f, 1.f, 1.f);
	const FRotator GUp(90.f, 0.f, 0.f), GDown(-90.f, 0.f, 0.f);
	uint64 GK(const void* Ptr, uint32 Slot) { return (uint64(0x47) << 56) | (uint64(GetTypeHash(Ptr)) << 12) | uint64(Slot & 0xFFF); }
	FLinearColor A1(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, A); }
	// 時間で消える物の種類
	enum EGapFx { GxSnapG = 1, GxSnapA, GxGhost, GxBlast, GxStreak, GxFall, GxDronePop, GxRoadEnd, GxRingOut, GxScanOwn, GxTick, GxScopeIn, GxScopeOut, GxLockLine,
	              GxRingBurst, GxShards, GxColumnFlash, GxCrack };   // r4: 天蓋のひび（当たった所から面に沿って走る稲妻 4 本）   // r2: 弾ける輪（カメラへ向く or 床）・飛び散る結晶の欠片・立つ光の柱
}

// 機体の写し（Nanite を切った同じメッシュ）など、メッシュを直に渡して置く版の X2Draw
UMaterialInstanceDynamic* AXGearCCCombatView::X2DrawSM(uint64 Key, UStaticMesh* Sm, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3, int32 SortPri)
{
	UMaterialInterface* Mat = X2LoadMat(MatN);
	if (!Sm || !Mat) { return nullptr; }
	FX2Inst* I = X2Insts.Find(Key);
	if (!I)
	{
		int32 Ci = -1;
		UStaticMeshComponent* Cn = X2Take(Key, MatN, Ci);
		if (!Cn || Ci < 0) { return nullptr; }
		while (X2PoolMids.Num() <= Ci) { X2PoolMids.Add(nullptr); X2PoolMat.Add(nullptr); }
		Cn->SetVisibility(true);
		I = &X2Insts.Add(Key);
		I->Comp = Ci;
	}
	UStaticMeshComponent* C = X2Pool[I->Comp];
	if (!C) { return nullptr; }
	if (C->GetStaticMesh() != Sm) { C->SetForceDisableNanite(true); C->SetStaticMesh(Sm); X2PoolMat[I->Comp] = nullptr; }   // 機体のメッシュは Nanite = 半透明の材を描けない → 切る（TeamShell と同じ）
	if (!X2PoolMids[I->Comp] || X2PoolMat[I->Comp] != Mat)
	{
		if (!X2PoolMids[I->Comp] || X2PoolMids[I->Comp]->Parent != Mat) { X2PoolMids[I->Comp] = UMaterialInstanceDynamic::Create(Mat, this); }
		X2PoolMat[I->Comp] = Mat;
		for (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, X2PoolMids[I->Comp]); }
	}
	C->SetWorldTransform(T);
	if (C->TranslucencySortPriority != SortPri) { C->SetTranslucentSortPriority(SortPri); }   // 🔴 g1 B4: 壁越しの輪郭が結晶の壁（半透明・手前）に塗られて消えた = 後に描く
	I->Frame = X2Frame;
	UMaterialInstanceDynamic* M = X2PoolMids[I->Comp];
	if (M)
	{
		M->SetVectorParameterValue(TEXT("Col"), Col);
		M->SetScalarParameterValue(TEXT("P0"), P0);
		M->SetScalarParameterValue(TEXT("P1"), P1);
		M->SetScalarParameterValue(TEXT("P2"), P2);
		M->SetScalarParameterValue(TEXT("P3"), P3);
	}
	++NX2Draw;
	return M;
}

// G15: 天蓋の面で止まった見せ弾の点（天蓋ごとに 4 つまで・古い物から上書き）
void AXGearCCCombatView::GapCanopyHit(const FVector& Pos, const FVector& Center)
{
	UWorld* W = GetWorld();
	if (!W || !XGearCCFx2::Gap(W)) { return; }
	const uint32 Ck = GetTypeHash(FIntVector(FMath::RoundToInt(Center.X / 50.0), FMath::RoundToInt(Center.Y / 50.0), FMath::RoundToInt(Center.Z / 50.0)));
	FGapCanopy& C = GapCanopies.FindOrAdd(Ck);
	if (GapCanopies.Num() > 16) { GapCanopies.Reset(); return; }
	C.Hit[C.Idx & 3] = FLinearColor(float(Pos.X), float(Pos.Y), float(Pos.Z), W->GetTimeSeconds());
	++C.Idx; ++C.Serial; ++NTn3Hit;
	// 🔴 r2: 「天蓋に当たっても面に何も起きない」（批評）= 当たった所に面の向きの弾ける輪（白熱）+ 火花
	if (GapFxs.Num() < 96)
	{
		FGapFx F; F.Kind = GxRingBurst; F.Key = GK(this, 0x800 | ((GapSeq++ * 8) & 0x7F8)); F.T0 = W->GetTimeSeconds(); F.Dur = 0.34f; F.A = Pos; F.B = (Pos - Center).GetSafeNormal(); F.F0 = 0.3f; F.F1 = 2.2f; F.Col = FLinearColor(1.f, 0.86f, 0.62f, 1.f);   // r3: 「小さな光 1 つ」= 大きく
		if (F.B.IsNearlyZero()) { F.B = FVector::UpVector; }
		GapFxs.Add(F);
	}
	XGearCCFx2::GapFx(W, TEXT("PushSpark"), Pos, (Pos - Center).Rotation(), true);
	// 🔴 r4: 「天蓋の面に波紋・ひびが出ない」（批評 r3）= 当たった所から面に沿って走るひび 4 本（0.5 秒）
	if (GapFxs.Num() < 96)
	{
		FGapFx Cr; Cr.Kind = GxCrack; Cr.Key = GK(this, 0x800 | ((GapSeq++ * 8) & 0x7F8)); Cr.T0 = W->GetTimeSeconds(); Cr.Dur = 0.50f; Cr.A = Pos; Cr.B = (Pos - Center).GetSafeNormal(); Cr.Team = int32(GapSeq % 997);
		if (Cr.B.IsNearlyZero()) { Cr.B = FVector::UpVector; }
		GapFxs.Add(Cr);
	}
	++NGap[15];
}

void AXGearCCCombatView::GapApplyCanopy(UMaterialInstanceDynamic* Md, const FVector& Center)
{
	if (!Md) { return; }
	// 🔴 g1: 既定（xgear.CCFxSet 3）で六角の殻を描くと、面が画面の 3 割近くを赤く覆った = 既定は前の線の見えのまま。殻は「波紋だけの層」（面 0・線 0.2）。xgear.CCFxSet 5 以上は素材の回のまま
	const bool bLayer = !XGearCCFx2::On2(GetWorld(), 2);
	if (bLayer) { Md->SetScalarParameterValue(TEXT("OwnK"), 0.f); }
	Md->SetScalarParameterValue(TEXT("LineK"), bLayer ? 0.2f : 1.f);   // 🔴 g1: 既定（xgear.CCFxSet 3）で六角の面が画面の 3 割近くを赤く覆った = 面を薄く（線と波紋が主）。xgear.CCFxSet 5 以上は素材の回のまま
	const uint32 Ck = GetTypeHash(FIntVector(FMath::RoundToInt(Center.X / 50.0), FMath::RoundToInt(Center.Y / 50.0), FMath::RoundToInt(Center.Z / 50.0)));
	static const TCHAR* Hn[4] = { TEXT("Hit0"), TEXT("Hit1"), TEXT("Hit2"), TEXT("Hit3") };
	if (const FGapCanopy* C = GapCanopies.Find(Ck)) { for (int32 k = 0; k < 4; ++k) { Md->SetVectorParameterValue(Hn[k], C->Hit[k]); } }
	else { for (int32 k = 0; k < 4; ++k) { Md->SetVectorParameterValue(Hn[k], FLinearColor(0.f, 0.f, 0.f, -99.f)); } }
}

// G20: 爆風の在る弾の着弾 = 範囲（半径 RadM m）を床の輪で（球の床での切り口 = 爆風の届く所そのもの）
void AXGearCCCombatView::GapBlast(const FVector& Pos, const FVector& Normal, int32 Team, float RadM)
{
	UWorld* W = GetWorld();
	if (!W || !XGearCCFx2::Gap(W) || RadM <= 0.f) { return; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FHitResult H;
	FGapFx F;
	F.Kind = GxBlast; F.Key = GK(this, 0x800 | ((GapSeq++ * 8) & 0x7F8)); F.T0 = W->GetTimeSeconds(); F.Dur = 1.0f; F.Team = Team; F.F0 = RadM;   // r2: 0.62 → 1.0 秒
	if (W->LineTraceSingleByObjectType(H, Pos + FVector(0.f, 0.f, 30.f), Pos - FVector(0.f, 0.f, RadM * 100.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCGapBlast), false)))
	{
		const float Hcm = float(Pos.Z - H.ImpactPoint.Z);
		F.A = FVector(H.ImpactPoint) + FVector(0.f, 0.f, 4.f);
		F.F1 = FMath::Sqrt(FMath::Max(0.f, FMath::Square(RadM * 100.f) - FMath::Square(FMath::Max(Hcm, 0.f)))) / 100.f;   // 床の上の切り口の半径 m
		F.B = FVector::UpVector;
	}
	else { F.A = Pos; F.F1 = RadM; F.B = Normal.IsNearlyZero() ? FVector::UpVector : Normal.GetSafeNormal(); }
	if (F.F1 < 0.4f) { return; }
	if (GapFxs.Num() < 96) { GapFxs.Add(F); }
	XGearCCFx2::GapFx(W, TEXT("BlastDust"), F.A, GUp, Team == XGearCCCfg::LocalTeam(W));
	// 🔴 r2: 「重い砲の重さが無い・破片も塵も無い」（批評）= 石の欠片 8 つが跳ねる + 2 つ目の塵 + 芯の閃き
	// r3: 2 つ目の塵は「白い煙が味方を機体ごと塗りつぶした」（批評）= 出さない
	XGearCCFx2::GapFx(W, TEXT("SkillHit"), F.A + FVector(0.f, 0.f, 30.f), GUp, Team == XGearCCCfg::LocalTeam(W));
	if (GapFxs.Num() < 96)
	{
		FGapFx S; S.Kind = GxShards; S.Key = GK(this, 0x800 | ((GapSeq++ * 8) & 0x7F8)); S.T0 = F.T0; S.Dur = 1.10f; S.A = F.A + FVector(0.f, 0.f, 20.f); S.I0 = 8; S.F0 = 430.f; S.F1 = 0.44f; S.Col = FLinearColor(0.80f, 0.77f, 0.74f, 1.f); S.Team = GapRng.RandHelper(1000);   // r4: 大きく・ゆっくり（重さ）/ r5 監査: 種が行末のコメントの中に入っていた
		GapFxs.Add(S);
	}
	++NGap[20];
}

// 🔴 外しの回（網の監査 破り 2 = N-10）: 初めて見た機体 = 影分身かもしれない。手元で数えている「いつ始まったか」（麻痺明けの免疫 5 秒・封印・破甲・減速・構えの出だし）を、
//   同じチーム・同じ役・同じ名札の機体（= 本物か、先に写した分身）から写す。前は本物にだけ免疫の印（殻・前の見えでは結晶 3 つ）が出て、分身には出ない = どれが本物かが画で分かった。
//   読むのは手元の控えだけ（網の欄は読まない・足さない）。戻す = 開発の版で xgear.CCRiVfxSkip 262144（陰性対照）
void AXGearCCCombatView::GapFirst(const AXGearCCPawn* P, FGapPawn& G, float Tw)
{
	if (!P || (XGearCCFx2::RiVfxSkip() & 262144) != 0) { return; }
	const AXGearCCPawn* X = nullptr; const FGapPawn* Sp = nullptr;
	for (const TPair<TWeakObjectPtr<const AXGearCCPawn>, FGapPawn>& It : GapP)
	{
		const AXGearCCPawn* C = It.Key.Get();
		if (!C || C == P || !It.Value.bInit || C->Team != P->Team || C->RoleIdx != P->RoleIdx || C->NameTag != P->NameTag) { continue; }
		if (!Sp || It.Value.InitT < Sp->InitT) { X = C; Sp = &It.Value; }   // 🔴 網の監査 3 巡目（気づき 1）: 元 = いちばん前から居る機体（= 本物）。前は「合った最初の 1 機」= 麻痺した古い分身を元に、新しい分身だけへ殻を付ける時が在りえた
	}
	if (Sp)
	{
		const FGapPawn& S = *Sp;
		G.ImmuneUntil = S.ImmuneUntil; G.ImmuneN = S.ImmuneN; G.BreakAt = S.BreakAt; G.SealAt = S.SealAt; G.SlowAt = S.SlowAt; G.TnAuraAt = S.TnAuraAt;
		X6First(P, G.X6, &S.X6, Tw);   // 🔴 VFX の本作成・1 回目: 構え・破甲・加速の始まりと、割れ目の真ん中
		if (X6BornCopy()) { G.X6.BornVel = S.Vel; G.X6.BornT = Tw; G.X6.BornSrc = X; }   // 🔴 網の監査 破り 1: 加速の尾の長さ = 元の機体の速さから（G.Vel・HPos は写さない = 技の当たりの判定が読む）
		// 🔴 網の監査 2 巡目: 旗の落ちと分身の生まれが同じコマに届き、分身を先に見た時は、元の控えがまだ「麻痺の中」= 空の免疫を写して、本物だけに殻が 5 秒 出た。麻痺の間は分身を出せない（XGearCCSkills）= 元が麻痺のままで分身が麻痺でないなら、麻痺はもう明けている
		if ((S.Status & 1) != 0 && (P->StatusBits & 1) == 0 && S.InitT < Tw - 1.f && Tw - S.StunAt > 0.2f) { G.ImmuneUntil = Tw + XGearCC::Skill::StunImmuneSec; G.ImmuneN = 3; }   // 4 巡目の気づき 1: いま麻痺したばかりの本物（分身の方が先に生まれた）・途中から入って初めて見た本物では、分身に殻を付けない
#if !UE_BUILD_SHIPPING
		if (Tw < G.ImmuneUntil) { UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 初めて見た機体へ麻痺明けの免疫を写した: %s（名札 %s・チーム %d）残り %.2f 秒 ｜ 写した元 %s"), *P->GetName(), *P->NameTag, int32(P->Team), G.ImmuneUntil - Tw, *X->GetName()); }
#endif
	}
	else { X6First(P, G.X6, nullptr, Tw); }
}
void AXGearCCCombatView::TickGap(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_Gap);
	UWorld* W = GetWorld();
	if (!W || !XGearCCFx2::Gap(W) || !X2Ready())
	{
		bGapOwnOff = false;
		if (GapP.Num() > 0 || GapFxs.Num() > 0) { GapP.Reset(); GapFxs.Reset(); GapDrones.Reset(); GapWalls.Reset(); GapRoads.Reset(); GapRays.Reset(); GapLands.Reset(); GapPings.Reset(); GapFieldSeen.Reset(); }
		return;
	}
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (!GS) { return; }
	using namespace XGearCC;
	const float Tw = W->GetTimeSeconds(), NowS = GS->Now();
	const bool bTn = XGearCCFx2::TuneLook(W) && TuneReady();   // 🔴 docs/78 §5z-15・§5z-17 段 2
	if (bTn)
	{
		static float TnLastLog = -99.f;
		if (Tw - TnLastLog >= 10.f || Tw < TnLastLog)
		{
			TnLastLog = Tw;
			UE_LOG(LogTemp, Warning, TEXT("[CC-TUNEFX] tune3 の見え（xgear.CCFxTune3 %d・加速パネルの案 %d）描いた回り: ドームの柄の切り替え + 稲妻 + 当たりの光 %d・加速パネル 案 A %d・案 B %d ｜ ドームの面で止まった見せ弾 %d 発"), XGearCCFx2::Tune3Look(GetWorld()) ? 1 : 0, XGearCCFx2::PanelLook(GetWorld()), NTn3[0], NTn3[1], NTn3[2], NTn3Hit);
			UE_LOG(LogTemp, Warning, TEXT("[CC-TUNEFX] 段 2 の見え（xgear.CCFxTune 1）描いた回り: 突進の金 %d・構えの紫 %d・加速中 %d・低空の切り替え %d・分身の巡回 %d・輪の幕 %d ｜ 回復 %d・ドーム %d・予告 %d・パネル %d ｜ 光の壁 %d・破甲の割れ目 %d"),
			       NTn[0], NTn[1], NTn[2], NTn[3], NTn[4], NTn[5], NTn[6], NTn[7], NTn[8], NTn[9], NTn[10], NTn[11]);
		}
	}
	const AXGearCCTeamState* TsTn = bTn ? AXGearCCTeamState::Get(W, XGearCCCfg::LocalTeam(W)) : nullptr;
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	const bool bUnk6 = XGearCCCfg::LocalUnknown(W);   // 🔴 RI1 段 3（C-458）
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	AXGearCCPawn* Me = nullptr;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); Me = Cast<AXGearCCPawn>(PC->GetPawn()); }
	static IConsoleVariable* CvLos = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCVfxFoeLos"));
	const bool bLosOn = !CvLos || CvLos->GetInt() != 0;
	FCollisionObjectQueryParams ObjS;
	ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams QS(SCENE_QUERY_STAT(XGearCCGapFloor), false);
	auto FloorZ = [&](const FVector& P, float DownCm, float& OutZ) -> bool
	{
		FHitResult H;
		if (W->LineTraceSingleByObjectType(H, P + FVector(0.f, 0.f, 60.f), P - FVector(0.f, 0.f, DownCm), ObjS, QS)) { OutZ = float(H.ImpactPoint.Z); return true; }
		OutZ = float(P.Z) - 60.f; return false;
	};
	auto Seen = [&](const AXGearCCPawn* Q, FGapPawn& G) -> bool
	{
		if (Q) { XGearCCCfg::NoMeNote(W, 8, Q->Team, !bUnk6 && Q->Team == Lt); }
		if (!Q || (!bUnk6 && Q->Team == Lt)) { return true; }
		if (Tw >= G.SeenNext) { G.SeenNext = Tw + 0.2f; const bool bS = XGearCCVfx::FoeSeen(W, Q, Lt); if (bS) { ++GapFoeSeenN; } else { ++GapFoeHiddenN; } G.bSeen = bS || !bLosOn; }
		return G.bSeen;
	};
	auto Every = [&](float& Next, float Gap) -> bool { if (Tw < Next) { return false; } Next = Tw + Gap * (0.85f + 0.3f * GapRng.FRand()); return true; };
	// 🔴 外しの回（網の監査 5 巡目 気づき 1 = N-10）: bStateFx が true の間に足す物 = 「状態が替わった瞬間」の飾り。本物と分身の 3 機へ同時に出るはずの物 = 混んだ時に一部の機体だけに出ないように、
	//   ① 部品は状態の印の席を使う（鍵の X2StateBit → X2Take）② この列も、ほかの飾りの 96 より 32 多く入る
	bool bStateFx = false;
	auto AddFx = [&](const FGapFx& F) { if (GapFxs.Num() < (bStateFx ? 128 : 96)) { GapFxs.Add(F); } else if (bStateFx) { ++GapStateDrop; } };
	auto NewKey = [&]() { return GK(this, 0x800 | ((GapSeq++ * 8) & 0x7F8)) | (bStateFx ? X2StateBit : 0ull); };   // 効果ごとに 8 つ（中で +1〜+7 を使う）
	auto FaceZ = [](const FVector& Dir) { return FRotationMatrix::MakeFromZ(Dir.IsNearlyZero() ? FVector::UpVector : Dir.GetSafeNormal()).Rotator(); };
	// 帯（DrawX2Beam は 30 cm より短いと描かない = スコープの筋が描かれなかった）= 短い帯もそのまま置く
	// r2 の下見: 白み（Sat）を毎回渡す = 前は渡さず、帯の芯が白く飛んだ（ドローンの爪が白い結晶の壁に溶けた）+ 池の部品の前の使い手の Sat が残った
	auto Strip = [&](uint64 Key, const FVector& A, const FVector& B, const FLinearColor& C, float WCm, float Mode, float Pw, float Sat = 0.f)
	{
		const FVector D = B - A; const float L = float(D.Size());
		if (L < 1.f) { return; }
		if (UMaterialInstanceDynamic* Mx = X2Draw(Key, TEXT("Ribbon"), TEXT("Beam_N"), FTransform(D.Rotation(), A, FVector(L / 100.f, WCm / 100.f, 1.f)), C, FMath::Max(L, 100.f), Mode, Pw, 0.f)) { Mx->SetScalarParameterValue(TEXT("Sat"), Sat); }
	};
	// ── r2（批評 1 ラウンド目: 遠くで「色むら」・線 1 本・ぷつりと消える）の部品 ──
	// 稲妻 = A → B を N 個の折れ目で（振れ Amp cm・Seed ごとに形が替わる）。帯は芯の明るい一本（Beam の P1 = 2）
	auto Bolt = [&](uint64 Key, const FVector& A, const FVector& B, const FLinearColor& C, float WCm, int32 N, float Amp, float Seed, float BSat = 0.35f)
	{
		const FVector D = B - A; const float L = float(D.Size());
		if (L < 5.f) { return; }
		const FVector Dn = D / L;
		FVector Sd = FVector::CrossProduct(Dn, (CamP - A).GetSafeNormal()).GetSafeNormal();
		if (Sd.IsNearlyZero()) { Sd = FVector::CrossProduct(Dn, FVector::UpVector).GetSafeNormal(); }
		FVector Pv = A;
		for (int32 k = 1; k <= N; ++k)
		{
			const float U = float(k) / float(N);
			const float J = (k == N) ? 0.f : (FMath::Frac(FMath::Sin(float(k) * 12.9898f + Seed * 78.233f) * 43758.5f) - 0.5f) * 2.f * Amp;
			const FVector Cu = A + D * U + Sd * J;
			Strip(Key + uint64(k - 1), Pv, Cu, C, WCm, 2.f, 1.f, BSat);
			Pv = Cu;
		}
	};
	// r3: 索敵の波 = 床から立つ光の杭 24 本の輪（半径 RadCm・K = 0〜1 で低くなり薄れる）。杭の幅はカメラからの距離で補う（遠くの輪も線 1 本にしない）
	auto ScanPickets = [&](uint64 Key0, const FVector& Ct, float RadCm, float K, const FLinearColor& C)
	{
		const float Hp = 30.f + 150.f * (1.f - K) * (1.f - K);
		for (int32 k = 0; k < 24; ++k)
		{
			const float An = float(k) * (PI / 12.f) + 0.13f;
			const FVector Bp = Ct + FVector(FMath::Cos(An) * RadCm, FMath::Sin(An) * RadCm, 0.f);
			const float Szp = FMath::Clamp(float(FVector::Dist(CamP, Bp)) / 800.f, 1.f, 3.f);
			Strip(Key0 + uint64(k), Bp, Bp + FVector(0.f, 0.f, Hp), FLinearColor(C.R * 0.55f, C.G * 0.55f, C.B * 0.55f, 0.95f * (1.f - K * K)), 18.f * Szp, 2.f, 1.f, 0.85f);   // r3: 濃い色（明るい背景で淡く溶けた）
		}
	};
	// 鎖 = A → B に密な結晶の節 N 個（向きは鎖に沿う）+ 間を通る細い光の帯（明るい背景でも節の濃い色で読める）。鍵 = Key + 0〜N（帯 = Key + N）
	auto Chain = [&](uint64 Key, const FVector& A, const FVector& B, int32 N, float Size, const FLinearColor& C, float Al)
	{
		const FVector D = B - A;
		if (D.SizeSquared() < 25.f) { return; }
		const FRotator Rd = D.Rotation();
		for (int32 k = 0; k < N; ++k)
		{
			const float U = (float(k) + 0.5f) / float(N);
			X2Draw(Key + uint64(k), (k & 1) ? TEXT("Crystal_1") : TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(Rd.Pitch, Rd.Yaw, float(k) * 45.f), A + D * U, FVector(0.42f, 0.55f, 0.55f) * Size), A1(C, Al));
		}
		Strip(Key + uint64(N), A, B, A1(C, 0.8f * Al), 6.f * Size, 2.f, 1.f, 0.85f);
	};
	// 弾ける輪（Nrm = 0 ならカメラへ向く）: R0 → R1 m を Dur 秒で（減速して広がり、加速して消える）
	auto Burst = [&](const FVector& At, const FVector& Nrm, float R0, float R1, float Dur, const FLinearColor& C)
	{
		FGapFx Fx; Fx.Kind = GxRingBurst; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = Dur; Fx.A = At; Fx.B = Nrm; Fx.F0 = R0; Fx.F1 = R1; Fx.Col = C; AddFx(Fx);
	};
	// 飛び散る結晶の欠片 N 個（外と上へ・重力で落ちる・回る・縮んで消える）= 割れた・切れたの余韻
	//   Near = 仮の見えで、カメラの近くの縮みの下限（0 = 決まりのまま。自機のすぐ上で割れる物は、縮みすぎて見えなかった）・Off = 真ん中から何 cm 外で始まるか（0 = 1 点から = 出だしに「とげの束」に見える）
	auto Shards = [&](const FVector& At, int32 N, float SpeedCm, float Size, float Dur, const FLinearColor& C, float Near = 0.f, float Off = 0.f, float Drag = 0.f)
	{
		FGapFx Fx; Fx.Kind = GxShards; Fx.C.X = Near; Fx.C.Y = Off; Fx.C.Z = Drag; if (Drag > 0.f) { Fx.B = CamR.Vector(); } Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = Dur; Fx.A = At; Fx.I0 = FMath::Clamp(N, 1, 8); Fx.F0 = SpeedCm; Fx.F1 = Size; Fx.Col = C; Fx.Team = GapRng.RandHelper(1000); AddFx(Fx);
	};
	// 立つ光の柱（At から上へ H m・減速して伸び、加速して消える）
	auto ColumnFlash = [&](const FVector& At, float WM, float HM, float Dur, const FLinearColor& C)
	{
		FGapFx Fx; Fx.Kind = GxColumnFlash; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = Dur; Fx.A = At; Fx.F0 = WM; Fx.F1 = HM; Fx.Col = C; AddFx(Fx);
	};
	(void)ColumnFlash;   // r4: ドローンの出の光の柱を外した（今は使う所が無い・部品は残す）
	// ════ 🔴 VFX の外しの回（docs/96 §6.22・docs/78 §5z-79・Rb 2026-12-28・口 xgear.CCFxPlain）: 仮の見えの部品 ════
	//   使う物 = 在る網（輪・筒・帯・なめらかな半球・楕円体）と在る材だけ。菱形・とがった結晶・三角の板は使わない。1 つの物に 1〜2 層。0 = 前の見え（下の枝がそのまま通る）
	const bool bPl = XGearCCFx2::Plain(W);
	// 囲む細い帯の輪（薄い筒に塗りの帯 = 暗い縁 + 明るい芯 = 白い床の前でも暗い地でも読める）。Ct = 帯の真ん中・R = 傾き・HCm = 帯の幅
	auto Belt = [&](uint64 Key, const FVector& Ct, const FRotator& R, float RCm, float HCm, const FLinearColor& C, float Core = 1.7f)
	{
		X2Draw(Key, TEXT("Tube"), TEXT("ThreadFlat_N"), FTransform(R, Ct - R.RotateVector(FVector(0.f, 0.f, HCm * 0.5f)), FVector(RCm / 100.f, RCm / 100.f, HCm / 100.f)), C, 0.f, 0.f, Core, 0.f);
	};
	// カメラへ向く塗りの線（Tp = 1 で両端を細く）
	auto LineT = [&](uint64 Key, const FVector& A, const FVector& B, const FLinearColor& C, float WCm, float Tp = 0.f, float Core = 1.7f)
	{
		const FVector D = B - A; const float L = float(D.Size());
		if (L < 1.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(L / 100.f, WCm / 100.f, 1.f)), C, FMath::Max(L, 100.f), Tp, Core, 0.f);
	};
	// 🔴 直し 1 回目（批評役 r1）: 弧に切れる帯の輪（材 PlBelt）。Nar = 弧の数（0 = 切れ目なし）・Ty = 0 端のやわらかい弧 / 1.x 先が太く尾が細る弧 / 2.x ちらつく途切れ・Fill = 弧の埋まり
	auto BeltA = [&](uint64 Key, const FVector& Ct, const FRotator& R, float RCm, float HCm, const FLinearColor& C, float Core, float Nar, float Ty, float Fill)
	{
		X2Draw(Key, TEXT("Tube"), TEXT("PlBelt_N"), FTransform(R, Ct - R.RotateVector(FVector(0.f, 0.f, HCm * 0.5f)), FVector(RCm / 100.f, RCm / 100.f, HCm / 100.f)), C, Nar, Ty, Core, Fill);
	};
	// 尾 → 先 の筋（材 PlLine・カメラへ向く）: 先が太く明るく丸い・尾へ細く消える = 止まった画でも進む向きが読める
	auto Comet = [&](uint64 Key, const FVector& Tl, const FVector& Hd, const FLinearColor& C, float WCm, float Core = 2.2f, float Rim = 0.22f)
	{
		const FVector D = Hd - Tl; const float L = float(D.Size());
		if (L < 1.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("PlLine_N"), FTransform(D.Rotation(), Tl, FVector(L / 100.f, WCm / 100.f, 1.f)), C, Rim, FMath::Clamp(WCm * 0.5f / L, 0.02f, 0.45f), Core, 0.f);
	};
	// 塗りの稲妻 = 折れ線（節ごとに 1 本の塗りの線）。前の光の帯（Bolt）は明るい床の前で淡いクリーム色に溶けた
	auto BoltT = [&](uint64 Key, const FVector& A, const FVector& B, const FLinearColor& C, float WCm, int32 N, float Amp, float Seed)
	{
		const FVector D = B - A; const float L = float(D.Size());
		if (L < 5.f) { return; }
		const FVector Dn = D / L;
		FVector Sd = FVector::CrossProduct(Dn, (CamP - A).GetSafeNormal()).GetSafeNormal();
		if (Sd.IsNearlyZero()) { Sd = FVector::CrossProduct(Dn, FVector::UpVector).GetSafeNormal(); }
		FVector Pv = A;
		for (int32 k = 1; k <= N; ++k)
		{
			const float U = float(k) / float(N);
			const float J = (k == N) ? 0.f : (((k & 1) ? 1.f : -1.f) * (0.45f + 0.55f * FMath::Frac(FMath::Sin(float(k) * 12.9898f + Seed * 78.233f) * 43758.5f))) * Amp;
			const FVector Cu = A + D * U + Sd * J;
			LineT(Key + uint64(k - 1), Pv, Cu, C, WCm, 0.f, 2.6f);
			Pv = Cu;
		}
	};
	// 🔴 r4: 自機に付ける印は画面の位置から置く（批評 r3: 船体の上 22 cm・翼の外 30 cm の灯は、追いカメラ〔アーム 3 m・ピッチ −8°〕から地平の高さ =
	//   照準の真上・遠くの味方の横に写り、「どの機体にも付かず遠くに浮く結晶」に読まれた）。画面の割合（Fx 左 0 → 右 1・Fy 上 0 → 下 1）の視線と、
	//   自機の船体の上面の高さの水平面の交わる所に置く = その視線で面より手前は船体より上 = 自機の陰に隠れない。外れた時（壁でカメラが寄った等）は前の置き方
	float OwnFov = 88.f; FVector2D OwnVp(1600.f, 900.f);
	if (APlayerController* PCo = W->GetFirstPlayerController()) { if (PCo->PlayerCameraManager) { OwnFov = PCo->PlayerCameraManager->GetFOVAngle(); } }
	if (GEngine && GEngine->GameViewport) { GEngine->GameViewport->GetViewportSize(OwnVp); }
	const FVector OwnCF = CamR.Vector(), OwnCR = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y), OwnCU = FRotationMatrix(CamR).GetUnitAxis(EAxis::Z);
	const float OwnTan = FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(OwnFov, 30.f, 150.f) * 0.5f));
	const float OwnAsp = (OwnVp.X > 1.f) ? float(OwnVp.Y / OwnVp.X) : 0.5625f;
	auto OwnRay = [&](float Fx, float Fy) -> FVector { return (OwnCF + OwnCR * ((Fx * 2.f - 1.f) * OwnTan) + OwnCU * ((1.f - Fy * 2.f) * OwnTan * OwnAsp)).GetSafeNormal(); };
	// r4c: 視線と自機の当たりの箱（向きの付いた箱）の交わる所（入る所）
	auto OwnBox = [&](const FVector& D, FVector& Out) -> bool
	{
		if (!Me || !Me->Hull) { return false; }
		const FTransform Ht = Me->Hull->GetComponentTransform();
		const FVector Eb = FVector(Me->Hull->GetUnscaledBoxExtent());
		const FVector Ol = Ht.InverseTransformPosition(CamP), Dl = Ht.InverseTransformVector(D);
		float T0 = -1e9f, T1 = 1e9f;
		for (int32 ax = 0; ax < 3; ++ax)
		{
			const float o = float(Ol[ax]), d = float(Dl[ax]), e = float(Eb[ax]);
			if (FMath::Abs(d) < 1e-6f) { if (o < -e || o > e) { return false; } continue; }
			float ta = (-e - o) / d, tb = (e - o) / d;
			if (ta > tb) { Swap(ta, tb); }
			T0 = FMath::Max(T0, ta); T1 = FMath::Min(T1, tb);
			if (T0 > T1) { return false; }
		}
		if (T0 < 20.f) { return false; }
		Out = CamP + D * (T0 - 8.f);
		return true;
	};
	auto OwnAt = [&](float Fx, float Fy, const FVector& Fallback) -> FVector
	{
		if (!Me) { return Fallback; }
		const FVector Ex = Me->Hull ? FVector(Me->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
		const float Zp = FMath::Min(float(Me->GetActorLocation().Z + Ex.Z * 0.55), float(CamP.Z) - 20.f);
		const FVector D = OwnRay(Fx, Fy);
		{ FVector Hb; if (OwnBox(D, Hb)) { ++GapOwnAtHit; return Hb; } }
		if (D.Z > -0.03f) { ++GapOwnAtMiss; return Fallback; }
		const float T = (Zp - float(CamP.Z)) / float(D.Z);
		if (T < 40.f || T > 1200.f) { ++GapOwnAtMiss; return Fallback; }
		++GapOwnAtHit;
		return CamP + D * T;
	};
	// 🔴 r4b: 画面の割合の決め打ちは機体の大きさで外れた（突撃の小さい機体 = 翼の外の床に大きな板）= 自機の当たりの箱（≈ 見えの大きさ）の 8 隅を画面へ写した範囲の割合で置く
	float OwnX0 = 0.3f, OwnX1 = 0.7f, OwnY0 = 0.55f, OwnY1 = 0.95f; bool bOwnRect = false;
	if (Me && Me->Hull)
	{
		const FTransform Ht = Me->Hull->GetComponentTransform();
		const FVector Eb = FVector(Me->Hull->GetUnscaledBoxExtent());
		float X0 = 1e9f, X1 = -1e9f, Y0 = 1e9f, Y1 = -1e9f; int32 Nv = 0;
		for (int32 c = 0; c < 8; ++c)
		{
			const FVector Lc((c & 1) ? Eb.X : -Eb.X, (c & 2) ? Eb.Y : -Eb.Y, (c & 4) ? Eb.Z : -Eb.Z);
			const FVector V = Ht.TransformPosition(Lc) - CamP;
			const float Df = float(FVector::DotProduct(V, OwnCF));
			if (Df < 10.f) { continue; }
			const float Sx = 0.5f + 0.5f * float(FVector::DotProduct(V, OwnCR)) / Df / OwnTan;
			const float Sy = 0.5f - 0.5f * float(FVector::DotProduct(V, OwnCU)) / Df / (OwnTan * OwnAsp);
			X0 = FMath::Min(X0, Sx); X1 = FMath::Max(X1, Sx); Y0 = FMath::Min(Y0, Sy); Y1 = FMath::Max(Y1, Sy); ++Nv;
		}
		if (Nv >= 4)
		{
			OwnX0 = FMath::Clamp(X0, 0.f, 1.f); OwnX1 = FMath::Clamp(X1, 0.f, 1.f); OwnY0 = FMath::Clamp(Y0, 0.f, 1.f); OwnY1 = FMath::Clamp(Y1, 0.f, 1.f);
			bOwnRect = (OwnX1 - OwnX0) > 0.05f && (OwnY1 - OwnY0) > 0.05f;
		}
	}
	auto OwnOn = [&](float Ax, float Ay, const FVector& Fallback) -> FVector
	{
		if (!bOwnRect) { ++GapOwnAtMiss; return Fallback; }
		// 範囲の隅は箱の外（何も無い所）= 当たるまで範囲の中心へ 25% ずつ寄せる
		for (int32 i = 0; i < 4; ++i)
		{
			const float Kf = 1.f - 0.25f * float(i);
			FVector Hb;
			if (OwnBox(OwnRay(FMath::Lerp(OwnX0, OwnX1, 0.5f + (Ax - 0.5f) * Kf), FMath::Lerp(OwnY0, OwnY1, 0.5f + (Ay - 0.5f) * Kf)), Hb)) { ++GapOwnAtHit; return Hb; }
		}
		return OwnAt(FMath::Lerp(OwnX0, OwnX1, Ax), FMath::Lerp(OwnY0, OwnY1, Ay), Fallback);
	};
	// 自機の印の大きさ = カメラからの距離で補う（2.6 m で 1・近いほど小さく）
	auto OwnSz = [&](const FVector& At) -> float { return FMath::Clamp(float(FVector::Dist(CamP, At)) / 260.f, 0.45f, 1.3f); };
	// 自機のビームの根元（船体の上・照準の下）と、自機に当たるビームの先 = 自機からの差（前の置き方の帯の描き手 XGearCCCombatView.cpp も読む）
	bGapOwnOff = false;
	if (Me && !Me->bDead)
	{
		const FVector Mo = Me->GetActorLocation();
		GapOwnOff[0] = OwnOn(0.5f, 0.30f, Mo + FVector(0.f, 0.f, 40.f)) - Mo;
		GapOwnOff[1] = OwnOn(0.5f, 0.24f, Mo + FVector(0.f, 0.f, 25.f)) - Mo;   // r5: 船体の前の上（近い所で太い帯の端が機体の芯を覆った）
		bGapOwnOff = true;
	}

	// r5 仕上げ: 自機から出すビームの根元の輪（GK 11 / 16）は追いカメラの近くで「丸い光の玉」に写った（批評 r5）= 自機では出さない・自機の霜は小さく
	// r5 仕上げ 2: 自機から出す帯の根元はカメラの近くで「照準の真下に居座る光の塊」に写った（敵役）= 自機の帯は細く（麻痺 = ここ・回復 = XGearCCCombatView.cpp）
	bool bBeamOnMe = false;   // r5: 相手のスタンの帯が自機に当たっている（自機の被弾の弾けを重ねない = 批評 r4「麻痺に水色の欠片が混ざる」）
	// ════ 機体ごと: 状態（G7 G8 G11 G13 G24 G25）・ビーム（G1 G9 G10 G23 G26）・突進（G16）・技の当たり（G14）・飛行（G30）・道の上（G28）・回復の区画の中（G27）・制圧 × 2（G18）════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Pawn);
		for (AXGearCCPawn* P : FrPawns) { if (P) { GapP.FindOrAdd(P); } }   // 🔴 先に全部作る（ループの中で足すと TMap の中身が動き、持っている参照が切れる）
		for (AXGearCCPawn* P : FrPawns)
		{
			if (!P) { continue; }
			FGapPawn& G = *GapP.Find(P);
			const FVector Pos = P->GetActorLocation();
			if (!G.bInit) { G.bInit = true; G.InitT = Tw; G.Status = P->StatusBits; G.BeamA = P->BeamAlly; G.BeamF = P->BeamFoe; G.LastPos = Pos; G.LastT = Tw; GapFirst(P, G, Tw); X5RimeFirst(P, G, Tw); continue; }
			// 速さ（位置の差・0.05 秒の窓 = 30 /s で届く他機の姿でも跳ねで誤らない）
			if (Tw - G.LastT >= 0.05f)
			{
				const FVector V = (Pos - G.LastPos) / FMath::Max(Tw - G.LastT, 0.001f);
				G.Vel = (FVector::DistSquared(Pos, G.LastPos) > FMath::Square(1400.f)) ? FVector::ZeroVector : V;   // 14 m の跳び = 置き直し・復帰
				G.LastPos = Pos; G.LastT = Tw;
				G.HPos[G.HI % 6] = Pos; G.HT[G.HI % 6] = Tw; ++G.HI;   // r4: 0.3 秒の位置の履歴（技の当たりの判定 = 押し出される前の位置）
			}
			const bool bGone = P->bDead || P->IsLookGone() || !P->Body || !P->Body->GetStaticMesh();
			const bool bAlly = !bUnk6 && P->Team == Lt;
			const bool bOwn = (P == Me) && P->IsPlayerControlled();
			const uint16 St = bGone ? uint16(0) : P->StatusBits;   // 🔴 RI1 段 2: 旗は uint16（下の 8 ビットの読みは前と同じ）
			const uint8 Up = uint8(St & ~G.Status), Dn = uint8(G.Status & ~St);
			if (Up & 8) { G.BreakAt = Tw; }
			if (Up & 1) { G.StunAt = Tw; }
			if (Up & 4) { G.SealAt = Tw; }
			if ((Up & (2 | 128)) != 0 && (G.Status & (2 | 128)) == 0) { G.SlowAt = Tw; }   // 🔴 RI1 段 2: 杭の減速（128）も同じ印（口 0 = 前と同じ）
			G.PopBits = Up;   // この刻みで付いた状態（見えていなければ弾けは出さない）
			const bool bVis = !bGone && Seen(P, G);
			if (Tw >= G.FloorNext && !bGone) { G.FloorNext = Tw + 0.15f; float Fz = 0.f; G.bFloor = FloorZ(Pos, 2400.f, Fz); G.FloorZ = Fz; }
			const FVector Feet(Pos.X, Pos.Y, G.FloorZ + 6.f);
			const float HeightM = float(Pos.Z - G.FloorZ) / 100.f;
			// 船体の大きさ（当たりの箱・半分 cm）と向き = 状態の欠片を船体に付けて置く
			const FVector Ext = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
			const float Rh = FMath::Max(Ext.X, Ext.Y);
			const FQuat Yq = FRotator(0.f, P->GetActorRotation().Yaw, 0.f).Quaternion();
			// 🔴 r2 の下見: 状態の欠片は 9〜16 m の相手で数画素だった = カメラからの距離で大きさを補う（8 m で 1・遠いほど大きく・最大 2.4 倍）。自機は 1
			const float Sz = bOwn ? 1.f : FMath::Clamp(float(FVector::Dist(CamP, Pos)) / 800.f, 1.f, 2.4f);
			// G24 麻痺が切れる（規則: 麻痺が切れた瞬間に 5 秒の免疫 = XGearCCSkills の StunImmuneSec）
			//   r2: 「橙が抜けて火花が数本」（批評）= 琥珀の欠片が外へ弾け飛ぶ + 弾ける輪 + すぐ白金の膜が閃く（免疫の出）
			if ((Dn & 1) && !P->bDead)
			{
				G.ImmuneUntil = Tw + Skill::StunImmuneSec;
				G.ImmuneN = 3;
				G.bImmLog = false;
				if (bVis)
				{
					XGearCCFx2::GapFx(W, TEXT("StunRelease"), Pos + FVector(0.f, 0.f, 30.f), GUp, !bAlly);
					bStateFx = true;
					Shards(Pos + FVector(0.f, 0.f, Ext.Z + 30.f), 6, 420.f, 0.30f, 0.65f, CStun);
					if (!bOwn) { Burst(Pos + FVector(0.f, 0.f, 40.f), FVector::ZeroVector, Rh / 100.f * 0.6f, Rh / 100.f * 1.9f, 0.34f, A1(CStun, 1.f)); }   // r3: 自機は「画面の全幅を囲む細い黄色の輪」になった（批評）
					bStateFx = false;
					++NGap[24];
				}
			}
			G.Status = St;
			// 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 1）: 場で遅い機体 = 船体の形に沿って霜が広がり、縁から小さな氷が生える（前の青緑の欠片 5 本・滴・霜の粒・足元の輪は出さない）。麻痺の間は前と同じに出さない
			//   🔴 網の監査 2 巡目 気づき 1: 霜の状態だけは、透明の間も旗のまま進める（描くのは bVis で止まる）。前は透明の間の旗を 0 と読み、透明が解けた本物だけ霜が 0 から伸び直した = 分身と見分けられた
			const uint16 RimeSt = (XGearCCFx2::RiVfxSkip() & 131072) != 0 ? St : (P->bDead ? uint16(0) : P->StatusBits);   // 131072 = 前の作り（陰性対照・開発の版だけ）
			const bool bRime = DrawX5Rime(P, G, (RimeSt & 128) != 0 && !(RimeSt & 1), bVis, bOwn, Tw, CamP);
			X6LateAdd(P, bVis, bOwn);   // 🔴 VFX の本作成・1 回目: 構え・破甲・加速の尾（XGearCCCombatView10.cpp の X6PawnTick）= 全員の刻みとカメラの後に置く
			const bool bR1A = X6On(1), bR1C = X6On(4);           // 新しい見えで受け持った = 下の前の見えは描かない
			if (bVis)
			{
				const FTransform Bt = P->Body->GetComponentTransform();
				UStaticMesh* Bm = P->Body->GetStaticMesh();
				const float OwnK = bOwn ? 0.5f : 1.f;   // 🔴 g1: 自機は追いカメラの近く = 機体を状態の色で覆った（減速の水色）= 半分に
				const uint8 Pop = G.PopBits;   // 付いた瞬間
				// G7 破甲 = 橙赤のひび（面）+ 🔴 r2 剥がれて浮く装甲の板 4 枚（船体の外・ゆっくり回る = 遠くでも形が変わって読める）+ 剥がれた瞬間の欠片 + 昇る火の粉
				if (St & 8)
				{
					const float Ag = Tw - G.BreakAt;
					// 🔴 外しの回 18: 機体の表面の割れ目の光だけを出す（白い線 + 焦げた暗い縁・当たった所から広がる・ゆっくり明滅）。飛ぶ結晶も、機体をかたどるもや（tune9 で切った物）も出さない
					if (bR1A) {} else   // 🔴 VFX の本作成・1 回目: 割れ目は X6PawnTick が描く
					if (bPl) { X2DrawSM(GK(P, 1), Bm, TEXT("HullLine_N"), Bt, CBreakW, float(Bt.GetScale3D().X), 0.f, bOwn ? 0.85f : 1.f, GEo(Ag / 0.25f)); XGearCCFx2::PlainNote(18); }
					else if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 1), Bm, TEXT("HullFx_N"), Bt, bTn ? CBreakW : CBreak, 0.f, bTn ? 9.f : 0.f, (bTn ? 0.85f : 0.70f) * OwnK, GEo(Ag / 0.25f));   // r4: 相手の赤を残す
					if (bTn) { ++NTn[11]; }
					if (!bOwn)   // 🔴 段 2: 浮く板は色を付けない（Ric「相手が金色になる」= 白に近い薄紫）
					{
						const float Pk = GEo(Ag / 0.35f);   // 剥がれる（減速）
						const float Fl7 = bTn ? FMath::Clamp(Ag / 0.7f, 0.f, 1.f) : 0.f;   // 批評 r2・敵役: 段 2 = はがれて落ちる（浮いたままは砂利に見えた）

						for (int32 k = 0; k < 4 && Fl7 < 1.f && !bPl; ++k)
						{
							const float An = float(k) * 1.5708f + 0.6f + 0.22f * FMath::Sin(Tw * 0.9f + float(k));
							const FVector Lo(FMath::Cos(An) * (Ext.X * 0.86f + 16.f * Pk * Sz), FMath::Sin(An) * (Ext.Y * 0.92f + 16.f * Pk * Sz), Ext.Z * 0.55f + 10.f * Pk * Sz + 6.f * FMath::Sin(Tw * 2.1f + float(k) * 1.7f));   // r4: 船体の縁（機体を覆わない）   // r3: 船体に近く（照準の周りまで散った）
							const FRotator Pr(25.f * FMath::Sin(Tw * 1.3f + float(k)), FMath::RadiansToDegrees(An) + float(P->GetActorRotation().Yaw) + 90.f, 35.f + 22.f * FMath::Sin(Tw * 1.7f + float(k) * 2.f));
							X2Draw(GK(P, 80 + k), (k & 1) ? TEXT("Crystal_3") : TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(Pr, Pos + Yq.RotateVector(Lo * (1.f + 0.8f * Fl7)) - FVector(0.f, 0.f, 260.f * Fl7 * Fl7), FVector(0.34f, 0.70f, 0.20f) * ((0.45f + 0.55f * Pk) * Sz * (1.f - 0.6f * Fl7))), bTn ? CBreakW : CBreakP);   // r3: 熱い縁（ベージュの紙片に見えた）
						}
					}
					if ((Pop & 8) && !bR1A) { bStateFx = true; Shards(Pos + FVector(0.f, 0.f, Ext.Z + 20.f), 5, 300.f, 0.26f, 0.60f, bTn ? CBreakW : CBreakP); bStateFx = false; }
					if (bTn) { if (!bPl && Every(G.FxNext[0], 0.50f)) { Shards(Pos + FVector(GapRng.FRandRange(-90.f, 90.f), GapRng.FRandRange(-90.f, 90.f), Ext.Z * 0.5f), 1, 110.f, 0.11f, 0.70f, CBreakW); } }
					else if (Every(G.FxNext[0], 0.45f)) { XGearCCFx2::GapFx(W, TEXT("BreakChip"), Pos + FVector(GapRng.FRandRange(-90.f, 90.f), GapRng.FRandRange(-90.f, 90.f), 50.f), GDown, true); }
					if (!bTn && Every(G.FxNext[1], 0.30f)) { XGearCCFx2::GapFx(W, TEXT("BreakEmber"), Pos + FVector(0.f, 0.f, 40.f), GUp, true); }
					++NGap[7];
				}
				// G8 減速 = 水色の垂れる筋（面）+ 🔴 r2 船体の脇と下から外・下へ生える霜の結晶 5 本（形で読める減速・床の輪は「線の円」に見えた = 外した）+ 床へ落ちる滴
				if (bRime) { ++NGap[8]; ++NGap[37]; }
				if ((St & (2 | 128)) && !bRime)
				{
					const float In = GEo((Tw - G.SlowAt) / 0.30f);
					if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 2), Bm, TEXT("HullFx_N"), Bt, CSlow, 0.f, 2.f, 0.55f * In * OwnK, 0.f);   // r4: 「機体が白く褪せるだけ」（批評 r3）
					// r5: 麻痺の間は減速の霜を出さない（麻痺で動けない間の減速は意味が無い・批評 r4「麻痺に水色の結晶片が混ざり、麻痺か減速か読めない」）
					if (bPl && !(St & 1))
					{
						// 🔴 外しの回 6: 足元の重い霧の輪（縁のぼけた太い帯 + 床のぼけた輪）。床に座り、ゆっくり息をする。飛んでいる機体は船体の下に
						const FVector Bf = (G.bFloor && HeightM < 3.f) ? Feet : Pos - FVector(0.f, 0.f, Ext.Z + 14.f);
						// 直し 1 回目（批評役 r1「『遅い』を言う物が無い」）: 一様な輪 → むらのある低い霧（幕 1 + 床の輪 1）+ 船体の縁から床へゆっくり下りる重い滴（ほかの機体 3 本・自機は左右の脇の 2 本）
						const float Rf = Rh * (1.f + 0.03f * FMath::Sin(Tw * 1.7f)) * (1.35f - 0.35f * In);
						const float Hf = (bOwn ? 52.f : 62.f * FMath::Sqrt(Sz)) * In;
						const FLinearColor Cm6(0.25f, 0.70f, 1.10f, 1.f);   // 昼の床より暗い青灰（明るい霧は白い床に溶ける）
						X2Draw(GK(P, 120), TEXT("Tube"), TEXT("PlMist_N"), FTransform(FRotator::ZeroRotator, Bf - FVector(0.f, 0.f, 10.f), FVector(Rf * 1.35f / 100.f, Rf * 1.35f / 100.f, FMath::Max(Hf, 1.f) / 100.f)), A1(Cm6, (bOwn ? 0.80f : 1.f) * In), 4.f, 0.05f, 1.f, 1.f);
						X2Draw(GK(P, 121), TEXT("Disc"), TEXT("PlMist_N"), FTransform(FRotator::ZeroRotator, Bf + FVector(0.f, 0.f, 3.f), FVector(Rf * 1.65f / 100.f)), A1(Cm6, (bOwn ? 0.60f : 0.95f) * In), 4.f, 0.05f, 1.f, -0.455f);
						const FVector Tc6 = (CamP - Pos).GetSafeNormal2D();
						for (int32 k = 0; k < (bOwn ? 2 : 3); ++k)
						{
							const float Fz = FMath::Frac(Tw * 0.65f + float(k) * 0.37f);   // 1.5 秒で 1 本（同じ速さで沈む = 重い）
							const FVector Dq = bOwn ? (FVector(OwnCR.X, OwnCR.Y, 0.f).GetSafeNormal() * (k ? 1.f : -1.f)) : Tc6.RotateAngleAxis(float(k - 1) * 58.f, FVector::UpVector);
							const FVector Bs = Pos + Dq * (Rh * (bOwn ? 1.06f : 0.96f));
							const float Zt = float(Pos.Z) + Ext.Z * 0.1f, Zh = FMath::Lerp(Zt, float(Bf.Z) + 6.f, Fz), Ln6 = (bOwn ? 52.f : 78.f * FMath::Sqrt(Sz));   // 直し 2 回目: 細く長い線に（批評役 r2「縦長のしずく形」）
							Comet(GK(P, 122 + k), FVector(Bs.X, Bs.Y, FMath::Min(Zh + Ln6, Zt + 4.f)), FVector(Bs.X, Bs.Y, Zh), FLinearColor(0.30f, 0.80f, 1.20f, FMath::Clamp(Fz / 0.18f, 0.f, 1.f) * FMath::Clamp((1.f - Fz) / 0.12f, 0.f, 1.f) * In), bOwn ? 3.0f : 5.0f * Sz, 2.0f, 0.60f);
						}
						XGearCCFx2::PlainNote(6);
					}
					for (int32 k = 0; k < 5 && !(St & 1) && !bPl; ++k)
					{
						const float An = float(k) * 1.2566f + 0.3f;
						const FVector Lo(FMath::Cos(An) * Ext.X * 0.80f, FMath::Sin(An) * Ext.Y * 0.80f, Ext.Z * 0.45f);   // r4: 下向きの霜は船体の陰（「下に水色がにじむだけ」）= 上の縁から外と上へ
						const FVector Ou = Yq.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.55f)).GetSafeNormal();
						const float Gs = In * (0.88f + 0.12f * FMath::Sin(Tw * 3.f + float(k)));
						X2Draw(GK(P, 120 + k), (k & 1) ? TEXT("Crystal_1") : TEXT("Crystal_0"), TEXT("CrystalD_N"),FTransform(Ou.Rotation(), Pos + Yq.RotateVector(Lo) + Ou * (26.f * Gs * Sz), FVector(0.70f * Gs, 0.80f, 0.80f) * (bOwn ? 0.4f : Sz * 1.5f)), CSlowD);   // r5: 15 m の相手で減速が読めなかった（批評 r4）= 遠いほど大きく   // r3: 淡いミントに見えた = 濃い水色   // r2: 鍵 84〜88 は麻痺の稲妻 88〜 と重なった = 120〜
					}
					if (Every(G.FxNext[2], 0.22f)) { XGearCCFx2::GapFx(W, TEXT("SlowDrip"), Pos + FVector(GapRng.FRandRange(-80.f, 80.f), GapRng.FRandRange(-80.f, 80.f), -10.f), GDown, true); }
					++NGap[8];
				}
				// 🔴 RI1 段 2（DESIGN_ri1.md §14.5）・段 2b: 場の上に居る間と、出て 2 秒（旗 128）= 白い霜の粒（X3Frost）0.25 秒ごと + 足元の薄い霜の輪（中立の白〜淡い水色・チームの色は使わない）。
				//   敵は今の門（見通し・透明）の内だけ = この bVis の内。置く所 = 黄金角で回す（乱数を引かない）
				if ((St & 128) && !(St & 1) && (XGearCCCfg::RiLook() & 1) != 0 && !bRime)   // 🔴 xgear.CCRiLook の 1 = 霜（切 = 前の減速の見えだけ）
				{
					if (Tw >= G.FrostNext || Tw < G.FrostNext - 1.f)
					{
						G.FrostNext = Tw + 0.25f;
						const float Fa = 2.39996f * float(G.FrostN++);
						XGearCCFx2::GapFx(W, TEXT("X3Frost"), Pos + Yq.RotateVector(FVector(FMath::Cos(Fa) * Ext.X * 0.75f, FMath::Sin(Fa) * Ext.Y * 0.75f, Ext.Z * 0.2f)), GUp, true);
					}
					X2Draw(GK(P, 160), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Feet + FVector(0.f, 0.f, 2.f), FVector(Rh / 100.f * 1.30f)), FLinearColor(0.86f, 0.95f, 1.f, 1.f), 12.f, 0.f, 0.32f * OwnK, 0.f);
					++NGap[37];
				}
				// G11 麻痺 = 琥珀の稲妻（面）+ 🔴 r2 船体の上面を這う稲妻 3 本（1/12 秒ごとに場所が替わる = 自機でも追いカメラから見える）+ 船体の上で震える欠片 3 つ + 跳ねる火花
				if (St & 1)
				{
					if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 4), Bm, TEXT("HullFx_N"), Bt, CStun, 0.f, 1.f, bOwn ? 0.18f : 0.40f, 0.f);   // r4: 相手の赤が橙金に塗られて消えた（批評 r3）   // r3: 自機はベージュの殻・相手は赤が消えた = 弱く   // r2 の下見: 自機は黄色く覆われた（照準と機体を隠す）= 0.3
					const float Tq = FMath::FloorToFloat(Tw * 12.f);
					if (bPl)
					{
						// 🔴 外しの回 7: 機体に走る稲妻 = 見えている面を這う琥珀の稲妻（1/14 秒ごとに場所が替わる）+ 相手だけ、船体から外へ跳ねる細い稲妻 2 本（輪郭の外 = 遠くでも読める。自機には出さない = 照準と機体を隠さない）
						const FLinearColor Am(1.f, 0.46f, 0.03f, 1.f);
						X2DrawSM(GK(P, 4), Bm, TEXT("HullLine_N"), Bt, Am, float(Bt.GetScale3D().X), 1.f, bOwn ? 0.85f : 1.f, 0.f);
						for (int32 b = 0; b < 2 && !bOwn; ++b)
						{
							auto Hq = [&](float s) { return FMath::Frac(FMath::Sin(Tq * 12.9898f + float(b) * 78.233f + s) * 43758.5f); };
							const float Aq = 3.14159265f * (Hq(1.f) + float(b));
							const FVector Dq(FMath::Cos(Aq), FMath::Sin(Aq), 0.f);
							const FVector A0 = Pos + Dq * (Rh * 0.50f) + FVector(0.f, 0.f, Ext.Z * (0.1f + 0.5f * Hq(2.f)));
							BoltT(GK(P, 88 + b * 4), A0, A0 + Dq * (Rh * (0.45f + 0.25f * Hq(3.f))) - FVector(0.f, 0.f, Ext.Z * (0.5f + 1.0f * Hq(4.f))), Am, 4.5f * Sz, 4, 13.f * Sz, Tq + float(b) * 3.1f);
						}
						XGearCCFx2::PlainNote(7);
					}
					for (int32 b = 0; b < (bPl ? 0 : (bOwn ? 1 : 3)); ++b)
					{
						auto Hs = [&](float s) { return FMath::Frac(FMath::Sin(Tq * 12.9898f + float(b) * 78.233f + s) * 43758.5f); };
						// r3: 自機の稲妻は照準の左右へ散った（批評）= 自機は船体の後ろの低い所（翼の付け根の間）だけ
						const FVector La = bOwn ? FVector(-Ext.X * (0.5f + 0.4f * Hs(1.f)), -Ext.Y * (0.3f + 0.5f * Hs(2.f)), Ext.Z * 0.3f) : FVector((Hs(1.f) - 0.5f) * 1.8f * Ext.X, (Hs(2.f) - 0.5f) * 1.8f * Ext.Y, Ext.Z * 0.9f + 12.f);
						const FVector Lb = bOwn ? FVector(-Ext.X * (0.5f + 0.4f * Hs(3.f)), Ext.Y * (0.3f + 0.5f * Hs(4.f)), Ext.Z * 0.3f) : FVector((Hs(3.f) - 0.5f) * 1.8f * Ext.X, (Hs(4.f) - 0.5f) * 1.8f * Ext.Y, Ext.Z * 0.9f + 12.f);
						if (bOwn)
						{
							// 🔴 r4: 自機の稲妻は「機体の正面を横切る白い太い折れ線（W 字）= デバッグの線」に写った（批評 r3）= 左右の翼の上の短い琥珀の稲妻 2 本（画面の位置から・濃い琥珀）
							for (int32 sd = 0; sd < 2; ++sd)
							{
								const float Sg = (sd == 0) ? -1.f : 1.f;
								const FVector Wa = OwnOn(0.5f + Sg * (0.22f + 0.04f * Hs(1.f + float(sd))), 0.38f + 0.04f * Hs(2.f + float(sd)), Pos + Yq.RotateVector(La));
								const FVector Wb = OwnOn(0.5f + Sg * (0.11f + 0.03f * Hs(3.f + float(sd))), 0.28f + 0.04f * Hs(4.f + float(sd)), Pos + Yq.RotateVector(Lb));
								Bolt(GK(P, 88 + sd * 4), Wa, Wb, FLinearColor(CStun.R * 0.80f, CStun.G * 0.62f, CStun.B * 0.5f, 1.f), 5.f, 3, 9.f, Tq + float(sd) * 3.1f, 0.85f);
							}
							continue;
						}
						Bolt(GK(P, 88 + b * 4), Pos + Yq.RotateVector(La), Pos + Yq.RotateVector(Lb), A1(CStun, 1.f), 10.f * Sz, 4, 24.f, Tq + float(b) * 3.1f);
					}
					for (int32 k = 0; k < 3 && !bOwn && !bPl; ++k)
					{
						const float An = float(k) * 2.094f + Tw * 0.8f;
						const FVector Cp = Pos + FVector(FMath::Cos(An) * (Rh * 0.75f), FMath::Sin(An) * (Rh * 0.75f), Ext.Z + 25.f) + FVector(GapRng.FRandRange(-5.f, 5.f), GapRng.FRandRange(-5.f, 5.f), GapRng.FRandRange(-5.f, 5.f));   // r2 の下見: 頭上は HUD の印の列
						X2Draw(GK(P, 100 + k), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(GapRng.FRandRange(-30.f, 30.f), Tw * 200.f + float(k) * 120.f, 90.f), Cp, FVector(0.40f, 0.60f, 0.60f) * Sz), A1(CStun, 1.f));
					}
					if ((Pop & 1) && !bOwn) { bStateFx = true; Burst(Pos + FVector(0.f, 0.f, 40.f), FVector::ZeroVector, Rh / 100.f * 1.6f, Rh / 100.f * 0.7f, 0.25f, A1(CStun, 1.f)); bStateFx = false; }   // 付いた瞬間 = 外から締まる輪（r3: 自機は画面を囲む輪になった = 出さない）
					if (Every(G.FxNext[3], 0.15f)) { const FVector Dv = FVector(GapRng.FRandRange(-1.f, 1.f), GapRng.FRandRange(-1.f, 1.f), GapRng.FRandRange(0.2f, 1.f)).GetSafeNormal(); XGearCCFx2::GapFx(W, TEXT("StunSpark"), Pos + Dv * 110.f, Dv.Rotation(), true); }
					++NGap[11];
				}
				// G13 封印 = 機体の上で回る紫の斜線の輪 2 枚（カメラへ向く）+ 走査線（面）+ 🔴 r2 船体を囲んで内を向く紫の楔 4 本（締まって止まる = 封じた形）+ こぼれる粒
				if (St & 4)
				{
					const float In = GEo((Tw - G.SealAt) / 0.28f);
					// 🔴 g1: 水平の輪はカメラとほぼ同じ高さ = 横からの細い線にしか写らなかった → カメラへ向けた輪（印）が、その面の中で回る
					const FVector Top = Pos + FVector(0.f, 0.f, 115.f);   // 🔴 g1: 150 cm・0.95 m は相手から離れて大きく淡く写った = 近く・小さく・濃く
					const FVector Tv = (CamP - Top).GetSafeNormal();
					// 🔴 r2 の下見: 頭上 115 cm の輪は相手の頭上の HUD の印の列に隠れた = 足元の斜線の輪 2 枚（逆に回る・付いた瞬間に外から締まる）
					(void)Top; (void)Tv;
					const float Rs = (Rh * 0.85f + 25.f * Sz) * (1.f + 0.9f * (1.f - In));   // 足元の輪の半径 cm（付いた瞬間に外から締まる）。r4: 船体の近く（2.7 m の鎖は横へ伸びる翼に写った）
					if (bPl)
					{
						// 🔴 外しの回 5: 船体を締める帯の輪 2 本（逆に傾いた 2 本。付いた瞬間に外から締まって止まる・1 秒ごとに軽く締め直す）= 足元の斜線の輪・杭・鎖の代わり
						const float Sq = 1.f - 0.06f * FMath::Exp(-6.f * FMath::Frac(Tw - G.SealAt));
						const float Rb = Rh * (bOwn ? 1.00f : 1.02f) * (1.f + 1.1f * (1.f - In)) * Sq;   // 直し 1 回目: 自機の輪は船体の下に隠れて、左の端しか見えなかった → 船体の真ん中の高さで締める
						for (int32 b = 0; b < 2; ++b)
						{
							const float Sg = b ? -1.f : 1.f;
							Belt(GK(P, 104 + b), Pos + FVector(0.f, 0.f, Ext.Z * (bOwn ? 0.10f : 0.15f)), FRotator((bOwn ? 11.f : 15.f) * Sg, float(P->GetActorRotation().Yaw) + 40.f + Tw * 24.f * Sg, 0.f), Rb, bOwn ? 6.f : 11.f * Sz, A1(CSealD, (bOwn ? 0.8f : 1.f) * In));
						}
						XGearCCFx2::PlainNote(5);
					}
					if (!bPl) X2Draw(GK(P, 6), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FRotator(0.f, Tw * 50.f, 0.f), Feet + FVector(0.f, 0.f, 3.f), FVector(Rs / 100.f)), A1(CSeal, 1.f), 12.f, 0.4f, 1.f * In, 0.f);
					if (!bPl) X2Draw(GK(P, 7), TEXT("RingThin"), TEXT("Glyph_N"), FTransform(FRotator(0.f, -Tw * 80.f, 0.f), Feet + FVector(0.f, 0.f, 5.f), FVector((Rh + 25.f) / 100.f * (1.f + 0.9f * (1.f - In)))), A1(CSeal, 1.f), 8.f, -0.6f, 0.9f * In, 0.f);
					if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 8), Bm, TEXT("HullFx_N"), Bt, CSealD, 0.f, 3.f, 0.15f * In * OwnK, 0.f);   // r5: まだ赤と混ざって桃色の塊（批評 r4）   // r4: 藤色が赤を桃紫に濁らせた（批評 r3）= 弱く
					if ((Pop & 4) && !bOwn) { bStateFx = true; Burst(Pos + FVector(0.f, 0.f, 30.f), FVector::ZeroVector, Rh / 100.f * 2.6f, Rh / 100.f * 0.6f, 0.30f, A1(CSeal, 1.f)); Shards(Pos + FVector(0.f, 0.f, Ext.Z + 10.f), 6, 280.f, 0.30f, 0.60f, CSealD); bStateFx = false; }   // r4: 付く瞬間（閃きが無い）   // r3: 白っぽい膜で敵の赤を褪せさせた = 濃い紫・弱く
					// 鎖 4 本 = 床の輪の 4 か所の杭（紫の楔）から船体の脇へ張る（床に縛られた = 封じた形・遠くでも輪郭が読める）
					for (int32 k = 0; k < 4 && !bOwn && !bPl; ++k)
					{
						const float An = float(k) * 1.5708f + 0.4f + Tw * 0.87f;   // 輪と同じ速さで回る（50°/秒）
						const FVector Dv(FMath::Cos(An), FMath::Sin(An), 0.f);
						const FVector Stk = Feet + Dv * Rs + FVector(0.f, 0.f, 8.f);
						const FVector Hk = Pos + Dv * (Rh * 0.55f) + FVector(0.f, 0.f, Ext.Z * 0.75f);   // r4: 船体の上の縁へ（鎖が立つ = 横に寝ない）
						X2Draw(GK(P, 104 + k), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform((Hk - Stk).Rotation(), Stk, FVector(0.60f, 0.70f, 0.70f) * (Sz * (0.4f + 0.6f * In))), A1(CSealK, 1.f));
						Chain(GK(P, 130 + k * 4), Stk, Hk, 3, Sz * 1.35f, CSealK, In);   // r3: 鎖が「髪の毛ほど細い」（批評）= 節を大きく・濃い紫
					}
					if (Every(G.FxNext[4], 0.35f)) { XGearCCFx2::GapFx(W, TEXT("SealMote"), Top, GDown, true); }
					++NGap[13];
				}
				// G25 免疫（5 秒）= 🔴 r2 白金の膜が閃いて冷める + 船体の周りを回る白金の欠片 3 つ（残りの秒で 1 つずつ消える = 長さが読める・消える前の 1 つが瞬く）
				//   前 = 薄い膜 + 足元の細い輪 = 写らなかった・珊瑚色で破甲と紛れた（批評）
				if (Tw < G.ImmuneUntil && !(St & 1) && !P->bDead)
				{
					const float Rem = (G.ImmuneUntil - Tw) / Skill::StunImmuneSec;
					const float Age = Skill::StunImmuneSec - (G.ImmuneUntil - Tw);
					const float Fl = 1.f - GEo(Age / 0.5f);
					if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 9), Bm, TEXT("HullFx_N"), Bt, CImmune, 0.f, 5.f, (0.22f + 0.78f * Fl) * OwnK, 0.f);
					const int32 Nv = FMath::Clamp(FMath::CeilToInt(Rem * 3.f - 0.001f), 0, 3);
#if !UE_BUILD_SHIPPING
					if (!G.bImmLog) { G.bImmLog = true; UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 麻痺明けの免疫の印を描いた: %s（名札 %s・チーム %d）残り %.2f 秒"), *P->GetName(), *P->NameTag, int32(P->Team), G.ImmuneUntil - Tw); }
#endif
					if (bPl)
					{
						// 🔴 外しの回 8: 船体を覆う低い丸い殻の光 1 枚（機体の形はなぞらない）。残りの秒で低くなり、最後の 0.8 秒は瞬く
						const float Bl8 = (Rem < 0.16f) ? (0.35f + 0.65f * float(FMath::Frac(Tw * 6.f) > 0.5f)) : 1.f;
						const float Rs8 = Rh * 1.14f;
						X2Draw(GK(P, 108), TEXT("DomeS"), TEXT("HullLine_N"), FTransform(FRotator(0.f, Tw * 14.f, 0.f), Pos - FVector(0.f, 0.f, Ext.Z * 0.95f), FVector(Rs8 / 100.f, Rs8 / 100.f, (Ext.Z * 2.f + 34.f) * (0.50f + 0.50f * Rem) / 100.f)), FLinearColor(1.f, 0.56f, 0.05f, 1.f), 1.f, 2.f, (0.85f + 0.15f * Fl) * Bl8 * (bOwn ? 0.72f : 1.f), 0.f);
						Belt(GK(P, 109), Pos - FVector(0.f, 0.f, Ext.Z * 0.95f), FRotator::ZeroRotator, Rs8, bOwn ? 5.f : 6.f * Sz, FLinearColor(1.f, 0.56f, 0.05f, (bOwn ? 0.85f : 1.f) * Bl8), 2.0f);   // 殻の縁（床の側）の細い線 = 明るい床の前でも殻の形が読める
						XGearCCFx2::PlainNote(8);
					}
					if (Nv < G.ImmuneN && !bPl) { Shards(Pos + FVector(0.f, 0.f, Ext.Z * 0.5f + 30.f), 3, 260.f, 0.18f, 0.45f, CImmune); }
					G.ImmuneN = Nv;
					const float Fr = Rem * 3.f - float(Nv - 1);   // いちばん新しく消える欠片の残り 0〜1
					for (int32 k = 0; k < Nv && !bPl; ++k)
					{
						const float An = float(k) * 2.094f + Tw * 1.6f;
						const float Bl = (k == Nv - 1 && Fr < 0.35f) ? (0.35f + 0.65f * float(FMath::Frac(Tw * 6.f) > 0.5f)) : 1.f;
						const FVector Cp = Pos + FVector(FMath::Cos(An) * (Rh * 0.92f + 8.f * Sz), FMath::Sin(An) * (Rh * 0.92f + 8.f * Sz), Ext.Z * 0.45f + 6.f * FMath::Sin(Tw * 3.f + float(k)));   // r4: 船体の縁（宙に離れて見えた）
						X2Draw(GK(P, 108 + k), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, FMath::RadiansToDegrees(An) + 90.f, 0.f), Cp, FVector(0.30f, 0.46f, 0.46f) * (bOwn ? 0.7f : Sz)), A1(CImmune, Bl));   // r5: 平たい板は「ぼけた横長の板」（批評 r4）= 立てた尖った結晶
					}
					++NGap[25];
				}
			}
			// ---- ビーム ----
			const AXGearCCPawn* A = bGone ? nullptr : P->BeamAlly;
			const AXGearCCPawn* F = bGone ? nullptr : P->BeamFoe;
			// G23 リペアが切れる = 帯が真ん中で切れて両端へ縮む（加速）+ 切れ目の緑の火花
			if (G.BeamA.IsValid() && A != G.BeamA.Get())
			{
				// 🔴 r2: 0.22 秒は「1 コマで丸ごと消える」に写った（批評）= 0.42 秒 + 切れ目から緑の欠片が散る
				if (bVis || bAlly) { FGapFx Fx; Fx.Kind = GxSnapG; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.42f; Fx.A = G.LastPos + FVector(0.f, 0.f, 40.f); Fx.B = G.BeamAEnd; Fx.Col = CHeal; AddFx(Fx);
				                     const FVector Cut = (Fx.A + Fx.B) * 0.5f + FVector(0.f, 0.f, 0.18f * float(FVector::Dist(Fx.A, Fx.B)));
				                     XGearCCFx2::GapFx(W, TEXT("BeamSnapG"), Cut, GUp, true); Shards(Cut, 5, 300.f, 0.22f, 0.55f, CHeal); ++NGap[23]; }
			}
			// G26 スタンが切れる = 折れ線が両端へ縮む + 琥珀の火花
			if (G.BeamF.IsValid() && F != G.BeamF.Get())
			{
				if (bVis || bAlly) { FGapFx Fx; Fx.Kind = GxSnapA; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.40f; Fx.A = G.LastPos + FVector(0.f, 0.f, 45.f); Fx.B = G.BeamFEnd; Fx.Col = CStun; AddFx(Fx);
				                     XGearCCFx2::GapFx(W, TEXT("BeamSnapA"), (Fx.A + Fx.B) * 0.5f, GUp, true); Shards((Fx.A + Fx.B) * 0.5f, 4, 300.f, 0.20f, 0.5f, CStun); ++NGap[26]; }
			}
			if (A && A != G.BeamA.Get()) { G.BeamAAt = Tw; }
			if (F && F != G.BeamF.Get()) { G.BeamFAt = Tw; }
			G.BeamA = A; G.BeamF = F;
			if (A)
			{
				const FVector P0 = (bOwn && bGapOwnOff) ? Pos + GapOwnOff[0] : Pos + FVector(0.f, 0.f, 40.f), P2 = (A == Me && bGapOwnOff) ? A->GetActorLocation() + GapOwnOff[1] : A->GetActorLocation() + FVector(0.f, 0.f, 8.f);   // r5: + 25 cm は「味方の上へ抜ける」（批評 r4）/ r4: 自機の端は画面の位置から（照準の点から出て見えた）   // 🔴 r2: + 60 cm は自機の上に浮いて照準の十字から出て見えた（批評）/ r3: 先は「味方の頭の上の宙」= 船体へ
				G.BeamAEnd = P2;
				FGapPawn* GaP = GapP.Find(A);
				const bool bAVis = GaP && !A->bDead && !A->IsLookGone() && Seen(A, *GaP);
				if (bVis)
				{
					// G1 副 = 出し手の口の輪（帯に直角・回る）/ 地 = 帯に沿って昇る緑の粒
					const FVector Dir = (P2 - P0).GetSafeNormal();
					if (!bOwn) X2Draw(GK(P, 11), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(FQuat(Dir, Tw * 3.f) * FaceZ(Dir).Quaternion()), P0 + Dir * 90.f, FVector(0.42f + 0.05f * FMath::Sin(Tw * 9.f))), A1(CHeal, 1.f), 8.f, 1.5f, 0.85f, 1.f);
					if (Every(G.FxNext[5], 0.16f))
					{
						const float U = GapRng.FRand();
						const FVector P1 = (P0 + P2) * 0.5f + FVector(0.f, 0.f, 0.18f * float(FVector::Dist(P0, P2)));   // 二次の曲線の制御点（頂 = 0.09 × 距離 = 帯の弧と同じ）
						XGearCCFx2::GapFx(W, TEXT("HealMote"), FMath::Lerp(FMath::Lerp(P0, P1, U), FMath::Lerp(P1, P2, U), U), GUp, true);
					}
					++NGap[1];
				}
				if (bAVis)
				{
					// G9 相手の「＋」= 昇る「＋」の粒 + 🔴 r2 受ける側の船体の緑の縁（脈）+ 帯の降りる所の輪（カメラへ向く・回る）
					//   前 = 足元の太い緑の輪 =「デバッグの円」に見えた（批評）
					if (A->Body && A->Body->GetStaticMesh() && A != Me) { X2DrawSM(GK(P, 12), A->Body->GetStaticMesh(), TEXT("HullFx_N"), A->Body->GetComponentTransform(), CHeal, 0.f, 6.f, 0.50f + 0.15f * FMath::Sin(Tw * 7.f), 0.f); }
					const FVector Tv = (CamP - P2).GetSafeNormal();
					if (A != Me) X2Draw(GK(P, 112), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FQuat(Tv, Tw * 2.2f) * FaceZ(Tv).Quaternion(), P2 + Tv * 30.f, FVector(0.34f + 0.04f * FMath::Sin(Tw * 9.f))), A1(CHeal, 1.f), 6.f, 0.8f, 0.9f, 0.f);
					if (Every(G.FxNext[6], 0.40f)) { XGearCCFx2::GapFx(W, TEXT("HealPlus"), A->GetActorLocation() + FVector(0.f, 0.f, 90.f), GUp, true); }
					++NGap[9];
				}
			}
			if (F)
			{
				// 🔴 r2: + 60 cm の端は自機の上に浮いて「照準の十字で終わる」に見えた（批評）= 相手の船体の上面（自機は船体の内 = 追いカメラから帯が船体に入って見える）
				const FVector P0 = (bOwn && bGapOwnOff) ? Pos + GapOwnOff[0] : Pos + FVector(0.f, 0.f, 45.f), P2 = (F == Me && bGapOwnOff) ? F->GetActorLocation() + GapOwnOff[1] : F->GetActorLocation() + FVector(0.f, 0.f, (F == Me) ? 12.f : 35.f);   // r4: 自機に当たる帯は照準の点で途切れて見えた（批評 r3）
				G.BeamFEnd = P2;
				if (F == Me) { bBeamOnMe = true; }
				FGapPawn* GfP = GapP.Find(F);
				const bool bFVis = GfP && !F->bDead && !F->IsLookGone() && Seen(F, *GfP);
				if (bVis || bFVis)
				{
					// G10 = 前の稲妻の折れ線のまま（主）+ 溜め（0.8 秒 = 規則の当て続けの長さで鞘が太く明るく）+ 枝分かれの短い稲妻 + 相手の側の火花 + 出し手の口の輪
					const bool bStunned = (F->StatusBits & 1) != 0;
					const float Ch = bStunned ? 1.f : GEo((Tw - G.BeamFAt) / Skill::StunHoldSec);
					const float Len = float(FVector::Dist(P0, P2));
					const FVector Dir = (P2 - P0).GetSafeNormal();
					// 🔴 r2: 主 = 稲妻の帯（前の細い折れ線 1 本は「デバッグの線」に見えた = 既定では描かない・XGearCCCombatView.cpp）+ 地 = 琥珀の光の鞘（溜めで太る）
					DrawX2Beam(GK(P, 13), P0, P2, A1(CStun, 1.f), (46.f + 50.f * Ch) * ((F == Me) ? 0.30f : (bOwn ? 0.30f : 1.f)), 1.f, 0.70f + 0.30f * Ch, 0.f, 0.30f);
					if (!bOwn) { DrawX2Beam(GK(P, 17), P0, P2, A1(CStun, 0.22f + 0.22f * Ch), (120.f + 90.f * Ch) * ((F == Me) ? 0.25f : 1.f), 2.f, 0.6f, 0.f, 0.5f); }   // r5 仕上げ 3: 自分から出す時の鞘はカメラの近くで金の塊に写った（最後の撮影）= 出さない（溜めは相手と周りが読む物）
					const float Tq = FMath::FloorToFloat(Tw * 24.f);
					for (int32 b = 0; b < 2; ++b)
					{
						// 副 = 枝分かれ（1/24 秒ごとに場所と向きが替わる短い稲妻）
						const float H0 = FMath::Frac(FMath::Sin(Tq * 12.9898f + float(b) * 78.233f) * 43758.5f);
						const float H1 = FMath::Frac(FMath::Sin(Tq * 39.346f + float(b) * 11.135f) * 24634.6f);
						const FVector Root = P0 + Dir * (Len * (0.2f + 0.6f * H0));
						const FVector Side = FVector::CrossProduct(Dir, FVector::UpVector).GetSafeNormal() * ((H1 > 0.5f) ? 1.f : -1.f);
						const FVector Tip = Root + (Side * (0.7f + 0.3f * H1) + Dir * 0.4f + FVector(0.f, 0.f, 0.3f * (H0 - 0.5f))).GetSafeNormal() * (45.f + 70.f * Ch * H1);
						DrawX2Beam(GK(P, 14 + b), Root, Tip, A1(CStun, 0.85f), (16.f + 10.f * Ch) * ((F == Me || bOwn) ? 0.5f : 1.f), 1.f, 0.9f, 0.f);
					}
					if (bVis && !bOwn) { X2Draw(GK(P, 16), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(FQuat(Dir, Tw * 6.f) * FaceZ(Dir).Quaternion()), P0 + Dir * 90.f, FVector(0.38f + 0.10f * Ch)), A1(CStun, 1.f), 6.f, 3.f, 0.6f + 0.4f * Ch, 1.f); }   // 🔴 監査 d: 出し手の輪は見通しの門の内
					if (bFVis && Every(G.FxNext[7], bStunned ? 0.10f : 0.16f)) { XGearCCFx2::GapFx(W, TEXT("StunSpark"), P2 - Dir * 70.f, (-Dir).Rotation(), true); }
					// 🔴 r2: 当たっている所 = カメラへ向いて回る琥珀の小さい輪（帯が機体に届いている印）
					if (bFVis && F != Me) { const FVector Tv = (CamP - P2).GetSafeNormal(); X2Draw(GK(P, 113), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FQuat(Tv, Tw * 5.f) * FaceZ(Tv).Quaternion(), P2 + Tv * 35.f, FVector(0.30f + 0.12f * Ch + 0.05f * FMath::Sin(Tw * 23.f))), A1(CStun, 1.f), 7.f, 2.f, 0.95f, 0.f); }
					++NGap[10];
				}
			}
			// 🔴 RI1 段 2b（docs/96 §6.15）: オーバードライブ（旗 256）= 機体にまとう金色のオーラ。押した瞬間に立ち上がり、旗が下りる（過熱に入る）と 0.35 秒で外へ散る。見通しの門（bVis）の内だけ
			{
				const bool bOdNow = !bGone && (St & 256) != 0;
				const bool bOd5 = X5On(2);   // 🔴 RI1 VFX の磨き込み: 始まりの輪と終わりの板のかけらは出さない（帯・火の粉・光の塊が自分で立ち上がって散る）
				if (bOdNow && !G.bOd) { G.OdAt = Tw; ++NX3Od[0]; if (bVis && !bOd5 && (XGearCCCfg::RiLook() & 16) != 0) { const float RmO = Rh / 100.f; Burst(Feet, FVector::UpVector, RmO * 0.5f, RmO * 2.6f, 0.32f, CGoldA); Shards(Pos + FVector(0.f, 0.f, Ext.Z), bOwn ? 4 : 7, 420.f, 0.20f, 0.50f, CGoldA); } }
				if (!bOdNow && G.bOd) { G.OdEnd = bGone ? -9.f : Tw; if (!bGone && bVis && !bOd5 && (XGearCCCfg::RiLook() & 16) != 0) { Shards(Pos + FVector(0.f, 0.f, Ext.Z * 0.5f), bOwn ? 4 : 6, 320.f, 0.16f, 0.45f, CGoldA); } }
				G.bOd = bOdNow;
				const float OdOut = (Tw - G.OdEnd) / (bOd5 ? 0.50f : 0.35f);   // 磨き込み = 帯は 0.35 秒で尾から消え、火の粉だけ 0.5 秒まで残る
				if (bVis && (XGearCCCfg::RiLook() & 16) != 0 && (bOdNow || (OdOut >= 0.f && OdOut < 1.f)))
				{
					// 🔴 磨き込み: 機体の絵とカメラは刻みの間を補った位置（VisRoot）= 同じ位置に置く（規則の位置のままだと 18.75 m/s で最大 約 16 cm 震える）
					const FVector PosO = bOd5 ? Pos + X5VisOff(P) : Pos;
					const float YawO = (bOd5 && P->VisRoot) ? float(P->VisRoot->GetComponentRotation().Yaw) : float(P->GetActorRotation().Yaw);
					DrawX3Od(GK(P, 250), GK(P, 251), PosO, YawO, G.bFloor && HeightM < 4.f, G.FloorZ, Ext, Tw - G.OdAt, bOdNow ? 0.f : OdOut, bOwn, CamP, G.Vel);
					if (bOd5) { DrawX5OdRim(P, Ext, Tw - G.OdAt, bOdNow ? 0.f : OdOut, bOwn); }
				}
			}
			if (bGone) { continue; }
			if (bTn && bVis)
			{
				// ════ 🔴 docs/78 §5z-15・§5z-17 段 2（xgear.CCFxTune）: 使った本人に付く見え。読むのは届いている姿・旗・手元の運動だけ ════
				const FTransform Bt7 = P->Body->GetComponentTransform();
				UStaticMesh* Bm7 = P->Body->GetStaticMesh();
				const float OwnK7 = bOwn ? 0.5f : 1.f;
				const FLinearColor Tc7 = A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f);
				const float Rm7 = Rh / 100.f;
				// ---- アサルトの Q = 金のオーラを纏って突進: 溜め（縁が締まる 0.06 秒）→ 殻 + 後ろへ流れる金の炎の尾 → 余韻（0.3 秒で冷める・欠片）----
				if (P->RoleIdx == 0)
				{
					const bool bDashNow = (P->Move && (bOwn || P->HasAuthority())) ? (P->Move->DashT > 0.f) : (Tw - G.DashT < 0.40f);   // 運動の状態が手元に在る機体（自機・親の画面の全機）= 突進の残りそのもの / ほかは速さから（0.1 秒ほど遅れる）
					if (bDashNow && !G.bTnDash) { G.TnDashAt = Tw; }
					if (!bDashNow && G.bTnDash) { G.TnDashEnd = Tw; if (!bOwn) { Shards(Pos + FVector(0.f, 0.f, Ext.Z), 5, 380.f, 0.20f, 0.50f, CGoldA); } }
					G.bTnDash = bDashNow;
					ON_SCOPE_EXIT { G.BtP = Bt7.GetLocation(); G.BtT = Tw; };
					const float DashOut = 1.f - GEi((Tw - G.TnDashEnd) / 0.30f);
					if (bDashNow || DashOut > 0.01f)
					{
						const float Kd = bDashNow ? GEo((Tw - G.TnDashAt) / 0.06f) : DashOut;
						const float Nr17 = (bPl && !bOwn) ? FMath::Clamp((float(FVector::Dist(CamP, Pos)) - 250.f) / 500.f, 0.f, 1.f) : 1.f;   // 🔴 外しの回 17: すぐ横を抜ける時、金の殻と帯が画面の端を覆う黄色い板に見えた = 2.5〜7.5 m で薄く
						// 直し 1 回目（批評役 r1）: 船体のすぐ後ろに浮く黄色い塊 = この金の写し（Ric の指定の層 = docs/78 §5z-15）が 1 コマ前の所に描かれていた。見えの係が機体より先に刻むコマでは、船体はまだ動いていない → 速さ × 1 コマ ぶん前へ
						//   前へ置く量 = 直前の 1 コマで船体の絵が実際に動いた分（0.05 秒の窓の速さ × コマ では、止まる瞬間に 1 台ぶん前へ行き過ぎた = 撮影 s1 の F17）
						FTransform Bt17 = Bt7;
						if (bPl && P->PrimaryActorTick.IsCompletionHandleValid())
						{
							const FVector Lg = (Tw - G.BtT < 0.12f) ? (Bt7.GetLocation() - G.BtP).GetClampedToMaxSize(300.0) : FVector::ZeroVector;
							Bt17.AddToTranslation(Lg);
							static int32 NLg = 0;
							if (NLg < 3 && Lg.Size() > 10.f) { ++NLg; UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 突進の金の写し: 機体はこのコマにまだ動いていない = %.0f cm 前へずらした（1 コマ %.1f ms・%s）"), Lg.Size(), Dt * 1000.f, *P->NameTag); }
						}
						X2DrawSM(GK(P, 200), Bm7, TEXT("HullFx_N"), Bt17, CGoldA, 0.f, 7.f, 0.95f * Kd * OwnK7 * Nr17, 0.f);
						if (!bOwn)
						{
							const FVector Vd = G.Vel.GetSafeNormal2D().IsNearlyZero() ? P->GetActorForwardVector() : G.Vel.GetSafeNormal2D();
							// 下見: 円錐の炎は「薄い黄色の幕」に写った = 後ろへ伸びる金の結晶の筋 4 本（船体の後ろの四隅から）+ 翼の端の金の帯
				const FVector Rt8 = FVector::CrossProduct(FVector::UpVector, Vd);
				const FRotator Rb8 = (-Vd).Rotation();
				if (bPl)
				{
					// 🔴 外しの回 17: 後ろへ伸びる光の帯 = 真ん中の太い 1 本 + 翼の端の細い 2 本（塗りの線・先細り。ぼけた光の帯は明るい床の前で見えなかった = 撮影 p4 の B13・C13）
					//   直し 1 回目: 船体の側が太く明るい筋（先細り = 前へ飛んでいる向きが読める）
					const FVector B0 = Pos - Vd * (Ext.X * 0.75f) + FVector(0.f, 0.f, Ext.Z * 0.35f);
					Comet(GK(P, 220), B0 - Vd * FMath::Max(780.f * Kd, 5.f), B0, FLinearColor(CGoldA.R, CGoldA.G, CGoldA.B, 0.90f * Kd * Nr17), 34.f, 2.2f);
					for (int32 s9 = 0; s9 < 2; ++s9)
					{
						const FVector A9 = Pos + Rt8 * ((s9 ? 1.f : -1.f) * Ext.Y * 0.80f) - Vd * (Ext.X * 0.25f);
						Comet(GK(P, 221 + s9), A9 - Vd * FMath::Max(560.f * Kd, 5.f), A9, FLinearColor(CGoldA.R, CGoldA.G, CGoldA.B, 0.85f * Kd * Nr17), 11.f, 2.0f);
					}
					XGearCCFx2::PlainNote(17);
				}
				for (int32 k = 0; k < 4 && !bPl; ++k)
				{
					const float Lk = (2.2f + 1.4f * float(k & 1)) * Kd;
					const FVector Bk = Pos - Vd * (Ext.X * 0.7f) + Rt8 * ((k < 2 ? -1.f : 1.f) * Ext.Y * (0.35f + 0.45f * float(k & 1))) + FVector(0.f, 0.f, Ext.Z * ((k & 1) ? 0.1f : 0.7f));
					X2Draw(GK(P, 220 + k), (k & 1) ? TEXT("Crystal_0") : TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(Rb8.Pitch, Rb8.Yaw, float(k) * 45.f), Bk - Vd * (Lk * 50.f), FVector(Lk, 0.6f, 0.6f)), FLinearColor(CGoldA.R, CGoldA.G, CGoldA.B, Kd));
				}
				for (int32 s8 = 0; s8 < 2 && !bPl; ++s8) { const FVector A8 = Pos + Rt8 * ((s8 ? 1.f : -1.f) * Ext.Y * 0.95f) - Vd * (Ext.X * 0.3f); Strip(GK(P, 201 + s8 * 23), A8, A8 - Vd * (420.f * Kd), A1(CGoldA, 0.9f * Kd * Nr17), 9.f, 2.f, 1.f, 0.2f); }
						}
						++NTn[0];
					}
				}
				// ---- アサルトの E = 使用中の本人が紫のオーラを纏う（旗 16）: 出 = 足元の弾ける輪 → 船体の縁の紫の炎 + 周りを上る炎の襟 → 残り 1 秒で縮む ----
				if (Up & 16) { G.TnAuraAt = Tw; if (!bR1A) { Burst(Feet, FVector::UpVector, Rm7 * 0.5f, Rm7 * 1.8f, 0.30f, CAuraP); } if (!bOwn && !bR1A) { Shards(Pos + FVector(0.f, 0.f, Ext.Z + 20.f), 4, 260.f, 0.18f, 0.50f, CAuraP); } }
				if ((St & 16) && bR1A) { ++NTn[1]; }   // 🔴 VFX の本作成・1 回目: 構えは X6PawnTick が描く
				if ((St & 16) && !bR1A)
				{
					const float Ea = Tw - G.TnAuraAt;
					const float InA = GEo(Ea / 0.30f), EndA = FMath::Clamp((Skill::BreakBuffSec - Ea) / 1.0f, 0.f, 1.f);
					if (GXGearCCFxStatusShell != 0) X2DrawSM(GK(P, 202), Bm7, TEXT("HullFx_N"), Bt7, CAuraP, 0.f, 8.f, 0.20f * InA * OwnK7, 0.f);   // 批評 r2・敵役: 赤い機体に紫を重ねると桃〜マゼンタ = 機体の外の刃で読ませる
					if (bPl)
					{
						// 🔴 外しの回 1: 足元の細い帯の輪 1 本（最後の 1 秒で縮む）+ 砲口のまわりの光の輪（構えている 6 秒の間ずっと在る = 自分からも相手からも読める）
						const FVector Bf = (G.bFloor && HeightM < 3.f) ? Feet : Pos - FVector(0.f, 0.f, Ext.Z + 14.f);
						//   直し 1 回目（批評役 r1「次の一発・守りを崩す を言う物が無い・床の輪は効く範囲にも見える」）: 輪を機体に寄せ、撃つ向きに切れ目の来る 4 本の弧 = 狙いの輪に。砲口へ、斜め 4 方向から光の筋が集まり続ける = 溜めている
						const FVector Md = bOwn ? CamR.Vector() : P->GetActorForwardVector();
						BeltA(GK(P, 230), Bf + FVector(0.f, 0.f, 5.f), FRotator(0.f, float(Md.Rotation().Yaw) + (bOwn ? 16.8f : 12.6f), 0.f), Rh * (bOwn ? 1.14f : 1.06f) * (0.55f + 0.45f * EndA) * (1.5f - 0.5f * InA), bOwn ? 7.f : 9.f * Sz, FLinearColor(0.42f, 0.16f, 1.f, (bOwn ? 0.85f : 1.f) * InA), 1.7f, bOwn ? 3.f : 4.f, 0.f, 0.72f);   // 直し 2 回目: 自機は 3 本（後ろの 2 本が画面の下の隅に短い棒で写った = 批評役 r2）
						const FVector Mz = P->MuzzleWorld(Md);
						X2Draw(GK(P, 231), TEXT("Ring"), TEXT("ThreadFlat_N"), FTransform(FaceZ(Md), Mz, FVector((bOwn ? 0.17f : 0.24f * Sz) * (0.92f + 0.08f * FMath::Sin(Tw * 9.f)) * (0.4f + 0.6f * EndA) * (1.8f - 0.8f * InA))), FLinearColor(0.42f, 0.16f, 1.f, (bOwn ? 0.7f : 1.f) * InA), 0.f, 0.f, 2.6f, 0.f);
						{
							// 直し 2 回目（批評役 r2「短い棒 4 本・狙われている印にも見える」）: 斜めの筋 4 本をやめ、砲口の輪へ縮み続ける輪 1 本 = 溜めている（0.55 秒に 1 回・描く数も 4 → 1）
							const float Ph = FMath::Frac(Tw * 1.8f), Rg1 = (bOwn ? 0.17f : 0.24f * Sz) * FMath::Lerp(bOwn ? 2.1f : 2.9f, 1.05f, GEi(Ph));
							X2Draw(GK(P, 232), TEXT("RingMid"), TEXT("ThreadFlat_N"), FTransform(FaceZ(Md), Mz, FVector(Rg1)), FLinearColor(0.42f, 0.16f, 1.f, (bOwn ? 0.55f : 0.95f) * FMath::Clamp(Ph / 0.30f, 0.f, 1.f) * InA * EndA), 0.f, 0.f, 2.6f, 0.f);
						}
						XGearCCFx2::PlainNote(1);
					}
					for (int32 k = 0; k < 6 && !bPl; ++k)
		{
			const float An = FMath::DegreesToRadians(60.f * float(k) + 20.f) + Tw * 0.7f;
			const float Lk = (bOwn ? 0.60f : 1.75f) * (0.45f + 0.55f * EndA) * (0.85f + 0.15f * FMath::Sin(Tw * 5.f + float(k) * 1.9f)) * InA;
			const FVector Lo(FMath::Cos(An) * Ext.X * 1.02f, FMath::Sin(An) * Ext.Y * 1.02f, -Ext.Z * 0.3f + Lk * 42.f);
			X2Draw(GK(P, 230 + k), (k & 1) ? TEXT("Crystal_1") : TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(80.f, float(P->GetActorRotation().Yaw) + FMath::RadiansToDegrees(An), 0.f), Pos + Yq.RotateVector(Lo), FVector(Lk, 0.62f, 0.62f)), FLinearColor(CAuraP.R, CAuraP.G, CAuraP.B, bOwn ? 0.7f : 1.f));
		}
					if (!bPl && !bOwn && Every(G.TnNext[0], 0.40f)) { Shards(Pos + FVector(GapRng.FRandRange(-80.f, 80.f), GapRng.FRandRange(-80.f, 80.f), Ext.Z), 1, 190.f, 0.13f, 0.55f, CAuraP); }
					++NTn[1];
				}
				// ---- 加速パネルの加速中（旗 32）: 入り = 足元の弾ける輪 / 翼の端から後ろへ流れる速さの筋（速いほど長い）+ 床の光の跡 ----
				if (Up & 32) { if (!bR1C) { Burst(Feet, FVector::UpVector, Rm7 * 0.5f, Rm7 * 2.2f, 0.28f, Tc7); } if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::PanelBoost, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }
				if (St & 32)
				{
					const FVector Vd = G.Vel.GetSafeNormal2D();
					const float Sp7 = float(G.Vel.Size2D()) / 100.f;
					if (!Vd.IsNearlyZero() && Sp7 > 6.f && !bR1C)   // 🔴 VFX の本作成・1 回目: 尾は X6PawnTick が描く
					{
						const FVector Rt7 = FVector::CrossProduct(FVector::UpVector, Vd);
						const float Len7 = FMath::Clamp(Sp7 * 0.30f, 2.5f, 9.f) * 100.f;
						for (int32 s7 = 0; s7 < 2; ++s7)
						{
							const FVector A7 = Pos + Rt7 * ((s7 ? 1.f : -1.f) * Ext.Y * 0.95f) - Vd * (Ext.X * 0.4f) - FVector(0.f, 0.f, Ext.Z * 0.3f);
							Strip(GK(P, 204 + s7), A7, A7 - Vd * Len7, A1(Tc7, bOwn ? 0.55f : 1.f), bOwn ? 12.f : 30.f, 2.f, 1.f, 0.35f);
						}
						if (!bOwn) { Strip(GK(P, 206), Feet - Vd * (Ext.X * 0.6f), Feet - Vd * (Ext.X * 0.6f + Len7 * 0.8f), A1(Tc7, 0.7f), 110.f, 2.f, 1.f, 0.5f); }
					}
					++NTn[2];
				}
				// ---- オペレーターの低空飛行: 低空の間 = 船体の下の床に落ちる風の輪（外へ流れる）/ 高空 ↔ 低空の切り替え = 弾ける輪（降りる = 船体と床の 2 つ・上る = 1 つ）----
				if (P->RoleIdx == 3 && G.bFloor)
				{
					const int32 Hc = (HeightM > 7.5f) ? 2 : ((HeightM > 2.2f) ? 1 : 0);   // 0 地上・1 低空・2 高空
					if (Hc != G.TnHc)
					{
						const bool bHeld = (Tw - G.TnHcT) >= 0.6f;   // 離陸・着地の途中で通り過ぎるだけの時は出さない
						if (G.TnHc == 2 && Hc == 1 && bHeld) { Burst(Pos - FVector(0.f, 0.f, Ext.Z), FVector::UpVector, Rm7 * 0.6f, Rm7 * 2.4f, 0.40f, CEnergy); Burst(Feet, FVector::UpVector, Rm7 * 0.4f, Rm7 * 3.0f, 0.55f, CEnergy); ++NTn[3]; if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::FlyShiftDown, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }
						else if (G.TnHc == 1 && Hc == 2 && bHeld) { Burst(Pos + FVector(0.f, 0.f, Ext.Z), FVector::UpVector, Rm7 * 0.5f, Rm7 * 2.0f, 0.35f, CEnergy); ++NTn[3]; if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::FlyShiftUp, 1.f, bOwn ? nullptr : &Pos, XGearCCSound::FOld::None()); } }
						G.TnHc = Hc; G.TnHcT = Tw;
					}
					if (Hc == 1) { X2Draw(GK(P, 207), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Feet, FVector(Rm7 * (1.5f + 0.12f * FMath::Sin(Tw * 5.f)))), A1(CEnergy, bOwn ? 0.30f : 0.55f), 18.f, 1.6f, 1.f, 0.8f); }
				}
				// ---- 巡回する分身（味方にだけ = 味方だけに届く分身の一覧）: 前を左右に探る細い光 + 足元から広がる薄い輪（0.9 秒ごと）= 「探している」。相手の画面には何も足さない（見分けを教えない）----
				if (bAlly && TsTn && TsTn->Decoys.Contains(P))
				{
					const float Yw = float(P->GetActorRotation().Yaw) + 28.f * FMath::Sin(Tw * 2.2f + float(GetTypeHash(P) % 7));
					const FVector Sd7 = FRotator(0.f, Yw, 0.f).Vector();
					Strip(GK(P, 208), Pos + Sd7 * Ext.X, Pos + Sd7 * (Ext.X + 1200.f), A1(Tc7, 0.70f), 24.f, 2.f, 1.f, 0.5f);
		Strip(GK(P, 209), Feet + Sd7 * Ext.X, Feet + Sd7 * (Ext.X + 1200.f), A1(Tc7, 0.45f), 70.f, 2.f, 1.f, 0.6f);
					if (Every(G.TnNext[1], 0.9f)) { Burst(Feet, FVector::UpVector, Rm7 * 0.4f, Rm7 * 3.2f, 0.55f, A1(Tc7, 0.9f)); if (XGearCCSound::TuneSfx()) { XGearCCSound::Play(XGearCCSound::EId::DecoyScout, 1.f, &Pos, XGearCCSound::FOld::None()); } }
		X2DrawSM(GK(P, 240), Bm7, TEXT("HullFx_N"), Bt7, FLinearColor(0.85f, 0.95f, 1.f, 1.f), 0.f, 6.f, 0.75f, 0.f);
		if (bPl)
		{
			// 🔴 外しの回 14: 頭上の小さい輪（カメラへ向く・味方にだけ出る所は前と同じ）
			const FVector Hp4 = Pos + FVector(0.f, 0.f, Ext.Z + 70.f + 6.f * FMath::Sin(Tw * 3.f));
			X2Draw(GK(P, 241), TEXT("Ring"), TEXT("ThreadFlat_N"), FTransform(FaceZ(CamP - Hp4), Hp4, FVector(0.30f * Sz * (1.f + 0.06f * FMath::Sin(Tw * 4.f)))), FLinearColor(0.42f, 0.72f, 1.f, 1.f), 0.f, 0.f, 3.4f, 0.f);   // 直し 2 回目: 昼の空に溶けた（批評役 r2）= 少し大きく・縁を濃く
			XGearCCFx2::PlainNote(14);
		}
		else X2Draw(GK(P, 241), TEXT("Crystal_0"), TEXT("CrystalS_N"), FTransform(FRotator(90.f, Tw * 120.f, 0.f), Pos + FVector(0.f, 0.f, Ext.Z + 70.f + 6.f * FMath::Sin(Tw * 3.f)), FVector(1.25f, 1.5f, 1.5f)), FLinearColor(0.80f, 0.92f, 1.f, 1.f));
					++NTn[4];
				}
				// ---- スキャン・追尾の印の付いた敵（味方だけに届く印の一覧）: 効果の間だけ、足元に味方の色の回る輪（いつもの照準の枠と別の印 = 批評 r2・敵役）----
				if (!bAlly && TsTn)
				{
					bool bMk7 = false;
					for (const FXGearCCMark& Mk7 : XGearCCJam::Marks(TsTn)) { if (Mk7.Target == P && NowS < Mk7.EndTime) { bMk7 = true; break; } }
					if (bMk7)
					{
						const FLinearColor Cm7 = A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f);
						X2Draw(GK(P, 242), TEXT("RingThin"), TEXT("Glyph_N"), FTransform(FRotator(0.f, -Tw * 70.f, 0.f), Feet, FVector(Rm7 * 1.35f)), Cm7, 3.f, 0.f, 0.95f, 0.f);
						X2Draw(GK(P, 243), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Feet, FVector(Rm7 * 1.10f)), A1(Cm7, 0.7f), 12.f, -1.2f, 0.8f, 0.6f);
					}
				}
				// ---- 結晶の輪の見えない縁（自分だけ）: 飛んでいて輪の帯に止められた時だけ、止められた所に薄い光の幕（0.6 秒で消える）----
				if (bOwn && P->Move)
				{
					if (P->Move->FlyRingStops != G.TnRingStops) { G.TnRingStops = P->Move->FlyRingStops; G.TnRingAt = Tw; }
					const float Ra = Tw - G.TnRingAt;
					if (Ra < 0.6f)
					{
						const FVector2D Pr(Pos.X, Pos.Y);
						const float Rr = float(Pr.Size());
						if (Rr > 100.f)
						{
							const float RingMidCm = (Tune::FlyRingInM + Tune::FlyRingOutM) * 50.f;
							const float Rc = (Rr > RingMidCm) ? Rr - 220.f : Rr + 220.f;   // 帯の側へ 2.2 m
							const float A0 = FMath::Atan2(float(Pr.Y), float(Pr.X));
							const float Kf = 1.f - GEi(Ra / 0.6f);
							for (int32 j = -4; j <= 4; ++j)
							{
								const float Aj = A0 + float(j) * 170.f / Rc;
								const FVector Bj(FMath::Cos(Aj) * Rc, FMath::Sin(Aj) * Rc, G.FloorZ + 20.f);
								Strip(GK(P, 210 + (j + 4)), Bj, Bj + FVector(0.f, 0.f, 620.f), A1(CEnergy, 0.50f * Kf * (1.f - FMath::Abs(float(j)) / 5.f)), 26.f, 2.f, 1.f, 0.7f);
							}
							++NTn[5];
						}
					}
				}
			}
			// ---- G16 突進の間（0.35 秒）= 機体の残像（0.06 秒ごと・冷めて縮む）+ 床を擦る火花 + 床の短い筋。自分の突進は残像を出さない（追いカメラと機体の間に重なる）----
			const float Spd = float(G.Vel.Size2D()) / 100.f;
			if (G.LastT == Tw) { G.FastN = (Spd > 45.f && Spd < 110.f) ? G.FastN + 1 : 0; }   // 窓ごとに数える（🔴 g1 B2: 置き直し = 1 窓だけ速い = 突進と読み違えた）
			if (P->RoleIdx == 0 && G.FastN >= 2 && Tw - G.DashT > 0.6f)
			{
				if (bVis)
				{
					G.DashT = Tw; G.DashFrom = Pos - G.Vel.GetSafeNormal2D() * 300.f; G.DashHit.Reset(); G.GhostNext = Tw;
					// 🔴 r2: 「溜めが無く、いきなり接触」（批評）= 突進の前は網に届かない → 出た所をはっきり: 床の弾ける輪 + 塵 + 後ろへ跳ぶ火花
					const FVector Df(G.DashFrom.X, G.DashFrom.Y, G.FloorZ + 8.f);
					Burst(Df, FVector::UpVector, 0.6f, 3.4f, 0.32f, A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f));
					XGearCCFx2::GapFx(W, TEXT("BlastDust"), Df, GUp, bAlly);
					XGearCCFx2::GapFx(W, TEXT("DashSpark"), Df + FVector(0.f, 0.f, 10.f), (-G.Vel.GetSafeNormal2D() + FVector(0.f, 0.f, 0.5f)).Rotation(), bAlly);
				}
			}
			if (Tw - G.DashT < 0.40f && bVis)
			{
				if (!bOwn && !bPl && Tw >= G.GhostNext)   // 🔴 外しの回 17: 残像（機体の写しの縁）= 近くで赤い薄い板の重なりに見えた → 仮の見えでは後ろへ伸びる光の帯だけ
				{
					G.GhostNext = Tw + 0.08f;
					FGapFx Fx; Fx.Kind = GxGhost; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.26f; Fx.Mesh = P->Body->GetStaticMesh(); Fx.X = P->Body->GetComponentTransform(); Fx.Col = XGearCCCfg::TeamColor(P->Team, Lt); Fx.Col.A = 1.f;
					AddFx(Fx);
				}
				if (Every(G.FxNext[8], 0.05f)) { XGearCCFx2::GapFx(W, TEXT("DashSpark"), Feet + FVector(0.f, 0.f, 8.f), (-G.Vel.GetSafeNormal2D() + FVector(0.f, 0.f, 0.35f)).Rotation(), bAlly); }
				// G14 突進の当たり（本人以外の画面）= 規則と同じ距離（押す半径の和 + 1 m・高さ 3 m）に入った相手へ 1 回
				if (!bOwn && P->Move)   // 🔴 r5 監査 破-1（N-7・docs/86 §5b）: 自分の突進の当たりは手元の推しで先に出さない = サーバーの当たりの知らせ（ClientHit）が機体の光を出す（r4 で外した !bOwn を戻した）
				{
					for (AXGearCCPawn* Q : FrPawns)
					{
						if (!Q || Q == P || Q == Me || Q->Team == P->Team || Q->bDead || !Q->Move || G.DashHit.Contains(Q) || Q->InOwnBaseZone() || P->InOwnBaseZone()) { continue; }   // 🔴 監査 a: CanHarm の安全地帯
						const FVector To = Q->GetActorLocation() - Pos;
						if (FMath::Abs(To.Z) > 300.f || To.Size2D() > P->Move->PushRCm + Q->Move->PushRCm + Skill::DashTouchM * 100.f) { continue; }
						G.DashHit.Add(Q);
						FGapPawn* GqP = GapP.Find(Q);
						if (!GqP || Q->IsLookGone() || !Seen(Q, *GqP)) { continue; }
						FGapPawn& Gq = *GqP;
						const FVector Hp = Pos + To * 0.5f + FVector(0.f, 0.f, 40.f);
						if (Q != Me) { AddHullGlow(Q, Hp, P->Team, 2); }
						XGearCCFx2::GapFx(W, TEXT("SkillHit"), Hp, To.Rotation(), P->Team == Lt);
						// 🔴 r2: 「小さな赤い点 1 つ」（批評）= 当たった所の弾ける輪 + 欠片（重さ）
						// r3: 弾ける輪は「作図の円」に見えた（批評）= 輪を外し、欠片を増やして重さを
						Shards(Hp, 8, 460.f, 0.30f, 0.60f, A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f));
						// r5: 「接触の瞬間に何も無い」（批評 r4）= 当たった相手の船体が攻め手の色で閃く（0.28 秒）
						if (Q->Body && Q->Body->GetStaticMesh()) { FGapFx Gq2; Gq2.Kind = GxGhost; Gq2.Key = NewKey(); Gq2.T0 = Tw; Gq2.Dur = 0.28f; Gq2.Mesh = Q->Body->GetStaticMesh(); Gq2.X = Q->Body->GetComponentTransform(); Gq2.Col = A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f); Gq2.F0 = 0.75f; AddFx(Gq2); }
						XGearCCFx2::GapFx(W, TEXT("SkillHit"), Hp + FVector(0.f, 0.f, 20.f), GUp, P->Team == Lt);
						Gq.StreakT = Tw; Gq.StreakFrom = Q->GetActorLocation();
						++NGap[14];
					}
				}
			}
			if (G.DashT > 0.f && Tw - G.DashT >= 0.40f && Tw - G.DashT < 0.40f + Dt + 0.001f && bVis)
			{
				// 床の短い筋（突進の道のり・0.35 秒で冷める）
				FGapFx Fx; Fx.Kind = GxStreak; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.40f; Fx.A = FVector(G.DashFrom.X, G.DashFrom.Y, G.FloorZ + 4.f); Fx.B = Feet + FVector(0.f, 0.f, -2.f); Fx.Col = XGearCCCfg::TeamColor(P->Team, Lt); Fx.F0 = 140.f;
				AddFx(Fx);
				++NGap[16];
			}
			// 押された筋（技の当たりの後 0.45 秒・押された向き = 位置の差）
			if (Tw - G.StreakT < 0.45f && bVis && !bOwn && FVector::DistSquared2D(Pos, G.StreakFrom) > FMath::Square(80.f))   // 🔴 g1: 自機の筋は追いカメラの前を横切る太い帯に写った = 自機には描かない
			{
				const FVector Bk = G.StreakFrom;
				DrawX2Beam(GK(P, 17), FVector(Bk.X, Bk.Y, Pos.Z + 30.f), Pos + FVector(0.f, 0.f, 30.f), A1(FLinearColor(1.f, 0.92f, 0.82f, 1.f), 0.55f * (1.f - GEi((Tw - G.StreakT) / 0.45f))), 40.f, 0.f, 0.5f, 0.f);
			}
			// ---- G30 飛んでいる間 = 機体の下へ吹く光の柱 + 下へ滑る輪 + 真下の床の影の輪（高さが読める）+ 低い時に床の塵 ----
			const bool bFly = (P->RoleIdx == 3) && ((bOwn && P->Move && P->Move->bFlying) || (HeightM > 2.6f && G.bFloor));   // 🔴 監査 c: 他機の bFlying は届かない = 高さだけ
			if (bFly && bVis)
			{
				const bool bGrace = bOwn && P->Move && P->Move->FlyGraceT > 0.f && !P->Move->bAutoLand;   // G31: 自分の EN 切れ = 吹く光が琥珀にちらつく
				const FLinearColor Tc = bGrace ? CStun : A1(XGearCCCfg::TeamColor(P->Team, Lt), 1.f);
				const float Fl = bGrace ? (0.35f + 0.65f * float(GapRng.FRand() > 0.35f)) : (0.85f + 0.15f * FMath::Sin(Tw * 31.f));
				// 🔴 r4: 1 本の縦の帯は「着地の予定の柱と同じ形」に読まれた（批評 r3）= 機体の下へ開く 3 本の噴き出し（真ん中が長い・ちらつく）
					for (int32 j = 0; j < 3; ++j)
					{
						const float Sj = float(j - 1);
						const float Lj = (j == 1 ? 230.f : 150.f) + 30.f * FMath::Sin(Tw * 29.f + float(j) * 2.1f);
						const FVector Rj = P->GetActorRightVector() * (Sj * Ext.Y * 0.45f);
						const FVector Aj = Pos + Rj - FVector(0.f, 0.f, 25.f);
						const FVector Bj = Aj + (FVector(0.f, 0.f, -1.f) + P->GetActorRightVector() * (Sj * 0.35f) - P->GetActorForwardVector() * 0.25f).GetSafeNormal() * Lj;
						Strip(GK(P, (j == 1) ? 18 : (23 + j / 2)), Aj, Bj, FLinearColor(Tc.R, Tc.G, Tc.B, 0.95f * Fl), ((j == 1) ? 70.f : 44.f) * Sz, 2.f, 1.f, 0.7f);   // r5: 淡い桃色の帯（批評 r4）= チームの色のまま
					}
				if (!bOwn && P->Body && P->Body->GetStaticMesh()) { X2DrawSM(GK(P, 27), P->Body->GetStaticMesh(), TEXT("HullFx_N"), P->Body->GetComponentTransform(), Tc, 0.f, 6.f, 0.40f * Fl, 0.f); }   // r5: 「飛んでいる機体の側に何も無い」（批評 r4）= 船体の縁が光る
				for (int32 r = 0; r < 2; ++r)
				{
					const float U = FMath::Frac(Tw * 2.2f + float(r) * 0.5f);
					X2Draw(GK(P, 19 + r), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Pos - FVector(0.f, 0.f, 50.f + 170.f * GEi(U)), FVector(0.45f + 0.55f * GEo(U))), Tc, 8.f, 0.f, 0.75f * (1.f - U) * Fl, 0.f);
				}
				if (G.bFloor)
				{
					// 🔴 g1 B3: 床の影の輪は明るい床で淡い楕円だった・機体は画面の上の外へ出る = 輪を濃く + 床から機体まで立つ細い光の線（高さと居場所が読める）
					X2Draw(GK(P, 21), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Feet, FVector(1.2f + 0.06f * HeightM)), A1(Tc, 0.95f), 10.f, -0.6f, 0.95f, 0.8f);
					Strip(GK(P, 22), Feet, Feet + FVector(0.f, 0.f, FMath::Max(HeightM - 1.0f, 0.2f) * 100.f), FLinearColor(Tc.R * 0.6f, Tc.G * 0.6f, Tc.B * 0.6f, 0.85f), 14.f * Sz, 2.f, 0.9f, 0.85f);
						if (HeightM < 8.f && Every(G.FxNext[9], 0.30f)) { XGearCCFx2::GapFx(W, TEXT("FlyDust"), Feet, GUp, bAlly); }
					}
					++NGap[30];
			}
		}
		for (auto It = GapP.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
	}

	// ════ 区画（全員に届く）: 道（G2 G3 G28 G29）・回復の区画の中（G27）・衝撃（G14 G18）・レイ（G14）════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Field);
		TSet<uint32> LiveRoads;
		for (const FXGearCCField& Fd : GS->Fields)
		{
			const uint32 Fk = HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.EndTime * 10.f))), uint32(Fd.Kind));
			const bool bNew = !GapFieldSeen.Contains(Fk);
			if (bNew) { GapFieldSeen.Add(Fk); if (GapFieldSeen.Num() > 512) { GapFieldSeen.Reset(); GapFieldSeen.Add(Fk); } }
			const FLinearColor Tc = A1(XGearCCCfg::TeamColor(Fd.Team, Lt), 1.f);
			if (Fd.Kind == 6)
			{
				if (NowS >= Fd.EndTime) { continue; }   // 終わった道は記録を作らない（終わりの効果は記録の側から 1 回）
				FGapRoad& R = GapRoads.FindOrAdd(Fk);
				if (R.SeenT <= 0.f)
				{
					R.SeenT = Tw; R.Pos = FVector(Fd.Pos); R.Yaw = Fd.Yaw; R.Len = Fd.Len; R.R = Fd.R; R.End = Fd.EndTime; R.Start = Fd.StartTime; R.Team = Fd.Team;
					float Fz = 0.f; FloorZ(FVector(Fd.Pos), 600.f, Fz); R.FloorZ = Fz;
				}
				LiveRoads.Add(Fk);
				const FVector Dw = FRotator(0.f, Fd.Yaw, 0.f).Vector(), Pw(-Dw.Y, Dw.X, 0.f);
				const FVector S0(Fd.Pos.X, Fd.Pos.Y, R.FloorZ + 4.f);
				const float Lr = Fd.Len * 100.f, Hw = Fd.R * 100.f;
				if (NowS < Fd.StartTime)
				{
					// G2 溜め = 始まりの端から先へ走る光の頭（減速）
					const float K = GEo((Tw - R.SeenT) / FMath::Max(Alt::RoadDelaySec, 0.05f));
					Strip(GK(this, 0x100 | (Fk & 0xFF)), S0 + Dw * (Lr * K) - Pw * Hw + FVector(0.f, 0.f, 8.f), S0 + Dw * (Lr * K) + Pw * Hw + FVector(0.f, 0.f, 8.f), A1(Tc, 1.f - 0.3f * K), 46.f, 0.f, 1.f);   // 🔴 g1 B2: Road_N の帯は淡かった = 明るい帯の頭
					Strip(GK(this, 0x200 | (Fk & 0xFF)), S0 + Dw * (Lr * K * 0.82f) - Pw * Hw + FVector(0.f, 0.f, 6.f), S0 + Dw * (Lr * K * 0.82f) + Pw * Hw + FVector(0.f, 0.f, 6.f), A1(Tc, 0.45f * (1.f - K)), 24.f, 0.f, 0.6f);
					++NGap[2];
				}
				else if (NowS < Fd.EndTime)
				{
					// 🔴 r2: 「道の幅が読めない・終わりの合図が無い」（批評）= 両端の縁に明るい線（芯の一本）+ 終わる 0.7 秒前から縁が瞬く
					{
						const float Left = Fd.EndTime - NowS;
						const float Bl = (Left < 0.7f) ? (0.30f + 0.70f * float(FMath::Frac(Tw * 7.f) > 0.45f)) : 1.f;
						for (int32 sd = -1; sd <= 1; sd += 2)
						{
							const float Ac0 = FMath::Clamp(float(FVector::DotProduct(CamP - S0, Dw)) + 600.f, 0.f, Lr * 0.9f);   // r3: カメラの近く 6 m の内は描かない
							const FVector E0 = S0 + Pw * (Hw * float(sd)) + Dw * Ac0 + FVector(0.f, 0.f, 6.f), E1 = S0 + Pw * (Hw * float(sd)) + Dw * Lr + FVector(0.f, 0.f, 6.f);
							Strip(GK(this, 0x300 | (Fk & 0x7F) | (sd > 0 ? 0x80 : 0)), E0, E1, FLinearColor(Tc.R * 0.7f, Tc.G * 0.7f, Tc.B * 0.7f, 0.95f * Bl), 18.f, 2.f, 1.f, 0.8f);
						}
					}
					// G3 副 = 縁を走るきらめき / 地 = 帯の上を漂う粒
					if (Every(R.GlintNext, 0.12f))
					{
						const float U = GapRng.FRand(); const float Sd = (GapRng.FRand() > 0.5f) ? 1.f : -1.f;
						XGearCCFx2::GapFx(W, TEXT("RoadGlint"), S0 + Dw * (Lr * U) + Pw * (Hw * Sd * (GapRng.FRand() > 0.3f ? 0.95f : GapRng.FRand())) + FVector(0.f, 0.f, 12.f), GUp, Fd.Team == Lt);
					}
					++NGap[3];
					// G28 道の上の機体（規則 = 長方形の内・効き始めた後）: 味方 = 追い風の筋 2 本 / 敵 = 前から押し返す山形
					for (AXGearCCPawn* P : FrPawns)
					{
						if (!P || P->bDead || P->IsLookGone()) { continue; }
						const FVector D = P->GetActorLocation() - FVector(Fd.Pos);
						const float Al = float(FVector::DotProduct(D, Dw)), Ac = float(FVector::DotProduct(D, Pw));
						if (Al < 0.f || Al > Lr || FMath::Abs(Ac) > Hw || FMath::Abs(D.Z) > 600.f) { continue; }   // 🔴 監査 b: 規則と同じ ±6 m
						{ const float Kr = float((P->Team == Fd.Team) ? Fd.AllyPct : Fd.FoePct) / 100.f; if (FMath::IsNearlyEqual(Kr, 1.f) || (Kr < 1.f && P->InOwnBaseZone())) { continue; } }   // 規則（XGearCCMovement の道の窓）と同じ
						FGapPawn* GpP = GapP.Find(P);
						if (!GpP || !Seen(P, *GpP)) { continue; }
						FGapPawn& Gp = *GpP;
						const FVector Pp = P->GetActorLocation();
						FVector Mv = Gp.Vel.GetSafeNormal2D();
						if (Mv.IsNearlyZero()) { Mv = Dw; }
						const FVector Rt(-Mv.Y, Mv.X, 0.f);
						if (P->Team == Fd.Team)
						{
								for (int32 s = -1; s <= 1; s += 2) { DrawX2Beam(GK(P, 30 + (s > 0 ? 1 : 0)), Pp + Rt * (95.f * float(s)) - Mv * 300.f + FVector(0.f, 0.f, 10.f), Pp + Rt * (80.f * float(s)) + Mv * 60.f + FVector(0.f, 0.f, 20.f), A1(Tc, 1.f), 34.f, 1.f, 1.f, 0.f, 0.5f); }   // r3: 「道の上の機体に速くなった印が無い」= 太い流れの筋
							if (Every(Gp.FxNext[10], 0.14f)) { XGearCCFx2::GapFx(W, TEXT("RoadGlint"), Pp - Mv * 180.f + FVector(0.f, 0.f, 20.f), GUp, Fd.Team == Lt); }
						}
						else
						{
							X2Draw(GK(P, 32), TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, Fd.Yaw + 180.f, 0.f), FVector(Pp.X, Pp.Y, R.FloorZ + 6.f) + Dw * 260.f, FVector(2.6f, 1.6f, 1.f)), Tc, 260.f, 2.2f, 0.85f, 0.f);
						}
						++NGap[28];
					}
				}
				continue;
			}
			if (NowS >= Fd.EndTime) { continue; }
			if (Fd.Kind == 1)
			{
				// G27 回復の区画の中の味方（規則 = 半径の内・高さ ±6 m・同じチーム）= 昇る「＋」+ 足元の受ける輪（脈 1 秒）
				for (AXGearCCPawn* P : FrPawns)
				{
					if (!P || P->bDead || P->IsLookGone() || P->Team != Fd.Team) { continue; }
					const FVector D = P->GetActorLocation() - FVector(Fd.Pos);
					if (D.Size2D() > Fd.R * 100.f || FMath::Abs(D.Z) > 600.f) { continue; }
					FGapPawn* GpP = GapP.Find(P);
					if (!GpP || !Seen(P, *GpP)) { continue; }
					FGapPawn& Gp = *GpP;
					const float Pl = FMath::Frac(Tw * 1.0f + float(GetTypeHash(P) % 97) * 0.01f);
					// 🔴 r2: 足元の輪は「一様な太い緑の帯 = デバッグの円」に見えた（批評）= 船体の緑の縁が 1 秒ごとに脈打つ（自機は追いカメラの近く = 弱く）
					if (P->Body && P->Body->GetStaticMesh()) { X2DrawSM(GK(P, 33), P->Body->GetStaticMesh(), TEXT("HullFx_N"), P->Body->GetComponentTransform(), CHeal, 0.f, 6.f, (0.32f + 0.38f * (1.f - GEi(Pl))) * ((P == Me) ? 0.5f : 1.f), 0.f); }
					{
						// r3: 「回復中は色だけで形が無く、チームの青と紛れる」（批評）= 足元の緑の斜線の輪（1 秒ごとに内へ締まって脈打つ）
						const FVector Ext2 = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
						X2Draw(GK(P, 150), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FRotator(0.f, Tw * 40.f, 0.f), FVector(P->GetActorLocation().X, P->GetActorLocation().Y, Gp.FloorZ + 8.f), FVector((FMath::Max(Ext2.X, Ext2.Y) + 50.f) / 100.f * (1.15f - 0.2f * GEo(Pl)) * ((P == Me) ? 0.55f : 1.f))), A1(CHeal, 1.f), 10.f, -0.5f, 0.9f * (1.f - 0.5f * GEi(Pl)) * ((P == Me) ? 0.35f : 1.f), 0.f);   // r5: 自機の輪は画面の下 4 割を染めた（批評 r4）
					}
					if (Every(Gp.FxNext[11], 0.55f)) { XGearCCFx2::GapFx(W, TEXT("HealPlus"), P->GetActorLocation() + FVector(0.f, 0.f, 80.f), GUp, true); }
					++NGap[27];
				}
			}
			if (Fd.Kind == 5 && bNew && !FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f))
			{
				// ゲートインパクト: G18 その側の制圧 × 2（規則 = 6 秒）/ G14 範囲の内の相手（規則 = 半径の内・高さ ±6 m）への当たり
				GapCapUntil[FMath::Clamp(int32(Fd.Team), 0, 1)] = Fd.EndTime - Skill::ImpactFxSec + Skill::ImpactCapSec;   // 🔴 監査 破-2: サーバーの時刻（使った時刻 + 6 秒）
				const bool bMine = Me && Me->Team == int32(Fd.Team) && Me->RoleIdx == 0 && FVector::DistSquared2D(Me->GetActorLocation(), FVector(Fd.Pos)) < FMath::Square(250.f);
				// 🔴 r5 監査 問い 2: 履歴の窓 = 使った時刻（区画の終わり − 見えの長さ = サーバーの時刻）からの経過 + 標本 1 つ（0.05 秒）/ 打つ側が自陣の拠点の中で使うと規則（CanHarm）は誰にも効かない = 見えも出さない
				const float UseAge = FMath::Clamp(NowS - (Fd.EndTime - Skill::ImpactFxSec), 0.f, 1.0f);
				bool bCasterBase = false;
				if (const UXGearCCBoard* Bd = UXGearCCBoard::Get(W)) { const FVector2D Hp2 = UXGearCCBoard::WorldToMap(FVector(Fd.Pos)); for (const FXGearCCSite& Sb : Bd->Sites) { if (Sb.Kind == TEXT("base") && Sb.Team == int32(Fd.Team) && FVector2D::Distance(Hp2, Sb.P) <= BaseZoneRM) { bCasterBase = true; } } }
				for (AXGearCCPawn* Q : FrPawns)
				{
					if (bMine || bCasterBase || !Q || Q == Me || Q->bDead || Q->IsLookGone() || Q->Team == int32(Fd.Team) || Q->InOwnBaseZone()) { continue; }   // r5 監査: 自機は持ち主だけの被弾の知らせ（HitFrom）に任せる   // 🔴 監査 a: 打たれる側の安全地帯
					const FVector To = Q->GetActorLocation() - FVector(Fd.Pos);
					FGapPawn* GqP = GapP.Find(Q);
					// 🔴 r4: 押し出された後の位置で判定すると半径の外 = 押された機体に当たりが出なかった（批評 r3「押し出された味方に当たりの印が無い」）= 0.35 秒の位置の履歴のどれかが内なら当たり
					bool bInR = FMath::Abs(To.Z) <= 600.f && To.Size2D() <= Fd.R * 100.f;
					for (int32 hk = 0; GqP && !bInR && hk < 6; ++hk)
					{
						if (GqP->HT[hk] < Tw - UseAge - 0.05f) { continue; }
						const FVector Th = GqP->HPos[hk] - FVector(Fd.Pos);
						bInR = FMath::Abs(Th.Z) <= 600.f && Th.Size2D() <= Fd.R * 100.f;
					}
					if (!bInR) { continue; }
					if (!GqP || !Seen(Q, *GqP)) { continue; }
					FGapPawn& Gq = *GqP;
					const FVector Hp = Q->GetActorLocation() - To.GetSafeNormal2D() * 90.f + FVector(0.f, 0.f, 30.f);
					if (Q != Me) { AddHullGlow(Q, Hp, int32(Fd.Team), 2); }
					XGearCCFx2::GapFx(W, TEXT("SkillHit"), Hp, (-To).Rotation(), int32(Fd.Team) == Lt);
					Shards(Hp, 7, 440.f, 0.28f, 0.55f, A1(XGearCCCfg::TeamColor(int32(Fd.Team), Lt), 1.f));   // r3: 輪を外す（作図の円）
					Gq.StreakT = Tw; Gq.StreakFrom = Q->GetActorLocation();
					++NGap[14];
				}
			}
			if (Fd.Kind == 4 && bNew) { FGapRay Ry; Ry.Pos = FVector(Fd.Pos); Ry.R = Fd.R; Ry.End = Fd.EndTime; Ry.Team = Fd.Team; GapRays.Add(Fk, Ry); }
		}
		// G14 レイの着弾（規則 = 区画の終わりの時刻・半径の内・高さ ±6 m・相手のチーム）
		for (auto It = GapRays.CreateIterator(); It; ++It)
		{
			const FGapRay& Ry = It.Value();
			if (NowS < Ry.End) { continue; }
			const bool bMine = Me && Me->Team == Ry.Team && Me->RoleIdx == 3 && Tw - GapUseFAt < Skill::RayWindupSec + 1.0f;
			if (NowS < Ry.End + 0.5f && !bMine)
			{
				for (AXGearCCPawn* Q : FrPawns)
				{
					if (!Q || Q == Me || Q->bDead || Q->IsLookGone() || Q->Team == Ry.Team || Q->InOwnBaseZone()) { continue; }   // 🔴 監査 a: 打たれる側の安全地帯
					const FVector To = Q->GetActorLocation() - Ry.Pos;
					if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Ry.R * 100.f) { continue; }
					FGapPawn* GqP = GapP.Find(Q);
					if (!GqP || !Seen(Q, *GqP)) { continue; }
					FGapPawn& Gq = *GqP;
					if (Q != Me) { AddHullGlow(Q, Q->GetActorLocation() + FVector(0.f, 0.f, 80.f), Ry.Team, 2); }
					XGearCCFx2::GapFx(W, TEXT("SkillHit"), Q->GetActorLocation() + FVector(0.f, 0.f, 70.f), GDown, Ry.Team == Lt);
					++NGap[14];
				}
			}
			It.RemoveCurrent();
		}
		// G29 道が終わる = 縁の線が両端から真ん中へ縮む（加速）+ 山形がほどけて昇る粒
		for (auto It = GapRoads.CreateIterator(); It; ++It)
		{
			FGapRoad& R = It.Value();
			if (LiveRoads.Contains(It.Key()) && NowS < R.End - 0.02f) { continue; }
			if (!R.bDone && NowS < R.End + 1.0f)
			{
				R.bDone = true;
				FGapFx Fx; Fx.Kind = GxRoadEnd; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.50f; Fx.A = FVector(R.Pos.X, R.Pos.Y, R.FloorZ + 4.f); Fx.F0 = R.Yaw; Fx.F1 = R.Len; Fx.C = FVector(R.R, 0.f, 0.f); Fx.Col = A1(XGearCCCfg::TeamColor(R.Team, Lt), 1.f);
				AddFx(Fx);
				for (int32 q = 1; q <= 3; ++q) { XGearCCFx2::GapFx(W, TEXT("RoadEnd"), Fx.A + FRotator(0.f, R.Yaw, 0.f).Vector() * (R.Len * 25.f * float(q)) + FVector(0.f, 0.f, 20.f), GUp, R.Team == Lt); }
				{
					// 🔴 r4: 「縁の線が透明度だけで等速に薄れる」（批評 r3）= 左右の縁の真ん中で縁が砕けて散る
					const FVector Dw2 = FRotator(0.f, R.Yaw, 0.f).Vector(), Pw2(-Dw2.Y, Dw2.X, 0.f);
					for (int32 e = -1; e <= 1; e += 2) { Shards(Fx.A + Dw2 * (R.Len * 50.f) + Pw2 * (R.R * 100.f * float(e)) + FVector(0.f, 0.f, 15.f), 6, 260.f, 0.26f, 0.70f, Fx.Col); }
				}
				++NGap[29];
			}
			if (R.bDone && (NowS > R.End + 0.5f || !LiveRoads.Contains(It.Key()))) { It.RemoveCurrent(); }
		}
		// G18 制圧 × 2 の 6 秒 = その側の機体の足元に二重の輪（外へ速く流れる山形・内の輪が残りの秒で縮む）
		for (int32 t = 0; t < 2; ++t)
		{
			if (NowS >= GapCapUntil[t]) { continue; }
			const float Rem = (GapCapUntil[t] - NowS) / Skill::ImpactCapSec;
			const FLinearColor Tc = A1(XGearCCCfg::TeamColor(t, Lt), 1.f);
			for (AXGearCCPawn* P : FrPawns)
			{
				if (!P || P->Team != t || P->bDead || P->IsLookGone()) { continue; }
				FGapPawn* GpP = GapP.Find(P);
				if (!GpP || !Seen(P, *GpP)) { continue; }
				FGapPawn& Gp = *GpP;
				const FVector Ft(P->GetActorLocation().X, P->GetActorLocation().Y, Gp.FloorZ + 8.f);
				const float In = GEo((Skill::ImpactCapSec - (GapCapUntil[t] - NowS)) / 0.3f);
				// 🔴 r2: 足元の細い二重の輪は衝撃の輪と同じ形で「何の効果か・あと何秒か読めない」（批評）= 機体の周りを速く回る結晶 2 つ（= × 2）と弧の尾・残り 25% で瞬く
				const float Bl = (Rem < 0.25f) ? (0.35f + 0.65f * float(FMath::Frac(Tw * 5.f) > 0.5f)) : 1.f;
				const float Rr = 175.f;
				if (X6On(2)) { X6LateAdd(P, true, P == Me, true, Skill::ImpactCapSec - (GapCapUntil[t] - NowS), GapCapUntil[t] - NowS, Bl, Tc); ++NGap[18]; continue; }   // 🔴 VFX の本作成・1 回目
				if (bPl)
				{
					// 🔴 外しの回 9: 足元の輪（細い輪 + その上を速く回る短い弧 2 本 + 昇る筋。最後の 1/4 は瞬く = 前の見えと同じ合図）
					const bool bMe9 = (P == Me);
					const FVector Ex9 = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
					const float R9 = FMath::Max(Ex9.X, Ex9.Y), Hm9 = float(P->GetActorLocation().Z - Gp.FloorZ) / 100.f;
					const FVector B9 = (Gp.bFloor && Hm9 < 3.f) ? Ft : P->GetActorLocation() - FVector(0.f, 0.f, Ex9.Z + 14.f);
					const float Sz9 = bMe9 ? 1.f : FMath::Clamp(float(FVector::Dist(CamP, B9)) / 800.f, 1.f, 2.4f);
					const float Ro9 = bMe9 ? 1.10f : 1.18f, Go9 = bMe9 ? 0.34f : 0.52f;
					Belt(GK(P, 34), B9, FRotator::ZeroRotator, R9 * Ro9 * (1.4f - 0.4f * In), bMe9 ? 4.f : 6.f * Sz9, A1(Tc, 0.85f * Bl * In));
					//   直し 1 回目（批評役 r1「拠点・2 倍 を言う物が無い」+ 色を抜くと 1・6 と見分けが付かない）: 外の輪 = 向かい合う 2 本の弧（= × 2）が先を太くして速く回る
					//   直し 2 回目（批評役 r2「味方の強化までは分かるが『速い』が無い・効く範囲の輪にも見える」）: 弧を短く（長い弧 2 本は、止まった画で丸い輪に見えた）・太く・速く。輪から上へ抜ける細い筋 4 本 = 強くなっている
					BeltA(GK(P, 35), B9, FRotator(0.f, FMath::Fmod(Tw * 320.f, 360.f), 0.f), R9 * (Ro9 + 0.06f + Go9 * 0.45f) * (1.4f - 0.4f * In), (bMe9 ? 11.f : 15.f * Sz9), A1(Tc, 0.95f * Bl * In), 1.9f, 2.f, 1.08f, 0.30f);   // 🔴 網の監査 3 巡目（気づき 3）: 弧の長さで残りの秒を出すのをやめた = 敵にも見える印なので、前の見えと同じ「最後の 1/4 の瞬き」だけ
					const FVector Tc9 = (CamP - B9).GetSafeNormal2D();
					for (int32 k = 0; k < 4; ++k)
					{
						const float Ph9 = FMath::Frac(Tw * 1.7f + float(k) * 0.38f);
						const float Dg9 = bMe9 ? ((k & 1) ? 1.f : -1.f) * (62.f + 34.f * float(k >> 1)) + 180.f : (float(k) - 1.5f) * 44.f;   // 自機 = 機体の左右の脇（照準と機体を隠さない）・ほかの機体 = カメラの側の 4 か所
						const FVector Pp9 = B9 + Tc9.RotateAngleAxis(Dg9, FVector::UpVector) * (R9 * (Ro9 + 0.03f));
						const float Hh9 = (bMe9 ? 95.f : 150.f * FMath::Sqrt(Sz9)) * Ph9, Ln9 = (bMe9 ? 46.f : 78.f * FMath::Sqrt(Sz9)) * (0.45f + 0.55f * FMath::Min(Ph9 / 0.3f, 1.f));
						Comet(GK(P, 330 + k), Pp9 + FVector(0.f, 0.f, FMath::Max(Hh9 - Ln9, 0.f)), Pp9 + FVector(0.f, 0.f, Hh9 + 4.f), A1(Tc, 0.95f * Bl * In * FMath::Clamp((1.f - Ph9) / 0.35f, 0.f, 1.f)), bMe9 ? 3.8f : 6.5f * Sz9, 2.2f, 0.60f);
					}
					XGearCCFx2::PlainNote(9);
				}
				for (int32 k = 0; k < 2 && !bPl; ++k)
				{
					// r3: 自機の周りを回る輪は照準のすぐ下と計器の脇を横切った（批評）= 自機は左右の翼の先で小さく回る 2 つ / ほかの機体は周りを回る
					const bool bMeC = (P == Me);
					const FVector ExC = P->Hull ? FVector(P->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
					const float An = Tw * (bMeC ? 9.f : 6.5f) + float(k) * PI + float(GetTypeHash(P) % 7);
					const float Rr2 = bMeC ? 18.f : Rr;   // r4c: 自機は小さく回る
					// 🔴 r4: 自機の翼の先の 2 つは地平の左右の「水色の平たい板」に写った（批評 r3）= 画面の位置から（翼の上）
					const FVector Ce = bMeC ? OwnOn((k == 0) ? 0.32f : 0.68f, 0.40f, P->GetActorLocation() + P->GetActorRightVector() * ((k == 0) ? -1.f : 1.f) * (ExC.Y + 30.f) - P->GetActorForwardVector() * (ExC.X * 0.2f) + FVector(0.f, 0.f, ExC.Z + 15.f))
					                        : (P->GetActorLocation() + FVector(0.f, 0.f, 20.f + float(k) * 50.f));
					const FVector Cp = Ce + FVector(FMath::Cos(An), FMath::Sin(An), 0.f) * Rr2;
					const FVector Cq = Ce + FVector(FMath::Cos(An - 0.55f), FMath::Sin(An - 0.55f), 0.f) * Rr2, Cr = Ce + FVector(FMath::Cos(An - 1.1f), FMath::Sin(An - 1.1f), 0.f) * Rr2;
					const float Szc = (P == Me) ? 0.5f * OwnSz(Cp) : FMath::Clamp(float(FVector::Dist(CamP, Cp)) / 800.f, 1.f, 2.4f);   // r4b: 自機は距離で補う（近い所で大きな板になった）
					X2Draw(GK(P, 34 + k), TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(FRotator(0.f, FMath::RadiansToDegrees(An) + 90.f, 0.f), Cp, FVector(0.50f, 0.62f, 0.62f) * (In * Szc)), FLinearColor(Tc.R * 1.1f, Tc.G * 1.1f, Tc.B * 1.1f, Bl));   // r2: 細い針は写らなかった / r3: 淡い = 明るく / r4: 明るすぎて減速の水色と紛れた = 濃いチームの色
					Strip(GK(P, 36 + k * 2), Cq, Cp, A1(Tc, 0.75f * Bl * In), 12.f, 2.f, 1.f, 0.8f);
					Strip(GK(P, 37 + k * 2), Cr, Cq, A1(Tc, 0.35f * Bl * In), 8.f, 2.f, 0.8f, 0.8f);
				}
				// r4: 「機体に何も付かない」（批評 r3）= 船体の縁がチームの色で 1 秒ごとに脈打つ（6 秒の間）
				if (P != Me && P->Body && P->Body->GetStaticMesh()) { const float Pl = FMath::Frac(Tw * 1.0f); X2DrawSM(GK(P, 26), P->Body->GetStaticMesh(), TEXT("HullFx_N"), P->Body->GetComponentTransform(), Tc, 0.f, 6.f, ((P == Me) ? 0.20f : 0.34f) * (0.55f + 0.45f * (1.f - GEi(Pl))) * In * Bl, 0.f); }
				++NGap[18];
			}
		}
	}

	// ════ 着地の予定（味方の器 = 味方の画面だけ・G12）════
	if (const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Lt))
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Land);
		for (const FXGearCCLandPlan& Lp : Ts->Lands)
		{
			if (!Lp.Who || Lp.Who->bDead || NowS >= Lp.EndTime) { continue; }
			const AXGearCCPawn* Who = Lp.Who.Get();
			FGapLand& L = GapLands.FindOrAdd(Who);
			if (L.T0 <= 0.f || FVector::DistSquared2D(L.Pos, FVector(Lp.Pos)) > FMath::Square(100.f)) { L.T0 = Tw; L.Pos = FVector(Lp.Pos); float Fz = 0.f; FloorZ(FVector(Lp.Pos) + FVector(0.f, 0.f, 200.f), 800.f, Fz); L.FloorZ = Fz; }
			const float In = GEo((Tw - L.T0) / 0.30f);
			const FLinearColor Tc = A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f);
			const FVector Lc(Lp.Pos.X, Lp.Pos.Y, L.FloorZ + 6.f);
			X2Draw(GK(Who, 40), TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator(0.f, Tw * 25.f, 0.f), Lc + FVector(0.f, 0.f, 10.f), FVector(2.5f * (1.f + 0.6f * (1.f - In)))), Tc, 20.f, -1.4f, (bPl ? 1.15f : 0.85f) * In, 1.f);
			X2Draw(GK(Who, 41), TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(FRotator::ZeroRotator, Lc - FVector(0.f, 0.f, 2.f), FVector(1.15f + 0.12f * FMath::Sin(Tw * 6.f))), A1(Tc, 0.6f), 12.f, -1.0f, 0.75f * In, 0.8f);
			Strip(GK(Who, 42), Lc, Lc + FVector(0.f, 0.f, 300.f * In), FLinearColor(Tc.R * 0.6f, Tc.G * 0.6f, Tc.B * 0.6f, bPl ? 0.85f : 0.55f), 40.f, 2.f, 1.f, 0.85f);   // r5: 「照準の縦の線に重なって照準の一部に見える」（批評 r4）= 低く薄く   // r3: Column_N は写らなかった（段の下でも柱の上が見える）
			// 🔴 r4: 「相手の飛行と同じ縦の帯・地面のどこを指すか見えない」（批評 r3）= 柱を下る矢じり 3 つ（下向きの結晶・加速して床へ）= 「ここへ降りる」
			if (bPl) { XGearCCFx2::PlainNote(15); }   // 🔴 外しの回 15: 床の輪 + 薄い光の柱だけ（下る結晶 3 つを外した）
			for (int32 k = 0; k < 3 && !bPl; ++k)
			{
				const float U = FMath::Frac(Tw * 0.9f + float(k) / 3.f);
				const FVector Cv = Lc + FVector(0.f, 0.f, 40.f + 240.f * (1.f - GEi(U)));
				X2Draw(GK(Who, 52 + k), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(-90.f, Tw * 60.f, 0.f), Cv, FVector(0.85f, 1.15f, 1.15f) * In), A1(Tc, FMath::Sin(U * PI)));   // r5: 大きく（下を指す矢じりが主）
			}
			// 副 = 機体から着地の点へ進む小さい輪の列（加速しながら寄る）
			const FVector Wp = Who->GetActorLocation();
			const float Dm = float(FVector::Dist(Wp, Lc));
			const int32 Nr = FMath::Clamp(int32(Dm / 300.f), 2, 7);
			const FVector Dv = (Lc - Wp).GetSafeNormal();
			for (int32 k = 0; k < Nr; ++k)
			{
				const float U = FMath::Frac(float(k) / float(Nr) + Tw * 0.7f);
				X2Draw(GK(Who, 43 + k), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FaceZ(Dv), FMath::Lerp(Wp, Lc, GEi(U)), FVector(0.42f - 0.18f * U)), Tc, 6.f, 0.f, 0.75f * FMath::Sin(U * PI), 0.f);
			}
			if (Every(L.MoteNext, 0.5f)) { XGearCCFx2::GapFx(W, TEXT("LandMote"), Lc, GUp, true); }
			++NGap[12];
		}
		for (auto It = GapLands.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); continue; } bool bAny = false; for (const FXGearCCLandPlan& Lp : Ts->Lands) { if (Lp.Who.Get() == It.Key().Get() && NowS < Lp.EndTime) { bAny = true; } } if (!bAny) { It.RemoveCurrent(); } }
	}

	// ════ ドローン（G5 G6 の足し・G34 見つける・G35 消える）════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Drone);
		for (AXGearCCDrone* D : FrDrones)
		{
			if (!D) { continue; }
			FGapDrone* Dg = GapDrones.Find(D);
			const FVector Dp = D->GetActorLocation();
			if (!Dg) { FGapDrone N; N.Born = Dp; N.Last = Dp; N.BornT = Tw; N.Team = D->Team; Dg = &GapDrones.Add(D, N); }
			Dg->Last = Dp; Dg->Team = D->Team;
			const bool bAllyD = int32(D->Team) == Lt;
			const FLinearColor Tc = A1(XGearCCCfg::TeamColor(D->Team, Lt), 1.f);
			const float Age = Tw - Dg->BornT;
			// 🔴 r2: 「自機から発たず、画面の上端から突然入る」（批評）= 出た所で弾ける輪 + 床から出た所までの光の柱（どこから出たか）
			if (!Dg->bBornFx)
			{
				Dg->bBornFx = true;
				Burst(Dp, FVector::ZeroVector, 0.3f, 1.6f, 0.30f, Tc);
				float Fz = 0.f;
				(void)Fz;   // 🔴 r4: 床から出た所までの光の柱は「画面の上端から相手まで降りる太い柱 = 照準と相手を覆う」に写った（批評 r3）= 外す
				// r3: 「自機から発たず画面の上から突然」（批評）= 近くの同じ側のオペレーター（出した機体）の船体から出た所への光の筋（0.35 秒）
				const AXGearCCPawn* Lc0 = nullptr; float Bd = FMath::Square(900.f);
				for (AXGearCCPawn* Q : FrPawns) { if (Q && !Q->bDead && Q->RoleIdx == 3 && Q->Team == int32(D->Team)) { const float D2 = float(FVector::DistSquared(Q->GetActorLocation(), Dp)); if (D2 < Bd) { Bd = D2; Lc0 = Q; } } }
				if (Lc0) { FGapFx Ln; Ln.Kind = GxSnapG; Ln.Key = NewKey(); Ln.T0 = Tw; Ln.Dur = 0.40f; Ln.A = (Lc0 == Me && bGapOwnOff) ? Lc0->GetActorLocation() + GapOwnOff[0] : Lc0->GetActorLocation() + FVector(0.f, 0.f, 40.f); Ln.B = Dp; Ln.Col = Tc; Ln.F0 = 12.f; AddFx(Ln); }   // r4: F0 = 細く伸びる筋（12 cm）
			}
			// G34 見つける = 動き出した向きへ伸びる細い錠の線（0.3 秒）+ 結晶の前の輪が向きへそろう
			if (!Dg->bLock && Age >= 0.10f && FVector::DistSquared(Dp, Dg->Born) > FMath::Square(30.f))
			{
				Dg->bLock = true; Dg->Dir = (Dp - Dg->Born).GetSafeNormal();
				FGapFx Fx; Fx.Kind = GxLockLine; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.34f; Fx.A = Dp; Fx.B = Dg->Dir; Fx.Col = Tc; AddFx(Fx);
				XGearCCFx2::GapFx(W, TEXT("ScanPing"), Dp, Dg->Dir.Rotation(), bAllyD);
				++NGap[34];
			}
			// G5 副 = 後ろへ流れる尾（0.25 秒前の位置から）/ 地 = こぼれるきらめき
			Dg->Trail.Add(Dp); Dg->TrailT.Add(Tw);
			while (Dg->TrailT.Num() > 2 && Tw - Dg->TrailT[0] > 0.25f) { Dg->Trail.RemoveAt(0); Dg->TrailT.RemoveAt(0); }
			if (Dg->Trail.Num() >= 2 && FVector::DistSquared(Dg->Trail[0], Dp) > FMath::Square(60.f)) { DrawX2Beam(GK(D, 50), Dg->Trail[0], Dp, A1(Tc, 0.65f), 26.f, 0.f, 0.6f, 0.f, 0.5f); }
			if (Every(Dg->MoteNext, 0.08f)) { XGearCCFx2::GapFx(W, TEXT("DroneMote"), Dp, GUp, bAllyD); }
			++NGap[5];
			// G6 張り付いている間 = 相手の船体へ噛む短い稲妻 + 火花 + 相手の船体の薄い光（チームの色の縁 = 位置を見せ続けている印）
			if (D->bAttached)
			{
				AXGearCCPawn* Tg = nullptr; float Best = FMath::Square(500.f);
				for (AXGearCCPawn* Q : FrPawns) { if (Q && !Q->bDead && Q->Team != int32(D->Team)) { const float D2 = float(FVector::DistSquared(Q->GetActorLocation(), Dp)); if (D2 < Best) { Best = D2; Tg = Q; } } }
				if (Tg && !Tg->IsLookGone() && Tg->Body && Tg->Body->GetStaticMesh())
				{
					FGapPawn* GtP = GapP.Find(Tg);
					if (GtP && Seen(Tg, *GtP))
					{
						// 🔴 r2: 「HUD の印の上に浮いて機体に付いて見えない・張り付いた瞬間に何も起きない」（批評）
						//   ドローンは当たりの在る物（弾が当たる）= 本体は動かさない。帯を太く・帯を下る光の節（0.5 秒ごと = 噛む）・船体の縁を強く・当たっている所の輪
						const FVector Hc = Tg->GetActorLocation() + FVector(0.f, 0.f, 30.f);
						const FVector Hs = Hc + (Dp - Hc).GetSafeNormal() * 45.f;
						// 🔴 r2 の下見: 真っすぐ下の帯は相手の頭上の HUD の印の列（印・HP・三角・距離）にちょうど隠れた = 左右へふくらんで船体の脇を掴む爪 2 本
						const FVector Te = Tg->Hull ? FVector(Tg->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
						const float Rt = FMath::Max(Te.X, Te.Y);
						const FVector CamRt2 = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y);
						if (Dg->AttT < 0.f) { Dg->AttT = Tw; Shards(Hc, 4, 260.f, 0.20f, 0.45f, Tc); }
						const float Bu = FMath::Frac((Tw - Dg->AttT) * 2.f);   // 爪を下る節（0.5 秒ごと・加速して船体へ = 噛む）
						const float Grip = GEo((Tw - Dg->AttT) / 0.25f);       // 掴む（減速して閉じる）
						for (int32 sd = 0; sd < 2; ++sd)
						{
							const FVector Sv = CamRt2 * (sd == 0 ? -1.f : 1.f);
							const FVector Elb = FMath::Lerp(Dp, Hc, 0.40f) + Sv * (Rt * 0.75f + 45.f + 40.f * (1.f - Grip));
							const FVector Hand = Tg->GetActorLocation() + Sv * (Rt * 0.62f) - FVector(0.f, 0.f, 5.f);   // r5: 爪は HP の棒の高さで止まって胴に触れなかった（批評 r4）
							// r2 の下見: 帯・稲妻の帯は白い結晶の壁に溶けた = 結晶の節の鎖（ドローン → 肘 → 船体の脇）
							const float Szd = FMath::Clamp(float(FVector::Dist(CamP, Hc)) / 800.f, 1.f, 2.4f);
							if (bPl)
							{
								// 🔴 外しの回 13: 爪の代わりに、平行に下りる細い線 2 本（輪の左右の端 → 船体）+ 吸い付いた所の小さい輪。ひじで折れた線は、相手の頭の上の五角形の囲みに見えた
								const bool bMeT = (Tg == Me);
								const float Sp2 = (bMeT ? 62.f : 30.f) * Szd;   // 自機に付いた時は、線を輪の端の外（照準の左右から離す）へ広げる
								const FVector Tp2 = Dp + Sv * Sp2, Bt2 = Hc + Sv * Sp2 - FVector(0.f, 0.f, 8.f);
								// 自機に付いた時だけ、細く薄く（追いカメラでは、照準の左右に太い縦の棒が 2 本立った）。船体の側だけに短く切ると「棒の付いた輪」に見えた = ドローンの輪から船体まで通す
								LineT(GK(D, 64 + sd * 8), Tp2, FMath::Lerp(Tp2, Bt2, Grip), A1(Tc, bMeT ? 0.60f : 1.f), (bMeT ? 2.2f : 5.f) * Szd, 0.f);
								const FVector Tc2 = (CamP - Bt2).GetSafeNormal();
								X2Draw(GK(D, 60 + sd), TEXT("Ring"), TEXT("ThreadFlat_N"), FTransform(FaceZ(Tc2), Bt2 + Tc2 * 25.f, FVector((0.15f + 0.06f * (1.f - Bu)) * Szd * (bMeT ? 0.62f : 1.f))), A1(Tc, Grip), 0.f, 0.f, 2.4f, 0.f);
								if (sd == 0) { XGearCCFx2::PlainNote(13); }
							}
							else
							{
							Chain(GK(D, 64 + sd * 8), Dp, Elb, 3, Szd, Tc, 1.f);
							Chain(GK(D, 68 + sd * 8), Elb, Hand, 2, Szd, Tc, 1.f);
							}
							const FVector Tv = (CamP - Hand).GetSafeNormal();
							if (!bPl) X2Draw(GK(D, 60 + sd), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FQuat(Tv, Tw * 4.f) * FaceZ(Tv).Quaternion(), Hand + Tv * 25.f, FVector(0.24f + 0.08f * (1.f - Bu))), Tc, 6.f, 2.f, 0.95f, 0.f);
							const FVector Pk = (Bu < 0.5f) ? FMath::Lerp(Dp, Elb, GEi(Bu * 2.f)) : FMath::Lerp(Elb, Hand, GEi(Bu * 2.f - 1.f));
							if (!bPl) X2Draw(GK(D, 62 + sd), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(((Bu < 0.5f) ? (Elb - Dp) : (Hand - Elb)).Rotation(), Pk, FVector(0.34f, 0.40f, 0.40f)), A1(Tc, 1.f));
						}
						X2DrawSM(GK(D, 52), Tg->Body->GetStaticMesh(), TEXT("HullFx_N"), Tg->Body->GetComponentTransform(), Tc, 0.f, 6.f, (0.60f + 0.25f * FMath::Sin(Tw * 12.f)) * ((bPl && Tg == Me) ? 0.35f : 1.f), 0.f);   // 外しの回: 自機の時だけ薄く（自機の全体が相手の色に染まった）
						if (Every(Dg->BiteNext, 0.20f)) { XGearCCFx2::GapFx(W, TEXT("DroneBite"), Hc + CamRt2 * (Rt * 0.55f * ((GapRng.FRand() > 0.5f) ? 1.f : -1.f)), (Dp - Hc).Rotation(), bAllyD); }
						++NGap[6];
					}
				}
			}
			Dg->bAtt = D->bAttached;   // 見えの控え（網の道具 N-1: 複製の欄と同じ名前で書かない）
		}
		// G35 消える = 結晶が縮んで砕ける（0.15 秒）+ 欠片ときらめき + 小さい輪
		for (auto It = GapDrones.CreateIterator(); It; ++It)
		{
			if (It.Key().IsValid()) { continue; }
			// 🔴 r2: 「1 コマで消える・割れたのか消えたのか読めない」（批評）= 0.6 秒で縮んで砕ける + 欠片が散って落ちる
			FGapFx Fx; Fx.Kind = GxDronePop; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.60f; Fx.A = It.Value().Last; Fx.Col = A1(XGearCCCfg::TeamColor(It.Value().Team, Lt), 1.f); Fx.Team = It.Value().Team; AddFx(Fx);
			// 🔴 r4: 「1 コマでぷつり・破片 2 つと桃色のもや」（批評 r3）= 頭上の HUD の印の列の下へ: 低い所から・大きく・ゆっくり
			Shards(It.Value().Last - FVector(0.f, 0.f, bPl ? 0.f : 60.f), 8, bPl ? 520.f : 330.f, 0.44f, 1.05f, Fx.Col, 0.40f, 55.f);   // 仮の見え = 胴の真ん中から外へ
			Burst(It.Value().Last - FVector(0.f, 0.f, 50.f), FVector::ZeroVector, 0.5f, 2.8f, 0.42f, Fx.Col);
			XGearCCFx2::GapFx(W, TEXT("DronePop"), It.Value().Last, GUp, It.Value().Team == Lt);
			++NGap[35];
			It.RemoveCurrent();
		}
	}

	// ════ 壁: G21 押された機体 / G22 外の節が落ちる ════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Wall);
		for (AXGearCCWall* Wl : FrWalls)
		{
			if (!Wl) { continue; }
			FGapWall* Gw = GapWalls.Find(Wl);
			const FVector Wp = Wl->GetActorLocation();
			if (!Gw) { FGapWall N; N.Last = Wp; N.NodeBits = Wl->Mask; N.LastT = Tw; N.Team = Wl->Team; N.Yaw = Wl->GetActorRotation().Yaw; GapWalls.Add(Wl, N); continue; }
			if (Tw - Gw->LastT >= 0.05f) { Gw->Vel = (Wp - Gw->Last) / FMath::Max(Tw - Gw->LastT, 0.001f); Gw->Last = Wp; Gw->LastT = Tw; }
			const bool bMoving = Wl->bWave != 0 && Wl->WaveStopCm < 0.f && Gw->Vel.Size2D() > 200.f;
			const float Yaw = Wl->GetActorRotation().Yaw;
			const FVector Fw = FRotator(0.f, Yaw, 0.f).Vector(), Rt(-Fw.Y, Fw.X, 0.f);
			// G22 外の節が落ちる（進む間 = 固まる前に節のビットが落ちた）= 節が傾きながら落ちる → 床で砕ける / 床が無ければ落ちながら薄れる
			const uint8 Lost = uint8(Gw->NodeBits & ~Wl->Mask);
			if (Lost != 0 && NowS < Wl->SolidTime && Tw - Wl->CreationTime > 0.5f)   // r5: 出た直後の外れ（出る所で削られた節）はカメラの前で巨大な板・冠に写った（批評 r4）
			{
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
				{
					if ((Lost & (1 << i)) == 0) { continue; }
					if (Wl->IsCrest() && X5On(8))   // 🔴 RI1 VFX の磨き込み: 外れた節も、割れと同じ見え（進む向きへ砕けて落ちる）。前の見え = 白い羽の形の粒と、太い白線の塊
					{
						AddX5Break(Wp + Rt * (float(i - 2) * Skill::WallNodeWM * 100.f), Yaw, i, int32(Wl->Team), 1.f, 0.f, Wl, Gw->NodeBits);
						++NGap[22];
						continue;
					}
					FGapFx Fx; Fx.Kind = GxFall; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 1.05f; Fx.I0 = i + (Wl->IsCrest() ? 8 : 0); Fx.Team = Wl->Team;   // r2: 床まで落ちる（+8 = 新しい形）
					Fx.X = FTransform(FRotator(0.f, Yaw, 0.f), Wp + Rt * (float(i - 2) * Skill::WallNodeWM * 100.f));
					Fx.B = Gw->Vel * 0.6f;   // 進んでいた勢い
					Fx.C = Rt * ((i < 2) ? -1.f : 1.f);   // 外へ倒れる
					float Fz = 0.f; Fx.F0 = FloorZ(Fx.X.GetLocation() + FVector(0.f, 0.f, 100.f), 900.f, Fz) ? 1.f : 0.f; Fx.F1 = Fz;
					// 🔴 r4: 床に着いた後も 0.6 秒傾き続けて「等速に傾いて沈む」に見えた（批評 r3）= 床に着く時刻で終える（そこで砕ける）
					if (Fx.F0 > 0.5f) { const float Hf = FMath::Max(float(Fx.X.GetLocation().Z) - (Fz - 40.f), 20.f); Fx.Dur = FMath::Clamp(FMath::Sqrt(2.f * Hf / 1800.f) + 0.04f, 0.30f, 1.05f); }
					AddFx(Fx);
					Shards(Fx.X.GetLocation() + FVector(0.f, 0.f, 60.f), 6, 260.f, 0.16f, 0.55f, A1(XGearCCCfg::TeamColor(int32(Wl->Team), Lt), 1.f));   // r4: 外れた瞬間（割れる閃き・欠片）
					XGearCCFx2::GapFx(W, TEXT("SkillHit"), Fx.X.GetLocation() + FVector(0.f, 0.f, 60.f), GUp, int32(Wl->Team) == Lt);
					++NGap[22];
				}
			}
			Gw->NodeBits = Wl->Mask;
			if (!bMoving) { continue; }
			// G21 押された機体（壁の前の帯の内で、壁と一緒に動いている）= 当たる線の火花 + 壁の面の波紋 + 押された機体の後ろの床の筋
			const FVector Mv = Gw->Vel.GetSafeNormal2D();
			const float WSpd = float(Gw->Vel.Size2D());
			for (AXGearCCPawn* P : FrPawns)
			{
				if (!P || P->bDead || P->IsLookGone() || !P->Move) { continue; }
				const FVector L = P->GetActorLocation() - Wp;
				const float Al = float(FVector::DotProduct(L, Mv)), Ac = float(FVector::DotProduct(L, Rt));
				if (Al < Skill::WallThickM * 40.f || Al > Skill::WallThickM * 50.f + P->Move->PushRCm + 160.f || AXGearCCWall::LatOverCm(Wl->Mask, Ac, 0.f) <= 0.f || FMath::Abs(L.Z) > 400.f) { continue; }   // RI1 段 1d: 節の在る所だけ（前 = 5 枚分の幅）
				FGapPawn* GpP = GapP.Find(P);
				if (!GpP || float(FVector::DotProduct(GpP->Vel, Mv)) < 0.5f * WSpd || !Seen(P, *GpP)) { continue; }
				FGapPawn& Gp = *GpP;
				const FVector Cp = Wp + Mv * (Skill::WallThickM * 50.f) + Rt * Ac + FVector(0.f, 0.f, 45.f);
				if (Every(Gp.FxNext[10], 0.05f)) { XGearCCFx2::GapFx(W, TEXT("PushSpark"), Cp, (Mv + FVector(0.f, 0.f, 0.6f)).Rotation(), int32(Wl->Team) == Lt); }
				// 🔴 r2: 「押す所に火花も欠片も無い」（批評）= 壁の面に沿って擦れる白熱の稲妻（機体の幅）
				Bolt(GK(P, 114), Cp - Rt * 85.f, Cp + Rt * 85.f, FLinearColor(1.f, 0.86f, 0.62f, 1.f), 9.f, 3, 14.f, FMath::FloorToFloat(Tw * 16.f));
				if (Tw >= Gw->RippleNext) { Gw->RippleNext = Tw + 0.30f; XGearCCFx2::ShieldHit(W, Wl, Cp); }
				if (Gp.StreakT < Tw - 0.45f) { Gp.StreakT = Tw; Gp.StreakFrom = P->GetActorLocation(); }
				++NGap[21];
			}
		}
		for (auto It = GapWalls.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
	}

	// ════ 自分の画面だけ（持ち主だけに届く欄・手元の見え）: G14 自機への技の当たり / G17 破甲の窓 / G19 スコープ / G31 着地を指す / G32 スキャンで敵が 0 / G36 透明になれない ════
	if (Me && Me->IsPlayerControlled() && !Me->bDead)
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Own);
		const FVector Mp = Me->GetActorLocation();
		FGapPawn* GmP = GapP.Find(Me);
		const float MFz = GmP ? GmP->FloorZ : float(Me->GetActorLocation().Z) - 60.f;
		const FVector MFeet(Mp.X, Mp.Y, MFz + 6.f);
		const FLinearColor Mc = A1(XGearCCCfg::TeamColor(Me->Team, Lt), 1.f);
		const bool bFirst = GapUseE < 0;
		const int32 UE0 = int32(Me->NetSkill.UseE), UQ0 = int32(Me->NetSkill.UseQ), UF0 = int32(Me->NetSkill.UseF);
		// G14 自機への技の当たり = 被弾の向きの番号が進んだ・手元の見せ弾は当たっていない（0.25 秒）= 技か範囲の当たり
		if (!bGapHitInit) { bGapHitInit = true; GapHitSerial = Me->HitFrom.Serial; }
		else if (Me->HitFrom.Serial != GapHitSerial)
		{
			GapHitSerial = Me->HitFrom.Serial;
			// 🔴 RI1 VFX の磨き込み: 場の毎秒 40 は 0.1 秒ごとに番号が進む = 「1 回の当たり」の合図を出すと、場の中に居る間 機体が白く塗りつぶされ続けた（2026-12-23 の撮り t3）。
			//   場の上（旗 128）・ディフェンダーから・HP の減りが小さい（突き出しの 150 でない）= 霜の氷が 0.5 秒ごとに内から光るだけ
			const bool bBite = X5On(1) && (Me->StatusBits & 128) != 0 && Me->HitFrom.FromRole == 1 && GapHpPrev - Me->HP < 60.f;
			if (bBite) { if (FGapPawn* Gb = GapP.Find(Me)) { if (Tw - Gb->RimeBite >= 0.5f || Tw < Gb->RimeBite) { Gb->RimeBite = Tw; } } ++NGapBite; }
			if (Tw - GapTracerHitMeT > 0.25f && !bBeamOnMe && !bBite)
			{
				const FVector Dv = (FVector(Me->HitFrom.Origin) - Mp).GetSafeNormal2D();
				const FVector Hp = Mp + Dv * 110.f + FVector(0.f, 0.f, 40.f);
				AddHullGlow(Me, Hp, 1 - Me->Team, 2);
				XGearCCFx2::GapFx(W, TEXT("SkillHit"), Hp, Dv.Rotation(), false);
				++NGap[14];
			}
		}
		GapHpPrev = Me->HP;
		if (!bFirst)
		{
			// G17 アサルト E 出す・窓の間（6 秒）= 砲口の橙赤の輪（残りの秒で縮む）+ 出す瞬間に光が砲口へ吸い込まれる + 砲口を回る欠片 3 つ
			// 🔴 RI1 VFX の磨き込み: BreakArm = 前の E（アーマーブレイク）の構えの合図。E がオーバードライブの間（配られた口の 1）は出さない（白いギザギザの日輪が、金のオーラの出だしに重なっていた）
			const AXGearCCGameState* GsOd = AXGearCCGameState::Get(W);
			const bool bOdE = X5On(2) && GsOd && (int32(GsOd->RuleRi) & 1) != 0;
			if (Me->RoleIdx == 0 && UE0 != GapUseE && !bOdE) { XGearCCFx2::GapFx(W, TEXT("BreakArm"), Me->MuzzleWorld(CamR.Vector()), CamR, true); ++NGap[17]; }
			if (Me->RoleIdx == 3 && UQ0 != GapUseQ)
			{
				GapScanPendT = Tw; GapScanMark0 = ScanMarkEnd; GapScanAt = Mp;
				// r3: 敵が 0 の時は索敵の波（味方の印が増えた時に出す）が出ず「撃った瞬間すら写らない」（批評）= 押した瞬間に自機の縁が閃き、床の輪が翼の外から広がる
				if (Me->Body && Me->Body->GetStaticMesh()) { FGapFx Gh; Gh.Kind = GxGhost; Gh.Key = NewKey(); Gh.T0 = Tw; Gh.Dur = 0.32f; Gh.Mesh = Me->Body->GetStaticMesh(); Gh.X = Me->Body->GetComponentTransform(); Gh.Col = Mc; Gh.F0 = 0.22f; AddFx(Gh); }   // r5: 自機が一様な水色に染まった（批評 r4）= 弱く
				Burst(MFeet + FVector(0.f, 0.f, 4.f), FVector::UpVector, 3.0f, 14.f, 0.40f, Mc);
			}
			if (UF0 != GapUseF) { GapUseFAt = Tw; }
		}
		GapUseE = UE0; GapUseQ = UQ0; GapUseF = UF0;
		// 🔴 監査 破-2: 窓の終わり = サーバーの時刻（ReadyE − 再使用 + 窓）。前 = 変わり目を見た手元の時刻 + 6 秒
		GapBreakUntil = (Me->RoleIdx == 0) ? (Me->NetSkill.ReadyE - Skill::BreakCdSec + Skill::BreakBuffSec) : -9.f;
		if (!bTn && Me->RoleIdx == 0 && NowS < GapBreakUntil && NowS >= GapBreakUntil - Skill::BreakBuffSec)
		{
			const float Rem = (GapBreakUntil - NowS) / Skill::BreakBuffSec;
			const float In = GEo((Skill::BreakBuffSec - (GapBreakUntil - NowS)) / 0.30f);
			// 🔴 g1: 照準の向きの前へ置くと追いカメラから照準の周りに浮いて見えた = 機体の前（砲身の先）に、機体の向きへ
			const FVector Ad = Me->GetActorForwardVector();
			// 🔴 r2: 船体の前（+ 18 cm）は追いカメラから船体の陰に入った（批評「砲の構えも淡いにじみだけ」）= 船体の上（+ 60 cm）・大きく
			// 🔴 r4: 船体の前 + 60 cm の輪と欠片は、追いカメラから照準を囲む破線の輪・画面の上半分の紙吹雪に写った（批評 r3）
			//   = 自機の船体の縁が橙赤に脈打つ（構えた砲）+ 船体の後ろの上を回る欠片 3 つ（残りの秒で 1 つずつ消える・消える前の 1 つが瞬く）。画面の位置から置く
			(void)Ad;
			// r5 外した（自機の装甲も割れて見えた = 批評 r4）: if (Me->Body && Me->Body->GetStaticMesh()) { X2DrawSM(GK(Me, 59), Me->Body->GetStaticMesh(), TEXT("HullFx_N"), Me->Body->GetComponentTransform(), CBreakP, 0.f, 6.f, (0.20f + 0.16f * (0.5f + 0.5f * FMath::Sin(Tw * 6.f))) * In, 0.f); }
			const FVector Oc = OwnOn(0.5f, 0.30f, Mp + FVector(0.f, 0.f, 40.f));   // r5: 船体の縁の橙赤は「自機の装甲も割れて見える」（批評 r4）= 外し、欠片だけ
			const float Ok = OwnSz(Oc);
			const int32 Nk = FMath::Clamp(FMath::CeilToInt(Rem * 3.f - 0.001f), 0, 3);
			const float FrK = Rem * 3.f - float(Nk - 1);
			for (int32 k = 0; k < Nk; ++k)
			{
				const float An = Tw * 3.2f + float(k) * 2.094f;
				const float BlK = (k == Nk - 1 && FrK < 0.35f) ? (0.35f + 0.65f * float(FMath::Frac(Tw * 6.f) > 0.5f)) : 1.f;
				const FVector Cp = Oc + FVector(FMath::Cos(An), FMath::Sin(An), 0.f) * (42.f * Ok) + FVector(0.f, 0.f, 6.f * FMath::Sin(Tw * 5.f + float(k)));
				X2Draw(GK(Me, 61 + k), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, FMath::RadiansToDegrees(An), 0.f), Cp, FVector(0.17f, 0.27f, 0.27f) * (In * Ok)), A1(CBreakP, BlK));
			}
		}
		// G19 アサルト 右クリック スコープ = 構えた瞬間に周りから寄る細い筋 8 本（真ん中 25% には入らない）/ 解いた時に開く輪
		if (Me->RoleIdx == 0)
		{
			const float Sv = Me->ScopeVis;
			// 🔴 g1: 0.05 で始めると主観の画が出そろう前（約 0.1 秒）に薄れていた = 構えの見えが半分を越えてから
			if (Sv > 0.5f && GapScopePrev <= 0.5f) { FGapFx Fx; Fx.Kind = GxScopeIn; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.60f; Fx.Col = Mc; AddFx(Fx); ++NGap[19]; }   // r2: 寄って止まる（0.45 秒）→ 冷める
			if (Sv <= 0.5f && GapScopePrev > 0.5f) { FGapFx Fx; Fx.Kind = GxScopeOut; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 0.16f; Fx.Col = Mc; AddFx(Fx); }
			GapScopePrev = Sv;
		}
		// G31 オペレーター 着地を指す 5 秒 = 照準の先の着地の候補に琥珀の輪 + 自機の周りの縮む輪（残りの秒）
		if (Me->RoleIdx == 3 && Me->Move && Me->Move->bFlying && Me->Move->FlyGraceT > 0.f && !Me->Move->bAutoLand)
		{
			const float Rem = FMath::Clamp(Me->Move->FlyGraceT / Skill::FlyGraceSec, 0.f, 1.f);
			// 🔴 r2: 翼の上の琥珀の灯 6 つ（左右 3 つずつ・残りの秒で外側から 1 つずつ消える = あと何秒か読める・消える前の灯が瞬く）。追いカメラから翼は見える
			{
				const FVector Fw2 = Me->GetActorForwardVector(), Rt2 = Me->GetActorRightVector();
				const FVector Ex2 = Me->Hull ? FVector(Me->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
				const float Fr6 = Rem * 6.f;
				{ const int32 Nl = FMath::CeilToInt(Fr6 - 0.001f); if (GapGraceN >= 0 && Nl < GapGraceN) { Shards(OwnOn(0.5f, 0.30f, Mp + FVector(0.f, 0.f, 40.f)), 3, 160.f, 0.10f, 0.45f, CEnergy); } GapGraceN = Nl; }   // r5: 1 つ消えるたびに小さく砕ける（「全コマ同じ形」）
				if (bPl)
				{
					// 🔴 外しの回 11: 残りの秒で両端から縮む弧の線（自機の後ろの上・カメラへ向く・最後の 1/6 で瞬く）
					const FVector Oh = OwnOn(0.5f, 0.30f, Mp + FVector(0.f, 0.f, 40.f));
					const FVector Oc = Oh - OwnCU * (11.f * OwnSz(Oh));   // 弧の頂が案内の字（着地の場所を照準で指す）に重なっていた = 字の下へ
					const float Ra = 26.f * OwnSz(Oc), Ha = 1.75f * Rem, Bl = (Fr6 < 1.f) ? (0.3f + 0.7f * float(FMath::Frac(Tw * 7.f) > 0.5f)) : 1.f;
					auto Ap = [&](float u) { const float a = Ha * (2.f * u - 1.f); return Oc + (OwnCR * FMath::Sin(a) + OwnCU * FMath::Cos(a)) * Ra; };
					for (int32 q = 0; q < 8 && Ha > 0.02f; ++q) { LineT(GK(Me, 310 + q), Ap(float(q) / 8.f), Ap(float(q + 1) / 8.f), A1(CEnergy, Bl), 4.6f * OwnSz(Oc)); }
					XGearCCFx2::PlainNote(11);
				}
				for (int32 q = 0; q < 6 && !bPl; ++q)
				{
					const int32 Sd = (q < 3) ? -1 : 1, Ix = q % 3;   // 内 0 → 外 2
					const int32 Ord = Ix;                              // 外から消える: 残り 6 → 0 で 外(2) → 内(0) の順
					const float Need = float(Ord * 2 + (Sd > 0 ? 1 : 0)) + 1.f;   // この灯が残る残りの段
					if (Fr6 < Need - 1.f) { continue; }
					const float Bl = (Fr6 < Need) ? (0.3f + 0.7f * float(FMath::Frac(Tw * 7.f) > 0.5f)) : 1.f;
					const FVector Lp2 = OwnOn(0.5f + float(Sd) * (0.10f + 0.07f * float(Ix)), 0.28f + 0.05f * float(Ix), Mp - Fw2 * (Ex2.X * 0.25f) + Rt2 * (float(Sd) * (Ex2.Y * (0.45f + 0.28f * float(Ix)))) + FVector(0.f, 0.f, Ex2.Z + 22.f));   // 🔴 r4: 地平の高さ = 遠くの橋の手すりに並ぶ金の菱形に写った（批評 r3）= 画面の位置から（翼の上）
					X2Draw(GK(Me, 69 + q), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Tw * 90.f + float(q) * 60.f, 0.f), Lp2, FVector(0.26f, 0.42f, 0.42f) * OwnSz(Lp2)), A1(CEnergy, Bl));   // r3: 近い翼で大きすぎた
				}
			}
			// 🔴 r2: 縮む輪は追いカメラから横の細い線にしか写らなかった（批評「何の印か読めない」）= 船体の後ろの下から琥珀の火花がこぼれ落ちる（吹く光が尽きた）
			if (Every(GapFlySputNext, 0.09f)) { XGearCCFx2::GapFx(W, TEXT("StunSpark"), Mp + Me->GetActorForwardVector() * -90.f + Me->GetActorRightVector() * GapRng.FRandRange(-120.f, 120.f) - FVector(0.f, 0.f, 25.f), GDown, true); }
			// 照準の先の床 = 降りられる所は琥珀・降りられない所（遠い・壁・床が無い）は灰（規則の点 = FlyDesignate・見えだけで決めない）
			FVector2D Pt;
			const bool bOk = Me->Move->FlyDesignate(Mp, Pt);
			FVector Lc = FVector::ZeroVector; bool bHave = false;
			if (bOk) { float Fz = 0.f; FloorZ(FVector(Pt.X, Pt.Y, Mp.Z), 6000.f, Fz); Lc = FVector(Pt.X, Pt.Y, Fz + 6.f); bHave = true; }
			else
			{
				FHitResult Ha;
				const FVector Eye = Mp + FVector(0.f, 0.f, 30.f), Ad = FRotator(Me->Move->FirePitchDeg, Me->Move->FireYawDeg, 0.f).Vector();
				if (W->LineTraceSingleByObjectType(Ha, Eye, Eye + Ad * 8000.f, ObjS, QS)) { Lc = FVector(Ha.ImpactPoint) + FVector(0.f, 0.f, 6.f); bHave = true; }
			}
			if (bHave)
			{
				if (bOk)
				{
					X2Draw(GK(Me, 65), TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator(0.f, -Tw * 40.f, 0.f), Lc, FVector(2.2f + 0.2f * FMath::Sin(Tw * 9.f))), A1(CStun, 1.f), 16.f, -1.6f, 0.95f, 1.f);
					Strip(GK(Me, 66), Lc, Lc + FVector(0.f, 0.f, 320.f), A1(CStun, 0.95f), 45.f, 2.f, 1.f, 0.5f);
				}
				else
				{
					// 降りられない = 当たった面（壁なら壁）に貼る灰の斜線の輪（横から見て線にならない）
					FHitResult Hn;
					const FVector Eye = Mp + FVector(0.f, 0.f, 30.f), Ad2 = FRotator(Me->Move->FirePitchDeg, Me->Move->FireYawDeg, 0.f).Vector();
					const FVector Nn = W->LineTraceSingleByObjectType(Hn, Eye, Eye + Ad2 * 8000.f, ObjS, QS) ? FVector(Hn.ImpactNormal) : FVector::UpVector;
					X2Draw(GK(Me, 65), TEXT("Ring"), TEXT("Glyph_N"), FTransform(FQuat(Nn, Tw * 0.8f) * FaceZ(Nn).Quaternion(), Lc + Nn * 4.f, FVector(1.1f)), FLinearColor(0.70f, 0.68f, 0.66f, 1.f), 10.f, 0.6f, 0.85f, 0.f);
				}
			}
			++NGap[31];
		}
		else { GapGraceN = -1; }
		// G32 オペレーター スキャンで敵が 0 = 印が増えなかった（0.25 秒）= 自分の画面で輪を出す（空振りは灰へ冷める）
		if (GapScanPendT > 0.f && Tw - GapScanPendT >= 0.25f)
		{
			if (ScanMarkEnd <= GapScanMark0 + 0.01f)
			{
					FGapFx Fx; Fx.Kind = GxScanOwn; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = 1.05f;   // r5 仕上げ: 0.25 秒前から始めると始めの 1 コマで輪が遠くへ飛んで写らなかった（等倍の確かめ）= 自機から広がる
					{ const FVector Fz = OwnOn(0.5f, 0.30f, Mp + FVector(0.f, 0.f, 40.f)); Shards(Fz, 8, 200.f, 0.16f, 0.75f, FLinearColor(0.70f, 0.68f, 0.66f, 1.f)); }   // r5 仕上げ: 自機の上で灰の欠片がこぼれる（空振り）
					 Fx.A = GapScanAt - FVector(0.f, 0.f, 30.f); Fx.Col = Mc; AddFx(Fx);
					Burst(MFeet + FVector(0.f, 0.f, 4.f), FVector::UpVector, 2.0f, 5.0f, 0.45f, FLinearColor(0.70f, 0.68f, 0.66f, 1.f));   // r3: 空振り = 灰の小さな輪が翼の外で冷める
				++NGap[32];
			}
			GapScanPendT = -9.f;
		}
		// G36 ジャマー 透明になれない 3 秒 = 自機の写しに紫の乱れ（弱まる）+ 解けた瞬間に殻の欠片 + 足元の縮む輪（残りの秒）
		if (Me->RoleIdx == 4 && Me->Body && Me->Body->GetStaticMesh())
		{
			const float LockEnd = Me->NetSkill.AltLockUntil;
			const float Rem = FMath::Clamp((LockEnd - NowS) / Alt::CloakHitLockSec, 0.f, 1.f);
			if (LockEnd > NowS + 0.05f && LockEnd - GapLockPrev > 0.5f)
			{
				// 🔴 r2: 「解けた瞬間が灰色の煙の弧 1 つ」（批評）= ガラスの殻が割れて散る（紫の欠片 + 弾ける輪）
				// 🔴 r4: 「白い細い弧から不透明へ戻るだけ」（批評 r3）= 船体の上で殻が割れる（画面の位置から = 地平の高さに浮かない）+ 船体の紫の閃き
				const FVector Bc = OwnOn(0.5f, 0.30f, Mp + FVector(0.f, 0.f, 50.f));
				XGearCCFx2::GapFx(W, TEXT("CloakBreak"), Bc, GUp, true);
				if (bPl) { const FVector Ec = Me->Hull ? FVector(Me->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f); Shards(Mp + FVector(0.f, 0.f, Ec.Z * 0.5f), 8, 560.f, 0.28f, 0.80f, CSealD, 0.75f, FMath::Max(Ec.X, Ec.Y) * 0.74f, 5.f); }   // 直し 1 回目: 機首の 1 点から出る扇は「とげの束」に見えた = 船体の縁から外へ ｜ 2 回目: カメラの面の扇
				else Shards(Bc, 8, 300.f, 0.24f, 0.80f, CSealD);   // r5: 機体並みに大きく味方に重なった（批評 r4）
				Burst(Bc, FVector::ZeroVector, 0.6f, 2.6f, 0.34f, bPl ? FLinearColor(0.42f, 0.16f, 1.f, 1.f) : A1(CSeal, 1.f));   // 直し 2 回目: 淡い紫の輪は昼の床に溶けた = 濃い紫
				if (Me->Body && Me->Body->GetStaticMesh()) { FGapFx Gh; Gh.Kind = GxGhost; Gh.Key = NewKey(); Gh.T0 = Tw; Gh.Dur = 0.30f; Gh.Mesh = Me->Body->GetStaticMesh(); Gh.X = Me->Body->GetComponentTransform(); Gh.Col = CSeal; Gh.F0 = 0.6f; AddFx(Gh); }
			}
			if (Rem > 0.f)
			{
				// 🔴 r4: 一様な紫の膜は「まだ半分透明」に読まれた（批評 r3）= 膜を外す。船体の後ろの紫の錠 3 つ + 錠の間を走る紫の稲妻（1/12 秒ごと = 「掛からない」）
				{
					// r3: 翼の上の紫の灯 3 つ（1 秒に 1 つ・外から消える・消える前の灯が瞬く）= 着地を指す 5 秒の琥珀の灯と同じ語彙
					const FVector Fw3 = Me->GetActorForwardVector(), Rt3 = Me->GetActorRightVector();
					const FVector Ex3 = Me->Hull ? FVector(Me->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
					const float Fr3 = Rem * 3.f;
					static const float Lx[3] = { -1.f, 0.f, 1.f };
					FVector Pins[3] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector }; bool bPin[3] = { false, false, false };
					for (int32 q = 0; q < 3 && !bPl; ++q)
					{
						const int32 Ord = (q == 1) ? 0 : ((q == 0) ? 2 : 1);   // 外（左右）から先に消え、真ん中が最後
						if (Fr3 < float(Ord)) { continue; }
						const float Bl = (Fr3 < float(Ord) + 1.f) ? (0.3f + 0.7f * float(FMath::Frac(Tw * 7.f) > 0.5f)) : 1.f;
						const FVector Lp3 = OwnOn(0.5f + Lx[q] * 0.17f, (q == 1) ? 0.30f : 0.36f, Mp - Fw3 * (Ex3.X * 0.25f) + Rt3 * (Lx[q] * Ex3.Y * 0.62f) + FVector(0.f, 0.f, Ex3.Z + 22.f));   // 🔴 r4: 画面の位置から（照準の真上・味方の横に浮いた）
						Pins[q] = Lp3; bPin[q] = true;
						X2Draw(GK(Me, 76 + q), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Tw * 90.f + float(q) * 60.f, 0.f), Lp3, FVector(0.30f, 0.48f, 0.48f) * OwnSz(Lp3)), A1(CSealK, Bl));
					}
					const float Tq3 = FMath::FloorToFloat(Tw * 12.f);
					for (int32 q = 0; q < 2; ++q)
					{
						const int32 Qa = (q == 0) ? 0 : 1, Qb = (q == 0) ? 1 : 2;
						if (bPin[Qa] && bPin[Qb] && FMath::Frac(Tw * 5.f + float(q) * 0.37f) < 0.6f) { Bolt(GK(Me, 168 + q * 4), Pins[Qa], Pins[Qb], FLinearColor(CSealK.R * 0.8f, CSealK.G * 0.8f, CSealK.B * 0.8f, 0.95f), 5.f, 4, 16.f, Tq3 + float(q) * 2.3f, 0.9f); }   // r4: 白っぽい横の線に見えた（下見）= ちらつく・大きく折れる・濃い紫
					}
				}   // 自機 = 追いカメラの近く = 弱く
				if (bPl)
				{
					// 🔴 外しの回 10: 自機を囲む、ちらつく途切れた輪 1 本（残りの秒で船体へ縮む・最後の 0.5 秒は瞬く）= Rb の案「途切れる輪(残りの秒で縮む)」。
					//   直し 1 回目（批評役 r1「何の残り時間か分からない・11 の弧と同じ形」）: 機首の上の弧 3 本をやめた。船体の上寄りの高さ = 自機の陰に入らない
					const FVector Ex10 = Me->Hull ? FVector(Me->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);
					const float Rh10 = FMath::Max(Ex10.X, Ex10.Y);
					const float Bl = (Rem < 0.17f) ? (0.25f + 0.75f * float(FMath::Frac(Tw * 7.f) > 0.5f)) : 1.f;
					const float Sd10 = FMath::Min(FMath::Frac(FMath::FloorToFloat(Tw * 6.f) * 0.137f), 0.97f);
					//   船体の上寄りの高さ・半径 1.5 倍では、向こう側の弧が照準の後ろを横切った（撮影 s1 の B17）= 低く・小さく
					BeltA(GK(Me, 320), Mp - FVector(0.f, 0.f, Ex10.Z * 0.25f), FRotator(0.f, FMath::Fmod(Tw * 40.f, 360.f), 0.f), Rh10 * (0.94f + 0.26f * Rem), 9.f, A1(FLinearColor(0.42f, 0.16f, 1.f, 1.f), Bl), 2.4f, 14.f, 2.f + Sd10, 0.66f);
					XGearCCFx2::PlainNote(10);
				}
				else
				X2Draw(GK(Me, 68), TEXT("RingThin"), TEXT("Glyph_N"), FTransform(FRotator(0.f, Tw * 70.f, 0.f), MFeet, FVector(0.7f + 1.1f * Rem)), A1(CSeal, 1.f), 10.f, 0.6f, 0.85f, 0.f);
				++NGap[36];
			}
			GapLockPrev = LockEnd;
		}
	}

	// ════ 🔴 docs/78 §5z-15 段 2: 重散弾の砲口 = 溜め無し（撃った刻み）→ 扇に開く閃光の筒（0.14 秒・先へ伸びて消える）+ 撃つ向きに立つ衝撃の輪 + 前へ飛ぶ欠片（余韻）════
	for (int32 i = TnShots.Num() - 1; i >= 0; --i)
	{
		FTnShot& Sh = TnShots[i];
		const float Ag = Tw - Sh.T0;
		if (!bTn || Ag > 0.16f || Ag < 0.f) { TnShots.RemoveAtSwap(i); continue; }
		const FLinearColor Cs7 = A1(XGearCCCfg::TeamColor(Sh.Team, Lt), 1.f);
		if (!Sh.bBorn)
		{
			Sh.bBorn = true;
			Burst(Sh.Pos + Sh.Dir * 60.f, Sh.Dir, 0.25f, Sh.bOwn ? 1.0f : 1.6f, 0.18f, A1(Cs7, Sh.bOwn ? 0.6f : 1.f));
			if (!Sh.bOwn) { Shards(Sh.Pos + Sh.Dir * 120.f, 3, 520.f, 0.14f, 0.35f, Cs7); }
		}
		const float Kg = GEo(Ag / 0.05f), Ko = 1.f - GEi((Ag - 0.05f) / 0.11f);
			// 下見: 炎の材を円錐に貼ると横から「薄い四角い膜」に写った = 扇に開く結晶の棘 7 本（鋭く出て 0.14 秒で縮む）
	const FRotator Rd7 = Sh.Dir.Rotation();
	if (bPl)
	{
		// 🔴 外しの回 21: 丸い閃光（上の弾ける輪）+ 前へ走る短い筋 7 本（扇の開き・長さ 0.16 秒は前と同じ）
		for (int32 k = 0; k < 7; ++k)
		{
			const FRotator Rk(Rd7.Pitch + ((k % 2) ? 2.5f : -1.5f), Rd7.Yaw + (float(k) - 3.f) * 6.5f, 0.f);
			//   直し 1 回目（批評役 r1「短い板・とげに見える」）: 細く長く・先が明るく尾が細る = 飛び出す散弾の筋
			const float Lk = (110.f + 220.f * Kg) * (1.f - 0.10f * FMath::Abs(float(k) - 3.f)) * (Sh.bOwn ? 0.75f : 1.f) * (0.35f + 0.65f * Ko);
			const FVector A7 = Sh.Pos + Rk.Vector() * (15.f + 60.f * Kg);
			Comet(GK(&TnShots, uint32(i) * 8u + uint32(k)), A7, A7 + Rk.Vector() * Lk, FLinearColor(Cs7.R, Cs7.G, Cs7.B, (Sh.bOwn ? 0.80f : 1.f) * Ko), Sh.bOwn ? 2.4f : 4.4f, 2.4f, 0.95f);   // 直し 2 回目: 太さを半分に・縁と芯の差を無くす（昼に「薄赤の短い板」に見えた = 批評役 r2）
		}
		XGearCCFx2::PlainNote(21);
	}
	for (int32 k = 0; k < 7 && !bPl; ++k)
	{
		const float Fy = (float(k) - 3.f) * 6.5f, Fp = ((k % 2) ? 2.5f : -1.5f);
		const FRotator Rk(Rd7.Pitch + Fp, Rd7.Yaw + Fy, float(k) * 37.f);
		const float Lk = (0.7f + 1.9f * Kg) * (1.f - 0.10f * FMath::Abs(float(k) - 3.f)) * (Sh.bOwn ? 0.7f : 1.f) * (0.35f + 0.65f * Ko);
		X2Draw(GK(&TnShots, uint32(i) * 8u + uint32(k)), (k & 1) ? TEXT("Crystal_0") : TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(Rk, Sh.Pos + Rk.Vector() * (Lk * 50.f + 25.f), FVector(Lk, 0.55f, 0.55f)), FLinearColor(Cs7.R, Cs7.G, Cs7.B, (Sh.bOwn ? 0.6f : 1.f) * Ko));
	}
	}

	// ════ スキャンの輪（G4）の足し = 輪が届いた敵に印の点（縦の線 + 小さい輪）: 輪の出た時刻と半径から、届く時刻を出しておく ════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Scan);
		const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Lt);
		for (const FSkillFx& Fx : SkillFx)
		{
			// r3: 索敵の波 = 床から立つ光の杭の輪（光の壁 Column_N は写らなかった・床の輪は低いカメラから線 1 本）
			if (Fx.Kind == 2 && Fx.T < Fx.Dur)
			{
				const float Kp = FMath::Clamp(Fx.T / FMath::Max(Fx.Dur, 0.01f), 0.f, 1.f);
				const float Ke = 1.f - FMath::Square(1.f - Kp);
				if (bTn)
				{
					// 🔴 docs/78 §5z-15 段 2（Ric「機体を中心に波のように広がる、透明な光の壁」）: 高さ 6 m の筒の壁が範囲まで減速して広がる（上へ流れる走査線・物に触れた所の線）+ 後ろに残る床の輪。終わりの 1/4 で消える
					const float Rw = FMath::Max(Fx.R * Ke, 3.f), Af = 1.f - GEi((Kp - 0.75f) / 0.25f);
					const uint64 Kw = GK(&SkillFx, 0x200 + uint32(FMath::Min(int32(&Fx - SkillFx.GetData()), 3)) * 4);
					const FLinearColor Cw7 = A1(XGearCCCfg::TeamColor(Fx.Team, Lt), 1.f);
					X2Draw(Kw, TEXT("Tube"), TEXT("ScanWall_N"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 60.f), FVector(Rw, Rw, 10.f)), FLinearColor(Cw7.R * 0.30f, Cw7.G * 0.42f, Cw7.B * 0.95f, 1.f), 5.f, float(FMath::Max(FMath::RoundToInt(6.2832f * Rw / 6.f), 8)), 1.f * Af, 0.f);
					X2Draw(Kw + 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 55.f), FVector(Rw * 0.985f)), Cw7, 72.f, 2.5f, 1.f * Af, 0.8f);
					if (Fx.T <= Dt + 0.001f) { Burst(Fx.Pos - FVector(0.f, 0.f, 50.f), FVector::UpVector, 0.8f, 6.f, 0.50f, Cw7); }
					X2Draw(Kw + 2, TEXT("Ring"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, Fx.Pos - FVector(0.f, 0.f, 56.f), FVector(Rw * 0.97f)), FLinearColor(Cw7.R * 0.25f, Cw7.G * 0.35f, Cw7.B * 0.9f, 0.85f), 60.f, 3.0f, 0.9f * Af, 1.f);   // 批評 r2・敵役: 床を這う暗い縁つきの帯を波の先頭に
					++NTn[10];
				}
				else { ScanPickets(GK(&SkillFx, 0x10 + uint32(FMath::Min(int32(&Fx - SkillFx.GetData()), 3)) * 32), Fx.Pos - FVector(0.f, 0.f, 50.f), FMath::Max(Fx.R * 100.f * Ke, 60.f), Kp, A1(XGearCCCfg::TeamColor(Fx.Team, Lt), 1.f)); }
			}
			if (Fx.Kind != 2 || Fx.T > 0.10f || FMath::Abs((Tw - Fx.T) - GapScanSeen) < 0.05f || !Ts) { continue; }
			GapScanSeen = Tw - Fx.T;   // 輪の出た時刻（同じ輪を 2 度数えない）
			for (const FXGearCCMark& Mk : XGearCCJam::Marks(Ts))
			{
				if (!Mk.Target || Mk.TargetHP < 0 || NowS >= Mk.EndTime) { continue; }
				const float Dm = float(FVector::Dist2D(Mk.Target->GetActorLocation(), Fx.Pos)) / 100.f;
				if (Dm > Fx.R) { continue; }
				const float K = 1.f - FMath::Sqrt(FMath::Max(0.f, 1.f - Dm / FMath::Max(Fx.R, 1.f)));   // 輪の半径 = R × (1 − (1 − K)²)（XGearCCCombatView.cpp の X2 の輪と同じ式）
				FGapPing Pg; Pg.Pos = Mk.Target->GetActorLocation(); Pg.At = Tw + K * Fx.Dur - Fx.T; Pg.Team = Mk.Target->Team; Pg.Who = Mk.Target;
				if (GapPings.Num() < 16) { GapPings.Add(Pg); }
			}
		}
		for (int32 i = GapPings.Num() - 1; i >= 0; --i)
		{
			if (Tw < GapPings[i].At) { continue; }
			FGapFx F; F.Kind = GxTick; F.Key = NewKey(); F.T0 = Tw; F.Dur = 0.45f; F.A = GapPings[i].Pos; F.Col = A1(XGearCCCfg::TeamColor(GapPings[i].Team, Lt), 1.f); AddFx(F);
			// r3: 「見つかった敵の機体に反応が無い」（批評・頭上の縦の線は HUD の印の列に隠れた）= その機体の縁が見つけた側の色で閃く + 周りの弾ける輪
			if (const AXGearCCPawn* Tp = GapPings[i].Who.Get())
			{
				if (Tp->Body && Tp->Body->GetStaticMesh() && !Tp->IsLookGone())
				{
					FGapFx Gh; Gh.Kind = GxGhost; Gh.Key = NewKey(); Gh.T0 = Tw; Gh.Dur = 0.80f; Gh.Mesh = Tp->Body->GetStaticMesh(); Gh.X = Tp->Body->GetComponentTransform(); Gh.Col = A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f); Gh.F0 = 0.75f; AddFx(Gh);   // r4: 「見つかった相手に反応が無い」（批評 r3）= 長く強く
					Burst(Tp->GetActorLocation() + FVector(0.f, 0.f, 30.f), FVector::ZeroVector, 0.6f, 2.6f, 0.36f, A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f));
						Burst(Tp->GetActorLocation() + FVector(0.f, 0.f, 30.f), FVector::ZeroVector, 3.2f, 0.9f, 0.50f, A1(XGearCCCfg::TeamColor(Lt, Lt), 1.f));   // r4: 外から締まる輪（捉えた）
				}
			}
			XGearCCFx2::GapFx(W, TEXT("ScanPing"), GapPings[i].Pos + FVector(0.f, 0.f, 150.f), GUp, GapPings[i].Team == Lt);
			if (bTn) { Burst(GapPings[i].Pos + FVector(0.f, 0.f, 60.f), FVector::ZeroVector, 0.6f, 3.4f, 0.45f, A1(XGearCCCfg::TeamColor(GapPings[i].Team, Lt), 1.f)); }   // 批評 r1: 印が付いた瞬間が読めない
			++NGap[4];
			GapPings.RemoveAtSwap(i);
		}
	}

	// ════ 壁越しの輪郭（G33・味方の器の印 = 味方の画面だけ）= 機体の写しの縁（奥行きを見ない）+ 上から下へ走る走査の線 ════
	if (const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Lt))
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Xray);
		for (const FXGearCCMark& Mk : XGearCCJam::Marks(Ts))
		{
			const AXGearCCPawn* Q = Mk.Target;
			if (!Q || Mk.TargetHP < 0 || Q->bDead || !Q->Body || !Q->Body->GetStaticMesh() || NowS >= Mk.EndTime) { continue; }
			if (Q->IsLookGone()) { ++GapXrayCloakSkip; continue; }   // 🔴 監査 破-1: 透明の敵は描かない（docs/86 §6 の透明の行・HUD と同じ）
			const float Rem = FMath::Clamp((Mk.EndTime - NowS) / 0.4f, 0.f, 1.f);
			FGapPawn* Gq = GapP.Find(Q);
			if (!Gq) { continue; }
			if (Tw >= Gq->LosNext)
			{
				// 🔴 g1 B2: 見えている相手に掛けると赤が桃白にかすんだ = 見通しが無い時だけ（印の有る無しを見ない = FoeSeen の見通しの部分と同じ 3 点）
				Gq->LosNext = Tw + 0.15f;
				FHitResult Hl;
				const float TopZ = Q->Hull ? FMath::Max(4.f, float(Q->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
				Gq->bLos = false;
				for (const float Zo : { 60.f, 0.f, TopZ }) { if (!W->LineTraceSingleByObjectType(Hl, CamP, Q->GetActorLocation() + FVector(0.f, 0.f, Zo), ObjS, QS)) { Gq->bLos = true; break; } }
			}
			Gq->XrayK = FMath::Clamp(Gq->XrayK + (Gq->bLos ? -Dt : Dt) / 0.2f, 0.f, 1.f);
			if (Gq->XrayK <= 0.01f) { continue; }
			X2DrawSM(GK(Q, 70), Q->Body->GetStaticMesh(), TEXT("Xray_N"), Q->Body->GetComponentTransform(), A1(XGearCCCfg::TeamColor(Q->Team, Lt), 1.f), 0.f, 0.f, 0.95f * Rem * GEo(Gq->XrayK), 0.f, 50);
			++NGap[33];
		}
	}

	// ════ 時間で消える物を描く ════
	{
		TRACE_CPUPROFILER_EVENT_SCOPE(XG_Gap_Timed);
		const FVector CamF = CamR.Vector(), CamRt = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y), CamUp = FRotationMatrix(CamR).GetUnitAxis(EAxis::Z);
		for (int32 i = GapFxs.Num() - 1; i >= 0; --i)
		{
			FGapFx& F = GapFxs[i];
			const float K = (Tw - F.T0) / FMath::Max(F.Dur, 0.01f);
			if (K >= 1.f)
			{
				if (F.Kind == GxFall && F.F0 > 0.5f)
				{
					// 🔴 r2: 「割れずに消える・破片が床に落ちない」（批評）= 床で砕ける（欠片 + 塵）。🔴 Shards は配列に足す = F の参照を先に写す
					const FVector Lp = FVector(F.X.GetLocation().X, F.X.GetLocation().Y, F.F1 + 40.f) + F.B * F.Dur + F.C * 120.f;
					const int32 Tm2 = F.Team;
					XGearCCFx2::GapFx(W, TEXT("SkillHit"), Lp, GUp, Tm2 == Lt);
					XGearCCFx2::GapFx(W, TEXT("BlastDust"), Lp - FVector(0.f, 0.f, 30.f), GUp, Tm2 == Lt);
					Shards(Lp, 7, 420.f, 0.32f, 0.75f, A1(XGearCCCfg::TeamColor(Tm2, Lt), 1.f));
				}
				GapFxs.RemoveAtSwap(i);
				continue;
			}
			if (K < 0.f) { continue; }
			switch (F.Kind)
			{
			case GxSnapG:
			case GxSnapA:
			{
				// 真ん中で切れて両端へ縮む（加速）
				if (F.F0 > 0.f)
				{
					// r4: ドローンの出 = 出した機体から出た所へ減速して伸びる細い筋（0.12 秒）→ 加速して薄れる（太い帯は照準と相手を覆った）
					const FVector Tip = FMath::Lerp(F.A, F.B, GEo(K / 0.30f));
					DrawX2Beam(F.Key, F.A, Tip, FLinearColor(F.Col.R * 0.6f, F.Col.G * 0.6f, F.Col.B * 0.6f, 0.95f * (1.f - GEi(K))), F.F0, 0.f, 1.f, 0.f, 0.85f);
					break;
				}
				const FVector Mp0 = (F.A + F.B) * 0.5f;
				const float S = 1.f - GEi(K);
				const bool bG = F.Kind == GxSnapG;
				// r4: 回復の切れ目の 90 cm の帯は「上へ抜けて散る白い帯」に写った（批評 r3）= 細く・濃く
				DrawX2Beam(F.Key, F.A, FMath::Lerp(F.A, Mp0, S), A1(F.Col, 0.9f * (1.f - K)), bG ? 46.f : 60.f, bG ? 0.f : 1.f, 1.f, 0.f, bG ? 0.75f : 0.f);
				DrawX2Beam(F.Key + 1, F.B, FMath::Lerp(F.B, Mp0, S), A1(F.Col, 0.9f * (1.f - K)), bG ? 46.f : 60.f, bG ? 0.f : 1.f, 1.f, 0.f, bG ? 0.75f : 0.f);
				break;
			}
			case GxGhost:
			{
				// 残像 = 機体の写しの縁（冷めて少し縮む）
				if (UStaticMesh* Gm = F.Mesh.Get())
				{
					FTransform X = F.X; X.SetScale3D(F.X.GetScale3D() * (1.f - 0.10f * GEo(K)));
					X2DrawSM(F.Key, Gm, TEXT("HullFx_N"), X, F.Col, 0.f, 6.f, ((F.F0 > 0.f) ? F.F0 : 0.45f) * (1.f - GEi(K)), 0.f);
				}
				break;
			}
			case GxBlast:
			{
				// 爆風の範囲 = 床の輪が範囲の端まで減速して広がる（0.12 秒）→ 留まる → 冷める + 縁に立ってすぐ沈む低い幕
				const float T = Tw - F.T0;
				const float Gr = GEo(T / 0.12f);
				const float Fade = 1.f - GEi(FMath::Clamp((T - 0.30f) / 0.70f, 0.f, 1.f));   // r2: 「透明度だけで 0.4 秒で消える」（批評）= 長く留まって冷める
				const FLinearColor Tc = A1(XGearCCCfg::TeamColor(F.Team, Lt), 1.f);
				const FRotator Rr = FaceZ(F.B);
				X2Draw(F.Key, TEXT("Ring"), TEXT("FloorRing_N"), FTransform(Rr, F.A, FVector(F.F1 * (0.35f + 0.65f * Gr))), Tc, 18.f, 1.6f, 0.95f * Fade, 1.f);   // r3: 細い輪は白い床に溶けた = 太い帯
				const float Hc = FMath::Sin(FMath::Clamp(T / 0.32f, 0.f, 1.f) * PI);
				(void)Hc;   // r3: 光の壁（Column_N）は写らなかった = 消す（太い輪・欠片・塵で）
				X2Draw(F.Key + 2, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Rr, F.A, FVector(F.F1 * 0.55f * (0.35f + 0.65f * GEo(T / 0.20f)))), Tc, 10.f, 1.2f, 0.7f * Fade, 1.f);   // r2: 内の輪（奥行き）
				// r4: 「233 ms 以降何も残らない・重さが無い」（批評 r3）= 床に残る石色の斜線の輪（焦げた窪み・ゆっくり冷める）
				X2Draw(F.Key + 3, TEXT("Ring"), TEXT("Glyph_N"), FTransform(FRotator(0.f, T * 20.f, 0.f), F.A + FVector(0.f, 0.f, 2.f), FVector(F.F1 * 0.42f)), FLinearColor(0.62f, 0.55f, 0.48f, 1.f), 14.f, 0.3f, 0.9f * (1.f - GEi(K)), 0.f);
				break;
			}
			case GxStreak:
				if (bPl)
				{
					// 🔴 外しの回 17: 床の跡 = 両端の細い線 2 本（前の床の帯は山形の柄 = 薄い板が並んで見えた）
					const FVector Dv = (F.B - F.A).GetSafeNormal2D(), Sv(-Dv.Y, Dv.X, 0.f);
					for (int32 s = 0; s < 2; ++s)
					{
						const FVector Of = Sv * (s == 0 ? 42.f : -42.f) + FVector(0.f, 0.f, 4.f);
						LineT(F.Key + uint64(s), F.A + Of, F.B + Of, A1(F.Col, 0.9f * (1.f - GEi(K))), 7.f, 1.f, 1.8f);
					}
					break;
				}
				X2Draw(F.Key, TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, float((F.B - F.A).Rotation().Yaw), 0.f), F.A, FVector(FMath::Max(float(FVector::Dist2D(F.A, F.B)), 50.f) / 100.f, F.F0 / 100.f * (1.f - 0.4f * K), 1.f)), F.Col, float(FVector::Dist2D(F.A, F.B)), 4.f, 0.8f * (1.f - GEi(K)), 0.f);
				break;
			case GxFall:
			{
				// 外れた節 = 進んでいた勢いのまま、外へ傾きながら落ちる（石・金属 = 重さ 1.2・行き過ぎ 0）
				const float T = Tw - F.T0;
				FVector Pf = F.X.GetLocation() + F.B * T + F.C * (60.f * GEi(K)) - FVector(0.f, 0.f, 0.5f * 1800.f * T * T);
				if (F.F0 > 0.5f) { Pf.Z = FMath::Max(float(Pf.Z), F.F1 - 40.f); }
				const FVector Ax = FVector::CrossProduct(FVector::UpVector, F.C).GetSafeNormal();
				const FQuat Q = FQuat(Ax, FMath::DegreesToRadians(-75.f * GEi(K))) * F.X.GetRotation();
				if (F.I0 >= 8)
				{
					// 🔴 RI1 段 1d: 新しい形の節（両側とも割れた面）
					const FString Mc = FString::Printf(TEXT("WallN_%d"), FMath::Clamp(F.I0 - 8, 0, 4));
					if (UMaterialInstanceDynamic* Mi = X2Draw(F.Key, *Mc, (F.Team == Lt) ? TEXT("CrystalWall3_A") : TEXT("CrystalWall3_F"), FTransform(Q, Pf, FVector(1.f)), F.Col)) { Mi->SetScalarParameterValue(TEXT("EdgeL"), 1.f); Mi->SetScalarParameterValue(TEXT("EdgeR"), 1.f); }
					break;
				}
				const FString Mn = FString::Printf(TEXT("Wall_%d"), FMath::Clamp(F.I0, 0, 4));
				X2Draw(F.Key, *Mn, XGearCCFx2::WallThin() ? ((F.Team == Lt) ? TEXT("CrystalWall2_A") : TEXT("CrystalWall2_F")) : ((F.Team == Lt) ? TEXT("CrystalWall_A") : TEXT("CrystalWall_F")), FTransform(Q, Pf, FVector(1.f)), F.Col);   // r2: 縮めない（床で砕ける）
				break;
			}
			case GxDronePop:
			{
				const float S = 1.f - GEi(FMath::Clamp(K / (bPl ? 0.08f : 0.38f), 0.f, 1.f));   // 直し 1 回目: 胴が残ったまま光が乗り「壊れた事が見えない」（批評役 r1）= すぐ消して、閃光と飛ぶ筋に譲る
				if (bPl) { if (S > 0.02f) { X2Draw(F.Key, TEXT("X5Ell"), TEXT("HullLine_N"), FTransform(FRotator(0.f, Tw * 360.f, 0.f), F.A, FVector(0.122f, 0.144f, 0.115f) * S), FLinearColor(0.42f, 0.45f, 0.60f, 1.f), 1.f, 3.f, 1.f, 0.f); } }   // 🔴 外しの回 12: 丸い胴が縮んで消える
				else if (S > 0.02f) { X2Draw(F.Key, TEXT("Crystal_2"), TEXT("CrystalS_N"), FTransform(FRotator(90.f, Tw * 360.f, 0.f), F.A, FVector(1.5f * S, 2.1f * S, 2.1f * S)), F.Col); }
				X2Draw(F.Key + 1, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, F.A, FVector(0.4f + 1.4f * GEo(K))), F.Col, 8.f, 0.f, 0.8f * (1.f - GEi(K)), 0.f);
				break;
			}
			case GxRoadEnd:
			{
				// 縁の線が両端から真ん中へ縮む（加速）
				const FVector Dw = FRotator(0.f, F.F0, 0.f).Vector(), Pw(-Dw.Y, Dw.X, 0.f);
				const float Lr = F.F1 * 100.f, Hw = F.C.X * 100.f;
				const float S = 1.f - GEi(K);
				for (int32 s = -1; s <= 1; s += 2)
				{
					const FVector E0 = F.A + Pw * (Hw * float(s)) + Dw * (Lr * 0.5f * (1.f - S)), E1 = F.A + Pw * (Hw * float(s)) + Dw * (Lr * (0.5f + 0.5f * S));
					X2Draw(F.Key + (s > 0 ? 1 : 0), TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, F.F0, 0.f), E0 - Pw * 25.f, FVector(FMath::Max(float(FVector::Dist(E0, E1)), 10.f) / 100.f, 0.5f, 1.f)), F.Col, Lr, 0.f, 1.f - K, 0.f);
				}
				break;
			}
			case GxScanOwn:
			{
				// 自分のスキャン（敵が 0）= 範囲まで減速して広がる輪 → 灰へ冷める
				const float Ke = 1.f - FMath::Square(1.f - FMath::Clamp(K / 0.76f, 0.f, 1.f));
				const FLinearColor Cg = FMath::Lerp(F.Col, FLinearColor(0.62f, 0.60f, 0.58f, 1.f), GEo(K));
				X2Draw(F.Key, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, F.A, FVector(FMath::Max(Skill::ScanRM * Ke, 0.6f))), Cg, 72.f, 2.5f, 1.f - K * K, 1.f);
				X2Draw(F.Key + 1, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, F.A, FVector(FMath::Max(Skill::ScanRM * Ke * 0.72f, 0.4f))), Cg, 48.f, 0.f, 0.6f * FMath::Square(1.f - K), 0.f);
				const float Hm = 1.6f * (1.f - K) * (1.f - K);   // 波の前の低い光の幕（スキャンの輪と同じ）
				if (Hm > 0.05f && bTn) { X2Draw(F.Key + 2, TEXT("Tube"), TEXT("ScanWall_N"), FTransform(FRotator::ZeroRotator, F.A - FVector(0.f, 0.f, 5.f), FVector(FMath::Max(Skill::ScanRM * Ke, 3.f), FMath::Max(Skill::ScanRM * Ke, 3.f), 10.f)), Cg, 5.f, float(FMath::Max(FMath::RoundToInt(6.2832f * Skill::ScanRM * Ke / 4.f), 8)), 0.85f * (1.f - K * K), 0.f); }   /* 🔴 段 2: 空振りも光の壁（灰へ冷める）*/
				else if (Hm > 0.05f) { ScanPickets(GK(&GapPings, 0x10), F.A, FMath::Max(Skill::ScanRM * Ke, 0.6f) * 100.f, K, Cg); }   // r3: 光の壁は写らなかった = 床から立つ光の杭の輪
				break;
			}
			case GxTick:
			{
				// スキャンの印の点 = 敵の位置に縦の細い線（減速して伸びる）+ 小さい輪
				Strip(F.Key, F.A - FVector(0.f, 0.f, 40.f), F.A + FVector(0.f, 0.f, 260.f * GEo(K / 0.3f)), A1(F.Col, 1.f - GEi(K)), 22.f, 2.f, 1.f, 0.55f);
				X2Draw(F.Key + 1, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, F.A - FVector(0.f, 0.f, 30.f), FVector(0.6f + 1.6f * GEo(K))), F.Col, 8.f, 0.f, 0.85f * (1.f - GEi(K)), 0.f);
				break;
			}
			case GxScopeIn:
			case GxScopeOut:
			{
				// スコープ: カメラの前 2.5 m の画面の縁から寄る筋 8 本（真ん中 25% には入らない）/ 解いた時は開く輪
				const float Dc = 250.f;
				const FVector Cc = CamP + CamF * Dc;
				if (F.Kind == GxScopeIn)
				{
					// 🔴 r2: 画面の縁の筋 8 本は框で切れて「白い短い線 2 本」に写った（批評）= 照準の斜め 4 か所へ寄って止まる結晶（真ん中の 20% の外 = 13°）
					// r3: 斜めの細片は「ひっかき傷・塵」に見えた（批評）= 照準の斜め 4 か所に寄って止まる L 字の枠（縦と横の結晶 2 本ずつ）
					for (int32 k = 0; k < 4; ++k)
					{
						const float Sx = (k & 1) ? 1.f : -1.f, Sy = (k & 2) ? 1.f : -1.f;
						const float Rg = Dc * FMath::Tan(FMath::DegreesToRadians(FMath::Lerp(20.f, 10.5f, GEo(K / 0.45f))));
						const FVector Cn = Cc + CamRt * (Sx * Rg) + CamUp * (Sy * Rg * 0.62f);
						const float Al = 1.f - GEi(FMath::Clamp((K - 0.7f) / 0.3f, 0.f, 1.f));
						const float Ln = Dc * 0.055f;   // r5: 数 px で床の小石に見えた（批評 r4）
						if (bPl)
						{
							// 🔴 外しの回 16: 細い L 字の線だけ
							const FLinearColor Cl(F.Col.R * 0.8f, F.Col.G * 0.8f, F.Col.B * 0.8f, Al);
							LineT(F.Key + uint64(k * 2), Cn, Cn - CamRt * (Sx * Ln), Cl, 1.5f);
							LineT(F.Key + uint64(k * 2 + 1), Cn, Cn - CamUp * (Sy * Ln), Cl, 1.5f);
							if (k == 0) { XGearCCFx2::PlainNote(16); }
							continue;
						}
						X2Draw(F.Key + uint64(k * 2), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform((CamRt * -Sx).Rotation(), Cn - CamRt * (Sx * Ln * 0.5f), FVector(Ln / 100.f, 0.16f, 0.16f)), FLinearColor(F.Col.R * 0.45f, F.Col.G * 0.45f, F.Col.B * 0.45f, Al));
						X2Draw(F.Key + uint64(k * 2 + 1), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform((CamUp * -Sy).Rotation(), Cn - CamUp * (Sy * Ln * 0.5f), FVector(Ln / 100.f, 0.16f, 0.16f)), FLinearColor(F.Col.R * 0.45f, F.Col.G * 0.45f, F.Col.B * 0.45f, Al));
					}
				}
				else { X2Draw(F.Key, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FaceZ(-CamF), Cc, FVector(Dc * FMath::Tan(FMath::DegreesToRadians(FMath::Lerp(13.f, 26.f, GEo(K)))) / 100.f)), F.Col, 16.f, 0.f, 0.7f * (1.f - GEi(K)), 0.f); }
				break;
			}
			case GxLockLine:
			{
				// ドローンが見つけた = 進む向きへ伸びる細い錠の線（減速して伸びて薄れる）
				const FVector Tip = F.A + F.B * (650.f * GEo(K / 0.5f));
				DrawX2Beam(F.Key, F.A, Tip, A1(F.Col, 0.85f * (1.f - GEi(K))), 10.f, 1.f, 0.8f, 0.f);
				X2Draw(F.Key + 1, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FaceZ(F.B), F.A + F.B * (90.f * GEo(K)), FVector(1.4f - 0.9f * GEo(K))), F.Col, 6.f, 0.f, 0.8f * (1.f - GEi(K)), 0.f);
				break;
			}
			case GxRingBurst:
			{
				// 弾ける輪 = 減速して広がり（F0 → F1 m）・加速して消える。B = 0 ならカメラへ向く
				const FVector Nn = F.B.IsNearlyZero() ? (CamP - F.A).GetSafeNormal() : F.B.GetSafeNormal();
				const float Rr = F.F0 + (F.F1 - F.F0) * GEo(K);
				X2Draw(F.Key, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FaceZ(Nn), F.A, FVector(FMath::Max(Rr, 0.05f))), A1(F.Col, 1.f), 12.f, 0.f, 1.f - GEi(K), 0.f);
				break;
			}
			case GxShards:
			{
				// 飛び散る結晶の欠片 = 外と上へ・重力・回る・終わりに縮んで薄れる（Team = 種）
				const float T = Tw - F.T0;
				for (int32 k = 0; k < F.I0; ++k)
				{
					const float H0 = FMath::Frac(FMath::Sin(float(F.Team * 7 + k) * 12.9898f) * 43758.5f), H1 = FMath::Frac(FMath::Sin(float(F.Team * 13 + k) * 78.233f) * 24634.6f);
					const float An = (float(k) + 0.6f * H0) * 6.2831853f / float(F.I0);
					const FVector V0 = FVector(FMath::Cos(An), FMath::Sin(An), 0.6f + 0.8f * H1).GetSafeNormal() * F.F0 * (0.7f + 0.5f * H1);
					const FVector Pk = F.A + V0 * T - FVector(0.f, 0.f, 0.5f * 980.f * T * T);
					const float Sc = F.F1 * (1.f - 0.6f * GEi(FMath::Clamp((K - 0.5f) / 0.5f, 0.f, 1.f)));
					if (bPl)
					{
						// 🔴 外しの回 24: 短い光の筋（同じ数・同じ道筋。速さの向きに伸び、遅くなると縮む）
						// C.Z = 止まりかける強さ（1/秒・0 = 前と同じ道筋）: 自機のまわりの筋は、速さが一定だと 0.2 秒で画面の外へ出た（撮影 s3 の B17）
						//   その時は、機体の高さで横へ広がる・長さを保つ（速さに合わせて縮めると丸い粒につぶれた = 撮影 s4）
						const float Dg = float(F.C.Z); const bool bDg = Dg > 0.f;
						//   直し 2 回目（批評役 r2「10 の弧の切れ端に見える」）: 機体の高さで横へ散る筋は、後ろから見ると 10 の途切れた弧と同じ横の短い線だった → 出した時のカメラの面で、船体の輪郭から外へ開く扇（左右の横 → 上。真上 = 照準の所は空ける）
						const FVector Fd0 = F.B.GetSafeNormal(), Rr0 = FVector::CrossProduct(FVector::UpVector, Fd0).GetSafeNormal(), Ur0 = FVector::CrossProduct(Fd0, Rr0);
						const int32 Nh0 = FMath::Max(F.I0 / 2, 1);
						const float Ad0 = FMath::DegreesToRadians(FMath::Lerp(-4.f, 66.f, float(k % Nh0) / FMath::Max(float(Nh0 - 1), 1.f)) + 5.f * (H0 - 0.5f)), Sg0 = (k < Nh0) ? -1.f : 1.f;
						const FVector Vs = bDg ? (Rr0 * (FMath::Cos(Ad0) * Sg0) + Ur0 * FMath::Sin(Ad0)) * (F.F0 * (0.8f + 0.4f * H1)) : V0;
						const float Ed = bDg ? FMath::Exp(-Dg * T) : 1.f, Td = bDg ? (1.f - Ed) / Dg : T, Gz = bDg ? 90.f : 980.f;
						const FVector Vt = Vs * Ed - FVector(0.f, 0.f, Gz * T);
						const FVector Vn = Vt.GetSafeNormal();
						// カメラの近く: 14 m より近い所では、見かけの大きさを 14 m の時と同じに・2.5 m より近い所では薄く（自機のそばの筋が太い棒に見えた = 撮影 p2 の E16）
						const FVector Pj = (bDg ? F.A + Vs * Td - FVector(0.f, 0.f, 0.5f * Gz * T * T) : Pk) + (bDg ? Rr0 * (FMath::Cos(Ad0) * Sg0) + Ur0 * (FMath::Sin(Ad0) * 0.55f) : FVector(FMath::Cos(An), FMath::Sin(An), 0.25f)) * float(F.C.Y);
						const float Dk = float(FVector::Dist(Pj, CamP)), Nk = FMath::Clamp(Dk / 1400.f, FMath::Max(0.15f, float(F.C.X)), 1.f);
						const float Ls = FMath::Clamp((bDg ? F.F0 * (1.f - 0.6f * K) * 1.5f : float(Vt.Size())) * 0.100f, 12.f, bDg ? 74.f : 66.f) * FMath::Clamp(Sc / 0.28f, 0.45f, 1.5f) * Nk;
						Comet(F.Key + uint64(k), Pj - Vn * (Ls * 0.62f), Pj + Vn * (Ls * 0.38f), A1(F.Col, (1.f - GEi(FMath::Clamp((K - 0.6f) / 0.4f, 0.f, 1.f))) * FMath::Clamp((Dk - 120.f) / 130.f, 0.f, 1.f)), FMath::Max(FMath::Clamp(13.f * Sc, 2.2f, 4.6f) * Nk, 0.9f), 2.4f, 0.85f);   // 直し 2 回目（批評役 r2「昼は光らず板に見える」）: 太さを半分に・長さを 1.35 倍に・縁を芯と同じ色に寄せる ｜ 直し 1 回目: 先が明るく尾が細る光の筋（両端が同じ太さの線は「短い板・とげ」に見えた = 批評役 r1）
						if (k == 0) { XGearCCFx2::PlainNote(24); }
						continue;
					}
					static const TCHAR* Cm[4] = { TEXT("Crystal_0"), TEXT("Crystal_1"), TEXT("Crystal_0"), TEXT("Crystal_1") };   // r3: 太い結晶は「平たい硬貨」に見えた（批評）
					X2Draw(F.Key + uint64(k), Cm[k & 3], TEXT("CrystalD_N"), FTransform(FRotator(T * 400.f * (H0 - 0.5f), T * 300.f + H1 * 360.f, T * 500.f * (H1 - 0.5f)), Pk, FVector(Sc)), A1(F.Col, 1.f - GEi(FMath::Clamp((K - 0.6f) / 0.4f, 0.f, 1.f))));
				}
				break;
			}
			case GxCrack:
			{
				const FVector Nn = F.B.GetSafeNormal();
				FVector T1 = FVector::CrossProduct(Nn, FVector::UpVector);
				if (T1.SizeSquared() < 0.01f) { T1 = FVector::CrossProduct(Nn, FVector::ForwardVector); }
				T1.Normalize();
				const FVector T2 = FVector::CrossProduct(Nn, T1).GetSafeNormal();
				for (int32 c = 0; c < 4; ++c)
				{
					const float Hc = FMath::Frac(FMath::Sin(float(F.Team * 5 + c) * 12.9898f) * 43758.5f);
					const float An = (float(c) + 0.5f * Hc) * 1.5708f;
					const FVector Dc = T1 * FMath::Cos(An) + T2 * FMath::Sin(An);
					const FVector A0 = F.A + Nn * 4.f;
					Bolt(F.Key + uint64(c * 2), A0, A0 + Dc * ((70.f + 50.f * Hc) * GEo(K / 0.22f)), FLinearColor(1.f, 0.86f, 0.62f, 1.f - GEi(K)), 7.f, 2, 10.f, float(F.Team + c), 0.6f);
				}
				break;
			}
			case GxColumnFlash:
			{
				const float T = Tw - F.T0;
				Strip(F.Key, F.A, F.A + FVector(0.f, 0.f, FMath::Max(F.F1 * GEo(T / 0.12f), 0.05f) * 100.f), A1(F.Col, 1.f - GEi(K)), F.F0 * 100.f, 2.f, 1.f, 0.5f);
				break;
			}
			default: break;
			}
		}
	}
	if (Tw - GapLogT >= 10.f)
	{
		GapLogT = Tw;
		FString L;
		for (int32 g = 1; g <= 36; ++g) { if (NGap[g] > 0) { L += FString::Printf(TEXT(" G%d %d"), g, NGap[g]); } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] 技の抜けを埋める回（xgear.CCFxGap 1）: 描いた / 出した回数 =%s ｜ 時間で消える物 いま %d・敵の見通し 在った %d・塞がれていた %d・壁越しの輪郭を透明で飛ばした %d・自機の印 画面の位置から %d / 前の置き方 %d・列が一杯で捨てた「状態が替わった瞬間」の飾り %d"), L.IsEmpty() ? TEXT(" まだ 0") : *L, GapFxs.Num(), GapFoeSeenN, GapFoeHiddenN, GapXrayCloakSkip, GapOwnAtHit, GapOwnAtMiss, GapStateDrop);
		UE_LOG(LogTemp, Warning, TEXT("[CC-GAP] %s"), *XGearCCFx2::PlainLine());
	}
}
