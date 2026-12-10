# -*- coding: utf-8 -*-
# tune6 段 1: 建材の記録（data/cc_halo_b.build.json）の前と後の差 = 置いた物（instances）・柵・類ごとのメッシュ・当たりの箱の数。
#   「変わったのは遮蔽の撤去だけ」を、(種類, 名前) の集合の差で確かめる。
#   使い方: py -3 -X utf8 t6_inst_diff.py <前.build.json> <後.build.json>
import collections
import io
import json
import sys

KEEP = ("core_cov",)
CUT = ("lane_cov", "sub_cov", "flank_cov", "isle_cov")


def load(p):
    return json.load(io.open(p, encoding="utf-8"))


def key(i):
    return (i["kind"], i.get("name", ""), i["key"])


def main():
    a, b = load(sys.argv[1]), load(sys.argv[2])
    ia, ib = collections.Counter(key(i) for i in a["instances"]), collections.Counter(key(i) for i in b["instances"])
    gone, new = ia - ib, ib - ia
    print("置いた物: 前 %d → 後 %d（消えた %d・増えた %d）" % (len(a["instances"]), len(b["instances"]), sum(gone.values()), sum(new.values())))
    by = collections.Counter()
    bad = []
    for (kind, name, k_), n in sorted(gone.items()):
        by[(kind, k_)] += n
        if not name.startswith(CUT):
            bad.append((kind, name, k_))
    for (kind, k_), n in sorted(by.items()):
        print("  消えた: 種類 %-9s 資産 %-18s %d 個" % (kind, k_, n))
    print("  消えた物のうち、名前が外す置き場（%s）でない物: %d %s" % (" / ".join(CUT), len(bad), "✅" if not bad else "🔴 " + str(bad[:6])))
    print("  増えた物: %d %s" % (sum(new.values()), "✅" if not new else "🔴 " + str(list(new)[:6])))
    left = collections.Counter((i["kind"], i["key"]) for i in b["instances"] if i["kind"] in ("cover", "s2_cover", "s3_cover"))
    names = sorted(set(i.get("name", "").rsplit("_", 1)[0] if i["kind"] != "cover" else i.get("name", "") for i in b["instances"] if i["kind"] in ("cover", "s2_cover", "s3_cover")))
    print("  残った遮蔽: %s ｜ 名前 %s %s" % (dict(left), names, "✅" if all(n.startswith(KEEP) for n in names) else "🔴"))
    # 位置が動いた物（同じ種類・名前で x / y / z / yaw が違う）
    pa = {(i["kind"], i.get("name", ""), i["key"], n): i for n, i in enumerate(a["instances"])}
    da = collections.defaultdict(list)
    for i in a["instances"]:
        da[key(i)].append((i["x"], i["y"], i["z"], i["yaw"], i.get("sx"), i.get("sy"), i.get("sz")))
    db = collections.defaultdict(list)
    for i in b["instances"]:
        db[key(i)].append((i["x"], i["y"], i["z"], i["yaw"], i.get("sx"), i.get("sy"), i.get("sz")))
    moved = [k for k in db if k in da and sorted(da[k], key=str) != sorted(db[k], key=str)]
    print("  両方に在って位置・向き・倍率が違う物: %d %s" % (len(moved), "✅" if not moved else "🔴 " + str(moved[:6])))
    # ほかの欄
    for f in ("fences", "fence_loops", "halo_col", "lantern_lights"):
        va, vb = a.get(f), b.get(f)
        print("  %s: %s" % (f, "同じ ✅" if va == vb else "違う 🔴（前 %s・後 %s）" % (len(va) if hasattr(va, "__len__") else va, len(vb) if hasattr(vb, "__len__") else vb)))
    for f in ("spawn_a", "look", "core", "states", "zone_r", "zone_r_in", "slot_kinds", "default_mask", "walk_classes", "marker", "s9", "mist", "fence_counts"):
        print("  %s: %s" % (f, "同じ ✅" if a.get(f) == b.get(f) else "違う 🔴"))
    ca, cb = a["classes"], b["classes"]
    diff = []
    for c in sorted(set(ca) | set(cb)):
        x, y = ca.get(c), cb.get(c)
        if x != y:
            diff.append(c)
            print("  類 %s: 前 %s" % (c, {k: v for k, v in (x or {}).items() if k != "file"}))
            print("  %s  後 %s" % (" " * (len(c) + 2), {k: v for k, v in (y or {}).items() if k != "file"}))
    print("  違う類: %s（遮蔽の箱 = COVER・その縁 = TRIM / GUNMETAL・上の白い線 = GLOW_W のはず）" % diff)
    print("  solids_on_walk_bad: 前 %s → 後 %s" % (a.get("solids_on_walk_bad"), b.get("solids_on_walk_bad")))


if __name__ == "__main__":
    main()
