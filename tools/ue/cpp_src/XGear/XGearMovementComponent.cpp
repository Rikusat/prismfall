#include "XGearMovementComponent.h"
#include "XGearGTProbe.h"
#include "XGearData.h"   // 🔴 v130 docs/56 §4

#include "Components/CapsuleComponent.h"
#include "GameFramework/Pawn.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

static int32 GXGearHndBenchMv = 0;
static FAutoConsoleVariableRef CVarXGearHndBenchMv(
	TEXT("xgear.HndBenchMv"), GXGearHndBenchMv,
	TEXT("internal: movement-side [BENCH] logging (set together with xgear.HndBench)"));

UXGearMovementComponent::UXGearMovementComponent()
{
	// FloatingPawnMovement 側の加速モデルは使わない（TickComponent を置換）が、
	// 速度上限だけはエンジン側の飛行制限にも効くので合わせておく
	MaxSpeed = MoveSpeedMaxMps * M2CM;
}

float UXGearMovementComponent::GroundZ() const
{
	if (!UpdatedComponent)
	{
		return 0.f;
	}
	const FVector From = UpdatedComponent->GetComponentLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearHover), false, GetOwner());
	// v9.1 不具合18: 10m → 50m（field.glb の段差 ±13m + スポーン高度から一発で地面を掴む）
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, MoveGroundTraceM * M2CM),
	                                         ECC_Visibility, Params))
	{
		return Hit.ImpactPoint.Z;
	}
	return 0.f;
}

void UXGearMovementComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                            FActorComponentTickFunction* ThisTickFunction)
{
	XGEAR_GT_SCOPE("MovementComponent.TickComponent");
	// 🔴 UFloatingPawnMovement の加速モデル（Acceleration/Deceleration）は通さず、
	//    docs/02 §1c.1 の式で置換する。基底の Tick は UPawnMovementComponent まで。
	{
		XGEAR_GT_SCOPE("Move.BaseTick");
		UPawnMovementComponent::TickComponent(DeltaTime, TickType, ThisTickFunction);
	}
	if (!PawnOwner || !UpdatedComponent || ShouldSkipUpdate(DeltaTime))
	{
		return;
	}

	// 🔴 NaN 事故対応（2026-08-14 D-3 実測）: ヒッチで dt が跳ねると高度 PD が発散する。
	// ①dt をクランプ ②位置/速度の NaN・逸脱は検知してリセット（発散の伝播を断つ）
	DeltaTime = FMath::Min(DeltaTime, MaxSimDt);

	const FVector Loc = UpdatedComponent->GetComponentLocation();
	const bool bBadLoc = Loc.ContainsNaN()
		|| FMath::Abs(Loc.Z) > 1000.f * M2CM
		|| Loc.SizeSquared2D() > FMath::Square(2000.f * M2CM);
	if (Velocity.ContainsNaN() || bBadLoc)
	{
		extern int32 GXGearNaNResetCount;
		++GXGearNaNResetCount;
		UE_LOG(LogTemp, Warning,
		       TEXT("XGearMovement: NaN/逸脱を検知しリセット actor=%s loc=%s vel=%s (累計 %d)"),
		       *PawnOwner->GetName(), *Loc.ToString(), *Velocity.ToString(), GXGearNaNResetCount);
		Velocity = FVector::ZeroVector;
		// v3: 復帰先は分散リング（同一点に重ねると同心カプセルの接触法線が退化し NaN を再生産する）
		FVector ResetLoc(0.f, 0.f, 150.f);
		if (const AXGearPawn* GearPawn = Cast<AXGearPawn>(PawnOwner))
		{
			ResetLoc = GearPawn->ScatterResetLocation();
		}
		UpdatedComponent->SetWorldLocation(ResetLoc, false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}

	// D-3: クライアントの受信側（他者の機体）は dead reckoning のみ —
	// 受信スナップ間を最後に受け取った速度で外挿する（位置スナップは ReplicatedMovement が上書き）。
	// FloatingPawnMovement 系にはエンジン側の平滑化がないため、この最小補間を自前で持つ。
	if (PawnOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		Velocity = PawnOwner->GetReplicatedMovement().LinearVelocity;
		FHitResult ProxyHit;
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, ProxyHit);
		UpdateComponentVelocity();
		return;
	}

	// docs/18 v2（bHandlingV2）: 車両相対の縦横力学へ分岐（VSlice/V0 は従来経路のまま）
	if (AXGearPawn* GearPawn = Cast<AXGearPawn>(PawnOwner); GearPawn && GearPawn->bHandlingV2)
	{
		TickHandlingV2(GearPawn, DeltaTime);
		TickStopWatch(DeltaTime);   // v62-8 §4: 接触の 0.25s 後の残速度を判定（分岐の外 = 必ず通る）
		return;
	}

	const FVector Input = ConsumeInputVector().GetClampedToMaxSize(1.f);
	FVector V = Velocity;

	// 加速: a = thrust × dir（§1c.1）
	V += Input * (ThrustMps2 * M2CM) * DeltaTime;

	// 抗力: v -= v × hover_drag × dt（摩擦ではない。水平成分のみ）
	const float Drag = FMath::Clamp(HoverDrag * DeltaTime, 0.f, 1.f);
	V.X *= (1.f - Drag);
	V.Y *= (1.f - Drag);

	// 速度上限（水平のみ。§1c.1）
	FVector H(V.X, V.Y, 0.f);
	const float MaxCms = MoveSpeedMaxMps * M2CM;
	if (H.SizeSquared() > FMath::Square(MaxCms))
	{
		H = H.GetSafeNormal() * MaxCms;
		V.X = H.X;
		V.Y = H.Y;
	}

	ApplyHoverZ(DeltaTime, V);

	// 絶対上限（ノックバック多重加算・想定外の発散の最終防壁）
	V = V.GetClampedToMaxSize(SpeedHardCapMps * M2CM);

	// 非正規化数フラッシュ: 指数減衰で 1e-38 級まで縮んだ速度を明示的に 0 にする（v3・仮説 A-1 の遮断）
	if (V.SizeSquared() < 1e-6f)
	{
		V = FVector::ZeroVector;
	}

	Velocity = V;

	FHitResult Hit;
	{
		XGEAR_GT_SCOPE("Move.Legacy.SafeMove");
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
	// 🔴 C-2P: 押し付けられている秒（壁の面 = 法線の上向きが小さい当たりだけ。床・坂は数えない）。0.3 秒 当たらなければ 0 へ
	if (Hit.IsValidBlockingHit() && Hit.Normal.Z < 0.7f)
	{
		BlockedSec += DeltaTime;
		BlockClearSec = 0.f;
		BlockNormal = Hit.Normal;
	}
	else
	{
		BlockClearSec += DeltaTime;
		if (BlockClearSec > 0.3f) { BlockedSec = 0.f; }
	}
	if (Hit.IsValidBlockingHit())
	{
		XGEAR_GT_SCOPE("Move.Legacy.Slide");
		SlideAlongSurface(Velocity * DeltaTime, 1.f - Hit.Time, Hit.Normal, Hit, true);
		Velocity = FVector::VectorPlaneProject(Velocity, Hit.Normal);
	}
	UpdateComponentVelocity();
}

float UXGearMovementComponent::GroundZSloped(const FVector& V) const
{
	XGEAR_GT_SCOPE("Move.GroundZSloped");
	// F-2 登坂（docs/25 §6e 実測で確立）: 中心点の接地だけだと登坂中にカプセル前端が
	// 斜面へ食い込み、スライド上昇と PD 押し下げが膠着する（3s で数 cm のジッタ = 塔プローブ）。
	// 進行方向 (R + HND_SlopeProbeM) 先の地面も見て高い方を採用。持ち上げ量は
	// プローブ距離 × tan35° でクランプ = 走行可能勾配の定義。平地では恒等（VSlice/V0 不変）。
	const float G = GroundZ();
	const FVector H(V.X, V.Y, 0.f);
	if (HND_SlopeProbeM <= 0.f || !UpdatedComponent
	    || H.SizeSquared() < FMath::Square(0.5f * M2CM))
	{
		return G;   // 停止中は中心のみ（その場旋回で壁面を拾わない）
	}
	float R = 0.f;
	if (const UCapsuleComponent* Cap = Cast<UCapsuleComponent>(UpdatedComponent))
	{
		R = Cap->GetScaledCapsuleRadius();
	}
	// 🔴 v49 §1（不具合55 の真因是正）: 固定プローブ距離はブースト 16m/s で持ち上げが間に合わず、
	//   カプセルが field.glb の段差面に正面衝突していた（[STEP] 実測 = F1_TERRAIN 高さ 0.3m 帯）。
	//   ブースト中は**速度比例のルックアヘッド**（v × 0.30s）で TargetZ を先に立ち上げる。
	// v49 §1 追補3: アシストは**速度ゲート**（ブースト or >8m/s）。枯渇の瞬間に地形寛容が
	//   崖のように切れて「頂上滑走 → 谷へ急落 → 研ぎ」となる縁を塞ぐ
	bool bBoost = H.Size() > 8.f * M2CM;
	if (const AXGearPawn* LaP = Cast<AXGearPawn>(GetOwner()))
	{
		bBoost = bBoost || LaP->IsBoostOn();
	}
	// 🔴 v49 §1 改訂（真因是正・その1）: 1 点プローブは①持ち上げ遅れに加え②**細い尾根は
	//   着地点が尾根の向こう側に落ちて存在ごと見逃す**。ブースト中は v×0.30s まで
	//   **多点サンプル**（3 点）し、最も高い地面を採用 = 尾根を跨がない。
	float LookM = HND_SlopeProbeM;
	if (bBoost)
	{
		LookM = FMath::Max(LookM, (H.Size() / M2CM) * V49::StepLookSec);
	}
	const int32 NSamp = (bBoost && LookM > HND_SlopeProbeM + 0.1f) ? 3 : 1;
	const FVector Dir = H.GetSafeNormal();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearHoverF), false, GetOwner());
	float Best = G;
	for (int32 Si = 0; Si < NSamp; ++Si)
	{
		const float SampM = (NSamp == 1)
			? LookM : FMath::Lerp(HND_SlopeProbeM, LookM, float(Si + 1) / float(NSamp));
		const float Ahead = R + SampM * M2CM;
		const FVector From = UpdatedComponent->GetComponentLocation() + Dir * Ahead;
		FHitResult Hit;
		// 開始高さ +3m: 現在地より少し上から下ろす（螺旋の上巻き ≥8m は拾わない）
		if (GetWorld()->LineTraceSingleByChannel(
				Hit, From + FVector(0, 0, 3.f * M2CM),
				From - FVector(0, 0, MoveGroundTraceM * M2CM), ECC_Visibility, Params))
		{
			// 🔴 v47 §4-1（Ric 指示）: ブースト中は段差乗越え高を拡大（段差で減速しない走り）
			float MaxRise = Ahead * HND_SlopeMaxTan;
			if (bBoost)
			{
				MaxRise = FMath::Max(MaxRise, V47::BoostStepM * M2CM);
			}
			Best = FMath::Max(Best, FMath::Min(Hit.ImpactPoint.Z, G + MaxRise));
		}
	}
	return Best;
}

