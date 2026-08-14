// XGearTuning.h — チューニング定数（docs/02 §9 をコードから隔離 / D-1 スパイク）
// 🔴 数値調整はこのファイルのみで行う。式の構造は docs/02 §1〜2 準拠で凍結（CLAUDE.md §2 / R-1）。
// 「確定」= docs/02 §9 の Ric 確定値。「要調整/暫定」= スパイク用初期値（docs 側も *要調整* 扱い）。

#pragma once

#include "CoreMinimal.h"

namespace XGearTuning
{
	// 🔴 ビルドタグ: 起動ログ1行 + プレイヤー HUD に常時表示。
	//    「今のバイナリに修正が入っているか」を実行時に確認するためのもの（Ric 指定 / D-3 切り分け用）。
	//    コードを変えたら必ず上げること。
	inline const TCHAR* BuildTag = TEXT("XGear cpp v4.1 (2026-08-15c)");

	// ---- 単位 -----------------------------------------------------------------
	// docs はすべて実メートル。UE は cm。境界はこの係数のみで越える。
	constexpr float M2CM = 100.f;

	// ---- クラッシュ式 docs/02 §2.1 / §2.2（確定） -------------------------------
	constexpr float MassNormDivisor   = 1.4f;   // MassNorm = mass / 1.4（最重量機基準）
	constexpr float AngleFront        = 1.0f;   // 正面（ブレード対ブレード）
	constexpr float AngleSide         = 1.3f;   // 側面
	constexpr float AngleBack         = 1.6f;   // 背面
	constexpr float SpinRelOpposite   = 1.25f;  // 互いに逆回転（§2.3）
	constexpr float SpinRelSame       = 0.85f;  // 互いに同方向
	constexpr float KHp               = 0.15f;  // Δ→HP ダメ係数（本スパイクでは算出・表示のみ）
	constexpr float BaselineChip      = 0.03f;  // 正面同士の相互チップ
	constexpr float KRpmLoss          = 0.10f;  // Δ→敗者 RPMn ロス
	constexpr float KKb               = 1.0f;   // ノックバック係数
	constexpr float ClashPowerMax     = 2.40f;  // 理論上限（値域検証用 / §2.1 B-1 裁定）

	// ---- RPM / Energy 経済 docs/02 §1 / §9 A-2（確定） -------------------------
	constexpr float HpMax             = 1000.f;
	constexpr float EnergyMax         = 100.f;
	constexpr float EnergyRegenRate   = 8.0f;   // /s
	constexpr float EnergyRegenDelay  = 1.0f;   // s
	constexpr float SpinupEnergyCost  = 12.0f;  // /s（押し続け）
	constexpr float SpinupRpmGain     = 0.35f;  // /s
	constexpr float BrakeRpmLoss      = 0.25f;  // /s
	constexpr float DashEnergyCost    = 20.f;
	constexpr float DriftRate         = 0.02f;  // /s（RPMn→Cruise_eff 収束）
	constexpr float CruiseHpFloor     = 0.40f;  // §1.2b
	constexpr float CruiseHpSpan      = 0.60f;

	// ---- 回転方向切替 docs/02 §2.3（確定） -------------------------------------
	constexpr float SpinFlipEnergy    = 20.f;
	constexpr float SpinFlipRpmLoss   = 0.30f;
	constexpr float SpinFlipCooldown  = 2.0f;   // s

	// ---- 移動 docs/02 §1c（hover_height のみ確定・他は docs 側も要調整） ---------
	constexpr float HoverHeightM      = 0.15f;  // 確定（v0.8.9 Ric）。段差の通過閾値でもある
	constexpr float ThrustMps2        = 14.f;   // 暫定（DT_Machines.thrust 相当）
	constexpr float MoveSpeedMaxMps   = 8.f;    // 暫定
	constexpr float HoverDrag         = 1.4f;   // 暫定 /s — 🔴 検証項目「滑りすぎないか」の主対象
	constexpr float HoverStiffness    = 25.f;   // 暫定 高度 PD の P
	constexpr float HoverDamping      = 8.f;    // 暫定 高度 PD の D
	constexpr float TurnRateDeg       = 240.f;  // 暫定 機首の追従速度（向き = 最後の移動方向 / §1c.5）
	constexpr float BrakeTurnMult     = 2.0f;   // 暫定 ブレーキ中の急旋回（§1c.5「RPM 低下と引き換え」）
	constexpr float DashImpulseMps    = 6.f;    // 暫定 ダッシュの瞬間加速

