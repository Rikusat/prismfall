// XGearCCCombatView5 — 素材の回（docs/78 §5z-10・C-371）: 専用のメッシュで出す効果（盾 = XGearCCFx2::DefMesh〔xgear.CCFxDefMesh 1 = 既定で入〕/ 区画・ビーム・ドローン = xgear.CCFxSet ≥ 5 / 場の出来事 = ≥ 6）。
//   🔴 見えだけ・網に足す物 0: 読むのは全員に届いている欄（AltBits・AltYaw8）と、手元の見せ弾の当たり。当たり・ダメージ・機体の動きは変えない。
//   ディフェンダーの膜（右クリック）= 六角の蜂の巣の目が並ぶ、丸く張り出した盾（SM_X2_HexShield・M_X2_HexShield_A / _F）。
//     形 = 機体の中心の球の一部（半径 2.4 m・弦 3.9 m）のなめらかな殻（SM_X2_HexShell・目は材が描く）・左右は照準の向き ±55° = サーバーが当たりを 70% 減らす角（XGearCC::Alt::BarrierHalfDeg）と同じ = 見え = 判定。
//     張る = 目が中心から外へ順に組み上がる（0.30 秒・行き過ぎて戻る）/ 解く = 外から中心へ縮んで消える（0.16 秒）/ 被弾 = 当たった点から波紋が走る（材）。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCDrone.h"
#include "XGearCCGameState.h"
#include "XGearCCTuning.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

