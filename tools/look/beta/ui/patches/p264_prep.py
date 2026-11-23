# -*- coding: utf-8 -*-
# p264: 下ごしらえに U52 の穴の塗り（T_CC_U52_Fill）を足す・穴の塗りは枠の外へ出ない（広げ幅を枠の帯の内に抑える）
P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ui\xgear_ui_prep.py"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:80])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(P, [
('''def hole_fill(a, thr=0.35, grow=6):
    """囲まれた穴の塗り（白・アルファ = 穴）。枠の帯の下へ少し広げる（grow 画素 = 縁に隙間を作らない）"""
    solid = a[..., 3] > thr
    h, w = solid.shape
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = np.where(solid, 255, 0)
    mi = Image.fromarray(m, "L").copy()
    ImageDraw.floodfill(mi, (0, 0), 128)
    hole = (np.asarray(mi)[1:-1, 1:-1] == 0).astype(np.uint8) * 255
    hm = Image.fromarray(hole, "L").filter(ImageFilter.MaxFilter(grow * 2 + 1)).filter(ImageFilter.GaussianBlur(1.0))
    out = np.ones((h, w, 4), np.float32)
    out[..., 3] = np.asarray(hm).astype(np.float32) / 255.0
    return out''',
'''FILL_IDS = ("U52", "U61")   # 穴の塗り（T_CC_<ID>_Fill）を作る枠 = 暗い板を穴の形で描く（四角い板は角が枠の外へはみ出す = §5u の (d)）


def hole_fill(a, thr=0.35, grow=6, info=None):
    """囲まれた穴の塗り（白・アルファ = 穴）。枠の帯の下へ少し広げる（grow 画素 = 縁に隙間を作らない）。
    🔴 β P2（§5u-d）: 広げた塗りが枠の外（枠を囲む透明）へ 1 画素も出ない所まで広げ幅を下げる + 外の画素のアルファは 0 に切る"""
    solid = a[..., 3] > thr
    h, w = solid.shape
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = np.where(solid, 255, 0)
    mi = Image.fromarray(m, "L").copy()
    ImageDraw.floodfill(mi, (0, 0), 128)
    fm = np.asarray(mi)[1:-1, 1:-1]
    hole = (fm == 0).astype(np.uint8) * 255
    outside = fm == 128
    g = grow
    while g > 0:
        grown = np.asarray(Image.fromarray(hole, "L").filter(ImageFilter.MaxFilter(g * 2 + 1))) > 0
        if not grown[outside].any():
            break
        g -= 1
    hm = Image.fromarray(hole, "L").filter(ImageFilter.MaxFilter(g * 2 + 1)) if g > 0 else Image.fromarray(hole, "L")
    al = np.asarray(hm.filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255.0
    al[outside] = 0.0
    out = np.ones((h, w, 4), np.float32)
    out[..., 3] = al
    if info is not None:
        info["grow"] = g
        info["share"] = round(float((al > 0.5).mean()), 4)
    return out


def out_names(uid):
    """この部品が作るテクスチャの名前（前と同じで書かない判定 = 名前の組がそろっていること）"""
    if SPEC[uid][0] == "split":
        return ["T_CC_%s_L" % uid, "T_CC_%s_R" % uid]
    return ["T_CC_%s" % uid] + (["T_CC_%s_Fill" % uid] if uid in FILL_IDS else [])'''),
('''    if kind == "nine":
        r = flatten_strips(r, m)
        meta["margin"] = list(m)
        outs.append(("T_CC_%s" % uid, r))''', '''    if kind == "nine":
        r = flatten_strips(r, m)
        meta["margin"] = list(m)
        if uid in FILL_IDS:
            # 穴の塗り = 伸ばした後の枠の穴（9 スライスの余白は枠と同じ = 同じ箱で描けば穴に重なる）
            fi = {}
            outs.append(("T_CC_%s_Fill" % uid, hole_fill(r, grow=3, info=fi)))
            meta["fill"] = fi
        outs.append(("T_CC_%s" % uid, r))'''),
('''            if uid == "U61":
                # 穴の塗り（T_CC_U61_Fill）= 地図の暗い板を八角の穴の形で描く（四角い板は角が枠の外へはみ出した = 批評 1 の役 C）
                outs.append(("T_CC_%s_Fill" % uid, hole_fill(r)))''', '''            if uid in FILL_IDS:
                # 穴の塗り（T_CC_U61_Fill）= 地図の暗い板を八角の穴の形で描く（四角い板は角が枠の外へはみ出した = 批評 1 の役 C）
                fi = {}
                outs.append(("T_CC_%s_Fill" % uid, hole_fill(r, info=fi)))
                meta["fill"] = fi'''),
('''        if o and o.get("src_sha") == hs and old.get("ver") == VER and all(os.path.exists(os.path.join(OUT, f["name"] + ".png")) and sha(os.path.join(OUT, f["name"] + ".png"))[:16] == f["sha"] for f in o["files"]):''',
 '''        if o and o.get("src_sha") == hs and old.get("ver") == VER and sorted(f["name"] for f in o["files"]) == sorted(out_names(uid)) \\
                and all(os.path.exists(os.path.join(OUT, f["name"] + ".png")) and sha(os.path.join(OUT, f["name"] + ".png"))[:16] == f["sha"] for f in o["files"]):'''),
])
print("ok")
