# -*- coding: utf-8 -*-
"""C-2N-C: 発注表（盤面 C2NB の結晶を手続き生成へ）= order_c2nb.py の行をそのまま使い、結晶の行を外す。

   Ric 裁定 2026-11-07: 「ai 3D studio で作ったコアは柱の継ぎ目に断層があり、フィールドには不十分。同じ形を各所に並べると似たり寄ったりになる。
   → CC が手続き生成しているクリスタルを磨き、参照に近づける方針にする。ai 3D studio の結晶は使わない。発注表から結晶の行を外す（他の行は残す）」

   行の分け方（🔴 機械で決める = 下の 3 つの集合。各行の主役 = プロンプトの最初の名詞）:
     OUT       = 結晶が主役の行 → 外す（crystal_gen.py の手続き生成）
     STRIP     = 石の本体が主役で、結晶は付属（冠・被せ）→ 残す。プロンプトから結晶の部分を外し、結晶は手続き生成で付ける
     ASK       = 機能の標（状態の色で光る結晶が本体）→ 残す（直し 2 のまま）。🔴 Ric の裁定（結晶とみなして外すか）
   py -3 -B -X utf8 order_c2nc.py → ..\\order_c2nc.md"""
import contextlib
import io
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "kit"))
sys.path.insert(0, H)
import design_c2nc as C  # noqa: E402
import order_c2nb as OB  # noqa: E402

OB.C = C       # 行の文言・材の言葉 = C-2N-C の設計（同じ関数を C-2N-C の盤面で回す = 行を書き写さない）

OUT = {1: "コアの山 = crystal_gen.mountain（足元 r 38・高さ 76m・底 ÷ 高さ 0.98）",
       4: "拠点の尖塔 = crystal_gen.cluster（16m・種 41・陣営の白い光 GLOW_A / GLOW_B）",
       6: "衛星の結晶塔 = いまは手続きの柱（仮）→ crystal_gen.cluster に置き換える（台帳 C-153）",
       10: "胸壁のひれ = いまは置いていない → crystal_gen.crystal の小さな刃（台帳 C-153）",
       11: "陰の結晶列 = crystal_gen.cluster（kind shade・岩の台は手続きの CLIFF）",
       12: "大きな群生 = crystal_gen.cluster（outer_cavity・satellite・cavity_low）",
       13: "中の群生 = crystal_gen.cluster（halo_top）",
       14: "縁の結晶の群生 = crystal_gen.cluster（rim_crys・岩は手続きの ROCK）"}
STRIP = {3: ("crown crystals", "冠の結晶 = crystal_gen.cluster（kind pylon_crown・柱ごとに種が違う）",
             "Tall slender obelisk pylon, square tapered shaft, flat top (a crystal crown is added separately)"),
         15: ("crystals", "塔の頭の結晶 = crystal_gen.cluster（kind rim_gate）",
              "Colossal ceremonial gateway, two massive stone towers joined by a pointed arch at the top, flat tower tops (crystals are added separately)")}
