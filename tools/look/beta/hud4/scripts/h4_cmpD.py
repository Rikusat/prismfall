# -*- coding: utf-8 -*-
"""HUD4 段 D（作戦会議）の比べの画（左 = ゲーム・右 = 見本）と陰性対照。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_cmpD.py <出力の置き場>
入力（C:/xgear_tools/hud4）: SH_MOCK（見本の場面 xgear.CCHudMock 5 = 試合の上に会議）・SH_REAL（導線の中で会議のリグ = 実キーの枚 meet_*.png）
見本 = assets/ui/core_conquest/hud4_meeting/ref/XGEAR_HUD4_meeting_mock.jpg（1920 × 1080）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_meeting", "ref", "XGEAR_HUD4_meeting_mock.jpg")
SH = "C:/xgear_tools/hud4"
CFG = {"SH_MOCK": "shot_Dm6", "MOCK": 8, "SH_REAL": "shot_Dr6"}


def font(px):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc"):
        try:
            return ImageFont.truetype(p, px)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def pair(g, m, title, lab=("ゲーム（左）", "見本（右）")):
    if m.size != g.size:
        m = m.resize(g.size, Image.LANCZOS)
    th = 40
    out = Image.new("RGB", (g.width * 2 + 12, g.height + th), (12, 12, 16))
    out.paste(g, (0, th))
    out.paste(m, (g.width + 12, th))
    d = ImageDraw.Draw(out)
    d.text((8, 6), "%s ｜ %s" % (title, lab[0]), fill=(255, 255, 255), font=font(24))
    d.text((g.width + 20, 6), lab[1], fill=(255, 255, 255), font=font(24))
    return out


def crop1080(im, box):
    w, h = im.size
    k = h / 1080.0
    x0, y0, x1, y1 = box
    return im.crop((int(w / 2 + (x0 - 960) * k), int(y0 * k), int(w / 2 + (x1 - 960) * k), int(y1 * k)))


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    m = Image.open(REF).convert("RGB")
    g = Image.open(os.path.join(SH, CFG["SH_MOCK"], "m_%03d.png" % CFG["MOCK"])).convert("RGB")
    outs = []
    outs.append(("D1_meeting_full.jpg", pair(g, m.resize(g.size, Image.LANCZOS), "D1 作戦会議 1672×941（見本の場面 5 = 見本の絵に近い線・ステッカー・ポインター・1 チーム 4 人）")))
    # D2 = 左の列（チーム・ステッカー・操作）と右の列（ロール・準備完了）と上（見出し・時計）
    parts = [((20, 20, 450, 1050), "左の列"), ((1460, 150, 1900, 1010), "右の列"), ((460, 20, 1460, 140), "上（見出し）"), ((1560, 30, 1880, 140), "上（時計）")]
    cols = []
    for box, lb in parts:
        gc, mc = crop1080(g, box), m.crop(box).resize(crop1080(g, box).size, Image.LANCZOS)
        cols.append((gc, mc, lb))
    hmax = max(c[0].height for c in cols[:2])
    wsum = sum(c[0].width * 2 + 16 for c in cols[:2])
    D2 = Image.new("RGB", (wsum, hmax + 40), (12, 12, 16))
    d = ImageDraw.Draw(D2)
    x = 0
    for gc, mc, lb in cols[:2]:
        D2.paste(gc, (x, 40)); D2.paste(mc, (x + gc.width + 6, 40))
        d.text((x + 4, 6), "%s: ゲーム" % lb, fill=(255, 255, 120), font=font(20))   # 列ごとに「ゲーム」「見本」（批評役 D 1 回目 = 見出しが紛らわしい）
        d.text((x + gc.width + 10, 6), "%s: 見本" % lb, fill=(180, 220, 255), font=font(20))
        x += gc.width * 2 + 16
    outs.append(("D2_columns.jpg", D2))
    D2b = Image.new("RGB", (max(cols[2][0].width * 2 + 12, 10), cols[2][0].height + cols[3][0].height + 90), (12, 12, 16))
    d = ImageDraw.Draw(D2b)
    d.text((4, 4), "上: 見出しと時計 ｜ ゲーム（左）・見本（右）", fill=(255, 255, 120), font=font(20))
    D2b.paste(cols[2][0], (0, 36)); D2b.paste(cols[2][1], (cols[2][0].width + 12, 36))
    D2b.paste(cols[3][0], (0, 50 + cols[2][0].height)); D2b.paste(cols[3][1], (cols[3][0].width + 12, 50 + cols[2][0].height))
    outs.append(("D2b_title_timer.jpg", D2b))
    # D3 = 盤面の拡大
    bx = (470, 150, 1450, 1018)
    outs.append(("D3_board.jpg", pair(crop1080(g, bx), m.crop(bx).resize(crop1080(g, bx).size, Image.LANCZOS), "D3 盤面（真上から写した盤面 B・線・ステッカー・ポインター）")))
    # D4 = 実キーの会議（導線の中・会議のリグ）の線とステッカーが残った枚 = 本当の画面
    rp = os.path.join(SH, CFG["SH_REAL"], "meet_5_marks.png")
    if os.path.exists(rp):
        r = Image.open(rp).convert("RGB")
        outs.append(("D4_real_meeting.jpg", pair(r, m.resize(r.size, Image.LANCZOS), "D4 本当の会議（導線の中・実キーのリグ = 札 3・線・ステッカー 2・ポインター）", ("ゲーム（左・実キー）", "見本（右）"))))
        # D5 = 動きごとの枚（開いた → 置いた → 線 → 消した → C → 残した → 準備完了）
        names = ["meet_0_open", "meet_1_sticker", "meet_2a_drag", "meet_2_line", "meet_2b_undo", "meet_3_erased", "meet_4_cleared", "meet_5_marks", "meet_6_ready"]
        labs = ["開いた", "2 → 置いた", "左の長押しで描いている（指先の輪）", "離した = 線と矢印", "Z = 線を戻した", "線 2 → 右クリックでステッカーを消した", "5 → C で全部", "線 1・ステッカー 2", "Space = 準備完了（残り 5）"]
        tw, th_ = 560, 315
        D5 = Image.new("RGB", (tw * 3 + 16, (th_ + 30) * 3 + 40), (12, 12, 16))
        d = ImageDraw.Draw(D5)
        d.text((8, 6), "D5 実キーのリグの動き（全部ゲームの枚・導線の中・Screenshots/XGearAuto の meet_*.png）", fill=(255, 255, 255), font=font(24))
        for i, (nm, lb) in enumerate(zip(names, labs)):
            p = os.path.join(SH, CFG["SH_REAL"], nm + ".png")
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert("RGB")
            im = crop1080(im, (470, 150, 1450, 1018)) if i not in (0, 8) else im
            x, y = (i % 3) * (tw + 8), 40 + (i // 3) * (th_ + 30)
            kk = min(tw / im.width, th_ / im.height)   # 縦横比を保つ（批評役 D 2 回目 = 盤面が横に伸びて見えた）
            im = im.resize((int(im.width * kk), int(im.height * kk)), Image.LANCZOS)
            D5.paste(im, (x + (tw - im.width) // 2, y + 26))
            d.text((x + 4, y + 2), "%d. %s" % (i + 1, lb), fill=(255, 255, 120), font=font(18))
        outs.append(("D5_rig_steps.jpg", D5))
    # 陰性対照（わざと崩した）: 見出しを赤へ・右の列（ロールの札）を左右反転・盤面の絵を 90° 回す・時計の数を消す
    bad = g.copy()
    W, H = bad.size
    k = H / 1080.0
    tb = (int(W / 2 + (780 - 960) * k), int(30 * k), int(W / 2 + (1140 - 960) * k), int(125 * k))
    t = bad.crop(tb)
    r_, g_, b_ = t.split()
    bad.paste(Image.merge("RGB", (b_, g_, r_)), tb[:2])
    rb = (int(W / 2 + (1470 - 960) * k), int(190 * k), int(W / 2 + (1890 - 960) * k), int(860 * k))
    bad.paste(bad.crop(rb).transpose(Image.FLIP_LEFT_RIGHT), rb[:2])
    bb = (int(W / 2 + (550 - 960) * k), int(182 * k), int(W / 2 + (1370 - 960) * k), int(1002 * k))
    bad.paste(bad.crop(bb).rotate(90), bb[:2])
    nb = (int(W / 2 + (1775 - 960) * k), int(55 * k), int(W / 2 + (1850 - 960) * k), int(118 * k))
    bad.paste((12, 16, 26), nb)
    outs.append(("D9_negative.jpg", pair(bad, m.resize(g.size, Image.LANCZOS), "D9 （陰性対照・わざと崩した）")))
    for nm, im in outs:
        p = os.path.join(od, nm)
        im.save(p, quality=88)
        print(p, im.size, os.path.getsize(p) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
