#include "XGearMob.h"
#include "XGearGTProbe.h"
#include "XGearFunnel.h"
#include "XGearData.h"   // 🔴 v132
#include "XGearVisualProbe.h"   // 🔴 v132 §4.3 静止検査

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearCaptureDrone.h"
#include "Misc/AssertionMacros.h"   // v62-16 継続4: DumpStackTraceToLog   // v39 §2: 捕獲ドローン（浮上開始で PE を吊る）
#include "XGearF1GameMode.h"
#include "XGearTurfBall.h"   // v45 §6: 縄張り判定（私有化経済）
#include "XGearPawn.h"
#include "XGearPickup.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

XGEAR5_API bool XGearV31Enabled();   // v31 マスタートグル（F1GameMode.cpp / BotBrain と同じ流儀）

using namespace XGearTuning;

XGEAR5_API bool XGearMatchV43();   // v43 三幕（XGearF1GameMode.cpp の xgear.MatchPreset）

// 🔴 v62-8 §1（docs/13 §25 円盤禁止法）: 大 PE の「足元の光の環」= 地面に敷いた発光円盤の**退役トグル**。
//   既定 0 = 撤廃（存在感は M_XG_Bleed の外殻 = 体積と階調が担う）。1 = 旧円盤へロールバック。
//   コード・定数は台帳保持（v62-7 の xgear.RingClosure と同じ退役作法）。
static int32 GXGearBigPeFootRing = 0;
static FAutoConsoleVariableRef CVarXGearBigPeFootRing(
	TEXT("xgear.BigPeFootRing"), GXGearBigPeFootRing,
	TEXT("v62-8 §1: 0=足元の光の環を撤廃（既定・円盤禁止法） / 1=旧円盤へロールバック"), ECVF_Cheat);

// 🔴 v62-8 §6（Ric「PE の増加: 湧き量・同時存在数の引き上げ」）: PE 密度の単一ノブ。
//   再湧き間隔を 1/密度 にする = 稼働率（同時に生きている個体数）が上がる。
//   既定 1.15（控えめ = 「攻撃的な既定値を置かない」）。1.0 = v62-7 と完全一致（対照群）。
static float GXGearPeDensity = -1.f;
static FAutoConsoleVariableRef CVarXGearPeDensity(
	TEXT("xgear.PeDensity"), GXGearPeDensity,
	TEXT("v62-8 §6: PE 密度倍率（-1=設計値 1.15 / 1.0=v62-7 と同一 / 上限 2.0）"), ECVF_Default);

XGEAR5_API float XGearPeDensity()
{
	const float D = (GXGearPeDensity > 0.f) ? GXGearPeDensity : V62B::PeDensity0;
	return FMath::Clamp(D, 1.0f, 2.0f);   // silent cap にしない: 上限は明示（[FEAT] が値を出す）
}

// bMobAI フラグ（v7 隔離方針）: 0 で FSM を止め静的 PE に退化（VSlice/V0 には Mob を置かないので通常触らない）
static int32 GXGearMobAI = 1;
static FAutoConsoleVariableRef CVarXGearMobAI(
	TEXT("xgear.MobAI"), GXGearMobAI,
	TEXT("1 = docs/19 mob FSM active (default), 0 = static point-enemy fallback"));

// v36（docs/37 §4）: PE 静穏化 —「フィールドに滞在する生き物」。1 = 静穏（既定）:
// aggro/追跡と群れの反撃を持たず、滞在+微動（wander 6m・0.6m/s）のみ。
// 維持 = 金 PE / バウンス物理 / turf SLOW / 取り込まれた者（王の演出 = xgear.KingThrall が別 CFG）。
// 0 = v35 以前の挙動へ完全復帰（戻せる変更）。
static int32 GXGearPECalm = 1;
static FAutoConsoleVariableRef CVarXGearPECalm(
	TEXT("xgear.PECalm"), GXGearPECalm,
	TEXT("v36 docs/37 §4: 1=PE 静穏化（既定・滞在+微動） / 0=旧挙動（aggro+群れの反撃）"), ECVF_Cheat);

// 🔴 v8.1 設計変更3（Ric 裁定「PE は体当たりで狩る対象」）: 0 = PE は攻撃しない（既定）。
// docs/19 §2/§5 の攻撃仕様は凍結・保存 — 1 で旧挙動へ即復帰（テレグラフは Guardian 専用に存続）
static int32 GXGearPEAttack = 0;
static FAutoConsoleVariableRef CVarXGearPEAttack(
	TEXT("xgear.PEAttack"), GXGearPEAttack,
	TEXT("0 = PEs never attack (v8.1 ruling: pure prey), 1 = legacy docs/19 attack FSM"));

// ---- v30 不具合32: 切り分けトグル ----
// 取り込みの紫ライトだけを切る（挙動・得点 ×2.0 は不変 = 光の負荷だけを分離できる）
static int32 GXGearThrallLight = 1;
static FAutoConsoleVariableRef CVarXGearThrallLight(
	TEXT("xgear.ThrallLight"), GXGearThrallLight,
	TEXT("v30: 1=取り込みの印（既存機体灯の紫塗り替え・既定）/ 0=印なし"
	     "（変質時に評価。挙動・得点は不変）"));
// v32 タスク0: 近距離の強度上限の A/B スイッチ（1 = 既定。0 = v31 挙動 = キャップなし。
// lookdev の before/after と Ric の体感切り分けの両用）
static int32 GXGearMobNearCap = 1;
static FAutoConsoleVariableRef CVarXGearMobNearCap(
	TEXT("xgear.MobLightNearCap"), GXGearMobNearCap,
	TEXT("v32: 1=PE 灯の近距離強度上限（既定 / 光暈が本体を食わない）/ 0=v31 挙動（A/B 用）"));

// 🔴 診断専用: PE の描画だけを消す（AI・判定・スコアは不変）。描画コストの寄与を実測する治具で、
//    実プレイでは使わない（スコア源が見えなくなる）
static int32 GXGearPEHide = 0;
static FAutoConsoleVariableRef CVarXGearPEHide(
	TEXT("xgear.PEHide"), GXGearPEHide,
	TEXT("v30 診断: 1=PE を非表示（描画コスト切り分け専用。AI・判定は不変 / 実プレイでは使わない）"));

AXGearMob::AXGearMob()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AXGearMob::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v146 §0: 誕生時刻（掃討の除外判定の単一真実源）
	if (BornAtSec < 0.0 && GetWorld()) { BornAtSec = GetWorld()->GetTimeSeconds(); }
	for (const FMobSpec& S : MobSpecs)
	{
		if (ModelKey == S.Key)
		{
			Spec = &S;
			break;
		}
	}
	if (!Spec)
	{
		UE_LOG(LogTemp, Error, TEXT("[MOB] %s: MobSpecs に個体値なし（docs/19 §5）→ 静的 PE として動作"),
		       *ModelKey);
		return;
	}
	MobHealth = Spec->Hp;
	HealthMax = Spec->Hp;   // Showcase 側表示との整合
	MobMassRel = Spec->Mass;          // v8.1 設計変更3: 体当たりの手応え（ClashPower の相手側因子）
	MobEdgeSharpness = Spec->Edge;
	// v9.2 機体ライト: PE = 橙（暗いステージ×発光する個体 = 敵の位置が光で読める / docs/16）
	if (AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this, TEXT("MobGlow"));
		L->SetupAttachment(RootComponent);
		L->RegisterComponent();
		L->SetRelativeLocation(FVector(0, 0, 60.f));
		L->SetIntensity(VIS_MobLightLm);
		L->SetAttenuationRadius(VIS_MobLightRadM * M2CM);
		L->SetLightColor(FColor(255, 150, 50));
		L->SetCastShadows(false);
		// v32 タスク0: 灯フェード 250→120m（v30 保留裁定の消化 = docs/32 §1。遠距離の視認は
		// 120m まで維持 = 盤面情報の役割は保つ。近距離の絞りは UpdateMobLights が担う）
		L->SetMaxDrawDistance(VIS_MobLightCullM * M2CM);
		L->SetMaxDistanceFadeRange(50.f * M2CM);
		// v10 タスク2: PE の弱前照灯（進行方向が光で読める = 偏差の材料。橙 = 個体色）
		USpotLightComponent* HL = NewObject<USpotLightComponent>(this, TEXT("MobHeadlight"));
		HL->SetupAttachment(RootComponent);
		HL->RegisterComponent();
		HL->SetRelativeLocation(FVector(50.f, 0, 50.f));
		HL->SetRelativeRotation(FRotator(HL_PitchDeg, 0, 0));
		HL->SetIntensity(HL_Lm * HL_MobMul);
		HL->SetAttenuationRadius(HL_MobRangeM * M2CM);
		HL->SetInnerConeAngle(HL_InnerDeg);
		HL->SetOuterConeAngle(HL_OuterDeg);
		HL->SetLightColor(FColor(255, 170, 80));
		HL->SetCastShadows(false);
		HL->SetMaxDrawDistance(VIS_MobLightCullM * M2CM);   // v32 タスク0: 前照灯も 120m へ
		HL->SetMaxDistanceFadeRange(50.f * M2CM);
		MobGlow = L;         // v30: 取り込み時の紫塗り替え先（ライトは増やさない）
		MobHeadlight = HL;
	}
	// v35（docs/36 §4）: 寸法再定義 — ゲームプレイ寸法 MobSpanM を実寸へ焼く（最小 1.35m 級 =
	// 「小さすぎて狙いづらい」への回答。資産は無加工 = 一様スケールのみ・v9 機体 ×1.5 と同型）
	{
		const float Want = MobSpanM(ModelKey);
		const float Asset = MobAssetSpanM(ModelKey);
		if (Asset > 0.01f && FMath::Abs(Want / Asset - 1.f) > 0.01f)
		{
			SetActorScale3D(FVector(Want / Asset));
			UE_LOG(LogTemp, Log, TEXT("[MOB] %s 寸法 v35: 資産 %.2fm → 実寸 %.2fm（×%.2f）"),
			       *ModelKey, Asset, Want, Want / Asset);
		}
	}
	SnapToGround(TEXT("BeginPlay"));   // v44 §3-2: 湧き時の接地（配置 Z は地形を知らない）
	SpawnLoc = GetActorLocation();
	WanderTarget = SpawnLoc;
	SetMobState(EMobState::Idle);
	UE_LOG(LogTemp, Log, TEXT("[MOB] %s ACTIVE aggro=%.0fm leash=%.0fm hp=%.0f mass=%.2f edge=%.2f pack=%d peAttack=%d calm=%d"),
	       *ModelKey, Spec->AggroR, Spec->LeashR, Spec->Hp, Spec->Mass, Spec->Edge, PackIndex,
	       GXGearPEAttack, GXGearPECalm);
}

// ステート名の単一真実源（固定長配列を使わない = 不具合26/30 と同型の事故を構造的に防ぐ）
static const TCHAR* MobStateName(EMobState S)
{
	switch (S)
	{
	case EMobState::Idle:    return TEXT("IDLE");
	case EMobState::Wander:  return TEXT("WANDER");
	case EMobState::Alert:   return TEXT("ALERT");
	case EMobState::Chase:   return TEXT("CHASE");
	case EMobState::Windup:  return TEXT("WINDUP");
	case EMobState::Active:  return TEXT("ACTIVE");
	case EMobState::Recover: return TEXT("RECOVER");
	case EMobState::Return:  return TEXT("RETURN");
	case EMobState::Dead:    return TEXT("DEAD");
	}
	return TEXT("?");
}

void AXGearMob::SetMobState(EMobState S)
{
	if (MobState == S)
	{
		return;
	}
	// 🔴 不具合30 の横展開（2026-08-19）: ここは **EMobState（9 値）を固定長配列で引いていた**。
	//    不具合26 で Warden が同じ形で ACCESS_VIOLATION を起こし、Warden 側だけ直して
	//    **Mob へ横展開していなかった**。10 番目のステートを足した瞬間に同じ事故が起きる。
	//    → switch の単一真実源にする（case 漏れはコンパイラが警告する）。
	UE_LOG(LogTemp, Log, TEXT("[MOB] %s %s→%s"), *ModelKey, MobStateName(MobState), MobStateName(S));
	MobState = S;
	StateT = 0.f;
}

float AXGearMob::GroundZ(float X, float Y, FVector* OutNormal) const
{
	FHitResult Hit;
	FCollisionQueryParams P(SCENE_QUERY_STAT(MobGround), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(X, Y, GetActorLocation().Z + 800.f),
	                                         FVector(X, Y, GetActorLocation().Z - 3000.f),
	                                         ECC_Visibility, P))
	{
		if (OutNormal)
		{
			*OutNormal = Hit.ImpactNormal;
		}
		return Hit.ImpactPoint.Z;
	}
	if (OutNormal)
	{
		*OutNormal = FVector::UpVector;
	}
	return GetActorLocation().Z - 100.f;
}

// 🔴 v44 §3-2: 接地オフセット = actor 原点 − メッシュ底面（現在スケール込みの実バウンズ）。
//   ピボット位置（中心/底面）が資産ごとに違っても「底面が地面に着く」が普遍で成り立つ。
float AXGearMob::GroundOffsetCm() const
{
	// 🔴 v59 §2（不具合64）: rig 適用後は **Mesh が隠され ActiveSkel が本体**になる。
	//   旧実装は隠した Mesh のバウンズで底面を測っていたため、rig の実体（3.00m 四足）
	//   とオフセットがズレて**半身浮く**（Ric「宙に浮いている」）。
	//   本体（ActiveSkel があればそれ・無ければ Mesh）の実バウンズ底面で測る。
	const USceneComponent* Body = (bActivePE && ActiveSkel) ? (USceneComponent*)ActiveSkel
	                                                        : (USceneComponent*)Mesh;
	if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Body);
	    SMC && SMC->GetStaticMesh())
	{
		const FBoxSphereBounds B = SMC->Bounds;
		return GetActorLocation().Z - (B.Origin.Z - B.BoxExtent.Z) + 4.f;
	}
	if (const USkeletalMeshComponent* SkC = Cast<USkeletalMeshComponent>(Body); SkC)
	{
		const FBoxSphereBounds B = SkC->Bounds;
		return GetActorLocation().Z - (B.Origin.Z - B.BoxExtent.Z) + 4.f;
	}
	return 60.f;
}

void AXGearMob::SnapToGround(const TCHAR* Why)
{
	const FVector L = GetActorLocation();
	const float GZ = GroundZ(L.X, L.Y);
	SetActorLocation(FVector(L.X, L.Y, GZ + GroundOffsetCm()));
	DiagNoteZ(*FString::Printf(TEXT("SnapToGround(%s)"), Why ? Why : TEXT("?")));
}

void AXGearMob::GetCaptureSphere(FVector& OutCenterW, float& OutRadiusCm) const
{
	// 🔴 v62 §1b: 描画実体で判定する。活性 PE は ActiveSkel（隠した静的 Mesh でなく本体）の
	//   ワールド実バウンズを使う。網が「見えている四足」に当たる（不具合66 の根治）。
	const UPrimitiveComponent* Body =
		(bActivePE && ActiveSkel) ? (const UPrimitiveComponent*)ActiveSkel
		                          : (const UPrimitiveComponent*)Mesh;
	if (Body)
	{
		const FBoxSphereBounds B = Body->Bounds;   // ワールド（スケール済み）
		OutCenterW = B.Origin;
		OutRadiusCm = FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z);
		if (OutRadiusCm > 1.f) { return; }
	}
	OutCenterW = GetActorLocation();
	OutRadiusCm = GetSimpleCollisionRadius();
}

