# -*- coding: utf-8 -*-
# C-2P 段 1: kit の書き出し = 増築の行（bridge・drop・relic・ph）を配置ファイルへ / 葉の類（BR_*）の当たりと動かせる設定 / 仮の形の材と印 / 外環の壁の既定を切る
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " "))


EU = r"tools\c2n\kit\export_ue.py"
# 1) 配置ファイル: 框の行の後へ増築の行
sub(EU,
    "    io.open(path, \"w\", encoding=\"utf-8\", newline=\"\\n\").write(\"\\n\".join(L) + \"\\n\")\n    return lv\n",
    "    L += ext_layout_rows(B)      # 🔴 C-2P: 増築（可動橋・落とし口・宙に浮くレリック・仮の形）= XGearCCExt が読む行。無い設計は 0 行\n"
    "    io.open(path, \"w\", encoding=\"utf-8\", newline=\"\\n\").write(\"\\n\".join(L) + \"\\n\")\n    return lv\n")
sub(EU, "def write_layout(B, name, design_rel, path, spokes=None):\n",
    "def bridge_part(cls):\n"
    "    \"\"\"🔴 C-2P: 可動橋の類の名前の約束 BR_<名前>_<部品>（LEAF = 葉〔走れる + 当たり〕・LEAFV = 葉と回る見えだけ・BAR = 閂〔当たり〕・CHUTE = 鎖の筒〔当たり〕）→ (名前, 部品) / None\"\"\"\n"
    "    if not cls.startswith(\"BR_\") or cls.count(\"_\") < 2:\n"
    "        return None\n"
    "    nm, part = cls[3:].rsplit(\"_\", 1)\n"
    "    return (nm, part) if part in (\"LEAF\", \"LEAFV\", \"BAR\", \"CHUTE\") else None\n"
    "\n\n"
    "def _rot_about(p, pivot, axis, deg):\n"
    "    \"\"\"点 p を、pivot を通る axis（単位ベクトル）のまわりに deg°（右ねじ）回す（ロドリゲスの式・盤面の座標）\"\"\"\n"
    "    a = math.radians(deg)\n"
    "    k = np.array(axis, float) / max(1e-9, float(np.linalg.norm(axis)))\n"
    "    v = np.array(p, float) - np.array(pivot, float)\n"
    "    r = v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * float(np.dot(k, v)) * (1.0 - math.cos(a))\n"
    "    return [float(x) for x in (r + np.array(pivot, float))]\n"
    "\n\n"
    "def ext_layout_rows(B):\n"
    "    \"\"\"🔴 C-2P（docs/83）: 設計の B.bridges・B.relics・B.placeholders → 配置ファイルの行（読む者 = XGearCCExt.cpp）\"\"\"\n"
    "    br, rl, ph = getattr(B, \"bridges\", None) or [], getattr(B, \"relics\", None) or [], getattr(B, \"placeholders\", None) or []\n"
    "    if not (br or rl or ph):\n"
    "        return []\n"
    "    L = [\"\", \"# ---- 増築（C-2P・docs/83）= XGearCCExt が読む ----\",\n"
    "         \"# bridge | 名前 | 陣営 | 軸の点 x | y | z | 軸の向き x | y | 立つ角° | 倒れる秒 | 倒れた姿の先 x | y | z | 立った姿の先 x | y | z\",\n"
    "         \"#   葉の類（BR_<名前>_LEAF ほか）の頂点は倒れた姿の座標。立った姿 = 軸のまわりに 立つ角（右ねじ）。🔴 倒れる時刻は持たない（C-3）= 既定の姿は param bridge_default\",\n"
    "         \"param | bridge_default | %s\" % getattr(B, \"bridge_default\", \"up\")]\n"
    "    for b in br:\n"
    "        pv, ax = [float(v) for v in b[\"pivot\"]], [float(v) for v in b[\"axis\"]]\n"
    "        tip = b.get(\"tip\")\n"
    "        if tip is None:\n"
    "            # 葉の類の頂点のうち軸の点からいちばん遠い点（回す向きの検算に使う目印）\n"
    "            far, tip = -1.0, pv\n"
    "            for c in b.get(\"leaf\", []):\n"
    "                for p in getattr(B.M.get(c), \"P\", []) or []:\n"
    "                    d = (p[0] - pv[0]) ** 2 + (p[1] - pv[1]) ** 2 + (p[2] - pv[2]) ** 2\n"
    "                    if d > far:\n"
    "                        far, tip = d, [float(p[0]), float(p[1]), float(p[2])]\n"
    "        up = _rot_about(tip, pv, ax + [0.0] if len(ax) == 2 else ax, float(b[\"up_deg\"]))\n"
    "        L.append(\"bridge | %s | %s | %.3f | %.3f | %.3f | %.5f | %.5f | %.3f | %.1f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f\" % (\n"
    "            b[\"name\"], b.get(\"team\", \"-\"), pv[0], pv[1], pv[2], ax[0], ax[1], float(b[\"up_deg\"]), float(b.get(\"fall_sec\", 20.0)),\n"
    "            tip[0], tip[1], tip[2], up[0], up[1], up[2]))\n"
    "        for d in b.get(\"drops\", []) or []:\n"
    "            L.append(\"drop | %s | %.3f | %.3f | %.3f | %.3f | %.2f\" % (b[\"name\"], d[\"x\"], d[\"y\"], d[\"z_top\"], d[\"z_floor\"], d.get(\"size\", 5.0)))\n"
    "    if rl:\n"
    "        L.append(\"# relic | 名前 | x | y | z（中心）| 高さ m = 宙に浮くレリック（RELIC_01 の形だけ・当たり無し）\")\n"
    "    for r in rl:\n"
    "        L.append(\"relic | %s | %.3f | %.3f | %.3f | %.2f\" % (r[\"name\"], r[\"x\"], r[\"y\"], r[\"z\"], r.get(\"h\", 6.0)))\n"
    "    if ph:\n"
    "        L.append(\"# ph | 鍵（類か名前）| 何 | 発注の番号（docs/81 §2-E）| x | y | z = 仮の形（確認部屋の札・xgear.CCPlaceholder）\")\n"
    "    for h in ph:\n"
    "        at = h.get(\"at\") or [0.0, 0.0, 0.0]\n"
    "        L.append(\"ph | %s | %s | %s | %.2f | %.2f | %.2f\" % (h.get(\"cls\") or h.get(\"name\") or \"?\", str(h.get(\"what\", \"?\")).replace(\"|\", \"/\"),\n"
    "                                                    str(h.get(\"order\", \"-\")).replace(\"|\", \"/\"), at[0], at[1], at[2]))\n"
    "    return L\n"
    "\n\n"
    "def write_layout(B, name, design_rel, path, spokes=None):\n")
