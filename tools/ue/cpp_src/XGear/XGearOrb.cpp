// XGearOrb.cpp — ENERGY_ORB → 🔴 v38 §3「残骸粒（デブリ）」（docs/38 §3）
#include "XGearOrb.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"   // XGearMakeGlowMid（粒のエミッシブ = 自機色ではなく進化色）

using namespace XGearTuning;

// 🔴 陰性対照（docs/13 §12.1 ①）: 0 = v54 までの挙動（重力も接地も無い = 生成 Z のまま浮く）。
//   「浮遊 0」が出たとき、それが**直ったから**なのか**測れていないから**なのかを区別できないと、
//   0.0cm という出来すぎた値を信じる根拠が無い（CLAUDE.md §6「出来すぎた値はまず計測系を疑う」）。
//   OFF にして 🔴 が出ることを実際に見せるのが、この検査に検出力がある証拠になる。
static int32 GXGearDebrisGround = 1;
static FAutoConsoleVariableRef CVarXGearDebrisGround(
	TEXT("xgear.DebrisGround"), GXGearDebrisGround,
	TEXT("1 = v55 の粒の接地（既定）/ 0 = 陰性対照（不具合59 の再現 = 空中に浮いたまま）"),
	ECVF_Default);

AXGearOrb::AXGearOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	// v38 §3: 判定は Tick の吸着（近接距離）で行う。overlap は使わない = 小さく無効化
	Sphere->SetSphereRadius(DEBRIS_RadiusM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sphere->SetGenerateOverlapEvents(false);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);

	Pillar = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pillar"));
	Pillar->SetupAttachment(Sphere);
	Pillar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pillar->SetCastShadow(false);
	Pillar->SetVisibility(false);

	// v38 §3: 粒は**点光を持たない**（世界観保護 + 多数同時のライト律速を避ける = emissive のみ）。
	//   Glow 成分は SetEnvLightDim の互換のため残すが既定オフ（intensity 0）。
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(0.f);
	Glow->SetVisibility(false);
	Glow->SetCastShadows(false);
}

// 🔴 v62-16 ■9: 粒の実ライト。0 = v62-15 の見え（emissive のみ）へ復帰。
static int32 GXGearOrbLit = 1;
static FAutoConsoleVariableRef CVarXGearOrbLit(
	TEXT("xgear.OrbLit"), GXGearOrbLit,
	TEXT("v62-16 ■9: 近い粒に実ライトを付ける 1=付ける（既定）/ 0=emissive のみ"), ECVF_Default);
static bool XGearOrbLitEnabled() { return GXGearOrbLit != 0; }
static int32 GXGearOrbLitCount = 0;   // v62-16 ■9: のべ点灯回数（発火の確認）

