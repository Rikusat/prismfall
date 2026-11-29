# -*- coding: utf-8 -*-
"""build_v01b.py — v01b の残りの成果物を作る（UE なし・GPU なし）。
- sky/vignette_a030_1600x900.png（周辺減光の掛ける数・16 ビット・Non-Color）
- check/color_recipe_<時刻>.jpg（Blender で手順どおりに描いた画 | ゲームの見本の画・5 か所）
- check/color_recipe_check.json・check/color_recipe.md（合い方の表）
- materials/crystals_principled.json・materials/crystals_principled.md（結晶の材を Principled BSDF の欄へ）"""
import json
import os
import sys

import numpy as np

sys.path.append("C:/xgear_tools/map3d/pylib")
from PIL import Image, ImageDraw  # noqa: E402

W0 = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
KEYS = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
JA = {"t0000_morning": "朝 0:00", "t0090_day": "昼 1:30", "t0180_sunset": "夕焼け 3:00", "t0300_night": "夜 5:00"}
VIEWS = ["aerial_v3", "core_low", "halo_road_lookup", "island_aerial", "bridge_near"]
CLS = {"sky": (0, 0, 0), "floor": (255, 0, 0), "crys": (0, 255, 0), "core": (0, 255, 255), "sea": (255, 255, 0), "glow": (255, 0, 255), "other": (0, 0, 255)}
CLS_JA = {"sky": "空（背景）", "floor": "床（盤面・円い台・道・拠点）", "crys": "藤色の結晶", "core": "白い結晶（コア・中州の樹）", "sea": "雲海と霧の層",
          "glow": "光の線（コアの上の輪）", "other": "ほか（資産・柱・橋・縁の崖・遠景）"}
R = json.load(open(EXP + "/sky/color_recipe.json", encoding="utf-8"))
fin = json.load(open(W0 + "/out/color_fit_final.json", encoding="utf-8"))
cmp_ = json.load(open(W0 + "/out/recipe_compare.json", encoding="utf-8"))
RW, RH = 800, 450


