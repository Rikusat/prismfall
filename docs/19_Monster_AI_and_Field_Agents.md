# docs/19 モンスター AI・フィールドエージェント(Monster AI & Field Agents)v1.0

> 🔴 **v49 改訂（2026-08-30 / docs/49 §3・§4）**: Guardian の**外周遊撃は廃止** — 徘徊 = 自分の狩場
> （管轄中心）の**周回 20〜40m**（留守を作らない・獲物は必ず番人の足元）。前方視野は**視線ライト**
> （コーン = 捕食判定の実効値・通常紫 / 捕食選定 = 赤）で常時可視 = R-3「見た目 = 判定」。

起案: 設計ディレクター(Fable 5)/ 承認: Ric / 実装: CC
状態: **設計確定・実装待ち**。全定数 CFG(XGearTuning.h `MOB` / `AGENT` 節)。
docs 優先: ポイント値・寸法・価値 tier は docs/00 §5d.0 / docs/16 §4 が正。本書は**挙動**のみを定義する。

---

## 0. 参照と継承
- **TERA CβT 序盤プレイ(ufKlVWYvyao)**: ノンタゲ戦闘、テレグラフ(予備動作)付き攻撃、近接 aggro、リーシュ帰還と HP 全快、社会 aggro、BAM(大型モンスター)
- **エアライド CPU 機体**(参照 v9mMxRglIF8): アイテム収集と襲撃を切り替える単純な性格モデル → §7 徘徊機体
- 既存: F-1 管轄 Guardian FSM(重撃 250 / 隙 3.0 / 境界リーシュ)— 本書 §6 で結線、値は不変

---

## 1. 共通 FSM(全ポイントエネミー)

```
IDLE ──(wander timer)──▶ WANDER ──(帰着)──▶ IDLE
  │                         │
  └──(aggro 条件)──▶ ALERT(0.4s・向き直り)──▶ CHASE ──(射程内)──▶ ATTACK
                                                │                    │
                                                │  WINDUP → ACTIVE → RECOVER
                                                │                    │
                                                ◀────────────────────┘
  RETURN ◀──(leash 逸脱 / 対象喪失 8s)── CHASE / ATTACK
    └──(スポーン到達)──▶ IDLE(HP 全快)
  DEAD ──(respawn timer)──▶ IDLE
```

### 1.1 共通パラメータ(個体別値は §5)
| キー | 意味 |
|---|---|
| aggro_r | 近接 aggro 半径。**前方 120° 円錐は aggro_r、全周は aggro_r×0.5** |
| leash_r | スポーン点からのリーシュ半径。逸脱で RETURN |
| wander_r / wander_wait | 徘徊半径・待機 2〜6s |
| v_move / v_return | 移動速度 / 帰還速度(v_move ×1.5) |
| social_r | 社会 aggro 半径(同種が加勢)。Elite/Boss は 0 |
| threat_decay | ヘイト減衰 3%/s |
| respawn | 再出現秒 |

### 1.2 aggro 規則
1. 近接: 対象が円錐/全周半径に入る
2. 被弾: ダメージを受けたら距離不問で aggro(ヘイト +dmg)
3. 社会: 同種が social_r 内で aggro したら追随
4. **失速者優先**(蟲毒結線): 対象が VULNERABLE ならヘイト ×1.5 — 弱った獲物に群がる
- ヘイトテーブル: 与ダメ加算・3%/s 減衰・最上位を追跡。対象喪失 8s で RETURN

### 1.2b 🔴 v31: 群れの反撃形質（社会 aggro の転用 / docs/26 §10.4・2026-08-21）

> 🔴 **v36 撤廃（Ric 裁定・正典 = docs/37 §4）**: 本形質は削除された。PE = **滞在+微動**
> （wander 半径 6m・速度 0.6m/s 級・CFG）の「フィールドの獲物」へ静穏化。
> 維持 = 金 PE / バウンス物理（v35）/ turf SLOW 適用 / 取り込まれた者（王の演出・別系・CFG）。
> 陰性対照（撃破後 40m 内の同種が加速しない）で撤廃を機械証明する。以下は v31〜v35 の記録。