void AXGearMob::MoveGround(const FVector& To, float MoveMps, float Dt, float StopDistM)
{
	// 🔴 v59 §2: 活性 PE が**実際に動いているか**を 3s ごとに 1 行で出す（不具合64 の再発検知）。
	//   「WANDER 遷移した」ではなく「座標が変わった」を主張する（docs/56 存在≠機能）。
	if (bActivePE)
	{
		ActiveMoveDiagT += Dt;
		if (ActiveMoveDiagT >= 3.f)
		{
			const float MovedM = FVector::Dist2D(GetActorLocation(), ActiveMoveDiagPrev) / M2CM;
			// 🔴 v59 §2（docs/56 類型A）: **再配置を「走行」と誤認しない。**
			//   Respec（狩場ローテ）や王の移送は一瞬で数十 m 飛ぶ。歩行上限
			//   （実効速度 × 経過 × 余裕）を超えた変位は瞬間移動として除外する。
			const float WalkCapM = FMath::Max(Spec ? Spec->VMove : 4.5f, 4.5f)
			                       * ActiveSpeedMul * ActiveMoveDiagT * V59::ActiveWalkMarginK;
			const bool bTeleport = (MovedM > WalkCapM);
			const TCHAR* Verdict =
			    bTeleport      ? TEXT("↝ 再配置（狩場ローテ/移送・走行判定から除外）")
			    : (MovedM > 1.0f) ? TEXT("✅ 走り回っている")
			    : (SedateT > 0.f)  ? TEXT("（沈静中 = 意図どおり鈍い）")
			                       : TEXT("🔴 動いていない（不具合64）");
			// 🔴 v60 §3: フットスライドの検査 = 歩行アニメ rate が実速に**追従**しているか。
			//   固定 rate=1.0 なら変速で滑る。rate が速度と比例（≈avgSpeed/基準）なら脚が接地に同期。
			const float AvgMps = (bTeleport ? 0.f : MovedM / FMath::Max(0.1f, ActiveMoveDiagT));
			const float ExpRate = FMath::Clamp(AvgMps / V60::ActiveAnimRefMps, 0.35f, 3.0f);
			const float ActRate = ActiveSkel ? ActiveSkel->GetPlayRate() : -1.f;
			UE_LOG(LogTemp, Warning,
			       TEXT("[ACTIVE] %s 3s 移動 %.1fm（歩行上限 %.1fm）%s（沈静=%d / 速度倍 ×%.1f）"
			            " ｜ 脚同期: 平均 %.1fm/s → 期待rate %.2f / 実rate %.2f %s"),
			       *ModelKey, MovedM, WalkCapM, Verdict, SedateT > 0.f ? 1 : 0, ActiveSpeedMul,
			       AvgMps, ExpRate, ActRate,
			       (ActRate > 0.f && !bTeleport) ? TEXT("= 脚が接地速度に追従（フットスライド解消）")
			                                     : TEXT(""));
			ActiveMoveDiagPrev = GetActorLocation();
			ActiveMoveDiagT = 0.f;
		}
	}
	MoveMps *= TurfSpeedMulNow();   // v27 TURF SLOW（docs/31。数式・AI は不変 = 速度だけ落ちる）
	// 🔴 v52 §2: 活性 PE の速度層 — **全移動経路が通る 1 箇所**で掛ける（構造的保証）。
	//   活性 = ×ActiveSpeedMul（2〜3 倍で活発に動き回る）/ 沈静 = ×0.25（撃たれて鈍る）
	if (bActivePE)
	{
		MoveMps *= (SedateT > 0.f) ? V52::SedateSpeedK : ActiveSpeedMul;
	}
	FVector D = To - GetActorLocation();
	D.Z = 0.f;
	if (D.SizeSquared() < 1.f)
	{
		return;
	}
	// 🔴 不具合17 修正②: 向きはレート制限（旧 = 毎 Tick 瞬時スナップ。目標を跨いだ瞬間に
	// ±180° 反転が毎フレーム続き「謎の高速回転」に見えていた）
	const float WantYaw = D.Rotation().Yaw;
	const float NewYaw = FMath::FixedTurn(GetActorRotation().Yaw, WantYaw, MOB_TurnDeg * Dt);
	const float DistM = D.Size() / M2CM;
	FVector GroundN = FVector::UpVector;
	if (DistM <= StopDistM)
	{
		// 🔴 不具合17 修正①: 接触維持距離で停止（押し込み続けない）。向きと傾斜姿勢だけ更新
		GroundZ(GetActorLocation().X, GetActorLocation().Y, &GroundN);
	}
	else
	{
		// 修正③: 到達を跨がない（残距離クランプ = オーバーシュート振動の根絶）
		const float StepCm = FMath::Min(MoveMps * M2CM * FMath::Min(Dt, MaxSimDt),
		                                (DistM - StopDistM) * M2CM);
		FVector NewLoc = GetActorLocation() + D.GetSafeNormal() * StepCm;
		NewLoc.Z = GroundZ(NewLoc.X, NewLoc.Y, &GroundN) + GroundOffsetCm();   // v44 §3-2: 固定 100cm → 実バウンズ
		SetActorLocation(NewLoc);
		DiagNoteZ(TEXT("MoveGround の接地スナップ（AI 移動）"));
	}
	// 🔴 v60 §3（不具合64 = フットスライド「氷の上を滑る」）: 歩行アニメの**再生速度を
	//   実移動速度に同期**する。固定 rate=1.0 のままだと、変速で走る本体（3.7〜31m/3s）に
	//   対し脚の運びが一定 = 接地速度と脚速が乖離して滑って見える。rate = 実速/基準速。
	if (bActivePE && ActiveSkel)
	{
		const float AnimSpdMps = (DistM > StopDistM) ? MoveMps : 0.f;
		const float Rate = FMath::Clamp(AnimSpdMps / V60::ActiveAnimRefMps, 0.35f, 3.0f);
		ActiveSkel->SetPlayRate(Rate);
	}
	// v9 タスク4: 接地姿勢 = 傾斜に沿う（法線 Z + 進行ヨー。slerp = 同値でも NaN 安全 / §4-17）
	const FVector Fwd = FRotator(0.f, NewYaw, 0.f).Vector();
	const FRotator TargetRot = FRotationMatrix::MakeFromZX(GroundN, Fwd).Rotator();
	const float Alpha = FMath::Clamp(GND_SlopeAlignRate * Dt, 0.f, 1.f);
	SetActorRotation(FQuat::Slerp(GetActorRotation().Quaternion(), TargetRot.Quaternion(), Alpha));
}

void AXGearMob::AddHate(AXGearPawn* From, float Amount)
{
	if (!From)
	{
		return;
	}
	Hate.FindOrAdd(From) += Amount;
}

AXGearPawn* AXGearMob::TopHate() const
{
	AXGearPawn* Best = nullptr;
	float BestV = 0.f;
	for (const auto& KV : Hate)
	{
		AXGearPawn* P = Cast<AXGearPawn>(KV.Key.Get());
		if (!P || P->IsDying() || P->IsImmune() || P->bSessionFrozen)   // 凍結中は無視（不具合16 終了画面）
		{
			continue;
		}
		float V = KV.Value * (P->IsVulnerable() ? MOB_VulnThreatMul : 1.f);   // 失速者優先（蟲毒）
		if (V > BestV)
		{
			BestV = V;
			Best = P;
		}
	}
	return Best;
}

void AXGearMob::SocialCall(AXGearPawn* Target)
{
	if (!Spec || Spec->SocialR <= 0.f)
	{
		return;
	}
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (*It == this || It->ModelKey != ModelKey || It->MobState == EMobState::Dead)
		{
			continue;
		}
		if (FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) / M2CM <= Spec->SocialR)
		{
			It->AddHate(Target, 10.f);
			UE_LOG(LogTemp, Log, TEXT("[MOB] %s 社会 aggro → %s が加勢"), *ModelKey, *It->GetName());
		}
	}
}

void AXGearMob::TakeMobDamage(float HpAmount, const FVector& AttackerLoc)
{
	if (!Spec)
	{
		TakeVSDamage(HpAmount);   // 個体値なしは Showcase 挙動
		return;
	}
	if (MobState == EMobState::Dead || MobState == EMobState::Return)
	{
		UE_LOG(LogTemp, Log, TEXT("[MOB] %s 被弾無効（%s）"), *ModelKey,
		       MobState == EMobState::Return ? TEXT("RETURN 無敵") : TEXT("DEAD"));
		return;
	}
	// 部位倍率（§4）: 正面/背面。SENTRY は側面弱点の特例
	const FVector ToAtk = (AttackerLoc - GetActorLocation()).GetSafeNormal2D();
	const float Dot = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), ToAtk);
	float Mul = 1.f;
	const TCHAR* Part = TEXT("側面");
	if (Dot >= 0.5f)
	{
		Mul = Spec->FrontalMul;
		Part = TEXT("正面");
	}
	else if (Dot <= -0.5f)
	{
		Mul = Spec->RearMul;
		Part = TEXT("背面");
	}
	else if (ModelKey == TEXT("MON_PRISM_SENTRY"))
	{
		Mul = MOB_SentrySideMul;
	}
	const float Applied = HpAmount * Mul;
	MobHealth -= Applied;
	UE_LOG(LogTemp, Log, TEXT("[MOB][DMG] %s %s×%.2f dmg=%.0f 残=%.0f"),
	       *ModelKey, Part, Mul, Applied, MobHealth);
	// 被弾 aggro（距離不問）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), AttackerLoc) < 200.f)
		{
			AddHate(*It, Applied);
			if (MobState == EMobState::Idle || MobState == EMobState::Wander)
			{
				SetMobState(EMobState::Alert);
				SocialCall(*It);
			}
			break;
		}
	}
	if (MobHealth <= 0.f)
	{
		DieMob();
	}
}

// 🔴 v62-16 ■3: 親（AXGearShowcaseActor）の再出現タイマーで表示が戻るときの復帰処理。
//   親は SetActorHiddenInGame(false) しかしないので、**得点した 25m の空中で可視に戻っていた**
//   （状態は Dead のまま = 「死んでいるのに浮いている PE」が試合中に最大 21 体積み上がった）。
//   ここで mob 自身の復帰契約（位置 = SpawnLoc / 接地 / HP / Idle / 捕獲状態の解除）を満たす。
//   反例（docs/56 §1c）への効き: 同時捕獲・王の刻の退去重複・浮上中のネット切れ のいずれで
//   Dead に入っても、復帰は必ずこの 1 本を通るので取り残されない。
// 🔴 v62-16 仕上げ ■3a: 真下へレイを落として**その場の地面**を得る。
//   取れなかった時だけ SpawnLoc.Z に落ちる（= 旧挙動を保険として残す）。
float AXGearMob::GetCaptureGroundZ() const
{
	const FVector From = GetActorLocation();
	FHitResult Hit;
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(this);
	if (GetWorld() && GetWorld()->LineTraceSingleByChannel(
			Hit, From, From - FVector(0.f, 0.f, 20000.f), ECC_Visibility, Q))
	{
		return Hit.ImpactPoint.Z;
	}
	return SpawnLoc.Z;
}

float AXGearMob::SecondsSinceDeath() const
{
	return (DeadAtT < 0.0) ? -1.f : float(GetWorld()->GetTimeSeconds() - DeadAtT);
}

// 🔴 v62-16 継続3 ■1-②: 全 PrimitiveComponent の可視を名指しで列挙する。
//   「描画されているか」は **actor の hidden フラグではなく、個々の描画物** が持つ。
//   前回はルート（衝突カプセル）を見て「メッシュ可視=0」という無意味な出力を作った。
// 🔴 v62-16 継続4 ■2: 契約（Dead なら描画しない）の保険。**既定 0 = 陰性対照**。
//   真因（v30 トグル）を直した後、契約を外した状態で残留 0 になることを示すため。
//   0 で残留 0 が確認できたので、保険として 1 に戻せる（xgear.CapAirGuard 1）。
static int32 GXGearCapAirGuard = 0;
static FAutoConsoleVariableRef CVarXGearCapAirGuard(
	TEXT("xgear.CapAirGuard"), GXGearCapAirGuard,
	TEXT("v62-16 ■3 の保険: 1=Dead な PE を強制的に隠す / 0=切る（既定 = 真因が直った証明）"),
	ECVF_Default);
bool XGearCapAirGuard() { return GXGearCapAirGuard != 0; }

// 🔴 v62-16 ■10: PE の階級発光の**半径**も階級で変える（光が規模を語る）。0 = 従来の 6m 固定。
static int32 GXGearMobGlowScale = 1;
static FAutoConsoleVariableRef CVarXGearMobGlowScale(
	TEXT("xgear.MobGlowScale"), GXGearMobGlowScale,
	TEXT("v62-16 ■10: 階級で減衰半径を変える 1=変える（既定）/ 0=6m 固定"), ECVF_Default);

// 🔴 v67（Ric 指示）: **アクタ種別を変数にした対照。**
//   確実に写っている `AXGearMob` の `ActiveSkel`（狐・不死鳥と**同じ取込経路**の
//   スケルタル資産）を `SK_PHX_01` に差し替える。
//     写る    → 問題は**私のアクタ（AXGearFoxhound / AXGearPhoenix）の出し方**
//     写らない → 資産 / 取込の問題
static int32 GXGearMobPhxSwap = 0;
static FAutoConsoleVariableRef CVarXGearMobPhxSwap(
	TEXT("xgear.MobPhxSwap"), GXGearMobPhxSwap,
	TEXT("v67 対照: 1 で活性 PE の ActiveSkel を SK_PHX_01 に差し替える"), ECVF_Cheat);

int32 AXGearMob::DiagUnhideDumps = 0;

// 🔴 v62-16 継続4 ■1: 解除の**呼び出し元**を名指しする。
//   前版は解除地点に印を付けたが、それでは「印のない第 4 の経路」は永遠に出てこない。
//   AActor::SetActorHiddenInGame は virtual なので、ここで全呼び出しを受けられる。
void AXGearMob::SetActorHiddenInGame(bool bNewHidden)
{
	const bool bSuspect = (!bNewHidden && MobState == EMobState::Dead && bDiagWasHiddenAtDeath);
	Super::SetActorHiddenInGame(bNewHidden);
	if (bSuspect && DiagUnhideDumps < 6)
	{
		++DiagUnhideDumps;
		UE_LOG(LogTemp, Warning,
		       TEXT("[CAP-AIR] 🔴 第4経路 候補: Dead なのに hidden=false で呼ばれた %s（%s）死後 %.1fs"
		            " — 以下が呼び出し元のスタック（%d/6）"),
		       *GetName(), *ModelKey, SecondsSinceDeath(), DiagUnhideDumps);
#if !UE_BUILD_SHIPPING
		FDebug::DumpStackTraceToLog(ELogVerbosity::Warning);
#endif
	}
}

FString AXGearMob::DescribePrimitivesForDiag() const
{
	FString Out;
	TArray<UPrimitiveComponent*> Prims;
	GetComponents<UPrimitiveComponent>(Prims);
	for (const UPrimitiveComponent* P : Prims)
	{
		if (!P) { continue; }
		const FString Cls = P->GetClass()->GetName();
		// 衝突専用（描画されない）は除く = カプセルを数えて誤読した前回の再発防止
		if (Cls.Contains(TEXT("Capsule")) || Cls.Contains(TEXT("SphereComponent"))
		    || Cls.Contains(TEXT("BoxComponent")))
		{
			continue;
		}
		const bool bDraw = P->IsVisible() && !P->bHiddenInGame;
		Out += FString::Printf(TEXT(" %s=%s"), *P->GetName(), bDraw ? TEXT("描画中🔴") : TEXT("非表示"));
	}
	return Out.IsEmpty() ? TEXT(" 描画物なし") : Out;
}

void AXGearMob::OnShowcaseRespawn()
{
	bLevitating = false;
	bFalling = false;
	LevitateBy = nullptr;
	CaptureBy = nullptr;
	MobHealth = Spec ? Spec->Hp : MobHealth;
	SetActorLocation(SpawnLoc);
	SnapToGround(TEXT("親タイマー復帰"));
	SetActorEnableCollision(true);
	SetMobState(EMobState::Idle);
	UE_LOG(LogTemp, Log,
	       TEXT("[CAP-AIR] 復帰是正 %s（%s）= 親タイマーの表示復帰を接地・Idle へ配線"),
	       *GetName(), *ModelKey);
}

void AXGearMob::DieMob()
{
	SetMobState(EMobState::Dead);
	DeadAtT = GetWorld()->GetTimeSeconds();   // v62-16 ■3 第2次: 死後経過の診断用
	// 🔴 v31 で発見した既存欠陥（不具合33）: 撃破者 = TopHate() を **Hate.Empty() の後**に
	//    読んでいたため常に null → NotifyMobKill が早期 return し、**PE 撃破のスコアが
	//    誰にも入っていなかった**（v25「PE = スコア源」が silent に不成立）。先に確定する。
	// v35（docs/36 §4）: 捕獲は**捕獲者へ直接帰属**（CaptureBy 優先。hate 遡及を使わない =
	//    不具合33 型の帰属切れが構造的に起きない）
	AXGearPawn* Killer = CaptureBy.IsValid() ? CaptureBy.Get() : TopHate();
	const bool bWasGold = bGold;
	if (bGold)
	{
		FunnelGone(bFnCaptured ? TEXT("捕獲されて消えた（正常）") : TEXT("撃破（捕獲以外）"));
		EndGold(/*bKilled=*/true);   // 柱・灯を戻し GameMode へ通知（×5 は NotifyMobKill 側）
	}
	AvengeUntil = -1.0;
	AvengeTarget = nullptr;
	// v8 G-4/G-5: PE 撃破も結晶片の雲 + キルカメラ（動画の「敵の死を見る」を F-1 の主戦闘へ写像）
	const float SizeK = FMath::Clamp(Capsule ? Capsule->GetScaledCapsuleRadius() / 100.f : 1.f, 0.6f, 3.f);
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
	                             FLinearColor(1.8f, 0.7f, 0.15f), SizeK);   // PE = 橙（ネームプレートと同色）
	// 🔴 v44 §1: PE 撃破側のキルカメラ（G-4/G-5・v8）も**撤去**（強制注視は一切禁止 = docs/13 §18。
	//   破砕の橙シャードが世界側の告知を担う。カメラは触らない）
	// 🔴 v45.1（Ric 裁定 2026-08-28 案B）: 撃破クリスタルの散布を撤去。
	//   フィールド拾得物 = セムテックス + 承認済みアイテム枠のみ。かつ撤去前の実測で
	//   ①agent の取得は 6 分で 0〜2 個（供給として機能していない）②ドロップは 20s 再湧きで
	//   **永久増殖**（33〜88 個/試合 = 灰球散乱の主因）。収入は捕獲得点 + 残骸粒が既に担う。
	//   DropCrystals は級の代理値としてログ/NotifyMobKill の引数に残す（得点は Span 級表で不変）。
	// ---- v31 タスク3: 群れの反撃（同種・PACK_AvengeRM 内 / docs/19 社会 aggro の転用）----
	//    「狩れば狩るほど場が荒れる」。攻撃はしない（体当たりの圧のみ = 設計変更3 維持）
	// v36（docs/37 §4）: 静穏化 = 群れの反撃を撤廃（陰性対照 = 撃破後 40m 内の同種が加速しない）
	if (XGearV31Enabled() && Killer && !GXGearPECalm)
	{
		int32 NAvenge = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (*It != this && It->ModelKey == ModelKey && It->MobState != EMobState::Dead
			    && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) / M2CM <= PACK_AvengeRM)
			{
				It->StartAvenge(Killer, *ModelKey);
				++NAvenge;
			}
		}
		if (NAvenge > 0)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[MOB] 群れ反撃 発動: %s の死に同種 %d 体が反応 → %s へ加速 ×%.2f 収束 %.0fs"
			            "（攻撃はしない = 体当たりの圧のみ）"),
			       *ModelKey, NAvenge, *Killer->GetName(), PACK_AvengeSpeedMul, PACK_AvengeSec);
		}
	}
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
	// 🔴 v62-16 継続3 ■1-①: 隠しが**効いたか**をその場で読み返す。
	//   「効いていない」のか「後から誰かが戻している」のかを分ける（推測で直さないため）。
	if (IsHidden() == false)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[CAP-AIR] 🔴 DieMob 直後に hidden が立っていない %s（%s）= 隠し自体が効いていない"),
		       *GetName(), *ModelKey);
	}
	bDiagWasHiddenAtDeath = IsHidden();
	Hate.Empty();
	UE_LOG(LogTemp, Warning, TEXT("[MOB] %s %s → crystal x%d / respawn %.0fs"),
	       *ModelKey, CaptureBy.IsValid() ? TEXT("捕獲（ネット）") : TEXT("撃破"),
	       DropCrystals, Spec->Respawn);
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		F1->RecordEvent(TEXT("MOB_KILL"));   // v35: 捕獲も同イベント名（版間の経済指標の連続性）
		// v12（docs/26 §3a）: PE のスコアを帰属先へ（v35 = 捕獲者直接 / 旧 = 最大ヘイト保持者）
		// v21 M-3:「怖いが美味い」= 取り込まれた個体は得点が高い / v31: 金 = ×5
		// 🔴 v146 §3: **二重計上を止める**。
		//   v145 は guard 無しで加算しており、⑦が 192%（23/12）になった
		//   = 同じ個体が 2 回通っていた。桁で決まらない判定（±10%）には使えない。
		if (!bFnScored)
		{
			bFnScored = true;
			FunnelScoredT = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
			XGearFunnel::Ring(FunnelTag, 6);
			XGearFunnel::Latency(FunnelTag, FunnelScoredT - FunnelBornT);
		}
		F1->NotifyMobKill(Killer, DropCrystals, bThrall, ModelKey, bWasGold, CaptureBy.IsValid(),
		                  CaptureBy.IsValid() ? TurfLordAtCapture.Get() : nullptr,    // v45 §6 上納
		                  CaptureBy.IsValid() && bStealClaimCapture, bActivePE, IsSilver());                 // v46 §3b-1 強奪 ×1.25
	}
	CaptureBy = nullptr;
}

