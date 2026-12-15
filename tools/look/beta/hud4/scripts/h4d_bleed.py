# -*- coding: utf-8 -*-
"""HUD4d 5: 部品 v2 / v3 の「形の外のはみ出し」を部品ごとに数える（段 F4 と同じ数え方 = 形の外で背景と違う画素）。
  撮る口 16 の枚（時間を止めた同じ瞬間）: pt_all（全部）・pt_h_<名>（その部品だけ隠す）・pt_all2（揺れの床）+ ログ [CC-HUD4-RECT]（画面の箱・割り・鏡）
  その部品の画素 = |pt_all − pt_h_<名>| > 3（揺れ = |pt_all − pt_all2| > 3 の画素は数えない）
  形 = その部品の線の絵（T_CC_H4_<名>[_red]）の不透明度 > 0.35 の内側を埋めた形 → ログの箱と割りで画面へ写す → + 2 画素
  はみ出し = その部品の画素のうち、形の外（+ 2 画素）で形の縁から 10 画素の内にあり、3 画素以上の塊の画素の数 / 証人 = 形の内の画素の数（描かれていない 0 を通さない）
  py -3 -X utf8 h4d_bleed.py <撮影の置き場> <その版の _game> <出力の json>
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

PARTS = ["score_emblem", "capture_bar", "coremark", "node_line_short", "node_line_long", "ally_list4", "ally_row", "feed_row", "player_panel", "bar_track", "bar_fill",
         "skill_slot", "keycap", "ult_ring", "minimap_frame", "currency_plate", "item_slot", "boost_gauge", "purchase_strip", "relic_tag", "gather_strip", "gather_segment",
         "corner", "accent_segment", "respawn_ring"]
RX = re.compile(r"\[CC-HUD4-RECT\] 形 (\d+) 絵 (\S+) 絵2 (\S+) 位置 ([-\d.]+) ([-\d.]+) 大きさ ([-\d.]+) ([-\d.]+) 割り ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) 鏡 (\d) 切り ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)")
DIFF = 3


def rects(d):
    out = []
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        if "[CC-HUD4-RECT] このフレームの終わり" in ln and out:
            break
        m = RX.search(ln)
        if m:
            g = m.groups()
            out.append({"style": int(g[0]), "tex": g[1], "tex2": g[2], "x": float(g[3]), "y": float(g[4]), "w": float(g[5]), "h": float(g[6]),
                        "m": [float(v) for v in g[7:11]], "mirror": g[11] == "1", "uv": [float(v) for v in g[12:16]]})
    return out


def belongs(name, part):
    pre = "H4_" + part
    return name.startswith(pre) and (len(name) == len(pre) or name[len(pre)] == "_")


def line_name(n):
    n = re.sub(r"_x2$", "", n)
    for suf in ("_mask", "_glint"):
        if n.endswith(suf):
            n = n[:-len(suf)]
    return n


_cache = {}
VJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "assets", "ui", "core_conquest", "hud4", "vertices", "XGEAR_HUD4_parts_v3_vertices.json")
_vmask = None


def v3_mask(base, Wt, Ht, half=None):
    """v3 の頂点の表の板の形（ディレクターの決めた形 = 外の線を線の太さの半分だけ外へ広げた形）を 1 倍の絵の大きさで塗る。half = 得点の紋の半分（L / R / ML / MR）"""
    global _vmask
    from PIL import ImageDraw
    if _vmask is None:
        _vmask = {e["name"]: e for e in json.load(open(VJ, encoding="utf-8"))}
    e = _vmask.get(base)
    if not e or not e.get("mask"):
        return None
    w0, h0 = e["size"]
    im = Image.new("L", (w0, h0), 0)
    dr = ImageDraw.Draw(im)
    for ring in e["mask"]:
        dr.polygon([tuple(p) for p in ring], fill=255)
    m = np.asarray(im) > 127
    if half:
        hw = w0 // 2
        b = m[:, ::-1] if half in ("ML", "MR") else m
        m = b[:, :hw] if half in ("L", "ML") else b[:, hw:]
    return m if m.shape == (Ht, Wt) else None


def base_of(n):
    b = n[3:]
    if b.endswith("_red"):
        b = b[:-4]
    half = None
    m = re.match(r"score_emblem_(ML|MR|L|R)$", b)
    if m:
        b, half = "score_emblem", m.group(1)
    if b == "feed_row":
        b = "ally_row"
    if b in ("respawn_ring_ring", "respawn_ring_sock"):
        b = "respawn_ring"
    return b, half


def shape_tex(game, n):
    """形 = その版の線の絵（不透明度 > 0.1・+1 画素）∪ v3 の板の形（頂点の表）。線が途中で切れる部品でも板の内を形に入れる"""
    if (game, n) in _cache:
        return _cache[(game, n)]
    p = os.path.join(game, "T_CC_%s.png" % n)
    if not os.path.exists(p):
        _cache[(game, n)] = None
        return None
    a = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32)[..., 3] / 255.0
    s = ndimage.binary_dilation(a > 0.1, iterations=1)
    b, half = base_of(n)
    vm = v3_mask(b, a.shape[1], a.shape[0], half)
    if vm is not None:
        s = s | vm
    _cache[(game, n)] = s
    return s


def to_screen(r, st, W, H):
    """形の絵（1 倍の画素）を画面の箱へ写す（3 つ割り = 割りは絵の幅に対する比・端は高さの倍率・鏡）"""
    Ht, Wt = st.shape
    u0, v0, u1, v1 = r["uv"]
    if v1 - v0 < 0.01:
        u0, v0, u1, v1 = 0.0, 0.0, 1.0, 1.0
    x0, y0, w, h = r["x"], r["y"], r["w"], r["h"]
    X0, Y0 = int(np.floor(x0)), int(np.floor(y0))
    X1, Y1 = min(W, int(np.ceil(x0 + w))), min(H, int(np.ceil(y0 + h)))
    X0c, Y0c = max(0, X0), max(0, Y0)
    if X1 <= X0c or Y1 <= Y0c:
        return None
    xs = np.arange(X0c, X1) + 0.5
    ys = np.arange(Y0c, Y1) + 0.5
    tw = Wt * (u1 - u0)
    th = Ht * (v1 - v0)
    s = h / max(1e-3, th)
    L, R = r["m"][0] * Wt, r["m"][2] * Wt
    dx = xs - x0
    if L + R > 0.5 and w > (L + R) * s:
        mid = (w - (L + R) * s) / max(1e-3, tw - L - R)
        u = np.where(dx < L * s, dx / s, np.where(dx > w - R * s, tw - (w - dx) / s, L + (dx - L * s) / mid))
    else:
        u = dx * tw / max(1e-3, w)
    if r["mirror"]:
        u = tw - u
    v = (ys - y0) * th / max(1e-3, h)
    ui = np.clip((u + u0 * Wt).astype(int), 0, Wt - 1)
    vi = np.clip((v + v0 * Ht).astype(int), 0, Ht - 1)
    m = st[np.ix_(vi, ui)]
    out = np.zeros((H, W), bool)
    out[Y0c:Y1, X0c:X1] = m
    return out


def main():
    d, game, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    tag = "s_1_start"
    L = lambda n: np.asarray(Image.open(os.path.join(d, "%s_%s.png" % (n, tag))).convert("RGB")).astype(np.int16)  # noqa: E731
    al, al2 = L("pt_all"), L("pt_all2")
    H, W = al.shape[:2]
    noise = np.abs(al - al2).max(axis=2) > DIFF
    rs = rects(d)
    res = {"dir": d, "game": game, "noise_px": int(noise.sum()), "rects": len(rs), "parts": {}}
    for p in PARTS:
        f = os.path.join(d, "pt_h_%s_%s.png" % (p, tag))
        if not os.path.exists(f):
            continue
        dm = (np.abs(al - L("pt_h_%s" % p)).max(axis=2) > DIFF) & ~noise
        mine = [r for r in rs if belongs(r["tex"], p) or belongs(r["tex2"], p)]
        if not mine:
            res["parts"][p] = {"drawn": 0, "diff": int(dm.sum())}
            continue
        shape = np.zeros((H, W), bool)
        box = np.zeros((H, W), bool)
        for r in mine:
            n = r["tex"] if belongs(r["tex"], p) else r["tex2"]
            st = shape_tex(game, line_name(n))
            if st is None:
                continue
            sm = to_screen(r, st, W, H)
            if sm is not None:
                shape |= sm
            bx0, by0 = max(0, int(r["x"]) - 24), max(0, int(r["y"]) - 24)
            bx1, by1 = min(W, int(r["x"] + r["w"]) + 24), min(H, int(r["y"] + r["h"]) + 24)
            box[by0:by1, bx0:bx1] = True
        s2 = ndimage.binary_dilation(shape, iterations=2)
        near = ndimage.binary_dilation(s2, iterations=10)   # 🔴 はみ出し = 形の縁から 10 画素の内（板から離れた世界のちらつきは数えない）
        out = dm & ~s2 & box & near
        lab, nl = ndimage.label(out, structure=np.ones((3, 3)))
        if nl:
            sz = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, nl + 1))
            out &= ~np.isin(lab, np.where(sz < 3)[0] + 1)   # 2 画素以下の孤立点（揺れ）は数えない
        ins = dm & s2
        dd = np.abs(al - L("pt_h_%s" % p)).max(axis=2)
        res["parts"][p] = {"drawn": len(mine), "witness": int(ins.sum()), "bleed": int(out.sum()), "bleed_max": int(dd[out].max()) if out.any() else 0,
                           "box": [int(v) for v in (np.where(box.any(axis=0))[0].min(), np.where(box.any(axis=1))[0].min(), np.where(box.any(axis=0))[0].max(), np.where(box.any(axis=1))[0].max())]}
        np.save(os.path.join(os.path.dirname(outp), "bleed_%s_%s.npy" % (os.path.basename(d.rstrip("/")), p)), np.packbits(out))
    json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s: 揺れの床 %d px・箱の行 %d" % (os.path.basename(d.rstrip("/")), res["noise_px"], len(rs)))
    for p, v in res["parts"].items():
        if v.get("drawn"):
            print("  %-16s 板 %2d・証人 %6d・はみ出し %5d（最大の差 %d）" % (p, v["drawn"], v["witness"], v["bleed"], v["bleed_max"]))


if __name__ == "__main__":
    main()
