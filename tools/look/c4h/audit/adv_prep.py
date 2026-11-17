# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の見えの監査 = 最後の敵対役 1 体の資料（tools/look/lb0/adv_prep.py の写し）。
渡す物 = 基準・参照・組み込み後の框（南東・12 枚 = 批評役の P と同じ）+ 批評役の見ていない寄り（重り・巻き上げ機・受け台 × 立った / 倒れた = 6 枚）
         + 組み込み前の框（同じ 12 枚 = 何が替わったかを見せる）+ 批評役 4 体の点と発見の一覧（框を全部見た後に読む）。
  py -3 -X utf8 adv_prep.py <撮った枚の dir> <crit_score の json> <出力 dir>"""
import io
import json
import os
import shutil
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crit_prep as CP  # noqa: E402

EXTRA = [("13_cw_up", "x_cw", "up", "寄り: 釣り合い重り（塔の頂の下）"), ("14_cw_down", "x_cw", "down", "寄り: 釣り合い重り"),
         ("15_winch_up", "x_winch", "up", "寄り: 巻き上げ機の小屋（台の脇）"), ("16_winch_down", "x_winch", "down", "寄り: 巻き上げ機の小屋"),
         ("17_saddle_up", "x_saddle", "up", "寄り: 水道橋の上の受け台（葉が立っている = 受け台だけ）"), ("18_saddle_down", "x_saddle", "down", "寄り: 受け台に葉が載った所")]

BRIEF = """あなたは 3D ゲームの背景美術と描画の「敵対的レビュー」の役です。作った側の説明は渡しません。目的は、作った側が見落としている欠点を見つけ切ることです。
対象は、円形の闘技盤の「可動橋」（外の台から中央の結晶へ倒れて道になる跳ね橋）。ディレクターは「仮組みに見えないか・材と石の言語が盤面とそろっているか・動く部品のつながり・来歴（採掘場の運搬の経路）として読めるか・立った姿と倒れた姿の両方・倒れる動き」で質を見ています。

## 読んでよいファイル（これだけ）
- 基準: {crit}
- 参照（到達してほしい作り込みの水準。橋は写っていない）: {ref}
- 今の橋（組み込み後）の框 {np} 枚: {dp}
{caps_p}
- 同じ框の「前」（仮の形だけの橋）{nr} 枚 = 何が替わったかの比べ: {dr}
- 批評役の見ていない寄り {nx} 枚: {dx}
{caps_x}
- 批評役 4 体（互いに独立・記憶なし）の点と発見の一覧: {crf}

## してほしいこと
1. 框を全部見る（Read で 1 枚ずつ）。参照と基準を読む。批評役の一覧は框を全部見た後に読む（先入観を避ける）。
2. 🔴 **一番の欠点を 1 つ名指しする**（ディレクターが最初に指摘する物）。次点 3 つまで。各 = 何が見えるか（框の名前つき・事実）/ なぜ水準に届かないか / 基準の記号 / 直す手（下の 6 の区分）。
3. **不具合に見える物**（めり込み・突き抜け・宙に浮く・面の欠け・継ぎ目の段差・ちらつきの跡・不自然な色の面・部品の向きの取り違え）を框の名前と画面の位置つきで全部。
4. **批評役の発見の検算**: 一覧のうち、框に見えない・言い過ぎ・逆だと思う物を名指し（無ければ「無し」）。
5. **基準 8 個の自分の点**（今の橋 = 組み込み後・0〜10・批評役の平均と 2 点以上違う基準は理由を 1 行）。
6. **直す手の案 上位 8 件**: 区分を付ける = 「見えだけで直る（置き方・向き・倍率・材の色・灯・部品の足し引き）」/「部品の出し直しが要る（どの部品のどの形）」。🔴 走れる面の形と当たりは変えられない（ディレクターの物）。色相（薄紫の夕暮れ）は変えない。

## 出し方
結果を {out} に Markdown（UTF-8）で書き出し、同じ内容を最後の返答にも貼る。開いたファイルの一覧も書く。
甘くしない。ただし画像に見えた事実だけを根拠にする（推測は「推測」と書く）。色相・配色・盤面の配置・HUD・機体の意匠は対象外。
"""


def main():
    src, score_json, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if os.path.isdir(out):
        shutil.rmtree(out)
    for d in ("frames_now", "frames_before", "frames_close"):
        os.makedirs(os.path.join(out, d))
    shutil.copy2(CP.CRITERIA, os.path.join(out, "criteria.md"))
    Image.open(CP.REF).convert("RGB").save(os.path.join(out, "reference_level.png"))
    import glob

    def put(fr, sfx, dst):
        hits = glob.glob(os.path.join(src, "frame_*_%s_%s.png" % (fr, sfx)))
        if len(hits) != 1:
            raise SystemExit("枚が無い / 重複: %s %s" % (fr, sfx))
        Image.open(hits[0]).convert("RGB").save(dst, quality=93)

    for f in CP.FRAMES:
        put(f[1], CP.SFX[("後", f[3])], os.path.join(out, "frames_now", f[0] + ".jpg"))
        put(f[1], CP.SFX[("前", f[3])], os.path.join(out, "frames_before", f[0] + ".jpg"))
    for nm, fr, st, _cap in EXTRA:
        put(fr, CP.SFX[("後", st)], os.path.join(out, "frames_close", nm + ".jpg"))
    sc = json.load(io.open(score_json, encoding="utf-8"))
    lines = ["# 批評役 4 体の点と発見（組 P = 今の橋・組 R = 前の橋・組 Q = 鏡映の反対側の橋）", ""]
    for r in sc["rows"]:
        lines.append("## %s（%d 番目に見た組）= 組 %s ｜ 点 %s ｜ 計 %d / 80" % (r["critic"], r["pos"], r["kind"],
                     " ".join("%s%d" % (k, r["scores"][k]) for k in "PMJOUWVK"), sum(r["scores"].values())))
        lines.append("総評: %s" % r.get("overall", ""))
        for f in r["findings"]:
            lines.append("- [%s・影響 %d・%s] %s ｜ 水準: %s" % (f["criterion"], f["impact"], ",".join(f["frames"]), f["seen"], f["ref"]))
        lines.append("")
    io.open(os.path.join(out, "critics_findings.md"), "w", encoding="utf-8").write("\n".join(lines))
    caps_p = "\n".join("  - %s = %s（%s）" % (f[0], f[4], CP.STATE_JA[f[3]]) for f in CP.FRAMES)
    caps_x = "\n".join("  - %s = %s（%s）" % (nm, cap, CP.STATE_JA[st]) for nm, fr, st, cap in EXTRA)
    io.open(os.path.join(out, "brief_ADV.txt"), "w", encoding="utf-8").write(BRIEF.format(
        crit=os.path.join(out, "criteria.md"), ref=os.path.join(out, "reference_level.png"),
        np=len(CP.FRAMES), dp=os.path.join(out, "frames_now"), caps_p=caps_p, nr=len(CP.FRAMES), dr=os.path.join(out, "frames_before"),
        nx=len(EXTRA), dx=os.path.join(out, "frames_close"), caps_x=caps_x, crf=os.path.join(out, "critics_findings.md"),
        out=os.path.join(out, "result_ADV.md")))
    print("敵対役の資料 →", out)


if __name__ == "__main__":
    main()
