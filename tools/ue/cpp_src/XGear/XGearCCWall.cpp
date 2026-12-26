// XGearCCWall — 結晶の壁（完成フェーズ 段 4 波 2）。設計と配る物 = XGearCCWall.h の頭。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCWall.h"
#include "XGearCCWallCrest.h"   // 新しい形の表（RI1 段 1d）
#include "XGearCCTestWall.h"   // 計器（RI1 段 1d）
#include "XGearCCFx2.h"   // 第 2 段の見えの口
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCSimStat.h"
#include "XGearCCExt.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "XGearCCCfg.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

using namespace XGearCC;

AXGearCCWall::AXGearCCWall()
{
	PrimaryActorTick.bCanEverTick = true;
	Tags.Add(TEXT("CCWall"));   // 飛行の床の読みが、壁の天面を床に数えない
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(false);   // 動かない（位置と向きは出すときに 1 回届く）
	SetNetUpdateFrequency(10.f);
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Crystal(TEXT("/Game/XGear/Materials/M_XGear_Crystal.M_XGear_Crystal"));
	const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f, HalfH = Skill::WallHeightM * 50.f;
	for (int32 i = 0; i < NodeN; ++i)
	{
		Hp8[i] = 255;
		NodeHP[i] = Skill::WallNodeHP;
		// 壁の長い向き = アクタの Y。厚さ = X
		const FVector Local(0.f, float(i - 2) * Skill::WallNodeWM * 100.f, HalfH);
		UBoxComponent* B = CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("Node%d"), i));
		B->SetupAttachment(Root);
		B->SetRelativeLocation(Local);
		B->SetBoxExtent(FVector(HalfT, HalfW, HalfH));
		B->SetCollisionObjectType(ECC_WorldStatic);
		B->SetCollisionResponseToAllChannels(ECR_Block);
		B->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 固まるまで当たりなし
		B->SetCanEverAffectNavigation(false);
		Boxes.Add(B);
		UStaticMeshComponent* S = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Slab%d"), i));
		S->SetupAttachment(Root);
		S->SetRelativeLocation(Local);
		if (Cube.Succeeded()) { S->SetStaticMesh(Cube.Object); }
		if (Crystal.Succeeded()) { S->SetMaterial(0, Crystal.Object); }
		S->SetRelativeScale3D(FVector(Skill::WallThickM * 0.9f, Skill::WallNodeWM * 0.96f, 0.02f));
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetVisibility(false);
		Slabs.Add(S);
	}
}

void AXGearCCWall::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCWall, SolidTime);
	DOREPLIFETIME(AXGearCCWall, EndTime);
	DOREPLIFETIME(AXGearCCWall, Mask);
	DOREPLIFETIME(AXGearCCWall, Hp8);
	DOREPLIFETIME(AXGearCCWall, Team);
	DOREPLIFETIME(AXGearCCWall, bWave);        // 🔴 docs/78 §5t: 進む壁（始点・向き・速さ・始めた時刻・止まった所 = 位置は時刻の関数）
	DOREPLIFETIME(AXGearCCWall, WaveOrigin);
	DOREPLIFETIME(AXGearCCWall, WaveYaw);
	DOREPLIFETIME(AXGearCCWall, WaveT0);
	DOREPLIFETIME(AXGearCCWall, WaveSpeedCm);
	DOREPLIFETIME(AXGearCCWall, WaveMaxCm);
	DOREPLIFETIME(AXGearCCWall, WaveStopCm);
}

// ════ 🔴 docs/78 §5t: 進む壁 ════
float AXGearCCWall::WaveDistAt(float T) const
{
	if (!bWave) { return 0.f; }
	const float Run = FMath::Max(0.f, T - WaveT0) * WaveSpeedCm;
	const float Lim = (WaveStopCm >= 0.f) ? WaveStopCm : WaveMaxCm;
	return FMath::Clamp(Run, 0.f, Lim);
}

FVector2D AXGearCCWall::WaveDir2() const
{
	const float Yr = FMath::DegreesToRadians(WaveYaw);
	return FVector2D(FMath::Cos(Yr), FMath::Sin(Yr));
}

float AXGearCCWall::WaveHalfSpanCm() const
{
	int32 I0 = -1, I1 = -1;
	for (int32 i = 0; i < NodeN; ++i) { if (Mask & (1 << i)) { if (I0 < 0) { I0 = i; } I1 = i; } }
	if (I0 < 0) { return 0.f; }
	const float A = FMath::Abs(float(I0 - 2)), B = FMath::Abs(float(I1 - 2));
	return (FMath::Max(A, B) + 0.5f) * Skill::WallNodeWM * 100.f;   // 生きている端の節の外の縁まで（中心から）
}

int32 AXGearCCWall::LatRuns(uint8 InMask, float OutC[3], float OutH[3])
{
	constexpr float Wn = Skill::WallNodeWM * 100.f;
	int32 N = 0;
	for (int32 i = 0; i < NodeN && N < 3; ++i)
	{
		if ((InMask & (1 << i)) == 0) { continue; }
		int32 j = i;
		while (j + 1 < NodeN && (InMask & (1 << (j + 1))) != 0) { ++j; }
		OutC[N] = (0.5f * float(i + j) - 2.f) * Wn;
		OutH[N] = 0.5f * float(j - i + 1) * Wn;
		++N;
		i = j;
	}
	return N;
}

AXGearCCWall::FHullW AXGearCCWall::HullOf(const FVector2D& RelCm, const FVector2D& WallDir, float HullYawRad, float HalfLenCm, float HalfWidCm)
{
	FHullW H;
	const FVector2D Side(-WallDir.Y, WallDir.X), F(FMath::Cos(HullYawRad), FMath::Sin(HullYawRad));
	H.A = float(FVector2D::DotProduct(RelCm, WallDir));
	H.L = float(FVector2D::DotProduct(RelCm, Side));
	H.Fa = float(FVector2D::DotProduct(F, WallDir));
	H.Fl = float(FVector2D::DotProduct(F, Side));
	H.Hl = HalfLenCm;
	H.Hw = HalfWidCm;
	return H;
}

float AXGearCCWall::BoxOver(const FHullW& H, float Cr, float Hr, float HalfTCm, float PadCm, FVector2D& OutN)
{
	// 船体の右の向き = (−Fl, Fa)（壁の枠は右手系: X = 進む向き・Y = 横）
	const float Ra = -H.Fl, Rl = H.Fa, Ht = HalfTCm + PadCm, Hs = Hr + PadCm, Dl = H.L - Cr;
	float Best = Ht + FMath::Abs(H.Fa) * H.Hl + FMath::Abs(Ra) * H.Hw - FMath::Abs(H.A);
	if (Best <= 0.f) { return 0.f; }
	OutN = FVector2D((H.A >= 0.f) ? 1.f : -1.f, 0.f);   // 🔴 監査 β §5t 破-A: 前の機体は前へ・後ろの機体は後ろへ（真ん中の面で決める）
	const float O1 = Hs + FMath::Abs(H.Fl) * H.Hl + FMath::Abs(Rl) * H.Hw - FMath::Abs(Dl);
	if (O1 <= 0.f) { return 0.f; }
	if (O1 < Best) { Best = O1; OutN = FVector2D(0.f, (Dl >= 0.f) ? 1.f : -1.f); }
	const float P2 = H.A * H.Fa + Dl * H.Fl, O2 = H.Hl + Ht * FMath::Abs(H.Fa) + Hs * FMath::Abs(H.Fl) - FMath::Abs(P2);
	if (O2 <= 0.f) { return 0.f; }
	if (O2 < Best - 0.01f) { Best = O2; const float S2 = (P2 >= 0.f) ? 1.f : -1.f; OutN = FVector2D(H.Fa * S2, H.Fl * S2); }
	const float P3 = H.A * Ra + Dl * Rl, O3 = H.Hw + Ht * FMath::Abs(Ra) + Hs * FMath::Abs(Rl) - FMath::Abs(P3);
	if (O3 <= 0.f) { return 0.f; }
	if (O3 < Best - 0.01f) { Best = O3; const float S3 = (P3 >= 0.f) ? 1.f : -1.f; OutN = FVector2D(Ra * S3, Rl * S3); }
	return Best;
}

