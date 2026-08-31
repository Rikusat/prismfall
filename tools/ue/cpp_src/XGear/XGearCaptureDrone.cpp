// XGearCaptureDrone.cpp — v39 §2 捕獲ドローンとバルーン（docs/39 §2）
#include "XGearCaptureDrone.h"

#include "XGearTurfBall.h"   // v49 §6 シールドポッド

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearF1GameMode.h"   // v43 §5-1: bot 撃墜カウンタ
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

// registry: data/capture_drones.txt（blade_shots.txt と同形式 = id | 表示名 | mesh）
UStaticMesh* AXGearCaptureDrone::ResolveDroneMesh(bool& bOutGlb)
{
	bOutGlb = false;
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	static bool bCachedGlb = false;
	if (bLoaded)
	{
		bOutGlb = bCachedGlb;
		return Cached;
	}
	bLoaded = true;
	const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/capture_drones.txt");
	FString Text, Mesh = TEXT("STD_PROXY"), Id = TEXT("DRONE_STD");
	if (FFileHelper::LoadFileToString(Text, *Path))
	{
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines);
		for (const FString& Raw : Lines)
		{
			FString L = Raw.TrimStartAndEnd();
			if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
			TArray<FString> F;
			L.ParseIntoArray(F, TEXT("|"));
			if (F.Num() >= 3) { Id = F[0].TrimStartAndEnd(); Mesh = F[2].TrimStartAndEnd(); break; }
		}
	}
	if (Mesh != TEXT("STD_PROXY"))
	{
		const FString Stem = FPaths::GetBaseFilename(Mesh);
		const FString MeshPath = FString::Printf(
			TEXT("/Game/XGear/AI/%s/%s_ai/StaticMeshes/%s_ai.%s_ai"), *Stem, *Stem, *Stem, *Stem);
		if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *MeshPath))
		{
			SM->AddToRoot();   // 不具合39 規約: raw static は GC ルートへ固定
			const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
			UE_LOG(LogTemp, Warning,
			       TEXT("[NET] glb ドローン %s（%s）uasset 実測 資産寸=(%.2f,%.2f,%.2f)m → %.2fm 正規化"),
			       *Id, *Stem, Span.X, Span.Y, Span.Z, DRONE_BodyM);
			Cached = SM; bCachedGlb = true; bOutGlb = true;
			return SM;
		}
		UE_LOG(LogTemp, Error, TEXT("[NET] 🔴 ドローン mesh ロード失敗: %s → STD_PROXY"), *MeshPath);
	}
	UE_LOG(LogTemp, Warning, TEXT("[NET] ドローン registry: %s | mesh=%s（プロキシ = engine）"), *Id, *Mesh);
	return nullptr;
}

AXGearCaptureDrone::AXGearCaptureDrone()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	Balloon = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Balloon"));
	Balloon->SetupAttachment(Root);
	Balloon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Balloon->SetCastShadow(false);
	Hook = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hook"));
	Hook->SetupAttachment(Root);
	Hook->SetUsingAbsoluteLocation(true);
	Hook->SetUsingAbsoluteRotation(true);
	Hook->SetUsingAbsoluteScale(true);
	Hook->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Hook->SetCastShadow(false);
}

