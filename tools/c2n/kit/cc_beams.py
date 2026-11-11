# -*- coding: utf-8 -*-
"""C-2N-F: ハローの水道橋の梁 = Ric の資産 CC_BEAM_01（標準）/ CC_BEAM_02（傷んだ物）を橋脚の上に並べる（docs/78 §5b 2026-11-11）。

  資産の形（受け入れで測った）: 両端に台座（足）の付いた彫りのある石の梁。L : W : H = 1 : 0.264 : 0.333（01）/ 1 : 0.234 : 0.309（02）。
    01 = 体（梁）の厚さ 74%・足 26%・足の中心 = 長さの −0.33 / +0.27（非対称） ／ 02 = 体 60%・足 40%・足 ±0.36（対称）。
  置き方の規則（真実源 = この表の定数・設計は弧と橋脚の角だけを記録する）:
    ① 列 = ROWS 本を床板の幅（r_in〜r_out）に並べる。1 本の幅 = ROW_W（資産の幅 T を ROW_W へ = 一様の倍率 s = ROW_W / T・資産ごと）。
       🔴 1 列（幅 6m）は弧の矢（sagitta）0.8m で欄干の飾りが梁の外へ出る / 3 列（幅 2.2m）は 108 個の繰り返し → 2 列（幅 3.3m・矢 0.29m・飾りの外縁 80.9 ≤ 梁の外縁 81.0）。
    ② 弧ごとに区画の数 n = round(弧の長さ / 資産 01 の自然の長さ)。区画 = 弦（直線の梁）。長さの倍率 = 弦 ÷ 自然の長さ × OVERLAP。
       🔴 引き伸ばしの上限 STRETCH_MAX（模様が伸びて見えない = Blender の並べ 1.0 / 1.25 / 1.5 で決めた）。超える区画は 🔴 で止める（黙って伸ばさない）。
    ③ 上面 = 床板の上面 z_top（上の飾りの列 = 欄干・光の線はそのまま載る）。体の下面は橋脚の頂（10m）より下 = 橋脚は体の中へ入る。
    ④ A/B = 交互でなく決まった規則: crc32(区画の名前) % 100 < B_PCT → 02（傷んだ物）。向き（180° の裏返し）も crc の別のビット = 非対称の足の位置が散る。
    ⑤ 足の落ち所: 区画の境が橋脚の角と一致 = 足が橋脚の上（長い弧の中央の橋脚・短い弧の橋脚）。ほかの境・弧の端の足は宙に浮く（数で報告）。
  計器: 同じ形の並び（C-184）= 列の中で同じ資産・同じ向きが続く数（最長の連・3 以上の連の数）+ cc_slots.pairs_by_key の対。
"""
import math
import zlib

ROWS = 2
ROW_W = 3.3                 # 1 列の幅 m（資産の幅 T をここへ = 一様の倍率）
OVERLAP = 1.02              # 弦の長さに掛ける（隣の区画と楔のすきまを作らない）
STRETCH_MAX = 1.25          # 長さの倍率の上限（一様の倍率に対して）
B_PCT = 30                  # 02（傷んだ物）の割合 %
STD, DMG = "CC_BEAM_01", "CC_BEAM_02"
ON_PIER_DEG = 0.35          # 区画の境と橋脚の角の差がこれ以下 = 足が橋脚の上


def _crc(s):
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF


def tile_arc(slot, A, rows=ROWS, row_w=ROW_W, overlap=OVERLAP):
    """弧 1 つ（slot = {name, a0, a1, r_in, r_out, z_top, piers}）→ 区画のインスタンス + 数。
       A = 資産の寸法 {鍵: {L, T, H}}（conform 済み・L = 長さ・T = 幅・H = 高さ）"""
    a0, a1 = float(slot["a0"]), float(slot["a1"])
    r_in, r_out, z_top = float(slot["r_in"]), float(slot["r_out"]), float(slot["z_top"])
    piers = [float(p) % 360.0 for p in (slot.get("piers") or [])]
    r_mid = 0.5 * (r_in + r_out)
    s_key = {k: row_w / A[k]["T"] for k in (STD, DMG)}
    L_nat = A[STD]["L"] * s_key[STD]
    span = a1 - a0
    L_arc = r_mid * math.radians(span)
    n = max(1, int(round(L_arc / L_nat)))
    d_deg = span / n
    inst, feet_float, feet_pier, stretch_max, bad = [], 0, 0, 0.0, []
    row_rs = [r_mid + (j - 0.5 * (rows - 1)) * row_w for j in range(rows)]
    for j, r_c in enumerate(row_rs):
        chord = 2.0 * r_c * math.sin(math.radians(d_deg) / 2.0)
        for k in range(n):
            b0, b1 = a0 + k * d_deg, a0 + (k + 1) * d_deg
            mid = 0.5 * (b0 + b1)
            name = "%s_r%d_k%d" % (slot["name"], j, k)
            h = _crc(name)
            key = DMG if (h % 100) < B_PCT else STD
            flip = ((h >> 8) & 1) == 1
            s = s_key[key]
            sL = chord / (A[key]["L"] * s) * overlap
            st = max(sL, 1.0 / sL)
            stretch_max = max(stretch_max, st)
            if st > STRETCH_MAX + 1e-9:
                bad.append((name, sL))
            x, y = r_c * math.cos(math.radians(mid)), r_c * math.sin(math.radians(mid))
            yaw = (mid + 90.0 + (180.0 if flip else 0.0)) % 360.0
            H = A[key]["H"] * s
            inst.append({"kind": "beam", "key": key, "name": name, "x": x, "y": y, "z": z_top - H, "yaw": yaw,
                         "sx": s * sL, "sy": s, "sz": s, "role": "beam", "row": j, "k": k, "flip": flip, "arc": slot["name"],
                         "b0": b0, "b1": b1, "sag": r_c * (1.0 - math.cos(math.radians(d_deg) / 2.0))})
        # 足の落ち所（列ごと）: 境 = 区画の両端（k = 0 の b0 … k = n−1 の b1）
        for kb in range(n + 1):
            ang = (a0 + kb * d_deg) % 360.0
            if any(abs((ang - p + 180.0) % 360.0 - 180.0) <= ON_PIER_DEG for p in piers):
                feet_pier += 1
            else:
                feet_float += 1
    st = {"n": n, "d_deg": d_deg, "L_arc": L_arc, "L_nat": L_nat, "chord_mid": 2.0 * r_mid * math.sin(math.radians(d_deg) / 2.0),
          "feet_pier": feet_pier, "feet_float": feet_float, "stretch_max": stretch_max, "bad": bad, "rows": rows,
          "row_r": row_rs, "sag_outer": row_rs[-1] * (1.0 - math.cos(math.radians(d_deg) / 2.0)),
          "edge_out_min": row_rs[-1] + 0.5 * row_w - row_rs[-1] * (1.0 - math.cos(math.radians(d_deg) / 2.0)),
          "edge_in_max": row_rs[0] * math.cos(math.radians(d_deg) / 2.0) - 0.5 * row_w,
          "piers_under_body": sum(1 for p in piers if not any(abs(((a0 + kb * d_deg) % 360.0 - p + 180.0) % 360.0 - 180.0) <= ON_PIER_DEG for kb in range(n + 1)))}
    return inst, st


