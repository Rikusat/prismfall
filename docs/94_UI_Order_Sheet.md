# docs/94 — UI の発注表(CORE CONQUEST・GPT Image など画像 AI で作る部品)

- 起案: 設計ディレクター(2026-11-22)/ 依頼: Ric「今後、GPT Image などで UI コンポーネントを作成予定です。UI のオーダーシートを作成してください。」
- 使う所: P2(docs/93)。組むのは CC(UMG + UI のマテリアル)。デザインの言葉 = docs/92。様式の目標 = Ric の目標の画像(docs/80 §13.15・置き場は §0)。
- 🔴 写さない線(docs/87 §4): 商用タイトルの HUD の形・印・配色を写さない。お手本は Ric 自身の目標の画像だけ。

## 0. 作る前に(全部に共通)

1. **目標の画像を置く**: Ric の目標の画像(紫の結晶と橋の HUD の絵)を `concept/ref/CORE_CONQUEST/hud_goal_ref.png` に置く。生成のときの参照画像にも使う。
2. **まず「様式の見本」を 1 枚作る(U00)**。気に入った 1 枚を、以後の全部の生成に参照画像として添える。これで部品どうしの見た目が揃う。
3. **絵に文字と数字を入れない**。字・数字・キーの文字(Q・E・F)は UMG が描く(AI の字は崩れる・後で言葉を変えられる)。書体は CC が選ぶ(今 = 書体 A = Tomorrow + M PLUS 1p・Ric 2026-11-24「視認性が良い・前よりマシ」= お手本に寄せた書体を CC が探し続ける)。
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

- 🔴 Ric 2026-11-24: 批評役の「5 つの紋章が同じ青い丸に見える」を Ric も確認 → **紋章は §2.9 の「機体のデフォルメ」(U91〜U95)に替える**。U11〜U15 は資産として残す(消さない)。

| ID | ロール | 後ろに足す言葉 |
|---|---|---|
| U11 | アサルト | `Role emblem: aggressive spearhead / arrowhead crystal shape, forward-pointing, sharp.` |
| U12 | ディフェンダー | `Role emblem: shield made of interlocking hexagonal crystal plates.` |
| U13 | サポート | `Role emblem: two crystal shards forming a cross with a soft healing pulse ring.` |
| U14 | オペレーター | `Role emblem: eye-like radar lens inside a hexagon with orbiting satellite dot.` |
| U15 | ジャマー | `Role emblem: a crystal silhouette split into an offset double image, signal-noise fragments.` |

### 2.3 スキルのアイコン(15 + 特性 5)

- 🔴 Ric 2026-11-23: **サポート(U27〜U29)から先のスキルの絵は、題材を結晶から「機体と光と技術」に替えて作った**(ディフェンダーまではコアの守りなので結晶の意匠)。

アサルトの 3 つは名前が分かっているので先に書く。残りは **CC が docs/89 §4 の表から「名前・何をする技か・絵の言葉」を §2.3 に書き足す**(P0 で)。全部、同じ形の枠の中に絵を入れる。

| ID | ロール・キー | 技 | 後ろに足す言葉 |
|---|---|---|---|
| U21 | アサルト Q | ブレードラッシュ | `Skill icon: a crystal blade slashing forward with a speed streak.` |
| U22 | アサルト E | アーマーブレイク | `Skill icon: a crystal armor plate cracking apart into shards.` |
| U23 | アサルト F | ゲートインパクト | `Skill icon: a heavy crystal ram bursting through a gate with a shockwave ring.` |
| U24 | ディフェンダー Q | 結晶の壁(照準の先に幅 14 m の壁を生やす。機体も弾も通さない・8 秒で崩れる) | `Skill icon: a wide wall of five crystal slabs erupting upward from the ground, blocking a path.` |
| U25 | ディフェンダー E | 結晶の天蓋(自分の周りに半球を 5 秒。外からの敵の弾だけ止める) | `Skill icon: a half-dome built from hexagonal crystal facets sheltering a small shape, tiny shards glancing off its surface.` |
| U26 | ディフェンダー F | アンカーフィールド(周りの敵を 6 秒 減速させ、ブーストを封じる = 逃がさない) | `Skill icon: a heavy crystal spike driven into the ground, a ground ring around it with inward-pointing barbs pinning the area down.` |
| U27 | サポート Q | リペアビーム(味方 1 機に繋がって回復し続ける。照準を外しても繋がったまま) | `Skill icon: a curved ribbon of light arcing from one crystal to another, a small plus-shaped shard at the far end. Green accent.` |
| U28 | サポート E | スタンビーム(敵 1 機に当て続けると減速 → 麻痺。照準を合わせ続ける) | `Skill icon: a thin straight beam striking a crystal that has frozen rigid, jagged zigzag sparks at the hit point. Amber-white accent.` |
| U29 | サポート F | リカバリーフィールド(床の区画の中の味方を 8 秒 回復する) | `Skill icon: a ground ring with soft pulses rising inside it and a plus-shaped crystal at the center. Green accent.` |
| U30 | オペレーター Q | リコンスキャン(周り 70 m の敵を 5 秒、味方全員に見せる) | `Skill icon: concentric radar arcs sweeping outward from a central crystal lens, revealing small diamond blips.` |
| U31 | オペレーター E | 追尾ドローン(敵を追って張り付き、位置を見せ続けて削る) | `Skill icon: a small arrow-shaped crystal drone with a curved pursuit trail closing on a diamond target.` |
| U32 | オペレーター F | サテライトレイ(床の 1 点を指す → 前触れの後に空から 1 発。終盤は 2 発) | `Skill icon: a vertical blade of light from above striking a ground target ring, shards bursting at the impact point.` |
| U33 | ジャマー Q | 影分身(自分と同じ姿の分身を 2 体出す。撃った敵に印が付く) | `Skill icon: one crystal silhouette splitting into two identical offset copies moving apart.` |
| U34 | ジャマー E | ジャミングパルス(周りの敵を 3 秒「封印」= スキルが使えない) | `Skill icon: a jagged pulse ring expanding outward from a crystal, snapping a signal wave line into fragments. Violet accent.` |
| U35 | ジャマー F | ミラージュ(近くの味方全員に分身 1 体ずつ + 速さ) | `Skill icon: three crystal silhouettes in a row, each casting a faint shifted duplicate, a shimmering refraction arc above them.` |
| U36 | アサルトの特性 | 追い風(撃破かアシストで Q の再使用が半分) | `Trait icon: three swept-back speed chevrons behind a small crystal spearhead.` |
| U37 | ディフェンダーの特性 | 守りの構え(自チームが持つコアの中で受けるダメージ −15%) | `Trait icon: a small shield planted firmly on a crystal base ring, braced and steady.` |
| U38 | サポートの特性 | 自己修復(5 秒 被弾が無ければ自分が回復) | `Trait icon: a cracked crystal knitting itself back together, a thin seam of light closing. Green accent.` |
| U39 | オペレーターの特性 | 終盤の過負荷(5:00 から主射撃 +40%) | `Trait icon: a crystal core overcharging, energy arcs breaking out past its frame.` |
| U40 | ジャマーの特性 | 薄い影(スキャンと印で見られる時間が半分) | `Trait icon: a crystal silhouette dissolving into thin horizontal slices, half faded.` |
| U46 | オペレーター 右クリック | 飛行(床から 12 m まで浮く。道の間の空洞を越えられる・EN を使う) | `Skill icon: a winged crystal craft lifting off above a ground ring, two upward thrust streaks beneath it.` |

- 🔴 CC の書き足し(2026-11-22・P0): 名前と中身は docs/89 §4(§13 の上書きを含む)とコードの文字列(`XGearCCSkills.cpp`・`XGearCCFlow.cpp` の `GTrait`)に合わせた。
- 飛行は特性ではなく「右クリックの操作」(HUD に計器が出る)= 特性 5 とは別に 1 枚要る。番号は状態(U41〜U44)とぶつからないよう **U46** にした。合計 = スキル 15 + 特性 5 + 飛行 1 = **21 枚**。
- 色の添え書き(Green / Amber-white / Violet accent)は docs/92 §2 の色の表のとおり(回復 = 緑・麻痺 = 琥珀・封印 = 紫)。添え書きの無い物は §1 の「cyan and violet」。
- 絵に入れない物: 敵味方の色(CC がマテリアルで替える)・残り秒・キーの字・「使える」の光(UMG の側)。

### 2.4 状態のアイコン(4)

| ID | 状態 | 後ろに足す言葉 |
|---|---|---|
| U41 | 麻痺 | `Status icon: crystal lightning bolt frozen mid-strike, small and bold.` |
| U42 | 減速 | `Status icon: downward chevrons sinking into a crystal slab.` |
| U43 | 封印 | `Status icon: a padlock formed from crystal rings with a broken signal wave.` |
| U44 | 破甲 | `Status icon: a cracked shield fragment with shards flying off.` |
| U45 | 見られている(印)(Ric 2026-11-23・会話で足した 1 枚)| `Status icon: an open crystal eye with a targeting reticle overlaid, small and bold.`(色 = cyan と violet・赤なし。U41〜U44 と同じ様式)。意味 = **自分の機体の位置が相手に見られている間**に出す: 影分身を撃って印が付いたとき(docs/89 の「撃った敵に印」)・オペレーターのリコンスキャンに入っているとき・追尾ドローンに張り付かれているとき。出すか・場所・時間 = CC の推し(自分が見られている事実は自分にだけ届けてよい・ジャマーの特性「薄い影」と矛盾しない出し方) |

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

### 2.8 ガラスの板（β P2・Ric 2026-11-24 の追記「お手本の配置に寄せる」の 3 = GPT Image の発注・Ric が作る）

CC の判定（並べた画 `assets/preview/CC/P2_10_*`・`P2_11_*`・**`P2_14`**）: **UE の作りで届いた** = 後ろのぼかし（Slate・+0.16 ms）・半透明・細い縁・角の丸い四角と八角の形・チームの色の板 + **UI の材の試し（切り子の板の材を重ねた）で角を対角に落とした形と縁の線**。**今の材では届かない** = 縁の光のにじみ（お手本は縁が光って板へ溶ける）・板の中のグラデーション（上が明るい・下が暗い）・片側だけの斜めの端と六角の端・中の反射の筋。→ どちらかを Ric が選ぶ: ① CC が新しいガラスの材（グラデーション + 縁のにじみ + 片側の斜め）を作る（未試行）/ ② 下の部品を GPT Image で作り、CC は「ぼかし（UE）の上にこの絵を 9 スライスで重ねる」。
- 色: チームの色を持つ板（U81）は**白〜水色の光の 1 枚**で作る（CC が材でチームの色へ付け替える = 左右の反転も CC）。ほかは cyan and violet。
- 中: 板の中は**半透明の暗い藍**（後ろのぼかしが透けて見える濃さ = 不透明にしない）。字・数字・印は入れない（CC が描く）。
- 大きさは下の px で（受け入れの道具 `tools/ui/xgear_ui_accept.py` が測る）。置き場 = `assets/ui/core_conquest/frame/`（名前は ID で始める）。

| ID | 物 | 大きさ（px）| 9 スライスの余白（左・上・右・下 = 幅と高さに対する割合）| 後ろに足す言葉 |
|---|---|---|---|---|
| U81 | 得点の帯の板（片方・右の端が斜め）| 1024 × 128 | 0.10・0.50・0.22・0.50 | `Semi-transparent dark glass score banner plate, long horizontal shape with one slanted (angled) right end, thin luminous edge line with soft glow, faint top highlight gradient, neutral white-cyan glow (recolored in engine), empty center, 9-slice friendly, transparent background.` |
| U82 | 時計の板（帯の真ん中）| 256 × 128 | 0.25・0.50・0.25・0.50 | `Small dark glass clock plate, short rounded-rectangle with chamfered lower corners, thin white edge line, subtle inner glow, empty center, transparent background.` |
| U83 | コアの見出しの板（両端が六角）| 1024 × 128 | 0.12・0.50・0.12・0.50 | `Semi-transparent dark glass title plate with hexagonal (pointed) left and right ends, thin cyan-violet luminous edge, faint inner gradient, empty center, 9-slice friendly, transparent background.` |
| U84 | コアの制圧の棒の板（長い・両端が六角）| 1536 × 128 | 0.08・0.50・0.08・0.50 | `Long thin dark glass gauge plate with hexagonal pointed ends, thin luminous edge line, recessed darker groove along the center for a progress bar, empty, 9-slice friendly, transparent background.` |
| U85 | 味方の一覧の 1 行（左に顔の窓）| 768 × 192 | 0.30・0.50・0.08・0.50 | `Slim dark glass roster row plate with a square portrait window on the left, thin luminous edge lines, faint gradient, empty, 9-slice friendly, transparent background.` |
| U86 | 自機の板（左上に役の札・左に顔の窓・右の端が斜め）| 1536 × 768 | 0.30・0.40・0.12・0.20 | `Wide dark glass player status panel, small tab on the top-left edge, square portrait window on the left, slanted right end, thin luminous edge lines with soft glow, faint gradient, empty, 9-slice friendly, transparent background.` |
| U87 | 地図の板（八角・縁が 2 本）| 1024 × 1024 | 0.25・0.25・0.25・0.25 | `Octagonal dark glass minimap plate, double thin luminous edge lines (outer bright, inner faint), subtle inner glow toward the edges, empty transparent-dark center, transparent background.` |
| U88 | キーの小札 | 128 × 128 | 0.30・0.30・0.30・0.30 | `Tiny dark glass key-cap plate, chamfered corners, thin luminous edge, empty center, transparent background.` |
| U89 | 円の板（右の円 = 奥の手の溜まり）| 512 × 512 | （伸ばさない）| `Circular dark glass gauge plate with a thin outer ring groove and small tick marks around it, empty center, transparent background.` |

- 🔴 U51（スキルの枠）を Ric がお手本のような細い線の枠に作り直す時: **線は途切れずに閉じる**（中抜きの穴を `tools/ui/xgear_ui_prep.py` が機械で測る = 測れないと材を作れない）・正方形・中は空。差し替えは `assets/ui/core_conquest/frame/U51_*.png` の 1 枚だけ = 絵・暗い板・再使用の扇・「使える」の光は材（`M_CC_UI_Skill`）の別の層のまま付いてくる（穴の大きさは絵から測り直す）。お手本の枠は横長（0.058 W × 0.080 H）= 横長にするなら「横長の絵 + 9 スライス」へ作りを替える（CC が受ける）。

### 2.8 の追記(ディレクター・2026-11-24)

- 🔴 Ric の判定: ガラスの板は **すぐ GPT Image で作る**(① の材の試しはしない)。Ric が U81〜U89 を作る。
- GPT Image の画の形は 1:1・3:2・2:3 しか選べない。U81・U83・U84 のような細長い板(8:1〜12:1)は、**3:2 の横長の画の真ん中に、上下に広い余白を取って板を 1 本描かせる**。CC が切り出して表の大きさに合わせる。
- 生成のプロンプト = Ric の手元の `UI_GPT_Image_Prompts.md`(添える画像 = hud_goal_ref.png と U00)。

### 2.8 の追記 2 = できたガラスの板と組み方(Ric 合格 2026-11-25・置き場 `frame/new_frame/`)

| ID | ファイル | 中身 | ディレクターが今の画面に当てて見た事 |
|---|---|---|---|
| U81 | `U81_glass_scoreheader.png` | **得点の帯 + 時計を 1 枚にした物**(Ric「リファレンスの様な形に」)= 真ん中の暗い時計の板・左の青の帯・右の赤の帯(下の縁が一段下がる・時計に近い所ほどチームの色が強い)。**U82 を兼ねる**(U82 は作らない・前の U81 は使わない)| 時計の字が真ん中の板に、点数が色の部分に収まる。色は絵に入っている(左右の反転・付け替えは要らない)|
| U83 | `U83_glass_coretitle.png` | コアの見出し(両端が尖る)= 1・コア・2 の印を並べる | 3 つの印が余裕を持って入る |
| U84 | `U84_glass_coregauge.png` | 制圧の棒(両端が尖る・中に溝)= **A 版**(1 文を足した B 版は溝が細いので不採用)| 溝が進みの棒の通り道。「0%」を溝の端に乗せるか板の外に出すかは組んだ画で Ric の目 |
| U85 | `U85_glass_rosterrow.png` | 味方の一覧の 1 行(左に角を落とした四角い窓・両端が尖る)| 窓に役の印、残りに名前と体力の棒 |
| U86 | `U86_glass_playerpanel.png` | 左下の自機の板(左上の札・左の窓・右の端が斜め)| 窓に役の印・右に数字と棒 3 本。札の中に何を置くかは組んだ画で Ric の目 |
| U87 | `U87_glass_minimap.png` | 地図の八角(縁 2 本)| 横が縦より 4% 広い = 正方形に合わせる |
| U88 | `U88_glass_keycap.png` | キーの小札 | 板の周りに不透明度 2/255 以下の薄い点が残る = 切り捨てる |
| U89 | `U89_glass_ringgauge.png` | 右の円(奥の手の溜まり・目盛り 12)| **真ん中が完全に抜けている** = 暗いガラスの円を材で敷く(明るい床の上で「3%」が読めない)|
| U72 | `U72_glass_victory.png` | 決着の帯・勝ち(両端が尖る + 光の翼)| 前の U72(misc/)の代わり |
| U73 | `U73_glass_defeat.png` | 決着の帯・負け(同じ形・砕けた破片・ひび・沈んだ色)| 前の U73 の代わり |

🔴 Ric の判定(2026-11-25・docs/78 §5z): 見え 6 = 「100 点中 150 点」。板の中の濃さ = **0.70**(下の 1 の「60% 前後の透け」はディレクターの書き方の誤り = 当てた画は不透明度 0.6)。書体 = 得点・時計・上の大きな数字・決着の点数は Kanit / 体力とスキルのあたり・名前・距離・日本語・メニューは IBM Plex(Sans Condensed + Sans JP)。

🔴 組み方の決まり(全部の板に共通):
1. **板の中がほぼ不透明**(GPT Image が不透明に塗った)= CC が材で、縁と光は明るいまま、**中だけを 60% 前後の透け具合**にする(後ろのぼかしが透ける)。最後の値は組んだ画で Ric の目。
2. **黒い背景の上に見えた周りの柔らかい光は、透明として保存されている**(その画素は不透明度 0)= 画面では消える。光が要る所は材で足す。
3. **上下の辺の真ん中の光の点と、尖った端は伸ばさない**(9 スライスで真ん中を伸ばすと光の点が線になる)= 端・光の点・その間の 5 つに分け、間だけを伸ばす。味方の一覧のように縦に並ぶ物は光の点を弱める。
4. **はみ出しと要らない光の監査**(Ric 2026-11-25): 部品ごとに、決めた形の外に描かれた物(不透明度が残る画素・白い縁・光のにじみ・絵の板の角の筋)が無いかを、画素で測る(ログでなく)。🔴 今ある例 = `P6_5_flow_3_match` のスキルの枠の周りの白い帯。
5. 細長い板は 3:2 の画の真ん中に描かれている = 切り出してから表の大きさに合わせる。

### 2.9 機体のデフォルメ(役の印・Ric 2026-11-24)

- Ric の判定: 紋章(U11〜U15)は小さくすると同じ青い丸に見える → **Ric が各ロールの機体をデフォルメした絵を GPT Image で作り、役の印にする**。
- 使う所(CC の推し・決めて報告): 味方の一覧の顔の窓・自機の板の顔の窓・名札の横の役の印・撃破の流れ・ロール選択。
- 作り方: その機体の見本の画(Ric の手元の生成元の画、または確認部屋で撮った機体の画)を添える。形は機体の特徴(翼の数・前の形・色)を大げさに残して、32 px でもロールが分かる太い輪郭にする。
- 色: 機体そのものの色を残す(赤は使わない)。チームの色は CC が後ろの輪や縁で付ける。
- 大きさ: 1:1・透過・1 体だけ・斜め前から(3/4)。

| ID | ロール | 機体 | 添える画像 |
|---|---|---|---|
| U91 | アサルト | ASSAULT の機体 | アサルトの機体の画 |
| U92 | ディフェンダー | DEFENDER_01 | ディフェンダーの機体の画 |
| U93 | サポート | SUPPORT_01 | サポートの機体の画 |
| U94 | オペレーター | OPERATOR_01 | オペレーターの機体の画(concept/ref/CORE_CONQUEST/operator_ref.png でもよい) |
| U95 | ジャマー | JAMMER_01 | ジャマーの機体の画 |

置き場 = `assets/ui/core_conquest/icon_role/`(名前は ID で始める = 例 `U91_role_assault_chibi.png`)。

### 2.10 新しいスキルのアイコン(Ric 2026-11-24・docs/78 §5t)

右クリックのアビリティ(5 ロール分)とジャマーの奥の手の作り替えに合わせた物。Ric が作る(プロンプト = 手元の `UI_GPT_Image_Prompts.md` の会話で渡した版)。

