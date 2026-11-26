# -*- coding: utf-8 -*-
"""β 橋と撮影 C: 可動橋の設計の側の洗い出し（読むだけ）。設計の台本（design_c2p）が可動橋のために書いた形を全部並べる:
   ① B.placeholders（仮の形の札 = 何・発注の番号・類）② 設計の記録（box・obox・pillar ほか）のうち名前が tb_ で始まる物と、類が BR_* / PH_* の物
   ③ data/cc_halo_b.build.json の類の扱い（placeholder・collide・walk・三角形）と、資産へ替わった種類（slot_report）。
   出力 = C:/xgear_tools/board/p_design_census.json + 標準出力の表。 py -3 -X utf8 tools/look/beta/board/p_design_census.py"""
import collections
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
for p in ("tools", os.path.join("tools", "c2n", "kit"), os.path.join("tools", "c2n", "designer")):
    sys.path.insert(0, os.path.join(REPO, p))
os.environ.setdefault("C2P_FAST", "1")
import export_ue as EU  # noqa: E402

# 🔴 相談役の指摘（2026-11-27）: 設計の記録（B.slots）は種類の枠の中の物しか持たない = 可動橋の箱（tb_*）は 1 行も出なかった → 箱を書く口（Board.box）を包んで名前・類・寸法・当たりを控える
import c2n_kit as K  # noqa: E402
BOXES = []
_o_box = K.Board.box


def _box(self, name, *a_, **k_):
    if str(name).startswith("tb_"):
        mat = a_[7] if len(a_) >= 8 else k_.get("mat")
        BOXES.append({"name": str(name), "x": a_[0], "y": a_[1], "L": a_[2], "T": a_[3], "H": a_[4], "z": a_[6] if len(a_) > 6 else k_.get("z"), "cls": mat, "solid": bool(k_.get("solid", True))})
    return _o_box(self, name, *a_, **k_)


K.Board.box = _box
B = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2p.py"))
K.Board.box = _o_box
J = json.load(open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
out = {"placeholders": B.placeholders, "records": [], "classes": {}}
print("[DC] 仮の形の札 %d 行（B.placeholders）" % len(B.placeholders))
for q in B.placeholders:
    print("   %-14s %-22s %s ｜ 発注 = %s" % (q["cls"], q["name"], q["what"], q["order"]))
recs = getattr(B, "records", None) or getattr(B, "_rec", None) or getattr(B, "REC", None) or []
print("[DC] 設計の記録の欄: %s" % [k for k in dir(B) if "rec" in k.lower()])
n = 0
for r in recs:
    nm, cls = str(r.get("name", "")), str(r.get("cls", ""))
    if nm.startswith("tb_") or cls.startswith(("BR_", "PH_")):
        n += 1
        out["records"].append({k: r.get(k) for k in ("name", "cls", "src", "x", "y", "z", "L", "T", "H", "yaw")})
        print("   記録 %-26s 類 %-12s src %-6s 位置 (%.1f, %.1f, %.1f) 寸法 %.1f × %.1f × %.1f" % (nm, cls, r.get("src"), r.get("x", 0), r.get("y", 0), r.get("z", 0), r.get("L", 0), r.get("T", 0), r.get("H", 0)))
print("[DC] 可動橋の記録 %d 行" % n)
for k, c in J["classes"].items():
    if k.startswith(("BR_", "PH_")) or c.get("placeholder"):
        out["classes"][k] = {kk: c.get(kk) for kk in ("placeholder", "collide", "walk", "tris", "moves", "when")}
        print("   類 %-14s %s" % (k, out["classes"][k]))
seen = set()
print("[DC] 可動橋の箱（Board.box・名前が tb_）%d 行（同じ名前の写しは 1 行に）" % len(BOXES))
for q in BOXES:
    if q["name"] in seen:
        continue
    seen.add(q["name"])
    c = J["classes"].get(q["cls"], {})
    print("   箱 %-22s 類 %-9s 寸法 %.1f × %.1f × %.1f m・底 z %.1f・当たり %s ｜ 類の扱い: 仮の形 %s" % (q["name"], q["cls"], q["L"], q["T"], q["H"], q["z"] or 0.0, "在る" if q["solid"] else "無い", "✅（資産が入の間は隠す）" if c.get("placeholder") else "いいえ = 今もこの箱が見える"))
ob = collections.Counter()
for o in (getattr(B, "obox_rec", None) or []):
    ob[str(o.get("cls"))] += 1
print("[DC] 箱（c2p_tools.obox = 向きの付いた箱）類ごとの数: %s" % dict(ob))
out["boxes"] = BOXES
out["obox_by_cls"] = dict(ob)
json.dump(out, open("C:/xgear_tools/board/p_design_census.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
