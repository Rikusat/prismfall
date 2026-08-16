# docs/18 機体ハンドリング・物理モデル(Handling & Physics)v1.0

起案: 設計ディレクター(Fable 5)/ 承認: Ric / 実装: CC
状態: **設計確定・実装待ち**。本書の全定数は XGearTuning.h `HANDLING` 節に CFG 化(直値ゼロ)。
docs 優先原則: 本書が docs/02 §9 の既存定数と衝突する場合、**既存定数が正**(CC は [F]揺らぎ で報告)。
ただし §0.3 に列挙した項目は「設計ディレクター上書き」として本書が優先する。

---

## 0. 位置づけ

### 0.1 参照
- **カービィのエアライド シティトライアル**(参照動画 v9mMxRglIF8・TAS)
  継承する要素: ①自走感(常時前進圧)②チャージ→解放ブーストのリズム ③クイックスピン(攻撃=回転)④機体差の極端さ ⑤壁反発の質感 ⑥アイテム収集による成長 ⑦最終決戦への収束
  継承しない要素: 空中滑空(Glide)、コピー能力、パワーアップ9種の細分(X-GEAR は RPMn/HP/Energy/evo に集約)
- **既存 X-GEAR 資産**: D-1 Pawn(WASD/Shift spinup/Ctrl brake/Space dash/Q spin-flip)、RPMn / Cruise_eff / Energy / SweepR / evo、ClashPower(docs/02 §2.2・不変)、VULNERABLE FSM(§2b.1・不変)、a′(floor 中 実効閾値 0.35)

### 0.2 接続点(既存設計との結線・不変)
| 既存 | 本書での扱い |
|---|---|
| RPMn ∈ [0,1] | 上限を **1.30 まで overdrive 可**(§4.2 Spin Burst 時のみ)。通常上限 1.0 は不変 |
| Cruise_eff = 0.70×(0.4+0.6·HPn) | 不変。**通常時 RPMn の緩和目標値**として使用(§2.2) |
| ClashPower P(RPMn, mass, edge, AF, SpinRel) | **不変**。overdrive RPMn をそのまま入力する(新数式なし) |
| VULNERABLE 閾値 0.30 / a′ 0.35 | 不変 |
| kb(ノックバック m/s) | 不変。§6 で **回頭反動**を追加するのみ |
| SweepR = R_tip × evo | 不変。Burst 中のみ ×1.20 |

### 0.3 設計ディレクター上書き(本書が優先)
- 操作系を **車両相対(vehicle-relative)+ TPS 追従カメラ**に変更(§8)。マウス yaw 直接操舵は廃止(自由視点として残置)
- 「攻撃 = スピン」を **Spin Burst** として新設(§4.2)
- 壁反発・壁研ぎ(§5)、クラッシュ回頭反動(§6)を新設

---

## 1. 状態変数(1機体)

| 記号 | 意味 | 範囲 |
|---|---|---|
| ψ | 機首方位(heading) | rad |
| **v** | 水平速度ベクトル | m/s |
| RPMn | 正規化回転数 | 0〜1.30 |
| spinDir | 回転方向 | +1(CW) / −1(CCW) |
| Energy | 燃料 | 0〜100 |
| HP / HPn | 体力 | 既存 |
| evo | 進化段階 | 1/2/3 |
| t | スロットル入力 | −1〜1 |
| s | ステア入力 | −1〜1 |
| flags | braking / drifting / dashing / bursting / grinding / flipping | bool |

---

## 2. 縦力学(前後)

