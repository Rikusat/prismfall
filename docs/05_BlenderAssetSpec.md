# PRISMFALL — Blender アセット仕様書（P1 実行仕様）

> 対象: **Blender + Geometry Nodes + blenderMCP** で作るアセット群を、着手可能なレベルまで具体化する。
> 位置づけ: **UE を触れない現状で、Ric が唯一実行できる実装フェーズ（P1）**。
> 前提: `DesignDecisions.md`（視点 65°）/ `SystemSpec.md`（データスキーマ）を継承。
> 原則: **Blender は「形」だけ作る。マテリアル・屈折・発光・破砕挙動は UE 側**（プレビュー用の仮マテリアルは可）。
> Document version: v0.1

---

## 0. 接続セットアップ（PolySerf 実績の再利用）

| 項目 | 値 / 手順 |
|------|----------|
| MCP サーバ | `uvx blender-mcp`（port 9876） |
| Blender アドオン | blender-mcp 有効化 → パネルで Connect |
| 接続元 | Claude Desktop or Claude Code |
| 既知の罠 | Windows 日本語ユーザ名パス（PolySerf で対処済）/ ポート占有 → 別プロセス確認 |
| **ハンドシェイク検証（最初の1タスク）** | 単純 Cube を1個生成させ、MCP 経路が生きていることだけ確認してから本番へ |

---

## 1. 命名規約（＝ SystemSpec の DataTable と結ぶ単一真実源）

**形状 ID は DataTable の `blade_key` / `core_id` 等と完全一致させる。** ここがズレると全部崩れる（removed_api.json 方式の思想）。

```
ブレード : BLADE_L{len}_T{thick}_F{facet}      例) BLADE_L3_T2_F2
マシン   : GM_{NAME}                           例) GM_TRIEDGE  ※旧 CORE_* は廃止
クリスタル: CRYS_{size}_{shape}                  例) CRYS_M_cluster
モンスター: MON_{type}                           例) MON_GOLEM
ワープ   : WARP_gate_{variant}                   例) WARP_gate_bi
破砕     : FRAC_{source}_{density}               例) FRAC_blade_hi
```

- 添字は enum（下表）。**Blender オブジェクト名 = エクスポートファイル名 = manifest キー = DataTable キー**、を一本化する。

---

## 2. アセット別 GN 仕様

### A-1. ブレード（最重要・パラメトリック量産）

**単一 GN ツリーで全形状を生成する。** これがゲームの「奪う多様性」の物量を支える。

| パラメータ | enum / 値 | ゲーム的意味（SystemSpec） |
|-----------|-----------|---------------------------|
| Length `L` | L1=60, L2=90, L3=120, L4=160 | リーチ（AngleFactor 適用前の当たり範囲） |
| Thickness `T` | T1=0.2, T2=0.4, T3=0.6 | `durability_base`（割れにくさ） |
| Facets `F` | F1=4, F2=6, F3=8 | `edge_sharpness` + 見た目の輝き（レアシグナル） |

**GN ツリー設計**
```
Input: 板メッシュ（薄い四角）
 ├ Length   → Y方向スケール（先端に向けテーパー）
 ├ Thickness→ Solidify（厚み）
 ├ Facets   → 先端のベベル/カット分割数（面数）
 └ Output: 上半球ディテール優先（視点65°・底面簡略可）
```
- **量産**: `L(4) × T(3) × F(3) = 36 形状` を一括書き出し。
- **レアは形状に焼かない**（tint/effect は UE の DT_Blades 側）。Blender は純粋に geometry。
- ⚠️ 薄板は破砕映え最優先。Facets が破片の三角形状（image1）に直結するので、GN の cut 方向は放射状破断を意識。

### A-2. ギアマシン（本体・**v0.5: 6機体**）

**v0.5**: 6機体クラス制に確定（ArtDirection §5b）。**スロットは全機体3枠**（等角120°配置）。

| machine_id | クラス | シルエット方針 |
|-----------|--------|---------------|
| GM_SPINNER | ASSAULT | 円盤ギア + 左右対称ブレード。バランス万能・素直な輪郭 |
| GM_TRIEDGE | ASSASSIN | 三角トライギア（concept②準拠）。鋭利・軽量感 |
| GM_RINGBLADE | DEFENDER | リング型・厚い外周。重厚な受け |
| GM_XGEAR | ALL_ROUNDER | X字4方向の張り出し。攻守バランス |
| GM_STARBLADE | ARTILLERY | 星型多点。広範囲・砲台的な佇まい |
| GM_COREDRILL | DESTROYER | 中央ドリル突起 + 重厚外周。金/オレンジ映え |

- **共通設計**: 中央ハブ（歯車 + 発光コア）は共通モジュール。機体差は**外周輪郭とハブ装飾**で出す（量産効率）。
- ブレード装着ソケットは **3ソケット・120°等角**、原点基準（UE Socket 用に規則性厳守）。
- GN パラメータ `hub_style` / `rim_profile` を切替えて6機体を派生させると効率的。

### A-3. クリスタルノード（image2 準拠・成長リソース）

```
GN: Distribute Points on Faces（母数メッシュ = 小球/岩）
 → Instance on Points（多面体クリスタル単体）
 → Random Rotation / Scale で自然な群生（image2 の密集感）
 → Size パラメータ: S / M / L（CRYS_S/M/L）
```
- 単体クリスタルは低ポリ多面体（UE で Nanite + 屈折を載せる前提）。
- image2 のエメラルド/サファイア/アイスの**混色は UE マテリアルで**。Blender は形のみ。

### A-4. 破砕プリセット（image1 準拠・R-7 最優先）

