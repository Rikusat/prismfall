# -*- coding: utf-8 -*-
"""C-4H 段 7: 参照の動画（concept/ref/CORE_CONQUEST/sub_crystal_ref.mp4）から框を等間隔に切り出す（Blender の動画の読み = 追加の道具なし）。
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P tools/look/c4h/c4h7/ref_frames.py -- <mp4> <出力 dir> <枚数>
🔴 参照の画素を追跡ファイルに入れない（出力は scratch）。"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, outdir, n = argv[0], argv[1], int(argv[2])
os.makedirs(outdir, exist_ok=True)
clip = bpy.data.movieclips.load(src)
w, h = int(clip.size[0]), int(clip.size[1])
dur = int(clip.frame_duration)
fps = float(clip.fps)
print("[REF] %s ｜ %d × %d・%d 框・%.2f fps" % (src, w, h, dur, fps))
scene = bpy.context.scene
se = scene.sequence_editor_create()
coll = getattr(se, "strips", None)
if coll is None:
    coll = se.sequences
st = coll.new_movie("ref", src, 1, 1)
scene.frame_start = 1
scene.frame_end = dur
scene.render.resolution_x = w
scene.render.resolution_y = h
scene.render.resolution_percentage = 100
scene.render.use_sequencer = True
scene.render.use_compositing = False
scene.render.image_settings.file_format = "PNG"
picks = sorted(set(1 + int(round(i * (dur - 1) / max(1, n - 1))) for i in range(n)))
for f in picks:
    scene.frame_set(f)
    scene.render.filepath = os.path.join(outdir, "ref_%03d.png" % f)
    bpy.ops.render.render(write_still=True)
    print("[REF] 框 %d（%.2f 秒）→ %s" % (f, (f - 1) / fps, scene.render.filepath))
print("[REF] 終わり %d 枚" % len(picks))
