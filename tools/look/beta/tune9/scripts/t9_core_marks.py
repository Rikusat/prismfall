# -*- coding: utf-8 -*-
"""tune9 段 0-1: 画素の基準の「白飛びの芯」に数えた画素に印を付けた画（1 枚・読むだけ・登録しない）。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_core_marks.py <框の枚の dir（状態 A と類の色 B）> <出力.jpg>

  白飛びの芯 = tools/xgear_cc_freeze.py の ③ の決まりと同じ計器（tools/look/lb_gap.py の metrics の E1_core_area）
             = 空（類の色 0）を除いた面で V（RGB の最大）> 0.95 の画素の割合。8 框（AER）の中央値が線 1.5% と比べられる。
  印 = 芯の画素を、類（B の類の色）のまとまりで 4 色に塗る（見えやすいよう 3 画素ふくらませてから縮める）。元の枚を左・印を右に並べる。
    水色 = 光る物（光の縁・区画の輪・制圧の光の輪・結晶・コア）/ 橙 = 日の当たる遠景（岩・尾根・崖・草・雲・水）/ 紫 = 構造物（桟橋・橋・壁・遮蔽物ほか）/ 桃 = 床（路面・広場・拠点）/ 灰 = 類なし（類の地図の −1 = 類の色に無い画素）
    色 = 色の見え方の違いに耐える組である事を道具（dataviz の validate_palette・全部の組）で確かめた。明るさの帯はグラフ用 = 暗くした写真の上の印なので意図して外す。
  docs/80 §13「非発光面の白飛びの塊は目標 ≒ 0」に合わせ、光らない面（橙・紫・桃）だけで数えた芯も出す。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "look"))
import xgear_cc_freeze as F  # noqa: E402
import lb_gap as G  # noqa: E402

GROUPS = [("光る物（光の縁・輪・結晶・コア）", (43, 217, 254), ["GLOW_W", "GLOW_A", "GLOW_B", "ZONE", "MARK", "MARK2", "CRYSTAL", "CORE"]),
          ("日の当たる遠景（岩・尾根・崖・草・雲・水）", (255, 138, 0), ["ROCK", "RIDGE1", "RIDGE2", "RIDGE3", "CLIFF", "GRASS", "CLOUD", "WATER"]),
          ("構造物（桟橋・橋・壁・遮蔽物ほか）", (176, 124, 255), ["PIER", "BRIDGE", "WALL", "COVER", "TRIM", "CRADLE", "SUB", "RELAY", "RES", "MARKER"]),
          ("床（路面・広場・拠点）", (255, 61, 127), ["ROAD", "PLAZA", "ARENA", "BASE_A", "BASE_B"])]
OTHER = ("類なし（類の色に無い画素 = 空の輪・効果など）", (150, 150, 150))
WINC = ("自機の窓の内（自機の光る縁・足元の線）", (255, 255, 255))   # 🔴 自機の後ろから撮る框（chase）の画面の下 38%・横の中央 50% = xgear_cc_freeze の主色の決まりが除く「自機の窓」。類の色の枚（B）には自機が元の見えのまま写り、類の色に寄せて数えられる = 床や岩の物と取り違えないよう別に塗る   # 類の地図の −1。計器（xgear_cc_freeze ③）は空（0）だけを除く = −1 も面として数えている
NAME = {"MARKER": "目印", "ROAD": "路面", "PLAZA": "広場", "GRASS": "草", "CLIFF": "崖", "BRIDGE": "橋", "PIER": "桟橋", "WALL": "壁", "COVER": "遮蔽物",
        "TRIM": "縁取り", "GLOW_W": "白い光の縁", "GLOW_A": "青の光の縁", "GLOW_B": "赤の光の縁", "CRYSTAL": "結晶", "CORE": "コア", "CRADLE": "コアの台座",
        "BASE_A": "拠点 A", "BASE_B": "拠点 B", "SUB": "サブ拠点", "RELAY": "中継", "RES": "資源", "ROCK": "岩", "RIDGE1": "尾根 1", "RIDGE2": "尾根 2",
        "RIDGE3": "尾根 3", "CLOUD": "雲", "WATER": "水", "ARENA": "闘技場の床", "ZONE": "区画の光", "MARK": "制圧の光の輪", "MARK2": "制圧の光の輪 2"}
PW, PH = 600, 338
SS = 1


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r:
                continue
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def main():
    d, out = sys.argv[1], sys.argv[2]
    idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
    F_ = lambda n: ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", n)
    f_h, f_c, f_s = F_(22), F_(15), F_(13)
    rows = []
    kinds = F.frame_kinds()
    for n in F.AER:
        p, ip = F.frame_path(d, n, "A"), F.frame_path(d, n, "B")
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        e1 = G.metrics(rgb, valid, cm == 0, None)["E1_core_area"]
        V = rgb.max(-1).astype(np.float32) / 255.0
        surf = valid & (cm != 0)
        core = (V > 0.95) & surf
        win = np.zeros_like(core)
        H_, W_ = core.shape
        if kinds.get(n) == "chase":
            win[int(F.WIN_ROW0 * H_):, int(F.WIN_COL0 * W_):int(F.WIN_COL1 * W_)] = True
        nsurf = max(1, int(surf.sum()))
        gm = []
        for name, col, cls in GROUPS:
            m = core & ~win & np.isin(cm, [idx[c] for c in cls])
            gm.append((name, col, m))
        other = core & ~win & (cm == -1)
        wcore = core & win
        per_cls = sorted(((c, int((core & (cm == idx[c])).sum())) for c in G.GEOM_ORDER), key=lambda x: -x[1])
        tot = max(1, int(core.sum()))
        dim = (rgb.astype(np.float32) * 0.30).astype(np.uint8)
        mark = dim.copy()
        for name, col, m in gm + [(OTHER[0], OTHER[1], other), (WINC[0], WINC[1], wcore)]:
            mm = dilate(m, 3)
            mark[mm] = col
        a = Image.fromarray(rgb[..., :3]).resize((PW, PH), Image.LANCZOS)
        b = Image.fromarray(mark[..., :3]).resize((PW, PH), Image.LANCZOS)
        if win.any():
            db = ImageDraw.Draw(b)
            x0w, y0w, x1w = int(F.WIN_COL0 * PW), int(F.WIN_ROW0 * PH), int(F.WIN_COL1 * PW)
            for t in range(0, x1w - x0w, 12):
                db.line([(x0w + t, y0w), (min(x1w, x0w + t + 6), y0w)], fill=(255, 255, 255), width=2)
            for t in range(0, PH - y0w, 12):
                db.line([(x0w, y0w + t), (x0w, min(PH - 1, y0w + t + 6))], fill=(255, 255, 255), width=2)
                db.line([(x1w, y0w + t), (x1w, min(PH - 1, y0w + t + 6))], fill=(255, 255, 255), width=2)
        nsurf_out = max(1, int((surf & ~win).sum()))
        noem = sum(int(g[2].sum()) for g in gm[1:]) / float(nsurf_out)
        e1_out = float((core & ~win).sum()) / nsurf_out
        shares = "・".join("%s %.0f%%" % (g[0].split("（")[0], 100.0 * g[2].sum() / tot) for g in gm if g[2].sum() > 0)
        top = "・".join("%s %.0f%%" % (NAME.get(c, c), 100.0 * k / tot) for c, k in per_cls[:3] if k > 0)
        shares += "・類なし %.0f%%" % (100.0 * other.sum() / tot) if other.sum() > 0 else ""
        shares += "・自機の窓の内 %.0f%%" % (100.0 * wcore.sum() / tot) if wcore.sum() > 0 else ""
        rows.append((n, e1 * 100, noem * 100, a, b, shares, top, e1_out * 100))
    W = 2 * (2 * PW + 24) + 40
    RH = PH + 78
    H = 150 + 4 * RH + 70
    im = Image.new("RGB", (W, H), (250, 250, 248))
    dr = ImageDraw.Draw(im)
    e1s = [r[1] for r in rows]
    nes = [r[2] for r in rows]
    outs = [r[7] for r in rows]
    dr.text((20, 16), "白飛びの芯に印を付けた画（tune9 段 0-1・昼 = 試合の 90 秒目の空・ビルド t8_4c の撮り・登録していない）", fill=(11, 11, 11), font=f_h)
    dr.text((20, 52), "白飛びの芯 = 空を除いた面で V > 0.95 の画素の割合（彩度の高い光る色も数える）。8 框の中央値 %.2f%%（線 1.5%%）→ 自機の窓を除くと %.2f%% → さらに類のある光らない面（橙・紫・桃）だけで数えると %.2f%%（docs/80 §13 の目標 ≒ 0）。"
            % (float(np.median(e1s)), float(np.median(outs)), float(np.median(nes))), fill=(60, 60, 58), font=f_c)
    dr.text((20, 78), "左 = 撮った枚・右 = 印（枚を暗くし、芯の画素を 3 画素ふくらませて塗った）。框の名前の横 = その框の芯 ／ 光らない面だけの芯 ／ 芯の画素のまとまりの割合 ／ 多い類 上位 3。", fill=(60, 60, 58), font=f_c)
    x = 20
    for name, col, _cls in GROUPS + [(OTHER[0], OTHER[1], []), (WINC[0], WINC[1], [])]:
        dr.rectangle([x, 112, x + 18, 130], fill=col)
        dr.text((x + 24, 111), name, fill=(30, 30, 30), font=f_c)
        x += 30 + int(dr.textlength(name, font=f_c)) + 24
    for k, (n, e1, ne, a, b, shares, top, eo) in enumerate(rows):
        r, c = k // 2, k % 2
        x0 = 20 + c * (2 * PW + 24 + 20)
        y0 = 150 + r * RH
        dr.text((x0, y0), "%s　芯 %.2f%%%s　光らない面だけ %.2f%%　｜ %s" % (n, e1, ("（自機の窓を除くと %.2f%%）" % eo) if abs(eo - e1) > 1e-9 else "", ne, shares), fill=(11, 11, 11), font=f_c)
        dr.text((x0, y0 + 22), "多い類: " + top, fill=(70, 70, 68), font=f_s)
        im.paste(a, (x0, y0 + 46))
        im.paste(b, (x0 + PW + 12, y0 + 46))
    dr.text((20, H - 50), "枚 = C:/xgear_tools/tune8/freeze_4c_t90（状態 A = 見えの全部・B = 類の色）。計器 = tools/look/lb_gap.py（xgear_cc_freeze.py の ③ と同じ）。道具 = tools/look/beta/tune9/scripts/t9_core_marks.py。",
            fill=(90, 90, 88), font=f_s)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=90)
    print("saved", out, W, H, "｜ 中央値 %.2f%% ・自機の窓を除く %.2f%% ・光らない面だけ %.2f%%" % (float(np.median(e1s)), float(np.median(outs)), float(np.median(nes))))
    for n, e1, ne, a, b, shares, top, eo in rows:
        print("  %-4s 芯 %.2f%% ・光らない面だけ %.2f%% ｜ %s ｜ %s" % (n, e1, ne, shares, top))


if __name__ == "__main__":
    main()
