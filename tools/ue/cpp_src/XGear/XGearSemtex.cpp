// XGearSemtex.cpp — v35 セムテックス（正典 = docs/35）
#include "XGearSemtex.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

namespace XGearSmtx
{
FSmtxStats& Stats()
{
	static FSmtxStats S;
	return S;
}

FVector& LastBlastCenter()
{
	static FVector C = FVector::ZeroVector;
	return C;
}

UStaticMesh* ResolveSmtxMesh()
{
	static bool bLoaded = false;
	static UStaticMesh* Cached = nullptr;
	if (bLoaded)
	{
		return Cached;
	}
	bLoaded = true;
	// SEMTEX_01_std は 02 KEYS 登録済み（v35）。無ければ球プロキシで続行（起動を止めない —
	// ただし [SMTX] 起動ログで機械判別できる = 不具合27 の「黙ってプロキシ」を踏まない）
	const TCHAR* P = TEXT("/Game/XGear/AI/SEMTEX_01_std/SEMTEX_01_std_ai/StaticMeshes/"
	                      "SEMTEX_01_std_ai.SEMTEX_01_std_ai");
	if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, P))
	{
		SM->AddToRoot();   // 🔴 不具合39 規約（docs/34 §9）: プロセス寿命キャッシュは GC ルート固定
		const FVector Span = SM->GetBounds().BoxExtent * 2.f / M2CM;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SMTX] glb 弾体 SEMTEX_01_std uasset 実測 資産寸=(%.2f, %.2f, %.2f)m → "
		            "ランタイム正規化（取込の軸・倍率は信じない = 不具合36）"),
		       Span.X, Span.Y, Span.Z);
		Cached = SM;
		return SM;
	}
	UE_LOG(LogTemp, Warning, TEXT("[SMTX] glb なし → 球プロキシで続行（02 の取込を確認）"));
	return nullptr;
}

void LogVerification(float SessionSec)
{
	const FSmtxStats& S = Stats();
	if (S.Spawned == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[SMTX] 検証 t=%.0fs — 湧き 0（出番なし = 判定不能）"), SessionSec);
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("===== [SMTX] v35 検証（docs/35 §6）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 湧き %d / 拾得 %d / 投擲 %d / 爆発 %d / 転倒 %d（自爆 %d）/ 空投擲拒否 %d"
	            " / 接触起爆 %d（v47 §3b）"),
	       S.Spawned, S.Picked, S.Thrown, S.Exploded, S.Flips, S.SelfFlips, S.EmptyThrows,
	       S.ContactDet);
	UE_LOG(LogTemp, Warning, TEXT("===== [SMTX] END ====="));
}
}   // namespace XGearSmtx

// ---------------------------------------------------------------- Pickup（明滅・無彩色）
AXGearSemtexPickup::AXGearSemtexPickup()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Body->SetStaticMesh(Sph.Object);
	}
	Blink = CreateDefaultSubobject<UPointLightComponent>(TEXT("Blink"));
	Blink->SetupAttachment(Body);
	Blink->SetRelativeLocation(FVector(0, 0, 60.f));
	Blink->SetIntensity(2400.f);
	Blink->SetAttenuationRadius(9.f * M2CM);
	// 🔴 v45 §3a: 拾得色 = **蛍光黄緑**（docs/16 改訂。緑系のまま彩度を上げる）
	Blink->SetLightColor(FColor(170, 255, 60));
	Blink->SetCastShadows(false);
	// 🔴 v42 §4: 透明な箱（ガラスケース・薄いエッジ発光）。本体より一回り大きい Cube。
	Case = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Case"));
	Case->SetupAttachment(Body);
	Case->SetUsingAbsoluteScale(true);   // 本体の正規化スケールに引っ張られない
	Case->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Case->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) { Case->SetStaticMesh(Cube.Object); }
	// 🔴 v47 §3a（Ric 裁定・良参照 = 暗い箱+緑の下光）: 光源は**ケース内の下方**に置き、
	//   黒球+信管の本体を**下から照らし上げる** — 光が本体のシルエットを作り、ケース外へ漏れる。
	//   （v45 の中心置きから改訂。NG = 緑の無地箱 = semtex_display_ng.jpg の表示は削除）
	GreenLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GreenLight"));
	GreenLight->SetupAttachment(Body);
	GreenLight->SetRelativeLocation(FVector(0, 0, -22.f));   // ケース内・本体の下（照らし上げ）
	GreenLight->SetIntensity(SMTX_GreenLm);
	GreenLight->SetAttenuationRadius(7.f * M2CM);
	GreenLight->SetLightColor(FColor(170, 255, 60));   // 蛍光黄緑 = 拾得（v45）
	GreenLight->SetCastShadows(false);
}

