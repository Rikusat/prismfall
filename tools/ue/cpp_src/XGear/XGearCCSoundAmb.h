// XGearCCSoundAmb — CORE CONQUEST の環境音の一新（Ric 2026-12-09 05:35〜05:41・docs/78 §5z-21・報告 tools/look/beta/tune3/REPORT_tune3.md）。
//   🔴 盤面は雲の上 = 鳥・虫・蛙・水の音は鳴らさない。前の環境音（4 つの空のループ・雲海の風・結晶の粒）は口 xgear.CCSfxAmbV2 1（既定）の間 鳴らさない（資産は消さない・0 = 前へ戻す）。
//   土台（位置なし・ステレオのまま）: 昼 A1 ↔ 夜 A6（空の時刻が夜のキー 5:00 を越えたら xgear.CCSfxAmbNightSec 秒で移す・等しい力）。
//   コアの中（制圧の数が入る範囲 = 盤面の真ん中から zone_r の内）: 土台 → A4（昼 = _2 / 夜 = _3）へ xgear.CCSfxAmbCoreSec 秒で切り替え。
//      外の音（場所に置く音・コアの外から届く位置のある音）は高い音を削る（xgear.CCSfxAmbCoreLpHz）。自機の音・撃たれた音・アナウンスは削らない。
//   場所に置く音（3D・左の ch だけの 1 本・距離の減りは手計算 + 左右に振るだけの部品 = docs/97 §8b の決まり）:
//      A2 = 島の縁（床の無い側が 12 m 以上 続く際 = 試合の始めに 6 m の格子で探す・9 m おき）と落とし口 / A3 = 可動橋（倒れた時に葉が渡る線に沿って 5 点・立っている間も同じ所）/ A5 = サブ拠点の結晶。
//      距離の減り（近い → 遠い・二乗）: 縁 2 → 16 m / 橋 6 → 45 m / 結晶 4 → 32 m。
//      同じ音を複数置く所は、始まる位置（乱数）と音程（置いた点ごとに ±3% の内）をずらす。鳴らすのは近い物だけ（縁 3・橋 2・結晶 2）。
//   🔴 描かないサーバーでは呼ばれない（音の受け口が無い）。乱数は音の専用（同じ種の試合の一致を崩さない）。規則・複製に触らない（読むだけ）。
#pragma once

#include "CoreMinimal.h"

class UXGearCCSfxSynth;
class AXGearCCPawn;
class UWorld;

namespace XGearCCSoundAmb
{
	bool On();                                   // xgear.CCSfxAmbV2 != 0（既定 1）
	/** 毎フレーム（HUD → XGearCCSound::Tick）。bOn = 音を出してよい時・SkyT = 空の時刻（8:00 の試合の秒）・MasterVol = 効果の音量 × 全体の倍率 */
	void Tick(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, float Dt, bool bOn, float SkyT, float MasterVol);
	/** 位置のある一発の音を鳴らす時: コアの中に居て、出どころがコアの外 = 削る周波数（Hz）/ それ以外 = 0（削らない） */
	float MuffleHz(const FVector& SrcWorld);
	void Reset(UXGearCCSfxSynth* S);             // 試合の切り替わり・受け口の作り直し
	/** 確かめの台本用: From に一番近い「場所の音」の点（Kind 0 = 縁〔落とし口を除く〕/ 1 = 橋 / 2 = 結晶）。置き終わっていない・無い = false */
	bool NearestPoint(int32 Kind, const FVector& From, FVector& Out);
	void LogState(const TCHAR* Why);             // [CC-AMB] 今の状態（土台の重み・コアの中か・鳴っている場所の音・数）
}
