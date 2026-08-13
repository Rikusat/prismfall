# クリスタル造形リファレンス（外部ノウハウ）

> 出典: MTR Animation「Blender Geometry Nodes Tutorial: Creating a Crystal Generator」
> https://www.youtube.com/watch?v=aWYiW-LSso0 （36:44 / Blender 3.4 / 2023-03-08）
> 目的: **A-3 クリスタル（`CRYS_*`）および結晶造形全般の品質を上げる**ための技術参照。
> 位置づけ: 🟡 **参考資料であり仕様ではない**。docs/00〜10 の確定値と衝突する場合は **docs が勝つ**（R-8）。
> 本書は動画の書き起こしから要点を抽出し、**PRISMFALL の制約に翻訳**したもの。数値は出発点であり、実装時に予算・検査に合わせて調整すること。

---

## 0. PRISMFALL に取り込むときの前提（必ず先に読む）

| 動画の内容 | PRISMFALL での扱い |
|-----------|-------------------|
| Glass BSDF / IOR / HDRI / Cycles 設定 | ❌ **Blender では作らない**。マテリアルは UE 側（CLAUDE.md §5）。ただし **IOR 値などのパラメータは UE マスターマテリアル `CRYSTAL_NODE` の設計値として引き継ぐ**（§4 参照） |
| Mesh Boolean による切り込み | ⚠️ **条件付き採用**。ポリ数が跳ねるので予算 1,500 tris 内に収まるか要検証（§3.4） |
| カーブ由来の基本形状 | ✅ **全面採用**。既存 `gn_blade.py` と同じ骨格なので親和性が高い |
| 二層構造の散布 | ✅ **採用推奨**。`CRYS_M` / `CRYS_L` の見栄えが大きく変わる |
| ランダム回転・スケール | ✅ **採用**。既存 A-3 の「ウニ化」対策と同じ問題意識 |
| Object Info → Random による色分け | ❌ Blender では不要。**UE 側で同等の per-instance ランダムを実装**（§4） |

---

## 1. 基本形状 — カーブから結晶を作る

### 1.1 ノード構成

```
Curve Line
  → Resample Curve （Count = 4）
  → Set Curve Radius  ← [Spline Parameter (Factor) → Float Curve]
  → Curve to Mesh     ← [Curve Circle (Resolution = 5)]
  → Split Edges
```

### 1.2 各ノードの役割

| ノード | 役割 | 推奨値 |
|--------|------|--------|
| **Curve Circle** | 断面形状。**結晶の面数を決める** | Resolution **5**（5角柱。6以上は丸く見える） |
| **Spline Parameter** | カーブ始点=0・終点=1 の値を供給 | Factor 出力を使う |
| **Float Curve** | 半径のプロファイルを手で描く。**結晶らしさの本体** | §1.3 |
| **Resample Curve** | Float Curve の解像度を確保 | Count **4** |
| **Set Curve Radius** | Float Curve の値を実際の太さに変換 | — |
| **Split Edges** | シェーディングを強制的にフラットに | Curve to Mesh の後 |

### 1.3 Float Curve の形が最重要

> 動画の要点: 単純な `(1−t)` の直線的な減衰では「完璧すぎる結晶」になる。**根元から少し膨らみ、肩を経て先端が鋭く尖る**プロファイルが結晶らしい。

- コントロールポイントの**ハンドルタイプを `Vector` に設定**すると、**角がシャープになる**（デフォルトの Auto は丸くなる）。
- ⚠️ **Resample Count と Float Curve の制御点数を一致させる**のが要点。Count が多すぎると角が鈍り、少なすぎると形が出ない。動画では制御点4つに対し **Count = 4**。

> **PRISMFALL への含意**: `gn_blade.py` で採用した「肩あり2段プロファイル」（`docs/05` A-1）はこの発想と同一。**A-3 のクリスタルにも同じ肩を入れると、ブレードと結晶の造形言語が統一される**（世界観の一貫性・R-5）。

### 1.4 シャープさの担保

- **Split Edges を必ず入れる**。入れないと Curve to Mesh の出力が Shade Smooth になり、結晶のエッジが溶ける。
- ⚠️ **Boolean を使う場合、Split Edges は Boolean の後に置く**（§3.3）。順序を間違えると効かない。

---

## 2. 「完璧すぎる」を壊す — 欠けの追加

> 動画の要点: 数式で作った結晶は完璧すぎて嘘に見える。**ランダムな切り欠き**を入れると一気に実物らしくなる。