bool AXGearCCCombatView::TickX2Shields(float Dt, const TArray<const AXGearCCPawn*>& BarrierV)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X2Shields);
	UWorld* W = GetWorld();
	const bool bOn = W && XGearCCFx2::DefMesh(W);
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
		X2ShieldMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX2/SM_X2_HexShell.SM_X2_HexShell"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldPlate = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX2/SM_X2_HexPlate.SM_X2_HexPlate"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldMatA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X2_HexShell_A.M_X2_HexShell_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX2/M_X2_HexShell_F.M_X2_HexShell_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		X2ShieldLoad = (X2ShieldMesh && X2ShieldPlate && X2ShieldMatA && X2ShieldMatF) ? 1 : -1;
		for (int32 i = 0; i < 5; ++i) { if (UObject* O = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_Wall_%d.SM_X2_Wall_%d"), i, i), nullptr, LOAD_NoWarn | LOAD_Quiet)) { X2Keep.Add(O); } }
		for (const TCHAR* Mn : { TEXT("/Game/XGear/VFX2/M_X2_CrystalWall_A.M_X2_CrystalWall_A"), TEXT("/Game/XGear/VFX2/M_X2_CrystalWall_F.M_X2_CrystalWall_F") }) { if (UObject* O = LoadObject<UMaterialInterface>(nullptr, Mn, nullptr, LOAD_NoWarn | LOAD_Quiet)) { X2Keep.Add(O); } }   // 壁の資産 = 最初の壁で読むと止まる → 先に読んで持っておく
		for (int32 i = 0; i < 5; ++i) { if (UObject* O = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_WallN_%d.SM_X2_WallN_%d"), i, i), nullptr, LOAD_NoWarn | LOAD_Quiet)) { X2Keep.Add(O); } }   // 🔴 C-436（RI1 段 2）: 壁の新しい形（既定）も先に読む = 最初の新しい形の壁で止まらない
		for (const TCHAR* Mn : { TEXT("/Game/XGear/VFX2/M_X2_CrystalWall3_A.M_X2_CrystalWall3_A"), TEXT("/Game/XGear/VFX2/M_X2_CrystalWall3_F.M_X2_CrystalWall3_F") }) { if (UObject* O = LoadObject<UMaterialInterface>(nullptr, Mn, nullptr, LOAD_NoWarn | LOAD_Quiet)) { X2Keep.Add(O); } }
		if (X2ShieldLoad < 0) { UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 六角の盾の資産が無い（SM_X2_HexShield %d・M_X2_HexShield_A %d・_F %d）= 前の板で出す・content の工程 30 を回す"), X2ShieldMesh ? 1 : 0, X2ShieldMatA ? 1 : 0, X2ShieldMatF ? 1 : 0); }
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 六角の盾の資産を読んだ（板の面 %d・殻の面 %d・形 %d = 0 板 / 1 殻）"), X2ShieldPlate->GetNumTriangles(0), X2ShieldMesh->GetNumTriangles(0), XGearCCFx2::ShieldForm()); }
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
		// Ric 2026-12-05: 外形 = 前の版の板（機体の前 BarrierAheadM・幅と高さ = BarrierWM × BarrierHM）。丸い殻（機体の中心）は比べる用
		const bool bPlate = XGearCCFx2::ShieldForm() == 0;
		UStaticMesh* WantMesh = bPlate ? X2ShieldPlate.Get() : X2ShieldMesh.Get();
		if (C->GetStaticMesh() != WantMesh) { C->SetStaticMesh(WantMesh); }
		const FRotator Rs(0.f, S.Yaw, 0.f);
		C->SetWorldLocationAndRotation(bPlate ? S.Loc + Rs.Vector() * (XGearCC::Alt::BarrierAheadM * 100.f) : S.Loc, Rs);
		C->SetWorldScale3D(bPlate ? FVector(1.f, XGearCC::Alt::BarrierWM / 3.4f, XGearCC::Alt::BarrierHM / 2.2f) : FVector(1.f));
		if (M)
		{
			M->SetScalarParameterValue(TEXT("Open"), S.Open);
			{   // docs/78 §5z-13: 盾に当たった時の光 = 表の行（材の 6 つの数）
				const XGearCCFx2::FShieldHitLook& Lk = XGearCCFx2::ShieldHitLook();
				M->SetScalarParameterValue(TEXT("HitFace"), Lk.Face); M->SetScalarParameterValue(TEXT("HitLine"), Lk.Line); M->SetScalarParameterValue(TEXT("HitFlash"), Lk.Flash);
				M->SetScalarParameterValue(TEXT("HitRad"), Lk.Rad); M->SetScalarParameterValue(TEXT("HitHot"), Lk.Hot); M->SetScalarParameterValue(TEXT("HitHole"), Lk.Hole);
			}
			M->SetScalarParameterValue(TEXT("OwnK"), S.bOwn ? 0.42f : 1.f);   // 持ち主の画面 = 盾ごしに敵と照準を読む = 面も線も薄く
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

// ════ 第 2 段: メッシュで描く効果（X2Draw）════
UStaticMesh* AXGearCCCombatView::X2LoadMesh(const TCHAR* Name)
{
	const FName Nm(Name);
	if (TObjectPtr<UStaticMesh>* F = X2MeshCache.Find(Nm)) { return F->Get(); }
	if (X2Missing.Contains(Nm)) { return nullptr; }
	const FString Pn = FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_%s.SM_X2_%s"), Name, Name);
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Pn, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M) { X2Missing.Add(Nm); UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 素材の回のメッシュが無い: SM_X2_%s（content の工程 30）"), Name); return nullptr; }
	X2MeshCache.Add(Nm, M);
	return M;
}

UMaterialInterface* AXGearCCCombatView::X2LoadMat(const TCHAR* Name)
{
	const FName Nm(*(FString(TEXT("M:")) + Name));
	if (TObjectPtr<UMaterialInterface>* F = X2MatCache.Find(Nm)) { return F->Get(); }
	if (X2Missing.Contains(Nm)) { return nullptr; }
	const FString Pn = FString::Printf(TEXT("/Game/XGear/VFX2/M_X2_%s.M_X2_%s"), Name, Name);
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *Pn, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M) { X2Missing.Add(Nm); UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 素材の回の材が無い: M_X2_%s（content の工程 30）"), Name); return nullptr; }
	X2MatCache.Add(Nm, M);
	return M;
}

bool AXGearCCCombatView::X2Ready()
{
	if (X2ReadyState == 0)
	{
		static const TCHAR* Ms[] = { TEXT("Ribbon"), TEXT("Tube"), TEXT("Ring"), TEXT("RingThin"), TEXT("RingMid"), TEXT("Disc"), TEXT("HexDome"), TEXT("Crystal_2") };
		static const TCHAR* Mt[] = { TEXT("Beam_N"), TEXT("Curtain_N"), TEXT("FloorRing_N"), TEXT("FloorDisc_N"), TEXT("Road_N"), TEXT("Column_N"), TEXT("CrystalS_N"), TEXT("HexShield_A"), TEXT("HexShield_F") };
		bool bOk = true;
		for (const TCHAR* N : Ms) { bOk = (X2LoadMesh(N) != nullptr) && bOk; }
		for (const TCHAR* N : Mt) { bOk = (X2LoadMat(N) != nullptr) && bOk; }
		X2ReadyState = bOk ? 1 : -1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 素材の回・第 2 段のメッシュの効果の資産: %s（メッシュ %d・材 %d）"), bOk ? TEXT("読めた") : TEXT("🔴 足りない = 前の線で描く"), X2MeshCache.Num(), X2MatCache.Num());
	}
	return X2ReadyState > 0;
}

// 🔴 外しの回（網の監査 3・4 巡目 = N-10）: メッシュの効果の部品を 1 つ取る。上限 = xgear.CCFxPool（512・前 = 160）。
//   時間で消える効果（弾けた輪・ひび・欠片 = 鍵の 0x800）は、最後の xgear.CCFxPoolKeep（352）席を使わない = 前と同じ 160 まで（密な 10 秒で、飾りも入れて 388 個 要った = 2026-12-28 の形 A）。混んだ時に先に欠けるのは飾り。
//   前は早い者勝ち = 天蓋に重散弾が当たる（1 粒でひび 8 + 輪 1 = 9 個）と満杯になり、後から来た状態の印（影分身の印も）だけが欠けた = 本物が読めえた
UStaticMeshComponent* AXGearCCCombatView::X2Take(uint64 Key, const TCHAR* MatN, int32& OutIdx)
{
	auto Timed = [](uint64 K) { return (K >> 56) == 0x47 && (K & 0x800) != 0 && (K & X2StateBit) == 0; };   // X2StateBit = 状態が替わった瞬間の飾り = 印の側（本物と分身の 3 機に同時に出るはずの物）
	const bool bTimed = Timed(Key);   // XGearCCCombatView6.cpp の GK の鍵（0x47）で、時間で消える物（GapCanopyHit・GapBlast・NewKey の 0x800。機体の印の鍵は 0x800 より小さい）
	const int32 Max = XGearCCFx2::PoolMax();
	UStaticMeshComponent* C = (X2Insts.Num() < Max - (bTimed ? XGearCCFx2::PoolKeep() : 0)) ? TakeComp(X2Pool, OutIdx, Max) : nullptr;
	if (C && OutIdx >= 0)
	{
#if !UE_BUILD_SHIPPING
		if (!bTimed) { int32 Nm = 1; for (const auto& E : X2Insts) { Nm += Timed(E.Key) ? 0 : 1; } NX2MarkMax = FMath::Max(NX2MarkMax, Nm); }   // 計器: 印が同時に要った数（新しく取った時だけ数える）
#endif
		return C;
	}
	++NX2Full;
#if !UE_BUILD_SHIPPING
	if (!bTimed) { ++NX2FullMark; }
	++X2FullMat.FindOrAdd(FString(MatN));
#endif
	return nullptr;
}

UMaterialInstanceDynamic* AXGearCCCombatView::X2Draw(uint64 Key, const TCHAR* MeshN, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3)
{
	// 🔴 外しの回: 斜めの短い板が並ぶ輪（材 Glyph = スタンビームの当たっている印・回復中の足元ほか 6 か所・表 1 には無い）は、仮の見えでは切れ目の無い細い輪へ（斜めの切れ端が、薄い板が並んでいるように見える）。口 0 では前のまま
	if (FCString::Strcmp(MatN, TEXT("Glyph_N")) == 0 && XGearCCFx2::Plain(GetWorld())) { return X2Draw(Key, MeshN, TEXT("ThreadFlat_N"), T, FLinearColor(Col.R, Col.G, Col.B, Col.A * P2), 0.f, 0.f, 2.2f, 0.f); }
	UStaticMesh* Sm = X2LoadMesh(MeshN);
	UMaterialInterface* Mat = X2LoadMat(MatN);
	if (!Sm || !Mat) { return nullptr; }
	if (FCString::Strncmp(MeshN, TEXT("Crystal_"), 8) == 0) { XGearCCFx2::PlainNote(0); }   // 計器: 元 1 のとがった結晶を描いた回り（仮の見えでは 0 のはず）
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
	if (C->GetStaticMesh() != Sm) { C->SetStaticMesh(Sm); }
	if (!X2PoolMids[I->Comp] || X2PoolMat[I->Comp] != Mat)
	{
		X2PoolMids[I->Comp] = UMaterialInstanceDynamic::Create(Mat, this);
		X2PoolMat[I->Comp] = Mat;
		C->SetMaterial(0, X2PoolMids[I->Comp]);
	}
	C->SetWorldTransform(T);
	if (C->TranslucencySortPriority != 0) { C->SetTranslucentSortPriority(0); }   // 技の抜けを埋める回: 壁越しの輪郭（描く順 50）に使った部品を使い回した時に戻す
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

// 計器: 上限で出せなかった物のうち、機体の印など（時間で消える飾りでない物）の数と、材の名の上位 6 つ
FString AXGearCCCombatView::X2FullLine() const
{
	FString L = FString::Printf(TEXT("・うち印 %d・印は同時に最大 %d 個・残した席 %d"), NX2FullMark, NX2MarkMax, XGearCCFx2::PoolKeep());
	TMap<FString, int32> C = X2FullMat;
	C.ValueSort([](int32 A, int32 B) { return A > B; });
	int32 n = 0;
	for (const TPair<FString, int32>& It : C) { if (n++ >= 6) { break; } L += FString::Printf(TEXT("%s%s %d"), (n == 1) ? TEXT(" ｜ 材 ") : TEXT("・"), *It.Key, It.Value); }
	return L;
}
void AXGearCCCombatView::X2End()
{
	if (X2Insts.Num() > 0)
	{
		for (auto It = X2Insts.CreateIterator(); It; ++It)
		{
			if (It.Value().Frame == X2Frame) { continue; }
			if (X2Pool.IsValidIndex(It.Value().Comp) && X2Pool[It.Value().Comp]) { X2Pool[It.Value().Comp]->SetVisibility(false); }
			It.RemoveCurrent();
		}
	}
	++X2Frame;
	// 🔴 外しの回: 計器の行をここへ移した（前 = 区画が在る間だけ通る DrawX2Fields の終わり = 区画の無い 10 秒の満杯が、行に出なかった）
	const UWorld* W = GetWorld();
	if (!W) { return; }
	const float Now = W->GetTimeSeconds();
	static float LastLog = -99.f;
	if (Now - LastLog >= 10.f || Now < LastLog)
	{
		LastLog = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FX2] 素材の回・第 2 段: メッシュの効果 いま %d 個・置いた延べ %d・器 %d / %d（満杯で出せなかった %d%s）"), X2Insts.Num(), NX2Draw, X2Pool.Num(), XGearCCFx2::PoolMax(), NX2Full, *X2FullLine());
	}
}

// 帯: A → B。幅 cm・Mode 0 = 流れる 2 本の縒り（回復）/ 1 = 稲妻・Power 0〜1・ArcCm = 真ん中のふくらみ（上へ）
UMaterialInstanceDynamic* AXGearCCCombatView::DrawX2Beam(uint64 Key, const FVector& A, const FVector& B, const FLinearColor& Col, float WidthCm, float Mode, float Power, float ArcCm, float Sat)
{
	const FVector D = B - A;
	const float Len = float(D.Size());
	if (Len < 30.f) { return nullptr; }
	UMaterialInstanceDynamic* M = X2Draw(Key, TEXT("Ribbon"), TEXT("Beam_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, WidthCm / 100.f, 1.f)), Col, Len, Mode, Power, ArcCm);
	if (M) { M->SetScalarParameterValue(TEXT("Sat"), Sat); }
	return M;
}

void AXGearCCCombatView::DrawX2Drone(const AXGearCCDrone* D, int32 LocalTeam)
{
	UWorld* W = GetWorld();
	if (!W || !D) { return; }
	const FLinearColor Tc = XGearCCCfg::TeamColor(D->Team, LocalTeam);
	const float Tm = W->GetTimeSeconds();
	const float K = D->bAttached ? 1.25f : 1.f;
	const FVector P = D->GetActorLocation() + FVector(0.f, 0.f, 6.f * FMath::Sin(Tm * 3.1f));
	const uint64 K0 = uint64(GetTypeHash(D)) << 8;
	// 胴 = 立てた結晶（ゆっくり回る）+ 傾いて回る輪 2 本（張り付いている間は速く・大きく）
	if (XGearCCFx2::Plain(W) && !XGearCCFx2::On(W, 4))
	{
		// 🔴 外しの回 12: 小さく平たい暗い胴（機械）+ それを囲む、チームの色の明るい輪 1 本。輪はいつもカメラの側へ 30° 傾く = 低い追いカメラからも開いた輪に見える。
		//   張り付いている間は輪が 0.5 秒ごとに締まる。カメラのすぐ前（撃ち出した瞬間・1.5 m）では描かない（黒い円盤が画面の上を覆った）。当たりの球（半径 70 cm）の内に収まる大きさ
		FVector CamD = P + FVector(1000.f, 0.f, 0.f);
		if (const APlayerController* PcD = W->GetFirstPlayerController()) { if (PcD->PlayerCameraManager) { CamD = PcD->PlayerCameraManager->GetCameraLocation(); } }
		const float Ag0 = FMath::Clamp(D->GetGameTimeSinceCreation() / 0.35f, 0.f, 1.f);   // 出る = 0.35 秒で膨らむ（撃ち出した瞬間は自機の真上 = 大きな円盤が画面の上を横切った）
		const float Kn = K * FMath::Clamp((float(FVector::Dist(CamD, P)) - 150.f) / 250.f, 0.f, 1.f) * (0.18f + 0.82f * (1.f - (1.f - Ag0) * (1.f - Ag0)));
		if (Kn > 0.05f)
		{
			X2Draw(K0 | 1, TEXT("X5Ell"), TEXT("HullLine_N"), FTransform(FRotator(0.f, Tm * 40.f, 0.f), P, FVector(0.122f, 0.144f, 0.115f) * Kn), FLinearColor(0.42f, 0.45f, 0.60f, 1.f), 1.f, 3.f, 1.f, 0.f);   // 上から光の当たる丸い胴（真っ黒の面は、空いた穴に見えた）
			const float Bd = D->bAttached ? FMath::Frac(Tm * 2.f) : 1.f, Rd = (0.58f - 0.10f * (1.f - Bd) * (1.f - Bd)) * Kn, Hr = 11.f * Kn;
			const FRotator Rr(-30.f, float((CamD - P).Rotation().Yaw), 0.f);
			X2Draw(K0 | 2, TEXT("Tube"), TEXT("ThreadFlat_N"), FTransform(Rr, P - Rr.RotateVector(FVector(0.f, 0.f, Hr * 0.5f)), FVector(Rd, Rd, Hr / 100.f)), FLinearColor(Tc.R, Tc.G, Tc.B, 1.f), 0.f, 0.f, 2.4f, 0.f);
		}
		XGearCCFx2::PlainNote(12);
		return;
	}
	if (XGearCCFx2::Gap(W) && !XGearCCFx2::On(W, 4))
	{
		// 🔴 技の抜けを埋める回 r2: 淡く透ける結晶は白い結晶の壁の前で溶けた（批評「淡い半透明の柱」）= 密な結晶の胴 + 周りを回る結晶 3 つ（羽の代わり）
		X2Draw(K0 | 1, TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Tm * 90.f, 0.f), P, FVector(1.25f * K, 1.6f * K, 1.6f * K)), FLinearColor(Tc.R * 0.6f, Tc.G * 0.6f, Tc.B * 0.6f, 1.f));   // r4: 淡い氷色で白い壁に溶けた（批評 r3）= 濃く
		const float Sp2 = D->bAttached ? 9.f : 5.f;
		for (int32 k = 0; k < 3; ++k)
		{
			const float An = Tm * Sp2 + float(k) * 2.094f;
			const FVector Cp = P + FVector(FMath::Cos(An) * 70.f * K, FMath::Sin(An) * 70.f * K, 8.f * FMath::Sin(Tm * 4.f + float(k)));
			X2Draw(K0 | (4 + k), TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(0.f, FMath::RadiansToDegrees(An), 0.f), Cp, FVector(0.46f, 0.62f, 0.62f) * K), FLinearColor(Tc.R, Tc.G, Tc.B, 1.f));   // r2 の下見: 細い針は写らなかった
		}
		return;
	}
	X2Draw(K0 | 1, TEXT("Crystal_2"), TEXT("CrystalS_N"), FTransform(FRotator(90.f, Tm * 90.f, 0.f), P, FVector(1.5f * K, 2.1f * K, 2.1f * K)), FLinearColor(Tc.R, Tc.G, Tc.B, 1.f));
	const float Sp = D->bAttached ? 300.f : 140.f;
	X2Draw(K0 | 2, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(28.f, Tm * Sp, 0.f), P, FVector(1.5f * K)), FLinearColor(Tc.R, Tc.G, Tc.B, 1.f), 6.f, 0.f, 1.f, 0.f);
	X2Draw(K0 | 3, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(-34.f, -Tm * Sp * 0.7f + 60.f, 0.f), P, FVector(1.1f * K)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 4.f, 0.f, 1.f, 0.f);
}

void AXGearCCCombatView::DrawX2Fields(const AXGearCCGameState* GS, int32 LocalTeam, const FVector& CamP, uint32 KindMask)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X2Fields);
	UWorld* W = GetWorld();
	if (!W || !GS) { return; }
	using namespace XGearCC;
	const float NowS = GS->Now(), Tw = W->GetTimeSeconds();
	const FRotator R0 = FRotator::ZeroRotator;
	for (const FXGearCCField& Fd : GS->Fields)
	{
		if (NowS >= Fd.EndTime) { continue; }
		if (((KindMask >> uint32(Fd.Kind)) & 1u) == 0) { continue; }   // 技の抜けを埋める回: 既定では道と天蓋だけ
		const uint32 Fk = XGearCCFieldKey(Fd);
		FX2Seen* Sn = X2FieldSeen.Find(Fk);
		if (!Sn)
		{
			if (X2FieldSeen.Num() > 256) { X2FieldSeen.Reset(); }
			FX2Seen N;
			N.T0 = Tw;
			N.FloorZ = float(Fd.Pos.Z) - 40.f;
			FCollisionObjectQueryParams Obj;
			Obj.AddObjectTypesToQuery(ECC_WorldStatic);
			FHitResult H;
			const FVector P0 = FVector(Fd.Pos);
			if (W->LineTraceSingleByObjectType(H, P0 + FVector(0.f, 0.f, 80.f), P0 - FVector(0.f, 0.f, 600.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCX2Floor), false))) { N.FloorZ = float(H.ImpactPoint.Z); }
			Sn = &X2FieldSeen.Add(Fk, N);
		}
		const float In = FMath::Clamp((Tw - Sn->T0) / 0.30f, 0.f, 1.f);
		const float InK = 1.f - FMath::Pow(1.f - In, 3.f);                                   // 現れる = 減速
		const float OutK = FMath::Clamp((Fd.EndTime - NowS) / 0.40f, 0.f, 1.f);              // 消える
		const float K = InK * OutK;
		const FLinearColor Tc0 = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);
		const FLinearColor Tc(Tc0.R, Tc0.G, Tc0.B, 1.f);
		const FVector Ct(Fd.Pos.X, Fd.Pos.Y, Sn->FloorZ + 5.f);
		const float Rs = Fd.R;   // m = 輪・筒の倍率（メッシュの半径 = 1 m）
		const uint64 K0 = uint64(Fk) << 8;
		switch (Fd.Kind)
		{
		case 1:
		{
			// 回復の区画（緑）: 床の輪（外へゆっくり流れる山形）+ 縁の低い光の幕
			const FLinearColor Gc(0.10f, 1.f, 0.32f, 1.f);
			X2Draw(K0 | 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.9f + 0.1f * InK))), Gc, 48.f, 0.25f, K, 0.55f);
			X2Draw(K0 | 2, TEXT("Tube"), TEXT("Curtain_N"), FTransform(R0, Ct, FVector(Rs, Rs, 1.6f * InK)), Gc, float(FMath::RoundToInt(6.2832f * Rs / 0.9f)), 0.20f, K, 1.f);
			X2Draw(K0 | 3, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.75f), 18.f, 0.30f, K, 0.6f);   // 区画の中 = 外へゆっくり流れる山形
			break;
		}
		case 2:
			// アンカー（置いた側の色）: 内へ引く山形が走る床の輪 + 低い幕
			X2Draw(K0 | 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.9f + 0.1f * InK))), Tc, 44.f, -0.9f, K, 1.f);
			X2Draw(K0 | 2, TEXT("Tube"), TEXT("Curtain_N"), FTransform(R0, Ct, FVector(Rs, Rs, 1.5f * InK)), Tc, float(FMath::RoundToInt(6.2832f * Rs / 1.8f)), -0.4f, K * 0.9f, 2.f);
			X2Draw(K0 | 3, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 22.f, -1.1f, K, 1.f);   // 区画の中 = 中心へ引く山形
			break;
		case 3:
		{
			// 天蓋 = 六角の目の半球（ディフェンダーの膜と同じ言葉）。カメラが中に居る間は面と線を薄く
			const bool bIn = FVector::DistSquared(CamP, Ct) < FMath::Square(double(Fd.R) * 100.0);
			if (UMaterialInstanceDynamic* Md = X2Draw(K0 | 1, TEXT("HexDome"), (Fd.Team == LocalTeam) ? TEXT("HexShield_A") : TEXT("HexShield_F"), FTransform(R0, Ct, FVector(Rs)), Tc))
			{
				Md->SetScalarParameterValue(TEXT("Open"), K);
				Md->SetScalarParameterValue(TEXT("OwnK"), bIn ? 0.22f : 0.85f);   // 中に居る間 = 線の網が画面の上半分に 2 秒掛かった → もっと薄く
				GapApplyCanopy(Md, FVector(Fd.Pos));   // 技の抜けを埋める回 G15: 手元の見せ弾が面で止まった点 = 波紋
			}
			if (KindMask == 0xFFFFFFFFu) { X2Draw(K0 | 2, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs)), Tc, 30.f, 0.f, K, 0.f); }   // 技の抜けを埋める回: 既定の天蓋 = 前の線の見えの上に波紋の層だけ（床の輪は前の線が描く）
			break;
		}
		case 4:
		{
			// サテライトレイの前触れ（規則の溜め 1.5 秒）: 床の輪 + 中心へ縮む輪 + 空から降りる細い柱（着弾が近いほど太く明るい）
			const float Kt = FMath::Clamp(1.f - (Fd.EndTime - NowS) / Skill::RayWindupSec, 0.f, 1.f);
			X2Draw(K0 | 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs)), Tc, 32.f, -1.6f, 0.65f + 0.35f * Kt, 1.f);
			X2Draw(K0 | 2, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(R0, Ct + FVector(0.f, 0.f, 3.f), FVector(Rs * (1.f - 0.80f * FMath::Frac(Tw * (0.8f + 1.4f * Kt))))), Tc, 24.f, 0.f, 0.45f + 0.55f * Kt, 0.f);
			X2Draw(K0 | 3, TEXT("Tube"), TEXT("Column_N"), FTransform(R0, Ct, FVector(0.30f + 0.50f * Kt, 0.30f + 0.50f * Kt, 60.f)), Tc, 10.f, -2.5f, 0.50f + 0.50f * Kt, 0.6f);
			X2Draw(K0 | 4, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.5f + 0.5f * Kt), 16.f, -1.8f, 1.f, 1.f);
			X2Draw(K0 | 5, TEXT("Tube"), TEXT("Curtain_N"), FTransform(R0, Ct, FVector(Rs, Rs, 0.6f + 1.4f * Kt)), Tc, float(FMath::RoundToInt(6.2832f * Rs / 0.8f)), -0.6f, 0.55f + 0.45f * Kt, 3.f);
			break;
		}
		case 5:
		{
			// 衝撃（ゲートインパクト 14 m）/ 妨害の波（ジャミングパルス 16 m = 紫）: 0.45 秒で広がる輪 + 輪に立つ幕
			const bool bPulse = FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f);
			const float K5 = FMath::Clamp(1.f - (Fd.EndTime - NowS) / 0.45f, 0.f, 1.f);
			const float Rr = Fd.R * (0.25f + 0.75f * (1.f - FMath::Square(1.f - K5)));
			const FLinearColor Cc = bPulse ? FLinearColor(0.72f, 0.52f, 1.f, 1.f) : Tc;
			X2Draw(K0 | 1, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rr)), Cc, 56.f, 2.0f, 1.f - 0.6f * K5, 0.6f);
			X2Draw(K0 | 2, TEXT("Tube"), TEXT("Curtain_N"), FTransform(R0, Ct, FVector(Rr, Rr, bPulse ? 0.9f : 2.6f * (1.f - 0.5f * K5))), Cc, float(FMath::RoundToInt(6.2832f * FMath::Max(Rr, 1.f) / (bPulse ? 1.0f : 2.2f))), 0.f, 1.f - K5, 0.f);
			break;
		}
		case 6:
		{
			// 追い風の道: 床に寝る帯（進む向きへ山形が流れる・両端の線）。効き始める前は薄く・遅く
			const bool bLive = NowS >= Fd.StartTime;
			const float Lr = Fd.Len * 100.f;
			X2Draw(K0 | 1, TEXT("Ribbon"), TEXT("Road_N"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct + FVector(0.f, 0.f, 2.f), FVector(Lr / 100.f, Fd.R * 2.f, 1.f)), Tc, Lr, bLive ? 1.4f : 0.3f, (bLive ? 1.f : 0.45f * (XGearCCFx2::Gap(W) ? FMath::Clamp((Tw - Sn->T0) / 0.25f, 0.f, 1.f) : 1.f)) * OutK * ((KindMask != 0xFFFFFFFFu) ? 1.6f : 1.f), 0.f);   // 技の抜けを埋める回 G3: 既定では濃く（明るい床で淡かった）   // G2: 効き始める前は描かれていく（光の頭 = XGearCCCombatView6.cpp）
			break;
		}
		default: break;
		}
	}
}

