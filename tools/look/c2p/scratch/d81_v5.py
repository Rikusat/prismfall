# -*- coding: utf-8 -*-
# docs/81 v5（C-2P 段 1）: §2-E を判定後の形へ（MW・葉 178.2m・E13 = 閂 を足す・仮の形の名指しの口）
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\docs\81_CC_Order_Sheet.md"
s = io.open(p, encoding="utf-8", newline="").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new)


sub("- **版: v4（2026-11-15・docs/80 §13.14 = 置かれた 6 体〔台地 3・遮蔽の壁 3〕を受け入れて組み込んだ + 増築 docs/83 の発注の案 §2-E）**。前 = v3",
    "- **版: v5（2026-11-15・docs/78 §5c.4 = 増築を仮の形で建てた C-2P 段 1 → §2-E を判定後の形へ: 別案 MW・葉 178.2 m・閂 E13 を足した・仮の形 28 個は確認部屋で名指しできる）**。"
    "前 = v4（2026-11-15・docs/80 §13.14 = 置かれた 6 体〔台地 3・遮蔽の壁 3〕を受け入れて組み込んだ + 増築 docs/83 の発注の案 §2-E）/ v3")
sub("### 2-E. 🔴 増築（サブ拠点の中州 2・サードストレートブリッジ 2 = docs/83）の発注の案 — **Ric の判定の前に生成しない**\n",
    "### 2-E. 🔴 増築（サブ拠点の中州 2・サードストレートブリッジ 2 = docs/83）の発注 — **判定済み（Ric 2026-11-15 = 別案 MW・D5 = CC の設計のまま・D6 = 落とし口と鎖の筒）= 生成してよい**\n\n"
    "- 🔴 **今の盤面は仮の形で建ててある（C-2P 段 1・REPORT_C2P_1）**: 下の E2・E4〜E11・E13 と受けの塔（#40〜#43 の組）= 斜めの縞の材の箱（類 `PH_STONE`・`PH_SOLID`・`BR_*`）で 28 個。\n"
    "  確認部屋で「仮: 何（発注の番号）距離」の札が出る（`xgear.CCPlaceholder 1` = 既定・140 m 以内・`0` で消す）。一覧 = `data/cc_halo_b.txt` の `ph` 行（位置つき）。\n"
    "  資産が置かれたら、その類の箱を資産へ替える（当たりのある物 = 軸の塔・台座・車止め・閂 は物差し ±10 cm を測る）。レリックは今ある `RELIC_01` を置いてある（仮の形ではない）。\n"
    "- 🔴 建てた形で変わった数（段 0 の案 → 建てた形）: 置き方 = **MW（中州 西 2・可動橋 東 2）**・葉 169.6 → **178.2 m**（先の端 r 28.5 → 20 = 落とし口の真下を内部の床に）・"
    "立った頂 z 178.1 m・落とし口 2 × 2 本 = 4（5 × 5 m・落差 25.2 m）。門柱 E3 とカート E12 は**置いていない**（走れる面の上に当たりの無い物を置かない）= 発注は後回しでよい。\n")
sub("- 設計 = `docs/83_CC_Extension_Design.md`（段 0・建てていない）。下の個数は既定案（置き方 R・1 枚の葉 169.6 m・降り方 = 落とし口 + 鎖の筒）の物 = D1・D5・D6 の判定で変わる。\n",
    "- 設計 = `docs/83_CC_Extension_Design.md`（段 0）→ 建てた形 = `tools/c2n/designer/design_c2p.py`・`tools/c2n/ext0/design_c2p.md`。下の個数は段 0 の既定案の数のまま = 🔴 建てた形での数え直しはまだ（資産を置く版で、置く所から数える）。\n")
sub("| E12 | CC_TB_CART_01 | 運搬カート（結晶の塊を積んだ石と木の箱車）| 4 × 2.2 × 2.2 | 8 | 無し（飾り・走れる面の外）|\n",
    "| E12 | CC_TB_CART_01 | 運搬カート（結晶の塊を積んだ石と木の箱車）| 4 × 2.2 × 2.2 | 8 | 無し（飾り・走れる面の外）|\n"
    "| **E13**（v5 で新規）| CC_TB_BAR_01 | 閂（橋が立っている間、積み替えの台と葉の付け根の間を塞ぐ石と木の柵。橋が倒れると外れる）| 14 × 0.8 × 1.2 | 2 | 触れる = 台の側の 1 面は 1 枚の面・笠も基部も胴と同じ面 |\n")

sub("（E3・E10・E11 は「2 × 2 × 6 の門柱」「10 × 4 × 2.5 の石の枕」「6 × 2 × 1.6 の低い石の塊」= docs/81 #30〜#36・#40〜#43 の文の型をそのまま使える。）\n",
    "```text\n"
    "E13 CC_TB_BAR_01\n"
    "Heavy low barrier beam that closes the end of a stone loading platform when a drawbridge is raised: one long squared stone-and-timber bar resting on two short stone posts,\n"
    "about twelve times longer than thick and one and a half times taller than thick; the side facing the platform is a single flat plane from bottom to top, no overhang, no ledge;\n"
    "pale grey-violet stone posts (light lavender-grey, not dark) and a dark weathered wood beam with carved stone end caps;\n"
    "crisp sharp chiseled edges and flat planar faces, not rounded, not melted, not clay-like;\n"
    "no glowing parts; single object, game asset, PBR, no baked shadows\n"
    "```\n\n"
    "（E3・E10・E11 は「2 × 2 × 6 の門柱」「10 × 4 × 2.5 の石の枕」「6 × 2 × 1.6 の低い石の塊」= docs/81 #30〜#36・#40〜#43 の文の型をそのまま使える。"
    "🔴 E13 は比 17.5 : 1 : 1.5 = 1 体では出ない見込み（§0 の 2）→ 長さを 3 節に分けて頼むか、遮蔽の壁（#30〜#32）を 3 枚並べる方が確か。）\n")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok docs/81 v5")
