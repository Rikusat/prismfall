# docs/31 打ち上げ球システム(Gear Orb System)v1.0

起案: 設計ディレクター(Fable 5)/ 承認: Ric / 実装: CC
状態: **設計確定・実装待ち**(v27 方針3 の設計書)。
本書の主目的は**拡張性**である。打ち上げ球は今後**順次追加される**ことが確定しており、
「glb を置く → 定義に1行足す → 完了」で増やせる構造(guardian_motions.txt の実績方式)を最初から敷く。

---

## 0. 位置づけと命名(衝突の整理)

### 0.1 コンセプト結線
確定コンセプト(CLAUDE.md §2.0b)「オーブで機体を強化し、効率よく PE を倒してスコアを競う」の中で、
打ち上げ球は**「置いてから戦う」設置型の戦術層**を追加する。
走って殴るだけだった戦闘に、空間を支配する第三の手段が加わる。

### 0.2 🔴 命名衝突の整理(最初に確定させること)
本プロジェクトには既に **強化オーブ(ENERGY_ORB・執行ドロップ・拾うと進化)** が存在する。
Ric は両方を「球体」と呼ぶため、docs・コード・ログで厳密に区別する:

| 日本語 | 正典名 | 機能 |
|---|---|---|
| 強化オーブ | ENERGY_ORB(既存) | 執行地点にドロップ。拾うと evo 進行 |
| **打ち上げ球** | **GEAR_ORB(新規・ORB_ 系)** | 機体が打ち上げる設置型デバフ砲台 |

CC は実装前にコード識別子・ログタグの衝突がないことを確認すること
(ログタグ: 強化オーブ=[ORB] 既存なら、打ち上げ球は **[GORB]** を提案)。

### 0.3 上位原則(不変)
- **死の経路 = 執行のみ**。打ち上げ球は**一切 HP ダメージを与えない**(基本実装)。効果はデバフのみ
- §2b.2(予告なき即死の禁止)は非致死のため**要件外**。ただし v20 の原則
  「要件と可読性を混同しない」に従い、**可読性のための予告**(待機中の発光・照射前の増光)を付ける
- ゲーム非搭載の HUD・線の禁止(CLAUDE.md §8)→ 範囲表示は**光の演出のみ**で行う(円やリングの描画禁止)

---

## 1. ライフサイクル(FSM)

```
LAUNCH(打ち上げ) → ASCEND(上昇・所定高度へ) → ARMING(待機準備 3.0s)
   → ARMED(レーザー待機 ON・脈動発光) ⇄ FIRING(照射 → デバフ付与)
   → EXPIRE(寿命 → ガラス破砕演出で消滅)
```

| 段階 | 内容 | 可視表現(全て diegetic) |
|---|---|---|
| LAUNCH | キー入力で機体上部から射出 | 打ち上げの光跡 |
| ASCEND | 打ち上げ地点の上空 ORB_Height へ | — |
| ARMING | 3.0s(Ric 目安)。この間は無力 | 弱い明滅(まだ危険でない) |
| ARMED | 範囲内の敵を索敵 | **強い脈動発光**(危険の合図) |
| FIRING | windup 0.4s → ビーム照射 → デバフ | 対象方向への増光 → ビーム |
| EXPIRE | 寿命到達 | AXGearShardBurst 流用(ガラス破砕) |

### 1.1 アンカー(設計判断 D-1)
**基本実装 = 固定(打ち上げた地点の上空に滞空)**。機体に追従しない。
- 理由: 高機動ゲームにおいて「その場に残る」ことが戦術になる
  (強化オーブのドロップ地点を守る / 弦の入口を塞ぐ / 逃走路に置いて追手を潰す)
- **追従型(follow)はレジストリの将来枠**(§9)。スキーマに anchor 欄を今から持たせる

### 1.2 初期値(全て CFG・直値ゼロ)
```
GORB_Key           = G(提案・リマップ可)
GORB_Height        = 6.0 m(機体上空)
GORB_ArmSec        = 3.0
GORB_RangeM        = 20.0
GORB_LifetimeSec   = 15.0(ARMED 後)
GORB_FireWindupSec = 0.4
GORB_FireIntervalSec = 2.0
GORB_CDSec         = 20.0
GORB_EnergyCost    = 20
GORB_MaxActive     = 1(所有者あたり)
```

---

## 2. 効果プリミティブ(拡張性の核・その1)

