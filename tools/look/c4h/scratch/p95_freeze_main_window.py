# -*- coding: utf-8 -*-
"""C-4H 段 8（Ric 2026-11-19 AC ④）: 見えの決まりの主色の行を「自機の窓を除いて数える」へ（暗い東の行と同じ窓 = 画面の下 38%・横の真ん中 50%）。
  ・窓を掛けるのは AER のうち自機の後ろから撮る框（配置ファイルの frame 行の種類 = chase）だけ。置いたカメラの框（aerial）には自機が写らない。
  ・窓は行の全体（主色と框ごとの〔主色 + 暖色〕）に掛ける = 同じ画素の組で数える。参考として窓なしの主色も同じ行に出す（移った後の比べ）。
  ・陰性対照 --neg-main = AER の色相を 180° 回して数える（主色の帯が空になる = ❌ になるはず）。
  測った見込み（tools/look/c4h/c4h7/main3_window_calc.txt）= 4 組で主色 0.525〜0.527・框ごとの和 0.939〜0.944。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_cc_freeze.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


rep("                     🔴 Ric 2026-11-18（C-4H 段 7・台帳 C-337）: 和は框ごとに取ってから中央値（前 = 主色の中央値 + 暖色の中央値 = 自機の大きさで揺れた）",
    "                     🔴 Ric 2026-11-18（C-4H 段 7・台帳 C-337）: 和は框ごとに取ってから中央値（前 = 主色の中央値 + 暖色の中央値 = 自機の大きさで揺れた）\n"
    "                     🔴 Ric 2026-11-19（C-4H 段 8・台帳 C-341）: 自機の後ろから撮る框（配置の種類 chase = d1・d2m・m2・osw）は自機の窓（暗い東と同じ）を除いて数える = 行の全体")
rep('AER = ["vf", "va", "vd", "d1", "d2m", "m2", "osw", "xcv"]\n',
    'AER = ["vf", "va", "vd", "d1", "d2m", "m2", "osw", "xcv"]\n'
    '# 🔴 C-4H 段 8（Ric 2026-11-19 AC ④）: 自機の窓（暗い東の行と同じ）を掛ける框 = 配置ファイルの frame 行の種類 chase（決め打ちしない）\n'
    'WIN_ROW0, WIN_COL0, WIN_COL1 = 0.62, 0.25, 0.75\n'
    'NEG_SHIFT = 0.0   # --neg-main = 180（陰性対照 = 色相を回すと主色の帯が空になる）\n'
    '\n'
    '\n'
    'def frame_kinds():\n'
    '    """data/cc_halo_b.txt の frame 行 → {名前: 種類}（aerial / chase）"""\n'
    '    out = {}\n'
    '    for ln in open(os.path.join(REPO, "data", "cc_halo_b.txt"), encoding="utf-8"):\n'
    '        f = [x.strip() for x in ln.split("|")]\n'
    '        if len(f) >= 3 and f[0] == "frame":\n'
    '            out[f[1]] = f[2]\n'
    '    return out\n')
# hue_stats に色相を回す口
rep('def hue_stats(rgb, m):\n',
    'def hue_stats(rgb, m, shift=0.0):\n')
rep('    w, hh = s[m], h[m]\n',
    '    w, hh = s[m], (h[m] + shift) % 360\n')
# rules の AER の数え方
rep('''    core, hs = [], []
    for n in AER:
        p, ip = frame_path(d, n, state), frame_path(d, n, geo)
        if not p or not ip:
            continue
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        core.append(G.metrics(rgb, valid, cm == 0, None).get("E1_core_area", float("nan")))
        hs.append(hue_stats(rgb, cm != 0))
''', '''    core, hs, hs0 = [], [], []
    kinds = frame_kinds()
    chase = [n for n in AER if kinds.get(n) == "chase"]
    out["aer_chase"] = chase
    for n in AER:
        p, ip = frame_path(d, n, state), frame_path(d, n, geo)
        if not p or not ip:
            continue
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        core.append(G.metrics(rgb, valid, cm == 0, None).get("E1_core_area", float("nan")))
        mh = cm != 0
        hs0.append(hue_stats(rgb, mh, NEG_SHIFT))   # 参考 = 窓なし（前の数え方）
        if n in chase:
            # 🔴 C-4H 段 8（Ric 2026-11-19 AC ④）: 自機の窓（暗い東の行と同じ）を除く
            mh = mh.copy()
            mh[int(WIN_ROW0 * mh.shape[0]):, int(WIN_COL0 * mh.shape[1]):int(WIN_COL1 * mh.shape[1])] = False
        hs.append(hue_stats(rgb, mh, NEG_SHIFT))
''')
rep('''    out["sum_fr"] = float(np.median([h[0] + h[1] for h in hs])) if hs else None   # 🔴 C-4H 段 7（Ric 2026-11-18）: 框ごとの（主色 + 暖色）の中央値
''', '''    out["sum_fr"] = float(np.median([h[0] + h[1] for h in hs])) if hs else None   # 🔴 C-4H 段 7（Ric 2026-11-18）: 框ごとの（主色 + 暖色）の中央値
    out["main3_nowin"] = float(np.median([h[0] for h in hs0])) if hs0 else None   # 参考 = 窓なし（段 7 までの数え方）
''')
rep('''    res.append(("主色 ≥ %.2f かつ 框ごとの（主色 + 暖色）の中央値 ≥ %.2f" % (MAIN3_MIN, MAIN_WARM_MIN),
                "未測定" if (m is None or sf is None) else "%.3f / %.3f（参考: 前の数え方 = 中央値の和 %.3f）" % (m, sf, m + w), ok))
''', '''    nw = r.get("main3_nowin")
    res.append(("主色 ≥ %.2f かつ 框ごとの（主色 + 暖色）の中央値 ≥ %.2f（自機の後ろからの框 %s は自機の窓を除く）" % (MAIN3_MIN, MAIN_WARM_MIN, "・".join(r.get("aer_chase") or [])),
                "未測定" if (m is None or sf is None) else "%.3f / %.3f（参考: 窓なしの主色 %s・中央値の和 %.3f）" % (m, sf, "%.3f" % nw if nw is not None else "—", m + w), ok))
''')
# --neg-main の口
rep('    ap.add_argument("--relic", type=int, default=None,',
    '    ap.add_argument("--neg-main", action="store_true", help="陰性対照: AER の色相を 180° 回して ③ の主色の行を数える（❌ になるはず・登録はしない）")\n'
    '    ap.add_argument("--relic", type=int, default=None,')
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p95")
