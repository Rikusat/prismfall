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


def build_near_cases(out_dir):
    """`--near`（至近ブルーム = docs/13 §19）の対照。

    🔴 v62-9 で `--near` に**下限面積 0.02%** を入れた（数十画素の粒で 🔴 が出ていたため）。
    **ゲートを緩めたので、緩めた後も本物の違反を撃てることを証明する**
    （CLAUDE.md §6「外す前に証明を docs に残す」の実行部分。文章だけで済ませない）。
    """
    from PIL import Image, ImageDraw

    def canvas():
        return Image.new("L", (W, H), 12)

    def save(im, name):
        p = os.path.join(out_dir, name)
        im.save(p)
        return p

    cases = []

    # 陽性: 形を呑む白飛び = 大きな塊が芯まで真っ白（面積も白飛び率も閾値超え）
    im = canvas(); d = ImageDraw.Draw(im)
    d.ellipse([560, 300, 1040, 700], fill=255)      # 面積 ≈13% / 白飛び率 100%
    cases.append((save(im, "near_pos_blowout.png"), True, "形を呑む白飛び（大きく芯まで白い）"))

    # 陰性: **芯が白くない**（縁だけ明るい = 形が読める滲み = v62-9 の外殻が作る絵）。
    #   面積は閾（8%）の内側に収める — ここを超えると「白飛び率」ではなく「面積」で撃たれ、
    #   何を検証しているのか分からなくなる（初版でこれを踏んだ）。
    im = canvas(); d = ImageDraw.Draw(im)
    for r, v in ((150, 236), (120, 240), (90, 244), (60, 248)):
        d.ellipse([800 - r, 500 - r * 4 // 5, 800 + r, 500 + r * 4 // 5], fill=v)
    cases.append((save(im, "near_neg_rim.png"), False, "縁が明るく芯は白くない（形が読める）"))

    # 陰性: 下限未満の粒（16×4 px）= 形を持たないので合否の対象外（v62-9 の是正点そのもの）
    im = canvas(); d = ImageDraw.Draw(im)
    d.rectangle([464, 584, 480, 588], fill=255)
    cases.append((save(im, "near_neg_speck.png"), False, "16×4px の粒（下限未満 = 対象外）"))

    return cases


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("[DISC-CTRL] 🔴 Pillow が無い — py -3 -m pip install pillow")
        return 2
    n_fail = 0

    def run_set(tmp, cases, mode, tag, note):
        nonlocal n_fail
        local_fail = 0
        print("===== %s =====" % tag)
        for path, should_fire, label in cases:
            r = subprocess.run([sys.executable, GLOW, "--no-hud", mode, path],   # v195: 合成画像 = HUD 無し
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            fired = (r.returncode == 1)
            ok = (fired == should_fire)
            local_fail += 0 if ok else 1
            print("%s %-34s 期待=%s / 実際=%s"
                  % ("✅" if ok else "🔴", label,
                     "撃つ" if should_fire else "撃たない",
                     "撃った" if fired else "撃たない"))
            for ln in (r.stdout or "").strip().splitlines():
                print("      " + ln)
        n_fail += local_fail
        print("%s %s\n" % (tag, "✅ 対照 全一致 = %s" % note if local_fail == 0
                           else "🔴 %d 件 不一致 = 検出器が信用できない" % local_fail))

    with tempfile.TemporaryDirectory(prefix="glow_ctrl_") as tmp:
        run_set(tmp, build_cases(tmp), "--discs", "[DISC-CTRL]（陽性 2 / 陰性 5）",
                "円盤だけを撃つ")
        # 🔴 v62-9: `--near` は下限面積を入れて**緩めた**ので、緩めた後も本物を撃てることを示す
        run_set(tmp, build_near_cases(tmp), "--near", "[NEAR-CTRL]（陽性 1 / 陰性 2）",
                "形を呑む白飛びだけを撃つ（粒では撃たない）")
        return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
