# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

- **版: v17（2026-11-25・docs/80 13.20 = フィールドの改良・段 0 の棚卸し）**: 頭に §000「今夜の発注」を足した = コアのまわりのアーチ（ハロー）の**頑丈な支柱 H1** と**切れ目を繋ぐアーチの区間 H2・H3**（新規）+ 残りの E2・E13・E14 + 縁の崖 #25・#26（任意）。§00 の「今の状態」は 2026-11-25 のフォルダの実物で見直した（11-22 から変わっていない）。
- **前の版: v16（2026-11-22・docs/93 P0）**: 頭に「今、置いてほしい物」の一覧を足した（§00・フォルダの実物から）。発注の中身は v15 のまま。
- **前の版: v15（2026-11-19・完成フェーズ 段 0 = docs/89・docs/90）**: スキルの物の発注を足した（§2-F = **追尾ドローン F1**・修理点の台 F2）。壁・天蓋・弾・分身は CC の手続き生成（発注なし）。E2 は Ric が八角の下絵から作り直し中（§0f）。
- **前の版: v14（2026-11-19・C-4H 段 9 = Ric が出し直した E2 を測った = §0f）**: 🔴 **E2 の 2 体目も外れ = 棚**（中州の台座は手続きの八角のまま）。8 角は合ったが、比（ほぼ立方体）・上の縁の面取り・頂の 1 m 下の溝が物差しの外。🔴 **文で 2 回外れた = 次は八角の下絵からの Image to 3D か Multi-view**（§2-E.3 の注 = E14 と同じ作法）。数 = `tools/look/c4h/c4h9/e2_accept.txt`・上から見た高さの地図 = `tools/look/c4h/c4h9/e2/e2_top_new_face.png`。
- **前の版: v13（2026-11-18・C-4H 段 7 = サブ拠点は結晶 = docs/78 §5c.5）**: 🔴 **E2 を「結晶の樹が生える台座」として書き直した**（§2-E の英文・寸法と物差しは前と同じ = 八角 r 3.0・高さ 1.2 m の当たりに縦の 8 面が ±10 cm）。**鍵は `CC_RELIC_PLINTH_01` のまま**（出し直しで同じ名前へ上書き = 前の E10 と同じ作法・理由 = C++ の `PhAssetKey` が配置ファイルの仮の形の文から鍵を拾う = 鍵を変えると資産が届いても札が消えない）。上面は 1 枚の平らな八角（段・縁の立ち上がりを付けない = 段は機体の帯の中 = 前の外れの元）+ 真ん中に浅い割れた窪み（結晶が石を割って生える所・彫り込むだけ）。`RELIC_01` は CORE CONQUEST から外した（docs/70 §8・`xgear.CCRelic 0`）。樹と襟は CC の手続き生成（発注しない・`tools/c2n/kit/crystal_tree.py`）。
- **前の版: v12（2026-11-18・C-4H 段 6 = Ric が置いた 13 体を受け入れた = §0e）**: **使う 102 個** = 受けの塔 #40・#42・#43（2 組 8 個）・E8 肋 58・E11 車止め 22（◎ 物差しの内）・E16 2・E18 4・E19 8 / E10 は新しい形で段 5 の規則のまま 6 個 / 🔴 **出し直し = E2（6 角で来た = ◎ 物差しの外）・E13（寝た梁 + 地面の板 = ◎ 物差しの外・2 回目）・E14（無垢の箱 = L 字でない・2 回目）・#41（網の無い区間 2 つ = 3 つに分かれて浮く）**。頼む順 = §0a（E2 → E13 → E14 → #41 が先頭）。🔴 `xgear.CCKitAsset` のビットの空きは無くなった（2^27〜2^30 を使った）= 出し直しの物はビットを畳む版で入れる。
- **前の版: v11（2026-11-18・Ric の Z 群の判定の問い 4）**: **E16 葉の先の受けは置く = 発注する**（下の頼む順の 9e）/ **E17 葉の根元の軸は置かない = 取り下げ**（9d・プロンプトは記録に残す・頼まない）。
- **前の版: v10（2026-11-18・C-4H 段 4 = 可動橋の見えの監査〔批評役 4 体 × 回 + 敵対役 1 体〕から、資産でしか直らない物を頼む順へ足した = §0d）**: 新規 **E16 葉の先の受け（持ち送り）・E17 葉の根元の軸・E18 塔の頂の軸受け・E19 索の留め金具** + **E10 受け台の出し直し**（上面の座が無い）。腕と重りは v10 で**葉と一緒に動く**（`xgear.CCBridgeLook` = 見えだけ・当たり無し）。E16・E17 は**置き場が走れる面と結晶に近い = 置くかどうかは Ric**。
- **版: v9（2026-11-17・C-4H 段 4 = Ric が置いた 10 体を受け入れた = §0c）**: OPERATOR_01（機体）と可動橋の部品 9 体（E4・E5・E6・E8・E9・E10・E11・E13・E14）。**使う = E4 塔（3 段 × 4 本 = 12 個）・E5 腕 12・E6 重り 4・E9 小屋 2・E10 受け台 6（横に 3 個 × 2）/ 出し直し = E8・E11・E13・E14**（形が発注と違う・◎ の E11・E13 は物差しの外）。出し直しの文 = §2-E の各節（形の行を強めた）。
- 版: v8（2026-11-17・C-4H 段 3 = Ric の X 群の判定）: 道の橋脚 #9〜#12 は**合格・そのまま**（四角い塔で来た N01・N02 も含む = 台帳 C-294 を閉じた）/ 可動橋の**鎖の筒を撤去**（自由落下）= 筒に属する発注 **E7（鎖の節）と筒の当たりの面（手続きの壁 4 枚）を取り下げた**。🔴 **E14（落とし口の襟）は残す**（Ric の訂正 2026-11-17 = 落とし口は自由落下の口として残る）。可動橋の脚（受け台など・仮の形の札の物）は別 = 発注は生きている。
- 版: v7（2026-11-16・C-4H: #45 と #9〜#12 を受け取って組み込んだ = §0b）。v6 からの差 = §0b（受け取った 5 体の測った数と名指し）・頼む順の 11・12 行目に受領の印・「中州の入口の橋の橋脚 16 本 × 2」を「2 本 × 2」へ直した（16 は間隔 m だった）。
- 版: v6（2026-11-16・Ric = C-2P を閉じる: 増築の仮の形 28 個を資産にする発注を先頭へ・可動橋を動く組に分けた・外環の壁の撤去で要らなくなった発注を取り下げた〔#33〜#36・E3〕・個数を建てた形から数え直した・落とし口の襟 E14 を足した）**。前 = v5（2026-11-15・docs/78 §5c.4 = 増築を仮の形で建てた C-2P 段 1・別案 MW・葉 178.2 m・閂 E13）/ v4（2026-11-15・docs/80 §13.14 = 置かれた 6 体〔台地 3・遮蔽の壁 3〕を受け入れて組み込んだ + 増築 docs/83 の発注の案 §2-E）/ v3（2026-11-13・頼む順を上から・遠景の山は発注しない・近い台地は資産）/ v2.1（2026-11-12・物差しの確定）/ v2（2026-11-11・L-B 段 0）/ v1.1（C-2N-G）/ v1（C-2N-F）= git の履歴。🔴 更新は追記でなく**差し替え**。発注の**単一真実源**。
- v2 で変えた物: ① 置かれた 11 体（v1 の #1〜#7・#13〜#16）を棚へ移し、測った数と使い方を書いた（§1）② 発注の作法を測った結果で改めた（§0）③ 取り下げ 9・出し直し 9・新規 24（§2）。v2.1 = 物差しで測り直した §1b・触れる部品 #30〜#36 に「合う見込み」・#30〜#32 の文の比（長さ = 高さの 3 倍・厚み = 高さの 1.2 倍）・#33・#34 を優先 B へ。根拠 = `docs/82_LB_Design.md` §1・§3.5・§6。
- 🔴 寸法の照らし（比率の名指し）は `tools/cc_kit_intake.py` が**まだ `tools/c2n/order_c2nc.md` §3 を読む**（切り替えは資産を組み込む版 = L-B 段 2・台帳 C-195）。
- 作法 = 憲法 docs/80 §7.5（Prism 3.1 / Image to 3D か Text to 3D / Texture・Mesh = Ultra / Material = PBR・Remove shadows / Smart Low-Poly ON / GLB）。🔴 PRISMFALL 法（球体・円盤禁止・光の幾何形・金の制約）は掛けない（docs/78 §3.0・§5b）。
- 置き場 = `assets/ai_models/core_conquest/<群>/<ファイル名>.glb`（鍵 = ファイル名の大文字・原本は無加工・受け入れは `tools/cc_kit_intake.py`）。
- 🔴 **当たりの原則と物差し（docs/78 §5b・Ric 2026-11-12）**: 機体が触れる物は「見えない当たり」を作らない。合否 = **機体の高さの帯（床 +0.15〜+1.01m）で、見えの面と当たりの面のずれが ±10cm の内**（触れる面ごとに p5 ≥ −10・p95 ≤ +10・平均 ≤ 5cm・長さの倍率 0.80〜1.25・厚みの倍率 ≤ 1.35）。道具 = `tools/c2n/kit/cc_face_fit.py`。
  触れる面 = 遮蔽は長い 2 面 + 端 / 胸壁・腰壁は道の側の 1 面だけ（設計の走れる面の格子から決めた）。

## 000. 🔴 今夜の発注（v17・2026-11-25・docs/80 13.20 ②⑤ = 明日 Fable が当てる物）