同種が**撃破される**と、周囲個体（`PACK_AvengeRM` 40m — social_r より広い =「死の匂い」）が
**20s だけ加速（`PACK_AvengeSpeedMul` ×1.45）+ 撃破者へ収束**する。「狩れば狩るほど場が荒れる」。
- 🔴 **攻撃はしない**（設計変更3 維持）。実装は thrall（M-3）と同じ **FSM バイパス** =
  攻撃経路（WINDUP/ACTIVE）に構造的に入らない。体当たりの圧のみ。
- 反撃明けは通常 FSM へ復帰（wander_r を大きく外れた個体は RETURN 無敵で帰巣 = §1.3 のまま）。
- SENTRY（v_move 0）は動かない（ヘイト記憶のみ）。ログ = `[MOB] 群れ反撃 発動/終了`。
- 金の PE（docs/26 §10.4）とは独立に重畳する（金の個体を倒せば ×5 と群れ反撃が同時に起きる）。

### 1.3 リーシュ帰還(TERA 準拠)
- leash_r 逸脱 → 即 RETURN、**無敵・v_return・ヘイト全消去**、帰着で HP 100%
- 設計意図: 「引っ張って倒す」を封じ、管轄/巣という**土地の圧**を保つ。境界ダンスは Guardian 側で担う

---

## 2. 攻撃テレグラフ標準(TERA トレース)

> 🔴 **v8.1 凍結（Ric 裁定 2026-08-16 / 設計変更3 = 狩りの純化）**: **PE は攻撃しない。**
> 本節と §3・§5 の攻撃仕様（テレグラフ・WINDUP/ACTIVE/RECOVER・攻撃列）は **PE については
> 凍結・保存**（削除しない。`xgear.PEAttack 1` で即復帰）。**テレグラフの実装と思想は
> Guardian 専用として存続**（windup 赤リング = 回避の要）。
> PE の FSM は IDLE/WANDER/ALERT/CHASE(接近のみ・接触維持距離で停止)/RETURN —
> 「逃げる・向かってくる・群れる」**体当たりで狩る対象**。狩りの手応え = 既存 ClashPower:
> プレイヤーの RPMn・速度 vs **PE の mass・edge**（§5 新列）で D と反動が決まり、
> 「強い PE ほどぶつかると重い（kb で自分が跳ね返され低速化）」は数式の帰結として成立
> （Ric 指示「相手の強度によって反動を受ける」= docs/02 §2.2 の既存挙動。数式変更なし）。

| フェーズ | 内容 |
|---|---|
| WINDUP | 0.6〜1.5s。**足元に赤デカール(形状=判定範囲)**、モーション溜め。回避窓 |
| ACTIVE | 判定 0.1〜0.3s。形状: 円 / 扇(cone)/ 直線(line)/ リング |
| RECOVER | 0.8〜2.0s。**反撃窓**(先制のリスク vs 読み = 蟲毒原則1) |
- 回避手段: 位置取り(標準)。無敵は PHANTOM Blink のみ(docs/18)
- 被弾は **HP dmg + RPMn ショック**(攻撃 weight × 0.10〜0.25)+ kb。RPMn ショックが失速へ押す(Guardian 重撃と同じ思想の小型版)

---

## 3. 与ダメージ側(モンスター → 機体)
```
dmg_hp   = 個体値
dmg_rpm  = weight × RPMn_shock(0.10 light / 0.18 mid / 0.25 heavy)
kb       = 個体値(m/s)
```
機体 → モンスターは既存 ClashPower(docs/02 §2.2)。Spin Burst 中は AF 下限 1.3(docs/18 §4.2)。

---

