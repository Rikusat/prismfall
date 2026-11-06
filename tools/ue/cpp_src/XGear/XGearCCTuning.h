// XGearCCTuning.h — CORE CONQUEST の定数。🔴 CC の数はこのファイル 1 か所（PRISMFALL の XGearTuning.h には足さない）。
//
//   正典 = docs/78（受け入れ裁定）・REPORT_C1.txt（設計案・Ric 承認 2026-11-06）・REPORT_C2.txt（本版）。
//   🔴 PRISMFALL のモード規則（docs/78 §3.0 の ③）をここへ持ち込まない。回転（RPM）・執行・EVO・家族色は CC に無い。
//   起動中は xgear.CC* の cvar で上書きできる（-1 = この表の値）。
#pragma once

#include "CoreMinimal.h"

namespace XGearCC
{
	constexpr float M2Cm = 100.f;

	// ---- 機体（船体）----
	//   資産は最長辺 ≒ 1 に正規化されて届く（REPORT_C1 §1.6）。実行時に最長辺をこの長さへ等倍で合わせる。
	constexpr float HullLongestM = 3.2f;
	constexpr float HoverM       = 0.15f;   // 船底と床のすき間（XGearTuning::HoverHeightM と同じ値。CC は自分で持つ）
	constexpr float HullMinHalfHM = 0.30f;  // 当たりの箱の半高の下限（薄い船体でも床の継ぎ目に落ちない）

	// ---- 操作則 = 舵（REPORT_C1 §3.6 案 A・Ric 裁定 3）----
	//   止まっていると曲がれない（v < RudderVRef で比例して落ちる）。最高速の旋回半径 = v / ω = 11.6m（全ロール同じ）。
	constexpr float VMax100      = 10.f;    // 機動 100% の最高速 m/s
	constexpr float Acc100       = 4.f;     // 機動 100% の加速 m/s²
	constexpr float BrakeAcc     = 6.f;     // ブレーキ m/s²
	constexpr float CoastAcc     = 2.f;     // 惰行（入力なし）m/s²
	constexpr float RevRatio     = 0.35f;   // 後退の上限 = 最高速 × これ
	constexpr float IdleFwdK     = 0.55f;   // アイドリング前進 = 最高速 × これ（操縦されている機体だけ）
	constexpr float Omega0Deg100 = 90.f;    // 機動 100% の舵の利き °/s
	constexpr float RudderVRef   = 3.f;     // これ未満の速さでは舵の利きが速さに比例する m/s
	constexpr float RudderKV     = 0.45f;   // 最高速で舵の利きが (1 − これ) 倍
	constexpr float RudderLagSec = 0.25f;   // 舵の遅れ（1 次遅れの時定数）s
	constexpr float GripPerSec   = 3.f;     // 横すべりの収まる速さ 1/s
	constexpr float WallScrub    = 0.35f;   // 壁に当たったときに失う速さの割合（法線方向は全部失う）

	// ---- ロール（docs/78:56-59 の % そのまま。機動だけ圧縮して使う = Ric 裁定 2）----
	constexpr float MobCompress  = 0.5f;    // 実効の機動 = 1 + これ × (機動 − 1)。1 = % そのまま / 0 = 全ロール同じ
	struct FRole { const TCHAR* Key; const TCHAR* Name; float Fire, Dur, Mob, Sup; };
	inline const FRole Roles[] = {
		{ TEXT("ASSAULT"),  TEXT("アサルト"),     1.40f, 0.80f, 1.50f, 0.70f },
		{ TEXT("DEFENDER"), TEXT("ディフェンダー"), 0.95f, 1.60f, 0.80f, 1.10f },
		{ TEXT("SUPPORT"),  TEXT("サポート"),     0.85f, 1.10f, 1.00f, 1.60f },
		{ TEXT("OPERATOR"), TEXT("オペレーター"),  0.90f, 0.90f, 1.20f, 1.40f },
	};
	inline int32 RoleCount() { return UE_ARRAY_COUNT(Roles); }

	// ---- チーム色（Ric 裁定 5: 青 対 赤が既定。青の候補を部屋で並べて決める）----
	//   線形 RGB（光の色）。金・黄・橙は使わない（docs/78 §4.1）。
	struct FColorCand { const TCHAR* Name; FLinearColor C; };
	inline const FColorCand BlueCands[] = {
		{ TEXT("青（HUD 参照の色）"), FLinearColor(0.20f, 0.55f, 1.00f) },
		{ TEXT("シアン寄り"),         FLinearColor(0.05f, 0.75f, 1.00f) },
		{ TEXT("白青"),               FLinearColor(0.55f, 0.80f, 1.00f) },
	};
	inline int32 BlueCandCount() { return UE_ARRAY_COUNT(BlueCands); }
	constexpr int32 BlueDefault = 0;
	inline const FLinearColor Red     = FLinearColor(1.00f, 0.16f, 0.20f);
	inline const FLinearColor Neutral = FLinearColor(0.85f, 0.88f, 1.00f);   // 中立 = 冷白（PRISMFALL の前照灯と同じ無彩色）
	inline const FLinearColor WorldPurple = FLinearColor(0.745f, 0.588f, 1.0f);   // 色見本の比較用（世界の紫 = 機体光の紫 190,150,255）