元 = Ric 2026-11-25（docs/80 13.20 ②「コアの結晶の周りのアーチ 3 つの支柱をもっと頑丈に見え、上部に馴染む物へ + アーチの上部どうしを繋ぐ部品を新しく作り、上から見て円になるように」・⑤ 可動橋の再開・サブ拠点の台座）。今の形と寸法 = `assets/preview/CC/P10_7_halo_top_map.png`（上から見た図・設計の数）・`P10_8_arches_in_title.jpg`（タイトルの框で手前に見える 3 つ = halo_4・5・6）・`P10_6_inventory_views.jpg`。
🔴 **Ric の判定（2026-11-25 夜・docs/80 13.20）= ハローの 8 区間すべて・H1〜H3 を新しく頼む**。入れる口 = `xgear.CCKitAsset` の空けたビット（2026-11-25 夜のビットの整理 = docs/83 §13.13）: **2^27（134217728）= ハロー（H1・H2・H3）/ 2^26（67108864）= 可動橋の残り（E13・E14・葉の桁）**。受け入れの手順 = `tools/look/c4h/STATE.md` の [F2-1] D。
🔴 **今ある部品でも組める**（明日 Fable が並べて決める）: 支柱 = 棚の #40 基部 + #42 軸 + #43 柱頭（今は可動橋の受けの塔に使用・梁が載る柱頭 = 上部に馴染む候補）を 1.3〜1.5 倍で積む / 繋ぎ = 棚の梁 CC_BEAM_01・02 を切れ目へ延ばす（ただし 20〜30 m を支え無しで渡す = 華奢に見える見込み）。下の H1〜H3 は「新しく頼む」手のための物。

| 順 | ID | 物（役）| 置き場（ファイル）| 寸法の目安 m（1 個）| 置く数 | 面数の上限 | 触れるか |
|---:|---|---|---|---|---:|---:|---|
| 1 | **H1** 新規 | ハローの頑丈な支柱（太い角柱 + 上で張り出す柱頭 = 梁の彫りに馴染む）| `halo/CC_HALO_PILLAR_01.glb` | 6 × 6 × 22（下 6 m は雲の中・頂 = 梁の下 z 7.65）| 16（橋脚）〜 32（端の柱も替えるなら）| 12,000 | 無し（道の外・柵の外）|
| 2 | **H2** 新規 | ハローの切れ目を繋ぐアーチの区間（道の上を渡る・20〜22 m）| `halo/CC_HALO_SPAN_01.glb` | 22 × 6 × 6（上面 = 梁の上面 z 12）| 6（20 m × 4・22 m × 2 = 長さを 0.91〜1.0 倍）| 12,000 | 無し（道の上 6 m 以上 = アーチの下を道が通る・🔴 飛ぶオペレーターの高さとの関係は Fable が決める）|
| 3 | **H3** 新規 | 同じ（北と南の道の上 = 30 m）| `halo/CC_HALO_SPAN_02.glb` | 30 × 7.5 × 7.5 | 2 | 14,000 | 無し |
| 4 | E2 ◎ | サブ拠点の結晶の台座（§00 の 1 と同じ）| `isle/CC_RELIC_PLINTH_01.glb` | 6 × 6 × 2.4 | 2 | 8,000 | ◎ |
| 5 | E13 ◎ | 可動橋の閂（§00 の 2 と同じ）| `bridge/CC_TB_BAR_01.glb` | 3.5 × 0.8 × 1.2 | 8 | 4,000 | ◎ |
| 6 | E14 | 落とし口の襟（§00 の 3 と同じ）| `bridge/CC_TB_HATCH_COLLAR_01.glb` | 2 × 2 × 1 | 16 | 4,000 | 無し |
| 7 | #25・#26（任意）| 縁の崖を自然の岩に（今の CC_CLIFF_01・03 は石垣に見える = Ric が「四角い岩」に入れるなら）| `cliff/CC_CLIFF_04.glb`・`05.glb` | §2-C の #25・#26 | 約 20 | 20,000 | 無し |

- 作法 = §0 のまま（Prism 3.1 / Text to 3D か Image to 3D / Texture・Mesh = Ultra / Material = PBR・Remove shadows / Smart Low-Poly ON / GLB）。🔴 アーチの区間（H2・H3）は形の指定が多い = 文で外れたら下絵（横から見た立面）からの Image to 3D（E14 と同じ作法）。
- 色 = 今のハローと同じ淡い灰紫の石（梁 CC_BEAM_01・02 の色と彫りに合わせる）。発光・金属・結晶は付けない（結晶 halo_top は CC の手続き生成が載る）。
- 🔴 置いたら CC が測る: H1 = 長手の比 ≤ 4・頂が平ら（梁が載る）/ H2・H3 = 端の面が平ら（梁と突き合わせる）・上面が平ら・アーチの下に脚が無い。外れたら棚に置くだけ（今の形のまま）。

```text
H1 CC_HALO_PILLAR_01
Massive square stone pier for a monumental circular aqueduct, built to carry a heavy carved stone beam: a thick square column about three and a half times taller than wide, with a broad stepped base at the bottom and a large capital at the top that flares outward in three stepped corbel courses so that its flat top is wider than the shaft;
the top course of the capital carries a band of angular geometric relief like an ornate cornice, so the beam above appears to grow out of it;
the shaft is made of large ashlar blocks with deep joints and has a tall shallow recessed panel carved on each face; heavy and solid, not slender;
pale grey-violet stone (light lavender-grey, not dark), darker and weathered toward the bottom;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
flat top and flat bottom; all faces finished;
no metal, no glowing parts, no crystals;
single object, game asset, PBR, no baked shadows
```

```text
H2 CC_HALO_SPAN_01
Single stone arch span of a monumental circular aqueduct that bridges a road: a heavy flat-topped masonry span about three and a half times as long as tall, with one wide shallow segmental arch opening underneath that spans almost the whole length;
flat vertical ends so that it joins the carved beams on both sides; flat top deck; thickness about the same as the height;
large ashlar blocks with radiating voussoir stones around the arch and an ornate carved cornice band of angular geometric relief along both long sides at the top;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no piers or legs below the arch springing;
single object, game asset, PBR, no baked shadows
```

```text
H3 CC_HALO_SPAN_02
Single stone arch span of a monumental circular aqueduct that bridges a wide road: a heavy flat-topped masonry span about four times as long as tall, with one wide shallow segmental arch opening underneath that spans almost the whole length, a carved keystone at the crown;
flat vertical ends so that it joins the carved beams on both sides; flat top deck; thickness about the same as the height;
large ashlar blocks with radiating voussoir stones around the arch and an ornate carved cornice band of angular geometric relief along both long sides at the top;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no piers or legs below the arch springing;
single object, game asset, PBR, no baked shadows
```

## 00. 🔴 今、置いてほしい物（v16・2026-11-22・docs/93 P0 = 可動橋の部品とサブ拠点の結晶の台座の残り）

Ric 2026-11-22（docs/78 §5n-8）:「残りの 3D は後で当てる。今は部品をフォルダに置くのを優先」。当てるのは P3（docs/93）。
「今の状態」は置き場のフォルダの実物（2026-11-22 の一覧）から書いた。置き場 = `assets/ai_models/core_conquest/<群>/`・同じ名前へ上書き（原本は CC が書き換えない）。

| 順 | ID | 物 | 置き場（ファイル）| 今の状態（フォルダの実物）| 次に作るときの要点（文 = §2-E の各節）|
|---:|---|---|---|---|---|
| 1 | **E2** ◎ | サブ拠点の結晶の台座（中州の真ん中の八角の台・2 個置く）| `isle/CC_RELIC_PLINTH_01.glb` | 🔴 **未**: 在るのは 2 体目（2026-11-19 08:03・8.2 MB）= 棚（§0f）。盤面は手続きの八角のまま | **八角の下絵から Image to 3D**（文で 2 回外れた）。幅 6 × 高さ 2.4（比 2.5 : 1）・縦の 8 面は上の縁まで 1 枚の面（面取り 3 cm 以内）・面に横の溝や段を付けない・窪みは浅く（深さ 0.2 m 以内・r ≤ 2.2 m）|
| 2 | **E13** ◎ | 可動橋の閂（葉の付け根を塞ぐ低い柵・4 節 × 2 = 8 個）| `bridge/CC_TB_BAR_01.glb` | 🔴 **未**: 在るのは 2 体目（2026-11-18 14:44）= 棚（寝た梁 + 地面の板）。盤面は手続きの形 | 2 回外れた = 文より下絵（Image to 3D か Multi-view）。立った 1 枚の厚い柵・柱の間を抜かない・足元に板を付けない |
| 3 | **E14** | 落とし口の襟（葉の下面の角の石・16 個）| `bridge/CC_TB_HATCH_COLLAR_01.glb` | 🔴 **未**: 在るのは 2 体目（2026-11-18 14:46）= 棚（無垢の箱 = L 字でない）。盤面は手続きの箱 | **L の字の下絵から Image to 3D**（文で 2 回外れた）。上から見て L 字・内側の角が抜けている |
| 4 | **#41** | 受けの塔の軸（葉を途中で受ける塔の中ほど）| `halo/CC_PIER_SHAFT_01.glb` | ⚪ **代わりで組めている**: 在る物（2026-11-18 14:49）は 3 つに分かれて浮く = 棚。軸は #42 を 2 本積んだ | 任意。出すなら「1 本のつながった柱・途中で途切れない」|
| 5 | E12 | 運搬カート | `bridge/CC_TB_CART_01.glb` | ⚪ **保留**（無い・置き場を決めていない = 走れる面の上に当たりの無い物を置かない）| 頼まない（置き場が決まってから）|
| — | 葉の桁・床板・軌条 | 葉の両縁の低い壁・道の面 | —（発注なし）| CC の仕事（P3）: 桁 = 棚の腰壁を並べる・床 = UE の材 | — |

- ✅ **可動橋でもう置かれている物（12 種のうち使っている 10 種）**: E4 塔・E5 腕・E6 重り・E8 肋・E9 巻き上げ機・E10 受け台・E11 車止め・E16 葉の先の受け・E18 軸受け・E19 留め金具 + 受けの塔 #40・#42・#43。取り下げ = E7 鎖・E17 根元の軸。
- 形を発注へ寄せるなら（任意・今は組めている）: §0e の末尾の 6 行（#43・E18・E16・E11・E10・E8）。
- 可動橋と台座の外で、まだ無い物（急がない）: 中州の岩の台 **#27・#28**（`rock/CC_ISLAND_ROOT_01 / 02.glb` = 無い・今は無地の円筒）/ スキルの物 **F1 追尾ドローン・F2 修理点の台**（`skills/` = フォルダもまだ無い・§2-F）。
- 🔴 置いたら CC が測る（◎ = 機体の帯 ±10 cm の物差し）。外れたら棚に置くだけで、仮の形のまま残す（今までと同じ）。E2 の 3 体目を受け入れるときに `SHELF_NO_CONFORM` の行を外す（§0f）。

