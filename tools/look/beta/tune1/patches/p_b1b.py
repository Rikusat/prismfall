# -*- coding: utf-8 -*-
# ビルド 1 の直し: 足した台本 28・29 を別の関数 TickTestTune へ（TickTest が大きくなり、最適化が前からある行を C4702 にした）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"
p = R + "XGearCCRules.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.index("	if ((GXGearCCRuleTest == 28 || GXGearCCRuleTest == 29) && InPlay())\n")
b = s.index("	if (GXGearCCRuleTest == 8 && InPlay())\n")
blk = s[a:b]
s = s[:a] + "	if (TickTestTune()) { return; }   // 🔴 docs/78 §5z-16: 段 1 の台本（28〜）は別の関数（この関数を大きくしない）\n" + s[b:]
body = blk.replace("			return;\n		}\n		const float T = GS->Elapsed();", "			return true;\n		}\n		const float T = GS->Elapsed();")
assert body.count("			return;\n		}\n		// ---- 台本 28 ----") == 1
body = body.replace("			return;\n		}\n		// ---- 台本 28 ----", "			return true;\n		}\n		// ---- 台本 28 ----")
assert body.endswith("		return;\n	}\n")
body = body[:-len("		return;\n	}\n")] + "		return true;\n	}\n"
assert "return;" not in body, body.count("return;")
fn = "// 🔴 docs/78 §5z-16（段 1）: 機体とスキルの調整の台本。真 = この回りは台本が持った\nbool UXGearCCRules::TickTestTune()\n{\n" + body + "	return false;\n}\n\n"
k = s.index("void UXGearCCRules::TickTest()\n")
s = s[:k] + fn + s[k:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
h = R + "XGearCCRules.h"
t = io.open(h, encoding="utf-8", newline="").read()
x = "	int32 RuleTestMode() const;"
assert t.count(x) == 1
t = t.replace(x, x + "\n	bool TickTestTune();         // 🔴 docs/78 §5z-16: 段 1 の台本（28〜）")
io.open(h, "w", encoding="utf-8", newline="").write(t)
print("ok")
