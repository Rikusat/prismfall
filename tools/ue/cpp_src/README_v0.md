# V-0 — 検証平面 F-0 + AI 機体巡回（実機確認手順）

> 目的は (a) フィールドの成立確認 (b) AI モデルの実スケール検品 の2点のみ。
> コアループ（回転→ClashPower→失速→Guardian 執行）は**含まれていない**（Ric の除外指定どおり）。

## 🔴 v4.2（2026-08-15d）— 不具合5（Phase 切替不動作）の修正。まずこの節から

**根本原因**: `AGameModeBase` は既定で Tick しない。v4.1 は Tick override だけがあり
**有効化を忘れていた**ため、CVar 監視・P キー・ApplyPhase のすべてが一度も実行されなかった
（傍証 = ACTIVE ログはあるのに「Phase N 適用」ログが不在）。v4.2 で有効化 + 段階ログを追加。

**再実行と検収（Output Log の以下4行が全部出ることが機械判定基準）**:
1. `=== XGearV0GameMode ACTIVE ===`（起動）
2. `XGearV0: Phase 2 適用 (経路=BeginPlay(初期適用)) | 対象: 検品 N / 巡回 M | ...`
   — **M=20 でなければ巡回アクタの配置自体が欠けている**（04 v3 のログでどのリングかが分かる）
3. `XGearV0: Tick 稼働確認`（切替経路が生きている証拠）
4. P キー or `xgear.V0Phase 3` →
   `XGearV0: 切替要求検知 2 → 3（経路=…）` + `Phase 3 適用 ... 読み戻し不一致 0`
- P キーとコンソールは**同一変数 `GXGearV0Phase` に合流**し、単一の比較→ApplyPhase を通る
  （経路差はログの「経路=」表示のみ）。
- アウトライナのアクタ数が PIE で数体増えるのは **PIE が動的スポーンするフレームワークアクタ**
  （GameMode / GameSession / PlayerController / PlayerState / CameraManager / Pawn 等）で正常。
  V-0 アクタの増減は上記2の 検品 N / 巡回 M で機械確認する。

## 🔴 v4.1（2026-08-15c）— シェイクダウン4件の修正

### PIE リセット手順（不具合1 / D-3 スパイク後は必須）

D-3 の「Play As Client / 2人」が残ると、**内部専用サーバが Server Default Map（ThirdPerson）で
起動して V-0 に入れない**（実測どおり。`xgear.V0Phase` が無反応なのも、消費者である
XGearV0GameMode / Showcase アクタがそのマップに存在しないため — CVar は書き換わるが誰も読まない）。

1. `04_build_v0_field.py`（v2）が実行時に **PIE を Standalone / 1人へ自動リセット**する。
2. 保険の手動確認: Play ドロップダウン ⋮ → **Net Mode = Play Standalone** / **Number of Players = 1**。
3. ✅ 起動検収（2つとも Output Log で確認）:
   - `=== XGearV0GameMode ACTIVE === map=XGear_V0...` が出る（出なければ V-0 は起動していない）
   - 出ない場合、Showcase アクタの番人が **実際の GameMode 名とマップ名をエラー表示**する
     （`🔴 XGearV0: GameMode が XGearV0GameMode ではありません (actual=...)`）→ その行を CC へ。

### スケールの数値判定（不具合2 /「測るべきものを測る」）

- **`05_v0_scale_check.py`** を実行（エディタ・PIE 不要）→ 全キーの実バウンディングボックス (m) を
  manifest（= docs/00 §5d.0 同期の単一真実源）と自動突合し、±10% 超の逸脱を一覧出力。
- **ratio 列で原因が機械的に切り分く**: ≈1.00 = アセット正常（見え方は正典寸法どおり） /
  ≈0.01 = Import Scale 100 未適用 / その他の一定倍率 = conform 漏れ。
- 📌 事前情報: manifest の確定寸法は GOLEM 1.6 / CRAB・SENTRY 2.14 / BEHEMOTH 2.69 m —
  「10m グリッドに対して 2〜3m 級に見える」は**正典どおりの可能性が高い**（APEX 20m との対比の錯覚）。
  数値が出れば確定する。

### ラベル（不具合3）

裏向きの2枚目 TextRender を追加 — **どの方向からも鏡文字にならず読める**（ビルボードではなく両面化）。

### frame 実測（不具合4）

- **初回 PIE のシェーダーコンパイル中の値は無効**（frame=122.8ms はこれ）。**2回目以降の PIE** で
  Phase 2 / Phase 3 の2点を計測すること（ゲート定義は docs/04 V-0 項）。

## 手順（git pull 後）

