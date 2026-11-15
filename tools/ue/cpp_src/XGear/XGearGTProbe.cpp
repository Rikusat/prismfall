// XGearGTProbe.cpp — 🔴 L-C 段 C: ゲームスレッドの計測の口（説明は XGearGTProbe.h）
#include "XGearGTProbe.h"

#include "HAL/IConsoleManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"

int32 XGearGT::GOn = 0;
static FAutoConsoleVariableRef CVarXGearGTProbe(TEXT("xgear.GTProbe"), XGearGT::GOn,
	TEXT("L-C 段 C: ゲームスレッドの計測の口。0 = 切（既定・口は素通り）/ 1 = [PERFW] と同じ 30 秒の窓で [GTPROBE] を出す（誰の処理が 1 フレームに何 ms か）。"
	     "計測だけ = 見えと遊びは変えない。読む道具 = tools/xgear_gtprobe.py"));
static int32 GXGearGTRows = 40;
static FAutoConsoleVariableRef CVarXGearGTRows(TEXT("xgear.GTProbeRows"), GXGearGTRows, TEXT("[GTPROBE-ROW] に出す行の数（自分の中だけの時間の大きい順）"));

namespace
{
	struct FStat
	{
		FString Name;
		uint64 Incl = 0;
		uint64 Excl = 0;
		uint64 Calls = 0;
	};
	TArray<FStat>& Stats()
	{
		static TArray<FStat> S;
		return S;
	}
	XGearGT::FScope* GTop = nullptr;
	uint64 GTopLevel = 0;          // 入れ子でない口の時間の和（= 口の中の時間の合計）
	int32 GWindows = 0;
}

int32 XGearGT::Register(const TCHAR* Name)
{
	TArray<FStat>& S = Stats();
	for (int32 i = 0; i < S.Num(); ++i)
	{
		if (S[i].Name == Name) { return i; }
	}
	FStat N;
	N.Name = Name;
	return S.Add(MoveTemp(N));
}

void XGearGT::Begin(FScope& S)
{
	if (!IsInGameThread()) { S.Id = -1; return; }
	S.Parent = GTop;
	GTop = &S;
	S.T0 = FPlatformTime::Cycles64();
}

void XGearGT::End(FScope& S)
{
	const uint64 Dt = FPlatformTime::Cycles64() - S.T0;
	TArray<FStat>& A = Stats();
	if (A.IsValidIndex(S.Id))
	{
		FStat& St = A[S.Id];
		St.Incl += Dt;
		St.Excl += (Dt > S.Child) ? (Dt - S.Child) : 0;
		++St.Calls;
	}
	GTop = S.Parent;
	if (S.Parent) { S.Parent->Child += Dt; }
	else { GTopLevel += Dt; }
}

namespace
{
	struct FHitStat { int32 N = 0; int32 Pen = 0; };
	TMap<FString, FHitStat>& HitStats()
	{
		static TMap<FString, FHitStat> M;
		return M;
	}
}

void XGearGT::NoteHit(const TCHAR* Who, const FHitResult& Hit)
{
	if (!IsInGameThread()) { return; }
	const AActor* A = Hit.GetActor();
	FString K = FString(Who) + TEXT("→") + (A ? A->GetClass()->GetName() : FString(TEXT("(相手なし)")));
	if (const AStaticMeshActor* SMA = Cast<AStaticMeshActor>(A))
	{
		const UStaticMeshComponent* C = SMA->GetStaticMeshComponent();
		const UStaticMesh* SM = C ? C->GetStaticMesh() : nullptr;
		if (SM)
		{
			const UBodySetup* BS = SM->GetBodySetup();
			const bool bComplex = BS && BS->CollisionTraceFlag == CTF_UseComplexAsSimple;
			const int32 NSimple = BS ? (BS->AggGeom.BoxElems.Num() + BS->AggGeom.ConvexElems.Num() + BS->AggGeom.SphereElems.Num() + BS->AggGeom.SphylElems.Num()) : 0;
			K = FString(Who) + FString::Printf(TEXT("→形 %s（三角形 %d・当たり = %s・単純な形 %d 個）"), *SM->GetName(), SM->GetNumTriangles(0),
			                                   bComplex ? TEXT("三角形そのもの") : TEXT("単純な形"), NSimple);
		}
	}
	FHitStat& S = HitStats().FindOrAdd(K);
	++S.N;
	if (Hit.bStartPenetrating) { ++S.Pen; }
}

