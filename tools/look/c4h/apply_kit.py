# -*- coding: utf-8 -*-
"""C-4H（資産の役）: kit の Python への変更を 1 回で当てる / 戻す。

  なぜ台本か: tools/c2n/kit/export_ue.py の digest() は kit の .py と assets/ai_processed/cc_kit/*.glb を読む。kit の .py を書き換えた時点で、
  次の `ready --field cc`（--skip-content 無し）が盤面 B の建材を建て直す = 「本物の書き出し」が実装役の知らない間に起きる。
  → 資産の役は影の写し（scratch）で作って試し、本物へ当てるのは実装役がこの台本を回した時だけ。

  py -3 -X utf8 tools/look/c4h/apply_kit.py --check            # 何も書かない: 置き換える所が各 1 か所ずつ在るか・当てた後の sha
  py -3 -X utf8 tools/look/c4h/apply_kit.py                    # 当てる（前のファイルを tools/look/c4h/kit_before/ へ写してから）
  py -3 -X utf8 tools/look/c4h/apply_kit.py --revert           # 戻す（kit_before/ の写しをバイトのまま戻す）
  py -3 -X utf8 tools/look/c4h/apply_kit.py --root <別の木>    # 影の写しへ当てる（資産の役の試し）

  変えるファイル = c2n_kit.py（箱の記録・形は変えない）/ cc_slots.py（種類とビット）/ cc_stage2.py（台地の新しい割り当て・道の橋脚）/
                   export_ue.py（類 PIER の残りの写し・材の印）/ tools/ue/18_build_cc_kit.py（タグ・影）。🔴 C++ は変えない。
"""
import argparse
import hashlib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BEFORE = os.path.join(HERE, "kit_before")

P = []      # (ファイル, [(前, 後), …])

# ================================================================ c2n_kit.py（箱の記録だけ・網へ書く物は 1 頂点も変えない）
P.append(("tools/c2n/kit/c2n_kit.py", [
    ('''        self._ctx = None
''',
     '''        self._ctx = None
        # 🔴 C-4H: 箱の記録（形は変えない = 網へ書く物は前と同じ）。box() 1 つごとに、名前・呼び出しの番号・写しの印・類の網の三角形の範囲を残す。
        #    cc_stage2.causeway_boxes が「類 PIER の道の橋脚の箱」を資産へ替えるのに読み、export_ue.make_pier_rest が同じ範囲の三角形を写しから除く
        self.boxes = []
        self._box_calls = {}
'''),
    ('''    def box(self, name, cx, cy, L, T, h, yaw=0.0, z=0.0, mat="WALL", mirror=True, solid=True, sym=None):
        seen = set()
''',
     '''    def box(self, name, cx, cy, L, T, h, yaw=0.0, z=0.0, mat="WALL", mirror=True, solid=True, sym=None):
        seen = set()
        call = self._box_calls.get(name, 0)          # 🔴 C-4H: 同じ名前の box() の何回目か（写しどうしは同じ番号）
        self._box_calls[name] = call + 1
'''),
    ('''            self._top_side_poly(mat, pts, z + h, z)
            if solid:
                self.solids.append({"name": name + suf, "pts": pts, "z0": z, "z1": z + h})
''',
     '''            _m0 = self.M.get(mat)
            _i0 = (len(_m0.I) // 3) if _m0 is not None else 0
            self._top_side_poly(mat, pts, z + h, z)
            self.boxes.append({"name": name + suf, "base": name, "call": call, "var": suf, "x": x0, "y": y0, "z": z, "yaw": yw % 360.0, "L": L, "T": T, "H": h,
                               "cls": mat, "ctx": (self._ctx or {}).get("kind"), "i0": _i0, "i1": (len(_m0.I) // 3) if _m0 is not None else 0})
            if solid:
                self.solids.append({"name": name + suf, "pts": pts, "z0": z, "z1": z + h})
'''),
]))

# ================================================================ cc_slots.py（種類とビット = 単一の真実源）
P.append(("tools/c2n/kit/cc_slots.py", [
    ('''    "s3_mesa": (4194304, "RIDGE1", True),         # 近い台地 20 か所 = CC_MESA_01・03・04（当たり無し・影を落とさない・docs/81 §4b の回し方）
}
''',
     '''    # 🔴 C-4H（Ric 2026-11-16 = docs/81 #45・#9〜#12 を置いた）: 前の割り当て（s3_mesa）は 1 つも変えずに残し、既定だけ切る。新しい割り当ては別の種類（別のビット）で出す。
    #    組み込み前に戻す = xgear.CCKitAsset 8351991（= C-2P を閉じたときの既定: s3_mesa 入・s4_mesa 切・s4_cpier 切）。🔴 s3_mesa と s4_mesa を両方立てると台地が二重に出る
    "s3_mesa": (4194304, "RIDGE1", False),        # 近い台地 20 か所 = CC_MESA_01・03・04（当たり無し・影を落とさない・docs/81 §4b の回し方）= 前の割り当て（C-4H で既定 OFF）
    "s4_mesa": (8388608, "RIDGE1", True),         # 近い台地 20 か所の新しい割り当て = 候補に CC_MESA_02 を足して同じ決まりを回す（隣どうしの同じ資産 4 → 0）
    "s4_cpier": (16777216, "PIER", True),         # 道の橋脚（類 PIER の箱 163 = 前からの道 159 + 中州の入口の橋 4）→ CC_CAUSEWAY_PIER_M01・M02・N01・N02（当たり無し）
}
'''),
]))

