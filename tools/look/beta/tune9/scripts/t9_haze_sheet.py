# -*- coding: utf-8 -*-
"""tune9 段 2（docs/78 §5z-36）: もや（機体の写し）の前と後を 1 枚に並べる（行 = 場面・列 = 型 0 有り | 型 0 無し | 型 1 有り | 型 1 無し）。
   同じ行の 4 枚 = 撮る口 14 の同じ瞬間（時間を止めて口だけ替えた）。相手の行は、自機の窓の外でいちばん大きい「変わった塊」の周りを切る（t9_haze.py の haze_sum.txt）。
   py -3 -X utf8 t9_haze_sheet.py <型 0 の撮った dir> <型 0 の haze dir> <型 1 の撮った dir> <型 1 の haze dir> <出力 jpg>"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
s0, h0, s1, h1, out = sys.argv[1:6]
OWN = (500, 530, 1080, 880)   # 自機の窓（1600 × 900 の枚・追いカメラの自機）
CW, CH = 380, 229
ROWS = [("m_006", "own", "アサルトの E を使った（自機・紫のオーラ 6 秒）"), ("m_010", "own", "麻痺（自機）"), ("m_014", "own", "免疫（自機・麻痺の後 5 秒）"),
        ("m_016", "own", "減速（自機・相手のアンカーの中）"), ("m_020", "own", "封印 + 減速（自機）"), ("m_024", "own", "破甲（自機）"),
        ("m_006", "foe", "相手: アサルトの E + 破甲"), ("m_030", "foe", "相手: 減速（自機のアンカーの中）")]
fp = next((p for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/YuGothM.ttc") if os.path.exists(p)), None)
F = ImageFont.truetype(fp, 17) if fp else ImageFont.load_default()
Fs = ImageFont.truetype(fp, 14) if fp else ImageFont.load_default()


def blobs(hdir, nm):
    for ln in open(os.path.join(hdir, "haze_sum.txt"), encoding="utf-8"):
        f = ln.rstrip("\n").split("\t")
        if f[0] == nm:
            out_b = []
            for b in f[4].split(";") if len(f) > 4 and f[4] else []:
                a, r = b.split("@")
                x0y0, x1y1 = r.split("-")
                x0, y0 = map(int, x0y0.split(",")); x1, y1 = map(int, x1y1.split(","))
                out_b.append((int(a), x0, y0, x1, y1))
            return out_b
    return []


def box(hdir, nm, kind):
    if kind == "own":
        return OWN
    for a, x0, y0, x1, y1 in blobs(hdir, nm):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if OWN[0] <= cx <= OWN[2] and OWN[1] <= cy <= OWN[3]:
            continue   # 自機の窓の中の塊
        w, h = x1 - x0, y1 - y0
        mx, my = max(30, w // 2), max(30, h // 2)
        bx0, by0, bx1, by1 = max(0, x0 - mx), max(0, y0 - my), min(1600, x1 + mx), min(900, y1 + my)
        # 縦横を枠の比へ広げる（切った物を歪めない）
        tw = max(bx1 - bx0, (by1 - by0) * CW / CH); th = tw * CH / CW
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        return (int(max(0, cx - tw / 2)), int(max(0, cy - th / 2)), int(min(1600, cx + tw / 2)), int(min(900, cy + th / 2)))
    return None


W = 4 * CW + 3 * 4
sheet = Image.new("RGB", (W, 34 + len(ROWS) * (CH + 30)), (18, 18, 22))
dr = ImageDraw.Draw(sheet)
for i, t in enumerate(("型 0 もや 有り（前）", "型 0 もや 無し（後）", "型 1 もや 有り（前）", "型 1 もや 無し（後）")):
    dr.text((i * (CW + 4) + 8, 8), t, font=F, fill=(255, 230, 120) if "有り" in t else (160, 230, 255))
y = 34
for nm, kind, lab in ROWS:
    dr.text((8, y + 5), "%s（%s の同じ瞬間）" % (lab, nm), font=Fs, fill=(235, 235, 240))
    y += 26
    for ci, (sd, hd, st) in enumerate(((s0, h0, "on"), (s0, h0, "off"), (s1, h1, "on"), (s1, h1, "off"))):
        bx = box(hd, nm, kind)
        p = os.path.join(sd, "hz_%s_%s.png" % (st, nm))
        if bx is None or not os.path.exists(p):
            dr.text((ci * (CW + 4) + 10, y + CH // 2), "（相手が写っていない）", font=Fs, fill=(200, 120, 120))
            continue
        im = Image.open(p).convert("RGB").crop(bx).resize((CW, CH), Image.LANCZOS)
        sheet.paste(im, (ci * (CW + 4), y))
    y += CH + 4
sheet.save(out, quality=88)
print("出力", out, sheet.size, os.path.getsize(out) // 1024, "KB")
