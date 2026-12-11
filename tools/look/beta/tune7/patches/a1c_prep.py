# -*- coding: utf-8 -*-
# tune7 段 A: 自分のパネルの写し（ひし形の受けを左へ寄せる）の作り方を替える。
#   前（a1・a1b）= 受けを帯で抜いて右の列の値で埋めた → 抜いた跡が暗い帯に見えた（枠の内側の淡い光は横にも変わる）。
#   今 = 行ごとの横の引き伸ばし: 受け（線 + にじみ）はそのまま左へ動かし、枠の左の線と受けの間を詰め、受けの右を伸ばして元へつなぐ = 抜かない・埋めない。
#        枠の線（左の線・角の斜めの線・上下の線）は動かさない（行ごとに、左から最初の濃い区間の右から始める・上下の線の近くは動かす量を 0 へ寄せる）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "ui", "xgear_ui_prep.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
a = "def _h3_pp2(a, shift):"
b = "CHIBI_DIR = os.path.join(BASE, \"hud_chibi\")"
i = s.index(a)
j = s.index(b, i)
assert i < j and s.count(a) == 1 and s.count(b) == 1
NEW = '''def _h3_pp2(a, shift):
    """自分のパネルの絵から、ひし形の受け（線 + にじみ）を左へ shift 画素 寄せた絵を作る（行ごとの横の引き伸ばし）。枠の線は動かさない"""
    cx, cy, r = _h3_sock(a)
    fl, ft, fr, fb = _h3_frame(a)
    h, w = a.shape[:2]
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]                  # 不透明度を掛けた色で混ぜる（縁が黒ずまない）
    out = pm.copy()
    xs = np.arange(w, dtype=np.float64)
    x2 = min(w * 0.60, cx + r + 70.0)            # ここから右は元のまま
    moved = 0
    for y in range(h):
        k = min(max((y - (ft + 2)) / 7.0, 0.0), max((fb - 2 - y) / 7.0, 0.0))
        k = max(0.0, min(1.0, k))
        k = k * k * (3.0 - 2.0 * k)              # 上下の線の近く = なだらかに 0 へ
        sh = shift * k
        if sh < 0.01:
            continue
        runs = _runs(np.nonzero(a[y, :int(w * 0.30), 3] > 0.6)[0])
        xa = (runs[0][1] if runs else fl) + 3.0   # この行の枠の線（左の線か角の斜めの線）の右
        half = max(0.0, r - abs(y - cy))          # この行の受けの半分の幅（頂点の外 = 0）
        xl, xr = cx - half - 6.0, cx + half + 6.0
        if xl - sh <= xa + 1.0:
            xl = xa + 1.0 + sh                   # 詰める所が無い行 = 受けの左の縁から
        # 写した後の x → 元の x（区分ごとに直線）
        dst = [0.0, xa, xl - sh, xr - sh, x2, float(w - 1)]
        src = [0.0, xa, xl, xr, x2, float(w - 1)]
        sx = np.interp(xs, dst, src)
        for c in range(4):
            out[y, :, c] = np.interp(sx, xs, pm[y, :, c])
        moved += int((np.abs(sx - xs) > 0.5).sum())
    al = np.maximum(out[..., 3:4], 1e-6)
    out[..., :3] = np.where(out[..., 3:4] > 1e-5, out[..., :3] / al, 0.0)
    return np.clip(out, 0.0, 1.0), {"sock": [round(cx - shift, 1), cy, r], "from_x": cx, "moved": moved}


'''.replace("\n", NL)
s = s[:i] + NEW + s[j:]
assert s.count("def _h3_pp2(") == 1 and s.count("def hud_chibi(") == 1
s = s.replace('HUD3_VER = "h3c"', 'HUD3_VER = "h3d"')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("a1c_prep ok")