	// ---- 機体の灯（実ライト = 光源の法則 docs/13 §25y。発光メッシュで代用しない）----
	constexpr float UnderGlowLm      = 900.f;    // 足元の灯（点光）。PRISMFALL の 500 を船体の大きさ（×1.37²）へ
	constexpr float UnderGlowRadiusM = 4.6f;     // 届く半径（船体の半長 1.6m + 3m）
	constexpr float UnderGlowZM      = 0.25f;    // 船底からの高さ
	constexpr float HeadlightLm      = 75000.f;  // 前照灯（スポット・単位なし = 120cd）。向きとチーム色を床と前の物に落とす。
	                                             //   PRISMFALL の 9,000（14cd）は床に何も落ちない量 / 600,000（960cd）は至近の光溜まりが白飛びした（docs/13 §25y.2）
	constexpr float HeadlightRangeM  = 100.f;
	constexpr float HeadlightInnerDeg = 11.f;
	constexpr float HeadlightOuterDeg = 21.f;
	constexpr float HeadlightPitchDeg = -3.f;
	constexpr float HeadlightOtherMul = 0.35f;   // 自機以外の前照灯
	constexpr float HeadlightTeamMix  = 0.65f;   // 前照灯の色 = 冷白 → チーム色へ寄せる割合（1 = チーム色そのもの）
	constexpr float LightCullM        = 250.f;   // 自機以外の灯を描く距離の上限

	// ---- 拠点の灯（GameMode が置く。色は真実源から）----
	constexpr float CoreLightHM   = 12.f;     // コアの所有の灯の高さ。届く半径 = √(zone_r² + これ²) = 床に届く半径が制圧エリアの半径
	constexpr float CoreLightLm   = 4000.f;   // カンデラ（真下の床で 28 lx）。制圧エリアの床は拡散の板（17 が敷く）= 当たった光が面で読める
	constexpr float BaseLightHM   = 9.f;
	constexpr float BaseLightLm   = 800.f;    // カンデラ（4,000 は出撃面の床が白飛びした = 実写で確認）
	constexpr float BaseLightRM   = 34.f;
	constexpr float SiteLightHM   = 7.f;      // サブ拠点・中継
	constexpr float SiteLightLm   = 500.f;    // カンデラ
	constexpr float SiteLightRM   = 16.f;

	// ---- 色見本（確認部屋・xgear.CCColorRow）: 拡散の台の上に、同じ高さ・同じ強さの「見本の灯」を並べる ----
	//   見本の灯の真下の照度 = コアの灯が制圧エリアの床の真下に落とす量（所有の色を読む場面と同じ明るさ）。強さは高さと半径から逆算する
	constexpr float ColorSampleHM     = 1.2f;   // 見本の灯の高さ
	constexpr float ColorSampleRM     = 2.8f;   // 届く半径（< 間隔 = 隣の標本に掛からない）
	constexpr float ColorSampleAheadM = 11.f;   // 出撃点から見本の灯まで
	constexpr float ColorSampleStepM  = 3.f;    // 見本の灯の間隔
	constexpr float ColorShipAheadM   = 16.f;   // 出撃点から機体の列まで
	constexpr float ColorShipStepM    = 5.f;
	constexpr float ColorPadX0M       = 5.f;    // 台（出撃点から前へ X0〜X1・横 ±半幅）
	constexpr float ColorPadX1M       = 19.5f;
	constexpr float ColorPadHalfWM    = 13.5f;
	constexpr float ColorAmbientYM    = 11.5f;  // 見本の灯が掛からない台の上の点（地の色を読む窓）

	// ---- カメラ（PRISMFALL の候補 4 = XGearTuning の CAM_Preset*[4] を船体の大きさへ。Ric が部屋で決める）----
	constexpr float CamArmK      = 1.5f;      // アーム長 = これ × max(船幅, 0.6 × 船長)
	constexpr float CamHeightM   = 0.45f;     // 注視点の高さ（船体の中心から）
	constexpr float CamPitchDeg  = -8.f;
	constexpr float CamFovDeg    = 88.f;
	constexpr float CamLagSpeed  = 9.f;       // 位置の遅れ（大きいほど速く追う）
	constexpr float CamRotLagSpeed = 7.f;     // 向きの遅れ

	// ---- 計測リグ ----
	constexpr float RigLookaheadM = 9.f;      // 経路を追うときに狙う先の距離
	constexpr float RigTurnInLagSec = 0.47f;  // 舵を切ってから円が立つまでに進む時間（4 役割とも 0.47 秒ぶん = 実測）。旋回のリグはこのぶん手前で切る
	constexpr float RigSteerDeg   = 25.f;     // この向きのずれで舵いっぱい
	constexpr float RigSlowDeg    = 60.f;     // 向きのずれがこれでスロットル最小（ずれに比例して絞る）
	constexpr float RigMinThrottle = 0.35f;   // 絞ったときのスロットル
	constexpr float GridStepM     = 2.f;      // [CC-GRID] の格子の間隔
}
