# -*- coding: utf-8 -*-
"""HUD4b 段 H0（Ric 2026-12-15・docs/94 §2.20）: 地図の材と絵の置き場。
  ① 整える台本: assets/ui/core_conquest/hud4_map_cc/gen/XGEAR_HUD4_<名>.png → T_CC_H4MP_<名>（そのまま）= 地図の絵（scripts/h4_map_assets.py）
  ② UI の材 M_CC_UI_MapRot（tools/ue/25_import_cc_ui_parts.py）= 地図の絵を「回す・寄せる・丸く切る」:
     板の UV（0〜1）→ 自機の所（板の真ん中から Off だけ下）を中心に Ang だけ回し Zoom 倍 → 絵の UV（Ctr = 自機の絵の UV）。丸 = 半径 Rad（板の UV）の外は透明（縁を 1 画素なめらかに）。
     色 = 絵 × Col（白い線の絵に色と不透明度）"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8").read()
a = "(\"hud4_motion_cc\", \"H4MO_\", (\"gen\",))):"
assert s.count(a) == 1
s = s.replace(a, "(\"hud4_motion_cc\", \"H4MO_\", (\"gen\",)), (\"hud4_map_cc\", \"H4MP_\", (\"gen\",))):")
io.open(P, "w", encoding="utf-8", newline="").write(s)

Q = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/25_import_cc_ui_parts.py"
t = io.open(Q, encoding="utf-8").read()
b = "SKILL_HLSL = \"\"\"\n"
assert t.count(b) == 1
t = t.replace(b, "# 🔴 HUD4b 段 H（Ric 2026-12-15・docs/94 §2.20）: 地図 = 回す・寄せる・丸く切る（板の UV → 自機を中心に回して寄せた絵の UV）\n"
                 "MAPROT_HLSL = \"\"\"\n"
                 "float2 d = UV - float2(0.5, 0.5);\n"
                 "float r = length(d);\n"
                 "float m = saturate((Rad - r) / max(fwidth(r), 1e-5) + 0.5);\n"
                 "float2 p = UV - float2(0.5, 0.5 + Off);\n"
                 "float c = cos(Ang), s = sin(Ang);\n"
                 "float2 q = float2(c * p.x - s * p.y, s * p.x + c * p.y) * Zoom + Ctr.xy;\n"
                 "float inq = step(0.0, q.x) * step(q.x, 1.0) * step(0.0, q.y) * step(q.y, 1.0);\n"
                 "float4 t = Texture2DSampleLevel(Tex, TexSampler, q, 0.0);\n"
                 "return float4(t.rgb * Col.rgb, t.a * Col.a * m * inq);\n"
                 "\"\"\"\n\n" + b)
c = "        ring = [p for p in man[\"parts\"] if p[\"id\"] == \"H4S_store_hold_ring_fill\"]\n"
assert t.count(c) == 1
t = t.replace(c, "        mp = [p for p in man[\"parts\"] if p[\"id\"] == \"H4MP_map_halo_b\"]\n"
                 "        if mp:\n"
                 "            make_material(\"M_CC_UI_MapRot\", MAPROT_HLSL, [(\"Rad\", 0.5), (\"Off\", 0.15), (\"Ang\", 0.0), (\"Zoom\", 0.5)], [(\"Col\", (1.0, 1.0, 1.0, 1.0)), (\"Ctr\", (0.5, 0.5, 0.0, 0.0))],\n"
                 "                          [(\"Tex\", f\"{DST}/T_CC_H4MP_map_halo_b\")], \"maprot-v1\")\n"
                 "        else:\n"
                 "            unreal.log_warning(\"[CC-UI] 地図の絵（H4MP_map_halo_b）が無い = M_CC_UI_MapRot は作らない\")\n" + c)
io.open(Q, "w", encoding="utf-8", newline="").write(t)
print("OK h0 material")
