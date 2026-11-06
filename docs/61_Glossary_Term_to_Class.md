# docs/61 — 用語表: Ric の語 ↔ クラス名 ↔ 実体

- 制定: **v62-18**（Ric 指示）
- 正典の根拠: **docs/56 §1j**「Ric の語とクラス名が一致する保証はない —
  実装前に実体を名指しして照合する」
- 由来: v62-17 で、Ric の「**オーブ**光量が足りない」に対し `AXGearOrb`（= 残骸粒）を直し、
  実際に指摘されていた **宝珠 = `AXGearKingOrb`** を **1 版まるごと触らなかった**。
  （宝珠にはライトが 1 つも無かった = 直すべき物は別に在った）

---

## 0. 使い方

**着手前に、Ric の語を 1 行でクラス名へ写して報告する。**
例:「宝珠 = `AXGearKingOrb` を触ります」。違っていれば Ric がそこで止められる。
表に無い語が出てきたら、**実装より先にこの表へ足す**。

---

## 1. 🔴 特に紛れやすい 3 語（本表の制定理由）

| Ric の語 | クラス | 実体 | 見分け方 |
|---|---|---|---|
| **宝珠** | **`AXGearKingOrb`** | 王の本体の周りを**周回する球**。3 発で割れて落下 → ネット捕獲で高得点 | **王の刻（5:00〜）にしか出ない** |
| **粒 / 残骸粒** | **`AXGearOrb`** | 撃破・捕獲で散る**小さな破片**（0.18m 級）。吸着で回収し進化に使う | 試合中ずっと出る。**小さい** |
| **オーブ（光る球）** | *クラス実体なし*（`XGearPawn` の保有値） | **強化オーブ = 進化の通貨**。HUD に `ORB n/3 → EVO n` と出る | **画面に転がっている物体ではない**（カウンタ） |

🔴 `AXGearOrb` という名前は「オーブ」に読めるが、**Ric の言うオーブではない**。
docs の語では **オーブ = 強化オーブ（進化の通貨）**、`AXGearOrb` = **粒**である。

---

## 2. 全体表

| Ric の語 | クラス / 実体 | 備考 |
|---|---|---|
| 機体 / X-GEAR | `AXGearPawn` | プレイヤーと bot は同じクラス |
| PE（獲物） | `AXGearMob` | 級 S/M/L/XL は差し渡しで決まる（`ClassIdx()`） |
| 活性 PE | `AXGearMob`（`bActivePE` / `ActiveSkel`） | リグ付き。上部の的を撃つと沈静 |
| ガーディアン / 番人 | `AXGearWarden` | 執行者。`AXGearMob` とは**別クラス** |
| 王 | `AXGearKing` | 本体 |
| 王の蓋 | `AXGearKingLid` | 天空の扉・眼・光条 |
| **宝珠** | **`AXGearKingOrb`** | §1 参照 |
| ルナ・マータ | `AXGearLunaMater` | 王の視線に捕まると出る追跡者 |
| 触手 | `AXGearTendril` | 王の管轄拡大の身体 |
| **粒 / 残骸粒** | **`AXGearOrb`** | §1 参照 |
| **オーブ（強化）** | *クラスなし*（Pawn の保有値） | §1 参照 |
| turfball / 縄張り球 / 護衛球 / シールドポッド | `AXGearTurfBall` | **1 クラスで複数の相**（縄張り / 護衛 / ポッド）。どの相かを必ず特定する |
| 捕獲ドローン / バルーン | `AXGearCaptureDrone` | PE を吊って浮上させる。**PE とは別アクタ**（隠しても消えない） |
| アイテム（加速・ネット・マッシュ・セムテックス） | `AXGearItemPickup` | 種別は enum。**census は種別ごとに分ける**（docs/56 §1f） |
| マッシュの弾 | `AXGearMashProj` | 巨大壁 |
| フレア | `AXGearFlare` | 偽の光 |
| 機雷 | `AXGearMine` | v46.1 で全撤去（残骸コードのみ） |
| 寄生 | `AXGearParasite` | v47 §1 で退役 |
| 破砕・火花 | `AXGearShardBurst`（`XGearVfx.h`） | 得点=収束上昇 / 撃墜=発散（v62-16 ■4） |
| シェル / タイトル | `AXGearShell` | `xgear.Shell 0` で飛ばせる |
| HUD | `AXGearHUD` | 試合中の描画。シェル中は描かない |
| **キルストリーク** | *クラスなし*（`XGearPawn::TryFireTier` + 各段の実体） | 🔴 **v77 以降は「ツリー」**（docs/63）。**装備枠（docs/62 §1）は廃止** |
| **段（だん）** | `KsTierSel` / `KsTierKind[]`（`V77::TierN = 6`） | 6 段 = ブレード / マッシュ / セントリー / 4WayGun / 狐 / 不死鳥 |
| **pt（ポイント）** | `KsPtCur`（現在）/ 累計は別 | 🔴 **現在 pt** = 段の発射に使う。**累計 pt** = 自機強化（速度・バースト）。**別物** |
| **死体オーブ** | `AXGearOrb`（= 粒と同クラス） | 🔴 **「オーブ」は 3 つある**: 死体オーブ（pt 源）/ 強化オーブ（進化）/ 宝珠（王）。§1 参照 |
| **ストア** | `AXGearHUD::DrawStore` | **B** で全画面。時間は止まらない。段のセットはここだけ（v90） |
| **セントリー / セントリーガン** | `SENTRY_01`（StaticMesh・骨なし） | 自機に装着。**エイム方向のみ**へ連射（自動追尾なし） |
| **4WayGun** | *段の 1 つ*（`XGearPawn` 内） | 機体基準の水平 4 方向・6s・麻痺のみ（HP 不削） |
| **狐 / フォックスハウンド** | `AXGearFoxhound` | 追突（flip）→ PE 自動捕獲 → 巡回。**狐は執行しない** |
| **不死鳥 / 監視鴉** | `AXGearPhoenix` | 上空 25m を旋回し敵 1 体を照らす。**索敵のみ**（ダメージなし） |
| **中ボス / 冠持ち** | **`AXGearCrownbearer`** | 2:00〜3:00。**倒さず剥ぎ取る** |
| **冠の欠片** | `AXGearKingOrb`（**宝珠と同クラス**） | 🔴 **冠持ちが連れている 3 つ**。王の宝珠と**同じクラスで別物**（§3 参照） |
| **ブレード** | *段の 1 つ*（旧 V キー = 廃止） | 🔴 **近接の刃**。「ショット」（射撃 = `[SHOT]`）とは**別物**（docs/38 §0） |
| **マッシュ** | `AXGearMashProj`（旧 G キー = 廃止） | 巨大壁。現在は段の 1 つ |