// ---- v35（docs/36 §2・§4）--------------------------------------------------------------
void AXGearMob::CaptureMob(AXGearPawn* Capturer)
{
	// 🔴 v38 §4: 即時撃破をやめ、**浮上輸送**へ。得点は 25m 到達で確定（DieMob は StartLevitation → 到達時）
	StartLevitation(Capturer);
}

void AXGearMob::StartLevitation(AXGearPawn* Capturer)
{
	if (MobState == EMobState::Dead || MobState == EMobState::Return || bLevitating)
	{
		return;
	}
	bLevitating = true;
	bFalling = false;
	LevitateBy = Capturer;
	LevitateStartZ = GetActorLocation().Z;
	LevitateTint = Capturer ? Capturer->GetTintColor() : FLinearColor(0.3f, 0.7f, 1.f);
	// 🔴 v39 §1: 浮上速度 = **捕獲者のネット Lv**（低 Lv ほど遅い = 長く晒される = 撃ち落とされやすい）
	LevitateRiseMps = Capturer ? Capturer->NetRiseMps() : CAP_RiseMps;
	// 🔴 v43 §3: **級×ネット Lv の所要表**（25m 線）が正。速度 = 25m / 表[級][Lv]（span 除算なし = 定速）。
	//   機体 v2 のネット軸（×0.80〜1.30）は所要を割る（= 速い機体は表より速い。期待値も同倍で補正）。
	LevitateT0 = GetWorld()->GetTimeSeconds();
	bV43FlatRise = XGearMatchV43();
	LevitateExpectSec = 0.f;
	if (bV43FlatRise)
	{
		const float Span43 = GameplaySpanM();
		int32 Cls = 3;
		for (int32 c = 0; c < 3; ++c) { if (Span43 < V43::ClassMaxSpan[c]) { Cls = c; break; } }
		const int32 Lv = Capturer ? FMath::Clamp(Capturer->EffNetLevel(), 1, 3) : 1;   // v44 §6: アイテム込み
		float AxisMul = Capturer ? ProfileNetRiseMul(Capturer->ProfileNetAxis()) : 1.f;
		// 🔴 v49 §6（docs/49 / docs/31 v6）: 縄張り機能は**全廃** — turf はシールドポッドへ転生。
		//   v45 §6b の自縄張り +25% 浮上・20% 上納の記録はここから除去（TurfLordAtCapture は常に null）
		TurfLordAtCapture = nullptr;
		LevitateExpectSec = V43::RiseSec[Cls][Lv - 1] / FMath::Max(0.05f, AxisMul);
		LevitateRiseMps = CAP_ScoreLineM / FMath::Max(0.1f, LevitateExpectSec);
	}
	// 🔴 v46 §3b-1 奪取マーク: 撃墜者の 8s 窓内に**その本人**が捕獲した = 強奪成立（得点は到達時 ×1.25）
	bStealClaimCapture = false;
	if (Capturer && StealMarkBy.IsValid() && StealMarkBy.Get() == Capturer
	    && GetWorld()->GetTimeSeconds() <= StealMarkUntil)
	{
		bStealClaimCapture = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[CONTEST] 強奪成立 %s（撃墜→%.1fs 内に自分で捕獲 = 奪取権の行使。得点は 25m 到達で ×%.2f）"),
		       *Capturer->GetName(),
		       float(GetWorld()->GetTimeSeconds() - (StealMarkUntil - V46::StealMarkSec)),
		       V46::StealBonusMul);
	}
	// §3b-2 空の価値: 浮上中の潜在得点を全員へ（NotifyMobKill と同じ級表プレビュー。turf/奪取の倍率は含めない）
	if (AXGearF1GameMode* PGm = AXGearF1GameMode::Get(GetWorld()))
	{
		CargoPts = PGm->MobPtsPreview(ModelKey, bThrall, bGold);
		if (bStealClaimCapture) { CargoPts *= V46::StealBonusMul; }
	}
	SetActorEnableCollision(false);   // 浮上中は Clash/接触の対象外（輸送物）
	UpdateLevitateFx();
	// 🔴 v39 §2: 捕獲ドローンを出現させ PE を吊る（バルーンが被弾点・浮上は本 Mob が駆動）
	{
		FActorSpawnParameters DSP;
		DSP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearCaptureDrone* Drone = GetWorld()->SpawnActor<AXGearCaptureDrone>(
				AXGearCaptureDrone::StaticClass(),
				GetActorLocation() + FVector(0.f, 0.f, DRONE_HangM * M2CM), FRotator::ZeroRotator, DSP))
		{
			Drone->Setup(this, Capturer);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 捕獲成立 → 浮上開始 %s（差し渡し %.2fm / by %s Lv%d 基準 %.1fm/s / 得点ライン %.0fm）"
	            " — 上がりきるまで自分のものではない"),
	       *ModelKey, GameplaySpanM(), Capturer ? *Capturer->GetName() : TEXT("×"),
	       Capturer ? Capturer->NetLevel : 0, LevitateRiseMps, CAP_ScoreLineM);
}

void AXGearMob::KnockDownLevitation(AXGearPawn* By)
{
	if (!bLevitating)
	{
		return;
	}
	// 🔴 v46 §3b-1/3: 落とす前に「誰の獲物を・誰が撃ったか」を精算する
	//   ① 撃墜者へ**奪取マーク 8s**（撃墜→強奪の動線。得点は付与しない = 既裁定不変）
	//   ② 獲物の主が人間なら**獲物警報**（音 + HUD。守るか捨てるかの判断を生む）
	if (By && By != LevitateBy.Get())
	{
		StealMarkBy = By;
		StealMarkUntil = GetWorld()->GetTimeSeconds() + V46::StealMarkSec;
		UE_LOG(LogTemp, Warning,
		       TEXT("[CONTEST] 奪取権 %s → %s（%.0fs 窓・この間に自分で捕獲 = +%.0f%%）"),
		       *By->GetName(), *ModelKey, V46::StealMarkSec,
		       (V46::StealBonusMul - 1.f) * 100.f);
	}
	if (AXGearPawn* Ow = LevitateBy.Get())
	{
		if (Ow->IsPlayerControlled() && By != Ow)
		{
			Ow->StartPreyAlarm();
		}
	}
	bStealClaimCapture = false;   // 撃墜された時点でこの浮上の強奪状態は消滅（マークは新規に付与済み）
	CargoPts = 0.f;
	bLevitating = false;
	bFalling = true;
	LevitateBy = nullptr;   // 🔴 妨害者に得点は入らない（落として振り出しに戻すだけ）
	RestoreMobGlowColor();
	AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(),
	                             FLinearColor(0.9f, 0.9f, 1.0f), 0.5f);   // 網が裂ける
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 🔴 撃墜 %s（by %s / 網が裂けて落下 → 中立に戻る = 誰でも再捕獲可 / "
	            "妨害者に得点なし）"),
	       *ModelKey, By ? *By->GetName() : TEXT("?"));
}

void AXGearMob::UpdateLevitateFx()
{
	XGEAR_GT_SCOPE("Mob.UpdateLevitateFx");
	// 網の自機色に光る = 誰の獲物かが空に見える（MobGlow を捕獲者色へ・強度は UpdateMobLights が管理）
	if (MobGlow)
	{
		MobGlow->SetLightColor(LevitateTint.ToFColor(true));
	}
}

void AXGearMob::RestoreMobGlowColor()
{
	// 🔴 v47 §5b 階級発光（Ric 指定）: 「あの光の色は高 PE だ」が地上でも空でも読める —
	//   HUD でなく世界が語る（▲プレートの置換）。金は従来色が優先（金の言語は不変）。
	//   S=橙(弱) / M=橙(明) / L=赤橙 / XL=白熱(白金)。強度も階級で（V47::ClassGlowLm）。
	if (MobGlow)
	{
		if (bGold)
		{
			MobGlow->SetLightColor(FColor(255, 210, 90));
			return;
		}
		static const FColor ClassCol[4] = {
			FColor(255, 150, 50),    // S 橙（弱・現行）
			FColor(255, 185, 70),    // M 橙（明）
			FColor(255, 95, 35),     // L 赤橙
			FColor(255, 242, 215)};  // XL 白熱（白金）
		MobGlow->SetLightColor(ClassCol[ClassIdx()]);
		// 🔴 v62-16 ■10: 半径も階級で変える（= 照らす床の広さが規模を語る）。
		//   `xgear.MobGlowScale 0` で従来の 6m 固定へ復帰。
		if (GXGearMobGlowScale != 0)
		{
			MobGlow->SetAttenuationRadius(V47::ClassGlowRM[ClassIdx()] * M2CM);
		}
	}
}

// v47 §5b/§5c: 級 index（0=S..3=XL）— V43 級境界の単一真実源から
int32 AXGearMob::ClassIdx() const
{
	const float Span = GameplaySpanM();
	for (int32 c = 0; c < 3; ++c)
	{
		if (Span < V43::ClassMaxSpan[c]) { return c; }
	}
	return 3;
}

float AXGearMob::GameplaySpanM() const
{
	return (RigSpanOverrideM > 0.f) ? RigSpanOverrideM : MobSpanM(ModelKey);
}

void AXGearMob::RigMoveHome(const FVector& LocCm)
{
	SpawnLoc = LocCm;
	WanderTarget = LocCm;
	SetActorLocation(LocCm);
	DiagNoteZ(TEXT("配置（Spawn 時）"));
	ActiveMoveDiagPrev = LocCm;   // v59 §2: 移送は走行に数えない（基準を今の位置へ）
	if (MobState == EMobState::Return)
	{
		SetMobState(EMobState::Idle);   // 既に Return に落ちていた個体も的に戻す
	}
}

void AXGearMob::RigSetSpanOverride(float SpanM)
{
	RigSpanOverrideM = SpanM;
	if (SpanM > 0.f)
	{
		const float Asset = MobAssetSpanM(ModelKey);
		if (Asset > 0.01f)
		{
			SetActorScale3D(FVector(SpanM / Asset));   // 見た目も一致させる（検査は絵と揃える）
		}
		UE_LOG(LogTemp, Warning, TEXT("[MOB] リグ: %s の寸法を %.2fm に強制（境界 A/B 用）"),
		       *ModelKey, SpanM);
	}
}

void AXGearMob::DrawTelegraph(const FMobAttack& A, float Alpha) const
{
	XGEAR_GT_SCOPE("Mob.DrawTelegraph");
	// 赤デカール表現（判定範囲そのもの / R-3）— 既存流儀の Debug 形状
	const FVector Base(GetActorLocation().X, GetActorLocation().Y,
	                   GroundZ(GetActorLocation().X, GetActorLocation().Y) + 12.f);
	const FColor Col = FColor(255, FMath::Clamp(int32(120 * (1.f - Alpha)), 0, 120), 0);
	const float Thick = 4.f + 8.f * Alpha;
	switch (A.Shape)
	{
	case 0:
		DrawDebugCircle(GetWorld(), Base, A.RangeM * M2CM, 40, Col, false, -1.f, 0, Thick,
		                FVector(1, 0, 0), FVector(0, 1, 0), false);
		break;
	case 1:
	{
		const FVector F = AimDir.GetSafeNormal2D();
		DrawDebugLine(GetWorld(), Base, Base + F.RotateAngleAxis(A.ShapeParam * 0.5f, FVector::UpVector) * A.RangeM * M2CM, Col, false, -1.f, 0, Thick);
		DrawDebugLine(GetWorld(), Base, Base + F.RotateAngleAxis(-A.ShapeParam * 0.5f, FVector::UpVector) * A.RangeM * M2CM, Col, false, -1.f, 0, Thick);
		DrawDebugLine(GetWorld(), Base + F.RotateAngleAxis(A.ShapeParam * 0.5f, FVector::UpVector) * A.RangeM * M2CM,
		              Base + F.RotateAngleAxis(-A.ShapeParam * 0.5f, FVector::UpVector) * A.RangeM * M2CM, Col, false, -1.f, 0, Thick);
		break;
	}
	case 2:
	{
		const FVector F = AimDir.GetSafeNormal2D();
		const FVector S = FVector::CrossProduct(FVector::UpVector, F) * MOB_LineWidthM * 0.5f * M2CM;
		DrawDebugLine(GetWorld(), Base + S, Base + S + F * A.RangeM * M2CM, Col, false, -1.f, 0, Thick);
		DrawDebugLine(GetWorld(), Base - S, Base - S + F * A.RangeM * M2CM, Col, false, -1.f, 0, Thick);
		break;
	}
	case 3:
		DrawDebugCircle(GetWorld(), Base, A.RangeM * M2CM, 40, Col, false, -1.f, 0, Thick,
		                FVector(1, 0, 0), FVector(0, 1, 0), false);
		DrawDebugCircle(GetWorld(), Base, A.ShapeParam * M2CM, 48, Col, false, -1.f, 0, Thick,
		                FVector(1, 0, 0), FVector(0, 1, 0), false);
		break;
	default:
		break;
	}
}

bool AXGearMob::ShapeHit(const FMobAttack& A, const FVector& TargetLoc) const
{
	const FVector To = TargetLoc - GetActorLocation();
	const float DistM = To.Size2D() / M2CM;
	const FVector Dir = To.GetSafeNormal2D();
	switch (A.Shape)
	{
	case 0:
		return DistM <= A.RangeM;
	case 1:
		return DistM <= A.RangeM
			&& FVector::DotProduct(AimDir.GetSafeNormal2D(), Dir)
			>= FMath::Cos(FMath::DegreesToRadians(A.ShapeParam * 0.5f));
	case 2:
	{
		const FVector F = AimDir.GetSafeNormal2D();
		const float Along = FVector::DotProduct(To, F) / M2CM;
		const float Side = FMath::Abs(FVector::DotProduct(To, FVector::CrossProduct(FVector::UpVector, F))) / M2CM;
		return Along >= 0.f && Along <= A.RangeM && Side <= MOB_LineWidthM * 0.5f;
	}
	case 3:
		return DistM >= A.RangeM && DistM <= A.ShapeParam;
	default:
		return false;
	}
}

void AXGearMob::DoActiveHit(const FMobAttack& A)
{
	AXGearPawn* T = TopHate();
	bool bHit = false;
	if (T && ShapeHit(A, T->GetActorLocation()))
	{
		bHit = true;
		T->TakeClashDamage(A.Dmg);
		T->ApplyRpmShock(A.RpmShock);
		T->ApplyClashKnockback((T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D(), A.KbMps);
	}
	UE_LOG(LogTemp, Log, TEXT("[MOB] %s %s ACTIVE → %s"), *ModelKey, A.Name,
	       bHit ? TEXT("命中") : TEXT("空振り（回避成立）"));
}

// ---- v21 M-3 取り込まれた者（docs/30 §15.2）----------------------------------------
// 🔴 新規アセット 0。印は**紫の発光**（寄生 E-1 と同じ流儀 = 既存の色言語を使う）。
void AXGearMob::MakeThrall()
{
	if (bThrall || MobState == EMobState::Dead)
	{
		return;
	}
	if (bGold)
	{
		EndGold(false);   // v31: 取り込みが金を上書きする（王 > 事件。同時に 2 色は嘘になる）
	}
	bThrall = true;
	// 🔴 v30 不具合32（二分探索 G5 = 実測 −1.8ms/20体）: 紫ライトを**追加しない**。
	//    既存の機体ライト（橙）を紫へ**塗り替える** = ライトの数 ±0 で「変質の印」を出す。
	//    色が変わる方が「同じ個体が変質した」を正しく伝える（新しい光が増えると別物に見える）。
	//    旧 ThrallFx（+2600lm/16m ×20 体）は廃止。xgear.ThrallLight 0 = 塗り替えもしない（無印）。
	if (GXGearThrallLight != 0)
	{
		const FColor Purple = FLinearColor(0.62f, 0.18f, 1.0f).ToFColor(true);
		if (MobGlow)
		{
			MobGlow->SetLightColor(Purple);   // 強度は UpdateMobLights が一元管理（×1.4 + 近距離キャップ）
		}
		if (MobHeadlight)
		{
			MobHeadlight->SetLightColor(Purple);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[KING] 取り込み %s — 逃げず自機へ向かう（**攻撃はしない** = 設計変更3 維持 / "
	            "得点 ×%.1f = 怖いが美味い / 印 = 機体灯の紫化・ライト増なし）"),
	       *ModelKey, KING_ThrallScoreMul);
}

// ---- v31 タスク3: 群れの反撃形質（docs/19 社会 aggro の転用 / docs/26 §10）------------------
// thrall と同じ **FSM バイパス**構造: 攻撃経路（Windup/Active）に入らないことが機械的に保証される。
void AXGearMob::StartAvenge(AXGearPawn* Killer, const TCHAR* DeadKey)
{
	if (!Killer || MobState == EMobState::Dead || bThrall)
	{
		return;
	}
	AvengeUntil = GetWorld()->GetTimeSeconds() + PACK_AvengeSec;
	AvengeTarget = Killer;
	AddHate(Killer, 8.f);   // 反撃明けも記憶は残る（社会 aggro の流儀）
	UE_LOG(LogTemp, Log, TEXT("[MOB] %s 群れ反撃: 同種 %s の死 → %s へ収束（×%.2f / %.0fs）"),
	       *ModelKey, DeadKey, *Killer->GetName(), PACK_AvengeSpeedMul, PACK_AvengeSec);
}

bool AXGearMob::IsAvenging() const
{
	return AvengeUntil > 0.0 && GetWorld()->GetTimeSeconds() < AvengeUntil && AvengeTarget.IsValid();
}

// ---- v31 タスク3/4: 金の PE（docs/26 §10 / 新規アセット 0 = 灯の塗り替え + エンジン円柱）--------
// 🔴 取り込み個体も金になれる（初回実測: 240s 以降は全 PE が thrall で候補が構造的に 0 だった）。
//    倍率は重ねず max（NotifyMobKill 側）。金の間は灯が金 = 王の紫より事件が前に出る（30s だけ）。
// ══════ 🔴 v160 §2: **賞の等級**（倍率と見た目を同時に決める唯一の口）══════
//   🔴 ここを通す限り「×2 なのに金色」「×3 なのに別色」は**書けない**。
//      呼び出し側は等級を選ぶだけで、倍率も色も付いてくる（§5.30 を構造で保つ）。
void AXGearMob::SetPrize(EXGearPrize T, bool bPermanent)
{
	using namespace XGearTuning;
	if (Prize == T || MobState == EMobState::Dead) { return; }
	Prize = T;
	if (T == EXGearPrize::Gold)
	{
		// 金 = ×3 + 金色の見え（王の刻の専有）
		if (bPermanent) { MakeGoldPermanent(); } else { MakeGold(); }
		return;
	}
	if (T == EXGearPrize::Silver)
	{
		// 銀 = ×2 + 青白。🔴 **金色にはしない**（MakeGold/MakeGolden を呼ばない）
		if (MobGlow)
		{
			MobGlow->SetLightColor(V134::SilverTint.ToFColor(true));
			MobGlow->SetIntensity(V134::SilverLightLm);
			MobGlow->SetAttenuationRadius(V134::SilverLightRM * M2CM);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRIZE] 銀 **%s**（×%.0f / 青白 = 王の刻の外の賞 / 金色にはしない）"),
		       *ModelKey, V134::SilverScoreMul);
	}
}