### 2.1 目標速度 — 🔴 **v9.1 設計変更6（Ric 体感裁定 = 機微性・初速から速い）**
```
v_tgt = t · v_max · g(RPMn)
g(r)  = G_base + (1 − G_base) · clamp(r, 0, 1.30)^γ     G_base = 0.80, γ = 0.80
a_acc = クラス値 × 2.7（ASSAULT 実効 8.1 m/s² = 0→巡航 ≈1s）
ω0    = クラス値 × 1.25、さらに低速時ボーナス ×(1 + 0.6·(1−|v|/v_max))（その場に近い旋回）
```
**設計転換の理由（Ric 体感裁定 / エアライド原点回帰）**: 旧「RPMn を育てて速くなる」は
立ち上がりの鈍さが機微性を損なった。v9.1 から**移動はいつでも機敏（初速から速い）**とし、
**RPMn の意味は「攻撃力・Clash 優位」の軸へ寄せる**（回転を育てる動機は速度でなく強さ）。
- Shift トグルブーストは維持（v_max 超 ×1.15 への到達がさらに速く = BoostRampSec）。
- **ClashPower への影響評価**: RPMn の力学（充填/緩和/Cruise_eff への収束）は一切不変 =
  **RPMn 分布は変わらない**。変わったのは RPMn→速度の写像のみ。ClashPower = f(RPMn, mass, edge,
  AF, SR) に速度項は無く、**数式・D-1 実測域とも無影響**。間接効果は「低 RPMn でも逃げ足がある」=
  失速者が位置エネルギーで粘れる方向（蟲毒原則1: 狡猾さの余地が増える側）。
- 後退: t<0 → v_max_rev = 0.35·v_max
- 速度追従: |v| → v_tgt へ、加速時 a_acc、惰行(t=0)時 a_coast=2.0、ブレーキ(Ctrl/B)時 a_brake=6.0 で線形

### 2.2 RPMn の緩和と充填 — 🔴 **v8.1 再改訂: Shift = トグルブースト**(Ric 所見 100点回・設計変更4-4)
```
通常:          RPMn → Cruise_eff  へ  k_relax = 0.25 /s で緩和
Shift(切替):   押すたびに ブースト ON/OFF をトグル。ON 中:
               ・RPMn → 1.00 へ k_charge で上昇、Energy −12/s(docs/02 §9 既存値)
               ・前進目標速度と上限 ×ChargeSpeedCap(1.15)
               ・低速からでも急加速: a = max(a_acc, v_max×Cap / BoostRampSec)  BoostRampSec = 1.2(CFG)
               ・解除 = 再度 Shift or Energy 枯渇(自然解除。regen 後に再点火可)
Ctrl+Shift:    k_charge×1.5 結合は bBrakeChargeCoupling = false のまま(v7.1 で廃止)
```
**改訂の系譜**: v1.0 原典エアライド「減速チャージ→解放」 → v7.1「保持型ブースト」(Ric 所見:
押している間ずっと速い方が UX として良い) → **v8.1「トグル式」**(Ric 所見: 切替式 + 低速からの
急加速。長押しの拘束を除き、ブースト = 状態として扱う)。
- 蟲毒原則2 との整合は不変: 対価 = Energy 枯渇後の無防備(≈8.3s で使い切る)。
- 立ち上がり BoostRampSec は体感調整枠。旧・保持型へ戻す = トグルを保持読みに変えるだけ(実装は
  bBoostToggle 1 変数に局所化)。
- AutoPilot / bot は従来どおり保持型フラグを直接書く(ベンチの再現性を守る = §10)。

### 2.3 Energy
| 事象 | 値(CFG) |
|---|---|
| 回復(停止/惰行) | +8 /s |
| 回復(巡航) | +4 /s |
| Spinup 消費 | −6 /s |
| Dash | −25 |
| Spin Burst | −20 |
| Blink(PHANTOM) | −40 |
※ 既存 Energy 定数が docs/02 §9 にあればそちらが正。

---

## 3. 横力学(旋回・グリップ・ドリフト)

### 3.1 ヨーレート
```
ω = s · ω0 · (1 − k_v · min(|v|/v_max, 1))        k_v = 0.50
```
ASSAULT: ω0=180°/s → v_max で 90°/s(速いほど曲がらない=アンダーステア)

