// XGearCCTestWall — 結晶の壁の当たりの計器（台本 62・63）。作りの説明 = XGearCCTestWall.h の頭。
#include "XGearCCTestWall.h"
#include "XGearCCBoard.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCRules.h"
#include "XGearCCTuning.h"
#include "XGearCCWall.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "StaticMeshResources.h"   // 見えの網の頂点を読む（ProfileRow）

using namespace XGearCC;

#if UE_BUILD_SHIPPING

bool XGearCCTestWall::PushOffSolid() { return false; }
int32 XGearCCTestWall::BreakTest() { return 0; }
float XGearCCTestWall::BreakDelay() { return 0.5f; }
void XGearCCTestWall::ScanRow(const TCHAR*, AXGearCCPawn*, const AXGearCCWall*, float, float) {}
void XGearCCTestWall::ProfileRow(const TCHAR*, const AXGearCCWall*) {}
void XGearCCTestWall::ClientDrive(AXGearCCPawn*, float) {}
bool UXGearCCRules::TickTestWall() { return false; }

#else

static int32 GXGearCCWallPushOff = 0;
static FAutoConsoleVariableRef CVarXGearCCWallPushOff(TEXT("xgear.CCWallPushOff"), GXGearCCWallPushOff,
	TEXT("CC RI1 段 1d の切り分けの口（計器）: 1 = 固まった後の進む壁を、運動の押し出しから外す（当たりの箱だけになる）。既定 0 = 今の振る舞い"), ECVF_Cheat);
bool XGearCCTestWall::PushOffSolid() { return GXGearCCWallPushOff != 0; }
static int32 GXGearCCWallBreakTest = 0;
static FAutoConsoleVariableRef CVarXGearCCWallBreakTest(TEXT("xgear.CCWallBreakTest"), GXGearCCWallBreakTest,
	TEXT("CC RI1 段 1d の計器: 節のビット（例 4 = 真ん中・3 = 左の 2 枚）= 進む壁が固まって 0.5 秒後に、その節を弾で割れたのと同じ道で割る。32 を足すごとに 1 秒遅く割る（100 = 真ん中を 3.5 秒後 = 確認部屋で割れる前の壁も見る）。既定 0 = 何もしない"), ECVF_Cheat);
int32 XGearCCTestWall::BreakTest() { return GXGearCCWallBreakTest & 31; }
float XGearCCTestWall::BreakDelay() { return 0.5f + float(FMath::Clamp(GXGearCCWallBreakTest, 0, 255) >> 5); }

namespace
{
	constexpr float ScanHalfCm = 1200.f, ScanStepCm = 2.f;

	FString SpanText(const TArray<FVector2f>& S)
	{
		if (S.Num() == 0) { return TEXT("なし"); }
		FString T;
		for (const FVector2f& V : S) { T += FString::Printf(TEXT("%s[%.2f,%.2f]"), T.IsEmpty() ? TEXT("") : TEXT(" "), V.X / 100.f, V.Y / 100.f); }
		return T;
	}

	struct FSite { FVector C = FVector::ZeroVector; float Yaw = 0.f; };

