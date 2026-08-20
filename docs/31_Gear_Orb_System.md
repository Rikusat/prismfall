# docs/31 **turf ball（ターフボール）**システム v2.1 — 縄張り

> 🔴 **v29 改名（Ric 検収 2026-08-20）: 正典名 = TURF_BALL（turf = 縄張り。機能がそのまま名前になった）**。
> 旧称 GEAR_ORB / [GORB] / GORB_* / gear_orb/ は全て TURF 系へ改名済み（コード・ログ・レジストリ・資産経路）。
> v28 以前の履歴（PROGRESS/HANDOFF）内の旧称は歴史として残す。

> 🔴 **v2 改訂（Ric 裁定 2026-08-20 / 実装 = cpp v28）**: 打ち上げ球は**縄張り**である。
> v1 の「範囲内の敵を撃つ砲台」から「**PE 狩場の確保と通行料の装置**」へ役割を確定した。
> v1 本文は履歴として §1〜 に残る。**v2 の裁定・解釈（§0b・§0c）が矛盾時に優先。**

起案: 設計ディレクター(Fable 5)/ 承認: Ric / 実装: CC
状態: **設計確定・実装待ち**(v27 方針3 の設計書)。
本書の主目的は**拡張性**である。打ち上げ球は今後**順次追加される**ことが確定しており、
「glb を置く → 定義に1行足す → 完了」で増やせる構造(guardian_motions.txt の実績方式)を最初から敷く。

---

## 0a. v29 追補（Ric 検収 2026-08-20）

| # | 内容 |
|---|---|
| 改名 | **turf ball（TURF_BALL）確定**（本書全文・コード・[TURF]・TURF_*・`data/turf_balls.txt`・`assets/ai_models/turf_ball/`） |
| 高度 | 段階別 6/14/24 → **3/6/10m**（Ric「高すぎる」。走行クリアランス = 球底 S1 ≈2.4m）。**告知は細い光柱が補う**（段階で 18/26/34m・自機色・定常 = デスボックスの白閃光と差別化） |
| 寿命調整枠 | v28 から継続（registry で即変更・リグ = `xgear.TurfLifeMul`） |

## 0b. 🔴 v2 裁定（Ric 2026-08-20 / 確定）

| # | 裁定 | 内容 |
|---|---|---|
| 1 | **PE を攻撃対象から除外** | 球は **PE 狩場の確保（縄張り）**に使うもの。**狩場を守る装置が獲物を撃ってはならない**。対象 = 機体（プレイヤー・徘徊機体）のみ。Guardian 除外（D-4）は従来どおり |
| 2 | **縄張りと通行料** | 縄張りに入った**非貢献者**の機体はレーザーを受ける。侵入者は**自球を打ち上げることで攻撃をそらせる** |
| 3 | **増長（呪いを踏む）** | レーザーを吸収した球は縄張り球に**合体**し、縄張り球が**一段階成長**する（威力・デバフ・範囲・高度が上昇） |
| 4 | **貢献者免疫** | 球の増長に携わった機体は、その縄張り球のレーザーを受けない。**代償を払った者だけの協力関係** |
| 5 | **高度 = 告知** | 段階に応じて球の高度が上がり、**遠くからも縄張りの存在と格が読める** |
| 6 | **設計意図** | スピードを持つプレイヤーの「**ノーリスク乱入 → PE 横取り**」への是正。デバフを受けた侵入者は Guardian 圏で執行に至りやすく（**創発**）、**執行ドロップの奪い合いが縄張り内で発生する** |

## 0c. 🔴 設計ディレクターの解釈固定（Ric 訂正があれば従う）

1. **吸収の流れ**: 縄張り内で自球を打ち上げ → レーザーが新球を優先照射（そらす）→
   吸収 1 発で縄張り球へ合体・消費 → 段階 +1 → 打ち上げ主を貢献者に登録 →
   以後その縄張り球から免疫。**差し出した球は消費される（CD・Energy・球 = 三重の代償）**
2. **「執行が確定」は創発**であり機械的な死刑宣告ではない。
   **レーザーは HP を 1 も削らない**（死の経路 = 執行のみ、不変）
