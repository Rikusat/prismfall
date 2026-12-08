# -*- coding: utf-8 -*-
"""tune2: 置けない Q の合図（スキルの枠の揺れ）を画素で確かめる。
  py -3 -X utf8 tools/look/beta/tune2/t2_deny_px.py <フォルダ> [--md 出力]
入力 = 時間を止めた同じ瞬間の枚（xgear.CCShotPair 10）: dn_a_<瞬間>.png 無し / dn_b 進み 0.12 / dn_c 進み 0.37 / dn_a2 無し（2 枚目）と、<フォルダ>/ue.log の [CC-HUD-RECT] dn_a_<瞬間> … U51 … の箱
測る物（瞬間ごと）:
  変わった画素（b）= |b − a| > DIFF かつ |b − a2| > DIFF（無しの 2 枚のどちらとも違う = 世界の揺れを落とす）。c も同じ。
  陰性対照 = |a − a2| > DIFF の画素（揺れ無しどうし = 0 のはず。世界が止まり切っていない分が出る）
  Q の枠の箱 = [CC-HUD-RECT] の U51 の 1 つ目（いちばん左）を、枠の光の分（× 0.11）+ 揺れの幅（× 0.07）+ 3 画素だけ広げた形
  証人 = 箱の内で変わった画素 > 0 / はみ出し = 箱の外で変わった画素（0 が線）
"""
import glob, io, os, re, sys
import numpy as np
from PIL import Image

DIFF = 10


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def changed(x, y):
    return (np.abs(x - y).max(axis=2) > DIFF)


def rects(log):
    out = {}
    if not os.path.exists(log):
        return out
    for ln in io.open(log, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-HUD-RECT\] (dn_a_\S+) (.*)", ln)
        if not m:
            continue
        tag, body = m.group(1), m.group(2)
        m2 = re.search(r"id=(\S+) kind=(\S+) x=(-?[\d.]+) y=(-?[\d.]+) w=(-?[\d.]+) h=(-?[\d.]+)", body)
        if m2:
            g = m2.groups()
            out.setdefault(tag + ("" if (g[0] == "U51" and g[1] == "skill") else "#all"), []).append(tuple(float(v) for v in g[2:]))
        m3 = re.search(r"画面 (\d+) x (\d+)", body)
        if m3:
            out[tag + "#scr"] = (float(m3.group(1)), float(m3.group(2)))
    return out


def main():
    d = sys.argv[1]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    rc = rects(os.path.join(d, "ue.log"))
    L = ["| 瞬間 | 枚の大きさ | Q の枠の箱（広げた後）| 進み 0.12: 箱の内 / 外 | 進み 0.37: 箱の内 / 外 | 陰性対照（無し ↔ 無し 2）内 / 外 | 判定 |", "|---|---|---|---:|---:|---:|---|"]
    bad = 0
    n = 0
    stay = None
    for pa in sorted(glob.glob(os.path.join(d, "dn_a_*.png"))):
        mom = os.path.basename(pa)[len("dn_a_"):-4]
        ps = {k: os.path.join(d, "dn_%s_%s.png" % (k, mom)) for k in ("a", "b", "c", "a2")}
        if not all(os.path.exists(p) for p in ps.values()):
            L.append("| %s | 🔴 枚が足りない | | | | | |" % mom); bad += 1; continue
        A, B, C, A2 = (load(ps[k]) for k in ("a", "b", "c", "a2"))
        H, W = A.shape[:2]
        tag = "dn_a_" + mom
        rs = sorted(rc.get(tag, []))
        if not rs:
            L.append("| %s | %d×%d | 🔴 箱の記録が無い | | | | |" % (mom, W, H)); bad += 1; continue
        scr = rc.get(tag + "#scr", (float(W), float(H)))
        kx, ky = W / scr[0], H / scr[1]
        x, y, w, h = rs[0]
        g = w * (0.11 + 0.07) + 3.0
        x0, y0, x1, y1 = int((x - g) * kx), int((y - g) * ky), int((x + w + g) * kx) + 1, int((y + h + g) * ky) + 1
        box = np.zeros((H, W), bool); box[max(0, y0):y1, max(0, x0):x1] = True
        # 枠と一緒に揺れる部品（キーの小札・回数の札・枠の中の字）= 枠の列の内に中心が在る箱も、揺れの幅 + 3 画素だけ広げて決めた形に入れる
        g2 = w * 0.07 + 3.0
        for (qx, qy, qw, qh) in rc.get(tag + "#all", []):
            if abs((qx + qw * 0.5) - (x + w * 0.5)) <= w * 0.6 and (y - w * 0.3) <= (qy + qh * 0.5) <= (y + h + w * 0.6):
                box[max(0, int((qy - g2) * ky)):int((qy + qh + g2) * ky) + 1, max(0, int((qx - g2) * kx)):int((qx + qw + g2) * kx) + 1] = True
        res = []
        for X in (B, C):
            ch = changed(X, A) & changed(X, A2)
            res.append((int((ch & box).sum()), int((ch & ~box).sum())))
            stay = (ch & ~box).astype(np.int32) if stay is None else stay + (ch & ~box)
        neg = changed(A, A2)
        ng = (int((neg & box).sum()), int((neg & ~box).sum()))
        ok = res[0][0] > 0 and res[1][0] > 0 and ng[0] == 0
        bad += 0 if ok else 1
        n += 1
        L.append("| %s | %d×%d | x %d〜%d・y %d〜%d | %d / %d | %d / %d | %d / %d | %s |" % (mom, W, H, x0, x1, y0, y1, res[0][0], res[0][1], res[1][0], res[1][1], ng[0], ng[1], "✅" if ok else "🔴"))
    # 居座る画素 = 3 つ以上の枚（瞬間 × 進み）で同じ場所が変わった・しかも周りの 8 画素のうち 3 つ以上も同じ（= 4 画素以上の塊）。世界の揺れは枚ごとに別の画素に出る
    nstay = 0
    if stay is not None:
        p3 = stay >= 3
        pad = np.pad(p3, 1).astype(np.int32)
        nb = sum(pad[1 + dy:pad.shape[0] - 1 + dy, 1 + dx:pad.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - p3
        blob = p3 & (nb >= 3)
        nstay = int(blob.sum())
        if nstay:
            ys, xs = np.nonzero(blob)
            L.append("- 🔴 居座る画素（決めた形の外）%d 個 ｜ x %d〜%d・y %d〜%d" % (nstay, xs.min(), xs.max(), ys.min(), ys.max()))
            bad += 1
    L.append("")
    L.append("- 瞬間 %d・🔴 %d ｜ 線: 決めた形（Q の枠 + 一緒に揺れるキーの小札と札）の内で変わった画素 > 0（証人）・無しどうしは形の内 0（陰性対照）・形の外に居座る画素（3 枚以上で同じ場所・4 画素以上の塊）= 0（はみ出し無し）。形の外の数そのもの = 世界の揺れ（時間を止めても枚ごとに別の画素が揺れる）= 判定には使わない・居座る画素 %d 個" % (n, bad, nstay))
    t = "\n".join(L)
    print(t)
    if md:
        io.open(md, "w", encoding="utf-8").write(t + "\n")
    sys.exit(1 if (bad or n == 0) else 0)


if __name__ == "__main__":
    main()
