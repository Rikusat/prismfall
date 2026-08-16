# PROGRESS_F1 — ソロモード用フィールド F-1 制作（長時間自立実行 / 2026-08-16 開始）

> 中断復帰用の単一進捗記録。各フェーズ末に追記。【暫定裁定】は本文と最終報告の両方に記録。
> 不可侵: 凍結定数（ClashPower/k_hp/floor/WardenChaseMps）/ XGear_VSlice とテンポ課題3件 /
> docs 単一真実源 / 冪等 / CFG 化・直値ゼロ / [F] 運用。

| Phase | 状態 | 成果物 |
|-------|------|--------|
| 0 棚卸し | ✅ 2026-08-16 | 参照ダイジェスト = docs/16 §0（Kling 2本を imageio-ffmpeg でフレーム化・代表6枚 = assets/preview/F1/ref_*.jpg）/ Guardian 3体特定 =【暫定 P0-1】WARDEN + SEN_CORE_KEEPER(06_32・10.0m) + SEN_SHARD_HOUND(02_04・差し渡し8.0m)。EXECRATOR は含めない（raw 不在・正典保護） |
| 1 設計文書 | ✅ 2026-08-16 | docs/16_F1_FieldDesign.md（420m/管轄70m×3/価値テーブル/ゾーン色相=琥珀金・シアン・マゼンタ/スロット分類学8種150点/§2b×蟲毒の両立記述） |
| 2 Guardian 取り込み | ✅ 2026-08-16 | conform ×2 全チェック PASS（KEEPER 7.22×4.36×**10.00h** 1.96M tris / HOUND **8.00ext**×3.21×3.83h 1.44M tris・Emissive なし）。**独立突合 OK**（accessor 実寸 vs 目標 <2%）。manifest **1.6.0**（`dims_status: ai_conformed_provisional` + 暫定注記）。02/05 KEYS へ追加済み |
| 3 ブロックアウト | ✅ 2026-08-16 | `tools/f1_terrain.py`（決定論・19,881頂点・z −0.8〜13 m）→ `assets/stages/STAGE_F1_TERRAIN.glb`。**自己レビュー2周**（r1: 構造成立するが柔らかすぎ → r2: リッジギザ/方位変調/スラブ量子化/結晶歯外周で是正。`assets/preview/F1/blockout_r1_*/r2_*`） |
| 4 配置系 | ✅ 2026-08-16 | C++ v6.0（Warden 管轄モード bTerritorial: 非失速 aggro + 重撃250 + 境界リーシュ帰還・複数 Warden 追跡集合 / Showcase 破壊可能 = PE 化 / F1GameMode: 無制限セッション + 徘徊機体6）+ `07_build_field.py`（地形/ゾーン材/スロット/境界ポスト144/Guardian3/PE27枠/クリスタル~76/壁/カウント検証） |
| 5 差し替えパイプライン | ✅ 2026-08-16 | `data/f1_slot_manifest.json`（**135 スロット・決定論2回一致**）/ `08_swap_f1_slots.py`（DRY_RUN 既定・slot_id タグ突合・決定論バリアント配分）/ **docs/17 発注シート（18 モデルで充足）** |
| 6 統合検証・最終報告 | ✅ 2026-08-16 | 07 内カウント検証（機械判定）/ docs/16 §7 品質自己審査 / `README_f1.md` Ric 手順（チェック8点）/ 最終報告（チャット） |

## 差し戻し対応（2026-08-16 / v6.1）

- **再棚卸し**: guradian/ = 3枚（06_32 の配置で KEEPER 充当は裏付き / 08-15 新着 04_32_03 = トークン確定）。
  第3体 = **SEN_VOID_LANCER**（EXECRATOR 非該当を画像実見で確定・9.0m conform・独立突合 OK 6.12×9.00h×4.52）。
  旧 SHARD_HOUND → **MON_SHARD_HOUND**（PE 復帰・再 conform 2.0m 提案・GLB/manifest 1.7.0 移動済み）。
  新着 00_02_54 = PE 候補として保留。
- 不具合8: **a′ 導入**（VSlice へも適用 = docs/15 T-3 ✅）/ 不具合12: 管轄 aggro = 巣距離のみ + 2s デバッグ +
  座標突合ログ / 不具合11: 地形 complex-as-simple / 不具合9: F1-1〜F1-6 計測系を新設し VSlice と分離 +
  V-0 番人をマップ限定化 / 不具合10: 空再設計（SKY CFG）+ MEGA_SPIRE/NEST_PILLAR（**141 スロット**・
  zone_map_v61.png で俯瞰可読性を自己検証済み）。
- 肯定所見（重撃は避けられる = 塩梅良し）→ docs/16 §8b。複合交戦中の被重撃 = F1-3 中核指標として実装。

## 並行整備タスク（2026-08-17 / v6.2 — 実機不在期間）

