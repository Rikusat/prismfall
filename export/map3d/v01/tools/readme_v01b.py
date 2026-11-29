# -*- coding: utf-8 -*-
"""readme_v01b.py — README_MUSE.md に「14. v01b で足した物・直した物」を足す（数は成果物の json から写す）。2 回目は §14 を置き換える。"""
import json
import os

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
P = EXP + "/README_MUSE.md"
R = json.load(open(EXP + "/sky/color_recipe.json", encoding="utf-8"))
C = json.load(open(EXP + "/check/color_recipe_check.json", encoding="utf-8"))
TJ = json.load(open(EXP + "/materials/tiles/tiles.json", encoding="utf-8"))
CAM = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
CM = json.load(open(EXP + "/check/camera_match.json", encoding="utf-8"))["views"]
MAN = json.load(open(EXP + "/MANIFEST.json", encoding="utf-8"))
KEYS = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
JA = {"t0000_morning": "朝 0:00", "t0090_day": "昼 1:30", "t0180_sunset": "夕焼け 3:00", "t0300_night": "夜 5:00"}


def size(paths):
    n = b = 0
    for p in paths:
        full = os.path.join(EXP, p)
        if os.path.isdir(full):
            for f in os.listdir(full):
                n += 1
                b += os.path.getsize(os.path.join(full, f))
        elif os.path.exists(full):
            n += 1
            b += os.path.getsize(full)
    return "%d 個・%.2f MB" % (n, b / 1e6)


def glob_size(pred):
    n = b = 0
    for root, _, fs in os.walk(EXP):
        for f in fs:
            rel = os.path.relpath(os.path.join(root, f), EXP).replace("\\", "/")
            if pred(rel):
                n += 1
                b += os.path.getsize(os.path.join(root, f))
    return "%d 個・%.2f MB" % (n, b / 1e6)


T = R["times"]
fl = TJ["floor"]["joint"]
L = ["## 14. v01b で足した物・直した物（2026-11-30）", "",
     "### 14.1 一覧", "",
     "| 物 | 場所 | 数と大きさ |", "|---|---|---|",
     "| 見本の画のカメラ（5 か所・UE の生の数 / glTF / Blender）| `sky/ref_cameras.json`・`sky/ref_cameras.gltf`（カメラだけの glTF）| %s |" % size(["sky/ref_cameras.json", "sky/ref_cameras.gltf"]),
     "| 見本の画の 3 か所を足した（4 時刻）| `sky/<時刻>/ref_game_{halo_road_lookup,island_aerial,bridge_near}_<時刻>.png` | %s |" % glob_size(lambda r: r.startswith("sky/") and "/ref_game_" in r and any(k in r for k in ("halo_road_lookup", "island_aerial", "bridge_near"))),
     "| カメラの合いの確かめ | `check/camera_match_<見本>.png`・`check/camera_match.json` | %s |" % glob_size(lambda r: r.startswith("check/camera_match")),
     "| 位置で描く材のタイル（床・道・円い台 / 柱の石積み / 崖の地層）| `materials/tiles/` | %s |" % size(["materials/tiles"]),
     "| 結晶の材 → Principled BSDF の表 | `materials/crystals_principled.md`・`.json` | %s |" % size(["materials/crystals_principled.md", "materials/crystals_principled.json"]),
     "| 色の扱い（UE の後処理を Blender で）の値と確かめ | `sky/color_recipe.json`・`sky/vignette_a030_1600x900.png`・`check/color_recipe.md`・`.json`・`check/color_recipe_<時刻>.jpg` | %s |" % glob_size(lambda r: r in ("sky/color_recipe.json", "sky/vignette_a030_1600x900.png") or r.startswith("check/color_recipe")),
     "| 🔴 直し: 空の全周の画を撮り直し（空の層の球 SKYLB が抜けていた）| `sky/<時刻>/sky_*.exr`・`sky_*_look.png`・`clouds_*`（同じ名前で差し替え）| %s |" % glob_size(lambda r: r.startswith("sky/t") and ("/sky_" in r or "/clouds_" in r)),
     "| 新: 地平の溶け方の全周の画（空 + 雲海 + 霧の層）| `sky/<時刻>/env_<時刻>.exr`・`env_<時刻>_look.png` | %s |" % glob_size(lambda r: r.startswith("sky/t") and "/env_" in r),
     "| 🔴 直し: 盤面の下の霧の板 3 枚（v01 で漏れていた）| `scene/L11_mist/`・`data/placements_L11_mist.json`（`scene_all.gltf` にも入れた）| %s |" % size(["scene/L11_mist", "data/placements_L11_mist.json"]),
     "| 材の表に霧の層 3 と SKYLB を足した（材 86 → 90）| `materials/materials.md`・`.json`・`graphs/M_CCK_halo_b_MISTSEA_*.json`・`graphs/M_CCK_halo_b_SKYLB.json` | — |",
     "| 道具 | `tools/`（m3d_j8・m3d_j9・ref_cameras・cam_match_check・tiles・sky_post_b・hints_b・bl_color_test・bl_vt_lut・fit_blender・make_recipe・bl_recipe_test・compare_recipe・build_v01b ほか）| — |",
     "", "- v01b の後の全体: **%d ファイル・%.1f MB**・いちばん大きいファイル %s バイト（どれも 5 MiB 以下・LFS なし）。" % (MAN["files"], MAN["bytes"] / 1e6, format(MAN["max_file_bytes"], ",")), "",
     "### 14.2 見本の画のカメラ（`sky/ref_cameras.json`）", "",
     "- 5 か所それぞれに: 画の名前・画の大きさ（1600×900）・**水平の画角**と垂直の画角・UE の生の数（位置 cm・pitch/yaw/roll・四元数・前と上の向き）・glTF の数（位置 m・回転・yfov）・**Blender の数**（位置 m・回転 XYZ のオイラー角・四元数・lens）。",
     "- 🔴 **画角はゲームの FOV の値 = 水平の画角**（16:9 で測った: 水平と読んだときだけ輪郭が合う）。Blender: カメラの Sensor Fit = **Horizontal**・Sensor 36 mm・Focal Length = `blender.lens_mm`（= 18 / tan(水平の画角 / 2)）・解像度 1600×900。または `sky/ref_cameras.gltf` を取り込む（カメラ REFCAM_<名前>・yfov で入る）。",
     "- 確かめ: Blender で同じ数のカメラから描いた輪郭とゲームの画の輪郭を、ずらし ±12 画素で比べた → 5 か所とも**ずらし 0 が一番**（相関 %s）= `check/camera_match_<見本>.png`。" % "・".join("%s %.2f" % (k, v["best"]["corr"]) for k, v in CM.items()),
     "", "| 見本 | 盤面の位置 (m・x 東 / y 北 / z 上) | 向き（盤面の yaw = 東から反時計回り・pitch = 上が +）| 水平の画角 | Blender の回転 XYZ (°) |", "|---|---|---|---|---|"]
