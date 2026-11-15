// XGearCrownbearer.cpp — 🔴 v73 / docs/62 §3「冠持ち（CROWNBEARER）」
#include "XGearCrownbearer.h"
#include "XGearGTProbe.h"
#include "XGearPawn.h"
#include "XGearWarden.h"

#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "Engine/World.h"

#include "XGearKing.h"        // 宝珠機構（AXGearKingOrb）を流用する
#include "XGearMob.h"
#include "XGearF1GameMode.h"
#include "XGearTuning.h"

using namespace XGearTuning;

// 王の資産ローダ（KING_01）を共有する
extern UStaticMesh* XGearLoadAIMeshShared(const TCHAR* Dir);

AXGearCrownbearer::AXGearCrownbearer()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CrownBody"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);

	// 🔴 光源の法則: 発光する幾何形を置かない。**実ライト**で本体を読ませる（docs/13 §25z）。
	Lit = CreateDefaultSubobject<UPointLightComponent>(TEXT("CrownLit"));
	Lit->SetupAttachment(Body);
	Lit->SetCastShadows(false);
}

AXGearCrownbearer* AXGearCrownbearer::Spawn(UWorld* W, const FVector& CenterGround)
{
	if (!W) { return nullptr; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FVector At = CenterGround + FVector(0.f, 0.f, V73::CrownHoverAltM * M2CM);
	AXGearCrownbearer* C = W->SpawnActor<AXGearCrownbearer>(
		AXGearCrownbearer::StaticClass(), At, FRotator::ZeroRotator, SP);
	if (C) { C->CenterGroundW = CenterGround; }
	return C;
}

void AXGearCrownbearer::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v100 §4: 本資産 **CROWNBEARER_01** へ差し替え（docs/62 §3.1）。
	//   v73〜v99 は **KING_01 を 15 倍に拡大したプロキシ**だった（= 王の縮小版に見える懸念）。
	//   検品: tris 22,970 / skins 0・anim 0（静的）/ 長軸比 1.80（球域の外）/ **中心基準**。
	//   原マテリアル保持（塗り替えない）。寸法はランタイム正規化（KING_01 と同法）。
	if (UStaticMesh* SM = XGearLoadAIMeshShared(TEXT("/Game/XGear/AI/CROWNBEARER_01")))
	{
		Body->SetStaticMesh(SM);
		// 🔴 v67 C-34 の教訓: **原点ずれは conform 倍率で掛け算される**。
		//   Anchor を明示して、幾何の**底**をアクタ原点へ合わせる（接地物ではないが、
		//   「どこを基準に置いたか」を暗黙にしない = docs/56 §1l）。
		const FBoxSphereBounds B = SM->GetBounds();
		const float Raw = 2.f * FMath::Max(B.BoxExtent.X, B.BoxExtent.Y);
		const float S = (Raw > 1.f) ? (V73::CrownSpanM * M2CM / Raw) : 1.f;
		Body->SetWorldScale3D(FVector(S));
		// 幾何の中心をアクタ原点へ（浮遊体なので中心合わせ）
		Body->SetRelativeLocation(FVector(0.f, 0.f, -B.Origin.Z * S));
		UE_LOG(LogTemp, Warning,
		       TEXT("[CROWN] 本体ロード **CROWNBEARER_01** 実測差し渡し %.1fm → conform %.1fm"
		            "（×%.3f = 王 %.0fm の %.2f 倍 / 🔴 **Anchor=Center を明示**）"
		            " / 🔴 原点ずれ Z%+.0fcm → **中心合わせで %+.0fcm 補正**（docs/56 §1l）"),
		       Raw / M2CM, V73::CrownSpanM, S, V62K::KingSpanM, V73::CrownSpanM / V62K::KingSpanM,
		       B.Origin.Z, -B.Origin.Z * S);
	}
	else
	{
		if (UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
		{
			Body->SetStaticMesh(Cube);
			Body->SetWorldScale3D(FVector(V73::CrownSpanM));
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[CROWN] 🔴 **CROWNBEARER_01 未取込** → プロキシ（Cube）で出現"
		            " — 冷ランで取り込むこと（プロキシ残置は docs/13 §17 違反）"));
	}
	if (Lit)
	{
		Lit->SetIntensity(V73::CrownLitLm);
		Lit->SetAttenuationRadius(V73::CrownLitRM * M2CM);
		Lit->SetLightColor(FColor(255, 196, 120));   // 王と同系（琥珀）
	}
	SpawnShards();
	UE_LOG(LogTemp, Warning,
	       TEXT("[CROWN] **出現**（docs/62 §3）: 寸法 %.0fm / 冠の欠片 %d つ / 継続 %.0fs"
	            " — 🔴 **倒さない。剥ぎ取る**（3 つすべて剥がすと時間前でも退去）"),
	       V73::CrownSpanM, V73::CrownShardN, V73::CrownDurSec);
}

