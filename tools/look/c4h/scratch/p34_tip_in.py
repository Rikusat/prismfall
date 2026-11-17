# -*- coding: utf-8 -*-
# C-4H 段 3 p34: 縁へ滑り落ちる（tip-in）
#   実走の名指し（h_d_out・h_m_f1a1s1b）: 箱の船体は傾かないので、中心（重心）が穴の上でも、縁の床板に船体の一部が載ると落ちない
#   （外向きの斜め = 台の横の縁の壁と穴の縁の間に挟まる / ゆっくり = 縁に載ったまま止まる）。実物なら重心が穴の上 = 傾いて落ちる。
#   決まり: 降下の途中で支えられ、中心の床の標本が穴の底（1.5m より下）で、船体の下に縁の床板の標本がある = 縁から中心への向きへ
#   水平の速さを xgear.CCTipMps（既定 3 m/s）以上にする。その間は宙のまま（地上の式で消さない）。中心が床の上で支えられているとき（穴でない）は
#   前のまま xgear.CCAirSupport = 地上の式（推す・曲がる）
#   （p33 = 行列のリグの人の抜け方・ブーストの助走・車線の帯 = その場で当てた。台本は p33_rig_escape.py に控えた）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	struct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; int32 NHeld = 0; };   // NHeld = 落とし口の縁で面の高さを置いた標本の数''',
        '''	struct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; int32 NHeld = 0; FVector RimDirW = FVector::ZeroVector; int32 NRim = 0; };   // NHeld = 落とし口の縁で面の高さを置いた標本の数・🔴 段 3: RimDirW = 縁（中心より高い床板の標本）から中心への向き''', name="h1")
s = rep(s, '''	bool bFallSupported = false;   // 直前の刻みで支えられていた（xgear.CCAirSupport 1 = この間は宙ではない）''',
        '''	bool bFallSupported = false;   // 直前の刻みで支えられていた（xgear.CCAirSupport 1 = この間は宙ではない）
	bool bFallTipping = false;     // 🔴 段 3: 中心が穴の上なのに縁に支えられている = 縁から穴へ滑り落ちている
	int32 FallTipSub = 0;          // この降下の中で縁から押した刻み
	FVector LastRimDirW = FVector::ZeroVector;
	int32 LastNRim = 0;''', name="h2")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''static int32 GXGearCCAirRule = 0;''', '''static float GXGearCCTipMps = 3.f;
static FAutoConsoleVariableRef CVarXGearCCTipMps(TEXT("xgear.CCTipMps"), GXGearCCTipMps,
	TEXT("CC 縁へ滑り落ちる（C-4H 段 3）: 降下の途中で中心が穴の上なのに縁に支えられているとき、縁から穴へ向かう水平の速さの下限 m/s（既定 3・0 = しない）"));
static int32 GXGearCCAirRule = 0;''', name="m0")
s = rep(s, '''	const float Ref = Ok[1][1] ? Z[1][1] : (C.Z - HalfHeightCm - HoverCm());''', '''	const float Ref = Ok[1][1] ? Z[1][1] : (C.Z - HalfHeightCm - HoverCm());
	// 🔴 段 3: 縁（支え）の標本 = 中心の床より高く（中心の床 + StepMax より上）、船体の中心より低い床（穴の縁の床板）。向き = 縁から中心へ
	{
		FVector Sum = FVector::ZeroVector;
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (Ok[i][j] && Z[i][j] > Ref + Step && Z[i][j] <= C.Z)
				{
					Sum -= Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
					++Out.NRim;
				}
			}
		}
		Out.RimDirW = FVector(Sum.X, Sum.Y, 0.f).GetSafeNormal();
	}''', name="m1")
s = rep(s, '''		FloorSamplesHit = F.NHit;''', '''		FloorSamplesHit = F.NHit;
		LastRimDirW = F.RimDirW;
		LastNRim = F.NRim;''', name="m2")
s = rep(s, '''	FallBlockedSub = 0;
	FallBlockWhat.Reset();
	bFallSupported = false;
}''', '''	FallBlockedSub = 0;
	FallBlockWhat.Reset();
	bFallSupported = false;
	bFallTipping = false;
	FallTipSub = 0;
}''', name="m3")
s = rep(s, '''	const bool bAir = bDropping && GXGearCCAirRule == 1 && !(GXGearCCAirSupport != 0 && bFallSupported);''',
        '''	const bool bAir = bDropping && GXGearCCAirRule == 1 && !(GXGearCCAirSupport != 0 && bFallSupported && !bFallTipping);   // 🔴 縁から滑り落ちている間は宙のまま''', name="m4")
s = rep(s, '''		bFallSupported = bBlocked;
	}
	Velocity.Z = 0.f;
}
''', '''		bFallSupported = bBlocked;
		// 🔴 段 3: 縁へ滑り落ちる = 中心（重心）が穴の上なのに縁に支えられている（箱の船体は傾かない = 傾いて落ちる代わり）
		bFallTipping = bBlocked && GXGearCCTipMps > 0.f && LastNRim > 0 && (Cur.Z - FloorZCm) > 150.f;
		if (bFallTipping)
		{
			const float Along = FVector::DotProduct(Velocity, LastRimDirW);
			const float Want = GXGearCCTipMps * M2Cm;
			if (Along < Want) { Velocity += LastRimDirW * (Want - Along); }
			++FallTipSub;
		}
	}
	Velocity.Z = 0.f;
}
''', name="m5")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ちる途中で支えられている %s ｜ 支えた物 %s・面の上向き %.2f ｜ 機体の高さ %.2fm・中心の床の標本 %.2fm（標本 %d/9）= %s ｜ 落ちている秒 %.2f・積んだ縦の速さ %.1f m/s ｜ xgear.CCAirSupport %d"),''',
        '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ちる途中で支えられている %s ｜ 支えた物 %s・面の上向き %.2f ｜ 機体の高さ %.2fm・中心の床の標本 %.2fm（標本 %d/9）= %s ｜ 落ちている秒 %.2f・積んだ縦の速さ %.1f m/s ｜ xgear.CCAirSupport %d・縁から穴へ押した刻み %d"),''', name="p1")
s = rep(s, '''		       Move->DropT, -Move->FallVzPublic() / M2Cm, UXGearCCMovement::AirSupport());''',
        '''		       Move->DropT, -Move->FallVzPublic() / M2Cm, UXGearCCMovement::AirSupport(), Move->FallTipSub);''', name="p2")
s = rep(s, '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 縁へ戻った %s ｜ 落差 %.2fm（%.1fm 未満 = 降下に数えない）・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 支えられた刻み %d"),
		       *GetName(), Move->LastLipM, 1.0f, Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallBlockedSub);''',
        '''		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 縁へ戻った %s ｜ 落差 %.2fm（%.1fm 未満 = 降下に数えない）・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 支えられた刻み %d・縁から穴へ押した刻み %d"),
		       *GetName(), Move->LastLipM, 1.0f, Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallBlockedSub, Move->FallTipSub);''', name="p3")
wr(P, s, crlf)
print("ok")
