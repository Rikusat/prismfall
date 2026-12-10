# -*- coding: utf-8 -*-
# Ric 2026-12-10 17:30〜17:52（試合中の HUD = クロスヘアと敵の印の差し替え・docs/94 §2.12）: 受け入れの道具 tools/ui/xgear_ui_prep.py に
#   🔴 当てた後に道具を直に 2 か所直した（体力の棒は透明の余白を切ってから置く・オペレーターの狙いの点 = 目盛りの真ん中の長い横線 = HUD_VER h2）= 今の道具が正（この台本は当てた時の形の記録）
#   新しい群 hud_match（assets/ui/core_conquest/hud_match/XGEAR_HUD_*.png = Ric の原本 22 枚）を足す。
#   クロスヘア = 狙いの中心を 1 枚ずつ測り、256 四方の真ん中へ置く（縮めない = 赤と青の箱の大きさの違いを中心で吸う）
#   敵の印 = 256 四方の真ん中へ / 体力の棒 = 256 × 64 の真ん中へ。数（絵の箱・棒の芯）は生成ヘッダ XGearCCHudPartsGen.h へ。
import io
import os

P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ui", "xgear_ui_prep.py"))
t = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
assert "def hud_match(" not in t

NEW_FUNCS = r'''# ════ 🔴 試合中の HUD = クロスヘアと敵の印（Ric 2026-12-10・docs/94 §2.12）════
#   置き場 = assets/ui/core_conquest/hud_match/XGEAR_HUD_{crosshair|enemymark}_{blue|red}_{役}.png・XGEAR_HUD_enemymark_hpbar_{blue|red}.png（Ric の原本・名前はそのまま）
#   出力 = _game/T_CC_HX_<色>_<役>（クロスヘア）・T_CC_HM_<色>_<役>（敵の印）・T_CC_HB_<色>（体力の棒）。縮めない（原本が 200 px 前後 = 描く大きさの 2 倍前後）
HUD_DIR = os.path.join(BASE, "hud_match")
HUD_VER = "h1"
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


'''
a1 = "def hole_fill(a, thr=0.35, grow=6, info=None):"
assert t.count(a1) == 1
t = t.replace(a1, NEW_FUNCS + a1)

a2 = "    bg, bg_why = title_bg(olds, force)\n    if bg:\n        parts.append(bg)\n"
assert t.count(a2) == 1
t = t.replace(a2, a2 + "    hud_rows, hud_lines = hud_match(olds, force)   # 🔴 試合中の HUD = クロスヘアと敵の印（Ric 2026-12-10）\n    parts += hud_rows\n")

a3 = '    print("[UI-PREP] タイトルの背景: %s" % bg_why)\n'
assert t.count(a3) == 1
t = t.replace(a3, a3 + '    for ln in hud_lines:\n        print("[UI-PREP] 試合中の HUD の部品: %s" % ln)\n')

a4 = '    L += ["}", ""]\n    txt = "\\n".join(L)\n'
assert t.count(a4) == 1, t.count(a4)
GEN = r'''    # 🔴 試合中の HUD の部品（Ric 2026-12-10）: 絵の箱（256 四方の中・画素）と体力の棒の芯。部品が無ければ数 0（C++ は前の線の照準と印を描く）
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
'''
t = t.replace(a4, GEN + a4)
io.open(P, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
print("patched", P)
