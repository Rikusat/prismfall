# PRISMFALL — Blender アセット仕様書（P1 実行仕様）

> 対象: **Blender + Geometry Nodes + blenderMCP** で作るアセット群を、着手可能なレベルまで具体化する。
> 位置づけ: **UE を触れない現状で、Ric が唯一実行できる実装フェーズ（P1）**。
> 前提: `DesignDecisions.md`（視点 65°）/ `SystemSpec.md`（データスキーマ）を継承。
> 原則: **Blender は「形」だけ作る。マテリアル・屈折・発光・破砕挙動は UE 側**（プレビュー用の仮マテリアルは可）。
> Document version: v0.1 → **v0.2（⑤モデルシートで実寸確定 / 接続構成を実測値に更新）**
> 🔴 **単位は実メートル**（1 unit = 1 m）。基準は `docs/00` §5b-1。

---

## 0. 接続セットアップ（**2026-08-12 実測 / 検証済み**）

| 項目 | 値 |
|------|----|
| 使うもの | **Blender 5.1 公式 MCP 拡張** `bl_ext.user_default.mcp`（Blender 同梱・Blender Lab 製） |
| Blender | 5.1.2 |
| リスナ | `127.0.0.1:9876`（blender.exe 自身が bind） |
| プロトコル | **null 終端 JSON** `{"type":"execute","code":...,"strict_json":true}\0` |
| 経路 | **`tools/bmcp.py`** → `uv run --no-project python tools/bmcp.py <script.py>` |
| 前提 | Blender 起動中 + Preferences > Add-ons の **"MCP" が有効** |
| **ハンドシェイク検証** | ✅ **完了**（`PF_HANDSHAKE_CUBE` 生成 / 2026-08-12） |

- **Blender 側スクリプトは `result` に JSON 化可能な dict を代入する**こと（公式拡張の仕様）。
- ❌ **ahujasid/blender-mcp（`uvx blender-mcp`）は使わない**。公式拡張とポート 9876 が競合し、プロトコルも非互換。MCP 登録は削除済み。
- ✅ **Windows 日本語ユーザ名パスは問題ない**（実証済み）。接続不良時にこの線を疑って時間を溶かさないこと。切り分けは ① Blender 起動 ② MCP アドオン有効 ③ 9876 が LISTEN、の順。
- 📌 公式ブリッジ MCP サーバへの一本化は **P1 完了後の整備タスク**（`KICKOFF.md` 【7】）。

---

## 1. 命名規約（＝ SystemSpec の DataTable と結ぶ単一真実源）

**形状 ID は DataTable の `blade_key` / `machine_id` / `monster_id` 等と完全一致させる。** ここがズレると全部崩れる（removed_api.json 方式の思想）。

```
ブレード : BLADE_L{len}_T{thick}_F{facet}      例) BLADE_L3_T2_F2
マシン   : GM_{NAME}                           例) GM_TRIEDGE  ※旧 CORE_* は廃止
クリスタル: CRYS_{size}                          例) CRYS_M      ※S/M/L のみ
モンスター: MON_{TYPE}                           例) MON_SHARD_GOLEM
ステージ : STAGE_{NAME}                          例) STAGE_CRYSTAL_FACTORY
アイテム : ITEM_{NAME}                           例) ITEM_SPEED_ORB      ※v0.7 追加
ハザード : HAZ_{NAME}                            例) HAZ_CRYSTAL_SPIKE   ※v0.7 追加
ワープ   : WARP_gate_{variant}                   例) WARP_gate_bi
破砕     : FRAC_{source}_{density}               例) FRAC_blade_hi
```

- 添字は enum（下表）。**Blender オブジェクト名 = エクスポートファイル名 = manifest キー = DataTable キー**、を一本化する。

---

## 2. アセット別 GN 仕様

### A-1. ブレード（最重要・パラメトリック量産）

**単一 GN ツリーで全形状を生成する。** これがゲームの「奪う多様性」の物量を支える。

> 🔴 **v0.7.1: 値は実メートル。** 旧 `L=60/90/120/160` / `T=0.2/0.4/0.6` は**単位未定義のため全廃**した
> （そのままだと 1.35 m の機体に 160 m のブレードが生える）。較正の導出は **`docs/00` §5b-1.2**。**旧値と混在させないこと。**