---

## 🔴 2b. 機体名は `Name` 列で書く（v99 / 実際に 2 版間違えた）

`data/gear_profiles.txt` は **`Id | Name | 速 | 網 | 射 | 説明 | 画像`**。
**docs にも報告にも書くのは `Name`（= Ric の語）**。`Id` は内部キーで、**別名**である。

| Id（内部キー） | **Name（Ric の語）** |
|---|---|
| SPRINTER | **SPRINTER** |
| SCOUT | **CHASER** |
| RANGER | **SHADE** |
| GUNNER | **GUNNER** |
| BALANCE | **VANGUARD** |
| WARDEN | **BASTION** |
| CARRIER | **HAULER** |

🔴 **実際の事故**: v72 で `Id` 列を読み、`Name` 側の 5 つ（CHASER / SHADE / VANGUARD /
BASTION / HAULER）を「**実在しない**」と断じて docs を書き換えた（v99 で再訂正）。
さらに「6 種」と数えたが**行は 7 つ**だった（`CARRIER` を落としていた）。
= **§1j（Ric の語 ↔ クラス名 ↔ 実体）のデータ列の版**。

⚠ `WARDEN` は紛らわしい: ここでは **BASTION の Id** だが、
**`AXGearWarden` は Guardian（番人）のクラス**である。**同じ綴りで別物**。

---

## 🔴 2b-2. 機体の「ファイル名」と「正典名」は別（v115 追記）

Ric が配置する glb のファイル名（`GEAR_08` / `GEAR_09`）は**そのまま残す**。
プレイヤーに見える名は `data/gear_profiles.txt` の **Name 列**で与える。

| glb / registry キー | 正典名（Name 列） | 性能（速-網-射） |
|---|---|---|
| `GEAR_08` | **SIEGE** | 1-4-4 |
| `GEAR_09` | **CORONA** | 3-1-5 |

🔴 **ログとコードはキー（GEAR_09）で語り、UI と会話は正典名（CORONA）で語る。**
混ぜると「CORONA の MIC が無い」と言われても grep できない（§1j の適用）。

---

## 🔴 2c. 「機体選択」は **2 つの別画面**を指す（v111 / 実際に片方だけ直して受理した）

| Ric の語 | 実体 | いつ出るか | クラス / 関数 |
|---|---|---|---|
| **機体選択画面** | **起動時のフルスクリーン**（ヒーロー画像 + 3 軸 + サムネ列） | シェルの **GEAR_SELECT** / リスポーン待機 | **`UXGearGearSelectWidget`**（+ `AXGearHUD::DrawGearSelect`） |
| **ストアの機体列** | **試合中のストア右列**（B で開く全画面の右 1/3） | 試合中・**B** | **`AXGearHUD::DrawStore`** の GEAR 列 |

🔴 **描画経路が完全に別**である。片方を直しても、もう片方は古いまま残る。

**実際の事故（v108 → v111）**:
v108 で「機体選択に 8 機目が出ない」を直したが、直したのは**ストアの機体列**だけだった。
**起動時の機体選択画面は別経路**で `Min(7, ...)` が残っており、
Ric の実走で「**機体選択画面に SIEGE が出ていない**」と差し戻された。
v111 で機械列挙したところ、**残っていた決め打ちは 5 箇所**あった。

