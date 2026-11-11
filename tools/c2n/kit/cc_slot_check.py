# -*- coding: utf-8 -*-
"""C-2N-D: 置く物の一覧（slot）を取り出した前後で、設計の書き出しの頂点を比べる（ディレクター裁定 2026-11-08）。

  🔴 守る物: 走れる面・坂・経路・当たりは変えない。
     ① 当たりの類（走れる面の類 + WALK_EXTRA）= 三角形の多重集合が前後で一致（差 0）
     ② 走れる面の記録（decks）・遮るもの（solids）= 前後で一致（柵と経路の検算はここから作られる）
     ③ 当たりでない類のうち、置く物を取り出した類（PIER・ROCK）= 前 = 後 + 取り出した仮の形（PX_*）の多重集合（何も失わず・何も足さない）
        🔴 C-2N-E: 前に無かった見えの類（手続き生成の縁・帯・白い線 = PX_*_GUNMETAL・PX_COVER_GLOW_W ほか）は足した物として別に数える（前の類の中身だけを照合）
     ④ ほかの類 = 一致
     ⑤ 配置ファイル（data/cc_halo_b.txt）のバイト一致は git diff で別に見る（この道具は設計だけを見る）
  py -3 -X utf8 tools/c2n/kit/cc_slot_check.py --dump <出力.pkl> [--design tools/c2n/designer/design_c2nc.py]
  py -3 -X utf8 tools/c2n/kit/cc_slot_check.py --compare <前.pkl> <後.pkl>
"""
import argparse
import collections
import os
import pickle
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, KIT)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ND = 4      # 丸め（0.1mm）


def _tris(m):
    out = collections.Counter()
    P, I = m.P, m.I
    for t in range(0, len(I), 3):
        tri = tuple(tuple(round(float(v), ND) for v in P[I[t + k]]) for k in range(3))
        # 回転した同じ三角形（頂点の始まりの違い）を同じに数える = 最小の頂点から始める
        j = min(range(3), key=lambda q: tri[q])
        out[tri[j:] + tri[:j]] += 1
    return out


def dump(design, out):
    import export_ue as EU
    B = EU.load_design(design)
    walk_cls = sorted({d["mat"] for d in B.decks if d["walk"]})
    data = {"design": os.path.relpath(design, REPO).replace(os.sep, "/"),
            "classes": {c: _tris(m) for c, m in B.M.items() if m.I},
            "walk_cls": walk_cls, "walk_extra": sorted(EU.WALK_EXTRA),
            "decks": [(d["kind"], d["name"], d["mat"], d["walk"], d["level"], repr(d["geom"])) for d in B.decks],
            "solids": [(s["name"], tuple(tuple(round(v, ND) for v in p) for p in s["pts"]), round(s["z0"], ND), round(s["z1"], ND))
                       for s in B.solids],
            "slots": list(getattr(B, "slots", [])),
            "px_from": dict(getattr(B, "px_from", {}))}
    with open(out, "wb") as fh:
        pickle.dump(data, fh)
    n = sum(sum(v.values()) for v in data["classes"].values())
    print("[SLOT-CHK] dump %s → %s ｜ 類 %d・三角形 %d・走れる面 %d・遮るもの %d・置く物 %d"
          % (data["design"], out, len(data["classes"]), n, len(data["decks"]), len(data["solids"]), len(data["slots"])))


