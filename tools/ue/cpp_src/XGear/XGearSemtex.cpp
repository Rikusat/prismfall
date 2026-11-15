// XGearSemtex.cpp — v35 セムテックス（正典 = docs/35）
#include "XGearSemtex.h"
#include "XGearGTProbe.h"

#include "Components/SpotLightComponent.h"   // v63 §2: 着地予兆の実ライト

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
	XGEAR_GT_SCOPE("SemtexPickup.Tick");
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
			// 🔴 v62 §1c（Ric「小さい」）: 表示を拡大（SMTX_BodySpanM を大きく較正）。
			Body->SetWorldScale3D(FVector(SMTX_BodySpanM / MaxAxis));
		}
		// 🔴 v62-9 [Q]8（Ric 裁定 (b) = 継ぎ目・亀裂の意匠を強め、球に見えなくする）
		//   v62-8 §1 の走査で「至近では蛍光黄緑の**球**として読める」ことが実写で判明した。
		//   真因 = **`M_XG_Glow` の一様エミッシブで全スロットを塗り潰していた**こと。
		//   SEMTEX_01_std は Color / NormalGL / ORM のベイク済みテクスチャ（= 継ぎ目・亀裂）を
		//   持っているのに、それを上書きして無地の光る玉にしていた。
		//   → **原マテリアル保持**（v62-5 王の黄変 → v62-6 王の宝珠と同じ作法）。
		//     「内部から発光し継ぎ目・亀裂から漏れる」（docs/55 §7）は
		//     **M_XG_Bleed の外殻**（フレネル縁 × 高さ階調・加算片面 = 中身が透ける）が担う。
		//   fallback（球プロキシ）のときだけ従来の glow 注入に落ちる = 挙動不変。
		const bool bRealGlb = Body->GetStaticMesh()
			&& Body->GetStaticMesh()->GetName().Contains(TEXT("SEMTEX"));
		if (bRealGlb)
		{
			if (!Bleed)
			{
				Bleed = NewObject<UStaticMeshComponent>(this, TEXT("SmtxBleed"));
				Bleed->SetupAttachment(Body);
				Bleed->RegisterComponent();
				Bleed->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Bleed->SetCastShadow(false);
				Bleed->SetReceivesDecals(false);
			}
			Bleed->SetStaticMesh(Body->GetStaticMesh());
			Bleed->SetRelativeScale3D(FVector(1.02f));
			if (UMaterialInstanceDynamic* BMid = XGearMakeBleedMid(
					this, FLinearColor(0.55f, 1.65f, 0.22f),   // 蛍光黄緑（漏れる光）
					SMTX_BodySpanM * M2CM, 0.85f))
			{
				const int32 NM = FMath::Max(1, Bleed->GetNumMaterials());
				for (int32 i = 0; i < NM; ++i) { Bleed->SetMaterial(i, BMid); }
				Bleed->SetVisibility(true);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] v62-9 [Q]8 意匠: 原マテリアル保持（継ぎ目・亀裂のベイクを出す）"
			            " + 滲む外殻 ×1.02（内部から漏れる光）= 無地の球にしない"));
		}
		else if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
				this, FLinearColor(0.55f, 1.6f, 0.20f), 1.6f))   // fallback（球プロキシ）のみ
		{
			Body->SetMaterial(0, Mid);
		}
	}
	// 明滅 = 拾えるもの（docs/16 §2d-3 の第三リズム。v42 §4: 緑に統一 = 拾得の色語彙）。
	//   緑の下光 + 回転が主。明滅は弱めて併存（実写で「回転+緑光に一本化」も検討 = REPORT で提案）。
	const float S = 0.5f + 0.5f * FMath::Sin(T * 2.f * PI * SMTX_BlinkHz);
	Blink->SetIntensity(400.f + 1600.f * S);   // v35 の 600+3200 から弱化（緑下光を主役に）
	// 🔴 v62 §1c（docs/55 §7 = Ric 設計・今回必ず消化）: **ケース（展示枠）を全廃**。
	//   本体が内部から蛍光黄緑に発光する意匠へ（ケース・棒＝サイリウムは撤去）。
	Spin += SMTX_ItemSpinDps * Dt;
	Body->SetRelativeRotation(FRotator(0.f, Spin, 0.f));
	if (Case) { Case->SetVisibility(false); }
	for (UStaticMeshComponent* Bar : CaseBars) { if (Bar) { Bar->SetVisibility(false); } }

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
	// 🔴 v62 §1c（docs/55 §7）: 投擲体も**本体が内部から蛍光黄緑に発光**（v48 の無発光を撤回）。
	//   SEMTEX_01 の形（黒球+信管）を保ったまま内部発光 = 球体禁止法対象外（形が球でない・意匠が語る）。
	//   点滅加速は既存の可視トグルが担う（着地後の予告）。
	if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(
			this, FLinearColor(0.55f, 1.6f, 0.20f), 1.6f))
	{
		Body->SetMaterial(0, Mid);
	}
	// 🔴 v63（docs/60 §2）: **投擲距離 ×2 の高い放物線**（参考 = マリオカートのボム兵）。
	//   角度を 45° から上げると、同じ距離でも**弧が高くなって見える**（Ric 要件「弧が見えること」）。
	//   射程の式は 45° 専用ではないので、一般形 R = v0²·sin(2θ)/g を解き直す:
	//       v0 = sqrt(g·R / sin(2θ))
	//   θ は ArcMul から作る（1.0 = 45° / 1.7 = 約 62°）。溜めは無く即投（docs/60 §2）。
	const float G = 980.f;
	const float RCm = RangeM * V63::SMTX_RangeMul * M2CM;
	const float Th = FMath::Clamp(PI / 4.f * V63::SMTX_ArcMul, PI / 6.f, PI * 0.42f);
	const float S2 = FMath::Max(0.05f, FMath::Sin(2.f * Th));
	const float V0 = FMath::Sqrt(G * RCm / S2);
	const FVector F = Dir2D.GetSafeNormal2D();
	Vel = F * V0 * FMath::Cos(Th) + FVector(0, 0, V0 * FMath::Sin(Th));
	FlightRemain = 2.f * V0 * FMath::Sin(Th) / G;   // 同高滞空時間
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] v63 投擲: 射程 %.1fm（×%.1f）/ 角 %.0f° / 頂点 %.1fm / 滞空 %.2fs "
	            "— **弧が見える**高い放物線"),
	       RCm / M2CM, V63::SMTX_RangeMul, FMath::RadiansToDegrees(Th),
	       FMath::Square(V0 * FMath::Sin(Th)) / (2.f * G) / M2CM, FlightRemain);
	// 地面 z: 発射点直下をトレース（着地判定と光マーカーの基準。自分と投擲者は無視）
	FHitResult Hit;
	const FVector S0 = GetActorLocation();
	ThrowZ0Cm = S0.Z;           // v62 §1c: 深追い防止の基準（原点より大きく下は地下 = 見えない）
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
	XGEAR_GT_SCOPE("SemtexProj.Tick");
	Super::Tick(Dt);
	// v48 §1: 飛行中は回転（黒球+信管のメッシュが読める = 実体感）
	if (!bLanded && Body)
	{
		Body->AddLocalRotation(FRotator(0.f, 540.f * Dt, 220.f * Dt));
	}
	FlightT += Dt;
	// 🔴 v62 §1c 真因: 重力積分と位置更新は **飛行中(!bLanded) のみ**。着地後も積分していたため、
	//   実地面トレースで z0 に着地させても Vel に重力が乗り続け、2.0s の時限中に自由落下 →
	//   ~19.6m 落ちて地下で爆発（実測 z-1888cm ≒ ½·980·2²）= Ric「投擲しても爆発しない」の芯。
	//   （旧実装の GroundZCm ズレ・深追いクランプは対症。ここが病巣。着地後は静止させる。）
	if (!bLanded)
	{
		Vel.Z -= 980.f * Dt;
		SetActorLocation(GetActorLocation() + Vel * Dt);
		FlightRemain -= Dt;
	}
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
		// 🔴 v63（docs/60 §2）: 着地点を**実ライトで照らす**（円盤デカール・幾何形は不可）。
		//   真下向きスポットの接地円 = 爆発範囲そのもの（見た目 = 判定 / R-3）。
		LandPredict = FVector(Land.X, Land.Y, GroundZCm);
		if (!LandMark)
		{
			LandMark = NewObject<USpotLightComponent>(this, TEXT("SmtxLandMark"));
			LandMark->SetupAttachment(RootComponent);
			LandMark->RegisterComponent();
			LandMark->SetCastShadows(false);
		}
		LandMark->SetWorldLocation(LandPredict + FVector(0.f, 0.f, V63::SMTX_MarkZM * M2CM));
		LandMark->SetWorldRotation(FRotator(-90.f, 0.f, 0.f));
		{
			const float R = SMTX_RadiusM * V63::SMTX_BlastMul;
			const float Outer = FMath::RadiansToDegrees(FMath::Atan2(R, V63::SMTX_MarkZM));
			LandMark->SetOuterConeAngle(FMath::Clamp(Outer, 5.f, 78.f));
			LandMark->SetInnerConeAngle(FMath::Clamp(Outer * 0.72f, 3.f, 77.f));
			LandMark->SetAttenuationRadius((V63::SMTX_MarkZM + R + 2.f) * M2CM);
			LandMark->SetIntensity(V63::SMTX_MarkLm);
			LandMark->SetLightColor(FColor(140, 255, 60));   // 蛍光黄緑 = セムテックスの色
			LandMark->SetVisibility(true);
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] 着地予兆 = **実ライト**（%.0flm / 接地円 %.1fm = 爆発範囲 ×%.1f）"
			            " at (%.0f,%.0f)m — %.2fs 前"),
			       V63::SMTX_MarkLm, R, V63::SMTX_BlastMul,
			       LandPredict.X / M2CM, LandPredict.Y / M2CM, SMTX_LandMarkSec);
		}
	}
	// 🔴 v45 §3b（docs/35 改訂・Ric 指定）: 着地**即爆を廃止** → 蛍光黄緑の点滅（次第に加速）→
	//   V63::SMTX_FuseSec で時限爆発。点滅の加速 = 「もうすぐ弾ける」の予告（§2b.2）。
	// 🔴 v62 §1c（不具合67 の根治）: 着地は**投擲時の GroundZCm（発射点直下トレース）でなく、
	//   降下中に現在地の**実地面をトレース**して決める。旧実装は GroundZCm が実地面と 19m ズレて
	//   **地下 19m で爆発 → 見えない = Ric「投擲しても爆発しない」**の真因だった（実測 z-1896cm）。
	// 🔴 v62 §1c 追補: 深追い防止クランプ。トレースの Look は 1 tick 分（~1.6m）しか見ないので、
	//   穴/縁の上に投げると地面に当たらず**下界の床（実測 z-1900cm）まで落ちてそこで弾ける = 見えない**。
	//   投擲原点より 4m 以上落ちても未着地なら、その場で強制着地（= 地上付近で必ず弾ける）。
	if (!bLanded && GetActorLocation().Z < ThrowZ0Cm - 400.f)
	{
		bLanded = true;
		FuseT = 0.f;
		Vel = FVector::ZeroVector;
		GroundZCm = GetActorLocation().Z;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SMTX] 🔴 原点より深追い（z%.0fcm < 原点%.0f-4m）→ 強制着地（地下爆発の封鎖）"),
		       GetActorLocation().Z, ThrowZ0Cm);
	}
	if (!bLanded && Vel.Z < 0.f)
	{
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearSmtxLand), false, this);
		if (Thrower.IsValid()) { QP.AddIgnoredActor(Thrower.Get()); }
		const FVector Cur = GetActorLocation();
		const float Look = FMath::Abs(Vel.Z) * Dt + SMTX_BodySpanM * M2CM + 20.f;
		if (GetWorld()->LineTraceSingleByObjectType(
				H, Cur + FVector(0, 0, 15.f), Cur + FVector(0, 0, -Look), OQ, QP))
		{
			bLanded = true;
			FuseT = 0.f;
			Vel = FVector::ZeroVector;
			GroundZCm = H.ImpactPoint.Z;
			SetActorLocation(FVector(Cur.X, Cur.Y, H.ImpactPoint.Z + SMTX_BodySpanM * 0.5f * M2CM));
			UE_LOG(LogTemp, Warning,
			       TEXT("[SMTX] 着地（実地面トレース z%.0fcm）→ 時限 %.1fs（点滅加速 = 予告）"),
			       H.ImpactPoint.Z, V63::SMTX_FuseSec);
		}
	}
	// フォールバック: トレースが一度も当たらない（穴の上等）まま予測滞空を大きく超過 →
	//   その場で強制着地（投げたら必ず弾ける = 不爆を作らない）。
	if (!bLanded && FlightRemain <= -0.4f)
	{
		bLanded = true;
		FuseT = 0.f;
		Vel = FVector::ZeroVector;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SMTX] 🔴 実地面トレース未着地のまま予測超過 → その場で強制着地（z%.0fcm）"),
		       GetActorLocation().Z);
	}
	if (bLanded)
	{
		FuseT += Dt;
		// 点滅の加速（Hz0 → Hz1 へ線形。蛍光黄緑 = 拾得色の言語）
		const float K = FMath::Clamp(FuseT / V63::SMTX_FuseSec, 0.f, 1.f);
		const float Hz = FMath::Lerp(SMTX_FuseHz0, SMTX_FuseHz1, K * K);
		BlinkPhase += Hz * Dt;
		const float S = 0.5f + 0.5f * FMath::Sin(BlinkPhase * 2.f * PI);
		if (UStaticMeshComponent* B2 = Body.Get())
		{
			B2->SetVisibility(S > 0.35f);   // 明滅（見えたり消えたり = 点滅の文法）
		}
		if (FuseT >= V63::SMTX_FuseSec)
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
		if (D <= SMTX_RadiusM * V63::SMTX_BlastMul)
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
			       *P->GetName(), D, SMTX_RadiusM * V63::SMTX_BlastMul, bSelf ? TEXT("・**自爆**") : TEXT(""));
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SMTX] 爆発 着地 (%.0f, %.0f, z%.0fcm / 地面 %.0fcm) 滞空実測 %.2fs（予測比）"
	            " 転倒 %d 機（PE/Guardian/王は無効）"),
	       C.X / M2CM, C.Y / M2CM, C.Z, GroundZCm, FlightT, NFlip);
	Destroy();
}
