# -*- coding: utf-8 -*-
"""HUD4 段 C（リスポーン待ち）の比べの画（左 = ゲーム・右 = 見本）と陰性対照。UE なし。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_cmpC.py <出力の置き場>
入力（C:/xgear_tools/hud4）: SH_STATES（8 秒ごとの段 = 0 A 自チーム青・赤のジャマー REON / 1 B 自チーム赤・青の敵 / 2 C 倒した相手なし）・
  SH_MOTION（見本の場面を xgear.CCResp4MockRun 1 で 10 → 0 と回し、xgear.CCResp4Slow 10 で遅くして 1 秒ごと）・SH_ENTER（入りの動き・遅くして 1 秒ごと）・SH_REAL（bot の試合で本当に倒された枚）
見本 = assets/ui/core_conquest/hud4_respawn/ref（mock_A・check・motion.mp4 → C:/xgear_tools/hud4/mp4C/f_NNN.png = 10 コマ/秒）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_respawn", "ref")
SH = "C:/xgear_tools/hud4"
# 🔴 撮った後に合わせる所（枚の番号）
CFG = {
    "SH_STATES": "shot_Cs2", "A": 4, "B": 10, "C": 18,
    "SH_MOTION": "shot_Cm1", "MOTION": [(0, 12), (7, 16), (10, 20), (15, 25)],   # （見本の mp4 のコマの時 × 10, ゲームの枚）= 8 明るい / 8 暗い / 7 に替わった所 / 7
    "SH_REAL": "shot_Cr1", "REAL": 22,
}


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
    d.rectangle((0, 0, im.width, px + 8), fill=(0, 0, 0))
    d.text((6, 3), s, fill=(255, 255, 120), font=font(px))
    return im


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    m_a = Image.open(os.path.join(REF, "XGEAR_HUD4_respawn_mock_A.jpg")).convert("RGB")
    m_ck = Image.open(os.path.join(REF, "XGEAR_HUD4_respawn_check.jpg")).convert("RGB")
    outs = []
    gA = img(CFG["SH_STATES"], CFG["A"])
    # C1 = 全体（1672 × 941・見本 mock_A 1920 × 1080 を同じ比へ）
    outs.append(("C1_respawn_full.jpg", pair(gA, m_a.resize(gA.size, Image.LANCZOS), "C1 リスポーン待ち 1672×941（A = 自チーム青・赤のジャマー REON に倒された）")))
    # C2 = 真ん中の拡大（見出し・台・輪・数・下段）
    W, H = gA.size
    b = (int(W * 0.25), int(H * 0.22), int(W * 0.75), int(H * 0.85))
    mb = (int(1920 * 0.25), int(1080 * 0.22), int(1920 * 0.75), int(1080 * 0.85))
    outs.append(("C2_center_closeup.jpg", pair(gA.crop(b), m_a.crop(mb).resize((b[2] - b[0], b[3] - b[1]), Image.LANCZOS), "C2 真ん中の拡大")))
    # C3 = B（自チーム赤・青の敵）と C（相手なし）= 確かめの画の B / C の段
    gB, gC = img(CFG["SH_STATES"], CFG["B"]), img(CFG["SH_STATES"], CFG["C"])
    half = (W // 2, H // 2)
    row = Image.new("RGB", (half[0] * 2 + 8, half[1]), (0, 0, 0))
    row.paste(label(gB.resize(half, Image.LANCZOS), "B: 自チーム赤・倒した敵 = 青", 18), (0, 0))
    row.paste(label(gC.resize(half, Image.LANCZOS), "C: 倒した相手が居ない（落下など）", 18), (half[0] + 8, 0))
    ck = m_ck.crop((0, 1150, 1920, 1730)).resize((row.width, int(580 * row.width / 1920)), Image.LANCZOS)
    ckb = Image.new("RGB", row.size, (12, 12, 16))
    ckb.paste(ck.crop((0, 0, row.width, min(row.height, ck.height))), (0, 0))
    outs.append(("C3_colors_B_C.jpg", pair(row, ckb, "C3 色の決まり B・C", ("ゲーム（左）", "確かめの画 respawn_check の B / C（右）"))))
    # C4 = 待ちの間の動き（数の替わり・弧・下段の点滅）= 見本の mp4 の同じ時のコマと並べる
    gm, mm = [], []
    for (mf, gf) in CFG["MOTION"]:
        gm.append(label(img(CFG["SH_MOTION"], gf).resize((640, 360), Image.LANCZOS), "ゲーム m_%03d" % gf, 16))
        mp = os.path.join(SH, "mp4C", "f_%03d.png" % (mf + 1))
        mm.append(label(Image.open(mp).convert("RGB").resize((640, 360), Image.LANCZOS), "見本 %.1f 秒" % (mf * 0.1), 16))
    G4 = Image.new("RGB", (640 * len(gm) + 8 * (len(gm) - 1), 360), (0, 0, 0))
    M4 = Image.new("RGB", G4.size, (0, 0, 0))
    for i in range(len(gm)):
        G4.paste(gm[i], (i * 648, 0))
        M4.paste(mm[i], (i * 648, 0))
    C4 = Image.new("RGB", (G4.width, 360 * 2 + 50), (12, 12, 16))
    d = ImageDraw.Draw(C4)
    d.text((8, 6), "C4 待ちの間の動き（数の替わり・弧・下段の点滅）｜ 上 = ゲーム（10 倍遅く撮った）/ 下 = 見本の mp4", fill=(255, 255, 255), font=font(24))
    C4.paste(G4, (0, 40))
    C4.paste(M4, (0, 40 + 360 + 10))
    outs.append(("C4_wait_motion.jpg", C4))
    # 陰性対照（わざと崩した）= C1 のゲームの画: 見出しを緑へ・右半分の暗い板を外す（明るく）・数を 120 画素下げる・弧を消す（輪の右下を暗く塗る）
    bad = gA.copy()
    tb = (int(W * 0.27), int(H * 0.22), int(W * 0.73), int(H * 0.38))
    t = bad.crop(tb)
    r, g, bb = t.split()
    bad.paste(Image.merge("RGB", (g, r, bb)), tb[:2])
    rh = bad.crop((W // 2 + int(W * 0.2), 0, W, H))
    bad.paste(ImageEnhance.Brightness(rh).enhance(2.2), (W // 2 + int(W * 0.2), 0))
    nb = (int(W * 0.46), int(H * 0.52), int(W * 0.54), int(H * 0.66))
    n = bad.crop(nb)
    bad.paste((12, 14, 22), nb)
    bad.paste(n, (nb[0], nb[1] + 120))
    bad.paste((14, 16, 24), (int(W * 0.50), int(H * 0.60), int(W * 0.565), int(H * 0.70)))
    outs.append(("C9_negative.jpg", pair(bad, m_a.resize(gA.size, Image.LANCZOS), "C9 （陰性対照・わざと崩した）")))
    if CFG["SH_REAL"]:
        gr = img(CFG["SH_REAL"], CFG["REAL"])
        outs.append(("C5_real_death.jpg", pair(gr, m_a.resize(gr.size, Image.LANCZOS), "C5 bot の試合で本当に倒された時", ("ゲーム（左・本当の倒れ）", "見本（右）"))))
    for nm, im in outs:
        p = os.path.join(od, nm)
        im.save(p, quality=88)
        print(p, im.size, os.path.getsize(p) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
