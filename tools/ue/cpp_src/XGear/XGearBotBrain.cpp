#include "XGearBotBrain.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearPawn.h"

XGEAR5_API bool XGearIsThrallActive();
#include "XGearF1GameMode.h"
#include "XGearFlare.h"   // v32 §6 フレア（偽の光に騙される側）
#include "XGearCaptureDrone.h"   // v43 §5-1: 撃ち落とし（敵対者の浮上ドローン）
#include "XGearMob.h"            // v43 §5-2: 級選択（ネット pt に応じた獲物）
#include "XGearOrb.h"
#include "XGearPickup.h"
#include "XGearTuning.h"

using namespace XGearTuning;

static int32 GXGearBotWorstCase = 0;   // 1 = 全員常時スピンアップ⇄ブレーキ（最悪ケース / Ric 指定条件）
static FAutoConsoleVariableRef CVarXGearBotWorstCase(
	TEXT("xgear.BotWorstCase"), GXGearBotWorstCase,
	TEXT("1 = all bots alternate spinup/brake constantly (worst-case RPMn churn, energy cheat)"));

UXGearBotBrain::UXGearBotBrain()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearBotBrain::InitBot(int32 BotIndex, int32 Seed, const FVector& InCenter, float RadiusM)
{
	Rand.Initialize(Seed + BotIndex);   // シード固定 = 同一挙動で同期方式を A/B 比較できる
	Center = InCenter;
	RadiusCm = RadiusM * M2CM;
	PickNextTarget();
	ActionTimer = Rand.FRandRange(0.2f, 1.0f);
}

void UXGearBotBrain::PickNextTarget()
{
	const float Ang = Rand.FRandRange(0.f, 2.f * PI);
	const float R = RadiusCm * FMath::Sqrt(Rand.FRand());   // 円内一様
	Target = Center + FVector(FMath::Cos(Ang) * R, FMath::Sin(Ang) * R, 0.f);
}

void UXGearBotBrain::PickNextAction(bool bWorstCase)
{
	if (bWorstCase)
	{
		// 常時スピンアップ⇄ブレーキ交互（RPMn の量子化値が最速で振れる合成条件）
		bSpin = !bSpin;
		bBrake = !bSpin;
		ActionTimer = 0.7f;
		return;
	}
	const float Roll = Rand.FRand();
	bSpin = (Roll < 0.35f);
	bBrake = (!bSpin && Roll < 0.55f);
	ActionTimer = Rand.FRandRange(1.0f, 3.0f);
}

const TCHAR* UXGearBotBrain::ArchetypeName() const
{
	// v14: 性格を **archetype に畳んで固定**する。毎秒抽選では「同じ個体が毎秒別人」になり、
	//      プレイヤーが相手を読めない = 狡猾さ（蟲毒 原則1）が機能しない。
	if (Aggression >= AGENT_ArchAggro) { return TEXT("EXECUTOR"); }   // 条件が揃えば必ず襲う
	if (Aggression <= AGENT_ArchTimid) { return TEXT("COLLECTOR"); }  // 襲わない・早く逃げる
	return TEXT("STALKER");                                           // 失速者・格上のみ狙う
}

// v14 好敵手化: 「相手」はプレイヤーだけではない。徘徊機体どうしも獲物であり競争相手である。
AXGearPawn* UXGearBotBrain::PickRival(AXGearPawn* Me, float& OutDistM) const
{
	AXGearPawn* Best = nullptr;
	float BestW = 1e18f;
	OutDistM = 1e9f;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* R = *It;
		if (R == Me || R->IsDying() || R->IsImmune())
		{
			continue;
		}
		if (R->IsStealth())
		{
			continue;   // v14 A-1: **消灯中は見えない** → 狩りの候補から外れる
		}
		const float D = FVector::Dist2D(R->GetActorLocation(), Me->GetActorLocation()) / M2CM;
		float W = D;
		if (R->Score > Me->Score)
		{
			W *= AGENT_UpsetSeekMul;   // D-2 の対称: 徘徊機体も**格上を優先して狙う**
		}
		if (R->IsVulnerable())
		{
			W *= 0.5f;                 // 失速者には群がる（蟲毒）
		}
		// v32 §5【暫定裁定 V32-3】: 徘徊機体も仇を優先する（AI に殺されても悔しさは同じ、の対称 =
		// AI も悔しがる）。/ §3: 賞金首は皆の的（+50% の対価）
		if (Me->HasRevengeMarkOn(R))
		{
			W *= 0.55f;
		}
		if (R->bBounty)
		{
			W *= 0.65f;
		}
		if (W < BestW)
		{
			BestW = W;
			Best = R;
			OutDistM = D;
		}
	}
	return Best;
}

