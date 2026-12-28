#include "XGearCCMovement.h"
#include "XGearCCWall.h"   // 節の並び（LatRuns）
#include "XGearGTProbe.h"
#include "XGearCCTuning.h"
#include "XGearCCSimStat.h"   // 🔴 完成フェーズ 段 1: 刻みの計器（時刻を読むのは向こうだけ）
#include "XGearCCNet.h"       // 🔴 段 2: 網で配る姿
#include "XGearCCExt.h"       // 🔴 段 2: 落とし口の表（落ち始めの刻みで中心を入れる）
#include "XGearCCStake.h"     // 🔴 RI1 段 2: スローフィールドの杭（網と同じ表・引数と表しか読まない = N-3）
#include "Components/PrimitiveComponent.h"
#include "Misc/ScopeExit.h"
#include "GameFramework/Actor.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

#include "HAL/IConsoleManager.h"

using namespace XGearCC;

// ---- 乗り味のノブ（-1 = XGearCCTuning の値）。確認部屋で Ric が動かす ----
static float GXGearCCGrip = -1.f;
static FAutoConsoleVariableRef CVarXGearCCGrip(TEXT("xgear.CCGrip"), GXGearCCGrip,
	TEXT("CC 舵: 横すべりの収まる速さ 1/s（-1 = 既定 3 / 大きいほど滑らない）"));
static float GXGearCCRudderLag = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderLag(TEXT("xgear.CCRudderLag"), GXGearCCRudderLag,
	TEXT("CC 舵: 舵の遅れ s（-1 = 既定 0.25）"));
static float GXGearCCRudderKV = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderKV(TEXT("xgear.CCRudderKV"), GXGearCCRudderKV,
	TEXT("CC 舵: 最高速で舵の利きが (1 − これ) 倍（-1 = 既定 0.45）"));
static float GXGearCCRudderVRef = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderVRef(TEXT("xgear.CCRudderVRef"), GXGearCCRudderVRef,
	TEXT("CC 舵: これ未満の速さでは舵の利きが速さに比例 m/s（-1 = 既定 3 / 0 = 止まっていても曲がれる = 戦車）"));
// ---- 坂（C-2N-B）----
static int32 GXGearCCGroundFollow = 1;
static FAutoConsoleVariableRef CVarXGearCCGroundFollow(TEXT("xgear.CCGroundFollow"), GXGearCCGroundFollow,
	TEXT("CC 床: 1 = 動いた後の位置で船体の足元 3×3 点を読み、いちばん高い床 + 浮き に置く・床に近い面は壁に数えない（既定）/ 0 = 真下 1 本（C-2 の作り = 陰性対照）"));
static float GXGearCCHover = -1.f;
static FAutoConsoleVariableRef CVarXGearCCHover(TEXT("xgear.CCHover"), GXGearCCHover,
	TEXT("CC 床: 浮きの高さ m（-1 = 既定 0.15）"));
static float GXGearCCStepMax = -1.f;
static FAutoConsoleVariableRef CVarXGearCCStepMax(TEXT("xgear.CCStepMax"), GXGearCCStepMax,
	TEXT("CC 床: 足元の標本を床に数える上限 = 中心の床 + これ m（-1 = 既定 0.6。遮蔽の天板 1.8m・柵は数えない）"));
static float CCStepMaxCm() { return (GXGearCCStepMax >= 0.f ? GXGearCCStepMax : 0.6f) * M2Cm; }
// 🔴 C-2P（Ric 2026-11-15・docs/83 D6 = 落とし口と鎖の筒）: 足元の床が今の高さより CCFallMin m より下 = 1 刻みで置き直さず、重力で落ちる。
//    坂（7.9°）の 1 刻みの下がりは 3.5cm = 掛からない。0 = 前の作り（下 50m の内の床へ 1 刻みで置き直す）
static int32 GXGearCCFall = 1;
static FAutoConsoleVariableRef CVarXGearCCFall(TEXT("xgear.CCFall"), GXGearCCFall,
	TEXT("CC 床: 1 = 足元の床が今より xgear.CCFallMin m 以上 下のとき重力で落ちる（既定・落とし口）/ 0 = 前の作り（1 刻みで下の床へ置き直す）"));
static float GXGearCCFallMin = 1.0f;
// 🔴 C-4H 段 3（Ric 2026-11-17・自由落下）: 宙の決まり。0 = 今の作り（宙でも地上の式 = 推す・曲がる・ブースト）/ 1 = 自由落下（宙では推さない・曲がらない・ブーストしない。
//    縁を越えたときの水平の速さのまま落ちる・向きの回りは 0.15 秒で止まる）。🔴 測る版 = 既定 0（入り方の行列で決める）
// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 運動の固定の刻み。0 = 前のまま（可変 = フレームを最大 20 ms に等分）= 前後の比べと陰性対照
static float GXGearCCSimHz = -1.f;
static FAutoConsoleVariableRef CVarXGearCCSimHz(TEXT("xgear.CCSimHz"), GXGearCCSimHz,
	TEXT("CC 完成フェーズ: 運動の固定の刻み /s（-1 = 既定 120 / 0 = 前のまま = 可変）。描画は刻みの間を補間する"));
float UXGearCCMovement::SimHz() { return (GXGearCCSimHz < 0.f) ? XGearCC::SimHzDefault : GXGearCCSimHz; }
static int32 GXGearCCAirSupport = 1;   // 🔴 段 3 の既定
static FAutoConsoleVariableRef CVarXGearCCAirSupport(TEXT("xgear.CCAirSupport"), GXGearCCAirSupport,
	TEXT("CC 宙の定義（C-4H 段 3）: 1 = 降下の途中でも、下へ進めずに支えられている間は宙ではない（重力と降下の秒を止め・地上の式で推す・曲がる）/ 0 = 降下の途中はずっと宙"));
static float GXGearCCWedgeSlide = 4.f;   // 🔴 段 3 の追い（2026-11-17・盤面 B 全段 run1 の 39/45 = 縁に埋まって浮いたまま 7 秒）
static FAutoConsoleVariableRef CVarXGearCCWedgeSlide(TEXT("xgear.CCWedgeSlide"), GXGearCCWedgeSlide,
	TEXT("CC 段 3: 降下の途中で挟まった（0.25 秒 2cm 未満 = 縁に埋まって浮いたまま）ら、当たりを掃かずに落とし口の中心へ水平に滑らせる m/s（既定 4 / 0 = 前の作り = 水平の速さを 0 にするだけ）"));
float UXGearCCMovement::WedgeSlideMps() { return GXGearCCWedgeSlide; }
static float GXGearCCTipMps = 3.f;
static FAutoConsoleVariableRef CVarXGearCCTipMps(TEXT("xgear.CCTipMps"), GXGearCCTipMps,
	TEXT("CC 縁へ滑り落ちる（C-4H 段 3）: 降下の途中で中心が穴の上なのに縁に支えられているとき、縁から穴へ向かう水平の速さの下限 m/s（既定 3・0 = しない）"));
static int32 GXGearCCAirRule = 1;   // 🔴 段 3 の既定（宙 = 自由落下）
static FAutoConsoleVariableRef CVarXGearCCAirRule(TEXT("xgear.CCAirRule"), GXGearCCAirRule,
	TEXT("CC 宙の決まり（C-4H 段 3）: 0 = 宙でも地上の式 / 1 = 自由落下（宙では推さない・曲がらない・ブーストしない = 縁を越えたときの水平の速さのまま）"));
// 🔴 C-2P（Ric 2026-11-15・docs/78 §5c.4）: 縁の落下止め（見えない箱 = タグ CC_FENCE）に当たったときの止まり方。
//    条件 =「止まり方が急でないこと（縁に沿って滑る）」。壁（遮蔽・胸壁 = 見える物）は前のまま（擦る = WallScrub）。
//    xgear.CCEdgeScrub = 縁で失う速さの割合（既定 0 = 擦らない / −1 = 壁と同じ 0.35）・xgear.CCEdgeAlign = 機首を縁に沿う向きへ寄せる速さ 1/s（既定 4・0 = 寄せない）
static float GXGearCCEdgeScrub = 0.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeScrub(TEXT("xgear.CCEdgeScrub"), GXGearCCEdgeScrub,
	TEXT("CC 縁の落下止め: 当たったときに失う速さの割合（既定 0 = 擦らない・-1 = 壁と同じ）"));
static float GXGearCCEdgeAlign = 4.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeAlign(TEXT("xgear.CCEdgeAlign"), GXGearCCEdgeAlign,
	TEXT("CC 縁の落下止め: 押し付けている間、機首を縁に沿う向きへ寄せる速さ 1/s（既定 4 = 0.25 秒で 63%・0 = 寄せない）"));
static FAutoConsoleVariableRef CVarXGearCCFallMin(TEXT("xgear.CCFallMin"), GXGearCCFallMin, TEXT("CC 床: 落下に切り替わる段差 m（既定 1.0）"));
static int32 GXGearCCWallLog = 0;
static FAutoConsoleVariableRef CVarXGearCCWallLog(TEXT("xgear.CCWallLog"), GXGearCCWallLog, TEXT("CC instrument: 1 = log every wall hit (position, what was hit, normal). Default 0"));
static int32 WallLogN = 0;
static int32 GXGearCCDropEdgeHold = 2;
static FAutoConsoleVariableRef CVarXGearCCDropEdgeHold(TEXT("xgear.CCDropEdgeHold"), GXGearCCDropEdgeHold,
	TEXT("CC 床: 落とし口の縁で高さを保つ（既定 1）。足元の標本の一部が 1m 以上 下の床（穴の底）を見ている間、その標本には残りの標本の面の高さを置く。0 = 前の作り（坂の上の穴の縁で 1 刻み沈む = 陰性対照）。🔴 C-4H: 2 = 既定 = 急な面（鎖の筒の壁）に当たった標本・何にも当たらない標本にも置く / 1 = C-2P の作り（穴の底が見えた標本だけ）"));
bool UXGearCCMovement::GroundFollowOn() { return GXGearCCGroundFollow != 0; }
int32 UXGearCCMovement::AirRule() { return GXGearCCAirRule; }
int32 UXGearCCMovement::AirSupport() { return GXGearCCAirSupport; }
void UXGearCCMovement::BeginFall(const FVector& Cur, float YawDeg)
{
	if (bDropping) { return; }
	bDropping = true;
	DropStartZCm = Cur.Z;
	DropT = 0.f;
	++FallStarts;
	FallStartSeq = ++EvSeq;
	FallStartPosCm = Cur;
	FallStartVelCm = FVector(Velocity.X, Velocity.Y, 0.f);
	FallStartYawDeg = YawDeg;
	FallWallHits = 0;
	FallWallWhat.Reset();
	FallBlockedSub = 0;
	FallBlockWhat.Reset();
	bFallSupported = false;
	bFallTipping = false;
	FallTipSub = 0;
	WedgeRefPos = Cur;
	WedgeT = 0.f;
	bWedgeSlide = false;
	// 🔴 段 2（監査 ④・R-4）: 落とし口の中心は刻みの中で入れる（前は機体のフレームの記録の関数 = 踏み直しの途中で外れた）。式は前と同じ
	{
		FVector2D HC = FVector2D::ZeroVector;
		float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;
		const int32 HI = XGearCCExt::HatchAt(FVector2D(Cur.X / 100.f, -Cur.Y / 100.f), 1.0f);
		bFallHatchKnown = (HI >= 0) && XGearCCExt::GetHatch(HI, HC, HZTop, HZFloor, HSize);
		if (bFallHatchKnown) { FallHatchCenterW = FVector(HC.X * 100.f, -HC.Y * 100.f, 0.f); }
	}
}
static FString CCHitWhat(const FHitResult& Hit)
{
	if (const AActor* HA = Hit.GetActor())
	{
		for (const FName& TagN : HA->Tags)
		{
			const FString TS = TagN.ToString();
			if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_")) || TS.StartsWith(TEXT("CCK_FENCE")) || TS == TEXT("CC_FENCE")) { return TS; }
		}
		return HA->GetName();
	}
	return TEXT("?");
}
float UXGearCCMovement::HoverCm() const { return (GXGearCCHover >= 0.f ? GXGearCCHover : HoverM) * M2Cm; }

// 🔴 C-4H: 既定は「挙動の組」の値（機体が書いた数）。cvar（0 以上）はその上書き = 確認部屋のノブ
float UXGearCCMovement::Grip() const { return GXGearCCGrip >= 0.f ? GXGearCCGrip : GripK; }
float UXGearCCMovement::Lag() const { return GXGearCCRudderLag >= 0.f ? FMath::Max(GXGearCCRudderLag, 0.01f) : FMath::Max(RudderLagS, 0.01f); }
float UXGearCCMovement::KV() const { return GXGearCCRudderKV >= 0.f ? GXGearCCRudderKV : RudderKVK; }
float UXGearCCMovement::VRef() const { return GXGearCCRudderVRef >= 0.f ? GXGearCCRudderVRef : RudderVRefMps; }

float UXGearCCMovement::BoostFrac() const
{
	if (!HasBoost()) { return 0.f; }
	return FMath::Clamp((FMath::Abs(FwdSpeedMps) - VMaxMps) / FMath::Max(BoostVMaxMps - VMaxMps, 0.1f), 0.f, 1.f);
}

float UXGearCCMovement::DesignTurnRadiusM(float SpeedMps, float CapMps, float* OutYawRateDeg) const
{
	// 舵いっぱいの定常の旋回 = 軌跡の半径（合計の速さ ÷ 舵の利き）。向きが先に回り、速度が遅れて付いてくる = 横すべりの定常は ω × 前後の速さ ÷ グリップ。
	// 合計の速さ（前後 + 横）が頭打ち（CapMps）を超えるぶんは前後の速さが落ちる → 前後の速さと舵の利きを繰り返しで解く
	const float G = FMath::Max(Grip(), 0.05f);
	float VF = FMath::Abs(SpeedMps), W = 0.f, VR = 0.f;
	for (int32 i = 0; i < 40; ++i)
	{
		W = FMath::DegreesToRadians(DesignYawRateDeg(VF));
		VR = W * VF / G;
		if (CapMps > 0.f && VF * VF + VR * VR > CapMps * CapMps * 1.0001f)
		{
			VF = 0.5f * (VF + CapMps / FMath::Sqrt(1.f + FMath::Square(W / G)));
		}
		else { break; }
	}
	if (OutYawRateDeg) { *OutYawRateDeg = FMath::RadiansToDegrees(W); }
	return FMath::Sqrt(VF * VF + VR * VR) / FMath::Max(W, 1e-4f);
}

float UXGearCCMovement::DesignYawRateDeg(float SpeedMps, bool bBrakeHeld) const
{
	// 舵いっぱい（舵 = 1）の舵の利き °/s。🔴 動き（StepOnce）もリグの「設計」もこの 1 か所を使う
	const float Spd = FMath::Abs(SpeedMps);
	const float VR = VRef();
	float Auth;
	if (bLegacy)
	{
		// 組 0 = C-4H の前の式そのもの
		Auth = (VR > 0.f ? FMath::Min(1.f, Spd / VR) : 1.f) * (1.f - KV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f)));
	}
	else
	{
		const float Low = (VR > 0.f) ? (StopK + (1.f - StopK) * FMath::Min(1.f, Spd / VR)) : 1.f;
		const float Hi = 1.f - KV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f));
		float Bst = 1.f;
		if (Spd > VMaxMps && BoostVMaxMps > VMaxMps + 0.01f)
		{
			Bst = FMath::Lerp(1.f, BoostTurnK, FMath::Clamp((Spd - VMaxMps) / (BoostVMaxMps - VMaxMps), 0.f, 1.f));
		}
		const float Brk = (bBrakeHeld && BrakeTurnK > 1.f) ? BrakeTurnK : 1.f;
		Auth = Low * Hi * Bst * Brk;
	}
	return Omega0Deg * Auth;
}

UXGearCCMovement::UXGearCCMovement()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearCCMovement::StopNow()
{
	Velocity = FVector::ZeroVector;
	ProtoBounceN = 0; ProtoReturnN = 0; bProtoPrevLock = false;   // 🔴 tune9 段 1（監査 s1 L9）: 置き直し = 型 1 の窓と前の Shift も 0 へ（型 0 では元から 0）
	++PlaceSerial;             // 🔴 段 2: 置き直しの番号（クライアントは控えを捨てて正解へ跳ぶ）
	SimAccum = 0.f;            // 🔴 置き直し = 余りと補間を捨てる（前の位置から滑って見えない）
	bSimPrevValid = false;
	YawRateDeg = 0.f;
	FwdSpeedMps = 0.f;
	SideSpeedMps = 0.f;
	Throttle = 0.f;
	Steer = 0.f;
	bAimSteer = false;
	SteerOut = 0.f;
	bBrake = false;
	bBoost = false;        // 🔴 C-4H: 置き直し = ブーストも切り、計器を満に戻す（リグの出発の条件を揃える）
	bFire = false;
	bSkillQ = false; bSkillE = false; bSkillF = false; bSkillAlt = false;
	bRdmUse = false; bRdmBuy = false; RdmItem = 0;
	if (bPanVOn) { bPrevPanV = true; }   // 🔴 RI1 段 5b A-1: 置き直し（出撃・復帰）= V を押していた事にする（離してから押し直すまで置かない = 規則の側の数え直しと同じ）。先読みが切の間は書かない（口 0 = 欄は 0 のまま）
	bBoosting = false;
	bBoostLock = false;
	BoostMeter = 1.f;
	BoostIdleT = 0.f;
	EnvMps = VMaxMps;
	FallVz = 0.f;          // 🔴 C-2P: 置き直し = 落ちている途中の速さも消す（消さないと置いた先で 1 刻み沈む）
	bDropping = false;
}

float UXGearCCMovement::GroundZ() const
{
	// 真下の床（cm）。自分の位置から下を見る = 当たらなければいまの高さを保つ
	const FVector From = UpdatedComponent->GetComponentLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCHover), false, GetOwner());
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0.f, 0.f, 5000.f), ECC_Visibility, Params))
	{
		return Hit.ImpactPoint.Z;
	}
	return From.Z - HalfHeightCm - HoverCm();
}

// 🔴 段 4 波 3: 飛行の床の読み（真下 30 m・動く物と結晶の壁は床に数えない）。静的な盤面だけを読む = 両側で同じ
bool UXGearCCMovement::FlyFloorBelow(const FVector& P, float YawDeg, float& OutZ) const
{
	if (bFlyTune) { return FlyWalkFloor(P, YawDeg, 5, OutZ); }   // 🔴 docs/78 §5z-15: 走れる面だけ
	// 🔴 地上の運動と同じ床の読み（SampleFloor = 足元 3 × 3 点）。9 点のうち 5 点以上が床 = 降りられる床
	//    前は物の種類の線 1 本 = 盤面の外の「床でない物」を床と読んで、降りた先で底なしに落ちた（台本 10 の 1 本目）
	const FFloor F = SampleFloor(P, YawDeg);
	if (F.NHit < 5 || F.Z > P.Z) { return false; }
	OutZ = F.Z;
	return true;
}

// 🔴 β F3 の続き（2026-11-26・監査役 J-2 = 組んだ下書きが既定になった = ハローの梁の当たりの箱が既定で有効）:
//    床の読み（Visibility の線）は箱（機体だけを止める・物の種類 Destructible）を抜ける = 梁の真下の道を「降りてよい床」と読む → 梁より上から降りると箱の上で降下が止まる
//    （自動の着地の降下には諦める道が無い = 動けなくなる）。降りる柱（今の高さ → 床）に梁の箱が在る点は「降りてよい床」に数えない。
//    形 = 機体の足跡がどの向きでも入る箱（半径 = 半長と半幅の対角 + 10 cm）・高さは機体の半高。物の種類 Destructible のうち印 CC_HALOCOL の箱だけ（カメラの柱は前のまま数えない）。
//    箱の当たりが無効（xgear.CCKitAsset で 2^27 を切）のときは何にも当たらない = 前と同じ。
//    🔴 切り替えの cvar は持たない（網の線 N-3 = 運動のファイルで cvar に触る所を増やさない）。陰性対照 = ビルド n0_build1（切り替えを持っていた版）の xgear.CCFlyOverhead 0 のラン
//       n0_j2neg（梁の箱の上 z 12.64 m で 34 秒以上 降りた 0）↔ n0_j2pos2（輪の外 r 84.7 m へ 3 秒で降りた 1）。戻す = git でこの関数と FlyClearAt の 1 行を外す
static bool XGearCCFlyBeamInColumn(const UWorld* W, const AActor* Self, const FVector& P, float FloorZCm, float HalfLenCm, float HalfWidCm, float HalfHeightCm, float MarginCm)
{
	if (!W) { return false; }
	const float Rh = FMath::Sqrt(HalfLenCm * HalfLenCm + HalfWidCm * HalfWidCm) + MarginCm;
	const float EndZ = FloorZCm + HalfHeightCm + 5.f;
	if (P.Z <= EndZ + 1.f) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_Destructible);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyBeam), false, Self);
	FHitResult H;
	if (!W->SweepSingleByObjectType(H, P, FVector(P.X, P.Y, EndZ), FQuat::Identity, Obj, FCollisionShape::MakeBox(FVector(Rh, Rh, HalfHeightCm)), Q)) { return false; }
	return H.GetActor() && H.GetActor()->ActorHasTag(TEXT("CC_HALOCOL"));
}

// 🔴 監査役の「判断できない 2」: 今の高さのまま、今の位置から候補の点までの水平の道に梁の箱が在るか（細い箱 = 半 30 cm・高さは機体の半高）。
//    機体が梁の側面に押し付けられていても、中心は箱から 1 m 以上離れている = 始点が箱に重ならない。輪は閉じている = 輪をまたぐ道は必ず箱を通る
static bool XGearCCFlyBeamOnPath(const UWorld* W, const AActor* Self, const FVector& From, const FVector2D& To, float HalfHeightCm)
{
	if (!W) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_Destructible);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyPath), false, Self);
	FHitResult H;
	if (!W->SweepSingleByObjectType(H, From, FVector(To.X, To.Y, From.Z), FQuat::Identity, Obj, FCollisionShape::MakeBox(FVector(30.f, 30.f, HalfHeightCm)), Q)) { return false; }
	return H.GetActor() && H.GetActor()->ActorHasTag(TEXT("CC_HALOCOL"));
}

bool UXGearCCMovement::FlyBeamPath(const FVector& From, const FVector2D& To) const { return XGearCCFlyBeamOnPath(GetWorld(), GetOwner(), From, To, HalfHeightCm); }

// 計器（台本 22 の走査）: その点の柱（今の高さ → 床）に梁の箱が在るか（余白 = 機体の足跡の対角 + MarginCm）
bool UXGearCCMovement::FlyBeamColumn(const FVector& P, float InFloorZCm, float MarginCm) const
{
	return XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), P, InFloorZCm, HalfLenCm, HalfWidCm, HalfHeightCm, MarginCm);
}

// ════ 🔴 docs/78 §5z-15・§5z-16（xgear.CCTune のビット 4）: 低空飛行と着地の直し ════
//   位置から決まる数だけ（時刻・cvar・自機かどうかを読まない = サーバーと予測が同じ判定）
float UXGearCCMovement::FlyHeightAtCm(const FVector& P) const
{
	const float D = float(FVector2D::Distance(FVector2D(P.X, P.Y), NoFlyCm));
	const float K = FMath::Clamp((D - FlyLowRCm) / FMath::Max(FlyLowBlendCm, 1.f), 0.f, 1.f);
	return FMath::Lerp(FlyLowHCm, XGearCC::Skill::FlyHeightM * 100.f, K * K * (3.f - 2.f * K));
}

bool UXGearCCMovement::FlyRingBlocked(const FVector2D& P) const
{
	const FVector2D D(P.X - NoFlyCm.X, P.Y - NoFlyCm.Y);
	const float R = float(D.Size());
	if (R <= FlyRingInCm || R >= FlyRingOutCm) { return false; }
	const float Ang = FMath::RadiansToDegrees(FMath::Atan2(FMath::Abs(float(D.Y)), FMath::Abs(float(D.X))));   // 0〜90°（入口 = 盤面の 0・90・180・270° = 世界の ±X・±Y）
	return FMath::Min(Ang, 90.f - Ang) > FlyRingHalfDeg;
}

bool UXGearCCMovement::FlyRingOnPath(const FVector2D& A, const FVector2D& B) const
{
	// 🔴 監査 2 軽い 1: 自動の着地の点へ向かう道が帯を横切ると、帯の縁で入力なしのまま止まる（最長 8 秒）= 横切る点は選ばない。1 m 刻み・始点は数えない（縁に戻された直後の丸めを拾わない）
	if (!bFlyTune) { return false; }
	const float L = float(FVector2D::Distance(A, B));
	const int32 N = FMath::Clamp(FMath::CeilToInt(L / 100.f), 1, 200);
	for (int32 i = 1; i <= N; ++i) { if (FlyRingBlocked(FMath::Lerp(A, B, float(i) / float(N)))) { return true; } }
	return false;
}

static bool XGearCCFlyWalkActor(const AActor* A)
{
	// 走れる面の類（建材の表の walk_classes）= 床の線が当たった物の印で見分ける
	static const FName Walk[5] = { FName(TEXT("CCK_CLS_ARENA")), FName(TEXT("CCK_CLS_ROAD")), FName(TEXT("CCK_CLS_PLAZA")), FName(TEXT("CCK_CLS_BASE_A")), FName(TEXT("CCK_CLS_BASE_B")) };
	if (!A) { return false; }
	for (const FName& T : A->Tags) { for (const FName& Wk : Walk) { if (T == Wk) { return true; } } }
	return false;
}