for k, v in CAM.items():
    b = v["board_m"]
    L.append("| `%s` | %s | yaw %.1f°・pitch %+.1f° | %.1f° | %s |" % (k, tuple(b["location"]), b["yaw_deg"], b["pitch_deg"], v["hfov_deg"], tuple(v["blender"]["rotation_euler_xyz_deg"])))
L += ["",
      "- 🔴 **足した 3 か所は、Muse の 1 枚目・2 枚目の画が CC の手元に無かった**（リポジトリにも依頼の文にも無い）ので、言葉から CC が選んだ: "
      "**ハロー前の道の見上げ** = `halo_road_lookup`（南の道・コアの手前 98 m・目の高さ 1.8 m・北を 15° 見上げる）／ **島の上空** = `island_aerial`（南 260 m・高さ 170 m・北を 30° 見下ろす）／ **可動橋の近く** = `bridge_near`（南東の可動橋の根元・高さ 3 m・北東を 27° 見上げる）。"
      "Muse の画と違う所なら、画か位置を CC に渡せば撮り直す。",
      "",
      "### 14.3 位置で描く材のタイル（`materials/tiles/`・寸法の全部 = `tiles.json`）", "",
      "| タイル | 1 枚の大きさ | 画素 | 絵 | 目地（繰り返し）|", "|---|---|---|---|---|",
      "| 床（盤面・拠点・円い台 = `floor_plaza_arena_color` / 道 = `floor_road_color`）| **12 m × 12 m** | 2048²（5.86 mm/画素）| 色 2・粗さ・法線・値（明るさだけ）| 帯 **%.1f m**（コアから外への向き）× 石板 **%.1f m**（輪に沿う向き）・目地の幅 **%.1f cm**・細い目地 %.1f m × %.1f m（幅 %.2f cm）|" % (
          fl["band_m"], fl["slab_m"], fl["joint_width_m"] * 100, fl["fine_band_m"], fl["fine_slab_m"], fl["fine_joint_width_m"] * 100),
      "| 柱の石積み（橋脚 `masonry_pier_*`）| 5.0 m × 4.4 m | 2048×1802 | 色・粗さ・法線 | 段 0.55 m × 石 1.25 m・目地 1.6 cm |",
      "| 縁の崖の地層（`cliff_layers_*`）| 12 m × 9.6 m | 2048×1638 | 色・粗さ・法線 | 地層 2.4 m |",
      "", "- 貼り方: 世界の位置（Geometry の Position・m）× 1/大きさ → Image Texture（Repeat）。床は上から（XY）、柱と崖は横から（Box 投影）。",
      "- 🔴 ゲームの床は**コアを中心にした同心の輪**に石板を並べる。タイルは同じ寸法で輪を「まっすぐに伸ばした」形（帯の向き = 外へ）。輪の形まで合わせるなら UV を極座標（半径・角度）で作る。",
      "- 🔴 繰り返すために、斑（雑音）の格子の大きさだけタイルに合わせて少し丸めた（7 m → 6 m・2.7 m → 3 m など・`tiles.json`）。目地の寸法は丸めていない。",
      "- 法線は OpenGL（緑が上）。**UE の床と石は法線の絵を使っていない**（平ら）= ゲームと同じにするなら Normal Map の Strength 0。法線は目地を少し凹ませた目安。",
      "", "### 14.4 結晶の材（`materials/crystals_principled.md`）", "",
      "- UE の結晶は**面がほぼ黒で反射しない**（Base (0.02, 0.015, 0.035)・Specular 0・Roughness 0.6）。**見えはすべて発光の式**（結晶の中を光線で解く偽の屈折・屈折率 1.55）= 本物の透けではない。",
      "- 推し = Principled: Base Color (0.02, 0.015, 0.035)・Metallic 0・Roughness 0.6・**Specular IOR Level 0**・**Transmission Weight 0**・IOR 1.55・**Emission** = 時刻ごとの当てた色と強さ（例 昼: 藤色 %s × %.3f / 白 %s × %.3f）。"
      % (tuple(T["t0090_day"]["crystal_field_emission"]["color"]), T["t0090_day"]["crystal_field_emission"]["strength"],
         tuple(T["t0090_day"]["crystal_core_emission"]["color"]), T["t0090_day"]["crystal_core_emission"]["strength"]),
      "- 結晶の画素の平均の色はゲームと 朝・昼・夕焼けで 2 以内・夜で 5 以内（sRGB 8 ビット）で合う。差の残り（9〜22 / 255）は中の模様（ゲームは筋・芯・縁が光る）。本物のガラスで組む別案も表に書いた。",
      "", "### 14.5 色の扱い（UE の後処理を Blender で再現する目安・`sky/color_recipe.json`）", "",
      "CC が Blender 5.1 で試した: 場面を光ごと（空の光・太陽・光の線・資産の焼いた発光・雲海と霧・結晶・灯）に Eevee で描き、ゲームの見本の画（5 か所 × 4 時刻）に合うよう強さを当て、"
      "Blender の View Transform 15 通り × 彩度 × 周辺減光を比べた。最後に**手順どおりに Blender の中で組んで描き**、ゲームの画と比べた（PC の設定は変えていない = `--factory-startup`・作業の場所の中だけ）。", "",
      "**手順（推し）**", "",
      "1. **Color Management**: View Transform = **%s**・Look = **%s**・Exposure **0**・Gamma 1（Display = sRGB）。" % (R["color_management"]["view_transform"], R["color_management"]["look"]),
      "2. **World**: Environment Texture = `sky/<時刻>/sky_<時刻>.exr`（向きは既定のまま）→ Background を 2 つ（光用の強さ W・カメラに見える空の強さ B）→ Light Path の **Is Camera Ray** で Mix Shader（Fac = Is Camera Ray・上 = 光用・下 = カメラ用）。",
      "3. **太陽**: Sun の Strength S（W/m²）・色・Angle 0.7357°・回転（下の表 / `color_recipe.json`）。",
      "4. **glTF の発光の倍率**: 光の線と印（材の名に GLOW_ / _MARK / _ZONE / ISL_）の Emission Strength × G・🔴 **ほかの材の焼いた発光 × A**（資産の縁の光と灯を平らに焼いた絵 = 面全体が光ってしまう → 昼と夕焼けは **0 = 消す**）・雲海と霧の層（unlit）× U。",
      "5. **結晶**: §14.4。**床**: §14.3 のタイル（`color_recipe.json` の tiles）。",
      "6. **夜のランタン**（L10 の点光源 40）: 取り込んだ Power × %.0f。Eevee の **Light Threshold 0.00001**（既定 0.01 だと弱い灯ほど近くで切れる）・**Shadow Pool 1024 MB**（上限・夜は灯 40 で少しあふれる警告が出る = 画への影響は小さい）。朝・昼・夕焼けは灯を消す（ゲームでも 3:45 から点く）。" % T["t0300_night"]["lamp_multiplier"],
      "7. **コンポジター**（Blender 5.x = ノードの組・Composite の節は無く Group Output へ）: Render Layers → **Color Correction**（Master の Saturation **%.1f**）→ **Mix（Multiply）** に `sky/vignette_a030_1600x900.png`（Color Space = **Non-Color**・周辺減光の掛ける数）→ 出口。**Bloom（Glare）は入れない**（試したら合いが悪くなった）。" % R["compositor"]["saturation"],
      "", "| 時刻 | World 光 W | World カメラ B | 太陽 S (W/m²) | 光の線 G | 焼いた発光 A | 雲海と霧 U | 灯 |", "|---|---|---|---|---|---|---|---|"]
