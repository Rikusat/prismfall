# -*- coding: utf-8 -*-
# C-2P 段 1: 書き出しの「ジオメトリ表示」（類ごとの単色）で、増築の類を今ある部品の色へ寄せる
#   類の色 = 32 区画の色相 × 明るさ 2 段 = 並びに足せるのは 31 類まで（32 番目は「並びに無い類」と同じ色になる）→ 新しい類は意味の近い今の類の色で描く:
#   可動橋（BR_*）→ BRIDGE / 仮の形（PH_*）→ PIER / 縁石（KERB）→ TRIM / 中州の状態の印（ISL_*_MARK・ISL_*_ZONE）→ MARK・ZONE
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


sub("XGearCCGameMode.cpp",
    "\t\t\tfor (int32 i = 0; i < UE_ARRAY_COUNT(GeomCls); ++i) { if (GCls == GeomCls[i]) { Gi = i + 1; break; } }\n",
    "\t\t\t// 🔴 C-2P: 増築の類 = 意味の近い今の類の色で描く（色は 31 類ぶんしか無い = 並びに足すと「並びに無い類」と同じ色になる）\n"
    "\t\t\tFString GUse = GCls;\n"
    "\t\t\tif (GCls.StartsWith(TEXT(\"BR_\"))) { GUse = TEXT(\"BRIDGE\"); }\n"
    "\t\t\telse if (GCls.StartsWith(TEXT(\"PH_\"))) { GUse = TEXT(\"PIER\"); }\n"
    "\t\t\telse if (GCls == TEXT(\"KERB\")) { GUse = TEXT(\"TRIM\"); }\n"
    "\t\t\telse if (GCls.StartsWith(TEXT(\"ISL_\")) && GCls.EndsWith(TEXT(\"_MARK\"))) { GUse = TEXT(\"MARK\"); }\n"
    "\t\t\telse if (GCls.StartsWith(TEXT(\"ISL_\")) && GCls.EndsWith(TEXT(\"_ZONE\"))) { GUse = TEXT(\"ZONE\"); }\n"
    "\t\t\tfor (int32 i = 0; i < UE_ARRAY_COUNT(GeomCls); ++i) { if (GUse == GeomCls[i]) { Gi = i + 1; break; } }\n")
sub("XGearCCGameMode.cpp",
    "\t\t\t\tTObjectPtr<UMaterialInstanceDynamic>& MID = GeomMIDs.FindOrAdd(GCls);\n",
    "\t\t\t\tTObjectPtr<UMaterialInstanceDynamic>& MID = GeomMIDs.FindOrAdd(GUse);\n")
print("all ok")