void AXGearOrb::BeginPlay()
{
	Super::BeginPlay();
	// 🔴 v39 §0c 不具合42: 残骸「粒」を球（= 巨大光球/無印テスト球体に見える）→ **破片形状（Cone）**へ。
	//   球 + 強エミッシブは至近/群れでブルームして「巨大光球」に見えた（census は幾何 0.36m を
	//   「小さい」と報告したが Ric が見るのはブルーム = 検査対象と体感対象のズレ = 不具合42 の型）。
	//   破片形状 + **低エミッシブ**（DEBRIS_GlowK 低減）で「残骸のような小さい粒」に是正する。
	// 🔴 v55 §2b（docs/54）: 破片モデルの**受け入れ経路を先に用意する**。
	//   Ric「三角錐で稚拙」= 現行は /Engine/BasicShapes/Cone のプロキシ。
	//   SHARD_01 が入った瞬間に**C++ を触らずに**差し替わるようにしておく（発注 → 到着 → 即反映）。
	//   同時多数（最大 16 個 × 複数執行）なので、**一度だけ読んで AddToRoot で常駐**させる
	//   （v53 §2 の教訓: スポーン経路の同期ロードは床を作る）。
	static UStaticMesh* GShard = nullptr;
	static bool GShardTried = false;
	if (!GShardTried)
	{
		GShardTried = true;
		// v57: 実パス = 02 の取込規約（<KEY>/<KEY>_ai/StaticMeshes/<KEY>_ai）。
		//   semtex/mash と同じ形（v55 の想定パスは実装前の当て推量だった）。
		GShard = LoadObject<UStaticMesh>(
			nullptr, TEXT("/Game/XGear/AI/SHARD_01/SHARD_01_ai/StaticMeshes/SHARD_01_ai.SHARD_01_ai"));
		if (GShard)
		{
			GShard->AddToRoot();
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v55 残骸粒のモデル: %s"),
		       GShard ? TEXT("SHARD_01 ✅（受領済み・常駐）")
		              : TEXT("SHARD_01 未着 → 三角錐プロキシで代替（docs/54 §2b の発注待ち）"));
	}
	if (UStaticMesh* M = GShard ? GShard
	                            : LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")))
	{
		Mesh->SetStaticMesh(M);
		if (GShard)
		{
			// 実測バウンズから 0.18m へ正規化（docs/54 §2b の conform 規格）。
			//   定数から導かず実測で割る = 王の眼で踏んだ取り違えを繰り返さない（docs/05 §7）。
			const FVector Ext = GShard->GetBounds().BoxExtent;
			const float RawM = 2.f * FMath::Max3(Ext.X, Ext.Y, Ext.Z) / M2CM;
			// 🔴 v118 §1: 挙動は不変。落ちたときだけ鳴らす（残骸粒 = 不具合60 の現場）
		const bool bRawOK = (RawM > 0.001f);
		if (!bRawOK)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SCALEFAIL] 🔴 **スケールが当たらなかった** 残骸粒(SHARD) ｜ "
			            "測った差し渡し **%.4fm** → **原寸のまま出る**（×1.0）"), RawM);
		}
		const float K = bRawOK ? (DEBRIS_RadiusM * 2.f / RawM) : 1.f;
			Mesh->SetWorldScale3D(FVector(K));
		}
		else
		{
			// 細長い破片（縦 = 2R・幅 = R）。球のような塊感を出さない
			//   v56 §3: 大きさは執行元の evo で決まる（SizeM）。0 = 従来値。
			const float RM = (SizeM > 0.f) ? SizeM : DEBRIS_RadiusM;
			Mesh->SetWorldScale3D(FVector(RM, RM, RM * 2.f));
		}
		// 🔴 §2b「同じ形が並ばないようにする」: 個体ごとに回転 ±全周・スケール ±20%。
		//   決定論的（連番）にするのは、実写と検査が**再現する**ようにするため。
		{
			static int32 VarSeq = 0;
			const int32 V = VarSeq++;
			VarSpin = float((V * 73) % 360);
			VarPitch = float((V * 47) % 360);
			const float SK = 0.8f + 0.4f * (float((V * 29) % 11) / 10.f);
			Mesh->SetWorldScale3D(Mesh->GetComponentScale() * SK);
		}
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
				this, FLinearColor(0.35f, 0.95f, 1.0f), DEBRIS_GlowK))
		{
			Mesh->SetMaterial(0, Mid);   // 低い自発光（点光なし = 近づかないと「何が落ちているか」は不明）
		}
	}
	if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Pillar->SetStaticMesh(Cyl);
		Pillar->SetWorldScale3D(FVector(0.9f, 0.9f, ORB_PillarHM));
		Pillar->SetRelativeLocation(FVector(0.f, 0.f, ORB_PillarHM * 0.5f * M2CM));
		if (UMaterialInterface* MP = LoadObject<UMaterialInterface>(
				nullptr, TEXT("/Game/XGear/Materials/M_XG_Pillar.M_XG_Pillar")))
		{
			Pillar->SetMaterial(0, MP);
		}
	}
	// v38 §3: BeginPlay では告知しない（DROP は多数の粒 = 白柱を各粒で出すと林立する）。
	//   全域告知は執行閃光 + 白柱（GameMode）/ RAIN は First 粒だけ Announce() を明示呼びする。

	// 🔴 v55 §2a（不具合59）: 生成直後に**必ず地面の上に置く**。
	//   これまでは生成 Z のまま空中で自転し続けていた（重力も接地も無かった）。
	//   まず地面に載せてから散布の初速を与える = どこから落ちても最後は地面に着く。
	if (GXGearDebrisGround != 0)
	{
		const FVector L = GetActorLocation();
		const float GZ = GroundZAt(L.X, L.Y);
		SetActorLocation(FVector(L.X, L.Y, FMath::Max(L.Z, GZ + GroundOffsetCm())));
	}
	else
	{
		bSettled = true;   // 陰性対照: 落とさず、その場で「静止した」ことにする（= 空中で固まる）
	}
}