### 3.2 グリップとドリフト
- 速度方向 dir(v) は heading ψ に **k_grip /s** で追従(ASSAULT 8.0)。差が「滑り」
- **ドリフト**: Ctrl(brake)+ steer かつ |v|>0.5·v_max → k_grip × 0.35、横スクラブ減速 3.0 m/s²
- ドリフト解放 ≥0.8s 保持で **ミニブースト +1.5 m/s**(CFG bDriftBoost=true)

### 3.3 ジャイロ偏向(ギア固有)
回転方向に沿う旋回は **+15%**、逆らう旋回は **−15%**(sign(s)·spinDir で判定)。
→ Q(spin-flip)が「旋回ツール」になる。回転方向を読み合う蟲毒的余地。

---

## 4. 能動アクション

### 4.1 Dash(Space)
| 項目 | 値 |
|---|---|
| インパルス | heading 方向 +6.0 m/s を 0.30s で付与(上限 v_max×1.35) |
| Energy | −25 |
| CD | 2.0 s |
| RPMn | −0.05(刃の空気抵抗) |
| カメラ | FOV +8(0.3s イージング) |

### 4.2 Spin Burst(攻撃 / LMB or E)— **エアライド「クイックスピン」継承・新設**
| 項目 | 値 |
|---|---|
| RPMn | **即時 +0.30(上限 1.30)** → τ=0.25s で基底へ指数減衰(体感 0.6s) |
| SweepR | ×1.20(Burst 中) |
| Energy | −20 |
| CD | 1.5 s |
| ダメージ | **既存 ClashPower をそのまま使用**(overdrive RPMn が入力されるだけ)。対モンスターも同式。Burst 中の接触は AF 下限 1.3 |
| **反動(反作用トルク)** | 機首 Δψ = −spinDir × 12° を 0.15s で(逆回転側へ回頭)、速度 −8% |
| 演出 | 二重光輪、カメラロール ±2°、ヒットストップ 60ms |
設計意図: 「攻撃すると自分も振られる」= 反動が位置取りを崩す。連打は Energy と CD と反動で自然に制限。

### 4.3 Spin Flip(Q)
既存 FlipCD を維持。追加: フリップ中 0.4s は RPMn ×0.60(角運動量の損失)。**AGILE のみ損失なし**(§7 signature)。

---

## 5. 壁反発・壁研ぎ

### 5.1 反発 — 🔴 v9.1 設計変更7: **オブジェクトは強反発（エアライド感）**
接触法線 n、法線速度 v_n = −(v·n)>0 のとき
```
v' = μ_t · v_t  −  e_n · v_n · n̂        μ_t = 0.85
e_n = 境界壁(XG_WALL タグ) = クラス値(0.22〜0.45)
      それ以外（結晶・構造物・地形段差）= **0.60**（CFG 帯 0.55〜0.65・壁より弾む）
最小反発速度 1.0 m/s
RPMn 損失 ΔR = k_wr · (v_n / v_max)      k_wr = 0.20(BULK 0.12)・**オブジェクトは ×0.4（軽微）**
オブジェクト時: 短ヒットストップ 0.03s + 火花 + カメラキック小 —「ぶつかっても止まらない」
HP 損失: 既定 0(CFG bWallChip=false・入れるなら 2%×(v_n/v_max))
```

### 5.2 壁研ぎ(Wall Grind)— **ギア固有・新設**
条件: 壁接触(距離 < SweepR+0.1m)・入射角 <25°・接触点での刃の接線速度が進行方向と**同方向**(spinDir × 壁側 sign)
- 同方向: **前方推力 +1.5 m/s²**(上限 v_max×1.10)、RPMn −0.03/s、火花演出
- 逆方向: 制動 −2.5 m/s²、RPMn −0.06/s
設計意図: 「どちらの回転で、どちら側の壁を擦るか」が速度差になる。読める人が得をする(蟲毒原則1)。CFG bWallGrind=true。

---

## 6. クラッシュ反動(既存 kb に追加)
- ヒットストップ 60ms(双方)
- **回頭反動**: 敗者 Δψ = 14°、勝者 Δψ = 4°(接触側から離れる向き)。相互チップ時 8°/8°
- 勝者は速度 −5%、敗者は既存 RPMn ロス + 速度 −15%
- カメラキック 0.3(敗者)