| パラメータ | enum / 値（**メートル**） | ゲーム的意味（SystemSpec） |
|-----------|------------------------|---------------------------|
| Length `L` | L1=**0.15**, L2=**0.225**, **L3=0.30**, L4=**0.40** | リーチ（露出長 = ソケットから先端まで）。旧値 ÷ 400 で比率は完全保存 |
| Thickness `T` | T1=**0.02**, T2=**0.04**, T3=**0.06** | `durability_base`（割れにくさ）。旧値 ÷ 10。機体高 0.35 m の 5.7 / 11 / 17 % |
| Facets `F` | F1=4, F2=6, F3=8 | `edge_sharpness` + 輝き。**無次元・変更なし**。ベベル幅 = `T / F` |

**寸法の基準**（`docs/00` §5b-1.2）

```
ソケット半径 R_socket = 0.375 m （ハブ外周 Ø0.75 m ・120°等角3枠）
装着時の機体半径      = R_socket + L
   L1 → Ø1.05 m   L2 → Ø1.20 m   L3 → Ø1.35 m ★   L4 → Ø1.55 m
   ★ L3 装着時がモデルシート SPEC の「直径 1.35 m」と一致（＝較正基準）
根元幅 W_root = 0.45 × L   … 長さ:幅 ≈ 2.2:1 を全サイズで維持
```

**GN ツリー設計**
```
Input: 板メッシュ（薄い四角）
 ├ Length   → Y方向スケール（先端に向けテーパー）※原点 = ソケット側の根元
 ├ Thickness→ Solidify（厚み・Z方向）
 ├ Facets   → 先端のベベル/カット分割数（面数）
 └ Output: 上半球ディテール優先（視点65°・底面簡略可）
```
- **原点規約**: ブレードの**原点は根元（ソケット接続面）**、+Y が外向き。UE で `socket_radius` に置くだけで正しく生えるようにする。
- **量産**: `L(4) × T(3) × F(3) = 36 形状` を一括書き出し。
- ⚠ 最小フィーチャは `T1 / F3` = **2.5 mm**。Nanite 前提で成立するが、**これ以上細かい造作を足さない**（破砕時に読めなくなる）。

#### A-1.1 実装（**v0.7.1 構築済み / 承認ゲート待ち**）

> **単一真実源は `tools/gn_blade.py`**（Python ビルダー）。`.blend` は**そこから再生成できる成果物**であって正典ではない。
> `.blend` はバイナリで diff/マージが効かないため、**ツリーの変更は必ずビルダー側で行い、再実行して焼き直す**。
>
> ```
> uv run --no-project python tools/bmcp.py tools/gn_blade.py   # 冪等（毎回作り直す）
> ```

| 成果物 | パス |
|--------|------|
| ビルダー（**正典**） | `tools/gn_blade.py` |
| GN ツリー | ノードグループ `GN_Blade_Parametric` |
| .blend スナップショット | `assets/gn_trees/GN_Blade_Parametric.blend` |
| プレビュー | `assets/gn_trees/GN_Blade_Parametric_preview_{top,persp}.png` |

**ツリー構成**

```
Curve Line (0,0,0) → (0, Length, 0)          原点=根元 / +Y=外向き
  → Resample Curve (Count = Segments+1)
  → Curve to Mesh( Profile = Curve Circle(Resolution = Facets, r=1)
                 , Scale   = テーパー場
                 , Fill Caps = True )        ← 根元に N角形のキャップ＝ソケット接続面
  → Transform( Scale = ( W_root/2 , 1 , (Thickness/2) / zfix ) )   断面を平たく潰す
  → Merge by Distance (0.5mm)                先端の重複頂点を1点に集約＝鋭い頂点
  → Set Shade Smooth(False)                  フラット＝面の切り替わりを見せる（破砕映え）
  → Set Material(BLADE_CRYSTAL)              スロット名のみ。中身は UE

テーパー場 = (1 − SplineParameter.Factor) ^ TaperExp     TaperExp=0.75（先端側がふくらむ紡錘形）
```

**インターフェース**（modifier から振る5入力）

