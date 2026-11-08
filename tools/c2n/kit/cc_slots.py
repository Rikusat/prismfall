# -*- coding: utf-8 -*-
"""C-2N-D: 置く物の一覧（設計の B.slots = 真実源）→ 資産のインスタンス（盤面の座標 m・向き・各軸の倍率）。export_ue が呼ぶ。

  資産の寸法 = conform 済みの assets/ai_processed/cc_kit/<鍵>_ai.glb を測る（L = glTF の X・T = Z・H = Y・原点 = 底の中心）。
  UE の軸（18 が確かめる）: L → X・T → Y・H → Z（glTF (X, Y, Z) → UE (X, Z, Y)·100 = 印 MARKER の写像と同じ）。向き = 盤面の東から反時計回り（UE の yaw = −向き）。

  🔴 置き方（種類ごと）:
    構造物（柱・門・橋脚・遮蔽）= 資産の箱を設計の箱へ**各軸で**合わせる（発注表の寸法へ拡大縮小 = Ric 指示）。比率が発注と違う物は名指しする（cc_kit_intake）。
      遮蔽 = 資産の箱 = 当たりの箱（10 × 2 × 1.8 / 6 × 2 × 1.8）= 見た目 = 判定（R-3）
    縁の岩（4 種）= 種類・向き・大きさを乱数で（同じ形の並びを出さない = 似た対の数で示す・C-2N-C の作法）:
      - 水平 = 長い辺どうしを合わせる一様の倍率 × ゆらぎ ROCK_JITTER（ラン 1 で面積合わせは痩せて見えた）
      - 縦 = 頂を設計の頂（z_top）に置き、底を雲海（設計の底 z_bot）まで伸ばす倍率 = 水平の倍率 × v（1 ≤ v ≤ ROCK_VCAP）。上限で止まった物 = 底が浮く（数と高さを出す）
      - 陣営の公平: 青と赤の写し（y の鏡）は同じ種類・同じ大きさ・向きを鏡へ（−向き）/ 東と西の写し（x の鏡）は別々に引く（飾り = C-2N-C の作法）
"""
import hashlib
import io
import math
import os
import random
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_kit_intake as KI  # noqa: E402

# 種類 → (xgear.CCKitAsset のビット, 元の類 = 材の表の行・群れ)
KINDS = {"pylon": (1, "TRIM"), "rim_gate": (2, "TRIM"), "halo_pier": (4, "PIER"), "cover": (8, "COVER"), "rim_rock": (16, "ROCK")}
ROCK_VCAP = 1.6                   # 縁の岩の縦の伸ばしの上限（水平の倍率に対して）。🔴 ラン 1: 2.5 は細い尖塔の並びに見えた（手続きの台地の塊が消えて縁がまばら）→ 1.6 + 積む
ROCK_JITTER = (0.90, 1.15)        # 水平の倍率のゆらぎ
ROCK_SEED = 20261108
SIM_YAW = 30.0                    # 似た対: 同じ種類・向きの差 < 30°・水平の大きさの比 < 15%
SIM_SCALE = 0.15
SIM_NEAR = 80.0                   # 並び（隣どうし）= 中心の距離 ≤ 80m
ROCK_TRIES = 60                   # 似た隣を避けて引き直す回数の上限
ROCK_STACK_MAX = 5                # 雲海まで届かない岩の下へ積む数の上限（頂の岩を含む）
ROCK_STACK_WIDEN = (1.10, 1.30)   # 下の岩ほど広がる（崖の裾）
ROCK_STACK_OVERLAP = 0.30         # 下の岩の頂を上の岩の高さの 30% だけ上の岩へ食い込ませる（継ぎ目を見せない）


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def assets(with_tex=True, moss=None):
    """conform 済みの資産を測る（置き場の一覧 = 登録簿から導く）。with_tex = 基本色のテクスチャの平均（線形）も。
       moss = 材の表の MOSS（t0・t1）= 縁の岩の「石の平均」（苔の重み w で除いた平均 = 石を表の ROCK の色へ合わせる倍率の元）"""
    out = {}
    for r in KI.registry():
        p = os.path.join(KI.OUT_SUB, r["key"] + "_ai.glb")
        if not os.path.exists(p):
            out[r["key"]] = {"group": r["group"], "missing": True}
            continue
        m = KI.measure(p, r["group"])
        a = {"group": r["group"], "file": os.path.relpath(p, REPO).replace(os.sep, "/"), "L": m["ext"][0], "T": m["ext"][2], "H": m["ext"][1],
             "tris": m["tris"], "sha": _sha(p)}
        if with_tex:
            st = tex_stats(p, moss if r["group"] == "rock" else None)
            a.update(st)
        out[r["key"]] = a
    return out


