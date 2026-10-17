#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_portrait_check.py — 🔴 S-3 を**独立した経路**で測り直す（v118 §2）。

🔴 **なぜ要るのか**（docs/56 §3-Y の自己適用）:
   既存の S-3 は「描画寸法 ÷ 描画寸法 == 原寸比」を見ているが、
   描画寸法は**原寸比から計算している**ので、これは**恒等式**である。
   誤差 0.0000 は実装の精度ではなく、**同じ値を 2 回読んでいる**ことの表れだった。
   → **描画の計算式を一切経由しない経路**で測り直す。

🔴 **どう測るか**:
   ポートレートは**黒背景の上に機体が写っている**ので、矩形の縁は画素で取れない。
   そこで**中身（機体）の bounding box**を両側で取り、その縦横比を比べる。
     ① 原本ファイル（`assets/ui/gear_select/<key>.png|jpg`）の中身 bbox の比
     ② スクショの中（engine が報告した矩形の内側）の中身 bbox の比
   一様拡大なら ①==② になり、**枠いっぱいに伸ばせば ② だけが歪む**。
   🔴 ② は engine の計算を一度も使っていない（矩形の位置だけを借りている）。

🔴 **陽性対照**: `xgear.StoreStretch 1` で枠いっぱいに伸ばしたランを渡すと、
   本ツールが**検出すること**。検出できなければ、この検査は何も証明していない。

使い方:
  py -3 tools/xgear_portrait_check.py <退避ディレクトリ> [<対照の退避ディレクトリ>]
    （退避 = Saved/Screenshots/XGearAuto/_archive/<時刻>/ … png と XGear5.log が入っている）
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
try:
    from PIL import Image
except ImportError:
    print("🔴 PIL が無い（pip install pillow）")
    sys.exit(2)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(REPO, "assets", "ui", "gear_select")

BOX = re.compile(r"\[STORE-HEROBOX\] key=(\S+) ｜ 矩形 \*\*([\d\.\-]+),([\d\.\-]+) "
                 r"([\d\.]+)x([\d\.]+)\*\* ｜ 原寸 ([\d\.]+)x([\d\.]+) ｜ "
                 r"陽性対照\(stretch\)=(\d+)")

# 中身とみなす明るさ（黒背景を落とす）。🔴 両側で**同じ値**を使う = 比較が成立する条件
INK = 42


def content_bbox(im):
    """明るい画素の bounding box を返す（中身の広がり）。"""
    g = im.convert("L")
    w, h = g.size
    px = g.load()
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y] > INK:
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
    if maxx < 0:
        return None
    return (minx, miny, maxx - minx + 1, maxy - miny + 1)


def src_path(key):
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(SRC_DIR, key + ext)
        if os.path.exists(p):
            return p
    return None