## 0b. 🔴 受け取った 5 体（v7・2026-11-16・C-4H）— 測った数と名指し（元 = `tools/look/c4h/assets_report.md` §1）

| 鍵 | 三角形 | 来た形 | 発注との差 | 使い方（組んだ形）|
|---|---:|---|---|---|
| CC_MESA_02 | 17,465 | 岩塔（高さ = 幅の 1.49 倍・足跡はほぼ円）| 比は発注の内・面数は目安の 1.09 倍 | 隣どうしの対の**片方**の主の台地へ（4 か所）。半分以上は雲海の下（見えるのは上の 43〜50%）= #45 の文「脇に添える」とは違う使い方（REPORT_C4H §5.4 [F1]）|
| CC_CAUSEWAY_PIER_M01 | 10,520 | アーチの壁（アーチは道に沿って抜ける）| 厚み +37% | 中環・側面・中央レーン（横に 2 枚）。41 個 |
| CC_CAUSEWAY_PIER_M02 | 8,928 | 広いアーチ 1 つの壁・背が低い | 長さ +25%・厚み +42% | 同上。床の幅を越えるので長さ × 0.83〜0.87（物差しの内）。36 個 |
| CC_CAUSEWAY_PIER_N01 | 8,479 | 🔴 **四角い無垢の塔**（アーチの貫通 0.2〜0.3%）| 比 −43% / +83% = 発注の「アーチの貫通した壁」と違う | 外環・門の道・中州の入口。一様の倍率（伸ばさない）。48 個 |
| CC_CAUSEWAY_PIER_N02 | 13,329 | 🔴 同上（控え壁つきの塔）| 比 −16% / +172%・面数は目安の 1.48 倍 | 同上。48 個 |

- ✅ **N01・N02 = 合格・そのまま（Ric 2026-11-17・X 群）**。以下は v7 の記録: 🔴 **N01・N02 を出し直すかは Ric の判定**（RUNBOOK W14）。出し直すなら #11・#12 の文に「壁 = 道を横切る薄い板・アーチが板を貫通する・塔にしない」を足す。使わない形 = `cc_stage2.CPIER_FAM` から N の 3 行を消して書き出し直す（外環の下は手続きの箱のまま）。
- 🔴 M01・M02 のテクスチャは暗く濃い紫（発注の「淡い・暗くない」と違う）。材は近い台地と同じ枝（表の色相 × テクスチャの輝度）で受けた。
- 切り替え: `xgear.CCKitAsset 8351991` = 組み込み前 / `25129207` = 橋脚だけ新 / `12546295` = 台地だけ新。費用 = 5 体の合計 +0.12 ms（橋脚 +0.09・台地 +0.01）。
- §4b の決まりの v5（台地）: 前の割り当て（s3_mesa）を写し、隣どうしで同じ資産の対の片方だけを MESA_02 に替える（`cc_stage2.MESA4_MODE = "pairs"`）。環の全体を回し直す形（"ring" = 12 か所が動く）は採らなかった。

## 0c. 🔴 受け取った 10 体（v9・2026-11-17・C-4H 段 4）— 測った数と名指し（元 = `tools/look/c4h/assets_report3.md`）

| 番号 | 鍵 | 三角形 | 判定 | 使い方 / 理由（来た形）|
|---|---|---:|---|---|
| — | OPERATOR_01（gears/）| 14,145 | ✅ 使う | 前 = 目（センサーの頭）の側 = 原本の +X（Multi-view の欄ずれ = Front が真上・Back が正面）。形の推定（細く低い端）は尾の先を前と読む → 目の側の表で決めた（`cc_gear_intake.FRONT_BY_EYE`・17 も同じ表を読む）。参照画 `concept/ref/CORE_CONQUEST/operator_ref.png` と合う |
| E4 | CC_TB_TOWER_01 ◎ | 17,572 | ✅ 使う（3 段）| 来た形 = 高さ ÷ 幅 1.68・上へ 20% 細る。2 段では倍率 0.69 = 物差しの外 → **3 段 × 4 本 = 12 個**（帯 +0.15〜+1.01m で p5 −4.9 / p95 +9.1cm ✅）|
| E5 | CC_TB_LIFTBEAM_01 | 8,123 | ✅ 使う | 1 本 = 3 節 × 4 = 12 個。倒れた姿の向きで固定（腕と重りは今の C++ で動かない = 先の版）|
| E6 | CC_TB_COUNTERWEIGHT_01 | 10,929 | ✅ 使う | 4 個。輪の頂を腕の外の端の下面へ（吊りの鎖の役も持つ）|
| E9 | CC_TB_WINCH_01 | 13,932 | ✅ 使う | 2 個。床から下は段丘まで橋脚の材の足 |
| E10 | CC_TB_SADDLE_01 | 8,077 | ✅ 使う（横に 3 個）| 来た形 = 背が高い（短 ÷ 高 0.75・発注 1.90）→ 高さ 2.12m に合わせ横に 3 個 × 2 か所 = 6 個 |
| E8 | CC_TB_RIB_01 | 5,959 | 🔴 出し直し | 枠が立っている・深さ ÷ 幅 0.48（発注 0.25）= 寝かせても幅 10m で深さ 4.8m |
| E11 | CC_TB_BUFFER_01 ◎ | 5,561 | 🔴 出し直し | ほぼ立方体（1.33 : 1.32 : 1）・基部が胴より 18% 広い = 物差しの外（p5 −18cm・面の欠け 8.6%）|
| E13 | CC_TB_BAR_01 ◎ | 5,945 | 🔴 出し直し | 2 本の柱の上の梁 = 柱の間が抜ける（正面の向こうが見える 19.8%・面の欠け 16〜19%）= 物差しの外 |
| E14 | CC_TB_HATCH_COLLAR_01 | 4,355 | 🔴 出し直し | L 字でない（全面の板 + 小さな立ち上がり・上から見た占有 95%）|

- 三角形は 9 体とも目安の上限の 1.09〜1.76 倍（1 個 30,000 の内 = 受け取って数を記録）。10 体ともメッシュ 1・材 1・画像 3（4096²）・発光の係数も画像も無し・スキン 0・アニメ 0。
- 戻せる作り = `xgear.CCKitAsset` のビット s5_tower 33554432・s5_stone 67108864（既定 129986807・組み込み前 = 29323511）。当たりは前の箱のまま（塔の当たり = 類 PH_SOLID の箱）。
- 出し直しの文 = §2-E の各節（v9 で形の行を強めた）。頼む順 = §0a の上から（E2 → E13 → E8 → E11・E14 → #40〜#43 …）。

## 0d. 🔴 可動橋の見えの監査（v10・2026-11-18・C-4H 段 4 = Ric 2026-11-17 の追記・L-B 段 0 の作法）— 元 = `tools/look/c4h/audit/`

- 基準 = `audit/criteria.md`（批評役を起こす前に書いた 8 つ = P 仮組み / M 材と石の言語 / J 動く部品のつながり / O 来歴 / U 立った姿 / W 倒れた姿 / V 倒れる途中 / K 大きさと据わり・同点の規則つき）。対照の規則 = `audit/controls.md`（CC だけが読む）。
- 框 12（遠く 4 = 外環の側の上空・外の上空 120 m / 近く 8 = 機体の目の高さ・塔の頂・落とし口の下）× 立った・倒れた・倒れる途中（41°）。撮影 = 1 本のランの中で状態を A/B で切り替える（`audit/capture_bridge.py`）。
- 🔴 **r1・r2 は目隠しが破れていた**（基準のファイルに割り当て「C3 = (P, R)」と組の意味が在った = 批評役が自分の番号から組の役を推せた・r2 の批評役 C4 が名指し）→ 基準から外して **r3 で取り直した**。下の表は r3（記憶の無い新しい 4 体・目隠し）。

| 組 | 採点した批評役 | 点（80 点満点）|
|---|---|---|
| 組み込み前（仮の形 = `xgear.CCKitAsset 29323511`）| C3・C4 | 9・14（平均 **11.5**）|
| **最後**（資産 5 種 36 個 + 磨き 2 回 = 既定）| C1〜C4 | 27・29・25・33（平均 **28.5**）|
| 鏡映の対（北東の橋 = 陰性対照）| C1・C2 | 28・27（P との差 +1・−2 = ✅）|

- 陽性対照 = 差の絶対値の和 35 対 陰性 3 = ✅。磨き 2 回の寄与（r2 = 目隠しでない・参考）= 磨く前 18.0 → 後 25.75（J・U・V だけが上がった）。
- 磨きの中身（見えだけ・走れる面と当たりは変えていない・`xgear.CCBridgeLook` = 既定 7 / 0 で磨く前）: ① 天秤の腕と釣り合い重りが葉と一緒に動く（組 B・組 W = §2-E.1・腕 −12° → +24°）② 腕の内の端から葉の横の面へ吊りの索 ③ 葉の仮の形の縞を部品の座標で引く（回る葉の上を模様が滑っていた = 敵対役の次点 2）。

