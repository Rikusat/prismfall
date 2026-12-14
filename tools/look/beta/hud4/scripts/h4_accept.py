# -*- coding: utf-8 -*-
"""HUD4 の部品の受け入れ（Ric 2026-12-14・docs/94 §2.15〜2.18・各 zip の README / layout.json）。UE なし・数秒。

  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_accept.py <展開した置き場> [--md 表.md] [--sheet 一覧の画の置き場]

確かめる物（1 枚ずつ）:
  ① 透過 = RGBA か・不透明度の幅（全部 0 / 全部 255 は 🔴）
  ② 端の欠け = 画の外周 1 画素に不透明度 > 0.10 が在るか（光のにじみが切れている = 🔴。暗い板の plate は画面いっぱいの板なので除く）
  ③ 層のそろい = 同じ名前の parts / masks / glints / parts_red の大きさが同じか（parts_v2）
  ④ 寸法 = layout.json の w・h（1 倍）× 2 = 画の大きさか（store・respawn・meeting の 2 倍で焼いた字）・manifest の size と画の大きさ
  ⑤ 字の混入 = 字の無いはずの層（parts / masks / glints / logo / chip / glyph / shell / frame / plate）で、小さな塊（3〜40 画素の高さ）が横に 6 個以上並ぶ行が在るか（目安・最後は一覧の画を目で見る）
"""
import argparse
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

NO_TEXT_DIRS = ("parts", "masks", "glints", "parts_red", "logo", "logo_team", "chip", "glyph", "shell", "frame", "plate")


def alpha_of(path):
    im = Image.open(path)
    mode = im.mode
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
    return mode, a


def edge_hit(al, thr=0.10):
    h, w = al.shape
    e = np.concatenate([al[0, :], al[h - 1, :], al[:, 0], al[:, w - 1]])
    return int((e > thr).sum()), float(e.max())


