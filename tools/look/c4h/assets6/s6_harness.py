# -*- coding: utf-8 -*-
"""C-4H 段 6: 影の写しの kit で、設計を建てて cc_stage5 → cc_stage6 だけを回す（書き出さない）。置き方の行・物差しの行・残りの写しの数と、置いた後の幾何の検算:
   ① 受けの塔の積み（段の継ぎ目・頂 = 葉の下面・差し渡し）② E16 の距離（設計の柱・網）と、葉が立った姿で E16 の下に何があるか
   ③ E8 の肋の下の距離（結晶の網・光の輪 B・受け）④ E11 の置いた後の物差し + 葉の先からの出 ⑤ E18 = 腕の振れの全域（0〜36°）の食い合い
   ⑥ E19 = 背の面と葉の横の面・腕の端の面の距離
   py -3 -X utf8 s6_harness.py <影の根> <scratch の作業 dir> [出力 json]"""
import contextlib, io, json, math, os, sys, time
SH, WORK = sys.argv[1], sys.argv[2]
OUTJ = sys.argv[3] if len(sys.argv) > 3 else None
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_stage6 as S6  # noqa: E402
import cc_stage2 as S2  # noqa: E402
import c2n_kit as K  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
assert os.path.normcase(S2.KI.OUT_SUB).startswith(os.path.normcase(SH)), "🔴 影の写しの conform を読んでいない"
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
    gen = os.path.join(WORK, "harness_gen")
    os.makedirs(gen, exist_ok=True)
    crys2 = C2.build_all(B, gen)          # CORE2・CRYSTAL2（結晶 v2 の見え）を B.M へ（E16 の距離に使う）
print("design built + 結晶 v2 %.0fs ・ obox の記録 %d ・ 結晶 v2 の類 %s" % (time.time() - t0, len(B.obox_rec), sorted((crys2.get("classes") or {}).keys())))
r5 = S5.build(B)
res = S6.build(B, r5)
for ln in res["lines"]:
    print(ln)
vl, bad = S6.verify(B, res)
for ln in vl:
    print(ln)
print("段 6 の検算の外 = %d" % bad)
rest = S6.make_rest(B, res, K)
for c_, v_ in rest.items():
    print("残りの写し %s: 元 %s %d − 除く %d = %d" % (c_, v_["src"], v_["src_tris"], v_["dropped"], v_["tris"]))
out = {"lines": res["lines"] + vl, "report": res["report"], "rest": {k: {kk: vv for kk, vv in v.items()} for k, v in rest.items()}}
inst = res["instances"]
dm = B._design_mod
P = dm.P

# ---- ① 受けの塔の積み
print()
for r in res["report"]["pier"]:
    segs = [i for i in inst[r["i0"]: r["i0"] + len(r["parts"])]]
    zs = [(S5.world_tris(i)[:, :, 2].min(), S5.world_tris(i)[:, :, 2].max()) for i in segs]
    gaps = [zs[j + 1][0] - zs[j][1] for j in range(len(zs) - 1)]
    b = next(b for b in B.boxes if b["name"] == r["name"])
    cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
    W = np.concatenate([S5.world_tris(i).reshape(-1, 3) for i in segs])
    du, dv = (W[:, 0] - b["x"]) * cs + (W[:, 1] - b["y"]) * sn, -(W[:, 0] - b["x"]) * sn + (W[:, 1] - b["y"]) * cs
    widths = []
    for i in segs:
        Wi = S5.world_tris(i).reshape(-1, 3)
        z0, z1 = Wi[:, 2].min(), Wi[:, 2].max()
        def wat(f0, f1):
            m = (Wi[:, 2] >= z0 + f0 * (z1 - z0)) & (Wi[:, 2] <= z0 + f1 * (z1 - z0))
            a = (Wi[m, 0] - b["x"]) * cs + (Wi[m, 1] - b["y"]) * sn
            return float(np.ptp(a))
        widths.append((round(wat(0.0, 0.05), 2), round(wat(0.95, 1.0), 2)))
    print("受けの塔 %s: 段 %d・底 z %.3f・頂 z %.3f（箱 %.2f〜%.2f）・継ぎ目のすき間 %s m ｜ 箱の局所 L %.2f〜%.2f / T %.2f〜%.2f（箱 ±%.1f）｜ 段ごとの幅（底, 頂）m %s" % (
        r["name"], len(segs), zs[0][0], zs[-1][1], b["z"], b["z"] + b["H"], ", ".join("%+.4f" % g for g in gaps), du.min(), du.max(), dv.min(), dv.max(), b["L"] / 2, widths))
    out.setdefault("pier_check", []).append({"name": r["name"], "z": [zs[0][0], zs[-1][1]], "gaps": gaps, "L": [float(du.min()), float(du.max())], "T": [float(dv.min()), float(dv.max())], "widths": widths})