def compare(fa, fb):
    A = pickle.load(open(fa, "rb"))
    Bd = pickle.load(open(fb, "rb"))
    collide = set(A["walk_cls"]) | set(A["walk_extra"])
    bad = 0
    print("[SLOT-CHK] 前 %s / 後 %s" % (fa, fb))
    print("  当たりの類 = 走れる面 %s + WALK_EXTRA %s" % (",".join(A["walk_cls"]), ",".join(A["walk_extra"])))
    if A["walk_cls"] != Bd["walk_cls"]:
        print("  🔴 走れる面の類が変わった: %s → %s" % (A["walk_cls"], Bd["walk_cls"]))
        bad += 1
    for key, lab in (("decks", "走れる面の記録（decks）"), ("solids", "遮るもの（solids）")):
        same = A[key] == Bd[key]
        print("  %s: 前 %d・後 %d → %s" % (lab, len(A[key]), len(Bd[key]), "✅ 一致" if same else "🔴 違う"))
        bad += 0 if same else 1
    px_from = Bd.get("px_from", {})        # PX_<種類>_<類> → 元の類
    px_before = A.get("px_from", {})        # 🔴 C-2N-E: 前に在った見えの類（前の側でも足し戻す = 前と後が両方「取り出し済み」のとき）
    back = collections.defaultdict(collections.Counter)      # 後の側: 前から在る見えの類だけ
    back_a = collections.defaultdict(collections.Counter)    # 前の側: 前の見えの類
    back_new = collections.defaultdict(collections.Counter)  # 🔴 C-2N-F: 後で新しく取り出した見えの類（前の類の中身をそのまま PX へ移した物 = 足した物ではない）
    added = []
    for px, src in px_from.items():
        if px in px_before:
            back[src] += Bd["classes"].get(px, collections.Counter())
        else:
            added.append(px)
            back_new[src] += Bd["classes"].get(px, collections.Counter())
    for px, src in px_before.items():
        back_a[src] += A["classes"].get(px, collections.Counter())
    rows = []
    extracted_new = set()
    for c in sorted(set(A["classes"]) | set(Bd["classes"])):
        if c in px_from:
            continue
        a = A["classes"].get(c, collections.Counter())
        b = Bd["classes"].get(c, collections.Counter())
        if c in collide:
            d = sum(((a - b) + (b - a)).values())
            ok = d == 0
            rows.append((c, "当たり", sum(a.values()), sum(b.values()), "差 %d" % d, ok))
        elif c in back or c in back_a or c in back_new:
            aa = a + back_a[c]
            bb = b + back[c]
            d = sum(((aa - bb) + (bb - aa)).values())
            ok = d == 0
            if not ok and c in back_new:
                # 新しく取り出した仮の形を足し戻すと前と一致する = 中身を移しただけ（足した見えではない）
                bb2 = bb + back_new[c]
                d2 = sum(((aa - bb2) + (bb2 - aa)).values())
                if d2 == 0:
                    ok, d, bb = True, 0, bb2
                    extracted_new.update(px for px, s_ in px_from.items() if s_ == c and px in added)
            rows.append((c, "置く物を取り出した", sum(a.values()), sum(b.values()),
                         "前 + 仮の形 %d = %d ／ 後 + 仮の形 %d = %d・差 %d" % (sum(back_a[c].values()), sum(aa.values()), sum(bb.values()) - sum(b.values()), sum(bb.values()), d), ok))
        else:
            d = sum(((a - b) + (b - a)).values())
            ok = d == 0
            rows.append((c, "ほか", sum(a.values()), sum(b.values()), "差 %d" % d, ok))
    for c, kind, na, nb, note, ok in rows:
        print("  %-8s %-12s 前 %8d ・ 後 %8d ・ %s %s" % (c, kind, na, nb, note, "✅" if ok else "🔴"))
        bad += 0 if ok else 1
    for px, src in sorted(px_from.items()):
        mark = ""
        if px in added:
            mark = "  ← 前の類から移した（中身は同じ）" if px in extracted_new else "  ← 🔴 足した見えの類"
        print("  %-26s 仮の形（元の類 %s）三角形 %d%s" % (px, src, sum(Bd["classes"].get(px, collections.Counter()).values()), mark))
    kinds = collections.Counter(s["kind"] for s in Bd.get("slots", []))
    print("  置く物 %d 件: %s" % (sum(kinds.values()), "・".join("%s %d" % kv for kv in sorted(kinds.items()))))
    print("[SLOT-CHK] %s（不一致 %d）" % ("✅ 走れる面・当たり・遮るものは前後で一致・取り出した物は仮の形と合わせて元に戻る" if bad == 0 else "🔴", bad))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", default="")
    ap.add_argument("--design", default=os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    ap.add_argument("--compare", nargs=2, default=None)
    a = ap.parse_args()
    if a.dump:
        dump(a.design, a.dump)
        return 0
    if a.compare:
        return compare(*a.compare)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