- **1-1 B-3 v2**: 演出5要素（①振りかぶり ②叩きつけ+二重衝撃球 ③減速→沈下→消滅 ④赤フェード ⑤黒フェード復帰）に
  段階ログ [B3] + カメラ注視保証ログ（0.5s ごと cam→自機距離）。机上トレースで**潜在バグ1件検出・修正**
  （沈下オフセットが respawn 後に残る）。経路切れなし（Warden Tick / pawn bDying は GameMode 非依存）。
- **1-2 挟撃**: 案A（被弾側グローバル cooldown 1.0s・半減）を推奨・CFG 実装（既定 0=現状維持）。
  案B（KB免疫）は移動ロック専用ノブとして併存。a′ 仮想適用の再試算 = docs/15 §5c。
- **1-3**: 第5回測定計画 = docs/15 §5c（L-1 期待 2〜4・L-3 新帯 10〜25 正式適用・公式判定候補回）。
- **2-1 アート第3周**: dusk_r3（発光飛び過ぎ）→ **r3b で色相判読可**（top/ground/nest 3画角 =
  assets/preview/F1/dusk_r3b_*）。限界: Blender 近似（霧・Lumen ブルームなし → UE 見えは Ric 検収）。
  Blender 5.1 コンポジタ API 変更で Glare 省略（Scene.node_tree 廃止）。
- **2-2**: docs/17 §2 発注ブロック 21 件（コピペ形式）。**2-3**: F1 サマリに参考帯同梱 + README_f1 報告テンプレ。
- **3 docs 総点検**: 旧 SEN_SHARD_HOUND 参照 4件修正（07/README_f1/docs16 表/PROGRESS 注記）・
  docs/13 §8c 保留リスト更新（02_04 消費済み・00_02 追加）・CLAUDE.md に「P2 以降は HANDOFF 優先」導線・
  ai_intake に HOUND 2.0m 準備ブロック（**実行禁止・裁定待ち**）・README タグ/点数同期（v6.2 / 141 / 21）。
  設計判断要 = 検収キュー⑥へ分離。
- **4**: 検収キュー6件を HANDOFF 冒頭へ固定。

## 暫定裁定ログ（随時追記 → 最終報告に一覧化）

- P0-0: ツール導入は uv 隔離実行のみ（imageio-ffmpeg 同梱バイナリでフレーム抽出。システムインストールなし）
- ~~P0-1~~（🔴 破棄 → R1-1）: 旧 Guardian 3体案（02_04 を HOUND として誤充当）
- ~~P0-2~~（🔴 破棄 → R1-2）: 02_04 は B-7 の HOUND 40P 枠へ復帰
- P0-3: APEX は F-1 非配置（ボス=段階的 objective の正典を守りイベント枠温存）
- P1-1: フィールド 420m / 管轄 70m×3 / 中心距離 120m（8 m/s 導出・docs/16 §1）
- P1-2: ゾーン色相 = 琥珀金/シアン/マゼンタ/紫（レア5色体系から接続）

## v7（設計実装 v7 = docs/18・19 / 2026-08-15）

- **A（最優先・完了）**: `tools/xgear_ready.py`（pull→フラットコピー→Build→ヘッドレス02/07/09→起動 or 無人スモーク）
  / `tools/xgear_log.py`（タグ・GameMode・NaN・[SMOKE]・F1 サマリブロック・[HND]/[MOB]/[BENCH] 抽出）
  / A-3 = GameMode 基底の `xgear.SmokeSec`（実秒計時→最終サマリ→RequestExit）+ `xgear.AutoPilot`。
- **B（完了）**: bHandlingV2（車両相対 WSAD/Ctrl/Shift・縦横分解グリップ・ドリフト+ブースト・ジャイロ偏向
  ±15%・Dash/Spin Burst/Flip・壁反発/壁研ぎ・クラッシュ反動+ヒットストップ・TPS カメラ §8・5クラス×進化
  倍率・XGear_Handling ベンチ + AutoPilot + `xgear_bench_check.py` 8 判定）。
- **C（完了）**: bMobAI（AXGearMob: 共通 FSM・前方 120° 円錐 aggro・hate 減衰 3%/s + VULN ×1.5・社会 aggro・
  テレグラフ 4 形状・部位倍率 + SENTRY 側面特例・リーシュ RETURN 無敵全快・7 個体値・HOUND パック側面
  （未配置=裁定待ち）・SENTRY 不動 45°/s 追尾）+ 徘徊機体エージェント（COLLECT/HUNT/FLEE・性格 6 体）。
- **D（完了）**: 07 v2 = PE→AXGearMob・巣 20〜50m 帯へ濃縮・初回体験導線（SPIDER3+クリスタル4 の点線）・
  F1 サマリへ F1-7 [HND] / F1-8 [MOB] 追加。
- **E（完了）**: docs/18 §12・docs/19 §10（実装差分）・docs/20 §5/§6 更新・HANDOFF 検収キュー v7 追記。