def tex_stats(path, moss=None, size=512):
    """基本色のテクスチャの平均（線形）。moss = {t0, t1} なら 苔の重み w = saturate((R − B − t0) / (t1 − t0)) で分けた 石の平均・苔の面積も"""
    import numpy as np
    from PIL import Image
    js, bn, _ = KI.read_glb(path)
    mats = js.get("materials", [])
    bct = mats[0].get("pbrMetallicRoughness", {}).get("baseColorTexture", {}).get("index") if mats else None
    src = js["textures"][bct]["source"] if bct is not None else 0
    im = js["images"][src]
    bv = js["bufferViews"][im["bufferView"]]
    data = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB").resize((size, size), Image.BILINEAR), dtype=np.float64) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).reshape(-1, 3)
    out = {"tex_mean": [round(float(v), 5) for v in lin.mean(axis=0)]}
    if moss and moss.get("t0") is not None:
        w = np.clip((lin[:, 0] - lin[:, 2] - moss["t0"]) / (moss["t1"] - moss["t0"]), 0.0, 1.0)
        ws = 1.0 - w
        out["stone_mean"] = [round(float(v), 5) for v in (lin * ws[:, None]).sum(axis=0) / max(1e-9, ws.sum())]
        out["moss_cov"] = round(float(w.mean()), 4)
    return out