---

## 7. クラス表(エアライド継承・提案)

| クラス | v_max | a_acc | ω0(°/s) | k_charge(/s) | e_n | mass | edge | Signature(固有の動き) |
|---|---|---|---|---|---|---|---|---|
| **ASSAULT**(SPINNER 系) | 8.0 | 3.0 | 180 | 0.35 | 0.35 | 1.00 | 1.00 | Spin Burst 強化(+0.35 / CD 1.2) |
| **RUSH** | 10.0 | 2.4 | 120 | 0.28 | 0.45 | 0.85 | 0.90 | Afterburner: Dash 2連(CD 共有)、反動 Δψ ×2 |
| **BULK** | 6.5 | 2.0 | 140 | 0.25 | 0.22 | 1.35 | 1.15 | Slam: Burst 中 SweepR ×1.4・kb ×1.5・自速 −25% |
| **AGILE** | 7.5 | 4.0 | 220 | 0.45 | 0.35 | 0.85 | 0.90 | Counter-flip: Q に RPMn 損失なし、ドリフトブースト ×1.5 |
| **PHANTOM** | 8.5 | 3.5 | 170 | 0.40 | 0.40 | 0.75 | 0.85 | Blink: Dash に 0.15s 無敵(Energy −40) |

- v_max はエアライド TAS の体感比(Slick/Formula ≈ 1.25×、Bulk ≈ 0.8×)を X-GEAR 基準 8 m/s に写像
- 🔴 **v8.1 設計変更4-1(Ric 所見)**: v_max を**一律 +25%**(ASSAULT 8.0→**10.0**、以下比率維持:
  RUSH 12.5 / BULK 8.125 / AGILE 9.375 / PHANTOM 10.625)。体感調整枠 — 戻す = ×0.8。
  §10 ベンチの期待値は実測 v_max から導出しているため自動追従する。
- 🔴 **v8.1 設計変更4-2(Ric 所見)**: **見た目回転を速度に連動**(アイドル 30% + 速度比例 70%。
  内部 RPMn・判定は §2.0 の分離のまま不変)。設計的利点 = **回転 = 速度 = 攻撃力が視覚で読める**
  (R-3 の機体側表現。停止機体は「回っていない = 弱い」と一目で分かり、獲物選別が絵で成立する)。
- 🔴 **v8.1 設計変更4-3(Ric 所見)**: **B = 純ブレーキ**(スロットル無効化 + a_brake 6.0 で停止まで。
  制動距離は速度に比例 = 慣性)。**役割分担の提案: Ctrl = テクニカルキー**(ドリフト・急旋回の係数 =
  「曲がるための減速」)/ **B = ストップキー**(「止まるための減速」)。ドリフトは Ctrl のみで発動し
  B では発動しない — 追認 or 統合の指示があれば 1 行で変更可能。
- **ロースター写像は CC が docs で解決**: GM_EVO_01/02/03 = ASSAULT の進化段階(docs/00 §5b)、GM_EVO_R01-03 の系統は docs 優先で確定。SPINNER モデルシート(クラス: ASSAULT・直径 1.35m・420kg・1200rpm)を ASSAULT 基準とする
- 進化倍率(agar.io: 大きいほど強く鈍い): v_max ×(1.00/1.06/1.12)、mass ×(1.00/1.25/1.55)、ω0 ×(1.00/0.92/0.85)、HP ×(1.0/1.3/1.7)、SweepR × evo(既存)

---

## 8. カメラ(TPS・マリオカート型)— Ric 所見「レースゲーム視点」の実装

