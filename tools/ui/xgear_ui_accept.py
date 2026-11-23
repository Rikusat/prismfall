# -*- coding: utf-8 -*-
"""xgear_ui_accept.py — UI の部品（docs/94）の受け入れ。UE なし・数秒。

  py -3 -X utf8 tools/ui/xgear_ui_accept.py            置かれた部品を全部確かめる + まだ無い ID の一覧
  py -3 -X utf8 tools/ui/xgear_ui_accept.py --selftest 陰性対照（わざと壊した絵が落ちるか）

置き場 = assets/ui/core_conquest/<群>/U<番号>_<名前>.png（docs/94 §0-6）
確かめる物（docs/94 §3）:
  名前  … ID が表に在る・群の置き場が合う
  大きさ … 正方形 1024（アイコン・紋章・印）/ 横長 1536×1024（枠）/ 縦長 1024×1536（U71）
  透過  … アルファが在る・四隅が透明。無いときは「黒の単色の背景か」を見る（黒なら CC が抜ける = ⚠）
  欠け  … 絵が画面の端に触れていない（余白 ≥ 2%）。枠（9 スライス）は端に触れてよい
  中抜き … 枠は中が空 = 絵の外接の箱の中で、外とつながらない（囲まれた）透明の面が箱の 25% 以上
           （P2 で改めた: 前の「画面の中央 30% 四方」は、細い枠（U53〜U55 = 高さが画面の 4 割）と
            真ん中の飾り（U53 の紋章の口）を「中が埋まっている」と数えた = 偽の ❌。囲まれた穴で測ると
            Ric の枠 7 枚 = 36〜66%（U53 = 左右の 2 つの穴と紋章の口で 36%）・中を塗りつぶした板 = 0・辺の欠けた枠 = 0）
           🔴 Pillow 12 は fromarray の画を読むだけにする = copy しないと塗りつぶしが黙って何もせず、透明の割合を数えていた（陰性対照 = 辺の欠けた枠）
  量    … 絵が小さすぎない（不透明の外接の箱が画面の 35% 以上）
  重さ  … ファイルの大きさと、使う大きさ（縮めた後）の見積もり
結果は表で出す。❌ が 1 つでも在れば終了コード 1。
"""
import argparse
import os
import re
import sys
import tempfile

from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASE = os.path.join(ROOT, "assets", "ui", "core_conquest")

SQ, WIDE, TALL, ANY = "sq", "wide", "tall", "any"
# ID → (群, 形, 枠か（中抜き・端に触れてよい）, 使う大きさ px（縮めた後の長い辺）, 物)
SPEC = {"U00": ("style", ANY, False, 0, "様式の見本")}
for i, n in zip(range(11, 16), ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]):
    SPEC["U%d" % i] = ("icon_role", SQ, False, 256, "紋章 " + n)
_SK = ["アサルト Q ブレードラッシュ", "アサルト E アーマーブレイク", "アサルト F ゲートインパクト",
       "ディフェンダー Q 結晶の壁", "ディフェンダー E 結晶の天蓋", "ディフェンダー F アンカーフィールド",
       "サポート Q リペアビーム", "サポート E スタンビーム", "サポート F リカバリーフィールド",
       "オペレーター Q リコンスキャン", "オペレーター E 追尾ドローン", "オペレーター F サテライトレイ",
       "ジャマー Q 影分身", "ジャマー E ジャミングパルス", "ジャマー F ミラージュ",
       "特性 追い風", "特性 守りの構え", "特性 自己修復", "特性 終盤の過負荷", "特性 薄い影"]
for i, n in zip(range(21, 41), _SK):
    SPEC["U%d" % i] = ("icon_skill", SQ, False, 256, n)
SPEC["U46"] = ("icon_skill", SQ, False, 256, "オペレーター 右クリック 飛行")
for i, n in zip(range(41, 46), ["麻痺", "減速", "封印", "破甲", "見られている（印）"]):   # U45 = Ric 2026-11-23 の追記（docs/94 §2.4）
    SPEC["U%d" % i] = ("icon_status", SQ, False, 128, "状態 " + n)