bool UXGearCCMovement::FlyWalkFloor(const FVector& P, float YawDeg, int32 MinHit, float& OutZ) const
{
	// 飛行の床 = 走れる面だけ。遮蔽・台座・柵・結晶の天板（線に写る物）は床に数えない = その上で高さが変わらない・その上に降りない
	const UWorld* W = GetWorld();
	if (!W) { return false; }
	const FVector Fwd = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCFlyWalk), false, GetOwner());
	const float Top = float(P.Z) + HalfHeightCm + 60.f;
	int32 N = 0;
	float ZMax = -1e9f, ZC = -1e9f;
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			const FVector Q = P + Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
			FHitResult H;
			if (!W->LineTraceSingleByChannel(H, FVector(Q.X, Q.Y, Top), FVector(Q.X, Q.Y, Top - 5000.f), ECC_Visibility, Params)) { continue; }
			if (H.ImpactNormal.Z < 0.5f || H.ImpactPoint.Z > P.Z || !XGearCCFlyWalkActor(H.GetActor())) { continue; }
			++N;
			ZMax = FMath::Max(ZMax, float(H.ImpactPoint.Z));
			if (i == 1 && j == 1) { ZC = float(H.ImpactPoint.Z); }
		}
	}
	if (N < MinHit) { return false; }
	OutZ = ZMax;   // 足元でいちばん高い走れる面 = 船体の高さ（坂で高い側が刺さらない = 地上の床の読みと同じ）
	return true;
}

// 🔴 監査 2 破-1: 降りる柱で数える物 = 盤面の物だけ（両側が同じ地図・同じ建て方から持つ）。追尾ドローン（サーバーが毎回り置く・クライアントには遅れて届く）・
//    カメラの柱（手元の見えの cvar で有効 / 無効・機体は止めない）・スキルの壁（配られてから建つ）は数えない = 前の確かめ（梁の箱だけ）と同じ線
static bool XGearCCFlyColBlocker(const FHitResult& H)
{
	const AActor* A = H.GetActor();
	if (!A) { return true; }
	if (XGearCCFlyWalkActor(A)) { return false; }
	if (A->ActorHasTag(TEXT("CC_HALOCOL"))) { return true; }
	if (A->ActorHasTag(TEXT("CCK_CAMPILLAR")) || A->ActorHasTag(TEXT("CCWall"))) { return false; }
	if (A->ActorHasTag(TEXT("CC_KIT"))) { return true; }
	return !(H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable);   // 盤面の印の無い動く物（追尾ドローンなど）は数えない
}

bool UXGearCCMovement::FlyColumnBlocked(const FVector& P, float InFloorZCm, float MarginCm) const
{
	// 降りる柱（今の高さ → 床 + 浮き + 半高）を、機体の足跡がどの向きでも入る箱で掃く。走れる面でない物（遮蔽の当たりだけの箱・柵・台座・梁の箱・壁）が在れば「降りられない」。
	//   🔴 原因（台本 28）: 前の確かめは梁の箱（印 CC_HALOCOL）だけ = 床の線に写らない遮蔽の箱の上を着地の点に選び、降下が箱の天板で 8 秒止まった
	UWorld* W = GetWorld();
	if (!W) { return false; }
	const float Rh = FMath::Sqrt(HalfLenCm * HalfLenCm + HalfWidCm * HalfWidCm) + MarginCm;
	const float EndZ = InFloorZCm + HoverCm() + HalfHeightCm + 6.f;
	if (P.Z <= EndZ + 1.f) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	Obj.AddObjectTypesToQuery(ECC_Destructible);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyCol), false, GetOwner());
	TArray<FHitResult> Hits;
	W->SweepMultiByObjectType(Hits, P, FVector(P.X, P.Y, EndZ), FQuat::Identity, Obj, FCollisionShape::MakeBox(FVector(Rh, Rh, HalfHeightCm)), Q);
	for (const FHitResult& H : Hits) { if (XGearCCFlyColBlocker(H)) { return true; } }
	return false;
}

bool UXGearCCMovement::FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const
{
	if (bFlyTune)
	{
		// 🔴 docs/78 §5z-15: 走れる面だけ 9 点 + 前後左右 3 m も走れる面 + 降りる柱に物が無い
		float Zc = 0.f;
		if (!FlyWalkFloor(P, YawDeg, 9, Zc)) { return false; }
		static const float OffT[4][2] = { { 300.f, 0.f }, { -300.f, 0.f }, { 0.f, 300.f }, { 0.f, -300.f } };
		for (int32 i = 0; i < 4; ++i)
		{
			float Zo = 0.f;
			if (!FlyWalkFloor(P + FVector(OffT[i][0], OffT[i][1], 0.f), YawDeg, 5, Zo) || FMath::Abs(Zo - Zc) > 60.f) { return false; }
		}
		if (FlyColumnBlocked(P, Zc, FlyBeamMarginCm)) { return false; }
		if (XGearCCExt::HatchAt(FVector2D(P.X / 100.f, -P.Y / 100.f), 2.5f) >= 0) { return false; }   // 🔴 監査 2 判断できない 2: 落とし口（外接円 + 2.5 m）の上へは降りない（前は 45 m の円が覆っていた）
		OutZ = Zc;
		return true;
	}
	// その点の足元 9 点が全部床 + 前後左右 3 m の 4 点も床で、高さの差が 0.6 m の内
	const FFloor F = SampleFloor(P, YawDeg);
	if (F.NHit < 9 || F.Z > P.Z) { return false; }
	static const float Off[4][2] = { { 300.f, 0.f }, { -300.f, 0.f }, { 0.f, 300.f }, { 0.f, -300.f } };
	for (int32 i = 0; i < 4; ++i)
	{
		const FFloor G = SampleFloor(P + FVector(Off[i][0], Off[i][1], 0.f), YawDeg);
		if (G.NHit < 5 || FMath::Abs(G.Z - F.Z) > 60.f) { return false; }
	}
	if (XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), P, F.Z, HalfLenCm, HalfWidCm, HalfHeightCm, FlyBeamMarginCm)) { return false; }   // 🔴 監査役 J-2: 降りる柱に梁の箱
	OutZ = F.Z;
	return true;
}

bool UXGearCCMovement::FlyPointAllowed(const FVector2D& P) const
{
	// 降りに行ってよい点: コアの円の外・盤面の境界の内・敵の拠点の区画の外
	if (bFlyTune && FlyRingBlocked(P)) { return false; }   // 🔴 docs/78 §5z-16: 結晶の輪の帯（入口の外）へは降りに行かない
	if (bFlyTune && XGearCCExt::HatchAt(FVector2D(P.X / 100.f, -P.Y / 100.f), 2.5f) >= 0) { return false; }   // 🔴 監査 2: 落とし口の上へは降りに行かない
	if (bNoFlyOn && FVector2D::DistSquared(P, NoFlyCm) < NoFlyRCm * NoFlyRCm) { return false; }
	if (bBoundsOn && (P.X < BoundsMinCm.X || P.X > BoundsMaxCm.X || P.Y < BoundsMinCm.Y || P.Y > BoundsMaxCm.Y)) { return false; }
	if (XGearCCExt::InBridgeFall(P, 300.f)) { return false; }   // 橋（倒れてくる先・橋の上）へは降りに行かない
	if (bZonesOn)
	{
		for (int32 Zi = 0; Zi < NEnemyBase && Zi < 2; ++Zi) { if (FVector2D::DistSquared(P, EnemyBaseCm[Zi]) < FMath::Square(EnemyBaseRCm + 300.f)) { return false; } }
	}
	return true;
}

bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const
{
	// 🔴 監査 段 4 波 3 の B-1: 確かめの順 = 狙った面（床・動く物でない・壁でない）→ 距離 40 m → 余白（無ければ周り 4 m の 8 点）→ 行ってよい点。全部を通った点だけ返す
	const UWorld* W = GetWorld();
	if (!W) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyAim), false, GetOwner());
	const FVector Eye = From + FVector(0.f, 0.f, 30.f), Dir = FRotator(FirePitchDeg, FireYawDeg, 0.f).Vector();
	FHitResult H;
	if (!W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 12000.f, Obj, Q)) { return false; }
	if (H.ImpactNormal.Z < 0.5f) { return false; }   // 壁の面は指せない
	if (H.GetActor() && H.GetActor()->ActorHasTag(TEXT("CCWall"))) { return false; }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }
	const FVector2D Pt(H.ImpactPoint.X, H.ImpactPoint.Y);
	if (FVector2D::Distance(Pt, FVector2D(From.X, From.Y)) > XGearCC::Skill::FlyDesignateM * 100.f) { return false; }
	float Zc = 0.f;
	if (FlyPointAllowed(Pt) && !FlyRingOnPath(FVector2D(From.X, From.Y), Pt) && FlyClearAt(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc)) { Out = Pt; return true; }
	for (int32 k = 0; k < 8; ++k)
	{
		const float A = 6.2831853f * float(k) / 8.f;
		const FVector2D Q2(Pt.X + FMath::Cos(A) * 400.f, Pt.Y + FMath::Sin(A) * 400.f);
		if (FVector2D::Distance(Q2, FVector2D(From.X, From.Y)) > XGearCC::Skill::FlyDesignateM * 100.f) { continue; }
		if (FlyPointAllowed(Q2) && !FlyRingOnPath(FVector2D(From.X, From.Y), Q2) && FlyClearAt(FVector(Q2.X, Q2.Y, From.Z), 0.f, Zc)) { Out = Q2; return true; }
	}
	return false;
}

bool UXGearCCMovement::FlyFindLanding(const FVector& From, FVector2D& Out) const
{
	// 近い輪から順に 16 方向（5 m 刻み・80 m まで）。最初に「行ってよい・余白の在る床」が在った点
	for (int32 r = 1; r <= 16; ++r)
	{
		for (int32 k = 0; k < 16; ++k)
		{
			const float A = 6.2831853f * float(k) / 16.f;
			const FVector P(From.X + FMath::Cos(A) * float(r) * 500.f, From.Y + FMath::Sin(A) * float(r) * 500.f, From.Z);
			if (!FlyPointAllowed(FVector2D(P.X, P.Y))) { continue; }
			if (XGearCCFlyBeamOnPath(GetWorld(), GetOwner(), From, FVector2D(P.X, P.Y), HalfHeightCm)) { continue; }   // 🔴 監査役の「判断できない 2」: 今の高さの水平の道が梁の箱を横切る点は選ばない
			if (FlyRingOnPath(FVector2D(From.X, From.Y), FVector2D(P.X, P.Y))) { continue; }   // 🔴 監査 2 軽い 1: 道が輪の帯を横切る点は選ばない
			float Z = 0.f;
			if (FlyClearAt(P, 0.f, Z)) { Out = FVector2D(P.X, P.Y); return true; }
		}
	}
	return false;
}

UXGearCCMovement::FFloor UXGearCCMovement::SampleFloor(const FVector& C, float YawDeg) const
{
	// 船体の足元 3 × 3 点（前後 = ±半長・左右 = ±半幅）で真下の床を読む。
	//   中心の床を基準に、基準 + StepMax より高い標本（遮蔽の天板・柵）は床に数えない。基準 − StepMax より低い標本（縁の外の空洞）は面の当てはめに使わない。
	//   いちばん高い床 = 船体の高さ（坂の付け根で前の角が刺さらない）。面 = 前後の列・左右の列の高さの差から。
	FFloor Out;
	const FVector Fwd = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCFloor), false, GetOwner());
	const float Top = C.Z + HalfHeightCm + 60.f;   // 船体の上 + 0.6m から下を見る（頭上の水道橋 z 10m には届かない）
	float Z[3][3];
	bool Ok[3][3];
	float ZRaw[3][3];      // 🔴 C-4H: 面の向きに依らず、当たった高さ（当たらなければ −1e9）
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			const FVector P = C + Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
			FHitResult H;
			const bool bAny = GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Top), FVector(P.X, P.Y, Top - 5000.f),
			                                                       ECC_Visibility, Params);
			Ok[i][j] = bAny && H.ImpactNormal.Z >= 0.5f;
			Z[i][j] = Ok[i][j] ? float(H.ImpactPoint.Z) : -1e9f;
			ZRaw[i][j] = bAny ? float(H.ImpactPoint.Z) : -1e9f;
		}
	}
	const float Step = CCStepMaxCm();
	const float Ref = Ok[1][1] ? Z[1][1] : (C.Z - HalfHeightCm - HoverCm());
	// 🔴 段 3: 縁（支え）の標本 = 中心の床より高く（中心の床 + StepMax より上）、船体の中心より低い床（穴の縁の床板）。向き = 縁から中心へ
	{
		FVector Sum = FVector::ZeroVector;
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (Ok[i][j] && Z[i][j] > Ref + Step && Z[i][j] <= C.Z)
				{
					Sum -= Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
					++Out.NRim;
				}
			}
		}
		Out.RimDirW = FVector(Sum.X, Sum.Y, 0.f).GetSafeNormal();
	}
	float MaxZ = -1e9f;
	float RowSum[3] = { 0.f, 0.f, 0.f }, ColSum[3] = { 0.f, 0.f, 0.f };
	int32 RowN[3] = { 0, 0, 0 }, ColN[3] = { 0, 0, 0 };
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			if (!Ok[i][j] || Z[i][j] > Ref + Step)
			{
				continue;                                   // 床が無い・高すぎる（遮蔽の天板・柵）
			}
			if (Z[i][j] >= Ref - Step)
			{
				MaxZ = FMath::Max(MaxZ, Z[i][j]);
				RowSum[i] += Z[i][j]; ++RowN[i];
				ColSum[j] += Z[i][j]; ++ColN[j];
				++Out.NHit;
			}
		}
	}
	if (Out.NHit == 0)
	{
		return Out;
	}
	Out.Z = MaxZ;
	auto Slope = [](const float* S, const int32* N, float Half) -> float
	{
		// 前（2）− 後（0）。片方が無ければ中（1）との差を半分の距離で
		if (N[2] > 0 && N[0] > 0) { return (S[2] / N[2] - S[0] / N[0]) / (2.f * Half); }
		if (N[2] > 0 && N[1] > 0) { return (S[2] / N[2] - S[1] / N[1]) / Half; }
		if (N[1] > 0 && N[0] > 0) { return (S[1] / N[1] - S[0] / N[0]) / Half; }
		return 0.f;
	};
	const float dL = Slope(RowSum, RowN, FMath::Max(HalfLenCm, 1.f));
	const float dW = Slope(ColSum, ColN, FMath::Max(HalfWidCm, 1.f));
	Out.N = (FVector::UpVector - Fwd * dL - Right * dW).GetSafeNormal();
	// 🔴 C-2P: 落とし口の縁（坂の上）。前の列が穴の上へ出ると「いちばん高い床」が前の列 → 中の列へ替わり、1 刻みで 半長 × 傾き ぶん沈む
	//    （葉の先 3.8° で 10.6cm = 継ぎ目の超過 4.4cm・落ちる直前の 1 刻み = 実走 slope2b）。穴の上の標本（当たりはあるが落下の段差より下）には
	//    残った標本から当てはめた面の高さを置く = 中心が穴に掛かるまで同じ高さで進む
	if (GXGearCCDropEdgeHold != 0 && (Ok[1][1] || GXGearCCDropEdgeHold >= 2))
	{
		const float Deep = FMath::Max(GXGearCCFallMin, 0.2f) * 100.f;
		// 床に数えた標本を通る面 z = a + b·x + c·y の最小二乗（x = 前後 cm・y = 左右 cm・z = 基準からの高さ）。
		//   列の平均の差（dL・dW）は、標本が左右で片寄って欠けるとずれる（穴へ斜めに入るとき = 実走 slope13a の 3.3cm）
		double Sn = 0, Sx = 0, Sy = 0, Sz = 0, Sxx = 0, Syy = 0, Sxy = 0, Sxz = 0, Syz = 0;
		bool bAnyDeep = false;
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (!Ok[i][j]) { continue; }
				if (Z[i][j] <= Ref + Step && Z[i][j] >= Ref - Step)
				{
					const double X = double(i - 1) * HalfLenCm, Y = double(j - 1) * HalfWidCm, Zr = double(Z[i][j] - Ref);
					Sn += 1; Sx += X; Sy += Y; Sz += Zr; Sxx += X * X; Syy += Y * Y; Sxy += X * Y; Sxz += X * Zr; Syz += Y * Zr;
				}
				else if (Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep) { bAnyDeep = true; }
			}
		}
		// 🔴 C-4H（xgear.CCDropEdgeHold 2）: 床でも穴でもない標本（急な面に当たった・何にも当たらない）で、当たった高さが落下の段差より下 = 穴の上の標本と同じに扱う
		auto IsHole = [&](int32 i, int32 j) -> bool
		{
			if (Ok[i][j]) { return Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep; }
			return GXGearCCDropEdgeHold >= 2 && ZRaw[i][j] < Ref - Deep;
		};
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (!Ok[i][j] && IsHole(i, j)) { bAnyDeep = true; }
			}
		}
		if (bAnyDeep)
		{
			const double D = Sn * (Sxx * Syy - Sxy * Sxy) - Sx * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Sxy - Sxx * Sy);
			const bool bFit = (Sn >= 3) && FMath::Abs(D) > 1e-6 * (Sn * Sxx * Syy + 1.0);
			double Pa = 0, Pb = 0, Pc = 0;
			if (bFit)
			{
				Pa = (Sz * (Sxx * Syy - Sxy * Sxy) - Sx * (Sxz * Syy - Sxy * Syz) + Sy * (Sxz * Sxy - Sxx * Syz)) / D;
				Pb = (Sn * (Sxz * Syy - Sxy * Syz) - Sz * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Syz - Sxz * Sy)) / D;
				Pc = (Sn * (Sxx * Syz - Sxz * Sxy) - Sx * (Sx * Syz - Sxz * Sy) + Sz * (Sx * Sxy - Sxx * Sy)) / D;
			}
			for (int32 i = 0; i < 3; ++i)
			{
				for (int32 j = 0; j < 3; ++j)
				{
					if (IsHole(i, j))
					{
						const float X = float(i - 1) * HalfLenCm, Y = float(j - 1) * HalfWidCm;
						if (!bFit && !Ok[1][1]) { continue; }   // 面が決まらず中心も床でない = 置かない
						const float Est = bFit ? float(double(Ref) + Pa + Pb * X + Pc * Y) : (Z[1][1] + X * dL + Y * dW);
						if (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }
					}
				}
			}
		}
	}
	return Out;
}

void UXGearCCMovement::TickComponent(float DeltaTime, ELevelTick TickType,
                                     FActorComponentTickFunction* ThisTickFunction)
{
	XGEAR_GT_SCOPE("CCMovement.TickComponent");
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!UpdatedComponent || ShouldSkipUpdate(DeltaTime) || DeltaTime <= 0.f)
	{
		return;
	}
	// 長い 1 フレーム（スクリーンショットの取得など）は小さな刻みに割って全部進める。時間を捨てない
	// （捨てると、同じ道のりの所要時間がフレームの長さで変わる = 計測が計器を測る）。上限 0.25 秒ぶん
	if (NetMode == ECCNetMode::ClientOwn)
	{
		// p248（C-352 の計器）: 自機の長いフレーム（12 刻み = 0.1 秒を越えた分の入力は作られない = サーバーから見ると入力が止まる）
		const float FrMs = DeltaTime * 1000.f;
		CliFrameMaxMs = FMath::Max(CliFrameMaxMs, FrMs);
		CliDiagClock += double(DeltaTime);
		if (FrMs > 50.f)
		{
			++CliFrameOver50;
			CliLastHitchAt = CliDiagClock; CliLastHitchMs = FrMs;   // 🔴 tune2: 戻しの行に「直前の長いフレーム」を出す
			if (CliHitchLogged < 80) { ++CliHitchLogged; UE_LOG(LogTemp, Warning, TEXT("[CC-NETQ] 自機の長いフレーム %d: %.0f ms ｜ 予測の時計 %.2f 秒・入力の番号 %u"), CliHitchLogged, FrMs, float(CliDiagClock), InSeq); }
		}
	}
	const float Total = FMath::Min(DeltaTime, 0.25f);
	const float Hz = SimHz();
	if (Hz > 0.f)
	{
		// 🔴 完成フェーズ 段 1: 固定の刻み。余りは次のフレームへ持ち越す（時間を捨てない）。描画は PrevSim → 今 を SimAlpha で補間
		FixedDt = 1.f / Hz;
		if (NetMode == ECCNetMode::ClientProxy) { SimAccum = 0.f; bSimPrevValid = false; return; }   // 🔴 段 2: クライアントの他機は刻まない（機体が届いた姿を置く）
		if (const int32 TestN = XGearCCSimStat::StateTestSteps()) { RunStateTest(TestN, XGearCCSimStat::StateTestNeg()); }   // 🔴 自己試験（既定 切）
		SimAccum += Total;
		ClkFrameDt = Total;   // 🔴 形 A d6: 時刻の手掛かり（ClkNowS）は前のフレームの値 = このフレームの長さを足して刻みの本当の時刻を出す（長いフレームで 1 フレーム分ずれて合わせ直しが 86 回出た）
		// 🔴 段 4: クライアントの自機は 1 フレームに 12 刻みまで（1 包みは入力 16 まで = 越えた分はサーバーに届かず、当て推量と食い違う）。越えた時間は捨てる
		const int32 MaxStep = (NetMode == ECCNetMode::ClientOwn) ? 12 : 60;
		const int32 WantStep = FMath::FloorToInt(SimAccum / FixedDt + 1e-4f);
		const int32 NStep = FMath::Min(MaxStep, WantStep);
		if (NetMode == ECCNetMode::ClientOwn && WantStep > MaxStep) { NetStepCapped += WantStep - MaxStep; SimAccum = float(NStep) * FixedDt; }
		for (int32 Sub = 0; Sub < NStep; ++Sub)
		{
			if (NetMode == ECCNetMode::ServerRemote)
			{
				const int32 Plan = ServerPlan();   // 🔴 段 2: 入力の列の使い方（待つ / 踏む / 追い付く）
				if (Plan == 0) { continue; }
				if (Plan == 2) { --Sub; }           // この刻みは踏み、もう 1 回ぶん回す
			}
			PrevSimPos = UpdatedComponent->GetComponentLocation();
			PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
			bSimPrevValid = true;
			FCCInput NetIn;
			if (NetMode == ECCNetMode::ClientOwn)
			{
				// 🔴 段 2: 自機の予測 = 刻みごとに入力を 1 つ（番号つき・丸めた値）→ 手元で踏む → 控える → 送る
				NetIn = Quantized(bScript ? ScriptInput(SimSteps - ScriptStep0) : MakeInput());
				NetIn.Seq = ++InSeq;
				ApplyInput(NetIn);
				Outbox.Add(NetIn);
			}
			else if (NetMode == ECCNetMode::ServerRemote) { ConsumeServerInput(); }
			else if (bBotIn) { ApplyInput(BotIn); }   // 🔴 段 5: bot（回す役が置いた入力）
			else if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }   // 🔴 台本（既定 切）= 入力は刻みの番号だけで決まる
			else { bStepReal = true; }   // 🔴 RI1 段 4（設計の監査 F-2）: 入力の列を通らない自機（スタンドアロン・リッスンの親）= 入力の欄はこのフレームのキー = 本物
			const int32 PushB4 = PushSteps;   // p229: この刻みで押されたか（診断だけ）
			WaveStepBack = FMath::Max(0, NStep - 1 - Sub);   // 🔴 §5t: このフレームの最後の刻み = 0
			AdvanceClk(WaveStepBack);   // 🔴 監査 β §5t 破-1: 刻みの時計
			{
				XGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）
				StepOnce(FixedDt);
			}
			WaveStepBack = 0;
			++SimSteps;
			if (SpdLogEvery > 0 && (SimSteps % SpdLogEvery) == 0) { LogSpdStep((NetMode == ECCNetMode::ClientOwn) ? NetIn.Seq : ((NetMode == ECCNetMode::ServerRemote) ? AckSeq : uint32(FMath::Max<int64>(0, SimSteps - ScriptStep0)))); }   // 🔴 tune9 段 1 の道具 ②（診断だけ）
			if (NetMode == ECCNetMode::ClientOwn)
			{
				FCCSaved& H = History.AddDefaulted_GetRef();
				H.Seq = NetIn.Seq; H.In = NetIn; H.bPush = (PushSteps != PushB4) ? 1 : 0;
				CaptureState(H.After);
				if (History.Num() > 360) { History.RemoveAt(0, History.Num() - 360); }   // 控え 3 秒分（= 下の CCNetHistoryMax）
				++NetOwnSteps;
			}
			if (bScript)
			{
				const int64 Rel = SimSteps - ScriptStep0;
				if (Rel % 600 == 0)
				{
					XGearCCSimStat::NoteScript(GetOwner() ? GetOwner()->GetName() : FString(TEXT("?")), Rel, UpdatedComponent->GetComponentLocation(),
					                           UpdatedComponent->GetComponentRotation().Yaw, float(Velocity.Size2D()) / 100.f);
				}
				if (Rel >= ((XGearCCSimStat::ScriptMode() >= 40) ? 12600 : 7200)) { bScript = false; ApplyInput(FCCInput()); }   /* 🔴 tune9 段 1: 台本 41 = 105 秒 */   // 60 秒ぶんで終わり
			}
		}
		SimAccum = FMath::Max(0.f, SimAccum - float(NStep) * FixedDt);
	}
	else
	{
		FixedDt = 0.f;
		SimAccum = 0.f;
		bSimPrevValid = false;
		const int32 NSub = FMath::Max(1, FMath::CeilToInt(Total / 0.02f));
		const float Dt = Total / float(NSub);
		for (int32 Sub = 0; Sub < NSub; ++Sub)
		{
			XGearCCSimStat::FStepScope CostScope;
			StepOnce(Dt);
		}
	}
	UpdateComponentVelocity();
}


