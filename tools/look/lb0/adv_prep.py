# -*- coding: utf-8 -*-
"""L-B 段 0c: 最後の敵対役（総覧）の資料。記憶なし・作った側の説明なし・批評役 4 体の発見の一覧あり・框は既定の見え（組 P + 足した框）。"""
import glob
import io
import os
import shutil

from PIL import Image

S = os.path.dirname(os.path.abspath(__file__))
C1 = os.path.join(S, "c1")
OUT = os.path.join(S, "adv")
REF = r"C:\Users\佐藤　陸\prismfall\prismfall\concept\ref\look_target\look_target_aaa_ref.png"
FRAMES = [("v3", "盤面の全景（南南西の上空 150m から）"), ("xas", "盤面の全景（南西の遠く・高さ 70m から）"), ("va", "外環の外・南西の崖の高さから中央を見る"),
          ("vb", "西の門の外・高さ 30m から中央を見る"), ("vd", "自陣の拠点の後ろ・高さ 28m から中央を見る"), ("ve", "南西の縁・高さ 32m から中央を見る"),
          ("vf", "縁の崖の上（結晶の群れの脇）から中央を見る"), ("d1", "走行のカメラ: 自陣の拠点（出撃点）"), ("d2m", "走行のカメラ: 中央レーンから側面の道へ"),
          ("d3m", "走行のカメラ: 中央レーンから反対の側面の道へ"), ("d6", "走行のカメラ: 東のサブ拠点からコアへ"), ("m2", "走行のカメラ: 中継の広場からコアへ"),
          ("osw", "走行のカメラ: 外環の道"), ("gw", "走行のカメラ: 西の門の広場から中央へ"), ("xgw", "西の門（外環の門・近く）"), ("xcr", "外周の結晶の群れ（近く）"),
          ("xck", "衛星（資源点）の結晶の群れ"), ("xcc", "コアの結晶の山（闘技場の床から見上げる）"), ("xhp", "ハロー（高架の環）の橋脚と梁（近く）"), ("xpy", "広場の口の柱（近く）"),
          ("xcv", "遮蔽と道（近く）"), ("xrw", "外環の腰壁（近く）"), ("xrc", "縁の崖の上の結晶と遠景"), ("xcp", "コアの広場（沈んだ闘技場）")]

C184 = """## 前の版の敵対的レビューで残った指摘（まだ直していない・今も当てはまるかを見てほしい）
1. 縁の崖が石垣（石を積んだ壁）に見える: 直線の割れ目・平らな暗い蓋石。
2. 細部の密度の逆転: 遊ぶ面（内側）が無地で、縁（崖・岩）が最も精細。
3. 橋脚が同じ形の列。
4. 崖の頂の蓋石（平らな石の板）が同じ物の繰り返し。
5. 遠景の台地が無地（単色の多角柱）。
"""