void AXGearMob::MakeGold()
{
	if (bGold || MobState == EMobState::Dead)
	{
		return;
	}
	bGold = true;
	GoldUntil = GetWorld()->GetTimeSeconds() + EVT_GoldDurSec;
	// ══════ 🔴 v158 §1: **×3 を付けたら、必ず金色の見えも付く** ══════
	//   呼び出し側に任せない。ここで一緒に付けることで、
	//   「×3 なのに金色でない個体」が**構造上作れなくなる**（§5.30 を機構で守る）。
	//   ⚪ MakeGolden は bGolden で二重適用を防いでいるので再入しても安全。
	MakeGolden();
	const FColor Gold = FLinearColor(1.0f, 0.78f, 0.18f).ToFColor(true);
	if (MobGlow)
	{
		MobGlow->SetLightColor(Gold);   // 強度は UpdateMobLights（×EVT_GoldLightMul + 近距離キャップ）
	}
	if (MobHeadlight)
	{
		MobHeadlight->SetLightColor(Gold);
	}
	// 🔴 v51 §4（docs/50・Ric 裁定）: **金柱は撤廃** — 金 PE の告知 = 本体の金発光 +
	//   戦況アナウンスのみ（柱状ライトは PE から全廃 = 読みの純化）。
	UE_LOG(LogTemp, Warning,
	       TEXT("[MOB] %s **金に変異**（×%.0f 点 / %.0fs / 柱なし = 本体金発光のみ v51 §4）— 強制的な交差点"),
	       *ModelKey, EVT_GoldScoreMul, EVT_GoldDurSec);
	// v51 §4: 告知はアナウンスが担う（柱の代替・事実のみ = §2.1）
	if (AXGearF1GameMode* AGm = AXGearF1GameMode::Get(GetWorld()))
	{
		AGm->Announce(2, TEXT("金の獲物が現れた"));
	}
}

// 🔴 v43 §2b ラストゴールド: 期限なしの金。捕獲されるまで金のまま（300s の逆転の一手が消えない）
void AXGearMob::MakeGoldPermanent()
{
	MakeGold();
	if (bGold)
	{
		GoldUntil = 1e12;   // 実質無期限（試合 360s に対し十分）。EndGold は捕獲/撃破時のみ
	}
}

// 🔴 v43 §2a 生態: 種の入れ替え。メッシュ/スペック/HP/寸法/巣を新種へ焼き直す（幕の構成 = 生態）。
//   資産は無加工（一様スケールのみ = v35 と同型）。メッシュが取れない場合は**入れ替えを中止**して
//   ログ（黙って甘くしない = CLAUDE.md §8。旧種のまま生き続ける = 経済は成立し続ける）。
void AXGearMob::RespecModel(const FString& NewKey, const FVector* NewLocCm)
{
	const XGearTuning::FMobSpec* NewSpec = nullptr;
	for (const FMobSpec& S : MobSpecs)
	{
		if (NewKey == S.Key)
		{
			NewSpec = &S;
			break;
		}
	}
	if (!NewSpec)
	{
		UE_LOG(LogTemp, Error, TEXT("[ECON] 🔴 RespecModel: %s に MobSpecs なし → 入れ替え中止"), *NewKey);
		return;
	}
	// メッシュ差し替え（02_import の配置規約 = /Game/XGear/AI/<KEY>/<KEY>_ai/StaticMeshes/<KEY>_ai）
	const FString MeshPath = FString::Printf(
		TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *NewKey, *NewKey, *NewKey, *NewKey);
	UStaticMesh* NewMesh = LoadObject<UStaticMesh>(nullptr, *MeshPath);
	if (!NewMesh)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[ECON] 🔴 RespecModel: %s のメッシュ不在（%s）→ 入れ替え中止（旧種 %s のまま）"),
		       *NewKey, *MeshPath, *ModelKey);
		return;
	}
	const FString OldKey = ModelKey;
	if (Mesh)
	{
		Mesh->SetStaticMesh(NewMesh);
	}
	ModelKey = NewKey;
	Spec = NewSpec;
	MobHealth = Spec->Hp;
	HealthMax = Spec->Hp;
	MobMassRel = Spec->Mass;
	MobEdgeSharpness = Spec->Edge;
	// 寸法 = MobSpanM を実寸へ焼く（v35 と同一式）
	{
		const float Want = MobSpanM(ModelKey);
		const float Asset = MobAssetSpanM(ModelKey);
		if (Asset > 0.01f)
		{
			SetActorScale3D(FVector(Want / Asset));
		}
	}
	SetupPresence();   // 🔴 v62 §2b: 大 PE（L/XL）なら足元の光の環を新寸法で構築/更新
	// 巣ごと移送（王の刻の中央バイアス = RigMoveHome と同じ流儀。Return 素通りを作らない）
	if (NewLocCm)
	{
		SetActorLocation(*NewLocCm);
		DiagNoteZ(TEXT("Respec 中央湧き"));
		SnapToGround(TEXT("Respec 中央湧き"));   // v44 §3-2: 新寸法の実バウンズで接地
		SpawnLoc = GetActorLocation();
		WanderTarget = SpawnLoc;
		ActiveMoveDiagPrev = SpawnLoc;   // v59 §2: 移送は走行に数えない
	}
	else
	{
		SetActorLocation(SpawnLoc);
		SnapToGround(TEXT("Respec 巣"));
		SpawnLoc = GetActorLocation();
		ActiveMoveDiagPrev = SpawnLoc;   // v59 §2: 移送は走行に数えない
	}
	UE_LOG(LogTemp, Warning, TEXT("[CAP-AIR] 解除元=RespecModel %s（%s）死後%.1fs"),
	       *GetName(), *ModelKey, SecondsSinceDeath());
	SetActorHiddenInGame(false);
	SetActorEnableCollision(true);
	SetMobState(EMobState::Idle);
	UE_LOG(LogTemp, Log, TEXT("[ECON] 生態入れ替え %s → %s（span %.2fm / hp %.0f%s）"),
	       *OldKey, *ModelKey, MobSpanM(ModelKey), Spec->Hp,
	       NewLocCm ? TEXT(" / 中央バイアス湧き") : TEXT(""));
	// ══════ 🔴 v157 §2: **級が決まった直後に階級発光を適用する** ══════
	//   実測で露見: 半径が**全階級 6.0m**（= 生成時の既定）のままだった。
	//   原因 = 階級発光を入れる  が
	//   **撃墜からの復帰でしか呼ばれていなかった**（呼び出し元 1 箇所）。
	//   → 湧き・種の差し替えで級が決まるここでも呼ぶ。
	//   ⚪ 値そのもの（V47::ClassGlowLm / ClassGlowRM）は既存のまま。配線だけ直す。
	RestoreMobGlowColor();

}

void AXGearMob::EndGold(bool bKilled)
{
	if (!bGold)
	{
		return;
	}
	bGold = false;
	GoldUntil = -1.0;
	if (GoldPillar)
	{
		GoldPillar->DestroyComponent();
		GoldPillar = nullptr;
	}
	// 復元先は現在の身分に従う: thrall = 紫（v30 の塗り替え値）/ 通常 = 橙（BeginPlay と同値）。
	// 強度は UpdateMobLights が一元管理
	const FColor Back = bThrall ? FLinearColor(0.62f, 0.18f, 1.0f).ToFColor(true)
	                            : FColor(255, 150, 50);
	if (MobGlow)
	{
		MobGlow->SetLightColor(Back);
	}
	if (MobHeadlight)
	{
		MobHeadlight->SetLightColor(bThrall ? Back : FColor(255, 170, 80));
	}
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		F1->NotifyGoldEnd(this, bKilled);
	}
	UE_LOG(LogTemp, Log, TEXT("[MOB] %s 金の変異 解除（%s）"), *ModelKey,
	       bKilled ? TEXT("撃破") : TEXT("時間切れ"));
}

// ---- v32 タスク0: PE 光球の是正（docs/32 §1）------------------------------------------
// Ric スクショ所見: 橙ライトがブルーム飽和し、近距離で本体より大きな光球に見える。
// 対処 = **近い観測者にだけ強度を絞る**（ORB_PillarNearM「近い者に柱は不要」と同じ流儀）。
// 遠距離の視認（盤面情報）は不変。強度の書き込みをここへ一元化（thrall 脈動も統合 =
// SetIntensity の書き手が散っていると近距離キャップが毎フレーム上書き合戦になるため）。
float AXGearMob::MobGlowBaseLm() const
{
	if (bGold)
	{
		return VIS_MobLightLm * EVT_GoldLightMul;
	}
	if (bThrall && GXGearThrallLight != 0)
	{
		return VIS_MobLightLm * 1.4f;
	}
	// 🔴 v47 §5b: 通常時の基準強度も階級で（S 弱 → XL 白熱。色と合わせ「値の光の言語」の二本柱）
	return V47::ClassGlowLm[ClassIdx()];
}

float AXGearMob::NearDimK() const
{
	if (GXGearMobNearCap == 0)
	{
		return 1.f;   // A/B: v31 挙動（キャップなし）
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P)
	{
		return 1.f;
	}
	const float D = FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM;
	if (D >= VIS_MobLightNearM)
	{
		return 1.f;
	}
	return FMath::Lerp(VIS_MobLightNearMul, 1.f, D / VIS_MobLightNearM);
}

void AXGearMob::UpdateMobLights()
{
	XGEAR_GT_SCOPE("Mob.UpdateMobLights");
	// v33 §7 棚卸し: 光球是正（v32 タスク0）は実写 A/B のみで、ランタイムログが無く
	// 「実装されているか」を冷ランで機械判定できなかった → 起動一度だけ実在を宣言する
	static bool bLoggedOnce = false;
	if (!bLoggedOnce)
	{
		bLoggedOnce = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[VIS] PE 光球是正 v32: フェード %.0fm / 近接キャップ ×%.2f @%.0fm（A/B = xgear.MobLightNearCap）"),
		       VIS_MobLightCullM, VIS_MobLightNearMul, VIS_MobLightNearM);
	}
	const float NearK = NearDimK();
	if (MobGlow)
	{
		float K = NearK;
		if (bThrall && !bGold && GXGearThrallLight != 0)
		{
			// 王の呼吸に同期して明滅（M-2 と同周期 = 同じ存在の一部に見える。v21 から移設）
			const float Ph = FMath::Sin(2.f * PI * GetWorld()->GetTimeSeconds() / KING_PulseSec);
			K *= (1.f + 0.3f * Ph);
		}
		MobGlow->SetIntensity(MobGlowBaseLm() * K);   // SetIntensity = 軽経路（v30 実測）
	}
	if (MobHeadlight)
	{
		// 🔴 v42.2 BallFix: PE 前照灯（暖色の球の主因）も強度↓+コーン絞り+光条↓。**基準値から**毎フレーム
		//   計算する（現在値を読むと段階が毎フレーム重畳して破綻するため）。0=OFF なら素通り = v42.1 完全復帰。
		float MLm = HL_Lm * HL_MobMul * NearK;
		float MOuter = HL_OuterDeg;
		float MVol = HL_VolScatterBot;
		XGearBallFixHeadlight(MLm, MOuter, MVol);
		MobHeadlight->SetIntensity(MLm);
		if (!FMath::IsNearlyEqual(MobHeadlight->OuterConeAngle, MOuter, 0.1f))
		{
			MobHeadlight->SetOuterConeAngle(MOuter);
			MobHeadlight->SetInnerConeAngle(MOuter * (HL_InnerDeg / HL_OuterDeg));
		}
		if (!FMath::IsNearlyEqual(MobHeadlight->VolumetricScatteringIntensity, MVol, 0.02f))
		{
			MobHeadlight->SetVolumetricScatteringIntensity(MVol);
		}
	}
}


// ============================ v52 §2 活性 PE（docs/51 §2）============================
void AXGearMob::MakeActivePE(const FString& ActKey, float SpeedMul, float TargetHM, float SpanM)
{
	if (bActivePE)
	{
		return;
	}
	bActivePE = true;
	ActivePEKey = ActKey;
	ActiveSpeedMul = FMath::Clamp(SpeedMul, 1.f, 4.f);
	// ① rig（あれば）へ差し替え — 無ければ現行メッシュのまま活性挙動だけ効く（段階移行の前例）
	const FString SkelPath = FString::Printf(
		TEXT("/Game/XGear/AI/%s/skel/SK_%s.SK_%s"), *ActKey, *ActKey, *ActKey);
	if (USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr, *SkelPath))
	{
		ActiveSkel = NewObject<USkeletalMeshComponent>(this, TEXT("ActiveSkel"));
		ActiveSkel->SetupAttachment(RootComponent);
		ActiveSkel->RegisterComponent();
		ActiveSkel->SetSkeletalMesh(SK);
		ActiveSkel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ActiveSkel->SetCastShadow(false);
		XGearApplyUro(ActiveSkel, *ActKey);   // v52: 活性 PE の rig にも URO（tris が重い個体対策）
		// 級に合わせて conform（資産の取込倍率は信じない = 実測から算出）
		const float RawM = FMath::Max(0.05f, SK->GetBounds().BoxExtent.GetMax() * 2.f / M2CM);
		ActiveSkel->SetWorldScale3D(FVector(SpanM / RawM));
		const FString AnimPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/skel/A_%s_walk.A_%s_walk"), *ActKey, *ActKey, *ActKey);
		if (UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *AnimPath))
		{
			ActiveSkel->PlayAnimation(Anim, true);
		}
		if (Mesh) { Mesh->SetHiddenInGame(true); }   // 静的 → rig へ（見た目の二重を避ける）
		// 🔴 v59 §2: rig でバウンズが変わった → **再接地**（さもないと旧オフセットのまま浮く）。
		ActiveSkel->UpdateBounds();
		SnapToGround(TEXT("rig 適用後の再接地（v59 §2）"));
		const float GapCm = [&]() {
			const FBoxSphereBounds B = ActiveSkel->Bounds;
			const float GZ = GroundZ(GetActorLocation().X, GetActorLocation().Y);
			return (B.Origin.Z - B.BoxExtent.Z) - GZ;
		}();
		UE_LOG(LogTemp, Warning,
		       TEXT("[ACTIVE] %s rig 適用: SK 実測 %.2fm → conform %.2fm / 速度 ×%.1f / "
		            "**接地ギャップ %.1fcm** %s"),
		       *ActKey, RawM, SpanM, ActiveSpeedMul, GapCm,
		       (FMath::Abs(GapCm) < 15.f) ? TEXT("✅ 接地") : TEXT("🔴 浮遊/埋没（不具合64）"));
	}
	else
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[ACTIVE] %s rig 未取込 → 現行メッシュのまま活性化（挙動と的は有効・段階移行）"),
		       *ActKey);
	}
	// ② 的（バルーン文法の流用 = 上部の球・PE 固有色。ショットで破裂 → 沈静）
	if (UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		ActiveTargetComp = NewObject<UStaticMeshComponent>(this, TEXT("ActiveTarget"));
		ActiveTargetComp->SetupAttachment(RootComponent);
		ActiveTargetComp->RegisterComponent();
		ActiveTargetComp->SetStaticMesh(Sphere);
		ActiveTargetComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ActiveTargetComp->SetCastShadow(false);
		ActiveTargetComp->SetRelativeLocation(FVector(0.f, 0.f, TargetHM * M2CM));
		ActiveTargetComp->SetUsingAbsoluteScale(true);
		ActiveTargetComp->SetWorldScale3D(FVector(V52::TargetRM * 2.f / 1.f * 0.5f));
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
				this, FLinearColor(2.0f, 0.5f, 1.6f), 2.2f))
		{
			ActiveTargetComp->SetMaterial(0, Mid);   // PE 固有色（マゼンタ系 = 的の識別）
		}
	}
	// 🔴 v62 §1b（不具合66 = バルーン欠落）: **個体ごとに**バルーンの生成経路を記録する。
	//   欠落個体があれば条件（rig 有無・的の高さ・登場経路）を名指しできる。
	UE_LOG(LogTemp, Warning,
	       TEXT("[ACTIVE] %s バルーン生成: %s / rig=%s / 的高さ %.1fm / span %.1fm（欠落なら条件をここで特定）"),
	       *GetName(),
	       ActiveTargetComp ? TEXT("✅ 有") : TEXT("🔴 無（欠落 = 不具合66）"),
	       (bActivePE && ActiveSkel) ? TEXT("有") : TEXT("無"),
	       TargetHM, SpanM);
	// 🔴 v59 §2: 活性化直後から**走り出す**（起動直後の静止サンプルを作らない）。
	//   待ち 0・その場で最初の徘徊目標を引いて Wander へ。診断の基準も今の位置へ。
	WanderWait = 0.f;
	{
		const float Ang = FMath::FRandRange(0.f, 2.f * PI);
		const float R = FMath::FRandRange(6.f, V59::ActiveWanderRM) * M2CM;
		WanderTarget = GetActorLocation() + FVector(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, 0.f);
	}
	SetMobState(EMobState::Wander);
	ActiveMoveDiagPrev = GetActorLocation();
	ActiveMoveDiagT = 0.f;
	ActiveStuckPrev = GetActorLocation();
	ActiveStuckT = 0.f;
	UE_LOG(LogTemp, Warning,
	       TEXT("[ACTIVE] 活性 PE 登場 %s（%s / 速度 ×%.1f / 的 高さ %.1fm・半径 %.1fm / 級 ×%.1f）"),
	       *ActKey, *ModelKey, ActiveSpeedMul, TargetHM, V52::TargetRM, V52::ActiveScoreMul);
}

