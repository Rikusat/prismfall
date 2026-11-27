// XGearCCSkyFlow.h — 🔴 試合の空の流れ（Ric 2026-11-27・docs/80 §13.23・設計と値の表 = docs/83 §13.18）: 朝 → 昼 → 夕焼け → 夜。
//   呼び名: 朝 = XGearCCMorning.h の 1 組 / 昼 = 今の既定の空（コードと前の docs では「夕暮れ」と呼んでいた L-A・L-B の値）/ 夕焼け = XGearCCSunset.h の 1 組 / 夜 = XGearTuning.h の LB::CC::NG。
//   時計 = サーバーが配る試合の時計（AXGearCCGameState::Elapsed × 300 ÷ 終盤の始まり = 8:00 の試合の秒・夜の仕組みと同じ）。見えだけ = 当たり・運動・bot・規則は読まない / 書かない。専用サーバーでは回さない。
//   4 つのキーの間を、全部の値で連続に補間する（区間の中は直線 = 止まらない・キーで値が跳ばない）。太陽・空の光・霧の濃さは対数、露出は段、色と角は線形。
//   🔴 太陽は陣営の鏡映の軸（建てたヨー = 西）の上を一方向に下りる: 朝 38° → 昼 22° → 夕焼け 16° → 夜 12°（光の公平 = docs/80 §13.5・docs/83 D1。途中で戻らない）。結晶のきらめきの向きは太陽に付いて行く。
//   口:
//     xgear.CCSkyFlow  1 = 流す（既定）/ 0 = 機能ごと切る = 前の既定（昼 → 夜・2:40 から暗くなり 5:00 で夜）
//     xgear.CCSkyT     −1 = 試合の時計（既定）/ 0 以上 = 8:00 の試合の秒に固定（0 = 朝・90 = 昼・180 = 夕焼け・300 以上 = 夜）= 部屋で止めて見る・撮る
//     xgear.CCSkyRate  確かめ用: 固定した時刻を 1 秒あたり何秒進めるか（0 = 進めない）= 早回し
//     xgear.CCSkyCloud 1 = 空に貼る軽い雲を出す（既定・朝は白・夕焼けは金から橙・昼と夜は量 0）/ 0 = 出さない。立体の雲（VolumetricCloud）は流れでは出さない（並べて比べる = xgear.CCSkyCloud 0 + xgear.CCKitAtmos 3）
//     xgear.CCSkyJump  陰性対照: 150 秒を越えた所で露出を何段跳ばすか（0 = 無し）= 滑らかさの計器がわざと跳ばした版で落ちること
//   🔴 前の口は意味を変えない: xgear.CCNightT ≥ 0 = 前の仕組み（昼 → 夜）で時刻を固定（撮影の台本・GATES の「夕暮れに固定」「夜に固定」）/ xgear.CCMorning 1 = 朝の 1 組を止めて出す（太陽 110° のまま）/ xgear.CCNight 0 = 昼のまま。どれかが入っている間は流れない。
//   試合の外（確認部屋・框のリグ・タイトル）= 昼のまま。出撃の秒読みの間 = 朝（T = 0）。入口の画面は世界を描かない。
//   キーの時刻は xgear.LBParam SfDayT= / SfSunsetT= / SfNightT= で動かせる（同じランの A/B）。夜の太陽の仰角 = SfNightEl=・夕焼け → 夜の始めと終わりの速さ = SfNightEase0= / SfNightEase1=。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearCCSkyFlow
{
	constexpr float DayT = 90.f;         // 昼のキー（8:00 の試合の 1:30）
	constexpr float SunsetT = 180.f;     // 夕焼けのキー（3:00）
	constexpr float NightT = 300.f;      // 夜のキー（5:00 = 終盤の始まり）。延長は夜のまま
	constexpr float NightSunElDeg = 12.f;   // 夜の鍵の光の仰角（前の夜 = 22°。一方向に下りるため夕焼けの 16° より下）
	constexpr float JumpAtT = 150.f;     // 陰性対照の跳びの時刻
	// 太陽の向きを配り直す刻み °（xgear.LBParam SfSunStepDeg=）。🔴 毎フレーム回すと影の作り直しで GPU +1.65 ms（実走 s_hold1: 流す 10.98 ms → 太陽の向きだけ止める 9.41 ms・ほかの部品は止めても変わらない）
	//   0.05° = 一番速い区間（朝 → 昼 = 0.18°/秒）で 1 秒に 3〜4 回・30 m の結晶の影の先が 1 回に約 9 cm 動く。キーの時刻と、時刻を固定したとき・跳んだときは刻まずにその値を配る
	constexpr float SunStepDeg = 0.05f;
	// 🔴 読みやすさ（実走 s_read1・s_read2）: 夕焼け → 夜の途中（240 秒）は、橙の太陽が先に弱まって青紫の埋めの光だけが残る = 場が藍色に飽和して青のチームが背景に紛れた
	//   （味方〔青〕の色 ↔ 背景の隔たり = 昼の 0.49 倍・合格した夜は 0.83 倍）。色の掛け（空の光の色・大気の色・霧の色）だけ、夜へ先に寄せる = 1 − (1 − u)^p（xgear.LBParam SfNightTintP=・1 = 前 = 直線）
	//   実走 s_read5（240 秒・味方〔青〕↔ 背景の隔たり・框 rb / rd）: p 2.5 = 36.8 / 37.3・p 4 = 44.6 / 43.0・p 7 = 51.1 / 47.1 ｜ 合格した夜 = 45.8 / 40.5 → 4（夜と同じ水準・色の変わりが急になりすぎない）
	constexpr float NightTintP = 4.0f;
	// 🔴 読みやすさ: 発光の尺（線・輪・印）を露出の分だけ補う = 朝（露出 −1.97）でも昼と同じ明るさに見える（xgear.LBParam SfEmisComp=・1 = 全部補う〔既定〕/ 0 = 補わない = 撮影の朝と同じ = 輪が淡い）
	constexpr float EmisComp = 1.0f;
	constexpr float NightEase0 = 0.4f;   // 夕焼け → 夜の始めの速さ（直線 = 1）
	constexpr float NightEase1 = 1.0f;   // 夕焼け → 夜の終わりの速さ

	bool On();                           // xgear.CCSkyFlow が 0 でない
	// 固定の時刻（xgear.CCSkyT ≥ 0 のとき・早回しを足した値）。固定していない = −1
	float FixedT(const UWorld* W);
	float JumpEV();                      // xgear.CCSkyJump
	bool CloudOn();                      // xgear.CCSkyCloud（空に貼る軽い雲）が 0 でない
	// 測る口 xgear.CCSkyHold（ビットの和）= その部品への書き込みを止める（重さの名指し用・既定 0）: 1 太陽の向き / 2 太陽の強さと色 / 4 空の光 / 8 霧 / 16 大気 / 32 露出 / 64 材の値（MPC）/ 128 軽い雲
	bool Held(int32 Bit);
	// 時刻 → 4 つのキーの重み（朝・昼・夕焼け・夜・和 = 1・隣り合う 2 つだけが 0 でない）
	void Weights(float T, float OutW[4]);
	FString Describe();
	int32 CvarKey();                     // 口が変わったかを見る数（配り直しの鍵）
}
