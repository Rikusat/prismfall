# -*- coding: utf-8 -*-
# docs/81 v6（C-2P を閉じる・Ric 2026-11-16）: 頼む順を先頭に（増築の仮の形 → 資産）・可動橋を動く組に分ける・外環の壁の撤去で要らなくなった発注を取り下げる
import io
import re
p = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\81_CC_Order_Sheet.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def cut(a, b):
    """a で始まる行から b で始まる行の手前までを返す（位置）"""
    i = s.index(a)
    j = s.index(b, i + len(a))
    return i, j


# ---- 1. 版の行
a = "- **版: v5（2026-11-15・docs/78 §5c.4 = 増築を仮の形で建てた C-2P 段 1 → §2-E を判定後の形へ: 別案 MW・葉 178.2 m・閂 E13 を足した・仮の形 28 個は確認部屋で名指しできる）**。前 = v4"
assert s.count(a) == 1
s = s.replace(a, "- **版: v6（2026-11-16・Ric = C-2P を閉じる: 増築の仮の形 28 個を資産にする発注を先頭へ・可動橋を動く組に分けた・外環の壁の撤去で要らなくなった発注を取り下げた〔#33〜#36・E3〕・個数を建てた形から数え直した・落とし口の襟 E14 を足した）**。"
              "前 = v5（2026-11-15・docs/78 §5c.4 = 増築を仮の形で建てた C-2P 段 1・別案 MW・葉 178.2 m・閂 E13）/ v4")

# ---- 2. §0a を差し替える
i, j = cut("## 0a. 🔴 頼む順", "## 0. この版で分かったこと")
S0A = """## 0a. 🔴 頼む順（v6・**上から順に生成する**）

🔴 **先に頼む物 = 増築の仮の形**（盤面 B に斜めの縞の箱で建っている 28 個・確認部屋で「仮: 何（番号）距離」の札が出る）。Ric の実走で増築は合格（2026-11-16・RUNBOOK U 群）= 置き方と形は決まった。
下の表の上から生成して `assets/ai_models/core_conquest/<群>/` へ置く。文（英語プロンプト）と寸法は §2-E。**触れる物（◎）は CC が物差し（機体の帯 ±10 cm）で測ってから使う** = 外れたら棚に置くだけで、仮の形のまま残す。

| 順 | 番号 | ファイル（置き場の群）| 今の仮の形 → 何になるか | 置く数 | 動く組（§2-E.1）| 触れる |
|---:|---|---|---|---:|---|:-:|
| **1** | E4 | CC_TB_TOWER_01（bridge/）| 軸の塔 = 可動橋のたもとの 5 × 5 × 26 m の箱 4 本（2 段に積む）。いちばん大きい仮の形・台の上で機体が脇を通る | 8 | 動かない | ◎ |
| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 宙に浮くレリックの台 = 中州の真ん中の八角の台 2 つ（サブ拠点の芯）| 2 | 動かない | ◎ |
| **3** | E13 | CC_TB_BAR_01（bridge/）| 閂 = 橋が立っている間、台と葉の付け根の間を塞ぐ低い柵（4 節を並べる）| 8 | 出入りする | ◎ |
| **4** | E8 | CC_TB_RIB_01（bridge/）| 葉の下面の肋 = 立った葉（高さ 178 m）の裏に 5 m ごとに見える | 68 | 組 L（葉）| |
| **5** | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| 天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |
| **6** | E7 | CC_TB_CHAIN_01（bridge/）| 鎖の筒の鎖 = 落とし口の下（橋が倒れた姿のときだけ在る）| 192 | 出入りする | |
| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| 採取台の先の車止め / 落とし口の下の襟（葉の下面の角の石）| 6・16 | 組 L（葉）| ◎・— |
| **8** | E9・E10 | CC_TB_WINCH_01・CC_TB_SADDLE_01（bridge/）| 巻き上げ機の小屋（台の脇）/ 受け台（水道橋の上の石の枕）| 2・2 | 動かない | |
| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| 受けの塔 = 倒れた葉を途中で受ける 4 × 4 × 18.6 m の塔 2 本（ハローの橋脚の組と同じ部品）| 2 組 | 動かない | |
| **10** | #27・#28（= E1）| CC_ISLAND_ROOT_01 / 02（rock/）| 中州の岩の台 = 今は無地の円筒（r 26・床から段丘まで 14 m）の下と脇 | 2 | 動かない | |
| **11** | #9〜#12 | CC_CAUSEWAY_PIER_M01 / M02 / N01 / N02（halo/）| 中州の入口の橋の橋脚 16 本 × 2 + 前からの道の橋脚 159 本 | — | 動かない | |
| 12 | #45 | CC_MESA_02 | 背の高い岩塔 = 近い台地で同じ資産が隣どうしに 4 か所残っている（§4b）| | | |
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
- 🔴 **資産の予算の線（Ric 2026-11-15 = REPORT_LC_0 §7 を採用）**: 盤面 1 つの資産の合計で GPU 1.0 ms まで・1 種を足すたびに統制ランで前後を測り +0.14 ms を超えたら名指し・1 個 ≤ 30,000 枚・Nanite・影を落とす灯は増やさない。今 = 資産 1,841 個で 0.28〜0.37 ms（REPORT_LC_1 §2）から腰壁 1,168 個を外して −0.23 ms（REPORT_C2P_1 §3）。
  数の多い物（鎖 192・肋 68・葉の桁 約 330）は 1 個 ≤ 4,000 枚で頼む。動く葉に付く物（肋 + 桁 + 車止め + 襟 = 1 本あたり約 210 個）が倒れる 20 秒の間の費用は**未測定**（資産を置く版で測る）。
- 🔴 **遠景の山は発注しない**（Ric 2026-11-13・docs/78 §5b の例外）: 中心から 1,500 m より遠い山塊（R1 = 1,600〜2,200 m・R2 = 2,800〜3,600 m・R3 = 5,000〜6,500 m）は手続き生成のまま
  （遠いので違和感が無く、形のばらつきが効いている。資産にすると使い回し感が出る）。境の決め方 = §4b。

"""
s = s[:i] + S0A + s[j:]

