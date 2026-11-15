#include "XGearBotBrain.h"
#include "XGearMovementComponent.h"   // C-2P: BlockedSec / BlockNormal (bots steer away when pressed against the same thing)
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "XGearGTProbe.h"
#include "XGearRelic.h"   // 🔴 v198 §1: RELIC を取りに行く
#include "XGearNetFunnel.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearPawn.h"

XGEAR5_API bool XGearIsThrallActive();
bool XGearBotFix11();   // v62-11: C-16/19/20 の根治ノブ（0 = v62-10 挙動 = 陰性対照）
#include "XGearF1GameMode.h"
#include "XGearFlare.h"   // v32 §6 フレア（偽の光に騙される側）
#include "XGearCaptureDrone.h"   // v43 §5-1: 撃ち落とし（敵対者の浮上ドローン）
#include "XGearKing.h"
#include "XGearCrownbearer.h"   // v73 docs/62 §3           // 🔴 v62 §4: ボス戦の宝珠狙撃（共有標的）
#include "XGearMob.h"            // v43 §5-2: 級選択（ネット pt に応じた獲物）
#include "XGearOrb.h"
#include "XGearPickup.h"
#include "XGearItemPickup.h"   // 🔴 v62-8 §6: 保持アイテム（マッシュ）を拾いに行く
#include "XGearSemtex.h"       // 🔴 v62-8 §6: セムテックスの拾得物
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

// 🔴 v49 §5（docs/49）: bot の人間化 — 既定 ON。0 = 旧来の即時反応（before/after の対照群）
static int32 GXGearBotHuman = 1;
static FAutoConsoleVariableRef CVarXGearBotHuman(
	TEXT("xgear.BotHuman"), GXGearBotHuman,
	TEXT("v49 §5: 1=操舵レート制限+目標ヒステリシス+照準偏差（既定）/ 0=旧来（即時反応の対照群）"),
	ECVF_Cheat);

// 🔴 v62-8 §6（Ric「ライバル機体の高度化」）: bot の保持アイテム / 近接の使用。
//   既定 ON だが**技量は低く**始める（Ric 指示「攻撃的な既定値を置かない」）。
//   xgear.BotItems 0 = 完全に旧挙動（射撃・ネットのみ = v62-7 と同一）。
// 🔴 v198 §1: bot も RELIC を取りに行く（AI 対称性 = docs/43 §5。これが無いと無人ランで取得 0 = 測れない）
static int32 GXGearRelicBotSeek = 1;
static FAutoConsoleVariableRef CVarXGearRelicBotSeek(
	TEXT("xgear.RelicBotSeek"), GXGearRelicBotSeek,
	TEXT("v198 §1: 1 = bot が段 3 未満なら範囲内の RELIC へ向かう（既定）/ 0 = 向かわない"));
static float GXGearRelicBotSeekRM = 80.f;
static FAutoConsoleVariableRef CVarXGearRelicBotSeekRM(
	TEXT("xgear.RelicBotSeekRM"), GXGearRelicBotSeekRM,
	TEXT("v198 §1: bot が RELIC へ向かう範囲[m]（暫定 80）"));
static int32 GXGearBotItems = 1;
static FAutoConsoleVariableRef CVarXGearBotItems(
	TEXT("xgear.BotItems"), GXGearBotItems,
	TEXT("v62-8 §6: 1=bot がセムテックス/マッシュ/近接ブレードも使う（既定）/ 0=旧挙動（射撃・ネットのみ）"),
	ECVF_Default);
static float GXGearBotItemSkill = -1.f;
static FAutoConsoleVariableRef CVarXGearBotItemSkill(
	TEXT("xgear.BotItemSkill"), GXGearBotItemSkill,
	TEXT("v62-8 §6: bot のアイテム技量 0..1（-1=設計値 0.35 = 控えめ）。難度の単一ノブ"),
	ECVF_Default);

// 🔴 v122: bot の粒索敵半径（0 = CFG 既定）。振って比を測るための cvar。
static float GBotOrbSeekRM = 0.f;
static FAutoConsoleVariableRef CVarBotOrbSeekRM(
	TEXT("xgear.BotOrbSeekRM"), GBotOrbSeekRM,
	TEXT("v122: bot が粒を索敵する半径[m]（0 = CFG 既定）"), ECVF_Cheat);
float XGearBotOrbSeekRM()
{
	return (GBotOrbSeekRM > 0.f) ? GBotOrbSeekRM : XGearTuning::V43::BotOrbSeekRM;
}

// [BOT-ITEM] の帳簿（種別ごと = 合算しない / docs/56 類型C）。
// 🔴 0 件を ✅ にしない（類型D）ため、セッション終了時に総数 0 なら 🔴 を出す（XGearBotItemSummary）。
namespace XGearBotItemLedger
{
	static int32 NBlade = 0, NMash = 0, NSemtex = 0, NPod = 0;
}

XGEAR5_API void XGearBotItemSummary()
{
	const int32 NAtk = XGearBotItemLedger::NBlade + XGearBotItemLedger::NMash
		+ XGearBotItemLedger::NSemtex;
	const int32 NPod = XGearBotItemLedger::NPod;
	// 🔴 種別ごとに数える（合算しない = docs/56 類型C）。0 件は ✅ にしない（類型D）。
	//   v62-9 [Q]6 で**シールドポッド（防御）**が加わったので、表示だけでなく**判定も分ける** —
	//   合算のままだと「攻撃が多いだけで守りが 0」でも「計 N 回 ✅」と読めてしまう。
	//   🔴 ただし防御の 0 は 🔴 ではなく **⚠ 判定不能**: bot が捕獲ドローンを飛ばし、かつ
	//   それが脅威に晒される場面が**その試合で一度も無かった**可能性が現実にあるため
	//   （攻撃の 0 は「間合いに敵が居なかった」が考えにくいので 🔴 のまま）。
	const TCHAR* AtkV = (GXGearBotItems == 0) ? TEXT("（無効 = 対照群）")
		: (NAtk > 0 ? TEXT("✅") : TEXT("🔴 0 回 = 機構が届いていない（docs/56 類型D）"));
	const TCHAR* PodV = (GXGearBotItems == 0) ? TEXT("（無効 = 対照群）")
		: (NPod > 0 ? TEXT("✅")
		            : TEXT("⚠ 0 回 = 判定不能（守るべきドローンが脅威に晒される場面が無かった可能性）"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[BOT-ITEM] 総括（技量 %.2f）: 攻撃 %d 回 %s = ブレード %d / マッシュ %d / セムテックス %d"
	            " ｜ 防御 %d 回 %s = シールドポッド"),
	       (GXGearBotItemSkill >= 0.f) ? GXGearBotItemSkill : V62B::ItemSkill0,
	       NAtk, AtkV, XGearBotItemLedger::NBlade, XGearBotItemLedger::NMash,
	       XGearBotItemLedger::NSemtex, NPod, PodV);
}

void UXGearBotBrain::LogBotItem(AXGearPawn* P, const TCHAR* Item, AXGearPawn* Tgt, float DistM)
{
	if (FCString::Strcmp(Item, TEXT("ブレード")) == 0) { ++XGearBotItemLedger::NBlade; }
	else if (FCString::Strcmp(Item, TEXT("マッシュ")) == 0) { ++XGearBotItemLedger::NMash; }
	else if (FCString::Strcmp(Item, TEXT("シールドポッド")) == 0) { ++XGearBotItemLedger::NPod; }
	else { ++XGearBotItemLedger::NSemtex; }
	UE_LOG(LogTemp, Warning,
	       TEXT("[BOT-ITEM] %s(%s) が %s を使用 → %s %s（%.0fm・攻撃性 %.2f・慎重さ %.2f・技量 %.2f）"),
	       *P->GetName(), ArchetypeName(), Item,
	       Tgt ? TEXT("対象") : TEXT("自分の獲物を守る（最寄りの敵）"),
	       Tgt ? *Tgt->GetName() : TEXT(""), DistM,
	       Aggression, Caution, (GXGearBotItemSkill >= 0.f) ? GXGearBotItemSkill : V62B::ItemSkill0);
}

// 🔴 C-2P（PRISMFALL の直し C・Ric 2026-11-15「bot は動きで避ける」= REPORT_LC_1 §1.3 の案 C）
//   名指し（L-C 段 C）: bot の古い移動の道の掃引が、三角形そのものを当たりにしている目印の形（LND_GATE_01_ai・cry1・LND_STATUE_PRAY_01）に
//   押し付けられ続ける = 機体 9 機で 3.6〜9.0ms。bot の頭には「当たっている」を見る口が無かった（目標へ向き続ける）。
//   直し = 掃引が BotAvoidPressSec 秒 続けて止められたら、当たった面に沿う向き（目標に近い側）+ 面から離れる向きへ BotAvoidHoldSec 秒 切り替える。
//   目標が面の真向こう（沿う向きが決まらない）なら、避けるたびに左右を入れ替える（凹んだ角から出る）。
static int32 GXGearBotAvoid = 2;
static FAutoConsoleVariableRef CVarXGearBotAvoid(
	TEXT("xgear.BotAvoid"), GXGearBotAvoid,
	TEXT("C-2P: 2 = 重い形を先に見て離れる + 押し付けられたら避ける（既定）/ 1 = 押し付けられ続けたら面に沿う向きへ避けるだけ / 0 = 前（目標へ向き続ける = 陰性対照）"),
	ECVF_Cheat);
static float GXGearBotAvoidPressSec = 0.35f;
static FAutoConsoleVariableRef CVarXGearBotAvoidPressSec(TEXT("xgear.BotAvoidPressSec"), GXGearBotAvoidPressSec,
	TEXT("C-2P: bot が避け始めるまでに押し付けられている秒（既定 0.35）"), ECVF_Cheat);
static float GXGearBotAvoidHoldSec = 0.9f;
static FAutoConsoleVariableRef CVarXGearBotAvoidHoldSec(TEXT("xgear.BotAvoidHoldSec"), GXGearBotAvoidHoldSec,
	TEXT("C-2P: bot が避ける向きを保つ秒（既定 0.9）"), ECVF_Cheat);