void AXGearCrownbearer::SpawnShards()
{
	// 🔴 §3.3: 冠の欠片 3 つ。**宝珠と同じ機構**（射撃で割れる → 捕獲）を流用する。
	UStaticMesh* Crystal = XGearLoadAIMeshShared(TEXT("/Game/XGear/AI/KING_ORB_01"));
	for (int32 i = 0; i < V73::CrownShardN; ++i)
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearKingOrb* O = GetWorld()->SpawnActor<AXGearKingOrb>(
				AXGearKingOrb::StaticClass(), GetActorLocation(), FRotator::ZeroRotator, SP))
		{
			O->InitShard(this, Crystal, /*bKeepMaterial=*/true,
			             360.f * float(i) / float(V73::CrownShardN),
			             120.f * float(i), V73::CrownShardRadiusM);
			Shards.Add(O);
		}
	}
	// 🔴 v100 §1: **出現直前の基準値**を 1 本取る。
	//   v99 は在場中の「雑魚PE 4→4→4」しか無く、**減ったのか / もともと 4 なのか**を
	//   言えなかった（docs/56 類型D = 比較対象の無い観測）。ここで前を取る。
	{
		int32 NMob0 = 0, NWarden0 = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It) && It->MobState != EMobState::Dead) { ++NMob0; }
		}
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It)) { ++NWarden0; }
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[CROWN] **出現直前の基準値**: 雑魚PE=%d Guardian=%d"
		            "（docs/62 §3 = 退去は雑魚 PE のみ / Guardian と Luna は残る）"),
		       NMob0, NWarden0);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CROWN] 冠の欠片 %d つを周回させた（半径 %.0fm）"),
	       Shards.Num(), V73::CrownShardRadiusM);
}

int32 AXGearCrownbearer::LiveShardCount() const
{
	int32 N = 0;
	for (const TObjectPtr<AXGearKingOrb>& O : Shards)
	{
		if (O && O->IsLive()) { ++N; }
	}
	return N;
}

bool AXGearCrownbearer::NearestShardLoc(const FVector& From, FVector& OutLoc) const
{
	float Best = 1e9f; bool bAny = false;
	for (const TObjectPtr<AXGearKingOrb>& O : Shards)
	{
		if (!O || !O->IsLive()) { continue; }
		const float D = FVector::Dist(O->OrbLoc(), From);
		if (D < Best) { Best = D; OutLoc = O->OrbLoc(); bAny = true; }
	}
	return bAny;
}