for k in KEYS:
    t = T[k]
    em = t["emission_multipliers"]
    L.append("| %s | %.3f | %.3f | %.2f | %.3f | %.3f | %.3f | %s |" % (JA[k], t["world"]["strength_lighting"], t["world"]["strength_camera"], t["sun"]["strength_W_m2"],
                                                                em["glow"], em["aemis"], em["unlit"], ("× %.0f" % t["lamp_multiplier"]) if t["lamp_multiplier"] else "消す"))
L += ["", "**UE の後処理と Blender の対応**", "",
      "| UE（試合のカメラ）| 値 | Blender での扱い |", "|---|---|---|",
      "| 露出（手動・時刻ごと）| −1.97 / −0.75 / −1.10 / −0.75 EV | Exposure は 0 のまま。強さ（W・B・S…）に含めて当てた |",
      "| 色の調整の彩度 | ColorSaturation 1.22（カメラ）| Color Correction の Master Saturation **%.1f**（当てた値・同じ式 = 輝度を保って広げる）|" % R["compositor"]["saturation"],
      "| トーンの曲線 | ACES 系（FilmSlope 0.84・Toe 0.5・Shoulder 0.26・WhiteClip 0.04）| **Filmic / High Contrast**（15 通りで一番）。近い次点 = %s |" % " / ".join("%s（%s）" % (nm, "・".join("%.1f" % v for v in e.values())) for nm, e in C["alternatives_fit"].items()),
      "| Bloom | Intensity 2.0・Threshold 0.8 | 入れない（Glare の Bloom を足すと差が増えた: %s）|" % " → ".join("・".join("%.1f" % C["bloom_test"][b][k] for k in KEYS[:3]) for b in ("none", "bloom_soft", "bloom_ue")),
      "| 周辺減光 | Vignette 0.25 | 掛ける数の絵（a = %.2f・1 / (1 + a·r²)²）= UE の式より強めが合った |" % R["compositor"]["vignette_a"],
      "", "**合い方**（画素の RGB の差の平均 / 255・5 か所の平均・`check/color_recipe.md`・並べた画 `check/color_recipe_<時刻>.jpg`）", "",
      "| 時刻 | v01 の目安のまま（Standard）| **v01b の手順** | 空 | 床 | 結晶（藤 / 白）| 雲海と霧 | ほか |", "|---|---|---|---|---|---|---|---|"]
