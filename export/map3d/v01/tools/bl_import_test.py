# Blender（裏で動かす）: scene_all.gltf を既定の設定で読み込み、物の数・三角形・大きさ・材・絵の数と、かかった秒を書く
import bpy, json, time, sys
from mathutils import Vector
p = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01/scene/scene_all.gltf"
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
t = time.time()
r = bpy.ops.import_scene.gltf(filepath=p)
dt = time.time() - t
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
tris = 0
lo, hi = Vector((1e18, 1e18, 1e18)), Vector((-1e18, -1e18, -1e18))
for o in meshes:
    me = o.data
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
core = [o for o in meshes if o.name.startswith("CCK_CORE2")]
base_b = [o for o in meshes if "BASE_B" in o.name]
print("BLIMPORT " + json.dumps({"result": list(r), "sec": round(dt, 1), "mesh_objects": len(meshes), "lights": len(lights), "tris": tris,
                                "bounds_m": [list(map(lambda x: round(x, 1), lo)), list(map(lambda x: round(x, 1), hi))],
                                "materials": len(bpy.data.materials), "images": len(bpy.data.images),
                                "core2_loc": [round(x, 2) for x in core[0].matrix_world.translation] if core else None,
                                "base_b_center": [round(x, 1) for x in (sum((base_b[0].matrix_world @ Vector(c) for c in base_b[0].bound_box), Vector()) / 8)] if base_b else None}))