static float GXGearBotWhiskM = 6.f;
static FAutoConsoleVariableRef CVarXGearBotWhiskM(TEXT("xgear.BotWhiskM"), GXGearBotWhiskM,
	TEXT("C-2P: bot が重い形を先に見る距離 m（既定 6・速いときは 速さ × 0.7 秒 まで伸びる）"), ECVF_Cheat);
static int32 GXGearBotStuckMap = 0;
static FAutoConsoleVariableRef CVarXGearBotStuckMap(TEXT("xgear.BotStuckMap"), GXGearBotStuckMap,
	TEXT("C-2P 計測の口: 1 = bot の進まない窓の 1 回目に、周り 30 × 30m の地図（当たりの球が置けるか・床の高さ）を [BOT-MAP] に出す（既定 0）"), ECVF_Cheat);
static int32 GXGearBotAvoidTris = 3000;
static FAutoConsoleVariableRef CVarXGearBotAvoidTris(TEXT("xgear.BotAvoidTris"), GXGearBotAvoidTris,
	TEXT("C-2P: bot が先に避ける「重い形」= 当たりが三角形そのもの かつ 三角形がこの数以上（既定 3000）"), ECVF_Cheat);

// 重い形か（当たり = 三角形そのもの・三角形が xgear.BotAvoidTris 枚以上）。形ごとに 1 回だけ調べて覚える
static bool XGearBotIsHeavyShape(const FHitResult& H)
{
	const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(H.GetComponent());
	const UStaticMesh* SM = C ? C->GetStaticMesh() : nullptr;
	if (!SM)
	{
		return false;
	}
	static TMap<TWeakObjectPtr<const UStaticMesh>, bool> Cache;
	static int32 CacheTris = -1;
	if (CacheTris != GXGearBotAvoidTris) { Cache.Reset(); CacheTris = GXGearBotAvoidTris; }
	if (const bool* F = Cache.Find(SM))
	{
		return *F;
	}
	const UBodySetup* BS = SM->GetBodySetup();
	const bool bHeavy = BS && BS->CollisionTraceFlag == CTF_UseComplexAsSimple && SM->GetNumTriangles(0) >= GXGearBotAvoidTris;
	Cache.Add(SM, bHeavy);
	if (bHeavy)
	{
		UE_LOG(LogTemp, Warning, TEXT("[BOT-AVOID] 重い形を覚えた: %s（三角形 %d・当たり = 三角形そのもの）= bot は先に見て離れる"), *SM->GetName(), SM->GetNumTriangles(0));
	}
	return bHeavy;
}

FVector UXGearBotBrain::AvoidDir(AXGearPawn* P, const FVector& Want, float Dt)
{
	if (GXGearBotAvoid == 0 || !P)
	{
		return Want;
	}
	// ---- 2 版: 先に見て離れる（重い形だけ）----
	if (GXGearBotAvoid >= 2)
	{
		if (WhiskHold > 0.f)
		{
			WhiskHold -= Dt;
			return WhiskVec;
		}
		WhiskT -= Dt;
		const FVector W2w = FVector(Want.X, Want.Y, 0.f).GetSafeNormal();
		UWorld* Wd = P->GetWorld();
		if (WhiskT <= 0.f && Wd && !W2w.IsNearlyZero())
		{
			WhiskT = 0.1f;
			++WhiskProbeN;
			const FVector C = P->GetActorLocation();
			const float L = FMath::Max(GXGearBotWhiskM * 100.f, float(P->GetVelocity().Size2D()) * 0.7f);
			const float LS = L * 0.6f;
			FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearBotWhisk), false, P);
			const FCollisionObjectQueryParams Obj(ECC_WorldStatic);
			auto Probe = [&](const FVector& Dir, float Len, FHitResult& H) -> bool
			{
				return Wd->LineTraceSingleByObjectType(H, C, C + Dir * Len, Obj, QP) && H.ImpactNormal.Z < 0.5f && XGearBotIsHeavyShape(H);
			};
			const FVector Wa = W2w.RotateAngleAxis(-35.f, FVector::UpVector), Wb = W2w.RotateAngleAxis(35.f, FVector::UpVector);
			FHitResult Hc, Ha, Hb;
			const bool bC = Probe(W2w, L, Hc), bA = Probe(Wa, LS, Ha), bB = Probe(Wb, LS, Hb);
			if (bC || bA || bB)
			{
				FVector Steer = W2w;
				if (bC)
				{
					const FVector N = FVector(Hc.ImpactNormal.X, Hc.ImpactNormal.Y, 0.f).GetSafeNormal();
					FVector T(-N.Y, N.X, 0.f);
					const float Along = FVector::DotProduct(T, W2w);
					if (FMath::Abs(Along) >= 0.25f)
					{
						if (Along < 0.f) { T = -T; }                       // 進みたい向きに近い側へ沿う
					}
					else if (bA != bB)
					{
						// 正面から当たる = 脇の線が空いている側へ
						const FVector Free = bA ? Wb : Wa;
						if (FVector::DotProduct(T, Free) < 0.f) { T = -T; }
					}
					else
					{
						if (bAvoidFlip) { T = -T; }
						bAvoidFlip = !bAvoidFlip;
					}
					const float K = 1.f - FMath::Clamp(Hc.Distance / FMath::Max(L, 1.f), 0.f, 1.f);   // 0 = 遠い / 1 = 目の前
					Steer = T + N * (0.25f + 0.9f * K) + W2w * 0.15f;
				}
				else
				{
					// 脇だけが近い = その面から離れる向きを足す（通り抜けられる門の柱の間は真ん中へ寄る）
					if (bA) { Steer += FVector(Ha.ImpactNormal.X, Ha.ImpactNormal.Y, 0.f).GetSafeNormal() * (0.9f * (1.f - FMath::Clamp(Ha.Distance / FMath::Max(LS, 1.f), 0.f, 1.f))); }
					if (bB) { Steer += FVector(Hb.ImpactNormal.X, Hb.ImpactNormal.Y, 0.f).GetSafeNormal() * (0.9f * (1.f - FMath::Clamp(Hb.Distance / FMath::Max(LS, 1.f), 0.f, 1.f))); }
				}
				if (!Steer.IsNearlyZero())
				{
					WhiskVec = Steer.GetSafeNormal();
					WhiskHold = 0.25f;
					++WhiskN;
					return WhiskVec;
				}
			}
		}
	}
	if (AvoidT > 0.f)
	{
		AvoidT -= Dt;
		return AvoidVec;
	}
	UXGearMovementComponent* MC = P->GetXGearMovement();
	if (!MC || MC->BlockedSec < GXGearBotAvoidPressSec)
	{
		return Want;
	}
	const FVector N = FVector(MC->BlockNormal.X, MC->BlockNormal.Y, 0.f).GetSafeNormal();
	if (N.IsNearlyZero())
	{
		return Want;
	}
	FVector T(-N.Y, N.X, 0.f);
	const FVector W2 = FVector(Want.X, Want.Y, 0.f).GetSafeNormal();
	const float Along = FVector::DotProduct(T, W2);
	if (FMath::Abs(Along) < 0.2f)
	{
		// 目標が面の真向こう = 沿う向きが決まらない → 避けるたびに左右を入れ替える
		if (bAvoidFlip) { T = -T; }
		bAvoidFlip = !bAvoidFlip;
	}
	else if (Along < 0.f)
	{
		T = -T;
	}
	AvoidVec = (T * 0.8f + N * 0.6f).GetSafeNormal();
	AvoidT = GXGearBotAvoidHoldSec;
	++AvoidN;
	AvoidPressSec += MC->BlockedSec;
	MC->BlockedSec = 0.f;
	return AvoidVec;
}

// 操舵フィルタ: 要求方位 Want へ**スプリング+減衰の角速度**で回頭（レート上限つき）。
// 物理は不変 — SetBotDrive へ渡す**入力方位**だけが滑らかになる。臨界未満の減衰 = 過操舵→揺り戻し。
FVector UXGearBotBrain::HumanizeDir(AXGearPawn* P, const FVector& Want, float Dt)
{
	if (Want.IsNearlyZero())
	{
		return Want;
	}
	const float WantRad = FMath::Atan2(Want.Y, Want.X);
	// 計測（生の要求方位の角速度 = 旧来がそのまま出していた分布）
	if (bHumInit && Dt > 1e-4f)
	{
		const float RawW = FMath::Abs(FMath::FindDeltaAngleRadians(HumRawPrevRad, WantRad)) / Dt;
		++HumRawN;
		if (FMath::RadiansToDegrees(RawW) > 300.f) { ++HumRawSpikeN; }
	}
	HumRawPrevRad = WantRad;
	// 🔴 C-2P: 押し付けられ続けたら避ける向きへ（生の要求方位の計測はそのまま = 上で済んでいる）
	const FVector WantA = AvoidDir(P, Want, Dt);
	DbgWant = Want; DbgWantA = WantA;
	if (!GXGearBotHuman)
	{
		return WantA;   // 対照群 = 即時反応
	}
	const float WantARad = FMath::Atan2(WantA.Y, WantA.X);
	if (!bHumInit)
	{
		bHumInit = true;
		HumHeadingRad = WantARad;
		HumTurnVel = 0.f;
		return WantA;
	}
	// 個性: 速度型は機敏・射撃型は重い（型が動きにも出る = docs/49 §5-3）
	const float AxisK = 1.f + 0.06f * (P->ProfileSpeedAxis() - P->ProfileShotAxis());
	const float RateMax = FMath::DegreesToRadians(V49::BotTurnRateDeg) * AxisK;
	const float Err = FMath::FindDeltaAngleRadians(HumHeadingRad, WantARad);
	HumTurnVel += (V49::BotTurnK * Err - V49::BotTurnDampK * HumTurnVel) * Dt;
	HumTurnVel = FMath::Clamp(HumTurnVel, -RateMax, RateMax);
	HumHeadingRad = FMath::UnwindRadians(HumHeadingRad + HumTurnVel * Dt);
	// 計測（フィルタ後の実効角速度 = after 分布）
	if (Dt > 1e-4f)
	{
		const float OutDeg = FMath::RadiansToDegrees(FMath::Abs(HumTurnVel));
		++HumOutN;
		HumOutAbsSum += OutDeg;
		if (OutDeg > 300.f) { ++HumOutSpikeN; }
	}
	return FVector(FMath::Cos(HumHeadingRad), FMath::Sin(HumHeadingRad), 0.f);
}

