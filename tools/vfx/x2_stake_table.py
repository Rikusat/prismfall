"""杭の表の生成器（RI1 段 2・DESIGN_ri1.md §14.4）

スローフィールドの杭は「見た目 = 判定」（R-3）。網 SM_X2_IceSpikes3 は tools/vfx/x2_meshes.py の ice_spikes3（種 23）が作る。
この台本は同じ作りを控えの口（rec）つきで走らせ、杭 1 本ずつの数を C++ の表 XGearCCStakeTable.h に書き出す。

確かめ（どれか 1 つでも外れたら 🔴 で止まり、表を書かない）:
  ① 控えの口を付けても網が 1 字も変わらない（頂点と三角の並びが同じ = 乱数の並びを変えていない）
  ② 杭 1 本ずつの頂点が、表の形（軸に沿った長さ 0〜背・軸からの距離 ≤ 太さの式 × 六角の凸凹の上限）の内に在る
  ③ 杭の数・飛び出す時刻の範囲が設計（126 本・1.15〜1.60 秒）の内

使い方:
  py -3 -X utf8 tools/vfx/x2_stake_table.py            # 確かめ ①〜③ と飛び出す時刻の中央値を出すだけ（何も書かない）
  py -3 -X utf8 tools/vfx/x2_stake_table.py --write    # 表を書く（tools/ue/cpp_src/XGear/XGearCCStakeTable.h）
     🔴 段 2b（docs/100 §12.3）で規則は杭に触れたかを見なくなり、表は C++ から外した = 今は書かない（引数なしで書き戻していた穴を 2026-12-23 にふさいだ）
  py -3 -X utf8 tools/vfx/x2_stake_table.py --check    # 書かずに、今の表が今の網と同じかだけ見る（違えば 🔴・終了の値 1）
  py -3 -X utf8 tools/vfx/x2_stake_table.py --neg      # 陰性対照: 表の 1 本の太さを 2 割細くした版で ② が 🔴 になる事を見る
"""
import hashlib
import math
import os
import runpy
import struct
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCStakeTable.h")


def mesh_sha(m):
    h = hashlib.sha256()
    h.update(struct.pack("<%df" % len(m.v), *m.v))
    h.update(struct.pack("<%di" % len(m.t), *m.t))
    return h.hexdigest()


def prof_r(s, y):
    """軸に沿った長さ y（cm）での太さ（cm・六角の平均）。肩まで = 先細り・肩から先 = 先端へ 0"""
    r0 = s["br"] * s["rm"]
    if y <= s["ysh"]:
        return r0 * (1.0 - s["taper"] * max(y, 0.0) / max(s["ysh"], 1e-6))
    return r0 * (1.0 - s["taper"]) * max(s["hh"] - y, 0.0) / max(s["hh"] - s["ysh"], 1e-6)