// ════ 🔴 完成フェーズ 段 1（docs/86 §3-2・§3-3）: 入力と状態の構造体・出し入れ・自己試験・台本 ════
UXGearCCMovement::FCCInput UXGearCCMovement::MakeInput() const
{
	FCCInput In;
	In.Throttle = Throttle; In.Steer = Steer; In.bBrake = bBrake; In.bBoost = bBoost; In.bHeadingLock = bHeadingLock;
	In.bAimSteer = bAimSteer; In.AimWorldYawDeg = AimWorldYawDeg; In.AimSteerFullDeg = AimSteerFullDeg;
	In.bFire = bFire; In.FireYawDeg = FireYawDeg; In.FirePitchDeg = FirePitchDeg;
	In.bSkillQ = bSkillQ; In.bSkillE = bSkillE; In.bSkillF = bSkillF; In.bSkillAlt = bSkillAlt;
	In.bRdmUse = bRdmUse; In.bRdmBuy = bRdmBuy; In.RdmItem = RdmItem;
	return In;
}

void UXGearCCMovement::ApplyInput(const FCCInput& In)
{
	StepIn = In;   // 🔴 tune9 段 2 監査 s2b Lb1: 使った入力を控える（読むのは規則の分身だけ）
	Throttle = In.Throttle; Steer = In.Steer; bBrake = In.bBrake; bBoost = In.bBoost; bHeadingLock = In.bHeadingLock;
	bAimSteer = In.bAimSteer; AimWorldYawDeg = In.AimWorldYawDeg; AimSteerFullDeg = In.AimSteerFullDeg;
	bFire = In.bFire; FireYawDeg = In.FireYawDeg; FirePitchDeg = In.FirePitchDeg;
	bSkillQ = In.bSkillQ; bSkillE = In.bSkillE; bSkillF = In.bSkillF; bSkillAlt = In.bSkillAlt;
	bRdmUse = In.bRdmUse; bRdmBuy = In.bRdmBuy; RdmItem = In.RdmItem;
}

void UXGearCCMovement::CaptureState(FCCMoveState& Out) const
{
	Out.Pos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector;
	Out.Quat = UpdatedComponent ? UpdatedComponent->GetComponentQuat() : FQuat::Identity;
	Out.RelRot = UpdatedComponent ? UpdatedComponent->GetRelativeRotation() : FRotator::ZeroRotator;
	Out.Vel = Velocity;
#define XGEAR_CC_X(T, N) Out.N = N;
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
}

void UXGearCCMovement::RestoreState(const FCCMoveState& In)
{
	if (UpdatedComponent)
	{
		// 🔴 SetWorldLocationAndRotation は、今の値との差が 1e-4 以内だと置かない（エンジンの許容）= 小さな進みが戻らない（自己試験の 2 本目が名指しした）。
		//    根の部品なら相対の値を直に書いて変換を作り直す（1e-8 まで戻る）。親に付いている部品は前の口のまま
		if (UpdatedComponent->GetAttachParent() == nullptr)
		{
			UpdatedComponent->SetRelativeLocation_Direct(In.Pos);
			UpdatedComponent->SetRelativeRotation_Direct(In.RelRot);
			UpdatedComponent->UpdateComponentToWorld(EUpdateTransformFlags::None, ETeleportType::TeleportPhysics);
		}
		else
		{
			UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Quat, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
	Velocity = In.Vel;
#define XGEAR_CC_X(T, N) N = In.N;
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
}

namespace
{
	FString CCDesc(float V) { return FString::Printf(TEXT("%.6f"), V); }
	FString CCDesc(int32 V) { return FString::FromInt(V); }
	FString CCDesc(int64 V) { return FString::Printf(TEXT("%lld"), V); }
	FString CCDesc(bool V) { return V ? TEXT("1") : TEXT("0"); }
	FString CCDesc(const FVector& V) { return FString::Printf(TEXT("(%.4f, %.4f, %.4f)"), V.X, V.Y, V.Z); }
	FString CCDesc(const FString& V) { return V; }
	// 比べ: 離散の欄（数・旗・文字）は完全に一致 / 連続の欄は許す幅の内（エンジンの丸めは数えない・欄の戻し忘れは桁が違う）
	bool CCNear(float A, float B) { return FMath::Abs(A - B) <= 1e-3f + 1e-4f * FMath::Max(FMath::Abs(A), FMath::Abs(B)); }
	bool CCNear(int32 A, int32 B) { return A == B; }
	bool CCNear(int64 A, int64 B) { return A == B; }
	bool CCNear(bool A, bool B) { return A == B; }
	bool CCNear(const FVector& A, const FVector& B) { return FVector::Dist(A, B) <= 0.01 + 1e-6 * FMath::Max(A.Size(), B.Size()); }
	bool CCNear(const FString& A, const FString& B) { return A == B; }
}

bool UXGearCCMovement::StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy)
{
	if (FVector::Dist(A.Pos, B.Pos) > 0.01) { OutWhy = FString::Printf(TEXT("位置 %s ≠ %s（差 %.5f cm）"), *CCDesc(A.Pos), *CCDesc(B.Pos), FVector::Dist(A.Pos, B.Pos)); return false; }
	if (FMath::RadiansToDegrees(A.Quat.AngularDistance(B.Quat)) > 1e-3) { OutWhy = FString::Printf(TEXT("向き %.5f ≠ %.5f（差 %.3e°）"), A.Quat.Rotator().Yaw, B.Quat.Rotator().Yaw, FMath::RadiansToDegrees(A.Quat.AngularDistance(B.Quat))); return false; }
	if (FVector::Dist(A.Vel, B.Vel) > 0.05) { OutWhy = FString::Printf(TEXT("速度 %s ≠ %s"), *CCDesc(A.Vel), *CCDesc(B.Vel)); return false; }
#define XGEAR_CC_X(T, N) if (!CCNear(A.N, B.N)) { OutWhy = FString::Printf(TEXT("%s %s ≠ %s"), TEXT(#N), *CCDesc(A.N), *CCDesc(B.N)); return false; }
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
	return true;
}

void UXGearCCMovement::SimulateSteps(const TArray<FCCInput>& Ins)
{
	if (!UpdatedComponent) { return; }
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCInput& In : Ins)
	{
		ApplyInput(In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		AdvanceClk(0);   // 🔴 監査 β §5t 破-1
		StepOnce(Dt);
		++SimSteps;
	}
}

void UXGearCCMovement::RunStateTest(int32 N, bool bNegControl)
{
	if (!UpdatedComponent || N <= 0) { return; }
	FCCMoveState S0, S1, S2;
	CaptureState(S0);
	TArray<FCCInput> Ins;
	Ins.Init(MakeInput(), N);
	SimulateSteps(Ins);
	CaptureState(S1);
	RestoreState(S0);
	if (bNegControl) { YawRateDeg += 5.f; }   // 陰性対照: 戻し忘れた欄が 1 つ在る形（舵の利き）= 不一致が出なければ、この試験は見えていない
	SimulateSteps(Ins);
	CaptureState(S2);
	RestoreState(S0);
	FString Why;
	const bool bEq = StateEqual(S1, S2, Why);
	XGearCCSimStat::NoteStateTest(bEq, bEq ? FString() : FString::Printf(TEXT("%s ｜ %s"), GetOwner() ? *GetOwner()->GetName() : TEXT("?"), *Why),
	                              float(FVector::Dist(S1.Pos, S2.Pos)), float(FMath::RadiansToDegrees(S1.Quat.AngularDistance(S2.Quat))));
}

void UXGearCCMovement::BeginScript()
{
	StopNow();
	bScript = true;
	ScriptStep0 = SimSteps;
	XGearCCSimStat::NoteScript(GetOwner() ? GetOwner()->GetName() : FString(TEXT("?")), 0, UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector,
	                           UpdatedComponent ? UpdatedComponent->GetComponentRotation().Yaw : 0.f, 0.f);
}

UXGearCCMovement::FCCInput UXGearCCMovement::ScriptInput(int64 RelStep)
{
	// 刻みの番号だけで決まる入力: 2 秒ごとに 直進 → 右 → 直進 → 左・10〜15 秒はブースト・50 秒から止まる
	FCCInput In;
	const int64 Ph = (RelStep / 240) % 4;
	In.Throttle = (RelStep < 6000) ? 1.f : 0.f;
	In.Steer = (Ph == 1) ? 0.5f : ((Ph == 3) ? -0.5f : 0.f);
	In.bBoost = (RelStep >= 1200 && RelStep < 1800);
	In.bBrake = (RelStep >= 6000);
	if (XGearCCSimStat::ScriptMode() == 2)
	{
		// 台本 2: 舵は三角波（周期 96 刻み・±0.6）= 刻みごとに違う値・前後は 5 秒ごとに 0.5 秒ゆるめる = 欠けた入力を前の入力で埋めると外れる
		const int64 T = RelStep % 96;
		const float Tri = (T < 48) ? (float(T) / 24.f - 1.f) : (3.f - float(T) / 24.f);
		In.Steer = 0.6f * Tri;
		if (RelStep < 6000 && (RelStep % 600) >= 540) { In.Throttle = 0.3f; }
	}
	if (XGearCCSimStat::ScriptMode() == 41)
	{
		// 🔴 tune9 段 1 の道具 ③（網の試合の走行の測り）: 刻みの番号だけで決まる入力。置き直しはサーバーの道具 ①（xgear.CCNetPlace）が同じ番号の表で行う
		//   0〜599 = ブレーキ（置き直しの窓）/ 600〜2039 = Space だけ 12 秒（止まった所から加速 → 保つ）/ 2040〜2279 = ブレーキ
		//   2280 + 840 k（k = 0〜11 = 場面）: +0〜119 = ブレーキ（置き直しの窓）/ +120〜743 = キー 5.2 秒（k が偶数 = Space・奇数 = W）/ +744〜839 = ブレーキ
		FCCInput S;
		S.bBrake = true;
		if (RelStep >= 480 && RelStep < 600) { S.bBrake = false; }   // 1 秒の無操作 = 牛歩 2 m/s（Ric の「止まった所」）
		else if (RelStep >= 600 && RelStep < 2040) { S.bBrake = false; S.bBoost = true; }
		else if (RelStep >= 2280 && RelStep < 2280 + 840 * 12)
		{
			const int64 Kc = (RelStep - 2280) / 840, Oc = (RelStep - 2280) % 840;
			if (Oc >= 120 && Oc < 744) { S.bBrake = false; if ((Kc % 2) == 0) { S.bBoost = true; } else { S.Throttle = 1.f; } }
		}
		return S;
	}
	if (XGearCCSimStat::ScriptMode() == 42 || XGearCCSimStat::ScriptMode() == 43)
	{
		// 🔴 tune9 段 2（網の監査 s2 の判断できない 1・2）: 台本 42 = 落とし口の縁 / 43 = 巡回する分身。式は XGearCCSimStat（口はあちら）
		FCCInput S;
		XGearCCSimStat::ScriptSeqInput(XGearCCSimStat::ScriptMode(), RelStep, S.Throttle, S.Steer, S.bBoost, S.bBrake, S.bSkillQ);
		return S;
	}
	return In;
}

// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網の役・入力の列・予測と照合 ════
namespace
{
	constexpr int32 CCNetBufTarget = 4;    // サーバーの溜め（刻み = 33 ms）。入力は 2 つずつ 60 包み /s で届く = 包みの揺れ 1 つぶんを吸う
	constexpr int32 CCNetQueueMax = 12;    // これを越えたら古い方から捨てて追い付く（0.1 秒）
	constexpr int32 CCNetRepeatMax = 30;   // 来ない間、最後の入力をくり返す上限（0.25 秒）。その後は入力なし
	constexpr int32 CCNetSkipMax = 6;      // 列が空のとき、踏まずに待つ上限（50 ms）。越えたら当て推量で踏む
	constexpr int32 CCNetHighWater = 8;    // 列がこれを越えていて貸しが在れば、1 刻みに 2 つ使って追い付く
	constexpr int32 CCNetHistoryMax = 360; // 控え 3 秒分

	void CCApplyNet(UXGearCCMovement::FCCMoveState& B, const FXGearCCNetState& S)
	{
		if (S.ClkStep > 0) { B.ClkStep = S.ClkStep; }   // 🔴 監査 β §5t 破-1: 刻みの時計 = 正解の値
		B.OwnStopClk = S.OwnStopClk; B.OwnStopT0 = S.OwnStopT0;   // 🔴 監査 β §5t 破-A: 自分の壁の止め = 正解の値（サーバーが退けた時に手元の予測を残さない）
		B.StakeSlowClk = S.StakeSlowClk; B.StakeSlowPct = int32(S.StakeSlowPct);   // 🔴 RI1 段 2: 杭の減速の残り = 正解の値
		B.PanT = S.PanT; if (FMath::Abs(B.PanCdT - S.PanCdT) >= 0.3f) { B.PanCdT = S.PanCdT; }   /* 監査 5 軽い 2: 配る値は 0.25 秒刻み = 線の内なら手元の控えを残す */ B.PanOwnT = S.PanOwnT;   // 🔴 docs/78 §5z-17: 加速パネル = 正解の値（サーバーが退けた時に手元の予測を残さない）
		B.Pos = S.Pos;
		B.RelRot = FRotator(0.f, S.Yaw, 0.f);
		B.Quat = B.RelRot.Quaternion();
		B.Vel = S.Vel;
		B.YawRateDeg = S.YawRate;
		B.EnvMps = S.EnvMps;
		B.BoostMeter = S.BoostMeter;
		B.BoostIdleT = S.BoostIdleT;
		B.FallVz = S.FallVz;
		B.DropT = S.DropT;
		B.bBoosting = (S.Flags & 1) != 0;
		B.bBoostLock = (S.Flags & 2) != 0;
		B.bDropping = (S.Flags & 4) != 0;
		B.bFallSupported = (S.Flags & 8) != 0;
		B.bFallTipping = (S.Flags & 16) != 0;
		B.bWedgeSlide = (S.Flags & 32) != 0;
		B.bFrozen = (S.Flags & 64) != 0;
		B.bStun = (S.Flags & 128) != 0;
		B.bNoBoost = (S.Flags2 & 1) != 0;
		B.SpeedK = float(S.SpeedPct) / 100.f;
		B.bFlying = (S.Flags2 & 2) != 0;
		B.bAutoLand = (S.Flags2 & 4) != 0;
		B.bFlyDesc = (S.Flags2 & 8) != 0;
		B.bSilence = (S.Flags2 & 16) != 0;
		B.ExtVX = S.ExtVX; B.ExtVY = S.ExtVY; B.ExtT = S.ExtT; B.ExtT0 = S.ExtT0;
		B.DashT = S.DashT; B.DashCdT = S.DashCdT; B.DashDirX = S.DashDirX; B.DashDirY = S.DashDirY;
		B.FlyBaseZCm = S.FlyBaseZ; B.FlyEN = S.FlyEN; B.FlyGraceT = S.FlyGraceT; B.LandXCm = S.LandX; B.LandYCm = S.LandY; B.FlyAutoT = S.FlyAutoT;
		B.PanStock = int32(S.PanV & 3); B.bPrevPanV = (S.PanV & 4) != 0;   // 🔴 RI1 段 5b A-1: ポーチの加速パネルの数と前の刻みの V = 正解の値（先読みが切の間はサーバーが 0 を送る）
		B.ProtoBounceN = int32(S.PBounceN); B.ProtoReturnN = int32(S.PReturnN); B.bProtoPrevLock = (S.Flags2 & 32) != 0;   // 🔴 tune9 段 1（N-4）: 型 1 の窓と前の Shift = 正解の値（型 0 では 0 のまま）
	}
}

UXGearCCMovement::FCCInput UXGearCCMovement::Quantized(const FCCInput& In)
{
	FCCInput Q = In;
	Q.Throttle = float(FMath::RoundToInt(FMath::Clamp(In.Throttle, -1.f, 1.f) * 127.f)) / 127.f;
	Q.Steer = float(FMath::RoundToInt(FMath::Clamp(In.Steer, -1.f, 1.f) * 127.f)) / 127.f;
	Q.AimWorldYawDeg = float(FMath::RoundToInt(FRotator::ClampAxis(In.AimWorldYawDeg) / 360.f * 65536.f) & 0xFFFF) * (360.f / 65536.f);
	Q.AimSteerFullDeg = float(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255)) * 0.5f;
	Q.FireYawDeg = float(FMath::RoundToInt(FRotator::ClampAxis(In.FireYawDeg) / 360.f * 65536.f) & 0xFFFF) * (360.f / 65536.f);
	Q.FirePitchDeg = float(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000)) / 100.f;
	return Q;
}

void UXGearCCMovement::ResetNet()
{
	History.Reset();
	Outbox.Reset();
	InQueue.Reset();
	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0; SkipRun = 0; SkipDebt = 0; bGuess = false;
	ClkStep = 0;   // 🔴 監査 β §5t 破-1: 次の刻みで合わせ直す
	ClockRegen = 0; ClockAllow = 0; RebufferWait = 0; bExtraStep = false;
	bRebuffer = true;
	LastIn = FCCInput();
	RdmReset();   // 🔴 RI1 段 4（設計の監査 F-3）
}

void UXGearCCMovement::QueueServerInput(const FCCInput& In)
{
	if (In.Seq <= LastQueuedSeq) { ++NetDup; return; }   // 重ねて送られた分（欠けの補い）
	LastQueuedSeq = In.Seq;
	InQueue.Add(In);
	if (!bFirstInSeen)
	{
		// p248（C-352 の計器）: 最初の入力が届いた時、サーバーが当て推量でどこまで先へ進んでいたか（番号 ≤ 最後に使った番号 の入力は遅れとして捨てる）
		bFirstInSeen = true;
		UE_LOG(LogTemp, Warning, TEXT("[CC-NETQ] サーバー %s: 最初の入力が届いた = 番号 %u ｜ その時: 最後に使った番号 %u（= 当て推量で先へ進んだ刻み）・待った貸し %d / %d・始まりの溜めを待った刻み %d・くり返した刻み %lld・待った刻み %lld ｜ 最初の入力を待って入力なしで踏んだ刻み %lld（くり返した刻みの内）"),
		       GetOwner() ? *GetOwner()->GetName() : TEXT("?"), In.Seq, AckSeq, SkipDebt, CCNetQueueMax, RebufferWait, NetStarve, NetSkip, NetFirstHold);
	}
	if (InQueue.Num() > CCNetQueueMax)
	{
		const int32 N = InQueue.Num() - CCNetQueueMax;
		const uint32 DroppedTo = InQueue[N - 1].Seq;
		InQueue.RemoveAt(0, N);
		NetDropOver += N;
		if (AckSeq > 0 && DroppedTo > AckSeq) { AckSeq = DroppedTo; }   // 🔴 捨てた番号は時間を取らずに飛ばす（抜けとして埋めない）
	}
}

void UXGearCCMovement::ConsumeServerInput()
{
	// ServerPlan が「踏む」と決めた刻みだけ来る
	if (!bGuess && InQueue.Num() > 0 && AckSeq > 0 && InQueue[0].Seq > AckSeq + 1)
	{
		// 🔴 番号の抜け（包みが続けて欠けた）= その番号は前の入力で踏む（刻みの数を持ち主と合わせる）。30 刻みを越える抜けは時間を取らずに飛ばす（監査 B-1 c）
		if (RepSince < CCNetRepeatMax)
		{
			ApplyInput(LastIn);
			bStepReal = false;   // 🔴 RI1 段 4: 抜けを前の入力で埋めた刻み = 長押しに数えない
			bStepFill = true;    // 🔴 RI1 段 5b A-1: 埋めた刻み = V の押した瞬間を見ない
			++AckSeq;
			++RepSince;
			++NetGapFill;
			return;
		}
		AckSeq = InQueue[0].Seq - 1;
		++NetGapJump;
	}
	if (!bGuess && InQueue.Num() > 0)
	{
		const FCCInput In = InQueue[0];
		InQueue.RemoveAt(0);
		ApplyInput(In);
		bStepReal = true;   // 🔴 RI1 段 4: 持ち主が送った入力
		LastIn = In;
		AckSeq = In.Seq;
		RepSince = 0;
		++NetUsed;
		return;
	}
	bStepReal = false;   // 🔴 RI1 段 4: 当て推量・入力なしの刻み = 長押しに数えない
	bStepFill = true;    // 🔴 RI1 段 5b A-1: 当て推量の刻み = V の押した瞬間を見ない
	// 当て推量: 前の入力で踏み、番号も 1 つ進める（その番号が遅れて届いたら捨てる）。上限を越えたら入力なしで踏む（番号は進めない = 持ち主が戻ったら続きから）
	if (bNetFirstHold && AckSeq == 0) { FCCInput Z0; Z0.bBrake = (MoveKind == 1); ApplyInput(Z0); }   // 🔴 tune2: 最初の入力の前 = 番号は 0 のまま。🔴 tune9 段 1: 型 1 = 無入力は牛歩で進む = ブレーキで止めておく（予測の始まりの姿と合う・型 0 = 前のまま）
	else if (RepSince < CCNetRepeatMax) { ApplyInput(LastIn); ++AckSeq; }
	else { ApplyInput(FCCInput()); }
	if (RepSince < 255) { ++RepSince; }
	++NetStarve;
}

int32 UXGearCCMovement::ServerPlan()
{
	// 🔴 機体の時間 = サーバーの時間（± 貸し 12 刻み = 0.1 秒 + 遅い時計の許し 1 秒に 1 つ）。持ち主が入力を止めて待たせられる量 = 貸し 12 刻み + 許し（1 秒に 1 つ・貯め 2 まで）。
	//    p250 から、貸しが上限の間も許しが残っていれば 1 刻み待つ（許しで待った分は貸しに数えない = 追い付きで返らない）= 機体の刻みがサーバーの刻みより少なくなる量は 12 + 経過秒 まで（率 0.83%・監査 β P3b B-1）
	while (InQueue.Num() > 0 && InQueue[0].Seq <= AckSeq)   // 当て推量で済ませた番号が遅れて届いた
	{
		const int32 LateBy = int32(AckSeq - InQueue[0].Seq);   // p248（計器）: 何刻み遅れたか
		InQueue.RemoveAt(0); ++NetLate;
		++QwLate; QwLateSum += LateBy; QwLateMax = FMath::Max(QwLateMax, LateBy);
	}
	{ const int32 Qn = InQueue.Num(); ++QwN; QwSum += Qn; QwMin = FMath::Min(QwMin, Qn); QwMax = FMath::Max(QwMax, Qn); if (Qn == 0) { ++QwEmpty; } }   // p248（計器）: 列の深さ
	bGuess = false;
	const bool bWasExtra = bExtraStep;   // 直前の回が「追い付き」だった = この回は同じ刻みの枠の 2 つ目
	bExtraStep = false;
	if (!bWasExtra && ++ClockRegen >= 120) { ClockRegen = 0; if (ClockAllow < 2) { ++ClockAllow; } }
	// 🔴 tune2（docs/78 §5z-19）: 最初の入力がまだ 1 つも届いていない = 入力なしで踏むだけ。番号を進めない（前 = 当て推量で 30 進めて、最初の 30 個の入力を「遅れ」として捨てた = 出撃の直後に毎回 40〜70 cm 戻した）・
	//    溜めの待ち（1 秒）も貸しも使わない = 最初の入力が届いてから溜め直す
	if (bNetFirstHold && AckSeq == 0 && InQueue.Num() == 0) { bGuess = true; ++NetFirstHold; return 1; }
	if (bRebuffer)
	{
		if (InQueue.Num() < CCNetBufTarget && ++RebufferWait < 120) { return 0; }   // 始まり: 溜めの数に届くまで踏まない（上限 1 秒）
		bRebuffer = false;
	}
	if (InQueue.Num() > 0)
	{
		SkipRun = 0;
		GuessRun = 0;   // p248（計器）
		if (!bWasExtra && InQueue.Num() > CCNetHighWater && (SkipDebt > 0 || ClockAllow > 0))
		{
			if (SkipDebt > 0) { --SkipDebt; } else { --ClockAllow; }
			++NetCatchUp;
			bExtraStep = true;
			return 2;   // 1 刻みの枠に 1 つだけ追い付く
		}
		return 1;
	}
	if (SkipRun < CCNetSkipMax && SkipDebt < CCNetQueueMax)
	{
		++SkipRun;
		++SkipDebt;
		++NetSkip;
		++QwSkip;   // p248（計器）
		return 0;   // 列が空 = 踏まずに待つ（食い違いを作らない）。貸しが上限なら待たない
	}
	if (bNetWaitAllow && SkipRun < CCNetSkipMax && ClockAllow > 0)   // 口 = 設定の表（xgear.CCNetWaitAllow）を機体が書いた欄
	{
		// 🔴 p250（C-352）: 貸しが上限に張り付いた後も、遅い時計の許し（1 秒に 1 つ）の分だけは待つ = 当て推量 → 遅れて捨てる のくり返しで減った列の溜めが戻る。
		//    待てる合計 = 貸し 12 刻み + 1 秒に 1 刻み（前からの「遅い時計の許し」と同じ率・追い付きと同じ財布から払う）
		++SkipRun;
		--ClockAllow;
		++NetSkip;
		++QwSkip;
		++NetWaitAllow;
		return 0;
	}
	bGuess = true;
	++QwGuess; if (GuessRun++ == 0) { ++NetGuessRuns; } QwGuessRunMax = FMath::Max(QwGuessRunMax, GuessRun);   // p248（計器）
	return 1;
}

void UXGearCCMovement::AdoptNetFall(bool bMineDropping, const FXGearCCNetState& S)
{
	// 🔴 監査 B-2: 落ち始めの刻みが両側で食い違った（正解 = 降下中・控え = 降下していない）= 旗だけ上書きすると、落とし口の中心と見張りの欄が前の降下の物のまま。
	//    正解の位置から落ち始めと同じ式で作り直し、正解の欄を掛け直す
	if ((S.Flags & 4) == 0 || bMineDropping) { return; }
	bDropping = false;
	BeginFall(S.Pos, S.Yaw);
	FallVz = S.FallVz;
	DropT = S.DropT;
	bFallSupported = (S.Flags & 8) != 0;
	bFallTipping = (S.Flags & 16) != 0;
	bWedgeSlide = (S.Flags & 32) != 0;
	if (bWedgeSlide) { WedgeSlideZ0 = float(S.Pos.Z); }
}