効果は**固定の小さなプリミティブの合成**で表現する。新しい球 = プリミティブの組合せ+パラメータ。
新プリミティブの追加は C++ 変更(稀)、新しい球の追加はデータのみ(頻繁)。

| プリミティブ | 効果 | パラメータ | ボット用の機械的アナログ |
|---|---|---|---|
| SLOW | 速度低下 | mul(0.70)/ sec(3.0) | そのまま効く |
| BLIND | 視界不良 | strength / sec(3.0) | **視認距離 ×0.4**(前照灯検証 v10 の視認イベント指標を再利用して測定可能) |

基本実装の球(ORB_STD)= **SLOW + BLIND(弱)**。Ric 指示「現実装では基本機能のみ」。

### 2.1 スタック規則(設計判断 D-3)
- SLOW は**最強の1本のみ適用**(乗算スタック禁止)。
  理由: 寄生(−15%)× 球(−30%)が乗算されると 0.595 倍 = 実質停止。
  デバフの重ね掛けで詰む状態は §2b.2 の精神(手段のない状態を作らない)に反する
- BLIND は**持続時間のリフレッシュのみ**(強度は最強の1本)
- プリミティブごとにこの規則を registry で持てるようにする(stack: strongest / refresh / add)

---

## 3. ターゲティング

- 対象: **敵のみ**(所有者は免疫)。敵機体・徘徊機体・**PE を含む**(Ric 指示)
- **Guardian は対象外**(設計判断 D-4)。前例 = 機雷(E-2)は Guardian に無効。
  王の代理たる Guardian がギアの道具で止まるのは格の崩壊であり、蟲毒の畏怖を守る
- 選定: 範囲内の最近接(基本実装)。registry に targeting 欄(nearest / lowest_hp / …将来枠)
- **消灯(A-1)中の機体はターゲットから外れる**(設計判断 D-2)。
  球は「光を見て」撃つ。光の経済との一貫: 消灯は球の索敵からも隠れる、
  ただし消灯中は速度 −20% + 自分も見えない、という既存の対価を払う。
  → 「球の火線を消灯で抜ける」という新しい狡猾さが生まれる(蟲毒原則1)
- windup 0.4s 中に対象が範囲外へ出たら照射キャンセル(空撃ちの理不尽を作らない)

---

## 4. 色の規格 — 「色が効果を教える」(拡張性の核・その2)

Ric 指示: 機体カラーによって球を色分けし、ユーザーは色で効力を学習する。

**実装規格: メッシュは無彩色で作り、色はランタイムで注入する。**
- 球のマテリアルに tint パラメータ(MIC・OrbTint)を持たせ、
  **所有者の機体ライト色**(既存の per-gear 発光色)をそのまま注入する
- これにより **1つのメッシュが全機体の球を兼ねる**(アセット枚数が機体数に比例しない)
- 将来、機体ごとに固有形状の球を持たせる場合も、registry の mesh 欄を差し替えるだけ
- docs/16 の光の言語に追加: 「球の色 = 打ち上げた機体の色 = 効果の予告」

---

## 5. レジストリ(拡張性の核・その3)

単一真実源: **data/gear_orbs.txt**(guardian_motions.txt と同方式・C++ に球名を書かない)

```
# orb_id | display | mesh(gear_orb/ 内のファイル名 or STD_PROXY) | anchor | effects | range | arm | lifetime | fire_interval | targeting | hp | tint_source
ORB_STD | 標準球 | STD_PROXY | fixed | SLOW(0.70,3.0)+BLIND(0.4,3.0) | 20 | 3.0 | 15 | 2.0 | nearest | 0 | owner_gear
# ORB_HEAVY | 重球 | ORB_02.glb | fixed | SLOW(0.55,2.0) | 16 | 4.0 | 12 | 2.5 | nearest | 0 | owner_gear   ← 追加例(コメントアウト)
```

**追加手順(3手・README 化すること)**:
1. glb を `assets/ai_models/gear_orb/` に置く
2. gear_orbs.txt に1行足す
3. ready を実行(検品 → conform → 取り込みが自動で走る)

**起動時検証(silent pass 封じ・docs/13 §11 準拠)**:
- registry の mesh が実在しない → 🔴 MISSING で中断(SKIP 禁止)
- orb_id 重複 → 🔴
- effects のパースエラー → 🔴(黙って既定値にしない)
- [GORB] 起動ログ: 全 orb_id / mesh / effects を毎起動出力

---

## 6. アセット統一規格(発注の規格)

