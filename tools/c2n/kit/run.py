# -*- coding: utf-8 -*-
"""C-2N: 設計ファイル（Python・build() が Board を返す）→ glb + 数 + 図 → Blender で描く → 後処理。
   py -3 -X utf8 run.py <design.py> <出力フォルダ> [--no-render] [--cams a,b] [--samples 32]"""
import importlib.util
import io
import json
import os
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import c2n_kit as K  # noqa: E402
import c2n_post as PO  # noqa: E402
from PIL import Image  # noqa: E402

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"


def load_design(path):
    spec = importlib.util.spec_from_file_location("design_" + os.path.basename(path).replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def main():
    a = sys.argv[1:]
    dpath, out = os.path.abspath(a[0]), os.path.abspath(a[1])
    no_render = "--no-render" in a
    cams = a[a.index("--cams") + 1] if "--cams" in a else None
    samples = a[a.index("--samples") + 1] if "--samples" in a else "32"
    res = a[a.index("--res") + 1] if "--res" in a else "1600x900"
    os.makedirs(out, exist_ok=True)
    B = load_design(dpath)
    B.raster()
    N = B.numbers()
    txt = K.numbers_text(N)
    io.open(os.path.join(out, "numbers.txt"), "w", encoding="utf-8").write(txt + "\n")
    io.open(os.path.join(out, "numbers.json"), "w", encoding="utf-8").write(json.dumps(N, ensure_ascii=False, indent=1, default=float))
    print(txt)
    man = B.export(os.path.join(out, "glb"))
    tris = sum(g["tris"] for g in man["glbs"])
    print("[C2N] glb %d 類・計 %d tris・灯 %d・框 %d" % (len(man["glbs"]), tris, len(man["lights"]), len(man["cams"])))
    PO.draw_map(B, os.path.join(out, "map.png"), B.title)
    # 批評役に渡す中立版（名前で偏らないよう、どの組も「設計案」と書く）
    PO.draw_map(B, os.path.join(out, "map_neutral.png"), "設計案")
    io.open(os.path.join(out, "numbers_neutral.txt"), "w", encoding="utf-8").write(txt.replace("[C2N-N] %s" % B.name, "[C2N-N] 設計案", 1) + "\n")
    # 走行の框の解析の証人（描く前に出せる）
    ana = {}
    for c in B.cams:
        if c["kind"] == "drive":
            r = PO.analytic_core(B, c)
            ana[c["name"]] = r
            if r:
                print("[C2N-VIEW] %-10s コアまで %.0fm・頂の仰角 %.1f°・遮る物の仰角 %.1f°（%s）→ %s・画面の上端 %.1f° %s" % (
                    c["name"], r["dist"], r["el_core_top"], r["el_block"], r["block"][0] if r["block"] else "なし",
                    "見える" if r["visible"] else "🔴 遮られる", r["screen_top_el"], "（頂は画面の中）" if r["in_frame"] else "（頂は画面の上にはみ出す）"))
    io.open(os.path.join(out, "view_analytic.json"), "w", encoding="utf-8").write(json.dumps(ana, ensure_ascii=False, indent=1, default=str))
    if no_render:
        return
    rdir = os.path.join(out, "render")
    cmd = [BLENDER, "-b", "--factory-startup", "--python", os.path.join(KIT, "bl_render.py"), "--",
           os.path.join(out, "glb", "manifest.json"), rdir, "--masks", "--samples", samples, "--res", res]
    if cams:
        cmd += ["--cams", cams]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    lines = [l for l in r.stdout.splitlines() if "[C2N-BL]" in l or "Error" in l or "Traceback" in l or "🔴" in l]
    print("\n".join(lines[-40:]))
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit("🔴 Blender が失敗")
    # 後処理: 光のにじみ + 名前の重ね書き / 型抜きの数
    stats = {}
    for c in man["cams"]:
        p = os.path.join(rdir, c["name"] + ".png")
        if not os.path.exists(p):
            continue
        im = PO.bloom(Image.open(p))
        im.save(os.path.join(rdir, c["name"] + "_bloom.png"))
        items = [(lab, pt) for lab, pt in B.labels]
        if c["kind"] in ("aerial", "v3"):
            PO.annotate(im.copy(), c, items).save(os.path.join(rdir, c["name"] + "_labels.png"))
        if c["kind"] == "drive":
            st = {}
            # C-2N-B: arena（闘技場の床）・zone（制圧の光 = 床の光の線 + 高い印）・zline（床の光の線）・mark（高い印）を足した（型抜きが無い盤面では飛ばす）
            for g in ("core", "far", "sky", "team", "crystal", "arena", "zone", "zline", "mark", "markA", "markB"):
                mp = os.path.join(rdir, "%s__%s.png" % (c["name"], g))
                if os.path.exists(mp):
                    st[g] = PO.mask_stats(mp)
            gl = {}
            for g in ("core", "team", "crystal", "mark", "zline", "markA", "markB"):
                if g in ("mark", "zline", "markA", "markB") and not os.path.exists(os.path.join(rdir, "%s__%s.png" % (c["name"], g))):
                    continue
                gl[g] = PO.glow_stats(os.path.join(rdir, c["name"] + "_bloom.png"), os.path.join(rdir, "%s__%s.png" % (c["name"], g)))
            st["glow"] = gl
            stats[c["name"]] = st
            print("[C2N-GLOW] %-10s %s" % (c["name"], " ｜ ".join("%s %s" % (g, _fg(v)) for g, v in gl.items())))
            print("[C2N-MASK] %-10s コア %s ｜ 遠景 %s ｜ 空 %s" % (c["name"], _fmt(st.get("core")), _fmt(st.get("far")), _fmt(st.get("sky"))))
            if "arena" in st:
                print("[C2NB-SEE] %-10s 闘技場の床 %s ｜ 制圧の光 %s（床の線 %s・高い印 %s）" % (
                    c["name"], _fmt(st.get("arena")), _fmt(st.get("zone")), _fmt(st.get("zline")), _fmt(st.get("mark"))))
    # 光の公平（追記 3）: 青の框と赤の対応する框（名前 + R）・左右のレーン（side）
    fair = {"pairs": {}, "sides": {}}
    names = {c["name"]: c for c in man["cams"] if c["kind"] == "drive"}
    for nm, c in names.items():
        if nm + "R" in names and os.path.exists(os.path.join(rdir, nm + ".png")) and os.path.exists(os.path.join(rdir, nm + "R.png")):
            ps = PO.pair_stats(os.path.join(rdir, nm + ".png"), os.path.join(rdir, nm + "R.png"),
                               os.path.join(rdir, nm + "__sky.png"), os.path.join(rdir, nm + "R__sky.png"),
                               os.path.join(rdir, nm + "__team.png"), os.path.join(rdir, nm + "R__team.png"))
            fair["pairs"][nm] = ps
            if ps:
                print("[C2N-FAIR] %-6s 青 L* %.1f / 赤 L* %.1f（差 %+.1f%%）・赤を左右反転して重ねた差 %.1f ｜ 暗く潰れた画素 青 %.1f%% / 赤 %.1f%%" % (
                    nm, ps["LA"], ps["LB"], ps["diff_pct"], ps["flip_mad"], 100 * ps["darkA"], 100 * ps["darkB"]))
    for team in ("A", "B"):
        bys = {}
        for nm, c in names.items():
            if c.get("team") == team and c.get("side") and os.path.exists(os.path.join(rdir, nm + ".png")):
                f = PO.frame_L(os.path.join(rdir, nm + ".png"), os.path.join(rdir, nm + "__sky.png"))
                if f:
                    bys.setdefault(c["side"], []).append((nm, f))
        fair["sides"][team] = {k: [(nm, f) for nm, f in v] for k, v in bys.items()}
        if bys:
            print("[C2N-SIDE] %s %s" % ({"A": "青", "B": "赤"}[team], " ｜ ".join("%s側 %s" % (k, " / ".join("%s L* %.1f（p10 %.1f・潰れ %.1f%%）" % (nm, f["L"], f["L_p10"], 100 * f["dark"]) for nm, f in v)) for k, v in sorted(bys.items()))))
    road = {}
    for c in man["cams"]:
        if (c["kind"] == "drive" or c["name"] == "top") and os.path.exists(os.path.join(rdir, c["name"] + ".png")):
            r_ = PO.road_L(os.path.join(rdir, c["name"] + ".png"), os.path.join(rdir, c["name"] + "__road.png"))
            if r_:
                road[c["name"]] = r_
                print("[C2N-ROAD] %-6s 道の L* 中央値 %.1f（p25 %.1f・p75 %.1f）" % (c["name"], r_["med"], r_["p25"], r_["p75"]))
    fair["road"] = road
    struct = {}
    for c in man["cams"]:
        if c["kind"] == "drive" and os.path.exists(os.path.join(rdir, c["name"] + ".png")):
            s_ = PO.struct_L(os.path.join(rdir, c["name"] + ".png"), os.path.join(rdir, c["name"] + "__struct.png"))
            if s_:
                struct[c["name"]] = s_
                print("[C2N-STRUCT] %-6s 構造物の面 L* 中央値 %.1f（p10 %.1f・p25 %.1f・L* 20 未満 %.1f%%・画面の %.1f%%）" % (
                    c["name"], s_["med"], s_["p10"], s_["p25"], 100 * s_["dark20"], 100 * s_["frac"]))
    fair["struct"] = struct
    io.open(os.path.join(out, "view_fair.json"), "w", encoding="utf-8").write(json.dumps(fair, ensure_ascii=False, indent=1, default=float))
    io.open(os.path.join(out, "view_masks.json"), "w", encoding="utf-8").write(json.dumps(stats, ensure_ascii=False, indent=1))


def _fg(v):
    if not v or "L" not in v:
        return "写らない"
    return "L* %.0f・彩度 %.0f・色相 %s・白飛び %.0f%%・まわりとの差 %+.0f" % (v["L"], v["C"], ("%.0f°" % v["h"]) if v.get("h") is not None else "—", 100 * v["blown"], v["dL"] or 0)


def _fmt(s):
    if not s:
        return "—"
    if not s["bbox"]:
        return "0%（写らない）"
    return "%.1f%%（画面の上から %d〜%d%%・左から %d〜%d%%）" % (100 * s["frac"], s["bbox"][2], s["bbox"][3], s["bbox"][0], s["bbox"][1])


if __name__ == "__main__":
    main()