FVector AXGearMob::GetActiveTargetLoc() const
{
	return ActiveTargetComp ? ActiveTargetComp->GetComponentLocation()
	                        : GetActorLocation() + FVector(0, 0, 200.f);
}

void AXGearMob::PopActiveTarget(AXGearPawn* By)
{
	if (!bActivePE || bTargetPopped)
	{
		return;
	}
	bTargetPopped = true;
	SedateT = V52::SedateSec;
	if (ActiveTargetComp)
	{
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActiveTargetLoc(),
		                             FLinearColor(2.0f, 0.5f, 1.6f), 0.7f);
		ActiveTargetComp->SetHiddenInGame(true);
	}
	// 優先権 = v46 の奪取マークを流用（「撃った者に付く = 狡猾さの報酬」の既存文法）
	if (By)
	{
		StealMarkBy = By;
		StealMarkUntil = GetWorld()->GetTimeSeconds() + V52::ActiveClaimSec;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ACTIVE] 🔴 的 破裂 → 沈静 %s（%.0fs・移動 ×%.2f / 優先権 %.0fs → %s）"),
	       *ActivePEKey, V52::SedateSec, V52::SedateSpeedK, V52::ActiveClaimSec,
	       By ? *By->GetName() : TEXT("?"));
}

// 🔴 v62-8 §1（docs/13 §25 円盤禁止法）: 大 PE の存在感。
//   旧 v62 §2b は「足元の光の環」= Cylinder を Z=0.05 に潰して地面へ敷いていた。
//   Ric 実走でこれが**平たい発光楕円**として読めた（法の違反そのもの）。
//   新実装 = **メッシュ自身に ×1.02 で被せる薄い外殻**（M_XG_Bleed = フレネル縁 × 高さ階調 × 斑）。
//   面を敷かないので、どの角度から見ても円盤にならない（構造的な適法性）。
//   ロールバック = `xgear.BigPeFootRing 1`（旧円盤を復活。台帳保持・既定 0 = 退役）。
void AXGearMob::SetupPresence()
{
	const float Span = GameplaySpanM();
	if (Span < V62P::BigPeSpanThreshM)
	{
		if (FootRing) { FootRing->SetVisibility(false); }
		if (BleedShell) { BleedShell->SetVisibility(false); }
		return;
	}
	if (GXGearBigPeFootRing != 0)
	{
		// ---- 退役経路（ロールバック専用・既定では通らない）----
		if (!FootRing)
		{
			if (UStaticMesh* Disc = LoadObject<UStaticMesh>(nullptr,
					TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
			{
				FootRing = NewObject<UStaticMeshComponent>(this, TEXT("FootRing"));
				FootRing->SetupAttachment(RootComponent);
				FootRing->RegisterComponent();
				FootRing->SetStaticMesh(Disc);
				FootRing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				FootRing->SetCastShadow(false);
				FootRing->SetUsingAbsoluteScale(true);
				FootRingMid = XGearMakeGlowMid(this, FLinearColor(1.4f, 1.2f, 1.0f), V62P::BigPeRingGlowK);
				if (FootRingMid) { FootRing->SetMaterial(0, FootRingMid); }
			}
		}
		if (FootRing)
		{
			FootRing->SetVisibility(true);
			const float DiaCm = Span * V62P::BigPeRingRadMul * 2.f * M2CM;
			FootRing->SetWorldScale3D(FVector(DiaCm / 100.f, DiaCm / 100.f, 0.05f));
		}
		return;
	}
	// ---- 既定経路: 内側から滲む発光（体積と階調）----
	// 🔴 活性 PE（スケルタル rig）は対象外 — 静的外殻が歩行に追従できないため。
	//   活性 PE の存在感は歩行アニメ自体が担う（旧実装のコメントと同じ論理）。
	if (bActivePE || !Mesh || !Mesh->GetStaticMesh())
	{
		if (BleedShell) { BleedShell->SetVisibility(false); }
		return;
	}
	if (!BleedShell)
	{
		BleedShell = NewObject<UStaticMeshComponent>(this, TEXT("BleedShell"));
		BleedShell->SetupAttachment(Mesh);   // メッシュ直下 = 回転・スケールを共有（形に追従）
		BleedShell->RegisterComponent();
		BleedShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BleedShell->SetCastShadow(false);
		BleedShell->SetReceivesDecals(false);
	}
	BleedShell->SetStaticMesh(Mesh->GetStaticMesh());   // **同一形状**（球でも円盤でもない = 本体の輪郭）
	BleedShell->SetRelativeScale3D(FVector(V62P::BigPeBleedScale));
	// 🔴 v62-8 §2: KING_DROP（割れた宝珠の着地点）は**提灯**として強く・琥珀〜金で。
	//   外殻（原アセットのベイク意匠）はそのまま残り、光は縁から滲むだけ = 形を食わない。
	const bool bLantern = bKingOrbReward;
	const FLinearColor Tint = bLantern
		? FLinearColor(V62K::KingDropTintR, V62K::KingDropTintG, V62K::KingDropTintB)
		: FLinearColor(1.30f, 1.05f, 0.80f);
	const float Gain0 = bLantern ? V62K::KingDropBleedGain
		: ((Span >= V43::ClassMaxSpan[2]) ? V62P::BigPeBleedGainXL : V62P::BigPeBleedGainL);
	BleedMid = XGearMakeBleedMid(this, Tint, Span * M2CM, Gain0);
	if (BleedMid)
	{
		const int32 N = FMath::Max(1, BleedShell->GetNumMaterials());
		for (int32 i = 0; i < N; ++i)
		{
			BleedShell->SetMaterial(i, BleedMid);   // 全スロットを滲み材で置換（外殻は形だけ借りる）
		}
		BleedShell->SetVisibility(true);
	}
	else
	{
		// 材未生成のマップ = 表現なし（挙動不変）。円盤へ勝手に戻らない（それが法違反だから）。
		BleedShell->SetVisibility(false);
	}
}

// 🔴 v145 §1: 消えた理由を 1 度だけ記録する（上書きしない = 最初の理由が真因）
void AXGearMob::FunnelGone(const TCHAR* Why)
{
	if (FunnelTag == 0 || !FnGoneWhy.IsEmpty()) { return; }
	FnGoneWhy = Why;
	XGearFunnel::GoneWhy(FunnelTag, FnGoneWhy);
}

// ══════ 🔴 v144 §2 / docs/69 §2: 金色 SENTRY ══════
//   Ric の記憶 =「胴体が透明になっている金色に発光している PE」。
//   🔴 **バグとして実装しない**（§2.4）。原因が「材が None で透明」だったとしても
//      それを仕様にすると、将来材を足した瞬間に壊れる。
//   → 正規の手段で同じ見えを作る:
//      ① 胴体に**半透明の滲み材**（BleedShell と同じ材 = 本体の輪郭に沿う）
//      ② 金色の **emissive**
//      ③ 🔴 **実ライト**で周囲を照らす（光源の法則 = 自己発光で終わらせない）
//   🔴 球体禁止法: 金色を**球や円盤として置かない**。
//      滲みは本体メッシュの形を借り、ライトは PointLight（描画物を足さない）。
// ══════ 🔴 v159 §2: 散開（蜘蛛の子のように放射状へ）══════
// ══════ 🔴 v160 §1: 出方（這い出る / 噴出）══════
//   🔴 **射出しない**。横の初速は与えない（噴出は**上方のみ**）。
//   🔴 這い出るの速度は**通常 PE と同一**（AI の歩行に任せ、ここでは向きだけ与える）。
// ══════ 🔴 v161 §1: Z を書いた者の名札（空中消失の名指し）══════
//   🔴 事後の走査では数えられない（§5.29）。**書いた瞬間**に、書いた者の名前で報告する。
// 🔴 v161: 出方まわりの診断ログは**既定 off**。
//   毎 Z 書き込みの名札判定と毎秒の [SPD] は、30 体規模で 1 ラン数千行になり、
//   確認部屋のボタン掃引が 3/4 の確率で 1 件取りこぼすようになった
//   （v160 0/3 → v161 3/4）= **計器が自分の測る対象を変えていた**（v145 と同型）。
//   診断を取るときだけ `xgear.EmergeDiag 1` で点ける。
int32 GXGearEmergeDiag = 0;
static FAutoConsoleVariableRef CVarXGearEmergeDiag(
	TEXT("xgear.EmergeDiag"), GXGearEmergeDiag,
	TEXT("v161: 出方の診断ログ（[AIRLOSS]/[EMERGE-Z]/[SPD]/[SWEEP-WHY]）。既定 0"));

void AXGearMob::DiagNoteZ(const TCHAR* Who)
{
	if (GXGearEmergeDiag == 0) { return; }
	using namespace XGearTuning;
	const FVector L = GetActorLocation();
	const float GZ = GroundZ(L.X, L.Y);
	const float BeforeAirCm = DiagPrevZ - GZ;   // 書く前の高さ
	const float AfterAirCm  = L.Z - GZ;         // 書いた後の高さ
	if (DiagPrevZ > -1e8f && bDiagEmergeEver)
	{
		const float Jump = L.Z - DiagPrevZ;
		// 🔴 **空中に居た個体が 1 フレームで落とされた**= Ric の「空中で突然消える」の候補
		if (BeforeAirCm >= V134::AirLossAirCm && Jump <= -V134::AirLossJumpCm)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[AIRLOSS] 🔴 空中の個体が 1 フレームで落とされた %s（%s）"
			            "高さ %.0f→%.0fcm（Δ%.0f）**書き手=%s** 出方=%s"),
			       *GetName(), *ModelKey, BeforeAirCm, AfterAirCm, Jump,
			       Who ? Who : TEXT("名札なし（クラス外の書き手）"),
			       bEmergeSpout ? TEXT("噴出") : TEXT("這い出る"));
		}
	}
	DiagPrevZ = L.Z;
}

// ══════ 🔴 v161 §1: Destroy の唯一の関門。消える瞬間の高さを記録する ══════
void AXGearMob::EndPlay(const EEndPlayReason::Type Reason)
{
	using namespace XGearTuning;
	if (bDiagEmergeEver && Reason == EEndPlayReason::Destroyed)
	{
		const FVector L = GetActorLocation();
		const float AirCm = L.Z - GroundZ(L.X, L.Y);
		UE_LOG(LogTemp, Warning,
		       TEXT("[AIRLOSS] 消滅 %s（%s）高さ %.0fcm %s / 理由=%s / 出方=%s / 残 %.2fs"),
		       *GetName(), *ModelKey, AirCm,
		       (AirCm >= V134::AirLossAirCm) ? TEXT("🔴 **空中**") : TEXT("接地"),
		       FnGoneWhy.IsEmpty() ? TEXT("名指しなし（どの既知経路も通っていない）") : *FnGoneWhy,
		       bEmergeSpout ? TEXT("噴出") : TEXT("這い出る"), FMath::Max(0.f, EmergeT));
	}
	Super::EndPlay(Reason);
}

void AXGearMob::BeginEmerge(const FVector& Dir, bool bSpout)
{
	using namespace XGearTuning;
	EmergeDir = Dir.GetSafeNormal2D();
	if (EmergeDir.IsNearlyZero()) { EmergeDir = FVector(1.f, 0.f, 0.f); }
	bEmergeSpout = bSpout;
	bDiagEmergeEver = true;   // 🔴 v161 §1: 亜空間の個体であることの印（診断の対象絞り）
	EmergeHasteT = V134::EmergeHasteSec;   // 🔴 v166 §2
	EmergeAgeT = 0.f;   // 🔴 v168 §2: 出現からの経過
	EmergeEaseT = 0.f;
	if (!bSpout)
	{
		// ══════ 🔴 v161 §3: 這い出る = **口に出て、接地して、すぐ徘徊** ══════
		//   v160 は自前で AddActorWorldOffset(bSweep=true) していたが、実測で
		//   **0.5s の実移動が全標本 0cm**（= 掃引が床に阻まれて一歩も出ていない）。
		//   🔴 凝った這い出し動作は不要（裁定）。通常の徘徊で「蜘蛛の子が散る」は足りる。
		EmergeT = -1.f;   // Tick では何もしない
		EmergeVz = 0.f;
		StartWanderOutward(EmergeDir);
		return;
	}
	// ══════ 🔴 v161 §2: 噴出 = メダルゲームのように**吐き出される** ══════
	//   滞空は短く、落下は速い。横成分を持つので**着地点が口の真下に固まらない**。
	//   🔴 射出ではない（撤回済み）: 横は 6m/s 上限の弾道成分で、到達は数 m。
	EmergeT = V134::EmergeSpoutMaxSec;
	EmergeVz = V134::EmergeSpoutUpMps * M2CM;
	EmergeBounces = V134::EmergeBounceMax;
	{
		const float OutMps = FMath::FRandRange(0.35f, 1.f) * V134::EmergeSpoutOutMps;
		const FVector D = EmergeDir.RotateAngleAxis(FMath::FRandRange(-60.f, 60.f),
		                                            FVector::UpVector);
		EmergeVxy = D * OutMps * M2CM;
	}
}

// ══════ 🔴 v161 §3: 出方の完了 = 接地して通常の徘徊へ ══════
//   🔴 接地は**既存の SnapToGround() に任せる**。v160 は独自に Hs.Location.Z を
//      書いていて **GroundOffsetCm() を足し忘れ**、底面が沈んでいた（実測 ギャップ−3〜−5cm /
//      着地の 1 フレーム落差を 24 件検出）。接地処理をクラス内で 2 本持たない。
void AXGearMob::StartWanderOutward(const FVector& Dir)
{
	using namespace XGearTuning;
	SnapToGround(TEXT("出方の完了"));
	const float R = FMath::FRandRange(V134::EmergeWanderMinM, V134::EmergeWanderMaxM) * M2CM;
	const FVector D = Dir.IsNearlyZero()
		? FVector(1.f, 0.f, 0.f)
		: Dir.RotateAngleAxis(FMath::FRandRange(-50.f, 50.f), FVector::UpVector);
	WanderTarget = GetActorLocation() + D * R;
	WanderWait = 0.f;
	SetMobState(EMobState::Wander);   // 🔴 止まらない（すぐ歩き出す）
}



void AXGearMob::MakeGolden()
{
	using namespace XGearTuning;
	if (bGolden || !Mesh) { return; }
	// ══════ 🔴 v158 §0 裁定: v157 の **SENTRY 限定を撤回** ══════
	//   「×3 なら金色・金色なら ×3」を**例外なく**保つ（§5.30）。
	//   🔴 王の刻の特別さは**規則ではなく量**で作る
	//      （外では稀 = 1 体居たら事件 / 王の刻は 48 体で画面が金色になる）。
	bGolden = true;
	// ══════ 🔴 v150 §4: **光そのものを価値の信号にする** ══════
	//   docs/69 §2.7「金色の光が価値の信号になること。UI やタグで代替しない」。
	//   🔴 ここで新しい倍率を発明しない — **既存の金 PE（bGold = ×3）に乗せる**。
	//      docs/61 の型（同じ語で別物）を作らないため。
	//      = 「金色に見えるものは、実際に金 PE である」が常に成り立つ。
	//   🔴 v158: **持続は呼び出し側が決める**（ここで永続化しない）。
	//      MakeGold()（イベント = 時限）からも呼ばれるようになったので、
	//      ここで永続化すると**イベントの金が永久金になる**（挙動が変わる）。
	//      → 価値の付与だけを保証し、永続が要る側（亜空間）は
	//        MakeGoldPermanent() を明示的に呼ぶ。
	if (!bGold) { MakeGold(); }

	const float Span = GameplaySpanM();
	// ① + ②: 胴体そのものを金色の滲み材へ（= 透けて、内側から光る）
	if (UMaterialInstanceDynamic* GM = XGearMakeBleedMid(
			// 🔴 v151 §1.5: ② 色相・彩度を参照画へ寄せる。
			//   旧 (1.60,1.18,0.42) は**琥珀寄りで彩度が高い**。
			//   参照画は**芯が白に近いクリーム金**（彩度は低め）。→ 青を持ち上げて淡くする。
			this, FLinearColor(1.55f, 1.34f, 0.86f), Span * M2CM, V144::GoldEmissive))
	{
		GM->SetScalarParameterValue(TEXT("Opacity"), V144::GoldOpacity);
		const int32 N = FMath::Max(1, Mesh->GetNumMaterials());
		for (int32 i = 0; i < N; ++i) { Mesh->SetMaterial(i, GM); }
	}

	// ③ 🔴 実ライト（周囲を照らす = 光源の法則）
	GoldLight = NewObject<UPointLightComponent>(this);
	GoldLight->SetupAttachment(Mesh);
	GoldLight->RegisterComponent();
	GoldLight->SetRelativeLocation(FVector::ZeroVector);
	GoldLight->SetIntensity(V144::GoldLightLm);
	GoldLight->SetAttenuationRadius(V144::GoldLightRM * M2CM);
	GoldLight->SetLightColor(FLinearColor(1.00f, 0.86f, 0.58f));   // 🔴 v151: 照り返しも淡い金へ
	GoldLight->SetCastShadows(false);

	UE_LOG(LogTemp, Warning,
	       TEXT("[GOLD] 金色 SENTRY: %s（差し渡し %.2fm / 不透明度 %.2f / emissive %.1f / "
	            "🔴 実ライト %.0flm 半径 %.0fm = 周囲を照らす）"),
	       *ModelKey, Span, V144::GoldOpacity, V144::GoldEmissive,
	       V144::GoldLightLm, V144::GoldLightRM);
}

