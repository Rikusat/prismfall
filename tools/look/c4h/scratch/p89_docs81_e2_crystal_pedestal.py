# -*- coding: utf-8 -*-
"""C-4H 段 7（Ric 2026-11-18 = docs/78 §5c.5「台座は資産（発注は CC が判断）」）: docs/81 v13 = E2 を「結晶の樹が生える台座」として書き直す。
  文の元 = 設計の役の報告 tools/look/c4h/subtree_report7.md §11（D-4 の推し = 鍵は CC_RELIC_PLINTH_01 のまま）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "docs", "81_CC_Order_Sheet.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


# 版の行
rep("- **版: v12（2026-11-18・C-4H 段 6 = Ric が置いた 13 体を受け入れた = §0e）**",
    "- **版: v13（2026-11-18・C-4H 段 7 = サブ拠点は結晶 = docs/78 §5c.5）**: 🔴 **E2 を「結晶の樹が生える台座」として書き直した**（§2-E の英文・寸法と物差しは前と同じ = 八角 r 3.0・高さ 1.2 m の当たりに縦の 8 面が ±10 cm）。"
    "**鍵は `CC_RELIC_PLINTH_01` のまま**（出し直しで同じ名前へ上書き = 前の E10 と同じ作法・理由 = C++ の `PhAssetKey` が配置ファイルの仮の形の文から鍵を拾う = 鍵を変えると資産が届いても札が消えない）。"
    "上面は 1 枚の平らな八角（段・縁の立ち上がりを付けない = 段は機体の帯の中 = 前の外れの元）+ 真ん中に浅い割れた窪み（結晶が石を割って生える所・彫り込むだけ）。"
    "`RELIC_01` は CORE CONQUEST から外した（docs/70 §8・`xgear.CCRelic 0`）。樹と襟は CC の手続き生成（発注しない・`tools/c2n/kit/crystal_tree.py`）。\n"
    "- **前の版: v12（2026-11-18・C-4H 段 6 = Ric が置いた 13 体を受け入れた = §0e）**")
# 受け入れの表（§0e）の E2 の行
rep("| E2 ◎ | CC_RELIC_PLINTH_01（isle/）| 12,266 | 🔴 出し直し | **6 角の段**で来た（当たりは 8 角）+ 背の高い基部 = 物差しの外（置き方 3 案とも・最良でも p95 +41.7 cm）。中州の台座は手続きの形のまま |",
    "| E2 ◎ | CC_RELIC_PLINTH_01（isle/）| 12,266 | 🔴 出し直し | **6 角の段**で来た（当たりは 8 角）+ 背の高い基部 = 物差しの外（置き方 3 案とも・最良でも p95 +41.7 cm）。中州の台座は手続きの形のまま。🔴 v13 = 役が「結晶の樹が生える台座」へ変わった = 文を書き直した（§2-E）|")
# 頼む順の表
rep("| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 🔴 **出し直し（v12・§0e = 6 角で来た = ◎ の物差しの外）**。宙に浮くレリックの台 = 中州の真ん中の八角の台 2 つ（サブ拠点の芯）| 2 | 動かない | ◎ |",
    "| **2** | E2 | CC_RELIC_PLINTH_01（isle/）| 🔴 **出し直し（v12・§0e = 6 角で来た = ◎ の物差しの外 / v13 = 結晶の樹が生える台座へ書き直した）**。中州の真ん中の八角の台 2 つ（サブ拠点の芯 = 台座の上に結晶の樹が生える）| 2 | 動かない | ◎ |")
# 中州の部品の表
rep("| 宙に浮くレリックの台 2 | 八角の台 r 3・高さ 1.2 m（◎ 当たり）| **E2**（6 × 6 × 2.4 m で頼み、下 1.2 m を床に沈める）| 光の輪（R 4.5・z 6）。レリック = 今ある `RELIC_01`（🔴 当たり無し・影なし = C-2P の閉じで当たりを確かに切った）|",
    "| 結晶の樹が生える台座 2（v13・前 = 宙に浮くレリックの台）| 八角の台 r 3・高さ 1.2 m（◎ 当たり）| **E2**（6 × 6 × 2.4 m で頼み、下 1.2 m を床に沈める）| 🔴 C-4H 段 7: 台座の上の結晶の樹（段 T1 13 / T2 19 / T3 28 m・当たり無し）と襟（状態の色）= CC の手続き生成（`crystal_tree.py`）。前の光の環（R 4.5・z 6）は樹を出さないときだけ。`RELIC_01` は外した（docs/70 §8）|")
# 発注の表（2-E.3）
rep("| E2 | CC_RELIC_PLINTH_01 | レリックの台（八角の段の台）| 6 × 6 × 2.4（下 1.2 m は床に沈める）| 2 | 4,000〜8,000 | ◎ 側面は 1 枚の面 |",
    "| E2 | CC_RELIC_PLINTH_01 | 結晶の樹が生える台座（八角の 1 段の台・上面は平ら + 浅い割れた窪み）（v13）| 6 × 6 × 2.4（下 1.2 m は床に沈める）| 2 | 4,000〜8,000 | ◎ 縦の 8 面は 1 枚の面（当たりの八角から ±10 cm）・上面の平ら ±5 cm |")
# 英文
old_en = """E2 CC_RELIC_PLINTH_01
Low octagonal stone plinth for a floating relic: exactly eight equal sides — an octagon, not a hexagon;
the lowest course is one solid octagonal block whose eight vertical faces are single flat planes from the ground to its top, as tall as one third of its width;
two shallow octagonal steps on top, each set back a little, about two and a half times wider than tall in total; no base slab wider than the lowest course;
every vertical face is a single flat plane, no overhang, no ledge beyond the steps; a shallow carved ring groove on the top face;
pale grey-violet stone (light lavender-grey, not dark);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows"""
new_en = """E2 CC_RELIC_PLINTH_01
Low octagonal stone pedestal from which a large crystal tree grows: exactly eight equal sides — an octagon, not a hexagon;
one solid octagonal block about two and a half times wider than tall, whose eight vertical faces are single flat planes from the ground up to the top edge;
the top is one flat octagonal face covering the whole block — no steps, no raised rim, no walls on top — with a wide shallow cracked socket in its middle, carved inward only, where crystals break out of the stone;
no base slab wider than the block, no overhang, no ledge, no feet, no stairs;
pale grey-violet stone (light lavender-grey, not dark), with thin pale crystal veins cut flush into the top face (the veins do not stick out);
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no metal, no glowing parts, no crystals rising above the top face; single object, game asset, PBR, no baked shadows"""
rep(old_en, new_en)
rep("- 置き場: 可動橋の部品 = `assets/ai_models/core_conquest/bridge/`・中州の部品 = `assets/ai_models/core_conquest/isle/`（新しい群）。",
    "- 🔴 **E2（v13）の受け入れ（CC）**: 8 角か（6 角なら棚 = 前の外れ）・縦の面の物差し ±10 cm（`cc_face_fit` の作法・床 +0.15〜1.2 m）・上面の平ら ±5 cm・面の中の窪みは上面の r ≤ 2.2 m の内（樹の根元の束の根が載る所）。"
    "上に結晶を生やした形で来たら外れ（樹は CC の手続き生成 = 重なる）。文で外れたら（2 回目）= 八角の下絵からの Image to 3D か Multi-view（E14 と同じ作法）。届くまでは今の八角の仮の形（当たり）のまま。"
    "置き場は前と同じ `isle/`（前の 6 角の glb を同じ名前で上書き = 台帳 `data/binary_ledger.json` の更新が要る）。\n"
    "- 置き場: 可動橋の部品 = `assets/ai_models/core_conquest/bridge/`・中州の部品 = `assets/ai_models/core_conquest/isle/`（新しい群）。")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p89")
