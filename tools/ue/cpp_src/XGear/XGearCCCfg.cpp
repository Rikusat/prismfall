// XGearCCCfg — cvar から決まる設定と調整値の口（完成フェーズ 段 1 ④-1・docs/86 §2）。
//   GameMode から中身をそのまま移した（数・式・cvar の名前と既定・説明の文は変えていない）。世界にも GameMode にも依らない
//   = クライアントの機体・HUD もここを読む。設定を書く側（確認部屋のキー・表の印字）は GameMode に残る。
#include "XGearCCCfg.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

using namespace XGearCC;

// ════ CFG（-1 = XGearCCTuning の値）════
int32 GXGearCCBlue = -1;
static FAutoConsoleVariableRef CVarXGearCCBlue(TEXT("xgear.CCBlue"), GXGearCCBlue,
	TEXT("CC: 自分のチームの色の候補（-1 = 既定 0 / 0 = 青 / 1 = シアン寄り / 2 = 白青）"));
float GXGearCCMobK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCMobK(TEXT("xgear.CCMobK"), GXGearCCMobK,
	TEXT("CC: 機動 % の圧縮（-1 = 既定 0.5 / 1 = % そのまま / 0 = 全ロール同じ）"));
float GXGearCCVMax = -1.f;
static FAutoConsoleVariableRef CVarXGearCCVMax(TEXT("xgear.CCVMax"), GXGearCCVMax,
	TEXT("CC 舵: 機動 100% の最高速 m/s（-1 = 既定 10）"));
float GXGearCCAcc = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAcc(TEXT("xgear.CCAcc"), GXGearCCAcc,
	TEXT("CC 舵: 機動 100% の加速 m/s²（-1 = 既定 4）"));
float GXGearCCOmega0 = -1.f;
static FAutoConsoleVariableRef CVarXGearCCOmega0(TEXT("xgear.CCOmega0"), GXGearCCOmega0,
	TEXT("CC 舵: 機動 100% の舵の利き °/s（-1 = 既定 90）"));
int32 GXGearCCIdleFwd = 1;
static FAutoConsoleVariableRef CVarXGearCCIdleFwd(TEXT("xgear.CCIdleFwd"), GXGearCCIdleFwd,
	TEXT("CC: アイドリング前進（1 = 既定 / 0 = 入力なしで惰行して止まる）"));
float GXGearCCGlowMul = 1.f;
static FAutoConsoleVariableRef CVarXGearCCGlowMul(TEXT("xgear.CCGlowMul"), GXGearCCGlowMul,
	TEXT("CC 灯: 機体の足元の灯の倍率（既定 1）"));
float GXGearCCHeadMul = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHeadMul(TEXT("xgear.CCHeadMul"), GXGearCCHeadMul,
	TEXT("CC 灯: 機体の前照灯の倍率（既定 1 = 自機 120cd）"));
int32 GXGearCCRide = -1;
static FAutoConsoleVariableRef CVarXGearCCRide(TEXT("xgear.CCRide"), GXGearCCRide,
	TEXT("CC C-4H: 乗り比べの組（挙動 + エイム）。-1 = 既定（推し = 2）/ 0 = C-4H の前 / 1 おだやか / 2 機敏 / 3 鋭い。確認部屋のキー 7"));
int32 GXGearCCHand = -1;
static FAutoConsoleVariableRef CVarXGearCCHand(TEXT("xgear.CCHand"), GXGearCCHand,
	TEXT("CC C-4H: 挙動の組だけを選ぶ（-1 = xgear.CCRide に従う / 0〜3）。確認部屋のキー 8"));
int32 GXGearCCAim = -1;
static FAutoConsoleVariableRef CVarXGearCCAim(TEXT("xgear.CCAim"), GXGearCCAim,
	TEXT("CC C-4H: エイムの組だけを選ぶ（-1 = xgear.CCRide に従う / 0 無し / 1 船首基準 / 2 保持 / 3 照準へ舵）。確認部屋のキー 9"));
int32 GXGearCCAimSensStep = -1;
static FAutoConsoleVariableRef CVarXGearCCAimSensStep(TEXT("xgear.CCAimSensStep"), GXGearCCAimSensStep,
	TEXT("CC C-4H: エイムの感度の段（-1 = 既定 2 = ×1.0 / 0〜4 = ×0.6・0.8・1.0・1.25・1.6）。確認部屋のキー 0"));
float GXGearCCAimSens = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimSens(TEXT("xgear.CCAimSens"), GXGearCCAimSens,
	TEXT("CC C-4H: エイムの感度を直に °/カウント で（-1 = 組の値 × 感度の段）"));
float GXGearCCFreeLookSens = -1.f;   // 🔴 C-4H 段 3（Ric 2026-11-17）: 自由アングルの感度も設定で変えられる（照準の xgear.CCAimSens と対）
static FAutoConsoleVariableRef CVarXGearCCFreeLookSens(TEXT("xgear.CCFreeLookSens"), GXGearCCFreeLookSens,
	TEXT("CC C-4H 段 3: 自由アングル（Shift）の感度を直に °/カウント で（-1 = PlayerDefaults::FreeLookSensDeg 0.096 × 感度の段 / xgear.CCFreeLookNums 1 のときは照準と同じ数が勝つ）"));
float GXGearCCAimTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimTau(TEXT("xgear.CCAimTau"), GXGearCCAimTau,
	TEXT("CC C-4H: 照準の追従の時定数 s（-1 = 組の値 / 0 = 遅れなし）"));
int32 GXGearCCBoostInf = 0;
static FAutoConsoleVariableRef CVarXGearCCBoostInf(TEXT("xgear.CCBoostInf"), GXGearCCBoostInf,
	TEXT("CC C-4H 計測: 1 = ブーストの計器を減らさない（旋回半径・最高速のリグが自分で入れる）。既定 0"));
int32 GXGearCCRigBoost = 0;
static FAutoConsoleVariableRef CVarXGearCCRigBoost(TEXT("xgear.CCRigBoost"), GXGearCCRigBoost,
	TEXT("CC C-4H 計測: 1 = 経路・周回・縁のリグの機体がブーストを使う（方針 = 向きのずれ 8° 以内・この先 2 秒ぶんの道がまっすぐ）。既定 0"));
int32 GXGearCCFreeLookToggle = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookToggle(TEXT("xgear.CCFreeLookToggle"), GXGearCCFreeLookToggle,
	TEXT("CC C-4H 段 2: Shift の自由アングルの方式（-1 = 既定 0 / 0 = 押している間 / 1 = 切り替え = 押すたびに入れ替わる）。確認部屋のキー T"));
int32 GXGearCCFreeLookReturn = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookReturn(TEXT("xgear.CCFreeLookReturn"), GXGearCCFreeLookReturn,
	TEXT("CC C-4H 段 2: 自由アングルを離したとき（-1 = 既定 1 / 0 = すぐ船首へ / 1 = なめらかに船首へ / 2 = 船体がその向きへ向き直る = 照準へ舵）。確認部屋のキー Y"));
int32 GXGearCCFreeLookNums = -1;
static FAutoConsoleVariableRef CVarXGearCCFreeLookNums(TEXT("xgear.CCFreeLookNums"), GXGearCCFreeLookNums,
	TEXT("CC C-4H 段 2: 自由アングルの数（-1 = 既定 0 / 0 = 保持の組の数そのまま = 感度 0.060・追従 0.04 s / 1 = 今のエイムの組と同じ数）。確認部屋のキー U"));
float GXGearCCFreeLookYaw = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFreeLookYaw(TEXT("xgear.CCFreeLookYaw"), GXGearCCFreeLookYaw,
	TEXT("CC C-4H 段 2: 自由アングルの左右の範囲（船首から）°（-1 = 既定 180 = 全方向 / 150 = 保持の組そのまま）"));
float GXGearCCFreeLookTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFreeLookTau(TEXT("xgear.CCFreeLookTau"), GXGearCCFreeLookTau,
	TEXT("CC C-4H 段 2: なめらかに戻る時定数 s（-1 = 既定 0.12）"));

