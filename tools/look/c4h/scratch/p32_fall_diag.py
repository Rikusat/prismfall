# -*- coding: utf-8 -*-
# C-4H 段 3 p32（批評の後）: 縁で引っ掛かる原因の名指し + 「宙」の定義の直し（切り替え）+ 着地の判定を厳しく + 行列の作り直し
#   ① 計器: 降下の途中なのに下へ進めない刻みが 0.2 秒 = 何に支えられているか（当たった物・面の上向き・中心の床の標本）を 1 行
#   ② xgear.CCAirSupport 1 = 宙 = 「降下の途中」かつ「支えられていない」。支えられている間は重力と降下の秒を止め、地上の式（推す・曲がる）を回す
#      🔴 この版の既定は 0（名指しのランを先に取る）
#   ③ 縁へ戻った（落差 < xgear.CCFallMin）は降下に数えない（DropCount を増やさない・LipReturns）
#   ④ 着地の判定 = 落とし口から・落差 ≈ 床板 − 内部の床・着地の床の高さ = 内部の床 ± 0.3m・内部の半径の内
#   ⑤ 行列: 葉の車線を 2.5m（欄干を擦らない）・4 / 5 m/s・ブーストは中線から斜め・縁の速さの帯（外れ = 未測定）・キー入力（PollInput）の試し・ASCII の絞り込み
import io, os
from patchlib import rd, wr, rep

# ================================================================ Movement
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	FVector LandPosCm = FVector::ZeroVector, LandVelCm = FVector::ZeroVector;   // 着地の刻みの位置・速度（縦 = 着く前の落ちる速さ）''',
        '''	FVector LandPosCm = FVector::ZeroVector, LandVelCm = FVector::ZeroVector;   // 着地の位置（高さ = 着地の目標）・速度（縦 = 着く前の落ちる速さ）
	float LandFloorZCm = 0.f;      // 着地した床の高さ（足元の標本）
	int32 LipReturns = 0;          // 縁へ戻った回数（落差 < CCFallMin = 降下に数えない）
	float LastLipM = 0.f;
	int32 FallBlockedSub = 0;      // 降下の途中なのに下へ進めなかった刻み（この降下の中の数）
	FString FallBlockWhat;         // 最初に支えた物
	float FallBlockNz = 0.f, FallBlockFloorZCm = 0.f, FallBlockZCm = 0.f;
	int32 FallBlockSamples = 0;
	bool bFallSupported = false;   // 直前の刻みで支えられていた（xgear.CCAirSupport 1 = この間は宙ではない）''', name="mh")
s = rep(s, '''	static int32 AirRule();        // xgear.CCAirRule''', '''	static int32 AirSupport();     // xgear.CCAirSupport（1 = 支えられている間は宙ではない）
	static int32 AirRule();        // xgear.CCAirRule''', name="mh2")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''static int32 GXGearCCAirRule = 0;''', '''static int32 GXGearCCAirSupport = 0;
static FAutoConsoleVariableRef CVarXGearCCAirSupport(TEXT("xgear.CCAirSupport"), GXGearCCAirSupport,
	TEXT("CC 宙の定義（C-4H 段 3）: 1 = 降下の途中でも、下へ進めずに支えられている間は宙ではない（重力と降下の秒を止め・地上の式で推す・曲がる）/ 0 = 降下の途中はずっと宙"));
