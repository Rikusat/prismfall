# V-0 — 検証平面 F-0 + AI 機体巡回（実機確認手順）

> 目的は (a) フィールドの成立確認 (b) AI モデルの実スケール検品 の2点のみ。
> コアループ（回転→ClashPower→失速→Guardian 執行）は**含まれていない**（Ric の除外指定どおり）。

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
3. **レベル構築**: エディタ起動 → Tools > Execute Python Script... → `tools\ue\04_build_v0_field.py`
   （再実行可能・冪等。🔴 ビルドより先に実行すると C++ クラスが無くて止まる）。
   → `/Game/XGear/Maps/XGear_V0` が開かれ保存される。
4. **プレイ**: XGear_V0 を開いた状態で ▶（1人・Net Mode = Standalone でよい。V-0 はネット同期対象外）。

## Phase 切替（キー1つ / コンソールどちらでも）

| 操作 | 効果 |
|------|------|
| **P キー** | Phase 2（整列検品）⇄ Phase 3（巡回）をトグル |
| コンソール `xgear.V0Phase 2` / `3` | 同上（直接指定） |

- 起動時は **Phase 2**（4×4 検品グリッド + REF 8m/12m 柱）。
- Phase 3 = 内周 40m×8体 + 外周 80m×12体 の等速巡回（EVO 6種 + SENTRY の循環。TITAN は巡回に入れない）。
- 切替は表示/コリジョン/Tick の有効化だけ（スポーンし直さない = 瞬時・決定論的）。

## 健全性ゲート（報告に必要な実測）

1. HUD 最下行が **`XGear cpp v4 (2026-08-15b)`** であること（v4 未満 = 古いバイナリ）。
2. **Phase 2 のスクリーンショット**（グリッド全景 + REF 柱が同一視界。高解像度スクリーンショット推奨）。
3. **Phase 3 で5分間連続稼働** → HUD の **`NaNResets=0`** 維持を確認。
4. 同じく HUD の **`frame=xx.x ms`**（≤16.7ms = 60fps が条件）と `stat fps` のスクショ1枚。
5. 検品所見: スケール・向き・材質がおかしいモデルがあれば **ID と症状**をメモ
   （REF 8m/12m 柱と `docs/00` §5d.0 の size_band を突合）。

## 実装の要点（差し戻し防止の自己申告）

- 巡回は**円周ウェイポイント等速・決定論的**（位置は毎フレーム解析計算 = 積分なし・NaN 経路なし）。
  NavMesh / AI 知覚 / 追尾 / 攻撃は**不使用**。
- 機体同士のコリジョンは **Ignore**。プレイヤーとの **Clash 判定のみ有効**
  （D-1 と同じくダメージは算出・表示のみ）。
- 速度 CFG は `XGearTuning.h` の V0 節（EVO_01/R01=6 / EVO_02/R02=8 / EVO_03/R03=10 / SENTRY=5 m/s）。
- Guardian 出現・失速判定・PvP・ネット同期・保存・ロビー・敵攻撃は**未実装**（除外指定どおり）。
- TITAN は**検品グリッドには置く**（目的(b)「全種の実スケール検品」のため）が、巡回には入れない。
