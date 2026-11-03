# -*- coding: utf-8 -*-
"""xgear_hud_pixel.py — 🔴 v195 §1: HUD の除外矩形の**陰性対照**。

  問い = 「[HUD-RECT] の矩形の**外**に HUD の画素が残っていないか」。
  残っていれば、矩形で除外した計器は**生き残りの HUD を世界の光として数える**（v194 §1-c の懸念）。

  撮り方（C++ = xgear.HudPixel <実秒>）: 世界を止め（時間伸縮 0.0001）、
    HUD あり（hudpx_on.png）→ 次のフレームで HUD なし（hudpx_off.png / bShowHUD=0）を撮る。
    2 枚の**差分**が HUD の画素（世界は止まっているので世界の差は入らない）。
  数え方: 差分画素のうち、[HUD-RECT]（why=hudpx）の矩形（+余白）の内側 / 外側を数える。
  🔴 判定は**画素数ではなく、外側の連結成分（8 近傍・面積 ≥16px）の数**で行う。
    画素の引き算（on−off − off−off2）は世界の揺らぎ（Lumen / 発光のノイズ = 1,100〜2,200 px / ラン）に
    負けて符号が揺れた（v195 実測: 0 と 360）。揺らぎは**小さな粒**、HUD は**文字・板の塊**なので、
    塊の数で分ける。床 = data/gate_floors.json の hudpx.comp16（対照 off−off2 の最大）。
  🔴 計器の陽性対照: `xgear.HudLegacy 1` で同じ撮影をすると、旧 HUD（レーダー・アクション列…）が
    矩形の外に出るので **外側 > 0 になるはず**。両方を出して初めて「0 が意味を持つ」（docs/56 §5.27）。

撮影:
  py -3 tools/xgear_ready.py --skip-content --skip-build --nomenu --lookdev --kill \
      --exec-extra "xgear.HudPixel 12"                        # 製品（撤廃後）
  py -3 tools/xgear_ready.py --skip-content --skip-build --nomenu --lookdev --kill \
      --exec-extra "xgear.HudPixel 12, xgear.HudLegacy 1"     # 陽性対照（旧 HUD）
集計:
  py -3 tools/xgear_hud_pixel.py [--on hudpx_on.png --off hudpx_off.png --log XGear5.log]
"""
from __future__ import annotations

import argparse
import io as _io
import os
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_hudrect import DEF_LOG, read_hud_rects, describe, mask  # noqa: E402

SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
DIFF_TH = 24     # この輝度差（max チャネル差）を超えた画素を「HUD の画素」と数える
PAD = 2
COMP_MIN = 16    # 🔴 この面積以上の連結成分を「塊」と数える（文字の画・板の縁はこれ以上 / 揺らぎは未満）
FLOORS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "gate_floors.json")


def comp_count(binrows, W, H, min_area):
    """外側の差分（True）の 8 近傍連結成分のうち面積 ≥ min_area の数と、上位の面積。"""
    from collections import deque
    seen = [[False] * W for _ in range(H)]
    sizes = []
    for y in range(H):
        for x in range(W):
            if seen[y][x] or not binrows[y][x]:
                continue
            q = deque([(x, y)])
            seen[y][x] = True
            n = 0
            while q:
                cx, cy = q.popleft()
                n += 1
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < W and 0 <= ny < H and not seen[ny][nx] and binrows[ny][nx]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
            sizes.append(n)
    sizes.sort(reverse=True)
    return sum(1 for z in sizes if z >= min_area), sizes[:5]