SPEC.update({
    "U51": ("frame", SQ, True, 256, "スキルの枠"),
    "U52": ("frame", WIDE, True, 1024, "自機の板の飾り"),
    "U53": ("frame", WIDE, True, 1024, "上の得点の板の飾り"),
    "U54": ("frame", WIDE, True, 512, "味方の一覧の札"),
    "U55": ("frame", WIDE, True, 1024, "警告の帯"),
    "U61": ("map", SQ, True, 512, "地図の枠"),
    "U62": ("map", SQ, False, 64, "コアの印"),
    "U63": ("map", SQ, False, 64, "サブ拠点の印"),
    "U64": ("map", SQ, False, 64, "自機の印"),
    "U65": ("map", SQ, False, 128, "撃破の印"),
    "U71": (("frame", "misc"), TALL, True, 1024, "ロール選択の札の枠"),   # Ric は frame/ に置いた（枠の 1 つ）= どちらでも通す
    "U72": ("misc", WIDE, False, 1024, "勝ちの帯"),
    "U73": ("misc", WIDE, False, 1024, "負けの帯"),
})
GROUPS = ["style", "icon_skill", "icon_role", "icon_status", "frame", "map", "misc"]
WANT = {SQ: (1024, 1024), WIDE: (1536, 1024), TALL: (1024, 1536)}
NAME_RE = re.compile(r"^(U\d\d)_[A-Za-z0-9_]+\.png$")