// ---- 🔴 v55 §2a: 接地の三点セット（v47 §3-2 / XGearMob と同じ規則）----------------------
float AXGearOrb::GroundZAt(float X, float Y, FVector* OutNormal) const
{
	// 🔴 「地面」は **XG_DECK タグの実デッキのみ**（v48.2 不具合54.1 と同じ規約）。
	//   素のトレースだと、粒の上に**機体や PE が立っているだけ**でその天面を地面と誤認し、
	//   「54cm 埋まっている」と報告する（実測で踏んだ = 検査が動く物に反応していた）。
	//   浮遊構造物・天空の蓋を拾わないためでもある。
	TArray<FHitResult> Hits;
	FCollisionQueryParams P(SCENE_QUERY_STAT(OrbGround), false, this);
	if (GetWorld()->LineTraceMultiByChannel(Hits, FVector(X, Y, GetActorLocation().Z + 800.f),
	                                        FVector(X, Y, GetActorLocation().Z - 4000.f),
	                                        ECC_Visibility, P))
	{
		// 🔴 v56 §3: 「地面」= **その粒が実際に載っている面**。
		//   v55 は XG_DECK だけを地面としたが、粒が大きくなると（0.35〜0.5m）
		//   段差・小物の上に載った個体が「30cm 浮いている」と誤報告された。
		//   一方で**動く物（機体・PE・他の粒）の天面**を地面と誤認するのは避けたい
		//   （v55 で実際に -54cm の誤報告を出した）。
		//   → **動く物だけを除外し、残りの最初のヒットを地面とする。**
		for (const FHitResult& H : Hits)
		{
			const AActor* A = H.GetActor();
			if (!A)
			{
				continue;
			}
			// 🔴 除外するのは**動き続ける物**だけ（機体・PE）。
			//   他の粒は**静止して積まれている**ので、その上に載るのは正当な接地である。
			//   ここを除外すると、粒が粒の上に載っただけで「20〜27cm 浮いている」と
			//   誤報告される（実測: 差が粒の大きさの 0.6 倍にきれいに比例していた
			//   = 段差ではなく**積み重なり**だと分かった）。
			//   自分自身はクエリ側で既に除外済み。
			if (A->IsA(AXGearPawn::StaticClass()) || A->IsA(AXGearMob::StaticClass()))
			{
				continue;
			}
			if (OutNormal)
			{
				*OutNormal = H.ImpactNormal;
			}
			return H.ImpactPoint.Z;
		}
		// デッキが見つからない構図（旧マップ等）は最初のヒットへ退避（黙って 0 を返さない）
		if (OutNormal)
		{
			*OutNormal = Hits[0].ImpactNormal;
		}
		return Hits[0].ImpactPoint.Z;
	}
	if (OutNormal)
	{
		*OutNormal = FVector::UpVector;
	}
	return GetActorLocation().Z - 100.f;
}

// 🔴 原点 − メッシュ底面（現在スケール込みの**実バウンズ**）。
//   ピボットが中心でも底面でも「底面が地面に着く」が普遍に成り立つ = 資産差し替えに強い。
//   docs/54 §2b の SHARD_01.glb が来ても、この規則のまま正しく着く。
float AXGearOrb::GroundOffsetCm() const
{
	if (Mesh && Mesh->GetStaticMesh())
	{
		const FBoxSphereBounds B = Mesh->Bounds;
		const float BottomZ = B.Origin.Z - B.BoxExtent.Z;
		return GetActorLocation().Z - BottomZ + 2.f;   // +2cm クリアランス（Z ファイト回避）
	}
	return ((SizeM > 0.f) ? SizeM : DEBRIS_RadiusM) * M2CM;
}

