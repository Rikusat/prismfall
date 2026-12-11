# -*- coding: utf-8 -*-
# tune7 段 A: a1_prep.py の直し。① ひし形の受けの測り = 真ん中の行と列で（枠の角の斜めの線を拾っていた = 中心が 7 画素ずれて出た）② 寄せる量 20 画素（完成の画のすき間の比に合わせる）
#   ③ v5 の印の「ひし形に当てはまる中心と半径」を測ってヘッダへ（印は逆三角の形 = 絵の中心で置くと上にずれて見える = Ric「左下のアイコンがずれている」）
#   ④ 版の札を進める（h3c・v5b）= 測った数を前の行にも入れるため（絵は同じ = 写しのファイルは変わらない）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"


def cut(s, a, b):
    a = a.replace("\n", NL)
    b = b.replace("\n", NL)
    i = s.index(a)
    j = s.index(b, i)
    assert i < j and s.count(a) == 1, (a[:50], s.count(a))
    return i, j


def rep(s, a, b):
    a = a.replace("\n", NL)
    b = b.replace("\n", NL)
    assert s.count(a) == 1, (a[:70], s.count(a))
    return s.replace(a, b)


i, j = cut(s, "def _h3_sock(a, thr=0.6):", "def _h3_frame(a, thr=0.6):")
NEW = '''def _runs(idx):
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


'''.replace("\n", NL)
s = s[:i] + NEW + s[j:]
assert s.count("def _h3_sock(") == 1 and s.count("def _h3_frame(") == 1
s = rep(s, "PP_SHIFT = 10   #", "PP_SHIFT = 20   #")
s = rep(s, "    band = (d >= r - 22) & (d <= r + 12) & rows_ok & (xx >= fl + 8)   # 受けの線とにじみ", "    band = (d >= r - 20) & (d <= r + 14) & rows_ok & (xx >= fl + 8)   # 受けの線とにじみ")
s = rep(s, "    ref = np.median(a[:, int(cx + r + 38):int(cx + r + 60), :], axis=1)          # (h, 4)", "    ref = np.median(a[:, int(cx + r + 40):int(cx + r + 62), :], axis=1)          # (h, 4)")
# v5 の印の当てはめ
s = rep(s, '''        elif kind == "m":
            img, box, _e = _hud_place(a, 256, 256)
        else:
            yb, xb = np.nonzero(al > 0.03)''', '''        elif kind == "m":
            img, box, _e = _hud_place(a, 256, 256)
            # 🔴 tune7: ひし形の受けに当てはめる中心と半径（|dx| + |dy| の意味で絵がちょうど収まるひし形）= 斜めの座標 u = x + y・v = x − y の箱の真ん中
            ys_, xs_ = np.nonzero(img[..., 3] > 0.35)
            u_, v_ = xs_ + ys_, xs_ - ys_
            uc, vc = (u_.min() + u_.max()) * 0.5, (v_.min() + v_.max()) * 0.5
            meta["fit"] = [round(float((uc + vc) * 0.5), 1), round(float((uc - vc) * 0.5), 1), round(float(max(u_.max() - u_.min(), v_.max() - v_.min()) * 0.5), 1)]
        else:
            yb, xb = np.nonzero(al > 0.03)''')
s = rep(s, 'HUD5_VER = "v5a"', 'HUD5_VER = "v5b"')
s = rep(s, 'HUD3_VER = "h3b"', 'HUD3_VER = "h3c"')
A = '    L.append("' + chr(92) + 'tinline constexpr float H5B_Box[2][4] = { %s };" % ", ".join'
B = ('    rowsf = []\n'
     '    for tm in HUD_TEAMS:\n'
     '        rowsf.append("{ " + ", ".join("{ " + ", ".join("%.1ff" % v for v in h5.get("H5M_%s_%s" % (tm, r), {}).get("fit", [128.0, 128.0, 128.0])) + " }" for r in HUD_ROLES) + " }")\n'
     '    L.append("' + chr(92) + 'tinline constexpr float H5M_Fit[2][5][3] = { %s };   // 🔴 tune7: ひし形の受けに当てはめる中心 x, y と半径（絵の画素・|dx| + |dy|）" % ", ".join(rowsf))\n')
s = rep(s, A, B + A)
# 既定の数（測れなかった時）も本当の値に
s = rep(s, '(("H3_PP_Sock", "H3_player_panel", [101.0, 97.0, 57.0]), ("H3_PP2_Sock", "H3_player_panel2", [91.0, 97.0, 57.0]),', '(("H3_PP_Sock", "H3_player_panel", [108.0, 96.2, 47.0]), ("H3_PP2_Sock", "H3_player_panel2", [88.0, 96.2, 47.0]),')
s = rep(s, '("H3_AR_Sock", "H3_ally_row", [67.0, 65.0, 35.5]), ("H3_RS_Sock", "H3_respawn_socket", [70.5, 69.0, 43.5])):', '("H3_AR_Sock", "H3_ally_row", [67.0, 64.5, 33.0]), ("H3_RS_Sock", "H3_respawn_socket", [70.5, 69.0, 40.8])):')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("a1b_prep ok")