| 指摘（敵対役 = 一番 / 次点・批評役）| 処置 |
|---|---|
| 🔴 **一番: 葉の一式（道の面・欄干・肋・葉の先・根元の段・中ほどの柱）が仮の形のまま**（P・M・K）| 資産 = 欄干は棚の腰壁を並べる（§2-E.1 の組 L・◎ 物差し・動く葉に付ける C++）・肋 E8 / 車止め E11 / 閂 E13 / 襟 E14 は出し直し（v9）・中ほどの柱 = #40〜#43 / 道の面 = **床の材（UE）で描く = 次の版**（葉は走れる面 = 材を替えるかは Ric）|
| 次点 1: 仕掛けが動かずつながっていない（V・J）| ✅ 直した（磨き ①②）。残り = 塔の頂の軸受け **E18**・索の留め金具 **E19**（v10 新規）・葉の根元の軸 **E17**（🔴 v11 = **取り下げ**・Ric 2026-11-18「置かない」）|
| 次点 2: 縞が葉の上を滑る（V）| ✅ 直した（磨き ③）|
| 次点 3: 葉の先が受け無しで浮く・結晶の板が葉の先の上に入る（W・K）| 資産 = 葉の先の受け **E16**（🔴 v11 = **発注する**・Ric 2026-11-18「置く」）。結晶の板は当たりを持つ = 動かすかは Ric |
| 受け台の上面に座が無い（W・O）| 資産 = **E10 出し直し**（v10）|
| 重りが葉の長さに見合わない（U・J）| 見えだけで直る（倍率）= 次の版の候補（巻き上げ機・塔との取り合いを測ってから）|
| 巻き上げ機の太鼓から索が出ない・台座が平らな箱（J・O）| 見えだけで直る（索 = 磨き ② と同じ作り・台座 = 材）= 次の版の候補 |
| 葉の側壁の根元の黒い三角（08）| 未名指し（影か面の破綻か）= 次の版で同定（`xgear.WhatIsThat` の作法）|
| 立った葉が塔の何倍も高い梯子に見える（U）| 走れる面の形（葉の長さ）= 変えない（Ric の物）|

## 0e. 🔴 受け取った 13 体（v12・2026-11-18・C-4H 段 6）— 測った数と名指し（元 = `tools/look/c4h/assets_report6.md` §1・§2・§11）

| 番号 | 鍵 | 三角形 | 判定 | 理由・置き方 |
|---|---|---:|---|---|
| E2 ◎ | CC_RELIC_PLINTH_01（isle/）| 12,266 | 🔴 出し直し | **6 角の段**で来た（当たりは 8 角）+ 背の高い基部 = 物差しの外（置き方 3 案とも・最良でも p95 +41.7 cm）。中州の台座は手続きの形のまま。🔴 v13 = 役が「結晶の樹が生える台座」へ変わった = 文を書き直した（§2-E）|
| E13 ◎ | CC_TB_BAR_01 | 5,379 | 🔴 出し直し（2 回目）| 厚 0.29 × 高 0.17 の**寝た梁** + 片側の薄い**地面の板**（上から見た占有 56%）= 物差しの外（p5 −44.3 / p95 +44.8 cm）。閂は手続きの形のまま |
| E8 | CC_TB_RIB_01 | 5,897 | ✅ 使う 58 | 寝ている ✅（前回の外れ = 枠が立つ → 直った）・深さ ÷ 幅 0.18。枠の目に底板がある盆 → **裏返して**床板の下面へ（深さ 1.80 m）・受けの上 5 か所 / 葉は抜く |
| E11 ◎ | CC_TB_BUFFER_01 | 7,393 | ✅ 使う 22 | 基部の広がり無し ✅（前回の外れ = 18% 広い基部 → 直った）・立方体（1.05 : 1.05 : 1）→ 物差しが **11 個 / 葉** で通す（置いた後 p5 −0.9 / p95 +2.2 cm）・葉の先から 1.04 m 出る |
| E14 | CC_TB_HATCH_COLLAR_01 | 5,349 | 🔴 出し直し（2 回目）| **無垢の箱**（上から見た占有 97%・4 象限とも埋まる）= L 字でない（前回も同じ外れ）→ 文では 2 回とも外れた = Image to 3D（L の字の下絵）か Multi-view を推す |
| E18 | CC_TB_PIVOT_01 | 8,337 | ✅ 使う 4 | U の受け口 + 軸の頭。🔴 受け口を横切る高まりを腕が貫く（塔の頂より上で最大 0.48〜0.62 m・切る = `cc_stage6.PIVOT_MODE`）|
| E19 | CC_TB_CABLE_EYE_01 | 2,245 | ✅ 使う 8 | 葉 4・腕 4 = 吊りの索の両端（C++ と同じ規則で置いた・UE の腕の点と cm の位まで一致）|
| E10 | CC_TB_SADDLE_01 | 6,667 | ✅ 段 5 の規則のまま 6 | 切り欠き ✅（前回の外れ = 座が無い → 直った）・🔴 切り欠きの下に抜け（正面の向こう 38%）。旧 E10 は同じ名前で上書きされた = 前の見えには戻らない |
| E16 | CC_TB_HEAD_CORBEL_01 | 10,209 | ✅ 使う 2（単独のビット）| 葉の先の下（結晶の当たりまで 7.1 m・コアの網まで 11.2 m）。🔴 **葉が立った姿（既定）で床の 18 m 上に浮く**・平らな背の面が無い（両端とも段）= Ric の判断（RUNBOOK AB）|
| #40 | CC_PIER_BASE_01（halo/）| 7,035 | ✅ 使う 2 | 受けの塔の基部 |
| #41 | CC_PIER_SHAFT_01 | 9,716 | 🔴 出し直し | **網の無い高さの区間 2 つ**（28.8〜32.1%・67.9〜76.7%）= 3 つに分かれて浮く。軸は #42 を 2 本積んだ |
| #42 | CC_PIER_SHAFT_02 | 10,408 | ✅ 使う 4 | 受けの塔の軸 × 2 / 組 |
| #43 | CC_PIER_CAPITAL_01 | 7,150 | ✅ 使う 2（上下を回す）| 来た形は上へ細る（発注の「上へ開く」の逆）→ 上下を回して柱頭。頂は水平 = 傾いた葉の下面へ 0.23 m 入る（前の仮の箱と同じ）|

- 置いた後（盤面 B・build 48）: 可動橋の見えの監査 r4（批評役 4 体・前と同じ作法）= 組み込み後 29.5 / 80・前の版 27.0（陰性対照 ✅・陽性の決まりには届かない）。残る一番の欠点 = 葉の桁（側の低い壁）の縞の板・軌条の黒い角棒・葉の先と落とし口の箱・根元の段の無地の箱（= 組 L の桁を棚の腰壁で組む物・E14 の出し直し）。費用 = GPU +0.06 ms（既定 対 段 5 の既定）。
- 任意の出し直し（今は組めた・発注の形へ寄せるなら）: #43「wider at the top than at the bottom」/ E18「only the cradle block, no pillar; the cradle floor runs straight out through both open ends — no ridges or lips across the cradle」/ E16「the back face is one flat vertical plane; six times longer than deep」/ E11「four times longer than tall」/ E10「solid under the notch — no passage through it」/ E8「an open frame — the cells between the ribs are open through (no bottom plate)」。

## 0f. 🔴 E2 の 2 体目（v14・2026-11-19・C-4H 段 9）— 測った数と名指し（道具 = `tools/look/c4h/c4h9/e2_accept.py`・数 = `e2_accept.txt`）

- 置かれた物: `isle/CC_RELIC_PLINTH_01.glb`（同じ名前へ上書き・8.2 MB・tris 8,610・メッシュ 1・材 1・画像 3）。原本は 1 バイトも書いていない。
- 🔴 **条件は数を見る前に決めた**（docs/81 v13 の 5 条件を数にした）: ① 上から見た輪郭（側の帯の頂点の凸包）に正 n 角形（n = 3〜12）を当て、ずれが最も小さい n = 8 / ② 当たりの八角柱（頂点の半径 3.0・高さ 1.2 m）へ、帯 床 +0.15〜+1.2 m で面のずれ p5 ≥ −10・p95 ≤ +10 cm・平均 ≤ 5 cm（`cc_face_fit` の作法）/ ③ 上面（縁 0.15 m を除く・r > 2.2 m）の高さのずれ p1 ≥ −5・p99 ≤ +5 cm / ④ 頂より 5 cm 以上低い格子の最も外の半径 ≤ 2.2 m / ⑤ 頂 + 5 cm を越える格子 0。置き方 = docs の「全高 2.4・下 1.2 を沈める」が先・外れたら「面を当たりへ合わせる」を名指しで試す。
- 対照（毎回・外れたら止まる）: 陽性 = 解析の八角柱 + 窪み r 1.5 = 5 つとも ✅ / 陰性 = 6 角柱（① ✗）・R 3.15 の八角柱（② −13.9 cm）・縁の立ち上がり 0.10 m（⑤ ✗）・r 2.3〜2.6 の窪み（③④ ✗）・上の錐 0.5 m（⑤ ✗）・前の 6 角の conform（① n = 6 ✗）。🔴 対照で道具の誤りを 2 つ見つけて直した（輪郭の角の読みが半周期ずれていた・頂の面を「環の中央値」で取ると環を覆う窪みを頂と読む）。
- 結果: 8 角 ✅（正 n 角形の当てはめ = n 8 のずれ 0.009・n 6 = 0.048）だが**比 0.96**（頼んだ幅 ÷ 高さ 2.5 = ほぼ立方体で来た）。docs の置き方（全高 2.4・下 1.2 を沈める）= 幅 2.32 m（当たりの面の間 5.54 m）で面のずれ +163 cm。面を当たりへ合わせた置き方（×5.89 = 5.57 × 5.57 × 5.78 m・4.49 m を床に沈める）でも: ② 縦の面 p5 −1.3 / p95 **+17.7** cm・平均 6.5（帯の中ほど 0.35〜1.05 m は ±10 の内・外れは **上の縁の面取り**〔幅 0.25 m・縁で 13〜20 cm 落ちる〕と **頂の 1 m 下の横の溝**〔+15〜21 cm〕）/ ③ 上面の平ら p1 **−7.0** cm（縁の面取り）/ ④ 窪み自体は r ≤ 1.4 m（割れ目は r 2.2 まで）だが縁の面取りが r 2.82 m で「5 cm 以上低い」に入る / ⑤ 頂 +5 cm を越える格子 1（+9 cm・結晶ではない小さな出っ張り）。窪みの深さ 1.38 m（置いた寸法で）= 樹の根元（立った束 r0 0.4〜1.6 m・上面の高さ）は窪みの上に浮く見込み。
- 扱い: 🔴 **棚**（Ric 2026-11-19「外れたら棚に置き、何が外れたかを数で書く」）。中州の台座は手続きの八角（当たり）のまま・札も出たまま。原本は置き場に残した。🔴 受け入れの道具（`tools/cc_kit_intake.py`）は、この原本の原点が水平に底の中心から 1.1 cm 外れている（許し = 最長辺の 1%）で止まった = Ric の起動の content も止まる → **棚の資産は conform しない表 `SHELF_NO_CONFORM` に入れた**（理由を印字して進む）= 加工済みと UE の網は前の 1 体目（6 角）のまま（置かない = 見えは変わらない）。**3 体目が来たらその行を外す**。
- ✅ **Ric の判断（2026-11-19 AE の判定）= Ric が作り直す（八角の下絵から Image to 3D）**。届くまでは今の八角の仮の形のまま。`SHELF_NO_CONFORM` の E2 の行は **3 体目を受け入れるときに外す**（鍵で飛ばす = 外さないと 3 体目も飛ばされる）。画素の基準は、台座が入って Ric の合格が出た後に 1 回だけ登録する。
- 🔴 次に頼むとき（3 回目 = 下絵から）: 比 2.5 : 1（幅 6 × 高さ 2.4）・**縦の 8 面は上の縁まで 1 枚の面（縁の面取りは 3 cm 以内）**・**面に横の溝や段を付けない**・窪みは浅く（深さ 0.2 m 以内・r ≤ 2.2 m）。

