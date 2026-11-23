# -*- coding: utf-8 -*-
"""β P2（Ric 2026-11-24・docs/78 §5u）: Ric に出す並べの画を作る（撮る口 3 / 4 の枚から）。

  py -3 -X utf8 tools/look/beta/ui/glass_sheets.py <書体の比べの dir（撮る口 3）> <批評の枚の dir（撮る口 4）> <出す dir>

  P2_5_fonts_full.jpg  … 書体の候補 3 組 + 前（見え 3）を同じ瞬間の全画面で 2 × 2
  P2_6_fonts_zoom.jpg  … お手本の上中央 + 3 組の上の塊・自機の板・スキル（2 倍）
  P2_7_glass_before_after.jpg … 見え 3（前）↔ 見え 4（後）を場面ごとに左右（明るい結晶・撃ち合い・スキル・倒された時・終盤・決着）
  P2_8_blur_vs_noblur.jpg … ぼかしあり（α 0.40）↔ ぼかし無し（α 0.55）の上の塊（同じ瞬間・最も明るい枚）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
FONT = os.path.join(ROOT, "assets", "fonts", "cand", "mplus1p", "MPLUS1p-Medium.ttf")
REF = os.path.join(ROOT, "concept", "ref", "CORE_CONQUEST", "hud_goal_ref.png")


def fnt(px):
    return ImageFont.truetype(FONT, px)


def label(im, text, px=26, pad=8):
    out = Image.new("RGB", (im.size[0], im.size[1] + px + pad * 2), (14, 16, 24))
    ImageDraw.Draw(out).text((pad, pad - 2), text, fill=(255, 255, 255), font=fnt(px))
    out.paste(im, (0, px + pad * 2))
    return out


def grid(cells, cols, gap=6, bg=(0, 0, 0)):
    w = max(c.size[0] for c in cells)
    h = max(c.size[1] for c in cells)
    rows = (len(cells) + cols - 1) // cols
    out = Image.new("RGB", (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), bg)
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return out


def vstack(ims, gap=6):
    w = max(i.size[0] for i in ims)
    out = Image.new("RGB", (w, sum(i.size[1] for i in ims) + gap * (len(ims) - 1)), (0, 0, 0))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.size[1] + gap
    return out


def crop(im, box, k=1.0):
    W, H = im.size
    c = im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))
    return c.resize((int(c.size[0] * k), int(c.size[1] * k)), Image.LANCZOS) if k != 1.0 else c


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fd, cd, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    op = lambda d, n: Image.open(os.path.join(d, n)).convert("RGB")
    # ---- 書体（全画面 2 × 2）
    sc = "e_status_1.png"
    cells = [label(op(fd, "n_" + sc).resize((800, 450), Image.LANCZOS), "前 = 見え 3（Roboto + Noto Sans JP）"),
             label(op(fd, "g1_" + sc).resize((800, 450), Image.LANCZOS), "A = Tomorrow + M PLUS 1p（CC の推し = 既定）"),
             label(op(fd, "g2_" + sc).resize((800, 450), Image.LANCZOS), "B = Chakra Petch + Zen Kaku Gothic New"),
             label(op(fd, "g3_" + sc).resize((800, 450), Image.LANCZOS), "C = Barlow Semi Condensed + BIZ UDPGothic")]
    grid(cells, 2).save(os.path.join(out, "P2_5_fonts_full.jpg"), quality=90)
    # ---- 書体（拡大）
    ref = Image.open(REF).convert("RGB")
    rw, rh = ref.size
    rc = ref.crop((int(0.33 * rw), 0, int(0.67 * rw), int(0.06 * rh)))
    rc = rc.resize((int(rc.size[0] * 1.6), int(rc.size[1] * 1.6)), Image.LANCZOS)
    rows = [label(rc, "お手本（hud_goal_ref.png の上中央・1.6 倍）")]
    for pre, lab in (("g1_", "A Tomorrow + M PLUS 1p"), ("g2_", "B Chakra Petch + Zen Kaku Gothic New"), ("g3_", "C Barlow Semi Condensed + BIZ UDPGothic"), ("n_", "前 = 見え 3")):
        im = op(fd, pre + sc)
        parts = [crop(im, (0.33, 0.0, 0.67, 0.16), 1.6), crop(im, (0.0, 0.0, 0.16, 0.18), 1.6), crop(im, (0.0, 0.77, 0.23, 0.98), 1.6)]
        h = max(p.size[1] for p in parts)
        row = Image.new("RGB", (sum(p.size[0] for p in parts) + 12, h), (0, 0, 0))
        x = 0
        for p in parts:
            row.paste(p, (x, 0))
            x += p.size[0] + 6
        rows.append(label(row, lab + "（1.6 倍 = 上の塊・味方の一覧・自機の板）"))
    vstack(rows).save(os.path.join(out, "P2_6_fonts_zoom.jpg"), quality=90)
    # ---- 前と後（場面ごと）
    scenes = [("m_040.png", "ふだん"), ("e_fire_2.png", "撃ち合い"), ("e_skill_1.png", "スキル"), ("e_status_1.png", "状態が掛かった"),
              ("e_dead_1.png", "倒された時"), ("s_2_endgame.png", "終盤の帯"), ("s_3_ended.png", "決着")]
    rows = []
    for n, lab in scenes:
        if not os.path.exists(os.path.join(cd, "n_" + n)):
            continue
        a = op(cd, "n_" + n).resize((800, 450), Image.LANCZOS)
        b = op(cd, "g_" + n).resize((800, 450), Image.LANCZOS)
        rows.append(label(grid([a, b], 2), "%s ｜ 左 = 前（見え 3）・右 = 後（見え 4 = ガラスの板・言葉は印・書体 A）" % lab, 22))
    for i in range(0, len(rows), 4):
        vstack(rows[i:i + 4]).save(os.path.join(out, "P2_7_glass_before_after_%d.jpg" % (i // 4 + 1)), quality=88)
    # ---- ぼかしあり / なし（最も明るい枚）
    sb = "e_status_3.png" if os.path.exists(os.path.join(fd, "g1_e_status_3.png")) else sc
    a = crop(op(fd, "g1_" + sb), (0.0, 0.0, 0.70, 0.19), 1.3)
    b = crop(op(fd, "gx_" + sb), (0.0, 0.0, 0.70, 0.19), 1.3)
    vstack([label(a, "ぼかしあり（板の濃さ α 0.40）= 既定"), label(b, "ぼかし無し（α 0.55 = 同じ読みやすさに要る濃さ）")]).save(os.path.join(out, "P2_8_blur_vs_noblur.jpg"), quality=90)
    print("[GLASS-SHEETS] →", out, sorted(f for f in os.listdir(out) if f.startswith("P2_")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
