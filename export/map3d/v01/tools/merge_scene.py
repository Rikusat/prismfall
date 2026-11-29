# -*- coding: utf-8 -*-
"""merge_scene.py — 層の glTF を 1 つの索引（scene_all.gltf）に束ねる。.bin と PNG は層のフォルダの物をそのまま指す（二重に持たない）。
層ごとに 1 つの節（名前 = 層の名前）を作り、その子に層の根の節を入れる = Blender で層ごとに隠せる。"""
import json
import os
import sys

EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01/scene"


def merge(layers, out_name):
    M = {"asset": {"version": "2.0", "generator": "X-GEAR map3d merge_scene.py（層の glTF の束）",
                   "extras": {"map3d": "X-GEAR ハローベイスン v01・層 %s を束ねた索引。.bin と PNG は層のフォルダの物を指す" % ", ".join(layers)}},
         "scene": 0, "scenes": [{"name": out_name, "nodes": []}], "nodes": [], "meshes": [], "materials": [], "textures": [], "images": [],
         "samplers": [], "accessors": [], "bufferViews": [], "buffers": [], "extensionsUsed": []}
    lights = []
    for lay in layers:
        g = json.load(open("%s/%s/%s.gltf" % (EXP, lay, lay), encoding="utf-8"))
        off = {k: len(M[k]) for k in ("nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews", "buffers")}
        loff = len(lights)
        for b in g.get("buffers", []):
            M["buffers"].append({"uri": "%s/%s" % (lay, b["uri"]), "byteLength": b["byteLength"]})
        for bv in g.get("bufferViews", []):
            bv = dict(bv)
            bv["buffer"] += off["buffers"]
            M["bufferViews"].append(bv)
        for a in g.get("accessors", []):
            a = dict(a)
            if "bufferView" in a:
                a["bufferView"] += off["bufferViews"]
            M["accessors"].append(a)
        for im in g.get("images", []):
            im = dict(im)
            if "uri" in im:
                im["uri"] = "%s/%s" % (lay, im["uri"])
            if "bufferView" in im:
                im["bufferView"] += off["bufferViews"]
            M["images"].append(im)
        M["samplers"] += g.get("samplers", [])
        for t in g.get("textures", []):
            t = dict(t)
            if "source" in t:
                t["source"] += off["images"]
            if "sampler" in t:
                t["sampler"] += off["samplers"]
            M["textures"].append(t)

        def fix_tex(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if k.endswith("Texture") and isinstance(v, dict) and "index" in v:
                        v = dict(v)
                        v["index"] += off["textures"]
                        o[k] = v
                    else:
                        fix_tex(v)
            elif isinstance(o, list):
                for x in o:
                    fix_tex(x)
        for m in g.get("materials", []):
            m = json.loads(json.dumps(m))
            fix_tex(m)
            M["materials"].append(m)
        for me in g.get("meshes", []):
            me = json.loads(json.dumps(me))
            for p in me["primitives"]:
                p["attributes"] = {k: v + off["accessors"] for k, v in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] += off["accessors"]
                if "material" in p:
                    p["material"] += off["materials"]
                if "targets" in p:
                    p["targets"] = [{k: v + off["accessors"] for k, v in t.items()} for t in p["targets"]]
            M["meshes"].append(me)
        lights += g.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
        for nd in g.get("nodes", []):
            nd = json.loads(json.dumps(nd))
            if "mesh" in nd:
                nd["mesh"] += off["meshes"]
            if "children" in nd:
                nd["children"] = [c + off["nodes"] for c in nd["children"]]
            kl = nd.get("extensions", {}).get("KHR_lights_punctual")
            if kl is not None:
                kl["light"] += loff
            M["nodes"].append(nd)
        roots = [r + off["nodes"] for r in g["scenes"][g.get("scene", 0)]["nodes"]]
        M["nodes"].append({"name": lay, "children": roots})
        M["scenes"][0]["nodes"].append(len(M["nodes"]) - 1)
        for e in g.get("extensionsUsed", []):
            if e not in M["extensionsUsed"]:
                M["extensionsUsed"].append(e)
    if lights:
        M["extensions"] = {"KHR_lights_punctual": {"lights": lights}}
    for k in [k for k, v in M.items() if v == []]:
        del M[k]
    p = "%s/%s.gltf" % (EXP, out_name)
    json.dump(M, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return p, os.path.getsize(p)


if __name__ == "__main__":
    print(merge(["L01_ground", "L02_halo", "L03_crystals", "L04_bridges_static", "L05_bridges_standing", "L07_rim", "L08_far", "L09_cloudsea", "L10_lights", "L11_mist"], "scene_all"))