float AXGearCCWall::RunsOver(uint8 InMask, const FHullW& H, float HalfTCm, float PadCm)
{
	float C[3], Hr[3], Best = 0.f;
	const int32 N = LatRuns(InMask, C, Hr);
	for (int32 r = 0; r < N; ++r) { FVector2D Nn(0.f, 0.f); Best = FMath::Max(Best, BoxOver(H, C[r], Hr[r], HalfTCm, PadCm, Nn)); }
	return Best;
}

float AXGearCCWall::LatOverCm(uint8 InMask, float LatCm, float ExtCm)
{
	float C[3], H[3], Best = -1.0e6f;
	const int32 N = LatRuns(InMask, C, H);
	for (int32 r = 0; r < N; ++r) { Best = FMath::Max(Best, H[r] + ExtCm - FMath::Abs(LatCm - C[r])); }
	return Best;
}

// ════ 🔴 RI1 段 1d（xgear.CC5t のビット 128）: 新しい形 ════
int32 AXGearCCWall::CrestRuns(uint8 InMask, float ZCm, float OutC[RunMax], float OutH[RunMax])
{
	namespace Cr = XGearCCWallCrest;
	if (ZCm <= Cr::MinCm) { return LatRuns(InMask, OutC, OutH); }   // いちばん低い端より下 = 前の形と同じ並び（地上の機体はいつもここ）
	if (ZCm >= Cr::MaxCm) { return 0; }
	constexpr float Wn = Skill::WallNodeWM * 100.f;
	int32 N = 0;
	float A = 0.f, B = 0.f;
	bool bOpen = false;
	for (int32 k = 0; k + 1 < Cr::CrestN; ++k)
	{
		const float Y0 = Cr::CrestY[k], Y1 = Cr::CrestY[k + 1], Z0 = Cr::CrestZ[k], Z1 = Cr::CrestZ[k + 1];
		const int32 Nd = FMath::Clamp(FMath::FloorToInt((0.5f * (Y0 + Y1) + 2.5f * Wn) / Wn), 0, NodeN - 1);   // 節の境は表の谷に在る = 区間は 1 つの節の中
		const bool bHas = (InMask & (1 << Nd)) != 0 && (Z0 >= ZCm || Z1 >= ZCm);
		float Sa = Y0, Sb = Y1;
		if (bHas && Z0 < ZCm) { Sa = Y0 + (Y1 - Y0) * (ZCm - Z0) / (Z1 - Z0); }
		if (bHas && Z1 < ZCm) { Sb = Y0 + (Y1 - Y0) * (ZCm - Z0) / (Z1 - Z0); }
		if (bOpen && (!bHas || Sa > B + 0.5f))
		{
			OutC[N] = 0.5f * (A + B); OutH[N] = 0.5f * (B - A);
			bOpen = false;
			if (++N >= RunMax) { return N; }
		}
		if (bHas) { if (!bOpen) { A = Sa; bOpen = true; } B = Sb; }
	}
	if (bOpen) { OutC[N] = 0.5f * (A + B); OutH[N] = 0.5f * (B - A); ++N; }
	return N;
}

float AXGearCCWall::CrestAtCm(float LatCm)
{
	namespace Cr = XGearCCWallCrest;
	for (int32 k = 0; k + 1 < Cr::CrestN; ++k)
	{
		if (LatCm >= Cr::CrestY[k] && LatCm <= Cr::CrestY[k + 1]) { return FMath::Lerp(Cr::CrestZ[k], Cr::CrestZ[k + 1], (LatCm - Cr::CrestY[k]) / (Cr::CrestY[k + 1] - Cr::CrestY[k])); }
	}
	return 0.f;
}

float AXGearCCWall::NodeTopCm(int32 i, bool bCrest)
{
	namespace Cr = XGearCCWallCrest;
	if (!bCrest) { return Skill::WallHeightM * 100.f; }
	const float Y0 = (float(i - 2) - 0.5f) * Skill::WallNodeWM * 100.f - 0.5f, Y1 = Y0 + Skill::WallNodeWM * 100.f + 1.f;
	float Z = 0.f;
	for (int32 k = 0; k < Cr::CrestN; ++k) { if (Cr::CrestY[k] >= Y0 && Cr::CrestY[k] <= Y1) { Z = FMath::Max(Z, Cr::CrestZ[k]); } }
	return Z;
}

float AXGearCCWall::OverAt(uint8 InMask, const FHullW& H, float HullBottomCm, float HalfTCm, float PadCm) const
{
	if (!IsCrest()) { return RunsOver(InMask, H, HalfTCm, PadCm); }
	float C[RunMax], Hr[RunMax], Best = 0.f;
	const int32 N = CrestRuns(InMask, HullBottomCm, C, Hr);
	for (int32 r = 0; r < N; ++r) { FVector2D Nn(0.f, 0.f); Best = FMath::Max(Best, BoxOver(H, C[r], Hr[r], HalfTCm, PadCm, Nn)); }
	return Best;
}

// 当たりの箱 24 個（止まった時に 1 回・両側で同じ表から）。進む間は当たりが無い = 作らない
void AXGearCCWall::BuildCrestBoxes()
{
	for (const XGearCCWallCrest::FBox& Bx : XGearCCWallCrest::Box)
	{
		UBoxComponent* B = NewObject<UBoxComponent>(this);
		B->SetupAttachment(GetRootComponent());
		B->SetRelativeLocationAndRotation(FVector(0.f, Bx.Y, Bx.Z), FQuat(FVector(1.f, 0.f, 0.f), FMath::DegreesToRadians(Bx.Roll)));   // 傾き = 横 → 上（FRotator の Roll は逆向き）
		B->SetBoxExtent(FVector(Skill::WallThickM * 50.f, Bx.Hy, Bx.Hz), false);
		B->SetCollisionObjectType(ECC_WorldStatic);
		B->SetCollisionResponseToAllChannels(ECR_Block);
		B->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 固まるまで当たりなし
		B->SetCanEverAffectNavigation(false);
		B->RegisterComponent();
		CrestBoxes.Add(B);
	}
	for (int32& S : SolidState) { S = -1; }   // 当たりの入り切りを、新しい箱へ当て直す
}

const UBoxComponent* AXGearCCWall::DebugBox(int32 i) const
{
	if (IsCrest())
	{
		const UBoxComponent* Best = nullptr;
		float A = 0.f;
		for (int32 k = 0; k < CrestBoxes.Num() && k < XGearCCWallCrest::BoxN; ++k)
		{
			const XGearCCWallCrest::FBox& Bx = XGearCCWallCrest::Box[k];
			if (Bx.Node == i && Bx.Hy * Bx.Hz > A) { A = Bx.Hy * Bx.Hz; Best = CrestBoxes[k].Get(); }
		}
		if (Best) { return Best; }
	}
	return Boxes.IsValidIndex(i) ? Boxes[i].Get() : nullptr;
}

bool AXGearCCWall::WaveFloorOK(UWorld* W, const FVector& Center, float RefZ, float& OutZ, float StepMaxCm)
{
	if (!W) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWaveFloor), false);
	FHitResult H;
	if (!W->LineTraceSingleByObjectType(H, FVector(Center.X, Center.Y, RefZ + 600.f), FVector(Center.X, Center.Y, RefZ - 1500.f), Obj, Q)) { return false; }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }   // 🔴 動く物の上には出ない（前の決まり docs/89 §13.4-16）
	if (H.GetActor() && H.GetActor()->IsA<AXGearCCWall>()) { return false; }                               // 壁の天面
	if (XGearCCExt::BridgeBlocksWall(H.ImpactPoint, Skill::WallHeightM * 100.f)) { return false; }          // 🔴 橋が倒れてくる先には出ない（前の決まり）
	const float StepCm = (StepMaxCm >= 0.f) ? StepMaxCm : XGearCCCfg::AltP(TEXT("WaveStepM"), Alt::WaveStepM) * 100.f;
	if (FMath::Abs(float(H.ImpactPoint.Z) - RefZ) > StepCm) { return false; }   // 段差（中州の縁・落とし口）
	OutZ = float(H.ImpactPoint.Z);
	return true;
}