### 2.1 ノード構成

```
UV Sphere → Transform（結晶に交差する位置・スケールへ）
  → Distribute Points on Faces
  → Instance on Points ← [Cube → Transform（Z +0.5）]
       ↑ Rotation ← Align Euler to Vector（Vector = Normal, Axis = Z）
  → Mesh Boolean (Difference)  ← Mesh 1 = 結晶本体
  → Split Edges
```

### 2.2 仕組み

1. 結晶を**包み込むように UV 球を配置**（Transform で位置・スケール調整）
2. その球面に点を撒き、各点に**キューブを法線方向へ向けて**インスタンス化
3. そのキューブ群で結晶を **Boolean 減算** → 表面に不規則な平面カットが入る

### 2.3 罠（動画中で実際に踏んでいる）

| 罠 | 症状 | 対処 |
|----|------|------|
| **Instance on Points の Scale が 1 以外** | Boolean が破綻し、切り欠きが出ない | **Scale = 1.0 に固定**。大きさは Cube 側の Transform で調整する |
| **Cube の原点が中心のまま** | 球面から半分めり込み、切り込みが浅くなる | Cube を **Z 方向に +0.5** オフセット（1m キューブの場合）して底面を原点に |
| **Split Edges が Boolean の前** | シェーディングが平坦にならない | **Boolean の後**へ移す |

### 2.4 切り欠きの制御

- **UV 球の X/Y スケール** → 側面の切り込み量
- **UV 球の Z スケール** → 上下の切り込み量
- **Distribute Points の Seed** → 切り欠きパターンの引き直し
- **Cube のサイズ** → 1回あたりの切り込みの深さ

---

## 3. PRISMFALL 適用時の注意（🔴 実装前に必読）

### 3.1 マテリアルは作らない

動画の 18:45〜24:00（テクスチャリング）は **Blender では実施しない**。マテリアルスロット名（`CRYSTAL_NODE`）のみ設定する。ただし §4 の値は UE 実装へ引き継ぐ。

### 3.2 Cycles / HDRI 設定は不要

動画はプレビュー品質のために Cycles + HDRI を設定するが、**出荷物はジオメトリのみ**なので不要。レビュー描画で見栄えを確認したい場合のみ一時的に使う。

### 3.3 Boolean は「使えるなら使う」

**Mesh Boolean は Blender で最も壊れやすいノード**である。以下を必ず確認すること。

- **ポリ数**: Boolean 後に tris が跳ねる。`CRYS_*` の予算は **1,500 tris**。超えるなら Boolean 回数を減らすか、切り欠きを浅くする
- **退化面**: Boolean は針状の極薄面を生みやすい。`no_degenerate_slivers` 相当の検査を追加すること（A-4 で確立した方式）
- **非多様体**: glTF 書き出し時に問題が出る可能性。書き出し後の独立検査で確認する
- **決定性**: Seed を固定し、ビルドのたびに形が変わらないようにすること（A-3 の「Seed は手で選ばない」原則と併せる）

> **代案**: Boolean が予算・安定性の面で使えない場合、**Float Curve のプロファイルに不規則な段を入れる**だけでも「完璧すぎる」感は緩和できる。こちらはポリ数が予測可能。

### 3.4 既存 A-3 との差分

現行の `CRYS_*` は「多面体を Distribute + Instance で群生」させている。本書の技術で改善できるのは:

| 改善点 | 効果 |
|--------|------|
| 単体結晶を **カーブ由来のプロファイル**で作る | 先端が鋭くなり、`ref_crystal.jpg` の質感に近づく |
| **Float Curve に肩**を入れる | ブレード（A-1）と造形言語が揃う |
| **二層構造**（§5） | 群生の密度に階層が出て、単調さが消える |
| **ランダム回転・スケール**（§5.2） | 「ウニ」感が消える（A-3 で既に対処済みの問題と同根） |

---

## 4. UE へ引き継ぐパラメータ（Blender では使わない）

マスターマテリアル `CRYSTAL_NODE` の設計値として記録する。

| パラメータ | 動画の値 | 備考 |
|-----------|---------|------|
| **IOR（屈折率）** | **2.0** | 「クリスタル」の実測値。空気=1.0、ガラス≒1.45 |
| Roughness | 低め（0.0〜0.2） | 完全な鏡面より僅かに荒らす方が実物らしい |
| ベース | Glass 系 | Principled の Transmission で代替可 |
| **per-instance ランダム色** | Object Info → Random → Color Ramp | UE では **Per Instance Random** ノードで同等。**Constant 補間**にして「色が段階的に分かれる」形にすると結晶らしい |