## 0a. 🔴 頼む順（v6・**上から順に生成する**）

🔴 **先に頼む物 = 増築の仮の形**（盤面 B に斜めの縞の箱で建っている 28 個・確認部屋で「仮: 何（番号）距離」の札が出る）。Ric の実走で増築は合格（2026-11-16・RUNBOOK U 群）= 置き方と形は決まった。
下の表の上から生成して `assets/ai_models/core_conquest/<群>/` へ置く。文（英語プロンプト）と寸法は §2-E。**触れる物（◎）は CC が物差し（機体の帯 ±10 cm）で測ってから使う** = 外れたら棚に置くだけで、仮の形のまま残す。

| 順 | 番号 | ファイル（置き場の群）| 今の仮の形 → 何になるか | 置く数 | 動く組（§2-E.1）| 触れる |
|---:|---|---|---|---:|---|:-:|
| 1 | E4 | CC_TB_TOWER_01（bridge/）| ✅ **受領（v9・§0c）= 3 段 × 4 本 = 12 個で組んだ**（来た形は 2 段では物差しの外）。軸の塔 = 可動橋のたもとの 5 × 5 × 26 m の箱 4 本 | 12 | 動かない | ◎ |
| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 🔴 **出し直し（v12・§0e = 6 角で来た = ◎ の物差しの外 / v13 = 結晶の樹が生える台座へ書き直した / v14・§0f = 2 体目も外れ = ほぼ立方体・縁の面取り・溝 → 八角の下絵から Image to 3D か Multi-view）**。中州の真ん中の八角の台 2 つ（サブ拠点の芯 = 台座の上に結晶の樹が生える）| 2 | 動かない | ◎ |
| **3** | E13 | CC_TB_BAR_01（bridge/）| 🔴 **出し直し 2 回目（v12・§0e = 寝た梁 + 地面の板 = ◎ の物差しの外 / v9 = 柱の間が抜ける）**。閂 = 橋が立っている間、台と葉の付け根の間を塞ぐ低い柵（4 節を並べる）| 8 | 出入りする | ◎ |
| 4 | E8 | CC_TB_RIB_01（bridge/）| ✅ **受領（v12・§0e）= 58 個（裏返す・受けの上 5 か所 / 葉は抜く）**。葉の下面の肋 = 立った葉（高さ 178 m）の裏に 5 m ごとに見える | 68 | 組 L（葉）| |
| 5 | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| ✅ **受領（v9・§0c）**・🔴 **v10 = 葉と一緒に動く**（腕 = 倒れた姿 −12° → 立った姿 +24°・重りは吊りの点と一緒に鉛直のまま上下・腕の内の端から葉の横の面へ吊りの索 = `xgear.CCBridgeLook`）。天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |
| ~~6~~ | ~~E7~~ | ~~CC_TB_CHAIN_01（bridge/）~~ | 🔴 **取り下げ（v8 = 鎖の筒を撤去・Ric 2026-11-17）** | — | — | |
| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| ✅ **E11 受領（v12・◎ 物差しの内 = 11 個 / 葉 = 22 個）**・🔴 **E14 出し直し 2 回目（v12 = 無垢の箱 = L 字でない → Image to 3D か Multi-view）**。採取台の先の車止め / 落とし口の下の襟（葉の下面の角の石・v8 も残す = 自由落下の口の縁）| 6・16 | 組 L（葉）| ◎・— |
| 8 | E9・E10 | CC_TB_WINCH_01・CC_TB_SADDLE_01（bridge/）| ✅ **受領（v9・§0c）= 受け台は横に 3 個 × 2 か所 = 6 個**。巻き上げ機の小屋（台の脇）/ 受け台（水道橋の上の石の枕）| 2・6 | 動かない | |
| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| ✅ **受領（v12・§0e）= #40・#42 × 2・#43（上下を回す）で 2 組**・🔴 **#41 は出し直し（3 つに分かれて浮く）**。受けの塔 = 倒れた葉を途中で受ける 4 × 4 × 18.6 m の塔 2 本（ハローの橋脚の組と同じ部品）。🔴 v10 の監査 = 4 体とも「葉の中ほどの縞の角柱」を仮組みの筆頭に挙げた | 2 組 | 動かない | |
| 9a | E18 | CC_TB_PIVOT_01（bridge/）| ✅ **受領（v12・4 個・受け口の高まりを腕が最大 0.62 m 貫く = 名指し）**。v10 新規（監査 J）。塔の頂の軸受け = 天秤の腕が塔の頂に「載っているだけ」に見える（支点の軸が無い）→ 腕を受ける U の受け口 + 横の軸の頭 | 4 | 動かない（腕はその中で回る）| |
| 9b | E19 | CC_TB_CABLE_EYE_01（bridge/）| ✅ **受領（v12・8 個 = 葉と腕の動きに載せた）**。v10 新規（監査 J・M）。索の留め金具 = 吊りの索が葉の縁と腕の端に「触れて終わる」（留めが無い）→ 葉の横の面と腕の内の端に付ける目環の付いた石の耳 | 8（葉 4・腕 4）| 組 L・組 B（C++ で付けて動かす = §11 の 5 と同じ作り）| |
| 9c | E10 | CC_TB_SADDLE_01（bridge/）| ✅ **受領（v12・切り欠きあり = 段 5 の規則で 6 個）**。v10 出し直し（監査 W・O）。来た形の上面が平ら = 葉が載る座（切り欠き）が無い。文の「切り欠き」を形の行の先頭へ | 6 | 動かない | |
| 9d | E17 | CC_TB_HINGE_01（bridge/）| ❌ **v11 = 取り下げ（Ric 2026-11-18「置かない」）= 頼まない**。以下は v10 の記録: **v10 新規・置くかどうかは Ric（監査 J）**。葉の根元の軸 = 回る中心が読めない。置き場 = 葉の根元の両脇（葉の縁と軸の塔のあいだ 2 m・**台の走れる面の上**）= 触れる物になる → 置くなら物差し（±10 cm）と当たりの取り合いが要る | 4 | 組 L | ◎（置くなら）|
| 9e | E16 | CC_TB_HEAD_CORBEL_01（bridge/）| ✅ **受領・置いた（v12・単独のビット 1073741824）**・🔴 **葉が立った姿で床の 18 m 上に浮く = Ric の判断（RUNBOOK AB）**。v11 = 発注する（Ric 2026-11-18「置く」）。受け入れたら置き場（結晶の群れの外の縁・床板の下）を測ってから置く = 結晶とコアの見えを確かめる。v10 の記録: **v10 新規・置くかどうかは Ric（監査 W・K）**。葉の先の受け = 倒れた葉の先（採取台）が下から見て宙に浮く。置き場 = 結晶の群れの外の縁（光の輪 B の外 3 m・床板の下）= コアの見えと結晶の当たりに近い | 2 | 動かない | |
| **10** | #27・#28（= E1）| CC_ISLAND_ROOT_01 / 02（rock/）| 中州の岩の台 = 今は無地の円筒（r 26・床から段丘まで 14 m）の下と脇 | 2 | 動かない | |
| **11** | #9〜#12 | CC_CAUSEWAY_PIER_M01 / M02 / N01 / N02（halo/）| ✅ 受領（v7・§0b）中州の入口の橋の橋脚 2 本 × 2（🔴 v6 の「16 本 × 2」は間隔 16 m の読み違い）+ 前からの道の橋脚 159 本 | — | 動かない | |
| 12 | #45 | CC_MESA_02 | ✅ 受領（v7・§0b）背の高い岩塔 = 近い台地で同じ資産が隣どうしに 4 か所残っていた → 0（§4b の v5）| | | |
| 13 | #46・#47 | CC_SPIRE_ROCK_01 / 02 | 尖った岩 = 台地の裾と霧の中 | | | |
| 14 | #55 | CC_CRYSTAL_BED_01 / 02 | 霧の中の結晶の群れの下の無地の箱 | | | |
| 15 | #54・#56 | CC_BASE_PLINTH_01・CC_CORE_DAIS_01 | 拠点の台 / 🔴 コアの台（#56）は**コアをくり抜いた後の形で文を書き直す**まで頼まない（今の文は中の詰まった山の台）| | | |
| 16 | #48〜#52 | 灯の柱・瓦礫・段 | 道と広場の面の上に物が無い・発光が周りを照らさない | | | |
| 17 | #25・#26・#29・#37〜#39・#53 ほか優先 B | 崖・門柱・アーチ・変種 | 今ある資産で組めている = 後 | | | |
| 保留 | E12 | CC_TB_CART_01 | 運搬カート = 置いていない（走れる面の上に当たりの無い物を置かない）。置き場（台の脇の段丘）を決めてから | | | |

