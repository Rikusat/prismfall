# -*- coding: utf-8 -*-
"""docs/81 v9（C-4H 段 4・Ric 2026-11-17 が置いた 10 体）: 版の行・§0c 受け取った 10 体・§0a の印・機体の行・出し直す 4 種（E8・E11・E13・E14）の文の形の行。
数 = tools/look/c4h/assets_report3.md（資産の役の実測）+ 本物の受け入れのログ（三角形）。全部の置換が 1 回ずつ当たることを先に確かめる。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
P = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\81_CC_Order_Sheet.md"

S0C = """## 0c. 🔴 受け取った 10 体（v9・2026-11-17・C-4H 段 4）— 測った数と名指し（元 = `tools/look/c4h/assets_report3.md`）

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

"""

EDITS = [
    ("- **版: v8（2026-11-17・C-4H 段 3 = Ric の X 群の判定）**:",
     "- **版: v9（2026-11-17・C-4H 段 4 = Ric が置いた 10 体を受け入れた = §0c）**: OPERATOR_01（機体）と可動橋の部品 9 体（E4・E5・E6・E8・E9・E10・E11・E13・E14）。"
     "**使う = E4 塔（3 段 × 4 本 = 12 個）・E5 腕 12・E6 重り 4・E9 小屋 2・E10 受け台 6（横に 3 個 × 2）/ 出し直し = E8・E11・E13・E14**（形が発注と違う・◎ の E11・E13 は物差しの外）。出し直しの文 = §2-E の各節（形の行を強めた）。\n"
     "- 版: v8（2026-11-17・C-4H 段 3 = Ric の X 群の判定）:"),
    ("## 0a. 🔴 頼む順（v6・**上から順に生成する**）", S0C + "## 0a. 🔴 頼む順（v6・**上から順に生成する**）"),
    ("| **1** | E4 | CC_TB_TOWER_01（bridge/）| 軸の塔 = 可動橋のたもとの 5 × 5 × 26 m の箱 4 本（2 段に積む）。いちばん大きい仮の形・台の上で機体が脇を通る | 8 | 動かない | ◎ |",
     "| 1 | E4 | CC_TB_TOWER_01（bridge/）| ✅ **受領（v9・§0c）= 3 段 × 4 本 = 12 個で組んだ**（来た形は 2 段では物差しの外）。軸の塔 = 可動橋のたもとの 5 × 5 × 26 m の箱 4 本 | 12 | 動かない | ◎ |"),
    ("| **3** | E13 | CC_TB_BAR_01（bridge/）| 閂 = 橋が立っている間、台と葉の付け根の間を塞ぐ低い柵（4 節を並べる）| 8 | 出入りする | ◎ |",
     "| **3** | E13 | CC_TB_BAR_01（bridge/）| 🔴 **出し直し（v9・§0c = 柱の間が抜ける = ◎ の物差しの外）**。閂 = 橋が立っている間、台と葉の付け根の間を塞ぐ低い柵（4 節を並べる）| 8 | 出入りする | ◎ |"),
    ("| **4** | E8 | CC_TB_RIB_01（bridge/）| 葉の下面の肋 = 立った葉（高さ 178 m）の裏に 5 m ごとに見える | 68 | 組 L（葉）| |",
     "| **4** | E8 | CC_TB_RIB_01（bridge/）| 🔴 **出し直し（v9・§0c = 枠が立っている・深い）**。葉の下面の肋 = 立った葉（高さ 178 m）の裏に 5 m ごとに見える | 68 | 組 L（葉）| |"),
    ("| **5** | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| 天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |",
     "| 5 | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| ✅ **受領（v9・§0c）= 倒れた姿の向きで固定**（腕と重りを動かすのは先の版）。天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |"),
    ("| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| 採取台の先の車止め / 落とし口の下の襟（葉の下面の角の石・v8 も残す = 自由落下の口の縁）| 6・16 | 組 L（葉）| ◎・— |",
     "| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| 🔴 **出し直し（v9・§0c = E11 は物差しの外・E14 は L 字でない）**。採取台の先の車止め / 落とし口の下の襟（葉の下面の角の石・v8 も残す = 自由落下の口の縁）| 6・16 | 組 L（葉）| ◎・— |"),
    ("| **8** | E9・E10 | CC_TB_WINCH_01・CC_TB_SADDLE_01（bridge/）| 巻き上げ機の小屋（台の脇）/ 受け台（水道橋の上の石の枕）| 2・2 | 動かない | |",
     "| 8 | E9・E10 | CC_TB_WINCH_01・CC_TB_SADDLE_01（bridge/）| ✅ **受領（v9・§0c）= 受け台は横に 3 個 × 2 か所 = 6 個**。巻き上げ機の小屋（台の脇）/ 受け台（水道橋の上の石の枕）| 2・6 | 動かない | |"),
    ("| — | ASSAULT_01 / DEFENDER_01（SUPPORT / OPERATOR = 未着）|",
     "| — | ASSAULT_01 / DEFENDER_01 / OPERATOR_01（v9 で受領 = §0c・SUPPORT = 未着）|"),
    ("E8 CC_TB_RIB_01\nUnderside rib module of a stone bridge deck: two deep parallel girders joined by three cross ribs, forming an open frame twice as wide as long and one quarter as deep as wide; flat top so that a deck can sit on it;\n",
     "E8 CC_TB_RIB_01\nUnderside rib module of a stone bridge deck, lying flat: an open rectangular frame in the horizontal plane — two parallel girders along the length joined by three cross ribs — twice as wide as long and only one eighth as deep as wide; the frame lies down horizontally, it is not standing up; flat top so that a deck can sit on it;\n"),
    ("Low stone buffer block at the end of an ancient mining platform: a heavy squared stone block about four times longer than tall and as thick as tall, built of two courses of large ashlar;\n"
     "every vertical face is a single flat plane from bottom to top, the cap and the base are flush with the body, no overhang, no ledge, no plinth;\n",
     "Low stone buffer block at the end of an ancient mining platform: a heavy squared stone block four times longer than tall and as thick as tall, built of two courses of large ashlar;\n"
     "one solid block with no base slab, no plinth and no wider bottom course — the bottom is exactly as wide as the body; every vertical face is a single flat plane from bottom to top, the cap is flush with the body, no overhang, no ledge;\n"),
    ("One section of a heavy low barrier that closes the end of a stone loading platform when a drawbridge is raised: a squared stone-and-timber bar resting on two short stone posts,\n"
     "about four times longer than thick and one and a half times taller than thick; the long side facing the platform is a single flat plane from bottom to top, no overhang, no ledge;\n",
     "One section of a low solid stone barrier that closes the end of a stone loading platform when a drawbridge is raised: a single squared block lying directly on the ground,\n"
     "about four times longer than thick and one and a half times taller than thick; no posts, no legs, no gap underneath — the long side facing the platform is one continuous flat plane from the ground to the top, no overhang, no ledge;\n"),
    ("pale grey-violet stone posts (light lavender-grey, not dark) and a dark weathered wood beam;\n",
     "pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank;\n"),
    ("Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar, each arm as long as the piece is wide, half as tall as wide,\n"
     "the two inner faces of the L are single flat vertical planes meeting at a sharp right angle; the outer corner is stepped; flat top;\n",
     "Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar seen from above — two arms meeting at a right angle, leaving one quarter of the square empty —\n"
     "each arm as long as the piece is wide, half as tall as wide; no base slab under the L; the two inner faces of the L are single flat vertical planes meeting at a sharp right angle; the outer corner is stepped; flat top;\n"),
]

raw = open(P, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
bad = []
for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        bad.append("%d hits for %r" % (n, old[:70]))
        continue
    s = s.replace(old, new)
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
open(P, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("wrote docs/81 v9", "(CRLF)" if crlf else "(LF)")