for k in KEYS:
    r = C["per_time"][k]
    bc = r["by_class"]
    L.append("| %s | %.1f | **%.1f** | %.1f | %.1f | %.1f / %.1f | %.1f | %.1f |" % (JA[k], C["v01_hints_standard_fit"][k], r["all"], bc["sky"], bc["floor"], bc["crys"], bc["core"], bc["sea"], bc["other"]))
L += ["",
      "- 色の扱い（露出・トーン・彩度・周辺減光）で合わせられる所は合った（空 2〜9）。残りは**材の違い**: 床はゲームが濡れた石のように空を映す（夕焼けで差が一番大きい）・雲海は glTF が 1 こまの焼いた絵・結晶の中の模様・試合の印（L90）は場面に入れていない。",
      "- 🔴 **`sky_*_look.png`（撮る部品の後処理の見え）はゲームの画面と露出が違う**（ゲームの空は 朝 −1.5 段・昼 +0.25・夕焼け 0・夜 +0.75 段 = 5 か所とも ±0.3 段で同じ）。原因は未特定。**ゲームに合わせるときは `color_recipe.json` の値を使う**（look の画は空の形と色味の参考）。",
      "- `sky/blender_hints.json` の world_strength は定義を固定して出し直した（上半球で look の輝度の中央値 ÷ EXR の輝度の中央値）。v01 の値は再現できなかった（作った式が残っていない）。ゲームに合わせる値は `color_recipe.json` の方。",
      "", "### 14.6 v01 の直し", "",
      "- 🔴 **空の層の球 SKYLB**（半径 30 km の半透明の球・HLSL『LBSky』= 星・天の川の弧・地平の帯・巻雲）を v01 の全周の画に入れていなかった = **夜の空がほぼ黒**だった。入れて 4 時刻を撮り直した（太陽の向きの確かめ = 朝・昼・夕焼けで 0.3° 以内）。",
      "- 🔴 **盤面の下の霧の板 3 枚**（MISTSEA_0/1/2・464 m 四方・高さ −9.3 / −8.7 / −8.1 m・unlit の半透明・雲海と同じ HLSL『CSea』）が v01 の層に漏れていた → `scene/L11_mist`（`scene_all.gltf` にも）。突き合わせ = 部品 3・三角形 384・位置の差 0.0 cm（`check/check_table.md`）。",
      "- 新: `sky/<時刻>/env_<時刻>.exr` = 盤面の上 2 m から見た空 + 雲海 + 霧の層（盤面と遠景は入れない）= 地平の溶け方の参考。World には `sky_*.exr` の方を使う（env は下半分が雲海の板）。",
      "- 🔴 glTF の資産の材の**発光の絵**は、UE の縁の光（Fresnel）と灯を平らな板に焼いた物 = Blender では**面全体が光る**。手順の A（焼いた発光の倍率）で弱める・消す（§14.5）。縁の光をきちんと出すなら Layer Weight（Facing）で組み直す（`materials/materials.md` の資産の族）。",
      "", "### 14.7 作り方（v01b）", "",
      "- UE（-game・1 本 1 分前後）: `tools/m3d_j8.py`（見本の画とカメラ）・`tools/m3d_j9.py`（霧の層・空の撮り直し・env）。外: `ref_cameras.py`・`cam_match_check.py`・`tiles.py`・`sky_post_b.py`・`hints_b.py`・`build_materials.py`。",
      "- Blender 5.1（裏で・`--factory-startup`・1 本 1〜3 分）: `bl_color_test.py`（光ごとの画）→ `bl_vt_lut.py`（View Transform の表）→ `fit_blender.py`（当てはめ）→ `make_recipe.py`（`color_recipe.json`）→ `bl_recipe_test.py`（手順どおりに描く）→ `compare_recipe.py`・`build_v01b.py`（確かめと表）。",
      ""]