float AXGearOrb::VisualSizeM() const
{
	return (SizeM > 0.f) ? SizeM : DEBRIS_RadiusM;
}

float AXGearOrb::GroundGapCm() const
{
	const FVector L = GetActorLocation();
	const float GZ = GroundZAt(L.X, L.Y);
	float BottomZ = L.Z - ((SizeM > 0.f) ? SizeM : DEBRIS_RadiusM) * M2CM;
	if (Mesh && Mesh->GetStaticMesh())
	{
		const FBoxSphereBounds B = Mesh->Bounds;
		BottomZ = B.Origin.Z - B.BoxExtent.Z;
	}
	return BottomZ - GZ;   // + = 浮いている / − = 埋まっている
}

void AXGearOrb::LaunchScatter(const FVector& Vel)
{
	if (GXGearDebrisGround == 0)
	{
		return;   // 陰性対照: 散布もしない（= v54 までの「生成 Z のまま浮く」を忠実に再現する）
	}
	FallVel = Vel;
	bSettled = false;
	SettleT = 0.f;
}

void AXGearOrb::Announce()
{
	// RAIN の出現告知のみ（「壺に餌を落とす」= 出現を全体に知らせる光の柱）
	PillarTimer = ORB_PillarSec;
	Pillar->SetVisibility(true);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] 出現告知 %s（%s / %.0f, %.0f m）光の柱 %.0fs"),
	       *GetName(), *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       ORB_PillarSec);
}

// v14 C-1 停電: 粒の告知柱を落とす（K=0 で消灯 / 1 で通常）。粒自体は残る = 取得可能性は不変。
void AXGearOrb::SetEnvLightDim(float K)
{
	EnvDimK = FMath::Clamp(K, 0.f, 1.f);
	if (Pillar)
	{
		Pillar->SetHiddenInGame(EnvDimK <= 0.02f);
	}
}

float XGearOrbPickupRM();   // v121 §4（定義は下）

