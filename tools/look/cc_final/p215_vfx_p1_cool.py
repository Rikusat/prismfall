# -*- coding: utf-8 -*-
"""p215 - fix for p214: Niagara mesh particles read custom primitive data as 0 (not the parameter default),
   so every Niagara shard rendered cold (dark). Invert the meaning: slot 0 = Cool (0 = hot = the value particles get; wreck chunks write 0 -> 1).
   py -3 -X utf8 tools/look/cc_final/p215_vfx_p1_cool.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (
    ('VER = "v19"', 'VER = "v20"'),
    ('    " float h = saturate(Heat); return lerp(deep * 0.55, col, h * h);")', '    " float h = 1.0 - saturate(Cool); return lerp(deep * 0.55, col, h * h);")'),
    ('    heat.set_editor_property("parameter_name", "Heat")\n    heat.set_editor_property("default_value", 1.0)\n', '    heat.set_editor_property("parameter_name", "Cool")\n    heat.set_editor_property("default_value", 0.0)\n'),
    ('["N", "Team", "Heat"]', '["N", "Team", "Cool"]'),
    ('    link(heat, "", cu, "Heat", name)\n', '    link(heat, "", cu, "Cool", name)\n'),
    ('# 残骸の部品が 0 番へ書く（XGearCCCombatView::TickWreck）。粒は書かない = 既定 1', '# 残骸の部品が 0 番へ書く（XGearCCCombatView::TickWreck・0 = 熱い → 1 = 冷めた）。粒は書かない = 0 に読める（p214 = 熱 1 を既定にしたら、粒が全部冷めた色に写った）'),
):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCCombatView.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (
    ("\t\tC->SetCustomPrimitiveDataFloat(0, FMath::Clamp(1.f - (K.T - 0.35f) / 1.5f, 0.f, 1.f));   // p214: 熱 = 0.35 秒から 1.5 秒で冷める（材 ShardMesh の Heat）\n",
     "\t\tC->SetCustomPrimitiveDataFloat(0, FMath::Clamp((K.T - 0.35f) / 1.5f, 0.f, 0.85f));   // p214・p215: 冷め = 0.35 秒から冷め始める（材 ShardMesh の Cool・0 = 熱い）\n"),
    ("\t\t\tC->SetCustomPrimitiveDataFloat(0, 1.f);\n", "\t\t\tC->SetCustomPrimitiveDataFloat(0, 0.f);\n"),
):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
