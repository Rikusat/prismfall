# -*- coding: utf-8 -*-
"""C-4H 段 8（資産の役）: 機体 5 体を読むだけで測る（書かない・conform しない）。
   対象 = gears/ の原本（付け替えの前の名前で読む）:
     DEFENDER_NEW.glb（→ 新しい DEFENDER_01）・SUPPORT_01.glb・DEFENDER_01.glb（→ JAMMER_01）・ASSAULT_01.glb・OPERATOR_01.glb（比べる 2 機）
   道具 = tools/cc_gear_intake.py の measure()（機首の推定 = 細く低い側）+ tools/cc_kit_intake.py の measure()（寸法・接地・原点・材）。どちらも読むだけ。
   + sha256（付け替えの証人）・glTF の asset（生成元）・材の発光の係数 / 発光の画像 / 拡張・画像の寸法。
   py -3 -B -X utf8 measure8.py > measure8.txt   （measure8.json も書く）"""
import hashlib
import io
import json
import os
import sys

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_intake as KI  # noqa: E402
import cc_gear_intake as GI  # noqa: E402
from PIL import Image  # noqa: E402

# (原本のファイル名, 付け替えの後の名前, 役)
GEARS = [("DEFENDER_NEW", "DEFENDER_01", "新しいディフェンダー"), ("SUPPORT_01", "SUPPORT_01", "サポート"),
         ("DEFENDER_01", "JAMMER_01", "ジャマー（前のディフェンダー）"), ("ASSAULT_01", "ASSAULT_01", "アサルト（比べる）"),
         ("OPERATOR_01", "OPERATOR_01", "オペレーター（比べる）")]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def images(js, bn):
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
    return out, slot


res = {}
print("=== 機体 5 体（原本 = assets/ai_models/core_conquest/gears・読むだけ）===")
for raw, after, role in GEARS:
    p = os.path.join(GI.RAW_DIR, raw + ".glb")
    st = os.stat(p)
    mg = GI.measure(p)
    mk = KI.measure(p, "gears")
    js, bn, _ = KI.read_glb(p)
    ims, slot = images(js, bn)
    e = mk["ext"]
    s = sha(p)
    r = {"raw": raw, "after": after, "role": role, "sha256": s, "bytes": st.st_size, "nlink": st.st_nlink, "mtime": st.st_mtime,
         "asset": js.get("asset", {}), "extensionsUsed": js.get("extensionsUsed", []), "gear": mg,
         "kit": {k: v for k, v in mk.items() if k not in ("imgs",)}, "images": ims, "slots": slot,
         "nodes": [{k: v for k, v in nd.items() if k in ("name", "mesh", "matrix", "translation", "rotation", "scale", "children")} for nd in js.get("nodes", [])],
         "materials_raw": js.get("materials", [])}
    res[raw] = r
    print("\n%s.glb（→ %s.glb・%s）" % (raw, after, role))
    print("   sha256 %s ｜ %d B（%.2f MB）・ハードリンク %d ｜ 生成元 asset = %s ｜ extensionsUsed %s" % (
        s, st.st_size, st.st_size / 1e6, st.st_nlink, json.dumps(js.get("asset", {}), ensure_ascii=False), js.get("extensionsUsed", [])))
    print("   三角形 %d・頂点 %d・メッシュ %d・材 %d・画像 %d・スキン %d・アニメ %d・ノード %d" % (
        mk["tris"], mk["verts"], mk["meshes"], len(mk["mats"]), len(ims), mk["skins"], mk["anims"], len(js.get("nodes", []))))
    print("   外形（glTF の軸ごと）X %.4f・Y(高) %.4f・Z %.4f ｜ 最長 %.4f ｜ X/Y %.3f・Z/Y %.3f・X/Z %.3f" % (
        e[0], e[1], e[2], max(e), e[0] / e[1], e[2] / e[1], e[0] / e[2]))
    print("   cc_gear_intake の推定: 鏡映の一致率 面X=0 %.3f・面Z=0 %.3f → 長手 %s ｜ 端 15%%: −側 幅 %.3f × 高 %.3f ｜ +側 幅 %.3f × 高 %.3f → 機首 %s（両端の断面の比 %.2f 倍%s）→ 回転 Y %+.0f°" % (
        mg["sym_x"], mg["sym_z"], mg["long"], mg["end_minus"][0], mg["end_minus"][1], mg["end_plus"][0], mg["end_plus"][1], mg["nose"], mg["end_ratio"],
        "" if mg["end_ratio"] >= 4.0 else " = 🔴 差が小さい", GI.ROT[mg["nose"]]))
    o = mk["origin"]
    print("   原点（底の中心から）X %+.4f・Y %+.4f・Z %+.4f ｜ 底 Y %.4f ｜ 底 2%% の点 %d・X %.3f × Z %.3f・傾き %s" % (
        o["dx"], o["dy"], o["dz"], mg["bottom_y"], mk["bottom_n"], mk["bottom_x"], mk["bottom_z"], ("%.2f°" % mk["bottom_tilt"]) if mk["bottom_tilt"] is not None else "-"))
    for mt in mk["mats"]:
        print("   材 %s ｜ 基本色の係数 %s・金属 %s・粗さ %s・発光の係数 %s ｜ 画像 %s ｜ %s・両面 %s" % (
            mt["name"], mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"], mt["double"]))
    for m in js.get("materials", []):
        if m.get("extensions"):
            print("   材の拡張 %s" % json.dumps(m["extensions"], ensure_ascii=False))
    for im in ims:
        print("   画像 %d %s %d B %s %s %s" % (im["i"], im["mime"], im["bytes"], im["wh"], im["mode"], im["name"]))
    print("   画像の割り当て %s ｜ ノード %s" % (json.dumps(slot), json.dumps(r["nodes"], ensure_ascii=False)))

json.dump(res, io.open(os.path.join(HERE, "measure8.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\n書いた: %s" % os.path.join(HERE, "measure8.json"))