> ⚠️ **配色は docs/00 §4 が正**（Common=白/シルバー / Rare=シアン / Epic=紫 / Legendary=金 / Mythic=マゼンタ）。動画の青系グラデーションはそのまま使わない。

---

## 5. 群生（散布）の作り方

### 5.1 二層構造 — 実物の結晶の特徴

> 動画の要点: 実物の結晶群は**「小さい結晶が密に敷き詰められた層」の上に「大きい結晶が疎に突き出す層」**という二層構造になっている。

```
層A（大・疎）: Density 低め / Scale 大 / Seed = X
層B（小・密）: Density 高め（例 400） / Scale 小 / Seed = Y   ← 同じノード群を複製して Seed とスケールだけ変える
→ Join Geometry
```

- **Seed を変えるだけでは同じ形が重なる**。**Scale と Density も必ず変える**こと。
- ⚠️ 動画中の事故: 複製したノード群に **Set Material を繋ぎ忘れ**、変化が見えず混乱している。PRISMFALL ではスロット名の付け忘れに相当するので、`check_*_glb.py` の「全スロットに面がある」検査で捕まえられる。

### 5.2 ランダム化（「幾何学的すぎる」を壊す）

```
Align Euler to Vector（Normal → Rotation, Axis = Z）
  → Vector Math (Add) ← Random Value (Vector, Min = −1, Max = +1)
  → Instance on Points の Rotation へ

Random Value (Vector) → Instance on Points の Scale へ
  （X/Y は変動を小さく、Z は大きくすると「細長さ」に変化が出る）
```

- **Align Euler to Vector の Axis は Z**。これで各結晶が母数サーフェスの法線方向＝外向きに生える。
- 回転ランダムは **−1〜+1**（0〜1 だと一方向にしか傾かず不自然）。
- スケールランダムは **X/Y の変動幅を小さく、Z を大きく**。太さより長さに個体差が出る方が結晶らしい。

### 5.3 点の分布

- **A-3 で確立済みの「上半球のみに撒く」**（下向き結晶が床に埋まるのを防ぐ）は本書の内容より優先すること。動画は全方位に撒いているが、ゲーム用途では無駄。

---

## 6. 汎用性 — 任意の形状を結晶化できる

動画の 35:10〜: 完成したジオメトリノードは**モディファイアとして任意のメッシュに適用できる**（トーラス、Suzanne 等）。母数メッシュの表面に結晶が生える。

> **PRISMFALL への含意**: これは `crystal_cluster_on()`（A-6 でモンスター体表に結晶を生やす関数）とまったく同じ発想。**同じジェネレータを CRYS_* / MON_* / STAGE_* に適用**すれば、世界観の統一が実装レベルで保証される（A-6 で既に実践済み）。

---

## 7. チェックリスト（この技術を使うときに確認すること）

- [ ] Curve Circle の Resolution は 5（結晶らしい角数）
- [ ] Resample Count と Float Curve の制御点数が対応している
- [ ] Float Curve のハンドルが `Vector`（角がシャープ）
- [ ] Split Edges が最後（Boolean を使う場合は Boolean の後）
- [ ] Boolean を使う場合: Instance Scale = 1.0 / Cube 原点オフセット済み
- [ ] Boolean 後の tris が予算（1,500）内
- [ ] 退化面（sliver）が発生していない
- [ ] Seed が固定され、再ビルドで同じ形になる
- [ ] マテリアルはスロット名のみ（`CRYSTAL_NODE`）。Blender で質感を作っていない
- [ ] 上半球のみに散布（A-3 の既存原則）
- [ ] 二層にする場合、Seed だけでなく Scale と Density も変えている

---

## 8. 出典と限界

- 本書は**動画の書き起こしからの抽出**であり、実際の .blend ファイルを検証したものではない。
- 動画は **Blender 3.4**。本プロジェクトは **5.1** なので、ノード名・既定値が異なる可能性がある。実装時に実機で確認すること。
- 数値（Resolution 5、Count 4、Density 400 等）は動画作者の作例に対する値であり、**PRISMFALL の寸法・予算に合わせて必ず調整**すること。
- 制作者のプロジェクトファイル配布: https://mtranimation.com/product/crystal-generator/ （未検証）
- IOR 値の一覧: https://pixelandpoly.com/ior.html （動画中で紹介されているもの。未検証）
