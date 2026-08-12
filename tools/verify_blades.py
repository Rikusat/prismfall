"""
PRISMFALL A-1 — 書き出した 36 glb を読み戻して検証（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/verify_blades.py

「書き出せた」ことと「正しいものが書き出せた」ことは別。
インポートし直して bbox・原点・メッシュ名・マテリアルスロットを実測で突き合わせる。
検証後、読み戻したオブジェクトは破棄する（シーンを汚さない）。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
INDIR = os.path.join(REPO, "assets", "blades")

L = {"L1": 0.20, "L2": 0.30, "L3": 0.40, "L4": 0.55}   # v0.8.1 再較正
T = {"T1": 0.02, "T2": 0.04, "T3": 0.06}
F = {"F1": 4, "F2": 6, "F3": 8}
W_ROOT_RATIO = 0.45
TOL = 1e-4

rows, failures = [], []

for lk in ("L1", "L2", "L3", "L4"):
    for tk in ("T1", "T2", "T3"):
        for fk in ("F1", "F2", "F3"):
            key = "BLADE_%s_%s_%s" % (lk, tk, fk)
            path = os.path.join(INDIR, key + ".glb")
            if not os.path.exists(path):
                failures.append({"key": key, "why": "file missing"})
                continue

            before = set(bpy.data.objects.keys())
            bpy.ops.import_scene.gltf(filepath=path)
            new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
            meshes = [o for o in new if o.type == "MESH"]

            if len(meshes) != 1:
                failures.append({"key": key, "why": "expected 1 mesh, got %d" % len(meshes)})
                for o in new:
                    bpy.data.objects.remove(o, do_unlink=True)
                continue

            o = meshes[0]
            # インポータは Y-up -> Z-up の回転をオブジェクトの transform に載せる場合がある。
            # ワールド座標で測って「UE が受け取る姿」に一致させる。
            mw = o.matrix_world
            co = [mw @ v.co for v in o.data.vertices]
            xs = [c.x for c in co]
            ys = [c.y for c in co]
            zs = [c.z for c in co]
            w, ln, th = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
            root_y = min(ys)
            # 36ファイルを同一セッションへ読み込むと Blender が名前の重複を避けて
            # "BLADE_CRYSTAL.001" にする。これはインポータ側の都合なので接尾辞を落として比較する。
            # （ファイル内の実名は tools/check_glb.py が直接検証する = そちらが正）
            mats = [m.name.rsplit(".", 1)[0] if m else None for m in o.data.materials]
            tris = sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)

            checks = {
                "width": abs(w - W_ROOT_RATIO * L[lk]) < TOL,
                "length": abs(ln - L[lk]) < TOL,
                "thickness": abs(th - T[tk]) < TOL,
                "origin_at_root": abs(root_y) < 1e-5,
                "mesh_name": key in o.name or key in o.data.name,
                "one_material_slot": mats == ["BLADE_CRYSTAL"],
            }
            row = {"key": key, "bbox": [round(w, 5), round(ln, 5), round(th, 5)],
                   "tris": tris, "materials": mats, "obj_name": o.name,
                   "checks": checks, "ok": all(checks.values())}
            rows.append(row)
            if not row["ok"]:
                failures.append(row)

            for x in new:
                bpy.data.objects.remove(x, do_unlink=True)

# インポートで増えたマテリアル/メッシュの残骸を掃除
for coll in (bpy.data.meshes, bpy.data.materials):
    for blk in list(coll):
        if blk.users == 0:
            coll.remove(blk)

result = {
    "verified": len(rows),
    "all_ok": not failures,
    "failures": failures[:6],
    "failure_count": len(failures),
    "sample": [r for r in rows if r["key"] in
               ("BLADE_L1_T1_F1", "BLADE_L3_T2_F2", "BLADE_L4_T3_F3")],
    "total_tris": sum(r["tris"] for r in rows),
}
