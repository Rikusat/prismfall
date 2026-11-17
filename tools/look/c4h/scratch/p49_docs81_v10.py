# -*- coding: utf-8 -*-
"""C-4H 段 4: docs/81 v10 = 可動橋の見えの監査（敵対レビュー・Ric 2026-11-17 の追記）から、資産でしか直らない物を頼む順へ足す。
§0d（監査の数と処置の表）は目隠しの採点（r3）の後に p50 で書く。"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\81_CC_Order_Sheet.md"
s = io.open(P, encoding="utf-8").read()


def sub(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)


# 1) 版の行
sub("""# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

""", """# docs/81 — CORE CONQUEST 盤面 B「ハロー・ベイスン」発注表（棚の目録 + 新しい発注）

- **版: v10（2026-11-18・C-4H 段 4 = 可動橋の見えの監査〔批評役 4 体 × 回 + 敵対役 1 体〕から、資産でしか直らない物を頼む順へ足した = §0d）**: 新規 **E16 葉の先の受け（持ち送り）・E17 葉の根元の軸・E18 塔の頂の軸受け・E19 索の留め金具** + **E10 受け台の出し直し**（上面の座が無い）。腕と重りは v10 で**葉と一緒に動く**（`xgear.CCBridgeLook` = 見えだけ・当たり無し）。E16・E17 は**置き場が走れる面と結晶に近い = 置くかどうかは Ric**。
""")

# 2) 頼む順の行（E5・E6 の状態 / 9 の後へ新しい行）
sub("""| 5 | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| ✅ **受領（v9・§0c）= 倒れた姿の向きで固定**（腕と重りを動かすのは先の版）。天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |""",
    """| 5 | E5・E6 | CC_TB_LIFTBEAM_01・CC_TB_COUNTERWEIGHT_01（bridge/）| ✅ **受領（v9・§0c）**・🔴 **v10 = 葉と一緒に動く**（腕 = 倒れた姿 −12° → 立った姿 +24°・重りは吊りの点と一緒に鉛直のまま上下・腕の内の端から葉の横の面へ吊りの索 = `xgear.CCBridgeLook`）。天秤の腕（3 節）と釣り合い重り = 塔の頂 | 12・4 | 組 B・組 W | |""")
sub("""| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| 受けの塔 = 倒れた葉を途中で受ける 4 × 4 × 18.6 m の塔 2 本（ハローの橋脚の組と同じ部品）| 2 組 | 動かない | |""",
    """| **9** | #40〜#43 | CC_PIER_BASE_01・SHAFT_01・SHAFT_02・CAPITAL_01（halo/）| 受けの塔 = 倒れた葉を途中で受ける 4 × 4 × 18.6 m の塔 2 本（ハローの橋脚の組と同じ部品）。🔴 v10 の監査 = 4 体とも「葉の中ほどの縞の角柱」を仮組みの筆頭に挙げた | 2 組 | 動かない | |
