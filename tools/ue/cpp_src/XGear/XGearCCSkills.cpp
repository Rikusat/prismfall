// XGearCCSkills — スキル（完成フェーズ 段 4・docs/89 §4）。UXGearCCRules のスキルの部分 = 🔴 サーバーだけ。
//   発動 = 入力のビット（番号つきの入力の列に乗って届く）。可否の確かめ（EN・奥の手・封印・麻痺・撃破・射程・見通し）は全部ここ。
//   効果 = HP は規則の口（ApplyDamage / 回復）・運動に効く物は運動の状態の欄（SpeedK・bStun・bNoBoost）・見えに要る物は機体の複製の欄（StatusBits・BeamAlly・BeamFoe）と
//   試合の状態の区画（AXGearCCGameState::Fields）。持ち主だけの計器（EN・奥の手）は NetSkill。
//   波 1 = サポート（Q リペアビーム ★・E スタンビーム ★・F リカバリーフィールド・特性 自己修復）+ EN と奥の手のたまり。
#include "XGearCCRules.h"
#include "XGearCCGameState.h"
#include "XGearCCMovement.h"
#include "XGearCCPawn.h"
#include "XGearCCTuning.h"
#include "XGearCCCfg.h"
#include "XGearCCWall.h"
#include "XGearCCTeamState.h"
#include "XGearCCDrone.h"
#include "HAL/IConsoleManager.h"
// 🔴 β P2（docs/94 U45・監査 β P2）: 自分が見られている（NetSkill.SeenBits）を配るか。0 = 配らない（前の作りへ戻す口 = 見えを 2 に戻してもビットは届くため）
// 🔴 Ric 2026-11-24（§5t の判定 ④）: 既定 = 2 =「追尾ドローンが張り付いた時だけ」（漏れ 0 = ドローンは画面で見える物）。
//    スキャン・影分身を撃った印は届けない（届けると、見ている側だけの情報が漏れる = docs/86 §6 の帰結 a・b）。前の既定（印も届ける）= 1
static int32 GXGearCCSeenBits = 2;
static FAutoConsoleVariableRef CVarXGearCCSeenBits(TEXT("xgear.CCSeenBits"), GXGearCCSeenBits,
	TEXT("CC β P2（サーバー）: 自分が見られている = NetSkill.SeenBits（持ち主だけ）を配る。0 = 配らない / 1 = 印（スキャン・影分身を撃った）とドローン（前の既定）/ 2 = ドローンだけ（既定・Ric 2026-11-24 = 漏れ 0）"), ECVF_Cheat);
static bool XGearCCSeenBitsOn() { return GXGearCCSeenBits != 0; }
// P1 VFX 第 2 段（docs/78 §5z-9）: スキルの当たりの知らせ（持ち主へ・今在る ClientHit）。0 = 前（スキルの当たりに印と数字が出ない）
static int32 GXGearCCSkillHitMsg = 1;
static FAutoConsoleVariableRef CVarXGearCCSkillHitMsg(TEXT("xgear.CCSkillHitMsg"), GXGearCCSkillHitMsg,
	TEXT("CC スキル（ブレードラッシュ・ゲートインパクト・ドローン・サテライトレイ）の当たりを、撃った持ち主へ知らせる（1 = 既定・0 = 前 = 知らせない）。サーバーが読む"));
static bool XGearCCSkillHitMsg() { return GXGearCCSkillHitMsg != 0; }
static bool XGearCCSeenMarkOn() { return GXGearCCSeenBits == 1; }   // 印のビット（1）を配るのは「両方」の時だけ
#include "XGearCCBoard.h"
#include "XGearCCExt.h"
#include "XGearCCTestRi.h"   // 🔴 RI1 段 2: 台本 73 の陰性対照の口（xgear.CCRiDecoyNoCopy・製品の版では常に写す）
#include "Engine/OverlapResult.h"   // 🔴 docs/78 §5z-17: 分身の生まれる場所の重なり
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "UObject/UnrealType.h"
#include "Components/BoxComponent.h"

using namespace XGearCC;

// 試し（陰性対照・サーバー・既定 0）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄が敵のクライアントに届く = 計器が「見分けられる」を見つけられる事を確かめる。HP は docs/78 §5i-3 から敵に届かない）
static int32 GXGearCCDecoyTell = 0;
// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (c)・R1）: 巡回する分身の進む強さ（型 1）。1 = 本体の今の意図（W・Space・Ctrl）に合わせる = 本体が手を離して牛歩の間は分身も牛歩（既定）/ 0 = 前（W の速さで走り続ける = 本物が読めた）
static int32 GXGearCCDecoyIntent = 1, GXGearCCDecoyLog = 0;
static int32 GXGearCCDecoyBack = 1;
static FAutoConsoleVariableRef CVarXGearCCDecoyBack(TEXT("xgear.CCDecoyBack"), GXGearCCDecoyBack, TEXT("CC HUD4 段 E（Ric 2026-12-14）: 巡回する分身（型 1）も本体の S で後退する（1 = 既定 / 0 = 前 = S を写さず牛歩で前へ）。サーバーの規則"));
static FAutoConsoleVariableRef CVarXGearCCDecoyIntent(TEXT("xgear.CCDecoyIntent"), GXGearCCDecoyIntent, TEXT("CC tune9 段 2（docs/78 §5z-36）: 巡回する分身の進む強さ（型 1・サーバーの決め）。1 = 本体の今の意図（W・Space・Ctrl）に合わせる（既定・本体が Space だけ = 分身も Space だけ・遠くの本体 = この刻みに使った入力・🔴 監査 s2b O-1 = 型 0 の写す分身も）/ 2 = t9_2g（本体が Space だけの時 分身は W + Space）/ 0 = 前（W の速さで走り続ける）"));
static FAutoConsoleVariableRef CVarXGearCCDecoyLog(TEXT("xgear.CCDecoyLog"), GXGearCCDecoyLog, TEXT("CC tune9 段 2 の計器: 1 = 0.5 秒ごとに [CC-DECOY-SPD]（本体と分身の速さ・本体の入力）"), ECVF_Cheat);
// 🔴 C-381（docs/78 §5z-29・Ric 2026-12-10）: 試合の計算に UE のオブジェクトの通し番号を使わない（型を 1 つ足すだけで同じ種の試合がずれた）。
//    1 = 試合の中で決まる番号 DetSerial（既定）/ 0 = 前の作り（GetUniqueID）= 前の基準（z_det_g〜q）と突き合わせる用
static int32 GXGearCCDetSerial = 1;
static FAutoConsoleVariableRef CVarXGearCCDetSerial(TEXT("xgear.CCDetSerial"), GXGearCCDetSerial,
	TEXT("CC C-381: 試合の計算の番号。1 = 試合の中で決まる番号（既定・機体 = 並べた順・分身 = 作った順）/ 0 = 前の作り（UE のオブジェクトの通し番号 = 型の数でずれる）"));
static uint32 XGearCCDetNum(const AXGearCCPawn* P) { return (GXGearCCDetSerial != 0) ? uint32(P->DetSerial) : P->GetUniqueID(); }
static bool XGearCCDetLess(const AXGearCCPawn& A, const AXGearCCPawn& B)
{
	if (GXGearCCDetSerial != 0 && A.DetSerial != B.DetSerial) { return A.DetSerial < B.DetSerial; }
	return A.GetUniqueID() < B.GetUniqueID();   // 同じ番号（振っていない機体）・口 0 = 通し番号の大小（一様にずれても順は同じ）
}
static FAutoConsoleVariableRef CVarXGearCCDecoyTell(TEXT("xgear.CCDecoyTell"), GXGearCCDecoyTell,
	TEXT("CC 網の試し（完成フェーズ 段 4 波 4・陰性対照）: 1 = 影分身の HP の上限を 1 にする（本体と違う欄）/ 2 = パルスが分身を飛ばす（直す前の作り = 監査 波 4 B-1 (e) の陰性対照）。既定 0"), ECVF_Cheat);

// 🔴 docs/78 §5i-3 と docs/86 §6 の食い違いの推し（既定 1）: 印の付いた敵の HP の棒 = 0 届けない / 1 スキャンの印だけ（docs/89 §7.3・docs/86 §6）/ 2 印の全部（ドローン・分身の割れも = 監査 波 4 R-1 の前の形）
static int32 GXGearCCMarkHP = 1;
static FAutoConsoleVariableRef CVarXGearCCMarkHP(TEXT("xgear.CCMarkHP"), GXGearCCMarkHP,
	TEXT("CC 印の付いた敵の HP の棒（docs/86 §6・docs/89 §7.3）: 0 = 届けない（docs/78 §5i-3 の文言どおり = 当てたときだけ）/ 1 = スキャンの印だけ（既定）/ 2 = 印の全部（ドローンの張り付き・分身の割れも）"));
// 🔴 RI1 段 4 の頭（Rb 2026-12-25 15:5x・DESIGN_ri1.md §16.15）: スキャンで印が付いた敵は、HP の棒と一緒にエナジーシールドの残りも見せる（配る相手 = HP の棒が届いている相手と同じ = 味方だけの器の印）
static int32 GXGearCCMarkSh = 1;
static FAutoConsoleVariableRef CVarXGearCCMarkSh(TEXT("xgear.CCMarkSh"), GXGearCCMarkSh,
	TEXT("CC RI1 段 4 の頭（サーバー）: スキャンの印の付いた敵のエナジーシールドの残りを、HP と一緒に味方だけの器の印へ載せる。1 = 既定 / 0 = 載せない（段 3 の作り = 当てた本人と味方だけ）。口 xgear.CCRi の 8 が切なら何も載らない"), ECVF_Default);
#if UE_BUILD_SHIPPING
static const int32 GXGearCCMarkShBug = 0;
#else
static int32 GXGearCCMarkShBug = 0;
static FAutoConsoleVariableRef CVarXGearCCMarkShBug(TEXT("xgear.CCMarkShBug"), GXGearCCMarkShBug,
	TEXT("CC RI1 段 4 の頭（開発の版だけ・サーバー・陰性対照）: 1 = 漏らす（HP を載せない印・スキャンの印が切れた後の印にもシールドを載せる）= 規則の台本 79 と形 A の読みの道具が ❌ を出す事を見る。既定 0"), ECVF_Default);
#endif
int32 UXGearCCRules::MarkShModeNow() const { return ((RRi & 8) != 0 && GXGearCCMarkSh != 0) ? ((GXGearCCMarkShBug != 0) ? 2 : 1) : 0; }
int32 UXGearCCRules::MarkHpModeNow() const { return GXGearCCMarkHP; }
void UXGearCCRules::RigEn(AXGearCCPawn* P, float V)
{
#if !UE_BUILD_SHIPPING
	if (!P) { return; }
	P->Sk.EN = FMath::Clamp(V, 0.f, 100.f);
	if (P->Move) { P->Move->FlyEN = P->Sk.EN; }
#endif
}
void UXGearCCRules::RigMark(AXGearCCPawn* Target, float Sec, bool bWithHP)
{
#if !UE_BUILD_SHIPPING
	if (Target) { MarkFor(1 - FMath::Clamp(int32(Target->Team), 0, 1), Target, Sec, bWithHP); }
#endif
}

namespace
{
	FVector AimDirOf(const AXGearCCPawn* P)
	{
		return FRotator(P->Move->SkAimPitchDeg, P->Move->SkAimYawDeg, 0.f).Vector();   // 🔴 刻みの中で留めた向き（監査 B-2）
	}
	FVector EyeOf(const AXGearCCPawn* P)
	{
		return P->GetActorLocation() + FVector(0.f, 0.f, 60.f);
	}
	bool HasLos(const UWorld* W, const AXGearCCPawn* A, const AXGearCCPawn* B)
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult H;
		return !W->LineTraceSingleByObjectType(H, EyeOf(A), EyeOf(B), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCSkillLos), false));
	}
	float AngleDeg(const FVector& Dir, const FVector& To)
	{
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Dir.GetSafeNormal(), To.GetSafeNormal()), -1.f, 1.f)));
	}
}

namespace
{
	// 照準の先の床の 1 点（MaxM まで）。照準が機体に乗っていたら、その足元。床が無い = false
	bool AimFloorPoint(UWorld* W, const AXGearCCPawn* P, float MaxM, FVector& Out)
	{
		FCollisionObjectQueryParams ObjA, ObjS;
		ObjA.AddObjectTypesToQuery(ECC_WorldStatic);
		ObjA.AddObjectTypesToQuery(ECC_Pawn);
		ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
		const FVector Here = P->GetActorLocation(), Eye = Here + FVector(0.f, 0.f, 30.f), Dir = AimDirOf(P);
		FVector Aim = Eye + Dir * (MaxM * 100.f);
		FHitResult H;
		if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 12000.f, ObjA, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCAimFloor), false, P))) { Aim = H.ImpactPoint; }
		FVector2D D2(Aim.X - Here.X, Aim.Y - Here.Y);
		const float Dist = FMath::Min(float(D2.Size()), MaxM * 100.f);
		if (!D2.Normalize()) { return false; }
		const FVector2D XY = FVector2D(Here.X, Here.Y) + D2 * Dist;
		if (!W->LineTraceSingleByObjectType(H, FVector(XY.X, XY.Y, Here.Z + 1500.f), FVector(XY.X, XY.Y, Here.Z - 2500.f), ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCAimFloor2), false))) { return false; }
		Out = H.ImpactPoint;
		return true;
	}
}

AXGearCCPawn* UXGearCCRules::PickByAim(AXGearCCPawn* P, bool bAlly, float ConeDeg, float RangeM, bool bFallbackLowHp) const
{
	UWorld* W = GetWorld();
	const FVector Dir = AimDirOf(P), Eye = EyeOf(P);
	AXGearCCPawn* Best = nullptr;
	float BestAng = ConeDeg;
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* T = *It;
		if (T == P || T->bDead || (T->Team == P->Team) != bAlly) { continue; }
		if (bAlly && T->bIsDecoy) { continue; }   // 味方は分身と分かる = 繋がない
		if (!bAlly && !CanHarm(P, T)) { continue; }   // 🔴 敵対の効果の口（拠点の安全地帯）
		if (!bAlly && T->IsCloaked()) { continue; }   // 🔴 §5t: 透明の敵は照準で選べない（見えない = 人と同じ）
		const FVector To = EyeOf(T) - Eye;
		if (To.Size() > RangeM * 100.f || !HasLos(W, P, T)) { continue; }
		const float A = AngleDeg(Dir, To);
		if (A <= BestAng) { BestAng = A; Best = T; }
	}
	if (!Best && bFallbackLowHp)
	{
		// 照準の近くに居なければ、いちばん HP の割合が低い味方（射程・見通し）
		float BestK = 1.01f, BestD = 0.f;   // 満タンどうしなら近い方
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* T = *It;
			if (T == P || T->bDead || T->bIsDecoy || T->Team != P->Team || T->MaxHP <= 0.f) { continue; }
			if (FVector::Dist(EyeOf(T), Eye) > RangeM * 100.f || !HasLos(W, P, T)) { continue; }
			const float K = T->HP / T->MaxHP;
			const float D = float(FVector::Dist(EyeOf(T), Eye));
			if (K < BestK - 0.001f || (K <= BestK + 0.001f && Best && D < BestD) || !Best) { BestK = K; BestD = D; Best = T; }
		}
	}
	return Best;
}

float UXGearCCRules::Heal(AXGearCCPawn* Target, float Amount, AXGearCCPawn* From)
{
	if (!Target || Target->bDead || Target->bIsDecoy || Amount <= 0.f) { return 0.f; }
	const float Done = FMath::Min(Amount, Target->MaxHP - Target->HP);
	if (Done <= 0.f) { return 0.f; }
	Target->HP += Done;
	if (From)
	{
		From->Sk.UltAcc += Done / Skill::UltPerAmount;   // 回復 40 ごとに奥の手 +1
		From->StatHealAcc += Done;   // 成績（🔴 監査 段 6 B-2 = 整数に丸めて書く）
		const float Qh = FMath::FloorToFloat(From->StatHealAcc);
		if (From->CCStats.Healing != Qh) { From->CCStats.Healing = Qh; }
	}
	return Done;
}

void UXGearCCRules::TickSupport(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)
{
	UWorld* W = GetWorld();
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	// ---- Q ★ リペアビーム: 押した瞬間に繋がる・押している間は照準を外しても繋がったまま ----
	// 🔴 docs/78 §5z-15（xgear.CCTune のビット 32）: リペアビームの鍵 = 右クリック（中身はそのまま）・Q = 加速パネル
	const bool bT32 = (RTune & 32) != 0;
	const bool bBeamKey = bT32 ? P->Move->bSkillAlt : P->Move->bSkillQ;
	const bool bBeamEdge = bT32 ? ((Edge & 8) != 0) : ((Edge & 1) != 0);
	const bool bQDown = bCan && bBeamEdge && K.EN > 0.f;   // 押した瞬間（刻みの中で留めた物 = 1 フレームに何刻み使っても落ちない）
	const bool bQ = bCan && (bBeamKey || bQDown) && K.EN > 0.f && (bQDown || K.BeamAlly.IsValid());
	if (bQDown)
	{
		K.BeamAlly = PickByAim(P, true, Skill::RepairConeDeg, Skill::RepairRangeM, true);
		K.BeamLosT = 0.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リペアビーム %s → %s"), T, *P->GetName(), K.BeamAlly.IsValid() ? *K.BeamAlly->GetName() : TEXT("（繋ぐ相手が居ない）"));
		if (bT32) { P->NetSkill.UseAlt += 1; } else { P->NetSkill.UseQ += 1; }   // 🔴 段 6: 使った（手元の音）
		if (!K.BeamAlly.IsValid())
		{
			// 繋げなかった理由（いちばん近い味方までの間隔と見通し）= 計器。HUD の「使えない理由」にも使う（段 6）
			float Near = -1.f; bool bNearLos = false;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (*It == P || It->bDead || It->Team != P->Team) { continue; }
				const float D = float(FVector::Dist(EyeOf(*It), EyeOf(P))) / 100.f;
				if (Near < 0.f || D < Near) { Near = D; bNearLos = HasLos(W, P, *It); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 　繋げなかった理由: いちばん近い味方まで %.1f m（射程 %.0f m）・見通し %d"), T, Near, Skill::RepairRangeM, bNearLos ? 1 : 0);
		}
	}
	if (bQ && K.BeamAlly.IsValid())
	{
		AXGearCCPawn* A = K.BeamAlly.Get();
		K.BeamLosT = HasLos(W, P, A) ? 0.f : (K.BeamLosT + Dt);
		if (A->bDead || FVector::Dist(EyeOf(A), EyeOf(P)) > Skill::RepairBreakM * 100.f || K.BeamLosT >= Skill::RepairLosSec)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リペアビームが外れた %s → %s（%s）"), T, *P->GetName(), *A->GetName(),
			       A->bDead ? TEXT("相手が倒れた") : (K.BeamLosT >= Skill::RepairLosSec ? TEXT("見通しが切れた") : TEXT("離れた")));
			K.BeamAlly = nullptr;
		}
		else
		{
			Heal(A, Skill::RepairHps * Dt, P);
			A->Sk.bDmgBuffTick = true;     // 与ダメ +15%（繋がっている間）
			A->Sk.bSpeedBuffTick = true;   // 速さ +10%
			K.EN = FMath::Max(0.f, K.EN - Skill::BeamEnPerSec * Dt);
			K.ENIdleT = 0.f;
		}
	}
	else if (K.BeamAlly.IsValid())
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リペアビームを切った %s（%s）"), T, *P->GetName(), K.EN <= 0.f ? TEXT("EN 切れ") : TEXT("離した・使えない"));
		K.BeamAlly = nullptr;
	}
	// ---- E ★ スタンビーム: 照準を合わせ続ける。0.8 秒当て続けると麻痺（最長 1.5 秒）→ その敵は 5 秒麻痺しない ----
	const bool bEDown = bCan && (Edge & 2) != 0 && K.EN > 0.f;
	if (bEDown) { K.bStunArmed = true; }
	if (!bCan || K.EN <= 0.f || (!P->Move->bSkillE && !bEDown)) { K.bStunArmed = false; }   // EN が切れたら、押し直すまで繋がない（押したまま EN が戻って繋いで即切れる、を防ぐ）
	const bool bE = K.bStunArmed;
	if (bE && !K.BeamFoe.IsValid())   // 押している間は、照準の近くに敵が来たら繋がる（docs/89）
	{
		K.BeamFoe = PickByAim(P, false, Skill::StunConeDeg, Skill::StunRangeM, false);
		K.StunOffT = 0.f; K.StunHoldT = 0.f; K.StunActiveT = -1.f;
		if (K.BeamFoe.IsValid() || bEDown)   // 行と「使った」は、繋がったときと、押した瞬間に相手が居なかったときだけ（🔴 監査 段 6 C-1 = 括弧の外で毎刻み増えていた）
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f スタンビーム %s → %s"), T, *P->GetName(), K.BeamFoe.IsValid() ? *K.BeamFoe->GetName() : TEXT("（照準の先に敵が居ない）"));
			P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
	bool bKeep = false;
	if (bE && K.BeamFoe.IsValid())
	{
		AXGearCCPawn* F = K.BeamFoe.Get();
		const FVector To = EyeOf(F) - EyeOf(P);
		const bool bHarm = CanHarm(P, F);   // 🔴 監査 B-1: 敵対の効果の口が偽なら、猶予なしで切る（拠点の安全地帯）
		const bool bAimOn = bHarm && To.Size() <= Skill::StunRangeM * 100.f && AngleDeg(AimDirOf(P), To) <= Skill::StunConeDeg && HasLos(W, P, F) && !F->IsCloaked();   // 🔴 §5t: 透明になった = 照準が外れた扱い
		K.StunOffT = bAimOn ? 0.f : (K.StunOffT + Dt);
		if (F->bDead || !bHarm || K.StunOffT >= Skill::StunOffSec)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f スタンビームが外れた %s → %s（%s）"), T, *P->GetName(), *F->GetName(), F->bDead ? TEXT("相手が倒れた") : (!bHarm ? TEXT("拠点の安全地帯") : TEXT("照準が外れた")));
		}
		else
		{
			bKeep = true;
			F->Sk.SlowKTick = FMath::Min(F->Sk.SlowKTick, Skill::StunSlowK);   // 30% 減速（繋がっている間）
			K.EN = FMath::Max(0.f, K.EN - Skill::BeamEnPerSec * Dt);
			K.ENIdleT = 0.f;
			K.StunHoldT += Dt;
			if (K.StunActiveT < 0.f && K.StunHoldT >= Skill::StunHoldSec && F->Sk.StunImmuneT <= 0.f && !F->Move->bStun)   // 別の麻痺の途中なら始めない（続けて掛からない）
			{
				K.StunActiveT = 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 麻痺が入った %s（%s が %.1f 秒 当て続けた）"), T, *F->GetName(), *P->GetName(), K.StunHoldT);
			}
			if (K.StunActiveT >= 0.f)
			{
				K.StunActiveT += Dt;
				if (K.StunActiveT >= Skill::StunMaxSec)
				{
					K.StunActiveT = -1.f;
					K.StunHoldT = 0.f;
					F->Sk.StunImmuneT = Skill::StunImmuneSec;
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 麻痺が切れた %s（最長 %.1f 秒）→ %.0f 秒 麻痺しない"), T, *F->GetName(), Skill::StunMaxSec, Skill::StunImmuneSec);
				}
				else { F->Sk.bStunTick = true; F->Sk.StunUntilMax = Now() + (Skill::StunMaxSec - K.StunActiveT); }
			}
		}
	}
	if (!bKeep && K.BeamFoe.IsValid())
	{
		AXGearCCPawn* F = K.BeamFoe.Get();
		if (K.StunActiveT >= 0.f)   // 麻痺の途中でビームが切れた = 麻痺もそこで終わり、免疫が付く
		{
			F->Sk.StunImmuneT = Skill::StunImmuneSec;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 麻痺が切れた %s（ビームが切れた・%.2f 秒）→ %.0f 秒 麻痺しない"), T, *F->GetName(), K.StunActiveT, Skill::StunImmuneSec);
		}
		if (!bE) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f スタンビームを切った %s（%s）"), T, *P->GetName(), K.EN <= 0.f ? TEXT("EN 切れ") : TEXT("離した・使えない")); }
		K.BeamFoe = nullptr;
		K.StunActiveT = -1.f;
		K.StunHoldT = 0.f;
	}
	// ---- F リカバリーフィールド（奥の手）: r 14 m・8 秒・中の味方 120 HP/s ----
	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		K.Ult = 0.f;
		FXGearCCField Fd;
		Fd.Pos = P->GetActorLocation();
		Fd.R = Skill::RecoverFieldRM;
		Fd.EndTime = Now() + Skill::RecoverFieldSec;
		Fd.Kind = 1;
		Fd.Team = int8(P->Team);
		GS->Fields.Add(Fd);
		FieldOwners.Add(P);
		FieldHP.Add(0.f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リカバリーフィールド %s（r %.0f m・%.0f 秒）"), T, *P->GetName(), Fd.R, Skill::RecoverFieldSec);
		P->NetSkill.UseF += 1;   // 🔴 段 6: 使った（手元の音）
	}
	// ---- 🔴 docs/78 §5z-15: Q = 加速パネル（押した瞬間）----
	if (bT32 && (RRi & 2) != 0) { TickHealShot(P, bCan, Edge); }   // 🔴 RI1 段 2（DESIGN_ri1.md §14.3）: 口 2 = Q は回復の弾（加速パネルは出ない・XGearCCSkillsRi.cpp）
	else if (bT32 && (RTune & 128) != 0 && P->Move) { if (P->Move->PanStarts != K.PanStartsSeen) { K.PanStartsSeen = P->Move->PanStarts; TryPlacePanel(P, bCan); } { const float Rq = (P->Move->PanCdT > 0.f) ? Now() + P->Move->PanCdT : 0.f; if ((Rq <= 0.f) ? (K.PanelReadyAt != 0.f) : (FMath::Abs(Rq - K.PanelReadyAt) > 0.08f)) { K.PanelReadyAt = Rq; } } }   /* 🔴 監査 4 破-2: 変わり目だけ書く（毎フレーム変えない）*/   /* 🔴 docs/78 §5z-17: 運動が刻みの中で受けた Q を区画にする・再使用の正 = 運動の状態 */
	else if (bT32 && (Edge & 1) != 0) { TryPlacePanel(P, bCan); }
	// ---- 特性 自己修復: 5 秒被弾が無ければ 25 HP/s ----
	if (!P->bDead && Now() - K.LastHurtTime >= Skill::SelfRepairWaitSec) { Heal(P, Skill::SelfRepairHps * Dt, nullptr); }
}

