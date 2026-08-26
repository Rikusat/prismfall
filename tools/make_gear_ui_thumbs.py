#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_gear_ui_thumbs.py — v42 §2: 機体選択のヒーロー画像を **UI 用縮小版**へ生成する。
原本 = assets/source_images/GM_*_src.png（高品質レンダ）。出力 = assets/ui/gear_select/<KEY>.png（512²）。
縮小版は台帳管理下（docs/13 §16）= asset_ledger.py --update で登録。原本は無加工（読むだけ）。
"""
import os
import sys
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "assets", "source_images")
DST = os.path.join(REPO, "assets", "ui", "gear_select")
SIZE = 512

# profile キー ↔ 機体ヒーロー画像（6 機体アート → 7 profile へ割当。RANGER は画像なし = フォールバック検証）
MAP = {
    "BALANCE":  "GM_SPINNER_src.png",
    "SPRINTER": "GM_TRIEDGE_src.png",
    "CARRIER":  "GM_COREDRILL_src.png",
    "GUNNER":   "GM_STARBLADE_src.png",
    "SCOUT":    "GM_CROSSGEAR_src.png",
    "WARDEN":   "GM_RINGBLADE_src.png",
    # RANGER: 対応画像なし → 起動ログ 🔴 + ライブ描画フォールバック（欠落を silent にしない検証）
}


def main():
    os.makedirs(DST, exist_ok=True)
    n = 0
    for key, src_name in MAP.items():
        src = os.path.join(SRC, src_name)
        if not os.path.exists(src):
            print("🔴 原本なし: %s（%s）" % (src_name, key))
            continue
        im = Image.open(src).convert("RGBA")
        # 中央正方形クロップ → 512² に縮小（UI タイルへ収める）
        w, h = im.size
        s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
        out = os.path.join(DST, "%s.png" % key)
        im.save(out, "PNG")
        n += 1
        print("  %s → %s (%d²)" % (src_name, os.path.relpath(out, REPO), SIZE))
    print("[UI] 縮小版 %d 枚を生成（%s）。RANGER は画像なし = フォールバック（起動ログ 🔴 で検証）" % (n, DST))
    return 0


if __name__ == "__main__":
    sys.exit(main())
