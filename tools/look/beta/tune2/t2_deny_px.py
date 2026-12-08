# -*- coding: utf-8 -*-
"""tune2: 置けない Q の合図（スキルの枠の揺れ）を画素で確かめる（監査 tune2_a 破-1 の後の版）。
  py -3 -X utf8 tools/look/beta/tune2/t2_deny_px.py <フォルダ> [--md 出力]
入力 = 時間を止めた同じ瞬間の枚（xgear.CCShotPair 10）:
  dn_a 無し / dn_a2 無し（2 枚目）/ dn_h Q の枠の群を隠した / dn_b 進み 0.12 / dn_c 進み 0.37 / dn_n 陰性対照（進み 0.12 + 四角の赤い被せ = 前の版の描き方）
  と <フォルダ>/ue.log の [CC-HUD-RECT] dn_a_<瞬間> の箱（id=U51 kind=skill のいちばん左 = Q の枠）
決めた形 = 枠の群が実際に描いた画素（|無し − 隠した| > DIFF・無しの 2 枚とも・Q の枠の列の内）を、揺れの幅（枠の 5.4% + 3 画素）だけ左右に・2 画素だけ上下に広げた形 = 枠の八角の輪郭に沿う
近い帯 = Q の枠の箱を 0.3 倍 + 3 画素 広げた四角のうち、決めた形の外（四角の板の角が出る所）
変わった画素 = |x − 無し| > DIFF かつ |x − 無し 2| > DIFF（無しの 2 枚のどちらとも違う = 世界の揺れを落とす）
線:
  進み 0.12・0.37: 決めた形の内で変わった画素 > 0（証人）・近い帯で変わった画素 = 0（はみ出し無し）
  陰性対照（四角の被せ）: 近い帯で変わった画素 > 0（= 道具が はみ出しを名指しで落とせる）
  無し ↔ 無し 2: 決めた形の内と近い帯で 0
  遠い所 = 近い帯の外に居座る画素（進みの枚の 3 枚以上で同じ場所・4 画素以上の塊・HUD の状態が同じ枚どうしで揺れる不安定な画素は除く）= 0。遠い所の数そのものは世界の揺れ = 判定に使わない（数は出す）
"""
import glob, io, os, re, sys
import numpy as np
from PIL import Image

DIFF = 10
GROW = 3


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def changed(x, y):
    return (np.abs(x - y).max(axis=2) > DIFF)


def dil(m, rx, ry):
    out = m.copy()
    for dx in range(1, rx + 1):
        out[:, dx:] |= m[:, :-dx]
        out[:, :-dx] |= m[:, dx:]
    m2 = out.copy()
    for dy in range(1, ry + 1):
        out[dy:, :] |= m2[:-dy, :]
        out[:-dy, :] |= m2[dy:, :]
    return out


def near_all(H, W, x, y, w, h, kx, ky):
    m = np.zeros((H, W), bool)
    g = w * 0.3 + 3.0
    m[max(0, int((y - g) * ky)):int((y + h + w * 0.6 + 3) * ky) + 1, max(0, int((x - g) * kx)):int((x + w + g) * kx) + 1] = True
    return m