// 🔴 形 A f3（サーバーが途中で「床が無い」で止めると、クライアントの自機は知るまで押され続け、戻しが 6.9 m）:
//    出した時に道のりを 20 cm ごとに走査し、真ん中の節が進めなくなる所（床が無い・段差・動く物・橋の倒れる先・世界の物）までを進める距離にする
float AXGearCCWall::ScanWavePath(UWorld* W, const FVector& Origin, float Yaw, float MaxCm, FString& OutWhy, FString& OutWhat)
{
	OutWhy = TEXT("一定の距離");
	OutWhat.Reset();
	if (!W) { return MaxCm; }
	const float Yr = FMath::DegreesToRadians(Yaw);
	const FVector2D Dir(FMath::Cos(Yr), FMath::Sin(Yr));
	const float HalfT = Skill::WallThickM * 50.f;
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWaveScan), false);
	const FQuat Qr(FRotator(0.f, Yaw, 0.f));
	float Z = float(Origin.Z), Prev = 0.f;
	constexpr float Step = 20.f;
	for (float D = Step; D <= MaxCm + 0.1f; D += Step)
	{
		const float Dd = FMath::Min(D, MaxCm);
		const FVector C(Origin.X + Dir.X * Dd, Origin.Y + Dir.Y * Dd, Z);
		float Zn = Z;
		if (!WaveFloorOK(W, C, Z, Zn)) { OutWhy = TEXT("真ん中の床が無い・段差・動く物の上"); return Prev; }
		FHitResult Hs;
		const FVector A(Origin.X + Dir.X * Prev, Origin.Y + Dir.Y * Prev, Z + 250.f), B(C.X, C.Y, Zn + 250.f);
		if (W->SweepSingleByObjectType(Hs, A, B, Qr, Obj, FCollisionShape::MakeBox(FVector(HalfT, Skill::WallNodeWM * 50.f - 15.f, 200.f)), Q))
		{
			OutWhy = TEXT("進む先に世界の物");
			OutWhat = Hs.GetActor() ? Hs.GetActor()->GetName() : FString(TEXT("—"));
			if (const UStaticMeshComponent* Sm = Cast<UStaticMeshComponent>(Hs.GetComponent())) { if (Sm->GetStaticMesh()) { OutWhat += TEXT("/") + Sm->GetStaticMesh()->GetName(); } }
			return Prev + (Dd - Prev) * FMath::Clamp(Hs.Time, 0.f, 1.f);
		}
		Z = Zn;
		Prev = Dd;
	}
	return MaxCm;
}

void AXGearCCWall::ServerInitWave(int32 InTeam, const FVector& Origin, float Yaw, float T0, float SpeedCm, float MaxCm)
{
	if (!HasAuthority()) { return; }
	Team = int8(InTeam);
	const AXGearCCGameState* GSi = AXGearCCGameState::Get(GetWorld());
	bWave = (GSi && (GSi->Rule5t & 128) != 0) ? 3 : 1;   // 🔴 RI1 段 1d: 新しい形（xgear.CC5t のビット 128）= 出す時に決めて配る
	if (bWave == 3 && !XGearCCFx2::DefAssetsOk(TEXT("進む壁")))
	{
		// 🔴 C-436（RI1 段 2）: 新しい形の資産が無い = 見えは前の板になる → 当たりも前の形にそろえる（見た目 = 判定）
		bWave = 1;
		static bool bCrestMissLogged = false;
		if (!bCrestMissLogged) { bCrestMissLogged = true; UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 壁の新しい形を選ばなかった（xgear.CC5t のビット 128 は入・資産が欠けている）= 前の形で出す（見えと当たりがそろう）")); }
	}
	WaveOrigin = Origin;
	WaveYaw = Yaw;
	WaveT0 = T0;
	WaveSpeedCm = SpeedCm;
	WaveMaxCm = ScanWavePath(GetWorld(), Origin, Yaw, MaxCm, WaveGeoWhy, WaveGeoWhat);   // 🔴 形 A f3: 地形で決まる止まりは出した時に決めて配る = クライアントも同じ所で止まる
	WaveStopCm = -1.f;
	WaveFloorZ = float(Origin.Z);
	bWaveZInit = true;
	WaveLastCm = 0.f;
	SolidTime = 1.0e9f;   // 止まるまで固まらない（当たり無し）
	EndTime = 2.0e9f;
	Mask = 31;
	ForceNetUpdate();
}

void AXGearCCWall::ServerStopWave(float Now, float AtCm, const TCHAR* Why)
{
	if (!HasAuthority() || !bWave || WaveStopCm >= 0.f) { return; }
	WaveStopCm = FMath::Clamp(AtCm, 0.f, WaveMaxCm);
	WaveStopWhy = Why;
	const float Settle = XGearCCCfg::AltP(TEXT("WaveSettleSec"), Alt::WaveSettleSec);
	const float Life = XGearCCCfg::AltP(TEXT("WallLifeSec"), Skill::WallLifeSec);
	SolidTime = Now + Settle;
	EndTime = SolidTime + Life;
	const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	const float GE = GS ? GS->Elapsed() : 0.f;
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 進む壁が止まった（%s%s%s・進んだ %.1f m / %.1f m・押した 味方 %d・敵 %d・外の節が落ちた %d〔%s〕・残りの節 %d・固まる t=%.2f・崩れる t=%.2f）"), GE, Why,
	       WaveHitWhat.IsEmpty() ? TEXT("") : TEXT(" = "), *WaveHitWhat, WaveStopCm / 100.f, WaveMaxCm / 100.f,
	       WavePushedAlly, WavePushedFoe, WaveSideDrops, WaveSideWhat.IsEmpty() ? TEXT("—") : *WaveSideWhat, FMath::CountBits(uint64(Mask)), GE + Settle, GE + Settle + Life);
	ForceNetUpdate();
}

// 🔴 RI1 段 5a: 補修キット（割れた節は数えない・戻さない）
bool AXGearCCWall::KitSum(float Now, float& OutHp, float& OutMax) const
{
	if (EndTime - Now < Rdm::KitMinLeftSec || Mask == 0) { return false; }
	for (int32 i = 0; i < NodeN; ++i)
	{
		if ((Mask & (1 << i)) == 0) { continue; }
		OutHp += FMath::Max(NodeHP[i], 0.f);
		OutMax += Skill::WallNodeHP;
	}
	return true;
}

float AXGearCCWall::ServerKitRepair(float AddSec, float MaxExtSec, float& OutAdded)
{
	OutAdded = 0.f;
	if (!HasAuthority()) { return 0.f; }
	float Got = 0.f;
	for (int32 i = 0; i < NodeN; ++i)
	{
		if ((Mask & (1 << i)) == 0) { continue; }
		Got += FMath::Max(Skill::WallNodeHP - NodeHP[i], 0.f);
		NodeHP[i] = Skill::WallNodeHP;
		Hp8[i] = 255;
	}
	const bool bMoving = bWave != 0 && WaveStopCm < 0.f;   // 進んでいる壁 = 終わりの時刻はまだ決まっていない（止まった時に置き直される）= 延ばさない・枠も減らさない
	if (!bMoving)
	{
		OutAdded = FMath::Clamp(MaxExtSec - KitExtSec, 0.f, AddSec);
		EndTime += OutAdded;
		KitExtSec += OutAdded;
	}
	ForceNetUpdate();
	return Got;
}

void AXGearCCWall::ServerSetLife(float LifeSec)
{
	if (!HasAuthority()) { return; }
	EndTime = SolidTime + FMath::Max(LifeSec, 0.f);
}