# ---- ② E16: 葉が立った姿のとき E16 の下に何があるか（走れる面のラスタの頂 = 床）
R = B.raster(res=1.0)
for i in [i for i in inst if i["key"] == S6.KEY_CORBEL]:
    W = S5.world_tris(i).reshape(-1, 3)
    cx, cy = W[:, 0].mean(), W[:, 1].mean()
    ii, jj = int((cx - R["x0"]) / R["res"]), int((cy - R["y0"]) / R["res"])
    top = float(R["top"][jj, ii]) if 0 <= ii < R["nx"] and 0 <= jj < R["ny"] and R["cnt"][jj, ii] > 0 else None
    print("E16 %s: 底 z %.2f・頂 z %.2f・中心 (%.1f, %.1f) r %.1f ｜ 真下の走れる面 %s → 葉が立った姿では E16 の底が床の %s 上に浮く" % (
        i["name"], W[:, 2].min(), W[:, 2].max(), cx, cy, math.hypot(cx, cy), ("z %.2f" % top) if top is not None else "無し（盤面の外）",
        ("%.2fm" % (W[:, 2].min() - top)) if top is not None else "?"))
    out.setdefault("e16_float", []).append({"name": i["name"], "bottom": float(W[:, 2].min()), "floor": top})

# ---- ③ E8: 肋の下の距離（結晶の網・光の輪 B）・受けの上
ribs = [i for i in inst if i["key"] == S6.KEY_RIB]
for cls in ("CORE", "CORE2", "MARK", "MARK2", "CRYSTAL", "CRYSTAL2"):
    m = B.M.get(cls)
    if m is None or not len(m.I):
        continue
    best = None
    for i in ribs:
        W = S5.world_tris(i)
        if math.hypot(W[:, :, 0].mean(), W[:, :, 1].mean()) > 70.0:
            continue
        d_, n_ = S6.min_dist_mesh(W, m.P, m.I, margin=6.0)
        if d_ is not None and (best is None or d_ < best[0]):
            best = (d_, i["name"])
    print("E8 肋（r ≤ 70 の物）→ %s: 最短 %s" % (cls, ("%.2fm（%s）" % best) if best else "> 6m"))
    out.setdefault("e8_clear", {})[cls] = best

# ---- ④ E11: 葉の先からの出（反対側 = +u）
for r in res["report"]["buffer"]:
    o = r["obox"]
    W = np.concatenate([S5.world_tris(i).reshape(-1, 3) for i in inst[r["i0"]: r["i0"] + r["n"]]])
    du = (W - np.asarray(o["c"])) @ np.asarray(o["u"])
    dvv = (W - np.asarray(o["c"])) @ np.asarray(o["v"])
    dw = (W - np.asarray(o["c"])) @ np.asarray(o["w"])
    print("E11 %s: 箱の局所 u（葉の先の向き）%.2f〜%.2f（箱 ±%.2f = 葉の先の端 +%.2f）→ 葉の先の外へ %.2fm 出る ｜ v %.2f〜%.2f（箱 ±%.1f）｜ 高さ（床板の上面から）%.2f〜%.2f" % (
        r["bridge"], du.min(), du.max(), o["h"][0], o["h"][0], du.max() - o["h"][0], dvv.min(), dvv.max(), o["h"][1], dw.min() + o["h"][2], dw.max() + o["h"][2]))
    out.setdefault("e11_over", []).append({"bridge": r["bridge"], "over_tip": float(du.max() - o["h"][0]), "v": [float(dvv.min()), float(dvv.max())]})