void UXGearCCMovement::SnapToNet(const FXGearCCNetState& S)
{
	// 🔴 段 3: 跳ぶときも控えを捨てない = 番号が S.Seq より後の入力（サーバーがまだ使っていない物）を、正解の姿から踏み直す
	//    （前は全部捨てた → 復帰のたびに、飛んでいる途中の入力ぶんサーバーだけが先へ進み、約 1 m 戻された = 形 A・台本 3）
	if (!UpdatedComponent) { return; }
	TArray<FCCSaved> Rest;
	for (const FCCSaved& H : History) { if (H.Seq > S.Seq) { Rest.Add(H); } }
	const FCCInput Keep = MakeInput();
	FCCMoveState B;
	CaptureState(B);
	const bool bMineDropping = B.bDropping;
	const float PanCdBefore = B.PanCdT;   // 計器（監査 6）
	// 🔴 監査 6 破（N-4）: B は「今」= まだ認められていない入力を踏んだ後。再使用の土台は、届いた番号の時の控えから採る（線 0.3 秒の内の時だけ。無ければ届いた値）
	float PanCdAck = S.PanCdT;
	bool bPanAck = false;
	for (const FCCSaved& H : History) { if (H.Seq == S.Seq) { if (FMath::Abs(H.After.PanCdT - S.PanCdT) < 0.3f) { PanCdAck = H.After.PanCdT; bPanAck = true; } break; } }
	CCApplyNet(B, S);
	B.PanCdT = PanCdAck;
	const float PanCdBase = B.PanCdT;
	RestoreState(B);
	AdoptNetFall(bMineDropping, S);
	for (const FCCSaved& Hs : History) { if (Hs.Seq == S.Seq) { SimSteps = Hs.After.SimSteps; break; } }   // 🔴 tune9 段 1（監査 tune9 設計 e-9）: 刻みの数は届いた番号の控えから数え直す（今の値のまま踏み直した分を足すと、跳ぶたびに台本の刻みと試作の印が先へずれた）
	History.Reset();
	FCCSaved Base;
	Base.Seq = S.Seq;
	CaptureState(Base.After);
	History.Add(Base);
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		const int32 PushB4 = PushSteps;   // p229
		AdvanceClk(0);   // 🔴 監査 β §5t 破-1
		StepOnce(Dt);
		++SimSteps;
		FCCSaved& H = History.AddDefaulted_GetRef();
		H.Seq = R.Seq; H.In = R.In; H.bPush = (PushSteps != PushB4) ? 1 : 0;
		CaptureState(H.After);
	}
	ApplyInput(Keep);
	NetReplayed += Rest.Num();
	if (PanCdBefore > 0.f || S.PanCdT > 0.f)
	{
		// 🔴 監査 6 の計器: 跳びの前と後で、手元の再使用の残りが変わらなければ合っている（踏み直しは同じ刻みを踏み直すだけ）。「前 − 後」が踏み直しの秒に近い = 同じ刻みを 2 度引いた
		++PanSnapN;
		if (PanSnapN <= 40)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET-PAN] 跳び %d: 再使用の残り 手元の前 %.3f・届いた %.3f（番号 %u）・土台 %.3f（%s）・踏み直し %d 刻み = %.3f 秒・後 %.3f ｜ 前 − 後 = %+.3f 秒"),
			       PanSnapN, PanCdBefore, S.PanCdT, uint32(S.Seq), PanCdBase, bPanAck ? TEXT("届いた番号の控え") : TEXT("届いた値"), Rest.Num(), Rest.Num() * Dt, PanCdT, PanCdBefore - PanCdT);
		}
	}
	SimAccum = 0.f;
	bSimPrevValid = false;
}

bool UXGearCCMovement::Reconcile(const FXGearCCNetState& S, float& OutErrCm, float& OutShiftCm, int32& OutReplayed)
{
	OutErrCm = 0.f; OutShiftCm = 0.f; OutReplayed = 0;
	if (!UpdatedComponent || S.Seq == 0) { return false; }   // サーバーがまだ 1 つも使っていない
	int32 Idx = INDEX_NONE;
	for (int32 i = 0; i < History.Num(); ++i) { if (History[i].Seq == S.Seq) { Idx = i; break; } }
	if (Idx == INDEX_NONE) { ++NetAckMiss; return false; }
	++NetAcks;
	const FCCMoveState Mine = History[Idx].After;
	const float PosErr = float(FVector::Dist(Mine.Pos, S.Pos));
	const float YawErr = FMath::Abs(FMath::FindDeltaAngleDegrees(float(Mine.Quat.Rotator().Yaw), S.Yaw));
	OutErrCm = PosErr;
	NetErrMaxCm = FMath::Max(NetErrMaxCm, PosErr);
	NetErrWinMaxCm = FMath::Max(NetErrWinMaxCm, PosErr);
	if (S.Rep == 0)   // 🔴 tune9 段 1 の道具 ④（診断だけ）: 同じ番号の正解の速さと予測の速さの差（Rep = 0 = 番号のときの姿そのもの）
	{
		const float Dv = float(FVector::Dist2D(Mine.Vel, S.Vel)) / 100.f;
		++NetV0N; NetV0Sum += double(Dv); NetV0Max = FMath::Max(NetV0Max, Dv); NetV0WinMax = FMath::Max(NetV0WinMax, Dv);
		if (Dv > 0.05f) { ++NetV0Over; }
	}
	// 🔴 監査 B-2: 位置と向きが合っていても、運動に効く旗（動けない 64・降下中 4）が控えと違えば、正解を土台に踏み直す（置き直しを伴わない切り替え = 出撃・終了）
	const uint8 MineFlags = (Mine.bFrozen ? 64 : 0) | (Mine.bDropping ? 4 : 0) | (Mine.bStun ? 128 : 0);
	// 🔴 RI1 段 2（§14.14 問い 3 ③）: 杭の減速 = 「その刻みで遅いか」と倍率が同じ・終わりの刻みの差が 4 刻み（33 ms）の内 = 踏み直さない（差は下で正解の値へ写す）
	const bool bStakeSlowMine = Mine.StakeSlowClk > 0 && Mine.StakeSlowPct > 0 && Mine.ClkStep < Mine.StakeSlowClk;
	const bool bStakeSlowSrv = S.StakeSlowClk > 0 && S.StakeSlowPct > 0 && (S.ClkStep <= 0 || S.ClkStep < S.StakeSlowClk);
	const bool bStakeSame = (bStakeSlowMine == bStakeSlowSrv) && (!bStakeSlowMine || (Mine.StakeSlowPct == int32(S.StakeSlowPct) && FMath::Abs(Mine.StakeSlowClk - S.StakeSlowClk) <= 4));
	const bool bSkillSame = (FMath::RoundToInt(Mine.SpeedK * 100.f) == int32(S.SpeedPct)) && (Mine.bNoBoost == ((S.Flags2 & 1) != 0)) && (Mine.bFlying == ((S.Flags2 & 2) != 0)) && (Mine.bAutoLand == ((S.Flags2 & 4) != 0)) && (Mine.bFlyDesc == ((S.Flags2 & 8) != 0)) && (FMath::Abs(Mine.FlyEN - S.FlyEN) < 1.5f) && (Mine.bSilence == ((S.Flags2 & 16) != 0))
		&& (FMath::Abs(Mine.ExtT - S.ExtT) < 0.03f) && (FMath::Abs(Mine.DashCdT - S.DashCdT) < 0.06f) && ((Mine.DashT > 0.f) == (S.DashT > 0.f))
		&& (Mine.OwnStopClk == S.OwnStopClk) && (Mine.OwnStopT0 == S.OwnStopT0) && bStakeSame
		&& (!bPanTune || (((Mine.PanT > 0.f) == (S.PanT > 0.f)) && FMath::Abs(Mine.PanT - S.PanT) < 0.06f && ((Mine.PanOwnT > 0.f) == (S.PanOwnT > 0.f)) && FMath::Abs(Mine.PanCdT - S.PanCdT) < 0.3f))
		&& (!bPanVOn || Mine.PanStock == int32(S.PanV & 3));   /* 🔴 RI1 段 5b A-1: ポーチの加速パネルの数が正解と違う（買えた・規則が退けた）= 正解を土台に踏み直す */   /* 🔴 docs/78 §5z-17: 加速パネルの予測が正解と違う = 踏み直す */   // 🔴 監査 β §5t 3 巡目: 自分の壁の止めの予測が正解と違う（規則が退けた・書き足した）= 正解を土台に踏み直す   // 🔴 段 4 波 4: 押し・突進・封印   // 🔴 段 4: 速さの倍率・ブースト不可も控えと比べる
	const bool bSwitch = !bSkillSame || MineFlags != (S.Flags & (64 | 4 | 128));   // サーバーが決めた切り替え（動けない・降下・麻痺・速さの倍率・ブースト不可）
	const bool bSwitchSeen = bTestNoSkillCmp ? ((MineFlags & (64 | 4)) != (S.Flags & (64 | 4))) : bSwitch;   // 陰性対照: スキルの欄の照合を外す
	if (PosErr <= 5.f && YawErr <= 0.5f && !bSwitchSeen)   // 番号のときの状態を比べるだけ（サーバーが当て推量で踏んだ刻みも、入力が同じなら合う）
	{
		// 🔴 監査 β §5t 破-1: 刻みの時計が正解と違う（最初の 1 回・サーバーが合わせ直した）= 控えと今の時計をその差だけずらす。位置は合っている = 踏み直さない（戻しの数を増やさない）
		if (S.ClkStep > 0 && Mine.ClkStep != S.ClkStep)
		{
			const int32 Dc = S.ClkStep - Mine.ClkStep;
			for (int32 i = Idx; i < History.Num(); ++i) { History[i].After.ClkStep += Dc; if (History[i].After.StakeSlowClk > 0) { History[i].After.StakeSlowClk += Dc; } }   // 🔴 RI1 段 2: 杭の減速の終わりも同じ時計の数
			ClkStep += Dc;
			if (StakeSlowClk > 0) { StakeSlowClk += Dc; }
			++ClkAdopts;
		}
		if (bStakeSlowSrv && History[Idx].After.StakeSlowClk != S.StakeSlowClk)   // 🔴 RI1 段 2（§14.14 問い 3 ③）: 終わりの差（許しの内）= 同じ回の値を正解へ写す（触れ続けて伸びた後の値は、その番号の照合で比べる）
		{
			const int32 Old = History[Idx].After.StakeSlowClk;
			for (int32 i = Idx; i < History.Num(); ++i) { if (History[i].After.StakeSlowClk == Old) { History[i].After.StakeSlowClk = S.StakeSlowClk; } }
			if (StakeSlowClk == Old) { StakeSlowClk = S.StakeSlowClk; }
			++StakeAdopts;
		}
		if (Idx > 0) { History.RemoveAt(0, Idx); }   // 照合した番号は先頭に残す（同じ番号でくり返しが進んだ姿が来たときに比べる）
		return false;
	}
	// 戻す: 番号のときの控えに正解を上書き → 置く → 残りの入力を踏み直す
	const FVector Before = UpdatedComponent->GetComponentLocation();
	// 🔴 p229: 原因の札の証拠（踏み直す前に読む）。手元の診断だけ = 状態にも入力にも書かない
	constexpr float CzGapCm = 100.f;   // 「他機が近い」の線 = 船体のすき間 1 m（他機の位置は手元では補間で遅れている = 0 では拾えない。生の値も行に出す = 道具が線を変えて数え直せる）
	FCCCorrCause Cz;
	Cz.Seq = S.Seq; Cz.Rep = S.Rep; Cz.ErrCm = PosErr; Cz.YawErrDeg = YawErr; Cz.Others = NOthers;
	Cz.ExtMine = Mine.ExtT; Cz.ExtSrv = S.ExtT; Cz.VelMps = float(S.Vel.Size()) * 0.01f;
	Cz.HitchMs = CliLastHitchMs; Cz.HitchAgeS = float(CliDiagClock - CliLastHitchAt); Cz.DropIn = int32(NetStepCapped - CliDropAtLastCorr); CliDropAtLastCorr = NetStepCapped;   // 🔴 tune2（診断だけ）
	Cz.SpdMine = Mine.SpeedK; Cz.SpdSrv = float(S.SpeedPct) / 100.f; Cz.ErrZCm = float(Mine.Pos.Z - S.Pos.Z); Cz.PrevSeq = History[0].Seq; Cz.ClockS = float(CliDiagClock);
	Cz.Sw = uint16(((MineFlags != (S.Flags & (64 | 4 | 128))) ? 1 : 0)
		| ((FMath::RoundToInt(Mine.SpeedK * 100.f) != int32(S.SpeedPct)) ? 2 : 0)
		| ((Mine.bNoBoost != ((S.Flags2 & 1) != 0)) ? 4 : 0)
		| ((Mine.bFlying != ((S.Flags2 & 2) != 0) || Mine.bAutoLand != ((S.Flags2 & 4) != 0) || Mine.bFlyDesc != ((S.Flags2 & 8) != 0) || FMath::Abs(Mine.FlyEN - S.FlyEN) >= 1.5f) ? 8 : 0)
		| ((Mine.bSilence != ((S.Flags2 & 16) != 0)) ? 16 : 0)
		| ((FMath::Abs(Mine.ExtT - S.ExtT) >= 0.03f) ? 32 : 0)
		| ((FMath::Abs(Mine.DashCdT - S.DashCdT) >= 0.06f || (Mine.DashT > 0.f) != (S.DashT > 0.f)) ? 64 : 0)
		| ((bPanTune && (((Mine.PanT > 0.f) != (S.PanT > 0.f)) || FMath::Abs(Mine.PanT - S.PanT) >= 0.06f || ((Mine.PanOwnT > 0.f) != (S.PanOwnT > 0.f)) || FMath::Abs(Mine.PanCdT - S.PanCdT) >= 0.3f)) ? 128 : 0) | ((bPanVOn && Mine.PanStock != int32(S.PanV & 3)) ? 128 : 0) | (bStakeSame ? 0 : 256));   /* 128 = 加速パネル / 256 = 杭の減速（RI1 段 2・監査 穴 d）*/
	for (int32 i = 1; i <= Idx; ++i) { Cz.PushPre += History[i].bPush ? 1 : 0; }                  // 前に合った番号（先頭）の後 → 照合の番号まで
	for (int32 i = Idx + 1; i < History.Num(); ++i) { Cz.PushPost += History[i].bPush ? 1 : 0; }   // 照合の番号の後 → 今
	for (int32 i = 0; i < NOthers; ++i)
	{
		const float CzSum = PushRCm + OtherRCm[i];
		Cz.GapNowCm = FMath::Min(Cz.GapNowCm, float(FVector2D::Distance(FVector2D(Before.X, Before.Y), OtherCm[i])) - CzSum);
		Cz.GapAckCm = FMath::Min(Cz.GapAckCm, float(FVector2D::Distance(FVector2D(S.Pos.X, S.Pos.Y), OtherCm[i])) - CzSum);
	}
	const int32 CzPush0 = PushSteps;
	const int64 CzWave0 = WavePushSteps;   // 🔴 tune2
	const FCCInput Keep = MakeInput();
	TArray<FCCSaved> Rest;
	for (int32 i = Idx + 1; i < History.Num(); ++i) { Rest.Add(History[i]); }
	FCCSaved Base = History[Idx];
	CCApplyNet(Base.After, S);
	History.Reset();
	History.Add(Base);
	RestoreState(Base.After);
	AdoptNetFall(Mine.bDropping, S);
	if ((S.Flags & 4) != 0 && !Mine.bDropping) { CaptureState(History[0].After); }   // 作り直した連れの欄を、番号のときの控えにも入れる
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	int32 RestLeft = Rest.Num();
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		const int32 PushB4 = PushSteps;   // p229
		WaveStepBack = RestLeft--;   // 🔴 §5t: 踏み直しの刻み = 入れた時刻（このフレームの頭）より何刻み前か
		AdvanceClk(WaveStepBack);   // 🔴 監査 β §5t 破-1: 自機は正解の時計から 1 刻みずつ
		StepOnce(Dt);
		WaveStepBack = 0;
		++SimSteps;
		FCCSaved& H = History.AddDefaulted_GetRef();
		H.Seq = R.Seq; H.In = R.In; H.bPush = (PushSteps != PushB4) ? 1 : 0;
		CaptureState(H.After);
	}
	ApplyInput(Keep);
	OutReplayed = Rest.Num();
	OutShiftCm = float(FVector::Dist(Before, UpdatedComponent->GetComponentLocation()));
	++NetCorr;
	NetCorrSumCm += OutShiftCm;
	NetCorrMaxCm = FMath::Max(NetCorrMaxCm, OutShiftCm);
	NetCorrWinMaxCm = FMath::Max(NetCorrWinMaxCm, OutShiftCm);
	NetCorrLastCm = OutShiftCm;
	if (bSwitch) { ++NetCorrSwitch; NetCorrSwitchMaxCm = FMath::Max(NetCorrSwitchMaxCm, OutShiftCm); }
	else { NetCorrOtherMaxCm = FMath::Max(NetCorrOtherMaxCm, OutShiftCm); }
	if (OutShiftCm > 30.f) { ++NetCorrBig; }
	// 🔴 p229: 札を決める（上が勝つ）。重なった証拠は Ev に全部残す
	Cz.PushReplay = PushSteps - CzPush0; Cz.Replayed = Rest.Num(); Cz.ShiftCm = OutShiftCm;
	Cz.WavePush = int32(WavePushSteps - CzWave0);
	const bool bCzNear = Cz.GapNowCm < CzGapCm || Cz.GapAckCm < CzGapCm;
	const bool bCzContact = Cz.PushPre > 0 || Cz.PushPost > 0 || Cz.PushReplay > 0 || bCzNear;
	const bool bCzExt = Cz.ExtMine > 0.f || Cz.ExtSrv > 0.f;
	Cz.Ev = uint8((bSwitch ? 1 : 0) | ((S.Rep > 0) ? 2 : 0) | ((Cz.PushPre > 0) ? 4 : 0) | ((Cz.PushPost > 0) ? 8 : 0) | ((Cz.PushReplay > 0) ? 16 : 0)
		| ((Cz.GapNowCm < CzGapCm) ? 32 : 0) | ((Cz.GapAckCm < CzGapCm) ? 64 : 0) | (bCzExt ? 128 : 0));
	Cz.Cause = uint8(bSwitch ? 0 : ((S.Rep > 0) ? 1 : (bCzContact ? 2 : (bCzExt ? 3 : 4))));
	++NetCauseN[Cz.Cause];
	NetCauseCm[Cz.Cause] += OutShiftCm;
	LastCause = Cz;
	NetReplayed += Rest.Num();
	return true;
}

// 🔴 docs/78 §5t: 追い風の道 = 味方の道の上は速さの頭打ち × 倍率（いちばん大きい物）・敵の道の上は × 倍率（いちばん小さい物）
// 🔴 監査 β §5t 破-A: Q の押した瞬間（刻みの中）= 自分の壁が進んでいれば、この刻みで止めると読む（規則の bCan と同じ: 麻痺・封印・動けない では効かない）
FORCENOINLINE void UXGearCCMovement::NoteOwnWaveQ()
{
	if (bStun || bSilence || bFrozen) { return; }
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	for (int32 i = 0; i < NWave; ++i)
	{
		if (!WaveMine[i] || WaveStopped[i]) { continue; }
		if (OwnStopClk > 0 && OwnStopT0 == WaveT0S[i]) { continue; }   // もう止めた
		const double Dj = double(WaveSpeedCms[i]) * (Tc - double(WaveT0S[i]));
		if (Dj <= 0.0 || Dj >= double(WaveLimitCm[i])) { continue; }   // 進んでいない・もう止まる所
		OwnStopClk = ClkStep;
		OwnStopT0 = WaveT0S[i];
		++OwnStopPreds;
	}
}

// 🔴 docs/78 §5z-17（ビット 128）: 加速パネルを刻みの中で決める = 手元の先読み（前 = サーバーの規則がフレームで決めて配る = 往復のたびに約 2 m 戻された）
//    自分で置く = サポートの Q の押した瞬間（再使用が明けている・地上・動ける・麻痺と封印でない）→ その場所を仮のパネルとして踏む（PanOwnHoldS の間）。
//       サーバーの規則は同じ刻みの位置（PanOwnX / Y / Yaw）に区画を置く = 配られた区画が手元に届く頃（PanArmS の後）から両側が同じ区画を読む
//    踏む = 味方のパネルの上（地上）に居る刻みは残りを満に戻す。入った刻みに蹴り（今ある「外からの押し」の器・押されている最中は上書きしない）
FORCENOINLINE float UXGearCCMovement::PanelFactor(float Dt)
{
	const FVector L0 = UpdatedComponent->GetComponentLocation();
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	PanCdT = FMath::Max(0.f, PanCdT - Dt);
	PanOwnT = FMath::Max(0.f, PanOwnT - Dt);
	const bool bGround = !bFlying && !bDropping;
	// 🔴 監査 4 破-1: 置けない所のうち表だけで決まる物（落とし口の上・橋の倒れる先 = 両側で同じ表）は、ここで受けない（受けてから規則が退けると、入りの蹴りだけ残った）
	if (bPanRole && bSkillQ && !bPrevSkQ && PanCdT <= 0.f && bGround && !bFrozen && !bStun && !bSilence
	    && XGearCCExt::PlaceTableOk(L0))   // 🔴 段 5b A-6: 式は同じ（1 か所へ）
	{
		PanOwnX = float(L0.X); PanOwnY = float(L0.Y); PanOwnYaw = float(UpdatedComponent->GetComponentRotation().Yaw);
		PanOwnT = PanOwnHoldS; PanCdT = PanCdIn;
		PanPrevT = PanT;
		++PanStarts;
	}
	bool bOn = false;
	if (bGround)
	{
		if (PanOwnT > 0.f)
		{
			const float Yr = FMath::DegreesToRadians(PanOwnYaw), Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
			const float Dx = float(L0.X) - PanOwnX, Dy = float(L0.Y) - PanOwnY;
			bOn = FMath::Abs(Dx * Cy + Dy * Sy) <= PanOwnHalfLenCm && FMath::Abs(-Dx * Sy + Dy * Cy) <= PanOwnHalfWCm;
		}
		for (int32 i = 0; i < NPan && !bOn; ++i)
		{
			if (Tc < double(PanStartS[i]) + double(PanArmS) || Tc >= double(PanEndS[i])) { continue; }
			if (FMath::Abs(float(L0.Z) - PanZCm[i]) > PanTopCm) { continue; }
			const FVector2D Rel = FVector2D(L0.X, L0.Y) - PanCm[i];
			const float A = float(FVector2D::DotProduct(Rel, PanDirW[i]));
			const float Lt = float(FVector2D::DotProduct(Rel, FVector2D(-PanDirW[i].Y, PanDirW[i].X)));
			bOn = FMath::Abs(A) <= PanHalfLenCm[i] && FMath::Abs(Lt) <= PanHalfWCm[i];
		}
	}
	bPanEnterStep = false;
	if (bPanShort)
	{
		// 🔴 監査 tune3_c 破-1b・tune3_d 破-1c: Q を受けた刻み（自分で置いた回数が変わった刻み）= この刻みの前の速さと頭打ちを必ず控える（上げたかどうかに依らない）。
		//    規則が退けたら PanRejectUndo が今の速さをこの控え以下へ切る = 押した刻みの上げも、規則が読むまでの間に「自分で置いた所」を踏み直した上げも残らない
		if (PanStarts != PanUndoStartsSeen)
		{
			PanUndoStartsSeen = PanStarts;
			PanUndoVF = FwdSpeedMps; PanUndoEnv = EnvMps; PanUndoStep = SimSteps;   // FwdSpeedMps = 前の刻みの終わりの前向きの速さ（この刻みはまだ進めていない）
		}
		// 🔴 tune3（docs/78 §5z-20）: 踏んだ瞬間が最大・減速の形で戻る。上に居ても満に戻さない。残りが半分を切ってから踏めば満へ戻る
		if (bOn && PanT <= PanSecIn * 0.5f)
		{
			if (NPanFoe > 0) { PanNoteFoe(L0, Tc); }   // 記録だけ（Rb 2026-12-28 23:27）
			if (PanT <= 0.f)
			{
				++PanEnters;
				if (ExtT <= 0.f)
				{
					const FVector2D FwS = FVector2D(UpdatedComponent->GetForwardVector()).GetSafeNormal();
					ExtVX = float(FwS.X) * PanKickCms; ExtVY = float(FwS.Y) * PanKickCms; ExtT = PanKickS; ExtT0 = PanKickS;
				}
			}
			PanT = PanSecIn;
			bPanEnterStep = true;
		}
		else { PanT = FMath::Max(0.f, PanT - Dt); }
		if (PanT > 0.f)
		{
			++PanSteps;
			const float Us = PanT / FMath::Max(PanSecIn, 0.05f);
			return 1.f + (PanKIn - 1.f) * Us * Us;
		}
		return 1.f;
	}
	if (bOn)
	{
		if (PanT <= 0.f)
		{
			if (NPanFoe > 0) { PanNoteFoe(L0, Tc); }   // 記録だけ（Rb 2026-12-28 23:27）
			++PanEnters;
			if (ExtT <= 0.f)
			{
				const FVector2D Fw = FVector2D(UpdatedComponent->GetForwardVector()).GetSafeNormal();
				ExtVX = float(Fw.X) * PanKickCms; ExtVY = float(Fw.Y) * PanKickCms; ExtT = PanKickS; ExtT0 = PanKickS;
			}
		}
		PanT = PanSecIn;
	}
	else { PanT = FMath::Max(0.f, PanT - Dt); }
	if (PanT > 0.f) { ++PanSteps; return PanKIn; }
	return 1.f;
}