# ================================================================ cc_stage2.py
STAGE2_HEAD_OLD = '''    "s3_mesa": (4194304, "RIDGE1", True, LB_MESA),
}
'''
STAGE2_HEAD_NEW = '''    "s3_mesa": (4194304, "RIDGE1", False, LB_MESA),     # 🔴 C-4H: 前の割り当て = 既定 OFF（置いてはある = ビットで戻せる）
    "s4_mesa": (8388608, "RIDGE1", True, LB_MESA),      # 🔴 C-4H: 新しい割り当て（CC_MESA_02 入り）。xgear.LB の 8192 が切なら手続きの台地（類 RIDGE1）へ戻るのは前と同じ
    "s4_cpier": (16777216, "PIER", True, 0),            # 🔴 C-4H: 道の橋脚の資産。xgear.LB のビットには結ばない（結ぶと「資産のビット入 + LB のビット切」で橋脚が 1 本も出ない穴が出来る）
}
# 🔴 C-4H: 近い台地の新しい割り当ての候補 = 前の 3 種 + 置かれた CC_MESA_02（docs/81 #45）
MESA_KEYS4 = MESA_KEYS + ("CC_MESA_02",)
# 新しい割り当ての作り方: "pairs" = 前の割り当てを写し、隣どうしが同じ資産の対だけ、片方（象限の番号が偶数の側 = 盤面の中心について点対称）を CC_MESA_02 へ替える（替わるのは 4 か所だけ）
#                         "ring"  = 候補に CC_MESA_02 を足して環の全体の決まりを回し直す（12 か所が替わる・CC_MESA_02 は 6 か所 = tools/look/c4h/assets_report.md §2 の [F]）
MESA4_MODE = "pairs"
# 🔴 C-4H: 道の橋脚（docs/81 #9〜#12）。測った形（tools/look/c4h/assets_report.md §1）: M01・M02 = 壁の形・アーチが貫通 / N01・N02 = 四角い塔・アーチは貫通していない（発注と違う = 名指し）
CPIER_M = ("CC_CAUSEWAY_PIER_M01", "CC_CAUSEWAY_PIER_M02")
CPIER_N = ("CC_CAUSEWAY_PIER_N01", "CC_CAUSEWAY_PIER_N02")
CPIER_EDGE_M = 0.5          # 橋脚の足跡は床の縁からこれだけ内（片側）= 道を横切る向きの長さの上限 = 床の幅 − 2 × これ
# 系統 → (資産の組, 床の幅 m〔設計の値: 中環 r 101〜115・側面 FR ± 7・中央レーン 24・外環 r 209〜221・門の道 12・中州の入口 12〕, 1 か所に並べる数)
CPIER_FAM = {"ring_pier": (CPIER_M, 14.0, 1), "flank_pier": (CPIER_M, 14.0, 1), "lane": (CPIER_M, 24.0, 2),
             "outer_pier": (CPIER_N, 12.0, 1), "gate": (CPIER_N, 12.0, 1), "isle": (CPIER_N, 12.0, 1)}
CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
#                             系統ごと外すには CPIER_FAM からその行を消す（その系統の箱は類 PIER の残りの写しへ入り、手続きのまま出る）
CPIER_HUE_RATIO = 2.0       # 材の軸ごとの倍率（表の色 ÷ テクスチャの平均）の最大 ÷ 最小がこれを越える橋脚 = 表の色相 × テクスチャの輝度で描く（export_ue の asset_mats・切る = 大きい数にする）
'''

