# -*- coding: utf-8 -*-
"""RI1 段 1c: C: の空きが 15 GB の線を割ったので、この段で CC が撮って役目の済んだ PNG を JPG（q 95・間引きなし）へ替える（UE なし）。
  替える物 = C:\\xgear_tools\\ri1s1c\\ の中の、下の見（下書き・第 1 ラウンド）と実時間の連続コマだけ。批評と重さの画（JPG の並べた画）は作り終えている。
  残す物（PNG のまま）= 数の元（FCr・HCr・Pr・FNd・FNn・LK・HT・w0〜w3）・HUD の画素の基準の枚（c8*）・並べた画に使った R3 / R4 の枚・窓つきの枚。
  1 枚ごとに: JPG を書く → 開いて大きさが同じかを確かめる → PNG を消す。一覧 = C:\\xgear_tools\\ri1s1c\\PNG2JPG.tsv
使い方: py -3 -X utf8 png2jpg_s1c.py [--do]"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

R = r"C:\xgear_tools\ri1s1c"
DIRS = ["F1", "F2", "F3", "H1", "H2", "FC", "HC", "HCb", "P1", "P2", "R1", "R2", "C0", "C1", "Kdb", "Knr", "R1r", "R2r", "C0r", "C1r", "Kdbr", "Knrr", "R3", "R4"]
KEEP = {"R3": {"m_00288", "m_00094", "m_00299", "m_00155", "m_00219", "m_00171", "m_00076", "m_00173", "m_00040", "m_00088"},
        "R4": {"m_00287", "m_00094", "m_00059", "m_00155", "m_00074", "m_00171", "m_00076", "m_00173"}}


def one(p):
    q = p[:-4] + ".jpg"
    a = os.path.getsize(p)
    with Image.open(p) as im:
        sz = im.size
        im.convert("RGB").save(q, quality=95, subsampling=0)
    with Image.open(q) as j:
        j.load()
        if j.size != sz:
            return (p, a, -1)
    os.remove(p)
    return (p, a, os.path.getsize(q))


def main():
    files = []
    for d in DIRS:
        dd = os.path.join(R, "shot_" + d)
        for f in sorted(os.listdir(dd)):
            if f.lower().endswith(".png") and f[:-4] not in KEEP.get(d, set()):
                files.append(os.path.join(dd, f))
    tot = sum(os.path.getsize(p) for p in files)
    print("替える PNG %d 枚 ・ %.2f GB（%d フォルダ）" % (len(files), tot / 1073741824.0, len(DIRS)))
    if "--do" not in sys.argv:
        print("（--do なし = 替えていない）")
        return 0
    with ProcessPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(one, files, chunksize=8))
    bad = [r for r in rows if r[2] < 0]
    with open(os.path.join(R, "PNG2JPG.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("前の PNG\t前のバイト\tJPG のバイト\n")
        for r in rows:
            f.write("%s\t%d\t%d\n" % r)
    print("替えた %d 枚 ・ %.2f GB → %.2f GB ｜ 失敗 %d" % (len(rows) - len(bad), tot / 1073741824.0, sum(r[2] for r in rows if r[2] > 0) / 1073741824.0, len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
