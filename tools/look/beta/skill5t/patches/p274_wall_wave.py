# -*- coding: utf-8 -*-
"""p274: docs/78 §5t 進む壁（XGearCCWall.cpp）。py -3 -X utf8 p274_wall_wave.py"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")
p = os.path.join(SRC, "XGearCCWall.cpp")
s = io.open(p, encoding="utf-8").read()


def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)


rep('''	DOREPLIFETIME(AXGearCCWall, Team);
}''', '''	DOREPLIFETIME(AXGearCCWall, Team);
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

bool AXGearCCWall::WaveFloorOK(UWorld* W, const FVector& Center, float RefZ, float& OutZ)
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
	if (FMath::Abs(float(H.ImpactPoint.Z) - RefZ) > XGearCCCfg::AltP(TEXT("WaveStepM"), Alt::WaveStepM) * 100.f) { return false; }   // 段差（中州の縁・落とし口）
	OutZ = float(H.ImpactPoint.Z);
	return true;
}

void AXGearCCWall::ServerInitWave(int32 InTeam, const FVector& Origin, float Yaw, float T0, float SpeedCm, float MaxCm)
{
	if (!HasAuthority()) { return; }
	Team = int8(InTeam);
	bWave = 1;
	WaveOrigin = Origin;
	WaveYaw = Yaw;
	WaveT0 = T0;
	WaveSpeedCm = SpeedCm;
	WaveMaxCm = MaxCm;
	WaveStopCm = -1.f;
	WaveFloorZ = float(Origin.Z);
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
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 進む壁が止まった（%s・進んだ %.1f m / %.1f m・押した 味方 %d・敵 %d・固まる t=%.2f・崩れる t=%.2f）"), GE, Why, WaveStopCm / 100.f, WaveMaxCm / 100.f,
	       WavePushedAlly, WavePushedFoe, GE + Settle, GE + Settle + Life);
	ForceNetUpdate();
}''')

rep('''	const float GrowFrom = SolidTime - Skill::WallGrowSec;
	if (HasAuthority())
	{
		if (!bMaskDecided && Now >= GrowFrom)''', '''	if (bWave)
	{
		// 🔴 docs/78 §5t: 進む壁の位置 = 時刻の関数（両側で同じ式）。床の高さは中心の真下を引く（坂に沿う）
		const FVector2D Dir = WaveDir2();
		const float Dist = WaveDistAt(Now);
		const FVector Ctr(WaveOrigin.X + Dir.X * Dist, WaveOrigin.Y + Dir.Y * Dist, WaveFloorZ);
		float Zf = WaveFloorZ;
		if (WaveFloorOK(W, Ctr, WaveFloorZ, Zf)) { WaveFloorZ = Zf; }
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
				if (!WaveFloorOK(W, Nc, WaveFloorZ, Zn)) { Mask &= ~uint8(1 << i); }
			}
			if (!Why && (Mask & 4) == 0) { Why = TEXT("真ん中の床が無い・段差・動く物の上"); }
			const float Span = WaveHalfSpanCm();
			// 進む先の世界の物（柱・柵・ほかの壁）= 壁の箱を進む分だけ掃く（床から 0.5 m 上 〜 4.5 m）
			if (!Why && Dist > WaveLastCm + 0.5f)
			{
				FCollisionObjectQueryParams Obj;
				Obj.AddObjectTypesToQuery(ECC_WorldStatic);
				FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCWaveSweep), false, this);
				const FVector A(WaveOrigin.X + Dir.X * WaveLastCm, WaveOrigin.Y + Dir.Y * WaveLastCm, WaveFloorZ + 250.f);
				const FVector B(Ctr.X, Ctr.Y, WaveFloorZ + 250.f);
				FHitResult Hs;
				if (W->SweepSingleByObjectType(Hs, A, B, FQuat(FRotator(0.f, WaveYaw, 0.f)), Obj, FCollisionShape::MakeBox(FVector(HalfT, FMath::Max(Span - 20.f, 50.f), 200.f)), Q))
				{
					Why = TEXT("進む先に世界の物");
					StopAt = WaveLastCm + float((B - A).Size()) * FMath::Clamp(Hs.Time, 0.f, 1.f);
				}
			}
			// 押している機体: 押せない（中に残る）・押す先に床が無い（落とさない）= 止まる
			const float StuckCm = FMath::Max(XGearCCCfg::AltP(TEXT("WaveStuckM"), Alt::WaveStuckM) * 100.f, 2.f * WaveSpeedCm * Dt);
			const float DropCm = XGearCCCfg::AltP(TEXT("WaveDropM"), Alt::WaveDropM) * 100.f;
			const FVector2D Pp(-Dir.Y, Dir.X);
			for (TActorIterator<AXGearCCPawn> It(W); It && !Why; ++It)
			{
				AXGearCCPawn* P = *It;
				if (P->bDead || !P->Move) { continue; }
				const FVector L = P->GetActorLocation();
				const FVector2D Rel(L.X - Ctr.X, L.Y - Ctr.Y);
				const float Along = float(FVector2D::DotProduct(Rel, Dir)), Lat = float(FVector2D::DotProduct(Rel, Pp));
				const float R = P->Move->PushRCm;
				if (FMath::Abs(Lat) > Span + R || float(L.Z) < WaveFloorZ - 150.f || float(L.Z) > WaveFloorZ + TopCm || Along < 0.f) { continue; }   // 横の外・高く飛んでいる・後ろ側（後ろは止めない）
				const float Over = (HalfT + R) - Along;
				if (Over <= -30.f) { WaveStuckT.Remove(P); continue; }   // まだ届いていない
				if (!WavePushedSet.Contains(P)) { WavePushedSet.Add(P); if (P->Team == Team) { ++WavePushedAlly; } else { ++WavePushedFoe; } }
				float& St = WaveStuckT.FindOrAdd(P);
				St = (Over > StuckCm) ? (St + Dt) : 0.f;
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
			if (!Why && Dist >= WaveMaxCm - 0.5f) { Why = TEXT("一定の距離"); StopAt = WaveMaxCm; }
			if (!Why && Now - WaveT0 > 8.f) { Why = TEXT("時間（守り）"); }
			if (Why) { ServerStopWave(Now, StopAt, Why); }
			WaveLastCm = Dist;
		}
	}
	const float GrowFrom = SolidTime - Skill::WallGrowSec;
	if (HasAuthority())
	{
		if (!bMaskDecided && Now >= GrowFrom)''')

rep('''	const float GrowK = FMath::Clamp((Now - GrowFrom) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);''',
    '''	const float GrowK = bWave ? 1.f : FMath::Clamp((Now - GrowFrom) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);   // 🔴 §5t: 進む壁は初めから立っている''')

# opacity: moving waves are fainter (provisional look)
rep('''				M->SetScalarParameterValue(TEXT("OpacityMul"), 0.32f);   // 面は薄く（縁の線 = 見えの器が描く）''',
    '''				M->SetScalarParameterValue(TEXT("OpacityMul"), 0.32f);   // 面は薄く（縁の線 = 見えの器が描く）
				Mids.Add(M);''')
rep('''	for (int32 i = 0; i < NodeN; ++i)
	{
		const bool bAlive = (Mask & (1 << i)) != 0;
		const int32 Want = (bAlive && bSolid) ? 1 : 0;''', '''	if (bView && bWave)
	{
		// 🔴 §5t の見え（仮 = 磨きは Fable）: 進む間は薄く明るい波・固まったら前の壁の濃さ
		const int32 Ph = bSolid ? 2 : ((WaveStopCm >= 0.f) ? 1 : 0);
		if (Ph != WaveLookPh)
		{
			WaveLookPh = Ph;
			for (UMaterialInstanceDynamic* M : Mids) { if (M) { M->SetScalarParameterValue(TEXT("OpacityMul"), Ph == 2 ? 0.32f : 0.20f); M->SetScalarParameterValue(TEXT("EmissiveMul"), Ph == 2 ? 2.4f : 3.6f); } }
		}
	}
	for (int32 i = 0; i < NodeN; ++i)
	{
		const bool bAlive = (Mask & (1 << i)) != 0;
		const int32 Want = (bAlive && bSolid) ? 1 : 0;''')

if '#include "XGearCCCfg.h"' not in s:
    s = s.replace('#include "XGearCCExt.h"', '#include "XGearCCExt.h"\n#include "XGearCCCfg.h"', 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)

# header: material list + look phase
p = os.path.join(SRC, "XGearCCWall.h")
h = io.open(p, encoding="utf-8").read()
old = '''	int32 SolidState[5] = { -1, -1, -1, -1, -1 };
	bool bMatInit = false;'''
assert h.count(old) == 1
h = h.replace(old, '''	int32 SolidState[5] = { -1, -1, -1, -1, -1 };
	bool bMatInit = false;
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Mids;   // §5t: 進む間 / 固まった後の濃さ
	int32 WaveLookPh = -1;''')
io.open(p, "w", encoding="utf-8", newline="").write(h)
print("p274 ok")
