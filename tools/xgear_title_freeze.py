#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_title_freeze.py — タイトル画面を**画素基準で凍結**（v61 §1 / docs/13 §24）。

Ric 承認済みのタイトル描画（v56 = 1000 点）を版間比較の基準へ登録し、以後の
意図せぬ変化を検出できるようにする。visual_regress の基準（ゲーム内 t16）を消さず
**追記**する（別ファイル名で共存）。

  # 凍結の登録（承認キャプチャを撮った直後・SHOT_DIR にタイトル shot がある状態で）:
  py -3 tools/xgear_ready.py --kill --skip-build --skip-content --lookdev --shell \
      --shots "8" --lookdev-sec 12          # → shot_00_t08.0.png（タイトル）
  py -3 tools/xgear_title_freeze.py --register

  # 凍結の検査（同じ構図で撮って基準と照合）:
  py -3 tools/xgear_ready.py ... --lookdev --shell --shots "8" --lookdev-sec 12
  py -3 tools/xgear_visual_regress.py       # shot_00_t08.0.png が基準にあれば自動照合
"""
import glob
import io
import json
import os
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
BASE_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearBaseline"
META = os.path.join(BASE_DIR, "baseline.json")


def stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    px = sorted(im.getdata())
    n = len(px)
    top = px[int(n * 0.998):]
    return {"mean": sum(px) / n, "p99": px[int(n * 0.99)],
            "top02": sum(top) / max(1, len(top)),
            "bright": sum(1 for v in px if v >= 200) / n * 100.0}


def main():
    if "--register" not in sys.argv:
        print(__doc__)
        return 0
    shots = sorted(glob.glob(os.path.join(SHOT_DIR, "shot_*t08*.png")))
    if not shots:
        print("🔴 タイトル shot（shot_*t08*.png）が SHOT_DIR に無い — 先に --shell --shots 8 で撮ること")
        return 1
    os.makedirs(BASE_DIR, exist_ok=True)
    meta = {"label": "(未設定)", "shots": {}}
    if os.path.exists(META):
        meta = json.loads(io.open(META, encoding="utf-8").read())
    meta.setdefault("shots", {})
    for s in shots:
        b = os.path.basename(s)
        shutil.copy2(s, os.path.join(BASE_DIR, b))
        meta["shots"][b] = stats(s)
        print(f"[TITLE-FREEZE] 凍結登録: {b}  {meta['shots'][b]}")
    meta["label"] = meta.get("label", "") + " + v61 タイトル凍結（v56 承認ビジュアル）"
    io.open(META, "w", encoding="utf-8").write(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"[TITLE-FREEZE] ✅ baseline.json にタイトル構図を追加（版間比較が以後タイトルを守る）")
    print(f"[TITLE-FREEZE] 基準の shots = {list(meta['shots'].keys())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