- ✅ 受領して組み込み済み（§1b・§1c）: #44・#57・#58（台地 3 種）・#30〜#32（遮蔽の壁 = 01・03 を組み込み・02 は棚）。
- 🔴 **取り下げ（v6・外環の壁をすべて外した = Ric 2026-11-15・docs/78 §5c.4）**: #33・#34（腰壁のモジュール = 外環の縁 172 区画に並べる物）・#35・#36（付け柱 = 腰壁の継ぎ目と折れ目）・E3（中州の入口の門柱 = 腰壁の外に立てる物）。理由と残る物は §2a。
  すでに置かれている腰壁の資産（CC_WAISTWALL_01・02・CC_PARAPET_02 = 外環で 1,168 個使っていた）は棚に残る。行き先 = **可動橋の葉の桁**（葉の両縁の低い壁 1.2 m・触れる）に並べる（§2-E.1 の組 L）。
- 🔴 番号の付いていない仮の形は無い（28 個 = 上の 1〜9 + 葉の床板・軌条 = 手続き生成のまま）。レリックそのものは今ある資産 `RELIC_01`（仮の形ではない）。
- 🔴 **資産の予算の線（Ric 2026-11-15 = REPORT_LC_0 §7 を採用）**: 盤面 1 つの資産の合計で GPU 1.0 ms まで・1 種を足すたびに統制ランで前後を測り +0.14 ms を超えたら名指し・1 個 ≤ 30,000 枚・Nanite・影を落とす灯は増やさない。今 = 資産 1,841 個で 0.28〜0.37 ms（REPORT_LC_1 §2）から腰壁 1,168 個を外して −0.23 ms（REPORT_C2P_1 §2.5）。
  数の多い物（鎖 192・肋 68・葉の桁 約 330）は 1 個 ≤ 4,000 枚で頼む。動く葉に付く物（肋 + 桁 + 車止め + 襟 = 1 本あたり約 210 個）が倒れる 20 秒の間の費用は**未測定**（資産を置く版で測る）。
- 🔴 **遠景の山は発注しない**（Ric 2026-11-13・docs/78 §5b の例外）: 中心から 1,500 m より遠い山塊（R1 = 1,600〜2,200 m・R2 = 2,800〜3,600 m・R3 = 5,000〜6,500 m）は手続き生成のまま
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
| — | ASSAULT_01 / DEFENDER_01（🔴 段 8 = 新しい機体・元 DEFENDER_NEW）/ SUPPORT_01（段 8）/ OPERATOR_01 / JAMMER_01（段 8 = 前の DEFENDER_01 を改名）（v9 で受領 = §0c・段 8 = docs/84 §12）| 機体 | 最長辺 3.2 × 役割の倍率 | 約 13,000〜15,000 | 5 | gears/ | 変わらない |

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
- 🔴 v6: 各節の「優先 A / B」は前の版の札。**順は §0a が勝つ**。#33〜#36 は取り下げ（§2a）。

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

（#33・#34 = 腰壁のモジュール / #35・#36 = 付け柱 は v6 で取り下げた = §2a。文は git の履歴 = v5 に残る。）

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

🔴 v12 = 出し直し（来た形 = 高さの 28.8〜32.1%・67.9〜76.7% に網の無い区間 = 3 つに分かれて浮く）。下の文の 2 行目を足した。

