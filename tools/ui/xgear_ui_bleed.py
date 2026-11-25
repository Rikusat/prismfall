# -*- coding: utf-8 -*-
"""xgear_ui_bleed.py — UI の部品の「はみ出しと要らない光」の監査（Ric 2026-11-25・docs/94 §2.8 の追記 2 の決まり 4）。画素で測る（ログでなく）。

  py -3 -X utf8 tools/ui/xgear_ui_bleed.py --parts              部品の段（UE なし・数秒）= _game/ の生成物を測る
  py -3 -X utf8 tools/ui/xgear_ui_bleed.py --parts --selftest   部品の段の陰性対照（薄いにじみを焼いた板・芯の外へ出たぼかし・芯の無い板）
  py -3 -X utf8 tools/ui/xgear_ui_bleed.py --screen <dir>       画面の段 = 時間を止めた同じランの枚（xgear.CCShotPair 7 = au_*.png）+ ログの [CC-HUD-RECT] を読む
  py -3 -X utf8 tools/ui/xgear_ui_bleed.py --sim <png>          部品を試合の大きさで並べた見本（道具の中の描き方 = UE の箱の描き方の写し）

「決めた形」= 部品の芯（不透明度 ≥ 0.5）+ 2 画素。🔴 テクスチャのアルファ全体から作らない（絵に焼かれたにじみが作りで必ず通る）。
  部品の段: ① 芯の外（+2 画素より外）に不透明度が残っていない（0 でない画素の数・最大）② ぼかしの形（角の丸い四角）が芯の内に収まる ③ 証人 = 芯の画素が在る
  画面の段: 部品の群ごとに「全部を描いた枚 − その群を隠した枚」= その群が実際に画面へ描いた画素。決めた形の外に在る差の画素を数える。
            証人 = 決めた形の内に差の画素が在る（描かれていない 0 を通さない）・床 = HUD なしの 2 枚の差
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
GAME = os.path.join(ROOT, "assets", "ui", "core_conquest", "_game")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgear_ui_prep as prep  # noqa: E402  部品の表（GLASS = 端・光の点・ぼかしの形の数）

CORE = 0.5     # 芯 = 不透明度がこの値以上
GROW = 2       # 決めた形 = 芯 + この画素
DIFF = 10      # 画面の段: 差と数える大きさ（0〜255・最大の色の差）


def load(name, base=GAME):
    return np.asarray(Image.open(os.path.join(base, name + ".png")).convert("RGBA")).astype(np.float32) / 255.0


def manifest(base=GAME):
    return {p["id"]: p for p in json.load(open(os.path.join(base, "parts.json"), encoding="utf-8"))["parts"]}


def resize(a, w, h):
    """乗算済みで大きさを変える（道具の中の描き方 = 双線形）"""
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    ch = [np.asarray(Image.fromarray((pm[..., c] * 65535).astype(np.uint16)).resize((w, h), Image.BILINEAR)).astype(np.float32) / 65535.0 for c in range(4)]
    r = np.stack(ch, -1)
    al = r[..., 3:4]
    r[..., :3] = np.where(al > 1e-4, r[..., :3] / np.maximum(al, 1e-4), 0)
    return np.clip(r, 0, 1)


def render_part(uid, W, H, man=None, base=GAME):
    """部品を「芯の箱 = W × H 画素」で描いた絵（RGBA）と、絵の中の芯の箱の左上（ox, oy）を返す。UE の描き方（XGearCCHUDLook.cpp の LPart / LPart5）の写し"""
    man = man or manifest(base)
    p = man[uid]
    if p["kind"] == "glass5":
        th = p["tex"][1]
        K = H / float(th - 2)
        Wp, Hp = W + 2 * K, H + 2 * K
        halves = []
        for side, cap, spot in (("L", p["cap_px"][0], p["spot_px"][0]), ("R", p["cap_px"][1], p["spot_px"][1])):
            t = load("T_CC_%s_%s" % (uid, side), base)
            if side == "R":
                t = t[:, ::-1]
            tw = t.shape[1]
            hw = Wp / 2.0
            capw, spotw = cap * K, spot * K
            mid = max(1.0, hw - capw - spotw)
            segs = [resize(t[:, :cap], capw, Hp), resize(t[:, cap:tw - spot], mid, Hp), resize(t[:, tw - spot:], spotw, Hp)]
            row = np.concatenate(segs, axis=1)
            halves.append(row if side == "L" else row[:, ::-1])
        img = np.concatenate(halves, axis=1)
        return img, K, K
    t = load("T_CC_%s" % uid, base)
    tw, th = p["tex"]
    b = p["box_px"]
    sx, sy = W / float(b[2] - b[0]), H / float(b[3] - b[1])
    img = resize(t, tw * sx, th * sy)
    return img, b[0] * sx, b[1] * sy


def core_thr(uid, man=None):
    """部品の芯のしきい（光の翼・破片を持つ U72・U73 = 0.2・ほか 0.5）= prep と同じ数"""
    return prep.GLASS.get(uid, {}).get("core", CORE)


def core_mask(img, grow=GROW, thr=CORE):
    m = Image.fromarray(np.where(np.clip(img[..., 3] * 255.0 + 0.5, 0, 255).astype(np.uint8) >= int(round(thr * 255)), 255, 0).astype(np.uint8), "L")
    core = np.asarray(m) > 0
    shape = np.asarray(m.filter(ImageFilter.MaxFilter(grow * 2 + 1))) > 0 if grow > 0 else core
    return core, shape


# 試合の大きさ（1600 × 900 の画面での芯の箱の幅・高さ）= XGearCCHUDLook.cpp の置き方と同じ数（変えたら両方）
def layout_sizes(Wd=1600.0, Hd=900.0):
    A = {u: man_aspect(u) for u in prep.GLASS}
    return {
        "U81": (Wd * 0.340, Wd * 0.340 / A["U81"]), "U83": (Wd * 0.190, Hd * 0.040), "U84": (Wd * 0.310, Hd * 0.033),
        "U85": (Wd * 0.120, Hd * 0.048), "U86": (Wd * 0.275, Wd * 0.275 / A["U86"]), "U87": (Wd * 0.169, Wd * 0.169),
        "U88": (Hd * 0.026 * A["U88"], Hd * 0.026), "U89": (Hd * 0.080, Hd * 0.080), "U72": (Wd * 0.42, Wd * 0.42 / A["U72"]), "U73": (Wd * 0.36, Wd * 0.36 / A["U73"]),   # 試合の決着の帯（リザルトの題 = 0.34 / 0.29 W = 同じ比で小さい）
    }


_MAN = None


def man_aspect(uid):
    global _MAN
    _MAN = _MAN or manifest()
    return _MAN[uid]["aspect"] if uid in _MAN else 1.0


def blur_rects(uid, W, H):
    """ぼかしの形（芯の箱の中の画素の四角）の一覧 = C++ と同じ数（GLASS の feat / num）"""
    g = prep.GLASS[uid]
    out = []
    for k in ("BlurA", "BlurB"):
        if k in g.get("feat", {}):
            x0, y0, x1, y1 = g["feat"][k]
            out.append((x0 * W, y0 * H, x1 * W, y1 * H))
    n = g.get("num", {})
    if "BlurIn" in n:
        ins = n["BlurIn"] * man_aspect(uid) * H     # 端からの入り = 芯の幅の比 × 元の比 × 描く高さ（端は伸びない）
        out.append((ins, n["BlurY0"] * H, W - ins, n["BlurY1"] * H))
    return out


def audit_parts(base=GAME, sizes=None, quiet=False, blur_of=blur_rects):
    """部品の段。返り = (行の一覧, ❌ の数)"""
    man = manifest(base)
    sizes = sizes or layout_sizes()
    rows, nbad = [], 0
    ids = [u for u in sorted(prep.GLASS) if u in man] + [u for u in prep.TRIM_IDS if u in man]
    for uid in ids:
        p = man[uid]
        bad = []
        # ① 生成物そのもの: 芯 + 2 画素の外に不透明度が残っていないか
        out_n, out_max, core_n = 0, 0.0, 0
        for f in p["files"]:
            t = load(f["name"], base)
            core, shape = core_mask(t, GROW, core_thr(uid))
            rest = (t[..., 3] > 0) & ~shape
            out_n += int(rest.sum())
            out_max = max(out_max, float(t[..., 3][rest].max()) if rest.any() else 0.0)
            core_n += int(core.sum())
        if core_n == 0:
            bad.append("芯が無い（描く物が無い = 証人 0）")
        if out_n > 0:
            bad.append("芯の外に不透明度が残る %d 画素（最大 %.3f）" % (out_n, out_max))
        # ② ぼかしの形 ⊆ 芯（試合の大きさで描いて測る）
        blur_out = 0
        nblur = 0
        if uid in prep.GLASS and uid in sizes and core_n > 0:
            W, H = sizes[uid]
            img, ox, oy = render_part(uid, W, H, man, base)
            core, _ = core_mask(img, 0, core_thr(uid))
            for (x0, y0, x1, y1) in blur_of(uid, W, H):
                nblur += 1
                bm = np.zeros(core.shape, bool)
                bm[int(np.floor(oy + y0)):int(np.ceil(oy + y1)), int(np.floor(ox + x0)):int(np.ceil(ox + x1))] = True
                blur_out += int((bm & ~core).sum())
            if blur_out > 0:
                bad.append("ぼかしの形が芯の外へ %d 画素" % blur_out)
        mark = "❌" if bad else "✅"
        nbad += 1 if bad else 0
        rows.append((uid, mark, core_n, out_n, out_max, nblur, blur_out, bad))
        if not quiet:
            print("%s %s ｜ 芯 %d 画素（証人）・芯 + %d 画素の外の残り %d 画素（最大 %.3f）・ぼかしの形 %d つ・芯の外へ %d 画素%s"
                  % (mark, uid, core_n, GROW, out_n, out_max, nblur, blur_out, (" ｜ " + " / ".join(bad)) if bad else ""))
    if not quiet:
        print("[UI-BLEED] 部品の段: %d 部品 ｜ ✅ %d ・ ❌ %d" % (len(rows), len(rows) - nbad, nbad))
    if not rows:
        print("[UI-BLEED] ❌ 部品が 1 つも無い（0 件を通さない）")
        return rows, 1
    return rows, nbad


def selftest_parts():
    """陰性対照: ① 薄いにじみを焼いた板 ② 芯の外へ出るぼかしの形 ③ 芯の無い板（全部が薄い）→ それぞれ名指しで落ちる。良い生成物（今の _game）は通る"""
    import shutil
    import tempfile
    ok = True
    rows, nb = audit_parts(quiet=True)
    good = nb == 0 and len(rows) > 0
    print("%s 陽性の基準: 今の生成物 %d 部品 = ❌ %d" % ("✅" if good else "❌", len(rows), nb))
    ok &= good
    tmp = tempfile.mkdtemp(prefix="ui_bleed_")
    for fn in os.listdir(GAME):
        shutil.copy(os.path.join(GAME, fn), os.path.join(tmp, fn))
    # ① U88 に薄いにじみ（不透明度 0.06）を芯の 6 画素外まで焼く
    t = load("T_CC_U88", tmp)
    core = Image.fromarray(np.where(t[..., 3] >= CORE, 255, 0).astype(np.uint8), "L")
    halo = (np.asarray(core.filter(ImageFilter.MaxFilter(13))) > 0) & ~(np.asarray(core) > 0)
    t[..., 3] = np.where(halo & (t[..., 3] < 0.06), 0.06, t[..., 3])
    t[..., :3] = np.where(halo[..., None], 1.0, t[..., :3])
    Image.fromarray((t * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(tmp, "T_CC_U88.png"))
    # ③ U89 の不透明度を全部 0.3 倍（芯が無くなる）
    t = load("T_CC_U89", tmp)
    t[..., 3] *= 0.3
    Image.fromarray((t * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(tmp, "T_CC_U89.png"))
    # ② U83 のぼかしの形を板いっぱい（尖った端の外へ出る）
    def bad_blur(uid, W, H):
        return [(0.0, 0.0, W, H)] if uid == "U83" else blur_rects(uid, W, H)
    rows, _ = audit_parts(base=tmp, quiet=True, blur_of=bad_blur)
    by = {r[0]: r for r in rows}
    for uid, word in (("U88", "芯の外に不透明度が残る"), ("U83", "ぼかしの形が芯の外へ"), ("U89", "芯が無い")):
        r = by.get(uid)
        hit = bool(r) and r[1] == "❌" and any(word in b for b in r[7])
        ok &= hit
        print("%s 陰性対照 %s: 予想 ❌「%s」→ %s %s" % ("✅" if hit else "❌", uid, word, r[1] if r else "(無い)", " / ".join(r[7]) if r else ""))
    others = [r for r in rows if r[0] not in ("U88", "U83", "U89") and r[1] == "❌"]
    hit = not others
    ok &= hit
    print("%s 陰性対照の巻き込み: 壊していない部品の ❌ = %d" % ("✅" if hit else "❌", len(others)))
    print("[UI-BLEED] selftest（部品の段）%s" % ("ALL PASS" if ok else "FAIL"))
    return 0 if ok else 1


def sim(path, bg=(205, 175, 210)):
    """部品を試合の大きさで並べた見本（明るい地と暗い地）"""
    sizes = layout_sizes()
    ids = [u for u in ("U81", "U83", "U84", "U85", "U86", "U87", "U88", "U89", "U72", "U73") if u in manifest()]
    tiles = []
    for uid in ids:
        W, H = sizes[uid]
        img, ox, oy = render_part(uid, W, H)
        for k in (1, 3):
            im = Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA")
            if k != 1:
                im = im.resize((im.width * k, im.height * k), Image.NEAREST)
            tiles.append((uid, k, im))
    Wc = 1700
    y, rowsy = 10, []
    for uid, k, im in tiles:
        rowsy.append(y)
        y += im.height + 14
    sheet = Image.new("RGBA", (Wc, y + 10), bg + (255,))
    ImageDraw.Draw(sheet).rectangle([Wc // 2, 0, Wc, y + 10], fill=(22, 24, 44, 255))
    for (uid, k, im), yy in zip(tiles, rowsy):
        if im.width > Wc // 2 - 20:
            im = im.crop((0, 0, Wc // 2 - 20, im.height))
        sheet.alpha_composite(im, (10, yy))
        sheet.alpha_composite(im, (Wc // 2 + 10, yy))
    sheet.convert("RGB").save(path, quality=92)
    print(path, sheet.size)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--screen", default="")
    ap.add_argument("--sim", default="")
    ap.add_argument("--expect-bad", default="")
    ap.add_argument("--per-moment", action="store_true", help="画面の段: 試合の中の瞬間も 1 枚ずつ判定（1 枚の画面の決まりの陰性対照）")
    a = ap.parse_args()
    if a.sim:
        sim(a.sim)
        return 0
    if a.parts:
        if a.selftest:
            return selftest_parts()
        return 1 if audit_parts()[1] else 0
    if a.screen:
        import xgear_ui_bleed_screen as scr
        return scr.run(a.screen, a.selftest, a.expect_bad or None, a.per_moment)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