| 項目 | 値 |
|---|---|
| SpringArm 長 | 6.5 m × (1 + 0.25·(evo−1)) |
| ソケット高 | 2.4 m |
| ピッチ | −14° |
| 追従ラグ | 位置 0.12s / 回転 0.20s |
| 追従対象 | **heading(車両相対)**。ドリフト中は速度方向へ 40% ブレンド |
| FOV | 85 → 100(|v|/v_max 線形)、Dash +8、Burst ロール ±2° |
| マウス | 自由視点オフセット ±60°、入力停止 0.8s 後に 240°/s で自動復帰。RMB 保持 = 後方視点(MK の振り返り) |
| 後退時 | カメラ反転しない。ピッチ +4° |
| VULNERABLE | 既存ビネット + SpringArm −15%(圧迫感=不快設計) |
| 壁プローブ | 半径 0.3 m |

**操作系(車両相対)**: W スロットル / S ブレーキ・後退 / A・D ステア / Shift spinup / Ctrl ブレーキ(+チャージ結合)/ Space Dash / **LMB or E: Spin Burst** / Q spin-flip / RMB 後方視点。ゲームパッド: LS ステア・RT スロットル・LT ブレーキ・A Dash・X Burst・B Flip・LB spinup・RS 視点。

---

## 8a. カメラ v2（🔴 v9 / docs/21 §6b-1 の動画準拠 — 全て CFG）

| 項目 | v8.1 | **v9** | 根拠 |
|---|---|---|---|
| アーム長 | 7.0 m | **5.2 m**（CAM_V9ArmLenM） | 機体×1.5 と合わせ画面幅 1/4〜1/3 の占有（動画） |
| 高さ | 2.1 m | **1.6 m** | 低い視点 = 臨場感 |
| ピッチ | −11° | **−8°** | 地平線を見せる |
| ドリフト | 速度方向ブレンド | + **視線追従を ×0.65 に遅延** + **バンク ±4°**（横 G の可視化） | 動画のドリフト挙動 |
| 微振動 | なし | 速度²+加速度連動（振幅 1.6/2.5cm・11Hz・決定論）**既定控えめ・0 で無効** | 酔い対策込み |
| 寄り | なし | ブースト ×0.86 / ロック対象 25m 内 ×0.92（ズーム 3.5/s 平滑） | 接敵の圧 |

## 8c. 視点切り替えブースト（🔴 v9 タスク6 — 解釈2案を併装・**Ric 実走で選定**）

| 案 | キー操作 | 内容 | CFG |
|----|---------|------|-----|
| **X** | RMB（後方視点）中に Shift 点火 | **瞬間加速 +3.0 m/s**（エアライドのチャージ解放の変奏 = 「後ろを確認してから撃ち出す」） | HND_bViewBoostX（既定 ON） |
| **Y** | **V キー** = 視点即時リセット | カメラを機首へ瞬時スナップ → **ドリフト + V + ブースト**のコンボが決まる操作系 | HND_bViewResetY（既定 ON） |

⚠ 解釈が Ric の意図と違う場合は [F]揺らぎ で確認する（両案とも独立 ON/OFF・共存可能）。

## 8b. R = ロックオン（🔴 v8.1 設計変更5 — 二段実装・**Ric 実走比較で最終裁定**）

| 段 | 内容 | 既定 |
|----|------|------|
| **第1段 ソフトロック** | R で対象マーク（PE 優先・前方 ±75°・70m）。ネームプレート `▶名前◀` 強調 + 画面外なら端に `LOCK ▶` インジケータ + **カメラが対象方向へ緩くバイアス（上限 ±22°）**。機首は自動旋回しない。R 再押下 or 距離 90m / 対象死亡で解除 | **ON（既定動作）** |
| **第2段 ハードロック** | カメラ完全追尾 + **機首も自動追尾**（Δyaw 40° でフルステア注入） | **OFF**（`xgear.HardLock 1`） |

**設計ディレクター見解（論点の記録）**: ハードロックは「位置取りの読み合い」
（側背面 AF 1.3/1.6・回転方向の相性・Burst 反動の位置ずらし）**を自動化してしまい、
蟲毒原則1（狡猾さが力に勝つ）と緊張関係にある**。側背面を「取る」操作技術が
ロック一発で無効化されるなら、docs/02 §2.1 の角度因子は読み合いの報酬でなくなる。
一方、ソフトロックは「見失わない」だけを担保し、操作はプレイヤーに残す。
**Ric が実走で両方を試し（F2 → `xgear.HardLock 1`）最終裁定する。**