def check_vertices(m, rec, stride, shrink_one=False):
    """② 杭ごとの頂点が表の形の内に在るか。返り = (🔴 の数, 行の一覧)"""
    bad = 0
    worst_ratio = -1.0
    worst_ya_lo = 0.0
    worst_ya_hi = 0.0
    lines = []
    for i, s in enumerate(rec):
        if shrink_one and i == 0:
            s = dict(s); s["br"] *= 0.80   # 表の太さだけ 2 割細く（六角の凸凹の線は変えない）
        Bx, By = s["u"] * 100.0, s["v"] * 100.0
        ax = s["ax"]
        rmax = 0.0
        ya_lo, ya_hi = 1e9, -1e9
        for vi in range(s["v0"], s["v1"]):
            p = m.v[vi * stride: vi * stride + 3]
            w = (p[0] - Bx, p[1] - By, p[2])
            ya = w[0] * ax[0] + w[1] * ax[1] + w[2] * ax[2]
            pp = (w[0] - ax[0] * ya, w[1] - ax[1] * ya, w[2] - ax[2] * ya)
            perp = math.sqrt(pp[0] ** 2 + pp[1] ** 2 + pp[2] ** 2)
            ya_lo = min(ya_lo, ya); ya_hi = max(ya_hi, ya)
            r = prof_r(s, ya)
            if ya < s["ysh"] - 0.5 and r > 1.0:          # 柱の部分（先端の片は先が軸から少しずれる = 長さだけ見る）
                rmax = max(rmax, perp / r)
        # 線 = その杭の六角の頂点の半径の最大 ÷ 平均（表の太さは平均 = 六角の出っ張りの分だけ頂点が外へ出る・それより外は 🔴）
        lim = s["rmx"] / s["rm"] + 0.005
        ok = rmax <= lim and ya_lo >= -0.5 and ya_hi <= s["hh"] + 0.5
        if not ok:
            bad += 1
            lines.append("🔴 杭 %d: 軸からの距離 / 太さの式 の最大 %.3f（線 = 六角の最大 ÷ 平均 %.3f）・軸に沿った長さ %.1f〜%.1f cm（表 0〜%.1f）" % (i, rmax, lim, ya_lo, ya_hi, s["hh"]))
        worst_ratio = max(worst_ratio, rmax - lim)
        worst_ya_lo = min(worst_ya_lo, ya_lo)
        worst_ya_hi = max(worst_ya_hi, ya_hi - s["hh"])
    lines.append("杭 %d 本の頂点: 軸からの距離 / 太さの式 − 線（杭ごとの六角の最大 ÷ 平均）の最大 %+.4f（0 以下 = 内）・軸に沿った長さの下の外れ %.2f cm・上の外れ %.2f cm" % (len(rec), worst_ratio, worst_ya_lo, worst_ya_hi))
    return bad, lines


