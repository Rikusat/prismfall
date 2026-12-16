"""撃破の知らせ(SABLE 撃破)と、倒された時の札(SABLE に撃破された)の見本"""
import sys, math
sys.path.insert(0, '/home/claude/v3/src')
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import draw
from draw import Part, hexbar, BLUE, RED, WHITE, LW
from spec import to_node

FN = ImageFont.truetype('/home/claude/fonts/ChakraPetch-Italic-Bold.ttf', 30)
FJ = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 26)
FJs = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 24)

def plate(W, name='kill_notice'):
    """高さ 60。板 = 36 px の細い六角(両端 45° の尖り)+ 両端の節の線"""
    H = 60; y0, y1 = 12.0, 48.0; ym = 30.0; ch = 18.0
    ax0, ax1 = 34.0, W - 34.0
    p = Part(name, W, H)
    pts = hexbar(ax0, y0, ax1, y1, ch)
    p.L(pts, w=LW, closed=True)
    p.N(12.0, ym); p.N(W - 12.0, ym)
    p.L([(17.0, ym), (ax0, ym)], w=1.6)
    p.L([(W - 17.0, ym), (ax1, ym)], w=1.6)
    p.M(pts, grow=1.1)
    return p

def text_img(parts):
    """[(文字, font, 色)] を横に並べた画(RGBA)と幅"""
    pad = 14
    ws = []
    tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    for t, f, c in parts:
        b = tmp.textbbox((0, 0), t, font=f); ws.append(b[2] - b[0])
    W = sum(ws) + pad * (len(parts) - 1) + 8
    im = Image.new('RGBA', (int(W), 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for (t, f, c), w in zip(parts, ws):
        b = d.textbbox((0, 0), t, font=f)
        d.text((x - b[0], 25 - (b[1] + b[3]) / 2), t, font=f, fill=c + (255,))
        x += w + pad
    return im

def notice_rgba(parts, S=1.0):
    """板 + 字を 1 枚に。返り値 = (parts の画, mask, glint, 字の画, 幅)"""
    t = text_img(parts)
    W = int(t.width + 2 * 62)
    p = plate(W)
    return p, t, W

BLUR_K = 7
def comp(frame, blur, p, t, cx, cy, a=1.0, sx=1.0, wipe=1.0, line=1.0):
    """frame(float RGB)の (cx, cy) を中心に、板と字を合成する。a = 全体の濃さ / sx = 横の伸び / wipe = 字の見える割合 / line = 線の伸び"""
    im = p.render_parts(1); m = p.render_mask(1); g = p.render_glint(1)
    W, H = im.size
    if sx != 1.0:
        nw = max(2, int(W * sx))
        im = im.resize((nw, H), Image.LANCZOS); m = m.resize((nw, H), Image.LANCZOS)
        g = g.resize((nw, H), Image.LANCZOS) if g else None
        W = nw
    x0, y0 = int(cx - W / 2), int(cy - H / 2)
    ma = np.asarray(m)[..., 3:4] / 255. * a
    reg = frame[y0:y0 + H, x0:x0 + W]
    glass = (blur[y0:y0 + H, x0:x0 + W] * 0.94 + 255 * 0.06) * 0.72 + np.array([10, 14, 22]) * 0.28
    reg[:] = reg * (1 - ma) + glass * ma
    # 線は真ん中から外へ伸びる
    q = np.asarray(im).astype(np.float32); al = q[..., 3:4] / 255 * a
    if line < 1.0:
        xs = np.abs(np.arange(W) - W / 2) / (W / 2)
        al = al * (xs <= line)[None, :, None]
    if g is not None:
        gg = np.asarray(g).astype(np.float32); ga = gg[..., 3:4] / 255 * 0.55 * a
        reg[:] = reg * (1 - ga) + gg[..., :3] * ga
    reg[:] = reg * (1 - al) + q[..., :3] * al
    # 字(左から拭き出す)
    tq = np.asarray(t).astype(np.float32); tw, th = t.width, t.height
    tx, ty = int(cx - tw / 2), int(cy - th / 2) - 1
    tal = tq[..., 3:4] / 255 * a
    if wipe < 1.0:
        tal = tal * (np.arange(tw) <= wipe * tw)[None, :, None]
    frame[ty:ty + th, tx:tx + tw] = frame[ty:ty + th, tx:tx + tw] * (1 - tal) + tq[..., :3] * tal