static int32 GXGearCCAirRule = 0;''', name="m0")
s = rep(s, '''int32 UXGearCCMovement::AirRule() { return GXGearCCAirRule; }''', '''int32 UXGearCCMovement::AirRule() { return GXGearCCAirRule; }
int32 UXGearCCMovement::AirSupport() { return GXGearCCAirSupport; }''', name="m1")
s = rep(s, '''	FallWallHits = 0;
	FallWallWhat.Reset();
}''', '''	FallWallHits = 0;
	FallWallWhat.Reset();
	FallBlockedSub = 0;
	FallBlockWhat.Reset();
	bFallSupported = false;
}''', name="m2")
s = rep(s, '''	const bool bAir = bDropping && GXGearCCAirRule == 1;''', '''	const bool bAir = bDropping && GXGearCCAirRule == 1 && !(GXGearCCAirSupport != 0 && bFallSupported);''', name="m3")
s = rep(s, '''				BeginFall(Cur, Rot.Yaw);
				DropT += Dt;
				FallVz -= 980.f * Dt;
				WantZ = FMath::Max(Cur.Z + FallVz * Dt, TargetZ);''', '''				BeginFall(Cur, Rot.Yaw);
				if (GXGearCCAirSupport != 0 && bFallSupported) { FallVz = -50.f; }   // 🔴 段 3: 支えられている間は重力を積まない・秒も進めない（下へ 0.5 m/s の探り = 支えが外れたら分かる）
				else { DropT += Dt; FallVz -= 980.f * Dt; }
				WantZ = FMath::Max(Cur.Z + FallVz * Dt, TargetZ);''', name="m4")
s = rep(s, '''				if (bDropping)
				{
					LandPosCm = Cur;                                              // 🔴 段 3: 着地の記録（縦 = 着く前の落ちる速さ）
					LandVelCm = FVector(Velocity.X, Velocity.Y, FallVz);
					bDropping = false;
					++DropCount;
					LastDropM = (DropStartZCm - TargetZ) / M2Cm;
					LastDropSec = DropT;
				}''', '''				if (bDropping)
				{
					// 🔴 段 3: 着地の記録。落差が CCFallMin 未満 = 縁へ戻った（降下に数えない）
					const float DropM = (DropStartZCm - TargetZ) / M2Cm;
					LandPosCm = FVector(Cur.X, Cur.Y, TargetZ);
					LandFloorZCm = F.Z;
					LandVelCm = FVector(Velocity.X, Velocity.Y, FallVz);
					bDropping = false;
					bFallSupported = false;
					if (DropM >= FMath::Max(GXGearCCFallMin, 0.2f))
					{
						++DropCount;
						LastDropM = DropM;
						LastDropSec = DropT;
					}
					else
					{
						++LipReturns;
						LastLipM = DropM;
					}
				}''', name="m5")
s = rep(s, '''			BeginFall(Cur, Rot.Yaw);
			DropT += Dt;
			FallVz -= 980.f * Dt;
			WantZ = Cur.Z + FallVz * Dt;''', '''			BeginFall(Cur, Rot.Yaw);
			if (GXGearCCAirSupport != 0 && bFallSupported) { FallVz = -50.f; }
			else { DropT += Dt; FallVz -= 980.f * Dt; }
			WantZ = Cur.Z + FallVz * Dt;''', name="m6")
s = rep(s, '''	Velocity.Z = 0.f;
}
''', '''	// 🔴 段 3 の計器と定義: 降下の途中なのに下へ進めなかった（何かに支えられている）= 刻みを数え、最初の 1 つの相手を控える
	if (bDropping)
	{
		const float Act = UpdatedComponent->GetComponentLocation().Z - Cur.Z;
		const bool bBlocked = (Delta.Z < -0.5f) && (Act > 0.3f * Delta.Z);
		if (bBlocked)
		{
			++FallBlockedSub;
			if (FallBlockWhat.IsEmpty())
			{
				FallBlockWhat = Hit.IsValidBlockingHit() ? CCHitWhat(Hit) : FString(TEXT("（当たり無し）"));
				FallBlockNz = Hit.IsValidBlockingHit() ? float(Hit.Normal.Z) : 0.f;
				FallBlockFloorZCm = FloorZCm;
				FallBlockZCm = Cur.Z;
				FallBlockSamples = FloorSamplesHit;
			}
		}
		bFallSupported = bBlocked;
	}
	Velocity.Z = 0.f;
}
''', name="m7")
wr(P, s, crlf)

# ================================================================ Pawn: 判定を厳しく・縁へ戻った・支えられている
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	int32 FallStartsSeen = 0, FallLandsSeen = 0, FallHatchIdx = -1, FallPostWall0 = 0;''',
        '''	int32 FallStartsSeen = 0, FallLandsSeen = 0, FallHatchIdx = -1, FallPostWall0 = 0, FallLipSeen = 0, FallBlockLogged = 0;''', name="ph")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''		FallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);''', '''		FallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);
		FallBlockLogged = 0;''', name="p0")
s = rep(s, '''		FVector2D HC = FVector2D::ZeroVector; float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;
		const bool bHatch = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC, HZTop, HZFloor, HSize);
		const float ZoneR = GM ? GM->ZoneRM : 0.f;
		const float R = L.Size();
		const bool bInZone = (ZoneR > 0.f) && (R + 0.5f * HullLenM <= ZoneR);
		const bool bFloorOk = bHatch && FMath::Abs(FloorZM - HZFloor) <= 0.5f && !FloorWhat.Contains(TEXT("COVER"));
		LastFallVerdict = !bHatch ? TEXT("🔴 落とし口の外から落ちた") : ((bInZone && bFloorOk) ? TEXT("✅ 内部の床") : TEXT("🔴 内部の床の外"));''',
        '''		FVector2D HC = FVector2D::ZeroVector; float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;
		const bool bHatch = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC, HZTop, HZFloor, HSize);
		const float ZoneR = GM ? GM->ZoneRM : 0.f;
		const float R = L.Size();
		const bool bInZone = (ZoneR > 0.f) && (R + 0.5f * HullLenM <= ZoneR);
		// 🔴 段 3（批評の後）: 判定は中心の線では決めない（穴の上・遮蔽の脇を通る）= 落差 ≈ 床板 − 内部の床・着地した床の高さ（足元の標本）= 内部の床 ± 0.3m
		const float LandFloorM = Move->LandFloorZCm / M2Cm;
		const bool bDropOk = bHatch && Move->LastDropM >= 0.9f * (HZTop - HZFloor);
		const bool bFloorOk = bHatch && FMath::Abs(LandFloorM - HZFloor) <= 0.3f && !FloorWhat.Contains(TEXT("COVER"));
		LastFallVerdict = !bHatch ? TEXT("🔴 落とし口の外から落ちた") : ((bInZone && bFloorOk && bDropOk) ? TEXT("✅ 内部の床") : TEXT("🔴 内部の床の外"));''', name="p1")
s = rep(s, '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地 %s ｜ 落差 %.1fm・%.2f 秒 ｜ 着地 (%.2f, %.2f) r %.1fm（内部の半径 %.0f・機体の半長 %.1f）・床の高さ %.2fm（内部の床 %.2f）・床 %s ｜ 落とし口から水平に %.1fm ｜ 縦の速さ %.1f m/s・水平の速さ %.1f → %.1f m/s ｜ 落ちている間の壁 %d 回（%s）｜ %s"),
		       *GetName(), Move->LastDropM, Move->LastDropSec, L.X, L.Y, R, ZoneR, 0.5f * HullLenM, FloorZM, bHatch ? HZFloor : 0.f, *FloorWhat,''',
        '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地 %s ｜ 落差 %.1fm（床板 − 内部の床 %.1f の 0.9 倍以上）・%.2f 秒 ｜ 着地 (%.2f, %.2f) r %.1fm（内部の半径 %.0f・機体の半長 %.1f）・着地した床 %.2fm（内部の床 %.2f ± 0.3）・真下の線 %.2fm %s ｜ 落とし口から水平に %.1fm ｜ 縦の速さ %.1f m/s・水平の速さ %.1f → %.1f m/s ｜ 落ちている間の壁 %d 回（%s）｜ %s"),
		       *GetName(), Move->LastDropM, bHatch ? HZTop - HZFloor : 0.f, Move->LastDropSec, L.X, L.Y, R, ZoneR, 0.5f * HullLenM, LandFloorM, bHatch ? HZFloor : 0.f, FloorZM, *FloorWhat,''', name="p2")
s = rep(s, '''	if (FallPostT > 0.f)
	{
		FallPostT -= Dt;''', '''	if (Move->LipReturns != FallLipSeen)
	{
		FallLipSeen = Move->LipReturns;
		const FVector2D Q = MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 縁へ戻った %s ｜ 落差 %.2fm（%.1fm 未満 = 降下に数えない）・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 支えられた刻み %d"),
		       *GetName(), Move->LastLipM, 1.0f, Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallBlockedSub);
		FallPostT = 1.0f;
		FallPostXY = Q;
		FallPostWall0 = Move->WallHits;
	}
	if (Move->bDropping && Move->FallBlockedSub >= 10 && FallBlockLogged == 0)
	{
		// 🔴 段 3 の計器: 降下の途中なのに 0.2 秒ぶん下へ進めない = 何に支えられているか
		FallBlockLogged = 1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ちる途中で支えられている %s ｜ 支えた物 %s・面の上向き %.2f ｜ 機体の高さ %.2fm・中心の床の標本 %.2fm（標本 %d/9）= %s ｜ 落ちている秒 %.2f・積んだ縦の速さ %.1f m/s ｜ xgear.CCAirSupport %d"),
		       *GetName(), *Move->FallBlockWhat, Move->FallBlockNz, Move->FallBlockZCm / M2Cm, Move->FallBlockFloorZCm / M2Cm, Move->FallBlockSamples,
		       (Move->FallBlockZCm - Move->FallBlockFloorZCm) / M2Cm > 1.5f ? TEXT("穴（床は下）") : TEXT("床板（足元に床）"),
		       Move->DropT, -Move->FallVzPublic() / M2Cm, UXGearCCMovement::AirSupport());
	}
	if (FallPostT > 0.f)
	{
		FallPostT -= Dt;''', name="p3")
wr(P, s, crlf)

# FallVz は動きの中の非公開の値 = 読み口を足す
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	static int32 AirSupport();''', '''	float FallVzPublic() const { return FallVz; }
	static int32 AirSupport();''', name="mh3")
