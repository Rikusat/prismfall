# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

- **版: v5（2026-11-15・docs/78 §5c.4 = 増築を仮の形で建てた C-2P 段 1 → §2-E を判定後の形へ: 別案 MW・葉 178.2 m・閂 E13 を足した・仮の形 28 個は確認部屋で名指しできる）**。前 = v4（2026-11-15・docs/80 §13.14 = 置かれた 6 体〔台地 3・遮蔽の壁 3〕を受け入れて組み込んだ + 増築 docs/83 の発注の案 §2-E）/ v3（2026-11-13・頼む順を上から・遠景の山は発注しない・近い台地は資産）/ v2.1（2026-11-12・物差しの確定）/ v2（2026-11-11・L-B 段 0）/ v1.1（C-2N-G）/ v1（C-2N-F）= git の履歴。🔴 更新は追記でなく**差し替え**。発注の**単一真実源**。
- v2 で変えた物: ① 置かれた 11 体（v1 の #1〜#7・#13〜#16）を棚へ移し、測った数と使い方を書いた（§1）② 発注の作法を測った結果で改めた（§0）③ 取り下げ 9・出し直し 9・新規 24（§2）。v2.1 = 物差しで測り直した §1b・触れる部品 #30〜#36 に「合う見込み」・#30〜#32 の文の比（長さ = 高さの 3 倍・厚み = 高さの 1.2 倍）・#33・#34 を優先 B へ。根拠 = `docs/82_LB_Design.md` §1・§3.5・§6。
- 🔴 寸法の照らし（比率の名指し）は `tools/cc_kit_intake.py` が**まだ `tools/c2n/order_c2nc.md` §3 を読む**（切り替えは資産を組み込む版 = L-B 段 2・台帳 C-195）。
- 作法 = 憲法 docs/80 §7.5（Prism 3.1 / Image to 3D か Text to 3D / Texture・Mesh = Ultra / Material = PBR・Remove shadows / Smart Low-Poly ON / GLB）。🔴 PRISMFALL 法（球体・円盤禁止・光の幾何形・金の制約）は掛けない（docs/78 §3.0・§5b）。
- 置き場 = `assets/ai_models/core_conquest/<群>/<ファイル名>.glb`（鍵 = ファイル名の大文字・原本は無加工・受け入れは `tools/cc_kit_intake.py`）。
- 🔴 **当たりの原則と物差し（docs/78 §5b・Ric 2026-11-12）**: 機体が触れる物は「見えない当たり」を作らない。合否 = **機体の高さの帯（床 +0.15〜+1.01m）で、見えの面と当たりの面のずれが ±10cm の内**（触れる面ごとに p5 ≥ −10・p95 ≤ +10・平均 ≤ 5cm・長さの倍率 0.80〜1.25・厚みの倍率 ≤ 1.35）。道具 = `tools/c2n/kit/cc_face_fit.py`。
  触れる面 = 遮蔽は長い 2 面 + 端 / 胸壁・腰壁は道の側の 1 面だけ（設計の走れる面の格子から決めた）。

## 0a. 🔴 頼む順（v3・**上から順に生成する**）

L-B 段 2 で今ある資産を組んだ後（REPORT_LB_2）の批評（記憶の無い批評役 8 体・影響 4〜5 の発見）と、Ric の方針（2026-11-13）から並べた。
組んだ物 = 腰壁（WAISTWALL_01・02 / PARAPET_01・02 / COVER_BOX_10A を混ぜる）・胸壁（PARAPET_01）・遮蔽（COVER_BOX_10B）・ハローの橋脚（PIER_02 + 03）・結晶の母岩と広場の裾（CC_RIMROCK）。

| 順 | 番号 | ファイル | 何に効くか（批評の基準）| 個数 |
|---:|---|---|---|---:|
| ✅ 受領 | #44 | CC_MESA_01 | 🔴 **近い台地**（盤面の中心から 1,500m の内 = 20 か所・手作りの多面体が近くで見える・R = 全部の批評役が影響 4〜5）| 4 種を回す（§4b）|
| ✅ 受領 | #57 | CC_MESA_03 | 同（幅の広い卓状）| 組み込み済み（§1c・§4b）|
| ✅ 受領 | #58 | CC_MESA_04 | 同（2 段の台地）| 組み込み済み |
| **1** | #45 | CC_MESA_02 | 🔴 **次に頼む物**。背の高い岩塔 = 台地の脇に添える + 背の高い台地（M0・M2 = 高さ ÷ 幅 0.70）に当てられる資産が今は MESA_01 だけ = 隣どうしで同じ資産が 4 か所残っている（§4b）| |
| 2 | #46・#47 | CC_SPIRE_ROCK_01 / 02 | 同（尖った岩 = 台地の裾と霧の中）| |
| 3 | #9〜#12 | CC_CAUSEWAY_PIER_M01 / M02 / N01 / N02 | 道の橋脚 159 本（P =「等間隔に並ぶ無地に近い直方体」・今は石積みの目地の材だけ）| |
| ✅ 受領 | #30〜#32 | CC_WALL_FLUSH_01〜03 | 遮蔽 18 基が 1 種（10B）だけ = 反復（N）| 01・03 を組み込み済み（10B と混ぜる）/ 02 は遮蔽の物差しの外 = 棚に置くだけ（§1c）|
| 4 | #55 | CC_CRYSTAL_BED_01 / 02 | 霧の中の結晶の群れの下の無地の箱（P・G）| |
| 5 | #54・#56 | CC_BASE_PLINTH_01・CC_CORE_DAIS_01 | 拠点とコアの台が無地の円盤（P）| |
| 6 | #27・#28 | CC_ISLAND_ROOT_01 / 02 | 盤面の下側に岩の造りが無い（G）。🔴 霧の上面が −8.1m に上がった = 見えるのは床から 8m 下まで |
| 7 | #48〜#52 | 灯の柱・瓦礫・段 | 道と広場の面の上に物が無い（D）・発光が周りを照らさない（E）| |
| 8 | #35 | CC_WALL_POST_01 | 腰壁の折れ目 28 か所（今は WAISTWALL_02 を長さ 0.80 に詰めている）| |
| 9 | #40〜#43・#25・#26 ほか優先 B | ハローの橋脚の組・崖・アーチ・変種 | 今ある資産で組めている（PIER_02 + 03・CLIFF_01〜03）= 後 |

🔴 **増築（サブ拠点の中州 2・可動橋 2 = docs/83）の部品は §2-E**。Ric の判定（docs/83 の D1〜D12）の前には生成しない（置き方と橋の形で個数と部品が変わる）。

🔴 **資産の予算の線（Ric 2026-11-15 = REPORT_LC_0 §7 を採用）**: 盤面 1 つの資産の合計で GPU 1.0ms まで・1 種を足すたびに統制ランで前後を測り +0.14ms を超えたら名指し・1 個 ≤ 30,000 枚・Nanite・影を落とす灯は増やさない。今 = 1,841 個で 0.28〜0.37ms（REPORT_LC_1 §2）。

🔴 **遠景の山は発注しない**（Ric 2026-11-13・docs/78 §5b の例外）: 中心から 1,500m より遠い山塊（R1 = 1,600〜2,200m・R2 = 2,800〜3,600m・R3 = 5,000〜6,500m）は手続き生成のまま
（遠いので違和感が無く、形のばらつきが効いている。資産にすると使い回し感が出る）。境の決め方 = §4b。

## 0. この版で分かったこと（発注の作法を変える理由 = 測った数）

| # | 分かったこと | 数（docs/82 §1）| v2 の作法 |
|---|---|---|---|
| 1 | **比は文で制御できない** | 同じ文 10 : 2 : 1.8 で 3.9 : 1 : 1.0（10A）と 3.0 : 0.9 : 1（10B）。6 : 2 : 1.8 で 5.1 : 1.1 : 1（06A）と 2.6 : 0.8 : 1（06B）| 寸法は「このくらい」で頼み、**CC が測って合う置き場へ割り当てる**（棚の作法）。同じ用途を 3 種 |
| 2 | **細長い物・薄い物は出ない** | 1 : 1 : 8 → 1 : 1 : 2.1〜3.4（橋脚）/ 厚み 1 : 10 → 1 : 3（腰壁）| いちばん長い辺 ÷ いちばん短い辺 ≤ 4 の**モジュール**で頼み、CC が並べる・積む |
| 3 | **「箱に一致」は出ない** | 見えない当たり 13.5〜36.4%（8 体とも）。笠石と基部が胴から張り出す・角が欠ける | 触れる部品は「笠石も基部も胴と同じ面・張り出し無し」と頼む。それでも測ってから使う |
| 4 | **発光の線・金属の帯は出ない** | 11 体とも石 1 種・発光のテクスチャ無し | 頼まない。発光は UE の側で足す |
| 5 | **角が丸い・面がでこぼこ** | 敵対役: 「角が溶けた粘土」| 「鋭い角・平らな面」を全部の文に入れる |
| 6 | **平たい物は出ない** | 床板 1 : 1 : 0.03・台 26 : 26 : 1 は比の限界の外 | 床の材（UE）で描く = 発注しない |
| 7 | tris は目安の 1.2〜2.0 倍で来る | 3,006〜7,758（目安 2,000〜6,000）| 目安を実際の値へ（受け取って記録するだけ）|
| 8 | 石の大きさが部品ごとに違う | 敵対役: 小さな煉瓦（10B）/ 大きな割石（10A）/ 巨石 3 段（PARAPET_02）| 「高さに何段」を文に書く |

