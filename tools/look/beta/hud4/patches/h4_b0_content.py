# -*- coding: utf-8 -*-
"""HUD4 段 B の差し込み 0（取り込みの側）:
   1. 整える道具: ストアの説明の欄の枠（store_v1 の frame/ = 線・板の形・照り）を HUD4 の部品の番号へ（H4_store_info_panel = すりガラスの部品・H4Part で描く）。
      H4S_ の写し（asis）は消さない（前の回の生成物を台本で消さない = Ric 2026-12-08）
   2. 取り込みの台本: 輪を 12 時から時計回りに満たす材 M_CC_UI_Radial（store_v1 の README「fill を材で 12 時から時計回りに 0.8 秒で満たす」・段 C の復帰の輪にも使う）"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def patch(path, pairs):
    s = io.open(R + path, encoding="utf-8", newline="").read()
    for a, b in pairs:
        assert s.count(a) == 1, (path, a[:80], s.count(a))
        s = s.replace(a, b)
    io.open(R + path, "w", encoding="utf-8", newline="").write(s)
    print("written", path)


patch("tools/ui/xgear_ui_prep_h4.py", [
    ("    for grp, pre, subs in ((\"hud4_store\", \"H4S_\", (\"text\", \"frame\", \"shell\")),",
     "    dsf = os.path.join(base, \"hud4_store\", \"frame\")\n"
     "    if os.path.isdir(dsf):\n"
     "        # 🔴 段 B: 説明の欄の枠 = すりガラスの部品（線・板の形・照り）= HUD4 の番号へ（H4Part で描く・2 倍の絵）。H4S_ の写し（asis）は残す\n"
     "        for suf, fn in ((\"\", \"XGEAR_HUD4_store_info_panel.png\"), (\"_mask\", \"XGEAR_HUD4_store_info_panel_mask.png\"), (\"_glint\", \"XGEAR_HUD4_store_info_panel_glint.png\")):\n"
     "            want.append((\"H4_store_info_panel\" + suf, os.path.join(dsf, fn), \"part\"))\n"
     "    for grp, pre, subs in ((\"hud4_store\", \"H4S_\", (\"text\", \"frame\", \"shell\")),"),
])

patch("tools/ue/25_import_cc_ui_parts.py", [
    ('SCRIPT_VER = "v4"', 'SCRIPT_VER = "v5"'),
    ("SKILL_HLSL = \"\"\"\n",
     "# 🔴 HUD4 段 B（store_v1 の README）: 輪の満ち = 絵（白い輪）を 12 時から時計回りに Frac まで（継ぎ目は周の 0.4 % でぼかす）・色 Col（線形）\n"
     "RADIAL_HLSL = \"\"\"\n"
     "float4 t = Texture2DSample(Tex, TexSampler, UV);\n"
     "float2 d = UV - 0.5;\n"
     "float f = frac(atan2(d.x, -d.y) * 0.15915494 + 1.0);\n"
     "float m = (Frac >= 0.9995) ? 1.0 : saturate((Frac - f) * 250.0 + 0.5) * step(0.0005, Frac);\n"
     "return float4(t.rgb * Col.rgb, t.a * Col.a * m);\n"
     "\"\"\"\n\n"
     "SKILL_HLSL = \"\"\"\n"),
    ("        unreal.log_warning(f\"[CC-UI] HUD4 のすりガラスの材 2 つ（板の形 {len(h4)} 枚）\")\n",
     "        unreal.log_warning(f\"[CC-UI] HUD4 のすりガラスの材 2 つ（板の形 {len(h4)} 枚）\")\n"
     "        ring = [p for p in man[\"parts\"] if p[\"id\"] == \"H4S_store_hold_ring_fill\"]\n"
     "        if ring:\n"
     "            make_material(\"M_CC_UI_Radial\", RADIAL_HLSL, [(\"Frac\", 0.6)], [(\"Col\", (1.0, 1.0, 1.0, 1.0))], [(\"Tex\", f\"{DST}/T_CC_H4S_store_hold_ring_fill\")], \"radial-v1\")\n"
     "        else:\n"
     "            unreal.log_warning(\"[CC-UI] 長押しの輪の絵（H4S_store_hold_ring_fill）が無い = M_CC_UI_Radial は作らない\")\n"),
])
print("OK b0 content")
