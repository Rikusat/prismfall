# -*- coding: utf-8 -*-
"""C-4H 段 6: docs/81 を v12 へ（Ric が置いた 13 体を受け入れた = tools/look/c4h/assets_report6.md §1・§2・§11・§15）。
版の行 / §0e 受け取った 13 体 / §0a の頼む順の行 / 出し直しの文（E2・E13・E14・#41）。"""
import io, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "docs", "81_CC_Order_Sheet.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:100]))
    s = s.replace(old, new)


assert "版: v12" not in s
# ---- 版の行
rep("- **版: v11（2026-11-18・Ric の Z 群の判定の問い 4）**:",
    "- **版: v12（2026-11-18・C-4H 段 6 = Ric が置いた 13 体を受け入れた = §0e）**: **使う 102 個** = 受けの塔 #40・#42・#43（2 組 8 個）・E8 肋 58・E11 車止め 22（◎ 物差しの内）・E16 2・E18 4・E19 8 / E10 は新しい形で段 5 の規則のまま 6 個 / "
    "🔴 **出し直し = E2（6 角で来た = ◎ 物差しの外）・E13（寝た梁 + 地面の板 = ◎ 物差しの外・2 回目）・E14（無垢の箱 = L 字でない・2 回目）・#41（網の無い区間 2 つ = 3 つに分かれて浮く）**。"
    "頼む順 = §0a（E2 → E13 → E14 → #41 が先頭）。🔴 `xgear.CCKitAsset` のビットの空きは無くなった（2^27〜2^30 を使った）= 出し直しの物はビットを畳む版で入れる。\n"
    "- **前の版: v11（2026-11-18・Ric の Z 群の判定の問い 4）**:")
# ---- §0e（§0a の前）
rep("## 0a. 🔴 頼む順（v6・**上から順に生成する**）\n",
    """## 0e. 🔴 受け取った 13 体（v12・2026-11-18・C-4H 段 6）— 測った数と名指し（元 = `tools/look/c4h/assets_report6.md` §1・§2・§11）

| 番号 | 鍵 | 三角形 | 判定 | 理由・置き方 |
|---|---|---:|---|---|
| E2 ◎ | CC_RELIC_PLINTH_01（isle/）| 12,266 | 🔴 出し直し | **6 角の段**で来た（当たりは 8 角）+ 背の高い基部 = 物差しの外（置き方 3 案とも・最良でも p95 +41.7 cm）。中州の台座は手続きの形のまま |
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

## 0a. 🔴 頼む順（v6・**上から順に生成する**）
""")
# ---- §0a の行
rep("| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 宙に浮くレリックの台 = 中州の真ん中の八角の台 2 つ（サブ拠点の芯）| 2 | 動かない | ◎ |",
    "| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 🔴 **出し直し（v12・§0e = 6 角で来た = ◎ の物差しの外）**。宙に浮くレリックの台 = 中州の真ん中の八角の台 2 つ（サブ拠点の芯）| 2 | 動かない | ◎ |")
rep("| **3** | E13 | CC_TB_BAR_01（bridge/）| 🔴 **出し直し（v9・§0c = 柱の間が抜ける = ◎ の物差しの外）**。",
    "| **3** | E13 | CC_TB_BAR_01（bridge/）| 🔴 **出し直し 2 回目（v12・§0e = 寝た梁 + 地面の板 = ◎ の物差しの外 / v9 = 柱の間が抜ける）**。")
rep("| **4** | E8 | CC_TB_RIB_01（bridge/）| 🔴 **出し直し（v9・§0c = 枠が立っている・深い）**。",
    "| 4 | E8 | CC_TB_RIB_01（bridge/）| ✅ **受領（v12・§0e）= 58 個（裏返す・受けの上 5 か所 / 葉は抜く）**。")
rep("| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| 🔴 **出し直し（v9・§0c = E11 は物差しの外・E14 は L 字でない）**。",
    "| **7** | E11・E14 | CC_TB_BUFFER_01・CC_TB_HATCH_COLLAR_01（bridge/）| ✅ **E11 受領（v12・◎ 物差しの内 = 11 個 / 葉 = 22 個）**・🔴 **E14 出し直し 2 回目（v12 = 無垢の箱 = L 字でない → Image to 3D か Multi-view）**。")