// 🔴 Rb 2026-12-28 23:27: 今 踏んで加速が始まった（か、満へ戻る）パネルが相手チームの物なら数える = 記録だけ（速さ・向き・長さには触らない）。
//    どれを踏んだかは PanelFactor と同じ順・同じ式（自分で置いた所が先・次に配られた区画の並び）。相手の物が運動に入っていない時は呼ばれない
FORCENOINLINE void UXGearCCMovement::PanNoteFoe(const FVector& L0, double Tc)
{
	if (PanOwnT > 0.f)
	{
		const float Yr = FMath::DegreesToRadians(PanOwnYaw), Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
		const float Dx = float(L0.X) - PanOwnX, Dy = float(L0.Y) - PanOwnY;
		if (FMath::Abs(Dx * Cy + Dy * Sy) <= PanOwnHalfLenCm && FMath::Abs(-Dx * Sy + Dy * Cy) <= PanOwnHalfWCm) { return; }
	}
	for (int32 i = 0; i < NPan; ++i)
	{
		if (Tc < double(PanStartS[i]) + double(PanArmS) || Tc >= double(PanEndS[i]) || FMath::Abs(float(L0.Z) - PanZCm[i]) > PanTopCm) { continue; }
		const FVector2D Rel = FVector2D(L0.X, L0.Y) - PanCm[i];
		if (FMath::Abs(float(FVector2D::DotProduct(Rel, PanDirW[i]))) > PanHalfLenCm[i] || FMath::Abs(float(FVector2D::DotProduct(Rel, FVector2D(-PanDirW[i].Y, PanDirW[i].X)))) > PanHalfWCm[i]) { continue; }
		if (PanFoe[i]) { if (PanT <= 0.f) { ++PanFoeEnters; } else { ++PanFoeRefills; } }
		return;
	}
}

// 🔴 RI1 段 5b A-1（DESIGN_ri1.md §16.20 A-1・J）: 品の加速パネル（V）の先読み = 押した刻みに、両側が同じ位置と向きを「自分で置いた所」（PanOwnX / Y / Yaw・PanOwnT）として書く。
//    踏むのは次の行の PanelFactor（在る式）。サーバーの規則は PanVStarts の変わり目で確かめ、通れば同じ位置に区画を置く・退ければ Q の取り消しと同じ道で消す（XGearCCSkills.cpp）。
//    受ける条件 = ポーチに在る（PanStock）・前のを置いて 0.5 秒 過ぎた・地上・動ける・表だけで決まる置けない所でない（麻痺と封印は見ない = 規則の「置ける」と同じ）。
//    サーバーが抜けを埋めた・当て推量で踏んだ刻みは見ない（前の刻みの V も動かさない = 途切れの後に 2 度立たない）。網の役（NetMode）は読まない
FORCENOINLINE void UXGearCCMovement::PanVStep()
{
	if (bStepFill) { return; }
	const bool bDown = bRdmUse && !bPrevPanV;
	bPrevPanV = bRdmUse;
	if (!bDown || PanStock <= 0 || PanOwnT > 0.f || bFlying || bDropping || bFrozen) { return; }
	const FVector L0 = UpdatedComponent->GetComponentLocation();
	if (!XGearCCExt::PlaceTableOk(L0)) { return; }
	PanOwnX = float(L0.X); PanOwnY = float(L0.Y); PanOwnYaw = float(UpdatedComponent->GetComponentRotation().Yaw);
	PanOwnT = PanOwnHoldS;
	PanPrevT = PanT;
	--PanStock;
	++PanVStarts;
	if (bPanShort) { PanUndoVF = FwdSpeedMps; PanUndoEnv = EnvMps; PanUndoStep = SimSteps; }   // 規則が退けた時に戻す控え（この刻みはまだ進めていない = 前の刻みの終わりの速さ）
}

// 🔴 tune3（docs/78 §5z-20）: 加速パネルの新しい形の速さ。踏んだ刻み = 前へ押している機体の速さを、その場で目標（頭打ち × スロットル）まで上げる。
//    その後 = 目標（下がっていく頭打ち）より速ければ PanBleedIn で下げる（前の「ゆるく戻る」6 m/s² に足す = 余韻を残さない）
FORCENOINLINE void UXGearCCMovement::PanShortApply(float& VF, float Target, float ThrK, float Dt)
{
	const bool bEnter = bPanEnterStep;
	bPanEnterStep = false;
	if (ThrK <= 0.f || Target <= 0.f || VF <= 0.f) { return; }
	if (bEnter) { if (VF < Target) { VF = Target; ++PanSnaps; } return; }
	if (VF > Target) { VF = FMath::Max(Target, VF - PanBleedIn * Dt); }
}

// 🔴 監査 tune3_b 破-1・tune3_c 破-1b: 規則が退けた Q = その押しの刻みが上げた速さと頭打ちを、上げる前へ戻す（押す前の加速の残りが 0 でも、半分以下でも = 新しい形はどちらも掛け直して上げる）。
//    前 = 加速の残りと蹴りだけ戻していた → 新しい形では 2 倍の速さが残った（台本 37 ⑥ = 29.5 m/s・⑦ = 29.2 m/s）。
//    🔴 tune3_d 破-1c: 控えは Q を受けた刻みに必ず取る（その刻みの前の速さ）= 在れば、今 退けられた押しの物。戻し = 今の速さを控え以下へ切る（下げる向きだけ）=
//    押した後の速さの増えは、どの刻み・どの枝で上がった物でも残らない（押した刻みから規則が読むまでの間の、普通の加速の数刻み分も切る = 退けた押しの側に得を残さない向き）
FORCENOINLINE void UXGearCCMovement::PanRejectUndo()
{
	const int64 At = PanUndoStep;
	PanUndoStep = -1;
	if (!bPanShort || At < 0 || !UpdatedComponent) { return; }
	const FRotator Rot(0.f, UpdatedComponent->GetComponentRotation().Yaw, 0.f);
	const FVector Fwd = Rot.Vector(), Right = FRotationMatrix(Rot).GetUnitAxis(EAxis::Y);
	const float VFn = float(FVector::DotProduct(Velocity, Fwd)) / 100.f, VRn = float(FVector::DotProduct(Velocity, Right)) / 100.f;
	if (VFn > PanUndoVF)
	{
		const double Vz = Velocity.Z;
		Velocity = (Fwd * PanUndoVF + Right * VRn) * 100.f;
		Velocity.Z = Vz;
		FwdSpeedMps = PanUndoVF;
		++PanUndos;
	}
	EnvMps = FMath::Min(EnvMps, FMath::Max(PanUndoEnv, VMaxMps));
}

FORCENOINLINE float UXGearCCMovement::RoadFactor()
{
	const FVector L0 = UpdatedComponent->GetComponentLocation();
	float Up = 1.f, Dn = 1.f;
	// 🔴 監査 β §5t 判-4: 効き始めと終わりは刻みの時計で（フレームで決めると踏み直しの全刻みに当たる）。敵の道は自陣の拠点の中では効かない（刻みの中で判定）
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	bool bInOwnBase = false;
	for (int32 b = 0; b < NOwnBase; ++b) { if (FVector2D::DistSquared(FVector2D(L0.X, L0.Y), OwnBaseCm[b]) <= OwnBaseRCm * OwnBaseRCm) { bInOwnBase = true; } }
	for (int32 i = 0; i < NRoad; ++i)
	{
		if (Tc < double(RoadStartS[i]) || Tc >= double(RoadEndS[i])) { continue; }
		if (RoadK[i] < 1.f && bInOwnBase) { continue; }
		if (FMath::Abs(float(L0.Z) - RoadZCm[i]) > 600.f) { continue; }
		const FVector2D Rel = FVector2D(L0.X, L0.Y) - RoadCm[i];
		const float A = float(FVector2D::DotProduct(Rel, RoadDirW[i]));
		const float Lt = FMath::Abs(float(FVector2D::DotProduct(Rel, FVector2D(-RoadDirW[i].Y, RoadDirW[i].X))));
		if (A < 0.f || A > RoadLenCm[i] || Lt > RoadHalfWCm[i]) { continue; }
		if (RoadK[i] >= 1.f) { Up = FMath::Max(Up, RoadK[i]); } else { Dn = FMath::Min(Dn, RoadK[i]); }
	}
	const float K = Up * Dn;
	if (!FMath::IsNearlyEqual(K, 1.f)) { ++RoadSteps; }
	if (Up > 1.f) { ++RoadUpSteps; }
	if (Dn < 1.f) { ++RoadDnSteps; }
	return K;
}

// 🔴 RI1 段 2（DESIGN_ri1.md §14.4・§14.14）・段 2b（§15・docs/100 §12.3）: スローフィールド。床の上に居るかは刻みの時計の時刻で決める（フレームで決めない = 踏み直しの全刻みで同じ答え）。
//    乗っている刻み = StakeSlowClk を「この刻み + 出た後の秒ぶんの刻み」へ（伸ばすだけ）・倍率は小さい方。切れたら 0 に戻す（両側で同じ刻み）。
//    自陣の拠点の区画の中 = 乗っていても数えない・遅い間でも効かない（進む壁と同じ表）。刻みの時計が無い前の作り（xgear.CCSimHz 0）= 乗っている刻みだけ遅い
FORCENOINLINE float UXGearCCMovement::StakeFactor()
{
	const FVector L0 = UpdatedComponent->GetComponentLocation();
	bool bInOwnBase = false;
	for (int32 b = 0; b < NOwnBase; ++b) { if (FVector2D::DistSquared(FVector2D(L0.X, L0.Y), OwnBaseCm[b]) <= OwnBaseRCm * OwnBaseRCm) { bInOwnBase = true; } }
	const bool bClk = ClkStep > 0 && FixedDt > 0.f;
	bStakeTouchStep = false;
	int32 TouchPct = 0, TouchHold = 0;
	if (!bInOwnBase && NStake > 0)
	{
		const double Tc = bClk ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
		for (int32 i = 0; i < NStake; ++i)
		{
			const XGearCCStake::FField Fs{ StakePosCm[i], StakeRm[i], StakeT0S[i], StakeEndS[i] };   // 並び = Pos・Rm・StartTime・EndTime（手元の写し = 区画の欄への代入の見張り n1 に当たらない形・値は同じ）
			if (!XGearCCStake::OnField(Fs, L0, HalfHeightCm, bFlying || bDropping, float(Tc))) { continue; }   // 🔴 段 2b: 杭に触れたか → 場の床の上に居るか（規則と同じ関数）
			bStakeTouchStep = true;
			TouchPct = (TouchPct > 0) ? FMath::Min(TouchPct, StakePctIn[i]) : StakePctIn[i];
			TouchHold = FMath::Max(TouchHold, bClk ? FMath::Max(1, FMath::RoundToInt(StakeHoldS[i] / FixedDt)) : 0);
		}
	}
	if (bStakeTouchStep) { ++StakeTouchSteps; }
	if (!bClk)
	{
		StakeSlowClk = 0; StakeSlowPct = 0;
		if (!bStakeTouchStep || TouchPct <= 0 || TouchPct >= 100) { return 1.f; }
		++StakeSlowSteps;
		return float(TouchPct) / 100.f;
	}
	if (bStakeTouchStep && TouchPct > 0 && TouchPct < 100)
	{
		const bool bWasSlow = StakeSlowClk > 0 && StakeSlowPct > 0 && ClkStep < StakeSlowClk;
		StakeSlowClk = FMath::Max(bWasSlow ? StakeSlowClk : 0, ClkStep + TouchHold);
		StakeSlowPct = bWasSlow ? FMath::Min(StakeSlowPct, TouchPct) : TouchPct;
	}
	if (StakeSlowClk > 0 && ClkStep >= StakeSlowClk) { StakeSlowClk = 0; StakeSlowPct = 0; }
	if (bInOwnBase || StakeSlowClk <= 0 || StakeSlowPct <= 0) { return 1.f; }
	++StakeSlowSteps;
	return float(StakeSlowPct) / 100.f;
}

// 🔴 RI1 段 2b（docs/100 §12.3「場の上に居る間 −4 割・ブーストの速さにも掛かる」）: 倍率は掛かっていたのに、速さが付いて来なかった所（直す前の実測: 型 1 の W で × 0.62 に着くのが縁から 18.9 m・1.23 秒）。
//    元 = 目標より速い間の落ち方が 惰行の 6 m/s²（型 1）・12 m/s²（型 0）。場の遅さが立っている刻みだけ Ri::SlowBiteMps2 で落とす。× 0.60 の速さに着いた後は、どの型も前の落ち方のまま（ブレーキの代わりにしない）
FORCENOINLINE void UXGearCCMovement::StakeBite(float T, float VF, float VNorm, float& Target, float& Rate) const
{
	if (FMath::Abs(T) <= 0.01f) { Target = FMath::Min(Proto.IdleMps * StakeKStep, VNorm); }        // 無操作（牛歩）も同じ倍率（前 = 2.0 m/s のまま）
	if (VF > VNorm) { Rate = FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }
	else if (T < -0.01f && VF < -VNorm * RevRatioK) { Rate = FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }
}
FORCENOINLINE float UXGearCCMovement::StakeBiteCap(float Sp2, float VCap, float Want, float Dt) const { return FMath::Max(VCap, FMath::Min(Want, Sp2 - XGearCC::Ri::SlowBiteMps2 * Dt)); }
FORCENOINLINE float UXGearCCMovement::StakeBiteRate(float Rate) const { return FMath::Max(Rate, XGearCC::Ri::SlowBiteMps2); }
FORCENOINLINE void UXGearCCMovement::StakeBiteEnv(float Dt) { EnvMps = FMath::Max(bBoosting ? BoostVMaxMps : VMaxMps, EnvMps - FMath::Max(0.f, XGearCC::Ri::SlowBiteMps2 - XGearCC::Skill::SlowBiteMps2) * Dt); }

// 🔴 監査 β §5t 破-1（N-4）: 刻みの時計を 1 刻み進める（刻みの前に呼ぶ）。整数 = 両側で同じ値になる（浮動小数の足し算の並びに依らない）
//    クライアントの自機 = 1 進めるだけ（正解は照合で受け取る）/ サーバー・手元 = 1 進め、本当の時刻から ClkReanchorSteps より離れたら合わせ直す
void UXGearCCMovement::AdvanceClk(int32 StepBack)
{
	constexpr int32 ClkReanchorSteps = 4;   // 33 ms（14 m/s の壁で 47 cm）= 溜めの揺れ（±2 刻み）より広く・押せない判定（機体の時計で読む）とは独立
	const int32 Next = ClkStep + 1;
	if (ClkStep > 0 && NetMode == ECCNetMode::ClientOwn) { ClkStep = Next; return; }
	if (ClkNowS < 0.f || FixedDt <= 0.f) { if (ClkStep > 0) { ClkStep = Next; } return; }
	const int32 TrueStep = int32(FMath::RoundToDouble((double(ClkNowS) + double(ClkFrameDt) - double(FixedDt) * double(StepBack + 1)) / double(FixedDt)));   // このフレームの終わり − 刻みの戻り（最後の刻み = フレームの終わりの 1 刻み前の時刻から 1 刻み）
	// 🔴 形 A n26: 刻まなかった間（倒れていた・置き直し）の後は黙って合わせる（数えない = 計器は溜めの増減だけを数える）
	const bool bResume = (ClkLastNowS < 0.f) || (ClkNowS - ClkLastNowS > 0.5f);
	ClkLastNowS = ClkNowS;
	if (bResume && ClkStep > 0 && FMath::Abs(Next - TrueStep) > ClkReanchorSteps) { ClkStep = FMath::Max(1, TrueStep); ClkDriftRun = 0; return; }
	// 🔴 形 A d4: 1 フレームの長さの揺れ（時刻の手掛かりは 1 フレーム古い）で行って戻ってを繰り返した（100 秒で 8 機合計 150 回）
	//    = ずれが 24 刻み（0.2 秒）続いた時だけ合わせ直す（溜めの増減 = 続く）。大きく飛んだ時（24 刻み超）はすぐ
	const int32 Drift = FMath::Abs(Next - TrueStep);
	ClkDriftRun = (Drift > ClkReanchorSteps) ? (ClkDriftRun + 1) : 0;
	if (ClkStep <= 0 || Drift > 12 || ClkDriftRun >= 24)   // 🔴 監査 β §5t 3 巡目: すぐ合わせる線 24 → 12 刻み（続く方の条件 = 4 刻み超が 24 刻み続く間はそのまま = 跳びは 12 刻みを越え得る = 形 A d7 の最大 18 刻み ≈ 14 m/s で 2.1 m）
	{
		if (ClkStep > 0) { ++ClkReanchors; ClkJumpMax = FMath::Max(ClkJumpMax, Drift); }
		ClkStep = FMath::Max(1, TrueStep);
		ClkDriftRun = 0;
	}
	else { ClkStep = Next; }
}

// 🔴 docs/78 §5t: 進む壁の押し出し（StepOnce の中から NWave > 0 の時だけ呼ぶ）。🔴 監査 β §5t 破-1: 壁の進みはこの刻みの時計（状態の ClkStep）で読む
//    = 同じ番号の入力に、サーバーと手元の予測が同じ壁の位置を当てる（前 = 両側が別々に作ったフレームの時刻 = 押されている間 1〜1.4 m の戻しが続いた）
float UXGearCCMovement::WaveExtentCm(const FVector2D& N) const
{
	const float Yr = UpdatedComponent ? FMath::DegreesToRadians(float(UpdatedComponent->GetComponentRotation().Yaw)) : 0.f;
	const FVector2D F(FMath::Cos(Yr), FMath::Sin(Yr)), R(-F.Y, F.X);
	return FMath::Abs(float(FVector2D::DotProduct(F, N))) * HalfLenCm + FMath::Abs(float(FVector2D::DotProduct(R, N))) * HalfWidCm;
}

// ════ 🔴 RI1 段 1d（Ric 2026-12-21 02:17・docs/96 §6.13「当たり判定が横幅に異常」「目の前のブロックを壊したあとも通れない」）════
//   元 = 前の押し出し（下の WavePush）は「壁の中心からいちばん遠い生きている節までの半幅」を左右対称に使い、固まった後も崩れるまで続く = 割った節・無い側の節の所に見えない壁が残った。
//   直し = 生きている節の続き（並び）を 1 つの四角と読み、機体の箱（向きつき）と重なった時だけ、いちばん浅い向きへ出す = 固い壁の箱に当たった時と同じ答え（割った所は空く・端は見えの所まで）。
//     ・正面から来た = 前の面で止まる / 角に掛かった = 角の向きへ滑る / 割った所に機体が入りきらない（幅が足りない）= 正面で止まる
//     ・固まる前（進む間）も後も同じ式（形 A f8 = 押す → 固い壁の切り替えを刻みの時計の外で決めない）
//   前の形に戻す = xgear.CC5t にビット 64（サーバーが読む・全員に配られる）
FORCENOINLINE void UXGearCCMovement::WavePushRuns(const FVector& Cur, FVector& Delta)
{
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	if (Tc < 0.0) { return; }
	if (bWaveBaseImmune)
	{
		const FVector2D Here0(Cur.X + Delta.X, Cur.Y + Delta.Y);
		for (int32 b = 0; b < NOwnBase; ++b) { if (FVector2D::DistSquared(Here0, OwnBaseCm[b]) <= OwnBaseRCm * OwnBaseRCm) { return; } }
	}
	constexpr float PadCm = 2.f;          // 面からの余白（前の押し出しと同じ 2 cm）
	constexpr float FrontMaxCm = 60.f;   // これより浅い重なり = 正面から来た（1 刻みの動き 33 cm + 壁の進み 12 cm より広く）
	const float Yr = UpdatedComponent ? FMath::DegreesToRadians(float(UpdatedComponent->GetComponentRotation().Yaw)) : 0.f;
	for (int32 i = 0; i < NWave; ++i)
	{
		if (Tc >= double(WaveEndS[i]) || WaveMask[i] == 0) { continue; }
		const float Zr = float(Cur.Z) - WaveZCm[i];
		if (Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
		float Lim = WaveLimitCm[i];
		if (WaveMine[i] && !WaveStopped[i] && OwnStopClk > 0 && OwnStopT0 == WaveT0S[i])   // 自分で止めた壁（前の押し出しと同じ決まり）
		{
			Lim = FMath::Min(Lim, FMath::Max(0.f, float(double(WaveSpeedCms[i]) * (double(OwnStopClk) * double(FixedDt) - double(WaveT0S[i])))));
		}
		const float Dj = FMath::Clamp(WaveSpeedCms[i] * float(Tc - double(WaveT0S[i])), 0.f, Lim);
		const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
		const FVector2D Dw = WaveDirW[i], Rw(-Dw.Y, Dw.X);
		float RunC[AXGearCCWall::RunMax], RunH[AXGearCCWall::RunMax];
		const int32 NRun = WaveCrest[i] ? AXGearCCWall::CrestRuns(WaveMask[i], Zr - HalfHeightCm, RunC, RunH) : AXGearCCWall::LatRuns(WaveMask[i], RunC, RunH);   // 新しい形 = 箱の底の高さで切る（地上の機体は前の形と同じ並び）
		const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所
		const float A0 = float(FVector2D::DotProduct(Rel, Dw)), L0 = float(FVector2D::DotProduct(Rel, Rw));
		const float Ht = WaveHalfThickCm[i] + PadCm;
		// 機体の箱（壁の枠）。重なりの計算 = AXGearCCWall::BoxOver（サーバーの「押せない」「節を落とす」決めと同じ 1 つの式）
		AXGearCCWall::FHullW Hb = AXGearCCWall::HullOf(Rel, Dw, Yr, HalfLenCm, HalfWidCm);
		const float ExA = FMath::Abs(Hb.Fa) * HalfLenCm + FMath::Abs(Hb.Fl) * HalfWidCm;
		const float Front0 = Ht + ExA - FMath::Abs(A0);   // 前後の重なり（この刻みの始め）
		if (Front0 <= 0.f) { continue; }                  // 壁の帯の外
		auto Overlap = [&](int32 r, float Aa, float Ll, FVector2D& N) -> float { Hb.A = Aa; Hb.L = Ll; return AXGearCCWall::BoxOver(Hb, RunC[r], RunH[r], WaveHalfThickCm[i], PadCm, N); };
		float A = A0, L = L0;
		FVector2D Nm[8];
		int32 NN = 0;
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			for (int32 r = 0; r < NRun; ++r)
			{
				FVector2D N(0.f, 0.f);
				const float O = Overlap(r, A, L, N);
				if (O <= 0.f) { continue; }
				A += float(N.X) * O;
				L += float(N.Y) * O;
				if (NN < 8) { Nm[NN++] = N; }
			}
		}
		if (NN == 0) { continue; }
		// まだ重なっている = 入りきらない（割った所の幅が機体より狭い）
		float Rest = 0.f;
		for (int32 r = 0; r < NRun; ++r) { FVector2D N(0.f, 0.f); Rest = FMath::Max(Rest, Overlap(r, A, L, N)); }
		if (Rest > 0.5f)
		{
			NN = 0;
			A = A0; L = L0;
			if (Front0 <= FrontMaxCm)
			{
				// 正面から来た = 前の面で止める
				const float Sg = (A0 >= 0.f) ? 1.f : -1.f;
				A += Sg * Front0;
				Nm[NN++] = FVector2D(Sg, 0.f);
			}
			else
			{
				// もう中に居て、向きを変えて両側に当たった = 隙間の真ん中へ寄せる（1 刻み 10 cm まで・前後へは出さない = 何 m も跳ばさない）
				int32 Rn = -1;
				for (int32 r = 0; r + 1 < NRun; ++r) { if (L0 > RunC[r] && L0 < RunC[r + 1]) { Rn = r; break; } }
				if (Rn >= 0)
				{
					const float Mid = 0.5f * ((RunC[Rn] + RunH[Rn]) + (RunC[Rn + 1] - RunH[Rn + 1]));
					L += FMath::Clamp(Mid - L0, -10.f, 10.f);
				}
			}
			++WaveTightSteps;
		}
		Delta.X += Dw.X * (A - A0) + Rw.X * (L - L0);
		Delta.Y += Dw.Y * (A - A0) + Rw.Y * (L - L0);
		for (int32 k = 0; k < NN; ++k)
		{
			// 面へ向かう速さを消す / 型 1 = 跳ね返す（前の押し出しと同じ決まり）
			const FVector2D Nn = Dw * Nm[k].X + Rw * Nm[k].Y;
			const float Vn = float(Velocity.X) * float(Nn.X) + float(Velocity.Y) * float(Nn.Y);
			if (Vn >= 0.f) { continue; }
			const int32 HitSer0 = ProtoHitSerial;
			const bool bWaveBnc = bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn);
			if (ProtoHitSerial != HitSer0) { ProtoHitKind = 3; }
			if (bWaveBnc) { ++ProtoWaveBounces; }
			else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }
		}
		++WavePushSteps;
	}
}

