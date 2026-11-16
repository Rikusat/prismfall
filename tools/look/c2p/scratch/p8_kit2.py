# -*- coding: utf-8 -*-
# C-2P 段 1: 設計の台本（design_c2p）を kit へつなぐ = 周回の足し物・類の表（class_info）・柵の切り欠き（葉の根元）・葉の下の欄干の飾り・遮蔽の混ぜの表
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " "))


EU = r"tools\c2n\kit\export_ue.py"
# 1) 周回: 設計が足す周回（loops_extra）を今の 8 本の後ろへ。層と落ちる点の印 = x,y^層!drop（C++ の読み手は x,y の後ろの印を読み飛ばす）
sub(EU, "    for lp in B.loops:\n        L.append(\"loop | %s | %s\" % (lp[\"name\"], \";\".join(\"%.2f,%.2f\" % (p[0], p[1]) for p in lp[\"pts\"])))\n",
    "    for lp in B.loops:\n        L.append(\"loop | %s | %s\" % (lp[\"name\"], \";\".join(\"%.2f,%.2f\" % (p[0], p[1]) for p in lp[\"pts\"])))\n"
    "    # 🔴 C-2P: 設計が足す周回（外環の縁をなぞる・中州・橋 → 落とし口 → 内部）。印 = ^1（葉の上 = 2 層目）・!drop（この点で落とし口へ落ちる）\n"
    "    for lp in getattr(B, \"loops_extra\", None) or []:\n"
    "        lv_, dr_ = lp.get(\"level\") or [], set(lp.get(\"drops\") or [])\n"
    "        L.append(\"loop | %s | %s\" % (lp[\"name\"], \";\".join(\n"
    "            \"%.2f,%.2f%s%s\" % (p[0], p[1], \"^1\" if (k < len(lv_) and lv_[k]) else \"\", \"!drop\" if k in dr_ else \"\") for k, p in enumerate(lp[\"pts\"]))))\n")
# 2) 類の表: 設計の class_info を当たり・走れる・動かせる・仮の形・UE に出さない へ
sub(EU, "        bp_ = bridge_part(c)                                       # 🔴 C-2P: 可動橋の類（走れる面の格子には入れない 2 層目）\n        if bp_:\n            collide = bp_[1] in (\"LEAF\", \"BAR\", \"CHUTE\")\n",
    "        bp_ = bridge_part(c)                                       # 🔴 C-2P: 可動橋の類（走れる面の格子には入れない 2 層目）\n        if bp_:\n            collide = bp_[1] in (\"LEAF\", \"BAR\", \"CHUTE\")\n"
    "        ci_ = cinfo.get(c)                                         # 🔴 C-2P: 設計の類の表（増築の類の当たり・走れる・仮の形）\n"
    "        if ci_ is not None:\n"
    "            if ci_.get(\"hide_in_engine\"):\n"
    "                continue                                           # 置き場の印（PH_RELIC）= UE では出さない（RELIC_01 を C++ が置く）\n"
    "            collide = bool(ci_.get(\"collide\"))\n")
sub(EU, "        if c in ph_cls:\n            classes[c][\"placeholder\"] = True       # 🔴 C-2P: 仮の形 = 18 が縞の材とタグ CCK_PH を付ける\n",
    "        if ci_ is not None:\n"
    "            classes[c][\"walk\"] = bool(ci_.get(\"walk\"))\n"
    "            if ci_.get(\"moves\"):\n"
    "                classes[c][\"movable\"] = True\n"
    "            if ci_.get(\"collide\") or ci_.get(\"moves\"):\n"
    "                classes[c][\"nanite\"] = False\n"
    "        if c in ph_cls or (ci_ or {}).get(\"placeholder\"):\n            classes[c][\"placeholder\"] = True       # 🔴 C-2P: 仮の形 = 18 が縞の材とタグ CCK_PH を付ける\n")
sub(EU, "    ph_cls = {h[\"cls\"] for h in (getattr(B, \"placeholders\", None) or []) if h.get(\"cls\")}\n",
    "    ph_cls = {h[\"cls\"] for h in (getattr(B, \"placeholders\", None) or []) if h.get(\"cls\")}\n"
    "    cinfo = getattr(B, \"class_info\", None) or {}\n")