🔴 **語を使うときは、どちらの画面かを先に言う。**
「機体選択」とだけ書かれていたら、**着手前に 2 つのどちらかを確認する**（§1j の適用）。

---

## 3. 🔴 同じクラスで別物になるもの（特に注意）

- **`AXGearTurfBall`** = 縄張り球 / 護衛球（`bStealGuard`）/ シールドポッド（`SeekDrone`）。
  「turfball が出ない」と言われたら、**どの相の話か**を先に確定する。
- **`AXGearMob`** = 通常 PE / 活性 PE / 金 PE / 取り込み（thrall）/ KING_DROP。
  census は**種別を分けて数える**（合算は docs/56 類型C）。
- 🔴 **`AXGearKingOrb`** = **王の宝珠**（王の周りを周回）/ **冠の欠片**（中ボスが連れる 3 つ）。
  同じクラスだが**出る時刻も倒し方も別**。「宝珠が出ない」と言われたら**どちらの話か**を先に確定する。
- 🔴 **`AXGearOrb`** = **残骸粒**（吸着で回収）/ **死体オーブ**（執行で落ち pt になる）。
  経済上の意味が違うので、census は**用途で分けて**数える。
- **`AXGearItemPickup`** = 4 種別。**種別ごとの実在数**で見る（docs/49 §2 の両側化）。

---

## 4. 🔴 CORE CONQUEST（C-2〜）— PRISMFALL と同じ語でも**別のクラス**

CORE CONQUEST は PRISMFALL の規則が書かれたクラスを 1 つも実体化しない（Ric 裁定 2026-11-06・docs/78 §3.0）。
同じ「機体」「コア」でも指す物が違う。着手の前に、どちらのモードの話かを先に確かめる。

| Ric の語 | CORE CONQUEST のクラス / 実体 | PRISMFALL で同じ語が指す物 | 見分け方 |
|---|---|---|---|
| 機体（船）| **`AXGearCCPawn`**（当たり = 船体の箱 `Hull`・回らない）| `AXGearPawn`（回転体・当たり = スイープ円）| 起動行 `[CC] … pawn=XGearCCPawn` |
| 乗り味 / 舵 | **`UXGearCCMovement`**（止まると曲がれない）| `UXGearMovementComponent::TickHandlingV2`（RPM の項とジャイロを持つ）| `xgear.CC*` の cvar は CC だけに効く |
| GameMode / 真実源 | **`AXGearCCGameMode`**（基底 `AXGearGameMode` から派生）| `AXGearF1GameMode` | `[CLASS-CENSUS] gm=` |
| コア | **配置ファイルの `site | core`** と、当たり `cover_disc | core_cradle`（半径 5m の炉座）。状態 = `AXGearCCGameMode::CoreState`（C-3）| `SEN_CORE_KEEPER`・`M_XG_GearCore*`・TurfBall の `Core` 部品・`CORE_EXPOSED`（REPORT_C1 §1.4）| CC の「コア」は盤面の中央の 1 つだけ |
| 制圧エリア | 半径 `zone_r`（20m）の円。床の板 `CC_ZONE_FLOOR`・縁の線 `CC_ZONE_*`・コアの灯（届く半径 = 制圧エリア）| （無い）| 配置ファイルの `param | zone_r` |
| 拠点 A / B | `site | base`（出撃面 + 門 3 つ）と `spawn` の行 | F-2 のスポーンのリング（`PickSpawnPoint`）| チーム A = 西 = 自分 = 青 |
| サブ拠点 / 中継 / 資源点 | `site | sub` / `relay` / `res`（C-2 は場所と標だけ。効果は C-5）| （無い）| — |
| 遮蔽 | `cover_rect` / `cover_ring` → レベルの `CC_COVER_*`（タグ `XG_COVER`）| F-2 の構造物 | 寸法 = 当たり = 発注する資産の縦横比 |
| 標 | `mark` → レベルの `CC_MARK_*`（資産が届くまでは柱）| F-2 のランドマーク | — |
| チーム色 | `AXGearCCGameMode::TeamColor()`（相対色: 自分のチーム = 青の候補 / 相手 = 赤）| 家族色（`AXGearPawn::GetTintColor` = profile の添字）| `xgear.CCBlue` |
| 役割（ロール）| `XGearCC::Roles[]`（ASSAULT / DEFENDER / SUPPORT / OPERATOR）。機体の資産 = `CC_<ROLE>_01` | 機体の profile（9 家族）| `xgear.CCRole` |
| RELIC | コアの芯に置いた `RELIC_01` のメッシュ 1 体（`CC_CORE_RELIC`・飾り）| `AXGearRelic`（拾う物・段 3 の効能）| CC では拾えない・効能なし |
| 確認部屋 | シェルの `Practice` 状態 + `AXGearCCHUD` のキー案内 | `AXGearF1GameMode::SetupPracticeRoom` と帯 | ステージ選択の 5 番 |
| 盤面 A | レベル `XGear_CC_BasinA` = `data/cc_basin_a.txt` から生成 | F-2 = `XGear_F2` | `[CC] map=` |
