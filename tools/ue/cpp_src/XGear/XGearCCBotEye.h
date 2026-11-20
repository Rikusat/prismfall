// XGearCCBotEye — bot の目（完成フェーズ 段 5・docs/89 §10.1-2）。世界 → 写し（XGearCCBot::FView）。🔴 サーバーだけ。
//   🔴 公平の決まり: 敵の機体を読むのは XGearCCBotEye.cpp の「// [BOT-EYE-FOE-BEGIN]」〜「// [BOT-EYE-FOE-END]」の間だけ。
//      その間で読んでよい欄 = 台帳（data/cc_net_registry.json の bot_eye_foe_fields）= 敵のクライアントに届く欄 + 見える出来事。
//      監査の道具（tools/net/xgear_net_audit.py の N-17）が、印の外の読みと許可表に無い欄を名指しする。
#pragma once

#include "CoreMinimal.h"
#include "XGearCCBot.h"

class UWorld;
class AXGearCCPawn;
class UXGearCCRules;
class AXGearCCGameState;
class UXGearCCBoard;

namespace XGearCCBotEye
{
	struct FCtx
	{
		UWorld* W = nullptr;
		UXGearCCRules* Rules = nullptr;
		const AXGearCCGameState* GS = nullptr;
		const UXGearCCBoard* Board = nullptr;
		float Now = 0.f;          // サーバーの時刻
		bool bCheat = false;      // 🔴 陰性対照（xgear.CCBotCheat 1）: 分身の真偽を写しに書く
		bool bHpLive = false;     // 🔴 陰性対照（xgear.CCBotEyeHpLive 1）: 敵の HP を今の値で読む（監査 段 5 a B-3 の前の作り）
		int64* HpReads = nullptr; // 計器: 敵の HP を「自分が当てた」で読んだ回
		int64* HpDiffs = nullptr; // 計器: そのうち、届いた数（最後に送った数）と違った回
	};
	void FillSelf(const FCtx& C, const AXGearCCPawn* Me, int32 Slot, XGearCCBot::FSelf& Out);
	void FillWorld(const FCtx& C, int32 Team, XGearCCBot::FWorldV& Out);
	void FillAllies(const FCtx& C, const AXGearCCPawn* Me, TArray<XGearCCBot::FAlly, TInlineAllocator<4>>& Out);
	// 敵: bTrace = 見通しの線を引く回（10 回/秒）。引かない回 = 前の見通しを保って位置と速度だけ読み直す
	void FillFoes(const FCtx& C, const AXGearCCPawn* Me, float AimYawMapDeg, bool bTrace, TArray<XGearCCBot::FFoe, TInlineAllocator<12>>& InOut);
	// 計器（公平の証人）: 敵の bot から見えている分身と本物の写しを比べる。戻り = 違った欄の数（除く欄 = 位置・向き・速度・Id・見通し）
	int32 CompareDecoyViews(const XGearCCBot::FFoe& Decoy, const XGearCCBot::FFoe& Real, FString* OutWhat);
	// 計器: 写しの Id が分身かどうか（🔴 頭には渡さない = 回す役が「分身を撃った弾」を数えるためだけ）
	bool IsDecoyId(UWorld* W, int32 Id, int32* OutOfId = nullptr);
}
