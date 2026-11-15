# -*- coding: utf-8 -*-
"""C-2P 段 1（設計役）: design_c2p.py を建てて、検査の行を c2p_numbers.txt に書き、glb を作業 dir へ書き出し、Blender（前景・1 本）で確かめの框を描く。
   py -3 -X utf8 -B tools/c2n/ext0/c2p_run.py new  [--cams a,b] [--masks] [--no-render]     （増築の盤面）
   py -3 -X utf8 -B tools/c2n/ext0/c2p_run.py base [--cams gw,ge,osw,ose] [--masks]         （前 = design_c2nc・経路は引かせない = 覚え書きへ書かない）
   py -3 -X utf8 -B tools/c2n/ext0/c2p_run.py see                                           （外環の 4 点から コア・光の輪が画面に占める % の前後）
   出力 = 作業 dir（…\\scratchpad\\c2p\\design\\）だけ。c2p_numbers.txt だけ tools/c2n/ext0/ に書く。"""
import contextlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C2N = os.path.dirname(HERE)
KIT, DES = os.path.join(C2N, "kit"), os.path.join(C2N, "designer")
for p in (KIT, DES):
    sys.path.insert(0, p)
WORK = os.environ.get("C2P_WORK") or os.path.join(os.environ.get("TEMP", HERE), "claude", "dc90ace8c32ba409", "9275d9ef-9828-4311-8e27-9ea194115cc7", "scratchpad", "c2p", "design")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"
OUTER4 = ("gw", "ge", "osw", "ose")


def export(B, out):
    man = B.export(os.path.join(out, "glb"))
    drop = [g for g in man["glbs"] if g["cls"].startswith("PXD_")]
    man["glbs"] = [g for g in man["glbs"] if g not in drop]
    io.open(os.path.join(out, "glb", "manifest.json"), "w", encoding="utf-8").write(json.dumps(man, ensure_ascii=False, indent=1))
    return man


def render(out, cams, masks, samples="16"):
    cmd = [BLENDER, "-b", "--factory-startup", "--python", os.path.join(KIT, "bl_render.py"), "--", os.path.join(out, "glb", "manifest.json"),
           os.path.join(out, "render"), "--samples", samples, "--res", "1600x900", "--cams", cams]
    if masks:
        cmd.insert(cmd.index("--samples"), "--masks")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3000)
    if r.returncode != 0:
        print(r.stdout[-2000:])
        print(r.stderr[-2000:])
        raise SystemExit("🔴 Blender が失敗")
    print("[C2P-RUN] 描いた %s → %s" % (cams, os.path.join(out, "render")))


def main():
    a = sys.argv[1:]
    mode = a[0]
    cams = a[a.index("--cams") + 1] if "--cams" in a else None
    os.makedirs(WORK, exist_ok=True)
    if mode == "see":
        import c2n_post as PO
        rows = []
        for tag in ("base", "new"):
            rd = os.path.join(WORK, tag, "render")
            for c in OUTER4:
                st = {g: PO.mask_stats(os.path.join(rd, "%s__%s.png" % (c, g))) for g in ("core", "mark", "zline")}
                rows.append("[C2P-SEE] %-4s %-3s 結晶（類 CORE）%.2f%%・光の輪 B（類 MARK）%.2f%%・床の光の線（類 ZONE）%.2f%% ｜ 計 %.2f%%（前の物差し = 外環の 4 点で ≥ 0.43%%）" % (
                    {"base": "前", "new": "後"}[tag], c, 100 * st["core"]["frac"], 100 * st["mark"]["frac"], 100 * st["zline"]["frac"],
                    100 * (st["core"]["frac"] + st["mark"]["frac"])))
        txt = "\n".join(rows)
        print(txt)
        p = os.path.join(HERE, "c2p_numbers.txt")
        old = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        old = old.split("\n# ---- 外環の 4 点から")[0].rstrip("\n")
        io.open(p, "w", encoding="utf-8", newline="\n").write(old + "\n\n# ---- 外環の 4 点から コア・光の輪が画面に占める %（Blender = 設計の道具の描画・1600 × 900 の型抜き【測】。🔴 UE の la_core_sweep〔状態の色の正答〕ではない）\n" + txt + "\n")
        return
    out = os.path.join(WORK, mode)
    os.makedirs(out, exist_ok=True)
    if mode == "base":
        import design_c2nc as C
        with contextlib.redirect_stdout(io.StringIO()):
            B = C.make(routes=False, quiet=True)             # routes=False = c2nb_routes_cache.json へ書かない
        export(B, out)
        render(out, cams or ",".join(OUTER4), "--masks" in a)
        return
    import design_c2p as P2
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        B = P2.build()
    lines = list(B.c2p_lines)
    # 今の 8 本の坂の周回が、作り直したコアでも作れるか（export_ue.make_loops を読むだけで呼ぶ）
    try:
        import export_ue as EU
        got = {}
        for cm in (2.4, 2.0, 1.6):
            with contextlib.redirect_stdout(io.StringIO()):
                lps, rep = EU.make_loops(B, P2.SPOKES, clear_m=cm)
            for lp in lps:
                got.setdefault(lp["name"], (cm, lp))
        B.raster()
        lines.append("[C2P-LOOP] 今の坂の周回（export_ue.make_loops・闘技場の弧 = B.loop_arena_r %s）: %d / 8 本が作れた（当たりとの間 %s）%s" % (
            B.loop_arena_r, len(got), "・".join("%s %.1fm" % (k, v[0]) for k, v in sorted(got.items())), "✅" if len(got) == 8 else "🔴"))
    except Exception as ex:
        lines.append("[C2P-LOOP] 今の坂の周回の確かめ = 未測定（export_ue を読み込めなかった: %s）" % str(ex)[:120])
    head = ["# c2p_numbers.txt — tools/c2n/designer/design_c2p.py の検査の行そのまま（tools/c2n/ext0/c2p_run.py new が書く）",
            "# ラベル: 行の数は全部【導】（設計の道具の計算・UE で走らせていない）。【事実】【仮定】は行の中に書いた。", ""]
    print("\n".join(lines))
    io.open(os.path.join(HERE, "c2p_numbers.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(head + lines) + "\n")
    info = {"bridges": B.bridges, "placeholders": B.placeholders, "relics": B.relics, "isles": B.isles, "class_info": B.class_info,
            "loops_extra": B.loops_extra, "sites": B.sites, "cams": [c for c in B.cams if c["name"].startswith("p_")],
            "routes": [{"name": r["name"], "kind": r["kind"], "n": len(r["pts"])} for r in B.routes if r["team"] == "A"],
            "tris": {k: len(m.I) // 3 for k, m in B.M.items() if m.I and (k in P2.NEW_CLASSES or k in ("CORE", "ARENA", "ZONE", "MARK", "MARK2", "COVER"))}}
    io.open(os.path.join(HERE, "c2p_board.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(info, ensure_ascii=False, indent=1, default=float))
    if "--no-render" in a:
        return
    man = export(B, out)
    print("[C2P-RUN] glb %d 類・%d tris" % (len(man["glbs"]), sum(g["tris"] for g in man["glbs"])))
    render(out, cams or "v3,top", "--masks" in a)


if __name__ == "__main__":
    main()
