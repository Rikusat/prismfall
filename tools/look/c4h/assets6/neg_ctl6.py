# -*- coding: utf-8 -*-
"""C-4H 段 6: 陰性対照（わざと外すと止まる / 鳴る）。影の写しの kit で設計を 1 回建て、同じプロセスの中で外し方ごとに cc_stage6 を回す（書き出さない）。
   ① E11 車止めを 0.20m 採取台の側へずらす → [S6-RULER] が 🔴（建てない道）② E16 を光の輪 B の内へ寄せる（CORBEL_GAP_M = −6）→ [S6-E16] が 🔴
   ③ 肋の obox の記録を 1 つ消す → 止まる ④ 段 5 の腕の節を 1 つ消す → 索の端を出せず止まる ⑤ E11 の物差しの帯を壊す（長さ 18 → 6 = 3 個の数で）→ 止まる
   ⑥ 対照（外さない）→ 鳴らない
   py -3 -X utf8 neg_ctl6.py <影の根> <scratch の作業 dir>"""
import contextlib, copy, io, os, sys
SH, WORK = sys.argv[1], sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_stage6 as S6  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
    gen = os.path.join(WORK, "neg_gen")
    os.makedirs(gen, exist_ok=True)
    C2.build_all(B, gen)
r5 = S5.build(B)


def run(label, fn):
    try:
        out = fn()
        print("[NEG6] %s → %s" % (label, out))
    except SystemExit as e:
        print("[NEG6] %s → 止まった ✅（%s）" % (label, str(e)[:160]))
    except AssertionError as e:
        print("[NEG6] %s → 止まった（assert）✅（%s）" % (label, str(e)[:160]))


def base():
    res = S6.build(B, r5)
    lines, bad = S6.verify(B, res)
    return "検算の外 %d %s ｜ %s" % (bad, "✅（対照 = 鳴らない）" if bad == 0 else "🔴", " ／ ".join(l[:90] for l in lines if "E11" in l or "corbel_SE" in l))


def e11_shift():
    res = S6.build(B, r5)
    for r in res["report"]["buffer"]:
        u = np.asarray(r["obox"]["u"])
        for i in res["instances"][r["i0"]: r["i0"] + r["n"]]:
            i["x"] -= 0.20 * u[0]
            i["y"] -= 0.20 * u[1]
            i["z"] -= 0.20 * u[2]
    lines, bad = S6.verify(B, res)
    return "検算の外 %d %s ｜ %s" % (bad, "✅（鳴った）" if bad else "🔴 鳴らない", " ／ ".join(l[:120] for l in lines if "E11" in l))


def e16_in():
    g0 = S6.CORBEL_GAP_M
    try:
        S6.CORBEL_GAP_M = -6.0
        res = S6.build(B, r5)
        lines, bad = S6.verify(B, res)
    finally:
        S6.CORBEL_GAP_M = g0
    return "検算の外 %d %s ｜ %s" % (bad, "✅（鳴った）" if bad else "🔴 鳴らない", " ／ ".join(l[:160] for l in lines if "E16" in l))


def rib_drop():
    saved = B.obox_rec
    try:
        k = next(j for j, o in enumerate(saved) if o.get("cls") == "BR_SE_LEAFV" and abs(o["h"][1] - 5.0) < 0.02)
        B.obox_rec = saved[:k] + saved[k + 1:]
        S6.build(B, r5)
    finally:
        B.obox_rec = saved
    return "🔴 止まらなかった"


def beam_drop():
    r5b = dict(r5)
    beams = [j for j, i in enumerate(r5["instances"]) if i["key"] == S6.KEY_BEAM]
    r5b["instances"] = [i for j, i in enumerate(r5["instances"]) if j != beams[0]]
    S6.build(B, r5b)
    return "🔴 止まらなかった"


def e11_slot():
    s0 = S6.BUFFER_SLOT
    try:
        S6.BUFFER_SLOT = ("胸壁", 6.0, 0.6, 1.6, 1)        # 長さ 6 = 物差しの選ぶ数が変わるが、置く箱は 18m = 置いた後の物差しが鳴るか / 物差しが外れて止まるか
        res = S6.build(B, r5)
        lines, bad = S6.verify(B, res)
        return "検算の外 %d %s ｜ %s" % (bad, "✅（鳴った）" if bad else "🔴 鳴らない", " ／ ".join(l[:120] for l in lines if "E11" in l))
    finally:
        S6.BUFFER_SLOT = s0


run("⑥ 対照（外さない）", base)
run("① E11 を 0.20m 採取台の側へ", e11_shift)
run("② E16 を光の輪 B の内へ（CORBEL_GAP_M −6）", e16_in)
run("③ 肋の obox の記録を 1 つ消す", rib_drop)
run("④ 段 5 の腕の節を 1 つ消す", beam_drop)
run("⑤ E11 の置き場の長さを 18 → 6（置く箱 18m のまま）", e11_slot)
