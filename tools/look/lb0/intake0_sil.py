# -*- coding: utf-8 -*-
"""L-B 段 0a の検算（別の測り方）: 3 方向の影絵（シルエット）が外接の長方形を埋める割合 + 断面（高さごとの影絵の面積）。
   箱に一致する形 = 3 方向とも 100%・断面は高さに依らず一定。parity（偶奇）の判定と独立（面の向き・閉じているかに依らない）。
   陽性対照 = 解析の箱（100% になること）。図 = 3 方向の影絵を並べた 1 枚。"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import intake0 as I0  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
RES = 400


def sil(tris, ax_u, ax_v, ext_u, ext_v, o_u, o_v):
    w, h = RES, max(8, int(round(RES * ext_v / ext_u)))
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([((p[ax_u] - o_u) / ext_u * (w - 1), (h - 1) - (p[ax_v] - o_v) / ext_v * (h - 1)) for p in t], fill=255)
    return im


def fill(im):
    px = im.getdata()
    return sum(1 for v in px if v) / float(len(px))


def box_tris(L, T, H):
    v = [(-L / 2, -T / 2, 0), (L / 2, -T / 2, 0), (L / 2, T / 2, 0), (-L / 2, T / 2, 0), (-L / 2, -T / 2, H), (L / 2, -T / 2, H), (L / 2, T / 2, H), (-L / 2, T / 2, H)]
    q = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    out = []
    for a, b, c, d in q:
        out += [(v[a], v[b], v[c]), (v[a], v[c], v[d])]
    return out


def main():
    meas = json.load(io.open(os.path.join(OUT, "intake_measure.json"), encoding="utf-8"))
    rows = []
    sheet = []
    items = [("対照: 解析の箱 10 × 2 × 1.8", box_tris(10, 2, 1.8), (10, 2, 1.8))]
    for key in I0.NEW:
        tris, ext = I0.load_local(key, meas[key])
        items.append((key, tris, ext))
    print("| 鍵 | 影絵の埋まり 側面（長 × 高）| 正面（短 × 高）| 上面（長 × 短）| 断面の面積 ÷ 外接（高さ 10% / 50% / 90%）|")
    for name, tris, ext in items:
        L, T, H = ext
        side = sil(tris, 0, 2, L, H, -L / 2, 0)
        front = sil(tris, 1, 2, T, H, -T / 2, 0)
        top = sil(tris, 0, 1, L, T, -L / 2, -T / 2)
        # 断面: 高さ z の ±1% の帯に掛かる三角形の xy の影（帯の中の辺を塗る近似 = 帯に掛かる三角形を帯で切らずに外形だけ取ると過大なので、
        #       帯に頂点を持つ三角形の頂点の凸包ではなく「帯の高さで切った線分」を集めて外接の長方形との比を出す）
        secs = []
        for fz in (0.10, 0.50, 0.90):
            z = fz * H
            xs, ys = [], []
            for t in tris:
                pts = []
                for k in range(3):
                    a, b = t[k], t[(k + 1) % 3]
                    if (a[2] - z) * (b[2] - z) < 0:
                        s = (z - a[2]) / (b[2] - a[2])
                        pts.append((a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])))
                for p in pts:
                    xs.append(p[0])
                    ys.append(p[1])
            if xs:
                secs.append(((max(xs) - min(xs)) / L, (max(ys) - min(ys)) / T))
            else:
                secs.append((0.0, 0.0))
        rows.append((name, fill(side), fill(front), fill(top), secs))
        print("| %s | %.1f%% | %.1f%% | %.1f%% | %s |" % (name, 100 * fill(side), 100 * fill(front), 100 * fill(top),
                                                   " / ".join("長 %.0f%%・短 %.0f%%" % (100 * a, 100 * b) for a, b in secs)))
        sheet.append((name, side, front, top))
    # 図
    W = RES * 2 + 260 + 40
    rowh = 150
    im = Image.new("RGB", (W, rowh * len(sheet) + 30), (16, 18, 34))
    d = ImageDraw.Draw(im)
    d.text((8, 6), "L-B 0a: side (L x H) | front (T x H) | top (L x T)  — silhouette inside bounding rectangle (white = mesh)", fill=(255, 220, 140))
    y = 30
    for name, side, front, top in sheet:
        d.text((8, y), name.encode("ascii", "replace").decode(), fill=(230, 230, 240))

        def fit(i, mw, mh):
            k = min(mw / i.width, mh / i.height)
            return i.resize((max(1, int(i.width * k)), max(1, int(i.height * k))))
        a, b, c = fit(side, RES, rowh - 30), fit(front, 240, rowh - 30), fit(top, RES, rowh - 30)
        x = 8
        for i in (a, b, c):
            fr = Image.new("L", (i.width + 2, i.height + 2), 90)
            fr.paste(i, (1, 1))
            im.paste(Image.merge("RGB", (fr, fr, fr)), (x, y + 16))
            x += i.width + 16
        y += rowh
    im.save(os.path.join(OUT, "intake0_sil.jpg"), quality=90)


if __name__ == "__main__":
    main()