- 色の言葉（全部共通）: 石 = "pale grey-violet stone (light lavender-grey, not dark)"。🔴 金属・発光は書かない（上の 4）。
- 角の言葉（全部共通）: "crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like"。

## 1. 棚にある資産（受け入れ済み・寸法の真実源 = 設計の箱）

### 1a. 前からある資産（v1.1 と同じ）

| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 置き場 | 備考 |
|---|---|---|---|---:|---:|---|---|
| 2 | CC_AQUEDUCT_PIER_01 | ハローの橋脚（当たり無し）| 3 × 3 × 24 | 30,000 | 16 | halo/ | 🔴 高さ 6.1 倍の引き伸ばし（C-188）= 段 2 で #40〜#43 の組へ替える |
| 3 | CC_GATE_PYLON_01 | 口の柱（当たり = 4 角柱）| 4 × 4 × 18 | ≤ 9,000 | 16 | halo/ | 引き伸ばし 1.24 |
| 8 | CC_COVER_LOW_10 | 低い遮蔽 10m | 10 × 2 × 1.8 | ≤ 3,000 | 12 | cover/ | 🔴 見えない当たり 26.3%（C-187）= 使っていない（既定は手続き）|
| 9 | CC_COVER_LOW_06 | 低い遮蔽 6m | 6 × 2 × 1.8 | ≤ 2,500 | 6 | cover/ | 同 |
| 15 | CC_RIM_GATE_01 | 外環の門 | 30 × 8 × 24 | ≤ 15,000 | 2 | rim/ | 引き伸ばし 1.55 |
| 16 | CC_GIANT_MACHINE_01 | 遠景の巨大構造（既定 OFF・dele と同時）| — | ≤ 6,000 | 2 | far/ | C-186 |
| 17 | CC_BEAM_01 | ハローの梁（標準）| 12.5 × 3.3 × 4.2 | 28,698 | 36 | beam/ | 一様の倍率 ×12.73 |
| 18 | CC_BEAM_02 | ハローの梁（傷んだ物）| 14.1 × 3.3 × 4.3 | 21,868 | 12 | beam/ | ×14.46 |
| — | CC_CLIFF_01 〜 03 | 縁の崖 | — | ≤ 16,000 | 68 | cliff/ | 02 は遠くだけ（C-182）|
| — | CC_RIMROCK_01 〜 08 | 縁の岩。🔴 L-B 段 1 から結晶の母岩にも使う（docs/82 §5.2）| — | ≤ 14,000 | 90 + | rock/ | 8 種で回す |
| — | CC_RUIN_01 〜 06 | 崖の頂の遺跡 | — | ≤ 10,000 | 8 | ruin/ | — |
| — | CC_RAIL_01 / 02 | 水道橋の床の縁の飾り | — | ≤ 4,000 | 112 | rail/ | 外環の柵には使わない |
| — | CC_DEBRIS_01 / 02 | 崖の頂の小物 | — | ≤ 5,000 | 12 | debris/ | — |
| — | ASSAULT_01 / DEFENDER_01（SUPPORT / OPERATOR = 未着）| 機体 | 最長辺 3.2 | 約 13,000 | 4 | gears/ | 変わらない |

### 1b. 🔴 受け取った 11 体（2026-11-11）と前の遮蔽 2 体 = 物差し（2026-11-12）で測った数（組み込みは L-B 段 2）

- 発注どおり（各軸で設計の箱へ合わせる）には 1 体も合わない（見えない当たりの体積 13.5〜36.4%・docs/82 §1.2）。下 = 物差しで測り直した数（`tools/look/lb0/face_fit_ruler.txt`）。
- 各欄 = 判定・面のずれ cm の p5 / p95（+ = 見えが内 = 見えない当たり / − = はみ出し・「穴」= 面の欠けが 5% 超）・個数 × 長さの倍率（・遮蔽は端のずれと厚みの倍率）。
- 🔴 訂正: v2 の §1b と docs/82 §1.4 は、腰壁の当たりの厚みを発注の 0.5m と置いていた。実の当たりの箱 = 厚み 1.0m 168 区画・2.0m 4 区画で、触れるのは道の側の 1 面だけ（胸壁 24 区画も同じ）。片面だけ触れる部品は厚みを問わない = 下の表が正しい。

| v1 の # | 名前 | 原本の 長 ÷ 高 / 厚 ÷ 高 | 腰壁（片面・172 区画・並べる）| 胸壁（片面・7.15m × 24）| 遮蔽 10m（両面 + 端・12 基）| 遮蔽 6m（両面 + 端・6 基）|
|---|---|---|---|---|---|---|
| #1 | CC_COVER_BOX_10A | 3.87 / 0.98 | ✅ -5.7 / +3.1 | ✅ -4.0 / +4.1・1 × 1.03 | ✗ -5.3 / +5.6・端 -3.1 / +4.5・2 × 0.73・厚み × 1.36（長さ ×0.73・厚み ×1.36） | ✗ -5.3 / +5.6・端 -3.8 / +5.5・1 × 0.89・厚み × 1.36（厚み ×1.36） |
| #2 | CC_COVER_BOX_10B | 3.02 / 0.92 | ✅ -3.0 / +4.0 | ✗ -4.4 / +6.0・1 × 1.31（長さ ×1.31） | ✅ -5.8 / +8.0・端 -3.4 / +3.0・2 × 0.93・厚み × 1.33 | ✅ -5.8 / +8.0・端 -4.2 / +3.6・1 × 1.12・厚み × 1.33 |
| #3 | CC_COVER_BOX_06A | 5.06 / 1.10 | ✅ -6.2 / +3.1 | ✗ -9.4 / +4.2・1 × 0.79（長さ ×0.79） | ✗ -11.0 / +4.8・端 -10.2 / +5.6・1 × 1.13・厚み × 1.17（ずれ） | ✗ -11.0 / +4.8・端 -6.1 / +3.4・1 × 0.68・厚み × 1.17（ずれ・長さ ×0.68） |
| #4 | CC_COVER_BOX_06B | 2.57 / 0.80 | ✗ -2.8 / 穴（ずれ） | ✗ -3.8 / 穴・2 × 0.77（ずれ・長さ ×0.77） | ✗ -5.9 / 穴・端 -4.5 / +9.1・2 × 1.10・厚み × 1.55（ずれ・厚み ×1.55） | ✗ -5.9 / 穴・端 -5.6 / +11.1・1 × 1.34・厚み × 1.55（ずれ・長さ ×1.34・厚み ×1.55） |
| #13 | CC_PARAPET_01 | 1.96 / 0.51 | ✅ -4.4 / +1.7 | ✅ -5.2 / +2.5・2 × 1.01 | ✗ -16.8 / +8.2・端 -3.9 / +297.0・3 × 0.96・厚み × 3.17（ずれ・厚み ×3.17） | ✗ -16.8 / +8.2・端 -3.5 / +269.5・2 × 0.87・厚み × 3.17（ずれ・厚み ×3.17） |
| #14 | CC_PARAPET_02 | 1.61 / 0.67 | ✅ -2.5 / +2.2 | ✅ -3.6 / +3.7・3 × 0.82 | ✗ -6.8 / +6.2・端 -2.4 / +3.2・3 × 1.16・厚み × 1.82（厚み ×1.82） | ✗ -6.8 / +6.2・端 -2.1 / +2.9・2 × 1.05・厚み × 1.82（厚み ×1.82） |
| #15 | CC_WAISTWALL_01 | 1.67 / 0.56 | ✅ -2.1 / +0.9 | ✅ -8.1 / +2.2・2 × 1.19 | ✗ -21.3 / +5.8・端 -13.0 / +115.5・3 × 1.14・厚み × 2.62（ずれ・厚み ×2.62） | ✗ -21.3 / +5.8・端 -11.9 / +105.5・2 × 1.04・厚み × 2.62（ずれ・厚み ×2.62） |
| #16 | CC_WAISTWALL_02 | 1.42 / 0.47 | ✅ -5.1 / +1.7 | ✅ -7.6 / +4.0・3 × 0.93 | ✗ -27.9 / +16.5・端 -6.8 / 穴・4 × 1.01・厚み × 3.69（ずれ・厚み ×3.69） | ✗ -27.7 / +18.4・端 -8.4 / 穴・2 × 1.24・厚み × 3.69（ずれ・厚み ×3.69） |
| 旧 8 | CC_COVER_LOW_10 | 2.92 / 0.55 | ✅ -4.2 / +2.1 | ✗ -8.2 / +2.2・1 × 1.36（長さ ×1.36） | ✗ -20.8 / +6.9・端 -11.6 / +2.3・2 × 0.97・厚み × 2.53（ずれ・厚み ×2.53） | ✗ -20.8 / +6.9・端 -14.2 / +2.9・1 × 1.19・厚み × 2.53（ずれ・厚み ×2.53） |
| 旧 9 | CC_COVER_LOW_06 | 3.02 / 1.21 | ✗ -20.8 / +8.6（ずれ） | ✗ -23.4 / +15.2・1 × 1.32（ずれ・長さ ×1.32） | ✗ -33.6 / +20.3・端 -7.9 / 穴・2 × 0.94・厚み × 1.36（ずれ・厚み ×1.36） | ✗ -33.6 / +20.3・端 -9.7 / 穴・1 × 1.15・厚み × 1.36（ずれ・厚み ×1.36） |