void AXGearSemtexPickup::Tick(float Dt)
{
	Super::Tick(Dt);
	T += Dt;
	if (T < 0.2f && Body->GetStaticMesh() && !Body->GetStaticMesh()->GetName().Contains(TEXT("SEMTEX")))
	{
		if (UStaticMesh* SM = XGearSmtx::ResolveSmtxMesh())
		{
			Body->SetStaticMesh(SM);
		}
		const FVector Span = Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM;
		const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
		if (MaxAxis > 0.01f)
		{
			Body->SetWorldScale3D(FVector(SMTX_BodySpanM / MaxAxis));
		}
		// 🔴 v47 §3a（Ric 裁定）: 本体は**黒球+信管のまま**（glb の無彩色材を尊重・蛍光上書きを廃止）。
		//   光は**ケース内の下方光**が本体を照らし上げてシルエットを作る（光源感は下光が正解 =
		//   良参照。NG = 緑の無地箱 = assets/reference/items/semtex_display_ng.jpg の表示は削除）。
	}
	// 明滅 = 拾えるもの（docs/16 §2d-3 の第三リズム。v42 §4: 緑に統一 = 拾得の色語彙）。
	//   緑の下光 + 回転が主。明滅は弱めて併存（実写で「回転+緑光に一本化」も検討 = REPORT で提案）。
	const float S = 0.5f + 0.5f * FMath::Sin(T * 2.f * PI * SMTX_BlinkHz);
	Blink->SetIntensity(400.f + 1600.f * S);   // v35 の 600+3200 から弱化（緑下光を主役に）
	// 🔴 v42 §4: ゆっくり回転（アイテム感）+ 透明箱（薄い緑ガラス・展示ケース）
	Spin += SMTX_ItemSpinDps * Dt;
	Body->SetRelativeRotation(FRotator(0.f, Spin, 0.f));
	if (Case)
	{
		// 🔴 v47 §3a 改（実写所見）: 不透明材の Cube では「透明な箱」が構造的に作れない
		//   （中身が見えない = NG 無地箱の残存）。→ **面を持たない 12 エッジ枠**へ（中身は構造的に
		//   見える・エッジのみ薄発光）。ソリッドの Case は非表示にして枠だけ建てる。
		Case->SetVisibility(false);
		if (CaseBars.Num() == 0)
		{
			XGearBuildShowcaseFrame(this, Case, SMTX_CaseSpanM,
			                        FLinearColor(0.15f, 0.9f, 0.35f), 0.5f, CaseBars);
		}
		Case->SetWorldScale3D(FVector(0.02f));            // 桟のアンカー（自身は見えない）
		Case->SetWorldRotation(FRotator::ZeroRotator);    // 枠は静止（展示ケース）= 中の弾体だけ回る
	}

	// 拾得 = 接触（保持 1 まで。満杯は素通り = 光で満杯表示は HUD 側）
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P->IsDying() || P->bSemtexHeld)
		{
			continue;
		}
		if (FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) / M2CM <= SMTX_PickupRM)
		{
			P->bSemtexHeld = true;
			++XGearSmtx::Stats().Picked;
			UE_LOG(LogTemp, Warning, TEXT("[SMTX] 拾得 → %s（保持 1/1）"), *P->GetName());
			OnSemtexPicked.ExecuteIfBound();   // GameMode が再湧き 50s を予約する
			Destroy();
			return;
		}
	}
}

// ---------------------------------------------------------------- Proj（放物線・投擲者色）
AXGearSemtexProj::AXGearSemtexProj()
{
	PrimaryActorTick.bCanEverTick = true;
	// Scene ルート + Body 子（刃/ネットで動作実績のある構造に揃える = 弾体系の統一形）
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Body->SetStaticMesh(Sph.Object);
	}
}

