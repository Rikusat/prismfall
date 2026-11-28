# -*- coding: utf-8 -*-
import glob
import re

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"
files = sorted(glob.glob(ROOT + r"\XGearCCSound*.cpp")) + [ROOT + r"\XGearCCHUD.cpp", ROOT + r"\XGearCCSkyFlow.cpp"]
pat = re.compile(r'static\s+(int32|float|bool)\s+(G\w+)\s*=\s*([^;]+);\s*static\s+FAutoConsoleVariableRef\s+\w+\(TEXT\("([^"]+)"\),\s*(G\w+),\s*TEXT\("(.*?)"\)', re.S)
seen = set()
for f in files:
    s = open(f, encoding="utf-8-sig").read()
    for m in pat.finditer(s):
        typ, var, val, name, var2, desc = m.groups()
        if name in seen:
            continue
        seen.add(name)
        if "CCSfx" in name or "CCSound" in name or "CCSky" in name:
            print("%s | %s | %s | %s" % (name, val.strip(), f.split("\\")[-1], re.sub(r"\s+", " ", desc)[:170]))