BRIEF = """あなたは 3D ゲームの背景美術と描画の「敵対的レビュー」の役です。作った側の説明は渡しません。目的は、作った側が見落としている欠点を見つけ切ることです。
このゲームのディレクターは、下の参照画像の水準を到達点と定め、いまの盤面を「造りが簡易的に見える」「結晶に透明感・きらめき・反射感が無い」と不合格にしています。

## 読んでよいファイル（これだけ）
- 基準: {crit}
- 参照（到達してほしい水準。ブラウザの帯・字幕・人物と機体は無視）: {ref}
- いまの盤面の框（{n} 枚・1600 × 900）: {frames}
{caps}
- 批評役 4 体（互いに独立・記憶なし）の点と発見の一覧: {findings}
- 前の版の残りの指摘: {c184}
- これから盤面に組み込む予定の部品 11 体の見本（単体の描画・無地の箱の置き換え用。左上から 遮蔽 4 種 / 橋脚 2 種 / 梁 / 胸壁 2 種 / 腰壁 2 種）: {assets}

## してほしいこと
1. 框を全部見る（Read で 1 枚ずつ）。参照と基準を読む。批評役の一覧は框を全部見た後に読む（先入観を避ける）。
2. **ディレクターが最初に指摘する物 上位 12 件**（影響の大きい順）。批評役が挙げていない物を優先して探す。1 件 = 何が見えるか（框の名前つき・事実）/ なぜ水準に届かないか / 基準の記号。
3. **不具合に見える物**（めり込み・突き抜け・宙に浮く・面の欠け・ちらつきの跡・切れた質感・不自然な色の面など）を框の名前と画面の位置つきで全部。
4. **批評役の発見の検算**: 一覧のうち、框に見えない・言い過ぎ・逆だと思う物を名指し（無ければ「無し」）。
5. **基準 13 個の自分の点**（0〜10・批評役の平均と 2 点以上違う基準は理由を 1 行）。
6. **前の版の残りの指摘 5 件**のそれぞれ: 今も当てはまる / 当てはまらない / 判断できない + 根拠の框。
7. **組み込む予定の部品 11 体**: これで無地の箱を置き換えたら、参照の水準に届くか。届かないなら、部品そのものに何が足りないか（形・質感・発光・縁の鋭さ・様式）。参照の構造物と比べて具体的に。
8. **意匠を保ったままの作り直しの案 上位 10 件**: 「ハロー（高架の環）・外環・沈んだ広場とコア・広場の口」という骨組みと、走れる面の形・当たりは変えられない。色相（薄紫の夕暮れ）も変えない。暗さは「暗い 1 割が L* 37 を下回らない」決まり。その中で効きの大きい順に、何を足す / 何を変える / どの框で確かめる。
9. 結晶について: 透明感・きらめき・反射感が無い理由を、框から読める範囲で分解する（形・材・光・周りの環境のどれが原因か）。

## 出し方
結果を {out} に Markdown（UTF-8）で書き出し、同じ内容を最後の返答にも貼る。開いたファイルの一覧を末尾に付ける。
甘くしない。ただし画像に見えた事実だけを根拠にする（推測は「推測」と書く）。色相・配色・盤面の配置・HUD・機体の意匠は対象外。
"""


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "frames"))
    for i, (nm, _c) in enumerate(FRAMES):
        src = glob.glob(os.path.join(C1, "frame_*_%s_A.png" % nm))
        if len(src) != 1:
            raise SystemExit("枚が無い: " + nm)
        Image.open(src[0]).convert("RGB").save(os.path.join(OUT, "frames", "%02d_%s.jpg" % (i + 1, nm)), quality=93)
    shutil.copy(os.path.join(S, "crit", "criteria.md"), os.path.join(OUT, "criteria.md"))
    Image.open(REF).convert("RGB").save(os.path.join(OUT, "reference_level.png"))
    shutil.copy(os.path.join(S, "intake0_peek.jpg"), os.path.join(OUT, "new_parts_preview.jpg"))
    txt = io.open(os.path.join(S, "crit_score.txt"), encoding="utf-8").read()
    # 批評役の一覧 = 点の表（組 P の行だけ）と発見（対照の説明・組の種類の札は渡さない）
    head = [ln for ln in txt.splitlines() if ln.startswith("| C") and "| P |" in ln]
    stat = txt[txt.index("■ 今の盤面 B"):txt.index("■ 陰性対照")]
    find = txt[txt.index("■ 発見事項"):]
    io.open(os.path.join(OUT, "critics_findings.md"), "w", encoding="utf-8").write(
        "# 批評役 4 体の点と発見（いまの盤面・同じ框のうち 14 枚を見た）\n\n| 批評役 | 組 | M | A | L | R | S | E | P | D | N | G | C | H | K | 計 /130 |\n"
        + "\n".join(head) + "\n\n" + stat + "\n" + find)
    io.open(os.path.join(OUT, "previous_leftovers.md"), "w", encoding="utf-8").write(C184)
    caps = "\n".join("  - %02d_%s = %s" % (i + 1, nm, cap) for i, (nm, cap) in enumerate(FRAMES))
    io.open(os.path.join(OUT, "brief_ADV.txt"), "w", encoding="utf-8").write(BRIEF.format(
        crit=os.path.join(OUT, "criteria.md"), ref=os.path.join(OUT, "reference_level.png"), n=len(FRAMES), frames=os.path.join(OUT, "frames"), caps=caps,
        findings=os.path.join(OUT, "critics_findings.md"), c184=os.path.join(OUT, "previous_leftovers.md"), assets=os.path.join(OUT, "new_parts_preview.jpg"),
        out=os.path.join(OUT, "result_ADV.md")))
    print("ok", len(FRAMES))


if __name__ == "__main__":
    main()