**使い方（物差しで決まった分）**

| 置き場 | 合格した資産 | 足りるか |
|---|---|---|
| 腰壁（外環の縁 172 区画・計 2,520m）| 8 種: PARAPET_01・02 / WAISTWALL_01・02 / COVER_BOX_10A・10B・06A / 旧 COVER_LOW_10 | ✅ 足りる（壁の形の 4 種を主に・並べる長さ 1.7〜2.4m）|
| 胸壁（側面の道 24 区画）| 5 種: COVER_BOX_10A（1 個）/ PARAPET_01（2 個）・02（3 個）/ WAISTWALL_01（2 個）・02（3 個）| ✅ 足りる |
| 遮蔽 10m（12 基）・6m（6 基）| 1 種: COVER_BOX_10B（10m に 2 個 × 0.93・6m に 1 個 × 1.12・厚み × 1.33）| 🔴 足りない（1 種で 18 基 = 同形の列）= #30〜#32 が要る |
| 使えない | COVER_BOX_06B（穴）・旧 COVER_LOW_06（欠け −20.8cm）| 触れない飾りへ |

- 惜しい 2 体: COVER_BOX_10A = 遮蔽 6m で厚みの倍率 1.36（上限 1.35 を 0.01 超え・ずれは −5.3 / +5.6 = 内）/ COVER_BOX_06A = 遮蔽 10m でずれ −11.0（1.0cm 超え）。🔴 上限を動かして通すことはしない（数のまま）。
- 当たりの無い 3 体（物差しの外）: **CC_BEAM_03** = 足の無い梁・道の桁の側面の帯（一様 × 12.77 = 12.5 × 3.0 × 3.95m）✅ / **CC_AQUEDUCT_PIER_02 + 03** = 2 段の橋脚（下 02 = 4.2 × 4.2 × 10.5m・上 03 = 3.3 × 3.0 × 13.5m・縦 × 1.18）✅（#40〜#43 が来るまで）。tris = 02 7,758・03 7,537・BEAM_03 27,670。

### 1c. 🔴 受け取った 6 体（2026-11-15）= 測った数と使い方（組み込み = L-C 段 C・REPORT_LC_1 §2）

| 鍵 | 元の三角形 | 箱の比（長 : 短 : 高）| 物差し（機体の帯のずれ p5 / p95 cm）| 使い方 |
|---|---:|---|---|---|
| CC_MESA_01 | 29,998 | 0.98 : 0.89 : 0.66（幅 ÷ 高さ 1.41）| 当たり無し（物差しの外）| 近い台地 8 か所（M0・M2 = 背の高い台地）|
| CC_MESA_03 | 29,946 | 0.98 : 0.63 : 0.46（1.75）| 同 | 近い台地 8 か所（M3・M4）|
| CC_MESA_04 | 15,217 | 0.98 : 0.86 : 0.49（1.86）| 同 | 近い台地 4 か所（M1）|
| CC_WALL_FLUSH_01 | 7,578 | 長 ÷ 高 2.01・厚 ÷ 高 1.07 | 遮蔽 10m = 3 個 × 0.94・厚み × 1.15・−2.8 / +4.0 ✅ / 遮蔽 6m = 2 個 × 0.85 ✅ / 胸壁・腰壁 ✅ | 遮蔽 5 基（14 個）|
| CC_WALL_FLUSH_02 | 7,050 | 2.92・0.67 | 🔴 遮蔽 = 厚みの倍率 1.80（上限 1.35）・ずれ +19.7 ✗ / 胸壁 = 長さの倍率 1.36・+10.9 ✗ / 腰壁 −2.1 / +7.2 ✅ | 使っていない（腰壁は Ric の 2 体の裁定 = 01 + PARAPET_01）= 棚に置くだけ |
| CC_WALL_FLUSH_03 | 6,741 | 1.13・0.96 | 遮蔽 10m = 5 個 × 0.99・厚み × 1.20・−2.4 / +3.7 ✅ / 6m = 3 個 × 1.00 ✅ / 胸壁・腰壁 ✅ | 遮蔽 7 基（29 個）|

- 物差しの表 = `tools/look/lc1/face_fit_new.txt`（対照 = CC_COVER_BOX_10B −5.8 / +8.0）。置いた後の盤面の座標での測り直し = 遮蔽 18 基とも外れ 0（p5 の最小 −5.8・p95 の最大 +8.7cm）。
- 遮蔽の混ぜ方（`cc_stage2.COVER_MIX`）= 青と赤の鏡映の対（y → −y）は同じ資産・東と西は変える。10B 6 基 / FLUSH_01 5 基 / FLUSH_03 7 基。当たりの箱と射線は前のまま（見えだけ）。切る = `xgear.LB 16383`。
- 台地の割り当ての表 = `tools/look/lc1/mesa_table.txt`。切る = `xgear.LB 24575`（手続きの多面体へ戻る）。
- 6 体とも Tripo の材 1・画像 3（色・粗さと金属・法線）・発光なし。台帳（`data/binary_ledger.json`）へ登録した。

## 2. 🔴 新しい発注（Ric が生成して置く → L-B 段 2 で組み込む）

- 発注ごとに 1 つの節: 見出し（# 番号・ファイル名）→ 短い表 → 英語プロンプト（コードブロック・そのまま貼れる）。生成設定は書かない（Ric が把握済み）。
- 「寸法」= 置くときの大きさの目安。🔴 比は出たとこ勝負なので、**CC が測って合う置き場へ割り当てる**（合わなければ棚に置くだけ = 無理に使わない）。
- 優先 A = 段 2 に要る 16 / 優先 B = あれば密度が上がる 17（v2.1: 腰壁のモジュール #33・#34 は置かれた物で足りるので B へ）。番号は v1 から続き（#9〜#12・#25〜#29 は文を改めた出し直し・#30 から新規）。

### 2-A. 触れる部品（遮蔽・胸壁・腰壁）— 笠石も基部も胴と同じ面

### #30 CC_WALL_FLUSH_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法 m（長 × 厚 × 高）の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（**遮蔽**の候補・合わなければ腰壁へ）| 遮蔽 18 基に、測った比で割り当てる | 5.4 × 2.2 × 1.8（長さ = 高さの 3 倍・厚み = 高さの 1.2 倍）| 4,000〜6,000 | cover/CC_WALL_FLUSH_01.glb | 機体が触れる = 両面と両端 |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: **遮蔽は厳しい**（両面と両端が要る = 測った 10 体のうち合格 1 体）。合う条件 = 厚み ÷ 高さ がおよそ 0.95〜1.75 かつ 長さ ÷ 高さ が 2.7〜3.5（6m に 1 個・10m に 2 個）か 4.4〜6.9（10m に 1 個）。前の 4 体は厚み ÷ 高さ 0.80〜1.10 = 窓の下の端だったので、文を「長さ = 高さの 3 倍・厚み = 高さの 1.2 倍」へ直した。生成の画面で**厚みが高さより薄く見えたら遮蔽には合わない** = 作り直すか、腰壁へ回す（腰壁なら 10 体中 8 体が合格）。