STAGE2_FUNCS = '''

# ---------------------------------------------------------------- 🔴 C-4H: 近い台地の割り当て（候補を引数にした写し）と、道の橋脚
def mesa_assign(mesas, keys, seq=None):
    """近い台地の割り当て（docs/81 §4b v4 の決まり = build の s3_mesa の節と同じ式。違いは資産の候補 keys だけ）。
       mesas = 方位の順の一覧（mi・qi・x・y・ztop・rad）。戻り = 台地ごとの {key, yaw, u, z_bot, top, k（u ÷ 幅で決めた倍率）, vis（雲海の上に出る高さ ÷ 資産の高さ）}。
       seq = 台地ごとの資産を決め打ちする列（環の全体の最小化を回さない）。向き・倍率・高さの式は同じ。
       🔴 build は keys = MESA_KEYS の結果が s3_mesa の列と一致する事を毎回確かめる（一致しなければ建てない）= この写しが前の式と同じである事の証人"""
    MESA_UP = 1.12
    ratio = {}
    for k_ in keys:
        _t, e_, _c = local(k_)
        ratio[k_] = (0.5 * (e_[0] + e_[1]) / e_[2], e_)

    def need_h(m_):
        return m_["ztop"] - (MESA_Z_CLOUD - MESA_BURY)

    def short(m_, k_):
        e_ = ratio[k_][1]
        return max(0.0, need_h(m_) - e_[2] * (2.0 * m_["rad"] * MESA_UP / (0.5 * (e_[0] + e_[1]))))

    def node_cost(m_, k_):
        want = 2.0 * m_["rad"] / (m_["ztop"] - MESA_Z_CLOUD)
        sh = short(m_, k_)
        return (50.0 * sh if sh > 3.0 else sh) + abs(ratio[k_][0] - want)

    nk, nm_ = len(keys), len(mesas)
    best = (0.0, [keys.index(k_) for k_ in seq]) if seq else None
    for k0 in (() if seq else range(nk)):
        cost = [[1e18] * nk for _ in range(nm_)]
        back = [[0] * nk for _ in range(nm_)]
        cost[0][k0] = node_cost(mesas[0], keys[k0])
        for j in range(1, nm_):
            for k in range(nk):
                c_n = node_cost(mesas[j], keys[k])
                for kp in range(nk):
                    c = cost[j - 1][kp] + c_n + (10.0 if kp == k else 0.0)
                    if c < cost[j][k]:
                        cost[j][k], back[j][k] = c, kp
        for k in range(nk):
            c = cost[nm_ - 1][k] + (10.0 if k == k0 else 0.0)
            if best is None or c < best[0] - 1e-9:
                seq = [k]
                for j in range(nm_ - 1, 0, -1):
                    seq.append(back[j][seq[-1]])
                best = (c, seq[::-1])
    out = [{"key": keys[best[1][j]], "yaw": MESA_YAWS[(m_["mi"] * 2 + m_["qi"] * 3) % len(MESA_YAWS)]} for j, m_ in enumerate(mesas)]
    for j in range(nm_):
        pv = out[j - 1]
        if pv["key"] == out[j]["key"] and pv["yaw"] == out[j]["yaw"]:
            out[j]["yaw"] = MESA_YAWS[(MESA_YAWS.index(out[j]["yaw"]) + 2) % len(MESA_YAWS)]
    for j, m_ in enumerate(mesas):
        jt = next(q for q in range(nm_) if mesas[q]["mi"] == m_["mi"] and abs(mesas[q]["x"] - m_["x"]) < 1e-6 and abs(mesas[q]["y"] + m_["y"]) < 1e-6)
        if m_["y"] > 0 and out[jt]["key"] == out[j]["key"] and out[jt]["yaw"] == out[j]["yaw"]:
            out[j]["yaw"] = MESA_YAWS[(MESA_YAWS.index(out[j]["yaw"]) + 3) % len(MESA_YAWS)]
    for j, m_ in enumerate(mesas):
        e_ = ratio[out[j]["key"]][1]
        hsh = (m_["mi"] * 2654435761 + m_["qi"] * 40503 + 17) & 0xFFFFFFFF
        k_r = 0.92 + 0.16 * ((hsh >> 8) % 100) / 100.0
        u0 = 2.0 * m_["rad"] / (0.5 * (e_[0] + e_[1]))
        u = max(u0 * k_r, min(need_h(m_) / e_[2], u0 * MESA_UP))
        H_a = e_[2] * u
        z_bot = min(m_["ztop"] - H_a, MESA_Z_CLOUD - MESA_BURY)
        out[j].update({"u": u, "z_bot": z_bot, "top": z_bot + H_a, "k": u / u0, "vis": (z_bot + H_a - MESA_Z_CLOUD) / H_a})
    return out


def causeway_boxes(B):
    """設計の類 PIER の箱（置く物の文脈の外で書いた箱 = c2n_kit.Board.boxes の記録）→ (資産へ替える箱, 手続きのまま残す箱)。
       系統 fam = 箱の名前（ring_pier 中環・flank_pier 側面・outer_pier 外環）。名前 pier（Board.piers の直線の橋脚）は形で分ける:
         長さ ≥ 20m = 中央レーン（lane）/ y ≈ 0 = 門の道（gate）/ ほか = 中州の入口の橋（isle）。
       並びの番号 idx = 道に沿った順（隣どうしで資産を変える）。🔴 青と赤の鏡映の対（y → −y）は同じ番号 = 同じ資産（遮蔽の混ぜと同じ決まり）:
         環（中環・外環）= 東の軸からの角の大きさの順 / 弧・直線 = 呼び出しの順（写しどうしは同じ番号）/ 中州の入口 = 橋ごとに外環の側から。
       知らない名前の箱が類 PIER に在れば止まる（黙って替えない・黙って残さない）"""
    reps, keep = [], []
    for b in (getattr(B, "boxes", None) or []):
        if b["cls"] != "PIER" or b["ctx"] is not None:
            continue
        nm = b["base"]
        if nm in ("ring_pier", "flank_pier", "outer_pier"):
            fam = nm
        elif nm == "pier":
            fam = "lane" if b["L"] >= 20.0 else ("gate" if abs(b["y"]) < 1.0 else "isle")
        elif nm.startswith(CPIER_KEEP):
            keep.append(b)
            continue
        else:
            raise SystemExit("🔴 C-4H: 類 PIER に知らない箱 %s（資産へ替えるか手続きのまま残すかを決めていない = cc_stage2.causeway_boxes）" % b["name"])
        if fam not in CPIER_FAM:
            keep.append(b)          # CPIER_FAM から外した系統 = 手続きの箱のまま残す（外環の塔を使わない案・系統ごとの費用の切り分け）
            continue
        reps.append(dict(b, fam=fam))
    for fam in sorted({b["fam"] for b in reps}):
        grp = [b for b in reps if b["fam"] == fam]
        if fam in ("ring_pier", "outer_pier"):
            angs = sorted({round(abs(math.degrees(math.atan2(b["y"], b["x"]))), 2) for b in grp})
            for b in grp:
                b["idx"] = angs.index(round(abs(math.degrees(math.atan2(b["y"], b["x"]))), 2))
        elif fam == "isle":
            for sg in (1, -1):
                g2 = sorted([b for b in grp if (b["y"] > 0) == (sg > 0)], key=lambda b: -math.hypot(b["x"], b["y"]))
                for j, b in enumerate(g2):
                    b["idx"] = j
        else:
            calls = sorted({b["call"] for b in grp})
            for b in grp:
                b["idx"] = calls.index(b["call"])
    return reps, keep


def place_causeway(B, inst, lines, rep, walk):
    """道の橋脚の箱 → 資産（種類 s4_cpier・当たり無し）。置き方（前の物差しのまま）:
         高さ = 箱の高さへ一様の倍率（頂 = 箱の頂 = 床板の下面・底 = 箱の底 = 段丘 → 浮き・刺さりは作りで 0。置いた後の頂点で測り直す）
         道を横切る向きの長さ = 一様のまま。床の幅 − 2 × CPIER_EDGE_M を越える資産だけ、長さの倍率を入るまで下げる（下限 FF.KL_LO = 0.80・下回れば止まる）
         道に沿う向き（厚み）= 一様のまま / 中央レーン（箱 22m）= M01 と M02 を横に 2 枚並べる（docs/81 #9）
         資産 = 並びの番号の偶奇で組の 2 種を交互に。向き = M は 2 つおきに 180°・N（四角い足跡）は 90° ずつ回す"""
    reps, keep = causeway_boxes(B)
    if not reps:
        return
    i_first = len(inst)
    rows, bad = [], []

    def one(b, key, off, turn, k_len, tag):
        _t, e, _c = local(key)
        u = b["H"] / e[2]
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        across_u = turn % 180.0 == 0.0                      # 資産の長手（+u）が道を横切る向き（= 箱の L の向き）か
        sx, sy = (u * k_len, u) if across_u else (u, u * k_len)
        inst.append(_inst("s4_cpier", key, "cpier_%s_%03d%s" % (b["fam"], len(rows), tag), b["x"] + off * cs, b["y"] + off * sn, b["z"], b["yaw"] + turn, sx, sy, u))
        return (e[0] * sx) if across_u else (e[1] * sy)     # 道を横切る向きの長さ m

    for b in reps:
        keys, deck_w, n_side = CPIER_FAM[b["fam"]]
        avail = deck_w - 2.0 * CPIER_EDGE_M
        idx = b["idx"]
        i0 = len(inst)
        if n_side == 1:
            key = keys[idx % 2]
            turn = (180.0 * ((idx // 2) % 2)) if keys is CPIER_M else (90.0 * (idx % 4))
            _t, e, _c = local(key)
            nat = (e[0] if turn % 180.0 == 0.0 else e[1]) * b["H"] / e[2]
            k_len = min(1.0, avail / nat)
            width = one(b, key, 0.0, turn, k_len, "")
            used = (key,)
        else:
            ka, kb = (keys[0], keys[1]) if idx % 2 == 0 else (keys[1], keys[0])
            la, lb_ = local(ka)[1][0] * b["H"] / local(ka)[1][2], local(kb)[1][0] * b["H"] / local(kb)[1][2]
            k_len = min(1.0, avail / (la + lb_))
            wa, wb = la * k_len, lb_ * k_len
            one(b, ka, -(wa + wb) / 2.0 + wa / 2.0, 0.0, k_len, "a")
            one(b, kb, +(wa + wb) / 2.0 - wb / 2.0, 0.0, k_len, "b")
            width = wa + wb
            used = (ka, kb)
        if k_len < FF.KL_LO - 1e-9:
            bad.append("%s 長さの倍率 %.2f" % (b["name"], k_len))
        # 置いた後の頂点で測り直す（_inst の寄せ・向き・倍率の検算）: 頂・底 = 箱の頂・底か / 道を横切る向きの両端が床（走れる面の格子）の上か
        zlo, zhi = 1e9, -1e9
        for i in inst[i0:]:
            lt, _e, c0 = local(i["key"])
            A = np.array(lt, np.float64)
            wz = i["z"] + (A[:, :, 2] + c0[2]) * i["sz"]
            zlo, zhi = min(zlo, float(wz.min())), max(zhi, float(wz.max()))
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        ends_out = sum(0 if walk(b["x"] + sg * (width / 2.0 - 0.25) * cs, b["y"] + sg * (width / 2.0 - 0.25) * sn) else 1 for sg in (-1.0, 1.0))
        rows.append({"fam": b["fam"], "name": b["name"], "idx": idx, "keys": used, "x": b["x"], "y": b["y"], "yaw": b["yaw"], "box": (b["L"], b["T"], b["H"]), "width": width, "k_len": k_len,
                     "float": zlo - b["z"], "pierce": zhi - (b["z"] + b["H"]), "ends_out": ends_out, "n": len(inst) - i0})
    # 隣どうし（道に沿った順）で同じ資産: 環 = 角の順で一周 / ほか = 写しごとに並びの番号の順
    discs = [d["geom"] for d in B.decks if d["kind"] == "disc" and d["walk"]]

    def in_drum(r_):
        cs, sn = math.cos(math.radians(r_["yaw"])), math.sin(math.radians(r_["yaw"]))
        hl, ht = r_["width"] / 2.0, 0.5 * max(local(k_)[1][1] * r_["box"][2] / local(k_)[1][2] for k_ in r_["keys"])
        pts = [(r_["x"] + a * hl * cs - b_ * ht * sn, r_["y"] + a * hl * sn + b_ * ht * cs) for a in (-1, 1) for b_ in (-1, 1)]
        return any(all(math.hypot(px - g[0], py - g[1]) <= g[2] for px, py in pts) for g in discs)

    same, same_hidden = 0, 0
    for fam in sorted({r_["fam"] for r_ in rows}):
        grp = [r_ for r_ in rows if r_["fam"] == fam]
        chains = []
        if fam in ("ring_pier", "outer_pier"):
            g2 = sorted(grp, key=lambda r_: math.atan2(r_["y"], r_["x"]))
            chains.append(g2 + g2[:1])
        else:
            by_var = {}
            for r_ in grp:
                by_var.setdefault((r_["x"] > 0, r_["y"] > 0) if fam != "lane" else (r_["y"] > 0,), []).append(r_)
            chains += [sorted(v, key=lambda r_: r_["idx"]) for v in by_var.values()]
        for ch in chains:
            for p, q in zip(ch, ch[1:]):
                if p["keys"] == q["keys"]:
                    same += 1
                    same_hidden += 1 if (in_drum(p) and in_drum(q)) else 0
    n_by, f_by = {}, {}
    for i in inst[i_first:]:
        n_by[i["key"]] = n_by.get(i["key"], 0) + 1
    for r_ in rows:
        f = f_by.setdefault(r_["fam"], {"box": 0, "n": 0, "k": [], "w": []})
        f["box"] += 1
        f["n"] += r_["n"]
        f["k"].append(r_["k_len"])
        f["w"].append(r_["width"])
    ja = {"ring_pier": "中環", "flank_pier": "側面", "lane": "中央レーン", "outer_pier": "外環", "gate": "門の道", "isle": "中州の入口の橋"}
    fl, pc, eo = max(abs(r_["float"]) for r_ in rows), max(abs(r_["pierce"]) for r_ in rows), sum(r_["ends_out"] for r_ in rows)
    lines.append("[S4-CPIER] 道の橋脚（xgear.CCKitAsset のビット %d・当たり無し・xgear.LB に依らない）: 箱 %d → 資産 %d 個 = %s ｜ %s ｜ 隣どうし（道に沿った順）で同じ資産 %d（うち両方とも円盤の円筒の内 = 見えない %d）｜ 置いた後の頂点: 底の浮き 最大 %.3fm・頂の刺さり 最大 %.3fm・床の縁の外へ出た端 %d ｜ 手続きのまま残す箱 %d（%s）%s" % (
        KINDS["s4_cpier"][0], len(rows), len(inst) - i_first, "・".join("%s %d" % (k_.replace("CC_CAUSEWAY_PIER_", ""), n_) for k_, n_ in sorted(n_by.items())),
        " / ".join("%s 箱 %d → %d 個（横切る長さ %.1f〜%.1fm・長さの倍率 %.2f〜%.2f）" % (ja[f_], v["box"], v["n"], min(v["w"]), max(v["w"]), min(v["k"]), max(v["k"])) for f_, v in sorted(f_by.items())),
        same, same_hidden, fl, pc, eo, len(keep), "・".join(sorted({b["base"] for b in keep})) or "なし",
        "" if not (bad or fl > 0.01 or pc > 0.01 or eo) else " 🔴"))
    if bad:
        lines.append("[S4-CPIER] 🔴 長さの倍率が下限 %.2f を下回る箱 %d（%s）" % (FF.KL_LO, len(bad), " / ".join(bad[:8])))
    rep["cpier"] = [{k_: (list(v_) if isinstance(v_, tuple) else v_) for k_, v_ in r_.items()} for r_ in rows]
    rep["cpier_bad"] = len(bad) + (1 if (fl > 0.01 or pc > 0.01) else 0) + eo
'''