| 入力 | 既定 | 用途 |
|------|-----|------|
| `Length` | 0.30 | L1–L4（m） |
| `Thickness` | 0.04 | T1–T3（m） |
| `Facets` | 6 | F1–F3（断面の面数） |
| `Taper Exp` | 0.75 | テーパー形状。**36形状で共通**（形の個性は L/T/F だけで出す） |
| `Segments` | 8 | 長さ方向の分割数。**36形状で共通** |

**⚠ `zfix`（外接補正）— 実装上の要点**

N角形の頂点は角度 `2πk/N` に置かれる。X 方向は必ず角度0に頂点が来るので半径＝半幅になるが、
**Z 方向は N が4の倍数でないと頂点が真上に来ず「内接」になる**（N=6 → 0.866倍）。
`Thickness` は `durability_base` に直結する実寸なので、放置すると **T2 のブレードが仕様より13%薄くなる**。

```
zfix = sin( 2π × round(N/4) / N )      → N=4: 1.0 ／ N=6: 0.866 ／ N=8: 1.0
Z スケール = (Thickness / 2) / zfix    → バウンディングボックスを仕様に一致させる
```

**検証結果（v0.7.1）** — 全36形状の実測 bbox を仕様と突き合わせ、**失敗 0 件**。

| 項目 | 値 |
|------|----|
| 寸法一致 | **36 / 36** ✅（幅・長さ・厚み すべて誤差 < 0.1 mm） |
| 原点 | 全形状で根元 y=0 ✅ |
| マテリアルスロット | 全形状 `BLADE_CRYSTAL` の1枠のみ ✅ |
| 三角数 | 最小 62（L1_T1_F1）〜 最大 126（L4_T3_F3） |
| 36形状 合計 | **3,384 tris**（極めて軽量。Nanite 以前に素で足りる） |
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

**実寸（v0.7.1 確定 / `docs/00` §5b-1.1b）** ── `socket_radius = 直径/2 − 0.30`（全機 L3 装着で SPEC 直径になる）

| machine_id | クラス | 直径 | 高さ | ソケット半径 | 確度 |
|-----------|--------|------|------|------------|------|
| `GM_SPINNER` | ASSAULT | **1.35 m** | **0.35 m** | **0.375 m** | 🔒 実測（⑤） |
| `GM_TRIEDGE` | ASSASSIN | 1.15 m | 0.30 m | 0.275 m | 暫定 |
| `GM_RINGBLADE` | DEFENDER | 1.55 m | 0.40 m | 0.475 m | 暫定 |
| `GM_XGEAR` | ALL_ROUNDER | 1.35 m | 0.35 m | 0.375 m | 暫定 |
| `GM_STARBLADE` | ARTILLERY | 1.45 m | 0.32 m | 0.425 m | 暫定 |
| `GM_COREDRILL` | DESTROYER | 1.60 m | 0.45 m | 0.50 m | 暫定 |

- ⚠ **暫定値は各機のモデルシート受領時に実測で上書きする。** 先に作り込みすぎない。
- 🔴 **P1 で作るのは `GM_SPINNER` 1機のみ**（Ric 承認済み）。他5機体は SPINNER のツリー確立後。
- **共通設計**: 中央ハブ（歯車 + 発光コア）は共通モジュール。機体差は**外周輪郭とハブ装飾**で出す（量産効率）。
- ブレード装着ソケットは **3ソケット・120°等角・半径 0.375 m**、原点基準（UE Socket 用に規則性厳守）。
- マテリアルスロットは**5枠**で切っておく（メタル本体 / メタルサブ / グローコア / グローライン / ブレードクリスタル）。**中身は作らない**（UE 側・`docs/00` §5b-1.7）。
- 参照: `concept/modelsheet/GM_SPINNER_modelsheet.png`（三面図・ディテール・ワイヤーフレーム）。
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

### A-6. モンスター素体（**v0.7: 標準8 + ボス4 / P1 は8体のみ**）

正式ロースターは ArtDirection §5d（標準8 + ボス4 = 12体）。**P1 で作るのは以下の8体に限定**する（§5d.3・スコープ管理）。

