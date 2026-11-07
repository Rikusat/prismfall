# -*- coding: utf-8 -*-
"""L-A §2（L-0 の目標の数）: 参照動画・CORE CONQUEST（前 / 後）・PRISMFALL（前 / 後）の差の表（REPORT_LA の先頭）。

  参照動画 = 1 秒ごとの框（HUD と Kling のロゴを除く = data/look/la_masks.json）
  CORE CONQUEST = 盤面 B の走行の框（追走 = 主要 4 点 + 写し + 外環 4 点 = 11 枚）。前 = xgear.LA 0 / 後 = 既定（同じランの A/B）
  PRISMFALL = F-2 の走行の框（同じランの交互の撮影 8 + 8 枚・HUD = 動かない画素を除く）= tools/look/la_pf_ab.py の json
  使い方: py -3 -X utf8 tools/look/la_table.py --ref <参照の json> --cc-dir <框の dir> --cc-before A --cc-after B1 --pf <la_pf_ab の json> [--md out.md]
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import la_metrics as LM  # noqa: E402

FR = ["d1", "d1R", "d2m", "d3m", "d3mR", "d6", "m2", "gw", "ge", "osw", "ose"]
ROWS = [("L_p5", "輝度 L* p5", "%.1f"), ("L_p50", "輝度 L* p50", "%.1f"), ("L_p95", "輝度 L* p95", "%.1f"),
        ("hue_main3", "主色 3 つ（195〜320°）の割合", "%.3f"), ("hue_blue_indigo", "うち 青〜藍（225〜255°）", "%.3f"),
        ("sat_mean", "彩度の平均（HSV）", "%.3f"), ("bloom_spread_px720", "ブルームの広がり（px・高さ 720）", "%.1f"),
        ("bloom_ring_sat", "ブルームの環の彩度（色付きか）", "%.3f"), ("floor_refl", "床の映り込み率", "%.3f"),
        ("white_blobs_per_mpx", "白い小さな塊（/100 万画素）", "%.1f"), ("aerial_dL", "空気遠近（上 1/3 − 下 1/3 の L*）", "%+.1f")]


def cc(d, sfx):
    files = []
    for f in FR:
        c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (f, sfx))))
        if c:
            files.append(c[0])
    return LM.summarize([LM.measure(p) for p in files]), len(files)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--cc-dir", required=True)
    ap.add_argument("--cc-before", default="A")
    ap.add_argument("--cc-after", default="B1")
    ap.add_argument("--pf", required=True)
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    ref = json.load(open(a.ref, encoding="utf-8"))["summary"]
    cb, nb = cc(a.cc_dir, a.cc_before)
    ca, na = cc(a.cc_dir, a.cc_after)
    pf = json.load(open(a.pf, encoding="utf-8"))["summary"]
    lines = ["| 指標 | 参照動画（10 框） | CC 前（%d 框） | CC 後 | 後 − 前 | 参照との差 前 → 後 | PF 前（8 框） | PF 後（8 框） |" % nb,
             "|---|---:|---:|---:|---:|---|---:|---:|"]
    for k, nm, fm in ROWS:
        r, b, af = ref[k]["med"], cb[k]["med"], ca[k]["med"]
        pb, pa = pf["before"][k]["med"], pf["after"][k]["med"]
        db, da = abs(b - r), abs(af - r)
        arrow = "縮む ✅" if da < db - 1e-9 else ("同じ" if abs(da - db) < 1e-9 else "広がる ✗")
        lines.append("| %s | %s | %s | %s | %s | %s → %s（%s） | %s | %s |" % (
            nm, fm % r, fm % b, fm % af, ("%+.3f" % (af - b)) if "%.3f" in fm else ("%+.1f" % (af - b)),
            fm % db, fm % da, arrow, fm % pb, fm % pa))
    txt = "\n".join(lines)
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt + "\n")


if __name__ == "__main__":
    main()
