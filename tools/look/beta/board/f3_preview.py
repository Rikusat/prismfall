# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26）: 組んだ下書きの 前（既定 = 切）/ 後（xgear.CCKitAsset 1606381815）を框ごとに左右へ並べる（assets/preview/CC/P11_*）。
  入力 = tools/look/beta/board/f3_cap.sh f3 の枚（C:/xgear_tools/board/<名前>/frame_<番号>_<框>_A.png / _B.png）
  py -3 -X utf8 tools/look/beta/board/f3_preview.py <撮った dir>"""
import glob
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview", "CC")
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 24)
CAP = sys.argv[1] if len(sys.argv) > 1 else r"C:/xgear_tools/board/f3_cap1"
W1 = 960

SHEETS = [
    ("P11_2_halo_before_after.jpg", "ハロー（支柱 32 を H1・途切れ目 8 を今の梁を延ばして繋ぐ・受けの石は支柱の頂の上だけ）", [
        ("ttl", "タイトルの背景"), ("topC", "上から（コアとハローの真上 150 m）"), ("hS", "目の高さ: 南の道（30 m の繋ぎ）の下から"),
        ("arcS", "南の道からハロー"), ("hP", "東の広場から支柱と北東の繋ぎ"), ("eyNE", "南西の外環から北東")]),
    ("P11_3_bridge_plinth_before_after.jpg", "可動橋の閂 E13・落とし口の襟 E14・台座 E2", [
        ("bar", "北東の橋の閂（台の側から）"), ("hatch", "落とし口の襟（コアの床から葉の頭を見上げる）"), ("brE", "南東の橋（外環の東から）"),
        ("plin", "南西の中州の台座（近く）"), ("isl", "南西の中州")]),
]


def find(name, st):
    c = sorted(glob.glob(os.path.join(CAP, "frame_*_%s_%s.png" % (name, st))))
    return c[0] if c else None


def lab(im, text, xy=(0, 0)):
    d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=F)
    d.rectangle([xy[0], xy[1], xy[0] + tw + 14, xy[1] + 36], fill=(10, 10, 16))
    d.text((xy[0] + 7, xy[1] + 3), text, fill=(255, 255, 255), font=F)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for fn, title, frames in SHEETS:
        rows = []
        for name, what in frames:
            a, b = find(name, "A"), find(name, "B") or find(name, "B1")
            if not a or not b:
                print("[F3-PREVIEW] 🔴 %s の枚が無い（A %s / B %s）" % (name, bool(a), bool(b)))
                continue
            ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
            h = int(ia.height * W1 / ia.width)
            ia, ib = ia.resize((W1, h), Image.LANCZOS), ib.resize((W1, h), Image.LANCZOS)
            row = Image.new("RGB", (2 * W1 + 8, h), (20, 20, 24))
            row.paste(lab(ia, "前（既定 = 今の見え）・" + what), (0, 0))
            row.paste(lab(ib, "後（組んだ下書き 1606381815）"), (W1 + 8, 0))
            rows.append(row)
        if not rows:
            continue
        head = Image.new("RGB", (rows[0].width, 44), (10, 10, 16))
        ImageDraw.Draw(head).text((10, 6), title, fill=(255, 220, 140), font=F)
        s = Image.new("RGB", (rows[0].width, 44 + sum(r.height + 6 for r in rows)), (20, 20, 24))
        s.paste(head, (0, 0))
        y = 44
        for r in rows:
            s.paste(r, (0, y))
            y += r.height + 6
        p = os.path.join(OUT, fn)
        s.save(p, quality=86)
        print("[F3-PREVIEW] %s（%d 行）" % (os.path.relpath(p, REPO), len(rows)))
    src = r"C:/xgear_tools/board/f3_parts/f3_parts_views.png"
    if os.path.exists(src):
        Image.open(src).convert("RGB").save(os.path.join(OUT, "P11_1_parts_views.jpg"), quality=88)
        print("[F3-PREVIEW] assets/preview/CC/P11_1_parts_views.jpg（部品 5 つの 4 面）")


if __name__ == "__main__":
    main()