void AXGearOrb::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Orb.Tick");
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	// 🔴 v62-16 ■9: 近い粒だけ**実ライト**にする（docs/13 §25y 要件① = 光は当たった面で語る）。
	//   全粒に付けると v38 §3 が避けたライト律速に戻るので、**自機からの距離で上限 N 個**に絞る。
	//   判定・経済には一切触れていない（見えだけ）。`xgear.OrbLit 0` で v62-15 の見えへ復帰。
	OrbLitT -= DeltaSeconds;
	if (OrbLitT <= 0.f)
	{
		OrbLitT = 0.25f;   // 4Hz で足りる（粒も自機もそこまで速く動かない）
		// 🔴 v121: **距離の標本は表示 cvar の外**で取る。
		//   初版は `XGearOrbLitEnabled()` の内側に置いており、`xgear.OrbLit 0`（見えの設定）で
		//   **計測ごと黙って止まる**状態だった（docs/56 §3-X の親類 = 計測が別の設定に依存）。
		if (const APlayerController* PC0 = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* MP0 = PC0->GetPawn())
			{
				NearestPlayerM = FMath::Min(
					NearestPlayerM,
					FVector::Dist(GetActorLocation(), MP0->GetActorLocation()) / M2CM);
			}
		}
		bool bWantLit = false;
		if (XGearOrbLitEnabled())
		{
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
			{
				if (const APawn* MyPawn = PC->GetPawn())
				{
					const float D = FVector::Dist(GetActorLocation(), MyPawn->GetActorLocation()) / M2CM;
					if (D <= XGearTuning::V62Q::OrbLitRangeM)
					{
						// 自分より近い粒がいくつあるかを数え、上限内なら点ける（= 最も近い N 個）
						int32 Nearer = 0;
						for (TActorIterator<AXGearOrb> It(GetWorld()); It; ++It)
						{
							if (*It == this) { continue; }
							const float D2 = FVector::Dist(It->GetActorLocation(),
							                               MyPawn->GetActorLocation()) / M2CM;
							if (D2 < D && ++Nearer >= XGearTuning::V62Q::OrbLitMax) { break; }
						}
						bWantLit = (Nearer < XGearTuning::V62Q::OrbLitMax);
					}
				}
			}
		}
		if (Glow && Glow->IsVisible() != bWantLit)
		{
			Glow->SetVisibility(bWantLit);
			Glow->SetIntensity(bWantLit ? XGearTuning::V62Q::OrbLightLm : 0.f);
			Glow->SetAttenuationRadius(XGearTuning::V62Q::OrbLightRM * M2CM);
			// 🔴 v62-16 ■9: **機構が発火したか**を先に測る（docs/56: 在る vs 効く）。
			//   A/B で床が 1.00x だったとき、「弱い」のか「一度も点いていない」のかを分けるため。
			if (bWantLit) { ++GXGearOrbLitCount; }
			UE_LOG(LogTemp, Log, TEXT("[ORB-LIT] %s → %s（のべ点灯 %d）"),
			       *GetName(), bWantLit ? TEXT("点灯") : TEXT("消灯"), GXGearOrbLitCount);
		}
	}
	// 寿命（拾われなければ消える）。吸着中（HomingTo 有効）は止める = 「吸い寄せ中に消えた」を防ぐ
	if (LifeSec > 0.f && !HomingTo.IsValid())
	{
		LifeSec -= DeltaSeconds;
		if (LifeSec <= 0.f)
		{
			{ extern void XGearOrbCensusExpire(float); XGearOrbCensusExpire(NearestPlayerM); }
			UE_LOG(LogTemp, Log, TEXT("[ORB] 粒 消滅 tag=%s（拾われなかった / worth %.2f）"),
			       *SpawnTag, OrbWorth);
			Destroy();
			return;
		}
	}

	// ---- 🔴 v55 §2a（不具合59）: 落ちて・跳ねて・止まる -----------------------------------
	//   要件は「必ず地面へ落ちて静止すること」。派手な物理は要らないので、
	//   鉛直の重力 + 1 回跳ねる程度の反発 + 水平摩擦だけで作る（軽い = 同時多数でも安い）。
	//   吸着中（HomingTo 有効）は自機へ吸い寄せられるので落下は止める。
	if (GXGearDebrisGround != 0 && !bSettled && !HomingTo.IsValid())
	{
		FallVel.Z -= V55::DebrisGravMps2 * M2CM * DeltaSeconds;
		FVector NewLoc = GetActorLocation() + FallVel * DeltaSeconds;
		const float GZ = GroundZAt(NewLoc.X, NewLoc.Y);
		const float RestZ = GZ + GroundOffsetCm();
		if (NewLoc.Z <= RestZ)
		{
			NewLoc.Z = RestZ;
			if (FallVel.Z < 0.f)
			{
				FallVel.Z = -FallVel.Z * V55::DebrisBounceK;   // 跳ねる
			}
			FallVel.X *= V55::DebrisFrictK;                   // 転がって減speed
			FallVel.Y *= V55::DebrisFrictK;
			if (FallVel.Size() / M2CM < V55::DebrisRestMps)
			{
				SettleT += DeltaSeconds;
				if (SettleT >= V55::DebrisSettleSec)
				{
					// 🔴 静止の確定は**実バウンズ底面で置き直す**。
					//   速度が小さいだけの「ほぼ静止」で放置すると 1〜2cm 浮いたまま固まる。
					bSettled = true;
					FallVel = FVector::ZeroVector;
					NewLoc.Z = GroundZAt(NewLoc.X, NewLoc.Y) + GroundOffsetCm();
				}
			}
			else
			{
				SettleT = 0.f;
			}
		}
		SetActorLocation(NewLoc);
	}

	// 見た目の自転（小さく回る残骸）
	//   🔴 静止したら回転も止める。地面に落ちた破片が回り続けるのは「置かれている」に見えない。
	if (!bSettled || HomingTo.IsValid())
	{
		Spin += DeltaSeconds * 120.f;
		Mesh->SetRelativeRotation(FRotator(0.f, Spin, 22.f));
	}
	else if (bSettled)
	{
		// 🔴 v57: **静止は永続ではない。** 粒は粒の上に載ることがあり（積み重なりは正当な接地）、
		//   下の粒が回収/消滅すると上の粒が宙に残る（実測: 22 粒バーストで 浮遊 +45.6cm が 1 個）。
		//   2s ごとに接地を再検査し、浮いていたら落とし直す（自己修復）。
		ResettleT += DeltaSeconds;
		if (ResettleT >= 2.f)
		{
			ResettleT = 0.f;
			if (GroundGapCm() > V55::DebrisGapTolCm)
			{
				bSettled = false;
				bLaidDown = false;
				SettleT = 0.f;
				FallVel = FVector::ZeroVector;   // その場から素直に落ちる
			}
		}
	}
	if (bSettled && !bLaidDown)
	{
		// 静止した瞬間に**個体ごとの向き**で寝かせる（同じ形・同じ向きが並ばない = §2b）
		bLaidDown = true;
		Mesh->SetRelativeRotation(FRotator(VarPitch * 0.25f, VarSpin, 74.f));
		// 🔴 v56: **寝かせたあとに置き直す。**
		//   接地は「バウンズ底面」で決めているのに、寝かせる回転（roll 74°）を
		//   置いたあとに掛けていたため、バウンズが変わって底面が浮いた。
		//   粒を 0.18m → 0.35〜0.5m に大きくしたことで、この誤差が
		//   許容 12cm を超えて表面化した（実測: 浮きが大きさの約 0.6 倍にきれいに比例）。
		//   = **順序の誤り**。回転 → 再接地の順にする。
		Mesh->UpdateBounds();
		const FVector L2 = GetActorLocation();
		SetActorLocation(FVector(L2.X, L2.Y, GroundZAt(L2.X, L2.Y) + GroundOffsetCm()));
	}

	if (PillarTimer > 0.f)
	{
		PillarTimer -= DeltaSeconds;
		if (PillarTimer <= 0.f)
		{
			Pillar->SetVisibility(false);
		}
	}

	// ---- v38 §3 吸着取得（スティール廃止・掃除機の競争）------------------------------------
	AXGearPawn* Target = HomingTo.Get();
	if (Target && (Target->IsDying() || Target->bSessionFrozen))
	{
		HomingTo = nullptr;   // 吸着相手が死亡/凍結 → 中立へ戻す
		Target = nullptr;
	}
	if (!Target)
	{
		// 未クレーム: PickupRM 内の最寄りの生存機体を claim（先着 = 誰が先に山へ着くか）
		float BestD = XGearOrbPickupRM();   // v121 §4: A/B 可
		for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
		{
			AXGearPawn* P = *It;
			if (!P || P->IsDying() || P->bSessionFrozen)
			{
				continue;
			}
			const float D = FVector::Dist(P->GetActorLocation(), GetActorLocation()) / M2CM;
			if (D < BestD)
			{
				BestD = D;
				Target = P;
			}
		}
		if (Target)
		{
			HomingTo = Target;
		}
	}
	if (Target)
	{
		// 吸い寄せ（自機へ吸着）→ CollectRM で回収
		const FVector To = Target->GetActorLocation() - GetActorLocation();
		const float DistM = To.Size() / M2CM;
		if (DistM <= DEBRIS_CollectRM)
		{
			Collect(Target);
			return;
		}
		if (DistM > XGearOrbPickupRM() * 1.4f)
		{
			HomingTo = nullptr;   // 相手が離れすぎた → 中立へ（別の掃除機に譲る）
			// v55 §2a: 吸い寄せ途中で放り出された粒は**空中に取り残される** → 落とし直す
			bSettled = false;
			SettleT = 0.f;
			FallVel = FVector::ZeroVector;
		}
		else
		{
			const FVector Step = To.GetSafeNormal() * DEBRIS_HomeMps * M2CM * DeltaSeconds;
			SetActorLocation(GetActorLocation() + Step);
		}
	}
}

