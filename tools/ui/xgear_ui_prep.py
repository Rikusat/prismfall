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
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASE = os.path.join(ROOT, "assets", "ui", "core_conquest")
OUT = os.path.join(BASE, "_game")
VER = "v5"   # 🔴 v5（Ric 2026-11-24）: 古い枠と紋章を撤廃（表から外した）・置き場 trait/ と icon_skill/new_ability/ を足した・光の点（自機の板の枠の付属）を外した
GVER = "g3"  # 🔴 ガラスの板と U51 の版（Ric 2026-11-25・docs/94 §2.8 の追記 2）= 変えるとガラスの板と U51 だけを作り直す（絵・印は VER のまま = 取り込み直さない）
GROUPS = ["icon_skill", "icon_skill/new_ability", "trait", "icon_status", "frame/new_frame", "frame", "map", "misc"]   # 🔴 new_frame が先 = U51 は new_frame の物を読む（frame/ の同じ絵は写し）
GEN_H = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCHudPartsGen.h")   # 生成物（C++ が読む部品の数）= 変わったらビルドし直す

# ID → (種類, 長い辺 px, 9 スライスの余白（外接の箱の比 L, T, R, B）)
SPEC = {}
# 🔴 大きさの決め方（v3）: 正方形の物（絵・状態・印・スキルの枠・地図の枠）= 2 の累乗の正方形へ真ん中に置く = UE でミップを作れる
#    （画面では 30〜90 px に縮めて描く = ミップが無いと細い線がざらつく）
for i in list(range(21, 41)) + list(range(46, 51)) + list(range(56, 59)):   # スキル 15・特性 5・右クリック 5（= 役の印）・🔴 RI1 の新しい技 3（U56〜U58・docs/94 §2.26）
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


# ════ 🔴 ガラスの板（Ric 2026-11-25・docs/94 §2.8 の追記 2・置き場 frame/new_frame/）════
#   glass  … 伸ばさない板。芯（不透明度 ≥ core）の外接の箱で切る → 幅 w px（square = 正方形に合わせる / pot = 2 の累乗の正方形の真ん中へ・比は保つ）→ 周りに透明の 1 画素
#   glass5 … 横に伸ばす板 = 端・間・光の点・間・端 の 5 つ（追記 2 の決まり 3）。左右の半分（_L・_R）に分け、それぞれ「端 | 間（一様）| 光の点の半分」の 3 つ = Slate の箱（余白 左右）で描く
#            cap = 端の幅（芯の幅の比・左 / 右）・spot = 光の点の帯（芯の幅の比）・spot_gain = 光の点の強さ（縦に並ぶ味方の一覧 = 0.4）
#   🔴 決まり 2（周りの光は透明として保存されている）= 実際は薄い残りが在る（芯から 3 画素より外に不透明度 0.4 まで）→ 芯から grow 画素より外は不透明度 0 に切る・切った量を印字
#   feat   … 絵の中の物の位置（芯の箱の比 x0, y0, x1, y1）/ num = 1 つの数（芯の幅か高さの比）= この絵で測った数（2026-11-25）。
#   sha    … 測った絵（変わったら 🔴 = CC が測り直す。ready は止めない）
GLASS = {
    "U81": dict(kind="glass", w=1024, sha="10653ea5908c04b0", feat=dict(Clock=(0.410, 0.0, 0.590, 1.0), BlurA=(0.080, 0.10, 0.920, 0.76), BlurB=(0.235, 0.76, 0.765, 0.92)), num=dict(OuterH=0.80)),
    "U83": dict(kind="glass5", h=64, cap=(0.18, 0.08), spot=(0.42, 0.58), sha="e6e5bdfd6bb9137b", num=dict(BlurIn=0.075, BlurY0=0.08, BlurY1=0.92)),
    "U84": dict(kind="glass5", h=56, cap=(0.20, 0.10), spot=(0.40, 0.60), sha="15cceaccc0ddf331", num=dict(BlurIn=0.075, BlurY0=0.08, BlurY1=0.92, GrooveIn=0.095, GrooveY0=0.400, GrooveY1=0.632)),
    "U85": dict(kind="glass5", h=72, cap=(0.16, 0.06), spot=(0.44, 0.56), spot_gain=0.4, sha="1b368c3e57655e14",
                num=dict(BlurIn=0.050, BlurY0=0.08, BlurY1=0.92, WinX0=0.047, WinX1=0.122, WinY0=0.170, WinY1=0.820, TextX0=0.148, TextIn=0.050)),
    "U86": dict(kind="glass", w=768, sha="a75f6ac09a23f4cc", feat=dict(Win=(0.046, 0.355, 0.243, 0.860), Tab=(0.080, 0.035, 0.360, 0.190), Body=(0.270, 0.240, 0.900, 0.950),
                                                      BlurA=(0.035, 0.300, 0.900, 0.940), BlurB=(0.085, 0.030, 0.360, 0.300))),
    "U87": dict(kind="glass", w=512, square=True, sha="174bf5d9a61931a7", feat=dict(BlurA=(0.14, 0.14, 0.86, 0.86)), num=dict(ChamX=0.253, ChamY=0.264, Inner=0.048)),
    "U88": dict(kind="glass", w=64, pot=True, sha="b48d8c2fa70f5ecb"),
    "U89": dict(kind="glass", w=256, pot=True, sha="54cf339f49f8f89c", num=dict(RingIn=0.75, RingOut=0.97, DiscR=0.76)),
    "U72": dict(kind="glass", w=1024, core=0.2, grow=8, sha="645854b7ece44e22", feat=dict(Text=(0.215, 0.36, 0.785, 0.76), BlurA=(0.215, 0.38, 0.785, 0.74))),
    "U73": dict(kind="glass", w=1024, core=0.2, grow=8, sha="ef03295be369e0d2", feat=dict(Text=(0.140, 0.10, 0.860, 0.90), BlurA=(0.140, 0.12, 0.860, 0.88))),
}
TRIM_IDS = ("U51",)   # ガラスの板のほかに、薄い残りを切る部品（スキルの枠 = Ric の「はみ出しと要らない光」の例の所）
TRIM_ON = True        # 🔴 False = U51 の薄い残りを切らない（切る前の絵で「白い帯」の原因を名指すための口・ガラスの板には効かない）


def trim_halo(a, core=0.5, grow=3):
    """芯（不透明度 ≥ core）から grow 画素より外の不透明度を 0 に切る。返り = (切った絵, 切った画素の割合 %, 切った画素の不透明度の最大)"""
    al = a[..., 3]
    cm = Image.fromarray(np.where(al >= core, 255, 0).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(grow * 2 + 1))
    keep = np.asarray(cm) > 0
    cut = (al > 0) & ~keep
    out = a.copy()
    out[..., 3] = np.where(keep, al, 0.0)
    return out, 100.0 * float(cut.mean()), (float(al[cut].max()) if cut.any() else 0.0)


def core_crop(a, core=0.5):
    ys, xs = np.where(a[..., 3] >= core)
    if len(xs) == 0:
        raise ValueError("芯が無い（不透明度 ≥ %.2f の画素が無い）" % core)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def pad1(r, left=True, right=True):
    """周りに透明の 1 画素（上下は必ず・左右は選ぶ）= 板の端が補間でなめらかに消える・clamp で筋を引かない"""
    h, w = r.shape[:2]
    out = np.zeros((h + 2, w + int(left) + int(right), 4), np.float32)
    out[1:h + 1, int(left):int(left) + w] = r
    return out


