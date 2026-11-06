# -*- coding: utf-8 -*-
"""C-2N 直し 2: 単一の材の表（design_default.MATS）から ① §11 の材の表（UE の値つき）② 発注表（英語のプロンプトの材の言葉は表から）
   ③ 数（設計から数える）と面数の合計 ④ 作れるかの材料（build_values_fix2.txt）を機械で書く（手で写さない）。
   py -3 -X utf8 order_fix2.py → order_fix2.md・build_values_fix2.txt"""
import io
import math
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import design_default as D  # noqa: E402


def srgb8(c):
    def f(x):
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return tuple(int(round(255 * f(x))) for x in c)


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def sky_rgb(look, d):
    """bl_render.py の空（世界のノード）と同じ式: 地平の 2 色（太陽側 / 反対側）→ 天頂 + 太陽のまわりの光（係数は 0〜1 に丸める = Mix の既定）"""
    az, el = math.radians(look["sun_az"]), math.radians(look["sun_el"])
    sd = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    h = d[0] * math.cos(az) + d[1] * math.sin(az)
    fh = max(0.0, min(1.0, (h + 1) / 2))
    A, Bc = look["sky_horizon_anti"], look["sky_horizon_sun"]
    hc = [A[i] + (Bc[i] - A[i]) * fh for i in range(3)]
    fz = max(0.0, min(1.0, d[2] / look.get("sky_grad_top", 0.45)))
    Z = look["sky_zenith"]
    zc = [hc[i] + (Z[i] - hc[i]) * fz for i in range(3)]
    g = max(0.0, min(1.0, sum(d[i] * sd[i] for i in range(3))))
    fac = min(1.0, (g ** look.get("sun_glow_pow", 8.0)) * look.get("sun_glow_k", 1.2))
    sg = look["sun_glow"]
    return [(zc[i] + fac * sg[i]) * look.get("sky_strength", 1.0) for i in range(3)]


def L18(look, n=180):
    """日向の水平面（反射率 18%）の輝度（道具の単位）= 0.18 × (太陽の水平面照度 + 空の水平面照度) / π。空は上の半球を数値で積分"""
    E_sky = 0.0
    for i in range(n):
        th = (i + 0.5) / n * (math.pi / 2)            # 天頂からの角
        for j in range(2 * n):
            ph = (j + 0.5) / (2 * n) * 2 * math.pi
            d = (math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))
            E_sky += lum(sky_rgb(look, d)) * math.cos(th) * math.sin(th) * (math.pi / 2 / n) * (2 * math.pi / (2 * n))
    E_sun = look["sun_strength"] * lum(look["sun_color"]) * math.sin(math.radians(look["sun_el"]))
    return 0.18 * (E_sun + E_sky) / math.pi, E_sun, E_sky


L18_UE_NIT = 5040.0      # design_n1.md §3b.7: UE を物理単位（太陽 100,000 lx・水平面 0.88）で組むときの L18


