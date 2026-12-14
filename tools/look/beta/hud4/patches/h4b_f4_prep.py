# -*- coding: utf-8 -*-
"""HUD4b 段 F4（Ric 2026-12-15）: 整える台本 xgear_ui_prep_h4.py に「板の形の内に収まる横の帯 3 本」（H4MBand）を足す。
   口 1（xgear.CCHud4Blur 1 = 板ごとの Slate のぼかし）の箱は、形の外接の箱を角の落としの分だけ内へ寄せた角の丸い四角だった
   = 形の外へ出る（得点の紋 21 %・ほか 1〜7 % = REPORT_hud4b §F4 の表）。帯 = 行ごとの最長の連なりの共通の幅を、
   動的計画で 3 本に分けて面積を最大にする（形の外 0 画素・形の 71〜88 % を覆う = bands_dp.py の測り）。
   前の台本の結果は変えない（絵も他の数も同じ）。前の行（mband の無い _mask）は書いた絵から測って足す（絵は書き直さない）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8").read()


def rep(s, a, b, n=1):
    c = s.count(a)
    assert c == n, (c, a[:80])
    return s.replace(a, b)


s = rep(s, "def rr_sock(a, thr=0.5):\n",
        "def mask_bands(a, K=3, margin=1, thr=0.5):\n"
        "    \"\"\"🔴 HUD4b 段 F4: 板の形の内に収まる横の帯（最大 K 本・[x0, y0, x1, y1] の画素）= 口 1 の板ごとのぼかしを形の外へ出さない。\n"
        "    行ごとの最長の連なり [lo, hi) の共通（max lo・min hi）を、行を K 個までの塊に分けて面積が最大になるように選ぶ（飛ばす行も可）\"\"\"\n"
        "    S = a[..., 3] > thr\n"
        "    N = S.shape[0]\n"
        "    lo = np.zeros(N, int)\n"
        "    hi = np.zeros(N, int)\n"
        "    for y in range(N):\n"
        "        row = S[y]\n"
        "        if not row.any():\n"
        "            continue\n"
        "        d = np.diff(np.concatenate([[0], row.astype(int), [0]]))\n"
        "        st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)\n"
        "        j = int(np.argmax(en - st))\n"
        "        lo[y], hi[y] = st[j], en[j]\n"
        "    best = np.full((K + 1, N + 1), -1.0)\n"
        "    best[0, :] = 0.0\n"
        "    arg = {}\n"
        "    for k in range(1, K + 1):\n"
        "        for j in range(N + 1):\n"
        "            b, bi = (best[k, j - 1], ('skip',)) if j > 0 else (-1.0, None)\n"
        "            if best[k - 1, j] > b:\n"
        "                b, bi = best[k - 1, j], ('fewer',)\n"
        "            mx, mn = -10 ** 9, 10 ** 9\n"
        "            for i in range(j - 1, -1, -1):\n"
        "                mx, mn = max(mx, lo[i]), min(mn, hi[i])\n"
        "                w = mn - mx\n"
        "                if w <= 0:\n"
        "                    break\n"
        "                v = best[k - 1, i] + (j - i) * w\n"
        "                if v > b:\n"
        "                    b, bi = v, ('seg', i, mx, mn)\n"
        "            best[k, j] = b\n"
        "            arg[(k, j)] = bi\n"
        "    out, k, j = [], K, N\n"
        "    while k > 0 and j > 0:\n"
        "        t = arg.get((k, j))\n"
        "        if t is None:\n"
        "            break\n"
        "        if t[0] == 'skip':\n"
        "            j -= 1\n"
        "        elif t[0] == 'fewer':\n"
        "            k -= 1\n"
        "        else:\n"
        "            i, x0, x1 = t[1], int(t[2]), int(t[3])\n"
        "            if (j - i) > 2 * margin and (x1 - x0) > 2 * margin:\n"
        "                out.append([x0 + margin, int(i) + margin, x1 - margin, int(j) - margin])\n"
        "            j = i\n"
        "            k -= 1\n"
        "    return out[::-1]\n"
        "\n\n"
        "def rr_sock(a, thr=0.5):\n")
# 新しく作る _mask（3 か所 = 部品・半分の紋 2 種）に帯を足す
s = rep(s, "meta[\"mch\"] = chamfer(a, mb)\n", "meta[\"mch\"] = chamfer(a, mb)\n                meta[\"mband\"] = mask_bands(a)   # 🔴 HUD4b 段 F4\n", 3)
# 前と同じで書かない行（mband が無い _mask）= 書いた絵から測って足す
s = rep(s, "            rows.append(o)\n            n_keep += 1\n            continue\n",
        "            if uid.endswith(\"_mask\") and \"mband\" not in o:   # 🔴 HUD4b 段 F4: 前の行 = 書いた絵（同じ）から帯を測って足す（絵は書き直さない）\n"
        "                o = dict(o)\n"
        "                o[\"mband\"] = mask_bands(M.to_f(Image.open(outp)))\n"
        "            rows.append(o)\n            n_keep += 1\n            continue\n")
s = rep(s, "    L.append(\"\\tinline constexpr float H4MC[%d] = { %s };\" % (max(1, len(names)), \", \".join(\"%.1ff\" % v for v in MC) or \"0.f\"))\n",
        "    L.append(\"\\tinline constexpr float H4MC[%d] = { %s };\" % (max(1, len(names)), \", \".join(\"%.1ff\" % v for v in MC) or \"0.f\"))\n"
        "    # 🔴 HUD4b 段 F4: 板の形の内の横の帯 3 本（口 1 の板ごとのぼかし = 形の外へ出さない）。無い帯 = 0\n"
        "    BD = []\n"
        "    for n in names:\n"
        "        bl = (h4.get(\"H4_\" + n + \"_mask\", {}).get(\"mband\") or [])[:3]\n"
        "        bl = bl + [[0, 0, 0, 0]] * (3 - len(bl))\n"
        "        BD.append(\"{ \" + \", \".join(\"{ %d.f, %d.f, %d.f, %d.f }\" % tuple(b) for b in bl) + \" }\")\n"
        "    L.append(\"\\tinline constexpr float H4MBand[%d][3][4] = { %s };\" % (max(1, len(names)), \", \".join(BD) or \"{ { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }\"))\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("OK prep bands")