void AXGearCaptureDrone::Setup(AXGearMob* InHeld, AXGearPawn* InOwner)
{
	Held = InHeld;
	Owner = InOwner;
	Tint = InOwner ? InOwner->GetTintColor() : FLinearColor(0.3f, 0.7f, 1.f);
	NetLv = InOwner ? InOwner->NetLevel : 1;
	bActive = true;

	// 本体（glb 到着まで engine Cylinder プロキシ = 平たい運搬体）
	// BodyTopCm = 本体上面（円形マウント）の Z[cm] を**実測から算出**する（バルーンの規約アンカー）。
	float BodyTopCm = DRONE_BalloonUpM * M2CM;   // 異常時フォールバック
	bool bGlb = false;
	UStaticMesh* DroneSM = ResolveDroneMesh(bGlb);
	if (DroneSM && bGlb)
	{
		Body->SetStaticMesh(DroneSM);
		const FVector Span = DroneSM->GetBounds().BoxExtent * 2.f / M2CM;
		const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
		const float BScale = (MaxAxis > 0.01f ? DRONE_BodyM / MaxAxis : 1.f);
		Body->SetRelativeScale3D(FVector(BScale));
		BodyTopCm = DroneSM->GetBounds().BoxExtent.Z * BScale;   // 上面 = 上下半径 × 適用スケール
	}
	else if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr,
			TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Body->SetStaticMesh(Cyl);
		Body->SetRelativeScale3D(FVector(DRONE_BodyM, DRONE_BodyM, 0.18f));   // 平たい円盤運搬体
		BodyTopCm = Cyl->GetBounds().BoxExtent.Z * 0.18f;
	}
	// 🔴 v41 §2: 発光でメッシュを白飛びさせない（不具合45）。glb 本体は**取込のライト材質のまま**にして
	//   形（円盤+アーム）と陰影が読めるようにする。所在と識別（誰の獲物か・Lv）は
	//   直上の明るいバルーンと胴回りの Lv リング（下記・自機色）が担う（docs §2b）。
	//   プロキシ（engine 円柱）は AI 材質を持たないので従来どおり自機色の発光で所在を示す。
	if (!(DroneSM && bGlb))
	{
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Tint, 1.6f))
		{
			Body->SetMaterial(0, Mid);
		}
	}

	// v40 §4: バルーンのアンカー = 実測した上面マウント + 半径×SeatK（glb ソケット非依存の規約算出）。
	// 見た目（Balloon 配置）と判定（GetBalloonLoc）が同じ BalloonZCm を使う = 三一致（浮き/ズレを構造的に排除）。
	BalloonZCm = BodyTopCm + DRONE_BalloonRM * M2CM * DRONE_BalloonSeatK;

	// バルーン（上部の的・自機色より明るく = 「ここを撃て」が遠目に分かる = §2b.2 可読性）
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Balloon->SetStaticMesh(Sph);
		Balloon->SetRelativeScale3D(FVector(DRONE_BalloonRM * 2.f));
		Balloon->SetRelativeLocation(FVector(0.f, 0.f, BalloonZCm));
		// v40 §0→v41 §2: 的として読める明るさは保ちつつ、本体メッシュを食わないよう更に減光（2.2→1.8）。
		//   バルーンは所在+識別のビーコン（色）だが、白飛びで本体の形を消してはならない（不具合45 §2a-c）。
		if (UMaterialInstanceDynamic* BMid = XGearMakeGlowMid(this, Tint, 1.8f))
		{
			Balloon->SetMaterial(0, BMid);   // 的の示し（過剰ブルームを避ける）
		}
	}

	// 吊り網（本体 → PE の光条・毎 Tick 端点を合わせる）
	if (UStaticMesh* Cyl2 = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Hook->SetStaticMesh(Cyl2);
		if (UMaterialInstanceDynamic* HMid = XGearMakeGlowMid(this, Tint, 2.0f))
		{
			Hook->SetMaterial(0, HMid);
		}
	}

	// ネット Lv 意匠: リング数 = Lv（空を見れば相手の Lv が読める = 光の言語の拡張）
	if (UStaticMesh* Ring = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		for (int32 i = 0; i < NetLv; ++i)
		{
			UStaticMeshComponent* R = NewObject<UStaticMeshComponent>(this);
			R->SetupAttachment(Root);
			R->RegisterComponent();
			R->SetStaticMesh(Ring);
			R->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			R->SetCastShadow(false);
			R->SetRelativeScale3D(FVector(DRONE_BodyM * (1.1f + 0.25f * i), DRONE_BodyM * (1.1f + 0.25f * i), 0.02f));
			R->SetRelativeLocation(FVector(0.f, 0.f, 0.1f * M2CM + 0.12f * i * M2CM));
			if (UMaterialInstanceDynamic* RMid = XGearMakeGlowMid(this, Tint, 2.2f))
			{
				R->SetMaterial(0, RMid);
			}
			Rings.Add(R);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 捕獲ドローン 出現（吊り %s / by %s Lv%d / 意匠リング %d / 上面 %.2fm → バルーン中心 %.2fm = マウント載せ）"),
	       Held.IsValid() ? *Held->GetName() : TEXT("?"),
	       Owner.IsValid() ? *Owner->GetName() : TEXT("?"), NetLv, NetLv,
	       BodyTopCm / M2CM, BalloonZCm / M2CM);
}