## 4. 部位・弱点(位置取り教育)
- **frontal_mul / rear_mul**: 正面被ダメ倍率 / 背面被ダメ倍率(個体別)
- SHIELD_CRAB は正面 ×0.3(盾)、背面 ×1.5 → 「側背面を取る」が唯一の解。強ダミー(edge 1.2)で得た教育を PE に接続

---

## 5. 個体別パラメータ(挙動のみ・寸法/ポイントは docs 優先)

> 🔴 v8.1: 「攻撃」列は凍結（§2 の但し書き）。**新列 = 体当たり狩りの手応え（mass / edge）**:
>
> | キー | 役割の手応え | mass | edge |
> |---|---|---|---|
> | MON_CRYSTAL_SPIDER | 脆い小物 = 弾き飛ばせる | 0.85 | 0.90 |
> | MON_SHARD_GOLEM | 重い壁 = 正面からは自分が跳ねる | 1.35 | 1.00 |
> | MON_SHIELD_CRAB | 前殻 = 硬くて痛い(側背面を取れ) | 1.20 | 1.15 |
> | MON_PRISM_SENTRY | 据え物 = 重いが鈍い | 1.30 | 0.80 |
> | MON_SHARD_HOUND | すばしこい獲物 | 0.85 | 0.95 |
> | MON_CRYSTAL_BEHEMOTH | 大物 = 突っ込むと大反動 | 1.40 | 1.10 |
> | MON_CRUSHER_TITAN | 巣主 = 最重最硬(高 RPMn でしか割に合わない) | 1.40 | 1.20 |
>
> 値域 = docs/02 §2.1 の MassRel 0.8〜1.4 / EdgeSharpness 0.8〜1.2 に収めた。FakeRPMn（回転の脅威度）
> は 07 の tier 表のまま。**弱点倍率（§4）と社会 aggro・リーシュ・群れ行動は不変** = 位置取り教育は残る。

| キー | 役割 | aggro_r | leash_r | v_move | HP | 攻撃(windup / 形状 / dmg / kb / RPMshock / CD)【凍結】 | 弱点 | social | respawn |
|---|---|---|---|---|---|---|---|---|---|
| MON_CRYSTAL_SPIDER | 群れ・雑魚 | 14 | 30 | 7.0 | 120 | Lunge: 0.6 / line 3m / 25 / 1.5 / light / 2.0 | 全周 ×1.0 | 12 | 20 |
| MON_SHARD_GOLEM | 鈍重タンク | 12 | 25 | 3.5 | 400 | Slam: 1.2 / circle 3m / 70 / 3.5 / heavy / 3.5 | 背面 ×1.4 | 0 | 40 |
| MON_SHIELD_CRAB | 盾持ち | 12 | 25 | 4.5 | 320 | Claw: 0.8 / cone 90° 2.5m / 45 / 2.5 / mid / 2.5 ／ Charge: 1.0 / line 8m / 60 / 4.0 / heavy / 6.0 | 正面 ×0.3・背面 ×1.5 | 8 | 40 |
| MON_PRISM_SENTRY(Elite) | 固定砲台 | 25 | **0(不動)** | 0 | 500 | Laser: 1.5 / line 25m / 80 / 2.0 / mid / 4.0(回転追尾 45°/s) | 側面 ×1.3 | 0 | 90 |
| MON_SHARD_HOUND | 群狼(3体パック) | 18 | 35 | 8.5 | 180 | Bite: 0.5 / cone 60° 2m / 30 / 2.0 / light / 1.5 ／ **側面回り込み**(§5.1) | 全周 | 20 | 30 |
| MON_CRYSTAL_BEHEMOTH | 準 BAM | 16 | 40 | 5.5 | 900 | Rush: 1.0 / line 12m / 90 / 5.0 / heavy / 5.0 ／ Stomp: 1.3 / circle 5m / 110 / 4.0 / heavy / 6.0 | 背面 ×1.3 | 0 | 120 |
| MON_CRUSHER_TITAN(Elite) | BAM | 20 | 45 | 4.0 | 1800 | Slam: 1.5 / circle 6m / 150 / 6.0 / heavy / 5.0 ／ Shockwave: 2.0 / ring r6→14m / 100 / 5.0 / heavy / 10.0 | 背面 ×1.2 | 0 | 180 |
| MON_APEX_OVERLORD(Boss) | F-1 非配置(P0-3) | — | — | — | — | 別途ボス設計書 | — | — | — |