bool AXGearCrownbearer::TryShootShard(const FVector& A, const FVector& B, AActor* Shooter)
{
	// 🔴 判定は**王の TryShootOrb と同じ式**に揃える。
	//   初版は弾自身の半径 `SHOT_HitRM` を落としていたため閾値が小さすぎ、
	//   bot が撃っているのに **0 命中**だった（実測で踏んだ）。
	//   自前の判定を書かず、動いている式を写す。
	AXGearKingOrb* Best = nullptr;
	float BestHitD = 1e9f, ClosestD = 1e9f;
	for (const TObjectPtr<AXGearKingOrb>& O : Shards)
	{
		if (!O || !O->IsLive()) { continue; }
		const float D = FMath::PointDistToSegment(O->OrbLoc(), A, B) / M2CM;
		ClosestD = FMath::Min(ClosestD, D);
		if (D <= SHOT_HitRM + O->HitRM() && D < BestHitD) { BestHitD = D; Best = O; }
	}
	// 診断: 0 命中のときに「どれだけ近づけているか」を出す（存在 ≠ 命中 / docs/56）
	static float sMinApproach = 1e9f;
	if (ClosestD < sMinApproach)
	{
		sMinApproach = ClosestD;
		if (ClosestD < 8.f)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[CROWN] 診断: 弾の欠片最接近 %.1fm（判定閾 %.1fm）"),
			       ClosestD, SHOT_HitRM + V62K::KingOrbSpanM * V62K::KingOrbHitMulM);
		}
	}
	if (Best)
	{
		++HitN;
		// 🔴 v75 §2: **競合の census**。同じ欠片を直前と別の機体が狙ったら競合 1 回。
		//   「どの欠片を狙うか / 横取り」が起きているかを、推測でなく数で出す。
		if (Best == LastHitShard.Get() && Shooter && Shooter != LastHitBy.Get())
		{
			++ContestN;
			UE_LOG(LogTemp, Warning,
			       TEXT("[CROWN-CENSUS] 競合: 同じ欠片を %s → **%s** が続けて撃った"
			            "（横取り/取り合い のべ %d 回）"),
			       LastHitBy.IsValid() ? *LastHitBy->GetName() : TEXT("不明"),
			       *Shooter->GetName(), ContestN);
		}
		LastHitShard = Best;
		LastHitBy = Shooter;
		Best->TakeShot(Shooter);
		return true;
	}
	return false;
}

void AXGearCrownbearer::OnShardBroken(AXGearKingOrb* Shard)
{
	if (!Shard) { return; }
	++ShardsBroken;
	// 🔴 §3.5 + v74 C-35: 欠片は**金XL 級**の得点源（60s で 3 個という供給に見合う価値へ）。
	const FVector W = Shard->OrbLoc();
	FVector Land(W.X, W.Y, CenterGroundW.Z);
	{
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCrownShardLand), false, this);
		if (GetWorld()->LineTraceSingleByObjectType(
				H, W + FVector(0, 0, 100.f), W - FVector(0, 0, 200.f * M2CM), OQ, QP))
		{
			Land.Z = H.ImpactPoint.Z;
		}
	}
	const FTransform Tf(FRotator::ZeroRotator, Land);
	if (AXGearMob* M = GetWorld()->SpawnActorDeferred<AXGearMob>(
			AXGearMob::StaticClass(), Tf, nullptr, nullptr,
			ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn))
	{
		M->ModelKey = V73::CrownShardModelKey;     // 🔴 v74: XL 級（C-35 の是正・案3）
		M->bKingOrbReward = true;                  // 退去掃討の対象外（冠持ちの獲物として残す）
		M->FinishSpawning(Tf);
		M->RespecModel(V73::CrownShardModelKey, &Land);
		// 🔴 v160 §2: 冠の欠片は**王の刻の外** → 銀（×2 + 青白）。金色にはしない。
		// 🔴 v169 §0（docs/73 §6.2）: 銀（×2）を廃止 → **通常 PE（×1）**。等級を付けない。
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CROWN] 🔴 **冠の欠片を剥いだ** %d/%d — 落下 → **金XL 級**の捕獲対象として着地"
	            "（ネット捕獲で回収 = 既存経路）at (%.0f,%.0f)m"),
	       ShardsBroken, V73::CrownShardN, Land.X / M2CM, Land.Y / M2CM);

	// 🔴 §4: **タグを増やさず**残数を語る — 本体の灯を 1 段ずつ落とす（冠を失っていく）。
	if (Lit)
	{
		const float K = float(LiveShardCount()) / FMath::Max(1.f, float(V73::CrownShardN));
		Lit->SetIntensity(V73::CrownLitLm * (0.25f + 0.75f * K));
	}
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		F1->Announce(2, FString::Printf(TEXT("冠の欠片 %d/%d が剥がれた"),
		                                ShardsBroken, V73::CrownShardN));
	}
	// 🔴 反例条件: 3 つすべて剥がされたら**時間前でも退去する**（§3.3）
	if (ShardsBroken >= V73::CrownShardN)
	{
		Retire(TEXT("欠片を 3 つすべて剥がされた（時間前）"));
	}
}

