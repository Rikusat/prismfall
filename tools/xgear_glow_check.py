#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_glow_check.py — 🔴 v40 §0b 画素判定ゲート（不具合43 の恒久対策）

docs/40 §0b:「見た目の量」を検査に含める = 画面上の**大きく光る塊**が無いことを画素で判定する。
不具合42/43 の真因は「検査が幾何を測り、Ric が見るブルームを測っていなかった」こと。
本ツールはスクリーンショットの**輝度の連結領域**を見て、大きな明るい塊（= 巨大光球）を検出する。

判定:
  ・輝度 > 閾値（既定 235/255）の画素を「明るい」とする
  ・4 近傍の連結成分の**最大の面積（画素数 / 画面画素数）**で測る（= 球のような「塊」を捕まえる）
  ・面積が THRESH_AREA（既定 6%）を超え、かつ**縦横比が球状**（0.4〜2.5）なら 🔴（大きく光る球）
    → 縦長の光柱（turf 柱・執行白柱）は縦横比で除外し誤検出しない（面積でなく形で区別）
  ・HUD は**要素の実矩形**で除外する（🔴 v195 §1: 帯〔下 15%〕は廃止。[HUD-RECT] をログから読む）

使い方:
  py -3 tools/xgear_glow_check.py <png>            # 単発
  py -3 tools/xgear_glow_check.py --dir <shots>    # フォルダ内の最新数枚
  py -3 tools/xgear_glow_check.py --spheres <png>  # 球体禁止法（docs/13 §20）
  py -3 tools/xgear_glow_check.py --discs   <png>  # 円盤禁止法（docs/13 §25 / v62-8）
  py -3 tools/xgear_glow_check.py --near    <png>  # 至近ブルーム（docs/13 §19）

🔴 三法の守備範囲（重ならないよう縦横比で分担している）:
  --spheres  縦横比 0.6〜1.6 の塊 = 「球として読める」
  --discs    縦横比 1.8〜12 かつ**厚みのある**塊 = 「寝た円盤・おせんべい」
  （1.6〜1.8 の隙間と、厚みの無い細い光条は**適法** = 火花の光条を撃たないための設計）
  検出器そのものの対照は `py -3 tools/test_disc_gate.py`（陽性 2 / 陰性 5）。

⚠ 限界（正直に）: これは「同一環境の実写」に対する検査であり、Ric の実機の別環境の絶対保証ではない
   （docs/13 §11 の段階論）。だが「幾何 census では捕まらないブルームを CC 側で捕まえる」= 不具合43 の穴を塞ぐ。
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
from collections import deque

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BRIGHT = 235          # 明るい画素の輝度閾値
THRESH_AREA = 0.06    # 最大連結成分の面積（画面比）がこれを超え、かつ球状なら 🔴
ASPECT_LO = 0.4       # 縦横比がこの範囲なら「球状」（外は柱・帯 = 除外）
ASPECT_HI = 2.5
# 🔴 v195 §1: HUD の除外は**帯（下 15%）ではなく要素の実矩形**（[HUD-RECT] をログから読む）。
#   試合中 HUD は照準と時計だけになった（docs/74 §2.5 / docs/70 §5）。帯を残すと**世界の光を除外**する。
#   矩形が読めないときは 🔴 停止（黙って帯へ落ちない）。合成画像の自己検査は --no-hud を明示する。
#   ⚪ 面積の分母は帯を除いた 85% から**全画面**へ変わった（閾値は画面比のまま = 6% 等）。
HUD_PAD = 2           # 矩形の外周に足す余白[px]（文字のアンチエイリアス）
HUD_RECTS = None      # None = 未解決 / [] = HUD 無し / [(x, y, w, h), ...] px
DOWNSCALE = 4         # 連結成分探索は縮小して高速化（塊の大きさ判定には十分）
# 🔴 v200 §3: 自機の発光部は「世界の発光体」ではない。カメラが寄ると（アーム 3.2 → 1.9m / 停止時に幅 62%）
#   翼の塊が閾値（面積 0.04%）を超えて球と読まれる（A_f2_c3 t=60: 翼の 40x24px を 🔴。v10 では 0 件）。
#   除外は固定の帯ではなく [CAM] の射影の箱で行う（docs/56 §5.53 = 帯は世界の光も消す）。--no-self-exclude で外す。
SELF_CAMS = None      # None = 除外しない / [CAM] 行のリスト
SELF_MARGIN = 3.0     # 箱の外周に足す余白[画面 %]
SELF_WIDEN = 1.25     # 手前の翼は遠近で箱より広く写る（差し渡しは自機の中心の奥行で測っている）


