# make_target_compare.py — 動画カット vs 現行 lookdev スクショの並置生成（docs/21 §7 検収材料）
# 使い方: py -3 tools/make_target_compare.py
#   PAIRS の (動画フレーム, 現行スクショ, ラベル) を左右並置し
#   assets/preview/F1/target_compare/ へ出力（Ric 検収 =「動画に近づいたか」の体感用）。
# 前提: pip ユーザー環境に Pillow（imageio-ffmpeg 導入時に同時インストール済み）。

import os
import sys

from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "assets", "preview", "F1", "target_compare")
SRC = os.path.join(REPO, "assets", "preview", "F1", "lookdev_v8")   # 採用ショットの保管場所
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else None                # 動画フレーム dir（tgt_1s）

# (動画フレーム名, 現行スクショ名, 出力名, 見出し)
PAIRS = [
    ("sec_01.png", "cur_field.png", "cmp_01_field.png", "t=0 追跡と世界 vs 現行フィールド"),
    ("sec_13.png", "cur_trail.png", "cmp_02_trail.png", "軌跡と機体 vs 現行（アンダーグロー+軌跡）"),
    ("sec_11.png", "cur_shatter.png", "cmp_03_shatter.png", "執行=結晶片の雲 vs 現行バースト"),
    ("sec_15.png", "cur_guardian.png", "cmp_04_guardian.png", "Guardian 見上げ vs 現行"),
    ("sec_02.png", "cur_nameplate.png", "cmp_05_nameplate.png", "敵ネームプレート vs 現行"),
]
# v9（第2動画 = tgt2 ディレクトリを第2引数で渡す）: カメラ臨場感・Guardian 歩行/叩きつけの突合
PAIRS_V2 = [
    ("h_006.png", "cur_v9_chase.png", "cmp_06_v9_camera.png", "低カメラ+振りかぶり vs 現行 v9"),
    ("h_010.png", "cur_v9_slam.png", "cmp_07_v9_slam.png", "叩きつけ地面噴出 vs 現行 v9 予測着弾"),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    made = 0
    for vf, cf, of, title in PAIRS:
        vp = os.path.join(SCRATCH, vf) if SCRATCH else None
        cp = os.path.join(SRC, cf)
        if not (vp and os.path.exists(vp) and os.path.exists(cp)):
            print(f"skip {of}（素材不足: {vf if not (vp and os.path.exists(vp)) else cf}）")
            continue
        a = Image.open(vp).convert("RGB")
        b = Image.open(cp).convert("RGB")
        h = 480
        a = a.resize((int(a.width * h / a.height), h))
        b = b.resize((int(b.width * h / b.height), h))
        sheet = Image.new("RGB", (a.width + b.width + 12, h + 40), (8, 8, 12))
        sheet.paste(a, (0, 40))
        sheet.paste(b, (a.width + 12, 40))
        d = ImageDraw.Draw(sheet)
        d.text((8, 8), f"[TARGET 動画] {title}", fill=(255, 220, 120))
        d.text((a.width + 20, 8), "[現行 v8 lookdev]", fill=(120, 220, 255))
        sheet.save(os.path.join(OUT, of))
        made += 1
        print("->", os.path.join(OUT, of))
    print(f"生成 {made}/{len(PAIRS)}")


if __name__ == "__main__":
    main()