STAGE2_MESA_OLD = '''    rep["mesa"] = [{"mi": r_[0], "qi": r_[1], "key": r_[2], "yaw": r_[3], "u": round(r_[4], 2), "top": round(r_[5], 1), "design_top": r_[6]} for r_ in m_rows]
'''
STAGE2_MESA_NEW = STAGE2_MESA_OLD + '''    # ---- 🔴 C-4H: 近い台地の新しい割り当て（種類 s4_mesa）。前の割り当て（s3_mesa = 上の列）は 1 つも変えない
    a3 = mesa_assign(mesas, MESA_KEYS)
    for j, r_ in enumerate(m_rows):
        if a3[j]["key"] != r_[2] or a3[j]["yaw"] != r_[3] or abs(a3[j]["u"] - r_[4]) > 1e-9 or abs(a3[j]["top"] - r_[5]) > 1e-9:
            raise SystemExit("🔴 C-4H: mesa_assign（写し）が s3_mesa の節と違う結果（台地 M%d 象限 %d）= 写しが前の式とずれた → 建てない" % (r_[0], r_[1]))
    if MESA4_MODE == "pairs":
        seq4 = [a_["key"] for a_ in a3]
        for j in range(len(mesas)):
            if a3[j]["key"] == a3[j - 1]["key"]:
                seq4[j if mesas[j]["qi"] % 2 == 0 else j - 1] = "CC_MESA_02"
        a4 = mesa_assign(mesas, MESA_KEYS4, seq=seq4)
    else:
        a4 = mesa_assign(mesas, MESA_KEYS4)
    for j in range(len(mesas)):
        if a4[j]["key"] == a3[j]["key"]:
            a4[j]["yaw"] = a3[j]["yaw"]                    # 資産が替わらない台地 = 向きも前のまま（倍率と高さは資産と台地だけで決まる = 同じ）
    for j, m_ in enumerate(mesas):
        inst.append(_inst("s4_mesa", a4[j]["key"], "mesa4_%d_%d" % (m_["mi"], m_["qi"]), m_["x"], m_["y"], a4[j]["z_bot"], a4[j]["yaw"], a4[j]["u"], a4[j]["u"], a4[j]["u"]))
    chg = [j for j in range(len(mesas)) if a4[j]["key"] != a3[j]["key"]]
    adj4 = sum(1 for j in range(len(mesas)) if a4[j]["key"] == a4[j - 1]["key"])
    adj4y = sum(1 for j in range(len(mesas)) if a4[j]["key"] == a4[j - 1]["key"] and a4[j]["yaw"] == a4[j - 1]["yaw"])
    mir4 = sum(1 for j, m_ in enumerate(mesas) if m_["y"] > 0 and any(q["mi"] == m_["mi"] and abs(q["x"] - m_["x"]) < 1e-6 and abs(q["y"] + m_["y"]) < 1e-6
                                                                    and a4[jq]["key"] == a4[j]["key"] and a4[jq]["yaw"] == a4[j]["yaw"] for jq, q in enumerate(mesas)))
    by4 = {}
    for a_ in a4:
        by4[a_["key"]] = by4.get(a_["key"], 0) + 1
    v02 = [a_["vis"] for a_ in a4 if a_["key"] == "CC_MESA_02"]
    lines.append("[S4-MESA] 近い台地の新しい割り当て（" + MESA4_MODE + "・xgear.CCKitAsset のビット %d・xgear.LB のビット %d・当たり無し・影なし）: %d か所 = %s ｜ 前の割り当て（s3_mesa）から替わった台地 %d（%s）｜ 一様の倍率 %.0f〜%.0f（設計の半径に対して × %.2f〜%.2f）｜ 頂 = 設計の頂との差 %+.1f〜%+.1fm ｜ 隣（方位の順）で同じ資産 %d（うち向きも同じ %d）・鏡映の対で同じ資産と向き %d ｜ 雲海の上に出る高さ ÷ 資産の高さ %.0f〜%.0f%%%s" % (
        KINDS["s4_mesa"][0], LB_MESA, len(a4), "・".join("%s %d" % kv for kv in sorted(by4.items())), len(chg),
        "・".join("M%d 象限 %d" % (mesas[j]["mi"], mesas[j]["qi"]) for j in chg) or "なし", min(a_["u"] for a_ in a4), max(a_["u"] for a_ in a4),
        min(a_["k"] for a_ in a4), max(a_["k"] for a_ in a4), min(a_["top"] - m_["ztop"] for a_, m_ in zip(a4, mesas)), max(a_["top"] - m_["ztop"] for a_, m_ in zip(a4, mesas)),
        adj4, adj4y, mir4, 100.0 * min(a_["vis"] for a_ in a4), 100.0 * max(a_["vis"] for a_ in a4),
        ("（うち CC_MESA_02 = %.0f〜%.0f%% = 残りは雲海の下）" % (100.0 * min(v02), 100.0 * max(v02))) if v02 else ""))
    rep["mesa4"] = [{"mi": m_["mi"], "qi": m_["qi"], "key": a_["key"], "yaw": a_["yaw"], "u": round(a_["u"], 2), "top": round(a_["top"], 1), "design_top": m_["ztop"],
                     "vis": round(a_["vis"], 3), "prev_key": p_["key"], "prev_yaw": p_["yaw"]} for m_, a_, p_ in zip(mesas, a4, a3)]
    # ---- 🔴 C-4H: 道の橋脚（類 PIER の箱 → 資産）
    place_causeway(B, inst, lines, rep, walk)
'''