	// 幅 19 m × 奥行 18 m の、平らで（± 5 cm）物の無い所を、盤面の格子から探す（拠点の区画と、その外 16 m は除く）
	void FindSites(UWorld* W, TArray<FSite>& Out, int32 Want)
	{
		Out.Reset();
		const UXGearCCBoard* B = UXGearCCBoard::Get(W);
		if (!W || !B) { return; }
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWallTestSite), false);
		int64 Traces = 0;
		for (int32 Iy = -200; Iy <= 200 && Out.Num() < Want; Iy += 4)
		{
			for (int32 Ix = -228; Ix <= 228 && Out.Num() < Want; Ix += 4)
			{
				const FVector2D M(Ix, Iy);
				bool bBase = false;
				for (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT("base") && FVector2D::Distance(S.P, M) < 26.f + 16.f) { bBase = true; } }
				if (bBase || M.Size() < 60.f) { continue; }   // コアの周り（落とし口・結晶）も除く
				const FVector Wc = UXGearCCBoard::MapToWorld(M);
				bool bFar = true;
				for (const FSite& S : Out) { if (FVector::Dist2D(S.C, Wc) < 3000.f) { bFar = false; } }
				if (!bFar) { continue; }
				FHitResult H;
				++Traces;
				if (!W->LineTraceSingleByObjectType(H, Wc + FVector(0.f, 0.f, 900.f), Wc - FVector(0.f, 0.f, 900.f), Obj, Q)) { continue; }
				if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }
				const float Z0 = float(H.ImpactPoint.Z);
				for (int32 Ky = 0; Ky < 4; ++Ky)
				{
					const float Yaw = 45.f * float(Ky), Yr = FMath::DegreesToRadians(Yaw);
					const FVector D(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), R(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);
					bool bOk = true;
					for (int32 a = -3; a <= 3 && bOk; ++a)
					{
						for (int32 b = -3; b <= 3 && bOk; ++b)
						{
							const FVector P = FVector(Wc.X, Wc.Y, Z0) + D * (300.f * float(a)) + R * (316.f * float(b));
							++Traces;
							FHitResult Hp;
							bOk = W->LineTraceSingleByObjectType(Hp, P + FVector(0.f, 0.f, 700.f), P - FVector(0.f, 0.f, 300.f), Obj, Q) && FMath::Abs(float(Hp.ImpactPoint.Z) - Z0) <= 5.f
								&& !(Hp.GetComponent() && Hp.GetComponent()->Mobility == EComponentMobility::Movable);
						}
					}
					if (!bOk) { continue; }
					if (W->OverlapAnyTestByObjectType(FVector(Wc.X, Wc.Y, Z0 + 300.f), FQuat(FRotator(0.f, Yaw, 0.f)), Obj, FCollisionShape::MakeBox(FVector(900.f, 950.f, 260.f)), Q)) { continue; }
					FSite S;
					S.C = FVector(Wc.X, Wc.Y, Z0);
					S.Yaw = Yaw;
					Out.Add(S);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の計器: 測る場所 %d = 盤面 (%.0f, %.0f)・高さ %.2f m・壁の向き（世界）%.0f°"), Out.Num() - 1, M.X, M.Y, Z0 / 100.f, Yaw);
					break;
				}
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の計器: 測る場所 %d / %d（線の引き %lld 本）%s"), Out.Num(), Want, Traces, Out.Num() < Want ? TEXT("🔴 足りない") : TEXT(""));
	}

	AXGearCCWall* SpawnStopped(UWorld* W, const FSite& S, int32 Team, AXGearCCPawn* Owner, float Now)
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), S.C, FRotator(0.f, S.Yaw, 0.f), SP);
		if (!Wl) { return nullptr; }
		Wl->WaveOwner = Owner;
		Wl->ServerInitWave(Team, S.C, S.Yaw, Now, Alt::WaveSpeedMps * 100.f, Alt::WaveMaxM * 100.f);
		Wl->ServerStopWave(Now, 0.f, TEXT("計器 = その場で止めた"));
		return Wl;
	}

	// 節を割る = 壁の自分の口（相手のチームの弾として削る）。割れた数を返す
	int32 BreakNodes(AXGearCCWall* Wl, uint8 Bits)
	{
		int32 N = 0;
		for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
		{
			if ((Bits & (1 << i)) == 0) { continue; }
			bool bBroke = false;
			Wl->DamageNode(Wl->DebugBox(i), 1.0e6f, 1 - Wl->Team, bBroke);
			N += bBroke ? 1 : 0;
		}
		return N;
	}

	FVector2D RelToWall(const AXGearCCWall* Wl, const FVector& L)   // X = 壁の向き（前）・Y = 横
	{
		const FVector V = Wl->GetActorTransform().InverseTransformPositionNoScale(L);
		return FVector2D(V.X, V.Y);
	}

	// 割り方と置く横の位置から、形だけで決まる答え: 0 = 生きている節に当たる / 1 = 空いている
	bool FreeByShape(uint8 Mask, float YCm, float HalfWCm)
	{
		for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
		{
			if ((Mask & (1 << i)) == 0) { continue; }
			const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f, Hw = Skill::WallNodeWM * 50.f;
			if (YCm + HalfWCm > Yi - Hw && YCm - HalfWCm < Yi + Hw) { return false; }
		}
		return true;
	}

	struct FCase { uint8 Break; float YCm; int32 Edge; const TCHAR* Name; };   // Edge: 0 = YCm に置く / +1 = 右の端の外へ 15 cm 空けて / −1 = 右の端へ 15 cm 重ねて（機体の半幅を足す）
	const FCase Cases[] = {
		{ 0,          0.f,    0, TEXT("どれも割らない・真ん中") },
		{ 1 << 2,     0.f,    0, TEXT("真ん中の節を割った所") },
		{ 1 << 1,  -280.f,    0, TEXT("左の節 1 を割った所") },
		{ 1 << 4,   560.f,    0, TEXT("右の端の節 4 を割った所") },
		{ 3,       -420.f,    0, TEXT("左の 2 枚（0・1）を割った真ん中") },
		{ 0,        700.f,    1, TEXT("どれも割らない・右の端の外 15 cm") },
		{ 0,        700.f,   -1, TEXT("どれも割らない・右の端に 15 cm 掛かる") },
	};
}