void UXGearBotBrain::TickAgent(AXGearPawn* P, float Dt)
{
	// docs/19 §7 + v14 好敵手化: COLLECT / HUNT / FLEE。性格は **archetype で決定論化**。
	const FVector MyLoc = P->GetActorLocation();

	// 管轄判定。🔴 v31 是正: 旧実装は F-1 の解析幾何（120m×3方位・半径 70）を**ハードコード**して
	// いたため、F-2 の実巣（(0,120)/(0,0)/(205,25)）と食い違い、拡大 ×2.8 にも追従していなかった
	// （= ボットが誤った盤面認識で FLEE/COLLECT を決めていた）。実 Warden を単一真実源にする。
	AXGearF1GameMode* F1GM = AXGearF1GameMode::Get(GetWorld());
	auto InJurisdiction = [&](const FVector& Loc)
	{
		if (F1GM)
		{
			return F1GM->IsInAnyJurisdiction(Loc);
		}
		const float Angles[] = {90.f, 210.f, 330.f};   // F-1 解析幾何（GameMode 不在時の退避）
		for (float A : Angles)
		{
			const FVector C(F1JrCenterDistM * FMath::Cos(FMath::DegreesToRadians(A)) * M2CM,
			                F1JrCenterDistM * FMath::Sin(FMath::DegreesToRadians(A)) * M2CM, 0.f);
			if (FVector::Dist2D(Loc, C) / M2CM <= F1JrRadiusM)
			{
				return true;
			}
		}
		return false;
	};

	if (!bArchLogged)
	{
		bArchLogged = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[MOB] agent %s = **%s**（aggression %.2f / greed %.2f / caution %.2f）"),
		       *P->GetName(), ArchetypeName(), Aggression, Greed, Caution);
	}

	float RivalD = 1e9f;
	AXGearPawn* Rival = PickRival(P, RivalD);

	// 状態判定（1s ごと・**抽選をやめてしきい値で決める** = 外形から読める）
	DecideT -= Dt;
	if (DecideT <= 0.f)
	{
		DecideT = 1.f;
		const int32 Prev = AgentState;
		const FString Arch(ArchetypeName());
		// 逃げ出す HP は caution が高いほど早い（臆病な個体は早く逃げる = 読める差）
		const float FleeHpn = AGENT_FleeHpn + (Caution - 0.5f) * 0.20f;
		// 🔴 v21 M-3: 王に取り込まれた徘徊機体は **archetype に関わらず FLEE を捨てる**。
		//    「逃げ回っていたものが逃げなくなる」= 終盤に狩る側/狩られる側が反転する。
		if (XGearIsThrallActive())
		{
			AgentState = 1;   // HUNT 固定
		}
		else if (P->HPn() < FleeHpn || P->IsVulnerable())
		{
			AgentState = 2;   // FLEE
		}
		// v27 TURF BLIND: 徘徊機体の目 = 視認距離 ×BlindMul（docs/31 §2 表）
		else if (Rival && RivalD < AGENT_HuntR * P->BlindMul() && P->RPMn >= AGENT_HuntRpmMin
		         && !InJurisdiction(Rival->GetActorLocation()))
		{
			const bool bWeaker = Rival->HPn() < P->HPn() + AGENT_HuntHpMargin;
			const bool bJuicy = Rival->IsVulnerable() || Rival->Score > P->Score;
			// EXECUTOR: 条件が揃えば**必ず**襲う / STALKER: 旨みがある時だけ / COLLECTOR: 襲わない
			const bool bHunt = (Arch == TEXT("EXECUTOR")) ? bWeaker
			                 : (Arch == TEXT("STALKER")) ? (bWeaker && bJuicy)
			                 : false;
			AgentState = bHunt ? 1 : 0;
		}
		else
		{
			AgentState = 0;
		}
		if (AgentState != Prev)
		{
			// 不具合30 の横展開: 固定長配列を index で引かない（要素を足したら壊れる形にしない）
			auto AgentName = [](int32 V) -> const TCHAR*
			{
				switch (V)
				{
				case 0: return TEXT("COLLECT");
				case 1: return TEXT("HUNT");
				case 2: return TEXT("FLEE");
				}
				return TEXT("?");
			};
			UE_LOG(LogTemp, Log, TEXT("[MOB] agent %s(%s) %s→%s"),
			       *P->GetName(), ArchetypeName(), AgentName(Prev), AgentName(AgentState));
			// v15 検収（🔴 計測のみ = 判断には使わない）: archetype 別の狩り回数を GameMode へ
			if (AgentState == 1)
			{
				if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
				{
					F1->NoteAgentHunt(ArchetypeName(), Rival && Rival->IsPlayerControlled());
				}
			}
		}
	}

	// v31 タスク3: 事件吸引（金PE / 執行閃光 / オーブ雨）。COLLECT 偏重の archetype も**必ず反応**
	// する（Ric「徘徊機体の腰を上げる」）。FLEE と至近戦闘（<25m の HUNT）だけは事件より命を優先。
	FVector EvtLoc = FVector::ZeroVector;
	const bool bAttract = F1GM && F1GM->GetAttract(EvtLoc)
		&& FVector::Dist2D(EvtLoc, MyLoc) / M2CM <= EVT_ReactRM
		&& AgentState != 2 && !(AgentState == 1 && RivalD < 25.f);
	if (!bAttract)
	{
		bEvtReactLogged = false;
	}

	// ---- 🔴 v43 §5-1 撃ち落とし: 敵対者の浮上ドローンが射程内なら、バルーンを狙って射撃 ----
	//   優先度 = 射撃 pt に比例（間隔 = BotShootCdSec × 3 / pt）。妨害得点なしの原則は不変。
	//   FLEE 中は撃たない（命が先）。RPM 残量ゲート = 失速圏へ自分から落ちない（>0.55）。
	BotShootCd -= Dt;
	BotNetCd -= Dt;
	if (AgentState != 2 && BotShootCd <= 0.f && P->RPMn > 0.55f)
	{
		AXGearCaptureDrone* TgtD = nullptr;
		float BestDD = V43::BotShootBalloonRM;
		for (TActorIterator<AXGearCaptureDrone> Di(GetWorld()); Di; ++Di)
		{
			if (!Di->IsBalloonLive() || Di->DroneOwner() == P)
			{
				continue;   // 自分の獲物は撃たない
			}
			const float D = FVector::Dist(Di->GetBalloonLoc(), MyLoc) / M2CM;
			if (D < BestDD)
			{
				BestDD = D;
				TgtD = *Di;
			}
		}
		if (TgtD)
		{
			const FVector Aim = (TgtD->GetBalloonLoc() - (MyLoc + FVector(0.f, 0.f, 60.f)))
				.GetSafeNormal();
			if (P->TryFireShot(TEXT("v43 撃ち落とし"), &Aim))
			{
				BotShootCd = V43::BotShootCdSec * 3.f / float(FMath::Max(1, P->ProfileShotAxis()));
				if (!bShootLogged)
				{
					bShootLogged = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[MOB] agent %s(%s) が敵対者のバルーンを狙撃（%.0fm / 射撃%d = 間隔 %.1fs）— 輸送のドラマの対称化"),
					       *P->GetName(), ArchetypeName(), BestDD, P->ProfileShotAxis(), BotShootCd);
				}
			}
			else
			{
				BotShootCd = 0.8f;   // 失速圏などで撃てない → 少し置いて再試行
			}
		}
	}

	// ---- 🔴 v43 §5-2 機会主義ネット（較正②）: 射程内の最寄り PE へ状態を問わず射出（FLEE のみ除外）。
	//   較正①の実測 = AutoPilot プレイヤー 1632 点 vs agent 130 点（gap@270 1805）。原因は
	//   「プレイヤー機だけ常時ネット」の非対称。**同じ機会**を与える（優先目標の級選択は下の goal が担う）
	if (AgentState != 2 && P->NetCdT <= 0.f && BotNetCd <= 0.f)
	{
		AXGearMob* NetTgt = nullptr;
		float NetBestD = V43::BotNetRM;
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			if (Mi->MobState == EMobState::Dead || Mi->MobState == EMobState::Return
			    || Mi->IsLevitating() || Mi->GameplaySpanM() > 10.f)
			{
				continue;
			}
			const float D = FVector::Dist2D(Mi->GetActorLocation(), MyLoc) / M2CM;
			if (D < NetBestD)
			{
				NetBestD = D;
				NetTgt = *Mi;
			}
		}
		if (NetTgt)
		{
			const FVector Aim = (NetTgt->GetActorLocation() - MyLoc).GetSafeNormal2D();
			P->TryLaunchNet(TEXT("v43 agent 機会ネット"), &Aim);
			BotNetCd = 0.5f;
			if (!bPreyLogged)
			{
				bPreyLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[MOB] agent %s(%s) が級選択でネット（%s %.2fm 級 / ネット%d）— 収入の動詞が全員のものに"),
				       *P->GetName(), ArchetypeName(), *NetTgt->ModelKey,
				       NetTgt->GameplaySpanM(), P->ProfileNetAxis());
			}
		}
	}

	// 目標決定
	FVector Goal = MyLoc + P->GetActorForwardVector() * 500.f;
	bool bCharge = false;
	// v14 E-1 参加: **寄生を担いだら押し付けに行く**（横インタラクションに AI が入る）
	if (P->HasParasite() && Rival && RivalD < AGENT_ParaPushR && AgentState != 2)
	{
		Goal = Rival->GetActorLocation();
		bCharge = P->RPMn < 0.9f;
		if (!bParaPushLogged)
		{
			bParaPushLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[PARA] agent %s(%s) が %s へ寄生を押し付けに向かう（%.0fm）"),
			       *P->GetName(), ArchetypeName(), *Rival->GetName(), RivalD);
		}
	}
	else if (bAttract)
	{
		Goal = EvtLoc;
		bCharge = P->RPMn < 0.9f;   // 事件は速い者勝ち（交差点に遅れて着く者は残飯を拾う）
		if (!bEvtReactLogged)
		{
			bEvtReactLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] agent %s(%s) が事件へ反応（%.0fm 先へ向かう）"),
			       *P->GetName(), ArchetypeName(), FVector::Dist2D(EvtLoc, MyLoc) / M2CM);
		}
	}
	else if (AgentState == 1 && Rival)
	{
		bParaPushLogged = false;
		// v32 §6 フレア: **偽の光が実機より近ければそちらを追う**（騙されるのは目 = 世界の側。
		//   HUD・レーダー・王は騙されない = §2.1 / docs/30。自分の偽者には騙されない）
		AXGearFlare* Fooled = nullptr;
		float FooledD = RivalD;
		for (TActorIterator<AXGearFlare> Fi(GetWorld()); Fi; ++Fi)
		{
			if (Fi->GetShooter() == P)
			{
				continue;
			}
			const float FD = FVector::Dist2D(Fi->GetActorLocation(), MyLoc) / M2CM;
			if (FD < FooledD && FD < AGENT_HuntR * P->BlindMul())
			{
				FooledD = FD;
				Fooled = *Fi;
			}
		}
		if (Fooled)
		{
			Goal = Fooled->GetActorLocation();
			bCharge = P->RPMn < 0.9f;
			if (!bFlareFooledLogged)
			{
				bFlareFooledLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[FLARE] agent %s(%s) が偽の光 %s を追う（%.0fm — 実機 %s %.0fm より近い）"),
				       *P->GetName(), ArchetypeName(), *Fooled->GetName(), FooledD,
				       *Rival->GetName(), RivalD);
			}
			FVector ToF = Goal - MyLoc;
			ToF.Z = 0.f;
			P->SetBotDrive(ToF.GetSafeNormal(), bCharge || bSpin, bBrake);
			return;
		}
		bFlareFooledLogged = false;
		// HUNT: 側面 ±60° から接近。射程 3m で Spin Burst
		const FVector Away = (MyLoc - Rival->GetActorLocation()).GetSafeNormal2D();
		Goal = Rival->GetActorLocation()
			+ Away.RotateAngleAxis(AGENT_ApproachAngle, FVector::UpVector) * 150.f;
		bCharge = P->RPMn < 0.9f;
		if (RivalD < AGENT_BurstRange)
		{
			if (P->TryBurst())
			{
				UE_LOG(LogTemp, Log, TEXT("[MOB] agent %s(%s) HUNT Burst! → %s"),
				       *P->GetName(), ArchetypeName(), *Rival->GetName());
			}
		}
	}
	else
	{
		bParaPushLogged = false;
		// COLLECT / FLEE: 最寄りの獲物へ。
		//  ・**オーブも獲物に含める**（v14: これまでプレイヤーの独占だった = 悔しさが生まれない）
		//  ・FLEE は **管轄を逃げ込み先として選ぶ**（自分も危険だが、追手も入って来られない）
		float Best = 1e18f;
		bool bBestIsOrb = false;
		// ---- 🔴 v43 §5-2 級選択: 自分のネット pt に応じた級を狙う（運び屋は早くから L を狙う）----
		//   好み級 = ネット pt 1-2 → S/M・3 → M/L・4-5 → L/XL。好みは距離を割り引く（読める個性）。
		AXGearMob* PreyBest = nullptr;
		float PreyBestW = 1e18f;
		if (AgentState != 2)
		{
			const int32 NetPt = P->ProfileNetAxis();
			for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
			{
				AXGearMob* M = *Mi;
				if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return
				    || M->IsLevitating())
				{
					continue;
				}
				const float Span = M->GameplaySpanM();
				if (Span > 10.f) { continue; }   // APEX は獲物ではない
				const float DM = FVector::Dist2D(M->GetActorLocation(), MyLoc) / M2CM;
				if (DM > V43::BotPreySeekRM) { continue; }
				int32 Cls = 3;
				for (int32 c = 0; c < 3; ++c) { if (Span < V43::ClassMaxSpan[c]) { Cls = c; break; } }
				const bool bPrefer = (NetPt <= 2) ? (Cls <= 1) : (NetPt == 3) ? (Cls == 1 || Cls == 2)
				                                                              : (Cls >= 2);
				float W = DM * M2CM * (bPrefer ? 0.55f : 1.35f);
				if (M->IsGold()) { W *= 0.4f; }   // 金は皆の的（事件吸引と同じ方向）
				// 🔴 v46 §3b-4: 自分の奪取マーク付き獲物を最優先（撃墜→強奪を bot も実行する。
				//   プレイヤーの獲物が**実際に狙われる**ことの実測保証。撃墜頻度は射撃 pt が既に司る）
				if (M->StealMarkBy.Get() == P
				    && GetWorld()->GetTimeSeconds() <= M->StealMarkUntil)
				{
					W *= V46::BotStealBiasW;
				}
				if (W < PreyBestW)
				{
					PreyBestW = W;
					PreyBest = M;
				}
			}
		}
		if (PreyBest)
		{
			Best = PreyBestW;
			Goal = PreyBest->GetActorLocation();
		}
		for (TActorIterator<AXGearPickup> It(GetWorld()); It; ++It)
		{
			if (It->IsHidden())
			{
				continue;
			}
			float D = FVector::Dist2D(It->GetActorLocation(), MyLoc);
			const bool bJr = InJurisdiction(It->GetActorLocation());
			if (AgentState == 2)
			{
				D *= bJr ? AGENT_JrFleeBonus : 1.f;   // 逃走中は管轄を**選ぶ**（v14 で反転）
			}
			else if (bJr)
			{
				D *= (2.0f - Greed);   // 貪欲な個体ほど管轄の危険を軽く見る（読める差）
			}
			if (D < Best)
			{
				Best = D;
				Goal = It->GetActorLocation();
				bBestIsOrb = false;
			}
		}
		for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
		{
			if (It->IsHidden() || !It->IsOrbActive())
			{
				continue;
			}
			const float DM = FVector::Dist2D(It->GetActorLocation(), MyLoc) / M2CM;
			// 🔴 v43 §5-3: 索敵 AGENT_OrbSeekR → BotOrbSeekRM（90m）。執行現場の粒へ bot も向かう
			if (DM > V43::BotOrbSeekRM)
			{
				continue;
			}
			float D = DM * M2CM / AGENT_GreedOrbMul;   // オーブは進化 = 割り引いて優先
			if (AgentState == 2 && !InJurisdiction(It->GetActorLocation()))
			{
				D *= 1.6f;   // 逃走中はオーブより逃げ場を優先
			}
			if (D < Best)
			{
				Best = D;
				Goal = It->GetActorLocation();
				bBestIsOrb = true;
			}
		}
		if (bBestIsOrb && !bOrbSeekLogged)
		{
			bOrbSeekLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[ORB] agent %s(%s) がオーブを狙う（%.0fm / greed %.2f）"),
			       *P->GetName(), ArchetypeName(), Best / M2CM * AGENT_GreedOrbMul, Greed);
		}
		bCharge = (AgentState == 2 && P->RPMn < 0.6f);   // FLEE 中は失速圏から抜ける
	}
	FVector To = Goal - MyLoc;
	To.Z = 0.f;
	P->SetBotDrive(To.GetSafeNormal(), bCharge || bSpin, bBrake);
}