void AXGearSemtexProj::Init(AXGearPawn* InThrower, const FVector& Dir2D, float RangeM)
{
	Thrower = InThrower;
	Tint = InThrower ? InThrower->GetTintColor() : FLinearColor::White;
	if (UStaticMesh* SM = XGearSmtx::ResolveSmtxMesh())
	{
		Body->SetStaticMesh(SM);
	}
	const FVector Span = Body->GetStaticMesh()
		? FVector(Body->GetStaticMesh()->GetBounds().BoxExtent * 2.f / M2CM) : FVector(1.f);
	const float MaxAxis = FMath::Max3(Span.X, Span.Y, Span.Z);
	Body->SetWorldScale3D(FVector(SMTX_BodySpanM / FMath::Max(0.01f, MaxAxis)));
	// 🔴 v48 §1（Ric 裁定）: 投擲者色の発光上書きを**廃止** — ただの光る球体は球体禁止法違反。
	//   SEMTEX_01 glb の黒球+信管がそのまま回転しながら飛ぶ（材 = 資産のまま・点滅加速は
	//   既存の可視トグルが担う）。「誰が」はマズル火花と軌道起点が語る。
	// 45° 固定の放物線: v0 = sqrt(g·R)（同高着地の理想式）。着地 z = 発射点の接地面
	const float G = 980.f;
	const float RCm = RangeM * M2CM;
	const float V0 = FMath::Sqrt(G * RCm);
	const FVector F = Dir2D.GetSafeNormal2D();
	Vel = F * V0 * FMath::Cos(PI / 4.f) + FVector(0, 0, V0 * FMath::Sin(PI / 4.f));
	FlightRemain = 2.f * V0 * FMath::Sin(PI / 4.f) / G;   // 同高滞空時間
	// 地面 z: 発射点直下をトレース（着地判定と光マーカーの基準。自分と投擲者は無視）
	FHitResult Hit;
	const FVector S0 = GetActorLocation();
	GroundZCm = S0.Z - 300.f;   // トレース不成立時の保守値（発射点の 3m 下 = 即時爆発を作らない）
	FCollisionQueryParams TraceP(SCENE_QUERY_STAT(XGearSmtxGround), false, this);
	if (InThrower)
	{
		TraceP.AddIgnoredActor(InThrower);
	}
	if (GetWorld()->LineTraceSingleByChannel(Hit, S0, S0 - FVector(0, 0, 300.f * M2CM),
	                                         ECC_WorldStatic, TraceP))
	{
		GroundZCm = Hit.Location.Z;
	}
	++XGearSmtx::Stats().Thrown;
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 投擲 %s → 距離 %.0fm / 滞空 %.2fs / 初速 (%.0f, %.0f, %.0f)cm/s "
	            "方向 (%.2f, %.2f)%s"),
	       InThrower ? *InThrower->GetName() : TEXT("?"), RangeM, FlightRemain,
	       Vel.X, Vel.Y, Vel.Z, F.X, F.Y,
	       (InThrower && InThrower->IsStealth())
	           ? TEXT("（消灯中 = 弾の光で位置が漏れる対価）") : TEXT(""));
}