### v7 暫定裁定（最終報告に一覧化）
- A-0: ビルド時の残存 UE プロセスは CC 判断で kill 可（レベル/アセットは全て再生成可能）
- V7-1: ロースター写像 = EVO→ASSAULT / R→RUSH（docs/20 §7-4 第一候補。§6-4 で追認待ち）
- V7-2: Spinup 12/s・Dash 20・Energy 回復 8/s+1.0s は既存値優先（docs/18 §0.3 対象外 → [F]揺らぎ）
- V7-3: TryBurst の bHandlingV2 ゲート撤廃（docs/19 §7 が徘徊機体の Burst を要求。VSlice への影響 =
  ダミー/追尾機は TryBurst を呼ばないため無し）
- V7-4: legacy 経路にも Burst 過回転の τ=0.25 減衰を追加（1.3 が 30s 残る欠陥の是正 — 式の変更ではない）
- V7-5: RECOVER 窓 1.2s 固定（仕様帯 0.8〜2.0 の中庸。CFG 化は検収後）
- V7-6: HOUND は F-1 非配置のまま実装のみ完了（再 conform 裁定待ちの不可侵を維持）

### v7 [F] 記録
- [F]揺らぎ: docs/18 §2.2 の Spinup 6/s・Dash 25・Energy idle8/cruise4 は docs/02 §9 と矛盾 → 既存値で実装
  （§12a 表）。docs/18 の該当行は Ric 裁定まで未修正のまま。
- [F]検証: docs/19 §5 の HOUND 個体値は manifest 寸法（4.0m 現物）と独立に「2.0m 級」の挙動数値 —
  再 conform 後もこの表は変更不要（挙動と寸法の分離を確認済み）。

### v7 自己検証結果（2026-08-15 / CC 無人実測 — Ric 操作ゼロ）
- **F-1 90s スモーク**: SMOKE start/end ✅ / NaNResets **0** / Mob FSM 全遷移実動
  （CRAB Claw 命中・BEHEMOTH Stomp 命中・SENTRY Laser WINDUP・TITAN Shockwave・RPMn ショック適用）/
  Guardian DETECT→CHASE・境界 deaggro 実測 / エージェント 6 体 persona 分化（COLLECT/FLEE）・
  **crystal 取得 11 個/90s**（bCanPickup 修正後）/ F1-7 [HND] burst=3 dash=3 壁反発=18。
- **XGear_Handling 100s ベンチ**: `xgear_bench_check.py` **8/8 ALL PASS** —
  accel 1.90s vs 理論 2.00s（式 v/a の実測一致）/ turn R=v/ω 帯内 / dash Δv 6.24（期待 6.0）/
  burst peak 1.30→settle 1.05（τ=0.25 減衰）/ bounce 45 件全て e_n 帯内 / grind 31 件 / NaN 0 / 完走。
- **修正イテレーション（実測起点）**: スモーク武装は Tick 遅延化（-ExecCmds が BeginPlay より後）/
  Pickup の IsPlayerControlled ゲート → bCanPickup（COLLECT 成立・VSlice 不変）/
  accel 計測は g(RPMn) 込みの実効目標基準 / grind ログ 37k 行 → 遷移時のみ（31 件）/
  cp932 コンソールの絵文字落ち対策（判定 2 スクリプト）。
- 追加暫定裁定:
  - V7-7: エージェントのクリスタル取得は**経済のみ**（F1-5 ゾーン計測はプレイヤー取得のみ計上 —
    帰属がプレイヤー位置基準のため。ログは [MOB] agent crystal 行で可視）
  - V7-8: 無人スモークの F1-2/F1-3 等の帯判定は**参考値**（AutoPilot は回避も採集もしない —
    帯の正式判定は Ric 実走で行う）

## v7.1（Ric 実走 第1回の報告対応 / 2026-08-16。cpp build tag = v7.1）

優先順位（Ric 指定）: 不具合14 > 設計変更1 > 不具合13 > 設計変更2（a 前提）> 不具合16。全件実装。