def _ydiff(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _similar(p, q):
    return (p["key"] == q["key"] and _ydiff(p["yaw"], q["yaw"]) < SIM_YAW
            and abs(p["sx"] / q["sx"] - 1.0) < SIM_SCALE)


def _dist(p, q):
    return math.hypot(p["x"] - q["x"], p["y"] - q["y"])


def pair_stats(inst, mirror_pairs=()):
    """似た対（同じ種類・向きの差 < SIM_YAW・大きさの比 < SIM_SCALE）: 全体 / 並び（≤ SIM_NEAR）/ そのうち陣営の写し"""
    mp = {tuple(sorted(p)) for p in mirror_pairs}
    allp = near = mir = 0
    for i in range(len(inst)):
        for j in range(i + 1, len(inst)):
            if _similar(inst[i], inst[j]):
                allp += 1
                d = _dist(inst[i], inst[j])
                if d <= SIM_NEAR:
                    near += 1
                if (inst[i]["name"], inst[j]["name"]) in mp or (inst[j]["name"], inst[i]["name"]) in mp:
                    mir += 1
    return {"all": allp, "near": near, "mirror": mir}


def procedural_rock_pairs(slots):
    """前（手続き生成の岩）の似た対: 同じ (ring, k) の写しは同じ形（同じ乱数の種）・向き = 置き場の向き・大きさ = 同じ"""
    inst = [{"name": s["name"], "key": "ring%d_k%d" % (s["ring"], s["k"]), "yaw": s["yaw"], "sx": 1.0, "x": s["x"], "y": s["y"]}
            for s in slots if s["kind"] == "rim_rock"]
    return pair_stats(inst)


def resolve(slots, A):
    """slots（設計）+ A（資産の寸法）→ (インスタンス, 報告)。足りない資産は 🔴 で止める（黙ってプロキシにしない = docs/13 §16.5）"""
    inst, rep = [], {"missing": [], "rock": {}}
    rock_keys = sorted(k for k, a in A.items() if a.get("group") == "rock" and not a.get("missing"))
    for s in slots:
        if s["kind"] == "rim_rock":
            continue
        a = A.get(s["key"])
        if not a or a.get("missing"):
            rep["missing"].append(s["key"])
            continue
        inst.append({"kind": s["kind"], "key": s["key"], "name": s["name"], "x": s["x"], "y": s["y"], "z": s["z"], "yaw": s["yaw"] % 360.0,
                     "sx": s["L"] / a["L"], "sy": s["T"] / a["T"], "sz": s["H"] / a["H"]})
    # ---- 縁の岩
    rocks = [s for s in slots if s["kind"] == "rim_rock"]
    if rocks and not rock_keys:
        rep["missing"].append("CC_RIMROCK_*")
    rng = random.Random(ROCK_SEED)
    placed, mirror_pairs, gaps, vneed = [], [], [], []
    by_base = {}
    for s in rocks:
        by_base.setdefault((s["ring"], s["k"], s["mx"]), []).append(s)
    tops, extra = [], []
    for base in sorted(by_base):
        grp = sorted(by_base[base], key=lambda s: -s["my"])          # my = +1（北・赤の側）を先に引き、my = −1 へ写す
        s0 = grp[0]
        for _try in range(ROCK_TRIES):
            # ① 頂の岩（見える輪郭）= 種類・向き・大きさを引く
            key = rock_keys[rng.randrange(len(rock_keys))]
            a = A[key]
            yaw0 = rng.uniform(0.0, 360.0)
            jit = rng.uniform(*ROCK_JITTER)
            # 🔴 ラン 1: 足跡の面積で合わせると、岩の不規則な形は箱より細く見え、縁の塊が痩せた → 長い辺どうしで合わせる（岩の差し渡し = 設計の岩の差し渡し）
            s_h = max(s0["L"], s0["T"]) / max(a["L"], a["T"]) * jit
            need = s0["z_top"] - s0["z"]                              # 頂 → 雲海（設計の岩の高さ）
            v_need = need / (a["H"] * s_h)
            v = min(max(v_need, 1.0), ROCK_VCAP)
            # ② 雲海まで届かなければ下へ積む（別の種類・広がる・向きを変える = 崖の岩の重なり）。頂の岩に 30% 食い込ませる
            stack = [(key, yaw0, s_h, v, s0["z_top"])]
            zb = s0["z_top"] - a["H"] * s_h * v
            while zb > s0["z"] + 1.0 and len(stack) < ROCK_STACK_MAX:
                pk, _py, ps, pv, pt = stack[-1]
                k2 = [k for k in rock_keys if k != pk][rng.randrange(len(rock_keys) - 1)]
                a2 = A[k2]
                y2 = rng.uniform(0.0, 360.0)
                s2 = ps * rng.uniform(*ROCK_STACK_WIDEN)
                top2 = zb + ROCK_STACK_OVERLAP * A[pk]["H"] * ps * pv
                v2 = min(max((top2 - s0["z"]) / (a2["H"] * s2), 1.0), ROCK_VCAP)
                stack.append((k2, y2, s2, v2, top2))
                zb = top2 - a2["H"] * s2 * v2
            cand = []
            for s in grp:
                mirror = s["my"] != s0["my"]
                for lvl, (kk, yy, ss, vv, tt) in enumerate(stack):
                    zz = tt - A[kk]["H"] * ss * vv
                    cand.append({"kind": "rim_rock", "key": kk, "name": s["name"] + ("" if lvl == 0 else "_s%d" % lvl), "x": s["x"], "y": s["y"],
                                 "z": zz, "yaw": ((-yy) % 360.0) if mirror else yy, "sx": ss, "sy": ss, "sz": ss * vv, "v": vv,
                                 "v_need": v_need, "gap": zz - s["z"], "ring": s["ring"], "level": lvl})
            # 似た隣を避ける: 積んだ岩も入れて全部（崖の面も見える）。同じ置き場の中・陣営の写しどうし（軸の近く）も似せない
            near_bad = any(_similar(c, p) and _dist(c, p) <= SIM_NEAR for c in cand for p in tops + extra)
            pair_bad = any(_similar(cand[i], cand[j]) and _dist(cand[i], cand[j]) <= SIM_NEAR
                           for i in range(len(cand)) for j in range(i + 1, len(cand)))
            if not near_bad and not pair_bad:
                break
        tops.extend(c for c in cand if c["level"] == 0)
        extra.extend(c for c in cand if c["level"] > 0)
        top_c = [c for c in cand if c["level"] == 0]
        if len(top_c) == 2:
            mirror_pairs.append((top_c[0]["name"], top_c[1]["name"]))
        for c in cand:
            if c["level"] == 0:
                vneed.append(c["v_need"])
        for s in grp:
            low = min(c["z"] for c in cand if c["name"].startswith(s["name"]))
            if low > s["z"] + 1.0:
                gaps.append((s["ring"], low - s["z"]))
    placed = tops + extra
    inst.extend(placed)
    if rocks:
        st = pair_stats(tops, mirror_pairs)
        st_all = pair_stats(placed)
        before = procedural_rock_pairs(slots)
        rings = sorted({c["ring"] for c in tops})
        rep["rock"] = {
            "n": len(tops), "n_all": len(placed), "keys": {k: sum(1 for c in placed if c["key"] == k) for k in rock_keys},
            "stack": {str(n): sum(1 for t in tops if 1 + sum(1 for e in extra if e["name"].startswith(t["name"] + "_s")) == n)
                      for n in range(1, ROCK_STACK_MAX + 1)},
            "pairs_after": st, "pairs_after_all": st_all, "pairs_before": before,
            "vcap": ROCK_VCAP, "clamped": sum(1 for c in tops if c["v_need"] > ROCK_VCAP),
            "v_need": {"min": min(vneed), "med": sorted(vneed)[len(vneed) // 2], "max": max(vneed)},
            "gap_by_ring": {r: {"n": sum(1 for g in gaps if g[0] == r), "max": max([g[1] for g in gaps if g[0] == r], default=0.0),
                                "n_ring": sum(1 for c in tops if c["ring"] == r)} for r in rings},
        }
    return inst, rep


def report_lines(rep):
    out = []
    if rep.get("missing"):
        out.append("[CC-SLOT] 🔴 資産が無い: %s（tools/cc_kit_intake.py を先に）" % ", ".join(sorted(set(rep["missing"]))))
    r = rep.get("rock") or {}
    if r:
        a, b = r["pairs_after"], r["pairs_before"]
        out.append("[CC-SLOT] 縁の岩 %d 置き場・資産 %d 個（%s）｜ 積んだ数: %s ｜ 似た対（同じ形・向きの差 < %.0f°・大きさの比 < %.0f%%・頂の岩 = 見える輪郭）: "
                   "前（手続きの岩）全体 %d・並び（≤ %.0fm）%d → 後 全体 %d・並び %d（うち陣営の写し %d）｜ 積んだ岩も入れて 全体 %d・並び %d"
                   % (r["n"], r["n_all"], "・".join("%s %d" % (k.replace("CC_RIMROCK_", "#"), n) for k, n in r["keys"].items()),
                      "・".join("%s 段 %d" % kv for kv in r["stack"].items()), SIM_YAW, 100 * SIM_SCALE,
                      b["all"], SIM_NEAR, b["near"], a["all"], a["near"], a["mirror"], r["pairs_after_all"]["all"], r["pairs_after_all"]["near"]))
        out.append("[CC-SLOT] 縁の岩の縦: 頂の岩 1 つで雲海まで要る伸ばし 最小 %.2f・中央 %.2f・最大 %.2f（上限 %.1f）→ 届かない %d 置き場は下へ積んだ ｜ 積んでも雲海より浮く: %s"
                   % (r["v_need"]["min"], r["v_need"]["med"], r["v_need"]["max"], r["vcap"], r["clamped"],
                      " / ".join("輪 %s: %d / %d・最大 %.0fm" % (k, v["n"], v["n_ring"], v["max"]) for k, v in r["gap_by_ring"].items())))
    return out
