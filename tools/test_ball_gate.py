#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_ball_gate.py — 🔴 v62-16 宿題B: `--ball`（無地の球）検出器そのものの対照試験

由来（塞いだ穴）:
  v62-16 で「白飛び閾値より下で**一様に明るい無地の球**」が
  `--near`（白飛び率 ≥250 で測る）も `--discs`（平面で測る）も **✅ で通り抜けた**。
  実物 = 自機の前照灯が路面に作る光溜まり（97x100px・比 0.97）。
  実写を見なければ気づけなかった = **検査が「白飛び」しか測っていなかった**。

docs/56 の 4 問に答える:
  (1) 他の駆動源      → 陽性は **同一ビルドの `xgear.Headlight 1/0` A/B** で作った。
                        球が出るか否かの差が前照灯**だけ**に帰属することを 12 時点で確認済み
                        （ON 11/12 · OFF 0/12）。
  (2) 在る vs 効く    → 陽性 3 件で「実際に撃てる」ことを示す（空振りの ✅ を証拠にしない）。
  (3) 種別の合算      → 陰性は**承認済みアセットの実写**を種別ごとに個別に置く
                        （BOOST / NET / ギャラリー / セムテックス）。まとめて 1 回で数えない。
  (4) 0 件のとき      → 候補 0 は「候補 0」と明示して出す（合格の体裁にしない）。
                        本試験は陽性が 1 件でも落ちたら FAIL にするので、空振りでは通らない。

使い方:  py -3 tools/test_ball_gate.py
"""
from __future__ import annotations

import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = os.path.join(ROOT, "tools", "xgear_glow_check.py")
FIX = os.path.join(ROOT, "tests", "fixtures", "glow")

# 陽性 = 必ず 🔴 が出なければならない（= 前照灯が作った無地の球の実写）
POSITIVE = [
    ("ball_pos_headlight_t60.png",  "前照灯 600k lm の光溜まり t=60"),
    ("ball_pos_headlight_t70.png",  "前照灯 600k lm の光溜まり t=70"),
    ("ball_pos_headlight_t110.png", "前照灯 600k lm の光溜まり t=110"),
]

# 陰性 = 🔴 を出してはならない（= 承認済みの実物。偽陽性の確認）
NEGATIVE = [
    ("assets/reference/items/item_boost_01_near.png", "ITEM_BOOST_01 至近（承認済み）"),
    ("assets/reference/items/item_net_01_near.png",   "ITEM_NET_01 至近（承認済み・幾何比 1.16 の球域 ⚠ が出ていた個体）"),
    ("assets/reference/items/v62_15_gallery_near.png", "v62-15 至近ギャラリー 3 種（承認済み）"),
    ("assets/reference/items/semtex_v62_9_near4m.png", "SEMTEX_01 至近 4m（承認済み）"),
    # 🔴 v62-16 継続2 §3: 引き継ぎで「未検証」と書いた 2 件を実機で撮って追加した。
    #   KING_ORB_01 は**球状の承認済みアセット**（幾何比 1.16）= 本ゲートが最も誤爆しやすい個体。
    #   ギャラリー構図には turf ball（面のある緑球）とエネルギー弾の光条が同時に写る。
    ("tests/fixtures/glow/ball_neg_king_orb_t320.png", "KING_ORB_01 王の刻 t=320（球状の承認済み = 誤爆しやすい）"),
    ("tests/fixtures/glow/ball_neg_king_orb_t340.png", "KING_ORB_01 王の刻 t=340"),
    ("tests/fixtures/glow/ball_neg_glow_gallery.png",  "発光ギャラリー（turf ball の面 + エネルギー弾の光条）"),
]


def run(path):
    r = subprocess.run([sys.executable, CHECK, "--no-hud", "--ball", path],   # v195: 合成画像 = HUD 無し
                       capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return r.returncode == 1, (r.stdout or "")


def main():
    fails = []
    print("===== test_ball_gate（--ball 検出器の対照試験）=====")
    print("-- 陽性対照: 無地の球 → 🔴 が出ること --")
    for name, desc in POSITIVE:
        p = os.path.join(FIX, name)
        if not os.path.exists(p):
            fails.append("陽性 fixture 欠落: %s" % name)
            print("  🔴 %-42s fixture がない（検査が空振りする）" % desc)
            continue
        hit, out = run(p)
        line = next((l for l in out.splitlines() if "無地の球" in l and "🔴" in l), "")
        print("  %s %-42s %s" % ("✅" if hit else "🔴", desc,
                                 line.split("塊")[-1][:78] if line else "検出なし"))
        if not hit:
            fails.append("陽性が撃てていない: %s" % name)

    print("-- 陰性対照: 承認済みの実物 → 🔴 を出さないこと --")
    for rel, desc in NEGATIVE:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            print("  ⚠  %-42s 画像がない（判定不能 — 合格に数えない）" % desc)
            fails.append("陰性画像欠落: %s" % rel)
            continue
        hit, out = run(p)
        n = sum(1 for l in out.splitlines() if l.startswith("[GLOW-BALL]") and "box=" in l)
        print("  %s %-42s 走査した明塊 %d 個" % ("🔴 偽陽性" if hit else "✅", desc, n))
        if hit:
            fails.append("偽陽性: %s" % rel)

    print("")
    if fails:
        print("🔴 test_ball_gate FAIL（%d 件）" % len(fails))
        for f in fails:
            print("   - %s" % f)
        return 1
    print("✅ test_ball_gate ALL PASS（陽性 %d / 陰性 %d）" % (len(POSITIVE), len(NEGATIVE)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