# ---- 3. #33〜#36 の節を外す（取り下げ = §2a へ）
i, j = cut("### #33 CC_WALL_THIN_01.glb", "### 2-B. 道とハローの下")
blk = s[i:j]
assert blk.count("### #") == 4, blk.count("### #")
s = s[:i] + "（#33・#34 = 腰壁のモジュール / #35・#36 = 付け柱 は v6 で取り下げた = §2a。文は git の履歴 = v5 に残る。）\n\n" + s[j:]

a = "- 優先 A = 段 2 に要る 16 / 優先 B = あれば密度が上がる 17（v2.1: 腰壁のモジュール #33・#34 は置かれた物で足りるので B へ）。番号は v1 から続き（#9〜#12・#25〜#29 は文を改めた出し直し・#30 から新規）。"
assert s.count(a) == 1
s = s.replace(a, a + "\n- 🔴 v6: 各節の「優先 A / B」は前の版の札。**順は §0a が勝つ**。#33〜#36 は取り下げ（§2a）。")

# ---- 4. §2-E を差し替える
i, j = cut("### 2-E. 🔴 増築", "### 2a. 発注しない物")
old_e = s[i:j]
# 前の版の英文プロンプト（E2・E4〜E9・E12）はそのまま使う
prompts = dict(re.findall(r"```text\n(E\d+) [^\n]*\n(.*?)```", old_e, flags=re.S))
for k in ("E2", "E4", "E5", "E6", "E7", "E8", "E9", "E12"):
    assert k in prompts, k


def pr(k, name):
    body = prompts[k]
    if k in ("E5", "E6", "E8"):
        # 動く物 = 裏も下も見える
        lines = body.rstrip("\n").split("\n")
        assert lines[-1].startswith("no "), lines[-1]
        lines.insert(len(lines) - 1, "finished on all sides including the underside;")
        body = "\n".join(lines) + "\n"
    return "```text\n%s %s\n%s```\n" % (k, name, body)


