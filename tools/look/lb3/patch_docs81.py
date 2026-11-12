# -*- coding: utf-8 -*-
"""docs/81 v3（Ric 2026-11-13・docs/80 §13.12・docs/78 §5b の例外）: 頼む順を上へ・遠景の山は発注しない・近い台地の資産（4 種 + 岩塔 + 尖岩）と回し方・v2.2 の追記を本文へ"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\81_CC_Order_Sheet.md"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:60])
    s = s.replace(old, new)


# ---- v2.2 の追記（§5）を外す（中身は §0a と各節へ移す = 差し替え）
i5 = s.index("\n---\n\n## 5. 🔴 v2.2 の追記")
s = s[:i5].rstrip("\n") + "\n"

# ---- 版
rep("- **版: v2.1（2026-11-12・Ric の判定 = 受け入れの物差しの確定 + 触れる部品の「合う見込み」の行）**。前 = v2",
    "- **版: v3（2026-11-13・Ric の実走判定 docs/80 §13.12 = 頼む順を上から・遠景の山は発注しない・近い台地は資産）**。前 = v2.1（2026-11-12・物差しの確定）/ v2")

# ---- 頼む順（先頭）
rep("## 0. この版で分かったこと", """## 0a. 🔴 頼む順（v3・**上から順に生成する**）

L-B 段 2 で今ある資産を組んだ後（REPORT_LB_2）の批評（記憶の無い批評役 8 体・影響 4〜5 の発見）と、Ric の方針（2026-11-13）から並べた。
組んだ物 = 腰壁（WAISTWALL_01・02 / PARAPET_01・02 / COVER_BOX_10A を混ぜる）・胸壁（PARAPET_01）・遮蔽（COVER_BOX_10B）・ハローの橋脚（PIER_02 + 03）・結晶の母岩と広場の裾（CC_RIMROCK）。

| 順 | 番号 | ファイル | 何に効くか（批評の基準）| 個数 |
|---:|---|---|---|---:|
| 1 | #44 | CC_MESA_01 | 🔴 **近い台地**（盤面の中心から 1,500m の内 = 20 か所・手作りの多面体が近くで見える・R = 全部の批評役が影響 4〜5）| 4 種を回す（§4b）|
| 2 | #57 | CC_MESA_03 | 同（幅の広い卓状）| |
| 3 | #58 | CC_MESA_04 | 同（2 段の台地）| |
| 4 | #45 | CC_MESA_02 | 同（背の高い岩塔 = 台地の脇に添える）| |
| 5 | #46・#47 | CC_SPIRE_ROCK_01 / 02 | 同（尖った岩 = 台地の裾と霧の中）| |
| 6 | #9〜#12 | CC_CAUSEWAY_PIER_M01 / M02 / N01 / N02 | 道の橋脚 159 本（P =「等間隔に並ぶ無地に近い直方体」・今は石積みの目地の材だけ）| |
| 7 | #30〜#32 | CC_WALL_FLUSH_01〜03 | 遮蔽 18 基が 1 種（10B）だけ = 反復（N）| |
| 8 | #55 | CC_CRYSTAL_BED_01 / 02 | 霧の中の結晶の群れの下の無地の箱（P・G）| |
| 9 | #54・#56 | CC_BASE_PLINTH_01・CC_CORE_DAIS_01 | 拠点とコアの台が無地の円盤（P）| |
| 10 | #27・#28 | CC_ISLAND_ROOT_01 / 02 | 盤面の下側に岩の造りが無い（G）。🔴 霧の上面が −8.1m に上がった = 見えるのは床から 8m 下まで |
| 11 | #48〜#52 | 灯の柱・瓦礫・段 | 道と広場の面の上に物が無い（D）・発光が周りを照らさない（E）| |
| 12 | #35 | CC_WALL_POST_01 | 腰壁の折れ目 28 か所（今は WAISTWALL_02 を長さ 0.80 に詰めている）| |
| 13 | #40〜#43・#25・#26 ほか優先 B | ハローの橋脚の組・崖・アーチ・変種 | 今ある資産で組めている（PIER_02 + 03・CLIFF_01〜03）= 後 |

🔴 **遠景の山は発注しない**（Ric 2026-11-13・docs/78 §5b の例外）: 中心から 1,500m より遠い山塊（R1 = 1,600〜2,200m・R2 = 2,800〜3,600m・R3 = 5,000〜6,500m）は手続き生成のまま
（遠いので違和感が無く、形のばらつきが効いている。資産にすると使い回し感が出る）。境の決め方 = §4b。

## 0. この版で分かったこと""")

# ---- 遠景の山の行
rep("| 遠景の山 | 変えない（Ric）| dele と同時（docs/77 §5 v202b）|", "| 遠景の山（中心から 1,500m より遠い山塊 R1〜R3）| 🔴 発注しない = 手続き生成のまま（Ric 2026-11-13）| 形のばらつきが効いている・資産にすると使い回し感が出る |")