def blobs(st):
    p3 = st >= 3
    pad = np.pad(p3, 1).astype(np.int32)
    nb = sum(pad[1 + dy:pad.shape[0] - 1 + dy, 1 + dx:pad.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - p3
    return p3 & (nb >= 3)


def rects(log):
    out = {}
    if not os.path.exists(log):
        return out
    for ln in io.open(log, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-HUD-RECT\] (dn_a_\S+) (.*)", ln)
        if not m:
            continue
        tag, body = m.group(1), m.group(2)
        m2 = re.search(r"id=U51 kind=skill x=(-?[\d.]+) y=(-?[\d.]+) w=(-?[\d.]+) h=(-?[\d.]+)", body)
        if m2:
            out.setdefault(tag, []).append(tuple(float(v) for v in m2.groups()))
        m3 = re.search(r"画面 (\d+) x (\d+)", body)
        if m3:
            out[tag + "#scr"] = (float(m3.group(1)), float(m3.group(2)))
    return out


def main():
    d = sys.argv[1]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    rc = rects(os.path.join(d, "ue.log"))
    L = ["| 瞬間 | 決めた形の画素 | 進み 0.12: 形の内 / 近い帯 / 遠い所 | 進み 0.37: 形の内 / 近い帯 / 遠い所 | 🔴 陰性対照（四角の被せ）: 形の内 / 近い帯 | 無し ↔ 無し 2: 形の内 / 近い帯 | 判定 |", "|---|---:|---:|---:|---:|---:|---|"]
    bad = 0
    n = 0
    stay = None
    stayf = None
    nfar = 0
    stay2 = None
    stay0 = None
    cov = []
    nun = 0
    for pa in sorted(glob.glob(os.path.join(d, "dn_a_*.png"))):
        mom = os.path.basename(pa)[len("dn_a_"):-4]
        ps = {k: os.path.join(d, "dn_%s_%s.png" % (k, mom)) for k in ("a", "a2", "h", "b", "c", "n")}
        miss = [k for k, p in ps.items() if not os.path.exists(p)]
        if miss:
            L.append("| %s | 🔴 枚が足りない %s | | | | | 🔴 |" % (mom, miss)); bad += 1; continue
        A, A2, Hd, B, C, N = (load(ps[k]) for k in ("a", "a2", "h", "b", "c", "n"))
        H, W = A.shape[:2]
        tag = "dn_a_" + mom
        rs = sorted(rc.get(tag, []))
        if not rs:
            L.append("| %s | 🔴 箱の記録が無い | | | | | 🔴 |" % mom); bad += 1; continue
        scr = rc.get(tag + "#scr", (float(W), float(H)))
        kx, ky = W / scr[0], H / scr[1]
        x, y, w, h = rs[0]
        col = np.zeros((H, W), bool)   # Q の枠の列（隣の枠・ほかの板の字を入れない）
        col[max(0, int((y - w * 0.3) * ky)):int((y + h + w * 0.6) * ky) + 1, max(0, int((x - w * 0.18) * kx)):int((x + w * 1.18) * kx) + 1] = True
        foot = changed(A, Hd) & changed(A2, Hd) & col
        shape = dil(foot, int(np.ceil(w * 0.054 * kx)) + GROW, 2)
        near = np.zeros((H, W), bool)
        g = w * 0.3 + 3.0
        near[max(0, int((y - g) * ky)):int((y + h + w * 0.6 + 3) * ky) + 1, max(0, int((x - g) * kx)):int((x + w + g) * kx) + 1] = True
        band = near & ~shape
        far = ~near
        # 不安定な画素 = HUD の状態が同じ枚（待ちの 3 枚・無し・無し 2）どうしで値が揺れる所（世界が止まり切っていない = 自機の光など）を、周り 2 画素ごと遠い所の数から除く（数は出す）
        same = [A, A2] + [load(q) for q in (os.path.join(d, "dn_w%d_%s.png" % (i, mom)) for i in (1, 2)) if os.path.exists(q)]
        unst = np.zeros((H, W), bool)
        for i in range(len(same)):
            for j in range(i + 1, len(same)):
                unst |= changed(same[i], same[j])
        unst = dil(unst, 2, 2)
        unst2 = dil(changed(A, A2), 2, 2)   # 監査 tune2_b 判-D の 2: 無しの 2 枚だけで作った覆い（待ちの枚を使わない）
        cov.append((mom, int((unst & ~near_all(H, W, x, y, w, h, kx, ky)).sum()), int((~near_all(H, W, x, y, w, h, kx, ky)).sum()), int((unst2 & ~near_all(H, W, x, y, w, h, kx, ky)).sum())))
        r = {}
        for k, X in (("b", B), ("c", C), ("n", N)):
            ch = changed(X, A) & changed(X, A2)
            r[k] = (int((ch & shape).sum()), int((ch & band).sum()), int((ch & far).sum()))
            if k != "n":
                stay = (ch & far & ~unst).astype(np.int32) if stay is None else stay + (ch & far & ~unst)
                stay2 = (ch & far & ~unst2).astype(np.int32) if stay2 is None else stay2 + (ch & far & ~unst2)
                stay0 = (ch & far).astype(np.int32) if stay0 is None else stay0 + (ch & far)
                nun += int((ch & far & unst).sum())
        # 遠い所の陰性対照（監査 tune2_b 判-D の 4・在れば）: dn_f = 進み 0.12 + 得点の帯の左の薄い光。遠い所（不安定な画素を除く）で変わった画素を瞬間をまたいで重ねる
        pf = os.path.join(d, "dn_f_%s.png" % mom)
        if os.path.exists(pf):
            Fx = load(pf)
            chf = changed(Fx, A) & changed(Fx, A2) & far & ~unst
            stayf = chf.astype(np.int32) if stayf is None else stayf + chf
            nfar += 1
        ng = changed(A, A2)
        r["0"] = (int((ng & shape).sum()), int((ng & band).sum()))
        ok = (r["b"][0] > 0 and r["c"][0] > 0 and r["b"][1] == 0 and r["c"][1] == 0 and r["n"][1] > 0 and r["0"][0] == 0 and r["0"][1] == 0 and int(foot.sum()) > 0)
        bad += 0 if ok else 1
        n += 1
        L.append("| %s | %d | %d / %d / %d | %d / %d / %d | %d / %d | %d / %d | %s |" % (mom, int(shape.sum()), r["b"][0], r["b"][1], r["b"][2], r["c"][0], r["c"][1], r["c"][2], r["n"][0], r["n"][1], r["0"][0], r["0"][1], "✅" if ok else "🔴"))
    nstay = 0
    if stay is not None:
        p3 = stay >= 3
        pad = np.pad(p3, 1).astype(np.int32)
        nb = sum(pad[1 + dy:pad.shape[0] - 1 + dy, 1 + dx:pad.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - p3
        blob = p3 & (nb >= 3)
        nstay = int(blob.sum())
        if nstay:
            ys, xs = np.nonzero(blob)
            L.append("- 🔴 遠い所に居座る画素 %d 個 ｜ x %d〜%d・y %d〜%d" % (nstay, xs.min(), xs.max(), ys.min(), ys.max()))
            bad += 1
    # 監査 tune2_b 判-D の 1〜3: 覆いの面積・無しの 2 枚だけの覆いでの数・除く前の居座る画素の範囲
    for (mom, c1, tot, c2) in cov:
        L.append("- 覆い（不安定な画素）%s: 遠い所 %d 画素のうち %d（%.2f%%）を除いた = 残り %.2f%% を確かめている ｜ 無しの 2 枚だけで作った覆い = %d（%.2f%%）" % (mom, tot, c1, 100.0 * c1 / max(1, tot), 100.0 - 100.0 * c1 / max(1, tot), c2, 100.0 * c2 / max(1, tot)))
    if stay0 is not None:
        b0 = blobs(stay0); b2 = blobs(stay2)
        def rng(b):
            if not b.sum():
                return "0 個"
            ys, xs = np.nonzero(b)
            return "%d 個（x %d〜%d・y %d〜%d）" % (int(b.sum()), xs.min(), xs.max(), ys.min(), ys.max())
        L.append("- 遠い所に居座る画素: 何も除かない = %s ／ 無しの 2 枚だけの覆いで除く = %s ／ 待ちの枚も入れた覆いで除く（判定に使う）= %d 個" % (rng(b0), rng(b2), nstay))
    if stayf is not None:
        bf = blobs(stayf) if nfar >= 3 else (stayf >= nfar)
        nf_ = int(bf.sum())
        if nf_:
            ys, xs = np.nonzero(bf)
            L.append("- 遠い所の陰性対照（dn_f = 得点の帯の左に薄い光を足した枚・%d 瞬間）: 居座る画素 %d 個（x %d〜%d・y %d〜%d）= 道具が遠い所で落とす ✅" % (nfar, nf_, xs.min(), xs.max(), ys.min(), ys.max()))
        else:
            L.append("- 🔴 遠い所の陰性対照（dn_f）を道具が落とせていない（居座る画素 0）")
            bad += 1
    else:
        L.append("- 🔴 遠い所の陰性対照の枚（dn_f）が無い = 遠い所の計器は証明されていない")
    L.append("")
    L.append("- 瞬間 %d・🔴 %d ｜ 線: 進みの枚 = 決めた形の内 > 0・近い帯 0 ／ 陰性対照（四角の被せ）= 近い帯 > 0 ／ 無しどうし = 0 ／ 遠い所に居座る画素 0（今 %d 個・不安定な画素として除いた 延べ %d）。遠い所の数 = 世界の揺れ（時間を止めても枚ごとに別の画素が揺れる）= 判定に使わない" % (n, bad, nstay, nun))
    t = "\n".join(L)
    print(t)
    if md:
        io.open(md, "w", encoding="utf-8").write(t + "\n")
    sys.exit(1 if (bad or n == 0) else 0)


if __name__ == "__main__":
    main()