// 見えの網の三角形を壁の正面（横 × 高さ）へ写した升と、壁を正面から貫く線の当たりの升を比べる。表（XGearCCWallCrest）は読まない = 資産と本当の当たりだけから測る
void XGearCCTestWall::ProfileRow(const TCHAR* Who, const AXGearCCWall* Wl)
{
	UWorld* W = Wl ? Wl->GetWorld() : nullptr;
	if (!W) { return; }
	constexpr float St = 4.f, Y0 = -760.f;
	constexpr int32 Ny = 381, Nz = 135;   // 横 −7.60 〜 +7.60・高さ 0 〜 5.40 m
	TArray<uint8> See, Hit;
	See.SetNumZeroed(Ny * Nz);
	Hit.SetNumZeroed(Ny * Nz);
	int32 Tris = 0;
	float XMin = 1.e9f, XMax = -1.e9f;
	for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
	{
		const UStaticMeshComponent* S = Wl->DebugSlab(i);
		const UStaticMesh* Sm = S ? S->GetStaticMesh() : nullptr;
		if (!Sm || !S->IsVisible() || !Sm->GetRenderData() || Sm->GetRenderData()->LODResources.Num() == 0) { continue; }
		const FStaticMeshLODResources& L0 = Sm->GetRenderData()->LODResources[0];
		const FPositionVertexBuffer& Pv = L0.VertexBuffers.PositionVertexBuffer;
		const FIndexArrayView Ix = L0.IndexBuffer.GetArrayView();
		const FVector Sc = S->GetRelativeScale3D(), Lo = S->GetRelativeLocation();
		for (int32 t = 0; t + 2 < Ix.Num(); t += 3)
		{
			FVector2D Q[3];
			for (int32 k = 0; k < 3; ++k)
			{
				const FVector P3 = FVector(Pv.VertexPosition(Ix[t + k])) * Sc + Lo;
				Q[k] = FVector2D(P3.Y, P3.Z);
				XMin = FMath::Min(XMin, float(P3.X)); XMax = FMath::Max(XMax, float(P3.X));
			}
			++Tris;
			const double Ar = (Q[1].X - Q[0].X) * (Q[2].Y - Q[0].Y) - (Q[2].X - Q[0].X) * (Q[1].Y - Q[0].Y);
			if (FMath::Abs(Ar) < 1.e-3) { continue; }   // 横から見た面
			const int32 Ya = FMath::Max(0, FMath::CeilToInt((FMath::Min3(Q[0].X, Q[1].X, Q[2].X) - Y0) / St)), Yb = FMath::Min(Ny - 1, FMath::FloorToInt((FMath::Max3(Q[0].X, Q[1].X, Q[2].X) - Y0) / St));
			const int32 Za = FMath::Max(0, FMath::CeilToInt((FMath::Min3(Q[0].Y, Q[1].Y, Q[2].Y) - 0.5 * St) / St)), Zb = FMath::Min(Nz - 1, FMath::FloorToInt((FMath::Max3(Q[0].Y, Q[1].Y, Q[2].Y) - 0.5 * St) / St));
			for (int32 iy = Ya; iy <= Yb; ++iy)
			{
				for (int32 iz = Za; iz <= Zb; ++iz)
				{
					const FVector2D P(Y0 + St * iy, St * (iz + 0.5));
					const double U = ((P.X - Q[0].X) * (Q[2].Y - Q[0].Y) - (Q[2].X - Q[0].X) * (P.Y - Q[0].Y)) / Ar, V = ((Q[1].X - Q[0].X) * (P.Y - Q[0].Y) - (P.X - Q[0].X) * (Q[1].Y - Q[0].Y)) / Ar;
					if (U >= -1.e-6 && V >= -1.e-6 && U + V <= 1.0 + 1.e-6) { See[iy * Nz + iz] = 1; }
				}
			}
		}
	}
	const FTransform T = Wl->GetActorTransform();
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWallProfile), false);
	for (int32 iy = 0; iy < Ny; ++iy)
	{
		for (int32 iz = 0; iz < Nz; ++iz)
		{
			const FVector A = T.TransformPositionNoScale(FVector(200.f, Y0 + St * iy, St * (iz + 0.5f))), B = T.TransformPositionNoScale(FVector(-200.f, Y0 + St * iy, St * (iz + 0.5f)));
			FHitResult H;
			if (W->LineTraceSingleByObjectType(H, A, B, Obj, Q) && H.GetActor() == Wl) { Hit[iy * Nz + iz] = 1; }
		}
	}
	// 節ごと: 床の高さ（0.3 m）と中ほど（1.5 m）の幅・食い違う升の、横の続きと縦の続きのいちばん長い所
	FString L;
	int32 BadAll = 0, SeeAll = 0;
	for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
	{
		const float Ya = (float(i - 2) - 0.5f) * Skill::WallNodeWM * 100.f, Yb = Ya + Skill::WallNodeWM * 100.f;
		const int32 Ia = FMath::CeilToInt((Ya - (i == 0 ? 60.f : 0.f) - Y0) / St), Ib = FMath::FloorToInt((Yb + (i == 4 ? 60.f : 0.f) - 0.01f - Y0) / St);
		int32 Bad = 0, RunY = 0, RunZ = 0, Over = 0, Hole = 0, W1s = 0, W1h = 0;
		float TopS = 0.f, TopH = 0.f;
		for (int32 iz = 0; iz < Nz; ++iz)
		{
			int32 R = 0;
			for (int32 iy = Ia; iy <= Ib; ++iy)
			{
				const uint8 S = See[iy * Nz + iz], Hh = Hit[iy * Nz + iz];
				if (S) { ++SeeAll; TopS = FMath::Max(TopS, St * (iz + 1)); }
				if (Hh) { TopH = FMath::Max(TopH, St * (iz + 1)); }
				if (iz == 7) { W1s += S; W1h += Hh; }
				if (S != Hh) { ++Bad; ++R; RunY = FMath::Max(RunY, R); if (Hh) { ++Over; } else { ++Hole; } } else { R = 0; }
			}
		}
		for (int32 iy = Ia; iy <= Ib; ++iy) { int32 R = 0; for (int32 iz = 0; iz < Nz; ++iz) { if (See[iy * Nz + iz] != Hit[iy * Nz + iz]) { ++R; RunZ = FMath::Max(RunZ, R); } else { R = 0; } } }
		BadAll += Bad;
		L += FString::Printf(TEXT(" ｜ 節 %d: 幅（高さ 0.3 m）見え %.2f・当たり %.2f m・頂 見え %.2f・当たり %.2f m・差 横 %.0f cm・縦 %.0f cm（当たりだけ %d・見えだけ %d 升）"), i, St * W1s / 100.f, St * W1h / 100.f, TopS / 100.f, TopH / 100.f, St * RunY, St * RunZ, Over, Hole);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の輪郭 %s（%s）: 見えの三角形 %d・厚み %.2f〜%.2f m ｜ 升 4 cm・見えの升 %d・食い違い %d（%.2f %%）%s"), Who, Wl->IsCrest() ? TEXT("新しい形") : TEXT("前の形"), Tris, XMin / 100.f, XMax / 100.f, SeeAll, BadAll, 100.f * float(BadAll) / float(FMath::Max(SeeAll, 1)), *L);
}

