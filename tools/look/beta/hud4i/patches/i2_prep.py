# -*- coding: utf-8 -*-
"""HUD4i 直し ②（HG_parts_audit.md #14）: 節の丸の中に残る細い線を、UE に入れる形へ整える道具（tools/ui/xgear_ui_prep_h4.py）の側で消す。
  原因（ディレクターの台本 hud4/src/draw.py の render_parts）: 板の縁の 1 px の細い線（白 45 %）を引いた後、節の丸の中を消す塗り（DEST_OUT）の色が
  白 45 % のまま = 45 % しか消えない → 丸の中に 0.45 × 0.55 = 24.75 %（α 63）の線が残る。
  ディレクターの原本（src と PNG）は書き換えない = CC の生成物（_game/）だけが変わる。版 h4k → h4l。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (s.count(a), a[:70])
    return s.replace(a, b)


s = rep(s, 'HUD4_VER = "h4k"', 'HUD4_VER = "h4l"   # 🔴 HUD4i 直し ②: 節の丸の中に残る細い線を消す（clean_nodes）。前 = h4k')
s = rep(s, "def _sat(a):\n",
        "# 🔴 HUD4i 直し ②（Ric 2026-12-17「節の丸の中は、すりガラスも線も無い」・HG_parts_audit.md #14）\n"
        "#    部品 v3.3 の絵は、板の縁の 1 px の細い線（白 45 %）が節の丸の中に 24.75 %（α 63）で残っている（描く台本の消す塗りが 45 % の色のまま）。\n"
        "#    ここで消す: 節の位置と大きさ = hud4/vertices の JSON（1 倍の座標）を、描く台本と同じ決まりで画素にそろえた値。\n"
        "#      丸の線の内の縁より完全に内の画素 = α 0 / 内の縁にまたがる画素 = α を「丸の線だけの被り」まで下げる（丸の線そのものは触らない）。\n"
        "#    丸の中に細い線の残りより濃い物（α > 0.27）が在れば止める（細い線でない物を消さない）。\n"
        "_NODES = {}\n"
        "NODE_STAT = {}   # id → (節の数, 消した画素, 消した α の最大 × 255)\n"
        "\n"
        "\n"
        "def _wsnap(w):\n"
        "    return 1.0 if w < 1.8 else (2.0 if w < 2.8 else (3.0 if w < 4.0 else float(round(w))))\n"
        "\n"
        "\n"
        "def _nodes(base, core):\n"
        "    if not _NODES:\n"
        "        import json\n"
        "        p = os.path.join(base, \"hud4\", \"vertices\", \"XGEAR_HUD4_parts_v3_vertices.json\")\n"
        "        if os.path.exists(p):\n"
        "            for e in json.load(io.open(p, encoding=\"utf-8\")):\n"
        "                _NODES[e[\"name\"]] = [(np.floor(d[\"x\"]) + 0.5, np.floor(d[\"y\"]) + 0.5, float(d[\"r\"]), _wsnap(d[\"w\"])) for d in e[\"items\"] if d.get(\"kind\") == \"N\"]\n"
        "        _NODES.setdefault(\"\", [])\n"
        "    return _NODES.get(core, [])\n"
        "\n"
        "\n"
        "def _core_of(src):\n"
        "    b = os.path.basename(src)[len(\"XGEAR_HUD4_\"):-4]\n"
        "    for suf in (\"_nobar_red\", \"_nobar\", \"_red\"):\n"
        "        if b.endswith(suf):\n"
        "            return b[:-len(suf)]\n"
        "    return b\n"
        "\n"
        "\n"
        "def clean_nodes(a, base, src, kx, uid):\n"
        "    \"\"\"節の丸の中の細い線の残りを消した絵を返す。a = (H, W, 4) 0〜1。板の形・照りには呼ばない\"\"\"\n"
        "    nodes = _nodes(base, _core_of(src))\n"
        "    if not nodes:\n"
        "        return a\n"
        "    a = a.copy()\n"
        "    H, W = a.shape[:2]\n"
        "    n_px, a_max, SS = 0, 0.0, 8\n"
        "    for (x, y, r, w) in nodes:\n"
        "        cx, cy, ro, wi = x * kx, y * kx, r * kx, w * kx\n"
        "        rin = ro - wi * 0.5\n"
        "        x0, x1, y0, y1 = max(0, int(cx - ro - 2)), min(W, int(cx + ro + 3)), max(0, int(cy - ro - 2)), min(H, int(cy + ro + 3))\n"
        "        yy, xx = np.mgrid[y0:y1, x0:x1]\n"
        "        dc = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)\n"
        "        # 丸の線の被り（8 × 8 の小さな点で数える）\n"
        "        off = (np.arange(SS) + 0.5) / SS\n"
        "        cov = np.zeros(dc.shape)\n"
        "        for oy in off:\n"
        "            for ox in off:\n"
        "                d = np.hypot(xx + ox - cx, yy + oy - cy)\n"
        "                cov += (np.abs(d - ro) <= wi * 0.5)\n"
        "        cov /= float(SS * SS)\n"
        "        al = a[y0:y1, x0:x1, 3]\n"
        "        inside = (dc + 0.7072 <= rin)\n"
        "        if inside.any() and float(al[inside].max()) > 0.27:\n"
        "            raise ValueError(\"🔴 %s: 節の丸 (%.1f, %.1f) の中に、細い線の残りより濃い物が在る（α %.2f）= 消さずに止める\" % (uid, cx, cy, float(al[inside].max())))\n"
        "        edge = (cov > 0.0) & (cov < 1.0) & (dc < ro) & ~inside\n"
        "        new = al.copy()\n"
        "        new[inside] = 0.0\n"
        "        new[edge] = np.minimum(al[edge], cov[edge] + 0.03)\n"
        "        ch = (al - new) > (0.5 / 255.0)\n"
        "        n_px += int(ch.sum())\n"
        "        if ch.any():\n"
        "            a_max = max(a_max, float((al - new)[ch].max()))\n"
        "        a[y0:y1, x0:x1, 3] = new\n"
        "    NODE_STAT[uid] = (len(nodes), n_px, int(round(a_max * 255.0)))\n"
        "    return a\n"
        "\n"
        "\n"
        "def _sat(a):\n")
# 読んだ直後に消す（板の形・照り・CC の部品・ストアの写しには当てない）
s = rep(s, "        a = M.to_f(im)\n        meta = {\"id\": uid, \"kind\": \"h4\",",
        "        a = M.to_f(im)\n"
        "        b0 = uid[:-3] if uid.endswith(\"_x2\") else uid\n"
        "        do_nodes = uid.startswith(\"H4_\") and not b0.endswith((\"_mask\", \"_glint\")) and how in (\"part\", \"feed\", \"halfL\", \"halfR\", \"halfML\", \"halfMR\")\n"
        "        if do_nodes:\n"
        "            a = clean_nodes(a, M.BASE, src, kx, uid)   # 🔴 HUD4i 直し ②\n"
        "        meta = {\"id\": uid, \"kind\": \"h4\",")
s = rep(s, "            if nbp:\n                a = M.to_f(Image.open(nbp))\n            meta[\"box\"] = M._alpha_box(a)\n",
        "            if nbp:\n                a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4i 直し ②\n            meta[\"box\"] = M._alpha_box(a)\n")
s = rep(s, "                    _cut, bars = cut_bars(a)\n                    a = M.to_f(Image.open(nbp))\n",
        "                    _cut, bars = cut_bars(a)\n                    a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4i 直し ②\n")
s = rep(s, "                    a = M.to_f(Image.open(nbp))   # 🔴 HUD4d: 棒なしの版（v3 = 描き残しが無い）",
        "                    a = clean_nodes(M.to_f(Image.open(nbp)), M.BASE, nbp, kx, uid)   # 🔴 HUD4d: 棒なしの版（v3 = 描き残しが無い）/ 🔴 HUD4i 直し ②")
if "import io\n" not in s:
    s = rep(s, "import os\n\nimport numpy as np\n", "import io\nimport os\n\nimport numpy as np\n")
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