### 5.1 HOUND パック行動
3体で1ユニット。1体が正面で牽制、2体が **±90° 側面へ回り込み**(接近角制御)。単騎で追うと側背面から噛まれる → 「群れは分断してから」の教育。
### 5.2 SENTRY(不動)
leash 0 = 追ってこない。**射線を切る**か**背後に回る**。管轄内の「危険な地形」として機能。

---

## 5b. 🔴 v9: 接地移動と Guardian 軌道予測

### 5b-1. 接地移動（ホバー廃止 = PE・Guardian。プレイヤーは docs/02 §1c のホバーのまま）
- **PE**: 足元 Z をライントレースで地形へスナップ + **傾斜に沿った姿勢**（法線 Z + 進行ヨー・
  slerp 6/s で追従 = 段差でも自然）。参照動画（docs/21 §6b-2）の「地を這う敵」と突合。
- **Guardian**: 接地 + **歩行の最小表現**（ボーンアニメなし =【暫定裁定 V9-4】）:
  ストライド 7.0m ごとの上下動 0.45m（|sin| bob）+ 重心ロール ±2.5° + **足の接地ごとに
  衝撃輪デカール**（半径 4m・0.35s）。本格歩行アニメは P3+（既録・不変）。

### 5b-2. Guardian 軌道予測攻撃（v9 タスク2）
```
着弾点 = 対象位置 + 対象速度(水平) × WardenPredictSec(0.9・CFG。0 = 旧挙動)
windup リング = **着弾点に表示**（Guardian 中心ではない）・機体も着弾点を向いて振りかぶる
命中判定    = 叩きつけ時に対象が着弾点から AttackRange 内か（= リングが示す範囲そのもの）
着弾演出    = 紫の地面噴出（参照動画のハンマー叩きつけ = docs/21 §6b-2）
```
🔴 **原則: 予測は「読める予測」でなければならない。**
予告（リング）が予測着弾点に出ることで、プレイヤーは「このまま走るとあそこに落ちる」を
視認でき、**減速・切り返しで裏切れる**。予測を導入しても §2b.2（避けられない即死を作らない）は
この原則が守る — 予告なき偏差撃ち・後出しの着弾点移動は禁止（導入時は必ず本原則に照らす）。
検証 = 直進ボット（当たるべき）/ 変針ボット（裏切れるべき）の命中率実測（`xgear.APMode` 1/2）。

## 6. Guardian(管轄)との結線
既存 F-1 実装(territorial=true / jurisdictionR=70m / 重撃 250 / 隙 3.0 / 境界リーシュ)を**不変**。本書との関係:
- Guardian は本 FSM の上位互換(ALERT/CHASE/ATTACK/RECOVER/RETURN + 執行分岐)。共通基底クラス化は CC 判断
- **複合交戦**(PE と交戦中に重撃)が F-1 の中核指標(F1-3)。PE 配置は Guardian 巣から 20〜50m 帯に濃く(docs/16 価値勾配優先)

---