// 大 PE のみ: 結晶のゆっくりした回転 + 滲みの脈動（級で振幅拡大）。柱・球・円盤は作らない。
// ======== 🔴 v132 / docs/67 §4: PE のモーション ==============================
//   内容は 2 つだけ（docs/67 §4.2）:
//     ・**待機の動き** — 棒立ちを廃す。呼吸・揺らぎ・重心移動を**非整数比の周期**で重ねる
//       （整数比だと周期が揃って「同じ動きの繰り返し」に見える）
//     ・**蟹歩き程度の横移動** — 亜空間からの出現時に要る（§3.2 の前提）
//
//   🔴 滑らない構造: 蟹歩きの位相 φ = frac(進んだ距離 / 歩幅)。
//      速度が変わっても「1 歩で進む距離」は不変なので、絵と移動が食い違わない。
//      （狐 v63a の gallop と同法。あちらは滞空相があるので時間位相だが、
//        こちらは接地したままの横移動なので**距離位相が正しい**）
//
//   ⚠ PE の判定球は描画実体のバウンズ（R-3 見た目 = 判定）。動かせば判定も動くので、
//      振幅は小さく保ち、**変動幅を実測して報告する**（本版の検証）。
// 🔴 v132 §3 の陰性対照: **モーションを切る**（既定 1 = 動く）。
//   「棒立ち = 静止として検出される」ことを示すために要る。
static int32 GXGearMobMotion = 1;
static FAutoConsoleVariableRef CVarXGearMobMotion(
	TEXT("xgear.MobMotion"), GXGearMobMotion,
	TEXT("v132/docs67 §4: PE のモーション（1=既定 / 0=切る = 棒立ちの陰性対照）"), ECVF_Cheat);

// 🔴 検証用のログ間引き（全個体が毎フレーム出すと読めない）
static float GXGearMobMotionLog = 0.f;
static FAutoConsoleVariableRef CVarXGearMobMotionLog(
	TEXT("xgear.MobMotionLog"), GXGearMobMotionLog,
	TEXT("v132: PE モーションの記録間隔[s]（0=出さない）"), ECVF_Cheat);

void AXGearMob::TickMobMotion(float Dt)
{
	XGEAR_GT_SCOPE("Mob.TickMobMotion");
	using namespace XGearTuning;
	USceneComponent* Vis = ActiveSkel ? (USceneComponent*)ActiveSkel : (USceneComponent*)Mesh;
	if (!Vis || MobState == EMobState::Dead) { return; }
	// 🔴 v132: 陰性対照でも**記録は続ける**。
	//   最初は `return` で抜けており、**対照の標本が 0 件**になって比較できなかった
	//   （= 対照の経路が計器を通らない。docs/56 §3-D の親戚）。
	//   → 姿勢は戻すが、記録は下まで通す。
	const bool bMotionOff = (GXGearMobMotion == 0);
	if (bMotionOff && bMotionInit)
	{
		Vis->SetRelativeScale3D(MotionBaseScale);
		Vis->SetRelativeRotation(MotionBaseRot);
		Vis->SetRelativeLocation(MotionBaseLoc);
	}

	// 素の姿勢を一度だけ控える（戻す先 / 二重適用の防止）
	if (!bMotionInit)
	{
		bMotionInit = true;
		MotionBaseScale = Vis->GetRelativeScale3D();
		MotionBaseRot = Vis->GetRelativeRotation();
		MotionBaseLoc = Vis->GetRelativeLocation();
		MotionPrevLoc = GetActorLocation();
	}

	// ---- 進んだ距離（= 蟹歩きの位相の分母）----
	const FVector Now = GetActorLocation();
	const float StepM = FVector::Dist2D(Now, MotionPrevLoc) / M2CM;
	MotionPrevLoc = Now;
	MotionDistM += StepM;
	const float Mps = (Dt > 1e-4f) ? (StepM / Dt) : 0.f;
	bMotionMoving = (Mps >= V132::CrabMinMps);

	// ---- 振幅は体の大きさに比例（S〜XL で同じ絵に見えるように）----
	const float Span = FMath::Max(0.2f, GameplaySpanM());
	MotionAmp = FMath::Clamp(Span / V132::AmpSpanRefM, V132::AmpSpanMin, V132::AmpSpanMax);

	FVector Scale = MotionBaseScale;
	FRotator Rot = MotionBaseRot;
	FVector Loc = MotionBaseLoc;

	if (bMotionOff)
	{
		// 対照: 何も足さない（Scale/Rot/Loc は素のまま）
		MotionPhase = 0.f;
	}
	else if (bMotionMoving)
	{
		// ---- 蟹歩き: 位相は**距離**で進む（滑らない）----
		MotionPhase = FMath::Frac(MotionDistM / FMath::Max(0.05f, V132::CrabStrideM));
		const float W = FMath::Sin(MotionPhase * 2.f * PI);
		// 上下の揺れ = 1 歩に 2 回（左右の足で 1 回ずつ）
		const float Bob = FMath::Abs(FMath::Sin(MotionPhase * 2.f * PI))
		                  * V132::CrabBobFrac * Span * MotionAmp * M2CM;
		Loc.Z += Bob;
		// 進行方向へ傾く（横歩きなので roll が主）
		Rot.Roll += W * V132::CrabLeanDeg * MotionAmp;
	}
	else
	{
		// ---- 待機: 呼吸・揺らぎ・重心移動（**時間**で進む）----
		//   3 つの周期を**非整数比**にしてあるので、合成は長く繰り返さない。
		MotionIdleT += Dt;
		const float Breath = FMath::Sin(MotionIdleT * V132::IdleBreathHz * 2.f * PI);
		const float Sway = FMath::Sin(MotionIdleT * V132::IdleSwayHz * 2.f * PI);
		const float Shift = FMath::Sin(MotionIdleT * V132::IdleShiftHz * 2.f * PI);
		// 呼吸 = 縦に伸縮（横は逆位相で体積感を出す）
		Scale.Z *= (1.f + Breath * V132::IdleBreathScale * MotionAmp);
		Scale.X *= (1.f - Breath * V132::IdleBreathScale * 0.5f * MotionAmp);
		Scale.Y *= (1.f - Breath * V132::IdleBreathScale * 0.5f * MotionAmp);
		// 揺らぎ = わずかに前後へ
		Rot.Pitch += Sway * V132::IdleSwayDeg * MotionAmp;
		// 重心移動 = 横へゆっくり
		Loc.Y += Shift * V132::IdleShiftFrac * Span * MotionAmp * M2CM;
	}

	if (!bMotionOff)
	{
		Vis->SetRelativeScale3D(Scale);
		Vis->SetRelativeRotation(Rot);
		Vis->SetRelativeLocation(Loc);
	}

	// ---- 🔴 三検査の静止検査（docs/67 §4.3「棒立ち = 静止 を落とすこと」）----
	//   🔴 代表 1 体を固定する方式は**やめた**。最初に登録した個体が遠ざかる・死ぬ・
	//      カリングされると Note が止まり、「動いていない」と誤判定される
	//      （実測で率 0.000 の偽 FAIL が出た）。
	//   → **ずれの量を個体に持たせ、GameMode が全個体の最大を 1 要素として出す**。
	MotionDev = bMotionOff ? 0.f
		: (FMath::Abs(Loc.Z - MotionBaseLoc.Z)
		   + FMath::Abs(Rot.Pitch - MotionBaseRot.Pitch)
		   + FMath::Abs(Rot.Roll - MotionBaseRot.Roll)
		   + FMath::Abs(Scale.Z - MotionBaseScale.Z) * 100.f);

	// ---- 🔴 記録（滑らない構造の証明 + 判定球の変動幅）----
	if (GXGearMobMotionLog > 0.f)
	{
		MotionLogT -= Dt;
		if (MotionLogT <= 0.f)
		{
			MotionLogT = GXGearMobMotionLog;
			// 🔴 判定球は描画実体のバウンズ（R-3）。動かした結果どれだけ振れるかを出す。
			FVector CapC; float CapR = 0.f;
			GetCaptureSphere(CapC, CapR);
			XGearData::FRec(TEXT("mobmotion"))
				.Add(TEXT("who"), GetName()).Add(TEXT("key"), ModelKey)
				.Add(TEXT("cls"), ClassIdx()).Add(TEXT("span"), Span)
				.Add(TEXT("moving"), bMotionMoving)
				.Add(TEXT("dist"), MotionDistM).Add(TEXT("phase"), MotionPhase)
				.Add(TEXT("amp"), MotionAmp)
				.Add(TEXT("dz"), Loc.Z - MotionBaseLoc.Z)
				.Add(TEXT("droll"), Rot.Roll - MotionBaseRot.Roll)
				.Add(TEXT("dpitch"), Rot.Pitch - MotionBaseRot.Pitch)
				.Add(TEXT("sz"), Scale.Z / FMath::Max(1e-4f, MotionBaseScale.Z))
				.Add(TEXT("capr"), CapR / M2CM)
				.Emit();
		}
	}
}

void AXGearMob::TickPresence(float Dt)
{
	XGEAR_GT_SCOPE("Mob.TickPresence");
	const float Span = GameplaySpanM();
	if (Span < V62P::BigPeSpanThreshM || MobState == EMobState::Dead)
	{
		if (FootRing && FootRing->IsVisible()) { FootRing->SetVisibility(false); }
		if (BleedShell && BleedShell->IsVisible()) { BleedShell->SetVisibility(false); }
		return;
	}
	// 🔴 v62-8: 吊り上げ中（浮上）は **足元の円盤だけ**を消す。
	//   滲みの外殻は**物自身の光**なので、吊られていても消してはならない
	//   （旧実装は「地面の環」だったので浮上で消すのが正しかった = 前提が変わった）。
	if (IsLevitating() && FootRing && FootRing->IsVisible()) { FootRing->SetVisibility(false); }
	if (!FootRing && !BleedShell) { SetupPresence(); }
	// 🔴 RespecModel（王の宝珠 → CRUSHER_TITAN 等）でメッシュが差し替わったら外殻も追従させる。
	//   これを忘れると「外殻だけ前の形」= 形が二重に見える（存在≠一致 の型）。
	else if (BleedShell && Mesh && BleedShell->GetStaticMesh() != Mesh->GetStaticMesh())
	{
		SetupPresence();
	}
	PresenceT += Dt;
	// 結晶のゆっくりした回転（静的メッシュのみ = 形を保つ。活性 PE は歩行アニメが担う）
	if (Mesh && !bActivePE)
	{
		Mesh->AddLocalRotation(FRotator(0.f, V62P::BigPeSpinDegS * Dt, 0.f));
	}
	const float Amp = (Span >= V43::ClassMaxSpan[2]) ? V62P::BigPePulseAmpXL : V62P::BigPePulseAmpL;
	const float P = 0.5f + 0.5f * FMath::Sin(PresenceT * V62P::BigPePulseHz * 2.f * PI);
	if (BleedShell && BleedMid)
	{
		if (!BleedShell->IsVisible()) { BleedShell->SetVisibility(true); }
		const float Gain0 = bKingOrbReward
			? V62K::KingDropBleedGain
			: ((Span >= V43::ClassMaxSpan[2]) ? V62P::BigPeBleedGainXL : V62P::BigPeBleedGainL);
		BleedMid->SetScalarParameterValue(TEXT("Gain"), Gain0 * (0.85f + Amp * P));
	}
	if (FootRing)   // 退役経路のみ
	{
		if (!FootRing->IsVisible()) { FootRing->SetVisibility(true); }
		const FVector L = GetActorLocation();
		FootRing->SetWorldLocation(FVector(L.X, L.Y, L.Z + 4.f));
		if (FootRingMid)
		{
			FootRingMid->SetVectorParameterValue(TEXT("GlowColor"),
			                                     FLinearColor(1.4f, 1.2f, 1.0f) * (0.85f + Amp * P));
		}
	}
}

// ================= 🔴 v62-12 §3: KING_DROP の「舞い散る」演出（Ric 裁定）=================
//   現状は「提灯発光（内側から滲む）」だけで**動きが無い**ため、ライト感が足りない。
//   足すもの: ①破片が散る ②光の粒が舞う（上へ流れる）③拾得までの間も動き続ける。
//   🔴 守るもの: 円盤禁止（平たい発光面を置かない）/ 球体禁止（無地の玉を置かない）/
//      **新規ライトを足さない**（既存 ShardBurst の Flash のみ・v30 規約）。
//   実装 = 既存の火花系を**上向きの円錐**で小刻みに撒く。新しい描画物を作らないので
//   glow_check（至近/中距離）の性質は変わらない（火花は「線」= 円盤ゲートの対象外）。
void AXGearMob::TickKingDropAura(float Dt)
{
	XGEAR_GT_SCOPE("Mob.TickKingDropAura");
	if (!bKingOrbReward || MobState == EMobState::Dead || IsLevitating())
	{
		return;
	}
	DropAuraT -= Dt;
	if (DropAuraT > 0.f)
	{
		return;
	}
	DropAuraT = 1.f / FMath::Max(0.05f, V62M::DropPulseHz);
	// 上向き円錐 = 「光の粒が舞い上がる」。半径は DropShardRM 内にランダムで散らす。
	const float Ang = FMath::FRandRange(0.f, 2.f * PI);
	const float Rad = FMath::FRandRange(0.f, V62M::DropShardRM) * M2CM;
	const FVector At = GetActorLocation()
		+ FVector(FMath::Cos(Ang) * Rad, FMath::Sin(Ang) * Rad, 30.f);
	FVector Up(0.f, 0.f, 1.f);
	AXGearShardBurst::SpawnBurst(GetWorld(), At,
		FLinearColor(V62K::KingDropTintR, V62K::KingDropTintG, V62K::KingDropTintB),
		0.34f, &Up, 26.f, 0.45f);
	if (!bDropAuraLogged)
	{
		bDropAuraLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[KING] v62-12 §3 KING_DROP 舞い散る演出 開始（%.1fHz / 半径 %.1fm / 上向き円錐・"
		            "新規ライトなし = 既存 ShardBurst のみ）"),
		       V62M::DropPulseHz, V62M::DropShardRM);
	}
}