void AXGearSemtexProj::Tick(float Dt)
{
	Super::Tick(Dt);
	// v48 §1: 飛行中は回転（黒球+信管のメッシュが読める = 実体感）
	if (!bLanded && Body)
	{
		Body->AddLocalRotation(FRotator(0.f, 540.f * Dt, 220.f * Dt));
	}
	FlightT += Dt;
	Vel.Z -= 980.f * Dt;
	SetActorLocation(GetActorLocation() + Vel * Dt);
	FlightRemain -= Dt;
	if (FlightT < 0.15f)
	{
		return;   // アーミング猶予（発射フレームの接地誤判定を構造的に殺す。最短投 0.9s 滞空に影響なし）
	}
	// 着地点の光マーカー 0.3s 前（docs/35 §2 = 予告は厚く。見てからダッシュで抜けられる余地）
	if (!bMarkerOut && FlightRemain <= SMTX_LandMarkSec)
	{
		bMarkerOut = true;
		const FVector Land = GetActorLocation()
			+ FVector(Vel.X, Vel.Y, 0.f) * FMath::Max(0.f, FlightRemain);
		AXGearShardBurst::SpawnBurst(GetWorld(), FVector(Land.X, Land.Y, GroundZCm + 30.f),
		                             Tint, 0.35f);
		UE_LOG(LogTemp, Log, TEXT("[SMTX] 着地予告マーカー（%.2fs 前）"), SMTX_LandMarkSec);
	}
	// 🔴 v45 §3b（docs/35 改訂・Ric 指定）: 着地**即爆を廃止** → 蛍光黄緑の点滅（次第に加速）→
	//   SMTX_FuseSec で時限爆発。点滅の加速 = 「もうすぐ弾ける」の予告（§2b.2）。
	if (!bLanded && GetActorLocation().Z <= GroundZCm + SMTX_BodySpanM * 0.5f * M2CM)
	{
		bLanded = true;
		FuseT = 0.f;
		Vel = FVector::ZeroVector;
		SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y,
		                         GroundZCm + SMTX_BodySpanM * 0.5f * M2CM));
		UE_LOG(LogTemp, Log, TEXT("[SMTX] 着地 → 時限 %.1fs（点滅加速 = 予告）"), SMTX_FuseSec);
	}
	if (bLanded)
	{
		FuseT += Dt;
		// 点滅の加速（Hz0 → Hz1 へ線形。蛍光黄緑 = 拾得色の言語）
		const float K = FMath::Clamp(FuseT / SMTX_FuseSec, 0.f, 1.f);
		const float Hz = FMath::Lerp(SMTX_FuseHz0, SMTX_FuseHz1, K * K);
		BlinkPhase += Hz * Dt;
		const float S = 0.5f + 0.5f * FMath::Sin(BlinkPhase * 2.f * PI);
		if (UStaticMeshComponent* B2 = Body.Get())
		{
			B2->SetVisibility(S > 0.35f);   // 明滅（見えたり消えたり = 点滅の文法）
		}
		if (FuseT >= SMTX_FuseSec)
		{
			Explode();
		}
	}
}

void AXGearSemtexProj::Explode()
{
	++XGearSmtx::Stats().Exploded;
	const FVector C = GetActorLocation();
	XGearSmtx::LastBlastCenter() = C;
	// 爆発 VFX（投擲者色の大シャード + 白コア = R-7 但し書き・1.5s 以内の軽量）
	AXGearShardBurst::SpawnBurst(GetWorld(), C, Tint, 1.1f);
	AXGearShardBurst::SpawnBurst(GetWorld(), C, FLinearColor(1.4f, 1.4f, 1.4f), 0.6f);
	int32 NFlip = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (P->IsDying())
		{
			continue;
		}
		const float D = FVector::Dist2D(P->GetActorLocation(), C) / M2CM;
		if (D <= 24.f)
		{
			// 近傍の状態音（低い一撃 = ネット系と混同しない）。S1 遵守 = 非空間化 + 距離ゲート
			P->PlayFeedbackThump(FMath::Lerp(0.9f, 0.35f, D / 24.f), 95.f,
			                     TEXT("セムテックス爆発（近傍）"));
		}
		if (D <= SMTX_RadiusM)
		{
			const bool bSelf = (P == Thrower.Get());
			P->StartFlip(bSelf ? TEXT("自爆") : TEXT("被爆"));
			++NFlip;
			++XGearSmtx::Stats().Flips;
			if (bSelf)
			{
				++XGearSmtx::Stats().SelfFlips;
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] 転倒 → %s（距離 %.2fm ≤ r%.0fm%s / HP 不変 = 場所が殺す文法）"),
			       *P->GetName(), D, SMTX_RadiusM, bSelf ? TEXT("・**自爆**") : TEXT(""));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 爆発 着地 (%.0f, %.0f, z%.0fcm / 地面 %.0fcm) 滞空実測 %.2fs（予測比）"
	            " 転倒 %d 機（PE/Guardian/王は無効）"),
	       C.X / M2CM, C.Y / M2CM, C.Z, GroundZCm, FlightT, NFlip);
	Destroy();
}
