# xgear_subject_crop.py — 🔴 v188 §2: 計測の切り抜きを**被写体へ固定する**
#
# なぜ要るのか（docs/56 §5.72）:
#   固定矩形で画面を切ると、明るい幕では**背景を拾う**。
#   v187 の王の刻で disastar の hue が 86.3 と出たが、上下に割ると
#   上半分 16.1（橙の背景）/ 下半分 264.7（機体・期待 259）だった。
#   v169 の結晶・v183 の場の光に続き **3 度目**なので、場所の当てっこをやめる。
#
# どう直すか:
#   被写体がどこに写っているかを知っているのは**レンダラだけ**なので、レンダラに聞く。
#   UE が撮影の**その瞬間**に被写体のバウンズを投影し、[SUBJECT-RECT] として
#   **スクショのファイル名に紐付けて**出す（時刻で突き合わせない = 1 手遅れが起きない）。
#   本ツールはその矩形で切るだけ。**被写体の知識を Python 側に持たない**（§5.28）。
#
# 使い方:
#   py -3 tools/xgear_subject_crop.py --log <XGear5.log> --shots <dir> --out <dir> [--label luna]
#   py -3 tools/xgear_subject_crop.py --selftest      # 🔴 陰性対照（下記）
#
# 🔴 陰性対照（計器は対照を通してから読む / docs/56 §5.47）:
#   「被写体を動かすと hue が追随する」ことを、合成画像で確かめる。
#   背景を橙・被写体を紫にした画像を作り、被写体を 3 箇所へ動かして
#     ① 固定矩形で測る  → 背景に引かれて hue が動いてしまう（= 旧来の壊れ方）
#     ② 被写体矩形で測る → どこへ動かしても紫のまま（= 追随している）
#   両方出して初めて「追随した」と言える。

import argparse
import colorsys
import math
import os
import re
import sys

from PIL import Image

# 既定の cp932 コンソールでは ✅ 等が落ちる（兄弟ツールと同じ作法で UTF-8 に寄せる）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# [SUBJECT-RECT] file=shot_07_t144.0.png label=luna x=.. y=.. w=.. h=.. nx=.. ... clipped=0 corners=8
RECT_RE = re.compile(
    r"\[SUBJECT-RECT\]\s+file=(?P<file>\S+)\s+label=(?P<label>\S+)\s+"
    r"x=(?P<x>-?[\d.]+)\s+y=(?P<y>-?[\d.]+)\s+w=(?P<w>-?[\d.]+)\s+h=(?P<h>-?[\d.]+)\s+"
    r"nx=(?P<nx>-?[\d.]+)\s+ny=(?P<ny>-?[\d.]+)\s+nw=(?P<nw>-?[\d.]+)\s+nh=(?P<nh>-?[\d.]+)\s+"
    r"vp=(?P<vx>\d+)x(?P<vy>\d+)\s+clipped=(?P<clip>\d+)\s+corners=(?P<corners>\d+)"
    r"\s+reliable=(?P<rel>\d+)"
)


def read_rects(log_path):
    """ログから (file,label) -> 矩形 を拾う。同じ鍵が複数あれば**最後**を採る。"""
    out = {}
    with open(log_path, "rb") as fh:
        raw = fh.read()
    for line in raw.decode("utf-8", "replace").splitlines():
        m = RECT_RE.search(line)
        if not m:
            continue
        d = m.groupdict()
        out[(d["file"], d["label"])] = {
            "x": float(d["x"]), "y": float(d["y"]),
            "w": float(d["w"]), "h": float(d["h"]),
            "nx": float(d["nx"]), "ny": float(d["ny"]),
            "nw": float(d["nw"]), "nh": float(d["nh"]),
            "vp": (int(d["vx"]), int(d["vy"])),
            "clipped": int(d["clip"]), "corners": int(d["corners"]),
            "reliable": int(d["rel"]),
        }
    return out


