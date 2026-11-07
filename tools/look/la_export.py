# -*- coding: utf-8 -*-
"""L-A §3（Ric の新しい作法・本版から常設）: 書き出しの 4 枚 + 参照動画との並べ（LOCAL）。

  ① 完成の見え          = 後の框（look）
  ② ジオメトリ表示       = 紺の背景に稜線だけ・部品ごとに線の色・凡例（UE が描いた「類ごとの単色」と「法線」の枚から取る = 隠れ線は描画が消す）
  ③ 差分               = 前と後の類ごとの画素の集合を比べる: 足した（後にだけ在る）= 緑・消した（前にだけ在る）= 赤・動かした（両方に在り形が違う）= 黄。
                          件数を数で・0 件なら「変化なし」を大きく
  ④ 前後の横並び         = 前の look | 後の look
  + 参照動画の框と製品の框を同じ構図で並べた枚（--ref・名前に _LOCAL = 未追跡で置く = 動画の画素をリポジトリに入れない）
  類の判別 = 色相（類の番号 Gi → 色相 (Gi × 11 mod 32) / 32 × 360° = data/look/la_export.json の geom_order = C++ と同じ並び）。
    🔴 単色の枚はトーンマッパ・霧・大気・ブルームを切って撮る（la_export.json の geom_states）= 露出の倍率は残る → 色相（倍率に依らない）で見分ける
  使い方: py -3 -X utf8 tools/look/la_export.py --before <dir> --after <dir> --frame v3
            --before-sfx look=A,id=B5,n=B6 --after-sfx look=B1,id=B5,n=B6 --out assets/preview/CC/LA [--ref <参照の框> --ref-frame m2]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CFG = json.load(open(os.path.join(REPO, "data", "look", "la_export.json"), encoding="utf-8"))
NAVY = (11, 20, 48)


def font(sz):
    for p in (r"C:\Windows\Fonts\meiryo.ttc", r"C:\Windows\Fonts\YuGothM.ttc", r"C:\Windows\Fonts\msgothic.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def frame(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    if not c:
        raise SystemExit("🔴 枚が無い: %s / %s_%s" % (d, name, sfx))
    return c[0]


def lin(rgb):
    c = rgb.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hue_sat(l):
    mx, mn = l.max(-1), l.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    r, g, b = l[..., 0], l[..., 1], l[..., 2]
    nz = d > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / d[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / d[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / d[bm]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def class_map(path):
    """単色の枚 → 画素ごとの類の番号（0 = 空・背景）"""
    l = lin(np.asarray(Image.open(path).convert("RGB")))
    h, s, v = hue_sat(l)
    order = CFG["geom_order"]
    hues = np.array([((i + 1) * 11 % 32) / 32.0 * 360.0 for i in range(len(order))])
    dh = np.abs(((h[..., None] - hues[None, None, :]) + 180.0) % 360.0 - 180.0)
    k = dh.argmin(-1)
    ok = (s > 0.45) & (v > 0.02) & (dh.min(-1) < 4.5)
    cm = np.where(ok, k + 1, 0).astype(np.int32)
    return cm


def edges_from(cm, npath):
    """稜線 = 類の境目 + 法線の折れ目（同じ類の中）。戻り = 画素ごとの類の番号（稜線でない = 0）"""
    nl = lin(np.asarray(Image.open(npath).convert("RGB")))
    nn = nl / np.maximum(np.linalg.norm(nl, axis=-1, keepdims=True), 1e-6)
    e = np.zeros(cm.shape, np.int32)
    for dy, dx in ((0, 1), (1, 0)):
        a = cm[: cm.shape[0] - dy, : cm.shape[1] - dx]
        b = cm[dy:, dx:]
        na = nn[: cm.shape[0] - dy, : cm.shape[1] - dx]
        nb = nn[dy:, dx:]
        crease = (a == b) & (a > 0) & ((na * nb).sum(-1) < 0.985)
        bound = (a != b) & ((a > 0) | (b > 0))
        hit = crease | bound
        cls = np.maximum(a, b)
        e[: cm.shape[0] - dy, : cm.shape[1] - dx] = np.where(hit, cls, e[: cm.shape[0] - dy, : cm.shape[1] - dx])
    return e


def part_of():
    m = {}
    for pn, p in CFG["parts"].items():
        for c in p["classes"]:
            m[c] = (pn, tuple(p["color"]))
    return m


def draw_geom(e, title, sub):
    order = CFG["geom_order"]
    po = part_of()
    H, W = e.shape
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = NAVY
    for i, c in enumerate(order):
        if c not in po:
            continue
        img[e == i + 1] = po[c][1]
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f, fs = font(26), font(19)
    d.rectangle((14, 12, 470, 66 + 30 * len(CFG["parts"])), fill=(6, 12, 30))
    d.text((26, 18), title, fill=(255, 255, 255), font=f)
    d.text((26, 50), sub, fill=(190, 200, 230), font=fs)
    for k, (pn, p) in enumerate(CFG["parts"].items()):
        y = 82 + 30 * k
        d.rectangle((28, y + 4, 58, y + 20), fill=tuple(p["color"]))
        d.text((70, y), pn, fill=(235, 235, 245), font=fs)
    return im


def label(im, txt, sz=30):
    d = ImageDraw.Draw(im)
    f = font(sz)
    d.rectangle((0, 0, im.width, sz + 22), fill=(6, 12, 30))
    d.text((18, 8), txt, fill=(255, 255, 255), font=f)
    return im


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--frame", default=CFG["cc"]["frame"])
    ap.add_argument("--before-sfx", required=True)
    ap.add_argument("--after-sfx", required=True)
    ap.add_argument("--label-before", default="前")
    ap.add_argument("--label-after", default="後")
    ap.add_argument("--out", required=True, help="出力の頭（例 assets/preview/CC/LA）→ _1_look.jpg / _2_geom.jpg / _3_diff.jpg / _4_before_after.jpg")
    ap.add_argument("--ref", default="", help="参照動画の框（LOCAL の並べ）")
    ap.add_argument("--ref-frame", default=CFG["cc"].get("ref_pair", "m2"))
    ap.add_argument("--ref-sfx", default="")
    ap.add_argument("--geom-diff", default="", help="tools/look/la_geomdiff.py の json（形の差の真実源 = 設計の頂点）。🔴 無いと画素の集合で比べる = 隠れていた物が見えたのも数える")
    ap.add_argument("--drive", default=",".join(CFG["cc"]["drive"]), help="走行の框（主要 4 点）の前後 → _5_drive_before_after.jpg（空 = 作らない）")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    bs = dict(kv.split("=") for kv in a.before_sfx.split(","))
    as_ = dict(kv.split("=") for kv in a.after_sfx.split(","))
    fr = a.frame
    out = {"frame": fr}
    look_a = Image.open(frame(a.after, fr, as_["look"])).convert("RGB")
    look_b = Image.open(frame(a.before, fr, bs["look"])).convert("RGB")
    # ① 完成の見え
    p1 = a.out + "_1_look.jpg"
    label(look_a.copy(), "① 完成の見え（%s・框 %s）" % (a.label_after, fr)).save(p1, quality=90)
    # ② ジオメトリ表示（後）
    cm_a = class_map(frame(a.after, fr, as_["id"]))
    cm_b = class_map(frame(a.before, fr, bs["id"]))
    e_a = edges_from(cm_a, frame(a.after, fr, as_["n"]))
    e_b = edges_from(cm_b, frame(a.before, fr, bs["n"]))
    p2 = a.out + "_2_geom.jpg"
    draw_geom(e_a, "② ジオメトリ表示（稜線のみ）・%s" % a.label_after, CFG["cc"]["frame_label"][:58]).save(p2, quality=92)
    # ③ 差分（類ごとの画素の集合）
    order = CFG["geom_order"]
    added, removed, moved = [], [], []
    src = "画素の集合"
    if a.geom_diff:
        gd = json.load(open(a.geom_diff, encoding="utf-8"))
        added, removed = list(gd["added"]), list(gd["removed"])
        for c in gd["changed"]:
            if c in order:
                ia, ib = cm_a == order.index(c) + 1, cm_b == order.index(c) + 1
                moved.append((c, float((ia & ib).sum()) / max(1, int((ia | ib).sum()))))
        src = "設計の頂点（la_geomdiff）"
    else:
        for i, c in enumerate(order):
            ia, ib = cm_a == i + 1, cm_b == i + 1
            na_, nb_ = int(ia.sum()), int(ib.sum())
            if na_ < 30 and nb_ < 30:
                continue
            if nb_ < 30 <= na_:
                added.append(c)
            elif na_ < 30 <= nb_:
                removed.append(c)
            else:
                iou = float((ia & ib).sum()) / max(1, int((ia | ib).sum()))
                if iou < 0.97:
                    moved.append((c, iou))
    H, W = cm_a.shape
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = NAVY
    img[e_a > 0] = (70, 80, 110)
    for c in added:
        img[e_a == order.index(c) + 1] = (60, 230, 90)
    for c in removed:
        img[e_b == order.index(c) + 1] = (255, 70, 70)
    for c, _ in moved:
        # 🔴 類の中で前後の画素が入れ替わった所の近くだけを塗る（同じ類の動いていない物・縁の誤判定の点を塗らない）
        k = order.index(c) + 1
        xr = (cm_a == k) ^ (cm_b == k)
        # 孤立した点（縁の混色が別の類の色相に偶然近い = 枚ごとに違う雑音）を先に落とす（3 の最小 → 9 の最大）
        xr = np.asarray(Image.fromarray((xr * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(11))) > 127
        img[(e_b == k) & xr] = (150, 120, 40)   # 前の稜線（暗い黄）
        img[(e_a == k) & xr] = (255, 220, 40)   # 後の稜線（黄）
    im3 = Image.fromarray(img)
    d = ImageDraw.Draw(im3)
    f, fb = font(28), font(96)
    n_all = len(added) + len(removed) + len(moved)
    d.rectangle((14, 12, 980, 160), fill=(6, 12, 30))
    d.text((26, 18), "③ 差分（%s → %s・框 %s）" % (a.label_before, a.label_after, fr), fill=(255, 255, 255), font=f)
    d.text((26, 62), "足した %d（緑）・消した %d（赤）・動かした %d 類（黄 = 後 / 暗い黄 = 前）・数え方 = %s" % (len(added), len(removed), len(moved), src), fill=(235, 235, 245), font=font(24))
    detail = " ".join(["+" + c for c in added] + ["−" + c for c in removed] + ["~" + c for c, u in moved])
    d.text((26, 106), detail[:90], fill=(200, 210, 235), font=font(22))
    if n_all == 0:
        d.text((W // 2 - 280, H // 2 - 60), "変化なし", fill=(255, 255, 255), font=fb)
    p3 = a.out + "_3_diff.jpg"
    im3.save(p3, quality=92)
    out["diff"] = {"added": added, "removed": removed, "moved": [[c, u] for c, u in moved]}
    # ④ 前後の横並び
    sc = 0.5
    wb, hb = int(look_b.width * sc), int(look_b.height * sc)
    im4 = Image.new("RGB", (2 * wb + 12, hb + 54), NAVY)
    im4.paste(look_b.resize((wb, hb), Image.LANCZOS), (0, 54))
    im4.paste(look_a.resize((wb, hb), Image.LANCZOS), (wb + 12, 54))
    d = ImageDraw.Draw(im4)
    d.text((14, 10), "④ 前 = %s" % a.label_before, fill=(255, 255, 255), font=font(26))
    d.text((wb + 26, 10), "後 = %s" % a.label_after, fill=(255, 255, 255), font=font(26))
    p4 = a.out + "_4_before_after.jpg"
    im4.save(p4, quality=90)
    out["files"] = [p1, p2, p3, p4]
    # 走行の框（主要 4 点）の前後
    dn = [x for x in a.drive.split(",") if x]
    if dn:
        tw, th_ = 640, 360
        im6 = Image.new("RGB", (2 * tw + 12, len(dn) * (th_ + 8) + 46), NAVY)
        d = ImageDraw.Draw(im6)
        d.text((14, 8), "走行の框（主要 %d 点）前 = %s / 後 = %s" % (len(dn), a.label_before, a.label_after), fill=(255, 255, 255), font=font(24))
        for k, nm in enumerate(dn):
            y = 46 + k * (th_ + 8)
            im6.paste(Image.open(frame(a.before, nm, bs["look"])).convert("RGB").resize((tw, th_), Image.LANCZOS), (0, y))
            im6.paste(Image.open(frame(a.after, nm, as_["look"])).convert("RGB").resize((tw, th_), Image.LANCZOS), (tw + 12, y))
            d.text((8, y + 6), nm, fill=(255, 255, 255), font=font(22))
        p6 = a.out + "_5_drive_before_after.jpg"
        im6.save(p6, quality=88)
        out["files"].append(p6)
    # 参照動画の框と製品の框（LOCAL）
    if a.ref:
        prod = Image.open(frame(a.after, a.ref_frame, a.ref_sfx or as_["look"])).convert("RGB")
        ref = Image.open(a.ref).convert("RGB")
        hh = 540
        r1 = ref.resize((int(ref.width * hh / ref.height), hh), Image.LANCZOS)
        r2 = prod.resize((int(prod.width * hh / prod.height), hh), Image.LANCZOS)
        im5 = Image.new("RGB", (r1.width + r2.width + 12, hh + 50), NAVY)
        im5.paste(r1, (0, 50))
        im5.paste(r2, (r1.width + 12, 50))
        d = ImageDraw.Draw(im5)
        d.text((14, 8), "参照動画（LOCAL・未追跡）", fill=(255, 255, 255), font=font(24))
        d.text((r1.width + 26, 8), "製品 %s（框 %s）" % (a.label_after, a.ref_frame), fill=(255, 255, 255), font=font(24))
        p5 = a.out + "_ref_vs_product_LOCAL.jpg"
        im5.save(p5, quality=88)
        out["local"] = p5
    print("[LA-EXPORT] 書き出し: " + " / ".join(out["files"]) + ((" ／ LOCAL: " + out["local"]) if "local" in out else ""))
    print("[LA-EXPORT] 差分: 足した %s ・ 消した %s ・ 動かした %s" % (added or "0", removed or "0", ["%s(%.0f%%)" % (c, 100 * u) for c, u in moved] or "0"))
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