# 2) 類の表: 葉の類の当たり・走れる・動かせる / 仮の形の印
sub(EU,
    "        collide = (c in walk_cls or c in WALK_EXTRA) and not src\n",
    "        collide = (c in walk_cls or c in WALK_EXTRA) and not src\n"
    "        bp_ = bridge_part(c)                                       # 🔴 C-2P: 可動橋の類（走れる面の格子には入れない 2 層目）\n"
    "        if bp_:\n"
    "            collide = bp_[1] in (\"LEAF\", \"BAR\", \"CHUTE\")\n")
sub(EU,
    "                      \"file\": os.path.basename(g[\"path\"]), \"uvs\": int(g.get(\"uvs\") or 0)}\n",
    "                      \"file\": os.path.basename(g[\"path\"]), \"uvs\": int(g.get(\"uvs\") or 0)}\n"
    "        if bp_:\n"
    "            # 葉 = 走れる（床の読み = XG_DECK）+ 当たり・動かせる / 閂・鎖の筒 = 当たり / 葉と回る見え = 動かせる\n"
    "            classes[c].update({\"walk\": bp_[1] == \"LEAF\", \"bridge\": bp_[0], \"bridge_part\": bp_[1], \"movable\": bp_[1] in (\"LEAF\", \"LEAFV\"),\n"
    "                               \"nanite\": False})\n"
    "        if c in ph_cls:\n"
    "            classes[c][\"placeholder\"] = True       # 🔴 C-2P: 仮の形 = 18 が縞の材とタグ CCK_PH を付ける\n")
sub(EU,
    "    walk_cls = sorted({d[\"mat\"] for d in B.decks if d[\"walk\"]})\n    mats = (B.look or {}).get(\"mats\", {})\n",
    "    walk_cls = sorted({d[\"mat\"] for d in B.decks if d[\"walk\"]})\n    mats = (B.look or {}).get(\"mats\", {})\n"
    "    ph_cls = {h[\"cls\"] for h in (getattr(B, \"placeholders\", None) or []) if h.get(\"cls\")}\n")
sub(EU,
    "          # 🔴 L-B 段 1: 結晶 v2（類・面の表・根の灯の候補・検査の行）\n          \"crystal2\": crys2}\n",
    "          # 🔴 L-B 段 1: 結晶 v2（類・面の表・根の灯の候補・検査の行）\n          \"crystal2\": crys2,\n"
    "          # 🔴 C-2P: 増築（可動橋・レリック・仮の形）= 記録（C++ は配置ファイルの行を読む）\n"
    "          \"ext\": {\"bridges\": getattr(B, \"bridges\", None) or [], \"relics\": getattr(B, \"relics\", None) or [],\n"
    "                  \"placeholders\": getattr(B, \"placeholders\", None) or []}}\n")

# 3) 18: 動かせる類・仮の形の材とタグ
B18 = r"tools\ue\18_build_cc_kit.py"
sub(B18, "        elif cls == \"WATER\":\n            mat = make_fall_mat(f\"M_CCK_{name}_{cls}\")",
    "        elif c.get(\"placeholder\"):\n"
    "            mat = make_placeholder_mat(f\"M_CCK_{name}_{cls}\", c)      # 🔴 C-2P: 仮の形 = 斜めの縞（「仮」と分かる印）\n"
    "            rep[\"placeholder_mats\"] = rep.get(\"placeholder_mats\", 0) + 1\n"
    "        elif cls == \"WATER\":\n            mat = make_fall_mat(f\"M_CCK_{name}_{cls}\")")