FORCENOINLINE void UXGearCCMovement::WavePush(const FVector& Cur, FVector& Delta, float Dt)
{
	if (bWaveRuns) { WavePushRuns(Cur, Delta); return; }   // 🔴 RI1 段 1d: 節の並びごと（下 = 前の形・ビット 64）
	(void)Dt;
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);   // 決まった刻みでない（FixedDt 0）= フレームの時刻
	if (Tc < 0.0) { return; }
	if (bWaveBaseImmune)   // 判-3: 自陣の拠点の区画の中は押さない（刻みごと）
	{
		const FVector2D Here0(Cur.X + Delta.X, Cur.Y + Delta.Y);
		for (int32 b = 0; b < NOwnBase; ++b) { if (FVector2D::DistSquared(Here0, OwnBaseCm[b]) <= OwnBaseRCm * OwnBaseRCm) { return; } }
	}
	for (int32 i = 0; i < NWave; ++i)
	{
		if (Tc >= double(WaveEndS[i])) { continue; }   // 崩れた後
		float Lim = WaveLimitCm[i];
		if (WaveMine[i] && !WaveStopped[i] && OwnStopClk > 0 && OwnStopT0 == WaveT0S[i])   // 🔴 監査 β §5t 破-A: 自分で止めた壁 = 止めた刻みの進みで頭打ち（サーバーも同じ刻みで止める）/ 3 巡目: 止まった事が届いたら配られた止まり位置が正
		{
			Lim = FMath::Min(Lim, FMath::Max(0.f, float(double(WaveSpeedCms[i]) * (double(OwnStopClk) * double(FixedDt) - double(WaveT0S[i])))));
		}
		const float Dj = FMath::Clamp(WaveSpeedCms[i] * float(Tc - double(WaveT0S[i])), 0.f, Lim);   // この刻みの時刻の進み
		const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
		const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所で見る
		const float Along = float(FVector2D::DotProduct(Rel, WaveDirW[i]));
		const float Lat = float(FVector2D::DotProduct(Rel, FVector2D(-WaveDirW[i].Y, WaveDirW[i].X)));
		const float Zr = float(Cur.Z) - WaveZCm[i];
		if (FMath::Abs(Lat) > WaveHalfSpanCm[i] + PushRCm || Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
		// 🔴 監査 β §5t 破-A: 向きは真ん中の面で決める（docs/89 §14.3 = 前の機体は前へ・後ろの機体は後ろへ = 追い越させない）。
		//    前（形 A f2）は「始まりの線」で決めた = 踏み直しで壁の位置が両側でずれていたため。刻みの時計で両側の位置がそろった = 真ん中の面へ戻した
		//    （始まりの線の決まりでは、始まりの線を越えてから壁の後ろで帯に入った機体が前の面まで一度に出された = 約 3.9 m の戻し）
		const float Sg = (Along >= 0.f) ? 1.f : -1.f;
		// 🔴 形 A f8: 押す位置 = 当たりの箱の張り出し（固い壁に当たる位置と同じ）・壁へ向かう速さを消す（固い壁に当たった時と同じ）
		//    = 固まる前（押し）と固まった後（掃きの当たり）で、同じ番号に同じ位置と速さが残る
		const FVector2D Nn = WaveDirW[i] * Sg;
		const float Need = WaveHalfThickCm[i] + WaveExtentCm(Nn) + 2.f - Along * Sg;
		if (Need <= 0.f) { continue; }
		Delta.X += Nn.X * Need;
		Delta.Y += Nn.Y * Need;
		const float Vn = float(Velocity.X) * float(Nn.X) + float(Velocity.Y) * float(Nn.Y);
		if (Vn < 0.f)
		{
			// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (d) 動く当たり・stage 0 の監査 (e)-3）: 型 1 = 壁へ向かう速さが跳ね返りの下限を越えたら、固まった後の壁と同じに跳ね返す（f8 = 固まる前と後で同じ応答）
			const int32 HitSer0 = ProtoHitSerial;
			const bool bWaveBnc = bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn);
			if (ProtoHitSerial != HitSer0) { ProtoHitKind = 3; }   // 🔴 監査 s2 L2: 進む壁の押しの当たり = 種類 3（壁 0 と分けて数える）
			if (bWaveBnc) { ++ProtoWaveBounces; }
			else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }
		}
		++WavePushSteps;
	}
}

#if !UE_BUILD_SHIPPING
bool UXGearCCMovement::DebugWavePushAt(const FVector& At, FVector& OutDelta)
{
	const FVector V0 = Velocity;
	const int64 N0 = WavePushSteps;
	Velocity = FVector::ZeroVector;   // 速さ 0 = 跳ね返りの枝へ入らない
	OutDelta = FVector::ZeroVector;
	WavePush(At, OutDelta, 0.f);
	Velocity = V0;
	WavePushSteps = N0;
	return !OutDelta.IsNearlyZero(0.01);
}
#endif

// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作（xgear.CCProto・既定 切）════
//   StepOnce の前の式には触らない（/fp:fast = 式の並びを変えない）。口が入で、人が乗る手元の自機（bProto = 機体が書く）の時だけ、下の別の関数で踏む。
//   地上（Space なし）: 無操作 = 牛歩 IdleMps・W = 通常の最高速（役の最高速 × NormK）へ加速・S = 後退・Ctrl = ブレーキ。横すべりは役の組のグリップのまま = 今と同じ握り。
//   ブースト（Space の間ずっと・残量なし）: 船体の向きへ一定の力で押され続ける（後ろから押す力）。抗力は速さに比例 = 行き着く速さ = 役の最高速 × BoostK。
//     横すべりの収まりは SlideGrip（小さい）= 向きを変えても進む向きはすぐには変わらない（カーリング・ドリフト）。
//   Shift（進行方向の固定 = 前から在る bHeadingLock）: 押している間 舵は 0。離した後 0.6 秒は舵の利き × ReturnK（向き直りの速さ）。
//   麻痺・ブースト不可・敵のアンカーフィールドは StepOnce の頭で bBoost を落としてある = 地上の式になる。速さの倍率（SpeedK・道・パネル）は VMaxMps に掛かっている。
FORCENOINLINE bool UXGearCCMovement::ProtoEnter()
{
	const bool bOk = !bLegacy && !bFrozen && !bAutoLand && !bFlying && !bDropping && DashT <= 0.f && (MoveKind == 1 || (NetMode == ECCNetMode::Local && !bBotIn && !bScript)) && FixedDt > 0.f;   /* 🔴 tune9 段 1: 型 1 = 刻む機体は全部（N-14）・型 0 の口の試作 = 前のまま人の手元の機体だけ */   // 🔴 tune8 3 回目: 固定の刻みの時だけ（刻みの番号で跳ね返りの門を見るため = 監査 軽い 1）
	if (!bOk) { bProtoBoost = false; ProtoPulseClk = 0.f; bProtoPulse = false; bProtoRampDone = false; }
	if (bOk && ProtoStepMark != SimSteps - 1) { bProtoRampDone = false; }   // 🔴 tune8 4 回目（監査 r4 軽い 4 (i)）: 前の刻みを試作の式で踏んでいない（口を入れ直した・宙から着地した・刻みの番号が戻った）= 着いた印を外す
	ProtoStepMark = bOk ? SimSteps : -1;   // 🔴 tune8 3 回目: 跳ね返りの門 = 「この刻みを試作の式で踏んだ」の印（刻みの番号）。宙の刻みはここを通らない = 番号が古いまま = 跳ね返りの側で弾く
	return bOk;
}

FORCENOINLINE void UXGearCCMovement::ProtoGround(float Dt, float YawDeg, const FVector& Fwd, const FVector& Right, FRotator& NewRot)
{
	const FProtoCfg& P = Proto;
	++ProtoSteps;
	// 🔴 tune8: 今のブーストの計器（飛行中だけ使う）を、地上の試作の間に回復させる = 今の式の「離している時」と同じ。空にした後のロックも外す
	bBoostLock = false;
	BoostIdleT = (MoveKind == 1) ? FMath::Min(BoostIdleT + Dt, FMath::Max(BoostIdleT, BoostRegenDelay)) : BoostIdleT + Dt;   // 🔴 tune9 段 1（監査 c）: 型 1 の地上 = 待ちを回復の待ちで止める（読む所は「≥ 待ち」だけ = 動きは同じ・変わらない間は送られない）
	if (BoostIdleT >= BoostRegenDelay) { BoostMeter = FMath::Min(1.f, BoostMeter + Dt / FMath::Max(BoostRegenSec, 0.05f)); }
	float VF = FVector::DotProduct(Velocity, Fwd) / M2Cm;
	float VR = FVector::DotProduct(Velocity, Right) / M2Cm;
	const float T = FMath::Clamp(Throttle, -1.f, 1.f);
	const float VNorm = VMaxMps * FMath::Clamp(P.NormK, 0.1f, 2.f);
	const float VBoost = FMath::Max(1.f, VMaxMps * FMath::Clamp(P.BoostK, 0.2f, 3.f));
	const bool bBoostNow = bBoost && !bBrake;
	if (ProtoBounceN > 0) { --ProtoBounceN; }   // 🔴 tune9 段 1: 窓 = 刻みの数（秒の引き算の丸めを両側で持たない）
	if (ProtoReturnN > 0) { --ProtoReturnN; }
	ProtoBounceHeat = FMath::Max(0.f, ProtoBounceHeat - Dt / 1.5f);
	const bool bBounceWin = ProtoBounceN > 0;
	if (bBoostNow)
	{
		++ProtoBoostSteps;
		if (P.BoostMode == 2) { ProtoBoostPulse(Dt, T, bBounceWin, VF, VR); }   // 🔴 tune8 3 回目: 一定の押す力 + 周期の加速（組 6〜8）
		else if (P.BoostMode == 1) { ProtoBoostFb(Dt, T, bBounceWin, VF, VR); }   // 🔴 tune8: 押す力が速さに応じて強くなる（組 3〜5）。組 0〜2 = 下の tune7 の式のまま
		else
		{
			const float Thr = FMath::Max(0.f, P.ThrustMps2);
			const float Drag = Thr / VBoost;                                  // 行き着く速さで釣り合う抗力 /s
			float Push = Thr * ((T < -0.5f) ? -0.5f : 1.f);                   // S = 後ろへ弱く押す
			if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }            // 補助 1: 跳ね返った直後は押さない（壁へ押し戻さない = 向きを立て直す間）
			VF += (Push - Drag * VF) * Dt;
			float G = FMath::Max(0.f, P.SlideGrip) + Drag;
			if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VBoost) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え
			VR *= FMath::Exp(-G * Dt);
		}
	}
	else
	{
		float Target, Rate;
		if (bBrake) { Target = 0.f; Rate = BrakeAccMps2 * FMath::Max(0.1f, P.BrakeK); }
		else if (T > 0.01f) { Target = T * VNorm; Rate = (VF < 0.f) ? BrakeAccMps2 : ((VF > Target) ? P.CoastMps2 : AccMps2 * FMath::Max(0.1f, P.AccK)); }
		else if (T < -0.01f) { Target = T * VNorm * RevRatioK; Rate = (VF > 0.f) ? BrakeAccMps2 : AccMps2 * FMath::Max(0.1f, P.AccK); }
		else { Target = FMath::Min(P.IdleMps, VNorm); Rate = (VF < 0.f) ? BrakeAccMps2 : ((VF > Target) ? P.CoastMps2 : AccMps2 * 0.5f); }   // 無操作 = 牛歩
		if (StakeKStep != 1.f && !bBrake) { StakeBite(T, VF, VNorm, Target, Rate); }   // 🔴 RI1 段 2b: 場の上の減速の食いつき（場の遅さの刻みだけ）
		ProtoPulseClk = 0.f; bProtoPulse = false; bProtoRampDone = false;   // 🔴 tune8 3 回目: Space を離した = 周期を止める（次に押した瞬間が 1 回目）
		if (P.bBounceAlways && bBounceWin && !bBrake)
		{
			// 🔴 tune8 3 回目: Space なしで跳ね返った直後の窓 = W も牛歩も掛けず、浮いている時と同じ収まりで流す（地上のグリップ 16 /s だと戻る速さが 0.06 秒で消える = 跳ね返って見えない）
			const float DragW = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VMaxMps * FMath::Clamp(P.BoostK, 0.2f, 3.f));
			const float KW = FMath::Exp(-(FMath::Max(0.f, P.SlideGrip) + DragW) * Dt);
			VF *= KW; VR *= KW;
		}
		else
		{
			VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);
			VR *= FMath::Exp(-Grip() * Dt);
		}
	}
	const bool bFxWas = bBoosting;
	bProtoBoost = bBoostNow;
	const bool bAccelNow = (P.BoostMode != 2) ? true : (P.bPulseOn ? bProtoPulse : !bProtoRampDone);   // 🔴 tune8 4 回目: 見えの出し方 2 = 加速している間だけ（周期あり = 周期の加速の間 / 周期なし = 上限に着くまで / 形 0・1 = Space の間 = 1 と同じ）
	bBoosting = bBoostNow && P.bBoostFx && (P.BoostFxMode != 2 || bAccelNow);
	if (bBoosting && !bFxWas) { ++BoostStarts; }
	if (bBoosting) { BoostUsedSec += Dt; }
	EnvMps = FMath::Max(VMaxMps, FMath::Sqrt(VF * VF + VR * VR));        // 口を切った時に前の式が跳ばない
	ProtoPeakSideMps = FMath::Max(ProtoPeakSideMps, FMath::Abs(VR));
	// ---- 舵（前と同じ式 + 倍率）----
	float WK = FMath::Clamp(P.TurnK, 0.1f, 4.f);
	if (ProtoReturnN > 0) { WK *= FMath::Clamp(P.ReturnK, 0.1f, 4.f); }
	if ((P.Assist & 4) != 0 && bBounceWin) { WK *= 1.5f; }                 // 補助 4: 跳ね返った直後は向きを立て直しやすく
	const float WFull = DesignYawRateDeg(VF, bBrake) * WK;
	float SteerEff = FMath::Clamp(Steer, -1.f, 1.f);
	if (bAimSteer && !bHeadingLock && AimSteerFullDeg > 0.f)
	{
		SteerEff = FMath::Clamp(SteerEff + FMath::FindDeltaAngleDegrees(YawDeg, AimWorldYawDeg) / AimSteerFullDeg, -1.f, 1.f);
	}
	SteerOut = SteerEff;
	const float WCmd = SteerEff * WFull * ((bBoostNow || VF >= -0.2f) ? 1.f : -1.f);   // 滑って後ろ向きに進んでいる間も、舵は照準の向きへ（逆に切らない）
	if (bProtoPrevLock && !bHeadingLock) { ProtoReturnN = FMath::RoundToInt(0.6f / FMath::Max(Dt, 0.001f)); }
	bProtoPrevLock = bHeadingLock;
	if (bHeadingLock) { YawRateDeg = 0.f; }
	else { YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag())); }
	NewRot = FRotator(0.f, YawDeg + YawRateDeg * Dt, 0.f);
	Velocity = (Fwd * VF + Right * VR) * M2Cm;
	FwdSpeedMps = VF;
	SideSpeedMps = VR;
}

// 🔴 tune8 段 B: ブーストの押す力が、その時の速さに応じて強くなる（Ric「早ければもっと早くという循環」）。
//   押す力 = 役の加速 × (FbBaseK + FbGain × 速さ ÷ 役の最高速) = 速さに比例して増える → 速さは指数で伸びる（時定数 = 役の最高速 ÷ (役の加速 × FbGain) 秒）。
//   抗力は置かない = 際限なく伸びる式 → 速さの上限（役の最高速 × CapK）の手前 15% で押す力をなめらかに 0 へ。上限なし（CapK ≤ 0）= 技術の天井 CeilMps。
//   横すべりの収まりは tune7 と同じ決まり（SlideGrip + 組の押す力 ÷ 組の行き着く速さ）= 強い組の滑りの手触りをそのまま保つ。
FORCENOINLINE void UXGearCCMovement::ProtoBoostFb(float Dt, float T, bool bBounceWin, float& VF, float& VR)
{
	const FProtoCfg& P = Proto;
	const float VRef = FMath::Max(1.f, VMaxMps);
	const float VCap = (P.CapK > 0.01f) ? VRef * P.CapK : FMath::Max(VRef, P.CeilMps);
	const float Sp = FMath::Sqrt(VF * VF + VR * VR);
	float A = AccMps2 * (FMath::Max(0.f, P.FbBaseK) + FMath::Max(0.f, P.FbGain) * Sp / VRef);
	A *= FMath::Clamp((VCap - Sp) / FMath::Max(0.5f, 0.15f * VCap), 0.f, 1.f);              // 上限の手前 15% でなめらかに 0 へ
	float Push = A * ((T < -0.5f) ? -0.5f : 1.f);                                          // S = 後ろへ弱く押す（tune7 と同じ）
	if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }                                 // 補助 1: 跳ね返った直後は押さない
	VF += Push * Dt;
	const float Sp2 = FMath::Sqrt(VF * VF + VR * VR);
	if (Sp2 > VCap && Sp2 > 0.01f) { const float K = FMath::Max(VCap, Sp2 - P.CoastMps2 * Dt) / Sp2; VF *= K; VR *= K; }   // 上限より速い（加速パネル・上限を下げた直後）= 落ちる率で上限へ
	const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));
	float G = FMath::Max(0.f, P.SlideGrip) + Drag;
	if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え（上限の速さに対して）
	VR *= FMath::Exp(-G * Dt);
	ProtoLastPushMps2 = Push;
	ProtoCapMps = VCap;
}

// 🔴 tune8 3 回目: Space = どの速さでも同じ強さの一定の押す力 + 周期ごとの短い加速（Ric「以前と変わらず一定加速、押し続けで定期的に加速周期あり」）。
//   周期の加速 = 押した瞬間と、その後 PeriodSec ごとに PulseSec 秒だけ、今の操作のブーストと同じ強さ（役の加速 × BoostAccK）。上限（役の最高速 × CapK）まで持ち上げる。
//   一定の押す力 = 役の加速 × BaseAccK。届くのは巡航の速さ（上限 × CruiseK）まで。巡航より速い間は 役の加速 × OverDecK でゆっくり落ちる = 上限に着いた後も周期ごとに「持ち上がって戻る」が続く。
//   W を押している間は、通常の最高速までは W の加速（今の操作と同じ）も効く = 止まった所から W + Space は W より遅くならない。
//   横すべりの収まりは組 3〜5 と同じ決まり（強い組の滑りの手触り）。
FORCENOINLINE void UXGearCCMovement::ProtoBoostPulse(float Dt, float T, bool bBounceWin, float& VF, float& VR)
{
	const FProtoCfg& P = Proto;
	const float VRef = FMath::Max(1.f, VMaxMps);
	const float VCap = (P.CapK > 0.01f) ? VRef * P.CapK : FMath::Max(VRef, P.CeilMps);
	const float VCruise = VCap * FMath::Clamp(P.CruiseK, 0.1f, 1.f);
	const float Per = FMath::Max(0.2f, P.PeriodSec);
	const bool bPulse = P.bPulseOn && FMath::Fmod(ProtoPulseClk, Per) < FMath::Clamp(P.PulseSec, 0.f, Per);
	if (bPulse && !bProtoPulse) { ++ProtoPulses; }
	bProtoPulse = bPulse;
	ProtoPulseClk += Dt;
	const float Sp = FMath::Sqrt(VF * VF + VR * VR);
	const float Lim = bPulse ? VCap : VCruise;
	// 🔴 tune8 4 回目: 一定の押す力 = 止まった所（牛歩）から RampSec 秒で上限（Ric「ブースト後 2.0 秒で最高速度」）/ RampSec 0 = 3 回目のまま（役の加速 × BaseAccK）
	const float BaseA = (P.RampSec > 0.01f) ? FMath::Max(0.f, VCap - FMath::Clamp(P.IdleMps, 0.f, VCap)) / P.RampSec : AccMps2 * FMath::Max(0.f, P.BaseAccK);
	float Push = (Sp < Lim) ? (bPulse ? AccMps2 * BoostAccK * FMath::Max(0.f, P.PulseK) : BaseA) : 0.f;
	if (T > 0.01f && VF < VRef * FMath::Clamp(P.NormK, 0.1f, 2.f)) { Push = FMath::Max(Push, AccMps2 * FMath::Max(0.1f, P.AccK)); }   // W = 通常の最高速までは W の加速
	if (T < -0.5f) { Push *= -0.5f; }                                                     // S = 後ろへ弱く押す（tune7 と同じ）
	if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }                                 // 補助 1: 跳ね返った直後は押さない
	VF += Push * Dt;
	const float Sp2 = FMath::Sqrt(VF * VF + VR * VR);
	if (Sp2 > 0.01f)
	{
		float Want = Sp2;
		if (Sp2 > VCap) { Want = (Sp <= VCap) ? VCap : FMath::Max(VCap, Sp2 - P.CoastMps2 * Dt); }                 // 上限は越えない（越えていた時は落ちる率で上限へ）
		else if (!bPulse && Sp2 > VCruise) { Want = FMath::Max(VCruise, Sp2 - AccMps2 * FMath::Max(0.f, P.OverDecK) * Dt); }   // 巡航より速い間はゆっくり落ちる
		if (StakeKStep != 1.f && Sp2 > VCap) { Want = StakeBiteCap(Sp2, VCap, Want, Dt); }   // 🔴 RI1 段 2b: 場の上 = 上限（× 0.60）へ確かに落とす
		if (Want != Sp2) { const float K = Want / Sp2; VF *= K; VR *= K; }
	}
	const float Drag = FMath::Max(0.f, P.ThrustMps2) / FMath::Max(1.f, VRef * FMath::Clamp(P.BoostK, 0.2f, 3.f));
	float G = FMath::Max(0.f, P.SlideGrip) + Drag;
	if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VCap) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え
	VR *= FMath::Exp(-G * Dt);
	const float SpEnd = FMath::Sqrt(VF * VF + VR * VR);
	if (SpEnd >= Lim - 0.05f) { bProtoRampDone = true; }              // 🔴 tune8 4 回目: その時の行き着く速さ（周期の加速の間 = 上限・ほか = 巡航）に着いた（見えの出し方 2 の印・監査 r4 軽い 4 (ii)）
	else if (SpEnd < 0.9f * Lim) { bProtoRampDone = false; }          // その時の行き着く速さの 90% を切った = また加速している（壁の後など）
	ProtoLastPushMps2 = Push;
	ProtoCapMps = VCap;
}

// 🔴 tune8 3 回目: 敵の拠点の手前の見えない壁（区画の円の縁へ押し戻す所）でも跳ね返す。N = 区画の中心から外向き・Vn < 0 = 内向きの速さ（壁の Into と同じ向きの決まり）
FORCENOINLINE bool UXGearCCMovement::ProtoZoneBounce(float Nx, float Ny, float Vn)
{
	const bool bLive = (bProtoBoost || Proto.bBounceAlways) && ProtoStepMark == SimSteps && !bDropping && !bFlying && DashT <= 0.f;   // この刻みを試作の式で踏んだ時だけ（宙から着地した刻み・突進を始めた刻みは跳ね返さない = 監査 tune8 3 回目 軽い 1・2）
	if (Vn < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 2; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Vn / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; bProtoHitRim = false; }
	const float MinMps = Proto.BounceMinMps * (((Proto.Assist & 8) != 0) ? (1.f + ProtoBounceHeat) : 1.f);
	if (!Proto.bZoneBounce || !bLive || Vn >= -MinMps * M2Cm) { return false; }
	float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);
	if (Proto.BounceMaxMps >= 0.f && -Vn * E > Proto.BounceMaxMps * M2Cm) { E = Proto.BounceMaxMps * M2Cm / -Vn; }
	Velocity.X -= Nx * Vn * (1.f + E);
	Velocity.Y -= Ny * Vn * (1.f + E);
	ProtoBounceN = FMath::Max(0, FMath::RoundToInt(Proto.BounceCutS / FMath::Max(FixedDt, 0.001f)));
	ProtoBounceHeat += 1.f;
	ProtoLastBounceMps = -Vn * E / M2Cm;
	++ProtoBounces;
	++ProtoZoneBounces;
	ProtoLastBouncePos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector; ProtoLastBounceNrm = FVector2D(Nx, Ny);   // 🔴 tune9 段 1（診断だけ）: 見えない壁 = 区画の外向き = 自由な側
	bProtoHitBounced = true;
	return true;
}

// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (b)）: 型 1 の落とし口の縁 = 橋の葉（タグ CCK_CLS_BR_<名>_LEAF）のうち、落とし口の外接円 + 4.5 m の内の当たり
//    = 跳ね返さず前（型 0）の「滑る」応答（盤面 B: 葉の車線から全開で入ると縁で跳ね返って入る速さが 7.4 m/s に落ちた = REPORT_tune9 §6-4 m）。盤面の静的な物だけを読む = サーバーと予測で同じ
static FORCENOINLINE bool CCRimSlideHit(const FHitResult& H)   // 🔴 監査 s2 L9: StepOnce の中へ展開させない（§5t b274 の作法）
{
	const AActor* A = H.GetActor();
	if (!A) { return false; }
	bool bLeaf = false;
	for (const FName& Tg : A->Tags) { const FString S = Tg.ToString(); if (S.StartsWith(TEXT("CCK_CLS_BR_")) && S.Contains(TEXT("_LEAF"))) { bLeaf = true; break; } }
	if (!bLeaf) { return false; }
	return XGearCCExt::HatchAt(FVector2D(H.Location.X / 100.f, -H.Location.Y / 100.f), 4.5f) >= 0;
}

FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into, bool bRimSlide)
{
	// 壁（縁の落下止めも）: 組 0〜5 = Space で浮いている間だけ跳ね返る（Ric の答え）・組 6〜8 = Space なしでも（Ric 2026-12-12）。面へ向かう成分を Bounce 倍で戻す・沿う成分はそのまま。遅い当たりは前の壁の応答
	const float MinMps = Proto.BounceMinMps * (((Proto.Assist & 8) != 0) ? (1.f + ProtoBounceHeat) : 1.f);   // 補助 8: 続けて跳ね返るほど下限が上がる
	// 🔴 tune8 3 回目: Space を押していなくても跳ね返る組（bBounceAlways）。組 0〜5 = Space の間だけ
	const bool bLive = (bProtoBoost || Proto.bBounceAlways) && ProtoStepMark == SimSteps && !bDropping && !bFlying && DashT <= 0.f;   // この刻みを試作の式で踏んだ時だけ（宙から着地した刻み・突進を始めた刻みは跳ね返さない = 監査 tune8 3 回目 軽い 1・2）
	if (Into < -1.f * M2Cm) { ++ProtoHitSerial; ProtoHitKind = 0; ProtoHitInMps = Velocity.Size2D() / M2Cm; ProtoHitIntoMps = -Into / M2Cm; bProtoHitBounced = false; bProtoHitSpace = bProtoBoost; bProtoHitRim = bRimSlide; }
	if (!bLive || Into >= -MinMps * M2Cm) { return false; }
	if (bRimSlide) { ++ProtoRimSlides; return false; }   // 🔴 tune9 段 2: 落とし口の縁 = 跳ね返さない = 呼び手が前の「滑る」応答を通る
	float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);
	if (Proto.BounceMaxMps >= 0.f && -Into * E > Proto.BounceMaxMps * M2Cm) { E = Proto.BounceMaxMps * M2Cm / -Into; }   // 🔴 tune8: 戻る速さの上限（速い当たりで強く跳ね返りすぎない）
	Velocity -= N2 * (Into * (1.f + E));
	ProtoBounceN = FMath::Max(0, FMath::RoundToInt(Proto.BounceCutS / FMath::Max(FixedDt, 0.001f)));
	ProtoBounceHeat += 1.f;
	ProtoLastBounceMps = -Into * E / M2Cm;
	++ProtoBounces;
	bProtoHitBounced = true;
	ProtoLastBouncePos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector; ProtoLastBounceNrm = FVector2D(N2.X, N2.Y);   // 🔴 tune9 段 1（診断だけ）: 当たった面の向き = 自由な側
	return true;
}

// 🔴 tune9 段 1 の道具 ②（診断だけ）: 刻みごとの速さ。側 = S サーバーの遠くの機体 / C 自機の予測（実の刻み・踏み直しは出さない）/ L 台本の機体（スタンドアロン）。番号 = 使った入力の番号（台本の機体 = 台本の刻み）
//   x・y = 盤面の m（世界の x ÷ 100・− y ÷ 100）。cap = 今の上限（型 1 の Space の刻み）・bn / rn = 窓の残りの刻み・bnc = 跳ね返った数・hit = 当たりの通し番号
//   🔴 RI1 段 2b: 側 H = 1 台の人の機体。後ろの 5 欄 = 場の倍率（最後の刻み）・場の円の内か（ビット）・中心から m（−1 = 場なし）・遅さの残り 秒・刻みの時計
FORCENOINLINE int32 UXGearCCMovement::StakeGeoDiag(float& OutDistM) const
{
	OutDistM = -1.f;
	if (!UpdatedComponent || NStake <= 0) { return 0; }
	const FVector L = UpdatedComponent->GetComponentLocation();
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	int32 In = 0;
	for (int32 i = 0; i < NStake; ++i)
	{
		const float D = float(FVector::Dist2D(L, StakePosCm[i])) / 100.f;
		if (OutDistM < 0.f || D < OutDistM) { OutDistM = D; }
		if (D <= StakeRm[i] && Tc >= double(StakeT0S[i]) && Tc < double(StakeEndS[i])) { In |= (1 << i); }
	}
	return In;
}

FORCENOINLINE void UXGearCCMovement::LogSpdStep(uint32 Seq)
{
	if (!UpdatedComponent) { return; }
	const FVector L = UpdatedComponent->GetComponentLocation();
	const TCHAR* Side = (NetMode == ECCNetMode::ServerRemote) ? TEXT("S") : ((NetMode == ECCNetMode::ClientOwn) ? TEXT("C") : (bScript ? TEXT("L") : TEXT("H")));
	float StkD = -1.f;
	const int32 StkIn = StakeGeoDiag(StkD);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SPD] %s %s step=%lld seq=%u v=%.4f vf=%.4f vr=%.4f thr=%.3f str=%.3f bst=%d brk=%d lock=%d boosting=%d up=%d bn=%d rn=%d bnc=%d hit=%d cap=%.3f x=%.3f y=%.3f yaw=%.3f k=%d fly=%d dash=%d stk=%.2f in=%d fd=%.2f left=%.2f clk=%d"),
	       Side, GetOwner() ? *GetOwner()->GetName() : TEXT("?"), SimSteps, Seq, float(Velocity.Size2D()) / 100.f, FwdSpeedMps, SideSpeedMps, Throttle, Steer, bBoost ? 1 : 0, bBrake ? 1 : 0, bHeadingLock ? 1 : 0,
	       bBoosting ? 1 : 0, bProtoBoost ? 1 : 0, ProtoBounceN, ProtoReturnN, ProtoBounces, ProtoHitSerial, ProtoCapMps, float(L.X) / 100.f, float(-L.Y) / 100.f, float(UpdatedComponent->GetComponentRotation().Yaw), int32(MoveKind), bFlying ? 1 : 0, (DashT > 0.f) ? 1 : 0, StakeKStep, StkIn, StkD, StakeSlowLeftSec(), ClkStep);
}

// 🔴 RI1 段 4（DESIGN_ri1.md §16.17 D・設計の監査 F-1・F-2）: ストアの長押しの数え。96 に届いた刻みで「満ちた」を留める（RdmFullItem）= 規則は回りごとに留めを読む（2 巡目 破り 1）
//   a 決めた後は離すまで数えない（刻みの中で解くのは「本物の入力の刻みで、買う長押しのビットが 0」の時だけ。ほかに解くのは 2 つ = 規則が撃破・復帰の回りに留めを捨てる RdmDropFull〔留めが在る時だけ〕・段 4b の F-3〔本物の刻みで、決めた品の番号 RdmRelItem（0 でない）と違う番号が届いた時〕= 入力が途切れて空の入力で踏んだ刻みでは解かない）
//   b 本物でない刻み（抜けの埋め・当て推量）は足さない。V の押した瞬間も本物の刻みだけで見る（途切れの後に 2 度立たない）
void UXGearCCMovement::RdmCountStep()
{
	const bool bReal = bStepReal;
	bStepReal = false;   // 次の刻みは、入力を置く所が立て直す
	bStepFill = false;   // 🔴 RI1 段 5b A-1: 同じ（PanVStep はこの関数より前に読む）
	if (bReal && bRdmBuy) { ++RdmInBuyN; if (bRdmNeedRel && !(RdmRelItem != 0 && RdmItem != RdmRelItem)) { ++RdmInHeldN; } }   // 🔴 段 5a D: 計器（届いた・離すまで数えないで数えなかった）
	if (bReal && bRdmUse) { ++RdmInUseN; }
	if (!bRdmBuy)
	{
		RdmHoldN = 0; RdmHoldGuessN = 0; RdmHoldItem = 0;
		if (bReal) { bRdmNeedRel = false; }
	}
	else if (bRdmNeedRel && !(bReal && RdmRelItem != 0 && RdmItem != RdmRelItem)) { }   // 実装の監査 1 巡目 3-3: 決めた品が在る時だけ（留めを消す口の後 = 0 = 離すまで解かない）
	else if (bRdmNeedRel) { bRdmNeedRel = false; ++RdmRelItemN; RdmHoldItem = RdmItem; RdmHoldN = 1; RdmHoldGuessN = 0; }   // 🔴 段 4b（§16.18 H の F-3）: 押したまま別の枠のキー = 品の番号が替わった本物の刻み = 新しい品を 1 から数える
	else if (RdmItem != RdmHoldItem) { RdmHoldItem = RdmItem; RdmHoldN = bReal ? 1 : 0; RdmHoldGuessN = bReal ? 0 : 1; }
	else if (bReal)
	{
		++RdmHoldN;
		if (RdmHoldN >= XGearCC::Rdm::HoldSteps)
		{
			// 満ちた = この刻みで留める（規則がまだ前の留めを読んでいなければ足さない = 1 つだけ）。a: 決めた後は、買う長押しのビットが 0 になるまで数えない
			if (RdmFullItem == 0) { ++RdmReachN; RdmFullItem = RdmHoldItem; RdmFullN = RdmHoldN; RdmFullGuessN = RdmHoldGuessN; }
			else { ++RdmFullBusyN; }
			bRdmNeedRel = true; RdmHoldN = 0; RdmHoldGuessN = 0;
			RdmRelItem = RdmHoldItem;   // 🔴 段 4b: 決めた時の品の番号（これと違う番号が届くまで・離すまで数えない）
		}
	}
	else { ++RdmHoldGuessN; }
	if (bReal)
	{
		if (bRdmUse && !bPrevRdmUse && RdmUseEdge < 255) { ++RdmUseEdge; }
		bPrevRdmUse = bRdmUse;
	}
}