| 手法 | 用途 |
|------|------|
| Cell Fracture（アドオン） | ブレード/クリスタルの破断片を事前生成 |
| GN シャッター | 放射状に三角破片を飛ばす分布を定義 |

- 出力は **Niagara メッシュパーティクル用の破片メッシュ群**（`FRAC_blade_hi` 等）。
- 密度違い（lo/hi）を用意。lo = 遠景/軽量、hi = キル演出。
- ⚠️ **「Blender で焼く vs UE で動的破砕」は未決（I-1）** → 両パス比較用に、まずプリセット破片を用意して UE 側 Niagara で試す。

### A-5. ワープゲート素体

```
GN: Ring（トーラス的枠）+ 内側の平面ディスク（穴）
 variant: bi（双方向）/ one（一方通行）/ rand（ランダム）
```
- **屈折する渦の見た目は UE**（スクリーンスペース屈折）。Blender は**枠 + 穴の素体のみ**。
- 一方通行/双方向は見た目差分（矢印的ジオメトリ等）で識別可能に。

### A-6. モンスター素体

| monster_id | 素体方針 |
|-----------|---------|
| MON_ENERGY_ORB | 発光オーブ（5P・最小・浮遊） |
| MON_CRYSTAL_SPIDER | 蜘蛛型・多脚の小型（10P・機敏） |
| MON_CORE_MINION | 小型人型クリスタル兵（15P・群れ） |
| MON_SHARD_GOLEM | A-3 骨格の中型ゴーレム（30P・弱点コア可視） |
| MON_ELITE_GUARDIAN | 重装エリート（100P・威圧感） |
| MON_CRYSTAL_LORD | **BOSS**。大型・荘厳・image2 の密集を最大化。一目で「特別」と分かるシルエット（300P） |

### A-7. ステージモジュール（**v0.5: 6ステージ**）

6ステージをモジュラーに構築（ArtDirection §5c）。**実装コスト順に着手**。

| stage_id | 構成方針 | コスト |
|---------|---------|-------|
| STAGE_CRYSTAL_FACTORY | 工場構造物 + エネルギーコア配置 | 低 |
| STAGE_SHATTERED_PLAINS | 巨大クリスタル林立 + 段差地形 | 低 |
| STAGE_NEON_CITY_RUINS | 崩壊都市キットバッシュ・狭通路/遮蔽 | 中 |
| STAGE_ENERGY_CORE | 中央大型コア + 円形フィールド | 中 |
| STAGE_GRAVITY_LAB | 実験施設 + 浮遊プラットフォーム（重力変化はUE側） | 高（後回し） |
| STAGE_ABYSS_GATE | 中央大ゲート + 外周危険エリアの境界表現 | 高 |

- **キットバッシュ方針**: 共通モジュール（床タイル/柱/配管/破片/フェンス）を作り、組み合わせでステージ差を出す。個別モデリングは避ける。
- **P1 では 01/02 の2ステージ分のモジュールのみ**作る（全6作らない＝スコープ管理）。
- Blender は**環境素体**。ライティング/反射/屈折/重力ギミックは UE。

---

## 3. エクスポート設定（Blender → UE パイプライン）

| 項目 | 設定 |
|------|------|
| フォーマット | **glTF 2.0**（`.gltf`/`.glb`）推奨。FBX は代替 |
| スケール | 1 unit = 1m（UE と一致）。原点 = オブジェクト中心 |
| 適用 | Transform 適用、Modifier/GN 適用（ベイク）してから書き出し |
| マテリアル | **持ち込まない**（スロット名だけ残す）。UE で M_Glass_Prism 割当 |
| 法線 | 上半球優先。両面不要な底面は簡略 |
| 命名 | §1 規約厳守（ファイル名 = オブジェクト名 = manifest キー） |
| Nanite 前提 | 高密度可（UE インポート時 Nanite 有効化）。ただし破片は適正ポリ数に |

---

## 4. MCP 生成ワークフロー（1 セッション 1 アセット）

```
1. Claude が GN 設計 + パラメータを自然言語/スクリプトで指定
2. blenderMCP が Blender にノードツリー/スクリプト注入
3. Ric が Blender で目視確認 ── 承認ゲート ──
4. 承認後、§3 設定で glTF エクスポート
5. asset_manifest.json に登録（キー・パラメータ・パス）
6. → 次アセットへ（前アセットは触らない = 1タスク規律）
```

- **A-1 ブレードだけ例外**: 1 ツリー確定後は 36 形状を**バッチ量産**（パラメータ振りループ）。承認は「ツリー1個」に対して行い、量産は自動。

---

## 5. P1 完了の定義（Definition of Done）

- [ ] MCP ハンドシェイク検証済み（Cube 1個）
- [ ] A-1 GN ツリー確定 → 36 形状バッチ書き出し
- [ ] A-2 コア 3 種（ソケット規則配置）
- [ ] A-3 クリスタル S/M/L
- [ ] A-5 ワープ素体 3 variant
- [ ] A-6 モンスター 3 種素体
- [ ] A-4 破砕プリセット lo/hi
- [ ] 全アセットが `asset_manifest.json` に登録（キーが DataTable と一致）
- [ ] 🚪 承認ゲート: image1/2 の質感基準を満たすか Ric 判定

---

## 6. P1 の最初の 1 タスク（推奨）

> **「MCP ハンドシェイク検証 → A-1 ブレード GN ツリーの確立」**

理由: ブレードは (a) 物量が最大（36形状）、(b) ゲームの核（奪う多様性）、(c) 破砕映えの主役。ここのパラメトリック ツリーが立てば、残りアセットは同じワークフローの反復になる。

承認をもらえれば、次セッションで **blenderMCP に投げる GN 構築の具体スクリプト/指示** に落とし込む。