sub(B18, "        smc.set_static_mesh(m)\n        smc.set_mobility(unreal.ComponentMobility.STATIC)\n        smc.set_material(0, mat)\n        try_props(smc, [(\"cast_shadow\", bool(c[\"shadow\"])),\n",
    "        smc.set_static_mesh(m)\n"
    "        smc.set_mobility(unreal.ComponentMobility.MOVABLE if c.get(\"movable\") else unreal.ComponentMobility.STATIC)      # 🔴 C-2P: 可動橋の葉 = 動かせる\n"
    "        smc.set_material(0, mat)\n        try_props(smc, [(\"cast_shadow\", bool(c[\"shadow\"])),\n")
sub(B18, "        if c[\"walk\"]:\n            tags.append(unreal.Name(\"XG_DECK\"))\n",
    "        if c.get(\"placeholder\"):\n            tags.append(unreal.Name(\"CCK_PH\"))                      # 🔴 C-2P: 仮の形（xgear.CCKitMark PH で名指しできる）\n"
    "        if c[\"walk\"]:\n            tags.append(unreal.Name(\"XG_DECK\"))\n")
sub(B18, "def make_mat(name, c, mpc, line=False):\n",
    "def make_placeholder_mat(name, c):\n"
    "    \"\"\"🔴 C-2P（Ric 2026-11-15）: 仮の形の材 = 材の表の色 + 斜めの縞（世界の座標・周期 2.4m・暗い帯 = 色 × 0.45）=「仮」と分かる印。発光なし\"\"\"\n"
    "    m, path = _new_mat(name)\n"
    "    base = list(c.get(\"base\") or [0.5, 0.48, 0.55])\n"
    "    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)\n"
    "    d = _op(m, unreal.MaterialExpressionDotProduct, wp, _k3(m, [1.0 / 240.0, 1.0 / 240.0, 1.0 / 240.0], -1400, 160), -1200, 60)\n"
    "    fr = _un(m, unreal.MaterialExpressionFrac, d, -1050, 60)\n"
    "    st = _un(m, unreal.MaterialExpressionSaturate,\n"
    "             _mul(m, _op(m, unreal.MaterialExpressionSubtract, fr, _k1(m, 0.5, -1050, 160), -900, 80), _k1(m, 40.0, -900, 180), -760, 100), -620, 100)\n"
    "    col = _lerp(m, _k3(m, base, -620, -120), _k3(m, [base[0] * 0.45, base[1] * 0.45, base[2] * 0.45], -620, -40), st, -460, -60)\n"
    "    _out(col, unreal.MaterialProperty.MP_BASE_COLOR)\n"
    "    _out(_k1(m, 0.85, -400, 0), unreal.MaterialProperty.MP_ROUGHNESS)\n"
    "    _out(_k1(m, 0.0, -400, 80), unreal.MaterialProperty.MP_METALLIC)\n"
    "    _out(_k1(m, KIT_SPECULAR, -400, 160), unreal.MaterialProperty.MP_SPECULAR)\n"
    "    mel.recompile_material(m)\n"
    "    eal.save_asset(path)\n"
    "    return m\n"
    "\n\n"
    "def make_mat(name, c, mpc, line=False):\n")

# 4) 外環の壁の既定を切る（Ric 2026-11-15・docs/78 §5c.4）
CS = r"tools\c2n\kit\cc_slots.py"
sub(CS, "    \"fence_outer\": (512, \"WALL\", True),           # 外環の柵の見え = 壁（箱と同じ足跡・床 +1.2m）= 既定（C-2N-G）\n",
    "    # 🔴 C-2P（Ric 2026-11-15・docs/78 §5c.4）: 外環の壁はすべて撤去 = 既定 OFF。縁は「壁は無いが落ちない」= 背の高い見えない箱（床 −2〜+2.5m・射線とカメラは通す = ビット 512 が切のときの当たり）。\n"
    "    #    「見えない当たりを作らない」（docs/78 §5b）の例外は外環の縁の落下止めだけ。戻す = xgear.CCKitAsset に 512 + 32768 を足す（前後の計測用）\n"
    "    \"fence_outer\": (512, \"WALL\", False),          # 外環の柵の見え = 壁（箱と同じ足跡・床 +1.2m）= C-2N-G の既定 → C-2P で既定 OFF\n")
sub(CS, "    \"s2_waist\": (32768, \"WALL\", True),            # 腰壁 172 区画（CC_WAISTWALL_01 / 短い区画 02）\n",
    "    \"s2_waist\": (32768, \"WALL\", False),           # 腰壁 172 区画（CC_WAISTWALL_01 + PARAPET_01・短い区画 02）= 🔴 C-2P で既定 OFF（外環の壁の撤去）\n")
S2 = r"tools\c2n\kit\cc_stage2.py"
sub(S2, "    \"s2_waist\": (32768, \"WALL\", True, LB_TOUCH),\n", "    \"s2_waist\": (32768, \"WALL\", False, LB_TOUCH),      # 🔴 C-2P: 外環の壁の撤去 = 既定 OFF（置いてはある = 前後の計測用）\n")
