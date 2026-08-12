"""
PRISMFALL A-1 — 36形状 glTF バッチ書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_blades.py

前提: tools/gn_blade.py を先に実行して GN_Blade_Parametric がある状態。
出力: assets/blades/BLADE_L{n}_T{n}_F{n}.glb   （docs/05 §3 準拠）

  ファイル名 = オブジェクト名 = manifest キー = DataTable キー を完全一致させる。

書き出しは1形状ずつ「生成 → 選択 → export → 破棄」で回す。
シーンに36体を並べないので .blend が太らない。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "blades")
TREE = "GN_Blade_Parametric"

L = {"L1": 0.20, "L2": 0.30, "L3": 0.40, "L4": 0.55}   # v0.8.1 再較正
T = {"T1": 0.02, "T2": 0.04, "T3": 0.06}
F = {"F1": 4, "F2": 6, "F3": 8}
W_ROOT_RATIO = 0.45
SHOULDER_POS = 0.35
SHOULDER_WIDTH = 1.30
TAPER_EXP = 0.75
SEGMENTS = 10

os.makedirs(OUTDIR, exist_ok=True)
ng = bpy.data.node_groups[TREE]
ids = {i.name: i.identifier for i in ng.interface.items_tree
       if getattr(i, "item_type", "") == "SOCKET" and i.in_out == "INPUT"}


def measure(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        return {
            "verts": len(me.vertices),
            "tris": sum(max(0, len(p.vertices) - 2) for p in me.polygons),
            "w": round(max(xs) - min(xs), 5),
            "l": round(max(ys) - min(ys), 5),
            "t": round(max(zs) - min(zs), 5),
            "root_y": round(min(ys), 5),
        }
    finally:
        ev.to_mesh_clear()


exported, failures = [], []
view = bpy.context.view_layer

for lk in ("L1", "L2", "L3", "L4"):
    for tk in ("T1", "T2", "T3"):
        for fk in ("F1", "F2", "F3"):
            key = "BLADE_%s_%s_%s" % (lk, tk, fk)

            # 同名のオブジェクト/孤立メッシュを先に始末する。
            # 残しておくと bpy.data.meshes.new(key) が "key.007" にリネームされ、
            # glb のメッシュ名が命名規約(CLAUDE.md §4)から外れる。
            old = bpy.data.objects.get(key)
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            for me in list(bpy.data.meshes):
                if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
                    bpy.data.meshes.remove(me)

            mesh = bpy.data.meshes.new(key)
            mesh.name = key                     # 取られていたら奪い返す
            obj = bpy.data.objects.new(key, mesh)
            obj.name = key
            if mesh.name != key or obj.name != key:
                failures.append({"key": key, "why": "name collision: obj=%s mesh=%s"
                                 % (obj.name, mesh.name)})
                bpy.data.objects.remove(obj, do_unlink=True)
                continue
            bpy.context.scene.collection.objects.link(obj)
            mod = obj.modifiers.new(name="GN_Blade", type="NODES")
            mod.node_group = ng
            mod[ids["Length"]] = L[lk]
            mod[ids["Thickness"]] = T[tk]
            mod[ids["Facets"]] = F[fk]
            mod[ids["Shoulder Pos"]] = SHOULDER_POS
            mod[ids["Shoulder Width"]] = SHOULDER_WIDTH
            mod[ids["Taper Exp"]] = TAPER_EXP
            mod[ids["Segments"]] = SEGMENTS

            m = measure(obj)
            ok = (abs(m["l"] - L[lk]) < 1e-4 and abs(m["t"] - T[tk]) < 1e-4
                  and abs(m["w"] - W_ROOT_RATIO * L[lk]) < 1e-4 and abs(m["root_y"]) < 1e-6)
            if not ok:
                failures.append({"key": key, "measured": m})
                bpy.data.objects.remove(obj, do_unlink=True)
                continue

            for o in bpy.context.selected_objects:
                o.select_set(False)
            obj.select_set(True)
            view.objects.active = obj

            path = os.path.join(OUTDIR, key + ".glb")
            bpy.ops.export_scene.gltf(
                filepath=path,
                export_format="GLB",
                use_selection=True,
                export_apply=True,          # GN をベイクして書き出す
                export_materials="EXPORT",  # スロット名 BLADE_CRYSTAL だけ残す
                export_yup=True,            # glTF 標準 (Y-up)。UE インポータが Z-up へ戻す
                export_cameras=False,
                export_lights=False,
                export_animations=False,
            )
            obj.select_set(False)
            exported.append({"key": key, "bytes": os.path.getsize(path),
                             "tris": m["tris"], "bbox": [m["w"], m["l"], m["t"]],
                             "mesh_name": mesh.name})
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)

result = {
    "outdir": OUTDIR,
    "exported": len(exported),
    "failures": failures,
    "total_tris": sum(e["tris"] for e in exported),
    "total_bytes": sum(e["bytes"] for e in exported),
    "files": [e["key"] for e in exported],
    "mesh_name_drift": [e["key"] for e in exported if e["mesh_name"] != e["key"]],
}
