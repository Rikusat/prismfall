# -*- coding: utf-8 -*-
"""build_materials.py — 材の表（materials/materials.json・materials.md）と材の作りの写し（materials/graphs/）。UE なし。
入力: out/j3（材の作りのたどり・使う絵）・out/j4（時刻ごとの MPC）・data/cc_halo_b.build.json（設計の狙いの色）・枝の scene/*.gltf（glTF に入った値）"""
import glob
import json
import os
import shutil

W = "C:/xgear_tools/map3d"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
EXP = REPO + "/export/map3d/v01"
DST = EXP + "/materials"
os.makedirs(DST + "/graphs", exist_ok=True)
idx = json.load(open(W + "/out/j3/materials_index.json", encoding="utf-8"))
tmap = json.load(open(W + "/out/j3/textures_map.json", encoding="utf-8"))["textures"]
build = json.load(open(REPO + "/data/cc_halo_b.build.json", encoding="utf-8"))
KEYS = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
mpc_t = {}
for k in KEYS:
    lv = json.load(open(W + "/out/j4/%s/look_values.json" % k, encoding="utf-8"))
    flat = {}
    for p, d in lv["mpc"].items():
        coll = p.split(".")[-1]
        for n, v in d["scalars"].items():
            flat["%s.%s" % (coll, n)] = v["now"]
        for n, v in d["vectors"].items():
            flat["%s.%s" % (coll, n)] = v["now"]
    mpc_t[k] = flat
gltf_mats = {}
for g in glob.glob(EXP + "/scene/*/*.gltf"):
    lay = os.path.basename(os.path.dirname(g))
    j = json.load(open(g, encoding="utf-8"))
    for m in j.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        e = gltf_mats.setdefault(m["name"], {"layers": [], "props": None})
        e["layers"].append(lay)
        if e["props"] is None:
            ext = m.get("extensions", {})
            e["props"] = {"baseColor": "絵（焼いた物）" if "baseColorTexture" in pbr else pbr.get("baseColorFactor"),
                          "metallic_roughness": "絵" if "metallicRoughnessTexture" in pbr else [pbr.get("metallicFactor"), pbr.get("roughnessFactor")],
                          "normal": "絵" if "normalTexture" in m else None, "emissive": "絵（焼いた物）" if "emissiveTexture" in m else m.get("emissiveFactor"),
                          "emissive_strength": ext.get("KHR_materials_emissive_strength", {}).get("emissiveStrength"),
                          "unlit": "KHR_materials_unlit" in ext, "alpha": m.get("alphaMode", "OPAQUE")}


def family(name, s):
    n = name
    if "SkyCloud" in n or "SkyDome" in n or n.endswith("_SKYLB"):
        return "sky"
    if "MISTSEA" in n:
        return "mist"
    if "CLOUD_SEA" in n:
        return "cloudsea"
    if any(k in n for k in ("CRYSTAL2", "CORE2", "SUBTREE")):
        return "crystal"
    if any(k in n for k in ("GLOW_", "_ZONE", "_MARK", "ISL_")) or n.endswith("_ZONE") or n.endswith("_MARK") or n.endswith("_MARK2"):
        return "glow"
    if any(k in n for k in ("ARENA_LB", "PLAZA_LB", "ROAD_LB", "BASE_A_LB", "BASE_B_LB", "LEAF_FLS", "LEAF_FLR")):
        return "floor"
    if n.endswith("_LBS"):
        return "stone"
    if "_A_CC_" in n:
        return "asset"
    return "flat"


