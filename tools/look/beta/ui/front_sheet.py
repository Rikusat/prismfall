# -*- coding: utf-8 -*-
"""front_sheet.py — CC の入口の画面（タイトル・試合の用意・設定・戻ったタイトル）を 1 枚に並べる（Ric 2026-11-24 指示 9・確かめの形 = 6 番）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/ui/front_sheet.py <導線のゲートの dir> <出力.jpg> --caption "…"

  各枚 = 800×450（元 1600×900 の半分）+ 左上に画面の名前の札。上に 1 行の見出し（何の画か・どのビルドか）。
  🔴 入口の画面はお手本（hud_goal_ref.png）の無い新しい画面 = 重ね画の物差しは無い。比べる物は「字の大きさ（ログの [CC-LOOK]）」と
     「ガラスの板が背景をぼかしているか（xgear_flow_check.py の相関の行）」= どちらも導線のゲートの行で出す。この画は Ric が目で見る物。
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def font(px):
    for name in ("meiryo.ttc", "YuGothM.ttc", "msgothic.ttc"):
        p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


TILES = [("flow_0_title.png", "タイトル（起動の直後）"), ("flow_0b_setup.png", "試合の用意（味方 弱い・相手 強い を実キーで選んだ後）"),
         ("flow_0c_settings.png", "設定（照準の感度 + を押す前）"), ("flow_6_title_back.png", "タイトル（リザルトから戻った）")]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("out")
    ap.add_argument("--caption", required=True)
    a = ap.parse_args()
    TW, TH, HD = 800, 450, 40
    sheet = Image.new("RGB", (TW * 2, TH * 2 + HD), (8, 10, 20))
    dr = ImageDraw.Draw(sheet)
    dr.text((12, 8), a.caption, font=font(20), fill=(255, 255, 255))
    f = font(17)
    for i, (n, label) in enumerate(TILES):
        p = os.path.join(a.dir, n)
        x, y = (i % 2) * TW, HD + (i // 2) * TH
        if not os.path.exists(p):
            dr.text((x + 20, y + 20), "🔴 無い: " + n, font=f, fill=(255, 80, 80))
            continue
        im = Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x, y))
        w = dr.textlength(label, font=f)
        dr.rectangle((x, y, x + w + 16, y + 26), fill=(0, 0, 0))
        dr.text((x + 8, y + 3), label, font=f, fill=(255, 230, 120))
    sheet.save(a.out, quality=90)
    print("[FRONT-SHEET] %s ← %s（%d 枚）" % (a.out, a.dir, len(TILES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