void XGearCCTestWall::ScanRow(const TCHAR* Who, AXGearCCPawn* P, const AXGearCCWall* Wl, float HeadDeg, float BottomCm)
{
	if (!P || !P->Move || !Wl || !P->Move->UpdatedComponent) { return; }
	UWorld* W = Wl->GetWorld();
	USceneComponent* Root = P->Move->UpdatedComponent;
	const UBoxComponent* Hull = Cast<UBoxComponent>(Root);
	if (!W || !Hull) { return; }
	const FVector Em = Hull->GetScaledBoxExtent();
	const FQuat Q0 = Root->GetComponentQuat();
	const float WYaw = float(Wl->GetActorRotation().Yaw), Yr = FMath::DegreesToRadians(WYaw);
	const FVector D(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), R(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);
	const FRotator Rot(0.f, WYaw + 180.f + HeadDeg, 0.f);
	const FVector C = Wl->GetActorLocation();
	const float Z = float(C.Z) + (BottomCm >= 0.f ? BottomCm : P->Move->HoverCm()) + P->Move->HalfHeightCm;
	Root->SetWorldRotation(Rot, false, nullptr, ETeleportType::TeleportPhysics);
	const FVector F = Rot.Vector(), Rg = FRotationMatrix(Rot).GetUnitAxis(EAxis::Y);
	const float E = float(FMath::Abs(FVector::DotProduct(F, R)) * Em.X + FMath::Abs(FVector::DotProduct(Rg, R)) * Em.Y);   // 横への張り出し
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWallTestBox), false, P);
	TArray<FVector2f> Box, Push, See;
	bool bB0 = false, bP0 = false;
	for (float Y = -ScanHalfCm; Y <= ScanHalfCm + 0.1f; Y += ScanStepCm)
	{
		const FVector At = FVector(C.X, C.Y, Z) + D * 1.f + R * Y;
		FVector Dp = FVector::ZeroVector;
		const bool bP = P->Move->DebugWavePushAt(At, Dp);
		bool bB = false;
		TArray<FOverlapResult> Ov;
		if (W->OverlapMultiByObjectType(Ov, At, Rot.Quaternion(), Obj, FCollisionShape::MakeBox(Em), Q)) { for (const FOverlapResult& O : Ov) { if (O.GetActor() == Wl) { bB = true; break; } } }
		if (bB && !bB0) { Box.Add(FVector2f(Y + E, Y - E)); } else if (bB) { Box.Last().Y = Y - E; }
		if (bP && !bP0) { Push.Add(FVector2f(Y + E, Y - E)); } else if (bP) { Push.Last().Y = Y - E; }
		bB0 = bB; bP0 = bP;
	}
	Root->SetWorldRotation(Q0, false, nullptr, ETeleportType::TeleportPhysics);
	float XMin = 1.e9f, XMax = -1.e9f;
	int32 BoxBits = 0;
	for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
	{
		const UBoxComponent* Bc = Wl->DebugBox(i);
		if (Bc && Bc->IsQueryCollisionEnabled()) { BoxBits |= 1 << i; }
		const UStaticMeshComponent* S = Wl->DebugSlab(i);
		if (!S || !S->GetStaticMesh() || !S->IsVisible()) { continue; }
		const FVector Sc = S->GetRelativeScale3D(), L = S->GetRelativeLocation();
		// RI1 段 1d: 見えの横の範囲 = 床より 5 cm 上の頂点だけ（新しい形の網は床の光の帯〔高さ 2.5 cm の平らな光・壁の外へ 1.5 m〕と床の下の裾を持つ = 外枠で測ると端が 1.5 m 広く出る）
		float A = 1.e9f, Z2 = -1.e9f;
		const UStaticMesh* Sm = S->GetStaticMesh();
		if (Sm->GetRenderData() && Sm->GetRenderData()->LODResources.Num() > 0)
		{
			const FPositionVertexBuffer& Pv = Sm->GetRenderData()->LODResources[0].VertexBuffers.PositionVertexBuffer;
			for (uint32 v = 0; v < Pv.GetNumVertices(); ++v)
			{
				const FVector P3 = FVector(Pv.VertexPosition(v)) * Sc + L;
				if (P3.Z < 5.0) { continue; }
				A = FMath::Min(A, float(P3.Y)); Z2 = FMath::Max(Z2, float(P3.Y));
				XMin = FMath::Min(XMin, float(P3.X)); XMax = FMath::Max(XMax, float(P3.X));
			}
		}
		if (A > Z2) { continue; }
		if (See.Num() > 0 && A - See.Last().Y < 20.f) { See.Last().Y = Z2; } else { See.Add(FVector2f(A, Z2)); }
	}
	// 箱・押しの幅 = 機体の中心の範囲から、機体の横への張り出しを引いた物 = 「壁の縁がそこに在るのと同じ」横の位置
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の幅 %s ｜ 役 %d（幅 %.2f × 長 %.2f m・丸の半径 %.2f）・向き %.0f°（横への張り出し %.2f）%s｜ 節 %d・当たりの箱 %d ｜ 見え %s（厚み %.2f〜%.2f）｜ 箱 %s ｜ 押し %s ｜ 見えの側 = %s"),
	       Who, P->RoleIdx, Em.Y / 50.0, Em.X / 50.0, P->Move->PushRCm / 100.f, HeadDeg, E / 100.f, BottomCm >= 0.f ? *FString::Printf(TEXT("・箱の底 %.2f m の高さで "), BottomCm / 100.f) : TEXT(""), int32(Wl->Mask), BoxBits,
	       *SpanText(See), See.Num() ? XMin / 100.f : 0.f, See.Num() ? XMax / 100.f : 0.f, *SpanText(Box), *SpanText(Push), W->GetNetMode() == NM_Client ? TEXT("クライアント") : (W->GetNetMode() == NM_Standalone ? TEXT("1 台") : TEXT("サーバー")));
}