void UXGearCCRules::TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)
{
	UWorld* W = GetWorld();
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	// 回数（2 回分・1 回 12 秒）
	if (K.WallCharges < Skill::WallChargeN)
	{
		K.WallRechargeT += Dt;
		if (K.WallRechargeT >= Skill::WallRechargeSec) { ++K.WallCharges; K.WallRechargeT = (K.WallCharges < Skill::WallChargeN) ? (K.WallRechargeT - Skill::WallRechargeSec) : 0.f; }
	}
	// ---- 🔴 docs/78 §5t: Q ★ 進む壁 = 押すと機体の前から照準の向きへ波のように進む → 一定の距離で止まり本来の壁。進む間にもう一度 Q = そこで止める ----
	if ((R5t & 4) != 0)
	{
		bool bQStopNow = false;
		if (bCan && (Edge & 1) != 0)
		{
			AXGearCCWall* Cur = K.WaveWall.Get();
			if (Cur && Cur->bWave && Cur->WaveStopCm < 0.f)
			{
				// 🔴 監査 β §5t 破-A: 止まる所はその入力の刻みの時計で（手元の予測も同じ刻みから止める = 運動の NoteOwnWaveQ）
				const float Tq = (P->Move->SkillEdgeQClk > 0 && P->Move->FixedDt > 0.f) ? float(double(P->Move->SkillEdgeQClk) * double(P->Move->FixedDt)) : Now();
				Cur->ServerStopWave(Now(), Cur->WaveDistAt(Tq), TEXT("もう一度 Q"));
				++WaveStopsQ;
				bQStopNow = true;
				// 🔴 監査 β §5t 3 巡目: 規則は止めた = 運動の予測もこの刻み・この壁へ（運動が読んでいなかった時 = 例 前の回りの封印がこの回りに解けた）
				if (P->Move->OwnStopClk != P->Move->SkillEdgeQClk || P->Move->OwnStopT0 != Cur->WaveT0) { P->Move->OwnStopClk = P->Move->SkillEdgeQClk; P->Move->OwnStopT0 = Cur->WaveT0; ++WaveStopPredFix; }
			}
			else if (K.WallCharges <= 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（回数が無い）"), T, *P->GetName());
			}
			else
			{
				const float Yaw = P->Move->SkAimYawDeg;
				const float Yr = FMath::DegreesToRadians(Yaw);
				const FVector2D D2(FMath::Cos(Yr), FMath::Sin(Yr));
				const float Start = P->Move->PushRCm + XGearCCCfg::AltP(TEXT("WaveStartM"), Alt::WaveStartM) * 100.f + Skill::WallThickM * 50.f;
				const FVector Here = P->GetActorLocation();
				const FVector C0(Here.X + D2.X * Start, Here.Y + D2.Y * Start, Here.Z);
				float Zf = 0.f;
				FCollisionObjectQueryParams ObjS;
				ObjS.AddObjectTypesToQuery(ECC_WorldStatic);
				const bool bFloorOk = AXGearCCWall::WaveFloorOK(W, C0, P->Move->FloorZCm, Zf);
				const bool bBlocked = bFloorOk && W->OverlapAnyTestByObjectType(FVector(C0.X, C0.Y, Zf + 250.f), FQuat(FRotator(0.f, Yaw, 0.f)), ObjS,
					FCollisionShape::MakeBox(FVector(Skill::WallThickM * 50.f, Skill::WallNodeWM * 50.f - 15.f, 200.f)), FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCWaveStart), false));
				if (!bFloorOk || bBlocked)
				{
					++WaveNoFloor;   // 回数は減らさない
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 出せない（%s）"), T, *P->GetName(), bBlocked ? TEXT("始めの所に物 = 真ん中の節が重なる") : TEXT("前に床が無い・動く物の上・段差・橋の倒れる先"));
				}
				else
				{
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					SP.Owner = P;   // 🔴 監査 β §5t 破-A: アクタの持ち主（エンジンが配る）= 手元で自分の壁が分かる（もう一度 Q の止めを予測する）
					if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), FVector(C0.X, C0.Y, Zf), FRotator(0.f, Yaw, 0.f), SP))
					{
						Wl->WaveOwner = P;
						Wl->KitOwner = P;   // 🔴 RI1 段 5a: 補修キットの「自分の壁」
						Wl->ServerInitWave(P->Team, FVector(C0.X, C0.Y, Zf), Yaw, Now(), XGearCCCfg::AltP(TEXT("WaveSpeedMps"), Alt::WaveSpeedMps) * 100.f, XGearCCCfg::AltP(TEXT("WaveMaxM"), Alt::WaveMaxM) * 100.f);
						K.WaveWall = Wl;
						--K.WallCharges;
						++WallsPlaced;
						++WavesMade;
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 進む壁を出した（向き %.0f°・%.0f m/s・最大 %.0f m・残り %d 回）"), T, *P->GetName(), Yaw,
						       XGearCCCfg::AltP(TEXT("WaveSpeedMps"), Alt::WaveSpeedMps), XGearCCCfg::AltP(TEXT("WaveMaxM"), Alt::WaveMaxM), K.WallCharges);
						P->NetSkill.UseQ += 1;
					}
				}
			}
		}
		// 🔴 監査 β §5t 3 巡目: 運動は「止めた」と読んだが、規則は止めなかった（同じ回りに封印・麻痺が掛かった・もう止まっていた等）
		//    = サーバーの運動の予測を戻す（持ち主だけの正解 NetOwn で手元にも届く = 照合で食い違い → 踏み直す）
		if ((Edge & 1) != 0 && !bQStopNow && P->Move->OwnStopClk > 0 && P->Move->OwnStopClk == P->Move->SkillEdgeQClk)
		{
			P->Move->OwnStopClk = 0;
			P->Move->OwnStopT0 = -1.f;
			++WaveStopRejects;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 進む壁 %s: もう一度 Q を退けた（麻痺・封印・動けない・もう止まっていた）= 運動の止めの予測を戻した"), T, *P->GetName());
		}
	}
	// ---- Q ★ 結晶の壁: 押した = 下見の始め（向きを横に戻す）・下見の間の右クリック = 90° 回す・離した = 置く ----
	else if (bCan && (Edge & 16) != 0)
	{
		FVector C = FVector::ZeroVector;
		float Yaw = 0.f;
		uint8 Mask = 0;
		if (K.WallCharges <= 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（回数が無い）"), T, *P->GetName());
		}
		else if (!AXGearCCWall::FindPlace(W, P, P->Move->SkAimYawDeg, P->Move->SkAimPitchDeg, P->Move->bSkOptV, C, Yaw, Mask))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（床が無い・動く物の上）"), T, *P->GetName());
		}
		else
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), C, FRotator(0.f, Yaw, 0.f), SP))
			{
				const float Solid = Now() + Skill::WallWindupSec + Skill::WallGrowSec;
				Wl->ServerInit(P->Team, Solid, Solid + Skill::WallLifeSec, Mask);
				Wl->KitOwner = P;   // 🔴 RI1 段 5a: 補修キットの「自分の壁」
				--K.WallCharges;
				++WallsPlaced;
				int32 Nn = 0;
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { Nn += (Mask >> i) & 1; }
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 置いた（%s・節 %d 枚・機体から %.1f m・固まる t=%.2f・崩れる t=%.2f・残り %d 回）"), T, *P->GetName(),
				       P->Move->bSkOptV ? TEXT("縦") : TEXT("横"), Nn, float(FVector::Dist2D(C, P->GetActorLocation())) / 100.f, T + Skill::WallWindupSec + Skill::WallGrowSec,
				       T + Skill::WallWindupSec + Skill::WallGrowSec + Skill::WallLifeSec, K.WallCharges);
				P->NetSkill.UseQ += 1;   // 🔴 段 6: 使った（手元の音）
			}
		}
	}
}

void UXGearCCRules::TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	// ---- E 結晶の天蓋: 自分の位置に r 9 m の半球を 5 秒。外からの敵の弾だけ止める（機体は通れる）。HP 1,500 ----
	if (bCan && (Edge & 2) != 0)
	{
		if (Now() < K.CanopyReadyAt)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の天蓋 %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.CanopyReadyAt - Now());
		}
		else
		{
			FXGearCCField Fd;
			Fd.Pos = P->GetActorLocation();
			Fd.R = Skill::CanopyRM;
			Fd.EndTime = Now() + Skill::CanopySec;
			Fd.Kind = 3;
			Fd.Team = int8(P->Team);
			if ((RRi & 32) != 0) { Fd.StartTime = Now(); }   // 🔴 RI1 段 5a: 口 32 の時だけ、天蓋は始まりの時刻を持つ = 手元の区画の鍵が終わりの時刻に依らない（補修キットで延びても同じ天蓋・同じ所の次の天蓋は別の鍵）。口 0 = 前のまま（0）
			GS->Fields.Add(Fd);
			FieldOwners.Add(P);
			FieldHP.Add(Skill::CanopyHP);
			K.CanopyReadyAt = Now() + Skill::CanopyCdSec;
			K.KitDomeExt = 0.f;   // 🔴 RI1 段 5a: 新しい天蓋 = 補修キットで延ばした秒を数え直す
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の天蓋 %s（r %.0f m・%.0f 秒・HP %.0f）"), T, *P->GetName(), Fd.R, Skill::CanopySec, Skill::CanopyHP);
			P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
	// ---- F アンカーフィールド（奥の手）: r 16 m・6 秒。中の敵は 35% 減速 + ブースト不可（効きは運動の刻みの中）----
	if ((RRi & 4) != 0) { TickSlowFieldF(P, bCan, Edge); }   // 🔴 RI1 段 2（DESIGN_ri1.md §14.4）: 口 4 = F はスローフィールド（XGearCCSkillsRi.cpp）
	else if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		if (P->InOwnBaseZone())
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f アンカーフィールド %s → 出せない（自陣の拠点の区画の中 = 敵対の効果は中から外へ効かない）"), T, *P->GetName());
		}
		else
		{
			K.Ult = 0.f;
			FXGearCCField Fd;
			Fd.Pos = P->GetActorLocation();
			Fd.R = Skill::AnchorRM;
			Fd.EndTime = Now() + Skill::AnchorSec;
			Fd.Kind = 2;
			Fd.Team = int8(P->Team);
			GS->Fields.Add(Fd);
			FieldOwners.Add(P);
			FieldHP.Add(0.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f アンカーフィールド %s（r %.0f m・%.0f 秒）"), T, *P->GetName(), Fd.R, Skill::AnchorSec);
			P->NetSkill.UseF += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
}

void UXGearCCRules::TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)
{
	UWorld* W = GetWorld();
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	// ---- Q ブレードラッシュ: 突進そのものは運動の刻み（予測）。ここは「触れた敵に 1 回だけ 120 + 横へ押す」----
	if (P->Move->DashT > 0.f && !P->bDead)
	{
		const FVector Here = P->GetActorLocation();
		const FVector2D Dd(P->Move->DashDirX, P->Move->DashDirY);
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* E = *It;
			if (E == P || E->bDead || !E->Move || !CanHarm(P, E) || K.DashHit.Contains(E)) { continue; }
			const FVector To = E->GetActorLocation() - Here;
			if (FMath::Abs(To.Z) > 300.f || To.Size2D() > P->Move->PushRCm + E->Move->PushRCm + Skill::DashTouchM * 100.f) { continue; }
			K.DashHit.Add(E);
			++DashHits;
			const float Dm = ApplyDamage(E, Skill::DashDamage, P, TEXT("ブレードラッシュ"));
			if (Dm > 0.f && XGearCCSkillHitMsg()) { P->ClientHit(E, Dm, E->bDead); }   // P1 VFX 第 2 段: スキルの当たりにも印と数字（主射撃と同じ知らせ・撃った持ち主だけ）
			if (!IsValid(E) || E->IsActorBeingDestroyed()) { continue; }   // 影分身は割れた
			const float Side = (Dd.X * To.Y - Dd.Y * To.X) >= 0.f ? 1.f : -1.f;   // 相手が進む向きの左 = 左へ押す
			if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（CanHarm を通った味方 = 陰性対照のときだけ）
			E->Move->AddPush(FVector2D(-Dd.Y, Dd.X) * Side, Skill::DashPushMps * 100.f, Skill::DashPushSec);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ブレードラッシュが触れた %s → %s（%.0f・横へ押す）"), T, *P->GetName(), *E->GetName(), Dm);
		}
	}
	else if (K.DashHit.Num() > 0) { K.DashHit.Reset(); }
	// ---- E アーマーブレイク: 6 秒の間、自分の弾が当たった敵に 4 秒の破甲 ----
	if ((RRi & 1) != 0) { TickOverdrive(P, bCan, Edge); }   // 🔴 RI1 段 2（DESIGN_ri1.md §14.2）: 口 1 = E はオーバードライブ（XGearCCSkillsRi.cpp）
	else if (bCan && (Edge & 2) != 0)
	{
		if (Now() < K.BreakReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f アーマーブレイク %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.BreakReadyAt - Now()); }
		else
		{
			K.BreakBuffUntil = Now() + Skill::BreakBuffSec;
			K.BreakReadyAt = Now() + Skill::BreakCdSec;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f アーマーブレイク %s（%.0f 秒の間、当てた敵に %.0f 秒の破甲）"), T, *P->GetName(), Skill::BreakBuffSec, Skill::BreakSec);
			P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
	// ---- F ゲートインパクト（奥の手）: r 14 m に 150 + 外へ 14 m。その後 6 秒、味方の制圧の速さ × 2 ----
	if ((Edge & 4) != 0 && !(bCan && K.Ult >= 100.f)) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ゲートインパクト %s → 使えない（奥の手 %.1f・使える状態 %d）"), T, *P->GetName(), K.Ult, bCan ? 1 : 0); }
	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		K.Ult = 0.f;
		int32 N = 0;
		const FVector Here = P->GetActorLocation();
		for (TActorIterator<AXGearCCPawn> Ia(W); Ia; ++Ia) { if (*Ia != P && !Ia->bDead && Ia->Team == P->Team && FMath::Abs(float((Ia->GetActorLocation() - Here).Z)) <= 600.f && FVector::Dist2D(Ia->GetActorLocation(), Here) <= Skill::ImpactRM * 100.f) { ++FFSkillAlly; } }   // 🔴 [CC-FF] 範囲の内の味方
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* E = *It;
			if (E == P || E->bDead || !E->Move || !CanHarm(P, E)) { continue; }
			const FVector To = E->GetActorLocation() - Here;
			if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::ImpactRM * 100.f) { continue; }
			if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（陰性対照のときだけ）
			{ const float DmI = ApplyDamage(E, Skill::ImpactDamage, P, TEXT("ゲートインパクト")); if (DmI > 0.f && XGearCCSkillHitMsg()) { P->ClientHit(E, DmI, E->bDead); } }
			if (IsValid(E) && !E->IsActorBeingDestroyed() && !E->bDead) { E->Move->AddPush(FVector2D(To.X, To.Y), 2.f * Skill::ImpactPushM * 100.f / Skill::ImpactPushSec, Skill::ImpactPushSec); }
			++N; ++ImpactHits;
		}
		CapBoostUntil[FMath::Clamp(P->Team, 0, 1)] = Now() + Skill::ImpactCapSec;
		FXGearCCField Fd;
		Fd.Pos = Here;
		Fd.R = Skill::ImpactRM;
		Fd.EndTime = Now() + Skill::ImpactFxSec;
		Fd.Kind = 5;   // 衝撃の輪（見えだけ）
		Fd.Team = int8(P->Team);
		GS->Fields.Add(Fd);
		FieldOwners.Add(P);
		FieldHP.Add(0.f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ゲートインパクト %s（r %.0f m・当たった %d 機・%.0f 秒 味方の制圧 × %.0f）"), T, *P->GetName(), Skill::ImpactRM, N, Skill::ImpactCapSec, Skill::ImpactCapK);
		P->NetSkill.UseF += 1;   // 🔴 段 6: 使った（手元の音）
	}
}

void UXGearCCRules::MarkFor(int32 TeamOfViewer, AXGearCCPawn* Target, float Sec, bool bWithHP)
{
	AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(TeamOfViewer, 0, 1)].Get();
	if (!Ts || !Target) { return; }
	Ts->ServerMark(Target, Now() + Sec * ((Target->RoleIdx == 4) ? Skill::ThinShadowK : 1.f), bWithHP);   // 薄い影: ジャマーに付く印は半分
	++MarksMade;
}

// 🔴 tune9 段 2（形 A で名指し）: 本体の今の入力（W・Ctrl）。遠くのクライアントの機体（ServerRemote）= 使った最後の入力（LastIn）= 運動の欄の Throttle・bBrake は機体の Tick が
//    毎フレーム SetDrive(0, 0, ブレーキ) で書く（刻みは列の入力で踏む）= 欄を読むと分身が「W 0・Ctrl 1」を写して止まった（net_decoy_k1_l100）。スタンドアロンの人・bot = 欄のまま
static void CCOwnerIntent(const AXGearCCPawn* Of, float& OutThr, bool& OutBrake)
{
	const UXGearCCMovement* M = Of->Move;
	if (M->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { OutThr = M->StepIn.Throttle; OutBrake = M->StepIn.bBrake; }   // 🔴 監査 s2b Lb1: この刻みに使った入力（入力が途切れた間 = 本体と同じ空の入力）
	else { OutThr = M->Throttle; OutBrake = M->bBrake; }
}

AXGearCCPawn* UXGearCCRules::SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM)
{
	UWorld* W = GetWorld();
	if (!W || !Of || !Of->Move) { return nullptr; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	FVector Loc = Of->GetActorLocation() + Of->GetActorRightVector() * (SideM * 100.f);
	if ((RTune & 128) != 0 && !DecoySpotOk(Of, Loc))
	{
		// 🔴 docs/78 §5z-17: 生まれる場所を確かめる（前 = 本体の横 3 m に確かめなしで置く = 結晶の輪の中に生まれて上に押し出された）
		const FVector Rt = Of->GetActorRightVector() * 100.f, Fw = Of->GetActorForwardVector() * 100.f, L0 = Of->GetActorLocation();
		const FVector Cand[5] = { L0 + Rt * (SideM * 0.6f), L0 + Rt * SideM - Fw * 3.f, L0 + Rt * (SideM * 0.6f) - Fw * 3.f, L0 - Fw * 4.f, L0 - Fw * 1.5f };
		bool bFound = false;
		for (int32 c = 0; c < 5 && !bFound; ++c) { if (DecoySpotOk(Of, Cand[c])) { Loc = Cand[c]; bFound = true; } }
		if (bFound) { ++TuneDecoySpotMoves; } else { Loc = L0; ++TuneDecoySpotFails; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身の生まれる場所を変えた（本体 %s の横 %.1f m は 床が違う・物に重なる・壁の向こう → %s）"), MatchT(), *Of->GetName(), SideM, bFound ? TEXT("別の候補") : TEXT("本体の位置"));
	}
	AXGearCCPawn* D = W->SpawnActor<AXGearCCPawn>(Of->GetClass(), Loc, Of->GetActorRotation(), SP);
	if (!D) { return nullptr; }
	// 🔴 敵のクライアントに届く欄は本体と同じ（チーム・ロール・機体の鍵・HP）。「分身である」はサーバーだけ
	D->bIsDecoy = true;
	D->DecoyOf = Of;
	D->DecoyEndTime = Now() + Skill::CloneSec;
	D->DecoyBornAt = Now();
	D->Configure(Of->Team, Of->RoleIdx, Of->GearKey);
	D->MaxHP = (GXGearCCDecoyTell == 1) ? 1.f : Of->MaxHP;   // 🔴 陰性対照の欄 = HP の上限（全員に届く）。HP は docs/78 §5i-3 から敵に届かない
	D->HP = Of->HP;
	// 🔴 監査 段 4 波 4 B-1: 敵に届く欄は本物の写しにする（[CC-DECOY-REP] が名指しした欄 = 設定の版・置き直しの番号）+ 状態の旗の元（封印・破甲・ミラージュの速さ）
	D->ConfigSerial = Of->ConfigSerial;
	D->NameTag = Of->NameTag;   // 🔴 段 6: 名札は本物の写し（成績は持ち主だけの欄 = 写さない = 監査 段 6 B-1）
	if (D->Move && Of->Move) { D->Move->PlaceSerial = Of->Move->PlaceSerial; }
	D->Sk.SilenceT = Of->Sk.SilenceT;
	D->Sk.ArmorBreakUntil = Of->Sk.ArmorBreakUntil;
	D->Sk.MirageUntil = Of->Sk.MirageUntil;
	D->Sk.MirageK = Of->Sk.MirageK;   // 🔴 §5t: 新しいミラージュの速さ（分身も本体と同じ速さで動く）
	D->Sk.PanelUntil = Of->Sk.PanelUntil;   // 🔴 監査 1 破-3 (a): 加速パネルの残りも写す（分身だけ遅いと見分けが付く）
	if ((RTune & 128) != 0) { D->Sk.BreakBuffUntil = Of->Sk.BreakBuffUntil; if (D->Move && Of->Move) { D->Move->PanT = Of->Move->PanT; } }   // 🔴 docs/78 §5z-17: 構えのオーラ・パネルの加速の残り（運動の状態）も写す
	// 🔴 Rb 2026-12-28 23:27（台本 82 ④a2 で見つけた・N-10）: 加速の残りを写しても、分身の最初の 2 刻みには加速パネルの設定（機体が毎フレーム入れる値）がまだ無い = 頭打ちが素の最高速に戻り、
	//    本体 25.8 m/s の横で分身だけ 15.0 m/s に切られていた（光は付いたまま遅い = 見分けが付く）。加速が残っている時だけ、設定 5 つと頭打ちも写す（規則の口が切の時は前のまま）
	if (XGearCCCfg::PanelAll() != 0 && (RRi & 32) != 0 && !XGearCCTestRi::DecoyNoCopy() && D->Move && Of->Move && Of->Move->PanT > 0.f)
	{
		D->Move->bPanTune = Of->Move->bPanTune; D->Move->bPanShort = Of->Move->bPanShort; D->Move->PanKIn = Of->Move->PanKIn; D->Move->PanSecIn = Of->Move->PanSecIn; D->Move->PanBleedIn = Of->Move->PanBleedIn;
		D->Move->EnvMps = Of->Move->EnvMps;
	}
	// 🔴 Rb 2026-12-28 23:27・網の監査（tools/look/cc_final/net_audit_vfxr1_panel.md §1・N-10）: パネルを踏んだ瞬間の入りの蹴り（14 m/s → 0.35 秒で 0）も写す。前 = 加速の残りだけを写した =
	//    踏んで 0.35 秒の内に影分身を出すと、本物だけが前へ出て（最大 1.8 m）見分けが付いた。口 xgear.CCPanelAll の内（切と xgear.CCRi 0 は前のまま = 同じ種の試合が 1 字も変わらない）
	if (XGearCCCfg::PanelAll() != 0 && (RRi & 32) != 0 && !XGearCCTestRi::DecoyNoCopy() && D->Move && Of->Move && Of->Move->ExtT > 0.f && FMath::IsNearlyEqual(Of->Move->ExtT0, Tune::PanelKickSec, 0.001f))
	{
		D->Move->ExtVX = Of->Move->ExtVX; D->Move->ExtVY = Of->Move->ExtVY; D->Move->ExtT = Of->Move->ExtT; D->Move->ExtT0 = Of->Move->ExtT0;
	}
	if (D->Move && Of->Move) { D->Move->BoostMeter = Of->Move->BoostMeter; D->Move->bBoosting = Of->Move->bBoosting; D->Move->bBoostLock = Of->Move->bBoostLock; D->Move->BoostIdleT = Of->Move->BoostIdleT; }   /* 🔴 監査 2 破-2: 点火中・空にした印・回復の待ちも写す */   // 🔴 監査 1 破-3 (b): ブーストの計器も本体の写し
	if (D->Move && Of->Move && Of->Move->MoveKind == 1) { D->Move->MoveKind = 1; D->Move->bProto = true; D->Move->Proto = Of->Move->Proto; D->Move->ProtoBounceN = Of->Move->ProtoBounceN; D->Move->ProtoReturnN = Of->Move->ProtoReturnN; D->Move->bProtoPrevLock = Of->Move->bProtoPrevLock; }   // 🔴 tune9 段 1（監査 s1 L1・N-10・N-14）: 生まれたフレームから本体と同じ型・組・窓（機体の Tick より先に運動が刻んでも前の式で踏まない）
	D->StatusBits = Of->StatusBits;
	if (!XGearCCTestRi::DecoyNoCopy() && D->Move && Of->Move && Of->Move->StakeSlowClk > 0 && Of->Move->StakeSlowClk - Of->Move->ClkStep > 0)   // 🔴 RI1 段 2（監査 破-1 (a)）: 杭の減速の残り（刻みの数）を分身の時計へ写す・分身の時計が 0 の時は本物の時計ごと写す（下）
	{
		// 🔴 台本 73 で見つけた（RI1 段 2）: 生まれたばかりの分身は刻みの時計 0・時計の手掛かり（ClkNowS）−1 = 運動の最初の刻みが「時計が無い」の枝で残りを 0 に戻していた
		//    （写しが一度も効かなかった = 分身だけ遅くない = 見分けが付く）。本物の刻みの時計と手掛かりを写してから残りを写す（同じ時計の上の同じ終わりの刻み）。
		//    遅さが残っている時だけ（この塊の条件）= 口 0 と、遅くない本物の分身は前のまま（同じ種の試合は変わらない）
		//    🔴 実装の監査 (b): 前の手掛かり ClkLastNowS とずれの続き ClkDriftRun も写す（前 = 分身の ClkLastNowS −1 = 最初の刻みが「刻まなかった間の後」と読まれ、
		//    本当の刻みから 4 刻みを超えて離れていれば黙って合わせ直した = 杭の残りの終わりの刻みは動かない = 遅さの終わりが本物とずれうる）= 分身の時計は本物と同じに進む
		if (D->Move->ClkStep <= 0) { D->Move->ClkStep = Of->Move->ClkStep; D->Move->ClkNowS = Of->Move->ClkNowS; D->Move->ClkLastNowS = Of->Move->ClkLastNowS; D->Move->ClkDriftRun = Of->Move->ClkDriftRun; }
		D->Move->StakeSlowClk = D->Move->ClkStep + (Of->Move->StakeSlowClk - Of->Move->ClkStep);
		D->Move->StakeSlowPct = Of->Move->StakeSlowPct;
		D->Move->StakeKStep = Of->Move->StakeKStep;   // 旗 128 は最後の刻みの倍率も見る（StakeSlowShown）= 分身の最初の刻みの前も本物と同じ
	}
	D->Sk.OdUntil = Of->Sk.OdUntil; D->Sk.HeatUntil = Of->Sk.HeatUntil;   // 🔴 RI1 段 2: 旗 256・512 も本物と同じ秒で消える（分身を出すのはジャマーだけ = ふつうは 0）
	if (!XGearCCTestRi::DecoyNoCopy()) { D->HealTo = Of->HealTo; D->HealT0 = Of->HealT0; D->HealDur = Of->HealDur; D->HealSeq = Of->HealSeq; D->HealHitSeq = Of->HealHitSeq; }   // 🔴 監査 破-1 (b): 回復の弾の 5 欄（全員に届く = 比べ CompareDecoyRep は複製の欄を全部比べる）
	D->AltBits = 0;                   // 🔴 §5t: 分身は透明にならない・バリアを持たない（見える = 囮）
	if (Of->Move->MoveKind == 1 && GXGearCCDecoyIntent != 0)   // 🔴 tune9 段 2 監査 s2 L10: 生まれた時も本体の今の意図（型 1・口 1）
	{
		float Thr0 = 0.f; bool bBrk0 = false; CCOwnerIntent(Of, Thr0, bBrk0);   // 🔴 段 2（形 A）: 遠くのクライアントは使った最後の入力
		const bool bGo0 = Thr0 > 0.05f || (GXGearCCDecoyIntent == 2 && Of->Move->bBoosting);   // 🔴 監査 s2b ④: 本体が Space だけ = 分身も Space だけ（口 2 = t9_2g = W + Space）
		const bool bBack0 = GXGearCCDecoyBack != 0 && Thr0 < -0.05f;   // 🔴 段 E: 本体が S = 分身も同じ強さで後退（舵 0）
		D->SetDrive(bBack0 ? Thr0 : (bGo0 ? 1.f : 0.f), bBack0 ? 0.f : Steer, bBrk0, (RTune & 16) != 0 && Of->Move->bBoosting);
	}
	else
	{
	D->SetDrive(1.f, Steer, false, (RTune & 16) != 0 && Of->Move->bBoosting);   // 🔴 監査 2 破-2: 生まれた時から本体の点火を写す（最初の刻みで切れると、残量が線の下の時に点け直せない）
	}
	D->DecoySteer = Steer; D->DecoyAimYaw = float(Of->GetActorRotation().Yaw);   // 🔴 docs/78 §5z-15: 舵の偏り・狙いの始まり
	D->DecoySide = (SideM >= 0.f) ? 1.f : -1.f;
	D->DecoyHeading = FRotator::NormalizeAxis(float(Of->GetActorRotation().Yaw) + D->DecoySide * (Tune::PatrolOffDeg + Tune::PatrolOffStepDeg * FMath::Max(FMath::Abs(SideM) - 3.f, 0.f)));   // 🔴 docs/78 §5z-17: 巡回の向き = 本体と別の向き（外へ開く）
	if (D->Move) { D->Move->Velocity = Of->Move->Velocity; }
	D->DetSerial = 1000 + (++DetDecoySerial);   // 🔴 C-381: 分身の番号 = 作った順（1001〜）
	DecoyList.Add(D);
	++DecoysMade;
	return D;
}

void UXGearCCRules::CompareDecoyRep(AXGearCCPawn* D, AXGearCCPawn* Of, bool bQuiet, TArray<FString>* OutDiff)
{
	// 🔴 監査 段 4 波 4 B-1: 分身と本物の「敵のクライアントに届く欄」を全部比べる（選んだ欄でなく = 前の台本 15 は 4 欄だけで、構造上同じだった）
	//    比べる = 複製の欄の全部（GetLifetimeReplicatedProps = エンジンの分も）から、持ち主だけ・再生だけ・送らない欄を除いた物
	//    除く（名を出す）= 位置・向き・速度（ReplicatedMovement・AttachmentReplication・NetPose の Pos / Yaw / Vel）・Role / RemoteRole（エンジンが持ち主でない接続には SimulatedProxy に読み替えて送る）
	//    分ける = 名札の欄（同じであるべき）と 動きの欄（行動で変わる = StatusBits・BeamAlly・BeamFoe・NetPose.Flags）。自分を指す欄（Instigator = 機体そのもの）は「自分」どうしで同じと読む
	if (!D || !Of) { return; }
	UClass* C = D->GetClass();
	C->SetUpRuntimeReplicationData();
	TArray<FLifetimeProperty> LPs;
	D->GetLifetimeReplicatedProps(LPs);
	int32 NId = 0, NMove = 0, NSkip = 0;
	TArray<FString> DiffId, DiffMove, Skipped;
	auto IsMoveField = [](const FString& N) { return N == TEXT("StatusBits") || N == TEXT("BeamAlly") || N == TEXT("BeamFoe") || N == TEXT("NetPose.Flags") || N == TEXT("AltBits") || N == TEXT("AltYaw8"); };   // 🔴 §5t: 透明・バリアは行動で変わる欄（分身は透明にならない）
	auto Same = [&](const FProperty* Pr, const void* A, const void* B, int32 Idx) -> bool
	{
		if (const FObjectPropertyBase* Op = CastField<FObjectPropertyBase>(Pr))
		{
			const UObject* Pa = Op->GetObjectPropertyValue_InContainer(A, Idx);
			const UObject* Pb = Op->GetObjectPropertyValue_InContainer(B, Idx);
			if (Pa == Of && Pb == D) { return true; }   // 自分を指す（Instigator）
			return Pa == Pb;
		}
		return Pr->Identical_InContainer(A, B, Idx);
	};
	for (const FLifetimeProperty& LP : LPs)
	{
		if (!C->ClassReps.IsValidIndex(LP.RepIndex)) { continue; }
		const FRepRecord& RR = C->ClassReps[LP.RepIndex];
		const FProperty* Pr = RR.Property;
		if (!Pr) { continue; }
		const FString Nm = Pr->GetName();
		const UStruct* Ow = Pr->GetOwnerStruct();
		const FString Full = FString::Printf(TEXT("%s::%s"), Ow ? *Ow->GetName() : TEXT("?"), *Nm);
		const ELifetimeCondition Cd = LP.Condition;
		if (Cd == COND_OwnerOnly || Cd == COND_AutonomousOnly || Cd == COND_ReplayOrOwner || Cd == COND_ReplayOnly || Cd == COND_Never) { ++NSkip; continue; }   // 敵には届かない
		if (Nm == TEXT("ReplicatedMovement") || Nm == TEXT("AttachmentReplication") || Nm == TEXT("Role") || Nm == TEXT("RemoteRole")) { Skipped.AddUnique(Nm); continue; }
		if (Nm == TEXT("NetPose"))
		{
			const FStructProperty* Sp = CastField<FStructProperty>(Pr);
			if (!Sp) { continue; }
			const void* A = Sp->ContainerPtrToValuePtr<void>(Of, RR.Index);
			const void* B = Sp->ContainerPtrToValuePtr<void>(D, RR.Index);
			for (TFieldIterator<FProperty> Fi(Sp->Struct); Fi; ++Fi)
			{
				const FString Sub = FString::Printf(TEXT("NetPose.%s"), *Fi->GetName());
				if (Fi->GetName() == TEXT("Pos") || Fi->GetName() == TEXT("Yaw") || Fi->GetName() == TEXT("Vel")) { Skipped.AddUnique(Sub); continue; }
				const bool bMv = IsMoveField(Sub);
				if (bMv) { ++NMove; } else { ++NId; }
				if (!Same(*Fi, A, B, 0)) { (bMv ? DiffMove : DiffId).Add(Sub); }
			}
			continue;
		}
		const bool bMv = IsMoveField(Nm);
		if (bMv) { ++NMove; } else { ++NId; }
		if (!Same(Pr, Of, D, RR.Index)) { (bMv ? DiffMove : DiffId).Add(Full); }
	}
	if (bQuiet) { if (OutDiff) { *OutDiff = DiffId; } return; }   // 🔴 監査 段 6 B-1: 送る直前の毎回りの比べ（集計は呼ぶ側）
	++DecoyRepChecked;
	DecoyRepIdDiff += DiffId.Num();
	UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-REP] t=%.2f 分身 %s（元 %s・%s・ロール %d）: 比べた欄 名札 %d・動き %d（持ち主だけ・再生だけで除いた %d・位置などで除いた %s）｜ 違う名札の欄 %d: %s ｜ 違う動きの欄 %d: %s ｜ 速さの倍率 本物 %.2f・分身 %.2f"),
	       MatchT(), *D->GetName(), *Of->GetName(), Of->IsPlayerControlled() ? TEXT("人") : TEXT("bot"), Of->RoleIdx, NId, NMove, NSkip, *FString::Join(Skipped, TEXT("・")),
	       DiffId.Num(), DiffId.Num() ? *FString::Join(DiffId, TEXT("・")) : TEXT("—"), DiffMove.Num(), DiffMove.Num() ? *FString::Join(DiffMove, TEXT("・")) : TEXT("—"),
	       Of->Move ? Of->Move->SpeedK : -1.f, D->Move ? D->Move->SpeedK : -1.f);   // 🔴 B-1 (f): ミラージュの分身は本物と同じ × 1.25（速さは複製の欄でなく動きで見える）
}