```text
Low thick stone wall block for a game arena, a solid rectangular block about three times longer than tall, and its thickness is about 1.2 times its height (slightly thicker than it is tall);
built of large ashlar blocks, exactly four courses tall, the top course is a cap stone that is perfectly flush with the wall faces: no overhang, no ledge, no plinth, no base step;
all four vertical faces are single flat planes from the ground to the top, the top is flat;
block joints are shallow V-grooves carved inward only;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes, no gaps;
single object, game asset, PBR, no baked shadows
```

### #31 CC_WALL_FLUSH_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（2 種目 = へこんだ区画）| #30 と混ぜる | 5.4 × 2.2 × 1.8 | 4,000〜6,000 | cover/CC_WALL_FLUSH_02.glb | 同 |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: 比の窓は #30 と同じ。へこんだ区画そのものは外れにくい見込み（へこんだ区画のある WAISTWALL_02 = 片面で −5.1 / +1.7cm）。区画が深く出て帯の面の 5% 超が 10cm より奥へ入ると外れる = 文は「深さは厚みの 3%」にしてある。

```text
Low thick stone wall block for a game arena, a solid rectangular block about three times longer than tall, and its thickness is about 1.2 times its height (slightly thicker than it is tall);
each long face has three shallow rectangular recessed panels carved inward (depth only 3% of the wall thickness) with an angular geometric relief inside each panel;
the top is a flat cap stone perfectly flush with the wall faces: no overhang, no ledge, no plinth, no base step;
all four vertical faces are flat planes from the ground to the top;
pale grey-violet stone (light lavender-grey, not dark), exactly four courses of large ashlar blocks tall;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes, no gaps;
single object, game asset, PBR, no baked shadows
```

### #32 CC_WALL_FLUSH_03.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 低い壁の塊（3 種目 = 傷んだ物）| #30・#31 と混ぜる（3 割）| 5.4 × 2.2 × 1.8 | 4,000〜6,000 | cover/CC_WALL_FLUSH_03.glb | 同 |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: #30 より低い見込み（傷みの出方しだい）。前の実績 = 角の欠けた旧 COVER_LOW_06 は −20.8 / +8.6cm・穴の開いた COVER_BOX_06B は不合格。文は「欠けは角だけ・面は平ら・穴なし・欠けは上の段」にしてある。外れたら触れない飾り（橋脚の足元・崖の頂）へ回す。

```text
Weathered low thick stone wall block for a game arena, a solid rectangular block about three times longer than tall, and its thickness is about 1.2 times its height (slightly thicker than it is tall);
large ashlar blocks, exactly four courses tall, a few fine cracks and small chips on the block corners only, one corner of the top course slightly broken;
the vertical faces remain flat planes, the cap is flush with the wall faces: no overhang, no ledge, no plinth, no base step;
pale grey-violet stone (light lavender-grey, not dark) with slightly darker stone in the lowest course;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no holes through the wall;
single object, game asset, PBR, no baked shadows
```

### #33 CC_WALL_THIN_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 腰壁のモジュール（外環の縁 172 区画・並べて埋める）| 約 500 個のうち半分 | 2 × 0.5 × 1.2 | 3,000〜4,000 | cover/CC_WALL_THIN_01.glb | 機体が触れる |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: **高い見込み**。腰壁は道の側の 1 面だけ触れる = 厚みは問わず、長さは並べる。壁の形で頼んだ 4 体（PARAPET_01・02・WAISTWALL_01・02）は 4 体とも合格（−5.1〜+2.2cm）。外れる筋 = 道の側の面に穴・10cm を超える欠け。🔴 **腰壁と胸壁は置かれた物で足りる**（§1b）= この発注は優先 B へ下げた（変種がほしいときだけ）。

```text
Waist-high stone parapet module for the edge of a ring road, a plain solid slab-like block: about 1.7 times longer than tall, thickness less than half of the height;
exactly three courses of large ashlar blocks, the top course is a coping stone perfectly flush with both faces: no overhang, no ledge, no plinth, no base step;
both long faces and both ends are flat planes so that copies can be placed end to end without gaps;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no balusters, no holes, no gaps, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #34 CC_WALL_THIN_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 腰壁のモジュール（2 種目）| 残り半分 | 2 × 0.5 × 1.2 | 3,000〜4,000 | cover/CC_WALL_THIN_02.glb | 同 |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: #33 と同じ（高い見込み・優先 B）。

```text
Waist-high stone parapet module for the edge of a ring road, a plain solid slab-like block: about 1.7 times longer than tall, thickness less than half of the height;
each long face has one shallow recessed panel carved inward (depth only 3% of the thickness) with an angular geometric relief;
the coping stone is perfectly flush with both faces: no overhang, no ledge, no plinth, no base step; both ends are flat planes so copies butt together without gaps;
pale grey-violet stone (light lavender-grey, not dark), exactly three courses of large ashlar blocks tall;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no balusters, no holes, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #35 CC_WALL_POST_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 壁の継ぎ目の付け柱（腰壁・胸壁の継ぎ目と折れ目を隠す）| 継ぎ目ごと（約 250）| 0.6 × 0.6 × 1.5 | 1,500〜3,000 | cover/CC_WALL_POST_01.glb | 機体が触れる（壁の厚み + 5cm の内）|

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: 高い見込みだが**実績なし**（柱の形は初めて頼む）。壁の継ぎ目に置くので道の側の 1 面だけ触れる。笠は床 +1.2m より上 = 帯（+1.01m まで）の外 = 笠の張り出しは数に入らない。外れる筋 = 面の溝が 10cm より深い・基部に段が出る（文は「段なし」）。

```text
Short square stone post that joins two low wall segments, a simple square pier two and a half times taller than wide with a low pyramid cap no wider than the shaft;
four flat vertical faces, each with one shallow vertical groove carved inward;
no plinth, no base step, no overhanging cap;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #36 CC_WALL_POST_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 付け柱（2 種目 = 欠けた頭）| #35 の 3 割 | 0.6 × 0.6 × 1.4 | 1,500〜3,000 | cover/CC_WALL_POST_02.glb | 同 |

🔴 **合う見込み（物差し = 機体の帯の面のずれ ±10cm）**: #35 と同じ。折れ口が床 +1.01m より下へ出ると帯に掛かり、欠けとして数える = 文は「上で折れる」にしてある（高さ 1.4m で頼む = 折れ口が帯に掛かる恐れがある分、#35 より低い見込み）。

```text
Short square stone post that joins two low wall segments, a simple square pier two and a half times taller than wide, the top is broken off at an angle and chipped;
four flat vertical faces, each with one shallow vertical groove carved inward; no plinth, no base step;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### 2-B. 道とハローの下（機体は触れない）

### #9 CC_CAUSEWAY_PIER_M01.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（中環・側面の道の下。中央レーンは 2 枚並べる）| 中環 37 + 側面 20 + 中央 10 × 2 = 77 のうち半分 | 12 × 3 × 12.5 | 6,000〜10,000 | halo/CC_CAUSEWAY_PIER_M01.glb | 無し |

```text
Stone arcade pier for an ancient elevated causeway: a thick wall-like block with two tall pointed arches cut through it, a stepped buttress at each end, a projecting cornice at the top and a wider stepped base;
about as wide as it is tall, depth one quarter of the width; flat top;
large ashlar blocks, about ten courses tall, with a band of angular geometric relief under the cornice;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no light beams;
single object, game asset, PBR, no baked shadows
```

### #10 CC_CAUSEWAY_PIER_M02.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（2 種目 = 広いアーチ 1 つ）| #9 の残り半分 | 12 × 3 × 12.5 | 6,000〜10,000 | halo/CC_CAUSEWAY_PIER_M02.glb | 無し |

```text
Stone arcade pier for an ancient elevated causeway: a thick wall-like block with one wide pointed arch cut through it, heavy stepped buttresses at both ends, a projecting cornice at the top and a wider stepped base;
about as wide as it is tall, depth one quarter of the width; flat top;
large ashlar blocks, about ten courses tall, a carved keystone above the arch;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #11 CC_CAUSEWAY_PIER_N01.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・門の道の下）| 外環 84 + 門の道 8 = 92 を 3 種で回す | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N01.glb | 無し |

```text
Tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with two narrow tall pointed arches cut through it, a projecting cornice at the top and a wider stepped base;
depth about one third of the width; flat top;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #12 CC_CAUSEWAY_PIER_N02.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・2 種目 = 控え壁つき）| 同上 | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N02.glb | 無し |

