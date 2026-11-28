import json, sys
S = json.load(open(r"C:\Users\佐藤　陸\prismfall\prismfall\data\audio\cc_sfx_specs3.json", encoding="utf-8"))
rows = {r["name"]: r for r in S["sounds"]}
for n in sys.argv[1:]:
    r = rows[n]
    pk = r.get("pick")
    c = r["cands"][pk]
    print("==", n, "pick", pk, "part?", r.get("part", ""), "len_ms", r.get("len_ms"), "target", r.get("target_lufs"), "lpf", r.get("lpf_hz"), "lang", r.get("lang"), "stage", r.get("stage"))
    print("  intent:", c.get("intent", "")[:200])
    for L in c.get("layers", []):
        print("  ", json.dumps(L, ensure_ascii=False))
    for k in c:
        if k not in ("layers", "intent"):
            print("  ", k, json.dumps(c[k], ensure_ascii=False)[:400])