void AXGearMob::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Mob.Tick");
	// 🔴 v168 §2: 出現からの経過を数え、**既定の齢**で口からの距離を 1 回記録する。
	if (EmergeAgeT >= 0.f && !bDistSampled)
	{
		using namespace XGearTuning;
		EmergeAgeT += DeltaSeconds;
		if (EmergeAgeT >= V134::DistSampleSec)
		{
			bDistSampled = true;
			if (const AXGearF1GameMode* G = AXGearF1GameMode::Get(GetWorld()))
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[RIFT-AGE] 出現から %.0fs: 口から **%.1fm**（%s）"),
				       V134::DistSampleSec,
				       FVector::Dist2D(GetActorLocation(), G->GetRiftCenterW()) / M2CM,
				       bEmergeSpout ? TEXT("噴出") : TEXT("這い出る"));
			}
		}
	}
	// ══════ 🔴 v161 §2: 噴出の弾道（這い出るは Tick で何もしない）══════
	//   🔴 這い出るは通常の徘徊 AI が動かす（= 速度が構造的に通常 PE と同一 / §4）。
	if (EmergeT > 0.f && bEmergeSpout)
	{
		using namespace XGearTuning;
		const float Dt2 = FMath::Min(DeltaSeconds, 0.05f);
		EmergeT -= Dt2;
		// 🔴 v161 §1 診断: 0.5s ごとに z / 地表 / 底面補正 / ギャップ / 実移動を出す
		if (GXGearEmergeDiag != 0)
		{
			const double Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
			if (DiagEmergeLogT < 0.0) { DiagEmergeLogT = Now; DiagEmergePrevL = GetActorLocation(); }
			else if (Now - DiagEmergeLogT >= 0.5)
			{
				const FVector L1 = GetActorLocation();
				const float GZ1 = GroundZ(L1.X, L1.Y);
				const float Off = GroundOffsetCm();
				const float Gap = L1.Z - (GZ1 + Off);
				UE_LOG(LogTemp, Warning,
				       TEXT("[EMERGE-Z] %s（%s）噴出 z=%.0f 地表=%.0f 底面補正=%.0f "
				            "**ギャップ%+.0fcm %s** 0.5s の実移動=%.0fcm 残%.2fs"),
				       *GetName(), *ModelKey, L1.Z, GZ1, Off, Gap,
				       (Gap < -15.f) ? TEXT("🔴 埋没") : (Gap > 60.f ? TEXT("空中") : TEXT("✅ 接地")),
				       FVector::Dist2D(L1, DiagEmergePrevL), EmergeT);
				DiagEmergeLogT = Now;
				DiagEmergePrevL = L1;
			}
		}
		// 🔴 重力を強く（落下が速い = 重さが出る）。全て CFG。
		EmergeVz -= 980.f * V134::EmergeGravityMul * Dt2;
		FVector L = GetActorLocation();
		L += (EmergeVxy + FVector(0.f, 0.f, EmergeVz)) * Dt2;
		const float FloorZ = GroundZ(L.X, L.Y) + GroundOffsetCm();
		if (L.Z <= FloorZ && EmergeVz < 0.f)
		{
			if (EmergeBounces > 0 && EmergeVz < -2.f * M2CM)
			{
				// 🔴 弾む（重さが出る）。横は少し殺して転がりに見せる。
				--EmergeBounces;
				L.Z = FloorZ;
				EmergeVz = -EmergeVz * V134::EmergeBounceK;
				EmergeVxy *= 0.70f;
				SetActorLocation(L);
				DiagNoteZ(TEXT("噴出の着地（弾み）"));
			}
			else
			{
				// 🔴 着地完了 → 接地して**通常の徘徊**へ（カットで止まらない）
				SetActorLocation(FVector(L.X, L.Y, FloorZ));
				DiagNoteZ(TEXT("噴出の着地（完了）"));
				EmergeT = -1.f;
				EmergeVz = 0.f;
				EmergeVxy = FVector::ZeroVector;
				StartWanderOutward(EmergeDir);
			}
		}
		else
		{
			SetActorLocation(L);
			DiagNoteZ(TEXT("噴出の弾道"));
		}
		if (EmergeT <= 0.f && bEmergeSpout)
		{
			// 安全弁（空中に取り残さない = Ric「空中で突然消える」の予防）
			EmergeVz = 0.f;
			EmergeVxy = FVector::ZeroVector;
			StartWanderOutward(EmergeDir);
		}
	}
	TickMobMotion(DeltaSeconds);   // 🔴 v132 / docs/67 §4
	// 🔴 v67 対照: ActiveSkel を SK_PHX_01 へ差し替え、**同じ資産が別アクタで写るか**を見る
	// 🔴 v67 改: **自機の近く（25m 以内）へ来た個体**を差し替える。
	//   最初に見つけた 3 体を差し替えたところ、巣から動かず**一度も框に入らなかった**（実測）。
	if (GXGearMobPhxSwap != 0 && ActiveSkel && !bPhxSwapped)
	{
		bool bNear = false;
		if (const APlayerController* PC0 = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* P0 = PC0->GetPawn())
			{
				bNear = FVector::Dist2D(P0->GetActorLocation(), GetActorLocation()) / M2CM <= 25.f;
			}
		}
		// 🔴 v67b: 値 2 = **距離を問わず最初の 1 体**を差し替え、以後**自機の前方 6m に固定**する。
		//   v67 で 25m 条件にしたら差し替え 0 件、無条件にしたら框に一度も入らなかった。
		//   どちらも「写る/写らない」を**観測できない**ので、框に入ることを**構造で保証**する。
		//   ＝ 対照の目的（同じ資産が別アクタで写るか）に、個体の徘徊を介在させない。
		static bool bParkTaken = false;
		if (GXGearMobPhxSwap == 2)
		{
			if (bParkTaken) { return; }
			bParkTaken = true;
			bPhxPark = true;
		}
		else if (!bNear) { return; }
		bPhxSwapped = true;
		if (USkeletalMesh* PM = LoadObject<USkeletalMesh>(
				nullptr, TEXT("/Game/XGear/AI/PHX_01/skel/SK_PHX_01.SK_PHX_01")))
		{
			ActiveSkel->SetSkeletalMesh(PM);
			ActiveSkel->SetVisibility(true);
			UE_LOG(LogTemp, Warning,
			       TEXT("[CTRL] **アクタ種別の対照**: %s（%s）の ActiveSkel を SK_PHX_01 へ差し替え"
			            " — 可視=%d / 骨数=%d / バウンズ半径=%.1fcm / 実位置=(%.0f,%.0f,%.0f)"),
			       *GetName(), *ModelKey, ActiveSkel->IsVisible() ? 1 : 0,
			       ActiveSkel->GetNumBones(), ActiveSkel->Bounds.SphereRadius,
			       ActiveSkel->GetComponentLocation().X, ActiveSkel->GetComponentLocation().Y,
			       ActiveSkel->GetComponentLocation().Z);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CTRL] 🔴 SK_PHX_01 を読めない"));
		}
	}
	// 🔴 v67b: 差し替えた 1 体を**自機の前方 6m・目線の高さ**へ毎 tick 固定する（框を保証）
	if (bPhxPark && ActiveSkel && GXGearMobPhxSwap == 2)
	{
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* Pl = PC->GetPawn())
			{
				const FVector Fw = Pl->GetActorForwardVector().GetSafeNormal2D();
				DiagNoteZ(TEXT("v67 診断の引き寄せ"));
				SetActorLocation(Pl->GetActorLocation() + Fw * 600.f + FVector(0, 0, 120.f),
				                 false, nullptr, ETeleportType::TeleportPhysics);
				SetActorRotation((-Fw).Rotation());
			}
		}
	}
	// 🔴 v67: 差し替えた個体が**框に入っているか**を毎秒出す（撮る瞬間を狙うため）
	if (bPhxSwapped && ActiveSkel && GXGearMobPhxSwap != 0)
	{
		PhxFrustT -= DeltaSeconds;
		if (PhxFrustT <= 0.f)
		{
			PhxFrustT = 1.0f;
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (const APawn* Pl = PC->GetPawn())
				{
					const FVector Rel = ActiveSkel->GetComponentLocation()
						- (Pl->GetActorLocation() + FVector(0, 0, 210.f));
					const FVector Fw = Pl->GetActorForwardVector().GetSafeNormal2D();
					const float Fd = FVector::DotProduct(FVector(Rel.X, Rel.Y, 0.f), Fw) / 100.f;
					const float Sd = FVector::DotProduct(FVector(Rel.X, Rel.Y, 0.f),
						FVector::CrossProduct(FVector::UpVector, Fw)) / 100.f;
					const float D2 = FMath::Sqrt(Fd * Fd + Sd * Sd);
					const float Ev = FMath::RadiansToDegrees(
						FMath::Atan2(Rel.Z / 100.f, FMath::Max(0.01f, D2)));
					const float Yw = FMath::RadiansToDegrees(FMath::Atan2(Sd, Fd));
					const bool bIn = (Fd > 0.f) && FMath::Abs(Yw) <= 42.5f
						&& Ev <= 16.3f && Ev >= -38.3f && D2 < 60.f;
					if (bIn)
					{
						UE_LOG(LogTemp, Warning,
						       TEXT("[CTRL] 差替個体が**框の中**: %s 距離 %.1fm / 仰角 %+.1f° /"
						            " 方位 %+.1f° → 画面 x%.0f%% y%.0f%%"),
						       *GetName(), D2, Ev, Yw,
						       50.f + Yw / 42.5f * 50.f, 50.f - (Ev + 11.f) / 27.3f * 50.f);
					}
				}
			}
		}
	}
	// 🔴 v62-16 継続3 ■1-①: Dead のまま hidden が **false に戻った瞬間**を捕まえる。
	//   これが出れば「後から誰かが戻している」、出なければ「そもそも隠れていない」。
	if (MobState == EMobState::Dead)
	{
		const bool bNowHidden = IsHidden();
		if (bDiagWasHiddenAtDeath && !bNowHidden && XGearCapAirGuard())
		{
			// 🔴 v62-16 継続3 ■1: **不変条件の強制** —「Dead な PE は描画されない」。
			//   解除の発信源は RespecModel(68) / Dead復帰(46) の 2 つを名指しできたが、
			//   どちらも直後に Idle へ遷移するので **Dead のまま解除する第 4 の経路が残る**
			//   （未特定 = 次版の宿題）。原因が未特定でも、この契約は定義上必ず成り立つ:
			//   死んだ PE が画面に居てよい理由は無い。よってここで閉じる。
			//   これは「症状を隠す」のではなく**契約を機械で保証する**処置であり、
			//   発信源の特定を取り下げるものではない（下のログで頻度と描画物を出し続ける）。
			if (!bDiagReportedUnhide)
			{
				bDiagReportedUnhide = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[CAP-AIR] 🔴 Dead のまま hidden が解除された %s（%s）死後 %.1fs"
				            " — 描画物:%s → 契約で再度隠す"),
				       *GetName(), *ModelKey, SecondsSinceDeath(),
				       *DescribePrimitivesForDiag());
			}
			SetActorHiddenInGame(true);
			SetActorEnableCollision(false);
		}
	}
	else
	{
		bDiagReportedUnhide = false;
	}
	TickPresence(DeltaSeconds);   // 🔴 v62 §2b: 大 PE の存在感（足元リング脈動 + 結晶回転）
	TickKingDropAura(DeltaSeconds);   // 🔴 v62-12 §3: KING_DROP の舞い散り（該当個体のみ）
	// v52 §2: 沈静の時限（明けたら活発に戻る = 撃ち直しの余地。的は戻らない = 一度きりの好機）
	if (SedateT > 0.f)
	{
		SedateT -= DeltaSeconds;
		if (SedateT <= 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[ACTIVE] 沈静明け %s（活発へ復帰・的は破裂済み）"),
			       *ActivePEKey);
		}
	}
	// Showcase の巡回/respawn Tick はスキップ（Mob は自前 FSM）— AActor::Tick のみ通す
	AActor::Tick(DeltaSeconds);
	// 🔴 v62-16 継続4 ■1: **この 1 行が「捕獲後 PE の空中残留」の真因だった。**
	//   v30 の切り分けトグルが、毎 tick **無条件に** hidden を上書きしていた。
	//   既定 0 なので毎フレーム SetActorHiddenInGame(false) を呼び、DieMob の隠しを
	//   即座に打ち消していた（死後 0.0s で解除・毎フレーム再発 = 実測と完全に一致）。
	//   元コメント「同値なら早期 return するので安価」は**別の駆動源がいない前提**で書かれており、
	//   死亡による隠しという第二の駆動源が来た瞬間に破綻した（docs/56 類型A）。
	//   → トグルは**遷移時だけ**作用させ、**Dead を解除しない**。
	if (GXGearPEHide != 0)
	{
		if (!bDiagPEHideApplied) { bDiagPEHideApplied = true; SetActorHiddenInGame(true); }
	}
	else if (bDiagPEHideApplied)
	{
		bDiagPEHideApplied = false;
		if (MobState != EMobState::Dead) { SetActorHiddenInGame(false); }
	}
	UpdateMobLights();   // v32 タスク0: 近距離の強度上限（毎 Tick 一元更新）
	if (!Spec || !GXGearMobAI)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, MaxSimDt);
	// ---- v38 §4 捕獲浮上（docs/38 §4）: 網に包まれ上昇 → 25m で得点 / 撃墜で落下 → 中立 ----
	//    thrall と同じ FSM バイパス（攻撃経路に入らない = 輸送中は殺してこない）。
	if (bLevitating)
	{
		const float Span = FMath::Max(0.5f, GameplaySpanM());
		// v39 §1: 基準 = 捕獲者のネット Lv 速度 / span 補正（大物ほど遅い）は維持
		// 🔴 v43 §3: 級表の**定速**（大物の遅さは表が級で持つ）。preset0 = 従来式へ完全復帰
		const float RiseMps = bV43FlatRise
			? LevitateRiseMps
			: FMath::Max(CAP_RiseMinMps, LevitateRiseMps * (CAP_RiseRefSpanM / Span));
		FVector L = GetActorLocation();
		L.Z += RiseMps * M2CM * Dt;
		SetActorLocation(L);
		DiagNoteZ(TEXT("捕獲の浮上（Levitate）"));
		UpdateLevitateFx();
		if ((L.Z - LevitateStartZ) / M2CM >= CAP_ScoreLineM)
		{
			AXGearPawn* Cap = LevitateBy.Get();
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] 🔴 浮上完了 %s（%.0fm 到達 / 差し渡し %.2fm / by %s）→ 得点確定 + 専用演出"),
			       *ModelKey, CAP_ScoreLineM, Span, Cap ? *Cap->GetName() : TEXT("×"));
			// 🔴 v43 §8: 浮上所要 = 表との実測一致（見た目=判定の経済版）を毎捕獲で機械記録
			if (LevitateExpectSec > 0.f)
			{
				const float ActualSec = float(GetWorld()->GetTimeSeconds() - LevitateT0);
				UE_LOG(LogTemp, Warning,
				       TEXT("[ECON-RISE] %s 所要 実測 %.2fs / 表 %.2fs（Δ%+.2fs / Lv%d）%s"),
				       *ModelKey, ActualSec, LevitateExpectSec, ActualSec - LevitateExpectSec,
				       Cap ? Cap->EffNetLevel() : 0,
				       FMath::Abs(ActualSec - LevitateExpectSec) <= 0.5f ? TEXT("✅") : TEXT("🔴 表とズレ"));
			}
			// 🔴 v62-16 ■4: 得点と撃墜を**動きの向き**で分ける（色ではなく形で読ませる = R-3）。
			//   得点 = **収束上昇**（狭い上向きコーン = 一本の柱として立ち上がる）。
			//   撃墜 = **発散**（広いコーンで散る）= XGearCaptureDrone::NotifyShotDown 側。
			{
				const FVector Up(0.f, 0.f, 1.f);
				AXGearShardBurst::SpawnBurst(GetWorld(), L, LevitateTint, 1.4f,
				                             &Up, V62Q::ScoreConeDeg, V62Q::ScoreCountMul);
			}
			bLevitating = false;
			SetActorEnableCollision(true);
			CaptureBy = Cap;   // DieMob が捕獲者へ帰属（NotifyMobKill が加点）
			// 🔴 v165 §1: ⑥ を母集団で分ける（自機が捕ったか）
			bFnCapOwn = (Cap && Cap->GetController()
			             && Cap->GetController()->IsPlayerController());
			DieMob();
		}
		return;
	}
	if (bFalling)
	{
		FVector L = GetActorLocation();
		L.Z -= CAP_FallMps * M2CM * Dt;
		const float GroundZ = SpawnLoc.Z;
		if (L.Z <= GroundZ)
		{
			L.Z = GroundZ;
			bFalling = false;
			SetActorEnableCollision(true);
			SetMobState(EMobState::Idle);   // 中立へ（誰でも再捕獲可）
			UE_LOG(LogTemp, Log, TEXT("[NET] %s 落下完了 → 中立 Idle（再捕獲可）"), *ModelKey);
		}
		SetActorLocation(L);
		DiagNoteZ(TEXT("撃墜後の落下（bFalling）"));
		return;
	}
	// ══════ 🔴 v161 §2: 噴出中は徘徊 AI を止める ══════
	//   MoveGround は毎フレーム Z を地表へスナップする（= PE は接地している前提）。
	//   噴出で空中に居る個体にこれが走ると、弾道の途中で地面へ引き落とされる。
	//   🔴 浮上（捕獲）と落下は上で処理済みなので、ここで止めても網は効く。
	if (EmergeT > 0.f && bEmergeSpout) { return; }
	StateT += Dt;
	for (int32 i = 0; i < Spec->NumAttacks; ++i)
	{
		AttackCDT[i] = FMath::Max(0.f, AttackCDT[i] - Dt);
	}
	// ヘイト減衰（3%/s）
	for (auto& KV : Hate)
	{
		KV.Value *= (1.f - MOB_ThreatDecay * Dt);
	}

	const float DistSpawnM = FVector::Dist2D(GetActorLocation(), SpawnLoc) / M2CM;

	// v31: 金の変異の期限（30s で解除。撃破時は DieMob → EndGold(true)）
	if (bGold && GetWorld()->GetTimeSeconds() >= GoldUntil)
	{
		EndGold(false);
	}

	// 🔴 v21 M-3: 取り込まれた個体は **FSM を通さない**。逃げも帰巣もせず、ただ自機へ向かう。
	//    攻撃経路（Windup/Active）へ入らないので、**殺してこない**ことが構造的に保証される。
	// 🔴 v45 §1（不具合49・Ric「まだ群れが寄ってくる」）: thrall の接近ブロックを**全削除**。
	//   経緯 = v21「プレイヤー固定収束」→ v44「最寄りへ等圧化」— だが**最寄りがプレイヤーなら結局寄る**。
	//   等圧化は撤廃ではなかった。確定仕様 = **PE が機体へ接近する挙動は全経路で禁止**。
	//   thrall は**見た目の変質のみ**（紫明滅・スコア ×2 は維持 = docs/30 改訂「王が獲物に印を付けた」）。
	//   移動 AI は通常 PE と同一（下の calm 滞在+微動へ素通り）。

	// 🔴 v44 §2b 狩場: 集結窓の間、Idle/Wander の PE は狩場へ吸われる（FSM バイパス =
	//   攻撃経路に入らない機械保証は thrall と同型。Chase/捕獲/浮上は通常どおり = 吸引は暇な個体のみ）
	if ((MobState == EMobState::Idle || MobState == EMobState::Wander) && !bLevitating)
	{
		if (AXGearF1GameMode* HGm = AXGearF1GameMode::Get(GetWorld()))
		{
			FVector HL;
			if (HGm->GetHuntGround(HL)
			    && FVector::Dist2D(HL, GetActorLocation()) / M2CM <= V44::HuntPullRM
			    && FVector::Dist2D(HL, GetActorLocation()) / M2CM > 6.f)
			{
				MoveGround(HL, Spec->VMove * 1.2f, Dt, 5.0f);
				return;
			}
		}
	}

	// ---- v31 タスク3: 群れの反撃（thrall と同じ FSM バイパス = 攻撃経路に入らない機械保証）----
	//    撃破者へ加速して収束するだけ（体当たりの圧のみ）。SENTRY は VMove 0 = その場で睨む
	if (false && MobState != EMobState::Dead && IsAvenging())   // 🔴 v45 §1: 群れ反撃の接近も恒久封鎖
	{
		AXGearPawn* AT = AvengeTarget.Get();
		if (AT && !AT->IsDying() && !AT->bSessionFrozen)
		{
			MoveGround(AT->GetActorLocation(), Spec->VMove * PACK_AvengeSpeedMul, Dt,
			           PACK_AvengeStopM);
			return;
		}
	}
	if (AvengeUntil > 0.0 && GetWorld()->GetTimeSeconds() >= AvengeUntil)
	{
		AvengeUntil = -1.0;
		AvengeTarget = nullptr;
		UE_LOG(LogTemp, Log, TEXT("[MOB] %s 群れ反撃 終了（%.0fs）→ 通常 FSM へ"), *ModelKey,
		       PACK_AvengeSec);
		if (Spec->WanderR > 0.f && DistSpawnM > Spec->WanderR + 5.f)
		{
			SetMobState(EMobState::Return);   // 遠出しすぎた個体は帰巣（RETURN 無敵 = 既存仕様）
		}
	}

	switch (MobState)
	{
	case EMobState::Dead:
		// 🔴 v62-8 §6: PE 密度の単一ノブ。**同時存在数は上限で決まっていない** —
		//   （配置母数）×（再湧き間隔）×（捕獲速度）の創発値なので、間隔を縮めることが
		//   「湧き量」と「同時存在数」の両方を同時に上げる唯一の安全な手である。
		//   配置母数の増加はレベル再ビルド + census 設計値の更新を伴うので本版では触らない（[Q] へ）。
		//   既定 1.15 = 控えめに +15%。クランプ [1.0, 2.0] で暴走を構造的に止める。
		if (StateT >= Spec->Respawn * V44::MobRespawnMul / XGearPeDensity())
		{
			// 🔴 v43 §2a: respawn は幕の生態へ（不足級の種に入れ替わる。preset0 = 従来 in-place）
			if (AXGearF1GameMode* GM43 = AXGearF1GameMode::Get(GetWorld()))
			{
				FString NewKey;
				FVector NewLoc;
				bool bRel = false;
				GM43->V43RespawnSpec(this, NewKey, NewLoc, bRel);
				if (!NewKey.IsEmpty() && NewKey != ModelKey)
				{
					RespecModel(NewKey, bRel ? &NewLoc : nullptr);
					return;   // RespecModel が Idle 復帰まで面倒を見る
				}
			}
			MobHealth = Spec->Hp;
			UE_LOG(LogTemp, Warning, TEXT("[CAP-AIR] 解除元=Dead復帰 %s（%s）死後%.1fs"),
			       *GetName(), *ModelKey, SecondsSinceDeath());
			SetActorLocation(SpawnLoc);
			DiagNoteZ(TEXT("巣へ帰還（SpawnLoc へ戻す）"));
			SetActorHiddenInGame(false);
			SetActorEnableCollision(true);
			SetMobState(EMobState::Idle);
		}
		return;
	case EMobState::Return:
		MoveGround(SpawnLoc, Spec->VMove * MOB_ReturnSpeedMul, Dt);
		if (DistSpawnM < 2.f)
		{
			MobHealth = Spec->Hp;   // 帰着で全快（TERA 準拠）
			UE_LOG(LogTemp, Log, TEXT("[MOB] %s 帰着 → HP 全快"), *ModelKey);
			SetMobState(EMobState::Idle);
		}
		return;
	case EMobState::Idle:
	case EMobState::Wander:
	{
		// 近接 aggro（前方 120° 円錐 = aggro_r / 全周 = ×0.5）
		// v36（docs/37 §4）: 静穏化 = aggro/追跡を持たない（脅威ではなくフィールドの獲物）。
		// 取り込まれた者（王の演出）は TickThrall 別系のまま = 維持
		// 🔴 v59 §2（不具合64 の真因）: **活性 PE は aggro/追跡しない。**
		//   静止プレイヤーを aggro → Chase で足元に居座る（Chase 中は MoveGround を呼ぶが
		//   対象が動かないので純移動 0）→ ~9s 静止 → 見失い/リーシュで Return → 徘徊、を反復。
		//   活性 PE は狩る側ではなく**走り回る獲物**（player がその的を撃つ）= 追跡を持たせない。
		if (!GXGearPECalm && !bActivePE)
		{
			for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
			{
				AXGearPawn* P = *It;
				if (P->IsDying() || P->IsImmune() || P->bSessionFrozen)   // 凍結中は無視（不具合16）
				{
					continue;
				}
				const FVector To = P->GetActorLocation() - GetActorLocation();
				const float DistM = To.Size2D() / M2CM;
				const float Dot = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(),
				                                      To.GetSafeNormal2D());
				const bool bCone = Dot >= FMath::Cos(FMath::DegreesToRadians(MOB_ConeDeg * 0.5f));
				const float R = Spec->AggroR * (bCone ? 1.f : MOB_AllAroundMul)
					* TurfBlindMulNow();   // v27 TURF BLIND = 知覚が縮む
				if (DistM <= R)
				{
					AddHate(P, 5.f);
					UE_LOG(LogTemp, Log, TEXT("[MOB] %s aggro 発火 dist=%.1fm（%s） → %s"),
					       *ModelKey, DistM, bCone ? TEXT("前方円錐") : TEXT("全周"), *P->GetName());
					SocialCall(P);
					SetMobState(EMobState::Alert);
					break;
				}
			}
			if (MobState == EMobState::Alert)
			{
				break;
			}
		}
		// 徘徊（SENTRY: v=0 は不動）。静穏時 = 滞在+微動（wander 6m・0.6m/s = turf SLOW でさらに鈍る）
		// 🔴 v47 §5c 階級別の動き（Ric 指定）: S=停止 / M=微動 / L=低速徘徊 / XL=活発。
		//   価値と難度の一本線 — 高 PE は当てにくく、吊られても長く晒される。
		// 🔴 v59 §2: **活性 PE は class 抑制（M=0.25 等）を受けない。**
		//   docs/52 §2「rig で活発に動き回る」。class 別の停止/微動は**通常 PE の生態**であって、
		//   活性個体（HELLHOUND）は ActiveSpeedMul で速く・広く徘徊する（Ric「動き回っている想定」）。
		const float ClassMoveK = bActivePE ? 1.0f : V47::ClassMoveMul[ClassIdx()];
		if ((Spec->VMove > 0.f || bActivePE) && ClassMoveK > 0.f)
		{
			// 活性は徘徊半径も広い（その場でうろつくのではなく走り回る）
			const float WanderREff = bActivePE ? V59::ActiveWanderRM
			                       : (GXGearPECalm ? MOB_CalmWanderRM : Spec->WanderR);
			// 🔴 v166 §2: 出現直後だけ**活動時の式**を使う（新しい定数を作らない）。
			//   bActivePE は立てないので、見た目も得点も変わらない。
			if (EmergeHasteT > 0.f) { EmergeHasteT -= Dt; }
			const bool bHaste = (EmergeHasteT > 0.f);
			const float BaseV = (bActivePE || bHaste) ? FMath::Max(Spec->VMove, 4.5f)
			                  : (GXGearPECalm ? MOB_CalmMoveMps : Spec->VMove * 0.5f);
			const float WanderVEff = BaseV * ((bActivePE || bHaste) ? 1.0f : ClassMoveK);
			// ══════ 🔴 v161 §4: 実速度（座標の差分）を母集団ごとに出す ══════
			//   期待値 = WanderVEff（通常 PE の徘徊速度そのもの）。
			//   亜空間から出た個体も**この同じ式**で動く（= 構造的に同一）ことを数で示す。
			if (MobState == EMobState::Wander && GXGearEmergeDiag != 0)
			{
				const double Now2 = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
				const FVector L2 = GetActorLocation();
				if (SpdWinT < 0.0) { SpdWinT = Now2; SpdWinL = L2; }
				else if (Now2 - SpdWinT >= 1.0)
				{
					const float Mps = FVector::Dist2D(L2, SpdWinL) / M2CM / float(Now2 - SpdWinT);
					SpdWinMax = FMath::Max(SpdWinMax, Mps);
					const float GapCm = L2.Z - (GroundZ(L2.X, L2.Y) + GroundOffsetCm());
					UE_LOG(LogTemp, Warning,
						TEXT("[SPD] 母集団=%s 状態=**%s** 級=%d %s 実速 **%.2f m/s**"
						     " / 期待(徘徊) %.2f / VMove %.2f / 係数 %.2f"
						     " ｜ 差 %+.2f %s ｜ 接地ギャップ %+.0fcm ｜ 出方=%s"),
						(FunnelTag == 2) ? TEXT("王の刻(亜空間)") : TEXT("通常PE"),
						// 🔴 v165 §1: 0.15 m/s が**静穏時だけの値か**を確かめるため状態を出す
						bActivePE ? TEXT("活動")
						          : (bHaste ? TEXT("出現直後")
						                    : (GXGearPECalm ? TEXT("静穏") : TEXT("その他"))),
						ClassIdx(), *ModelKey, Mps, WanderVEff, Spec->VMove, ClassMoveK,
						Mps - WanderVEff,
					       (FMath::Abs(Mps - WanderVEff) <= 0.35f) ? TEXT("✅ 一致")
					                                               : TEXT("🔴 ズレ"),
					       GapCm,
					       bDiagEmergeEver ? (bEmergeSpout ? TEXT("噴出の着地後") : TEXT("這い出る"))
					                       : TEXT("—"));
					SpdWinT = Now2; SpdWinL = L2;
				}
			}
			// ══════ 🔴 v167 §2: 出現直後は**外へ向かう意思**を持つ ══════
			//   v166 は速度式だけを変えたが動かなかった（中央 0.11 m/s）。
			//   理由 = 徘徊の目標が **SpawnLoc 半径 6m** に係留されていて、
			//   着いたら止まるから。**速度は上限であって命令ではない。**
			//   → 止まらず、**現在地から**外向きへ次の目標を引き続ける。
			//   🔴 振れ幅 ±70° と広いので、結果として中心に残る個体も出る（強制しない）。
			if (bHaste && MobState == EMobState::Idle)
			{
				WanderWait = 0.f;
				const FVector D = EmergeDir.IsNearlyZero()
					? FVector(1.f, 0.f, 0.f)
					: EmergeDir.RotateAngleAxis(
						FMath::FRandRange(-V134::EmergeBiasDeg, V134::EmergeBiasDeg),
						FVector::UpVector);
				const float R2 = FMath::FRandRange(V134::EmergeStepMinM,
				                                   V134::EmergeStepMaxM) * M2CM;
				WanderTarget = GetActorLocation() + D * R2;
				SetMobState(EMobState::Wander);
			}
			else if (MobState == EMobState::Idle)
			{
				WanderWait -= Dt;
				if (WanderWait <= 0.f)
				{
					const float Ang = FMath::FRandRange(0.f, 2.f * PI);
					const float R = FMath::FRandRange(0.f, WanderREff) * M2CM;
					// 🔴 v59 §2: 活性 PE は**現在地基準**で次の目標を引く（固定 SpawnLoc の周回でなく
					//   歩いた先から更に歩く = 地面を走り回る）。通常 PE は従来どおり SpawnLoc 係留。
					//   ただし家（SpawnLoc）から離れすぎたら家寄りへ引く = 遠い壁へ突っ込んで
					//   詰まるのを防ぎ、開けた巣内を走り回らせる（不具合64 の予防）。
					FVector Anchor = bActivePE ? GetActorLocation() : SpawnLoc;
					if (bActivePE &&
					    FVector::Dist2D(GetActorLocation(), SpawnLoc) > WanderREff * M2CM * 1.5f)
					{
						Anchor = SpawnLoc;   // 遠出しすぎ → 家の周りへ戻して走る
					}
					WanderTarget = Anchor + FVector(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, 0.f);
					SetMobState(EMobState::Wander);
				}
			}
			else
			{
				MoveGround(WanderTarget, WanderVEff, Dt);
				// 🔴 v59 §2 詰まり脱出（不具合64 の決定論的封鎖）: Wander 中は走っているはず。
				//   1.5s で純移動が乏しければ壁/カプセルに詰まっている → **家方向へ向け直し +
				//   小ナッジで剥がす**。詰まりが 1 診断窓（3s）を超えて続くことは構造的に無い。
				if (bActivePE)
				{
					ActiveStuckT += Dt;
					if (ActiveStuckT >= 1.5f)
					{
						const float StepM = FVector::Dist2D(GetActorLocation(), ActiveStuckPrev) / M2CM;
						if (StepM < 0.6f && SedateT <= 0.f)
						{
							FVector Away = SpawnLoc - GetActorLocation();
							Away.Z = 0.f;
							if (Away.SizeSquared() < 1.f) { Away = GetActorForwardVector() * -1.f; }
							Away = Away.GetSafeNormal();
							WanderTarget = GetActorLocation() + Away * (WanderREff * M2CM);
							FVector Nudge = GetActorLocation() + Away * 40.f;   // 壁/カプセルから剥がす
							Nudge.Z = GroundZ(Nudge.X, Nudge.Y) + GroundOffsetCm();
							SetActorLocation(Nudge);
							DiagNoteZ(TEXT("詰まり脱出のナッジ"));
							UE_LOG(LogTemp, Warning,
							       TEXT("[ACTIVE] %s 詰まり脱出（1.5s 純移動 %.2fm）→ 家方向へ再ターゲット"),
							       *ModelKey, StepM);
						}
						ActiveStuckPrev = GetActorLocation();
						ActiveStuckT = 0.f;
					}
				}
				if (FVector::Dist2D(GetActorLocation(), WanderTarget) < 150.f)
				{
					// 活性はほとんど止まらない（走り回る）。通常は従来どおり滞在。
					WanderWait = bActivePE ? FMath::FRandRange(0.2f, 0.8f)
					                       : FMath::FRandRange(MOB_WanderWaitMin, MOB_WanderWaitMax);
					SetMobState(EMobState::Idle);
				}
			}
		}
		break;
	}
	case EMobState::Alert:
		if (AXGearPawn* T = TopHate())
		{
			const FVector D = T->GetActorLocation() - GetActorLocation();
			// 不具合17: 向き直りもレート制限（瞬時スナップ禁止）
			SetActorRotation(FRotator(0.f, FMath::FixedTurn(GetActorRotation().Yaw,
			                                                D.Rotation().Yaw, MOB_TurnDeg * Dt), 0.f));
		}
		if (StateT >= MOB_AlertSec)
		{
			SetMobState(EMobState::Chase);
			LoseT = 0.f;
		}
		break;
	case EMobState::Chase:
	{
		AXGearPawn* T = TopHate();
		if (!T)
		{
			LoseT += Dt;
			if (LoseT >= MOB_LoseTargetSec)
			{
				Hate.Empty();
				SetMobState(EMobState::Return);
			}
			break;
		}
		LoseT = 0.f;
		// リーシュ（SENTRY leash 0 = 不動のためチェイス自体しない）
		if (Spec->LeashR > 0.f && DistSpawnM > Spec->LeashR)
		{
			UE_LOG(LogTemp, Log, TEXT("[MOB] %s リーシュ逸脱 → RETURN（無敵）"), *ModelKey);
			Hate.Empty();
			SetMobState(EMobState::Return);
			break;
		}
		FVector Goal = T->GetActorLocation();
		// HOUND パック: 1/2 番は ±90° 側面へ回り込み（§5.1）
		if (ModelKey == TEXT("MON_SHARD_HOUND") && PackIndex > 0)
		{
			const FVector Away = (GetActorLocation() - Goal).GetSafeNormal2D();
			const float Side = (PackIndex == 1) ? MOB_HoundFlankDeg : -MOB_HoundFlankDeg;
			Goal += Away.RotateAngleAxis(Side, FVector::UpVector) * 3.f * M2CM;
		}
		if (false && Spec->VMove > 0.f)   // 🔴 v45 §1: Chase の機体接近を恒久封鎖（回頭 = 睨みのみ残す）
		{
			const float StopM = Capsule ? Capsule->GetScaledCapsuleRadius() / M2CM : 1.f;
			MoveGround(Goal, Spec->VMove, Dt, StopM);
		}
		else
		{
			const FVector D = T->GetActorLocation() - GetActorLocation();
			SetActorRotation(FRotator(0.f, FMath::FixedTurn(GetActorRotation().Yaw,
			                                                D.Rotation().Yaw, MOB_TurnDeg * Dt), 0.f));
		}
		// 攻撃選択（射程内 + CD）— 🔴 v8.1 設計変更3（Ric 裁定）: PE は攻撃しない（既定）。
		// 仕様・実装は凍結保存 = xgear.PEAttack 1 で旧挙動（WINDUP→ACTIVE→RECOVER）へ復帰可能
		if (GXGearPEAttack)
		{
			const float DistM = FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM;
			for (int32 i = 0; i < Spec->NumAttacks; ++i)
			{
				if (AttackCDT[i] <= 0.f && DistM <= Spec->A[i].RangeM * (Spec->A[i].Shape == 3 ? 1.6f : 1.05f))
				{
					AttackIdx = i;
					AimDir = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
					UE_LOG(LogTemp, Log, TEXT("[MOB] %s WINDUP %s（%.1fs / 回避窓）"),
					       *ModelKey, Spec->A[i].Name, Spec->A[i].Windup);
					SetMobState(EMobState::Windup);
					break;
				}
			}
		}
		break;
	}
	case EMobState::Windup:
	{
		const FMobAttack& A = Spec->A[AttackIdx];
		// SENTRY: WINDUP 中 45°/s で追尾（読める回転）
		if (ModelKey == TEXT("MON_PRISM_SENTRY"))
		{
			if (AXGearPawn* T = TopHate())
			{
				const FVector Want = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
				const float WantYaw = Want.Rotation().Yaw;
				const float NowYaw = AimDir.Rotation().Yaw;
				const float NewYaw = FMath::FixedTurn(NowYaw, WantYaw, MOB_SentryTrackDeg * Dt);
				AimDir = FRotator(0.f, NewYaw, 0.f).Vector();
			}
		}
		SetActorRotation(FRotator(0.f, AimDir.Rotation().Yaw, 0.f));
		DrawTelegraph(A, StateT / A.Windup);
		if (StateT >= A.Windup)
		{
			SetMobState(EMobState::Active);
		}
		break;
	}
	case EMobState::Active:
	{
		const FMobAttack& A = Spec->A[AttackIdx];
		DrawTelegraph(A, 1.f);
		if (StateT >= A.ActiveSec * 0.5f && AttackCDT[AttackIdx] <= 0.f)
		{
			DoActiveHit(A);
			AttackCDT[AttackIdx] = A.CD;
		}
		if (StateT >= A.ActiveSec)
		{
			SetMobState(EMobState::Recover);
		}
		break;
	}
	case EMobState::Recover:
	{
		// 反撃窓（§2）— 1.2s 固定は仕様帯 0.8〜2.0 の中庸
		if (StateT >= 1.2f)
		{
			SetMobState(EMobState::Chase);
		}
		break;
	}
	}
}