rep("| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| 受けの塔",
    "| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| ✅ **受領（v12・§0e）= #40・#42 × 2・#43（上下を回す）で 2 組**・🔴 **#41 は出し直し（3 つに分かれて浮く）**。受けの塔")
rep("| **9a** | E18 | CC_TB_PIVOT_01（bridge/）| 🔴 **v10 新規（監査 J）**。",
    "| 9a | E18 | CC_TB_PIVOT_01（bridge/）| ✅ **受領（v12・4 個・受け口の高まりを腕が最大 0.62 m 貫く = 名指し）**。v10 新規（監査 J）。")
rep("| **9b** | E19 | CC_TB_CABLE_EYE_01（bridge/）| 🔴 **v10 新規（監査 J・M）**。",
    "| 9b | E19 | CC_TB_CABLE_EYE_01（bridge/）| ✅ **受領（v12・8 個 = 葉と腕の動きに載せた）**。v10 新規（監査 J・M）。")
rep("| **9c** | E10 | CC_TB_SADDLE_01（bridge/）| 🔴 **v10 出し直し（監査 W・O）**。",
    "| 9c | E10 | CC_TB_SADDLE_01（bridge/）| ✅ **受領（v12・切り欠きあり = 段 5 の規則で 6 個）**。v10 出し直し（監査 W・O）。")
rep("| 9e | E16 | CC_TB_HEAD_CORBEL_01（bridge/）| 🔴 **v11 = 発注する（Ric 2026-11-18「置く」）**。",
    "| 9e | E16 | CC_TB_HEAD_CORBEL_01（bridge/）| ✅ **受領・置いた（v12・単独のビット 1073741824）**・🔴 **葉が立った姿で床の 18 m 上に浮く = Ric の判断（RUNBOOK AB）**。v11 = 発注する（Ric 2026-11-18「置く」）。")
# ---- 出し直しの文
rep("E2 CC_RELIC_PLINTH_01\nLow octagonal stone plinth for a floating relic: three shallow octagonal steps narrowing upward to a flat top, about two and a half times wider than tall;\n"
    "every vertical face is a single flat plane, no overhang, no ledge beyond the steps; a shallow carved ring groove on the top face;\n",
    "E2 CC_RELIC_PLINTH_01\nLow octagonal stone plinth for a floating relic: exactly eight equal sides — an octagon, not a hexagon;\n"
    "the lowest course is one solid octagonal block whose eight vertical faces are single flat planes from the ground to its top, as tall as one third of its width;\n"
    "two shallow octagonal steps on top, each set back a little, about two and a half times wider than tall in total; no base slab wider than the lowest course;\n"
    "every vertical face is a single flat plane, no overhang, no ledge beyond the steps; a shallow carved ring groove on the top face;\n")
rep("about four times longer than thick and one and a half times taller than thick; no posts, no legs, no gap underneath — the long side facing the platform is one continuous flat plane from the ground to the top, no overhang, no ledge;\n",
    "standing upright: one and a half times taller than thick and four times longer than thick; the model is only this block — no ground slab, no floor tiles, no base plate around it;\n"
    "no posts, no legs, no gap underneath — the long side facing the platform is one continuous flat vertical plane from the ground to the top, no overhang, no ledge;\n")
rep("pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank;\n",
    "pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank flush with the faces (no overhang);\n")
rep("Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar seen from above — two arms meeting at a right angle, leaving one quarter of the square empty —\n",
    "Corner piece of a heavy stone collar under a square hatch in a bridge deck: an L-shaped block of large ashlar seen from above — two arms meeting at a right angle, and one quarter of the square completely empty, open to the ground —\n")
rep("halo/CC_PIER_SHAFT_01.glb | 無し |\n\n```text\nSquare stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;\n",
    "halo/CC_PIER_SHAFT_01.glb | 無し |\n\n"
    "🔴 v12 = 出し直し（来た形 = 高さの 28.8〜32.1%・67.9〜76.7% に網の無い区間 = 3 つに分かれて浮く）。下の文の 2 行目を足した。\n\n"
    "```text\nSquare stone pier shaft segment for a monumental aqueduct pier: a straight square column three times taller than wide, the same width from bottom to top, no base and no capital;\n"
    "one single solid piece: the ashlar courses are carved into one continuous block — no gaps between the courses, no separate floating blocks;\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p74")