def self_box(path):
    """この枚の自機の箱（px）。[CAM] が無ければ None。"""
    if not SELF_CAMS:
        return None
    from xgear_cam_measure import RE_SHOT
    from PIL import Image
    m = RE_SHOT.search(os.path.basename(path))
    if not m:
        return None
    t = float(m.group(2))
    best = None
    for c in SELF_CAMS:            # 同じ差なら後の行（部屋はマップごとに t が巻き戻る）
        if best is None or abs(c["t"] - t) <= abs(best["t"] - t):
            best = c
    W, H = Image.open(path).size
    half = best["width"] * SELF_WIDEN / 2.0 + SELF_MARGIN
    top = min(best["far"], best["cy"]) - SELF_MARGIN
    bot = max(best["near"], best["cy"]) + SELF_MARGIN
    return ((best["cx"] - half) / 100.0 * W, top / 100.0 * H, (best["cx"] + half) / 100.0 * W, bot / 100.0 * H)


def drop_self(path, blobs, tag):
    """塊の中心が自機の箱の中なら数えない。消した数は必ず出す（黙って甘くしない）。"""
    box = self_box(path)
    if box is None or not blobs:
        return blobs
    keep, n = [], 0
    for b in blobs:
        x0, y0, x1, y1 = b["box"]
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        if box[0] <= cx <= box[2] and box[1] <= cy <= box[3]:
            n += 1
        else:
            keep.append(b)
    if n:
        print("[%s] %s ⚪ 自機の箱の中 %d 個は対象外（[CAM] の射影 / --no-self-exclude で数える）"
              % (tag, os.path.basename(path), n))
    return keep

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_hudrect import DEF_LOG as HUD_LOG, read_hud_rects, describe as hud_describe, mask as hud_mask_of  # noqa: E402


def hud_mask(sw, sh, scale):
    """縮小格子 (sw×sh) 上の HUD 除外マスク（True = HUD）。scale = 元画像 px / 格子 1 目盛り。"""
    if HUD_RECTS is None:
        raise RuntimeError("HUD_RECTS 未解決（main が [HUD-RECT] を読む前に呼ばれた）")
    return hud_mask_of(HUD_RECTS, sw, sh, scale, HUD_PAD)


