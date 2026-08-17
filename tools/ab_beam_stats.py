"""ab_beam_stats.py — 前照灯の「光条（light shaft）」を画素統計で測る（v11.2 タスク1）

docs/13 §11 の A/B 原則: 見た目の主張ではなく**同一構図の画素統計**で示す。
潜水艦のサーチライトの要件を、それぞれ測れる量に落とす:

  ① 光条が見える        → **空中帯**（地平線より上・画面中央）の輝度。地面ではなく空気の明るさ
  ② 境界が明確          → 中央帯 ÷ 左右帯（コーン内外のコントラスト比）と、境界の勾配
  ③ 到達端で減衰        → 画面の**上下方向**の輝度プロファイル（遠方 = 上側が暗くなる）
  ④ 被照射面のコントラスト → **地面帯**（画面下部）の輝度と、その左右比

使い方:
  py -3 tools/ab_beam_stats.py <A のフォルダ> <B のフォルダ> [--label-a 名前] [--label-b 名前]
同名ファイル（shot_00_t12.0.png など）同士を突き合わせる。
"""

import os
import sys

from PIL import Image


def boxes(w, h):
    """測定箱（比率で定義 = 解像度が変わっても同じ場所を測る）"""
    return {
        # 空中（地平線より上寄り）= 光条が出る帯。中央 / 左 / 右
        "空中中央": (int(w * 0.42), int(h * 0.30), int(w * 0.58), int(h * 0.52)),
        "空中左":   (int(w * 0.06), int(h * 0.30), int(w * 0.22), int(h * 0.52)),
        "空中右":   (int(w * 0.78), int(h * 0.30), int(w * 0.94), int(h * 0.52)),
        # 地面（被照射面）= 前方の路面。中央 / 左右
        "地面中央": (int(w * 0.40), int(h * 0.70), int(w * 0.60), int(h * 0.92)),
        "地面左":   (int(w * 0.04), int(h * 0.70), int(w * 0.20), int(h * 0.92)),
        "地面右":   (int(w * 0.80), int(h * 0.70), int(w * 0.96), int(h * 0.92)),
        # 遠方（到達端）= 画面上寄りの中央（遠くは闇に溶けるべき）
        "遠方中央": (int(w * 0.44), int(h * 0.16), int(w * 0.56), int(h * 0.28)),
        # 前照灯が実際に当たる距離帯（15〜40m 先の路面）= Ric の「光量が微妙」に直接対応
        "路面前方": (int(w * 0.38), int(h * 0.58), int(w * 0.62), int(h * 0.74)),
        "路面前方左": (int(w * 0.10), int(h * 0.58), int(w * 0.30), int(h * 0.74)),
    }


def lum(img, box):
    px = img.convert("L").crop(box)
    d = list(px.getdata())
    return sum(d) / max(1, len(d))


def measure(path):
    img = Image.open(path)
    w, h = img.size
    B = boxes(w, h)
    return {k: lum(img, v) for k, v in B.items()}, (w, h)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    la = sys.argv[sys.argv.index("--label-a") + 1] if "--label-a" in sys.argv else "A"
    lb = sys.argv[sys.argv.index("--label-b") + 1] if "--label-b" in sys.argv else "B"
    da, db = args[0], args[1]
    names = sorted(set(os.listdir(da)) & set(os.listdir(db)))
    names = [n for n in names if n.lower().endswith(".png")]
    if not names:
        print("🔴 共通のスクショが無い: %s / %s" % (da, db))
        return 1
    print("=" * 104)
    print("[BEAM] A=%s（%s）  B=%s（%s）  共通 %d 枚" % (la, da, lb, db, len(names)))
    agg = {}
    for n in names:
        ma, size = measure(os.path.join(da, n))
        mb, _ = measure(os.path.join(db, n))
        print("-" * 104)
        print("  %s  %dx%d" % (n, size[0], size[1]))
        print("    %-10s %8s %8s %9s" % ("測定箱", la, lb, "B/A"))
        for k in ma:
            r = mb[k] / ma[k] if ma[k] > 0.01 else float("inf")
            print("    %-10s %8.2f %8.2f %8.2fx" % (k, ma[k], mb[k], r))
            agg.setdefault(k, []).append((ma[k], mb[k]))
        for lab, m in ((la, ma), (lb, mb)):
            side = (m["空中左"] + m["空中右"]) / 2 or 0.01
            gside = (m["地面左"] + m["地面右"]) / 2 or 0.01
            print("    %-4s 光条コントラスト（空中 中央/左右）= %.2fx / "
                  "被照射コントラスト（地面 中央/左右）= %.2fx / 遠方 %.2f"
                  % (lab, m["空中中央"] / side, m["地面中央"] / gside, m["遠方中央"]))
    print("=" * 104)
    print("[BEAM] 平均（全 %d 枚）" % len(names))
    for k, v in agg.items():
        a = sum(x[0] for x in v) / len(v)
        b = sum(x[1] for x in v) / len(v)
        print("  %-10s %s %7.2f → %s %7.2f  （%.2fx）" % (k, la, a, lb, b, (b / a) if a > 0.01 else 0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
