# -*- coding: utf-8 -*-
# tune6 段 4（Ric 2026-12-11・docs/94 §2.12〜§2.14）: 部品をゲーム用へ写す道具 tools/ui/xgear_ui_prep.py に 2 つの群を足す。
#   ① 照準と印 v5（assets/ui/core_conquest/hud_match_v5/parts = v2 と同じ名前・別の置き場）→ T_CC_H5X_ / H5M_ / H5B_（v2 の T_CC_HX_ / HM_ / HB_ は残す = 口で前へ戻せる）
#      照準 = 256 × 256・狙う点 = 画の中心 (128,128) = 位置を合わせ直さない（そのまま写す）。印と棒 = v2 と同じ置き方。
#   ② HUD3 の部品（assets/ui/core_conquest/hud3/parts 29 + backs 11）→ T_CC_H3_<名前>（縮めない）。
#      制圧の棒 = 見本の青と赤の中身を抜く（中身はゲームが描く）/ 得点の板 = 左右の鏡の写しも作る（自チーム赤の時 = 左が赤）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")

FN = '''

# ════ 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.12〜§2.14）: 照準と印 v5・HUD の全刷新の部品（HUD3）════
#   v5 = assets/ui/core_conquest/hud_match_v5/parts/（v2 と同じ名前 = 別の置き場）→ T_CC_H5X_<色>_<役>（照準）・T_CC_H5M_<色>_<役>（ひし形の印）・T_CC_H5B_<色>（体力の棒）
#        🔴 照準は 256 × 256・狙う点 = 画の中心 = 置き直さない（v2 の「狙いの中心を測って板へ置き直す」は使わない = 前の画は大きさがばらばらだった）
#   HUD3 = assets/ui/core_conquest/hud3/parts・backs → T_CC_H3_<名前>（枠・棒・輪・印）。縮めない（幅 1600〜1920 の画面でほぼ等倍）
HUD5_DIR = os.path.join(BASE, "hud_match_v5", "parts")
HUD5_VER = "v5a"
HUD3_DIR = os.path.join(BASE, "hud3")
HUD3_VER = "h3b"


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


def hud3(olds, force):
    """HUD3 の部品（在れば）。返り = parts.json の行の一覧・印字する行の一覧"""
    if not os.path.isdir(os.path.join(HUD3_DIR, "parts")):
        return [], ["無い（assets/ui/core_conquest/hud3/parts/）= 前の HUD のまま"]
    want = []
    for sub in ("parts", "backs"):
        d = os.path.join(HUD3_DIR, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.startswith("XGEAR_HUD3_") and fn.lower().endswith(".png"):
                nm = fn[len("XGEAR_HUD3_"):-4]
                want.append(("H3_" + nm, os.path.join(d, fn), ""))
                if nm in ("score_plate", "score_plate_back"):
                    want.append(("H3_" + nm + "_m", os.path.join(d, fn), "mirror"))      # 自チームが赤 = 左が赤・右が青（docs/100 §7.1 = 自チームはいつも左）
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
        meta["box"] = _alpha_box(a)
        img = bleed(a)
        save_png(img, outp)
        meta["files"] = [{"name": name, "w": int(img.shape[1]), "h": int(img.shape[0]), "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]
        rows.append(meta)
        n_new += 1
    lines = ["%s 部品 %d（作った %d・前と同じで書かなかった %d）= 枠・棒・輪・印 + 枠の下に敷く暗い板 + 得点の板の鏡の写し 2" % (HUD3_VER, len(rows), n_new, n_keep)] + notes
    return rows, lines
'''


def main():
    s = io.open(P, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"

    def rep(a, b, cnt=1):
        nonlocal s
        a, b = a.replace("\n", nl), b.replace("\n", nl)
        assert s.count(a) == cnt, (s.count(a), a[:70])
        s = s.replace(a, b)
    assert "def hud_v5" not in s
    rep("\n\ndef hole_fill(a, thr=0.35, grow=6, info=None):", FN + "\n\ndef hole_fill(a, thr=0.35, grow=6, info=None):")
    rep("    parts += hud_rows\n", "    parts += hud_rows\n    h5_rows, h5_lines = hud_v5(olds, force)      # 🔴 tune6 段 4a: 照準と印 v5\n    parts += h5_rows\n"
        "    h3_rows, h3_lines = hud3(olds, force)        # 🔴 tune6 段 4b: HUD の全刷新の部品\n    parts += h3_rows\n")
    # 生成ヘッダ: v5 の印と棒の箱・HUD3 の数と制圧の棒の溝
    rep('    L += ["}", ""]\n', '''    h5 = {p["id"]: p for p in parts if str(p.get("kind", "")).startswith("h5")}
    L.append("\\t// 🔴 tune6 段 4a: 照準と印 v5（hud_match_v5）= ひし形の印と体力の棒の箱（並びは上と同じ）。照準は 256 四方の真ん中が狙う点 = 箱は使わない")
    L.append("\\tinline constexpr int Hud5_N = %d;" % len(h5))
    rows5 = []
    for tm in HUD_TEAMS:
        rows5.append("{ " + ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5M_%s_%s" % (tm, r), {}).get("box", [0, 0, 0, 0])) + " }" for r in HUD_ROLES) + " }")
    L.append("\\tinline constexpr float H5M_Box[2][5][4] = { %s };" % ", ".join(rows5))
    L.append("\\tinline constexpr float H5B_Box[2][4] = { %s };" % ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5B_%s" % tm, {}).get("box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    L.append("\\tinline constexpr float H5B_Core[2][4] = { %s };" % ", ".join("{ " + ", ".join("%d.f" % v for v in h5.get("H5B_%s" % tm, {}).get("core_box", [0, 0, 0, 0])) + " }" for tm in HUD_TEAMS))
    h3 = {p["id"]: p for p in parts if p.get("kind") == "h3"}
    L.append("\\t// 🔴 tune6 段 4b: HUD の全刷新の部品（hud3）の数・制圧の棒の溝（見本の中身を抜いた所・テクスチャの比 x0, y0, x1, y1）")
    L.append("\\tinline constexpr int Hud3_N = %d;" % len(h3))
    gv = h3.get("H3_capture_bar", {}).get("groove", [0.07, 0.4, 0.93, 0.6])
    L.append("\\tinline constexpr float H3_CapGroove[4] = { %.4ff, %.4ff, %.4ff, %.4ff };" % tuple(gv))
    L += ["}", ""]
''')
    io.open(P, "w", encoding="utf-8", newline="").write(s)
    print("s4_prep ok")


if __name__ == "__main__":
    main()