def largest_bright_blob(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im = im.resize((sw, sh))
    px = im.load()
    cut_y = sh                              # v195: 帯は廃止。HUD は hud で除外
    hud = hud_mask(sw, sh, DOWNSCALE)
    seen = [[False] * sw for _ in range(sh)]
    best_area = 0
    best_box = None
    scr = sw * cut_y
    for y0 in range(cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or hud[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            minx = maxx = x0
            miny = maxy = y0
            area = 0
            while q:
                x, y = q.popleft()
                area += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and 0 <= ny < cut_y and not seen[ny][nx] and not hud[ny][nx] and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if area > best_area:
                best_area = area
                best_box = (minx * DOWNSCALE, miny * DOWNSCALE,
                            maxx * DOWNSCALE, maxy * DOWNSCALE)
    frac = best_area / scr if scr > 0 else 0.0
    aspect = 1.0
    if best_box:
        bw = max(1, best_box[2] - best_box[0])
        bh = max(1, best_box[3] - best_box[1])
        aspect = bw / bh
    return frac, aspect, best_box, (W, H)


def check(path):
    frac, aspect, box, wh = largest_bright_blob(path)
    bBlobLike = ASPECT_LO <= aspect <= ASPECT_HI
    ok = not (frac > THRESH_AREA and bBlobLike)
    print("[GLOW] %s  最大発光塊 面積 %.1f%%・縦横比 %.2f（閾値 面積 %.0f%%×球状）%s%s"
          % (os.path.basename(path), frac * 100.0, aspect, THRESH_AREA * 100.0,
             "✅ 大きく光る球なし" if ok else "🔴 大きく光る球あり（巨大光球の疑い = 不具合43）",
             ("" if box is None else "  box=%s" % (box,))))
    return ok


# 🔴 v46.1 --spheres モード（docs/13 §20「地上の発光体は球として読めてはならない」の機械判定）
#   任意距離帯の「球として読める輝点」を検出: 塊が ①面積 ≥ SPH_MIN_AREA（ノイズ除外）
#   ②縦横比 0.6〜1.6 ③充填率（塊画素 / bbox 面積）≥ 0.55（円板 ≈ π/4 = 0.785・線/柱は低い）
#   の全てを満たせば「球」🔴。空（画面上部 SKY_TOP 帯）は対象外（バルーンは Ric 設計 = 適法）。
SPH_MIN_AREA = 0.0004   # 画面の 0.04%（≈ 中距離の小玉）から拾う
SPH_ASPECT = (0.6, 1.6)
SPH_FILL = 0.55
SKY_TOP = 0.40          # 上 40% は空域（バルーン・遠景の月/太陽は法の対象外）


def sphere_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im2 = im.resize((sw, sh))
    px = im2.load()
    top_y = int(sh * SKY_TOP)
    cut_y = sh                              # v195: 帯は廃止。HUD は hud で除外
    hud = hud_mask(sw, sh, DOWNSCALE)
    seen = [[False] * sw for _ in range(sh)]
    bad = []
    scr = sw * sh
    for y0 in range(top_y, cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or hud[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            area = 0
            minx = maxx = x0
            miny = maxy = y0
            while q:
                x, y = q.popleft()
                area += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and top_y <= ny < cut_y and not seen[ny][nx] and not hud[ny][nx] \
                            and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            frac = area / scr
            bw = max(1, maxx - minx + 1)
            bh = max(1, maxy - miny + 1)
            aspect = bw / bh
            fill = area / float(bw * bh)
            if (frac >= SPH_MIN_AREA and SPH_ASPECT[0] <= aspect <= SPH_ASPECT[1]
                    and fill >= SPH_FILL):
                bad.append({"area": frac, "aspect": aspect, "fill": fill,
                            "box": (minx * DOWNSCALE, miny * DOWNSCALE,
                                    maxx * DOWNSCALE, maxy * DOWNSCALE)})
    return bad


def check_spheres(path):
    bad = drop_self(path, sphere_blobs(path), "GLOW-SPH")
    if not bad:
        print("[GLOW-SPH] %s ✅ 球として読める地上輝点 0（docs/13 §20）" % os.path.basename(path))
        return True
    for b in bad:
        print("[GLOW-SPH] %s 🔴 球輝点 面積 %.2f%% 縦横比 %.2f 充填 %.2f box=%s"
              % (os.path.basename(path), b["area"] * 100.0, b["aspect"], b["fill"], b["box"]))
    return False


# 🔴 v62-8 --discs モード（docs/13 §25「円盤禁止法」の機械判定）
#   「地面に貼る平たい発光面（円盤・楕円・おせんべい状の白飛び面）」を撃つ。
#   球体禁止法（--spheres）は縦横比 0.6〜1.6 の塊を撃つので、**寝た円盤は素通りしていた**
#   （地面の円は遠近で横長の楕円に写るため）。本モードがその穴を埋める。
#
#   判定（4 条件の積 = 単独では誤検出する）:
#     ① 面積 ≥ DISC_MIN_AREA      … ノイズ・小さな反射を除外
#     ② 縦横比 ∈ DISC_ASPECT      … 1.8〜12。寝た円 = 横長楕円。球（〜1.0）は --spheres の管轄
#     ③ 充填率 ≥ DISC_FILL        … 楕円 = π/4 ≈ 0.785。輪郭だけの環・散らばった粒は低い
#     ④ **厚み** ≥ DISC_MIN_MINOR … bbox の短辺（画面高さ比）。
#          🔴 これが本判定の要。火花の光条（3cm×55cm ≈ 18:1）は ②③ を満たしてしまうが、
#          短辺が細いので ④ で落ちる = **適法な細い光条を撃たない**（docs/13 §20.6 の寸法設計を守る）。
#   空域（上 SKY_TOP）と HUD 帯は対象外。円盤は地面にあるので下半分に出る。
DISC_MIN_AREA = 0.0015   # 画面の 0.15%
DISC_ASPECT = (1.8, 12.0)
DISC_FILL = 0.55
DISC_MIN_MINOR = 0.015   # bbox 短辺が画面高さの 1.5% 以上 = 「面」であって「線」ではない


def disc_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im2 = im.resize((sw, sh))
    px = im2.load()
    top_y = int(sh * SKY_TOP)
    cut_y = sh                              # v195: 帯は廃止。HUD は hud で除外
    hud = hud_mask(sw, sh, DOWNSCALE)
    seen = [[False] * sw for _ in range(sh)]
    bad = []
    seen_n = [0]
    scr = sw * sh
    for y0 in range(top_y, cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or hud[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            area = 0
            minx = maxx = x0
            miny = maxy = y0
            while q:
                x, y = q.popleft()
                area += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and top_y <= ny < cut_y and not seen[ny][nx] and not hud[ny][nx] \
                            and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            frac = area / scr
            bw = max(1, maxx - minx + 1)
            bh = max(1, maxy - miny + 1)
            aspect = bw / bh
            fill = area / float(bw * bh)
            minor = min(bw, bh) / float(sh)
            seen_n[0] += 1
            if (frac >= DISC_MIN_AREA and DISC_ASPECT[0] <= aspect <= DISC_ASPECT[1]
                    and fill >= DISC_FILL and minor >= DISC_MIN_MINOR):
                bad.append({"area": frac, "aspect": aspect, "fill": fill, "minor": minor,
                            "box": (minx * DOWNSCALE, miny * DOWNSCALE,
                                    maxx * DOWNSCALE, maxy * DOWNSCALE)})
    return bad, seen_n[0]


def check_discs(path):
    """戻り値 = (ok, judged)。judged=0 は「判定できなかった」= 分母に数えない（C-44）。"""
    bad, n_seen = disc_blobs(path)
    bad = drop_self(path, bad, "GLOW-DISC")
    if not bad:
        # 🔴 docs/56 類型D（空振りの合格）: 「不在が正」の法でも、**対象が一つも写っていない構図**の ✅ は
        #    証拠にならない。走査した発光塊の数を必ず併記し、0 なら ⚠ を出す（合格の体裁にしない）。
        print("[GLOW-DISC] %s %s 平たい発光面 0 / 走査した発光塊 %d 個（docs/13 §25 円盤禁止法）"
              % (os.path.basename(path),
                 "✅" if n_seen > 0 else "⚠ 判定不能（発光塊 0 = 対象が写っていない構図）",
                 n_seen))
        return (True, 1 if n_seen > 0 else 0)
    for b in bad:
        print("[GLOW-DISC] %s 🔴 円盤 面積 %.2f%% 縦横比 %.2f 充填 %.2f 厚み %.1f%% box=%s"
              % (os.path.basename(path), b["area"] * 100.0, b["aspect"], b["fill"],
                 b["minor"] * 100.0, b["box"]))
    return (False, 1)


# 🔴 v46 §1c --near モード（docs/13 §19「至近ブルームは形を呑む」の機械判定）
#   至近（3〜5m）ギャラリー構図（xgear.GlowGallery）の 1 枚に対し、上位 K 個の発光塊を列挙し
#   各塊について ①面積 ≤ NEAR_AREA（至近の 0.5m 級中身 + 容器でも 8% 相当が上限）
#   ②白飛び率（塊のうち 輝度 ≥250 の芯の割合）≤ NEAR_WHITE — 芯が支配する塊 = 形が呑まれている。
NEAR_AREA = 0.08
NEAR_WHITE = 0.55
NEAR_TOPK = 6
# 🔴 v62-8 追記: 白飛び率の合否には**下限面積**を置く（置かないと数十画素の粒で 🔴 が出る）。
#   実測 = 至近リグの構図で **16×4 px（64 画素）の輝点**が白飛び率 56% を出して 🔴 になった。
#   正体はセムテックス拾得物の芯。**64 画素の塊に「呑まれる形」は存在しない**（形が無い）ので、
#   これは判定の対象外である。CLAUDE.md §6「達成不能と証明できた検査は合否から外し、
#   参考値として出し続ける。ただし外す前に証明を docs に残す」に従い、
#   下限未満は **🔴 にせず「参考」と明示して出し続ける**（黙って甘くしない）。
NEAR_MIN_AREA = 0.0002   # 画面の 0.02%（1600×900 なら ≈288 画素）


def near_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    sw, sh = W // DOWNSCALE, H // DOWNSCALE
    im2 = im.resize((sw, sh))
    px = im2.load()
    cut_y = sh                              # v195: 帯は廃止。HUD は hud で除外
    hud = hud_mask(sw, sh, DOWNSCALE)
    seen = [[False] * sw for _ in range(sh)]
    blobs = []
    scr = sw * cut_y
    for y0 in range(cut_y):
        for x0 in range(sw):
            if seen[y0][x0] or hud[y0][x0] or px[x0, y0] < BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen[y0][x0] = True
            area = 0
            white = 0
            minx = maxx = x0
            miny = maxy = y0
            while q:
                x, y = q.popleft()
                area += 1
                if px[x, y] >= 250:
                    white += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < sw and 0 <= ny < cut_y and not seen[ny][nx] and not hud[ny][nx] \
                            and px[nx, ny] >= BRIGHT:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            blobs.append({"area": area / scr, "white": (white / area) if area else 0.0,
                          "box": (minx * DOWNSCALE, miny * DOWNSCALE,
                                  maxx * DOWNSCALE, maxy * DOWNSCALE)})
    blobs.sort(key=lambda b: -b["area"])
    # 🔴 C-17（v95）: **文字級の小塊の個数**を、切り捨てる前に数えて返す。
    #   全画面 UI（機体選択・ストア）のフレームは白文字グリフが大量に出る。
    #   これを「白飛び」と誤判定していたのが C-17 の実体（実写で同定済み）。
    n_text = sum(1 for b in blobs if b["area"] < NEAR_MIN_AREA)
    return blobs[:NEAR_TOPK], n_text


# 🔴 C-17（v95）: 全画面 UI のフレームと判定するしきい値（文字級の小塊の個数）。
#   由来 = リスポーン/機体選択パネルの白文字グリフ（「GUARD」の縦棒・20×40px・面積 0.02%）を
#   「形を呑む白飛び」と誤判定していた（docs/59 C-17 / 実写で同定済み・推測ではない）。
#   🔴 処置は **C-44 と同型**: 下限を上げて逃がす（= silent cap）のではなく、
#      **そのフレームを「判定不能」にして ✅ を出さない**。分母が減るので合格も主張できない。
NEAR_UI_TEXT_N = 12


def check_near(path):
    """戻り値 = (ok, judged)。judged=0 は分母に数えない（C-44 と同じ契約）。"""
    blobs, n_text = near_blobs(path)
    if n_text >= NEAR_UI_TEXT_N:
        print("[GLOW-NEAR] %s ⚠ **判定不能**（文字級の小塊 %d 個 ≥ %d = 全画面 UI のフレーム）"
              " — 至近ギャラリー構図で撮り直すこと（C-17 / docs/13 §19）"
              % (os.path.basename(path), n_text, NEAR_UI_TEXT_N))
        return (True, 0)
    if not blobs:
        print("[GLOW-NEAR] %s ⚠ 判定不能（発光塊 0 = 対象が写っていない構図）"
              % os.path.basename(path))
        return (True, 0)
    all_ok = True
    for i, b in enumerate(blobs):
        judged = b["area"] >= NEAR_MIN_AREA   # 下限未満は合否の対象外（形が無いものは呑まれない）
        ok = b["area"] <= NEAR_AREA and b["white"] <= NEAR_WHITE
        if judged:
            all_ok &= ok
        print("[GLOW-NEAR] %s 塊%d 面積 %.2f%%（≤%.0f%%）白飛び率 %.0f%%（≤%.0f%%）%s box=%s"
              % (os.path.basename(path), i + 1, b["area"] * 100.0, NEAR_AREA * 100.0,
                 b["white"] * 100.0, NEAR_WHITE * 100.0,
                 ("✅" if ok else "🔴 形を呑む白飛び（docs/13 §19）") if judged
                 else "参考（下限 %.2f%% 未満 = 形を持たない粒 → 合否の対象外）" % (NEAR_MIN_AREA * 100.0),
                 b["box"]))
    return (all_ok, 1)


# ===== 🔴 v62-16 宿題B --ball モード（ゲートの穴を塞ぐ）==========================
# 由来: v62-16 で「白飛び閾値より下で**一様に明るい無地の球**」が
#   --near（白飛び率 ≥250 で測る）も --discs（平面で測る）も **✅ で通り抜けた**。
#   実物 = 自機の前照灯が路面に作る光溜まり（実測 97x100px・比 0.97・白飛び率は閾値未満）。
#   → 「白飛びしているか」ではなく「**形を持っているか**」を直接測る指標が要る。
#
# 判定の三本立て（すべて満たしたら 🔴 = 無地の球）:
#   ① 円形     縦横比が 1 付近（BALL_AR_LO〜HI）
#   ② 充填     外接楕円に対してよく詰まっている（= 縁がギザギザな自然物ではない）
#   ③ 無地     **内部のエッジ密度が低い**。テクスチャ・継ぎ目・面のある実物は内部に
#              階調の段差を持つ。ブルームの光溜まりは滑らかな放射勾配しか持たない。
#   ※ ③ が本モードの核心。①② だけなら球状の実物（宝珠等）を誤検出する。
BALL_BRIGHT   = 200    # 「明るい」の閾値（🔴 白飛び 250 より**下**に置く = 穴を塞ぐ位置）
BALL_MIN_W    = 45     # これ未満は粒（合否の対象外）
BALL_MAX_W    = 400    # これ超は全画面の閃光・幕（別事象）
BALL_AR_LO    = 0.85
BALL_AR_HI    = 1.18
BALL_FILL_MIN = 0.72   # 外接楕円 (π/4·w·h) に対する充填率
BALL_EDGE_MAX = 0.060  # 内部エッジ密度の上限（これ以下 = 無地）
BALL_EDGE_T   = 14     # 3x3 の (max-min) がこれを超えたらエッジ画素


def ball_blobs(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    W, H = im.size
    px = im.load()
    cut_y = H                               # v195: 帯は廃止。HUD は hud で除外（--near と同じ作法）
    hud = hud_mask(W, H, 1)
    step = 2
    seen = set()
    out = []
    for y0 in range(0, cut_y, step):
        for x0 in range(0, W, step):
            if (x0, y0) in seen or hud[y0][x0] or px[x0, y0] < BALL_BRIGHT:
                continue
            q = deque([(x0, y0)])
            seen.add((x0, y0))
            comp = []
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < cut_y and (nx, ny) not in seen and not hud[ny][nx] \
                            and px[nx, ny] >= BALL_BRIGHT:
                        seen.add((nx, ny))
                        q.append((nx, ny))
            if len(comp) < 20:
                continue
            xs = [p[0] for p in comp]
            ys = [p[1] for p in comp]
            minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
            w, h = maxx - minx + 1, maxy - miny + 1
            if not (BALL_MIN_W <= w <= BALL_MAX_W):
                continue
            ar = w / float(max(1, h))
            area_px = len(comp) * step * step
            ellipse = 3.14159 / 4.0 * w * h
            fill = area_px / ellipse if ellipse > 0 else 0.0
            # ③ 内部エッジ密度 — 外縁のブルーム勾配を拾わないよう内側だけ見る
            cx, cy = (minx + maxx) / 2.0, (miny + maxy) / 2.0
            rx, ry = w * 0.35, h * 0.35
            edge = tot = 0
            for (x, y) in comp:
                if rx <= 0 or ry <= 0:
                    break
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1.0:
                    continue
                if x <= 0 or y <= 0 or x >= W - 1 or y >= H - 1:
                    continue
                vals = [px[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
                tot += 1
                if max(vals) - min(vals) > BALL_EDGE_T:
                    edge += 1
            dens = (edge / tot) if tot else 1.0    # 内部が取れない = 判定しない側へ倒す
            out.append({"w": w, "h": h, "ar": ar, "fill": fill, "edge": dens,
                        "tot": tot, "box": (minx, miny, maxx, maxy)})
    out.sort(key=lambda b: -(b["w"] * b["h"]))
    return out[:6]


def check_ball(path):
    """戻り値 = (ok, judged)。候補 0 は「判定できなかった」= 分母に数えない（C-44）。"""
    blobs = drop_self(path, ball_blobs(path), "GLOW-BALL")
    if not blobs:
        print("[GLOW-BALL] %s ⚠ 判定不能（候補 0 = %dpx 級の明塊が写っていない構図）"
              % (os.path.basename(path), BALL_MIN_W))
        return (True, 0)
    ok_all = True
    for i, b in enumerate(blobs):
        bad = (BALL_AR_LO <= b["ar"] <= BALL_AR_HI
               and b["fill"] >= BALL_FILL_MIN
               and b["edge"] <= BALL_EDGE_MAX
               and b["tot"] >= 30)          # 内部標本が少なすぎるものは判定しない
        ok_all &= not bad
        print("[GLOW-BALL] %s 塊%d %dx%dpx 比 %.2f 充填 %.2f **内部エッジ %.3f**（≤%.3f で無地）%s box=%s"
              % (os.path.basename(path), i + 1, b["w"], b["h"], b["ar"], b["fill"],
                 b["edge"], BALL_EDGE_MAX,
                 " 🔴 無地の球" if bad else " ✅ 形あり/非球",
                 b["box"]))
    return (ok_all, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--dir", default="")
    ap.add_argument("--last", type=int, default=4)
    # 🔴 C-44（v90）: **分母を伴わない合格を塞ぐ**。判定できた枚数がこの値に満たなければ ✅ を出さない。
    ap.add_argument("--min-judged", type=int, default=2,
                    help="C-44: ✅ を出すのに必要な『判定できた枚数』の下限（既定 2）")
    ap.add_argument("--near", action="store_true",
                    help="v46 §1c: 至近ギャラリー構図の判定（塊列挙 + 白飛び率 = docs/13 §19）")
    ap.add_argument("--spheres", action="store_true",
                    help="v46.1: 地上の発光球ゼロ判定（面積×縦横比×充填率・空域除外 = docs/13 §20）")
    ap.add_argument("--discs", action="store_true",
                    help="v62-8: 地面の平たい発光面ゼロ判定（面積×縦横比×充填率×**厚み** = docs/13 §25）")
    ap.add_argument("--ball", action="store_true",
                    help="v62-16 宿題B: **無地の球**ゼロ判定（円形×充填×内部エッジ密度 = 白飛び未満の穴を塞ぐ）")
    # 🔴 v195 §1: HUD の除外矩形は [HUD-RECT]（ログ）から。無ければ停止。合成画像は --no-hud を明示。
    ap.add_argument("--log", default=HUD_LOG, help="v195: [HUD-RECT] を読む UE ログ")
    ap.add_argument("--no-self-exclude", action="store_true",
                    help="v200: 自機の射影の箱の中も数える（既定 = [CAM] があれば除外）")
    ap.add_argument("--no-hud", action="store_true",
                    help="v195: HUD 除外なし（合成画像の自己検査専用。実写に使わない）")
    a = ap.parse_args()
    global HUD_RECTS, SELF_CAMS
    if not a.no_self_exclude and os.path.exists(a.log):
        from xgear_cam_measure import parse_cam
        SELF_CAMS = parse_cam(a.log)
        if not SELF_CAMS:
            print("[GLOW] ⚪ [CAM] 行なし = 自機の箱は除外しない（v199 以前のログ）")
    if a.no_hud:
        HUD_RECTS = []
        print("[GLOW] HUD 除外なし（--no-hud = 合成画像の自己検査。実写では使わない）")
    else:
        R = read_hud_rects(a.log)
        if R is None:
            print("🔴 [GLOW] [HUD-RECT] 行がログに無い（%s）= 除外矩形を決められないので停止する"
                  "（黙って帯へ落ちない / docs/13 §12）。v195 以降のビルドで撮ったランのログを --log で渡すこと"
                  % a.log)
            return 2
        HUD_RECTS = R["rects"]
        print("[GLOW] HUD 除外 = 要素の実矩形 %d 件（余白 %dpx）｜ %s" % (len(HUD_RECTS), HUD_PAD, hud_describe(R)))
    files = list(a.paths)
    if a.dir:
        files += sorted(glob.glob(os.path.join(a.dir, "*.png")),
                        key=os.path.getmtime)[-a.last:]
    if not files:
        print("[GLOW] 対象 PNG なし")
        return 2
    all_ok = True
    n_judged = 0           # 🔴 C-44: 判定できた枚数 = **分母**
    for f in files:
        if a.ball:
            ok, jd = check_ball(f)
        elif a.discs:
            ok, jd = check_discs(f)
        elif a.spheres:
            r = check_spheres(f);  ok, jd = (r, 1) if not isinstance(r, tuple) else r
        elif a.near:
            ok, jd = check_near(f)
        else:
            r = check(f);          ok, jd = (r, 1) if not isinstance(r, tuple) else r
        all_ok &= ok
        n_judged += jd

    # 🔴 C-44: 「全構図で 0」は、**判定できた枚数**が足りて初めて言える。
    #    v89 で 4 枚中 2 枚が判定不能のまま ✅「全構図で 0」が出ていた（docs/56 類型D）。
    den = "（分母 = 判定できた %d / 走査 %d 枚）" % (n_judged, len(files))
    if all_ok and n_judged < a.min_judged:
        print("[GLOW] ⚠ **判定不能** %s — 判定できた枚数が下限 %d に満たないので ✅ を出さない。"
              " 対象が写る構図で撮り直すこと（C-44 / docs/56 類型D）" % (den, a.min_judged))
        return 2
    if a.ball:
        print("[GLOW-BALL] %s " % ("✅ 全構図で無地の球 0（形を持たない明塊なし）" + den if all_ok
                                  else "🔴 無地の球あり — box を同定し、光源なら強度/コーンで peak を下げる（docs/13 §25y）"))
        return 0 if all_ok else 1
    if a.discs:
        print("[GLOW-DISC] %s " % ("✅ 全構図で地面の平たい発光面 0（円盤禁止法）" + den if all_ok
                                  else "🔴 平たい発光面あり — box を同定して体積と階調へ置換（減光では不可）"))
        return 0 if all_ok else 1
    if a.spheres:
        print("[GLOW-SPH] %s " % ("✅ 全構図で地上の発光球 0（球体禁止法）" + den if all_ok
                                 else "🔴 球として読める地上輝点あり — box を同定して消去"))
        return 0 if all_ok else 1
    if a.near:
        print("[GLOW-NEAR] %s " % ("✅ 至近でも形が読める（白飛びが形を呑んでいない）" + den if all_ok
                                  else "🔴 至近ブルームが形を呑んでいる — 発光を絞る（docs/13 §19）"))
    else:
        print("[GLOW] %s" % ("✅ すべて大きく光る塊なし" if all_ok
                             else "🔴 大きく光る塊を検出 — 上の box で位置を特定"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
