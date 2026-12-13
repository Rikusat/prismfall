// XGearCCSimStat — CORE CONQUEST の運動の刻みの計器（完成フェーズ 段 1・docs/86 §3b）。運動の結果には触らない（測るだけ）。
//   [CC-SIMCOST] = 1 刻みの重さ（xgear.CCSimCost 1）/ [CC-STATE] = 状態を戻して踏み直す自己試験の数（xgear.CCStateTest N）/ [CC-SCRIPT] = 刻みの番号で決まる台本の位置。
//   🔴 時刻を読むのはこのファイルだけ（運動のファイル XGearCCMovement.cpp は時刻を読まない = N-3）。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearCCSimStat
{
	bool CostOn();                       // xgear.CCSimCost
	int32 StateTestSteps();              // xgear.CCStateTest（0 = 切 / N = 毎フレーム |N| 刻みぶん先を 2 回踏んで比べる）
	bool StateTestNeg();                 // xgear.CCStateTest が負 = 陰性対照（2 回目の前に欄を 1 つ狂わせる = 不一致が出るはず）
	int32 ScriptMode();                  // xgear.CCScript（0 = 切 / 1 = 刻みの番号で決まる入力 / 2 = 舵が刻みごとに変わる）
	bool SmoothOn();                     // xgear.CCSmooth（1 = 自機の見えの位置のなめらかさを [CC-SMOOTH] に出す）
	int32 NetAutoSkillMode();            // 1 = スキルを周期で押す / 2 = 人の操作の重い側（照準へ舵 入・射撃を押したまま・照準を振り続ける = 上りの量を測る）
	bool NetAutoSkill();                 // xgear.CCNetAutoSkill（1 = 手元の自機が 12 秒の周期で Q・F・E を押す = 段 4 の入力の道の証人）
	float LeadK();                       // xgear.CCLeadK（クライアントの先行分の倍率・既定 1.0）
	void ScriptSeqInput(int32 Mode, int64 R, float& Thr, float& Steer, bool& bBoost, bool& bBrake, bool& bSkillQ);   // 🔴 tune9 段 2: 台本 42（落とし口の縁）・43（巡回する分身）の入力（刻みの番号だけで決まる）
	bool SkillProbe();                   // xgear.CCSkillProbe（1 = 手元の自機が 4 Hz で [CC-SKILLV] の行を出す）
	bool NoSkillCmp();                   // xgear.CCNetNoSkillCmp（1 = 陰性対照: スキルの欄の照合を外す）
	bool NetAutoFire();                  // xgear.CCNetAutoFire（1 = 自機がいちばん近い敵を自動で狙って撃つ = T3）
	int32 NetAutoFireMode();             // 2 = 届いた速度で偏差を付けて撃つ（動く的の T3・段 5）
	int32 NetAutoLoop();                 // xgear.CCNetAuto（0 = 切 / N = 周回の道 N 本目を追う自動操縦。T2 = 走っている機体の予測を測る）
	float NetAutoPlaceSec();             // xgear.CCNetAutoPlaceSec（サーバー・N 秒ごとに人の機体をその場に置き直す = 跳びの試し・既定 0）
	struct FStepScope                    // 1 刻みを挟む（CostOn のときだけ時刻を読む）
	{
		uint64 T0 = 0;
		FStepScope();
		~FStepScope();
	};
	void NoteStateTest(bool bEqual, const FString& Why, float PosErrCm, float YawErrDeg);
	void NoteScript(const FString& Who, int64 RelStep, const FVector& PosCm, float YawDeg, float SpeedMps);
	void Report(UWorld* W);              // 規則の側の Tick から毎フレーム呼ぶ（5 秒ごとに 1 行ずつ）
	// 🔴 段 5: 無人の試合（エンジンの固定の刻み -UseFixedTimeStep）の歩調と、試合の種。時計を読むのはこのファイルだけ
	float PaceK();                       // xgear.CCPace（0 = 歩調なし = 回せるだけ速く / N = 実時間の N 倍）
	void Pace();                         // 規則の側の Tick の終わりに呼ぶ（固定の刻みのときだけ眠る）
	int32 EntropySeed();                 // サーバーが決める試合の種（引数の種が無いとき）
	// 🔴 監査 段 5 a B-1: bot を回す重さ（目 + 頭 + 入力）と規則の回りの重さ。xgear.CCBotCost 1 → 10 秒ごとに [CC-BOTCOST]
	struct FBotScope { uint64 T0 = 0; int32 Kind = 0; FBotScope(int32 InKind); ~FBotScope(); };   // Kind 0 = bot / 1 = 規則
}