| **9a** | E18 | CC_TB_PIVOT_01（bridge/）| 🔴 **v10 新規（監査 J）**。塔の頂の軸受け = 天秤の腕が塔の頂に「載っているだけ」に見える（支点の軸が無い）→ 腕を受ける U の受け口 + 横の軸の頭 | 4 | 動かない（腕はその中で回る）| |
| **9b** | E19 | CC_TB_CABLE_EYE_01（bridge/）| 🔴 **v10 新規（監査 J・M）**。索の留め金具 = 吊りの索が葉の縁と腕の端に「触れて終わる」（留めが無い）→ 葉の横の面と腕の内の端に付ける目環の付いた石の耳 | 8（葉 4・腕 4）| 組 L・組 B（C++ で付けて動かす = §11 の 5 と同じ作り）| |
| **9c** | E10 | CC_TB_SADDLE_01（bridge/）| 🔴 **v10 出し直し（監査 W・O）**。来た形の上面が平ら = 葉が載る座（切り欠き）が無い。文の「切り欠き」を形の行の先頭へ | 6 | 動かない | |
| 9d | E17 | CC_TB_HINGE_01（bridge/）| 🔴 **v10 新規・置くかどうかは Ric（監査 J）**。葉の根元の軸 = 回る中心が読めない。置き場 = 葉の根元の両脇（葉の縁と軸の塔のあいだ 2 m・**台の走れる面の上**）= 触れる物になる → 置くなら物差し（±10 cm）と当たりの取り合いが要る | 4 | 組 L | ◎（置くなら）|
| 9e | E16 | CC_TB_HEAD_CORBEL_01（bridge/）| 🔴 **v10 新規・置くかどうかは Ric（監査 W・K）**。葉の先の受け = 倒れた葉の先（採取台）が下から見て宙に浮く。置き場 = 結晶の群れの外の縁（光の輪 B の外 3 m・床板の下）= コアの見えと結晶の当たりに近い | 2 | 動かない | |""")

# 3) 発注の表（2-E.3）の行
sub("""| **E14**（v6 で新規・v8 も残す = 自由落下の口の縁）| CC_TB_HATCH_COLLAR_01 | 落とし口の襟（床板の下面で口の角を巻く L 字の石）| 2 × 2 × 1 | 16（4 角 × 4 口）| 2,000〜4,000 | 無し（葉の下面）|""",
    """| **E14**（v6 で新規・v8 も残す = 自由落下の口の縁）| CC_TB_HATCH_COLLAR_01 | 落とし口の襟（床板の下面で口の角を巻く L 字の石）| 2 × 2 × 1 | 16（4 角 × 4 口）| 2,000〜4,000 | 無し（葉の下面）|
| **E16**（v10 新規・置くかは Ric）| CC_TB_HEAD_CORBEL_01 | 葉の先の受け（段の付いた石の持ち送り・上面が平らな棚）| 18 × 3 × 4 | 2 | 4,000〜8,000 | 無し（床板の下）|
| **E17**（v10 新規・置くかは Ric）| CC_TB_HINGE_01 | 葉の根元の軸（太い横の胴 + 両端の平らな蓋 + 下の受け台）| 3 × 2 × 2 | 4 | 3,000〜6,000 | ◎（台の上に置くなら）|
| **E18**（v10 新規）| CC_TB_PIVOT_01 | 塔の頂の軸受け（U の受け口の石 + 両脇の軸の頭）| 5 × 5 × 2 | 4 | 3,000〜6,000 | 無し（塔の頂 z 26）|
| **E19**（v10 新規）| CC_TB_CABLE_EYE_01 | 索の留め金具（目環の穴の付いた石の耳）| 1 × 0.6 × 1 | 8 | ≤ 2,000 | 無し（葉の横の面・腕の端）|""")

# 4) 英文（E13 の文の後ろへ）
sub("""both ends are cut flat so that sections can be placed end to end;
pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```""", """both ends are cut flat so that sections can be placed end to end;
pale grey-violet stone block (light lavender-grey, not dark) capped with a dark weathered wood plank;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;
no glowing parts; single object, game asset, PBR, no baked shadows
```

🔴 **v10（2026-11-18・可動橋の見えの監査から）**: 下の 5 本。E10 は出し直し（来た形に座の切り欠きが無い）。E16・E17 は置くかどうかを Ric が決めてから頼む。

```text
E10 CC_TB_SADDLE_01（v10 出し直し）
Massive stone saddle block that receives a lowered drawbridge on top of an aqueduct: the top has a deep flat-bottomed notch cut across its whole width, one third of the block height deep, with a raised stone lip at each end;
a long low squared stone pillow, about two and a half times longer than wide and half as tall as wide; large ashlar blocks, exactly two courses tall; worn rub marks on the floor of the notch;
pale grey-violet stone (light lavender-grey, not dark), chipped corners;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E16 CC_TB_HEAD_CORBEL_01（v10 新規・置くかは Ric）
Heavy stone corbel shelf that receives the tip of a lowered drawbridge: a long stepped stone bracket of three receding courses, six times longer than deep, with a flat top ledge;
the top ledge is one flat plane; the back face is flat so that it can stand against a wall;
pale grey-violet stone (light lavender-grey, not dark), worn top edge;
crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like; finished on all sides including the underside;
no metal, no glowing parts; single object, game asset, PBR, no baked shadows
```

```text
E17 CC_TB_HINGE_01（v10 新規・置くかは Ric）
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
```""")
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