// ===== v27 打ち上げ球（docs/31）========================================================
void AXGearMob::ApplyTurfSlow(float Mul, float Sec)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= MobTurfSlowUntil || Mul < MobTurfSlowMul)
	{
		MobTurfSlowMul = Mul;
		MobTurfSlowUntil = Now + Sec;
		// v33 §5: 適用の実測ログ（TurfSpeedMulNow 読み戻し = MoveMps へ乗るのと同じ値）
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] PE %s に SLOW ×%.2f（%.1fs）→ 実効速度倍率 %.2f（HP 不変・v33 §5）"),
		       *GetName(), Mul, Sec, TurfSpeedMulNow());
	}
}

void AXGearMob::ApplyTurfBlind(float Mul, float Sec)
{
	const double Now = GetWorld()->GetTimeSeconds();
	MobTurfBlindMul = (Now < MobTurfBlindUntil) ? FMath::Min(MobTurfBlindMul, Mul) : Mul;
	MobTurfBlindUntil = FMath::Max(MobTurfBlindUntil, Now + Sec);
}

float AXGearMob::TurfSpeedMulNow() const
{
	return (GetWorld()->GetTimeSeconds() < MobTurfSlowUntil) ? MobTurfSlowMul : 1.f;
}

float AXGearMob::TurfBlindMulNow() const
{
	return (GetWorld()->GetTimeSeconds() < MobTurfBlindUntil) ? MobTurfBlindMul : 1.f;
}