## 7. 徘徊機体(エアライド CPU トレース)— 「他機体のチェイス」
性格 CFG で 3 状態を切替:
| 状態 | 条件 | 行動 |
|---|---|---|
| COLLECT | 既定 | 最寄りのクリスタル/シャードへ。PE には近寄らない(aggro_r+5m 迂回) |
| HUNT | 自 RPMn ≥ 0.6 かつ 対象(プレイヤー/他機体)が hunt_r(40m)内、かつ対象 HPn < 自 HPn+0.2 | 追尾・Spin Burst を射程 3m で使用・側面を狙う(接近角 ±60°) |
| FLEE | 自 HPn < 0.35 または VULNERABLE または Guardian 管轄内で重撃を受けた | 最寄りクリスタルへ、Guardian 巣から遠ざかる方向を優先 |
- 性格: aggression(0〜1)= HUNT 移行確率倍率 / greed = COLLECT 優先 / caution = FLEE 閾値。F-1 の 6体に分散付与(例 2 猛/2 中/2 臆病)
- **失速者を見つけたら HUNT 優先度 ×2**(蟲毒: 弱った者に群がる)。ただし Guardian 管轄内では追わない(自分が危ないから) → プレイヤーは「管轄に逃げ込む」という狡猾な選択肢を得る

---

## 8. 検証(UE 手数最小)
- `[MOB]` 段階ログ: aggro 発火(距離・理由)/ 状態遷移 / WINDUP 開始・ACTIVE・命中 or 空振り / RETURN 発火 / HP 全快
- 自動テスト(人間不要): 各個体 1 体をベンチに置き、スクリプトボットで接近→被弾→離脱→復帰。CSV: aggro 実測距離、リーシュ帰還距離、windup→hit 実時間、回避成功(RECOVER 中に反撃が入るか)。本書 §5 と突合
- Ric の役割: **狩りの手触り**(テレグラフが読めるか、側背面を取る動機が生まれるか、群れが怖いか)

---

## 9. 定数一覧(CFG キー・提案名)
```
MOB_ConeDeg=120  MOB_ConeAggroMul=1.0  MOB_AllAroundMul=0.5  MOB_AlertSec=0.4
MOB_ThreatDecay=0.03  MOB_LoseTargetSec=8  MOB_ReturnSpeedMul=1.5  MOB_VulnThreatMul=1.5
MOB_RpmShockLight=0.10  MOB_RpmShockMid=0.18  MOB_RpmShockHeavy=0.25
MOB_<KEY>_* (aggro_r / leash_r / wander_r / v_move / hp / attacks[] / frontal_mul / rear_mul / social_r / respawn)
AGENT_HuntR=40  AGENT_HuntRpmMin=0.6  AGENT_HuntHpMargin=0.2  AGENT_FleeHpn=0.35
AGENT_BurstRange=3.0  AGENT_ApproachAngle=60  AGENT_VulnHuntMul=2.0
AGENT_Personality[6] = {aggression, greed, caution}
```

---

## 10. 実装との差分（v7.0 / 2026-08-15 実装完了時点 — CC 記入）

実装 = `AXGearMob`（`tools/ue/cpp_src/XGear/XGearMob.h/.cpp`・ShowcaseActor 派生 = 検品/差し替え互換）+
`UXGearBotBrain::TickAgent`（徘徊機体 §7）。ゲート = cvar `xgear.MobAI`（既定 1）。
Mob は **XGear_F1 にのみ配置**（07_build_field v2）— VSlice/V0 には存在しないため既存挙動は構造的に不変。

### 10a. 実装上の解釈
- **テレグラフ「赤デカール」→ Debug 形状**（circle/cone/line/ring・windup 進行で赤強調・太線化）。
  マテリアルデカールは P2 演出パスで置換予定。**判定範囲そのもの**を描く原則（R-3）は実装済み。
- **社会 aggro** = 同 ModelKey かつ social_r 内へ hate +10 を伝播（SPIDER 12m / CRAB 8m / HOUND 20m）。
- **部位倍率**は攻撃者位置と Mob 前方の内積 ±0.5（±60°）で正面/側面/背面を分類。
  SENTRY 側面 ×1.3 は cpp 特例（§5 表の脚注どおり）。
- **RETURN 無敵 + 帰着全快**は TakeMobDamage 側で被弾無効化（TERA 準拠）。
- **RECOVER 窓** = 1.2s 固定（仕様帯 0.8〜2.0 の中庸。CFG 化は次回）。
- **HOUND**: FSM・パック側面回り込み（PackIndex 1/2 = ±90°）は実装済みだが、
  **F-1 には未配置**（MON_SHARD_HOUND 2.0m 再 conform が Ric 裁定待ちのため。
  裁定後に 07_build_field の PE 表へ 3 体パックを足すだけで有効になる）。
