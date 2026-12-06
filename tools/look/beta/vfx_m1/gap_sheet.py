# -*- coding: utf-8 -*-
"""技の VFX の抜けを埋める回: 撮った連写（run_s1.py --set gapA / gapB・前 gap0 と後 gap1）を、場面ごとに「前 / 後」の 2 段 × コマの並びにする。
   py -3 -X utf8 tools/look/beta/vfx_m1/gap_sheet.py <撮影のフォルダ> <出力のフォルダ> [--scenes g07,g16] [--crop 0.10,0.08,0.90,0.86] [--w 420] [--looks gap0,gap1] [--labels 前,後]
   出力 = <出力>/<場面>.jpg（各コマの左上 = 場面の頭からの ms）。場面の頭の時刻・刻みは run_s1.py の SETS から読む（--fixed 30 = 1 コマ 33 ms）"""
import argparse
import glob
import os
import re
import runpy
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
RS = runpy.run_path(os.path.join(HERE, "..", "vfx_s1", "run_s1.py"), run_name="not_main")



_BT = {}


def burst_ms(p):
    """枚の撮った時刻（場面の頭 = 状態の命令からの ms）を、撮影のログの [CC-BURST] の行から読む（無ければ None）
       技の抜けを埋める回 r2: 計算（t0 + i × (gap + 1) / 30）は実際の間隔（gap + 2 コマ）と 1 コマずつずれていた"""
    d = os.path.dirname(p)
    if d not in _BT:
        t = {}
        lg = os.path.join(d, "XGear5.log")
        if os.path.exists(lg):
            for ln in open(lg, encoding="utf-8", errors="replace"):
                m = re.search(r"\[CC-BURST\] ra_B(\d+) k=(\d+) .*?(\d+\.\d+) 秒", ln)
                if m:
                    t[(int(m.group(1)), int(m.group(2)))] = float(m.group(3))
        _BT[d] = t
    m = re.search(r"_ra_B(\d+)(?:_k(\d+))?\.png$", os.path.basename(p))
    if not m:
        return None
    v = _BT[d].get((int(m.group(1)), int(m.group(2) or 0)))
    return None if v is None else int(round(v * 1000))

def font(sz):
    for f in (r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("d")
    ap.add_argument("out")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--crop", default="0.10,0.08,0.90,0.86")
    ap.add_argument("--w", type=int, default=420)
    ap.add_argument("--looks", default="gap0,gap1")
    ap.add_argument("--labels", default="前（xgear.CCFxGap 0）,後（1）")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--maxcols", type=int, default=8)
    a = ap.parse_args()
    st = open(os.path.join(a.d, "states.txt"), encoding="utf-8").read().split(",")
    sc_def = {}
    for nm, lst in RS["SETS"].items():
        if nm.startswith("gap"):
            for sc in lst:
                sc_def[sc[0]] = sc
    looks = a.looks.split(",")
    labels = a.labels.split(",")
    want = [s for s in a.scenes.split(",") if s]
    scenes = []
    for k, s in enumerate(st):
        if k == 0 or ":" not in s or ":wait_" in s:
            continue
        lk, sc = s.split(":", 1)
        if lk in looks and sc not in scenes and (not want or sc in want):
            scenes.append(sc)
    os.makedirs(a.out, exist_ok=True)
    x0, y0, x1, y1 = [float(v) for v in a.crop.split(",")]
    f1, f2 = font(16), font(20)
    for sc in scenes:
        d = sc_def.get(sc)
        t0 = d[2] if d else 0.0
        gap = d[5] if d and len(d) > 5 else 0
        rows = []
        for lk in looks:
            k = next((i for i, s in enumerate(st) if s == "%s:%s" % (lk, sc)), None)
            if k is None:
                rows.append([]); continue
            fs = sorted(glob.glob(os.path.join(a.d, "frame_*_ra_B%d.png" % k)) + glob.glob(os.path.join(a.d, "frame_*_ra_B%d_k*.png" % k)),
                        key=lambda p: int(p.rsplit("_k", 1)[1].split(".")[0]) if "_k" in os.path.basename(p) else 0)
            rows.append(fs[:a.maxcols])
        ncol = max((len(r) for r in rows), default=0)
        if ncol == 0:
            print("枚が無い:", sc); continue
        im0 = Image.open(next(p for r in rows for p in r))
        W, H = im0.size
        cw = a.w
        chh = int(cw * (H * (y1 - y0)) / (W * (x1 - x0)))
        TH, LW = 34, 92
        out = Image.new("RGB", (LW + ncol * cw, TH + len(rows) * chh), (14, 14, 16))
        dr = ImageDraw.Draw(out)
        dr.text((8, 6), "%s  %s" % (sc, (d[1].replace("xgear.CCVfxDo ", "") if d else "")), fill=(235, 235, 235), font=f2)
        for ri, r in enumerate(rows):
            dr.text((6, TH + ri * chh + 6), labels[ri] if ri < len(labels) else looks[ri], fill=(240, 220, 120), font=f1)
            for ci, p in enumerate(r):
                im = Image.open(p).convert("RGB").crop((int(W * x0), int(H * y0), int(W * x1), int(H * y1))).resize((cw, chh), Image.LANCZOS)
                out.paste(im, (LW + ci * cw, TH + ri * chh))
                bm = burst_ms(p)
                ms = bm if bm is not None else int(round((t0 + ci * (gap + 1) / a.fps) * 1000))
                dr.rectangle((LW + ci * cw, TH + ri * chh, LW + ci * cw + 70, TH + ri * chh + 22), fill=(0, 0, 0))
                dr.text((LW + ci * cw + 4, TH + ri * chh + 2), "%d ms" % ms, fill=(255, 255, 255), font=f1)
        fn = os.path.join(a.out, "%s.jpg" % sc)
        out.save(fn, quality=86)
        print("ok", fn, "%d × %d" % out.size)


if __name__ == "__main__":
    main()