P.append(("tools/c2n/kit/cc_stage2.py", [
    (STAGE2_HEAD_OLD, STAGE2_HEAD_NEW),
    (STAGE2_MESA_OLD, STAGE2_MESA_NEW),
    ('''            "lb2": {"kinds": {k: v[3] for k, v in KINDS.items()}, "x_classes"''',
     '''            "lb2": {"kinds": {k: v[3] for k, v in KINDS.items() if v[3]}, "x_classes"'''),
    ('''

# ---------------------------------------------------------------- 置いた後の検算（盤面の座標で物差しを測り直す）
''', STAGE2_FUNCS + '''

# ---------------------------------------------------------------- 置いた後の検算（盤面の座標で物差しを測り直す）
'''),
]))

# ================================================================ export_ue.py
EXPORT_FUNC = '''PIER_REST = "PXA_S4_CPIER_PIER"      # 🔴 C-4H: 類 PIER の残りの写し（名前の形 = PXA_<種類>_<元の類> = 資産のときだけ見える手続きの形）


def make_pier_rest(B):
    """🔴 C-4H: 類 PIER（道の橋脚の箱 + 可動橋の台の下の塊・軸の塔の足）から、資産へ替える箱（cc_stage2.causeway_boxes）の三角形だけを除いた写しを、
       新しい類 PXA_S4_CPIER_PIER として足す（見えだけ・当たり無し）。前の類 PIER は触らない（glb はバイト一致のまま）。
       xgear.CCKitAsset のビット（種類 s4_cpier）が入 = PIER を隠し、資産 + この写しを出す / 切 = PIER だけ（前の見え）。C++ は変えない（18 が PIER へ CCK_PX のタグを焼く）。
       検算 = 箱の記録の三角形の範囲が類 PIER の網を重なり無く全部覆う・箱 1 つ = 三角形 10（頂 2 + 側面 4 × 2）・除く三角形の頂点が全部その箱の中。外れたら建てない"""
    import cc_stage2 as S2
    src = B.M.get("PIER")
    if src is None or not getattr(B, "boxes", None):
        return None
    reps, keep = S2.causeway_boxes(B)
    if not reps:
        return None
    n_tri = len(src.I) // 3
    pos = 0
    for b in sorted(reps + keep, key=lambda q: q["i0"]):
        if b["i0"] != pos or b["i1"] - b["i0"] != 10:
            raise SystemExit("🔴 C-4H: 類 PIER の箱 %s の三角形の範囲 %d〜%d が続いていない / 10 枚でない（箱でない形が類 PIER に書かれた）= 建てない" % (b["name"], b["i0"], b["i1"]))
        pos = b["i1"]
    if pos != n_tri:
        raise SystemExit("🔴 C-4H: 類 PIER の三角形 %d ≠ 箱の記録 %d 個 × 10 = %d = 建てない" % (n_tri, len(reps) + len(keep), pos))
    drop = set()
    for b in reps:
        cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
        for t in range(b["i0"], b["i1"]):
            for k in range(3):
                p = src.P[src.I[3 * t + k]]
                du, dv = (p[0] - b["x"]) * cs + (p[1] - b["y"]) * sn, -(p[0] - b["x"]) * sn + (p[1] - b["y"]) * cs
                if abs(du) > b["L"] / 2 + 1e-3 or abs(dv) > b["T"] / 2 + 1e-3 or not (b["z"] - 1e-3 <= p[2] <= b["z"] + b["H"] + 1e-3):
                    raise SystemExit("🔴 C-4H: 類 PIER の三角形 %d の頂点が箱 %s の外（記録と網がずれた）= 建てない" % (t, b["name"]))
            drop.add(t)
    m = K.G.Mesh(PIER_REST)
    for t in range(n_tri):
        if t not in drop:
            m.tri_flat(*(src.P[src.I[3 * t + k]] for k in range(3)))
    B.M[PIER_REST] = m
    print("[CC-KIT] 類 %s（類 PIER の残り = 手続きのまま残す箱 %d）: PIER の三角形 %d − 資産へ替える箱 %d × 10 = %d（箱の記録と一致 ✅・除いた頂点は全部その箱の中 ✅）" % (
        PIER_REST, len(keep), n_tri, len(reps), len(m.I) // 3))
    return {"src": "PIER", "tris": len(m.I) // 3, "dropped": len(drop), "boxes": len(reps), "kept_boxes": len(keep)}


def build(B, name, design_path, layout_path, gen_dir, out_json, dg):
'''