	// ---- 数値安定化（D-3 NaN 事故対応 / 2026-08-14。docs 未定義・実装都合） ------
	// ヒッチで dt が跳ねると陽的積分の高度 PD が発散し NaN → 機体消失が起きた（実測）。
	constexpr float MaxSimDt          = 1.f / 30.f;  // 移動シミュレーションの dt 上限（超過分はスローモーション化）
	constexpr float SpeedHardCapMps   = 25.f;   // 全速度の絶対上限（ノックバック多重加算・発散の最終防壁）
	constexpr float HoverErrClampM    = 5.f;    // 高度誤差のクランプ（トレース失敗時の暴走防止）

	// ---- V-0 検証平面 F-0（Ric 指示 2026-08-15 / 直値禁止 = 全てここに集約） ------
	// フィールド
	constexpr float V0FieldSizeM      = 200.f;  // 200×200 平面
	constexpr float V0GridStepM       = 10.f;   // グリッド線間隔（スケール可読性）
	constexpr float V0WallHeightM     = 20.f;   // 外周の不可視壁
	// Phase 2 整列検品
	constexpr float V0InspectSpacingM = 20.f;   // 4×4 グリッド間隔
	constexpr float V0RefGuardianMinM = 8.f;    // スケール参照体（Guardian 帯 8m）
	constexpr float V0RefGuardianMaxM = 12.f;   // 同 12m
	// Phase 3 巡回リング
	constexpr float V0RingInnerM      = 40.f;   // 内周半径
	constexpr int32 V0RingInnerCount  = 8;      // 内周体数
	constexpr float V0RingOuterM      = 80.f;   // 外周半径
	constexpr int32 V0RingOuterCount  = 12;     // 外周体数
	// 巡回速度（機体クラス別 / m/s。R 系統は対応する EVO 同等）
	constexpr float V0SpeedEvo01Mps   = 6.f;
	constexpr float V0SpeedEvo02Mps   = 8.f;
	constexpr float V0SpeedEvo03Mps   = 10.f;
	constexpr float V0SpeedSentryMps  = 5.f;
	constexpr float V0SpeedDefaultMps = 6.f;    // 上記以外（保険）

	// ModelKey → 巡回速度。R01/02/03 は EVO 同等（Ric 指定）
	inline float V0PatrolSpeedMps(const FString& Key)
	{
		if (Key.Contains(TEXT("EVO_01")) || Key.Contains(TEXT("EVO_R01"))) { return V0SpeedEvo01Mps; }
		if (Key.Contains(TEXT("EVO_02")) || Key.Contains(TEXT("EVO_R02"))) { return V0SpeedEvo02Mps; }
		if (Key.Contains(TEXT("EVO_03")) || Key.Contains(TEXT("EVO_R03"))) { return V0SpeedEvo03Mps; }
		if (Key.Contains(TEXT("PRISM_SENTRY"))) { return V0SpeedSentryMps; }
		return V0SpeedDefaultMps;
	}

	// ---- スパイク専用（docs 未定義・実装都合。本実装のみで使用） -----------------
	constexpr float KbSpeedScaleMps   = 4.0f;   // ノックバック速度 = KKb × ClashPower_win × これ
	constexpr float KbWinnerRatio     = 0.4f;   // 勝者側の反動（「敗者に強く働く」§2.2）
	constexpr float ClashPairCooldown = 0.6f;   // s 同一ペアの再判定間隔（毎 Tick 連打防止）
	constexpr float VisualSpinRps     = 4.0f;   // 見た目回転の最大 rev/s（§2.0: 実回転 20rev/s は再現しない）
	constexpr float AngleFrontCos     = 0.5f;   // 正面/側面/背面の境界（±60°）
}