// 試しの口 xgear.CCRigDroneHuman <秒>（tune4 の 2 つ目の追記・網の監査 g の N-13 = 形 A でドローンに狙われた本人の知らせが届く証拠）:
//   試合の秒 N から 15 秒ごとに、人の機体の敵のオペレーターの bot が人の機体へ追尾ドローンを出す（スキルのドローンと同じ欄 = Team・Owner0・Target・HP）
FORCENOINLINE void UXGearCCRules::RigDroneTick()
{
	const float Sec = XGearCCCfg::RigDroneHumanSec();
	if (Sec <= 0.f || !InPlay()) { return; }
	const float T = MatchT();
	if (T < Sec || T < RigDroneNextT) { return; }
	RigDroneNextT = T + 15.f;
	UWorld* W = GetWorld();
	AXGearCCPawn* Hu = nullptr;
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->IsPlayerControlled() && !It->bDead && !It->bIsDecoy) { Hu = *It; break; } }
	AXGearCCPawn* Op = nullptr;
	if (Hu) { for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bDead && !It->bIsDecoy && It->RoleIdx == 3 && It->Team != Hu->Team) { Op = *It; break; } } }
	if (!Hu || !Op) { UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] t=%.2f ドローンを人の機体へ: %s"), T, !Hu ? TEXT("人の機体が居ない") : TEXT("敵のオペレーターの bot が居ない")); return; }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AXGearCCDrone* Dr = W->SpawnActor<AXGearCCDrone>(AXGearCCDrone::StaticClass(), Op->GetActorLocation() + FVector(0.f, 0.f, 200.f), FRotator::ZeroRotator, SP))
	{
		Dr->Team = int8(Op->Team);
		Dr->Owner0 = Op;
		Dr->Target = Hu;
		Dr->HP = XGearCC::Skill::DroneHP;
		Drones.Add(Dr);
		++DronesSent;
		UE_LOG(LogTemp, Warning, TEXT("[CC-RIG] t=%.2f ドローンを人の機体へ（%s → %s・%.1f m）"), T, *Op->GetName(), *Hu->GetName(), float(FVector::Dist(Op->GetActorLocation(), Hu->GetActorLocation())) / 100.f);
	}
}

void UXGearCCRules::PopDecoy(AXGearCCPawn* Decoy, AXGearCCPawn* By)
{
	if (!Decoy || !Decoy->bIsDecoy || Decoy->IsActorBeingDestroyed()) { return; }
	++DecoysPopped;
	if (By) { MarkFor(Decoy->Team, By, Skill::CloneMarkSec); }   // 撃った敵に 3 秒の印（分身の側のチームに見える）
	// 🔴 docs/78 §5z-26（tune4 の 2 つ目の追記）+ 網の監査 f D-1: 分身を割った本人への知らせ（持ち主だけの NetSkill.MisfireSeq へ写す）= 割った本人から分身へ見通しが在った時か、
	//    本人のチームの印が付いた分身だけ（見ていれば元から読める事だけ = 爆風・ドローン・衛星攻撃で見えない所の分身を割っても知らせない）。割れ方は問わない（全部この関数を通る）
	if (By && !By->bIsDecoy && XGearCCCfg::RoleMisfire())
	{
		const AXGearCCTeamState* Tb = TeamSt[FMath::Clamp(int32(By->Team), 0, 1)].Get();
		const bool bLos = !By->bDead && HasLos(GetWorld(), By, Decoy), bMark = !By->bDead && Tb && Tb->IsMarked(Decoy, Now());   // 監査 g 軽-g1: 倒れた本人は見ていない（飛んでいる弾・前触れの間の衛星攻撃）
		static int32 NMfCount = 0, NMfCd = 0, NMfSkip = 0;
		if (!bLos && !bMark) { ++NMfSkip; }
		else if (Now() < By->MisfireNextT) { ++NMfCd; }
		else { ++By->MisfireN; By->MisfireNextT = Now() + XGearCCCfg::RoleMisfireCd(); ++NMfCount; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-NET] t=%.2f 分身を割った本人 %s: %s（見通し %d・印 %d）｜ 累計 知らせた %d・間隔の内 %d・見えない割れ方で見送った %d"), MatchT(), *By->GetName(),
		       (!bLos && !bMark) ? TEXT("見送った") : TEXT("数えた"), bLos ? 1 : 0, bMark ? 1 : 0, NMfCount, NMfCd, NMfSkip);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身が割れた（%s の分身 ← %s）"), MatchT(), Decoy->DecoyOf.IsValid() ? *Decoy->DecoyOf->GetName() : TEXT("?"), By ? *By->GetName() : TEXT("—"));
	Decoy->Destroy();
	LogDecoyRepSend(TEXT("分身が割れた"));
}

// 🔴 監査 段 6 B-1: 規則の回りの終わり（成績・制圧が進んだ後 = 送る直前）に、生きている分身を毎回り比べる
void UXGearCCRules::AuditDecoyRepSend()
{
	for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
	{
		AXGearCCPawn* D = Dw.Get();
		AXGearCCPawn* Of = D ? D->DecoyOf.Get() : nullptr;
		if (!D || !Of || D->IsActorBeingDestroyed() || Now() - D->DecoyBornAt < 0.3f) { continue; }
		TArray<FString> Df;
		CompareDecoyRep(D, Of, true, &Df);
		++DecoyRepSendN;
		for (const FString& N : Df) { DecoyRepSendDiff.FindOrAdd(N) += 1; }
	}
}

void UXGearCCRules::LogDecoyRepSend(const TCHAR* Why)
{
	if (DecoyRepSendN == 0) { return; }
	FString Rows;
	for (const TPair<FString, int32>& Kv : DecoyRepSendDiff) { Rows += FString::Printf(TEXT("%s%s=%d"), Rows.IsEmpty() ? TEXT("") : TEXT("・"), *Kv.Key, Kv.Value); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-REP] 送る直前（毎回り）%s: 比べた回数 %d・名札の欄の違い = %s"), Why, DecoyRepSendN, Rows.IsEmpty() ? TEXT("—") : *Rows);
}

// 🔴 docs/78 §5z-15・§5z-16（ビット 16）: 分身の動きと射撃。全部サーバーの決め（配る物は前と同じ = 姿と「撃った」の出来事だけ = 敵から見て本物と同じ）
//    動き = 本体の入力を写す（スロットル・ブレーキ・ブースト）+ 舵 = 本体の向きの変わる速さ + 分身ごとの偏り
//    撃つ = 自チームに見えている敵（味方だけの器 Spotted = 地図に出ている敵と同じ）のうち、この分身から見通しが通り射程の内でいちばん近い機体を自分で狙う。
//         🔴 見えていない敵は狙わない = 分身の向きで隠れた敵の位置を教えない。乱数は使わない（揺れ = 時刻と機体の番号の波）
void UXGearCCRules::DecoyAct(AXGearCCPawn* D, AXGearCCPawn* Of, float Dt)
{
	if (!D || !Of || !D->Move || !Of->Move || D->bDead) { return; }
	const bool bPatrol = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
	if (bPatrol)
	{
		// 🔴 docs/78 §5z-17（Ric「分身も動く・本体とは別の方向へ進み、近くの敵に自動で攻撃 = 巡回発見型」）: 自分で進む。的（自チームに見えている敵だけ）が在れば寄り、近ければ周りを回る。
		//    的が無い時 = 進みたい向きへ進み、前に壁・崖・落とし口が在れば向きを変える。乱数は使わない
		const FVector Dl = D->GetActorLocation();
		float Want = D->DecoyHeading, ThrP = 1.f;
		AXGearCCPawn* Tp = D->DecoyTarget.Get();
		const bool bTg = Tp && !Tp->bDead && !Tp->IsActorBeingDestroyed();
		if (bTg)
		{
			const FVector To = Tp->GetActorLocation() - Dl;
			const float Br = FMath::RadiansToDegrees(FMath::Atan2(float(To.Y), float(To.X)));
			const FWeapon& Wp = XGearCCCfg::WeaponOf(FMath::Clamp(Of->RoleIdx, 0, RoleCount() - 1), RTune);
			if (float(To.Size2D()) > Wp.RangeM * 100.f * Tune::PatrolNearK) { Want = Br; }
			else { Want = FRotator::NormalizeAxis(Br + D->DecoySide * Tune::PatrolOrbitDeg); ThrP = 0.7f; }
			D->DecoyHeading = Want;   // 的を失ったら、その向きのまま巡回へ戻る
		}
		else
		{
			D->DecoyProbeT -= Dt;
			if (D->DecoyProbeT <= 0.f)
			{
				D->DecoyProbeT = Tune::PatrolProbeSec;
				if (DecoyPathBlocked(D, D->DecoyHeading))
				{
					D->DecoyHeading = FRotator::NormalizeAxis(D->DecoyHeading + D->DecoySide * Tune::PatrolTurnDeg);
					++D->DecoyTurnN; ++TunePatrolTurns;
					if ((D->DecoyTurnN % 4) == 3) { D->DecoySide = -D->DecoySide; }   // 同じ側へ 3 回 曲がっても塞がっている = 逆へ
				}
				else { D->DecoyTurnN = 0; }
				Want = D->DecoyHeading;
			}
		}
		const float Dy = FMath::FindDeltaAngleDegrees(float(D->GetActorRotation().Yaw), Want);
		if (FMath::Abs(Dy) > 70.f) { ThrP = FMath::Min(ThrP, 0.45f); }
		if (Of->Move->MoveKind == 1 && GXGearCCDecoyIntent != 0)
		{
			// 🔴 tune9 段 2（docs/78 §5z-36 の 3 (c)・R1）: 型 1 = 本体の今の意図に合わせる（本体が W も Space も押していない = 牛歩・Ctrl = ブレーキ）。向きは分身の巡回のまま
			float ThrO = 0.f; bool bBrkO = false; CCOwnerIntent(Of, ThrO, bBrkO);   // 🔴 段 2（形 A）: 遠くのクライアントは使った最後の入力
			const bool bGo = ThrO > 0.05f || (GXGearCCDecoyIntent == 2 && Of->Move->bBoosting);   // 🔴 監査 s2b ④: 本体が Space だけ = 分身も Space だけ（前 = W + Space = 加速が速い）
			const bool bBack = GXGearCCDecoyBack != 0 && ThrO < -0.05f;   // 🔴 段 E（Ric 2026-12-14）: 本体が S = 分身も同じ強さで後退（舵 0 = まっすぐ下がる）
			D->SetDrive(bBack ? ThrO : (bGo ? ThrP : 0.f), bBack ? 0.f : FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), bBrkO, Of->Move->bBoosting);
		}
		else
		{
		D->SetDrive(ThrP, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), false, Of->Move->bBoosting);
		}   // 🔴 監査 4 破-3: 点火 = 本体で効いている点火の写し（巡回の間 点火しないと、全員に届く点火の旗で本物と分かる）
		TunePatrolM += double(FMath::Abs(D->Move->FwdSpeedMps) * Dt);
#if !UE_BUILD_SHIPPING
		if (GXGearCCDecoyLog != 0)   // 🔴 tune9 段 2 の計器（診断だけ）: 本体と分身の速さ = 見分けがつくか
		{
			static TMap<TWeakObjectPtr<AXGearCCPawn>, double> LogAt;
			const double Tn = GetWorld()->GetTimeSeconds();
			double& La = LogAt.FindOrAdd(D);
			if (Tn - La >= 0.5 || Tn < La)
			{
				La = Tn;
				const AXGearCCGameState* GSd = AXGearCCGameState::Get(GetWorld());
				float ThrL = 0.f; bool bBrkL = false; CCOwnerIntent(Of, ThrL, bBrkL);
				UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-SPD] gt=%.2f %s 本体 %.2f m/s（W %.2f・Space %d・Ctrl %d = 分身が読む本体の意図）分身 %s %.2f m/s（型 %d・口 %d）"), GSd ? GSd->Elapsed() : 0.f, *Of->NameTag, Of->Move->FwdSpeedMps, ThrL, Of->Move->bBoosting ? 1 : 0, bBrkL ? 1 : 0,
				       *D->GetName(), D->Move->FwdSpeedMps, int32(Of->Move->MoveKind), GXGearCCDecoyIntent);
			}
		}
#endif
	}
	else
	{
	float ThrK1 = Of->Move->Throttle; bool bBrkK1 = Of->Move->bBrake; if (Of->Move->MoveKind == 1 || GXGearCCDecoyIntent != 0) { CCOwnerIntent(Of, ThrK1, bBrkK1); }   // 🔴 段 2（形 A）: 遠くのクライアントは使った入力。🔴 監査 s2b O-1: 型 0 の写す分身も（口 0 = 型 0 は前の欄・スタンドアロンは欄と同じ値）
	const float Thr = (Of->Move->MoveKind == 1) ? ThrK1 : ((FMath::Abs(ThrK1) > 0.05f) ? ThrK1 : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));   // 🔴 tune9 段 1（監査 e-5・N-10）: 型 1 = そのまま写す（牛歩は運動の中 = 0.4 に替えると分身が本体を追い越して本物が読める）
	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), bBrkK1, Of->Move->bBoosting);
	}   // 🔴 監査 1 破-3 (b): 鍵でなく、本体で効いている点火を写す（本体の計器が空なら分身も点火しない）
	const int32 WI = FMath::Clamp(Of->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = XGearCCCfg::WeaponOf(WI, RTune);
	D->DecoyPickT -= Dt;
	if (D->DecoyPickT <= 0.f)
	{
		D->DecoyPickT = Tune::ClonePickSec;
		AXGearCCPawn* Best = nullptr;
		float BestD = W.RangeM * 100.f;
		if (const AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(Of->Team, 0, 1)].Get())
		{
			for (const TObjectPtr<AXGearCCPawn>& Cp : Ts->Spotted)
			{
				AXGearCCPawn* C = Cp.Get();
				if (!C || C->bDead || C->IsActorBeingDestroyed() || !CanHarm(Of, C)) { continue; }
				const float Dd = float(FVector::Dist(EyeOf(C), EyeOf(D)));
				if (Dd >= BestD || !HasLos(GetWorld(), D, C)) { continue; }
				Best = C; BestD = Dd;
			}
		}
		if (Best != D->DecoyTarget.Get()) { D->DecoyTarget = Best; D->DecoySeenT = 0.f; if (Best) { ++TuneCloneTargets; } }
	}
	AXGearCCPawn* Tg = D->DecoyTarget.Get();
	if (!Tg || Tg->bDead || Tg->IsActorBeingDestroyed())
	{
		D->DecoyTarget = nullptr;
		D->DecoyFireCredit = FMath::Min(D->DecoyFireCredit + Dt, W.Interval);
		return;
	}
	D->DecoySeenT += Dt;
	const FVector From = EyeOf(D);
	const float Dist0 = float(FVector::Dist(EyeOf(Tg), From));
	const FVector Vel = Tg->Move ? FVector(Tg->Move->Velocity) : FVector::ZeroVector;
	const FVector Aim = EyeOf(Tg) + Vel * (Dist0 / FMath::Max(W.SpeedMps * 100.f, 1.f) * Tune::CloneLeadK);
	FRotator Want = (Aim - From).Rotation();
	const float Ph = Now() * 2.3f + float(XGearCCDetNum(D) % 97);
	Want.Yaw += Tune::CloneAimNoiseDeg * FMath::Sin(Ph);
	Want.Pitch += 0.5f * Tune::CloneAimNoiseDeg * FMath::Sin(Ph * 1.37f);
	D->DecoyAimYaw = FMath::FixedTurn(D->DecoyAimYaw, float(Want.Yaw), Tune::CloneAimDps * Dt);
	D->DecoyAimPitch = FMath::FInterpConstantTo(D->DecoyAimPitch, float(Want.Pitch), Dt, Tune::CloneAimDps);
	const float Off = FMath::Abs(FRotator::NormalizeAxis(float(Want.Yaw) - D->DecoyAimYaw));
	const float Tol = FMath::Max(2.5f, FMath::RadiansToDegrees(FMath::Atan(220.f / FMath::Max(Dist0, 1.f))) + Tune::CloneAimNoiseDeg);
	const bool bCanFire = D->DecoySeenT >= Tune::CloneSeeSec && Off <= Tol && Dist0 <= W.RangeM * 100.f && !D->InOwnBaseZone();
	D->DecoyFireCredit = bCanFire ? (D->DecoyFireCredit + Dt) : FMath::Min(D->DecoyFireCredit + Dt, W.Interval);
	if (!bCanFire || D->DecoyFireCredit < W.Interval) { return; }
	D->DecoyFireCredit -= W.Interval;
	const FRotator Bd(D->DecoyAimPitch, D->DecoyAimYaw, 0.f);
	const FVector Od = D->MuzzleWorld(Bd.Vector());
	if (D->MuzzleBlocked(Od)) { return; }
	const float K = XGearCCCfg::CloneShotKOf(RTune, D->bDecoyUlt);   // 🔴 tune2
	D->LastFireT = Now();
	for (int32 i = 0; i < W.Count; ++i)
	{
		FProj Pr;
		Pr.Owner = Of;
		Pr.Team = Of->Team;
		Pr.Weapon = WI;
		Pr.Pos = Od;
		Pr.Dir = PelletDir(W, i, Bd);
		Pr.Dir0 = Pr.Dir;
		Pr.DmgK = K;
		Pr.bNoRewind = true;
		Projs.Add(Pr);
		++CloneShots; ++TuneCloneAutoShots;
	}
	D->MultiFire(Od, Bd.Vector(), uint8(WI));
}

// 🔴 docs/78 §5z-17: 巡回する分身の前（PatrolProbeM）に、船体が当たる物・床の無い所・落とし口が在るか。船体そのものを掃く = 運動が止まる物と同じ物で止まる
bool UXGearCCRules::DecoyPathBlocked(const AXGearCCPawn* D, float YawDeg) const
{
	UWorld* W = GetWorld();
	if (!W || !D || !D->Hull) { return false; }
	const FVector Dir = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector A = D->GetActorLocation();
	FComponentQueryParams Cq(SCENE_QUERY_STAT(XGearCCPatrolSweep), D);
	TArray<FHitResult> Hits;
	if (W->ComponentSweepMulti(Hits, D->Hull, A + FVector(0.f, 0.f, 10.f), A + FVector(0.f, 0.f, 10.f) + Dir * (Tune::PatrolProbeM * 100.f), FRotator(0.f, YawDeg, 0.f).Quaternion(), Cq))
	{
		for (const FHitResult& H : Hits) { if (H.bBlockingHit && FMath::Abs(H.ImpactNormal.Z) < 0.7f) { return true; } }
	}
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCPatrolFloor), false, D);
	FHitResult Hf;
	const FVector F = A + Dir * (Tune::PatrolProbeM * 60.f);
	if (!W->LineTraceSingleByObjectType(Hf, F + FVector(0.f, 0.f, 150.f), F - FVector(0.f, 0.f, 450.f), Obj, Q) || Hf.ImpactNormal.Z < 0.6f) { return true; }
	if (XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(F), 1.f) >= 0 || XGearCCExt::InBridgeFall(FVector2D(F.X, F.Y), 300.f)) { return true; }
	return false;
}

// 🔴 docs/78 §5z-17: 分身の生まれる場所 = 床が本体の床と同じ高さ（± 1.5 m）で平ら・船体が盤面の物に重ならない（機体どうしは数えない）・本体との間に壁が無い・落とし口の上でない
bool UXGearCCRules::DecoySpotOk(const AXGearCCPawn* Of, const FVector& Loc) const
{
	UWorld* W = GetWorld();
	if (!W || !Of) { return true; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCDecoySpot), false, Of);
	FHitResult H0, H1;
	const FVector L0 = Of->GetActorLocation();
	if (!W->LineTraceSingleByObjectType(H0, L0 + FVector(0.f, 0.f, 50.f), L0 - FVector(0.f, 0.f, 600.f), Obj, Q)) { return true; }   // 本体の下に床が無い（落下中）= 確かめない
	if (!W->LineTraceSingleByObjectType(H1, Loc + FVector(0.f, 0.f, 50.f), Loc - FVector(0.f, 0.f, 600.f), Obj, Q) || H1.ImpactNormal.Z < 0.7f) { return false; }
	if (FMath::Abs(float(H1.ImpactPoint.Z - H0.ImpactPoint.Z)) > 150.f) { return false; }
	if (Of->Hull)
	{
		TArray<FOverlapResult> Ov;
		FComponentQueryParams Cq(SCENE_QUERY_STAT(XGearCCDecoySpotOv), Of);
		if (W->ComponentOverlapMulti(Ov, Of->Hull, Loc, Of->Hull->GetComponentQuat(), Cq))
		{
			for (const FOverlapResult& O : Ov) { if (O.bBlockingHit && !Cast<AXGearCCPawn>(O.GetActor())) { return false; } }
		}
	}
	if (W->LineTraceSingleByObjectType(H1, L0, Loc, Obj, Q)) { return false; }
	if (XGearCCExt::HatchAt(UXGearCCBoard::WorldToMap(Loc), 1.f) >= 0) { return false; }
	return true;
}

