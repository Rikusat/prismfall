# docs/94 — UI の発注表(CORE CONQUEST・GPT Image など画像 AI で作る部品)

- 起案: 設計ディレクター(2026-11-22)/ 依頼: Ric「今後、GPT Image などで UI コンポーネントを作成予定です。UI のオーダーシートを作成してください。」
- 使う所: P2(docs/93)。組むのは CC(UMG + UI のマテリアル)。デザインの言葉 = docs/92。様式の目標 = Ric の目標の画像(docs/80 §13.15・置き場は §0)。
- 🔴 写さない線(docs/87 §4): 商用タイトルの HUD の形・印・配色を写さない。お手本は Ric 自身の目標の画像だけ。

## 0. 作る前に(全部に共通)

1. **目標の画像を置く**: Ric の目標の画像(紫の結晶と橋の HUD の絵)を `concept/ref/CORE_CONQUEST/hud_goal_ref.png` に置く。生成のときの参照画像にも使う。
2. **まず「様式の見本」を 1 枚作る(U00)**。気に入った 1 枚を、以後の全部の生成に参照画像として添える。これで部品どうしの見た目が揃う。
3. **絵に文字と数字を入れない**。字・数字・キーの文字(Q・E・F)は UMG が Noto Sans JP で描く(AI の字は崩れる・後で言葉を変えられる)。
4. **背景は透過**(透過 PNG)。透過にできないときは真っ黒の単色の背景で作る(CC が抜く)。
5. **光る線・ゲージの満ち引き・ぼかしのガラスの板は頼まない**。これらは UMG のマテリアルで作る方が軽く、きれいで、動かせる。画像 AI に頼むのは「絵」(アイコン・紋章・飾りのある枠)だけ。
6. 置き場(新設): `assets/ui/core_conquest/<群>/`(群 = style・icon_skill・icon_role・icon_status・frame・map・misc)。ファイル名は下の表の ID(例: `U21_skill_assault_q.png`)。置いたら CC が受け入れ(大きさ・透過・欠け)を確かめる。
7. 大きさ: アイコンと紋章は正方形で作る(1024×1024 で作り、CC が縮める)。枠は横長(1536×1024)。

## 1. 様式の言葉(全部のプロンプトの頭に付ける)

```
Game UI asset for a sci-fi crystal-world arena shooter. Style: faceted crystal and prism motifs, dark navy-indigo translucent glass, thin luminous edge lines, chamfered (angled-cut) corners, subtle inner glow, clean vector-like shapes with soft bloom. Palette: deep indigo base, cyan for allies, magenta-red for enemies, violet crystal accents, white highlights. Crisp silhouette readable at small size. No text, no letters, no numbers, no logos, no watermark. Transparent background. Centered, isolated single element.
```

チームの色を持たない部品(スキル・状態)は「cyan and violet」で作る(チームの色は CC がマテリアルで替える)。

## 2. 部品の表

### 2.1 様式の見本

| ID | 物 | 後ろに足す言葉 |
|---|---|---|
| U00 | 様式の見本(1 枚に並べた見本の板) | `A UI style sheet board: one skill icon in a chamfered crystal frame, one role emblem, one status icon, one small panel corner ornament, one minimap frame corner, arranged on a dark background with spacing.`(この 1 枚だけは背景つきでよい) |

### 2.2 ロールの紋章(5)

| ID | ロール | 後ろに足す言葉 |
|---|---|---|
| U11 | アサルト | `Role emblem: aggressive spearhead / arrowhead crystal shape, forward-pointing, sharp.` |
| U12 | ディフェンダー | `Role emblem: shield made of interlocking hexagonal crystal plates.` |
| U13 | サポート | `Role emblem: two crystal shards forming a cross with a soft healing pulse ring.` |
| U14 | オペレーター | `Role emblem: eye-like radar lens inside a hexagon with orbiting satellite dot.` |
| U15 | ジャマー | `Role emblem: a crystal silhouette split into an offset double image, signal-noise fragments.` |

### 2.3 スキルのアイコン(15 + 特性 5)

