# -*- coding: utf-8 -*-
"""HUD4b 段 F の比べの画（前 / 今 / 見本）と批評役の組の画。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_cmpF.py <夜の撮影 shot_F8> <昼の撮影 shot_F9> <出力の置き場 img/F> <組の画の置き場 img/F/pairs>
  夜 = 1672 × 941・見本の場面 xgear.CCHudMock 1（段: 今 m_002 / 前 m_006 / 今 m_012 / R の画面 今 m_018 / R の画面 前 m_024）
  昼 = 1920 × 1080（段: 前の作り = xgear.CCHudBrushFix 0 で始めた m_002 / 直し m_008 / 口 0 の形 m_012 / 塗りなし = 背景 m_018）
  🔴 組の画の見出しの帯は、縮めた後に足す（前の作りは縮める前に足して h4_blind.py の 39 画素が画の上を隠した = 批評 1 回目の X4）
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MOCK = "C:/xgear_tools/incoming/hud4_store_icons_v5_mock_20261214.jpg"
RMOCK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "assets", "ui", "core_conquest", "hud4_store", "ref", "hud4_store_rmode_mock_20261213.jpg"))


def font(px):
    return ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", px)


def row(items, title):
    w = max(i.width for i, _ in items)
    h = max(i.height for i, _ in items)
    o = Image.new("RGB", (len(items) * (w + 10), h + 28), (22, 22, 26))
    d = ImageDraw.Draw(o)
    for k, (im, lab) in enumerate(items):
        o.paste(im, (k * (w + 10), 28))
        d.text((k * (w + 10) + 4, 3), title + " — " + lab, fill=(232, 232, 238), font=font(18))
    return o


def sc(im, k):
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)


def stack(rows, path):
    W = max(r.width for r in rows)
    H = sum(r.height + 10 for r in rows)
    o = Image.new("RGB", (W, H), (14, 14, 16))
    y = 0
    for r in rows:
        o.paste(r, (0, y))
        y += r.height + 10
    o.save(path, quality=90)
    return o.size


def pair(a, b, path, maxw=2400):
    """組の画（左 = ゲーム・右 = 見本）。縮めてから上に 40 画素の帯を足す"""
    if b.size != a.size:
        b = b.resize(a.size, Image.LANCZOS)
    o = Image.new("RGB", (a.width * 2 + 12, a.height), (12, 12, 16))
    o.paste(a, (0, 0))
    o.paste(b, (a.width + 12, 0))
    if o.width > maxw:
        o = o.resize((maxw, int(o.height * maxw / o.width)), Image.LANCZOS)
    p = Image.new("RGB", (o.width, o.height + 40), (12, 12, 16))
    p.paste(o, (0, 40))
    p.save(path, quality=90)


def main():
    nd, dd, od, pd = sys.argv[1:5]
    os.makedirs(od, exist_ok=True)
    os.makedirs(pd, exist_ok=True)
    I = lambda d, n: Image.open(os.path.join(d, "m_%03d.png" % n)).convert("RGB")   # noqa: E731
    new, old, rnew, rold = I(nd, 12), I(nd, 6), I(nd, 18), I(nd, 24)
    mock = Image.open(MOCK).convert("RGB").resize(new.size)
    rmock = Image.open(RMOCK).convert("RGB").resize(new.size)
    a = row([(old.crop((470, 740, 1220, 941)), "前"), (new.crop((470, 740, 1220, 941)), "今"), (mock.crop((470, 740, 1220, 941)), "見本")], "F1 スキル")
    b = row([(old.crop((1250, 0, 1672, 260)), "前"), (new.crop((1250, 0, 1672, 260)), "今（0.75 倍）"), (mock.crop((1250, 0, 1672, 260)), "見本")], "F2 ストア")
    c = row([(sc(old.crop((720, 52, 952, 120)), 2.2), "前"), (sc(new.crop((720, 52, 952, 120)), 2.2), "今"), (sc(mock.crop((720, 99, 952, 167)), 2.2), "見本（印の所）")], "F3 印 2.2 倍")
    print("F1F3", stack([a, b, c], os.path.join(od, "F1F3_closeups_1672.jpg")))
    r = row([(rold.crop((1100, 0, 1672, 560)), "前"), (rnew.crop((1100, 0, 1672, 560)), "今（枠 0.75・説明の欄は前の大きさ）"), (rmock.crop((1100, 0, 1672, 560)), "見本 rmode")], "F2 R の画面")
    r.save(os.path.join(od, "F2_rscreen_1672.jpg"), quality=90)
    full = Image.new("RGB", (new.width * 2 + 10, new.height + 30), (14, 14, 16))
    dr = ImageDraw.Draw(full)
    full.paste(new, (0, 30))
    full.paste(mock, (new.width + 10, 30))
    dr.text((6, 4), "今（HUD4b 段 F・xgear.CCHudMock 1・夜・1672×941）", fill=(232, 232, 238), font=font(18))
    dr.text((new.width + 16, 4), "見本 hud4_store_icons_v5_mock", fill=(232, 232, 238), font=font(18))
    full.save(os.path.join(od, "F0_full_vs_mock_1672.jpg"), quality=88)
    # 昼: すりガラスのはみ出し（赤 = 形の外で背景と違う画素）
    L = lambda n: np.asarray(I(dd, n)).astype(float)   # noqa: E731
    bg, bg2 = L(18), L(20)
    mot = np.abs(bg - bg2).max(axis=2) > 3
    for x, y in ((4, 6), (10, 12)):
        mot |= np.abs(L(x) - L(y)).max(axis=2) > 3
    sh = np.asarray(Image.fromarray(((np.abs(L(12) - bg).max(axis=2) > 3) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0

    def paint(n):
        X = L(n)
        dm = (np.abs(X - bg).max(axis=2) > 3) & ~sh & ~mot
        o = X.copy()
        o[dm] = o[dm] * 0.25 + np.array([255, 30, 30]) * 0.75
        return Image.fromarray(o.astype(np.uint8))
    A, B = paint(2), paint(8)
    boxes = [(560, 0, 1360, 130), (0, 830, 600, 1075), (0, 90, 440, 330), (1340, 0, 1920, 240), (1540, 740, 1920, 1080)]
    rows = []
    for bx in boxes:
        x, y = A.crop(bx), B.crop(bx)
        k = min(1.0, 940 / x.width)
        x, y = sc(x, k), sc(y, k)
        rr = Image.new("RGB", (x.width * 2 + 10, x.height), (30, 0, 0))
        rr.paste(x, (0, 0))
        rr.paste(y, (x.width + 10, 0))
        rows.append(rr)
    o = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 8 for r in rows) + 40), (20, 20, 24))
    dr = ImageDraw.Draw(o)
    dr.text((8, 6), "F4 すりガラスのはみ出し（赤 = 板の形の外で背景と違う画素）左 = 前の作り（xgear.CCHudBrushFix 0）・右 = 直し（1）・同じラン 1920×1080 昼", fill=(235, 235, 240), font=font(20))
    y = 40
    for rr in rows:
        o.paste(rr, (0, y))
        y += rr.height + 8
    o.save(os.path.join(od, "F4_bleed_before_after.jpg"), quality=90)
    # 批評役の組（左 = ゲーム・右 = 見本）
    pair(new, mock, os.path.join(pd, "Fp1_full.jpg"))
    pair(new.crop((470, 740, 1220, 941)), mock.crop((470, 740, 1220, 941)), os.path.join(pd, "Fp2_skills.jpg"))
    pair(sc(new.crop((1250, 0, 1672, 260)), 2), sc(mock.crop((1250, 0, 1672, 260)), 2), os.path.join(pd, "Fp3_store.jpg"))
    pair(sc(new.crop((700, 45, 972, 125)), 3), sc(mock.crop((700, 92, 972, 172)), 3), os.path.join(pd, "Fp4_marks.jpg"))
    pair(rnew.crop((1100, 0, 1672, 560)), rmock.crop((1100, 0, 1672, 560)), os.path.join(pd, "Fp5_rscreen.jpg"))
    mk = Image.open(MOCK).convert("RGB").resize((1920, 1080))

    def glass(n):
        fr = I(dd, n)
        ims = [fr.crop(bx) for bx in boxes]
        mims = [mk.crop(bx) for bx in boxes]
        W = max(i.width for i in ims)
        H = sum(i.height + 8 for i in ims)
        a2 = Image.new("RGB", (W, H), (12, 12, 16))
        b2 = Image.new("RGB", (W, H), (12, 12, 16))
        yy = 0
        for i, m in zip(ims, mims):
            a2.paste(i, (0, yy))
            b2.paste(m, (0, yy))
            yy += i.height + 8
        return a2, b2
    a2, b2 = glass(8)
    pair(a2, b2, os.path.join(pd, "Fp6_glass_day.jpg"))
    a2, b2 = glass(2)
    pair(a2, b2, os.path.join(pd, "Fp9_neg_glass_day.jpg"))
    print("組の画 7 枚")


if __name__ == "__main__":
    main()