txt = open(P, encoding="utf-8").read()
if "## 14. v01b" in txt:
    txt = txt.split("## 14. v01b")[0].rstrip() + "\n\n"
else:
    txt = txt.rstrip() + "\n\n"
old_h = "## 1. 中身の一覧（合わせて 529 ファイル・732 MB = 698 MiB・いちばん大きいファイル 5,155,912 バイト = どれも 5 MiB 以下）"
if old_h in txt:
    txt = txt.replace(old_h, "## 1. 中身の一覧（v01 の時点 = 529 ファイル・732 MB = 698 MiB・いちばん大きいファイル 5,155,912 バイト = どれも 5 MiB 以下。v01b で足した物 = §14）")
top = "# README_MUSE — ハローベイスンの書き出し v01"
if top in txt and "v01b で足した物・直した物 = §14" not in txt:
    txt = txt.replace(top, top + "\n\n> 🔴 **v01b（2026-11-30）で足した物・直した物 = §14**（見本の画のカメラ・3 か所の見本・床と石のタイル・結晶の Principled の表・色の扱いの手順と確かめ・空の撮り直し〔SKYLB〕・霧の層 L11）。", 1)
open(P, "w", encoding="utf-8").write(txt + "\n".join(L) + "\n")
print("README", os.path.getsize(P), "行", (txt + "\n".join(L)).count("\n"))