def half_med(r, cap, spot_half):
    """半分の「間」の帯の行ごとの中央値（乗算済み）"""
    w = r.shape[1]
    pm = r.copy()
    pm[..., :3] *= pm[..., 3:4]
    c0, s0 = int(round(cap)), int(round(w - spot_half))
    if s0 - c0 < 4:
        raise ValueError("間の帯が無い（端 %d・光の点 %d・半分の幅 %d）" % (c0, w - s0, w))
    return np.median(pm[:, c0:s0], axis=1, keepdims=True)


def half5(r, cap, spot_half, gain, med):
    """5 つに分けた板の半分（左の半分の向き = 端 | 間 | 光の点の半分）。間は行ごとの中央値で一様に・端と光の点の内側は中央値へなめらかに寄せる（継ぎ目を作らない）
    🔴 med = 左右の半分で同じ色（左右の中央値の平均）= 元の絵は左が青・右が紫へゆっくり変わる → 半分ごとの中央値にすると光の点の端に色の段が出た（g1）"""
    h, w = r.shape[:2]
    pm = r.copy()
    pm[..., :3] *= pm[..., 3:4]
    c0, s0 = int(round(cap)), int(round(w - spot_half))
    pm[:, c0:s0] = med
    tl = max(2, int(round(c0 * 0.35)))                      # 端の内側の 35% を中央値へ
    for i in range(tl):
        t = (i + 1.0) / (tl + 1.0)
        t = t * t * (3 - 2 * t)
        x = c0 - tl + i
        pm[:, x] = pm[:, x] * (1 - t) + med[:, 0] * t
    sp = pm[:, s0:]
    # 🔴 g3: 光の点の帯は「間の色 + 明るい分だけ」= 帯の地（間より少し暗い）を残すと、板の真ん中に縦の暗い帯が見えた（中の不透明度 0.55 以上で・UE の枚 v_in55 で確かめた）
    sp[:] = med + np.maximum(sp - med, 0.0) * gain          # 光の点の強さ（明るい分だけ）
    ts = max(2, int(round((w - s0) * 0.35)))                # 光の点の外側の 35% は中央値から立ち上げる
    for i in range(ts):
        t = (i + 1.0) / (ts + 1.0)
        t = t * t * (3 - 2 * t)
        pm[:, s0 + i] = med[:, 0] * (1 - t) + pm[:, s0 + i] * t
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-4, np.clip(pm[..., :3] / np.maximum(al, 1e-4), 0, 1), 0.0)
    return pm, c0, w - s0


