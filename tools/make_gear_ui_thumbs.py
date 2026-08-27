#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_gear_ui_thumbs.py — 機体選択のヒーロー画像生成
🔴 v45 §5: 原本を assets/source_images/high_quality/blade/（1536×1024 級）へ切替え、**1024² で再生成**。
  旧 = GM_*_src.png（241×170〜400×364）を 512² へ**拡大**しており「ガビガビ」の真因だった。
  出力 = assets/ui/gear_select/<ID>.png（1024²・中央クロップ）。>1MiB になる場合は JPEG 90 で保存し直す
  （git 追跡規約 = docs/13 §16）。UE 取込 = tools/ue/14_import_ui_thumbs.py（T_<ID>）。
  割当は目視判別（Ric 差し替え可 = MAP を書き換えて再実行）。
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HQ = os.path.join(REPO, "assets", "source_images", "high_quality", "blade")
DST = os.path.join(REPO, "assets", "ui", "gear_select")
SIZE = 1024

# v45 §5: 型（英語名・サイズ順の行 ID）→ 高解像度原本
MAP = {
    "SPRINTER": "ChatGPT Image 2026年8月14日 04_41_37.png",   # 青トライアングル（最小最速の鋭さ）
    "CHASER":   "ChatGPT Image 2026年8月14日 03_39_16.png",   # 紫 X ブレード（追撃の刃）
    "SHADE":    "ChatGPT Image 2026年8月14日 05_52_44.png",   # 紫トライアングル（影）
    "GUNNER":   "ChatGPT Image 2026年8月14日 03_57_56.png",   # 赤クロス（砲）
    "VANGUARD": "ChatGPT Image 2026年8月16日 12_56_42.png",   # 銀紫の均整（均衡）
    "BASTION":  "ChatGPT Image 2026年8月14日 19_02_18.png",   # 銀の多刃（重厚な門番）
    "HAULER":   "ChatGPT Image 2026年8月14日 15_11_30.png",   # 金橙の大型スター（最大の運び屋）
}


def main():
    os.makedirs(DST, exist_ok=True)
    # 旧 512 版（GM 名・旧 ID 名）を掃除（別名の残骸が importer に紛れない）
    for old in os.listdir(DST):
        if old.endswith((".png", ".jpg")):
            os.remove(os.path.join(DST, old))
    ok = 0
    for key, src_name in MAP.items():
        src = os.path.join(HQ, src_name)
        if not os.path.exists(src):
            print(f"🔴 {key}: 原本なし {src_name}")
            continue
        im = Image.open(src).convert("RGB")
        w, h = im.size
        side = min(w, h)
        im = im.crop(((w - side) // 2, (h - side) // 2,
                      (w - side) // 2 + side, (h - side) // 2 + side))
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
        dst = os.path.join(DST, f"{key}.png")
        im.save(dst, "PNG", optimize=True)
        if os.path.getsize(dst) > 1024 * 1024:   # git 追跡規約（docs/13 §16）: 1MiB 未満へ
            os.remove(dst)
            dst = os.path.join(DST, f"{key}.jpg")
            im.save(dst, "JPEG", quality=90, optimize=True)
        print(f"OK {key} ← {src_name} → {os.path.basename(dst)}"
              f"（{os.path.getsize(dst) // 1024} KiB / {SIZE}²）")
        ok += 1
    print(f"END（正常終了）OK={ok}/{len(MAP)}")
    return 0 if ok == len(MAP) else 1


if __name__ == "__main__":
    sys.exit(main())