P.append(("tools/c2n/kit/export_ue.py", [
    ('''def build(B, name, design_path, layout_path, gen_dir, out_json, dg):
''', EXPORT_FUNC),
    ('''    ridge1f = make_ridge1f(B)      # 🔴 L-C 段 C: 近い台地を資産へ替えるとき（xgear.LB 8192）に出す「遠い山塊 R1 だけ」の類
''',
     '''    ridge1f = make_ridge1f(B)      # 🔴 L-C 段 C: 近い台地を資産へ替えるとき（xgear.LB 8192）に出す「遠い山塊 R1 だけ」の類
    pier_rest = make_pier_rest(B)  # 🔴 C-4H: 道の橋脚を資産へ替えるとき（xgear.CCKitAsset の s4_cpier）に出す「類 PIER の残り」の類
'''),
    ('''        classes["RIDGE1F"]["ridge_far_of"] = "RIDGE1"
''',
     '''        classes["RIDGE1F"]["ridge_far_of"] = "RIDGE1"
    if pier_rest and "PIER" in classes:
        # 🔴 C-4H: 類 PIER = 種類 s4_cpier のビットが切のときだけ出す（18 が CCK_PX + CCK_SLOTBIT のタグを焼く・網と材は前のまま）。
        #    残りの写し = 資産のときだけ出す手続きの形（PXA）= 材・群れ・影は元の類 PIER と同じ
        classes["PIER"]["px_swap"] = "s4_cpier"
        if PIER_REST in classes:
            classes[PIER_REST].update({k_: classes["PIER"][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "collide", "walk", "nanite", "shadow", "tag")})
            classes[PIER_REST].update({"mat_cls": "PIER", "px": "PXA", "slot_kind": "s4_cpier", "pier_rest_of": "PIER"})
'''),
    ('''        if kind == "s3_mesa":
''',
     '''        if kind == "s4_cpier" and A[key].get("tex_mean") and t.get("base"):
            # 🔴 C-4H: 材の色は「テクスチャの平均 → 表の色」の軸ごとの倍率で合わせる。色の偏った暗いテクスチャ（M01 の平均 0.14, 0.08, 0.28 = 倍率の最大 ÷ 最小 2.90・M02 2.18）は、
            #    その倍率が無彩色の所（目地）を緑へ振る = L-C 段 C の CC_MESA_04（2.22）で「濃い青の帯」が出たのと同じ型。倍率の最大 ÷ 最小が CPIER_HUE_RATIO を越える橋脚だけ、
            #    近い台地と同じ枝（表の色相 × テクスチャの輝度・輝度の振れはそのまま = contrast 1.0）にする。N01（1.20）・N02（1.12）はほかの構造物と同じ軸ごとの倍率のまま
            mul_ = [float(t["base"][q_]) / max(1e-4, float(A[key]["tex_mean"][q_])) for q_ in range(3)]
            if max(mul_) / min(mul_) > S2.CPIER_HUE_RATIO:
                amats[key]["far"] = {"contrast": 1.0}
        if kind in ("s3_mesa", "s4_mesa"):
'''),
    ('''    if s2["report"].get("stretch_bad") or any(not r_[6] for r_ in s2_rows):
''',
     '''    if s2["report"].get("cpier_bad"):
        raise SystemExit("🔴 C-4H: 道の橋脚の資産が決まりの外（浮き・刺さり・床の縁の外・長さの倍率 = 上の [S4-CPIER] の行）= 建てない")
    if s2["report"].get("stretch_bad") or any(not r_[6] for r_ in s2_rows):
'''),
]))