def build_glass(uid, src):
    g = GLASS[uid]
    a0 = to_f(Image.open(src))
    a, cut_pct, cut_max = trim_halo(a0, g.get("core", 0.5), g.get("grow", 3))
    c = core_crop(a, g.get("core", 0.5))
    ch, cw = c.shape[:2]
    meta = {"id": uid, "kind": g["kind"], "pot": bool(g.get("pot") or g.get("square")), "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": sha(src)[:16], "gver": GVER,
            "core_px": [cw, ch], "aspect": round(cw / float(ch), 4), "cut_pct": round(cut_pct, 3), "cut_max": round(cut_max, 3)}
    outs = []
    if g["kind"] == "glass5":
        th = g["h"] - 2
        tw = max(8, int(round(cw * th / float(ch))))
        tw += tw % 2                                         # 偶数 = 半分に割れる
        r = premul_resize(c, (tw, th))
        hw = tw // 2
        capl, capr = g["cap"][0] * tw, g["cap"][1] * tw
        sh = (g["spot"][1] - g["spot"][0]) * 0.5 * tw
        gain = g.get("spot_gain", 1.0)
        rl, rr = r[:, :hw], np.ascontiguousarray(r[:, hw:][:, ::-1])
        med = 0.5 * (half_med(rl, capl, sh) + half_med(rr, capr, sh))
        L, cl, sl = half5(rl, capl, sh, gain, med)
        Rm, cr, sr = half5(rr, capr, sh, gain, med)
        R = Rm[:, ::-1]
        L, R = pad1(L, True, False), pad1(R, False, True)
        outs += [("T_CC_%s_L" % uid, L), ("T_CC_%s_R" % uid, R)]
        meta["tex"] = [hw + 1, th + 2]
        meta["cap_px"] = [cl + 1, cr + 1]                    # 端（透明の 1 画素を含む）
        meta["spot_px"] = [sl, sr]
        meta["spot_gain"] = gain
    else:
        if g.get("pot"):
            n = g["w"] - 2
            s = n / float(max(cw, ch))
            size = (max(1, int(round(cw * s))), max(1, int(round(ch * s))))
            r = premul_resize(c, size)
            sq = np.zeros((g["w"], g["w"], 4), np.float32)
            oy, ox = (g["w"] - size[1]) // 2, (g["w"] - size[0]) // 2
            sq[oy:oy + size[1], ox:ox + size[0]] = r
            r = sq
            box = [ox, oy, ox + size[0], oy + size[1]]
        elif g.get("square"):
            n = g["w"] - 2
            r = pad1(premul_resize(c, (n, n)))
            box = [1, 1, n + 1, n + 1]
            meta["squash"] = round(cw / float(ch), 4)       # 元の幅 ÷ 高さ（正方形に合わせた = Ric の決まり）
        else:
            tw = g["w"] - 2
            th = max(2, int(round(ch * tw / float(cw))))
            r = pad1(premul_resize(c, (tw, th)))
            box = [1, 1, tw + 1, th + 1]
        outs.append(("T_CC_%s" % uid, r))
        meta["tex"] = [int(r.shape[1]), int(r.shape[0])]
        meta["box_px"] = box
    files = []
    for name, img in outs:
        img = final_trim(img, g.get("core", 0.5))
        img = bleed(img)
        pth = os.path.join(OUT, name + ".png")
        save_png(img, pth)
        files.append({"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(pth) // 1024, "sha": sha(pth)[:16]})
    meta["files"] = files
    meta["core_thr"] = g.get("core", 0.5)
    return meta


def final_trim(img, core=0.5, grow=2):
    """生成物の大きさで、決めた形（芯 + grow 画素）の外の不透明度を 0 に（縮めたときの裾を残さない）= 監査（tools/ui/xgear_ui_bleed.py）の「決めた形」と同じ式"""
    al = img[..., 3]
    q = np.clip(al * 255.0 + 0.5, 0, 255).astype(np.uint8)          # 保存した後の値で決める（監査は保存した絵を読む）
    cm = Image.fromarray(np.where(q >= int(round(core * 255)), 255, 0).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(grow * 2 + 1))
    out = img.copy()
    out[..., 3] = np.where(np.asarray(cm) > 0, al, 0.0)
    return out


def glass_names(uid):
    return ["T_CC_%s_L" % uid, "T_CC_%s_R" % uid] if GLASS[uid]["kind"] == "glass5" else ["T_CC_%s" % uid]


def write_gen_h(parts):
    """C++ が読む部品の数（芯の箱・端・光の点・絵の中の物の位置）。中身が同じなら書かない。返り = 書いたか"""
    by = {p["id"]: p for p in parts}
    L = ["// 🔴 生成物（tools/ui/xgear_ui_prep.py・手で直さない）= ガラスの板（docs/94 §2.8 の追記 2）の数。変わったらビルドし直す",
         "#pragma once", "", "namespace XGearCCHudPartsGen", "{"]
    for uid in sorted(GLASS):
        p, g = by.get(uid), GLASS[uid]
        if not p:
            L.append("\t// %s = 原本が無い（置き場 frame/new_frame/）" % uid)
            continue
        tw, th = p["tex"]
        L.append("\t// %s（%s・元の芯 %d × %d・原本 %s）" % (uid, g["kind"], p["core_px"][0], p["core_px"][1], p["src_sha"]))
        L.append("\tinline constexpr float %s_Aspect = %.4ff;   // 芯の幅 ÷ 高さ（元の絵）" % (uid, p["aspect"]))
        L.append("\tinline constexpr float %s_TexW = %d.f, %s_TexH = %d.f;" % (uid, tw, uid, th))
        if g["kind"] == "glass5":
            L.append("\tinline constexpr float %s_CapL = %d.f, %s_CapR = %d.f, %s_SpotL = %d.f, %s_SpotR = %d.f;   // 半分のテクスチャの画素（端は透明の 1 画素を含む）"
                     % (uid, p["cap_px"][0], uid, p["cap_px"][1], uid, p["spot_px"][0], uid, p["spot_px"][1]))
        else:
            b = p["box_px"]
            L.append("\tinline constexpr float %s_Box[4] = { %.6ff, %.6ff, %.6ff, %.6ff };   // 芯の箱（テクスチャの UV）" % (uid, b[0] / tw, b[1] / th, b[2] / tw, b[3] / th))
        for k, v in sorted(g.get("feat", {}).items()):
            L.append("\tinline constexpr float %s_%s[4] = { %.4ff, %.4ff, %.4ff, %.4ff };   // 芯の箱の比（x0, y0, x1, y1）" % ((uid, k) + tuple(v)))
        for k, v in sorted(g.get("num", {}).items()):
            L.append("\tinline constexpr float %s_%s = %.4ff;" % (uid, k, v))
    # 🔴 試合中の HUD の部品（Ric 2026-12-10）: 絵の箱（256 四方の中・画素）と体力の棒の芯。部品が無ければ数 0（C++ は前の線の照準と印を描く）
    hud = {p["id"]: p for p in parts if str(p.get("kind", "")).startswith("hud_")}
    L.append("\t// 試合中の HUD の部品（hud_match・[色 0 = blue / 1 = red][役 0〜4 = assault・defender・support・operator・jammer]）= 絵の箱 x0, y0, x1, y1（テクスチャの画素）")
    L.append("\tinline constexpr int HudMatch_N = %d;" % len(hud))
    for pre, cnt in (("HX", 4), ("HM", 4)):
        rows_ = []
        for tm in HUD_TEAMS:
            rows_.append("{ " + ", ".join("{ " + ", ".join("%d.f" % v for v in hud.get("%s_%s_%s" % (pre, tm, r), {}).get("box", [0, 0, 0, 0])) + " }" for r in HUD_ROLES) + " }")
        L.append("\tinline constexpr float %s_Box[2][5][4] = { %s };" % (pre, ", ".join(rows_)))
    L.append("\tinline constexpr float HB_Box[2][4] = { %s };   // 体力の棒の絵の箱（256 × 64 の中）" % ", ".join("{ " + ", ".join("%d.f" % v for v in hud.get("HB_%s" % tm, {}).get("box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    L.append("\tinline constexpr float HB_Core[2][4] = { %s };   // 棒の芯（不透明の所）= 塗りの割合を切る箱" % ", ".join("{ " + ", ".join("%d.f" % v for v in hud.get("HB_%s" % tm, {}).get("core_box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    h5 = {p["id"]: p for p in parts if str(p.get("kind", "")).startswith("h5")}
    L.append("\t// 🔴 tune6 段 4a: 照準と印 v5（hud_match_v5）= ひし形の印と体力の棒の箱（並びは上と同じ）。照準は 256 四方の真ん中が狙う点 = 箱は使わない")
    L.append("\tinline constexpr int Hud5_N = %d;" % len(h5))
    rows5 = []
    for tm in HUD_TEAMS:
        rows5.append("{ " + ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5M_%s_%s" % (tm, r), {}).get("box", [0, 0, 0, 0])) + " }" for r in HUD_ROLES) + " }")
    L.append("\tinline constexpr float H5M_Box[2][5][4] = { %s };" % ", ".join(rows5))
    rowsf = []
    for tm in HUD_TEAMS:
        rowsf.append("{ " + ", ".join("{ " + ", ".join("%.1ff" % v for v in h5.get("H5M_%s_%s" % (tm, r), {}).get("fit", [128.0, 128.0, 128.0])) + " }" for r in HUD_ROLES) + " }")
    L.append("\tinline constexpr float H5M_Fit[2][5][3] = { %s };   // 🔴 tune7: ひし形の受けに当てはめる中心 x, y と半径（絵の画素・|dx| + |dy|）" % ", ".join(rowsf))
    L.append("\tinline constexpr float H5B_Box[2][4] = { %s };" % ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5B_%s" % tm, {}).get("box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    L.append("\tinline constexpr float H5B_Core[2][4] = { %s };" % ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5B_%s" % tm, {}).get("core_box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    h3 = {p["id"]: p for p in parts if p.get("kind") == "h3"}
    L.append("\t// 🔴 tune6 段 4b: HUD の全刷新の部品（hud3）の数・制圧の棒の溝（見本の中身を抜いた所・テクスチャの比 x0, y0, x1, y1）")
    L.append("\tinline constexpr int Hud3_N = %d;" % len(h3))
    gv = h3.get("H3_capture_bar", {}).get("groove", [0.07, 0.4, 0.93, 0.6])
    L.append("\tinline constexpr float H3_CapGroove[4] = { %.4ff, %.4ff, %.4ff, %.4ff };" % tuple(gv))
    # 🔴 tune7: ひし形の受けの中心と外側の半径（絵の画素 cx, cy, r）・自分のパネルの枠の線（左・上・右・下）・デフォルメの画の数
    L.append("\t// 🔴 tune7: ひし形の受け（絵の画素 = 中心 x, y・外側の半径）= 絵から測った数。PP = 自分のパネル / PP2 = 受けを左へ寄せた写し / AR = 味方の行 / RS = 復帰の輪の上の受け")
    for (nm, uid, dflt) in (("H3_PP_Sock", "H3_player_panel", [108.0, 96.2, 47.0]), ("H3_PP2_Sock", "H3_player_panel2", [88.0, 96.2, 47.0]),
                            ("H3_AR_Sock", "H3_ally_row", [67.0, 64.5, 33.0]), ("H3_RS_Sock", "H3_respawn_socket", [70.5, 69.0, 40.8])):
        L.append("\tinline constexpr float %s[3] = { %.1ff, %.1ff, %.1ff };" % ((nm,) + tuple(h3.get(uid, {}).get("sock", dflt))))
    L.append("\tinline constexpr float H3_PP_Frame[4] = { %d.f, %d.f, %d.f, %d.f };   // 自分のパネルの枠の線（絵の画素 = 左・上・右・下）" % tuple(h3.get("H3_player_panel", {}).get("frame", [26, 33, 368, 158])))
    L.append("\tinline constexpr int H3_PP2_N = %d;   // 受けを左へ寄せた写しの数（青・赤）" % len([1 for u in ("H3_player_panel2", "H3_player_panel2_red") if u in h3]))
    hc = [p["id"] for p in parts if p.get("kind") == "hc"]
    L.append("\tinline constexpr int HudChibi5_N = %d;   // デフォルメの画 v5（2 層 = T_CC_HC5B_<役>・T_CC_HC5F_<役>・512 四方・ひし形 = 中央の 256）の、2 層とも在る役の数" % len([r for r in HUD_ROLES if ("HC5B_" + r) in [p["id"] for p in parts] and ("HC5F_" + r) in [p["id"] for p in parts]]))
    L.append("\tinline constexpr int HudChibi6_N = %d;   // デフォルメの画 v6（2 層 = T_CC_HC6B_<役>・T_CC_HC6F_<役>・512 四方・ひし形 = 中央の 256）の、2 層とも在る役の数" % len([r for r in HUD_ROLES if ("HC6B_" + r) in [p["id"] for p in parts] and ("HC6F_" + r) in [p["id"] for p in parts]]))
    L.append("\tinline constexpr int HudChibi_N = %d, HudChibiTest_N = %d;   // デフォルメの機体の画（T_CC_HC_<役>）と試しの画（T_CC_HCT_<役>）の数" % (len([u for u in hc if u.startswith("HC_")]), len([u for u in hc if u.startswith("HCT_")])))
    import xgear_ui_prep_h4 as H4                 # 🔴 HUD4 の数
    L += H4.gen_lines(parts)
    L += ["}", ""]
    txt = "\n".join(L)
    old = io.open(GEN_H, encoding="utf-8").read() if os.path.exists(GEN_H) else None
    if old == txt:
        return False
    with io.open(GEN_H, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    return True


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


# ════ 🔴 試合中の HUD = クロスヘアと敵の印（Ric 2026-12-10・docs/94 §2.12）════
#   置き場 = assets/ui/core_conquest/hud_match/XGEAR_HUD_{crosshair|enemymark}_{blue|red}_{役}.png・XGEAR_HUD_enemymark_hpbar_{blue|red}.png（Ric の原本・名前はそのまま）
#   出力 = _game/T_CC_HX_<色>_<役>（クロスヘア）・T_CC_HM_<色>_<役>（敵の印）・T_CC_HB_<色>（体力の棒）。縮めない（原本が 200 px 前後 = 描く大きさの 2 倍前後）
HUD_DIR = os.path.join(BASE, "hud_match")
HUD_VER = "h2"   # h2 = オペレーターの狙いの点を目盛りの真ん中の長い横線へ
HUD_ROLES = ("assault", "defender", "support", "operator", "jammer")   # コードの役の番号の順（XGearCC::Roles = 0〜4）
HUD_TEAMS = ("blue", "red")


def _sym_center(m):
    """和の列 m の鏡映の重なりが最大の中心（0.5 画素刻み・添字の座標）"""
    n = len(m)
    best = (-1.0, 0.0)
    for c2 in range(n // 2, 3 * n // 2):
        lo, hi = c2 // 2, (c2 + 1) // 2          # 中心の左の添字・右の添字（偶数 = 同じ画素）
        k = min(lo, n - 1 - hi)
        if k < n // 5:
            continue
        s = float(np.minimum(m[lo - k:lo + 1][::-1], m[hi:hi + k + 1]).sum())
        if s > best[0]:
            best = (s, c2 / 2.0)
    return best[1]


def hud_xhair_center(al, role):
    """クロスヘアの狙いの中心（画素の連続座標）。左右 = 鏡映の軸。上下 = 鏡映の軸（オペレーターは上下が非対称 = 左右の弧の上下の真ん中）"""
    core = (al > 0.5).astype(np.float64)
    cx = _sym_center(core.sum(axis=0))
    if role == "operator":
        h, w = core.shape
        xs = np.arange(w)
        band = (np.abs(xs - cx) > 30) & (np.abs(xs - cx) < 80)
        rows = core[:, band].sum(axis=1) > 0
        best, s, e, gap = (0, 0, 0), None, 0, 0
        for y in range(h + 1):
            on = y < h and bool(rows[y])
            if on:
                if s is None:
                    s = y
                e, gap = y, 0
            elif s is not None:
                gap += 1
                if gap > 3 or y == h:
                    if e - s > best[0]:
                        best = (e - s, s, e)
                    s = None
        if best[0] < 40:
            raise ValueError("オペレーターのクロスヘアの弧が見つからない")
        cy = (best[1] + best[2]) / 2.0
        # h2: 狙いの点 = 目盛りの真ん中の長い横線（弧の上下の真ん中にいちばん近い長い線）。弧の真ん中だけだと 4 画素ずれた（板に線を重ねた画で見た）
        near = (np.abs(xs - cx) <= 24)
        wid = core[:, near].sum(axis=1)
        long_rows = [y for y in range(best[1], best[2] + 1) if wid[y] >= 0.8 * wid[best[1]:best[2] + 1].max()]
        if long_rows:
            y0 = min(long_rows, key=lambda y: abs(y - cy))
            run = [y for y in long_rows if abs(y - y0) <= 3]
            cy = (min(run) + max(run)) / 2.0
    else:
        cy = _sym_center(core.sum(axis=1))
    return cx + 0.5, cy + 0.5


def _hud_place(a, cw, ch, cx=None, cy=None):
    """絵 a を cw × ch の透明の板へ置く（cx, cy = 板の真ん中へ来る絵の中の点・無ければ絵の真ん中）。返り = 板・絵の箱（x0, y0, x1, y1）・中心のずれ（画素）"""
    h, w = a.shape[:2]
    fx = (cw / 2.0 - (cx if cx is not None else w / 2.0))
    fy = (ch / 2.0 - (cy if cy is not None else h / 2.0))
    ox, oy = int(round(fx)), int(round(fy))
    if ox < 0 or oy < 0 or ox + w > cw or oy + h > ch:
        raise ValueError("板 %d × %d に収まらない（絵 %d × %d・置く所 %d, %d）" % (cw, ch, w, h, ox, oy))
    sq = np.zeros((ch, cw, 4), np.float32)
    sq[oy:oy + h, ox:ox + w] = a
    return sq, (ox, oy, ox + w, oy + h), (round(ox - fx, 2), round(oy - fy, 2))


def hud_match(olds, force):
    """試合中の HUD の部品（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""
    if not os.path.isdir(HUD_DIR):
        return [], ["無い（assets/ui/core_conquest/hud_match/）= 前の線の照準と印のまま"]
    want = []
    for tm in HUD_TEAMS:
        for r in HUD_ROLES:
            want.append(("HX_%s_%s" % (tm, r), "x", r, "XGEAR_HUD_crosshair_%s_%s.png" % (tm, r)))
            want.append(("HM_%s_%s" % (tm, r), "m", r, "XGEAR_HUD_enemymark_%s_%s.png" % (tm, r)))
        want.append(("HB_%s" % tm, "b", "", "XGEAR_HUD_enemymark_hpbar_%s.png" % tm))
    lack = [fn for (_, _, _, fn) in want if not os.path.exists(os.path.join(HUD_DIR, fn))]
    if lack:
        raise ValueError("🔴 試合中の HUD の部品が欠けている（%d 枚）: %s" % (len(lack), " ".join(lack)))
    rows, n_new, n_keep, notes = [], 0, 0, []
    for (uid, kind, role, fn) in want:
        src = os.path.join(HUD_DIR, fn)
        hs = sha(src)[:16]
        name = "T_CC_" + uid
        outp = os.path.join(OUT, name + ".png")
        o = olds.get(uid)
        if o and not force and o.get("src_sha") == hs and o.get("hver") == HUD_VER and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
            rows.append(o)
            n_keep += 1
            continue
        im = Image.open(src)
        if im.mode != "RGBA":
            raise ValueError("🔴 %s = 透過の PNG でない（%s）" % (fn, im.mode))
        a = to_f(im)
        al = a[..., 3]
        edge = float(max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()))
        meta = {"id": uid, "kind": "hud_" + kind, "pot": True, "hver": HUD_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                "src_px": [int(a.shape[1]), int(a.shape[0])], "edge_alpha": round(edge, 3)}
        if kind == "x":
            cx, cy = hud_xhair_center(al, role)
            img, box, err = _hud_place(a, 256, 256, cx, cy)
            meta["center_src"], meta["center_err"] = [round(cx, 2), round(cy, 2)], list(err)
        elif kind == "m":
            img, box, err = _hud_place(a, 256, 256)
        else:
            yb, xb = np.nonzero(al > 0.03)   # 棒は原本が 258 px 幅 = 透明の余白を切ってから置く（縮めない）
            a = a[:, int(xb.min()):int(xb.max()) + 1]
            img, box, err = _hud_place(a, 256, 64)
            ys, xs = np.nonzero(img[..., 3] > 0.5)
            meta["core_box"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]   # 棒の芯（不透明の所）= 塗りの割合はこの箱の中で切る
        meta["box"] = [int(v) for v in box]
        img = bleed(img)
        save_png(img, outp)
        meta["files"] = [{"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]
        rows.append(meta)
        n_new += 1
    for m in rows:
        if m["edge_alpha"] > 0.25:
            notes.append("⚠ %s = 絵の端で光が切れている（端の不透明度の最大 %.2f）= 原本は直さない・Ric へ報告" % (os.path.basename(m["src"]), m["edge_alpha"]))
    cen = " ".join("%s(%.1f,%.1f)" % (m["id"][3:], m["center_src"][0], m["center_src"][1]) for m in rows if m["kind"] == "hud_x")
    lines = ["%s 部品 %d（作った %d・前と同じで書かなかった %d）= クロスヘア 10・敵の印 10・体力の棒 2" % (HUD_VER, len(rows), n_new, n_keep),
             "クロスヘアの狙いの中心（原本の画素）: " + cen] + notes
    return rows, lines


# ════ 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.12〜§2.14）: 照準と印 v5・HUD の全刷新の部品（HUD3）════
#   v5 = assets/ui/core_conquest/hud_match_v5/parts/（v2 と同じ名前 = 別の置き場）→ T_CC_H5X_<色>_<役>（照準）・T_CC_H5M_<色>_<役>（ひし形の印）・T_CC_H5B_<色>（体力の棒）
#        🔴 照準は 256 × 256・狙う点 = 画の中心 = 置き直さない（v2 の「狙いの中心を測って板へ置き直す」は使わない = 前の画は大きさがばらばらだった）
#   HUD3 = assets/ui/core_conquest/hud3/parts・backs → T_CC_H3_<名前>（枠・棒・輪・印）。縮めない（幅 1600〜1920 の画面でほぼ等倍）
HUD5_DIR = os.path.join(BASE, "hud_match_v5", "parts")
HUD5_VER = "v5b"
HUD3_DIR = os.path.join(BASE, "hud3")
HUD3_VER = "h3e"


def _alpha_box(a, thr=0.03):
    ys, xs = np.nonzero(a[..., 3] > thr)
    if len(xs) == 0:
        return [0, 0, 0, 0]
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def hud_v5(olds, force):
    """照準と印 v5（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""
    if not os.path.isdir(HUD5_DIR):
        return [], ["無い（assets/ui/core_conquest/hud_match_v5/parts/）= HUD3 の照準と印は v2 の物で描く"]
    want = []
    for tm in HUD_TEAMS:
        for r in HUD_ROLES:
            want.append(("H5X_%s_%s" % (tm, r), "x", "XGEAR_HUD_crosshair_%s_%s.png" % (tm, r)))
            want.append(("H5M_%s_%s" % (tm, r), "m", "XGEAR_HUD_enemymark_%s_%s.png" % (tm, r)))
        want.append(("H5B_%s" % tm, "b", "XGEAR_HUD_enemymark_hpbar_%s.png" % tm))
    lack = [fn for (_, _, fn) in want if not os.path.exists(os.path.join(HUD5_DIR, fn))]
    if lack:
        raise ValueError("🔴 照準と印 v5 の部品が欠けている（%d 枚）: %s" % (len(lack), " ".join(lack)))
    rows, n_new, n_keep, notes = [], 0, 0, []
    for (uid, kind, fn) in want:
        src = os.path.join(HUD5_DIR, fn)
        hs = sha(src)[:16]
        name = "T_CC_" + uid
        outp = os.path.join(OUT, name + ".png")
        o = olds.get(uid)
        if o and not force and o.get("src_sha") == hs and o.get("hver") == HUD5_VER and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
            rows.append(o)
            n_keep += 1
            continue
        im = Image.open(src)
        if im.mode != "RGBA":
            raise ValueError("🔴 %s = 透過の PNG でない（%s）" % (fn, im.mode))
        a = to_f(im)
        al = a[..., 3]
        edge = float(max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()))
        meta = {"id": uid, "kind": "h5" + kind, "pot": True, "hver": HUD5_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                "src_px": [int(a.shape[1]), int(a.shape[0])], "edge_alpha": round(edge, 3)}
        if kind == "x":
            if a.shape[0] != 256 or a.shape[1] != 256:
                raise ValueError("🔴 %s = 256 × 256 でない（%d × %d）= 狙う点が画の中心という前提が使えない" % (fn, a.shape[1], a.shape[0]))
            img, box = a, _alpha_box(a)
            # 確かめ: 絵の左右の鏡映の軸が画の中心（128）から何画素か（狙う点 = 画の中心のはず）
            core = (al > 0.5).astype(np.float64)
            meta["sym_x"] = round(float(_sym_center(core.sum(axis=0)) + 0.5), 2)
        elif kind == "m":
            img, box, _e = _hud_place(a, 256, 256)
            # 🔴 tune7: ひし形の受けに当てはめる中心と半径（|dx| + |dy| の意味で絵がちょうど収まるひし形）= 斜めの座標 u = x + y・v = x − y の箱の真ん中
            ys_, xs_ = np.nonzero(img[..., 3] > 0.35)
            u_, v_ = xs_ + ys_, xs_ - ys_
            uc, vc = (u_.min() + u_.max()) * 0.5, (v_.min() + v_.max()) * 0.5
            meta["fit"] = [round(float((uc + vc) * 0.5), 1), round(float((uc - vc) * 0.5), 1), round(float(max(u_.max() - u_.min(), v_.max() - v_.min()) * 0.5), 1)]
        else:
            yb, xb = np.nonzero(al > 0.03)
            a = a[:, int(xb.min()):int(xb.max()) + 1]
            img, box, _e = _hud_place(a, 256, 64)
            ys, xs = np.nonzero(img[..., 3] > 0.5)
            meta["core_box"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        meta["box"] = [int(v) for v in box]
        img = bleed(img)
        save_png(img, outp)
        meta["files"] = [{"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]
        rows.append(meta)
        n_new += 1
    sym = " ".join("%s %.1f" % (m["id"][4:], m.get("sym_x", 0.0)) for m in rows if m["kind"] == "h5x")
    off = [m["id"] for m in rows if m["kind"] == "h5x" and abs(m.get("sym_x", 128.0) - 128.0) > 1.5]
    lines = ["%s 部品 %d（作った %d・前と同じで書かなかった %d）= 照準 10・ひし形の印 10・体力の棒 2" % (HUD5_VER, len(rows), n_new, n_keep),
             "照準の左右の鏡映の軸（画の中心 = 128 のはず）: " + sym + (" ｜ 🔴 1.5 画素より外: %s" % " ".join(off) if off else " ｜ 全部 ±1.5 画素の内 ✅")]
    return rows, lines


PP_SHIFT = 20   # 🔴 tune7（Ric「菱形三角部分自体ももっと左に寄せてよい」）: 自分のパネルのひし形の受けを左へ寄せる画素（絵の画素・変えたら content 25 とビルド）


def _runs(idx):
    """並んだ番号の一覧 → 続きの区間 [(始め, 終わり)]"""
    out = []
    for v in idx:
        v = int(v)
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return out


def _h3_sock(a, thr=0.6):
    """ひし形の受け（線の濃い所）の中心と、線の芯までの半径。返り = [cx, cy, r]（絵の画素）。
    測り = 高さの真ん中の行で左右の頂点 → その真ん中の列で上下の頂点（枠の角の斜めの線・枠の上下の線を拾わない）"""
    al = a[..., 3]
    h, w = al.shape
    if w > h * 2:      # 横長の枠（自分のパネル・味方の行）= 受けは左の側。真ん中の行の、枠の左の線の次の 2 つの区間 = 左右の頂点
        rr = [r for r in _runs(np.nonzero(al[h // 2, :int(w * 0.5)] > thr)[0])]
        rr = rr[1:] if len(rr) >= 3 else rr        # 先頭 = 枠の左の線
        xl, xr = (rr[0][0] + rr[0][1]) * 0.5, (rr[-1][0] + rr[-1][1]) * 0.5
    else:              # 受けだけの絵（復帰の輪の上）
        rr = _runs(np.nonzero(al[h // 2, :] > thr)[0])
        xl, xr = (rr[0][0] + rr[0][1]) * 0.5, (rr[-1][0] + rr[-1][1]) * 0.5
    cx = (xl + xr) * 0.5
    cr = _runs(np.nonzero(al[:, int(round(cx))] > thr)[0])
    up = [r for r in cr if (r[0] + r[1]) * 0.5 < h * 0.5]
    dn = [r for r in cr if (r[0] + r[1]) * 0.5 > h * 0.5]
    yt, yb = (up[-1][0] + up[-1][1]) * 0.5, (dn[0][0] + dn[0][1]) * 0.5   # 真ん中にいちばん近い区間 = 頂点（枠の線とつながっていれば区間の真ん中）
    cy = (yt + yb) * 0.5
    return [round(float(cx), 1), round(float(cy), 1), round(float((xr - xl) * 0.5), 1)]


def _h3_frame(a, thr=0.6):
    """横長の枠の線の位置（絵の画素）= [左, 上, 右, 下]。左右 = 高さの真ん中の行・上下 = 幅の 62 % の列"""
    al = a[..., 3]
    h, w = al.shape
    cols = np.nonzero(al[h // 2, :] > thr)[0]
    rows = np.nonzero(al[:, int(w * 0.62)] > thr)[0]
    up, dn = rows[rows < h // 2], rows[rows > h // 2]
    return [int(cols.min()), int(round(float(up.mean()))), int(cols.max()), int(round(float(dn.mean())))]


def _h3_pp2(a, shift):
    """自分のパネルの絵から、ひし形の受け（線 + にじみ）を左へ shift 画素 寄せた絵を作る（行ごとの横の引き伸ばし）。枠の線は動かさない"""
    cx, cy, r = _h3_sock(a)
    fl, ft, fr, fb = _h3_frame(a)
    h, w = a.shape[:2]
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]                  # 不透明度を掛けた色で混ぜる（縁が黒ずまない）
    out = pm.copy()
    xs = np.arange(w, dtype=np.float64)
    x2 = min(w * 0.60, cx + r + 70.0)            # ここから右は元のまま
    cut_c = float(np.nonzero(a[ft, :, 3] > 0.6)[0].min() - fl)   # 角の切り欠きの大きさ（上の線の左の端 − 左の線）
    moved = 0
    for y in range(h):
        k = min(max((y - (ft + 2)) / 7.0, 0.0), max((fb - 2 - y) / 7.0, 0.0))
        k = max(0.0, min(1.0, k))
        k = k * k * (3.0 - 2.0 * k)              # 上下の線の近く = なだらかに 0 へ
        sh = shift * k
        if sh < 0.01:
            continue
        xa = fl + max(0.0, cut_c - (y - ft), cut_c - (fb - y)) + 5.0   # この行の枠の線（左の線か角の斜めの線）の右 = 形から（線の濃さで探すと、枠の線が薄い行で受けの線を拾った）
        half = max(0.0, r - abs(y - cy))          # この行の受けの半分の幅（頂点の外 = 0）
        xl, xr = cx - half - 6.0, cx + half + 6.0
        if xl - sh <= xa + 1.0:
            xl = xa + 1.0 + sh                   # 詰める所が無い行 = 受けの左の縁から
        # 写した後の x → 元の x（区分ごとに直線）
        dst = [0.0, xa, xl - sh, xr - sh, x2, float(w - 1)]
        src = [0.0, xa, xl, xr, x2, float(w - 1)]
        sx = np.interp(xs, dst, src)
        for c in range(4):
            out[y, :, c] = np.interp(sx, xs, pm[y, :, c])
        moved += int((np.abs(sx - xs) > 0.5).sum())
    al = np.maximum(out[..., 3:4], 1e-6)
    out[..., :3] = np.where(out[..., 3:4] > 1e-5, out[..., :3] / al, 0.0)
    return np.clip(out, 0.0, 1.0), {"sock": [round(cx - shift, 1), cy, r], "from_x": cx, "moved": moved}


CHIBI_DIR = os.path.join(BASE, "hud_chibi")
CHIBI_VER = "hc1"


def hud_chibi(olds, force):
    """🔴 tune7（Ric 2026-12-11）: デフォルメの機体の画（1 ロール 1 枚・256 × 256・透過・ひし形に切り出し済み）の受け口。
    置き場 = assets/ui/core_conquest/hud_chibi/XGEAR_HUD_chibi_<役>.png → T_CC_HC_<役>。無い役 = 行を作らない（ゲームは今のひし形の印を出す）。
    試しの画（受け口の確かめだけ・xgear.CCHudChibiTest 1 の時だけ使う）= hud_chibi/_test/XGEAR_HUD_chibitest_<役>.png → T_CC_HCT_<役>。
    ひし形（頂点 = 各辺の中点）の外に画素が在れば、ひし形で切って入れる（切った画素の数を印字）"""
    rows, lines = [], []
    for (pre, sub, stem) in (("HC", "", "XGEAR_HUD_chibi_"), ("HCT", "_test", "XGEAR_HUD_chibitest_")):
        got, lack = [], []
        for r in HUD_ROLES:
            src = os.path.join(CHIBI_DIR, sub, stem + r + ".png") if sub else os.path.join(CHIBI_DIR, stem + r + ".png")
            if not os.path.exists(src):
                lack.append(r)
                continue
            uid = "%s_%s" % (pre, r)
            hs = sha(src)[:16]
            name = "T_CC_" + uid
            outp = os.path.join(OUT, name + ".png")
            o = olds.get(uid)
            if o and not force and o.get("src_sha") == hs and o.get("hver") == CHIBI_VER and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
                rows.append(o)
                got.append(r)
                continue
            im = Image.open(src)
            if im.mode != "RGBA":
                raise ValueError("🔴 %s = 透過の PNG でない（%s）" % (os.path.basename(src), im.mode))
            if im.size != (256, 256):
                raise ValueError("🔴 %s = 256 × 256 でない（%d × %d）" % (os.path.basename(src), im.size[0], im.size[1]))
            a = to_f(im)
            yy, xx = np.mgrid[0:256, 0:256]
            dd = np.abs(xx - 127.5) + np.abs(yy - 127.5)
            mask = np.clip(128.5 - dd, 0.0, 1.0)                  # ひし形（頂点 = 各辺の中点）・縁は 1 画素でなだらかに
            outside = int(((a[..., 3] > 0.05) & (dd > 130.0)).sum())
            a = a.copy()
            a[..., 3] = a[..., 3] * mask
            img = bleed(a)
            save_png(img, outp)
            meta = {"id": uid, "kind": "hc", "pot": True, "hver": CHIBI_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                    "src_px": [256, 256], "box": _alpha_box(a), "cut_outside": outside,
                    "files": [{"name": name, "w": 256, "h": 256, "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]}
            rows.append(meta)
            got.append(r)
            if outside > 0:
                lines.append("🔴 %s = ひし形の外に画素が %d 個 在った → ひし形で切って入れた" % (os.path.basename(src), outside))
        what = "デフォルメの画 v1（1 層・口 xgear.CCHudChibiVer 1 の時だけ使う）" if pre == "HC" else "試しの画（受け口の確かめだけ）"
        lines.append("%s: 在る %d / 5（%s）%s" % (what, len(got), " ".join(got) if got else "なし", ("・無い役 = 今のひし形の印を出す: " + " ".join(lack)) if lack and pre == "HC" else ""))
    # 🔴 v5（Ric 2026-12-11 20:59）= 2 層: _base（機体の全部 + ひし形を埋める暗い地）と _front（機首の側の半分）。384 × 384・ひし形 = 中央の 256。
    #   描く順 = base → チームの色のひし形の枠の線 → front = 機体が枠をくぐって見える。512 × 512 へ透明の余白を足して入れる（絵は変えない）
    for (vnum, vdir, pre_b, pre_f, vkind) in ((5, "v5", "HC5B", "HC5F", "hc5"), (6, "v6", "HC6B", "HC6F", "hc6")):   # 🔴 tune8: v6 = アサルトとジャマーの画の入れ替わりを直した物（Ric 2026-12-12 00:34）。v5 は消さずに残す
        got5 = []
        for r in HUD_ROLES:
            pair = []
            for (pre, suf) in ((pre_b, "_base"), (pre_f, "_front")):
                src = os.path.join(CHIBI_DIR, vdir, "XGEAR_HUD_chibi_%s%s.png" % (r, suf))
                if not os.path.exists(src):
                    continue
                uid = "%s_%s" % (pre, r)
                hs = sha(src)[:16]
                name = "T_CC_" + uid
                outp = os.path.join(OUT, name + ".png")
                o = olds.get(uid)
                if o and not force and o.get("src_sha") == hs and o.get("hver") == CHIBI_VER and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
                    rows.append(o)
                    pair.append(uid)
                    continue
                im = Image.open(src)
                if im.mode != "RGBA" or im.size != (384, 384):
                    raise ValueError("🔴 %s = 384 × 384 の透過の PNG でない（%s・%d × %d）" % (os.path.basename(src), im.mode, im.size[0], im.size[1]))
                a = to_f(im)
                big = np.zeros((512, 512, 4), a.dtype)
                big[64:448, 64:448] = a
                img = bleed(big)
                save_png(img, outp)
                rows.append({"id": uid, "kind": vkind, "pot": True, "hver": CHIBI_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                             "src_px": [384, 384], "box": _alpha_box(big),
                             "files": [{"name": name, "w": 512, "h": 512, "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]})
                pair.append(uid)
            if len(pair) == 2:
                got5.append(r)
        lines.append("デフォルメの画 v%d（2 層%s）: そろっている役 %d / 5（%s）" % (vnum, "・既定" if vnum == 6 else "", len(got5), " ".join(got5) if got5 else "なし"))
    return rows, lines


def hud3(olds, force):
    """HUD3 の部品（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""
    if not os.path.isdir(os.path.join(HUD3_DIR, "parts")):
        return [], ["無い（assets/ui/core_conquest/hud3/parts/）= 前の HUD のまま"]
    want = []
    for sub in ("parts", "backs", "parts_red"):   # 🔴 tune7: parts_red/ = 自チームが赤の時の枠（名前の末尾 _red）
        d = os.path.join(HUD3_DIR, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.startswith("XGEAR_HUD3_") and fn.lower().endswith(".png"):
                nm = fn[len("XGEAR_HUD3_"):-4]
                want.append(("H3_" + nm, os.path.join(d, fn), ""))
                if nm in ("score_plate", "score_plate_back"):
                    want.append(("H3_" + nm + "_m", os.path.join(d, fn), "mirror"))      # 自チームが赤 = 左が赤・右が青（docs/100 §7.1 = 自チームはいつも左）
                if nm in ("player_panel", "player_panel_red"):
                    want.append(("H3_player_panel2" + nm[len("player_panel"):], os.path.join(d, fn), "pp2"))   # 🔴 tune7: ひし形の受けを左へ寄せた写し
    rows, n_new, n_keep, notes = [], 0, 0, []
    for (uid, src, op) in want:
        hs = sha(src)[:16]
        name = "T_CC_" + uid
        outp = os.path.join(OUT, name + ".png")
        o = olds.get(uid)
        if o and not force and o.get("src_sha") == hs and o.get("hver") == HUD3_VER and os.path.exists(outp) and sha(outp)[:16] == o["files"][0]["sha"]:
            rows.append(o)
            n_keep += 1
            continue
        im = Image.open(src)
        if im.mode != "RGBA":
            raise ValueError("🔴 %s = 透過の PNG でない（%s）" % (os.path.basename(src), im.mode))
        a = to_f(im)
        meta = {"id": uid, "kind": "h3", "pot": False, "hver": HUD3_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                "src_px": [int(a.shape[1]), int(a.shape[0])]}
        if uid == "H3_capture_bar":
            # 見本の青と赤の中身（濃い色で明るい画素）と、境の白い印を抜く = 中身はゲームが描く。枠の線（淡い水色）は残す
            h, w = a.shape[:2]
            r, g, b = a[..., 0], a[..., 1], a[..., 2]
            mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
            sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0.0)
            yy, xx = np.mgrid[0:h, 0:w]
            band = (yy > h * 0.34) & (yy < h * 0.66) & (xx > w * 0.055) & (xx < w * 0.945)
            fill = band & (a[..., 3] > 0.05) & (((sat > 0.55) & (mx > 0.30)) | ((mx > 0.85) & (xx > w * 0.555) & (xx < w * 0.615)))
            m8 = np.asarray(Image.fromarray((fill * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))) > 0
            m8 = m8 & band
            n_cut = int(m8.sum())
            a = a.copy()
            a[..., 3] = np.where(m8, 0.0, a[..., 3])
            ys, xs = np.nonzero(m8)
            meta["groove"] = [round(float(xs.min()) / w, 4), round(float(ys.min()) / h, 4), round(float(xs.max() + 1) / w, 4), round(float(ys.max() + 1) / h, 4)]
            notes.append("制圧の棒の見本の中身を抜いた: %d 画素・溝の箱（比）= %s" % (n_cut, meta["groove"]))
        if op == "mirror":
            a = a[:, ::-1].copy()
        if uid in ("H3_player_panel", "H3_ally_row", "H3_respawn_socket"):
            meta["sock"] = _h3_sock(a)                      # ひし形の受けの中心と半径（絵から測る）
        if uid == "H3_player_panel":
            meta["frame"] = _h3_frame(a)                    # 枠の線（左・上・右・下）の位置
        if op == "pp2":
            a, info = _h3_pp2(a, PP_SHIFT)
            meta["sock"] = info["sock"]
            notes.append("自分のパネルの写し %s: ひし形の受けを左へ %d 画素（中心 %.1f → %.1f・動かした画素 %d）" % (uid, PP_SHIFT, info["from_x"], info["sock"][0], info["moved"]))
        meta["box"] = _alpha_box(a)
        img = bleed(a)
        save_png(img, outp)
        meta["files"] = [{"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]
        rows.append(meta)
        n_new += 1
    lines = ["%s 部品 %d（作った %d・前と同じで書かなかった %d）= 枠・棒・輪・印 + 枠の下に敷く暗い板 + 得点の板の鏡の写し 2" % (HUD3_VER, len(rows), n_new, n_keep)] + notes
    return rows, lines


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
    a0 = to_f(Image.open(src))
    cut = None
    if uid in TRIM_IDS and TRIM_ON:
        a0, cp, cm = trim_halo(a0)
        cut = (round(cp, 3), round(cm, 3))
    a = crop_bbox(a0)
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
    if uid in TRIM_IDS:
        meta["gver"] = GVER + ("" if TRIM_ON else "-notrim")
        if cut:
            meta["cut_pct"], meta["cut_max"] = cut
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
        if uid in TRIM_IDS and TRIM_ON and not name.endswith("_Fill"):
            img = final_trim(img)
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
    art_moved = []
    for uid in sorted(src):
        isg = uid in GLASS
        if uid not in SPEC and not isg:
            if uid != "U00":
                unknown.append(uid)
            continue
        o = olds.get(uid)
        hs = sha(src[uid])[:16]
        names = glass_names(uid) if isg else out_names(uid)
        want_gv = (GVER if isg else (GVER + ("" if TRIM_ON else "-notrim"))) if (isg or uid in TRIM_IDS) else None
        gv_ok = (o or {}).get("gver") == want_gv
        if o and o.get("src_sha") == hs and old.get("ver") == VER and gv_ok and sorted(f["name"] for f in o["files"]) == sorted(names) \
                and all(os.path.exists(os.path.join(OUT, f["name"] + ".png")) and sha(os.path.join(OUT, f["name"] + ".png"))[:16] == f["sha"] for f in o["files"]):
            o["src"] = os.path.relpath(src[uid], ROOT).replace(os.sep, "/")
            parts.append(o)
            n_keep += 1
        else:
            parts.append(build_glass(uid, src[uid]) if isg else build_one(uid, src[uid]))
            n_new += 1
        if isg and GLASS[uid].get("sha") and GLASS[uid]["sha"] != hs:
            art_moved.append(uid)
    bg, bg_why = title_bg(olds, force)
    if bg:
        parts.append(bg)
    hud_rows, hud_lines = hud_match(olds, force)   # 🔴 試合中の HUD = クロスヘアと敵の印（Ric 2026-12-10）
    parts += hud_rows
    h5_rows, h5_lines = hud_v5(olds, force)      # 🔴 tune6 段 4a: 照準と印 v5
    parts += h5_rows
    h3_rows, h3_lines = hud3(olds, force)        # 🔴 tune6 段 4b: HUD の全刷新の部品
    parts += h3_rows
    hc_rows, hc_lines = hud_chibi(olds, force)   # 🔴 tune7: デフォルメの機体の画の受け口
    parts += hc_rows
    import xgear_ui_prep_h4 as H4                 # 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.18）= 別のファイル（大きい台本の書き換えを小さく）
    h4_rows, h4_lines = H4.hud4(olds, force, sys.modules[__name__])
    parts += h4_rows
    missing = sorted(u for u in list(SPEC) + list(GLASS) if u not in src)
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
    for ln in hud_lines:
        print("[UI-PREP] 試合中の HUD の部品: %s" % ln)
    for ln in h5_lines:
        print("[UI-PREP] 照準と印 v5 の部品: %s" % ln)
    for ln in h3_lines:
        print("[UI-PREP] HUD3 の部品: %s" % ln)
    for ln in hc_lines:
        print("[UI-PREP] デフォルメの機体の画: %s" % ln)
    for ln in h4_lines:
        print("[UI-PREP] HUD4 の部品: %s" % ln)
    for p in parts:
        if "cut_pct" in p:
            print("[UI-PREP] 薄い残りを切った %s: 芯から離れた画素 %.2f%%（不透明度の最大 %.3f）→ 不透明度 0%s" % (
                p["id"], p["cut_pct"], p["cut_max"], ("・芯 %d × %d（比 %.2f）→ %s" % (p["core_px"][0], p["core_px"][1], p["aspect"], " + ".join("%d × %d" % (f["w"], f["h"]) for f in p["files"]))) if "core_px" in p else ""))
    if art_moved:
        print("[UI-PREP] 🔴 ガラスの板の原本が測った時と違う: %s = 絵の中の物の位置（溝・窓・時計の板 = GLASS の feat / num）は前の絵で測った数のまま → CC が測り直す（板は描かれる）" % " ".join(art_moved))
    if write_gen_h(parts):
        print("[UI-PREP] 🔴 %s を書き直した = C++ をビルドし直す（部品の数が変わった）" % os.path.relpath(GEN_H, ROOT).replace(os.sep, "/"))
    else:
        print("[UI-PREP] 部品の数のヘッダは前と同じ（書かなかった）")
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