# ---- ⑤ E18: 腕の振れ（0〜36°）の全域の食い合い
def rot_about(Pts, piv, axis, deg):
    a = math.radians(deg)
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    v = Pts - np.asarray(piv)
    return v * math.cos(a) + np.cross(k, v) * math.sin(a) + np.outer(v @ k, k) * (1 - math.cos(a)) + np.asarray(piv)


def samples(Wt):
    A, B_, C = Wt[:, 0], Wt[:, 1], Wt[:, 2]
    return np.concatenate([A, B_, C, (A + B_) / 2, (B_ + C) / 2, (C + A) / 2, (A + B_ + C) / 3])


towers = [i for i in r5["instances"] if i["key"] == "CC_TB_TOWER_01"]
beams = [i for i in r5["instances"] if i["key"] == S6.KEY_BEAM]
print()
for pv in res["report"]["pivot"]:
    br = next(b for b in B.bridges if b["name"] == pv["bridge"])
    # QuatFor(Br, Δ) = 軸 AxisUE（盤面の軸の y を反転）まわりに −Δ（UE）= 盤面の軸 axis まわりに +Δ（右ねじ）。葉が立つ向き = 盤面の右ねじ（export_ue の _rot_about と同じ）
    ax = np.array([br["axis"][0], br["axis"][1], 0.0])
    ax /= np.linalg.norm(ax)
    Pv = np.asarray(pv["pv"])
    side_beams = [i for i in beams if math.hypot(i["x"] - br["pivot"][0], i["y"] - br["pivot"][1]) <= 60 and ((((i["x"] - br["pivot"][0]) * ax[0] + (i["y"] - br["pivot"][1]) * ax[1]) >= 0) == (pv["side"] == 1))]
    Wb = np.concatenate([samples(S5.world_tris(i)) for i in side_beams])
    e18 = next(i for i in inst if i["name"] == "pivot_%s_%d" % (pv["bridge"], pv["side"]))
    W18 = S5.world_tris(e18)
    tw = [i for i in towers if math.hypot(i["x"] - Pv[0], i["y"] - Pv[1]) < 3.0]
    Wt = np.concatenate([S5.world_tris(i) for i in tw])
    # E18 の局所: u = 軸 ax・v = 受け口の向き（水平で ax に直交）・z
    vdir = np.cross([0.0, 0.0, 1.0], ax)
    def to_loc(X):
        d = X - Pv
        return np.stack([d @ ax, d @ vdir, X[..., 2] if X.ndim == 2 else X[..., 2]], -1)
    L18 = to_loc(W18.reshape(-1, 3)).reshape(W18.shape)
    ulo, uhi, vlo, vhi = L18[:, :, 0].min(), L18[:, :, 0].max(), L18[:, :, 1].min(), L18[:, :, 1].max()
    import cc_face_fit as FF
    N = FF.N
    lo, hi = np.array([ulo, vlo, L18[:, :, 2].min()]), np.array([uhi, vhi, L18[:, :, 2].max()])
    mp = FF.depth_maps(L18, lo, hi)
    top18 = np.where(np.isfinite(mp[2][1]), lo[2] + mp[2][1] * (hi[2] - lo[2]), np.nan)        # E18 の上から見た頂の高さ（u, v の格子）
    Lt = to_loc(Wt.reshape(-1, 3)).reshape(Wt.shape)
    mpt = FF.depth_maps(Lt, lo, hi)
    topt = np.where(np.isfinite(mpt[2][1]), lo[2] + mpt[2][1] * (hi[2] - lo[2]), np.nan)       # 塔の頂の高さ（同じ格子）
    rows = []
    for dlt in (0.0, 6.0, 12.0, 18.0, 24.0, 30.0, 36.0):
        Wr = rot_about(Wb, Pv, ax, dlt)
        Lr = to_loc(Wr)
        inu = (Lr[:, 0] > ulo) & (Lr[:, 0] < uhi) & (Lr[:, 1] > vlo) & (Lr[:, 1] < vhi)
        q = Lr[inu]
        iu = np.clip(((q[:, 0] - ulo) / (uhi - ulo) * N).astype(int), 0, N - 1)
        iv = np.clip(((q[:, 1] - vlo) / (vhi - vlo) * N).astype(int), 0, N - 1)
        t18 = top18[iu, iv]
        tt = topt[iu, iv]
        pen = np.where(np.isfinite(t18), t18 - q[:, 2], -1.0)                 # > 0 = 腕の点が E18 の頂の面より下 = E18 の中
        vis = pen > 0.0
        hid = vis & np.isfinite(tt) & (q[:, 2] < tt)                          # 塔の頂の面より下（塔の中 = 見えない）
        wall_half = 0.5 * pv["chan_in"]
        lat = float(np.abs(Lr[(Lr[:, 1] > vlo) & (Lr[:, 1] < vhi), 0]).max()) if ((Lr[:, 1] > vlo) & (Lr[:, 1] < vhi)).any() else float("nan")
        rows.append({"dlt": dlt, "arm_deg": -12.0 + dlt, "pts_in_footprint": int(inu.sum()), "pen_pts": int(vis.sum()), "pen_max": float(pen.max()) if len(pen) else 0.0,
                     "pen_visible_pts": int((vis & ~hid).sum()), "pen_visible_max": float(pen[vis & ~hid].max()) if (vis & ~hid).any() else 0.0,
                     "lat_max": lat, "wall_in": wall_half})
    out.setdefault("e18_swing", []).append({"bridge": pv["bridge"], "side": pv["side"], "rows": rows})
    print("E18 %s 側 %d（×%.2f・受け口の内法 %.2fm・軸の頭 z %.2f・受け口の底 z %.2f・塔の頂 z %.2f）:" % (pv["bridge"], pv["side"], pv["scale"], pv["chan_in"], pv["pin_z"], pv["floor_z"], float(np.nanmax(topt))))
    for r_ in rows:
        print("   腕 %+5.1f°（振れ %4.1f°）: E18 の足跡の内の腕の点 %5d・E18 の中へ入る点 %5d（最大 %.2fm）・そのうち塔の頂より上 = 見える %5d（最大 %.2fm）・腕の横の最大 %.2fm（壁の内の面 %.2fm）" % (
            r_["arm_deg"], r_["dlt"], r_["pts_in_footprint"], r_["pen_pts"], r_["pen_max"], r_["pen_visible_pts"], r_["pen_visible_max"], r_["lat_max"], r_["wall_in"]))