3. **デスボックス = 既存の執行ドロップ（強化オーブ）**。新規システムなし
4. **D-2（消灯はターゲット外）は維持** = **対価を払わない唯一の侵入手段**として保護
   （短時間・CD 18s・自分も見えない、の既存対価つき）
5. **貢献者リストはその縄張り球のインスタンス単位**。
   球が寿命で消えて再打ち上げされたら**白紙**（通行料は縄張りごと）
6. **縄張り内でも貢献者同士の Clash・ドロップ奪い合いに球は介入しない**
   （**同盟の内側でも蟲毒は続く**）
7. 〔CC 追記 / 実装で確定〕所有者は**貢献者 #0**（自分の球に撃たれない）。
   貢献者の球は decoy にならない（同盟の球は撃たない）

## 0d. v2 段階システム（実装 = cpp v28）

registry 13 列目 `stages` = `slow,blind,range_m,height_m,beam / …`（段階 1 から順・上限 = `TURF_MaxStage` CFG = 3）。

| 段階 | SLOW | BLIND | 範囲 | 高度 | beam |
|---|---|---|---|---|---|
| S1 | 0.70 | 0.40 | 20m | 6m | ×1.0 |
| S2 | 0.62 | 0.40 | 26m | 14m | ×1.4 |
| S3 | 0.55 | 0.40 | 32m | 24m | ×1.8 |

- SLOW の族規則（**最強 1 本のみ**・寄生と min 合成）は不変
- effects 列の **sec が単一真実源**（mul/range は stages が段階ごとに上書き）
- 🔴 **調整枠（Ric）**: 寿命 15s は「縄張り」としては短い可能性。registry で即変更可。
  検証リグは `xgear.GorbLifeMul`（Cheat・既定 1.0）で伸ばして連鎖を実証した（出荷値は不変）

## 0e. v2 検証要件（docs/13 §12 の 4 条件 / v1 §8 を上書き）

- 🔴 **PE 非照射の陰性対照**（v1 の「PE を撃つ」検証は**設計変更で無効化**）:
  構造的に不可能（候補 iterator が無い）+ **分母**（範囲内に PE がいた scan 数）を出して主張する
- 非貢献者は撃たれ、貢献者は撃たれない（A/B・同一ラン）
- **そらし → 吸収 → 段階 +1 → 免疫**の一連を無人ボット 2 体で実証
- 段階ごとの range/高度/SLOW が registry どおり（[TURF] 段階 ログと突合）
- 消灯中の非貢献者が撃たれない（D-2 維持）
- 執行ドロップとの接続（創発）: 縄張りデバフ → Guardian 執行 → ドロップ、が 8 分ラン内で
  観測されるか。**起きなければ起きなかったと報告**
- [TURF] ログ = territory 生成 / 侵入検知 / 照射 / そらし / 吸収・段階上昇 / 貢献者登録 /
  免疫スキップ（全て機械判定可能）
- ベンチ 8/8 / NaN 0 / 版間比較（PinGearKey）/ 性能

## 0f. 将来枠（v2 で追加）

- **貢献者の色が球に環として加わる**表現（同盟の可視化 = 光の言語）
- **徘徊機体が通行料を払う AI**（archetype 別の判断 = COLLECTOR は払い、EXECUTOR は睨む等）
- **段階上限の可変**（registry で 4 段以上を許す = TURF_MaxStage の CFG 化は済み）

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
| **打ち上げ球** | **TURF_BALL(新規・ORB_ 系)** | 機体が打ち上げる設置型デバフ砲台 |

