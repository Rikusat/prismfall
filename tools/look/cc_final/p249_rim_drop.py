# -*- coding: utf-8 -*-
"""p249 — 天空の演出: 近くの岩を床より下げる（Ric 2026-11-23 の追記・docs/80 13.19）。
   Ric:「スタジアムの床よりもスタジアム外の岩々が突き出している箇所が散見…天空に建てられた採掘場感を失っている」
        「スタジアムに近い岩は床の高さより下げる → 雲海から少し岩肌が見えているレベルで良い」
   直す前の一覧（data/cc_halo_b.build.json）: 床（z 0）より上 = 縁の崖 20 個（幅 68〜85 m・頂 +3.8〜+9.5 m）と、その頂の岩 38・結晶の台の岩 50・小物 12・目印の遺跡 6、
     肩の崖 6（+0.2〜+1.8 m）・遠くの崖 4（r 542 m・+1.6 m）。崖は縁の結晶（r 246〜296・z 4）を頂に載せる台 = 崖と結晶は 1 つの塊。
   直し = 設計の定数 RIM_DROP（design_c2p.py・既定 36 m・0 = 前）:
     - 縁の結晶の群れと、その下の崖・肩の崖・頂の岩・結晶の台の岩・小物を、形はそのまま RIM_DROP だけ下げる（崖の頂 −32〜−26.5 m = 雲の頂 −46 m の少し上）
     - 目印の遺跡 6 つ（CC_RUIN_01・02・03・05）は今の高さのまま = 遺跡の下だけ細い岩の台（rock の資産 1 つ・積まない）を残す
     - 遠くの崖（r 426〜926）は頂を −2 m 以下へ切るだけ（下げない）。台地（CC_MESA・r 520〜）・渓谷・山は対象外
   py -3 -X utf8 tools/look/cc_final/p249_rim_drop.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(REPO, "tools", "c2n", "designer", "design_c2p.py"), [
    ("ROLES = K.ROLES\n",
     "# 🔴 p249（Ric 2026-11-23・docs/80 13.19「天空に建てられた採掘場」）: スタジアムの外の近い岩を床（z 0）より下げる = 縁の結晶の群れと、それを載せる崖・岩を、形はそのまま\n"
     "#    この m だけ下げる（崖の頂 +3.8〜+9.5 → −32〜−26.5 m = 雲海から少し岩肌が見える）。目印の遺跡は今の高さのまま（cc_slots が下だけ岩の台を残す）。0 = 前の高さ\n"
     "RIM_DROP = 36.0\n"
     "ROLES = K.ROLES\n"),
    ("    K.Board.torus, K.Board.box, CP.chamfered_box = (lambda self, *a, **k: None), box_f, cb_f\n"
     "    try:\n",
     "    K.Board.torus, K.Board.box, CP.chamfered_box = (lambda self, *a, **k: None), box_f, cb_f\n"
     "    o_rim_crys = C.rim_crys\n\n"
     "    def rim_crys_f(B_, R, n, offset, h, n_per, seed, z=0.0, **k):\n"
     "        return o_rim_crys(B_, R, n, offset, h, n_per, seed, z=z - RIM_DROP, **k)      # p249: 縁の結晶の群れ（と台の柱・崖の錨）を下げる。乱数の列は同じ = 位置と形は前のまま\n"
     "    C.rim_crys = rim_crys_f\n"
     "    try:\n"),
    ("        K.Board.torus, K.Board.box, CP.chamfered_box = o_torus, o_box, o_cb\n",
     "        K.Board.torus, K.Board.box, CP.chamfered_box = o_torus, o_box, o_cb\n"
     "        C.rim_crys = o_rim_crys\n"
     "    B.rim_meta = dict(getattr(B, \"rim_meta\", None) or {}, rim_drop=RIM_DROP)      # p249: cc_slots が崖の底・遺跡の台を決める\n"),
])

S = os.path.join(REPO, "tools", "c2n", "kit", "cc_slots.py")
edit(S, [
    ("ROOT_FLOAT_MAX = 0.30               # 崖の面の下に結晶の根元が浮く量の上限（m）= [C2NC-FLOAT] と同じ基準\n",
     "ROOT_FLOAT_MAX = 0.30               # 崖の面の下に結晶の根元が浮く量の上限（m）= [C2NC-FLOAT] と同じ基準\n"
     "# 🔴 p249（Ric 2026-11-23「近い岩を床より下げる」）: 縁の崖と肩の崖の底 = 設計の rim_meta[\"rim_drop\"] だけ下（形は等倍のまま = 結晶の錨も同じだけ下がっている）。_resolve_rim が書く\n"
     "ZB_NEAR = Z_ROCK_BOTTOM\n"
     "FAR_TOP_CAP = -2.0                  # 下げた版: 遠くの崖（設計の第 3 の輪）の頂の上限 m（床より上へ出さない）\n"
     "RUIN_BASE_KEYS = (\"CC_RIMROCK_02\", \"CC_RIMROCK_04\", \"CC_RIMROCK_03\", \"CC_RIMROCK_07\", \"CC_RIMROCK_01\")      # 遺跡の台 = 丈のある岩（1 つ・積まない = C-172）\n"
     "RUIN_BASE_EMBED = 6.0               # 台の底を、下げた崖の頂へ埋める深さ m\n"
     "RUIN_BASE_VMAX = 1.8                # 台の縦の伸ばしの上限（幅の倍率に対して）\n"
     "\n\n"
     "def _ruin_base(rng, ruin, A, z_cliff_top):\n"
     "    \"\"\"下げた崖の上に、今の高さのまま残す遺跡の台（岩の資産 1 つ）。足跡の 9 点（中心 + 縁の 8 点）の下の岩の面が、遺跡の底から 浮き ≤ 0.3 m・埋まり ≤ 3.5 m に入る、いちばん細い岩を探す。\n"
     "       戻り = (インスタンス, 浮きの最大 m, 埋まりの最大 m, 幅 m) / 見つからなければ None\"\"\"\n"
     "    ar = A[ruin[\"key\"]]\n"
     "    hl, ht = 0.5 * ar[\"L\"] * ruin[\"sx\"], 0.5 * ar[\"T\"] * ruin[\"sy\"]\n"
     "    pts = [(0.0, 0.0)] + [(su * hl * 0.9, sv * ht * 0.9) for su, sv in ((1, 1), (1, -1), (-1, -1), (-1, 1), (1, 0), (-1, 0), (0, 1), (0, -1))]\n"
     "    wpts = [_world(u, v, ruin[\"x\"], ruin[\"y\"], ruin[\"yaw\"]) for u, v in pts]\n"
     "    zb = z_cliff_top - RUIN_BASE_EMBED\n"
     "    best = None\n"
     "    keys = [k for k in RUIN_BASE_KEYS if k in A and not A[k].get(\"missing\")]\n"
     "    for width in (14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 27.0, 30.0, 34.0, 38.0):\n"
     "        if width < 2.0 * max(hl, ht) * 0.9:\n"
     "            continue\n"
     "        for key in keys:\n"
     "            a = A[key]\n"
     "            g = _grid(key)\n"
     "            s = width / max(a[\"L\"], a[\"T\"])\n"
     "            for _t in range(24):\n"
     "                yaw = rng.uniform(0.0, 360.0)\n"
     "                hs = []\n"
     "                for wx, wy in wpts:\n"
     "                    ul, vl = _local(wx, wy, ruin[\"x\"], ruin[\"y\"], yaw)\n"
     "                    hs.append(_h_at(g, ul / s, vl / s))\n"
     "                if min(hs) <= 0.0:\n"
     "                    continue\n"
     "                # 縦の倍率 = いちばん低い点の面が、遺跡の底 − 0.3 m に届く最小（浮かない）\n"
     "                sz = (ruin[\"z\"] - 0.3 - zb) / min(hs)\n"
     "                if not (0.75 * s <= sz <= RUIN_BASE_VMAX * s):\n"
     "                    continue\n"
     "                bury = zb + max(hs) * sz - ruin[\"z\"]\n"
     "                if bury > 3.5:\n"
     "                    continue\n"
     "                score = (width, bury)\n"
     "                if best is None or score < best[0]:\n"
     "                    best = (score, {\"kind\": \"rim_rock\", \"key\": key, \"name\": ruin[\"name\"] + \"_base\", \"x\": ruin[\"x\"], \"y\": ruin[\"y\"], \"z\": zb, \"yaw\": yaw,\n"
     "                                    \"sx\": s, \"sy\": s, \"sz\": sz, \"role\": \"ruin_base\"}, 0.3, bury, width)\n"
     "        if best is not None:\n"
     "            break\n"
     "    return None if best is None else best[1:]\n"),
    ("        s0 = (z_a - Z_ROCK_BOTTOM) / (g[\"hmax\"] * 0.95)\n", "        s0 = (z_a - ZB_NEAR) / (g[\"hmax\"] * 0.95)\n"),
    ("        sz = max((rz - ROOT_FLOAT_MAX - Z_ROCK_BOTTOM) / h_i for rz, h_i in zip(rb, hs))\n", "        sz = max((rz - ROOT_FLOAT_MAX - ZB_NEAR) / h_i for rz, h_i in zip(rb, hs))\n"),
    ("\"x\": cx, \"y\": cy, \"z\": Z_ROCK_BOTTOM, \"yaw\": yaw, \"sx\": s, \"sy\": s, \"sz\": sz, \"role\": \"cliff\", \"h_spread\": h_spread}",
     "\"x\": cx, \"y\": cy, \"z\": ZB_NEAR, \"yaw\": yaw, \"sx\": s, \"sy\": s, \"sz\": sz, \"role\": \"cliff\", \"h_spread\": h_spread}"),
    ("                    s = (top_z - Z_ROCK_BOTTOM) / (g[\"hmax\"] * 0.97) * rng_half.uniform(0.95, 1.05)\n",
     "                    s = (top_z - ZB_NEAR) / (g[\"hmax\"] * 0.97) * rng_half.uniform(0.95, 1.05)\n"),
    ("\"name\": \"cliff_x%+d_%d_sh%d\" % (sx, gi, sh), \"x\": cx, \"y\": cy, \"z\": Z_ROCK_BOTTOM, \"yaw\": yaw,",
     "\"name\": \"cliff_x%+d_%d_sh%d\" % (sx, gi, sh), \"x\": cx, \"y\": cy, \"z\": ZB_NEAR, \"yaw\": yaw,"),
    ("        need = s[\"z_top\"] - Z_ROCK_BOTTOM\n",
     "        need = (min(s[\"z_top\"], FAR_TOP_CAP) if rim_drop > 0.0 else s[\"z_top\"]) - Z_ROCK_BOTTOM      # p249: 下げた版 = 遠くの崖も床より上へ出さない\n"),
    ("    anchors = [s for s in slots if s[\"kind\"] == \"rim_anchor\"]\n    ring_slots = [s for s in slots if s[\"kind\"] == \"rim_rock\"]\n    cliffs_all = sorted(",
     "    global ZB_NEAR\n"
     "    rim_drop = float((meta or {}).get(\"rim_drop\", 0.0))      # p249: 縁の結晶の群れ（錨）は設計がこの m だけ下げてある\n"
     "    ZB_NEAR = Z_ROCK_BOTTOM - rim_drop\n"
     "    ruin_bases = []\n"
     "    anchors = [s for s in slots if s[\"kind\"] == \"rim_anchor\"]\n    ring_slots = [s for s in slots if s[\"kind\"] == \"rim_rock\"]\n    cliffs_all = sorted("),
    ("                top_inst.append({\"kind\": \"ruin\", \"key\": key, \"name\": \"%s_ruin\" % o[\"name\"], \"x\": wx, \"y\": wy, \"z\": wz - 0.35, \"yaw\": yaw, \"sx\": sc, \"sy\": sc, \"sz\": sc, \"role\": \"ruin\"})\n",
     "                ruin_o = {\"kind\": \"ruin\", \"key\": key, \"name\": \"%s_ruin\" % o[\"name\"], \"x\": wx, \"y\": wy, \"z\": wz - 0.35 + rim_drop, \"yaw\": yaw, \"sx\": sc, \"sy\": sc, \"sz\": sc, \"role\": \"ruin\"}\n"
     "                top_inst.append(ruin_o)      # p249: 目印の遺跡は今の高さのまま（崖だけ下がる）\n"
     "                if rim_drop > 0.0:\n"
     "                    rb_ = _ruin_base(random.Random(zlib.crc32((\"base:\" + ruin_o[\"name\"]).encode(\"utf-8\"))), ruin_o, A, wz)\n"
     "                    if rb_ is None:\n"
     "                        ruin_bases.append({\"name\": ruin_o[\"name\"], \"ok\": False})\n"
     "                    else:\n"
     "                        top_inst.append(rb_[0])\n"
     "                        ruin_bases.append({\"name\": ruin_o[\"name\"], \"ok\": True, \"key\": rb_[0][\"key\"], \"float\": rb_[1], \"bury\": rb_[2], \"width\": rb_[3],\n"
     "                                           \"top\": ruin_o[\"z\"] + rb_[2], \"v\": rb_[0][\"sz\"] / rb_[0][\"sx\"], \"r\": math.hypot(wx, wy)})\n"),
    ("    rep[\"cliffs\"] = {\n", "    rep[\"rim_drop\"] = {\"m\": rim_drop, \"ruin_bases\": ruin_bases}\n    rep[\"cliffs\"] = {\n"),
    ("def report_lines(rep):\n    out = []\n",
     "def report_lines(rep):\n    out = []\n"
     "    rd = rep.get(\"rim_drop\") or {}\n"
     "    if rd.get(\"m\", 0.0) > 0.0:\n"
     "        bs = rd.get(\"ruin_bases\") or []\n"
     "        bad = [b[\"name\"] for b in bs if not b.get(\"ok\")]\n"
     "        out.append(\"[CC-RIMDROP] 縁の崖と結晶を %.0f m 下げた（Ric 2026-11-23）｜ 今の高さのまま残した目印の遺跡 %d つ = 下だけ岩の台: %s%s\" % (\n"
     "            rd[\"m\"], len(bs), \" / \".join(\"%s（%s・幅 %.0f m・縦 × %.2f・頂 %+.1f m・r %.0f・浮き ≤ %.1f・埋まり %.1f m）\" % (b[\"name\"], b[\"key\"], b[\"width\"], b[\"v\"], b[\"top\"], b[\"r\"], b[\"float\"], b[\"bury\"]) for b in bs if b.get(\"ok\")),\n"
     "            (\" ｜ 🔴 台が見つからない（遺跡が宙に浮く）: \" + \", \".join(bad)) if bad else \"\"))\n"),
])
print("p249 ok")
