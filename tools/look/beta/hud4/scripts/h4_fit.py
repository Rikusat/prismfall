# -*- coding: utf-8 -*-
"""HUD4 の部品が画のどこに・どの大きさで描かれているかを測る（部品の線を型にして、画の「白い線」の地図の中を探す = 正規化した相互相関・FFT）。UE なし。

  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_fit.py <画> <探す表.json> [--out 結果.json] [--draw 描いた画.jpg] [--only 名前,名前]

探す表 = [{"name": 名前, "part": 部品の PNG（線の層）, "roi": [x0, y0, x1, y1]（画の画素）, "smin": 0.5, "smax": 1.4, "mirror": false}]
返り = 名前ごとに 箱 [x0, y0, x1, y1]（画の画素・型の画の外枠）・倍率（型の 1 画素 = 画の何画素）・相関（0〜1）
🔴 白い線の地図 = RGB の最小（白い線は 3 つとも明るい・チームの青や赤の光は最小が低い）から、周りの平均を引いた物（明るい空の上の線も拾う）。
🔴 相関が低い（< 0.30）物は「見つからない」と書く（数を信じない）。
"""
import argparse
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scipy.ndimage import uniform_filter

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def white_map(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    m = a.min(axis=2)
    bg = uniform_filter(m, size=15)
    return np.clip(m - bg, 0.0, 1.0)


def tmpl(path, s, mirror=False):
    im = Image.open(path).convert("RGBA")
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = im.size
    w2, h2 = max(4, int(round(w * s))), max(4, int(round(h * s)))
    t = np.asarray(im.resize((w2, h2), Image.LANCZOS)).astype(np.float32) / 255.0
    rgb, al = t[..., :3], t[..., 3]
    wl = rgb.min(axis=2) * al   # 白い所だけ（色の帯は除く = 画の白い線の地図と同じ物を見る）
    return wl, (w, h)


def ncc(img, t):
    th, tw = t.shape
    if img.shape[0] < th or img.shape[1] < tw:
        return None
    t0 = t - t.mean()
    tn = np.sqrt((t0 * t0).sum())
    if tn < 1e-6:
        return None
    num = fftconvolve(img, t0[::-1, ::-1], mode="valid")
    s1 = fftconvolve(img, np.ones_like(t), mode="valid")
    s2 = fftconvolve(img * img, np.ones_like(t), mode="valid")
    n = float(th * tw)
    var = np.maximum(s2 - s1 * s1 / n, 1e-9)
    return num / (tn * np.sqrt(var))


def fit_one(wm, it):
    x0, y0, x1, y1 = it["roi"]
    sub = wm[y0:y1, x0:x1]
    best = (-1.0, 0, 0, 1.0, (0, 0))
    smin, smax = it.get("smin", 0.5), it.get("smax", 1.4)
    steps = it.get("steps", 30)
    for s in np.linspace(smin, smax, steps):
        t, wh = tmpl(it["part"], float(s), it.get("mirror", False))
        r = ncc(sub, t)
        if r is None:
            continue
        k = int(np.argmax(r))
        yy, xx = divmod(k, r.shape[1])
        if r[yy, xx] > best[0]:
            best = (float(r[yy, xx]), xx, yy, float(s), wh)
    # 細かく: 一番の倍率の前後
    sc, xx, yy, s, wh = best
    for s2 in np.linspace(s - (smax - smin) / steps, s + (smax - smin) / steps, 9):
        t, wh2 = tmpl(it["part"], float(s2), it.get("mirror", False))
        r = ncc(sub, t)
        if r is None:
            continue
        k = int(np.argmax(r))
        y2, x2 = divmod(k, r.shape[1])
        if r[y2, x2] > sc:
            sc, xx, yy, s, wh = float(r[y2, x2]), x2, y2, float(s2), wh2
    w, h = wh
    return {"score": round(sc, 3), "scale": round(s, 4), "box": [x0 + xx, y0 + yy, round(x0 + xx + w * s, 1), round(y0 + yy + h * s, 1)], "found": sc >= 0.30}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("img")
    ap.add_argument("table")
    ap.add_argument("--out", default="")
    ap.add_argument("--draw", default="")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    img = Image.open(a.img)
    wm = white_map(img)
    tab = json.load(io.open(a.table, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.table))
    only = set(x for x in a.only.split(",") if x)
    res = {}
    for it in tab:
        if only and it["name"] not in only:
            continue
        it = dict(it)
        if not os.path.isabs(it["part"]):
            it["part"] = os.path.normpath(os.path.join(base, it["part"]))
        r = fit_one(wm, it)
        res[it["name"]] = r
        print("%-22s 相関 %.3f %s 倍率 %.3f 箱 %s" % (it["name"], r["score"], "✅" if r["found"] else "🔴 見つからない", r["scale"], r["box"]))
    if a.out:
        io.open(a.out, "w", encoding="utf-8").write(json.dumps({"img": a.img, "size": img.size, "fit": res}, ensure_ascii=False, indent=1))
    if a.draw:
        d = img.convert("RGB").copy()
        dr = ImageDraw.Draw(d)
        for nm, r in res.items():
            c = (0, 255, 0) if r["found"] else (255, 0, 0)
            dr.rectangle(r["box"], outline=c, width=2)
            dr.text((r["box"][0] + 2, r["box"][1] + 2), nm, fill=c)
        d.save(a.draw, quality=90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