bool UXGearMovementComponent::CanStepOver(const FHitResult& Hit, float& OutRiseM,
                                          const TCHAR** OutWhy) const
{
	const TCHAR* Dummy = nullptr;
	const TCHAR*& Why = OutWhy ? *OutWhy : Dummy;
	Why = nullptr;
	// v49 §1（真因是正・その2の判定）: 接触した段が乗越え高（BoostStepM + 余裕）以内かを、
	//   **乗越え上限の高さの水平トレース**で判定する。縦プローブは高い壁の裏面をすり抜けて
	//   床を拾い「登れる」と誤認するため使わない。境界壁 XG_WALL・機体/番人（Pawn）は対象外。
	if (Hit.GetActor()
	    && (Hit.GetActor()->ActorHasTag(FName(TEXT("XG_WALL"))) || Hit.GetActor()->IsA<APawn>()))
	{
		Why = Hit.GetActor()->IsA<APawn>() ? TEXT("Pawn") : TEXT("境界壁XG_WALL");
		return false;
	}
	if (Hit.Normal.Z < -0.1f)   // 下向き面（庇）は乗れない
	{
		Why = TEXT("庇（下向き面）");
		return false;
	}
	const FVector HDir = FVector(Velocity.X, Velocity.Y, 0.f).GetSafeNormal();
	if (HDir.IsNearlyZero() || !UpdatedComponent)
	{
		Why = TEXT("水平速度ゼロ");
		return false;
	}
	float R = 35.f;
	if (const UCapsuleComponent* Cap = Cast<UCapsuleComponent>(UpdatedComponent))
	{
		R = Cap->GetScaledCapsuleRadius();
	}
	const float G = GroundZ();
	const float ClearZ = G + (V47::BoostStepM + V49::StepKeepMargM) * M2CM;
	const FVector From(UpdatedComponent->GetComponentLocation().X,
	                   UpdatedComponent->GetComponentLocation().Y, ClearZ);
	FHitResult Blk;
	FCollisionQueryParams TQ(SCENE_QUERY_STAT(XGearStepTop), false, GetOwner());
	if (GetWorld()->LineTraceSingleByChannel(Blk, From, From + HDir * (R + 80.f),
			ECC_Visibility, TQ))
	{
		Why = TEXT("乗越え高で塞がり（段高 > 1.3m or 上も壁）");
		return false;   // 乗越え高でもまだ塞がっている = 段ではなく壁
	}
	OutRiseM = (Hit.ImpactPoint.Z - G) / M2CM;
	return true;
}

void UXGearMovementComponent::ApplyHoverZ(float Dt, FVector& V)
{
	XGEAR_GT_SCOPE("Move.ApplyHoverZ");
	// 高度 PD（v1/v2 共有）: 半陰的減衰 + 誤差クランプ（D-3 NaN 事故対応の確定形）
	float HalfHeight = 0.f;
	if (const UCapsuleComponent* Cap = Cast<UCapsuleComponent>(UpdatedComponent))
	{
		HalfHeight = Cap->GetScaledCapsuleHalfHeight();
	}
	float TargetZ = GroundZSloped(V) + HoverHeightM * M2CM + HalfHeight;
	// 🔴 v47 §4-2（Ric 指示）: ダッシュの浮き（ジャンプ様 + 0.5s ホバー = 包絡は pawn 側）
	if (const AXGearPawn* HovP = Cast<AXGearPawn>(GetOwner()))
	{
		TargetZ += HovP->DashHoverExtraM() * M2CM;
	}
	float ErrZ = FMath::Clamp(TargetZ - UpdatedComponent->GetComponentLocation().Z,
	                          -HoverErrClampM * M2CM, HoverErrClampM * M2CM);
	// v49 §1 追補: ブースト中の下り誤差は弱く追従（波谷へ潜らず山頂を滑走 = 起伏帯の躓き対策）
	if (ErrZ < 0.f)
	{
		const bool bSurf = FVector(V.X, V.Y, 0.f).Size() > 8.f * M2CM;
		const AXGearPawn* SurfP = Cast<AXGearPawn>(GetOwner());
		if (bSurf || (SurfP && SurfP->IsBoostOn()))
		{
			ErrZ *= V49::CrestSinkK;
		}
	}
	V.Z = (V.Z + HoverStiffness * ErrZ * Dt) / (1.f + HoverDamping * Dt);
}

// 🔴 v43 §7 操作感プリセット（docs/43 §7 / **設計 + CFG のみ・既定 0 = 現行不変・Ric 実走選択待ち**）
//   1=A 立ち上がり滑らか（スロットルカーブ γ +0.20 = 出足を線形寄りに）
//   2=B 旋回キビキビ（ヨー応答 ×1.10・横グリップ ×1.15 = 曲がりの回答が速い）
//   3=C 重厚（加速 ×0.88・横グリップ ×1.10 = 重いが KB 後の姿勢復帰が早い）
static int32 GXGearFeelPreset = 0;
static FAutoConsoleVariableRef CVarXGearFeelPreset(
	TEXT("xgear.FeelPreset"), GXGearFeelPreset,
	TEXT("v43 §7: 0=現行（既定・不変）/ 1=A滑らか（γ+0.20）/ 2=Bキビキビ（ヨー×1.10 グリップ×1.15）/ 3=C重厚（加速×0.88 グリップ×1.10）"),
	ECVF_Cheat);

// 🔴 v62-8 §4: ブースト中の段差停止の是正。0 = v62-7 と**画素・数値一致**（A/B の陰性対照）。
//   是正内容は 2 点だけ（XGearTuning.h V62S のコメントに機構を記述）:
//     ① 正面必登の下限 0.05m → -0.05m（最小の段が保護から漏れる穴）
//     ② 地形カロムを**擦過限定**にする（正面はカロムしない = 鏡面反射による速度の逆転を止める）
static int32 GXGearBoostStepFix = 1;
static FAutoConsoleVariableRef CVarXGearBoostStepFix(
	TEXT("xgear.BoostStepFix"), GXGearBoostStepFix,
	TEXT("v62-8 §4: 1=ブースト段差の是正（既定）/ 0=v62-7 挙動（A/B の陰性対照）"), ECVF_Default);

// 🔴 v62-8 §4-③（[STEP-STOP] 実測由来・**既定 OFF**）: 正面必登の門を `bAssist`（ブースト or >8m/s）へ広げる。
//   実測 = 措置別の停止率で **物体反発 4/4 = 100%**、その全てが**ブーストなしの >8m/s**（bot）だった。
//   しかし既定にすると壁反発が **262 → 8 件**（ベンチ実測・97% 減）になり、
//   v9.1 設計変更7「ぶつかっても止まらないエアライド感」の手触りを置き換えてしまう。
//   Ric の申告は「**ブースト中**に止まる」なので、ここを既定で広げるのは申告を超える → [Q] 裁定待ち。
static int32 GXGearFrontalClimbAssist = 0;
static FAutoConsoleVariableRef CVarXGearFrontalClimbAssist(
	TEXT("xgear.FrontalClimbAssist"), GXGearFrontalClimbAssist,
	TEXT("v62-8 §4③: 0=正面必登はブースト時のみ（既定・手触り不変）/ 1=>8m/s でも必登（壁反発が激減）"),
	ECVF_Default);

