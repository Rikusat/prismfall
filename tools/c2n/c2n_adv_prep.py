# -*- coding: utf-8 -*-
"""C-2N 敵対的レビューのブリーフ: 批評役と同じ資料の組（直した後の設計）+ 前のラウンドの発見の一覧（順位つき）。設計役の説明は渡さない。
   py -3 -X utf8 c2n_adv_prep.py <批評役の組のブリーフ（直した後の設計で作った物）> <発見の一覧の json>"""
import io
import json
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
brief_p, find_p = sys.argv[1], sys.argv[2]
crit = io.open(brief_p, encoding="utf-8").read()
F = json.load(io.open(find_p, encoding="utf-8"))
head = crit[:crit.index("■ 品質基準")]
crit_block = crit[crit.index("■ 品質基準"):crit.index("■ 出すもの")].rstrip()
L = ["あなたはこの盤面の設計案の「敵対的レビュー」を担当する。別の批評役 3 体が同じ品質基準でこの設計案（直す前の版）を採点し、その発見を受けて設計役が 1 ラウンド直した。",
     "その発見の一覧（順位つき）を下に渡す。🔴 設計役の説明（何をどう変えたか・なぜか）は渡さない。資料に見えるもの・書かれた数だけを根拠にする。",
     "",
     "🔴 あなたの役目: 「この設計案で建てたら、確認部屋（ゲームの中で実際に走って見る場所）で依頼主が『v3（参照画像）と違う』『何も変わっていない（前の盤面と同じ）』と言う理由」を探すこと。",
     "  あわせて「暗くて確かめられない所」と「光（太陽の向き・影・明るさ）による陣営の有利不利」が起きないかも探す。批評役が見落とした所・甘く見た所を疑う。",
     "  前の盤面の要点（比べるため）: 平坦な長方形の盤面を高さ 8m の壁で 3 本のレーンに区切った作り。走行中のカメラ（高さ 1.45m）からは壁の外が見えず、コアは遠くの小さな柱にしか見えなかった。",
     "  点を甘くしない。ただし資料に見えるもの以外を根拠にしない（推測で問題を作らない）。",
     ""]
L.append(head.split("■ 設計案の資料")[1].join(["■ 設計案の資料", ""]) if False else head[head.index("■ 盤面の事実"):])
L += [crit_block, "", "■ 前のラウンドの発見の一覧（批評役 3 体・影響度の順。impact = 直ったときにその項目の点がどれだけ上がるかの見込み 1〜5）"]
for k, f in enumerate(F, 1):
    L.append("  p%02d [%s] 影響度の和 %s ｜ %s" % (k, f["criterion"], f.get("impact_sum", "?"), f["what"]))
    if f.get("evidence"):
        L.append("       見えたもの: %s" % f["evidence"])
L += ["", "■ 出すもの（次の JSON だけを ```json と ``` で囲んで出す）",
      '{"prior_status": [{"refs": ["p01"], "status": "直っている|一部|残る|悪化|判断できない", "evidence": "資料のどこに何が見えるか（1 文）"}],',
      ' "new_findings": [{"id": "n1", "kind": "v3と違う|何も変わっていない|暗くて確かめられない|光の有利不利|ゲーム性|作れない|見落とし",',
      '                   "criterion": "1a", "frames": ["D1"], "impact": 整数1〜5, "evidence": "資料のどこに何が見えるか・どの数か（1 文）", "what": "依頼主がそう言う理由（1 文）"}],',
      ' "top3": ["最も重い 3 件の id と、それが重い理由（各 1 文）"],',
      ' "opened": ["開いたファイルの完全なパスを全部（開いた順）"]}',
      " new_findings は最大 10 件。直し方は書かない。"]
out = os.path.join(S, "crit", "ADV_brief.txt")
io.open(out, "w", encoding="utf-8").write("\n".join(L))
print(out, len("\n".join(L)))