| ID | 物 |
|---|---|
| U35(作り直し)| ジャマー F = ミラージュ(作り替え後: 本体の分身 6 体 + 本体が加速して透明)|
| U46(作り直し)| オペレーター 右クリック = 飛行(結晶でなく機体と推進)|
| U47 | アサルト 右クリック = スコープ(主観視点・狙いやすさ)|
| U48 | ディフェンダー 右クリック = エイムの方向の小さなバリア(結晶の意匠)|
| U49 | サポート 右クリック = マジックディメンション(追い風の道)|
| U50 | ジャマー 右クリック = 透明化 |

- U51(スキルの枠)= 🔴 **案 C に決定**(Ric 2026-11-24): 暗い太いガラスの帯 + 内側に細い光の線(角に沿ってなめらかに曲がる)・上下の辺の真ん中に光の点・結晶の飾りは角の小さな光の筋だけ。重厚感があり、おとなしい。内側の線は右クリックの印と同じ細さ。前の太い結晶の枠と細い線の版は別名で残す(資産は消さない)→ 🔴 2026-11-25 に撤廃(docs/78 §5y)。今の U51 = `frame/new_frame/U51_frame_skill_new.png`。
- 🔴 スキルの絵と右クリックの印の組み方(ディレクター・Ric 了承): 絵ごとに描かれた背景の板(角の切り方が大きい・縁に結晶の光の筋)が枠とずれるので、**絵は U51 の内側の形(角を落とした四角)で切り抜き、下に暗い藍色の板を 1 枚敷く**(UE の材のマスク・作り直し不要)。
- 🔴 右クリックの印の様式(Ric 2026-11-24): **機体を描かない・線と光だけの記号 1 つ**。土台 = **上下が平らで左右がとがった 6 角形**(CC が仮に入れた印の形)を **6 本の直線に分け、角ごとに小さな継ぎ目(隙間)**を入れる。ディフェンダー = 中が空の継ぎ目の 6 角形(決定)。アサルト = 継ぎ目の円(4 本の弧)+ 隙間に短い十字 + 真ん中の点(作り直し中・前のスコープは情報が多い)。サポート・オペレーター・ジャマー = 継ぎ目の 6 角形の中に単純な記号 1 つ。既存のスキルと並べても情報量が増えない作り。
- 🔴 右クリックの印の追記(Ric 2026-11-24・上の行を改める): 5 つとも絵ができた(サポート = 継ぎ目の 6 角形の中に奥へ続く道と矢じり / オペレーター = **6 角形なし**で大きな翼 3 枚重ね + 下に点線(地面から浮く)/ ジャマー = **6 角形なし**で斜線の入った目・右側が点に崩れて消える / アサルト = スコープ)。オペレーターは最初の版が「サポートに似る」(上向きの矢じり)で作り直し → 矢じりは禁止。「6 角形は不要。空いた所を大きく使う」(Ric)。
  - 組み方 = **案 A**(Ric 2026-11-24): 絵を U51 の内側いっぱいに入れる(翼の先が内側の線に触れる大きさまで)。縮めて二重の枠に見せない。
  - 作り直し(Ric 2026-11-24): **アサルト = 他より印が小さい → 大きくする / ディフェンダー = 単純すぎる → 継ぎ目の 6 角形はそのまま、中に薄い膜と粗い 6 角形の網目を入れる**(前の版は網目が細かすぎて外した = 今回は粗く・薄く)。→ 2 つとも作り直して合格の見込み(並べた画で確認)。
  - サポートも **6 角形を外す**(Ric 2026-11-24「以前に撤廃した意匠」): 奥へすぼまる道と大小の矢じりは残し、板いっぱいに広げる + 道の両側に追い風の細い流線。Ric「素晴らしい出来」。
  - 🔴 完成の見本(Ric 2026-11-24「素晴らしい」): `concept/ref/CORE_CONQUEST/RMB_in_U51C_A4.png` = 5 つ(左からアサルト・ディフェンダー・サポート・オペレーター・ジャマー)を U51 案 C の枠に組み方 A で入れた画(上 300 px・下 48 px を 3 倍)。CC は組んだ後、同じ並べ方で撮って、この見本と見比べる。
  - 🔴 置き場と名前(Ric 2026-11-24): 既存の絵と混ざらないよう **`assets/ui/core_conquest/icon_skill/new/`** に置く。名前 = `U46_rmb_operator_flight.png` / `U47_rmb_assault_scope.png` / `U48_rmb_defender_barrier.png` / `U49_rmb_support_lane.png` / `U50_rmb_jammer_cloak.png`(番号は上の表のとおり U46〜U50 に決まり。下の「番号の注意」は済み)。受け入れの道具が `new/` を見ないなら CC が道具を直す(絵は動かさない)。
  - 🔴 まとめ: 6 角形を使うのは**ディフェンダーだけ**(バリアの形そのもの)。ほかの 4 つは板の上に印 1 つを大きく描く。
  - 🔴 置き場の訂正(Ric 2026-11-24): 右クリックの絵は `new/` でなく **`icon_skill/new_ability/`**。ディフェンダー U48 は大きさをアサルトに揃えた版(6 角形の上下の辺 = スコープの円の上端と下端)。見本は `RMB_in_U51C_A4.png`。
- 🔴 置き場のまとめ(Ric 2026-11-25): スキル U21〜U35 = `icon_skill/` 直下 / 右クリック U46〜U50 = `icon_skill/new_ability/` / 特性 U36〜U40 = **`trait/`**(新しいフォルダ・U37 は作り直した版)/ スキルの枠 U51 = `frame/new_frame/U51_frame_skill_new.png` / ガラスの板 = `frame/new_frame/` / 置き場の表(画像付き・CC の参照用)= `style/UI_placement_sheet.png`。
- 🔴 番号の注意(済み): Ric の手元では右クリックの印を **U36〜U40**(アサルト・ディフェンダー・サポート・オペレーター・ジャマーの順)の番号で作っている可能性がある(表の U36〜U40 = 特性・U46〜U50 = 右クリック)。受け入れのとき CC は絵の中身で見分け、番号の対応を Ric に確かめて表を直す。

### 2.11 体験版の前の画面の部品(タイトル → 試合の前・Ric 2026-12-01)

- 起こり: Ric「今回は体験版の作成なので、体験版用の UI 用の参照画像としてこの 4 枚を使ってください。…UI パーツ全てを書き出してフォルダにまとめてください。」
- 参照の 4 枚 = ① タイトル ② 練習(bot 戦)の設定 ③ ロール選択 ④ ローディング(顔合わせ)。生成 = ディレクターが ChatGPT(GPT Image)で 14 回(2026-12-01)・切り出しと透過の監査もディレクター。🔴 **v2**(Ric「配置する前に監査確認してください。違う意匠があれば再作成してください」)= 参照の 4 枚を拡大して形を突き合わせ、違った 8 種(U111・U112・U113・U121・U123・U141・U143・アイコン 12 個)を作り直し + 足りなかった 2 種を足した(下の表の「v2」)。
- 置き場 = `assets/ui/core_conquest/front/`(新しい群 = CC が受け入れの道具 `xgear_ui_accept.py` に足す)。届け物 = `XGEAR_UI_front_parts_v2.zip`(前の `XGEAR_UI_front_parts.zip` は捨てる)(`front/` 36 個・`_raw/` 生成の元の画 13 枚・`UI_front_contact_sheet.png`・この表)。
- 共通: 背景は透過(外の靄なし)・字と数字は絵に入れない(ロゴだけ例外)= 字は UMG(書体 = docs/94 §2.8 の追記 2: 数字は Kanit・日本語は IBM Plex Sans JP)。光るゲージの満ち・ぼかし・回転は材と UMG。チームの色は材で塗り替える(青の絵を赤へ)。

| ID | ファイル | 物 | 使う画面 | 大きさ(px)| メモ |
|---|---|---|---|---|---|
| U101 | U101_logo_xgear_title.png | 大きなロゴ(X-GEAR + CORE CONQUEST の板 + 菱形)| ① | 1528×480 | ロゴの字は絵のまま |
| U102 | U102_logo_xgear_small.png | 小さなロゴ(X-GEAR の字だけ)| ②③④ 左上 | 592×176 | 「/ コアコンクエスト」は UMG の字 |
| U103 | U103_mark_vs.png | VS の印 | ④ | 836×476 | |
| U111 | U111_button_option_normal.png | 選択肢の札(ふだん)= 左上を小さく落とし右下を長く斜めに切った板 | ② | 704×188 | v2(前は平行四辺形 = 参照と違う)・9 スライス |
| U112 | U112_button_option_selected.png | 選択肢の札(選んだ)= 同じ形の水色 | ② | 708×188 | v2(前は右端に菱形 = メインメニューの形が混ざった)・敵の側は材で赤へ |
| U113 | U113_button_primary.png | 大きな決めのボタン(両端が尖る・縁が 2 本・水色)| ②「開始」| 736×228 | v2(前は平行四辺形)|
| U115 | U115_button_primary_gradient.png | 同じ形・水色から紫のグラデーション | ③「決定」| 736×224 | v2 で足した |
| U114 | U114_button_back.png | 戻るのボタン | ② | 684×208 | |
| U121 | U121_plate_brand_topleft.png | 左上のロゴの板(上と左は縁なし = 画面の角に付ける・下の線が途中で一段上がる・右端が浅い山形)| ②③④ | 1040×144 | v2(前は斜めの縞つきの平行四辺形)・左と上の余白 8 px は切ってよい |
| U122 | U122_plate_presskey.png | 「PRESS ANY KEY」の板 | ① | 1404×288 | 点滅は UMG |
| U123 | U123_tag_corner_small.png | 隅の小札(左が尖る・右が斜め)| ① | 460×132 | v2(前は平行四辺形)|
| U124 | U124_plate_screen_title.png | 画面の見出しの板(翼の線つき)| ② | 1383×258 | 翼の先の端に不透明度 42 の画素が 1 か所 = 切り捨ててよい |
| U125 | U125_plate_mapname.png | 両端が尖る板 | ④ 地図の名前・③「ロールを選んでください」| 1100×192 | |
| U126 | U126_plate_status_topright.png | 右上の状態の板(両端が尖る)| ③ 右上 | 1036×164 | v2 で足した(参照 ③ のアイコンの後ろの板)|
| U131 | U131_panel_glass_large.png | 大きなガラスの板 | ② 3 列・③ 左と右 | 1112×1112 | 9 スライス・縁の色は材で青/紫/赤 |
| U132 | U132_card_role_normal.png | ロールの札(ふだん)| ③ 下 | 632×764 | 窓に役の印 |
| U133 | U133_card_role_selected.png | ロールの札(選んだ)| ③ 下 | 668×788 | |
| U134 | U134_row_roster_slot.png | 味方の 1 行(左に窓)| ③ 左 | 1112×292 | |
| U135 | U135_card_versus_player.png | 顔合わせの札(左に窓)| ④ | 1284×360 | 縁を材で青/赤 |
| U141 | U141_plate_timer.png | 残り時間の板(上の細い線から吊り下がる・下の角を落とす・両脇に斜めの刻み)| ③ 上 | 1412×156 | v2(前は両端の尖った板)|
| U142 | U142_slot_skill_small.png | 小さなスキルの枠 | ③ 右 | 332×324 | 中に今のスキルの絵(icon_skill/)|
| U143 | U143_frame_loading_bar.png | 読み込みの棒の枠(太い溝・左が斜め・右に尖った % の箱)| ④ | 1296×156 | v2(前は細すぎた)・満ち(斜めの刻み)は材 |
| U144 | U144_line_hint_divider.png | ヒントの区切りの線 | ④ | 1168×56 | |
| U145 | U145_fx_pedestal_rings.png | 機体の下の光の輪 | ③ | 1368×288 | 加算で重ねる・回転は材 |
| U151〜U162 | U151_icon_team ほか 12 個 | アイコン: 仲間 3 人・地図の印・戻る «・開始 ▶・ⓘ・菱形の選択(空・選んだ)・回る輪・仲間 2 人・吹き出し・電波・歯車 | ②③④ | 193〜273 四方 | v2(前はネオンの線 = 参照と違う)= 参照どおり「塗りの白」(人・▶・吹き出し・歯車)と「細い線の白」(地図の印・«・ⓘ・菱形・回る輪)・電波だけ緑。色は材で替えてよい |

- 🔴 **Ric 合格(2026-12-01 06:03「OK です」)+ ディレクターの最終監査 = 合格**: 36 個とも参照の 4 枚と形が合う・透過(外の靄なし)・字なし(ロゴだけ)・端の欠けなし。組むときの注意 3 つ: ① ③ の「ロールを選んでください」の板は参照では端に菱形が無い = U125 より U126 の形が近い(色は材で紫へ)/ ② 板の中の濃さは前と同じく材で 0.70(docs/94 §2.8 の追記 2)/ ③ 大きさが 2 の累乗でない = UE では UI の群・ミップ無し(CC の受け入れで確かめる)。大きい U131・U101 は表示の大きさに合わせて縮めてよい(軽さ)。

作らない物(ゲームから CC が作る・前からある物を使う):
- 背景 4 枚 = ゲームの本物の画(① 朝の島の全景・② ぼかした雲の空・③ ロール選択の場・④ 夕方のコア)。🔴 参照 ③ の滝・光る塔は参照の漏れ = 写さない。
- ② 真ん中の地図の絵 = ゲームの真上の画(書き出しの topdown と同じ作り)。
- ③ の機体と ④ の機体の絵 = ゲームの機体を CC が描く(参照の機体の形は写さない)。
- 役の印 = **承認済みの U46〜U50 を使う**(`icon_skill/new_ability/`)。🔴 参照 ③④ の印は役と食い違っている(サポートに翼 = オペレーターの印・オペレーターに目 = ジャマーの印・ジャマーに照準 = アサルトの印・アサルトに矢羽)。正しい対応 = アサルト U47(照準)・ディフェンダー U48(膜)・サポート U49(道と追い風)・オペレーター U46(翼)・ジャマー U50(目)。
- スキルの絵 = 今ある icon_skill/ の物。

## 3. 受け入れ(CC)

- 透過・欠け・大きさ・余白を確かめ、UMG に組む。光・ゲージ・ぼかしの板はマテリアル。
  - 道具（P0 で用意した・UE なし・数秒）: `py -3 -X utf8 tools/ui/xgear_ui_accept.py` = 置かれた部品を全部確かめ、まだ無い ID を並べる（名前・置き場・形と大きさ・透過か黒の単色か・端の欠け・枠の中抜き・絵の大きさ・重さの見積もり）。`--selftest` = わざと壊した絵 9 種が名指しで落ちる。
  - 置き場は作ってある: `assets/ui/core_conquest/{style,icon_skill,icon_role,icon_status,frame,map,misc}/`。置くだけでよい（名前は ID で始める = 例 `U24_skill_defender_q.png`）。
  - 絵に字が入っていないかは機械で決めない = CC が絵を見て確かめる。
  - 🔴 P2 の受け入れ(2026-11-23・CC): 置かれた 33 枚 = ❌ 0(⚠ 25 = 寸法が 1254 四方で決まりと違うだけ = 縮める)。**字の入った絵 0 枚**(CC が全部を並べた画で見た・U00 は様式の見本 = Ric の目標の画像と同じ 1 枚なので字があってよい)。道具の直し 3 つ: U45 を表に足した / U71 は `frame/` でも通す(Ric が置いた所)/ 枠の「中抜き」を **囲まれた穴(外接の箱の 25% 以上・Ric の枠 7 枚 = 36〜66%・中を塗った板と辺の欠けた枠 = 0)** で測る(前の「画面の中央 30% 四方」は細い枠 U53〜U55 と U53 の真ん中の紋章の口を偽の ❌ にした)。まだ無い = U30〜U40・U46(Ric が作っている途中)。
- 批評の流れ(docs/93 §3 と同じ)で採点し、届かない部品は「作り直しの言葉」を §2 の表に書き足して Ric に返す。
  - 🔴 Ric の判定 2026-11-24（docs/78 §5u = 会話の追記）: スキルの UI（U51 + 絵）・地図（U61〜U64）・左下の自機の板（U52）は合格。**上の部品（点・時計・コアとサブの札・味方の一覧・撃破の列）には U53〜U55 を当てない**（細い枠を伸ばした物は「貧しい」= お手本はガラスを当てた作り）→ 見え 4 = ガラスの板（UMG の材と Slate のぼかし・docs/92 §8.3）。U53〜U55 は見え 3（戻す口）と区切りの帯の後ろ（見え 3）にだけ残る・資産は消さない。U71（ロール選択の札）・U72 / U73（決着の帯）はそのまま使う。 → 🔴 **2026-11-25 に撤廃**(docs/78 §5y: 古い枠・U71〜U73・U11〜U15 は Ric が消した。U72・U73 はガラス版に替えた = §2.8 の追記 2)。
  - 🔴 P2 の批評ラウンド 1(2026-11-23・記憶の無い役 3 人・目隠し・順を逆にした役を含む・記録 = `tools/look/beta/ui/crit/round1_*.md`): 部品の見え(見え 3)= 中央値 6.0 × 3 人 / 前の見え(見え 2)= 6.0〜6.5 / HUD なし = 1.5〜2.0。**見え 3 はまだ見え 2 を越えていない**。低い軸 = H(様式の混在 = 組み方の問題 = 直した・採点はしていない)・E(役)。
  - 部品の作り直しの言葉の候補(CC の推し・Ric が決める): **U11〜U15(紋章)= 3 人とも「同じ青い結晶の丸い印に見える・役が字でしか分からない」**(30〜40 px の大きさで)。足す言葉の案 = `Make the silhouette distinct from the other role emblems at 32 px: one bold shape, fewer inner facets, thick outer outline, no surrounding ring.`(輪を外し、形を 1 つの太い輪郭に)。色は CC がマテリアルで替えるので、絵の色は今のままでよい。
- 軽さ: テクスチャの大きさと数を報告(docs/93 §4)。

## 2.12 試合中の HUD: クロスヘアと敵の印(Ric 2026-12-10)

- 原文:「試合中の気に入らない UI をあげます。添付画像 2 枚目を参照に以下の UI パーツを含む試合画面を gptimage2.0 で作成させてください。・クロスヘア(赤青ロール別に)・敵だと分かる補助マーク ※現在が低クオリティであるため新規に作成して代替(添付画像 1 枚目参照、白の四角は元々無い、検証用でたまたま写り込んだだけ)」
- 作り(ディレクターが ChatGPT の画像生成を操作): ① 試合画面 1 枚(完成目標の HUD の意匠・アサルトの青いクロスヘア・敵 3 体に新しい敵の印)② パーツの一覧表 1 枚(クロスヘア 5 ロール × 青と赤・敵の印 5 ロール・体力の棒)。PRISMFALL の文字とロゴ・Lv・資源の表示は描かせていない。
- 🔴 Ric 2026-12-10 17:41:「OK です。採用で進めます。1 点、サポートのクロスヘアの周りの区切れの四角は不要です。」→ サポートのクロスヘア(青・赤)は、周りの四隅の区切りを切り出しの時に消した(円の外を消す)。
- 部品(透過 PNG・暗い背景から抜いた)= XGEAR_HUD_match_parts_v1.zip:
  - クロスヘア 10: XGEAR_HUD_crosshair_{blue|red}_{assault|defender|support|jammer|operator}.png(色 = 自分のチームの色)
  - 敵の印 5: XGEAR_HUD_enemymark_{assault|defender|support|jammer|operator}.png(中にロールの印)
  - 敵の体力の棒 1: XGEAR_HUD_enemymark_hpbar.png(満タンの見本。減り方はゲームで描く)
  - 参照 2: ref/XGEAR_HUD_match_screen_ref.png(置き方の見本)・ref/XGEAR_HUD_parts_sheet_ref.png
- 🔴 Ric 2026-12-10 17:47:「ジャマーのクロスヘア修正依頼です。今度は逆に丸い部分を取り払ってください。残るのは三角 4 つとその底辺に垂直にある線のみです。」→ ジャマーのクロスヘア(青・赤)は、円と中心の点を消し、内向きの三角 4 つと、その底辺から外へ伸びる線だけを残した(切り出しの時に加工)。
- 🔴 Ric 2026-12-10 17:52:「チームに併せてロールマークの色も変えてください。つまり青バージョンも用意してください。」→ 敵の印と体力の棒に青の版を足した(赤の元の色相を青いクロスヘアの色相へ回した物)。敵の印の色 = その敵のチームの色(青チームの敵 = 青・赤チームの敵 = 赤)。zip = XGEAR_HUD_match_parts_v2.zip(クロスヘア 10・敵の印 10・体力の棒 2・参照 2)。v1 は使わない。

## 2.13 試合中の HUD の変更 ①〜④(Ric 2026-12-10 20:05)