アサルトの 3 つは名前が分かっているので先に書く。残りは **CC が docs/89 §4 の表から「名前・何をする技か・絵の言葉」を §2.3 に書き足す**(P0 で)。全部、同じ形の枠の中に絵を入れる。

| ID | ロール・キー | 技 | 後ろに足す言葉 |
|---|---|---|---|
| U21 | アサルト Q | ブレードラッシュ | `Skill icon: a crystal blade slashing forward with a speed streak.` |
| U22 | アサルト E | アーマーブレイク | `Skill icon: a crystal armor plate cracking apart into shards.` |
| U23 | アサルト F | ゲートインパクト | `Skill icon: a heavy crystal ram bursting through a gate with a shockwave ring.` |
| U24〜U35 | ディフェンダー・サポート・オペレーター・ジャマーの Q / E / F | CC が書き足す | CC が書き足す |
| U36〜U40 | 特性 5(例: オペレーターの飛行) | CC が書き足す | CC が書き足す |

### 2.4 状態のアイコン(4)

| ID | 状態 | 後ろに足す言葉 |
|---|---|---|
| U41 | 麻痺 | `Status icon: crystal lightning bolt frozen mid-strike, small and bold.` |
| U42 | 減速 | `Status icon: downward chevrons sinking into a crystal slab.` |
| U43 | 封印 | `Status icon: a padlock formed from crystal rings with a broken signal wave.` |
| U44 | 破甲 | `Status icon: a cracked shield fragment with shards flying off.` |

### 2.5 枠と板(飾りの部分だけ・中身は空)

| ID | 物 | 後ろに足す言葉 |
|---|---|---|
| U51 | スキルの枠 | `Empty square skill slot frame with chamfered corners and crystal corner ornaments, hollow center.` |
| U52 | 自機の板の飾り(左下) | `Empty wide HUD panel frame, chamfered left-bottom design, ornament only on edges, hollow transparent center, designed for 9-slice scaling.` |
| U53 | 上の得点の板の飾り | `Empty horizontal scoreboard frame, center emblem slot, symmetric wings for left and right team areas, hollow center, 9-slice friendly.` |
| U54 | 味方の一覧の札 | `Empty small horizontal name-card frame with a square portrait slot on the left, hollow center, 9-slice friendly.` |
| U55 | 警告の帯 | `Empty warning banner frame with angled ends and hazard crystal accents, hollow center.` |

### 2.6 地図と印

| ID | 物 | 後ろに足す言葉 |
|---|---|---|
| U61 | 地図の枠 | `Empty octagonal minimap frame with crystal ornaments and a north tick mark, hollow transparent center.` |
| U62 | コアの印 | `Map marker: a crystal core diamond with orbit ring.` |
| U63 | サブ拠点の印 | `Map marker: a small crystal tree symbol on a pedestal.` |
| U64 | 自機の印 | `Map marker: sharp arrowhead pointer showing heading.` |
| U65 | 撃破の印 | `Kill marker: a crystal shattering into a starburst of shards.` |

### 2.7 画面(タイトル・ロール選択・リザルト)

| ID | 物 | 後ろに足す言葉 |
|---|---|---|
| U71 | ロール選択の札の枠 | `Empty tall card frame for a character select screen, crystal ornaments at top and bottom, hollow center.`(縦長 1024×1536) |
| U72 | 勝ちの帯 | `Victory banner ornament, crystal wings radiating light, no text.` |
| U73 | 負けの帯 | `Defeat banner ornament, cracked dim crystal wings, no text.` |
| U74 | タイトルの飾り | 🔴 ロゴの扱いは Ric が決める(今回は作らない) |

## 3. 受け入れ(CC)

- 透過・欠け・大きさ・余白を確かめ、UMG に組む。光・ゲージ・ぼかしの板はマテリアル。
- 批評の流れ(docs/93 §3 と同じ)で採点し、届かない部品は「作り直しの言葉」を §2 の表に書き足して Ric に返す。
- 軽さ: テクスチャの大きさと数を報告(docs/93 §4)。
