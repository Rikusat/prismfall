# docs/46 v46 改訂 — 奪い合いの注入 / 球体の同定(9度目) / アイテム発注

起案: 設計ディレクター(Fable 5)/ 根拠: Ric の v45.1 実走所見 / 実装: CC
状態: **設計確定・実装待ち**。全定数 CFG。
上位原則(不変): docs/43 §0 不可侵 / 死の経路=執行のみ / §2b.2 / §2.1 /
光の言語 / カメラ規約 / 承認規約(本書記載は承認済み)。

---

## 0. Ric 検収(v45.1)

**合格**: 群れの根絶 / 機体選択画面(格段に向上)/ PE 増加。
**惜しい**: SPRINTER の画像がガビガビ(正規画像を配置済み → §2)。
**不合格**: 光る球体がまだ存在(スクショ証拠あり → §1)。
**要望**: ゲーム性のブラッシュアップ(「ただの玉入れゲーム」→ §3)/
フィールドアイテム 2 種の 3D 発注(→ §4)。

---

## 1. 🔴 球体の同定(9度目・今回はスクショつき)

### 1a. 証拠の読み取り
Ric スクショ(t≈77s・開拓・弦1封鎖まで 13s・クロスヘアは球体上):
- **地面に接し、台座状の構造の上に載っている**。クリーム色の強発光球
- クリスタル拾得(75×2+ドロップ)は v45.1 で全廃済み・census 0 が通っている
  → **別の実体**である

### 1b. 仮説(設計ディレクター・断定せず同定すること)
① **セムテックス/アイテム箱の至近ブルーム**(最有力):
   v45 §3 の「内部蛍光黄緑の光漏れ」が、**暗所・至近**では bloom で
   白飛びして球に化ける(蛍光黄緑は bloom 中心で白〜クリームに脱色する)。
   台座状の構造 = 箱の下部という読みと整合
② **狩場イベントの予告光**(橙系・中立地点・v44 §2b)
③ その他(レベル残置・イベント系)

### 1c. 同定の手順
- Ric スクショの状況(t≈77s・開拓・位置はミニマップ参照)を再現し、
  同構図で `xgear.WhatIsThat` + 非コリジョン発光アクタ列挙で**名指し**
- 同定後の是正は**至近構図で形が読める**ことを完了条件とする
- 🔴 **恒久ゲートの改訂(本質)**: これまでの glow_check は標準構図で
  測っていたが、**Ric は至近で見る**。全拾得物・発光設置物について
  **至近(3〜5m)・暗所の構図を glow_check に常設追加**すること。
  「検査は Ric が見る量を測れ」の至近版。
  過去の教訓系譜(turf 白飛び・ドローン白飛び・刃の埋没・本件)を
  docs/13 に「**至近ブルームは形を呑む**」として1項に統合する

## 2. SPRINTER 画像の差し替え

- Ric 配置済み: `assets/source_images/high_quality/blade/ChatGPT Image 2026年8月14日 04_41_37.png`
- UI 用高解像度(1024〜2048)を再生成し、SPRINTER に割当・台帳更新。
  ファイル名の空白・日本語は取り込みで正規化すること(コピーして改名・原本無加工)

## 3. ゲーム性 — 「玉入れ」から「奪い合い」へ

### 3a. 診断
Ric「ただの玉入れゲームのようになっている」。
構造の診断: **各自が並列に 捕獲→浮上→得点 を回しているだけ**で、
プレイヤー間の交差が薄い。原因は3つ:
1. **妨害に利得が無い**(撃墜は delay のみ = わざわざ撃つ動機が弱い)
2. **他者の獲物の価値が見えない**(空に何点かかっているか読めない)
3. **自分の獲物が狙われる緊張が薄い**(被弾に気づく手段が無い)

### 3b. 処方 — 対戦性の注入 4 点(全て CFG)
| # | 施策 | 仕様 |
|---|---|---|
| 1 | **奪取マーク** | バルーンを撃墜した者に **8s の奪取権**: その PE を自分が捕獲すると **+25%**。撃墜→強奪が利益の動線になる。※妨害への「直接の得点」は依然与えない(delay+機会のみ)= 既裁定と両立 |
| 2 | **空の価値表示** | 浮上中ドローンに**積荷の点数を表示**(全員に見える)。「あそこに 150 点が上がっていく」が撃墜の動機を作る |
| 3 | **獲物警報** | 自分のドローンのバルーンが被弾したら**警告音+HUD 表示**。守るか捨てるかの判断が生まれる |
| 4 | **bot の奪取行動** | bot も撃墜→奪取マークを使う(射撃/ネット pt に応じた頻度・CFG)。プレイヤーの獲物が**実際に狙われる**ことを実測で保証 |

- 蟲毒整合: 「壺の中の虫は互いの獲物を奪い合う」— 並列作業を交差に変える。
  奪取マークは**強い者ではなく撃った者**に付く = 狡猾さの報酬(原則1)
- 経済シム: 施策後も 先頭交代 ≥2 / 逆転可能率 / **奪取発生数**(新指標・
  1試合 N 回以上)を測ること

## 4. フィールドアイテム 2 種の 3D 発注(Ric 生成)

容器(透明箱+蛍光黄緑光+回転)は UE 側の統一文法。**生成するのは中身のみ**。
規格(共通): 0.5m conform / 原点=重心 / tris ≤15,000 / PBR /
**無彩色発光**(容器の蛍光黄緑が色を担う)/ Smart Low-Poly ON・上限 15,000 /
出荷 uasset 実測・AddToRoot(既存規約)。

### 4a. 加速アイテム
- 配置先: `assets/ai_models/item_speed/ITEM_SPEED_01.glb`
- プロンプト:
```
A single small booster module item for a sci-fi game — a compact thruster
pack. Dark gunmetal body with twin angled exhaust nozzles and swept
arrow-like fins, colorless white glowing vents and thruster slits
(strictly no color tint — color is applied at runtime in the game engine),
single object, centered, horizontal orientation, dark neutral background,
no text or lettering anywhere, PBR materials, game-ready prop.
```

### 4b. ネットレベル上昇アイテム
- 配置先: `assets/ai_models/item_net/ITEM_NET_01.glb`
- プロンプト(ネットの三球意匠を継承し「ネット系」と読めるように):
```
A single small net-amplifier item for a sci-fi game — three dense iron
tech-spheres held in a compact triangular dark metal frame. Segmented
gunmetal armor plates on each sphere, colorless white glowing seams and
frame joints (strictly no color tint — color is applied at runtime in the
game engine), single object, centered, dark neutral background, no text
or lettering anywhere, PBR materials, game-ready prop.
```

## 5. 検証要件

- §1: 同定の名指し(WhatIsThat+列挙)/ 至近構図 glow_check の常設化
  (全拾得物・発光設置物)/ 是正後の同構図実写
- §2: SPRINTER の実写比較(ガビガビ解消)
- §3: 奪取マークの帳簿(+25% の帰属)/ 空の価値表示・警報の実写 /
  bot 奪取の発生実測 / 経済シム(先頭交代・逆転・奪取発生数)
- §4: 受け入れ経路の準備(glb 到着後は既存フローで検品→conform→差し替え)
- ベンチ 8/8 / NaN 0 / [PERFW] / 版間比較 / 冷ラン / [FEAT]

## 6. 実装優先順位

```
§1 球体の同定と至近ゲート > §2 画像差し替え(即効)>
§3 奪い合いの注入 > §4 受け入れ準備
```
