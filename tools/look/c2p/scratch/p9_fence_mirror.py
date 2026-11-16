# -*- coding: utf-8 -*-
# C-2P 段 1: 落下止めの箱（柵）の鏡映 = 盤面の陣営の鏡映の軸で写す。
#   前 = cc_layout.walls_from_grid が必ず「西半分を東へ写す」（盤面 A の陣営の鏡映 = x）。盤面 B は x にも y にも対称だったので気づかなかった。
#   増築（MW = 中州 西・橋 東）で x の対称が無くなり、東の積み替えの台の縁に箱が無く・外環の内縁の箱が台の入口を塞ぎ・東の空洞に中州の箱の写しが出た（試しの書き出しで見つけた）。
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " "))


CL = r"tools\cc_layout.py"
sub(CL, "def walls_from_grid(G, thick, height):\n", "def walls_from_grid(G, thick, height, mirror=\"x\"):\n")
sub(CL,
    "    west = [w for w in walls if w[\"cx\"] < -0.5]\n",
    "    # 🔴 C-2P: 写す軸 = 盤面の陣営の鏡映の軸（mirror）。\"x\" = 西 → 東（盤面 A・前の作り）/ \"y\" = 南 → 北（盤面 B = 陣営の鏡映が y・増築で x の対称は無い）/ None = 写さない\n"
    "    if mirror == \"y\":\n"
    "        south = [w for w in walls if w[\"cy\"] < -0.5]\n"
    "        mid_y = [w for w in walls if abs(w[\"cy\"]) <= 0.5]\n"
    "        north_n = sum(1 for w in walls if w[\"cy\"] > 0.5)\n"
    "        if len(south) != north_n:\n"
    "            print(\"  ⚠ 直線化した壁の数が南 %d / 北 %d で違う（直線化の始点の差）→ 南を写して北を置き直す\" % (len(south), north_n))\n"
    "        out = list(mid_y)\n"
    "        for w in south:\n"
    "            out.append(w)\n"
    "            m = dict(w)\n"
    "            m[\"cy\"] = -w[\"cy\"]\n"
    "            m[\"yaw\"] = round(-w[\"yaw\"], 3)\n"
    "            out.append(m)\n"
    "        return out, n_loop\n"
    "    if mirror is None:\n"
    "        return walls, n_loop\n"
    "    west = [w for w in walls if w[\"cx\"] < -0.5]\n")
EU = r"tools\c2n\kit\export_ue.py"
sub(EU, "    walls, n_loop = CL.walls_from_grid(G, FENCE_THICK, 2.0)\n",
    "    # 🔴 C-2P: 箱の鏡映の軸 = 盤面の陣営の鏡映（盤面 B = y）。前は必ず x（西 → 東）= 増築で東西が違う盤面では東の箱が西の写しになっていた\n"
    "    walls, n_loop = CL.walls_from_grid(G, FENCE_THICK, 2.0, mirror=(\"y\" if getattr(B, \"team_mirror\", \"x\") == \"y\" else \"x\"))\n")
# 高さ = 走れる側の床。写した箱は向きの左右が入れ替わる = 両側を見て、走れる面のある側の床を読む
sub(EU, "            for d in (w[\"thick\"] / 2 + 0.4, w[\"thick\"] / 2 + 1.2):\n",
    "            for d in (w[\"thick\"] / 2 + 0.4, w[\"thick\"] / 2 + 1.2, -(w[\"thick\"] / 2 + 0.4), -(w[\"thick\"] / 2 + 1.2)):      # 🔴 C-2P: 写した箱は左右が逆 = 両側を見る\n")
