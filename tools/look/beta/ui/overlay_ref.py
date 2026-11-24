# -*- coding: utf-8 -*-
"""overlay_ref.py — お手本（hud_goal_ref.png）と今の画を 50% ずつ重ねた画（Ric 2026-11-24 の確かめの形・docs/94 の物差し）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/overlay_ref.py <今の画.png> <出力.jpg> --caption "お手本と今（…）を 50% ずつ重ねた画" [--ref <お手本>]

🔴 決まり（Ric 2026-11-24）:
  - UI に手を入れたら毎回この作り方で 1 枚撮る（同じ場面・同じ大きさ・上に「何と何を重ねたか」の 1 行）。ずれは px で書く。
  - 最終の目的 = 今の flow_3_match（b296）のすっきりした並び。お手本の賑やかさは目的にしない = この画は板の位置・大きさ・縁の線を測る物差し。
  - お手本にあって今は無い物（右上の任務の札・左下の文字の記録・右下の資源の数・レベルや役の名前の字）は、字を減らす決まり（docs/78 §5u）で出していない物
    = 足りない物に数えない・足さない（下の表にも入れない）。
作り方 = P2_9 / P2_11 と同じ: お手本を今の画の大きさへ縮め（縦横の比はほぼ同じ 1672×941 → 1600×900）、50% ずつ足す。上の左に暗い帯 + 1 行。
ずれの表（--table）= 板ごとに「お手本の箱（tools/look/beta/ui/layout_audit.md の測り）」と「今の箱（見え 6 = 記録の芯の箱・2026-11-25 まで見え 5 の C++ の数）」を今の画の px で並べる。
  🔴 今の箱は C++ の定数から = 画から測った物ではない（重ねた画で目で確かめる）。お手本の箱は layout_audit の目盛りの読み（0.005 の目）。
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
REF = os.path.join(ROOT, "concept", "ref", "CORE_CONQUEST", "hud_goal_ref.png")

# 板の箱（画面の比: x0, y0, x1, y1）。お手本 = layout_audit.md の「お手本」の列 / 今 = 見え 5（XGearCCHUDLook.cpp の DrawRefTop・DrawGlassAllies・DrawGlassSelf・スキルの並び・地図）
BOXES = [
    # 🔴 2026-11-25: 今 = 見え 6（Ric のガラスの板）= 記録 [CC-HUD-RECT]（tools/look/beta/ui/bleed/rects_flow_3_match_look6.txt）の芯の箱。前の数（見え 5）は右の注
    ("得点の帯（味方の板・時計・相手の板）", (0.330, 0.000, 0.670, 0.045), (0.330, 0.000, 0.670, 0.0451)),   # 見え 5 = 下 0.050
    ("コアの制圧の見出し", (0.405, 0.060, 0.585, 0.100), (0.405, 0.066, 0.595, 0.106)),
    ("コアの制圧の棒", (0.345, 0.100, 0.655, 0.133), (0.345, 0.108, 0.655, 0.141)),
    ("味方の一覧（お手本の上 3 行 = 味方は 3 機）", (0.005, 0.067, 0.122, 0.247), (0.003, 0.067, 0.123, 0.235)),    # 見え 5 = 0.062〜0.240（1 枚の板）/ 見え 6 = 1 行 1 枚 × 3
    ("自機の板の札（役）", (0.012, 0.800, 0.170, 0.850), (0.027, 0.821, 0.104, 0.846)),                              # 見え 5 = 0.014〜0.054 × 0.806〜0.848 / 見え 6 = U86 の札の中
    ("自機の板（見え 6 = 札と板が 1 枚）", (0.005, 0.845, 0.280, 0.975), (0.005, 0.8153, 0.280, 0.976)),            # 見え 5 = 板 0.848〜0.976
    ("自機の顔の窓", (0.015, 0.860, 0.070, 0.965), (0.0177, 0.8724, 0.0718, 0.9535)),                               # 見え 5 = 0.013〜0.072 × 0.858〜0.966 / 見え 6 = U86 の窓
    ("スキルの並び（お手本 4 枠 Q・E・R・F / 今 Q・E・F・右クリック）", (0.300, 0.855, 0.534, 0.935), (0.3085, 0.855, 0.5275, 0.935)),
    ("右の円（お手本 = 再使用 / 今 = 奥の手の溜まり）", (0.5461, 0.8525, 0.5939, 0.9375), (0.5475, 0.855, 0.5925, 0.935)),
    ("地図（八角）", (0.828, 0.678, 0.997, 0.985), (0.828, 0.685, 0.997, 0.985)),
]


def font(px):
    for name in ("meiryo.ttc", "YuGothM.ttc", "msgothic.ttc"):
        p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cur")
    ap.add_argument("out")
    ap.add_argument("--caption", required=True)
    ap.add_argument("--ref", default=REF)
    ap.add_argument("--table", action="store_true", help="ずれの表を印字する（今の画の px）")
    a = ap.parse_args()
    cur = Image.open(a.cur).convert("RGB")
    W, H = cur.size
    ref = Image.open(a.ref).convert("RGB").resize((W, H), Image.LANCZOS)
    out = Image.blend(ref, cur, 0.5)
    dr = ImageDraw.Draw(out, "RGBA")
    f = font(max(14, H // 40))
    tw = dr.textlength(a.caption, font=f)
    dr.rectangle((0, 0, int(tw) + 24, int(H * 0.040)), fill=(0, 0, 0, 170))
    dr.text((10, int(H * 0.004)), a.caption, font=f, fill=(255, 255, 255, 255))
    out.save(a.out, quality=90)
    print("[OVERLAY] %s ← お手本 %s（%d×%d に縮めた）+ 今 %s（%d×%d）を 50%% ずつ" % (a.out, os.path.basename(a.ref), W, H, os.path.basename(a.cur), W, H))
    if a.table:
        print("| 板 | お手本の箱（px・左,上,右,下）| 今の箱（px）| ずれ（今 − お手本・左 / 上 / 右 / 下 px）|")
        print("|---|---|---|---|")
        for name, r, c in BOXES:
            rp = [round(r[0] * W), round(r[1] * H), round(r[2] * W), round(r[3] * H)]
            cp = [round(c[0] * W), round(c[1] * H), round(c[2] * W), round(c[3] * H)]
            d = [cp[i] - rp[i] for i in range(4)]
            print("| %s | %d, %d, %d, %d | %d, %d, %d, %d | %+d / %+d / %+d / %+d |" % (name, *rp, *cp, *d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