CC は実装前にコード識別子・ログタグの衝突がないことを確認すること
(ログタグ: 強化オーブ=[ORB] 既存なら、打ち上げ球は **[TURF]** を提案)。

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
TURF_Key           = G(提案・リマップ可)
TURF_Height        = 6.0 m(機体上空)
TURF_ArmSec        = 3.0
TURF_RangeM        = 20.0
TURF_LifetimeSec   = 15.0(ARMED 後)
TURF_FireWindupSec = 0.4
TURF_FireIntervalSec = 2.0
TURF_CDSec         = 20.0
TURF_EnergyCost    = 20
TURF_MaxActive     = 1(所有者あたり)
```

---

## 2. 効果プリミティブ(拡張性の核・その1)

効果は**固定の小さなプリミティブの合成**で表現する。新しい球 = プリミティブの組合せ+パラメータ。
新プリミティブの追加は C++ 変更(稀)、新しい球の追加はデータのみ(頻繁)。

| プリミティブ | 効果 | パラメータ | ボット用の機械的アナログ |
|---|---|---|---|
| SLOW | 速度低下 | mul(0.70)/ sec(3.0) | そのまま効く |
| BLIND | 視界不良 | strength / sec(3.0) | **視認距離 ×0.4**(前照灯検証 v10 の視認イベント指標を再利用して測定可能) |

基本実装の球(TURF_STD)= **SLOW + BLIND(弱)**。Ric 指示「現実装では基本機能のみ」。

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

単一真実源: **data/turf_balls.txt**(guardian_motions.txt と同方式・C++ に球名を書かない)

```
# orb_id | display | mesh(turf_ball/ 内のファイル名 or STD_PROXY) | anchor | effects | range | arm | lifetime | fire_interval | targeting | hp | tint_source
TURF_STD | 標準球 | STD_PROXY | fixed | SLOW(0.70,3.0)+BLIND(0.4,3.0) | 20 | 3.0 | 15 | 2.0 | nearest | 0 | owner_gear
# TURF_HEAVY | 重球 | TURF_02.glb | fixed | SLOW(0.55,2.0) | 16 | 4.0 | 12 | 2.5 | nearest | 0 | owner_gear   ← 追加例(コメントアウト)
```

**追加手順(3手・README 化すること)**:
1. glb を `assets/ai_models/turf_ball/` に置く
2. turf_balls.txt に1行足す
3. ready を実行(検品 → conform → 取り込みが自動で走る)

**起動時検証(silent pass 封じ・docs/13 §11 準拠)**:
- registry の mesh が実在しない → 🔴 MISSING で中断(SKIP 禁止)
- orb_id 重複 → 🔴
- effects のパースエラー → 🔴(黙って既定値にしない)
- [TURF] 起動ログ: 全 orb_id / mesh / effects を毎起動出力

---

## 6. アセット統一規格(発注の規格)

| 項目 | 規格 |
|---|---|
| 配置先 | assets/ai_models/turf_ball/ |
| 命名 | TURF_<NN>_<短名>.glb(例: TURF_01_std.glb) |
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

**発注ずみ例 — ✅ TURF_01（1号機）生成・受領済み（Ric / 2026-08-20 完成版）**:
```
A single territorial drone turret for a sci-fi game — a faceted glass orb
device that guards its turf. Spherical glass core with a gear-toothed dark
metal ring frame and small antenna spikes, colorless white glowing core
(strictly no color tint — color is applied at runtime in the game engine),
floating device, single object, centered, dark neutral background,
no text or lettering anywhere, PBR materials, game-ready prop.
```
受領実測（v29.1 検品）: raw 最大差し渡し **1.000m** / 原点 = 中心 ✅ / tris **1,441,654**
（§6 予算 60k を超過 — **記録のみ・reject しない** = docs/13 §3。Nanite 前提）/
1 mesh・1 material / NormalGL の "orm" 部分一致は 02 の Normal 先判定で安全。
conform = `--scale-diameter 1.2`（**BIN sha256 一致 = 無改変の機械証明**）→ `TURF_01_std_ai.glb`。
tint 実装 = **内部コア方式**（外殻の無彩色 PBR は保ち、内側に自機色の発光コア = プロンプトの
「colorless glowing core — color is applied at runtime」の文字どおり）。

---

## 8. 検証要件(docs/13 §12 の4条件)

- **[TURF] 段階ログ**: launch / arm / fire(対象・効果)/ hit / expire を機械判定できる粒度で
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
| 機体別の効力差 | なし(全機 TURF_STD) | registry の per-gear 割当(Ric 指示「機体によって効力が変わる」の実装先) |

---

## 10. Ric 裁定事項(3件)

1. **D-1 アンカー = 固定** で良いか(追従型は将来枠)
2. **D-2 消灯中はターゲットから外れる** で良いか(球は光を見る = 光の経済と一貫)
3. **打ち上げキー = G** で良いか(リマップ可)