| 項目 | 規格 |
|---|---|
| 配置先 | assets/ai_models/gear_orb/ |
| 命名 | ORB_<NN>_<短名>.glb(例: ORB_01_std.glb) |
| 寸法 | **直径 1.2m** に conform(機体 1.35m よりわずかに小さい。20〜30m から視認可能) |
| 原点 | 球の中心 |
| 三角形数 | ≤ 60,000(小道具。Nanite は CC 判断) |
| マテリアル | PBR 必須(v25 パイプライン方針)。ガラス/クリスタル + 発光コア |
| **発光色** | **無彩色(白/無色)で出力すること**。色はランタイム注入(§4)のため、生成物に色が付いていると tint が濁る |
| 検品 | 既存フロー(①〜⑥)+ "orm" 部分一致の罠(docs/16 §8j)回避 |

---

## 7. 生成プロンプトテンプレート(Text-to-Image / Text-to-3D)

**固定部(全ての球で共通・コピペ用)**:
```
A single {SHAPE_MOTIF} glass orb device for a sci-fi game — a small launched
drone turret. Spherical glass core with {FRAME_STYLE} dark metal frame,
colorless white glowing core (strictly no color tint — color is applied at
runtime in the game engine), floating device, single object, centered,
dark neutral background, no text or lettering anywhere, PBR materials,
game-ready prop.
```

**変数部(球ごとに差し替え)**:
| 変数 | 例 |
|---|---|
| {SHAPE_MOTIF} | faceted(多面カット)/ segmented(分割リング)/ caged(籠状フレーム) |
| {FRAME_STYLE} | gear-toothed ring(歯車リング)/ crystal lattice(結晶格子)/ twin orbit rings(二重軌道環) |

**生成設定(3D AI Studio)**:
```
Material: PBR(必須) / Texture: Ultra / Mesh: Standard
Smart Low-Poly: OFF・Polygon Auto(球面+フレームの細部を保つ)
```

**発注ずみ例(ORB_STD 用・そのまま使用可)**:
```
A single faceted glass orb device for a sci-fi game — a small launched drone
turret. Spherical glass core with a gear-toothed dark metal ring frame,
colorless white glowing core (strictly no color tint — color is applied at
runtime in the game engine), floating device, single object, centered, dark
neutral background, no text or lettering anywhere, PBR materials, game-ready prop.
```

---

## 8. 検証要件(docs/13 §12 の4条件)

- **[GORB] 段階ログ**: launch / arm / fire(対象・効果)/ hit / expire を機械判定できる粒度で
- **陰性対照**: registry を空にして球が一切出ないこと・mesh を消して 🔴 が出ること
- **上下限**: 範囲内に静止ボットを置いた N 秒間の照射回数が期待帯
  (下限 = 撃っている / 上限 = 撃ちすぎていない)に収まること
- **指標が動く**: SLOW は速度実測の A/B(適用中 0.70 倍)、
  BLIND はボットの視認イベント数の A/B(視認距離 ×0.4 の帯)
- 消灯中の機体を範囲に入れ、**撃たれない**ことの実証(D-2)
- Guardian を範囲に入れ、**撃たれない**ことの実証(D-4)
- スタック: 寄生+球の同時付与で速度が**最強1本のみ**であることの実測(D-3)
- 性能: MaxActive × ビーム VFX の frame 影響を実測

---

## 9. 拡張ロードマップ(スキーマは今、実装は後)

registry に以下の欄を**最初から持たせる**(基本実装では固定値):
| 欄 | 基本実装 | 将来 |
|---|---|---|
| anchor | fixed のみ | follow(追従型・護衛ドローン) |
| hp | 0(破壊不能) | >0 で体当たり破壊可(ClashPower → AXGearShardBurst 破砕。PE 狩りの流儀と一貫) |
| effects | SLOW / BLIND | 新プリミティブ(RPMn ショック・Energy ドレイン・レーダー妨害 等は**追加時に蟲毒整合を審査**) |
| targeting | nearest | lowest_hp / fastest / 寄生持ち優先 等 |
| 機体別の効力差 | なし(全機 ORB_STD) | registry の per-gear 割当(Ric 指示「機体によって効力が変わる」の実装先) |

---

## 10. Ric 裁定事項(3件)

1. **D-1 アンカー = 固定** で良いか(追従型は将来枠)
2. **D-2 消灯中はターゲットから外れる** で良いか(球は光を見る = 光の経済と一貫)
3. **打ち上げキー = G** で良いか(リマップ可)