## 9. HUD 追加
速度計(m/s)、RPM リング(overdrive 領域を別色)、Energy、HP(既存)、ドリフト/研ぎインジケータ、Burst CD リング。既存 build tag / NaNResets / frame は維持。

---

## 10. 検証計画(UE 手数最小)
- ベンチマップ **XGear_Handling**: F-0 平面 + 直線壁コース(200m)+ 90° コーナー + 円柱群 + 20m 半径サークル
- **自走テスト**(人間不要): スクリプト入力をボットに与え `[HND]` ログ/CSV 出力 → CC が本書の値と突合
  1. 0→v_max 到達時間(期待: v_max/a_acc)
  2. v_max 旋回半径(期待: v/ω)
  3. 壁反発 e_n 実測(入射/反射法線速度比)
  4. 壁研ぎ Δv(同方向 vs 逆方向)
  5. Burst RPMn ピークと減衰 τ
  6. Dash Δv と CD
  7. NaNResets = 0(積分経路)
- Ric の役割は**手触りのみ**(数値検証は CC 完結)

---

## 11. 定数一覧(CFG キー・提案名)
```
HND_Gamma=0.80  HND_ACoast=2.0  HND_ABrake=6.0  HND_RevRatio=0.35
HND_KRelax=0.25  HND_BrakeChargeMul=1.5  HND_bBrakeChargeCoupling=false  ← v7.1(§2.2 改訂)
HND_ChargeSpeedCap=1.15(体感調整枠)  HND_ChargeDrainMul=1.0(持続時間の体感調整枠)  ← v7.1 新設
HND_KV=0.50  HND_KGrip=8.0  HND_DriftGripMul=0.35  HND_DriftScrub=3.0
HND_DriftBoost=1.5  HND_DriftBoostHold=0.8  HND_bDriftBoost=true  HND_GyroBias=0.15
HND_DashDv=6.0  HND_DashDur=0.30  HND_DashCap=1.35  HND_DashCD=2.0  HND_DashRpm=0.05
HND_BurstRpm=0.30  HND_BurstCap=1.30  HND_BurstTau=0.25  HND_BurstSweep=1.20
HND_BurstCD=1.5  HND_BurstYaw=12  HND_BurstYawDur=0.15  HND_BurstSpeedLoss=0.08
HND_BurstAFMin=1.3  HND_FlipRpmMul=0.60  HND_FlipRpmDur=0.4
HND_WallMuT=0.85  HND_WallMinBounce=1.0  HND_WallKwr=0.20  HND_bWallChip=false
HND_bWallGrind=true  HND_GrindAngle=25  HND_GrindAccel=1.5  HND_GrindCap=1.10
HND_GrindRpmDrain=0.03  HND_GrindBrake=2.5  HND_GrindBrakeRpm=0.06
HND_HitStop=0.06  HND_YawLoser=14  HND_YawWinner=4  HND_YawChip=8
HND_SpeedLossWin=0.05  HND_SpeedLossLose=0.15
CAM_ArmLen=6.5  CAM_ArmEvo=0.25  CAM_Height=2.4  CAM_Pitch=-14  CAM_LagPos=0.12  CAM_LagRot=0.20
CAM_FovMin=85  CAM_FovMax=100  CAM_FovDash=8  CAM_LookMax=60  CAM_RecenterDelay=0.8
CAM_RecenterRate=240  CAM_VulnArmMul=0.85  CAM_ProbeR=0.3
CLASS_* (v_max / a_acc / omega0 / k_charge / e_n / mass / edge) × 5 クラス
EVO_* (vmax / mass / omega / hp) × 3 段
```

---

## 12. 実装との差分（v7.0 / 2026-08-15 実装完了時点 — CC 記入）

