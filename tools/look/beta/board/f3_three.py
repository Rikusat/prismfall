# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26 05:23「宙に浮いた受けの石の数 = 0 を、上から見た図と P11_5 と同じ位置の前と後の画で見せる」）:
   同じ框を 既定（今のゲーム）/ 05:23 に Ric が見た下書き（梁の足 = 受けの石が支柱の無い所で宙に浮く）/ 後（受けの石を支柱の頂へ）で横に並べる。
   入力 = f3_cap.sh f3 の枚（C:/xgear_tools/board/<ラン>/frame_<番号>_<框>_<A|B>.png）
   py -3 -X utf8 tools/look/beta/board/f3_three.py <今のラン> <05:23 のラン>"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "assets", "preview", "CC")
BD = "C:/xgear_tools/board"
NOW = sys.argv[1] if len(sys.argv) > 1 else "f3_cap4"
PREV = sys.argv[2] if len(sys.argv) > 2 else "f3_cap3"
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)
FB = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 28)
W1 = 900


def find(run, fr, st):
    g = [p for p in glob.glob("%s/%s/frame_*_%s_%s.png" % (BD, run, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return sorted(g)[0] if g else None


def tile(path, text, w=W1):
    if path is None:
        im = Image.new("RGB", (w, int(w * 9 / 16)), (30, 26, 40))
        ImageDraw.Draw(im).text((20, 20), "（この框は撮っていない）", fill=(200, 200, 200), font=F)
    else:
        im = Image.open(path).convert("RGB")
        im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=F)
    d.rectangle([0, 0, tw + 14, 34], fill=(10, 10, 16))
    d.text((7, 3), text, fill=(255, 255, 255), font=F)
    return im


def sheet(name, title, rows, cols):
    """rows = [(框, 説明)]・cols = [(ラン, 状態, 見出し)]"""
    tiles = [[tile(find(run, fr, st), "%s｜%s" % (head, cap)) for (run, st, head) in cols] for (fr, cap) in rows]
    th = max(t.size[1] for r in tiles for t in r)
    W = len(cols) * W1 + (len(cols) + 1) * 8
    H = 56 + len(rows) * (th + 8) + 8
    S = Image.new("RGB", (W, H), (18, 16, 24))
    ImageDraw.Draw(S).text((12, 10), title, fill=(255, 255, 255), font=FB)
    y = 56
    for r in tiles:
        x = 8
        for t in r:
            S.paste(t, (x, y))
            x += W1 + 8
        y += th + 8
    p = os.path.join(OUT, name)
    S.save(p, quality=88)
    print("[F3-THREE] %s ← %d 行 × %d 列（%s）" % (os.path.relpath(p, REPO), len(rows), len(cols), " / ".join(c[2] for c in cols)))


def main():
    cols3 = [(NOW, "A", "既定（今のゲーム）"), (PREV, "B", "05:23 に見た下書き（梁の足が宙に浮く）"), (NOW, "B", "後（受けの石を支柱の頂へ）")]
    sheet("P11_7_corbels_three.jpg", "β F3 受けの石（Ric 05:23）= P11_5 と同じ位置: 既定 / 05:23 の下書き / 後（xgear.CCKitAsset 1606381815）",
          [("hS", "南の道の下から（P11_5 と同じ = frame_89_hS）"), ("arcS", "南の道からハロー"), ("hP", "東の広場から支柱")], cols3)
    cols2 = [(NOW, "A", "既定（今のゲーム）"), (NOW, "B", "後（受けの石を支柱の頂へ）")]
    sheet("P11_8_corbels_close.jpg", "β F3 受けの石を近くで: 南の道から途切れ目の両端の支柱の頂を見上げる（既定 / 後）",
          [("cbS", "東の端の柱（282.2°）"), ("cbS2", "西の端の柱（257.8°）")], cols2)


if __name__ == "__main__":
    main()