// ════ 第 3 段（場）: 場の出来事のメッシュの層（xgear.CCFxSet ≥ 6）════
void AXGearCCCombatView::X2Add(const TCHAR* MeshN, const TCHAR* MatN, const FVector& Pos, const FVector& S0, const FVector& S1, float Dur, const FLinearColor& Col, float P0, float P1, float P3, float Delay, float InK, float OutK)
{
	UWorld* W = GetWorld();
	if (!W || X2Timed.Num() >= 40) { return; }
	FX2Timed T;
	T.Key = (uint64(0x7E) << 56) | (X2TimedSeq++ << 4);
	T.Mesh = MeshN; T.Mat = MatN; T.Pos = Pos; T.S0 = S0; T.S1 = S1; T.T0 = W->GetTimeSeconds() + Delay; T.Dur = Dur; T.Col = Col; T.P0 = P0; T.P1 = P1; T.P3 = P3; T.InK = InK; T.OutK = OutK;
	if (FCString::Strcmp(MatN, TEXT("Curtain_N")) == 0) { T.P0 = float(FMath::Max(6, FMath::RoundToInt(6.2832f * float(FMath::Max(S0.X, S1.X)) / 1.6f))); }   // 幕 = 結晶の歯の列: 歯の数は周りの長さから（歯の幅 約 1.6 m）
	X2Timed.Add(T);
}