実装 = `tools/ue/cpp_src/XGear/`（`XGearPawn.cpp` PollInputV2/UpdateSpinAndEnergy/UpdateCameraV2、
`XGearMovementComponent.cpp` TickHandlingV2）。フラグ `bHandlingV2`（cvar `xgear.HandlingV2`、
既定 -1 = XGear_F1 / XGear_Handling でのみ自動 ON。VSlice/V0 は OFF のまま＝既存挙動不変）。

### 12a. docs 優先原則による確定（§0.3 の上書き指定はすべて docs/18 どおり実装）
| 項目 | docs/18 案 | 実装 | 理由 |
|---|---|---|---|
| Spinup コスト | 6/s | **12/s（既存）** | docs/02 §9 が正（§0.3 対象外・[F]揺らぎ 報告済み） |
| Dash コスト | 25 | **20（既存）** | 同上 |
| Energy 回復 | idle 8 / cruise 4 | **8/s + 遅延 1.0s（既存）** | 同上 |

### 12b. 実装上の解釈（式の意図は不変・表現を確定させたもの）
- **§3.2 グリップ = 縦横分解**: 「速度方向が機首へ寄る」を、横成分の独立減衰（k_grip/s）+
  縦成分の目標追従で実装。速度全体を機首へ射影する素朴実装は slip 角ぶん毎フレーム指数減速する
  （実装初回に作り込み → 机上トレースで検出・修正済み）。ドリフト中は横残存 ×0.35 + スクラブ 3.0 m/s²。
- **Burst 効果窓** = τ×2.4 ≈ 0.6s（SweepR ×1.2 / AF 下限 1.3 の適用窓）。RPMn の過回転減衰は τ=0.25 の指数。
- **過回転の保護**: チャージは >1.0 を下げない（min(RPMn+K·dt, max(1.0, RPMn))）。
  legacy 経路（AI 徘徊機体）にも同じ τ=0.25 減衰を追加（drift_rate 任せだと 1.3→1.0 に 30 秒残る欠陥）。
- **ヒットストップ** = global time dilation 0.05 を実時間スタンプで 0.06s 後に復元
  （`GXGearHitStopUntilReal`。dilation 中は game dt が縮むため実時間で測るのが要点）。
- **反動回頭**は即時加算（14/4/8°）。Burst 反動 Δψ=12° のみ 0.15s かけて回す（BurstYawT）。
- **AutoPilot（A-3 無人ベンチ）**: 32s ループ（直進→旋回→Dash→チャージ→Burst→逆旋回→ドリフト→直進）。
  `xgear.AutoPilot 1` で人力入力を置換。[BENCH] 行は §10 の各計測に対応
  （accel_time / turn radius / dash_v0→v1 / burst_peak→settle / bounce_in→out / grind）。
  判定は `tools/xgear_bench_check.py`（8 チェック・出来すぎ値 0 件は不合格扱い）。

### 12c. 未実装（今回スコープ外 — 次回以降）
- ゲームパッド入力（§8 は KBM のみ実装。Enhanced Input 移行は P2 後半）
- 坂・slope_accel との結合（F-1 地形は §10 ベンチに含めず。docs/15 L-8 の但し書き継続）
- クラス選択 UI（HndClassIdx は cvar/エディタ指定のみ。ロースター写像は docs/20 §7-4 暫定裁定のまま）

