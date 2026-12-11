# -*- coding: utf-8 -*-
# tune7 段 A（Ric 2026-12-11 17:21・docs/94 §2.14 の末尾）: 部品を整える道具 tools/ui/xgear_ui_prep.py の直し
#   ① 赤の版（hud3/parts_red/ = XGEAR_HUD3_<名前>_red.png）→ T_CC_H3_<名前>_red
#   ② 自分のパネルの写し T_CC_H3_player_panel2（+ _red）= ひし形の受けを左へ PP_SHIFT 画素 寄せた絵（原本は変えない・ゲームは 3 つに割って真ん中を伸ばす）
#   ③ デフォルメの機体の画の受け口（hud_chibi/XGEAR_HUD_chibi_<役>.png → T_CC_HC_<役>・試しの画 hud_chibi/_test/ → T_CC_HCT_<役>）= ひし形に切って入れる
#   ④ 生成のヘッダに: 受けの中心と半径・パネルの枠の線の位置・デフォルメの数
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"


def rep(s, a, b, n=1):
    a = a.replace("\n", NL)
    b = b.replace("\n", NL)
    assert s.count(a) == n, (a[:70], s.count(a))
    return s.replace(a, b)


# ---- ① 赤の版 + ② パネルの写し ----
s = rep(s, '''    for sub in ("parts", "backs"):
        d = os.path.join(HUD3_DIR, sub)''', '''    for sub in ("parts", "backs", "parts_red"):   # 🔴 tune7: parts_red/ = 自チームが赤の時の枠（名前の末尾 _red）
        d = os.path.join(HUD3_DIR, sub)''')
s = rep(s, '''                    want.append(("H3_" + nm + "_m", os.path.join(d, fn), "mirror"))      # 自チームが赤 = 左が赤・右が青（docs/100 §7.1 = 自チームはいつも左）
''', '''                    want.append(("H3_" + nm + "_m", os.path.join(d, fn), "mirror"))      # 自チームが赤 = 左が赤・右が青（docs/100 §7.1 = 自チームはいつも左）
                if nm in ("player_panel", "player_panel_red"):
                    want.append(("H3_player_panel2" + nm[len("player_panel"):], os.path.join(d, fn), "pp2"))   # 🔴 tune7: ひし形の受けを左へ寄せた写し
''')
s = rep(s, '''        if op == "mirror":
            a = a[:, ::-1].copy()
        meta["box"] = _alpha_box(a)
''', '''        if op == "mirror":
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
''')
s = rep(s, '''def hud3(olds, force):
    """HUD3 の部品（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""''', '''PP_SHIFT = 10   # 🔴 tune7（Ric「菱形三角部分自体ももっと左に寄せてよい」）: 自分のパネルのひし形の受けを左へ寄せる画素（絵の画素・変えたら content 25 とビルド）


def _h3_sock(a, thr=0.6):
    """ひし形の受け（枠の内側の、線の濃い所）の中心と外側の半径（|dx| + |dy| の半分の対角）。返り = [cx, cy, r]（絵の画素）"""
    al = a[..., 3]
    h, w = al.shape
    if w > h * 2:      # 横長の枠（自分のパネル・味方の行）= 受けは左の側・枠の線を避けた内側だけを見る
        rows = np.nonzero((al[:, int(w * 0.62)] > thr))[0]
        top = int(rows[rows < h // 2].max()) + 3
        bot = int(rows[rows > h // 2].min()) - 3
        cols = np.nonzero(al[(top + bot) // 2, :] > thr)[0]
        left = int(cols.min()) + 4
        sub = al[top:bot, left:int(w * 0.45)] > thr
        ys, xs = np.nonzero(sub)
        xs, ys = xs + left, ys + top
    else:              # 受けだけの絵（復帰の輪の上）
        ys, xs = np.nonzero(al > thr)
    cx, cy = (xs.min() + xs.max()) * 0.5, (ys.min() + ys.max()) * 0.5
    r = ((xs.max() - xs.min() + 1) + (ys.max() - ys.min() + 1)) * 0.25
    return [round(float(cx), 1), round(float(cy), 1), round(float(r), 1)]


def _h3_frame(a, thr=0.6):
    """横長の枠の線の位置（絵の画素）= [左, 上, 右, 下]。左右 = 高さの真ん中の行・上下 = 幅の 62 % の列"""
    al = a[..., 3]
    h, w = al.shape
    cols = np.nonzero(al[h // 2, :] > thr)[0]
    rows = np.nonzero(al[:, int(w * 0.62)] > thr)[0]
    up, dn = rows[rows < h // 2], rows[rows > h // 2]
    return [int(cols.min()), int(round(float(up.mean()))), int(cols.max()), int(round(float(dn.mean())))]


def _h3_pp2(a, shift):
    """自分のパネルの絵から、ひし形の受け（線 + にじみ）を抜いて左へ shift 画素 寄せた絵を作る。枠の線は動かさない"""
    cx, cy, r = _h3_sock(a)
    fl, ft, fr, fb = _h3_frame(a)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.abs(xx - cx) + np.abs(yy - cy)
    rows_ok = (yy >= ft + 4) & (yy <= fb - 3)                       # 枠の上下の線の行は触らない
    band = (d >= r - 22) & (d <= r + 12) & rows_ok & (xx >= fl + 8)   # 受けの線とにじみ
    # 抜いた所 = 受けの無い列（右の方）の同じ行の値で埋める（枠の内側の淡い光は行で決まる）
    ref = np.median(a[:, int(cx + r + 38):int(cx + r + 60), :], axis=1)          # (h, 4)
    base = a.copy()
    fill = np.repeat(ref[:, None, :], w, axis=1)
    base[band] = fill[band]
    dia = np.zeros_like(a)
    dia[band] = a[band]
    dia[band, 3] = np.maximum(0.0, dia[band, 3] - fill[band, 3])    # にじみの下の淡い光は二重に足さない
    moved = np.zeros_like(a)
    moved[:, :w - shift] = dia[:, shift:]
    take = moved[..., 3] > base[..., 3]
    out = base.copy()
    out[take] = moved[take]
    return out, {"sock": [round(cx - shift, 1), cy, r], "from_x": cx, "moved": int(take.sum())}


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
        what = "デフォルメの画" if pre == "HC" else "試しの画（受け口の確かめだけ）"
        lines.append("%s: 在る %d / 5（%s）%s" % (what, len(got), " ".join(got) if got else "なし", ("・無い役 = 今のひし形の印を出す: " + " ".join(lack)) if lack and pre == "HC" else ""))
    return rows, lines


def hud3(olds, force):
    """HUD3 の部品（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""''')