void UXGearCCRules::EndDecoysOf(const AXGearCCPawn* Of)
{
	for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == Of) { D->DecoyEndTime = 0.f; } } }
}

void UXGearCCRules::TickDecoys()
{
	for (int32 i = DecoyList.Num() - 1; i >= 0; --i)
	{
		AXGearCCPawn* D = DecoyList[i].Get();
		if (!D || D->IsActorBeingDestroyed()) { DecoyList.RemoveAt(i); continue; }
		AXGearCCPawn* Of = D->DecoyOf.Get();
		if (Now() >= D->DecoyEndTime || !Of || Of->bDead)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身が消えた（%s）"), MatchT(), (Now() >= D->DecoyEndTime) ? TEXT("時間") : TEXT("本体が倒れた"));
			D->Destroy();
			DecoyList.RemoveAt(i);
			LogDecoyRepSend(TEXT("分身が消えた"));
			LogDecoyTab(TEXT("分身が消えた"));
		}
		else
		{
			if (!D->bDecoyRepChecked && Now() - D->DecoyBornAt >= 0.3f) { D->bDecoyRepChecked = true; CompareDecoyRep(D, Of); }
			if ((RTune & 16) != 0) { DecoyAct(D, Of, GetWorld()->GetDeltaSeconds()); }   // 🔴 docs/78 §5z-15: 真似る・自律で撃つ
		}   // 出て 0.3 秒後（姿の欄が埋まった後）に 1 回
	}
	// 味方に見える分身の一覧（味方だけに配る器）
	for (int32 t = 0; t < 2; ++t)
	{
		AXGearCCTeamState* Ts = TeamSt[t].Get();
		if (!Ts) { continue; }
		TArray<TObjectPtr<AXGearCCPawn>> Cur;
		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->Team == t) { Cur.Add(Dw.Get()); } }
		if (Cur != Ts->Decoys) { Ts->Decoys = Cur; }
	}
}

void UXGearCCRules::TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)
{
	UWorld* W = GetWorld();
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	// ---- Q ★ 影分身: 2 体（1 体は直進・1 体は舵を切る）・6 秒 ----
	if (bCan && (Edge & 1) != 0)
	{
		if (Now() < K.CloneReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身 %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.CloneReadyAt - Now()); }
		else
		{
			const float Sg = (P->Move->Steer >= 0.f) ? -1.f : 1.f;   // 本体の舵と反対へ
			SpawnDecoy(P, 0.f, 3.f);
			SpawnDecoy(P, Sg * Skill::CloneSteer, -3.f);
			K.CloneReadyAt = Now() + XGearCCCfg::CloneCdSecOf(RTune);   // 🔴 tune3: 16 → 12 秒（口が切 = 前の定数）
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 影分身 %s（2 体・%.0f 秒）"), T, *P->GetName(), Skill::CloneSec);
			P->NetSkill.UseQ += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
	// ---- E ジャミングパルス: r 16 m の敵に 3 秒の封印 ----
	if (bCan && (Edge & 2) != 0)
	{
		if (Now() < K.PulseReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ジャミングパルス %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.PulseReadyAt - Now()); }
		else
		{
			int32 N = 0;
			const FVector Here = P->GetActorLocation();
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				AXGearCCPawn* E = *It;
				if (E != P && !E->bDead && E->Team == P->Team && FMath::Abs(float((E->GetActorLocation() - Here).Z)) <= 600.f && FVector::Dist2D(E->GetActorLocation(), Here) <= Skill::PulseRM * 100.f) { ++FFSkillAlly; }   // 🔴 [CC-FF] 範囲の内の味方（証人）
				if (E == P || E->bDead || !CanHarm(P, E)) { continue; }
				const FVector To = E->GetActorLocation() - Here;
				if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::PulseRM * 100.f) { continue; }
				if (E->bIsDecoy && GXGearCCDecoyTell == 2) { continue; }   // 陰性対照（xgear.CCDecoyTell 2）: 直す前の作り = 分身を飛ばす
				E->Sk.SilenceT = Skill::PulseSec;
				if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（陰性対照のときだけ）
				if (E->bIsDecoy) { continue; }   // 🔴 監査 B-1 (e): 分身にも封印の旗（効くのは旗だけ = スキルは無い）。ドローンと数には入れない
				for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { if (Dw.IsValid() && Dw->Owner0.Get() == E) { Dw->Destroy(); } }   // 出しているドローンが消える
				++N; ++Silenced;
			}
			K.PulseReadyAt = Now() + Skill::PulseCdSec;
			FXGearCCField Fd;
			Fd.Pos = Here;
			Fd.R = Skill::PulseRM;
			Fd.EndTime = Now() + 0.45f;
			Fd.Kind = 5;
			Fd.Team = int8(P->Team);
			GS->Fields.Add(Fd);
			FieldOwners.Add(P);
			FieldHP.Add(0.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ジャミングパルス %s（r %.0f m・敵 %d 機に %.0f 秒の封印）"), T, *P->GetName(), Skill::PulseRM, N, Skill::PulseSec);
			P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）
			// 🔴 docs/78 §5z-4 ③（Ric 2026-11-28）: 右クリックの透明の間に E が出た = 透明が解ける（撃った時と同じ形 = 離して押し直すまで入らない・待ちの 3 秒は付けない）。
			//    ミラージュの透明（MirageCloakUntil の間）は解けない = 全員に見える欄 AltBits は立ったまま。再使用の待ちで出なかった E では解けない（この枝に来ない）
			if ((R5t & 32) != 0 && K.bCloakOn)
			{
				K.bCloakOn = false; K.bAltOn = false; K.bAltNeedRelease = true;
				++K.CloakBreaksPulse; ++CloakPulseBreaks;
				{ const float Ul = XGearCCCfg::AltP(TEXT("CloakUseLockSec"), Alt::CloakUseLockSec); if (Ul > 0.f) { K.CloakLockUntil = FMath::Max(K.CloakLockUntil, Now() + Ul); } }
				if (Now() >= K.MirageCloakUntil) { P->AltBits &= ~uint8(1); }
				if (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明 切（E を使った）%s"), T, *P->GetName(), Now() < K.MirageCloakUntil ? TEXT("・ミラージュの透明は残る") : TEXT("")); }
			}
			else if (K.bCloakOn && PulseKeepLogN < 40) { ++PulseKeepLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明のまま E を使った（xgear.CC5t のビット 32 が切 = 解けない）"), T, *P->GetName()); }
			else if (!K.bCloakOn && Now() < K.MirageCloakUntil && PulseKeepLogN < 40) { ++PulseKeepLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s ミラージュの透明の間に E を使った（解けない）"), T, *P->GetName()); }
		}
	}
	// ---- 🔴 docs/78 §5t: F ミラージュ（作り替え）= 味方は分身しない・本体の分身 6 体・本体は一定時間 加速して透明（この透明はダメージでも解けない）----
	if ((R5t & 2) != 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		K.Ult = 0.f;
		const float Ms = XGearCCCfg::AltP(TEXT("MirageSec"), Alt::MirageSec);
		K.MirageUntil = Now() + Ms;                 // 速さ（分身にも写す = 先に書く）
		K.MirageK = XGearCCCfg::AltP(TEXT("MirageSpeedK"), Alt::MirageSpeedK);
		K.MirageCloakUntil = Now() + Ms;
		const int32 Nc = FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("MirageClones"), float(Alt::MirageClones))), 0, 8);
		for (int32 i = 0; i < Nc; ++i)
		{
			const float Sg = (i % 2 == 0) ? 1.f : -1.f;
			const float Rk = float(i / 2);
			if (AXGearCCPawn* Du = SpawnDecoy(P, Sg * Skill::CloneSteer * (0.20f + 0.35f * Rk), Sg * (3.f + 2.5f * Rk))) { Du->bDecoyUlt = true; }   // 左右へ広がる扇（舵も外へ）
		}
		++MirageCasts;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ミラージュ %s（本体の分身 %d 体・%.1f 秒 透明・速さ × %.2f）"), T, *P->GetName(), Nc, Ms, K.MirageK);
		P->NetSkill.UseF += 1;
	}
	// ---- F ミラージュ（奥の手）: 30 m 以内の味方（自分も）に分身 1 体ずつ + 3 秒 速さ × 1.25 ----
	else if ((R5t & 2) == 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		K.Ult = 0.f;
		int32 N = 0;
		TArray<AXGearCCPawn*> Allies;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && !It->bIsDecoy && It->Team == P->Team && FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) <= Skill::MirageRM * 100.f) { Allies.Add(*It); } }
		for (AXGearCCPawn* Al : Allies)
		{
			Al->Sk.MirageUntil = Now() + Skill::MirageSec;   // 🔴 監査 B-1 (f): 速さを先に書く = 分身の写しに入る（分身も × 1.25）
			SpawnDecoy(Al, Skill::CloneSteer, 3.f);
			++N;
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ミラージュ %s（味方 %d 機に分身 1 体ずつ + %.0f 秒 速さ × %.2f）"), T, *P->GetName(), N, Skill::MirageSec, Skill::MirageSpeedK);
		P->NetSkill.UseF += 1;   // 🔴 段 6: 使った（手元の音）
	}
}

// ════ 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ（サーバー）════
//   EN = Sk.EN（サポートのビームと同じ財布・1.5 秒使わないと 12 /s で戻る）。オペレーターの飛行は運動の FlyEN のまま（Ric「今のまま」）。
//   押している間の技（スコープ・バリア・透明）: EN が 0 = 切れて、離して押し直すまで入らない。封印 = 始めるのだけ止める（飛行と同じ）・麻痺・撃破・動けない = 止める。
//   サポートの道 = 押した瞬間に一定の EN（足りなければ出ない）。
void UXGearCCRules::TickAlt(AXGearCCPawn* P, float Dt, bool bCan, bool bCanCont, uint8 Edge)
{
	FXGearCCSkillState& K = P->Sk;
	const int32 Ri = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const float T = MatchT();
	const bool bHeld = P->Move->bSkillAlt || (Edge & 8) != 0;
	if (!P->Move->bSkillAlt && (Edge & 8) == 0) { K.bAltNeedRelease = false; }
	const bool bWas = K.bAltOn;
	K.bAltOn = false;
	auto LogAlt = [&](const TCHAR* What)
	{
		if (AltLogN >= 600) { return; }
		++AltLogN;
		UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s %s ｜ EN %.0f"), T, *P->GetName(), What, K.EN);
	};
	if (Ri == 3) { return; }   // オペレーター = 飛行（運動の刻みの中・今のまま）
	if (Ri == 2)
	{
		if ((RTune & 32) != 0) { return; }   // 🔴 docs/78 §5z-15: 右クリック = リペアビーム（TickSupport が持つ）= 道は出ない
		// ---- サポート: マジックディメンション（追い風の道）= 押した瞬間 ----
		if ((Edge & 8) == 0) { return; }
		const float Cost = XGearCCCfg::AltP(TEXT("RoadEnCost"), Alt::RoadEnCost);
		if (!bCan) { LogAlt(TEXT("道 → 出せない（封印・麻痺）")); return; }
		if (Now() < K.RoadReadyAt) { return; }
		if (K.EN < Cost) { ++RoadsNoEn; LogAlt(TEXT("道 → 出せない（EN が足りない）")); return; }
		// 自分の前の道を消す（1 人 1 本）
		for (int32 i = GS->Fields.Num() - 1; i >= 0; --i) { if (GS->Fields[i].Kind == 6 && FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == P) { RemoveField(i); } }
		K.EN = FMath::Max(0.f, K.EN - Cost);
		K.ENIdleT = 0.f;
		K.RoadReadyAt = Now() + XGearCCCfg::AltP(TEXT("RoadCdSec"), Alt::RoadCdSec);
		FXGearCCField Fd;
		Fd.Pos = P->GetActorLocation();
		Fd.Yaw = P->Move->SkAimYawDeg;
		Fd.Len = XGearCCCfg::AltP(TEXT("RoadLenM"), Alt::RoadLenM);
		Fd.R = XGearCCCfg::AltP(TEXT("RoadHalfWM"), Alt::RoadHalfWM);
		Fd.StartTime = Now() + XGearCCCfg::AltP(TEXT("RoadDelaySec"), Alt::RoadDelaySec);
		Fd.EndTime = Fd.StartTime + XGearCCCfg::AltP(TEXT("RoadSec"), Alt::RoadSec);
		Fd.Kind = 6;
		Fd.Team = int8(P->Team);
		Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("RoadAllyK"), Alt::RoadAllyK) * 100.f), 1, 250));
		Fd.FoePct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("RoadFoeK"), Alt::RoadFoeK) * 100.f), 1, 250));
		GS->Fields.Add(Fd);
		GS->ForceNetUpdate();   // 🔴 監査 β §5t 判-4: すぐ配る（GameState は 10 /s = 効き始めの 0.25 秒より遅れて届くことがあった）
		FieldOwners.Add(P);
		FieldHP.Add(0.f);
		++RoadsMade; ++AltStarts[2];
		P->NetSkill.UseAlt += 1;
		LogAlt(*FString::Printf(TEXT("マジックディメンション（道 %.0f m × 幅 %.0f m・向き %.0f°・%.1f 秒後から %.0f 秒・味方 × %.2f・敵 × %.2f）"), Fd.Len, Fd.R * 2.f, Fd.Yaw, Fd.StartTime - Now(), Fd.EndTime - Fd.StartTime, Fd.AllyPct / 100.f, Fd.FoePct / 100.f));
		return;
	}
	// ---- 押している間の技（アサルト スコープ・ディフェンダー バリア・ジャマー 透明）----
	const float Rate = (Ri == 0) ? XGearCCCfg::AltP(TEXT("ScopeEnPerSec"), Alt::ScopeEnPerSec) : ((Ri == 1) ? XGearCCCfg::AltP(TEXT("BarrierEnPerSec"), Alt::BarrierEnPerSec) : XGearCCCfg::AltP(TEXT("CloakEnPerSec"), Alt::CloakEnPerSec));
	const bool bLocked = (Ri == 4) && Now() < K.CloakLockUntil;
	const bool bMirAlt = (RTune & 16) != 0 && Ri == 4 && Now() < K.MirageCloakUntil;   // 🔴 監査 1: 奥の手の間は右クリックの透明を入れない（もう透明・EN も減らさない）= 手元の射撃の止め（AltBits & 1 かつ AltOn 0）がサーバーと合う
	const bool bOk = bWas ? bCanCont : bCan;
	static const TCHAR* Nm[5] = { TEXT("スコープ"), TEXT("バリア"), TEXT("道"), TEXT("飛行"), TEXT("透明") };
	if (bHeld && !K.bAltNeedRelease && bOk && K.EN > 0.f && !bLocked && !bMirAlt)
	{
		K.bAltOn = true;
		K.EN = FMath::Max(0.f, K.EN - Rate * Dt);
		K.ENIdleT = 0.f;
		K.AltOnSec += Dt;
		AltSec[Ri] += Dt;
		if (!bWas) { ++AltStarts[Ri]; P->NetSkill.UseAlt += 1; if (Ri == 4) { ++K.CloakStarts; } LogAlt(*FString::Printf(TEXT("%s 入"), Nm[Ri])); }
		if (K.EN <= 0.f) { K.bAltNeedRelease = true; }
	}
	else if (bWas)
	{
		LogAlt(*FString::Printf(TEXT("%s 切（%s）"), Nm[Ri], !bHeld ? TEXT("離した") : (K.EN <= 0.f ? TEXT("EN 切れ") : (!bOk ? TEXT("麻痺・撃破・動けない") : TEXT("透明になれない")))));
	}
	else if (bHeld && (Edge & 8) != 0 && bLocked) { LogAlt(TEXT("透明 → なれない（攻撃を受けて 3 秒）")); }
	if (Ri == 4 && Now() < K.MirageCloakUntil && K.bAltOn) { ++TuneMirageAltOnTicks; }   // 計器（監査 1）
	if (Ri == 1) { K.BarrierYaw = P->Move->SkAimYawDeg; }
	if (Ri == 4) { K.bCloakOn = K.bAltOn; }
}

// 🔴 docs/78 §5z-15・§5z-16: 衛星攻撃の対象 = 自チームの印が付いている敵（スキャン・ドローンの張り付き・分身を撃った印）+ 自チームのドローンが追っている敵。
//    敵対の効果の口（CanHarm）を通る = 拠点の安全地帯の中の敵は対象にならない。並びは機体の番号の順（毎回同じ）
void UXGearCCRules::BarrageTargets(const AXGearCCPawn* P, TArray<AXGearCCPawn*>& Out) const
{
	Out.Reset();
	if (!P) { return; }
	if (const AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get())
	{
		for (const FXGearCCMark& M : Ts->Marks)
		{
			AXGearCCPawn* C = M.Target;
			if (C && !C->bDead && Now() < M.EndTime && CanHarm(P, C)) { Out.AddUnique(C); }
		}
	}
	for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones)
	{
		const AXGearCCDrone* D = Dw.Get();
		AXGearCCPawn* C = D ? D->Target.Get() : nullptr;
		if (D && int32(D->Team) == P->Team && C && !C->bDead && CanHarm(P, C) && !(C->IsCloaked() && !Out.Contains(C)))   /* 🔴 監査 1 帰結 2（推し）: 透明で印の無い敵は対象にしない = 予告で位置を出さない（印の付いた敵は上の枝でもう入っている）*/ { Out.AddUnique(C); }
	}
	Out.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return XGearCCDetLess(A, B); });   // 🔴 C-381
}

void UXGearCCRules::StartBarrage(AXGearCCPawn* P)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	if (P->InOwnBaseZone()) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s → 出せない（自陣の拠点の区画の中）"), T, *P->GetName()); return; }
	TArray<AXGearCCPawn*> Tg;
	BarrageTargets(P, Tg);
	if (Tg.Num() == 0)
	{
		++TuneBarrageNoTarget;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s → 使えない（対象が 0 = 印の付いた敵もドローンが追う敵も居ない・たまりは残る %.0f）"), T, *P->GetName(), K.Ult);
		return;
	}
	const bool bEnd = (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime) && XGearCCCfg::OperatorEndgame() != 0;
	K.Ult = 0.f;
	FBarrage B;
	B.Owner = P;
	B.Team = P->Team;
	const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;   // 🔴 docs/78 §5z-17: 衛星攻撃 v2（予告 2 秒・散らす・数を多く）
	B.Left = FMath::Clamp(FMath::RoundToInt(bEnd ? XGearCCCfg::AltP(TEXT("BarrageEndN"), float(bV2 ? Tune::Barrage2EndN : Tune::BarrageEndN)) : XGearCCCfg::AltP(TEXT("BarrageN"), float(bV2 ? Tune::Barrage2N : Tune::BarrageN))), 1, 24);
	B.NextT = Now();
	for (AXGearCCPawn* C : Tg) { B.LastPos.Add(C->GetActorLocation()); }
	Barrages.Add(B);
	++TuneBarrageCasts;
	P->NetSkill.UseF += 1;
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃 %s（対象 %d 機・%d 発・予告 %.1f 秒・間 %.1f 秒%s）"), T, *P->GetName(), Tg.Num(), B.Left,
	       XGearCCCfg::AltP(TEXT("BarrageWindupSec"), bV2 ? Tune::Barrage2WindupSec : Tune::BarrageWindupSec), XGearCCCfg::AltP(TEXT("BarrageGapSec"), bV2 ? Tune::Barrage2GapSec : Tune::BarrageGapSec), bEnd ? TEXT("・終盤") : TEXT(""));
}

// 予告を 0.3 秒おきに 1 つずつ。同じ対象への偶数番（1・3・…発目）= その瞬間の位置 / 奇数番 = 進む向きへ先回り。対象が居なくなったら残りは最後に分かっていた位置へ
void UXGearCCRules::TickBarrages()
{
	if (Barrages.Num() == 0 || !GS) { return; }
	const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;   // 🔴 docs/78 §5z-17
	const float Gap = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageGapSec"), bV2 ? Tune::Barrage2GapSec : Tune::BarrageGapSec), 0.05f), Wind = FMath::Max(XGearCCCfg::AltP(TEXT("BarrageWindupSec"), bV2 ? Tune::Barrage2WindupSec : Tune::BarrageWindupSec), 0.2f);
	const float Rm = XGearCCCfg::AltP(TEXT("BarrageRM"), bV2 ? Tune::Barrage2RM : Tune::BarrageRM), Lead = XGearCCCfg::AltP(TEXT("BarrageLeadSec"), Tune::BarrageLeadSec);
	const float LeadK2 = XGearCCCfg::AltP(TEXT("BarrageLeadK"), Tune::Barrage2LeadK), ScMin = XGearCCCfg::AltP(TEXT("BarrageScMinM"), Tune::Barrage2ScMinM), ScMax = XGearCCCfg::AltP(TEXT("BarrageScMaxM"), Tune::Barrage2ScMaxM);
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCBarrageFloor), false);
	for (int32 i = Barrages.Num() - 1; i >= 0; --i)
	{
		FBarrage& B = Barrages[i];
		AXGearCCPawn* Ow = B.Owner.Get();
		for (int32 Guard = 0; B.Left > 0 && Now() >= B.NextT && Guard < 4; ++Guard)
		{
			TArray<AXGearCCPawn*> Tg;
			if (Ow) { BarrageTargets(Ow, Tg); }
			FVector At = FVector::ZeroVector, Base = FVector::ZeroVector;
			FVector ScC = FVector::ZeroVector; float ScAn = 0.f, ScR = 0.f; bool bScat = false;   // 🔴 docs/78 §5z-17: 散らす点（床が無ければ角と半径を変えて探す）
			const TCHAR* How = TEXT("今の位置");
			if (Tg.Num() > 0)
			{
				AXGearCCPawn* T = Tg[B.Fired % Tg.Num()];
				int32& Cn = B.PerTarget.FindOrAdd((GXGearCCDetSerial != 0 && T->DetSerial != 0) ? uint32(T->DetSerial) : T->GetUniqueID());   // 🔴 C-381（監査 f1 L-f4）: 鍵も試合の番号（通し番号は GC の後で使い回される）
				Base = T->GetActorLocation();
				At = Base;
				if (bV2)
				{
					// 🔴 docs/78 §5z-17: 対象ごとに 今の位置 → 先回り（速度 × 予告の秒）→ 周りに散らす × 2 の順。止まっている対象 = 先回りの番も散らす。乱数は使わない（発の番号の黄金角）
					const FVector V2 = T->Move ? FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) : FVector::ZeroVector;
					const bool bMoving = V2.SizeSquared() > FMath::Square(Tune::Barrage2MoveMps * 100.f);
					const int32 Ph = Cn % 4;
					FVector Ld = V2 * (Wind * LeadK2);
					if (Ld.SizeSquared() > FMath::Square(Tune::Barrage2LeadMaxM * 100.f)) { Ld = Ld.GetSafeNormal() * (Tune::Barrage2LeadMaxM * 100.f); }
					if (Ph == 1 && bMoving) { At += Ld; How = TEXT("先回り"); ++TuneBarrageLead; }
					else if (Ph >= 1)
					{
						const float An = FMath::DegreesToRadians(137.5f * float(B.Fired) + 53.f * float(XGearCCDetNum(T) % 7));
						const float Rr = (ScMin + (ScMax - ScMin) * FMath::Frac(0.618034f * float(B.Fired + 1))) * 100.f;
						ScC = At + (bMoving ? Ld * 0.5f : FVector::ZeroVector); ScAn = An; ScR = Rr; bScat = true;
						At = ScC + FVector(FMath::Cos(An) * Rr, FMath::Sin(An) * Rr, 0.f);
						How = TEXT("散らす"); ++TuneBarrageScatter;
					}
				}
				else if ((Cn % 2) == 1 && T->Move) { At += FVector(T->Move->Velocity.X, T->Move->Velocity.Y, 0.f) * Lead; How = TEXT("先回り"); }
				++Cn;
				B.LastPos.Reset();
				for (AXGearCCPawn* C : Tg) { B.LastPos.Add(C->GetActorLocation()); }
			}
			else if (B.LastPos.Num() > 0) { At = B.LastPos[B.Fired % B.LastPos.Num()]; Base = At; How = TEXT("最後に分かっていた位置"); ++TuneBarrageLastPos; }
			else { B.Left = 0; break; }
			// 床へ下ろす（先回りの点に床が無ければ、対象の今の位置へ）
			FHitResult H;
			float FloorZ = float(Base.Z) - 60.f;
			if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
			else
			{
				bool bRe = false;
				for (int32 r = 1; bScat && r <= 5 && !bRe; ++r)
				{
					const float An2 = ScAn + 2.39996f * float(r), R2 = ScR * (1.f - 0.12f * float(r));
					const FVector C2 = ScC + FVector(FMath::Cos(An2) * R2, FMath::Sin(An2) * R2, 0.f);
					if (GetWorld()->LineTraceSingleByObjectType(H, C2 + FVector(0.f, 0.f, 200.f), C2 - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { At = C2; FloorZ = float(H.ImpactPoint.Z); bRe = true; ++TuneBarrageScRetry; }
				}
				if (!bRe)
				{
				if (bScat) { ++TuneBarrageScFail; }
				At = Base;
				if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0.f, 0.f, 200.f), At - FVector(0.f, 0.f, 3000.f), Obj, Q) && H.ImpactNormal.Z >= 0.5f) { FloorZ = float(H.ImpactPoint.Z); }
				}
			}
			FXGearCCField Fd;
			Fd.Pos = FVector(At.X, At.Y, FloorZ + 80.f);
			Fd.R = Rm;
			Fd.StartTime = Now();
			Fd.EndTime = Now() + Wind;
			Fd.Kind = 4;
			Fd.Team = int8(B.Team);
			GS->Fields.Add(Fd);
			GS->ForceNetUpdate();
			FieldOwners.Add(Ow);
			FieldHP.Add(0.f);
			++B.Fired; --B.Left; B.NextT += Gap;
			++TuneBarrageStrikes;
			const FVector2D Mp = UXGearCCBoard::WorldToMap(At);
			if (TuneBarrageStrikes <= 120) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 衛星攻撃の予告 %d 発目（%s・盤面 %.1f, %.1f・対象 %d 機・着弾 t=%.2f）"), MatchT(), B.Fired, How, Mp.X, Mp.Y, Tg.Num(), MatchT() + Wind); }
		}
		if (B.Left <= 0) { Barrages.RemoveAt(i); }
	}
}

// 🔴 docs/78 §5z-15: 加速パネル（区画の種類 7）を 1 枚足す。区画の連れの並び（FieldOwners・FieldHP）も一緒に足す = 書く所はこのファイルだけ（網の線 N-1）
void UXGearCCRules::AddPanel(int32 Team, const FVector& Pos, float YawDeg, float LifeSec, AXGearCCPawn* Owner, bool bAll)
{
	if (!GS) { return; }
	FXGearCCField Fd;
	Fd.Pos = Pos;
	Fd.Yaw = YawDeg;
	Fd.Len = Tune::PanelLenM;
	Fd.R = Tune::PanelHalfWM;
	Fd.StartTime = Now();
	Fd.EndTime = Now() + LifeSec;
	Fd.Kind = 7;
	Fd.Team = int8(Team);
	Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("PanelK"), ((RTune & 128) != 0) ? Tune::PanelK2 : Tune::PanelK) * 100.f), 1, 250));
	Fd.FoePct = bAll ? Fd.AllyPct : uint8(100);   // 🔴 Rb 2026-12-28 23:27: 敵も踏める = 敵の倍率を味方と同じに（配る欄 = 手元も同じ値を読んで先読みする）。100 = 敵には何も起きない = 前の規則
	if (bAll) { ++PanAllMade; }
	GS->Fields.Add(Fd);
	GS->ForceNetUpdate();
	FieldOwners.Add(Owner);
	FieldHP.Add(0.f);
}