void UXGearCCMovement::StepOnce(float Dt)
{
	// 🔴 段 3: 動けない = この刻みの間だけ入力を捨ててブレーキ（サーバーも予測も同じ）。入力の欄そのものは書き潰さない = 刻みの終わりに戻す（監査 B-2:
	//    潰すと、クライアントが次の刻みの入力を潰れた欄から作って「前後 0・ブレーキ」を番号つきで送っていた）
	const FCCInput FrozenKeep = MakeInput();
	const bool bFrozenStep = bFrozen;
	if (bFrozenStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }
	// 🔴 段 4: スキルが運動に効かせる物（状態の欄）= この刻みの間だけ: 麻痺（舵・ブースト・照準へ舵が止まる）・ブースト不可・速さの倍率（最高速とブーストの最高速に掛ける）
	bInSlowField = false;
	if (NSlow > 0 && UpdatedComponent)
	{
		const FVector L0 = UpdatedComponent->GetComponentLocation();
		for (int32 i = 0; i < NSlow; ++i) { if (FMath::Abs(float(L0.Z) - SlowZCm[i]) <= 600.f && FVector2D::DistSquared(FVector2D(L0.X, L0.Y), SlowCm[i]) <= SlowRCm[i] * SlowRCm[i]) { bInSlowField = true; break; } }
	}
	// 🔴 docs/78 §5t: 追い風の道（/fp:fast = 前の式の並びを変えない = 道が在るときだけ別の関数）
	RoadKStep = (NRoad > 0 && UpdatedComponent) ? RoadFactor() : 1.f;
	if (bPanVOn && UpdatedComponent) { PanVStep(); }   // 🔴 RI1 段 5b A-1: 品の加速パネル（V）を刻みの中で受ける（別の関数 = 前の式の並びを変えない・切の時は呼ばない）
	PanKStep = (bPanTune && UpdatedComponent) ? PanelFactor(Dt) : 1.f;   // 🔴 docs/78 §5z-17: 加速パネル（ビット 128 の時だけ別の関数 = 切の時は前の式のまま）
	StakeKStep = ((NStake > 0 || StakeSlowClk > 0) && UpdatedComponent) ? StakeFactor() : 1.f;   // 🔴 RI1 段 2: スローフィールドの杭（区画が在る時・遅い間だけ別の関数 = 口 0 は前の式のまま）
	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f);
	if (RoadKStep != 1.f) { SpeedKStep *= RoadKStep; }   // 🔴 /fp:fast = 前の式に掛け算を足さない（道の上の時だけ）
	if (PanKStep != 1.f) { SpeedKStep *= PanKStep; }
	if (StakeKStep != 1.f) { SpeedKStep *= StakeKStep; }   // 🔴 RI1 段 2: 杭の減速（最高速とブーストの最高速 × 倍率・ブーストは使える）
	const bool bNoBoostStep = bNoBoost || bInSlowField;
	const bool bSkillStep = bStun || bNoBoostStep;
	if (bStun) { Steer = 0.f; bBoost = false; bAimSteer = false; }
	if (bNoBoostStep) { bBoost = false; }
	const float KeepVMax = VMaxMps, KeepBoostVMax = BoostVMaxMps;
	if (!FMath::IsNearlyEqual(SpeedKStep, 1.f)) { VMaxMps *= SpeedKStep; BoostVMaxMps *= SpeedKStep; }
	const bool bAutoStep = bAutoLand;   // 🔴 飛行の自動着地 = 入力を捨ててブレーキ（進むのは下の飛行の枝）
	if (bAutoStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }
	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep || bAutoStep) { ApplyInput(FrozenKeep); } };
	// 🔴 段 4: スキルの押した瞬間は刻みの中で留める（規則はフレームごと = サーバーは 1 フレームに 2 刻み以上使う。フレームで比べると短い押しが落ちる）
	if (bSkillQ && !bPrevSkQ) { SkillEdge |= 1; SkillEdgeQClk = ClkStep; if (NWave > 0) { NoteOwnWaveQ(); } }   // 🔴 監査 β §5t 破-A
	if (bSkillE && !bPrevSkE) { SkillEdge |= 2; }
	if (bSkillF && !bPrevSkF) { SkillEdge |= 4; }
	if (bSkillAlt && !bPrevSkAlt) { SkillEdge |= 8; }
	// 🔴 監査 段 4 波 2 の B-1: 壁の下見の向きは刻みの中で数える（フレームの最後の入力で見ない）
	const bool bAltDown = bSkillAlt && !bPrevSkAlt;   // 右クリックの押した瞬間（飛行の入り切り・着地の指定）
	const bool bQDown = bSkillQ && !bPrevSkQ;         // Q の押した瞬間（突進）
	if (bSkillQ && !bPrevSkQ) { bSkOptV = false; }
	if (bSkillQ && bSkillAlt && !bPrevSkAlt) { bSkOptV = !bSkOptV; }
	if (!bSkillQ && bPrevSkQ) { SkillEdge |= 16; }
	if (!bSkillE && bPrevSkE) { SkillEdge |= 32; }
	if (!bSkillF && bPrevSkF) { SkillEdge |= 64; }
	if (!bSkillAlt && bPrevSkAlt) { SkillEdge |= 128; }
	// 🔴 監査 段 4 波 1 の B-2: 向きも刻みの中で留める（スキルのビットが立っている刻み = 向きが包みに乗っている刻み）
	if (bSkillQ || bSkillE || bSkillF || bSkillAlt) { SkAimYawDeg = FireYawDeg; SkAimPitchDeg = FirePitchDeg; }
	bPrevSkQ = bSkillQ; bPrevSkE = bSkillE; bPrevSkF = bSkillF; bPrevSkAlt = bSkillAlt;
	RdmCountStep();   // 🔴 RI1 段 4: ストアの長押しの数え（整数だけ・運動の式は読まない）
	const FRotator Rot = UpdatedComponent->GetComponentRotation();
	const FVector Fwd = FRotator(0.f, Rot.Yaw, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);

	// 🔴 C-4H 段 3: 自由落下（xgear.CCAirRule 1）の宙 = 推さない・曲がらない・ブーストしない。水平の速度は縁を越えたときのまま
	const bool bAir = bDropping && GXGearCCAirRule == 1 && !(GXGearCCAirSupport != 0 && bFallSupported && !bFallTipping);   // 🔴 縁から滑り落ちている間は宙のまま
	FRotator NewRot(0.f, Rot.Yaw, 0.f);
	if (bAir)
	{
		bBoosting = false;
		YawRateDeg *= FMath::Exp(-Dt / 0.15f);
		NewRot = FRotator(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);
		Velocity.Z = 0.f;
		FwdSpeedMps = FVector::DotProduct(Velocity, Fwd) / M2Cm;
		SideSpeedMps = FVector::DotProduct(Velocity, Right) / M2Cm;
	}
	else if (bProto && ProtoEnter()) { ProtoGround(Dt, Rot.Yaw, Fwd, Right, NewRot); }   // 🔴 tune7 段 B: 操作の試作（口が切 = bProto は偽 = 下の前の式そのまま）
	else
	{
		// ---- 前後 ----
		float VF = FVector::DotProduct(Velocity, Fwd) / M2Cm;
		float VR = FVector::DotProduct(Velocity, Right) / M2Cm;
		float T = FMath::Clamp(Throttle, -1.f, 1.f);
		// ---- 🔴 C-4H: ブースト（Shift）。計器が残っている間だけ効く・空にしたら離すまで再点火しない・点火には BoostMinStart 以上が要る ----
		{
			const bool bWant = bBoost && !bBrake && HasBoost();
			if (!bBoost) { bBoostLock = false; }
			const bool bWas = bBoosting;
			if (bWant && !bBoostLock && (bBoosting || BoostMeter >= BoostMinStart || bBoostInfinite))
			{
				bBoosting = true;
				BoostIdleT = 0.f;
				BoostUsedSec += Dt;
				if (!bBoostInfinite)
				{
					BoostMeter -= Dt / FMath::Max(BoostSec, 0.05f);
					if (BoostMeter <= 0.f) { BoostMeter = 0.f; bBoosting = false; bBoostLock = true; }
				}
			}
			else
			{
				bBoosting = false;
				BoostIdleT += Dt;
				if (BoostIdleT >= BoostRegenDelay) { BoostMeter = FMath::Min(1.f, BoostMeter + Dt / FMath::Max(BoostRegenSec, 0.05f)); }
			}
			if (bBoosting && !bWas) { ++BoostStarts; }
			if (bBoosting) { T = 1.f; }   // ブースト = 前へ全開
		}
		const float VTop = bBoosting ? BoostVMaxMps : VMaxMps;
		float Target = (T >= 0.f) ? T * VTop : T * VMaxMps * RevRatioK;
		float Rate;
		if (bBrake)
		{
			Target = 0.f;
			Rate = BrakeAccMps2;
		}
		else if (FMath::IsNearlyZero(T))
		{
			Rate = CoastAccMps2;
		}
		else if (FMath::Abs(Target) > FMath::Abs(VF) && (Target * VF >= 0.f))
		{
			Rate = bBoosting ? AccMps2 * BoostAccK : AccMps2;   // 同じ向きへ速くする
		}
		else if (!bLegacy && T > 0.f && VF > 0.f)
		{
			Rate = (SpeedKStep < 0.999f) ? FMath::Max(OverBleedMps2, XGearCC::Skill::SlowBiteMps2) : OverBleedMps2;   // 🔴 C-4H: 前へ押したまま目標より速い（🔴 段 4: 減速の間は食いつきの速さで）（ブーストの後・スロットルを戻した）= ゆるく戻る
			if (StakeKStep != 1.f) { Rate = StakeBiteRate(Rate); }   // 🔴 RI1 段 2b: 場の上
		}
		else
		{
			Rate = BrakeAccMps2;                // 逆向きへ入れた・目標より速い = 止める側
		}
		VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);
		if (bPanShort && bPanTune && PanT > 0.f) { PanShortApply(VF, Target, T, Dt); }   // 🔴 tune3（docs/78 §5z-20）: 別の関数（前の式の並びを変えない）

		// ---- 横すべり ----
		VR *= FMath::Exp(-Grip() * Dt);
		// 合計の速さ（前後 + 横）を最高速で頭打ちにする。横すべりのぶん前後が落ちる = 曲がると少し遅くなる。
		// これが無いと、舵いっぱいの旋回で合計の速さが最高速を 6% 超えた（計測で見つけた = 旋回の点の円の当てはめ ≠ v/ω）
		// 🔴 C-4H: 頭打ち = EnvMps（ブースト中 = ブーストの最高速・切った後は OverBleed で最高速へ戻る）。組 0 は最高速のまま
		if (bLegacy) { EnvMps = VMaxMps; }
		// 🔴 段 4: 減速（SpeedK < 1）が掛かった刻みに頭打ちを一瞬で切らない = 食いつきの速さで下げる。減速が無いときは前と同じ式
		else if (bBoosting) { EnvMps = (SpeedKStep < 0.999f && EnvMps > BoostVMaxMps) ? FMath::FInterpConstantTo(EnvMps, BoostVMaxMps, Dt, XGearCC::Skill::SlowBiteMps2) : BoostVMaxMps; }
		else { EnvMps = FMath::Max(VMaxMps, FMath::FInterpConstantTo(FMath::Max(EnvMps, VMaxMps), VMaxMps, Dt, (SpeedKStep < 0.999f) ? FMath::Max(OverBleedMps2, XGearCC::Skill::SlowBiteMps2) : OverBleedMps2)); }
		if (StakeKStep != 1.f && !bLegacy) { StakeBiteEnv(Dt); }   // 🔴 RI1 段 2b: 場の上
		if (VF > 0.f && VF * VF + VR * VR > EnvMps * EnvMps)
		{
			VF = FMath::Sqrt(FMath::Max(0.f, EnvMps * EnvMps - VR * VR));
		}

		// ---- 舵 ----
		const float WFull = DesignYawRateDeg(VF, bBrake);
		float SteerEff = FMath::Clamp(Steer, -1.f, 1.f);
		if (bAimSteer && !bHeadingLock && AimSteerFullDeg > 0.f)
		{
			SteerEff = FMath::Clamp(SteerEff + FMath::FindDeltaAngleDegrees(Rot.Yaw, AimWorldYawDeg) / AimSteerFullDeg, -1.f, 1.f);   // 🔴 完成フェーズ 段 1: 照準へ舵（刻みの中）
		}
		SteerOut = SteerEff;
		const float WCmd = SteerEff * WFull * ((VF >= (bLegacy ? 0.f : -0.2f)) ? 1.f : -1.f);
		if (bHeadingLock)
		{
			YawRateDeg = 0.f;   // 🔴 C-4H 段 2: 自由アングル = 進行方向を固定（押した瞬間に回っていた分も止める = 舵の遅れのぶん回り続けない）。壁の応答（縁で機首を寄せる）は物理なので残す
		}
		else
		{
			YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag()));
		}
		NewRot = FRotator(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);

		// 速度は世界の中のベクトルとして持つ（向きが先に回る → 次のフレームで横の成分が出る = 横すべり）
		Velocity = (Fwd * VF + Right * VR) * M2Cm;
		FwdSpeedMps = VF;
		SideSpeedMps = VR;
	}

	// ---- 床からの高さ ----
	const FVector Cur = UpdatedComponent->GetComponentLocation();
	FVector Delta = Velocity * Dt;
	// 🔴 段 4 波 4: 突進（アサルト）= 自分で始める = 予測する。0.35 秒の間、照準の向き（2D）へ 22 m ぶんの速さで進む（壁は下の掃きが止める）
	DashCdT = FMath::Max(0.f, DashCdT - Dt);
	if (bDashRole && bQDown && DashCdT <= 0.f && DashT <= 0.f && !bFrozen && !bStun && !bSilence && !bFlying)
	{
		const float Yd = FMath::DegreesToRadians(FireYawDeg);
		DashDirX = FMath::Cos(Yd); DashDirY = FMath::Sin(Yd);
		DashT = XGearCC::Skill::DashSec;
		DashCdT = XGearCC::Skill::DashCdSec;
		++DashStarts;
	}
	if (DashT > 0.f)
	{
		const float Use = FMath::Min(DashT, Dt);
		const float Vd = XGearCC::Skill::DashDistM * 100.f / XGearCC::Skill::DashSec;
		Delta.X = DashDirX * Vd * Use;
		Delta.Y = DashDirY * Vd * Use;
		DashT -= Dt;
	}
	// 🔴 段 4 波 4: 外からの押し（規則が書いた速さを、残りの秒に比例して足す）
	if (ExtT > 0.f)
	{
		const float Ke = ExtT / FMath::Max(ExtT0, 0.01f);
		Delta.X += ExtVX * Ke * Dt;
		Delta.Y += ExtVY * Ke * Dt;
		ExtT -= Dt;
	}
	if (bPushOn && !bFrozen && NOthers > 0)
	{
		// 🔴 段 4: 他機との重なりを離す（両側で同じ式。壁は下の掃きが止める）
		FVector2D Push(0.f, 0.f);
		for (int32 i = 0; i < NOthers; ++i)
		{
			const FVector2D D(Cur.X - OtherCm[i].X, Cur.Y - OtherCm[i].Y);
			const float Dist = float(D.Size()), Sum = PushRCm + OtherRCm[i];
			if (Dist >= Sum) { continue; }
			const float Yr = FMath::DegreesToRadians(float(UpdatedComponent->GetComponentRotation().Yaw));
			const FVector2D N = (Dist > 1.f) ? (D / Dist) : FVector2D(-FMath::Sin(Yr), FMath::Cos(Yr));   // 真上に重なったら自分の右へ
			Push += N * FMath::Min(XGearCC::PushCapMps * 100.f, (Sum - Dist) * XGearCC::PushPerSec);
		}
		if (!Push.IsNearlyZero())
		{
			const float Sz = float(Push.Size());
			if (Sz > XGearCC::PushCapMps * 100.f) { Push *= XGearCC::PushCapMps * 100.f / Sz; }
			Delta.X += Push.X * Dt;
			Delta.Y += Push.Y * Dt;
			++PushSteps;
		}
	}
	// 🔴 docs/78 §5t: 進む壁 = 厚み（+ 自分の半径）の中に入った分を押し出す。🔴 /fp:fast = StepOnce の式の並びを変えない = 呼ばれたときだけ走る別の関数（WavePush）
	if (NWave > 0 && !bFrozen) { WavePush(FVector(Cur), Delta, Dt); }
	float WantZ = float(Cur.Z);
	bool bFlyStep = false;
	if (bFlightRole)
	{
		// 🔴 段 4 波 3: 飛行（docs/89 §13.3）。全部この刻みの中 = サーバーと予測が同じ判定
		using namespace XGearCC;
		const bool bInNoFly = bNoFlyOn && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm; const bool bInCoreR = bFlyTune && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm;   // 🔴 §5z-15: 飛行禁止はやめたが、落とし口の降下の間は引っ掛かりの網を働かせない（監査 B-3 のまま）
		bool bWantLand = false;
		if (bAltDown && !bFrozen && !bStun)
		{
			if (!bFlying)
			{
				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping && !bSilence && !(bFlyTune && FlyRingBlocked(FVector2D(Cur.X, Cur.Y))))   /* 🔴 監査 2 判断できない 3: 輪の帯（入口の外）の中では飛び始められない */ { bFlying = true; bAutoLand = false; bFlyDesc = false; bFlyGraced = false; FlyAutoT = 0.f; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }
			}
			else if (FlyGraceT > 0.f && !bAutoLand)
			{
				FVector2D Pt;
				if (FlyDesignate(Cur, Pt)) { bAutoLand = true; FlyAutoT = 0.f; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyDesignates; }
			}
			else if (bFlyDesc && !bAutoLand) { bFlyDesc = false; }   // 降下の間の右クリック = 降下をやめる
			else if (!bAutoLand) { bWantLand = true; }
		}
		// 安全の網: 飛んでいないのに「落下中・支えられている」が続く = 柵や縁の上に引っ掛かった → 飛行へ戻して、近い降りてよい床へ降り直す
		FlyStuckT = (!bFlying && !bInNoFly && !bInCoreR && bDropping && (bFallSupported || DropT > 2.5f)) ? (FlyStuckT + Dt) : 0.f;   // 🔴 監査 B-3: コアの円の内（落とし口の降下）では働かない   // 支えられたまま 0.7 秒・または落下が 2.5 秒を越えた
		if (FlyStuckT >= 0.7f)
		{
			FlyStuckT = 0.f;
			bFlying = true;
			bAutoLand = false;
			bFlyDesc = false;
			bFlyGraced = true;
			FlyAutoT = 0.f;
			FlyGraceT = 0.05f;   // すぐ自動で探す（EN は使わない）
			bDropping = false;
			bFallSupported = false;
			++FlyUnstucks;
		}
		if (bFlying && FlyGraceT <= 0.f)
		{
			FlyEN = FMath::Max(0.f, FlyEN - Skill::FlyEnPerSec * Dt);
			FlyIdleT = 0.f;
			if (FlyEN <= 0.f) { bWantLand = true; }
		}
		else if (!bFlying)
		{
			FlyIdleT += Dt;
			if (FlyIdleT >= Skill::EnRegenWaitSec) { FlyEN = FMath::Min(100.f, FlyEN + Skill::EnRegenPerSec * Dt); }
		}
		if (bFlying)
		{
			float Zf = 0.f;
			const bool bAnyFloor = FlyFloorBelow(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zf);
			const bool bFloor = bAnyFloor && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;
			float Zcl = 0.f;
			const bool bClear = bFloor && FlyClearAt(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zcl);   // 降りてよい床（縁と柵から離れている）
			bFlyFloor = bFloor;
			if (bFloor) { FlyBaseZCm = Zf; }
			if (bFlyDesc)
			{
				// 🔴 降下: 飛行のまま高さを下げる。降りてよい床から外れたら、やめて上がり直す
				if (bAutoLand) { Delta.X = 0.f; Delta.Y = 0.f; FlyAutoT += Dt; }   // 🔴 監査役 J-2 の残り: 自動の降下の秒（到着で 0）
				if (!(bAutoLand ? bAnyFloor : bClear))
				{
					bFlyDesc = false;
					if (!bAutoLand) { FlyGraceT = bFlyGraced ? 0.05f : Skill::FlyGraceSec; bFlyGraced = true; }   // 🔴 監査 B-2: 猶予は 1 回の飛行に 1 度
					else { bAutoLand = false; FlyGraceT = 0.5f; }
				}
				else if (bAutoLand && FlyAutoT > (bFlyTune ? FlyGiveUpSec : 8.f) && Cur.Z > FlyBaseZCm + HoverCm() + HalfHeightCm + 6.f)
				{
					// 🔴 監査役 J-2 の残り: 自動の降下が 8 秒たっても着かない（何かの上で止まっている）= やめて上がり直し、探し直す（動けないままにしない）
					bFlyDesc = false; bAutoLand = false; FlyAutoT = 0.f; FlyGraceT = 0.5f; ++FlyAutoGiveUps;
					// 🔴 中間の監査（直す物 1）: 止めた物が梁の箱でないと、次の刻みで「降りてよい床」と読んで同じ柱へ降り直す（今度は自動でない = 8 秒の時計が掛からない）
					//    → 諦めたその刻みで別の足場を探して向かう（候補は今の位置から 5 m 以上離れる = 同じ柱に戻らない）
					FVector2D Pt2;
					if (FlyFindLanding(Cur, Pt2)) { bAutoLand = true; LandXCm = float(Pt2.X); LandYCm = float(Pt2.Y); ++FlyAutoFinds; }
				}
				else if (Cur.Z <= FlyBaseZCm + HoverCm() + HalfHeightCm + 6.f)
				{
					bFlying = false; bFlyDesc = false; bAutoLand = false; FlyGraceT = 0.f; ++FlyLands;
				}
			}
			else if (bAutoLand)
			{
				const FVector2D To(LandXCm - Cur.X, LandYCm - Cur.Y);
				const float Dl = float(To.Size());
				FlyAutoT += Dt;
				if (FlyAutoT > 8.f) { bAutoLand = false; FlyAutoT = 0.f; FlyGraceT = 0.05f; ++FlyAutoGiveUps; }   // 🔴 監査 B-1: 着けない点へ向かい続けない（壁に止められた等）= やめて探し直す
				else
				if (Dl <= 100.f)
				{
					Delta.X = 0.f; Delta.Y = 0.f;
					// 🔴 監査役 J-2 の残り: 降り始める位置（決めた点の 1 m 手前で止まる）の柱に梁の箱が在れば、降下に入らず探し直す（余白 10 cm = 機体の足跡 + すき間）
					if (bAnyFloor && (bFlyTune ? FlyColumnBlocked(Cur, Zf, 10.f) : XGearCCFlyBeamInColumn(GetWorld(), GetOwner(), Cur, Zf, HalfLenCm, HalfWidCm, HalfHeightCm, 10.f))) { bAutoLand = false; FlyGraceT = 0.5f; ++FlyAutoGiveUps; }
					else
					if (bAnyFloor) { FlyBaseZCm = Zf; bFlyDesc = true; FlyAutoT = 0.f; }   // 自動の着地は、低い床でも降りる
					else { bAutoLand = false; FlyGraceT = 0.5f; }   // 着いたのに床が無い = 探し直す
				}
				else
				{
					const FVector2D St = To / Dl * FMath::Min(Dl, Skill::FlyAutoMps * 100.f * Dt);
					Delta.X = St.X;
					Delta.Y = St.Y;
				}
			}
			else if (FlyGraceT > 0.f)
			{
				if (bClear) { bFlyDesc = true; FlyGraceT = 0.f; }   // 猶予の間に、降りてよい床の上へ来た = 降下に入る
				else
				{
					FlyGraceT -= Dt;
					if (FlyGraceT <= 0.f)
					{
						FVector2D Pt;
						if (FlyFindLanding(Cur, Pt)) { bAutoLand = true; FlyAutoT = 0.f; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyAutoFinds; }
						FlyGraceT = 0.5f;   // 自動で降りる間も猶予の中（EN は減らない）。見つからなければ 0.5 秒ごとに探し直す
					}
				}
			}
			else if (bWantLand)
			{
				if (bClear) { bFlyDesc = true; }
				else { FlyGraceT = bFlyGraced ? 0.05f : Skill::FlyGraceSec; bFlyGraced = true; }   // 下が空洞・縁・柵の上 = 猶予（1 回の飛行に 1 度。2 度目からはすぐ自動で探す）
			}
		}
		if (bFlying)
		{
			const float FlyHNow = bFlyTune ? FlyHeightAtCm(Cur + FVector(Delta.X, Delta.Y, 0.f)) : Skill::FlyHeightM * 100.f;   // 🔴 docs/78 §5z-15: 低空の区域（位置の関数）。切 = 前の定数そのまま
			WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + (bFlyDesc ? 0.f : FlyHNow) + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);
			FloorNormalW = FVector::UpVector;
			FloorZCm = FlyBaseZCm;
			FloorSamplesHit = 1;
			FallVz = 0.f;
			bFlyStep = true;
		}
	}
	if (bFlyStep)
	{
		// 高さは上で決めた（飛行）
	}
	else if (GroundFollowOn())
	{
		// 🔴 C-2N-B: 動いた後の位置で足元 3 × 3 点を読む（坂の上り口で前の角が坂に刺さらない）
		const FFloor F = SampleFloor(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw);
		FloorSamplesHit = F.NHit;
		LastRimDirW = F.RimDirW;
		LastNRim = F.NRim;
		if (F.NHeld > 0) { ++DropEdgeHoldTicks; }
		if (F.NHit > 0)
		{
			const float TargetZ = F.Z + HoverCm() + HalfHeightCm;
			FloorNormalW = F.N;
			FloorZCm = F.Z;
			if (GXGearCCFall != 0 && TargetZ < Cur.Z - FMath::Max(GXGearCCFallMin, 0.2f) * M2Cm)
			{
				// 🔴 C-2P: 床が大きく下 = 重力で落ちる（水平の速さはそのまま = 鎖の筒の壁が止める）。着地 = 床 + 浮き に届いた刻み
				BeginFall(Cur, Rot.Yaw);
				if (GXGearCCAirSupport != 0 && bFallSupported) { FallVz = -50.f; }   // 🔴 段 3: 支えられている間は重力を積まない・秒も進めない（下へ 0.5 m/s の探り = 支えが外れたら分かる）
				else { DropT += Dt; FallVz -= 980.f * Dt; }
				WantZ = FMath::Max(Cur.Z + FallVz * Dt, TargetZ);
				FloorNormalW = FVector::UpVector;
			}
			else
			{
				if (bDropping)
				{
					// 🔴 段 3: 着地の記録。落差が CCFallMin 未満 = 縁へ戻った（降下に数えない）
					const float DropM = (DropStartZCm - TargetZ) / M2Cm;
					LandPosCm = FVector(Cur.X, Cur.Y, TargetZ);
					LandFloorZCm = F.Z;
					LandVelCm = FVector(Velocity.X, Velocity.Y, FallVz);
					bDropping = false;
					bFallSupported = false;
					bWedgeSlide = false;
					if (DropM >= FMath::Max(GXGearCCFallMin, 0.2f))
					{
						++DropCount;
						LastDropM = DropM;
						LastDropSec = DropT;
					}
					else
					{
						++LipReturns;
						LipReturnSeq = ++EvSeq;
						LastLipM = DropM;
					}
				}
				WantZ = TargetZ;
				FallVz = 0.f;
			}
		}
		else
		{
			// 床が無い（縁の外）= 落ちる。柵が止めるので、ここへ来るのは柵の無い所だけ（陰性対照で数える）
			// 🔴 C-4H: 落とし口へ「中心が筒の中の物に当たる位置」から入ると、床の標本が 1 つも無くなってここから落ち始める = これも降下に数える
			BeginFall(Cur, Rot.Yaw);
			if (GXGearCCAirSupport != 0 && bFallSupported) { FallVz = -50.f; }
			else { DropT += Dt; FallVz -= 980.f * Dt; }
			WantZ = Cur.Z + FallVz * Dt;
			FloorNormalW = FVector::UpVector;
		}
	}
	else
	{
		WantZ = GroundZ() + HoverCm() + HalfHeightCm;
		FloorNormalW = FVector::UpVector;
		FloorZCm = WantZ - HoverCm() - HalfHeightCm;
		FloorSamplesHit = 1;
	}
	FloorTiltDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FloorNormalW.Z, -1.f, 1.f)));
	Delta.Z = WantZ - Cur.Z;

	FHitResult Hit;
	SafeMoveUpdatedComponent(Delta, NewRot.Quaternion(), true, Hit);
	if (Hit.IsValidBlockingHit() && GroundFollowOn() && Hit.Normal.Z >= 0.7f)
	{
		// 床に近い面（坂・継ぎ目の角）= 壁に数えない。面に沿って進む（速さは捨てない）
		++FloorHits;
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
	}
	else if (Hit.IsValidBlockingHit())
	{
		// 壁: 面へ向かう成分を捨て、沿う成分は少し失う（止まり切らない = 擦って進める）
		const FVector N2 = FVector(Hit.Normal.X, Hit.Normal.Y, 0.f).GetSafeNormal();
		// 🔴 C-2P: 当たった物が縁の落下止め（見えない箱）か = 止まり方を分ける
		// Ric: the exception ("no wall, but you do not fall") is the OUTER RING fall-stop only -> the gentle edge response applies to the outer tall boxes only.
		//   Inner fences (ramps, plaza edges, islands, aprons) and the waist boxes keep the wall response (as before C-2P).
		static const FName NameFence(TEXT("CCK_FENCE_TALL_OUTER"));
		const bool bEdge = Hit.GetActor() && Hit.GetActor()->ActorHasTag(NameFence);
		float AlignYaw = 0.f;
		if (!N2.IsNearlyZero())
		{
			++WallHits;
			if (bEdge) { ++EdgeHits; }
			if (bDropping)
			{
				++FallWallHits;                                            // 🔴 段 3: 落ちている間の壁（落とし口の向こうの縁・結晶・遮蔽）
				if (FallWallWhat.IsEmpty()) { FallWallWhat = CCHitWhat(Hit); }
			}
			if (GXGearCCWallLog != 0 && WallLogN < 400)
			{
				// C-2P instrument: where a wall hit happened and against what (xgear.CCWallLog 1)
				++WallLogN;
				FString HitCls;
				if (const AActor* HA = Hit.GetActor())
				{
					for (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_")) || TS == TEXT("CC_FENCE")) { HitCls = TS; break; } }
					if (HitCls.IsEmpty()) { HitCls = HA->GetName(); }
				}
				const FVector L = UpdatedComponent->GetComponentLocation();
				UE_LOG(LogTemp, Warning, TEXT("[CC-WALL] %s at (%.1f, %.1f, %.2f)m vs %s normal (%.2f, %.2f, %.2f) speed %.1f m/s"),
				       GetOwner() ? *GetOwner()->GetName() : TEXT("?"), L.X / M2Cm, -L.Y / M2Cm, L.Z / M2Cm, *HitCls, Hit.Normal.X, -Hit.Normal.Y, Hit.Normal.Z, Velocity.Size2D() / M2Cm);
			}
			LastHitSpeedMps = Velocity.Size2D() / M2Cm;
			const float Into = FVector::DotProduct(Velocity, N2);
			if (bProto && ProtoBounce(N2, Into, CCRimSlideHit(Hit))) { }   // 🔴 tune9 段 2: 落とし口の縁は滑る（型 0 は bProto が偽 = 通らない）   // 🔴 tune7 段 B: Space の間の跳ね返り（口が切 = bProto は偽 = 下の前の応答そのまま）
			else if (Into < 0.f)
			{
				const float Scrub = bEdge ? (GXGearCCEdgeScrub >= 0.f ? GXGearCCEdgeScrub : WallScrub) : WallScrub;
				Velocity -= N2 * Into;
				Velocity *= (1.f - Scrub * FMath::Clamp(-Into / FMath::Max(LastHitSpeedMps * M2Cm, 1.f), 0.f, 1.f));
			}
			if (bEdge && GXGearCCEdgeAlign > 0.f)
			{
				// 縁に沿う 2 つの向きのうち、今の機首に近い方へ寄せる（機首が縁へ向いている間だけ・離れる向きの舵は邪魔しない）
				const FVector FwdNow = FRotator(0.f, NewRot.Yaw, 0.f).Vector();
				if (FVector::DotProduct(FwdNow, N2) < -0.01f)
				{
					FVector Tan(-N2.Y, N2.X, 0.f);
					if (FVector::DotProduct(Tan, FwdNow) < 0.f) { Tan = -Tan; }
					const float Want = FMath::RadiansToDegrees(FMath::Atan2(Tan.Y, Tan.X));
					const float Diff = FRotator::NormalizeAxis(Want - NewRot.Yaw);
					const float AlignRate = bLegacy ? GXGearCCEdgeAlign : FMath::Max(GXGearCCEdgeAlign, 2.f * Grip());   // 🔴 C-4H
					AlignYaw = Diff * (1.f - FMath::Exp(-AlignRate * Dt));
				}
			}
		}
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
		if (!FMath::IsNearlyZero(AlignYaw))
		{
			UpdatedComponent->SetWorldRotation(FRotator(0.f, NewRot.Yaw + AlignYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			EdgeAlignDegSum += FMath::Abs(AlignYaw);
		}
	}
	// 🔴 段 3 の計器と定義: 降下の途中なのに下へ進めなかった（何かに支えられている）= 刻みを数え、最初の 1 つの相手を控える
	if (bDropping)
	{
		const float Act = UpdatedComponent->GetComponentLocation().Z - Cur.Z;
		const bool bBlocked = (Delta.Z < -0.5f) && (Act > 0.3f * Delta.Z);
		if (bBlocked)
		{
			++FallBlockedSub;
			if (FallBlockWhat.IsEmpty())
			{
				FallBlockWhat = Hit.IsValidBlockingHit() ? CCHitWhat(Hit) : FString(TEXT("（当たり無し）"));
				FallBlockNz = Hit.IsValidBlockingHit() ? float(Hit.Normal.Z) : 0.f;
				FallBlockFloorZCm = FloorZCm;
				FallBlockZCm = Cur.Z;
				FallBlockSamples = FloorSamplesHit;
			}
		}
		bFallSupported = bBlocked;
		// 🔴 段 3: 縁へ滑り落ちる = 中心（重心）が穴の上なのに縁に支えられている（箱の船体は傾かない = 傾いて落ちる代わり）
		bFallTipping = bBlocked && GXGearCCTipMps > 0.f && LastNRim > 0 && (Cur.Z - FloorZCm) > 150.f;
		if (bFallTipping)
		{
			const float Along = FVector::DotProduct(Velocity, LastRimDirW);
			const float Want = GXGearCCTipMps * M2Cm;
			if (Along < Want) { Velocity += LastRimDirW * (Want - Along); }
			++FallTipSub;
		}
		// 🔴 段 3: 挟まりの見張り = 降下の途中で 0.25 秒 2cm 未満しか動けない → 水平の速さを 0（縁の角へ向いた速さが毎刻み止められ続ける形を断つ。
		//    次の刻みから「縁から穴へ」の押しが 0 から効く）
		{
			const FVector NowL = UpdatedComponent->GetComponentLocation();
			if (FVector::Dist(NowL, WedgeRefPos) > 2.f) { WedgeRefPos = NowL; WedgeT = 0.f; }
			else
			{
				WedgeT += Dt;
				if (WedgeT >= 0.25f)
				{
					Velocity.X = 0.f; Velocity.Y = 0.f;
					WedgeT = 0.f;
					++FallUnwedges;
					if (GXGearCCWedgeSlide > 0.f && bFallHatchKnown && !bWedgeSlide)
					{
						// 🔴 段 3 の追い: 速さを 0 にするだけでは縁に埋まったまま（run1 の試し 39 = 26 回解いても位置が 1cm も動かない）→ 口の中心へ滑らせる
						bWedgeSlide = true;
						WedgeSlideZ0 = NowL.Z;
						++FallSlides;
					}
				}
			}
		}
		// 🔴 段 3 の追い: 挟まりから落とし口の中心へ滑らせる。当たりを掃かない = 埋まった縁の当たりに止められない（向かう先は口の中 = 開いた空間）。
		//   1m 下へ落ちた（抜けた）か、中心から 30cm に入ったら止める。滑らせている間は支えに数えない（重力を止めない）・縁の押しも止める
		if (bWedgeSlide)
		{
			const FVector NowL = UpdatedComponent->GetComponentLocation();
			const FVector2D ToC(FallHatchCenterW.X - NowL.X, FallHatchCenterW.Y - NowL.Y);
			const float Dist = ToC.Size();
			if (Dist > 30.f && NowL.Z > WedgeSlideZ0 - 100.f)
			{
				const float S = FMath::Min(GXGearCCWedgeSlide * M2Cm * Dt, Dist - 30.f);
				UpdatedComponent->SetWorldLocation(NowL + FVector(ToC.X / Dist * S, ToC.Y / Dist * S, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			}
			else { bWedgeSlide = false; }
			Velocity.X = 0.f; Velocity.Y = 0.f;
			bFallSupported = false;
			bFallTipping = false;
		}
	}
	// 🔴 段 4 波 3: 飛んだまま盤面の境界の外へは出られない（docs/89 §13.3）= 四角の内へ押し戻す
	if (bFlying && bBoundsOn)
	{
		const FVector Lb = UpdatedComponent->GetComponentLocation();
		const float Xc = FMath::Clamp(float(Lb.X), float(BoundsMinCm.X), float(BoundsMaxCm.X)), Yc = FMath::Clamp(float(Lb.Y), float(BoundsMinCm.Y), float(BoundsMaxCm.Y));
		if (Xc != float(Lb.X) || Yc != float(Lb.Y))
		{
			UpdatedComponent->SetWorldLocation(FVector(Xc, Yc, Lb.Z), false, nullptr, ETeleportType::TeleportPhysics);
			if (Xc != float(Lb.X)) { Velocity.X = 0.f; }
			if (Yc != float(Lb.Y)) { Velocity.Y = 0.f; }
			++FlyNoFlyHits;
		}
	}
	// 🔴 段 4 波 3: 飛んだままコアから 45 m の内へは入れない（円の縁へ押し戻す = 拠点の区画と同じ形）
	if (bFlying && bNoFlyOn)
	{
		const FVector Lf = UpdatedComponent->GetComponentLocation();
		const FVector2D Df(Lf.X - NoFlyCm.X, Lf.Y - NoFlyCm.Y);
		const float Dn = float(Df.Size());
		if (Dn < NoFlyRCm && Dn > 1.f)
		{
			const FVector2D Nf = Df / Dn;
			UpdatedComponent->SetWorldLocation(FVector(NoFlyCm.X + Nf.X * NoFlyRCm, NoFlyCm.Y + Nf.Y * NoFlyRCm, Lf.Z), false, nullptr, ETeleportType::TeleportPhysics);
			const float Vn = float(Velocity.X * Nf.X + Velocity.Y * Nf.Y);
			if (Vn < 0.f) { Velocity.X -= Nf.X * Vn; Velocity.Y -= Nf.Y * Vn; }
			++FlyNoFlyHits;
		}
	}
	// 🔴 docs/78 §5z-16（ビット 4）: 結晶の輪の帯 = 入口 4 つの外では、飛んでいる機体は入れない（来た側の縁へ戻す・縁に沿っては動ける）
	if (bFlying && bFlyTune)
	{
		const FVector Lr = UpdatedComponent->GetComponentLocation();
		if (FlyRingBlocked(FVector2D(Lr.X, Lr.Y)))
		{
			const FVector2D Dr(Lr.X - NoFlyCm.X, Lr.Y - NoFlyCm.Y);
			const float Rn = float(Dr.Size());
			const float Rp = float(FVector2D(Cur.X - NoFlyCm.X, Cur.Y - NoFlyCm.Y).Size());   // この刻みの始まりの半径
			const bool bOutSide = (Rp >= FlyRingOutCm - 1.f) || (Rp > FlyRingInCm + 1.f && (Rn - FlyRingInCm) > (FlyRingOutCm - Rn));
			const float Rt = bOutSide ? FlyRingOutCm : FlyRingInCm;
			const FVector2D Nr = Dr / FMath::Max(Rn, 1.f);
			UpdatedComponent->SetWorldLocation(FVector(NoFlyCm.X + Nr.X * Rt, NoFlyCm.Y + Nr.Y * Rt, Lr.Z), false, nullptr, ETeleportType::TeleportPhysics);
			const float Vn = float(Velocity.X * Nr.X + Velocity.Y * Nr.Y);
			if ((bOutSide && Vn < 0.f) || (!bOutSide && Vn > 0.f)) { Velocity.X -= Nr.X * Vn; Velocity.Y -= Nr.Y * Vn; }
			++FlyRingStops;
		}
	}
	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し、内向きの速度を消す（サーバーも予測も同じ式）。🔴 tune8 3 回目: 操作の試作が掛かっている機体だけ、押し戻した後に「消す」の代わりに跳ね返す
	if (bZonesOn)
	{
		for (int32 Zi = 0; Zi < NEnemyBase && Zi < 2; ++Zi)
		{
			const FVector L = UpdatedComponent->GetComponentLocation();
			const FVector2D D(L.X - EnemyBaseCm[Zi].X, L.Y - EnemyBaseCm[Zi].Y);
			const float Dist = D.Size();
			if (Dist < EnemyBaseRCm && Dist > 1.f)
			{
				const FVector2D N = D / Dist;
				UpdatedComponent->SetWorldLocation(FVector(EnemyBaseCm[Zi].X + N.X * EnemyBaseRCm, EnemyBaseCm[Zi].Y + N.Y * EnemyBaseRCm, L.Z), false, nullptr, ETeleportType::TeleportPhysics);
				const float Vn = Velocity.X * N.X + Velocity.Y * N.Y;
				if (bProto && ProtoZoneBounce(N.X, N.Y, Vn)) { }   // 🔴 tune8 3 回目: 試作の跳ね返り（口が切 = bProto は偽 = 下の前の式そのまま）
				else if (Vn < 0.f) { Velocity.X -= N.X * Vn; Velocity.Y -= N.Y * Vn; }
				++ZoneHits;
			}
		}
	}
	Velocity.Z = 0.f;
}

#if !UE_BUILD_SHIPPING
// 🔴 tune8 4 回目（監査 r3 軽い 3・r4 軽い 6）: 証人のランの版の札 = このファイルをコンパイルした日時（運動の式〔StepOnce・区画の所〕を変えると必ずコンパイルし直す = 札が替わる）。
//    台本の証人（[CC-SCRIPT-ZONE]・[CC-SCRIPT-ZBITS]）を 2 つのビルドで比べる時、ログの中で「同じバイナリを 2 回」の空振りを見分ける
FString XGearCCMoveStamp() { return FString(ANSI_TO_TCHAR(__DATE__ " " __TIME__)); }
#endif
