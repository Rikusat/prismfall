# -*- coding: utf-8 -*-
"""C-2N-B §0 (6): 発注表の最終版（盤面 C2NB）= order_fix2.py の作法を写した:
   ① 材の表（単一の表 = design_c2nb.MATS = design_default.MATS + ARENA・ZONE・MARK・MARK2。UE の値つき）
   ② 発注表（英語のプロンプトの材の言葉は表から組む = 表を直せばプロンプトも変わる）・数は建てた盤面（design_c2nb.make()）から数える
   ③ 面数の合計（C-2N 直し 2 = order_fix2 と比べる）④ 頼む順 ⑤ 各行が直し 2 から何が変わったか
   py -3 -B -X utf8 order_c2nb.py → ..\\order_c2nb.md"""
import contextlib
import io
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import design_c2nb as C  # noqa: E402
import design_default as D  # noqa: E402
import order_fix2 as O  # noqa: E402


def counts(B):
    c2 = B.c2nb
    sol = [s["name"] for s in B.solids]
    c = {"core": 1}
    c["pier_halo"] = sum(max(1, int((78.0 * math.radians(a1 - a0)) // 14)) for a0, a1 in D.HALO_ARCS)
    c["pier"] = c["pier_halo"]
    c["outer_arch"] = c2["n_outer_arch"]
    c["pylon"] = 2 * len(D.SPOKES)
    c["base"], c["sat"], c["relay"] = 2, 4, 4
    c["sub"] = sum(1 for n in sol if n.startswith("sub_mark"))
    c["cover10"] = sum(1 for n in sol if n.startswith(("plaza_cov", "lane_cov")))
    c["cover6"] = sum(1 for n in sol if n.startswith(("flank_cov", "sub_cov")))
    c["cover6_sub"] = sum(1 for n in sol if n.startswith("sub_cov"))
    par = c2["parapet"]
    c["par_len"] = par["len_total"]
    c["par_n"] = par["n"]
    c["fin"] = 4 * int(par["len_total"] // 2.5)
    k = {}
    for cr in B.crys:
        key = cr["kind"] + ("_rock" if cr["rock"] and cr["kind"] == "satellite" else "")
        k[key] = k.get(key, 0) + cr["copies"]
    c["kinds"] = k
    c["shade"] = k.get("shade", 0) + k.get("satellite_rock", 0)
    c["clusterL"] = k.get("outer_cavity", 0) + k.get("satellite", 0) + k.get("cavity_low", 0)
    c["clusterM"] = k.get("halo_top", 0) + k.get("outer_arcade", 0)
    c["crown"] = k.get("pylon_crown", 0)
    c["rim"] = len(B.rim_out)
    c["gate"] = 2
    return c


def order_rows(c, B):
    c2 = B.c2nb
    cm = c2["core"]
    W_core = 2 * c2["r_in"]                              # 台（2 段）の直径 = 資産の幅（結晶の山は台の内）
    H_core = cm["height"]                                 # 闘技場の床 → 山の頂
    R = []
    R.append((1, "CC_CORE_CRYSTAL_01",
              "🔴 R15 で形と寸法を変えた: コアの結晶の山（v3 の山 = 中心の 1 本が最も高く、外の輪ほど低い・底の幅 ≈ 高さ）。闘技場の床（−5.9m）から頂まで %.0fm・結晶の山の幅 %.0fm（比 %.2f）・"
              "台 2 段（下 r %.1f = 制圧エリアの内の縁 = 機体と弾を止める当たり・上 r %.1f）。冠の空洞は無い（RELIC_01 の置き場が無い = R5 は Ric の裁定）" % (
                  H_core, 2 * cm["half"], cm["ratio"], c2["r_in"], 0.72 * c2["r_in"]),
              (round(W_core, 1), round(W_core, 1), round(H_core, 1)), 25000, c["core"], "core/",
              "Monumental crystal mountain: a broad pyramid-shaped cluster of many tall faceted crystal spires rising from a low round two-step stone dais, "
              "one central spire is the tallest and the surrounding spires step down in height ring by ring toward a wide base, "
              "so the silhouette is a steep mountain about as wide at the base as it is tall (not an opening crown), the spires lean outward only slightly, "
              "sharp prismatic facets",
              [("crystal spires", "CORE"), ("dais", "CRADLE")],
              "no cyan or blue glow, proportions %.2f:%.2f:1 (width:depth:height), no hollow chamber, no rings, no light beams, no particles, no floating parts, single object, centered" % (
                  W_core / H_core, W_core / H_core), "構造", "形・寸法・比を変えた（直し 2 = 28 × 28 × 55・上へ開く冠 → 山）"))
    R.append((2, "CC_AQUEDUCT_PIER_01",
              "水道橋の橋脚 1 本（単体）= ハローの 8 弧の下 %d 本。🔴 外の廃墟の弧（直し 2 の 72 本）は無くなった = 外環は走れる土手道（下は手続き生成のアーチ %d 区画 = ほかの道と同じ）。"
              "床板・溝・縁の光・弧の間のアーチは手続き生成" % (c["pier_halo"], c["outer_arch"]),
              (3, 3, 24), 2500, c["pier"], "halo/",
              "Single tall square stone pier for an elevated aqueduct, slightly tapered shaft with a few horizontal course lines, a flared capital at the top with short arch springers on both sides "
              "(the deck and the arches between piers are built separately), flat top, stands alone and does not need to join other pieces",
              [("pier", "PIER")], "proportions 1:1:8 (width:depth:height), single object", "構造", "数 88 → %d（外環が走れる面になった）" % c["pier"]))
    R.append((3, "CC_GATE_PYLON_01", "口の柱（8 口 × 2）= 道の高さより上の見える部分 14m + 頭の結晶の冠（下の 14m の台は手続き生成の石柱）。N2 では柱は坂の脇の空洞に立つ（坂の上の見える高さ 14〜20m）",
              (4, 4, 18), 9000, c["pylon"], "halo/",
              "Tall slender obelisk pylon, square tapered shaft, crowned at the top by a cluster of sharp crystals leaning outward",
              [("obelisk", "TRIM"), ("crown crystals", "CRYSTAL")], "no orbs, no rings, no light beams, proportions 1:1:4.5, single object", "構造", "変わらない"))
    R.append((4, "CC_BASE_SPIRE_01", "拠点の尖塔（中立の白で光る = UE でチーム色に染める）", (10, 10, 16), 15000, c["base"], "base/",
              "Tall crystal spire monument on a three-tier round pedestal, one dominant faceted crystal with smaller crystals around its foot",
              [("crystals", "GLOW_A"), ("pedestal", "CRADLE")], "proportions 1:1:1.6, no light beams, no particles, single object", "構造", "変わらない"))
    R.append((5, "CC_SUB_MARK_01",
              "サブ拠点の標（中立 → 制圧でチーム色）。🔴 N1R で門の道（x 120〜200・幅 12）が (±128, 0) の標を通る → 門の道の両脇の 2 本（(±128, ±10.5)・道の縁から 3m）= サブ拠点ごとに 2 本",
              (4, 4, 16), 8000, c["sub"], "sub/",
              "Angular crystal beacon tower, three crystal blades held by a forked frame on a square stepped base",
              [("crystal blades", "SUB"), ("frame and base", "TRIM")], "proportions 1:1:4, no orbs, no light beams, single object", "構造", "数 2 → %d" % c["sub"]))
    R.append((6, "CC_SAT_SPIRE_01", "衛星（資源点）の結晶塔", (3, 3, 12), 6000, c["sat"], "sat/",
              "Medium crystal spire cluster on a small hexagonal plinth, one tall crystal with two short ones",
              [("crystals", "RES"), ("plinth", "CRADLE")], "proportions 1:1:4, no orbs, no light beams, single object", "構造", "変わらない"))
    R.append((7, "CC_RELAY_PYLON_01", "中継の標", (2, 2, 8), 3000, c["relay"], "relay/",
              "Short angular waypoint post with a slanted crystal blade on top, square stepped base",
              [("crystal blade", "RELAY"), ("post", "TRIM")], "proportions 1:1:4, single object", "構造", "変わらない"))
    R.append((8, "CC_COVER_LOW_10", "低い遮蔽 10m（闘技場 8 = 制圧エリアの縁 + 10m の r %.1f・中央 4 = うち 2 は坂の上 = 底を坂に合わせる）" % c2["r_cov"],
              (10, 2, 1.8), 3000, c["cover10"], "cover/",
              "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges",
              [("block", "COVER"), ("line along the top edge", "GLOW_W")], "proportions 10:2:1.8 (length:width:height), single object", "構造",
              "数 14 → %d（サブ拠点の 2 を 6m へ）・闘技場の 8 は r 34 → %.1f" % (c["cover10"], c2["r_cov"])))
    R.append((9, "CC_COVER_LOW_06", "低い遮蔽 6m（側面の道 4 + 🔴 サブ拠点 2 = 東西の口の付け根の x ±%.0f・脇の通り幅 5.0m）" % abs(C.SUB_COV[0]),
              (6, 2, 1.8), 2500, c["cover6"], "cover/",
              "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges",
              [("block", "COVER"), ("line along the top edge", "GLOW_W")], "proportions 6:2:1.8 (length:width:height), single object", "構造", "数 4 → %d（CC の連絡 ②）" % c["cover6"]))
    R.append((10, "CC_PARAPET_FIN_01",
              "胸壁の上のひれの飾り（単体）。胸壁そのもの（高さ 1.3m の壁 + 笠石 + 白い線）は手続き生成。🔴 胸壁は側面の道が空洞の上を通る区間だけ（CC の連絡 ① = 中環・中央レーン・拠点の円に掛かっていた）"
              "= 1 本 約 %.0fm（直し 2 は約 91m）× 4。ひれは 2.5m おき・頂 = 1.8m（判定の高さ）の内" % c["par_len"],
              (1.2, 0.5, 0.5), 600, c["fin"], "cover/",
              "Small decorative crystal fin ornament that sits on top of a low wall cap: one blade-like crystal shard leaning slightly on a small flat stone foot, flat bottom, "
              "stands alone (the wall itself is built separately)",
              [("crystal fin", "CRYSTAL"), ("foot", "WALL")], "proportions 2.4:1:1 (length:width:height), single object", "構造", "数 144 → %d（胸壁を空洞の上だけに）" % c["fin"]))
    R.append((11, "CC_SHADE_CRYSTAL_01", "陰の結晶列 %d（段丘 −14m から地上 9m・ひれ形）+ 衛星の岩の上の群生 %d（等倍 0.85）。🔴 衛星の岩の上の 2 つ（写しで 8）は内側（r 90〜92）→ 外側（r 136〜140）へ = 射線の届く半径が r_out + 66 = %.1fm に広がった（規則 ①）" % (
              c["kinds"].get("shade", 0), c["kinds"].get("satellite_rock", 0), c2["reach"]),
              (8, 4, 23), 10000, c["shade"], "dress/",
              "Tall fin-shaped wall of jagged crystal blades growing from the top of a rough rock pillar, footprint much longer than wide",
              [("crystal blades", "CRYSTAL"), ("rock pillar", "CLIFF")], "proportions 2:1:5.75 (length:width:height), single object", "景", "数は同じ・置き場所 8 つを動かした"))
    R.append((12, "CC_CRYSTAL_CLUSTER_L_01", "大きな結晶の群生（単体・等倍 0.65〜1.05）= 外の空洞 %d・衛星の外側 %d・空洞の下（闘技場の床 −5.9m より下）%d" % (
              c["kinds"].get("outer_cavity", 0), c["kinds"].get("satellite", 0), c["kinds"].get("cavity_low", 0)),
              (10, 10, 20), 3000, c["clusterL"], "dress/",
              "Large cluster of tall sharp crystals bursting from the ground, one dominant central crystal with smaller ones leaning outward, irregular and asymmetric",
              [("crystals", "CRYSTAL")], "proportions 1:1:2, flat bottom, single object", "景", "変わらない"))
    R.append((13, "CC_CRYSTAL_CLUSTER_M_01", "中の結晶の群生（単体・等倍 0.6〜1.1）= 水道橋の上 %d。🔴 外の廃墟の弧の上の 36 は無くなった（外環 = 走れる面）" % c["kinds"].get("halo_top", 0),
              (6, 6, 9), 2000, c["clusterM"], "dress/",
              "Medium cluster of five to seven sharp crystals leaning outward from a common base, irregular",
              [("crystals", "CRYSTAL")], "proportions 1:1:1.5, flat bottom, single object", "景", "数 52 → %d" % c["clusterM"]))
    R.append((14, "CC_RIM_CRYSTAL_01", "縁の結晶の群生", (12, 10, 20), 6000, c["rim"], "rim/",
              "Large cluster of giant crystals bursting out of a cracked rocky outcrop, tall sharp asymmetric spires leaning outward",
              [("crystals", "CRYSTAL"), ("rock", "ROCK")], "proportions 1.2:1:2, single object", "景", "変わらない"))
    R.append((15, "CC_RIM_GATE_01",
              "🔴 候補 → 発注（R2 = 外環を走れる面に）: 外環の東西の結晶の門 = 門の広場（r 18・(±215, 0)）の外の縁の先（x ±237・崖の上）に、道を塞がずに立つ。"
              "サブ拠点から外を見た先・外環の西 / 東の目印。足元の岩は手続き生成（縁の岩と同じ）",
              (30, 8, 24), 15000, c["gate"], "rim/",
              "Colossal ceremonial gateway, two massive crystal-clad towers joined by a pointed arch at the top",
              [("crystals", "CRYSTAL"), ("frame", "TRIM")], "proportions 3.75:1:3 (width:depth:height), no light beams inside the arch, no particles, single object", "構造", "候補 → 発注 2"))
    return R


CAND = [O.CAND[1]]                                       # 遠景の巨大構造（R12）だけ候補のまま
ORDER_SEQ = [1, 3, 15, 2, 11, 12, 13, 4, 5, 8, 9, 10, 14, 6, 7]

USES = {
    "ROAD": "道・中環・外環・口の坂 8 本・側面の道・門の道の床（手続き）", "PLAZA": "辻の広場・サブ拠点・衛星・門の広場（手続き）", "FLOOR": "（使っていない）",
    "GRASS": "空洞の段丘・台地の縁の帯（手続き）", "COVER": "", "WALL": "胸壁の壁と笠石（手続き = 弧に沿った押し出し・空洞の上の区間だけ）",
    "TRIM": "口の柱の下の石柱（手続き）", "BRIDGE": "ハローの水道橋の床板・溝（手続き = 弧に沿った押し出し）",
    "PIER": "土手道の下のアーチ（外環の下 84 区画・門の道の下を含む）（手続き）", "CLIFF": "台地の崖・結晶の岩の台・闘技場の側面（手続き）", "CRADLE": "", "CORE": "",
    "CRYSTAL": "", "RELIC": "既存の RELIC_01（🔴 C2NB では置かない = 山に冠の空洞が無い・R5 は Ric の裁定）", "BASE_A": "拠点の床（手続き）", "BASE_B": "拠点の床（手続き）",
    "GLOW_A": "陣地の線（手続き）", "GLOW_B": "陣地の線（手続き）", "GLOW_W": "床の光の線・空の光の輪 A（頂の上・白）・水道橋の縁の光・外環の縁の線（手続き）",
    "GLOW_V": "（既定の絵では使っていない）", "SUB": "", "RELAY": "", "RES": "",
    "ROCK": "縁の岩・雲から立つ岩の柱・門の足元の岩（手続き）", "RIDGE1": "R1（切れ目のある峰）・雲海の台地（手続き）", "RIDGE2": "R2（切れ目のある峰）", "RIDGE3": "R3（地平の山脈）",
    "CLOUD": "雲海（手続き）", "WATER": "滝（VFX）",
    "ARENA": "🔴 闘技場の床（クレーターの床 r 18.5〜50・z −5.9・手続き）= 材の値は PLAZA と同じ（型抜きと UE の当たりの区別のために別の類）",
    "ZONE": "🔴 制圧エリアの床の光の線 2 本（r_in + 0.6・r_out・手続き）= 制圧の状態で色が変わる", "MARK": "🔴 高い所の制圧の印 = 光の輪 B（頂 + 16m・R 38・管 1.2m・手続き）の 8 区画の偶数",
    "MARK2": "🔴 光の輪 B の 8 区画の奇数（争奪のとき MARK と交互に青 / 赤）"}


def prompt(row):
    _, _, _, _, _, _, _, shape, parts, extra = row[:10]
    mats = "; ".join("%s: %s" % (lab, C.MATS[cls]["words"]) for lab, cls in parts)
    return "%s; %s; %s, game asset, PBR, no baked shadows" % (shape, mats, extra)


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        B = C.make(routes=False)
    c = counts(B)
    rows = order_rows(c, B)
    l18, e_sun, e_sky = O.L18(C.LOOK)
    out = []
    W = out.append
    W("# C2NB の材の表と発注表（最終版・機械で書いた = `designer\\order_c2nb.py`。設計 = `designer\\design_c2nb.py`）")
    W("")
    W("- 盤面 C2NB = N2 のクレーター（コア広場 −6m・8 本の口は坂）+ N1R の走れる外環 + R15 のコア（v3 の山 %.0fm）。依頼主の承認 2026-11-07。" % B.c2nb["core_h"])
    W("- 🔴 依頼主が並行して資産を作る: 各行の右端の列 = **C-2N 直し 2（`order_fix2.md`）から何が変わったか**。「変わらない」の行は直し 2 のプロンプトのまま作ってよい（材の言葉も同じ表から）。")
    W("")
    W("## 1. 材の表（🔴 単一の表 = `design_c2nb.MATS` = `design_default.MATS` + ARENA・ZONE・MARK・MARK2）")
    W("")
    W("- base = 線形 RGB の反射率（Blender の Base Color = UE の Base Color と同じ線形）・sRGB = 表示の 8bit。発光の強さ ek = 道具の単位 → UE へは日向の水平面（反射率 18%%）の輝度 L18 の倍率で写す: 道具の L18 = %.4f（太陽 %.3f + 空 %.3f）・UE を物理単位（太陽 100,000 lx）で組むなら L18 ≈ %d nit。" % (l18, e_sun, e_sky, O.L18_UE_NIT))
    W("- 発光の出方: **体ごと** = 体全体が内側から光る / **筋** = 細い発光の筋そのもの / **床** = 床全体が弱く光る。UE の共通: Specular 0.4・🔴 点光なし。構造物 = 淡い灰菫の石（暗い金属は細い縁取りだけ = 面の 10% 以下）。")
    W("- 🔴 状態で色が変わる類（ZONE・MARK・MARK2）: 表の値 = **中立**（コアの菫）。制圧で **青 = GLOW_A の色・赤 = GLOW_B の色**（UE = 1 つの材の色の引数を制圧の状態で切り替える）。争奪 = 光の輪の 8 区画を青 / 赤で交互（MARK = 青・MARK2 = 赤）。強さ（ek）: 中立 %.1f / 青 %.1f / 赤 %.1f（道具の値・c2nb_numbers.md ④）。" % (
        C.STATE_EK["neutral"], C.STATE_EK["blue"], C.STATE_EK["red"]))
    W("")
    W("| 類 | 使う発注品 / 手続き生成 | base 線形 RGB | base sRGB | roughness | metal | 発光（色 線形・ek・L18 の倍率・UE の目安 nit・出方） | プロンプトの材の言葉 |")
    W("|---|---|---|---|---:|---:|---|---|")
    use_by = {}
    for r in rows + CAND:
        for _, cls in r[8]:
            use_by.setdefault(cls, []).append("#%d %s" % (r[0], r[1].replace("CC_", "")))
    for k in C.MATS:
        m = C.MATS[k]
        b = m.get("base", [0, 0, 0])
        uses = " / ".join(x for x in (", ".join(use_by.get(k, [])), USES.get(k, "")) if x) or "—"
        if m.get("emis"):
            e = m["emis"]
            ratio = O.lum(e) * m["ek"] / l18
            em = "(%.3f, %.3f, %.3f)・ek %.2f・×%.1f・%s nit・%s" % (e[0], e[1], e[2], m["ek"], ratio, format(int(round(ratio * O.L18_UE_NIT, -2)), ","),
                                                         {"body": "体ごと", "strip": "筋", "floor": "床"}.get(m.get("glow"), "—"))
        else:
            em = "—"
        W("| %s | %s | (%.3f, %.3f, %.3f) | %s | %s | %s | %s | %s |" % (
            k, uses, b[0], b[1], b[2], "(%d, %d, %d)" % O.srgb8(b), ("%.2f" % m["rough"]) if "rough" in m else "—",
            ("%.1f" % m["metal"]) if "metal" in m else "—", em, m.get("words", "")))
    for st in ("blue", "red"):
        e, ek = C.STATE_COL[st], C.STATE_EK[st]
        ratio = O.lum(e) * ek / l18
        W("| （ZONE・MARK の%s）| 制圧の状態 = %s | — | — | — | — | (%.3f, %.3f, %.3f)・ek %.2f（床の線 %.2f）・×%.1f・%s nit・筋 | （同じ材の色の引数） |" % (
            {"blue": "青", "red": "赤"}[st], {"blue": "青が制圧", "red": "赤が制圧"}[st], e[0], e[1], e[2], ek, C.ZONE_EK[st], ratio,
            format(int(round(ratio * O.L18_UE_NIT, -2)), ",")))
    W("")
    W("## 2. 発注表（🔴 `order_fix2.md` §11.2 を置き換える）")
    W("")
    W("共通の決まり（docs/80 §7.5）: Prism 3.1 / Text to 3D（できれば Image to 3D の多視点）・Texture / Mesh Ultra・**PBR・Remove shadows（影を焼かない）**・Smart Low-Poly ON（構造物 8,000〜20,000・遠景 3,000〜6,000）・GLB。")
    W("- 🔴 **発光させる部分の色をプロンプトで指定し、光そのもの（輪・筋・粒子・光の柱）は焼かない**。プロンプトの材の言葉 = 上の材の表の「プロンプトの材の言葉」をそのまま入れた（表を直せばプロンプトも変わる）。")
    W("- 🔴 **つながなくてよい単体の部品だけ**を頼む（弧に並べて閉じる・継ぎ目なくつなぐ部品は手続き生成）。チーム色（青・赤）は資産に焼かず、UE で中立の白い発光を染める。")
    W("- Text to 3D は最長辺 ≈ 1 に正規化 → **寸法は UE で掛ける**。取り込み（conform）は回転と等倍だけ = **発注する縦横比がそのまま判定の形**（R-3）。原点は箱の中心 → 接地は受け入れで底へ。")
    W("- 置き場: `assets/ai_models/core_conquest/<種別>/<名前>.glb`（git 追跡外・台帳に sha256）。")
    W("- 🔴 手続き生成（発注しない）: 床・道・広場・**闘技場の床（ARENA）**・**口の坂 8 本（勾配 7.70°〜7.88°・中央 44m / 斜め 44m / 東西 43m + 平らなつなぎ 2m・両端の継ぎ目 ≤ 1.9cm）**・柵・土手道の下のアーチ（**外環の下 %d 区画**を含む）・空洞の段丘・"
      "水道橋の床板と溝（弧の押し出し）・胸壁（弧の押し出し・空洞の上だけ）・滝（VFX）・縁の岩・雲から立つ岩の柱・山並み 3 輪・雲海に浮かぶ台地 %d・雲海・"
      "**空の光の輪 2（A = 白・B = 制圧の印）**・**制圧エリアの床の光の線**・床の光の輪と線。" % (c["outer_arch"], 4 * len(D.MESAS)))
    W("")
    W("| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 | 直し 2 から |")
    W("|---|---|---|---|---:|---:|---:|---|---|")
    tot = {"構造": 0, "景": 0}
    for r in rows:
        no, nm, use, dims, tris, n, place = r[:7]
        tot[r[10]] += tris * n
        W("| %d | %s | %s | %s | ≤ %s | %d | %s | %s | %s |" % (no, nm, use, " × ".join(("%g" % v) for v in dims), format(tris, ","), n, format(tris * n, ","), place, r[11]))
    for r in CAND:
        no, nm, use, dims, tris, n, place = r[:7]
        W("| %d | %s | %s | 比 %s | ≤ %s | （%d） | — | %s | 変わらない（候補） |" % (no, nm, use, " : ".join("%g" % v for v in dims), format(tris, ","), n, place))
    W("| — | RELIC_01（既存・特例） | 🔴 C2NB では置かない（山の形には冠の空洞が無い）= R5 は Ric の裁定。置くなら頂か台の前 | 3.0 × 3.4 × 8.0【事実】 | 23,544【事実】 | （0） | — | relic/（動かさない） | 1 → 0（R5 と一緒） |")
    W("| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ | 変わらない |")
    W("")
    # 直し 2 の面数（order_fix2 の数え方 = 数 × 面数の上限）
    with contextlib.redirect_stdout(io.StringIO()):
        B2 = D.make("N1")
    c2_ = O.counts(B2)
    rows2 = O.order_rows(c2_)
    t2 = {"構造": 0, "景": 0}
    for r in rows2:
        t2[r[10]] += r[4] * r[5]
    total = tot["構造"] + tot["景"] + O.MACHINES
    total2 = t2["構造"] + t2["景"] + O.MACHINES + O.RELIC
    W("**三角形の合計の目安（数 × 面数の上限）: 約 %.1f 万**（構造 %.1f 万・景 %.1f 万・機体 10 機 13 万・RELIC 0）← 直し 2 は 約 %.1f 万（構造 %.1f 万・景 %.1f 万・RELIC 2.4 万）= %+.0f%%。"
      "減った分 = 水道橋の橋脚（外の廃墟の弧の 72 本）・中の結晶の群生（外の廃墟の弧の上の 36）・胸壁のひれ（胸壁を空洞の上だけに）・RELIC。増えた分 = 外環の門 2・サブ拠点の標 2。構造と遠景は Nanite（docs/80 §7.5）。" % (
          total / 1e4, tot["構造"] / 1e4, tot["景"] / 1e4, total2 / 1e4, t2["構造"] / 1e4, t2["景"] / 1e4, 100.0 * (total / total2 - 1)))
    W("")
    W("## 3. 英語のプロンプト（そのまま貼れる形・材の言葉は材の表から）")
    W("")
    for r in rows + CAND:
        W("%d. **%s** — \"%s\"" % (r[0], r[1], prompt(r)))
    W("")
    W("## 4. 頼む順")
    W("")
    W("**%s**（走行の框に大きく写る順。🔴 1 = 形が変わった主役・15 = 新しく頼む門を先に）。16 は Ric の裁定（R12）の後。" % " → ".join(str(x) for x in ORDER_SEQ))
    W("")
    W("- 「変わらない」の行（3・4・6・7・12・14）は直し 2 で頼んだ物をそのまま使える。数だけ変わった行（2・5・8・9・10・13）は**作り直さず数を合わせる**（形とプロンプトは直し 2 と同じ）。11 は置き場所だけ変わった。")
    W("- 🔴 作り直しが要るのは **1（コア = 山の形・比 %.2f:%.2f:1）だけ**。15（外環の門）は新しく頼む。" % (2 * B.c2nb["r_in"] / B.c2nb["core"]["height"], 2 * B.c2nb["r_in"] / B.c2nb["core"]["height"]))
    io.open(os.path.join(H, "..", "order_c2nb.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[ORDER-C2NB] 発注 %d 種 + 候補 %d ・面数 構造 %d・景 %d・合計 %d（直し 2 = %d・%+.1f%%）・数 %s" % (
        len(rows), len(CAND), tot["構造"], tot["景"], total, total2, 100.0 * (total / total2 - 1), {k: v for k, v in c.items() if k != "kinds"}))
    return c, rows, total, total2


if __name__ == "__main__":
    main()
