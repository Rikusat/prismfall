# -*- coding: utf-8 -*-
"""ext0（設計役）: 増築の仮の形を glb に書き出し、Blender（画面の外・前景・1 本）で框を描く。
   kit の run.py と同じ手順だが、出力は全部 作業 dir（data/・assets/ai_processed/・UE の content へは書かない）。
   py -3 -X utf8 -B tools/c2n/ext0/ext0_run.py <置き方 R|MW|ME> <down|up> --cams v3,x_ent_SE [--samples 16] [--masks] [--res 1600x900] [--no-render]
   描く前に manifest から次を外す（今の製品の既定の見えに合わせる）:
     PXD_*（資産と重なる手続きの飾り = 既定で出さない）・PX_GROUND_*（取り除いた地面 = 既定で無い）"""
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_ext0 as X  # noqa: E402

K = X.K
sys.path.insert(0, X.KIT)
import c2n_post as PO  # noqa: E402
from PIL import Image  # noqa: E402

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"


def main():
    a = sys.argv[1:]
    plan, state = a[0].upper(), a[1].lower()
    cams = a[a.index("--cams") + 1] if "--cams" in a else "v3"
    samples = a[a.index("--samples") + 1] if "--samples" in a else "16"
    res = a[a.index("--res") + 1] if "--res" in a else "1600x900"
    out = os.path.join(X.WORK, "run_%s_%s" % (plan, state))
    os.makedirs(out, exist_ok=True)
    man_p = os.path.join(out, "glb", "manifest.json")
    if not os.path.exists(man_p) or "--rebuild" in a:
        B = X.make(plan, state, routes=False, quiet=True, cams=True, mist=True)
        man = B.export(os.path.join(out, "glb"))
        drop = [g for g in man["glbs"] if g["cls"].startswith(("PXD_", "PX_GROUND_"))]
        man["glbs"] = [g for g in man["glbs"] if g not in drop]
        io.open(man_p, "w", encoding="utf-8").write(json.dumps(man, ensure_ascii=False, indent=1))
        tris = sum(g["tris"] for g in man["glbs"])
        print("[EXT0-RUN] %s・%s: glb %d 類・%d tris（外した類 %d = %s）・框 %d" % (
            plan, state, len(man["glbs"]), tris, len(drop), ",".join(g["cls"] for g in drop), len(man["cams"])))
        io.open(os.path.join(out, "ext0.json"), "w", encoding="utf-8").write(json.dumps(
            {"plan": plan, "state": state, "labels": B.labels, "cams": man["cams"]}, ensure_ascii=False, indent=1, default=float))
    else:
        man = json.load(io.open(man_p, encoding="utf-8"))
        print("[EXT0-RUN] %s・%s: 書き出し済みの glb を使う（%s）" % (plan, state, man_p))
    if "--no-render" in a:
        return
    rdir = os.path.join(out, "render")
    cmd = [BLENDER, "-b", "--factory-startup", "--python", os.path.join(X.KIT, "bl_render.py"), "--", man_p, rdir,
           "--samples", samples, "--res", res, "--cams", cams]
    if "--masks" in a:
        cmd.insert(cmd.index("--samples"), "--masks")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3000)
    lines = [ln for ln in r.stdout.splitlines() if "[C2N-BL]" in ln or "Error" in ln or "Traceback" in ln or "🔴" in ln]
    print("\n".join(ln for ln in lines if "置く物の見えの類" not in ln))
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit("🔴 Blender が失敗")
    for nm in cams.split(","):
        p = os.path.join(rdir, nm + ".png")
        if os.path.exists(p):
            PO.bloom(Image.open(p)).save(os.path.join(rdir, nm + "_bloom.png"))
            print("[EXT0-RUN] 描いた %s" % p)


if __name__ == "__main__":
    main()