// 照準偏差: 完全照準に小さな円錐ノイズ（命中率の CFG）— 人間のミス（docs/49 §5-4）
FVector UXGearBotBrain::JitterAim(const FVector& Aim)
{
	if (!GXGearBotHuman)
	{
		return Aim;
	}
	const float JR = FMath::DegreesToRadians(V49::BotAimJitterDeg);
	const float A = Rand.FRandRange(0.f, 2.f * PI);
	const float M = JR * FMath::Sqrt(Rand.FRand());
	const FVector Axis1 = FVector::CrossProduct(Aim, FVector::UpVector).GetSafeNormal();
	const FVector Axis2 = FVector::CrossProduct(Aim, Axis1);
	return (Aim + (Axis1 * FMath::Cos(A) + Axis2 * FMath::Sin(A)) * FMath::Tan(M)).GetSafeNormal();
}

// =====================================================================================
// 🔴 v62-10 C-16 観測: [BOT-HUNT] テレメトリ（docs/59 C-16 / 本版は**同定まで**）
//   設計の 3 点（docs/56 の 4 問に先に答える）:
//     ① 他の駆動源は？ … 「狩っている」の材料は BotBrain が撃った網 / 自分のドローン /
//        NotifyMobKill の刻印の 3 つだけ。AutoPilot・リグ・プレイヤー入力は混ざらない。
//     ② 在る vs 効く・見える？ … 枝を「入った」で数えず、**その枝が目標を実際に動かしたか**
//        （ItemSeek と ItemSeekBlind / Collect* と CollectNone）で分けて数える。
//     ③ 合算していないか？ … 枝ごとに秒を持つ。狩り/非狩りも別勘定（合算 ✅ を作らない）。
//     ④ 0 件のときは？ … 「狩っていない」は 0 件ではなく**秒数**で出る（在庫 = docs/56 §1b）。
//   陰性対照 = xgear.BotHuntLog 0 で完全に黙る（計器が被写体を動かしていないことの確認に使う）。
// =====================================================================================
static int32 GXGearBotHuntLog = 1;
static FAutoConsoleVariableRef CVarXGearBotHuntLog(
	TEXT("xgear.BotHuntLog"), GXGearBotHuntLog,
	TEXT("v62-10 C-16: 1=[BOT-HUNT] 毎秒テレメトリ（既定）/ 0=沈黙（陰性対照）"),
	ECVF_Default);

// 🔴 v62-11: C-16 / C-19 / C-20 の根治（Ric 裁定 3 件）の一括ノブ。
//   0 = v62-10 の挙動に**完全に戻る** = 陰性対照。これで「直った」を A/B で見せる。
// 🔴 v148 §1: 機会ネットの門を 1 つずつ数える
static int32 GXGearNetGateLog = 0;
static FAutoConsoleVariableRef CVarXGearNetGateLog(
	TEXT("xgear.NetGateLog"), GXGearNetGateLog,
	TEXT("v148 §1: 機会ネットの入口条件を 10s ごとに名指しで出す"), ECVF_Cheat);

static int32 GXGearBotFix11 = 1;
static FAutoConsoleVariableRef CVarXGearBotFix11(
	TEXT("xgear.BotFix11"), GXGearBotFix11,
	TEXT("v62-11: 1=C-16/19/20 の根治を有効（既定）/ 0=v62-10 の挙動（取り込みで HUNT 固定・"
	     "アイテム枝が空振りでも入る・事件吸引が到達後も続く）= 陰性対照"),
	ECVF_Default);

// 「狩っている」の定義（観測の単一真実源 — レポートもこの定義で読む）:
//   ① その秒の目標決定が PE を指した（CollectPe）
//   ② 直近 BotHuntNetWindowSec 以内に PE へ網を撃った
//   ③ 自分の捕獲ドローン（浮上中の獲物）が生きている
//   いずれでもない秒を「狩っていない」として**連続秒で**積む（イベント計数にしない）。
static constexpr float BotHuntNetWindowSec = 3.0f;

// 🔴 集計は**静的な帳簿を持たない**。各 brain が自分の実測をそのまま渡し、GameMode が
//   走査して足す（版をまたいで値が残る / リセット忘れで嘘をつく、の両方を構造で断つ）。
void UXGearBotBrain::AppendHuntTotals(double& OutHuntSec, double& OutNoHuntSec,
                                      double* OutSrcSec, float& OutMaxStreak) const
{
	OutHuntSec += DbgHuntSecTotal;
	OutNoHuntSec += DbgNoHuntSecTotal;
	for (int32 i = 0; i < int32(EGoalSrc::Max); ++i) { OutSrcSec[i] += DbgSrcSec[i]; }
	OutMaxStreak = FMath::Max(OutMaxStreak, DbgNoHuntMaxSec);
}

// 🔴 v129 §3: 無狩り区間の長さを全部返す（最大値以外の統計を採るため）。
//   開いたままの区間も含める（総括の時点で継続中のものを落とすと、
//   **いちばん長い区間が消える**ことがある = 片側しか数えない検査）。
void UXGearBotBrain::AppendNoHuntRuns(TArray<float>& Out) const
{
	Out.Append(DbgNoHuntRuns);
	if (DbgNoHuntSec > 0.f) { Out.Add(DbgNoHuntSec); }
}

const TCHAR* UXGearBotBrain::GoalSrcName(EGoalSrc S)
{
	switch (S)
	{
	case EGoalSrc::None:          return TEXT("NONE");
	case EGoalSrc::MarkSeek:      return TEXT("MARK_SEEK");
	case EGoalSrc::MarkFlee:      return TEXT("MARK_FLEE");
	case EGoalSrc::Flare:         return TEXT("FLARE");
	case EGoalSrc::Para:          return TEXT("PARA");
	case EGoalSrc::Event:         return TEXT("EVENT");
	case EGoalSrc::Hunt:          return TEXT("HUNT");
	case EGoalSrc::ItemSeek:      return TEXT("ITEMSEEK");
	case EGoalSrc::ItemSeekBlind: return TEXT("ITEMSEEK_空振り");
	case EGoalSrc::RelicSeek:     return TEXT("RELICSEEK");
	case EGoalSrc::GoalCache:     return TEXT("CACHE");
	case EGoalSrc::CollectPe:     return TEXT("COLLECT_PE");
	case EGoalSrc::CollectPickup: return TEXT("COLLECT_拾得");
	case EGoalSrc::CollectOrb:    return TEXT("COLLECT_粒");
	case EGoalSrc::CollectKing:   return TEXT("COLLECT_王");
	case EGoalSrc::CollectNone:   return TEXT("COLLECT_候補0");
	default:                      return TEXT("?");
	}
}

void UXGearBotBrain::NoteNetAtPe()
{
	if (GetWorld()) { DbgNetAtPeT = GetWorld()->GetTimeSeconds(); }
}

bool XGearBotFix11() { return GXGearBotFix11 != 0; }

