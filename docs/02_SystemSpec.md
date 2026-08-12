# PRISMFALL — システム仕様書（ロジック層）

> 対象: ゲームロジックを**数式・状態機械・データスキーマ**として確定する。UE 実装（P2〜）の設計図。
> 前提: `PRISMFALL_DesignDecisions.md`（P0 ロック）を継承。
> 原則: **数値は §9 チューニング定数表に隔離**（ロジックと分離、後から触れる）。本文の値は初期値・要調整。
> **v0.7 すり合わせ**: レア5段(Mythic)・6機体クラス制（全機3枠）・6ステージ・**モンスター 標準8+ボス4（段階的objective）**・アイテム6・ハザード5 を反映。表層stat は SPEED/ATTACK/DEFENSE/**CONTROL**（ArtDirection §6）。クラッシュ数式§2 は内部で維持。
> Document version: v0.5 → **v0.7 同期**

---

## 0. 用語と正規化

- `RPMn` = 現在 RPM / 最大 RPM（0.0〜1.0 に正規化）。**以降の式は RPMn を使う**（コア間で公平に比較するため）。
- **`HP = 0` → 死**（ギア崩壊＝回転停止＝シャッター死 / v0.3 案A・§1）。`RPMn` は**戦闘モディファイア**であって生命ではない（RPMn=0 でも即死しない）。
- スコア `S` = 累積吸収クリスタル量（成長の母数）。
- すべての判定は**サーバ権威**。クライアント値は表示専用。

---

## 1. HP + RPM モデル（v0.3 確定・案A / ArtDirection §7）

**生命ゲージ = HP（回転インテグリティ）**。被ダメージで HP が減り、**HP 0 = ギア崩壊（回転停止 = シャッター死）**。
**RPM = 戦闘モディファイア**（火力・クラッシュ勝率・オーラ半径を左右する“回転の勢い”）。回転が戦いの動詞という P-1 の魂は、死の演出（HP0でギアが飛散）と RPM の戦闘寄与として存続する。

### 1.1 状態量

| 量 | 意味 | 供給 | 消費 |
|----|------|------|------|
| `HP` | 生命（回転インテグリティ）。0で死 | クリスタル回収 / リペア | 被クラッシュ・被ビーム |
| `RPMn` | 戦闘の勢い（0.0–1.0）。火力/クラッシュ/オーラを左右 | スピンアップ / 巡航維持 | ビーム発射 / 被クラッシュ |
| `Energy` | アクティブ燃料 | クリスタル回収 / 時間回復 | スピンアップ / ビーム / ブリンク |
| `Cruise` | 無入力時に落ち着く RPMn | コア固有 | — |

### 1.2 挙動

```
毎フレーム:
  RPMn は Cruise に向かって収束（drift）
    ・RPMn > Cruise → 微減衰（スピンアップ/ビーム後の余韻が冷める）
    ・RPMn < Cruise → 微回復
  HP は被ダメージでのみ大きく減る。クリスタル/リペアで回復（Max=HP上限）
  クリスタル吸収で HP 回復 + Energy 回復 + RPMn 上乗せ
```

- **スピンアップ（アクティブ）**: Energy 消費で短時間 `RPMn` を Cruise 超へブースト（火力・クラッシュ勝率・オーラ半径↑）。クラッシュ/ビームの瞬間に合わせるのが上手さ。
- **設計意図**: HP バー（アート準拠）で生死を分かりやすく。RPM は「回さないと弱い」戦闘リズムを担い、常時減衰の煩わしさは持たせない。

### 1.3 派生値

```
TipSpeed   = RPMn × RadiusTier係数        # 近接与ダメージ・オーラ半径の基
AuraRadius = base_aura × (1 + RPMn × k_aura) × RadiusTier係数
ContactDmg = base_dmg × TipSpeed          # オーラ接触の継続HP削り
```

---

## 1b. 遠隔ビーム レイヤー（v0.3 追加・「光線もあり」）

コンセプトアートの光線を正式レイヤー化。**ただしゲームの核＝近接クラッシュ（＝奪う）を殺さない**設計。

### 1b.1 二層戦闘モデル

| レイヤー | 手段 | 効果 | ブレード奪取 |
|---------|------|------|-------------|
| **近接クラッシュ**（核） | 回転体をぶつける | HP削り + ブレード破損 + ノックバック | **可**（撃破/隣接シャッターで奪える） |
| **遠隔ビーム**（副） | スピン変換ランス / ロックオンテザー / アビリティ | 遠隔HP削り・牽制・ゾーニング・トドメ | **不可** |

→ **奪うには近づくしかない**。ビームは削り/牽制/トドメ専用。「回転ギアで戦い、ブレードを奪え」の melee 魂を保持。

### 1b.2 ビーム機構（スピン変換ランス）

```
発射コスト = Energy + 一時的に RPMn を消費（回転をほどいて光線に変換）
   → 発射直後は RPMn が下がる = 近接で脆くなる（リスク＆リワード）
射程/挙動: 直線ランス（即着弾）or ロックオンテザー（射線が続く限りHP継続削り、遮蔽/ワープで切断）
反撃: テレグラフあり。SHIFTダッシュ / Legendaryブリンク / 遮蔽で回避。高SPEEDで距離を詰めて melee へ持ち込む
```

- **テーマ整合**: 「回転をほどいてランスを撃つ」→ 回転コア世界観に接続。撃つほど自分の回転が落ちる緊張。
- 一部は E/R アビリティ（§ArtDirection 8）として、一部はコア固有のチャージ攻撃として実装。

---

## 2. クラッシュ解決（PvP の核 / 読み合い）

2 機のオーラ or ブレードが重なった瞬間に判定。**弾を撃たず、回転体をぶつける。**

### 2.1 クラッシュ威力

```
ClashPower = RPMn × Mass × AngleFactor × EdgeSharpness
```

| 因子 | 由来 | 範囲（初期） |
|------|------|-------------|
| `RPMn` | 現在回転（スピンアップで跳ねる） | 0.0–1.0 |
| `Mass` | 機体固有（`GM_COREDRILL`/`GM_RINGBLADE` 重 / `GM_TRIEDGE` 軽） | 0.8–1.4 |
| `AngleFactor` | **攻撃が当たった相対角** | 下表 |
| `EdgeSharpness` | 接触ブレードの鋭さ（形状由来） | 0.8–1.2 |

**AngleFactor（攻撃側視点 / 立ち回りの肝）**

| 相手のどこに当てたか | AngleFactor |
|---------------------|-------------|
| 背面（ブレードが向いていない） | 1.6 |
| 側面 | 1.3 |
| 正面同士（ブレード対ブレード） | 1.0（両者チップ） |

→ **側面・背面を取る = LOL のスキルショット/位置取り**。正面ゴリ押しは質量ゲーになり、質量の低い高 RPM 機は「回り込む」ことで勝つ設計。

### 2.2 結果

```
Δ = ClashPower_win − ClashPower_lose

敗者 HP ダメージ     = k_hp × Δ + baseline_chip        # v0.3: RPMn→HP
敗者 RPMn ロス       = k_rpmloss × Δ                    # 勢いも削がれ次の交戦が不利に
敗者ブレード耐久ダメ = k_dur × Δ × (1 / BladeThickness)   # 厚いほど割れにくい
両者ノックバック     = k_kb × ClashPower_win（敗者に強く働く）
勝者スピンアップ余韻  = 微小 RPMn 保持ボーナス（連撃を許容）
```

- **正面同士（Δ≈0）**: 両者が `baseline_chip` を食らう → 睨み合いは消耗。長引かせない。
- **一撃キル条件**: 敗者 `HP` が 0 に到達 → シャッター（§6 破砕演出）。近接撃破 or 隣接シャッター時のみ**ブレード奪取可**（§1b.1）。

---

## 3. 成長ループ（agar.io / ソフトキャップ）

### 3.1 ティア表（初期値・要調整）

> **v0.5 改定**: ブレードスロットの基数は**全機体3枠で共通**（ArtDirection §5b。フォームは輪郭差であって枠数差ではない）。Tier 成長は主に **サイズ・ステータス・ブレード強化容量** を伸ばし、スロットは高Tierで **+0〜2 のボーナス枠**に留める。下表の「スロットボーナス」は基数3への加算 → **最大5枠**。

| Tier | 到達 S（累積） | Radius係数 | Mass加算 | スロットボーナス |
|------|---------------|-----------|---------|-----------------|
| 0 | 0 | 1.00 | +0.0 | +0 |
| 1 | 50 | 1.15 | +0.05 | +0 |
| 2 | 150 | 1.30 | +0.10 | +0 |
| 3 | 350 | 1.45 | +0.15 | +1 |
| 4 | 700 | 1.60 | +0.20 | +1 |
| 5 | 1200 | 1.75 | +0.25 | +2 |
| 6（cap） | 1900 | 1.90 | +0.30 | +2 |

- **閾値が幾何級数的に増える = 逓減（対数ソフトキャップ, D-3 / R-6）**。Tier6 で打ち止め。
- 大きいほど強いが**鈍重で的が大きい**（AuraRadius↑ = 被弾面積↑、旋回鈍化）。agar.io のジレンマを踏襲。
- **死亡時**: 累積 S の一定割合（初期 40%）を失って再ドロップイン。全ブレードはフィールドに散布（§4）。

---

## 4. ブレード：装着・耐久・奪取

### 4.1 装着

- スロット数 = **3（全機体共通）+ Tierボーナス0〜2 = 最大5**（§3.1・v0.5）。空きスロットに拾ったブレードを装着。
- 各ブレードは **形状（geometry_id）× レア（rarity）× 強化レベル(+N)** の組。形状は当たり判定/リーチ/鋭さ、レアは色と特殊効果、+N はステータス強化。
- **+N 強化（v0.4・COLLECT & UPGRADE）**: マッチ中にクリスタル/重複ブレードで装着中 BLADE/MACHINE の +N を上げる。**マッチ終了でリセット**（R-2 公平性、ArtDirection §12c）。恒久 power 化はしない。

### 4.2 耐久 FSM（4 状態）

```
INTACT (100%) ──クラッシュ敗北──▶ CHIPPED (66%)
CHIPPED ──────────────────────▶ CRACKED (33%)
CRACKED ──────────────────────▶ SHATTERED (0%) → 消滅（image1 VFX）
  ▲                                   
  └── リペア（クリスタルノード/回収）で 1 段回復（SHATTERED からは不可）
```

```
Durability_base = thickness × k_thick
段階閾値 = 100% / 66% / 33% / 0%
```

### 4.3 奪取（Loot / P-2）

```
プレイヤー撃破時:
  被撃破機の全装着ブレードを物理オブジェクトとしてフィールドに散布
  散布ブレードは decay_timer 後に結晶化して消滅（回収圧）
  他プレイヤーは空きスロットに拾って装着可
```

- **設計意図**: 「あいつのプリズムブレードを奪った」という即物的快感。強さ = 見た目に直結（P-3）。

---

## 5. モンスター & Objective（2 層 / D-4）

> **v0.7 改定（ArtDirection §5d・④準拠）**: **標準8種 + ボス4種**に拡張。旧 `MON_ELITE_GUARDIAN` / `MON_CRYSTAL_LORD` は**ボス4体系に吸収して廃止**。**ポイント + エネルギー + 固有ドロップ。ボスは固有名ブレード確定（Mythic/Legendary）。**

### 5.1 標準モンスター（8 種）

| monster_id | 名称 | ポイント | HP | 挙動（AI） | ドロップ |
|-----------|------|---------|----|-----------|---------|
| MON_ENERGY_ORB | エネルギーオーブ | 5P | 極低 | 一定時間で**分裂し増殖** | エネルギー粒子 |
| MON_CRYSTAL_SPIDER | クリスタルスパイダー | 10P | 低 | 近接プレイヤーを**追尾** | クリスタルの欠片 |
| MON_CORE_MINION | コアミニオン | 15P | 低 | **突進して自爆**（群れで出現） | コアモジュール |
| MON_BLINK_WASP | ブリンクワスプ | 20P | 低 | **高速移動で奇襲** | ワスプの羽根 |
| MON_DEFENSE_DRONE | ディフェンスドローン | 25P | 中 | **レーザーを継続発射**（遠隔） | ドローンチップ |
| MON_SHARD_GOLEM | シャードゴーレム | 30P | 中 | 地面を叩き**範囲ダメージ** | シャードコア + 時限バフ |
| MON_SHIELD_CRAB | シールドクラブ | 35P | 中 | **シールド展開で正面耐性↑** | シールドプレート |
| MON_PLASMA_HOUND | プラズマハウンド | 40P | 高 | **ロックオンで連続噛みつき** | プラズマジェム |

- バフは**時間制限付き持ち込み**（LOL のバフ）。狩る/横取りの読み合いを作る。
- **AI 挙動の設計意図**: 8種が異なる対処を要求する。特に `MON_SHIELD_CRAB` は**正面耐性が高く側面/背面が弱い** → クラッシュの `AngleFactor`（§2.1）を PvE で学習させる導線。`MON_DEFENSE_DRONE` は遠隔ビーム（§1b）の PvE 版で、遮蔽の価値を教える。
- **`MON_ENERGY_ORB` の分裂は上限必須**: 放置で無限増殖すると Actor 数が破綻する（Roadmap §3 / K-1）。`orb_split_max` で総数を制限する。

### 5.2 ボス（4 種・**段階的 objective**）

| monster_id | 名称 | ポイント | 挙動 | ドロップ |
|-----------|------|---------|------|---------|
| MON_CRYSTAL_BEHEMOTH | B-01 クリスタルベヒモス | 500P | 重撃（範囲）+ クリスタル召喚 | ベヒモスブレード |
| MON_VOID_SENTINEL | B-02 ヴォイドセンチネル | 800P | ワープ移動 + 広範囲ビーム | センチネルコアブレード |
| MON_NEO_TYRANT | B-03 ネオタイラント | 1,200P | 追尾ミサイル + 近接コンボ | タイラントブレード |
| MON_APEX_OVERLORD | B-04 エイペックスオーバーロード | 2,000P | 全フィールド攻撃 + 時間停止 | オーバーロードブレード |

**段階的スポーン（540秒マッチと接続 / ArtDirection §5d.2）**

```
t=120s  B-01 CRYSTAL BEHEMOTH  解禁
t=240s  B-02 VOID SENTINEL     解禁
t=360s  B-03 NEO-TYRANT        解禁
t=450s  B-04 APEX OVERLORD     解禁（終盤の焦点・2,000P で順位が動く）
```

| 属性 | 値（初期） |
|------|-----------|
| マップ配置 | 各ボス 1 箇所（同時に複数体は湧かせない） |
| 可視化 | 位置・湧き時刻を**全員に公開**（R-3 / 争奪戦を誘発） |
| 撃破報酬 | **固有名ブレード確定ドロップ** + 撃破者に強力な時限マップバフ |
| リスポーン | 原則**マッチ内1回**（`APEX OVERLORD` は湧いたら再湧きなし） |

- FFA なので**撃破者個人**への強バフ。周囲は横取り/背後キルを狙う → 戦況の焦点が生まれる。
- **逆転構造（R-6）**: 終盤 2,000P は「先行者の勝ち逃げ」を防ぐ。同時に撃破者は**バウンティ対象**（§6.1）になり、取っただけでは勝てない。
- **固有名ブレードは geometry を新規作成しない**: 36形状 + Mythic ティント + 固有 `effect_id` + 固有表示名で表現（`07_Decisions_v06.md` Q-E）。

### 5.3 ポイントアイテム（拾得物 / ArtDirection §5e）

モンスタードロップとは別に、フィールドに直接湧く拾得物レイヤー。

| item_id | 効果 | 持続 |
|--------|------|------|
| ITEM_ENERGY_CRYSTAL | 即時ポイント獲得（5P） | 即時 |
| ITEM_SPEED_ORB | 移動速度 UP | 15s |
| ITEM_ATTACK_CORE | 攻撃力 UP | 20s |
| ITEM_SHIELD_MATRIX | シールド付与 | 30s |
| ITEM_XP_UNIT | 獲得 XP UP（**マッチ内 XP のみ** / R-2・R-8） | 30s |
| ITEM_RANDOM_BUFF | ランダム強化 | 可変 |

- 効果は `DT_Buffs`（§8.4）に id → パラメータで定義。**ロジックにハードコードしない**。
- バフ効果中は**視認可能なオーラ/アイコンを出す**（R-3・隠しバフ禁止）。

### 5.4 環境ハザード（ArtDirection §5f）

| hazard_id | 効果 |
|----------|------|
| HAZ_CRYSTAL_SPIKE | 接触でダメージ |
| HAZ_ENERGY_STORM | エリア内で継続ダメージ（ABYSS GATE の外周収縮の実体） |
| HAZ_GRAVITY_WELL | 吸引エリアに引き寄せ（実装コスト高・後回し） |
| HAZ_LASER_GRID | 一定間隔でレーザー攻撃 |
| HAZ_WARP_GATE | ランダム移動（既存 `WARP_gate_*` の再掲。新規アセットではない） |

- ハザード判定は**すべてサーバ権威**。クライアントの当たり判定を信用しない。
- ダメージ・間隔は §9 チューニング定数。

---

## 6. キルストリーク & 破砕演出

### 6.1 ストリーク段階（初期値）

| 撃破連鎖 | 称号 | バフ | バウンティ | 演出 |
|---------|------|------|-----------|------|
| 3 | Sharpened | RPMn上限 +5% | 小 | オーラ着色 |
| 5 | The Cutter | +10% + Energy回復↑ | 中 | HUD アナウンス + 発光 |
| 8 | The Grinder | +15% | 大 | 全体アナウンス |
| 10+ | Refractor Prime | +20% + 常時可視 | 特大 | 虹オーラ + 全マップ位置警告 |

- **バウンティ（Shutdown）**: ストリーク保持者を倒すと追加 S。高ストリーク = 全員の標的（逆転構造、R-6 と連動）。

### 6.2 破砕演出（R-7 / 最優先 VFX 予算）

```
死亡 / ブレード SHATTERED:
  → Blender 由来の破片プリセット（A-4）を Niagara メッシュパーティクルで放射
  → image1 の三角破片 + ネオンエッジ（青〜マゼンタ）
  → 破壊の瞬間を最も美しく（設計の快感の核）
```

---

## 7. 状態機械（FSM）— 実装前の必須定義

### 7.1 マシン FSM

```
SPAWNING
  └─▶ ALIVE
        ├─ CRUISE      （通常）
        ├─ SPINUP      （アクティブ中：火力/クラッシュ↑、Energy消費）
        ├─ CLASHING    （接触判定解決中：極短、ノックバック適用）
        └─ STUNNED     （大敗北時の短硬直：任意、初期は無しでも可）
  ALIVE(HP→0) ─▶ DYING(SHATTER) ─▶ SPAWNING     ※死因は HP=0（案A・§0/§1）。RPMn=0 は死ではない
```

### 7.2 ブレード FSM
（§4.2 参照）`INTACT→CHIPPED→CRACKED→SHATTERED`（+ 逆方向リペア 1 段）。ドロップ後: `DROPPED→(PICKED | DECAYED)`。

### 7.3 マッチ / セッション FSM（v0.3・タイマー確定）

「タイマーあり」確定に伴い、**時限マッチ + 自由途中参加**のハイブリッドに改定（旧「試合概念なし」を置換）。

```
マッチ層:
  MATCH_ACTIVE (matchTimer 進行, 例 08:45)
     ─(matchTimer→0)▶ SCORING ─▶ RANK&REWARD 配布 ─▶ 次 MATCH_ACTIVE

プレイヤー層（マッチ内・agar.io 型）:
  DROP_IN ─▶ PLAYING ─▶ DEATH ─▶ DROP_IN   （マッチ中いつでも出入り = FREE FALL）
```

- **FREE FALL 柱を保持**: マッチ途中でもドロップイン可。死んだら小さく再参加。
- **マッチ内成長**: 死亡で小型化・再成長（agar.io ループはマッチ内で回る）。
- **マッチ終了**: タイマー0でリーダーボード確定 → RANK & REWARD 配布 → 次マッチ。
- 生存が長い/大きいほどマッチ終了時ランクが上=報酬↑。「生き延びた時間」の価値は残る。

### 7.4 Objective FSM（v0.7・段階的ボス）

```
LOCKED ─(マッチ経過が boss_spawn_bNN に到達)▶ DORMANT
DORMANT ─(湧き)▶ ACTIVE ─(撃破)▶ DEFEATED
   ※ B-01〜B-03 はリスポーンタイマで DORMANT へ戻せる（任意）
   ※ B-04 APEX OVERLORD は DEFEATED で終端（マッチ内再湧きなし）
```

- `LOCKED` 状態でも**湧き予定時刻は全員に可視化**する（R-3・争奪の準備を許す）。

---

## 8. データスキーマ（DataTable / 単一真実源と接続）

Blender の**形状**と UE の**性能**を、命名規約で結ぶ（`asset_manifest.json` が geometry 側、以下が性能側）。

### 8.1 `DT_Machines`（ギアマシン / v0.5・6機体クラス制）

| フィールド | 型 | 例 |
|-----------|----|----|
| machine_id | string | `GM_SPINNER` |
| class | enum | ASSAULT/ASSASSIN/DEFENDER/ALL_ROUNDER/ARTILLERY/DESTROYER |
| rpm_max | int | 6000 |
| cruise_ratio | float | 0.50 |
| mass | float | 1.4 |
| torque | float | 0.7 |
| control | float | 0.8 |（v0.5: 高RPM時の安定性・Energy運用効率）
| base_radius | float | 1.0 |
| energy_max | float | 100 |
| slot_base | int | 3 |（全機体3枠 + Tierボーナス）

**6 機体**（ArtDirection §5b）: `GM_SPINNER`(ASSAULT) / `GM_TRIEDGE`(ASSASSIN) / `GM_RINGBLADE`(DEFENDER) / `GM_XGEAR`(ALL_ROUNDER) / `GM_STARBLADE`(ARTILLERY・ビーム主体) / `GM_COREDRILL`(DESTROYER)。
※ 旧 `DT_Cores`（GRINDER/SPINNER/DRIFTER 3種）は廃止・本表に置換。

### 8.2 `DT_Blades`（形状 × レアで性能確定）

| フィールド | 型 | 例 |
|-----------|----|----|
| blade_key | string | `BLADE_L3_T2_F2` |（geometry_id, manifest と一致）
| length | float | 120 |
| thickness | float | 0.4 |
| facets | int | 6 |
| edge_sharpness | float | 1.1 |
| durability_base | float | 60 |
| rarity | enum | Common/Rare/Epic/Legendary/**Mythic** ※v0.5・5段(ArtDirection §5) |
| effect_id | string | `EF_MYTHIC_*`(Mythic) / `EF_BLINK`(Legendary) / `EF_COUNTER`(Epic) / `EF_PULL`(Rare) |
| tint | color | **Common 白/シルバー / Rare シアン / Epic 紫 / Legendary 金-オレンジ / Mythic マゼンタ-ピンク**（v0.7・③準拠 / ArtDirection §5・§11） |
| display_name | string | 通常は空。ボスドロップの固有名ブレード（例 `オーバーロードブレード`）のみ設定（§5.2 / Q-E） |

- **rarity と geometry は直交**: 同一形状に別レアを載せられる（`blade_key × rarity` でインスタンス化）。

### 8.3 `DT_Monsters`（v0.7・標準8 + ボス4）

| フィールド | 型 | 例 |
|-----------|----|----|
| monster_id | string | `MON_SHARD_GOLEM` |
| hp | int | 300 |
| score_reward | int | 30 |
| ai_behavior | enum | CHASE / SUICIDE / SPLIT / BLINK / RANGED / AOE / GUARD / LOCKON |
| drop_id | string | `DROP_SHARD_CORE` |
| buff_id | string | `BUFF_RPM_UP`（無しなら空） |
| respawn_sec | int | 30 |
| is_objective | bool | false |
| spawn_at_sec | int | ボスのみ。マッチ開始からの解禁秒（`MON_APEX_OVERLORD`=450） |

### 8.4 `DT_Effects` / `DT_Buffs`
特殊効果（EF_BLINK, EF_COUNTER, EF_MYTHIC_*…）とバフ（BUFF_RPM_UP…）を id → パラメータで定義。**§5.3 のアイテム効果（SPEED/ATTACK/SHIELD/XP/RANDOM）もここに載せる**。効果はロジックからハードコードせず**データ駆動**（追加が承認ゲートだけで済むように）。

### 8.5 `DT_Items` / `DT_Hazards`（v0.7 追加）

| DT | 主フィールド |
|----|-------------|
| `DT_Items` | `item_id` / `buff_id`（→ DT_Buffs） / `duration_sec` / `instant_points` / `geometry_id`（A-3 流用） |
| `DT_Hazards` | `hazard_id` / `damage` or `dps` / `interval_sec` / `radius` / `geometry_id`（無しなら UE VFX/ボリューム） |

---

## 9. チューニング定数表（ロジックから隔離・ここだけ触れば調整可能）

| 定数 | 意味 | 初期値 |
|------|------|--------|
| `k_aura` | RPMn→オーラ半径係数 | 0.5 |
| `k_hp` | クラッシュ差→HPダメ係数（v0.3） | 0.15 |
| `k_rpmloss` | クラッシュ差→敗者RPMnロス係数（v0.3） | 0.10 |
| `baseline_chip` | 正面クラッシュの相互チップ | 0.03 |
| `k_dur` | クラッシュ差→耐久ダメ係数 | 1.0 |
| `k_kb` | ノックバック係数 | 1.0 |
| `drift_rate` | RPMn の Cruise 収束速度 | 0.02/s |
| `crystal_hp_gain` | クリスタル1個の HP 回復（v0.3） | 40 |
| `crystal_rpm_gain` | クリスタル1個の RPMn 上乗せ | 0.05 |
| `beam_energy_cost` | ビーム発射 Energy コスト（v0.3） | 25 |
| `beam_rpm_dump` | ビーム発射時の RPMn 消費（v0.3） | 0.20 |
| `beam_damage` | 直線ランス HP ダメージ（v0.3） | 120 |
| `beam_tether_dps` | ロックオンテザー 秒間HP削り（v0.3） | 60 |
| `match_length_sec` | マッチ長（v0.3・アート 08:45 準拠） | 540 |
| `death_score_loss` | 死亡時 S 喪失割合 | 0.40 |
| `blade_decay_sec` | 散布ブレードの消滅時間 | 15 |
| **`boss_spawn_b01`〜`b04`** | 各ボスの解禁秒（マッチ開始から / v0.7） | 120 / 240 / 360 / 450 |
| **`boss_points_b01`〜`b04`** | ボス撃破ポイント（v0.7・④準拠） | 500 / 800 / 1200 / 2000 |
| **`boss_respawn_b01`〜`b03`** | B-01〜03 のリスポーン（B-04 は再湧きなし） | 90 |
| **`orb_split_max`** | `MON_ENERGY_ORB` の分裂による同時存在上限（Actor 数保護 / K-1） | 12 |
| **`item_speed_sec`** | SPEED ORB 持続 | 15 |
| **`item_attack_sec`** | ATTACK CORE 持続 | 20 |
| **`item_shield_sec`** | SHIELD MATRIX 持続 | 30 |
| **`item_xp_sec`** | XP UNIT 持続（マッチ内 XP のみ） | 30 |
| **`item_crystal_points`** | ENERGY CRYSTAL の即時ポイント | 5 |
| **`hazard_spike_damage`** | CRYSTAL SPIKE 接触ダメージ | 60 |
| **`hazard_storm_dps`** | ENERGY STORM 継続ダメージ | 40 |
| **`hazard_laser_interval`** | LASER GRID の発射間隔（秒） | 3 |

> **運用**: 数値調整はこの表のみで行う。式の構造（§1〜6）は R-1 を侵さない限り凍結。プレイテストで動くのは値だけ。

---

## 10. 実装順の含意（UE 着手時の推奨順）

紙が固まった今、UE が触れるようになったら以下の順が安全（オフライン先行 / D-5）:

1. `DT_Machines` + マシン FSM + RPM モデル（§1, §7.1）→ **回転操作感の検証（R-1）**
2. クラッシュ解決（§2）+ ブレード FSM（§4.2）
3. 成長ティア（§3）+ 奪取（§4.3）
4. モンスター（§5.1）→ アイテム/ハザード（§5.3/§5.4）→ **段階的ボス objective（§5.2・§7.4）**
5. キルストリーク/破砕演出（§6）
6. → ここまでオフラインで完成 → **P5 ネットコードを上に載せる**

数式・状態・データが全て確定しているので、各ステップは CC への構造化プロンプトに落とせる。
