# -*- coding: utf-8 -*-
"""L-B 段 1・2 の批評の資料（段 0 と同じ基準・同じ框・同じ作法 = tools/look/lb0/crit_prep.py の CRITERIA / BRIEF / FRAMES をそのまま使う）。
   組: Z = L-B の前（xgear.LB 0）/ S1 = 段 1 だけ（xgear.LB 127）/ S2 = 段 1 + 2（既定）。批評役 4 体（記憶なし・順を逆に）: C1 = (Z, S2)・C2 = (S2, Z)・C3 = (S1, S2)・C4 = (S2, S1)
   使い方: py -3 crit_prep2.py <枚の dir> <出力の dir の名前> [種]"""
import glob, io, json, os, random, shutil, sys
from PIL import Image
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\lb0")
import crit_prep as CP0
S = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(S, sys.argv[1])
OUT = os.path.join(S, sys.argv[2])
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 20261112
rng = random.Random(seed)
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
io.open(os.path.join(OUT, "criteria.md"), "w", encoding="utf-8").write(CP0.CRITERIA)
Image.open(CP0.REF).convert("RGB").save(os.path.join(OUT, "reference_level.png"))
tags = ["%04x" % rng.randrange(0x1000, 0xFFFF) for _ in range(8)]
kinds = {"S2": "A", "S1": "B1", "Z": "B2"}
assign = {"C1": ("Z", "S2"), "C2": ("S2", "Z"), "C3": ("S1", "S2"), "C4": ("S2", "S1")}
amap, ti = {}, 0
for cid, pair in assign.items():
    dirs = []
    for k in pair:
        tag = tags[ti]; ti += 1
        d = os.path.join(OUT, "set_" + tag)
        os.makedirs(d)
        for i, (nm, _cap) in enumerate(CP0.FRAMES):
            src = [q for q in glob.glob(os.path.join(SRC, "frame_*_%s_%s.png" % (nm, kinds[k]))) if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (nm, kinds[k])]
            if len(src) != 1:
                raise SystemExit("枚が無い / 重複: %s %s" % (nm, kinds[k]))
            Image.open(src[0]).convert("RGB").save(os.path.join(d, "%02d_%s.jpg" % (i + 1, nm)), quality=93)
        dirs.append((tag, d, k))
    caps = "\n".join("  - %02d_%s = %s" % (i + 1, nm, cap) for i, (nm, cap) in enumerate(CP0.FRAMES))
    out = os.path.join(OUT, "result_%s.json" % cid)
    io.open(os.path.join(OUT, "brief_%s.txt" % cid), "w", encoding="utf-8").write(CP0.BRIEF.format(
        crit=os.path.join(OUT, "criteria.md"), ref=os.path.join(OUT, "reference_level.png"), a=dirs[0][0], b=dirs[1][0], n=len(CP0.FRAMES),
        da=dirs[0][1], db=dirs[1][1], caps=caps, out=out, cid=cid))
    amap[cid] = {"first": {"tag": dirs[0][0], "kind": dirs[0][2]}, "second": {"tag": dirs[1][0], "kind": dirs[1][2]}, "out": out}
json.dump(amap, io.open(os.path.join(S, sys.argv[2] + "_assign.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", OUT, {c: (a["first"]["kind"], a["second"]["kind"]) for c, a in amap.items()})
