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
	inline const TCHAR* BuildTag = TEXT("XGear cpp v6.2 (2026-08-17a)");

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

	// ---- 縦切り V1（docs/15 / Ric 承認 2026-08-15）--------------------------------
	// 「確定」= docs/02 §9 の確定値。「要調整」= docs 未定義の縦切り初期値。
	constexpr float VSSessionSec        = 300.f;   // 5分セッション（docs/15 §1）
	constexpr float VSSummaryIntervalSec = 60.f;   // 中間サマリ間隔
	// 🔴 調整枠（裁定3 / Ric）: この1つの数字が縦切りの体験を最も強く左右する。
	//    正解の指標 = L-6 逃走成功率 ≈50%（帯 40〜60%）。帯外なら面白さ判定より先にここを調整する。
	constexpr float WardenChaseMps      = 10.f;
	constexpr float WardenPatrolMps     = 4.f;     // 要調整
	constexpr float WardenPatrolRadiusM = 60.f;    // 要調整（§2b.6 固定ルート = F-0 中心リング）
	constexpr float WardenAggroRangeM   = 50.f;    // 要調整
	constexpr float WardenDeaggroRangeM = 80.f;    // 要調整
	constexpr float WardenAttackRangeM  = 7.f;     // 要調整（12m 体のハンマー到達）
	constexpr float WardenDetectSec     = 1.0f;    // 要調整（DETECT の索敵ビーム表示時間 = R-3 テレグラフ）
	constexpr float WardenWindupSec     = 1.2f;    // 確定（sentinel_attack_windup）
	constexpr float WardenRecoverSec    = 2.0f;    // 要調整（攻撃後の隙。CORE_EXPOSED 反撃は縦切りスコープ外）
	constexpr float SentinelAggroThreshold = 0.35f; // 確定
	constexpr float SentinelTierBonus   = 0.05f;   // 確定（Tier0-1 は緩和方向 → 実効 0.30）
	constexpr float SentinelGraceSec    = 3.0f;    // 確定
	constexpr float SentinelDeaggroSec  = 2.0f;    // 確定
	constexpr float SpawnImmunitySec    = 5.0f;    // 確定
	constexpr float CombatRegenDelaySec = 5.0f;    // 確定（A-2）
	constexpr float StallRecoveryRate   = 0.02f;   // 確定 /s（HPn。Guardian 非 aggro 時のみ）
	constexpr float PvpDamageFloor      = 0.10f;   // 確定（I-5: クラッシュだけでは HP 0 に到達しない）
	constexpr float CrystalHpGain       = 40.f;    // 確定
	constexpr float CrystalRpmGain      = 0.05f;   // 確定
	constexpr float CrystalEnergyGain   = 15.f;    // 要調整（§1.1 の Energy 回復量は docs 未定義）
	constexpr float CrystalScore        = 5.f;     // 確定（item_crystal_points）
	constexpr float CrystalRespawnSec   = 20.f;    // 要調整
	constexpr float ShardEnergyGain     = 20.f;    // docs/15 §3（drop 読み替え・承認済み）
	constexpr float ShardDecaySec       = 15.f;    // 確定（blade_decay_sec）
	constexpr float DeathScoreLoss      = 0.40f;   // 確定
	constexpr int32 SliceEvolutionStage = 1;       // EVO_01 = 1段 → シャード k = stage+1 = 2
	constexpr float DummyHealth         = 200.f;   // 要調整（撃破でクリスタル drop）
	constexpr float DummyRespawnSec     = 15.f;    // 要調整

	// ---- 第2回実測対応: プレイヤーを削る圧（Ric 要求 2026-08-16 / 数式・k_hp・floor は不変） ----
	// 全て CFG ノブ。期待被ダメージの試算は README_vslice / docs/15 §5b 参照。
	constexpr float VSDummyRpmnWeak     = 0.75f;   // 弱ダミー×3（旧 0.5 帯 → プレイヤー巡航と対等）
	constexpr float VSDummyRpmnStrong   = 0.95f;   // 強ダミー×2（スピンアップ無しでは勝てない相手）
	constexpr float VSDummyEdgeStrong   = 1.2f;    // 強ダミーの EdgeSharpness（§2.1 の上限値）
	constexpr float VSDummyHealthStrong = 400.f;
	constexpr int32 VSChaserCount       = 2;       // 追尾機（XGearPawn + BotBrain 追跡モード）
	constexpr float VSChaserCruise      = 0.85f;   // 追尾機の Cruise（プレイヤー既定 0.70 より高勢い）

	// ---- 第3回対応（Ric 2026-08-16）----
	// A-3 予備ノブ: 被ヒット後のノックバック免疫秒。🔴 既定 0 = 無効。
	// A-1（cooldown 1.8s）導入後の再測でスタンロックが残存した場合のみ 0.5〜1.0 を設定する。
	constexpr float KnockbackImmunitySec = 0.f;

	// ---- 挟撃 cooldown（並行整備 1-2 / 2026-08-17。比較評価 = docs/15 §5c）--------
	// 推奨案 = 被弾側グローバル cooldown（案A）: 直前被弾から GlobalHitCooldownSec 内の
	// 後続ダメージを GlobalHitDamageMult 倍に減衰（0 = 無効化ではなく半減を推奨 — 脅威は残す）。
	// KnockbackImmunitySec（案B）は移動ロック専用ノブとして併存（役割が別）。
	// 🔴 既定 0 = 現状維持（第5回測定で 1.0 の有効化を提案 — docs/15 §5c）。
	constexpr float GlobalHitCooldownSec = 0.f;    // 提案帯 0.8〜1.2（有効化時 1.0）
	constexpr float GlobalHitDamageMult  = 0.5f;   // cooldown 内の後続ダメージ倍率（半減）

	// ---- B-3 執行演出 v2（並行整備 1-1 / 段階ログ付き再実装） ----------------------
	constexpr float ExecSinkM            = 0.6f;   // 執行確認中に機体が沈み込む深さ（破壊の重さ）
	constexpr float ExecSlamRingSec      = 1.2f;   // 叩きつけ衝撃球の表示秒（旧 0.5 は短すぎて見えない疑い）
	// B-3 執行の体験化: 即時リスポーンをやめ、執行確認時間（カメラが自機の破壊を見る）を挟む。
	constexpr float ExecutionConfirmSec  = 2.0f;   // 提案帯 1.5〜2.5 の中庸（CFG）
	// B-1/B-2/B-3 演出の強度（最小実装・すべて要調整）
	constexpr float DamageFlashAlpha     = 0.35f;  // 被弾の画面端赤フラッシュ強度
	constexpr float DamageFlashSec       = 0.30f;
	constexpr float DamageShakeSec       = 0.25f;  // 被ヒット時のカメラ揺れ（微小）
	constexpr float DamageShakeAmpCm     = 12.f;
	constexpr float VulnFadeAlpha        = 0.15f;  // VULNERABLE 中の危険色調（ビネット代替の常時フェード）
	constexpr float ChasedPulseAlpha     = 0.12f;  // WARDEN 接近の脈動加算
	constexpr float WardenSlamLiftCm     = 180.f;  // windup 中に 12m 体が振りかぶる見た目リフト

	// ---- F-1 ソロフィールド（docs/16 / 2026-08-16 長時間自立タスク・暫定裁定は docs/16 §9） ----
	// 幾何（docs/16 §1 = tools/f1_terrain.py / tools/f1_slots.py と同値を保つ）
	constexpr float F1FieldSizeM       = 420.f;
	constexpr float F1WallHeightM      = 20.f;
	constexpr float F1JrRadiusM        = 70.f;   // 管轄半径 = Guardian の絶対リーシュ（境界 deaggro）
	constexpr float F1JrCenterDistM    = 120.f;
	constexpr float F1NestRadiusM      = 18.f;
	constexpr float F1InnerRadiusM     = 40.f;
	// 管轄 Guardian（bTerritorial / docs/16 §3.2。§2b の執行 = VULNERABLE のみは不変）
	constexpr float F1GuardPatrolRM    = 30.f;   // 巣の周回半径
	constexpr float F1GuardAggroRM     = 45.f;   // 非失速者にもこの距離で aggro（管轄内限定）
	constexpr float F1GuardHeavyHitHp  = 250.f;  // 重撃（執行ではない・floor で必ず生存 → 失速への圧）
	constexpr float F1GuardHeavyKbMps  = 9.f;    // 重撃ノックバック
	constexpr float F1GuardHeavyCdSec  = 3.0f;   // 重撃後の隙（Recover に合流）
	// ポイントエネミー（tier: HP / 撃破時クリスタル drop 数 / FakeRPMn）
	constexpr float F1EnemyRespawnSec  = 45.f;
	// 配置数（07 の CFG ミラー。価値テーブル = docs/16 §3.2）
	constexpr int32 F1RoamBotCount     = 6;      // 中立を徘徊するソロモード機体（暫定解釈 = AI 機体群）
	constexpr float F1RoamRadiusM      = 150.f;

	// ---- スパイク専用（docs 未定義・実装都合。本実装のみで使用） -----------------
	constexpr float KbSpeedScaleMps   = 4.0f;   // ノックバック速度 = KKb × ClashPower_win × これ
	constexpr float KbWinnerRatio     = 0.4f;   // 勝者側の反動（「敗者に強く働く」§2.2）
	// 🔴 A-1（Ric 最優先 2026-08-16 / 第3回 L-3=90 対応）: 同一ペアの再判定猶予。
	// 旧 0.6s では t=24.3〜29.0 に 14 連発（0.4〜0.6s 間隔）が「1交戦」にならなかった。
	// 提案帯 1.5〜2.0 の中庸 1.8 を初期値とする（CFG ノブ）。
	constexpr float ClashPairCooldown = 1.8f;
	// 🔴 v5.1（縦切り不整合対応）: 接触判定の成立距離（円の接触 = r1+r2）と物理ブロックの停止距離が
	// 同一のため、ブロックで止まると判定円が重ならず検知不能だった（UE は接触面に微小隙間も残す）。
	// クエリ側の半径だけをこのマージン分膨らませて「触れたら判定」にする。当たり判定の意味は不変。
	constexpr float ClashContactMarginM = 0.15f;
	constexpr float VisualSpinRps     = 4.0f;   // 見た目回転の最大 rev/s（§2.0: 実回転 20rev/s は再現しない）
	constexpr float AngleFrontCos     = 0.5f;   // 正面/側面/背面の境界（±60°）
}