# 3) 柵: 積み替えの台の内の縁のうち、葉の幅の所は閂（BR_*_BAR）と葉が持つ = 落下止めの箱を切り欠く
sub(EU, "        out.append({\"cx\": w[\"cx\"], \"cy\": w[\"cy\"], \"len\": w[\"len\"], \"thick\": w[\"thick\"], \"yaw\": w[\"yaw\"],\n                    \"z0\": round(min(zs) - 2.0, 2), \"z1\": round(max(zs) + 2.5, 2)})\n    return out, n_loop\n",
    "        out.append({\"cx\": w[\"cx\"], \"cy\": w[\"cy\"], \"len\": w[\"len\"], \"thick\": w[\"thick\"], \"yaw\": w[\"yaw\"],\n                    \"z0\": round(min(zs) - 2.0, 2), \"z1\": round(max(zs) + 2.5, 2)})\n"
    "    out, n_cut = _cut_fences_at_bridges(B, out)\n"
    "    if n_cut:\n"
    "        print(\"[CC-KIT] 🔴 C-2P: 可動橋の葉の根元（積み替えの台の内の縁・葉の幅）で落下止めの箱を切り欠いた %d か所 = そこは閂（立っている間・倒れる間）と葉（倒れた姿）が止める\" % n_cut)\n"
    "    return out, n_loop\n\n\n"
    "def _cut_fences_at_bridges(B, boxes):\n"
    "    \"\"\"葉の軸の線の上（軸の点から法線の向きに ±2.5m の内・軸の向きにほぼ平行）の柵の箱から、軸の点 ± 葉の幅の半分 の区間を切り抜く\"\"\"\n"
    "    brs = getattr(B, \"bridges\", None) or []\n"
    "    if not brs:\n"
    "        return boxes, 0\n"
    "    out, n_cut = [], 0\n"
    "    for w in boxes:\n"
    "        a = math.radians(w[\"yaw\"])\n"
    "        ux, uy = math.cos(a), math.sin(a)\n"
    "        segs = [(-w[\"len\"] / 2.0, w[\"len\"] / 2.0)]\n"
    "        for b in brs:\n"
    "            px, py = float(b[\"pivot\"][0]), float(b[\"pivot\"][1])\n"
    "            ax, ay = float(b[\"axis\"][0]), float(b[\"axis\"][1])\n"
    "            if abs(ux * ax + uy * ay) < 0.9:\n"
    "                continue                                   # 軸の線と平行でない箱\n"
    "            dx, dy = w[\"cx\"] - px, w[\"cy\"] - py\n"
    "            if abs(dx * (-ay) + dy * ax) > 2.5:\n"
    "                continue                                   # 軸の線から離れている\n"
    "            hw = 0.5 * float(b.get(\"width\", 10.0)) + 0.3\n"
    "            # 箱の線の上の座標 s（箱の中心 = 0）で、軸の点の位置と切る区間\n"
    "            s0 = -(dx * ux + dy * uy)\n"
    "            lo, hi = s0 - hw, s0 + hw\n"
    "            nxt = []\n"
    "            for (p, q) in segs:\n"
    "                if hi <= p or lo >= q:\n"
    "                    nxt.append((p, q))\n"
    "                    continue\n"
    "                n_cut += 1\n"
    "                if lo - p > 0.3:\n"
    "                    nxt.append((p, lo))\n"
    "                if q - hi > 0.3:\n"
    "                    nxt.append((hi, q))\n"
    "            segs = nxt\n"
    "        for (p, q) in segs:\n"
    "            m = 0.5 * (p + q)\n"
    "            out.append(dict(w, cx=w[\"cx\"] + ux * m, cy=w[\"cy\"] + uy * m, len=q - p))\n"
    "    return out, n_cut\n")
