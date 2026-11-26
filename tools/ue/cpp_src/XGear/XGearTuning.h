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
	inline const TCHAR* BuildTag = TEXT("XGear cpp v62-15 (2026-09-21 §5-1 続き = アイテム 3 種の UE 取込: ITEM_BOOST_01（加速）/ ITEM_NET_01（ネット強化）/ TURF_FUSED_01（強化 turfball）を 02 へ登録し **verbatim 複製**で取込（検品 = tris 15,250 / 14,527 / 14,744〔上限 20k 内〕・skin/bone/anim 0〔静的〕・最大辺 1.0〔正規化済み〕）。寸法は**ランタイム正規化**が担う（KING_01 同法）。🔴 **原マテリアル保持**（Tripo 焼き込みの単一スロット = 継ぎ目・面が読める。再着色しない = King §3 同法）。プロキシ残置ゼロ = 解決先を旧枠 ITEM_SPEED_01 → **実名 ITEM_BOOST_01** へ・**ログ名も実名へ**・融合 turf は拡大プロキシ → **TURF_FUSED_01 の意匠そのもの**へ差し替え。LogVisualSlotIdentity に **3 スロット追加**（パス照合 + 禁止キー〔旧枠/旧プロキシの混入を弾く〕+ **幾何照合値の実測記録**〔差し渡し・長軸比・材スロット〕。長軸比 0.85〜1.18 は球域として ⚠ を出し、最終判定は至近 4m 実写に委ねる = C-18 の轍を踏まない）。🔴 **BuildTag を整理した**: 版ごとに履歴を前置し続けた結果 **MSVC の文字列リテラル上限 16,380 バイトを超過**してビルドが落ちた（C2026）。**履歴の単一真実源は PROGRESS_F1.md** であり BuildTag ではない → 現行版 + 直近の要点のみを持つ方針へ変更する。 ‖ 直近: v62-14 視線ライトの復活〔三角錐は禁止のまま照射を 26,000→120,000lm・🔴 数値 A/B は 3 手法とも失敗し未取得〔視線 OFF は自動露出が白飛びするので画素平均での比較は原理的に不成立〕〕/ turfball 滞空の是正〔護衛球が Ascend 相を飛ばしていた〕/ 融合強化〔ポッドを host から除外〕/ 注視カメラの降下追尾。 ‖ v62-13 光条コーンの撤廃 + docs/13 §25z「光を幾何形として置かない」。 ‖ v62-12 ライト時間経過 / 視線範囲縮小 / KING_DROP 舞い散り / アイテム射撃落下 / turfball 応酬。 ‖ それ以前の全履歴は **PROGRESS_F1.md** を参照（BuildTag には積まない）");

// v11.1（不具合23）: モーション再生の機械証明。ボーンの実移動量で「動いている」を判定する
constexpr float ANIM_ProofSec   = 0.6f;    // 測定間隔（v11.2: 2.0 → 0.6。walk/run は切替が速く
                                           //  2 秒では証明が残らなかった実測）
constexpr float ANIM_ProofMinMm = 1.0f;    // これ未満なら「静止 = 効いていない」
constexpr int32 ANIM_ProofLogs  = 8;       // ログ上限（常時出力で汚さない）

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
	constexpr float DashEnergyCost    = 8.f;   // v27 §4.1b: 20→8 🔴 縛る資源は CD 1 本（二重に縛ると「予告は見えたが手段が無い」= §2b.2 違反）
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
	// 🔴 v21.1（Ric 所見「歩くスピードが遅い。もっと徘徊させてほしい」）: 4.0 → **7.0**。
	//    実効の巡回速度 = 7.0 × GRD_ProwlMul 0.7 = **4.9 m/s**（従来 2.8 の **1.75 倍**）。
	//    ⚠ 速度を変えたら**歩調の較正を必ず再確認する**（v16 の教訓）。
	//    walk 帯は 0.3〜18.0 / speed_ref 10.2 なので 4.9m/s は walk のまま（rate 0.48）= 帯の変更不要。
	//    滑り率は [GRD追跡] の「滑り」で機械判定する。
	constexpr float WardenPatrolMps     = 7.f;     // 要調整（Ric が数値で追い込める）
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
	// 管轄 Guardian（bTerritorial / docs/16 §3.2）
	constexpr float F1GuardPatrolRM    = 30.f;   // 巣の周回半径
	constexpr float F1GuardAggroRM     = 45.f;   // 非失速者にもこの距離で aggro（管轄内限定）
	// 🔴 設計変更2（Ric 所見 2026-08-16）: 重撃は既定で一撃執行（cvar xgear.GuardianOneShot 1）。
	//    回避3重（windup 1.2s 予告 / 隙 3.0s / 管轄外へ出れば追跡終了）が §2b.2 の即死許容条件。
	//    OFF 時（cvar 0）は従来の 250 ダメージ + floor 生存に戻る（下2定数はその fallback 値として維持）。
	constexpr float F1GuardHeavyHitHp  = 250.f;  // OneShot=0 時の重撃（floor で必ず生存 → 失速への圧）
	constexpr float F1GuardHeavyKbMps  = 9.f;    // 重撃ノックバック（OneShot=0 時のみ）
	constexpr float F1GuardHeavyCdSec  = 3.0f;   // 重撃後の隙（Recover に合流。OneShot でも不変 = 回避報酬）
	// 不具合16: F-1 セッションを実時間で締める（HUD の SESSION 表示と実挙動を一致させる）。
	// 終了時 = サマリ画面 → Enter 再スタート / Esc 終了。旧 v6〜v7.0 の「無制限」は中間サマリ運用の名残。
	constexpr float F1SessionSec       = 300.f;
	// ポイントエネミー（tier: HP / 撃破時クリスタル drop 数 / FakeRPMn）
	constexpr float F1EnemyRespawnSec  = 45.f;
	// 配置数（07 の CFG ミラー。価値テーブル = docs/16 §3.2）
	// 🔴 v166 §1（docs/72 §1）: **最大 9 人**。bot 8 + 自機 1 = 9。
	//   🔴 9 機あるのは最大 9 人だから（docs/72 §1.2）。この対応を崩さない。
	//   7 → 9 の増加耐性は HUD・順位表・レーダーで確認する（docs/65 §1.2）。
	constexpr int32 F1RoamBotCount     = 8;      // 中立を徘徊するソロモード機体（AI 機体群）
	constexpr float F1RoamRadiusM      = 150.f;

	// ================= docs/18 HANDLING 節（v7.0 / bHandlingV2 で隔離） =================
	// 🔴 docs/02 §9 と衝突した3件は既存が正（[F]揺らぎ 報告済み）:
	//   Spinup 消費 = 12/s（docs/18 案 6/s は不採用）/ Dash = 20（案 25 不採用）/
	//   Energy 回復 = 既存 8/s + delay 1.0（案の停止8/巡航4 は不採用）。
	constexpr float HND_Gamma = 0.80f;
	constexpr float HND_ACoast = 2.0f;
	constexpr float HND_ABrake = 6.0f;
	constexpr float HND_RevRatio = 0.35f;
	constexpr float HND_KRelax = 0.25f;          // /s 通常時 RPMn → Cruise_eff 緩和
	constexpr float HND_BrakeChargeMul = 1.5f;
	// 🔴 設計変更1（Ric 所見 2026-08-16 / docs/18 §2.2 v7.1 改訂）: Shift = 持続ブースト。
	//    「減速して溜め、解放して伸びる」エアライド原典は不採用（RPMn=速度+攻撃力 の X-GEAR では
	//    減速チャージが設計と不整合）。Ctrl+Shift の高速チャージ結合は既定 false へ。
	constexpr bool  HND_bBrakeChargeCoupling = false;
	// Shift 保持中の高速状態（体感調整枠）: 目標速度と速度上限を ×この値まで許容。
	// RPMn→1.0 充填が g(RPMn) 経由で速度に乗る従来経路に加え、保持中は v_max を超えて「明確に速い」。
	constexpr float HND_ChargeSpeedCap = 1.15f;  // 提案帯 1.10〜1.25（Dash 1.35 より下 = 序列維持）
	// 持続時間の体感調整枠: Energy 消費 = SpinupEnergyCost × これ。既定 1.0 = docs/02 §9 の 12/s 維持
	// （満タンから約 8.3s 持続 + regen 8/s で回転率が決まる）。短すぎる場合のみ下げる（[F] 報告のこと）。
	constexpr float HND_ChargeDrainMul = 1.0f;
	constexpr float HND_KV = 0.50f;
	constexpr float HND_KGrip = 8.0f;            // /s 横速度の消滅率（docs/18 §3.2 グリップ）
	constexpr float HND_DriftGripMul = 0.35f;
	constexpr float HND_DriftScrub = 3.0f;       // m/s^2 横スクラブ減速
	constexpr float HND_DriftBoost = 1.5f;       // m/s
	constexpr float HND_DriftBoostHold = 0.8f;
	constexpr bool  HND_bDriftBoost = true;
	constexpr float HND_GyroBias = 0.15f;
	constexpr float HND_DashDv = 8.0f;    // v27 §4.1b: 6.0→8.0（予告円から逃げ切る唯一の手段）
	constexpr float HND_DashDur = 0.45f;  // v27 §4.1b: 0.30→0.45（windup 1.2s の中で効く長さ）
	constexpr float HND_DashCap = 1.55f;  // v27 §4.1b: 1.35→1.55（到達 12.4m/s ≈ 必要 11.3 + 余裕）
	constexpr float HND_DashCD = 10.0f;   // v27 §4.1b: 2.0→10.0 🔴 一発勝負（次の予告までに回復しない）
	constexpr float HND_DashRpm = 0.05f;
	constexpr float HND_BurstRpm = 0.30f;
	constexpr float HND_BurstCap = 1.30f;
	constexpr float HND_BurstTau = 0.25f;
	constexpr float HND_BurstSweep = 1.20f;
	constexpr float HND_BurstCD = 1.5f;
	constexpr float HND_BurstYaw = 12.f;         // deg（−spinDir 方向）
	constexpr float HND_BurstYawDur = 0.15f;
	constexpr float HND_BurstSpeedLoss = 0.08f;
	constexpr float HND_BurstAFMin = 1.3f;
	constexpr float HND_BurstEnergy = 20.f;
	constexpr float HND_FlipRpmMul = 0.60f;
	constexpr float HND_FlipRpmDur = 0.4f;
	constexpr float HND_WallMuT = 0.85f;
	constexpr float HND_WallMinBounce = 1.0f;    // m/s
	constexpr float HND_WallKwr = 0.20f;
	constexpr float HND_WallKwrBulk = 0.12f;
	constexpr bool  HND_bWallChip = false;
	constexpr bool  HND_bWallGrind = true;
	constexpr float HND_GrindAngle = 25.f;       // deg
	constexpr float HND_GrindAccel = 1.5f;       // m/s^2
	constexpr float HND_GrindCap = 1.10f;        // ×v_max
	constexpr float HND_GrindRpmDrain = 0.03f;
	constexpr float HND_GrindBrake = 2.5f;
	constexpr float HND_GrindBrakeRpm = 0.06f;
	constexpr float HND_HitStop = 0.06f;
	constexpr float HND_YawLoser = 14.f;
	constexpr float HND_YawWinner = 4.f;
	constexpr float HND_YawChip = 8.f;
	constexpr float HND_SpeedLossWin = 0.05f;
	constexpr float HND_SpeedLossLose = 0.15f;
	// カメラ（docs/18 §8。v8: 動画準拠に微調整 = docs/21 §3a G-10 — 機体を画面下 1/3・地平線を見せる）
	// 🔴 v200 §2: 構図の真実源は 1 か所 = 下の CAM_Preset* 表（アーム・高さ・ピッチ・Lift・段のアーム増）。
	//   v8 の CAM_ArmLenM 7.0 / CAM_HeightM 2.1 / CAM_Pitch −11 と CAM_LookMax / CAM_RecenterDelay / CAM_RecenterRate は
	//   **どのコードからも読まれていなかった**（v9.2 以降）= 値を読むと v8 のカメラに見える偽の真実源なので消した。
	constexpr float CAM_LagPos = 0.12f;
	constexpr float CAM_LagRot = 0.20f;
	// 🔴 v201 §0: FOV の幅（速度連動の下限・上限）は候補の表へ移した（CAM_PresetFovMin / Max）。真実源は 1 か所。
	constexpr float CAM_FovDash = 8.f;
	constexpr float CAM_VulnArmMul = 0.85f;
	constexpr float CAM_ProbeR = 0.3f;
	constexpr float CAM_DriftBlend = 0.40f;      // ドリフト中の速度方向ブレンド

	// クラス表（docs/18 §7。SPINNER=ASSAULT 基準。写像は暫定裁定 = EVO→ASSAULT / R→RUSH）
	// 🔴 v8.1 設計変更4-1（Ric 所見）: v_max を一律 +25%（ASSAULT 8.0→10.0。クラス相対比は維持）。
	//    体感調整枠 — docs/18 §7 の旧値へ戻すには ×0.8。§10 ベンチ期待値は実測 v_max から導出 = 自動追従。
	enum class EHndClass : uint8 { Assault = 0, Rush, Bulk, Agile, Phantom };
	struct FHndClassSpec { float VMax, AAcc, Omega0Deg, KCharge, EN, Mass, Edge; };
	inline const FHndClassSpec HndClass[5] = {
		{10.0f, 3.0f, 180.f, 0.35f, 0.35f, 1.00f, 1.00f},   // ASSAULT（8.0→10.0）
		{12.5f, 2.4f, 120.f, 0.28f, 0.45f, 0.85f, 0.90f},   // RUSH（10.0→12.5）
		{8.125f, 2.0f, 140.f, 0.25f, 0.22f, 1.35f, 1.15f},  // BULK（6.5→8.125）
		{9.375f, 4.0f, 220.f, 0.45f, 0.35f, 0.85f, 0.90f},  // AGILE（7.5→9.375）
		{10.625f, 3.5f, 170.f, 0.40f, 0.40f, 0.75f, 0.85f}, // PHANTOM（8.5→10.625）
	};
	// 進化倍率（docs/18 §7 / evo 1..3 → index 0..2）
	// ══════ 🔴 v171 §1（docs/73 §1）: **進化で能力値は変わらない** ══════
	//   Ric 裁定「進化後の能力値は一定。変わるのは**見た目とアビリティのみ**」。
	//   🔴 段（EvoStage）は残す。段が駆動していた**能力値だけ**を切る。
	//      切ったもの = v_max / 角速度 / 質量 / HP / **機体スケール**
	//      （スケールは当たり判定が変わる = 能力差そのもの。R-3 に反する）
	//   ⚪ `xgear.EvoFlat 0` で旧値（v170 まで）へ戻せる。
	inline const float EvoVmaxOld[3]  = {1.00f, 1.06f, 1.12f};
	inline const float EvoMassOld[3]  = {1.00f, 1.25f, 1.55f};
	inline const float EvoOmegaOld[3] = {1.00f, 0.92f, 0.85f};
	inline const float EvoFlat1[3]    = {1.00f, 1.00f, 1.00f};
	inline const float EvoHp[3] = {1.0f, 1.3f, 1.7f};

	// ================= docs/19 MOB / AGENT 節（v7.0 / bMobAI） ==========================
	constexpr float MOB_ConeDeg = 120.f;
	constexpr float MOB_AllAroundMul = 0.5f;
	constexpr float MOB_AlertSec = 0.4f;
	constexpr float MOB_ThreatDecay = 0.03f;     // /s
	constexpr float MOB_LoseTargetSec = 8.f;
	constexpr float MOB_ReturnSpeedMul = 1.5f;
	constexpr float MOB_VulnThreatMul = 1.5f;
	constexpr float MOB_RpmShockLight = 0.10f;
	constexpr float MOB_RpmShockMid = 0.18f;
	constexpr float MOB_RpmShockHeavy = 0.25f;
	constexpr float MOB_WanderWaitMin = 2.f;
	constexpr float MOB_WanderWaitMax = 6.f;
	// 個体表（docs/19 §5。挙動と HP は本表が正・寸法/ポイントは manifest）
	// Shape: 0=circle(半径=RangeM) 1=cone(角度=ShapeParam・長さ=RangeM) 2=line(長さ=RangeM・幅2m)
	//        3=ring(内=RangeM→外=ShapeParam)
	struct FMobAttack
	{
		const TCHAR* Name;
		float Windup, ActiveSec, RangeM, Dmg, KbMps, RpmShock, CD;
		uint8 Shape;
		float ShapeParam;
	};
	// 🔴 v8.1 設計変更3（Ric 裁定）: PE は攻撃しない = 「体当たりで狩る対象」へ純化。
	//   A[]（攻撃仕様）は**凍結・保存**（xgear.PEAttack 1 で旧挙動へ復帰可能。テレグラフ実装は
	//   Guardian 専用として存続）。狩りの力学 = 既存 ClashPower — Mass/Edge が個体の「手応え」:
	//   強い PE ほど重く（kb 反動が大きく = 自分が跳ね返される）鋭い（削られる）。数式は不変。
	struct FMobSpec
	{
		const TCHAR* Key;
		float AggroR, LeashR, WanderR, VMove, Hp, FrontalMul, RearMul, SocialR, Respawn;
		float Mass, Edge;   // v8.1: 体当たり狩りの手応え（docs/02 §2.1 の MassRel/EdgeSharpness）
		int32 NumAttacks;
		FMobAttack A[2];
	};
	// 🔴 v25: **PE のスコアは大きさに比例**する（Ric 裁定「PE は大きさによってスコアが変わる」）。
	//    差し渡し[m] は `docs/00` §5d のロースター実測値。**固定長の並行配列にしない**
	//    （docs/13 §13 の規約）ので、キーで引く関数を単一真実源にする。
	// 🔴 v35（docs/36 §4）: 寸法表を再定義 — 最小個体を機体同格 1.35m 級へ（Ric 所見「小さすぎて
	//    狙いづらい」）。ネットサイズ帯（evo1 ≤2.2 / evo2 ≤3.2 / evo3 ≤4.5）と整合する配置。
	//    **MobSpanM = ゲームプレイ寸法の単一真実源**（スコア・捕獲判定・実寸スケール）。
	//    実寸スケール = MobSpanM / MobAssetSpanM を BeginPlay で焼く（v9 機体 ×1.5 と同型）。
	inline float MobSpanM(const FString& Key)
	{
		if (Key == TEXT("MON_CRYSTAL_SPIDER"))   { return 1.35f; }   // v35: 0.877 → 1.35
		if (Key == TEXT("MON_SHARD_GOLEM"))      { return 1.80f; }   // v35: 1.60 → 1.80
		if (Key == TEXT("MON_SHIELD_CRAB"))      { return 2.60f; }   // v35: 2.14 → 2.60（evo2 帯）
		if (Key == TEXT("MON_PRISM_SENTRY"))     { return 2.60f; }   // v35: 2.14 → 2.60（evo2 帯）
		if (Key == TEXT("MON_SHARD_HOUND"))      { return 2.00f; }
		if (Key == TEXT("MON_CRYSTAL_BEHEMOTH")) { return 3.00f; }   // v35: 2.69 → 3.00（evo2 帯）
		if (Key == TEXT("MON_CRUSHER_TITAN"))    { return 4.49f; }   // evo3 のみ捕獲可
		if (Key == TEXT("MON_APEX_OVERLORD"))    { return 20.35f; }  // ボス = 構造的に捕獲不能
		return 1.0f;
	}
	// 資産寸（conform 済み glb の実測値 = docs/00 ロースター）。視覚スケールの分母にのみ使う
	inline float MobAssetSpanM(const FString& Key)
	{
		if (Key == TEXT("MON_CRYSTAL_SPIDER"))   { return 0.877f; }
		if (Key == TEXT("MON_SHARD_GOLEM"))      { return 1.60f; }
		if (Key == TEXT("MON_SHIELD_CRAB"))      { return 2.14f; }
		if (Key == TEXT("MON_PRISM_SENTRY"))     { return 2.14f; }
		if (Key == TEXT("MON_SHARD_HOUND"))      { return 2.00f; }
		if (Key == TEXT("MON_CRYSTAL_BEHEMOTH")) { return 2.69f; }
		if (Key == TEXT("MON_CRUSHER_TITAN"))    { return 4.49f; }
		if (Key == TEXT("MON_APEX_OVERLORD"))    { return 20.35f; }
		return 1.0f;
	}
	// 差し渡し 1m あたりの得点。TITAN(4.49m) が従来の 72 点相当になる係数（既存の体感を壊さない）
	constexpr float SCORE_MobPerSpanM = 16.0f;

	// ---- v38 §4 捕獲の浮上輸送（docs/38 §4）: 獲っても上がるまでは自分のものではない ----
	constexpr float CAP_RiseMps      = 3.0f;    // 基準上昇速度（span=Ref のとき）※ v39 でネット Lv 依存へ
	constexpr float CAP_RiseMinMps   = 1.2f;    // 大物の下限（重いほど遅い = 守る時間が長い）
	constexpr float CAP_RiseRefSpanM = 1.35f;   // 速度基準の差し渡し（これで基準速度）
	constexpr float CAP_ScoreLineM   = 25.0f;   // この高度で捕獲者へ得点確定 + 専用演出
	constexpr float CAP_FallMps      = 22.0f;   // 撃墜後の落下速度（接地で中立 Idle へ）

	// ---- 🔴 v39 §1 捕獲の再設計（docs/39 §1）: サイズ判定撤廃・全 PE 捕獲可 / ネット Lv = 浮上速度 ----
	//   難度は「入口（獲れない）」→「出口（運びきれるか撃ち落とされるか）」へ移る。
	//   ネット Lv は evo と非同期の独立ステータス（§1b）。粒の累積（OrbTotalF）で上がる（§1c）。
	constexpr float NET_RiseLv1      = 2.0f;    // Lv1 の基準上昇速度（低 Lv で大物 = 最も長く晒される）
	constexpr float NET_RiseLv2      = 3.5f;
	constexpr float NET_RiseLv3      = 5.5f;
	constexpr float NET_ToLv2        = 2.0f;    // 累積粒価値（unit）Lv1→2
	constexpr float NET_ToLv3        = 5.0f;    // 累積粒価値（unit）Lv2→3
	inline float NetRiseByLv(int32 Lv)
	{
		return (Lv <= 1) ? NET_RiseLv1 : (Lv == 2 ? NET_RiseLv2 : NET_RiseLv3);
	}

	// ---- 🔴 v43 §4 機体 v2「型として読める7機」（docs/43 §4 が docs/40 §2 を上書き）----
	//   9pt/3軸は維持・**効果の幅を体感域まで拡大**。アンカー: 1pt / 3pt / 5pt（2/4pt は線形補間）。
	//   速度 ×0.94/1.03/1.12・ネット浮上 ×0.80/1.00/1.30 + Lv 上限 2/3/3・射撃 KB ×0.85/1.00/1.30 + 弾倉 −20%/0/+30%。
	inline float ProfileAxisLerp(int32 Axis, float A1, float A3, float A5)
	{
		const float a = float(FMath::Clamp(Axis, 1, 5));
		return (a <= 3.f) ? FMath::Lerp(A1, A3, (a - 1.f) / 2.f)
		                  : FMath::Lerp(A3, A5, (a - 3.f) / 2.f);
	}
	inline float ProfileSpeedMul(int32 Axis)   // v43: 1→0.94 / 3→1.03 / 5→1.12（型が最高速で読める）
	{
		return ProfileAxisLerp(Axis, 0.94f, 1.03f, 1.12f);
	}
	inline float ProfileShotMul(int32 Axis)    // v43: KB 1→0.85 / 3→1.00 / 5→1.30
	{
		return ProfileAxisLerp(Axis, 0.85f, 1.00f, 1.30f);
	}
	inline float ProfileMagMul(int32 Axis)     // v43 新設: 弾倉 1→0.80（−20%）/ 3→1.00 / 5→1.30（+30%）
	{
		return ProfileAxisLerp(Axis, 0.80f, 1.00f, 1.30f);
	}
	inline float ProfileNetRiseMul(int32 Axis) // v43 新設: 浮上速度 1→0.80 / 3→1.00 / 5→1.30
	{
		return ProfileAxisLerp(Axis, 0.80f, 1.00f, 1.30f);
	}
	inline int32 ProfileNetCap(int32 Axis)     // v43: 1〜2pt→Lv2 / 3pt〜→Lv3（docs/43 §4 表）
	{
		return (FMath::Clamp(Axis, 1, 5) <= 2) ? 2 : 3;
	}

	// ---- 🔴 v39 §2 捕獲ドローンとバルーン（docs/39 §2）: 撃ち落としの UX ----
	//   捕獲 → ドローンが PE を吊って上昇。ドローン上部の**バルーンだけが被弾点**（本体は無効）。
	//   バルーン破裂 → ドローン失速 → PE 落下（中立）。25m 到達 → 得点 → ドローンは光になり消える。
	constexpr float DRONE_HangM       = 1.6f;    // ドローン本体を PE の何 m 上に置くか（吊り）
	constexpr float DRONE_BalloonUpM  = 1.3f;    // v40: 上面を実測できない異常時のフォールバック位置（下記 SeatK が既定経路）
	constexpr float DRONE_BalloonRM   = 0.55f;   // バルーンの見た目 = 被弾判定半径（三一致）
	constexpr float DRONE_BalloonSeatK = 0.90f;  // v40 §4: バルーン中心 = 実測本体上面 + 半径×SeatK。
	                                             // 1.0=接点で載る / <1=わずかに沈めてマウントに座らせる（浮きを消す）
	constexpr float DRONE_BodyM       = 1.5f;    // v41 §2: 1.0→1.5m（上空 25m での視認性・docs §2b。実寸=見た目=判定は BalloonZCm/リングが本体寸法から算出するため整合維持）
	constexpr float SHOT_LevitateHitRM = 2.0f;  // 浮上中 PE の撃墜判定半径（collision 無効中の固定値）

	// ---- v38 §1 射撃の視認（docs/38 §1）: マズル抑制 + 射程限界の花火 ----
	constexpr float SHOT_MuzzleFxK   = 0.06f;   // マズル火花サイズ（旧 0.18 の ×0.33 = 弾道視認優先）
	constexpr float SHOT_RangeFxK    = 0.28f;   // 射程限界で散る花火（消えるのではなく散る = 射程が見える）

	// ---- v38 §6 近接ブレード（docs/38 §6）: 機体の刃による近接攻撃（HP は削らない = 執行のみ）----
	constexpr float BLADE_MeleeRM      = 5.0f;   // v41: 薙ぎ払いの半径（扇の外周・docs/41 §1b）
	constexpr float BLADE_MeleeFanDeg  = 130.0f; // v41: 前方扇の全角（±65°をカーソル方向中心に薙ぐ）
	constexpr float BLADE_MeleeDurSec  = 0.35f;  // v45 §4c: 0.25→0.35（刃の形が読める走査時間。見た目=判定は不変の対）
	constexpr float BLADE_MeleeCdSec   = 3.0f;   // CD。v41.1 裁定: 攻撃手段は Energy+CD 併用で確定（v27 §A の1資源原則は回避装置=ダッシュ限定）。拒否はプレイヤーへ返す（低音+アイコン明滅・NotifyReject）
	constexpr float BLADE_MeleeKbMps   = 20.0f;  // v42 §1c: 12→20 = 近接の主砲の格（相手を戦線から弾き出す）
	constexpr float BLADE_MeleeRpmChip = 0.06f;  // RPM チップ中（ショット近接チップ 0.03 の 2 倍）
	constexpr float BLADE_MeleeEnergy  = 15.0f;  // Energy 消費（v41.1 裁定: 発動ゲートは Energy + CD 併用）
	// 🔴 v42 §1: ブレードの実体（大型クリスタル刃メッシュ）+ 動作（機体の傾き）+ SLOW
	constexpr float BLADE_MeleeMeshM   = 3.4f;   // v45 §4c: 3.0→3.4（接線構えで形が読める上限帯）
	constexpr float BLADE_MeleeSlowMul = 0.70f;  // §1c: 被弾側 SLOW 倍率（デバフ族 最強1本 = docs/31 §2.1）
	constexpr float BLADE_MeleeSlowSec = 2.0f;   // §1c: SLOW 持続
	constexpr float BLADE_LungeRollDeg = 22.0f;  // §1②: 薙ぎ方向へ機体が傾くロール角
	constexpr float BLADE_LungeSec     = 0.25f;  // §1②: 傾く時間（戻り 0.15s は下の Return）
	constexpr float BLADE_LungeReturn  = 0.15f;  // §1②: 戻り時間
	constexpr float BLADE_LungeImpulse = 4.0f;   // §1②: 踏み込みの前進インパルス（m/s）

	// ---- v35 捕獲ネット NET_ / 射撃再定義 SHOT_（docs/36）------------------------------------
	constexpr float NET_Mps        = 40.f;    // ネット弾速
	constexpr float NET_RangeM     = 28.f;    // 射程（寿命 = Range/Mps = 0.7s）
	constexpr float NET_CdSec      = 1.8f;    // CD のみ・弾数なし（収入の動詞は枯らさない）
	constexpr float NET_HitRM      = 1.0f;    // ネット中心と PE の接触判定の足し込み[m]
	constexpr float NET_SizeEvo1M  = 2.2f;    // §2 evo 連動サイズ（evo_combat.txt が上書き可能）
	constexpr float NET_SizeEvo2M  = 3.2f;
	constexpr float NET_SizeEvo3M  = 4.5f;    // 「無制限」= ロースター最大 TITAN 4.49 を覆う上限
	constexpr float NET_AbsorbSec  = 0.55f;   // 包む → 吸収の演出秒（R-7 但し書き = 軽量）
	constexpr float NET_ProxyLenM  = 0.5f;    // プロキシ/glb conform の全長規格（docs/36 §2）
	constexpr float SHOT_KnockbackMps = 7.5f; // 対機体ノックバックのインパルス（射線方向）
	constexpr float SHOT_GearHitRM    = 1.2f; // 対機体の命中判定半径[m]（旧 素通り分母と同帯）
	// v35 §6 二車線成長（既定 OFF = 現行「オーブが進化の唯一の経路」。Ric の一言で切替）
	constexpr float CAP_EvoLaneSpanNeedM = 24.f;   // 車線A: 捕獲差し渡しの累積[m]が evo+1 に必要な量

	// ---- v35 セムテックス SMTX_（docs/35）-----------------------------------------------------
	constexpr int32 SMTX_MaxField    = 2;     // 同時湧き数
	constexpr float SMTX_RespawnSec  = 50.f;  // 拾得からの再湧き
	constexpr float SMTX_ThrowMinM   = 15.f;  // G 長押しの飛距離帯
	constexpr float SMTX_ThrowMaxM   = 40.f;
	constexpr float SMTX_ChargeSec   = 1.2f;  // 長押し 0→max の到達秒
	constexpr float SMTX_RadiusM     = 6.f;   // 爆発半径（着地と同時・信管なし）
	constexpr float SMTX_FlipSec     = 2.5f;  // 転倒 = 操作不能 → 自動起床
	constexpr float SMTX_LandMarkSec = 0.3f;  // 着地点の光マーカー（予告 = §2b.2 可読性）
	constexpr float SMTX_PickupRM    = 1.6f;  // 拾得の接触半径
	constexpr float SMTX_BlinkHz     = 1.6f;  // 明滅 = 拾えるもの（docs/16 §2d-3 の第三リズム）
	// 🔴 v45 §3b（Ric 指定・docs/35 改訂）: 着地即爆 → **時限爆発**。着地 → 点滅（次第に加速）→ 爆発
	constexpr float SMTX_FuseSec     = 2.0f;  // 着地から爆発まで（CFG）
	constexpr float SMTX_FuseHz0     = 2.0f;  // 点滅の初期周波数
	constexpr float SMTX_FuseHz1     = 10.f;  // 爆発直前の周波数（加速 = §2b.2 の予告）
	constexpr float SMTX_BodySpanM   = 1.40f;  // v62 §1c: 0.85→1.40（Ric「小さい」の再是正・拡大 + 本体内部発光）  // 弾体の見た目差し渡し【暫定裁定 V35-1: docs/35 に
	                                          // 寸法規格なし → 機体より小さく読める帯で仮置き】
	// 🔴 v42 §4: フィールド拾得のアイテム化（透明箱 + 緑の下光 + ゆっくり回転 = アイテムの視覚文法）。緑=拾得（docs/16）
	constexpr float SMTX_ItemSpinDps = 8.0f;  // ゆっくり回転（6〜10°/s の中）
	// 🔴 v44 §7（Ric「小さくて地味」）: 箱 0.9→1.5m・緑光 3000→5200。視認距離較正 = 40m「何かある」/
	//   15m「セムテックスだ」。ブルーム球化の轍は踏まない（形が読める上限 = glow_check で機械判定）
	constexpr float SMTX_CaseSpanM   = 1.8f;  // v48 §1: 1.5→1.8（ショーケースも拡大）
	constexpr float ITEM_CaseSpanM   = 0.5f;  // 🔴 v47 §7: アイテム箱は 0.5m 級（「大きすぎ」の是正。
	                                          //   セムテックスと同じ透明ショーケース文法・接地・緑光・回転）

	// ================= 🔴 v47 生態 v3・移動系・射程・アナウンス（docs/47）=================
	namespace V47
	{
		// §5a 狩場ローテーション: 湧き重心が管轄を移る（収入とリスクの恒久カップリング）
		constexpr float HuntRotSec     = 50.f;    // 45〜60s の中央
		constexpr float HuntShareK     = 0.65f;   // アクティブ狩場が担う湧き比率（60〜70%）
		constexpr float HuntZoneRM     = 38.f;    // 管轄中心からの湧き半径（管轄 70m の内側 = 管轄内率 100%）
		// §5b 階級発光（値の光の言語。金 PE の金 (255,210,90) と不衝突の選定）
		//   S=橙(弱・現行) / M=橙(明) / L=赤橙 / XL=白熱(白金)
		constexpr float ClassGlowLm[4] = {9000.f, 16800.f, 22000.f, 30000.f};
		// 🔴 v62-16 ■10（Ric 裁定）: **光が規模を語る**。
		//   従来は光量だけ階級で変え、**減衰半径は全階級 6m 固定**だった（VIS_MobLightRadM）。
		//   → XL も S も「照らす床の広さが同じ」＝ 規模が足跡に出ていなかった。
		//   docs/13 §25y 要件②「届く」の応用: **大物ほど広い床を照らす**ことで、
		//   遠くからでも「あの明るい輪は大物だ」と地面で読める（発光円盤は §25 違反 = 使わない）。
		constexpr float ClassGlowRM[4] = {5.0f, 7.5f, 10.0f, 14.0f};   // 階級別の減衰半径[m]
		// §5c 階級別の動き: 低 PE = 停止（当てやすい）↔ 高 PE = 活発（価値と難度の一本線）
		constexpr float ClassMoveMul[4] = {0.f, 0.25f, 0.60f, 1.20f};
		// §4 移動系（Ric 指示の挙動変更・承認済み）
		constexpr float BoostStepM     = 1.10f;   // ブースト中のステップ乗越え高（通常 = HND 既定）
		constexpr float DashHopUpM     = 1.0f;    // ダッシュの浮き（0.8〜1.2 の中央）
		constexpr float DashHoverSec   = 0.5f;    // 空中ホバー時間（重力抑制）
		// §6 射撃射程の機体差（Ric 鉄則「射撃の乏しい機体は射程も短い」）: 1pt×0.70 / 3pt×1.00 / 5pt×1.30
		constexpr float ShotRangeMulMin = 0.70f;
		constexpr float ShotRangeMulMax = 1.30f;
		// §8 戦況アナウンス（優先度キュー・頻度上限 = v10 極小 HUD の抑制原則）
		constexpr float AnnounceSec    = 2.5f;    // 表示時間
		constexpr float AnnounceGapSec = 3.0f;    // 最短間隔
	}

	// ================= 🔴 v48 マッシュ / アイテム配分（docs/48）=================
	namespace V48
	{
		// §4 MASH — 硬直押出の射出アイテム（正典名 MASH / ログ [MASH]）
		constexpr float MashProjMps   = 42.f;    // カーソル方向へ直進（セムテックス放物線と軌道差別化）
		constexpr float MashRangeM    = 52.f;    // 射程（寿命 = Range/Mps）
		constexpr float MashSpanM     = 0.5f;    // 弾体の見た目差し渡し（0.5m conform）
		constexpr float MashStunSec   = 1.2f;    // 硬直（操作不能）
		constexpr float MashPushM     = 15.f;    // 押出距離（1.2s かけて = 12.5m/s）
		constexpr float MashPushSec   = 1.2f;
		constexpr float MashHitRM     = 1.6f;    // 命中判定半径（機体のみ）
		// §5 配分（同時数）: セムテックス 3 / 加速 2 / ネット 2 / マッシュ 2・再湧き 40〜50s
		constexpr int32 SmtxCount     = 3;
		// 🔴 v62-16 ■7（Ric 裁定）: マッシュの供給増 = **1 セッション 3〜5 個**の取得を狙う。
		//   実測（200s ラン）= 拾得 **2 件** → 360s 換算 3.6 件で下限ぎりぎりだった。
		//   同時数 2→3・再湧き 45→36s で供給を上げる。上限 5 を超えるなら戻す（下の実測で確認）。
		constexpr int32 MashCount     = 3;
		constexpr float ItemRespawnSec = 36.f;   // v62-16 ■7: 45 → 36（供給増）
	}

	// ================= 🔴 v49 段差乗越え / 狩場の巣（docs/49）=================
	namespace V49
	{
		// §1 不具合55: ブースト段差の是正（真因 = 単発プローブの尾根跨ぎ + 接触時の投影損失）
		constexpr float StepLookSec    = 0.30f;   // ブースト時ルックアヘッド（v × 秒・多点サンプル）
		constexpr float StepKeepMargM  = 0.20f;   // 「登れる」判定の余裕（BoostStepM + これ以内の天面）
		constexpr float StepClimbVz    = 6.0f;    // 壁面型段差の乗越え上昇率（m/s・PD の先回り）
		constexpr float CrestSinkK     = 0.25f;   // ブースト中の下り PD 減衰（山頂滑走 = 波谷に潜らない）
		// §3 狩場 = ガーディアンの巣（3 拠点固定・徘徊 = 巣の周回・遊撃廃止）
		constexpr float NestOrbitMinRM  = 20.f;   // 巣周回の内径（docs/49 §3 = 20〜40m・CFG）
		constexpr float NestOrbitMaxRM  = 40.f;   // 巣周回の外径
		constexpr float NestShareK      = 0.70f;  // PE 湧きの巣比率（統合前 70/30）
		constexpr float FatNestK        = 0.60f;  // 巣分のうち「肥えた巣」（ローテ先）が担う割合
		// §3b 巣の収斂（1:30 這い出し → 4:00 統合 = 第三幕と設計上同時・監査は 1 事象で数える）
		constexpr float NestCrawlStartSec = 90.f;
		constexpr float NestMergeSec      = 240.f;
		constexpr float MergedRM          = 110.f;  // 統合巣の管轄半径（docs/49 = 110m 級）
		constexpr float MergedSpawnRM     = 70.f;   // 統合巣内の湧き半径
		constexpr float MergedShareK      = 0.85f;  // 統合後の湧き比率（85/15）
		constexpr float MergedSectorDeg   = 120.f;  // 統合後の 3 体位相分担（重ならない網）
		constexpr float MergedOrbitSec    = 75.f;   // セクターがゆっくり回る周期（網が巡る）
		constexpr float NestLogSec        = 15.f;   // [NEST] 時系列ログ間隔
		// §4 視線ライト（コーン角・到達は判定定数から構築 = ここには持たない。以下は見た目のみ）
		constexpr float EyeHeightM = 6.0f;    // 投射原点（頭部相当）
		constexpr float EyeLm      = 40000.f; // スポット強度（[PERFW] 実測対象・shadows OFF）
		// §5 bot の人間化（機体物理は不変・**入力の出し方**だけを人間らしく）
		constexpr float BotTurnRateDeg  = 160.f;  // 操舵方位の最大回頭レート（機械的 square turn の禁止）
		constexpr float BotTurnK        = 9.0f;   // 方位スプリング（過操舵→揺り戻しの弾性）
		constexpr float BotTurnDampK    = 4.2f;   // 減衰（臨界未満 = 人間的なオーバーシュート）
		constexpr float BotLockMinSec   = 0.5f;   // 目標切替ヒステリシス（docs/49 §5 = 0.5〜1.5s）
		constexpr float BotLockMaxSec   = 1.5f;
		constexpr float BotSwitchMargin = 0.80f;  // ロック中の切替は 20% 以上良い時だけ
		constexpr float BotAimJitterDeg = 2.6f;   // 射撃/ネットの小偏差（命中率はここで CFG）
		constexpr float BotGoalMinSec   = 0.6f;   // COLLECT 目標の再計算間隔（ピクピク切替の禁止）
		constexpr float BotGoalMaxSec   = 1.2f;
	}

	// ================= 🔴 v50 流体オーラ + Traffic 軌跡（参考 = assets/reference/shaders/traffic_ref.glsl）=================
	namespace V50
	{
		// 新軌跡（Traffic 2D 移植。ストランド数 7 は HLSL 側と一致 = CFG は 07_build_field.py）
		constexpr float TrailWidthM   = 1.10f;  // 幅（7 ストランドが読める幅・旧単線 0.16 から拡幅）
		constexpr float TrailLifeSec  = 1.6f;   // 加齢フェード（材 LifeSec と一致させる）
		constexpr float TrailSegSec   = 0.05f;  // セグメント発生間隔
		constexpr int32 TrailMax      = 48;     // リングバッファ（≈2.4s ぶん）
		constexpr float TrailScrollK  = 2.2f;   // 加齢スクロール速度 → 材 ScrollK
		constexpr float TrailDashSpd  = 6.0f;   // 破線パルス速度 → 材 DashSpd
		// （v50.3: オーラ系定数は全撤去 = Ric 裁定。v50 導入 → v50.2 帯型 → v50.3 退役。
		//   教訓「纏わせるより、流す」— 流体の言語は上の Trail 系 = Traffic 軌跡が恒久正典）
		// §2 v50.3 巣の PE 分散（Ric「集まりすぎ」。巣システム・70/30・可読性は不変）
		constexpr float NestSpawnRM2   = 60.f;   // 巣内湧き半径（38 → ×1.58・管轄 90m 内 = 内率 100% 維持）
		constexpr float MergedSpawnRM2 = 95.f;   // 統合後（70 → ×1.36・統合巣 110m 内）
		constexpr float PESepMinM      = 7.f;    // PE 最小間隔（近すぎる湧きは再抽選 ≤6 回）
	}
	// ================= 🔴 v51（docs/50）=================
	namespace V51
	{
		// §5 正面必登（Ric「真正面から当たった場合は必ず乗り越える」）
		constexpr float FrontalDeg   = 35.f;   // 正面判定（進行方向と面法線のなす角）
		constexpr float FrontalMaxM  = 2.5f;   // 高さ上限（安全弁）
		constexpr float FrontalVzMps = 10.f;   // 必登時の上昇アシスト（2.5m を ≈0.25s で越える）
		// §1 壁マッシュ（巨大壁 = 機体 3 個分 × 2.5 個分）
		constexpr float WallWM       = 4.0f;   // 横幅（1.35 × 3）
		constexpr float WallHM       = 3.4f;   // 縦幅（1.35 × 2.5）
		constexpr float WallMps      = 28.f;   // 弾速（重い壁）
		constexpr float WallRangeM   = 32.f;   // 飛距離
		// §2 シールドバブル（吊られた PE を包む正球・おせんべい禁止）
		constexpr float BubbleK      = 1.25f;  // PE 差し渡し比
		constexpr float BubbleFlow   = 2.2f;   // 球面 UV 乱流の流速
		// §3 蓋の注視カメラ（docs/13 §18.9 承認済み例外）
		constexpr float LidGazeSec   = 2.2f;   // フレーミング時間
		constexpr float LidGazePitch = 38.f;   // 上方パン角（緩やか）
	}
	// ================= 🔴 v52（docs/51）=================
	namespace V52
	{
		// §1 アイテム配置（走路幾何ベース = 座標定数を置かない）
		constexpr float ItemLaneOffM = 12.f;   // 走路中心線からの縁寄りオフセット（幅 40 の内側）
		constexpr float ItemSeatGapM = 22.f;   // セムテックスと別席にする弧長差（走路に沿ってずらす）
		// §1b 色の言語（種別を色が語る。緑 = 拾得の共通文法の上に重ねる）
		constexpr uint8 ItemNetR = 255, ItemNetG = 60,  ItemNetB = 50;    // ネット = 赤
		constexpr uint8 ItemBstR = 60,  ItemBstG = 140, ItemBstB = 255;   // 加速 = 青
		constexpr float ItemColorLmK = 0.75f;  // 色付き光の光量係数（至近の白飛び回避 = docs/13 §19）
		// §3 PE 配置則（小 = 管轄外 / 大 = 管轄内に稀）
		constexpr float BigInNestK  = 0.35f;   // L/XL が巣内に湧く確率（= 稀）
		constexpr float SmallInNestK = 0.10f;  // S/M が巣内に湧く確率（原則は外）
		// §2 活性 PE
		constexpr int32 ActiveMin    = 1;      // 第二幕からの同時数
		constexpr int32 ActiveMax    = 3;
		constexpr float ActiveFromSec = 90.f;  // 第二幕（1:30）から
		constexpr float ActiveScoreMul = 1.5f; // 級 ×1.5
		constexpr float SedateSec    = 8.f;    // 沈静の持続
		constexpr float SedateSpeedK = 0.25f;  // 沈静中の移動倍率
		constexpr float ActiveClaimSec = 8.f;  // 沈静させた者の優先権
		constexpr float TargetRM     = 1.1f;   // 的の判定半径[m]（バルーン文法）
	}
	// ================= 🔴 v57（docs/57）= ルナ・マータ / なすりつけ =================
	// 🔴 設計の核（Ric）=「一人では逃げられない」。逃走でも撃退でも解決せず、
	//    **誰かに押し付けることでしか助からない**（蟲毒の壺の主題）。
	//    死の経路は執行のみ（不変）。ルナ・マータは Guardian と同格の執行者。
	namespace V58
	{
		// §4a タイトルのガーディアン横切り（docs/53 の生きた背景・意図した演出）
		constexpr float TitleCrossMinSec = 25.f;
		constexpr float TitleCrossMaxSec = 40.f;
		constexpr float TitleCrossDistM  = 46.f;   // カメラ前方の横切り距離
		constexpr float TitleCrossSpeedM = 6.5f;   // 歩行速度（walk の雰囲気）
		// §4b 眼の動態（完全追従は禁止 = カーソルへは 10〜20% だけ・遅れて）
		constexpr float EyeFollowK      = 0.15f;   // カーソル追従率（10〜20% の中庸）
		constexpr float EyeFollowLagS   = 1.6f;    // 🔴 v59 §5: 追従の遅延を倍に（0.8→1.6 = より緩慢に）
		// 🔴 v59 §5: 振幅は**画面ピクセルで効く量**にする（Ric が見る量）。
		//   45m 奥の瞳で 2.6m は視角 0.85°≈11px = 静止に見えた（実測 Ric 所見）。
		//   タイトルの蓋（130m 上空）で明確に読める ≈50px を狙い 12m へ拡大。
		//   眼の虹彩径 13m を超えないよう、下の EyeIrisScale で虹彩ごと拡大する。
		constexpr float EyeDriftAmpM    = 8.0f;    // 🔴 v60: 12→8（大きい瞳が虹彩内に収まる範囲・~35px）
		constexpr float EyeDriftPeriodS = 9.0f;    // ドリフトの周期（遅く = 生き物の目線移動）
		constexpr float EyeTitleIrisK   = 1.9f;    // タイトルでは虹彩を拡大（瞳の可動域を確保）
		constexpr float EyeBlinkMinS    = 8.f;     // まばたき間隔（不規則）
		constexpr float EyeBlinkMaxS    = 15.f;
		// §4c MARKED HUD（最小構成: 縮むリング + 脈動音 + 文字。方向ヒント無し）
		constexpr float MarkHudRMax     = 150.f;   // リング開始半径[px]
		constexpr float MarkHudRMin     = 34.f;    // 猶予 0 での半径[px]
		constexpr float MarkHudPulseS   = 1.0f;    // 脈動音の間隔（残 5s で 0.5s に詰まる）
	}
	namespace V59
	{
		// 🔴 §2 活性 PE の走り回り（不具合64）。現在地から広く徘徊 = 「地面を走り回る四足」。
		constexpr float ActiveWanderRM  = 22.f;    // 徘徊半径（現在地基準・広く走る）
		// 診断の正直さ（docs/56 類型A = 再配置を「走行」と誤認しない）:
		//   3s の実移動が「歩行上限×余裕」を超えたら再配置（Respec/王の移送）と判定して除外。
		constexpr float ActiveWalkMarginK = 1.6f;  // 歩行上限の余裕係数（速度×経過×これ を超え = 瞬間移動）
	}
	namespace V60
	{
		// 🔴 §1 タイトルの蓋（130m = 近距離）専用の減光（不具合65: ブルームが眼の形を呑む）。
		//   ゲーム内 240m 用の巨大ルーメンを近距離で浴びると白飛び → 歯車の円盤に見える。
		//   下は「暗い socket に光る眼」= 眼として読める明度（docs/54 §1d / 46 §1c）。
		constexpr float TitleRimLightK = 0.10f;   // 縁灯 5e6×1.25 → ×0.10（socket を暗く）
		constexpr float TitleEyeLightK = 0.05f;   // 🔴 眼の灯 2.2e6 → ×0.05（芯を洗わない = 暗い瞳が読める）
		constexpr float TitleEyeEmisK  = 0.55f;   // 眼虹彩 emis2.55 → ×0.55（琥珀の環）
		constexpr float TitlePupilScaleK = 2.6f;  // 🔴 瞳を拡大（4.6m→~12m）= 芯に**暗い瞳**が読める（虹彩 24.7m 内）
		constexpr float TitleEyeBackK  = 0.18f;   // 奥の眼球(KING_EYE_01 34m)の主張を落とす（環の外の淡い暈）
		// 🔴 v61 §3: refSpeed の**見積を廃し、歩幅を資産から導出**（tools 側 FK 計測・在庫の数値）。
		//   walk_re.glb は root 前進 0（in-place）で歩幅は脚 FK にある。完全 FK で足の前進振幅を実測:
		//   世界歩幅 0.277m / 周期 2.567s = **歩幅速度 0.108 m/s**（= rate1.0 の接地速度）。
		//   rate = 実速 / これ（歩幅÷周期）。🔴 走行 11.25m/s では rate=104（clamp 3.0）= **walk は
		//   ~100× 遅い**。脚が接地に追いつかず、rate では**フットスライドを根絶できない**（歩容の限界）。
		//   → [F] quadruped:run が必須（本値は best-effort。sedate 等の低速では意味を持つ）。
		constexpr float ActiveAnimRefMps = 0.108f;
	}
	namespace V61
	{
		// 🔴 §1 タイトルの眼 = v56 承認済みビジュアルへ完全復帰（v60 §1 の減光/大瞳/socket は全撤去）。
		//   「動き」は**見た目を変えずに**足すだけ = 瞳の位置がゆっくり動く（材・ルーメン・形状は不変）。
		//   振幅は瞳(4.6m) が v56 虹彩(13m) から出ない範囲（中心可動 ≤ 8.4m）。単一 sin で ×1.4 増幅なし。
		constexpr float EyeDriftAmpM    = 7.0f;    // 瞳中心の可動振幅[m]（虹彩内に収まる・位置のみ）
		constexpr float EyeDriftPeriodS = 13.0f;   // 周期（ゆっくり = 生き物の目線移動）
	}
	namespace V57
	{
		// ---- §1 視線（1 位追尾を廃止 → ランダム巡回）----
		constexpr float GazePatrolMps   = 26.f;  // 巡回時に光条の足元が動く速さ[m/s]
		constexpr float GazePatrolHoldS = 1.2f;  // 次の巡回先を決めるまでの間
		constexpr float GazeCatchRM     = 7.0f;  // この距離に入ると捕捉（MARKED）
		constexpr float MarkGraceSec    = 20.f;  // 🔴 猶予。§2b.2 の検算値（最遅機体でも 15.0s で到達）
		constexpr float MarkStickMps    = 34.f;  // 捕捉後の追従速度（張り付く = 振り切れない）
		constexpr float MarkRecatchSec  = 4.0f;  // 執行/なすりつけ後、次に捕捉するまでの最短間隔
		constexpr float MarkPickMinSec  = 8.0f;  // 巡回中、王が次に「目を留める」までの間隔
		constexpr float MarkPickMaxSec  = 14.f;  //（乱択 = 運で選ばれる / docs/57 §0）
		constexpr float MarkChaseMaxSec = 12.f;  // 光条が追いつくまでの上限（安全弁。実際は 2〜4s）
		constexpr float MarkPillarHM    = 55.f;  // 標的の頭上の光柱の高さ[m]
		constexpr float MarkPillarRM    = 1.1f;  // 同 太さ（細い = 狩場柱の撤去とは別物）

		// ---- §2 なすりつけ ----
		constexpr float XferRM          = 8.0f;  // 条件A: この半径に
		constexpr float XferHoldSec     = 0.8f;  //         この秒数 留まると移る
		constexpr float XferImmuneSec   = 3.0f;  // 渡した側の免疫（即座に返らない）
		constexpr float XferSlideSec    = 0.4f;  // 光条が滑って移る演出の尺

		// ---- §3 ルナ・マータ ----
		// 🔴 v61 §2（Ric: 小さすぎ・高すぎ）: 高度を下げ機体に近づける（現行 6〜12m → 2.5〜4m）。
		constexpr float LunaAltMinM     = 2.5f;  // 遊泳高度（地形無視・機体に近い）
		constexpr float LunaAltMaxM     = 4.0f;
		constexpr float LunaSpeedK      = 0.92f; // 標的の最高速に対する比（**わずかに遅い**）
		constexpr float LunaSpawnDistM  = 90.f;  // 出現位置（遠方から泳いで来る）
		constexpr float LunaDiveSec     = 1.6f;  // 降下して執行するまで
		constexpr float LunaDiveRM      = 4.5f;  // 執行の到達半径
		// 🔴 v61 §2（Ric: 小さすぎ）: Guardian 同格（11〜12m）へ近づける。現行 3.2m → 9.0m 級（8〜10m・CFG）。
		constexpr float LunaSpanM       = 9.0f;  // 見かけの差し渡し（Guardian 同格の威圧・標的視点で占有 px 大）
		constexpr float LunaMinOccPx    = 45.f;  // v61 §2: 標的視点で「はっきり見える」占有 px の下限
		constexpr float LunaHoldDistM   = 12.f;  // v61 §2: 標的の前方に保つ水平距離（真上=画角外を避ける）
		constexpr float LunaSwimRate    = 1.0f;  // swim の再生速度（執行の突進では上げる）
		constexpr float LunaDiveRate    = 2.4f;  // 突進時の再生速度（専用モーション無し = §3）

		// ---- §4 AI ----
		constexpr float BotFleeRM       = 26.f;  // 非標的 bot が標的から取る距離
		constexpr float BotSeekRM       = 60.f;  // 標的 bot が「なすりつけ先」を探す半径
	}
	// ================= 🔴 v56（docs/55）= タイトル / ルナ・マータ / 修復三件 =================
	namespace V56
	{
		// ---- §3 残骸粒（不具合60）----
		// 🔴 なぜ大きくするのか: v55 の粒は **0.18m**。20m 先では視直径 0.5° = 数ピクセルで、
		//   「在る・接地している」が真でも**人間には見えない**。
		//   v55 の census は存在と接地を正しく測っており嘘は無かったが、
		//   **見えるかどうかは誰も測っていなかった**（docs/13 §17.1「検査対象 ≠ 体感対象」）。
		//   Ric 指示 = 0.35〜0.5m 級。執行された機体の evo が大きいほど残骸も大きい（R-3 の系譜）。
		constexpr float DebrisSizeEvo1 = 0.35f;
		constexpr float DebrisSizeEvo2 = 0.42f;
		constexpr float DebrisSizeEvo3 = 0.50f;
		inline float DebrisSizeForEvo(int32 Evo)
		{
			return (Evo <= 1) ? DebrisSizeEvo1 : (Evo == 2 ? DebrisSizeEvo2 : DebrisSizeEvo3);
		}
		// 検査: 「見える」の下限。執行点から 20m の距離で確保したい視直径[度]
		constexpr float DebrisSeeDistM   = 20.f;
		constexpr float DebrisSeeMinDeg  = 0.9f;
	}
	// ================= 🔴 v55（docs/54）= 王の蓋 / 残骸粒 / シールド =================
	// 🔴 ここも**見えと読みやすさ**が主。判定値に触るのは §3 の耐久（2→3）だけで、
	//    それは docs/54 §3 で Ric が明示的に指定した値（本書記載は承認済み）。
	namespace V55
	{
		// ---- §1 王の蓋（docs/54 §1b の三層。すべて閉じた立体 = 裏面が原理的に無い）----
		constexpr float LidOuterRM    = 62.f;   // 外環の外半径（旧「差し渡し 120m」を継承）
		constexpr float LidRingWM     = 13.f;   // 外環の幅（径方向）
		constexpr float LidRingHM     = 7.0f;   // 🔴 外環の**厚み**（一枚絵との決定的な違い）
		constexpr int32 LidRingSegs   = 12;     // 十二宮
		constexpr float LidTickWM     = 3.4f;   // 目盛り彫りの幅
		constexpr float LidTickDropM  = 4.2f;   // 目盛りが**下面から**突き出す量（下面が「表」）
		constexpr int32 LidIrisBlades = 8;      // 虹彩の枚数
		constexpr float LidIrisRM     = 31.f;   // 虹彩板の長さ
		constexpr float LidIrisClosedRM = 13.f; // 🔴 閉時の中心半径。板長 31 の内端が中心を越える
		                                        //   = **開口を本当に塞ぐ**（初版は内端 29m で
		                                        //     筒 23m を塞げず、閉じても穴が開いていた）
		constexpr float LidIrisOpenM  = 27.f;   // 開時に外へ退く距離（内端 24.5m > 筒 23m）
		constexpr float LidIrisThkM   = 3.4f;   // 虹彩の厚み
		constexpr float LidTubeRM     = 23.f;   // 筒の内半径
		constexpr int32 LidTubeStaves = 16;     // 筒の縦桟（**内面**が見える = 奥行き）
		constexpr float LidTubeLenM   = 58.f;   // 筒の長さ（上へ）
		constexpr float LidEyeRecessM = 45.f;   // 🔴 眼は開口面でなく**筒の奥**（覗いている感の芯）
		constexpr float LidEyeIrisRM  = 13.0f;  // 眼の虹彩の半径
		constexpr float LidEyePupilRM = 4.6f;   // 瞳の半径
		constexpr float LidEyeTrackM  = 6.2f;   // 瞳が追従でずれる最大量（眼球ごと回さない）
		constexpr float LidSpinDps    = 0.55f;  // 外環の微速回転（§1e「静止画にしない」）
		constexpr float LidBlinkSec   = 11.0f;  // まばたきの間隔（長間隔）
		constexpr float LidOpenRate   = 0.28f;  // 開閉の追従速度
		constexpr float LidGazeRateM  = 26.f;   // 光条の足元が動く速さ[m/s]
		constexpr float LidShaftRM    = 11.f;   // 光条が地面で広がる半径（太いと画面を塞ぐ）
		// §1d トーン: 血の赤を避け **琥珀〜金〜白金**（王 = 怪物ではなく君主）
		constexpr float EyeAmberR = 2.55f, EyeAmberG = 1.42f, EyeAmberB = 0.44f;

		// ---- §2a 残骸粒の接地（docs/54・不具合59）----
		//   「散布 → 落ちる → 跳ねる → 止まる」を最小限の物理感で。**必ず地面で止まる**ことが要件。
		constexpr float DebrisGravMps2 = 13.0f;  // 落下（火花より重い = 破片の質量感）
		constexpr float DebrisBounceK  = 0.34f;  // 跳ね返り係数（1 回跳ねて落ち着く程度）
		constexpr float DebrisFrictK   = 0.55f;  // 接地時の水平減衰（転がって止まる）
		constexpr float DebrisScatMps  = 4.2f;   // 散布の初速（執行点から飛散）
		constexpr float DebrisScatUpK  = 0.75f;  // 上向き成分
		constexpr float DebrisRestMps  = 0.45f;  // これ以下は静止とみなす
		constexpr float DebrisSettleSec= 0.20f;  // 静止判定の保持時間
		constexpr float DebrisGapTolCm = 12.0f;  // 🔴 検査の許容: 底面と地面の差（浮遊/埋没 0 の定義）

		// ---- §3 シールドの 3 段化（docs/54 §3・Ric 指定）----
		// 🔴 **裁定済み（Ric 2026-09-02 / docs/54 §3a）。自由なチューニング値ではない。**
		//   根拠 = **色の 3 段と耐久の 3 発は不可分**。2 にすると展開した瞬間から「黄」になり、
		//   プレイヤーは「安定（自機色）」を一度も見ない = 残数が読めない問題の是正が薄まる。
		//   経済 A/B（v55・各 4 本）は 奪取 2.0 対 3.8 で**どちらも合格**だが n=4 で有意差なし
		//   → 経済ではなく**色の設計整合**で決めた、という構造の裁定。
		//   ⚠ ここを変えるなら **ShieldTierName と RefreshShieldVisual の段も同時に書き直すこと**
		//     （表と耐久はセット）。A/B は `xgear.ShieldHits` で再ビルドなしにできる。
		constexpr int32 ShieldHits3   = 3;      // 2 → 3（1 発で割れる心もとなさの解消）
		constexpr float ShieldFlashSec= 0.35f;  // 被弾の波紋（一瞬の衝撃波）
		constexpr float ShieldBlinkHz = 5.0f;   // 残 1 の明滅
	}
	// ================= 🔴 v53（docs/52）= 軽量化と演出の磨き =================
	// 🔴 ここは**見えのみ**を触る。判定値（半径・ダメージ・スコア・浮上速度）は一切含めない。
	//    火花は当たり判定を持たない純粋な提示層なので、価値階層 4「破壊の美」に属し、
	//    1〜3（公平性・操作感・奪う快感）に触れない = 自立実行で動かしてよい唯一の層。
	namespace V53
	{
		// ---- §4a 火花の物理化（現行 = 相対速度 3 段の円錐散布 → 温度・重力・バウンド）--------
		// 温度の遷移: 白熱 → 橙 → 暗赤へ**時間で冷える**。金属衝突の説得力はほぼこれで決まる。
		constexpr float SparkGravMps2   = 11.0f;  // 重力（旧 VIS_ShardGravityMps2 3.5 = ふわり浮く結晶片）
		constexpr float SparkBounceE    = 0.34f;  // 路面反発（1〜2 回跳ねて消える）
		constexpr float SparkBounceFric = 0.62f;  // バウンド時の水平減衰
		constexpr int32 SparkBounceMax  = 2;      // 跳ねる回数の上限（docs/52「1〜2 回」）
		constexpr float SparkSpdLo      = 0.25f;  // 初速のばらつき（旧 0.35〜1.00 → 広げる）
		constexpr float SparkSpdHi      = 1.15f;
		constexpr float SparkTintK      = 0.18f;  // 自機色を**芯にわずかに**混ぜる比（熱の色が主）
		constexpr float SparkGain       = 7.0f;   // 材のエミッシブ利得
		// 衝突の質: 正面 = 前方への大きな飛散 / 擦過 = 接触線に沿った細く長い火花
		constexpr float ImpactConeK     = 0.70f;  // 正面: 円錐を絞る（= 指向性が読める）
		constexpr float ImpactSpeedK    = 1.35f;
		constexpr float ImpactCountK    = 1.30f;
		constexpr float GrazeFanDeg     = 12.f;   // 擦過: 接触線まわりの薄い扇（面ではなく線）
		constexpr float GrazeSpeedK     = 1.60f;
		constexpr float GrazeLongK      = 2.60f;  // 粒を長く伸ばす（= 細く長い火花）
		// 接触点の一瞬の閃光。🔴 球体禁止法: **球にならない形**で出す = 細長い光条を交差させる
		//   （4 条・アスペクト比 ≈18:1）。丸い塊にすると glow_check --spheres に落ちる。
		constexpr int32 FlashRays       = 4;
		constexpr float FlashLifeSec    = 0.035f; // 1〜2 frame（60fps で ≈2）
		constexpr float FlashLenM       = 0.55f;
		constexpr float FlashThickM     = 0.030f;
		// ---- §4c 上限（火花は同時多発しうる）------------------------------------------------
		constexpr int32 BurstSoftMax    = 16;     // これを超えたら粒数を半減
		constexpr int32 BurstHardMax    = 28;     // これを超えたら発火しない（[VFX] に必ず記録）
		// ---- §2 ランタイム軽量化（**見えのコストだけ**を落とす。判定は不変）------------------
		constexpr float CullSmallM      = 140.f;  // 小物（粒・弾・火花）の描画距離上限
		constexpr float CullItemM       = 200.f;  // 拾得アイテムの箱（40m 色識別 = docs/51 §1b は不変）
		// 🔴 可読性が要る物（階級発光・巣リング・バルーン・視線）は**対象外**（docs/52 §2）
	}
	constexpr float SMTX_GreenLm     = 5200.f;

	// ---- v35 PE 物理（docs/36 §4 = バウンス化・貫通 0）---------------------------------------
	constexpr float MOB_BounceEN     = 0.60f; // 反発係数（壁バウンス e_n 0.60 と同系 = 理不尽にしない）
	constexpr float MOB_BounceMinMps = 1.5f;  // 最低分離速度（張り付き防止）

	// ---- v36 フリーカーソル照準・視点リーン（docs/37 §2。基底 = v10 チェイスカム不変）--------
	constexpr float CAM_LeanYawMaxDeg   = 35.f;  // カーソル左右端でのヨー・オフセット上限
	constexpr float CAM_LeanPitchUpDeg  = 18.f;  // 上リーン（天空の扉 271m/目 330m を見上げる駆動）
	constexpr float CAM_LeanPitchDownDeg = 8.f;  // 下リーン
	constexpr float CAM_LeanDeadzone    = 0.15f; // 中央帯（この範囲では中央復帰）
	constexpr float CAM_LeanInSpeed     = 6.f;   // リーン追従の補間速度
	constexpr float CAM_LeanBackSpeed   = 4.f;   // 中央復帰の補間速度

	// ---- v36 ブレード近接化（docs/37 §3 = ナイフファイトの武器）------------------------------
	constexpr float SHOT_MeleeRM        = 12.f;  // 近接帯: この飛行距離以下は全力
	constexpr float SHOT_MeleeFalloffEndM = 40.f; // 減衰の終端（この距離で最小倍率へ）
	constexpr float SHOT_MeleeKbMinMul  = 0.3f;  // 遠距離の KB 最小倍率（遠距離狙撃の否定）
	constexpr float SHOT_MeleeRpmChip   = 0.03f; // 近接命中の RPM チップ小（Clash が削る前例に連なる。
	                                             // 死の経路 = 執行のみは不変 = RPM は生命ではない）
	constexpr int32 SHOT_MeleeChipOn    = 1;     // 既定 ON（Ric 確認事項 §7-1。0 = ノックバックのみ）

	// ---- v36 PE 静穏化（docs/37 §4 = フィールドに滞在する生き物）-----------------------------
	constexpr float MOB_CalmWanderRM    = 6.f;   // 滞在+微動の徘徊半径
	constexpr float MOB_CalmMoveMps     = 0.6f;  // 微動速度（turf SLOW でさらに鈍る = 捕獲補助）

	// ---- v36 網の UE 実装（docs/37 §1b = サイズ=見た目=判定の三一致）--------------------------
	constexpr float NET_DeploySec       = 0.15f; // 展開（プロング方位から網が張る）
	constexpr float NET_WrapSec         = 0.25f; // 包む（PE を目掛けて収縮）
	constexpr int32 NET_StripN          = 8;     // 網の骨（エッジビーム相当のエミッシブ・ワイヤ本数）
	constexpr float NET_AnchorRM        = 0.25f; // 規約アンカー半径（glb ソケット非依存 = 個体差に頑健）

	// ---- v37（docs/37 追補 = 上空射撃・命中フィードバック・turf 前方射出・三球ボーラス）--------
	constexpr float SHOT_HitFlashSec    = 0.12f; // 不具合41c: 被弾側の一瞬フラッシュ（×VIS_LockBoostMul）
	constexpr float SHOT_GlowK         = 3.2f;  // 不具合41a: 弾体グロー増（旧 2.2。端面向きの視認）
	constexpr float SHOT_SpinDps       = 900.f; // 不具合41a: 飛行軸まわりの自転（きらめき + 回転文法）
	constexpr float TURF_LaunchRM       = 10.f;  // v37: 前方低伸の固定飛距離（docs/31 §0g）
	constexpr float TURF_LaunchMps      = 16.f;  // v37: 低伸速度（低く速く直線 = semtex 放物線と差別化）
	constexpr float TURF_BannerSec      = 0.6f;  // v38 §5: 射出時の旗印バナー（エミッシブ）の寿命
	constexpr float NET_BallM           = 0.20f; // v37: 三球ボーラスの球径（NET_BALL_01 conform 規格）
	constexpr float NET_BallSpinDps     = 540.f; // v37: 編隊スピン（展開で停止 = 回転の有無で状態を語る）

	inline const FMobSpec MobSpecs[] = {
		{TEXT("MON_CRYSTAL_SPIDER"), 14, 30, 10, 7.0f, 120, 1.0f, 1.0f, 12, 20, 0.85f, 0.90f, 1,
		 {{TEXT("Lunge"), 0.6f, 0.2f, 3.f, 25, 1.5f, MOB_RpmShockLight, 2.0f, 2, 0}}},
		{TEXT("MON_SHARD_GOLEM"), 12, 25, 8, 3.5f, 400, 1.0f, 1.4f, 0, 40, 1.35f, 1.00f, 1,
		 {{TEXT("Slam"), 1.2f, 0.2f, 3.f, 70, 3.5f, MOB_RpmShockHeavy, 3.5f, 0, 0}}},
		{TEXT("MON_SHIELD_CRAB"), 12, 25, 8, 4.5f, 320, 0.3f, 1.5f, 8, 40, 1.20f, 1.15f, 2,
		 {{TEXT("Claw"), 0.8f, 0.2f, 2.5f, 45, 2.5f, MOB_RpmShockMid, 2.5f, 1, 90},
		  {TEXT("Charge"), 1.0f, 0.3f, 8.f, 60, 4.0f, MOB_RpmShockHeavy, 6.0f, 2, 0}}},
		{TEXT("MON_PRISM_SENTRY"), 25, 0, 0, 0.f, 500, 1.0f, 1.0f, 0, 90, 1.30f, 0.80f, 1,
		 {{TEXT("Laser"), 1.5f, 0.3f, 25.f, 80, 2.0f, MOB_RpmShockMid, 4.0f, 2, 0}}},   // 側面×1.3 は cpp 特例
		{TEXT("MON_SHARD_HOUND"), 18, 35, 12, 8.5f, 180, 1.0f, 1.0f, 20, 30, 0.85f, 0.95f, 1,
		 {{TEXT("Bite"), 0.5f, 0.2f, 2.f, 30, 2.0f, MOB_RpmShockLight, 1.5f, 1, 60}}},
		{TEXT("MON_CRYSTAL_BEHEMOTH"), 16, 40, 10, 5.5f, 900, 1.0f, 1.3f, 0, 120, 1.40f, 1.10f, 2,
		 {{TEXT("Rush"), 1.0f, 0.3f, 12.f, 90, 5.0f, MOB_RpmShockHeavy, 5.0f, 2, 0},
		  {TEXT("Stomp"), 1.3f, 0.2f, 5.f, 110, 4.0f, MOB_RpmShockHeavy, 6.0f, 0, 0}}},
		{TEXT("MON_CRUSHER_TITAN"), 20, 45, 10, 4.0f, 1800, 1.0f, 1.2f, 0, 180, 1.40f, 1.20f, 2,
		 {{TEXT("Slam"), 1.5f, 0.2f, 6.f, 150, 6.0f, MOB_RpmShockHeavy, 5.0f, 0, 0},
		  {TEXT("Shockwave"), 2.0f, 0.3f, 6.f, 100, 5.0f, MOB_RpmShockHeavy, 10.0f, 3, 14}}},
	};
	constexpr float MOB_SentrySideMul = 1.3f;   // SENTRY 弱点 = 側面
	constexpr float MOB_SentryTrackDeg = 45.f;  // Laser 追尾 °/s
	constexpr float MOB_LineWidthM = 2.f;
	constexpr float MOB_HoundFlankDeg = 90.f;   // パック側面回り込み（±）

	// 徘徊機体（docs/19 §7）
	constexpr float AGENT_HuntR = 40.f;
	constexpr float AGENT_HuntRpmMin = 0.6f;
	constexpr float AGENT_HuntHpMargin = 0.2f;
	constexpr float AGENT_FleeHpn = 0.35f;
	constexpr float AGENT_BurstRange = 3.0f;
	constexpr float AGENT_ApproachAngle = 60.f;
	constexpr float AGENT_VulnHuntMul = 2.0f;
	// ---- v14 好敵手化（docs/27 §3 欠落② / 目的は難度上げではなく **読める相手** にすること）----
	//   🔴 従来は毎秒 Rand < aggression で HUNT を抽選していた = **同じ個体が毎秒別人**になる。
	//      読めない相手には狡猾さが効かない（蟲毒 原則1 の前提が崩れる）。→ **しきい値で決定論化**。
	constexpr float AGENT_ArchAggro  = 0.62f;  // これ以上 = 執行型（条件が揃えば必ず襲う）
	constexpr float AGENT_ArchTimid  = 0.38f;  // これ以下 = 収集型（襲わない・早く逃げる）
	constexpr float AGENT_OrbSeekR   = 55.f;   // オーブを取りに行く探索半径（プレイヤーと奪い合う）
	constexpr float AGENT_GreedOrbMul = 1.6f;  // greed が高いほどオーブを優先（距離を割り引く）
	constexpr float AGENT_JrFleeBonus = 0.35f; // FLEE 時に管轄を「逃げ込み先」として割り引く係数
	constexpr float AGENT_ParaPushR  = 45.f;   // 寄生を押し付けに行く探索半径
	constexpr float AGENT_UpsetSeekMul = 0.55f; // 自分より上位の相手は距離を割り引いて狙う（D-2 の対称）
	// 性格（F-1 の 6 体 = 2猛/2中/2臆病。{aggression, greed, caution}）
	inline const float AgentPersona[6][3] = {
		{0.9f, 0.3f, 0.2f}, {0.8f, 0.4f, 0.3f},
		{0.5f, 0.6f, 0.5f}, {0.5f, 0.5f, 0.5f},
		{0.2f, 0.8f, 0.8f}, {0.15f, 0.9f, 0.9f},
	};

	// ================= docs/21 v8 VISUAL 節（動画準拠ルック / xgear.VisualV8 で隔離） ========
	// 完成形リファレンス動画（assets/reference/target/）の解析 = docs/21。全て CFG・VSlice/V0 不変。
	// 機体アンダーグロー（§2c-5: 「暗いのに読める」= 床反射 + 下面光の二重化）
	// v10.1 設計変更8: 外付け灯は「周囲を照らす」機能に絞る（発光の主役 = emissive 内部放射）
	// 🔴 v10.3: 走路アルベドを 5.5 倍にした（段差視認性）副作用で、アンダーグローの床反射が
	// **自機を飲み込む巨大な光溜まり**になっていた（実測: 自機が画面から判別できない = Ric の
	// 「マテリアル感が変化なし」の一因）。光源を絞り、発光の主役を機体本体の emissive に戻す
	// 🔴 v168 §3: ここを 500 → 180 に落として白飛びを直そうとしたが、**悪化した**
	//   （灰に見える個体が 3 → 5 体）。つまり画面の白は UnderGlow が作っていない。
	//   推測で下げた値は**戻す**。真因の名指しは v169（容疑 = 前照灯）。
	constexpr float VIS_UnderGlowIntensity = 500.f;   // 2000 → 500
	constexpr float VIS_UnderGlowRadiusM   = 3.2f;    // 5 → 3.2（足元だけを縁取る）
	// 速度光軌跡（G-7: 自機青 / 敵赤・エミッシブ実メッシュ = 鏡面床に映る）
	constexpr float VIS_TrailSegSec        = 0.06f;   // セグメント発生間隔
	constexpr int32 VIS_TrailMax           = 36;      // リングバッファ長（≈2.2s ぶん）
	constexpr float VIS_TrailWidthM        = 0.16f;
	constexpr float VIS_TrailLifeSec       = 1.4f;    // フェード寿命
	constexpr float VIS_TrailZOffsetM      = 0.06f;   // 床上オフセット（Z ファイト回避）
	constexpr float VIS_TrailMinSpeedMps   = 2.0f;    // これ未満では軌跡を出さない
	constexpr float VIS_TrailGlowK     = 2.2f;  // v10.2: 8.0 → 4.4（新アングルでは軌跡が機体を白飛びさせ、内部発光が読めなかった実測）     // エミッシブ強度係数
	// 執行 = 結晶片の雲（G-4 / docs/21 §3e の3段: コア閃 → 破片放射 → 滞留）
	constexpr int32 VIS_ShardCount         = 42;
	constexpr float VIS_ShardLifeSec       = 2.0f;
	constexpr float VIS_ShardSpeedMps      = 9.f;     // 初速（急減速して滞留）
	constexpr float VIS_ShardDrag          = 2.2f;    // /s
	constexpr float VIS_ShardGravityMps2   = 3.5f;    // 弱重力（結晶片はゆっくり沈む）
	constexpr float VIS_ShardGlowK         = 20.f;
	constexpr float VIS_ShardFlashLm       = 40000.f; // コア閃の点光源（急減衰）
	// キルカメラ（G-5: 執行/撃破の瞬間へ視線を寄せる。移動は奪わない = 動画 9〜11.5s の文法）
	// 🔴 v44 §1: キルカメラ（G-5）は**撤去**（Ric 裁定 = 執行時の強制注視禁止 / docs/13 §18）。
	//   Sec/RangeM は休眠正典（再導入禁止の記録）。TurnDeg のみ**カメラ一般の旋回レート**として存続。
	constexpr float VIS_KillCamSec         = 2.0f;    // 〔退役 v44〕
	constexpr float VIS_KillCamRangeM      = 80.f;    // 〔退役 v44〕
	constexpr float VIS_KillCamTurnDeg     = 200.f;   // カメラ旋回レート（ロック追従等が使用・名は歴史）
	// ネームプレート（G-6）/ 極小 HUD（G-8）
	constexpr float VIS_NameplateRangeM    = 70.f;

	// ================= v8.1（Ric 検収 100 点回の所見反映 / 2026-08-16） ====================
	// 設計変更4-2: 見た目回転の速度連動（内部 RPMn・判定は不変 = §2.0 の分離を保ったまま
	// 「回転 = 速度 = 攻撃力」が視覚で読める。アイドル 30% + 速度比例 70%）
	constexpr float VIS_SpinIdleMul    = 0.30f;
	constexpr float VIS_SpinSpeedMul   = 0.70f;
	// 設計変更4-4: Shift = トグルブースト。ON 中は低速からでも急加速（0→最高速級 ≈ RampSec）
	constexpr float HND_BoostRampSec   = 1.2f;   // 立ち上がり（CFG・体感調整枠）
	// 設計変更5: R = ロックオン二段（既定 = ソフト / xgear.HardLock 1 = カメラ+機首の完全追尾）
	constexpr float LOCK_RangeM        = 70.f;   // 取得距離
	constexpr float LOCK_BreakM        = 90.f;   // 喪失距離
	constexpr float LOCK_CamBiasDeg    = 22.f;   // ソフトロックのカメラバイアス上限（機首は回さない）
	constexpr float LOCK_HardSteerDiv  = 40.f;   // ハードロック: Δyaw がこの角度でフルステア
	// 不具合17: Mob の向き変更レート上限（瞬時スナップが接触距離で ±180° 振動 = 謎の高速回転の正体）
	constexpr float MOB_TurnDeg        = 220.f;  // °/s（読める向き直り = TERA 流儀）

	// ================= v9（フィールド刷新回 / docs/23・docs/21 §6b） ====================
	// タスク5:【暫定裁定 V9-3】機体スケール ×1.5（判定も比例 = EvolutionScale。R-3「見た目=判定」維持）
	constexpr float V9GearScale        = 1.5f;
	// タスク4: 接地移動（PE/Guardian。プレイヤーのホバーは docs/02 §1c のまま不変）
	constexpr float GND_SlopeAlignRate = 6.f;    // /s 傾斜姿勢の追従
	constexpr float GND_GuardBobM      = 0.45f;  // Guardian 歩行の上下動（12m 体・ストライド毎）
	constexpr float GND_GuardStrideM   = 7.0f;   // 一歩の距離（bob 位相の基準）
	constexpr float GND_GuardSwayDeg   = 2.5f;   // 重心の左右揺れ（ロール）
	constexpr float GND_GuardFootRingM = 4.0f;   // 接地衝撃デカール半径（読める重量感）
	// タスク1: カメラ v2（docs/21 §6b-1 = 低く・近く・揺れる。全て CFG）
	constexpr float CAM_V9ArmLenM      = 5.2f;   // 7.0 → 5.2（動画準拠の近さ）
	constexpr float CAM_V9HeightM      = 1.6f;   // 2.1 → 1.6
	constexpr float CAM_V9Pitch        = -8.f;   // −11 → −8
	constexpr float CAM_DriftBankDeg   = 4.f;    // ドリフト中のカメラバンク（横 G の可視化）
	constexpr float CAM_DriftLagMul    = 0.65f;  // ドリフト中の視線追従を遅らせる倍率（横滑りが見える）
	constexpr float CAM_ShakeSpeedAmpCm = 1.6f;  // 速度連動 微振動の最大振幅（既定控えめ・0 で無効）
	constexpr float CAM_ShakeAccelAmpCm = 2.5f;  // 加速度（ブースト立ち上がり等）由来の振幅
	constexpr float CAM_ShakeHz        = 11.f;
	constexpr float CAM_BoostArmMul    = 0.86f;  // ブースト中の寄り（アーム短縮）
	constexpr float CAM_LockArmMul     = 0.92f;  // ロック対象接近時の寄り
	constexpr float CAM_ZoomRate       = 3.5f;   // 寄り/戻りの補間 /s
	// タスク2: Guardian 軌道予測（docs/19 原則「予測は読める予測でなければならない」）
	constexpr float WardenPredictSec   = 0.9f;   // 偏差撃ちの先読み秒（0 = 旧挙動 = 現在位置打ち）
	// タスク6: 視点切り替えブースト（2案・個別 CFG。Ric 実走で選定）
	constexpr bool  HND_bViewBoostX    = true;   // 案X: 後方視点(RMB)中のブースト点火で +Δv
	constexpr float HND_ViewBoostDv    = 3.0f;   // 案X のボーナス（m/s・前方）
	constexpr bool  HND_bViewResetY    = true;   // 案Y: V キー = 視点即時リセット（コンボ運用）

	// ================= v9.1（Ric 実走所見 = 録画あり / 2026-08-16） ======================
	// 不具合18: スポーンの接地確定 + 直後セーフティ
	constexpr float SpawnGroundTraceM  = 300.f;  // スポーン時の接地トレース長（上下）
	constexpr float SpawnSafetySec     = 1.0f;   // 地形下落下の検知→上面復帰の監視窓
	constexpr float MoveGroundTraceM   = 50.f;   // 移動ホバーの下方トレース（10m → 50m: 段差 ±13m 地形対応）
	// F-2 登坂（docs/25 §6）: ホバー PD の前方プローブ。中心トレースのみだと坂で
	// カプセル前端が斜面に食い込み「スライド上昇 vs PD 押し下げ」が膠着する（塔プローブ実測）。
	// 前方 (R+この距離) の地面を見て高い方を採用。平地では恒等 = VSlice/V0 挙動不変。
	constexpr float HND_SlopeProbeM    = 0.5f;   // 前方プローブの追加距離（capsule 半径に加算）
	constexpr float HND_SlopeMaxTan    = 0.70f;  // 走行可能勾配 tan35°。これ超の持ち上げは壁扱い
	// 設計変更6: 機微性 = 「初速から速い」への転換（docs/18 §2-3 v9.1 改訂 = エアライド原点回帰）
	constexpr float HND_GBase          = 0.80f;  // 速度ベース底上げ: v_tgt = t·vmax·(GBase + (1−GBase)·r^γ)
	                                             // → 移動はいつでも機敏・RPMn は攻撃力/Clash 優位の軸へ
	constexpr float HND_V91AccelMul    = 2.7f;   // a_acc 一律増（ASSAULT 3.0→8.1 = 0→巡航 ≈1s）
	constexpr float HND_V91OmegaMul    = 1.25f;  // ω0 引き上げ（ASSAULT 180→225°/s）
	constexpr float HND_LowSpdTurnBonus = 0.60f; // 低速時の旋回ボーナス（停止付近 ×1.6 = その場旋回）
	// 設計変更7: オブジェクト衝突の跳ね返り（エアライド感 = ぶつかっても止まらない）
	constexpr float HND_ObjBounceEn    = 0.60f;  // 結晶/構造物の反発（壁 e_n 0.22〜0.45 より弾む・CFG 帯 0.55〜0.65）
	constexpr float HND_ObjBounceRpmMul = 0.40f; // RPMn 損失を軽微に（×0.4）
	constexpr float HND_ObjHitStop     = 0.03f;  // 短ヒットストップ
	// （v9.2: 床サイリウム定数は撤去 — 機体ライト方針へ転換 = docs/16。VIS_Mob/Guard/PrismLight 参照）
	// ゾーン色（07 ZONE_HUE のミラー / A=琥珀金 B=シアン C=マゼンタ N=紫）
	inline const FLinearColor ZoneHue[4] = {
		{1.0f, 0.55f, 0.10f}, {0.10f, 0.80f, 1.0f}, {1.0f, 0.15f, 0.70f}, {0.45f, 0.20f, 0.95f}};

	// 🔴 不具合22（v10.2 根本解決 / Ric「設計から見直せ」）: キー別ランタイム補正は**撤去**。
	// 軸は **conform 段階で正規化**する（tools/conform_gear_axis.py = PCA + 面法線 + 質量分布の
	// 重み付き投票で盤面を推定し、y-up / 前方 +X / 原点 = 接地面中心へ剛体変換。docs/13 §9）。
	// 本関数は互換のため恒等を返すだけ = 「補正が要るモデルは受け入れない」という設計上の宣言。
	inline FRotator GearMeshRotFix(const FString& /*Key*/)
	{
		return FRotator::ZeroRotator;
	}

	// ================= v9.2（操作性ロールバック二段 + 没入アングル + 機体ライト） ==========
	// 没入カメラ（Ric 所見「俯瞰で没入感がない」→ 動画1 再解析の静的アングル。演出は既定 OFF）
	constexpr float CAM_V92ArmLenM     = 4.6f;   // 5.2 → 4.6（さらに近く）
	constexpr float CAM_V92HeightM     = 1.35f;  // 1.6 → 1.35（さらに低く）
	constexpr float CAM_V92Pitch       = -7.f;   // −8 → −7（見上げ気味の水平感）
	// ---- v10 タスク1: アングル最終化（Ric 実演動画 = 機体を画面下 1/6・視界 5/6・見下ろさない）
	// ScreenLift = カメラ相対ピッチ +10° ≈「スクリーンスペースで機体を下 15% へ」の等価実装
	//（UE 標準カメラにレンズシフトが無いため回転で代替。壁上端 ≈ 上 1/3・機体 ≈ 下 85% を実現）
	constexpr float CAM_V10ArmLenM     = 3.2f;   // 指示帯 3.2〜3.8（実演比で機体が小さく = 近づける）
	constexpr float CAM_V10HeightM     = 0.5f;   // 機体とほぼ同高（見下ろさない）
	constexpr float CAM_V10Pitch       = -1.f;   // 指示帯 −2〜0
	constexpr float CAM_V10ScreenLift  = 8.5f;   // カメラ相対ピッチ（deg）= 下 15% 相当（10 は沈みすぎ・実見調整）

	// ---- v38 §2 カメラ候補（docs/38 §2 = 上空が見えるアングル。xgear.CamPreset で切替・A/B 実写）----
	//   🔴 preset 0 = **v10 確定（Ric「100点」）を完全不変**で保持（既定）。1/2 が上方視界を広げる候補。
	//   各候補は基底ピッチ・高さ・アーム長・ScreenLift を組で持つ（走行の距離感を壊さない範囲で較正）。
	//   🔴 v200 §2（Ric v199 実走「アングルや TPS 視点の位置がおかしい」/ 目標 = concept/ref/hud_prismfall_ref.png）:
	//      3 = 理想画の構図（地平線 38% / 自機の幅 47% / 自機の中心 69%）を**入力なしの巡航**で読む候補 = 既定。
	//      0 = v10（Ric「100点」）を**完全不変**で保持 = 陰性対照であり戻す CFG（xgear.CamPreset 0）。
	//      ArmEvo = 段ごとのアーム増。v171 EVOFLAT で機体が段で育たなくなった後も 0.25 が残り、機体が段で**小さく**見えていた。
	//   🔴 v201 §0（Ric v200 判定「理想画の比ではなく、PRACTICE 3(V1)・4(V0) の部屋で見えているアングルにする」）:
	//      4 = 部屋 3/4 の**静止の見え**を走行中へ写す候補 = 既定。
	//      部屋 3/4 と F-2 は同じ候補 3 だった（プリセット差なし）。違いは状態 = 部屋では約 20 秒で壁に押し付けられて実速 0
	//      → 位置ラグ 0（距離 1.92m）。F-2 は W で走り続ける → 位置ラグ +1.2m と FOV 99〜100° で自機が 29% まで縮む。
	//      → 候補 4 は腕・高さ・ピッチを候補 3 のまま、**前後のラグを打ち消し**（LagComp 1）、**FOV を実質固定（87.2〜88.0°）** にする。
	//        基準 = 部屋 4 の実速 0 の収束（v200 の値・製品の経路: FOV 88.7 / 距離 1.92 → 幅 58.3 / 中心 y 81.5 / 地平線 37.2）。
	//        🔴 FOV の速度連動は 15° → 0.8°。87〜91° の版は、全速の W（9.8〜11.4 m/s）で幅 53.3%（基準 −5.0）= ±3% の外だった
	//        （入力なし 56.9 は内）。幅 ∝ 距離⁻¹ × tan(FOV/2)⁻¹ で、停止〜全速の全部を基準の ±3%（相対）に入れられる FOV は 87.1〜88.1° しか無い。
	//        = docs/18 §8d の保護仕様「アイドル時の機体寄り」（速度で FOV が開く）は候補 4 では働かない（[F]・docs/59 C-97）。ダッシュの +8° は残る。
	//      3 = v200 の候補（戻す CFG）/ 0 = v10（TITLE・INSPECT が固定で使う）。
	constexpr int32 CAM_PresetCount = 5;
	constexpr int32 CAM_PresetDefault = 4;
	constexpr float CAM_PresetPitch[CAM_PresetCount]  = { CAM_V10Pitch, 2.5f, 4.0f, -8.0f, -8.0f };
	constexpr float CAM_PresetHeightM[CAM_PresetCount] = { CAM_V10HeightM, 0.85f, 1.15f, -0.25f, -0.25f };
	constexpr float CAM_PresetArmM[CAM_PresetCount]   = { CAM_V10ArmLenM, 3.3f, 3.6f, 1.9f, 1.9f };
	constexpr float CAM_PresetLift[CAM_PresetCount]   = { CAM_V10ScreenLift, 6.5f, 5.0f, 0.f, 0.f };
	constexpr float CAM_PresetArmEvo[CAM_PresetCount] = { 0.25f, 0.25f, 0.25f, 0.f, 0.f };
	constexpr float CAM_PresetFovMin[CAM_PresetCount] = { 85.f, 85.f, 85.f, 85.f, 87.2f };    // 速度 0 の FOV
	constexpr float CAM_PresetFovMax[CAM_PresetCount] = { 100.f, 100.f, 100.f, 100.f, 88.0f }; // 最高速の FOV（+ ダッシュ CAM_FovDash）
	// 前後の位置ラグを打ち消す割合（0 = v10 どおり遅れる / 1 = カメラの前後距離が速度で変わらない）。上下・左右のラグは残す（段差と旋回のなめらかさ）
	constexpr float CAM_PresetLagComp[CAM_PresetCount] = { 0.f, 0.f, 0.f, 0.f, 1.f };
	constexpr float CAM_LagCompMaxM = 2.5f;   // 打ち消しの上限（テレポート直後の長い遅れは打ち消さない = 従来どおり滑って追い付く）
	// ══════ 🔴 v201 §0 追記（Ric 2026-11-05）: エイムに付随するピッチ ══════
	//   「現在のカメラと機体の位置は維持しつつ、エイムによってアングルが付随し、上空も確認可能になる」
	//   カメラは**その場で**上へ傾く（アームは回さない = カメラの位置も自機の位置も動かない）。入力 = 照準（カーソルの画面上の高さ）。
	//   カーソルが StartY より上へ入ると傾き始め、FullY で MaxDeg。下方向は繋がない（既定の構図より下げない）。ヨーも繋がない（v48 §2 のまま）。
	constexpr float CAM_AimPitchMaxDeg  = 35.f;   // 上方向の上限[度]（暫定 / 0 = 追従なし）
	constexpr float CAM_AimPitchStartY  = 0.30f;  // 追従が始まるカーソルの高さ（画面上端 = 0）。既定の地平線 38% より少し上 = 地上の的を狙う間は傾かない
	constexpr float CAM_AimPitchFullY   = 0.05f;  // ここで上限
	constexpr float CAM_AimPitchInRate  = 6.f;    // 上へ付随する速さ（FInterpTo の速度 = 時定数 約 0.17s）
	constexpr float CAM_AimPitchBackRate = 4.f;   // 戻る速さ（約 0.25s）
	constexpr float CAM_ViewPitchMaxDeg = 80.f;   // 視線ピッチの総和の上限（注視カメラ等と重なっても真上を越えない）

	// ══════ 🔴 v201 質感（UE 感の軽減 = docs/77 §2.4）— 版の表。真実源はここ 1 か所 ══════
	//   順序（Ric 指示）: ① ライト側（specular・反射・露出）→ ② カラーグレーディング → ③ マテリアルの roughness は最後。
	//   -1 = 触らない。起動中は xgear.Look* で上書きできる。戻す = xgear.LookV 0。
	namespace V201
	{
		// 🔴 v201 質感（UE 感の軽減 = docs/77 §2.4）。順序 = ① ライト側（specular・反射・露出）→ ② グレーディング → ③ 材質の roughness は最後。
		//   切り分け（REPORT_v201 §1）: F-2 の艶 = (a) 鏡面の金属（roughness 0.05〜0.11）に点光 = 点の照り返し / (b) 鏡面に映る SSR /
		//   (c) 足元の潰れたトーンカーブ（拡散が読めない）。specular を下げるだけだと金属は黒くなる（拡散を持たない）= 採らない。
		constexpr int32 LookVDefault = 1;           // 0 = 変更前（xgear.LookV 0 で戻る）
		// 光源の類ごとの SpecularScale: 前照灯 / Guardian の視線 / 機体光 / PE 光 / 道標 / 太陽 / その他（-1 = 触らない）
		//   🔴 下げない。×0.25 は同じ框で画面の非発光面の輝度 ×0.53・自機 ×0.73、集中度は 35% → 43% に上がった（黒くなるだけで艶は減らない）。
		constexpr float LightSpecK[7] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f };
		// 光源の類ごとの SoftSourceRadius（cm）の下限（-1 = 類ごとの値は置かない。下の LightSoftAttK が全部の局所光に効く）
		constexpr float LightSoftRadiusCm[7] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f };
		// 光源の類ごとの DiffuseScale（-1 = 触らない）
		constexpr float LightDiffK[7] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f };
		// 🔴 ① ライト側の本命: 局所光（点・スポット）の SoftSourceRadius = k × 届く半径（AttenuationRadius）。
		//   UE は sinα = soft/距離 を a2 に足す → 届く範囲のどこでも sinα ≥ k = 光の側の粗さの床 ≒ (k²/3)^(1/4) = 0.76√k（k 0.25 → 0.38）。
		//   点の照り返しが面の光沢になる。拡散の当たり方（光の輪・コーン）は変わらない = 光の言語は動かない。
		//   実測（同じ框・1 本だけ動かす）: 自機の照り返しの集中度 35% → 14%・非発光面の輝度 ×1.7（黒くならない）。0.15 / 0.25 / 0.40 は同じ帯（15 / 14 / 16%）。
		constexpr float LightSoftAttK = 0.25f;
		constexpr float SunSoftAngleDeg = 14.5f;    // 太陽の LightSourceSoftAngle（度）= asin(0.25)。局所光と同じ床
		// 🔴 ① 反射: 鏡面（roughness ≒ 0 の構造物・床）に映る発光の「液体の照り返し」は SSR（切ると消える）。100 → 30。
		constexpr float SSRIntensity = 30.f;        // ScreenSpaceReflectionIntensity（0〜100）
		constexpr float ExposureBiasDelta = -999.f; // 手動露出の世界の露出補正に足す段数（-999 = 触らない）。露出は動かさない
		// 🔴 ② トーンカーブ: UE 既定の足元（Toe 0.55）は暗部を潰す = 拡散で照らされた面が読めず、照り返しだけが残る。0.45。
		//   実測（同じ框）: 非発光面の輝度 ×1.6・発光の白飛びは減る（29% → 27%）。0.30 は ×2.6 で暗さの設計を壊す = 採らない。
		//   ToneCurveAmount 0.7 は発光の白飛び 29% → 50% = 採らない。
		constexpr float ToneCurveAmount = -1.f;     // フィルミックのトーンカーブの効き（1 = UE 既定）
		constexpr float ExpandGamut = -1.f;
		constexpr float FilmSlope = -1.f;
		constexpr float FilmToe = 0.45f;
		constexpr float FilmShoulder = -1.f;
		constexpr float Saturation = -1.f;
		constexpr float Contrast = -1.f;
		constexpr float Gamma = -1.f;               // ColorGamma 一様（-1 = 触らない）
		constexpr float BloomIntensity = -1.f;
		// 🔴 機体本体の発光の基準（×12・C-74）に掛ける倍率。0.33 = ×4。
		//   実測（試合の框・自機）: 段 1 の発光面の白飛び 76% → 30%・平均輝度 207 → 159 / 段 3 は 14% → 5%・214 → 204（面積は段 1 の 10.7 倍）
		//   = 段 3 が段 1 より明るく読める余地（×12 では 207 対 214 で差が出ない）。
		constexpr float GearEmissiveBaseMul = 0.33f;
		// 🔴 ③ 材質の roughness の床（Ric 2026-11-05「A22 の下見どおり入れてよい」）。roughness' = 床 + (1 − 床) × roughness。
		//   仕組み = Material Parameter Collection `MPC_XGearLook.RoughnessFloor`。content（16_build_look_roughness.py）が資産のマスター材の
		//   Roughness に Lerp(床, 1, 元の値) を挟む。MPC の既定は 0 = 変更前と同じ画。実行時に XGearLook が書く（戻す = xgear.LookRoughFloor 0 / xgear.LookV 0）。
		//   🔴 r.Roughness.Min（下見に使った計器）は編集シェーダ（USE_EDITOR_SHADERS）だけ = 焼いたビルドには無い → 製品の仕組みにしない。
		//   🔴 掛かるのは資産（機体・PE・ガーディアン・ルナ・拾得物）のマスター材だけ。走路・構造物の材（M_F2_*）には掛けていない（下見は全部に掛かっていた = docs/59 C-94）。
		constexpr float RoughnessFloor = 0.35f;
		inline const TCHAR* RoughnessMPCPath = TEXT("/Game/XGear/Materials/MPC_XGearLook.MPC_XGearLook");
		inline const TCHAR* RoughnessMPCParam = TEXT("RoughnessFloor");
	}

	// ---- v10 タスク2: 前照灯（光量で進行方向を示す。HUD 矢印は使わない = Ric 指示）
	constexpr float HL_RangeM      = 100.f;  // v10.1: 80 → 100（Ric「光量まだ上げて」= +50% 起点）
	// v11.2「海底の潜水艦」: コーン境界を締める（inner を outer に寄せると縁が立つ）
	constexpr float HL_InnerDeg    = 11.f;   // v11.2: 14 → 11
	constexpr float HL_OuterDeg    = 21.f;   // v11.2: 28 → 21（狭く・強く・境界を明確に）
	constexpr float HL_VolScatter  = 3.2f;   // 光条の強さ（ボリュメトリックフォグへの散乱寄与）
	constexpr float HL_VolScatterBot = 0.9f; // 敵機/PE の光条は控えめ（自機の光を主役にする）
	// 🔴 v11.2 実測で決定（Ric「海底の潜水艦のような存在感」）:
	//    38000 → 150000 では路面の光溜まりが計測に出ず（平均 6.05 → 5.61）、
	//    **600000 で地面中央 6.05 → 35.61（×5.9）/ 境界コントラスト 1.06x → 6.9x**。
	//    物理値の主張ではなく**この暗い世界（走路アルベド 0.055・手動露出 EV1.0）での較正値**。
	constexpr float HL_Lm          = 600000.f;  // v10.2 の注記: 走路アルベドが 5.5 倍になり実効照度は
	                                           // 大幅増 → 近距離の白飛びを避けて戻す（到達 100m は維持）
	constexpr float HL_BotMul      = 0.35f;    // 敵機 = 弱灯（相手の進行方向が読める = 偏差の材料）
	constexpr float HL_MobMul      = 0.20f;    // PE = さらに弱く
	constexpr float HL_MobRangeM   = 30.f;
	constexpr float HL_PitchDeg    = -3.f;     // わずかに路面へ（走路が照る = 「光で走る」）
	constexpr float HL_ZM          = 0.40f;    // 取付高
	// 🔴 v42.2 BallFix（球体是正 A+B / Ric 承認 2026-08-27）: 前照灯ブルーム = クリーム球体の是正。
	//   0=OFF（v42.1 完全復帰・`xgear.BallFix 0` で即戻し）/ 1=弱 / 2=中(既定) / 3=強。
	//   A: 前照灯強度を数万 lm 帯へ下げ、**コーンを絞って路面中央の照度を保つ**（明るさ≠眩しさの分離）+
	//      光条(VolumetricScattering)を下げる（フォグの光の球を抑える。路面の面照度には効かない）。
	//   B: r.BloomIntensity を下げる（執行閃光/金PE/王 など他の強光源のブルームも同時に抑える = 根と表）。
	//   ※ HL_Lm 等の旧値は不変（保存）。段階は倍率で表現し、0 で 1.0 = 完全復帰（画素一致を保証）。
	constexpr int32 BALLFIX_Default    = 2;
	// 🔴 v47 §2（不具合53 の真因と復旧）: 段階2 旧値 0.14（8.4万lm・コーン 7.8°）は路面寄与 +1.1% =
	//   **知覚的に消灯**だった（ON/OFF 実測）。「絞って軸照度維持」はプール面積を 1/7 にして体感を壊す。
	//   復旧 = 量を 0.55（33万lm・コーン ≈15.7°・実測 +8%帯）へ。クリーム球は Bloom 0.40 と球体禁止法ゲートが抑える。
	constexpr float BALLFIX_HlMul[4]   = {1.00f, 0.70f, 0.55f, 0.25f};  // A: HL 強度倍率（60万→42万/33万/15万）
	constexpr float BALLFIX_VolMul[4]  = {1.00f, 0.55f, 0.30f, 0.18f};  // A: 光条(Vol)倍率（vol_fog=False 下では実質不使用）
	constexpr float BALLFIX_Bloom[4]   = {-1.f,  0.55f, 0.40f, 0.28f};  // B: r.BloomIntensity（-1=既定復帰）
	constexpr float VIS_LockBoostMul = 1.8f;   // タスク3: ロックオンの製品表現 = 対象ライト増光
	constexpr float VIS_LightCullM   = 250.f;  // タスク6: 動的ライトの距離カリング（自機は除外）

	// ---- v10 タスク4: Guardian 捕食機動（docs/24。凍結値 ChaseMps/windup/隙 は不変） -------
	constexpr float GRD_GazeSec        = 1.5f;   // 凝視テレグラフ（設計ディレクター指定）
	constexpr float GRD_SelectSec      = 0.5f;   // ターゲット再選定間隔
	constexpr float GRD_SwitchHyst     = 0.8f;   // 現対象の 80% 未満の速度なら切替（20% 遅い）
	// v34 §5 不具合38: 捕食選定（最遅）の候補から**スポーン後この秒数未満**を除外。
	// 開始直後は全機が静止 =「最遅」選定が事実上のランダム処刑になり、開始 6 秒でデスボックスが
	// 置かれていた（Ric ログ実測: t6/t25/t42/t48 に Warden_0 が 4 連続処刑。リスポーン直後の
	// 再選定も同根）。開始時もリスポーン直後も同じ式で守る。失速→執行の本経路（VULNERABLE）は不変
	constexpr float GRD_PreyMinAgeSec  = 15.f;
	constexpr float GRD_ProwlMul       = 0.7f;   // 徘徊の悠然（歩速 −30% = 緩急の「緩」）
	constexpr float GRD_MoveCdSec      = 4.0f;   // 特殊機動の間合い（緩急の対比）
	constexpr float GRD_LeapMinM       = 18.f;
	constexpr float GRD_LeapMaxM       = 45.f;
	constexpr float GRD_LeapCrouchSec  = 0.9f;   // 溜め屈み = 予告
	constexpr float GRD_LeapAirSec     = 1.1f;   // 放物線滞空
	constexpr float GRD_LeapImpactR    = 9.f;    // 着地衝撃（重撃扱い）
	constexpr float GRD_ChargeMinM     = 40.f;   // 遠距離の答え
	constexpr float GRD_ChargeMaxM     = 60.f;
	constexpr float GRD_ChargeBraceSec = 0.8f;   // 溜め（後傾）= 予告
	constexpr float GRD_ChargeMps      = 22.f;
	constexpr float GRD_ChargeWidthM   = 4.f;
	constexpr float GRD_ChargeLenM     = 55.f;
	constexpr float GRD_SweepBehindSec = 0.6f;   // 背後 120° 外に居続けた時間
	constexpr float GRD_SweepTurnSec   = 0.5f;   // 急旋回 = 予告
	constexpr float GRD_SweepFanDeg    = 120.f;
	constexpr float GRD_SweepRangeM    = 11.f;
	constexpr float GRD_SweepRecoverSec = 2.0f;
	// ================= v12 進行・経済層（正典 = docs/26 §7a の裁定 / docs/27）==============
	// 🔴 すべて CFG（Ric 裁定 Q2「全て CFG」）。凍結定数には触っていない。
	// --- セッション構造（P-1 / Q1・Q2: S-1 の 8 分版）---
	// 🔴 v31 前倒し（Ric 所見 2026-08-21「展開を早くしてほしい。ユーザーは自由時間があると
	//    退屈な PE 狩りを行うのみ」= docs/26 §10）: **総枠 8 分は不変（Q2）**。
	//    フェーズ再定義 = 収集 0〜2 分 / 圧縮 2〜5 分 / 収束 5〜8 分（中身の密度を倍にする）。
	//    フェーズは「圧の種類が変わる」区切りであって「圧が始まる」区切りではない（開幕から壺の中）。
	//    旧時間割は XGearTuning::V30 に保存（`xgear.V31 0` = v30 挙動 → 無圧時間率 A/B の対照群）。
	constexpr float SES_TotalSec      = 480.f;   // 8 分（不変 = docs/26 Q2）
	constexpr float SES_GatherEndSec  = 120.f;   // v31: 収集期 0:00〜2:00（旧 240）
	constexpr float SES_CompressEndSec = 300.f;  // v31: 圧縮期 2:00〜5:00 / 以降 収束期（旧 360）
	constexpr float SES_Chord1Sec     = 120.f;   // v31: 弦1（南北）封鎖 = 2:00 = 圧縮期の開始（旧 240）
	constexpr float SES_Chord2Sec     = 210.f;   // v31: 弦2（東西）封鎖 = 3:30（旧 300）
	constexpr float SES_CloseWarnSec  = 30.f;    // 封鎖予告（発光警告）の先行秒（弦1）
	// 🔴 v31 フェーズ衝突の点検（v14/v18/v21 と同種）: 弦2 の予告 210−30=180s は**視線開始 180s と
	//    同秒**に立ち上がる。「事象を 1 つずつ立てる」原則から弦2 のみ予告を 24s に短縮（予告 186s）。
	//    弦の横断所要 ≈2.3s（25m ÷ 10.8m/s）に対し 24s は十分 = 理不尽は作らない。
	constexpr float SES_CloseWarn2Sec = 24.f;    // v31 新設: 弦2 専用の予告先行秒
	constexpr float SES_ConvergeFrom  = 246.f;   // v31: 管轄拡大の開始（旧 360）。タスク指定は「240s〜」帯
	                                             //   — 取り込み 240s と同秒の立ち上がりを避け +6s（衝突点検）
	constexpr float SES_ConvergeTo    = 480.f;   // 拡大の完了 = 8:00（勾配は緩く・開始は早く）
	constexpr float JUR_ConvergeMul   = 2.8f;    // 管轄半径の最終倍率（中立地帯の消滅）
	// --- 弦の幾何（10_build_f2 の CHORD_W 25m / LOOP_A 120m と対応）---
	constexpr float CHORD_HalfWM      = 12.5f;   // 弦の半幅
	constexpr float CHORD_GateAtM     = 96.f;    // 封鎖壁の位置（中心からの距離）
	constexpr float CHORD_WallHM      = 7.0f;    // 壁の高さ
	constexpr float CHORD_PushToM     = 124.f;   // 押し出し先の半径（外周ループ側）
	constexpr float CHORD_PushMps     = 14.f;    // 押し出しの初速
	// --- スコア（P-2 / Q3・Q6）---
	constexpr float SCORE_JurMul      = 1.5f;    // 管轄内で得た分（危険の対価）
	constexpr float SCORE_ConvergeMul = 2.0f;    // 収束期の全獲得（Q6: これのみ先行）
	constexpr float SCORE_MobPerDrop  = 12.f;    // PE 撃破 = drop 数（= tier）に比例
	constexpr float SCORE_TowerTopM   = 60.f;    // この高度以上での獲得を「塔頂上」扱い
	constexpr float SCORE_TowerMul    = 2.0f;    // 塔頂上の獲得倍率（35 秒の登坂コミットの対価）
	constexpr float SCORE_LapBonus    = 25.f;    // ラップボーナス（副次 = docs/26 §3c）
	constexpr float SCORE_OrbBonus    = 20.f;    // オーブはスコアも少し持つ（役割は進化）
	// --- ENERGY_ORB（E-3・案X = 進化の唯一の経路）---
	// 🔴 v25 コンセプト確定（Ric）: 「光る球体で機体を強化し、効率よく PE を倒してスコアを競う」
	//    → **オーブ = 強さのみ / PE = スコア源**。因果は 強化 → 狩りの効率化 → スコア。
	//    オーブは**目的ではなく手段**。
	// 🔴 経済の再設計「ミイラ取りがミイラになる」: フィールドへの定期湧きを**廃止**し、
	//    **執行が起きた地点にドロップ**する。執行の現場には Guardian が居る = 拾いに行くと自分も死ぬ。
	// v29 改訂4（Ric「デスボックスが多く飽和」）: 現行の 40〜50% へ。
	// N = ORB_DropBase + floor(ORB_DropPerEvoF × (evo−1)) → evo1=1 / evo2=1 / evo3=2（旧 2/3/4 の 50%）
	constexpr int32 ORB_DropBase      = 1;      // 執行 1 件あたりの基本ドロップ数（v29: 2→1）
	constexpr float ORB_DropPerEvoF   = 0.5f;   // v29: evo 比例は維持しつつ係数半減
	constexpr int32 ORB_DropPerEvo    = 1;      // evo 段階ごとの上乗せ（大物ほど大きな餌 = 蟲毒）
	constexpr float ORB_DropLifeSec   = 35.f;   // v29 改訂4: 45→35（散らかり防止。🔴 フィールド対角 ≈30s を下回らない = 「着いた頃には無い」の理不尽を作らない）
	constexpr float ORB_DropSpreadM   = 3.5f;   // 散らばり
	constexpr int32 ORB_SeedCount     = 0;      // 🔴 v33 §4: SEED 全廃（Ric「デスボックスが開始時から
	                                            //  存在する」→ 発生源 = 執行ドロップのみ + オーブ雨事件）。
	                                            //  起動カウント 0 は検収ゲート。供給が枯れたら戻す（旧 3）
	constexpr int32 ORB_ToEvo2        = 3;       // evo1 → 2 に必要な個数（N）
	constexpr int32 ORB_ToEvo3        = 5;       // evo2 → 3 に必要な個数（M）
	constexpr float ORB_RespawnSec    = 30.f;    // 取得後の再出現
	constexpr float ORB_PillarSec     = 5.f;     // 出現時の光の柱（全体告知）
	constexpr float ORB_PillarHM      = 90.f;    // 光の柱の高さ
	constexpr float ORB_PillarNearM   = 22.f;    // これより近い観測者には柱を出さない（視界を塞がない）
	constexpr float ORB_RadiusM       = 2.4f;    // 取得判定（v38: 吸着半径 = 近づくだけで回収）
	constexpr float ORB_JurInsetM     = 22.f;    // 管轄中心からのオフセット（巣に重ねない）
	// --- v38 §3 残骸粒（巨大光球の完全撤廃 = docs/38 §3）: 現行オーブを小型化 + 吸着取得 ---
	//   執行時に **evo 比例の小さな粒**（残骸）が散る。取得は近づくだけ（吸着 → 自機へ吸い寄せ）。
	//   スティール（v32）は粒では廃止（掃除機の競争へ移行）。総価値 = 旧オーブ数 = 経済の連続性。
	constexpr float DEBRIS_RadiusM    = 0.18f;   // 🔴 粒の見た目（旧 2.4m 球 → 0.18m = >13× 縮小）
	// 🔴 v121 §2（ディレクター裁定 = 案 A）: 吸着半径 **4.0m → 12.0m**。
	//   根拠（Ric 裁定の言葉をそのまま実装の根拠にする）:
	//     bot の 90m 索敵は**自動化の手段**であり、人間の等価物は**目とハンドル**。
	//     人間に索敵は要らない。要るのは「**見えている粒に向かえば拾える**」こと。
	//     10m/s で 4m 半径は **0.8 秒の窓**を精密に通す必要がある
	//     = 操縦の難易度であって、**設計された難しさではない**。
	//   12m なら同じ速度で **2.4 秒の窓**になる。
	//   🔴 山の散布は ORB_DropSpreadM = 3.5m のままなので、
	//     「着いたら山ごと掃除」という設計意図は**不変**（半径は到達の猶予であって価値ではない）。
	//   🔴 **価値・必要 pt には触れていない**（案 B は裁定どおり保留）。
	constexpr float DEBRIS_PickupBaseRM = 4.0f;   // v120 まで（A/B の対照用）
	constexpr float DEBRIS_PickupRM   = 12.0f;   // 吸着半径（到達の猶予 / 山の散布 3.5m は不変）
	constexpr float DEBRIS_CollectRM  = 0.7f;    // 回収距離（吸い寄せてここまで来たら取得）
	constexpr float DEBRIS_HomeMps    = 16.0f;   // 吸い寄せ速度（吸着感。速すぎると読めない）
	constexpr float DEBRIS_GlowK      = 0.8f;    // 🔴 v39 §0c: 2.2→0.8（球+強発光が「巨大光球」に
	                                             // 見えた不具合42。破片形状 + 低発光で「小さい粒」に是正）
	constexpr int32 DEBRIS_CountEvo1  = 6;       // evo1 の粒数（docs/38 §3 = 6/10/16）
	constexpr int32 DEBRIS_CountEvo2  = 10;
	constexpr int32 DEBRIS_CountEvo3  = 16;
	inline int32 DebrisCountForEvo(int32 Evo)
	{
		return (Evo <= 1) ? DEBRIS_CountEvo1 : (Evo == 2 ? DEBRIS_CountEvo2 : DEBRIS_CountEvo3);
	}
	// --- PARASITE（E-1 / docs/27 §E-1 = 呪いの経済）---
	//   🔴 死の経路は執行のみ = 不変。寄生は**失速へ押す圧**であり、殺す装置ではない。
	constexpr float PARA_PickupRM   = 2.6f;    // 拾得判定（轢く）
	constexpr float PARA_DriftRM    = 6.0f;    // 湧き点まわりの徘徊半径
	constexpr float PARA_DriftSpeed = 0.55f;   // 徘徊の角速度
	constexpr float PARA_RespawnSec = 45.f;    // 拾われてからの再出現
	constexpr float PARA_DurSec     = 25.f;    // 憑いている時間（20〜30s の中央）
	constexpr float PARA_SpeedMul   = 0.85f;   // 速度 −15%
	constexpr float PARA_EmissiveMul = 2.2f;   // **発光増加**（呪われた者ほど目立つ = 蟲毒の核）
	constexpr float PARA_HateMul    = 1.30f;   // Guardian ヘイト +30%（弱った獲物の匂い）
	constexpr float PARA_ExpireDmg  = 25.f;    // 消滅時の小ダメージ（HP 下限 1 は割らない）
	constexpr float PARA_SwapCdSec  = 0.8f;    // 移転直後の再移転を禁じる（押し付け合いの無限ループ防止）
	constexpr int32 PARA_FieldCount = 4;       // フィールドに湧かせる数

	// --- A-1 消灯走行（STEALTH / docs/27 §A-1 = 光の経済に「意思」を入れる）---
	//   🔴 これは隠れる技ではなく **取引**: 見られない代わりに**自分も見えない**（前照灯も落ちる）。
	//   だから常用できない。使いどころを選ぶ = 狡猾さ（蟲毒 原則1）。
	constexpr float STL_DurSec       = 4.0f;   // 持続（3〜5s の中央）
	constexpr float STL_CdSec        = 18.f;   // CD（15〜20s の中央）= 1 試合で ~20 回が上限
	constexpr float STL_SpeedMul     = 0.80f;  // 速度 −20%（暗いのに速いは成立させない）
	constexpr float STL_FlareSec     = 0.50f;  // 解除時に一瞬強く光る秒数（乱用の代償）
	constexpr float STL_FlareMul     = 4.0f;   // その倍率（周囲に「そこに居た」を教える）
	constexpr float STL_RearSenseMul = 0.55f;  // 【提案 V14-1】消灯中の Guardian 背後知覚 18m → 9.9m
	constexpr float STL_MinRpmn      = 0.15f;  // これ未満では発動不可（消灯は余力の技）

	// --- D-2 下剋上ボーナス（docs/27 §D-2 = 順位の固定化を壊す）---
	constexpr float SCORE_StallBase  = 30.f;   // Clash で相手を失速させた側の素点（執行アシストの位置づけ）
	constexpr float SCORE_UpsetMul   = 3.0f;   // 相手が自分より上位だった場合の倍率（仕様 = 通常の 3 倍）
	constexpr float SCORE_UpsetWinSec = 4.0f;  // Clash → VULNERABLE の帰属窓（これを超えたら自滅扱い）

	// --- C-1 停電（docs/27 §C-1 = 光の経済の純化）---
	// 🔴 v31: 停電1 =「消灯1」として **60s** に前倒し（開幕 1 分で世界が暗転し、扉が現れる）。
	//    フェーズ遷移との同期は廃止（旧「封鎖壁を先に見せる +3s」は弦と同期しなくなったため不要。
	//    BLK_DelaySec は v30 挙動の実効値の中に畳んで保存）。
	//    停電2 以降は**事件スケジューラ（EVT_）**が管理する（回数 = 消灯1 + 袋 2 = 計 3。上限 4）。
	constexpr float BLK_DurSec       = 10.f;   // 暗転の持続
	constexpr float BLK_RecoverSec   = 2.5f;   // 復帰の点滅にかける秒
	constexpr float BLK_At1Sec       = 60.f;   // v31: 消灯1 の実効時刻（扉の出現と同時 = v25 の発見の順序）
	constexpr int32 BLK_MaxCount     = 4;      // v31: 総回数の上限（消灯1 + スケジューラ発火）

	// --- MINE_BURST（E-2）---
	constexpr float MINE_BlastRM      = 13.f;    // 爆風半径
	constexpr float MINE_Damage       = 34.f;    // ダメージ小（キル装置ではない）
	constexpr float MINE_KnockMps     = 19.f;    // ノックバック大（態勢を崩す）
	constexpr float MINE_RpmShock     = 0.24f;   // RPMn ショック（失速圧）
	constexpr float MINE_SelfMul      = 0.55f;   // 起爆者自身が受ける比率（自爆リスク）
	constexpr float MINE_RespawnSec   = 60.f;    // 長め = 機雷原の地形記憶が成立する
	constexpr float MINE_RadiusM      = 1.8f;    // 接触判定
	constexpr float MINE_ArmSec       = 1.2f;    // 再出現直後の非活性（湧き潰し防止）

	// ---- v11.2 背後知覚（docs/24 §8 / Ric 指示「背後で機体を感知したときに振り返る」） ----
	// 前方は即 aggro / 背後は **振り返りを挟む**（= 気づかれるまでの窓 = 背面を取る狡猾さへの報酬）。
	// 🔴 いずれも凍結値ではない新設 CFG（【暫定裁定 V11.2-1】= Ric が数値で追い込める）
	constexpr float GRD_RearHalfDeg = 60.f;   // 方位差がこれ超 = 背後扇（60° → 背後 120°）
	constexpr float GRD_RearSenseM  = 18.f;   // 背後で気づく距離。これより遠い背後は**死角**
	constexpr float GRD_TurnSec     = 2.0f;   // 振り返りの尺 = 背面攻撃の窓（turn 3.10s を fit で圧縮）
	// ================= v18 王（THE KING）第1段 — 触手・視線（正典 docs/30） =================
	// 🔴 すべて新規 CFG。**既存の凍結値には一切触れていない**（docs/30 §5）。
	// 設計の核: 触手は「新しい脅威」ではなく **管轄拡大（×2.8）の可視的な身体**。
	//   収束期に不可視のパラメータが縮むだけだった圧に、**身体を与える**。
	// 🔴 v31 前倒し: 柱 150s（旧 306 = 弦2 の 6s 後）/ 視線 180s（旧 312）。
	//    新時系列では柱が弦2（210s）より先に立つ = 依存なし（柱は通路保証 KING_LaneMinM を自前で持つ）。
	//    衝突点検: 150（柱）↔ 180（視線）↔ 186（弦2 予告）↔ 210（弦2 封鎖）は各 ≥24s/6s 離れる。
	constexpr float KING_TendrilStartSec = 150.f; // v31: 第1波（旧 306）。密度は段階制 = Density0→Mid→1
	constexpr float KING_GazeStartSec    = 180.f; // v31: 視線開始（旧 312）
	// 🔴 v23 設計変更（Ric 実走「触手はただの柱で圧がなかった」）: **触手 → 「王の柱」**。
	//    動かないものを触手と呼ばない。柱は**存在・配置・数**で圧をかける（docs/30 §18）。
	//    予告は §2b.2 の要件なので短縮の根拠を計算で置く:
	//      機体 v_max ≈ 10.8m/s（7.5 × dash 1.35）/ 反応 0.25s / 横 4m の回避 ≈ 0.8s → **最短 1.05s**。
	//      さらに **12m 以内には生えない**ので、到達までに最低 12/10.8 = **1.11s** の余裕が別途ある。
	//      → 予告 **1.2s**（Guardian の windup 1.2s = 本作で確立した回避窓と同値）。実効 2.3s。
	constexpr float KING_RootSec      = 0.7f;   // 予告① 根の光（旧 1.0）
	constexpr float KING_SwellSec     = 0.5f;   // 予告② 隆起（旧 0.6）→ 合計 **1.2s**
	constexpr float KING_GrowSec      = 0.4f;   // 伸長
	constexpr float KING_StandSec     = 12.0f;  // 直立（旧 6.0）= **同時に立つ本数を倍以上に**
	constexpr float KING_RetractSec   = 0.8f;   // 退去
	// 🔴 v24 受領アセットに合わせた**視覚定数のみ**の是正（圧の数値ではない）:
	//    実測の縦横比は 2.360（発注 2.812）。**判定半径 3.2m は圧の数値なので動かさず**、
	//    直径 6.4m に等倍で合わせた結果、全高は **15.1m** になる。
	//    B案（全高 18m 固定）だと見た目の半径が 3.81m になり**判定 3.2m より太くなる** =
	//    「見えているのに死なない」= 本作が禁じてきた見た目と判定の不一致。よって A 案。
	constexpr float KING_TendrilHM    = 15.1f;  // 全高（受領アセットの実測比から確定）
	constexpr float KING_PillarRootLm = 3000.f; // 根元の発光（王の顕現であることの表示）
	constexpr float KING_PillarYawVar = 360.f;  // 変種 1 種を回転で散らす（決定論的）
	constexpr float KING_PillarScaleVar = 0.10f;// スケールの散らし ±10%（決定論的）
	constexpr float KING_TendrilRM    = 3.2f;   // 太さ（旧 2.2）= 柱として避けるに足る存在感
	constexpr float KING_LethalFrac   = 0.5f;   // 伸長のこの割合を超えたら致死（見た目と一致）
	constexpr float KING_NoSpawnM     = 12.f;   // 🔴 機体からこの距離以内には生えない（K-0.2）
	constexpr float KING_LaneMinM     = 8.f;    // 🔴 通路保証（閉じ込め即死の禁止）
	constexpr float KING_LaneHalfM    = 20.f;   // 本線の半幅
	// 🔴 v31 段階制（Ric 指示「密度は段階制: 序盤薄く→終盤濃く」）: 開始が 150s へ早まった分、
	//    単一 lerp では中盤が濃くなりすぎる。150→300s（収束期の開始）は薄く、300→480s で従来の
	//    最終密度へ駆け上がる 2 段折れ線にする。
	constexpr float KING_Density0     = 0.02f;  // v31: 150s の密度（序盤薄く。旧 0.03@306s）
	constexpr float KING_DensityMid   = 0.05f;  // v31 新設: 収束期開始（300s）の密度
	constexpr float KING_Density1     = 0.14f;  // 480s の密度 = **増え続ける実感**（不変）
	constexpr float KING_SpawnTryHz   = 3.0f;   // 生成試行の頻度（旧 2.0）= 目標本数へ届かせる
	constexpr float KING_GazeRM       = 30.f;   // 視線の円半径
	constexpr float KING_GazeFollowMps = 18.f;  // 追尾速度（機体 v_max より遅い = 振り切れる）
	constexpr float KING_GazeSwitchSec = 1.5f;  // 標的乗り換えのヒステリシス（誰が狙われたか分かる）
	constexpr float KING_GazeBias     = 0.35f;  // 視線の下に触手が濃くなる割合
	// 🔴 v18 実測の結論: 点在では盤面が変わらない（密度 ×4 でも可通行 99.9%）。
	//    「壺が閉じる」は面積ではなく**走行線が脅かされるか**。一定確率で本線を横断する壁にする。
	constexpr float KING_WallChance   = 0.70f;  // 壁として生える確率（旧 0.55）= 走行線を脅かす頻度
	constexpr float KING_StandSecWall = 9.0f;   // 壁は少し長く立つ（読んで抜ける時間を作る）
	constexpr int32 KING_MaxTendrils  = 96;     // 上限（壁で本数が増えるため引き上げ）
	// ---- v20 天の扉（docs/30 §4.1 / 裁定 K-8 = **案B「割れて消える」確定**）----
	// 🔴 フェーズ衝突の点検結果（v14/v18 と同種）: 240s 弦1 → 243s 停電 → 253s 復帰 の塊を避け、
	//    扉は **237s に現れて**（停電がその影になる = docs/30 の物語を保つ）、
	//    **停電が明けた 255s に割れる**。事象を 1 つずつ見せる。
	// 🔴 v25（Ric 所見「扉の出現が確認できなかった。1 回目の消灯とともに出現させて」）:
	//    237 → **243（停電1 と同時）**。v20 は「停電が扉の影」という物語だったが、
	//    Ric の指示は逆で **「暗くなった、と思ったら空に何かがある」** という発見の順序。
	//    暗転中なら扉の発光が際立つ = 合図として強い。前回気づかれなかったのは明るい時間帯に出たため。
	// 🔴 v31: 消灯1 = 60s と同時に出現（v25「暗くなった、と思ったら空に何かがある」の発見の順序は不変）。
	//    シームは出現 +12s（旧 243→255 と同じ相対構造 = 停電復帰の点滅の最中に光り出す）。
	constexpr float KING_GateAppearSec = 60.f;   // v31: = BLK_At1Sec（消灯1 と同時。旧 243）
	constexpr float KING_GateSeamSec   = 72.f;   // v31: 中央の縦シームが光り出す = 開く予告（旧 255）
	constexpr float KING_GateSeamDur   = 1.5f;   // 予告の尺（扉は無害なので §2b.2 の要件外。可読性のため）
	constexpr float KING_GateBreakDur  = 1.2f;   // 破砕の尺
	// ---- v25 王の目（docs/30 §4.2 / 扉が割れた奥に現れる）----
	//    ⚠ 受領は **1 メッシュ（瞳の分離なし）** → 瞳を動かす代わりに**眼球ごと回して注視**する。
	//       球体なので回転で視線を表現でき、発注仕様の意図（1 位を見る）は満たせる。
	// 🔴 v25 実見: **発注寸法 45m では「眼」に見えなかった**（のっぺりした薄桃の球）。
	//    真因は材でも向きでもなく **角径**。45m @ 325m = 視角 7.9° ≒ 画面幅の 9%（約 35px）。
	//    受領テクスチャは**石肌に眼が多数散る**意匠で、眼 1 つは球面の 1/6 → 約 10px。
	//    10px では mip で平均化されて消える = **見えないのは実装ではなく寸法の問題**。
	//    → 120m（= 扉と同じ全高）へ。視角 20.9°・眼 1 つ約 30px で読める。
	//    ⚠ docs/30 §6 の発注寸法 45m からの変更。Ric 確認事項（定数 1 つで戻せる）。
	// 🔴 寸法の決め方を「絶対値」から**「見かけの大きさ」**へ変えた（v25 実見）。
	//    規則: **目は、割れた扉と同じ角高で現れる**（＝扉は蓋で、その奥に同じ大きさの眼がいた）。
	//    扉 140m@620m の角高 10.5° に合わせる → 目の距離 775m で span = 2·775·tan(5.25°) ≒ 150m。
	//    ⚠ 発注（docs/30 §6 / docs/17 K-02）は 45m。定数 1 つで戻せる。Ric 確認事項。
	constexpr float KING_EyeSpanM      = 330.f;    // v27 K-11: 150→330（扉 ×2.26 に比例拡大 = docs/30 §22.3）  // 差し渡し（発注 45m / 扉と同じ角高になる値）
	constexpr float KING_EyeOpenDur    = 2.0f;   // 開眼（スケールで開く）
	constexpr float KING_EyeTurnDeg    = 45.f;   // 注視の旋回レート（°/s。ゆっくり見る = 畏怖）
	constexpr float KING_EyeGlowLm     = 2.2e6f; // 瞳の発光（空の高所なので強め）
	constexpr float KING_GateHeightM2  = 271.f;    // v27 K-11: 120→271（角高 22° ≈ 画面高の 40%。K-12 = 距離 620m 据置）  // 実配置の全高（docs/30 §4.1c）
	// 🔴 v25 実見の是正（**Ric の「扉が確認できなかった」の真因**）:
	//    カメラは **pitch −1° 固定**（`SpringArm->bInheritPitch = false`）で、**プレイヤーは見上げられない**。
	//    旧配置 180m@260m は仰角 **24.8〜42.7°** = **画角の完全に外**だった。
	//    → 時刻を変えても（237→243）見えるようにはならない。**位置の問題**であって時刻の問題ではなかった。
	//    新配置 140m@620m: 仰角 **7.4〜17.9°** = 画角内。角高 10.5°（画面高の約 1/4）。
	//    下端 80m は塔頂上 60m（`SCORE_TowerTopM`）より上 = **地上の構造物に埋もれない**。
	constexpr float KING_GateSkyZM     = 222.5f;   // v27 K-11: 中心 z = 87 + 271/2（下端 87m = 塔 83m の直上 = 物差し）  // 天の高さ（旧 180 = 画角外だった）
	constexpr float KING_GateDistM     = 620.f;  // 水平距離（旧 260。遠くへ引いて仰角を下げる）
	// 🔴 v25 実見で判明: 扉も目も**太陽光頼り**だった。停電は太陽を 0 にするので、
	//    「暗転と同時に出す」ようにした途端**扉が完全に見えなくなった**（実測 = 撮影で確認）。
	//    → 天空の演出には**自前の光**を持たせる（docs/29「光=位置」。停電の対象外 = XG_ENVLIGHT を付けない）。
	constexpr float KING_GateLightLm   = 5.0e6f; // 扉の面を手前から照らす灯（3 基）
	constexpr float KING_GateLightOffM = 55.f;   // 面から手前（−X 側）へ離す距離
	// 🔴 盤面に漏らさない保証は**到達半径ではなくライティングチャンネル**（ch2 専用）で取る。
	//    初版の「180m なら地面に届かない」は誤り（最下段の灯は z=139m）。docs/13 §15 参照。
	// 🔴 v30 不具合32（二分探索 G2 = 扉+目+灯 −1.1ms）: 400 → **150**。
	//    灯は ch2 で**扉と目しか照らせない**ので、最遠の被照射面より外の半径は
	//    「何も照らさないのに全画素で評価される」純粋な無駄だった。
	//    幾何: 灯は面の手前 55m・z=中心±92m / 扉パネル半高 135m・半幅 ≈88m
	//    → 最遠コーナー ≈ √(55²+88²+43²) ≈ 112m。150m は余裕込み（見た目不変）
	constexpr float KING_GateLightRM   = 150.f;    // v27 K-11 の 400 から v30 で適正化（ch2 隔離は不変）
	constexpr float KING_EyeLightOffM  = 100.f;  // 🔴 目の灯は**球の中心では外面を照らせない**。手前へ出す
	// v30 不具合32: 目の灯の到達半径。旧 = EyeSpanM×4 = **1320m**（全マップ級の評価コスト）。
	// 幾何: 灯は目の手前 100m / 目の最遠面 ≈ 100 + 330/2 = 265m → 330m で余裕込み（ch2 なので見た目不変）
	constexpr float KING_EyeLightRM    = 330.f;
	// ---- v21 M-3 取り込まれた者（docs/30 §15.2 / 裁定 K-9c）----
	// 🔴 v31: 378 → **240s**（前倒し）。v21 の衝突（暗転中に変質が見えない）は**逆向きの保証**で守る:
	//    時刻を停電に合わせるのではなく、**スケジューラ側が 255s まで停電を発火しない**
	//    （EVT_BlackoutMinSec）。取り込み 240s の直後 15s は必ず明るい = 変質が見える。
	constexpr float KING_ThrallSec      = 240.f;  // v31: 取り込みが起きる時刻（旧 378）
	constexpr float KING_ThrallScoreMul = 2.0f;   // 「怖いが美味い」= 取り込まれた個体は得点が高い
	// ⚠ v30 不具合32 で**不使用**（二分探索 G5 = 追加ライト ×20 体で −1.8ms が最大要因だった）。
	//   印は既存機体灯の紫塗り替え（XGearMob::MakeThrall）へ。値は履歴として残す
	constexpr float KING_ThrallLightLm  = 2600.f; // 変質の印（紫の発光。新規アセット 0）
	constexpr float KING_ThrallLightRM  = 16.f;
	constexpr float KING_ThrallMps      = 6.0f;   // 自機へ向かう速さ（PE。攻撃はしない）
	// ---- v20 M-2 脈打つ床（docs/30 §15.2 / 裁定 K-9b）----
	// 管轄は不可視の円でしかなかった。**踏んだ瞬間に分かる**ようにし、収束期の ×2.8 を
	// 「脈打つ光がじわじわ広がってくる」に変える。
	constexpr float KING_PulseSec      = 4.0f;   // 呼吸の周期
	constexpr float KING_PulseAmp      = 0.35f;  // 明滅の振幅（±35%）
	constexpr float KING_PulseStartSec = 54.f;   // v31: 扉（60s）の 6s 前に始まる（王が目を覚ます予兆。旧 237）
	// 🔴 v30 不具合32: 管轄光の半径追従に**上限**を置く。旧 = 70×JurMulNow → 収束期 ×2.8 で
	//    **196m ×3 灯**（24m 比で面積 67 倍）。しかも収束期は JurMulNow が毎フレーム動くので
	//    SetAttenuationRadius がライトプロキシを毎フレーム再生成していた（描画スレッドの後半悪化 =
	//    v25「後半 16.6 > 前半 14.1」の主因候補）。追従は 2m 刻みで量子化 + この上限で頭打ち。
	//    「管轄が広がるのが床で見える」は 70→110m の伸びで引き続き成立する。
	constexpr float KING_PulseRadCapM  = 110.f;

	// ================= v31 展開の高速化と退屈の殺害（Ric 所見 2026-08-21 / docs/26 §10）========
	// 【compliance】価値階層 2〜3（コア操作感・奪う快感）を強化する常時圧+割り込み事件の層。
	//   1 位（公平性）を侵さない: 計器は嘘をつかず（§2.1）、事件は光柱で全員に等しく告知され、
	//   死の経路は執行のみ（K-0.1）・PE は攻撃しない（設計変更3）は不変。
	// --- タスク2: Guardian 遊撃（docs/27 C-2「Guardian の遠征」の採用）---
	//   各 Guardian は周期的に管轄を離れ、外周走行線を巡回して帰還する。
	//   中立地帯に「いつ来るか分からない」圧 / 空いた管轄 = 略奪のチャンス（リスクの反転も同時に生む）。
	constexpr float GRD_SortiePeriodMinSec = 60.f;   // 遊撃の周期（帰還からの間隔）
	constexpr float GRD_SortiePeriodMaxSec = 90.f;
	constexpr float GRD_SortieRoamMinSec   = 20.f;   // 外周走行線を巡回する秒数
	constexpr float GRD_SortieRoamMaxSec   = 30.f;
	constexpr float GRD_SortieMps          = 7.0f;   // 巡回速度（prowl 4.9 と chase 10 の間）
	constexpr float GRD_SortieBlinkSec     = 1.2f;   // 出発予告 = 管轄光の明滅（読める者は狩場を狙える）
	constexpr float GRD_SortieAggroM       = 25.f;   // 遊撃中に失速者(VULNERABLE)へ気づく距離
	constexpr float GRD_SortieChaseM       = 45.f;   // 遊撃チェイスのリーシュ（発見地点から）
	constexpr float GRD_SortiePresenceM    = 40.f;   // 無圧時間率で「脅威」と数える近接距離
	// 管轄半径 70 → 90（Ric 案の採用）。90 で「管轄に一切触れずに 1 周できる安全線」が
	// 残る場合のみ 100 へ（起動時の被覆監査 [GRD] が機械判定し、必要時のみ自動で引き上げる）
	constexpr float JUR_RadiusV31M         = 90.f;
	constexpr float JUR_RadiusV31FallbackM = 100.f;
	// --- タスク3: 群れの反撃形質（docs/19 社会 aggro の転用 / 攻撃はしない = 設計変更3 維持）---
	//   PE を 1 体倒すと、同種の周囲個体が 20s だけ加速し撃破者へ収束する（体当たりの圧のみ）。
	//   「狩れば狩るほど場が荒れる」— thrall と同じ FSM バイパス構造 = 攻撃経路に入らない機械保証。
	constexpr float PACK_AvengeRM       = 40.f;   // 同種が反応する半径（social_r より広い = 死の匂い）
	constexpr float PACK_AvengeSec      = 20.f;   // 加速 + 収束の持続
	constexpr float PACK_AvengeSpeedMul = 1.45f;  // 速度倍率（SPIDER 7.0→10.2 = 巡航機を脅かす帯）
	constexpr float PACK_AvengeStopM    = 2.5f;   // 収束の停止距離（押し込み続けない = 不具合17 の流儀）
	// --- タスク3/4: 金の PE（スコア ×5・光柱つき告知・30s で解除。新規アセット 0 = 灯の塗り替え + 柱）---
	constexpr float EVT_GoldScoreMul  = 5.f;
	constexpr float EVT_GoldDurSec    = 30.f;
	constexpr float EVT_GoldLightMul  = 2.2f;   // 機体灯の増光（thrall 紫化と同じ「塗り替え」流儀 = 灯 ±0）
	constexpr float EVT_GoldPillarHM  = 60.f;   // 個体に追従する金の光柱（docs/16 §2d-3 の語彙に「金」を追加）
	constexpr float EVT_GoldPillarR   = 0.9f;   // 柱の半径スケール（細め = turf の細柱と白柱の中間）
	// --- タスク4: 割り込み事件スケジューラ（45〜60s に 1 回・決定論 seed・[EVENT] で機械証明）---
	//   重みは「袋方式」= 袋に各種別を EVT_Cnt* 個入れ、決定論シャッフルで時刻に割り当てる。
	//   確率ではなく個数で持つ = **全種の発火が構造的に保証**され、8 分無人ランの検収が安定する。
	// 初回 45s（実測: 初回 90s だと 0〜90s が空白で前半無圧率 33% > 目標 30%）。
	// 消灯+扉 60s とは 15s 離れる（guard 8s の外 = 衝突しない）
	constexpr float EVT_FirstSec      = 45.f;
	constexpr float EVT_GapMinSec     = 45.f;
	constexpr float EVT_GapMaxSec     = 60.f;
	constexpr float EVT_GuardSec      = 8.f;    // 固定時間割イベントの前後この秒数を避ける（衝突回避）
	constexpr int32 EVT_CntGold       = 3;      // 金の PE 変異
	constexpr int32 EVT_CntOrbRain    = 2;      // オーブ雨
	// v33 §4（docs/33）: SEED 全廃後のオーブ雨の扱い = **既定 維持**（中盤の供給保険 + 演出）。
	// 「発生源は執行のみ」を厳密適用するなら 0（Ric 一言枠 = docs/33 §10-2）
	constexpr int32 EVT_OrbRainEnabled = 1;
	constexpr int32 EVT_CntBlackout   = 2;      // 停電（消灯1 と合わせ計 3 / BLK_MaxCount 4 が上限）
	constexpr int32 EVT_CntAllSortie  = 1;      // Guardian 同時遊撃（低確率枠 = 袋に 1 つ）
	constexpr int32 EVT_CntHunt       = 2;      // 🔴 v44 §2b: 狩場（中立集結・1試合 2〜3 回の下限側）
	constexpr float EVT_BlackoutMinSec = 255.f; // 取り込み 240s の直後を暗転で隠さない（v21 の同型回避）
	constexpr int32 EVT_OrbRainMin    = 3;      // オーブ雨の個数（中立地帯の 1 点に降る）
	constexpr int32 EVT_OrbRainMax    = 5;
	constexpr float EVT_PartRM        = 40.f;   // 参加判定半径（事件地点へ「接近した」機体を数える）
	constexpr float EVT_PartWinSec    = 20.f;   // 参加の計測窓（発火からこの秒数）
	constexpr float EVT_ReactRM       = 140.f;  // 徘徊機体が事件（金PE/執行閃光/オーブ雨）に反応する距離
	constexpr float EVT_ReactSec      = 18.f;   // 反応（吸引）の持続
	// --- タスク5: 無圧時間率（退屈の定量化。計測のみ = 挙動に影響しない）---
	//   無圧 = 「脅威半径内でもなく・事件進行中でもなく・戦闘中でもない」。全機体（自機+徘徊）で集計。
	constexpr float PRS_LogSec        = 30.f;   // [PRESSURE] 窓ログの周期
	constexpr float PRS_ThrallNearM   = 30.f;   // 取り込み個体をこの距離で脅威と数える
	constexpr float PRS_AvengeNearM   = 25.f;   // 群れ反撃個体をこの距離で脅威と数える
	constexpr float PRS_FrontSec      = 240.f;  // 「前半」の境界（設計目標: 前半の無圧時間率 70%超→30%以下）

	// ================= v32 追跡の経済（正典 = docs/32 / Ric 5案一括採用 2026-08-22）==========
	// 【compliance】階層 2〜3（読み合い・奪う快感）。全要素 **HP を 1 も削らない**（死の経路 = 執行のみ）。
	//   §2b.2（狙われる状態は本人が認知できる）/ §2.1（騙してよいのは世界の側の光だけ）を不変で維持。
	// --- タスク0: PE 光球の是正（v30 保留裁定「PE 灯フェード」の消化 / Ric スクショ所見）---
	constexpr float VIS_MobLightCullM   = 120.f;  // PE 灯のカリング 250→120m（v30 保留裁定を採用）
	// 近距離の強度上限: 橙ライトのブルーム飽和で本体より大きな光球に見える（近距離）への対処。
	// ORB_PillarNearM（近い観測者には柱を出さない）と同じ「近い者に情報は不要」の流儀。
	// 遠距離の視認（盤面情報 = PE 3.0ms の存在意義）は不変 — 絞るのは近距離だけ。
	// lookdev A/B 較正（v32 実写 2 周）: ×0.30/20m では光暈がまだ本体を食っていた（実見）→
	// ×0.12/26m（8m 地点で 実効 ×0.39）。Ric 切り分け = xgear.MobLightNearCap 0
	constexpr float VIS_MobLightNearM   = 26.f;   // 観測者がこれより近いと強度を線形に絞る
	constexpr float VIS_MobLightNearMul = 0.12f;  // 至近（0m）での強度係数（lookdev A/B で較正）
	// --- §2 スティール（E-4 改: デスボックス現場の小競り合い）---
	constexpr float STEAL_AbsorbSec      = 0.8f;   // 接触から確保までの吸収時間
	constexpr float STEAL_HoldRM         = 4.2f;   // 吸収を維持できる距離（判定 2.4m + 機体半身）
	constexpr float STEAL_EjectM         = 4.0f;   // 横取りの弾き距離（3〜5 の中央・衝突ベクトル方向）
	// お手玉防止 =【暫定裁定 V32-1】弾かれるたび吸収時間を短縮（上限回数制より「収束する小競り合い」）
	constexpr float STEAL_AbsorbDecaySec = 0.25f;
	constexpr float STEAL_AbsorbMinSec   = 0.2f;
	constexpr float STEAL_ClashWinSec    = 0.30f;  // 吸収者への Clash を「横取り」と認める新しさ窓
	// --- §3 賞金首（D-2 拡張: 1位の椅子を熱くする）---
	constexpr float BOUNTY_HoldSec   = 60.f;   // 1位を連続保持でこの秒数 → 成立
	constexpr float BOUNTY_BonusMul  = 1.5f;   // 賞金首を失速させたら下剋上 ×3 に**さらに +50%**
	constexpr float BOUNTY_GlowMul   = 2.0f;   // 金の発光の増分（消灯しても残る = 押し付けられた呪い族）
	// --- §4 過食（E-5: 成長の頂点が最も危険）---
	constexpr float GLUT_Sec         = 10.f;   // evo3 でさらにオーブを取ると過食
	constexpr float GLUT_GlowMul     = 2.2f;   // 発光激化
	constexpr float GLUT_SortieR     = 60.f;   // 遊撃中の Guardian が過食に反応する距離
	// --- §5 リベンジマーク（新規: 悔しさを機械が覚えている）---
	constexpr float REV_Sec          = 60.f;   // リスポーン後この秒数だけマーク
	constexpr float REV_Bonus        = 40.f;   // 仇を失速させたボーナス（下剋上と**加算**）
	constexpr float REV_RingRM       = 2.4f;   // 赤い細環の半径（製品テレグラフ = 視線リングと同じ例外）
	// --- §6 フレア（A-2: 光の経済の偽通貨。王と計器は騙せない）---
	constexpr float FLARE_Sec        = 5.0f;   // 直進して消滅（4〜6 の中央）
	constexpr float FLARE_Mps        = 9.0f;   // デコイの直進速度（巡航機の帯）
	constexpr float FLARE_Energy     = 25.f;
	constexpr float FLARE_CdSec      = 12.f;
	// v33 §3: フレアは**消灯中のみ**発射可（C → F 連携の必須化 = v32 実証の最強連携を唯一の使い方へ
	// 昇格し、単独乱発を仕様として封じる）。解釈が違えば 0 で旧挙動（F 単独可）に戻る（Ric 一言枠）
	constexpr int32 FLARE_NeedStealth = 1;

	// ---- v31 A/B 用: v30 の時間割の保存（`xgear.V31 0` で有効 = 無圧時間率 A/B の対照群）----
	// 🔴 これは「戻す」ためではなく**測る**ための保存。版間比較はビルドを跨ぐと計器（無圧時間率）が
	//    無い側を測れないため、同一ビルド内に両時間割を持ち同じ計器で A/B を取る（docs/13 §17 の精神）。
	namespace V30
	{
		constexpr float SES_GatherEndSec   = 240.f;
		constexpr float SES_CompressEndSec = 360.f;
		constexpr float SES_Chord1Sec      = 240.f;
		constexpr float SES_Chord2Sec      = 300.f;
		constexpr float SES_ConvergeFrom   = 360.f;
		constexpr float BLK_At1Sec         = 243.f;   // 実効値（= 240 + 旧 BLK_DelaySec 3.0）
		constexpr float BLK_At2Sec         = 363.f;   // 実効値（= 360 + 3.0）。v31 では不使用
		constexpr float KING_TendrilStartSec = 306.f;
		constexpr float KING_GazeStartSec  = 312.f;
		constexpr float KING_GateAppearSec = 243.f;
		constexpr float KING_GateSeamSec   = 255.f;
		constexpr float KING_ThrallSec     = 378.f;
		constexpr float KING_PulseStartSec = 237.f;
		constexpr float KING_Density0      = 0.03f;   // 旧 = 単一 lerp（306s→480s）
	}

	// ================= 🔴 v43 三幕 6:00（docs/43 §2・§3 / xgear.MatchPreset 1 = 既定）=================
	//   `xgear.MatchPreset 0` = 旧 8 分（上の素の定数）へ**全時刻を即復帰**（ロールバック要件）。
	//   スコアの弧は乗算でなく**生態**（幕ごとの湧き構成）で作る。収束 ×2.0 は preset1 で廃止。
	namespace V43
	{
		// ---- 時間割 ----
		// 🔴 v134 §0 裁定（Ric「ゲーム時間のボス戦 +3 分」「ボス戦に入ってから 1 分追加」）:
		//   **実機 6:00 を基準に +3:00 → 総 9:00**。王の刻は 60s → **120s**（7:00〜9:00）。
		//   ⚠ v133 の裁定にあった「総 11:00 / 収束 9:00〜11:00」は**撤回**された。
		//      あれは docs/67 §3.1 の「現行 8:00」という**誤った前提**（v31 preset の値を
		//      実機と書いた）に +3:00 した結果で、実機に対しては +5:00 だった。
		//      併せて「帰還後 6:00〜8:00」も実在しない区間だった（**王の帰還で試合が終わる**）。
		//   🔴 **王の帰還で終わる構造は変えない。** 収束フェーズは作らない。
		//   中ボス（2:00）と取り込み（3:10）は**現行のまま** → 3:10〜7:00 が**延びた群雄期**。
		// ══════ 🔴 v142 §1 / docs/67 §3.1: **総 6:00** ══════
		//   幕1 0:00–2:00 / 中ボス 2:00–3:00(60s) / 幕2 3:00–4:00 / 王の刻 4:00–6:00(120s)
		//   🔴 **二つの窓の長さは変えない**（中ボス 60s・王の刻 120s）。
		//      短縮は**幕2 で吸収**した（9:00 では 3:10–7:00 = 230s あった群雄期が 60s）。
		//   ⚪ 実装前に機械の現在値を読んだ（報告 (a)）: 総枠 540s / 幕1 90 / 幕2 終 420 /
		//      中ボス 120（60s）/ 取り込み 190 / 王の刻 420–540（120s）。
		// ══════ 🔴 v143 §0 裁定: **王の刻 120s → 60s** ══════
		//   幕1 0:00–3:00 / 中ボス 3:00–4:00 / 幕2 4:00–5:00（据え置き）/ 王の刻 5:00–6:00
		//   🔴 **幕2 は伸ばさない**（唯一の負の区間 −15.3/s = ダレ解消の原因を壊さない）。
		//   ⚪ 実装前の機械の値（報告 (a)）= 総枠 360 / 幕1 120 / 中ボス 120(60s) /
		//      幕2 180–240 / 王の刻 240–360(120s) / 亜空間 t=260 開口・上限 6 波。
		constexpr float SES_TotalSec       = 360.f;  // 6:00（不変）
		constexpr float SES_Act1EndSec     = 180.f;  // 🔴 v143: 幕1 = 0:00–**3:00**
		constexpr float SES_Act2EndSec     = 300.f;  // 🔴 v143: 王の刻 = **5:00**–6:00（**60s**）
		constexpr float BLK_At1Sec         = 45.f;   // 扉 + 消灯1（同時 = v25 の発見の順序）
		constexpr float KING_PulseStartSec = 39.f;   // 脈動 = 扉の 6s 前（v31 の 54=60−6 と同じ間合い）
		constexpr float KING_GateAppearSec = 45.f;   // 扉 = 消灯1 と同時（不変の設計）
		constexpr float KING_GateSeamSec   = 54.f;   // シーム = 扉 +9s（弦1予告 60s と 6s 離す・監査 ≥5）
		constexpr float SES_Chord1Sec      = 90.f;   // 弦1（予告 30s → 60s）
		constexpr float KING_TendrilStartSec = 110.f; // 柱
		constexpr float KING_GazeStartSec  = 135.f;  // 視線
		constexpr float SES_Chord2Sec      = 165.f;  // 弦2（予告 24s → 141s = 視線と 6s 離す・監査 ≥6）
		// 🔴 v142: 取り込みは**幕2 の頭**（中ボス退去 3:00 の 10s 後）。
		//   9:00 では 190s（中ボス在場中 120–180 の直後）だったが、
		//   6:00 では幕2 が 3:00–4:00 しかないので、立て直しの起点に置く。
		constexpr float KING_ThrallSec     = 250.f;  // 🔴 v143: 取り込み（4:10 = 中ボス退去 +10s）
		constexpr float SES_ConvergeFrom   = 260.f;  // 🔴 v143: 管轄拡大（取り込み 250 と 10s 離す）
		constexpr float SES_ConvergeTo     = 360.f;  // 🔴 v142: 拡大完了 = 6:00（総時間に追従）
		constexpr float EVT_BlackoutMinSec = 265.f;  // 🔴 v143: 取り込み直後 15s（250+15）
		// 🔴 v62 §4 で**ラストゴールドは王の降臨に置換**された（この定数が降臨時刻を兼ねる）。
		//   v134: 5:00 → **7:00**（王の刻の開始 = SES_Act2EndSec と同時）。
		// 🔴 v150 §2: **王の刻の実効を 60s にする**。
		//   降臨は t=295 に始め、口も**同時**に開く。t=300 には PE が**接地**している。
		//   （v149 までは降臨 300 → 開口 310 で、実効は 50s しかなかった）
		constexpr float LastGoldSec        = 295.f;  // 🔴 v150: 降臨の開始 = 4:55
		constexpr float EVT_GoldScoreMul   = 3.f;    // §2b: 金 ×5 → ×3（級表では ×5 が単独で試合を決める）
		// ---- PE スコア級表（§3: サイズ=価値=リスクの一本線）----
		constexpr float ClassMaxSpan[3]    = {1.8f, 2.4f, 3.2f};        // S/M/L の上限[m]（以上 = XL）
		constexpr float ClassPts[4]        = {12.f, 30.f, 70.f, 150.f}; // S/M/L/XL
		// 浮上所要[s]（25m 線・[級][ネットLv-1]）。**表の値と実測の一致**が検証要件（見た目=判定の経済版）
		// 🔴 v44 §3-3（docs/44 が上書き）: サイズ差を体感域へ拡大 — 小物は掠め取り・大物は長く空に晒す
		// 🔴 v62 §2a（docs/58）: 浮上勾配を **S4/M8/L15/XL24s（基準=ネットLv1）** へ再設定 = サイズ差を
		//   さらに体感域へ（小=掠め取り 4s / XL=空に 24s 晒す = 撃ち落とし・奪取の的 = 蟲毒のリスク）。
		//   ネット Lv2/Lv3 は各級の基準から比例短縮（net の利得比は不変）。CFG = ここが単一真実源。
		constexpr float RiseSec[4][3] = {{4.f, 2.8f, 2.0f}, {8.f, 5.3f, 4.0f},
		                                {15.f, 9.6f, 7.5f}, {24.f, 15.6f, 12.f}};
		// ---- 幕別の湧き構成（§2a: 目標比率 S/M/L/XL・CFG。同時 20 体の表を比率化）----
		constexpr float Comp[3][4] = {{0.70f, 0.30f, 0.00f, 0.00f},    // 開拓   S14/M6
		                              {0.40f, 0.40f, 0.17f, 0.03f},    // 群雄   S8/M8/L4(稀XL)
		                              {0.20f, 0.30f, 0.30f, 0.20f}};   // 王の刻 S4/M6/L6/XL4
		constexpr float CentralRM          = 70.f;   // 王の刻: L/XL 湧きの中央バイアス半径（壺の凝縮）
		constexpr float CentralMinRM       = 18.f;   // 中心そのものは避ける（王の柱・turf と重ねない）
		// ---- §5 AI 対称性（bot の判断 AI のみ・機体挙動は不変）----
		constexpr float BotShootBalloonRM  = 30.f;   // 撃ち落とし交戦距離（敵対者の浮上ドローン）
		constexpr float BotShootCdSec      = 4.0f;   // 射撃試行の間隔（頻度 CFG・射撃 pt で短縮。1.6 は完了を全滅させた = 較正1）
		constexpr float BotNetRM           = 22.f;   // agent のネット射出距離（AutoPilot 24m と同帯）
		constexpr float BotPreySeekRM      = 60.f;   // 獲物（PE）の索敵半径
		// 🔴 v122（ディレクター裁定）: **90m → 25m**。
		//   90m は人間の知覚（**実ライトの届く 18m 前後 + 画面内**）と釣り合っておらず、
		//   **人間が見る前に bot が掃除を終えていた**（実走で自機 0 粒 / 18 山）。
		//   🔴 案 D（claim を自機優先）は採らない — マルチで「誰を優先するか」が決められず、
		//     シングル専用の規則を経済の芯に入れることになるため。
		//     索敵を狭めるなら**特別扱いが要らず、マルチでも同じ規則で機能する**。
		//   🔴 値の根拠（`tools/xgear_orb_balance.py` / 5 水準 × 2 ラン）:
		//     **bot の発射回数はどの水準でも 7〜12.5 回**で、18m まで下げても**死なない**
		//     → §4 のカウンター誘発は安全（これが本掃引で唯一確定したこと）。
		//     自機の回収比は **水準差がラン間のばらつきに埋もれて判別できなかった**ので、
		//     値は**裁定の言葉から**採る = 「光の届く 18m 前後 **+ 画面内**」の帯 → **25m**。
		//   🔴 `xgear.BotOrbSeekRM 90` で旧挙動に戻せる（実走で振れる）。
		constexpr float BotOrbSeekRM_v121  = 90.f;   // v121 まで（対照用・参照なし）
		constexpr float BotOrbSeekRM       = 25.f;   // 粒回収の索敵半径（人間の知覚と釣り合わせる）
	}

	// ================= 🔴 v62 §4 ラスボス「王の降臨」（docs/58 §4）=================
	//   5:00 = ラストゴールド廃止 → 王降臨（30s）→ ボス戦（30s）→ 6:00 帰還。
	//   宝珠を 3 発で割る → 落下 → ネット捕獲 → 高得点（既存の撃つ/獲る動詞のまま）。
	//   王の視線 高速巡回・猶予 8s・切れたら王自身が執行。KING_01 = 静的・手続きアニメ。
	//   🔴 高度は「見上げ画角が狭い」制約（docs/13 §15.5）で**低く**取る = 宝珠が撃てること優先。
	namespace V62K
	{
		constexpr float KingSpanM        = 16.0f;   // 本体の差し渡し[m]（ランタイム正規化の目標 = 不具合36 同法）
		constexpr float KingSkyAltM      = 180.0f;  // 降臨開始高度（天空の蓋の高さ帯）
		// ══════ 🔴 v155 §2 裁定: **王を浮かせる**（真下から亜空間が開く）══════
		//   旧 8m = 差し渡し 16m の**半分** = 胴の下端がちょうど地面。
		//   真下に口が開く絵にするには、**下端と地面の間に余地**が要る。
		//   14m なら下端は地上 6m。口（半径 11m）が王の真下に見える。
		//   🔴 CFG = xgear.KingHoverAlt（既存）。
		//   🔴 v155 実測の是正: 14m では**口と重なっていた**（隙間 **−2.0m**）。
		//      口を 11m へ広げた結果、縁の破片が**高さ 8.7m**まで立つため。
		//      下端 = 中心 − 8m なので、下端が 8.7m + 余裕 3m を超える高さが要る。
		//      → 20m（下端 12m / 口の上端 8.7m = **隙間 3.3m**）。実測で確かめる。
		constexpr float KingHoverAltM    = 20.0f;
		// ══════ 🔴 v156 [Q]3 裁定: **王のライトは輝度でなく半径で決める** ══════
		//   浮上 20m にしたので、半径 20m 未満では**地面に届かない**。
		//   （ガーディアンの視線で 3 版溶かした AttenuationRadius の罠と同じ形）
		//   → 半径 = **高度 + 照らしたい広がり**。20m + 24m = 44m。
		constexpr float KingLightRM      = 44.0f;  // 到達半径[m]（= 高度 20 + 広がり 24）
		// ⚪ 上の KingHoverAltM についての歴史メモ（v62-4 §3）:
		//   カメラは -65° 見下ろし固定（見上げ不可）→ 高いと映らない（旧 34m = 実描画で不可視）。
		//   低く = 王体の下部が画角に入る。cvar xgear.KingHoverAlt で実描画確定。
		//   🔴 v156: この注記は **KingHoverAltM のもの**。v156 で KingLightRM を足したとき
		//      行末に残って**別の定数の説明に見えていた**ので、位置を直した（§5.25 の一族）。
		// 🔴 v155 §3 裁定: 降臨を **5 秒程度**へ（旧 30s）。
		//   王の刻は 60s しかないので、降臨に 30s を使うと**半分が演出**になる。
		//   ⚪ Ric の注視カメラ（近づいた画）は**残す**。短くするだけ。
		constexpr float KingDescendSec   = 5.0f;    // 🔴 v155: 30 → 5
		constexpr float KingReturnSec    = 8.0f;    // 帰還上昇（6:00 の蓋閉じ）
		constexpr float KingBobAmpM      = 1.6f;    // 浮遊の上下動 振幅[m]
		constexpr float KingBobPeriodS   = 5.0f;    // 浮遊の周期[s]
		constexpr float KingCrownSpinDeg = 7.0f;    // 冠（本体）の回転[deg/s]
		// ---- 宝珠（結晶ノード）----
		constexpr int32 KingOrbN         = 10;      // 8〜12（共有標的）
		// 🔴 v62-8 §2（Ric 裁定）: 破壊可能数 = **1**（旧 3 発）。cvar `xgear.KingOrbHp` で A/B 可。
		//   意図 = 30s のボス戦で宝珠が実際に割れる回数を増やす（docs/59 C-2 = bot の破壊率が低い）。
		constexpr int32 KingOrbHp        = 1;       // ショット 1 発で割れる（v62-8・旧 3）
		// ---- v62-8 §2: KING_DROP（割れた宝珠の着地点 = 金 XL 捕獲 Mob）の提灯発光 ----
		//   「オブジェクト内側から明るく発光（内部光源の滲み・提灯の文法）。外殻の形とテクスチャは残す」
		//   実装 = M_XG_Bleed の外殻（フレネル縁 × 高さ階調）を**琥珀〜金**で強めに。新規ライトは足さない
		//   （§3 が光源をガーディアンの視線へ集約する版なので、光源は増やさない）。
		constexpr float KingDropBleedGain = 1.25f;  // 提灯の明るさ（大 PE 既定 0.70 より強い = 「明るく」）
		constexpr float KingDropTintR     = 1.60f;  // 琥珀〜金（王の色。血の赤を避ける = docs/54 §1d）
		constexpr float KingDropTintG     = 1.22f;
		constexpr float KingDropTintB     = 0.55f;
		// ---- 🔴 v62-8 §5: 降臨時の注視カメラ（docs/13 §18.9 の 2 件目の例外・Ric 裁定）----
		//   「操作を奪う時間は最小限」= 蓋の注視（2.2s）より短く。入力は凍結しない・即キャンセル可。
		//   蓋の注視と違い**ヨーも回す**必要がある: 王は中央に降りるので、中央を向いていない
		//   プレイヤーにピッチだけ足すと**空を見上げるだけ**になる（v25 の「画角外」と同型の穴）。
		constexpr float KingGazeCamSec    = 1.6f;   // 保持[s]（前後に 0.5s の立ち上がり/戻り）
		constexpr float KingGazeCamEnvSec = 0.5f;   // 立ち上がり・戻りの包絡[s]
		// 🔴 仰角の上限。初版 46° は**実測で足りなかった**（ずれ 最小 24.5° / 閾 12° で 🔴）:
		//   降臨の開始時点で王は高度 180m・中央。走路（r≈120m）から見上げる角は atan(180/120) ≈ **56°**、
		//   中央へ寄れば 70° を超える。46° でクランプすると「幾何から算出する」意味が消える。
		//   → 78°（ほぼ真上まで許す）。1.6s の演出なのでこの間に自機が画面から外れるのは許容する
		//     （「王を見上げる」ことがこの演出の目的そのもの）。
		constexpr float KingGazeCamPitchMax = 78.f; // 仰角の上限[deg]（幾何から算出した値をここでクランプ）
		constexpr float KingGazeCamYawMax = 120.f;  // ヨーの回転量の上限[deg]（背後は回さない = 酔い対策）
		constexpr float KingOrbRadiusM   = 19.0f;   // 周回半径[m]（本体中心から）
		constexpr float KingOrbVSpreadM  = 13.0f;   // 周回の上下ばらつき[m]（低い宝珠 = 撃てる）
		constexpr float KingOrbSpinDegS  = 5.0f;    // 周回角速度[deg/s]。🔴 弾速 55m/s・射程 66m で
		//   飛行 ~1s 中に宝珠が動きすぎると当たらない → 荘厳にゆっくり周回（半径19m で ~1.7m/s）
		constexpr float KingOrbSpanM     = 1.9f;    // 宝珠の大きさ[m]（PE 級・結晶メッシュ流用）
		constexpr float KingOrbHitMulM   = 1.7f;    // 命中判定の甘さ（大きく光る共有標的 = 撃ちやすく）
		constexpr float KingOrbFallMps   = 14.0f;   // 割れた後の落下速度[m/s]
		// 🔴 v62-17 §2: 宝珠の実ライト（v62-16 までライトが**無かった**）。
		//   8〜12 個が周回するので 1 個は控えめに。合算で「王の周りが明るい」を作る。
		constexpr float KingOrbLm        = 5200.f;  // 1 個あたりの光量
		constexpr float KingOrbLightRM   = 9.0f;    // 減衰半径[m]（周囲の面を照らす）
		// 割れて落ちた宝珠 = この型の金 Mob として着地 → 既存のネット捕獲/浮上得点をそのまま使う
		// （XL 級 CrusherTitan・MakeGold ×3 = ラストゴールドと同格の高得点・独占しにくい複数個）
		// ---- 王の視線（執行）----
		constexpr float KingGazeGraceSec = 8.0f;    // 猶予（なすりつけ可能だが短い）
		constexpr float KingGazeCycleSec = 3.0f;    // 標的の高速巡回（再選択間隔）
		constexpr float KingGazeReachM   = 130.0f;  // 視線が届く範囲（外縁封鎖リング相当）
		// 🔴 v62-4a [Q]7=(c)（Ric 裁定）: 王の刻のみカメラ仰角を許可（-65° 固定 → -65°〜-15°）。
		//   王だけが「見上げる対象」= カメラ規約の例外（格の表現）。降臨で強制せず操作可になるだけ・帰還で復帰。
		constexpr float KingCamPitchMaxDeg   = 50.0f;  // ピッチ offset 上限（-65+50 = -15°）
		constexpr float KingCamPitchSens     = 0.22f;  // マウス Y → 仰角の感度
		constexpr float KingCamPitchReturnDps = 55.0f; // 帰還時の -65° 復帰速度[deg/s]（補間・カット禁止）
		constexpr float KingOrbShootRM   = 50.0f;   // bot が宝珠を撃つ距離（弾の射程 66m 内 = 届く距離で撃つ）
		constexpr float KingSeekRingM    = 24.0f;   // ボス戦で bot が王を囲む半径（宝珠が射程内に入る位置）
		// 🔴 v62-8 §5 の合否閾値は**角度**で持つ（占有率では持たない）。
		//   理由 = 降臨の開始時点で王は高度 180m・差し渡し 16m なので、**完璧に中央に框めても
		//   画面占有は ~0.4%** にしかならない（実測 0.26%）。「占有 1.0% 以上」は幾何的に達成不能で、
		//   演出の失敗ではなく**閾値の設計ミス**だった（v62-8 で実測して気づき、角度へ置き換えた）。
		constexpr float KingGazeCamErrDeg = 12.f;   // 視線方向と王の方向のずれ（最小値）がこれ以内なら框めた
	}

	// ================= 🔴 v62 §2b 大 PE の存在感（docs/58 §2b・柱/球は禁止・メッシュの形を保つ）=========
	//   🔴 v62-8 §1 改訂（docs/13 §25 円盤禁止法）: **足元の光の環を退役**。
	//     旧実装（Cylinder を Z=0.05 に潰して地面 +4cm に敷く）は Ric 実走で
	//     「平たい発光楕円」として読めた = 本法の違反そのもの。
	//     置換 = **メッシュ自身に被せる ×1.02 の薄い外殻**（M_XG_Bleed = フレネル縁 × 高さ階調 × 斑）。
	//     「存在感は面積ではなく体積と階調で出す」。級による振幅拡大（PulseAmpL/XL）は**維持**。
	namespace V62P
	{
		constexpr float BigPeSpanThreshM = 2.4f;   // これ以上 = 大 PE（L/XL・V43 ClassMaxSpan[1] と同値）
		constexpr float BigPeSpinDegS    = 8.0f;   // 結晶のゆっくりした回転[deg/s]
		constexpr float BigPePulseHz     = 0.55f;  // 脈動の速さ[Hz]
		constexpr float BigPePulseAmpL   = 0.35f;  // L 級の脈動振幅
		constexpr float BigPePulseAmpXL  = 0.55f;  // XL 級の脈動振幅（級で拡大）
		// ---- v62-8: 内側から滲む発光（外殻シェル）----
		constexpr float BigPeBleedScale  = 1.02f;  // メッシュに被せる倍率（z ファイト回避 + 薄い滲み帯）
		constexpr float BigPeBleedGainL  = 0.50f;  // L 級の基準ゲイン（脈動はこれに Amp を掛ける）
		constexpr float BigPeBleedGainXL = 0.70f;  // XL 級の基準ゲイン（級で存在感を拡大）
		constexpr float BigPeBleedRimK   = 2.2f;   // フレネル指数（大 = 縁に寄る = 中身が透ける）
		// ---- 退役値（xgear.BigPeFootRing 1 で旧実装へロールバックする時だけ使う）----
		constexpr float BigPeRingRadMul  = 1.55f;  // 旧 足元の光の環 半径 = span × これ
		constexpr float BigPeRingGlowK   = 1.3f;   // 旧 足元リングの基準発光
	}

	// ================= 🔴 v62-8 §6 進行密度（bot のアイテム使用 + PE 増加）=================
	//   Ric 指示: 「🔴 上記2件は体感バランスの核なので、値は控えめから開始し Ric 実走で調整する前提。
	//   攻撃的な既定値を置かない」。したがって**全て CFG** で、既定は意図的に弱い。
	namespace V62B
	{
		// ---- bot のアイテム使用 ----
		//   既存の射撃・ネットは既に使う（v43 §5）。足りないのは**保持アイテムと近接**。
		//   使用の条件は「間合い × 性格（攻撃性）× クールダウン × 技量スカラ」の積。
		constexpr float ItemSkill0     = 0.35f;  // 既定の技量[0..1]（xgear.BotItemSkill で上書き）
		constexpr float SemtexAggroMin = 0.55f;  // これ以上の攻撃性の型だけがセムテックスを投げる
		constexpr float SemtexCdSec    = 6.0f;   // 投擲の間隔[s]（技量で短縮）
		constexpr float MashAggroMin   = 0.45f;  // マッシュ（妨害）はやや広い型が使う
		constexpr float MashCdSec      = 5.0f;
		constexpr float MashRangeK     = 0.80f;  // 射程の何割まで撃つか（外さない距離で撃つ）
		constexpr float BladeAggroMin  = 0.70f;  // 近接は攻撃型だけ
		constexpr float BladeRangeM    = 5.0f;   // 扇の半径（V41 と同値の間合い）
		constexpr float BladeCdSec     = 3.0f;
		// 🔴 拾いに行く距離[m]。これが無いと bot は永久に手ぶらで「使う機構」が空回りする
		//   （実測: 420s 無人ランで マッシュ 0 / セムテックス 0 = 弾が無かった）。
		constexpr float ItemSeekRM     = 55.0f;
		// 🔴 v62-9 [Q]6: シールドポッド（防御）。攻撃アイテムと違い**性格の門は緩い**
		//   （臆病な型ほど自分の獲物を守る動機がある = 攻撃性で絞るのは筋が悪い）。
		constexpr float PodThreatRM    = 55.0f;  // 敵がバルーンからこの距離に居れば「撃たれうる」
		constexpr float PodCautionMin  = 0.20f;  // これ以上の慎重さの型が使う（＝ほぼ全型）
		constexpr float PodCdSec       = 4.0f;   // 判断の間隔[s]（CD 本体は TURF_ 側が持つ）
		// ---- PE 増加（控えめ）----
		//   🔴 同時存在数は**上限で決まっていない = 湧きスロット数 × 再湧き間隔 × 捕獲速度の創発値**。
		//   したがって「同時存在数を上げる」= 再湧きを速める + 上限を明示的に持つ、の 2 点で表す。
		constexpr float PeDensity0     = 1.15f;  // 既定の密度倍率（1.0 = v62-7 と同一・控えめに +15%）
		constexpr int32 PeAliveCapAdd  = 4;      // 同時存在の明示上限の上乗せ（暴走の歯止め）

		// ============ 🔴 v62-11 C-16/C-19/C-20 の根治（Ric 裁定 3 件）============
		//   単一ノブ `xgear.BotFix11`（既定 1 / **0 = v62-10 の挙動へ一括ロールバック**）。
		//   3 件を 1 本の cvar にまとめた理由 = **A/B の対照を 1 回で取れる**こと
		//   （[Q]2 の「3〜6 倍」見込みを BotItems 0 ではなくこの cvar で測る = アイテム使用
		//    そのものを殺さずに、枝の空振りだけを戻して比べられる）。
		//
		// [Q]2 アイテム枝（C-19）: 走査を毎 tick やらないための間隔[s]。
		//   🔴 キャッシュ対象が消滅 / 圏外へ出たときは**即座に再走査**するので、この値は
		//   「新しく湧いたアイテムに気づくまでの遅れの上限」であって取りこぼしではない。
		constexpr float ItemScanSec    = 0.50f;
		// [Q]3 事件吸引（C-20）: 到達とみなす距離[m]。これ以内に入ったらこの事件は「消化済み」
		//   = 吸引を打ち切って COLLECT へ戻す（着いてその場に留まるのを止める）。
		constexpr float EvtArriveRM    = 8.0f;
		//   吸引点がこれ以上動いたら「別の事件」= 消化済みを解除して改めて反応する。
		//   🔴 8m では新旧を分けられない（SetAttract は同種の事件で近い座標に再設定されうる）。
		constexpr float EvtNewRM       = 20.0f;
	}

	// ================= 🔴 v62-12（Ric 実走裁定）=================
	namespace V62M
	{
		// ---- §1 ライティングの時間経過（暗い立ち上がりは維持し、幕の進行で明るさを戻す）----
		//   🔴 「カット禁止で補間」= 段で切り替えない。SmoothStep で連続に上げる。
		//   起点 = v62-8「絶対監視者」の暗さ（太陽 0 / 装飾点光 1200lm）
		//   終点 = v62-7 以前の明るさ帯（太陽 0.25 / 装飾点光 4000lm）
		//   SkyLight は**動かさない** — 可読性の床（docs/13 §25.3 / [Q]4 追認）であり、
		//   ここを時間で動かすと「床」でなくなる。明るさの戻しは方向光と道標で行う。
		constexpr float RampStartSec  =  60.f;   // 幕1 の途中から効き始める（立ち上がりの暗さは守る）
		constexpr float RampEndSec    = 300.f;   // 王の刻の入口で終点（以後は一定）
		constexpr float SunLuxStart   = 0.00f;   // v62-8 の値
		constexpr float SunLuxEnd     = 0.25f;   // v62-7 以前の帯
		constexpr float LandmarkStart = 1200.f;  // v62-8 の値（V62L::LandmarkLm と同値）
		constexpr float LandmarkEnd   = 4000.f;  // v62-7 以前の帯
		//   適用の間引き（毎 tick 全ライトへ set しない。0.25s ごと = 補間は十分滑らか）
		constexpr float RampApplySec  = 0.25f;

		// ---- §2 ガーディアン視線ライトの範囲縮小（Ric 裁定 = 大幅に縮小）----
		//   🔴 **R-3（見た目 = 判定）との緊張を明記する**:
		//   v49/v62-8 は到達を AggroR×1.35 にして「光の外 = 死角」を成立させていた。
		//   ここを足元付近まで縮めると、**光の外に居ても捕食判定には入る**ようになる
		//   （判定 AggroR は不変）。つまり「光 = 判定の輪郭」は**崩れる**。
		//   Ric 裁定に従って縮めるが、失う性質は REPORT に明記する（[F] 揺らぎ）。
		//   代わりに保つもの = 「**どこから照らされているか**が読める」（光源の位置と向き）。
		constexpr float GazeReachM    = 14.0f;   // 到達[m]（足元より少し先・AggroR に依存させない固定値）
		constexpr float GazeConeDeg   = 34.0f;   // 外周角[deg]（狭めて「差す光」にする）
		constexpr float GazeLmNear    = 26000.f; // 近距離用の強度（範囲を縮めた分だけ落とす = 白飛び回避）
		constexpr float BeamLenMul    = 1.0f;    // 光条コーンの長さ = 到達に一致させる

		// ---- §3 KING_DROP の演出（舞い散る）----
		constexpr int32 DropShardN    = 18;      // 舞う破片の数（プロキシ。glb 到着後も本数は据置）
		constexpr float DropShardRM   = 3.2f;    // 散る半径[m]
		constexpr float DropRiseMps   = 0.55f;   // 光の粒がゆっくり昇る速度[m/s]
		constexpr float DropSpinDps   = 42.f;    // 破片の自転[deg/s]
		constexpr float DropPulseHz   = 0.8f;    // 明滅（拾得までの間も動きがある）
		constexpr float DropShardLife = 2.6f;    // 破片の寿命[s]（着地の瞬間に散る分）

		// ---- §4 加速・ネット強化アイテム（射撃で落として拾う）----
		// 🔴 v62-17 §2（Ric 実走で「空中出現が確認できなかった」の同定）:
		//   **12m は画角の外だった。** チェイスカメラは pitch -11°・高さ 2.1m・FOV 85°
		//   （縦 ≈54.5° → 画面上端は水平から **+16.3°**）。
		//   高度 12m = カメラより 9.9m 上 → 画面に入るのは水平距離 **34m 以上**のときだけ。
		//   交戦距離（10〜25m）では**常に画面の上に外れていた**（docs/13 §15.5 の画角の幾何と同型）。
		//   → 交戦距離 15m で画面内に入る高さへ: 15·tan(16.3°) ≈ 4.4m + カメラ高 2.1m ≈ 6.5m。
		//   余裕を見て **6.0m**（15m 先で仰角 13.4° = 上端 16.3° の内側）。
		//   `xgear.ItemAirH <m>` で Ric が実走で詰められる（12 に戻せば旧挙動）。
		constexpr float ItemAirHM     = 6.0f;    // 出現高度[m]（撃ち上げる的 = 画角内に入る高さ）
		constexpr float ItemFallMps   = 9.0f;    // 撃たれた後の落下速度[m/s]
		constexpr float ItemAirRM     = 1.1f;    // 空中の被弾判定半径[m]（撃ちやすさ = CFG）
		constexpr int32 ItemAirMax    = 3;       // 同時に空へ出る数（加速/ネット 合算）
		constexpr float ItemRespawnS  = 38.f;    // 撃たれ（or 取得され）てから次が出るまで[s]
		constexpr float ItemGroundLife = 20.f;   // 落ちてから消えるまで[s]（拾えない時間を作らない）

		// ---- §5 turfball の盗みの応酬 ----
		//   🔴 死の経路 = 執行のみ は不変。turfball の攻撃で**直接死なない**
		//   （HP を削らず、押し出しと減速だけ = 既存の SLOW と同じ族）。
		constexpr float TurfGuardRM   = 7.0f;    // 反撃する半径[m]（射出者の真下に置いた球の周り）
		constexpr float TurfGuardCd   = 1.6f;    // 反撃の間隔[s]
		constexpr float TurfGuardKB   = 9.0f;    // 押し出し[m/s]（控えめから = Ric 指示）
		constexpr float TurfGuardSlow = 0.82f;   // 減速倍率
		constexpr float TurfGuardSlowSec = 1.2f; // 減速の持続[s]
	}

	// ================= 🔴 v62-16（Ric 実走・不合格 2 件の根治）=================
	namespace V62Q
	{
		// ---- 🔴 共通の真因: **減衰半径 < 照らしたい面までの距離** ----
		//   ■1 視線: 原点高 6m / 軸 -54° / 外周半角 42° / 減衰 14m。
		//     コーン上端（-12°）が床に届くには**光線長 28.9m** が要るのに 14m で切れる
		//     → **立体角の大半が空中で消えて床に落ちない**。lm を上げても届かない所には効かない。
		//   ■2 アイテム: 光の減衰 7m なのに v62-12 §4 で**空中 12m** へ出した
		//     → **地面に光が一切届かない**（暗い空の小さな点になる）。
		//   どちらも「明るさ」ではなく「**届く距離**」の問題だった。

		// ■1 ガーディアン視線（到達を床まで届かせる）
		// 🔴 v62-16 継続2 §1（ディレクター裁定）: 既定を**案B**へ。
		//   宿題C で判明 = **床の足跡の遠端を決めるのは減衰半径ではなく軸俯角**。
		//   案A（軸 62.1°/到達 30m）は遠端 13.4m で、Ric 裁定「足元より先くらい・
		//   とにかく狭く」から外れていた（v62-12 承認帯 8.6m より 56% 遠い）。
		//   案B（軸 75.6°/到達 20m）= 遠端 **7.8m**。上縁のレイ長は 9.8m しか要らないので
		//   **到達 20m でも床に確実に届く**（狭さと到達が両立する）。
		//   案A は `xgear.GazePitch 1.15, xgear.GazeReach 30` で復帰可能。
		constexpr float GazeReachM    = 20.0f;   // 減衰[m]（14 → 30 = 上端が床に落ちる長さを確保）
		constexpr float GazePitchMul  = 1.40f;   // 軸 75.6°（案B）— 足跡を手前へ落とす   // 軸を少し深く（-54° → -62°）= 床を狙う
		constexpr float GazeConeDeg   = 38.0f;   // 外周半角（42 → 38 = 空へ逃げる分を削る）
		constexpr float GazeLmStage   = 160000.f;// 強度[lm]（範囲が伸びた分の底上げ）
		//   🔴 空気散乱は**上げない**（錐の形が出ると §25z 違反）
		constexpr float GazeVolScatter = 0.16f;

		// ■2 アイテム（空中の的が地面を照らす）
		constexpr float ItemLightRM   = 26.0f;   // 減衰[m]（7 → 26 = 高度 12m から地面へ十分届く）
		// 🔴 **強度は上げない**（初版 3.2 は誤りで、実写で「光る球」を作った = 球体禁止法違反）。
		//   UE の AttenuationRadius は**打ち切り距離**であって明るさの係数ではないので、
		//   半径を伸ばせば地面には届く。強度まで上げると**光源自身がブルームで球になる**。
		//   → 真因は半径だけだった。過剰補正を取り消す。
		constexpr float ItemLightLmK  = 1.0f;    // 光量係数（= 据え置き）
		//   同時に空へ出る上限（v62-12 で定義したが**未使用のまま死んでいた** CFG を実際に使う）
		constexpr int32 ItemAirMax    = 4;       // 加速 + ネットの合算上限

		// 🔴 宿題A（v62-16 継続）: 「正体不明の明塊（比 1.0 前後・v62-13 から存在）」の同定と是正。
		//   同定 = **自機の前照灯**（`Headlight` / SpotLight）。BallHunt census には出ない
		//   （自機は列挙から除外される）ため 9 版にわたり名指しできていなかった。
		//   証拠 = 12 時点の実写で `xgear.Headlight 1` → 球 **11/12** / `0` → **0/12**。
		//   🔴 球の実体は発光オブジェクトではなく、**前照灯が路面に作る光溜まりの白飛び**。
		//      docs/13 §25y.1 要件③「読めること」に反する（形が呑まれて情報を運ばない）。
		//   🔴 v42.2 の BallFix は同じ球を狙った対策だが**効かなかった**。理由 = 実効光量が
		//      HL_Lm 600,000 × BALLFIX_HlMul[2] 0.55 = **330,000lm** で、最強段 0.25 でも
		//      150,000lm。球が消える帯（実効 ≈5,000lm）より**30 倍上**だった。
		//      段階倍率では届かないので、基準値そのものを測定値で置く。
		//   測定（12 時点 × 4 水準・通常プレイカメラ = docs/56 §1g）:
		//      入力lm   球      前方の被照射px（中央値）
		//       38000  11/12    2456      ← 既定
		//       18000   3/12    1545
		//        9000   0/12    1530      ← **採用**（球 0 かつ OFF より +29%）
		//         OFF    0/12    1188      ← 素の明るさ
		//   ＝ 光量を落としても**路面の被照射はほぼ減らない**（飽和していただけ）。
		//      前照灯の機能（進行方向を光で示す = v47 §2）は保たれる。
		constexpr float HeadlightLm   = 9000.f;  // 基準光量（BallFix 段階倍率はこの後に掛かる）

		// 🔴 v62-16 ■4: 得点と撃墜を**動きの向き**で読み分ける（色ではなく形 = R-3 可視化）。
		//   既存の SpawnBurst(ConeDir, ConeHalfDeg, CountMul) だけで作る = 新規 VFX 系を足さない。
		constexpr float ScoreConeDeg     = 16.f;  // 得点 = 狭い上向き扇 → 収束して立ち上がる
		constexpr float ScoreCountMul    = 1.6f;  // 柱として読めるだけの密度
		constexpr float ShotDownConeDeg  = 78.f;  // 撃墜 = 広い扇 → 四方へ散る
		constexpr float ShotDownCountMul = 1.0f;

		// 🔴 v62-16 ■4: 中央スコア表示（CoD 風）。**数値のみ・短く・視界を塞がない**。
		//   照準は画面中央（0.50）なので、そこを覆わない 0.40 に置く。
		constexpr float ScorePopSec     = 0.9f;   // 表示時間（短く出て消える）
		constexpr float ScorePopScale   = 1.60f;  // 基準倍率（数値が主役）
		constexpr float ScorePopYFrac   = 0.40f;  // 画面高さ比（照準 0.50 を覆わない）
		constexpr float ScorePopRisePx  = 26.f;   // 消えながら上へ動く量

		// 🔴 v62-16 ■9（Ric 裁定）: オーブ（残骸粒）の光量不足。
		//   v38 §3 で「粒は点光を持たない（emissive のみ）」としたのは**多数同時のライト律速**を
		//   避けるためだった。しかし docs/13 §25y の要件①は「**実ライトで面を照らす**」である。
		//   → 両立させる: **自機に近い上限 N 個だけ実ライトを付ける**（全粒に付けない）。
		//   遠くの粒は emissive のまま = 「在る」ことは分かる / 近くの粒は**地面を照らす** = 拾える。
		constexpr int32 OrbLitMax     = 8;      // 実ライトを持てる同時数（律速の上限）
		constexpr float OrbLitRangeM  = 18.f;   // この距離内の粒だけが候補
		//   🔴 初版 1400lm は発火はしたが（200s で 12 回点灯）**床に差が出なかった**（A/B 1.00x）。
		//   発火していないのではなく**弱すぎた**ことを先に切り分けてから上げた（docs/56: 在る vs 効く）。
		//   ⚠ 強度を上げすぎると光源自身がブルームで球になる（■2 で実際にやった）→ --ball で検査する。
		constexpr float OrbLightLm    = 6000.f; // 1 粒あたりの光量（小さく・近くだけ）
		constexpr float OrbLightRM    = 5.0f;   // 減衰半径 = 足元を照らす範囲
		constexpr float OrbGlowMul    = 1.9f;   // emissive の底上げ（遠くでも「在る」が読める）

		// 🔴 v62-16 ■10: 完全ランダム化での「巣に寄る確率」。階級で変えない一律値。
		//   0 にすると巣が意味を失うので、**巣は残しつつ偏りを消す**中庸に置く。
		constexpr float PENestP       = 0.40f;
	}

	// ================= 🔴 v63（docs/60 §1・§2 / Ric 裁定）=================
	//   執行報酬（キルストリーク）+ セムテックス改。
	//   🔴 [Q]1〜5 は docs/60 の**初期値のまま**実装する（自己裁定で変えない = Ric 指示）。
	namespace V63
	{
		// ---- §1.2 落下と取得 ----
		constexpr float KS_GroundLifeSec = 20.f;   // 地上滞在（docs/60 §1.2 初期 20s）
		constexpr float KS_PickupRM      = 2.2f;   // 接触取得（Debris と同じ作法 = 誰でも拾える [Q]1 初期）
		constexpr float KS_Light4WayLm   = 6000.f; // 4WayGun = 赤（docs/60 §1.2 初期色）
		constexpr float KS_LightFoxLm    = 6000.f; // フォックスハウンド = 橙
		constexpr float KS_LightRM       = 8.0f;   // 実ライトで**周囲の地面を照らす**（光源の法則）
		constexpr float KS_Weight4Way    = 0.50f;  // 種別抽選 50:50（CFG）
		constexpr float KS_BodySpanM     = 0.5f;   // プロキシの差し渡し（意匠は後日 Ric 生成）

		// ---- §1.3 4WayGun ----
		constexpr float GUN_DurSec       = 6.0f;   // 持続（初期 6s）
		constexpr float GUN_IntervalSec  = 0.35f;  // 連射間隔（CFG）
		constexpr float GUN_ParalyzeSec  = 1.6f;   // 麻痺の持続
		constexpr float GUN_ParalyzeMul  = 0.55f;  // 麻痺の減速倍率（HP は削らない = 初期 0）
		constexpr float GUN_ParalyzeCapS = 4.0f;   // 重ねがけは**延長のみ**・上限（強度は加算しない）
		constexpr float GUN_ShakeSec     = 0.5f;   // 視界不良（turf のめまい感を流用）

		// ---- §1.4 フォックスハウンド ----
		constexpr float FOX_SpeedMul     = 1.3f;   // 機体の最高速（ブースト時）×これ
		//   🔴 下限: VMaxEff() は**その瞬間の実効最高速**なので、召喚者が失速していると 0 になる。
		//   実測で「走行 0.0m/s = 狐が一歩も動かない」を踏んだ。ここで床を張る。
		constexpr float FOX_SpeedFloorMps = 9.0f;
		constexpr float FOX_LifeSec      = 15.f;   // 寿命（または追突 3 回の早い方）
		constexpr int32 FOX_MaxRams      = 3;
		// 🔴 v120 §3（Ric 裁定）: **1.2m → 2.4m（×2）**。
		//   王 16m / 冠持ち 6m に対して小さすぎ、11.7m/s で走るので視認時間も短い。
		constexpr float FOX_BodySpanM    = 2.4f;   // 実寸（正規化の基準）
		constexpr float FOX_SpanBaseM    = 1.2f;   // 🔴 v120 以前の基準（比を保つための分母）
		constexpr float FOX_SeekRM       = 45.f;   // 標的の探索半径
		constexpr float FOX_RamRM        = 2.2f;   // 追突の成立距離
		constexpr float FOX_ChaseMaxSec  = 5.0f;   // 🔴 枝1 の終了条件（追跡の超過・docs/43 §5a）
		constexpr float FOX_CaptureRM    = 3.5f;   // PE 自動捕獲の成立距離
		constexpr float FOX_CaptureMaxS  = 6.0f;   // 🔴 枝2 の終了条件
		constexpr float FOX_PatrolRM     = 9.0f;   // 枝3 = 召喚者の周囲を巡回する半径
		constexpr float FOX_LightLm      = 5200.f; // 🔴 召喚者の識別 = **機体色の実ライトで足元を照らす**
		//   🔴 v120 §3: 識別光は**寸法に追従させる**（比を保つ = 大きくした体に光が負けない）。
		//     接地円 6.0m → **%2.0 倍 = 12.0m** / 投射原点 1.6m → 3.2m。
		//     🔴 **新規ライトは足していない**（既存 1 灯の半径と高さだけを比で追従させた）。
		constexpr float FOX_LightRM      = 6.0f * (FOX_BodySpanM / FOX_SpanBaseM);
		constexpr float FOX_LightZM      = 1.6f * (FOX_BodySpanM / FOX_SpanBaseM);
		// 🔴 v63b（Ric 指示）: **新規ライトは足さない。既存 1 灯の向きだけ変える。**
		//   v63a の所見 = 識別光（接地円）は明確だが、**狐の体は暗所の通常距離で判読できない**。
		//   召喚された狐が見えないのは**対抗の余地を奪う**ので是正する。
		//   真下（-90°）から**後方やや上に引いて斜めに**落とすと、同じ 1 灯で
		//   ①体の背・側面を掠めて形を出し ②前方の床も照らせる（光源の法則 §25y）。
		//   🔴 実測で -58° は**改悪**だった（接地円 193px → 16px）。光が広がって薄くなり、
		//   体も見えないままだった。→ 真下寄りに戻しつつ、体を掠める分だけ傾ける。
		constexpr float FOX_LightPitchDeg = -74.f;  // 真下 -90° → 斜め -74°（妥協点）
		constexpr float FOX_LightBackM    = 0.8f;   // 体の**後方**へ引く距離[m]（1.7 は引きすぎ）
		constexpr float FOX_LightUpM      = 1.7f;   // 体より上へ[m]
		constexpr float FOX_LightConeDeg  = 40.f;   // 扇（広げすぎると薄くなる = 実測）
		constexpr float FOX_FlipSec      = 2.5f;   // 追突で倒す時間（既存 flip を流用）

		// 🔴 v63a（Ric 方針転換）: **モーションは UE 側で手続き的に作る。**
		//   ai 3D studio のプリセットに縛られない（run は存在せず walk のみ / Avian は 0 件）。
		//   核心 = **位相を「時間」ではなく「進んだ距離」で進める**。
		//     φ = frac(走行距離 / StrideLen + 脚ごとの位相差)
		//     接地中の足の体基準 X = A − φ·StrideLen  →  d(足X)/d(距離) = −1
		//   ＝ 体が進んだ分だけ足が後ろへ下がるので、**どの速度でも対地速度 0**。
		//   クリップの歩幅に合わせる方式（v63）はここで撤回する。
		constexpr float GAIT_StrideM     = 1.10f;  // 1 歩の歩幅[m]（脚長から決めた既定）
		constexpr float GAIT_Duty        = 0.60f;  // 接地比（四足の walk 相当）
		constexpr float GAIT_LiftM       = 0.18f;  // 遊脚の持ち上げ[m]
		// 🔴 v64: **gallop の位相**（前肢 2 本 → 後肢 2 本 の順に接地）。
		//   v63b は FL0.00 / FR0.50 / RL0.55 / RR0.05 で、これは**対角＝ trot** だった。
		//   gallop は前肢が揃って着き、少し遅れて後肢が揃って着く。
		constexpr float GAIT_PhaseFL     = 0.00f;  // 前左
		constexpr float GAIT_PhaseFR     = 0.06f;  // 前右（前肢はほぼ揃う）
		constexpr float GAIT_PhaseRL     = 0.30f;  // 後左（前肢の後）
		constexpr float GAIT_PhaseRR     = 0.36f;  // 後右
		constexpr float GAIT_MaxHipDeg   = 42.f;   // 股の振り角の上限（破綻防止）

		// 🔴 v63b（Ric 裁定）: **滞空相のある歩容（gallop / bound）へ。**
		//   v63a は「歩幅を可動域に合わせる」方式で滑りは 5〜9% まで落ちたが、
		//   歩幅 0.22m × 11.7m/s = **毎秒 53 周期**になり「走り」に見えなかった。
		//   歩幅を伸ばす方向では解決しない（可動域が足りない）。
		//   → **周期を 4〜6Hz に固定し、接地相を短くする**。
		//     接地相は「可動域を使い切る時間」= 可動域 / 速度 で決まる（速いほど短い）。
		//     残りは**滞空相**で、体は空を運ばれる = 歩幅で距離を稼がなくてよい。
		//   🔴 滑りは**接地相にのみ**発生するので、接地時間 × 滑り速度で評価する。
		constexpr float GAIT_HzMin       = 4.0f;   // 周期の下限[Hz]
		constexpr float GAIT_HzMax       = 6.0f;   // 周期の上限[Hz]
		constexpr float GAIT_HzRefMps    = 12.0f;  // この速度で HzMax に達する
		constexpr float GAIT_ReachUseK   = 0.90f;  // 可動域の使用率（端で詰まらせない）
		// 🔴 v64（Ric 指摘の是正）: **接地比にクランプを掛けない。**
		//   v63b は DutyMin/Max を入れていたが、これは
		//   「接地時間 = 可動域 ÷ 実速度」という**滑りゼロの根拠そのものを壊す**。
		//   クランプで接地を伸ばせば足は体より遅く動き、縮めれば速く動く = どちらも滑りになる。
		//   → 接地比は **ContactSec × Hz** をそのまま使う。**残りは全て滞空相**。
		//   上限は 1.0（= 滞空相ゼロ）だけ。低速で 1.0 に張り付くのは「歩いている」状態で正しい。
		constexpr float GAIT_DutyCeil    = 1.00f;  // 物理的な上限のみ（滞空相ゼロ = 常時接地）
		constexpr float GAIT_MinSpeedMps = 0.30f;  // これ未満は歩容を止める（立ち止まり）
		constexpr float GAIT_TuckDeg     = 26.f;   // 滞空中に脚を畳む角
		constexpr float GAIT_BodyBobM    = 0.10f;  // 滞空相の上下動（走りに見せる）

		// 不死鳥（v63a = 取込と骨の手続き制御の成立まで。役割は docs/62 起案まで実装しない）
		constexpr float PHX_FlapHz       = 2.2f;   // 羽ばたきの周期[Hz]
		constexpr float PHX_FlapDeg      = 34.f;   // 翼の振り角
		constexpr float PHX_BodySpanM    = 1.6f;
		// 🔴 v71 / docs/62 §2 不死鳥（監視鴉）= **光で所在を暴く**。ダメージ・デバフなし。
		constexpr float PHX_AltM         = 25.0f;  // 旋回高度（§2.2）
		constexpr float PHX_OrbitRM      = 18.0f;  // 召喚者まわりの旋回半径
		constexpr float PHX_OrbitDegPerS = 42.f;   // 旋回角速度
		constexpr float PHX_DurSec       = 20.0f;  // 持続（§2.2）
		constexpr float PHX_SeekRM       = 70.0f;  // 標的を探す半径
		constexpr float PHX_LoseRM       = 95.0f;  // 標的喪失（枝の終了条件）
		constexpr float PHX_SpotLm       = 42000.f;// 照射（実ライト。足元が明るくなる強さ）
		constexpr float PHX_SpotOuterDeg = 26.f;
		constexpr float PHX_SpotRM       = 42.0f;  // 減衰半径（25m 上空 → 地面まで届く）

		// ---- §2 セムテックス改（docs/60 §2）----
		constexpr float SMTX_RangeMul    = 2.0f;   // 投擲距離 ×2（高い放物線）
		constexpr float SMTX_ArcMul      = 1.7f;   // 弧の高さ（「弧が見える」= Ric 要件）
		constexpr float SMTX_FuseSec     = 1.0f;   // 着地後の導火（初期 1.0s）
		constexpr float SMTX_BlastMul    = 1.5f;   // 爆発範囲 ×1.5
		constexpr float SMTX_MarkLm      = 7000.f; // 🔴 着地点の予兆 = **実ライトで地面を照らす**
		constexpr float SMTX_MarkRM      = 6.0f;   //   （円盤デカール・幾何形は不可）
		constexpr float SMTX_MarkZM      = 5.0f;   //   投射原点
	}

	// ================= 🔴 v62-14（Ric 実走裁定）=================
	namespace V62P
	{
		// ---- §1 ガーディアン視線ライトの復活（v62-13 の**過剰適用の是正**）----
		//   🔴 v62-13 で私は裁定を広く取りすぎた。Ric の原意は
		//   「**三角錐の光条メッシュを消せ**」であって「**照射そのものを消せ**」ではない。
		//   実測でも視線 ON/OFF の床の輝度差は **+2.24（1.30x）**しかなく、
		//   「ステージ内の光源として機能している」とは言えなかった（= 不合格）。
		//   → **三角錐は絶対禁止のまま**（docs/13 §25z 不変）、**照射だけを強くする**。
		constexpr float GazeLmStage      = 120000.f; // 強度[lm]（v62-12 の 26,000 から大幅増）
		constexpr float GazeConeDeg      = 42.0f;    // 外周角[deg]（34 → 42 = 床を広く舐める）
		//   🔴 空気散乱は**上げない** — 上げると空中に光の形（錐）が出て §25z に抵触する。
		//     明るさは「当たった面」で稼ぐ（これが車のヘッドライトの文法そのもの）。
		constexpr float GazeVolScatterSoft = 0.18f;  // v62-13 の 0.22 より更に低い（形を出さない）
		//   接地の照り返し = スポットの内コーンを広げて足元を均一に明るくする
		constexpr float GazeInnerMul     = 0.72f;    // 内コーン比（0.55 → 0.72 = 芯を太く）

		// ---- §3 turfball の融合強化（縄張りの共犯関係・Ric 裁定）----
		//   同じ縄張り内で射出すると、既存の turfball に**吸収され**て強化個体になる。
		//   🔴 死の経路 = 執行のみ は不変。強化しても **HP は削らない**
		//     （押し出し・減速の既存の族に載せる = 新しい死因を作らない）。
		constexpr int32 FuseMaxStage     = 1;      // 融合の段数上限（初期 = 1 段 = 通常 → 強化のみ）
		constexpr float FuseRangeMul     = 1.0f;   // 吸収される距離 = 既存個体の StageRangeM × これ
		//   強化後に**追加される**攻撃（控えめから = Ric 指示）
		constexpr float FusedGuardRM     = 10.0f;  // 反撃半径[m]（通常 7m → 10m）

		// 🔴 v62-18 §2(a): 縄張り範囲の可視化（実ライトで床を照らす）。
		//   投射原点をボールより上に置き、真下向きの扇の接地円が**そのまま反撃半径**になる。
		//   ＝ **見た目 = 判定**（R-3）。半頂角は実行時に atan(R / 高さ) で解く。
		constexpr float RangeLightZM   = 7.0f;    // 投射原点の高さ[m]（ボールからの相対）
		constexpr float RangeLightLm   = 9000.f;  // 光量（床が読める程度・白飛びさせない）
		constexpr float RangeLightInner = 0.72f;  // 内コーン比（縁を少し立てて輪郭を読ませる）
		constexpr float FusedGuardKB     = 13.0f;  // 押し出し[m/s]（通常 9 → 13）
		constexpr float FusedGuardCd     = 1.2f;   // 反撃の間隔[s]（通常 1.6 → 1.2 = 手数が増える）
		constexpr float FusedSlow        = 0.70f;  // 減速倍率（通常 0.82 → 0.70 = 強い）
		constexpr float FusedSlowSec     = 1.6f;
		constexpr float FuseScaleMul     = 1.35f;  // 見た目の拡大（**2 つが 1 つになった**と読める）
		constexpr float FuseFlashSec     = 0.45f;  // 吸収の閃光（読み取りの合図）
	}

	// ================= 🔴 v62-13（Ric 実走裁定）=================
	namespace V62N
	{
		// §1 視線の車のヘッドライト化（光条コーン退役後の空気散乱）
		constexpr float GazeVolScatterSoft = 0.22f;
		// §2 注視カメラの付け替え（1 回目撤廃 → 2 回目 = 王本体の発現で寄る）
		constexpr float KingGaze2HoldSec = 3.2f;   // 保持[s]（🔴 v62-14 §4: 降下を追うので降臨 30s の
		                                           //   序盤を見せる長さへ。操作は凍結しない・入力で即キャンセル）
		constexpr float KingGaze2DistM   = 22.0f;  // 王からの距離[m]（**寄り** = 威容が画面を占める）
		//   🔴 16m は「見かけ 53° = 垂直画角(58.7°)の 90%」で余白が無く、実描画で**上下が見切れた**
		//     （Ric 裁定「見切れた胴体だけにならない」に反する）。22m = 40° = 垂直の 68% で全身が入る。
		//     ※ 水平 FOV 90° / 16:9 → 垂直 58.7°。差し渡し 16m からの幾何。
		constexpr float KingGaze2RiseM   = 0.0f;   // カメラの高さ足し[m]
		//   🔴 0 にした: +2m 上げると王が框の下へ押し出され、上下の見切れを悪化させていた。
		//     向きは王の中心を見る幾何算出なので、上げ無し = 王が框の中心に来る。
		constexpr float KingGaze2LerpSec = 0.45f;  // 寄る/戻るの補間（カットしない）
	}

	// ================= 🔴 v62-8 §4 ブースト中の段差停止の根治 =================
	//   Ric 実走: 「Shift ブースト中、小さな段差で必ず停止する」。
	//   🔴 Ric の指示どおり **計測 → 同定 → 根治** の順で扱う（推測で直さない）:
	//     計器 = [STEP-STOP]（接触の 0.25s 後の残速度を測る = 「止まった」を速度で定義する）
	//     リグ = xgear.BoostStepTest（0.1〜1.5m の階段へブーストで正面突入し、段高ごとに通過/停止を表にする）
	//   同定された 2 つの機構（どちらも**ブースト中にだけ**効くので「ブーストで悪化する」の指紋と一致）:
	//     ① 正面必登の下限 `RiseM > 0.05f`
	//        … 接触高が 5cm 未満の**最も小さい段**が必登の保護から**外れる**。
	//     ② 地形カロム（v50.3 で全静的物へ拡大）の**正面反射**
	//        … 鏡面反射 NewH = Vt + N·Vn は、正面（Vt≈0）では**速度がそのまま逆向き**になる。
	//        擦過では「受け流し」だが、正面では「跳ね返し」= 体感は急停止（むしろ後退）。
	//        非ブースト時はこの枝に入らない（速度ゲート）ので、**ブーストの方が悪い**が成立する。
	namespace V62S
	{
		constexpr float StopSampleSec = 0.25f;  // 接触から残速度を測るまでの時間[s]
		constexpr float StopLossK     = 0.55f;  // 残速度がこの倍率未満なら「止まった」とみなす
		constexpr float StopAbsMps    = 4.0f;   // または残速度がこれ未満なら「止まった」[m/s]
		constexpr float FrontalMinM   = -0.05f; // 正面必登の下限（① の是正。負まで許して 0 段差を拾う）
		constexpr float HeadOnDeg     = 35.0f;  // これ以内の進入角を「正面」とする（V51::FrontalDeg と同値）
		// 階段リグ（段高[m]）: 実走で問題になる帯を跨ぐ。表は [STEP-TEST] が出す
		constexpr float TestStepsM[7] = {0.10f, 0.20f, 0.30f, 0.50f, 0.80f, 1.10f, 1.50f};
		constexpr float TestSpacingM  = 26.0f;  // 段の間隔[m]（ブーストの再加速に足りる距離）
		constexpr float TestFirstAtM  = 40.0f;  // 1 段目までの助走[m]
	}

	// ================= 🔴 v62-8 §3 ワールドライティングの再設計「絶対監視者」=================
	//   Ric 裁定: 蛍光色の壁と**月（太陽）相当のワールドライト**を削除し、
	//   **光源をガーディアンの視線ライトに集約**して「常に見られている」をステージの光で語る。
	//   🔴 必須条項: 削除後も **王・PE・自機が全時間帯で読める**こと（暗くて見えないのは不可）。
	//
	//   実装の骨: ①方向のある光（太陽）を 0 にする ②方向のない環境光（SkyLight）は
	//   **可読性の床として残す**（これは「月」ではない = 光源として画面に写らない）
	//   ③ガーディアンの視線を**実スポット + 光条コーン**へ戻す（デカールは「どこから照らされて
	//   いるか」を語れず、かつ地面に貼る平たい発光面 = docs/13 §25 に抵触する）。
	namespace V62L
	{
		// 視線スポット（眼から出る実ライト）。v49 の EyeLm より強く・遠くへ。
		constexpr float GazeLm         = 46000.f;  // 強度[lm]（v49 EyeLm の強化版・唯一の方向光なので強い）
		constexpr float GazeReachMul   = 1.35f;    // 到達 = AggroR × これ（照らす範囲 > 判定範囲 = 予告）
		constexpr float GazeVolScatter = 2.2f;     // ボリューメトリック散乱（vol_fog ON 時のみ効く）
		// 光条コーン（M_XG_KingShaft を流用 = 加算・アンリット・両面。**立体**なので §25 適法）
		constexpr float BeamStrength   = 0.055f;   // 光条の濃さ（王の光条 0.085 より控えめ = 主張しすぎない）
		constexpr float BeamRadMul     = 1.00f;    // 光条の半径 = 到達 × tan(半角) × これ
		// 判定との構築的一致（R-3）: 照らす扇の角度は判定扇そのものを使う（GRD_RearHalfDeg）。
		// 到達だけ GazeReachMul 倍に広げる = 「光の中に入った = まだ捕まっていないが見られている」
		constexpr float LandmarkLm     = 1200.f;   // 装飾点光の減光後の強度[lm]（旧 4000 / [Q] 撤去可否）
	}

	// ================= 🔴 v62 §3 終盤の外縁封鎖（docs/58 §3・Ric 設計）=================
	//   4:00 出現 → 3 段縮小（各 20s・予告 5s）→ 5:00 最小固定 → §4 王の降臨。
	//   外側 = RPM 急減衰（失速→執行の既存導線）+ 王の視線に即捕捉されやすい = 場所が殺す文法。
	//   光の壁（紫・地面から立ち上がる薄い帯）。通過可能だが外側は死地（§2b.2）。
	namespace V62R
	{
		constexpr float RingStartSec   = 240.0f;  // 4:00 出現（統合巣完成と同時）
		constexpr float RingFixSec     = 300.0f;  // 5:00 最小固定 → 王の降臨
		constexpr float RingStartRM    = 108.0f;  // 出現半径（アリーナ外縁）
		constexpr float RingMinRM      = 36.0f;   // 最小半径（統合巣を包む程度）
		constexpr int32 RingStages     = 3;       // 3 段縮小
		constexpr float RingTelegraphS = 5.0f;    // 各段の縮小予告[s]（縮む前に壁が脈動）
		// 🔴 v62-5 §2（Ric 裁定・APEX 式ウォールカーテン）: 高い光のカーテン（縮小が遠くから読める・
		//   内外どちらからも壁として読める = C-3 backface 解消）。4:00 出現・3 段縮小追従・6:00 解除。
		constexpr float RingWallHM     = 42.0f;   // カーテンの高さ[m]（見上げ = 王の刻の仰角で読める）
		constexpr float RingRpmShockPS = 0.30f;   // 外側の RPM 急減衰（毎秒のショック量 = 失速へ押す）
		constexpr float RingWallGlowK  = 2.4f;    // カーテンの発光（紫〜桃・視認性最優先・新規ライト無し）
		// 🔴 v62-4 §2（Ric 裁定・物理封鎖）: 王の降臨(5:00)と同時に最小リングを**出られない**壁にする。
		//   4:00〜5:00 の縮小中は封鎖しない（出入り可・§2b.2 帰還可能性は維持）。帰還(6:00)で解除。
		constexpr float RingBlockMarginM = 1.5f;  // 判定厚（内縁からこの分内側へクランプ）
		constexpr float RingPushMps      = 18.0f; // 外側に居た機体を内へ押し込む速度[m/s]（CFG）
	}

	// ================= 🔴 v45 turf v2「狩場の私有化」（docs/45 §6 / docs/31 v5）=================
	namespace V45
	{
		constexpr float TurfOwnRiseMul   = 1.25f;  // 自分の縄張り内の捕獲 = 浮上 +25%（守りやすい狩場）
		constexpr float TurfTributeK     = 0.20f;  // みかじめ料 = 他人の捕獲完了の 20% が縄張り主へ（本人 80%）
		constexpr float TurfStageSec     = 50.f;   // 段階成長: 時間経過（50s ごと +1 相当）
		constexpr int32 TurfCapsPerStage = 2;      // 段階成長: 主の捕獲 2 回ごと +1 相当（単純式）
	}

	// ================= 🔴 v46 奪い合いの注入 + 計器較正（docs/46）=================
	namespace V46
	{
		// §3b-1 奪取マーク: バルーンを撃墜した者の優先権（撃墜→強奪が利益の動線。
		//   妨害への直接得点は依然なし = 既裁定と両立。権利は「撃った者」に付く = 蟲毒 原則1）
		constexpr float StealMarkSec   = 8.f;     // 奪取権の窓（この間に自分が捕獲 = +25%）
		constexpr float StealBonusMul  = 1.25f;   // マーク保持者の捕獲得点倍率
		// §3b-4 bot の奪取行動: 自分のマーク獲物への選好（獲物選定の重み乗算・小さいほど強）
		constexpr float BotStealBiasW  = 0.15f;
		// §3b-3 獲物警報: 自分のドローンのバルーンが撃たれたら音+HUD（守るか捨てるかの判断）
		constexpr float PreyAlarmSec   = 2.2f;
		// §1 隣（計器較正・実走ログ解明）: [ECON-APPROACH] の偽陽性 2 源を除外する
		//   ① respawn/臨時湧きの瞬間移動差分（実測 +11 m/s 級が平均を汚染）② 狩場の中立吸引
		constexpr float ApproachTeleportMps = 8.f;   // これ超の歩幅 = 瞬間移動とみなし標本除外
		// §3b-2 空の価値表示: 浮上中の潜在得点プレートの可視距離（「全員に見える」）
		constexpr float CargoPlateRangeM = 170.f;
	}

	// ================= 🔴 v44 狩場・生態・アイテム（docs/44）=================
	namespace V44
	{
		// §3-1 総数増補: respawn 間隔の一括短縮（母数 30 の稼働率を上げる。構成比は docs/43 表のまま）
		constexpr float MobRespawnMul     = 0.5f;
		// §3-2 埋まりゲート: 底面 − 接地の許容帯 [cm]（負 = 埋まり / 過大 = 浮き）
		constexpr float GroundBandLoCm    = -10.f;
		constexpr float GroundBandHiCm    = 60.f;
		// §2b 狩場イベント（HUNTING GROUND・中立・袋方式）
		constexpr float HuntNoticeSec     = 5.f;    // 予告（橙の告知光）
		constexpr float HuntDurSec        = 30.f;   // 集結の持続（25〜35 の中庸）
		constexpr int32 HuntTempSpawns    = 6;      // 臨時湧き数（終了後も残す = 掃除は捕獲）
		constexpr float HuntPullRM        = 70.f;   // 周辺 PE をこの半径から集める
		constexpr float HuntSpotRM        = 60.f;   // 候補スポット半径（中立リング上）
		// §6 アイテム（加速・ネット）
		constexpr float ItemBoostMul      = 1.15f;  // 加速 +15%（速度 pt 換算 +2 相当）
		constexpr float ItemBoostSec      = 20.f;
		constexpr int32 ItemNetLvAdd      = 1;      // ネット Lv +1（上限 3 は超えない）
		constexpr float ItemNetSec        = 20.f;
		constexpr int32 ItemMaxBoost      = 2;      // 同時湧き数（セムテックス 2 と同格）
		constexpr int32 ItemMaxNet        = 2;
		constexpr float ItemRespawnSec    = 50.f;   // セムテックスと同じ再湧き
	}

	// ================= v17 ゲーム UI（docs/16 §9 / 参考画像 assets/reference/ui/） =================
	// 🔴 **段階分けの境界**: ここは「意匠」の層。情報設計（何を出すか）は XGearHUD.cpp 側。
	//    参考画像に寄せる調整はこのブロックだけを触れば済むようにしてある。
	constexpr float UI_Margin        = 18.f;   // 画面端からの余白
	constexpr float UI_PanelAlpha    = 0.62f;  // パネル背景の不透明度（参考画像 = 暗い半透明）
	constexpr float UI_Chamfer       = 8.f;    // 角の面取り（参考画像の角ばった枠）
	constexpr float UI_LineAlpha     = 0.55f;  // 枠線の不透明度
	constexpr float UI_StatusW       = 248.f;  // 左上パネル幅
	constexpr float UI_BarH          = 8.f;    // HP / EN バーの高さ
	constexpr float UI_ValueW        = 86.f;   // 数値欄の幅（"1000 / 1000" が重ならない実測値）
	constexpr int32 UI_BladeSegs     = 6;      // 「BLADES 6/6」の刃アイコン列 → RPM ゲージの段数
	constexpr float UI_RadarR        = 92.f;   // レーダー半径（px）
	constexpr float UI_RadarRangeM   = 260.f;  // レーダーが写す実距離（半径 m）
	constexpr float UI_RankRows      = 3.f;    // 順位リストの上位表示数
	constexpr float UI_ActionSize    = 54.f;   // アクションアイコンの一辺
	constexpr float UI_ActionGap     = 8.f;
	// 色（既存の色言語を維持: 自機=青 / 敵=赤 / PE=橙 / Guardian=紫）
	constexpr uint8 UI_CyanR = 90,  UI_CyanG = 210, UI_CyanB = 255;   // 自機・枠・グロー
	constexpr uint8 UI_AmberR = 255, UI_AmberG = 205, UI_AmberB = 70; // EN（参考画像の黄）
	constexpr uint8 UI_WarnR = 255, UI_WarnG = 80,  UI_WarnB = 60;    // 危険・敵
	// 🔴 F-2 走行面の幾何（レーダーの「コースの形」用）。
	//    **単一真実源は `tools/ue/10_build_f2.py` の LOOP_A / LOOP_RC / LOOP_W（43〜46 行）**。
	//    C++ 側は描画のための写しなので、あちらを変えたらここも変える（起動ログに出して突合可能にしてある）。
	constexpr float F2_LoopA  = 120.f;   // 角丸正方形の内接半径（直線中心までの距離）
	constexpr float F2_LoopRc = 55.f;    // 角の半径
	constexpr float F2_LoopW  = 40.f;    // 本線幅
	constexpr float F2_ChordHalf = 120.f; // 弦の半長（原点を通る N-S / E-W）

	// ---- v31: 走路中心線の弧長パラメトライズ（遊撃の巡回経路 + 管轄被覆監査で使う）----
	// LaneOffsetM（GameMode の SDF）と同じ幾何の別表現。S=0 は東直線の南端 (A, -b)・反時計回り。
	inline float XGLoopPerimM()
	{
		return 4.f * (2.f * (F2_LoopA - F2_LoopRc)) + 2.f * PI * F2_LoopRc;   // ≈865.6m
	}
	inline FVector2D XGLoopPointM(float SM)   // 弧長 SM[m] → 中心線上の点 [m]（周回/負値は正規化）
	{
		const float b = F2_LoopA - F2_LoopRc;        // 直線半長 65
		const float SegL = 2.f * b;                  // 直線 1 本 130
		const float ArcL = 0.5f * PI * F2_LoopRc;    // 角 1 つ ≈86.4
		const float P = XGLoopPerimM();
		float S = FMath::Fmod(SM, P);
		if (S < 0.f)
		{
			S += P;
		}
		for (int32 Q = 0; Q < 4; ++Q)
		{
			if (S < SegL)
			{
				const float T = -b + S;
				if (Q == 0) { return FVector2D(F2_LoopA, T); }    // 東直線（+y へ）
				if (Q == 1) { return FVector2D(-T, F2_LoopA); }   // 北直線（−x へ）
				if (Q == 2) { return FVector2D(-F2_LoopA, -T); }  // 西直線（−y へ）
				return FVector2D(T, -F2_LoopA);                   // 南直線（+x へ）
			}
			S -= SegL;
			if (S < ArcL)
			{
				const float Th = FMath::DegreesToRadians(Q * 90.f) + (S / ArcL) * 0.5f * PI;
				const FVector2D C((Q == 0 || Q == 3) ? b : -b, (Q == 0 || Q == 1) ? b : -b);
				return C + FVector2D(FMath::Cos(Th), FMath::Sin(Th)) * F2_LoopRc;
			}
			S -= ArcL;
		}
		return FVector2D(F2_LoopA, 0.f);   // 到達しない（数値誤差の保険）
	}
	inline float XGLoopNearestSM(const FVector2D& PtM)   // 点 [m] → 最寄りの弧長 S[m]（粗→細の 2 段）
	{
		const float P = XGLoopPerimM();
		float BestS = 0.f, BestD = 1e18f;
		for (float S = 0.f; S < P; S += 4.f)
		{
			const float D = FVector2D::DistSquared(XGLoopPointM(S), PtM);
			if (D < BestD) { BestD = D; BestS = S; }
		}
		for (float S = BestS - 4.f; S <= BestS + 4.f; S += 0.5f)
		{
			const float D = FVector2D::DistSquared(XGLoopPointM(S), PtM);
			if (D < BestD) { BestD = D; BestS = S; }
		}
		return BestS;
	}

	constexpr float ANIM_EvalSec    = 0.25f;  // 速度連動モーションの再評価間隔
	// 不具合29: 速度比フィットのレート範囲。**下限は較正の上書きではなく保険**（0.35 は
	// 巡回時の正解 0.27 を上書きして 27% の滑りを残していた = 実測）
	constexpr float ANIM_RateMin    = 0.15f;
	constexpr float ANIM_RateMax    = 2.50f;
	// 接地足の world 速度がこれを超えたら「滑っている」（機体速度に対する比）
	constexpr float ANIM_SkateWarnK = 0.25f;
	// ---- 🔴 不具合28（v15.2）: 「動いて元の場所に戻る」を時系列で掴むための計測定数 ----
	constexpr float GRD_TraceSec    = 1.0f;   // [GRD追跡] を出す間隔（Ric 要求 = 毎秒）
	constexpr float GRD_MeshSnapM   = 1.0f;   // 山からこれ以上落ちたら「往復の折り返し」
	constexpr float GRD_MeshFoldMinSec = 0.30f; // 折り返しの最短間隔（1 回の巻き戻りを多重計上しない）
	// 移動クリップは in-place（その場歩き）でなければならない。1 ループの水平前進が体高の
	// この割合を超えたら**前進が焼き込まれている** = 見た目が滑って戻る（不具合28 の真因）
	constexpr float GRD_InPlaceMaxRatio = 0.08f;
	// ---- 不具合28 要求3: 巡回 v2「管轄を見回る」（xgear.GuardianPatrolV2 / 既定 OFF = 裁定待ち） ----
	constexpr float GRD_ProwlInnerK      = 0.35f;  // 目的地の内側（管轄半径に対する比）
	// v21.1: 0.90 → **0.98**。管轄 70m に対し**縁（68.6m）まで到達**する見回りにする
	//    （実測で巣距離 2〜58m 止まりだった = まだ余地があった）
	constexpr float GRD_ProwlOuterK      = 0.98f;  // 外側 = 管轄の縁まで
	constexpr float GRD_ProwlNestChance  = 0.25f;  // 巣へ戻る比率（「玉座に戻る」間 = territorial の読み）
	constexpr float GRD_ProwlArriveM     = 6.0f;   // 到着とみなす距離（12m 体なので半身ぶん）
	constexpr float GRD_ProwlPauseMinSec = 1.5f;   // 立ち止まって見渡す（緩急の「緩」）
	constexpr float GRD_ProwlPauseMaxSec = 3.5f;
	constexpr float GRD_ProwlLookDegPerSec = 22.f; // 見渡しの首振り速度（正対しない = 凝視と意味を分ける）
	// ---- v11 Guardian スケルタル化（命名規約は docs/24 §7。C++ はモーション名を持たない） ----
	inline const TCHAR* SkelAssetDir = TEXT("/Game/XGear/AI/");
	constexpr float GuardHeightM     = 12.0f;   // 個体の全高（docs/00 §5g.2 確定値）
	// ---- v10.1: Guardian プロシージャル歩行（硬直ホバーの卒業。参照 = target_play 6〜15s） ----
	constexpr float GND_GuardAccel     = 5.0f;   // m/s²（停止→移動の加減速カーブ = スナップ禁止）
	constexpr float GND_GuardTurnDeg   = 140.f;  // 旋回レート（°/s。即時スナップの置換）
	constexpr float GND_GuardTurnFirstDeg = 35.f; // これ超の方向差は「体を回してから進む」（速度 ×0.15）
	constexpr float GND_GuardShiftM    = 0.35f;  // 重心の左右移動（footfall リズム）
	constexpr float GRD_StepFxM        = 60.f;   // 足音の砂塵 VFX を出すプレイヤー距離
	constexpr float GRD_StepShakeM     = 40.f;   // 微カメラ振動のプレイヤー距離
	// v10.3: 機体の発光マスク MIC の在処（アセット側の材割当は UE5.7 で効かない実測 →
	// **コンポーネント側で差す**。11_reimport_gears が MI_GearMask4_<mesh名> を作る）
	// ⚠ UE5.7 の FString::Printf は checked format string（書式を変数で渡せない）→ 連結で組む
	inline const TCHAR* GearMaskMICDir    = TEXT("/Game/XGear/Materials/");
	inline const TCHAR* GearMaskMICPrefix = TEXT("MI_GearMask4_");
	inline const TCHAR* GearMaskMICSuffix = TEXT("");   // 実ファイル名 = MI_GearMask4_<KEY>（実測）
	// v10.3: **経路が実際に効くようになって初めて意味を持つ値**。A/B 実測（Mul 0 → 60 で自機域
	// 輝度 ×1.99・60 は白飛び）から実用域の 12 を既定に置く。最終値は Ric 実走で裁定
	constexpr float VIS_GearEmissiveMulDefault = 12.0f;
	// 機体ライト（サイリウム撤去 → 光源を動かす転換 = docs/16。全て影なし・半径 CFG）
	constexpr float VIS_MobLightLm     = 1500.f; // PE = 橙（v10.1: 2600 → 1500 = 内部発光へ移行）
	constexpr float VIS_MobLightRadM   = 6.f;    // 9 → 6
	constexpr float VIS_GuardLightLm   = 6000.f; // Guardian = 紫（9000 → 6000）
	constexpr float VIS_GuardLightRadM = 18.f;
	constexpr float VIS_PrismLightLm   = 900.f;  // v10.3: 3800 → 900（同上） // PRISM 基準機（v10.1: 6500 → 3800 = MID 発光が主役）
	// 新機体 conform（Transform のみ = docs/13 検品規律）: raw 全幅 0.978m → GM 帯 1.35m
	// 🔴 v124 / docs/66 §5.1: **新 2 機が小さい**（Ric 実走）の是正。
	//   容疑（docs/66 §5.1）は「conform が最長軸で正規化し、放射状の機体は
	//   最長軸が細い腕なので本体が小さく見える」だったが、**実測で外れた**:
	//
	//     既存 7 機の差し渡し（×1.5 後）= 2.04 / 2.32 / 2.40 / **2.67** / 2.75 / 2.94 / 2.94
	//     新 2 機                       = **1.51 / 1.51**（両方まったく同じ）
	//
	//   腕が細いのではなく、**新 2 機だけ別の寸法に conform されていた**
	//   （raw ≈1.0m。既存は raw 1.36〜1.96m で、PRISM だけ 0.978→1.35 の実測 conform）。
	//   両方が 1.51 でぴたり一致するのは偶然ではなく、**同じ取込み設定を共有した**しるし。
	//
	//   是正 = 既存 7 機の**差し渡しの中央値 2.67m** へ合わせる（1 つの倍率で足りる）:
	//     2.67 / 1.51 = **1.768**
	//   資産ごとに conform 寸法を持つのは既存の作法（KING 16m・冠持ち 6m・PRISM 1.35m）。
	constexpr float GEAR_NewConformMul = 1.768f;   // = 2.67m（既存 7 機の差し渡し中央値）/ 1.51m
	inline float GearMeshScaleMul(const FString& Key)
	{
		if (Key == TEXT("GM_PRISM_01")) { return 1.35f / 0.978f; }   // ≈1.380（実測 conform）
		// 🔴 v124: 新 2 機は raw ≈1.0m で取り込まれていた（既存帯の外）
		if (Key == TEXT("GEAR_08") || Key == TEXT("GEAR_09")) { return GEAR_NewConformMul; }
		return 1.f;
	}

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

	// ---- v26 音（docs/29 / 裁定 S1〜S3 = 2026-08-20 Ric）--------------------------
	// 🔴 S1「光 = 位置 / 音 = 状態」。定位は**弱く**（左右のみ・前後は付けない）= §4a。
	//    半径は WardenAggroRangeM(50) 〜 WardenAttackRangeM(7) を**線形**で結ぶ（§4a）。
	constexpr float AUD_PulseHzFar    = 0.8f;   // 管轄の縁での脈動レート[Hz]（遅い = まだ余裕がある）
	constexpr float AUD_PulseHzNear   = 3.2f;   // 攻撃範囲での脈動レート[Hz]（速い = もう届く）
	constexpr float AUD_ToneHzBase    = 52.f;   // 基音[Hz]（低い機械の駆動音。心音にしない）
	constexpr float AUD_ToneHzGaze    = 96.f;   // 凝視で張り付く高さ[Hz]（§4c「一定の高さに張り付く」）
	constexpr float AUD_StepToneHz    = 38.f;   // 足音の基音[Hz]（12m の質量 = 地面越しの低域）
	constexpr float AUD_StepLevel     = 0.55f;  // 足音の音量
	constexpr float AUD_StepAudibleM  = 45.f;   // 足音が届く距離[m]（脈動より広い = 存在の予告）
	// 🔴 v26 実測: Target は頻繁に張り替わるので 1:1 追従だと**音が明滅して情報にならない**
	//    （100s で 2 回・計 2 秒しか鳴らなかった）。狙われている「状態」を保持する。
	constexpr float AUD_PulseHoldSec  = 2.5f;   // Target 喪失後に脈動を保つ秒数
	constexpr float AUD_AttenRadiusM  = 60.f;   // 減衰半径[m]
	constexpr float AUD_AttenFalloffM = 55.f;   // 減衰の立ち上がり[m]

	// ---- v27（docs/18 §4.1b・§8b-2 / Ric 裁定 2026-08-20）--------------------------
	constexpr float DASH_ReactMinSec   = 0.10f;  // 較正リグ: 反応遅延の下限（決定論ハッシュで引く）
	constexpr float DASH_ReactMaxSec   = 0.40f;  // 同 上限。0.2s 超が「間に合わない帯」= §A.2 の較正対象
	constexpr float LOCK_ScreenConeDeg = 40.f;   // 画面中心からの取得円錐（§8b-2.1。カメラ前方基準）
	constexpr float LOCK_OccludeSec    = 1.5f;   // 遮蔽がこの秒数続いたら喪失（§8b-2.4）
	// 🔴 PE 専用の再判定間隔（§8b-2.2）。対人 ClashPairCooldown 1.8s は**不変**
	//    （連打を許すと挟撃・ハメが再燃 = docs/15 と同根。対人の間合いは蟲毒の読み合いとして保護）
	constexpr float PEClashCooldown    = 0.5f;

	// ---- v27 打ち上げ球 TURF_BALL（docs/31 §1.2。直値ゼロ = 全て CFG）--------------------
	// 🔴 接頭辞は TURF_（ORB_* は強化オーブが占有 = CLAUDE.md §4）。キーは xgear.TurfKey（既定 G）。
	constexpr float TURF_HeightM         = 2.0f;   // 機体上空（v30: 6.0→2.0 = registry 段階1 と同値。
	                                               //  stages 列の無い旧形式行の互換 fallback）
	constexpr float TURF_ArmSec          = 3.0f;   // Ric 目安 3 秒
	constexpr float TURF_RangeM          = 20.0f;
	constexpr float TURF_LifetimeSec     = 15.0f;  // ARMED 後
	constexpr float TURF_FireWindupSec   = 0.4f;
	constexpr float TURF_FireIntervalSec = 2.0f;
	constexpr float TURF_CDSec           = 10.0f;  // v49 §6: シールドポッドの CD（docs/49 表）
	// 🔴 v49 §6 転生（docs/49・docs/31 v6）: turf = 縄張り → **輸送護衛のシールドポッド**
	constexpr int32 TURF_ShieldHits      = 2;      // バルーン被弾を吸収する数（守りすぎない上限）
	constexpr float TURF_ShieldSec       = 12.f;   // 展開時間（撃ち切り or 時間切れ）
	constexpr float TURF_PodSeekMps      = 16.f;   // 吸着飛行速度（低伸 Glide の後）
	constexpr float TURF_EnergyCost      = 20.f;
	constexpr int32 TURF_MaxActive       = 1;      // 所有者あたり
	// v28 縄張り（docs/31 v2）: 段階上限。registry の stages が何段でもここで頭打ち（可変は将来枠）
	constexpr int32 TURF_MaxStage        = 3;
	// ---- v33 §1c 不具合36: 見た目の 3 光源（コア / PointLight / 外殻自発光）を CFG 化 ----
	// 診断 A/B は xgear.TurfCoreGlow / TurfLightI / TurfShellEmiss（-1 = この CFG 値を使う）。
	// 🔴 外殻は M_XGear_Crystal 系 MI（EmissiveIntensity 初期 5.0 = PE 用の発光既定）が
	//    そのまま乗っており、モデル表面が自分の発光で潰れる。判定確定後にここの既定を差し替える。
	constexpr float TURF_CoreGlowK       = 3.2f;   // 内部コアの発光係数（v29.1 実装値）
	constexpr float TURF_LightI          = 800.f;  // PointLight 強度（v29.1 実装値）
	constexpr float TURF_ShellEmissK     = -1.f;   // 外殻 EmissiveIntensity 上書き（-1 = 資産のまま触らない）
	// v33 §1 不具合36 実測: 出荷 uasset は 0.43m（glb の node scale 1.2 が取込で喪失 + ×0.5）で、
	// 0.45m コアが外殻を呑み「ただの光る球体」になっていた。資産は触らず（検品規律 = Transform のみ補正）
	// ランタイムで XY 最大差し渡しをこの規格へ正規化する。§1a ログが資産寸/ワールド寸を毎回検算。
	constexpr float TURF_BodySpanM       = 1.2f;
	// ---- v34 ブレードシュート BLADE_（docs/34 / Ric 案A。狩り=射撃 / 決闘=体当たり）----------
	// 弾倉 = RPM。乱射する者は自ら停まる（失速導線に自然接続 = 蟲毒 原則1 の射撃版）
	constexpr float SHOT_Mps         = 55.f;    // 弾速
	constexpr float SHOT_LifeSec     = 1.2f;    // 寿命（射程 ≈ 66m）
	constexpr float SHOT_FireSec     = 0.18f;   // 連射間隔（押しっぱなし可）
	constexpr float SHOT_HomingDegS  = 90.f;    // ロック中のみの緩誘導（上限 90°/s）
	constexpr float SHOT_RpmCost     = 0.035f;  // 1 発 = RPMn 3.5%（帯 3〜4%）
	constexpr float SHOT_Dmg         = 100.f;   // 小型(HP120)2 発 / 大型(HP400-500)4-5 発 目安
	constexpr float SHOT_LenM        = 0.9f;    // 弾体の統一規格（§1b conform 目標・uasset 実測で検算）
	// 🔴 v62 B-0（Ric 裁定）: 弾体 = エネルギー弾へ。飛行中の BLADE_01（結晶の刃）が「弾」と読めず
	//   結晶破片に見えた（幾何照合は正しかった = 意匠の問題）。発光する細長い流線弾（面取りなし）+ 短い曳光。
	//   自機色 tint・エミッシブのみ（新規ライト禁止・球体禁止法）。射程花火/機体差射程/弾倉は不変。
	constexpr float SHOT_EnergyLenM  = 0.9f;    // エネルギー弾の全長[m]（長軸 = SHOT_LenM 維持）
	constexpr float SHOT_EnergyDiaM  = 0.13f;   // 直径[m]（長軸比 0.9/0.13 ≈ 6.9 = 指定 6〜9 帯）
	constexpr float SHOT_EnergyGlowK = 4.2f;    // 発光の強さ（自機色 tint・新規ライト無し）
	constexpr float SHOT_TracerLenM  = 0.65f;   // 短い曳光[m]（0.4〜0.8 帯・弾の後方に減光して伸びる）
	constexpr float SHOT_TracerGlowK = 1.8f;    // 曳光の発光（弾より弱く = 尾を引く）
	constexpr float SHOT_HitRM       = 1.0f;    // 命中判定半径（m）。V1f 実測: 誘導弾の最接近が
	                                             // 0.60-0.68m に密集（旧 0.6 の直上で全弾棄却 = 掠り）。
	                                             // 刃の実寸 0.9m + z 残差を踏まえ 1.0 へ是正
	constexpr int32 SHOT_UiMax       = 12;      // HUD 残弾ゲージの刻み上限（表示のみ）
	// 失速圏の射出拒否は SentinelAggroThreshold(0.35) を単一真実源として参照（新閾値を作らない）
	// [F]-v34 揺らぎ: cost 3.5%（docs 帯 3〜4%）では受動回復（CruiseEff への緩和）と平衡し
	// RPMn ≈0.68 で安定 = 「乱射する者は自ら停まる」（docs/34 §2 の意図）が数値的に不成立だった
	// （V1 実測: 77 連射でも失速圏拒否 0）。帯を守ったまま意図を成立させるため、
	// **連射中はこの秒数だけ受動回復（緩和）を停止**する。0 で旧挙動（docs 字義 = 回復則そのまま）
	constexpr float SHOT_RegenLockSec = 0.45f;

	// ---- v29 改訂3: 乱切り = アタックラン（docs/18 §8b-3 / Ric「周回するのみ→攻撃に繋げたい」）----
	constexpr float ARUN_Sec           = 0.75f;  // 直線レールの長さ（帯 0.6〜0.9）
	constexpr float ARUN_MarginM       = 0.30f;  // ARun 中の接触マージン加算（すれ違い判定の保持相当）
	constexpr float ARUN_MarginVelK    = 0.030f; // + 相対速度 × これ（m/s → m。トンネリング対策の上乗せ）
	constexpr float ARUN_ReenterDeg    = 60.f;   // リグ: 再突入とみなす正対角
	constexpr float ARUN_RigRangeM     = 14.f;   // リグ: この距離内で自動 Burst

	// ---- v29 改訂5: 扉 = 開扉（destroyed ではなく opened / docs/30 §23）----
	constexpr float KING_GateAjarM     = 3.5f;   // 常に少し開いている（奥の目の光が漏れる = v19 の中央隙間を演出で吸収）
	constexpr float KING_GateOpenM     = 52.f;   // 開き切りの片側スライド量（幅 177m の 30%）
	constexpr float KING_GateOpenSec   = 3.5f;   // 開扉の所要
	// ---- v29 改訂4: 執行の閃光（「誰かが処刑された」が全員に伝わる）----
	constexpr float EXEC_FlashLm       = 2.0e7f;
	// 🔴 v30 不具合32（二分探索 F1/F0 = 閃光 ≈+1.0ms）: 500 → **180m**。
	//    500m はフィールド全域 = 閃光の 1.2s 間、全画素がこの光を評価していた。
	//    「フィールド全体への告知」は**白柱（60m メッシュ発光 = どこからでも見える）**が担う。
	//    閃光は執行現場の局所を焼く光へ（180m でも半場級）。語彙（白 = 死）は不変
	constexpr float EXEC_FlashRM       = 180.f;
	constexpr float EXEC_FlashSec      = 1.2f;
	constexpr float EXEC_ColumnHM      = 60.f;   // 白・太・短時間（turf の自機色・細い定常柱と差別化）
	constexpr float EXEC_ColumnSec     = 3.0f;

	// ════════════════════════════════════════════════════════════════════════════
	// 🔴 L-A（docs/80 = X-GEAR 憲法・参照動画の見え）+ Ric 裁定 2026-11-07「夕暮れ」（docs/80 §13.5）
	//   一斉適用（docs/80 §4）: 部品ごとに xgear.LA のビット（1 後処理 / 2 LUT / 4 床 / 8 材 / 16 挙動 / 32 VFX / 64 遠景と霧 / 128 空と太陽 / 256 コア）。
	//   🔴 ビットを切る = その部品の上書きをしない = L-A の前の見え（戻す = xgear.LA 0）。値はモード別（CC = 盤面 B〔キットの盤面〕/ PF = PRISMFALL）。
	//   盤面 A（XGear_CC_BasinA）には掛けない（本版の対象 = 盤面 B と F-2）。PRISMFALL の TITLE（凍結 §24）には掛けない。
	//   値 = docs/80 の推定から（微調整の往復はしない = Ric）。参照動画の実測（la_metrics）で「主色」は 210〜270°（青〜藍）に置き換えた。
	// ════════════════════════════════════════════════════════════════════════════
	namespace LA
	{
		constexpr int32 DefaultBits = 511;          // 全部
		namespace CC
		{
			// ── ビット 1 後処理（docs/80 §6）。露出は建てた値（18 = 手動 −1.4）に足す段数。夕暮れの太陽で測って決める
			constexpr float ExpEVDelta       = 0.f;
			constexpr float FilmSlope        = 0.84f;   // 0.80〜0.88
			constexpr float FilmToe          = 0.50f;   // 0.50〜0.60（🔴 確認部屋で暗い 10% を潰さない = 浅い側）
			constexpr float FilmShoulder     = 0.26f;   // 0.20〜0.30 = 明部を白に飛ばさず色を残す
			constexpr float FilmBlackClip    = 0.f;
			constexpr float FilmWhiteClip    = 0.04f;
			constexpr float Saturation       = 1.22f;   // 1.15〜1.30
			constexpr float Contrast         = 1.08f;   // 1.05〜1.15
			constexpr float ShadowGainR = 0.95f, ShadowGainG = 0.98f, ShadowGainB = 1.07f;   // 影を藍へ（Shadows の色温度を寒色へ）
			constexpr float HighlightSat     = 1.05f;   // 明部の彩度を保つ（≥ 1）
			constexpr float BloomIntensity   = 2.0f;    // 1.5〜3.0
			constexpr float BloomThreshold   = 0.8f;    // 0.5〜1.0 = 発光だけが広がる
			constexpr float BloomSizeScale   = 6.0f;    // 既定 4 = 大きく柔らかく
			constexpr float Bloom5Tint       = 0.55f;   // 大きい段を強める（既定 0.0961 × 4 程度）
			constexpr float Bloom6Tint       = 0.40f;
			constexpr float Vignette         = 0.25f;   // docs/80 0.3〜0.4 → 0.25（🔴 ラン 2: 周辺減光は画面の端 = 暗い 10% を下げる。0.35 → 0.25 で暗い東の p10 +1.7 = ラン 4 c1 / c2）
			constexpr float Fringe           = 0.08f;   // 色収差 0〜0.15（画面端）
			constexpr float MotionBlur       = 0.30f;   // 通常 0.3（加速時の 0.6 はビット 16）
			constexpr float SSRMaxRough      = 0.60f;   // SSR が映す粗さの上限（UE 既定 0.6・docs/80 §6.4 ≥ 0.35）。Lumen は全モードで切ってある = 反射は SSR
			constexpr float SSRIntensity     = 100.f;   // v201 の 30 を CC では 100 へ（docs/80 §6.4 Quality 100）
			// ── ビット 2 LUT（色の最後の仕上げ）。資産 = /Game/XGear/Look/T_LA_LUT_CC（data/look/LUT_CC_v1.png）
			constexpr float LutIntensity     = 0.8f;    // 0.6〜1.0
			// ── ビット 128 空と太陽（夕暮れ）: 9 時の方位のまま仰角を下げる。🔴 陣営の明るさの差 ±3%・逆光なし・暗い東の p10 ≥ 37 を測ってから決める
			//   逆光なし（C-2N ③「どちらの陣営の走行方向にも太陽が画面に入らない」）= 仰角 > 画面の上端（ピッチ −8°・水平 88° で +20.5°・揺れ 0.5°）。
			//   全経路 + 周回（両向き）で数えた（la/sun_route.py）: 22° まで 0% / 20° 以下は青・赤とも 16.8%（公平だが逆光あり）。
			constexpr float SunElevationDeg  = 22.f;    // 建てた値 32°
			constexpr float SunColorR = 1.0f, SunColorG = 0.64f, SunColorB = 0.42f;   // 線形（低い太陽の暖かい光・建てた値 1.0,0.82,0.73）
			constexpr float SunLuxMul        = 1.0f;    // 建てた値（10 lx）× これ
			constexpr float SkyLightMul      = 1.6f;    // 建てた値（2.5）× これ = 見える空を暗くした分の環境光を地面へ返す（ラン 5a c5）
			constexpr float SkyExpEV         = 0.85f;   // 夕暮れの太陽の露出の補い（段・建てた値 −1.4 に足す）。🔴 ラン 2: 0 → 暗い東の p10 27・0.5 → 34・0.8 → 37.7 / 36.9
			constexpr float SkyTintR = 0.92f, SkyTintG = 0.86f, SkyTintB = 1.10f;    // 空の明るさ（建てた値 1.7 の灰色）× これ = 菫へ寄せる（東へ向かって暗い藍）
			constexpr float SkyLumMul        = 0.45f;   // 見える空の明るさ × これ（夕暮れ = 暗く）。下げると空の光のキャプチャも暗くなる = SkyLightMul で地面を保つ。
			                                            // 🔴 決め方（ラン 5a の前に決めた規則）= 暗い東 d3m / d3mR の p10 ≥ 37 を保つ一番暗い空: c4 0.7 → p10 41.6 / 40.7・c5 0.45 → 42.4 / 41.5 = c5
			constexpr float MieScaleMul      = 2.0f;    // ミー散乱（靄）× これ = 西の低い太陽のまわりの暖かい暈を広げる
			constexpr float MieAnisotropy    = 0.85f;   // 前方の山の鋭さ（建てた値 = UE 既定 0.8）
			constexpr float MieTintR = 0.66f, MieTintG = 0.56f, MieTintB = 0.46f;    // ミー散乱の色（UE 既定 0.577 の灰色 → 暖色）
			// ── ビット 64 遠景と霧: 菫の靄・遠いほど明るい（docs/80 §10）+ 太陽の側（西）の暖かい散乱
			constexpr float FogDensityMul    = 1.5f;
			constexpr float FogColorR = 0.62f, FogColorG = 0.50f, FogColorB = 0.95f;  // 線形（菫・輝度 0.56 = 建てた値 0.6,0.57,0.8 の 0.59 と同じ = 明るい霧の中に暗い形 = docs/80 §10）。
			                                                                          // 🔴 ラン 1: 輝度 0.39 の暗い霧は暗い東の p10 を −4 下げた（遠くを持ち上げていた靄が暗くなった）
			constexpr float FogDirR = 0.90f, FogDirG = 0.55f, FogDirB = 0.32f;        // 太陽の方の散乱（線形・暖色）
			constexpr float FogDirExponent   = 6.f;
			constexpr float FogStartM        = -1.f;    // -1 = 建てた値（80m）のまま = 近景は霧を掛けない
			// ── ビット 4 床 の続き（L-A §1 = 台帳 C-168 = 濡れた床に 22° の太陽の白い照り返し）。🔴 既定 = 合格した見え（ラン 7 で測ってから決める）
			constexpr float SunSpecular      = 0.15f;   // 太陽の SpecularScale × これ（床のビットが入っているとき）。🔴 ラン 10: 走る面の照り返し（白い塊 / 白い面積）
			                                            //   1.0 = 118 / 11,569px → 0.3 = 31 / 3,842 → 0.15 = 18 / 1,709 → 0.08 = 21 / 1,640（0.15 で頭打ち = 残り 15% は太陽でない）。
			                                            //   事前の規則（① 10% 以下・② 幅の内）を満たす候補は無かった = 頭打ちの 0.15 を事後に選んだ（REPORT_LA §10）。戻す = xgear.LAParam SunSpec=1
			constexpr float FloorRoughLo     = 0.08f;   // 濡れた斑の粗さの下限（MPC_XGearCCKit.LAFloorRoughLo）
			constexpr float FloorRoughHi     = 0.25f;   // 上限
			constexpr float FloorSunCut      = 1.0f;    // 床の材の中で太陽の鏡の向きの円錐（35° → 12°）だけ specular × これ（1 = 合格した見え・MPC LAFloorSunCut）
			                                            // 🔴 ラン 9: ×0.25 / ×0.1 は効かない（125 → 109 / 141 = 揺らぎの内）= 材の側の specular は浅い角度の照り返しに届かない（読み = フレネル）
			// ── ビット 256 コア: 見せ方（0 = 不透明 + 縁 + 内側の光 = 案 b / 1 = 本物の半透明 = 案 a′）。xgear.CCCoreLook が既定（-1）のときだけ効く
			constexpr int32 CoreLook         = 0;   // 🔴 ラン 5a: (a′) 半透明は白飛び 36〜65%（目安 ≤ 20%）= 白い塊 → (b) を作り直す（下の 3 つ）
			constexpr float CoreBodyK        = 0.5f;  // 面の土台（一様に光る分）× これ = 面の明暗を深く（暗い面が透けて見える芯を引き立てる）
			constexpr float CoreRimK         = 1.3f;  // 縁の光（フレネル）× これ
			constexpr float CoreHeartK       = 1.35f; // 芯の光の柱 × これ = 内側から光る
			// ── ビット 16 挙動（docs/80 §8・見た目だけ = 当たりの箱・カメラの基底は不変）。🔴 画角は広げない（夕暮れの太陽 22° と画面の上端 +20.5° の余白 1.5° = 広げると逆光）
			constexpr float MotionBlurTurbo  = 0.6f;    // 速さの割合 1 で 0.6（通常 0.3）
			constexpr float MotionLagSec     = 0.2f;    // 傾き・機首の遅れ（0.15〜0.25s）
			constexpr float RollPerYawRate   = 0.22f;   // 旋回の角速度 °/s × これ = 傾き °（右へ曲がる = 右へ傾く）
			constexpr float RollMaxDeg       = 22.f;    // 20〜30°
			constexpr float PitchPerAccel    = 1.0f;    // 加速度 m/s² × これ = 機首 °（加速 = 沈む）
			constexpr float PitchAccelMaxDeg = 5.f;     // 加速で −3〜−6°
			constexpr float PitchDecelMaxDeg = 3.f;     // 減速で +3°
			constexpr float BobAmpM          = 0.045f;  // 上下の揺れ 0.03〜0.06m
			constexpr float BobSpeedDamp     = 0.6f;    // 速さの割合 1 で振幅 × (1 − これ)
			constexpr float BobHz            = 1.5f;    // 1.2〜1.8Hz
			constexpr float ShakeDeg         = 0.5f;    // カメラの微小な揺れ（4〜8Hz・速さの割合 0.6 → 1 で 0 → これ）
			constexpr float EngineGlowIdle   = 0.8f;    // 足元の灯（エンジンの光）: スロットル 0 で × これ
			constexpr float EngineGlowFull   = 1.3f;    //   スロットル 1 で × これ
			// ── ビット 32 VFX（docs/80 §9・§2 で法は解除済み）: 光の尾（エンジン = 左右 2 本）+ 床の筋。色 = チーム色
			constexpr float TrailLifeSec     = 0.4f;    // 尾の長さ = 速さ × 0.4s（0.3〜0.5s）
			constexpr float TrailWidthM      = 0.22f;
			constexpr float TrailHeightM     = 0.55f;   // 床から
			constexpr float TrailSideK       = 0.30f;   // 左右のずれ = 船幅 × これ
			constexpr float TrailEmis        = 6.f;
			constexpr float TrailAlpha       = 0.85f;
			constexpr float TrailMinSpeed    = 3.f;     // m/s（止まっている機体に尾は無い）
			constexpr float StreakLifeSec    = 0.5f;
			constexpr float StreakWidthK     = 0.45f;   // 床の筋の幅 = 船幅 × これ
			constexpr float StreakEmis       = 2.5f;
			constexpr float StreakAlpha      = 0.55f;
		}
		namespace PF
		{
			// 🔴 PRISMFALL の F-2 は今の暗さのまま（Ric 2026-11-07）= 露出・トーンカーブは v201 のまま。仕組み（色付きの大きなブルーム・主色・映り込み・LUT）だけ
			constexpr float Saturation       = 1.12f;
			constexpr float BloomIntensity   = -1.f;    // -1 = 建てた値のまま（強さは変えず、大きさと色だけ）
			constexpr float BloomSizeScale   = 5.5f;
			constexpr float Bloom5Tint       = 0.45f;
			constexpr float Bloom6Tint       = 0.30f;
			constexpr float Vignette         = 0.25f;
			constexpr float LutIntensity     = 0.6f;
			// ビット 32 VFX（PRISMFALL の値）: 回転体の機体 = 進む向きの後ろに光の尾 1 本 + 床の筋。控えめ（自機の光の言語 = 前照灯・識別色を食わない）
			constexpr float TrailLifeSec     = 0.35f;
			constexpr float TrailWidthM      = 0.16f;
			constexpr float TrailHeightM     = 0.30f;
			constexpr float TrailBackM       = 0.55f;
			constexpr float TrailEmis        = 3.f;
			constexpr float TrailAlpha       = 0.7f;
			constexpr float TrailMinSpeed    = 4.f;
			constexpr float StreakLifeSec    = 0.45f;
			constexpr float StreakWidthM     = 0.7f;
			constexpr float StreakEmis       = 1.6f;
			constexpr float StreakAlpha      = 0.45f;
		}
	}
	// 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14）: 引き算の運用 = 軽くするための描画の設定（全モード・xgear.LC のビット）。SSAO と影は残す。
	//    測った数（REPORT_LC_0 §4）: 盤面 B の GPU = TSR の質 2 −1.22ms・モーションブラー無し −0.44ms・合わせて −1.61ms（最低 fps 81〜87 → 100）/ PRISMFALL の GPU = 質 2 −1.55ms。
	//    🔴 LB の前に置く（tools/xgear_cc_freeze.py の設定の読み手は LB の名前空間の頭から後ろを読む = ここを巻き込まない。この注に名前空間の綴りを書かない）
	namespace LC
	{
		constexpr int32 DefaultBits = 1 + 2;        // = 3（1 = TSR の質 2 / 2 = モーションブラー無し）。xgear.LC 0 = L-C の前
		constexpr int32 AAQuality = 2;              // ビット 1: sg.AntiAliasingQuality（前 = 3 = 起動のときの値）
		constexpr int32 MotionBlurQuality = 0;      // ビット 2: r.MotionBlurQuality（前 = 4 = 起動のときの値）
	}
	// ════════════════════════════════════════════════════════════════════════════
	// 🔴 L-B（docs/82 = X-GEAR 全体の描画と質感の再設計）段 1 = 盤面 B。部品ごとに xgear.LB のビット
	//   （1 光の釣り合い / 2 影 / 4 大気 / 8 空の層 / 16 床 v2 / 32 発光 / 64 結晶 v2）。切る = L-B の前の見え（xgear.LB 0 = C-2N-G）。
	//   値は段 1 の中で「決め方の規則」（docs/82 §4.3）に従って測って決めた物。振る = xgear.LBParam "名前=値"。
	// ════════════════════════════════════════════════════════════════════════════
	namespace LB
	{
		constexpr int32 Stage1Bits = 1 + 2 + 4 + 8 + 16 + 32 + 64;    // = 127（段 1 の全部品）= xgear.LB 127 で「段 1 だけの見え」
		constexpr int32 StageCBits = 8192 + 16384;                      // 🔴 L-C 段 C（Ric 2026-11-15）: 8192 近い台地の資産（CC_MESA_01・03・04）/ 16384 遮蔽の混ぜ（10B + CC_WALL_FLUSH_01・03）
		constexpr int32 FieldBits = 32768;                              // 🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ③）: 32768 結晶の根元の荒い岩（四角い台の箱の代わり + 雲の中から生える群れの根元）= 切ると前の見え
		constexpr int32 DefaultBits = Stage1Bits + 128 + 256 + 512 + 1024 + 2048 + 4096 + StageCBits + FieldBits;   // = 65535（β の盤面の改良の前 = xgear.LB 32767・L-B を閉じたときの見え = xgear.LB 8191）  // 段 2: 128 触れる部品 / 256 触れない構造 / 512 資産の上の層 / 1024 台地と縁 / 2048 密度（結晶の母岩）/ 4096 ハローと広場
		// 🔴 段 3 の前半（Ric 2026-11-13）: PRISMFALL（F-2）へ写す仕組みの値（モード別）。F-2 は今の暗さのまま = 光の釣り合い・影・大気・空（1・2・4・8）は写さない
		namespace PF
		{
			constexpr float Floor            = 1.f;     // ビット 16: 走路の石の肌理（不揃いの敷石の目地・石ごとの明暗・粗さの斑）の量。0 = 前の単色の材と同じ
			constexpr float Pool             = 1.f;     // ビット 32: 縁の発光の線から床へ落ちる色の溜まりの量。0 = 無し
		}
		namespace CC
		{
			// ── ビット 1 光の釣り合い（🔴 Ric 2026-11-12・docs/80 §13.9 = LB0_2_light_sweep.jpg の左から 2 列目）。太陽の色は今の色のまま（変えない）
			constexpr float SunLux           = 40.f;
			constexpr float SkyLight         = 1.6f;
			constexpr float ExposureEV       = -0.75f;
			// ── ビット 2 影: 距離場の陰（盤面の類の形を距離場の照明へ + r.DistanceFieldAO 1）+ VSM（r.Shadow.Virtual.Enable 1）+ 太陽の接地の陰
			constexpr float ContactShadow    = 0.02f;
			constexpr float AOMin            = 0.45f;   // 空の光の遮蔽の下限（距離場の陰の黒い斑を黒くつぶさない）
			constexpr float FloorGrain       = 1.6f;    // 床 v2 の石の肌理（斑・粒・目地の汚れ・摩耗）の量
			// ── ビット 4 大気（🔴 Ric 2026-11-12 19:09・docs/80 §13.11 = 霧を上げて柱・橋脚の根元と切り口を隠す）
			//    雲の層 v2 = 18 が置いた 3 枚（上面 −9.3 / −8.7 / −8.1m）。MistDz = 3 枚をまとめて上げ下げする量 m（走れる面のいちばん低い所 = 闘技場の床 −5.9m）
			constexpr float MistDz           = 0.f;
			//    高さの霧の帯（霧の第 2 層）= 密度・減衰（18 = 0.8m で 1/e）・基準の高さ m。柱が下へ向かって霞む（「霧の中から立っている」）。闘技場の床（基準 +2.7m）では 3% 以下
			constexpr float FogBandD         = 0.30f;
			constexpr float FogBandFall      = 18.f;
			constexpr float FogBandZ         = -8.6f;
			constexpr float ShaftK           = 0.f;     // 太陽の光芒（画面の空間・0 = 無し）
			// ── ビット 8 空の層（星・太陽の暈・高い雲の筋・霞の筋）= 材（18 の LB_SKY_HLSL）が MPC から読む
			constexpr float SkyK             = 1.f;
			constexpr float Cirrus           = 1.f;
			constexpr float StarK            = 1.f;
			// ── ビット 16 床 v2: 水たまりの閾値（面積 3 割 = 18 の LB_PUDDLE_THR と同じ値）
			constexpr float PuddleThr        = 0.5884f;
			constexpr float FloorGain        = 1.20f;   // 床 v2 の明るさの補い（暗い東の下限への床の寄与を 0 以上へ）
			constexpr float WetDark          = 0.86f;   // 濡れた石の暗さ
			// ── ビット 32 発光: 線・輪・印の芯の倍率 / ブルームの閾値（−1 = L-A の値のまま）/ コアの染める灯の倍率
			constexpr float LineK            = 1.3f;     // 🔴 2.5 → 1.5: 白い芯の面積 2.0% → 1.3%（決まり ≤ 1.5%）・環 ÷ 芯は 0.44 → 0.46 でほぼ同じ（h2・h3）
			constexpr float BloomThreshold   = -1.f;
			constexpr float BloomIntensity   = -1.f;
			constexpr float CoreLightK       = 2.5f;    // round 2 (E): rings / core should tint the columns and floor more
			// ── ビット 64 結晶の根の灯の倍率
			constexpr float RootLightK       = 1.6f;
			// C-2P: ring-shaped core (hollow crystal crown) = heart light (state colour) spread from the ring's mid circle. Reach radius m / strength multiplier
			//   Single source for reach / strength (the material defaults baked by 18 are always overridden when the material has HeartMid).
			//   Chosen by sweep (REPORT_C2P_1): state readability from the 4 outer-ring points (L-A rule, machine-less frames) column 73% -> K1.0 R10 81% -> K2.0 R18 89% -> K3.0 R30 90% (min of N/B/R);
			//   white share (L* > 95) of the core 0.17% -> 0.18% -> 0.25% -> 2.55%. K2.0 R18 = best readability before the core starts to wash out.
			constexpr float GemHeartR        = 18.f;
			constexpr float GemHeartK        = 2.0f;
			// ── 🔴 夜（Ric 2026-11-26・docs/80 §13.21「試合中盤から終盤にかけて夕暮れ→夜・夜は真っ暗ではなく星明かり」）。
			//    夜の係数 n（0 = 今の夕暮れ・1 = 星明かりの夜）= サーバーが配る試合の時計（AXGearCCGameState::Elapsed）の関数 = 全員が同じ明るさ。見えだけ（当たり・bot・試合の結果は読まない）。
			//    切る = xgear.CCNight 0（今の夕暮れのまま）/ 時刻を固定 = xgear.CCNightT <秒>（8:00 の試合の秒・0 = 夕暮れ・300 = 夜）/ 値を振る = xgear.LBParam "Ng<名前>=<値>"
			//    太陽の向きは変えない（影を動かさない = 軽い）。太陽は「星明かりの鍵の光」へ（暗く・青白く）・空の光（実時間の写し）は太陽と一緒に暗くなる分を強さで補う。Lumen・VSM は足さない
			namespace NG
			{
				constexpr float StdEndgameSec = 300.f;   // 固定の口の秒の物差し = 8:00 の試合の終盤の始まり（5:00）
				constexpr float StartK = 0.533f;         // 暗くなり始め = 終盤の始まり × この値（8:00 の試合 = 2:40）
				constexpr float EndK = 1.0f;             // 夜になり切る = 終盤の始まり（5:00）。延長もそのまま夜
				constexpr float SunLux = 2.0f;           // 夜の鍵の光 lx（夕暮れ = 40）。nsweep1 = 6 lx では空と床が青く明るいまま（青い光は空で強く散る）
				constexpr float SunR = 0.78f, SunG = 0.80f, SunB = 1.00f;   // 鍵の光の色（線形・青白い）
				constexpr float SkyInt = 6.2f;           // 空の光の強さ（夕暮れ = 1.6。写しが暗くなる分を補う）
				constexpr float SkyR = 1.00f, SkyG = 0.82f, SkyB = 0.76f;   // 空の光の色の掛け（線形）。ntime1 = 写しは青い空だけ = 床が青く飽和（道 R ÷ B 0.50）→ 菫の藍へ寄せる（チームの青と赤を紛れさせない）
				constexpr float SkyLumK = 1.0f;          // 大気の空の明るさの倍率（夜）
				constexpr float SkyLumR = 1.0f, SkyLumG = 1.0f, SkyLumB = 1.0f;   // 大気の空の色の掛け（夜・空の光の写しと床の映りの色）
				constexpr float MieK = 0.25f;            // 太陽のまわりの暈（ミー散乱）の残り
				constexpr float FogR = 0.060f, FogG = 0.066f, FogB = 0.150f;        // 霧の色（夜 = 濃い藍）
				constexpr float FogDirR = 0.55f, FogDirG = 0.24f, FogDirB = 0.13f;  // 霧の太陽の側（夜 = 残照の橙）
				constexpr float CSeaLitR = 0.34f, CSeaLitG = 0.36f, CSeaLitB = 0.62f, CSeaLitK = 0.50f;        // 雲海の明るい側（夜 = 星明かりの青）
				constexpr float CSeaShadeR = 0.16f, CSeaShadeG = 0.17f, CSeaShadeB = 0.36f, CSeaShadeK = 0.50f; // 雲海の暗い側
				constexpr float StarAt = 0.40f;          // 星が出始める夜の係数（ここから 1 へ）
				constexpr float StarK = 1.6f;            // 夜の星の明るさの倍率
				constexpr float Afterglow = 1.0f;        // 地平の残照の強さ（夕日の側）
				constexpr float AfterRes = 0.75f;        // 夜になり切ったときに残る残照（× Afterglow）
				constexpr float Milky = 1.0f;            // 天の川
				constexpr float GradK = 1.0f;            // 夜の空の色の尺
				constexpr float Teal = 0.8f;             // 夕日の側の青緑の量
				constexpr float CirrusK = 0.55f;         // 高い雲の残り
				constexpr float Sparkle = 1.0f;          // きらめく星
				constexpr float EmisK = 1.0f;            // 発光の尺（線・輪・印）の夜の倍率。🔴 0.75 にしたら白い輪が後ろの結晶に紛れた（読みやすさ R5: ngB の MARK ΔE 28.5 → 19.9 = 0.70 倍）・白飛びは夜の方が少ない（R7）= 落とさない
				constexpr float GemGainK = 0.55f;        // 結晶 v2 の尺の夜の倍率（結晶は自分で光る = 夜に白く飛ばない）
				constexpr float EV = 0.f;                // 露出の足し（段・夜）。0 = 動かさない（弾と VFX は発光の尺の外 = 上げると発光だけ飛ぶ）
				constexpr float LampOn0 = 0.22f, LampOn1 = 0.55f;   // ランタン（段 2）が点き始める / 点き切る夜の係数（8:00 の試合 = 3:21 → 3:54）
				constexpr float CoreLightK = 0.45f;      // コアを染める灯の夜の倍率（夜は周りが暗い = 同じ強さだと床が状態の色に染まり切る）
				constexpr float RootLightK = 0.80f;      // 結晶の根の灯の夜の倍率
				constexpr float LampK = 0.50f;           // ランタンの珠の発光の尺（材の式 × これ）。ntime2 = 1.0 では珠が白っぽい黄に飛ぶ → 琥珀に見える強さへ
			}
			// ── β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o）。xgear.CCBoardV2 のビットで入切・値は xgear.LBParam <名前>=<値> で動かせる（同じランの A/B）
			//    雲海（18 の CSEA_HLSL が MPC から読む）: うねりの周期の倍率・太陽の側の陰影・流れ m/s・細かい模様 / 明るい側（頂）と暗い側（谷）の色と倍率
			constexpr float CSeaScale        = 1.0f;
			constexpr float CSeaRelief       = 12.0f;
			constexpr float CSeaDrift        = 1.6f;
			constexpr float CSeaDetail       = 1.0f;
			constexpr float CSeaLitR         = 1.02f;
			constexpr float CSeaLitG         = 0.88f;
			constexpr float CSeaLitB         = 0.92f;
			constexpr float CSeaLitK         = 1.5f;
			constexpr float CSeaShadeR       = 0.50f;
			constexpr float CSeaShadeG       = 0.46f;
			constexpr float CSeaShadeB       = 0.72f;
			constexpr float CSeaShadeK       = 1.0f;
			//    根元を雲へ溶かす（台地・渓谷・山）: 雲の頂 z m・溶ける高さ m・うねりのむら m・量
			constexpr float CSeaRootZ        = -46.f;
			constexpr float CSeaRootH        = 30.f;
			constexpr float CSeaRootN        = 16.f;
			constexpr float CSeaRootK        = 1.f;
			//    遠景の山の影絵の色（暗い菫）と倍率
			constexpr float RidgeR           = 0.150f;
			constexpr float RidgeG           = 0.125f;
			constexpr float RidgeB           = 0.250f;
			constexpr float RidgeK           = 1.f;
			//    p248（Ric 2026-11-23「遠くて小さくて暗い」）: 遠い山塊（R1〜R3）を盤面の原点から外へ（距離の倍率）・低く（雲の高さ RidgeFarZc m を軸にした高さの倍率）。
			//    暗さ = 類ごとの明るさの倍率（R1 は 1）。距離の倍率の上限 = 2.1（R3 の外の縁 6,500 m × 2.1 = 13,650 m < 雲の円盤 14,000 m）。切る = xgear.CCRidgeFar 0
			constexpr float RidgeFarR        = 1.9f;
			constexpr float RidgeFarZ        = 0.8f;
			constexpr float RidgeFarZ1       = 1.0f;     // R1（いちばん近い山塊）だけに掛ける高さの倍率
			constexpr float RidgeFarZc       = -60.f;
			constexpr float RidgeFarFade     = 140.f;    // p248c: 雲の頂から上へ、この高さ m かけて不透明度 0 → 1（根元が霞から立ち上がる）
			constexpr float RidgeFarG1       = 1.50f;    // p248b: 遠くへ下げた版は霧を掛けない材 = 類ごとの明るさの倍率がそのまま暗さを決める（R1・R2・R3）
			constexpr float RidgeFarOp       = 1.00f;    //        不透明度（1 = 影絵そのまま / 下げると後ろの空が透ける）
			constexpr float RidgeFarG2       = 1.90f;
			constexpr float RidgeFarG3       = 2.40f;
			constexpr float RidgeNearG2      = 1.35f;    // 前の置き方の倍率（18 の RIDGE_SIL_GAIN と同じ値）
			constexpr float RidgeNearG3      = 1.75f;
			//    🔴 β 盤面の改良（Ric 2026-11-25・docs/80 13.20 ④「フィールドの外の中距離の巨大な岩 = 今の大きさと近さがよくない」）: 近い台地（資産 CC_MESA_01〜04 の 20 か所・520〜1,418 m）を
			//    盤面の原点から外へ（距離の倍率 MesaFarR）・大きさの倍率 MesaFarS（雲の高さ MesaFarZc m を軸 = 雲の上に出る割合は前と同じ）。渓谷は動かさない（13.17 の「左手の中間の距離」）。
			//    切る = xgear.CCMesaFar 0（前の置き方）。候補を振る = xgear.LBParam "MesaFarR=…:MesaFarS=…"
			//    🔴 Ric 2026-11-25 夜（docs/80 13.20 の判定）: 案 2 = 距離 × 2.8・大きさそのまま（「案 1 の距離だとまだ近い。もし違う場合でも遠くして」）。前の案 1 = 2.0
			constexpr float MesaFarR         = 2.8f;
			constexpr float MesaFarS         = 1.0f;
			constexpr float MesaFarZc        = -60.f;
			//    p248（Ric 2026-11-23「往復を遅く」）: 争奪の揺れ = 1 往復の秒（前 = 約 0.57 秒）
			constexpr float GlowWobbleSec    = 3.6f;     // p253（Ric 2026-11-23・docs/78 §5r = docs/83 §13.11）: 基本の 1 往復の秒（制圧の始め）
			constexpr float GlowWobbleSecV1  = 2.4f;     //        前の作り（xgear.CCWobbleV2 0 = 一定の周期）
			constexpr float GlowWobbleFastSec = 0.57f;   //        残り GlowWobbleFastAt 秒での 1 往復
			constexpr float GlowWobbleMinSec = 0.33f;    //        残り 0 秒・上限（1 秒に 3 回まで = 光の点滅への配慮。これより短くしない）
			constexpr float GlowWobbleFastAt = 5.f;
			constexpr float GlowMidR         = 0.36f;    //        取り返しの間の色（紫 = 青と赤の中間色）
			constexpr float GlowMidG         = 0.03f;
			constexpr float GlowMidB         = 1.00f;
			//    結晶の内側の光（コアと樹）: チームの色を濃くする指数 / 中立のとき（芯・中の散乱・心臓・樹の心臓）/ 制圧・争奪のとき
			constexpr float GlowSat          = 2.2f;
			constexpr float GlowCoreN        = 1.15f;
			constexpr float GlowScatN        = 0.f;
			constexpr float GlowHeartN       = 1.f;
			constexpr float GlowTreeHeartN   = 0.8f;
			constexpr float GlowCore         = 5.0f;
			constexpr float GlowScat         = 0.05f;
			constexpr float GlowHeart        = 1.0f;
			constexpr float GlowTreeHeart    = 3.0f;
			constexpr float GlowTip          = 1.6f;    // コアの心臓の光の高さの減り方（大きい = 先が白く残る）
			// ── ビット 64 結晶 v2（docs/82 §5.3）。材（18 の GEM_HLSL）が MPC の GemPar / GemPar2 から読む
			constexpr float GemGain          = 1.3f;    // 解いた色の尺（上限の結晶・× EmisK）
			constexpr float GemGainLo        = 0.77f;   // 下限の結晶の尺 ÷ 上限の尺（下限の明るさを試作の「環境を抜いた」枚に合わせる）
			constexpr float GemBounce        = 4.f;     // 全反射の折り返しの上限（④）
			constexpr float GemGlitter       = 1.f;     // 微小な面のきらめき（⑨）
			constexpr float GemEnv           = 1.f;     // 結晶に映る明暗のある環境（③）。0 = 一様な薄紫（対照）
			constexpr float GemVeil          = 1.f;     // 内部の割れ目（⑦）
			constexpr float GemSurf          = 1.4f;    // 横筋と面取り（⑧）
			constexpr float GemCore          = 1.f;     // 芯の光（⑥）の倍率
			constexpr float Dust             = 0.45f;   // 段 2 ビット 512: 資産の上を向く面の埃の量
			constexpr float GemShadow        = 0.f;     // 結晶の群生が影を落とすか（0 = 落とさない = 既定）
			constexpr float GemScat          = 0.05f;   // 中の散乱（通った長さに比例する色の光 = 暗い画素を持ち上げる）
			constexpr float GemGlitSpread    = 0.24f;   // きらめきの微小な面の傾きの広がり（rad）
			constexpr float GemGlitLobe      = 3.2f;    // きらめきの芯の幅（度）
			// 🔴 中の濃淡（Ric 2026-11-12）: 結晶ごとの値 0〜1（場所で決まる = crystal_gen.richness）の下限（0）の材の値。上限（1）= 全部 1 = 試作 v2 そのまま。
			//   下限 = 試作の「明暗のある環境を抜いた」見えを、環境を変えずに材の値で再現する（値は同じ盤面の光で上限と下限を並べた框で、試作の 2 枚の数に照らして決めた）
			// 🔴 上限（濃淡 1）の材の値（Ric 2026-11-13 = 濃すぎる → 上限を下げる・透明感を優先）。値は掃引の後に決める（REPORT_LB_3）
			constexpr float GemDensHi        = 0.40f;   // 中の濃さ（前 1.00）
			constexpr float GemLayerHi       = 1.00f;   // 層のコントラスト（0.85 に下げると面の中の明暗 4.9 → 3.9・きらめきの差 26 → 21.5 = 下げない）
			constexpr float GemSatHi         = 1.08f;   // 彩度（1.00 で上限の彩度 0.29 = 受け入れの 0.30 のすぐ下）
			constexpr float GemMilkHi        = 0.50f;   // 乳白（前 1.00）
			constexpr float GemRim           = 0.80f;   // 縁の光（濃さを落とした分のきらめきを縁で補う）
			constexpr float GemDensLo        = 0.60f;   // 中の濃さ（吸収の倍率）
			constexpr float GemLayerLo       = 0.08f;   // 層のコントラスト（中から見える環境の明暗をどれだけ通すか）
			constexpr float GemSatLo         = 1.30f;   // 彩度
			constexpr float GemMilkLo        = 1.30f;   // 乳白の倍率（内部の柔らかさ）
			constexpr float GemGlossLo       = 0.40f;   // 表の反射の明暗
			constexpr float GemGlitLo        = 0.50f;   // きらめき（⑨）の強さ（残す = Ric）
		}
	}
}

// 🔴 v73 / docs/62 §3「冠持ち（CROWNBEARER）」の CFG（全数値は控えめから）
// 🔴 v78 §1: 溜め込みの可視化 =「床を照らす」→「**機体が光る**」へ変更
// 🔴 v82 §3: セントリーガン。**4WayGun の裏返し**の役割:
//   4WayGun = 自動・全方位・精度不要 / セントリー = **狙った方向のみ・精度はプレイヤー依存**。
//   初期値は控えめから（docs/60 §0 の作法）。
// 🔴 v90 / docs/64 §4: ストア全画面。寸法はすべて**画面比**（v89 と同じ原則）。
// 🔴 v106 / docs/63 §3.1 改訂: **這い寄る鎖**（CHAIN_01）。最上段 19pt。
// 🔴 v107 §4: 機体選択の**画像枠**。寸法は画面比（絶対 px にしない）。
// 🔴 v108 §1: **GEAR_08 だけ発光を抑える**（Ric 裁定 = 実走を待たずに先行対処）。
//   原本の自発光エメラルド緑が他機より強く、**紫主導の本作で機体色の tint が乗らない**懸念。
//   🔴 **テクスチャは塗り替えない** — `GearEmissiveMul` の**強度側**で下げる。
namespace V108
{
	constexpr float GEAR08_EmissiveMul = 0.35f;   // 他 7 機 = 1.0 に対する倍率
}

// 🔴 v116 / docs/65 §2.2: **選択中を画面の主役にする**（v114 [Q]1 = CoD との最大の差）。
//   v113 の中央は「アイコン + 文字」で列幅の 1/3 しか占めていなかった。
//   参照 `assets/reference/ui/cod_killstreak.jpg` では**選択中の大きな絵が画面の右半分**を占め、
//   名前・コスト・効果はその左に小さく置かれる。🔴 採ったのは**配置と比率だけ**。
//   🔴 寸法はすべて画面比（固定 px を置かない = docs/65 §1.2）。
//   🔴 帯の上下端は**実測から逆算**してある（下段の下端 0.752 < ALL KEYS 見出し 0.760）。
namespace V116
{
	// 🔴 **初版は失敗した。実測で 1.57% しか占めておらず「主役」ではなかった。**
	//   原因 = HERO の帯を横長・薄型（1424×225px）にしたため、
	//   絵は**高さで頭打ち**になり、幅 911px を一度も使えなかった。
	//   → **縦に伸ばす**（上段の下から ALL KEYS の上まで）。
	//     説明文とタイル列は**左の 1 列へ縦に積み**、右を丸ごと絵に明け渡す。
	//     これが参照画像の比率（右半分が絵・左に説明）に最も近い形になる。
	constexpr float StRowTop       = 0.235f;  // 上段（装備中）🔴 レーダーの下端(0.224)より下へ
	constexpr float StRowH         = 0.064f;  //   → 下端 0.299
	// ── 左の列（説明 → キルストリーク → 機体 を縦に積む）───────────────
	constexpr float StLeftFrac2    = 0.380f;  //   左列の幅 = 内容幅比
	constexpr float StHeroGap      = 0.020f;  //   左列と絵の間 = 内容幅比
	constexpr float StInfoTop      = 0.330f;  //   説明（名前・コスト・効果・キー・pt）
	constexpr float StInfoH        = 0.150f;  //     → 下端 0.480
	constexpr float StKsPoolTop    = 0.510f;  //   ALL KILLSTREAKS のタイル
	constexpr float StKsPoolH      = 0.100f;  //     → 下端 0.610（2 行 × 45px）
	constexpr float StGearPoolTop  = 0.647f;  //   GEAR のタイル（見出しが KS の下端を踏まない）
	constexpr float StGearPoolH    = 0.105f;  //     → 下端 0.752（ALL KEYS 見出し 0.760 の上）
	// ── 右の HERO（主役）────────────────────────────────────
	constexpr float StHeroTop      = 0.330f;
	constexpr float StHeroH        = 0.422f;  //   → 下端 0.752（左列と下端を揃える）
	// 🔴 線画のグリフは ±0.8R に収まるので、0.48 でも箱（短辺 346px）に余裕がある。
	//   実測 = 0.43 で画面の 6.14% → 0.48 で約 7.7%。
	constexpr float StHeroGlyphFrac= 0.480f;  //   グリフ半径 = 箱の短辺比
	constexpr float StPoolMinCH    = 0.052f;  //   タイルの最小高 = 画面高比
	// 🔴 左列が narrow になった分、キルストリークのタイルは**専用の最小幅**を持たせる。
	//   V113::StPoolMinCW(0.062 = 99px)のままだと左列 541px に **5 列**しか入らず、
	//   7 種が **2 ページ**に割れた（= 全部を一度に見渡せない）。実測から逆算:
	//   541px ÷ 7 = 77.3px → 0.047（75px）で**7 種が 1 行に収まる**。
	//   ⚠ 77px では名前が入らない（StTextNameW = 83px）ので、タイルは**アイコン + コスト**。
	//     名前は**指したときに HERO が出す**（= 主役に名前を言わせる設計と一貫する）。
	// 🔴 v117 §0（ディレクター裁定）: **名前を戻す。**
	//   理由 = 新規アイコン 7 種（V20）が**未判定**のため、アイコンだけで通じるかが
	//   実証されていない。名前は**アイコンが実証されるまでの保険**であり、
	//   幅の割り切りで消すのは V20 合格後。
	//   77px（7 列×1 行）では名前が入らないので **4 列 × 2 行**へ:
	//     541px ÷ 4 = **135px**（StTextNameW 83px を超える = 名前が出る）
	//     帯 86px ÷ 2 行 = 43px → 最小高を 0.045（40px）にして 2 行を成立させる
	constexpr float StKsMinCW      = 0.080f;   // 128px → 4 列
	constexpr float StKsMinCH      = 0.045f;   // 40px  → 2 行（7 種が 1 ページ）
	constexpr float StGearMinCW2   = 0.050f;  //   機体タイルの最小幅 = 画面幅比
}

// 🔴 v115: V-c（ストア暗幕のポップ是正）と GEAR_09 の受け入れ。
namespace V115
{
	// docs/59 V-c。v114 の対照で使った値をそのまま既定へ（0.25s）。
	constexpr float StoreFadeSec = 0.25f;

	// 🔴 GEAR_09 の自発光を抑える倍率。**テクスチャは塗り替えない**（強度側だけで合わせる）。
	//   根拠 = 原本の画素実測（機体画素 43,861）:
	//     彩度 S 中央 **0.94** / **S>0.8 が 72.3%**（GEAR_08 は中央 0.75 / 45.8%）
	//     = GEAR_08 より**さらに飽和している**ので、同じ ×0.35 では足りない可能性が高い。
	//   🔴 ただし**推測で下げない**。GEAR_08 と同じ ×0.35 から始め、
	//     Ric の実走（RUNBOOK B10）で足りなければ CFG 1 行で下げる。
	//     「他機の処理を参照して揃える（動いている式があるなら写す）」= v73 の教訓。
	constexpr float GEAR09_EmissiveMul = 0.35f;
}

// ======== 🔴 v134 / docs/67 §3.2-§3.3: 亜空間と猛攻 =================================
//   🔴 **死の経路 = 執行のみ は不変**（docs/67 §0）。猛攻は**執行への導線**であって死因ではない。
//      攻撃は揺れ（v131 の語彙）・デバフ・視界阻害を与え、動けなくなった機体が
//      既存の経路（視線 8s → 執行）で執行される。
namespace V144
{
	// 🔴 v144 §2 / docs/69 §2: **金色 SENTRY の見え**。
	//   🔴 バグとして実装しない（§2.4）。半透明マテリアル + emissive + **実ライト**で作る。
	//   「胴体が透明になっている金色に発光している PE」（Ric の記憶）。
	// ══════ 🔴 v151 §1.5: Ric の参照画（assets/preview/F1/gold_sentry.JPG）へ寄せる ══════
	//   🔴 docs/69 §2.3「この見えの画像は存在しない」は**撤回**。参照画が基準になった。
	//   ① 透け方: 参照画の胴体は**向こうが透けていない**（密な光の塊に見える）。
	//      0.34 は透けすぎ → **0.88**（わずかに奥行きを残すが、実体として読める）
	constexpr float GoldOpacity   = 0.88f;   // 🔴 v151: 0.34 → 0.88（参照画は透けていない）
	constexpr float GoldEmissive  = 6.0f;    // 自己発光の強さ
	constexpr float GoldLightLm   = 2600.f;  // 🔴 **周囲を照らす実ライト**（光源の法則）
	constexpr float GoldLightRM   = 9.0f;    // 照らす半径[m]
	constexpr int32 GoldPct       = 12;      // 亜空間の SENTRY のうち金色になる割合[%]
	// 🔴 v150 §4 / docs/69 §2.7: **金色を試合全体へ**（王の刻の亜空間だけに閉じない）。
	//   🔴 v157 §1 裁定で **撤回**（Ric 実走で不合格 = 小 PE の金色化はしない）。
	//   定数は 0 で残す（消すと「昔そうだった」が読めなくなる）。
	constexpr int32 GoldPctAll    = 0;       // 🔴 v157: 4 → 0（金色は王の刻の専有）
	// 🔴 配点: 金色は**稀なものは当たり**でなければならない。
	//   実測（v144）= SENTRY 2.60m → L 級 70 点。金色でも同じ 70 点では「当たり」にならない。
	//   → 🔴 **新しい倍率を作らず、既存の金 PE（EVT_GoldScoreMul = ×3）に乗せる**。
	//      MakeGolden() が MakeGoldPermanent() を呼ぶので、
	//      **金色に見えるものは実際に金 PE** = 光が価値の信号になる。
	// 🔴 球体禁止法: 金色は**機体の形**に沿って出す。球や円盤は置かない。
	//   ライトは PointLight（光源そのものは描画されない）= 幾何形を足さない。
}

namespace V143
{
	// 🔴 v143 / docs/69 §1（Ric 裁定）: 亜空間の PE 構成 = **SENTRY 主・大 PE 稀**。
	//   「動かない的は、先に触れた者が取るだけで競争にならない。
	//     動く的は、追う・読む・横取りするの三つを生む」（docs/69 §1.2）。
	//   🔴 比率は CFG（`xgear.RiftSentryPct`）。
	// 🔴 v144 §0 裁定: 大 PE を **10%** に（v143 は 20%）。
	//   ⚪ 「配点が SENTRY と同じなら上げる」への回答 = **同じではありません**。
	//      実測: MON_PRISM_SENTRY 差し渡し **2.60m → L 級 70 点** /
	//            大 PE（MON_CRUSHER_TITAN）**4.49m → XL 150 点**。
	//      既に 2.1 倍の配点差があるため、**配点は上げていません**（稀 = 当たりは成立）。
	// ══════ 🔴 v155 §5 裁定: 亜空間の PE は **全て金色 SENTRY** ══════
	//   🔴 v144 の「大 PE 10%」は**撤回**（Ric 裁定）。
	//   🔴 配点は既存の 金PE（×3）のまま = **見た目と価値を分けない**（§5.30）。
	constexpr int32 RiftSentryPct    = 100;  // 🔴 v155: 90 → 100（全て SENTRY）
	inline const TCHAR* RiftSentryKey = TEXT("MON_PRISM_SENTRY");
}

namespace V134
{
	// ---- 亜空間（ジャックポット）----
	//   🔴 口は「**穴**」であって発光する球や円盤ではない（球体禁止・円盤禁止・§25z）。
	//      → 暗い吸い込み + **縁だけが光る**（面を光らせない）。
	// 🔴 v144 §0 裁定: **降臨と開口を並列化**（直列 50s → 並列 30s）。
	//   v143 実測 = 降臨 t=300 / 開口 t=320 → 窓 40s。裁定は「窓を 50s 以上に」。
	//   ⚪ この定数は**降臨の開始**からの待ちなので、降臨（30s）と並走する。
	//      10s にすると t=310 で開き、**窓は 50s**（= 王が降りてくる間に口が開く）。
	// 🔴 v150 §2 裁定: **口は降臨と同時に開く**（t=295）。
	//   降臨の演出が 300 を越えるのは可。操作と狩りを妨げなければよい。
	constexpr float RiftOpenAfterSec = 0.f;   // 🔴 v150: 降臨と同時
	// 🔴 v140 §0 裁定: **半径・箇所数の裁定は、亜空間の保留に伴い保留**。
	//   下の 7m は**決定ではない**（見えが既定 off なので表示に効いていない）。
	//   ⚪ ただし 26m へは戻さない — v139 で**自機が口の内側に入る**ことを実測した
	//      （口は自機の 14m 先に開くので、半径 26m では 14 < 26 で内側になる）。
	//      既知の欠陥へ戻すのは退行なので、保留中は 7m のまま置く。
	//   再開時に決めること = 半径 6〜8m / 箇所数 3〜5 / 総流量は 1 波 8 体を箇所で割る。
	// ══════ 🔴 v155 §4 裁定: **もっと大きくてよい**（Ric 受理）══════
	//   7m → 11m。🔴 上限の条件は「自機の接近距離で**縁が框に入る**こと」。
	//   縁が見えなくなると「床がそういう色」に反転する（v139 の轍）。
	//   → 実測で縁が框に入ることを確かめる（% では判定しない）。
	//   🔴 v155 実測（確認部屋・同条件）= 縁 4/4 が框に入った標本:
	//      9m 4/7 ｜ 10m 4/7 ｜ **11m 4/7** ｜ 12m **1/5**（ここで崩れる）
	//      → 上限は **11m**。12m では縁が框から外れ、v139 の「床がそういう色」へ戻る。
	constexpr float RiftRadiusM      = 11.f;  // 🔴 v155: 7 → 11（実測した上限）  // 🔴 v155: 7 → 11（CFG）
	constexpr int32 RiftWaveN        = 8;     // 1 波の既定（実効は RiftWaveNEff() が総流量から導く）
	constexpr float RiftWaveSec      = 7.f;   // 🔴 v143: 14 → 7（窓が半分 = 間隔で吸収）
	// 🔴 v142 §1: 波の上限は**べた書きしない**。王の刻の長さから導く。
	//   6:00 化で王の刻が同じ 120s でも、降臨 30s + 開口待ち 20s を引いた
	//   残り時間が変わりうるため、定数 6 のままだと**回収不能な波**が出る
	//   （試合終了間際に湧いた PE は誰も取れない = 出した意味が無い）。
	//   ⚪ 1 体を捕獲して得点に変えるのに要する時間の見積り。XL の浮上 24s +
	//      接近/捕獲の余裕。これ以降に湧く波は「出しても回収されない」。
	// 🔴 v143 §0: **総量を窓の長さに比例させない**。窓が半分でも同じだけ出す。
	//   吸収は「間隔」と「1 波あたりの数」で行う（本数の導出は維持 = べた書きに戻さない）。
	constexpr int32 RiftTotalTarget  = 48;    // 🔴 総流量の目標（= v142 実績 6 波 ×8 体）
	// ══════ 🔴 v144 §1-1: **26s へ差し戻す** ══════
	//   v143 で 26 → 12 にした根拠は「S4/M8 の浮上表から」であって、
	//   🔴 **測った値ではない**（Ric の問い「測った値か / 48 に合わせた値か」への回答）。
	//   48 に合わせた値でもないが、**測っていない以上は根拠が無い**ので差し戻す。
	//   ⚪ 総量は「1 波あたり」で吸収する（RiftWaveNEff が自動でそうする）。
	//   ⚪ v144 で実測した参考値: 捕獲→得点 の中央 1.4s / p90 3.2s / 最大 19.5s。
	//      ただしこれは**浮上だけ**で、接近・競合・撃ち落としを含まない。
	//      「湧いてから誰かの点になるまで」を測る計器は**まだ無い**（次版の宿題）。
	constexpr float RiftHarvestSec   = 26.f;  // 🔴 v144: 12 → **26 へ差し戻し**（未実測のため）
	//   実効の上限は XGearF1GameMode::RiftWaveCap() が計算する（下の定数は安全弁）。
	constexpr int32 RiftWaveHardMax  = 8;     // 安全弁（🔴 v143: 間隔を半分にしたので 6→8）
	constexpr float RiftEdgeLm       = 4200.f; // 縁の光（PE の位置が読める明るさ）
	// ══════ 🔴 v156 §1: **破片の先端を光らせる**（設計③）══════
	//   v155 実測 = 本来の材で 77% 描かれるが**暗い**。中央が暗いのは正しい（設計①）が、
	//   **破片まで暗い**のは設計③「光は先端だけ」に反する。
	//   🔴 自己発光で終わらせない = **先端に実ライト**を置き、周囲に届かせる（光源の法則）。
	//   🔴 球体禁止・円盤禁止・§25z = ライトは PointLight（描画物を足さない）。
	// ══════ 🔴 v159 §2 裁定: **金 PE を蜘蛛の子のように散らす** ══════
	//   出現時に放射状へ散り、全フィールドへ放出される（Ric 指示）。
	//   散った後は通常 PE と同じ挙動（蟹歩き・待機）。
	//   🔴 速度・到達距離・形はすべて CFG（狭めたくなったら数値で戻せる）。
	// ══════ 🔴 v160 §2 裁定: **王の刻の外は ×2 + 別色** ══════
	//   金色（×3）は王の刻の専有。外の 2 経路（金イベント / 冠の欠片）は
	//   **倍率ごと**変える（見た目だけ剥がさない = §5.30）。
	//   🔴 色は金 (1.00,0.78,0.18) と十分離す → **青白（銀）**。
	constexpr float SilverScoreMul   = 2.0f;   // 外の賞の倍率
	inline const FLinearColor SilverTint = FLinearColor(0.62f, 0.86f, 1.00f);  // 青白（銀）
	constexpr float SilverLightLm    = 2200.f;
	constexpr float SilverLightRM    = 8.0f;
	// ══════ 🔴 v160 §1 裁定: **四方向への射出は撤回。初速を与えない** ══════
	//   出方は 2 種を混ぜる。1 種だと**場所と時刻が読め、ファーストペンギンになる**。
	//   ① 這い出る = 自力で口から歩いて出る（速度は**通常 PE と同一**）
	//   ② 噴出     = 上方へ噴き上がり、滞空してから着地 → 以後は通常の歩行
	//   🔴 中心から離れる**傾向**は持つが強制しない（中心に残るのも許容 = Ric 明言）。
	// ══════ 🔴 v161 §1: 空中消失の計器 ══════
	constexpr float AirLossAirCm     = 60.f;   // この高さより上を「空中」とみなす
	constexpr float AirLossJumpCm    = 100.f;  // 1 フレームでこれ以上 Z が飛んだら報告
	// 🔴 v161 §2/§3 裁定: 滞空を短く・重力を強く・まとまって出る・弾む。
	//   這い出るは**自前で動かさない**（通常の徘徊 AI に渡す = 速度が構造的に同一）。
	// 🔴 v166 §2（[Q]1 承認）: 出現直後の一定時間だけ**活動時の速度**で動く。
	//   🔴 新しい速度定数は作らない。既にある「活動時の式」max(VMove, 4.5) をそのまま使う。
	//   ⚠ bActivePE そのものは**立てない**。あれは速度だけでなく
	//      ①得点 ×1.5（V52::ActiveScoreMul）②スケルタル差し替え + バルーン を伴うため、
	//      「見えは変えない・速度だけ」（本版の指示）に反する。副作用は報告済み。
	// ══════ 🔴 v175 §1（docs/72 §2）: アイドリング前進 ══════
	//   入力が無くても前へ進み続ける。「止まる」が既定でなくなる。
	//   🔴 PRISMFALL では**全機同一**（docs/72 §2.2 = 能力差 0）。
	//      機体固有値は使わず、この 1 つの係数だけで決める。
	constexpr float IdleFwdK         = 0.55f;  // 前進入力の強さ（1.0 = 全開）
	constexpr float DistSampleSec    = 8.0f;   // 🔴 v168 §2: 出現から何秒後の距離を測るか
	constexpr float EmergeHasteSec   = 6.0f;   // 出現直後に活動速度で動く時間[s]
	// 🔴 v167 §2: **速度は上限であって命令ではない。**式だけでは動かなかった（中央 0.11m/s）。
	//   出現直後は「外へ向かう目標を持ち続ける」= 意思を与える。
	//   🔴 強制はしない。振れ幅を広く取るので、結果として中心に残る個体も出る（Ric 明言）。
	constexpr float EmergeBiasDeg    = 70.f;   // 外向きからの振れ幅[±°]（広い = 強制しない）
	constexpr float EmergeStepMinM   = 8.f;    // 1 歩の目標距離の下限[m]
	constexpr float EmergeStepMaxM   = 22.f;   // 同上・上限
	constexpr int32 EmergeGroupMin   = 2;      // 噴出が**同時に**出る体数の下限
	constexpr int32 EmergeGroupMax   = 4;      // 同上・上限（1 体ずつにしない）
	// 🔴 v168 §2（Ric 裁定）: **滞空時間ではなく「高さ」と「落下速度」で重さを出す**。
	//   初速 ↑ かつ 重力 ↑↑ にすると、高く上がって**速く落ちる** = 重い。
	//   （初速だけ下げると「低くてふわっと」になり、軽く見えるのが v167 までの形）
	constexpr float EmergeSpoutUpMps = 13.0f;  // 噴出の初速（上方）8 → 13（高く上げる）
	constexpr float EmergeSpoutOutMps= 6.0f;   // 噴出の**横成分の上限**（着地点を口の真下に固めない）
	constexpr float EmergeGravityMul = 4.2f;   // 重力の倍率 2.4 → 4.2（落下を速く = 重い）
	constexpr float EmergeSpoutMaxSec= 3.0f;   // 安全弁（これを超えたら強制着地）
	constexpr float EmergeBounceK    = 0.35f;  // 着地の反発係数（弾む）
	constexpr int32 EmergeBounceMax  = 2;      // 弾む回数の上限
	constexpr float EmergeWanderMinM = 6.f;    // 出たあと最初に向かう距離の下限[m]
	constexpr float EmergeWanderMaxM = 18.f;   // 同上・上限
	constexpr int32 EmergeSpoutPct   = 35;     // 参考値（実際の体数は Group で決まる）
	constexpr int32 RiftTipLightN    = 4;      // 先端に置く実ライトの数（縁に等間隔）
	constexpr float RiftTipLm        = 5200.f; // 先端の光の強さ
	// 🔴 [Q]3 の作法をここにも適用: **半径は「届かせたい距離」から決める**。
	//   先端は高さ 8〜13m に立つので、地面へ届かせるには**その高さ + 広がり**が要る。
	constexpr float RiftTipRM        = 26.f;   // 先端の光の到達半径[m]（高さ + 広がり）
	constexpr float RiftTipEmissive  = 26.f;   // 先端の自己発光（旧 9 = 暗かった）

	// ---- 亜空間の意匠（v135 / docs/67 §3.2）----
	//   🔴 **「明るい場所への穴」として描く。**
	//      暗いステージに対して**内側が白熱**している = **明度**で別の空間を語る。
	//   🔴 白熱を選んだ理由（記録）: 現在の語彙は **紫〜桃（世界）/ シアン（王）/ 金（Legendary）**。
	//      白熱は**そのどれとも色相で衝突しない**うえ、明度のコントラストなので
	//      **暗いステージで最も強く読める**。色相を 1 つ増やすと語彙が濁る。
	//   🔴 縁は**王のシアン**で縁取る = これが**王の業**であることが読める。
	//   🔴 PE は明るい内側を**背にした影**として出る = 位置が光で読める（光源の法則）。
	constexpr int32 RiftSegN      = 28;     // 裂け目の輪郭の頂点数（多すぎると円に見える）
	// 🔴 v137 実写で是正: 0.42 では切れ込みが深すぎ、**ばらばらの白い破片**に見えた
	//   （「穴」ではなく「散らばった欠片」）。縁は不規則でも**つながっている**必要がある。
	constexpr float RiftJagMin    = 0.74f;  // 半径のゆらぎ（下限比）= 不規則だが連続した裂け目  // 半径のゆらぎ（下限比）= 不規則だが連続した裂け目
	constexpr float RiftJagMax    = 1.00f;  // 同（上限比）
	constexpr float RiftJagHz     = 1.7f;   // 縁が**一定の形に落ち着かない**速さ
	constexpr float RiftOpenSec   = 2.2f;   // 波のたびに開く
	constexpr float RiftHoldSec   = 5.0f;   // 開いている時間
	constexpr float RiftCloseSec  = 2.6f;   // 閉じる
	// 🔴 v195 §2（Ric 判定 v194 = 案A 合格）: 開始演出の注視カメラの見下ろし角。
	//   v194 の掃引 40/55/70° はいずれも框内 9/9 で、最も穏やかな 40° を採用（カメラの動きは小さいほどよい）。
	//   尺は演出の長さ（開+保持+閉 = 9.8s）に揃える（2.2s では立ち上がりしか框に入らない = v193）。
	constexpr float RiftCamPitchDeg = 40.f;
	// 🔴 v195 追記 §2（Ric 裁定）: 開始演出中は全機を口に留める（操作ロック）。
	//   解除 = 口が閉じ始める時刻 = 開 + 保持（= 7.2s）。xgear.StartHoldSec -1 がこれを指す（写さない）。
	constexpr float StartHoldSecDefault = RiftOpenSec + RiftHoldSec;
	// 🔴 v135 実写で是正: 最初は王のホバー下 7m に**水平**で置いたが、
	//   チェイスカメラは見下ろしなので**真横から見た板 = 線**にしかならず、
	//   「穴」として一切読めなかった（docs/13 §15.5 =「出した」は画角の幾何で持つ）。
	//   → **地面のすぐ上**へ置く = 見下ろしの画角に正対し、**床に空いた穴**として読める。
	//      PE が「明るい内側を背にした影」として這い出す絵も、この向きでしか成立しない。
	// 🔴 v138: 高度は切り分けで**無関係**と判明（0.35 でも 2.60 でも同じ見え）。
	//   床の穴として読ませる v135 の裁定どおり地面のすぐ上へ戻す。
	constexpr float RiftAltM      = 0.35f;  // 口の高度 = 地面のすぐ上
	// 🔴 v140 §0 裁定: **1200 は決めない**（v139 は切り分けで動かしただけで裁定ではない）。
	//   要件は値ではなく **「PE が読めることを亜空間の光に依存させない」** こと
	//   = PE 自身の光と場の光だけで読めていること。
	//   → 見えが既定 off になった今、試合は**この光が無い状態で回る**ので、
	//     依存が残っていれば PE が読めなくなって露見する（= 本版で測る）。
	constexpr float RiftGroundLm  = 1200.f; // 🔴 保留中の暫定値（裁定ではない / RiftLook 1 の時だけ効く）
	constexpr float RiftGroundRM  = 34.f;   // 同・到達半径[m]

	// ---- 猛攻 ----
	//   密度は CFG。避けるだけで精一杯になるが、**当たっても死なない**。
	constexpr float OnslaughtFromSec = 10.f;  // 降臨完了から
	constexpr float OnslaughtIntervalSec = 1.6f;  // 投射の間隔
	constexpr float OnslaughtRadiusM = 34.f;  // 王の周囲この半径内が対象
	constexpr float OnslaughtSlowMul = 0.72f; // デバフ = 減速
	constexpr float OnslaughtSlowSec = 1.8f;
}

// ======== 🔴 v132 / docs/67 §4: PE のモーション ======================================
//   🔴 **UE 側で手続き的に作る**（ai 3D studio のモーション生成は使わない = v63a 以降の方針）。
//   狐の歩容・不死鳥の羽ばたき・鎖の這いと同じ作法。
//
//   🔴 **位相を「進んだ距離」で進める** = 原理的に滑らない。
//      移動の位相 φ = frac(進んだ距離 / 歩幅) なので、速度が変わっても
//      「1 歩で進む距離」は不変 = 絵と移動が食い違わない（狐 v63a と同じ構造）。
//      待機は移動ではないので**時間**で進める（呼吸は歩幅を持たない）。
//
//   ⚠ PE の判定球は**描画実体のバウンズ**（R-3 見た目 = 判定 / docs/58 §1b）。
//      よって動かせば判定も動く。**振幅は小さく保ち、変動幅を実測して報告する**。
namespace V132
{
	// ---- 待機（棒立ちを廃す。呼吸・揺らぎ・重心移動）----
	constexpr float IdleBreathHz    = 0.28f;  // 呼吸（ゆっくり）
	constexpr float IdleBreathScale = 0.018f; // 呼吸の伸縮（±1.8%）
	constexpr float IdleSwayHz      = 0.19f;  // 揺らぎ（呼吸と非整数比 = 周期が重ならない）
	constexpr float IdleSwayDeg     = 1.6f;   // 揺らぎの角度
	constexpr float IdleShiftHz     = 0.11f;  // 重心移動（いちばん遅い）
	constexpr float IdleShiftFrac   = 0.012f; // 重心の横移動（体の差し渡しに対する比）

	// ---- 蟹歩き（横移動。亜空間からの出現時に要る）----
	constexpr float CrabStrideM     = 1.10f;  // 歩幅[m]（この距離で位相が 1 周）
	constexpr float CrabBobFrac     = 0.035f; // 上下の揺れ（差し渡しに対する比）
	constexpr float CrabLeanDeg     = 5.0f;   // 進行方向への傾き
	constexpr float CrabMinMps      = 0.25f;  // これ未満は待機とみなす

	// 🔴 振幅は**体の大きさに比例**させる（S〜XL で同じ絵に見えるように）。
	//   絶対値で置くと、S では大げさに・XL では気づかれない。
	constexpr float AmpSpanRefM     = 2.0f;   // この差し渡しを 1.0 とする
	constexpr float AmpSpanMin      = 0.6f;   // 小さすぎる個体でも下限は保つ
	constexpr float AmpSpanMax      = 1.8f;
}

// ======== 🔴 v131 / docs/67 §2: 被弾の揺れ ==========================================
//   原則（docs/67 §1）= **機体の挙動は被弾を運ぶ**。
//   機体が揺れたら、それは**何かを喰らった**ことを意味する。例外なく。
//   （だから v131 で旋回の傾きを撤廃した = 日常と例外が同じ挙動を使わない）
//
//   🔴 種別ごとに**揺れ方**を変える。強さだけでなく**向き・周期・減衰**で描き分ける:
//     単発の衝撃（セムテックス・追突・衝突）= 大きく 1 発 → 速く減衰
//     持続する震え（麻痺・めまい）        = 小さく細かく → 長く残る
//     引かれる（鎖）                      = 片側へ傾いたまま低速で揺れる
namespace V131
{
	enum class EImpact : uint8
	{
		Gun = 0,     // 4WayGun の麻痺 = 細かい震え
		Turf,        // turfball のめまい = ゆっくり大きく揺れる
		Semtex,      // セムテックスの爆発 = 単発の強打
		FoxRam,      // 狐の追突 = 単発の強打（横方向）
		Chain,       // 鎖の拘束 = 引かれて傾いたまま
		Clash,       // 機体同士・壁への衝突 = 単発（中）
		Max
	};

	// 振幅[度] / 周期[Hz] / 持続[s] / 減衰の指数（大きいほど早く収まる）/ ロール寄与 / ピッチ寄与
	struct FImpactSpec { float AmpDeg, Hz, DurSec, Decay, RollK, PitchK; };

	// 🔴 「強さだけを変えた表」にしない。Hz と Decay と軸配分で**性格**を分ける。
	constexpr FImpactSpec Impact[int32(EImpact::Max)] = {
		/* Gun    */ { 1.8f, 18.0f, 1.20f, 1.0f, 0.6f, 0.8f },  // 細かく長い震え
		/* Turf   */ { 5.0f,  2.2f, 2.00f, 0.8f, 1.0f, 0.2f },  // ゆっくり大きく傾ぐ
		/* Semtex */ {14.0f,  6.0f, 0.70f, 3.0f, 0.7f, 1.0f },  // 単発の強打・速く収まる
		/* FoxRam */ {11.0f,  5.0f, 0.60f, 3.0f, 1.0f, 0.4f },  // 横からの強打
		/* Chain  */ { 4.0f,  1.4f, 1.60f, 0.5f, 1.0f, 0.3f },  // 引かれたまま低速
		/* Clash  */ { 7.0f,  7.0f, 0.45f, 3.5f, 0.8f, 0.8f },  // 単発（中）・最も短い
	};

	inline const TCHAR* ImpactName(int32 K)
	{
		switch (K)
		{
		case 0: return TEXT("4WayGun(麻痺)");
		case 1: return TEXT("turfball(めまい)");
		case 2: return TEXT("セムテックス");
		case 3: return TEXT("狐の追突");
		case 4: return TEXT("鎖の拘束");
		case 5: return TEXT("衝突");
		default: return TEXT("(未定義)");
		}
	}
	// 🔴 カメラの揺れは**機体の揺れに比例**させる（別系統にしない = 喧嘩しない）。
	//   酔いを作らないよう控えめに。最終判定は Ric（docs/67 §2.2）。
	constexpr float ImpactCamK = 0.35f;
	constexpr float ImpactCamMaxCm = 9.0f;
}

// 🔴 v123 / docs/66 §4: 確認部屋のボタン列。寸法はすべて画面比（固定 px を置かない）。
namespace V123
{
// 🔴 v126 §0 裁定（Ric）: ボタン列を**画面左端の縦 1 列**へ移設。
//   理由 = 中央下は自機 / 右は速度計と順位表 / **左端が空いている**。
//   旧配置（中央下の横帯 Y=0.760）は**自機の下半分を隠していた**（v125 で発見）。
//   確認部屋の存在理由（A 群 = 自機の見え）と衝突していたため最優先で是正する。
//   🔴 寸法はすべて**画面幅・高さに対する比**（docs/64 §2 = 絶対 px を置かない）。
	constexpr float PracBarXFrac     = 0.014f;  // 左端からの余白
	constexpr float PracBarYFrac     = 0.185f;  // 上端から（上段 HUD の下）
	constexpr float PracBarWFrac     = 0.112f;  // 列の幅
	// 🔴 v140: 品目が 9 → 11〜12 件に増えたので列を伸ばす（docs/65 §1.2 増加耐性）。
	//   生成器が **registry 11 / 描いた枠 9** を捕まえた = 2 件が**押せなかった**。
	constexpr float PracBarHFrac     = 0.760f;  // 列の高さ
	// 🔴 セル最小幅を**列幅とほぼ同じ**にすることで Cols=1（= 縦 1 列）になる。
	//   件数が増えたら行が増え、入り切らなければページへ送られる（増加耐性は不変）。
	constexpr float PracCellMinWFrac = 0.105f;
	constexpr float PracCellMinHFrac = 0.055f;  // 🔴 v140: 12 行まで入る高さ
	constexpr float PracStatusYFrac  = 0.150f;  // 発動中の状態行（上部中央）
	constexpr float PracTargetRM     = 26.f;    // 的を置く半径[m]（近い = 照射が框に入る）
	constexpr int32 PracDummyN       = 4;       // ダミー機体の数
	constexpr int32 PracMobN         = 4;       // PE の数（級を散らす）
	constexpr float PracRespawnSec   = 6.f;     // 倒されたダミーの復帰
}

// 🔴 v178 §2: ボタンのラベルを**落とさない**（Ric 不合格 = 空白に見えた）。
namespace V178
{
	// 入り切らないラベルは縮めて描く。縮小の下限 = ここ。
	//   🔴 下限を割るほど長いラベルが来たら、縮めずに**溢れたまま描く**。
	//      読めないより、はみ出していても在る方がよい（空白は「無い」に見える）。
	constexpr float LabelScaleFloor = 0.55f;
	// 画素検査で「墨がある」と見なす最小の非背景画素割合（矩形あたり）
	constexpr float LabelInkMinFrac = 0.004f;
}

// 🔴 v179: SLP の取り込み / 回転の累乗 / 未取込の表示。
namespace V179
{
	// §2b 着せ替えの結果（成功 / 🔴 未取込）を画面に出す秒数
	constexpr float NoticeSec = 3.0f;
	// §2a 回転のスロットル累乗（Ric 裁定）。
	//   ω = ω0 × throttle^n。全開 1.0^n = 1 で 225 は不変。
	//   0.55^2.0 = 0.3025 → 225 × 0.3025 ≈ **68.1**（Ric の表「約 68」と一致）。
	constexpr float OmegaThrPow = 2.0f;
	// 下限。ブレーキでスロットルが落ちても舵が死なない範囲。
	//   v178 は 0.40（90°/s）。累乗で中域が下がるので下限も下げる。
	//   0.20 → 45°/s（90° 曲がるのに 2.0s）。CFG で動かせる。
	constexpr float OmegaThrFloor = 0.20f;
}

// 🔴 v113 / docs/65（Ric 裁定）: ストアの作り直しとコスト改訂。
namespace V113
{
	// ── §2.1 コスト ────────────────────────────────────────────────
	// 🔴 **コストは段ではなく、各キルストリーク自身**が持つ（docs/63 §3.1 を改訂）。
	//   旧 = `V77::TierCost[段] = {2,4,6,8,11,15,19}`。
	//   🔴 改訂の理由（docs/65 §2.1 / 本注記は CC が書く義務分）:
	//     docs/63 §1 は「**解放の順番はプレイヤーが決める**」としている。ところがコストを
	//     段に紐づけると、**並べ替えただけで同じものの値段が変わる**（最上段へ置けば 19pt）。
	//     それは「順番を決める自由」ではなく「値段を決める作業」になってしまう。
	//     中身に紐づけば、並べ替えは**順番だけ**を決め、値段は動かない。
	//   🔴 現行は Ric 裁定により **全て 2pt**。今後 4pt の段をこの表に足していく。
	constexpr int32 KsKindN = 7;   // 🔴 XGearKsTierName / XGearKsTierDesc の case 数と必ず揃える
	                               //   （v106 で KsTierKind[6] の範囲外読みを実際に踏んでいる）
	// 🔴 v123 / docs/66 §4「8 種目を足しても壊れないこと」。
	//   合成件数（xgear.StoreSynthN）は**幅の増加耐性**しか測れない —
	//   実データで 1 件増やすと registry・名前・意匠・発火の**4 箇所**を同時に通る
	//   （v116 で GEAR_09 を実データで足して初めて配線漏れが出た前例と同型）。
	//   🔴 既定は 7 = **製品の経済・ストアは一切変わらない**。
	//      8 種目が何になるかは**設計の裁定**なので CC は決めない（[Q] で報告）。
	constexpr int32 KsKindMax = 9;   // 🔴 v137: 8=TEST_SLOT / 9=亜空間（確認部屋専用）
	constexpr int32 KsKindCost[KsKindMax] = { 2, 2, 2, 2, 2, 2, 2, 2, 2 };
	//   0=ブレード 1=マッシュ 2=セントリー 3=4WayGun 4=狐 5=不死鳥 6=這い寄る鎖
	// 🔴 **検査専用の陰性対照**（既定 0 = 製品値のまま）。
	//   「4pt を足せる構造になっている」は、実際に 4pt を 1 件通して測らないと示せない
	//   （docs/56 §3-D = 対象 0 件の ✅ を作らない）。`xgear.KsCostProbe 1` で
	//   **最上段の中身だけ** 4pt として扱い、「コストが中身に付いて動く」ことを実測する。
	//   🔴 製品のバランスは一切動かさない（既定 0 / 実走では使わない）。
	constexpr int32 KsProbeCost = 4;

	constexpr int32 KsCostOf(int32 Kind)
	{
		return (Kind >= 0 && Kind < KsKindMax) ? KsKindCost[Kind] : KsKindCost[0];
	}
	constexpr int32 KsCostMax()
	{
		int32 M = 1;
		for (int32 i = 0; i < KsKindN; ++i) { M = (KsKindCost[i] > M) ? KsKindCost[i] : M; }
		return M;
	}

	// ── §1.3・§2.2 ストアのレイアウト ────────────────────────────────
	// 🔴 寸法は**すべて画面比**（固定 px を置かない = docs/65 §1.2 / v111 のサムネ 96px 固定の轍）。
	//   帯の上下端は実測から逆算してある（下段の下端 0.750 < ALL KEYS の見出し 0.760）。
	constexpr float StLeftFrac   = 0.635f;  // 左ペインの幅 = 内容幅比（残りが右ペイン）
	constexpr float StPaneGap    = 0.030f;  // ペイン間 = 内容幅比
	constexpr float StHeadUp     = 0.030f;  // 各ブロックの見出しを帯の上へ出す量 = 画面高比
	constexpr float StRowTop     = 0.215f;  // 上段（装備中の並び）
	constexpr float StRowH       = 0.090f;  //   → 下端 0.305
	constexpr float StMidTop     = 0.350f;  // 中央（選択中）/ 右ペイン（機体）の上端
	constexpr float StMidH       = 0.165f;  //   → 下端 0.515
	constexpr float StPoolTop    = 0.555f;  // 下段（選べるもの全て）
	constexpr float StPoolH      = 0.195f;  //   → 下端 0.750
	constexpr float StRightBot   = 0.750f;  // 右ペイン（機体）の下端
	// 🔴 増加耐性: セルの**最小**寸法。これを下回るならセルを小さくするのではなく**ページを増やす**。
	constexpr float StRowMinCW   = 0.055f;  // 上段 1 枠の最小幅 = 画面幅比
	constexpr float StPoolMinCW  = 0.062f;  // 下段タイルの最小幅 = 画面幅比
	constexpr float StPoolMinCH  = 0.070f;  // 下段タイルの最小高 = 画面高比
	constexpr float StGearMinCW  = 0.070f;  // 機体タイルの最小幅 = 画面幅比
	constexpr float StGearMinCH  = 0.085f;  // 機体タイルの最小高 = 画面高比
	// セル幅がこの比を下回ったら**表示を落とす**（重ねない = 実測から逆算して解く / v92 の作法）
	constexpr float StTextFullW  = 0.090f;  // これ以上 = アイコン + 名 + 一行の効果 + コスト
	constexpr float StTextNameW  = 0.052f;  // これ以上 = アイコン + 名 + コスト
	constexpr float StCellPad    = 0.090f;  // セル内の余白 = セル短辺比
	// 🔴 v113: **右上は常設 HUD（レーダー）の予約域**。ストアは全画面だが最前面ではなく、
	//   DrawStore の後にレーダーが重ねて描かれる（= ストア側が避けるしかない）。
	//   N=32 のページ表示「◀ 1 / 2 ▶」が実際にここを踏んでいた（[STORE-HUDLAP] が検出）。
	constexpr float StSafeRightFrac = 0.780f;  // 予約域の左端 = 画面幅比
	constexpr float StSafeTopFrac   = 0.240f;  // 予約域の下端 = 画面高比
}

namespace V107
{
	constexpr float GearPortraitWFrac = 0.24f;   // 画像の幅 = 列幅に対する比
}

namespace V106
{
	// 🔴 v107: 2.2m → **3.4m**。v106 の所見「遠距離で蛇の輪郭が取れるか不明・小さめ」への対処。
	//   機体 1.35m 級に対し **2.5 倍**の長さになり、地を這う列として遠目にも追える。
	//   （最終判定は Ric 実走 = docs/56 §3-J）
	constexpr float CHAIN_SpanM     = 3.40f;
	constexpr float CHAIN_LifeSec   = 12.0f;   // 寿命（またはは拘束 1 回で退去）
	constexpr float CHAIN_BindSec   = 4.0f;    // 🔴 拘束の持続[s]（移動のみ不可・射撃は可）
	constexpr float CHAIN_SpeedMps  = 11.0f;   // 這う速さ[m/s]（機体より遅い = 振り切れる）
	constexpr float CHAIN_HitRM     = 2.0f;    // 絡みつく距離[m]
	constexpr float CHAIN_SeekRM    = 70.0f;   // 標的の索敵[m]
	constexpr float CHAIN_ChaseMax  = 8.0f;    // 1 標的への追跡上限[s]（超えたら巡回へ）
	constexpr float CHAIN_GroundOfs = 0.25f;   // 地を這う高さ[m]
	constexpr float CHAIN_LightLm   = 2600.f;  // 足元を照らす実ライト（狐・不死鳥と同じ流儀）
	constexpr float CHAIN_LightRM   = 6.0f;
	constexpr float CHAIN_WaveHz    = 1.6f;    // うねりの周期
	constexpr float CHAIN_WaveAmpD  = 16.f;    // うねりの振れ幅[deg]
	// 🔴 v107 §1（Ric 裁定）: **節の継ぎ目に沿って発光を乗せる**。
	//   原マテリアル保持の原則は「**勝手に再着色しない**」が趣旨であり、
	//   **召喚者の識別のための光は別**（狐・不死鳥と同じ扱い = 資産に発光線が無いので UE 側で足す）。
	//   🔴 テクスチャは塗り替えない。**点光を節の位置へ並べる**だけ。
	constexpr int32 CHAIN_SegN      = 6;       // 節の数（継ぎ目に沿って並べる点光）
	constexpr float CHAIN_SegLm     = 1500.f;  // 1 節あたりの明るさ
	constexpr float CHAIN_SegRM     = 2.2f;    // 1 節の減衰半径[m]（小さく保つ = 円盤にしない）
	constexpr float CHAIN_SegWaveD  = 26.f;    // 節が波打つ振れ幅[deg]（列が波打って動きが読める）
	constexpr float CHAIN_SegPhase  = 0.55f;   // 節ごとの位相差[rad]
}

namespace V92
{
	// 🔴 v92 / docs/64 §4 改訂: ストアの明瞭化。寸法はすべて画面比。
	constexpr float StoreDimA2     = 0.955f;   // (f) 背景をさらに落とす（文字が読める）
	constexpr float StoreTopFrac2  = 0.235f;   // (e) HP パネル(〜0.12)の下。実測で切れていたので下げた
	constexpr float StoreRowHFrac2 = 0.088f;   // 6 行が ALL KEYS 帯の上に収まる上限（実測で逆算）
	constexpr float StoreKeyBandY  = 0.800f;   // 全キー一覧の帯。アイコン列(0.886〜)の上に収める
	constexpr float StoreHeadY     = 0.155f;   // STORE 見出し（HP パネルの下）
	constexpr float StoreKeyBandW  = 0.720f;   // 帯の幅 = 右下のゲージ/順位表を避ける
}

namespace V90
{
	constexpr float StoreDimA        = 0.88f;    // 全画面の暗幕（試合は進行中なので真っ黒にはしない）
	constexpr float StoreMarginXFrac = 0.055f;   // 左右余白 = 画面幅比
	constexpr float StoreTopFrac     = 0.175f;   // 列の開始 = 画面高比
	constexpr float StoreBotFrac     = 0.930f;
	constexpr float StoreColGapFrac  = 0.030f;   // 列間 = 画面幅比
	constexpr float StoreRowHFrac    = 0.098f;   // 1 行の高さ = 画面高比
}

// 🔴 v89 / docs/64 §3: 試合中 HUD のアイコン化。
//   §1 原則「充実さ」= **寸法は画面幅に対する比で定義する（絶対 px で定義しない）**。
//   現行は UI_ActionSize = 54px 固定で、画面が広いほど相対的に小さくなっていた。
namespace V89
{
	// 🔴 v111 §3（Ric 実走 = まだ大きい）: 列幅 **33.0% → 26.0%** / 1 枠の辺 **5.08% → 4.03%**。
	//   CFG なのでここだけで調整できる。🔴 グリフが潰れないことは実写で確認する
	//   （小さくして読めなくなったら本末転倒 = 最終判定は実走）。
	constexpr float HudRowWFrac   = 0.260f;   // アイコン列の総幅 = 画面幅比
	constexpr float HudGapFrac    = 0.0050f;  // 枠間
	constexpr float HudSepFrac    = 0.0090f;  // 群の区切り（戦闘 / 機動 / 補助 / 視点 / UI）
	constexpr float HudBotFrac    = 0.0240f;  // 画面下端からの余白 = 画面**高**比
	constexpr float HudGlyphFrac  = 0.300f;   // 動詞グリフの半径 = タイル比（タイルの 60% を占める）
	constexpr float HudKeyPadFrac = 0.070f;   // キー文字の隅余白 = タイル比
	constexpr int32 HudN          = 6;        // 🔴 v92: **状態を持つものだけ** 6 枠（14 → 6）
	constexpr int32 HudSepN       = 0;        // v92: 6 枠なので群分けは不要
	// 状態色（承認済みの見え = 紫〜桃・シアンを基調 / docs/00）
	constexpr uint8 ColReadyR = 120, ColReadyG = 225, ColReadyB = 255;   // 使用可 = シアン
	constexpr uint8 ColSelR   = 235, ColSelG   = 120, ColSelB   = 255;   // 選択中 = 紫〜桃
	constexpr uint8 ColLackR  = 255, ColLackG  = 150, ColLackB  = 70;    // 資源不足 = 橙
	constexpr uint8 ColDimR   = 86,  ColDimG   = 100, ColDimB   = 124;   // CD 中の沈み
}

namespace V82
{
	constexpr float SENTRY_DurSec      = 7.0f;    // 持続
	constexpr float SENTRY_IntervalSec = 0.18f;   // 連射間隔（4WayGun 0.35 の倍の速さ・1 方向なので）
	constexpr float SENTRY_SpanM       = 0.85f;   // 装着時の差し渡し[m]（自機 1.35m に対し従属）
	constexpr float SENTRY_MountUpM    = 0.55f;   // 機体上面からの装着高[m]
	constexpr float SENTRY_SpinDegS    = 220.f;   // 砲身の回転[deg/s]（手続き・リグなし）
}

namespace V78
{
	// 🔴 v79 の実測で判ったこと: 機体の明部は**基準 ×12 の時点で飽和**している
	//   （gear95 が 232〜234 で一定）。したがって **上へ振っても一切見えない**。
	//   → 脈動は **下へ振る**（基準から谷を作る）。
	//     ・0pt は K=0 で脈動しないので**基準のまま = ベースライン不変**
	//     ・高 pt ほど谷が深く・速くなる = 遠くからでも「脈打っている」と読める
	// 🔴 v127 §0 裁定（Ric）: **上方向へ戻す**。
	//   docs/63 §4(c) の意図は「溜め込むほど強く光り、狙われる」。
	//   v78 が 0 に封じた根拠（機体は飽和している）は **C-37 で撤回済み**
	//   — あの測定の窓には**機体が 1 画素も入っていなかった**（路面のストライプを見ていた）。
	//
	//   🔴 v127 で**正しい窓**（engine が射影した機体のバウンズ）で測り直した実測:
	//     同一ラン内のコマ別・機体の射影内（標本 750,720 画素）
	//       脈動の山 t14/t18 → 飽和画素 **1498 / 1501**（対照「機体なし」= 395 / 9）
	//       脈動の谷 t22/t26 → 飽和画素 **4 / 0**（対照 4 / 0）
	//     = **山では機体が確かに飽和に触れている**が、それは窓の **0.2%** にすぎず、
	//       上位 1% は **248.0**、中央値はずっと下 = **本体にはまだ余地がある**。
	//   → 「全体が飽和して無意味」は**誤り**。明るさで差を出せる。
	//     ただし山は既に天井に触れているので、**倍率は控えめに**（×2 の山を上限とする）。
	constexpr float HoardEmissiveAdd = 1.0f;   // K=1 で基準の 2 倍（山）
	constexpr float HoardPulseFrom   = 0.25f;  // この K から脈動を始める
	constexpr float HoardPulseHzLo   = 0.9f;   // K=最小のときの周期
	constexpr float HoardPulseHzHi   = 2.4f;   // K=1 のときの周期（速いほど「溜めている」）
	constexpr float HoardPulseDepth  = 0.80f;  // 🔴 谷の深さ（K=1 で基準の 20% まで落ちる）
}

// 🔴 v77 / docs/63: オーブ経済とキルストリーク・ツリー
namespace V77
{
	// §2.1 獲得（死体オーブ 1 個 = 1pt / 冠の欠片など上位は 3pt）
	constexpr float PtPerOrb        = 1.0f;
	constexpr float PtPerCrownShard = 3.0f;
	// §2.3 執行されると**現在 pt の半分**を死体オーブとして落とす
	constexpr float PtDropRatio     = 0.50f;
	// 🔴 v83（Ric 裁定 / docs/63 §3.1 改訂）: 段は **6 つ**。コストは**段に紐づく**。
	//   旧 = 5 段 2/5/8/10/15（4WayGun 8 と セントリー暫定 8 が重複していた）。
	constexpr int32 TierN           = 7;   // 🔴 v106: 這い寄る鎖を最上段へ（6 → 7）
	// 🔴 v113 / docs/65 §2.1 で**廃止**（コストは段ではなく中身が持つ → `V113::KsKindCost`）。
	//   🔴 値は履歴として残すが、**どこからも参照しない**（参照が残っていれば
	//   「旧実装がまだ生きている」ことになるので、grep で 0 件であることを検査に含める）。
	constexpr int32 TierCost_Retired_v113[7] = { 2, 4, 6, 8, 11, 15, 19 };
	// §3.1 既定の並び（セオリー）:
	//   ブレード 2 → マッシュ 4 → **セントリー 6** → 4WayGun 8 → 狐 11 → 不死鳥 15
	//   🔴 **セントリー（狙った方向・精度依存）を 4WayGun（全方位・精度不要）より下に置く。**
	//     精度が要る方が先に来ることで、上位ほど「**置くだけで効く**」階段になり、
	//     ツリーを登る意味が出る（= 上へ行くほど手離れが良くなる）。
	//   0=ブレード 1=マッシュ 2=セントリー 3=4WayGun 4=狐 5=不死鳥
	constexpr int32 TierKind[7]     = { 0, 1, 2, 3, 4, 5, 6 };   // 6 = 這い寄る鎖
	// §4(a) 報復割引: キルストリークを受けた機体は一定時間コストが下がる
	constexpr float RevengeDiscount = 0.30f;
	constexpr float RevengeSec      = 8.0f;
	// §6.1 発光（**現在 pt** 連動 = 例外）。実ライトで足元を照らす（円盤・幾何光は不可）
	constexpr float HoardLmAtZero   = 0.f;
	constexpr float HoardLmAtFull   = 14000.f;
	constexpr float HoardFullPt     = 15.f;    // この pt で最大
	constexpr float HoardRM         = 7.0f;
	// §6.2 速度（**累計 pt** 連動・最大 +8%）
	constexpr float SpeedMaxBonus   = 0.08f;
	constexpr float SpeedFullPt     = 60.f;
	// §6.3 バースト射撃（**累計 pt** 連動・2 → 3 → 4 → 5 連）
	constexpr float BurstPt[3]      = { 15.f, 35.f, 60.f };   // 3連/4連/5連の閾
	constexpr float BotKsCdSec      = 2.0f;   // bot の発射間隔（連打そのものは pt が許す限り可）
}

// 🔴 v76 不合格②: 空中アイテムのバルーン（PE の捕獲ドローンと同じ作法）
namespace V76
{
	constexpr float ItemBalloonRM   = 0.55f;  // 球の半径[m]（ドローンの的より少し小さい）
	constexpr float ItemBalloonUpM  = 0.95f;  // 本体上面からの持ち上げ[m]
	constexpr float ItemBalloonGlow = 1.8f;   // 🔴 本体の形を食わない明るさ（v41 §2 の反省）
}

namespace V73
{
	constexpr float CrownSpanM        = 6.0f;    // §3.1 寸法 6m（王 16m の従属を寸法で示す）
	constexpr float CrownHoverAltM    = 5.0f;    // 浮遊高度[m]
	constexpr float CrownAppearSec    = 180.0f;  // 🔴 v143: 出現 **3:00**（窓 60s は不変）
	constexpr float CrownDurSec       = 60.0f;   // §3.2 継続 60s → 3:00 退去（取込 3:10 と重ならない）
	constexpr int32 CrownShardN       = 3;       // §3.3 冠の欠片 3 つ
	// 🔴 v75（Ric 裁定）: **1 発 → 2 発**。v74 は 3/3 が 8〜15s で決着し、
	//   60s の「中盤の山」に対して滞在が短すぎた。
	//   狙いは時間稼ぎではなく、**同じ欠片を狙い続ける必要**を作ること —
	//   そこから「どの欠片を狙うか / 横取り」という**機体同士の競合**が生まれる。
	//   🔴 誘引は弱めない（v74 で真因と判ったものを戻さない）。個数も 3 つのまま
	//   （王の宝珠 10 に対する従者の格を**寸法と数**で示す）。
	//   実測（各 3 ラン・分母つき）:
	//     HP=2 → 11.5s / 5.7s / 12.4s（平均 **9.9s**）命中は常に 6 回（3 欠片 × 2 発）
	//            → 目安 25〜40s に**届かない** → 裁定どおり 3 発へ
	constexpr int32 CrownShardHp      = 3;       // 欠片 1 つを割るのに要する射撃数
	// 🔴 v74 / C-35 の是正（Ric 裁定 = 案2 主・案3 従）:
	//   v73 実測で 60s に剥がせたのは 2 ラン続けて **1/3** だけだった。
	//   その 60s は雑魚 PE が退去している時間帯なので、供給が金L 1 個では経済が止まる。
	//   🔴 **判定半径（案1）は触らない**（他の射撃との整合が崩れる）。
	//   🔴 **PE 退去の範囲（案4）も触らない**（中ボスの存在意義そのもの）。
	//   → 当初は **的を近く・遅くする**（案2）で当てやすくしようとした。
	//   🔴 **v74 実測で案2 は効果が無いと判明**（的を v73 と同値に戻しても 3/3 が通った）。
	//     真因は **bot が中ボスに寄っていなかった**こと。是正は誘引（SetAttract）である。
	// 🔴 v74 の実測経過（目安 = 「60s で 3 個すべて剥がせる」）:
	//     v73  半径 7.0 / 角速度 5.0 / 誘引なし → **1/3**（60s 経過で退去）
	//     v74a 半径 3.5 / 角速度 2.5 / 誘引あり → **3/3 を 8.3s** = **行き過ぎ**
	//          （効いた主因は**誘引**だった。中ボスへ機体が集まるようになった）
	//     v74b 半径 6.0 / 角速度 4.5 / 誘引あり → 下記で再測
	//   🔴 判定半径（案1）と PE 退去範囲（案4）は**最後まで触っていない**。
	//     v74c 半径 7.0 / 角速度 5.0（**v73 と同値**）/ 誘引あり → 下記で再測
	//   🔴 = 「**変える量は最小に**」。誘引が主因と判った以上、的の寸法は元に戻して確かめる。
	constexpr float CrownShardRadiusM = 7.0f;
	constexpr float CrownShardSpinDegS = 5.0f;
	constexpr float CrownSpinDegS     = 12.0f;   // 本体の自転[deg/s]
	constexpr float CrownLitLm        = 9000.f;  // 本体を読ませる実ライト（幾何形の光は置かない）
	constexpr float CrownLitRM        = 22.0f;
	// §3.5 欠片 = **金L 級**（王の宝珠は XL = MON_CRUSHER_TITAN）
	// 🔴 v74（案3 従）: 60s で 3 個という供給に見合う価値へ。金L 級 → **金XL 級相当**。
	inline const TCHAR* CrownShardModelKey = TEXT("MON_CRUSHER_TITAN");
}

// ============================================================================
// 🔴 v67b: conform（取込資産を実寸へ合わせる）の**唯一の入口**（docs/56 §1l）
// ============================================================================
// C-34 の真因は「原点が離れている資産を倍率で拡大し、形が框の外へ飛んだ」ことだった。
// 真因そのものより重いのは、**同じ誤りを新しい呼び出し側で何度でも作れた**ことである。
//
// 🔴 原点ずれは**それ単体では欠陥ではない**（実測で確認した）:
//    接地する生物は原点が足元にあるのが正しく、アイテムや地形は中心が原点で正しい。
//    欠陥になるのは **配置コードの前提と資産の流儀が食い違ったとき**だけ。
//    → だから世界を走査する census では判定できない（実測 535 部品中 260 件が
//      「違反」に見えたが、ほぼ全部が正しい物だった = 計器が自分の前提を測っていた）。
//
// 🔴 ゆえに**規約ではなく構造で**防ぐ: conform は必ずこの関数を通し、
//    呼び出し側に**どちらの流儀で置きたいか（Anchor）を必ず書かせる**。
//    引数なので「忘れる」ことができない。
enum class EXGearConformAnchor : uint8
{
	Feet,     // 足元をアクタ原点へ（接地する個体）
	Center,   // 中心をアクタ原点へ（飛行・浮遊する個体）
};

// Comp に載っている Mesh の最大差し渡しが TargetSpanM になるよう等倍スケールし、
// Anchor に応じて**原点ずれを打ち消す相対位置**まで入れる。
// 🔴 Comp が RootComponent だと相対移動がアクタごと動いて吸収できないため、
//    その場合は**補正せず 🔴 を出す**（v67b で実際に踏んだ罠）。
// 🔴 TComp/TMesh は**生ポインタでも TObjectPtr でも**受けられるよう値で取る
//   （TObjectPtr を T* に推論させようとすると C2672 になる = v67b で踏んだ）。
template <typename TComp, typename TMesh>
inline void XGearConformMesh(TComp Comp, TMesh Mesh, float TargetSpanM,
                             EXGearConformAnchor Anchor, const TCHAR* Tag)
{
	if (!Comp || !Mesh) { return; }
	const FBoxSphereBounds B = Mesh->GetBounds();
	const float SpanM = FMath::Max(FMath::Max(B.BoxExtent.X, B.BoxExtent.Y), B.BoxExtent.Z)
		* 2.f / 100.f;
	// 🔴 v118 §1（ディレクター裁定）: **挙動は変えない**（1.0 に落ちる動作はそのまま）。
	//   ただし**落ちた瞬間に Error を出す**。どこで・何のアセットで落ちたかを名指しできること。
	//   由来 = docs/56 §3-X の遡及走査（v117）。取得失敗を既定 1.0 で埋めると
	//   「原寸のまま世界に出る」が**誰にも気づかれない**（寸法検査は鳴るが、
	//   鳴ったときに原因が「スケールが当たらなかった」だとは判らない）。
	//   🔴 **一度も発火しなければ論点は消える**（= 台帳を閉じてよい）。
	const bool bSpanOK = (SpanM > 0.01f);
	const float Sc = bSpanOK ? (TargetSpanM / SpanM) : 1.f;
	if (!bSpanOK)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[SCALEFAIL] 🔴 **スケールが当たらなかった** %s ｜ mesh=%s ｜ "
		            "測った差し渡し **%.4fm**（> 0.01 が条件）→ **原寸のまま出る**（×1.0）"
		            " ｜ 目標 %.2fm"),
		       Tag, *GetNameSafe(Mesh), SpanM, TargetSpanM);
	}
	Comp->SetWorldScale3D(FVector(Sc));

	if (Comp->GetOwner() && Comp->GetOwner()->GetRootComponent() == Comp)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[CONFORM] 🔴 %s: メッシュが RootComponent なので原点ずれを吸収できない。"
		            "素の USceneComponent を根に置くこと（docs/56 §1l-3）"), Tag);
		return;
	}
	const float AnchorZ = (Anchor == EXGearConformAnchor::Feet)
		? (-B.Origin.Z + B.BoxExtent.Z) * Sc   // 底をアクタ原点へ
		: (-B.Origin.Z) * Sc;                  // 中心をアクタ原点へ
	Comp->SetRelativeLocation(FVector(0.f, 0.f, AnchorZ));
	UE_LOG(LogTemp, Warning,
	       TEXT("[CONFORM] %s: 差し渡し %.2fm → ×%.2f / 幾何の原点ずれ Z%+.0fcm →"
	            " **%s合わせで %+.0fcm 補正**"),
	       Tag, SpanM, Sc, B.Origin.Z,
	       (Anchor == EXGearConformAnchor::Feet) ? TEXT("足元") : TEXT("中心"), AnchorZ);
}
