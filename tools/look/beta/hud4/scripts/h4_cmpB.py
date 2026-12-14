# -*- coding: utf-8 -*-
"""HUD4 段 B（ストアのガワ）の比べの画（左 = ゲーム・右 = 見本）と陰性対照・チームの色の口の並べ。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_cmpB.py <出力の置き場>
入力（C:/xgear_tools/hud4）:
  shot_Bs3（build_h4o・8 秒ごとの段 = 0 R の画面の見本 青 / 1 開いた状態の一覧 + 左の輪 / 2 同 + 右の白い輪 / 3 閉じた時の予約 / 4 R の画面の見本 赤 / 5 段 A の見本 色 0 / 6 同 色 1）
  shot_Bfly2（build_h4n・予約の動きを 20 倍遅く・1 秒ごと）・shot_Brig2（build_h4n・実キーのリグ・1 秒ごと = 選んだだけの白い枠）
見本 = assets/ui/core_conquest/hud4_store/ref（rmode・reserve_motion・shell_check）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_store", "ref")
SH = "C:/xgear_tools/hud4"


def font(px):
    for p in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc"):
        try:
            return ImageFont.truetype(p, px)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def img(run, n):
    p = os.path.join(SH, run, "m_%03d.png" % n)
    if not os.path.exists(p):
        p = p[:-4] + ".jpg"
    return Image.open(p).convert("RGB")


def pair(g, m, title, lab=("ゲーム（左）", "見本（右）")):
    if m.size != g.size:
        m = m.resize(g.size, Image.LANCZOS)
    th = 40
    out = Image.new("RGB", (g.width * 2 + 12, g.height + th), (12, 12, 16))
    out.paste(g, (0, th))
    out.paste(m, (g.width + 12, th))
    d = ImageDraw.Draw(out)
    f = font(24)
    d.text((8, 6), "%s ｜ %s" % (title, lab[0]), fill=(255, 255, 255), font=f)
    d.text((g.width + 20, 6), lab[1], fill=(255, 255, 255), font=f)
    return out


def label(im, s, px=20):
    d = ImageDraw.Draw(im)
    f = font(px)
    d.rectangle((0, 0, im.width, px + 8), fill=(0, 0, 0))
    d.text((6, 3), s, fill=(255, 255, 120), font=f)
    return im


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    m_r = Image.open(os.path.join(REF, "hud4_store_rmode_mock_20261213.jpg")).convert("RGB")
    m_mo = Image.open(os.path.join(REF, "hud4_store_reserve_motion_20261213.jpg")).convert("RGB")
    m_sh = Image.open(os.path.join(REF, "XGEAR_HUD4_store_shell_check.jpg")).convert("RGB")
    outs = []
    # B1 = R の画面の全体（1672 × 941・見本の場面 xgear.CCHudMock 2 = 950 HSH・1 番 RESERVED #1・2 番を左長押し 60 %）
    g1 = img("shot_Bs5", 4)
    outs.append(("B1_rscreen_1672.jpg", pair(g1, m_r, "B1 R のストアの画面 1672×941（見本の場面）")))
    # B2 = ストアの拡大（品の枠・説明の欄）
    b = (1230, 30, 1672, 560)
    outs.append(("B2_store_closeup.jpg", pair(g1.crop(b).resize(((b[2] - b[0]) * 3 // 2, (b[3] - b[1]) * 3 // 2), Image.LANCZOS),
                                             m_r.crop(b).resize(((b[2] - b[0]) * 3 // 2, (b[3] - b[1]) * 3 // 2), Image.LANCZOS), "B2 ストアの拡大")))
    # B3 = 枠の状態（見本 = 部品の下見 shell_check の並び）: 上 = 閉じた時（ふつう・選んだ・買えない・買った後・予約中）/ 下 = R の画面（左の輪・右の白い輪・予約の口）
    def slot(run, n, k, s=1.0):
        # 品 k（0〜2）の枠 + 値段（線の箱の左 = 1258 + 135 k・1672 × 941）
        x0 = 1250 + 135 * k
        return img(run, n).crop((x0, 92, x0 + 140, 250))
    tiles = [(slot("shot_Bs5", 24, 0), "ふつう"), (slot("shot_Brig2", 5, 0), "選んだ = 白い枠"), (slot("shot_Bs5", 24, 1), "買えない = 暗い"),
             (slot("shot_Bs5", 8, 2), "買った後"), (slot("shot_Bs5", 24, 2), "予約中")]
    row2 = [(slot("shot_Bs5", 8, 0), "左長押し = 自チームの色"), (slot("shot_Bs5", 16, 0), "右長押し = 白")]
    rs = img("shot_Bs5", 8).crop((40, 595, 310, 712))
    W, Hh = 5 * 220 + 40, 2 * 260 + 30
    gb = Image.new("RGB", (W, Hh), (10, 12, 18))
    for i, (t, s) in enumerate(tiles):
        gb.paste(label(t.resize((210, 238), Image.LANCZOS), s, 16), (10 + i * 220, 10))
    for i, (t, s) in enumerate(row2):
        gb.paste(label(t.resize((210, 238), Image.LANCZOS), s, 16), (10 + i * 220, 280))
    gb.paste(label(rs.resize((540, 235), Image.LANCZOS), "予約の口（左下・空の口 = 0.4）", 16), (10 + 2 * 220 + 20, 280))
    ms = m_sh.resize((W, int(m_sh.height * W / m_sh.width)), Image.LANCZOS)
    msb = Image.new("RGB", (W, max(Hh, ms.height)), (10, 12, 18))
    msb.paste(ms, (0, 0))
    gbb = Image.new("RGB", msb.size, (10, 12, 18))
    gbb.paste(gb, (0, 0))
    outs.append(("B3_slot_states.jpg", pair(gbb, msb, "B3 枠の状態", ("ゲーム（左・品の枠と予約の口を切り抜いて並べた）", "部品の下見 shell_check（右）"))))
    # B4 = 予約の動き（見本 = 4 枚の流れ）: 20 倍遅くした 1 秒ごとの枚から 4 枚（浮く・弧の初め・弧の終わり・口に入った）
    fr = [(4, "1. 浮いて光る（0〜150 ms）"), (7, "2. 弧で左下へ（150〜550 ms）"), (10, "3. 弧の後半"), (13, "4. 口に入る・元の枠は RESERVED")]
    q = []
    for n, s in fr:
        q.append(label(img("shot_Bfly4", n).resize((836, 470), Image.LANCZOS), s, 22))
    g4 = Image.new("RGB", (836 * 2 + 8, 470 * 2 + 8), (0, 0, 0))
    for i, t in enumerate(q):
        g4.paste(t, ((i % 2) * 844, (i // 2) * 478))
    outs.append(("B4_reserve_motion.jpg", pair(g4, m_mo, "B4 予約の動き（20 倍遅く撮った）")))
    # 陰性対照（わざと崩した）= B1 のゲームの画: 左 4 割の暗い幕を外す（明るく）・説明の欄を 80 画素下げる・2 番の輪を赤に・RESERVED を外して品の絵を戻す・予約の口を 300 画素右へ
    bad = g1.copy()
    left = bad.crop((0, 0, 668, 941))
    bad.paste(ImageEnhance.Brightness(left).enhance(2.4), (0, 0))
    info = bad.crop((1230, 255, 1660, 560))
    bad.paste((8, 10, 16), (1230, 255, 1660, 560))
    bad.paste(info.crop((0, 0, 430, 225)), (1230, 335))
    rg = bad.crop((1440, 130, 1520, 220))
    r, gg, bb = rg.split()
    bad.paste(Image.merge("RGB", (bb, gg, r)), (1440, 130))
    bad.paste(g1.crop((1528, 106, 1647, 224)), (1258, 106))
    slots = bad.crop((40, 595, 310, 712))
    bad.paste((10, 12, 20), (40, 595, 310, 712))
    bad.paste(slots, (340, 595))
    outs.append(("B9_negative.jpg", pair(bad, m_r, "B9 （陰性対照・わざと崩した）")))
    for nm, im in outs:
        p = os.path.join(od, nm)
        im.save(p, quality=88)
        print(p, im.size, os.path.getsize(p) // 1024, "KB")
    # Ric が決める用（批評役には渡さない）: HUD4 のチームの色の口 0 ↔ 1（同じランの段 5 と 6）・自チーム赤の R の画面
    a, b2 = img("shot_Bs5", 40), img("shot_Bs5", 50)
    reg = [(0, 20, 340, 310), (520, 0, 1150, 200), (0, 740, 520, 941)]
    rows = []
    for im, s in ((a, "xgear.CCHud4TeamTone 0（既定 = チームの青の候補 = 世界と同じ）"), (b2, "xgear.CCHud4TeamTone 1（部品の青 78, 184, 232・赤 232, 85, 114）")):
        r_ = Image.new("RGB", (340 + 630 + 520 + 20, 311 + 34), (10, 12, 18))
        x = 0
        for (x0, y0, x1, y1) in reg:
            r_.paste(im.crop((x0, y0, x1, y1)), (x, 34))
            x += (x1 - x0) + 10
        rows.append(label(r_, s, 20))
    tt = Image.new("RGB", (rows[0].width, rows[0].height * 2 + 6), (255, 255, 0))
    tt.paste(rows[0], (0, 0))
    tt.paste(rows[1], (0, rows[0].height + 6))
    p = os.path.join(od, "B5_teamtone_for_Ric.jpg")
    tt.save(p, quality=90)
    print(p, tt.size)
    p = os.path.join(od, "B6_rscreen_red.jpg")
    pair(img("shot_Bs5", 32), m_r, "B6 R の画面 自チーム赤（輪 = 自チームの色）").save(p, quality=88)
    print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