void UXGearBotBrain::TickHuntTelemetry(AXGearPawn* P, float Dt)
{
	XGEAR_GT_SCOPE("BotBrain.TickHuntTelemetry");
	UWorld* W = GetWorld();
	if (!W) { return; }
	const double Now = W->GetTimeSeconds();
	// 🔴 時間軸は **SessionTime（試合時計）** で出す。Shell 1 経路では world 時刻が
	//   シェル分（約 60s）先行しており、[ECON] は SessionTime で出ている —
	//   別の時計で出した行を並べると「t≈170s に何が起きたか」を取り違える
	//   （v62-3 で実際に Shell 0/1 の時計の起点違いを踏んでいる）。両方を出す。
	AXGearF1GameMode* TGM = AXGearF1GameMode::Get(W);
	const float SesT = TGM ? TGM->SessionTime() : -1.f;

	// 🔴 計器の欠陥を 1 件、自分で見つけて塞いだ（v62-10 初回ランで実測）:
	//   Shell 1 経路では **MATCH 開始の約 26s 前から bot が Tick している**（TITLE/LOBBY 中）。
	//   そこを数えると「無狩り連続 97s」が t=71s の時点で出る = 試合時計より長い在庫という
	//   ありえない値になり、しかも**それらしく見える**（docs/56 の「出来すぎ値をまず疑う」の逆側）。
	//   → 試合が始まる前は積まない・出さない。窓の外は測定対象ではない。
	if (SesT <= 0.f)
	{
		DbgPrevLoc = P->GetActorLocation();
		bDbgLocInit = true;
		DbgStatePrev = AgentState;
		DbgGoalSrcPrev = DbgGoalSrc;
		bDbgPreyScanRan = false;
		bDbgCollectRan = false;
		return;
	}

	// 移動距離（1s 窓 + 累積）。「止まっている」と「走り回っているが獲物へ行かない」を分ける。
	const FVector Loc = P->GetActorLocation();
	if (bDbgLocInit)
	{
		const float Step = FVector::Dist2D(Loc, DbgPrevLoc) / M2CM;
		DbgMovedWinM += Step;
		DbgMovedTotalM += Step;
	}
	DbgPrevLoc = Loc;
	bDbgLocInit = true;

	// 「狩っている」の判定（上の定義そのまま）
	const bool bDroneLive = (P->FindMyLiveDrone() != nullptr);
	const bool bNetRecent = (Now - DbgNetAtPeT) <= BotHuntNetWindowSec;
	bDbgHuntingNow = (DbgGoalSrc == EGoalSrc::CollectPe) || bNetRecent || bDroneLive;
	if (bDbgHuntingNow)
	{
		DbgHuntSecTotal += Dt;
		// 🔴 v129: 無狩りが**閉じた**瞬間にその長さを控える（開いたままの分は末尾で足す）
		if (DbgNoHuntSec > 0.f) { DbgNoHuntRuns.Add(DbgNoHuntSec); }
		DbgNoHuntSec = 0.f;
	}
	else
	{
		DbgNoHuntSecTotal += Dt;
		DbgNoHuntSec += Dt;
		DbgNoHuntMaxSec = FMath::Max(DbgNoHuntMaxSec, DbgNoHuntSec);
	}
	DbgSrcSec[int32(DbgGoalSrc)] += Dt;

	// 状態遷移（AgentState と**枝**の両方。C-16 で効くのは枝の遷移である）
	if (GXGearBotHuntLog && (DbgStatePrev != AgentState || DbgGoalSrcPrev != DbgGoalSrc))
	{
		auto StName = [](int32 V) -> const TCHAR*
		{
			switch (V) { case 0: return TEXT("COLLECT"); case 1: return TEXT("HUNT");
			             case 2: return TEXT("FLEE"); }
			return TEXT("?");
		};
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOT-HUNT] 遷移 t=%.1f %s(%s) 状態 %s→%s ｜ 枝 %s→%s ｜ 目標 %s ｜ 相手 %s/%.0fm"),
		       SesT, *P->GetName(), ArchetypeName(),
		       StName(DbgStatePrev), StName(AgentState),
		       GoalSrcName(DbgGoalSrcPrev), GoalSrcName(DbgGoalSrc),
		       DbgTarget.IsEmpty() ? TEXT("-") : *DbgTarget,
		       DbgRival.IsEmpty() ? TEXT("-") : *DbgRival, DbgRivalD);
		DbgStatePrev = AgentState;
		DbgGoalSrcPrev = DbgGoalSrc;
	}

	// ---- 毎秒の 1 行 ----
	DbgHuntLogT -= Dt;
	if (DbgHuntLogT > 0.f) { return; }
	DbgHuntLogT += 1.f;
	if (DbgHuntLogT < 0.f) { DbgHuntLogT = 1.f; }   // 大きなヒッチで貯めない

	// 🔴 独立の PE 走査（**門を書き写さない**）: 生きている PE の最寄り距離だけを素で測る。
	//   上の DbgRej* は「実選定コードが弾いた理由」= 別の問い。両方を同じ行に並べて出す
	//   （片方だけだと「候補が無い」と「選定が走っていない」を取り違える）。
	float NearAliveM = -1.f; FString NearKey(TEXT("-")); int32 NAliveAll = 0, NLev = 0;
	for (TActorIterator<AXGearMob> Mi(W); Mi; ++Mi)
	{
		AXGearMob* M = *Mi;
		if (M->MobState == EMobState::Dead) { continue; }
		if (M->GameplaySpanM() > 10.f) { continue; }   // APEX は獲物ではない（級表の外）
		++NAliveAll;
		if (M->IsLevitating()) { ++NLev; }
		const float DM = FVector::Dist2D(M->GetActorLocation(), Loc) / M2CM;
		if (NearAliveM < 0.f || DM < NearAliveM) { NearAliveM = DM; NearKey = M->ModelKey; }
	}

	if (GXGearBotHuntLog)
	{
		const TCHAR* StN = (AgentState == 1) ? TEXT("HUNT")
		                 : (AgentState == 2) ? TEXT("FLEE") : TEXT("COLLECT");
		FString Sel;
		if (!bDbgCollectRan)
		{
			// 🔴 これ自体が所見: COLLECT（獲物選定を含む枝）がその秒に**一度も走っていない**
			Sel = TEXT("未実行(枝がCOLLECTへ到達せず)");
		}
		else if (!bDbgPreyScanRan)
		{
			// 設計どおり（逃走中は獲物を探さない）。構造欠陥と混ぜない。
			Sel = TEXT("除外(FLEE=設計どおり獲物を探さない)");
		}
		else
		{
			Sel = FString::Printf(TEXT("通過%d 最寄%.0fm 除外[死/帰還%d 浮上%d APEX%d 圏外%d]"),
			                      DbgPreyPass, DbgPreyBestDM, DbgRejDead, DbgRejLev,
			                      DbgRejApex, DbgRejFar);
		}
		const double LastPe = P->LastPeScoreT;
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOT-HUNT] t=%06.1f wt=%.1f %s(%s) 状態=%s 枝=%s 目標=%s ｜ 獲物選定=%s ｜ "
		            "PE生存=%d(浮上%d) 最寄PE=%.0fm(%s) ｜ 網CD=%.1f/%.1f ドローン=%d ｜ "
		            "最終PE得点=%s 移動=%.1fm/s 累積=%.0fm ｜ 狩=%d 無狩り連続=%.0fs スコア=%.0f evo%d"),
		       SesT, Now, *P->GetName(), ArchetypeName(), StN, GoalSrcName(DbgGoalSrc),
		       DbgTarget.IsEmpty() ? TEXT("-") : *DbgTarget, *Sel,
		       NAliveAll, NLev, NearAliveM, *NearKey,
		       P->NetCdT, BotNetCd, bDroneLive ? 1 : 0,
		       (LastPe < 0.0) ? TEXT("なし") : *FString::Printf(TEXT("%.0fs前"), Now - LastPe),
		       DbgMovedWinM, DbgMovedTotalM,
		       bDbgHuntingNow ? 1 : 0, DbgNoHuntSec, P->Score, P->EvoStage);
	}
	DbgMovedWinM = 0.f;
	// 次の秒は「選定が走ったか」を改めて測る（前の秒の結果を引きずらない）
	bDbgPreyScanRan = false;
	bDbgCollectRan = false;
}

// 🔴 v62-10 C-16 観測: TickAgent は**観測の外殻**になった（判断は TickAgentInner が持つ）。
//   早期 return が 3 本あるので、外殻に分けないと「測っていない tick」が生まれる（docs/56 類型D）。
//   ここで挙動は一切変えていない — Inner は v62-9 の TickAgent と同一の制御フローである。
void UXGearBotBrain::TickAgent(AXGearPawn* P, float Dt)
{
	XGEAR_GT_SCOPE("BotBrain.TickAgent");
	DbgGoalSrc = EGoalSrc::None;
	DbgTarget.Reset();
	DbgRival.Reset();
	DbgRivalD = -1.f;
	TickAgentInner(P, Dt);
	TickHuntTelemetry(P, Dt);
}