| monster_id | 素体方針 | P1 |
|-----------|---------|----|
| MON_ENERGY_ORB | 発光オーブ（5P・最小・浮遊）。A-3 単体クリスタルの流用で最安 | ✅ |
| MON_CRYSTAL_SPIDER | 蜘蛛型・多脚の小型（10P・機敏）＝**多脚型の基準** | ✅ |
| MON_CORE_MINION | 小型人型クリスタル兵（15P・群れ）＝**小型人型の基準** | ✅ |
| MON_BLINK_WASP | 飛行小型・薄い羽（20P・高速）＝**飛行型の基準** | ✅ |
| MON_SHARD_GOLEM | A-3 骨格の中型ゴーレム（30P・弱点コア可視）＝**中型の基準** | ✅ |
| MON_SHIELD_CRAB | 甲殻・展開する装甲板（35P）＝**装甲/甲殻型の基準** | ✅ |
| MON_CRYSTAL_BEHEMOTH | **BOSS B-01**。大型・荘厳・ref_crystal の密集を最大化＝**ボス素体の基準** | ✅ |
| MON_APEX_OVERLORD | **BOSS B-04**。最終ボス。終盤の焦点なので見た目の格が要る | ✅ |
| MON_DEFENSE_DRONE | 浮遊砲台（25P）。既存シルエットの派生で作れる | P2+ |
| MON_PLASMA_HOUND | 四足獣型（40P）。SPIDER/CRAB の派生で作れる | P2+ |
| MON_VOID_SENTINEL | **BOSS B-02**。B-01 のキットバッシュ派生 | P2+ |
| MON_NEO_TYRANT | **BOSS B-03**。B-01 のキットバッシュ派生 | P2+ |

- **ボスは B-01 を基準形にして B-02/B-03 を派生**させる方針（個別フルモデリングは避ける）。B-04 のみ別格の造形を与える。

### A-8. ハザード素体（**v0.7 追加**）

| hazard_id | Blender で作るか |
|----------|-----------------|
| `HAZ_CRYSTAL_SPIKE` | ✅ 作る。棘状クリスタル（A-3 派生・接触判定用の明快な形状） |
| `HAZ_LASER_GRID` | ✅ 作る。発射装置の筐体のみ（レーザー本体は UE VFX） |
| `HAZ_ENERGY_STORM` | ❌ 作らない。**UE の VFX / ボリューム**（geometry ではない） |
| `HAZ_GRAVITY_WELL` | ❌ 作らない。**UE の VFX / 物理ボリューム** |
| `HAZ_WARP_GATE` | ❌ 新規作成しない。**A-5 の `WARP_gate_*` を流用** |

> **アイテム（ITEM_*・ArtDirection §5e）は新規アセットを作らない。** `ITEM_ENERGY_CRYSTAL` は A-3 の単体クリスタルを流用し、その他のバフオーブは **UE 側で発光プリミティブ + VFX** として作る（役割分担: Blender は形のみ）。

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
- [ ] A-1 GN ツリー確定 → **36 形状**バッチ書き出し
- [ ] A-2 ギアマシン **6 機体**（共通ハブ + 3ソケット120°等角）
- [ ] A-3 クリスタル **S/M/L**
- [ ] A-5 ワープ素体 **3 variant**
- [ ] A-6 モンスター **8 体素体**（§A-6 の P1=✅ の8体。残り4体は P2+）
- [ ] A-4 破砕プリセット **lo/hi**（blade / crystal）
- [ ] A-7 ステージモジュール（**01/02 の2ステージ分のみ**）
- [ ] A-8 ハザード素体 **2 種**（`HAZ_CRYSTAL_SPIKE` / `HAZ_LASER_GRID`）
- [ ] 全アセットが `asset_manifest.json` に登録（キーが DataTable と一致）
- [ ] 出力先が `assets/{種別}/` に揃っている（v0.6 確定）
- [ ] 🚪 承認ゲート: `concept/ref/` の質感基準を満たすか Ric 判定

---

## 6. P1 の最初の 1 タスク（推奨）

> **「MCP ハンドシェイク検証 → A-1 ブレード GN ツリーの確立」**

理由: ブレードは (a) 物量が最大（36形状）、(b) ゲームの核（奪う多様性）、(c) 破砕映えの主役。ここのパラメトリック ツリーが立てば、残りアセットは同じワークフローの反復になる。

承認をもらえれば、次セッションで **blenderMCP に投げる GN 構築の具体スクリプト/指示** に落とし込む。