// ════ 台本 63 のクライアントの側 ════
void XGearCCTestWall::ClientDrive(AXGearCCPawn* Me, float Dt)
{
	if (!Me || !Me->Move) { return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(Me->GetWorld());
	const float El = (GS && GS->MatchStartTime >= 0.f) ? GS->Elapsed() : -1.f;
	static int32 Cyc = -1, ScanDone = -1, EndDone = -1;
	static int64 Corr0 = 0;
	static float CorrSum0 = 0.f;
	const int32 K = (El >= 0.f) ? FMath::FloorToInt(El / 7.f) : -1;
	const float Ct = (El >= 0.f) ? El - 7.f * float(K) : -1.f;
	const bool bGo = Ct >= 2.f && Ct < 5.f;
	Me->Move->bSkillQ = false; Me->Move->bSkillE = false; Me->Move->bSkillF = false; Me->Move->bSkillAlt = false; Me->Move->bFire = false;
	Me->Move->Throttle = bGo ? 1.f : 0.f;
	Me->Move->Steer = 0.f;
	Me->Move->bBoost = false;
	Me->Move->bBrake = !bGo;
	Me->Move->bAimSteer = false;
	if (K < 0) { return; }
	AXGearCCWall* Wl = nullptr;
	float Best = 1.e12f;
	for (TActorIterator<AXGearCCWall> It(Me->GetWorld()); It; ++It)
	{
		const float D2 = float(FVector::DistSquared2D(It->GetActorLocation(), Me->GetActorLocation()));
		if (D2 < Best) { Best = D2; Wl = *It; }
	}
	if (K != Cyc) { Cyc = K; }
	if (Ct >= 1.4f && Ct < 2.f && ScanDone != K && Wl)
	{
		ScanDone = K;
		Corr0 = Me->Move->NetCorr; CorrSum0 = float(Me->Move->NetCorrSumCm);
		ScanRow(*FString::Printf(TEXT("台本 63 周期 %d 手元"), K), Me, Wl, 0.f);
	}
	if (Ct >= 5.f && EndDone != K && Wl)
	{
		EndDone = K;
		const FVector2D L = RelToWall(Wl, Me->GetActorLocation());
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の走り 台本 63 周期 %d 手元 ｜ 役 %d ｜ 節 %d ｜ 終わりの位置 = 壁の前 %.2f m・横 %.2f m ｜ この周期の戻し %lld 回・合計 %.0f cm"), K, Me->RoleIdx, int32(Wl->Mask), L.X / 100.f, L.Y / 100.f,
		       Me->Move->NetCorr - Corr0, float(Me->Move->NetCorrSumCm) - CorrSum0);
		// サーバーが動かす bot の見え（手元の世界で、別の壁を越えて見えるか）
		for (TActorIterator<AXGearCCWall> It(Me->GetWorld()); It; ++It)
		{
			if (*It == Wl) { continue; }
			for (TActorIterator<AXGearCCPawn> Pi(Me->GetWorld()); Pi; ++Pi)
			{
				if (*Pi == Me || Pi->bDead || FVector::Dist2D(Pi->GetActorLocation(), It->GetActorLocation()) > 1600.f) { continue; }
				const FVector2D Lb = RelToWall(*It, Pi->GetActorLocation());
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の走り 台本 63 周期 %d 手元が見た bot ｜ 役 %d ｜ 節 %d ｜ 壁の前 %.2f m・横 %.2f m"), K, Pi->RoleIdx, int32(It->Mask), Lb.X / 100.f, Lb.Y / 100.f);
			}
		}
	}
}