void UXGearBotBrain::TickComponent(float DeltaTime, ELevelTick TickType,
                                   FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AXGearPawn* P = Cast<AXGearPawn>(GetOwner());
	if (!P || !P->HasAuthority())
	{
		return;
	}

	if (bAgentMode)
	{
		// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動
		ActionTimer -= DeltaTime;
		if (ActionTimer <= 0.f)
		{
			PickNextAction(false);
		}
		TickAgent(P, DeltaTime);
		return;
	}

	const bool bWorstCase = GXGearBotWorstCase != 0;

	ActionTimer -= DeltaTime;
	if (ActionTimer <= 0.f)
	{
		PickNextAction(bWorstCase);
	}

	if (bWorstCase)
	{
		P->Energy = EnergyMax;   // 計測専用チート（Energy 枯渇で churn が止まるのを防ぐ）
	}

	// 追尾モード: 目標 = プレイヤー機（居なければ徘徊にフォールバック）
	if (bChasePlayer)
	{
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (APawn* PlayerPawn = PC->GetPawn())
			{
				Target = PlayerPawn->GetActorLocation();
				// v32 §6 フレア: 追尾ボットも**目で追う** — 偽の光が本物より近ければそちらへ
				// （FlareTest リグの決定論証明にもこの経路を使う。自分の偽者には騙されない）
				const float DP = FVector::Dist2D(PlayerPawn->GetActorLocation(),
				                                 P->GetActorLocation());
				for (TActorIterator<AXGearFlare> Fi(GetWorld()); Fi; ++Fi)
				{
					if (Fi->GetShooter() == P)
					{
						continue;
					}
					const float DF = FVector::Dist2D(Fi->GetActorLocation(), P->GetActorLocation());
					if (DF < DP)
					{
						Target = Fi->GetActorLocation();
						if (!bFlareFooledLogged)
						{
							bFlareFooledLogged = true;
							UE_LOG(LogTemp, Warning,
							       TEXT("[FLARE] 追尾機 %s が偽の光 %s へ逸れた（%.0fm < 本物 %.0fm）"),
							       *P->GetName(), *Fi->GetName(), DF / M2CM, DP / M2CM);
						}
						break;
					}
				}
			}
		}
	}
	else
	{
		bFlareFooledLogged = false;
	}

	FVector To = Target - P->GetActorLocation();
	To.Z = 0.f;
	if (!bChasePlayer && To.SizeSquared() < FMath::Square(1.5f * M2CM))
	{
		PickNextTarget();
		To = Target - P->GetActorLocation();
		To.Z = 0.f;
	}

	P->SetBotDrive(To.GetSafeNormal(), bSpin, bBrake);
}
