# -*- coding: utf-8 -*-
"""DIST1 手順 2（Ric = board だけを消す・消す前に、古い REPORT が指している枚だけを縮めた写しで残す）:
  board_check.txt の「枚」「置き場（中の枚）」を、長辺 960 px の JPEG（品質 85）にして C:\\xgear_tools\\board_ref\\img\\<元の道> に写す。
  「枚でない」物（ログ・差分など・小さい）は、そのまま C:\\xgear_tools\\board_ref\\files\\<元の道> に写す（推し = 証拠の字を残す）。
  対応表 = C:\\xgear_tools\\board_ref\\map.tsv（元の道・写しの道・元の大きさ・写しの大きさ・指していた docs）。board の物は読むだけ（消さない・動かさない）。
  使い方: py -3 -X utf8 board_ref.py <board_check.txt>"""
import io
import os
import shutil
import sys

from PIL import Image

B = r"C:\xgear_tools\board"
OUT = r"C:\xgear_tools\board_ref"
IMG = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")
rows = [l.rstrip("\n").split("|") for l in io.open(sys.argv[1], encoding="utf-8") if l.startswith("  ") and "|" in l]
todo = []   # (種類, 元の道, 指していた docs)
for k, rel, srcs in rows:
    k = k.strip()
    p = os.path.join(B, rel.strip("\\"))
    if k == "枚":
        todo.append(("枚", p, srcs))
    elif k == "置き場":
        for r, _d, fs in os.walk(p):
            for f in sorted(fs):
                if f.lower().endswith(IMG):
                    todo.append(("枚", os.path.join(r, f), srcs))
    elif k == "枚でない":
        todo.append(("字", p, srcs))
seen = set()
map_rows = ["元の道\t写しの道\t元の大きさ\t写しの大きさ\t指していた docs"]
n_img = n_file = 0
s_src = s_dst = 0
bad = []
for kind, src, srcs in todo:
    if src in seen or not os.path.isfile(src):
        continue
    seen.add(src)
    rel = os.path.relpath(src, B)
    if kind == "枚":
        dst = os.path.join(OUT, "img", os.path.splitext(rel)[0] + ".jpg")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            im = Image.open(src).convert("RGB")
            w, h = im.size
            k = 960.0 / max(w, h)
            if k < 1.0:
                im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
            im.save(dst, quality=85)
            n_img += 1
        except Exception as e:  # noqa: BLE001
            bad.append("%s（%s）" % (src, e))
            continue
    else:
        dst = os.path.join(OUT, "files", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        n_file += 1
    a, b = os.path.getsize(src), os.path.getsize(dst)
    s_src += a
    s_dst += b
    map_rows.append("%s\t%s\t%d\t%d\t%s" % (src, dst, a, b, srcs))
io.open(os.path.join(OUT, "map.tsv"), "w", encoding="utf-8").write("\n".join(map_rows) + "\n")
print("[BOARD-REF] 枚 %d（縮めた写し）・字 %d（そのまま）｜ 元 %.2f GB → 写し %.3f GB ｜ 読めなかった %d ｜ 対応表 %s" % (n_img, n_file, s_src / 2 ** 30, s_dst / 2 ** 30, len(bad), os.path.join(OUT, "map.tsv")))
for x in bad[:10]:
    print("  🔴 読めなかった:", x)