# ================================================================ tools/ue/18_build_cc_kit.py（タグと影だけ・C++ は変えない）
P.append(("tools/ue/18_build_cc_kit.py", [
    ('''            if kind in ("s2_rock", "s3_mesa"):
''',
     '''            if kind in ("s2_rock", "s3_mesa", "s4_mesa"):      # 🔴 C-4H: 新しい割り当て（s4_mesa）も同じ
'''),
    ('''        if c.get("placeholder"):
            tags.append(unreal.Name("CCK_PH"))                      # 🔴 C-2P: 仮の形（xgear.CCKitMark PH で名指しできる）
''',
     '''        if c.get("placeholder"):
            tags.append(unreal.Name("CCK_PH"))                      # 🔴 C-2P: 仮の形（xgear.CCKitMark PH で名指しできる）
        if c.get("px_swap"):
            # 🔴 C-4H: この類の箱を資産へ替える種類（類 PIER = 道の橋脚 = s4_cpier）。xgear.CCKitAsset のそのビットが入 = この類（前の見え・網も材も前のまま）を隠し、
            #    資産 + 残りの写し（PXA_<種類>_<類>）を出す / 切 = この類だけ。🔴 C++ は変えない = ShowKitActor の「CCK_PX + CCK_SLOTBIT_<n> = ビットが切のときだけ出す」をそのまま使う
            k_sw = c["px_swap"]
            b_sw = int(js["slot_kinds"][k_sw]["bit"])
            tags += [unreal.Name("CCK_PX"), unreal.Name("CCK_SLOT_" + k_sw.upper()), unreal.Name("CCK_SLOTBIT_%d" % b_sw),
                     unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))]
            a.set_actor_hidden_in_game((int(js.get("default_mask", 0)) & b_sw) != 0)
'''),
]))