namespace XGearCCCfg
{
bool IdleFwdOn() { return GXGearCCIdleFwd != 0; }
int32 BlueCandIdx()
{
	return FMath::Clamp(GXGearCCBlue < 0 ? BlueDefault : GXGearCCBlue, 0, BlueCandCount() - 1);
}
FLinearColor TeamColor(int32 Team, int32 LocalTeam)
{
	// 相対色: 自分のチーム = 青の候補 / 相手 = 赤（REPORT_C1 §3.7・Ric 裁定 5）
	return (Team == LocalTeam) ? BlueCands[BlueCandIdx()].C : Red;
}
float GlowMul() { return FMath::Max(GXGearCCGlowMul, 0.f); }
float HeadMul() { return FMath::Max(GXGearCCHeadMul, 0.f); }
float MobilityEff(int32 RoleIdx)
{
	const float K = (GXGearCCMobK >= 0.f) ? GXGearCCMobK : MobCompress;
	return 1.f + K * (Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Mob - 1.f);
}
bool RigBoostOn() { return GXGearCCRigBoost != 0; }
int32 FreeLookToggle() { return (GXGearCCFreeLookToggle >= 0) ? FMath::Clamp(GXGearCCFreeLookToggle, 0, 1) : FreeLookToggleDefault; }
int32 FreeLookReturn() { return (GXGearCCFreeLookReturn >= 0) ? FMath::Clamp(GXGearCCFreeLookReturn, 0, 2) : FreeLookReturnDefault; }
int32 FreeLookNums() { return (GXGearCCFreeLookNums >= 0) ? FMath::Clamp(GXGearCCFreeLookNums, 0, 1) : FreeLookNumsDefault; }
float FreeLookYawLimit() { return (GXGearCCFreeLookYaw > 0.f) ? FMath::Clamp(GXGearCCFreeLookYaw, 1.f, 180.f) : FreeLookYawLimitDeg; }
float FreeLookReturnTau() { return (GXGearCCFreeLookTau >= 0.f) ? GXGearCCFreeLookTau : XGearCC::FreeLookReturnTauSec; }
const FAimSet& FreeLookSet() { return (FreeLookNums() == 1) ? Aim() : AimSets[FMath::Clamp(FreeLookAimSet, 0, AimSetCount() - 1)]; }
float FreeLookSens() { return (FreeLookNums() == 1) ? AimSensDeg() : (GXGearCCFreeLookSens > 0.f ? GXGearCCFreeLookSens : PlayerDefaults::FreeLookSensDeg * AimSensSteps[AimSensStep()]); }   // 🔴 段 3: 自由アングルの感度 = プレイヤーの設定
float FreeLookTau() { return (FreeLookNums() == 1) ? AimTauSec() : FreeLookSet().FollowTau; }
const TCHAR* FreeLookReturnName(int32 R) { return (R == 0) ? TEXT("すぐ") : ((R == 2) ? TEXT("船体がその向きへ向き直る") : TEXT("なめらか")); }
int32 HandIdx()
{
	const int32 V = (GXGearCCHand >= 0) ? GXGearCCHand : ((GXGearCCRide >= 0) ? GXGearCCRide : HandDefault);
	return FMath::Clamp(V, 0, HandSetCount() - 1);
}
int32 AimIdx()
{
	const int32 V = (GXGearCCAim >= 0) ? GXGearCCAim : ((GXGearCCRide >= 0) ? GXGearCCRide : AimDefault);
	return FMath::Clamp(V, 0, AimSetCount() - 1);
}
const FHandSet& Hand() { return HandSets[HandIdx()]; }
const FAimSet& Aim() { return AimSets[AimIdx()]; }
int32 AimSensStep()
{
	return FMath::Clamp(GXGearCCAimSensStep < 0 ? AimSensStepDefault : GXGearCCAimSensStep, 0, int32(UE_ARRAY_COUNT(AimSensSteps)) - 1);
}
float AimSensDeg()
{
	return (GXGearCCAimSens > 0.f) ? GXGearCCAimSens : Aim().SensDeg * AimSensSteps[AimSensStep()];
}
float AimTauSec() { return (GXGearCCAimTau >= 0.f) ? GXGearCCAimTau : Aim().FollowTau; }
float RoleVMax(int32 RoleIdx) { return (GXGearCCVMax > 0.f ? GXGearCCVMax : Hand().VMax100) * MobilityEff(RoleIdx); }
float RoleAcc(int32 RoleIdx) { return (GXGearCCAcc > 0.f ? GXGearCCAcc : Hand().Acc100) * MobilityEff(RoleIdx); }
float RoleOmega0(int32 RoleIdx)
{
	const float RoleK = (HandIdx() == 0) ? 1.f : HandRoles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].OmegaK;
	return (GXGearCCOmega0 > 0.f ? GXGearCCOmega0 : Hand().Omega0Deg100) * MobilityEff(RoleIdx) * RoleK;
}
void FillMove(int32 RoleIdx, UXGearCCMovement* M)
{
	if (!M) { return; }
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	const FHandSet& H = Hand();
	const bool bLeg = (HandIdx() == 0);
	M->bLegacy = bLeg;
	M->VMaxMps = RoleVMax(R);
	M->AccMps2 = RoleAcc(R);
	M->Omega0Deg = RoleOmega0(R);
	M->BrakeAccMps2 = H.BrakeAcc;
	M->CoastAccMps2 = H.CoastAcc;
	M->OverBleedMps2 = H.OverBleed;
	M->RevRatioK = H.RevRatio;
	M->RudderVRefMps = H.RudderVRef;
	M->StopK = H.StopK;
	M->RudderKVK = H.RudderKV;
	M->RudderLagS = H.RudderLagSec;
	M->GripK = H.GripPerSec;
	M->BrakeTurnK = H.BrakeTurnK;
	M->BoostVMaxMps = M->VMaxMps * H.BoostVK;
	M->BoostAccK = H.BoostAccK;
	M->BoostTurnK = H.BoostTurnK;
	M->BoostSec = bLeg ? 0.f : H.BoostSec * HandRoles[R].BoostSecK;
	M->BoostRegenSec = bLeg ? 1.f : H.BoostRegenSec * HandRoles[R].BoostRegenK;
	M->BoostRegenDelay = H.BoostRegenDelay;
	M->BoostMinStart = H.BoostMinStart;
	M->bBoostInfinite = (GXGearCCBoostInf != 0);
}

int32 LocalTeam(const UWorld* W)
{
	// 手元の自機のチーム = 最初のローカルのプレイヤーコントローラーの機体の Team。居なければ 0（描かないサーバーの世界 = 手元のコントローラーが居ない）
	if (!W) { return 0; }
	for (FConstPlayerControllerIterator It = W->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		if (PC && PC->IsLocalController())
		{
			const AXGearCCPawn* P = Cast<AXGearCCPawn>(PC->GetPawn());
			return P ? P->Team : 0;
		}
	}
	return 0;
}
}   // namespace XGearCCCfg
