# -*- coding: utf-8 -*-
# tune7 段 A-5 の追記 2（Ric 2026-12-11 20:59・デフォルメの機体 v5 = 2 層・機体が枠をくぐる）: 部品を整える道具に v5 を足す。
#   置き場 = assets/ui/core_conquest/hud_chibi/v5/XGEAR_HUD_chibi_<役>_base.png・_front.png（384 × 384・ひし形 = 中央の 256）
#   → T_CC_HC5B_<役>・T_CC_HC5F_<役>（512 × 512 へ余白を足すだけ = 絵は変えない。2 のべきにして縮小の段〔ミップ〕を持たせる = 24 px で出してもちらつかない。ひし形 = 中央の 256 = 画の半分）
#   v1（hud_chibi/XGEAR_HUD_chibi_<役>.png → T_CC_HC_<役>）は消さずに残す（口 xgear.CCHudChibiVer 1 で戻せる）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"


def rep(s, a, b):
    a = a.replace("\n", NL)
    b = b.replace("\n", NL)
    assert s.count(a) == 1, (a[:70], s.count(a))
    return s.replace(a, b)


s = rep(s, '''        what = "デフォルメの画" if pre == "HC" else "試しの画（受け口の確かめだけ）"''', '''        what = "デフォルメの画 v1（1 層・口 xgear.CCHudChibiVer 1 の時だけ使う）" if pre == "HC" else "試しの画（受け口の確かめだけ）"''')
s = rep(s, '''    return rows, lines


def hud3(olds, force):''', '''    # 🔴 v5（Ric 2026-12-11 20:59）= 2 層: _base（機体の全部 + ひし形を埋める暗い地）と _front（機首の側の半分）。384 × 384・ひし形 = 中央の 256。
    #   描く順 = base → チームの色のひし形の枠の線 → front = 機体が枠をくぐって見える。512 × 512 へ透明の余白を足して入れる（絵は変えない）
    got5 = []
    for r in HUD_ROLES:
        pair = []
        for (pre, suf) in (("HC5B", "_base"), ("HC5F", "_front")):
            src = os.path.join(CHIBI_DIR, "v5", "XGEAR_HUD_chibi_%s%s.png" % (r, suf))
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
            rows.append({"id": uid, "kind": "hc5", "pot": True, "hver": CHIBI_VER, "src": os.path.relpath(src, ROOT).replace(os.sep, "/"), "src_sha": hs,
                         "src_px": [384, 384], "box": _alpha_box(big),
                         "files": [{"name": name, "w": 512, "h": 512, "kb": os.path.getsize(outp) // 1024, "sha": sha(outp)[:16]}]})
            pair.append(uid)
        if len(pair) == 2:
            got5.append(r)
    lines.append("デフォルメの画 v5（2 層・既定）: そろっている役 %d / 5（%s）" % (len(got5), " ".join(got5) if got5 else "なし"))
    return rows, lines


def hud3(olds, force):''')
BS = chr(92)
A = '    L.append("' + BS + 'tinline constexpr int HudChibi_N = %d, HudChibiTest_N = %d;'
B = ('    L.append("' + BS + 'tinline constexpr int HudChibi5_N = %d;   // デフォルメの画 v5（2 層 = T_CC_HC5B_<役>・T_CC_HC5F_<役>・512 四方・ひし形 = 中央の 256）の、2 層とも在る役の数" '
     '% len([r for r in HUD_ROLES if ("HC5B_" + r) in [p["id"] for p in parts] and ("HC5F_" + r) in [p["id"] for p in parts]]))' + chr(10))
s = rep(s, A, B + A)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("a6_prep ok")