```text
Square stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;
one single solid piece: the ashlar courses are carved into one continuous block — no gaps between the courses, no separate floating blocks;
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

### 2-E. 🔴 増築の仮の形を資産にする発注（v6・Ric 2026-11-16 = 増築は実走で合格・C-2P を閉じる）

- 建っている形 = MW（中州 西 2 + 宙に浮く RELIC_01・可動橋 東 2）・コア = 結晶の輪（内部 r 31・入口 4）・落とし口 4（REPORT_C2P_1・`tools/c2n/designer/design_c2p.py`）。下の寸法と個数は**建てた形の台本から数えた**（v5 までは段 0 の案の数だった）。
- 仮の形の一覧（位置つき）= `data/cc_halo_b.txt` の `ph` 行。確認部屋の札 = `xgear.CCPlaceholder 1`（既定）。資産が置かれたら、その類の箱を資産へ替える。
- 作法は §0 のまま: 1 部品 = 最長 ÷ 最短 ≤ 4・発光と金属は頼まない（黒い鉄に見せる所 = 鎖・軌条・桁の縁 は UE の材で付ける）・平たい物と細い物（床板・軌条・光の線・筒の輪・縁石・着地の印）は手続き生成のまま・鋭い角。
- 🔴 **動く部品は 1 つずつ別の GLB で頼む**（組にまとめた 1 体で頼まない）。原点と回る軸は CC が UE の側で付ける（原本は無加工）。動く物は裏も下も見える = 文に「全部の面を仕上げる」を入れてある。

#### 2-E.1 可動橋を動く組に分ける（1 本あたり・2 本とも同じ）

| 組 | 動き方 | 入る部品 | 今（C-2P 段 1）|
|---|---|---|---|
| **組 L = 葉** | 軸の線（台の先・床の高さ）のまわりに 82.5° 回る（20 秒）。全部が 1 つの塊で動く | 床板 178.2 × 10 × 1.6 m（手続き）・**桁** = 両縁の低い壁 1.2 m（◎ 触れる・棚の CC_WAISTWALL_01・02 / CC_PARAPET_02 を並べる = 1 本あたり約 165 個）・軌条 2 本（手続き）・**肋 E8 × 34**・採取台 18 × 9 m（床 = 手続き・落とし口 2）・**車止め E11 × 3**（◎）・**落とし口の襟 E14 × 8** | 動く（`xgear.CCBridge 2 / 3`）。仮の形 = 類 `BR_*_LEAF`（当たり）・`BR_*_LEAFV`（見えだけ）|
| **組 B = 天秤の腕** | 塔の頂の軸のまわりに回る（葉が倒れると腕の内の端が下がる）。1 本に 2 組 | **腕 E5 × 3 節**（長さ 30 m = 内へ 20 + 外へ 10）| 🔴 動かない（倒れた姿の向きで固定の仮の形）。動きは資産を置く版か C-3 |
| **組 W = 釣り合い重り** | 腕の外の端に吊られて、鉛直のまま上下する。1 本に 2 つ | **重り E6 × 1**（4.4 × 4.4 × 6 m）+ 吊りの短い鎖（1 m・手続き）| 🔴 動かない（同上）|
| **出入りする物** | 動かないが、橋の姿で在る / 無いが替わる | **閂 E13 × 4 節**（◎・立っている間と倒れる間だけ在る）/ **鎖の筒 = 鎖 E7 × 96**（倒れた姿のときだけ在る・筒の当たりは手続きの面 4 枚 × 2）| 替わる（類 `BR_*_BAR`・`BR_*_CHUTE`）|
| **動かない物** | — | **軸の塔 E4 × 2 段 × 2 本**（◎・5 × 5 × 26 m）・塔の足（段丘まで・今の橋脚の材）・**巻き上げ機の小屋 E9**・**受けの塔 #40〜#43 の組**（4 × 4 × 18.6 m・頂 z 4.64）・**受け台 E10**（水道橋の上・z 12 から 2.1 m）・積み替えの台 24 m 幅（床 = 手続き）| 仮の形 = 類 `PH_SOLID`（当たり）・`PH_STONE`（見えだけ）|

- 🔴 v5 の表は車止め E11 を「動かない物」と書いていた = 誤り。建てた形では採取台の先（葉の先の端）に在る = **葉と一緒に動く**。
- 葉の桁を棚の腰壁で並べる数（約 165 個 / 本）は「外環で 2,520 m に 1,168 個 = 1 個 2.16 m」と葉の縁の長さ（主部 120.0 + 先の部 49.1 = 169.1 m × 2 縁 + 採取台の脇）からの見込み = 置く版で数え直す。葉の上は機体が走る = 物差し（±10 cm）は葉の上の面で測り直す。

#### 2-E.2 中州・落とし口・鎖の筒・レリックの台

| 所 | 今の仮の形 / 手続きの形 | 資産にする物 | 手続きのまま残す物 |
|---|---|---|---|
| 中州 2（r 26・南西と北西）| 床 = 無地の円盤・脇 = 無地の円筒（床から段丘まで 14 m）・遮蔽 3（箱）| 岩の台 = **#27・#28（E1）** を 1.3 倍で下と脇に。脇の裾 = 棚の CC_RimRock（広場の裾と同じ作法）。遮蔽 3 × 2 = 棚の CC_WALL_FLUSH_01・03 / CC_COVER_BOX_10B（測って合う物）。入口の橋の橋脚 2 × 2（v7 で直した・16 は間隔 m）= **#9〜#12** | 床・制圧の環の線・縁の白い線・縁石（高さ 0.10 m）|
| 結晶の樹が生える台座 2（v13・前 = 宙に浮くレリックの台）| 八角の台 r 3・高さ 1.2 m（◎ 当たり）| **E2**（6 × 6 × 2.4 m で頼み、下 1.2 m を床に沈める）| 🔴 C-4H 段 7: 台座の上の結晶の樹（段 T1 13 / T2 19 / T3 28 m・当たり無し）と襟（状態の色）= CC の手続き生成（`crystal_tree.py`）。前の光の環（R 4.5・z 6）は樹を出さないときだけ。`RELIC_01` は外した（docs/70 §8）|
| 落とし口 4（5 × 5 m・採取台の上）| 床板に開いた四角い口。縁に段は無い（機体は縁からそのまま落ちる）| **E14 落とし口の襟** = 床板の下面で口の 4 つの角を巻く石（見えるのは下から = 触れない）| 口の縁の線（床の材）・🔴 口の上に縁石や枠は置かない（当たりが変わる = 走れる面と当たりは Ric の物）|
| 🔴 v8 撤去 = ~~鎖の筒 4~~（口の下・内法 5.6 × 5.6 m・高さ 20.6 m・下端 = 内部の床 +3 m）| 壁 4 枚（厚み 0.15 m・当たり）= 縞の板 | **E7 鎖の節**を 1 筒に 12 条（1 面 3 条）× 4 節（4.8 m × 4 = 19.2 m）= 48 個 × 4 筒 = **192** | 筒の当たりの面（見えなくする）・筒の輪・着地の印（床の白い輪 r 3）|

#### 2-E.3 発注の表（建てた形から数えた）

| 番号 | ファイル | 役 | 寸法の目安 m（1 個）| 置く数 | 面数の目安 | 触れるか |
|---|---|---|---|---:|---:|---|
| E1 | （発注済み #27・#28）CC_ISLAND_ROOT_01 / 02 | 中州の岩の台（床の下・雲から立つ）| 40 × 40 × 36 を 1.3 倍 | 2 | — | 無し |
| E2 | CC_RELIC_PLINTH_01 | 結晶の樹が生える台座（八角の 1 段の台・上面は平ら + 浅い割れた窪み）（v13）| 6 × 6 × 2.4（下 1.2 m は床に沈める）| 2 | 4,000〜8,000 | ◎ 縦の 8 面は 1 枚の面（当たりの八角から ±10 cm）・上面の平ら ±5 cm |
| E4 | CC_TB_TOWER_01 | 軸の塔（2 段に積む）| 5 × 5 × 13 | 8 | 5,000〜10,000 | ◎ 4 面とも 1 枚の面・張り出し無し |
| E5 | CC_TB_LIFTBEAM_01 | 天秤の腕の節（3 節つなぐ）| 10 × 2.5 × 2.5（仮の形の太さは 1.6 m。比 4 の内で頼む = 太さは見えだけ・当たり無し）| 12 | 3,000〜6,000 | 無し |
| E6 | CC_TB_COUNTERWEIGHT_01 | 釣り合い重り（石の塊を枠で吊る）| 4.4 × 4.4 × 6 | 4 | 4,000〜8,000 | 無し |
| ~~E7~~ | ~~CC_TB_CHAIN_01~~ | 🔴 取り下げ（v8）~~鎖の節（大きな輪 4 つ・つないで使う）~~ | 1.2 × 1.2 × 4.8 | 192（v5 = 208 は段 0 の数）| ≤ 3,000 | 無し（筒の当たりは手続きの面）|
| E8 | CC_TB_RIB_01 | 葉の下面の肋の節（5 m ごと・桁 2 本 + 横の肋の枠）| 10 × 5 × 2.5（建てた肋は床板の下へ 0.9 m。深さは置くときに合わせる）| 68（34 × 2 本）| ≤ 4,000 | 無し |
| E9 | CC_TB_WINCH_01 | 巻き上げ機の小屋 | 8 × 6 × 6（床から上。下は段丘まで今の橋脚の材）| 2 | 6,000〜12,000 | 無し（走れる面の外）|
| E10 | CC_TB_SADDLE_01 | 受け台（水道橋の上の石の枕）| 10 × 4 × 2.1 | 2 | 3,000〜6,000 | 無し |
| E11 | CC_TB_BUFFER_01 | 車止め（採取台の先の低い石の塊・3 つ並べて 18 m）| 6 × 0.6 × 1.6 → **6 × 1.6 × 1.6 で頼み、CC が測って置く** | 6 | 3,000〜5,000 | ◎ 胴と同じ面 |
| E13 | CC_TB_BAR_01 | 閂の節（4 節を並べて 14 m）| 3.5 × 0.8 × 1.2 | 8 | 2,000〜4,000 | ◎ 台の側の 1 面は 1 枚の面・笠も基部も胴と同じ面 |
| **E14**（v6 で新規・v8 も残す = 自由落下の口の縁）| CC_TB_HATCH_COLLAR_01 | 落とし口の襟（床板の下面で口の角を巻く L 字の石）| 2 × 2 × 1 | 16（4 角 × 4 口）| 2,000〜4,000 | 無し（葉の下面）|
| **E16**（v10 新規・🔴 v11 = 発注する）| CC_TB_HEAD_CORBEL_01 | 葉の先の受け（段の付いた石の持ち送り・上面が平らな棚）| 18 × 3 × 4 | 2 | 4,000〜8,000 | 無し（床板の下）|
| ~~**E17**~~（v10 新規・❌ v11 = 取り下げ）| CC_TB_HINGE_01 | 葉の根元の軸（太い横の胴 + 両端の平らな蓋 + 下の受け台）| 3 × 2 × 2 | 4 | 3,000〜6,000 | ◎（台の上に置くなら）|
| **E18**（v10 新規）| CC_TB_PIVOT_01 | 塔の頂の軸受け（U の受け口の石 + 両脇の軸の頭）| 5 × 5 × 2 | 4 | 3,000〜6,000 | 無し（塔の頂 z 26）|
| **E19**（v10 新規）| CC_TB_CABLE_EYE_01 | 索の留め金具（目環の穴の付いた石の耳）| 1 × 0.6 × 1 | 8 | ≤ 2,000 | 無し（葉の横の面・腕の端）|
| 保留 E12 | CC_TB_CART_01 | 運搬カート | 4 × 2.2 × 2.2 | 置き場を決めてから | | 無し |

- 🔴 E11 の厚み: 建てた車止めは厚み 0.6 m（比 10 : 1 : 2.7 = 1 体では出ない見込み）。厚み 1.6 m の塊で頼み、当たりの箱を資産に合わせるかどうかは測ってから（当たりが変わる = Ric の判定の物）。
- 🔴 E13 は v5 では 14 × 0.8 × 1.2 の 1 体（比 17.5 : 1 : 1.5）だった = 出ない見込み → 4 節に分けた（比 4.4 : 1 : 1.5）。それでも細い側 = 外れたら棚の遮蔽の壁（CC_WALL_FLUSH_01・03）を並べる。
- 🔴 **E2（v13）の受け入れ（CC）**: 8 角か（6 角なら棚 = 前の外れ）・縦の面の物差し ±10 cm（`cc_face_fit` の作法・床 +0.15〜1.2 m）・上面の平ら ±5 cm・面の中の窪みは上面の r ≤ 2.2 m の内（樹の根元の束の根が載る所）。上に結晶を生やした形で来たら外れ（樹は CC の手続き生成 = 重なる）。文で外れたら（2 回目）= 八角の下絵からの Image to 3D か Multi-view（E14 と同じ作法）。届くまでは今の八角の仮の形（当たり）のまま。置き場は前と同じ `isle/`（前の 6 角の glb を同じ名前で上書き = 台帳 `data/binary_ledger.json` の更新が要る）。
- 置き場: 可動橋の部品 = `assets/ai_models/core_conquest/bridge/`・中州の部品 = `assets/ai_models/core_conquest/isle/`（新しい群）。#27・#28・#9〜#12・#40〜#43 は前からの群（rock/・halo/）。

英文プロンプト（そのまま貼れる形・共通の言葉は §0 と同じ）:

```text
E2 CC_RELIC_PLINTH_01
Low octagonal stone pedestal from which a large crystal tree grows: exactly eight equal sides — an octagon, not a hexagon;
one solid octagonal block about two and a half times wider than tall, whose eight vertical faces are single flat planes from the ground up to the top edge;
the top is one flat octagonal face covering the whole block — no steps, no raised rim, no walls on top — with a wide shallow cracked socket in its middle, carved inward only, where crystals break out of the stone;
no base slab wider than the block, no overhang, no ledge, no feet, no stairs;
pale grey-violet stone (light lavender-grey, not dark), with thin pale crystal veins cut flush into the top face (the veins do not stick out);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no crystals rising above the top face; single object, game asset, PBR, no baked shadows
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
finished on all sides including the underside;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E6 CC_TB_COUNTERWEIGHT_01
Counterweight of an ancient drawbridge: a huge roughly cut stone block held in a cage of thick squared bars, slightly taller than wide, a large ring on top for hanging;
pale grey-violet stone (light lavender-grey, not dark), chipped corners, dark bars;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
finished on all sides including the underside;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E7 CC_TB_CHAIN_01（🔴 v8 取り下げ = 頼まない）
Short length of a giant chain: exactly four very thick oval links in a straight vertical line, each link as thick as a tree trunk, four times taller than wide overall;
dark weathered iron-like stone look, heavy and blunt, no thin parts;
crisp edges, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E8 CC_TB_RIB_01
Underside rib module of a stone bridge deck, lying flat: an open rectangular frame in the horizontal plane — two parallel girders along the length joined by three cross ribs — twice as wide as long and only one eighth as deep as wide; the frame lies down horizontally, it is not standing up; flat top so that a deck can sit on it;
pale grey-violet stone (light lavender-grey, not dark) with darker weathered undersides;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
finished on all sides including the underside;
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
E10 CC_TB_SADDLE_01
Massive stone saddle block that receives a lowered drawbridge on top of an aqueduct: a long low squared stone pillow, about two and a half times longer than wide and half as tall as wide,
with a shallow flat-bottomed notch cut across the top where the bridge rests; large ashlar blocks, exactly two courses tall;
pale grey-violet stone (light lavender-grey, not dark), chipped corners;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E11 CC_TB_BUFFER_01
Low stone buffer block at the end of an ancient mining platform: a heavy squared stone block four times longer than tall and as thick as tall, built of two courses of large ashlar;
one solid block with no base slab, no plinth and no wider bottom course — the bottom is exactly as wide as the body; every vertical face is a single flat plane from bottom to top, the cap is flush with the body, no overhang, no ledge;
pale grey-violet stone (light lavender-grey, not dark), worn top edge;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E13 CC_TB_BAR_01
One section of a low solid stone barrier that closes the end of a stone loading platform when a drawbridge is raised: a single squared block lying directly on the ground,
standing upright: one and a half times taller than thick and four times longer than thick; the model is only this block — no ground slab, no floor tiles, no base plate around it;
no posts, no legs, no gap underneath — the long side facing the platform is one continuous flat vertical plane from the ground to the top, no overhang, no ledge;
both ends are cut flat so that sections can be placed end to end;
pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank flush with the faces (no overhang);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