wr(P, s, crlf)

# ================================================================ GameMode: 行列の作り直し
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''		bool bBoost = false, bExpectDrop = true;
		int32 Hatch = -1;
	};''', '''		bool bBoost = false, bExpectDrop = true, bKeys = false;
		int32 Hatch = -1;
		FString Code;                 // ASCII の札（xgear.CCHatchRigOnly で絞る）
		float LipMin = 0.f, LipMax = 999.f;   // 縁を越えたときの速さの帯（外れ = 未測定）
	};''', name="g0")
s = rep(s, '''	int32 HatchTi = 0, HatchWay = 0, HatchPhase = 0, HatchDrop0 = 0, HatchFall0 = 0, HatchWall0 = 0, HatchOk = 0, HatchNg = 0, HatchBridge0 = -1;''',
        '''	int32 HatchTi = 0, HatchWay = 0, HatchPhase = 0, HatchDrop0 = 0, HatchFall0 = 0, HatchWall0 = 0, HatchOk = 0, HatchNg = 0, HatchNa = 0, HatchBridge0 = -1, HatchLip0 = 0;''', name="g1")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
i0 = s.index("// ════ 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17 = xgear.CCRig 17・盤面 B）════\n")
i1 = s.index("void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n")
s = s[:i0] + io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p32_hatchrig.cpp.txt"), encoding="utf-8").read() + s[i1:]
wr(P, s, crlf)
print("ok")
