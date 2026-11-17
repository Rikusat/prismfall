# -*- coding: utf-8 -*-
"""C-4H 段 4: 影の写しの kit で、設計を建てて cc_stage5 だけを回す（書き出さない）。置き方の行・物差しの行・残りの写しの数と、置いた後の幾何の検算:
   ① 腕の 3 節の両端が仮の形の芯（a_out → a_in）に載るか ② 重りの輪の頂と腕の下面 ③ 小屋の底 = 床・頂 = 前の箱の頂 ④ 受け台の底 = 水道橋の上（z 12）・頂 = 葉の下面
   ⑤ 塔の 3 段の積み（段の継ぎ目のすき間・頂 = 26.05）
   py -3 -X utf8 s5_harness.py <影の根>"""
import contextlib, io, json, math, os, sys, time
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import c2n_kit as K  # noqa: E402
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
print("design built %.0fs ・ obox の記録 %d（PH_STONE %d・BR_* %d）" % (time.time() - t0, len(B.obox_rec), sum(1 for o in B.obox_rec if o["cls"] == "PH_STONE"),
                                                                 sum(1 for o in B.obox_rec if (o["cls"] or "").startswith("BR_"))))
res = S5.build(B)
for ln in res["lines"]:
    print(ln)
lines, ra, rb, bad = S5.verify(res)
for ln in lines:
    print(ln)
for r in ra:
    print("   帯 1.01: %s %s p5 %+.1f p95 %+.1f 平均 %.1f 端 %s %s" % (r[0], r[1], r[2], r[3], r[4], ("%+.1f / %+.1f" % r[5]) if r[5] else "—", "✅" if r[6] else "🔴"))
for r in rb:
    print("   帯 1.41: %s %s p5 %+.1f p95 %+.1f 平均 %.1f 端 %s %s" % (r[0], r[1], r[2], r[3], r[4], ("%+.1f / %+.1f" % r[5]) if r[5] else "—", "✅" if r[6] else "🔴"))
print("物差しの外 = %d" % bad)
rest = S5.make_rest(B, res, K)
print("残りの写し:", json.dumps(rest, ensure_ascii=False))
# ---- 置いた後の幾何の検算（18 の写像 = UE の Rotator の行列で頂点を盤面へ）
inst = res["instances"]
obs = [o for o in B.obox_rec if o["cls"] == "PH_STONE"]
beams = [o for o in obs if abs(o["h"][1] - 0.8) < 0.02 and o["h"][0] > 5]
print()
for k, o in enumerate(beams):
    a_out = np.array([o["c"][q] - o["u"][q] * o["h"][0] for q in range(3)])
    a_in = np.array([o["c"][q] + o["u"][q] * o["h"][0] for q in range(3)])
    W = np.concatenate([S5.world_tris(i).reshape(-1, 3) for i in inst if i["name"].startswith("beam_%d_" % k)])
    u = np.array(o["u"])
    t = (W - a_out) @ u
    perp = W - a_out - np.outer(t, u)
    wv = np.array(o["w"])
    vv = np.array(o["v"])
    print("腕 %d: 芯の向きの範囲 %.2f〜%.2fm（仮の形 0〜%.2f）・芯からの上下 %.2f〜%.2fm・左右 %.2f〜%.2fm ｜ pitch %s" % (
        k, t.min(), t.max(), 2 * o["h"][0], (perp @ wv).min(), (perp @ wv).max(), (perp @ vv).min(), (perp @ vv).max(),
        sorted({round(i.get("pitch", 0.0), 2) for i in inst if i["name"].startswith("beam_%d_" % k)})))
    # 重り（真下）
    cws = [i for i in inst if i["key"] == S5.KEY_CW and math.hypot(i["x"] - a_out[0], i["y"] - a_out[1]) < 3.0]
    for i in cws:
        Wc = S5.world_tris(i).reshape(-1, 3)
        near = W[np.hypot(W[:, 0] - a_out[0], W[:, 1] - a_out[1]) < 1.5]
        print("   重り: 頂 z %.2f・底 z %.2f・水平の差し渡し %.2f × %.2fm ｜ 腕の外の端の真上 1.5m の内の腕の頂点の最も低い z %.2f（= 輪の頂が腕へ %+.2fm 入る）" % (
            Wc[:, 2].max(), Wc[:, 2].min(), np.ptp(Wc[:, 0]), np.ptp(Wc[:, 1]), near[:, 2].min(), Wc[:, 2].max() - near[:, 2].min()))
for b in [b for b in B.boxes if b["base"].startswith("tb_winch_")]:
    W = np.concatenate([S5.world_tris(i).reshape(-1, 3) for i in inst if i["key"] == S5.KEY_WINCH and math.hypot(i["x"] - b["x"], i["y"] - b["y"]) < 3]).reshape(-1, 3)
    cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
    du, dv = (W[:, 0] - b["x"]) * cs + (W[:, 1] - b["y"]) * sn, -(W[:, 0] - b["x"]) * sn + (W[:, 1] - b["y"]) * cs
    print("小屋 %s: 底 z %.3f・頂 z %.3f（前の箱の頂 %.2f）・箱の局所 L %.2f〜%.2f / T %.2f〜%.2f（箱 ±%.1f / ±%.1f）" % (b["name"], W[:, 2].min(), W[:, 2].max(), b["z"] + b["H"], du.min(), du.max(), dv.min(), dv.max(), b["L"] / 2, b["T"] / 2))
for b in [b for b in B.boxes if b["base"].startswith("tb_saddle_")]:
    W = np.concatenate([S5.world_tris(i).reshape(-1, 3) for i in inst if i["key"] == S5.KEY_SADDLE and math.hypot(i["x"] - b["x"], i["y"] - b["y"]) < 8]).reshape(-1, 3)
    cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
    du, dv = (W[:, 0] - b["x"]) * cs + (W[:, 1] - b["y"]) * sn, -(W[:, 0] - b["x"]) * sn + (W[:, 1] - b["y"]) * cs
    print("受け台 %s: 底 z %.3f・頂 z %.3f（前の箱 %.2f〜%.2f）・箱の局所 L（半径）%.2f〜%.2f / T（葉の幅）%.2f〜%.2f（箱 ±%.1f / ±%.1f）" % (
        b["name"], W[:, 2].min(), W[:, 2].max(), b["z"], b["z"] + b["H"], du.min(), du.max(), dv.min(), dv.max(), b["L"] / 2, b["T"] / 2))
for b in [b for b in B.boxes if b["base"].startswith("tb_tower_") and not b["base"].startswith("tb_tower_foot")]:
    segs = sorted([i for i in inst if i["key"] == S5.KEY_TOWER and math.hypot(i["x"] - b["x"], i["y"] - b["y"]) < 3], key=lambda i: i["z"])
    zs = [(S5.world_tris(i)[:, :, 2].min(), S5.world_tris(i)[:, :, 2].max()) for i in segs]
    gaps = [zs[j + 1][0] - zs[j][1] for j in range(len(zs) - 1)]
    print("塔 %s: 段 %d・底 z %.3f・頂 z %.3f（箱の頂 %.2f）・継ぎ目のすき間 %s m" % (b["name"], len(segs), zs[0][0], zs[-1][1], b["z"] + b["H"], ", ".join("%+.4f" % g for g in gaps)))