// ════ 台本 62・63 のサーバーの側 ════
bool UXGearCCRules::TickTestWall()
{
	const int32 Mode = RuleTestMode();
	if ((Mode != 62 && Mode != 63) || !InPlay()) { return false; }
	UWorld* W = GetWorld();
	const float T = GS->Elapsed();
	static TArray<FSite> Sites;
	static bool bSites = false;
	AXGearCCPawn* Bots[5] = { nullptr, nullptr, nullptr, nullptr, nullptr };
	AXGearCCPawn* Hu = nullptr;
	for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Move && P->IsPlayerControlled() && !Hu) { Hu = P; } } }
	const int32 BotTeam = Hu ? 1 - Hu->Team : 1;   // 使う機体 = 人の相手のチーム
	for (const FHome& H : Homes)
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || !P->Move || P->bIsDecoy || P == Hu) { continue; }
		const int32 Rr = FMath::Clamp(P->RoleIdx, 0, 4);
		if (P->Team == BotTeam && !Bots[Rr]) { Bots[Rr] = P; }
		P->HP = P->MaxHP;
	}
	for (const FHome& H : Homes)   // 4 対 4 = 役 3・4 は片方のチームにしか居ない → 足りない役は人の側からも借りる（当たりはチームに依らない）
	{
		AXGearCCPawn* P = H.P.Get();
		if (!P || !P->Move || P->bIsDecoy || P == Hu) { continue; }
		const int32 Rr = FMath::Clamp(P->RoleIdx, 0, 4);
		if (!Bots[Rr]) { Bots[Rr] = P; }
	}
	if (Mode == 62 && Hu && Hu->Move) { Hu->Move->bFrozen = true; }   // 1 台の世界の自機は道具の道で走る = 測る場所へ入らせない
	// 使い終わった機体は出撃点へ戻す（壁のそばに残ると、次の壁が「機体と重なる節」を落とす = 測る形が変わる）
	auto Park = [this](AXGearCCPawn* P)
	{
		for (const FHome& H : Homes) { if (H.P.Get() == P && P && P->Move) { P->PlaceAt(H.XY, H.Yaw); P->SetDrive(0.f, 0.f, true); } }
	};
	for (int32 r = 0; r < 5; ++r) { if (!Bots[r]) { if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 %d: 役 %d の機体がどちらのチームにも居ない = 何も測っていない"), Mode, r); } return true; } }
	if (!bSites) { bSites = true; FindSites(W, Sites, 4); }
	if (Sites.Num() < 2) { return true; }

	if (Mode == 63)
	{
		// ---- 形 A: 7 秒の周期。人の機体 = 場所 0 の壁 / bot = 場所 1 の壁 ----
		static int32 Cyc = -1, Ph = 0;
		static TWeakObjectPtr<AXGearCCWall> Wa, Wb;
		static float SideH = 1.f;
		static bool bPut = true;
		if (!Hu || Hu->bDead) { return true; }
		Hu->HP = Hu->MaxHP;
		const int32 K = FMath::FloorToInt(T / 7.f);
		const float Ct = T - 7.f * float(K);
		struct F63 { int32 Case; float Side; float BreakAt; };
		static const F63 Seq[] = { { 1, 1.f, 0.45f }, { 4, 1.f, 0.45f }, { 0, 1.f, 0.45f }, { 2, -1.f, 0.45f }, { 3, 1.f, 0.45f }, { 4, -1.f, 3.2f }, { 1, -1.f, 3.2f }, { 5, 1.f, 0.45f } };
		const F63& Sq = Seq[K % UE_ARRAY_COUNT(Seq)];
		const FCase& Cs = Cases[Sq.Case];
		const int32 Rb = K % 5;
		if (K != Cyc)
		{
			Cyc = K; Ph = 0;
			if (Wa.IsValid()) { Wa->Destroy(); }
			if (Wb.IsValid()) { Wb->Destroy(); }
			SideH = Sq.Side;
			for (int32 r = 0; r < 5; ++r) { if (r != Rb) { Park(Bots[r]); } }
			bPut = false;
		}
		auto Put = [&](AXGearCCPawn* P, const FSite& S)
		{
			const float Yr = FMath::DegreesToRadians(S.Yaw);
			const FVector D(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), R(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);
			const float Y = Cs.YCm + (Cs.Edge != 0 ? P->Move->HalfWidCm + 15.f * float(Cs.Edge) : 0.f);
			const FVector At = S.C + D * (700.f * SideH) + R * Y;
			P->PlaceAtLevel(UXGearCCBoard::WorldToMap(At), -(S.Yaw + (SideH > 0.f ? 180.f : 0.f)), float(S.C.Z) / 100.f);
		};
		if (!bPut)   // 先に機体を壁の外 7 m へ置いてから、壁を出す（残っていた機体が節を落とさない）
		{
			bPut = true;
			Put(Hu, Sites[0]);
			Put(Bots[Rb], Sites[1]);
			Wa = SpawnStopped(W, Sites[0], BotTeam, Bots[Rb], Now());
			Wb = SpawnStopped(W, Sites[1], Hu->Team, Hu, Now());
		}
		if (!Wa.IsValid() || !Wb.IsValid()) { return true; }
		if (Ph == 0 && Ct >= Sq.BreakAt && Ct < 5.f) { const int32 Na = BreakNodes(Wa.Get(), Cs.Break), Nb = BreakNodes(Wb.Get(), Cs.Break); Ph = 1; UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 63 周期 %d: %s ｜ 割った %d・%d 枚（周期の %.2f 秒）"), T, K, Cs.Name, Na, Nb, Ct); }
		static int32 ScanCyc = -1, EndCyc = -1;
		if (ScanCyc != K && Ct >= 1.4f) { ScanCyc = K; XGearCCTestWall::ScanRow(*FString::Printf(TEXT("台本 63 周期 %d サーバー"), K), Hu, Wa.Get(), 0.f); }
		Bots[Rb]->SetDrive((Ct >= 2.f && Ct < 5.f) ? 1.f : 0.f, 0.f, !(Ct >= 2.f && Ct < 5.f));
		if (EndCyc != K && Ct >= 5.f)
		{
			EndCyc = K;
			for (int32 j = 0; j < 2; ++j)
			{
				const AXGearCCPawn* P = (j == 0) ? Hu : Bots[Rb];
				const AXGearCCWall* Wl = (j == 0) ? Wa.Get() : Wb.Get();
				const FVector2D L = RelToWall(Wl, P->GetActorLocation());
				const float Y = Cs.YCm + (Cs.Edge != 0 ? P->Move->HalfWidCm + 15.f * float(Cs.Edge) : 0.f);
				const bool bFree = FreeByShape(uint8(31 & ~Cs.Break), Y, P->Move->HalfWidCm);
				const bool bPass = L.X * SideH < -120.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の走り 台本 63 周期 %d サーバー %s ｜ 役 %d（幅 %.2f m）・%s・%s%s ｜ 節 %d ｜ 形の答え %s → 結果 %s %s ｜ 終わりの位置 = 壁の前 %.2f m・横 %.2f m"), K, (j == 0) ? TEXT("人") : TEXT("bot"), P->RoleIdx,
				       P->Move->HalfWidCm / 50.f, SideH > 0.f ? TEXT("前から") : TEXT("後ろから"), Cs.Name, Sq.BreakAt > 1.f ? TEXT("（押し付けている間に割れる）") : TEXT(""), int32(Wl->Mask), bFree ? TEXT("通れる") : TEXT("当たる"),
				       bPass ? TEXT("通った") : TEXT("止まった"), bPass == bFree ? TEXT("✅") : TEXT("🔴"), L.X / 100.f, L.Y / 100.f);
			}
		}
		return true;
	}

	// ---- 台本 62 ① 幅の走査 ----
	static const uint8 Breaks[] = { 0, 1 << 2, 1 << 1, 1 << 0, 3, 27, 10 };   // 割る節: なし / 2 / 1 / 0 / 0・1 / 0・1・3・4（真ん中だけ残る）/ 1・3
	static int32 ScanI = 0, ScanPh = 0;
	static float ScanT = 0.f;
	static TWeakObjectPtr<AXGearCCWall> Ws;
	if (T < 2.f) { return true; }
	if (ScanI < int32(UE_ARRAY_COUNT(Breaks)))
	{
		if (ScanPh == 0) { Ws = SpawnStopped(W, Sites[0], 0, Bots[1], Now()); ScanT = T; ScanPh = 1; }
		else if (ScanPh == 1 && T >= ScanT + 0.4f && Ws.IsValid()) { BreakNodes(Ws.Get(), Breaks[ScanI]); ScanT = T; ScanPh = 2; }
		else if (ScanPh == 2 && T >= ScanT + 0.1f && Ws.IsValid())
		{
			for (int32 r = 0; r < 5; ++r) { for (float Hd : { 0.f, 45.f, 90.f }) { XGearCCTestWall::ScanRow(*FString::Printf(TEXT("台本 62 走査 %d"), ScanI), Bots[r], Ws.Get(), Hd); } }
			XGearCCTestWall::ProfileRow(*FString::Printf(TEXT("台本 62 走査 %d"), ScanI), Ws.Get());
			// 飛ぶ役（オペレーター）の高さ: コアの近く = 4 m（箱の底 = 4 m − 半高）/ それ以外 = 12 m
			if (ScanI == 0) { for (float Fz : { Tune::FlyLowHeightM, Skill::FlyHeightM }) { XGearCCTestWall::ScanRow(TEXT("台本 62 飛ぶ高さ"), Bots[3], Ws.Get(), 0.f, Fz * 100.f - Bots[3]->Move->HalfHeightCm); } }
			Ws->Destroy();
			ScanPh = 0;
			++ScanI;
		}
		return true;
	}

	// ---- 台本 62 ② 走って通れるか（場所ごとに 1 枚の壁と 1 機・同時に 4 つまで）----
	struct FLane { int32 Trial = -1, Ph = 0; float T0 = 0.f; TWeakObjectPtr<AXGearCCWall> Wl; int64 Push0 = 0; int32 Hit0 = 0, Bnc0 = 0; float PassT = -1.f, MinX = 1.e9f, Y0 = 0.f; };
	static FLane Lanes[4];
	static int32 NextTrial = 0, DoneN = 0, OkN = 0;
	const int32 NCase = int32(UE_ARRAY_COUNT(Cases)), NTrial = NCase * 2 * 5;
	const int32 NLane = FMath::Min(Sites.Num(), 4);
	for (int32 l = 0; l < NLane; ++l)
	{
		FLane& Ln = Lanes[l];
		if (Ln.Trial < 0)
		{
			if (NextTrial >= NTrial) { continue; }
			bool bBusy = false;
			for (int32 k = 0; k < NLane; ++k) { if (k != l && Lanes[k].Trial >= 0 && Lanes[k].Trial % 5 == NextTrial % 5) { bBusy = true; } }
			if (bBusy) { continue; }   // 同じ機体を 2 つの場所で同時に使わない
			Ln = FLane();
			Ln.Trial = NextTrial++;
			Ln.T0 = T;
			Ln.Wl = SpawnStopped(W, Sites[l], 0, Bots[1], Now());
		}
		const FCase& Cs = Cases[Ln.Trial / 10];
		const float Side = ((Ln.Trial / 5) % 2 == 0) ? 1.f : -1.f;
		AXGearCCPawn* P = Bots[Ln.Trial % 5];
		AXGearCCWall* Wl = Ln.Wl.Get();
		if (!Wl) { Ln.Trial = -1; continue; }
		const FSite& S = Sites[l];
		if (Ln.Ph == 0)
		{
			if (T < Ln.T0 + 0.4f) { continue; }
			BreakNodes(Wl, Cs.Break);
			const float Yr = FMath::DegreesToRadians(S.Yaw);
			const FVector D(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), R(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);
			Ln.Y0 = Cs.YCm + (Cs.Edge != 0 ? P->Move->HalfWidCm + 15.f * float(Cs.Edge) : 0.f);
			const FVector At = S.C + D * (700.f * Side) + R * Ln.Y0;
			P->PlaceAtLevel(UXGearCCBoard::WorldToMap(At), -(S.Yaw + (Side > 0.f ? 180.f : 0.f)), float(S.C.Z) / 100.f);
			P->SetDrive(0.f, 0.f, true);
			Ln.T0 = T; Ln.Ph = 1;
			continue;
		}
		if (Ln.Ph == 1)
		{
			if (T < Ln.T0 + 0.15f) { P->SetDrive(0.f, 0.f, true); continue; }
			Ln.Push0 = P->Move->WavePushSteps; Ln.Hit0 = P->Move->WallHits; Ln.Bnc0 = P->Move->ProtoWaveBounces;
			Ln.T0 = T; Ln.Ph = 2;
		}
		const FVector2D L = RelToWall(Wl, P->GetActorLocation());
		Ln.MinX = FMath::Min(Ln.MinX, float(L.X) * Side);
		if (Ln.PassT < 0.f && L.X * Side < -(Skill::WallThickM * 50.f + P->Move->HalfLenCm + 20.f)) { Ln.PassT = T - Ln.T0; }
		const bool bEnd = T >= Ln.T0 + 2.8f || Ln.PassT >= 0.f;
		P->SetDrive(bEnd ? 0.f : 1.f, 0.f, bEnd);
		if (bEnd)
		{
			const bool bFree = FreeByShape(uint8(31 & ~Cs.Break), Ln.Y0, P->Move->HalfWidCm), bPass = Ln.PassT >= 0.f;
			++DoneN; OkN += (bFree == bPass) ? 1 : 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の走り 台本 62 #%d ｜ 役 %d（幅 %.2f m）・%s・%s・横 %.2f m ｜ 節 %d ｜ 形の答え %s → 結果 %s%s %s ｜ いちばん近づいた所 = 壁の前 %.2f m ｜ 押し %lld 刻み・箱 %d 回・跳ね返り %d 回"),
			       Ln.Trial, P->RoleIdx, P->Move->HalfWidCm / 50.f, Side > 0.f ? TEXT("前から") : TEXT("後ろから"), Cs.Name, Ln.Y0 / 100.f, int32(Wl->Mask), bFree ? TEXT("通れる") : TEXT("当たる"),
			       bPass ? TEXT("通った") : TEXT("止まった"), bPass ? *FString::Printf(TEXT("（%.2f 秒）"), Ln.PassT) : TEXT(""), bFree == bPass ? TEXT("✅") : TEXT("🔴"), Ln.MinX / 100.f,
			       P->Move->WavePushSteps - Ln.Push0, P->Move->WallHits - Ln.Hit0, P->Move->ProtoWaveBounces - Ln.Bnc0);
			Park(P);
			Wl->Destroy();
			Ln.Trial = -1;
			if (DoneN == NTrial) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 壁の走り 台本 62 終わり: %d 本のうち 形の答えと同じ %d・違う %d"), DoneN, OkN, DoneN - OkN); }
		}
	}
	return true;
}

#endif