- **徘徊機体（§7）**: BotBrain の bAgentMode。1s 周期の状態判定
  （FLEE: HPn < max(0.35, caution×0.5) or VULN / HUNT: RPMn≥0.6・40m 内・HP 有利・
  **Guardian 管轄外**・確率 = aggression（対 VULN ×2）/ 残り COLLECT = 最寄りクリスタル）。
  HUNT は側面 60° オフセットで接近し 3m で Spin Burst（v7 で TryBurst の v2 ゲートを外し
  legacy 駆動でも使用可）。FLEE は管轄内の獲物を距離 ×4 ペナルティで忌避。
  性格 6 体 = 2猛/2中/2臆病（AgentPersona 表）。

### 10b. docs/19 §8 の自動テストについて
個体別ベンチ（各 1 体 + 接近→被弾→離脱 CSV）は**未実装**。今回は F-1 実地の [MOB] 段階ログ
（aggro 発火距離・遷移・WINDUP/ACTIVE/命中 or 空振り・RETURN・全快）+ 無人スモークで代替。
F1 サマリに F1-7 [HND] / F1-8 [MOB]（PE 撃破数・機体状態分布）を追加済み。

### 10c. 保留（裁定待ち / 次回）
- MON_SHARD_HOUND の F-1 配置（上記）
- ボス級（§5 対象外の B-01〜B-04）・複数プレイヤーの hate 分配検証（ソロ F-1 では単一対象）
- テレグラフのデカールマテリアル化・SENTRY レーザーのビーム VFX

---

## 11. 🔴 v52 PE 配置則（docs/51 §3 / Ric 指定・2026-08-31）

**危険と報酬を地理で結ぶ。** 級（S/M/L/XL）で湧き場所を分ける:

| 級 | 場所 | 意味 |
|---|---|---|
| **小（S・M）** | **管轄外**（巣の外） | 安全地帯に安い獲物 = 細く稼ぐ場所 |
| **大（L・XL）** | **管轄内に稀** | 危険地帯に高い獲物 = 巣に入る動機 |

- v49 の巣（狩場 = 管轄中心）と統合: **巣の中は大物が稀に湧く高危険・高報酬**、外は小物。
- 収斂（v49 §3b）で巣が統合されると **大物の湧き場所が中央へ集約**され、終盤の凝縮が強まる。
- 検証 = 級別の湧き位置分布（管轄内外の比率ログ）+ 経済シムで**小回し（安全・薄利）と
  大狙い（危険・厚利）の期待値が近接**すること（どちらの戦略も成立する = 蟲毒原則1 の保護）。

## 12. 🔴 v52 活性 PE（Active PE / docs/51 §2）

rig 付きの活発な PE。**第二幕（1:30〜）から同時 1〜3 体**。通常 PE の 2〜3 倍速で徘徊し、
**上部の的をショットで破裂させると沈静（SEDATED）** = 移動 ×0.25 / 8s。捕獲は活発なままでも可
（ネットの難度が高いだけ）。価値 = 同級 ×1.5。沈静させた者に**優先権 8s**（v46 奪取マークの文法）。
- 設計意図: 中盤の「並列作業」を**二段仕事**に変える — 撃ってから獲る。射撃（妨害の道具）が
  **狩りの道具にもなる** = 機体の射撃 pt が収入にも効く。
- 蟲毒: 沈静化させた獲物を横から掠める争いが自然に生まれる（優先権 8s は完全には防がない）。
- 受け入れ = `assets/ai_models/pe_active/<個体>/rig/<モーション>/*.glb`（ガーディアンと同構造・
  **registry 1 行で登場**する汎用経路・conform_motion_inplace 適用・的は UE 側 = バルーン文法）。