def check(path, group):
    """1 枚を確かめる → (ID, 物, 判定の印, 理由の並び, 数の辞書)"""
    fn = os.path.basename(path)
    m = NAME_RE.match(fn)
    if not m:
        return ("?", fn, "❌", ["名前が決まりの形でない（U<番号>_<英数字>.png）"], {})
    uid = m.group(1)
    if uid not in SPEC:
        return (uid, fn, "❌", ["この ID は docs/94 の表に無い"], {})
    g, shape, frame, use_px, what = SPEC[uid]
    bad, warn, num = [], [], {}
    gs = g if isinstance(g, tuple) else (g,)
    if group not in gs:
        bad.append("置き場が違う（%s → %s）" % (group, " か ".join(gs)))
    try:
        im = Image.open(path)
        im.load()
    except Exception as e:  # 壊れた絵
        return (uid, what, "❌", ["開けない: %s" % e], {})
    w, h = im.size
    num["寸法"] = "%d×%d" % (w, h)
    num["KB"] = os.path.getsize(path) // 1024
    if shape != ANY:
        ww, wh = WANT[shape]
        if abs(w / h - ww / wh) > 0.02:
            bad.append("形が違う（%d×%d・決まり %d×%d の比）" % (w, h, ww, wh))
        elif max(w, h) < max(ww, wh) * 0.5:
            bad.append("小さい（長い辺 %d < %d）" % (max(w, h), max(ww, wh) // 2))
        elif (w, h) != (ww, wh):
            warn.append("寸法が決まりと違う（比は合う = CC が縮める）")
    if uid == "U00":
        return (uid, what, "✅", [], num)
    rgba = np.asarray(im.convert("RGBA")).astype(np.float32)
    a = rgba[..., 3] / 255.0
    has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    cs = max(4, min(w, h) // 32)
    corners = [a[:cs, :cs], a[:cs, -cs:], a[-cs:, :cs], a[-cs:, -cs:]]
    corner_a = float(np.mean([c.mean() for c in corners]))
    num["隅の不透明"] = "%.2f" % corner_a
    if not has_alpha or float(a.min()) > 0.98:
        lum = rgba[..., :3].mean(axis=2) / 255.0
        cl = float(np.mean([lum[:cs, :cs].mean(), lum[:cs, -cs:].mean(), lum[-cs:, :cs].mean(), lum[-cs:, -cs:].mean()]))
        if cl < 0.03:
            warn.append("透過でない・背景は黒の単色（CC が抜ける）")
            a = np.clip((lum - 0.03) / 0.10, 0.0, 1.0)   # 以後の確かめは「黒を抜いた」形で
        else:
            bad.append("透過でない・背景が黒でもない（隅の明るさ %.2f）" % cl)
            return (uid, what, "❌", bad + warn, num)
    elif corner_a > 0.10 and not frame:
        bad.append("四隅が透明でない（%.2f）" % corner_a)
    solid = a > 0.08
    if not solid.any():
        return (uid, what, "❌", ["絵が無い（全部透明）"], num)
    ys, xs = np.where(solid)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    margin = min(x0, w - 1 - x1) / w, min(y0, h - 1 - y1) / h
    box = (x1 - x0 + 1) / w, (y1 - y0 + 1) / h
    num["余白"] = "%.1f%%" % (100 * min(margin))
    num["絵の箱"] = "%.0f%%×%.0f%%" % (100 * box[0], 100 * box[1])
    if not frame and min(margin) < 0.02:
        bad.append("絵が端に触れている = 欠けの疑い（余白 %.1f%%）" % (100 * min(margin)))
    if max(box) < 0.35:
        bad.append("絵が小さい（外接の箱 %.0f%%）" % (100 * max(box)))
    if frame:
        # 外接の箱の中で、箱の縁から透明の画素をたどって届かない透明の面 = 囲まれた穴（PIL の塗りつぶし = C の速さ）
        crop = solid[y0:y1 + 1, x0:x1 + 1]
        ch_, cw_ = crop.shape
        m = np.zeros((ch_ + 2, cw_ + 2), np.uint8)
        m[1:-1, 1:-1] = np.where(crop, 255, 0)
        mi = Image.fromarray(m, "L").copy()   # 🔴 Pillow 12 は fromarray の画を読むだけにする = copy しないと塗りつぶしが黙って何もしない（最初の版は透明の割合を数えていた）
        ImageDraw.floodfill(mi, (0, 0), 128)
        hole = float((np.asarray(mi)[1:-1, 1:-1] == 0).mean())
        num["囲まれた穴"] = "%.0f%%" % (100 * hole)
        if hole < 0.25:
            bad.append("枠の中が空でない（囲まれた穴 %.0f%% < 25%%）" % (100 * hole))
    # 字が入っていないかは機械で決めない = 人と CC が絵を見る（docs/94 §0-3）
    if use_px:
        num["使う大きさ"] = "%d px（約 %d KB・圧縮なしの RGBA）" % (use_px, use_px * use_px * (4 if shape == SQ else 3) // 1024)
    mark = "❌" if bad else ("⚠" if warn else "✅")
    return (uid, what, mark, bad + warn, num)


def scan(base):
    rows = []
    for g in GROUPS:
        d = os.path.join(base, g)
        if not os.path.isdir(d):
            rows.append(("-", g, "❌", ["群の置き場が無い: %s" % d], {}))
            continue
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                if not fn.lower().endswith(".png"):
                    rows.append(("?", fn, "❌", ["PNG でない（透過が持てない）"], {}))
                else:
                    rows.append(check(os.path.join(d, fn), g))
    return rows


def report(rows):
    have = {}
    for uid, what, mark, why, num in rows:
        have.setdefault(uid, []).append(mark)
        print("%s %s %s ｜ %s%s" % (mark, uid, what, "・".join("%s %s" % kv for kv in num.items()),
                                  (" ｜ " + " / ".join(why)) if why else ""))
    dup = [u for u, m in have.items() if len(m) > 1 and u not in ("?", "-")]
    for u in dup:
        print("❌ %s が 2 枚以上在る（1 つに絞る）" % u)
    missing = [u for u in SPEC if u not in have]
    nbad = sum(1 for r in rows if r[2] == "❌") + len(dup)
    print("[UI-ACCEPT] 置かれた %d 枚 ｜ ✅ %d ・ ⚠ %d ・ ❌ %d ｜ まだ無い %d / %d" % (
        len(rows), sum(1 for r in rows if r[2] == "✅"), sum(1 for r in rows if r[2] == "⚠"), nbad, len(missing), len(SPEC)))
    if missing:
        print("まだ無い ID: " + " ".join(sorted(missing)))
    return nbad


def selftest():
    """陰性対照: 良い絵 2 枚は通り、壊した絵 7 枚は名指しで落ちる。"""
    tmp = tempfile.mkdtemp(prefix="ui_accept_")
    for g in GROUPS:
        os.makedirs(os.path.join(tmp, g))

    def icon(size=(1024, 1024), pad=0.15, alpha=True, bg=(0, 0, 0)):
        w, h = size
        arr = np.zeros((h, w, 4), np.uint8)
        arr[..., :3] = bg
        arr[..., 3] = 0 if alpha else 255
        x0, x1, y0, y1 = int(w * pad), int(w * (1 - pad)), int(h * pad), int(h * (1 - pad))
        arr[y0:y1, x0:x1] = (120, 200, 255, 255)
        return arr

    def frame(size=(1536, 1024), hollow=True):
        w, h = size
        arr = np.zeros((h, w, 4), np.uint8)
        arr[..., :] = (90, 80, 200, 255)
        if hollow:
            t = int(min(w, h) * 0.08)
            arr[t:h - t, t:w - t] = 0
        return arr

    def save(arr, g, fn, mode="RGBA"):
        Image.fromarray(arr, "RGBA").convert(mode).save(os.path.join(tmp, g, fn))

    save(icon(), "icon_skill", "U21_skill_assault_q.png")                       # 良い
    save(frame(), "frame", "U52_player_panel.png")                              # 良い（枠）
    save(icon(alpha=False), "icon_skill", "U22_skill_assault_e.png", "RGB")     # 黒の背景 = ⚠
    save(icon(alpha=False, bg=(200, 200, 200)), "icon_skill", "U23_skill_assault_f.png", "RGB")  # 白の背景
    edge = icon(pad=0.15)
    edge[300:700, 0:400] = (120, 200, 255, 255)                                 # 左の端に触れる（四隅は透明のまま）
    save(edge, "icon_role", "U11_role_assault.png")
    save(icon(pad=0.40), "icon_role", "U12_role_defender.png")                  # 小さい
    save(icon(size=(1536, 1024)), "icon_status", "U41_status_stun.png")         # 形が違う
    save(icon(), "icon_role", "U24_skill_defender_q.png")                       # 置き場が違う
    filled = np.zeros((1024, 1536, 4), np.uint8)
    filled[300:720, 60:1476] = (90, 80, 200, 255)                               # 中を塗りつぶした板（外は透過・中抜きでない）
    save(filled, "frame", "U53_score_panel.png")
    gap = frame()
    gap[300:720, 1300:1536] = 0                                                  # 右の辺が欠けた枠（穴が外とつながる = 囲まれた穴 0・透明の割合は高い）
    save(gap, "frame", "U55_warning_open.png")
    tall = frame(size=(1024, 1536))
    save(tall, "frame", "U71_frame_rolecard.png")                               # 良い（U71 は frame/ でも通す）
    save(icon(), "icon_status", "U45_status_marked.png")                        # 良い（U45 = Ric の追記）
    save(icon(), "map", "U99_unknown.png")                                      # 表に無い ID
    save(icon(), "map", "core mark.png")                                        # 名前が形でない
    rows = scan(tmp)
    by = {}
    for uid, what, mark, why, num in rows:
        by.setdefault(uid, []).append((mark, " / ".join(why)))
    # 予想 = (印, 理由に入っているはずの言葉) = 別の理由で落ちたら通さない
    want = {"U21": ("✅", ""), "U52": ("✅", ""), "U22": ("⚠", "黒の単色"), "U23": ("❌", "背景が黒でもない"), "U11": ("❌", "端に触れている"),
            "U12": ("❌", "絵が小さい"), "U41": ("❌", "形が違う"), "U24": ("❌", "置き場が違う"), "U53": ("❌", "中が空でない"),
            "U99": ("❌", "表に無い"), "?": ("❌", "名前が決まりの形でない"), "U71": ("✅", ""), "U45": ("✅", ""),
            "U55": ("❌", "中が空でない")}   # 塗りつぶしが黙って効かないと、透明の割合（約 70%）で通ってしまう = その誤りの陰性対照
    ok = True
    for uid, (mk, word) in want.items():
        g = by.get(uid, [("(無い)", "")])[0]
        hit = g[0] == mk and word in g[1]
        ok &= hit
        print("%s 陰性対照 %s: 予想 %s → %s %s" % ("✅" if hit else "❌", uid, mk, g[0], g[1]))
    print("[UI-ACCEPT] selftest %s（%d 種）" % ("ALL PASS" if ok else "FAIL", len(want)))
    return 0 if ok else 1


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    return 1 if report(scan(args.base)) else 0


if __name__ == "__main__":
    sys.exit(main())