### 12g. v9.2 操作性ロールバック二段（2026-08-16 / Ric 所見「機微感が増して操作性悪化」）
**切り分け設計**: 悪化の犯人が「カメラ演出」か「ハンドリング数値」かを 1 変数ずつ倒して確定する。
| 段 | CVar | 既定 | 内容 |
|----|------|------|------|
| 第1段 | `xgear.CamV2` | **0（OFF）** | v9 カメラ演出（ドリフト遅延/バンク・微振動・動的寄り）を殺し、**静的カメラ**へ。ただしアングル自体は v9.2 没入値（低く近く = 動画準拠・下記）— 「低く固定的に、余計な動きはしない」 |
| 第2段 | `xgear.HandlingPreset` | **1（v9.1）** | 0 = v8.1 相当（GBase 0 / a_acc ×1 / ω0 ×1 / 低速ボーナス無効）。機微性数値を丸ごと戻せる |
出荷既定 = **カメラ静的 + ハンドリング v9.1** → Ric の一言（「直った / まだ」）で犯人確定 → 既定を最終化。
**没入アングル（v9.2 / 動画1 再解析の数値化し直し）**: アーム **4.6m** / 高さ **1.35m** / ピッチ **−7°**
（旧 v9 = 5.2/1.6/−8 でもまだ「高く遠い俯瞰」と判定 — 機体×1.5 と合わせ画面下 1/3 占有へ）。
アングル確定 → 機体スケール再調整の順（Ric 指示どおり）。

### 12e. v8.1 差分（2026-08-16 / Ric 検収 100 点回の所見反映 — CC 記入）
- **§2.2 = トグルブースト**（bBoostToggle・Energy 枯渇で自然解除・BoostRampSec 1.2 で低速から急加速）。
- **§7 = v_max 一律 +25%**（クラス比維持）。§10 ベンチ期待値は実測 v_max から導出のため自動追従 —
  実測: 8/8 PASS を v8.1 で再確認（accel 期待 ≈ v_tgt/a_acc が新 v_max で再計算される）。
- **見た目回転の速度連動**（VIS_SpinIdleMul 0.30 + VIS_SpinSpeedMul 0.70。内部 RPMn 不変）。
- **B = 純ブレーキ / Ctrl = テクニカル**（ドリフトは Ctrl のみ）。
- **§8b = R ロックオン二段**（ソフト既定 / xgear.HardLock）。
- 不具合17 修正: Mob の向きレート制限 220°/s + 接触維持距離停止（詳細 = PROGRESS v8.1）。

### 12d. v7.1 差分（2026-08-16 / Ric 実走 第1回の所見反映 — CC 記入）
- **§2.2 を「Shift = 持続ブースト」へ改訂**（本文参照）。実装 = `UpdateSpinAndEnergy`（bHndCharging）+
  `TickHandlingV2`（前進目標・上限 ×HND_ChargeSpeedCap 1.15）。`bBrakeChargeCoupling` 既定 false。
  Energy レートは docs/02 §9 の 12/s を維持（持続 ≈8.3s。短すぎる場合は `HND_ChargeDrainMul` で調整 → [F] 報告）。
- HUD: ブースト中は Energy 行に `>> BOOST` 表示。操作説明行を v2 の実キーへ更新（F2 = コンソール）。
- 明度ノブ（不具合14）: `xgear.ExposureEV` / `xgear.Gamma`（カメラ PP を上書き・-ExecCmds / F2 から）。

## §8d カメラ確定（v10/v10.1 検収 / 2026-08-17）— 🏆 アングル 100 点満点・保護

**Ric 検収**:「アングル 100点満点。アイドリング時に機体がカメラ手前に寄ることで前方の視認性を
確保できている。フィールド確認（Guardian の位置把握）に役立つ」

- **確定値（CAM_V10）**: アーム 3.2m / 高さ 0.5m / ピッチ −1° / **ScreenLift +8.5°**
  （= スクリーン下 15% オフセットの等価実装。標準カメラにレンズシフトが無いため
  カメラ相対ピッチで代替）。静的カメラ（xgear.CamV2 0）既定のまま。
- 🔴 **保護仕様「アイドル時の機体寄り」**: 動的 FOV（85↔100・速度連動）により、停止時は
  FOV 85 = 機体が手前に寄って大きく・前方が締まり、加速すると FOV 100 = 機体が遠のき視界が
  開く。**この停止時の寄りは偶発ではなく検収で価値が確認された仕様** — 以後のカメラ調整で
  FOV 連動・ScreenLift・アームを変更する際は、この挙動を失わないことを検収条件に含める。