```text
Tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with one wide pointed arch and stepped buttresses rising at both ends, a projecting cornice at the top and a wider stepped base;
depth about one third of the width; flat top;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), slightly darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #37 CC_CAUSEWAY_PIER_N03.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の橋脚（外環・3 種目 = 傷んだ物・同形の列を崩す）| 外環の 2 割 | 10 × 3 × 12.5 | 5,000〜9,000 | halo/CC_CAUSEWAY_PIER_N03.glb | 無し |

```text
Ruined tall stone pier for an ancient elevated ring road: a thick wall-like block, slightly taller than wide, with two tall pointed arches, one arch partly collapsed with missing blocks, cracks running up from the base, a broken cornice at the top and a wider stepped base;
depth about one third of the width; the top is still flat;
large ashlar blocks, about ten courses tall;
pale grey-violet stone (light lavender-grey, not dark), darker and more weathered toward the base;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #38 CC_ARCH_SPAN_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 橋脚と橋脚の間のアーチ（高架が古い水道橋として読める・道の下）| 外環の橋脚の間（約 80）のうち 7 割 | 16 × 4 × 8 | 5,000〜9,000 | halo/CC_ARCH_SPAN_01.glb | 無し |

```text
Single stone bridge arch span of an ancient aqueduct, seen as one segment between two piers: a flat-topped masonry span twice as long as tall with one large pointed arch opening under it, flat vertical ends so that segments can be placed side by side;
thickness one quarter of the length; flat top;
large ashlar blocks with radiating voussoir stones around the arch and a plain string course along the top;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no piers below the arch springing;
single object, game asset, PBR, no baked shadows
```

### #39 CC_ARCH_SPAN_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| アーチ（2 種目 = 崩れた物）| 残り 3 割 | 16 × 4 × 8 | 5,000〜9,000 | halo/CC_ARCH_SPAN_02.glb | 無し |

```text
Broken stone bridge arch span of an ancient aqueduct: a flat-topped masonry span twice as long as tall whose large pointed arch has partly collapsed, a jagged gap in the lower part of the arch with missing voussoir stones, the flat top course still intact from end to end, flat vertical ends;
thickness one quarter of the length;
large ashlar blocks, cracked and weathered;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #40 CC_PIER_BASE_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の基部（積む = 基部 + 軸 × 2 + 柱頭 = 24m）| 16 | 4 × 4 × 3 | 3,000〜5,000 | halo/CC_PIER_BASE_01.glb | 無し |

```text
Square stone plinth for a tall monumental pier: a stepped base block wider at the bottom, three steps narrowing upward to a flat square top, about three quarters as tall as wide;
each face has a carved band of angular geometric relief;
pale grey-violet stone (light lavender-grey, not dark), darker and weathered at the bottom;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
flat top and flat bottom so that a shaft can be stacked on it;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #41 CC_PIER_SHAFT_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の軸（上下に積める）| 16 × 2 のうち半分 | 3 × 3 × 9 | 4,000〜7,000 | halo/CC_PIER_SHAFT_01.glb | 無し |

```text
Square stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;
flat top and flat bottom so that segments can be stacked;
each face has a tall shallow recessed panel carved inward with thin horizontal course lines, about nine courses of ashlar blocks tall;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #42 CC_PIER_SHAFT_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 橋脚の軸（2 種目 = 帯の彫り）| 残り半分 | 3 × 3 × 9 | 4,000〜7,000 | halo/CC_PIER_SHAFT_02.glb | 無し |

```text
Square stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;
flat top and flat bottom so that segments can be stacked;
a carved band of angular geometric relief runs around the shaft at one third and at two thirds of the height, plain ashlar blocks between the bands, a few cracks and chipped corners;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #43 CC_PIER_CAPITAL_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| ハローの橋脚の柱頭（梁が載る）| 16 | 4.2 × 4.2 × 3 | 3,000〜5,000 | halo/CC_PIER_CAPITAL_01.glb | 無し |

```text
Square stone capital for a tall monumental pier: a block that flares outward toward the top in three stepped corbel courses, wider at the top than at the bottom, about three quarters as tall as its top width;
flat square top (beams rest on it) and flat bottom;
each face has a carved band of angular geometric relief under the top course;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #53 CC_BEAM_BROKEN_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 折れた梁の端（ハローの梁の切れ目を「崩れ」でつなぐ）| 梁の列の端 16 | 6 × 3.3 × 4 | 8,000〜15,000 | beam/CC_BEAM_BROKEN_01.glb | 無し |

```text
Broken end piece of a large carved stone beam (lintel): a square-section stone beam about twice as long as tall, one end is a clean flat face, the other end is snapped off with a jagged fractured surface and loose chunks;
a carved frieze band of angular geometric relief runs along both long faces; flat top and flat underside, no feet or pedestals;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #29 CC_GATE_PYLON_02.glb（優先 B・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 口の柱の 2 種目（同形の列を避ける）| 口の柱 16 本のうち 8 | 4 × 4 × 18（比 1 : 1 : 4 で頼み、縦 ≤ 1.25 で合わせる）| 6,000〜10,000 | halo/CC_GATE_PYLON_02.glb | 柱に一致（4 角柱 r 2.0・見た目は柱を内に含む）|

```text
Tall square stone obelisk pylon marking a gateway: four times taller than wide, a stepped square base, a straight shaft that tapers slightly, and a low pyramid top;
shallow vertical grooves on each face and two carved bands of angular geometric relief;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no orbs, no rings, no light beams, no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### 2-C. 岩・台地・縁の下

### #25 CC_CLIFF_04.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 4 種目（石垣に見えない = 自然の浸食と層）| 主の崖・肩に混ぜる（約 20）| — | 12,000〜20,000 | cliff/CC_CLIFF_04.glb | 無し |

```text
Large natural rock massif with a broad flat top plateau and steep eroded sides: horizontal sedimentary strata, vertical erosion gullies, sharp broken ledges and overhangs, a talus of fallen rocks at the foot;
no masonry, no straight block joints, no stacked-stone look, no flat cap slab;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate slightly lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about as wide as it is tall, the flat top covers at least 40% of the footprint;
single object, game asset, PBR, no baked shadows
```

### #26 CC_CLIFF_05.glb（優先 A・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 縁の崖の 5 種目（低く広い）| 同上（約 20）| — | 12,000〜20,000 | cliff/CC_CLIFF_05.glb | 無し |

```text
Wide low natural rock mesa with a broad flat top plateau and steep eroded sides: horizontal sedimentary strata, deep vertical cracks, sharp broken ledges, one side has a stepped collapse with large angular boulders;
no masonry, no straight block joints, no stacked-stone look, no flat cap slab;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate slightly lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about one and a half times wider than tall, the flat top covers at least 40% of the footprint;
single object, game asset, PBR, no baked shadows
```

### #44 CC_MESA_01.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 🔴 近い台地（中心から 520〜1,420m の 20 か所・今の無地の多角柱 = 画面の 7.4%）= §4b の回し方で置く | 4 種を回す | 120 × 100 × 80（幅 ÷ 高さ 1.5）| 10,000〜16,000 | far/CC_MESA_01.glb | 無し |

```text
Huge isolated rock mesa rising out of a sea of clouds: sheer cliff walls with strong horizontal strata and deep vertical erosion channels, a flat top, the base flares into buttress-like ridges;
a few sharp rock pinnacles split off from the main wall;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
slightly wider than tall;
single object, game asset, PBR, no baked shadows
```

### #45 CC_MESA_02.glb（優先 A）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 近い台地の脇に添える高い岩塔（台地 1 か所に 0〜2 本・単独では置かない = 設計の台地は幅 ÷ 高さ 1.5〜2.1 で岩塔の比に合わない）| 20〜30 | 80 × 70 × 120 | 10,000〜16,000 | far/CC_MESA_02.glb | 無し |

```text
Huge tall rock butte rising out of a sea of clouds: one and a half times taller than wide, sheer walls with horizontal strata and vertical cracks, a small flat top with a tilted broken edge, two smaller pinnacles attached at different heights;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #57 CC_MESA_03.glb（優先 A・v3 で新規）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 近い台地（幅の広い卓状 = 設計の台地のうち幅 ÷ 高さ 1.9〜2.1 の 2 種 × 4）| 4 種を回す | 200 × 170 × 95（幅 ÷ 高さ 2.1）| 12,000〜18,000 | far/CC_MESA_03.glb | 無し |

```text
Huge wide table mesa rising out of a sea of clouds: twice as wide as tall, a broad nearly flat top with a slightly sunken centre and a broken rim,
sheer cliff walls with strong horizontal strata, three or four deep vertical erosion gullies that cut the wall into separate buttresses of different widths,
one side has collapsed into a steep rubble slope, the opposite side overhangs slightly;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
the outline must look different from every side (no rotational symmetry);
single object, game asset, PBR, no baked shadows
```

### #58 CC_MESA_04.glb（優先 A・v3 で新規）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 近い台地（2 段 = 低い棚の上に高い台）| 4 種を回す | 150 × 130 × 90（幅 ÷ 高さ 1.7）| 12,000〜18,000 | far/CC_MESA_04.glb | 無し |

