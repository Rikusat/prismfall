# -*- coding: utf-8 -*-
# tune6 段 3: 稲光の点滅の数え（光に敏感な人への配慮 = 1 秒に 3 回を超えない・立ち上がりと消えに緩急・画面全体を白く飛ばさない）。
#   入力 = UE のログの [CC-DARKENV]（xgear.LBParam DkLogEnv=1 = 稲光の明るさを毎フレーム記録）と、止めて撮った枚（稲光の山 / 稲光なし）。
#   線（回す前に書いた・2026-12-11）:
#     F1 光る山（明るさの極大・高さ 0.10 以上・前後の谷との差 0.10 以上）が、どの 1 秒の窓にも 3 つ以下
#     F2 山と山の間（同じ稲光の中）≥ 0.38 秒 / 稲光と稲光の間 ≥ 2.0 秒
#     F3 立ち上がりと消えの緩急 = 明るさの変わる速さ（となりの記録どうしの差 ÷ 秒・3 フレームの平均）: 上がり ≤ 30 / 秒（0 → 最大に 1 / 30 秒より速く届かない）・下がり ≤ 8 / 秒
#        🔴 直した（2026-12-11・最初の線 = 10% ↔ 90% の秒）: 山が 2 つの稲光は、間の谷が次の山の 10% より上に在る = 10% まで下がらない = 秒が測れず 0 と出た（道具の穴）→ 速さで見る
#     F4 盤面の埋めの光の倍率（稲光の山）≤ 4.5（真上からの弱い光 0.2 lx × 4.5 = 0.9 lx = 夜の鍵の光 2 lx より下）
#     F5（枚がある時）稲光の山の枚: L* ≥ 90 の画素 ≤ 3%・画面の平均の L* ≤ 35（画面全体は白く飛ばない）
#   陰性対照 = xgear.CCDarkRigFast 1 のランが F1 か F2 で落ちること（--expect-bad）。
#   使い方: py -3 -X utf8 t6_flash_check.py <ue.log> [--peak <山の枚.png>] [--base <稲光なしの枚.png>] [--expect-bad]
import argparse
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def lstar(rgb):
    import numpy as np
    c = rgb.astype("float64") / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(y > 0.008856, 116.0 * np.cbrt(y) - 16.0, 903.3 * y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--peak", default="")
    ap.add_argument("--base", default="")
    ap.add_argument("--expect-bad", action="store_true")
    a = ap.parse_args()
    rows = []
    for ln in io.open(a.log, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-DARKENV\] w=([\d.]+) 稲光 (-?\d+) 山 (\d+) 明るさ ([\d.]+) 埋めの光の倍率 ([\d.]+)", ln)
        if m:
            rows.append((float(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4)), float(m.group(5))))
    if len(rows) < 20:
        print("🔴 [CC-DARKENV] の行が %d（20 より少ない）= 測れない（xgear.LBParam DkLogEnv=1 を足す・暗闇に入っているか）" % len(rows))
        return 2
    # 世界が替わると時刻が 0 へ戻る = いちばん長い単調な区間を読む
    segs, cur = [], [rows[0]]
    for r in rows[1:]:
        if r[0] < cur[-1][0] - 0.5:
            segs.append(cur); cur = [r]
        else:
            cur.append(r)
    segs.append(cur)
    rows = max(segs, key=len)
    t = [r[0] for r in rows]
    e = [r[3] for r in rows]
    # 極大（前後の谷との差 0.10 以上）
    peaks = []
    lo = e[0]
    cand = None
    for i in range(1, len(e) - 1):
        gap = t[i] - t[i - 1]
        if gap > 0.25:      # 記録が切れた = 稲光の間（明るさ 0）
            if cand is not None:
                peaks.append(cand); cand = None
            lo = 0.0
        if e[i] >= e[i - 1] and e[i] >= e[i + 1] and e[i] >= 0.10 and e[i] - lo >= 0.10:
            if cand is None or e[i] > cand[1]:
                cand = (t[i], e[i], rows[i][1], rows[i][2])
        if cand is not None and e[i] <= cand[1] - 0.10:
            peaks.append(cand); cand = None; lo = e[i]
        if cand is None:
            lo = min(lo, e[i])
    if cand is not None:
        peaks.append(cand)
    pt = [p[0] for p in peaks]
    dur = t[-1] - t[0]
    worst = 0
    for i in range(len(pt)):
        n = sum(1 for x in pt if pt[i] <= x < pt[i] + 1.0)
        worst = max(worst, n)
    gaps_in = [pt[i + 1] - pt[i] for i in range(len(pt) - 1) if peaks[i + 1][2] == peaks[i][2]]
    gaps_out = [pt[i + 1] - pt[i] for i in range(len(pt) - 1) if peaks[i + 1][2] != peaks[i][2]]
    # 明るさの変わる速さ（3 フレームの平均・記録が切れた所は除く）
    up, dn = 0.0, 0.0
    for i in range(3, len(t)):
        if t[i] - t[i - 3] > 0.2 or t[i] <= t[i - 3]:
            continue
        v = (e[i] - e[i - 3]) / (t[i] - t[i - 3])
        up, dn = max(up, v), max(dn, -v)
    kmax = max(r[4] for r in rows)
    ok = True
    print("記録: %.1f 秒・%d 行・光る山 %d（稲光 %d 回）" % (dur, len(rows), len(peaks), len(set(p[2] for p in peaks))))

    def line(name, cond, txt):
        nonlocal ok
        ok = ok and cond
        print("  %s %s: %s" % ("✅" if cond else "❌", name, txt))
    line("F1 1 秒の窓の中の山", worst <= 3, "いちばん多い窓 = %d（線 ≤ 3）" % worst)
    line("F2 山と山の間", (not gaps_in or min(gaps_in) >= 0.38) and (not gaps_out or min(gaps_out) >= 2.0),
         "同じ稲光の中 最小 %s 秒（線 ≥ 0.38）・稲光と稲光の間 最小 %s 秒（線 ≥ 2.0）" % ("%.2f" % min(gaps_in) if gaps_in else "—", "%.2f" % min(gaps_out) if gaps_out else "—"))
    line("F3 立ち上がりと消えの緩急", up <= 30.0 and dn <= 8.0, "いちばん速い上がり %.1f / 秒（線 ≤ 30）・いちばん速い下がり %.1f / 秒（線 ≤ 8）" % (up, dn))
    line("F4 埋めの光の倍率", kmax <= 4.5, "最大 %.2f（線 ≤ 4.5）" % kmax)
    if a.peak:
        import numpy as np
        from PIL import Image
        L = lstar(np.asarray(Image.open(a.peak).convert("RGB")))
        hot, mean = float((L >= 90).mean() * 100.0), float(L.mean())
        txt = "山の枚: L* ≥ 90 の画素 %.2f%%（線 ≤ 3）・平均の L* %.1f（線 ≤ 35）" % (hot, mean)
        if a.base:
            Lb = lstar(np.asarray(Image.open(a.base).convert("RGB")))
            txt += " ｜ 稲光なしの枚: %.2f%%・平均 %.1f" % (float((Lb >= 90).mean() * 100.0), float(Lb.mean()))
        line("F5 画面全体", hot <= 3.0 and mean <= 35.0, txt)
    else:
        print("  — F5 画面全体: 枚を渡していない = 未測定")
    if a.expect_bad:
        print("陰性対照（わざと速く光らせた版）: %s" % ("✅ 落ちた（計器が効いている）" if not ok else "🔴 落ちない = 計器が効いていない"))
        return 0 if not ok else 1
    print("%s" % ("✅ 全部の線の内" if ok else "🔴 線の外がある"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