ASK = {5: "サブ拠点の標の結晶の刃（SUB = 制圧で色が変わる標）",
       7: "中継の標の結晶の刃（RELAY = 淡い青白の標）"}


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        B = C.make(routes=False)
    c = OB.counts(B)
    rows = OB.order_rows(c, B)
    by_no = {r[0]: r for r in rows}
    assert set(OUT) | set(STRIP) | set(ASK) <= set(by_no), "🔴 行の番号が order_c2nb と合わない"
    keep = []
    for r in rows:
        if r[0] in OUT:
            continue
        if r[0] in STRIP:
            lab, _, shape = STRIP[r[0]]
            parts = [p for p in r[8] if p[0] != lab]
            assert len(parts) == len(r[8]) - 1, "🔴 外す部分 %r が行 #%d に無い" % (lab, r[0])
            use = r[2] + "。🔴 C-2N-C: " + STRIP[r[0]][1] + " = 発注しない"
            r = r[:2] + (use,) + r[3:7] + (shape, parts) + r[9:11] + ("🔴 結晶の部分を外した（C-2N-C）",)
        elif r[0] in ASK:
            r = r[:11] + ("変わらない・🔴 裁定（下の §2）",)
        else:
            r = r[:11] + ("変わらない",)
        keep.append(r)
    out = []
    W = out.append
    W("# C2NB の発注表（C-2N-C 版・機械で書いた = `designer\\order_c2nc.py`。行の中身 = `order_c2nb.py` を C-2N-C の設計で回した）")
    W("")
    W("- 🔴 Ric 裁定（2026-11-07）: **ai 3D studio の結晶は使わない**。結晶は CC の手続き生成（`kit\\crystal_gen.py`）で作る。発注表から結晶の行を外した（他の行は残した）。")
    W("- 材の表・共通の決まり（Prism 3.1・PBR・Remove shadows・GLB・置き場）は `order_c2nb.md` §1・§2 の頭のまま。🔴 CORE の行の材の値だけ C-2N-C で変わった（無色の澄んだ結晶 = 下の §3）。")
    W("")
    W("## 1. 外した行（結晶が主役 = 手続き生成）")
    W("")
    W("| # | 名前 | 何で作るか |")
    W("|---|---|---|")
    for no in sorted(OUT):
        W("| %d | %s | %s |" % (no, by_no[no][1], OUT[no]))
    for no in sorted(STRIP):
        W("| %d（一部）| %s の %s | %s |" % (no, by_no[no][1], STRIP[no][0], STRIP[no][1]))
    W("")
    W("## 2. 🔴 Ric に決めてほしい行（機能の標 = 結晶が本体）")
    W("")
    W("- 下の 2 行は「状態の色で光る結晶」が標そのもの = 群生とは役割が違う。**既定 = 残した（直し 2 のプロンプトのまま）**。結晶とみなして外すなら、手続き生成の標（いまの仮の柱）を crystal_gen で作る（台帳 C-153）。")
    for no in sorted(ASK):
        W("  - #%d %s: %s" % (no, by_no[no][1], ASK[no]))
    W("")
    W("## 3. 残した行")
    W("")
    W("| # | 名前 | 用途 | 寸法 m（幅 × 奥 × 高） | 面数 | 数 | 面数 × 数 | 置き場 | C-2N-B から |")
    W("|---|---|---|---|---:|---:|---:|---|---|")
    tot = {"構造": 0, "景": 0}
    for r in keep:
        no, nm, use, dims, tris, n, place = r[:7]
        tot[r[10]] += tris * n
        W("| %d | %s | %s | %s | ≤ %s | %d | %s | %s | %s |" % (no, nm, use, " × ".join(("%g" % v) for v in dims), format(tris, ","), n, format(tris * n, ","), place, r[11]))
    for r in OB.CAND:
        no, nm, use, dims, tris, n, place = r[:7]
        W("| %d | %s | %s | 比 %s | ≤ %s | （%d） | — | %s | 変わらない（候補） |" % (no, nm, use, " : ".join("%g" % v for v in dims), format(tris, ","), n, place))
    W("| — | SUPPORT_01 / OPERATOR_01 | 機体（Ric が生成中）| 最長辺 3.2 | 約 13,000 | 10 機 | 130,000 | gears/ | 変わらない |")
    W("")
    W("**発注の三角形の目安（数 × 面数の上限）: 約 %.1f 万**（構造 %.1f 万・景 %.1f 万・機体 13 万）。結晶は手続き生成 = この表の外（建てた盤面の三角形は `data/cc_halo_b.build.json`）。" % (
        (tot["構造"] + tot["景"] + 130000) / 1e4, tot["構造"] / 1e4, tot["景"] / 1e4))
    W("")
    W("## 4. 英語のプロンプト（残した行・そのまま貼れる形）")
    W("")
    for r in keep + list(OB.CAND):
        W("%d. **%s** — \"%s\"" % (r[0], r[1], OB.prompt(r)))
    W("")
    seq = [n for n in OB.ORDER_SEQ if n not in OUT]
    W("## 5. 頼む順")
    W("")
    W("**%s**（C-2N-B の順から外した行を除いた）。🔴 3・15 はプロンプトが変わった（結晶の部分を外した）= 作り直し。ほかは C-2N-B の発注のまま使える。" % " → ".join(str(x) for x in seq))
    io.open(os.path.join(H, "..", "order_c2nc.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[ORDER-C2NC] 外した %d 行 %s ・結晶を外した %d 行 %s ・裁定 %d 行 %s ・残した %d 行 ・面数 %d" % (
        len(OUT), sorted(OUT), len(STRIP), sorted(STRIP), len(ASK), sorted(ASK), len(keep), tot["構造"] + tot["景"] + 130000))


if __name__ == "__main__":
    main()