FAM = {
    "asset": ("資産の材（3D AI Studio の部品）", "△",
              "元の色の絵 × 色味（定数）に、上を向いた面ほど『上の色』（定数・MPC の LBDust などで量）へ寄せる。縁は Fresnel で淡く光る（× EmisK）。粗さ・金属は定数か ORM。"
              "glTF = 色を平らな板に焼いた絵（1024²・上の色の寄せは板の向きで一様に入る）+ 元の法線の絵（2048²）+ 定数の粗さ。"
              "元の色の絵と ORM は materials/textures/（2048²）。Blender で組むなら: 色の絵 × 色味 → 法線 Z で上の色へ混ぜる（graphs の式の値）→ 縁の光は Layer Weight（Fresnel）× 藤色 × EmisK。"),
    "floor": ("床（盤面の床・拠点・橋の葉の道）", "×",
              "HLSL『LBFloor』= コアを中心にした同心の帯の石板（帯の幅 BandM・板の長さ SlabM・目地 JointM）+ 大中小の斑（7 m・2.7 m・0.45 m・0.11 m）+ 目地の際の汚れ・板の中央の摩耗 + 水たまり（LBPuddleThr）。"
              "位置（世界の座標）で描くので、glTF の焼いた絵は平均の色とすじだけ。"
              "代わり = topdown/top_basecolor_500m_r*_c*.png（真上から撮った床の色・0.12 m/画素）を真上から貼る（topdown/tiles.json の四角）。近くの画は graphs の HLSL で組み直す。"),
    "stone": ("石（縁の崖・橋脚）", "×",
              "HLSL『LBStone』= 世界の座標で描く石積み（色は定数・斑）。glTF の焼いた絵は平均の色。Blender なら Box 投影のノイズで近い見えになる。"),
    "crystal": ("結晶（フィールドの群生 CRYSTAL2・コアの群れ CORE2・中州の樹 SUBTREE）", "×",
                "HLSL『GemSolve』= 1 本ずつの凸の多面体を画素ごとに解き、屈折したように見える偽の透け（不透明のまま）。結晶ごとの位置と表の行を UV0・UV1 に入れ、表の絵 CRYSTAB（materials/textures/CRYSTAB.png）を引く。"
                "色は MPC の GemLo/GemLo2/GemLo3/GemHi・太陽の向き GemSunDir と色 GemSunCol（時刻ごと = 下の表）。コアと樹は GlowMix で内側の光が脈打つ（試合の状態の色 = 中立は白）。"
                "glTF の焼いた発光の絵は使えない（UV が結晶の番号）。Blender なら: Principled の透過 0.6〜0.9・IOR 1.5・色 = 白〜藤色（GemHi・GemLo）・弱い発光（白 × EmisK）で近い見え。"),
    "glow": ("光の線と印（コアの上の輪・床の線・区画・中州の印）", "○",
             "発光 = 定数の色 × EmisK（× 線は LBLineK）。glTF の発光の値と強さ（KHR_materials_emissive_strength）に入っている。時刻で EmisK が変わる（下の表）。"
             "コアの上の白い輪（L03 の GLOW_W）は世界の側・ほかは試合の印（L90）。"),
    "cloudsea": ("雲海", "×",
                 "光を受けない材（unlit）。HLSL『CSea』= 世界の XY で 2 段の値の雑音（大きさ 260 m × CSeaA.x）を時間で流す（CSeaA.z m/秒）。"
                 "明るい側の色 CSeaLit と暗い側の色 CSeaShade の間を、太陽の側へずらした雑音との差（陰影）で混ぜる（時刻ごと = 下の表）。"
                 "glTF の焼いた絵は板の上の 1 こま。Blender なら: Emission（または Background）に Noise Texture（Object/Generated 座標・大きさ 260 m）→ ColorRamp（CSeaShade → CSeaLit）。"),
    "flat": ("定数の材（金属・縁石・飾り）", "○", "定数の色・粗さ・金属（縁が Fresnel で淡く光る物あり）。glTF でほぼそのまま。"),
    "sky": ("空（空の球・空の層の球 SKYLB・軽い雲の球）", "—", "glTF に入れない。sky/ の全周の画（HDR）で渡す。軽い雲 = HLSL『CCSkyCloud』（MPC_XGearCCSky の CloudA/B/C・CloudLit・CloudShade）。"
            "空の層の球 SKYLB（半径 300 m × 倍率 60000 = 中心 = 原点の大きな球・半透明）= HLSL『LBSky』= 星・天の川の弧・地平の帯・巻雲（MPC の LBSkyK・LBStarK・LBCirrus・NgA/NgB）。"
            "🔴 v01 の全周の画は SKYLB を入れずに撮っていた（夜の空がほぼ黒）→ v01b で撮り直した。"),
    "mist": ("霧の層（盤面の下の霧の板 3 枚 MISTSEA_0/1/2）", "×",
             "光を受けない半透明の板（464 m 四方・高さ −9.3 / −8.7 / −8.1 m）。HLSL『CSea』（雲海と同じ式）を板ごとの定数（大きさ・濃さ）で使う = 世界の XY の値の雑音を時間で流し、CSeaLit と CSeaShade の間で混ぜ、不透明を雑音と縁の減衰で決める。"
             "glTF（L11_mist）の焼いた絵は 1 こまで、MISTSEA_2 は色の値だけ（不透明 0）。Blender なら: 雲海と同じ組み方（Noise → ColorRamp）を Emission + Transparent の Mix で、板の中心から外へ不透明を落とす。"),
}