FVector AXGearCaptureDrone::GetBalloonLoc() const
{
	// v40 §4: 判定も見た目と同じ BalloonZCm を使う（三一致）。未算出（0）なら旧フォールバック。
	const float Z = BalloonZCm > 1.f ? BalloonZCm : DRONE_BalloonUpM * M2CM;
	return GetActorLocation() + FVector(0.f, 0.f, Z);
}

float AXGearCaptureDrone::BalloonHitRM() const
{
	return DRONE_BalloonRM;
}

FVector AXGearCaptureDrone::GetHeldLoc() const
{
	return Held.IsValid() ? Held->GetActorLocation() : GetActorLocation();
}

void AXGearCaptureDrone::EndShieldVisual()
{
	if (Bubble)
	{
		Bubble->DestroyComponent();
		Bubble = nullptr;
	}
}

void AXGearCaptureDrone::AttachShield(AXGearTurfBall* Pod)
{
	ShieldHits = TURF_ShieldHits;
	ShieldT = TURF_ShieldSec;
	ShieldPod = Pod;
	// 🔴 v51 §2（docs/50）: 吊られた PE を包む**正球**バブル（サイズ = PE 差し渡し ×1.25・
	//   等方スケール = おせんべい禁止の構造保証・空中要素 = 球体禁止法の明示的例外 §20.5）
	EndShieldVisual();
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* BM = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/XGear/Materials/M_XG_Bubble.M_XG_Bubble"));
	if (Sphere && BM)
	{
		BubbleMid = UMaterialInstanceDynamic::Create(BM, this);
		BubbleMid->SetVectorParameterValue(TEXT("BubbleTint"), Tint);
		Bubble = NewObject<UStaticMeshComponent>(this, TEXT("ShieldBubble"));
		Bubble->SetupAttachment(RootComponent);
		Bubble->RegisterComponent();
		Bubble->SetStaticMesh(Sphere);
		Bubble->SetMaterial(0, BubbleMid);
		Bubble->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Bubble->SetCastShadow(false);
		Bubble->SetUsingAbsoluteLocation(true);
		Bubble->SetUsingAbsoluteScale(true);
		const float SpanM = Held.IsValid() ? FMath::Max(1.2f, Held->GameplaySpanM()) : 2.0f;
		const float RCm = SpanM * V51::BubbleK * 0.5f * M2CM;
		Bubble->SetWorldScale3D(FVector(RCm / 50.f));   // 等方 = 正球
		Bubble->SetWorldLocation(GetHeldLoc());
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] バブル展開: PE 差し渡し %.2fm × %.2f = 球径 %.2fm（正球 = 等方スケール）"),
		       SpanM, V51::BubbleK, SpanM * V51::BubbleK);
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[TURF] 吸着 → シールド展開（%d 発 / %.0fs / CD %.0fs / 主 %s）— 獲る・守る・奪うの三角"),
	       ShieldHits, ShieldT, TURF_CDSec, Owner.IsValid() ? *Owner->GetName() : TEXT("?"));
}