def resolve_beams(slots, A, rep=None):
    """設計の梁の置き場（kind = beam・弧ごと）→ インスタンス。rep に数を書く"""
    out, stats = [], []
    for s in [q for q in slots if q["kind"] == "beam"]:
        if any(A.get(k, {}).get("missing") or k not in A for k in (STD, DMG)):
            if rep is not None:
                rep.setdefault("missing", []).extend(k for k in (STD, DMG) if k not in A or A[k].get("missing"))
            continue
        inst, st = tile_arc(s, A)
        out.extend(inst)
        stats.append(dict(st, name=s["name"], a0=s["a0"], a1=s["a1"], piers=len(s.get("piers") or [])))
    if rep is not None and stats:
        rep["beams"] = summarize(out, stats, A)
    return out


def runs(inst):
    """同じ形の並び: 列（弧 × 列）の中で同じ資産・同じ向き（裏返し）が続く連の最長と 3 以上の連の数"""
    by = {}
    for i in inst:
        by.setdefault((i["arc"], i["row"]), []).append(i)
    longest, n3 = 0, 0
    for key, row in by.items():
        row.sort(key=lambda q: q["k"])
        run = 1
        for a, b in zip(row, row[1:]):
            if a["key"] == b["key"] and a["flip"] == b["flip"]:
                run += 1
            else:
                if run >= 3:
                    n3 += 1
                longest = max(longest, run)
                run = 1
        if run >= 3:
            n3 += 1
        longest = max(longest, run)
    return longest, n3


def summarize(inst, stats, A):
    nk = {k: sum(1 for i in inst if i["key"] == k) for k in (STD, DMG)}
    longest, n3 = runs(inst)
    s1, s2 = ROW_W / A[STD]["T"], ROW_W / A[DMG]["T"]
    return {"n": len(inst), "by_key": nk, "arcs": stats, "rows": ROWS, "row_w": ROW_W, "stretch_max": max(s["stretch_max"] for s in stats),
            "stretch_limit": STRETCH_MAX, "bad": sum(len(s["bad"]) for s in stats),
            "feet_pier": sum(s["feet_pier"] for s in stats), "feet_float": sum(s["feet_float"] for s in stats),
            "piers_under_body": sum(s["piers_under_body"] for s in stats),
            "run_longest": longest, "runs_ge3": n3,
            "scale": {STD: s1, DMG: s2},
            "size": {k: [round(A[k]["L"] * sc, 2), round(A[k]["T"] * sc, 2), round(A[k]["H"] * sc, 2)] for k, sc in ((STD, s1), (DMG, s2))},
            "tris": sum(A[i["key"]].get("tris", 0) for i in inst)}


def candidates(slots, A):
    """報告用: 列の数（1 / 2 / 3）で何が変わるか（矢・飾りの外縁・足の浮き・区画の数・引き伸ばし）"""
    out = []
    for rows, row_w in ((1, 6.0), (2, 3.3), (3, 2.2)):
        inst, feet_f, feet_p, st_max, n_tiles, edge_out, edge_in, sag = [], 0, 0, 0.0, 0, 1e9, -1e9, 0.0
        for s in [q for q in slots if q["kind"] == "beam"]:
            i, st = tile_arc(s, A, rows=rows, row_w=row_w)
            inst.extend(i)
            feet_f += st["feet_float"]; feet_p += st["feet_pier"]; st_max = max(st_max, st["stretch_max"]); n_tiles += len(i)
            edge_out = min(edge_out, st["edge_out_min"]); edge_in = max(edge_in, st["edge_in_max"]); sag = max(sag, st["sag_outer"])
        H1 = A[STD]["H"] * row_w / A[STD]["T"]
        out.append({"rows": rows, "row_w": row_w, "tiles": n_tiles, "stretch_max": st_max, "feet_float": feet_f, "feet_pier": feet_p,
                    "sag_outer": sag, "edge_out_min": edge_out, "edge_in_max": edge_in, "H_std": H1, "body_std": 0.74 * H1,
                    "tris": sum(A[i["key"]].get("tris", 0) for i in inst)})
    return out
