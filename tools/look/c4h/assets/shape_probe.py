# -*- coding: utf-8 -*-
"""C-4H: what was actually generated (read only on the raws).
   - silhouettes (front = long x H, side = short x H, top = long x short): coverage fraction of the bbox, hole fraction inside the hull per row
   - width profile by height (for mesas and piers): extent of long / short axis in 10 height bands
   PNGs go to scratch only."""
import io, json, os, sys
import numpy as np
from PIL import Image
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_intake as KI

N = 256


def raster(U, V, T, n=N):
    """coverage mask of triangles projected to (U, V) in [0,1]^2 (row 0 = V max)"""
    M = np.zeros((n, n), bool)
    Ui, Vi = U * (n - 1), V * (n - 1)
    for a, b, c in T:
        x0, y0, x1, y1, x2, y2 = Ui[a], Vi[a], Ui[b], Vi[b], Ui[c], Vi[c]
        xa, xb = int(np.floor(min(x0, x1, x2))), int(np.ceil(max(x0, x1, x2)))
        ya, yb = int(np.floor(min(y0, y1, y2))), int(np.ceil(max(y0, y1, y2)))
        if xb - xa <= 1 and yb - ya <= 1:
            M[n - 1 - min(n - 1, max(0, int(round(y0)))), min(n - 1, max(0, int(round(x0))))] = True
            continue
        xs = np.arange(max(0, xa), min(n - 1, xb) + 1)
        ys = np.arange(max(0, ya), min(n - 1, yb) + 1)
        if not len(xs) or not len(ys):
            continue
        X, Y = np.meshgrid(xs, ys)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d
        w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
        w2 = 1 - w0 - w1
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        M[n - 1 - Y[ins], X[ins]] = True
    return M


def holes(M):
    """per row: cells between the leftmost and rightmost covered cell that are not covered (= see-through inside the outline). returns fraction of hull cells that are holes"""
    hull = hole = 0
    for r in M:
        idx = np.flatnonzero(r)
        if len(idx) >= 2:
            span = idx[-1] - idx[0] + 1
            hull += span
            hole += span - len(idx)
    return hole / max(1, hull), hull / M.size


def probe(group, fname, tag):
    P, T = KI.geometry(*KI.read_glb(os.path.join(KI.RAW_ROOT, group, fname))[:2])
    P = np.array(P, np.float64)
    T = np.array(T, np.int64)
    lo, hi = P.min(0), P.max(0)
    e = hi - lo
    la, sa = (0, 2) if e[0] >= e[2] else (2, 0)
    L = (P[:, la] - lo[la]) / e[la]
    S = (P[:, sa] - lo[sa]) / e[sa]
    H = (P[:, 1] - lo[1]) / e[1]
    out = {"key": tag, "long_axis": "XZ"[la // 2], "ext_long": float(e[la]), "ext_short": float(e[sa]), "ext_h": float(e[1])}
    for nm, (U, V) in (("front_longxH", (L, H)), ("side_shortxH", (S, H)), ("top_longxshort", (L, S))):
        M = raster(U, V, T)
        hf, hullf = holes(M)
        out[nm] = {"cover": float(M.mean()), "hole_in_hull": float(hf), "hull": float(hullf)}
        Image.fromarray((~M).astype(np.uint8) * 255).resize((N * 2, N * 2), Image.NEAREST).save(os.path.join(HERE, "sil_%s_%s.png" % (tag, nm)))
    # width profile by height (10 bands): extents of the triangle vertices in the band (triangles crossing the band counted by their vertices + edge samples)
    A, B_, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    samp = np.concatenate([P] + [(A * (1 - t) + B_ * t) for t in (0.25, 0.5, 0.75)] + [(B_ * (1 - t) + C * t) for t in (0.25, 0.5, 0.75)] + [(C * (1 - t) + A * t) for t in (0.25, 0.5, 0.75)])
    hh = (samp[:, 1] - lo[1]) / e[1]
    prof = []
    for k in range(10):
        m = (hh >= k / 10.0) & (hh < (k + 1) / 10.0 + (1e-9 if k == 9 else 0))
        if m.sum() < 3:
            prof.append(None)
            continue
        q = samp[m]
        prof.append((float((q[:, la].max() - q[:, la].min()) / e[1]), float((q[:, sa].max() - q[:, sa].min()) / e[1]),
                     float(((q[:, la].max() + q[:, la].min()) / 2 - (lo[la] + hi[la]) / 2) / e[1]), float(((q[:, sa].max() + q[:, sa].min()) / 2 - (lo[sa] + hi[sa]) / 2) / e[1])))
    out["profile_per_H"] = prof
    # top flatness: share of the top-view footprint whose highest surface is within 3% / 10% of the top
    return out, (P, T, lo, e, la, sa)


def main():
    res = {}
    for g, f in (("halo", "CC_CAUSEWAY_PIER_M01.glb"), ("halo", "CC_CAUSEWAY_PIER_M02.glb"), ("halo", "CC_CAUSEWAY_PIER_N01.glb"), ("halo", "CC_CAUSEWAY_PIER_N02.glb"),
                 ("halo", "CC_AQUEDUCT_PIER_02.glb"), ("far", "CC_MESA_02.glb"), ("far", "CC_MESA_01.glb"), ("far", "CC_MESA_03.glb"), ("far", "CC_MESA_04.glb")):
        tag = os.path.splitext(f)[0].upper()
        o, _ = probe(g, f, tag)
        res[tag] = o
        print("%s  long %.3f short %.3f H %.3f (long axis %s)" % (tag, o["ext_long"], o["ext_short"], o["ext_h"], o["long_axis"]))
        for nm in ("front_longxH", "side_shortxH", "top_longxshort"):
            v = o[nm]
            print("   %-16s cover of bbox %.1f%% | see-through inside the outline %.1f%%" % (nm, 100 * v["cover"], 100 * v["hole_in_hull"]))
        print("   width / H by height band (bottom -> top): long " + " ".join(("%.2f" % p[0]) if p else "-" for p in o["profile_per_H"]))
        print("                                             short " + " ".join(("%.2f" % p[1]) if p else "-" for p in o["profile_per_H"]))
    json.dump(res, io.open(os.path.join(HERE, "shape_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