void AXGearCaptureDrone::BurstBalloon(AXGearPawn* By)
{
	if (!bActive || bBalloonBurst)
	{
		return;
	}
	// 🔴 v49 §6: シールドが先に受ける（2 発まで）。破裂ではなく吸収の閃光（傘色 = 所有者）
	if (ShieldHits > 0)
	{
		--ShieldHits;
		// v53 §4b: シールドは電磁的な吸収 = 電弧
		AXGearShardBurst::SpawnBurst(GetWorld(), GetBalloonLoc() + FVector(0, 0, 120.f), Tint, 0.25f,
		                             nullptr, 35.f, 1.f, EXGearSparkKind::Arc);
		UE_LOG(LogTemp, Warning,
		       TEXT("[TURF] シールド吸収（残 %d / by %s / 主 %s）— 傘を剥がしてからバルーンを撃て"),
		       ShieldHits, By ? *By->GetName() : TEXT("?"),
		       Owner.IsValid() ? *Owner->GetName() : TEXT("?"));
		if (ShieldHits <= 0)
		{
			EndShieldVisual();
			if (AXGearTurfBall* Pod = ShieldPod.Get())
			{
				Pod->PodFizzle(TEXT("撃ち切り（2 発吸収）"));
			}
			ShieldPod = nullptr;
			ShieldT = 0.f;
		}
		return;
	}
	bBalloonBurst = true;
	// v53 §4b: 膜が弾ける散片（ゴムは熱を持たない = 傘色のまま）+ 接触点の短い閃光
	//   （閃光は ScaleK ≥ 0.15 で自動的に付く光条 4 本 = 球にならない形）
	AXGearShardBurst::SpawnBurst(GetWorld(), GetBalloonLoc(), Tint, 0.5f, nullptr, 35.f, 1.f,
	                             EXGearSparkKind::Membrane);
	UE_LOG(LogTemp, Warning,
	       TEXT("[NET] 🔴 バルーン破裂（by %s%s / 獲物の主 %s%s）→ ドローン失速 → PE 落下（中立化・妨害者に得点なし）"),
	       By ? *By->GetName() : TEXT("?"),
	       (By && !By->IsPlayerControlled()) ? TEXT("〔bot 撃ち落とし〕") : TEXT(""),
	       Owner.IsValid() ? *Owner->GetName() : TEXT("?"),
	       (Owner.IsValid() && Owner->IsPlayerControlled()) ? TEXT("〔プレイヤーの獲物〕") : TEXT(""));
	// 🔴 v43 §5-1 検証: bot の撃墜数を [ECON] へ（輸送のドラマが全員のものになったかの分子）
	if (By && !By->IsPlayerControlled())
	{
		if (AXGearF1GameMode* GM = AXGearF1GameMode::Get(GetWorld()))
		{
			GM->NoteBotShootdown();
		}
	}
	if (AXGearMob* M = Held.Get())
	{
		M->KnockDownLevitation(By);   // PE を落とす（撃墜）= Mob 側の帰属クリア
	}
	Despawn(/*bScored=*/false);
}

void AXGearCaptureDrone::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bActive)
	{
		return;
	}
	// v49 §6: シールドの時間切れ（撃ち切りは BurstBalloon 側）
	if (Bubble && Held.IsValid())
	{
		Bubble->SetWorldLocation(GetHeldLoc());   // v51 §2: 吊られた PE に正確追従
	}
	if (ShieldHits > 0)
	{
		ShieldT -= Dt;
		if (ShieldT <= 0.f)
		{
			ShieldHits = 0;
			EndShieldVisual();
			if (AXGearTurfBall* Pod = ShieldPod.Get())
			{
				Pod->PodFizzle(TEXT("時間切れ"));
			}
			ShieldPod = nullptr;
			UE_LOG(LogTemp, Log, TEXT("[TURF] シールド時間切れ（%s）"),
			       Owner.IsValid() ? *Owner->GetName() : TEXT("?"));
		}
	}
	AXGearMob* M = Held.Get();
	// Mob の浮上が終わった（25m 到達で得点 / 既に撃墜済み）→ ドローンは光になって消える
	if (!M || !M->IsLevitating())
	{
		Despawn(/*bScored=*/M != nullptr);   // Mob 健在で非浮上 = 得点到達（光の消滅）
		return;
	}
	// 本体は吊る PE の上（DRONE_HangM）に追従。飛行スピン = 運搬感（バルーンは狙えるよう別回転しない）
	const FVector MobLoc = M->GetActorLocation();
	SetActorLocation(MobLoc + FVector(0.f, 0.f, DRONE_HangM * M2CM));
	Spin += 220.f * Dt;
	Body->SetRelativeRotation(FRotator(0.f, Spin, 0.f));
	// 吊り網の光条（本体下面 → PE 上面）
	const FVector A = GetActorLocation();
	const FVector B = MobLoc + FVector(0.f, 0.f, 30.f);
	const FVector D = B - A;
	const float Len = FMath::Max(D.Size(), 1.f);
	Hook->SetWorldLocation((A + B) * 0.5f);
	Hook->SetWorldRotation(FRotationMatrix::MakeFromZ(D.GetSafeNormal()).Rotator());
	Hook->SetWorldScale3D(FVector(0.05f, 0.05f, Len / 100.f));
}

void AXGearCaptureDrone::Despawn(bool bScored)
{
	EndShieldVisual();   // v51 §2: バブルの後始末（得点到達/撃墜どちらの消滅でも）
	if (!bActive)
	{
		return;
	}
	bActive = false;
	// 得点到達 = 光になって消える（docs/39 §2）。撃墜 = バルーン破裂で既に散っている
	if (bScored)
	{
		AXGearShardBurst::SpawnBurst(GetWorld(), GetActorLocation(), Tint, 0.7f);
	}
	Destroy();
}