S2E = """### 2-E. 🔴 増築の仮の形を資産にする発注（v6・Ric 2026-11-16 = 増築は実走で合格・C-2P を閉じる）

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
| 中州 2（r 26・南西と北西）| 床 = 無地の円盤・脇 = 無地の円筒（床から段丘まで 14 m）・遮蔽 3（箱）| 岩の台 = **#27・#28（E1）** を 1.3 倍で下と脇に。脇の裾 = 棚の CC_RimRock（広場の裾と同じ作法）。遮蔽 3 × 2 = 棚の CC_WALL_FLUSH_01・03 / CC_COVER_BOX_10B（測って合う物）。入口の橋の橋脚 16 × 2 = **#9〜#12** | 床・制圧の環の線・縁の白い線・縁石（高さ 0.10 m）|
| 宙に浮くレリックの台 2 | 八角の台 r 3・高さ 1.2 m（◎ 当たり）| **E2**（6 × 6 × 2.4 m で頼み、下 1.2 m を床に沈める）| 光の輪（R 4.5・z 6）。レリック = 今ある `RELIC_01`（🔴 当たり無し・影なし = C-2P の閉じで当たりを確かに切った）|
| 落とし口 4（5 × 5 m・採取台の上）| 床板に開いた四角い口。縁に段は無い（機体は縁からそのまま落ちる）| **E14 落とし口の襟** = 床板の下面で口の 4 つの角を巻く石（見えるのは下から = 触れない）| 口の縁の線（床の材）・🔴 口の上に縁石や枠は置かない（当たりが変わる = 走れる面と当たりは Ric の物）|
| 鎖の筒 4（口の下・内法 5.6 × 5.6 m・高さ 20.6 m・下端 = 内部の床 +3 m）| 壁 4 枚（厚み 0.15 m・当たり）= 縞の板 | **E7 鎖の節**を 1 筒に 12 条（1 面 3 条）× 4 節（4.8 m × 4 = 19.2 m）= 48 個 × 4 筒 = **192** | 筒の当たりの面（見えなくする）・筒の輪・着地の印（床の白い輪 r 3）|

#### 2-E.3 発注の表（建てた形から数えた）

| 番号 | ファイル | 役 | 寸法の目安 m（1 個）| 置く数 | 面数の目安 | 触れるか |
|---|---|---|---|---:|---:|---|
| E1 | （発注済み #27・#28）CC_ISLAND_ROOT_01 / 02 | 中州の岩の台（床の下・雲から立つ）| 40 × 40 × 36 を 1.3 倍 | 2 | — | 無し |
| E2 | CC_RELIC_PLINTH_01 | レリックの台（八角の段の台）| 6 × 6 × 2.4（下 1.2 m は床に沈める）| 2 | 4,000〜8,000 | ◎ 側面は 1 枚の面 |
| E4 | CC_TB_TOWER_01 | 軸の塔（2 段に積む）| 5 × 5 × 13 | 8 | 5,000〜10,000 | ◎ 4 面とも 1 枚の面・張り出し無し |
| E5 | CC_TB_LIFTBEAM_01 | 天秤の腕の節（3 節つなぐ）| 10 × 2.5 × 2.5（仮の形の太さは 1.6 m。比 4 の内で頼む = 太さは見えだけ・当たり無し）| 12 | 3,000〜6,000 | 無し |
| E6 | CC_TB_COUNTERWEIGHT_01 | 釣り合い重り（石の塊を枠で吊る）| 4.4 × 4.4 × 6 | 4 | 4,000〜8,000 | 無し |
| E7 | CC_TB_CHAIN_01 | 鎖の節（大きな輪 4 つ・つないで使う）| 1.2 × 1.2 × 4.8 | 192（v5 = 208 は段 0 の数）| ≤ 3,000 | 無し（筒の当たりは手続きの面）|
| E8 | CC_TB_RIB_01 | 葉の下面の肋の節（5 m ごと・桁 2 本 + 横の肋の枠）| 10 × 5 × 2.5（建てた肋は床板の下へ 0.9 m。深さは置くときに合わせる）| 68（34 × 2 本）| ≤ 4,000 | 無し |
| E9 | CC_TB_WINCH_01 | 巻き上げ機の小屋 | 8 × 6 × 6（床から上。下は段丘まで今の橋脚の材）| 2 | 6,000〜12,000 | 無し（走れる面の外）|
| E10 | CC_TB_SADDLE_01 | 受け台（水道橋の上の石の枕）| 10 × 4 × 2.1 | 2 | 3,000〜6,000 | 無し |
| E11 | CC_TB_BUFFER_01 | 車止め（採取台の先の低い石の塊・3 つ並べて 18 m）| 6 × 0.6 × 1.6 → **6 × 1.6 × 1.6 で頼み、CC が測って置く** | 6 | 3,000〜5,000 | ◎ 胴と同じ面 |
| E13 | CC_TB_BAR_01 | 閂の節（4 節を並べて 14 m）| 3.5 × 0.8 × 1.2 | 8 | 2,000〜4,000 | ◎ 台の側の 1 面は 1 枚の面・笠も基部も胴と同じ面 |
| **E14**（v6 で新規）| CC_TB_HATCH_COLLAR_01 | 落とし口の襟（床板の下面で口の角を巻く L 字の石）| 2 × 2 × 1 | 16（4 角 × 4 口）| 2,000〜4,000 | 無し（葉の下面）|
| 保留 E12 | CC_TB_CART_01 | 運搬カート | 4 × 2.2 × 2.2 | 置き場を決めてから | | 無し |

- 🔴 E11 の厚み: 建てた車止めは厚み 0.6 m（比 10 : 1 : 2.7 = 1 体では出ない見込み）。厚み 1.6 m の塊で頼み、当たりの箱を資産に合わせるかどうかは測ってから（当たりが変わる = Ric の判定の物）。
- 🔴 E13 は v5 では 14 × 0.8 × 1.2 の 1 体（比 17.5 : 1 : 1.5）だった = 出ない見込み → 4 節に分けた（比 4.4 : 1 : 1.5）。それでも細い側 = 外れたら棚の遮蔽の壁（CC_WALL_FLUSH_01・03）を並べる。
- 置き場: 可動橋の部品 = `assets/ai_models/core_conquest/bridge/`・中州の部品 = `assets/ai_models/core_conquest/isle/`（新しい群）。#27・#28・#9〜#12・#40〜#43 は前からの群（rock/・halo/）。

英文プロンプト（そのまま貼れる形・共通の言葉は §0 と同じ）:

""" + pr("E2", "CC_RELIC_PLINTH_01") + "\n" + pr("E4", "CC_TB_TOWER_01") + "\n" + pr("E5", "CC_TB_LIFTBEAM_01") + "\n" + pr("E6", "CC_TB_COUNTERWEIGHT_01") + "\n" + pr("E7", "CC_TB_CHAIN_01") + "\n" + pr("E8", "CC_TB_RIB_01") + "\n" + pr("E9", "CC_TB_WINCH_01") + """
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
Low stone buffer block at the end of an ancient mining platform: a heavy squared stone block about four times longer than tall and as thick as tall, built of two courses of large ashlar;
every vertical face is a single flat plane from bottom to top, the cap and the base are flush with the body, no overhang, no ledge, no plinth;
pale grey-violet stone (light lavender-grey, not dark), worn top edge;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E13 CC_TB_BAR_01
One section of a heavy low barrier that closes the end of a stone loading platform when a drawbridge is raised: a squared stone-and-timber bar resting on two short stone posts,
about four times longer than thick and one and a half times taller than thick; the long side facing the platform is a single flat plane from bottom to top, no overhang, no ledge;
both ends are cut flat so that sections can be placed end to end;
pale grey-violet stone posts (light lavender-grey, not dark) and a dark weathered wood beam;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E14 CC_TB_HATCH_COLLAR_01
Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar, each arm as long as the piece is wide, half as tall as wide,
the two inner faces of the L are single flat vertical planes meeting at a sharp right angle; the outer corner is stepped; flat top;
pale grey-violet stone (light lavender-grey, not dark) with darker weathered underside;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

""" + pr("E12", "CC_TB_CART_01（保留 = 置き場を決めてから）") + """
- 動く物（E5・E6・E8・E10・E11・E14）の文には "finished on all sides including the underside" を入れてある（裏も下も見える）。
- 🔴 鉄の言葉について: §0 の 4（金属の帯は出ない）に従い、文には金属を書かない。黒い鉄に見せたい所（鎖・軌条・桁の縁）は UE の材（今の GUNMETAL の類）で付ける。

"""
s = s[:i] + S2E + s[j:]