def l2s(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


# ---- 周辺減光の絵
a = R["compositor"]["vignette_a"]
VW, VH = 1600, 900
yy, xx = np.mgrid[0:VH, 0:VW]
nx = (xx + 0.5) / VW * 2 - 1
ny = ((yy + 0.5) / VH * 2 - 1) * VH / VW
vig = 1.0 / (1.0 + a * (nx * nx + ny * ny)) ** 2
vp = EXP + "/sky/vignette_a030_1600x900.png"
Image.fromarray(np.round(vig * 65535).astype(np.uint16), mode="I;16").save(vp, optimize=True)
print("vignette", os.path.getsize(vp), "min %.4f" % vig.min())


# ---- 並べの画・結晶の色の測り
def cls_map(v):
    m = np.asarray(Image.open("%s/out/bl_color/mask_%s.png" % (W0, v)).convert("RGB"), dtype=np.int32)
    c = np.full(m.shape[:2], "other", dtype=object)
    for nm, col in CLS.items():
        c[np.all(np.abs(m - np.array(col)) < 40, axis=2)] = nm
    return c


cams = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
CM = {v: cls_map(v) for v in VIEWS}
crys_stats = {}
for key in KEYS:
    tiles = []
    acc = {"crys": [[], []], "core": [[], []]}
    for v in VIEWS:
        bl = np.asarray(Image.open("%s/out/bl_recipe/%s_%s_none.png" % (W0, key, v)).convert("RGB"), dtype=np.float64) / 255
        gm = np.asarray(Image.open(EXP + "/" + cams[v]["images"][key]).convert("RGB").resize((RW, RH), Image.BILINEAR), dtype=np.float64) / 255
        for c in ("crys", "core"):
            m = CM[v] == c
            if m.sum() > 50:
                acc[c][0].append(gm[m])
                acc[c][1].append(bl[m])
        tile = np.concatenate([bl, gm], axis=1)
        tiles.append(tile)
    sheet = Image.fromarray((np.concatenate(tiles, axis=0) * 255 + 0.5).astype(np.uint8)).resize((960, 1350), Image.LANCZOS)
    canvas = Image.new("RGB", (960, 1350 + 40), (20, 20, 26))
    canvas.paste(sheet, (0, 40))
    d = ImageDraw.Draw(canvas)
    d.text((8, 6), "%s  left = Blender 5.1 (sky/color_recipe.json, Eevee)   right = UE game (ref_game_*)" % key, fill=(255, 255, 255))
    d.text((8, 22), "rows: " + ", ".join(VIEWS), fill=(190, 190, 190))
    p = EXP + "/check/color_recipe_%s.jpg" % key
    canvas.save(p, quality=88, optimize=True)
    crys_stats[key] = {}
    for c in ("crys", "core"):
        g_ = np.vstack(acc[c][0])
        b_ = np.vstack(acc[c][1])
        crys_stats[key][c] = {"game_mean_srgb8": [round(float(x) * 255, 1) for x in g_.mean(axis=0)],
                              "blender_mean_srgb8": [round(float(x) * 255, 1) for x in b_.mean(axis=0)],
                              "mean_abs_diff_per_255": round(float(np.abs(g_ - b_).mean() * 255), 2), "pixels": int(len(g_))}
    print(key, os.path.getsize(p), crys_stats[key])

# ---- 合い方の表
chk = {"note": "Blender 5.1（Eevee・800×450）で sky/color_recipe.json の手順どおりに組んで描いた画と、ゲームの見本の画（ref_game_* を 800×450 へ縮めた）の画素の差。"
               "差 = RGB の差の絶対値の平均 / 255（0 = 同じ）。類 = Blender の物の色の面で分けた（床・結晶ほか）。",
       "recipe": {"view_transform": R["color_management"]["view_transform"], "look": R["color_management"]["look"],
                  "saturation": R["compositor"]["saturation"], "vignette_a": R["compositor"]["vignette_a"]},
       "per_time": {}, "bloom_test": {}, "alternatives_fit": {}, "v01_hints_standard_fit": {}}
for key in KEYS:
    r = cmp_["none"][key]
    chk["per_time"][key] = {"all": r["vs_game"], "by_class": r["by_class"], "recipe_vs_fit_prediction": r["vs_fit_prediction"],
                            "pixel_share": R["times"][key]["pixel_share"]}
    chk["v01_hints_standard_fit"][key] = R["times"][key]["fit_error_v01_hints_standard"]
for bl in ("none", "bloom_soft", "bloom_ue"):
    chk["bloom_test"][bl] = {k: cmp_[bl][k]["vs_game"] for k in KEYS[:3]}
chk["bloom_test"]["note"] = "朝・昼・夕焼けで比べた（夜の Bloom の組は手順を直す前の版で描いたので比べに入れない）。設定 = sky/color_recipe.json の compositor.bloom_variants"
for nm, alt in R["alternatives"].items():
    chk["alternatives_fit"][nm] = alt["fit_error_mean_per_255"]
chk["crystals"] = crys_stats
json.dump(chk, open(EXP + "/check/color_recipe_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

L = ["# 色の扱いの確かめ（v01b）", "",
     "- Blender 5.1 で `sky/color_recipe.json` の手順どおりに組んで描いた画（Eevee・800×450）と、ゲームの見本の画（`sky/<時刻>/ref_game_*`）を画素で比べた。並べた画 = `color_recipe_<時刻>.jpg`（左 = Blender / 右 = ゲーム）。",
     "- 差 = RGB の差の絶対値の平均 / 255（0 = 同じ・8 ビットの 1 段 = 1）。", "",
     "| 時刻 | v01 の目安のまま（Standard・露出 0）| **v01b の手順** | 空 | 床 | 藤色の結晶 | 白い結晶 | 雲海と霧 | 光の線 | ほか |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for key in KEYS:
    r = chk["per_time"][key]
    bc = r["by_class"]
    L.append("| %s | %.1f | **%.1f** | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f |" % (JA[key], chk["v01_hints_standard_fit"][key], r["all"], bc["sky"], bc["floor"], bc["crys"], bc["core"], bc["sea"], bc["glow"], bc["other"]))
L += ["", "- 「v01 の目安のまま」= `sky/blender_hints.json` の World と太陽の強さ・Standard・彩度と周辺減光なし（当てはめと同じ計算で出した値）。",
      "- 手順の画と当てはめの予測の差 = 朝 %.2f・昼 %.2f・夕焼け %.2f・夜 %.2f（= 手順を Blender で組めば、当てはめの値どおりの画になる）。" % tuple(chk["per_time"][k]["recipe_vs_fit_prediction"] for k in KEYS),
      "- Bloom（Glare）を足すと合いは悪くなった: なし %s / 弱い %s / UE の値に近い %s（朝・昼・夕焼け）。= 推しは Bloom なし。" % (
          "・".join("%.1f" % chk["bloom_test"]["none"][k] for k in KEYS[:3]), "・".join("%.1f" % chk["bloom_test"]["bloom_soft"][k] for k in KEYS[:3]),
          "・".join("%.1f" % chk["bloom_test"]["bloom_ue"][k] for k in KEYS[:3])),
      "- ほかの View Transform（同じ当てはめ・数の上の予測）: " + " / ".join("%s = %s" % (nm, "・".join("%.1f" % v for v in e.values())) for nm, e in chk["alternatives_fit"].items()) + "（朝・昼・夕焼け・夜）。",
      "", "## 合わない所（材の違い = 色の扱いでは直らない）", "",
      "- **床**（差 12〜32）: ゲームの床は濡れた石のように空を映す（水たまり・粗さ 0.35）。夕焼けで差が一番大きい。Blender のタイルは艶が弱い → Roughness を下げる（0.25〜0.35）と寄る見込み（未測定）。",
      "- **雲海と霧の層**: glTF は 1 こまを焼いた絵（時刻で色が変わらない）。時刻の色は `materials/materials.md` の CSeaLit / CSeaShade で組み直す。",
      "- **白い結晶の中の芯・藤色の結晶の中の筋**: ゲームは結晶の中を光線で解く（`materials/crystals_principled.md`）。Principled の一様な発光では平らに見える。",
      "- **試合の印**（L90 = 床の光の線・拠点の輪）は Blender の場面に入れていない（ゲームの画には写っている）。夜のランタンの灯の玉（琥珀）も glTF に無い。"]
open(EXP + "/check/color_recipe.md", "w", encoding="utf-8").write("\n".join(L) + "\n")

# ---- 結晶の表
T = R["times"]
cj = {"note": "結晶の材（UE = HLSL『GemSolve』）を Blender の Principled BSDF の欄へ当てた表（v01b）。色はすべて線形。発光は Blender で当てた値（露出 0・Filmic / High Contrast・sky/color_recipe.json の光と組で使う）。",
      "materials": {"field_lavender": ["M_CCK_halo_b_CRYSTAL2"], "core_white": ["MID_M_CCK_halo_b_CORE2_0", "MID_M_CCK_halo_b_SUBTREE_NW_T5_0", "MID_M_CCK_halo_b_SUBTREE_SW_T5_0"]},
      "principled_match_game": {"Base Color": [0.02, 0.015, 0.035], "Metallic": 0.0, "Roughness": 0.6, "Specular IOR Level": 0.0, "Transmission Weight": 0.0,
                                "IOR": 1.55, "Alpha": 1.0,
                                "Emission Color / Strength": {k: {"field_lavender": T[k]["crystal_field_emission"], "core_white": T[k]["crystal_core_emission"]} for k in KEYS}},
      "ue_source": {"surface": {"BaseColor": [0.02, 0.015, 0.035], "Metallic": 0, "Specular": 0, "Roughness": 0.6},
                    "emissive": "GemSolve(...) × Par2.x × lerp(Lo2.w, 1, rich) × EmisK", "ior": 1.55, "dispersion_ior_rgb": [1.538, 1.55, 1.564], "surface_F0": 0.0465,
                    "flat_color": [0.62, 0.52, 0.80], "tint_lerp": [[0.48, 0.27, 1.0], [0.62, 0.24, 1.0]], "rim": "(0.92, 0.88, 1.0) × GemLo3.w(0.8) × (1 − cosθ)³",
                    "core_glow_color_neutral": [0.936, 0.957, 1.0], "emis_k_by_time": {k: v for k, v in zip(KEYS, (4.0653, 1.7452, 2.2243, 1.7452))}},
      "glass_alternative": {"Transmission Weight": 1.0, "IOR": 1.55, "Roughness": 0.05, "Base Color": "藤色 = (0.55, 0.26, 1.0)（Tint の中ほど）/ 白 = (0.94, 0.96, 1.0)",
                            "note": "本物の透け（後ろの物が映る）= ゲームの見えとは違う。ゲームは不透明で、中は発光の式が描く"},
      "measured": crys_stats}
json.dump(cj, open(EXP + "/materials/crystals_principled.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def f3(v):
    return "(" + ", ".join("%.3f" % x for x in v) + ")"


M = ["# 結晶の材を Blender の Principled BSDF で（v01b）", "",
     "対象: **藤色の結晶** = フィールドの群生 `M_CCK_halo_b_CRYSTAL2`（L03）／ **白い結晶** = コアの群れ `MID_M_CCK_halo_b_CORE2_0` と中州の樹 `MID_M_CCK_halo_b_SUBTREE_NW/SW_T5_0`（L03）。色はすべて線形。", "",
     "## 1. UE の作り（`graphs/M_CCK_halo_b_CRYSTAL2.json`）", "",
     "- **面はほぼ黒で反射しない**: Base Color (0.02, 0.015, 0.035)・Metallic 0・**Specular 0**・Roughness 0.6。",
     "- **見えはすべて発光**: HLSL『GemSolve』が 1 本ずつの多面体の中を画素ごとに解く（屈折率 1.55・色ごとの分散 1.538 / 1.55 / 1.564・表の反射 F0 0.0465 の Fresnel・中の吸収の色 Tint = (0.48, 0.27, 1.0)〜(0.62, 0.24, 1.0)・乳白の濁り・芯の光・縁の光）。"
     "映る空は式の中の簡単な空（地平の帯 + 太陽 + 色の付いた 3 つの光）。× EmisK（時刻で 4.07 / 1.75 / 2.22 / 1.75）。",
     "- = **「透け」は本物の透過ではない**（後ろの物は映らない）。白い結晶は中の芯が光る（中立の色 (0.936, 0.957, 1.0)・試合の状態で色が変わる）。", "",
     "## 2. 表（ゲームに合わせる値 = 推し）", "",
     "| 見え | Principled BSDF の欄 | 藤色の結晶 | 白い結晶 | 出どころ |", "|---|---|---|---|---|",
     "| 色（面の地）| **Base Color** | (0.020, 0.015, 0.035) | 同じ | UE の Base Color |",
     "| 金属 | **Metallic** | 0 | 0 | UE |",
     "| 粗さ | **Roughness** | 0.6 | 0.6 | UE（表の反射が 0 なのでほぼ効かない）|",
     "| 表の反射 | **Specular IOR Level** | 0 | 0 | UE の Specular 0（きらめきは発光の中で描く）|",
     "| 透け | **Transmission Weight** | 0 | 0 | UE は不透明（中は発光の式が描く）|",
     "| 屈折率 | **IOR** | 1.55 | 1.55 | GemSolve の式（透けが 0 のときは効かない）|",
     "| 発光の色 | **Emission Color** | 下の 3 の表 | 下の 3 の表 | Blender で当てた |",
     "| 発光の強さ | **Emission Strength** | 下の 3 の表 | 下の 3 の表 | Blender で当てた |",
     "| 不透明 | **Alpha** | 1 | 1 | |", "",
     "## 3. 時刻ごとの発光（Blender 5.1 で当てた値）", "",
     "- 露出 0・View Transform **Filmic / High Contrast**・`sky/color_recipe.json` の光（World・太陽ほか）と**組で**使う値。ほかの View Transform では強さが変わる（`color_recipe.json` の alternatives）。", "",
     "| 時刻 | 藤色 Emission Color | 藤色 Strength | 白 Emission Color | 白 Strength |", "|---|---|---|---|---|"]
for k in KEYS:
    f, c = T[k]["crystal_field_emission"], T[k]["crystal_core_emission"]
    M.append("| %s | %s | %.3f | %s | %.3f |" % (JA[k], f3(f["color"]), f["strength"], f3(c["color"]), c["strength"]))
M += ["", "## 4. 合い方（ゲームの見本の画の結晶の画素・5 か所）", "", "| 時刻 | 類 | ゲームの平均（sRGB 8 ビット）| Blender の手順の平均 | 差 / 255 | 画素 |", "|---|---|---|---|---|---|"]
for k in KEYS:
    for c, nm in (("crys", "藤色"), ("core", "白")):
        s_ = crys_stats[k][c]
        M.append("| %s | %s | (%s) | (%s) | %.1f | %d |" % (JA[k], nm, ", ".join("%.0f" % x for x in s_["game_mean_srgb8"]), ", ".join("%.0f" % x for x in s_["blender_mean_srgb8"]),
                                                       s_["mean_abs_diff_per_255"], s_["pixels"]))
M += ["", "- 平均の色は合う。差の残りは中の模様（ゲームは筋・芯・縁が光る / Principled は一様）。", "",
      "## 5. もっと寄せたいとき（任意・測っていない）", "",
      "- **縁の光**: UE は (0.92, 0.88, 1.0) × 0.8 × (1 − cosθ)³ を足す → Blender: Layer Weight の **Facing** → Math（Power 3）→ 色を掛けて Emission Color に足す。",
      "- **白い結晶の芯**: UE は結晶の軸に沿った白い芯（脈打つ・試合の状態の色）。Blender: Geometry の Position から軸までの距離で Emission Strength を上げる。",
      "- **本物のガラスで組むなら**（見えはゲームと変わる = 後ろの物が映る）: Transmission Weight 1・IOR 1.55・Roughness 0.05・Base Color = 藤色 (0.55, 0.26, 1.0) / 白 (0.94, 0.96, 1.0)。",
      "", "数の全部 = `crystals_principled.json`。"]
open(EXP + "/materials/crystals_principled.md", "w", encoding="utf-8").write("\n".join(M) + "\n")
print("done")
