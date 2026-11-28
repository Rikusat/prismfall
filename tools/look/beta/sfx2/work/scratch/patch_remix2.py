# -*- coding: utf-8 -*-
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/xgear_sfx_remix2.py"
s = io.open(p, encoding="utf-8").read()
rep = [
    ("    by_name, contribs, skipped = {}, [], 0\n", "    by_name, contribs, skipped = {}, [], 0\n    parts = []   # (名前, 始め, 波) = 落ちた窓の中身を名指すため\n"),
    ("        mix[s:s + len(z)] += z\n    tt = np.arange(0, n, FS // 10) / FS\n", "        mix[s:s + len(z)] += z\n        parts.append((e[\"name\"], s, z))\n    tt = np.arange(0, n, FS // 10) / FS\n"),
    ("    return mix, routine, by_name, contribs, skipped\n", "    return mix, routine, by_name, contribs, skipped, parts\n"),
    ("    mix, routine, by_name, contribs, skipped = mixdown(evs, endg, bank)\n", "    mix, routine, by_name, contribs, skipped, parts = mixdown(evs, endg, bank)\n"),
    ("        rows.append({\"t\": e[\"t\"], \"name\": e[\"name\"], \"snr\": snr, \"snr_low\": snr_low, \"other_imp\": other})\n",
     "        why = \"\"\n"
     "        if not other and (snr < 3.0 or snr_low < 0.0):\n"
     "            en = {}\n"
     "            for nm, ps, pz in parts:\n"
     "                if nm == e[\"name\"]:\n"
     "                    continue\n"
     "                lo, hi = max(ps, w0), min(ps + len(pz), w1)\n"
     "                if hi > lo:\n"
     "                    en[nm] = en.get(nm, 0.0) + float(np.sum(kweight(pz, FS)[lo - ps:hi - ps] ** 2)) if len(pz) > 64 else en.get(nm, 0.0)\n"
     "            tot = sum(en.values()) + 1e-20\n"
     "            why = \"・\".join(\"%s %.0f%%\" % (k, 100 * v / tot) for k, v in sorted(en.items(), key=lambda kv: -kv[1])[:5])\n"
     "        rows.append({\"t\": e[\"t\"], \"name\": e[\"name\"], \"snr\": snr, \"snr_low\": snr_low, \"other_imp\": other, \"why\": why, \"vol\": e[\"vol\"]})\n"),
    ("    txt = \"\\n\".join(L) + \"\\n\"\n",
     "    for lab, r in ((\"第 1 段\", r1), (\"第 2 段\", r2)):\n"
     "        bad = [x for x in r[\"rows\"] if x[\"why\"]]\n"
     "        if bad:\n"
     "            L += [\"\", \"落ちた窓（%s・その音より大きかった相手 = K 重みの力の割合）:\" % lab, \"\"]\n"
     "            L += [\"- `%s` t=%.1f 秒・音量 %.2f・K 重みの比 %+.1f dB・低音の比 %+.1f dB ← %s\" % (x[\"name\"], x[\"t\"], x[\"vol\"], x[\"snr\"], x[\"snr_low\"], x[\"why\"]) for x in bad[:12]]\n"
     "    txt = \"\\n\".join(L) + \"\\n\"\n"),
]
for a_, b_ in rep:
    assert s.count(a_) == 1, a_[:70]
    s = s.replace(a_, b_)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
