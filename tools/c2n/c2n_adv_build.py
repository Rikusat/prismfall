# -*- coding: utf-8 -*-
"""C-2N 敵対的レビューのブリーフ（2 版目）。
   入力 = c2n_crit_prep.py で作った ADV の組（批評役と同じ形 + 走行の框 D1〜D5）と、前のラウンドの発見の一覧（findings_ranked.json）。
   足す物 = 前の盤面の実画面（C-2R の最終版の枚から切り出し P1〜P4）/ 前の盤面を同じ道具・同じ空と光で描いた物（Q1〜Q3 = 陰性対照の絵）/ 発注表（中立の写し）。
   🔴 設計役の説明（何をどう変えたか・なぜか）は入れない。
   py -3 -X utf8 c2n_adv_build.py <ADV のブリーフ> <findings_ranked.json>"""
import io
import json
import os
import shutil
import sys

from PIL import Image

S = os.path.dirname(os.path.abspath(__file__))
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
brief_p, find_p = sys.argv[1], sys.argv[2]
crit = io.open(brief_p, encoding="utf-8").read()
F = json.load(io.open(find_p, encoding="utf-8"))
fol = os.path.basename(brief_p).split("_")[1]
d = os.path.join(S, "crit", fol)
assert os.path.isdir(d), d

# 前の盤面の実画面: C-2R の比較の枚（3 枚横並び・見出し 34px）の右 = 最終版 を切り出す
PREV = [("P1", "C2R_F1_aerial_ref.jpg", "前の盤面を建てて、ゲームの中で撮った画面: 上空から斜めに見下ろす（夜の照明）"),
        ("P2", "C2R_F3_chase_baseA.jpg", "同じ盤面の走行中の画面: 出撃点の前（手前の機体はプレイヤーの機体）"),
        ("P3", "C2R_F4_chase_lane_c.jpg", "同じ盤面の走行中の画面: 中央レーン"),
        ("P4", "C2R_F6_chase_plaza.jpg", "同じ盤面の走行中の画面: コアの広場")]
paths = []
for fid, fn, cap in PREV:
    im = Image.open(os.path.join(REPO, "assets", "preview", "CC", fn)).convert("RGB")
    W, H = im.size
    crop = im.crop((1608, 34, 2400, H))
    p = os.path.join(d, fid + ".png")
    crop.save(p)
    paths.append((fid, p, cap))
NC = [("Q1", "v3_labels.png", "前の盤面の作りを、この設計案と同じ道具・同じ空と光で描いた物（v3 と同じ構図・白い札は場所の名前）"),
      ("Q2", "d1_bloom.png", "同（走行中の画面: 出撃点 → コアの方向）"),
      ("Q3", "d2_bloom.png", "同（走行中の画面: 中央レーン → コアの方向）")]
for fid, fn, cap in NC:
    p = os.path.join(d, fid + ".png")
    shutil.copyfile(os.path.join(S, "boardA_nc", "render", fn), p)
    paths.append((fid, p, cap))
order_p = os.path.join(d, "ORDER.md")
shutil.copyfile(os.path.join(S, "order_fix1_neutral.md"), order_p)

head = crit[crit.index("■ 盤面の事実"):crit.index("■ 品質基準")].rstrip()
crit_block = crit[crit.index("■ 品質基準"):crit.index("■ 出すもの")].rstrip()
L = ["あなたはゲームの盤面の設計案の「敵対的レビュー」を担当する。別の批評役 3 体が同じ品質基準で、この設計案の 1 つ前の版を採点し、その発見を受けて設計の側が 1 ラウンド直した。",
     "下に、その発見の一覧（順位つき）を渡す。🔴 設計の側の説明（何をどう変えたか・なぜか）は渡さない。資料に見えるもの・書かれた数だけを根拠にする。",
     "🔴 下に挙げたファイル以外は読まないこと（ほかのファイルやフォルダを開かない・検索しない・コマンドを走らせない）。",
     "",
     "■ あなたの役目",
     "  依頼主は、前の盤面を建ててゲームの中で見て「盤面の中が何も変わっていない。v3（参照画像 R1）のようなマップに移行したい」と判定した。この設計案はそれを受けて 0 から作り直した物。",
     "  この設計案で建てたら、確認部屋（ゲームの中で実際に走って見る場所）で依頼主が「v3 と違う」「何も変わっていない（前の盤面と同じ）」と言う理由を探す。",
     "  あわせて「暗くて確かめられない所」（逆光・影・暗さで形や色が読めない）と「光（太陽の向き・影・明るさ）による陣営の有利不利」が起きないかを探す。",
     "  批評役が見落とした所・甘く見た所を疑う。前のラウンドの発見が本当に直っているかも確かめる。",
     "  図と絵コンテは仮の形（ブロックアウト）で描いてある。建てるときは発注表（ORDER.md）の資産で置き換わる。建てた後の見えは、仮の形・発注表（プロンプト・寸法）・空と光の値・数をあわせて読む。",
     "  点を甘くしない。ただし資料に見えるもの・書かれたもの以外を根拠にしない（推測で問題を作らない）。",
     "",
     head,
     "",
     "■ 前の盤面（比べるため。作りの事実 = 平坦な長方形の盤面 444 × 230m を高さ 8m の壁 228 枚で区切り、低い遮蔽 32・中央にコアの台）"]
for fid, p, cap in paths:
    L.append("  %s %s : %s" % (fid, p, cap))
L += ["", "■ 発注表（建てるときに仮の形を置き換える資産・寸法・面数・英語のプロンプト）", "  %s" % order_p, "",
      crit_block, "", "■ 前のラウンドの発見の一覧（批評役 3 体・影響度の順。impact = 直ったときにその項目の点がどれだけ上がるかの見込み 1〜5。框の名前は前のラウンドの資料のもの）"]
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
      " prior_status は同じ根の発見をまとめて refs に並べてよい（全部の p をどれかに入れる）。new_findings は最大 10 件。直し方は書かない。"]
out = os.path.join(S, "crit", "ADV_%s_brief_full.txt" % fol)
io.open(out, "w", encoding="utf-8").write("\n".join(L))
print(out, len("\n".join(L)))