def text_rows(al, thr=0.5):
    """字らしい並び: 行ごとに、不透明の連なり（横の区間）の数を数え、高さ 3〜40 の帯で 6 区間以上が続く行が 3 行以上在れば疑う"""
    m = al > thr
    h, w = m.shape
    hits = 0
    for y in range(h):
        row = m[y]
        if row.sum() < 6:
            continue
        d = np.diff(row.astype(np.int8))
        runs = int((d == 1).sum()) + (1 if row[0] else 0)
        if runs >= 6:
            hits += 1
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--md", default="")
    ap.add_argument("--sheet", default="")
    a = ap.parse_args()
    rows, bad, sheets = [], [], {}
    sizes = {}
    for dp, _dn, fns in os.walk(a.root):
        for fn in sorted(fns):
            if not fn.lower().endswith(".png"):
                continue
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, a.root).replace(os.sep, "/")
            pack = rel.split("/")[0]
            sub = os.path.basename(dp)
            mode, ar = alpha_of(p)
            al = ar[..., 3]
            h, w = al.shape
            cov = float((al > 0.05).mean())
            amin, amax = float(al.min()), float(al.max())
            n_edge, e_max = edge_hit(al)
            is_ref = "/ref/" in rel or sub == "ref" or "sheet" in fn
            notes = []
            ok = True
            if mode != "RGBA":
                notes.append("RGBA でない（%s）" % mode)
                ok = False
            if amax <= 0.0:
                notes.append("全部 透明")
                ok = False
            if amin >= 1.0 and not is_ref:
                notes.append("全部 不透明（透過が無い）")
                ok = False
            if n_edge > 0 and sub != "plate" and not is_ref:
                notes.append("外周に不透明度 %d 画素（最大 %.2f）= 端の欠けの恐れ" % (n_edge, e_max))
                ok = False
            tr = 0
            if sub in NO_TEXT_DIRS and not is_ref:
                tr = text_rows(al)
                if tr >= 3 and sub not in ("parts", "parts_red", "frame", "glints", "masks", "shell"):
                    notes.append("字らしい並びの行 %d（目で見る）" % tr)
            sizes[rel] = (w, h)
            rows.append({"rel": rel, "pack": pack, "sub": sub, "w": w, "h": h, "cov": cov, "amin": amin, "amax": amax, "edge": n_edge, "tr": tr, "ok": ok, "notes": notes, "ref": is_ref})
            if not ok:
                bad.append(rel)
            if not is_ref:
                sheets.setdefault(pack + "/" + sub, []).append(p)
    # ③ 層のそろい（parts_v2）
    layer_notes = []
    pv = [r for r in rows if r["pack"].startswith("XGEAR_HUD4_parts_v2") and not r["ref"]]
    by = {}
    for r in pv:
        fn = os.path.basename(r["rel"])[len("XGEAR_HUD4_"):-4]
        base = fn
        for suf in ("_mask", "_glint", "_red"):
            if base.endswith(suf):
                base = base[: -len(suf)]
        by.setdefault(base, []).append(r)
    for base, rs in sorted(by.items()):
        ss = {(r["w"], r["h"]) for r in rs}
        if len(ss) > 1:
            layer_notes.append("🔴 %s: 層の大きさがそろわない %s" % (base, " / ".join("%s %dx%d" % (r["sub"], r["w"], r["h"]) for r in rs)))
    # ④ manifest・layout.json
    dim_notes = []
    for dp, _dn, fns in os.walk(a.root):
        for fn in fns:
            if fn == "parts_manifest.json":
                man = json.load(io.open(os.path.join(dp, fn), encoding="utf-8"))
                for it in man:
                    for f in it["files"]:
                        rel = os.path.relpath(os.path.join(dp, f), a.root).replace(os.sep, "/")
                        if rel in sizes and tuple(sizes[rel]) != tuple(it["size"]):
                            dim_notes.append("⚪ manifest の size %s と画 %s が違う: %s（README の v2 の直しで変わった枠 = 画を正とする）" % (tuple(it["size"]), sizes[rel], rel))
            if fn == "layout.json":
                lay = json.load(io.open(os.path.join(dp, fn), encoding="utf-8"))
                items = {}
                items.update(lay.get("parts", {}))
                items.update(lay.get("text", {}))
                for nm, v in items.items():
                    cands = [r for r in rows if os.path.basename(r["rel"]) == nm + ".png" and r["rel"].startswith(os.path.relpath(dp, a.root).replace(os.sep, "/").split("/")[0])]
                    if not cands:
                        dim_notes.append("🔴 layout.json の %s の画が無い" % nm)
                        continue
                    r = cands[0]
                    ew, eh = v["w"] * 2.0, v["h"] * 2.0
                    if abs(r["w"] - ew) > 2.5 or abs(r["h"] - eh) > 2.5:
                        dim_notes.append("🔴 %s: 画 %dx%d・layout の 2 倍 %.0fx%.0f" % (nm, r["w"], r["h"], ew, eh))
                    else:
                        dim_notes.append("✅ %s: 画 %dx%d = layout の 2 倍（差 %.1f / %.1f）" % (nm, r["w"], r["h"], r["w"] - ew, r["h"] - eh))
    out = []
    out.append("| 画 | 大きさ | 不透明の割合 | 不透明度の幅 | 外周 | 判定 |")
    out.append("|---|---|---|---|---|---|")
    for r in rows:
        if r["ref"]:
            continue
        out.append("| %s | %d × %d | %.1f%% | %.2f〜%.2f | %d | %s |" % (r["rel"], r["w"], r["h"], r["cov"] * 100.0, r["amin"], r["amax"], r["edge"], "✅" if r["ok"] and not r["notes"] else ("🔴 " if not r["ok"] else "⚪ ") + "・".join(r["notes"])))
    n_all = len([r for r in rows if not r["ref"]])
    head = ["# HUD4 の部品の受け入れ（h4_accept.py）", "",
            "- 画 %d 枚（見本 ref と元の並べた画を除く）・🔴 %d 枚・見本 %d 枚" % (n_all, len(bad), len([r for r in rows if r["ref"]])),
            "- 層のそろい: " + ("✅ 全部そろう" if not layer_notes else ""), ]
    head += ["  - " + s for s in layer_notes]
    head += ["- 寸法（manifest・layout.json）:"] + ["  - " + s for s in dim_notes] + [""]
    txt = "\n".join(head + out)
    print("\n".join(head))
    print("🔴 の画: " + (" ".join(bad) if bad else "なし"))
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write(txt + "\n")
    if a.sheet:
        os.makedirs(a.sheet, exist_ok=True)
        for key, ps in sorted(sheets.items()):
            tiles = []
            for p in ps:
                im = Image.open(p).convert("RGBA")
                im.thumbnail((300, 200))
                for bgc in ((8, 10, 18, 255), (210, 150, 200, 255)):
                    bg = Image.new("RGBA", (310, 228), bgc)
                    bg.alpha_composite(im, ((310 - im.width) // 2, 4))
                    ImageDraw.Draw(bg).text((4, 210), os.path.basename(p)[:44], fill=(255, 255, 0, 255) if bgc[0] < 100 else (0, 0, 0, 255))
                    tiles.append(bg)
            cols = 6
            sh = Image.new("RGBA", (cols * 310, ((len(tiles) + cols - 1) // cols) * 228), (0, 0, 0, 255))
            for i, t in enumerate(tiles):
                sh.alpha_composite(t, ((i % cols) * 310, (i // cols) * 228))
            outp = os.path.join(a.sheet, key.replace("/", "__") + ".jpg")
            sh.convert("RGB").save(outp, quality=85)
        print("一覧の画: %s（%d 枚）" % (a.sheet, len(sheets)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
