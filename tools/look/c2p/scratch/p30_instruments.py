# -*- coding: utf-8 -*-
# C-2P: bot の動き（古い移動の道・AvoidDir）を build18 の姿へ戻した上で、計測の口だけを足す
#   = [BOT-STUCK]（進まない bot の証人）・機体ごとの掃引の費用（xgear.GTProbe 1）・最後の掃引の結果・[BOT-MAP]（xgear.BotStuckMap 1）
import io
D = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"


def rw(name, pairs):
    p = D + name
    s = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    for a, b in pairs:
        a = a.replace("\n", nl)
        b = b.replace("\n", nl)
        assert s.count(a) == 1, (name, a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", name)


rw("XGearMovementComponent.h", [(
"""	FVector BlockNormal = FVector::ZeroVector;
""",
"""	FVector BlockNormal = FVector::ZeroVector;
	// 🔴 C-2P 計測の口: 機体ごとの掃引の費用（xgear.GTProbe 1 のときだけ足す）・最後の掃引の結果（めり込みで始まったか・当たった形・法線・深さ）。
	//   bot の頭の [BOT-STUCK]（進まない bot の証人）が読んで 0 に戻す。動きは変えない
	double GTMoveSec = 0.0;
	int32 GTMoveN = 0;
	bool bLastBlock = false, bLastPen = false;
	FVector LastHitN = FVector::ZeroVector;
	float LastPenDepth = 0.f, LastHitTime = 1.f;
	TWeakObjectPtr<class UPrimitiveComponent> LastHitComp;
	float PenSec = 0.f;
	int32 PenFrames = 0, BlockFrames = 0, MoveFrames = 0;
""")])

rw("XGearMovementComponent.cpp", [(
"""		XGEAR_GT_SCOPE("Move.Legacy.SafeMove");
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
	}
	if (XGearGT::GOn != 0 && Hit.IsValidBlockingHit()) { XGearGT::NoteHit(TEXT("bot"), Hit); }
""",
"""		XGEAR_GT_SCOPE("Move.Legacy.SafeMove");
		const double GT0 = (XGearGT::GOn != 0) ? FPlatformTime::Seconds() : 0.0;
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
		if (XGearGT::GOn != 0) { GTMoveSec += FPlatformTime::Seconds() - GT0; ++GTMoveN; }
	}
	if (XGearGT::GOn != 0 && Hit.IsValidBlockingHit()) { XGearGT::NoteHit(TEXT("bot"), Hit); }
	// 🔴 C-2P 計測の口: 最後の掃引の結果を覚える（[BOT-STUCK] が読む）。🔴 めり込みで始まった掃引は IsValidBlockingHit が偽 =
	//   上の NoteHit にも、下の「押し付けられている秒」にも入らない（[GTPROBE-HIT] の「始まりでめり込み」が bot では常に 0 だった理由）
	bLastBlock = Hit.bBlockingHit; bLastPen = Hit.bStartPenetrating;
	++MoveFrames;
	if (Hit.bBlockingHit)
	{
		++BlockFrames;
		LastHitN = Hit.Normal; LastPenDepth = Hit.PenetrationDepth; LastHitTime = Hit.Time; LastHitComp = Hit.GetComponent();
	}
	if (Hit.bStartPenetrating) { PenSec += DeltaTime; ++PenFrames; } else { PenSec = 0.f; }
""")])

rw("XGearBotBrain.h", [(
"""	double PressedSec = 0.0;     // 掃引が止められていた秒の合計（避けている間も含む = 押し付けられていた総量）
""",
"""	double PressedSec = 0.0;     // 掃引が止められていた秒の合計（避けている間も含む = 押し付けられていた総量）
	// 🔴 C-2P: 進まない bot の証人（[BOT-STUCK]）= 10 秒で 3m 進まなければ、位置・周りの 8 方位の形・入力の向き・掃引の結果と費用を 1 行
	FVector StuckRef = FVector::ZeroVector, StuckStart = FVector::ZeroVector;
	float StuckT = 0.f;
	bool bStuckInit = false;
	int32 StuckWhisk0 = 0, StuckAvoid0 = 0, StuckN = 0;
	FVector DbgWant = FVector::ZeroVector, DbgWantA = FVector::ZeroVector;
""")])

rw("XGearBotBrain.cpp", [(
"""	const FVector WantA = AvoidDir(P, Want, Dt);
	if (!GXGearBotHuman)
""",
"""	const FVector WantA = AvoidDir(P, Want, Dt);
	DbgWant = Want; DbgWantA = WantA;
	if (!GXGearBotHuman)
"""), (
"""static int32 GXGearBotAvoidTris = 3000;
""",
"""static int32 GXGearBotStuckMap = 0;
static FAutoConsoleVariableRef CVarXGearBotStuckMap(TEXT("xgear.BotStuckMap"), GXGearBotStuckMap,
	TEXT("C-2P 計測の口: 1 = bot の進まない窓の 1 回目に、周り 30 × 30m の地図（当たりの球が置けるか・床の高さ）を [BOT-MAP] に出す（既定 0）"), ECVF_Cheat);
static int32 GXGearBotAvoidTris = 3000;
"""), (
"""			UE_LOG(LogTemp, Warning, TEXT("[BOT-AVOID] t=%.0f %s: 先に見て離れた %d 回（線を引いた %d 回）・押し付けられてから避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）/ xgear.BotAvoid %d"),
			       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), WhiskN, WhiskProbeN, AvoidN, PressedSec, GXGearBotAvoid);   // SESSIONTIME-OK: witness line time stamp only (match only)
""",
"""			UE_LOG(LogTemp, Warning, TEXT("[BOT-AVOID] t=%.0f %s: 先に見て離れた %d 回（線を引いた %d 回）・押し付けられてから避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）・進まない窓 %d 回（累計）/ xgear.BotAvoid %d"),
			       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), WhiskN, WhiskProbeN, AvoidN, PressedSec, StuckN, GXGearBotAvoid);   // SESSIONTIME-OK: witness line time stamp only (match only)
"""), (
"""	if (bAgentMode)
	{
		// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動
""",
"""	// 🔴 C-2P: 進まない bot の証人。10 秒で 3m 進まなければ 1 行（位置・周りの形・入力の向き・避けた回数・掃引の結果と費用）。動きは変えない
	//   由来 = bot の 1 機目が結晶の輪の内側に出撃して出られず、試合の半分以上めり込みから抜け出す計算を回していた（本試合の重いランの正体）のを、
	//   既定のログのどの行も言っていなかった
	{
		if (!bStuckInit) { bStuckInit = true; StuckRef = P->GetActorLocation(); StuckStart = StuckRef; StuckWhisk0 = WhiskN; StuckAvoid0 = AvoidN; }
		StuckT += DeltaTime;
		if (StuckT >= 10.f)
		{
			StuckT = 0.f;
			const FVector Now = P->GetActorLocation();
			const float MovedM = float(FVector::Dist2D(Now, StuckRef)) / 100.f;
			UXGearMovementComponent* MCs = P->GetXGearMovement();
			const double CallMs = (MCs && MCs->GTMoveN > 0) ? 1000.0 * MCs->GTMoveSec / MCs->GTMoveN : -1.0;
			FString HitS = TEXT("—");
			if (MCs)
			{
				const UStaticMeshComponent* Ch = Cast<UStaticMeshComponent>(MCs->LastHitComp.Get());
				const UStaticMesh* SMh = Ch ? Ch->GetStaticMesh() : nullptr;
				HitS = FString::Printf(TEXT("この 10 秒の掃引 %d 回: 当たった %d 回・めり込みで始まった %d 回（続いて %.1f 秒）｜ 最後に当たった形 %s・法線 (%.2f, %.2f, %.2f)・深さ %.1fcm・進めた割合 %.2f"),
				                       MCs->MoveFrames, MCs->BlockFrames, MCs->PenFrames, MCs->PenSec,
				                       SMh ? *SMh->GetName() : (MCs->LastHitComp.IsValid() && MCs->LastHitComp->GetOwner() ? *MCs->LastHitComp->GetOwner()->GetName() : TEXT("—")),
				                       MCs->LastHitN.X, MCs->LastHitN.Y, MCs->LastHitN.Z, MCs->LastPenDepth, MCs->LastHitTime);
				MCs->MoveFrames = 0; MCs->BlockFrames = 0; MCs->PenFrames = 0;
				MCs->GTMoveSec = 0.0; MCs->GTMoveN = 0;
			}
			if (MovedM < 3.f && !P->bSessionFrozen)
			{
				++StuckN;
				FString Around;
				if (UWorld* Ws = P->GetWorld())
				{
					FCollisionQueryParams QPs(SCENE_QUERY_STAT(XGearBotStuck), false, P);
					const FCollisionObjectQueryParams Objs(ECC_WorldStatic);
					for (int32 K = 0; K < 8; ++K)
					{
						const FVector Dir = FVector::ForwardVector.RotateAngleAxis(45.f * K, FVector::UpVector);
						FHitResult Hs;
						if (Ws->LineTraceSingleByObjectType(Hs, Now, Now + Dir * 1200.f, Objs, QPs))
						{
							const UStaticMeshComponent* Cs = Cast<UStaticMeshComponent>(Hs.GetComponent());
							const UStaticMesh* SMs = Cs ? Cs->GetStaticMesh() : nullptr;
							Around += FString::Printf(TEXT(" %d°=%s %.1fm%s"), 45 * K,
							                          SMs ? *SMs->GetName() : (Hs.GetActor() ? *Hs.GetActor()->GetName() : TEXT("?")),
							                          Hs.Distance / 100.f, XGearBotIsHeavyShape(Hs) ? TEXT("（重い形）") : TEXT(""));
						}
						else
						{
							Around += FString::Printf(TEXT(" %d°=— "), 45 * K);
						}
					}
					FHitResult Hd;
					if (Ws->LineTraceSingleByObjectType(Hd, Now + FVector(0, 0, 50.f), Now - FVector(0, 0, 600.f), Objs, QPs))
					{
						const UStaticMeshComponent* Cd = Cast<UStaticMeshComponent>(Hd.GetComponent());
						const UStaticMesh* SMd = Cd ? Cd->GetStaticMesh() : nullptr;
						Around += FString::Printf(TEXT(" ｜ 足元=%s %.2fm%s"), SMd ? *SMd->GetName() : (Hd.GetActor() ? *Hd.GetActor()->GetName() : TEXT("?")),
						                          (Hd.Distance - 50.f) / 100.f, XGearBotIsHeavyShape(Hd) ? TEXT("（重い形）") : TEXT(""));
					}
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[BOT-STUCK] t=%.0f %s: 10 秒で %.1fm しか進んでいない（%d 回目）｜ 位置 (%.1f, %.1f, %.2f)m・出撃点 (%.1f, %.1f)m・速さ %.1f m/s・掃引が止められて %.1f 秒 ｜ 入力の向き 元 (%.2f, %.2f) → 避けた後 (%.2f, %.2f) ｜ この 10 秒: 先に見て離れた %d 回・押し付けられて避けた %d 回 ｜ 掃引 1 回 %s ｜ %s ｜ 周り 12m:%s"),
				       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), MovedM, StuckN,   // SESSIONTIME-OK: witness line time stamp only (match only)
				       Now.X / 100.f, Now.Y / 100.f, Now.Z / 100.f, StuckStart.X / 100.f, StuckStart.Y / 100.f, float(P->GetVelocity().Size2D()) / 100.f, MCs ? MCs->BlockedSec : -1.f,
				       DbgWant.X, DbgWant.Y, DbgWantA.X, DbgWantA.Y, WhiskN - StuckWhisk0, AvoidN - StuckAvoid0,
				       CallMs >= 0.0 ? *FString::Printf(TEXT("%.3f ms"), CallMs) : TEXT("未測定（xgear.GTProbe 1 で測る）"), *HitS, *Around);
				// 計測の口（xgear.BotStuckMap 1）: 進まない窓の 1 回目に、周り 30 × 30m の「当たりの球が置けるか」と床の高さの地図を出す
				if (GXGearBotStuckMap != 0 && StuckN == 1)
				{
					if (UWorld* Wm = P->GetWorld())
					{
						const float R = P->GetSimpleCollisionRadius();
						FCollisionQueryParams QPm(SCENE_QUERY_STAT(XGearBotMap), false, P);
						const FCollisionObjectQueryParams Objm(ECC_WorldStatic);
						FHitResult Hf;
						const float BaseZ = Wm->LineTraceSingleByObjectType(Hf, Now + FVector(0, 0, 30.f), Now - FVector(0, 0, 800.f), Objm, QPm) ? float(Hf.ImpactPoint.Z) : float(Now.Z) - R - 15.f;
						UE_LOG(LogTemp, Warning, TEXT("[BOT-MAP] %s 位置 (%.1f, %.1f)m・球の半径 %.2fm・足元の床 z %.2fm・出撃点 (%.1f, %.1f)m ｜ 行 = y（北が上）・列 = x（1m 刻み・中心 = 機体）｜ 左の地図: # = 球が置けない / . = 置ける / @ = 機体 ｜ 右の地図: 床の高さ（足元からの dm・0〜9・+ = 1m 以上・- = 下）"),
						       *P->GetName(), Now.X / 100.f, Now.Y / 100.f, R / 100.f, BaseZ / 100.f, StuckStart.X / 100.f, StuckStart.Y / 100.f);
						for (int32 Iy = 15; Iy >= -15; --Iy)
						{
							FString RowA, RowB;
							for (int32 Ix = -15; Ix <= 15; ++Ix)
							{
								const FVector Cc(Now.X + Ix * 100.f, Now.Y + Iy * 100.f, Now.Z);
								FHitResult Hc2;
								float Fz = BaseZ;
								if (Wm->LineTraceSingleByObjectType(Hc2, Cc + FVector(0, 0, 30.f), Cc - FVector(0, 0, 800.f), Objm, QPm)) { Fz = float(Hc2.ImpactPoint.Z); }
								const FVector Sp(Cc.X, Cc.Y, Fz + 15.f + R);
								const bool bBlk = Wm->OverlapAnyTestByObjectType(Sp, FQuat::Identity, Objm, FCollisionShape::MakeSphere(R), QPm);
								RowA += (Ix == 0 && Iy == 0) ? TEXT("@") : (bBlk ? TEXT("#") : TEXT("."));
								const int32 Dm = FMath::RoundToInt((Fz - BaseZ) / 10.f);
								RowB += (Dm < 0) ? TEXT("-") : (Dm > 9 ? TEXT("+") : *FString::FromInt(Dm));
							}
							UE_LOG(LogTemp, Warning, TEXT("[BOT-MAP] y%+03d %s  %s"), Iy, *RowA, *RowB);
						}
					}
				}
			}
			else if (CallMs >= 0.0 && XGearGT::GOn != 0)
			{
				UE_LOG(LogTemp, Log, TEXT("[BOT-MOVE] t=%.0f %s: 10 秒で %.1fm ｜ 位置 (%.1f, %.1f)m ｜ 掃引 1 回 %.3f ms"),
				       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), MovedM, Now.X / 100.f, Now.Y / 100.f, CallMs);   // SESSIONTIME-OK: witness line time stamp only (match only)
			}
			StuckRef = Now; StuckWhisk0 = WhiskN; StuckAvoid0 = AvoidN;
		}
	}
	if (bAgentMode)
	{
		// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動
""")])
