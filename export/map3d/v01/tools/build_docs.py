# -*- coding: utf-8 -*-
"""build_docs.py — 光の置き場（時刻ごと）・空の時間割・入れなかった物・突き合わせの表（md）・ファイルの一覧（MANIFEST）。UE なし。"""
import hashlib
import json
import os

W = "C:/xgear_tools/map3d"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
EXP = REPO + "/export/map3d/v01"
KEYS = [("t0000_morning", 0, "朝"), ("t0090_day", 90, "昼"), ("t0180_sunset", 180, "夕焼け"), ("t0300_night", 300, "夜")]


def lights():
    ue = json.load(open(W + "/out/j4/L10_lights/_ue_L10_lights.json", encoding="utf-8"))
    per = {}
    for key, t, ja in KEYS:
        lv = json.load(open(W + "/out/j4/%s/look_values.json" % key, encoding="utf-8"))
        for kind, rows in lv.get("point_lights", {}).items():
            for r in rows:
                per.setdefault(r["name"], {"kind": kind})[key] = {"intensity": r["props"].get("intensity"), "units": r["props"].get("intensity_units"),
                                                                 "color_srgb8": r["props"].get("light_color"), "radius_cm": r["props"].get("attenuation_radius"),
                                                                 "visible": r["visible"]}
    out = []
    for a in ue["actors"]:
        d = per.get(a["name"], {})
        out.append({"name": a["name"], "gltf_node": a.get("label") or a["name"], "kind": d.get("kind"),
                    "kind_ja": {"CCK_LANTERN_LIGHT": "琥珀のランタンの灯（夜に点く）", "CCK_LB_ROOTLIGHT": "結晶の根元の藤色の光", "CCK_LB_CORELIGHT": "コアの白い光"}.get(d.get("kind"), "ほか"),
                    "loc_ue_cm": a["xf"]["loc"], "loc_blender_m": [round(a["xf"]["loc"][0] / 100, 3), round(-a["xf"]["loc"][1] / 100, 3), round(a["xf"]["loc"][2] / 100, 3)],
                    "by_time": {k: d.get(k) for k, _, _ in KEYS}})
    json.dump({"note": "点光源 40（UE の生の数）。glTF = scene/L10_lights（KHR_lights_punctual・夜の値で書き出した）。時刻ごとの強さ = by_time（UE の単位 = intensity_units）。"
                       "ランタンの灯 8 は試合の 3:45 ごろ点き始め 4:15 で点き切る（sky/sky_flow_samples.json の point_lights）。太陽・空の光は sky/<時刻>/look_values.json",
               "lights": out}, open(EXP + "/data/placements_L10_lights.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return len(out)


def timeline():
    tl = {
        "note": "空の流れ（試合の時計）。正 = UE の C++（XGearCCSkyFlow.h/.cpp・XGearCCBoardView.cpp の ApplySkyFlow）。数の実測 = sky_flow_samples.json（0〜360 秒を 15 秒ごと）",
        "clock": "8:00 の試合の秒 = 試合の経過 × 300 ÷ 終盤の始まり（既定 300 = 5:00）。延長と 5:00 より後は夜のまま。出撃の秒読みの間 = 朝（0）",
        "keys": [{"t_sec": t, "mmss": "%d:%02d" % (t // 60, t % 60), "name": ja, "folder": "sky/" + k} for k, t, ja in KEYS],
        "segments": [
            {"from": 0, "to": 90, "rule": "朝 → 昼 = 直線の重み（u = t/90）"},
            {"from": 90, "to": 180, "rule": "昼 → 夕焼け = 直線の重み"},
            {"from": 180, "to": 300, "rule": "夕焼け → 夜 = 3 次の曲線 U = E0·u + (3 − 2·E0 − E1)·u² + (E0 + E1 − 2)·u³（E0 = 0.4 = 始めはゆっくり・E1 = 1.0）。"
                                             "色の掛け（空の光の色・大気の色・霧の色）だけは 1 − (1 − U)^4 で先に夜へ寄せる"},
            {"from": 300, "to": None, "rule": "夜のまま"}],
        "mixing": {"強さ（太陽の lux・空の光・霧の濃さ）": "対数（log2）で混ぜる", "露出": "段（EV）で直線", "色と角": "直線", "太陽の向き": "西の軸の上で高さだけ下がる 38° → 22° → 16° → 12°（0.05° の刻みで配る）"},
        "on_off": {"星": "夜の係数 N が 0.40 から 1 へ（smoothstep）", "ランタンの灯": "夜の係数 0.22 → 0.55（8:00 の試合で 3:21 → 3:54 の設計・実測は 225 秒で点き始め 255 秒で 260 cd）",
                   "太陽の円盤": "夜の前半で消える", "軽い雲": "朝 = 白い雲（量 0.8）・夕焼け = 金から橙（量 0.78）・昼と夜 = 量 0"},
        "per_key_values": {},
    }
    for k, t, ja in KEYS:
        lv = json.load(open(W + "/out/j4/%s/look_values.json" % k, encoding="utf-8"))
        sun = lv.get("sun", {})
        tl["per_key_values"][k] = {"sun_lux": sun.get("props", {}).get("intensity"), "sun_elevation_deg": sun.get("board_elevation_deg"),
                                   "sun_color_srgb8": sun.get("props", {}).get("light_color"), "sun_ue_yaw_deg": (sun.get("ue_rot_pitch_yaw_roll") or [0, 0, 0])[1],
                                   "sky_light_intensity": lv.get("sky_light", {}).get("intensity"), "sky_light_color_srgb8": lv.get("sky_light", {}).get("light_color"),
                                   "fog_density": lv.get("fog", {}).get("fog_density"), "fog_inscattering": lv.get("fog", {}).get("fog_inscattering_luminance"),
                                   "exposure_bias_ev": (lv.get("ppv") or {}).get("auto_exposure_bias"),
                                   "camera_color_grading": {k2: v for k2, v in (lv.get("camera_post_process_overrides") or {}).items() if k2.startswith(("color_", "film_", "bloom_intensity", "vignette"))},
                                   "cloud_sea_lit": lv["mpc"]["/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit"]["vectors"].get("CSeaLit", {}).get("now"),
                                   "cloud_sea_shade": lv["mpc"]["/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit"]["vectors"].get("CSeaShade", {}).get("now"),
                                   "light_clouds_amount": (lv["mpc"]["/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky"]["vectors"].get("CloudA", {}).get("now") or [None])[0]}
    json.dump(tl, open(EXP + "/sky/timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return tl


def excluded():
    cen = json.load(open(W + "/out/j1/census_full.json", encoding="utf-8"))
    sky = [a for a in cen["actors"] if any("SkySphere" in (c.get("mesh") or "") for c in a["comps"])]
    hidden = sum(1 for a in cen["actors"] if a["hidden"] and a["cls"] == "StaticMeshActor")
    rows = [
        {"what": "機体（Pawn）8・bot・弾・HUD", "why": "依頼の外（docs/98）", "instead": "—"},
        {"what": "空の球 SM_SkySphere（材 M_SimpleSkyDome）と空の層の球 SKYLB（材 M_CCK_halo_b_SKYLB・星と天の川の弧と地平の帯）", "why": "空は画で渡す",
         "instead": "sky/<時刻>/sky_*.exr（🔴 v01 は SKYLB を入れずに撮っていた = 夜の空がほぼ黒 → v01b で撮り直した）",
         "transform_ue": sky[0]["xf"] if sky else None, "mesh": "/Engine/EngineSky/SM_SkySphere 系"},
        {"what": "軽い雲の球（材 M_CC_SkyCloud・半径 29.5 km・中心 = 原点・C++ が雲の量 > 0 のとき置く）", "why": "空は画で渡す", "instead": "sky/<時刻>/clouds_*（朝・夕焼け）+ materials/graphs/M_CC_SkyCloud.json（HLSL）"},
        {"what": "大気（SkyAtmosphere）・空の光（SkyLight）・霧（ExponentialHeightFog）・後処理（PostProcessVolume）・太陽（DirectionalLight）", "why": "glTF に入らない（太陽は時刻で変わる）",
         "instead": "sky/<時刻>/look_values.json・sky/timeline.json・sky/sky_flow_samples.json"},
        {"what": "切り替えビットで隠れている部品 %d（前の版・仮の形）" % hidden, "why": "試合で見えていない", "instead": "—（数だけ記録）"},
        {"what": "可動橋の隠れた古い版 8（StaticMeshActor_6/7/10/11/80〜83）", "why": "どの姿でも隠れている", "instead": "—"},
        {"what": "戦闘の見えの破片 7・手続きの網 1（XGearCCCombatView・空）", "why": "試合の効果（見えない）", "instead": "—"},
        {"what": "PV 用の水と滝（xgear.CCPv 1 のときだけ置く）・PV の霧 MIST（M_CCK_halo_b_MIST・隠れている）・立体の雲 VolumetricCloud", "why": "試合では置かない・隠れている",
         "instead": "—（盤面の下の霧の板 3 枚 MISTSEA_0/1/2 は試合で見えている = v01b で scene/L11_mist に入れた。v01 では漏れていた）"},
        {"what": "材の動き（雲海の流れ・結晶の脈・縁の光の Fresnel・時刻で変わる MPC）", "why": "glTF の材は止まった値", "instead": "materials/materials.md・materials/graphs/"},
    ]
    json.dump({"note": "書き出しに入れなかった物と、その代わりの手", "rows": rows}, open(EXP + "/data/excluded.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rows


def check_md():
    c = json.load(open(EXP + "/check/check.json", encoding="utf-8"))
    L = ["# 突き合わせの表（依頼 6）", "",
         "- 読み手 = **trimesh 5.2.2**（作業の場所にだけ入れた・Blender も UE も使わない）と、自前の読み手（numpy・`gltf_post.py`）の 2 通り。",
         "- UE の数 = 試合の中で数えた「見える部品」（StaticMesh の部品 + ISM のインスタンス）と、その網の LOD0 の三角形（`data/placements_*.json` × UE の網の数）。",
         "- 大きさ = 世界の座標の最小と最大（m・UE の軸の並び X 東 / Y 南 / Z 上）。UE は部品の箱（回した箱の外接）の和・glTF は頂点の実際の範囲 = glTF が内側に少し小さいのが正しい。",
         "- L03 と L90 は GLOW_W（床の線 + コアの上の輪）を 30 m で分けた（L03 = 輪 1,480・L90 = 線 1,086 三角形）= UE の数からその分を引いてある。", "",
         "| 層 | UE 部品 | trimesh 部品 | 自前 部品 | UE 三角形 | trimesh 三角形 | 自前 三角形 | 一致 | UE の大きさ min〜max (m) | glTF の大きさ min〜max (m) | 作りの検査 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    ok_all = True
    for r in c["layers"]:
        u, t, o, s = r["ue"], r["trimesh"], r["own"], r["structure"]
        if u is None:
            same = "光 %d" % o["lights"]
            us = "—"
            ut = "—"
            ub = "—"
        else:
            same = "✅" if (u["parts"] == t["parts"] == o["parts"] and u["tris"] == t["tris"] == o["tris"]) else "🔴"
            ok_all &= same == "✅"
            us, ut = "{:,}".format(u["parts"]), "{:,}".format(u["tris"])
            ub = "%s〜%s" % (u["min_m"], u["max_m"])
        gb = "%s〜%s" % (o["min_m"], o["max_m"]) if o["min_m"] else "—"
        st = "誤り 0・.bin %d・絵 %d" % (s["buffers"], s["images"]) if not s["errors"] and not s["over_5MiB"] else "🔴 %s %s" % (s["errors"][:2], s["over_5MiB"][:2])
        L.append("| %s | %s | {:,} | {:,} | %s | {:,} | {:,} | %s | %s | %s | %s |".format(t["parts"], o["parts"], t["tris"], o["tris"]) % (r["layer"], us, ut, same, ub, gb, st))
    lm = c["landmarks_topdown_basecolor"]
    L += ["", "## 真上の目印（ゲームの真上の床の色 `topdown/top_basecolor_500m_*` の赤と青の拠点の重心）", "",
          "| 目印 | 画素 | 重心（盤面 m） | 配置ファイル（盤面 m） |", "|---|---|---|---|",
          "| 赤の拠点（B・北） | %d | %s | (0, +196) |" % (lm["red_base_B"]["pixels"], lm["red_base_B"]["centroid_board_m"]),
          "| 青の拠点（A・南） | %d | %s | (0, −196) |" % (lm["blue_base_A"]["pixels"], lm["blue_base_A"]["centroid_board_m"]),
          "", "→ 画の上 = 北・縮尺 = 500 m / 画の幅（0.12 m / 画素）が合っている（差 1〜3 m = 色の切り出しの幅）。", "",
          "## 並べた図", "", "`compare_topdown.png` = 左: glTF（L09 雲海・L01 盤面・L02 ハロー・L03 結晶・L04/L05 橋・L07 縁・L90 印）を真上から描いた画（三角形 {:,}・PIL・高さの順）/ 右: ゲームの真上の画（同じ 500 m 四方）。"
          "形と置き場は一致・色は描き方が違う（左は材の平らな色だけ）。".format(c["top_render_tris"]), ""]
    open(EXP + "/check/check_table.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    return ok_all


def manifest():
    rows = []
    tot = 0
    for root, ds, fs in os.walk(EXP):
        for f in sorted(fs):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, EXP).replace("\\", "/")
            if rel == "MANIFEST.json":
                continue
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            s = os.path.getsize(p)
            tot += s
            rows.append({"path": rel, "bytes": s, "sha256": h})
    rows.sort(key=lambda r: r["path"])
    json.dump({"version": "v01", "files": len(rows), "bytes": tot, "max_file_bytes": max(r["bytes"] for r in rows), "limit_bytes": 5 * 1024 * 1024, "rows": rows},
              open(EXP + "/MANIFEST.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return len(rows), tot, max(r["bytes"] for r in rows)


if __name__ == "__main__":
    print("光", lights())
    tl = timeline()
    print("時間割", [(k, v["sun_lux"], v["sun_elevation_deg"], v["exposure_bias_ev"]) for k, v in tl["per_key_values"].items()])
    print("入れない物", len(excluded()))
    print("突き合わせ 全部一致", check_md())
    if "--manifest" in os.sys.argv:
        print("MANIFEST", manifest())