# 4) 葉の下の水道橋の欄干の飾り（rail）を置かない（葉の下面とのすき間 0.24 → 1.7m = 設計役の頼み 7）
sub(EU, "        if i_[\"kind\"] == \"beam\":\n            i_ = dict(i_, sx=float(i_[\"sx\"]) * 1.035)\n        keep_.append(i_)\n    inst = keep_\n",
    "        if i_[\"kind\"] == \"beam\":\n            i_ = dict(i_, sx=float(i_[\"sx\"]) * 1.035)\n"
    "        if i_[\"kind\"] == \"rail\" and any(abs(((math.degrees(math.atan2(i_[\"y\"], i_[\"x\"])) - float(b_.get(\"ang\", 999.0)) + 180.0) % 360.0) - 180.0) <= 4.0\n"
    "                                         for b_ in (getattr(B, \"bridges\", None) or [])):\n"
    "            n_rail_cut += 1                                # 🔴 C-2P: 葉の下の欄干の飾り（方位 ± 4°）= 置かない\n"
    "            continue\n"
    "        keep_.append(i_)\n    inst = keep_\n"
    "    if n_rail_cut:\n"
    "        print(\"[CC-FIX] 🔴 C-2P: 可動橋の葉の下の水道橋の欄干の飾り %d 個を置かない（葉の下面とのすき間 0.24 → 1.7m）\" % n_rail_cut)\n")
sub(EU, "    n_in_mesa = 0\n    keep_ = []\n", "    n_in_mesa = 0\n    n_rail_cut = 0\n    keep_ = []\n")

# 5) 遮蔽の混ぜの表 = 新しい置き場（内部 4・中州 6）。鍵 = (|x|, |y|, 側) のいちばん近い行（2m 以内）
S2 = r"tools\c2n\kit\cc_stage2.py"
s = io.open(R + "\\" + S2, encoding="utf-8", newline="").read()
a = s.index("COVER_MIX = {\n")
b = s.index("}\n", a) + 2
new_tab = (
    "COVER_MIX = {\n"
    "    # 🔴 C-2P（docs/83・Ric 2026-11-15）: 闘技場の環の 8 基は無くなり（コアの輪の外は回廊）、内部の対角 4 基と中州 3 基 × 2 が足された。(|x|, |y|, 側) のいちばん近い行（2m 以内）で引く\n"
    "    (12.0, 12.0, \"W\"): \"CC_WALL_FLUSH_01\", (12.0, 12.0, \"E\"): \"CC_COVER_BOX_10B\",          # コアの内部の対角（10m）\n"
    "    (0.0, 146.0, \"C\"): \"CC_COVER_BOX_10B\",                                               # 中央レーン 1（10m）\n"
    "    (0.0, 78.0, \"C\"): \"CC_WALL_FLUSH_03\",                                                # 中央レーン 2（坂の上・10m）\n"
    "    (98.0, 0.0, \"W\"): \"CC_WALL_FLUSH_01\", (98.0, 0.0, \"E\"): \"CC_WALL_FLUSH_03\",            # 門前の広場（前のサブ拠点）の遮蔽（6m）\n"
    "    (43.4, 120.5, \"W\"): \"CC_COVER_BOX_10B\", (43.4, 120.5, \"E\"): \"CC_WALL_FLUSH_03\",        # 側面の遮蔽（6m）\n"
    "    (126.2, 114.9, \"W\"): \"CC_WALL_FLUSH_03\", (114.5, 95.7, \"W\"): \"CC_COVER_BOX_10B\", (137.0, 95.2, \"W\"): \"CC_WALL_FLUSH_01\",   # 中州（西の 2 つ・6m × 3）\n"
    "}\n"
    "\n\n"
    "def cover_mix_key(cx, cy):\n"
    "    side = \"C\" if abs(cx) < 0.5 else (\"W\" if cx < 0 else \"E\")\n"
    "    best = min((k for k in COVER_MIX if k[2] == side), key=lambda k: math.hypot(abs(cx) - k[0], abs(cy) - k[1]), default=None)\n"
    "    if best is None or math.hypot(abs(cx) - best[0], abs(cy) - best[1]) > 2.0:\n"
    "        return None\n"
    "    return best\n")
s = s[:a] + new_tab + s[b:]
old = ("            mk = (int(round(abs(cx))), int(round(abs(cy))), \"C\" if abs(cx) < 0.5 else (\"W\" if cx < 0 else \"E\"))\n"
       "            assert mk in COVER_MIX, \"🔴 遮蔽の混ぜの表に無い置き場 %s（%s）\" % (mk, s_[\"name\"])\n")
assert s.count(old) == 1
s = s.replace(old, "            mk = cover_mix_key(cx, cy)\n"
                   "            assert mk is not None, \"🔴 遮蔽の混ぜの表に無い置き場 (%.1f, %.1f)（%s）\" % (cx, cy, s_[\"name\"])\n")
io.open(R + "\\" + S2, "w", encoding="utf-8", newline="").write(s)
print("ok cc_stage2 cover table")