void XGearGT::FlushWindow(UWorld* W, double ElapsedSec, int32 Frames, double GameMs)
{
	TArray<FStat>& A = Stats();
	if (GOn == 0 || Frames <= 0)
	{
		for (FStat& St : A) { St.Incl = St.Excl = St.Calls = 0; }
		GTopLevel = 0;
		HitStats().Reset();
		return;
	}
	const double ToMs = FPlatformTime::GetSecondsPerCycle64() * 1000.0;
	const double InMs = double(GTopLevel) * ToMs / Frames;
	// 類ごとのアクタの数（窓の終わりの 1 回 = 文脈。上位 8 類）
	TMap<FName, int32> Cls;
	int32 NAct = 0;
	if (W)
	{
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			++NAct;
			Cls.FindOrAdd(It->GetClass()->GetFName())++;
		}
	}
	Cls.ValueSort([](int32 L, int32 R) { return L > R; });
	FString Ctx;
	int32 K = 0;
	for (const TPair<FName, int32>& P : Cls)
	{
		if (K++ >= 8) { break; }
		Ctx += FString::Printf(TEXT("%s%s %d"), Ctx.IsEmpty() ? TEXT("") : TEXT("・"), *P.Key.ToString(), P.Value);
	}
	++GWindows;
	UE_LOG(LogTemp, Warning, TEXT("[GTPROBE] t=%.0f frames=%d game_ms=%.3f in_ms=%.3f out_ms=%.3f scopes=%d actors=%d ｜ %s"),
	       ElapsedSec, Frames, GameMs, InMs, GameMs - InMs, A.Num(), NAct, *Ctx);
	TArray<int32> Order;
	for (int32 i = 0; i < A.Num(); ++i) { if (A[i].Calls > 0) { Order.Add(i); } }
	Order.Sort([&A](int32 L, int32 R) { return A[L].Excl > A[R].Excl; });
	const int32 NRow = FMath::Min(Order.Num(), FMath::Max(1, GXGearGTRows));
	double Shown = 0.0;
	for (int32 r = 0; r < NRow; ++r)
	{
		const FStat& St = A[Order[r]];
		const double Ex = double(St.Excl) * ToMs / Frames;
		Shown += Ex;
		UE_LOG(LogTemp, Warning, TEXT("[GTPROBE-ROW] t=%.0f name=%s excl_ms=%.4f incl_ms=%.4f calls=%.2f us_per_call=%.2f"),
		       ElapsedSec, *St.Name, Ex, double(St.Incl) * ToMs / Frames, double(St.Calls) / Frames,
		       St.Calls > 0 ? double(St.Excl) * ToMs * 1000.0 / double(St.Calls) : 0.0);
	}
	if (Order.Num() > NRow)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GTPROBE-ROW] t=%.0f name=(残り %d 口) excl_ms=%.4f incl_ms=0 calls=0 us_per_call=0"), ElapsedSec, Order.Num() - NRow, InMs - Shown);
	}
	// 移動の掃引が止められた相手（上位 10）
	{
		TMap<FString, FHitStat>& H = HitStats();
		H.ValueSort([](const FHitStat& L, const FHitStat& R) { return L.N > R.N; });
		int32 Tot = 0, TotPen = 0, Kk = 0;
		for (const TPair<FString, FHitStat>& P : H) { Tot += P.Value.N; TotPen += P.Value.Pen; }
		FString L;
		for (const TPair<FString, FHitStat>& P : H)
		{
			if (Kk++ >= 10) { break; }
			L += FString::Printf(TEXT("%s%s %.2f（めり込み %.2f）"), L.IsEmpty() ? TEXT("") : TEXT("・"), *P.Key, double(P.Value.N) / Frames, double(P.Value.Pen) / Frames);
		}
		if (Tot > 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[GTPROBE-HIT] t=%.0f 移動の掃引が止められた回数 / フレーム = %.2f（うち始まりでめり込み %.2f）｜ %s"), ElapsedSec, double(Tot) / Frames, double(TotPen) / Frames, *L);
		}
		H.Reset();
	}
	for (FStat& St : A) { St.Incl = St.Excl = St.Calls = 0; }
	GTopLevel = 0;
}