// 🔴 v62-8 §4 の計器: 接触を控える（プレイヤーかつブースト中のみ = Ric が体感している条件に限る）
void UXGearMovementComponent::NoteContact(const FHitResult& Hit, float EntryMps, float RiseM,
                                          float EntryDeg, const TCHAR* Action)
{
	if (StopWatchT >= 0.f) { return; }   // 直前の計測中は上書きしない（1 接触 1 判定）
	StopWatchT   = 0.f;
	StopEntryMps = EntryMps;
	StopRiseM    = RiseM;
	StopEntryDeg = EntryDeg;
	StopAction   = Action;
	StopWhat     = Hit.GetActor()
		? FString::Printf(TEXT("%s(%s)"), *Hit.GetActor()->GetClass()->GetName(),
		                  *Hit.GetActor()->GetActorNameOrLabel())
		: FString(TEXT("?"));
}

void UXGearMovementComponent::TickStopWatch(float Dt)
{
	XGEAR_GT_SCOPE("MovementComponent.TickStopWatch");
	if (StopWatchT < 0.f) { return; }
	StopWatchT += Dt;
	if (StopWatchT < V62S::StopSampleSec) { return; }
	const float NowMps = Velocity.Size2D() / M2CM;
	const bool bStopped = (NowMps < StopEntryMps * V62S::StopLossK)
		|| (NowMps < V62S::StopAbsMps);
	UE_LOG(LogTemp, Warning,
	       TEXT("[STEP-STOP] %s%s 段高 %.2fm 進入角 %.0f° 措置=%s ｜ 進入 %.1f → %.1fs後 %.1f m/s（×%.2f）%s"),
	       (GetOwner() && Cast<APlayerController>(Cast<APawn>(GetOwner())
	            ? Cast<APawn>(GetOwner())->GetController() : nullptr)) ? TEXT("自機 ") : TEXT("bot "),
	       *StopWhat, StopRiseM, StopEntryDeg, StopAction ? StopAction : TEXT("?"),
	       StopEntryMps, V62S::StopSampleSec, NowMps,
	       StopEntryMps > 0.1f ? NowMps / StopEntryMps : 0.f,
	       bStopped ? TEXT("🔴 止まった") : TEXT("✅ 走り続けた"));
	StopWatchT = -1.f;
}

