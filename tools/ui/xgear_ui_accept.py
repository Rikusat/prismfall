# -*- coding: utf-8 -*-
"""xgear_ui_accept.py — UI の部品（docs/94）の受け入れ。UE なし・数秒。

  py -3 -X utf8 tools/ui/xgear_ui_accept.py            置かれた部品を全部確かめる + まだ無い ID の一覧
  py -3 -X utf8 tools/ui/xgear_ui_accept.py --selftest 陰性対照（わざと壊した絵が落ちるか）

置き場 = assets/ui/core_conquest/<群>/U<番号>_<名前>.png（docs/94 §0-6）
  🔴 Ric 2026-11-24: スキル U21〜U35 = icon_skill/ の直下 / 右クリック U46〜U50 = icon_skill/new_ability/（docs/94 の new/ は誤り）/ 特性 U36〜U40 = trait/ / スキルの枠 U51 = frame/U51_frame_skill_new.png
  🔴 Ric 2026-11-24: 古い枠（自機の板・得点の板・名札・警告の帯・ロール選択の札・決着の帯）と紋章は撤廃 = 表から外した（置き場に残っていれば「表に無い」で名指し）
確かめる物（docs/94 §3）:
  名前  … ID が表に在る・群の置き場が合う
  大きさ … 正方形 1024（アイコン・印・枠）
  透過  … アルファが在る・四隅が透明。無いときは「黒の単色の背景か」を見る（黒なら CC が抜ける = ⚠）
  欠け  … 絵が画面の端に触れていない（余白 ≥ 2%）。枠（9 スライス）は端に触れてよい
  中抜き … 枠は中が空 = 絵の外接の箱の中で、外とつながらない（囲まれた）透明の面が箱の 25% 以上
           （P2 で改めた: 前の「画面の中央 30% 四方」は、細い横長の枠（高さが画面の 4 割）と
            真ん中の飾り（得点の板の紋章の口）を「中が埋まっている」と数えた = 偽の ❌。囲まれた穴で測ると
            当時の Ric の枠 7 枚 = 36〜66%・中を塗りつぶした板 = 0・辺の欠けた枠 = 0。その枠は 2026-11-24 に撤廃）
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
_SK = ["アサルト Q ブレードラッシュ", "アサルト E アーマーブレイク", "アサルト F ゲートインパクト",
       "ディフェンダー Q 結晶の壁", "ディフェンダー E 結晶の天蓋", "ディフェンダー F アンカーフィールド",
       "サポート Q リペアビーム", "サポート E スタンビーム", "サポート F リカバリーフィールド",
       "オペレーター Q リコンスキャン", "オペレーター E 追尾ドローン", "オペレーター F サテライトレイ",
       "ジャマー Q 影分身", "ジャマー E ジャミングパルス", "ジャマー F ミラージュ"]
for i, n in zip(range(21, 36), _SK):
    SPEC["U%d" % i] = ("icon_skill", SQ, False, 256, n)
for i, n in zip(range(56, 59), ["アサルト E オーバードライブ", "サポート Q 回復の弾", "ディフェンダー F スローフィールド"]):   # 🔴 RI1（docs/94 §2.26・xgear.CCRi が入の時の絵）
    SPEC["U%d" % i] = ("icon_skill", SQ, False, 256, n)
for i, n in zip(range(36, 41), ["アサルトの特性 追い風", "ディフェンダーの特性 守りの構え", "サポートの特性 自己修復", "オペレーターの特性 終盤の過負荷", "ジャマーの特性 薄い影"]):
    SPEC["U%d" % i] = ("trait", SQ, False, 256, n)
# 右クリック（docs/94 §2.10）= 役の印も兼ねる（Ric 2026-11-24: 役の印は当面その役の右クリックの絵）
for i, n in zip(range(46, 51), ["オペレーター 右クリック 飛行", "アサルト 右クリック スコープ", "ディフェンダー 右クリック バリア",
                                "サポート 右クリック マジックディメンション（追い風の道）", "ジャマー 右クリック 透明化"]):
    SPEC["U%d" % i] = ("icon_skill/new_ability", SQ, False, 256, n)
for i, n in zip(range(41, 46), ["麻痺", "減速", "封印", "破甲", "見られている（印）"]):   # U45 = Ric 2026-11-23 の追記（docs/94 §2.4）
    SPEC["U%d" % i] = ("icon_status", SQ, False, 128, "状態 " + n)
SPEC.update({
    "U51": ("frame", SQ, True, 256, "スキルの枠（案 C）"),
    "U61": ("map", SQ, True, 512, "地図の枠"),
    "U62": ("map", SQ, False, 64, "コアの印"),
    "U63": ("map", SQ, False, 64, "サブ拠点の印"),
    "U64": ("map", SQ, False, 64, "自機の印"),
    "U65": ("map", SQ, False, 128, "撃破の印"),
})
# 🔴 ガラスの板（Ric 2026-11-25・docs/94 §2.8 の追記 2・置き場 frame/new_frame/）。GPT Image の画の形 = 3:2（細長い板は真ん中に 1 本）か 1:1。
#    U51 は frame/ と frame/new_frame/ の両方に同じ絵が在る（Ric の置き場のまとめ = new_frame が今の物）= 同じバイトなら 2 枚でも通す
#    U72・U73 = 生き返った ID（前の絵 misc/ は 2026-11-25 に消した）。部品の「はみ出しと要らない光」は別の道具 = tools/ui/xgear_ui_bleed.py --parts
GLASS_IDS = {"U81": (WIDE, "得点の帯 + 時計（ガラス）"), "U83": (WIDE, "コアの見出し（ガラス）"), "U84": (WIDE, "制圧の棒（ガラス・A 版）"), "U85": (WIDE, "味方の一覧の 1 行（ガラス）"),
             "U86": (WIDE, "自機の板（ガラス）"), "U87": (SQ, "地図の八角（ガラス）"), "U88": (SQ, "キーの小札（ガラス）"), "U89": (SQ, "右の円（ガラス）"),
             "U72": (WIDE, "決着の帯・勝ち（ガラス）"), "U73": (WIDE, "決着の帯・負け（ガラス）")}
for _u, (_sh, _nm) in GLASS_IDS.items():
    SPEC[_u] = ("frame/new_frame", _sh, _u == "U89", 0, _nm)
SPEC["U51"] = (("frame", "frame/new_frame"), SQ, True, 256, "スキルの枠（案 C）")
GLASS_MARGIN = 0.005   # ガラスの板 = 端までの余白の下限（光の翼の U72 は 0.65% = 3:2 の画いっぱいに描かれる）
GLASS_SMALL = 0.25     # キーの小札 U88 は画の 37% 四方 = 「絵が小さい」の下限をガラスの板だけ下げる
GROUPS = ["style", "icon_skill", "icon_skill/new_ability", "trait", "icon_status", "frame", "frame/new_frame", "map", "misc"]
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
        return (uid, fn, "❌", ["この ID は受け入れの表に無い（docs/94 の表から Ric 2026-11-24 の撤廃を除いた物）= UE に入れない・撤廃した部品なら置き場から外す"], {})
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
    glass = uid in GLASS_IDS
    if not frame and min(margin) < (GLASS_MARGIN if glass else 0.02):
        bad.append("絵が端に触れている = 欠けの疑い（余白 %.1f%%）" % (100 * min(margin)))
    if max(box) < (GLASS_SMALL if glass else 0.35):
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
                if g == "style" and not NAME_RE.match(fn):
                    print("（参照用 = 確かめない）style/%s" % fn)   # Ric の置き場の表（UI_placement_sheet.png）= 部品ではない
                    continue
                if not fn.lower().endswith(".png"):
                    rows.append(("?", fn, "❌", ["PNG でない（透過が持てない）"], {}))
                else:
                    rows.append(check(os.path.join(d, fn), g))
    return rows


def same_bytes(uid, base=None):
    """同じ ID の絵が 2 枚在るとき、全部が同じバイトか（U51 = frame/ と frame/new_frame/ の写し）"""
    import hashlib
    hs = set()
    for g in GROUPS:
        d = os.path.join(base or BASE, g)
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.startswith(uid + "_") and fn.lower().endswith(".png"):
                    hs.add(hashlib.sha256(open(os.path.join(d, fn), "rb").read()).hexdigest())
    return len(hs) == 1


def report(rows):
    have = {}
    for uid, what, mark, why, num in rows:
        have.setdefault(uid, []).append(mark)
        print("%s %s %s ｜ %s%s" % (mark, uid, what, "・".join("%s %s" % kv for kv in num.items()),
                                  (" ｜ " + " / ".join(why)) if why else ""))
    dup = [u for u, m in have.items() if len(m) > 1 and u not in ("?", "-") and not same_bytes(u)]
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
    """陰性対照（2026-11-24 に組み直し = 撤廃した ID を使わない）: 良い絵は通り、壊した絵は名指しで落ちる。
    枠の良し悪しは 2 つの ID（U51・U61）しか無いので、2 回に分けて確かめる（1 回目 = 良い枠 / 2 回目 = 中を塗った枠・辺の欠けた枠）。"""
    ok1 = _selftest_pass(1)
    ok2 = _selftest_pass(2)
    ok = ok1 and ok2
    print("[UI-ACCEPT] selftest %s" % ("ALL PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _selftest_pass(n):
    tmp = tempfile.mkdtemp(prefix="ui_accept_%d_" % n)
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

    def frame(size=(1024, 1024), hollow=True):
        w, h = size
        arr = np.zeros((h, w, 4), np.uint8)
        arr[..., :] = (90, 80, 200, 255)
        if hollow:
            t = int(min(w, h) * 0.08)
            arr[t:h - t, t:w - t] = 0
        return arr

    def save(arr, g, fn, mode="RGBA"):
        Image.fromarray(arr, "RGBA").convert(mode).save(os.path.join(tmp, g, fn))

    if n == 1:
        save(icon(), "icon_skill", "U21_skill_assault_q.png")                       # 良い
        save(frame(), "frame", "U51_frame_skill_new.png")                           # 良い（枠・frame/ の新しい名前）
        save(frame(), "map", "U61_map_frame.png")                                   # 良い（枠）
        save(icon(), "icon_skill/new_ability", "U46_rmb_operator_flight.png")       # 良い（右クリック = new_ability/）
        save(icon(), "trait", "U36_trait_assault.png")                              # 良い（特性 = trait/）
        save(icon(alpha=False), "icon_skill", "U22_skill_assault_e.png", "RGB")     # 黒の背景 = ⚠
        save(icon(alpha=False, bg=(200, 200, 200)), "icon_skill", "U23_skill_assault_f.png", "RGB")  # 白の背景
        edge = icon(pad=0.15)
        edge[300:700, 0:400] = (120, 200, 255, 255)                                 # 左の端に触れる（四隅は透明のまま）
        save(edge, "trait", "U37_trait_defender.png")
        save(icon(pad=0.40), "trait", "U38_trait_support.png")                      # 小さい
        save(icon(size=(1536, 1024)), "icon_status", "U41_status_stun.png")         # 形が違う
        save(icon(), "trait", "U24_skill_defender_q.png")                           # 置き場が違う（スキルを trait/ に）
        save(icon(), "icon_skill", "U47_rmb_assault_scope.png")                     # 置き場が違う（右クリックを icon_skill/ の直下に）
        save(icon(), "icon_status", "U45_status_marked.png")                        # 良い（U45 = Ric の追記）
        save(icon(), "map", "U99_unknown.png")                                      # 表に無い ID
        save(icon(), "misc", "U98_misc_old.png")                                    # 表に無い ID（表から外れた部品が置き場に残った形）
        save(icon(), "map", "core mark.png")                                        # 名前が形でない
        want = {"U21": ("✅", ""), "U51": ("✅", ""), "U61": ("✅", ""), "U46": ("✅", ""), "U36": ("✅", ""),
                "U22": ("⚠", "黒の単色"), "U23": ("❌", "背景が黒でもない"), "U37": ("❌", "端に触れている"),
                "U38": ("❌", "絵が小さい"), "U41": ("❌", "形が違う"), "U24": ("❌", "置き場が違う"), "U47": ("❌", "置き場が違う"),
                "U99": ("❌", "表に無い"), "U98": ("❌", "表に無い"), "?": ("❌", "名前が決まりの形でない"), "U45": ("✅", "")}
    else:
        filled = np.zeros((1024, 1024, 4), np.uint8)
        filled[150:874, 60:964] = (90, 80, 200, 255)                                # 中を塗りつぶした板（外は透過・中抜きでない）
        save(filled, "frame", "U51_frame_filled.png")
        gap = frame()
        gap[300:720, 900:1024] = 0                                                   # 右の辺が欠けた枠（穴が外とつながる = 囲まれた穴 0・透明の割合は高い）
        save(gap, "map", "U61_map_open.png")
        want = {"U51": ("❌", "中が空でない"),
                "U61": ("❌", "中が空でない")}   # 塗りつぶしが黙って効かないと、透明の割合（約 70%）で通ってしまう = その誤りの陰性対照
    rows = scan(tmp)
    by = {}
    for uid, what, mark, why, num in rows:
        by.setdefault(uid, []).append((mark, " / ".join(why)))
    # 予想 = (印, 理由に入っているはずの言葉) = 別の理由で落ちたら通さない
    ok = True
    for uid, (mk, word) in want.items():
        g = by.get(uid, [("(無い)", "")])[0]
        hit = g[0] == mk and word in g[1]
        ok &= hit
        print("%s 陰性対照 %d-%s: 予想 %s → %s %s" % ("✅" if hit else "❌", n, uid, mk, g[0], g[1]))
    print("[UI-ACCEPT] selftest の %d 回目 %s（%d 種）" % (n, "PASS" if ok else "FAIL", len(want)))
    return ok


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
