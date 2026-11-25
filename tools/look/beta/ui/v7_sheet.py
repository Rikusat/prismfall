# -*- coding: utf-8 -*-
"""v7_sheet.py — Ric 2026-11-25（docs/78 §5z）の前と後を並べる（撮る口 8 / 9 の枚 = v_pre・v_post・v_dpre・v_dpost）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/v7_sheet.py <枚の dir> <場面> <出力.jpg> [--crops]
    場面 = m_020・s_3_ended・r_title・r_role・r_result など（撮る口の名前の後ろ）
    既定 = 4 枚（上 = 明るい所の前 / 後・下 = 暗い所の前 / 後・各 800×450）
    --crops = 読めるかを見る切り抜き（等倍）: 得点と時計・味方の一覧・自機の板・スキル・地図 を 明るい所の後 / 暗い所の後 で並べる
  前 = 見え 6 の今（中の濃さ 0.40・書体の組 1）/ 後 = Ric の判定（0.70・書体の組 7 = Kanit + IBM Plex）/ 暗い所 = 露出を下げた再現（xgear.CCShotDarkEV）
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            continue
    return ImageFont.load_default()


CROPS = [("得点と時計", (500, 0, 1100, 135)), ("味方の一覧", (0, 50, 220, 215)), ("自機の板", (0, 725, 470, 885)),
         ("スキル", (480, 755, 960, 885)), ("地図", (1310, 600, 1600, 895))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("scene")
    ap.add_argument("out")
    ap.add_argument("--crops", action="store_true")
    a = ap.parse_args()
    P = lambda k: os.path.join(a.dir, "%s_%s.png" % (k, a.scene))   # noqa: E731
    for k in ("v_pre", "v_post", "v_dpre", "v_dpost"):
        if not os.path.exists(P(k)):
            print("❌ 枚が無い: %s" % P(k))
            return 1
    F = font(22)
    if not a.crops:
        tiles = [("前（見え 6 の今 = 濃さ 0.40・書体 A）", "v_pre"), ("後（濃さ 0.70・Kanit + IBM Plex）", "v_post"),
                 ("暗い所 前", "v_dpre"), ("暗い所 後", "v_dpost")]
        W, H, L = 800, 450, 34
        sh = Image.new("RGB", (W * 2, (H + L) * 2), (16, 16, 22))
        d = ImageDraw.Draw(sh)
        for i, (lab, k) in enumerate(tiles):
            x, y = (i % 2) * W, (i // 2) * (H + L)
            sh.paste(Image.open(P(k)).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + L))
            d.text((x + 10, y + 5), "%s ｜ %s" % (lab, a.scene), fill=(235, 235, 245), font=F)
        sh.save(a.out, quality=90)
    else:
        B, D = Image.open(P("v_post")).convert("RGB"), Image.open(P("v_dpost")).convert("RGB")
        sx, sy = B.width / 1600.0, B.height / 900.0
        rows = []
        for lab, (x0, y0, x1, y1) in CROPS:
            box = (int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))
            rows.append((lab, B.crop(box), D.crop(box)))
        L = 30
        Wd = max(r[1].width for r in rows) * 2 + 12
        Ht = sum(r[1].height + L for r in rows)
        sh = Image.new("RGB", (Wd, Ht), (16, 16, 22))
        d = ImageDraw.Draw(sh)
        y = 0
        for lab, b, dk in rows:
            d.text((6, y + 4), "%s（等倍）｜ 左 = 明るい所の後 / 右 = 暗い所の後 ｜ %s" % (lab, a.scene), fill=(235, 235, 245), font=font(18))
            sh.paste(b, (0, y + L))
            sh.paste(dk, (b.width + 12, y + L))
            y += b.height + L
        sh.save(a.out, quality=92)
    print("✅ %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