// 🔴 v121 §4: **自機が粒をどれだけ取りこぼしたか**を測る（bot との非対称を数字で言うため）。
//   寿命切れ・回収のたびに「自機に最接近した距離」を記録し、ラン終了時に分布を出す。
//   これが無いと「半径を広げて良くなったか」を**実測で**言えない。
// 🔴 v121 §4 の A/B: 吸着半径を実行時に上書きする（0 = 製品値 = DEBRIS_PickupRM）。
//   対照（4m = v120 まで）と並べて初めて「広げて良くなった」を数字で言える。
static float GOrbPickupRM = 0.f;
static FAutoConsoleVariableRef CVarOrbPickupRM(
	TEXT("xgear.OrbPickupRM"), GOrbPickupRM,
	TEXT("v121: 粒の吸着半径[m] を上書き（0=製品値 12m / 4=v120 までの対照）"), ECVF_Cheat);
float XGearOrbPickupRM()
{
	return (GOrbPickupRM > 0.f) ? GOrbPickupRM : XGearTuning::DEBRIS_PickupRM;
}

static int32 GOrbSeenP = 0, GOrbTakenP = 0, GOrbTakenBot = 0;
static int32 GOrbNear4 = 0, GOrbNear12 = 0, GOrbNear24 = 0;

void XGearOrbCensusNote(float NearestPlayerM, bool bTakenByPlayer, bool bTakenByBot)
{
	++GOrbSeenP;
	if (bTakenByPlayer) { ++GOrbTakenP; }
	if (bTakenByBot)    { ++GOrbTakenBot; }
	if (NearestPlayerM <= 4.f)  { ++GOrbNear4; }
	if (NearestPlayerM <= 12.f) { ++GOrbNear12; }
	if (NearestPlayerM <= 24.f) { ++GOrbNear24; }
}