// 🔴 段 5a（DESIGN_ri1.md §16.19 D-1）: 品の防御崩し = 構え 6 秒（在る欄。構えの間にもう 1 つ = 残りを 6 秒に戻す・重ねない）。当てた弾の破甲は在る枝（XGearCCCombat.cpp）。
//    技の数え UseE・再使用 BreakReadyAt には触らない（品の知らせは持ち主だけの RdmUseSeq）
void UXGearCCRules::RdmBreakBuff(AXGearCCPawn* P)
{
	if (!P) { return; }
	P->Sk.BreakBuffUntil = Now() + Skill::BreakBuffSec;
	++RdmBrkN;
}

// 🔴 Rb 2026-12-28 23:27: 4 枚目が置かれて、終わりの時刻がもう決まった板（敵も踏める板だけ。ふつうの寿命は 36000 秒 = 試合の終わりまで）= 枚数に数えない
bool UXGearCCRules::PanelEnding(const FXGearCCField& Fd) const
{
	return Fd.Kind == 7 && Fd.FoePct > 100 && Fd.EndTime - Now() <= Tune::PanelArmSec + 0.01f;
}
// 🔴 段 5a（設計の監査 5）: チームで 3 枚まで = いちばん古い 1 枚が消える。Q の道（TryPlacePanel）と品の道（RdmPlacePanel）の両方が、足す前に呼ぶ
void UXGearCCRules::PanelCapDrop(int32 Team)
{
	if (!GS) { return; }
	int32 N = 0, Oldest = INDEX_NONE;
	float OldT = 1e30f;
	for (int32 i = 0; i < GS->Fields.Num(); ++i)
	{
		const FXGearCCField& Fo = GS->Fields[i];
		if (Fo.Kind != 7 || int32(Fo.Team) != Team || PanelEnding(Fo)) { continue; }   // もう終わりの時刻が決まっている板は数えない
		++N;
		if (Fo.StartTime < OldT) { OldT = Fo.StartTime; Oldest = i; }
	}
	if (N >= Tune::PanelMax && Oldest != INDEX_NONE)
	{
		if (GS->Fields[Oldest].FoePct > 100)
		{
			// 🔴 Rb 2026-12-28 23:27: 敵も味方も踏める板 = 踏もうとしている人が両チームに居る。その場で消すと、往復 100 ms の手元はまだ在る板を踏んで 5.4〜6.0 m 引き戻された（形 A pc1・7 回中 3 回）。
			//    終わりの時刻を先に配り、両側の刻みの時計で同じ刻みに終える。0.30 秒 = 新しい 1 枚が踏めるようになる長さ = 踏める板はいつも 3 枚まで
			GS->Fields[Oldest].EndTime = Now() + Tune::PanelArmSec;
			GS->ForceNetUpdate();
			++TunePanelDrops;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル: %d 枚目 = いちばん古い 1 枚が %.2f 秒後に消える（新しい 1 枚が踏めるようになるのと同じ時）"), MatchT(), N + 1, Tune::PanelArmSec);
			return;
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル: %d 枚目 = いちばん古い 1 枚が消えた"), MatchT(), N + 1);
		RemoveField(Oldest);
		++TunePanelDrops;
	}
}

// 🔴 段 5a（DESIGN_ri1.md §16.19 D-3）: 品の加速パネル = V を押した回りのサーバーの機体の位置と向きに 1 枚。置けるかは呼ぶ側（RdmCond = RdmCanPlace）が先に見ている。
//    置いた本人は、その刻みから踏める（運動の在る欄 PanOwnX / Y / Yaw / PanOwnT = 0.5 秒 = Q で置いた時と同じ手触り）。手元は先読みしない = 正解が届いた時に戻しが 1〜2 回（形 A で数える）。
//    技の数え UseQ は進めない（品の知らせは持ち主だけの RdmUseSeq）。再使用（PanCdT・PanelReadyAt）にも触らない
void UXGearCCRules::RdmPlacePanel(AXGearCCPawn* P)
{
	if (!P || !GS) { return; }
	const FVector L = P->GetActorLocation();
	const float Yaw = float(P->GetActorRotation().Yaw);
	PanelCapDrop(P->Team);
	AddPanel(P->Team, L, Yaw, Tune::PanelLifeSec, P, XGearCCCfg::PanelAll() != 0);   // 🔴 Rb 2026-12-28 23:27: 品の道 = 敵も味方も踏める
	if (UXGearCCMovement* M = P->Move) { M->PanOwnX = float(L.X); M->PanOwnY = float(L.Y); M->PanOwnYaw = Yaw; M->PanOwnT = M->PanOwnHoldS; }
	++TunePanelsMade; ++RdmPanN;
	const FVector2D Mp = P->MapXY();
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル（品）%s（盤面 %.1f, %.1f・向き %.0f°）"), MatchT(), *P->GetName(), Mp.X, Mp.Y, Yaw);
}

// 🔴 段 5b A-1（DESIGN_ri1.md §16.20 A-1・J）: 品の加速パネルの先読み = 運動の刻み（PanVStep）が受けた V を、規則（XGearCCRedeem.cpp の RdmPanFromStep）が確かめた後の 2 つの道。
//    区画と運動の欄を書くのはこのファイルだけ（網の線 N-1）。
//    置く = 押した刻みの位置と向き（PanOwnX / Y / Yaw = 両側が同じ刻みに書いた値）に 1 枚。運動の欄には書かない（押した刻みからもう踏めている）
void UXGearCCRules::RdmPanelStepPlace(AXGearCCPawn* P)
{
	if (!P || !GS || !P->Move) { return; }
	UXGearCCMovement* M = P->Move;
	const FVector Ln = P->GetActorLocation();
	const FVector L(M->PanOwnX, M->PanOwnY, Ln.Z);
	PanelCapDrop(P->Team);
	AddPanel(P->Team, L, M->PanOwnYaw, Tune::PanelLifeSec, P, XGearCCCfg::PanelAll() != 0);   // 🔴 Rb 2026-12-28 23:27: 品の道 = 敵も味方も踏める
	M->PanUndoStep = -1;   // 置けた = この押しの控えは要らない
	++TunePanelsMade; ++RdmPanN; ++RdmPanVN;
	const FVector2D Mp = UXGearCCBoard::WorldToMap(L);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル（品・押した刻みの位置）%s（盤面 %.1f, %.1f・向き %.0f°）｜ 今の位置との差 %.0f cm ｜ 通し %d 枚"), MatchT(), *P->GetName(), Mp.X, Mp.Y, M->PanOwnYaw, float(FVector::Dist2D(L, Ln)), RdmPanVN);
}

//    退ける = Q の取り消し（TryPlacePanel の Cancel）と同じ: 押した刻みが上げた速さと頭打ち・加速の残り・入りの蹴り・仮のパネルを消す。再使用（PanCdT）には触らない（品に再使用は無い）
void UXGearCCRules::RdmPanelStepCancel(AXGearCCPawn* P)
{
	if (!P || !P->Move) { return; }
	UXGearCCMovement* M = P->Move;
	if (!XGearCCCfg::RigPanelNoUndo()) { M->PanRejectUndo(); }
	M->PanT = M->PanPrevT;
	if (M->PanPrevT <= 0.f && M->ExtT > 0.f && FMath::IsNearlyEqual(M->ExtT0, Tune::PanelKickSec, 0.001f)) { M->ExtT = 0.f; }
	M->PanOwnT = 0.f;
	++RdmPanVRejN;
}

// 🔴 docs/78 §5z-15・§5z-16: サポートの Q = 加速パネル。使った時に自分も加速（置いた場所の上に居る = TickPanels が同じ回りで踏んだ扱いにする）
void UXGearCCRules::TryPlacePanel(AXGearCCPawn* P, bool bCan)
{
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	if (!P->Move || !GS) { return; }
	const bool bV2 = (RTune & 128) != 0;   // 🔴 docs/78 §5z-17: 運動が刻みの中で受けた（再使用・地上・動ける は運動が見た）・コアの内部にも置ける・置く所 = 押した刻みの位置
	auto Cancel = [&]() { if (bV2) { if (!XGearCCCfg::RigPanelNoUndo()) { P->Move->PanRejectUndo(); }   /* 🔴 監査 tune3_b 破-1・tune3_c 破-1b: その押しの刻みが上げた速さと頭打ちも戻す */ P->Move->PanT = P->Move->PanPrevT; if (P->Move->PanPrevT <= 0.f && P->Move->ExtT > 0.f && FMath::IsNearlyEqual(P->Move->ExtT0, Tune::PanelKickSec, 0.001f)) { P->Move->ExtT = 0.f; }   /* 監査 5 軽い 1: 押す前の残りへ戻す */ P->Move->PanOwnT = 0.f; P->Move->PanCdT = Tune::PanelRejectCdSec; ++TunePanelCancels; } };   /* 🔴 監査 4 破-1: この押しが始めた加速と蹴りだけ消す・再使用は 1 秒（0 に戻さない）*/   // 規則が退けた = 手元の予測を正解で取り消す
	if (!bCan) { Cancel(); return; }
	if (!bV2 && Now() < K.PanelReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.PanelReadyAt - Now()); return; }
	const FVector L = bV2 ? FVector(P->Move->PanOwnX, P->Move->PanOwnY, P->GetActorLocation().Z) : P->GetActorLocation();
	const float PlYaw = bV2 ? P->Move->PanOwnYaw : float(P->GetActorRotation().Yaw);
	const TCHAR* Why = nullptr;
	if (!bV2 && (P->Move->bDropping || P->Move->bFlying)) { Why = TEXT("落下中・飛行中"); }
	else if (!bV2 && P->MapXY().Size() <= Tune::PanelCoreRM) { Why = TEXT("コアの内部"); }
	else if (bV2 && (bTestPanelReject || XGearCCCfg::RigPanelReject())) { Why = TEXT("台本の口"); }
	else if (bV2) { Why = PlaceWhy(P, L); }   // 🔴 段 5b A-6: 置ける場所の式は 1 か所（落とし口の上・橋の倒れる先・下に床が無い・動く物の上）
	else if (XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), 300.f)) { Why = TEXT("可動橋・橋の倒れる先"); }
	else
	{
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCPanelFloor), false, P);
		if (!GetWorld()->LineTraceSingleByChannel(H, L, L - FVector(0.f, 0.f, 400.f), ECC_Visibility, Q)) { Why = TEXT("下に床が無い"); }
		else if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { Why = TEXT("動く物の上"); }
	}
	if (Why)
	{
		++TunePanelRejects;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s → 置けない（%s）"), T, *P->GetName(), Why);
		Cancel();
		if (XGearCCCfg::RigPanelRejectKill() && !P->bDead && P->IsPlayerControlled()) { UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 試しの口: 退けた刻みに %s を倒す（xgear.CCRigPanelReject 2）"), T, *P->GetName()); Kill(P, nullptr, TEXT("試しの口")); }
		return;
	}
	// チームで 3 枚まで = いちばん古い 1 枚が消える
	int32 N = 0;
	for (int32 i = 0; i < GS->Fields.Num(); ++i) { const FXGearCCField& Fo = GS->Fields[i]; if (Fo.Kind == 7 && int32(Fo.Team) == P->Team) { ++N; } }
	PanelCapDrop(P->Team);
	AddPanel(P->Team, L, PlYaw, Tune::PanelLifeSec, P);
	K.PanelReadyAt = Now() + (bV2 ? P->Move->PanCdT : XGearCCCfg::AltP(TEXT("PanelCdSec"), Tune::PanelCdSec));
	++TunePanelsMade;
	P->Move->PanUndoStep = -1;   // 監査 tune3_d 軽い 1: 置けた = この押しの控えは要らない（次の押しまで残さない）
	P->NetSkill.UseQ += 1;
	const FVector2D Mp = P->MapXY();
	UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネル %s（盤面 %.1f, %.1f・向き %.0f°・%.0f × %.0f m・チームの枚数 %d）"), T, *P->GetName(), Mp.X, Mp.Y, PlYaw, Tune::PanelLenM, Tune::PanelHalfWM * 2.f, FMath::Min(N + 1, Tune::PanelMax));
}

// 🔴 docs/78 §5z-15: 加速パネルを踏んだ味方（どの役も・分身も = 分身だけ加速しないと見分けが付く）。敵には何も起きない。飛んでいる・落ちている機体は踏めない
void UXGearCCRules::TickPanels()
{
	if ((RTune & 32) == 0 || (RTune & 128) != 0 || !GS) { return; }   // 🔴 docs/78 §5z-17: ビット 128 = 運動が刻みの中で決める（ここは段 1 の形）
	bool bAny = false;
	for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { bAny = true; break; } }
	if (!bAny) { return; }
	const float PSec = XGearCCCfg::AltP(TEXT("PanelSec"), Tune::PanelSec), KickV = XGearCCCfg::AltP(TEXT("PanelKickMps"), Tune::PanelKickMps);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->Move || P->bDead || P->MaxHP <= 0.f || P->Move->bFlying || P->Move->bDropping) { continue; }
		const FVector L = P->GetActorLocation();
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (Fd.Kind != 7 || int32(Fd.Team) != P->Team) { continue; }
			const FVector D = L - FVector(Fd.Pos);
			if (FMath::Abs(D.Z) > Tune::PanelTopM * 100.f) { continue; }
			const float Yr = FMath::DegreesToRadians(Fd.Yaw), Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
			const float Fx = float(D.X) * Cy + float(D.Y) * Sy, Fy = -float(D.X) * Sy + float(D.Y) * Cy;
			if (FMath::Abs(Fx) > Fd.Len * 50.f || FMath::Abs(Fy) > Fd.R * 100.f) { continue; }
			const bool bNew = Now() >= P->Sk.PanelUntil;
			P->Sk.PanelUntil = Now() + PSec;
			if (bNew)
			{
				++TunePanelSteps;
				// 入りの蹴り = 機首の向きへ押す（今ある器・押された数の計器は進めない = 「押された」の見えを出さない）
				const FVector2D Dn = FVector2D(P->GetActorForwardVector()).GetSafeNormal();
				if (P->Move->ExtT <= 0.f) { P->Move->ExtVX = float(Dn.X) * KickV * 100.f; P->Move->ExtVY = float(Dn.Y) * KickV * 100.f; P->Move->ExtT = Tune::PanelKickSec; P->Move->ExtT0 = Tune::PanelKickSec; }   // 監査 1: 押されている最中の押しは上書きしない
				if (TunePanelSteps <= 60 && !P->bIsDecoy) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 加速パネルを踏んだ %s（速さの頭打ち × %.2f を %.1f 秒）"), MatchT(), *P->GetName(), float(Fd.AllyPct) / 100.f, PSec); }
			}
			break;
		}
	}
}

// 🔴 VFX の本作成 1 回目の追記（Rb 2026-12-28 23:27）: 敵が置いた加速パネルを踏んだ所の記録 = 運動の計器（PanFoeEnters・サーバーの刻み）の増えを 1 回りに 1 度読む。
//    規則・運動・見えは変えない（数えと記録だけ）。呼ぶ側が「敵も踏めるパネルを 1 枚でも置いた」を見てから呼ぶ = 口 xgear.CCPanelAll 0 の試合はここを通らない
void UXGearCCRules::TickPanelFoe()
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		UXGearCCMovement* M = P->Move;
		if (!M || (M->PanFoeEnters == M->PanFoeNoted[0] && M->PanFoeRefills == M->PanFoeNoted[1])) { continue; }
		const int32 k = P->bIsDecoy ? 1 : 0, Ne = M->PanFoeEnters - M->PanFoeNoted[0], Nr = M->PanFoeRefills - M->PanFoeNoted[1];
		M->PanFoeNoted[0] = M->PanFoeEnters; M->PanFoeNoted[1] = M->PanFoeRefills;
		PanFoeN[k] += Ne; PanFoeRefillN[k] += Nr;
		if (PanFoeN[0] + PanFoeN[1] + PanFoeRefillN[0] + PanFoeRefillN[1] > 400) { continue; }
		const FVector2D Mp = P->MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-PANFOE] t=%.2f 敵の加速パネルを踏んだ: %s〔%s・役 %d・チーム %d%s〕%s（盤面 %.1f, %.1f・前向きの速さ %.1f m/s・加速の残り %.2f 秒・透明 %d）｜ 通し 加速が始まった 本物 %d・分身 %d ／ 残りが半分を切ってから満へ 本物 %d・分身 %d"), MatchT(), *P->GetName(), *P->NameTag, P->RoleIdx, P->Team,
		       k ? TEXT("・分身") : TEXT(""), Ne > 0 ? TEXT("加速が始まった") : TEXT("満へ戻った"), Mp.X, Mp.Y, M->FwdSpeedMps, M->PanT, P->IsCloaked() ? 1 : 0, PanFoeN[0], PanFoeN[1], PanFoeRefillN[0], PanFoeRefillN[1]);
	}
}

void UXGearCCRules::LogPanelFoe(const TCHAR* Why)
{
	int64 EnAll = 0;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move && !It->bIsDecoy) { EnAll += It->Move->PanEnters; } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-PANFOE] まとめ（%s）: 敵も踏めるパネルを置いた %d 枚 ｜ 加速が始まった 本物 %lld 回（自分・味方・敵の物の全部）・うち敵の物 %d 回（満へ戻った %d 回）｜ 影分身・ミラージュの分身が敵の物を踏んだ %d 回（満へ戻った %d 回）"), Why, PanAllMade, EnAll, PanFoeN[0], PanFoeRefillN[0], PanFoeN[1], PanFoeRefillN[1]);
}

// 🔴 docs/78 §5z-15・§5z-16: 機体とスキルの調整の計器（試合の終わりに 1 行）
void UXGearCCRules::LogTune(const TCHAR* Why)
{
	const FWeapon& Sg = XGearCCCfg::WeaponOf(1, RTune);
	const FWeapon& As = XGearCCCfg::WeaponOf(0, RTune);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: ビット %d ｜ アサルトの 1 発 %.1f ｜ ディフェンダーの主射撃 = %s（%d 粒 × %.1f・間隔 %.2f 秒・半角 %.1f°・射程 %.0f m・減り %.0f m から × %.2f）・撃った %lld 回・機体に当たった粒 10 m 未満 %lld / 20 m 未満 %lld / 30 m 未満 %lld / その先 %lld・機体へのダメージ %.0f・壁と天蓋へ %.0f"),
	       Why, RTune, As.Damage, Sg.Name, Sg.Count, Sg.Damage, Sg.Interval, Sg.SpreadDeg, Sg.RangeM, Sg.FalloffFromM, Sg.FalloffK, TuneSgShots, TuneSgHits[0], TuneSgHits[1], TuneSgHits[2], TuneSgHits[3], TuneSgDamage, TuneSgWallDamage);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: コアの区域の中の相手への主射撃のダメージ（役ごと・分身の弾は除く）= アサルト %.0f / ディフェンダー %.0f / サポート %.0f / オペレーター %.0f / ジャマー %.0f ｜ 全部の場所 = %.0f / %.0f / %.0f / %.0f / %.0f ｜ 重散弾がコアの中の相手に当てた粒 10 m 未満 %lld・その先 %lld・ダメージ %.0f"),
	       Why, TuneCoreDmg[0], TuneCoreDmg[1], TuneCoreDmg[2], TuneCoreDmg[3], TuneCoreDmg[4], TuneWpnDmg[0], TuneWpnDmg[1], TuneWpnDmg[2], TuneWpnDmg[3], TuneWpnDmg[4], TuneSgCoreHits[0], TuneSgCoreHits[1], TuneSgCoreDamage);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: チームの連続の撃破（xgear.CCVoKillTeam %d・%.1f 秒の内）段ごとの回数 = チーム A 1: %d・2: %d・3: %d・4 以上: %d（最大 %d）｜ チーム B 1: %d・2: %d・3: %d・4 以上: %d（最大 %d）"), Why, XGearCCCfg::VoKillTeam(), XGearCCCfg::KillChainSec(),
	       TeamKillHist[0][0], TeamKillHist[0][1], TeamKillHist[0][2], TeamKillHist[0][3], TeamKillMaxN[0], TeamKillHist[1][0], TeamKillHist[1][1], TeamKillHist[1][2], TeamKillHist[1][3], TeamKillMaxN[1]);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 加速パネル 置いた %d・置けなかった %d・4 枚目で消えた %d・踏まれた %d 回"), Why, TunePanelsMade, TunePanelRejects, TunePanelDrops, TunePanelSteps);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 衛星攻撃 使った %d・対象なしで使えなかった %d・予告 %d 発（うち最後に分かっていた位置へ %d）・当たった %d・続けざまで外した %d"), Why, TuneBarrageCasts, TuneBarrageNoTarget, TuneBarrageStrikes, TuneBarrageLastPos, TuneBarrageHits, TuneBarrageGapSkips);
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 分身 自律で撃った %lld 粒・的を持った %d 回 ｜ 奥の手の間に本体の射撃を止めた回り %d・奥の手の間に右クリックの透明が入った回り %d（0 であるべき）"), Why, TuneCloneAutoShots, TuneCloneTargets, TuneMirageNoFireTicks, TuneMirageAltOnTicks);
	{
		int64 PsS = 0, PsE = 0, PsT = 0, PsU = 0, PsN = 0;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move && !It->bIsDecoy) { PsS += It->Move->PanStarts; PsE += It->Move->PanEnters; PsT += It->Move->PanSteps; PsU += It->Move->PanUndos; PsN += It->Move->PanSnaps; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 加速パネル v2（運動の刻みの中）全機の和 = 自分で置いた %lld 回・加速が始まった %lld 回・加速していた刻み %lld・踏んだ刻みに速さを上げた %lld 回・規則が退けて速さを戻した %lld 回"), Why, PsS, PsE, PsT, PsN, PsU);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 実走の判定の直し（ビット 128 = %d・切り分け %d）｜ 加速パネル v2 規則が退けて取り消した %d ｜ 衛星攻撃 v2 先回り %d・散らした %d（床が無く探し直した %d・見つからず対象の位置へ %d）｜ 巡回する分身 進んだ %.0f m・向きを変えた %d 回 ｜ 分身の生まれる場所 変えた %d・見つからず本体の位置 %d"),
	       Why, (RTune & 128) ? 1 : 0, XGearCCCfg::TuneB(), TunePanelCancels, TuneBarrageLead, TuneBarrageScatter, TuneBarrageScRetry, TuneBarrageScFail, TunePatrolM, TunePatrolTurns, TuneDecoySpotMoves, TuneDecoySpotFails);
	{
		// 飛行の証人（全機の和）: 飛び始めた・降りた・自動の着地をやめた・引っ掛かりから戻した・輪の帯で止めた刻み
		int32 Fs = 0, Fl = 0, Fg = 0, Fu = 0, Fr = 0;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move) { Fs += It->Move->FlyStarts; Fl += It->Move->FlyLands; Fg += It->Move->FlyAutoGiveUps; Fu += It->Move->FlyUnstucks; Fr += It->Move->FlyRingStops; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-TUNE] %s: 飛行 飛び始めた %d・降りた %d・自動の着地をやめた %d・引っ掛かりから戻した %d・輪の帯で止めた刻み %d"), Why, Fs, Fl, Fg, Fu, Fr);
	}
}

void UXGearCCRules::Log5t(const TCHAR* Why)
{
	// 🔴 §5t の計器（記録の行だけ）= 束の道具 tools/net/xgear_bot_batch.py が「alt5t」として拾う
	int64 RoadUp = 0, RoadDn = 0, WavePush = 0;
	int32 ClkRe = 0, OwnStop = 0, ClkN = 0, ClkJump = 0;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move) { RoadUp += It->Move->RoadUpSteps; RoadDn += It->Move->RoadDnSteps; WavePush += It->Move->WavePushSteps; ClkRe += It->Move->ClkReanchors; ClkJump = FMath::Max(ClkJump, It->Move->ClkJumpMax); OwnStop += It->Move->OwnStopPreds; ClkN += (It->Move->ClkStep > 0) ? 1 : 0; } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-CLK] %s: 刻みの時計を持つ機体 %d・合わせ直し 合計 %d 回（ずれ 4 刻み超が 0.2 秒続いた・12 刻み超）・跳びの最大 %d 刻み・自分の壁の止めを刻みで読んだ 合計 %d 回 ｜ 規則: もう一度 Q で止めた %d・退けて予測を戻した %d・予測を書き足した %d・台本 26 の封印 %d"),
	       Why, ClkN, ClkRe, ClkJump, OwnStop, WaveStopsQ, WaveStopRejects, WaveStopPredFix, Test26Silences);   // 🔴 監査 β §5t 2 巡目「まれは未測定」
	FString Ws;
	for (const TPair<FString, int32>& Kv : WaveStops) { Ws += FString::Printf(TEXT("%s%s %d"), Ws.IsEmpty() ? TEXT("") : TEXT("・"), *Kv.Key, Kv.Value); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-5T] %s: ビット %d ｜ スコープ 入 %d 回・%.0f 秒 ｜ バリア 入 %d 回・%.0f 秒・減らした %.0f（%d 発）｜ 道 %d 本（EN 不足 %d）・道の上の刻み 速く %lld・遅く %lld ｜ 透明 入 %d 回・%.0f 秒・被弾で解けた %d・撃って解けた %d・E で解けた %d ｜ 分身の弾 %lld 粒・当たった %lld・ダメージ %.0f ｜ ミラージュ %d ｜ 進む壁 %d（出せない %d・もう一度 Q %d）止まった理由 = %s ｜ 押し出された刻み %lld ｜ 上書き %s"),
	       Why, R5t, AltStarts[0], AltSec[0], AltStarts[1], AltSec[1], BarrierAbsorbed, BarrierHits, RoadsMade, RoadsNoEn, RoadUp, RoadDn,
	       AltStarts[4], AltSec[4], CloakHitBreaks, CloakFireBreaks, CloakPulseBreaks, CloneShots, CloneHits, CloneDamage, MirageCasts, WavesMade, WaveNoFloor, WaveStopsQ,
	       Ws.IsEmpty() ? TEXT("—") : *Ws, WavePush, *XGearCCCfg::AltPLine());
}