# ---- 5. §2a に取り下げの行を足す
a = "| 🔴 取り下げ: v1 #8 幅広の橋脚 | #9・#10 を 2 枚並べる | 比 8.8 : 1 : 5 は出ない（§0 の 2）|\n"
assert s.count(a) == 1
s = s.replace(a, a +
              "| 🔴 取り下げ（v6）: #33・#34 CC_WALL_THIN_01 / 02（腰壁のモジュール）| 頼まない。棚の腰壁（CC_WAISTWALL_01・02・CC_PARAPET_02）は可動橋の葉の桁に並べる | 外環の壁をすべて外した（Ric 2026-11-15・docs/78 §5c.4）= 並べる縁 172 区画が無くなった。葉の桁は置かれている物で足りる |\n"
              "| 🔴 取り下げ（v6）: #35・#36 CC_WALL_POST_01 / 02（付け柱）| 頼まない | 腰壁の継ぎ目（約 250）と折れ目（28）が無くなった。残る胸壁 24 区画（CC_PARAPET_01）の継ぎ目は今のまま = 要ると分かったら出し直す |\n"
              "| 🔴 取り下げ（v6）: E3 CC_ISLE_GATEPOST_01（中州の入口の門柱）| 頼まない。入口は縁の白い線と縁石で読ませる | 腰壁の外に立てる物だった = 壁が無いと走れる面の縁に立つ（当たり無しなら機体がすり抜ける・当たりありなら入口が狭くなる）|\n"
              "| 縁石（外環の内縁 1,050 m・外縁 1,290 m・中州・入口の橋・積み替えの台）| 手続き生成のまま（類 KERB・高さ 0.10 m・当たり無し）| 平たく細い物は出ない（§0 の 2・6）・浮きの高さ 0.15 m より低い = 当たりにしない |\n"
              "| 可動橋の床板・軌条・採取台の床・落とし口の縁・鎖の筒の当たりの面と輪・着地の印 | 手続き生成のまま | 平たい・細い（§0 の 2・6）・当たりそのもの |\n")

a = "🔴 **§0a（先頭）が頼む順の単一真実源**（v3）。"
assert s.count(a) == 1
s = s.replace(a, "🔴 **§0a（先頭）が頼む順の単一真実源**（v3 から・v6 で増築の仮の形を先頭へ）。")

io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok d81 v6", len(s))