def render(rec, sha, nv, nt, lo, hi):
    L = []
    L.append("// 🔴 生成物（手で直さない）: tools/vfx/x2_stake_table.py が tools/vfx/x2_meshes.py の ice_spikes3（種 23）から書いた。")
    L.append("//   網 SM_X2_IceSpikes3（スローフィールドの杭）と同じ杭 = 見た目 = 判定（R-3・DESIGN_ri1.md §14.4）。網を変えたらこの台本を回し直す（--check が食い違いを 🔴 で出す）。")
    L.append("//   網の指紋 sha256 = %s（頂点 %d・三角 %d）" % (sha, nv, nt))
    L.append("#pragma once")
    L.append("")
    L.append("namespace XGearCCStakeTable")
    L.append("{")
    L.append("\t// 網を作った区画の半径（m）= 描く時は 半径 / 14 で縮める（XGearCCCombatView8.cpp の DrawX3Field と同じ）")
    L.append("\tinline constexpr float BaseRm = 14.f;")
    L.append("\t// 網の外枠（cm・回す前）= 実機で網の資産 SM_X2_IceSpikes3 の外枠と突き合わせる（1 cm より違えば、網と表が別の版 = 🔴）")
    L.append("\tinline constexpr float MeshMin[3] = { %.2ff, %.2ff, %.2ff };" % lo)
    L.append("\tinline constexpr float MeshMax[3] = { %.2ff, %.2ff, %.2ff };" % hi)
    L.append("\t// 杭 1 本 = 根元 X Y（cm・区画の中心から・回す前）/ 軸 Ax Ay Az（単位の向き）/ 背 HH（軸に沿って根元から先まで cm）/ 肩 YSh（先細りが先端の片に変わる所 cm）")
    L.append("\t//   / 根元の太さ R0（cm・六角の頂点の平均）/ 先細り Taper（肩で R0 × (1 − Taper)）/ 飛び出す時刻 Te（秒・場の始まりから）/ 段 Tier（0 大・1 中・2 小）")
    L.append("\tstruct FStake { float X, Y, Ax, Ay, Az, HH, YSh, R0, Taper, Te; int Tier; };")
    L.append("\tinline constexpr int Num = %d;" % len(rec))
    L.append("\tinline constexpr FStake Stakes[Num] = {")
    for s in rec:
        L.append("\t\t{ %.3ff, %.3ff, %.6ff, %.6ff, %.6ff, %.3ff, %.3ff, %.3ff, %.5ff, %.5ff, %d }," % (
            s["u"] * 100.0, s["v"] * 100.0, s["ax"][0], s["ax"][1], s["ax"][2], s["hh"], s["ysh"], s["br"] * s["rm"], s["taper"], s["te"], s["tier"]))
    L.append("\t};")
    L.append("}")
    L.append("")
    return "\n".join(L)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    X = runpy.run_path(os.path.join(REPO, "tools", "vfx", "x2_meshes.py"))
    stride = X["STRIDE"]
    rec = []
    m = X["ice_spikes3"](rec=rec)
    m0 = X["build_all"]()["IceSpikes3"]
    red = 0
    # ①
    same = (m.v == m0.v) and (m.t == m0.t)
    print("%s ① 控えの口を付けた網と、content が建てる網（build_all の IceSpikes3）: 頂点 %d / %d・三角 %d / %d・%s" % (
        "✅" if same else "🔴", len(m.v) // stride, len(m0.v) // stride, len(m.t) // 3, len(m0.t) // 3, "1 字も同じ" if same else "違う"))
    red += 0 if same else 1
    # ②
    bad, lines = check_vertices(m, rec, stride, shrink_one=(mode == "--neg"))
    for ln in lines[-6:]:
        print(("✅ " if bad == 0 else "🔴 ") + "② " + ln if not ln.startswith("🔴") else "   " + ln)
    red += 1 if bad else 0
    # ③
    tes = [s["te"] for s in rec]
    tiers = [sum(1 for s in rec if s["tier"] == k) for k in range(3)]
    ok3 = len(rec) == 126 and min(tes) >= 1.15 and max(tes) <= 1.60
    print("%s ③ 杭 %d 本（大 %d・中 %d・小 %d）・飛び出す時刻 %.3f〜%.3f 秒（設計 126 本・1.15〜1.60）・背 %.0f〜%.0f cm" % (
        "✅" if ok3 else "🔴", len(rec), tiers[0], tiers[1], tiers[2], min(tes), max(tes), min(s["hh"] for s in rec), max(s["hh"] for s in rec)))
    red += 0 if ok3 else 1
    if mode == "--neg":
        print("陰性対照: ② が 🔴 になれば計器は働いている → %s" % ("✅ 働いている" if bad > 0 else "🔴 働いていない"))
        return 0 if bad > 0 else 1
    if red:
        print("🔴 %d 件 = 表を書かない" % red)
        return 1
    lo, hi = m.bounds()
    text = render(rec, mesh_sha(m), len(m.v) // stride, len(m.t) // 3, tuple(lo), tuple(hi))
    if mode == "--check":
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        same_h = cur.replace("\r\n", "\n") == text
        print("%s 今の表 %s と今の網から作った表: %s" % ("✅" if same_h else "🔴", os.path.relpath(OUT, REPO), "同じ" if same_h else "違う（網が変わった = 回し直す）"))
        return 0 if same_h else 1
    med = sorted(tes)[len(tes) // 2 - 1 : len(tes) // 2 + 1]
    print("飛び出す時刻の中央値 %.3f 秒（規則の効き始め EffectSec 1.40 と ±0.03 秒の内か = %s）" % (sum(med) / 2.0, "✅" if abs(sum(med) / 2.0 - 1.40) <= 0.03 else "🔴"))
    if mode != "--write":
        print("（書いていない = 書くのは --write の時だけ）")
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("✅ 書いた: %s（杭 %d 本・網の指紋 %s）" % (os.path.relpath(OUT, REPO), len(rec), mesh_sha(m)[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
