# Blender（裏で動かす）: 全周の画の向きの実測。横 u の 8 区画に違う色を塗った画を World に貼り、
# カメラを +X・+Y・-X・-Y・真上へ向けて 8×8 画素を描き、真ん中の色から「どの u が見えたか」を読む。
import bpy
import json
import math

W, H = 64, 32
img = bpy.data.images.new("eqtest", W, H, alpha=False, float_buffer=True)
cols = [(1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0.2, 0.2, 0.2)]   # u の区画 0..7
px = []
for j in range(H):          # Blender の画素の行 0 = 下
    for i in range(W):
        k = int(i * 8 / W)
        c = cols[k]
        if j >= H - 2:      # 上の端 2 行 = 真上の目印（灰）
            c = (0.5, 0.5, 0.5)
        px += [c[0], c[1], c[2], 1.0]
img.pixels = px
scn = bpy.context.scene
for o in list(scn.objects):
    bpy.data.objects.remove(o, do_unlink=True)
w = bpy.data.worlds.new("W") if scn.world is None else scn.world
scn.world = w
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = img
env.interpolation = "Closest"
bg = nt.nodes.new("ShaderNodeBackground")
out = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
cam_d = bpy.data.cameras.new("C")
cam_d.angle = math.radians(10)
cam = bpy.data.objects.new("C", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
scn.render.engine = "CYCLES"
scn.cycles.samples = 4
scn.cycles.device = "CPU"
scn.render.resolution_x = 8
scn.render.resolution_y = 8
scn.render.image_settings.file_format = "OPEN_EXR"
res = {}
# カメラは既定で -Z を向く。向きを (x, y) へ: 回転 = X 90° で水平 → Z で方位
for name, rot in (("+X", (90, 0, -90)), ("+Y", (90, 0, 0)), ("-X", (90, 0, 90)), ("-Y", (90, 0, 180)), ("up", (0, 0, 0))):
    cam.rotation_euler = tuple(math.radians(a) for a in rot)
    path = "C:/xgear_tools/map3d/work/_bl_eq_%s.exr" % name.replace("+", "p").replace("-", "n")
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    p = list(im.pixels)
    c = p[(4 * 8 + 4) * 4:(4 * 8 + 4) * 4 + 3]
    best = min(range(8), key=lambda k: sum((a - b) ** 2 for a, b in zip(c, cols[k])))
    res[name] = {"rgb": [round(x, 3) for x in c], "u_bin": best, "u_center": (best + 0.5) / 8}
print("EQTEST " + json.dumps(res))