# ---- 頼む順の節（§3）= §0a を指す
i3 = s.index("## 3. 頼む順")
i4 = s.index("## 4. 配置")
s = s[:i3] + "## 3. 頼む順\n\n🔴 **§0a（先頭）が頼む順の単一真実源**（v3）。前の版の「優先 A / B」は各節の見出しに残るが、順は §0a が勝つ。\n\n" + s[i4:]

# ---- 台地の節（#44・#45 の用途を今の判定へ・#57・#58 を足す）
rep("| 中景の台地（今の無地の多角柱 = 画面の 7.4% を置き換える）| 台地 約 10 のうち半分 | 120 × 100 × 80 | 10,000〜16,000 | far/CC_MESA_01.glb | 無し |",
    "| 🔴 近い台地（中心から 520〜1,420m の 20 か所・今の無地の多角柱 = 画面の 7.4%）= §4b の回し方で置く | 4 種を回す | 120 × 100 × 80（幅 ÷ 高さ 1.5）| 10,000〜16,000 | far/CC_MESA_01.glb | 無し |")
rep("| 中景の台地（2 種目 = 高い岩塔）| 残り半分 | 80 × 70 × 120 | 10,000〜16,000 | far/CC_MESA_02.glb | 無し |",
    "| 近い台地の脇に添える高い岩塔（台地 1 か所に 0〜2 本・単独では置かない = 設計の台地は幅 ÷ 高さ 1.5〜2.1 で岩塔の比に合わない）| 20〜30 | 80 × 70 × 120 | 10,000〜16,000 | far/CC_MESA_02.glb | 無し |")
rep("### #46 CC_SPIRE_ROCK_01.glb（優先 B）", """### #57 CC_MESA_03.glb（優先 A・v3 で新規）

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

### #46 CC_SPIRE_ROCK_01.glb（優先 B）""")

# ---- 新規 3 件（拠点の台座・結晶の岩床・コアの台）
rep("### 2a. 発注しない物（残す物と理由）", """### #54 CC_BASE_PLINTH_01.glb（v3 で新規）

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

### 2a. 発注しない物（残す物と理由）""")

# ---- 近い台地の回し方
s = s.rstrip("\n") + """

### 4b. 🔴 近い台地の境と回し方（v3・Ric 2026-11-13 = 「遠い / 近いの境は距離と見えで CC が決めて書く」）

**境 = 盤面の中心から 1,500m。**
- 近い側 = 設計の台地（`design_default.MESAS` = 5 種 × 鏡映 4 = **20 か所**・距離 520 / 640 / 980 / 1,250 / 1,420m・半径 52〜160m・頂の高さ +10〜+92m）。
  1 面の幅 40〜85m が、画面（1600 × 900・画角 80°）で **30〜150 画素の無地の平面**として写る = 手作りの多面体と読める（参照 `concept/ref/CORE_CONQUEST/lb2_near_mesa.png`）。霧の濃さは 3〜5 割で、面の向きの差がそのまま見える。
- 遠い側 = 山塊 R1（1,600〜2,200m）・R2（2,800〜3,600m）・R3（5,000〜6,500m）。1 面は 20 画素以下・霧が 5〜8 割 = 輪郭だけが残る → **手続き生成のまま**（発注しない）。
- 🔴 近い側に掛けていた「岩の層」の材（L-B 段 2 のビット 1024）は外した（批評 =「横縞の切り株」「走査線」）。資産が来るまで近い台地は無地の多面体のまま。

**回し方（20 か所を使い回しに見せない・`tools/c2n/kit/cc_stage2.py` に足す規則）**
1. 置く資産 = 台地 3 種（MESA_01・03・04）。設計の台地の幅 ÷ 高さ（雲海の上の高さで 1.5〜2.1）に近い資産を 2 つ候補にし、**隣り合う台地（方位の順）で同じ資産を続けない**。
2. 向き = 5 通り（0°・73°・151°・212°・287°）を「台地の番号 × 2 + 象限 × 3」で回す。資産は「どの側から見ても輪郭が違う」発注（回転対称にしない）= 同じ資産でも向きで別の岩に見える。
3. 大きさ = 一様の倍率だけ（設計の半径に合わせ ±8%）。引き伸ばさない。
4. 🔴 **青と赤の鏡映の対（y → −y）で同じ資産・同じ向きにしない**（台地は当たりも射線も無い飾り = docs/82 F11 = 鏡映でなくてよい）。
5. 台地 1 か所に、岩塔（MESA_02）か尖岩（SPIRE_ROCK_01・02）を 0〜2 本添える（盤面と反対の側・半径の 0.9〜1.3 倍の所）= 輪郭をさらに崩す。
6. 滝（今の半透明の霞の筋）は、資産の切れ込み（#58 の涸れた滝の溝）に合わせて置き直す。合わなければ外す。
"""
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("docs/81 v3 ok")