def short_tex(paths):
    out = []
    for p in paths:
        if not p or p.startswith("ERR"):
            continue
        t = tmap.get(p, {})
        out.append({"ue_path": p, "file": t.get("file"), "kind": t.get("kind"), "note": t.get("note")})
    return out


rows = []
for p, r in sorted(idx["materials"].items(), key=lambda x: x[1]["name"]):
    name = r["name"]
    s = r["summary"]
    fam = family(name, s)
    gsrc = W + "/out/j3/graphs/%s.json" % name
    shutil.copy2(gsrc, DST + "/graphs/%s.json" % name)
    asset = None
    if "_A_CC_" in name:
        a = name.split("_A_", 1)[1]
        a = a[:-3] if a.endswith("_LA") else a
        asset = build.get("asset_mats", {}).get(a)
    cls_vals = None
    for c in sorted(build.get("classes", {}), key=len, reverse=True):
        if name.endswith("_" + c) or name.endswith("_%s_LB" % c) or name.endswith("_%s_LA" % c) or name.endswith("_%s_LBS" % c):
            cls_vals = {k: build["classes"][c].get(k) for k in ("base", "rough", "metal", "emis", "ek")}
            break
    mpcs = s.get("mpc") or []
    rows.append({
        "name": name, "ue_path": p, "family": fam, "family_ja": FAM[fam][0], "gltf_fidelity": FAM[fam][1],
        "layers": r["layers"], "blend": str(r["info"].get("blend", "")).split(".")[-1].split(":")[0],
        "parent": r["info"].get("parent"), "base_material": r["info"].get("base"),
        "instance_values": {k: r["info"][k] for k in ("scalars", "vectors", "textures") if k in r["info"]},
        "design_target": asset or cls_vals,
        "const_colors_in_graph": s.get("const_colors"), "params_in_graph": s.get("params"),
        "mpc_refs": mpcs, "mpc_values_by_time": {k: {m: mpc_t[k].get(m) for m in mpcs} for k in KEYS} if mpcs else None,
        "hlsl": [h["desc"] for h in s.get("hlsl", [])], "depends_on": s.get("depends"),
        "textures": short_tex(r["used_textures"]), "gltf": gltf_mats.get(name),
        "graph_file": "materials/graphs/%s.json" % name,
    })
j9 = json.load(open(W + "/out/j9/materials_j9.json", encoding="utf-8"))
for p, r in sorted(j9["materials"].items(), key=lambda x: x[1]["name"]):
    name = r["name"]
    s9 = r["summary"]
    fam = family(name, s9)
    shutil.copy2(W + "/out/j9/graphs/%s.json" % name, DST + "/graphs/%s.json" % name)
    mpcs = s9.get("mpc") or []
    rows.append({
        "name": name, "ue_path": p, "family": fam, "family_ja": FAM[fam][0], "gltf_fidelity": FAM[fam][1],
        "layers": ["L11_mist"] if fam == "mist" else [], "blend": str(r["info"].get("blend", "")).split(".")[-1].split(":")[0],
        "parent": r["info"].get("parent"), "base_material": r["info"].get("base"), "instance_values": {},
        "design_target": None, "const_colors_in_graph": s9.get("const_colors"), "params_in_graph": s9.get("params"),
        "mpc_refs": mpcs, "mpc_values_by_time": {k: {m: mpc_t[k].get(m) for m in mpcs} for k in KEYS} if mpcs else None,
        "hlsl": [h["desc"] for h in s9.get("hlsl", [])], "depends_on": s9.get("depends"),
        "textures": [], "gltf": gltf_mats.get(name), "graph_file": "materials/graphs/%s.json" % name, "added": "v01b",
    })