1. **コピー**: `tools\ue\cpp_src\XGear\` の中身を `C:\UE\XGear5\Source\XGear5\XGear\` へ上書きコピー
   （新規: XGearShowcaseActor / XGearV0GameMode。更新: XGearTuning / XGearPawn）。UE エディタは閉じておく。
2. **ビルド（cmd から）**:
   ```
   "C:\Program Files\Epic Games\UE_5.7\Engine\Build\BatchFiles\Build.bat" XGear5Editor Win64 Development -project="C:\UE\XGear5\XGear5.uproject" -waitmutex
   ```
   ⚠ エンジンのインストール先が違う場合はパスを直す（Epic Launcher の「オプション」で確認可）。
   従来どおり `.sln` から Development Editor でビルドしても同じ。
   ✅ 確認: 末尾 `Build succeeded` / 失敗時は赤い行を丸ごと CC へ。
3. **レベル構築**: エディタ起動 → Tools > Execute Python Script... → `tools\ue\04_build_v0_field.py`（**v4**）
   （再実行可能・冪等。🔴 ビルドより先に実行すると C++ クラスが無くて止まる。
   実行時に PIE 設定を Standalone / 1人へ自動リセットする）。
   → `/Game/XGear/Maps/XGear_V0` が開かれ保存される。
   ✅ v4 の検収: END バナーが「**正常終了・保存済み**」であること（🔴 例外ありの場合も**保存は実行される**が、
   トレースバック全文を CC へ）。GameMode/PlayerStart は構築の先頭で設定されるため、後段で落ちても失われない。
   リング spawn ログは **40m と 80m の2行**が必ず出る（40m の行が無ければ異常）。
4. **スケール数値突合**: `tools\ue\05_v0_scale_check.py` を実行 → START〜END を CC へ貼る（PIE 不要）。
5. **プレイ**: XGear_V0 を開いた状態で ▶ → Output Log で `XGearV0GameMode ACTIVE` を確認
   （出なければ §PIE リセット手順へ）。frame は**2回目以降の PIE** で計測。

## Phase 切替（キー1つ / コンソールどちらでも）

| 操作 | 効果 |
|------|------|
| **P キー** | Phase 2（整列検品）⇄ Phase 3（巡回）をトグル |
| コンソール `xgear.V0Phase 2` / `3` | 同上（直接指定） |

- 起動時は **Phase 2**（4×4 検品グリッド + REF 8m/12m 柱）。
- Phase 3 = 内周 40m×8体 + 外周 80m×12体 の等速巡回（EVO 6種 + SENTRY の循環。TITAN は巡回に入れない）。
- 切替は表示/コリジョン/Tick の有効化だけ（スポーンし直さない = 瞬時・決定論的）。

## 健全性ゲート（報告に必要な実測 / 🔴 2026-08-15 Ric 裁定で定義修正済み）

1. HUD 最下行が **`XGear cpp v4 (2026-08-15b)`** であること（v4 未満 = 古いバイナリ）。
2. **Phase 2 のスクリーンショット**（グリッド全景 + REF 柱が同一視界。高解像度スクリーンショット推奨）。
3. **frame 計測は2点**: **Phase 2（全種同時静止）と Phase 3（20体巡回）の両方**で
   HUD の `frame=xx.x ms`（≤16.7ms = 60fps）+ `stat fps` を記録。
   これは**シミュレーション性能ではなく Lumen 下の AI アセット描画コスト検証**であり、
   **Phase 2 の方が重い場合はアセット側の問題**として扱う（docs/04 V-0 項）。
4. Phase 3 で5分間連続稼働（安定確認）。⚠ `NaNResets=0` は**構造的保証で情報量ゼロ**
   （巡回は解析位置計算 = NaN が発生しえない）。**ゲート通過の証拠として報告しない**こと。
   NaN ゲートは縦切りの積分運動導入時に実効化する。
5. 検品所見: スケール・向き・材質がおかしいモデルの **ID と症状**をリスト化
   （REF 8m/12m 柱と `docs/00` §5d.0 の size_band を突合）。
   🔴 **異常が出ても即時停止しない — Phase 3 まで通してからリストで報告**（差し替え運用）。
   巡回から異常個体を外す時は `04_build_v0_field.py` の `PATROL_CYCLE` から除外して再実行（冪等）。

> ⚠ 既知の逸脱（縦切りでの「接触感」所見と切り分けるため明記）:
> **V-0 ではプレイヤーが機体をすり抜ける**（機体間 Ignore・Clash は算出表示のみ）。仕様どおり。

## 実装の要点（差し戻し防止の自己申告）

- 巡回は**円周ウェイポイント等速・決定論的**（位置は毎フレーム解析計算 = 積分なし・NaN 経路なし）。
  NavMesh / AI 知覚 / 追尾 / 攻撃は**不使用**。
- 機体同士のコリジョンは **Ignore**。プレイヤーとの **Clash 判定のみ有効**
  （D-1 と同じくダメージは算出・表示のみ）。
- 速度 CFG は `XGearTuning.h` の V0 節（EVO_01/R01=6 / EVO_02/R02=8 / EVO_03/R03=10 / SENTRY=5 m/s）。
- Guardian 出現・失速判定・PvP・ネット同期・保存・ロビー・敵攻撃は**未実装**（除外指定どおり）。
- TITAN は**検品グリッドには置く**（目的(b)「全種の実スケール検品」のため）が、巡回には入れない。