// 🔴 v121: **寿命切れ（= 取りこぼし）も数える。**
//   初版は Collect からしか呼んでおらず、**拾われた粒しか母数に入らなかった**
//   （= 取りこぼしを測る計器なのに、取りこぼしが見えない / docs/56 §3-D）。
static int32 GOrbExpired = 0;
void XGearOrbCensusExpire(float NearestPlayerM)
{
	++GOrbExpired;
	XGearOrbCensusNote(NearestPlayerM, false, false);
}

void XGearOrbCensusReport()
{
	if (GOrbSeenP <= 0) { return; }
	UE_LOG(LogTemp, Warning,
	       TEXT("[ORB-CENSUS] 粒 **%d 個**（消滅/回収）｜ 自機が回収 **%d** / bot が回収 **%d** ｜ "
	            "自機に **4m 以内まで来た %d** / **12m 以内 %d** / 24m 以内 %d ｜ "
	            "現行の吸着半径 **%.1fm**"),
	       GOrbSeenP, GOrbTakenP, GOrbTakenBot, GOrbNear4, GOrbNear12, GOrbNear24,
	       XGearOrbPickupRM());
	{
		extern float XGearBotOrbSeekRM();
		UE_LOG(LogTemp, Warning,
		       TEXT("[ORB-CENSUS] 条件: 吸着半径 **%.1fm** / bot の索敵半径 **%.0fm**"),
		       XGearOrbPickupRM(), XGearBotOrbSeekRM());
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[ORB-CENSUS] 内訳: 回収 **%d** / **寿命切れ（取りこぼし）%d** ｜ "
	            "🔴 **4m以内 ≦ 12m以内 ≦ 24m以内** が成り立たなければ計器を疑う（docs/56 §3-AA）"),
	       GOrbTakenP + GOrbTakenBot, GOrbExpired);
}

void AXGearOrb::Collect(AXGearPawn* P)
{
	if (!P || P->IsDying())
	{
		HomingTo = nullptr;
		return;
	}
	// 🔴 v38 §3: 小数価値で進化に寄与（山を掃除すると旧オーブ 1 個ぶん = 経済の連続性）
	P->GrantOrbUnits(OrbWorth);
	XGearOrbCensusNote(NearestPlayerM, P->IsPlayerControlled(), !P->IsPlayerControlled());
	UE_LOG(LogTemp, Log, TEXT("[ORB] %s が粒を吸着回収（%s / worth %.2f）"),
	       *P->GetName(), *SpawnTag, OrbWorth);
	Destroy();
}
