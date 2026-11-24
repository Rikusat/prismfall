# -*- coding: utf-8 -*-
"""xgear_ui_prep.py — UI の部品（docs/94）を UE に入れる形へ整える（β P2・2026-11-23）。UE なし・数秒。

  py -3 -X utf8 tools/ui/xgear_ui_prep.py              整える（元の絵の内容ハッシュが前と同じなら書かない = 理由を印字）
  py -3 -X utf8 tools/ui/xgear_ui_prep.py --force      全部を書き直す
  py -3 -X utf8 tools/ui/xgear_ui_prep.py --selftest   陰性対照（伸ばす帯の一様化・穴の測り・端のにじみ）
  py -3 -X utf8 tools/ui/xgear_ui_prep.py --sheet <png> 出来た物を並べた見本（目で見る用）

入力 = assets/ui/core_conquest/<群>/U<番号>_*.png（Ric が置いた原本 = 書き換えない・消さない）
  🔴 置き場（Ric 2026-11-24）: スキル U21〜U35 = icon_skill/ の直下 / 右クリック U46〜U50 = icon_skill/new_ability/ / 特性 U36〜U40 = trait/ / スキルの枠 U51 = frame/
出力 = assets/ui/core_conquest/_game/T_CC_<ID>[_L|_R].png + parts.json（UE の content 25 が読む）
  🔴 原本は 1254 四方・1536×1024 など大きい（1 枚 0.6〜2 MB）。UE には使う大きさの 2 倍前後へ縮めて入れる（テクスチャの数と大きさ = parts.json と報告）。
  🔴 表から外れた部品（Ric の撤廃）の写しは _game/ から消す（名指しで印字）= UE の content 25 も parts.json に無い T_CC_ の取り込みを消す

整え方（部品の種類ごと）:
  art   … スキルの絵・特性・右クリックの絵（= 役の印も兼ねる）。外接の箱で切る（不透明の外接の箱 + 余白 2%）→ 256 px。🔴 色は替えない（チームの色を持たない = docs/94 §1）
  icon  … 状態・地図の印。外接の箱で切る → 長い辺 128 / 64 px。色は UE の材が明るさから付け替える（掛け算だと赤で黒く濁る）
  frame … スキルの枠 U51（256 px）・地図の枠 U61（512 px）= 伸ばさない。穴（囲まれた透明の面）の箱と 4 隅の落としを測って parts.json へ
  nine  … 9 スライスで伸ばす枠（🔴 2026-11-24 に前の枠は撤廃 = 今は表に無い。U81〜U89 のガラスの板が届いたらここで受ける）。
          🔴 伸ばす帯は一様にする（列ごと・行ごとの中央値）= 焼き込みの光の点が伸びて筋にならない
  split … 真ん中の口を伸ばさない枠 = 左右の半分に分けて、それぞれ 9 スライス（今は表に無い）
  wide  … 伸ばさない横長の絵・幅 1024（今は表に無い）
縮め方 = 乗算済みアルファで縮める（透明の画素の黒が光の縁へにじまない）→ 透明の画素の色は近くの不透明の色で埋める（UE の双線形の補間で黒い縁が出ない）。
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASE = os.path.join(ROOT, "assets", "ui", "core_conquest")
OUT = os.path.join(BASE, "_game")
VER = "v5"   # 🔴 v5（Ric 2026-11-24）: 古い枠と紋章を撤廃（表から外した）・置き場 trait/ と icon_skill/new_ability/ を足した・光の点（自機の板の枠の付属）を外した
GROUPS = ["icon_skill", "icon_skill/new_ability", "trait", "icon_status", "frame", "map", "misc"]

# ID → (種類, 長い辺 px, 9 スライスの余白（外接の箱の比 L, T, R, B）)
SPEC = {}
# 🔴 大きさの決め方（v3）: 正方形の物（絵・状態・印・スキルの枠・地図の枠）= 2 の累乗の正方形へ真ん中に置く = UE でミップを作れる
#    （画面では 30〜90 px に縮めて描く = ミップが無いと細い線がざらつく）
for i in list(range(21, 41)) + list(range(46, 51)):   # スキル 15・特性 5・右クリック 5（= 役の印）
    SPEC["U%d" % i] = ("art", 256, None)
for i in range(41, 46):
    SPEC["U%d" % i] = ("icon", 128, None)
SPEC.update({
    "U62": ("icon", 128, None), "U63": ("icon", 128, None), "U64": ("icon", 64, None), "U65": ("icon", 128, None),
    "U51": ("frame", 256, None),   # スキルの枠 = 案 C（frame/U51_frame_skill_new.png）
    "U61": ("frame", 512, None),
})


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def find_src():
    src = {}
    for g in GROUPS:
        d = os.path.join(BASE, g)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith(".png") and fn[:1] == "U" and fn[3:4] == "_":
                src.setdefault(fn[:3], os.path.join(d, fn))
    return src


def to_f(im):
    return np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0


def crop_bbox(a, thr=0.03, pad=0.02):
    ys, xs = np.where(a[..., 3] > thr)
    if len(xs) == 0:
        raise ValueError("絵が無い（全部透明）")
    h, w = a.shape[:2]
    p = int(round(max(xs.max() - xs.min(), ys.max() - ys.min()) * pad))
    x0, x1 = max(0, xs.min() - p), min(w, xs.max() + 1 + p)
    y0, y1 = max(0, ys.min() - p), min(h, ys.max() + 1 + p)
    return a[y0:y1, x0:x1]


def premul_resize(a, size):
    """乗算済みアルファで縮める（size = (w, h)）"""
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    ch = []
    for c in range(4):
        im = Image.fromarray(np.clip(pm[..., c] * 65535.0, 0, 65535).astype(np.uint16))
        ch.append(np.asarray(im.resize(size, Image.LANCZOS)).astype(np.float32) / 65535.0)
    r = np.clip(np.stack(ch, -1), 0.0, 1.0)
    al = r[..., 3:4]
    r[..., :3] = np.where(al > 1e-4, np.clip(r[..., :3] / np.maximum(al, 1e-4), 0, 1), 0.0)
    return r


def bleed(a):
    """透明の画素の色 = 近くの不透明の色（重み付きのぼかしを何段か）= UE の補間で黒い縁が出ない。アルファは変えない"""
    out = a.copy()
    rgb, al = a[..., :3], a[..., 3]
    need = al < 0.02
    if not need.any():
        return out
    acc = np.zeros_like(rgb)
    wacc = np.zeros_like(al)
    for rad in (1, 3, 8, 24):
        pmi = Image.fromarray(np.clip(np.concatenate([rgb * al[..., None], al[..., None]], -1) * 255, 0, 255).astype(np.uint8), "RGBA")
        bl = np.asarray(pmi.filter(ImageFilter.GaussianBlur(rad))).astype(np.float32) / 255.0
        w = bl[..., 3]
        fill = (w > 1e-3) & (wacc < 1e-3)
        acc[fill] = bl[..., :3][fill] / w[fill][:, None]
        wacc[fill] = 1.0
    out[..., :3] = np.where(need[..., None] & (wacc[..., None] > 0), acc, rgb)
    return out


def flatten_strips(a, m):
    """9 スライスの伸ばす帯を一様にする: 列 L..(1−R) は行ごとの中央値・行 T..(1−B) は列ごとの中央値（乗算済みで）"""
    L, T, R, B = m
    h, w = a.shape[:2]
    x0, x1 = int(round(w * L)), int(round(w * (1 - R)))
    y0, y1 = int(round(h * T)), int(round(h * (1 - B)))   # 余白の和が 1 の向き = 帯なし（伸ばさない向き）
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    if x1 - x0 >= 2:
        med = np.median(pm[:, x0:x1], axis=1, keepdims=True)
        pm[:, x0:x1] = med
    if y1 - y0 >= 2:
        med = np.median(pm[y0:y1, :], axis=0, keepdims=True)
        pm[y0:y1, :] = med
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-4, np.clip(pm[..., :3] / np.maximum(al, 1e-4), 0, 1), 0.0)
    return pm


def hole_box(a, thr=0.35):
    """囲まれた透明の面（穴）の外接の箱（0〜1）と 4 隅の落とし（穴の高さに対する比）"""
    solid = a[..., 3] > thr
    h, w = solid.shape
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = np.where(solid, 255, 0)
    mi = Image.fromarray(m, "L").copy()   # 🔴 Pillow 12 は fromarray の画を読むだけにする = copy しないと塗りつぶしが黙って何もしない（2026-11-23 に踏んだ）
    ImageDraw.floodfill(mi, (0, 0), 128)
    hole = np.asarray(mi)[1:-1, 1:-1] == 0
    ys, xs = np.where(hole)
    if len(xs) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    hh = float(y1 - y0)

    def cut(rows, from_left):
        # 隅の行（穴の上端 / 下端から 1 画素）で、穴が箱の端からどれだけ内に始まるか = 45° の落としの長さ
        r = rows
        xs_r = np.where(hole[r, x0:x1])[0]
        if len(xs_r) == 0:
            return 0.0
        return float(xs_r.min() if from_left else (x1 - x0 - 1 - xs_r.max())) / hh
    ch = (cut(y0 + 1, True), cut(y0 + 1, False), cut(y1 - 2, False), cut(y1 - 2, True))   # 左上・右上・右下・左下
    return {"box": [x0 / w, y0 / h, x1 / w, y1 / h], "chamfer": [round(c, 4) for c in ch], "share": round(float(hole.mean()), 4)}


FILL_IDS = ("U61",)   # 穴の塗り（T_CC_<ID>_Fill）を作る枠 = 暗い板を穴の形で描く（四角い板は角が枠の外へはみ出す = §5u の (d)）

# 🔴 Ric 2026-11-24（指示 9）: CC のタイトルの背景 = ハローベイスンの静止画 1 枚（ゲームの中で撮った物・CC が撮って置く）。
#   置き場 = assets/ui/core_conquest/title/CC_TITLE_BG.(jpg|png) → _game/T_CC_TitleBG.jpg（1920 × 1080・覆うように切る・JPEG 92 = 写真なので PNG にしない = git に軽い）
TITLE_DIR = os.path.join(BASE, "title")
TITLE_SIZE = (1920, 1080)


def title_bg(olds, force):
    """タイトルの背景（在れば）。返り = parts.json の 1 行 / 無ければ None（無い = 入口の画面は暗い地 = 印字する）"""
    src = None
    for ext in ("jpg", "jpeg", "png"):
        p = os.path.join(TITLE_DIR, "CC_TITLE_BG." + ext)
        if os.path.exists(p):
            src = p
            break
    if not src:
        return None, "無い（assets/ui/core_conquest/title/CC_TITLE_BG.jpg）= 入口の画面は暗い地"
    hs = sha(src)[:16]
    o = olds.get("TITLEBG")
    outp = os.path.join(OUT, "T_CC_TitleBG.jpg")
    if o and not force and o.get("src_sha") == hs and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
        return o, "前と同じ（書かなかった）"
    im = Image.open(src).convert("RGB")
    w, h = im.size
    tw, th = TITLE_SIZE
    if w < tw or h < th:   # 小さい元の絵は拡げない（拡げるのは描くときの GPU と同じ = 書き出しを重くしない）。16:9 に切る
        tw, th = (w, round(w * 9 / 16)) if w * 9 <= h * 16 else (round(h * 16 / 9), h)
    k = max(tw / w, th / h)
    im = im.resize((max(tw, round(w * k)), max(th, round(h * k))), Image.LANCZOS)
    x0, y0 = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((x0, y0, x0 + tw, y0 + th))
    im.save(outp, quality=92, optimize=True)
    meta = {"id": "TITLEBG", "kind": "bg", "pot": False, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
            "files": [{"name": "T_CC_TitleBG", "ext": "jpg", "w": tw, "h": th, "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]}
    return meta, "作った（%d × %d → %d × %d）" % (w, h, tw, th)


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
    return ["T_CC_%s" % uid] + (["T_CC_%s_Fill" % uid] if uid in FILL_IDS else [])


def save_png(a, path):
    Image.fromarray(np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA").save(path, optimize=True)


def build_one(uid, src):
    kind, px, m = SPEC[uid]
    a = crop_bbox(to_f(Image.open(src)))
    h, w = a.shape[:2]
    s = px / max(w, h)
    size = (max(1, round(w * s)), max(1, round(h * s)))
    if kind in ("nine", "split", "wide"):
        vert = kind == "nine" and m is not None and (m[0] + m[2]) >= 0.999   # 横の余白の和が 1 = 横は伸ばさない（縦にだけ伸ばす枠）= 高さで合わせる
        s = px / h if vert else px / w
        size = (max(1, round(w * s)), max(1, round(h * s)))
    r = premul_resize(a, size)
    pot = kind in ("art", "icon", "frame")
    if pot:
        # 2 の累乗の正方形の真ん中へ（透明で埋める）= UE がミップを作れる
        sq = np.zeros((px, px, 4), np.float32)
        oy, ox = (px - r.shape[0]) // 2, (px - r.shape[1]) // 2
        sq[oy:oy + r.shape[0], ox:ox + r.shape[1]] = r
        r = sq
    outs = []
    meta = {"id": uid, "kind": kind, "pot": pot, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": sha(src)[:16]}
    if kind == "nine":
        r = flatten_strips(r, m)
        meta["margin"] = list(m)
        if uid in FILL_IDS:
            # 穴の塗り = 伸ばした後の枠の穴（9 スライスの余白は枠と同じ = 同じ箱で描けば穴に重なる）
            fi = {}
            outs.append(("T_CC_%s_Fill" % uid, hole_fill(r, grow=3, info=fi)))
            meta["fill"] = fi
        outs.append(("T_CC_%s" % uid, r))
    elif kind == "split":
        hw = r.shape[1] // 2
        left, right = r[:, :hw].copy(), r[:, r.shape[1] - hw:].copy()
        L, T, Rr, B = m
        ml = (L * 2.0, T, (0.5 - Rr) * 2.0, B)          # 左の半分の UV: 端の飾り / 紋章の左の端から真ん中まで
        mr = ((0.5 - Rr) * 2.0, T, L * 2.0, B)          # 右の半分は鏡
        left, right = flatten_strips(left, ml), flatten_strips(right, mr)
        meta["margin_L"], meta["margin_R"] = [round(v, 4) for v in ml], [round(v, 4) for v in mr]
        outs += [("T_CC_%s_L" % uid, left), ("T_CC_%s_R" % uid, right)]
    else:
        if kind == "frame":
            hb = hole_box(r)
            if not hb:
                raise ValueError("枠の穴が見つからない")
            meta["hole"] = hb
            if uid in FILL_IDS:
                # 穴の塗り（T_CC_U61_Fill）= 地図の暗い板を八角の穴の形で描く（四角い板は角が枠の外へはみ出した = 批評 1 の役 C）
                fi = {}
                outs.append(("T_CC_%s_Fill" % uid, hole_fill(r, info=fi)))
                meta["fill"] = fi
        outs.append(("T_CC_%s" % uid, r))
    files = []
    for name, img in outs:
        img = bleed(img)
        p = os.path.join(OUT, name + ".png")
        save_png(img, p)
        files.append({"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(p) // 1024, "sha": sha(p)[:16]})
    meta["files"] = files
    return meta


def run(force=False):
    os.makedirs(OUT, exist_ok=True)
    man_p = os.path.join(OUT, "parts.json")
    src = find_src()
    old = {}
    if os.path.exists(man_p) and not force:
        try:
            old = json.load(open(man_p, encoding="utf-8"))
        except Exception:
            old = {}
    olds = {p["id"]: p for p in old.get("parts", [])}
    parts, n_new, n_keep, unknown = [], 0, 0, []
    for uid in sorted(src):
        if uid not in SPEC:
            if uid != "U00":
                unknown.append(uid)
            continue
        o = olds.get(uid)
        hs = sha(src[uid])[:16]
        if o and o.get("src_sha") == hs and old.get("ver") == VER and sorted(f["name"] for f in o["files"]) == sorted(out_names(uid)) \
                and all(os.path.exists(os.path.join(OUT, f["name"] + ".png")) and sha(os.path.join(OUT, f["name"] + ".png"))[:16] == f["sha"] for f in o["files"]):
            parts.append(o)
            n_keep += 1
            continue
        parts.append(build_one(uid, src[uid]))
        n_new += 1
    bg, bg_why = title_bg(olds, force)
    if bg:
        parts.append(bg)
    missing = sorted(u for u in SPEC if u not in src)
    man = {"ver": VER, "parts": parts, "missing": missing,
           "_note": "生成物（手で直さない）= tools/ui/xgear_ui_prep.py。UE の content 25（tools/ue/25_import_cc_ui_parts.py）が読む"}
    json.dump(man, open(man_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 🔴 Ric 2026-11-24: 表から外れた部品の写し（_game/ の T_CC_*.png で parts.json に無い物）を消す = UE の 25 が探さない・作り直さない。名指しで印字（黙って消さない）
    keep = {f["name"] + "." + f.get("ext", "png") for p in parts for f in p["files"]}
    gone = sorted(fn for fn in os.listdir(OUT) if fn.startswith("T_CC_") and fn.lower().endswith((".png", ".jpg")) and fn not in keep)
    for fn in gone:
        os.remove(os.path.join(OUT, fn))
    nf = sum(len(p["files"]) for p in parts)
    kb = sum(f["kb"] for p in parts for f in p["files"])
    px = sum(f["w"] * f["h"] for p in parts for f in p["files"])
    print("[UI-PREP] %s 部品 %d（作った %d・前と同じで書かなかった %d）・テクスチャ %d 枚・PNG 計 %d KB・画素 計 %.2f M（圧縮なしの RGBA なら %.1f MB）"
          % (VER, len(parts), n_new, n_keep, nf, kb, px / 1e6, px * 4 / 1048576.0))
    print("[UI-PREP] 表から外れた写しを消した: %s" % (" ".join(gone) if gone else "なし（0 枚）"))
    print("[UI-PREP] タイトルの背景: %s" % bg_why)
    if missing:
        print("[UI-PREP] まだ無い（今の線と面の形のまま）: " + " ".join(missing))
    if unknown:
        print("[UI-PREP] 表に無い ID の絵が置き場に在る（整えない・UE に入れない = 使わない。撤廃した部品なら置き場から外す）: " + " ".join(unknown))
    return 0


def sheet(path):
    man = json.load(open(os.path.join(OUT, "parts.json"), encoding="utf-8"))
    tiles = []
    for p in man["parts"]:
        for f in p["files"]:
            im = Image.open(os.path.join(OUT, f["name"] + "." + f.get("ext", "png"))).convert("RGBA")
            im.thumbnail((256, 160))
            bg = Image.new("RGBA", (266, 190), (10, 14, 34, 255))
            bg.alpha_composite(im, ((266 - im.width) // 2, 4))
            ImageDraw.Draw(bg).text((4, 172), "%s %dx%d" % (f["name"][5:], f["w"], f["h"]), fill=(255, 255, 0, 255))
            tiles.append(bg)
    cols = 6
    out = Image.new("RGBA", (cols * 266, ((len(tiles) + cols - 1) // cols) * 190), (0, 0, 0, 255))
    for i, t in enumerate(tiles):
        out.alpha_composite(t, ((i % cols) * 266, (i // cols) * 190))
    out.convert("RGB").save(path, quality=92)
    print(path, out.size)


def selftest():
    ok = True
    # ① 伸ばす帯の一様化: 帯の真ん中の光の点が消え、隅は残る
    a = np.zeros((100, 200, 4), np.float32)
    a[0:10, :, :] = (0.2, 0.3, 1.0, 1.0)
    a[0:10, 95:105, :] = (1.0, 1.0, 1.0, 1.0)     # 光の点（伸ばす帯の内）
    a[0:30, 0:30, :] = (0.8, 0.4, 1.0, 1.0)       # 隅の飾り（余白の内）
    f = flatten_strips(a, (0.25, 0.3, 0.25, 0.3))
    spot = float(f[5, 100, 0])
    corner = float(f[5, 10, 0])
    t1 = spot < 0.3 and corner > 0.7
    print("%s 陰性対照 ① 帯の光の点を消す（帯の点の赤 %.2f < 0.3）・隅は残す（%.2f > 0.7）" % ("✅" if t1 else "❌", spot, corner))
    # ② 穴の測り: 中を塗った板 = 穴なし / 枠 = 穴あり
    fr = np.zeros((120, 120, 4), np.float32)
    fr[..., 3] = 1.0
    fr[20:100, 20:100, 3] = 0.0
    filled = np.ones((120, 120, 4), np.float32)
    h1, h2 = hole_box(fr), hole_box(filled)
    t2 = h1 is not None and abs(h1["box"][0] - 20 / 120) < 0.01 and h2 is None
    print("%s 陰性対照 ② 穴の測り（枠 = 箱 %s・塗った板 = %s）" % ("✅" if t2 else "❌", h1 and [round(v, 3) for v in h1["box"]], h2))
    # ③ 端のにじみ: 透明の画素の色が黒のままだと縮めた縁が暗くなる → 乗算済みで縮めると縁の色は元の色のまま
    b = np.zeros((64, 64, 4), np.float32)
    b[16:48, 16:48] = (0.2, 0.9, 1.0, 1.0)
    r = premul_resize(b, (16, 16))
    edge = r[4, 3]   # 縁の画素（半透明）
    t3 = edge[3] > 0.05 and edge[1] > 0.85
    naive = np.asarray(Image.fromarray((b * 255).astype(np.uint8), "RGBA").resize((16, 16), Image.LANCZOS)).astype(np.float32)[4, 3] / 255.0
    print("%s 確かめ ③ 縮めた縁の色が元の色のまま（緑 %.2f > 0.85・半透明 %.2f）｜ 参考 = PIL の RGBA の縮め %.2f（PIL も内で乗算済みにする = 陰性対照ではない）" % ("✅" if t3 else "❌", edge[1], edge[3], naive[1]))
    ok = t1 and t2 and t3
    print("[UI-PREP] selftest %s" % ("ALL PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--sheet", default="")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.sheet:
        sheet(a.sheet)
        return 0
    return run(a.force)


if __name__ == "__main__":
    sys.exit(main())
