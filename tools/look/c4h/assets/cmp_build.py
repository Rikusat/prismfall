# -*- coding: utf-8 -*-
"""C-4H: compare two exports (build.json + gen dir glbs).
   py -3 -X utf8 cmp_build.py <A.build.json> <A gen dir> <B.build.json> <B gen dir> [--label-a 前 --label-b 後]
   Prints: class list diff (per class: tris / flags / file sha), instance list diff per kind (old list unchanged? in order?), slot_kinds / default_mask / lb2 diffs, other top-level keys."""
import hashlib, io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    a = sys.argv[1:]
    ja, da, jb, db = a[0], a[1], a[2], a[3]
    la = a[a.index("--label-a") + 1] if "--label-a" in a else "A"
    lb = a[a.index("--label-b") + 1] if "--label-b" in a else "B"
    A = json.load(io.open(ja, encoding="utf-8"))
    B = json.load(io.open(jb, encoding="utf-8"))
    IGN = {"input_digest", "name", "gen_dir", "_note"}
    print("[CMP] %s = %s ｜ %s = %s" % (la, ja, lb, jb))
    # ---- glb files
    fa = {f: sha(os.path.join(da, f)) for f in sorted(os.listdir(da)) if f.lower().endswith((".glb", ".png"))}
    fb = {f: sha(os.path.join(db, f)) for f in sorted(os.listdir(db)) if f.lower().endswith((".glb", ".png"))}
    same = sorted(f for f in fa if f in fb and fa[f] == fb[f])
    chg = sorted(f for f in fa if f in fb and fa[f] != fb[f])
    gone = sorted(f for f in fa if f not in fb)
    new = sorted(f for f in fb if f not in fa)
    print("[CMP] 生成物のファイル（glb + 面の表 png）: %s %d・%s %d ｜ sha256 が同じ %d・変わった %d・無くなった %d・足された %d" % (la, len(fa), lb, len(fb), len(same), len(chg), len(gone), len(new)))
    for nm, lst in (("変わった", chg), ("無くなった", gone), ("足された", new)):
        if lst:
            print("       %s: %s" % (nm, ", ".join(lst)))
    # ---- classes
    ca, cb = A["classes"], B["classes"]
    cs = sorted(c for c in ca if c in cb and ca[c] == cb[c])
    cc = sorted(c for c in ca if c in cb and ca[c] != cb[c])
    print("[CMP] 類の表: %s %d・%s %d ｜ 同じ %d・変わった %d・無くなった %d・足された %d" % (la, len(ca), lb, len(cb), len(cs), len(cc), len([c for c in ca if c not in cb]), len([c for c in cb if c not in ca])))
    for c in cc:
        d = {k: (ca[c].get(k), cb[c].get(k)) for k in sorted(set(ca[c]) | set(cb[c])) if ca[c].get(k) != cb[c].get(k)}
        print("       変わった類 %s: %s" % (c, json.dumps(d, ensure_ascii=False)))
    for c in sorted(c for c in cb if c not in ca):
        print("       足された類 %s: %s" % (c, json.dumps(cb[c], ensure_ascii=False)))
    for c in sorted(c for c in ca if c not in cb):
        print("       無くなった類 %s" % c)
    # ---- instances
    ia, ib = A.get("instances") or [], B.get("instances") or []
    ka, kb = {}, {}
    for i in ia:
        ka[i["kind"]] = ka.get(i["kind"], 0) + 1
    for i in ib:
        kb[i["kind"]] = kb.get(i["kind"], 0) + 1
    print("[CMP] 資産のインスタンス: %s %d・%s %d（差 %+d）" % (la, len(ia), lb, len(ib), len(ib) - len(ia)))
    for k in sorted(set(ka) | set(kb)):
        print("       %-12s %5d → %5d%s" % (k, ka.get(k, 0), kb.get(k, 0), "" if ka.get(k, 0) == kb.get(k, 0) else "  ← 変わった"))
    pre = ib[:len(ia)] == ia
    sa = [json.dumps(i, sort_keys=True, ensure_ascii=False) for i in ia]
    sb = set(json.dumps(i, sort_keys=True, ensure_ascii=False) for i in ib)
    kept = sum(1 for s in sa if s in sb)
    print("[CMP] 前のインスタンス %d 個のうち、後にそのまま在る物 %d 個（%s）・後の列の先頭 %d 個が前の列と同じ順で一致 = %s" % (len(ia), kept, "✅ 全部" if kept == len(ia) else "🔴 欠けた / 変わった", len(ia), "✅" if pre else "🔴"))
    ta = sum(int((A["assets"].get(i["key"]) or {}).get("tris") or 0) for i in ia)
    tb = sum(int((B["assets"].get(i["key"]) or {}).get("tris") or 0) for i in ib)
    print("[CMP] 資産の三角形（インスタンス × 元の三角形）: %s %s・%s %s（差 %+d）" % (la, format(ta, ","), lb, format(tb, ","), tb - ta))
    # ---- kinds / masks / lb2
    print("[CMP] default_mask: %s → %s" % (A.get("default_mask"), B.get("default_mask")))
    sk_a, sk_b = A.get("slot_kinds") or {}, B.get("slot_kinds") or {}
    for k in sorted(set(sk_a) | set(sk_b)):
        if sk_a.get(k) != sk_b.get(k):
            print("       slot_kinds[%s]: %s → %s" % (k, json.dumps(sk_a.get(k), ensure_ascii=False), json.dumps(sk_b.get(k), ensure_ascii=False)))
    l_a, l_b = A.get("lb2") or {}, B.get("lb2") or {}
    for k in sorted(set(l_a) | set(l_b)):
        if k == "lines":
            continue
        if l_a.get(k) != l_b.get(k):
            print("       lb2[%s]: %s → %s" % (k, json.dumps(l_a.get(k), ensure_ascii=False), json.dumps(l_b.get(k), ensure_ascii=False)))
    am_a, am_b = A.get("asset_mats") or {}, B.get("asset_mats") or {}
    for k in sorted(set(am_a) | set(am_b)):
        if am_a.get(k) != am_b.get(k):
            print("       asset_mats[%s]: %s → %s" % (k, json.dumps(am_a.get(k), ensure_ascii=False), json.dumps(am_b.get(k), ensure_ascii=False)))
    as_a, as_b = A.get("assets") or {}, B.get("assets") or {}
    for k in sorted(set(as_a) | set(as_b)):
        if as_a.get(k) != as_b.get(k):
            print("       assets[%s]: %s → %s" % (k, json.dumps(as_a.get(k), ensure_ascii=False)[:200], json.dumps(as_b.get(k), ensure_ascii=False)[:200]))
    done = {"classes", "instances", "default_mask", "slot_kinds", "lb2", "asset_mats", "assets"} | IGN
    other = [k for k in sorted(set(A) | set(B)) if k not in done and A.get(k) != B.get(k)]
    print("[CMP] ほかの鍵（%d 個）で違う物: %s" % (len(set(A) | set(B)) - len(done & (set(A) | set(B))), ", ".join(other) or "なし"))
    for k in other:
        sa_, sb_ = json.dumps(A.get(k), ensure_ascii=False, sort_keys=True), json.dumps(B.get(k), ensure_ascii=False, sort_keys=True)
        print("       %s: %d 文字 → %d 文字" % (k, len(sa_), len(sb_)))


if __name__ == "__main__":
    main()