def floor_threshold():
    """data/gate_floors.json の hudpx.comp16（無ければ None）。"""
    try:
        import json
        with open(FLOORS, encoding="utf-8") as fh:
            f = json.load(fh).get("floors", {}).get("hudpx.comp16")
        return (f.get("floor"), f.get("threshold")) if f else (None, None)
    except Exception:
        return (None, None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default=os.path.join(SHOT_DIR, "hudpx_on.png"))
    ap.add_argument("--off", default=os.path.join(SHOT_DIR, "hudpx_off.png"))
    ap.add_argument("--off2", default=os.path.join(SHOT_DIR, "hudpx_off2.png"),
                    help="HUD 無しのまま撮った 2 枚目（= 世界の揺らぎの対照。無ければ対照なしで出す）")
    ap.add_argument("--log", default=DEF_LOG)
    ap.add_argument("--th", type=int, default=DIFF_TH)
    a = ap.parse_args()
    try:
        from PIL import Image
    except ImportError:
        print("🔴 PIL が無い（py -3 -m pip install pillow）")
        return 2
    for p in (a.on, a.off):
        if not os.path.exists(p):
            print("🔴 画が無い: %s（xgear.HudPixel <秒> で撮ること）" % p)
            return 2
    R = read_hud_rects(a.log, why="hudpx") or read_hud_rects(a.log)
    if R is None:
        print("🔴 [HUD-RECT] 行がログに無い（%s）= 矩形を決められない。停止する（黙って帯へ落ちない）" % a.log)
        return 2
    A = Image.open(a.on).convert("RGB")
    B = Image.open(a.off).convert("RGB")
    if A.size != B.size:
        print("🔴 2 枚の寸法が違う %s vs %s = 比較しない" % (A.size, B.size))
        return 2
    W, H = A.size
    if (W, H) != tuple(R["canvas"]):
        print("⚠ 画の寸法 %dx%d と [HUD-RECT] の canvas %dx%d が違う（矩形は canvas 基準）"
              % (W, H, R["canvas"][0], R["canvas"][1]))
    M = mask(R["rects"], W, H, 1.0, PAD)

    def count(IA, IB):
        pa, pb = IA.load(), IB.load()
        n_in = n_out = n_all = 0
        xs, ys = [], []
        per = {n: 0 for n, *_ in R["named"]}
        outbin = [[False] * W for _ in range(H)]
        for y in range(H):
            row = M[y]
            for x in range(W):
                ra, ga, ba = pa[x, y]
                rb, gb, bb = pb[x, y]
                d = max(abs(ra - rb), abs(ga - gb), abs(ba - bb))
                if d < a.th:
                    continue
                n_all += 1
                if row[x]:
                    n_in += 1
                    for n, rx, ry, rw, rh in R["named"]:
                        if rx - PAD <= x <= rx + rw + PAD and ry - PAD <= y <= ry + rh + PAD:
                            per[n] += 1
                            break
                else:
                    n_out += 1
                    xs.append(x)
                    ys.append(y)
                    outbin[y][x] = True
        n_comp, top = comp_count(outbin, W, H, COMP_MIN)
        return n_all, n_in, n_out, per, xs, ys, n_comp, top

    n_all, n_in, n_out, per, out_xs, out_ys, n_comp, top = count(A, B)
    # 🔴 陰性対照: HUD 無しの 2 枚（off / off2）の差分 = 世界の揺らぎ（AA・露出を切ってもゼロとは限らない）
    ctl = None
    if os.path.exists(a.off2):
        C = Image.open(a.off2).convert("RGB")
        if C.size == A.size:
            ctl = count(B, C)
    print("=" * 84)
    print("[HUD-PX] HUD あり − なし の差分（輝度差 ≥ %d）= HUD の画素 ｜ %dx%d" % (a.th, W, H))
    print("  " + describe(R))
    print("-" * 84)
    print("  差分画素 **%d** ｜ 矩形の内側 **%d** ｜ 🔴 矩形の外側 **%d**（0 が条件）" % (n_all, n_in, n_out))
    for n, *_ in R["named"]:
        print("    %-8s 内側 %d 画素" % (n, per[n]))
    if n_out:
        out_xs.sort(); out_ys.sort()
        lo, hi = int(len(out_xs) * 0.05), max(0, int(len(out_xs) * 0.95) - 1)
        print("  外側の広がり（中央 90%%）: x %d〜%d / y %d〜%d" % (out_xs[lo], out_xs[hi], out_ys[lo], out_ys[hi]))
    fl, th_c = floor_threshold()
    print("  🔴 外側の**塊**（連結成分 ≥%dpx）: **%d 個**（上位の面積 %s）" % (COMP_MIN, n_comp, top))
    if ctl is not None:
        print("  🔴 陰性対照（HUD 無し 2 枚 off−off2 = 世界の揺らぎ）: 差分 %d ｜ 外側 %d ｜ 塊 **%d 個**（上位 %s）"
              % (ctl[0], ctl[2], ctl[6], ctl[7]))
    else:
        print("  ⚠ 陰性対照（off2）が無い = 外側の差分が HUD か世界の揺らぎかを分けられない")
    if th_c is not None:
        print("  床（data/gate_floors.json hudpx.comp16）= 対照の最大 %s 個 / しきい値 **%s 個**" % (fl, th_c))
    else:
        print("  ⚠ 床（hudpx.comp16）が未登録 = しきい値を持たない。対照の値を見て登録すること")
    if n_all == 0:
        print("  ⚠ 差分が 0 画素 = HUD が 1 画素も描かれていない（照準・時計が消えている）か、"
              "2 枚が同じ画（bShowHUD が効いていない）。**判定不能**（空振りの合格にしない）")
        return 2
    thr = th_c if th_c is not None else COMP_MIN   # 床が無いときは「塊 ≥16 個」を仮の閾値に（登録を促す）
    if R["hudlegacy"] != 0:
        ok_pos = (n_comp > thr)
        print("  ⚪ HudLegacy=1（旧 HUD）= **陽性対照**。外側の塊 %d 個（しきい値 %d）→ %s"
              % (n_comp, thr, "✅ 検出器が生きている（旧 HUD は矩形の外に塊として出る）" if ok_pos
                 else "🔴 塊がしきい値以下 = 検出器が死んでいる（旧 HUD でも出ないなら何も測れていない）"))
        return 0 if ok_pos else 1
    # 🔴 判定: 外側の塊の数が床のしきい値以下（対照 off−off2 の塊も併記 = 同じ計器で揺らぎを見る）
    ok = (n_comp <= thr)
    print("  %s" % ("✅ 矩形の外に HUD の塊なし（%d ≤ %d）= 帯を要素の実矩形へ縮めてよい" % (n_comp, thr)
                   if ok else "🔴 矩形の外に HUD の塊が残っている（%d > %d）= 矩形が要素を覆えていない" % (n_comp, thr)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
