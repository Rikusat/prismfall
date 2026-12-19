# -*- coding: utf-8 -*-
"""DIST1 手順 4: 同じ機体の傾き（roll）の時間の線 = サーバー（運動を刻む = 確認部屋と同じ道）と、クライアントの他機（前 = 口 0 / 後 = 口 1）。
  使い方: py -3 -X utf8 mot_chart.py <net の置き場> <名札> <出す png> [--lag 0.26] [--t0 秒] [--len 秒]
  横 = クライアントの壁の時計（秒）。サーバーの線は遅れ（--lag）だけ右へずらす = クライアントが同じ姿を置く時刻。
"""
import re, sys, argparse
from PIL import Image, ImageDraw, ImageFont

R = re.compile(r"\[LA-MOTION\] gt=([-0-9.]+) wall=([0-9.]+) (\S*) team=(\d+) net=(\d+) px=(\d) roll=([-0-9.]+) pitch=([-0-9.]+)")
ap = argparse.ArgumentParser()
ap.add_argument("d"); ap.add_argument("tag"); ap.add_argument("out")
ap.add_argument("--lag", type=float, default=0.26); ap.add_argument("--t0", type=float, default=-1); ap.add_argument("--len", type=float, default=50)
ap.add_argument("--key", default="roll")
a = ap.parse_args()
ki = 7 if a.key == "roll" else 8   # 群 1 gt・2 wall・3 名札・4 team・5 net・6 px・7 roll・8 pitch


def load(p, nets):
    out = []
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = R.search(ln)
        if m and m.group(3) == a.tag and int(m.group(5)) in nets:
            out.append((float(m.group(2)), int(m.group(6)), float(m.group(ki))))
    return out


sv = load(a.d + "/server.log", (0, 1))
cl = load(a.d + "/client.log", (3,))
t_first = cl[0][0]
# 口 1 → 0 の切り替えを 1 つ含む窓を選ぶ（指定が無ければ）
if a.t0 < 0:
    sw = [cl[i][0] for i in range(1, len(cl)) if cl[i - 1][1] == 1 and cl[i][1] == 0]
    t0 = (sw[0] - a.len / 2) if sw else t_first + 5
else:
    t0 = t_first + a.t0
t1 = t0 + a.len
W, H, L, Rm, T, B = 1600, 620, 90, 30, 70, 70
img = Image.new("RGB", (W, H), (252, 252, 250))
dr = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
    fs = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
except Exception:
    f = fs = ImageFont.load_default()
ymax = 24.0
X = lambda t: L + (t - t0) / (t1 - t0) * (W - L - Rm)
Y = lambda v: T + (ymax - v) / (2 * ymax) * (H - T - B)
# 口の段の背景（後 = 薄い青・前 = 薄い灰）
seg = []
for t, px, _v in cl:
    if t0 <= t <= t1:
        if not seg or seg[-1][2] != px:
            seg.append([t, t, px])
        seg[-1][1] = t
for s0, s1, px in seg:
    dr.rectangle([X(s0), T, X(s1), H - B], fill=(232, 240, 252) if px == 1 else (240, 240, 240))
    dr.text((X(s0) + 8, T + 6), "クライアント 後（口 1 = 届いた姿から作る）" if px == 1 else "クライアント 前（口 0）", fill=(60, 60, 60), font=fs)
for v in (-20, -10, 0, 10, 20):
    dr.line([L, Y(v), W - Rm, Y(v)], fill=(215, 215, 215), width=1)
    dr.text((10, Y(v) - 11), "%+d°" % v, fill=(90, 90, 90), font=fs)
for k in range(int(t1 - t0) // 5 + 1):
    x = X(t0 + 5 * k)
    dr.text((x - 8, H - B + 8), "%d" % (5 * k), fill=(90, 90, 90), font=fs)
dr.text((W // 2 - 60, H - 30), "秒（窓の頭から）", fill=(90, 90, 90), font=fs)


def poly(rows, shift, col, wid):
    pts = [(X(t + shift), Y(max(-ymax, min(ymax, v)))) for t, _px, v in rows if t0 <= t + shift <= t1]
    for i in range(1, len(pts)):
        if pts[i][0] - pts[i - 1][0] < 40:
            dr.line([pts[i - 1], pts[i]], fill=col, width=wid)


poly(sv, a.lag, (120, 120, 120), 5)       # サーバー = 太い灰
poly(cl, 0.0, (31, 99, 184), 3)           # クライアント = 青
dr.text((L, 18), "%s の%s（°）: 灰 = サーバー（運動を刻む = 確認部屋と同じ道・%.2f 秒の遅れをずらした）/ 青 = 網のクライアントが置いた他機" % (a.tag, "傾き" if a.key == "roll" else "機首", a.lag), fill=(30, 30, 30), font=f)
img.save(a.out)
print("✅", a.out, "窓 %.1f〜%.1f 秒・サーバー %d 行・クライアント %d 行" % (t0 - t_first, t1 - t_first, len(sv), len(cl)))
