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
    "SH_STATES": "shot_Cs4", "A": 4, "B": 10, "C": 18, "TT1_A": 26, "TT1_B": 34,   # 段 3 = xgear.CCHud4TeamTone 1（部品の青と赤）
    "SH_MOTION": "shot_Cm1", "MOTION": [(0, 12), (7, 16), (10, 20), (15, 25)],   # （見本の mp4 のコマの時 × 10, ゲームの枚）= 8 明るい / 8 暗い / 7 に替わった所 / 7
    "SH_REAL": "shot_Cr1", "REAL": 22,
    "SH_RIG": "shot_Crig4", "RIG": 12,   # 待ちの間に R（実キーのリグ xgear.CCStoreRig 2）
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


def lum99(im, box):
    import numpy as np
    a = np.asarray(im.convert("RGB").crop(box)).astype(float)
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return float(np.percentile(L, 99))


def trough(v):
    # 最初の谷の位置（コマ）= 3 点の放物線で細かく
    for i in range(1, len(v) - 1):
        if v[i] <= v[i - 1] and v[i] <= v[i + 1]:
            d = v[i - 1] - 2 * v[i] + v[i + 1]
            return i + (0.5 * (v[i - 1] - v[i + 1]) / d if d else 0.0)
    return 0.0


def troughs(v):
    out = []
    for i in range(1, len(v) - 1):
        if v[i] <= v[i - 1] and v[i] < v[i + 1]:
            d = v[i - 1] - 2 * v[i] + v[i + 1]
            out.append(i + (0.5 * (v[i - 1] - v[i + 1]) / d if d else 0.0))
    return out


def blink_chart():
    # 下段「リスポーンします」の箱（画面の比 = 幅 0.40〜0.60・高さ 0.735〜0.785）の上位 1 % の輝度
    mv = []
    for i in range(1, 43):
        p = os.path.join(SH, "mp4C", "f_%03d.png" % i)
        if not os.path.exists(p):
            break
        im = Image.open(p)
        w, h = im.size
        mv.append(lum99(im, (int(w * 0.40), int(h * 0.735), int(w * 0.60), int(h * 0.785))))
    gv = []
    n = 1
    while True:
        p = os.path.join(SH, CFG["SH_MOTION"], "m_%03d.png" % n)
        if not os.path.exists(p):
            p = p[:-4] + ".jpg"
            if not os.path.exists(p):
                break
        im = Image.open(p)
        w, h = im.size
        gv.append(lum99(im, (int(w * 0.40), int(h * 0.735), int(w * 0.60), int(h * 0.785))))
        n += 1
    tm, tg = troughs(mv), troughs(gv)
    pm = (tm[-1] - tm[0]) / (len(tm) - 1) * 0.1 if len(tm) >= 2 else 0.0
    pg = (tg[-1] - tg[0]) / (len(tg) - 1) * 0.1 if len(tg) >= 2 else 0.0
    rm = min(mv) / max(mv)
    rg = min(gv) / max(gv)
    sh = (trough(mv) - trough(gv)) * 0.1   # ゲームを見本の最初の谷へ合わせてずらす秒
    # 絵（1600 × 620）: 横 = 秒 0〜4.2・縦 = 輝度 0〜255。見本 = 灰の破線 / ゲーム = 青の実線（色だけに頼らない）
    Wc, Hc = 1600, 620
    x0, x1, y0, y1 = 110, Wc - 40, 90, Hc - 90
    im = Image.new("RGB", (Wc, Hc), (14, 16, 22))
    d = ImageDraw.Draw(im)
    f = font(22)
    fs = font(18)

    def X(t):
        return x0 + (x1 - x0) * t / 4.2

    def Y(v):
        return y1 - (y1 - y0) * v / 255.0

    for v in (0, 64, 128, 192, 255):
        d.line((x0, Y(v), x1, Y(v)), fill=(40, 44, 54), width=1)
        d.text((x0 - 52, Y(v) - 11), "%d" % v, fill=(150, 156, 170), font=fs)
    for t in range(0, 5):
        d.line((X(t), y1, X(t), y1 + 6), fill=(150, 156, 170), width=1)
        d.text((X(t) - 14, y1 + 10), "%d 秒" % t, fill=(150, 156, 170), font=fs)
    pts = [(X(i * 0.1), Y(v)) for i, v in enumerate(mv)]
    for k in range(len(pts) - 1):
        if k % 2 == 0:
            d.line((pts[k], pts[k + 1]), fill=(190, 194, 204), width=2)
    gp = [(X(i * 0.1 + sh), Y(v)) for i, v in enumerate(gv) if 0 <= i * 0.1 + sh <= 4.2]
    d.line(gp, fill=(90, 170, 255), width=2)
    d.text((20, 14), "C6 下段「リスポーンします」の点滅 = 上位 1 % の輝度（0.1 秒ごと）", fill=(255, 255, 255), font=f)
    d.text((20, 48), "見本 = 灰の破線（mp4）/ ゲーム = 青の実線（10 倍遅く撮った枚・最初の谷へ %.2f 秒ずらした = 撮った瞬間の位相は合わせられない）" % sh, fill=(200, 204, 214), font=fs)
    d.text((x0, Hc - 40), "周期: 見本 %.2f 秒 / ゲーム %.2f 秒（決まり 1.6）｜ 暗い時 ÷ 明るい時: 見本 %.2f / ゲーム %.2f（字の不透明度 35 %% ↔ 100 %% = 光と下地込みの輝度）" % (pm, pg, rm, rg), fill=(230, 232, 238), font=fs)
    print("点滅: 周期 見本 %.2f / ゲーム %.2f 秒・比 見本 %.2f / ゲーム %.2f・ずらし %.2f 秒" % (pm, pg, rm, rg, sh))
    return im