void AXGearCCWall::ServerInit(int32 InTeam, float InSolidTime, float InEndTime, uint8 InMask)
{
	if (!HasAuthority()) { return; }
	Team = int8(InTeam);
	SolidTime = InSolidTime;
	EndTime = InEndTime;
	Mask = InMask & 31;
}

FVector AXGearCCWall::NodeOffsetCm(int32 i, float YawDeg)
{
	const float Yr = FMath::DegreesToRadians(YawDeg);
	const FVector Right(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);   // アクタの Y
	return Right * (float(i - 2) * Skill::WallNodeWM * 100.f);
}

bool AXGearCCWall::FindPlace(UWorld* W, const AXGearCCPawn* P, float AimYawDeg, float AimPitchDeg, bool bVertical, FVector& OutCenter, float& OutYawDeg, uint8& OutMask)
{
	OutMask = 0;
	if (!W || !P) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWallPlace), false);
	const FVector Here = P->GetActorLocation();
	const FVector Eye = Here + FVector(0.f, 0.f, 30.f);
	const FVector Dir = FRotator(AimPitchDeg, AimYawDeg, 0.f).Vector();
	FVector Aim = Eye + Dir * (Skill::WallRangeMaxM * 100.f);
	FHitResult H;
	{
		// 🔴 照準が機体に乗っていたら、その機体の所（足元の床は下で引く）= 敵の機体の向こうへ飛ばない
		FCollisionObjectQueryParams ObjA;
		ObjA.AddObjectTypesToQuery(ECC_WorldStatic);
		ObjA.AddObjectTypesToQuery(ECC_Pawn);
		FCollisionQueryParams Qa(SCENE_QUERY_STAT(XGearCCWallAim), false, P);
		if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 6000.f, ObjA, Qa)) { Aim = H.ImpactPoint; }
	}
	FVector2D D2(Dir.X, Dir.Y);
	if (!D2.Normalize()) { const FVector F = P->GetActorForwardVector(); D2 = FVector2D(F.X, F.Y).GetSafeNormal(); }
	const float Dist = FMath::Clamp(float(FVector2D(Aim.X - Here.X, Aim.Y - Here.Y).Size()), Skill::WallRangeMinM * 100.f, Skill::WallRangeMaxM * 100.f);
	const FVector2D XY = FVector2D(Here.X, Here.Y) + D2 * Dist;
	// 中心の床
	if (!W->LineTraceSingleByObjectType(H, FVector(XY.X, XY.Y, Here.Z + 600.f), FVector(XY.X, XY.Y, Here.Z - 1500.f), Obj, Q)) { return false; }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }   // 🔴 動く物の上には置けない（docs/89 §13.4-16）
	if (XGearCCExt::BridgeBlocksWall(H.ImpactPoint, Skill::WallHeightM * 100.f)) { return false; }   // 🔴 橋が倒れてくる先には置けない（docs/89 §13.4-16）
	OutCenter = H.ImpactPoint;
	OutYawDeg = FMath::RadiansToDegrees(FMath::Atan2(D2.Y, D2.X)) + (bVertical ? 90.f : 0.f);
	// 節ごとの床（無い節・段の違う節・動く物の上の節は生えない）
	for (int32 i = 0; i < NodeN; ++i)
	{
		const FVector C = OutCenter + NodeOffsetCm(i, OutYawDeg);
		FHitResult Hn;
		if (!W->LineTraceSingleByObjectType(Hn, C + FVector(0.f, 0.f, 400.f), C - FVector(0.f, 0.f, 400.f), Obj, Q)) { continue; }
		if (FMath::Abs(Hn.ImpactPoint.Z - OutCenter.Z) > 150.f) { continue; }
		if (Hn.GetComponent() && Hn.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }
		if (XGearCCExt::BridgeBlocksWall(Hn.ImpactPoint, Skill::WallHeightM * 100.f)) { continue; }   // 橋が倒れてくる先の節は生えない
		OutMask |= uint8(1 << i);
	}
	return OutMask != 0;
}

float AXGearCCWall::DamageNode(const UPrimitiveComponent* Comp, float Amount, int32 FromTeam, bool& bOutBroke)
{
	bOutBroke = false;
	if (!HasAuthority() || Amount <= 0.f || FromTeam == Team) { return 0.f; }   // 味方の弾は止まるが削らない
	int32 CrestNode = -1;   // 新しい形: 当たった箱 → 節
	for (int32 k = 0; k < CrestBoxes.Num() && k < XGearCCWallCrest::BoxN; ++k) { if (CrestBoxes[k] == Comp) { CrestNode = XGearCCWallCrest::Box[k].Node; break; } }
	for (int32 i = 0; i < NodeN; ++i)
	{
		if ((Boxes[i] != Comp && CrestNode != i) || (Mask & (1 << i)) == 0) { continue; }
		const float Dealt = FMath::Min(Amount, NodeHP[i]);
		NodeHP[i] -= Dealt;
		Hp8[i] = uint8(FMath::Clamp(FMath::RoundToInt(NodeHP[i] / Skill::WallNodeHP * 255.f), 0, 255));
		if (NodeHP[i] <= 0.f)
		{
			Mask &= ~uint8(1 << i);
			bOutBroke = true;
			const AXGearCCGameState* Gb = AXGearCCGameState::Get(GetWorld());
			if (Gb && (Gb->Rule5t & 64) == 0) { ForceNetUpdate(); }   // 🔴 RI1 段 1d: 割れた事をすぐ配る（前 = 配る間隔の 0.1 秒まで、手元の機体は割れた所で止まったまま）
		}
		return Dealt;
	}
	return 0.f;
}

int32 AXGearCCWall::ThruN[2][3] = { { 0, 0, 0 }, { 0, 0, 0 } };
int32 AXGearCCWall::ThruOverN[2] = { 0, 0 };

void AXGearCCWall::ThruCount()
{
#if !UE_BUILD_SHIPPING
	const FTransform T = GetActorTransform();
	constexpr float Wn = Skill::WallNodeWM * 100.f;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		const FVector L = T.InverseTransformPosition(P->GetActorLocation());
		const bool bIn = !P->bDead && P->Move && FMath::Abs(L.X) < 500.f && FMath::Abs(L.Y) < 1000.f && L.Z > -150.f && L.Z < Skill::WallHeightM * 100.f;
		FVector2D* Pr = ThruLast.Find(P);
		if (!bIn) { if (Pr) { ThruLast.Remove(P); } continue; }
		const FVector2D Nw(L.X, L.Y);
		if (Pr && (Pr->X < 0.f) != (Nw.X < 0.f) && FVector2D::Distance(*Pr, Nw) < 150.f)
		{
			const float K = float(Pr->X / (Pr->X - Nw.X));
			const float Lat = float(FMath::Lerp(Pr->Y, Nw.Y, double(K)));
			const int32 i = FMath::FloorToInt((Lat + 2.5f * Wn) / Wn);
			const bool bNode = i >= 0 && i < NodeN;
			const int32 Kind = (bNode && (Mask & (1 << i)) != 0) ? 2 : ((bNode && Hp8[i] == 0) ? 0 : 1);
			const int32 Hb = P->IsPlayerControlled() ? 0 : 1;
			const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
			if (IsCrest() && Kind == 2 && float(L.Z) - P->Move->HalfHeightCm >= CrestAtCm(Lat) - 2.f)   // 生きている節の上だけ（端の外・割れた節は頂 0 = 前は「上を越えた」に数えていた）
			{
				++ThruOverN[Hb];   // 箱の底が頂より上 = 上を越えた
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 壁の上を越えた: %s（%s・役 %d）= 横 %+.2f m・節 %d・箱の底 %.2f m・頂 %.2f m（ここまで 人 %d / bot %d）"), GS ? GS->Elapsed() : 0.f, *P->GetName(), Hb == 0 ? TEXT("人") : TEXT("bot"), P->RoleIdx, Lat / 100.f, i,
				       (float(L.Z) - P->Move->HalfHeightCm) / 100.f, CrestAtCm(Lat) / 100.f, ThruOverN[0], ThruOverN[1]);
				ThruLast.Add(P, Nw);
				continue;
			}
			++ThruN[Hb][Kind];
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 壁の面をまたいだ: %s（%s・役 %d）= %s・横 %+.2f m・節 %d・高さ %.1f m（ここまで 割れた所 人 %d / bot %d・端の外か無い節 %d / %d・生きている節 %d / %d）"), GS ? GS->Elapsed() : 0.f, *P->GetName(),
			       Hb == 0 ? TEXT("人") : TEXT("bot"), P->RoleIdx, Kind == 0 ? TEXT("割れた節の所") : (Kind == 1 ? TEXT("端の外か無い節の所") : TEXT("🔴 生きている節")), Lat / 100.f, i, L.Z / 100.f,
			       ThruN[0][0], ThruN[1][0], ThruN[0][1], ThruN[1][1], ThruN[0][2], ThruN[1][2]);
		}
		ThruLast.Add(P, Nw);
	}
