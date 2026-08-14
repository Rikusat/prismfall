# tools/ue/ — UE5 側スクリプト（P2 / 単一真実源はリポジトリ側 / 対象 = **UE 5.7.4** / プロジェクト = **C:\UE\XGear5**）

> 方式（HANDOFF 記録済み）: UE 用 MCP 未導入のため、**CC がここにスクリプトを書き、
> Ric が UE エディタで実行**する。GUI 作業はこの README の手順書 + スクショ検収。
> 実行: **Tools > Execute Python Script...** で各ファイルを選択（番号順）。

## 🔴 v3 再実行手順（2026-08-14b / MI の手動削除は不要）

0. 🔴 **必ずリポジトリ内のファイルを選ぶ**: `C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\02_import_ai_assets.py`。
   UE プロジェクト側にコピーがあるなら削除（Recent の旧エントリにも注意）。
   実行されたファイルは冒頭の黄色バナー `=== 02_import_ai_assets v3 ... START === file=...` で確定できる。
   **このバナーが出ない = v3 が実行されていない**。
1. **01 (v2) は再実行不要**（実行済みならマスターは正常。エラー 0 件を未確認なら開いて確認）。
2. **02 (v3) を実行** — オーバーライドを `texture_parameter_values` 配列の直接セットに変更 +
   セット後の読み戻し検証つき。
   検収: START/END バナーの間を丸ごと CC へ。体ごとの `Color/ORM/NormalGL` 3行が全て
   **OK(読み戻し一致)** なら成功。`NG`/`未検出` があればその行と `Texture2D 全名:` 行を貼る。
3. `XGear_AssetGallery` を**開き直す**（03 の再実行は不要 — アクタはメッシュ参照のみ）。
   検収: 白が解消し BaseColor + 発光が見えること。スクショを CC へ。

> 💡 「ライティングなしでも白」の理由: 01 v2 の既定テクスチャ（白）が MI で上書きされないと、
> Emission の明部抽出が全開になり**白発光**する（Unlit は emissive のみ表示）。
> つまり現在の白は「マスター v2 は生きていて、MI の上書きだけ効いていない」状態の見た目。

## タスクと方式の対応

| タスク | 方式 | ファイル / 手順 |
|--------|------|----------------|
| 1. マスターマテリアル `M_XGear_Crystal` | 🔧 **スクリプト**（失敗時は下の GUI 手順） | `01_build_master_material.py` |
| 2. Nanite 有効化 | 🔧 スクリプト（02 に内蔵） | `02_import_ai_assets.py` |
| 2. FPS 所感・Nanite 可視化 | 👁 **手動計測**（下記手順） | — |
| 3. AI 資産 15 体の一括インポート + MI 割当 | 🔧 スクリプト（再実行可能・冪等） | `02_import_ai_assets.py` |
| 4. 検証レベル XGear_AssetGallery | 🔧 スクリプト + 👁 スクショは手動 | `03_build_gallery.py` |
| 5. **D-1 カプセルスイープ判定スパイク** ✅ 合格 | 🔨 **C++**（CC が書き Ric が配置+VS ビルド） | `cpp_src/`（手順 = `cpp_src/README_cpp_setup.md`） |
| 6. **D-3 40体帯域実測** ✅ 合格 | 🔨 C++ + 👁 PIE 計測（実測値 = `docs/04` P0） | `cpp_src/`（手順 = `cpp_src/README_netspike.md`） |
| 7. **V-0 検証平面 F-0 + 巡回検品** | 🔨 C++ v4 + 🔧 `04_build_v0_field.py`（ビルド→スクリプトの順） | 手順 = `cpp_src/README_v0.md` |
| 8. **縦切り V1**（コアループ4本柱 + [LOOP] 計測） | 🔨 C++ v5 + 🔧 `06_build_vslice.py` | 手順 = `cpp_src/README_vslice.md` / 計画 = `docs/15` |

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
