# tools/ue/ — UE5 側スクリプト（P2 / 単一真実源はリポジトリ側 / 対象 = **UE 5.7.4** / プロジェクト = **C:\UE\XGear5**）

> 方式（HANDOFF 記録済み）: UE 用 MCP 未導入のため、**CC がここにスクリプトを書き、
> Ric が UE エディタで実行**する。GUI 作業はこの README の手順書 + スクショ検収。
> 実行: **Tools > Execute Python Script...** で各ファイルを選択（番号順）。

## 🔴 v2 再実行手順（2026-08-14 マテリアル白問題の修正後 / MI の手動削除は不要）

1. **01 (v2) を実行** — 既存の壊れた `M_XGear_Crystal` を自動で削除→再作成する。
   検収: マテリアルエディタで開き **エラー 0 件**（v1 は SM6 エラー2行が出ていた）。
2. **02 (v2) を実行** — 全 MI の親を張り直し、テクスチャを再割当する（冪等）。
   検収: ログの体ごとの `Color/ORM/NormalGL` 3行が全て **OK**。`FAIL`/`未検出` 行があれば
   `Texture2D 全名:` 行ごと CC へ貼る。
3. `XGear_AssetGallery` を**開き直す**（03 の再実行は不要 — アクタはメッシュ参照のみ）。
   検収: 白が解消し BaseColor + 発光が見えること。スクショを CC へ。

## タスクと方式の対応

| タスク | 方式 | ファイル / 手順 |
|--------|------|----------------|
| 1. マスターマテリアル `M_XGear_Crystal` | 🔧 **スクリプト**（失敗時は下の GUI 手順） | `01_build_master_material.py` |
| 2. Nanite 有効化 | 🔧 スクリプト（02 に内蔵） | `02_import_ai_assets.py` |
| 2. FPS 所感・Nanite 可視化 | 👁 **手動計測**（下記手順） | — |
| 3. AI 資産 15 体の一括インポート + MI 割当 | 🔧 スクリプト（再実行可能・冪等） | `02_import_ai_assets.py` |
| 4. 検証レベル XGear_AssetGallery | 🔧 スクリプト + 👁 スクショは手動 | `03_build_gallery.py` |

## 実行順と検収チェックリスト

1. **01 実行** → Content Browser に `/Game/XGear/Materials/M_XGear_Crystal` ができる。
   マテリアルを開き、**Emissive Color に配線がある**ことを確認（BaseColor→Desaturation→ランプ→×Intensity）。
   → APEX に `MI_XGear_APEX` を割当てて **Lumen の光の回り込み**（周囲の床がほんのり照る）をスクショ。
2. **02 実行** → Output Log の `=== 02_import_ai_assets 結果 ===` 以下を**そのまま CC へ貼る**
   （ERROR / SKIP 行が特に重要）。
   - Nanite 前後の計測: `stat fps` を出し、任意のメッシュの Nanite を一時 OFF→ON で所感比較。
   - 可視化: ビューポート **表示 > Nanite Visualization > Overview** のスクショ1枚。
3. **03 実行** → `XGear_AssetGallery` が開く。**高解像度スクリーンショット**（ビューポート左上メニュー）
   で全景 + APEX 寄りの2枚以上を CC へ。
   - 暗すぎ/明るすぎは `03` 冒頭の `SKYLIGHT_INTENSITY` / `EXPOSURE_EV` を変えて再実行（冪等）。

## タスク1 GUI フォールバック手順（01 スクリプトが失敗した場合のみ）

1. Content Browser で `/Game/XGear/Materials/` に Material を新規作成 → `M_XGear_Crystal`
2. TextureSampleParameter2D を3つ: `BaseColorTex`（Color） / `ORMTex`（Sampler Type = Linear Color） /
   `NormalTex`（Sampler Type = Normal）
3. 接続: BaseColorTex.RGB → Base Color / ORM.R → Ambient Occlusion / ORM.G → Roughness /
   ORM.B → Metallic / NormalTex.RGB → Normal
4. Emission: BaseColorTex.RGB → **Desaturation** → **Subtract**(B = ScalarParam `EmissiveThreshold` 0.45)
   → **Multiply**(B = ScalarParam `EmissiveHardness` 4.0) → **Clamp(0,1)** →
   **Multiply**(A = BaseColorTex.RGB) → **Multiply**(B = ScalarParam `EmissiveIntensity` 5.0)
   → **Emissive Color**
5. 保存 → Material Instance を作成し APEX の Color/ORM/NormalGL を割当

## 既知の前提・注意

- 🔴 **Uniform Scale = 100**（m→cm）で glTF をインポートすること（APEX 疎通時と同じ設定。
  02 は自動インポートだが、初回に既定値として保存しておくと確実）。
- glb 側に **Emissive チャネルは無い**（docs/13 §7b）。発光はこのマテリアルの明部抽出が唯一の光源表現。
- `MON_PRISM_SENTRY` は Shaded 焼き込み（ORM/Normal 欠落）。**Lumen 下での二重照明の見え方を
  スクショで確認**するのが UE 採否判定の材料（HANDOFF §5c）。
- ThirdPerson テンプレートのゲームロジックは触らない（Ric 指示）。
- スクリプドは v1 = 初回実行でのシェイクダウン前提。**エラーはログごと CC へ**。