# ---- ⑥ E19: 背の面の距離
for r in res["report"]["eye"]:
    for tag in ("leaf", "arm"):
        i = next(i for i in inst if i["name"] == "eye_%s_%d_%s" % (r["bridge"], r["side"], tag))
        W = S5.world_tris(i).reshape(-1, 3)
        if tag == "leaf":
            ax = np.array([*next(b for b in B.bridges if b["name"] == r["bridge"])["axis"][:2], 0.0])
            ax /= np.linalg.norm(ax)
            sg = 1.0 if r["side"] == 1 else -1.0
            att = np.asarray(r["att"])
            face = att - ax * sg * 0.05
            d = (W - face) @ (ax * sg)
            print("E19 %s 側 %d 葉: 背の面 = 葉の横の面から %+.3fm・出 %.2fm・目環の中心の高さ ≈ 留め点 z %.2f（資産の底 %.2f・頂 %.2f）" % (
                r["bridge"], r["side"], d.min(), d.max(), att[2], W[:, 2].min(), W[:, 2].max()))
        else:
            ind = np.asarray(r["indir"])
            d = (W - np.asarray(r["inend"])) @ ind
            print("E19 %s 側 %d 腕: 背の面 = 腕の内の端の面から %+.3fm・出 %.2fm（腕の内の端 z %.2f・資産 z %.2f〜%.2f）" % (
                r["bridge"], r["side"], d.min(), d.max(), r["inend"][2], W[:, 2].min(), W[:, 2].max()))
if OUTJ:
    json.dump(out, io.open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
