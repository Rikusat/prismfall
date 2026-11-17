# -*- coding: utf-8 -*-
"""C-4H 段 4（資産の役）: 置かれた 10 体（OPERATOR_01 + 可動橋の部品 9）を読むだけで測る。書かない（conform しない）。
   橋 = tools/cc_kit_intake.py の measure()（受け入れの道具そのもの）+ 比・画像の画素の大きさ・材の発光。
   機体 = tools/cc_gear_intake.py の measure()（機首の推定 = 細く低い側）+ 同じ物差しの寸法・接地・原点。
   出力 = 標準出力（measure10.txt へ）と measure10.json。"""
import io, json, os, struct, sys
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_intake as KI  # noqa: E402
import cc_gear_intake as GI  # noqa: E402
from PIL import Image  # noqa: E402

BRIDGE = ["CC_TB_TOWER_01", "CC_TB_LIFTBEAM_01", "CC_TB_COUNTERWEIGHT_01", "CC_TB_RIB_01", "CC_TB_WINCH_01",
          "CC_TB_SADDLE_01", "CC_TB_BUFFER_01", "CC_TB_BAR_01", "CC_TB_HATCH_COLLAR_01"]
GEARS = ["OPERATOR_01", "ASSAULT_01", "DEFENDER_01"]


def images(path):
    js, bn, _ = KI.read_glb(path)
    out = []
    for k, im in enumerate(js.get("images", [])):
        bv = js["bufferViews"][im["bufferView"]]
        raw = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        try:
            I = Image.open(io.BytesIO(raw))
            wh, mode = I.size, I.mode
        except Exception as e:  # noqa: BLE001
            wh, mode = None, "?%r" % e
        out.append({"i": k, "mime": im.get("mimeType"), "bytes": bv["byteLength"], "wh": wh, "mode": mode, "name": im.get("name", "")})
    # which image feeds which material slot
    slot = {}
    for mi, m in enumerate(js.get("materials", [])):
        pbr = m.get("pbrMetallicRoughness", {})
        for nm, ref in (("base", pbr.get("baseColorTexture")), ("mr", pbr.get("metallicRoughnessTexture")),
                        ("normal", m.get("normalTexture")), ("occl", m.get("occlusionTexture")), ("emis", m.get("emissiveTexture"))):
            if ref is not None:
                src = js["textures"][ref["index"]].get("source")
                ext = js["textures"][ref["index"]].get("extensions", {})
                if src is None and ext:
                    src = list(ext.values())[0].get("source")
                slot.setdefault(mi, {})[nm] = src
        if m.get("extensions"):
            slot.setdefault(mi, {})["ext"] = m["extensions"]
    return out, slot, js


res = {}
print("=== 可動橋の部品 9（tools/cc_kit_intake.measure・群 bridge）===")
for key in BRIDGE:
    p = os.path.join(KI.RAW_ROOT, "bridge", key + ".glb")
    m = KI.measure(p, "bridge")
    ims, slot, js = images(p)
    e = m["ext"]
    lng, sht = max(e[0], e[2]), min(e[0], e[2])
    res[key] = dict(m, images=ims, slots=slot, exts_used=js.get("extensionsUsed", []))
    print("%s | %.2fMB tris %d verts %d mesh %d mat %d img %d skin %d anim %d | extensionsUsed %s" % (
        key, m["size"] / 1e6, m["tris"], m["verts"], m["meshes"], len(m["mats"]), len(m["imgs"]), m["skins"], m["anims"], js.get("extensionsUsed", [])))
    print("   ext X %.4f Y(up) %.4f Z %.4f | long %s | long/H %.3f short/H %.3f long/short %.3f | footprint axis %+.1f elong %.2f" % (
        e[0], e[1], e[2], m["long_ax"], lng / e[1], sht / e[1], lng / sht, m["axis_deg"], m["elong"]))
    o = m["origin"]
    print("   origin from bottom-centre X %+.4f Y %+.4f Z %+.4f (cc_kit_intake stops if |X| or |Z| > 1%% of max ext = %.4f) | bottom2%% pts %d X %.3f Z %.3f (%.0f%% x %.0f%%) tilt %s" % (
        o["dx"], o["dy"], o["dz"], 0.01 * max(e), m["bottom_n"], m["bottom_x"], m["bottom_z"], 100 * m["bottom_x"] / e[0], 100 * m["bottom_z"] / e[2],
        ("%.2f" % m["bottom_tilt"]) if m["bottom_tilt"] is not None else "-"))
    for mt in m["mats"]:
        print("   mat %s base %s metal %s rough %s emis %s tex %s %s double %s" % (mt["name"], mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"], mt["double"]))
    for im in ims:
        print("   img %d %s %d B %s %s" % (im["i"], im["mime"], im["bytes"], im["wh"], im["mode"]))
    print("   slots %s | node0 %s" % (json.dumps(slot), json.dumps(m["node0"])))

print()
print("=== 機体（tools/cc_gear_intake.measure = 機首の推定・tools/cc_kit_intake.measure = 寸法・接地・原点）===")
for g in GEARS:
    p = os.path.join(GI.RAW_DIR, g + ".glb")
    mg = GI.measure(p)
    mk = KI.measure(p, "gears")
    ims, slot, js = images(p)
    e = mk["ext"]
    res[g] = {"gear": mg, "kit": dict(mk, images=ims, slots=slot, exts_used=js.get("extensionsUsed", []))}
    print("%s | %.2fMB tris %d verts %d mesh %d mat %d img %d skin %d anim %d | extensionsUsed %s" % (
        g, mk["size"] / 1e6, mk["tris"], mk["verts"], mk["meshes"], len(mk["mats"]), len(mk["imgs"]), mk["skins"], mk["anims"], js.get("extensionsUsed", [])))
    print("   ext X %.4f Y(up) %.4f Z %.4f | max %.4f | X/Y %.3f Z/Y %.3f" % (e[0], e[1], e[2], max(e), e[0] / e[1], e[2] / e[1]))
    print("   cc_gear_intake: sym X=0 %.3f Z=0 %.3f -> long %s | end15%% minus w %.3f h %.3f | plus w %.3f h %.3f -> nose %s (ratio %.2f) -> rot Y %+.0f" % (
        mg["sym_x"], mg["sym_z"], mg["long"], mg["end_minus"][0], mg["end_minus"][1], mg["end_plus"][0], mg["end_plus"][1], mg["nose"], mg["end_ratio"], GI.ROT[mg["nose"]]))
    o = mk["origin"]
    print("   origin from bottom-centre X %+.4f Y %+.4f Z %+.4f | bottom2%% pts %d X %.3f Z %.3f tilt %s" % (
        o["dx"], o["dy"], o["dz"], mk["bottom_n"], mk["bottom_x"], mk["bottom_z"], ("%.2f" % mk["bottom_tilt"]) if mk["bottom_tilt"] is not None else "-"))
    for mt in mk["mats"]:
        print("   mat %s base %s metal %s rough %s emis %s tex %s %s double %s" % (mt["name"], mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"], mt["double"]))
    for im in ims:
        print("   img %d %s %d B %s %s" % (im["i"], im["mime"], im["bytes"], im["wh"], im["mode"]))
    print("   slots %s | node0 %s" % (json.dumps(slot), json.dumps(mk["node0"])))

json.dump(res, io.open(os.path.join(HERE, "measure10.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
