# -*- coding: utf-8 -*-
"""make_recipe.py — v01b: fit_blender.py の当てはめ（out/color_fit_final.json）を、Muse が Blender で組む値の表 sky/color_recipe.json へ書き直す。"""
import json
W0 = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
fin = json.load(open(W0 + "/out/color_fit_final.json", encoding="utf-8"))
tl = json.load(open(EXP + "/sky/timeline.json", encoding="utf-8"))
hints = json.load(open(EXP + "/sky/blender_hints.json", encoding="utf-8"))["times"]
look = {k: json.load(open(EXP + "/sky/%s/look_values.json" % k, encoding="utf-8")) for k in fin["times"]}


def s2l(c):
    out = []
    for v in c[:3]:
        v = v / 255.0
        out.append(round(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 5))
    return out


def emis(rgb):
    m = max(rgb)
    return {"color": [round(x / m, 4) for x in rgb], "strength": round(m, 4), "rgb_linear_times_strength": [round(x, 4) for x in rgb]}


VT = {"Filmic__High_Contrast": ("Filmic", "High Contrast"), "ACES_2.0__None": ("ACES 2.0", "None"), "AgX__AgX__Medium_High_Contrast": ("AgX", "AgX - Medium High Contrast")}
b = fin["best"]
times = {}
for k, t in fin["times"].items():
    w = t["weights"]
    times[k] = {
        "match_time": tl["per_key_values"][k].get("mmss") if isinstance(tl.get("per_key_values", {}).get(k), dict) else None,
        "world": {"image": "sky/%s/sky_%s.exr" % (k, k), "strength_lighting": round(w["world"], 4), "strength_camera": round(w["bg"], 4)},
        "sun": {"strength_W_m2": round(w["sun"], 3), "color_linear": s2l(tl["per_key_values"][k]["sun_color_srgb8"]),
                "rotation_euler_deg": hints[k]["blender_sun_rotation_euler_deg"]},
        "emission_multipliers": {"glow": round(w["glow"], 4), "aemis": round(w["aemis"], 4) if w["aemis"] > 0.01 else 0.0, "unlit": round(w["unlit"], 4)},
        "lamp_multiplier": round(w["lamp"], 2) if k == "t0300_night" else 0.0,
        "crystal_field_emission": emis(t["crystal_field_rgb"]),
        "crystal_core_emission": emis(t["crystal_core_rgb"]),
        "fit_error_mean_per_255": {c: v for c, v in t["err"].items() if not c.endswith("_share")},
        "fit_error_v01_hints_standard": t["err_v01_hints_standard"]["all"],
        "pixel_share": {c[:-6]: v for c, v in t["err"].items() if c.endswith("_share")},
    }
alts = {}
for an, (vt, lk) in VT.items():
    if an == b["lut"]:
        continue
    a0 = fin["times"]["t0000_morning"]["alternatives"][an]
    alts["%s / %s" % (vt, lk)] = {"saturation": a0["saturation"], "vignette_a": a0["vignette_a"],
                                  "fit_error_mean_per_255": {k: fin["times"][k]["alternatives"][an]["err"]["all"] for k in fin["times"]},
                                  "per_time": {k: {"weights": fin["times"][k]["alternatives"][an]["weights"],
                                                   "crystal_field_rgb": fin["times"][k]["alternatives"][an]["crystal_field_rgb"],
                                                   "crystal_core_rgb": fin["times"][k]["alternatives"][an]["crystal_core_rgb"]} for k in fin["times"]}}
R = {
    "note": "Blender で UE の見えに寄せる値（v01b・CC が Blender 5.1 で試して当てた）。光ごとに描いた画（Eevee）を、ゲームの見本の画 ref_game_*（5 か所 × 4 時刻）に最小二乗で合わせた。"
            "色はすべて線形。強さは Blender の単位（露出 0 のとき）。🔴 合う程度 = fit_error_mean_per_255（画素の RGB の差の平均 / 255）。",
    "color_management": {"view_transform": VT[b["lut"]][0], "look": VT[b["lut"]][1], "exposure": 0.0, "gamma": 1.0, "display_device": "sRGB"},
    "compositor": {"saturation": b["saturation"], "saturation_node": "Color Correction の Master の Saturation（輝度を保って色を広げる = UE の ColorSaturation と同じ式）",
                   "vignette_a": b["vignette_a"], "vignette_formula": "掛ける数 = 1 / (1 + a·r²)²・r² = x² + (y·高さ/幅)²・x, y = 画面の中心から端まで −1〜1（UE の cos⁴ の周辺減光と同じ形）",
                   "vignette_image": "sky/vignette_a030_1600x900.png（Non-Color で読む・掛ける）",
                   "order": "Render Layers → [Glare の Bloom] → Color Correction（彩度）→ Mix（Multiply・周辺減光の絵）→ 出口（UE の順 = 場面 + Bloom → 周辺減光 → 色の調整 → トーンの曲線）",
                   "bloom_variants": {"bloom_soft": {"Threshold": 1.0, "Strength": 0.2, "Size": 0.6, "Smoothness": 0.3},
                                      "bloom_ue": {"Threshold": 0.8, "Strength": 0.45, "Size": 0.75, "Smoothness": 0.3}}},
    "sun_angle_deg": 0.7357,
    "tiles": {"plaza_arena_color": "materials/tiles/floor_plaza_arena_color.png", "road_color": "materials/tiles/floor_road_color.png",
              "roughness": "materials/tiles/floor_roughness.png", "tile_m": 12.0, "mapping": "世界の位置（Geometry の Position）× 1/12 → 繰り返し"},
    "crystal_surface": {"Base Color": [0.02, 0.015, 0.035], "Metallic": 0.0, "Roughness": 0.6, "Specular IOR Level": 0.0},
    "glow_material_keys": ["GLOW_", "_MARK", "_ZONE", "ISL_"],
    "emission_groups": {"glow": "光の線と印（材の名に GLOW_ / _MARK / _ZONE / ISL_）の Emission Strength に掛ける",
                        "aemis": "ほかの glTF の材の Emission Strength（資産の縁の光と灯を平らに焼いた絵）に掛ける = 0 は消す",
                        "unlit": "雲海と霧の層（unlit の板）の Emission / Background の Strength に掛ける"},
    "lamp_note": "夜だけ。glTF の点光源 40（L10_lights）を Blender が読んだ Power（W）に掛ける。朝・昼・夕焼けは消す（ゲームでも灯は 3:45 から点く）",
    "times": times,
    "alternatives": alts,
}
json.dump(R, open(EXP + "/sky/color_recipe.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k: (v["world"], v["sun"]["strength_W_m2"], v["emission_multipliers"], v["lamp_multiplier"]) for k, v in times.items()})