void AXGearCCCombatView::TickX2Field(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_X2Field);
	UWorld* W = GetWorld();
	TArray<XGearCCFx2::FFieldEv> Evs;
	XGearCCFx2::TakeFieldEvents(Evs);
	if (!W || !XGearCCFx2::On2(W, 2) || XGearCCFx2::Neg() || !X2Ready()) { X2Timed.Reset(); return; }
	const bool bFieldOn = XGearCCFx2::On2(W, 3);
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	const FLinearColor Amber(1.f, 0.74f, 0.36f, 1.f);
	auto V3 = [](float R, float H) { return FVector(R, R, H); };
	for (const XGearCCFx2::FFieldEv& Ev : Evs)
	{
		const FLinearColor Tc0 = XGearCCCfg::TeamColor(Ev.bAlly ? Lt : 1 - Lt, Lt);
		const FLinearColor Tc(Tc0.R, Tc0.G, Tc0.B, 1.f);
		const FVector P = Ev.Pos;
		const FString N = Ev.Name.ToString();
		const bool bSkEv = N.StartsWith(TEXT("Sk_"));
		if (!bSkEv && !bFieldOn) { continue; }
		++NX2Ev;
		if (bSkEv)
		{
			// 第 2 段: 技の出た瞬間のメッシュの層。範囲の在る技 = 範囲の端まで減速して広がる輪 + 端に立つ低い幕（読める = どこまで危ないか）
			const float Rm = Ev.R > 1.f ? Ev.R : 12.f;
			if (N == TEXT("Sk_Impact"))
			{
				X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(Rm * 0.55f), FVector(Rm), 0.90f, Tc, 36.f, 0.f, 0.f, 0.26f);
			}
			else if (N == TEXT("Sk_Pulse"))
			{
				X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(Rm * 0.6f), FVector(Rm), 0.80f, FLinearColor(0.72f, 0.52f, 1.f, 1.f), 36.f, 0.f, 0.f, 0.30f);
			}
			else if (N == TEXT("Sk_Dash"))
			{
				const FVector Pf = P - FVector(0.f, 0.f, 34.f);
				X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), Pf, FVector(1.2f), FVector(6.f), 0.36f, Tc, 18.f, 0.f, 0.f);
				X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), Pf, FVector(0.8f), FVector(3.6f), 0.36f, Tc, 12.f, 0.f, 0.f, 0.08f);
			}
			else if (N == TEXT("Sk_Fly_Up"))
			{
				X2Add(TEXT("Tube"), TEXT("Column_N"), P, V3(1.6f, 2.f), V3(0.6f, 16.f), 0.60f, Tc, 8.f, 3.5f, 0.f);
				X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P, FVector(1.5f), FVector(7.f), 0.50f, Tc, 24.f, 1.2f, 0.6f);
			}
			else if (N == TEXT("Sk_Fly_Land"))
			{
				X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P, FVector(2.f), FVector(9.f), 0.50f, Tc, 28.f, 1.2f, 0.6f);
				X2Add(TEXT("Tube"), TEXT("Curtain_N"), P, V3(2.f, 2.0f), V3(9.f, 0.3f), 0.50f, Tc, 16.f, 0.5f, 0.f);
			}
			else if (N == TEXT("Sk_Cloak"))
			{
				const FVector Pf = P - FVector(0.f, 0.f, 24.f);
				X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), Pf, FVector(5.f), FVector(1.2f), 0.45f, Tc, 18.f, 0.f, 0.f);
				X2Add(TEXT("Tube"), TEXT("Column_N"), Pf, V3(1.5f, 2.5f), V3(0.25f, 9.f), 0.45f, Tc, 6.f, 3.0f, 0.f);
			}
			continue;
		}
		// 柱 = Tube（半径 m・高さ m）/ 幕 = Tube（低い）/ 輪 = Ring・RingThin（半径 m）。現れる = 減速して広がる・消える = 細りながら薄れる
		// 🔴 第 3 段 r1・r2: 光の柱（筒）は止めたコマで「縞の板・箱」に見えた・広がる歯の幕はカメラを横切った → 立つ物は広げない。
		//    その場で生える細い刃の冠（Curtain_N・P3 = 1・半径は変えず高さだけ伸びる）+ 床を広がる細い帯（RingMid / RingThin）だけにする
		auto Crown = [&](const FVector& At, float Rm, float Hm, float Dur, const FLinearColor& C, float Delay) { X2Add(TEXT("Tube"), TEXT("Curtain_N"), At, V3(Rm, Hm * 0.12f), V3(Rm * 1.12f, Hm), Dur, C, 12.f, 0.5f, 1.f, Delay, 0.10f, 0.45f); };
		if (N == TEXT("Fd_Capture"))
		{
			Crown(P, 3.2f, 16.f, 1.4f, Tc, 0.10f);
			Crown(P, 5.5f, 7.f, 1.2f, Tc, 0.22f);
			X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(5.f), FVector(26.f), 1.1f, Tc, 40.f, 1.2f, 0.8f, 0.12f);
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(4.f), FVector(18.f), 1.0f, Tc, 28.f, 0.f, 0.f, 0.30f);
		}
		else if (N == TEXT("Fd_Lost"))
		{
			Crown(P, 4.0f, 5.f, 0.9f, Amber, 0.f);
			X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(22.f), FVector(9.f), 0.9f, Amber, 40.f, -1.2f, 0.8f);
		}
		else if (N == TEXT("Fd_CapTick")) { X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(3.f), FVector(9.f), 0.55f, Tc, 20.f, 0.f, 0.f); }
		else if (N == TEXT("Fd_Contest"))
		{
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(6.f), FVector(11.f), 0.35f, Amber, 24.f, 0.f, 0.f);
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 8.f), FVector(4.f), FVector(8.f), 0.35f, Amber, 18.f, 0.f, 0.f, 0.12f);
		}
		else if (N == TEXT("Fd_Score"))
		{
			Crown(P, 1.6f, 9.f, 0.8f, Tc, 0.f);
			X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(2.f), FVector(12.f), 0.7f, Tc, 24.f, 1.2f, 0.8f);
		}
		else if (N == TEXT("Fd_Lead"))
		{
			Crown(P, 2.4f, 14.f, 1.1f, Tc, 0.10f);
			Crown(P, 4.2f, 6.f, 1.0f, Tc, 0.20f);
			X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(4.f), FVector(20.f), 0.9f, Tc, 36.f, 1.2f, 0.8f, 0.10f);
		}
		else if (N == TEXT("Fd_Respawn"))
		{
			Crown(P, 2.0f, 5.f, 0.8f, Tc, 0.f);
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(1.f), FVector(5.f), 0.6f, Tc, 16.f, 0.f, 0.f);
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(0.6f), FVector(3.2f), 0.6f, Tc, 12.f, 0.f, 0.f, 0.14f);
		}
		else if (N == TEXT("Fd_End"))
		{
			Crown(P, 5.0f, 34.f, 2.2f, Tc, 0.16f);
			Crown(P, 8.5f, 16.f, 2.0f, Tc, 0.34f);
			Crown(P, 12.f, 7.f, 1.8f, Tc, 0.52f);
			X2Add(TEXT("RingMid"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(8.f), FVector(44.f), 1.8f, Tc, 48.f, 1.2f, 0.8f, 0.16f);
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P + FVector(0.f, 0.f, 6.f), FVector(6.f), FVector(32.f), 1.8f, Tc, 36.f, 0.f, 0.f, 0.46f);
		}
		else if (N == TEXT("Fd_Breath")) { X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(8.f), FVector(26.f), 1.8f, FLinearColor(Amber.R, Amber.G, Amber.B, 0.55f), 40.f, 0.f, 0.f, 0.f, 0.2f, 0.6f); }
		else if (N == TEXT("Fd_Zone") || N == TEXT("Fd_ZoneEnd") || N == TEXT("Fd_NearCap") || N == TEXT("Fd_NearScore") || N == TEXT("Fd_NearLead"))
		{
			X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(2.f), FVector(N == TEXT("Fd_ZoneEnd") ? 14.f : 8.f), 0.7f, Tc, 20.f, 0.f, 0.f);
			if (N == TEXT("Fd_NearLead") || N == TEXT("Fd_ZoneEnd")) { X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(1.5f), FVector(6.f), 0.6f, Tc, 16.f, 0.f, 0.f, 0.16f); }
		}
		else if (N == TEXT("Fd_ZoneLost") || N == TEXT("Fd_NearLost")) { X2Add(TEXT("RingThin"), TEXT("FloorRing_N"), P, FVector(8.f), FVector(3.f), 0.7f, Amber, 20.f, 0.f, 0.f); }
	}
	const float Now = W->GetTimeSeconds();
	for (int32 i = X2Timed.Num() - 1; i >= 0; --i)
	{
		const FX2Timed& T = X2Timed[i];
		const float K = (Now - T.T0) / FMath::Max(T.Dur, 0.01f);
		if (K >= 1.f) { X2Timed.RemoveAtSwap(i); continue; }
		if (K < 0.f) { continue; }
		const float E = 1.f - FMath::Pow(1.f - K, 3.f);                                       // 広がる = 減速
		const float Fade = FMath::Clamp(K / FMath::Max(T.InK, 0.01f), 0.f, 1.f) * FMath::Square(FMath::Clamp((1.f - K) / FMath::Max(T.OutK, 0.01f), 0.f, 1.f));
		X2Draw(T.Key, T.Mesh, T.Mat, FTransform(FRotator::ZeroRotator, T.Pos, FMath::Lerp(T.S0, T.S1, E)), T.Col, T.P0, T.P1, Fade, T.P3);
	}
}