def measure(dirpath):
    """1 つの退避ディレクトリから (key, stretch, ar_src, ar_shot, 詳細) を返す。"""
    log = os.path.join(dirpath, "XGear5.log")
    if not os.path.exists(log):
        return None, "ログが無い: %s" % dirpath
    T = io.open(log, encoding="utf-8", errors="replace").read()
    ms = BOX.findall(T)
    if not ms:
        return None, "[STORE-HEROBOX] が 0 行（ストアを開いて機体を指すこと）"
    key, bx, by, bw, bh, sw, sh, stretch = ms[-1]
    bx, by, bw, bh = float(bx), float(by), float(bw), float(bh)
    sp = src_path(key)
    if not sp:
        return None, "原本が見つからない: %s" % key
    # ── ① 原本の中身 bbox ──────────────────────────────────
    src = Image.open(sp)
    src_small = src.resize((src.width // 4, src.height // 4))
    sb = content_bbox(src_small)
    if not sb:
        return None, "原本の中身が取れない: %s" % key
    ar_src = sb[2] / float(sb[3])
    # ── ② スクショの中身 bbox（engine の計算を使わない）──────────
    shots = sorted(f for f in os.listdir(dirpath) if f.endswith(".png"))
    if not shots:
        return None, "スクショが無い: %s" % dirpath
    best = None
    for fn in shots:
        im = Image.open(os.path.join(dirpath, fn)).convert("RGB")
        # 報告された矩形の**内側だけ**を見る（位置だけ借り、寸法は画素で測る）
        x0, y0 = int(bx), int(by)
        x1, y1 = int(bx + bw), int(by + bh)
        if x1 <= x0 or y1 <= y0 or x1 > im.width or y1 > im.height:
            continue
        crop = im.crop((x0, y0, x1, y1))
        cb = content_bbox(crop)
        if not cb:
            continue
        # 中身が矩形いっぱいに近いものを採る（ストアが開いている構図）
        fill = (cb[2] * cb[3]) / float(max(1, crop.width * crop.height))
        if best is None or fill > best[0]:
            best = (fill, cb, fn)
    if not best:
        return None, "スクショ内に中身が見つからない（ストアが開いていない構図の可能性）"
    _, cb, fn = best
    ar_shot = cb[2] / float(cb[3])
    return {
        "key": key, "stretch": int(stretch),
        "ar_src": ar_src, "ar_shot": ar_shot,
        "src_bbox": sb, "shot_bbox": cb, "rect": (bw, bh),
        "src_size": (src.width, src.height), "shot": fn,
    }, None


def main():
    dirs = sys.argv[1:]
    if not dirs:
        print("🔴 退避ディレクトリを渡すこと")
        sys.exit(2)
    results = []
    for d in dirs:
        r, err = measure(d)
        if err:
            print("  ⚠ %s — %s" % (os.path.basename(d), err))
        else:
            results.append(r)

    print("=" * 100)
    print("[PORTRAIT] S-3 の**独立経路**検査（v118 §2 / 画素から測る）")
    print("=" * 100)
    if not results:
        print("[PORTRAIT] ⚠ **判定不能**（分母 0）")
        sys.exit(2)

    normal = [r for r in results if r["stretch"] == 0]
    ctrl = [r for r in results if r["stretch"] != 0]
    ok = True

    for r in results:
        d = abs(r["ar_shot"] - r["ar_src"]) / max(1e-6, r["ar_src"])
        print("  %s key=%-20s 原本 %dx%d → 中身比 **%.3f** ｜ "
              "スクショ中身比 **%.3f** ｜ **ずれ %.1f%%** ｜ 矩形 %.0fx%.0f ｜ %s"
              % ("対照" if r["stretch"] else "製品", r["key"],
                 r["src_size"][0], r["src_size"][1], r["ar_src"], r["ar_shot"],
                 100.0 * d, r["rect"][0], r["rect"][1], r["shot"]))

    print("-" * 100)
    # 🔴 製品 = 一致すること / 対照 = 食い違うこと。両方そろって初めて検査が成立する
    TOL = 0.08   # 画素の離散化・縁の減衰を吸収する幅（両側で同じ INK を使っている前提）
    if normal:
        worst = max(abs(r["ar_shot"] - r["ar_src"]) / max(1e-6, r["ar_src"]) for r in normal)
        n_ok = worst <= TOL
        ok &= n_ok
        print("  [%s] 製品 **%d 件** — 中身比のずれ 最大 **%.1f%%**（許容 %.0f%%）"
              % ("PASS" if n_ok else "FAIL", len(normal), 100.0 * worst, 100.0 * TOL))
    else:
        print("  [----] 製品 ⚠ **判定不能** — stretch=0 のランが無い")
        ok = False
    if ctrl:
        cworst = max(abs(r["ar_shot"] - r["ar_src"]) / max(1e-6, r["ar_src"]) for r in ctrl)
        c_ok = cworst > TOL
        ok &= c_ok
        print("  [%s] 🔴 **陽性対照** %d 件 — わざと伸ばした状態のずれ **%.1f%%** → %s"
              % ("PASS" if c_ok else "FAIL", len(ctrl), 100.0 * cworst,
                 "**検出できた**（この検査は働いている）" if c_ok
                 else "🔴 **検出できなかった** = この検査は何も証明していない"))
    else:
        print("  [----] 🔴 **陽性対照なし** — `xgear.StoreStretch 1` のランを渡すこと。"
              "対照が無ければ「一致した」は何も意味しない（docs/56 §3-D）")
        ok = False

    print("-" * 100)
    print("  🔴 **この経路は描画の計算式を一度も使っていない**"
          "（engine からは矩形の位置だけを借り、寸法は画素で測った）")
    print("[PORTRAIT] %s" % ("✅ PASS" if ok else "🔴 FAIL"))
    print("=" * 100)
    sys.exit(0 if ok else 1)


main()