rows.sort(key=lambda r: r["name"])
json.dump({"note": "材の表（docs/98・依頼 2）。family = 作りの族・gltf_fidelity = ○ glTF で足りる / △ 近い（少し足す）/ × glTF では落ちる（作りで組み直す）。"
                   "mpc_values_by_time = 試合の時刻ごとの MPC の値（色は線形）。graph_file = UE の材の作りの全部（ノード・定数・HLSL）",
           "families": {k: {"name": v[0], "gltf_fidelity": v[1], "how": v[2]} for k, v in FAM.items()}, "materials": rows},
          open(DST + "/materials.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---- md
def f3(v):
    return "(" + ", ".join("%.3g" % x for x in v[:3]) + ")" if isinstance(v, list) else str(v)


L = ["# 材の表（ハローベイスン v01）", "",
     "- 全部の材 %d 個の数 = `materials.json`・作りの全部（ノード・定数・HLSL）= `graphs/<材>.json`・元の絵 = `textures/`。" % len(rows),
     "- 読み方: **○** glTF で足りる / **△** 近い（少し足す）/ **×** glTF では落ちる（下の作りで組み直す）。glTF の材は UE の書き出しの「Simple」（材を平らな板に焼いた絵）。",
     "- 色はすべて線形（sRGB の 8 ビットではない）。発光の強さは UE の数（露出 −0.75〜−1.97 EV のもとでの値）。", ""]
L += ["## 1. 族ごとの作りと、Blender での組み直し方", ""]
cnt = {}
for r in rows:
    cnt[r["family"]] = cnt.get(r["family"], 0) + 1
for k, (nm, fid, how) in FAM.items():
    L += ["### %s %s（%d 個）" % (fid, nm, cnt.get(k, 0)), "", how, ""]
L += ["## 2. 時刻ごとの MPC の値（材が読む共通の値・試合の時刻 0:00 朝 / 1:30 昼 / 3:00 夕焼け / 5:00 夜）", "",
      "| 値 | 何に効く | 朝 | 昼 | 夕焼け | 夜 |", "|---|---|---|---|---|---|"]
WHAT = {"MPC_XGearCCKit.EmisK": "全部の発光の倍率", "MPC_XGearCCKit.LBLineK": "光の線の倍率", "MPC_XGearCCKit.CSeaLit": "雲海の明るい側の色",
        "MPC_XGearCCKit.CSeaShade": "雲海の暗い側の色", "MPC_XGearCCKit.CSeaA": "雲海 (大きさ, 陰影, 流れ m/秒, むら)", "MPC_XGearCCKit.GemHi": "結晶の明るい色",
        "MPC_XGearCCKit.GemLo": "結晶の暗い色", "MPC_XGearCCKit.GemSunCol": "結晶が読む太陽の色", "MPC_XGearCCKit.GemSunDir": "結晶が読む太陽の向き",
        "MPC_XGearCCKit.NgA": "夜の値 A", "MPC_XGearCCKit.NgB": "夜の値 B", "MPC_XGearCCKit.NgC": "夜の値 C（ランタンの灯）", "MPC_XGearCCKit.LBDust": "資産の上の色の量",
        "MPC_XGearCCKit.GlowMix": "コアと樹の内側の光", "MPC_XGearCCSky.CloudA": "軽い雲 (量, 細かさ, 縁, 不透明)", "MPC_XGearCCSky.CloudLit": "軽い雲の明るい色",
        "MPC_XGearCCSky.CloudShade": "軽い雲の暗い色", "MPC_XGearCCKit.LBSkyK": "空の層 SKYLB の濃さ", "MPC_XGearCCKit.LBStarK": "星の明るさ",
        "MPC_XGearCCKit.LBCirrus": "巻雲の量"}
for m, what in WHAT.items():
    vals = [mpc_t[k].get(m) for k in KEYS]
    L.append("| `%s` | %s | %s |" % (m.split(".")[-1], what, " | ".join(f3(v) if v is not None else "—" for v in vals)))
L += ["", "全部の MPC の値（25 点・15 秒ごと）= `../sky/sky_flow_samples.json` の `mpc_now`。", ""]
L += ["## 3. 材の一覧", "", "| 材 | 族 | glTF | 層 | 作りの要（HLSL・MPC・依存）| 元の絵 |", "|---|---|---|---|---|---|"]
for r in rows:
    tex = ", ".join(sorted(set((t["file"] or "—").split("/")[-1] for t in r["textures"]))) or "—"
    key = "; ".join(x for x in [",".join(r["hlsl"]) if r["hlsl"] else "", ",".join(m.split(".")[-1] for m in r["mpc_refs"]) if r["mpc_refs"] else "",
                                 ",".join(r["depends_on"] or [])] if x)
    L.append("| `%s` | %s | %s | %s | %s | %s |" % (r["name"], r["family_ja"].split("（")[0], r["gltf_fidelity"], ",".join(r["layers"]), key or "定数", tex))
open(DST + "/materials.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("材 %d・族 %s・md %d 行" % (len(rows), cnt, len(L)))
print("materials.json", os.path.getsize(DST + "/materials.json"), "graphs", len(os.listdir(DST + "/graphs")), "最大", max(os.path.getsize(f) for f in glob.glob(DST + "/graphs/*.json")))
