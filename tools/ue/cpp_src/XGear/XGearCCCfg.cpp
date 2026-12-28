// XGearCCCfg — cvar から決まる設定と調整値の口（完成フェーズ 段 1 ④-1・docs/86 §2）。
//   GameMode から中身をそのまま移した（数・式・cvar の名前と既定・説明の文は変えていない）。世界にも GameMode にも依らない
//   = クライアントの機体・HUD もここを読む。設定を書く側（確認部屋のキー・表の印字）は GameMode に残る。
#include "XGearCCCfg.h"
#include "XGearCCProbe.h"   // PKG1（計器）
#include "XGearCCTuning.h"   // 段 7: BalanceDamageK
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCGameState.h"   // 🔴 docs/78 §5z-15: TuneOf
#include "Engine/World.h"
#include "EngineUtils.h"   // RI1 段 3: TActorIterator（計器 NoMeTick）
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearPlatform.h"   // 🔴 段 6: 設定の置き場
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Fonts/CompositeFont.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UObject/Package.h"

using namespace XGearCC;

// ════ CFG（-1 = XGearCCTuning の値）════
static int32 GXGearCCHudLook = 6;   // 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2）= Ric のガラスの板で組んだ見え（戻す = 5）。下の行 = 見え 5 の時の覚え書き →   // 🔴 β P2（Ric 2026-11-24・docs/78 §5v + お手本の配置）: お手本の配置のガラスの見えを既定に（推し・戻す = xgear.CCHudLook 4 = §5u のガラス / 3 = 部品の見え）
static FAutoConsoleVariableRef CVarXGearCCHudLook(TEXT("xgear.CCHudLook"), GXGearCCHudLook,
	TEXT("CC: 試合の HUD の見え（6 = 既定 = Ric のガラスの板〔docs/94 §2.8 の追記 2・docs/92 §8.7・Ric 2026-11-25 = 100 点中 150 点〕/ 5 = お手本の配置のガラスの見え〔§5v = 左下と右下もガラス・帯は印と動き・名札は画面の内・配置は hud_goal_ref.png〕"
	     "/ 4 = ガラスの見え〔§5u〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));
static int32 GXGearCCFxLook = 2;
static FAutoConsoleVariableRef CVarXGearCCFxLook(TEXT("xgear.CCFxLook"), GXGearCCFxLook,
	TEXT("CC: 効果の見え（2 = 既定 = Niagara の効果〔砲口・当たり・撃破〕+ 帯と見せ弾は 1 の形 / 1 = 面と筋だけ・カメラの近くで細く / 0 = 最初）"));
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
static int32 GXGearCCHudFont = 1;
static FAutoConsoleVariableRef CVarXGearCCHudFont(TEXT("xgear.CCHudFont"), GXGearCCHudFont,
	TEXT("CC 段 6: HUD の書体（1 = 明示 = 欧文 Roboto + 日本語 = Content/XGearFonts/XGearJP.ttf か エンジン同梱の DroidSansFallback / 0 = エンジンの小さい書体 = 前の形）"));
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
// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 色の決まり。1 = 実際のチームの色（既定・青のチームはサーバーが決める）/ 0 = 相対色（前の作り）
static int32 GXGearCCTeamColorAbs = 1;
static FAutoConsoleVariableRef CVarXGearCCTeamColorAbs(TEXT("xgear.CCTeamColorAbs"), GXGearCCTeamColorAbs,
	TEXT("CC docs/100 §7.1: 1 = 実際のチームの色（既定・どの人の画面でも 青チームの物は青・赤チームの物は赤）/ 0 = 相対色（前の作り = 自分のチーム = 青・相手 = 赤）"));
static int32 GXGearCCBlueTeamNow = 0;   // 手元の写し（GameState::BlueTeam・0 = チーム A が青）
float GXGearCCFreeLookTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCFreeLookTau(TEXT("xgear.CCFreeLookTau"), GXGearCCFreeLookTau,
	TEXT("CC C-4H 段 2: なめらかに戻る時定数 s（-1 = 既定 0.12）"));

namespace XGearCCCfg
{
bool IdleFwdOn() { return GXGearCCIdleFwd != 0; }
int32 HudLook() { return GXGearCCHudLook; }
int32 FxLook() { return GXGearCCFxLook; }
int32 BlueCandIdx()
{
	return FMath::Clamp(GXGearCCBlue < 0 ? BlueDefault : GXGearCCBlue, 0, BlueCandCount() - 1);
}
// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 実際のチームの色 = 青のチーム（サーバーが決めて配る）は青の候補・もう一方は赤。どの人の画面でも同じ。
//    口 0 = 相対色（前の作り = 自分のチーム = 青の候補 / 相手 = 赤・REPORT_C1 §3.7・Ric 裁定 5）= 内容は消さずに残す
bool TeamColorAbs() { return GXGearCCTeamColorAbs != 0; }
int32 BlueTeamNow() { return GXGearCCBlueTeamNow; }
bool TeamIsBlue(int32 Team, int32 LocalTeam) { return Team == ((GXGearCCTeamColorAbs != 0) ? GXGearCCBlueTeamNow : LocalTeam); }
bool BoardSwapAB() { return GXGearCCTeamColorAbs != 0 && GXGearCCBlueTeamNow == 1; }
void SyncBlueTeam(const UWorld* W)
{
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W)) { GXGearCCBlueTeamNow = (GS->BlueTeam != 0) ? 1 : 0; }
}
int32 ColorTeam(const UWorld* W)
{
	SyncBlueTeam(W);
	return (GXGearCCTeamColorAbs != 0) ? GXGearCCBlueTeamNow : LocalTeam(W);
}
FLinearColor TeamColor(int32 Team, int32 LocalTeam)
{
	return TeamIsBlue(Team, LocalTeam) ? BlueCands[BlueCandIdx()].C : Red;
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

// 🔴 RI1 段 3（台帳 C-458・docs/86 N-10）: クライアントで、手元の人の機体（と設定）がまだ届いていない間は、手元のチームを決められない。
//    LocalTeam はその間 0 を返す = チーム 1 で入った手元は、チーム 0 の敵を味方と読む。敵味方で門を分ける見え（当たりの光・撃破の見せ場・杭の穴）は、
//    この関数が true の間「全部 敵 = 見通しの門を通す」に倒す（LocalTeam の返す値は変えない = 読む所が 40 在る）。
//    開発の版だけのリグ: xgear.CCRigNoMe 1 = 届く前の窓を作る（LocalTeam も 0 を返す）/ xgear.CCLocalGuard 0 = 守りを切る（陰性対照）
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRigNoMe = 0;
static FAutoConsoleVariableRef CVarXGearCCRigNoMe(TEXT("xgear.CCRigNoMe"), GXGearCCRigNoMe, TEXT("CC test rig (RI1 s3 / C-458): 1 = on a client, behave as if the local pawn has not arrived (LocalTeam returns 0). 0 = off"), ECVF_Cheat);
static int32 GXGearCCLocalGuard = 1;
static FAutoConsoleVariableRef CVarXGearCCLocalGuard(TEXT("xgear.CCLocalGuard"), GXGearCCLocalGuard, TEXT("CC test rig (RI1 s3 / C-458): 0 = turn the 'local pawn not arrived' guard off (negative control). 1 = on (default)"), ECVF_Cheat);
static int32 GNoMe[9][4] = { { 0 } };            // 門ごと: 窓の中で通った / 敵として扱った / 味方として扱った / そのうち本当は敵（リグの時だけ分かる）
static int32 GNoMeWin[3] = { 0, 0, 0 };          // 本当の窓: フレーム / ほかの機体が在ったフレーム / 窓が閉じた（1）
static float GNoMeWinSec = 0.f, GNoMeLogT = 0.f; static int32 GNoMeLogSum = -1;
#endif
int32 LocalTeamTrue(const UWorld* W)
{
	if (!W) { return -1; }
	for (FConstPlayerControllerIterator It = W->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		if (PC && PC->IsLocalController())
		{
			const AXGearCCPawn* P = Cast<AXGearCCPawn>(PC->GetPawn());
			return (P && P->ConfigSerial > 0) ? int32(P->Team) : -1;
		}
	}
	return -1;
}
bool LocalUnknown(const UWorld* W)
{
	if (!W || W->GetNetMode() != NM_Client) { return false; }   // 親・スタンドアロン・描かないサーバー = 前のまま（手元の機体は世界の始めから在る / 見えを描かない）
#if !UE_BUILD_SHIPPING
	if (GXGearCCLocalGuard == 0) { return false; }
	if (GXGearCCRigNoMe != 0) { return true; }
#endif
	return LocalTeamTrue(W) < 0;
}
void NoMeNote(const UWorld* W, int32 Site, int32 VictimTeam, bool bAsAlly)
{
#if !UE_BUILD_SHIPPING
	if (!W || W->GetNetMode() != NM_Client || Site < 0 || Site > 8) { return; }
	const int32 Tt = LocalTeamTrue(W);
	if (Tt >= 0 && GXGearCCRigNoMe == 0) { return; }   // 窓の外
	++GNoMe[Site][0];
	if (!bAsAlly) { ++GNoMe[Site][1]; }
	else { ++GNoMe[Site][2]; if (Tt >= 0 && VictimTeam != Tt) { ++GNoMe[Site][3]; } }
#endif
}
void NoMeTick(const UWorld* W, float Dt)
{
#if !UE_BUILD_SHIPPING
	if (!W || W->GetNetMode() != NM_Client) { return; }
	const int32 Tt = LocalTeamTrue(W);
	if (Tt < 0)
	{
		++GNoMeWin[0]; GNoMeWinSec += Dt;
		for (TActorIterator<AXGearCCPawn> It(const_cast<UWorld*>(W)); It; ++It) { ++GNoMeWin[1]; break; }
	}
	const bool bClosed = (Tt >= 0 && GNoMeWin[2] == 0);
	if (bClosed) { GNoMeWin[2] = 1; }
	GNoMeLogT += Dt;
	int32 Sum = 0; for (int32 i = 0; i < 9; ++i) { Sum += GNoMe[i][0]; }
	if (bClosed || (GNoMeLogT >= 10.f && (Sum != GNoMeLogSum || GXGearCCRigNoMe != 0)))
	{
		GNoMeLogT = 0.f; GNoMeLogSum = Sum;
		UE_LOG(LogTemp, Warning, TEXT("[CC-NOME] %s ｜ 手元の本当のチーム %d・リグ xgear.CCRigNoMe %d・守り xgear.CCLocalGuard %d ｜ 本当の窓（手元の機体が届く前）%d フレーム・%.3f 秒・そのうちほかの機体が在った %d フレーム ｜ 窓の中の門〔通った / 敵として = 見通しの門へ / 味方として / 🔴 そのうち本当は敵〕: 当たりの光 %d / %d / %d / %d・撃破の見せ場 %d / %d / %d / %d・杭の穴 %d / %d / %d / %d"),
		       bClosed ? TEXT("手元の機体が届いた") : TEXT("10 秒ごと"), Tt, GXGearCCRigNoMe, GXGearCCLocalGuard, GNoMeWin[0], GNoMeWinSec, GNoMeWin[1],
		       GNoMe[0][0], GNoMe[0][1], GNoMe[0][2], GNoMe[0][3], GNoMe[1][0], GNoMe[1][1], GNoMe[1][2], GNoMe[1][3], GNoMe[2][0], GNoMe[2][1], GNoMe[2][2], GNoMe[2][3]);
		// 🔴 監査 1 巡目 判断できない 7: 守りの残りの所の証人（同じ 4 つの数）
		UE_LOG(LogTemp, Warning, TEXT("[CC-NOME2] 門の続き〔通った / 敵として / 味方として / 🔴 そのうち本当は敵〕: 回復の弾 %d / %d / %d / %d・状態の効果 %d / %d / %d / %d・スキルの効果の門 %d / %d / %d / %d・機体ごとの技の見え %d / %d / %d / %d・復帰の光 %d / %d / %d / %d・間の効果 %d / %d / %d / %d"),
		       GNoMe[3][0], GNoMe[3][1], GNoMe[3][2], GNoMe[3][3], GNoMe[4][0], GNoMe[4][1], GNoMe[4][2], GNoMe[4][3], GNoMe[5][0], GNoMe[5][1], GNoMe[5][2], GNoMe[5][3],
		       GNoMe[6][0], GNoMe[6][1], GNoMe[6][2], GNoMe[6][3], GNoMe[7][0], GNoMe[7][1], GNoMe[7][2], GNoMe[7][3], GNoMe[8][0], GNoMe[8][1], GNoMe[8][2], GNoMe[8][3]);
	}
#endif
}

int32 LocalTeam(const UWorld* W)
{
	// 手元の自機のチーム = 最初のローカルのプレイヤーコントローラーの機体の Team。居なければ 0（描かないサーバーの世界 = 手元のコントローラーが居ない）
	if (!W) { return 0; }
#if !UE_BUILD_SHIPPING
	if (GXGearCCRigNoMe != 0 && W->GetNetMode() == NM_Client) { return 0; }   // リグ: 届く前の窓と同じ値
#endif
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

// ════ 🔴 段 6: 保存する設定（docs/89 §8）════
static const float GSensMul[] = { 0.5f, 0.6f, 0.7f, 0.8f, 0.9f, 1.0f, 1.1f, 1.25f, 1.4f, 1.6f, 1.8f, 2.0f };   // 既定（PlayerDefaults）× これ
static constexpr int32 GSensMulOne = 5;
static float StepSens(float Cur, float Def, int32 Dir)
{
	const float M = (Cur > 0.f) ? Cur / Def : 1.f;
	int32 Best = GSensMulOne;
	for (int32 i = 0; i < int32(UE_ARRAY_COUNT(GSensMul)); ++i) { if (FMath::Abs(GSensMul[i] - M) < FMath::Abs(GSensMul[Best] - M)) { Best = i; } }
	const int32 N = FMath::Clamp(Best + Dir, 0, int32(UE_ARRAY_COUNT(GSensMul)) - 1);
	return (N == GSensMulOne) ? -1.f : Def * GSensMul[N];   // ×1.00 = 既定に従う（−1）= 確認部屋のキー 0 の段がまた効く
}
static float StepVol(float V) { return (V >= 0.999f) ? 0.f : FMath::Min(1.f, FMath::RoundToFloat((V + 0.1f) * 10.f) / 10.f); }
static void SetCvF(const TCHAR* Name, float V)
{
	if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		if (FMath::Abs(Cv->GetFloat() - V) > 1e-5f) { Cv->Set(V, ECVF_SetByGameSetting); }   // 引数・コンソールで決めた値（SetByConsole）が勝つ
	}
}
float Volume(int32 Cat)
{
	const FXGearSettings& S = XGearSettings();
	return FMath::Clamp(S.MasterVolume, 0.f, 1.f) * FMath::Clamp(Cat == 1 ? S.CueVolume : S.SfxVolume, 0.f, 1.f);
}
void ApplySettings(const TCHAR* Why)
{
	const FXGearSettings& S = XGearSettings();
	const bool bAuto = XGearSettingsAutoRun();
	if (!bAuto)
	{
		SetCvF(TEXT("xgear.CCAimSens"), S.AimSens > 0.f ? S.AimSens : -1.f);
		SetCvF(TEXT("xgear.CCFreeLookSens"), S.FreeLookSens > 0.f ? S.FreeLookSens : -1.f);
		SetCvF(TEXT("xgear.CCFreeLookToggle"), float(S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : -1));
		SetCvF(TEXT("xgear.CCFreeLookReturn"), float(S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : -1));
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SETTINGS] %s: %s ｜ 保存 = 照準 %.4f・自由 %.4f・方式 %d・戻り方 %d・音量 全体 %.2f / 効果 %.2f / 知らせ %.2f ｜ 効いている値 = 照準 %.4f°/カウント・自由アングル %.4f・方式 %d・戻り方 %d・音量 効果 %.2f / 知らせ %.2f"),
	       Why, bAuto ? TEXT("自動のラン（-XGearNoSavedSettings）= 保存した設定を当てない") : TEXT("保存した設定を当てた"),
	       S.AimSens, S.FreeLookSens, S.FreeLookToggle, S.FreeLookReturn, S.MasterVolume, S.SfxVolume, S.CueVolume,
	       AimSensDeg(), FreeLookSens(), FreeLookToggle(), FreeLookReturn(), Volume(0), Volume(1));
}
FString SettingsLines()
{
	const FXGearSettings& S = XGearSettings();
	const float A = S.AimSens > 0.f ? S.AimSens : PlayerDefaults::AimSensDeg;
	const float F = S.FreeLookSens > 0.f ? S.FreeLookSens : PlayerDefaults::FreeLookSensDeg;
	const int32 T = S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : PlayerDefaults::FreeLookToggle;
	const int32 R = S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : PlayerDefaults::FreeLookReturn;
	return FString::Printf(
		TEXT("CORE CONQUEST\n")
		TEXT("照準の感度        ×%.2f（%.3f°/カウント）\n")
		TEXT("自由アングルの感度 ×%.2f（%.3f°/カウント）\n")
		TEXT("自由アングル      %s ／ 離したとき %s\n")
		TEXT("音量（効果・知らせ）%.0f %% ／ %.0f %%（全体が掛かる）"),
		A / PlayerDefaults::AimSensDeg, A, F / PlayerDefaults::FreeLookSensDeg, F,
		T == 1 ? TEXT("切り替え（Shift）") : TEXT("押している間（Shift）"), FreeLookReturnName(R),
		S.SfxVolume * 100.f, S.CueVolume * 100.f);
}
void SettingsButton(int32 Which)
{
	FXGearSettings& S = XGearSettings();
	switch (Which)
	{
	case 0: S.AimSens = StepSens(S.AimSens, PlayerDefaults::AimSensDeg, -1); break;
	case 1: S.AimSens = StepSens(S.AimSens, PlayerDefaults::AimSensDeg, +1); break;
	case 2: S.FreeLookSens = StepSens(S.FreeLookSens, PlayerDefaults::FreeLookSensDeg, -1); break;
	case 3: S.FreeLookSens = StepSens(S.FreeLookSens, PlayerDefaults::FreeLookSensDeg, +1); break;
	case 4: S.FreeLookToggle = 1 - (S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : PlayerDefaults::FreeLookToggle); break;
	case 5: S.FreeLookReturn = ((S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : PlayerDefaults::FreeLookReturn) + 1) % 3; break;
	case 6: S.SfxVolume = StepVol(S.SfxVolume); break;
	case 7: S.CueVolume = StepVol(S.CueVolume); break;
	default: return;
	}
	ApplySettings(TEXT("設定の画面で変えた（保存は画面を出るとき）"));
}

// ════ 🔴 Ric 2026-11-24（指示 9）: CC のタイトルの「設定」の画面の行（音量は − / + で 10% ずつ・端で止まる = 回らない）════
int32 SettingsRowCount() { return 8; }
FString SettingsRowName(int32 Row)
{
	static const TCHAR* N[8] = { TEXT("照準の感度"), TEXT("自由アングルの感度"), TEXT("自由アングル（Shift）"), TEXT("離したとき"), TEXT("全体の音量"), TEXT("効果の音量"), TEXT("知らせの音量"), TEXT("画面の揺れ") };   // 8 行目 = P1 VFX（撃たれた時・爆発の近く・重い一撃の揺れ。0% = 揺れない）
	return N[FMath::Clamp(Row, 0, 7)];
}
FString SettingsRowValue(int32 Row)
{
	const FXGearSettings& S = XGearSettings();
	const float A = S.AimSens > 0.f ? S.AimSens : PlayerDefaults::AimSensDeg;
	const float F = S.FreeLookSens > 0.f ? S.FreeLookSens : PlayerDefaults::FreeLookSensDeg;
	const int32 T = S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : PlayerDefaults::FreeLookToggle;
	const int32 R = S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : PlayerDefaults::FreeLookReturn;
	switch (Row)
	{
	case 0: return FString::Printf(TEXT("×%.2f"), A / PlayerDefaults::AimSensDeg);
	case 1: return FString::Printf(TEXT("×%.2f"), F / PlayerDefaults::FreeLookSensDeg);
	case 2: return T == 1 ? TEXT("切り替え") : TEXT("押している間");
	case 3: return FreeLookReturnName(R);
	case 4: return FString::Printf(TEXT("%.0f%%"), FMath::Clamp(S.MasterVolume, 0.f, 1.f) * 100.f);
	case 5: return FString::Printf(TEXT("%.0f%%"), FMath::Clamp(S.SfxVolume, 0.f, 1.f) * 100.f);
	case 6: return FString::Printf(TEXT("%.0f%%"), FMath::Clamp(S.CueVolume, 0.f, 1.f) * 100.f);
	case 7: return FString::Printf(TEXT("%.0f%%"), FMath::Clamp(S.ShakeAmount, 0.f, 1.f) * 100.f);
	default: return FString();
	}
}
void SettingsRowStep(int32 Row, int32 Dir)
{
	FXGearSettings& S = XGearSettings();
	auto Vol = [Dir](float V) { return FMath::Clamp(FMath::RoundToFloat((FMath::Clamp(V, 0.f, 1.f) + 0.1f * float(Dir)) * 10.f) / 10.f, 0.f, 1.f); };
	switch (Row)
	{
	case 0: SettingsButton(Dir < 0 ? 0 : 1); return;
	case 1: SettingsButton(Dir < 0 ? 2 : 3); return;
	case 2: SettingsButton(4); return;
	case 3: SettingsButton(5); return;
	case 4: S.MasterVolume = Vol(S.MasterVolume); break;
	case 5: S.SfxVolume = Vol(S.SfxVolume); break;
	case 6: S.CueVolume = Vol(S.CueVolume); break;
	case 7: S.ShakeAmount = Vol(S.ShakeAmount); break;
	default: return;
	}
	ApplySettings(TEXT("設定の画面で変えた（保存は画面を出るとき）"));
}

// ════ 🔴 段 6: CC の HUD の書体 ════
// 前の書体（Roboto + 日本語の置き場の書体）= 見え 3 まで・書体の組 0・候補の書体が無いときの落ち先
static UFont* HudFontBase()
{
	static UFont* GFont = nullptr;
	static bool bLogged = false;
	UFont* Base = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (GXGearCCHudFont == 0 || !Base) { return Base; }
	if (GFont) { return GFont; }
	const FString Slot = FPaths::ProjectContentDir() / TEXT("XGearFonts");
	FString Jp;
	for (const TCHAR* Nm : { TEXT("XGearJP.ttf"), TEXT("XGearJP.otf") })
	{
		if (IFileManager::Get().FileExists(*(Slot / Nm))) { Jp = Slot / Nm; break; }
	}
	const bool bSlot = !Jp.IsEmpty();
	if (!bSlot) { Jp = FPaths::EngineContentDir() / TEXT("Slate/Fonts/DroidSansFallback.ttf"); }
	const FString Rb = FPaths::EngineContentDir() / TEXT("Slate/Fonts/Roboto-Regular.ttf");
	if (!IFileManager::Get().FileExists(*Jp) || !IFileManager::Get().FileExists(*Rb))
	{
		XGearCCProbe::Miss(TEXT("font"), Jp);
		if (!bLogged) { bLogged = true; UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 書体のファイルが無い（%s / %s）= エンジンの小さい書体のまま"), *Rb, *Jp); }
		return Base;
	}
	UFont* F = NewObject<UFont>(GetTransientPackage(), TEXT("XGearCCHudFont"));
	F->AddToRoot();   // 試合をまたいで使う（GC で消さない）
	F->FontCacheType = EFontCacheType::Runtime;
	F->LegacyFontSize = Base->LegacyFontSize;   // 大きさは前と同じ
	FTypefaceEntry& D = F->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
	D.Name = TEXT("Regular");
	D.Font = FFontData(Rb, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	FTypefaceEntry& Fb = F->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
	Fb.Name = TEXT("Regular");
	Fb.Font = FFontData(Jp, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	GFont = F;
	if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("font_hud"), FString::Printf(TEXT("欧文 %s + 日本語 %s（%s）"), *FPaths::GetCleanFilename(Rb), *FPaths::GetCleanFilename(Jp), bSlot ? TEXT("置き場 Content/XGearFonts") : TEXT("🔴 エンジン同梱 = 置き場の書体が無い"))); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] HUD の書体 = 欧文 %s + 日本語 %s（%s）・大きさ %d（エンジンの小さい書体と同じ）"),
	       *FPaths::GetCleanFilename(Rb), *FPaths::GetCleanFilename(Jp), bSlot ? TEXT("置き場 Content/XGearFonts の書体") : TEXT("エンジン同梱 = Apache License 2.0"), F->LegacyFontSize);
	return GFont;
}

// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 名札の細い書体 = 欧文 Roboto-Light（エンジン同梱）+ 日本語 Content/XGearFonts/XGearJPLight.ttf
//    （= assets/fonts/NotoSansJP-Light.ttf を xgear_ready.py が写した物・SIL OFL 1.1）。無ければ Regular の書体へ落ちて 1 回だけ 🔴（黙って落ちない）
static UFont* HudFontLightBase()
{
	static UFont* GFontL = nullptr;
	static bool bTriedL = false;
	UFont* Reg = HudFontBase();
	UFont* Base = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (GXGearCCHudFont == 0 || !Base || !Reg) { return Reg; }
	if (GFontL) { return GFontL; }
	if (bTriedL) { return Reg; }
	bTriedL = true;
	const FString JpL = FPaths::ProjectContentDir() / TEXT("XGearFonts") / TEXT("XGearJPLight.ttf");
	const FString RbL = FPaths::EngineContentDir() / TEXT("Slate/Fonts/Roboto-Light.ttf");
	const bool bJp = IFileManager::Get().FileExists(*JpL), bRb = IFileManager::Get().FileExists(*RbL);
	if (!bJp || !bRb)
	{
		XGearCCProbe::Miss(TEXT("font"), bJp ? RbL : JpL);
		UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 名札の細い書体が無い（欧文 %s = %s / 日本語 %s = %s）= 名札は Regular の書体のまま（assets/fonts/NotoSansJP-Light.ttf を置いて xgear_ready.py）"),
			   *RbL, bRb ? TEXT("在る") : TEXT("無い"), *JpL, bJp ? TEXT("在る") : TEXT("無い"));
		return Reg;
	}
	UFont* F = NewObject<UFont>(GetTransientPackage(), TEXT("XGearCCHudFontLight"));
	F->AddToRoot();
	F->FontCacheType = EFontCacheType::Runtime;
	F->LegacyFontSize = Base->LegacyFontSize;
	FTypefaceEntry& D = F->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
	D.Name = TEXT("Light");
	D.Font = FFontData(RbL, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	FTypefaceEntry& Fb = F->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
	Fb.Name = TEXT("Light");
	Fb.Font = FFontData(JpL, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	GFontL = F;
	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 名札の書体（Light）= 欧文 %s + 日本語 %s（置き場 Content/XGearFonts の書体）・大きさ %d"),
		   *FPaths::GetCleanFilename(RbL), *FPaths::GetCleanFilename(JpL), F->LegacyFontSize);
	return GFontL;
}

// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の組の候補（Google Fonts の OFL・ready が Content/XGearFonts/cand へ写す）
static int32 GXGearCCHudFontSet = 7;
static FAutoConsoleVariableRef CVarXGearCCHudFontSet(TEXT("xgear.CCHudFontSet"), GXGearCCHudFontSet,
	TEXT("CC: 見え 4 以上の書体の組（7 = 既定 = Ric の割り当て 2026-11-25〔docs/78 §5z〕= 得点・試合時間・上の大きな数字・決着の点数 = Kanit / ほか = IBM Plex Sans Condensed + IBM Plex Sans JP）"
	     "/ 1 = A Tomorrow + M PLUS 1p〔前の既定〕/ 2 = B Chakra Petch + Zen Kaku Gothic New / 3 = C Barlow Semi Condensed + BIZ UDPGothic / 0 = 前の書体 Roboto + Noto Sans JP"
	     "・docs/78 §5w-1 の候補 4 = D Kanit + M PLUS 1p / 5 = E IBM Plex Sans Condensed + IBM Plex Sans JP / 6 = F Titillium Web + M PLUS 1p"));
// 🔴 2026-11-25: 書体ごとの字の縦の位置を書体の組 1（Tomorrow = 見え 5 / 6 の置き方を決めた書体）にそろえる（em = 字の大きさの比・字の上の端に足す）。
//    測り = 字「0123456789HKLMNT」の墨の上下の真ん中（PIL・字の上の線 = 書体の ascender から）。Tomorrow 0.632 / Kanit 0.778 / IBM Plex Condensed 0.676 em
//    = そろえないと Kanit の数字は 0.15 字ぶん下へ（時計の大きさで約 6 px）= 得点の帯の色の部分の下から出る
static int32 GXGearCCHudFaceDy = 1;
static FAutoConsoleVariableRef CVarXGearCCHudFaceDy(TEXT("xgear.CCHudFaceDy"), GXGearCCHudFaceDy,
	TEXT("CC: 書体ごとの字の縦の位置を書体 A（Tomorrow）にそろえる（1 = 既定 / 0 = そろえない = 書体の線のまま）"));
// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3）の口
static int32 GXGearCCHud3 = 1;
static FAutoConsoleVariableRef CVarXGearCCHud3(TEXT("xgear.CCHud3"), GXGearCCHud3,
	TEXT("CC Ric 2026-12-11: 試合中の HUD。1 = 既定 = 全刷新（上の中央・味方の列・キルログ・自分のパネル・復帰待ちの輪 = HUD3 の部品 / 照準と印 = v5 / 字 = Chakra Petch 斜体）/ 0 = 前の HUD 全体"));
static float GXGearCCHud3Back = 0.60f;
static FAutoConsoleVariableRef CVarXGearCCHud3Back(TEXT("xgear.CCHud3Back"), GXGearCCHud3Back, TEXT("CC Ric 2026-12-11: HUD3 の枠の下に敷く暗い板の不透明度（既定 0.60・0 = 敷かない・1 = 濃い）"));
static float GXGearCCHudDarkDim = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHudDarkDim(TEXT("xgear.CCHudDarkDim"), GXGearCCHudDarkDim,
	TEXT("CC Ric 2026-12-11: 終盤の暗闇の中で HUD（一覧で描く板・字・線）の明るさに掛ける数（既定 1.0 = 変えない・例 0.7。照準と敵の印は下げない）"));
static float GXGearCCHudXhair5 = 0.175f;   // 🔴 tune7（Ric 2026-12-11 17:21「クロスヘアの大きさは全てのロールで 2 分の 1」）: 0.35 → 0.175
static FAutoConsoleVariableRef CVarXGearCCHudXhair5(TEXT("xgear.CCHudXhair5"), GXGearCCHudXhair5, TEXT("CC Ric 2026-12-11: 照準 v5 の大きさ = 画 256 × 256 に掛ける数（既定 0.175 = 1600 × 900 の画面で約 45 px・前の既定 = 0.35・画面の高さに合わせて伸び縮み）"));
static int32 GXGearCCHud3Ring = 0;
static FAutoConsoleVariableRef CVarXGearCCHud3Ring(TEXT("xgear.CCHud3Ring"), GXGearCCHud3Ring, TEXT("CC Ric 2026-12-11: 復帰待ちの輪。0 = 既定 = 復帰に向けて上から時計回りに満ちる / 1 = 残りの分だけ光る（減っていく）"));
// 🔴 tune7（Ric 2026-12-11 17:21・17:30・docs/94 §2.14 の末尾）: HUD の直しの口（どれも前へ戻せる）
static int32 GXGearCCHud3TeamFrame = 1;
static FAutoConsoleVariableRef CVarXGearCCHud3TeamFrame(TEXT("xgear.CCHud3TeamFrame"), GXGearCCHud3TeamFrame, TEXT("CC Ric 2026-12-11: HUD3 の枠の色。1 = 既定 = 自チームの色（自チームが赤 = 赤の版の部品・赤の版が無い部品は青のまま）/ 0 = 前 = いつも青の絵"));
static int32 GXGearCCHud3Hourglass = 0;
static FAutoConsoleVariableRef CVarXGearCCHud3Hourglass(TEXT("xgear.CCHud3Hourglass"), GXGearCCHud3Hourglass, TEXT("CC Ric 2026-12-11: 制圧の棒の下の、終盤までの時計（砂時計 + 残り）。0 = 既定 = 出さない / 1 = 前 = 出す"));
static int32 GXGearCCHud3Panel = 1;
static FAutoConsoleVariableRef CVarXGearCCHud3Panel(TEXT("xgear.CCHud3Panel"), GXGearCCHud3Panel, TEXT("CC Ric 2026-12-11: 左下の自分のパネル。1 = 既定 = ひし形の受けを左へ寄せ、板を Q のスキルの手前の余白まで右へ伸ばし、HP と SHIELD の棒を伸ばす / 0 = 前の形"));
static int32 GXGearCCHud3Fit = 1;
static FAutoConsoleVariableRef CVarXGearCCHud3Fit(TEXT("xgear.CCHud3Fit"), GXGearCCHud3Fit, TEXT("CC Ric 2026-12-11: ひし形の受けの中の印（v5）の置き方。1 = 既定 = 印の形がひし形にちょうど収まる中心と大きさで置く（絵から測った数）/ 0 = 前 = 絵の中心で置く"));
static int32 GXGearCCHudChibi = 15;
static FAutoConsoleVariableRef CVarXGearCCHudChibi(TEXT("xgear.CCHudChibi"), GXGearCCHudChibi, TEXT("CC Ric 2026-12-11: デフォルメの機体の画（T_CC_HC_<役>・1 ロール 1 枚）を出す所のビット: 1 味方の列 / 2 自分のパネル / 4 キルログ / 8 味方の頭上の名札（既定 15 = 全部・0 = 全部 今のひし形の印）。画が無い役は今の印のまま"));
static int32 GXGearCCHudChibiTest = 0;
static FAutoConsoleVariableRef CVarXGearCCHudChibiTest(TEXT("xgear.CCHudChibiTest"), GXGearCCHudChibiTest, TEXT("CC 確かめ: 1 = デフォルメの画の代わりに試しの画（T_CC_HCT_<役> = 役の番号の数の白い丸・縁の市松）を出す = 受け口の位置と大きさを見る（既定 0）"));
static int32 GXGearCCHudChibiVer = 6;   // 🔴 tune8（Ric 2026-12-12 00:34）: v6 = アサルトとジャマーの画の入れ替わりを直した物
static FAutoConsoleVariableRef CVarXGearCCHudChibiVer(TEXT("xgear.CCHudChibiVer"), GXGearCCHudChibiVer, TEXT("CC Ric 2026-12-11 20:59: デフォルメの機体の画の版。6 = 既定 = v6（2 層・アサルトとジャマーの画を正しい役へ・T_CC_HC6B_ / HC6F_）/ 5 = v5（2 層・アサルトとジャマーが入れ替わっている・T_CC_HC5B_ / HC5F_）/ 1 = v1（1 層・ひし形に切り出した画 T_CC_HC_）"));
static int32 GXGearCCHud3Killer = 2;   // 🔴 tune8（Ric 2026-12-12 00:34）
static FAutoConsoleVariableRef CVarXGearCCHud3Killer(TEXT("xgear.CCHud3Killer"), GXGearCCHud3Killer, TEXT("CC Ric 2026-12-11: 復帰の輪の印。2 = 既定 = 自分を倒した敵のデフォルメの機体を、倒した敵のチームの色の枠で、輪の上の中央に出す（Ric 2026-12-12 00:34）・倒した相手が居ない時は出さない / 1 = tune7 = 倒した敵のロールのひし形の印（枠は自チームの色）/ 0 = その前 = 自分のロールの印を輪の上の端に重ねて出す"));
static int32 GXGearCCHud3RingClear = 1;
static FAutoConsoleVariableRef CVarXGearCCHud3RingClear(TEXT("xgear.CCHud3RingClear"), GXGearCCHud3RingClear, TEXT("CC tune7（批評 = 復帰の円の中で数字に敵の印が重なる）: 1 = 既定 = 復帰待ちの間、輪の中に写る機体の頭上の印・名札・体力の棒を描かない / 0 = 前 = 描く"));
static bool GXGearCCHud3Live = false;
// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）: 配置・情報・見やすさは HUD3 のまま、見えを HUD4 の部品へ。HUD3 は口で戻せる（消さない）
static int32 GXGearCCHud4 = 1;
static FAutoConsoleVariableRef CVarXGearCCHud4(TEXT("xgear.CCHud4"), GXGearCCHud4, TEXT("CC Ric 2026-12-14: 試合中の HUD の見え。1 = 既定 = HUD4（白い線・すりガラス・ロールのロゴ・ストアの品の絵）/ 0 = HUD3（前のまま）"));
static int32 GXGearCCHud4Blur = 2;   // 🔴 測った（ms_a2）: GPU +0.15 ms（1 枚）/ +0.43 ms（板ごと）= 1 枚を既定
static FAutoConsoleVariableRef CVarXGearCCHud4Blur(TEXT("xgear.CCHud4Blur"), GXGearCCHud4Blur, TEXT("CC HUD4: すりガラスの後ろのぼかし。既定 2。1 = 板ごと（Slate のぼかしを板の内の箱に 1 つずつ・GPU +0.43 ms）/ 2 = 1 枚（GPU +0.15 ms）（Slate の post buffer = 試合の画を 1 回写し、材が板の形の内でぼかす）/ 0 = ぼかさない（重さの比べ）"));
static float GXGearCCHud4BlurPx = 6.f;
static FAutoConsoleVariableRef CVarXGearCCHud4BlurPx(TEXT("xgear.CCHud4BlurPx"), GXGearCCHud4BlurPx, TEXT("CC HUD4: 後ろのぼかしの強さ（ガウスの σ・見本 1672 × 941 の画素 = 画面の高さ ÷ 941 を掛ける・既定 6 = README）"));
static float GXGearCCHud4White = 0.06f;
static FAutoConsoleVariableRef CVarXGearCCHud4White(TEXT("xgear.CCHud4White"), GXGearCCHud4White, TEXT("CC HUD4: 板の白の混ぜ（既定 0.06 = README・ラフ F は約 0.12）"));
static float GXGearCCHud4Dark = 0.18f;
static FAutoConsoleVariableRef CVarXGearCCHud4Dark(TEXT("xgear.CCHud4Dark"), GXGearCCHud4Dark, TEXT("CC HUD4: 板の暗い色 #0A0E16 の濃さ（既定 0.18 = README）"));
static float GXGearCCHud4Glint = 0.55f;
static FAutoConsoleVariableRef CVarXGearCCHud4Glint(TEXT("xgear.CCHud4Glint"), GXGearCCHud4Glint, TEXT("CC HUD4: 上の縁の照り（既定 0.55 = README）"));
static float GXGearCCHud4Refl = 0.05f;
static FAutoConsoleVariableRef CVarXGearCCHud4Refl(TEXT("xgear.CCHud4Refl"), GXGearCCHud4Refl, TEXT("CC HUD4: 斜めの淡い反射（既定 0.05 = README）"));
static float GXGearCCHud4TextShadow = 0.f;
static FAutoConsoleVariableRef CVarXGearCCHud4TextShadow(TEXT("xgear.CCHud4TextShadow"), GXGearCCHud4TextShadow, TEXT("CC HUD4: 字の後ろの淡い暗い影（明るい昼の空で字が沈む時に上げる・既定 0 = README）"));
static int32 GXGearCCHudMock = 0;
static FAutoConsoleVariableRef CVarXGearCCHudMock(TEXT("xgear.CCHudMock"), GXGearCCHudMock, TEXT("CC 比べの画（見本と同じ場面）: 1 = HUD の数と名前を見本の物で描く（得点 24 : 22・1:24・62 % / 38 %・味方 4 人・撃破 2 行・HP 1549 / 1600・SHIELD 70 %・残高 650 HSH・2 番を選ぶ）。描くだけ = 試合は変えない・既定 0"), ECVF_Cheat);
static bool GXGearCCHud4Live = false;
static int32 GXGearCCHud4TeamTone = 1;   // 🔴 HUD4b（Ric 2026-12-15 の決め 1）: 既定 = 部品の青と赤
static FAutoConsoleVariableRef CVarXGearCCHud4TeamTone(TEXT("xgear.CCHud4TeamTone"), GXGearCCHud4TeamTone, TEXT("CC HUD4: チームの色の調子。1 = 既定（Ric 2026-12-15）= HUD4 の部品の青（78, 184, 232）と赤（232, 85, 114）= 棒・得点・制圧の中身・ストアの輪 / 0 = 前 = チームの色の候補（世界と同じ）"));
static float GXGearCCHud4SkillK = 1.30f;
static FAutoConsoleVariableRef CVarXGearCCHud4SkillK(TEXT("xgear.CCHud4SkillK"), GXGearCCHud4SkillK, TEXT("CC HUD4b 段 F1（Ric 2026-12-15）: スキルの絵・キーの札・間隔の倍率（既定 1.30 = 絵の一辺 約 88 px〔1080p〕= 右クリックのゲージの円くらい / 1 = 前）"));
static float GXGearCCHud4StoreK = 0.75f;
static FAutoConsoleVariableRef CVarXGearCCHud4StoreK(TEXT("xgear.CCHud4StoreK"), GXGearCCHud4StoreK, TEXT("CC HUD4b 段 F2（Ric 2026-12-15）: 右上のハッシュの板とアイテムの欄の倍率（字・R の画面の説明の欄も一緒・既定 0.75 / 1 = 前）"));
static int32 GXGearCCH4Dmg = 1, GXGearCCH4Jam = 1, GXGearCCH4Danger = 1, GXGearCCH4DmgMock = 0, GXGearCCH4ShieldMock = 0;
static float GXGearCCH4JamMock = 0.f, GXGearCCH4DangerMock = 0.f;
static FAutoConsoleVariableRef CVarXGearCCH4Dmg(TEXT("xgear.CCH4Dmg"), GXGearCCH4Dmg, TEXT("CC HUD4b 段 G4: 与えたダメージの合計の板とシールドを割った知らせの行（1 = 既定 / 0 = 出さない）"));
static FAutoConsoleVariableRef CVarXGearCCH4Jam(TEXT("xgear.CCH4Jam"), GXGearCCH4Jam, TEXT("CC HUD4b 段 G4: ジャマーのジャミングパルスの封印で HUD が乱れる（1 = 既定 / 0 = 乱れない）"));
static FAutoConsoleVariableRef CVarXGearCCH4Danger(TEXT("xgear.CCH4Danger"), GXGearCCH4Danger, TEXT("CC HUD4b 段 G4: 危険の縁（シールド 0・体力 30 % 以下・白・1 秒の脈）。1 = 既定 / 0 = 前の赤い縁（体力 25 % 未満）"));
static FAutoConsoleVariableRef CVarXGearCCH4DmgMock(TEXT("xgear.CCH4DmgMock"), GXGearCCH4DmgMock, TEXT("CC HUD4b 段 G4: 値を変えた時にその数の当たりをダメージの合計へ足す（確認部屋）"));
static FAutoConsoleVariableRef CVarXGearCCH4ShieldMock(TEXT("xgear.CCH4ShieldMock"), GXGearCCH4ShieldMock, TEXT("CC HUD4b 段 G4: 値を変えた時にシールドを割った知らせの行を足す（1〜5 = 敵の役・確認部屋）"));
static FAutoConsoleVariableRef CVarXGearCCH4JamMock(TEXT("xgear.CCH4JamMock"), GXGearCCH4JamMock, TEXT("CC HUD4b 段 G4: 値を変えた時にその秒の封印（ジャミングパルス）を手元で作る = HUD の乱れを見る（確認部屋）"));
static FAutoConsoleVariableRef CVarXGearCCH4DangerMock(TEXT("xgear.CCH4DangerMock"), GXGearCCH4DangerMock, TEXT("CC HUD4b 段 G4: 危険の縁を見る体力の割合（0 = 切 = 本当の体力 / 0.2 = 体力 20 % の縁）"));
static int32 GXGearCCH4MapV = 1, GXGearCCH4MapFull = 1, GXGearCCH4MapStop = 1, GXGearCCH4MapMock = 0;
static float GXGearCCH4MapZoom = 2.f;
static uint64 GXGearCCMapOpenFrame = 0;
static FAutoConsoleVariableRef CVarXGearCCH4MapV(TEXT("xgear.CCH4MapV"), GXGearCCH4MapV, TEXT("CC HUD4b 段 H1（Ric 2026-12-15）: ミニマップ = 寄せる・自機の向きが上・自機を 3 割下・範囲の外を縁に留める。1 = 既定 / 0 = 前（全体が入る・北が上）"));
static FAutoConsoleVariableRef CVarXGearCCH4MapZoom(TEXT("xgear.CCH4MapZoom"), GXGearCCH4MapZoom, TEXT("CC HUD4b 段 H1: ミニマップの縮尺の倍率（前の全体が入る縮尺に対して・既定 2）"));
static FAutoConsoleVariableRef CVarXGearCCH4MapFull(TEXT("xgear.CCH4MapFull"), GXGearCCH4MapFull, TEXT("CC HUD4b 段 H2: M を押している間 = 全体の地図（1 = 既定 / 0 = 出さない）"));
static FAutoConsoleVariableRef CVarXGearCCH4MapStop(TEXT("xgear.CCH4MapStop"), GXGearCCH4MapStop, TEXT("CC HUD4b 段 H2: 全体の地図の間は照準と射撃を止める（1 = 既定 = R のストアと同じ / 0 = 止めない）"));
static FAutoConsoleVariableRef CVarXGearCCH4MapMock(TEXT("xgear.CCH4MapMock"), GXGearCCH4MapMock, TEXT("CC HUD4b 段 H2: 1 = M を押した事にする（全体の地図を撮る・確認部屋）"));
static int32 GXGearCCH4Victory = 1;
static FAutoConsoleVariableRef CVarXGearCCH4Victory(TEXT("xgear.CCH4Victory"), GXGearCCH4Victory, TEXT("CC HUD4b 段 G3（Ric 2026-12-15）: 勝利の演出（HUD が消える → 光の帯 → 題字 VICTORY → 自分の機体のカメラ → 小さな札へ畳む）。1 = 既定 / 0 = 前の終わり"));
static float GXGearCCH4VicHold = 3.6f;
static FAutoConsoleVariableRef CVarXGearCCH4VicHold(TEXT("xgear.CCH4VicHold"), GXGearCCH4VicHold, TEXT("CC HUD4b 段 G3: 勝ちの時にリザルトへ移るまでの秒（既定 3.6 = 題字が畳まれる 3.32 秒の後）。負けと引き分けは xgear.CCEndHoldSec のまま"));
static int32 GXGearCCH4VicCam = 1;
static FAutoConsoleVariableRef CVarXGearCCH4VicCam(TEXT("xgear.CCH4VicCam"), GXGearCCH4VicCam, TEXT("CC HUD4b 段 G3: 0.98 秒で自分の機体を映すカメラへ切り替える（1 = 既定 / 0 = 替えない）"));
static float GXGearCCH4VicCamDist = 360.f, GXGearCCH4VicCamH = 105.f, GXGearCCH4VicCamSide = 125.f, GXGearCCH4VicCamLookZ = 28.f;   // 🔴 直し 7: 斜め前（8 通りを並べて見本の構図にいちばん近い物）   // 🔴 HUD4b 段 G 直し 6
static FAutoConsoleVariableRef CVarXGearCCH4VicCamLookZ(TEXT("xgear.CCH4VicCamLookZ"), GXGearCCH4VicCamLookZ, TEXT("CC HUD4b 段 G 直し 6: 勝ちのカメラが見る所の高さ（機体からの cm・既定 28 / 前 40）"));   // 🔴 HUD4b 段 G 直し 4: 見本 = 正面から近く（前 = 520・160・120 = 斜め前・遠い）
static FAutoConsoleVariableRef CVarXGearCCH4VicCamDist(TEXT("xgear.CCH4VicCamDist"), GXGearCCH4VicCamDist, TEXT("CC HUD4b 段 G3: 勝ちのカメラの機体の前の距離（cm・既定 360 / 前 520）"));
static FAutoConsoleVariableRef CVarXGearCCH4VicCamH(TEXT("xgear.CCH4VicCamH"), GXGearCCH4VicCamH, TEXT("CC HUD4b 段 G3: 勝ちのカメラの高さ（cm・既定 105 / 前 160）"));
static FAutoConsoleVariableRef CVarXGearCCH4VicCamSide(TEXT("xgear.CCH4VicCamSide"), GXGearCCH4VicCamSide, TEXT("CC HUD4b 段 G3: 勝ちのカメラの横のずれ（cm・既定 125 = 斜め前 / 前 120）"));
static int32 GXGearCCH4VicMock = 0;
static FAutoConsoleVariableRef CVarXGearCCH4VicMock(TEXT("xgear.CCH4VicMock"), GXGearCCH4VicMock, TEXT("CC HUD4b 段 G3: 値を変えた時に勝利の演出を今の場面の上で流す（確認部屋・6.5 秒で HUD とカメラを元へ）"));
static float GXGearCCHud4StoreInfoK = 1.f;
static int32 GXGearCCHudStamp = 0;
static int32 GXGearCCHudLayerLog = 0;   // 🔴 HUD4c 4（計器）
static FAutoConsoleVariableRef CVarXGearCCHudLayerLog(TEXT("xgear.CCHudLayerLog"), GXGearCCHudLayerLog, TEXT("CC HUD4c 4（計器）: 世界に付く印（コアの方向・名札・敵の印・撃破の印）と定位置の HUD（板・字）の重なり・定位置の字どうしの重なりを名指しする行 [CC-HUD-LAYER]（1 = 重なりが在る時に 1 秒ごと + 10 秒のまとめ / 0 = 既定 = 測らない）"));
static int32 GXGearCCHudLayerHits = 0;   // 重なりの始まりの数（撮る口 15 の合図）
static int32 GXGearCCHudCoreMarkMock = 0;   // 🔴 HUD4c 4（見本の場面）
static FAutoConsoleVariableRef CVarXGearCCHudCoreMarkMock(TEXT("xgear.CCHudCoreMarkMock"), GXGearCCHudCoreMarkMock, TEXT("CC HUD4c 4（見本の場面・Ric の確認部屋の 3 枚目）: 1 = コアの方向の印を左の端（0.07 W）・高さ xgear.CCHudCoreMarkMockY に争奪中の金で置き、撃破の札の 1 行目を HARROW に（xgear.CCHudMock 1 と使う）。描くだけ・既定 0"));
static float GXGearCCHudCoreMarkMockY = 0.28f;
static FAutoConsoleVariableRef CVarXGearCCHudCoreMarkMockY(TEXT("xgear.CCHudCoreMarkMockY"), GXGearCCHudCoreMarkMockY, TEXT("CC HUD4c 4: 見本の場面のコアの方向の印の高さ（画面の高さの比・既定 0.28 = 味方 4 人の列と撃破の札の間）"));
static int32 GXGearCCHudTrackAll = 0;
static FAutoConsoleVariableRef CVarXGearCCHudTrackAll(TEXT("xgear.CCHudTrackAll"), GXGearCCHudTrackAll, TEXT("CC HUD4b 段 G 直し 13: 字間（FTrack）を全部の字で 1 字ずつ置いて効かせる（Slate の MakeText は LetterSpacing を描きに使わない = 段 A〜F の名簿の名前・撃破の行の字間は一度も描かれていなかった）。0 = 既定 = 今の見え（段 G の CORE CONQUEST だけ効かせる）/ 1 = 全部"));
static FAutoConsoleVariableRef CVarXGearCCHudStamp(TEXT("xgear.CCHudStamp"), GXGearCCHudStamp, TEXT("CC HUD4b 段 G 直し 10（計器）: 枚に HUD の時計を刻む = 左下の 26 升（白黒の見本 2 + ミリ秒の下 24 ビット）。撮った枚の本当の時刻を枚から読む（0 = 既定 = 描かない）"));
static int32 GXGearCCHud4SmallEdge = 1;
static FAutoConsoleVariableRef CVarXGearCCHud4SmallEdge(TEXT("xgear.CCHud4SmallEdge"), GXGearCCHud4SmallEdge, TEXT("CC HUD4b 段 F 直し 6: 字の下限より小さい字（ストアの 0.75 倍の字）の縁取りを 2 画素に（1 = 既定 = 明るい空の上でも読める / 0 = 前の 1 画素）"));
static FAutoConsoleVariableRef CVarXGearCCHud4StoreInfoK(TEXT("xgear.CCHud4StoreInfoK"), GXGearCCHud4StoreInfoK, TEXT("CC HUD4b 段 F2: R の画面の説明の欄の倍率（既定 1 = 前の大きさ = 焼き込みの字が読める・置き場は縮めた枠の下へ寄せる / 0.75 = 枠と同じ倍率）"));
static int32 GXGearCCHud4MarkV = 1;
static FAutoConsoleVariableRef CVarXGearCCHud4MarkV(TEXT("xgear.CCHud4MarkV"), GXGearCCHud4MarkV, TEXT("CC HUD4b 段 F3（Ric 2026-12-15）: 得点板の下のコアと拠点の印。1 = 既定 = 細い線と淡い光のひし形（見本）/ 0 = 前の絵（T_CC_H4_coremark_*）"));
static float GXGearCCHud4MarkPx = 34.f;
static FAutoConsoleVariableRef CVarXGearCCHud4MarkPx(TEXT("xgear.CCHud4MarkPx"), GXGearCCHud4MarkPx, TEXT("CC HUD4b 段 F3: 印の一辺（ひし形の先から先・1080p の画素・既定 34 = 見本）"));
static int32 GXGearCCHud4BlurBand = 1;
static FAutoConsoleVariableRef CVarXGearCCHud4BlurBand(TEXT("xgear.CCHud4BlurBand"), GXGearCCHud4BlurBand, TEXT("CC HUD4b 段 F4（Ric 2026-12-15）: 板ごとの Slate のぼかし（xgear.CCHud4Blur 1・ストアの予約中の品）の形。1 = 既定 = 板の形の内の横の帯 3 本（形の外へ出さない）/ 0 = 前 = 形の外接の箱を角の分だけ内へ寄せた 1 つの箱（得点の紋で 21 % が形の外）"));
// 🔴 HUD4 段 B（Ric 2026-12-14・docs/100 §9.6・§9.7）: ストアのガワの口（確認部屋で全部の見えを見る = 状態を切り替える口・どれも描くだけ）
static uint64 GXGearCCStoreOpenFrame = 0;
static uint64 GXGearCCStoreEscFrame = 0;
static bool GXGearCCStoreKeysOff = false;
static int32 GXGearCCStoreKeysPractice = 1;
static FAutoConsoleVariableRef CVarXGearCCStoreKeysPractice(TEXT("xgear.CCStoreKeysPractice"), GXGearCCStoreKeysPractice, TEXT("CC HUD4 段 B: 確認部屋の 1・2・3・R・G。1 = 既定 = ストアのキー（練習の口の青の候補・出撃点へ・落とし口の練習は止まる）/ 0 = 練習の口（ストアのキーは止まる）"));
static int32 GXGearCCStoreBal = -1;
static FAutoConsoleVariableRef CVarXGearCCStoreBal(TEXT("xgear.CCStoreBal"), GXGearCCStoreBal, TEXT("CC HUD4 段 B: ストアの残高の見え（HSH・−1 = 既定 = ガワの 0 = 3 つとも買えない見え）。描くだけ"));
static int32 GXGearCCStoreRate = 0;
static FAutoConsoleVariableRef CVarXGearCCStoreRate(TEXT("xgear.CCStoreRate"), GXGearCCStoreRate, TEXT("CC HUD4 段 B: 残高の増え +N/s の見え（0 = 既定 = 出さない）。描くだけ"));
static int32 GXGearCCStoreBought = -1;
static FAutoConsoleVariableRef CVarXGearCCStoreBought(TEXT("xgear.CCStoreBought"), GXGearCCStoreBought, TEXT("CC HUD4 段 B: 買った後の見え（ビット 1 = 1 番・2 = 2 番・4 = 3 番 = チェックの印 + 絵を 35 %・−1 = 既定 = ガワの状態）"));
static FString GXGearCCStoreRsv;
static FAutoConsoleVariableRef CVarXGearCCStoreRsv(TEXT("xgear.CCStoreRsv"), GXGearCCStoreRsv, TEXT("CC HUD4 段 B: 予約の並びの見え（品の番号の字の並び 例 21 = 2 番が #1・1 番が #2・空 = 既定 = ガワの状態 = 右長押しで足す）"));
static int32 GXGearCCStoreFund = -1;
static FAutoConsoleVariableRef CVarXGearCCStoreFund(TEXT("xgear.CCStoreFund"), GXGearCCStoreFund, TEXT("CC HUD4 段 B: 基金の帯の見え（埋まった区切り 0〜5・−1 = 既定 = ガワの状態 = G 長押しで出る）"));
static int32 GXGearCCStoreSel = -1;
static FAutoConsoleVariableRef CVarXGearCCStoreSel(TEXT("xgear.CCStoreSel"), GXGearCCStoreSel, TEXT("CC HUD4 段 B: 選ぶ品の見え（0〜2 = 1〜3 番・−1 = 既定 = ガワの状態）"));
static int32 GXGearCCStoreOpenForce = 0;
static FAutoConsoleVariableRef CVarXGearCCStoreOpenForce(TEXT("xgear.CCStoreOpen"), GXGearCCStoreOpenForce, TEXT("CC HUD4 段 B: 1 = R のストアの画面を開いたままの見え（照準と射撃も止まる）・0 = 既定 = R で開く"));
static float GXGearCCStoreHold = -1.f;
static FAutoConsoleVariableRef CVarXGearCCStoreHold(TEXT("xgear.CCStoreHold"), GXGearCCStoreHold, TEXT("CC HUD4 段 B: 長押しの輪の満ちの見え（0〜1・選んだ品の上に左長押しの輪・−1 = 既定 = ガワの状態）"));
static int32 GXGearCCResp4 = 1;
static FAutoConsoleVariableRef CVarXGearCCResp4(TEXT("xgear.CCResp4"), GXGearCCResp4, TEXT("CC HUD4 段 C: 1 = 既定 = リスポーン待ちの画面（倒されました・倒した敵・残り秒の輪・リスポーンします）/ 0 = 段 A の輪だけ"));
static float GXGearCCResp4BlinkSec = 1.6f;
static FAutoConsoleVariableRef CVarXGearCCResp4BlinkSec(TEXT("xgear.CCResp4BlinkSec"), GXGearCCResp4BlinkSec, TEXT("CC HUD4 段 C: 下段「リスポーンします」の点滅の周期（秒・既定 1.6 = sine で 1 往復）"));
static float GXGearCCResp4BlinkMin = 0.20f;   // 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 見出し「倒されました」の最も暗い = 0.20（前 0.35）・下段は xgear.CCResp4SubBlinkMin
static FAutoConsoleVariableRef CVarXGearCCResp4BlinkMin(TEXT("xgear.CCResp4BlinkMin"), GXGearCCResp4BlinkMin, TEXT("CC HUD4 段 C: 点滅の最も暗い時の明るさ（🔴 HUD4e: 見出しの点滅 = 既定 0.20 = 100 % ↔ 20 % / 前 0.35。下段は xgear.CCResp4SubBlinkMin）"));
static float GXGearCCResp4Plate = 1.f;
static FAutoConsoleVariableRef CVarXGearCCResp4Plate(TEXT("xgear.CCResp4Plate"), GXGearCCResp4Plate, TEXT("CC HUD4 段 C: 暗い板の濃さの倍率（既定 1 = 絵のまま = 真ん中 0.62 → 四隅 0.79・0〜1）"));
static float GXGearCCResp4Blur = 11.f;
static FAutoConsoleVariableRef CVarXGearCCResp4Blur(TEXT("xgear.CCResp4Blur"), GXGearCCResp4Blur, TEXT("CC HUD4 段 C: 後ろのぼかしの強さ（1080 の画面の画素の σ・既定 11・0 = ぼかさない）"));
static int32 GXGearCCResp4MockRun = 0;
static FAutoConsoleVariableRef CVarXGearCCResp4MockRun(TEXT("xgear.CCResp4MockRun"), GXGearCCResp4MockRun, TEXT("CC HUD4 段 C: 見本の場面（xgear.CCHudMock 3）の残り秒 = 0 で 7 秒のまま / 1 で 10 → 0 を回す（数の替わりと弧の動きを見る）"));
static float GXGearCCResp4Slow = 1.f;
static FAutoConsoleVariableRef CVarXGearCCResp4Slow(TEXT("xgear.CCResp4Slow"), GXGearCCResp4Slow, TEXT("CC HUD4 段 C: リスポーン待ちの画面の入り・出・数の替わりの動きを N 倍遅く（撮って確かめる・既定 1）"));
static int32 GXGearCCMeet = 1;
static FAutoConsoleVariableRef CVarXGearCCMeet(TEXT("xgear.CCMeet"), GXGearCCMeet, TEXT("CC HUD4 段 D（docs/94 §2.18）: 1 = 既定 = 出撃前の作戦会議（ロール選択を含む・60 秒・全員の準備完了で 5 秒）/ 0 = 前のロール選択の画面（1〜5 で選んで即出撃）"));
static int32 GXGearCCStoreHoldKind = 2;
static FAutoConsoleVariableRef CVarXGearCCStoreHoldKind(TEXT("xgear.CCStoreHoldKind"), GXGearCCStoreHoldKind, TEXT("CC HUD4 段 B: xgear.CCStoreHold の輪の種類（2 = 既定 = 左長押し = 自チームの色 / 3 = 右長押し = 白）"));
static int32 GXGearCCStoreRsvNow = 0;
static FAutoConsoleVariableRef CVarXGearCCStoreRsvNow(TEXT("xgear.CCStoreRsvNow"), GXGearCCStoreRsvNow, TEXT("CC HUD4 段 B: 1〜3 = 値が変わった時にその品の予約を足す / 外す（右長押しと同じ = 弧で左下の口へ飛ぶ動きを見る）・0 = 既定"));
static FVector4f GXGearCCStoreRects[22];   // 0〜2 = 枠 / 3〜5 = 左下の口（10〜12）/ 6〜21 = R の画面の並びの品（20〜35 = RI1 段 4）
static float GXGearCCStoreFlySlow = 1.f;
static FAutoConsoleVariableRef CVarXGearCCStoreFlySlow(TEXT("xgear.CCStoreFlySlow"), GXGearCCStoreFlySlow, TEXT("CC HUD4 段 B: 予約の動きの長さの倍率（1 = 既定 = 浮く 150 ms + 弧 400 ms / 10 = 10 倍遅く = 撮って確かめる）"));
int32 Hud3() { return GXGearCCHud3; }
float Hud3Back() { return FMath::Clamp(GXGearCCHud3Back, 0.f, 1.f); }
float HudDarkDim() { return FMath::Clamp(GXGearCCHudDarkDim, 0.2f, 1.f); }
float HudXhair5() { return FMath::Clamp(GXGearCCHudXhair5, 0.10f, 1.50f); }
int32 Hud3Ring() { return GXGearCCHud3Ring; }
int32 Hud3TeamFrame() { return GXGearCCHud3TeamFrame; }
int32 Hud3Hourglass() { return GXGearCCHud3Hourglass; }
int32 Hud3Panel() { return GXGearCCHud3Panel; }
int32 Hud3Fit() { return GXGearCCHud3Fit; }
int32 HudChibi() { return GXGearCCHudChibi & 15; }
int32 HudChibiTest() { return GXGearCCHudChibiTest; }
int32 HudChibiVer() { return GXGearCCHudChibiVer; }
int32 Hud3Killer() { return GXGearCCHud3Killer; }
int32 Hud3RingClear() { return GXGearCCHud3RingClear; }
void SetHud3Live(bool bLive) { GXGearCCHud3Live = bLive; }
bool Hud3Live() { return GXGearCCHud3Live; }
int32 Hud4() { return GXGearCCHud4; }
int32 Hud4Blur() { return FMath::Clamp(GXGearCCHud4Blur, 0, 2); }
float Hud4BlurPx() { return FMath::Clamp(GXGearCCHud4BlurPx, 0.f, 40.f); }
float Hud4White() { return FMath::Clamp(GXGearCCHud4White, 0.f, 1.f); }
float Hud4Dark() { return FMath::Clamp(GXGearCCHud4Dark, 0.f, 1.f); }
float Hud4Glint() { return FMath::Clamp(GXGearCCHud4Glint, 0.f, 2.f); }
float Hud4Refl() { return FMath::Clamp(GXGearCCHud4Refl, 0.f, 1.f); }
float Hud4TextShadow() { return FMath::Clamp(GXGearCCHud4TextShadow, 0.f, 1.f); }
int32 HudMock() {
#if UE_BUILD_SHIPPING
	return XGearCCProbe::On() ? GXGearCCHudMock : 0;   // 🔴 PKG1: 製品の版 = 計器（-XGearProbe=）の時だけ見本の場面を通す（引数なし = 前と同じ 0）
#else
	return GXGearCCHudMock;
#endif
}
void SetHud4Live(bool bLive) { GXGearCCHud4Live = bLive; }
int32 Hud4TeamTone() { return GXGearCCHud4TeamTone; }
float Hud4SkillK() { return FMath::Clamp(GXGearCCHud4SkillK, 0.5f, 2.f); }
float Hud4StoreK() { return FMath::Clamp(GXGearCCHud4StoreK, 0.4f, 1.5f); }
float Hud4StoreInfoK() { return FMath::Clamp(GXGearCCHud4StoreInfoK, 0.4f, 1.5f); }
int32 H4Victory() { return GXGearCCH4Victory; }
int32 H4MapV() { return GXGearCCH4MapV; }
float H4MapZoom() { return FMath::Clamp(GXGearCCH4MapZoom, 0.5f, 6.f); }
int32 H4MapFull() { return GXGearCCH4MapFull; }
int32 H4MapMock() { return GXGearCCH4MapMock; }
bool MapOpen() { return GXGearCCMapOpenFrame != 0 && GFrameCounter - GXGearCCMapOpenFrame <= 2; }
void SetMapOpen(bool bOpen) { GXGearCCMapOpenFrame = bOpen ? FMath::Max<uint64>(GFrameCounter, 1) : 0; }
bool MapStopsAim() { return GXGearCCH4MapStop != 0 && MapOpen(); }
float H4VicCamLookZ() { return FMath::Clamp(GXGearCCH4VicCamLookZ, -100.f, 200.f); }
int32 H4Dmg() { return GXGearCCH4Dmg; }
int32 H4Jam() { return GXGearCCH4Jam; }
int32 H4Danger() { return GXGearCCH4Danger; }
int32 H4DmgMock() { return GXGearCCH4DmgMock; }
int32 H4ShieldMock() { return GXGearCCH4ShieldMock; }
float H4JamMock() { return GXGearCCH4JamMock; }
float H4DangerMock() { return GXGearCCH4DangerMock; }
float H4VicHold() { return FMath::Clamp(GXGearCCH4VicHold, 0.f, 6.f); }
int32 H4VicCam() { return GXGearCCH4VicCam; }
FVector H4VicCamOfs() { return FVector(GXGearCCH4VicCamDist, GXGearCCH4VicCamSide, GXGearCCH4VicCamH); }
int32 H4VicMock() { return GXGearCCH4VicMock; }
int32 Hud4SmallEdge() { return GXGearCCHud4SmallEdge; }
int32 HudStamp() { return GXGearCCHudStamp; }
int32 HudLayerLog() { return GXGearCCHudLayerLog; }   // 🔴 HUD4c 4
int32 HudLayerHits() { return GXGearCCHudLayerHits; }
void NoteHudLayerHit() { ++GXGearCCHudLayerHits; }
int32 HudCoreMarkMock() { return GXGearCCHudCoreMarkMock; }   // 🔴 HUD4c 4
float HudCoreMarkMockY() { return GXGearCCHudCoreMarkMockY; }
int32 HudTrackAll() { return GXGearCCHudTrackAll; }
int32 Hud4MarkV() { return GXGearCCHud4MarkV; }
float Hud4MarkPx() { return FMath::Clamp(GXGearCCHud4MarkPx, 12.f, 120.f); }
int32 Hud4BlurBand() { return GXGearCCHud4BlurBand; }
FLinearColor Hud4TeamColor(int32 Team, int32 LocalTeam)
{
	if (GXGearCCHud4TeamTone != 1) { return TeamColor(Team, LocalTeam); }
	return TeamIsBlue(Team, LocalTeam) ? FLinearColor(0.0739f, 0.4878f, 0.8122f, 1.f) : FLinearColor(0.8122f, 0.0892f, 0.1701f, 1.f);   // 部品の青 (78, 184, 232)・赤 (232, 85, 114) の線形
}
bool StoreOpen() { return GXGearCCStoreOpenFrame != 0 && GFrameCounter - GXGearCCStoreOpenFrame <= 2; }
void SetStoreEscEaten() { GXGearCCStoreEscFrame = FMath::Max<uint64>(GFrameCounter, 1); }
bool StoreEscEaten() { return GXGearCCStoreEscFrame != 0 && GFrameCounter - GXGearCCStoreEscFrame <= 3; }
void SetStoreOpen(bool bOpen) { GXGearCCStoreOpenFrame = bOpen ? FMath::Max<uint64>(GFrameCounter, 1) : 0; }
int32 StoreKeysPractice() { return GXGearCCStoreKeysPractice; }
bool StoreKeysOff() { return GXGearCCStoreKeysOff; }
void SetStoreKeysOff(bool bOff) { GXGearCCStoreKeysOff = bOff; }
int32 StoreBal() { return GXGearCCStoreBal; }
int32 StoreRate() { return GXGearCCStoreRate; }
int32 StoreBought() { return GXGearCCStoreBought; }
FString StoreRsv() { return GXGearCCStoreRsv; }
int32 StoreFund() { return GXGearCCStoreFund; }
int32 StoreSel() { return GXGearCCStoreSel; }
int32 StoreOpenForce() { return GXGearCCStoreOpenForce; }
float StoreHold() { return GXGearCCStoreHold; }
int32 StoreHoldKind() { return GXGearCCStoreHoldKind == 3 ? 3 : 2; }
int32 Meet() { return GXGearCCMeet; }
int32 Resp4() { return GXGearCCResp4; }
float Resp4BlinkSec() { return GXGearCCResp4BlinkSec; }
float Resp4BlinkMin() { return GXGearCCResp4BlinkMin; }
float Resp4Plate() { return GXGearCCResp4Plate; }
float Resp4Blur() { return GXGearCCResp4Blur; }
int32 Resp4MockRun() { return GXGearCCResp4MockRun; }
float Resp4Slow() { return GXGearCCResp4Slow; }
int32 StoreRsvNow() { return GXGearCCStoreRsvNow; }
float StoreFlySlow() { return GXGearCCStoreFlySlow; }
static int32 StoreRectIdx(int32 K) { return (K >= 20 && K < 36) ? 6 + (K - 20) : (K >= 10 && K < 13) ? 3 + (K - 10) : (K >= 0 && K < 3) ? K : -1; }
void SetStoreRect(int32 K, const FVector4f& R) { const int32 I = StoreRectIdx(K); if (I >= 0) { GXGearCCStoreRects[I] = R; } }
FVector4f StoreRect(int32 K) { const int32 I = StoreRectIdx(K); return (I >= 0) ? GXGearCCStoreRects[I] : FVector4f(0.f, 0.f, 0.f, 0.f); }
bool Hud4Live() { return GXGearCCHud4Live; }
// 書体の組: HUD3 で描くフレームは、口が既定（7）のままなら組 8（Chakra Petch 斜体）。口を 7 以外にしていればその組
int32 HudFontSet() { const int32 S = FMath::Clamp(GXGearCCHudFontSet, 0, 8); return (GXGearCCHud3Live && S == 7) ? 8 : S; }
float HudFaceDy(int32 Set, int32 Face)
{
	if (GXGearCCHudFaceDy == 0) { return 0.f; }
	static const float Dy[7][3] = { { 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f }, { -0.0105f, -0.0105f, -0.0105f }, { -0.018f, -0.019f, -0.0175f },
	                                { -0.1505f, -0.1465f, -0.1465f }, { -0.0445f, -0.0445f, -0.0445f }, { -0.167f, -0.159f, -0.1705f } };
	if (Face == 5) { return Dy[3][2]; }   // 🔴 HUD4f: 日本語の太字（組 3 = BIZ UDPゴシックの組の縦）
	if (Face == 4) { return Dy[2][2]; }   // 🔴 HUD4c 3: 題字 = Chakra Petch の太い斜体（組 8 = 組 2 と同じ書体の線）
	Set = FMath::Clamp(Set, 0, 8);
	Face = FMath::Clamp(Face, 0, 3);
	if (Set == 8) { return Dy[2][FMath::Min(Face, 2)]; }   // 組 8 = Chakra Petch（組 2 と同じ書体の線）
	if (Set == 7) { return Face == 3 ? Dy[4][2] : Dy[5][Face]; }
	return Dy[Set][FMath::Min(Face, 2)];
}
UFont* HudFontOfSet(int32 Set, int32 Face)
{
	if (Face == 5)   // 🔴 HUD4f（docs/94 §2.24・README「撃破」= 日本語の太字）: 字の種類 5 = 欧字 Chakra Petch Bold Italic + 日本語 BIZ UDPゴシック Bold（SIL OFL・assets/fonts/cand/bizudpgothic）
	{
		static UFont* GJpBold = nullptr;
		static bool bTriedJb = false;
		if (GJpBold) { return GJpBold; }
		UFont* Fb5 = HudFontOfSet(8, 0);
		if (bTriedJb) { return Fb5; }
		bTriedJb = true;
		UFont* Base5 = GEngine ? GEngine->GetSmallFont() : nullptr;
		const FString Dir5 = FPaths::ProjectContentDir() / TEXT("XGearFonts") / TEXT("cand");
		const FString L5 = Dir5 / TEXT("ChakraPetch-Italic-Bold.ttf"), J5 = Dir5 / TEXT("BIZUDPGothic-Bold.ttf");
		if (!Base5 || !IFileManager::Get().FileExists(*L5) || !IFileManager::Get().FileExists(*J5))
		{
			XGearCCProbe::Miss(TEXT("font"), J5);
			UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 字の種類 5（日本語の太字）の書体が無い（%s / %s）= 組 8 の字 0 で描く"), *L5, *J5);
			return Fb5;
		}
		UFont* F5 = NewObject<UFont>(GetTransientPackage(), TEXT("XGearCCHudFontJpBold"));
		F5->AddToRoot();
		F5->FontCacheType = EFontCacheType::Runtime;
		F5->LegacyFontSize = Base5->LegacyFontSize;
		FTypefaceEntry& D5 = F5->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
		D5.Name = TEXT("Regular");
		D5.Font = FFontData(L5, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		FTypefaceEntry& Fe5 = F5->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
		Fe5.Name = TEXT("Regular");
		Fe5.Font = FFontData(J5, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		GJpBold = F5;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 字の種類 5（日本語の太字）= 欧字 ChakraPetch-Italic-Bold + 日本語 BIZUDPGothic-Bold"));
		return F5;
	}
	if (Face == 4) { return HudFontOfSet(8, 2); }   // 🔴 HUD4c 3（Ric 2026-12-16・docs/94 §2.22）: 字の種類 4 = 題字 = Chakra Petch Bold Italic（組 8 の数字の字 = ChakraPetch-Italic-Bold.ttf・SIL OFL）。Tomorrow は使わない（資産は消さない）
	Set = FMath::Clamp(Set, 0, 8);
	Face = FMath::Clamp(Face, 0, 3);
	// 🔴 Ric 2026-11-25（docs/78 §5z）: 組 7 = 字の種類 0〜2 は E（IBM Plex Sans Condensed + IBM Plex Sans JP）/ 3（大きな数字）は D の数字（Kanit 斜めの Bold）
	if (Set == 7) { return Face == 3 ? HudFontOfSet(4, 2) : HudFontOfSet(5, Face); }
	if (Face == 3) { Face = 2; }   // ほかの組の大きな数字 = その組の数字の字
	if (Set == 0) { return Face == 1 ? HudFontLightBase() : HudFontBase(); }
	static UFont* GSet[9][3] = {};
	static bool bTried[9][3] = {};
	if (GSet[Set][Face]) { return GSet[Set][Face]; }
	UFont* Fallback = Face == 1 ? HudFontLightBase() : HudFontBase();
	if (bTried[Set][Face]) { return Fallback; }
	bTried[Set][Face] = true;
	UFont* Base = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (!Base) { return Fallback; }
	// [組][字の種類] = 欧字 / 日本語（数字の字は欧字だけ = 数字は必ず欧字の書体で描く）
	static const TCHAR* Lat[9][3] = { {}, { TEXT("Tomorrow-SemiBoldItalic.ttf"), TEXT("Tomorrow-Light.ttf"), TEXT("Tomorrow-BoldItalic.ttf") },
	                                  { TEXT("ChakraPetch-SemiBoldItalic.ttf"), TEXT("ChakraPetch-Light.ttf"), TEXT("ChakraPetch-BoldItalic.ttf") },
	                                  { TEXT("BarlowSemiCondensed-SemiBoldItalic.ttf"), TEXT("BarlowSemiCondensed-Light.ttf"), TEXT("BarlowSemiCondensed-BoldItalic.ttf") },
	                                  { TEXT("Kanit-SemiBoldItalic.ttf"), TEXT("Kanit-Light.ttf"), TEXT("Kanit-BoldItalic.ttf") },
	                                  { TEXT("IBMPlexSansCondensed-SemiBoldItalic.ttf"), TEXT("IBMPlexSansCondensed-Light.ttf"), TEXT("IBMPlexSansCondensed-BoldItalic.ttf") },
	                                  { TEXT("TitilliumWeb-SemiBoldItalic.ttf"), TEXT("TitilliumWeb-Light.ttf"), TEXT("TitilliumWeb-BoldItalic.ttf") }, {},
	                                  // 🔴 tune6 段 4（Ric 2026-12-11）: 組 8 = HUD3 = Chakra Petch 斜体（Ric の 4 本のうち 2 本・許諾 = SIL OFL 1.1 = docs/97）
	                                  { TEXT("ChakraPetch-Italic-SemiBold.ttf"), TEXT("ChakraPetch-Italic-SemiBold.ttf"), TEXT("ChakraPetch-Italic-Bold.ttf") } };
	static const TCHAR* Jp[9][2] = { {}, { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, { TEXT("ZenKakuGothicNew-Medium.ttf"), TEXT("ZenKakuGothicNew-Light.ttf") },
	                                 { TEXT("BIZUDPGothic-Regular.ttf"), TEXT("BIZUDPGothic-Regular.ttf") },
	                                 { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, { TEXT("IBMPlexSansJP-Medium.ttf"), TEXT("IBMPlexSansJP-Light.ttf") },
	                                 { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, {}, { TEXT("IBMPlexSansJP-Medium.ttf"), TEXT("IBMPlexSansJP-Light.ttf") } };
	const FString Dir = FPaths::ProjectContentDir() / TEXT("XGearFonts") / TEXT("cand");
	const FString L = Dir / Lat[Set][Face];
	const FString J = Dir / Jp[Set][Face == 1 ? 1 : 0];
	if (!IFileManager::Get().FileExists(*L) || !IFileManager::Get().FileExists(*J))
	{
		XGearCCProbe::Miss(TEXT("font"), FString::Printf(TEXT("%s / %s"), *L, *J));
		UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 書体の組 %d の字 %d が無い（%s / %s）= 前の書体で描く（assets/fonts/cand を置いて xgear_ready.py）"), Set, Face, *L, *J);
		return Fallback;
	}
	UFont* F = NewObject<UFont>(GetTransientPackage(), *FString::Printf(TEXT("XGearCCHudFontSet%d_%d"), Set, Face));
	F->AddToRoot();
	F->FontCacheType = EFontCacheType::Runtime;
	F->LegacyFontSize = Base->LegacyFontSize;
	FTypefaceEntry& D = F->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
	D.Name = TEXT("Regular");
	D.Font = FFontData(L, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	FTypefaceEntry& Fb = F->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
	Fb.Name = TEXT("Regular");
	Fb.Font = FFontData(J, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	GSet[Set][Face] = F;
	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 書体の組 %d・字 %d（0 字 / 1 名札 / 2 数字）= 欧字 %s + 日本語 %s"), Set, Face, Lat[Set][Face], *FPaths::GetCleanFilename(J));
	return F;
}
// 🔴 β P2（§5u-2）: 見え 4 のときは、画面に直に描く字（導線の画面・得点表）も書体の組で描く = 前の書体（Noto Sans JP + Roboto）を画面から外す
UFont* HudFont()
{
	if (GXGearCCHudFont != 0 && HudLook() >= 4 && HudFontSet() > 0) { return HudFontOfSet(HudFontSet(), 0); }
	return HudFontBase();
}
UFont* HudFontLight()
{
	if (GXGearCCHudFont != 0 && HudLook() >= 4 && HudFontSet() > 0) { return HudFontOfSet(HudFontSet(), 1); }
	return HudFontLightBase();
}
}   // namespace XGearCCCfg

// 🔴 段 7（docs/90 K3・監査 段 7 a L-2）: 主射撃のダメージの役ごとの倍率。表 = XGearCCTuning.h の BalanceDamageK
static int32 GXGearCCBalance = 0;
static FAutoConsoleVariableRef CVarXGearCCBalance(TEXT("xgear.CCBalance"), GXGearCCBalance,
	TEXT("CC 数の調整（段 7）: 1 = 主射撃のダメージの役ごとの倍率（XGearCCTuning.h の BalanceDamageK = アサルト 0.90・サポート 1.15・ジャマー 1.25・機体・爆風・壁・天蓋・ドローン全部）/ 0 = 倍率なし（段 5 の数）"));
namespace XGearCCCfg
{
int32 Balance() { return GXGearCCBalance; }
float BalDmgK(int32 Role)
{
	return (GXGearCCBalance != 0) ? XGearCC::BalanceDamageK[FMath::Clamp(Role, 0, XGearCC::RoleCount() - 1)] : 1.f;
}
}   // namespace XGearCCCfg

// 段 8（Ric 2026-11-22）の候補の口: オペレーターの終盤の上乗せ（主射撃 +40%・サテライトレイの 2 発目）。既定 1 = 前と同じ規則
static int32 GXGearCCOperatorEndgame = 1;
static FAutoConsoleVariableRef CVarXGearCCOperatorEndgame(TEXT("xgear.CCOperatorEndgame"), GXGearCCOperatorEndgame,
	TEXT("CC 候補（役の偏りの件）: 1 = 既定 = オペレーターの終盤の上乗せあり（主射撃 x1.4・サテライトレイの 2 発目）/ 0 = 上乗せなし（測るだけ）"));
namespace XGearCCCfg
{
int32 OperatorEndgame() { return GXGearCCOperatorEndgame; }
}

// 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ・ジャマーの強化・進む壁。🔴 サーバーの規則が読む（手元の見えは GameState::Rule5t = 配られた値）
static int32 GXGearCC5t = 175;   // 🔴 docs/78 §5z-4 ③（Ric 2026-11-28）: 15 → 47 = ビット 32 を既定で入れる / 🔴 docs/78 §5z-67（Ric 2026-12-21 13:22 = 確認部屋 ② 合格）: 47 → 175 = ビット 128（壁の新しい形）を既定で入れる
static FAutoConsoleVariableRef CVarXGearCC5t(TEXT("xgear.CC5t"), GXGearCC5t,
	TEXT("CC docs/78 §5t: ビット 1 = 右クリックのアビリティ（アサルト スコープ・ディフェンダー バリア・サポート マジックディメンション・ジャマー 透明）/ 2 = ジャマーの強化（分身も撃つ・ミラージュ = 本体の分身 6 体 + 加速して透明）/ 4 = ディフェンダーの Q = 進む壁 / 8 = bot が新しい技を使う / 16 = 進む壁が自陣の拠点の区画の中の機体も押す（既定 切 = 拠点は守られる・監査 β §5t 判-3 の CC の推し）。32 = 姿を消したジャマーが E（ジャミングパルス）を使うと右クリックの透明が解ける（docs/78 §5z-4 ③・ミラージュの透明は解けない・bot は逃げの透明の間 E を控える）/ 64 = ディフェンダーの壁の押し出し・「押せない」・節を落とす決めを前の形（左右対称の半幅）に戻す（既定 切・RI1 段 1d の直しの前 = 同じ種の試合が z3_det_* と同じ）/ 128 = ディフェンダーの壁の新しい形（頂が波打つ・端ほど低い・いちばん低い端 2.10 m・当たりも見えと同じ形。既定 入 = Ric 2026-12-21 13:22 合格・docs/78 §5z-67）。既定 175・47 = 段 2 の 1-a の前 = 今までの形（同じ種の試合が z4_det_* と同じ）・15 = §5z-4 ③ の前（同じ種の試合が z_det_g と同じ）・0 = b272 の振る舞い（z_det_h と同じ）"));
// 🔴 docs/78 §5z-15・§5z-16（Ric 2026-12-07）: 機体とスキルの調整の口（サーバー）。0 = 今の仕様（同じ種の試合が前の基準と文字まで同じ）
//    1 ディフェンダーの重散弾 / 2 アサルトの威力 / 4 低空飛行と着地 / 8 衛星攻撃 / 16 ジャマーの分身 / 32 サポートの付け替えと加速パネル / 64 bot が使う
static int32 GXGearCCTune = 255;   /* 🔴 docs/78 §5z-17: 128 = 実走の判定の直し（加速パネル v2・衛星攻撃 v2・巡回する分身）。127 = 段 1 の形 */   // 🔴 段 1a: 1 重散弾 + 2 アサルトの威力 / 段 1b: 32 サポートの付け替えと加速パネル / 段 1c: 8 衛星攻撃 / 段 1d: 16 ジャマーの分身 / 段 1e: 4 低空飛行と着地 / 64 bot が使う（段 1 の閉じ = 全部入）
static FAutoConsoleVariableRef CVarXGearCCTune(TEXT("xgear.CCTune"), GXGearCCTune,
	TEXT("CC docs/78 §5z-15: 機体とスキルの調整（サーバー・ビットの和）。1 = ディフェンダーの主射撃を重散弾に / 2 = アサルトの主射撃の威力 35 → 32 / 4 = オペレーターの低空飛行と着地の直し / 8 = オペレーターの奥の手 = 衛星攻撃 / 16 = ジャマーの分身（真似る・自律で撃つ）と奥の手の間の主射撃の止め / 32 = サポートの鍵の付け替えと加速パネル / 64 = bot が新しい仕組みを使う。0 = 前の仕様"));
// 🔴 docs/78 §5z-17: 実走の判定の直しの中の切り分け（サーバーだけ・xgear.CCTune のビット 128 が入の時だけ効く）。1 = 衛星攻撃 v2 / 2 = 巡回する分身
static int32 GXGearCCTuneB = 15;   /* 🔴 tune2: 4 = ジャマーの分身の撃つ量 + 0.15（3 = tune1 の最後の形）/ tune3: 8 = 分身の再使用 16 → 12 秒（7 = tune2 の最後の形）*/
static FAutoConsoleVariableRef CVarXGearCCTuneB(TEXT("xgear.CCTuneB"), GXGearCCTuneB,
	TEXT("CC docs/78 §5z-17: 実走の判定の直しの切り分け（サーバー・ビットの和・xgear.CCTune の 128 が入の時だけ）。1 = 衛星攻撃 v2（予告 2 秒・散らす）/ 2 = 巡回する分身 / 4 = ジャマーの分身の撃つ量 + 0.15（tune2）/ 8 = ジャマーの分身の再使用 16 → 12 秒（tune3）。既定 15"), ECVF_Cheat);
// 🔴 RI1 段 2（DESIGN_ri1.md §14.1・docs/100 §12.1〜§12.2）: 技 3 つの新しい規則の口（サーバー・ビットの和・既定 63〔段 5b D〕・0 = 今の技 = 同じ種の試合が基準 z5 と文字まで同じ）
static int32 GXGearCCRi = 63;   // 🔴 RI1 段 5b D（Rb 2026-12-27）: 既定 = 63 = 全部 入（前 = 0）。xgear.CCRi 0 = 前の形 = 同じ種の試合が基準 z5 と文字まで同じ
static FAutoConsoleVariableRef CVarXGearCCRi(TEXT("xgear.CCRi"), GXGearCCRi,
	TEXT("CC RI1 段 2（サーバー・ビットの和・試合の前に入れる）: 1 = アサルトの E = オーバードライブ（4 秒 連射 × 1.5・過熱 1.5 秒・再使用 14 秒）/ 2 = サポートの Q = 回復の弾（押してロック・離して撃つ・壁越し・250・再使用 12 秒）/ 4 = ディフェンダーの F = スローフィールド（場の床の上に居る間・突き出し 150 を 1 回 / 毎秒 40 / 速さ × 0.60 / 出て 2 秒・場 8 秒 = docs/100 §12.3）/ 8 = エナジーシールド / 16 = 財布・購入・ポーチ（ストア）/ 32 = ロール専用アイテム 5 つと枠ごとの並び。既定 63 = 全部 入（RI1 段 5b D・Rb 2026-12-27）。0 = 前の形 = 前の技（アーマーブレイク・加速パネル・アンカーフィールド）・シールドとストアなし。出撃の前の秒読みの間から手元へ配る（段 5c A）"));
// 🔴 VFX の本作成 1 回目の追記（Rb 2026-12-28 23:27）: 品の加速パネル（V で置く）は、置いた後は敵も味方も踏んで加速できる = 同じ強さ・同じ長さ・同じ向き。
//    1 = 全員（既定）/ 0 = 前の規則（置いたチームだけ）。読むのはサーバーの規則が置く時だけ = 区画の FoePct（全員に配る在る欄）へ書く。手元・運動・bot は配られた FoePct を読む（この口を読まない = 形 A で食い違わない）。
//    前の形（xgear.CCRi 0 = サポートの Q のパネル）は、この口に関係なく前の規則のまま。見えの口 xgear.CCFxR1 とは別
#if XGEAR_WITH_PROBE
static int32 GXGearCCPanelAll = 1;
static FAutoConsoleVariableRef CVarXGearCCPanelAll(TEXT("xgear.CCPanelAll"), GXGearCCPanelAll,
	TEXT("CC 規則（サーバー・置く時に読む・Rb 2026-12-28 23:27）: 品の加速パネルは、置いた後は敵も味方も踏んで加速できる。1 = 全員（既定）/ 0 = 前の規則 = 置いたチームだけ。xgear.CCRi 0 の前の形（サポートの Q のパネル）には効かない"), ECVF_Cheat);
#else
static const int32 GXGearCCPanelAll = 1;
#endif
static FString GXGearCC5tP;
static FAutoConsoleVariableRef CVarXGearCC5tP(TEXT("xgear.CC5tP"), GXGearCC5tP,
	TEXT("CC docs/78 §5t の数の上書き（サーバー）: \"名前=値;名前=値\"（区切り = ; か , か空白）。名前 = XGearCCTuning.h の XGearCC::Alt の定数の名前（例 CloneShotK=0.5,BarrierDamageK=0.3）。空 = 表の値"), ECVF_Cheat);
namespace XGearCCCfg
{
static FString GAltPSrc;
static TMap<FString, float> GAltP;
int32 Skill5t() { return GXGearCC5t; }
int32 Tune() { return GXGearCCTune; }
int32 TuneB() { return GXGearCCTuneB; }
int32 Ri() { return GXGearCCRi & 63; }   /* 🔴 RI1 段 5a: 32 = ロール専用アイテム（16 が入の時だけ意味を持つ）*/   // 🔴 RI1 段 4: 16 = 財布・購入・ポーチ   // 🔴 RI1 段 3: 8 = エナジーシールド（技の口は下 3 ビット = 読む側が & 7 で分ける）
int32 PanelAll() { return GXGearCCPanelAll; }   // 🔴 Rb 2026-12-28 23:27
// 🔴 tune4（docs/78 §5z-24）: 撃破のアナウンスのチーム共有。数はサーバーの規則が持つ = 秒の口は音のファイルからここへ移した（サーバーも読む）
static int32 GXGearCCVoKillTeam = 1;
static FAutoConsoleVariableRef CVarXGearCCVoKillTeam(TEXT("xgear.CCVoKillTeam"), GXGearCCVoKillTeam, TEXT("CC docs/78 §5z-24: 1 = 撃破のアナウンスをチームで共有（数はチームで 1 つ・味方の全員に型を鳴らす）= 既定 / 0 = 前（撃破した本人だけ・本人の数）。サーバーが読む（手元は、サーバーが味方だけに配る器に載せる印に従う = 形 A ではサーバーに入れる）。試合の前に入れる（試合中に替えると、替えた後の、チームごとの最初の撃破 1 つが鳴らない・二重に鳴る事がある）"));
static int32 GXGearCCRoleMisfire = 1;
static FAutoConsoleVariableRef CVarXGearCCRoleMisfire(TEXT("xgear.CCRoleMisfire"), GXGearCCRoleMisfire, TEXT("CC docs/78 §5z-26: 1 = 敵がジャマーの分身を撃って割った時、撃った本人だけに知らせる（サーバーは持ち主だけの器に数を書く・手元は音を鳴らす・既定）/ 0 = 知らせない = 前"));
static float GXGearCCRoleMisfireCd = 1.5f;
static FAutoConsoleVariableRef CVarXGearCCRoleMisfireCd(TEXT("xgear.CCRoleMisfireCd"), GXGearCCRoleMisfireCd, TEXT("CC docs/78 §5z-26: 分身を割った知らせを同じ本人へ出す間隔 秒（既定 1.5 = ミラージュの 4 体を続けて割っても 1 回）"));
static int32 GXGearCCRoleDroneWarn = 1;
static FAutoConsoleVariableRef CVarXGearCCRoleDroneWarn(TEXT("xgear.CCRoleDroneWarn"), GXGearCCRoleDroneWarn, TEXT("CC docs/78 §5z-26: 1 = ドローンに狙われて近い本人へ知らせる（持ち主だけの SeenBits 4・既定）/ 0 = 前"));
static float GXGearCCDroneWarnM = 25.f;
static FAutoConsoleVariableRef CVarXGearCCDroneWarnM(TEXT("xgear.CCDroneWarnM"), GXGearCCDroneWarnM, TEXT("CC docs/78 §5z-26: ドローンが近いと数える距離 m（既定 25）"));
static float GXGearCCVoKillChainSec = 10.f;
static FAutoConsoleVariableRef CVarXGearCCVoKillChainSec(TEXT("xgear.CCVoKillChainSec"), GXGearCCVoKillChainSec, TEXT("CC docs/78 §5z-22・§5z-24: 前の撃破（チームの共有 = チームの最後の撃破）からこの秒の内に次を倒したら +1（既定 10）。過ぎたら 1 へ戻る"));
int32 VoKillTeam() { return GXGearCCVoKillTeam; }
float KillChainSec() { return FMath::Max(0.f, GXGearCCVoKillChainSec); }
int32 RoleMisfire() { return GXGearCCRoleMisfire; }
float RoleMisfireCd() { return FMath::Max(0.f, GXGearCCRoleMisfireCd); }
int32 RoleDroneWarn() { return GXGearCCRoleDroneWarn; }
float DroneWarnM() { return FMath::Max(0.f, GXGearCCDroneWarnM); }
// 🔴 tune3: 分身（E）の再使用の秒。ビットが切 = 前の定数そのまま（同じ種の一致を崩さない）。数の上書き = xgear.CC5tP CloneCdSec=
float CloneCdSecOf(int32 TuneBits)
{
	if ((TuneBits & 128) != 0 && (GXGearCCTuneB & 8) != 0) { return AltP(TEXT("CloneCdSec"), XGearCC::Tune::CloneCdSecShort); }
	return XGearCC::Skill::CloneCdSec;
}
// 🔴 tune2: 分身の弾の倍率（本物 × これ）。ビットが切 = 前の式と同じ値（+ 0 = 同じ種の一致を崩さない）。数の上書き = xgear.CC5tP CloneShotK= / CloneUltShotK=
float CloneShotKOf(int32 TuneBits, bool bUlt)
{
	const float Up = ((TuneBits & 128) != 0 && (GXGearCCTuneB & 4) != 0) ? XGearCC::Tune::CloneShotUp : 0.f;
	if (Up <= 0.f) { return bUlt ? AltP(TEXT("CloneUltShotK"), XGearCC::Tune::CloneUltShotK) : AltP(TEXT("CloneShotK"), XGearCC::Alt::CloneShotK); }
	return bUlt ? AltP(TEXT("CloneUltShotK"), XGearCC::Tune::CloneUltShotK + Up) : AltP(TEXT("CloneShotK"), XGearCC::Alt::CloneShotK + Up);
}
float AltP(const TCHAR* Key, float Def)
{
	if (GAltPSrc != GXGearCC5tP)
	{
		GAltPSrc = GXGearCC5tP;
		GAltP.Reset();
		TArray<FString> Parts;
		static const TCHAR* Delims[] = { TEXT(","), TEXT(";"), TEXT(" ") };   // 🔴 束の道具の --exec は「,」で命令を分ける = 値の中は「;」で区切る（on2 で「;」が読めず何も効かなかった）
		GXGearCC5tP.ParseIntoArray(Parts, Delims, 3, true);
		for (FString Pt : Parts)
		{
			Pt.TrimStartAndEndInline();
			FString K, V;
			if (Pt.Split(TEXT("="), &K, &V)) { K.TrimStartAndEndInline(); V.TrimStartAndEndInline(); if (!K.IsEmpty() && V.IsNumeric()) { GAltP.Add(K, FCString::Atof(*V)); } }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-5T] 数の上書き xgear.CC5tP = \"%s\" → %d 個"), *GXGearCC5tP, GAltP.Num());
	}
	if (const float* V = GAltP.Find(Key)) { return *V; }
	return Def;
}
// 🔴 docs/78 §5z-15: 全員に配られた調整のビット（手元の見えが読む）
int32 TuneOf(const UWorld* W) { const AXGearCCGameState* G = AXGearCCGameState::Get(W); return G ? int32(G->TuneBits()) : 0; }
int32 RiOf(const UWorld* W) { const AXGearCCGameState* G = AXGearCCGameState::Get(W); return G ? int32(G->RuleRi) : 0; }   // 🔴 RI1 段 2: 全員に配られた技の規則のビット（手元の見え・HUD・機体の設定・bot の目が読む）
// 🔴 docs/78 §5z-15・§5z-16: 役とビットから武器の行。調整の行は xgear.CC5tP で上書きできる（Ric「数は口で替えられるようにする」）
const XGearCC::FWeapon& WeaponOf(int32 Role, int32 TuneBits)
{
	using namespace XGearCC;
	const int32 R = FMath::Clamp(Role, 0, RoleCount() - 1);
	const bool bSg = (R == 1 && (TuneBits & 1) != 0), bAs = (R == 0 && (TuneBits & 2) != 0);
	if (!bSg && !bAs) { return Weapons[R]; }
	static FWeapon Sg, As;
	static FString Src;
	static bool bInit = false;
	if (!bInit || Src != GXGearCC5tP)
	{
		bInit = true;
		Src = GXGearCC5tP;
		Sg = Tune::Shotgun;
		Sg.Damage = AltP(TEXT("SgDamage"), Sg.Damage);
		Sg.Interval = FMath::Max(AltP(TEXT("SgInterval"), Sg.Interval), 0.05f);
		Sg.SpreadDeg = AltP(TEXT("SgSpreadDeg"), Sg.SpreadDeg);
		Sg.SpeedMps = FMath::Max(AltP(TEXT("SgSpeedMps"), Sg.SpeedMps), 10.f);
		Sg.RangeM = FMath::Max(AltP(TEXT("SgRangeM"), Sg.RangeM), 5.f);
		Sg.FalloffFromM = AltP(TEXT("SgFalloffFromM"), Sg.FalloffFromM);
		Sg.FalloffK = AltP(TEXT("SgFalloffK"), Sg.FalloffK);
		As = Weapons[0];
		As.Damage = AltP(TEXT("AsDamage"), Tune::AssaultDamage);
	}
	return bSg ? Sg : As;
}
FString AltPLine()
{
	AltP(TEXT(""), 0.f);   // 読み直し
	FString S;
	for (const TPair<FString, float>& Kv : GAltP) { S += FString::Printf(TEXT("%s%s=%.3f"), S.IsEmpty() ? TEXT("") : TEXT(","), *Kv.Key, Kv.Value); }
	return S.IsEmpty() ? FString(TEXT("—")) : S;
}
}

// docs/93 P1（VFX・Ric 2026-11-22）: 効果のビット。0 = P1 の前の見え
static int32 GXGearCCFxP1 = 7;   // p207: 既定 3（倒れる絵・弾の筋）→ p225: 既定 7（+ 機体の色分け = ビット 4）。戻す = 3（色分けだけ外す）/ 0（P1 の前）
static FAutoConsoleVariableRef CVarXGearCCFxP1(TEXT("xgear.CCFxP1"), GXGearCCFxP1,
	TEXT("CC docs/93 P1: 効果のビット 1 = 倒れる絵（写し・Kill2・床の残骸）/ 2 = 弾の筋・当たり・砲口・当たった機体の白い光。4 = 機体の色分け（色の殻）。既定 7 / 3 = 色分けなし / 0 = P1 の前の見え（xgear.CCFxLook 2 のときだけ効く・ビット 8 = スキルごとの効果はまだ無い・16 = 素材つきの版〔爆発のコマ送りの絵・弾の尾の絵・機体の部品の残骸〕= 既定は切）"));
namespace XGearCCCfg
{
// 🔴 p250（docs/59 C-352 の直し）・p250c（置き場 = 設定の表）: サーバーの、離れた持ち主の機体の入力の列が空で貸しが上限のとき、遅い時計の許し（1 秒に 1 つ・貯め 2）が在れば 1 刻み待つ
static int32 GXGearCCNetWaitAllow = 1;
static FAutoConsoleVariableRef CVarXGearCCNetWaitAllow(TEXT("xgear.CCNetWaitAllow"), GXGearCCNetWaitAllow,
	TEXT("CC net (C-352): when the input queue is empty and the wait debt is at its cap, wait one step if a slow-clock allowance is left (1 = default / 0 = previous = guess)"), ECVF_Cheat);
bool NetWaitAllow() { return GXGearCCNetWaitAllow != 0; }
// 🔴 tune2（docs/78 §5z-19）: 最初の入力が届くまで、サーバーは離れた持ち主の機体の番号を進めない（1 = 既定 / 0 = 前 = 当て推量で 30 進める）
static int32 GXGearCCNetFirstHold = 1;
static FAutoConsoleVariableRef CVarXGearCCNetFirstHold(TEXT("xgear.CCNetFirstHold"), GXGearCCNetFirstHold,
	TEXT("CC net (tune2): before the first input of a remote owner arrives, step with no input and keep the sequence at 0 (1 = default / 0 = previous = guess 30 ahead)"), ECVF_Cheat);
bool NetFirstHold() { return GXGearCCNetFirstHold != 0; }
// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34・案 B）: 走行の型。−1 = 自動 = 1（新しい走行 = Ric の起動）。ただし道具のラン（-XGearNoSavedSettings か -XGearSettingsFile=）は 0
//    = 今のゲートと基準を前の走行のまま回す（チームの色の決め方 XGearCCColorNoRoll と同じ見分け方）/ 0 = 前の走行 / 1 = 新しい走行。
//    サーバーだけが読む = 規則の Begin（試合ごと）・規則の無い世界は世界の時刻 1 秒（-ExecCmds は最初のフレームの後に当たる = 0 秒では道具の指定を取りこぼす）
static int32 GXGearCCMoveKind = -1;
static FAutoConsoleVariableRef CVarXGearCCMoveKind(TEXT("xgear.CCMoveKind"), GXGearCCMoveKind,
	TEXT("CC tune9 走行の型（サーバーが試合の始めに読んで全員に配る）: −1 = 自動（既定）= 1 = 新しい走行〔Space = 止まった所から 2.0 秒で各ロールの最高速・保つ・Space なしでも跳ね返る〕。道具のラン〔-XGearNoSavedSettings / -XGearSettingsFile=〕は 0 / 0 = 前の走行 / 1 = 新しい走行。替えたらマップを開き直す（規則は世界に 1 つ = 試合の始めに 1 回だけ決める）"));
int32 MoveKindWant(const TCHAR*& OutWhy)
{
	if (GXGearCCMoveKind == 0 || GXGearCCMoveKind == 1) { OutWhy = (GXGearCCMoveKind == 1) ? TEXT("口 xgear.CCMoveKind 1") : TEXT("口 xgear.CCMoveKind 0"); return GXGearCCMoveKind; }
#if XGEAR_WITH_PROBE
	FString P;
	const bool bTool = FParse::Param(FCommandLine::Get(), TEXT("XGearNoSavedSettings")) || FParse::Value(FCommandLine::Get(), TEXT("XGearSettingsFile="), P);
#else
	const bool bTool = false;   // 🔴 DIST1 [配る版で外した起動の引数] 道具のランの印（配る版 = いつも製品の枝）
#endif
	OutWhy = bTool ? TEXT("自動 = 道具のラン = 前の走行（型 0）") : TEXT("自動 = 新しい走行（型 1・既定）");
	return bTool ? 0 : 1;
}
// 🔴 tune2（docs/78 §5z-19）: クライアントの自機の予測を始める前に、続けてこの数のフレームが 50 ms 以内であること（既定 20・0 = 前 = 待たない・上限 5 秒）
static int32 GXGearCCNetWarmFrames = 20;
static FAutoConsoleVariableRef CVarXGearCCNetWarmFrames(TEXT("xgear.CCNetWarmFrames"), GXGearCCNetWarmFrames,
	TEXT("CC net (tune2): the owning client starts predicting only after this many consecutive frames <= 50 ms (default 20 / 0 = previous = no wait; capped at 5 s)"));
int32 NetWarmFrames() { return GXGearCCNetWarmFrames; }
// 🔴 tune2（docs/78 §5z-19）: 置けない所で Q を押した時の HUD の小さな反応（0 = 無し / 1 = 置けない Q だけ = 既定 / 2 = 「使えない」の音が鳴る時は全部）
static int32 GXGearCCRiLook = 31;
static FAutoConsoleVariableRef CVarXGearCCRiLook(TEXT("xgear.CCRiLook"), GXGearCCRiLook, TEXT("CC RI1 段 2: 技 3 つの新しい見えのビット（1 霜 / 2 ロックの印 / 4 オーバードライブの金の縁と秒 / 8 過熱の輪 / 16 オーバードライブの金のオーラ）。既定 31 = 全部。15 = 段 2 の見え。0 = 描かない（規則・網・判定は変わらない = 重さと画素の A-B-A の口）"));
int32 RiLook() { return GXGearCCRiLook; }
static int32 GXGearCCHudDenyFx = 1;
static FAutoConsoleVariableRef CVarXGearCCHudDenyFx(TEXT("xgear.CCHudDenyFx"), GXGearCCHudDenyFx, TEXT("CC HUD（tune2）: 押せなかった時のスキルの枠の小さな揺れ 160 ms。0 = 無し（音も鳴らさない = 前）/ 1 = 置けない所の Q だけ（既定）/ 2 = 「使えない」の音が鳴る時は全部"));
int32 HudDenyFx() { return GXGearCCHudDenyFx; }
#if !UE_BUILD_SHIPPING
static float GXGearCCHudDenyHold = -1.f;
static FAutoConsoleVariableRef CVarXGearCCHudDenyHold(TEXT("xgear.CCHudDenyHold"), GXGearCCHudDenyHold, TEXT("CC 確かめ（tune2）: Q の枠の「押せなかった」揺れを、この進み（0〜1）の姿で止めて描く（-1 = 切 = 既定）。画素の差を撮る用"));
float HudDenyHold() { return GXGearCCHudDenyHold; }
#else
float HudDenyHold() { return -1.f; }
#endif
#if !UE_BUILD_SHIPPING
static int32 GXGearCCRigPanelReject = 0;
static FAutoConsoleVariableRef CVarXGearCCRigPanelReject(TEXT("xgear.CCRigPanelReject"), GXGearCCRigPanelReject, TEXT("CC test rig (tune2): 1 = the rules reject every speed-pad placement (witness for the server-side reject cue) / 2 = also kill that pawn in the same tick (witness for the dropped check)"), ECVF_Cheat);
bool RigPanelReject() { return GXGearCCRigPanelReject != 0; }
bool RigPanelRejectKill() { return GXGearCCRigPanelReject == 2; }
static int32 GXGearCCRigPanelNoUndo = 0;
static FAutoConsoleVariableRef CVarXGearCCRigPanelNoUndo(TEXT("xgear.CCRigPanelNoUndo"), GXGearCCRigPanelNoUndo, TEXT("CC test rig (tune3): 1 = a rejected speed-pad press does NOT restore the speed (negative control for rule test 37 steps 6-8). Not in shipping builds."), ECVF_Cheat);
bool RigPanelNoUndo() { return GXGearCCRigPanelNoUndo != 0; }
static float GXGearCCRigKill2 = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigKill2(TEXT("xgear.CCRigKill2"), GXGearCCRigKill2, TEXT("CC test rig (tune4): from match second N: the human pawn kills the 2 nearest enemies in the same tick (calls the rules' Kill directly + sends the hit notice like the main gun), +1.5 s 1 more, +3 s an enemy kills the human, +4 s an ally bot kills 1, +9.5 s human then ally bot kill 1 each in the same tick. Not in shipping builds."), ECVF_Cheat);
float RigKill2Sec() { return GXGearCCRigKill2; }
static float GXGearCCRigKill2Lag = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigKill2Lag(TEXT("xgear.CCRigKill2Lag"), GXGearCCRigKill2Lag, TEXT("CC test rig (tune4, with xgear.CCRigKill2): in rig step 1, +N = send the kill notice N seconds AFTER the kill (team call arrives first) / -N = send the kill notice first and do the kill N seconds later. Not in shipping builds."), ECVF_Cheat);
float RigKill2LagSec() { return GXGearCCRigKill2Lag; }
static float GXGearCCRigDroneHuman = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigDroneHuman(TEXT("xgear.CCRigDroneHuman"), GXGearCCRigDroneHuman, TEXT("CC test rig (tune4 role sfx, net audit g N-13): from match second N, every 15 s an enemy operator bot sends a homing drone at the human pawn (target's owner-only SeenBits 4 then 2). 0 = off (default)"), ECVF_Cheat);
float RigDroneHumanSec() { return GXGearCCRigDroneHuman; }
static float GXGearCCRigPlaceHatch = 0.f;
static FAutoConsoleVariableRef CVarXGearCCRigPlaceHatch(TEXT("xgear.CCRigPlaceHatch"), GXGearCCRigPlaceHatch, TEXT("CC test rig (tune2): every N match seconds (+0.30 s) place player-controlled pawns on drop hatch 0 (0 = off)"), ECVF_Cheat);
float RigPlaceHatchSec() { return GXGearCCRigPlaceHatch; }
#else
bool RigPanelReject() { return false; }
bool RigPanelRejectKill() { return false; }
bool RigPanelNoUndo() { return false; }
float RigKill2Sec() { return 0.f; }
float RigKill2LagSec() { return 0.f; }
float RigDroneHumanSec() { return 0.f; }
float RigPlaceHatchSec() { return 0.f; }
#endif
#if !UE_BUILD_SHIPPING
// 試しの口（tune2・引き戻しの候補を切る）: サーバーが速さの倍率（遅い区画・自己修復の加速・奥の手の加速）を機体に配らない
static int32 GXGearCCRigSpeedK1 = 0;
static FAutoConsoleVariableRef CVarXGearCCRigSpeedK1(TEXT("xgear.CCRigSpeedK1"), GXGearCCRigSpeedK1, TEXT("CC test rig (tune2): 1 = server never hands out a speed multiplier (cuts the speed-switch corrections)"), ECVF_Cheat);
bool RigSpeedK1() { return GXGearCCRigSpeedK1 != 0; }
#else
bool RigSpeedK1() { return false; }
#endif
static int32 GXGearCCFxShard = 1;
static FAutoConsoleVariableRef CVarXGearCCFxShard(TEXT("xgear.CCFxShard"), GXGearCCFxShard,
	TEXT("CC p251（Ric 2026-11-23「破片は薄くして透明感」）: 破片の形。1 = 既定 = 薄い半透明の剥片（SM_CC_VfxShard2 + ShardGlass）/ 0 = 前 = 六角柱の不透明の破片"));
int32 FxShard() { return GXGearCCFxShard; }
int32 FxP1() { return GXGearCCFxP1; }
}