def colat(im, box, kind):
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(float)
    x0, y0, x1, y1 = box
    t = a[y0:y1, x0:x1].reshape(-1, 3)
    if kind == "blue":
        t = t[(t[:, 2] > 150) & (t[:, 2] - t[:, 0] > 60)]
    else:
        t = t[(t[:, 0] > 170) & (t[:, 0] - t[:, 1] > 80)]
    if len(t) == 0:
        return (0, 0, 0)
    return tuple(int(v) for v in np.median(t, axis=0))


def teamtone(m_a, m_ck):
    # 真ん中の切り抜き（見出しの下半分・台・輪）を 既定 / 口 1 / 見本 で並べ、弧と見出しの色を数で添える
    g0, g1 = img(CFG["SH_STATES"], CFG["A"]), img(CFG["SH_STATES"], CFG["TT1_A"])
    W, H = g0.size
    K = H / 1080.0
    gb = (int(W / 2 - 300 * K), int(220 * K), int(W / 2 + 300 * K), int(760 * K))
    mb = (660, 220, 1260, 760)
    cw, chh = 600, 540
    tiles = [(g0.crop(gb).resize((cw, chh), Image.LANCZOS), "ゲーム 既定（xgear.CCHud4TeamTone 0）"),
             (g1.crop(gb).resize((cw, chh), Image.LANCZOS), "ゲーム 口 1（部品の青 78,184,232・赤 232,85,114）"),
             (m_a.crop(mb).resize((cw, chh), Image.LANCZOS), "見本 mock_A")]
    # 色の標本（1920 × 1080 の座標で: 弧の 3 時 = (1040〜1075, 580〜700)・見出し = (560〜1360, 260〜380)）
    def sx(im, b):
        w, h = im.size
        return (int(b[0] * w / 1920), int(b[1] * h / 1080), int(b[2] * w / 1920), int(b[3] * h / 1080))
    samples = []
    for im in (g0, g1, m_a):
        samples.append((colat(im, sx(im, (1040, 580, 1075, 700)), "blue"), colat(im, sx(im, (560, 260, 1360, 380)), "red")))
    out = Image.new("RGB", (cw * 3 + 20, chh + 130), (12, 12, 16))
    d = ImageDraw.Draw(out)
    d.text((8, 6), "C7 チームの色の口（Ric が決める・段 B の B5 と同じ口）= 弧と見出しの色", fill=(255, 255, 255), font=font(24))
    for i, (t, lb) in enumerate(tiles):
        out.paste(t, (i * (cw + 10), 44))
        d.text((i * (cw + 10) + 6, 44 + chh + 8), lb, fill=(255, 255, 120), font=font(18))
        ab, tr = samples[i]
        d.text((i * (cw + 10) + 6, 44 + chh + 40), "弧 RGB %d,%d,%d ｜ 見出し RGB %d,%d,%d" % (ab + tr), fill=(220, 224, 232), font=font(18))
    print("色: 既定 弧 %s 見出し %s / 口 1 弧 %s 見出し %s / 見本 弧 %s 見出し %s" % (samples[0][0], samples[0][1], samples[1][0], samples[1][1], samples[2][0], samples[2][1]))
    return out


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
    LBH = 28   # 札は枚の上の帯へ（枚に重ねない = 1 回目の批評役「上が切れて得点の枠が写っていない」）
    row = Image.new("RGB", (half[0] * 2 + 8, half[1] + LBH), (0, 0, 0))
    dr = ImageDraw.Draw(row)
    dr.text((6, 3), "B: 自チーム赤・倒した敵 = 青", fill=(255, 255, 120), font=font(18))
    dr.text((half[0] + 14, 3), "C: 倒した相手が居ない（落下など）", fill=(255, 255, 120), font=font(18))
    row.paste(gB.resize(half, Image.LANCZOS), (0, LBH))
    row.paste(gC.resize(half, Image.LANCZOS), (half[0] + 8, LBH))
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
    # C6 = 下段の点滅の明るさの曲線（見本の mp4 = 0.1 秒ごと / ゲーム = 10 倍遅く 1 秒ごと = 0.1 秒ごと）= 周期と深さを数で比べる
    outs.append(("C6_blink_curve.jpg", blink_chart()))
    # C7 = チームの色の口（Ric が決める）: 既定 xgear.CCHud4TeamTone 0 / 1（部品の青と赤）/ 見本
    if CFG.get("TT1_A"):
        outs.append(("C7_teamtone_for_Ric.jpg", teamtone(m_a, m_ck)))
    # C8 = 待ちの間に R（実キーのリグ）= ストアの画面が「倒されました」・数より上（見本 = 段 B の R の画面）
    if CFG.get("SH_RIG"):
        gr = img(CFG["SH_RIG"], CFG["RIG"])
        rm = Image.open(os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_store", "ref", "hud4_store_rmode_mock_20261213.jpg")).convert("RGB")
        outs.append(("C8_store_over_wait.jpg", pair(gr, rm.resize(gr.size, Image.LANCZOS), "C8 待ちの間に R でストア（実キーのリグ・倒れ中 13 / 13）", ("ゲーム（左）", "見本 = 段 B の R の画面（待ちの間の見本は無い）"))))
    for nm, im in outs:
        p = os.path.join(od, nm)
        im.save(p, quality=88)
        print(p, im.size, os.path.getsize(p) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