void AXGearCrownbearer::Retire(const TCHAR* Why)
{
	if (bRetired) { return; }
	bRetired = true;
	for (const TObjectPtr<AXGearKingOrb>& O : Shards)
	{
		if (O) { O->Destroy(); }
	}
	Shards.Reset();
	// 🔴 v75 §2: **分母を必ず併記する**（v74 の教訓 =「当たらない」を論じる前に「撃っているか」）。
	UE_LOG(LogTemp, Warning,
	       TEXT("[CROWN] **退去**（終了条件: %s / 経過 **%.1fs** / 剥がされた欠片 **%d/%d**）"
	            " ‖ 分母: 狙撃 **%d 回** / 命中 **%d 回** / 命中率 **%.0f%%** /"
	            " 欠片 1 つあたり %d 発 / 競合 **%d 回**"),
	       Why, LifeT, ShardsBroken, V73::CrownShardN,
	       ShotN, HitN, ShotN > 0 ? 100.f * float(HitN) / float(ShotN) : 0.f,
	       V73::CrownShardHp, ContestN);
	if (AXGearF1GameMode* F1 = AXGearF1GameMode::Get(GetWorld()))
	{
		F1->Announce(2, TEXT("冠持ちが去った"));
	}
	Destroy();
}

void AXGearCrownbearer::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Crownbearer.Tick");
	Super::Tick(Dt);
	if (bRetired) { return; }
	LifeT += Dt;
	// ゆっくり自転（王と同系の佇まい。移動はしない = 中盤の「山」として留まる）
	AddActorLocalRotation(FRotator(0.f, V73::CrownSpinDegS * Dt, 0.f));
	// 🔴 反例条件: 60s 経過でも退去する（§3.2）
	if (LifeT >= V73::CrownDurSec)
	{
		Retire(TEXT("継続 60s 経過"));
		return;
	}
	LogT -= Dt;
	if (LogT <= 0.f)
	{
		LogT = 5.f;
		// 🔴 v99 / D 群の自動検証: この 1 行で **3 つの未測定項目**を測れるようにする。
		//   ① match 時計（取り込み t≈190s との時系列が重なっていないか）
		//   ② 雑魚 PE の在庫（退去が通時で成立しているか = docs/56 §1b）
		//   ③ プレイヤーのスコア（PE 退去中の 60s に**得点が止まっていないか**）
		//   種別を分けて数える（docs/56 類型C）= 雑魚 PE と Guardian を合算しない。
		int32 NMob = 0, NWarden = 0;
		for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It) && It->MobState != EMobState::Dead) { ++NMob; }
		}
		for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It)) { ++NWarden; }
		}
		float MatchT = -1.f, Score = -1.f;
		if (AXGearF1GameMode* GM = AXGearF1GameMode::Get(GetWorld()))
		{
			MatchT = GM->SessionTime();
		}
		if (AXGearPawn* LP = XGearLocalViewPawn(GetWorld()))
		{
			Score = LP->Score;
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[CROWN] 在場 %.0fs / 残り %.0fs / 生存する欠片 **%d/%d**"
		            " | match=%.0fs 雑魚PE=%d Guardian=%d スコア=%.0f"),
		       LifeT, V73::CrownDurSec - LifeT, LiveShardCount(), V73::CrownShardN,
		       MatchT, NMob, NWarden, Score);
	}
}
