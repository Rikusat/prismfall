# -*- coding: utf-8 -*-
"""v190 §2: 家族色どうし / 家族色と**金 SENTRY** の色距離を数で出す（docs/73 §2.1）。

🔴 なぜ要るか:
  Ric 裁定「家族色は黄。金は王の刻の SENTRY のみ（不変）」。
  = 金と黄は**別の信号**でなければならない（金 = 特別な獲物 / 黄 = 誰かの機体）。
  v166 で家族間の最小距離 0.046 が問題になったのと同じ型を、金に対しても見る。

🔴 この道具が測るのは「**原本の色**」:
  - 家族色 = 登録簿の値。ただし yellow は**テクスチャ実測**（docs/73 §2.1「機体はテクスチャが正」）
  - 金 = C++ の定義色（XGearMob.cpp のリテラル）
  レンダリング後の画素ではない。実写の比較は別の量なので、混ぜて報告しない（§5.33）。

使い方:
  py -3 tools/xgear_color_distance.py
"""
from __future__ import annotations

import colorsys
import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOB = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearMob.cpp")

# 🔴 金の色は**ソースから引く**（この表に写すと真実源が 2 つになる / §5.28）。
GOLD_PATTERNS = [
    (r"const FColor Gold = FLinearColor\(([\d.]+)f, ([\d.]+)f, ([\d.]+)f\)", "金 SENTRY 本体ライト"),
    (r"FLinearColor\(1\.55f, 1\.34f, 0\.86f\)", "金 PE 発光"),
    (r"GoldLight->SetLightColor\(FLinearColor\(([\d.]+)f, ([\d.]+)f, ([\d.]+)f\)\)", "金 照り返し"),
]


def hsv(r, g, b):
    m = max(r, g, b)
    if m > 1.0:            # HDR 値は色相を保ったまま正規化して比べる
        r, g, b = r / m, g / m, b / m
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360.0, s, v


def dh(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def read_gold():
    src = io.open(MOB, encoding="utf-8", errors="replace").read()
    out = []
    for pat, name in GOLD_PATTERNS:
        m = re.search(pat, src)
        if not m:
            continue
        if m.groups():
            rgb = tuple(float(x) for x in m.groups())
        else:
            rgb = (1.55, 1.34, 0.86)
        out.append((name, rgb, hsv(*rgb)))
    return out


def main() -> int:
    sys.path.insert(0, os.path.join(REPO, "tools"))
    import xgear_gear_keys as gk

    gold = read_gold()
    if not gold:
        print(f"🔴 金の定義色をソースから引けなかった: {MOB}")
        return 2
    fam = dict(gk.FAMILY_HUE)

    W = 100
    print("=" * W)
    print("[COLOR-DIST] 家族色と金 SENTRY の色距離（🔴 **原本の色**。レンダリング後ではない）")
    print("=" * W)
    print(f"  金の定義色（{os.path.basename(MOB)} から直読み / 表に写さない）:")
    for name, rgb, (H, S, V) in gold:
        print(f"    {name:<20} RGB({rgb[0]:.2f},{rgb[1]:.2f},{rgb[2]:.2f})"
              f"  H={H:6.1f}°  S={S:.3f} V={V:.3f}")
    print()
    print("  家族色 → 金 までの色相距離:")
    hdr = "    %-20s" % "家族" + "".join("%12s" % n.replace("金 ", "") for n, _, _ in gold)
    print(hdr)
    worst = (None, 999.0)
    for fn, fh in sorted(fam.items(), key=lambda kv: kv[1]):
        ds = [dh(fh, g[2][0]) for g in gold]
        if min(ds) < worst[1]:
            worst = (fn, min(ds))
        print("    %-20s" % fn + "".join("%11.1f°" % d for d in ds))
    print()
    # 🔴 近い / 遠いの線引きは CC が決めない。数を出し、判断は Ric に渡す。
    print(f"  🔴 金に最も近い家族 = **{worst[0]}**（最小色相距離 **{worst[1]:.1f}°**）")
    print("     ⚪ 近すぎるかどうかの裁定は Ric。この道具は**数を出すだけ**で、色を変えない。")
    print()
    print("  家族どうしの距離（v166 の『最小 0.046』と同じ型の再計算）:")
    ks = sorted(fam.items(), key=lambda kv: kv[1])
    mn = (None, 999.0)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            d = dh(ks[i][1], ks[j][1])
            print(f"    {ks[i][0]:<20} ↔ {ks[j][0]:<20} {d:6.1f}°")
            if d < mn[1]:
                mn = ((ks[i][0], ks[j][0]), d)
    print(f"  🔴 家族間の最小 = **{mn[1]:.1f}°**（{mn[0][0]} ↔ {mn[0][1]}）")
    print()
    # ══════ 🔴 v194 §3（C-70・Ric 裁定）: 実写経路は**閉じた** ══════
    #   v190〜v193 で、暗所の画面から色を自動で測る器を 8 度作り直して全部壊れた。
    #   最後は金 SENTRY（定数 43.9°）を陽性対照にして **0/24**、
    #   どれだけ絞っても ≤5° に入らないことが確定した（docs/56 §5.83）。
    #   → **実写からの色距離は出さない。目で判定する。**
    print("  🔴 **実写（レンダリング後の画素）からの色距離は出しません** — C-70 で閉じました。")
    print("     理由: 金 SENTRY を陽性対照にした校正が **0/24**（v193 §1）。")
    print("           矩形は被写体の外接であって被写体の画素ではなく、暗所では背景が多数派になる。")
    print("     🔴 **金か黄かは INSPECT / 確認部屋 #8 で Ric が目で判定**（docs/56 §5.83）。")
    print("     ⚪ 上の『原本の色』は**登録簿の一致ゲート**として生き続けます")
    print("        （そちらは陰性対照を通っている = v191 §2 で 285→258 を検出した実績）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