#endif
}

void AXGearCCWall::Tick(float DeltaSeconds)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_Wall_Tick);
	Super::Tick(DeltaSeconds);
	UWorld* W = GetWorld();
	if (!W) { return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const float Now = GS ? GS->Now() : W->GetTimeSeconds();
	// クライアントの自機は、サーバーより先を踏んでいる分だけ早く固める（当たりが出る刻みを両側で揃える）
	float Lead = 0.f;
	if (W->GetNetMode() == NM_Client)
	{
		if (const APlayerController* PC = W->GetFirstPlayerController())
		{
			const AXGearCCPawn* Me = Cast<AXGearCCPawn>(PC->GetPawn());
			if (Me) { Lead = Me->NetLeadSec(); }
		}
	}
	if (bWave)
	{
		// 🔴 docs/78 §5t: 進む壁の位置 = 時刻の関数（両側で同じ式）。床の高さは中心の真下を引く（坂に沿う）
		if (!bWaveZInit) { bWaveZInit = true; WaveFloorZ = float(WaveOrigin.Z); }   // クライアント: 配られた始点の高さから床を追う
		const FVector2D Dir = WaveDir2();
		const float Dist = WaveDistAt(Now);
		const FVector Ctr(WaveOrigin.X + Dir.X * Dist, WaveOrigin.Y + Dir.Y * Dist, WaveFloorZ);
		float Zf = WaveFloorZ;
		if (WaveFloorOK(W, Ctr, WaveFloorZ, Zf, Alt::WaveStepM * 100.f)) { WaveFloorZ = Zf; }   // 🔴 監査 β §5t 破-4: 両側で回る = 表の値（押す高さの門 WaveZCm へ入る = 運動は cvar を読まない）
		SetActorLocationAndRotation(FVector(Ctr.X, Ctr.Y, WaveFloorZ), FRotator(0.f, WaveYaw, 0.f));
		if (HasAuthority() && WaveStopCm < 0.f)
		{
			// ---- 止まる決め（サーバーだけ）----
			const float Dt = FMath::Max(DeltaSeconds, 1e-3f);
			const float HalfT = Skill::WallThickM * 50.f;
			const float TopCm = XGearCCCfg::AltP(TEXT("WaveTopM"), Alt::WaveTopM) * 100.f;
			const TCHAR* Why = nullptr;
			float StopAt = Dist;
			const AXGearCCPawn* Ow = WaveOwner.Get();
			if (!Ow || Ow->bDead) { Why = TEXT("置いた機体が倒れた"); }
			// 節ごとの床（床が無い・段の違う・動く物の上の節は落とす = 狭い道では外の節が落ちる）
			for (int32 i = 0; i < NodeN && !Why; ++i)
			{
				if ((Mask & (1 << i)) == 0) { continue; }
				const FVector Nc = FVector(Ctr.X, Ctr.Y, WaveFloorZ) + NodeOffsetCm(i, WaveYaw);
				float Zn = 0.f;
				if (i != 2 && !WaveFloorOK(W, Nc, WaveFloorZ, Zn)) { Mask &= ~uint8(1 << i); }   // 🔴 形 A f3: 真ん中の節は出した時に道のりを走査済み（WaveMaxCm）= ここでは止めない
			}
			const float Span = WaveHalfSpanCm();
			// 進む先の世界の物 = 生きている節ごとに、節の箱を進む分だけ掃く（床から 0.5 m 上 〜 4.5 m）。
			//   真ん中の節が当たった = 壁がそこで止まる / 外の節が当たった = その節だけ落ちる（狭い道の柵・柱の脇 = 道の幅で外の節が無くなる）
			if (!Why && Dist > WaveLastCm + 0.5f)
			{
				FCollisionObjectQueryParams Obj;
				Obj.AddObjectTypesToQuery(ECC_WorldStatic);
				FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWaveSweep), false, this);
				const FQuat Qr(FRotator(0.f, WaveYaw, 0.f));
				for (int32 i = 0; i < NodeN && !Why; ++i)
				{
					if ((Mask & (1 << i)) == 0) { continue; }
					const FVector Off = NodeOffsetCm(i, WaveYaw);
					const float Zc = IsCrest() ? 0.5f * NodeTopCm(i, true) : 250.f, Hz = IsCrest() ? Zc - 50.f : 200.f;   // 🔴 RI1 段 1d: 新しい形 = 節の頂の 0.5 m 下まで（前の形 = 床から 0.5 〜 4.5 m）
					const FVector A = FVector(WaveOrigin.X + Dir.X * WaveLastCm, WaveOrigin.Y + Dir.Y * WaveLastCm, WaveFloorZ + Zc) + Off;
					const FVector B = FVector(Ctr.X, Ctr.Y, WaveFloorZ + Zc) + Off;
					FHitResult Hs;
					if (!W->SweepSingleByObjectType(Hs, A, B, Qr, Obj, FCollisionShape::MakeBox(FVector(HalfT, Skill::WallNodeWM * 50.f - 15.f, Hz)), Q)) { continue; }
					// 当たった物の名指し（アクタ / メッシュ # タグ @ 床からの高さ m）
					FString What = Hs.GetActor() ? Hs.GetActor()->GetName() : FString(TEXT("—"));
					if (const UStaticMeshComponent* Sm = Cast<UStaticMeshComponent>(Hs.GetComponent())) { if (Sm->GetStaticMesh()) { What += TEXT("/") + Sm->GetStaticMesh()->GetName(); } }
					if (Hs.GetActor() && Hs.GetActor()->Tags.Num() > 0) { What += TEXT("#") + Hs.GetActor()->Tags[0].ToString(); }
					What += FString::Printf(TEXT("@%+.1fm%s"), (float(Hs.ImpactPoint.Z) - WaveFloorZ) / 100.f, Hs.bStartPenetrating ? TEXT("・始めから重なり") : TEXT(""));
					if (i == 2)
					{
						// 🔴 形 A f3: 地形は出した時に走査済み = ここで止めるのは後から出た壁だけ（サーバーだけが決める止まり）
						if (Hs.GetActor() && Hs.GetActor()->IsA<AXGearCCWall>())
						{
							Why = TEXT("進む先に世界の物");
							WaveHitWhat = What;
							StopAt = WaveLastCm + float((B - A).Size()) * FMath::Clamp(Hs.Time, 0.f, 1.f);
						}
					}
					else { Mask &= ~uint8(1 << i); ++WaveSideDrops; if (WaveSideWhat.IsEmpty()) { WaveSideWhat = What; } }
				}
			}
			// 押している機体: 押せない（中に残る）・押す先に床が無い（落とさない）= 止まる
			const float StuckCm = FMath::Max(XGearCCCfg::AltP(TEXT("WaveStuckM"), Alt::WaveStuckM) * 100.f, 2.f * WaveSpeedCm * Dt);
			const float DropCm = XGearCCCfg::AltP(TEXT("WaveDropM"), Alt::WaveDropM) * 100.f;
			const FVector2D Pp(-Dir.Y, Dir.X);
			const bool bRunsT = GS && (GS->Rule5t & 64) == 0;
			for (TActorIterator<AXGearCCPawn> It(W); It && !Why; ++It)
			{
				AXGearCCPawn* P = *It;
				if (P->bDead || !P->Move) { continue; }
				const FVector L = P->GetActorLocation();
				const FVector2D Rel(L.X - Ctr.X, L.Y - Ctr.Y);
				const float Along = float(FVector2D::DotProduct(Rel, Dir)), Lat = float(FVector2D::DotProduct(Rel, Pp));
				const float R = P->Move->PushRCm;
				if (FMath::Abs(Lat) > Span + R || float(L.Z) < WaveFloorZ - 150.f || float(L.Z) > WaveFloorZ + TopCm || Along < 0.f) { continue; }   // 横の外・高く飛んでいる・後ろ側（後ろは止めない）
				const float Over = (HalfT + P->Move->WaveExtentCm(Dir)) - Along;   // 🔴 形 A f8: 押す位置と同じ = 当たりの箱の張り出し
				// 🔴 監査 β §5t 破-1: その機体を押した刻みの時計での壁の位置で読む（遠くの持ち主の機体は溜めの分だけ時計が実の時刻とずれる = 最大 4 刻み）
				const float TP = (P->Move->ClkStep > 0 && P->Move->FixedDt > 0.f) ? float(double(P->Move->ClkStep) * double(P->Move->FixedDt)) : Now;
				const float DistP = FMath::Clamp(WaveSpeedCm * (TP - WaveT0), 0.f, WaveMaxCm);
				const float OverP = Over - (Dist - DistP);
				// 🔴 RI1 段 1d: 節の前に居る機体だけを「押している・押せない」と数える（前 = 左右対称の半幅 = 無い節の前の機体でも壁が止まった）。
				//    押し出しと同じ計算（船体の向きつきの箱 × 節の並び）で、その機体の刻みの時計での壁の位置から読む = 角の外を斜めに通る機体を「押せない」と読まない
				bool bTouch = true;
				if (bRunsT)
				{
					const FHullW Hw = HullOf(Rel + Dir * double(Dist - DistP), Dir, FMath::DegreesToRadians(float(P->GetActorRotation().Yaw)), P->Move->HalfLenCm, P->Move->HalfWidCm);
					const float Zb = float(L.Z) - P->Move->HalfHeightCm - WaveFloorZ;   // 箱の底（壁の床から）= 新しい形の低い所の上に居る飛ぶ機体を数えない
					if (OverAt(Mask, Hw, Zb, HalfT, 30.f) <= 0.f) { WaveStuckT.Remove(P); continue; }   // 節から 30 cm より離れている
					bTouch = OverAt(Mask, Hw, Zb, HalfT, 0.f) > 1.f;
				}
				if (OverP <= -30.f) { WaveStuckT.Remove(P); continue; }   // まだ届いていない
				if (!WavePushedSet.Contains(P)) { WavePushedSet.Add(P); if (P->Team == Team) { ++WavePushedAlly; } else { ++WavePushedFoe; } }
				float& St = WaveStuckT.FindOrAdd(P);
				St = (OverP > StuckCm && bTouch) ? (St + Dt) : 0.f;
				if (St >= 0.10f) { Why = TEXT("押せない（壁・縁・相手の拠点にはさまる）"); StopAt = FMath::Max(0.f, Dist - Over); break; }
				// 押す先の床（機体の前 1 m）
				FCollisionObjectQueryParams Obj;
				Obj.AddObjectTypesToQuery(ECC_WorldStatic);
				FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWaveDrop), false, P);
				const float Fz = P->Move->FloorZCm;
				FHitResult Hd;
				if (!W->LineTraceSingleByObjectType(Hd, FVector(L.X + Dir.X * (R + 100.f), L.Y + Dir.Y * (R + 100.f), Fz + 300.f), FVector(L.X + Dir.X * (R + 100.f), L.Y + Dir.Y * (R + 100.f), Fz - DropCm), Obj, Q))
				{
					Why = TEXT("押す先に床が無い（落とさない）"); StopAt = Dist; break;
				}
			}
			if (!Why && Dist >= WaveMaxCm - 0.5f) { Why = *WaveGeoWhy; StopAt = WaveMaxCm; WaveHitWhat = WaveGeoWhat; }   // 一定の距離 か 出した時に走査した地形の止まり
			if (!Why && Now - WaveT0 > 8.f) { Why = TEXT("時間（守り）"); }
			if (Why) { ServerStopWave(Now, StopAt, Why); }
			WaveLastCm = Dist;
		}
	}
	const float GrowFrom = SolidTime - Skill::WallGrowSec;
	if (HasAuthority())
	{
		if (!bMaskDecided && Now >= GrowFrom)
		{
			// 生え始め: 機体と重なる節は生えない（決めて配る = 固まる前に届く）
			bMaskDecided = true;
			const FTransform T = GetActorTransform();
			const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f;
			const bool bRunsM = bWave && GS && (GS->Rule5t & 64) == 0;
			const uint8 Mask0 = Mask;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (It->bDead || !It->Move) { continue; }
				const FVector L = T.InverseTransformPosition(It->GetActorLocation());
				if (L.Z < -100.f || L.Z > Skill::WallHeightM * 100.f + 100.f) { continue; }
				const float R = It->Move->PushRCm;
				if (bRunsM)
				{
					// 🔴 RI1 段 1d: 箱が本当に食い込んでいる節だけ落とす（前 = 丸の半径 = 前の面に触れて押されているだけの機体の所の節まで落ちて、止まった壁に穴が空いた）。浅い重なりは押し出しが解く
					//    壁の位置 = その機体の刻みの時計での所（押し出しが当てた位置と同じ = 時計のずれ 4 刻み・47 cm を食い込みと読まない）
					const FVector2D Dw = WaveDir2();
					const FVector Lw = It->GetActorLocation();
					const float TPm = (It->Move->ClkStep > 0 && It->Move->FixedDt > 0.f) ? float(double(It->Move->ClkStep) * double(It->Move->FixedDt)) : Now;
					const float Dp = WaveDistAt(TPm);
					const FHullW Hw = HullOf(FVector2D(Lw.X - (WaveOrigin.X + Dw.X * Dp), Lw.Y - (WaveOrigin.Y + Dw.Y * Dp)), Dw, FMath::DegreesToRadians(float(It->GetActorRotation().Yaw)), It->Move->HalfLenCm, It->Move->HalfWidCm);
					for (int32 i = 0; i < NodeN; ++i)
					{
						FVector2D Nn(0.f, 0.f);
						const float Ov = IsCrest() ? OverAt(uint8(1 << i), Hw, float(Lw.Z) - It->Move->HalfHeightCm - WaveFloorZ, HalfT, 0.f) : BoxOver(Hw, float(i - 2) * Skill::WallNodeWM * 100.f, HalfW, HalfT, 0.f, Nn);
						if (Ov > 30.f) { Mask &= ~uint8(1 << i); }
					}
					continue;
				}
				for (int32 i = 0; i < NodeN; ++i)
				{
					const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f;
					if (FMath::Abs(L.X) < HalfT + R && FMath::Abs(L.Y - Yi) < HalfW + R) { Mask &= ~uint8(1 << i); }
				}
			}
			if (bWave && Mask != Mask0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 固まる前に、機体と重なる節が落ちた（残りの節 %d → %d）"), GS ? GS->Elapsed() : 0.f, FMath::CountBits(uint64(Mask0)), FMath::CountBits(uint64(Mask))); }
		}
		if (Now >= EndTime || (bMaskDecided && Mask == 0))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁が崩れた（%s）"), GS ? GS->Elapsed() : 0.f, (Now >= EndTime) ? TEXT("時間") : TEXT("節が全部割れた"));
			Destroy();
			return;
		}
	}
	if (IsCrest() && WaveStopCm >= 0.f && CrestBoxes.Num() == 0) { BuildCrestBoxes(); }   // 🔴 RI1 段 1d: 新しい形の当たりの箱（固まる 0.25 秒前・両側で）
	// 🔴 崩れる時刻も、手元の先行分で合わせる（消える知らせを待つと、壁に押し付けていた自機が遅れの分だけ止まったままになる = 形 A で戻し 37.8 cm）
	const bool bSolid = (Now + Lead) >= SolidTime && (Now + Lead) < EndTime;
	if (HasAuthority() && bWave && bSolid) { ThruCount(); }   // 計器（RI1 段 1d）