```text
Huge two-tier rock mesa rising out of a sea of clouds: a wide lower shelf about half the total height, and a smaller higher block set off-centre on top of it,
both tiers have flat tops and sheer walls with horizontal strata and vertical cracks, the upper block leans a little and has one split-off pinnacle beside it,
the lower shelf has a notch on one side like a dry waterfall channel;
no masonry, no buildings, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), the strata alternate lighter and darker;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
the outline must look different from every side (no rotational symmetry);
single object, game asset, PBR, no baked shadows
```

### #46 CC_SPIRE_ROCK_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 尖った岩（空との境の線に大小の尖りを作る・縁の崖の外と台地の間）| 約 12 | 12 × 12 × 36 | 6,000〜10,000 | far/CC_SPIRE_ROCK_01.glb | 無し |

```text
Tall jagged natural rock spire, three times taller than wide, leaning slightly, a sharp splintered tip, fractured faces with vertical cleavage planes and a few horizontal breaks, a wider rubble base;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark);
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #47 CC_SPIRE_ROCK_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 尖った岩（2 種目 = 二股）| 約 12 | 14 × 12 × 30 | 6,000〜10,000 | far/CC_SPIRE_ROCK_02.glb | 無し |

```text
Tall jagged natural rock spire split into two uneven sharp peaks, about two and a half times taller than wide, fractured faces with vertical cleavage planes, a deep cleft between the peaks, a wider rubble base;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark);
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #27 CC_ISLAND_ROOT_01.glb（優先 B・出し直し = 条件を外した）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 盤面の縁と円柱の胴の下の岩の根（雲海から出入りする = 浮く台地に読ませる）| 外環の縁の下・拠点と広場の円柱の下（約 30）| 40 × 40 × 36 | 8,000〜14,000 | cliff/CC_ISLAND_ROOT_01.glb | 無し |

```text
Underside root of a floating sky island: an inverted natural rock mass that is widest at its flat top and tapers downward to a jagged point, hanging stalactite-like eroded ridges and sharp fins, horizontal strata visible on the sides;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), darker toward the bottom tip;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
about as wide as it is tall, flat top;
single object, game asset, PBR, no baked shadows
```

### #28 CC_ISLAND_ROOT_02.glb（優先 B・出し直し）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 岩の根（2 種目 = 長い 1 本の尖り）| 同上 | 32 × 32 × 40 | 8,000〜14,000 | cliff/CC_ISLAND_ROOT_02.glb | 無し |

```text
Underside root of a floating sky island: an inverted natural rock mass that is widest at its flat top and tapers downward into one long narrow jagged spike with two shorter side spikes, hanging eroded ridges, horizontal strata visible on the sides;
no masonry, no vegetation;
pale grey-violet rock (light lavender-grey, not dark), darker toward the bottom tip;
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
slightly taller than wide, flat top;
single object, game asset, PBR, no baked shadows
```

### 2-D. 遊ぶ面の脇（密度と大きさの手掛かり・機体は触れない = 柵の外か、当たりの無い飾り）

### #48 CC_LAMP_POST_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 道の脇の石の灯の柱（光の溜まりと大きさの手掛かり・灯は UE の側で光らせる）| 外環・中環・拠点の縁（約 60）の 7 割 | 0.9 × 0.9 × 3.2 | 2,000〜4,000 | debris/CC_LAMP_POST_01.glb | 無し（柵の外）|

```text
Stone lantern post beside an ancient road: a slender square stone post three and a half times taller than wide with a stepped base and a small open stone lantern housing at the top holding a plain pale faceted crystal;
the crystal is plain pale lavender-white (it will be lit in the game engine), no glow painted;
shallow grooves on the post faces;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no light beams, no halo;
single object, game asset, PBR, no baked shadows
```

### #49 CC_LAMP_POST_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 灯の柱（2 種目 = 折れた物）| 残り 3 割 | 0.9 × 0.9 × 2.0 | 2,000〜4,000 | debris/CC_LAMP_POST_02.glb | 無し |

```text
Broken stone lantern post beside an ancient road: a square stone post with a stepped base, snapped off at two thirds of its height with a jagged break, the fallen top piece with its small stone lantern housing lies against the base;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #50 CC_RUBBLE_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 崩れた切石の山（遮蔽と壁の足元・橋脚の足元 = 接地）| 約 40 | 2 × 1.5 × 0.8 | 2,000〜4,000 | debris/CC_RUBBLE_01.glb | 無し（走れる面の外）|

```text
Small pile of fallen ashlar stone blocks and angular stone chips, as if broken off an ancient wall: five to eight large rectangular blocks tumbled together with smaller fragments, low and wide;
pale grey-violet stone (light lavender-grey, not dark), a little dust in the gaps;
crisp sharp chiseled edges and flat planar faces on the blocks, not rounded, not melted, not clay-like;
no metal, no glowing parts, no vegetation;
single object, game asset, PBR, no baked shadows
```

### #51 CC_RUBBLE_02.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 倒れた柱の輪切りと柱頭（広場の縁・ハローの下）| 約 24 | 2.5 × 1.2 × 1.0 | 3,000〜5,000 | debris/CC_RUBBLE_02.glb | 無し |

```text
Fallen pieces of an ancient stone column: two square column drums lying on their sides and one broken carved capital with angular geometric relief, tumbled together, low and wide;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no vegetation;
single object, game asset, PBR, no baked shadows
```

### #52 CC_STEP_KERB_01.glb（優先 B）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 擁壁と段のモジュール（沈んだ広場の縁・坂の脇 = 「沈み」を読ませる・走れる面の外の面に貼る）| 約 60 | 4 × 1 × 1 | 2,000〜4,000 | debris/CC_STEP_KERB_01.glb | 無し |

```text
Stone retaining wall module with two shallow steps: a long low block four times longer than tall, the front is a vertical wall of large ashlar blocks two courses tall, the top is two flat steps rising toward the back;
flat vertical ends so that copies can be placed end to end;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts;
single object, game asset, PBR, no baked shadows
```

### #54 CC_BASE_PLINTH_01.glb（v3 で新規）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 拠点の円盤（半径 ≈ 16m）の縁に巻く石の段の 1 区画（円弧 = 中心角 30°・12 個で 1 周）。機体は触れない（円盤の縁の外・床より下）| 2 拠点 × 12 | 弦 8.4 × 奥行き 2.2 × 高さ 3.0 | 3,000〜5,000 | halo/CC_BASE_PLINTH_01.glb | 無し |

```text
One curved segment of a massive circular stone plinth (a 30 degree arc of a ring, outer radius about eight times its depth): three stepped courses of large dressed stone blocks, the top course is a wide flat coping with a shallow carved groove along it,
the outer face has two engaged square pilasters and an inset panel between them, a few chipped corners;
both ends are flat cut faces so that copies join into a full ring;
pale grey-violet stone (light lavender-grey, not dark);
crisp chiselled edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### #55 CC_CRYSTAL_BED_01.glb / CC_CRYSTAL_BED_02.glb（v3 で新規・2 種）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| 霧の中の結晶の群れの下の岩床（今は無地の箱 + 縁の岩）。上面は平らに近い（結晶の根元が載る）・下は霧へ沈む | 空洞の群れ 約 28 | 01 = 9 × 8 × 5 / 02 = 6 × 6 × 7（背の高い方）| 5,000〜8,000 | rock/CC_CRYSTAL_BED_01.glb・_02.glb | 無し |

```text
A chunky outcrop of dark fractured bedrock that crystals could grow from: a rough roughly flat top surface with several deep cracks and shallow sockets, steep broken sides made of angular slabs and wedges of different sizes,
the lower third widens slightly and is meant to disappear into fog;
no crystals, no masonry, no vegetation;
dark grey-violet rock (noticeably darker than a pale cliff, so that pale crystals read against it);
sharp angular fractured rock edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```
（02 = 同じ文の 1 行目を「A tall narrow outcrop … one and a quarter times taller than wide」に替える）

### #56 CC_CORE_DAIS_01.glb（v3 で新規）

| 用途 | 置く場所と個数 | 寸法の目安 | 面数の目安 | 配置先 | 当たり |
|---|---|---|---:|---|---|
| コアの台（円盤 半径 ≈ 21m）の縁の 1 区画（中心角 22.5°・16 個で 1 周）。闘技場の床の上に立つ段 = 🔴 機体が触れる = 物差し（§1b）で測る | 16 | 弦 8.2 × 奥行き 1.6 × 高さ 1.6 | 3,000〜5,000 | cover/CC_CORE_DAIS_01.glb | 当たりの箱（今の台の縁）に合わせる |