void UXGearCCRules::TickBridgePush()
{
	// 🔴 docs/89 §13.4-17: 倒れてくる橋の下に居た機体は外へ押し出される・無傷。倒れている途中だけ（立っている・倒れ切った橋は押さない）
	//    押すのは「葉が降りてくる所」= 倒れ切った葉の下面までの余白が BridgePushEndM 以下の所だけ（高い橋のずっと下の床は、葉が届かない = 押さない）
	if (!GS || GS->BridgeFallTime < 0.f) { return; }
	UWorld* W = GetWorld();
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P->bDead || !P->Move || P->Move->ExtT > 0.f) { continue; }   // 🔴 飛んでいる機体も押す（盤面 B で葉が通るのは、床 + 12 m を飛ぶ機体）
		const FVector L = P->GetActorLocation();
		int32 Bi = -1;
		FVector2D Side = FVector2D::ZeroVector;
		float Along = 0.f;
		if (!XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), P->Move->PushRCm, &Bi, &Side, &Along)) { continue; }
		const float Up = XGearCCExt::BridgeUpFrac(Bi);
		if (Up <= 0.002f || Up >= 0.999f) { continue; }
		const float ClrEnd = XGearCCExt::BridgeLeafZCm(Bi, Along, 0.f) - float(L.Z);
		const float ClrNow = XGearCCExt::BridgeLeafZCm(Bi, Along, -1.f) - float(L.Z);
		if (ClrEnd > Skill::BridgePushEndM * 100.f || ClrNow > Skill::BridgePushLeafM * 100.f) { continue; }
		if (ClrNow < -Skill::BridgePushPastM * 100.f) { continue; }   // 葉はもう下へ通り過ぎた
		P->Move->AddPush(Side, Skill::BridgePushMps * 100.f, Skill::BridgePushSec);
		++BridgePushes;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 倒れてくる橋の下の %s を外へ押した（橋 %d・立ち具合 %.2f・葉までの余白 今 %.1f m / 倒れ切ると %.1f m）"), MatchT(), *P->GetName(), Bi, Up, ClrNow / 100.f, ClrEnd / 100.f);
	}
}

void UXGearCCRules::SendFoeHP(AXGearCCPawn* From, AXGearCCPawn* Target, bool bForce, bool bBroke)
{
	if (!From || !Target || From->Team == Target->Team || Target->bIsDecoy) { return; }
	FXGearCCSkillState& K = From->Sk;
	auto SendNow = [this, From](FXGearCCSkillState::FFoeHpSlot& Sl)
	{
		Sl.bPend = false;
		AXGearCCPawn* T = Sl.T.Get();
		if (!T) { return; }
		Sl.Sent = FMath::Clamp(FMath::CeilToInt(FMath::Max(T->HP, 0.f)), 0, 32767);   // 🔴 監査 段 5 a B-3: 送った数を控える（bot の目が読むのはこの数）
		// 🔴 RI1 段 3: 詰めた値 = 下 15 ビット HP・16〜29 シールド・30「割れた」。口の 8 が切 = 上は 0 = 前と同じ値。bot の目が読む Sl.Sent は HP だけのまま
		int32 Pk = Sl.Sent;
		if ((RRi & 8) != 0)
		{
			Sl.SentSh = FMath::Clamp(FMath::CeilToInt(T->ShieldSum()), 0, 16383);
			Pk |= (Sl.SentSh << 16);
			if (Now() - Sl.BrokeAt < 0.6f) { Pk |= (1 << 30); ++ShPkBrokeN; }   // 「割れた」は 0.6 秒の間の包みに載せる（落ちる口 = 2 回は送る）。手元は 1 秒の内の 2 つ目を数えない
			ShLastPk = Pk; ++ShPkN;
		}
		From->ClientFoeHP(T, Pk);
		Sl.At = Now();
		++FoeHpSent;
	};
	// 🔴 監査 段 4 波 4 B-3: 相手ごとの枠（4 つ）。無ければ空きの枠、無ければ送った時刻がいちばん古い枠を譲る（譲る枠に送り残しが在れば先に送る = 落とさない）
	int32 Si = -1;
	for (int32 i = 0; i < 4 && Si < 0; ++i) { if (K.FoeHp[i].T.Get() == Target) { Si = i; } }
	if (Si < 0)
	{
		for (int32 i = 0; i < 4 && Si < 0; ++i) { if (!K.FoeHp[i].T.IsValid()) { Si = i; } }
		if (Si < 0)
		{
			Si = 0;
			for (int32 i = 1; i < 4; ++i) { if (K.FoeHp[i].At < K.FoeHp[Si].At) { Si = i; } }
			if (K.FoeHp[Si].bPend) { SendNow(K.FoeHp[Si]); }
		}
		K.FoeHp[Si].T = Target;
		K.FoeHp[Si].At = -1000.f;
		K.FoeHp[Si].bPend = false;
		K.FoeHp[Si].Sent = -1;
		K.FoeHp[Si].SentSh = -1;
		K.FoeHp[Si].BrokeAt = -1000.f;
	}
	FXGearCCSkillState::FFoeHpSlot& Sl = K.FoeHp[Si];
	if (bBroke) { Sl.BrokeAt = Now(); }   // 🔴 RI1 段 3: 割れた = 待たずに送る（呼ぶ側が bForce も立てる）+ 0.1 秒後にもう 1 回（下の送り残し）
	if (!bForce && Now() - Sl.At < Skill::FoeHpGapSec) { Sl.bPend = true; return; }   // 同じ相手へは 0.1 秒に 1 回（送り残しは TickTeamHP が送る）
	SendNow(Sl);
	if (bBroke) { Sl.bPend = true; }
}

void UXGearCCRules::TickTeamHP()
{
	// 🔴 docs/78 §5i-3: 機体の欄の HP は持ち主だけに届く。味方の HP は味方だけに届く器へ・印の付いた敵の HP は器の印へ（毎刻み書く = 変わった所だけが送られる）
	UWorld* W = GetWorld();
	if (!W) { return; }
	for (int32 t = 0; t < 2; ++t)
	{
		AXGearCCTeamState* Ts = TeamSt[t].Get();
		if (!Ts) { continue; }
		TArray<FXGearCCTeamHP> L;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (It->Team != t || It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
			FXGearCCTeamHP E;
			E.Who = *It;
			E.HP = FMath::Clamp(FMath::CeilToInt(FMath::Max(It->HP, 0.f)), 0, 32767);
			E.Sh = uint16(FMath::Clamp(FMath::CeilToInt(It->ShieldSum()), 0, 16383));   // 🔴 RI1 段 3: 味方のシールド（口が切 = いつも 0）
			L.Add(E);
		}
		L.Sort([](const FXGearCCTeamHP& A, const FXGearCCTeamHP& B) { return XGearCCDetLess(*A.Who, *B.Who); });   // 🔴 C-381   // 並びを毎回同じにする
		Ts->ServerSetHP(L, GXGearCCMarkHP, MarkShModeNow(), Now());
	}
	// 当てた敵の HP の送り残し（同じ相手へ続けて当てている間 = 0.1 秒ごとに最後の値）
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		for (FXGearCCSkillState::FFoeHpSlot& Sl : It->Sk.FoeHp)
		{
			if (Sl.bPend && Now() - Sl.At >= Skill::FoeHpGapSec) { Sl.bPend = false; if (AXGearCCPawn* T = Sl.T.Get()) { SendFoeHP(*It, T, true); } }
		}
	}
}

void UXGearCCRules::EnsureTeamStates()
{
	UWorld* W = GetWorld();
	for (int32 t = 0; t < 2; ++t)
	{
		if (TeamSt[t].IsValid()) { continue; }
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AXGearCCTeamState* Ts = W->SpawnActor<AXGearCCTeamState>(AXGearCCTeamState::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP))
		{
			Ts->Team = int8(t);
			TeamSt[t] = Ts;
		}
	}
}

void UXGearCCRules::TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)
{
	UWorld* W = GetWorld();
	FXGearCCSkillState& K = P->Sk;
	const float T = MatchT();
	AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get();
	// ---- Q ★ リコンスキャン: 押した瞬間に r 70 m の内に居た敵に 5 秒の印（味方だけに配る）----
	if (bCan && (Edge & 1) != 0)
	{
		if (Now() < K.ScanReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リコンスキャン %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.ScanReadyAt - Now()); }
		else if (Ts)
		{
			int32 N = 0;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (It->bDead || It->bIsDecoy || It->Team == P->Team) { continue; }   // 🔴 影分身は映らない = 見破れる
				if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > Skill::ScanRM * 100.f) { continue; }
				MarkFor(P->Team, *It, Skill::ScanSec, true);   // スキャン = HP を載せてよい印
				++N; ++MarksMade;
			}
			K.ScanReadyAt = Now() + Skill::ScanCdSec;
			ScanAt[FMath::Clamp(P->Team, 0, 1)] = Now(); ScanXY[FMath::Clamp(P->Team, 0, 1)] = P->MapXY();   // 🔴 段 5: 味方の bot の目（スキャンの円の内で印が無い = 分身）
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f リコンスキャン %s（r %.0f m・敵 %d 機に %.0f 秒の印）"), T, *P->GetName(), Skill::ScanRM, N, Skill::ScanSec);
			P->NetSkill.UseQ += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
	// ---- E ★ 追尾ドローン ----
	if (bCan && (Edge & 2) != 0)
	{
		if (Now() < K.DroneReadyAt) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローン %s → 使えない（再使用まで %.1f 秒）"), T, *P->GetName(), K.DroneReadyAt - Now()); }
		else
		{
			AXGearCCPawn* Tg = PickByAim(P, false, Skill::DroneConeDeg, Skill::DroneRangeM, false);
			if (!Tg && Ts)
			{
				// 印の付いた敵のうち、照準にいちばん近い物（壁越しでも）
				float BestA = 181.f;
				for (const FXGearCCMark& M : Ts->Marks)
				{
					AXGearCCPawn* C = M.Target;
					if (!C || C->bDead || Now() >= M.EndTime || !CanHarm(P, C)) { continue; }
					const float A = AngleDeg(AimDirOf(P), EyeOf(C) - EyeOf(P));
					if (A < BestA) { BestA = A; Tg = C; }
				}
			}
			if (!Tg) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローン %s → （照準の先にも、印の付いた敵にも相手が居ない）"), T, *P->GetName()); }
			else
			{
				FActorSpawnParameters SP;
				SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				if (AXGearCCDrone* Dr = W->SpawnActor<AXGearCCDrone>(AXGearCCDrone::StaticClass(), P->GetActorLocation() + FVector(0.f, 0.f, 200.f), FRotator::ZeroRotator, SP))
				{
					Dr->Team = int8(P->Team);
					Dr->Owner0 = P;
					Dr->Target = Tg;
					Dr->HP = Skill::DroneHP;
					Drones.Add(Dr);
					++DronesSent;
					K.DroneReadyAt = Now() + Skill::DroneCdSec;
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローン %s → %s（間隔 %.1f m）"), T, *P->GetName(), *Tg->GetName(), float(FVector::Dist(Tg->GetActorLocation(), P->GetActorLocation())) / 100.f);
					P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）
				}
			}
		}
	}
	// ---- F サテライトレイ（奥の手・終盤は 2 発）----
	const bool bFree = Now() < K.RayFreeUntil;
	if ((RTune & 8) != 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f) { StartBarrage(P); }   // 🔴 docs/78 §5z-15: 衛星攻撃（対象が 0 なら使えない・たまりは残る）
	if ((RTune & 8) == 0 && bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))
	{
		FVector Pt = FVector::ZeroVector;
		if (P->InOwnBaseZone()) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f サテライトレイ %s → 出せない（自陣の拠点の区画の中）"), T, *P->GetName()); }
		else if (!AimFloorPoint(W, P, Skill::RayRangeM, Pt)) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f サテライトレイ %s → 指せない（照準の先に床が無い）"), T, *P->GetName()); }
		else
		{
			const bool bEnd = (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime);
			if (bFree) { K.RayFreeUntil = 0.f; }
			else { K.Ult = 0.f; if (bEnd && XGearCCCfg::OperatorEndgame() != 0) { K.RayFreeUntil = Now() + Skill::RayEndgameFreeSec; } }
			FXGearCCField Fd;
			Fd.Pos = Pt + FVector(0.f, 0.f, 80.f);
			Fd.R = Skill::RayRM;
			Fd.EndTime = Now() + Skill::RayWindupSec;
			Fd.Kind = 4;
			Fd.Team = int8(P->Team);
			GS->Fields.Add(Fd);
			FieldOwners.Add(P);
			FieldHP.Add(0.f);
			++RayCasts;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f サテライトレイ %s（機体から %.1f m・前触れ %.1f 秒・r %.0f m%s）"), T, *P->GetName(), float(FVector::Dist2D(Pt, P->GetActorLocation())) / 100.f,
			       Skill::RayWindupSec, Skill::RayRM, bFree ? TEXT("・終盤の 2 発目") : (bEnd ? TEXT("・終盤 = 6 秒の間もう 1 発") : TEXT("")));
			P->NetSkill.UseF += 1;   // 🔴 段 6: 使った（手元の音）
		}
	}
}

void UXGearCCRules::TickDrones(float Dt)
{
	for (int32 i = Drones.Num() - 1; i >= 0; --i)
	{
		AXGearCCDrone* D = Drones[i].Get();
		if (!D) { Drones.RemoveAt(i); continue; }
		AXGearCCPawn* Tg = D->Target.Get();
		const TCHAR* End = nullptr;
		if (!Tg || Tg->bDead) { End = TEXT("相手が居なくなった"); }
		else if (!D->bAttached)
		{
			D->ChaseT += Dt;
			const FVector Goal = Tg->GetActorLocation() + FVector(0.f, 0.f, 200.f), Pos = D->GetActorLocation();
			const float Dist = float(FVector::Dist(Pos, Goal));
			if (Dist <= Skill::DroneReachM * 100.f)
			{
				D->bAttached = true;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローンが張り付いた → %s（追った %.2f 秒）"), MatchT(), *Tg->GetName(), D->ChaseT);
			}
			else if (D->ChaseT >= Skill::DroneChaseSec) { End = TEXT("届かなかった"); }
			else { D->SetActorLocation(Pos + (Goal - Pos).GetSafeNormal() * FMath::Min(Dist, Skill::DroneSpeedMps * 100.f * Dt)); }
		}
		else
		{
			D->AttachT += Dt;
			D->SetActorLocation(Tg->GetActorLocation() + FVector(0.f, 0.f, 200.f));
			if (!Tg->bIsDecoy) { if (AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(int32(D->Team), 0, 1)].Get()) { Ts->ServerMark(Tg, Now() + 0.5f, false); } }   // 🔴 監査 C-11: 分身には印を付けない（割るだけ）
			SetHitSource(D->GetActorLocation());   // 🔴 監査 段 6 b C-4: 当たりの源 = ドローン
			{
				const float DmD = ApplyDamage(Tg, Skill::DroneDps * Dt, D->Owner0.Get(), TEXT("ドローン"));
				D->HitAcc += DmD; D->HitAccT += Dt;
				if (D->HitAccT >= 0.5f)
				{
					if (D->HitAcc > 0.f && XGearCCSkillHitMsg()) { if (AXGearCCPawn* OwD = D->Owner0.Get()) { OwD->ClientHit(Tg, D->HitAcc, Tg->bDead); } }
					D->HitAcc = 0.f; D->HitAccT = 0.f;
				}
			}
			if (D->AttachT >= Skill::DroneAttachSec) { End = TEXT("張り付きの終わり"); }
		}
		if (End)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 追尾ドローンが消えた（%s）"), MatchT(), End);
			D->Destroy();
			Drones.RemoveAt(i);
		}
	}
}

void UXGearCCRules::RemoveField(int32 Index)
{
	if (!GS || !GS->Fields.IsValidIndex(Index)) { return; }
	GS->Fields.RemoveAt(Index);
	if (FieldOwners.IsValidIndex(Index)) { FieldOwners.RemoveAt(Index); }
	if (FieldHP.IsValidIndex(Index)) { FieldHP.RemoveAt(Index); }
}

void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)
{
	if (!P) { return; }
	const FXGearCCSkillState Old = P->Sk;
	P->Sk = FXGearCCSkillState();
	if (bKeepUlt)
	{
		// 復帰: 奥の手のたまりと、回数・再使用は持ち越す（倒されると満に戻る、にしない = 監査 段 4 波 2）
		P->Sk.Ult = Old.Ult;
		P->Sk.WallCharges = Old.WallCharges; P->Sk.WallRechargeT = Old.WallRechargeT;
		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt; P->Sk.BreakReadyAt = Old.BreakReadyAt;
		P->Sk.CloneReadyAt = Old.CloneReadyAt; P->Sk.PulseReadyAt = Old.PulseReadyAt;
		P->Sk.PanelReadyAt = Old.PanelReadyAt;   // 🔴 docs/78 §5z-15
		P->Sk.OdReadyAt = Old.OdReadyAt; P->Sk.HealReadyAt = Old.HealReadyAt;   // 🔴 RI1 段 2（§14.14 問い 5-3）: 再使用は持ち越す
	}
	P->StatusBits = 0;
	P->AltBits = 0;   // 🔴 §5t
	P->BeamAlly = nullptr;
	P->BeamFoe = nullptr;
	if (P->Move) { P->Move->SkillEdge = 0; P->Move->bStun = false; P->Move->bNoBoost = false; P->Move->SpeedK = 1.f; P->Move->bSilence = false; P->Move->ExtT = 0.f; P->Move->DashT = 0.f; P->Move->PanT = 0.f; P->Move->PanOwnT = 0.f; P->Sk.PanStartsSeen = P->Move->PanStarts; }   /* 🔴 docs/78 §5z-17: 加速の残りは消す・再使用（運動の状態）は持ち越す */
}

void UXGearCCRules::ClearSkillView()
{
	// 終了・始め直し: 見えの欄と運動に効く状態を畳む（TickSkills は試合の相でしか回らない = 最後の値のまま残っていた）
	UWorld* W = GetWorld();
	if (!W) { return; }
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { ResetSkill(*It, true); }
	if (GS) { GS->Fields.Reset(); }
	RiHealShots.Reset();   // 🔴 RI1 段 2
	for (const TWeakObjectPtr<AXGearCCDrone>& Dr : Drones) { if (Dr.IsValid()) { Dr->Destroy(); } }
	for (const TWeakObjectPtr<AXGearCCPawn>& Dc : DecoyList) { if (Dc.IsValid()) { Dc->Destroy(); } }
	DecoyList.Reset();
	Drones.Reset();
	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(1.0e9f); } }
	Barrages.Reset();
	FieldOwners.Reset();
	FieldHP.Reset();
}

// 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21・台帳 C-477）: 口の写しを配る 3 つの関数。技の回り（TickSkills）と、出撃の前の秒読みの枝（DealPre）が同じ口を通る
#if !UE_BUILD_SHIPPING
static int32 GXGearCCPreDeal = 1;
static FAutoConsoleVariableRef CVarXGearCCPreDeal(TEXT("xgear.CCPreDeal"), GXGearCCPreDeal,
	TEXT("CC RI1 段 5c A の陰性対照（サーバー・開発の版だけ）: 1 = 出撃の前の秒読みの間から、口の写しと初めの枠を配る（既定）/ 0 = 前の形 = 配らない（技の枠が前の技・ストアの枠なしのまま）"), ECVF_Cheat);
#else
static const int32 GXGearCCPreDeal = 1;
#endif

// xgear.CCTune の今の値。🔴 監査 2 軽い 3: 低空飛行（4）は新盤面だけ（盤面 A = 前の飛行のまま）
int32 UXGearCCRules::TuneNow() const
{
	int32 T = XGearCCCfg::Tune() & 255;
	const UXGearCCBoard* Bk = UXGearCCBoard::Get(GetWorld());
	if (!(Bk && Bk->IsKitBoard())) { T &= ~4; }
	return T;
}

// 全員に届く GameState の 2 つの写しへ書くただ 1 か所 = 違う時だけ書く
FORCENOINLINE void UXGearCCRules::DealBits(int32 B5, int32 BTune, int32 Ri)
{
	if (!GS) { return; }
	const uint16 R16 = uint16((B5 & 255) | ((BTune & 255) << 8));
	if (GS->Rule5t != R16) { GS->Rule5t = R16; }
	if (GS->RuleRi != uint8(Ri)) { GS->RuleRi = uint8(Ri); }
}

// 出撃の前の秒読みの間・毎回り（途中で入った機体を載せた後・出撃の判定の前）
void UXGearCCRules::DealPre()
{
	const int32 Ri = (GXGearCCPreDeal != 0) ? XGearCCCfg::Ri() : 0;
	if (Ri == 0)
	{
		// 🔴 口 0 = 前の形 = ここで返る（GameState にも機体の欄にも何も書かない）。もう配った後に口が 0 に替わった時だけ、配る前の値（いつも 0 = 書く所が出撃の後の回りしか無い）へ戻す
		if (PreRi != 0)
		{
			PreRi = 0;
			DealBits(0, 0, 0);
			const int32 N0 = RdmPreShow(0);
			UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 出撃の前: 口が 0 になった = 写しと枠を 0 へ戻した（写し %d・%d・枠の欄が 0 でない機体 %d / %d）"), MatchT(), GS ? int32(GS->RuleRi) : -1, GS ? int32(GS->Rule5t) : -1, N0, Homes.Num());
		}
		if (!bPreSaid) { bPreSaid = true; UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 出撃の前: 口 0 = 何も配らない（xgear.CCRi %d・xgear.CCPreDeal %d）"), MatchT(), XGearCCCfg::Ri(), GXGearCCPreDeal); }
		return;
	}
	const int32 B5 = XGearCCCfg::Skill5t() & 255, BT = TuneNow();
	DealBits(B5, BT, Ri);
	const int32 N = RdmPreShow(Ri);
	const bool bNew = PreRi != Ri;   // 初めて配った・秒読みの途中で口が替わった（63 → 15 など）
	PreRi = Ri;
	if (bNew)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-RULE] t=%.2f 出撃の前: 口の写しを配った（xgear.CCRi %d・xgear.CC5t %d・xgear.CCTune %d）・初めの枠を見せた機体 %d / %d"), MatchT(), Ri, B5, BT, N, Homes.Num());
	}
}

