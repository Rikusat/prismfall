# -*- coding: utf-8 -*-
"""HUD4 段 A の比べの画（左 = ゲーム・右 = 見本）と、わざと崩した陰性対照の画を作る。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_cmpA.py <出力の置き場>
入力 = C:/xgear_tools/hud4/shot_Ab・shot_Ar・shot_Ab720（h4_shot.sh の枚）・assets/ui/core_conquest/hud4*/ref の見本
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "ui", "core_conquest")
SH = "C:/xgear_tools/hud4"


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
    f = font(24)
    d.text((8, 6), "%s ｜ %s" % (title, lab[0]), fill=(255, 255, 255), font=f)
    d.text((g.width + 20, 6), lab[1], fill=(255, 255, 255), font=f)
    return out


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    g_b = Image.open(os.path.join(SH, "shot_Ab3", "m_068.png")).convert("RGB")
    g_r = Image.open(os.path.join(SH, "shot_Ar2", "m_035.png")).convert("RGB")
    g_d = Image.open(os.path.join(SH, "shot_Ab3", "m_020.png")).convert("RGB")
    g_720 = Image.open(os.path.join(SH, "shot_Ab720b", "m_045.png")).convert("RGB")
    m_store = Image.open(os.path.join(REF, "hud4_items", "ref", "XGEAR_HUD4_store_mock.jpg")).convert("RGB")
    m_g = Image.open(os.path.join(REF, "hud4", "ref", "XGEAR_HUD4_goal_roughG.png")).convert("RGB")
    m_team = Image.open(os.path.join(REF, "hud4_logo", "ref", "XGEAR_HUD4_role_logo_team_check.jpg")).convert("RGB")
    outs = []
    # A1 = 全体（1672 × 941・見本 hud4_store_icons_v5_mock）
    outs.append(("A1_full_1672.jpg", pair(g_b, m_store, "A1 全体 1672×941 自チーム青・見本の場面（xgear.CCHudMock 1）")))
    # A2 = 全体（1280 × 720・見本 hud4_roughG_clearglass）
    outs.append(("A2_full_1280.jpg", pair(g_720, m_g, "A2 全体 1280×720 自チーム青")))
    # A3 = 自チーム赤（味方の列・撃破の札・左下）= 見本 hud4_role_logo_v1_team_check の下の段（部品の上の味方の列 赤）
    gr = g_r.crop((0, 0, 360, 360)).resize((360, 360))
    mr = m_team.crop((378, 1040, 738, 1352)).resize((360, 312))
    canvas = Image.new("RGB", (360, 360), (12, 14, 24))
    canvas.paste(mr, (0, 24))
    outs.append(("A3_red_allies.jpg", pair(gr.resize((540, 540)), canvas.resize((540, 540)), "A3 自チーム赤 味方の列")))
    # A4 = 倒された場面（復帰の輪の台 = 倒した敵のロゴ）= 見本の下の段の復帰の輪
    gd = g_d.crop((686, 180, 986, 500))
    md = m_team.crop((744, 1078, 1092, 1292))
    md2 = Image.new("RGB", gd.size, (12, 14, 24))
    md.thumbnail(gd.size)
    md2.paste(md, ((gd.width - md.width) // 2, (gd.height - md.height) // 2))
    outs.append(("A4_respawn_killer.jpg", pair(gd.resize((450, 480)), md2.resize((450, 480)), "A4 倒された場面 復帰の輪の台")))
    # A5 = 明るい壁の前のすりガラス = 部品の zip の下見（XGEAR_HUD4_glass_preview.jpg の「明るい昼の上」= README の数で作った下見）
    g_br = Image.open(os.path.join(SH, "shot_Ab3", "m_040.png")).convert("RGB")
    pv = Image.open(os.path.join(REF, "hud4", "ref", "XGEAR_HUD4_glass_preview.jpg")).convert("RGB")
    pvb = pv.crop((955, 45, 1900, 575))
    outs.append(("A5_bright_glass.jpg", pair(g_br.resize((945, 530)), pvb, "A5 明るい壁の前のすりガラス", ("ゲーム（左）", "部品の下見「明るい昼の上」（右）"))))
    # 陰性対照（わざと崩した）= A1 のゲームの画: 味方の列を金色に塗る・品の絵 1 と 3 を入れ替える・得点の紋を 40 画素下げる・左下のパネルの線を消す（暗く塗る）
    bad = g_b.copy()
    al = bad.crop((0, 25, 300, 290))
    al = ImageEnhance.Color(al).enhance(0.0)
    gold = Image.new("RGB", al.size, (255, 196, 60))
    al = Image.blend(al, gold, 0.45)
    bad.paste(al, (0, 25))
    i1, i3 = bad.crop((1258, 106, 1377, 224)), bad.crop((1528, 106, 1647, 224))
    bad.paste(i3, (1258, 106))
    bad.paste(i1, (1528, 106))
    top = bad.crop((520, 0, 1150, 80))
    bad.paste((0, 0, 0), (520, 0, 1150, 40))
    bad.paste(top, (520, 40))
    pan = bad.crop((10, 735, 490, 905))
    pan = ImageEnhance.Brightness(pan).enhance(0.25)
    bad.paste(pan, (10, 735))
    outs.append(("A9_negative.jpg", pair(bad, m_store, "A9 （陰性対照・わざと崩した）")))
    for nm, im in outs:
        p = os.path.join(od, nm)
        im.save(p, quality=88)
        print(p, im.size, os.path.getsize(p) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