def hue_of(img):
    """彩度×明度で重み付けした円平均（v183 で確立した式。平均は混ぜ物を隠すので重み付け）。"""
    im = img.convert("RGB")
    if im.width * im.height > 120000:   # 標本は十分なので間引く（速度のため）
        im = im.resize((im.width // 2, im.height // 2))
    sx = sy = wsum = 0.0
    for r, g, b in im.getdata():
        h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
        w = s * l
        if w <= 0.02:
            continue
        a = h * 2.0 * math.pi
        sx += w * math.cos(a)
        sy += w * math.sin(a)
        wsum += w
    if wsum <= 0.0:
        return None, 0.0
    ang = math.degrees(math.atan2(sy, sx)) % 360.0
    return ang, math.hypot(sx, sy) / wsum


def crop_rect(img, r, pad=0.12):
    """矩形を被写体へ合わせて切る。pad = 被写体サイズに対する比（固定 px を置かない）。"""
    w, h = img.size
    sx, sy = w / r["vp"][0], h / r["vp"][1]        # スクショが縮小されていても追随する
    x0, y0 = r["x"] * sx, r["y"] * sy
    x1, y1 = (r["x"] + r["w"]) * sx, (r["y"] + r["h"]) * sy
    px, py = (x1 - x0) * pad, (y1 - y0) * pad
    box = (max(0, int(x0 - px)), max(0, int(y0 - py)),
           min(w, int(x1 + px)), min(h, int(y1 + py)))
    if box[2] - box[0] < 2 or box[3] - box[1] < 2:
        return None, box
    return img.crop(box), box


def run(log_path, shots_dir, out_dir, want_label):
    rects = read_rects(log_path)
    if not rects:
        print("🔴 [SUBJECT-RECT] が 1 行も無い。撮影の瞬間に矩形が出ていない = 切り抜けない")
        return 1
    os.makedirs(out_dir, exist_ok=True)
    labels = sorted({k[1] for k in rects})
    print(f"[CROP] 矩形 {len(rects)} 件 / ラベル {labels}")
    n_ok = n_skip = 0
    for (fname, label), r in sorted(rects.items()):
        if want_label and label != want_label:
            continue
        src = os.path.join(shots_dir, fname)
        if not os.path.exists(src):
            print(f"  skip {fname}（スクショが無い）")
            n_skip += 1
            continue
        # 🔴 隅がカメラの裏にある矩形で切らない（UE 側が reliable=0 と宣言している）。
        #   無視して残りの隅で囲むと、画面比 4000% 級の矩形が出る（実測）。
        if not r["reliable"]:
            print(f"  skip {fname}:{label} 🔴 reliable=0（隅がカメラの裏 = 囲めない）")
            n_skip += 1
            continue
        img = Image.open(src)
        sub, box = crop_rect(img, r)
        if sub is None:
            print(f"  skip {fname}:{label} 矩形が小さすぎる {box}")
            n_skip += 1
            continue
        hue, conc = hue_of(sub)
        op = os.path.join(out_dir, f"{os.path.splitext(fname)[0]}_{label}.png")
        sub.save(op)
        n_ok += 1
        # 🔴 clipped>0 は「被写体の一部が画面外」= 切り抜きが欠ける合図。黙って通さない。
        print(f"  {fname:28s} {label:10s} 矩形 {r['w']:4.0f}x{r['h']:4.0f}px "
              f"（画面比 {r['nw'] * 100:4.1f}%x{r['nh'] * 100:4.1f}%）"
              f" hue {('%6.1f' % hue) if hue is not None else '  なし'}"
              f" まとまり {conc:.2f}"
              f"{'  🔴 画面外にはみ出し' if r['clipped'] else ''} -> {os.path.basename(op)}")
    print(f"[CROP] 切り出し {n_ok} 件 / 見送り {n_skip} 件 -> {out_dir}")
    return 0 if n_ok else 1


def selftest():
    """🔴 陰性対照: 被写体を動かして、固定矩形と被写体矩形の差を出す。"""
    W, H = 400, 300
    SUB = 60
    # 背景 = 橙（明るい幕の代理）/ 被写体 = 紫（disastar の代理）
    bg, fg = (235, 140, 40), (150, 70, 210)
    want, _ = hue_of(Image.new("RGB", (8, 8), fg))
    fixed_box = (W // 2 - SUB // 2, H // 2 - SUB // 2, W // 2 + SUB // 2, H // 2 + SUB // 2)
    print(f"[SELFTEST] 被写体の真の hue = {want:.1f}（紫）/ 背景 = 橙")
    print(f"           固定矩形 = 画面中央 {fixed_box}")
    rows = []
    for name, (cx, cy) in [("中央", (W // 2, H // 2)),
                           ("左上", (90, 80)),
                           ("右下", (310, 220))]:
        img = Image.new("RGB", (W, H), bg)
        img.paste(Image.new("RGB", (SUB, SUB), fg), (cx - SUB // 2, cy - SUB // 2))
        h_fixed, _ = hue_of(img.crop(fixed_box))
        r = {"x": cx - SUB // 2, "y": cy - SUB // 2, "w": SUB, "h": SUB,
             "nx": 0, "ny": 0, "nw": 0, "nh": 0, "vp": (W, H), "clipped": 0, "corners": 8}
        sub, _ = crop_rect(img, r, pad=0.0)
        h_subj, _ = hue_of(sub)
        rows.append((name, h_fixed, h_subj))
    print(f"  {'被写体の位置':10s} {'固定矩形':>10s} {'差':>7s}   {'被写体矩形':>10s} {'差':>7s}")
    ok = True
    for name, hf, hs in rows:
        df = abs((hf - want + 180) % 360 - 180)
        ds = abs((hs - want + 180) % 360 - 180)
        if ds > 5.0:
            ok = False
        print(f"  {name:10s} {hf:10.1f} {df:7.1f}   {hs:10.1f} {ds:7.1f}")
    spread_f = max(r[1] for r in rows) - min(r[1] for r in rows)
    spread_s = max(r[2] for r in rows) - min(r[2] for r in rows)
    print(f"  位置による振れ幅: 固定矩形 **{spread_f:.1f}°** / 被写体矩形 **{spread_s:.1f}°**")
    print("  →", "✅ 被写体矩形は追随した（固定矩形は被写体を見失って背景を測っている）"
          if ok and spread_s < 1.0 < spread_f else "🔴 対照が成立していない")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=r"C:\UE\XGear5\Saved\Logs\XGear5.log")
    ap.add_argument("--shots", default=r"C:\UE\XGear5\Saved\Screenshots\XGearAuto")
    ap.add_argument("--out", default=os.path.join(REPO, "assets", "preview", "F1", "subject_crop"))
    ap.add_argument("--label", default="", help="luna / gear_self（空 = 全部）")
    ap.add_argument("--selftest", action="store_true", help="🔴 陰性対照だけ走らせる")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    return run(a.log, a.shots, a.out, a.label)


if __name__ == "__main__":
    sys.exit(main())