- 正 = docs/100 §3。印の付いた画 = concept/ref/CORE_CONQUEST/hud_change_marks_20261210.jpg。
- ② 自分のロールの印 = §2.12 のロール色別のアイコン(自分のチームの色・今と同じ大きさ)。
- ③ キルログ = 新しいアイコンに替え、右上から左の味方の列の下へ移す(右上は Redeem のアイテムの印に空ける)。
- ④ 右の丸 = 右クリックの残量(%)。奥の手はほかのスキルと同じ残り秒の表示。右クリックを押している間、右クリックのアイコンを少し押し込む。
- ① 雷の棒 = エナジーシールドの残量(仕組みが入る時に)。
- 🔴 入れた結果と決定(2026-12-10・docs/100 §7): 色は相対色のまま(自分のチーム = 青・相手 = 赤。赤の照準と青の敵の印は予備)/ 奥の手は「残り秒」をやめ、F の枠に % と満ちる扇 + 満ちたら金の縁の脈 / 味方の列と名札の印もひし形のロールの印に替える / 雷の棒はエナジーシールドの残量へ、EN は右の丸だけで見せる / 右上の「リディームショップ」の文字は入れない。
- 🔴 色の決まりの改め(Ric 2026-12-10 22:15・docs/100 §7.1): 上の行の「色は相対色のまま」を取り消す。色 = 実際のチームの色(自分の照準 = 自チームの色・敵の印と追尾の枠 = 敵チームの色・味方の列と名札のひし形の印 = 自チームの色)。毎試合、自チームが赤か青かはランダム(色だけ・出撃の側は今のまま)。上の得点は自チームをいつも左。§2.12 の赤の照準 5 と青の敵の印 5 は予備でなく本番で使う。撃破の札のロールの印(CC が足した物)は残す。

## 2.14 試合中の HUD の全刷新(Ric 2026-12-11 03:04)

- 原文は docs/78 §5z-31。要点: 意匠は「新アイコン」(§2.12 のひし形のロールの印と照準)を中心にする / 配色は起動画面(青い電光・闇・地平線の赤)から / 作り直さないのは **スキルとマップだけ** / 上の中央(時計・コアの印・制圧の棒・残り時間のフォント)も作り直す =「現在はポップすぎる(特に枠部分)ため意匠を新アイコンに寄せる」 / 新アイコンは意匠を保って配色だけ作り直す / 左下は HP とエナジーシールドの棒だけ(ターボの残量の棒は撤去)/ 復帰の秒読みは円のゲージ / 中央のキルログ(撃破の札)は刷新後に削除 / Redeem の部品は常に右上に固定 / 復帰待ちの間に Redeem で買う事を考えた置き方にする。
- 色(起動画面から拾った値・ディレクターの読み): 闇 #05050c〜#120a1d / 紫紺 #231433 / 電光の青 #47a0fd(芯 #a6ffff〜白)/ 赤 = 同じ強さの電光の赤(案 #ff4a6a)。起動画面そのものは Epic の画なので、画像生成には色見本の帯だけを渡し、リポジトリにも置かない。
- 段(ディレクターが ChatGPT の画像生成を操作 → Ric が画で決める → 部品を切り出す → CC が組む):
  - U1 = 完成の画 2 枚: 試合中(Redeem 右上・左下は HP とシールドだけ・上の中央も新しい枠)と、復帰待ち(円のゲージ・中央の札なし・Redeem で買える)。
  - U2 = 部品の一覧表(枠・棒・円のゲージ・味方の列・キルログの行・Redeem の印とカート・HSH の印・レリックの印)。
  - U3 = 新アイコンの配色の作り直し(照準 10・ひし形の印 10・体力の棒 2。意匠は保つ)。
  - U4 = 切り出して zip → Ric の「DL OK」→ 配置 → CC が組む(口で前へ戻せる形)。
  - U5 = 終盤の暗闇の中での見え(マップとスキルだけがかすかに光る)を画で確かめる。