void UXGearMovementComponent::TickHandlingV2(AXGearPawn* P, float Dt)
{
	XGEAR_GT_SCOPE("MovementComponent.TickHandlingV2");
	// ---- docs/18 §2〜3・§5: 車両相対の縦横力学 ------------------------------------
	const float VMax = P->VMaxEff() * M2CM;
	FVector V = Velocity;
	FVector H(V.X, V.Y, 0.f);
	const float Sp = H.Size();

	// §3.1 ヨー: ω = s·ω0·(1 − k_v·min(|v|/vmax,1))、§3.3 ジャイロ偏向 ±15%
	// v9.1 設計変更6: 低速旋回ボーナス。v9.2: preset 0（v8.1 相当）では無効
	extern bool XGearUseV91Handling();
	const bool bV91 = XGearUseV91Handling();
	const float SpFrac = FMath::Min(Sp / VMax, 1.f);
	float Omega = P->HndSteer * P->Omega0Eff() * (1.f - HND_KV * SpFrac)
		* (1.f + (bV91 ? HND_LowSpdTurnBonus : 0.f) * (1.f - SpFrac));
	// ══════ 🔴 v178 §1c: 回転速度をスロットルに比例させる（Ric 裁定）══════
	//   全開 225 / アイドリング（0.55）で約 124°/s。
	//   🔴 下限を置く。ブレーキでスロットルが落ちたときに**操舵が死なない**こと
	//      （下限が無いと T=0 で ω=0 = 舵が全く効かない状態が作れてしまう）。
	//   🔴 ここで掛ける = `Omega0Eff()` は素のまま。9 機同一ゲートは素の値を測るので、
	//      スロットルで揺れる値をゲートに混ぜない（ゲートが間欠的になるのを防ぐ）。
	//      係数はスロットルだけの関数 = 全機共通なので、同一性は構造的に保たれる。
	//   🔴 `xgear.OmegaThrottle 0` で v177 と一致（1 変数で戻せる）。
	//   🔴 v179 §2a（Ric 裁定）: 比例を**累乗**へ。ω = ω0 × throttle^n。
	//      全開は 1.0^n = 1 なので **225 は不変**。アイドリング 0.55^2.0 ≈ 0.3025 → **68**。
	//      n は CFG（`xgear.OmegaPow`）。1.0 にすれば v178 の線形に戻る。
	extern int32 GXGearOmegaThrottle;
	extern float XGearOmegaThrK(float);
	float ThrK = 1.f;
	if (GXGearOmegaThrottle != 0)
	{
		ThrK = XGearOmegaThrK(P->HndThrottle);
		Omega *= ThrK;
	}
	P->OmegaThrKNow = ThrK;
	P->OmegaEffNow = FMath::Abs(P->Omega0Eff() * ThrK);   // 画面と判定に出す実効値
	if (FMath::Abs(P->HndSteer) > 0.05f)
	{
		const float Gyro = (FMath::Sign(P->HndSteer) == P->SpinDir) ? (1.f + HND_GyroBias)
		                                                            : (1.f - HND_GyroBias);
		Omega *= Gyro;
	}
	if (GXGearFeelPreset == 2) { Omega *= 1.10f; }   // v43 §7 B: 旋回キビキビ（既定 0 = 不変）
	P->AddActorWorldRotation(FRotator(0.f, Omega * Dt, 0.f));
	const FVector Head = P->GetActorForwardVector().GetSafeNormal2D();

	// §2.1 目標速度 v_tgt = t·vmax·g(RPMn)（後退は 0.35 倍）
	// v9.1 設計変更6（Ric 指示 = 初速から速い）: g をベース底上げ形へ —
	// g = GBase + (1−GBase)·r^γ。v9.2: preset 0（v8.1 相当）では GBase=0 = 旧式に一致
	const float GB = bV91 ? HND_GBase : 0.f;
	const float FeelGamma = HND_Gamma + (GXGearFeelPreset == 1 ? 0.20f : 0.f);   // v43 §7 A（既定 0 = 不変）
	const float G = GB + (1.f - GB)
		* FMath::Pow(FMath::Clamp(P->EffRpm(), 0.f, HND_BurstCap), FeelGamma);
	const float T = P->HndThrottle;
	// §2.2 v7.1（設計変更1）: Shift 保持中は前進目標を ×ChargeSpeedCap（持続ブースト。後退には乗せない）
	const float ChargeMul = (P->bHndCharging && T > 0.f) ? HND_ChargeSpeedCap : 1.f;
	const float VTgt = (T >= 0.f ? T * ChargeMul : T * HND_RevRatio) * VMax * G;
	// 速度追従（加速 a_acc / 惰行 2.0 / ブレーキ 6.0）
	const float Fwd = FVector::DotProduct(H, Head) / M2CM;               // m/s（前後符号つき）
	const float TgtMps = VTgt / M2CM;
	float A = HND_ACoast;
	if (P->bHndBrake)
	{
		A = HND_ABrake;
	}
	else if (FMath::Abs(TgtMps) > FMath::Abs(Fwd) && FMath::Abs(T) > 0.05f)
	{
		A = P->AAccEff();
		if (GXGearFeelPreset == 3) { A *= 0.88f; }   // v43 §7 C: 重厚（既定 0 = 不変）
		// v8.1 設計変更4-4: ブースト中は低速からでも急加速（0 → 最高速級 ≈ HND_BoostRampSec）
		if (P->bHndCharging)
		{
			A = FMath::Max(A, P->VMaxEff() * HND_ChargeSpeedCap / HND_BoostRampSec);
		}
	}
	const float NewFwd = FMath::FInterpConstantTo(Fwd, TgtMps, Dt, A);

	// §3.2 グリップ: 縦（機首方向）= 目標追従 / 横 = k_grip /s で独立減衰。
	// 旋回の減速は「横成分の消滅」として現れる（射影を全速度にすると slip 角ぶん毎フレーム
	// 指数減速してしまう — 初回実装の欠陥。縦横分解が docs/18 §3.2 の意図）。
	float KGrip = HND_KGrip;
	if (GXGearFeelPreset == 2) { KGrip *= 1.15f; }        // v43 §7 B（既定 0 = 不変）
	else if (GXGearFeelPreset == 3) { KGrip *= 1.10f; }   // v43 §7 C: 被 KB 後の姿勢復帰を早く
	if (P->bHndDrifting)
	{
		KGrip *= HND_DriftGripMul;
	}
	FVector Lat = H - Head * (Fwd * M2CM);   // 横成分（cm/s）
	Lat *= (1.f - FMath::Clamp(KGrip * Dt, 0.f, 1.f));
	if (P->bHndDrifting)
	{
		// ドリフト: 横は残る（×0.35 減衰）が接地スクラブで總量が削れる（§3.2）
		const float LatSp = Lat.Size();
		if (LatSp > 1.f)
		{
			Lat = Lat.GetSafeNormal() * FMath::Max(0.f, LatSp - HND_DriftScrub * M2CM * Dt);
		}
	}
	H = Head * (NewFwd * M2CM) + Lat;        // 後退は NewFwd の符号がそのまま逆走になる

	// §4.1 Dash インパルス（0.30s で +6 m/s・上限 vmax×1.35）
	const bool bDashing = P->DashBoostT > 0.f;
	if (bDashing)
	{
		// 🔴 v130 §2: 窓の**開始**を捉える（前フレームが非ダッシュ = 窓が開いた）
		if (P->DashWinT <= 0.f)
		{
			P->DashWinV0 = H.Size() / M2CM;
			P->DashWinDist = 0.f;
			P->DashWinVMax = P->DashWinV0;
		}
		P->DashBoostT -= Dt;
		// 🔴 v130 §2 陰性対照: ダッシュを殺せるようにする（既定 1 = 挙動は不変）
		extern float XGearDashDvMul();
		H += Head * (HND_DashDv * XGearDashDvMul() / HND_DashDur) * M2CM * Dt;
		// 窓の積分（速度は**この時点の値**を使う = 加算後）
		const float SpNow = H.Size() / M2CM;
		P->DashWinDist += SpNow * Dt;
		P->DashWinT += Dt;
		P->DashWinVMax = FMath::Max(P->DashWinVMax, SpNow);
		if (GXGearHndBenchMv && P->DashBoostT <= 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[BENCH] dash_v1=%.2f"), SpNow);
			// 🔴 ダッシュが**稼いだ距離** = 実距離 − 等速だった場合の距離。
			//   積分量なので 1 フレームの揺れを均す（Δv は窓の端の 1 点しか見ていない）。
			const float Flat = P->DashWinV0 * P->DashWinT;
			XGearData::FRec(TEXT("dash"))
				.Add(TEXT("v0"), P->DashWinV0).Add(TEXT("v1"), SpNow)
				.Add(TEXT("dv"), SpNow - P->DashWinV0)
				.Add(TEXT("dur"), P->DashWinT)
				.Add(TEXT("dist"), P->DashWinDist)
				.Add(TEXT("gain"), P->DashWinDist - Flat)     // 🔴 本命の候補
				.Add(TEXT("vmax"), P->DashWinVMax)
				.Add(TEXT("vpeak_gain"), P->DashWinVMax - P->DashWinV0)
				.Add(TEXT("dvmul"), XGearDashDvMul())
				.Emit();
			P->DashWinT = 0.f;
		}
	}
	else
	{
		P->DashWinT = 0.f;
	}
	float CapMul = bDashing ? HND_DashCap : (P->bHndGrinding ? HND_GrindCap : 1.0f);
	if (P->bHndCharging)
	{
		CapMul = FMath::Max(CapMul, HND_ChargeSpeedCap);   // §2.2 v7.1: ブースト中は上限も引き上げ
	}
	const float Cap = VMax * CapMul;
	if (H.SizeSquared() > FMath::Square(Cap))
	{
		H = H.GetSafeNormal() * Cap;
	}
	V.X = H.X;
	V.Y = H.Y;

	ApplyHoverZ(Dt, V);
	V = V.GetClampedToMaxSize(SpeedHardCapMps * M2CM);
	Velocity = V;

	// 移動 + 壁（§5）
	FHitResult Hit;
	{
		XGEAR_GT_SCOPE("Move.V2.SafeMove");
		SafeMoveUpdatedComponent(Velocity * Dt, UpdatedComponent->GetComponentQuat(), true, Hit);
	}
	const bool bWasGrinding = P->bHndGrinding;   // [BENCH] grind は突入時のみログ（毎 Tick は 37k 行の実測スパム）
	P->bHndGrinding = false;
	if (Hit.IsValidBlockingHit())
	{
		P->LastBlockContactT = GetWorld()->GetTimeSeconds();   // v49 §1: 接触ゲートの分母
	}
	// 🔴 v49 §1（真因是正・その2）: ブースト中に**登れる段**へ接触したら、反発も投影損失もさせず
	//   水平速度を保存して上昇アシストで乗せる（従来 = 壁反発 or VectorPlaneProject が速度を削る
	//   = 躓きの機構そのもの）。登れない高さ・境界壁・Pawn は従来どおり。
	float StepRiseM = 0.f;
	// 🔴 v62-8 §4 の計器: 接触の**進入速度**を控える（分岐の前 = どの措置でも同じ分母で測る）
	const float StopEntry = Velocity.Size2D() / M2CM;
	// 🔴 プレイヤー限定にしない: 無人ランでも表が埋まるようにする（docs/56 類型D「空振りの合格」対策 —
	//   誰も試さないから 0 件 ✅ になる穴を構造で塞ぐ）。bot も同じ機構で走るので標本になる。
	// 🔴 実測で穴を 1 つ潰した: `IsBoostOn()` だけを分母にすると **bot はブーストを踏まないので標本 0**
	//   になる（420s 無人ランで [STEP-STOP] が 0 行だった）。
	//   段差アシストの分母そのもの（bAssist = ブースト or >8m/s）に合わせる = 症状の条件と一致する。
	const bool bStopProbe = Hit.IsValidBlockingHit()
		&& (P->IsBoostOn() || Velocity.Size2D() > 8.f * M2CM);
	const float StopRise = Hit.IsValidBlockingHit()
		? (Hit.ImpactPoint.Z - GroundZ()) / M2CM : 0.f;
	const float StopDeg = (Hit.IsValidBlockingHit() && Velocity.Size2D() > 1.f)
		? FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(
			FVector(Velocity.X, Velocity.Y, 0.f).GetSafeNormal(),
			FVector(-Hit.Normal.X, -Hit.Normal.Y, 0.f).GetSafeNormal()), -1.f, 1.f)))
		: 0.f;
	// v49 §1 追補（実測 = STEP-Z 171 点）: 起伏帯は短波長の波面が連続し、天面クリアランス検査
	//   （CanStepOver）は連続上り波で常に不成立 → **地形（XG_DECK）の上向き波面はブースト中
	//   常に登坂扱い**（速度保存）。壁（XG_WALL）・Pawn・人工物は従来判定のまま。
	const bool bAssist = P->IsBoostOn() || Velocity.Size2D() > 8.f * M2CM;
	const bool bTerrainWave = Hit.IsValidBlockingHit() && bAssist
		&& Hit.Normal.Z >= 0.35f && Hit.GetActor()
		&& Hit.GetActor()->ActorHasTag(FName(TEXT("XG_DECK")));
	const TCHAR* FailWhy = nullptr;
	const bool bClimbable = Hit.IsValidBlockingHit()
		&& CanStepOver(Hit, StepRiseM, &FailWhy);
	// 🔴 v51 §5（docs/50・Ric「真正面は必ず乗り越える」）: ブースト中・正面進入（±35°）は
	//   天面クリアランスに依らず**必登**（上限 2.5m・除外 = 弦封鎖壁 XG_NOCLIMB / 境界 XG_WALL /
	//   王の顕現物〔AXGearTendril 等は XG_NOCLIMB 付与〕/ 機体）。
	bool bFrontal = false;
	// 🔴 v62-8 §4-③（[STEP-STOP] 112 標本の実測から）: 正面必登の門が `IsBoostOn()` **だけ**だったため、
	//   ブーストを踏まずに >8m/s で走っている機体（bot・惰性のプレイヤー）は必登の保護を受けられず、
	//   1.3〜1.7m の景観（F2_SCN_06〜12）へ ±35° 内で正面から入っても**物体反発**へ落ちていた。
	//   実測 = 措置別の停止率 **物体反発 4/4 = 100%** / 段差乗越え 2/95 = 2%。
	//   他の枝は全て `bAssist`（ブースト or >8m/s）を分母にしているので、ここも揃える。
	//   🔴 ただし**既定は変えない**（`xgear.FrontalClimbAssist` 既定 0 = ブースト時のみ）。
	//   理由 = ベンチで既定にした版を測ったら **壁反発 262 件 → 8 件**（97% 減）になった。
	//   壁反発は v9.1 設計変更7「ぶつかっても止まらないエアライド感」の一部であり**設計された手触り**で、
	//   それを bot の標本を根拠に全面的に置き換えるのは Ric の申告（= **ブースト中**の停止）を超える。
	//   → 機構は用意し、既定は保守的に。切り替えは 1 コマンド（[Q] で裁定を仰ぐ）。
	const bool bFrontalGate = (GXGearBoostStepFix != 0 && GXGearFrontalClimbAssist != 0)
		? bAssist : P->IsBoostOn();
	if (Hit.IsValidBlockingHit() && bFrontalGate && !bClimbable)
	{
		const AActor* HA = Hit.GetActor();
		const bool bExcl = HA && (HA->ActorHasTag(FName(TEXT("XG_WALL")))
			|| HA->ActorHasTag(FName(TEXT("XG_NOCLIMB"))) || HA->IsA<APawn>());
		if (!bExcl)
		{
			const FVector Vd = FVector(Velocity.X, Velocity.Y, 0.f).GetSafeNormal();
			const FVector Nh = FVector(-Hit.Normal.X, -Hit.Normal.Y, 0.f).GetSafeNormal();
			const float EntryDeg = FMath::RadiansToDegrees(
				FMath::Acos(FMath::Clamp(FVector::DotProduct(Vd, Nh), -1.f, 1.f)));
			const float RiseM = (Hit.ImpactPoint.Z - GroundZ()) / M2CM;
			// 🔴 v62-8 §4-① : 下限 0.05m は**最も小さい段**を必登の保護から漏らしていた
			//   （接触高が 5cm 未満 = ほぼ平らな縁で、まさに Ric の「小さな段差」）。
			//   漏れた先はカロムの正面反射（= 跳ね返し）なので体感は急停止だった。
			const float FrontalMin = (GXGearBoostStepFix != 0) ? V62S::FrontalMinM : 0.05f;
			bFrontal = EntryDeg <= V51::FrontalDeg && RiseM <= V51::FrontalMaxM
				&& RiseM > FrontalMin;
			if (bFrontal && Cast<APlayerController>(P->GetController())
			    && GetWorld()->GetTimeSeconds() - StepKeepLogT > 1.f)
			{
				StepKeepLogT = GetWorld()->GetTimeSeconds();
				UE_LOG(LogTemp, Log,
				       TEXT("[STEP] 正面必登 at(%.0f,%.0f) 対象=%s 段高%.2fm 角%.0f°（±%.0f° 内 = 高さ不問で乗る）"),
				       UpdatedComponent->GetComponentLocation().X / M2CM,
				       UpdatedComponent->GetComponentLocation().Y / M2CM,
				       Hit.GetActor() ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("?"),
				       RiseM, EntryDeg, V51::FrontalDeg);
			}
		}
	}
	// 🔴 v50.3 §3（Ric「たまに登れない」）: 乗越え**失敗**を条件つきで全記録 — 障害物・段高・
	//   進入速度・進入角・拒否理由・その後の措置（カロム/反発/投影）。0.5s レート制限・プレイヤーのみ
	if (Hit.IsValidBlockingHit() && bAssist && !bClimbable && !bTerrainWave && !bFrontal
	    && Cast<APlayerController>(P->GetController())
	    && GetWorld()->GetTimeSeconds() - StepFailLogT > 0.5)
	{
		StepFailLogT = GetWorld()->GetTimeSeconds();
		const FVector Vd = FVector(Velocity.X, Velocity.Y, 0.f).GetSafeNormal();
		const FVector Nh = FVector(-Hit.Normal.X, -Hit.Normal.Y, 0.f).GetSafeNormal();
		const float EntryDeg = FMath::RadiansToDegrees(
			FMath::Acos(FMath::Clamp(FVector::DotProduct(Vd, Nh), -1.f, 1.f)));
		const bool bDeck = Hit.GetActor()
			&& Hit.GetActor()->ActorHasTag(FName(TEXT("XG_DECK")));
		UE_LOG(LogTemp, Warning,
		       TEXT("[STEP-FAIL] at(%.0f,%.0f) 正体=%s(%s%s) 接触高%.2fm n.z=%.2f 進入 v=%.1fm/s 角=%.0f° 理由=%s 措置=%s"),
		       UpdatedComponent->GetComponentLocation().X / M2CM,
		       UpdatedComponent->GetComponentLocation().Y / M2CM,
		       Hit.GetActor() ? *Hit.GetActor()->GetClass()->GetName() : TEXT("?"),
		       Hit.GetActor() ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("?"),
		       bDeck ? TEXT("・XG_DECK") : TEXT(""),
		       (Hit.ImpactPoint.Z - GroundZ()) / M2CM, Hit.Normal.Z,
		       Velocity.Size2D() / M2CM, EntryDeg,
		       FailWhy ? FailWhy : TEXT("?"),
		       (FMath::Abs(Hit.Normal.Z) < 0.5f)
		           ? ((Hit.GetActor() && !Hit.GetActor()->ActorHasTag(FName(TEXT("XG_WALL")))
		               && !Hit.GetActor()->IsA<APawn>())
		                  ? TEXT("カロム") : TEXT("反発/研ぎ")) : TEXT("投影"));
	}
	if (Hit.IsValidBlockingHit() && bAssist
	    && (bTerrainWave || bClimbable || bFrontal))
	{
		Velocity.Z = FMath::Max(Velocity.Z,
			(bFrontal ? V51::FrontalVzMps : V49::StepClimbVz) * M2CM);
		if (bStopProbe)
		{
			NoteContact(Hit, StopEntry, StopRise, StopDeg,
			            bFrontal ? TEXT("正面必登") : (bTerrainWave ? TEXT("地形波面") : TEXT("段差乗越え")));
		}
		if (Cast<APlayerController>(P->GetController())
		    && GetWorld()->GetTimeSeconds() - StepKeepLogT > 1.f)
		{
			StepKeepLogT = GetWorld()->GetTimeSeconds();
			UE_LOG(LogTemp, Log,
			       TEXT("[STEP] 段差乗越え at(%.0f,%.0f) z=%.0fcm: 接触高 %.2fm ≤ %.2fm / n.z=%.2f / 水平 %.1f m/s 保存"),
			       UpdatedComponent->GetComponentLocation().X / M2CM,
			       UpdatedComponent->GetComponentLocation().Y / M2CM,
			       UpdatedComponent->GetComponentLocation().Z,
			       StepRiseM, V47::BoostStepM + V49::StepKeepMargM, Hit.Normal.Z,
			       Velocity.Size2D() / M2CM);
		}
	}
	else if (Hit.IsValidBlockingHit() && FMath::Abs(Hit.Normal.Z) < 0.5f)
	{
		const FVector N = FVector(Hit.Normal.X, Hit.Normal.Y, 0.f).GetSafeNormal();
		const float VnCms = -FVector::DotProduct(FVector(Velocity.X, Velocity.Y, 0.f), N);
		const FVector Vt = FVector::VectorPlaneProject(FVector(Velocity.X, Velocity.Y, 0.f), N);
		const float SpeedH = FVector(Velocity.X, Velocity.Y, 0.f).Size();
		// 🔴 v49 §1 追補2 → v50.3 §3 拡大（[STEP-FAIL] 実測 = F2_SCN_13 の 1.4〜2.9m 垂直面 35 件が
		//   「反発/研ぎ」で速度を食い『登れない=止まる』の残存源だった）: 高速アシスト中の
		//   **境界壁 XG_WALL・機体以外の全静的物**は完全弾性カロム（速度の大きさ保存の鏡面反射）。
		//   1.3m 超を登らせない判断は不変 — 止まらず滑走で受け流す（v9.1 エアライド教義の完成形）。
		//   壁研ぎ・境界壁反発の読み合いは XG_WALL と非アシスト時に温存。
		// 🔴 v62-8 §4-② : カロムは**擦過**のための機構である。正面（進入角 ≤ 35°）では
		//   鏡面反射 NewH = Vt + N·Vn が **Vt≈0 のため速度をそのまま逆向きにする** —
		//   受け流しではなく跳ね返しになり、体感は急停止（むしろ後退）になる。
		//   → 正面はカロムに入れず、下の「接線保存（研ぎ/投影）」へ落とす。
		//   非ブースト時はこの枝自体に入らない（速度ゲート）ので、これが
		//   「ブーストの方が悪い」の指紋だった。
		const float CaromIncDeg = (SpeedH > 1.f)
			? FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(VnCms / SpeedH, 0.f, 1.f))) : 90.f;
		const bool bHeadOn = (GXGearBoostStepFix != 0) && (CaromIncDeg >= (90.f - V62S::HeadOnDeg));
		if ((P->IsBoostOn() || SpeedH > 8.f * M2CM) && VnCms > 0.f && !bHeadOn && Hit.GetActor()
		    && !Hit.GetActor()->ActorHasTag(FName(TEXT("XG_WALL")))
		    && !Hit.GetActor()->IsA<APawn>())
		{
			const FVector NewH = Vt + N * VnCms;   // 鏡面 = 接線保存 + 法線全反射（大きさ保存）
			Velocity.X = NewH.X;
			Velocity.Y = NewH.Y;
			SlideAlongSurface(Velocity * Dt, 1.f - Hit.Time, Hit.Normal, Hit, true);
			if (Cast<APlayerController>(P->GetController())
			    && GetWorld()->GetTimeSeconds() - StepKeepLogT > 1.f)
			{
				StepKeepLogT = GetWorld()->GetTimeSeconds();
				UE_LOG(LogTemp, Log,
				       TEXT("[STEP] カロム at(%.0f,%.0f) 対象=%s: 弾性反射 %.1f m/s 保存（n.z=%.2f）"),
				       UpdatedComponent->GetComponentLocation().X / M2CM,
				       UpdatedComponent->GetComponentLocation().Y / M2CM,
				       Hit.GetActor() ? *Hit.GetActor()->GetActorNameOrLabel() : TEXT("?"),
				       Velocity.Size2D() / M2CM, Hit.Normal.Z);
			}
			if (bStopProbe) { NoteContact(Hit, StopEntry, StopRise, StopDeg, TEXT("カロム")); }
			UpdateComponentVelocity();
			return;
		}
		// 入射角（壁面から測る）: sin(入射) = v_n / |v|
		const float IncDeg = SpeedH > 1.f
			? FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(VnCms / SpeedH, 0.f, 1.f))) : 90.f;
		if (HND_bWallGrind && IncDeg < HND_GrindAngle && Vt.Size() > 1.f)
		{
			// §5.2 壁研ぎ: 接触点の刃の接線速度と進行方向の一致で加速/制動
			// 刃表面速度 v_surf ∝ −spinDir·(ẑ×n̂) → 同方向判定 = −spinDir·dot(ẑ×n̂, v̂_t) > 0
			const FVector ZxN = FVector::CrossProduct(FVector::UpVector, N);
			const float Same = -P->SpinDir * FVector::DotProduct(ZxN, Vt.GetSafeNormal());
			FVector NewH;
			if (Same > 0.f)
			{
				NewH = Vt + Vt.GetSafeNormal() * HND_GrindAccel * M2CM * Dt;
				P->AddRpm(-HND_GrindRpmDrain * Dt);
				P->bHndGrinding = true;
			}
			else
			{
				NewH = Vt - Vt.GetSafeNormal() * FMath::Min(HND_GrindBrake * M2CM * Dt, Vt.Size());
				P->AddRpm(-HND_GrindBrakeRpm * Dt);
				P->bHndGrinding = true;   // 「研ぎ接触中」= 両分岐（ログ抑制・研ぎ秒集計を一貫させる）
			}
			Velocity.X = NewH.X;
			Velocity.Y = NewH.Y;
			SlideAlongSurface(Velocity * Dt, 1.f - Hit.Time, Hit.Normal, Hit, true);
			if (GXGearHndBenchMv && !bWasGrinding)
			{
				UE_LOG(LogTemp, Log, TEXT("[BENCH] grind same=%d v=%.2f"), Same > 0.f ? 1 : 0,
				       Velocity.Size2D() / M2CM);
			}
		}
		else
		{
			// §5.1 反発: v' = μ_t v_t − e_n v_n n̂（最小反発 1.0 m/s）
			// v9.1 設計変更7: 境界壁（XG_WALL タグ）以外 = オブジェクト/地形は強反発 0.60 +
			// RPMn 損失軽微 = 「ぶつかっても止まらない」エアライド感（検収 = [HND] obj反発 ログ実測）
			const bool bIsWall = Hit.GetActor() && Hit.GetActor()->ActorHasTag(FName(TEXT("XG_WALL")));
			const float En = bIsWall ? P->ENEff() : HND_ObjBounceEn;
			const float VnOut = FMath::Max(En * VnCms, HND_WallMinBounce * M2CM);
			const FVector NewH = Vt * HND_WallMuT + N * VnOut;
			Velocity.X = NewH.X;
			Velocity.Y = NewH.Y;
			P->OnWallBounce(VnCms / M2CM, !bIsWall);
			if (bStopProbe)
			{
				NoteContact(Hit, StopEntry, StopRise, StopDeg,
				            bIsWall ? TEXT("境界壁反発") : TEXT("物体反発"));
			}
			if (GXGearHndBenchMv)
			{
				UE_LOG(LogTemp, Log, TEXT("[BENCH] bounce_in=%.2f bounce_out=%.2f e_expect=%.2f"),
				       VnCms / M2CM, VnOut / M2CM, En);
			}
		}
	}
	else if (Hit.IsValidBlockingHit())
	{
		SlideAlongSurface(Velocity * Dt, 1.f - Hit.Time, Hit.Normal, Hit, true);
		Velocity = FVector::VectorPlaneProject(Velocity, Hit.Normal);
		if (bStopProbe) { NoteContact(Hit, StopEntry, StopRise, StopDeg, TEXT("投影")); }
	}
	UpdateComponentVelocity();
}