- **不具合14（明度）**: 07 `SKY` v3 = UE 実光学再設計。真因 = 手動露出が物理カメラ基準（≈EV10 = 昼光測光）
  のまま sun 0.6 lux → 約9段アンダー。対処 = `apply_physical_camera_exposure=False`（EV0 基準）+
  sun 3.5 lux / SkyLight 1.2（recapture）/ fog 0.020 / EV 1.0。プロパティ名が版で違う場合は
  EV 10.5 で自動代替（自己修復）。ノブ = `xgear.ExposureEV` / `xgear.Gamma` + **F2 ゲーム内コンソール**
  （JIS キーボードに ` が無い問題の回避）。
  **自己検証手段の確立** = `xgear_ready.py --lookdev`: 実 RHI 無人ラン + `xgear.ShotSec`（指定秒の
  自動スクショ → Saved/Screenshots/XGearAuto/）+ `xgear.ForceAttackSec`（Guardian の windup→執行を
  強制発火）→ **CC が画像を実見して判定**（docs/16 §2b-2。Blender シム代用は禁止と正典化）。
- **設計変更1（Shift = 持続ブースト / 採用）**: docs/18 §2.2 v7.1 改訂（改訂理由 = 原典エアライドとの
  差異を明記）。実装 = bHndCharging + 前進目標/上限 ×`HND_ChargeSpeedCap` 1.15（体感調整枠）。
  `bBrakeChargeCoupling` 既定 false。Energy 12/s 維持（持続 ≈8.3s / `HND_ChargeDrainMul` = 調整枠）。
  HUD に `>> BOOST`。
- **不具合13（xgear_ready 5/6 無応答に見える）**: v7.1 で 02/07/09 を 5a/5b/5c に細分化・
  各開始/終了/所要秒表示・30s ハートビート（経過秒 + 上限 + ログ直近行）・異常終了時の Error/Fatal
  自動抽出（stdout + Saved/Logs）・タイムアウト明示。Build（4/6）にも同じ機構を適用。
- **設計変更2（Guardian 重撃 = 一撃執行 / 採用・条件付き）**: `xgear.GuardianOneShot` 既定 1。
  条件 a〜e を実装: (a) B-3 演出の視認 = lookdev スクショで CC 事前検証 + **最終検収は Ric**
  (b) windup 赤デカール = Ric 確認済み (c) 適用は Guardian 重撃のみ = PE/CLASH/floor 不変
  (d) CFG 切替可・cvar 0 で旧 250 ダメージへ即戻し (e) docs/02 §2b.2 に「回避手段が複数 + 予告視認可なら
  即死許容」を明文化。非失速の一撃執行は EXECUTION（dur なし）として計上 = L-7 分布を汚さない。
  F1-3 に「うち一撃執行」内訳を追加。
- **不具合16（SESSION 0s 後に画面が残る）**: 真因 = `SessionRemaining()` が F-1 の無制限設定を無視して
  `VSSessionSec` 直参照 → 300s からの**偽カウントダウン**が 0 で止まっていた。v7.1 = F-1 セッションを
  実際に `F1SessionSec` 300s とし（表示と挙動の一致）、終了時 = 入力凍結 + 画面サマリ（SCORE +
  モード別指標）+ **Enter = 再スタート / Esc = 終了**。無人ラン中はキー入力が来ないだけで
  SmokeSec が必ずプロセスを閉じる。無制限モードの HUD は「SESSION 無制限」表示に修正。
- 暫定裁定:
  - V7.1-1: `HND_ChargeSpeedCap` 1.15 は CC 提案の初期値（Dash 1.35 より下 = 上限の序列維持）。体感調整枠。
  - V7.1-2: F-1 セッション 300s は「HUD が既に 300s を約束していた」ことに合わせた CC 裁定
    （docs/16 R2-3）。無制限に戻す場合は F1SessionSec ≤ 0。検証早回しノブ = `xgear.SessionSec`。
  - V7.1-3: 一撃執行の計上 = HeavyHit にも EXECUTION にも入る（回避成立率の分母は共通のまま内訳表示）。
- **v7.1 自己検証結果（2026-08-16 / CC 実光学実測 — Ric 操作ゼロ）**:
  - **lookdev 第1回（F-1 実 RHI 45s）**: 明度 v3 = 地形・尖塔・敵の輪郭が読める / 紫ディストピア維持
    / HUD 可読（スクショ 7 枚実見）。**自然プレイで一撃執行チェーン 2 回完走**（管轄侵入 → DETECT
    ビーム → CHASE → windup ①（リング実写）→ 叩きつけ ② → 一撃執行 → B-3 ③④⑤ → respawn）。
    F1-3 内訳「命中 2（うち一撃執行 2）/ 空振り 1」・NaN 0。
  - **lookdev 第2回（ForceAttack 実秒化後）**: windup 赤リング + 振りかぶり / 叩きつけ二重衝撃球 +
    画面全体の赤フェード / 消滅（沈下）+ 深い赤 / respawn 明転を**各瞬間のスクショで確証**
    → 証跡 4 枚を `assets/preview/F1/lookdev_v71/` に保存（**設計変更2 の前提 (a) の CC 側検証**。
    最終検収 = Ric 実走）。
  - **終了画面（xgear.SessionSec 18 で早回し）**: [SESSION] end 発火・入力凍結・SESSION END
    サマリ + [Enter]/[Esc] 行の表示をスクショ 4 枚で確認・40s スモーク完走・NaN 0。
  - **XGear_Handling ベンチ回帰**: チャージブースト導入後も `xgear_bench_check.py` **8/8 ALL PASS**
    （accel 1.90s / turn R 0.63m / dash Δv 6.26 / burst 1.30→1.05 / bounce 45 帯外 0 / grind 20 /
    NaN 0 / 完走。AutoPilot の各計測区間は Shift 非保持のためブーストは干渉しない — 実測で確認）。
## v9.1（Ric 実走所見 = 録画 + 設計ディレクター映像所見 / 2026-08-16。cpp build tag = v9.1）

> 検収記録: Ric 総評「**良い感じ**」。執行チェーン（予測リング→着弾→赤フェード+結晶片）は録画内で完走確認。
> 新アリーナ・×1.5・カメラ v2 = 方向性維持。

- **不具合18（地底スタート）**: 特定 = v9 罠②の変種ではなく、**PlayerStart のビルド時トレースが
  南スポーク橋を外して default 30m に落ち、ランタイムの 10m 下方トレースがデッキ（±13m 段差）に
  届かず奈落へ沈降**する複合。修正3点 = ①スポーン/リスポーン時に **SnapToGroundTop**（上空 300m からの
  下方トレースで最上面へ接地・[SPAWN] ログで機械証明）②スポーン直後 1s の**地形下検知セーフティ**
  （上面が頭上にあれば復帰）③移動ホバーの下方トレース 10m→**50m**。
  検収 = `xgear.RespawnTest 10`（10 連 強制執行→リスポーン・[SPAWN]「地上=OK」×11 + 各機スクショ）。
- **不具合19（機体の上反り）**: 機構 = **キー別メッシュ軸差の吸収**（`GearMeshPitchDeg(Key)` →
  Body 相対ピッチへ毎 Tick 適用）。補正値は RespawnTest の全 6 機スクショ実測で確定する
  （計測結果は下記検証欄）。
- **設計変更6（機微性 = 初速から速い / エアライド原点回帰）**: g = **0.80 + 0.20·r^γ**（ベース底上げ）
  / a_acc **×2.7**（0→巡航 ≈1s）/ ω0 **×1.25** + **低速旋回ボーナス ×(1+0.6·(1−v/vmax))**。
  Shift トグル維持。**Clash 影響評価 = RPMn 分布不変（速度写像のみ変更）→ 数式・D-1 実測域とも無影響**。
  docs/18 §2.1 に転換理由（Ric 体感裁定）を明記。
- **設計変更7（オブジェクト跳ね返り）**: 境界壁（XG_WALL タグ）以外 = **e_n 0.60・RPMn 損失 ×0.4・
  ヒットストップ 0.03s・火花・カメラキック小**（「ぶつかっても止まらない」）。docs/18 §5.1 改訂。
  検収 = F-1 スモークの [HND] obj反発 ログ実測（ベンチのコリドー壁は従来判定のまま = 8/8 不変）。
- **床可読性 + サイリウム粒**: 白飛びの主因 = **霧インスキャッタの加算（薄紫）** → SKY v4 =
  霧 0.020→0.011・霧色を暗く（0.10,0.06,0.24）・sun 2.4 / sky 0.8（EV/bloom/EV0 基準は不変）。
  + **AXGearGroundDots** = 決定論リング配置（15m 間隔 ×36 粒・ゾーン色 4 層 ISM・接地トレース・
  弱発光 2.2 = 路面マーカー）。「暗い床 + 光の粒 + 反射」の三層。before = lookdev_v9 / after = v9.1。
- **検証結果（CC 自走）**:
  - **不具合18**: RespawnTest 実測 — 初回リグは免疫中の空振りを数え 7 実リスポーン/試行 10 だったが、
    **実リスポーン 7/7 すべて「[SPAWN] 地上=OK」・地上=NG 0・セーフティ発動 0**。リグを修正
    （免疫/死亡中は非カウント）して**真の 10 連再測 → 下記**。
  - **設計変更7 実測**: [HND] obj反発 ×多数（e_n 0.60・RPMn 低下は 0.64→0.69 級 = 軽微 ✓
    「ぶつかっても止まらない」成立。自走機がクリスタル群でバウンドし続ける絵を実写確認）。
  - **床三層**: SKY v4 で空・床が暗転し結晶が光源として立った（lookdev_v91/ 実見）。GroundDots 403 粒配置。
  - **ロースター巡回**: リスポーン後に赤系 R01 へ切替を実写確認（shot_01 = 赤機体）。
  - **機微性**: Handling ベンチ **8/8 ALL PASS**（accel 期待値は新 a_acc/g から自動導出 = 帯内。
    RPMn 分布不変の設計評価どおり）。NaN 0 全ラン。
  - **真の 10 連リスポーン（リグ修正後・92s ラン）**: **[SPAWN] 地上=OK 12/12・地上=NG 0・
    セーフティ発動 0** = 不具合18 検収クリア。同ランでロースター **全 6 キー ×10 回巡回**をログ実証
    （R01→02→R02→03→R03→01→…）。機体の傾きは最終スクショ 12 枚で再現なし
    （キー別吸収ノブ実装済み — Ric 実走で再発したら機体名から即補正）。

## v9（フィールド刷新 = field.glb 基準 / 2026-08-16。cpp build tag = v9.0。正典 = docs/23）

- **タスク3（フィールド刷新）**:
  - 【暫定裁定 V9-1】アリーナ直径 **420m**（Import 実効 scale 428.57・根拠 = docs/23 §2:
    F-1 導出の踏襲 / 全高 94m が MEGA_SPIRE 帯と整合 / Guardian 12m がリム壁と同格の画角）。
  - 【暫定裁定 V9-2】管轄方位（90/210/330）は数理のまま維持 — スポーク橋との厳密整合は求めない。
  - **撤去 13 ファイル**: tools/f1_terrain.py・tools/f1_preview.py・assets/stages/STAGE_F1_TERRAIN.glb・
    blockout_r1/r2 プレビュー4枚・dusk_r3 系 Blender 黄昏シム6枚（docs/16 §2b-2 で代用禁止済みの遺物）。
    docs/16 §5・README_f1 の参照を同期更新。docs/17 旧カテゴリは凍結 note（削除しない）。
  - **manifest v2（2.0.0）**: プロキシ 12 カテゴリ全廃 → **CRY_LANDMARK ×6 のみ**
    （中央祭壇 48m / 巣コア 30m×3 / 中立 20m×2 = cry1.glb・docs/23 §4）。
  - **07 v3**: field.glb/cry1.glb インポート（complex-as-simple・Nanite 無し = 完全コリジョン優先）・
    接地 = エディタ内ライントレース（旧 ground_m 解析ミラー廃止）・ゾーン色ポイントライト・
    グラウンディング（埋め込み 0.15m + ContactShadow 0.06 = docs/23 §5）・PlayerStart = 南スポーク (0,-170)。
- **タスク5（機体スケール）**:【暫定裁定 V9-3】×1.5 は**判定も比例**（EvolutionScale = R-3「見た目=判定」維持。
  ClashPower に半径項なし・D-1 スイープは半径のみ変化 = 数式/実装原則とも不変。
  副作用: Warden 攻撃範囲 7m が相対的に狭まる = 回避有利方向・PE 接触は取りやすく = 狩り有利方向）。
  **リスポーンごとに GM 系 6 キー巡回**（EVO_01→R01→02→R02→03→R03。解釈 = テスト効率 +
  機体選択の前段 — **[F]揺らぎ: 特定機体固定が意図なら指示を**）。敵機体も ×1.5。
- **タスク4（接地移動）**: PE = トレース接地 + 傾斜姿勢（法線 slerp 6/s）。Guardian =【暫定裁定 V9-4】
  接地 + 歩行最小表現（ストライド 7m の bob 0.45m・ロール ±2.5°・**足の接地ごとに衝撃輪 4m**）。
  本格歩行アニメ = P3+（既録のまま）。docs/19 §5b-1。
- **タスク1（カメラ v2）**: アーム 5.2 / 高さ 1.6 / ピッチ −8・ドリフト遅延 ×0.65 + バンク ±4°・
  速度/加速度連動 微振動（決定論・既定控えめ）・ブースト/接敵の寄り。docs/18 §8a。
- **タスク2（軌道予測）**: 着弾点 = 位置 + 速度×0.9s。**windup リングは予測着弾点に表示**・命中判定も
  着弾点基準（= リングが示す範囲そのもの）・着弾に紫の地面噴出（動画のハンマー叩きつけ）。
  **原則「予測は読める予測でなければならない」を docs/19 §5b-2 に正典化**。命中率実測 = 下記検証。
- **タスク6（視点切り替えブースト）**: 案X（RMB 後方視点中の点火 = +3m/s）/ 案Y（V = 視点即時リセット）
  併装・個別 CFG — Ric 実走で選定（docs/18 §8c。解釈違いなら [F]揺らぎ）。
- **検証結果（CC 自走 / lookdev 4 ラウンド + 実測3ラン）**:
  - **07 v3 完走**（カウント検証 OK・再ロード後トレース (60,0)→879cm = 実デッキ検出）・NaN 0 全ラン。
  - **実見**: 接写 = field1.JPG どおりの暗青結晶地表・赤い予測リング・歩行 Guardian・×1.5 機体 +
    カメラ v2 の画角すべて成立（lookdev_v9/ + target_compare/cmp_06〜08）。
    ⚠ 遠景/低テクセル域の床が白味に寄る（霧 + 素材のテクセル密度差）→ **v9.1 質感候補**
    （テクスチャ 4K クランプは適用済み。追い込みは MI/霧調整）。
  - **[PERF]**: 実 RHI lookdev 平均 17.9ms（56fps 相当・起動ヒッチ込み）/ nullrhi 1.3ms。
    Nanite 無し（完全コリジョン優先 = docs/23 §2b 罠①）。60fps 常時化が要るなら
    「Nanite ON + トレース用の不可視コリジョン板」の二層方式を v9.1 候補として提案。
  - **命中率実測（xgear.APMode 1/2・各 150s）**: 直進 = 命中1/空振り0、変針 = 命中1/空振り0 —
    **統計比較は攻撃機会の欠乏で不成立**。ただしこれ自体が最重要発見:
    🔴 **v8.1 の v_max +25%（10 m/s）が WardenChaseMps 10（凍結調整枠・裁定3）と並び、
    Guardian が直進機体に追いつけなくなった**（攻撃は壁際で減速した時のみ発生）。
    → **提案: WardenChaseMps 13（機体比 1.3）で再測**（裁定3 の凍結値のため Ric 裁定待ち。
    予測攻撃そのものの機能は ForceAttack 経路で機械証明済み = リング位置・予測点判定・着弾噴出）。
  - **Handling ベンチ 8/8 ALL PASS**（フィールド変更の影響なし = 独立性確認）。
- 罠4件（docs/23 §2b + メモリ記録）: 自動 Nanite / 同一実行内スポーンに物理なし（保存→再ロードで解決）/
  HitResult アクセサ版差 / 8K テクスチャのストリーミング枯渇。

## v8.1（Ric 検収 **100/100（初の満点）** の所見反映 / 2026-08-16。cpp build tag = v8.1）

> 検収記録 = docs/16 §8d。**アート方向性 + スロット制アーキテクチャは本検収で確定**（docs/20 §5 も更新）。

- **不具合17（敵の謎高速回転）— 特定過程**:
  容疑3件を机上検証 → ①SENTRY 追尾 45°/s = 低速で読める設計値・非該当 ②Showcase 巡回残存 =
  Mob::Tick は AActor::Tick 直呼びで Showcase Tick を跨いでいる・非該当 ③**Mob の向き補間 = 該当**。
  真因 = `MoveGround()` が**毎 Tick 瞬時スナップ回転** + **接近停止距離なし**: CHASE の目標 =
  プレイヤー中心のため、接触距離まで来ると毎フレーム目標を跨ぎ、向きが ±180° 反転し続ける =
  「謎の高速回転」。修正3点 = ①接触維持距離で停止（自カプセル半径 — スイープ円は届く = 狩りやすさ不変）
  ②向きはレート制限 `MOB_TurnDeg` 220°/s（ALERT/SENTRY 系の瞬時スナップも同様に）③移動ステップを
  残距離でクランプ（跨ぎ根絶）。
- **設計変更3（PE 純化）**: `xgear.PEAttack` 既定 0（WINDUP=0 をログで確認・攻撃仕様は凍結保存）。
  mass/edge 新列を FMobSpec に追加し Showcase::MakeParty へ接続（表 = docs/19 §5。SPIDER 0.85/0.90 〜
  TITAN 1.40/1.20）。数式・弱点倍率・社会 aggro・リーシュは不変。
- **設計変更4**: 4-1 v_max +25%（比率維持）/ 4-2 見た目回転の速度連動（idle 30% + 速度 70%・判定不変）/
  4-3 **B = 純ブレーキ・Ctrl = テクニカル**（ドリフトは Ctrl のみ = 役割分担提案 → docs/18 §7 追記）/
  4-4 **Shift = トグルブースト**（BoostRampSec 1.2 で低速から急加速・Energy 枯渇で自然解除・
  AutoPilot は保持型のまま = ベンチ再現性維持）。docs/18 §2.2 再改訂 + §12e。
- **設計変更5（R = ロックオン二段）**: ソフト既定（▶名前◀ 強調 + 画面端 LOCK インジケータ +
  カメラ緩バイアス ±22°・機首不介入）/ `xgear.HardLock 1` = カメラ+機首完全追尾。
  **蟲毒原則1 との緊張を docs/18 §8b に記録 — Ric 実走比較で最終裁定**。
- **追加**: 発光光量 −44%（Ore emis_k 5.0→2.8 = M_F1_Ore2_*。before = lookdev_v8 / after = lookdev_v81）/
  **G-15 前倒し完了**（プレイヤー = GM_EVO_01_ai・エージェント = GM_EVO_R01_ai fallback 付き・
  判定はカプセル/スイープ円のまま）。
- **自己検証**: F-1 45s lookdev = mass/edge 適用ログ・WINDUP 0・一撃執行チェーン + [B3]⑥ 健在・
  NaN 0・G-15 メッシュ/光量をスクショ実見（lookdev_v81/）。**Handling ベンチ 8/8 ALL PASS**
  （期待値は実測 v_max から自動導出 = accel 2.38s vs 期待 2.51s @ v_tgt 7.5。§10 の帯判定は健全）。
- 提案枠（実装せず起票 = docs/22 §2b）: P-1 軌跡乱流化（推奨）/ P-2 ブースト画面演出 / P-3 狩り手応え同期。

## v8（完成形リファレンス動画の解析と全面反映 / 2026-08-16。cpp build tag = v8.0）

正典: **docs/21**（解析 = タイムライン/分類 a-h/差分表 G-1〜14/不採用/8刃裁定材料）・
**docs/22**（工程表）。実装は全て `xgear.VisualV8`（-1 = F-1/Handling 自動 ON）で隔離 = **VSlice/V0 不変**。

- **解析**: ffmpeg（imageio-ffmpeg 導入）で 15.04s 動画を 1fps 全15枚 + 0.5s×30 コンタクトシート +
  重要カット/クローズアップ抽出 → CC 実見。設計ディレクター観察と突合 = **一致（構造・順序・意味付け）**+
  **相違3件**（HUD は観察よりさらに極小 = ネームプレートのみ / Guardian 登場は t≈5.5 で中景 +
  ワイド見せカット / 軌跡は状態表現を兼ねる）+ **追加発見10件**（破砕3段構成・読める暗さ =
  床反射×アンダーグロー・アーチ連続配置・被弾でプレート変化・下1/3構図 等 = docs/21 §2）。
- **即日実装（G-1〜G-10）**:
  - 鏡面床 `M_F1_TerrainMirror`（roughness 0.08）+ SkyLight/EV は v7.1 基盤のまま成立。
  - 機体アンダーグロー（陣営色 PointLight 青/赤）+ **速度光軌跡**（`UXGearTrailComponent` =
    エミッシブ ISM リボン。DrawDebug 線は反射に映らないため実メッシュ = 床に映る）。
  - **執行 = 結晶片の雲** `AXGearShardBurst`（ISM 42片 + コア閃光源・3段 = 閃/放射/滞留 2s・
    [B3] 要素⑥ログ・被執行者の陣営色）。PE 撃破も橙バーストで統一。
  - **キルカメラ** `StartKillCam`（視線ヨーのみ FixedTurn 200°/s で寄せて戻す・移動は奪わない・
    KillCamSec 2.0・範囲 80m。他機執行 + PE 撃破で発火）。
  - **ネームプレート + HP バー** `AXGearHUD`（Canvas 直描画・敵機 = 赤 ENEMY X-GEAR / PE = 橙 /
    Guardian = 紫 HP なし）+ **極小 HUD**（バー3本 + SESSION + R-3 警告 + build tag。
    **F1 = デバッグ HUD トグル** / `xgear.DebugHud`）。V-0 検品ラベルは VisualV8 中のみ非表示。
  - カメラ動画寄せ（Arm 7.0 / Height 2.1 / Pitch −11 = 機体下 1/3・地平線を見せる）。
  - Warden 叩きつけデバッグ球は v8 極小モードで非表示（役割 = 結晶片バーストへ。windup 赤リングは不変）。
- **世界観スロット +20（manifest 1.1.0 = 161）**: RING_ARCH 6（回廊門 2連×3・下部 80° 開口の
  縦円環セグメント）/ TIER_PLATFORM 6（3段スタック）/ CRYSTAL_SPIRE_TALL 8（細長尖塔）。
  docs/17 §1b に発注仕様追補（+5 モデル・発注は Ric 判断）。
- **実測で潰した罠2件**: ① ISM 用マテリアルに `used_with_instanced_static_meshes` が無いと
  **黙って Default Material（灰色）に落ちる**（ログの Material Warning で検知 → 07 が既存材にも追付与）
  ② RING_ARCH の環の面が進行方向に対して縁向き（perp 軸 90° ズレ）→ manifest yaw を通行方位に修正。
- **v8 自己検証（lookdev 4 ラウンド / CC 実見。証跡 = assets/preview/F1/lookdev_v8 + target_compare）**:
  類似度チェックリスト（docs/21 §7）:
  | # | 項目 | 判定 |
  |---|------|------|
  | 1 | 床に構造物の映り込み | **YES**（尖塔・発光門・鉱石が鏡面床に映る） |
  | 2 | 機体軌跡が床に映る | **YES**（青軌跡 + 床反射 = cmp_02） |
  | 3 | 敵ネームプレートが読める | **YES**（ENEMY X-GEAR 赤 / PE 橙 + HP バー） |
  | 4 | 執行時に結晶片が舞う | **YES**（[B3] 要素⑥ + 実写・被執行者の陣営色） |
  | 5 | キルカメラが敵の死を映す | **PARTIAL**（実装済み・無人ランでは他機の死が発生せず実写なし → Ric 実走で確認） |
  | 6 | Guardian を見上げる構図 | **YES**（v7.1 証跡 + v8 でも成立。歩行アニメは無し = G-13 北極星） |
  | 7 | 暗所でも地形輪郭が読める | **YES**（発光 + 床反射の二重化。不具合14 の検収を上書き強化） |
  既知の残差: 自機/エージェントの見た目が基本形状のまま（F-1 は 06 のメッシュ割当が無い）→
  **G-15 として docs/22 短期に追加**（GM_EVO_ai メッシュの F-1 適用）。8刃シルエットは裁定待ち（G-11）。
- **暫定裁定**:
  - V8-1: 8刃問題は**案B 先行**（残像・軌跡で視認性 = 実装済み・案A の上位互換前段）。発注判断は Ric（docs/20 §6-9）。
  - V8-2: CAM v8 値（7.0/2.1/−11）は動画準拠の CC 初期値 — 体感調整枠。
  - V8-3: キルカメラは「視線のみ」方式（SetViewTarget 切替は操作阻害 = R-7 但し書きに抵触するため不採用）。
  - V8-4: 極小 HUD でもスイープ円・windup リング等の世界内テレグラフは維持（R-3 は HUD ではなく世界で守る）。
- 罠（v7.1 実測・2件）:
  - 🔴 **Bash（MSYS）から `--map /Game/...` を渡すとパス変換で `C:/Program Files/Git/Game/...` に化け、
    マップロード失敗 → 7 秒即終了**。ready の UE 引数付き実行は PowerShell から行う。2回誤診した。
  - ⚠ UE の終了処理最後（Game engine shut down 後の静的破棄）に AV クラッシュが出ることがある
    （ゲームプレイ・計測データには無影響 = 完了後）。完走判定はプロセス exit code でなく
    ログマーカー（[SMOKE] end / 正常終了）で行う。Ric の -game 終了時にクラッシュレポータが
    出た場合はこれ（実害なし・頻度をウォッチ）。