- U1 の進み(2026-12-11 03:25): 完成の画 2 枚を作った(試合中・終盤の暗闇 / 復帰待ち・円のゲージ)。ChatGPT のチャット名 =「Hover Mech HUD Redesign」(https://chatgpt.com/c/6b1aeb94-5334-83e8-85da-5d569b9d9e8c)。渡した参照 = 色見本の帯・今の新アイコンの一覧・前の完成イメージ・今の試合の画面写し・今の復帰待ちの画面写し(起動画面そのものは渡していない)。下見 = hud3_match_preview_20261211.jpg・hud3_respawn_preview_20261211.jpg(画面写しからの切り出し)。Ric の判定待ち。
- U1 の決着と U2 の進み(2026-12-11 03:35): Ric「DL OK」→ 元の大きさ 2 枚を Ric の PC に落とした = XGEAR_HUD3_goal_match_20261211.png・XGEAR_HUD3_goal_respawn_20261211.png(置き場 = concept/ref/CORE_CONQUEST/。試合中の 1 枚は、CC の終盤の暗闇とコアの輪の見えの参照にも使う)。U2 = 部品の一覧表を同じチャットで作った(字と数字なし・暗い紺の地)。下見 = hud3_parts_sheet_preview_20261211.jpg。入っている物: 得点の板・コアの印 3 色・制圧の棒・味方の行・キルログの行・撃破の印・自分のパネル・棒 3 種・通貨の板・HSH の印・アイテムの枠 2 種・アイテムの印 3 つ・レリックの印・カートの帯・カートの印・キーの枠 2 種・支援要請の帯・復帰の輪 3 種・ひし形の受け。Ric の判定待ち(切り出しはその後)。
- U3 の進み(2026-12-11 03:50・Ric「OK です、進めてください」= 部品表の下見と推し 3 つを承認): 新アイコン 22 個(照準 10・ひし形の印 10・体力の棒 2)の配色を作り直した = XGEAR_HUD_match_parts_v3.zip。形・大きさ・ファイル名は v2 と同じで、色だけ替えた。青 = 光の色相 212(#47a0fd の向き)・芯は水色がかった白へ / 赤 = 光の色相 350(#ff4a6a の向き)・芯は白に近い桃へ(前の赤はピンク寄りの色相 340)。比べの画 = hud3_icons_recolor_compare_20261211.png。赤の値は案で、Ric の目で決める。置くのは CC が止まっている時(置き場は v2 と同じ所へ上書き。CC が組む時に v2 から差し替える)。
- U2 の切り出しは、ブラウザ(Ric の Windows の Chrome)が離れたので止まっている。
- 🔴 U3 の判定(Ric 2026-12-11 03:55):「もっと得点板のような赤黒、青黒に寄せる」→ 作り直した = XGEAR_HUD_match_parts_v4.zip(v3 は使わない)。濃い色が黒へ落ちる形にし、明るいのは細い芯だけ。青 = 光の色相 213・芯 207 / 赤 = 光の色相 351・芯 348 / 彩度 0.42(芯)〜 0.96(光)/ 明るさの曲線 v^1.55。比べの画 = hud3_icons_recolor_compare_v4_20261211.png(得点の板・前・新)。Ric の判定待ち。
- U2 の切り出しは、Ric が部品表を自分で落として添付する形に決めた(ブラウザでのダウンロードを経ない)。
- 🔴 U3 の判定(Ric 2026-12-11 03:48):「V4 の色味 OK です。クロスヘアについてはもっと標的が見やすい意匠に変更してください。」→ 照準 10 を描き直した(ディレクターが線で描画・画像生成は使わない)= XGEAR_HUD_match_parts_v5.zip(照準 10 = 新しい意匠 / ひし形の印 10 と体力の棒 2 = v4 のまま)。決まり: 狙う点の周りを空ける(アサルト・ディフェンダー・オペレーターは 4 px の点だけ、サポートとジャマーは点なし)/ 全部の線に暗い縁(明るい桃色の床と結晶の上でも読める)/ 光は狭く / 濃いチームの色の線 + 細い明るい芯。ロールの印は保った: アサルト = 長い刻み + 斜めの弧 / ディフェンダー = 広がりを示す太い弧 + 短い刻み / サポート = 中の空いた十字 + 輪 + 外の棘 / ジャマー = 内向きの三角 4 つとその底辺から外へ伸びる線だけ(Ric 2026-12-10)/ オペレーター = 左右の括弧 + 上の印 + 中心より下だけの目盛り + 下の物差し。256 × 256・狙う点 = 画の中心。画面での大きさの案 = 画の約 0.35(幅 1600 の画面で約 90 px)。大きさは Ric の目で決める。比べの画 = hud3_crosshair_v5_sheet_20261211.png・hud3_crosshair_v5_ingame_compare_20261211.jpg。Ric の判定待ち。
- 🔴 U3 の決着(Ric 2026-12-11 04:19):「OK です。」= 照準 v5 の意匠と、画面での大きさの案(幅 1600 の画面で約 90 px・確認部屋で目で決める)を承認。入れ替えは「前回のように本機 PC で DL してから追記プロンプトの形式で」。CC が走っている間にリポジトリへ置かないため、zip とこの docs/94 は Ric の PC のリポジトリの外(C:\xgear_tools\incoming\)に置き、CC が段の切れ目で取り込む。入れ替えるのは照準 10・ひし形の印 10・体力の棒 2 だけ。HUD の全刷新(枠・棒・復帰の輪など)は部品表の切り出しの後。
- 🔴 HUD のフォント(Ric 2026-12-11 04:30・一問一答)= **Chakra Petch(斜体)**。時計・得点・残り時間・名前・数字に使う。許諾 = SIL Open Font License 1.1(商用で同梱してよい・フォントだけを売るのは不可)。CC が docs/97 に記録する。ファイル = XGEAR_HUD_font_candidates_v1.zip の ChakraPetch/(SemiBold・Bold・斜体の SemiBold・Bold と OFL.txt。出所 = npm の @fontsource/chakra-petch 5.3.1 の latin の字の WOFF を fontTools で TTF に直した物・字の形は同じ)。latin の字だけなので、HUD に日本語を出す時は別のフォントが要る。ほかの 3 つは使わない。
- 段取り(2026-12-11 04:30): 部品表の元の画は Ric が落として添付する。ディレクターが切り出した後、照準と印(v5)・フォント・部品表の部品を 1 つの追記の文にまとめて CC に渡す(置き場 = C:\xgear_tools\incoming\)。04:19 に渡した照準と印だけの追記の文は使わない。
- U2 の決着(2026-12-11 04:40): Ric が部品表の元の画を添付 → 29 個に切り出した = XGEAR_HUD3_parts_v1.zip(parts 29・枠の内側の暗い板 backs 11・元の画と確かめの画と切り出しの台本)。字は焼き込んでいない(字はゲームが Chakra Petch で描く)。棒・制圧の棒・支援要請の帯は中身の色が見本として焼き込まれているので、中身はゲームで描く。Redeem とカートと Gather の部品は、Redeem の仕組みを入れる時に使う(今は置くだけ)。アイテムの印 3 つは仮(品目は未決)。確かめの画 = hud3_parts_cut_check_20261211.jpg。
- CC への渡し方: 照準と印(v5)・フォント・この部品を 1 つの追記の文(段 4 = HUD の刷新)にまとめた。置き場 = C:\xgear_tools\incoming\。
- 🔴 HUD の刷新を入れた結果と決定(2026-12-11 16:45・CC の報告 tools/look/beta/tune6/REPORT_tune6.md §4〜§6・ビルド t6_s4d): ゲートは全部通過(盤面 B 最低 87.0 fps・暗闇に固定 85.0・盤面 A 132.0・同じ種 8 本は一致)。HUD の重さは前と同じ程度(新 11.58 / 前 12.16 / 新 12.06 ms)。批評の点 = 完成の画 8.42・新しい HUD 6.62・前の HUD 5.64。前へ戻す口 = xgear.CCHud3 0。
  - Ric の決定(一問一答): **枠の色は自チームの色に合わせる**(赤の版の部品をディレクターが作る)/ **終盤までの時計(砂時計)は外す**(CC が完成の画に無いのに残した物)。
  - 赤の版 = XGEAR_HUD3_parts_v2.zip(v1 の中身 + parts_red/ 13 個。色は v4・v5 の印と同じ赤黒)。確かめの画 = hud3_parts_red_check_20261211.jpg。明るい桃色の床の上では赤い枠が青より沈むので、暗い板の濃さを確認部屋で決める時に赤チームでも見る。
  - 確認部屋で Ric が目で決める物(RUNBOOK BP64〜BP71): 暗い板の濃さ(既定 0.60・xgear.CCHud3Back)/ 照準の大きさ(既定 0.35・xgear.CCHudXhair5)/ 暗闇の中の HUD の明るさ(xgear.CCHudDarkDim 0.7 を見る)/ コアの輪の赤と中立の明るさ。
  - CC が正直に書いた欠け: 批評の目隠しの採点は HUD だけ / 青・暗闇・復帰待ちの枚が撮れていない / 2560 × 1440 では自分のパネルと復帰の輪が 1.5 倍を越える(大きい版が要る)/ 右の丸は倒れている間は消える(完成の画では暗く残る)。
- 🔴 確認部屋の判定(Ric 2026-12-11 17:21・新しい HUD = ビルド t6_s4d):「実装確認しました。」
  - 「クロスヘアの大きさは全てのロールで 2 分の 1 にしてください。」→ 既定 0.35 → 0.175(幅 1600 の画面で約 45 px)。
  - 「左下のアイコンがずれている気がするので調整してください。菱形三角部分自体ももっと左に寄せてよいです。グラスも思ったより短いので Q スキルとの余白まで引き延ばしてください。この 2 点でかなりスペースが空くのでその分 HP/シールドゲージを伸ばしてください。」(見本 = hud_goal_gather_20261210.png の左下)
  - 「新アイコンは HUD には表示しないようにします。リファレンスのようにデフォルメした機体画像にするので Gptimage で意匠を統一してください。現在のひし形の枠で所属チームを表せているので、各ロール 1 枚のデフォルメ画像で大丈夫です。素材が必要であれば言ってください。必ずデフォルメ画像の切り出しはひし形で切り出し、当てはまるようにしてください。」
  - 「オペレーターのカメラとクロスへアが重なってしまって狙いずらいです。大きさ 2 分の 1 調整後に対策を考えてください。幸い、迫撃砲の軌道なので偏差射撃の仕様にしても良いかもしれません。」
  - 一問一答(17:30): デフォルメに替える所 =「敵の頭上の印と復帰の輪にあるアイコン以外デフォルメへ、復帰の輪にある新アイコンは表示をもう少し上にする(被らない)さらに自機アイコンではなく撃破された敵機体の新アイコンにすること。」/ 素材 = 機体の元の画を Ric が添付する / ほかの見え(暗い板の濃さ 0.60・暗闇の中の HUD の明るさ・コアの輪の赤・暗さの段とランタン・壁の撤去)= **全部 今の既定のまま合格**。
  - まとめ: デフォルメの機体を出す所 = 味方の列・自分のパネル・キルログ・味方の頭上の名札。ひし形のロールの印(v5)を残す所 = 敵の頭上の印・復帰の輪の印。チームはひし形の枠の色で示す(デフォルメは 1 ロール 1 枚・色違いなし)。
  - ディレクターの読み(未承認): 復帰の輪の印 =「自分を倒した敵のロールの印」(敵チームの色)。倒した相手が居ない時は出さない。/ デフォルメの画 = 256 × 256・ひし形に切り出し済み(頂点が各辺の中点)・XGEAR_HUD_chibi_{assault|defender|support|operator|jammer}.png の 5 枚。/ キルログと名札は小さいので、デフォルメで読めるかを等倍と拡大の枚で確かめる(場所ごとに口で今の印へ戻せる)。/ オペレーターの対策は、弾の決まりを変えずに見せ方で 3 つ試す(カメラを上げる・着弾点の印・照準の近くだけ自機を透かす)。Ric が確認部屋で選ぶ。
  - 画素の基準の登録は、この HUD の直しとデフォルメの画が入って Ric が見た後に 1 回。
- デフォルメの機体の進み(2026-12-11 18:45): Ric が 5 ロールの機体の画を添付 → ロールの対応(ディレクターの読み・Ric の確かめ待ち)= 青紫のとげ = アサルト / 青い六角の結晶の翼 = ディフェンダー / 緑の結晶 = サポート / 橙と紫の結晶の翼 = オペレーター / 桃と銀 = ジャマー。参照の板 = chibi_refs_board.jpg。生成 = ChatGPT のチャット「Hover Mech HUD Redesign」で 1 枚(3:2・上の段 アサルト・ディフェンダー・サポート / 下の段 オペレーター・ジャマー・暗い紺の地・字なし)。下見 = hud3_chibi_sheet_preview_20261211.jpg。ひし形への入れ方の見本 = hud3_chibi_diamond_mock_20261211.jpg(上 2 段 = 機体の全部をひし形の中に収める / 下 2 段 = 大きく入れて翼の先をひし形の角で切る。ディレクターの推し = 下・44 px でも見分けやすい)。元の大きさの画は Ric が落として添付する(Chrome が Mac しかつながっておらず、落とす先が Windows の PC にならないため)。
- 🔴 デフォルメの機体の決定(Ric 2026-12-11 18:47〜18:55): ロールの対応 = 上の行のとおり(「OK です」)。ひし形への入れ方 =「機体が見切れてもよいのでもっと拡大してください」→ 一問一答 = **1.25 倍**(機体の長い辺 = ひし形の幅の 1.25 倍・翼の先はひし形の角で切れる)。見本 = hud3_chibi_diamond_mock2_20261211.jpg の 2 段目。切り出しの台本 = chibi_cut.py(機体ごとに周りの機体を消す → 1.25 倍 → 256 × 256 のひし形の透過)。元の大きさの画を Ric が添付した後に作る。
- デフォルメの機体の決着(2026-12-11 18:50): Ric が元の画を添付(「OK です」)→ 5 枚に切り出した = XGEAR_HUD_chibi_v1.zip(XGEAR_HUD_chibi_{assault|defender|support|operator|jammer}.png・256 × 256・ひし形の外は透過・中は暗い紺の地・1.25 倍)。確かめの画 = hud3_chibi_check_20261211.jpg(透過・青と赤の枠・明るい床の上の 44 px と 32 px)。置き場 = C:\xgear_tools\incoming\ → CC が tune7 の段 A-5 の受け口へ入れる。
- 🔴 デフォルメの機体の作り直し(Ric 2026-12-11 20:25):「アサルトとジャマーが似ているので、全体でコントラストを上げること。さらにどちらかの向きを変えること。さらに機体の部分(上記 2 体は口部分が好ましい)が飛び出した立体デザインなどで判別しやすくすること。」→ XGEAR_HUD_chibi_v2.zip(v1 は使わない)。1 ロール 2 層 = _base(ひし形に切った機体と暗い地)と _pop(枠の外へ飛び出す部分だけ)。どちらも 320 × 320・ひし形は中央の 256(周りに 32 px の余白)。描く順 = base → チームの色の枠の線 → pop(pop は縁の 7 px 内側から始まり、枠の線を覆う)。飛び出す所 = アサルト = 左下の機首 / ジャマー = **左右反転して右向き**・右下の機首 / ディフェンダー = 左右の盾の翼 / サポート = 左上の刃 / オペレーター = 上のセンサーの頭。コントラスト = 彩度 1.22 倍 + 明るさの S 字の曲線・ひし形の中の地を v1 より暗く。確かめの画 = hud3_chibi_v2_check_20261211.jpg。
- 🔴 デフォルメの機体の作り直し 2(Ric 2026-12-11 20:30):「ディフェンダーやり直し、はみだし部分が歪であるため他の部分にすること」「オペレーターやり直し、カメラが見切れている」→ 一問一答(20:50)= ディフェンダーは **上の青い結晶の尖塔**がひし形の上の角を突き抜ける形(機体を 42 px 上へ)/ オペレーターは **カメラの頭を全部**右上へ出した形で「これでよい」。= XGEAR_HUD_chibi_v3.zip(v1・v2 は使わない)。飛び出しの層の小さな粒は消した(いちばん大きい塊だけ残す)。ほかの 3 体と作りの決まり(2 層・320 × 320・中央の 256 のひし形・描く順)は v2 と同じ。確かめの画 = hud3_chibi_v3_check_20261211.jpg。
- 🔴 デフォルメの機体の作り直し 3(Ric 2026-12-11 20:52):「ディフェンダーの下部このままで、上体を全て出すこと」「サポートは前方後方をそれぞれ出したパターンをください」「オペレーターは口(機体前方)も出してください」→ 一問一答(21:00)= サポートは **前(左下の刃)** / ディフェンダー(上半身を全部出す)とオペレーター(カメラと機首)=「これでよい」。= XGEAR_HUD_chibi_v4.zip(v1〜v3 は使わない)。🔴 画の大きさを 384 × 384 に改めた(ディフェンダーの上半身が収まるように。ひし形は中央の 256・周りに 64 px)。飛び出す所 = アサルト = 左下の機首 / ディフェンダー = 中心の線より上の全部(機体を 42 px 上へ)/ サポート = 左下の前の刃 / オペレーター = 右上のカメラと右下の機首 / ジャマー = 左右反転・右下の機首。描く順(base → 枠の線 → pop)は v2 と同じ。確かめの画 = hud3_chibi_v4_final_20261211.jpg。
- 🔴 デフォルメの機体の作り直し 4 = 最終(Ric 2026-12-11 20:59):「v4_final を起点にもう一度だけ修正します。部分で切り出さず、機体は全て露出すること。機体後方に菱形の枠がかかり(枠は前面)口の方は枠が後ろに見えるようにすること。これにより機体が枠をくぐっているような表現となる。」→ XGEAR_HUD_chibi_v5.zip(v1〜v4 は使わない)。1 ロール 2 層 = _base(機体の全部 + ひし形を埋める暗い地)と _front(機首の側の半分だけ)。384 × 384・ひし形は中央の 256。描く順 = base → チームの色の枠の線 → front(枠の線が後ろ半分の上・前半分の下を通る)。前の向き = アサルト・サポート = 左下 / ジャマー(左右反転)・オペレーター = 右下 / ディフェンダー = 下(盾の翼と尖塔は後ろ側 = 枠の下)。確かめの画 = hud3_chibi_v5_check_20261211.jpg。
- 🔴 確認部屋の判定(Ric 2026-12-12 00:34・tune7 = ビルド t7_f4):「実装確認しました。HUD: 1 点修正を除けば全て合格です。ジャマ―とアサルトのデフォルメアイコンが入れ替わっています。」= 枠の色(自チームの色)・砂時計なし・照準 0.175・左下のパネル・デフォルメの機体 4 か所(小さい所も)= 合格。
  - 入れ替わりはディレクターの対応づけの誤り(v1〜v5)。正 = **青紫のとげの機体 = ジャマー / 桃と銀の機体 = アサルト**。直した = XGEAR_HUD_chibi_v6.zip(ほかの 3 体と作りは v5 と同じ。左右反転しているのは桃と銀 = アサルトの側)。確かめの画 = hud3_chibi_v6_check_20261212.jpg。
  - 復帰の輪の印:「印の輪の仕様が不明です。青のディフェンダーに倒されたのであれば青枠のディフェンダーが真ん中中央に映る、が正です。やっぱり新アイコンではなくデフォルメアイコンにしてよいです。」→ 倒した敵のデフォルメの機体を、倒した敵のチームの色の枠で出す(tune7 は枠が自チームの色になっていた)。ディレクターの読み(未承認)= 位置は今と同じ輪の上の中央。
  - 視点:「xgear.CCOpFix 1 視点は全てのロールにデフォルト適用してください。(H で切り替え)」= カメラを上げた視点を全ロールの既定にし、H キーで前の視点と切り替える。
  - 画素の基準の登録 = 上の 3 つの直しが入った後に 1 回(HUD は合格済み)。


- **ブーストの計器(Ric 2026-12-13・docs/78 §5z-34・§5z-36)**: 新しい走行(型 1)の地上の Space は残量を使わないので、地上では出さない。飛行と突進の間だけ出る。置き場 = **案 2(スキルの列の上の棒)**(ディレクターの読み「合格です」= CC の推し。明るい空でも読める・はみ出し 0)。画 = tools/look/beta/tune9/img/boost_gauge_2plans.jpg。口 = xgear.CCBoostGaugePos 1 / 2。今は仮の部品で、HUD3 の部品としての作り直しは未着手。

### 2.15 HUD4: 見やすさは HUD3 のまま、意匠を 1 段足す(Ric 2026-12-13 18:47〜19:01)

- 原文(18:47):「結果が出る前に、HUD の刷新をします。理由は友人の監修により、まだ洗練の余地があると判断されたからです。見返してみると確かにまだ作り込める余地はあります。しかし今回のデザインが完全に悪いわけではありません。見やすさという意味では素晴らしい HUD です。ここに +1 してデザイン意匠を組み込んでいきます。」
- Ric の好きな例(着想だけ・写さない・リポジトリに置かない): 弊社のロゴ(Octron Works:「シンプルながらも威厳と神秘性を帯びています。さらに古代的な意匠ではありながら洗練された印象」)/ 別ゲームの対戦が見つかった画面(「固体的ですが、どこか文明の利器を感じさせる意匠…大きい文字を使って視認性を確保しながらも色調なども調整でどこか垢抜けた雰囲気」)/ 好きな銃の外装(「ベーシックな黒のデザインではありながら、装飾や銃本体の質感の意匠により洗練」)。別ゲームの画は ChatGPT に渡さず、言葉だけで伝えた。
- ラフ(ChatGPT のチャット「HUDデザイン調整」・添付 = HUD3 の見本と社のロゴだけ): A = 細い線と節の丸を足す(軽い)/ B = 紋章の得点板 + 黒い板に金と銀の象嵌(重い)/ C = 角の金具と刻んだ回路だけ・単色(中間)。画 = concept/ref 用に outputs/ref/hud4_rough_ABC_20261213.jpg。
- 🔴 判定(Ric 19:01):「素晴らしいです、AC でいきます。」= **ラフ D(A と C を混ぜた案)** = outputs/ref/hud4_roughD_AC_20261213.jpg。
  - 板: 枠を外した黒に近い半透明の板を、角の金具で留める。字は冷たい灰と銀。光らせない(枠にブルームなし)。
  - 線: 板と板の間を細い同じ太さの線が走り、端は節の丸(社のロゴの回路の線から)。金は短い線を数本だけ。
  - 強い色 = 情報を持つ所(得点・味方・敵の印・捕り合いの棒・自分の枠)の青と赤だけ。
  - 得点板: 時計の数字を大きく、上に細い二重線を寄せた紋、下に小さな逆三角。
  - 見出しの字は字間を広げ、計器に刻んだ見え。
- 進め方(Ric 19:01): CC の次の結果が出て、作業を挟めそうなら HUD4 に入る。HUD3 の配置・情報・見やすさは変えない。
- ディレクターの読み(未承認・部品の段で詰める): ストアの枠の中は決まったアイテムのアイコン(docs/100 §8.8)に差し替える / 細い見出しの字は 1920×1080 で読めるかを測る / 線の飾りが画面の端でどこまで視界を取るかを決める。
- 🔴 配色の直し(Ric 2026-12-13 20:15):「先ほどの HUD パーツがゴールド調に寄り過ぎているのが原因でした。現在のすっきりとしたデザインを維持しつつ配色を白(透明)に寄せてください。」= 形はラフ D のまま、**金をやめて白**、灰と銀の線も澄んだ白、**黒い板は透かしたガラス**(景色が透ける)。チームの青と赤・HP の緑は情報の所だけ残す。
  - 見本 = ラフ E(ChatGPT の画像の編集でラフ D を直した)= outputs/ref/hud4_roughE_white_20261213.jpg。
  - 部品の一覧 v2 = ディレクターが画素で直した(形は v1 と同じ・金 → 白・暗い板の不透明度を 0.45 倍)= outputs/ref/hud4_parts_sheet_v2_white_check_20261213.jpg。v1 の判定(Ric 19:59「OK です」)の Gather の区切り(4 → 5)は切り出しの時に直す。
  - 経緯: 同じ時に頼んだアサルトの機体の刷新(黒の艶・白鉱石・紫と黄の光)は、ディレクターが案 A・B・C・C2 を作ったが、Ric が取りやめた(「やっぱり変更はなしにします…今回のアサルトは変更を維持した方がゲームの配色に合っている」)。合わなく見えた元は、HUD の部品の金だった。今のアサルト(桃と銀)を残す。
- 🔴 判定(Ric 2026-12-13 20:21): ラフ E(白・透明寄り)=「OK です」。「枠はもっと透明感を出したいです。」→ 4 つのやり方を比べた画 = outputs/ref/hud4_glass_approaches_20261213.jpg(A 板を薄くするだけ / B すりガラス / C 濃さのグラデーション / D すりガラス + 縁の照り・暗い試合と明るい昼の上)。一問一答 = **D すりガラス + 縁の照り**。
  - D の中身(ディレクターの下見の作り): 板の後ろの景色をぼかし(下見ではガウスの半径 9 px 相当)、淡い白を 1 割混ぜ、暗い色を 1 割ほど重ねる / 板の上の縁に 1〜2 px の細い照り(白 3 割弱)/ 斜めの淡い反射の帯(白 1 割弱)/ 線と節は白で不透明のまま。
  - UE での作り(CC が調べて決める): 後ろをぼかす処理(UMG の Background Blur など)は重さがあるので、部品ごとに掛けるか、画面 1 枚にまとめて掛けて板の形で切り抜くかを、ms を測って選ぶ。盤面 B の最低 75 fps の線を守る。
  - 明るい昼の空の上で、白い字と線が背景に沈まないか(字に細い影を付けるか)は、入れた後に確認部屋で見る。
- 🔴 判定(Ric 2026-12-13 20:50): ラフ F(ラフ E + すりガラス + 縁の照り)=「いい感じです。ただもうちょっと透明感を足せますか。UE 側の制御でも大丈夫です。」
  - 見本 = ラフ G(F の板の白の混ぜを約半分・後ろのぼかしを弱め・照りと斜めの反射は残す)= outputs/ref/hud4_roughG_clearglass_20261213.jpg。比べ = hud4_roughF_vs_G_20261213.jpg。
  - ディレクターの読み(未承認): 透明感の量は画で 1 つに決めず、**UE で口(数)を持って確認部屋で詰める**。既定 = G の見え、上限の見本 = F。口に持つ物: ① 後ろのぼかしの強さ ② 板の白の混ぜ(乳白の量)③ 板の暗い色の濃さ ④ 上の縁の照りの強さ ⑤ 斜めの反射の強さ ⑥ 字の後ろの淡い暗い影(明るい昼の空で字が沈む時用)。口の名前と数の幅は CC が決めて REPORT に書く。
- 🔴 採用(Ric 2026-12-13 20:55):「OK です、ではこちらを採用します。HUD パーツをお願いします。」= **ラフ G**(白・透明・すりガラス + 縁の照り)。
  - 部品 = **XGEAR_HUD4_parts_v1.zip**(ディレクター作・35 部品・層 = 線 / 板の形(mask)/ 上の縁の照り(glint)/ 自チーム赤の版)。元 = 部品の一覧 v1 を元の大きさで写して透明度を戻し、金 → 白・灰銀 → 白に直した。Gather の帯は区切り 5 つに描き直した。中身と UE の口の既定の案 = zip の README.txt。
  - 下見 = outputs/ref/hud4_parts_v1_glass_preview_20261213.jpg(部品を元の位置に戻し、すりガラスを真似て重ねた物・暗い試合 / 明るい昼 / 自チーム赤)。
  - ディレクターの読み(未承認): HUD3 は口で戻せるように残し、HUD4 を既定にする。配置と情報は HUD3 のまま(Ric 18:47「見やすさという意味では素晴らしい HUD」)。CC への文は tune9 段 2 の判定の後に渡す(Ric 19:01「結果が出てかつ作業を挟めそうであれば」)。

### 2.16 HUD4: ロールのロゴ 5 つ(Ric 2026-12-14 01:50)

- 原文:「次はアサルトのロゴを元に他のロールの意匠を作成してください。」(同じ時にストアのアイコン v5 を「OK、採用です。」= docs/100 §8.9)
- 元のアサルトのロゴ = ラフ G とストアの見本(hud4_store_nav_mock_20261213.jpg)の左下のパネルのひし形の中の印 = 縦に並ぶ 3 発の弾・白一色の平らな絵記号。
- 作り = ChatGPT のチャット「Create Five Role Logos」(添付 = 自社の HUD の見本と、そこから切り出したアサルトの印だけ)。5 つを 1 枚に並べて作らせ、ディレクターが透過を戻して切り出した。
- 意匠 v1(🔴 Ric 2026-12-14 一問一答 =「このまま合格」):
  - アサルト = 縦に並ぶ 3 発の弾(元のまま)
  - ディフェンダー = 下を向いた五角形の盾・中に六角の穴(前の障壁の五角形・結晶の壁)
  - サポート = 太い十字 + 下に上向きの山形 2 つ(回復のビーム・加速のパネル)
  - オペレーター = 中心の点の円のレンズ + 傾いた軌道の輪 + 輪の上のドローンの点(索敵・追尾ドローン・衛星)
  - ジャマー = 斜めにずれた 2 つの矢じり(前 = 白で塗り・後ろ = 線だけの分身)
- 部品 = XGEAR_HUD4_role_logo_v1(zip は CC の結果の後に渡す)。logo/ = 印の絵だけ・400 × 400・透過・画の四辺の中点 = ひし形の頂点 / framed/ = 白いひし形の線つきの見本。
- 確かめの画 = outputs/ref/hud4_role_logo_v1_check_20261214.jpg(敵の頭上の印・自分のパネル・参考として味方の列と撃破の札・48 / 32 / 24 px)と hud4_role_logo_v1_sheet_20261214.jpg。
- ディレクターの読み(未承認): 32 px で 5 つとも形で見分けられる。24 px ではオペレーターとジャマーの細い線が細る。チームの色は枠の線で出し、絵は白のまま(HUD4 の「強い色は情報の所だけ」)。
- 🔴 置く所(Ric 2026-12-14 一問一答)= **自分のパネル(左下の HP の板のひし形)だけ**。デフォルメの機体を自分のロールのロゴに替える。
  - そのまま残す所: 味方の列・撃破の札・味方の名札・復帰の輪 = デフォルメの機体 / 敵の頭上の印 = ひし形のロールの印 v5(2026-12-11〜12 の決定のまま)。
  - 絵は白のまま。ひし形の枠の線は今の自分のパネルの線(HUD4 の白い線)。
- 🔴 置く所の改め(Ric 2026-12-14 02:02):「味方の列・撃破の札・味方の名札・復帰の輪も全て今回の新しいものに変えてください。HPパネル以外はチーム色付きです」= 上の「そのまま残す所」を取り消す。**デフォルメの機体は HUD から外れる**(画は資産として残す・消さない)。
  | 所 | 印 | 色 |
  |---|---|---|
  | 自分のパネル(左下の HP の板)| logo/(白)| 白のまま・枠は板の白い線 |
  | 味方の列(ally_list4・ally_row のひし形)| logo_team/ | 自チームの色(枠の線は部品のチームの色のまま)|
  | 撃破の札 | chip/(暗いガラスの地 + チームの色のひし形の線 + 印)| 倒した側・倒された側それぞれのチームの色 |
  | 味方の名札(頭上)| chip/ | 自チームの色 |
  | 復帰の輪の印 | logo_team/ | 自分を倒した敵のロール・その敵のチームの色。輪の上のひし形の台の線も同じ色(材で塗る)|
  - チームの色 = HUD4 の部品と同じ 青 #49B7F6 / 赤 #FF4A6A に、読みやすさのため白を 15 % 混ぜた色で印を塗った。UE では logo/ の白を材で塗ってもよい(同じ色の数)。
  - ディレクターの読み(未承認): 「チーム色付き」= 印そのものと、ひし形の線をチームの色にする(ラフ G の味方の列と同じ見え)。**敵の頭上の印は言われていないので、ひし形のロールの印 v5 のまま**と読む。
  - 確かめの画 = outputs/ref/hud4_role_logo_v1_team_check_20261214.jpg(試合画面の味方の列と撃破の札 / 部品の上の味方の列の青と赤・復帰の輪の赤と青・名札)。

### 2.17 HUD4: リスポーン待ちの画面(Ric 2026-12-14 02:11)

- 原文:「今つくったパーツを利用してリスポーン待機時の画面を作成してください。倒されました。(真ん中数字)下段:リスポーンします。といったメッセージの方向性で。アレンジも可能です。ただ文字の大きさや配色、光感、意匠は保ってください。UE側のゆっくり点滅させるのも考えています。」
- 参考に添付された画面(別のゲームの「対戦が見つかりました」の画面)は、言葉で向きだけ取った = 大きく太い色の見出し・真ん中に大きな白い数字・淡い光・暗くぼかした背景。形は写さない。参考の画は ChatGPT に渡さず、リポジトリにも zip にも入れない。
- 作り v1(ディレクターが HUD4 の部品とロールのロゴで組んだ・画像生成は使っていない):
  1. 見出し「倒されました」= 太い黒のゴシック 140 px(1080 の画面)・淡い光 2 重・色 = 倒した敵のチームの色(相手が居ない時は白)。
  2. 復帰の輪の上のひし形の台 = 倒した敵のロールのロゴ(チームの色)。台の左の線にロール名・右の線に名前。
  3. 真ん中 = 残り秒の数字(白・Chakra Petch の太い斜体 120 px)。復帰の輪と、自チームの色の弧(残りに合わせて減る)。
  4. 下段「リスポーンします」(白・38 px・ゆっくり点滅)。その下に小さく「[R] ストアで出撃の準備ができます」。
  5. 背景はぼかして暗く。上の得点・左上の味方の列と撃破の札・右上のストアはぼかさない(待ちの間も読めて買える)。
  - アレンジとして足した物 = 2 の倒した敵のロール名と名前・4 の案内の行。
- 部品 = XGEAR_HUD4_respawn_v1(焼いた字は 2 倍・置く場所は layout.json の 1920 × 1080 の座標)。復帰の輪は HUD4 の respawn_ring の形をこの画面の大きさで描き直した。
- 動きの案(docs の動きの決まりに合わせた): 倒された時 = 背景 300 ms → 見出し 1.06 → 1.0 倍 250 ms → 輪と線と台を 60 ms ずつずらす(全部 減速)/ 数が替わる時 1.10 → 1.00 倍 160 ms / 弧は等速で減る / 下段の点滅 = sine・1.6 秒で 1 往復・100 % ↔ 35 % / 0 秒で全体を 250 ms(加速)で消す。
- 見た画 = outputs/ref/hud4_respawn_screen_v1_A_20261214.jpg(見本)・hud4_respawn_screen_v1_check_20261214.jpg(A 青チーム・B 赤チーム・C 相手なし・点滅の明暗)・hud4_respawn_screen_v1_motion_20261214.mp4(4 秒・数の替わりと点滅)。
- 🔴 一問一答(Ric 2026-12-14): 見出しの色 = **倒した敵のチームの色**(相手が居ない落下などの時は白)/ アレンジで足した物(倒した敵のロール名と名前・[R] ストアの案内の行)= **両方残す**。
- 画面の全体(配置・大きさ・点滅の数)の判定は確認部屋で入れた後。点滅の数(1.6 秒で 1 往復・100 % ↔ 35 %)は UE の口で詰める。

### 2.18 作戦会議の画面(出撃前・ロール選択を含む)(Ric 2026-12-14 02:31)

- 原文:「出撃前の作戦会議画面を今回作成の意匠をリファレンスとして作成してください。跡が残るポインター(押すと着画)で軌道の打ち合わせ(1分で短縮可能)と、作戦の簡単なステッカーを用意してマップでリアルタイムに描画できるシステムにしてください。さらにロール選択画面は、当作戦会議中に行えるものとします。」
- 同じ時の判定: リスポーン待ちの画面 =「アレンジまで最高」「試合画面に一枚暗い板を足しているのが特に良いポイント」「完全再現したい」→ 暗い板を部品にした(XGEAR_HUD4_respawn_v1 の plate/・重ねる順は README と layout.json)。
- 見本 v1 = outputs/ref/hud4_meeting_screen_v1_20261214.jpg(ディレクターが HUD4 の部品・ロールのロゴ・新しいステッカーで組んだ)。
  - 上: 見出し「作戦会議」(太い黒のゴシック・自チームの色・淡い光)/ 右上に出撃までの秒(リスポーンの輪の言葉)と「全員の準備完了で短縮」/ 左上にモードと盤面の名前。
  - 左: チーム 5 人(ロールのロゴ・名前・準備完了・ロールを選んでいる人は点線のひし形と「?」)/ ステッカーの棚 8 個(1〜8 のキー)/ 操作の案内。
  - 真ん中: 盤面(すりガラスの板・薄い方眼)。味方の軌道 = 自チームの色の線 + 先の矢印 + 描いた人のロールの印。置いたステッカー = チームの色の六角 + 置いた人の名前。味方のポインター = 矢印 + 名前の札(ロールの印)。押している間は指先に輪。
  - 右: ロールの札 5 枚(自分の選択 = チームの色の枠・「選択中」/ 味方が選んだ = 灰 + 名前 / 空き)+「準備完了」(Space)。
  - 背景 = 試合の画をぼかしてリスポーンと同じ暗い板。
  - 🔴 盤面の図は仮。UE では盤面を真上から写した画を CC が作って使う(自チームの出撃を下にする)。
- ステッカー 8 種(ChatGPT のチャット「戦術マップステッカー作成」・添付 = 自社のロールのロゴだけ・ロールのロゴと同じ白い絵記号を六角に入れた)= 1 攻める(交差した刃)/ 2 守る(城壁)/ 3 集合(旗)/ 4 注意(三角の !)/ 5 敵(照準)/ 6 待ち伏せ(目)/ 7 レリック(宝石)/ 8 回り込む(U ターンの矢印)。確かめの画 = outputs/ref/hud4_meeting_stickers_v1_20261214.jpg。
- 🔴 一問一答(Ric 2026-12-14): 「1分で短縮可能」= **会議は 60 秒・味方の人が全員「準備完了」を押すと残り 5 秒に縮む**(bot はいつも準備完了)/ 線とステッカー = **会議の間ずっと残り、出撃で消える**(自分の物は Z で 1 つ戻す・C で全部消す・右クリックで 1 つ消す)/ 意匠と配置 = **このまま合格**。
- ディレクターの読み(未承認): 時間切れでロールを選んでいない人には空いているロールを自動で当てる / ロールの取り合いは前の決まり(docs/78 §5f-4)のまま = 人が優先・bot が譲る・人どうしは先に選んだ人 / オンラインの線の送り方(点を間引く・1 人の上限)は CC が帯域を測って決める。
- 部品 = XGEAR_HUD4_meeting_v1(ステッカーの絵 8・変わらない字 47 枚を 2 倍で焼いた物・layout.json = 形と数・決まり・動き)。板と枠は HUD4 のすりガラスの材で UE が描く。

### 2.19 動く HUD の演出の洗い出し(参考の動画から・Ric 2026-12-15 03:39)

- 原文:「現在、HUD は固定されたものが多いと思いますが、それだと味気ないため以下の事を行います。添付したリファレンス動画から、できる限りの情報を取得し X-gear の演出に適用できそうな箇所を割り出してください。私の気づいた点では ・38 秒あたりからの秒数カウント・小数点込み、遷移のなめらかさ ・50 秒付近の地点縮小の HUD バナーの出現の仕方(動き)・1 分 6 秒当たりのチャンピオンの演出(派手、嬉しさを呼び起こす UX)上記などです。他にもあなたが気づいたことなどあれば挙げてみてください。」
- 参考の動画 = 別のゲーム(バトルロイヤル)の試合の終盤の録画(Ric の手元・97 秒・30 fps)。🔴 取るのは「時間・順番・層の重ね方」だけ。形・字・色・言葉は写さない。動画と、そこから切り出した画はリポジトリにも ChatGPT にも入れない。
- 測り方 = ディレクターがコマを切り出して数えた(30 fps なので ±1 コマ = ±33 ms)。

#### A. 秒読みの変身(38〜50 秒)
- 10 秒より前 = 地図の下の小さな行(丸い印 + 分:秒)。
- 残りが 9 秒台に入った直後に、**その丸い印そのものが大きな円の札へ育つ**。動き出し → 円が見える 0.23 秒 → 数が見える 0.43 秒 → 外の細い輪まで揃う 0.73 秒。分:秒の字は最初の 0.1 秒で消える。
- 札の中 = 上に小さな見出し・真ん中に大きな整数・その右下に小さな 2 桁の小数。**小数は毎コマ変わる**(1/100 秒の桁まで実時間で減る)。外に警告の色の細い輪。
- 0.00 で約 0.6 秒止まる → 約 0.3 秒で溶けて消える。**消えている最中に次の帯(B)が出始める**(重なり約 0.4 秒)。秒読みの終わりと次の知らせがつながって見える。

#### B. 出来事の帯(49〜53 秒・上の真ん中)
- 0.00 秒: 上の細い線が真ん中から出て左右へ伸びる(約 0.23 秒・減速)。下の線は 1 コマ遅れて同じく伸びる。
- 0.32〜0.42 秒: 暗い半透明の板(両端が斜め)が現れる。
- 0.47〜0.62 秒: 字が現れる。
- 0.49〜0.95 秒: 板の左右に斜線の飾りが走って消える。出ている間も時々斜線が走る。
- 約 3.1 秒保つ。
- 消える = 字が先に溶け、板と線が続いて消える(約 0.2 秒)。入り(約 0.6 秒)より出が短い。

#### C. 勝利の演出(65〜90 秒)
- 0.00 最後の撃破 → 0.10 秒で **HUD が全部一瞬で消える**。
- 0.20〜0.27 白い半透明の斜めの帯が右から左へ走る → 0.30〜0.33 帯が数本重なり、色の板が滑り込む。
- 0.37 題字が出る(小さな前置きの行 + 大きな題字・上下に細い線)。
- 0.43〜0.63 題字の後ろで光が爆ぜ、題字の上を光の筋が左から右へ走る。
- 0.67〜0.75 斜めの縞の飾りが足される → 0.88〜1.0 画面を横切る稲光の線。
- 1.08 カメラが一人称から、自分の姿を映す引きのカメラへ切り替わる(題字は残る)。
- 約 2 秒保つ → 2.35 下の真ん中に小さな印と小さな題字の札が先に出て、大きな題字が 0.2 秒で溶ける = **大きな知らせが、残る小さな印へ畳まれる**。
- その後 = 小さな印を出したまま約 8 秒 → 仲間が並んだ場面(約 10 秒)→ 結果の画面(暗い板・順位・仲間の札)。

#### D. ほかに気づいた物
1. 右上の知らせの行(敵のシールドを割った時)= 名前だけ色を変える。新しい行が上に入り、古い行が下へずれる。数秒で薄れて消える。
2. 与えたダメージの合計の数 = 当てるたびにその場で一気に増える。
3. 妨害を受けた時(54〜58 秒)= 画面が白く飛んだ後、HUD そのものが走査線のように乱れ、約 2 秒で戻る。
4. 危険な場所にいる間 = 画面の縁だけが赤く、六角の粒と稲光が縁を走る(真ん中は見える)。
5. 武器そのものの画面に弾の数(体の中の UI)。
- なめらかさの作り(A〜C に共通)= ① 同じ物が姿を変える(目が追える)② 層を 0.1〜0.2 秒ずつずらして出す(線 → 板 → 字 → 飾り)③ 入りより出が短い ④ 次の知らせと重ねて受け渡す ⑤ 数は毎コマ変わる小数で連続して見せ、整数の桁は飛ばさない。docs の動きの決まり(長さの表・層・緩急)と合う。

#### 🔴 入れる物(Ric 2026-12-15 一問一答)
- 主: **出来事の帯**(B)・**勝利の演出**(C)・**秒読みはリスポーンで適用**(A の作り = 小数 2 桁を毎コマ・印が札へ育つ変身・0 で止まって次の知らせへ受け渡す、をリスポーン待ちの画面の秒読みに使う。試合の時計には使わない)。
- ほか: **シールドを割った知らせの行**・**ジャマーの妨害で HUD が乱れる**・**危険の時の画面の縁**・**与えたダメージの合計**(D の 1〜4)。武器の中の UI(D の 5)は入れない。
- どれも HUD4 の形と色(白い線と節の丸・すりガラス・強い色は情報の所だけ)で作り直し、時間と順番だけ借りる。見本(動き付き)をディレクターが作り、Ric が見てから CC に渡す。

#### 動きの見本 v1(Ric 2026-12-15 03:48「では Gptimage でパーツを書き出して疑似的にアニメーションを作成して下さい。」・Ric の判定待ち)
- 部品 = XGEAR_HUD4_motion_parts_v1.zip(ChatGPT のチャット「HUDパーツ画像作成」・HUD4 の部品の見本だけを添えた・字なし)。背景 = HUD4 の見本の場面(新しいロールのロゴ入り・下の中央の古い購入の帯は消した)と、ChatGPT で作った「HUD を消した場面」「勝利の時の自分の機体のカメラ」(チャット「Remove HUD and UI」)。
- 見本(outputs/ref/・1920 × 1080・30 fps):
  1. hud4_motion_banner_v1_20261215.mp4 = 出来事の帯。上の真ん中(y 300)。線が真ん中から伸びる 0.23 秒(下の線は 1 コマ遅れ)→ 板 0.30〜0.42 秒(横 0.94 → 1.0 倍・下にすりガラス)→ 字 0.45〜0.62 秒(左から開く)→ 斜線 0.48〜0.95 秒(保つ間に 2 回走る)→ 保つ → 字が先に消え(0.12 秒)、板と線が真ん中へ縮む(0.18 秒)。2 本目 = 自チームのコア制圧(字を自チームの色)。
  2. hud4_motion_respawn_countdown_v1_20261215.mp4 = リスポーンの秒読み。3 秒より上 = 整数だけ。3 秒で小数 2 桁が右下に入り(0.25 秒)、外に細い白い輪が広がる。小数は毎コマ。0.00 で 0.5 秒止まる → 輪と数と倒した相手の印が 0.9 倍へ縮みながら溶ける(0.3 秒)→ 重ねて真ん中に「出撃」の帯が組み上がる → 暗い板が 0.25 秒で消えて試合へ。
  3. hud4_motion_victory_v1_20261215.mp4 = 勝利(VICTORY・上に CORE CONQUEST)。HUD が一瞬で消える + 白い閃き 0.12 秒 → 光の帯が右から左へ 2 本(0.10〜0.27 秒)→ 題字の板が右から滑り込む(0.20〜0.32 秒・下にすりガラス)→ 題字が 1.12 倍から(0.27〜0.39 秒)→ 題字の後ろで自チームの色の光が爆ぜる(0.33〜0.75 秒)+ 光の筋が左 → 右(0.36〜0.56 秒)→ 斜めの縞(0.45 秒〜)→ 画面を横切る自チームの色の線(0.60〜0.97 秒)→ 0.98 秒で自分の機体のカメラへ切り替え → 保つ(光の筋が 2 回)→ 3.0 秒から 0.32 秒で題字の塊が縮みながら下の真ん中へ動き、小さな札(ロールのロゴ + VICTORY)に畳まれる。
  4. hud4_motion_small_v1_20261215.mp4 = ほかの 4 つ。
     - 与えたダメージの合計 = ストアの下の右(y 322)の板。当てるたびに数が一気に増え、1.08 倍 → 1.0 倍(0.12 秒)と板が一瞬光る。
     - シールドを割った知らせの行 = その下に右寄せ。[敵のロールのロゴ][名前 = 敵チームの色] のシールドを割った。新しい行が上に入り(右から 24 px 滑り込む 0.18 秒)、古い行が下へずれる(0.18 秒)。4 秒で薄れる。
     - ジャマーの妨害 = HUD の塊ごとに横のずれ・色のずれ・走査線・欠け・ちらつき(0.08 秒で最大 → 0.45 秒保つ → 2.0 秒までに戻る)。体力の板は弱め(0.45 倍)で数は読める。体力の板の上に「妨害」の札(ジャマーのロゴ)。
     - 危険の時の画面の縁 = 縁だけ暗くし、いちばん外に細い光と六角の線と稲光が走る。1.0 秒ごとに脈打つ。真ん中は残す。見本の色 = 白(赤と青はチームの色なので使っていない)。
- ディレクターの読み(未承認): ① 知らせの行とダメージの板は R のストア画面の説明の欄と場所が重なるので、R の画面の間は隠す ② 危険の縁の色は白を推す(Ric の目)③ 部品は見本の大きさなので、採用したら大きく作り直すか UE で線を描く。

#### 🔴 動きの見本 v1 の判定(Ric 2026-12-15 04:14)
- 原文:「本当にあなたは素晴らしいです。文句なしの 300 点のクオリティです。・知らせの行とダメージの板は、R のストア画面を開くと説明の欄と同じ場所に重なる問題は R の画面の間は隠す方でお願いします。・リスポーン時間は 5 秒から小数点込みでお願いします。」
- 4 本とも合格(出来事の帯・リスポーンの秒読み・勝利・ほかの 4 つ)。危険の縁の色 = 見本のまま白(言及なし = 見本どおり)。
- 知らせの行と与えたダメージの板 = **R のストア画面の間は隠す**(閉じたら戻す)。
- リスポーンの秒読み = **残り 5 秒から小数 2 桁**(5 秒より上は整数だけ)。見本を作り直した = outputs/ref/hud4_motion_respawn_countdown_v2_20261215.mp4(6 → 5 → 4.97 …)。v1 の 3 秒は使わない。

### 2.20 ミニマップの縮尺(Ric 2026-12-15 04:14・一問一答)

- 原文:「現在マップの縮尺が低く、視認性が悪いです。ただ拡大しすぎると全体が分かりづらくなってしまう良いトレードオフ解決案はありますか。」
- 考え方(ディレクター): 1 つの縮尺で全部を見せない = 近くは大きく、遠くは「どこにあるか」だけ。
- 🔴 入れる物(一問一答):
  1. **寄せる + 自機を下寄せ + 縁に留める** = 縮尺を今の約 2 倍に寄せる / 自機を円の真ん中より下(約 3 割下)に置いて進む先を広く見せる / 範囲の外のコア・レリック・サブ拠点・味方は円の縁に方向と距離つきで留める。
  2. **長押しで全体の地図** = **M を押している間**だけ、画面の真ん中に大きな全体図を半透明で出す(作戦会議の盤面に使う真上の画を流用・docs/94 §2.18)。移動はできる(ディレクターの読み・射撃と照準の扱いは CC が案を出して Ric が見る)。
  - 共通: 印の大きさは縮尺に関係なく一定 / 地図の絵は道・壁・段差の線だけに減らす。
- 入れない物: 速さで縮尺が変わる・真ん中だけ拡大して外側を縁へ縮める(魚眼)。
- 🔴 未確認: 今のミニマップが映している範囲(何 m)・向き(北が上か、自機の向きが上か)・描いている物。次の CC への文でまず報告させる。「自機を下寄せ」は自機の向きが上の地図で効く(北が上のままなら、向きの扱いを Ric に聞く)。

#### リスポーンの秒読み: 小数が入る瞬間の連動(Ric 2026-12-15 04:22)
- 原文:「リスポーン残り 5 秒の小数点追加時には HUD にも可変的なパーツで連動した動き(追加直後)を出してください。」
- 見本 v3 = outputs/ref/hud4_motion_respawn_countdown_v3_20261215.mp4(v2 の代わり)。残り 5.00 秒(= 小数が入る瞬間)を 0 として:
  - 小数 2 桁が右下に入る(0〜0.25 秒)+ 外に細い白い輪が広がる(v2 のまま)。
  - 輪の左右の節の線が外へ 22 px 伸びて(0〜0.16 秒・減速)戻る(0.16〜0.42 秒)。伸びる間は線が光る(0.30 秒で消える)。
  - 輪の上を光が一周する(0〜0.35 秒)。
  - 輪の下に残り秒の目盛り 5 本が 0.04 秒ずつずれて現れる(0.05〜0.33 秒)→ 1 秒ごとに 1 本ずつ暗くなる(0.12 秒)= 残りの 5 秒を数で見せる。
- ディレクターの読み(未承認): 目盛りの位置 = 輪(半径 118)と外の輪(144)の間・下側の弧(50°〜130°)。

### 2.20 の見本の画(Ric 2026-12-15 04:22「イメージ画像は見れますか」)
- outputs/ref/hud4_minimap_scale_compare_20261215.jpg = 今の縮尺(全体が入る・北が上)と、入れる案(寄せる約 2 倍 + 自機の向きが上 + 自機を 3 割下 + 範囲の外の目標を縁に留める)の比べ。場面 = 自分(アサルト)が南西からコアへ向かう。前方の縁にコア(210m)・右の縁にレリック(430m)・範囲の外の味方は小さめの印で縁に。縁の印どうしは角度で離す。
- outputs/ref/hud4_minimap_new_ingame_20261215.jpg = 入れる案を試合の画面に入れた所。
- outputs/ref/hud4_minimap_fullmap_M_20261215.jpg = M を押している間の全体の地図(北が上 = 自チームの出撃が下・背景はぼかして暗く・上の得点と左下の体力の板は残す・場所の名前・味方と見えている敵の印・自分の向きの扇)。
- 🔴 盤面の線は CC の真上の図(EXT0)の形からディレクターが描いた仮の図。距離の数(外の環の半径 300 m)も仮。
- ディレクターの読み(未承認): 小さい地図は自機の向きが上(回る)・全体の地図は北が上(回らない)の 2 つで分ける。

#### 🔴 判定(Ric 2026-12-15 04:33)
- 原文:「リスポーン 5 秒 HUD 演出素晴らしいです。動いたパーツは戻らずにそのままの方がいいです。マップ合格です。」
- リスポーンの秒読みの連動 = 合格。**動いた部品は戻さない** = 左右の節の線は外へ 22 px 伸びた位置のまま 0 秒まで残る(線の光だけは 0.30 秒で消える・目盛りと外の輪も残る)。見本 v4 = outputs/ref/hud4_motion_respawn_countdown_v4_20261215.mp4(v3 の代わり)。
- 地図(§2.20 の見本 2 枚)= 合格。小さい地図 = 寄せる約 2 倍 + 自機の向きが上 + 自機を 3 割下 + 範囲の外の目標を縁に留める / M を押している間 = 北が上の全体の地図。

### 2.21 HUD の 4 段の確認部屋の判定(Ric 2026-12-15 05:14)

- 原文:「実装確認しました。…全体の所感としては素晴らしいです。ただ何点かフィードバックがあります。・スキルアイコンが小さいです。少し視認性にかけるのでもう少し大きくしてください。感覚的には右の右クリックゲージくらいです。ただ枠をとったのは良いと思います。すっきりしました。・ハッシュとアイテム表示部分のあたりが大きすぎます。全体的にコンパクトにしてください。・コア制圧拠点可視化のアイコン(得点板の下)が大きすぎます。リファレンス画像のようにコンパクトにしてください。よく見ると切り出しが甘い箇所が何点かありますが、これは見えの確認の段階でしょうか。それであればよいのですが、確認してください。」
- 確認の画 = Ric の確認部屋の写し(1604 × 902)。ディレクターが 1920 幅にそろえて見本(hud4_store_icons_v5_mock_20261214.jpg)と比べた。
- 🔴 直す物:
  1. スキルの絵 = 今の約 1.3 倍(1080p で一辺 約 86 px = 右クリックのゲージの円の直径くらい)。枠なしのまま(Ric:「枠をとったのは良い」)。キーの札と間隔は絵に合わせて広げ、HP の板と地図にぶつけない。
  2. 右上のハッシュの板とアイテムの欄 = **今の 0.75 倍**(一問一答)。字(残高・値段・キー)も一緒に縮める。確認部屋で倍率を変える口を持つ。
  3. 得点板の下のコアと拠点の印 = 見本の大きさ(今の約 0.65 倍・1080p で一辺 約 34 px)。見本のように細い線と淡い光にし、中の暗い塗りの板を薄く。間隔は今のまま近く。
  4. 切り出しの甘さ = 見えの確認の段階ではなく不具合(ディレクターの見立て): すりガラスのぼかしが**四角のまま**で、部品の板の形(mask)に切れていない。見える所 = HP の板(左と上に四角の縁)・撃破の札の行(四角い板)・上の得点板(全体が 1 枚の四角い板)・ハッシュの板と地図(線の外へはみ出し)。見本にはこの四角は無い。
- ディレクターの見立て(未承認): ほかは見本どおり(ロールのロゴの置き場・ストアの買えない時の暗さ・リスポーンなど)。0 HSH の時にハッシュレート(+50/s)が出ていない = ガワで経済が無いため(購入の仕組みを入れる時に戻す)。

#### 🔴 動く HUD の細部(Ric 2026-12-15 一問一答)
- 出来事の帯で知らせる物 = **レリックの出現・取った・奪われた / コアとサブ拠点の制圧と奪われ / 可動橋が倒れる・終盤の暗闇**(ギャザーは帯にしない)。
- 危険の縁 = **シールドが 0 で体力が 30 % 以下**の時。強さは残りの体力に合わせる。色は白。
- 与えたダメージの合計 = **試合の始めからの合計**(倒されても減らない)。

### 2.22 HUD4b(段 F・G・H)の確認部屋の判定(Ric 2026-12-16 01:01)

- 原文:「OKです、おおよそ合格です。・戦術+ロール選択画面＝文句なしの出来です。・リスポーン待機画面=全て合格ですが、追加要素として「倒されました」の文字は2秒間に1回のペースで点滅するようにしてください。・試合の通常HUD=アイテムアイコンの大きさなど合格です。ただしパーツの切り出しが全体的に甘いです。切り出す時は定規のように直線で切り出してください。」
- 確認の画 = Ric の確認部屋の写し 3 枚(作戦会議 / リスポーンの秒読み 3.95 / 試合の通常の画面。HP の板の右端と地図の枠の右上に赤い丸)。
- 合格: 作戦会議とロール選択 / リスポーンの画面の全部 / §2.21 で直したアイテムの絵の大きさ・ストアの 0.75 倍。
- 🔴 リスポーンに足す物 =「倒されました」の点滅(一問一答 = **ゆっくり明暗**): 2.0 秒で 1 往復の滑らかな明暗(sine)。一番暗い時も約 35 % 残して読める。字の後ろの光のにじみも一緒に脈打つ。入りの動きが終わってから始め、小数が入る 5 秒の後も続け、出る時に止める。
- 🔴 切り出しの甘さ = 部品の画の不具合(ディレクターの見立て): v2 の板の形(mask)を AI の画の輪郭からなぞったので、縁が波打ち、節の丸の所でふくらむ。線も AI の手描きのまま = HP の板の右端の線と地図の枠の上の線が途切れている、棒の上に薄い描き残しがある。
  → 一問一答 = **ディレクターが定規の線で描き直す**(部品 v3)。直線と円だけで描き、板の形は線から決まった幅で外へ平行に出す(角は尖らせる)。名前・大きさ・層(parts / masks / glints / parts_red)は v2 と同じで差し替えるだけ。2560 用の 2 倍の版と、頂点の表(JSON)も付ける。
- 🔴 勝利の題字 VICTORY の書体 = **Chakra Petch に戻す**(一問一答・見本と HUD の決まりどおり。書体を増やさない)。
- 🔴 確認部屋で触れなかった切り替え = **全部 CC の推しのまま**(一問一答): 帯の板 = ぼかさない暗い半透明(`xgear.CCH4BandGlass 0`)/ 秒読みの後の暗さ 約 1.3 秒(`xgear.CCResp4AfterK` = 見本どおり)/ 名前の字間 = 今のまま(`xgear.CCHudTrackAll 0`)/ 妨害の重さ +1.4 ms = 受ける / M の全体図の間は照準と射撃を止め、帯などを隠す。
- ディレクターの見つけた物(確認部屋の 3 枚目・未承認): 左上の撃破の札の「HARROW」の上に別の字が重なって読めない。その上に金の印(レリックの印に見える)が味方の列と撃破の札の間に重なっている。原因は CC が名指しする。

#### 部品 v3(ディレクター 2026-12-16・§2.22 の「定規の線」)
- 渡した物 = outputs/XGEAR_HUD4_parts_v3.zip(README・比べの画 ref/・描いたスクリプト src/ を含む)。比べの画 = outputs/ref/hud4_parts_v2_v3_compare_20261216.jpg / hud4_parts_v3_ingame_compare_20261216.jpg(上 = v2・下 = v3)。
- 35 部品を直線と円だけで描き直した。名前・PNG の大きさ・層の有る無しは v2 と同じ(照合で違い 0)= 差し替えるだけ。板の形 = 外の線を線の太さの半分だけ外へ広げた形(すりガラスが線の外へはみ出さない)。節の丸の中はすりガラスからくり抜く。
- 足した物: 2 倍の版(x2/)・棒の無い版(parts_nobar/)・ストアの殻の 3 つ(store/ = item_slot の形から作った物)・頂点の表(vertices/)。
- 形を変えた所: HP の板の右の辺の線を足した / 地図の枠を左右対称にした(上の真ん中の切れ目と下の開きは意匠として残す)/ 節を線の角の上に置いた / 右の端を「>」で閉じた(ally_row・relic_tag・currency_plate)/ 行の間隔を 65 px ちょうど(ally_list4)。細部は zip の README。
- ディレクターの読み(未承認): 合否は確認部屋で Ric が見る。画素の基準は v3 の合格の後に 1 回。
- 部品 v3.1(Ric 2026-12-16 11:38 の一問一答 = 線を節まで伸ばす): 自分の板(player_panel)の左下で、左の内の縦の線を左下の節まで通した。player_panel の parts / parts_red / parts_nobar の 1x と x2 の 8 枚だけ(masks と glints は同じ)= outputs/XGEAR_HUD4_parts_v3_1_patch.zip。比べの画 = outputs/ref/hud4_parts_v3_player_panel_corner_20261216.png。

### 2.23 HUD4c・HUD4d の確認部屋の判定(Ric 2026-12-16 12:08)

- 原文:「実装確認しました。細かい点を除いておおよそ合格です。すりガラスのはみだしは無かったです。・xgear.CCH4BandGlass 1 違いがわからなかったので判断用の画像をください。・xgear.CCResp4AfterK 0.5 で進めてください。・xgear.CCHudTrackAll 1 行間は拡げずに今のままで進めてください。ただ、味方のシールド残量も見れるようにしてください。つまりスペースの追加です。シールドゲージの横幅はHPゲージと同じで、縦の長さは半分で良いです。・「倒されました」の点滅はパーティクルの最大量が多すぎます。(添付3枚目参照)パーティクルは控えめにし、文字自体を2秒間隔で点滅させてください。・得点版の下のサブとコア拠点のアイコンは、サブ拠点を少し小さくしてください。そしてサブ拠点2つのアイコンを少し上にずらしてください。(添付2枚目参照)・添付2枚目上のコアとサブ拠点のアイコンの下の制圧ゲージがはみ出ているので修正してください。」
- 合格: すりガラスのはみ出し無し(部品 v3)。ほかも細部を除いておおよそ合格。
- 🔴 出来事の帯の板 = **0 のまま**(ぼかさない暗い半透明)。判断用の画 = outputs/ref/hud4_band_glass_0_vs_1_20261216.jpg(ディレクターの見本で描いた物。後ろに細かい物がある時だけ差が出る)。
- 🔴 秒読みの後の暗さ = `xgear.CCResp4AfterK 0.5`(既定にする)。
- 🔴 名前の字間 = 今のまま(`xgear.CCHudTrackAll 0`)。
- 🔴 味方の行にシールドの棒を足す: 横幅 = HP と同じ・高さ = HP の半分・行を高くする(スペースの追加)。一問一答 = 色は C(自分の板と同じ配色 = **HP 緑・シールド チーム色**)、ただし **シールドを HP の上** に置く。→ 部品 v3.2(ally_row 406 × 100・ally_list4 347 × 348)。判断用の画 = outputs/ref/hud4_ally_shield_options_20261216.jpg、決まった形 = outputs/ref/hud4_ally_row_v3_2_20261216.jpg。自分の板(HP が上・シールドが下)は今のまま(Ric の言葉は味方の行だけ)。
- 🔴「倒されました」: Ric の言う「パーティクル」= 字の後ろの光のにじみ(と粒)。控えめにする。字そのものを 2.0 秒で 1 往復の sine で明暗させ、一番暗い時の不透明度 = **0.20**(一問一答。§2.22 の 0.35 から変更)。
- 🔴 得点板の下の拠点の印: サブ拠点(左右の 2 つ)を少し小さく、少し上へ。コアの印(真ん中)はそのまま。ディレクターの数(未承認・確認部屋で見る)= サブを今の 0.8 倍、中心を 1080p で 6 px 上へ。
- 🔴 制圧の棒(得点板の下の 0 %〜100 %)の中身がはみ出す: 中身の色の棒・争奪中の金の線・白いつまみが、v3 の枠(capture_bar)の外へ出ている(左右の尖った端と、端の節の線の上まで伸びる)。枠の内側の形に収める。
- 🔴 部品 v3.3(Ric 2026-12-16 13:01「パーツの切り出しの良いリファレンス画像がみつかったのでこれを活用してください」→ 一問一答 = C): 参考の画(他のゲームの画)から取ったのは描き方の 2 つだけ。① 線と板の縁を画素の境にそろえる(線の太さを整数に = 主 2 px・金具 3 px・細 1 px)② 板の一番外の 1 列に白 45 % の 1 px の線(線の無い縁も閉じる)。形・字・色は取っていない。参考の画は outputs にもリポジトリにも置いていない。→ outputs/XGEAR_HUD4_parts_v3_3.zip = 部品の全部の組(v3 と v3.1・v3.2 の差分を全部置き換える)。比べの画 = outputs/ref/hud4_parts_snap_hairline_options_20261216.jpg。

### 2.24 HUD4e の確認部屋の判定と、撃破の知らせ(Ric 2026-12-16 23:14)

- 原文:「全てOKです。・味方の HP が 25 % 以下で赤くなる。赤チームの時にシールド(赤)と見分けがつくか＝未確認です。判断用の画像をください。・撃破したときに中央に”敵の名前　撃破”というキルメッセージを出してください。やられた場合も敵の名前をリスポーンカウントと被らない位置に表示してください。・」(3 つ目の項目は空)
- 合格: HUD4e の確認部屋の全部。→ CC の推しのまま確定: 味方の列と自分の板は 1080p で等倍 / 制圧の棒の白い玉は枠の内側で切った形(上下が平ら)/ 下段「リスポーンします」は 0.35 / 光の振れ幅 = 字の半分 / 3 人以下の行の間隔 78 px / ブーストの計器と基金の帯も枠に収める。
- 🔴 味方の HP が 25 % 以下の色 = **琥珀 #FFB030**(一問一答 B。今の赤だと赤チームでシールドの棒と同じ色になる)。判断用の画 = outputs/ref/hud4_ally_lowhp_options_20261216.jpg。自分の板は言葉に無いので今のまま。
- 🔴 撃破の知らせ(一問一答): 画面の中央・**照準の少し下**(照準の中心 + 72 px)に「敵の名前 撃破」(名前 = 敵のチームの色・撃破 = 白)/ 続けて倒した時は **新しい方で入れ替える**。
- 🔴 倒された時: リスポーンの画面の **見出し「倒されました」の上**(1080p で縦 213 px)に、同じ板で「敵の名前 に撃破された」。秒読みの輪の上の小さな名前の行(ロール + 名前)は残す。倒した敵がいない時(落ちた等)は札を出さない(ディレクターの既定)。
- 板・字・動き = outputs/XGEAR_HUD4_kill_notice_v1.zip の README(見本の動き = outputs/ref/hud4_kill_notice_motion_v1_20261216.mp4、見本の画 = hud4_kill_notice_ingame / hud4_death_plate_respawn)。R のストアと M の全体図の間は、ほかの知らせと同じく出さない(ディレクターの既定)。

### 2.25 HUD4f の確認部屋の判定と、HUD の部品の基準(Ric 2026-12-17 12:14)

- 原文:「実装確認しました。ほぼ全て合格です。切り出しや配置、すりガラスのアプローチなど全て満点です。今後はこの基準で進めてください。1点、修正してください。・添付画像にあるように、リスポーン5秒前に展開されたUIと撃破されたロールアイコンが少し被っています。リスポーンカウントを下にずらすなどして被らないようにしてください。」
- 合格: HUD4f の全部(撃破の知らせ・入れ替え・倒された時の札・味方の低い HP の琥珀・書体 BIZ UDPゴシック Bold・札は見出しと一緒に消える)。
- 🔴 直す所: 残り 5 秒で広がる秒読みの輪の外の輪(細い線)が、上のロールの印の組(^ < 印 > v)に重なる。Ric の画(0.74 と 0.00)を 1080p に直して測ると、外の輪の上の縁 ≈ 495 px・印の盾の下の先 ≈ 501 px・下の「v」の下の先 ≈ 529 px で、約 34 px 重なる(ディレクターの測り)。→ 秒読みの輪の組(輪・左右の線・下段の 2 行)を下へずらし、どの瞬間でも、ロールの印の組の一番下と輪の組の一番上の間を 1080p で 10 px 以上空ける(目安 約 44 px 下へ)。
- 🔴 **HUD の部品の基準**(Ric「今後はこの基準で進めてください」= 以後の HUD と知らせの板はこれに合わせる):
  1. 部品は直線と円だけで、座標から描く(部品 v3.3 の src/ のスクリプト)。AI の画の輪郭をなぞらない。
  2. 線の太さは整数(主の線 2 px・角の金具 3 px・細い線 1 px)。縦と横の線は、縁が画素の境に乗る所に置く。斜めは 45°。
  3. すりガラスの板は、外の線の外の縁ちょうどで終わる。線の外へはみ出さない。
  4. 板の一番外の 1 列に 1 px の細い線(白 45 %)。線の無い縁も閉じる。節の丸の中はすりガラスからくり抜く。照りは 1 px で、細い線の 1 列内側。
  5. すりガラス = 後ろのぼかし + 白 6 % + 暗い色 #0A0E16 18 %(撃破の知らせと倒された時の札は 28 %)+ 照り 55 %。例外 = 出来事の帯の板は、Ric の決定(§2.23)どおり、ぼかさない暗い半透明(`xgear.CCH4BandGlass 0`)。(2026-12-17 15:06 訂正: 前の「知らせの板」が出来事の帯にも読めたため)
  6. 1080p では等倍で置き、置く位置は整数の画素。大きく伸ばす所は 2 倍の版を使う。
  7. 割って伸ばす板は、継ぎ目で 1 px の線が切れたり 2 重になったりしない。
  8. 板の中の物(色の棒・金の線・つまみ)は、枠の内側の形で切って収める。
  9. 他のゲームの参考の画からは描き方だけを取る(形・字・色は取らない。参考の画は outputs にもリポジトリにも置かない)。

### 2.26 RI1 の技の絵 3 つ(Ric 2026-12-20 00:31「OKです」)
- 物 = outputs/XGEAR_HUD4_skill_icons_ri1.zip: アサルト E = オーバードライブ(金・今の U22 に替わる)/ サポート Q = 回復の弾(黄緑のクラゲとロックオンの角・今のサポート Q の絵に替わる)/ ディフェンダー F = スローフィールド(割れた氷の板から氷の杭・今の U26 に替わる)。1254 四方・透明・角を落とした八角の板つき。
- 作り = ChatGPT のチャット「技能图标生成」(Ric の指示「絵はブラウザ操作で gptimage」)。見本 = 今の U26・U29 を描き方の見本としてだけ渡した。他のゲームの参照画は渡していない。確かめの画 = outputs/ref/hud4_skill_icons_ri1_check_20261220.png(今の U26・U29 と 256 / 128 / 64 で並べた)。
- 入れ方 = §2.10 と同じ(U51 の内側で切り抜き・下に暗い藍色の板)。番号と置き場は CC が今の決まりに合わせ、Ric に確かめる。前の絵は消さない。

### 2.27 🔴 スキンのしくみと、タイトルからの画面(Ric 2026-12-21 00:08・一問一答)
- 原文:「今後のシステムについての追加事項を伝えます。【スキンシステムの追加】・現在、機体の足元に円形のマークが付くことがあります。これはおそらく、ジャマ―による妨害時かアサルトのEキー使用時に付くものです。これを特定し、今後変更可能なスキンシステムにします。まずは現在、状態によるこのマークを特定および撤廃してください。撤廃後にはタイトル画面などにスキン変更の項目を用意し、変更可能としてください。この画像のマークは初期スキンとして誰でも付けれるものとしてください。現在CC実行中のため、タイトル画面からの各画面を作成してください。以前に作成したものがあれば一度見せてください。」(添付 = 試合の画・機体の足元に白と淡い紫の同心の輪と外へ伸びる刻みの印)
- 前に作った物(Ric に見せた): 今のゲームのタイトル(ガラスの板 1 枚・プレイ / 設定 / 終了 / 確認部屋)/ 体験版の画面の部品 v2(§2.11・12-01)/ 作戦会議の見本 v1(§2.18)/ リスポーン待ちの見本 v1(§2.17)。
- 一問一答(Ric 00:08 の後):
  - 意匠 = **HUD4 のすりガラスと線**(§2.25 の基準・試合の HUD・作戦会議・リスポーン待ちとそろえる)。
  - 作る画面 = **タイトルとメインメニュー・スキン・設定・遊ぶ形の選択**(作戦会議とリスポーン待ちは作済み)。
  - スキンの足元の印 = **いつも全員に見える・控えめに**(今の印より小さく薄く。スローフィールドやアサルトの奥の手の範囲の輪と取り違えない大きさと明るさ)。
  - 始めのスキンの種類 = **足元の印だけ**(初期の印 + なし。印は後で足せる作り)。
- 見本 v1(ディレクター作・2026-12-21)= outputs/ref/front_v1/: `A_title_menu.jpg`(タイトルとメインメニュー = プレイ 1 / スキン 2(NEW)/ 設定 3 / 終了 4 / 確認部屋 5 = 開発の版だけ・右下に装備中のスキン)/ `D_modes.jpg`(遊ぶ形を選ぶ = 練習・対戦(準備中 = ロビーの網の版まで)・確認部屋(開発の版だけ)+ 練習の設定 = bot の強さ・自チームの色・盤面 + 開始)/ `B_skin.jpg`(スキン = 種類のタブ「足元の印」・見本の窓(機体を印の上で回す・「スキンの画面の見え / 試合の中の見え(控えめ)」の切り替え)・一覧(なし・初期の印 = 装備中・今後追加の空き)・説明と装備のボタン)/ `C_settings.jpg`(設定 = 画質・音・操作・キーの割り当てのタブ / 画質の行)/ `flow_sheet.jpg`(4 枚の並び)。
  - 背景: タイトル = X-GEAR の絵(hero)・ほか = 試合の画をぼかして暗い板(リスポーン待ちと同じ考え)。
  - 字: 見本は Chakra Petch(英字・数字)+ Noto Sans CJK JP(日本語)。ロゴの字は見本の字 = UE では U101 のロゴの絵を使う。
  - 🔴 ディレクターの案(未承認): 設定の項目(表示のしかた・解像度・画質の段・フレームの上限・垂直同期・明るさ・視野の広さ)と練習の設定(bot の強さ・自チームの色・盤面)は仮 = CC が今ある設定と口から書き出して、Ric が決める。キーの割り当ての中身は、今のキーの表から CC が作る。
- CC への申し送り(今の段 RI1 段 1c が済んでから・Ric が見本を合格してから):
  1. 今の「状態で付く足元の印」を特定する(ジャマーの妨害の時か、アサルトの E の時か・どの口と資産か)。🔴 その印がゲームの状態を知らせる唯一の手がかりだったなら、消すと分からなくなる = 何を知らせていたかを書き、代わりの見せ方は Ric が決める。
  2. 状態で付く表示を撤廃し、同じ印を「初期の印」のスキンにする(誰でも使える)。「なし」も選べる。
  3. スキンのしくみ: 選んだ物を手元に保存・自分の機体に付ける・ほかの全員にも見える(網で配るのは入る時の番号 1 つ程度 = 網の監査)。試合の中は控えめ(小さく薄く・技の範囲の輪と取り違えない)。
  4. タイトルのメニューに「スキン」・スキンの画面(見本の窓で機体を回す)。

### 2.27a 🔴 タイトル画面 v2 =「PRESS ANY KEY」(Ric 2026-12-21 00:38・00:54・一問一答 01:00)
- 原文 00:38:「OKです。今回のロゴは採用せずロゴは以前の添付にあるパーツを使います。まずはタイトル画面を作成してください。ちなみにタイトル画面にはメニューは表示しないのでpress any keyなどの文字を表示させてください。」
- 原文 00:54:「U101_logo_xgear_title.pngは見当たりませんでした。その代わりに見つかったものを添付します。添付2枚目＝理想的なタイトル画面 添付3枚目、1枚目＝弊ゲーム会社のロゴ、これは起動画面に数秒間つけたいものです。添付4枚目＝ロード中の画面、ここに著名人のセリフなどを載せた画をつけたい。例：SF作家アーサー・C・クラークの「クラークの三法則」の第3法則「十分に高度な科学技術は魔法と区別できない」など。設定画面にて日本語と英語、の切り替えも検討している」
- 決まった事:
  - ロゴ = **U101**(作り直しの下書き 1・2 は不採用)。原本 = ChatGPT の画像の一覧「ネオンSFロゴ「X-GEAR」CORE CONQUEST」(1536×1024・透明)。小さいロゴ U102 と VS U103 の原本 =「ネオン輝くX-GEARとVSロゴ」(1536×1024・透明)。
  - タイトルにメニューは出さない。PRESS ANY KEY → キーでメインメニューへ(メニューの部分は見本 v1 の A)。
  - 理想の画 =「未来遺跡のX-GEARタイトル画面」(Ric 添付・ChatGPT の画像の一覧に同じ名前)。
  - 起動の画面 = **回路のタコ「OCTRON WORKS」→ 緑の輪の「OCTRON」の順**(一問一答)。
  - ロード画面 = 夜のハローベイスンの絵(5-1_start_v01・1672×941)+ **実在の人の言葉**(出典付きの候補 20 件ほどをディレクターが集め、Ric が選ぶ・訳は自前・発売前の権利の確認は Ric の側)。
  - 言語 = **今から日本語と英語を切り替えられる作り**(画面の字は全て UE の字で出し、絵に焼き込まない・字の表は String Table)。
- 意匠: タイトルは理想の画に従う = 体験版の画面の部品 v2(U121〜U123・§2.11)の光る縁の板。§2.27 で決めた「HUD4 のすりガラス」とは違う。メインメニュー以降をどちらにそろえるかは、メインメニューの見本で Ric に聞く。
- 見本 v2(ディレクター作)= outputs/ref/title_v2/: `title_v2_jp.png` / `title_v2_en.png` / `title_v2_motion_jp.mp4`(720p・入り → 待ち → キー → 出)。背景 = 理想から UI を消した画(ChatGPT「背景画像の作成」・1672×941)。
- 部品の表(1920×1080 の座標):

| 部品 | 元 | x, y, w, h | 備考 |
|---|---|---|---|
| 背景 | XGEAR_title_bg_clean_v1_src(1672×941) | 全画面(縦横比を保って覆う) | 1440p 以上では拡大で甘くなる → 後で判断 |
| 大きいロゴ | U101 原本の不透明の範囲を切り出して ×0.77 | 393, 30, 1135, 327 | 左右の中央 |
| 左上の札 | コードの板 + U102 ×0.45 +「/」(2px・白 85%)+ 遊ぶ形の名 | 0, 0, 600(EN 645), 64 | 札の幅は字に合わせる。JP = コアコンクエスト(Noto Sans CJK JP 25px)/ EN = CORE CONQUEST(Chakra Petch 斜体 26px) |
| PRESS ANY KEY の板 | コードの板(840×128・端は 45°) | 540, 850, 840, 128 | 主の字 = PRESS ANY KEY(Chakra Petch 斜体 SemiBold 48px・字間 0.20em・薄紫のにじみ)/ 副の字 = いずれかのキーを押してください(Noto Sans CJK JP Medium 23px・字間 0.14em・斜め 0.2 = UE は Render Transform の Shear)・副の左右に 1px の線。EN は副の行と線を出さず、主を板の縦の中央に |
| 版の札 | コード(左が矢の先) | 21, 1012, 188, 42 | 字 = 版の番号(ビルドから読む)。β は Chakra Petch に無い → UE の字の予備(fallback)で出す |
| © の札 | コード(右が矢の先) | 1599, 1012, 302, 42 | © OCTRON WORKS(Chakra Petch 斜体 20px) |

- 板の色: 縁 2px(水色 #62D3FE → 薄紫 #C7B6FF → 紫 #B07CFF の横の移り)+ その光のにじみ / 内側 1px 白 22% / ガラス 紺 #161B4E 86% → #2C2E86 74% → #3A30A8 80%(上から下)/ 上下の中央にひし形(11px)と光の筋 / 左の先に水色の光。線は整数の幅で画素にそろえる(§2.25)。
- 動き(VFX と HUD の動きの決まりに合わせる):
  - 入り: 背景 黒から 600ms(ease-out)/ ロゴ 300〜900ms(透明 + 大きさ 1.04 → 1.00)/ 左上と下の札 800〜1100ms / 板 900〜1250ms(透明 + 下から 12px)。
  - 待ち: 字だけ脈打つ(sine・周期 2.4 秒・主 40〜100%・副 55〜100%)。板は動かさない。
  - キーを押す: 板が白く光る(60ms で上がり 120ms で戻る)→ 200ms 後から 300ms で UI が消え(ease-in)、背景を 35% 暗く → メインメニュー。
- 🔴 ディレクターの案(未承認): 入りの途中(最初の 1.25 秒)でキーを押したら、入りを飛ばして待ちの形にする。
- ✅ Ric の判定(2026-12-21 01:10):「動画確認しましたOKdesu. 左上のロゴと文字は不要です。」→ 見本 v2 は合格。**左上の札(小さいロゴ U102 と遊ぶ形の名)は無し**(部品の表の「左上の札」の行は取り消し)。
- 起動の画面の見本 v1(ディレクター作・01:10 の後)= `boot_splash_v1.mp4` / 起動からタイトルまで続けた `startup_flow_v1.mp4`。1 枚ずつ 入り 500ms(ease-out)→ 保ち 1000ms → 出 350ms(ease-in)・保つ間に大きさ 1.00 → 1.02・最初の黒 300ms・2 枚の間の黒 250ms。画は画面を覆う形(16:9 に合わせて上下を切る)。緑の輪の画は JPEG(1536×1024)なので、発売の版ではより高い解像度の原本が望ましい。
- 部品の zip = `XGEAR_UI_title_v2.zip`(背景・U101 の切り出しと原本・U102/U103 の原本・板の PNG の等倍と 2 倍・起動のロゴ 2 枚・見本・作り方の py・README に座標と字と動き)。置くのは RI1 段 1c の結果の後のまとめに入れる。CC は UI の資産の規約にそろえて取り込む。
- ✅ Ric の判定(2026-12-21 01:21):「OKです。このロゴを先にします。起動画面の音をelevenlabで作成してください。」(添付 = `OctronWorks_Logo_LightOn.mp4`・1920×1080・24 コマ・4.7 秒・緑の OCTRON が灯る動画)→ 一問一答で **起動の順 = 灯る動画 → 回路のタコ「OCTRON WORKS」→ タイトル** に改めた(前の「回路のタコ → 緑の輪」を改める)。
  - 灯る動画の光り方(画の明るさで測った): 0.54 秒に 1 度目のちらつき(0.67 秒で消える)/ 0.83 秒に 2 度目(0.92 秒で一度暗く)/ 0.96 秒に点いて 1.3 秒でほぼ全開・1.9 秒で落ち着く / 4.7 秒まで保つ。動画には仮の音が入っている(0.5 秒・0.8〜1.0 秒に音・その後ゆっくり消える響き)→ ElevenLabs の音に替える。
  - 起動の音(ディレクターが ElevenLabs のサウンドエフェクトで作成・v3・影響度 65%): 電源が入る音 3.8 秒 ×4(重い電源の入る音 + 低い一打 + 金属の輪の響き + ネオンの唸りが膨らんで消える)/ ネオンのちらつき 0.8 秒 ×4。ちらつきを 0.54 秒と 0.83 秒、電源の音を 0.96 秒に合わせて重ねる(組み合わせの見本を作って Ric が耳で選ぶ)。
  - 起動の音の見本 v1(ディレクター作・01:30 の後)= outputs/ref/boot_sound/: `splash_sound_v1_A_pwr2.mp4` / `_B_pwr3.mp4` / `_C_pwr4.mp4`(動画の仮の音を外して重ねた物)と音だけの WAV。電源の音 #2・#3・#4 の聴き比べ(#1 は届いていない)。ちらつきは 3 本とも同じ(#2 の強い 2 か所を切り出し、0.54 秒と 0.83 秒の手前 8ms に置く)。電源の音は中の一打(#2 0.42 秒・#3 0.43 秒・#4 0.29 秒)を 0.96 秒に合わせた = 一打の前の溜めの唸りが 2 度目のちらつきに重なる。音量は 3 本とも -18.8 LUFS にそろえた(聴き比べを公平にするため・最も大きい山 -1.0 dBFS 以下)。最後の 0.25 秒で消す。
  - ✅ Ric の判定(2026-12-21 01:32):「Aでお願いします。」→ 起動の音 = **A(電源の音 #2 + ちらつき #2)**。`OctronWorks_Logo_LightOn_soundA.mp4`(動画に A を入れ込み済み)と `boot_sound_A.wav` を部品の zip の splash/ に入れた。回路のタコの静止画は音無し。緑の輪の静止画(JPEG)は灯る動画に替わったので zip から外した。起動からタイトルまでの見本 = `startup_flow_v2.mp4`(音つき)。UE での出し方(起動ムービーの設定か Media Player か)は CC が選び、灯る 0.96 秒に一打が合うことを確かめて報告する。
- ✅ Ric の依頼(2026-12-21 01:37):「OKです。２枚目のロゴとタイトル画面にも音をつけてください。2枚目のロゴ＝海底のうごめき音と奇妙な信号の音 タイトル＝明るいかつ古代的な音楽(ここで安堵感)、ボタンを押した時の音(これは今後の選択音にも使う)」
  - 一問一答: タイトルの曲は **メインメニューでも流し続ける**(キーで曲を止めない・タイトルとメニューは 1 つの曲でつなぐ)。
  - 作った音(ディレクターが ElevenLabs で作成・Ric の DL OK 済み): 回路のタコの音 = 海底のうごめきと奇妙な信号 2.6 秒 ×4 / ボタンの決定の音 = 小さなクリック + 明るい結晶のチャイム 0.6 秒 ×4(今後の選択の音にも使う)/ タイトルの曲 = Music v2.5・歌なし・1 分 ×2「Crystalline Horizons」「Crystalline Skies Over Aethelgard」(竪琴・笛・ダルシマー・声の和音 + 柔らかいシンセ・長調・約 90 BPM・始まりへ戻ってつながる終わり方を指定)。
  - 聴き比べの見本(ディレクター作・01:48 の後)= outputs/ref/title_sound/: `compare_sea.mp4`(回路のタコに海底の音 1〜4 を順に)/ `compare_btn.mp4`(タイトルの板が光る所にボタンの音 1〜4 を順に・下に曲を小さく)/ `startup_flow_v3.mp4`(起動からタイトルまで全部の音・仮の選び = 海底の音 2・ボタンの音 2・曲 = Aethelgard)。
  - 音量の合わせ: 海底の音 -20 LUFS / 曲 -19 LUFS / ボタンの音 = 山 -6 dBFS / 灯る動画の音 A -18.8 LUFS。曲はタイトルの始まりから 1.0 秒かけて上げる。海底の音は回路のタコの黒の始まり(灯る動画の直後)から鳴らし、0.26 秒の尾はタイトルの頭に重なる。
  - 届いた曲は「Crystalline Skies Over Aethelgard」(60 秒)だけ(「Crystalline Horizons」は届いていない)。🔴 この曲は最後の約 7 秒で消えていく終わり方なので、そのまま繰り返すと切れ目が出る → 曲が決まったら、ディレクターが繰り返しの区間(継ぎ目を重ねてつなぐ)を作る。
  - ✅ Ric の選び(一問一答・2026-12-21 01:5x): 回路のタコの音 = **海底の音 2** / ボタンの音(今後の選択の音にも使う)= **ボタンの音 3** / 曲 = 「Crystalline Horizons」も聴いてから決める(ディレクターが WAV でもう一度保存した)。
  - ✅ Ric の選び(2026-12-21 01:5x): タイトルとメインメニューの曲 = **曲 1「Crystalline Skies Over Aethelgard」**。
  - 曲の繰り返し(ディレクター作): 90.7 BPM と測り、音の似た所を探して 14 小節の区間 1.695〜38.700 秒を選んだ → `title_music_intro.wav`(1.695 秒)を 1 回 → `title_music_loop.wav`(37.005 秒)を繰り返す。loop の終わり 1 拍(0.66 秒)は始まりへ等パワーで重ねてつないだ(継ぎ目の段差は普段の 1 サンプルの差より小さい)。確かめ = `title_music_loop_check.mp4`(80 秒・継ぎ目 38.7 秒と 75.7 秒)。
  - 起動からタイトルまで全部の音の見本 = `startup_flow_v4.mp4`(灯る動画 + 音 A → 回路のタコ + 海底の音 2 → タイトル + 曲(1.0 秒で上げる)→ キーで決定の音 3)。部品の zip に sound/(5 本)・README の音の表を足した。
  - ✅ Ric の決め(2026-12-21 02:17 の後・一問一答): 起動のロゴ 2 つ(灯る動画・回路のタコ)は **どのキーでも飛ばせる**。ゲームへの適用は後で(Ric 02:00「ここまでの流れをあとでゲームに適用します」)。

### 2.27b 🔴 ロビー(タイトルの次の画面・Ric 2026-12-21 02:54〜03:0x)
- 原文 02:54:「CC実行中のため、先ほどのタイトル画面から遷移したロビーの設計を進めたいと思います。本添付リファレンスの他ゲームのロビーを参考に、gptimageで作成してください。」(添付 = 他のゲームのロビーの画 2 枚 = ChatGPT・outputs・リポジトリには渡していない。取ったのは「真ん中に自分の機体・左右に仲間の空き枠・下に大きな開始のボタン」という並びの考えだけ)
- 一問一答(02:54 の後): 板とボタンの意匠 = **タイトルと同じ光る縁の板**(§2.27a・§2.27 の「HUD4 のすりガラス」はロビーでは使わない)/ 背景 = 夕暮れのハローベイスン / 真ん中の機体 = **前に使ったロールの機体**(足元に装備中のスキン = 初期の印)。
- 下書き 1(ディレクターが ChatGPT で作成・渡した画 = タイトル v2 の見本と機体の画(どちらも自前))= ChatGPT のチャット「X GEARロビー作成」。並び: 上 = X-GEAR の小さいロゴ・タブ「プレイ / スキン / 設定」・右に仲間と歯車のアイコン(お金の表示は無し)/ 左 = 遊ぶ形のカード「CORE CONQUEST / ハローベイスン 5 vs 5」と「練習(bot 戦)・部屋を開く・部屋を探す・確認部屋(薄く)」/ 真ん中 = 機体・台・足元の印・名札「PLAYER」/ 左右 = パーティーの空き枠 2 つずつ(招待の + = 自分を入れて 5 人)/ 右 = お知らせのカード 3 枚 / 下 = 大きな「開始」と「練習(bot 戦) / ハローベイスン」。
- ✅ Ric の判定(03:04):「OKです。この画像を背景(若干描画の統一)パターンも作成してください。」(添付 = 夜のハローベイスンの画 = Ric の自前・ロード画面と同じ画)→ 夜の版を作った(同じ並び・背景を夜の画に替え、機体の光と板の色味を夜にそろえた)。
- ✅ 一問一答(03:0x): 背景 = **夕暮れと夜の両方を時間で替える** / 2 枚とも DL OK(`XGEAR_lobby_v1_dusk_src_20261221.png`・`XGEAR_lobby_v1_night_src_20261221.png`・どちらも 1672×941)。
- ✅ ディレクターの案 → Ric 承認(2026-12-21 03:19「OKです。あなたの案で進めてください。」): 替える時刻 = PC の時計で 18:00〜5:59 は夜・6:00〜17:59 は夕暮れ / パーティーの枠をもう少し太くして外へ広げる(仲間が入った時に名前と機体を置く場所・UE で組む時に広げる)/ ゲームでは真ん中の機体を UE の本物の 3D の機体にする(足元のスキンもそのまま映る)。背景を 3D の盤面にするか画にするかは、まだ Ric が後で決める。
- ✅ Ric の依頼(03:08):「英語版も作成してください。」→ 英語の見本(ディレクター作)= outputs/ref/lobby/`XGEAR_lobby_v1_dusk_EN.png`・`XGEAR_lobby_v1_night_EN.png`(日本語の字だけを消して英語の字に置き換えた・ほかの画素は同じ)。日本語の原寸 = `XGEAR_lobby_v1_dusk_JP.png`・`XGEAR_lobby_v1_night_JP.png`。作り方 = `lobby_en_labels.py`。
- ロビーの字の表(String Table の元・字は全てゲームの中で出す):

| 場所 | 日本語 | 英語 |
|---|---|---|
| 上のタブ | プレイ / スキン / 設定 | PLAY / SKIN / SETTINGS |
| 遊ぶ形のカード | CORE CONQUEST / ハローベイスン 5 vs 5 | CORE CONQUEST / HALO BASIN 5 vs 5 |
| 左のボタン | 練習(bot 戦)/ 部屋を開く / 部屋を探す / 確認部屋 | PRACTICE (BOTS) / HOST ROOM / FIND ROOM / DEV ROOM |
| 右のカード | お知らせ β-1 v0.1 / OCTRON WORKS / 新しいスキン | NEWS β-1 v0.1 / OCTRON WORKS / NEW SKIN |
| 名札 | PLAYER(プレイヤーの名前) | PLAYER(同じ) |
| 下 | 練習(bot 戦) / ハローベイスン ・ 開始 | PRACTICE (BOTS) / HALO BASIN ・ START |

- 字の形: 英語 = Chakra Petch 斜体 SemiBold(字間 0.10em・β は字の予備)/ 日本語 = 見本の画の字に近い斜めのゴシック(UE では Noto Sans CJK JP + Shear)。英語は日本語より横に長いので、ボタンの字は板の内側に収まるよう大きさを自動で縮める(見本では「SETTINGS」「PRACTICE (BOTS)」が長い)。
- ✅ Ric の依頼(03:12):「実際のゲーム画面では本物の機体の3Dモデルを表示したいので現在のロビー画面に居る中央の機体を抜いたバージョンをください。ただ実装時にリファレンス画像としても本画像は使ってください。」
  - **機体のある版 = 実装の参照画**(台の上の機体の大きさ・向き・光り方を UE の 3D の機体で合わせる目安): `XGEAR_lobby_v1_{dusk,night}_{JP,EN}.png`。
  - **機体を抜いた版 = ゲームの背景と UI の元**: `XGEAR_lobby_v1_{dusk,night}_nomech_{JP,EN}.png`(一覧 = `XGEAR_lobby_v1_nomech_sheet.jpg`)。作り方 = ChatGPT で機体を消した画(チャット「Remove Central Mech」= 夕暮れ・「Mech Removal Edit」= 夜)から、**機体の在った所と台の上だけ**をはめ込み、板・字・名札などほかの画素は元の画のまま(`nomech.py`・元の画との差は機体の外で平均 4/255 = ほぼ同じ)。英語版は同じ字の置き換え(`lobby_en_labels.py`)。
  - 台の上の光る輪(初期の印に似た輪と刻み)は背景の画に描かれた物。ゲームでは足元のスキン(§2.27)を UE が描くので、背景の輪とスキンの輪が二重にならないよう、実装の時に背景の輪を消すか残すかを Ric の目で決める→ ✅ Ric 承認(03:19): **背景の輪は薄く残し、スキンを機体の真下に重ねる**。

### 2.27c 🔴 ロビー = 自分のパーティー: 遊ぶ形・仲間・準備完了・相手探し(Ric 2026-12-21 03:24・一問一答 2 回)
- 原文 03:24:「ロビーの背景は今の画で進めます。他の参加者が参加した時の見え方のリファレンス画像も作成してください。指摘ですが、左部分の部屋を開く、ボタンは不要だと思います。この状態は部屋を開いている状態であり、bot戦やレート戦は一人でも始められる仕様にします。ここら辺の設計を全て詰めてください。」
- ✅ 背景 = **今の画**(§2.27b の夕暮れと夜の画を時刻で替える。UE の 3D の盤面は撮らない)。
- ✅ 一問一答 1(03:2x):
  - 遊ぶ形 = **練習(bot 戦)・カジュアル・レート戦・カスタム**。確認部屋は独立のボタンにしない =「確認部屋は不要、カスタムに入れる」(Ric の言葉)。
  - レート戦で人が足りない時 = **一定時間で bot を入れる**。
  - 仲間の入り方 = **フレンドから招待・パーティーコード・公開パーティーを探す**(3 つとも)。
  - 対戦を始めるのは = **全員が「準備完了」を押してから**(そろったらリーダーが開始)。
- ✅ 一問一答 2(03:3x):
  - bot を入れるまで = **レート戦 90 秒・bot が入った試合はレートの増減を半分**。カジュアルは 60 秒(問いに添えた案のまま)。
  - レート戦のパーティーの制限 = **制限なし**(1〜5 人の誰とでも組める・人が増えたら見直す)。
  - 見本の画 = 4 枚とも作る(仲間が入った時・相手を探している時・カスタムの部屋・招待の窓)。
  - ✅ β の間のレート = **β では出さない**(Ric 03:47「OKです、β では出さない:β はカジュアルだけにします。」)。
  - ✅ 改め(Ric 03:55「RANKEDについては日本語/英語版どちらも準備中にしてください。配布版ではランクは実装しません。」): **配布版ではランク(レート)のしくみを作らない**。左の列には 4 つとも出し、レート戦のボタンだけ **「レート戦(準備中)」/「RANKED (COMING SOON)」で暗く・押せない**形にする(押しても何も起きない)。レート戦は Steam の正式版から(不正対策を決めてから)。見本 A・B はカジュアルを選んだ姿に直した。

#### A. ロビーの考え方
- タイトルの次に来るロビーは、**いつも自分のパーティー(部屋)**。起動した時は自分 1 人で、自分がリーダー。「部屋を開く」は無くす(開いている状態が常)。「部屋を探す」は招待の窓の「公開パーティー」に移す。
- 1 人でも全部の遊ぶ形を始められる。仲間が入ると、左右の枠に仲間の機体が並ぶ(自分を入れて 5 人まで)。
- これまでの決まりを改める所: docs/93 §2 の「モード選択 → フリーマッチ: 待機か部屋選択」と、docs/91 §3 の「タイトルに部屋を開く・部屋を探す」は、この節に置き換える(マッチした後の「作戦会議 = ロール選択」(§2.18)はそのまま)。

#### B. 左の列 = 遊ぶ形
| 形 | 人 | 相手 | bot | レート |
|---|---|---|---|---|
| 練習(bot 戦) | パーティー 1〜5 人(同じチーム) | bot | 空きを全部 bot で埋め、すぐ始まる | 動かない |
| カジュアル | 1〜5 人で探す | 他の人(5 対 5) | 60 秒で足りない所を bot で埋める | 動かない |
| レート戦(🔴 配布版では「準備中」で押せない・ランクのしくみは作らない・正式版から) | 1〜5 人で探す(制限なし) | 他の人(5 対 5) | 90 秒で足りない所を bot で埋める | 動く(bot が入った試合は増減が半分) |
| カスタム | 最大 10 人 | 部屋の中で組分け | 空きを bot で埋めるかを部屋の主が選ぶ | 動かない |
- 選んだ形が光る。形を選べるのはリーダーだけ(仲間には同じ形が光って見え、押せない)。形を替えると全員の準備完了が外れる。
- 練習とカスタムの細かい設定(bot の強さ・自チームの色・盤面)は、形のカードの小さな歯車で開く(§2.27 の見本 D の項目)。
- 確認部屋 = カスタムの部屋の中の切り替え(**開発の版だけ**に出る・§2.27 のとおり配る版には出さない)。

#### C. 仲間の枠(見本 A)
- 空きの枠 = 「+」。押すと招待の窓(E)。
- 入った仲間 = その人が前に使ったロールの**本物の 3D の機体**(装備中のスキンの足元の印も映る)を、小さめの台の上に、真ん中より少し奥・低く、浅い弧に並べる。機体の上に名札、その下に状態の札(✔ 準備完了 = 明るい / 準備中 = 灰色)。
- リーダー = 名札の左に小さなひし形の冠。
- 仲間を押すとメニュー: リーダーなら「リーダーを譲る」「外す」/ 自分なら「パーティーを抜ける」。
- 上に小さな板「パーティー 4 / 5」。
- 見本の機体の形は仮(ロールの色だけ合わせた)。ゲームでは本物の機体を使う。

#### D. 準備完了と開始(見本 A)
- 仲間の下のボタン = 「準備完了」(Space でも押せる)。押すと「取り消し」に変わる。
- リーダーの下のボタン = 「開始」。仲間が全員準備完了になるまで暗く、下に「準備完了 2 / 3」。そろうと光って押せる。
- 1 人の時は「開始」をすぐ押せる。
- 準備完了が外れる時: 形を替えた・リーダーが替わった・相手探しを取り消した。新しく入った人は「準備中」から(ほかの人の準備完了はそのまま)。

#### E. 相手を探している時(見本 B)
- 開始を押すと、下のボタンが「取り消し」になり、上に「相手を探しています 0:47」と「bot を入れるまで 0:43」。
- **パーティーの誰でも取り消せる**(取り消すと全員ロビーに戻り、準備完了が外れる)。
- 探している間は、形の変更・招待・仲間の出入りができない(押すと「探している間は変えられません」)。
- bot を入れる時間が来たら、集まった人 + bot で試合を作る(チームの人数がそろうように組み、人は両チームに分ける)。
- 見つかったら、受け入れの確認(「受け入れる」の押し直し)は無しで、すぐ作戦会議(§2.18)へ。全員が準備完了を押してから探しているので。待ちが長い人のために、見つかった時は音とタスクバーの点滅で知らせる。

#### F. カスタムの部屋(見本 C)
- カスタムを選んで開始を押すと、カスタムの部屋の画面に移る(パーティーの仲間も一緒に移る)。部屋の主 = リーダー。
- 左右に 2 チーム × 5 枠(チーム 1・チーム 2。🔴 赤と青は使わない = 色は試合でランダムに決まる)。空きは「bot」か「空き」。
- 部屋の主が人を動かせる。各自も空いている枠を押して移れる。
- 右に部屋の設定: 盤面・bot の強さ・空きを bot で埋める(入/切)・確認部屋(開発の版だけ)。
- 部屋のコードを上に出す(誰でも入れる。部屋は公開しない = 招待とコードだけ)。
- 開始 = 部屋の主。ここも全員の準備完了がそろってから。

#### G. 招待の窓(見本 D)
- 開き方 = 空きの枠の「+」か、右上の仲間のアイコン。
- タブ = **フレンド / 最近遊んだ人 / 公開パーティー**。
  - フレンド = 名前・状態(オンライン・試合中・オフライン)・「招待」。
  - 最近遊んだ人 = 前の試合の味方と相手(アカウントが無くても使える)。
  - 公開パーティー = リーダーの名前・形・人数(n / 5)・「参加」。版の違うパーティーは出さない。
- 下に「パーティーコード」(6 文字・見間違える 0 O 1 I は使わない)と「コピー」、「コードで入る」の入力欄と「入る」。
- リーダーだけ「パーティーを公開する」(入/切・始めは切)。
- 招待された人には右上に知らせ:「RIKU があなたをパーティーに招待しました 参加 / 断る」(30 秒で消える)。別のパーティーに入ると、今のパーティーは抜ける。
- 🔴 ディレクターの読み(Web で確かめた): EOS のフレンドの一覧は **Epic のアカウントでログインした時だけ**使える。アカウント無しのログイン(Device ID)ではフレンドの一覧は無い。だから無料の版を Device ID にすると、フレンドのタブは空になり、コード・最近遊んだ人・公開パーティーで組む形になる。Steam の版は Steam のフレンドを使う。どのログインにするかは docs/91 §6 の「O-2 の前」に Ric が決める(今は決めない)。

#### H. 相手探しとレートの作り(ディレクターの読み・未承認・CC が O-2 で確かめる)
- EOS には腕前で組む仕組みが無い(部屋の検索の条件だけ)。だから「形・版・レートの幅」を部屋の札に入れて探し、見つからない時間が延びるほどレートの幅を広げる、という作りを自前で書く。
- レートの数(正式版の案): 始めは 1500。勝ち負けで増減し、相手との差で幅が変わる(式は CC が案を出す)。段位とその印は後で決める。β にはレート戦が無いので、β ではレートを数えない。
- 🔴 試合の途中で抜けたら負けとして数える。落ちた人は決まった時間のうちなら戻れる(時間は CC が網の作りに合わせて案を出す)。
- 🔴 親の PC(試合を開いた人)が結果を決める作りなので、レートの結果はごまかせる恐れがある。レート戦を出す正式版の前に、不正対策を Ric が決める(docs/91 §6 の「O-6 の前」の不正対策と一緒に)。

#### I. 字の表(String Table の元・足す分)
| 場所 | 日本語 | 英語 |
|---|---|---|
| 左のボタン | 練習(bot 戦)/ カジュアル / レート戦 / カスタム(配布版 = レート戦(準備中)) | PRACTICE (BOTS) / CASUAL / RANKED / CUSTOM(配布版 = RANKED (COMING SOON)) |
| 仲間の札 | 準備完了 / 準備中 | READY / NOT READY |
| 下のボタン | 開始 / 準備完了 / 取り消し | START / READY / CANCEL |
| 開始の下 | 準備完了 2 / 3 | READY 2 / 3 |
| 上の板 | パーティー 4 / 5 | PARTY 4 / 5 |
| 相手探し | 相手を探しています / bot を入れるまで | SEARCHING / BOTS JOIN IN |
| 仲間のメニュー | リーダーを譲る / 外す / パーティーを抜ける | MAKE LEADER / KICK / LEAVE PARTY |
| 招待の窓 | パーティーに招待 / フレンド / 最近遊んだ人 / 公開パーティー / 招待 / 参加 / パーティーコード / コピー / コードで入る / 入る / パーティーを公開する | INVITE TO PARTY / FRIENDS / RECENT / PUBLIC PARTIES / INVITE / JOIN / PARTY CODE / COPY / JOIN WITH CODE / JOIN / PUBLIC PARTY |
| 招待の知らせ | ○○ があなたをパーティーに招待しました / 参加 / 断る | ○○ INVITED YOU TO A PARTY / JOIN / DECLINE |
| 招待の窓の状態 | オンライン / 試合中 / オフライン / 招待済み | ONLINE / IN MATCH / OFFLINE / INVITED |
| カスタムの値 | ふつう / 開発の版だけ | NORMAL / DEV BUILD ONLY |
| カスタム | カスタムの部屋 / チーム 1 / チーム 2 / 空き / 部屋の設定 / 盤面 / bot の強さ / 空きを bot で埋める / 確認部屋 / 部屋のコード | CUSTOM ROOM / TEAM 1 / TEAM 2 / OPEN / ROOM SETTINGS / MAP / BOT LEVEL / FILL WITH BOTS / DEV ROOM / ROOM CODE |
| 知らせ | 探している間は変えられません | CAN'T CHANGE WHILE SEARCHING |

#### J. 見本の画 v1(ディレクターが ChatGPT で作成・Ric 03:47 に 4 枚とも DL して添付)
- ✅ **Ric 合格(2026-12-21 03:59「OKです」)** = 日本語版・英語版の 4 枚とも(レート戦を「準備中」にした版)。実装の参照画はこの版。
- 置き場 = outputs/ref/lobby/party/(一覧 = `XGEAR_lobby_party_v1_sheet.jpg`)。
  - A `XGEAR_party_A_joined_JP.png` = 仲間が入った時(リーダーの画面・カジュアルを選択・レート戦(準備中)・KAITO が準備中・開始は暗く「準備完了 2 / 3」)。ChatGPT のチャット「ゲームロビー編集」。🔴 03:55 の直し: 生成の画はレート戦を選んでいた → 光る板をカジュアルへ移し、レート戦の板を灰色に落として「レート戦(準備中)」に、下の字を「カジュアル / ハローベイスン」に(`fix_ranked.py`・左の 4 つのボタンと下の字は UE と同じ Noto Sans CJK JP + 斜めで描き直した)。
  - B `XGEAR_party_B_search_JP.png` = 相手を探している時(全員準備完了・「相手を探しています 0:47 / bot を入れるまで 0:13」= カジュアルの 60 秒・取り消し・左の列と + は暗く)。A を直した画(同じチャット)。03:55 の直しは A と同じ。
  - C `XGEAR_party_C_custom_JP.png` = カスタムの部屋。チャット「カスタム部屋画面生成」。🔴 ディレクターが直した所: bot の行の「準備中」と区切りの線を消し、全部の bot の行に「bot」の札を付けた(bot はいつも準備ができている扱い・「準備完了 3 / 5」は人だけを数える)= `fix_c.py`。
  - D `XGEAR_party_D_invite_JP.png` = 招待の窓。チャット「ゲーム招待画面の編集」。🔴 ディレクターが直した所: 生成の画の後ろが古いロビー(部屋を開く・部屋を探す・確認部屋)だった → 窓だけを A の画を同じ暗さとぼかし(色ごとに約 0.45〜0.50 倍・ぼかし半径 2)にした物の上に重ね直した。窓の縁の光は差分で足した = `comp_d.py`・`comp_d2.py`。
- 元の画(直す前)= 置く包みの src/party/。
- 仲間の機体(桃と銀・緑・橙と紫)は**ロールの色だけ合わせた仮の形**。ゲームでは本物の 3D の機体と装備中のスキンを出す。
- 字はすべて見本の字。UE では String Table で出す(I の表)。
- ✅ 英語版(Ric 03:50「OKです英語版も進めてください」)= `XGEAR_party_{A_joined,B_search,C_custom,D_invite}_EN.png`(一覧 = `XGEAR_lobby_party_v1_sheet_EN.jpg`)。作り方は §2.27b と同じ = 日本語の字だけを消して英語の字(Chakra Petch 斜体)に置き換え、ほかの画素は日本語版と同じ。D は後ろを A の英語版にして重ね直した。道具 = outputs/ref/lobby/party/tools_en/。英語の字は I の表に合わせた(見本の都合で足した字: NOT READY は「準備中」・IN MATCH は「試合中」・ONLINE / OFFLINE は「オンライン / オフライン」・INVITED は「招待済み」・NORMAL は bot の強さ「ふつう」・DEV BUILD ONLY は「開発の版だけ」)。


### 2.27d 🔴 ロビー左上 = 1 文字の印(X)(Ric 2026-12-21 04:11・一問一答)
- 原文 04:11:「ロビー左上のロゴはいかに変更します。添付画像のような一文字ロゴへのデフォルメしたものを表示、文字は不要。」(添付 = 他のゲームのロゴの画 = ChatGPT・outputs・リポジトリには渡していない・置いていない。取ったのは「1 文字の印にする・光る線で描く」という考えと描き方だけ。形と色の組は写していない)
- 作り = ディレクターがコードで描いた 3 案(U101 のロゴの X を崩した形・板と同じ光る縁の色 #62D3FE → #C7B6FF → #B07CFF)= `outputs/ref/lobby/mark/XGEAR_lobby_mark_v1_sheet.jpg`。M1 刃の X(面の明暗)/ M2 X + まん中のひし形 / M3 光る線だけ。
- ✅ 一問一答(04:1x): 形 = **M3 光る線だけ**(M1 の形 = 斜めの刃の X・左下へ伸びる尾・刃の先が尖る・中は透ける・白い芯の入った光る線)/ 置き方 = **今の位置のまま**(古い「X-GEAR」の字のあった帯の左の区画のまん中・タブは動かさない)/ 描き方 = **今の作り**(コードで描く光る縁。UE でも同じ作りで描ける)。
- 印の絵(透過 PNG)= `outputs/ref/lobby/mark/XGEAR_mark_X_neon_master.png`(656 四方・大きい元)・`XGEAR_mark_X_neon_ui2x.png`(183 四方 = 画面の 2 倍)。描く道具 = `mono2.py`・`geo.py`(形)。見本の画では高さ約 56 px(1672 幅の画)・中心 (138, 35)。
- 見本の画は全部差し替えた(字の X-GEAR を消し、帯を左右の色でつないで埋め、印を置いた)= ロビーの 8 枚(夕暮れ・夜 × 日本語・英語 × 機体あり・なし)・パーティーの 8 枚(A〜D × 日本語・英語)。差し替え前は `outputs/ref/lobby/_v1_wordmark/` に残した(消していない)。道具 = `place.py`・`apply_all.py`・`redo_v1.py`。
- あわせて、1 人の時のロビー 8 枚の左の列も §2.27c に合わせて直した(練習(bot 戦)= 選択 / カジュアル / レート戦(準備中)= 暗く押せない / カスタム。古い「部屋を開く・部屋を探す・確認部屋」は消えた)= `fix_v1_left.py`。
- タイトル画面(§2.27a)と起動のロゴは今のまま(U101 と OCTRON WORKS)。この印はロビーの左上だけ(ほかの画面の左上に使うかは後で Ric が決める)。
- 🔸 比べる案(Ric 04:24「X-gearのロゴについてはこの光る線でX-GEARとフルで書いたものも作成して左上に当てはめたバージョンも作成してください。現在の案と比較します。」)= **X-GEAR の字を全部、M3 と同じ光る線で書いた案**(X は M3 と同じ刃の X・G E A R は角を落とした斜めの角ばった字・色は左から右へ #62D3FE → #C7B6FF → #B07CFF・字の高さ約 33 px・中心 (132, 36))。比べ = `outputs/ref/lobby/mark/XGEAR_lobby_wordmark_compare.jpg`・当てはめた画 = `XGEAR_lobby_v1_{dusk_JP,night_JP,dusk_EN}_wordmark.png`・透過の絵 = `XGEAR_wordmark_neon_master.png`(大)/ `_ui2x.png`(画面の 2 倍)・道具 = `word.py`・`place_word.py`。🔴 どちらにするかは Ric の判定待ち(決まったらロビーとパーティーの見本 16 枚をその案で作り直す)。
- 🔴 改め(Ric 2026-12-21 13:10・原文):「ロビーの画像については修正があり、前のX-gearの文字が左上にあるのは形が気に入らなかったので、このフォントで作り直してください。」(添付 = 暗い地に「X-GEAR」とクリーム色の字だけの画 = Ric の題字の画)→ 光る線の X-GEAR(04:24 の案)の字の形は不採用。
  - 作り直し = 添付の画から字の形を写し取った(輪郭をなぞった・`trace.py` → `xgear_glyphs.json`)。広めの字間・四角に近い丸みの角の字。描き方を 2 つ: **W1 字のまま**(クリーム色 #F2ECDE・薄い光)/ **W2 光る線**(M3 と同じ描き方・水色 → 紫)。字の高さ 25 px・中心 (130, 36)。
  - 比べ = `outputs/ref/lobby/mark/XGEAR_lobby_wordmark2_compare.jpg`(今の M3・W1・W2)・当てはめた画 = `XGEAR_lobby_v1_{dusk_JP,night_JP,dusk_EN}_{W1,W2}.png`・透過の絵 = `XGEAR_wordmark_{W1,W2}_{master,ui2x}.png`・道具 = `trace.py`・`wm2.py`。🔴 M3・W1・W2 のどれにするかは Ric の判定待ち(決まったらロビーとパーティーの見本 16 枚を作り直す)。
- ✅ **決定(Ric 2026-12-21 13:13「OKです。このロビー文字(色グラデ付き)で進めてください」)= W2**(添付の字の形 + 光る線・左の水色 → 右の紫)。M3(X の 1 文字)と W1(クリーム色)は使わない。
  - ロビーの 8 枚とパーティーの見本 8 枚を W2 で作り直した(`apply_w2.py`。字の X-GEAR を消して帯を埋め → 1 人の時のロビーは左の列も §2.27c に → W2 を置く。招待の窓は新しい A の上に重ね直し)。
  - ゲームに入れる絵 = `outputs/ref/lobby/mark/XGEAR_wordmark_W2_master.png`(大きい元・透過)/ `XGEAR_wordmark_W2_ui2x.png`(画面の 2 倍・透過)。見本の画では字の高さ 25 px・中心 (130, 36)(1672 幅の画)。

### 2.27e ロード画面の見本 v1(Ric 2026-12-22 15:50)
- 原文:「次はロード画面の作成を進めてください。まずは添付の１枚を参照にgptimageで作成してください。出典などの問題があるのであれば、昔の人の名言にします。今回は私のセリフでテスト作成します。「勝つ者は2種類に分けられる。ルールを作る者と、ルールを知り尽くした者だ。」上記は英語で作成してください。日本語モードにしてもロード画面の名言は全て英語です。フォントは絵本のようなフォントで配置も真ん中ではなく調整してください。」
- ✅ 決定: **名言は日本語モードでも全て英語** / 絵本のような字 / 真ん中に置かない。
- 試しの英文(訳 = ディレクター): There are two kinds of winners: those who make the rules, and those who know them inside out. — Ric
- 置き方(案): 右上の星空・左そろえで行の頭を少しずらす・名前は右下へ下げる・右下の隅に小さな結晶と Loading...
- 見本 3 つ = outputs/ref/loading/XGEAR_loading_v1_sheet.jpg: G = ChatGPT(チャット「Loading Screen Edit」・原寸は未取得)/ F1 = 元の画 + Mystery Quest / F2 = 元の画 + Fondamento(どちらも OFL 1.1 の字)。道具 = compose.py。🔴 どれにするかは Ric の判定待ち。
- 作りの案(未承認): 名言は差し替わるので、字は画に焼かず UE が上に描く(F1・F2 の作り)。
- ✅ 決定(2026-12-22 15:58・原文「Gでお願いします あと私の活動名はRbです。所属はOctron Works なのでそれも名の部分に記してください、Ricという名前は使用しません」)= **G(ChatGPT の版)**。名前 = **「— Rb」+ その下に小さく「Octron Works」**。🔴 「Ric」はゲームの画面・クレジット・宣伝に出さない(活動名 = Rb)。F1・F2 は使わない。
- G を 2 枚作った(同じチャット「Loading Screen Edit」): 名前を替えた版(見本)/ 字と結晶の無い版(ゲームの背景用・字は UE が上に描く案)。写し = outputs/ref/loading/XGEAR_loading_G_Rb_preview.png。原寸は DL の許可待ち。
- ✅ 完成画と動くパーツ(2026-12-22 16:06・16:09 の依頼): 「回っては止まり」の結晶(54 コマ・1.8 秒・0.9 秒で半回転 + 0.9 秒止まって光る)/ 点は「.」→「..」→「...」を 0.4 秒ごと / 完成画から結晶と点だけを抜いた土台(ほかの画素は完成画と同じ)。結晶は 1 枚の画からは回せないので、完成画に寄せてコードで描き直した。置く数値は `XGEAR_UI_loading_v1.zip` の README。🔴 動きの合否は Rb の判定待ち。
- ✅ **動きは合格**(Rb 2026-12-23 02:0x)= `XGEAR_UI_loading_v1.zip` の版で確定。
- ✅ 名言 = **当面は Rb の言葉 1 つだけ**(「一旦先ほど作成したRbのみにする、適宜追加」)→ 今は名言を焼き込んだ土台(base/XGEAR_loading_base_noparts.png)をそのまま使ってよい。言葉を足す時に、字の無い画 + UE が描く字の作りへ替える。