🔴 **v10（2026-11-18・可動橋の見えの監査から）**: 下の 5 本。E10 は出し直し（来た形に座の切り欠きが無い）。🔴 **v11（Ric 2026-11-18）: E16 は頼む・E17 は頼まない（取り下げ = プロンプトは記録に残す）**。

```text
E10 CC_TB_SADDLE_01（v10 出し直し）
Massive stone saddle block that receives a lowered drawbridge on top of an aqueduct: the top has a deep flat-bottomed notch cut across its whole width, one third of the block height deep, with a raised stone lip at each end;
a long low squared stone pillow, about two and a half times longer than wide and half as tall as wide; large ashlar blocks, exactly two courses tall; worn rub marks on the floor of the notch;
pale grey-violet stone (light lavender-grey, not dark), chipped corners;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E16 CC_TB_HEAD_CORBEL_01（v10 新規・v11 = 頼む）
Heavy stone corbel shelf that receives the tip of a lowered drawbridge: a long stepped stone bracket of three receding courses, six times longer than deep, with a flat top ledge;
the top ledge is one flat plane; the back face is flat so that it can stand against a wall;
pale grey-violet stone (light lavender-grey, not dark), worn top edge;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E17 CC_TB_HINGE_01（v10 新規・❌ v11 = 取り下げ = 頼まない）
Hinge of an ancient stone drawbridge: a short thick horizontal drum lying on a squared stone bearing block, the drum one and a half times longer than its diameter, flat end caps with a ring of carved bolt heads;
the bearing block is as long as the drum and half as tall; the drum sits in a half-round cradle cut in the block;
pale grey-violet stone (light lavender-grey, not dark) for the block, dark weathered drum;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E18 CC_TB_PIVOT_01（v10 新規）
Bearing saddle on top of a stone tower that carries a huge balance beam: a squared stone block as wide as long and less than half as tall, with a deep U-shaped cradle cut through it from front to back;
a thick round pin head protrudes from the middle of each side wall of the cradle; the cradle is open at both ends;
pale grey-violet stone (light lavender-grey, not dark), dark pin heads;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E19 CC_TB_CABLE_EYE_01（v10 新規）
Anchor lug for a hoisting cable: a thick squared stone block with a large round eye hole through its upper half, the eye as wide as half the block, a flat back face for mounting against a wall;
slightly taller than wide, half as thick as wide;
pale grey-violet stone (light lavender-grey, not dark) with a dark worn ring around the eye;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E14 CC_TB_HATCH_COLLAR_01
Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar seen from above — two arms meeting at a right angle, and one quarter of the square completely empty, open to the ground —
each arm as long as the piece is wide, half as tall as wide; no base slab under the L; the two inner faces of the L are single flat vertical planes meeting at a sharp right angle; the outer corner is stepped; flat top;
pale grey-violet stone (light lavender-grey, not dark) with darker weathered underside;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E12 CC_TB_CART_01（保留 = 置き場を決めてから）
Ancient ore cart for hauling crystal: a deep open box on four solid stone wheels, loaded with rough broken crystal chunks, about twice as long as wide and as tall as wide;
pale grey-violet stone and dark weathered wood, the crystal chunks are dull pale violet and do not glow;
crisp sharp edges, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

- 動く物（E5・E6・E8・E10・E11・E14）の文には "finished on all sides including the underside" を入れてある（裏も下も見える）。
- 🔴 鉄の言葉について: §0 の 4（金属の帯は出ない）に従い、文には金属を書かない。黒い鉄に見せたい所（鎖・軌条・桁の縁）は UE の材（今の GUNMETAL の類）で付ける。

### 2a. 発注しない物（残す物と理由）

| 物 | どうするか | 理由 |
|---|---|---|
| 結晶（コアの山・群生・縁の結晶・標）| CC の手続き生成（crystal_gen v2 = docs/82 §5）。母岩は棚の岩 | Ric 裁定（docs/78 §5b・docs/80 §13.7）|
| 🔴 取り下げ: v1 #8 幅広の橋脚 | #9・#10 を 2 枚並べる | 比 8.8 : 1 : 5 は出ない（§0 の 2）|
| 🔴 取り下げ（v6）: #33・#34 CC_WALL_THIN_01 / 02（腰壁のモジュール）| 頼まない。棚の腰壁（CC_WAISTWALL_01・02・CC_PARAPET_02）は可動橋の葉の桁に並べる | 外環の壁をすべて外した（Ric 2026-11-15・docs/78 §5c.4）= 並べる縁 172 区画が無くなった。葉の桁は置かれている物で足りる |
| 🔴 取り下げ（v6）: #35・#36 CC_WALL_POST_01 / 02（付け柱）| 頼まない | 腰壁の継ぎ目（約 250）と折れ目（28）が無くなった。残る胸壁 24 区画（CC_PARAPET_01）の継ぎ目は今のまま = 要ると分かったら出し直す |
| 🔴 取り下げ（v6）: E3 CC_ISLE_GATEPOST_01（中州の入口の門柱）| 頼まない。入口は縁の白い線と縁石で読ませる | 腰壁の外に立てる物だった = 壁が無いと走れる面の縁に立つ（当たり無しなら機体がすり抜ける・当たりありなら入口が狭くなる）|
| 縁石（外環の内縁 1,050 m・外縁 1,290 m・中州・入口の橋・積み替えの台）| 手続き生成のまま（類 KERB・高さ 0.10 m・当たり無し）| 平たく細い物は出ない（§0 の 2・6）・浮きの高さ 0.15 m より低い = 当たりにしない |
| 可動橋の床板・軌条・採取台の床・落とし口の縁・鎖の筒の当たりの面と輪・着地の印 | 手続き生成のまま | 平たい・細い（§0 の 2・6）・当たりそのもの |
| 🔴 取り下げ: v1 #17〜#19 標（サブ・中継・衛星）| 六角柱の結晶 1 本（当たりの 6 角柱と断面が一致）| 比 1 : 1 : 8.7〜11 は出ない・結晶の語彙の統一（敵対役）|
| 🔴 取り下げ: v1 #20 コアの台 / #23・#24 床の飾り板 | 床の材（極座標の敷石・彫りと象嵌）で描く | 平たい物は出ない（§0 の 6）|
| 🔴 取り下げ: v1 #21・#22 円柱の外装 | 崖（#25・#26・棚の 01・03）と岩の根（#27・#28）で包む | 比 8 : 1 : 14 は出ない・浮く台地に読ませる |
| 床の光の線・光の輪・制圧の光 | 手続き生成の発光（docs/82 §4.3 ビット 16・32 = 象嵌と芯）| 光の言語 = 材で描く |
| 走れる面の床 | 当たりの面のまま（床 v2 の材）| 当たりそのもの |
| 雲海・霧の層・空 | 材と面（docs/82 §4.3 ビット 4・8）| 物ではない |
| 遠景の山（中心から 1,500m より遠い山塊 R1〜R3）| 🔴 発注しない = 手続き生成のまま（Ric 2026-11-13）| 形のばらつきが効いている・資産にすると使い回し感が出る |

### 2-F. 🔴 スキルの物の発注（v15・2026-11-19・完成フェーズ 段 0 = docs/89 §4・docs/90 §3）

- 壁・天蓋・弾・分身・前触れ・ビーム・区画は**結晶と光 = CC の手続き生成と材**（発注しない）。資産が要るのは下の 2 体だけ。届くまでは仮の形（印つき）で進める。
- 置き場 = `assets/ai_models/core_conquest/skills/`（新しい群）。🔴 置く前に CC が受け入れの道具に群の扱い（前の向き・大きさ）を足す = 段 4 の前に報告で知らせる。先に置いても壊れない（回転と原点だけの加工が走る）。

| 番号 | ファイル | 役 | 寸法の目安 m | 置く数 | 面数の目安 | 触れるか |
|---|---|---|---|---:|---:|---|
| F1（優先 A）| CC_SKILL_DRONE_01 | オペレーターの追尾ドローン（敵を追って張り付く小さな機械）| 1.2 × 1.2 × 0.5 | 実行時に最大 2 | ≤ 6,000 | 弾が当たる（HP 150）・機体は素通り |
| F2（優先 B）| CC_REPAIR_PAD_01 | 修理点の装置（資源点 4 か所の床に置く低い台・上に乗れる）| 6 × 6 × 0.4 | 4 | 3,000〜6,000 | ◎ 上面は平ら ±5 cm・縁の段は 0.15 m 以下（機体が乗り上げる）|

```text
F1 CC_SKILL_DRONE_01
Small hovering scout drone for a sci-fi arena game: compact body about two and a half times wider than tall;
one faceted crystal eye lens at the front (the front is clearly readable), three short swept blade-like fins arranged symmetrically around the body;
no propellers, no legs, no landing gear, no weapons, no antennae thinner than a finger;
gunmetal armor panels with thin recessed seams, the eye lens and seams are emissive in neutral white (team color is applied in engine);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; flat-ish underside;
single object, centered, no base, no stand, game asset, PBR, no baked shadows
```

```text
F2 CC_REPAIR_PAD_01
Low octagonal repair platform set into the floor of an ancient crystal mining site: exactly eight equal sides, fifteen times wider than tall;
the top is one flat face with shallow flush-cut channels radiating from a small central crystal node that does not rise above the top face;
the outer edge is a single low bevel a vehicle can drive over, no rim, no walls, no posts, no steps;
pale grey-violet stone (light lavender-grey, not dark) with thin emissive neutral-white lines cut flush into the top;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal railings, nothing rising above the top face; single object, game asset, PBR, no baked shadows
```

## 3. 頼む順

🔴 **§0a（先頭）が頼む順の単一真実源**（v3 から・v6 で増築の仮の形を先頭へ）。前の版の「優先 A / B」は各節の見出しに残るが、順は §0a が勝つ。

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