void UXGearBotBrain::TickAgentInner(AXGearPawn* P, float Dt)
{
	XGEAR_GT_SCOPE("BotBrain.TickAgentInner");
	// docs/19 §7 + v14 好敵手化: COLLECT / HUNT / FLEE。性格は **archetype で決定論化**。
	const FVector MyLoc = P->GetActorLocation();

	// ---- 🔴 v57 §4（docs/57）: なすりつけの対称性。**片側だけでは成立しない** ----
	//   標的になった bot が寄らなければ「bot が刈られるだけの的」になり、
	//   非標的が逃げなければ「なすりつけ放題」になる。両方が居て初めて緊張が生まれる。
	{
		AXGearPawn* MarkedP = nullptr;
		for (TActorIterator<AXGearPawn> Mi(GetWorld()); Mi; ++Mi)
		{
			if (Mi->IsMarked() && !Mi->IsDying())
			{
				MarkedP = *Mi;
				break;
			}
		}
		if (MarkedP == P)
		{
			// 標的: **最寄りの機体へ向かい、なすりつけを試みる**（免疫中の相手は狙わない）
			AXGearPawn* Near = nullptr;
			float ND = 1e18f;
			for (TActorIterator<AXGearPawn> Ni(GetWorld()); Ni; ++Ni)
			{
				AXGearPawn* O = *Ni;
				if (O == P || O->IsDying() || O->bSessionFrozen || O->MarkImmuneSec > 0.f)
				{
					continue;
				}
				const float D = FVector::DistSquared2D(O->GetActorLocation(), MyLoc);
				if (D < ND)
				{
					ND = D;
					Near = O;
				}
			}
			if (Near && FMath::Sqrt(ND) <= V57::BotSeekRM * M2CM * 4.f)
			{
				if (!bMarkSeekLogged)
				{
					bMarkSeekLogged = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[MARK] bot %s（標的）→ %s へ寄る（なすりつけ狙い / %.0fm）"),
					       *P->GetName(), *Near->GetName(), FMath::Sqrt(ND) / M2CM);
				}
				FVector To = Near->GetActorLocation() - MyLoc;
				To.Z = 0.f;
				DbgGoalSrc = EGoalSrc::MarkSeek;
				DbgTarget = FString::Printf(TEXT("PAWN:%s@%.0fm"), *Near->GetName(),
				                            FMath::Sqrt(ND) / M2CM);
				P->SetBotDrive(HumanizeDir(P, To.GetSafeNormal(), Dt), false, false);
				return;
			}
		}
		else
		{
			bMarkSeekLogged = false;
			// 非標的: 距離を取る。🔴 **完全回避ではない**（docs/57 §4「型による」）—
			//   慎重（Caution）が低い攻性の型は狩りを続け、なすりつけを食らいうる。
			if (MarkedP && Caution >= 0.35f)
			{
				const float D = FVector::Dist2D(MarkedP->GetActorLocation(), MyLoc);
				if (D <= V57::BotFleeRM * M2CM)
				{
					FVector Away = MyLoc - MarkedP->GetActorLocation();
					Away.Z = 0.f;
					DbgGoalSrc = EGoalSrc::MarkFlee;
					DbgTarget = FString::Printf(TEXT("AWAY:%s@%.0fm"), *MarkedP->GetName(), D);
					P->SetBotDrive(HumanizeDir(P, Away.GetSafeNormal(), Dt), false, false);
					return;
				}
			}
		}
	}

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
	// 🔴 v49 §5-2: 判断の慣性 — 相手ロック 0.5〜1.5s（攻性=執着 / 慎重=気移りで変調）。
	//   ロック中の乗り換えは **20% 以上良い**（近い）時だけ = ピクピク切り替わらない
	if (GXGearBotHuman)
	{
		const float NowS = GetWorld()->GetTimeSeconds();
		AXGearPawn* Locked = HumRival.Get();
		if (Locked && Locked != Rival && Locked != P && NowS < HumRivalUntil
		    && !Locked->IsDying() && !Locked->IsImmune())
		{
			const float DL = FVector::Dist2D(Locked->GetActorLocation(), MyLoc) / M2CM;
			if (RivalD > DL * V49::BotSwitchMargin)
			{
				Rival = Locked;
				RivalD = DL;
			}
		}
		if (Rival != Locked)
		{
			HumRival = Rival;
			const float Pers = FMath::Clamp(0.5f + (Aggression - Caution) * 0.5f, 0.f, 1.f);
			HumRivalUntil = NowS + FMath::Lerp(V49::BotLockMinSec, V49::BotLockMaxSec, Pers);
			++HumSwitchN;
		}
	}

	// 観測（v62-10 C-16）: ロック解決後の「実際の相手」を控える。判断には使わない。
	DbgRival = Rival ? Rival->GetName() : FString(TEXT("-"));
	DbgRivalD = Rival ? RivalD : -1.f;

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
		//
		// 🔴🔴 v62-11 [Q]1（Ric 裁定 = (a)・C-16 の根治）:
		//    v62-10 まで**ここで `AgentState = 1`（HUNT 固定）**にしていた。その結果
		//    archetype も距離も HP も見ずに毎秒 HUNT へ倒れ、目標決定の枝は
		//    `AgentState == 1 && Rival` が COLLECT より上位なので、**獲物選定のコードが
		//    t=190s 以降 1 度も実行されなくなっていた**（実測 = 選定実行率 0.0% / 5 ラン一致）。
		//    v21 M-3 の設計意図は「**逃げ回っていたものが逃げなくなる**」であって
		//    「狩りをやめる」ではない。→ **取り込みを効かせる先は FLEE の門だけ**にする。
		//    ・取り込み中は FLEE へ遷移しない（= 意図どおり「逃げなくなる」）
		//    ・HUNT / COLLECT の判定は**通常どおり**回る（= 狩りが戻る）
		//    これは新しい設計判断を足していない — 実装を設計意図に一致させただけである。
		const bool bThrallNoFlee = XGearIsThrallActive();
		if (!XGearBotFix11() && bThrallNoFlee)
		{
			AgentState = 1;   // v62-10 の挙動（陰性対照 = xgear.BotFix11 0）
		}
		else if (!bThrallNoFlee && (P->HPn() < FleeHpn || P->IsVulnerable()))
		{
			AgentState = 2;   // FLEE（🔴 取り込み中はこの枝に入らない = FLEE を捨てる）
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
	const bool bEvtLive = (F1GM && F1GM->GetAttract(EvtLoc));
	// 🔴 v62-11 [Q]3（Ric 裁定 = (a)・C-20 の根治）: **到達（≤8m）したら吸引を打ち切る**。
	//   v62-10 まで吸引は「140m 以内 × 18s」だけが条件で、**着いた後も吸引が続いていた**ため、
	//   bot は事件位置に着いてそこで止まり、その間 COLLECT が走らなかった（占有 15〜29%）。
	//   消化済みは**個体ごとに**持つ（吸引は GameMode 側の共有状態なので、そこには触らない）。
	if (!bEvtLive)
	{
		bEvtDone = false;   // 事件が終わった → 次の事件には改めて反応する
	}
	else if (XGearBotFix11())
	{
		const float EvtDM = FVector::Dist2D(EvtLoc, MyLoc) / M2CM;
		// 吸引点が大きく動いた = **別の事件**が立った → 消化済みを解除
		if (bEvtDone && FVector::Dist2D(EvtDoneLoc, EvtLoc) / M2CM > V62B::EvtNewRM)
		{
			bEvtDone = false;
		}
		if (!bEvtDone && EvtDM <= V62B::EvtArriveRM)
		{
			bEvtDone = true;
			EvtDoneLoc = EvtLoc;
			if (!bEvtDoneLogged)
			{
				bEvtDoneLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[EVENT] agent %s(%s) が事件へ到達（%.1fm ≤ %.0fm）→ 吸引を打ち切り"
				            "狩りへ戻る（v62-11 [Q]3）"),
				       *P->GetName(), ArchetypeName(), EvtDM, V62B::EvtArriveRM);
			}
		}
	}
	const bool bAttract = bEvtLive && !bEvtDone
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
	// ---- 🔴 v77 / docs/63 §3.2: bot も**同じ経済**でツリーを使う ----
	//   在庫（pt）がある限り撃てる。bot は「使える最上位」を選ぶ素直な方針にする。
	//   🔴 温存しきらないのが設計の狙い（§4 = カウンター誘発）なので、
	//     溜まったら使う bot が居ることで、人間側にも使う動機が生まれる。
	if (AgentState != 2 && BotKsCd <= 0.f)
	{
		int32 Best = -1;
		for (int32 i = V77::TierN - 1; i >= 0; --i)
		{
			if (P->KsPtCur >= P->KsTierCostEff(i)) { Best = i; break; }
		}
		if (Best >= 0)
		{
			P->KsTierSel = Best;
			if (P->TryFireTier(Best, TEXT("bot")))
			{
				BotKsCd = V77::BotKsCdSec;
			}
		}
	}
	BotKsCd -= Dt;

	// ---- 🔴 v73 / docs/62 §3: **冠の欠片**も同じく共有標的として撃つ ----
	//   🔴 §3 の要求「**撃てるのは Ric だけ**になっていないこと」= bot が自力で剥がせること。
	if (AgentState != 2 && BotShootCd <= 0.f && P->RPMn > 0.55f)
	{
		for (TActorIterator<AXGearCrownbearer> Cb(GetWorld()); Cb; ++Cb)
		{
			FVector ShW;
			if (Cb->NearestShardLoc(MyLoc, ShW)
			    && FVector::Dist(ShW, MyLoc) / M2CM < V62K::KingOrbShootRM)
			{
				const FVector Aim = (ShW - (MyLoc + FVector(0.f, 0.f, 60.f))).GetSafeNormal();
				Cb->NoteShotAttempt();   // 🔴 v75 §2: 試行を数える（命中率の分母）
				if (P->TryFireShot(TEXT("v73 冠の欠片"), &Aim))
				{
					BotShootCd = V43::BotShootCdSec * 2.f / float(FMath::Max(1, P->ProfileShotAxis()));
					UE_LOG(LogTemp, Warning,
					       TEXT("[CROWN] agent %s が冠の欠片を狙撃（%.0fm）"
					            "— 🔴 bot も剥がせる（撃てるのが人間だけになっていない）"),
					       *P->GetName(), FVector::Dist(ShW, MyLoc) / M2CM);
				}
				else { BotShootCd = 0.6f; }
			}
			break;
		}
	}
	// ---- 🔴 v62 §4: ボス戦中は**宝珠（共有標的）**を最優先で撃つ（撃つ→割る→落ちる→獲る）----
	if (AgentState != 2 && BotShootCd <= 0.f && P->RPMn > 0.55f)
	{
		for (TActorIterator<AXGearKing> Ki(GetWorld()); Ki; ++Ki)
		{
			if (!Ki->IsBossActive()) { continue; }
			FVector OrbW;
			if (Ki->NearestOrbLoc(MyLoc, OrbW)
			    && FVector::Dist(OrbW, MyLoc) / M2CM < V62K::KingOrbShootRM)
			{
				// 宝珠は狙って撃つ標的 = ジッタなしで精密に狙う（動く的への命中率を確保）
				const FVector Aim = (OrbW - (MyLoc + FVector(0.f, 0.f, 60.f))).GetSafeNormal();
				if (P->TryFireShot(TEXT("v62 宝珠"), &Aim))
				{
					BotShootCd = V43::BotShootCdSec * 2.f / float(FMath::Max(1, P->ProfileShotAxis()));
					static bool bOrbShotLogged = false;
					if (!bOrbShotLogged)
					{
						bOrbShotLogged = true;
						UE_LOG(LogTemp, Warning,
						       TEXT("[KING] agent %s が宝珠を狙撃（%.0fm）— ボス戦の共有標的（撃つ→割る→獲る）"),
						       *P->GetName(), FVector::Dist(OrbW, MyLoc) / M2CM);
					}
				}
				else
				{
					BotShootCd = 0.6f;
				}
			}
			break;
		}
	}
	// ---- 🔴 v62-12 §4: 空中の加速/ネットアイテムを**撃ち落とす**（AI 対称性 = docs/43 §5）----
	//   🔴 これが無いと「空中に的を置いた」だけで**誰も撃たない** = 機構が 0 回で終わる
	//     （v62-8 で踏んだ「使う機構だけ足しても弾が無ければ 0 回」と同型）。
	//   落とした後の取得は既存の接触経路に乗る（別の駆動源を作らない）。
	if (AgentState != 2 && BotShootCd <= 0.f && P->RPMn > 0.55f)
	{
		AXGearItemPickup* TgtI = nullptr;
		float BestID = V62B::ItemSeekRM;
		for (TActorIterator<AXGearItemPickup> Ii(GetWorld()); Ii; ++Ii)
		{
			if (!Ii->IsAirborne()) { continue; }
			const float D = FVector::Dist(Ii->AirHitCenter(), MyLoc) / M2CM;
			if (D < BestID) { BestID = D; TgtI = *Ii; }
		}
		if (TgtI)
		{
			const FVector Aim = JitterAim((TgtI->AirHitCenter()
				- (MyLoc + FVector(0.f, 0.f, 60.f))).GetSafeNormal());
			if (P->TryFireShot(TEXT("v62-12 空中アイテム"), &Aim))
			{
				BotShootCd = V43::BotShootCdSec * 2.0f
					/ float(FMath::Max(1, P->ProfileShotAxis()));
				if (!bAirItemShotLogged)
				{
					bAirItemShotLogged = true;
					UE_LOG(LogTemp, Warning,
					       TEXT("[BOT-ITEM] agent %s(%s) が空中アイテムを狙撃（%.0fm）"
					            "— 撃って落として拾う導線に bot も乗る"),
					       *P->GetName(), ArchetypeName(), BestID);
				}
			}
			else
			{
				BotShootCd = 0.7f;
			}
		}
	}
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
			const FVector Aim = JitterAim((TgtD->GetBalloonLoc() - (MyLoc + FVector(0.f, 0.f, 60.f)))
				.GetSafeNormal());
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
	// 🔴 v148 §1: **入口条件を 1 つずつ数える**（容疑を潰す形にしない）。
	//   王の刻に ④ネット発射 が 0% になる掛け金を名指しするため、
	//   「どの条件で落ちたか」を全部カウントする。
	GateLogT -= Dt;
	if (GXGearNetGateLog && GateLogT <= 0.f)
	{
		GateLogT = 10.f;   // 10s ごと
		const AXGearF1GameMode* GmT = AXGearF1GameMode::Get(GetWorld());
		const float SesTg = GmT ? GmT->SessionTime() : -1.f;
		int32 nDead=0,nRet=0,nLev=0,nBig=0,nFar=0,nOk=0;
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			if (Mi->MobState == EMobState::Dead) { ++nDead; continue; }
			if (Mi->MobState == EMobState::Return) { ++nRet; continue; }
			if (Mi->IsLevitating()) { ++nLev; continue; }
			if (Mi->GameplaySpanM() > 10.f) { ++nBig; continue; }
			if (FVector::Dist2D(Mi->GetActorLocation(), MyLoc) / M2CM >= V43::BotNetRM) { ++nFar; continue; }
			++nOk;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[NETGATE] t=%06.1f %s 状態=%d ｜ 門: AgentState!=2 %s / NetCdT %.2f %s / "
		            "BotNetCd %.2f %s ｜ 候補: 合格 %d ｜ 除外[死%d 帰還%d 浮上%d 巨大%d 圏外%d]"),
		       SesTg, *P->GetName(), AgentState,
		       (AgentState != 2) ? TEXT("OK") : TEXT("🔴NG"),
		       P->NetCdT, (P->NetCdT <= 0.f) ? TEXT("OK") : TEXT("🔴NG"),
		       BotNetCd, (BotNetCd <= 0.f) ? TEXT("OK") : TEXT("🔴NG"),
		       nOk, nDead, nRet, nLev, nBig, nFar);
	}
	// ══════════ 🔴 v158 §3: **事象駆動の門**（4 版繰り延べた ④ の名指し）══════════
	//   これまでは 10 秒ごとの定点観測だったので、**近づいたその瞬間**を撮れていなかった。
	//   🔴 ここで (a) 候補一覧 と (b) 22m 以内の一覧 を**同じ瞬間に**作って突き合わせる。
	//      v148「候補 0 が 140 回」と v157「48/48 が射程内」は**既に矛盾している**ので、
	//      二つが**別の集合を見ている**のかどうかを、個体名で確かめる。
	//   🔴 名指しだけ。直さない。
	if (GXGearNetGateLog)
	{
		TArray<AXGearMob*> Near;      // (b) 22m 以内に居る個体
		TArray<AXGearMob*> Cand;      // (a) 門の条件を全部通った個体
		for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
		{
			AXGearMob* M2 = *Mi;
			if (!M2) { continue; }
			const float DM = FVector::Dist2D(M2->GetActorLocation(), MyLoc) / M2CM;
			if (DM < V43::BotNetRM) { Near.Add(M2); }
			if (M2->MobState == EMobState::Dead || M2->MobState == EMobState::Return
			    || M2->IsLevitating() || M2->GameplaySpanM() > 10.f) { continue; }
			if (DM < V43::BotNetRM) { Cand.Add(M2); }
		}
		// 🔴 「新しく 22m 以内に入った」瞬間だけ撮る（毎フレーム出さない）
		for (AXGearMob* M2 : Near)
		{
			if (GateSeen.Contains(M2)) { continue; }
			GateSeen.Add(M2);
			const AXGearF1GameMode* Gm3 = AXGearF1GameMode::Get(GetWorld());
			const float SesT3 = Gm3 ? Gm3->SessionTime() : -1.f;
			const bool bInCand = Cand.Contains(M2);
			const float DM = FVector::Dist2D(M2->GetActorLocation(), MyLoc) / M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NETGATE-EV] t=%06.1f %s ← **%s** が %.1fm に入った ｜ "
			            "候補一覧に居るか=**%s** ｜ 門: 状態!=FLEE %s / NetCdT %.2f %s / "
			            "BotNetCd %.2f %s ｜ 22m内 %d 体 / 候補 %d 体"),
			       SesT3, *P->GetName(), *M2->ModelKey, DM,
			       bInCand ? TEXT("はい") : TEXT("🔴 いいえ"),
			       (AgentState != 2) ? TEXT("OK") : TEXT("🔴NG"),
			       P->NetCdT, (P->NetCdT <= 0.f) ? TEXT("OK") : TEXT("🔴NG"),
			       BotNetCd, (BotNetCd <= 0.f) ? TEXT("OK") : TEXT("🔴NG"),
			       Near.Num(), Cand.Num());
		}
	}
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
		if (GXGearNetGateLog && !NetTgt)
		{
			// 🔴 v158 §3: **呼ばれたが対象が選ばれなかった**（三分の 2 つ目）
			NetNoTgtN++;
			if ((NetNoTgtN % 60) == 1)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[NETFIRE] 🔴 **対象が選ばれなかった** %s（門は通った / 累計 %d 回）"),
				       *P->GetName(), NetNoTgtN);
			}
		}
		if (NetTgt)
		{
			const FVector Aim = JitterAim((NetTgt->GetActorLocation() - MyLoc).GetSafeNormal2D());
			// 🔴 v158 §3: 三分の 3 つ目 = **成立（撃った）**。対象を名指しで記録する。
			//   ここまで来れば「呼ばれた・門を通った・対象が選ばれた」。
			//   それでも漏斗の ④ が 0 なら、**撃った後**（飛翔〜展開）で落ちている。
			if (GXGearNetGateLog)
			{
				NetFiredN++;
				if ((NetFiredN % 10) == 1)
				{
					const AXGearF1GameMode* Gm4 = AXGearF1GameMode::Get(GetWorld());
					UE_LOG(LogTemp, Warning,
					       TEXT("[NETFIRE] ✅ **撃った** t=%06.1f %s → **%s**（%.1fm / 累計 %d 発）"),
					       Gm4 ? Gm4->SessionTime() : -1.f, *P->GetName(),
					       *NetTgt->ModelKey, NetBestD, NetFiredN);
				}
			}
			// 🔴 v159 §1 環0「発射」+ 発射時の対象距離
			XGearNetFunnel::Ring(1, 0);
			XGearNetFunnel::FireDist(1, NetBestD);
			P->TryLaunchNet(TEXT("v43 agent 機会ネット"), &Aim);
			NoteNetAtPe();   // v62-10 観測: 「PE へ網を撃った」の刻印（判断には使わない）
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

	// 🔴 v62-8 §6（Ric 指示「ライバル機体の高度化 = 既存アイテムの bot 利用」）:
	//   保持アイテム（セムテックス / マッシュ）と近接ブレードを bot も使う。
	//   🔴 プレイヤーと**同じ関数**を通す（UseHeldSemtex / UseHeldMash / TryBlade）=
	//     bot 専用の複製を作らない（docs/56 類型A: 別の駆動源の混入を構造で封じる）。
	//   🔴 既定は意図的に弱い（Ric 実走で上げる前提）。攻撃性の低い型はほぼ使わない。
	// 🔴 v62-9 [Q]6（Ric 裁定 = 解禁）: **シールドポッド**は防御なので Rival の有無に依らず判断する。
	//   攻撃 3 種と同作法（プレイヤーと同一関数 `TryLaunchTurf` / 性格と間合いの門 / [BOT-ITEM] 帳簿）だが、
	//   門は**攻撃性ではなく慎重さ**で取る（臆病な型ほど自分の獲物を守る動機がある）。
	//   「撃たれている」ではなく「**撃たれうる**」で判断する = 1 発で剥がれるので事後では遅い。
	if (GXGearBotItems != 0)
	{
		BotPodCd = FMath::Max(0.f, BotPodCd - Dt);
		if (BotPodCd <= 0.f && Caution >= V62B::PodCautionMin)
		{
			float NearestM = 0.f;
			if (P->IsMyDroneThreatened(NearestM))
			{
				const int32 TurfBefore = P->TurfActive;
				P->TryLaunchTurf(TEXT("v62-9 bot 護衛"));
				BotPodCd = V62B::PodCdSec;
				if (P->TurfActive > TurfBefore)   // 実際に出た時だけ数える（拒否を成功にしない）
				{
					LogBotItem(P, TEXT("シールドポッド"), nullptr, NearestM);
				}
			}
			else
			{
				// 脅威なしでも再評価は間引く（毎 Tick 全 pawn を走査しない）
				BotPodCd = V62B::PodCdSec * 0.25f;
			}
		}
	}
	if (GXGearBotItems != 0 && Rival)
	{
		const float Skill = FMath::Clamp(
			(GXGearBotItemSkill >= 0.f) ? GXGearBotItemSkill : V62B::ItemSkill0, 0.f, 1.f);
		const float CdK = FMath::Lerp(1.6f, 0.7f, Skill);   // 技量が低いほど間隔が長い
		const float Aggr = Aggression;   // 型の攻撃性（AgentPersona 由来 = 臆病な型は使わない）
		BotItemCd = FMath::Max(0.f, BotItemCd - Dt);
		if (BotItemCd <= 0.f)
		{
			const FVector ToRival = (Rival->GetActorLocation() - MyLoc);
			const FVector Aim = JitterAim(ToRival.GetSafeNormal2D());
			// ① 近接ブレード（間合いが詰まった時だけ・攻撃型のみ）
			if (Aggr >= V62B::BladeAggroMin && RivalD <= V62B::BladeRangeM)
			{
				P->TryBlade(TEXT("v62-8 bot 近接"));
				BotItemCd = V62B::BladeCdSec * CdK;
				LogBotItem(P, TEXT("ブレード"), Rival, RivalD);
			}
			// ② マッシュ（妨害 = 押しのけ。射程の 8 割以内で撃つ = 外さない距離）
			else if (P->bMashHeld && Aggr >= V62B::MashAggroMin
			         && RivalD <= V48::MashRangeM * V62B::MashRangeK)
			{
				if (P->UseHeldMash(Aim, TEXT("v62-8 bot")))
				{
					BotItemCd = V62B::MashCdSec * CdK;
					LogBotItem(P, TEXT("マッシュ"), Rival, RivalD);
				}
			}
			// ③ セムテックス（放物線 = 投擲距離を相手との距離で決める。攻撃型のみ）
			else if (P->bSemtexHeld && Aggr >= V62B::SemtexAggroMin
			         && RivalD >= SMTX_ThrowMinM && RivalD <= SMTX_ThrowMaxM)
			{
				if (P->UseHeldSemtex(RivalD, Aim, TEXT("v62-8 bot")))
				{
					BotItemCd = V62B::SemtexCdSec * CdK;
					LogBotItem(P, TEXT("セムテックス"), Rival, RivalD);
				}
			}
		}
	}

	// 🔴 v62-11 [Q]2（Ric 裁定 = (a)・C-19 の根治）: 保持アイテムの枝は
	//   **アイテムが実在するときだけ**入る。
	//   v62-10 までは `else if (… && BotItems)` が「55m 以内にアイテムが無くても成立」し、
	//   `Want == nullptr` のとき目標が既定（前方 5m）のまま = **ただ直進していた**。
	//   枝は else-if の連鎖なので、そこで止まると COLLECT（獲物選定）に落ちない
	//   （占有 240〜489 bot-秒 = 11〜23%）。
	//   → **走査を枝の前へ出し、見つかったかどうかを枝の条件にする**（見つからなければ COLLECT へ）。
	//   走査は毎 tick やらずキャッシュする。ただし 🔴 **対象が消滅 / 圏外なら即座に再走査**する
	//   （そうしないと「拾われたアイテムを追い続ける」= 別の空振りを作る）。
	AActor* ItemWant = nullptr;
	float ItemWantD = 0.f;
	if (AgentState != 2 && !P->bSemtexHeld && !P->bMashHeld && GXGearBotItems != 0)
	{
		ItemScanT -= Dt;
		AActor* Cached = ItemWantCache.Get();
		// 🔴 走査は**間隔のみ**で回す（`|| !Cached` を条件に足さない）。足すと
		//   「近くにアイテムが無い」ときに毎 tick 全アクタ走査する = 最も多い状態が最も重くなる。
		//   代償 = 新しく湧いたアイテムに気づくまで最大 ItemScanSec の遅れ（取りこぼしではない）。
		if (ItemScanT <= 0.f)
		{
			ItemScanT = V62B::ItemScanSec;
			AActor* Found = nullptr;
			float BestD = V62B::ItemSeekRM;
			for (TActorIterator<AXGearItemPickup> Ii(GetWorld()); Ii; ++Ii)
			{
				if (Ii->Kind() != EXGearItemKind::Mash) { continue; }   // 保持枠のアイテムだけ
				const float D = FVector::Dist2D(Ii->GetActorLocation(), MyLoc) / M2CM;
				if (D < BestD) { BestD = D; Found = *Ii; }
			}
			for (TActorIterator<AXGearSemtexPickup> Si(GetWorld()); Si; ++Si)
			{
				const float D = FVector::Dist2D(Si->GetActorLocation(), MyLoc) / M2CM;
				if (D < BestD) { BestD = D; Found = *Si; }
			}
			ItemWantCache = Found;
			Cached = Found;
		}
		if (Cached)
		{
			const float D = FVector::Dist2D(Cached->GetActorLocation(), MyLoc) / M2CM;
			if (D <= V62B::ItemSeekRM)
			{
				ItemWant = Cached;
				ItemWantD = D;
			}
			else
			{
				ItemWantCache = nullptr;   // 圏外へ出た = 次の走査で拾い直す
			}
		}
	}

	// 目標決定
	// ══════ 🔴 v198 §1: RELIC の走査（枝の条件 = 実在するもの / 段 3 未満 / 逃げていない）══════
	//   終了条件（docs/43 §5a）: 取られる・消える・自分が段 3 になる・範囲外 → 次の tick で枝から出る。
	AXGearRelic* RelicWant = nullptr;
	float RelicWantD = 1e9f;
	if (GXGearRelicBotSeek != 0 && P->EvoStage < 3 && AgentState != 2)
	{
		for (TActorIterator<AXGearRelic> Ri(GetWorld()); Ri; ++Ri)
		{
			if (!Ri->IsTakeable()) { continue; }
			const float D = FVector::Dist2D(Ri->GetActorLocation(), MyLoc) / M2CM;
			if (D < RelicWantD && D <= GXGearRelicBotSeekRM) { RelicWantD = D; RelicWant = *Ri; }
		}
	}
	FVector Goal = MyLoc + P->GetActorForwardVector() * 500.f;
	bool bCharge = false;
	// v14 E-1 参加: **寄生を担いだら押し付けに行く**（横インタラクションに AI が入る）
	if (P->HasParasite() && Rival && RivalD < AGENT_ParaPushR && AgentState != 2)
	{
		Goal = Rival->GetActorLocation();
		DbgGoalSrc = EGoalSrc::Para;
		DbgTarget = FString::Printf(TEXT("PAWN:%s@%.0fm"), *Rival->GetName(), RivalD);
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
		DbgGoalSrc = EGoalSrc::Event;
		DbgTarget = FString::Printf(TEXT("EVENT:attract@%.0fm"),
		                            FVector::Dist2D(EvtLoc, MyLoc) / M2CM);
		bCharge = P->RPMn < 0.9f;   // 事件は速い者勝ち（交差点に遅れて着く者は残飯を拾う）
		if (!bEvtReactLogged)
		{
			bEvtReactLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[EVENT] agent %s(%s) が事件へ反応（%.0fm 先へ向かう）"),
			       *P->GetName(), ArchetypeName(), FVector::Dist2D(EvtLoc, MyLoc) / M2CM);
		}
	}
	else if (RelicWant)
	{
		// 🔴 v198 §1: RELIC = 即・段 3 なので HUNT より上・FLEE / 事件より下（逃げている時・事件の最中は寄り道しない）
		Goal = RelicWant->GetActorLocation();
		DbgGoalSrc = EGoalSrc::RelicSeek;
		DbgTarget = FString::Printf(TEXT("RELIC:#%d@%.0fm"), RelicWant->RelicId, RelicWantD);
		bCharge = P->RPMn < 0.9f;
		if (!bRelicSeekLogged)
		{
			bRelicSeekLogged = true;
			UE_LOG(LogTemp, Warning,
			       TEXT("[BOT-RELIC] agent %s(%s) が RELIC #%d へ向かう（%.0fm / 段 %d）— 取れば即・段 3"),
			       *P->GetName(), ArchetypeName(), RelicWant->RelicId, RelicWantD, P->EvoStage);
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
			DbgGoalSrc = EGoalSrc::Flare;
			DbgTarget = FString::Printf(TEXT("FLARE:%s@%.0fm"), *Fooled->GetName(), FooledD);
			P->SetBotDrive(HumanizeDir(P, ToF.GetSafeNormal(), Dt), bCharge || bSpin, bBrake);
			return;
		}
		bFlareFooledLogged = false;
		// HUNT: 側面 ±60° から接近。射程 3m で Spin Burst
		const FVector Away = (MyLoc - Rival->GetActorLocation()).GetSafeNormal2D();
		Goal = Rival->GetActorLocation()
			+ Away.RotateAngleAxis(AGENT_ApproachAngle, FVector::UpVector) * 150.f;
		DbgGoalSrc = EGoalSrc::Hunt;
		DbgTarget = FString::Printf(TEXT("PAWN:%s@%.0fm"), *Rival->GetName(), RivalD);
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
	// 🔴 v62-8 §6: **保持アイテムを拾いに行く**（これが無いと bot は永久に手ぶら）。
	//   実測（420s 無人ラン）: bot のアイテム使用はブレード 29 / マッシュ 0 / セムテックス 0。
	//   拾得判定そのものは全 AXGearPawn を見ており bot を弾いていない — 弾いていたのは
	//   **拾いに行く動機**が無かったこと。「使う機構」だけ足しても弾が無ければ 0 回で終わる
	//   （= docs/56 類型D「空振りの合格」を自分で作りかけた）。
	//   優先度は HUNT より下・FLEE より下（逃げている時に寄り道しない）。
	// 🔴 v62-11 [Q]2: 枝の条件が **`ItemWant`（実在するアイテム）**になった（走査は上で済ませた）。
	//   `xgear.BotFix11 0` のときだけ v62-10 の「空振りでも入る」条件に戻る（陰性対照）。
	else if (XGearBotFix11()
	             ? (ItemWant != nullptr)
	             : (AgentState != 2 && !P->bSemtexHeld && !P->bMashHeld && GXGearBotItems != 0))
	{
		// 🔴 v62-10 観測の名残: 是正後は ItemSeekBlind に入り得ない（枝の条件が実在を要求する）。
		//   枝名は残す = **BotFix11 0 で空振りが復活することを同じ計器で見せられる**
		//   （新旧を別の計器で測ると比較が成立しない）。
		DbgGoalSrc = ItemWant ? EGoalSrc::ItemSeek : EGoalSrc::ItemSeekBlind;
		DbgTarget = ItemWant ? FString::Printf(TEXT("ITEM:%s@%.0fm"), *ItemWant->GetName(), ItemWantD)
		                     : FString(TEXT("-:既定(前方5m)"));
		if (ItemWant)
		{
			Goal = ItemWant->GetActorLocation();
			if (!bItemSeekLogged)
			{
				bItemSeekLogged = true;
				UE_LOG(LogTemp, Warning,
				       TEXT("[BOT-ITEM] agent %s(%s) が保持アイテムを拾いに向かう（%s %.0fm）"),
				       *P->GetName(), ArchetypeName(), *ItemWant->GetClass()->GetName(), ItemWantD);
			}
		}
	}
	else if (GXGearBotHuman && HumGoalT > 0.f && !HumGoal.IsNearlyZero())
	{
		// v49 §5-2: 目標キャッシュ中 — 前回の獲物へ向かい続ける（獲物は動かない = 位置再利用で足る）
		HumGoalT -= Dt;
		Goal = HumGoal;
		// 🔴 継承（DbgCacheSrc のコメント参照）: この tick は「COLLECT が選んだ獲物へ
		//   向かい続けている」であって別の目的ではない。継承しないと狩りを過小に数える
		//   （選定は 0.6〜1.2s に 1 回しか走らないので、他の tick は全部ここに落ちる）。
		DbgGoalSrc = (DbgCacheSrc != EGoalSrc::None) ? DbgCacheSrc : EGoalSrc::GoalCache;
		DbgTarget = FString::Printf(TEXT("CACHE→%s:%.0fm(残%.1fs)"), GoalSrcName(DbgCacheSrc),
		                            FVector::Dist2D(HumGoal, MyLoc) / M2CM, HumGoalT);
		bCharge = (AgentState == 2 && P->RPMn < 0.6f);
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
		// 🔴 v62-10 観測: 獲物選定の**実コードが弾いた理由**をここで数える（テレメトリ側に
		//   門を書き写さない = 別駆動源を作らない / docs/56 類型A）。走らなかった秒は
		//   bDbgPreyScanRan=false のままになり、「選定が走っていない」こと自体が所見になる。
		// 🔴 「走らなかった」を 1 語にまとめない（v62-10 初回ランで実際に取り違えかけた）:
		//   ・枝がここへ到達しなかった  … 構造の問題（COLLECT 自体が実行されていない）
		//   ・到達したが FLEE で獲物ループを飛ばした … 設計どおり（逃走中は狩らない）
		//   同じ「未実行」で出すと、正常な逃走を構造欠陥に見せる（逆も同じく起きる）。
		bDbgCollectRan = true;
		bDbgPreyScanRan = (AgentState != 2);
		DbgPreyPass = 0;
		DbgRejDead = DbgRejLev = DbgRejApex = DbgRejFar = 0;
		DbgPreyBestDM = -1.f;
		if (AgentState != 2)
		{
			const int32 NetPt = P->ProfileNetAxis();
			for (TActorIterator<AXGearMob> Mi(GetWorld()); Mi; ++Mi)
			{
				AXGearMob* M = *Mi;
				if (M->MobState == EMobState::Dead || M->MobState == EMobState::Return)
				{
					++DbgRejDead;
					continue;
				}
				if (M->IsLevitating())
				{
					++DbgRejLev;
					continue;
				}
				const float Span = M->GameplaySpanM();
				if (Span > 10.f) { ++DbgRejApex; continue; }   // APEX は獲物ではない
				const float DM = FVector::Dist2D(M->GetActorLocation(), MyLoc) / M2CM;
				if (DM > V43::BotPreySeekRM) { ++DbgRejFar; continue; }
				++DbgPreyPass;
				if (DbgPreyBestDM < 0.f || DM < DbgPreyBestDM) { DbgPreyBestDM = DM; }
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
		// 観測: COLLECT 枝の中で**最終的に何が勝ったか**を追う（候補ゼロなら CollectNone のまま）
		EGoalSrc CollectSrc = EGoalSrc::CollectNone;
		FString CollectTgt(TEXT("-:既定(前方5m)"));
		if (PreyBest)
		{
			Best = PreyBestW;
			Goal = PreyBest->GetActorLocation();
			CollectSrc = EGoalSrc::CollectPe;
			CollectTgt = FString::Printf(TEXT("PE:%s(%.2fm級)@%.0fm"), *PreyBest->ModelKey,
			                             PreyBest->GameplaySpanM(),
			                             FVector::Dist2D(PreyBest->GetActorLocation(), MyLoc) / M2CM);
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
				CollectSrc = EGoalSrc::CollectPickup;
				CollectTgt = FString::Printf(TEXT("PICKUP:%s@%.0fm"), *It->GetName(),
				                             FVector::Dist2D(It->GetActorLocation(), MyLoc) / M2CM);
			}
		}
		for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
		{
			if (It->IsHidden() || !It->IsOrbActive())
			{
				continue;
			}
			const float DM = FVector::Dist2D(It->GetActorLocation(), MyLoc) / M2CM;
			// 🔴 v43 §5-3: 索敵 AGENT_OrbSeekR → BotOrbSeekRM。執行現場の粒へ bot も向かう
			// 🔴 v122（ディレクター裁定）: 90m は**人間の知覚と釣り合っていない**。
			//   人間が粒を認識できるのは**実ライトの届く 18m 前後 + 画面内**なのに、
			//   bot は 90m から真っ直ぐ向かう = 人間が見る前に掃除が終わる。
			//   🔴 案 D（claim を自機優先）は**採らない**（マルチで「誰を優先するか」が
			//   決められず、シングル専用の規則を経済の芯に入れることになる）。
			//   代わりに**索敵を狭めて特別扱いなしで釣り合わせる** = マルチでも機能する。
			if (DM > XGearBotOrbSeekRM())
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
				CollectSrc = EGoalSrc::CollectOrb;
				CollectTgt = FString::Printf(TEXT("ORB:%s@%.0fm"), *It->GetName(), DM);
			}
		}
		if (bBestIsOrb && !bOrbSeekLogged)
		{
			bOrbSeekLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[ORB] agent %s(%s) がオーブを狙う（%.0fm / greed %.2f）"),
			       *P->GetName(), ArchetypeName(), Best / M2CM * AGENT_GreedOrbMul, Greed);
		}
		// 🔴 v62 §4: ボス戦中、近い獲物（落ちた宝珠 = 金 XL）が無ければ王を囲みに行く（宝珠を射程へ）。
		if (Best > 1e17f && AgentState != 2)
		{
			for (TActorIterator<AXGearKing> Ki(GetWorld()); Ki; ++Ki)
			{
				if (!Ki->IsBossActive()) { continue; }
				const FVector Kc = Ki->BodyLoc();
				FVector Rad = FVector(MyLoc.X - Kc.X, MyLoc.Y - Kc.Y, 0.f).GetSafeNormal();
				if (Rad.IsNearlyZero()) { Rad = FVector(1.f, 0.f, 0.f); }
				Goal = FVector(Kc.X, Kc.Y, MyLoc.Z) + Rad * V62K::KingSeekRingM * M2CM;
				CollectSrc = EGoalSrc::CollectKing;
				CollectTgt = FString::Printf(TEXT("KING:囲み@%.0fm"),
				                             FVector::Dist2D(Goal, MyLoc) / M2CM);
				break;
			}
		}
		DbgGoalSrc = CollectSrc;
		DbgTarget = CollectTgt;
		DbgCacheSrc = CollectSrc;   // 次の CACHE tick が継承する「何を選んだか」
		bCharge = (AgentState == 2 && P->RPMn < 0.6f);   // FLEE 中は失速圏から抜ける
		// v49 §5-2: 決めた目標を 0.6〜1.2s 保持（ピクピク切替の禁止 + 走査の間引き）
		HumGoal = Goal;
		HumGoalT = Rand.FRandRange(V49::BotGoalMinSec, V49::BotGoalMaxSec);
	}
	FVector To = Goal - MyLoc;
	To.Z = 0.f;
	P->SetBotDrive(HumanizeDir(P, To.GetSafeNormal(), Dt), bCharge || bSpin, bBrake);
}

