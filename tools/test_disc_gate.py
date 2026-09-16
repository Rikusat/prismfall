#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_disc_gate.py — 🔴 円盤禁止法ゲート（`xgear_glow_check.py --discs`）の 陽性/陰性 対照

docs/13 §25（円盤禁止法・v62-8 制定）の機械判定が**本当に円盤だけを撃つか**を合成画像で証明する。
docs/56「新しい検査を書く前の 4 問 + 陰性対照」への回答:

  (1) 他の駆動源で通っていないか → 合成画像なのでシーンの偶然が入らない。撃つ/撃たないは検出器だけが決める。
  (2) 在る vs 効く・見える    → 陽性 2 件で「実際に撃てる」ことを示す（空振りの ✅ を証拠にしない）。
  (3) 種別の合算             → 球・光条・光柱・空域を**別々に**用意し、それぞれ撃たないことを個別に示す。
  (4) 0 件のとき             → 発光なしの画像も 1 件入れる。--discs 側は走査した発光塊の個数を併記し、
                              0 個なら ⚠ 判定不能 を出す（合格の体裁にしない）。

使い方:  py -3 tools/test_disc_gate.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
GLOW = os.path.join(HERE, "xgear_glow_check.py")
W, H = 1600, 900


def build_cases(out_dir):
    from PIL import Image, ImageDraw

    def canvas():
        return Image.new("L", (W, H), 12)   # 暗い背景（輝度 12 < 閾値 235）

    def save(im, name):
        p = os.path.join(out_dir, name)
        im.save(p)
        return p

    cases = []

    # 陽性1: 地面の光の環（寝た楕円・塗り潰し）= v62-8 で撤去した足元リングそのもの
    im = canvas(); ImageDraw.Draw(im).ellipse([560, 560, 1040, 700], fill=255)
    cases.append((save(im, "pos1_ground_ellipse.png"), True, "地面の光の環（寝た楕円）"))

    # 陽性2: おせんべい状の太い横帯
    im = canvas(); ImageDraw.Draw(im).rectangle([420, 600, 1180, 690], fill=255)
    cases.append((save(im, "pos2_pancake_slab.png"), True, "おせんべい状の白飛び面"))

    # 陰性1: 球 — 円盤ではない（球体禁止法 --spheres の管轄）
    im = canvas(); ImageDraw.Draw(im).ellipse([740, 520, 900, 680], fill=255)
    cases.append((save(im, "neg1_sphere.png"), False, "球（--spheres の管轄）"))

    # 陰性2: 細い光条 ×4 — v53 の接触閃光（3cm×55cm ≈ 18:1）は適法。厚み条件で落ちること
    im = canvas(); d = ImageDraw.Draw(im)
    for y in (600, 616, 632, 648):
        d.rectangle([700, y, 880, y + 5], fill=255)
    cases.append((save(im, "neg2_thin_streaks.png"), False, "細い光条（火花 18:1）"))

    # 陰性3: 縦の光柱（Luna の標的柱など）
    im = canvas(); ImageDraw.Draw(im).rectangle([780, 400, 830, 760], fill=255)
    cases.append((save(im, "neg3_pillar.png"), False, "縦の光柱"))

    # 陰性4: 空域の楕円（上 40% = バルーン・遠景 = docs/13 §20.5 の例外帯）
    im = canvas(); ImageDraw.Draw(im).ellipse([560, 60, 1040, 200], fill=255)
    cases.append((save(im, "neg4_sky_ellipse.png"), False, "空域の楕円（上 40% 除外）"))

    # 陰性5: 発光なし（0 件のときの振る舞い = ⚠ 判定不能 を出すこと）
    cases.append((save(canvas(), "neg5_empty.png"), False, "発光なし（判定不能）"))

    return cases


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("[DISC-CTRL] 🔴 Pillow が無い — py -3 -m pip install pillow")
        return 2
    with tempfile.TemporaryDirectory(prefix="disc_ctrl_") as tmp:
        cases = build_cases(tmp)
        n_fail = 0
        for path, should_fire, label in cases:
            r = subprocess.run([sys.executable, GLOW, "--discs", path],
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            fired = (r.returncode == 1)
            ok = (fired == should_fire)
            n_fail += 0 if ok else 1
            print("%s %-26s 期待=%s / 実際=%s"
                  % ("✅" if ok else "🔴", label,
                     "撃つ" if should_fire else "撃たない",
                     "撃った" if fired else "撃たない"))
            for ln in (r.stdout or "").strip().splitlines():
                print("      " + ln)
        print()
        print("[DISC-CTRL] %s（陽性 2 / 陰性 5）"
              % ("✅ 対照 全一致 = 円盤だけを撃つ" if n_fail == 0
                 else "🔴 %d 件 不一致 = 検出器が信用できない" % n_fail))
        return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
