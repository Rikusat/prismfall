# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A の 4: チームの色で描く所を、自チーム青 / 赤で並べた画を作る（読むだけ・枚は C:/xgear_tools/tune5 の下）。
import os

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hud"))
B = "C:/xgear_tools/tune5/hud_t2_blue_win"
R = "C:/xgear_tools/tune5/hud_t2_red_win"


def font(sz):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def sheet(rows, cw, ch, out):
    F = font(18)
    lab = 26
    ncol = max(len(r) for r in rows)
    W, H = ncol * (cw + 4), len(rows) * (ch + lab + 4)
    im = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(im)
    for j, row in enumerate(rows):
        for i, (p, t) in enumerate(row):
            x, y = i * (cw + 4), j * (ch + lab + 4)
            d.text((x + 6, y + 3), t, font=F, fill=(235, 235, 235))
            if os.path.isfile(p):
                im.paste(Image.open(p).convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y + lab))
            else:
                d.text((x + 6, y + lab + 20), "（枚が無い = 未撮影）", font=F, fill=(255, 120, 120))
    im.save(out, quality=88)
    print(out, im.size)


S1 = [("cap", "サブ拠点の中（制圧の棒・拠点の灯・地図）"), ("sk_q0", "アサルト Q"), ("sk_e0", "アサルト E"), ("sk_f0", "アサルト F")]
S2 = [("sk_q1", "ディフェンダー Q（壁）"), ("sk_e2", "サポート E"), ("foe", "敵のスキルと射撃"), ("lowhp", "被弾が続いた後（体力が少ない）")]
rows = []
for S in (S1, S2):
    rows.append([(B + "/hm_t2_%s.png" % k, "自チーム青: " + t) for k, t in S])
    rows.append([(R + "/hm_t2_%s.png" % k, "自チーム赤: " + t) for k, t in S])
sheet(rows, 800, 450, os.path.join(OUT, "teamcolor_field.jpg"))

rows = [[("C:/xgear_tools/board/gate_flow_c3b/flow_4_result.png", "自チーム青・勝ち（導線のゲートのラン）"),
         ("C:/xgear_tools/tune5/flow_red_win/flow_4_result.png", "自チーム赤・勝ち"),
         ("C:/xgear_tools/tune5/flow_red_lose/flow_4_result.png", "自チーム赤・負け")],
        [("C:/xgear_tools/board/gate_flow_c3b/flow_3_match.png", "自チーム青・試合の中（bot の試合）"),
         ("C:/xgear_tools/tune5/flow_red_win/flow_3_match.png", "自チーム赤・試合の中"),
         ("C:/xgear_tools/tune5/flow_red_win/flow_5_tab.png", "自チーム赤・Tab の表")],
        [("C:/xgear_tools/board/gate_flow_c3b/flow_1_role.png", "自チーム青・ロール選択"),
         ("C:/xgear_tools/tune5/flow_red_win/flow_1_role.png", "自チーム赤・ロール選択"),
         ("C:/xgear_tools/tune5/flow_red_win/flow_2_count.png", "自チーム赤・出撃の秒読み")]]
sheet(rows, 800, 450, os.path.join(OUT, "teamcolor_result.jpg"))
