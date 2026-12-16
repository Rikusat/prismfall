# -*- coding: utf-8 -*-
"""HUD4e: 取り込みの道具（xgear_ui_prep_h4.py）の直し = 部品 v3.3。
  ① 味方の行の棒 = 行ごとに 2 本（上 = シールド・下 = HP）= 束 8 本・1 行 2 本
  ② 尖った端の棒の枠（capture_bar・boost_gauge）の線の内の縁を測って出す（H4_CAP_Hex・H4_BOOST_Hex）= 中身を枠の内の形で切る元
  ③ 版の名前を上げる（作り方を変えた = 前の版の出力を使わない）"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8").read()


def R(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)


R('HUD4_VER = "h4j"', 'HUD4_VER = "h4k"   # 🔴 HUD4e: 部品 v3.3（味方の行の棒 2 本・尖った端の枠の内の縁）。前 = h4j')
R('    L.append("\\tinline constexpr float H4_AL4_Bars[4][5] = { %s };   // 味方の束の棒 x0, y0, x1, y1, 傾き（上の辺が右へ）" % bars("ally_list4", 4))\n',
  '    L.append("\\tinline constexpr float H4_AL4_Bars[8][5] = { %s };   // 味方の束の棒 x0, y0, x1, y1, 傾き（上の辺が右へ）= 🔴 HUD4e: 行ごとに 2 本 = [2k] シールド・[2k + 1] HP" % bars("ally_list4", 8))\n')
R('    L.append("\\tinline constexpr float H4_AR_Bars[1][5] = { %s };" % bars("ally_row", 1))\n',
  '    L.append("\\tinline constexpr float H4_AR_Bars[2][5] = { %s };   // 🔴 HUD4e: [0] シールド・[1] HP" % bars("ally_row", 2))\n')
# ② 測り
R('def mask_box(a, thr=0.5):\n',
  'def inner_hex(a, thr=0.16):\n'
  '    """🔴 HUD4e: 尖った端の棒の枠（capture_bar・boost_gauge）の線の内の縁 = [左の先 x, 右の先 x, 上 y, 下 y, 上の行で先から入る画素 d]（画素の境の座標）。\n'
  '    真ん中の列で上の線の下の端・下の線の上の端、行ごとに真ん中から左右へ最初の線の画素。斜めが 45°（1 行に 1 画素）でなければ止める"""\n'
  '    al = a[..., 3]\n'
  '    H, W = al.shape\n'
  '    cx = W // 2\n'
  '    ys = np.flatnonzero(al[:, cx] > thr)\n'
  '    runs = np.split(ys, np.flatnonzero(np.diff(ys) > 1) + 1)\n'
  '    if len(runs) < 2:\n'
  '        raise ValueError("🔴 尖った端の枠: 真ん中の列に上と下の線が無い = %s" % [list(r) for r in runs])\n'
  '    top, bot = int(runs[0][-1]) + 1, int(runs[-1][0])\n'
  '    Ls, Rs = [], []\n'
  '    for y in range(top, bot):\n'
  '        r = al[y] > thr\n'
  '        l, rr = cx, cx\n'
  '        while l > 0 and not r[l]:\n'
  '            l -= 1\n'
  '        while rr < W - 1 and not r[rr]:\n'
  '            rr += 1\n'
  '        Ls.append(l + 1)\n'
  '        Rs.append(rr)\n'
  '    xL, xR = min(Ls), max(Rs)\n'
  '    for i in range(1, len(Ls) // 2 - 1):\n'
  '        if not (0 <= Ls[i - 1] - Ls[i] <= 1 and 0 <= Rs[i] - Rs[i - 1] <= 1):\n'
  '            raise ValueError("🔴 尖った端の枠: 斜めが 45° でない（行 %d: 左 %d → %d・右 %d → %d）" % (top + i, Ls[i - 1], Ls[i], Rs[i - 1], Rs[i]))\n'
  '    return [int(xL), int(xR), int(top), int(bot), int(Ls[0] - xL)]\n'
  '\n'
  '\n'
  'def mask_box(a, thr=0.5):\n')
R('                    hb = M.hole_box(a)\n                    if hb:\n                        meta["hole"] = hb\n',
  '                    hb = M.hole_box(a)\n                    if hb:\n                        meta["hole"] = hb\n'
  '                    if core in ("capture_bar", "boost_gauge"):\n'
  '                        meta["hex"] = inner_hex(a)   # 🔴 HUD4e: 中身を枠の内の形で切る元（穴の箱は節の丸の内まで含む = 中身の横の幅には使わない）\n'
  '                        notes.append("%s: 尖った端の枠の線の内の縁 = 左の先 x %d・右の先 x %d・上 y %d・下 y %d・上の行の入り %d" % ((uid,) + tuple(meta["hex"])))\n')
R('    for n, c in (("ult_ring", "ULT"), ("respawn_ring", "RR")):\n',
  '    for n, c in (("capture_bar", "CAP"), ("boost_gauge", "BOOST")):\n'
  '        hx = get(n, "hex", None) or [0, 0, 0, 0, 0]\n'
  '        L.append("\\tinline constexpr float H4_%s_Hex[5] = { %s };   // 🔴 HUD4e: 尖った端の枠の線の内の縁（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素" % (c, ", ".join("%d.f" % v for v in hx)))\n'
  '    for n, c in (("ult_ring", "ULT"), ("respawn_ring", "RR")):\n')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("OK h4e prep")