```text
One curved segment of a low circular stone dais edge (a 22.5 degree arc of a ring): two courses of large dressed stone blocks with a flat top, the vertical outer face is flush from bottom to top (no projecting cap, no projecting base),
a continuous shallow carved band of angular geometric pattern runs along the middle of the outer face;
both ends are flat cut faces so that copies join into a full ring;
pale grey-violet stone (light lavender-grey, not dark);
crisp chiselled edges, not rounded, not melted, not clay-like;
single object, game asset, PBR, no baked shadows
```

### 2-E. 🔴 増築（サブ拠点の中州 2・サードストレートブリッジ 2 = docs/83）の発注 — **判定済み（Ric 2026-11-15 = 別案 MW・D5 = CC の設計のまま・D6 = 落とし口と鎖の筒）= 生成してよい**

- 🔴 **今の盤面は仮の形で建ててある（C-2P 段 1・REPORT_C2P_1）**: 下の E2・E4〜E11・E13 と受けの塔（#40〜#43 の組）= 斜めの縞の材の箱（類 `PH_STONE`・`PH_SOLID`・`BR_*`）で 28 個。
  確認部屋で「仮: 何（発注の番号）距離」の札が出る（`xgear.CCPlaceholder 1` = 既定・140 m 以内・`0` で消す）。一覧 = `data/cc_halo_b.txt` の `ph` 行（位置つき）。
  資産が置かれたら、その類の箱を資産へ替える（当たりのある物 = 軸の塔・台座・車止め・閂 は物差し ±10 cm を測る）。レリックは今ある `RELIC_01` を置いてある（仮の形ではない）。
- 🔴 建てた形で変わった数（段 0 の案 → 建てた形）: 置き方 = **MW（中州 西 2・可動橋 東 2）**・葉 169.6 → **178.2 m**（先の端 r 28.5 → 20 = 落とし口の真下を内部の床に）・立った頂 z 178.1 m・落とし口 2 × 2 本 = 4（5 × 5 m・落差 25.2 m）。門柱 E3 とカート E12 は**置いていない**（走れる面の上に当たりの無い物を置かない）= 発注は後回しでよい。

- 設計 = `docs/83_CC_Extension_Design.md`（段 0）→ 建てた形 = `tools/c2n/designer/design_c2p.py`・`tools/c2n/ext0/design_c2p.md`。下の個数は段 0 の既定案の数のまま = 🔴 建てた形での数え直しはまだ（資産を置く版で、置く所から数える）。
- 🔴 可動橋は**動く部品に分ける**（Ric 2026-11-15）: 葉（動く）= 桁の節 E8 + 床板・軌条（手続き）/ 軸のまわり（動く）= 天秤の腕 E5・釣り合い重り E6・鎖 E7 / 動かない物 = 軸の塔 E4・巻き上げ機の小屋 E9・受け台 E10・車止め E11・カート E12。1 部品 = 最長 ÷ 最短 ≤ 4。
- 床板・軌条・光の線・鎖の筒の輪は手続き生成（平たい・細い物は出ない = §0 の 6）。発光と金属は頼まない（§0 の 4）= 黒い鉄に見せる所は UE の材で付ける。

| 番号（仮）| ファイル | 役 | 寸法の目安 m | 個数 | 触れるか |
|---|---|---|---|---:|---|
| E1 | （発注済み #27・#28）CC_ISLAND_ROOT_01 / 02 | 中州の岩の台（床の下・雲から立つ）| 40 × 40 × 36 を 1.3 倍 | 2 | 無し |
| E2 | CC_RELIC_PLINTH_01 | レリックの台座（八角の段の台）| 6 × 6 × 2.4（下 1.2 m は床に沈める）| 2 | 触れる = 側面は 1 枚の面 |
| E3 | CC_ISLE_GATEPOST_01 | 入口の橋の門柱（外環の縁・2 本 1 組）| 2 × 2 × 6 | 4 | 無し（腰壁の外）|
| E4 | CC_TB_TOWER_01 | 軸の塔（2 段に積む）| 5 × 5 × 13 | 8 | 触れる = 4 面とも 1 枚の面・張り出し無し |
| E5 | CC_TB_LIFTBEAM_01 | 天秤の腕の節（3 節つなぐ）| 10 × 2.5 × 2.5 | 12 | 無し |
| E6 | CC_TB_COUNTERWEIGHT_01 | 釣り合い重り（石の塊を枠で吊る）| 4.5 × 4.5 × 6 | 4 | 無し |
| E7 | CC_TB_CHAIN_01 | 鎖の節（大きな輪 4 つ・つないで使う）| 1.2 × 1.2 × 4.8 | 208 | 無し（筒の当たりは手続きの面）|
| E8 | CC_TB_RIB_01 | 桁の節（床板の下の肋・5 m ごと）| 10 × 5 × 2.5 | 68 | 無し |
| E9 | CC_TB_WINCH_01 | 巻き上げ機の小屋（石の小屋 + 大きな巻き胴）| 8 × 6 × 6 | 2 | 無し（走れる面の外）|
| E10 | CC_TB_SADDLE_01 | 受け台（水道橋の上の石の枕）| 10 × 4 × 2.5 | 2 | 無し |
| E11 | CC_TB_BUFFER_01 | 車止め（採取台の先・低い石の塊）| 6 × 2 × 1.6 を 3 つ並べる | 6 | 触れる = 胴と同じ面 |
| E12 | CC_TB_CART_01 | 運搬カート（結晶の塊を積んだ石と木の箱車）| 4 × 2.2 × 2.2 | 8 | 無し（飾り・走れる面の外）|
| **E13**（v5 で新規）| CC_TB_BAR_01 | 閂（橋が立っている間、積み替えの台と葉の付け根の間を塞ぐ石と木の柵。橋が倒れると外れる）| 14 × 0.8 × 1.2 | 2 | 触れる = 台の側の 1 面は 1 枚の面・笠も基部も胴と同じ面 |

- 回して使う今の棚: 腰壁（CC_WAISTWALL・CC_PARAPET）・遮蔽（CC_COVER_BOX・CC_WALL_FLUSH）・道の橋脚（#9〜#12）・橋脚の組（#40〜#43 = 受けの塔）。RELIC_01 は今ある資産（特例の内）。
- 🔴 鉄の言葉について: docs/81 §0 の 4（金属の帯は出ない）に従い、文には金属を書かない。黒い鉄に見せたい所（鎖・軌条・桁の縁）は UE の材（今の GUNMETAL の類）で付ける。

英文プロンプトの下書き（そのまま貼れる形・共通の言葉は docs/81 と同じ）:

```text
E2 CC_RELIC_PLINTH_01
Low octagonal stone plinth for a floating relic: three shallow octagonal steps narrowing upward to a flat top, about two and a half times wider than tall;
every vertical face is a single flat plane, no overhang, no ledge beyond the steps; a shallow carved ring groove on the top face;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E4 CC_TB_TOWER_01
Square stone tower segment of an ancient mining drawbridge, about two and a half times taller than wide, built of large ashlar blocks, exactly six courses tall;
all four vertical faces are single flat planes from bottom to top, no overhang, no plinth, no cornice; flat top and flat bottom so that two segments can be stacked;
one face has a tall narrow recessed slot for a chain, carved inward only;
pale grey-violet stone (light lavender-grey, not dark), weathered;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E5 CC_TB_LIFTBEAM_01
Segment of a massive lifting beam for a counterweight drawbridge: a thick squared timber-like stone-and-wood beam four times longer than thick, with heavy carved collars at both ends for joining;
straight, not bent; pale grey-violet stone collars and dark weathered wood body;
crisp sharp edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E6 CC_TB_COUNTERWEIGHT_01
Counterweight of an ancient drawbridge: a huge roughly cut stone block held in a cage of thick squared bars, slightly taller than wide, a large ring on top for hanging;
pale grey-violet stone (light lavender-grey, not dark), chipped corners, dark bars;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E7 CC_TB_CHAIN_01
Short length of a giant chain: exactly four very thick oval links in a straight vertical line, each link as thick as a tree trunk, four times taller than wide overall;
dark weathered iron-like stone look, heavy and blunt, no thin parts;
crisp edges, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E8 CC_TB_RIB_01
Underside rib module of a stone bridge deck: two deep parallel girders joined by three cross ribs, forming an open frame twice as wide as long and one quarter as deep as wide; flat top so that a deck can sit on it;
pale grey-violet stone (light lavender-grey, not dark) with darker weathered undersides;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E9 CC_TB_WINCH_01
Small stone winch house of an ancient mining site: a squat rectangular hut with one open side showing a huge horizontal winding drum wrapped with thick chain, a low pitched stone roof;
slightly longer than tall;
pale grey-violet stone (light lavender-grey, not dark), dark drum;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E12 CC_TB_CART_01
Ancient ore cart for hauling crystal: a deep open box on four solid stone wheels, loaded with rough broken crystal chunks, about twice as long as wide and as tall as wide;
pale grey-violet stone and dark weathered wood, the crystal chunks are dull pale violet and do not glow;
crisp sharp edges, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E13 CC_TB_BAR_01
Heavy low barrier beam that closes the end of a stone loading platform when a drawbridge is raised: one long squared stone-and-timber bar resting on two short stone posts,
about twelve times longer than thick and one and a half times taller than thick; the side facing the platform is a single flat plane from bottom to top, no overhang, no ledge;
pale grey-violet stone posts (light lavender-grey, not dark) and a dark weathered wood beam with carved stone end caps;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

（E3・E10・E11 は「2 × 2 × 6 の門柱」「10 × 4 × 2.5 の石の枕」「6 × 2 × 1.6 の低い石の塊」= docs/81 #30〜#36・#40〜#43 の文の型をそのまま使える。🔴 E13 は比 17.5 : 1 : 1.5 = 1 体では出ない見込み（§0 の 2）→ 長さを 3 節に分けて頼むか、遮蔽の壁（#30〜#32）を 3 枚並べる方が確か。）

### 2a. 発注しない物（残す物と理由）

| 物 | どうするか | 理由 |
|---|---|---|
| 結晶（コアの山・群生・縁の結晶・標）| CC の手続き生成（crystal_gen v2 = docs/82 §5）。母岩は棚の岩 | Ric 裁定（docs/78 §5b・docs/80 §13.7）|
| 🔴 取り下げ: v1 #8 幅広の橋脚 | #9・#10 を 2 枚並べる | 比 8.8 : 1 : 5 は出ない（§0 の 2）|
| 🔴 取り下げ: v1 #17〜#19 標（サブ・中継・衛星）| 六角柱の結晶 1 本（当たりの 6 角柱と断面が一致）| 比 1 : 1 : 8.7〜11 は出ない・結晶の語彙の統一（敵対役）|
| 🔴 取り下げ: v1 #20 コアの台 / #23・#24 床の飾り板 | 床の材（極座標の敷石・彫りと象嵌）で描く | 平たい物は出ない（§0 の 6）|
| 🔴 取り下げ: v1 #21・#22 円柱の外装 | 崖（#25・#26・棚の 01・03）と岩の根（#27・#28）で包む | 比 8 : 1 : 14 は出ない・浮く台地に読ませる |
| 床の光の線・光の輪・制圧の光 | 手続き生成の発光（docs/82 §4.3 ビット 16・32 = 象嵌と芯）| 光の言語 = 材で描く |
| 走れる面の床 | 当たりの面のまま（床 v2 の材）| 当たりそのもの |
| 雲海・霧の層・空 | 材と面（docs/82 §4.3 ビット 4・8）| 物ではない |
| 遠景の山（中心から 1,500m より遠い山塊 R1〜R3）| 🔴 発注しない = 手続き生成のまま（Ric 2026-11-13）| 形のばらつきが効いている・資産にすると使い回し感が出る |

## 3. 頼む順

🔴 **§0a（先頭）が頼む順の単一真実源**（v3）。前の版の「優先 A / B」は各節の見出しに残るが、順は §0a が勝つ。

## 4. 配置

```
docs/81_CC_Order_Sheet.md          ← 本書（発注表の単一真実源・差し替えで更新）
docs/82_LB_Design.md                ← L-B 段 0 の設計案（本書 v2 の根拠）
tools/cc_kit_intake.py              ← 🔴 まだ tools/c2n/order_c2nc.md §3 を読む（切り替え = L-B 段 2・C-195）
tools/c2n/kit/cc_part_check.py      ← 当たりの 3 つの数（部品ごと・手続き / 資産）
tools/c2n/kit/cc_face_fit.py        ← 🔴 受け入れの物差し（機体の帯の面のずれ ±10cm・Ric 2026-11-12）
tools/look/lb0/intake0*.py          ← 置かれた 11 体の数（発注どおりの体積の割合）と対照
```

### 4b. 🔴 近い台地の境と回し方（v3・Ric 2026-11-13 = 「遠い / 近いの境は距離と見えで CC が決めて書く」）

**境 = 盤面の中心から 1,500m。**
- 近い側 = 設計の台地（`design_default.MESAS` = 5 種 × 鏡映 4 = **20 か所**・距離 520 / 640 / 980 / 1,250 / 1,420m・半径 52〜160m・頂の高さ +10〜+92m）。
  1 面の幅 40〜85m が、画面（1600 × 900・画角 80°）で **30〜150 画素の無地の平面**として写る = 手作りの多面体と読める（参照 `concept/ref/CORE_CONQUEST/lb2_near_mesa.png`）。霧の濃さは 3〜5 割で、面の向きの差がそのまま見える。
- 遠い側 = 山塊 R1（1,600〜2,200m）・R2（2,800〜3,600m）・R3（5,000〜6,500m）。1 面は 20 画素以下・霧が 5〜8 割 = 輪郭だけが残る → **手続き生成のまま**（発注しない）。
- 🔴 近い側に掛けていた「岩の層」の材（L-B 段 2 のビット 1024）は外した（批評 =「横縞の切り株」「走査線」）。資産が来るまで近い台地は無地の多面体のまま。

**🔴 v4（2026-11-15）= 組み込んで直した決まり**（下の 1〜6 は v3 の案・実際の規則は `cc_stage2.py` の台地の節 = 単一真実源）:
- 置いた資産 = MESA_01 × 8（M0・M2）・MESA_03 × 8（M3・M4）・MESA_04 × 4（M1）。向き 5 通り・一様の倍率 110〜410。表 = `tools/look/lc1/mesa_table.txt`。
- **設計の頂を先に守る**（1 回目 = 比の近い 2 つから選ぶだけの規則は、背の低い資産を背の高い台地へ当て、頂が 15〜18m 低い台地が 7 か所出た = いちばん近い台地が霧に沈んだ）。
  規則 = ① 倍率を「幅で決めた値 × 1.12」まで広げても頂に 3m 以上届かない資産は候補から外す ② 環（方位の順の 20 か所）の全体で「比の差 + 隣が同じ資産 10 点」を最小にする ③ 倍率 = 設計の半径 ±8%、頂に届かなければ届くまで（上限 × 1.12）。結果 = 頂の差 −1.2〜0.0m。
- 🔴 隣（方位の順）で同じ資産が 4 か所残る（M0 どうし・M2 どうし = 背の高い台地に届く資産が MESA_01 だけ）。向きは必ず変えてある（同じ向き 0）。**MESA_02（#45）が来れば替えられる。**
- 材 = 表の色相（類 RIDGE1）× テクスチャの輝度・輝度の振れ × 0.5（`cc_stage2.MESA_TEX_CONTRAST`）。軸ごとの倍率のままだと暗く青いテクスチャ（MESA_04 の平均 0.07, 0.08, 0.19）の横縞が濃い青の帯に出た（框 xrc・vA）。影は落とさない（前の手続きの台地と同じ）。
- 類 RIDGE1（遠い山塊 R1 + 手続きの台地）は 1 バイトも変えていない。資産を出す間は RIDGE1 を隠し、RIDGE1F（山塊 R1 だけ = RIDGE1 から台地の三角形 1,000 枚を除いた写し）を出す（`xgear.LB` のビット 8192）。
- 岩塔・尖岩（下の 5）と滝の置き直し（下の 6）はまだ = #45〜#47 待ち。

**回し方（20 か所を使い回しに見せない・`tools/c2n/kit/cc_stage2.py` に足す規則）**
1. 置く資産 = 台地 3 種（MESA_01・03・04）。設計の台地の幅 ÷ 高さ（雲海の上の高さで 1.5〜2.1）に近い資産を 2 つ候補にし、**隣り合う台地（方位の順）で同じ資産を続けない**。
2. 向き = 5 通り（0°・73°・151°・212°・287°）を「台地の番号 × 2 + 象限 × 3」で回す。資産は「どの側から見ても輪郭が違う」発注（回転対称にしない）= 同じ資産でも向きで別の岩に見える。
3. 大きさ = 一様の倍率だけ（設計の半径に合わせ ±8%）。引き伸ばさない。
4. 🔴 **青と赤の鏡映の対（y → −y）で同じ資産・同じ向きにしない**（台地は当たりも射線も無い飾り = docs/82 F11 = 鏡映でなくてよい）。
5. 台地 1 か所に、岩塔（MESA_02）か尖岩（SPIRE_ROCK_01・02）を 0〜2 本添える（盤面と反対の側・半径の 0.9〜1.3 倍の所）= 輪郭をさらに崩す。
6. 滝（今の半透明の霞の筋）は、資産の切れ込み（#58 の涸れた滝の溝）に合わせて置き直す。合わなければ外す。