void UXGearBotBrain::TickComponent(float DeltaTime, ELevelTick TickType,
                                   FActorComponentTickFunction* ThisTickFunction)
{
	XGEAR_GT_SCOPE("BotBrain.TickComponent");
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AXGearPawn* P = Cast<AXGearPawn>(GetOwner());
	if (!P || !P->HasAuthority())
	{
		return;
	}

	// v49 §5 検証: 角速度分布の before/after（生の要求方位 vs フィルタ後）をセッション終了時に総括
	AXGearF1GameMode* HumGM = AXGearF1GameMode::Get(GetWorld());
	// SESSIONTIME-OK: 試合専用（確認部屋では意味を持たない）
	if (!bHumSummaryDone && HumOutN + HumRawN > 100
	    && (P->bSessionFrozen || (HumGM && HumGM->SessionTime() > 340.f)))
	{
		bHumSummaryDone = true;
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOT-HUM] %s: 生要求 spike(>300°/s) %.1f%%（n=%.0f）→ 出力 spike %.1f%%（n=%.0f・平均 %.0f°/s）/ 目標切替 %d 回 / human=%d"),
		       *P->GetName(), HumRawN > 0 ? 100.0 * HumRawSpikeN / HumRawN : 0.0, double(HumRawN),
		       HumOutN > 0 ? 100.0 * HumOutSpikeN / HumOutN : 0.0, double(HumOutN),
		       HumOutN > 0 ? HumOutAbsSum / HumOutN : 0.0, HumSwitchN, GXGearBotHuman);
		UE_LOG(LogTemp, Warning,
		       TEXT("[BOT-AVOID] %s: 避けた %d 回（押し付けられていた秒の合計 %.1f・避ける前の平均 %.2f 秒）/ xgear.BotAvoid %d・押し付け %.2f 秒で避ける・保つ %.1f 秒"),
		       *P->GetName(), AvoidN, AvoidPressSec, AvoidN > 0 ? AvoidPressSec / AvoidN : 0.0, GXGearBotAvoid, GXGearBotAvoidPressSec, GXGearBotAvoidHoldSec);
	}
	// 🔴 C-2P: bot は動きで避ける = 60 秒ごとの証人（避けた回数・掃引が止められていた秒）。0 回でも行を出す（行が無い = 経路が通っていない）
	{
		if (UXGearMovementComponent* MCa = P->GetXGearMovement())
		{
			if (MCa->BlockClearSec <= 0.f) { PressedSec += DeltaTime; }
		}
		AvoidLogT += DeltaTime;
		if (AvoidLogT >= 60.f)
		{
			AvoidLogT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[BOT-AVOID] t=%.0f %s: 先に見て離れた %d 回（線を引いた %d 回）・押し付けられてから避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）・進まない窓 %d 回（累計）/ xgear.BotAvoid %d"),
			       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), WhiskN, WhiskProbeN, AvoidN, PressedSec, StuckN, GXGearBotAvoid);   // SESSIONTIME-OK: witness line time stamp only (match only)
		}
	}
	// 🔴 C-2P: 進まない bot の証人。10 秒で 3m 進まなければ 1 行（位置・周りの形・入力の向き・避けた回数・掃引の結果と費用）。動きは変えない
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

	P->SetBotDrive(HumanizeDir(P, To.GetSafeNormal(), DeltaTime), bSpin, bBrake);
}