# ---------------------------------------------------------------- 発注（直し 2）: (番号, 名前, 用途, 寸法 (幅, 奥, 高), 面数, 数の求め方, 置き場, 形の言葉, [(部位, 類)], 終わりの言葉)
def counts(B):
    sol = [s["name"] for s in B.solids]
    c = {}
    c["core"] = 1
    halo = sum(max(1, int((78.0 * math.radians(a1 - a0)) // 14)) for a0, a1 in D.HALO_ARCS)
    c["pier_halo"], c["pier_outer"] = halo, B.outer_info["piers"]
    c["pier"] = halo + B.outer_info["piers"]
    c["pylon"] = 2 * len(D.SPOKES)
    c["base"], c["sub"], c["sat"], c["relay"] = 2, 2, 4, 4
    c["cover10"] = sum(1 for n in sol if n.startswith(("plaza_cov", "lane_cov", "sub_cov")))
    c["cover6"] = sum(1 for n in sol if n.startswith("flank_cov"))
    par_len = (D.FR + 7.75) * math.radians((D.FA1 - D.FA0) * 0.84)
    c["par_len"] = par_len
    c["fin"] = 4 * int(par_len // 2.5)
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
    return c


def order_rows(c):
    R = []
    R.append((1, "CC_CORE_CRYSTAL_01", "コアの結晶の山（台 r 7・冠 r 約 14・芯 55m）= 寸法と形は直し 1 のまま（n6 は Ric の裁定）", (28, 28, 55), 25000, c["core"], "core/",
              "Monumental cluster of tall faceted crystal spires rising from a round stone dais, one central spire much taller than the rest, "
              "secondary spires leaning outward like an opening crown, a hollow chamber at one third of the height between the spires, sharp prismatic facets",
              [("crystal spires", "CORE"), ("dais", "CRADLE")],
              "no cyan or blue glow, proportions 1:1:2, no rings, no light beams, no particles, no floating parts, single object, centered", "構造"))
    R.append((2, "CC_AQUEDUCT_PIER_01", "🔴 (9) 水道橋の橋脚 1 本（単体）= ハローの 8 弧の下 %d 本 + 外の廃墟の弧 %d 本（等倍 0.8〜1.0 で高さを合わせる）。床板・溝・縁の光・弧の間のアーチは手続き生成（弧に沿った押し出し）" % (c["pier_halo"], c["pier_outer"]),
              (3, 3, 24), 2500, c["pier"], "halo/",
              "Single tall square stone pier for an elevated aqueduct, slightly tapered shaft with a few horizontal course lines, a flared capital at the top with short arch springers on both sides "
              "(the deck and the arches between piers are built separately), flat top, stands alone and does not need to join other pieces",
              [("pier", "PIER")], "proportions 1:1:8 (width:depth:height), single object", "構造"))
    R.append((3, "CC_GATE_PYLON_01", "口の柱（8 口 × 2）= 道の高さより上の見える部分 14m + 頭の結晶の冠（下の 14m の台は手続き生成の石柱）", (4, 4, 18), 9000, c["pylon"], "halo/",
              "Tall slender obelisk pylon, square tapered shaft, crowned at the top by a cluster of sharp crystals leaning outward",
              [("obelisk", "TRIM"), ("crown crystals", "CRYSTAL")], "no orbs, no rings, no light beams, proportions 1:1:4.5, single object", "構造"))
    R.append((4, "CC_BASE_SPIRE_01", "拠点の尖塔（中立の白で光る = UE でチーム色に染める）", (10, 10, 16), 15000, c["base"], "base/",
              "Tall crystal spire monument on a three-tier round pedestal, one dominant faceted crystal with smaller crystals around its foot",
              [("crystals", "GLOW_A"), ("pedestal", "CRADLE")], "proportions 1:1:1.6, no light beams, no particles, single object", "構造"))
    R.append((5, "CC_SUB_MARK_01", "サブ拠点の標（中立 → 制圧でチーム色）", (4, 4, 16), 8000, c["sub"], "sub/",
              "Angular crystal beacon tower, three crystal blades held by a forked frame on a square stepped base",
              [("crystal blades", "SUB"), ("frame and base", "TRIM")], "proportions 1:1:4, no orbs, no light beams, single object", "構造"))
    R.append((6, "CC_SAT_SPIRE_01", "衛星（資源点）の結晶塔", (3, 3, 12), 6000, c["sat"], "sat/",
              "Medium crystal spire cluster on a small hexagonal plinth, one tall crystal with two short ones",
              [("crystals", "RES"), ("plinth", "CRADLE")], "proportions 1:1:4, no orbs, no light beams, single object", "構造"))
    R.append((7, "CC_RELAY_PYLON_01", "中継の標", (2, 2, 8), 3000, c["relay"], "relay/",
              "Short angular waypoint post with a slanted crystal blade on top, square stepped base",
              [("crystal blade", "RELAY"), ("post", "TRIM")], "proportions 1:1:4, single object", "構造"))
    R.append((8, "CC_COVER_LOW_10", "低い遮蔽 10m（広場 8・中央 4・サブ拠点 2）", (10, 2, 1.8), 3000, c["cover10"], "cover/",
              "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges",
              [("block", "COVER"), ("line along the top edge", "GLOW_W")], "proportions 10:2:1.8 (length:width:height), single object", "構造"))
    R.append((9, "CC_COVER_LOW_06", "低い遮蔽 6m（側面の道）", (6, 2, 1.8), 2500, c["cover6"], "cover/",
              "Long low barricade, solid block with flat vertical faces and a flat top, no holes or gaps, chamfered edges",
              [("block", "COVER"), ("line along the top edge", "GLOW_W")], "proportions 6:2:1.8 (length:width:height), single object", "構造"))
    R.append((10, "CC_PARAPET_FIN_01", "🔴 (9) 胸壁の上のひれの飾り（単体）。胸壁そのもの（高さ 1.3m の壁 + 笠石 + 白い線・1 本 約 %.0fm）は手続き生成（弧に沿った押し出し）。ひれは 2.5m おき・頂 = 1.8m（判定の高さ）の内" % c["par_len"],
              (1.2, 0.5, 0.5), 600, c["fin"], "cover/",
              "Small decorative crystal fin ornament that sits on top of a low wall cap: one blade-like crystal shard leaning slightly on a small flat stone foot, flat bottom, "
              "stands alone (the wall itself is built separately)",
              [("crystal fin", "CRYSTAL"), ("foot", "WALL")], "proportions 2.4:1:1 (length:width:height), single object", "構造"))
    R.append((11, "CC_SHADE_CRYSTAL_01", "陰の結晶列 %d（段丘 −14m から地上 9m・ひれ形）+ 衛星の内側の岩の上の群生 %d（等倍 0.85）" % (c["kinds"].get("shade", 0), c["kinds"].get("satellite_rock", 0)),
              (8, 4, 23), 10000, c["shade"], "dress/",
              "Tall fin-shaped wall of jagged crystal blades growing from the top of a rough rock pillar, footprint much longer than wide",
              [("crystal blades", "CRYSTAL"), ("rock pillar", "CLIFF")], "proportions 2:1:5.75 (length:width:height), single object", "景"))
    R.append((12, "CC_CRYSTAL_CLUSTER_L_01", "🔴 (3) 大きな結晶の群生（単体・等倍 0.65〜1.05）= 外の空洞 %d・衛星の外側 %d・空洞の下（走れる面より下）%d" % (
              c["kinds"].get("outer_cavity", 0), c["kinds"].get("satellite", 0), c["kinds"].get("cavity_low", 0)),
              (10, 10, 20), 3000, c["clusterL"], "dress/",
              "Large cluster of tall sharp crystals bursting from the ground, one dominant central crystal with smaller ones leaning outward, irregular and asymmetric",
              [("crystals", "CRYSTAL")], "proportions 1:1:2, flat bottom, single object", "景"))
    R.append((13, "CC_CRYSTAL_CLUSTER_M_01", "🔴 (3)(5) 中の結晶の群生（単体・等倍 0.6〜1.1）= 水道橋の上 %d・外の廃墟の弧の上 %d" % (
              c["kinds"].get("halo_top", 0), c["kinds"].get("outer_arcade", 0)),
              (6, 6, 9), 2000, c["clusterM"], "dress/",
              "Medium cluster of five to seven sharp crystals leaning outward from a common base, irregular",
              [("crystals", "CRYSTAL")], "proportions 1:1:1.5, flat bottom, single object", "景"))
    R.append((14, "CC_RIM_CRYSTAL_01", "縁の結晶の群生（置いた数 = 直し 1 の 12 → 直し 2 の %d・直し 1 の表は 16 と書いていた）" % c["rim"], (12, 10, 20), 6000, c["rim"], "rim/",
              "Large cluster of giant crystals bursting out of a cracked rocky outcrop, tall sharp asymmetric spires leaning outward",
              [("crystals", "CRYSTAL"), ("rock", "ROCK")], "proportions 1.2:1:2, single object", "景"))
    return R


CAND = [
    (15, "CC_RIM_GATE_01", "🔴 候補（絵に描いていない = Ric の裁定 R2 と一緒）: 外環の東西の結晶の門。N1R（外環を走れる）を採るなら門の広場に置く", (30, 8, 24), 15000, 2, "rim/",
     "Colossal ceremonial gateway, two massive crystal-clad towers joined by a pointed arch at the top",
     [("crystals", "CRYSTAL"), ("frame", "TRIM")], "proportions 3.75:1:3 (width:depth:height), no light beams inside the arch, no particles, single object", "候補"),
    (16, "CC_GIANT_MACHINE_01", "🔴 候補（Ric の裁定 R12）: 遠景の巨大構造（UE で 1,500 × 400 × 900m）。入れるなら方位 120° / 240° の対", (1.7, 0.45, 1), 6000, 2, "far/",
     "Colossal ancient alien megastructure ruin, an upright broken ring-shaped machine standing on massive legs, open circular core with radial arms, bold silhouette readable from very far away",
     [("structure", "RIDGE2"), ("faint lines", "GLOW_V")], "proportions 1.7:0.45:1 (width:depth:height), low detail for a distant background, no light beams, no particles, single object", "候補"),
]

ORDER_SEQ = [1, 3, 2, 11, 12, 13, 4, 5, 8, 9, 10, 14, 6, 7]

# 直し 1 の発注表（order_fix1.md）の面数 = 前後の比べ（数 × 面数の上限）
FIX1 = {"構造": [("CORE", 1, 25000), ("AQUEDUCT_SEG", 28, 8000), ("GATE_PYLON", 16, 8000), ("BASE_SPIRE", 2, 15000), ("SUB_MARK", 2, 8000),
                 ("SAT_SPIRE", 4, 6000), ("RELAY", 4, 3000), ("COVER10", 14, 3000), ("COVER06", 4, 2500), ("PARAPET_SEG", 44, 2500)],
        "景": [("SHADE", 8, 10000), ("RIM_GATE", 2, 15000), ("RIM_CRYSTAL", 16, 10000)]}
MACHINES, RELIC = 10 * 13000, 23544

USES = {   # 発注しない（手続き生成）使い方 = 表の「使う所」の列
    "ROAD": "道・中環・口・側面の道の床（手続き）", "PLAZA": "コア広場・辻の広場（手続き）", "FLOOR": "（使っていない）", "GRASS": "空洞の段丘・台地の縁の帯（手続き）",
    "COVER": "", "WALL": "胸壁の壁と笠石（手続き = 弧に沿った押し出し）", "TRIM": "口の柱の下の石柱（手続き）", "BRIDGE": "ハローの水道橋の床板・溝（手続き = 弧に沿った押し出し）",
    "PIER": "土手道の下のアーチ・外の廃墟の弧の梁（手続き）", "CLIFF": "台地の崖・結晶の岩の台（手続き）", "CRADLE": "", "CORE": "", "CRYSTAL": "",
    "RELIC": "既存の RELIC_01（動かさない）", "BASE_A": "拠点の床（手続き）", "BASE_B": "拠点の床（手続き）", "GLOW_A": "陣地の線（手続き）", "GLOW_B": "陣地の線（手続き）",
    "GLOW_W": "床の光の線・空の光の輪 2・水道橋の縁の光（手続き）", "GLOW_V": "（既定の絵では使っていない）", "SUB": "", "RELAY": "", "RES": "",
    "ROCK": "縁の岩・雲から立つ岩の柱（手続き）", "RIDGE1": "R1（切れ目のある峰）・雲海の台地（手続き）", "RIDGE2": "R2（切れ目のある峰）", "RIDGE3": "R3（地平の山脈）",
    "CLOUD": "雲海（手続き）", "WATER": "滝（VFX）"}


def prompt(row):
    _, _, _, _, _, _, _, shape, parts, extra, _ = row
    mats = "; ".join("%s: %s" % (lab, D.MATS[cls]["words"]) for lab, cls in parts)
    return "%s; %s; %s, game asset, PBR, no baked shadows" % (shape, mats, extra)


def main():
    B = D.make("N1")
    c = counts(B)
    rows = order_rows(c)
    l18, e_sun, e_sky = L18(D.LOOK)
    out = []
    W = out.append
    # ---------------- ① 材の表
    W("### 11.1 材の表（🔴 単一の表 = `design_default.py` の `MATS`。描く値・発注のプロンプトの材の言葉・UE の値はここから導く）")
    W("")
    W("- 機械で書いた（`designer\\order_fix2.py`）。base = 線形 RGB の反射率（Blender の Base Color = UE の Base Color と同じ線形の値。テクスチャで作るなら面の平均をこの値に）・sRGB = 表示の 8bit。")
    W("- 発光の強さ ek = 道具の単位。🔴 UE へは「日向の水平面（反射率 18%%）の輝度 L18 の倍率」で写す: 道具の L18 = %.4f（太陽の水平面照度 %.3f + 空 %.3f〔空の式を上の半球で積分〕・輝度の重み）。"
      "UE を物理単位（太陽 100,000 lx）で組むなら L18 ≈ %d nit（§3b.7）= 下の「UE の目安 nit」。UE で同じ規則（彩度 ≥ 25・白飛び ≤ 20%%・まわりとの差 ≥ +10）で測って合わせ直す（§9.4-6）。" % (l18, e_sun, e_sky, L18_UE_NIT))
    W("- 発光の出方: **体ごと** = 体全体が内側から光る（描いた絵 = 道具は類の面全体を光らせる = 建てる物も体全体を発光させ、縁と筋はさらに明るく）/ **筋** = 細い発光の筋そのもの / **床** = 床全体が弱く光る。")
    W("- UE の共通: Specular 0.4（§3b.1）・点光なし（§11.5）。🔴 構造物は淡い灰菫の石（暗い金属は細い縁取りだけ = 面の 10% 以下）。")
    W("")
    W("| 類 | 使う発注品 / 手続き生成 | base 線形 RGB | base sRGB | roughness | metal | 発光（色 線形・ek・L18 の倍率・UE の目安 nit・出方） | プロンプトの材の言葉 |")
    W("|---|---|---|---|---:|---:|---|---|")
    use_by = {}
    for r in rows + CAND:
        for _, cls in r[8]:
            use_by.setdefault(cls, []).append("#%d %s" % (r[0], r[1].replace("CC_", "")))
    for k in D.MATS:
        m = D.MATS[k]
        b = m.get("base", [0, 0, 0])
        uses = " / ".join(x for x in (", ".join(use_by.get(k, [])), USES.get(k, "")) if x) or "—"
        if m.get("emis"):
            e = m["emis"]
            ratio = lum(e) * m["ek"] / l18
            em = "(%.2f, %.2f, %.2f)・ek %.2f・×%.1f・%s nit・%s" % (e[0], e[1], e[2], m["ek"], ratio, format(int(round(ratio * L18_UE_NIT, -2)), ","),
                                                         {"body": "体ごと", "strip": "筋", "floor": "床"}.get(m.get("glow"), "—"))
        else:
            em = "—"
        W("| %s | %s | (%.3f, %.3f, %.3f) | %s | %s | %s | %s | %s |" % (
            k, uses, b[0], b[1], b[2], "(%d, %d, %d)" % srgb8(b), ("%.2f" % m["rough"]) if "rough" in m else "—",
            ("%.1f" % m["metal"]) if "metal" in m else "—", em, m.get("words", "")))
    W("")
    # ---------------- ② 発注表
    W("### 11.2 発注表（🔴 §5 と `order_fix1.md` を置き換える）")
    W("")
    W("共通の決まり（docs/80 §7.5）: Prism 3.1 / Text to 3D（できれば Image to 3D の多視点）・Texture / Mesh Ultra・**PBR・Remove shadows（影を焼かない）**・Smart Low-Poly ON・GLB。")
    W("- 🔴 **プロンプトの材の言葉は §11.1 の表の「プロンプトの材の言葉」をそのまま入れた**（`order_fix2.py` が表から組む = 表を直せばプロンプトも変わる）。")
    W("- 🔴 **(9) つながなくてよい単体の部品だけを頼む**: Text to 3D は縦横比と曲がりが揃わない = 弧に並べて閉じる・継ぎ目なくつなぐ部品は頼まない。"
      "水道橋の床板・溝・縁の光・弧の間のアーチ / 胸壁の壁と笠石 = **手続き生成（弧に沿った押し出し）**。頼むのは橋脚・口の柱・ひれの飾り・結晶の群生などの単体。")
    W("- 🔴 **(2) 結晶は体ごと光る**: コア・結晶・標の結晶は「体全体が内側から光る（縁と筋はさらに明るい）」で頼む（直し 1 の「不透明な深い菫の体に光る筋と縁だけ」は描いた絵と違った）。コアの色 = 菫〜白（シアン・青を使わない = チームの青から離す）。")
    W("- チーム色（青・赤）は資産に焼かず、UE で中立の白い発光を染める。光そのもの（輪・筋・粒子・光の柱）は焼かない。")
    W("- Text to 3D は最長辺 ≈ 1 に正規化 → 寸法は UE で掛ける。取り込み（conform）は回転と等倍だけ = 発注する縦横比がそのまま判定の形（R-3）。原点は箱の中心 → 接地は受け入れで底へ。")
    W("- 置き場: `assets/ai_models/core_conquest/<種別>/<名前>.glb`（git 追跡外・台帳に sha256）。")
    W("- 手続き生成（発注しない）: 床・道・広場・柵・土手道の下のアーチ・空洞の段丘・**水道橋の床板と溝（弧の押し出し）**・**胸壁（弧の押し出し）**・**外の廃墟の弧の梁**・滝（VFX）・縁の岩・雲から立つ岩の柱・"
      "山並み 3 輪（R1・R2 = 切れ目のある峰）・**雲海に浮かぶ台地 %d**・雲海・空の光の輪・惑星・床の光の輪と線。" % (4 * len(D.MESAS)))
    W("")
    W("| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 |")
    W("|---|---|---|---|---:|---:|---:|---|")
    tot = {"構造": 0, "景": 0}
    for r in rows:
        no, nm, use, dims, tris, n, place = r[:7]
        tot[r[10]] += tris * n
        W("| %d | %s | %s | %s | ≤ %s | %d | %s | %s |" % (no, nm, use, " × ".join(("%g" % v) for v in dims), format(tris, ","), n, format(tris * n, ","), place))
    for r in CAND:
        no, nm, use, dims, tris, n, place = r[:7]
        W("| %d | %s | %s | %s | ≤ %s | （%d） | — | %s |" % (no, nm, use, ("比 " + " : ".join("%g" % v for v in dims)) if nm.endswith("MACHINE_01") else " × ".join("%g" % v for v in dims),
                                                        format(tris, ","), n, place))
    W("| — | RELIC_01（既存・特例） | コアの冠の空洞に据える | 3.0 × 3.4 × 8.0【事実】 | 23,544【事実】 | 1 | 23,544 | relic/（動かさない） |")
    W("| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ |")
    W("")
    f1 = {k: sum(n * t for _, n, t in v) for k, v in FIX1.items()}
    total2 = tot["構造"] + tot["景"] + MACHINES + RELIC
    total1 = f1["構造"] + f1["景"] + MACHINES + RELIC
    W("三角形の合計の目安（数 × 面数の上限）: **約 %.0f 万**（構造 %.1f 万・景 %.1f 万・機体 10 機 13 万・RELIC 2.4 万）← 直し 1 は 約 %.0f 万（構造 %.1f 万・景 %.1f 万）= %+.0f%%。"
      "増えた分 = (3) の結晶の群生（大 %d・中 %d）と縁の結晶（表の 16 → %d）・水道橋の橋脚（外の廃墟の弧にも使う）。減った分 = 水道橋の区画 28 × 8,000・胸壁の区画 44 × 2,500（手続き生成へ）。構造と遠景は Nanite（docs/80 §7.5）。" % (
          total2 / 1e4, tot["構造"] / 1e4, tot["景"] / 1e4, total1 / 1e4, f1["構造"] / 1e4, f1["景"] / 1e4, 100.0 * (total2 / total1 - 1), c["clusterL"], c["clusterM"], c["rim"]))
    W("")
    W("英語のプロンプト（そのまま貼れる形・材の言葉は §11.1 の表から）:")
    W("")
    for r in rows + CAND:
        W("%d. **%s** — \"%s\"" % (r[0], r[1], prompt(r)))
    W("")
    W("頼む順: C-2N-2（見えの版）の前に **%s**（走行の框に大きく写る順）。15・16 は Ric の裁定の後。" % " → ".join(str(x) for x in ORDER_SEQ))
    W("")
    io.open(os.path.join(H, "..", "order_fix2.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    # ---------------- ④ 作れるかの材料（build_values_fix1.txt を直した版）
    names = {1: "コアの結晶の山", 2: "水道橋の橋脚", 3: "口の柱", 4: "拠点の尖塔", 5: "サブ拠点の標", 6: "衛星の結晶塔", 7: "中継の標", 8: "低い遮蔽 10m",
             9: "低い遮蔽 6m", 10: "胸壁のひれの飾り", 11: "陰の結晶列", 12: "結晶の群生（大）", 13: "結晶の群生（中）", 14: "縁の結晶の群生"}
    bv = []
    bv.append("■ 作れるかの材料（設計の値。性能の行だけ見積もり = 【仮定】と書いた）= 直し 2（2026-11-07）")
    bv.append("  資産の発注（Text to 3D で作る・PBR・影を焼かない・GLB。各行に英語のプロンプトあり・寸法は取り込みで掛ける）= %d 種 + 候補 2 + 既存の遺物 1:" % len(rows))
    bv.append("    " + " / ".join("%s %d（%s・≤ %s 面）" % (names[r[0]], r[5], " × ".join("%g" % v for v in r[3]) + "m", format(r[4], ",")) for r in rows))
    bv.append("    🔴 つながなくてよい単体の部品だけ（水道橋の床板・溝 / 胸壁は手続き生成 = 弧に沿った押し出し）。候補 = 外環の門 2（R2）・遠景の巨大構造 2（R12）= 既定の絵には入れていない")
    bv.append("  手続き生成で作る（発注しない）: 床・道・広場・柵・土手道の下のアーチ・段丘・水道橋の床板と溝・胸壁・外の廃墟の弧の梁・滝・縁の岩・雲から立つ岩の柱・山並み 3 輪（切れ目のある峰）・雲海の台地 %d・雲海・空の光の輪 2・床の光の線" % (4 * len(D.MESAS)))
    bv.append("  面数の目安: 約 %.0f 万（構造 %.1f 万・景 %.1f 万・機体 10 機 13 万・遺物 2.4 万）・構造と遠景は Nanite（直し 1 の 約 %.0f 万から %+.0f%%）" % (
        total2 / 1e4, tot["構造"] / 1e4, tot["景"] / 1e4, total1 / 1e4, 100.0 * (total2 / total1 - 1)))
    bv.append("  材: 単一の表（design_n1.md §11.1）。構造物 = 淡い灰菫の石（反射率 0.40〜0.44・暗い金属は細い縁取りだけ）/ コア・結晶 = 体ごと内側から光る（コア = 菫〜白）")
    bv.append("  光と影: 太陽（平行光・影あり）+ 空の光。🔴 点光は使わない（拠点のチーム色は拠点の床と尖塔の発光で読ませる = 設計の文 §3b.8 と一致）。霧 = 体積の霧 1 層（霞）+ 雲海の靄")
    bv.append("  性能の見積もり【仮定】: 同じ機械・1600 × 900 の実測 = 既存の盤面で最小 96〜100 fps（点光の影 1 つあり）/ 126〜129 fps（影なし）。")
    bv.append("    新しい盤面は点光なし・平行光の影 1 灯・体積の霧・Nanite の約 %.0f 万面（実体の数が増える = 結晶の群生と橋脚）→ 見積もり 80〜110 fps のまま【仮定・面数の増分は Nanite で吸収される見込み】（建てる版の最初で実測する。条件 ≥ 60）" % (total2 / 1e4))
    src = io.open(os.path.join(H, "..", "build_values_fix1.txt"), encoding="utf-8").read().splitlines()
    keep = [l for l in src if l.startswith("  bot が走れるか") or l.startswith("    落下 0") or l.startswith("  通り幅")]
    io.open(os.path.join(H, "..", "build_values_fix2.txt"), "w", encoding="utf-8").write("\n" + "\n".join(bv + keep) + "\n")
    print("[ORDER] 発注 %d 種・面数 構造 %d・景 %d・合計 %d（直し 1 %d）・L18 %.4f（太陽 %.3f + 空 %.3f）・数 %s" % (
        len(rows), tot["構造"], tot["景"], total2, total1, l18, e_sun, e_sky,
        {k: v for k, v in c.items() if k not in ("kinds",)}))


if __name__ == "__main__":
    main()