def _sha(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    real = os.path.normcase(root) == os.path.normcase(REPO)
    bdir = BEFORE if real else os.path.join(root, "_kit_before")
    if a.revert:
        n = 0
        for rel, _ in P:
            src = os.path.join(bdir, rel.replace("/", "__"))
            if not os.path.exists(src):
                print("[C4H-KIT] 🔴 戻す写しが無い: %s" % src)
                return 1
            shutil.copyfile(src, os.path.join(root, rel))
            n += 1
        print("[C4H-KIT] 戻した %d ファイル（%s の写しをバイトのまま）" % (n, bdir))
        return 0
    out, rc = [], 0
    for rel, subs in P:
        path = os.path.join(root, rel)
        raw = open(path, "rb").read()
        crlf = b"\r\n" in raw
        txt = raw.decode("utf-8").replace("\r\n", "\n")
        done = sum(1 for old, new in subs if new in txt)
        if done == len(subs):
            print("[C4H-KIT] %s: もう当たっている（%d か所とも後の形）= 何もしない" % (rel, len(subs)))
            continue
        for k, (old, new) in enumerate(subs):
            n = txt.count(old)
            if new in txt and n == (1 if old in new else 0):
                continue
            if n != 1:
                print("[C4H-KIT] 🔴 %s: 置き換え %d の前の形が %d か所（1 か所のはず）= このファイルは土台が違う → 当てない" % (rel, k + 1, n))
                rc = 1
                break
            txt = txt.replace(old, new)
        else:
            new_raw = (txt.replace("\n", "\r\n") if crlf else txt).encode("utf-8")
            out.append((rel, path, raw, new_raw, len(subs)))
    if rc:
        print("[C4H-KIT] 🔴 1 つでも土台が違えば、どのファイルも書かない")
        return rc
    for rel, path, raw, new_raw, n in out:
        print("[C4H-KIT] %s: 置き換え %d か所 ｜ sha256（改行をそろえて）%s… → %s…%s" % (rel, n, _sha(raw)[:12], _sha(new_raw)[:12], "（書かない = --check）" if a.check else ""))
        if not a.check:
            os.makedirs(bdir, exist_ok=True)
            bk = os.path.join(bdir, rel.replace("/", "__"))
            if not os.path.exists(bk):
                with open(bk, "wb") as fh:
                    fh.write(raw)
            with open(path, "wb") as fh:
                fh.write(new_raw)
    if not a.check and out:
        print("[C4H-KIT] 当てた %d ファイル（前の写し = %s）。戻す = --revert" % (len(out), bdir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
