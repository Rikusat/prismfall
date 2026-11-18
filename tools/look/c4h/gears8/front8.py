# -*- coding: utf-8 -*-
"""C-4H 段 8: 前の向きを Ric の言葉の目印で測る（形の推定 = 細く低い端 は使わない）。読むだけ。
   座標 = glTF（X・Y 上・Z）。原本（付け替えの前の名前）も、受け入れの出力（影の写しの CC_*_ai.glb）も同じ道具で測る。

   ■ 新しいディフェンダー（Ric:「大きな結晶の盾が左右に開き、中央に尖った結晶がある側」）
     目印の色 = 結晶（テクスチャの色相 180〜235°・彩度 ≥ 0.45・明度 ≥ 0.65 = 表面の 19% ほど。体の濃紺・銀の板は入らない）
     ① 長手の両端を正面から描いた枚（正射影・少し上から 7°）で、画の中央の帯（幅の 24%）に写る結晶の画素の数（中央の尖った結晶）
     ② 3D: 中心線の帯（左右の 10%）に在る結晶の三角形の、面積で重みを付けた長手の重心と、長手のいちばん先の結晶の点
     ③ 盾 = 結晶の三角形を頂点の位置で溶接してつないだ塊のうち、面積の大きい 2 つ（左右に 1 つずつのはず）。
        外を向く面（法線が機体の中心から離れる向き）の面積の重みの法線の平均 → 長手の成分の符号 = 盾の表が向く端（「左右に開き」の表）
     ④ 水平 8 方向から描いた結晶の画素の総数（参考・盾は両端から見える）
   ■ サポート（Ric:「尖った銀の刃の先が向く側」）
     目印の色 = 銀（彩度 < 0.20・明度 ≥ 0.55 = 表面の 10% ほど）
     ① 銀の三角形を溶接してつないだ塊（刃 1 枚 = 1 塊のはず）ごとに、主軸（PCA）・両端 15% の断面の広がり → 細い端 = 刃の先。
        先の向きを水平面へ落とした方位を、塊の面積で重みを付けて 8 方位に数える
     ② 長手のいちばん先の銀の点（両端）
   ■ 全機: 傾き（ピッチ）= 面積で重みを付けた三角形の重心の、長手 × 高さの面の主軸の角（水平 = 0°）。参考 = 高さ ÷ 最長辺
   py -3 -B -X utf8 front8.py <glb のパス> <kind: defender|support|none> <長手の軸 X|Z> [<枚の出し先 dir>]"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros(mx.shape)
    nz = d > 1e-9
    rr = nz & (mx == r)
    gg = nz & (mx == g) & ~rr
    bb = nz & ~rr & ~gg
    h[rr] = (60 * ((g[rr] - b[rr]) / d[rr])) % 360
    h[gg] = 60 * ((b[gg] - r[gg]) / d[gg]) + 120
    h[bb] = 60 * ((r[bb] - g[bb]) / d[bb]) + 240
    s = np.where(mx > 1e-9, d / np.maximum(mx, 1e-9), 0)
    return h, s, mx


def is_crystal(h, s, v):
    return (h >= 180) & (h <= 235) & (s >= 0.45) & (v >= 0.65)


def is_silver(h, s, v):
    return (s < 0.20) & (v >= 0.55)


def tri_colors(G):
    """三角形ごとの色 = UV の重心のテクスチャの色（0..1）"""
    T, UV, tx = G["T"], G["UV"], G["tex"]
    uv = (UV[T[:, 0]] + UV[T[:, 1]] + UV[T[:, 2]]) / 3.0
    th, tw = tx.shape[:2]
    ui = np.clip((uv[:, 0] % 1.0) * (tw - 1), 0, tw - 1).astype(int)
    vi = np.clip((uv[:, 1] % 1.0) * (th - 1), 0, th - 1).astype(int)
    return tx[vi, ui] / 255.0


def weld_components(G, mask):
    P, T = G["P"], G["T"]
    key = np.round(P / 1e-5).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    TW = weld[T]
    idx = np.flatnonzero(mask)
    parent = {}

    def find(a):
        root = a
        while parent.get(root, root) != root:
            root = parent[root]
        while parent.get(a, a) != root:
            nxt = parent[a]
            parent[a] = root
            a = nxt
        return root
    for t in idx:
        a, b, c = TW[t]
        for x, y in ((a, b), (b, c)):
            rx, ry = find(x), find(y)
            if rx != ry:
                parent[rx] = ry
    out = {}
    for t in idx:
        out.setdefault(find(TW[t][0]), []).append(t)
    return [np.array(v) for v in out.values()]


def main():
    path, kind, ax = sys.argv[1], sys.argv[2], sys.argv[3]
    outdir = sys.argv[4] if len(sys.argv) > 4 else None
    G = V.load(path)
    P, T = G["P"], G["T"]
    lo, hi = P.min(0), P.max(0)
    ext = hi - lo
    c = (lo + hi) / 2
    ia = 0 if ax == "X" else 2          # 長手
    il = 2 if ax == "X" else 0          # 左右
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    cen = (A + B + C) / 3
    cr = np.cross(B - A, C - A)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nrm = cr / np.maximum(2 * area[:, None], 1e-15)
    col = tri_colors(G)
    th, ts, tv = hsv(col)
    res = {"path": path, "kind": kind, "long_axis": ax, "ext": ext.tolist()}
    name = os.path.basename(path)
    print("== %s ｜ 長手 %s（%.4f）・左右 %s（%.4f）・高さ %.4f" % (name, ax, ext[ia], "XYZ"[il], ext[il], ext[1]))

    # ---- 傾き（全機）----
    w = area / area.sum()
    q = cen[:, [ia, 1]] - np.average(cen[:, [ia, 1]], axis=0, weights=w)
    cov = (q * w[:, None]).T @ q
    ev, evec = np.linalg.eigh(cov)
    v1 = evec[:, np.argmax(ev)]
    if v1[0] < 0:
        v1 = -v1
    pitch = float(np.degrees(np.arctan2(v1[1], v1[0])))
    res["pitch_deg"] = pitch
    res["eig_ratio"] = float(ev.max() / max(ev.min(), 1e-15))
    print("   傾き: 長手 × 高さの面の主軸 %+.1f°（+ = 長手の + の端が高い）・主軸の分散の比 %.2f ｜ 高さ ÷ 最長辺 %.3f" % (pitch, res["eig_ratio"], ext[1] / ext.max()))
    # 傾きの別の測り = 長手 × 高さの面で回して、外接の箱の高さがいちばん低くなる角（平たい機体なら水平の姿 ≒ 0°）
    Pa, Py = P[:, ia] - c[ia], P[:, 1] - c[1]
    best = None
    scan = []
    for dg in np.arange(-60.0, 60.01, 1.0):
        t = np.radians(dg)
        yy = Pa * np.sin(t) + Py * np.cos(t)          # + の角 = 長手の + の端を持ち上げる回し方
        aa = Pa * np.cos(t) - Py * np.sin(t)
        hgt = float(yy.max() - yy.min())
        scan.append((float(dg), hgt, float(aa.max() - aa.min())))
        if best is None or hgt < best[1]:
            best = (float(dg), hgt, float(aa.max() - aa.min()))
    res["minh_pitch"] = {"deg": best[0], "height": best[1], "long": best[2], "height_at_0": scan[60][1]}
    print("   傾き（別の測り）: 長手の + の端を %+.0f° 持ち上げると外接の箱の高さがいちばん低い（%.4f・0° では %.4f = %.0f%%）・そのときの長手 %.4f" % (
        best[0], best[1], scan[60][1], 100 * best[1] / scan[60][1], best[2]))

    def end_view(sgn, size=360):
        """長手の sgn の端を正面から（少し上から 7°）描く。戻り = 画・三角形の番号・左右の中央の画素の x"""
        a = np.zeros(3)
        a[ia] = 1.0
        d = -sgn * a + np.array([0, -0.12, 0])
        img, zb, tid, (cc, hw, r, u, dd) = V.render(G, d, (0, 1, 0), size=size, center=c, half=float(ext.max()) * 0.56,
                                                    light=(sgn * a[0] + 0.15, 0.9, sgn * a[2] + 0.15))
        return img, tid

    if kind == "defender":
        cry = is_crystal(th, ts, tv)
        res["crystal_area_frac"] = float(area[cry].sum() / area.sum())
        print("   結晶の三角形 %d（面積の %.1f%%）" % (cry.sum(), 100 * res["crystal_area_frac"]))
        # ① 両端を正面から: 中央の帯の結晶の画素
        e1 = {}
        for sgn in (+1, -1):
            img, tid = end_view(sgn)
            hh, ss, vv = hsv(img / 255.0)
            vis = tid >= 0
            cpx = vis & is_crystal(hh, ss, vv)
            xs = np.nonzero(vis)[1]
            x0, x1 = np.percentile(xs, 1), np.percentile(xs, 99)
            xm, wd = (x0 + x1) / 2, (x1 - x0)
            band = np.zeros_like(vis)
            band[:, int(xm - 0.12 * wd): int(xm + 0.12 * wd) + 1] = True
            e1["%+d" % sgn] = {"crystal_px": int(cpx.sum()), "crystal_px_center": int((cpx & band).sum()), "body_px": int(vis.sum()),
                               "body_px_center": int((vis & band).sum())}
            print("   ① カメラ %s%s（端を正面から）: 結晶の画素 %d（機体の画素の %.1f%%）・中央の帯（幅の 24%%）の結晶 %d（帯の機体の画素の %.1f%%）" % (
                "+" if sgn > 0 else "−", ax, cpx.sum(), 100 * cpx.sum() / vis.sum(), (cpx & band).sum(), 100 * (cpx & band).sum() / max(1, (vis & band).sum())))
            if outdir:
                o = img.copy()
                o[cpx & band] = (255, 40, 200)
                o[:, int(xm - 0.12 * wd)] = (255, 255, 0)
                o[:, int(xm + 0.12 * wd)] = (255, 255, 0)
                Image.fromarray(o).save(os.path.join(outdir, "%s_end%s%s_crystal.png" % (os.path.splitext(name)[0], "p" if sgn > 0 else "m", ax)))
        res["end_center_crystal"] = e1
        # ② 3D の中心線の帯
        band3 = cry & (np.abs(cen[:, il] - c[il]) < 0.10 * ext[il])
        if band3.any():
            gx = float(np.average(cen[band3, ia] - c[ia], weights=area[band3]))
            vids = np.unique(T[band3])
            tipp = float(P[vids, ia].max() - c[ia])
            tipm = float(P[vids, ia].min() - c[ia])
            res["center_crystal"] = {"n": int(band3.sum()), "area": float(area[band3].sum()), "centroid": gx, "tip_plus": tipp, "tip_minus": tipm,
                                     "half_len": float(ext[ia] / 2)}
            print("   ② 中心線の帯（左右 ±10%%）の結晶 三角形 %d・面積 %.5f ｜ 長手の重心 %+.4f（半長 %.4f の %+.0f%%）｜ いちばん先の結晶 +端 %+.4f・−端 %+.4f（半長 %.4f）" % (
                band3.sum(), area[band3].sum(), gx, ext[ia] / 2, 100 * gx / (ext[ia] / 2), tipp, tipm, ext[ia] / 2))
            # 長手の + と − の半分に在る中心線の結晶の面積
            ap = float(area[band3 & (cen[:, ia] > c[ia])].sum())
            am = float(area[band3 & (cen[:, ia] <= c[ia])].sum())
            res["center_crystal"]["area_plus_half"], res["center_crystal"]["area_minus_half"] = ap, am
            print("      中心線の結晶の面積: + の半分 %.5f ・ − の半分 %.5f（比 %.2f）" % (ap, am, ap / max(am, 1e-12)))
        # ③ 盾
        comps = weld_components(G, cry)
        comps.sort(key=lambda q: -area[q].sum())
        shields = []
        for q in comps[:4]:
            gc = np.average(cen[q], axis=0, weights=area[q]) - c
            outward = ((cen[q] - c) * nrm[q]).sum(1) > 0          # 外を向く面
            qo = q[outward]
            nm = np.average(nrm[qo], axis=0, weights=area[qo]) if len(qo) else np.zeros(3)
            vids = np.unique(T[q])
            top = P[vids][np.argmax(P[vids, 1])] - c
            shields.append({"n": int(len(q)), "area": float(area[q].sum()), "centroid": gc.tolist(), "outward_normal": nm.tolist(), "top_point": top.tolist()})
            print("   ③ 結晶の塊 三角形 %d・面積 %.5f（結晶の %.0f%%）｜ 重心 %s・外を向く面の法線の平均 %s・いちばん高い点 %s" % (
                len(q), area[q].sum(), 100 * area[q].sum() / area[cry].sum(), np.round(gc, 3), np.round(nm, 3), np.round(top, 3)))
        res["shields"] = shields
        # ③b 中心線の上の結晶の塊（重心の左右が幅の ±5% の内）を全部・長手の + / − の側ごとの面積（真ん中 ±10% の芯は別に数える）
        tot_c = float(area[cry].sum())
        cl = []
        for q in comps:
            gc = np.average(cen[q], axis=0, weights=area[q]) - c
            if abs(gc[il]) < 0.05 * ext[il] and area[q].sum() >= 0.002 * tot_c:
                vids = np.unique(T[q])
                cl.append({"n": int(len(q)), "area": float(area[q].sum()), "centroid": gc.tolist(),
                           "long_min": float(P[vids, ia].min() - c[ia]), "long_max": float(P[vids, ia].max() - c[ia])})
        half = ext[ia] / 2
        a_plus = sum(x["area"] for x in cl if x["centroid"][ia] > 0.10 * half)
        a_minus = sum(x["area"] for x in cl if x["centroid"][ia] < -0.10 * half)
        a_core = sum(x["area"] for x in cl if abs(x["centroid"][ia]) <= 0.10 * half)
        res["centerline_components"] = cl
        res["centerline_area"] = {"plus": a_plus, "minus": a_minus, "core": a_core}
        print("   ③b 中心線の上の結晶の塊（左右 ±5%%・結晶の面積の 0.2%% 以上）%d 個 ｜ 長手の + の側 %.5f（結晶の %.1f%%）・− の側 %.5f（%.1f%%）・芯（±10%%）%.5f" % (
            len(cl), a_plus, 100 * a_plus / tot_c, a_minus, 100 * a_minus / tot_c, a_core))
        for x in sorted(cl, key=lambda x: -x["area"]):
            print("      塊 三角形 %d・面積 %.5f・重心 %s・長手の範囲 %+.3f〜%+.3f" % (x["n"], x["area"], np.round(x["centroid"], 3), x["long_min"], x["long_max"]))
        # ④ 水平 8 方向の結晶の画素
        e4 = []
        for k in range(8):
            az = np.radians(45.0 * k)
            d = (-np.cos(az), -0.12, -np.sin(az))
            img, zb, tid, _ = V.render(G, d, (0, 1, 0), size=300, center=c, half=float(ext.max()) * 0.56, light=(-d[0], 0.6, -d[2]))
            hh, ss, vv = hsv(img / 255.0)
            vis = tid >= 0
            e4.append(int((vis & is_crystal(hh, ss, vv)).sum()))
        res["crystal_px_8dir"] = e4
        print("   ④ 水平 8 方向（カメラ +X・+X+Z・+Z・−X+Z・−X・−X−Z・−Z・+X−Z）の結晶の画素: %s" % e4)

    if kind == "support":
        sil = is_silver(th, ts, tv)
        res["silver_area_frac"] = float(area[sil].sum() / area.sum())
        comps = weld_components(G, sil)
        comps = [q for q in comps if area[q].sum() >= 0.002 * area.sum()]
        comps.sort(key=lambda q: -area[q].sum())
        print("   銀の三角形 %d（面積の %.1f%%）・塊（面積 ≥ 全体の 0.2%%）%d 個" % (sil.sum(), 100 * res["silver_area_frac"], len(comps)))
        sect = np.zeros(8)
        blades = []
        for q in comps:
            vids = np.unique(T[q])
            Q = P[vids]
            m0 = Q.mean(0)
            U, S_, Vt = np.linalg.svd(Q - m0, full_matrices=False)
            axv = Vt[0]
            t = (Q - m0) @ axv
            L = t.max() - t.min()
            if L < 0.04 * ext.max():
                continue
            def spread(sel):
                R = (Q[sel] - m0) - np.outer(t[sel], axv)
                return float(np.linalg.norm(R, axis=1).max()) if sel.any() else 0.0
            sp = spread(t >= t.max() - 0.15 * L)
            sm = spread(t <= t.min() + 0.15 * L)
            tipdir = axv if sp < sm else -axv
            tipv = Q[np.argmax((Q - m0) @ tipdir)] - c
            hz = np.array([tipdir[0], tipdir[2]])
            if np.linalg.norm(hz) < 1e-6:
                continue
            az = float(np.degrees(np.arctan2(hz[1], hz[0])) % 360)      # 0 = +X・90 = +Z
            k = int(((az + 22.5) % 360) // 45)
            wgt = float(area[q].sum())
            sect[k] += wgt
            blades.append({"area": wgt, "len": float(L), "tip_dir": tipdir.tolist(), "az": az, "tip_point": tipv.tolist(),
                           "end_ratio": float(max(sp, sm) / max(min(sp, sm), 1e-9)), "elev_deg": float(np.degrees(np.arcsin(np.clip(tipdir[1], -1, 1))))})
        names = ["+X", "+X+Z", "+Z", "−X+Z", "−X", "−X−Z", "−Z", "+X−Z"]
        tot = sect.sum()
        print("   ① 刃（銀の塊・長さ ≥ 最長辺の 4%%）%d 枚 ｜ 先の向き（水平へ落とした方位・面積の重み）: %s" % (
            len(blades), "・".join("%s %.0f%%" % (names[i], 100 * sect[i] / tot) for i in range(8) if sect[i] > 0)))
        for b in sorted(blades, key=lambda b: -b["area"])[:10]:
            print("      刃 面積 %.5f・長さ %.3f・先の向き %s（方位 %.0f°・仰角 %+.0f°）・両端の断面の比 %.1f・先の点 %s" % (
                b["area"], b["len"], np.round(b["tip_dir"], 2), b["az"], b["elev_deg"], b["end_ratio"], np.round(b["tip_point"], 3)))
        res["blades"] = blades
        res["blade_sectors"] = {names[i]: float(sect[i] / tot) for i in range(8)}
        # 長手の ± の半分ずつ: 先が + を向く刃の面積・− を向く刃の面積
        fa = sum(b["area"] for b in blades if b["tip_dir"][ia] > 0)
        ba = sum(b["area"] for b in blades if b["tip_dir"][ia] <= 0)
        res["blade_plus_minus"] = (fa, ba)
        print("   先が長手の + を向く刃の面積 %.5f ・ − を向く刃 %.5f（比 %.2f）" % (fa, ba, fa / max(ba, 1e-12)))
        # ② いちばん先の銀の点
        vids = np.unique(T[sil])
        tp, tm = float(P[vids, ia].max() - c[ia]), float(P[vids, ia].min() - c[ia])
        res["silver_tip"] = (tp, tm)
        print("   ② いちばん先の銀の点: +端 %+.4f・−端 %+.4f（半長 %.4f）" % (tp, tm, ext[ia] / 2))
        if outdir:
            for sgn in (+1, -1):
                img, tid = end_view(sgn)
                hh, ss, vv = hsv(img / 255.0)
                o = img.copy()
                o[(tid >= 0) & is_silver(hh, ss, vv)] = (255, 40, 200)
                Image.fromarray(o).save(os.path.join(outdir, "%s_end%s%s_silver.png" % (os.path.splitext(name)[0], "p" if sgn > 0 else "m", ax)))
    if outdir:
        with open(os.path.join(outdir, "%s_front8.json" % os.path.splitext(name)[0]), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
