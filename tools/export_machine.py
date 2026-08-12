"""
PRISMFALL A-2 — ギアマシンの glTF 書き出し（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/export_machine.py

出力: assets/machines/GM_SPINNER.glb
  機体メッシュ + SOCKET_BLADE_01..03（空オブジェクト = glTF の空ノード）を含む。
  装着プレビュー用のブレードは**含めない**（A-1 の別アセット）。

検証は tools/check_machine_glb.py（Blender 不要・ファイル直読み）で行う。
"""

import bpy
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUTDIR = os.path.join(REPO, "assets", "machines")
KEY = "GM_SPINNER"

os.makedirs(OUTDIR, exist_ok=True)

for o in bpy.context.selected_objects:
    o.select_set(False)

obj = bpy.data.objects[KEY]
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
sockets = []
for i in range(3):
    s = bpy.data.objects.get("SOCKET_BLADE_%02d" % (i + 1))
    if s:
        s.select_set(True)
        sockets.append(s.name)

path = os.path.join(OUTDIR, KEY + ".glb")
bpy.ops.export_scene.gltf(
    filepath=path,
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_materials="EXPORT",
    export_yup=True,          # A-1 と**同じ**変換を通す = 相対姿勢は保たれる
    export_cameras=False,
    export_lights=False,
    export_animations=False,
)
for o in bpy.context.selected_objects:
    o.select_set(False)

result = {"path": path, "bytes": os.path.getsize(path), "sockets_exported": sockets}