void UXGearCCRules::TickSkills(float Dt)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	EnsureTeamStates();
	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t（サーバーの cvar = 規則が読む・手元へは GameState で配る）
	RTune = TuneNow();   // 🔴 docs/78 §5z-15（式は上の TuneNow の 1 か所）
	RRi = XGearCCCfg::Ri();   // 🔴 RI1 段 2（DESIGN_ri1.md §14.1）: 技の規則のビット
	DealBits(R5t, RTune, RRi);   // 全員へ届く写し = 変わった時だけ書く（🔴 RI1 段 5c A: 書く所は DealBits の 1 か所 = 秒読みの間の DealPre も同じ口を通る）
	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }
	if ((RRi & 8) != 0 || ShGrantN > 0) { TickShield(Dt); }   // 🔴 RI1 段 3: 口が切で 1 回も足していない = 何もしない
	TickTeamHP();
	FFLogT += Dt;
	if ((RRi & 7) != 0) { RiLogT += Dt; if (RiLogT >= 30.f) { RiLogT = 0.f; LogRi(TEXT("30 秒ごと")); } }   // 🔴 RI1 段 2 の計器 [CC-RI]
	if (FFLogT >= 10.f) { FFLogT = 0.f; LogFF(TEXT("10 秒ごと")); }   // 🔴 [CC-FF] 誤射なしの行（無人の試合も同じ行）
	// 🔴 段 6: 点の推移（10 秒ごと・試合の頭から = リザルトの線）
	if (InPlay() && GS->Elapsed() >= 10.f * float(GS->ScoreHistA.Num()))
	{
		GS->ScoreHistA.Add(uint16(FMath::Clamp(FMath::RoundToInt(GS->ScoreA), 0, 65535)));
		GS->ScoreHistB.Add(uint16(FMath::Clamp(FMath::RoundToInt(GS->ScoreB), 0, 65535)));
	}
	TickDrones(Dt);
	TickDecoys();
	TickBridgePush();
	if ((R5t & 4) != 0)
	{
		for (TActorIterator<AXGearCCWall> Wt(W); Wt; ++Wt)
		{
			if (Wt->bWave && Wt->WaveStopCm >= 0.f && !WaveSeen.Contains(*Wt)) { WaveSeen.Add(*Wt); WaveStops.FindOrAdd(Wt->WaveStopWhy) += 1; }
		}
	}
	// ---- 1. この回りに集める効果を戻す・時間で切れる物を進める ----
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		FXGearCCSkillState& K = It->Sk;
		K.bStunTick = false; K.bDmgBuffTick = false; K.bSpeedBuffTick = false;
		K.SlowKTick = 1.f;
		K.StunImmuneT = FMath::Max(0.f, K.StunImmuneT - Dt);
		K.SilenceT = FMath::Max(0.f, K.SilenceT - Dt);
	}
	// ---- 試し（台本 5 = 受ける側）: 人の機体に 12 秒ごとの周期で 減速（3〜6 秒）と 麻痺（8〜9.5 秒）を掛ける・周期の頭で奥の手を満に ----
	if (RuleTestMode() == 5 && InPlay())
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (!It->IsPlayerControlled() || It->bDead) { continue; }
			const float Ct = FMath::Fmod(GS->Elapsed(), 12.f);
			const int32 Ph = (Ct >= 3.f && Ct < 6.f) ? 1 : ((Ct >= 8.f && Ct < 9.5f) ? 2 : 0);
			if (Ph == 1) { It->Sk.SlowKTick = 0.70f; }
			if (Ph == 2) { It->Sk.bStunTick = true; It->Sk.StunUntilMax = Now() + (9.5f - Ct); }
			if (Ct < 0.5f) { It->Sk.Ult = 100.f; }
			if (!bSkillTestPlaced && GS->Elapsed() >= 6.f && It->MaxHP > 0.f)   // 入ってきた機体のチームと HP が決まった後（1 本目は決まる前に置いて、敵を横に置いた）
			{
				// 味方を 1 機、人の機体の 8 m 横へ置く（リペアビームの相手 = 形 A で EN が減るのを持ち主の手元で見るため）
				for (TActorIterator<AXGearCCPawn> Jt(W); Jt; ++Jt)
				{
					if (Jt->IsPlayerControlled() || Jt->Team != It->Team || Jt->bDead) { continue; }
					Jt->PlaceAt(It->MapXY() + FVector2D(8.f, 0.f), 0.f);
					bSkillTestPlaced = true;
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 5: 味方 %s を %s の 8 m 横へ置いた"), MatchT(), *Jt->GetName(), *It->GetName());
					break;
				}
			}
			if (Ph != SkillTestPh)
			{
				SkillTestPh = Ph;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 5: %s → %s"), MatchT(), *It->GetName(), Ph == 1 ? TEXT("減速 ×0.70 を掛ける") : (Ph == 2 ? TEXT("麻痺を掛ける") : TEXT("何も掛けない")));
			}
			break;
		}
	}
	// ---- 試し（台本 18 = 形 A・HP の届き方 = docs/78 §5i-3）: 人の機体と相手を周回の道の上（拠点の外）へ置き、4 秒ごとに 人 → 敵 E0 へ 60（当てた本人だけに届く）・
	//      敵 E1 → 味方 A1 へ 45（味方の器）・12 秒ごとに E1 を人のチームの印 4 秒（器の印）。サーバーの行 = [CC-HPS]（値は届く値と同じ切り上げ）
	if (RuleTestMode() == 18 && InPlay())
	{
		AXGearCCPawn* H = nullptr;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->IsPlayerControlled() && !It->bDead && It->MaxHP > 0.f) { H = *It; break; } }
		auto Tag = [](const AXGearCCPawn* P) { return P ? (P->IsPlayerControlled() ? FString(TEXT("人")) : FString::Printf(TEXT("T%dR%d"), P->Team, P->RoleIdx)) : FString(TEXT("—")); };
		auto HPq = [](const AXGearCCPawn* P) { return P ? FMath::Clamp(FMath::CeilToInt(FMath::Max(P->HP, 0.f)), 0, 32767) : -1; };
		if (H && GS->Elapsed() >= 6.f)
		{
			if (!TestHp[0].IsValid())
			{
				TArray<AXGearCCPawn*> Foe, Ally;
				for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
				{
					if (It->IsPlayerControlled() || It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
					(It->Team == H->Team ? Ally : Foe).Add(*It);
				}
				Foe.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.RoleIdx < B.RoleIdx; });
				Ally.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.RoleIdx < B.RoleIdx; });
				if (Foe.Num() >= 2 && Ally.Num() >= 1)
				{
					TestHp[0] = H; TestHp[1] = Foe[0]; TestHp[2] = Foe[1]; TestHp[3] = Ally[0];
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 台本 18: 人 = %s（チーム %d）・E0 = %s・E1 = %s・A1 = %s"), GS->Elapsed(), *H->GetName(), H->Team, *Tag(Foe[0]), *Tag(Foe[1]), *Tag(Ally[0]));
				}
			}
			AXGearCCPawn* E0 = TestHp[1].Get();
			AXGearCCPawn* E1 = TestHp[2].Get();
			AXGearCCPawn* A1 = TestHp[3].Get();
			const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
			if (E0 && E1 && A1 && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 4)
			{
				const float El = GS->Elapsed();
				const int32 Cyc = FMath::FloorToInt(El / 4.f);
				if (Cyc != TestHpCyc)
				{
					TestHpCyc = Cyc;
					// 置き直し: 周回の道の点を順に試して、その機体の拠点の区画の外になる点へ（安全地帯の決まり = CanHarm に掛からない所）
					const auto& Pt = Bd->Loops[0].Pts;
					int32 k = 0;
					auto PutOut = [&](AXGearCCPawn* P)
					{
						for (; k < Pt.Num(); ++k) { if (FVector2D::Distance(P->MapXY(), FVector2D(Pt[k])) > 3.f) { P->PlaceAt(FVector2D(Pt[k]), 0.f); } if (!P->InOwnBaseZone()) { ++k; return true; } }
						return false;
					};
					const bool bPut = PutOut(H) && PutOut(E0) && PutOut(A1) && PutOut(E1);
					for (AXGearCCPawn* P : { E0, A1, E1 }) { if (P->HP < 300.f) { P->HP = P->MaxHP; } }
					const float D0 = ApplyDamage(E0, 60.f, H, TEXT("試し 18"));
					const float D1 = ApplyDamage(A1, 45.f, E1, TEXT("試し 18"));
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 当てた: 人 → %s %.0f（残り %d）｜ 味方が受けた: %s → %s %.0f（残り %d）｜ 置けた %d"),
					       El, *Tag(E0), D0, HPq(E0), *Tag(E1), *Tag(A1), D1, HPq(A1), bPut ? 1 : 0);
					if (Cyc % 2 == 0)
					{
						// 🔴 監査 段 4 波 4 B-3 の確かめ: 同じ刻みに E0 へもう一度（0.1 秒の間引きの窓の内 = 送り残し）→ 別の敵 E1 へ 1 回（相手が替わる）
						const float D0b = ApplyDamage(E0, 25.f, H, TEXT("試し 18"));
						const float D2 = ApplyDamage(E1, 30.f, H, TEXT("試し 18"));
						UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 二度当て: 人 → %s もう一度 %.0f（残り %d）・別の敵 %s %.0f（残り %d）"), El, *Tag(E0), D0b, HPq(E0), *Tag(E1), D2, HPq(E1));
					}
					if (Cyc % 3 == 1)
					{
						MarkFor(H->Team, E1, 4.f, true);   // スキャンの印 = HP を載せてよい
						MarkFor(H->Team, E0, 4.f, false);  // 🔴 HP の無い印（ドローンの張り付き・分身の割れと同じ）= 印の HP は届かない
						UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 印: %s を人のチームに 4 秒（HP %d）・HP の無い印 %s"), El, *Tag(E1), HPq(E1), *Tag(E0));
					}
				}
				const int32 Sl = FMath::FloorToInt(El * 4.f);
				if (Sl != TestHpSlot)
				{
					TestHpSlot = Sl;
					FString All;
					for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bIsDecoy && It->MaxHP > 0.f && !It->bDead) { All += FString::Printf(TEXT(" %s:%d"), *Tag(*It), HPq(*It)); } }
					UE_LOG(LogTemp, Warning, TEXT("[CC-HPS] t=%.2f 毎刻:%s ｜ 送った %d"), El, *All, FoeHpSent);
				}
			}
		}
	}
	// ---- 試し（台本 19 = 押し合いの相手の一覧・監査 段 4 波 4 B-2）: 3 秒ごとに、人でない機体の全部 + 分身 3 体を、周回の道の上に 1.5 m 刻みで 1 列に並べ、
	//      置いた次の回りから 3 回、「接している組（船体の半径の和より近い）のうち、押し合いの相手の一覧に入っていない組」を数える
	if (RuleTestMode() == 19 && InPlay())
	{
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2 && GS->Elapsed() >= 4.f)
		{
			TArray<AXGearCCPawn*> Np;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bDead && It->Move && It->MaxHP > 0.f && !It->IsActorBeingDestroyed()) { Np.Add(*It); } }
			Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return XGearCCDetLess(A, B); });   // 🔴 C-381
			const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 3.f);
			if (Cyc != TestPushCyc)
			{
				TestPushCyc = Cyc;
				int32 ND = 0;
				for (AXGearCCPawn* P : Np) { if (P->bIsDecoy) { ++ND; } }
				const int32 NReal = Np.Num() - ND;
				// 分身は、ジャマー（人でない）の敵のチームの機体から出す = 2 回目の並びの後のパルスが当たる側（B-1 (e) の確かめ）
				AXGearCCPawn* Jm = nullptr;
				for (AXGearCCPawn* P : Np) { if (!P->bIsDecoy && P->RoleIdx == 4) { Jm = P; break; } }
				for (int32 k = 0; ND < 3 && k < NReal; ++k) { if (!Np[k]->bIsDecoy && (!Jm || Np[k]->Team != Jm->Team)) { if (AXGearCCPawn* Dn = SpawnDecoy(Np[k], 0.f, 3.f)) { Np.Add(Dn); ++ND; } } }
				if (Jm && TestPulseT < 0.f && Cyc >= 2) { TestPulseT = GS->Elapsed(); TestPulseJ = Jm; }   // 2 回目の並びの直後に E
				const FVector2D S0 = FVector2D(Bd->Loops[0].Pts[0]), S1 = FVector2D(Bd->Loops[0].Pts[1]);
				const FVector2D Dir = (S1 - S0).GetSafeNormal();
				for (int32 k = 0; k < Np.Num(); ++k) { Np[k]->PlaceAt(S0 + Dir * (1.5f * float(k)), 0.f); }
				TestPushLeft = 4;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 19: %d 機を 1.5 m 刻みで 1 列に並べた（分身 %d）"), MatchT(), Np.Num(), ND);
			}
			for (AXGearCCPawn* P : Np) { P->SetDrive(0.f, 0.f, true); }   // 止めておく（分身も）
			if (AXGearCCPawn* Jp = TestPulseJ.Get())
			{
				const float Pt = GS->Elapsed() - TestPulseT;
				if (Jp->Move) { Jp->Move->bSkillE = (Pt >= 0.05f && Pt < 0.15f); }
				if (Pt >= 0.6f && Pt < 0.6f + 1.f / 30.f && !TestPulseLogged)
				{
					TestPulseLogged = true;
					int32 NR = 0, NRs = 0, ND2 = 0, NDs = 0;
					for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
					{
						AXGearCCPawn* E = *It;
						if (E == Jp || E->bDead || E->IsActorBeingDestroyed() || E->Team == Jp->Team) { continue; }
						if (FVector::Dist2D(E->GetActorLocation(), Jp->GetActorLocation()) > Skill::PulseRM * 100.f) { continue; }
						if (E->bIsDecoy) { ++ND2; if (E->StatusBits & 4) { ++NDs; } }
						else { ++NR; if (E->StatusBits & 4) { ++NRs; } }
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 19: パルスの後 = 封印の旗が立った 本物 %d / %d 機・分身 %d / %d 体（%s の敵で 16 m の内）"), MatchT(), NRs, NR, NDs, ND2, *Jp->GetName());
				}
			}
			if (TestPushLeft > 0)
			{
				--TestPushLeft;
				if (TestPushLeft < 3)   // 置いた回りは前の一覧のまま = 次の回りから数える
				{
					int32 NC = 0, NMiss = 0, NFull = 0, NAll = 0;
					for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
					{
						AXGearCCPawn* P = *It;
						if (P->bDead || P->IsActorBeingDestroyed() || !P->Move || !P->Move->bPushOn || !P->Hull) { continue; }
						++NAll;
						if (P->Move->NOthers >= 8) { ++NFull; }
						const FVector A = P->Hull->GetComponentLocation();
						const FVector Ea = P->Hull->GetScaledBoxExtent();
						for (TActorIterator<AXGearCCPawn> Jt(W); Jt; ++Jt)
						{
							AXGearCCPawn* O = *Jt;
							if (O == P || O->bDead || O->IsActorBeingDestroyed() || !O->Hull) { continue; }
							const FVector B = O->Hull->GetComponentLocation();
							if (FMath::Abs(A.Z - B.Z) > 300.f) { continue; }
							const FVector Eb = O->Hull->GetScaledBoxExtent();
							const float Rs = 0.5f * float(Ea.X + Ea.Y) + 0.5f * float(Eb.X + Eb.Y);
							if (FVector2D::Distance(FVector2D(A.X, A.Y), FVector2D(B.X, B.Y)) >= Rs) { continue; }
							++NC;
							if (!P->PushListDbg.Contains(O)) { ++NMiss; }
						}
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 19: 接している組 %d・押し合いの相手の一覧に無い組 %d・一覧が 8 で埋まった機体 %d ｜ 押し合う機体 %d"), MatchT(), NC, NMiss, NFull, NAll);
				}
			}
		}
	}
	// ---- 試し（台本 20 = 誤射なし・17 項の 6・docs/89 §13.2）: B のディフェンダー S（重砲 = 爆風 r 3.5 m）が A の敵 E を撃つ。弾の道に B の味方 A1・E の 2 m 横に B の味方 A2 /
	//      10 秒 = S が 3 m 先の床を撃つ（爆風の内に S 本人と A1）/ 13 秒 = B のアサルト A2 のゲートインパクト / 15 秒 = B のジャマー J のパルス / 17 秒 = [CC-FF] と HP の前後
	//      陰性対照 = xgear.CCFFTest 1（誤射の守りを外す = 同じ場面で味方と S にダメージ・効果が入る）
	if (RuleTestMode() == 20 && InPlay())
	{
		auto Pick = [&](int32 Tm, int32 Role) -> AXGearCCPawn* { for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bIsDecoy && It->Team == Tm && It->RoleIdx == Role && It->Move) { return *It; } } return nullptr; };
		AXGearCCPawn* S = Pick(1, 1);
		AXGearCCPawn* A1 = Pick(1, 2);
		AXGearCCPawn* A2 = Pick(1, 0);
		AXGearCCPawn* J = Pick(1, 4);
		AXGearCCPawn* E = Pick(0, 1);
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (S && A1 && A2 && J && E && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2)
		{
			const float T = GS->Elapsed();
			FVector2D P0 = FVector2D(Bd->Loops[0].Pts[0]), Dir(1.f, 0.f);
			for (int32 k = 0; k + 1 < Bd->Loops[0].Pts.Num(); ++k)
			{
				const FVector2D Pa = FVector2D(Bd->Loops[0].Pts[k]), Pb = FVector2D(Bd->Loops[0].Pts[k + 1]);
				if (FVector2D::Distance(Pa, Pb) >= 24.f) { P0 = Pa; Dir = (Pb - Pa).GetSafeNormal(); break; }
			}
			const FVector2D Sd(-Dir.Y, Dir.X);
			const float YawMap = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X));
			const int32 Ph = (T < 5.f) ? 0 : (T < 9.5f) ? 1 : (T < 12.5f) ? 2 : (T < 14.5f) ? 3 : (T < 17.f) ? 4 : 5;
			auto Put = [&](AXGearCCPawn* P, const FVector2D& At) { if (FVector2D::Distance(P->MapXY(), At) > 1.f) { P->PlaceAt(At, YawMap); } };
			AXGearCCPawn* All[5] = { S, A1, A2, J, E };
			for (AXGearCCPawn* P : All) { P->SetDrive(0.f, 0.f, true); P->Move->bFire = false; P->Move->bSkillE = false; P->Move->bSkillF = false; }
			if (E->HP < 500.f) { E->HP = E->MaxHP; }   // 的は倒さない（置き直しを起こさない）
			if (Ph != SkillTestPh && Ph >= 1)
			{
				SkillTestPh = Ph;
				if (Ph == 1) { TestFFHP[0] = S->HP; TestFFHP[1] = A1->HP; TestFFHP[2] = A2->HP; TestFFHP[3] = J->HP; TestFFShots0 = ShotsFired; }
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 20: 段 %d（1 = 弾の道と爆風の内に味方 / 2 = 自分の爆風 / 3 = ゲートインパクト / 4 = パルス / 5 = 数える）"), MatchT(), Ph);
			}
			auto AimAt = [&](const FVector& Tg)
			{
				const FVector Fw = (Tg - S->GetActorLocation()).GetSafeNormal();
				const FRotator Rt = (Tg - S->MuzzleWorld(Fw)).Rotation();
				S->Move->FireYawDeg = Rt.Yaw;
				S->Move->FirePitchDeg = Rt.Pitch;
				S->Move->bFire = true;
			};
			if (Ph == 1)
			{
				Put(S, P0); Put(A1, P0 + Dir * 10.f); Put(E, P0 + Dir * 20.f); Put(A2, P0 + Dir * 20.f + Sd * 2.f);
				Put(J, P0 - Dir * 30.f);
				AimAt(E->GetActorLocation() + FVector(0.f, 0.f, 40.f));
			}
			else if (Ph == 2)
			{
				Put(S, P0); Put(A1, P0 + Dir * 1.f + Sd * 1.6f); Put(E, P0 + Dir * 20.f); Put(A2, P0 - Dir * 14.f);
				// S の 3 m 先の床（下へ線を引いて床の点を取る）
				FHitResult Hf;
				FCollisionObjectQueryParams Ow;
				Ow.AddObjectTypesToQuery(ECC_WorldStatic);
				const FVector Fw(Dir.X, -Dir.Y, 0.f);   // 盤面の座標（y は北が正）→ 世界（y は逆）
				const FVector Ft = S->GetActorLocation() + Fw * 300.f;
				if (W->LineTraceSingleByObjectType(Hf, Ft + FVector(0.f, 0.f, 200.f), Ft - FVector(0.f, 0.f, 600.f), Ow)) { AimAt(Hf.ImpactPoint); }
			}
			else if (Ph == 3)
			{
				Put(A2, P0); Put(A1, P0 + Sd * 6.f); Put(S, P0 - Dir * 6.f); Put(E, P0 + Dir * 8.f);
				A2->Sk.Ult = FMath::Max(A2->Sk.Ult, 100.f);
				A2->Move->bSkillF = (T >= 13.f && T < 13.1f);
			}
			else if (Ph == 4)
			{
				Put(J, P0); Put(A1, P0 + Sd * 6.f); Put(S, P0 - Dir * 6.f); Put(A2, P0 - Sd * 6.f); Put(E, P0 + Dir * 8.f);
				J->Move->bSkillE = (T >= 15.f && T < 15.1f);
			}
			else if (Ph == 5 && !TestFFLogged)
			{
				TestFFLogged = true;
				LogFF(TEXT("台本 20"));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 20: HP の前と後 = S %.0f → %.0f・A1 %.0f → %.0f・A2 %.0f → %.0f・J %.0f → %.0f ｜ S が撃った %lld 発"),
				       MatchT(), TestFFHP[0], S->HP, TestFFHP[1], A1->HP, TestFFHP[2], A2->HP, TestFFHP[3], J->HP, ShotsFired - TestFFShots0);
			}
		}
	}
	// ---- 試し（台本 7 = 形 A の T4a）: 人の機体の進む先 30 m に、16 秒ごとに 敵の結晶の壁（周期の 2 秒・4 秒で崩れる）と 敵のアンカーフィールド（周期の 10 秒）を出す ----
	if (RuleTestMode() == 7 && InPlay())
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (!It->IsPlayerControlled() || It->bDead || !It->Move) { continue; }
			const float Ct = FMath::Fmod(GS->Elapsed(), 16.f);
			const int32 Ph = (Ct >= 2.f && Ct < 3.f) ? 1 : ((Ct >= 10.f && Ct < 11.f) ? 2 : 0);
			if (Ph != SkillTestPh)
			{
				SkillTestPh = Ph;
				FVector Dir = It->Move->Velocity.GetSafeNormal2D();
				if (Dir.IsNearlyZero()) { Dir = It->GetActorForwardVector().GetSafeNormal2D(); }
				const FVector C0 = It->GetActorLocation() + Dir * 3000.f;
				FCollisionObjectQueryParams Obj;
				Obj.AddObjectTypesToQuery(ECC_WorldStatic);
				FHitResult H;
				const bool bFloor = W->LineTraceSingleByObjectType(H, C0 + FVector(0.f, 0.f, 600.f), C0 - FVector(0.f, 0.f, 1500.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCSkillTest7), false));
				if (Ph == 1 && bFloor)
				{
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), H.ImpactPoint, FRotator(0.f, Dir.Rotation().Yaw, 0.f), SP))
					{
						const float Solid = Now() + Skill::WallWindupSec + Skill::WallGrowSec;
						Wl->ServerInit(1 - It->Team, Solid, Solid + 4.f, 31);
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 7: %s の進む先 30 m に敵の結晶の壁（固まる t=%.2f・崩れる t=%.2f）"), MatchT(), *It->GetName(), MatchT() + 1.f, MatchT() + 5.f);
					}
				}
				else if (Ph == 2 && bFloor)
				{
					FXGearCCField Fd;
					Fd.Pos = H.ImpactPoint + FVector(0.f, 0.f, 80.f);
					Fd.R = Skill::AnchorRM;
					Fd.EndTime = Now() + Skill::AnchorSec;
					Fd.Kind = 2;
					Fd.Team = int8(1 - It->Team);
					GS->Fields.Add(Fd);
					FieldOwners.Add(nullptr);
					FieldHP.Add(0.f);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 7: %s の進む先 30 m に敵のアンカーフィールド（r %.0f m・%.0f 秒）"), MatchT(), *It->GetName(), Fd.R, Skill::AnchorSec);
				}
				else if (Ph != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 7: 進む先 30 m に床が無い（この周期は出さない）"), MatchT()); }
			}
			break;
		}
	}
	// ---- 試し（台本 9）: 6 秒ごとに、両チームの器に「相手チームの全機」の印を 3 秒 付ける（形 A = 敵の器が手元に届かない事を見る）----
	if (RuleTestMode() == 9 && InPlay())
	{
		const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 6.f) + 100;
		if (Cyc != SkillTestPh)
		{
			SkillTestPh = Cyc;
			int32 Nm[2] = { 0, 0 };
			for (int32 t = 0; t < 2; ++t)
			{
				AXGearCCTeamState* Ts = TeamSt[t].Get();
				if (!Ts) { continue; }
				for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bDead && It->Team != t) { Ts->ServerMark(*It, Now() + 3.f, false); } }
				Nm[t] = Ts->Marks.Num();
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 9: 両チームの器に印を付けた（A の器の印 %d・B の器の印 %d）"), MatchT(), Nm[0], Nm[1]);
		}
	}
	// ---- 試しの口（tune2・xgear.CCRigPlaceHatch）: N 秒ごと（+ 0.30 秒）に、人の機体を落とし口 0 の上へ置く = 「置けない所で Q」の手元の合図の証人 ----
	if (XGearCCCfg::RigPlaceHatchSec() > 0.f && InPlay() && XGearCCExt::NumHatches() > 0 && GS->Elapsed() >= 0.30f)
	{
		static int32 RigHatchPh = -1;
		const int32 CycH = FMath::FloorToInt((GS->Elapsed() - 0.30f) / XGearCCCfg::RigPlaceHatchSec());
		FVector2D Hc = FVector2D::ZeroVector; float HzT = 0.f, HzF = 0.f, HSz = 0.f;
		if (CycH != RigHatchPh && XGearCCExt::GetHatch(0, Hc, HzT, HzF, HSz))
		{
			RigHatchPh = CycH;
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (!It->IsPlayerControlled() || It->bDead || !It->Move || It->MaxHP <= 0.f) { continue; }
				It->PlaceAt(Hc, 0.f);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 試しの口: %s を落とし口 %s の上へ置いた（盤面 %.1f, %.1f・xgear.CCRigPlaceHatch）"), MatchT(), *It->GetName(), *XGearCCExt::HatchName(0), Hc.X, Hc.Y);
			}
		}
	}
	// ---- 試し（台本 12 = 形 A の飛行・空洞の上）: 30 秒ごとに、人の機体を周回の道の 1 点へ道の横向きに置く（手元は xgear.CCNetAutoSkill 4）----
	if (RuleTestMode() == 12 && InPlay())
	{
		const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 30.f) + 200;
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (Cyc != SkillTestPh && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2)
		{
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				if (!It->IsPlayerControlled() || It->bDead || !It->Move || It->MaxHP <= 0.f) { continue; }
				SkillTestPh = Cyc;
				const FVector2D S0 = Bd->Loops[0].Pts[0], S1 = Bd->Loops[0].Pts[1];
				const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(S1.Y - S0.Y, S1.X - S0.X)) - 90.f;
				It->Move->bFlying = false; It->Move->bAutoLand = false; It->Move->bFlyDesc = false; It->Move->FlyGraceT = 0.f; It->Move->FlyEN = 100.f;
				It->PlaceAt(S0, Yaw);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 12: %s を周回の道の 1 点へ横向きに置いた"), MatchT(), *It->GetName());
				break;
			}
		}
	}
	// ---- 試し（台本 13 = 形 A の T4b・押し）: 10 秒ごとに、人の機体を横へ押す（周期の 3 秒 = 突進が触れた強さ・7 秒 = ゲートインパクトの強さ）----
	if (RuleTestMode() == 13 && InPlay())
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (!It->IsPlayerControlled() || It->bDead || !It->Move) { continue; }
			const float Ct = FMath::Fmod(GS->Elapsed(), 10.f);
			const int32 Ph = (Ct >= 3.f && Ct < 4.f) ? 1 : ((Ct >= 7.f && Ct < 8.f) ? 2 : 0);
			if (Ph != SkillTestPh)
			{
				SkillTestPh = Ph;
				const FVector Rt = It->GetActorRightVector();
				if (Ph == 1) { It->Move->AddPush(FVector2D(Rt.X, Rt.Y), Skill::DashPushMps * 100.f, Skill::DashPushSec); }
				if (Ph == 2) { It->Move->AddPush(FVector2D(-Rt.X, -Rt.Y), 2.f * Skill::ImpactPushM * 100.f / Skill::ImpactPushSec, Skill::ImpactPushSec); }
				if (Ph != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 13: %s を横へ押した（%s）"), MatchT(), *It->GetName(), Ph == 1 ? TEXT("突進が触れた強さ = 4.8 m") : TEXT("ゲートインパクトの強さ = 14 m")); }
			}
			break;
		}
	}
	// ---- 試し（台本 15 = 形 A・影分身が敵のクライアントから見分けられない事）: 10 秒ごとに、人でないジャマーが影分身を出す ----
	if (RuleTestMode() == 15 && InPlay())
	{
		const float Ct = FMath::Fmod(GS->Elapsed(), 10.f);
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (It->IsPlayerControlled() || It->bIsDecoy || It->bDead || It->RoleIdx != 4 || !It->Move) { continue; }
			It->Move->bSkillQ = (Ct >= 2.f && Ct < 2.2f);
			It->Sk.CloneReadyAt = FMath::Min(It->Sk.CloneReadyAt, Now() + 7.f);   // 試し: 10 秒の周期で出せるように
		}
	}
	// ---- 試し（台本 16 = 倒れる橋。xgear.CCEndgameSec 10 と一緒に）----
	//   3 秒: 橋 0 の足跡を 2 m 刻みで歩いて床と「倒れ切った葉までの余白」を数える → 飛ぶ機体 Op（葉が通る）・同じ足跡の地上の機体 G（葉が届かない = 対照）・外の機体 X（対照）を置く
	//   22 秒: Op が飛ぶ（床 + 12 m）→ 葉が降りてくる → 外へ押される
	if (RuleTestMode() == 16 && InPlay() && XGearCCExt::NumBridges() > 0)
	{
		TArray<AXGearCCPawn*> Np;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bIsDecoy && It->Move && !It->IsPlayerControlled()) { Np.Add(*It); } }
		Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetName() < B.GetName(); });
		FVector2D Pv, Sp;
		float Len = 0.f, Hw = 0.f;
		const bool bFrame = XGearCCExt::BridgeFallFrame(0, Pv, Sp, Len, Hw);
		const FVector2D Sd(-Sp.Y, Sp.X);
		auto Pt = [&](float U, float V) { return Pv + Sp * U + Sd * V; };
		auto InFoot = [&](const FVector& L, float& OutU) { const FVector2D D = FVector2D(L.X, L.Y) - Pv; OutU = float(FVector2D::DotProduct(D, Sp)); return OutU >= 0.f && OutU <= Len && FMath::Abs(float(FVector2D::DotProduct(D, Sd))) <= Hw; };
		if (SkillTestPh != 316 && GS->Elapsed() >= 3.f && bFrame && Np.Num() >= 4)
		{
			SkillTestPh = 316;
			AXGearCCPawn* Op = nullptr;
			TArray<AXGearCCPawn*> Gd;
			for (AXGearCCPawn* P : Np) { if (!Op && P->RoleIdx == 3) { Op = P; } else { Gd.Add(P); } }
			AXGearCCPawn* G = Gd[0];
			AXGearCCPawn* Xo = Gd[1];
			// 置く = 倒れ切った葉の下面の 2 m 上から床を探す（= 橋の下の一番上の床）。床が在れば true
			auto PutL = [&](AXGearCCPawn* P, const FVector2D& Wc, float U) -> bool
			{
				P->PlaceAtLevel(FVector2D(Wc.X / 100.f, -Wc.Y / 100.f), 0.f, XGearCCExt::BridgeLeafZCm(0, FMath::Clamp(U, 0.f, Len), 0.f) / 100.f - 1.f);
				float Zf = 0.f;
				const FVector L = P->GetActorLocation();
				return P->Move->FlyFloorBelow(L, 0.f, Zf) && FMath::Abs(float(L.Z) - Zf) < 400.f;
			};
			int32 NFloor = 0, NLow = 0, NOnLeaf = 0;
			FString LowList;
			float Cmin = 1.e9f, Umin = 0.f, Vmin = 0.f, Uf = -1.f, Vf = 0.f, Cf = 0.f, Ug = -1.f, Vg = 0.f, Cg = 0.f;
			for (float U = 200.f; U < Len - 100.f; U += 200.f)
			{
				for (float V = -400.f; V <= 400.f; V += 200.f)
				{
					if (!PutL(G, Pt(U, V), U)) { continue; }
					const float C = XGearCCExt::BridgeLeafZCm(0, U, 0.f) - float(G->GetActorLocation().Z);
					if (C < -300.f) { ++NOnLeaf; continue; }   // 立っている葉の根元に乗った読み（床ではない）
					++NFloor;
					if (C <= Skill::BridgePushEndM * 100.f) { ++NLow; if (NLow <= 6) { LowList += FString::Printf(TEXT(" (%.0f,%.0f):%.1f"), U / 100.f, V / 100.f, C / 100.f); } }
					if (C < Cmin) { Cmin = C; Umin = U; Vmin = V; }
					// 飛ぶ機体の場所 = 地上での余白が 5〜16 m（床 + 12 m を飛ぶと葉が通る）・背骨の上。地上の対照 = 同じ条件で、そこから 6 m 以上離れた所
					if (C >= 500.f && C <= 1600.f && FMath::Abs(V) < 1.f && Uf < 0.f) { Uf = U; Vf = V; Cf = C; }
					else if (C >= 500.f && Uf >= 0.f && Ug < 0.f && FVector2D(U - Uf, V - Vf).Size() >= 600.f) { Ug = U; Vg = V; Cg = C; }
				}
			}
			bool bOp = false, bG = false, bX = false;
			float Vx = 0.f;
			const float Ux = FMath::Max(Uf, 600.f);
			for (int32 k = 0; k < 2 && !bX; ++k) { Vx = (k == 0 ? 1.f : -1.f) * (Hw + 900.f); bX = PutL(Xo, Pt(Ux, Vx), Ux); }
			// ---- 壁と着地点（機体を置く前に読む）= 同じ姿勢で、決まりを 1（足跡の全部）・2（高さで決める）・0（切る）で読む（同じランの中の A / B）----
			const int32 Old = XGearCCExt::FallRule();
			const float Sgn = (Vx >= 0.f) ? 1.f : -1.f;
			const float YawIn = FMath::RadiansToDegrees(FMath::Atan2(-Sgn * Sd.Y, -Sgn * Sd.X));   // 横から背骨へ向く
			auto Try = [&](AXGearCCPawn* P, int32 Rule) -> int32
			{
				XGearCCExt::SetFallRule(Rule);
				FVector C; float Y2 = 0.f; uint8 Mk = 0;
				const bool b = AXGearCCWall::FindPlace(W, P, YawIn, -25.f, true, C, Y2, Mk);   // 縦置き = 照準の向きに並ぶ = 足跡をまたぐ
				XGearCCExt::SetFallRule(Old);
				return b ? int32(FMath::CountBits(uint64(Mk))) : 0;
			};
			int32 In1 = -1, In2 = -1, In0 = -1, Ed1 = -1, Ed0 = -1;
			bool bLand1 = false, bLand0 = false;
			PutL(G, Pt(Ux, -Sgn * (Hw + 2500.f)), Ux);   // 走査に使った機体を、壁の読みの邪魔にならない所へ
			if (bX)
			{
				if (PutL(Xo, Pt(Ux, Sgn * Skill::WallRangeMinM * 100.f), Ux)) { In1 = Try(Xo, Old); In2 = Try(Xo, 2); In0 = Try(Xo, 0); }   // 壁の中心 = 背骨の上
				PutL(Xo, Pt(Ux, Vx), Ux);
				Ed1 = Try(Xo, Old); Ed0 = Try(Xo, 0);                                                                                          // 壁の中心 = 縁の 1 m 外
				const FVector2D Cw = Pt(Ux, 0.f);
				bLand1 = Xo->Move->FlyPointAllowed(Cw);
				XGearCCExt::SetFallRule(0);
				bLand0 = Xo->Move->FlyPointAllowed(Cw);
				XGearCCExt::SetFallRule(Old);
			}
			if (Op && Uf >= 0.f) { bOp = PutL(Op, Pt(Uf, Vf), Uf); }
			if (Ug >= 0.f) { bG = PutL(G, Pt(Ug, Vg), Ug); }
			TestBr[0] = Op ? Op : G; TestBr[1] = Xo; TestBr[2] = G;
			for (int32 i = 0; i < 3; ++i) { TestBrAt[i] = TestBr[i]->GetActorLocation(); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16: 橋 0 の足跡の床 = %d 点（2 m 刻み）・倒れ切った葉までの余白の最小 %.1f m（軸から %.0f m・横 %.0f m）・葉が降りてくる床（余白 %.0f m 以下）%d 点%s・立った葉に乗った読み %d 点 ｜ 飛ぶ機体 Op = %s（床 %d・軸から %.0f m・地上での余白 %.1f m）・地上の対照 G = %s（床 %d・軸から %.0f m・余白 %.1f m）・外の対照 X = %s（横 %.0f m・床 %d）"),
			       MatchT(), NFloor, Cmin / 100.f, Umin / 100.f, Vmin / 100.f, Skill::BridgePushEndM, NLow, *LowList, NOnLeaf, Op ? *Op->GetName() : TEXT("無い"), bOp ? 1 : 0, Uf / 100.f, Cf / 100.f, *G->GetName(), bG ? 1 : 0, Ug / 100.f, Cg / 100.f, *Xo->GetName(), Vx / 100.f, bX ? 1 : 0);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16 の壁: 中心が足跡の中 = 決まり %d で節 %d・高さで決める形（2）で %d・切る（0）と %d ｜ 中心が縁の外（節の一部が内）= 節 %d（切ると %d）｜ 足跡の中を着地点に選べる %d（切ると %d）"),
			       MatchT(), Old, In1, In2, In0, Ed1, Ed0, bLand1 ? 1 : 0, bLand0 ? 1 : 0);
		}
		if (SkillTestPh == 316 && TestBr[0].IsValid() && TestBr[1].IsValid() && TestBr[2].IsValid())
		{
			const float El = GS->Elapsed();
			if (TestBr[0]->Move->bFlightRole) { TestBr[0]->Move->bSkillAlt = (El >= 22.f && El < 22.1f); }
			const int32 Slot = FMath::FloorToInt(El);
			if (Slot != TestSlot && El >= 4.f)
			{
				TestSlot = Slot;
				const FVector L0 = TestBr[0]->GetActorLocation(), L1 = TestBr[1]->GetActorLocation(), L2 = TestBr[2]->GetActorLocation();
				float Ua = 0.f, Ub = 0.f;
				const bool bIn0 = InFoot(L0, Ua), bIn2 = InFoot(L2, Ub);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 橋: 立ち具合 %.3f ｜ Op 飛行 %d・足跡の内 %d・動いた %.2f m・HP %.0f / %.0f・落下中 %d・葉までの余白 %.1f m ｜ X 動いた %.2f m ｜ G 足跡の内 %d・動いた %.2f m・葉までの余白 %.1f m ｜ 押した %d 回"),
				       MatchT(), XGearCCExt::BridgeUpFrac(0), TestBr[0]->Move->bFlying ? 1 : 0, bIn0 ? 1 : 0, float(FVector::Dist2D(L0, TestBrAt[0])) / 100.f, TestBr[0]->HP, TestBr[0]->MaxHP, TestBr[0]->Move->bDropping ? 1 : 0,
				       bIn0 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ua, -1.f) - float(L0.Z)) / 100.f, 999.f) : 999.f, float(FVector::Dist2D(L1, TestBrAt[1])) / 100.f,
				       bIn2 ? 1 : 0, float(FVector::Dist2D(L2, TestBrAt[2])) / 100.f, bIn2 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ub, -1.f) - float(L2.Z)) / 100.f, 999.f) : 999.f, BridgePushes);
			}
		}
	}
	// ---- 試し（台本 25 = 形 A・docs/78 §5t）: 12 秒ごとに、人の機体へ 2 秒 = 前 11 m から向かってくる敵の進む壁 / 6 秒 = 味方の道 / 9 秒 = 敵の道（押し出しと道の戻しを形 A で数える）----
	if (RuleTestMode() == 25 && InPlay())
	{
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			AXGearCCPawn* H = *It;
			if (!H->IsPlayerControlled() || H->bDead || !H->Move || H->MaxHP <= 0.f || H->InOwnBaseZone()) { continue; }
			const float El = GS->Elapsed();
			const int32 Cyc = FMath::FloorToInt(El / 12.f);
			const float Ct = El - 12.f * float(Cyc);
			const int32 Ev = (Ct >= 2.f && Ct < 2.5f) ? 1 : ((Ct >= 6.f && Ct < 6.5f) ? 2 : ((Ct >= 9.f && Ct < 9.5f) ? 3 : 0));
			const int32 Key = Cyc * 4 + Ev;
			if (Ev != 0 && Key != SkillTestPh)
			{
				SkillTestPh = Key;
				const FVector L = H->GetActorLocation();
				const float Yaw = float(H->GetActorRotation().Yaw);
				const FVector Fw = H->GetActorForwardVector();
				if (Ev == 1)
				{
					const FVector C0 = L + FVector(Fw.X, Fw.Y, 0.f).GetSafeNormal() * 1100.f;
					float Zf = 0.f;
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AXGearCCWall* Wl = AXGearCCWall::WaveFloorOK(W, C0, H->Move->FloorZCm, Zf) ? W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), FVector(C0.X, C0.Y, Zf), FRotator(0.f, Yaw + 180.f, 0.f), SP) : nullptr;
					if (Wl)
					{
						Wl->WaveOwner = H;   // 置いた機体 = 人（倒れたら止まる）
						Wl->ServerInitWave(1 - H->Team, FVector(C0.X, C0.Y, Zf), Yaw + 180.f, Now(), Alt::WaveSpeedMps * 100.f, Alt::WaveMaxM * 100.f);
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 25: 人 %s の前 11 m から向かってくる敵の進む壁 %s"), MatchT(), *H->GetName(), Wl ? TEXT("を出した") : TEXT("→ 床が無い（この周期は出さない）"));
				}
				else
				{
					FXGearCCField Fd;
					Fd.Pos = L - FVector(Fw.X, Fw.Y, 0.f).GetSafeNormal() * 400.f;   // 人の 4 m 後ろから前へ
					Fd.Yaw = Yaw;
					Fd.Len = Alt::RoadLenM;
					Fd.R = Alt::RoadHalfWM;
					Fd.StartTime = Now() + Alt::RoadDelaySec;
					Fd.EndTime = Fd.StartTime + 2.5f;
					Fd.Kind = 6;
					Fd.Team = int8(Ev == 2 ? H->Team : 1 - H->Team);
					Fd.AllyPct = uint8(FMath::RoundToInt(Alt::RoadAllyK * 100.f));
					Fd.FoePct = uint8(FMath::RoundToInt(Alt::RoadFoeK * 100.f));
					GS->Fields.Add(Fd);
					FieldOwners.Add(nullptr);
					FieldHP.Add(0.f);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 25: 人 %s の向きへ %s の道（2.5 秒）"), MatchT(), *H->GetName(), Ev == 2 ? TEXT("味方") : TEXT("敵"));
				}
			}
			break;
		}
	}
	// ---- 2. 機体ごとのスキル ----
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->Move) { continue; }
		FXGearCCSkillState& K = P->Sk;
		if (RuleTestMode() == 26 && P->IsPlayerControlled() && (P->Move->SkillEdge & 1) != 0 && GS && GS->MatchStartTime >= 0.f)   // 🔴 監査 β §5t 3 巡目の陰性対照
		{
			const float Ct = FMath::Fmod(GS->Elapsed(), 12.f);
			if (Ct >= 4.3f && Ct < 5.0f) { K.SilenceT = FMath::Max(K.SilenceT, 0.4f); ++Test26Silences; UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 26: %s の Q の回りに封印（もう一度 Q を規則が退ける = 運動の予測が残らない事を見る）"), GS->Elapsed(), *P->GetName()); }
		}
		const bool bCan = !P->bDead && !P->Move->bFrozen && !P->Move->bStun && K.SilenceT <= 0.f;
		const float EN0 = K.EN;
		const uint8 Edge = P->Move->SkillEdge;
		P->Move->SkillEdge = 0;
		if (P->bIsDecoy) { continue; }   // 影分身はスキルを持たない
		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 4) { TickJammer(P, Dt, bCan, Edge); }
		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 2) { TickSupport(P, Dt, bCan, Edge); }
		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); TickDefenderFields(P, bCan, Edge); }
		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 3) { TickOperator(P, Dt, bCan, Edge); }
		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 0) { TickAssault(P, Dt, bCan, Edge); }
		if ((R5t & 1) != 0) { TickAlt(P, Dt, bCan, !P->bDead && !P->Move->bFrozen && !P->Move->bStun, Edge); }   // 🔴 §5t: 右クリック（封印 = 始めるのだけ止める・麻痺 = 止める）
		else if (K.bAltOn || K.bCloakOn) { K.bAltOn = false; K.bCloakOn = false; }
		// EN: 1.5 秒使わないと 12 /s で戻る
		if (K.EN >= EN0) { K.ENIdleT += Dt; if (K.ENIdleT >= Skill::EnRegenWaitSec) { K.EN = FMath::Min(100.f, K.EN + Skill::EnRegenPerSec * Dt); } }
		// 奥の手: +1 /s・コアの内部に居る間 +1 /s・与ダメと回復 40 ごとに +1（UltAcc）
		if (!P->bDead) { K.Ult = FMath::Min(100.f, K.Ult + Dt * (InCore(P) ? 2.f : 1.f) + K.UltAcc); }
		K.UltAcc = 0.f;
	}
	if (RiHealShots.Num() > 0) { TickHealShots(); }   // 🔴 RI1 段 2: 飛んでいる回復の弾（撃った人の生死・役と関係なく届く）
	// ---- 3. 区画（回復）----
	for (int32 i = GS->Fields.Num() - 1; i >= 0; --i)
	{
		const FXGearCCField& Fd = GS->Fields[i];
		if (Now() >= Fd.EndTime)
		{
			if (Fd.Kind == 7 && Fd.FoePct > 100 && Now() < Fd.EndTime + Ri::SlowRemoveLagSec) { continue; }   // 🔴 Rb 2026-12-28 23:27: 下と同じ = 効きの終わりは刻みの時計・配列から外すのは + 0.5 秒
			if (Fd.Kind == 8 && Now() < Fd.EndTime + Ri::SlowRemoveLagSec) { continue; }   // 🔴 RI1 段 2（監査 破-2）: 効きの終わり = 終わりの時刻（刻みの OnField）・配列から外すのは + 0.5 秒（先を踏むクライアントの刻みが終わりを跨げる）
			if (Fd.Kind == 4)
			{
				// サテライトレイ: 前触れの終わり = 中心 350・縁 40%（敵対の効果の口を通る = 拠点の安全地帯の中には効かない）
				const bool bBar = Fd.StartTime > 0.f;   // 🔴 docs/78 §5z-15: 衛星攻撃の 1 発（予告の始まりの時刻つき）
				const float BarDmg = XGearCCCfg::AltP(TEXT("BarrageDamage"), Tune::BarrageDamage), BarGap = XGearCCCfg::AltP(TEXT("BarrageHitGapSec"), Tune::BarrageHitGapSec);
				AXGearCCPawn* Ow = FieldOwners.IsValidIndex(i) ? FieldOwners[i].Get() : nullptr;
				int32 NHit = 0;
				for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
				{
					AXGearCCPawn* T2 = *It;
					if (T2->bDead || int32(Fd.Team) == T2->Team) { continue; }
					const FVector Dd = T2->GetActorLocation() - FVector(Fd.Pos);
					const float D2 = float(Dd.Size2D()) / 100.f;
					if (D2 > Fd.R || FMath::Abs(Dd.Z) > (bBar ? Tune::BarrageTopM * 100.f : 600.f)) { continue; }
					if (bBar && Now() - T2->Sk.BarrageHitAt < BarGap - 0.05f) { ++TuneBarrageGapSkips; continue; }   // 同じ相手へ続けざまに入れない
					SetHitSource(FVector(Fd.Pos));   // 🔴 監査 段 6 b C-4: 当たりの源 = レイの中心
					const float Dm = bBar ? ApplyDamage(T2, BarDmg * FMath::Lerp(1.f, Tune::BarrageEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT("衛星攻撃")) : ApplyDamage(T2, Skill::RayDamage * FMath::Lerp(1.f, Skill::RayEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT("サテライトレイ"));
					if (Dm > 0.f)
					{
						if (Ow && XGearCCSkillHitMsg()) { Ow->ClientHit(T2, Dm, T2->bDead); }   // P1 VFX 第 2 段
						if (bBar) { T2->Sk.BarrageHitAt = Now(); ++TuneBarrageHits; }
						++NHit; ++RayHits;
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f サテライトレイが当たった %s（中心から %.2f m・%.1f）"), MatchT(), *T2->GetName(), D2, Dm);
					}
				}
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f サテライトレイの着弾（当たった %d 機）"), MatchT(), NHit);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 区画が消えた（種類 %d・r %.0f m）"), MatchT(), int32(Fd.Kind), Fd.R);
			GS->Fields.RemoveAt(i); FieldOwners.RemoveAt(i); FieldHP.RemoveAt(i);
			continue;
		}
		if (Fd.Kind == 8) { TickStakeField(i, Dt); continue; }   // 🔴 RI1 段 2: スローフィールドの突き出し 150・毎秒 40（XGearCCSkillsRi.cpp）
		if (Fd.Kind == 1)
		{
			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
			{
				AXGearCCPawn* T = *It;
				if (T->bDead || T->Team != Fd.Team) { continue; }
				const FVector D = T->GetActorLocation() - FVector(Fd.Pos);
				if (D.Size2D() <= Fd.R * 100.f && FMath::Abs(D.Z) <= 600.f) { Heal(T, Skill::RecoverFieldHps * Dt, FieldOwners[i].Get()); }
			}
		}
	}
	TickBarrages();   // 🔴 docs/78 §5z-15: 衛星攻撃の予告を順に出す
	TickPanels();   // 🔴 docs/78 §5z-15: 加速パネルを踏んだ味方
	const float PanelKNow = XGearCCCfg::AltP(TEXT("PanelK"), Tune::PanelK);
	// ---- 4. 集めた効果を、運動の状態（両側で同じ刻みを踏む）と、見えの欄と、持ち主の計器へ ----
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (!P->Move) { continue; }
		FXGearCCSkillState& K = P->Sk;
		P->Move->bStun = K.bStunTick && !P->bDead;
		P->Move->bNoBoost = false;
		P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f) * ((Now() < K.MirageUntil) ? ((K.MirageK > 0.f) ? K.MirageK : Skill::MirageSpeedK) : 1.f) * 100.f)) / 100.f;   // 0.01 刻み（配る値と同じ）
		if ((RTune & 128) == 0 && Now() < K.PanelUntil) { P->Move->SpeedK = float(FMath::RoundToInt(FMath::Min(P->Move->SpeedK * PanelKNow, 2.55f) * 100.f)) / 100.f; }   // 🔴 docs/78 §5z-15: 加速パネル（枝で掛ける = 前の式は変えない）
		if (XGearCCCfg::RigSpeedK1()) { P->Move->SpeedK = 1.f; }   // 試しの口（tune2）
		K.bDmgBuff = K.bDmgBuffTick;
		const uint16 RiPrevSB = P->StatusBits;   // 🔴 RI1 段 2: 杭に触れた回数（旗 128 の立ち上がり）を数える
		P->Move->bSilence = (K.SilenceT > 0.f) && !P->bDead;   // 🔴 段 4 波 4: 封印は運動の状態にも（突進・飛行の「使える」が両側で合う）
		P->StatusBits = (P->Move->bStun ? 1 : 0) | ((K.SlowKTick < 1.f || P->Move->bInSlowField) ? 2 : 0) | (K.SilenceT > 0.f ? 4 : 0) | ((Now() < K.ArmorBreakUntil) ? 8 : 0)
			| (((RTune & 128) != 0 && Now() < K.BreakBuffUntil && !P->bDead) ? 16 : 0) | (((RTune & 128) != 0 && P->Move->PanT > 0.f && !P->bDead) ? 32 : 0);   /* 🔴 docs/78 §5z-17: 16 = アーマーブレイクの構え（使った本人のオーラ）/ 32 = 加速パネルの加速中（見えだけ）*/
		if ((RRi & 7) != 0)   // 🔴 RI1 段 2（§14.2・§14.4・段 2b）: 128 場の上か出て 2 秒の内で遅い / 256 オーバードライブ / 512 過熱（口 0 = 前の式のまま）
		{
			P->StatusBits = uint16(P->StatusBits | RiStatusBits(P));
			// 🔴 実装の監査 2 巡目 破-3: 数えるのは本物の機体だけ（分身 = 遅かった秒を別の数へ）。触れた回数 = 触れ始め（サーバーの触れた刻みの数が増えたフレーム・前の触れから 0.25 秒より後）
			//    = 形 A の人の機体は入力の届き方で刻みが 1 フレームに偏る（刻みの無いフレームを「離れた」と読まない）。旗 128 の立ち上がり = 遅くなった回数
			if (P->bIsDecoy) { if ((P->StatusBits & 128) != 0) { RiStakeSlowSecDecoy += double(Dt); } }
			else
			{
				if ((P->StatusBits & 128) != 0) { RiStakeSlowSec += double(Dt); if ((RiPrevSB & 128) == 0) { ++RiSlowOnN; } }
				const int64 TsNow = P->Move->StakeTouchSteps;
				const int64* TsPrev = RiTouchStepsPrev.Find(P);   // 初めて見た機体 = 数えない（前の値を置くだけ）
				if (TsPrev && TsNow > *TsPrev)
				{
					const float* LastT = RiTouchLastT.Find(P);
					if (!LastT || Now() - *LastT > 0.25f) { ++RiStakeTouchN; }
					RiTouchLastT.Add(P, Now());
				}
				RiTouchStepsPrev.Add(P, TsNow);
			}
		}
		P->BeamAlly = K.BeamAlly.Get();
		P->BeamFoe = K.BeamFoe.Get();
		P->NetSkill.EN = uint8(FMath::RoundToInt(FMath::Clamp(K.EN, 0.f, 100.f)));
		P->NetSkill.Ult = uint8(FMath::FloorToInt(FMath::Clamp(K.Ult, 0.f, 100.f)));
		{
			// 🔴 段 6 b: 状態の終わりの時刻・復帰の時刻（持ち主だけの計器 = 敵に配らない）。変わり目だけ書く
			const float SealEnd = (K.SilenceT > 0.f && !P->bDead) ? Now() + K.SilenceT : 0.f;
			if (FMath::Abs(SealEnd - P->NetSkill.SealUntil) > 0.08f) { P->NetSkill.SealUntil = SealEnd; }
			const float BreakEnd = (Now() < K.ArmorBreakUntil && !P->bDead) ? K.ArmorBreakUntil : 0.f;
			if (P->NetSkill.BreakUntil != BreakEnd) { P->NetSkill.BreakUntil = BreakEnd; }
			const float StunEnd = P->Move->bStun ? K.StunUntilMax : 0.f;
			if (FMath::Abs(StunEnd - P->NetSkill.StunUntil) > 0.08f) { P->NetSkill.StunUntil = StunEnd; }
			const float RIn = P->bDead ? RespawnInOf(P) : -1.f;
			const float RespEnd = RIn > 0.f ? Now() + RIn : -1.f;
			if (FMath::Abs(RespEnd - P->NetSkill.RespawnAt) > 0.08f) { P->NetSkill.RespawnAt = RespEnd; }
		}
		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));
		if (P->RoleIdx == 2 && (RTune & 32) != 0)   // 🔴 docs/78 §5z-15: サポート = 置いてあるチームのパネルの枚数（持ち主の計器）
		{
			int32 Np = 0;
			for (const FXGearCCField& Fp : GS->Fields) { if (Fp.Kind == 7 && int32(Fp.Team) == P->Team && !PanelEnding(Fp)) { ++Np; } }
			P->NetSkill.Charges = uint8(Np);
		}
		{
			// 🔴 docs/78 §5t: 透明（右クリック・ミラージュ）・バリアの見え（全員）と、持ち主の計器
			uint8 Ab = 0;
			if (!P->bDead && !P->bIsDecoy)
			{
				if (P->RoleIdx == 4 && (K.bCloakOn || Now() < K.MirageCloakUntil)) { Ab |= 1; }
				if (P->RoleIdx == 1 && K.bAltOn) { Ab |= 2; }
			}
			if (P->AltBits != Ab) { P->AltBits = Ab; }
			if (Ab & 2)
			{
				const uint8 Y8 = uint8(FMath::RoundToInt(FRotator::ClampAxis(K.BarrierYaw) * 256.f / 360.f) & 255);
				if (P->AltYaw8 != Y8) { P->AltYaw8 = Y8; }
			}
			const uint8 On = K.bAltOn ? 1 : 0;
			if (P->NetSkill.AltOn != On) { P->NetSkill.AltOn = On; }
			if (P->NetSkill.AltLockUntil != K.CloakLockUntil) { P->NetSkill.AltLockUntil = K.CloakLockUntil; }
			if (P->NetSkill.AltReady != K.RoadReadyAt) { P->NetSkill.AltReady = K.RoadReadyAt; }
		}
		{
			// 🔴 β P2（docs/94 U45）: 自分が見られている = 敵の器の印（MarkFor = 分身を撃った・スキャン / ドローンも印を付ける）・張り付いたドローン。変わり目だけ書く（持ち主だけ）
			uint8 Seen = 0;
			if (!P->bDead && !P->bIsDecoy && XGearCCSeenBitsOn())   // 監査 β P2: 配る側で止める口（xgear.CCSeenBits 0 = 配らない = 戻す）
			{
				if (XGearCCSeenMarkOn()) { if (const AXGearCCTeamState* Tf = TeamSt[FMath::Clamp(1 - P->Team, 0, 1)].Get()) { if (Tf->IsMarked(P, Now())) { Seen |= 1; } } }   // 既定 2 = 印は配らない
				for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { const AXGearCCDrone* Dn = Dw.Get(); if (Dn && Dn->bAttached && Dn->Target.Get() == P) { Seen |= 2; } else if (Dn && !Dn->bAttached && Dn->Target.Get() == P && XGearCCCfg::RoleDroneWarn() && FVector::DistSquared(Dn->GetActorLocation(), P->GetActorLocation()) < FMath::Square((XGearCCCfg::DroneWarnM() + (((P->NetSkill.SeenBits & 4) != 0) ? 2.f : 0.f)) * 100.f)) { Seen |= 4; } }   /* 🔴 docs/78 §5z-26: 4 = ドローンに狙われて近い（持ち主だけ・入 25 m 未満 / 切 27 m 越え = 監査 f L-2）*/
			}
			if (P->NetSkill.SeenBits != Seen) { P->NetSkill.SeenBits = Seen; }
			if (P->NetSkill.MisfireSeq != P->MisfireN) { P->NetSkill.MisfireSeq = P->MisfireN; }   // 🔴 docs/78 §5z-26: 分身を割った本人への知らせ（持ち主だけ・変わり目だけ）
		}
		// 🔴 段 4 波 3: 着地の予定は味方だけに配る器へ（N-16）
		if (P->Move->bAutoLand) { if (AXGearCCTeamState* Tl = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get()) { Tl->ServerLand(P, FVector(P->Move->LandXCm, P->Move->LandYCm, P->Move->FlyBaseZCm), Now() + 0.5f); } }
		// 🔴 段 6 ③: スキルの残り秒（持ち主だけ）= 役ごとの再使用が明けるサーバーの時刻。ビーム（EN）は 0・突進は手元の運動（DashCdT）・壁は回数
		switch (P->RoleIdx)
		{
		case 0: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = K.BreakReadyAt; break;
		case 1: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = K.CanopyReadyAt; break;
		case 3: P->NetSkill.ReadyQ = K.ScanReadyAt; P->NetSkill.ReadyE = K.DroneReadyAt; break;
		case 4: P->NetSkill.ReadyQ = K.CloneReadyAt; P->NetSkill.ReadyE = K.PulseReadyAt; break;
		case 2: P->NetSkill.ReadyQ = ((RTune & 32) != 0) ? K.PanelReadyAt : 0.f; P->NetSkill.ReadyE = 0.f; break;   // 🔴 docs/78 §5z-15: Q = 加速パネルの再使用
		default: P->NetSkill.ReadyQ = 0.f; P->NetSkill.ReadyE = 0.f; break;
		}
		if ((RRi & 7) != 0) { RiNetSkill(P); }   // 🔴 RI1 段 2: オーバードライブ・過熱の終わり・ロックの相手・再使用（持ち主だけ・変わり目だけ）
	}
}
