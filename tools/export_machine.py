"""
PRISMFALL A-2 — ギアマシンの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_machine.py

出力: assets/machines/GM_*.glb   （6機体）
  各ファイルに 機体メッシュ + {KEY}_SOCKET_01..03（空ノード）を含む。
  装着プレビュー用のブレードは**含めない**（A-1 の別アセット）。

**暫定寸法であることをファイルに刻む。** オブジェクトのカスタムプロパティ
（dims_status / source / overall_width_m / socket_radius_m）は glTF の
`extras` として書き出される。ファイルが単体で流通しても
「確定値」と誤読されない。

検証は tools/check_machine_glb.py（Blender 不要・ファイル直読み）で行う。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "machines")
KEYS = ["GM_SPINNER", "GM_TRIEDGE", "GM_RINGBLADE", "GM_CROSSGEAR", "GM_STARBLADE", "GM_COREDRILL"]

os.makedirs(OUTDIR, exist_ok=True)
out = []

for key in KEYS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj = bpy.data.objects.get(key)
    if obj is None:
        out.append({"key": key, "error": "object missing - run tools/gm_machine.py first"})
        continue

    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    socks = []
    for i in range(3):
        s = bpy.data.objects.get("%s_SOCKET_%02d" % (key, i + 1))
        if s:
            s.select_set(True)
            socks.append(s.name)

    path = os.path.join(OUTDIR, key + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_extras=True,        # dims_status 等を glTF extras に載せる
        export_yup=True,           # A-1 と**同じ**変換 = 相対姿勢は保たれる
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    for o in bpy.context.selected_objects:
        o.select_set(False)
    out.append({"key": key, "bytes": os.path.getsize(path), "sockets": socks,
                "dims_status": obj.get("dims_status")})

result = {"outdir": OUTDIR, "exported": out,
          "total_bytes": sum(o.get("bytes", 0) for o in out)}
