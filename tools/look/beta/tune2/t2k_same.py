# -*- coding: utf-8 -*-
"""tune2: 束の行が、前の束の同じ種・同じ編成の行と数まで同じかを見る（前の束を「前」として使い回してよいかの確かめ）。
  py -3 -X utf8 tools/look/beta/tune2/t2k_same.py <前の束の名前> <今のビルドで回した束の名前>
比べる欄 = 行の全部（wall_sec・exec・t だけ除く = 実時間と引数の字）。bot の一覧は中身まで。計器の行（tune・bot_tune）は「前の束の行が今の束に全部在る」で同じと読む（後のビルドで計器の行が足された）。陰性対照 = --selftest（1 つの数を 1 だけ変えた行・計器の行の数が 1 つ違う行は「違う」と出る）"""
import json, sys, copy
SKIP = {"wall_sec", "exec", "t"}

def load(n):
    out = {}
    for l in open("tools/look/cc_final/s5/%s.jsonl" % n, encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            out[(int(r["seed_arg"]), int(r["comp_arg"]))] = r
    return out

def diff(a, b):
    d = []
    for k in sorted(set(a) | set(b)):
        if k in SKIP:
            continue
        if a.get(k) != b.get(k):
            # 計器の行（tune = 行の一覧・bot_tune = 1 行）は、後のビルドで行や欄が足された = 前の束の行が今の束に全部在れば同じと読む
            if k == "tune" and isinstance(a.get(k), list) and isinstance(b.get(k), list) and all(x in b[k] for x in a[k]):
                continue
            if k == "bot_tune" and isinstance(a.get(k), str) and isinstance(b.get(k), str) and b[k].startswith(a[k]):
                continue
            d.append(k)
    return d

def main():
    if "--selftest" in sys.argv:
        a = {"seed_arg": 1, "comp_arg": 11, "scoreA": 73.0, "bots": [{"name": "X", "dmg": 100}], "wall_sec": 1.0}
        b = copy.deepcopy(a); b["wall_sec"] = 9.9
        c = copy.deepcopy(a); c["bots"][0]["dmg"] = 101
        e = copy.deepcopy(a); e["tune"] = ["x 1", "y 2"]; f = copy.deepcopy(e); f["tune"] = ["x 1", "z 9", "y 2"]; g = copy.deepcopy(e); g["tune"] = ["x 1", "y 3"]
        ok = diff(a, b) == [] and diff(a, c) == ["bots"] and diff(e, f) == [] and diff(e, g) == ["tune"]
        print("selftest %s（同じ = 違い無し・bot の数を 1 変えた = bots が違う）" % ("OK" if ok else "NG"))
        sys.exit(0 if ok else 1)
    A, B = load(sys.argv[1]), load(sys.argv[2])
    common = sorted(set(A) & set(B))
    bad = 0
    for k in common:
        d = diff(A[k], B[k])
        if d:
            bad += 1
            print("🔴 種 %d 編成 %d: 違う欄 %s" % (k[0], k[1], d))
    print("%s 比べた %d 行（今の束 %d 行のうち、前の束にも在る行）・違う行 %d ｜ 除いた欄 = %s" % ("✅" if (bad == 0 and common) else "🔴", len(common), len(B), bad, sorted(SKIP)))
    sys.exit(0 if (bad == 0 and common) else 1)

if __name__ == "__main__":
    main()
