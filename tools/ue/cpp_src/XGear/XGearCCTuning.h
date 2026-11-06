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
	constexpr float CoreLightLm   = 1000.f;   // カンデラ（真下の床で 6.9 lx）。制圧エリアの床は拡散の板（17 が敷く）= 当たった光が面で読める
	                                          //   🔴 C-2R 提案 1（1c）: 4,000 は板の芯が白飛び = 批評役 3 体が「地面の白い円盤」。届く半径（23.3m = R-3）は保ち、強度を下げる（§25y.2 の 3 行目）
	// ---- 灯の照り返し（C-2R 提案 1 = 1c）: 走る面（鏡に近い・C-94 で材は変えない）に映る灯の鏡像 = 上から見た白い点 ----
	//   🔴 灯の種類ごと（類でまとめない）: 拠点の灯の照り返しはチームの色を運んでいる（spec 0 で拠点の色の割合 A 0.521 → 0.494 / B 0.416 → 0.344）= 触らない
	//   値の決め方（C-2R 提案 1 の規則 = 掃引の中で規則を満たす値のうち、照り返しを一番残す値）: 同じランの A（C-2）→ B → A2 で 3 本
	//     道標 1 / 0.25 / 0.15 / 0 → 鏡映点の窓の最大の明度（F2）1.00 / 0.96 / 0.94 / 0.61（規則 ≤ 0.70・0.92 以上 0px）= 0 だけが通る
	//     サブ拠点 1 / 0.5 / 0.35 / 0 → 最大 0.90 / 0.85 / 0.83 / 0.68〜0.71（規則 ≤ 0.80・明るい面積 ≤ A の 50%: 0 で 16〜41%）= 0 だけが通る
	constexpr float LampSpecK     = 0.0f;     // 道標の灯 18（17 が建てる・タグ CC_LAMP）の SpecularScale。戻す = xgear.CCLampSpec 1
	constexpr float SiteSpecK     = 0.0f;     // サブ拠点・中継の灯 4 の SpecularScale。戻す = xgear.CCSiteSpec 1
	// ---- C-2R Round 2（1c の形・設計 = design_r2 提案 1）: 円盤は強さではなく形 = r 20m で 3 つが重なっていた（板の縁・発光の輪・灯の届く半径）----
	constexpr int32 ZoneLineMode   = 1;        // 縁の線: 0 = R1 の線（幅 15cm × 高さ 5cm・全面が発光）/ 1 = 立てた帯（3cm × 8cm・側面だけ光る）/ 2 = 無し。xgear.CCZoneLine
	constexpr float ZoneLineEmisK  = 0.04f;    // 立てた帯の発光の倍率（MPC ZoneLineEmis・R1 の線は 1.6）。xgear.CCZoneLineEmis
	                                          //   掃引 0.3 / 0.15 / 0.08 / 0.04 / 0.02 → 走行（F6）の段 72 / 58 / 47 / 32 / 22。上から見た輪（r20 の最大 − r18）は F2 0.44 / 0.32 / 0.19 / 0.13 / 0.07
	                                          //   規則（上から ≤ +0.05 と F6 ≥ 25 が両立しない → R-3 = F6 ≥ 25 を満たす最小）= 0.04。上からの輪の残り +0.13（F2）は報告
	constexpr bool  CoreShadow     = true;     // コアの灯に影（肋 5 本が床に影の筋 = §25.3「遮蔽で欠ける」）。xgear.CCCoreShadow
	constexpr float CoreSrcRCm     = 15.f;     // コアの灯の光源半径 cm（60 だと半影が筋を呑む）。xgear.CCCoreSrcR
	constexpr float ZoneAlbedo     = 0.07f;    // 制圧エリアの板の反射率（MPC ZoneAlbedo・R1 = 0.15）。xgear.CCZoneAlbedo
	constexpr float CradleRough    = 0.80f;    // 炉座の台（仮）の粗さ（MPC CradleRough・R1 = 0.40 = 真上の灯の照り返しが白い四角）。xgear.CCCradleRough
	constexpr float CradleTint     = 0.5f;     // 炉座の台（仮）の基色の倍率（MPC CradleTint）。粗さ 0.80 だけでは上面 0.76（規則 ≤ 0.65）→ 基色 ×0.7 で 0.70 → ×0.5 で 0.64 ✓。xgear.CCCradleTint
	constexpr float RockTopAlbedo  = 0.60f;    // 盤面の外の岩の頂の反射率（MPC RockTop）。xgear.CCRockTop
	constexpr float LidAlbedo      = 0.70f;    // 塊の蓋の反射率（MPC LidAlbedo）。xgear.CCLidAlbedo
	constexpr float CoreSpecK     = 1.0f;     // コアの灯の SpecularScale。1,000cd で炉座の上面の白飛びは消えた（F1・F2 の白飛びの塊 = RELIC だけ）= 0.5 にしない。xgear.CCCoreSpec
	constexpr float BaseLightHM   = 9.f;
	constexpr float BaseLightLm   = 800.f;    // カンデラ（4,000 は出撃面の床が白飛びした = 実写で確認）
	constexpr float BaseLightRM   = 34.f;
	constexpr float SiteLightHM   = 7.f;      // サブ拠点・中継
	constexpr float SiteLightLm   = 300.f;    // カンデラ。🔴 C-2R Round 2（1-e）: 500 → 300（上から白っぽい丸と読まれた 4 灯）。xgear.CCSiteCd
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
