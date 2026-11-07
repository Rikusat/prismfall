# -*- coding: utf-8 -*-
"""C-2N-B: 描いた絵（設計の道具の描画）と建てた盤面（UE の框）を同じ構図で並べ、数で比べる。

  🔴 C-2N の罠（絵と値が別々）の再発防止 = 同じ框・同じ型抜きで両方を測る。
  - 型抜き = 設計の描画の型抜き（<框>__road.png ほか）。同じ設計・同じカメラなら UE の框にもそのまま重なる。
    重なっているかは「形の一致」（設計の輪郭の画素のうち、UE の輪郭が 3px 以内にある割合）で先に確かめる。
    一致が低い框の色の比較は信用しない（型抜きが別の物を拾う）。
  - 類ごとに L*（中央値）・C*（平均）・色相 h（a・b の平均の角度）を両方で出し、差を出す。

  使い方:
    py -3 -X utf8 tools/c2n/kit/ue_vs_design.py --ue <UE の框の dir> --design <設計の render dir> --frames top,v3,d1 \
        [--suffix _A] --out <出力の dir> [--tag 名前]
  出力: <out>/ue_vs_design_<tag>.json と、框ごとの並べた枚 <out>/pair_<tag>_<框>.jpg（左 = 描いた絵 / 右 = 建てた盤面）
"""
import argparse
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CLASSES = ["road", "struct", "sky", "far", "crystal", "core", "team"]


def _lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.9505), f(Y), f(Z / 1.089)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _font(sz):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:  # noqa: BLE001
            pass
    return ImageFont.load_default()


def _edges(im):
    g = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    m = np.hypot(gx, gy)
    thr = np.percentile(m, 90)
    return m > max(thr, 6.0)


def shape_match(design_im, ue_im, tol_px=3):
    """設計の輪郭の画素のうち、UE の輪郭が tol_px 以内にある割合（と逆向き）。0〜1。"""
    a = _edges(design_im)
    b = _edges(ue_im)
    k = 2 * tol_px + 1
    bd = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127
    ad = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127
    p = float((a & bd).sum()) / max(1, int(a.sum()))
    r = float((b & ad).sum()) / max(1, int(b.sum()))
    return p, r


def stats(im, mask):
    L, a, b = _lab(np.asarray(im))
    if mask.sum() < 50:
        return None
    C = np.hypot(a, b)
    return {"L": float(np.median(L[mask])), "L_p10": float(np.percentile(L[mask], 10)), "L_p90": float(np.percentile(L[mask], 90)),
            "C": float(C[mask].mean()), "h": float(np.degrees(np.arctan2(b[mask].mean(), a[mask].mean())) % 360.0),
            "px": int(mask.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ue", required=True)
    ap.add_argument("--design", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--suffix", default="")
    ap.add_argument("--ue-prefix", default="frame_??_")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="cmp")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import glob
    res = {}
    for fr in [f.strip() for f in a.frames.split(",") if f.strip()]:
        dpath = os.path.join(a.design, fr + ".png")
        cands = sorted(glob.glob(os.path.join(a.ue, "frame_*_%s%s.png" % (fr, a.suffix))))
        if not os.path.exists(dpath) or not cands:
            res[fr] = {"missing": [p for p in (dpath,) if not os.path.exists(p)] + ([] if cands else ["UE frame_*_%s%s.png" % (fr, a.suffix)])}
            continue
        di = Image.open(dpath).convert("RGB")
        ui = Image.open(cands[0]).convert("RGB")
        if ui.size != di.size:
            ui = ui.resize(di.size, Image.BILINEAR)
        p, r = shape_match(di, ui)
        row = {"design": os.path.basename(dpath), "ue": os.path.basename(cands[0]), "shape_p": p, "shape_r": r, "cls": {}}
        for c in CLASSES:
            mp = os.path.join(a.design, "%s__%s.png" % (fr, c))
            if not os.path.exists(mp):
                continue
            mk = np.asarray(Image.open(mp).convert("L").resize(di.size, Image.NEAREST).filter(ImageFilter.MinFilter(5))) > 127
            sd, su = stats(di, mk), stats(ui, mk)
            if sd and su:
                dh = (su["h"] - sd["h"] + 180.0) % 360.0 - 180.0
                row["cls"][c] = {"design": sd, "ue": su, "dL": su["L"] - sd["L"], "dC": su["C"] - sd["C"], "dh": dh}
        res[fr] = row
        # 並べた枚（左 = 描いた絵 / 右 = 建てた盤面）
        W, H = di.size
        sc = 800.0 / W
        dw, dh_ = int(W * sc), int(H * sc)
        out = Image.new("RGB", (dw * 2 + 12, dh_ + 92), (14, 14, 20))
        out.paste(di.resize((dw, dh_)), (0, 92))
        out.paste(ui.resize((dw, dh_)), (dw + 12, 92))
        d = ImageDraw.Draw(out)
        f1, f2 = _font(24), _font(17)
        d.text((10, 6), "%s — 左 = 描いた絵（設計の道具）／ 右 = 建てた盤面（UE）・同じ框" % fr, fill=(240, 240, 245), font=f1)
        line = "形の一致 %.0f%%（設計の輪郭のうち UE の輪郭が 3px 以内）・逆向き %.0f%%" % (100 * p, 100 * r)
        cl = row["cls"]
        bits = []
        for c in ("road", "struct", "sky", "far"):
            if c in cl:
                bits.append("%s L* %.0f→%.0f C* %.0f→%.0f" % (c, cl[c]["design"]["L"], cl[c]["ue"]["L"], cl[c]["design"]["C"], cl[c]["ue"]["C"]))
        d.text((10, 38), line, fill=(200, 205, 215), font=f2)
        d.text((10, 62), " ｜ ".join(bits), fill=(200, 205, 215), font=f2)
        out.save(os.path.join(a.out, "pair_%s_%s.jpg" % (a.tag, fr)), quality=88)
    jp = os.path.join(a.out, "ue_vs_design_%s.json" % a.tag)
    io.open(jp, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    for fr, row in res.items():
        if "missing" in row:
            print("[UE-VS-DESIGN] %s 🔴 欠け %s" % (fr, row["missing"]))
            continue
        s = " ".join("%s:dL%+.1f/dC%+.1f/dh%+.0f" % (c, v["dL"], v["dC"], v["dh"]) for c, v in row["cls"].items())
        print("[UE-VS-DESIGN] %s 形の一致 %.0f%% / %.0f%% ｜ %s" % (fr, 100 * row["shape_p"], 100 * row["shape_r"], s))
    print("[UE-VS-DESIGN] 書いた: %s" % jp)


if __name__ == "__main__":
    main()