s = rep(s, '''    h3_rows, h3_lines = hud3(olds, force)        # 🔴 tune6 段 4b: HUD の全刷新の部品
    parts += h3_rows
''', '''    h3_rows, h3_lines = hud3(olds, force)        # 🔴 tune6 段 4b: HUD の全刷新の部品
    parts += h3_rows
    hc_rows, hc_lines = hud_chibi(olds, force)   # 🔴 tune7: デフォルメの機体の画の受け口
    parts += hc_rows
''')
s = rep(s, '''    for ln in h3_lines:
        print("[UI-PREP] HUD3 の部品: %s" % ln)
''', '''    for ln in h3_lines:
        print("[UI-PREP] HUD3 の部品: %s" % ln)
    for ln in hc_lines:
        print("[UI-PREP] デフォルメの機体の画: %s" % ln)
''')
# ---- ④ 生成のヘッダ ----
s = rep(s, '''    L.append("\\tinline constexpr float H3_CapGroove[4] = { %.4ff, %.4ff, %.4ff, %.4ff };" % tuple(gv))
''', '''    L.append("\\tinline constexpr float H3_CapGroove[4] = { %.4ff, %.4ff, %.4ff, %.4ff };" % tuple(gv))
    # 🔴 tune7: ひし形の受けの中心と外側の半径（絵の画素 cx, cy, r）・自分のパネルの枠の線（左・上・右・下）・デフォルメの画の数
    L.append("\\t// 🔴 tune7: ひし形の受け（絵の画素 = 中心 x, y・外側の半径）= 絵から測った数。PP = 自分のパネル / PP2 = 受けを左へ寄せた写し / AR = 味方の行 / RS = 復帰の輪の上の受け")
    for (nm, uid, dflt) in (("H3_PP_Sock", "H3_player_panel", [101.0, 97.0, 57.0]), ("H3_PP2_Sock", "H3_player_panel2", [91.0, 97.0, 57.0]),
                            ("H3_AR_Sock", "H3_ally_row", [67.0, 65.0, 35.5]), ("H3_RS_Sock", "H3_respawn_socket", [70.5, 69.0, 43.5])):
        L.append("\\tinline constexpr float %s[3] = { %.1ff, %.1ff, %.1ff };" % ((nm,) + tuple(h3.get(uid, {}).get("sock", dflt))))
    L.append("\\tinline constexpr float H3_PP_Frame[4] = { %d.f, %d.f, %d.f, %d.f };   // 自分のパネルの枠の線（絵の画素 = 左・上・右・下）" % tuple(h3.get("H3_player_panel", {}).get("frame", [26, 33, 368, 158])))
    L.append("\\tinline constexpr int H3_PP2_N = %d;   // 受けを左へ寄せた写しの数（青・赤）" % len([1 for u in ("H3_player_panel2", "H3_player_panel2_red") if u in h3]))
    hc = [p["id"] for p in parts if p.get("kind") == "hc"]
    L.append("\\tinline constexpr int HudChibi_N = %d, HudChibiTest_N = %d;   // デフォルメの機体の画（T_CC_HC_<役>）と試しの画（T_CC_HCT_<役>）の数" % (len([u for u in hc if u.startswith("HC_")]), len([u for u in hc if u.startswith("HCT_")])))
''')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("a1_prep ok")