#if !UE_BUILD_SHIPPING
	if (HasAuthority() && bWave && bSolid && !bBreakTested && XGearCCTestWall::BreakTest() != 0 && Now >= SolidTime + XGearCCTestWall::BreakDelay())
	{
		bBreakTested = true;   // 計器（xgear.CCWallBreakTest = 節のビット）: 固まって 0.5 秒後（32 を足すごとに + 1 秒）に、弾で割れたのと同じ道（DamageNode）で割る
		for (int32 i = 0; i < NodeN; ++i) { bool bB = false; if (XGearCCTestWall::BreakTest() & (1 << i)) { DamageNode(Boxes[i], 1.0e6f, 1 - int32(Team), bB); } }
	}
#endif
	const float GrowK = bWave ? 1.f : FMath::Clamp((Now - GrowFrom) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);   // 🔴 §5t: 進む壁は初めから立っている
	const bool bView = W->GetNetMode() != NM_DedicatedServer;
	if (bView && !bMatInit)
	{
		// 見え: 半透明の発光（CC の見えの器の材）。M_XGear_Crystal は緑がかった石に写った（枚 s4_script6）
		bMatInit = true;
		if (UMaterialInterface* Bm = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive")))
		{
			for (UStaticMeshComponent* S : Slabs)
			{
				if (UMaterialInstanceDynamic* M = S->CreateAndSetMaterialInstanceDynamicFromMaterial(0, Bm))
				{
					M->SetScalarParameterValue(TEXT("EmissiveMul"), 2.4f);
					M->SetScalarParameterValue(TEXT("OpacityMul"), 0.32f);   // 面は薄く（縁の線 = 見えの器が描く）
				Mids.Add(M);
					M->SetScalarParameterValue(TEXT("NearFade"), XGearCCCfg::FxLook() >= 2 ? 1.f : 0.f);   // 🔴 段 6 c: 壁の内・すぐ前に居ても画面が白く霞まない（カメラの 0.8〜4 m で薄れる）
				}
			}
		}
	}
	if (bView)
	{
		// 素材の回: 切り子の結晶の板へ替える / 前の見えへ戻す（xgear.CCFxSet を試合の途中で替えても付いてくる）
		const int32 WantX2 = XGearCCFx2::DefMesh(W) ? 1 : 0;
		const bool bAlly = int32(Team) == XGearCCCfg::LocalTeam(W);
		const bool bCrest = IsCrest();   // 🔴 RI1 段 1d: 新しい形
		const bool bV5 = bCrest && (XGearCCFx2::RiVfx() & 8) != 0;   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 8・輪郭と当たりは同じ = 網 X5Wall は同じ頂の表から作る）
		const int32 AllyNow = (bAlly ? 1 : 0) + (XGearCCFx2::WallThin() ? 2 : 0) + (bCrest ? 4 : 0) + (bV5 ? 8 : 0);   // 🔴 RI1 段 1c: 白い筋の口が替わった時も材を置き直す（+2）/ 段 1d: 形（+4 = クライアントでは bWave が後から届く事がある）
		if (WantX2 != X2Look || (X2Look == 1 && AllyNow != X2Ally))
		{
			bool bOk = false;
			if (WantX2 == 1)
			{
				UMaterialInterface* Mt = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT("/Game/XGear/VFX2/M_X2_CrystalWall_A.M_X2_CrystalWall_A") : TEXT("/Game/XGear/VFX2/M_X2_CrystalWall_F.M_X2_CrystalWall_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
				if (XGearCCFx2::WallThin())   // 細い筋の材（無ければ今の材のまま）
				{
					if (UMaterialInterface* M2 = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT("/Game/XGear/VFX2/M_X2_CrystalWall2_A.M_X2_CrystalWall2_A") : TEXT("/Game/XGear/VFX2/M_X2_CrystalWall2_F.M_X2_CrystalWall2_F"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { Mt = M2; }
				}
				if (bCrest) { Mt = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT("/Game/XGear/VFX2/M_X2_CrystalWall3_A.M_X2_CrystalWall3_A") : TEXT("/Game/XGear/VFX2/M_X2_CrystalWall3_F.M_X2_CrystalWall3_F"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
				bool bNow5 = bV5;
				if (bNow5)
				{
					UMaterialInterface* M5 = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT("/Game/XGear/VFX2/M_X2_X5Wall_A.M_X2_X5Wall_A") : TEXT("/Game/XGear/VFX2/M_X2_X5Wall_F.M_X2_X5Wall_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
					if (M5) { Mt = M5; } else { bNow5 = false; if (!bX2Warned) { bX2Warned = true; UE_LOG(LogTemp, Error, TEXT("[CC-X5] 🔴 壁の新しい材が無い（M_X2_X5Wall）= 今までの見えで出す・content の工程 33 を回す")); } }
				}
				UStaticMesh* Ms[NodeN] = { nullptr, nullptr, nullptr, nullptr, nullptr };
				bOk = Mt != nullptr;
				for (int32 i = 0; i < NodeN; ++i)
				{
					const FString Pn = bNow5 ? FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_X5Wall_%d.SM_X2_X5Wall_%d"), i, i) : bCrest ? FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_WallN_%d.SM_X2_WallN_%d"), i, i) : FString::Printf(TEXT("/Game/XGear/VFX2/SM_X2_Wall_%d.SM_X2_Wall_%d"), i, i);
					Ms[i] = LoadObject<UStaticMesh>(nullptr, *Pn, nullptr, LOAD_NoWarn | LOAD_Quiet);
					bOk = bOk && Ms[i] != nullptr;
				}
				if (bOk)
				{
					if (!CubeMesh && Slabs.Num() > 0 && Slabs[0]) { CubeMesh = Slabs[0]->GetStaticMesh(); }
					X2Mids.Reset();
					for (int32 i = 0; i < NodeN; ++i)
					{
						Slabs[i]->SetStaticMesh(Ms[i]);
						X2Mids.Add(Slabs[i]->CreateAndSetMaterialInstanceDynamicFromMaterial(0, Mt));
						Slabs[i]->SetRelativeScale3D(FVector(1.f, 1.f, 1.f));
						if (Slabs[i]->bSortTriangles != bNow5) { Slabs[i]->bSortTriangles = bNow5; Slabs[i]->MarkRenderStateDirty(); }   // 半透明の立体 = 三角を遠い順に
						Slabs[i]->SetRelativeLocation(FVector(0.f, float(i - 2) * Skill::WallNodeWM * 100.f, 0.f));   // 節の板の原点 = 節の中心・床の高さ
					}
				}
				else if (!bX2Warned) { bX2Warned = true; UE_LOG(LogTemp, Error, TEXT("[CC-FX2] 🔴 切り子の壁の資産が無い（%s）= 前の見えで出す・content の工程 30 を回す"), bCrest ? TEXT("SM_X2_WallN_0〜4・M_X2_CrystalWall3 = 新しい形") : TEXT("SM_X2_Wall_0〜4・M_X2_CrystalWall")); }
			}
			if (!bOk && X2Look == 1)
			{
				for (int32 i = 0; i < NodeN; ++i)
				{
					if (CubeMesh) { Slabs[i]->SetStaticMesh(CubeMesh); }
					Slabs[i]->SetMaterial(0, Mids.IsValidIndex(i) ? Mids[i].Get() : nullptr);
				}
				X2Mids.Reset();
			}
			X2Look = bOk ? 1 : 0;
			X2Ally = AllyNow;
			X2HitSerial = MAX_uint32;
			X2PhSeen = -1;
			EdgeSeen = -1;
		}
		if (X2Look == 1)
		{
			// 進む間 = 0（薄く・光の帯が流れる）/ 止まってから固まるまで = 1 / 固まった = 2。固まった瞬間に継ぎ目が白く閃く（0.35 秒）
			const int32 Ph = (!bWave || bSolid) ? 2 : ((WaveStopCm >= 0.f) ? 1 : 0);
			if (X2PhSeen >= 0 && X2PhSeen != 2 && Ph == 2) { X2Flash = 1.f; }
			X2PhSeen = Ph;
			if (SeenAt < 0.0) { SeenAt = W->GetTimeSeconds(); }
			X2Flash = FMath::Max(0.f, X2Flash - DeltaSeconds / 0.35f);
			const float PhX = (Ph == 1) ? 1.f + FMath::Clamp(1.f - (SolidTime - Now - Lead) / FMath::Max(XGearCCCfg::AltP(TEXT("WaveSettleSec"), Alt::WaveSettleSec), 0.05f), 0.f, 1.f) : float(Ph);
			PhXSeen = PhX;
			FLinearColor H[4];
			const uint32 Ser = XGearCCFx2::ShieldHits(this, H);
			static const TCHAR* Hn[4] = { TEXT("Hit0"), TEXT("Hit1"), TEXT("Hit2"), TEXT("Hit3") };
			for (UMaterialInstanceDynamic* M : X2Mids)
			{
				if (!M) { continue; }
				M->SetScalarParameterValue(TEXT("Phase"), (X2Ally & 8) != 0 ? PhX : float(Ph));   // 🔴 磨き込みの材 = 止まってから固まるまで 1 → 2 を連続で（面ごとに時刻がずれて固まる）
				M->SetScalarParameterValue(TEXT("Grow"), (X2Ally & 8) != 0 && bWave ? FMath::Clamp(float(W->GetTimeSeconds() - SeenAt) / 0.14f, 0.f, 1.f) : GrowK);   // 🔴 磨き込みの材 = 手元で見えた時から 0.14 秒で、輪郭の中を面が床から灯る（輪郭は最初から全高 = 当たりと同じ）
				M->SetScalarParameterValue(TEXT("Flash"), X2Flash * X2Flash);
				if (Ser != X2HitSerial) { for (int32 k = 0; k < 4; ++k) { M->SetVectorParameterValue(Hn[k], H[k]); } }
			}
			X2HitSerial = Ser;
			if (bCrest && EdgeSeen != int32(Mask))
			{
				// 🔴 RI1 段 1d: 節の左右の端 = 隣が在る 0 / 割れた・落ちた 1（割れた面の光）/ 壁の自然な端 0.35
				const uint8 Fresh = (EdgeSeen >= 0) ? uint8(EdgeSeen & ~int32(Mask)) : uint8(0);   // 今 無くなった節 = 隣の割れ口が熱い（0.4 秒で冷める）
				EdgeSeen = int32(Mask);
				const float TmNow = float(W->GetTimeSeconds());
				for (int32 i = 0; i < NodeN && i < X2Mids.Num(); ++i)
				{
					if (!X2Mids[i]) { continue; }
					if (i > 0 && (Fresh & (1 << (i - 1))) != 0) { EdgeHot[i].R = TmNow; }
					if (i < NodeN - 1 && (Fresh & (1 << (i + 1))) != 0) { EdgeHot[i].G = TmNow; }
					X2Mids[i]->SetVectorParameterValue(TEXT("EdgeT"), EdgeHot[i]);
					X2Mids[i]->SetScalarParameterValue(TEXT("EdgeL"), i == 0 ? ((X2Ally & 8) != 0 ? 0.50f : 0.35f) : ((Mask & (1 << (i - 1))) ? 0.f : 1.f));
					X2Mids[i]->SetScalarParameterValue(TEXT("EdgeR"), i == NodeN - 1 ? ((X2Ally & 8) != 0 ? 0.50f : 0.35f) : ((Mask & (1 << (i + 1))) ? 0.f : 1.f));
				}
			}
		}
	}
	if (bView && bWave)
	{
		// 🔴 §5t の見え（仮 = 磨きは Fable）: 進む間は薄く明るい波・固まったら前の壁の濃さ
		const int32 Ph = bSolid ? 2 : ((WaveStopCm >= 0.f) ? 1 : 0);
		if (Ph != WaveLookPh)
		{
			WaveLookPh = Ph;
			// P1 VFX 第 2 段: 進む壁の面を薄く・暗く（相手の画面で、迫る壁が画面じゅうを白く霞ませた = 向こうの機体が読めない）。縁の線はそのまま
			const bool bS2 = XGearCCFx2::On(GetWorld(), 2);
			// r1: 薄くしすぎて相手の壁の本体が写らなかった → 少し戻す
			for (UMaterialInstanceDynamic* M : Mids) { if (M) { M->SetScalarParameterValue(TEXT("OpacityMul"), Ph == 2 ? (bS2 ? 0.15f : 0.32f) : (bS2 ? 0.08f : 0.20f)); M->SetScalarParameterValue(TEXT("EmissiveMul"), Ph == 2 ? (bS2 ? 1.7f : 2.4f) : (bS2 ? 1.7f : 3.6f)); } }
		}
	}
	for (int32 i = 0; i < NodeN; ++i)
	{
		const bool bAlive = (Mask & (1 << i)) != 0;
		const int32 Want = (bAlive && bSolid) ? 1 : 0;
		if (SolidState[i] != Want)
		{
			SolidState[i] = Want;
			const ECollisionEnabled::Type Ce = Want ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
			if (IsCrest()) { for (int32 k = 0; k < CrestBoxes.Num() && k < XGearCCWallCrest::BoxN; ++k) { if (XGearCCWallCrest::Box[k].Node == i && CrestBoxes[k]) { CrestBoxes[k]->SetCollisionEnabled(Ce); } } }   // 🔴 RI1 段 1d: 新しい形（前の 5 つの箱は入れない）
			else { Boxes[i]->SetCollisionEnabled(Ce); }
		}
		if (bView)
		{
			// 見え: 前触れの間 = 床の薄い板（線）/ 生える 0.6 秒 = 下から伸びる / 割れた節は消す
			bool bShow = bAlive;
			if (X2Look == 1 && (X2Ally & 8) != 0)   // 🔴 RI1 VFX の磨き込み: 割れの絵が出るコマまで描き続ける（見えだけ・当たりは上で消えている）
			{
				if ((ViewGone & (1 << i)) != 0) { bShow = false; }
				else if (bAlive) { ShownN[i] = 3; }
				else if (ShownN[i] > 0) { --ShownN[i]; bShow = true; }
			}
			Slabs[i]->SetVisibility(bShow);
			if (X2Look != 1)
			{
			const float Hk = FMath::Max(0.02f, GrowK);
			Slabs[i]->SetRelativeScale3D(FVector(Skill::WallThickM * 0.9f, Skill::WallNodeWM * 0.96f, Skill::WallHeightM * Hk));
			Slabs[i]->SetRelativeLocation(FVector(0.f, float(i - 2) * Skill::WallNodeWM * 100.f, Skill::WallHeightM * 50.f * Hk));
			}
		}
	}
}

// 見えだけ: 割れの絵へ替わった節の板を、同じコマで隠す（呼ぶのは手元の見る側だけ）
void AXGearCCWall::ViewTook(int32 Node)
{
	if (Node < 0 || Node >= NodeN) { return; }
	ViewGone |= uint8(1 << Node);
	if (Slabs.IsValidIndex(Node) && Slabs[Node]) { Slabs[Node]->SetVisibility(false); }
}
