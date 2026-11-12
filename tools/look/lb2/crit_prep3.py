# -*- coding: utf-8 -*-
"""批評の資料（2 回目以降）: 組 = (枚の dir, 状態) を名前で渡す。使い方: py -3 crit_prep3.py <出力> <種> <名前=dir:状態>... -- <批評役=先,後>...
   例: py -3 crit_prep3.py crit2 7 P=k1:A N=k2:A -- C1=P,N C2=N,P"""
import glob, io, json, os, random, shutil, sys
from PIL import Image
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\lb0")
import crit_prep as CP0
S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, sys.argv[1])
rng = random.Random(int(sys.argv[2]))
rest = sys.argv[3:]
sep = rest.index("--")
kinds = {a.split("=")[0]: tuple(a.split("=")[1].split(":")) for a in rest[:sep]}
assign = {a.split("=")[0]: tuple(a.split("=")[1].split(",")) for a in rest[sep + 1:]}
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
io.open(os.path.join(OUT, "criteria.md"), "w", encoding="utf-8").write(CP0.CRITERIA)
Image.open(CP0.REF).convert("RGB").save(os.path.join(OUT, "reference_level.png"))
amap = {}
for cid, pair in assign.items():
    dirs = []
    for k in pair:
        tag = "%04x" % rng.randrange(0x1000, 0xFFFF)
        d = os.path.join(OUT, "set_" + tag)
        os.makedirs(d)
        sd, st = kinds[k]
        for i, (nm, _cap) in enumerate(CP0.FRAMES):
            src = [q for q in glob.glob(os.path.join(S, sd, "frame_*_%s_%s.png" % (nm, st))) if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (nm, st)]
            if len(src) != 1:
                raise SystemExit("枚が無い / 重複: %s %s %s" % (sd, nm, st))
            Image.open(src[0]).convert("RGB").save(os.path.join(d, "%02d_%s.jpg" % (i + 1, nm)), quality=93)
        dirs.append((tag, d, k))
    caps = "\n".join("  - %02d_%s = %s" % (i + 1, nm, cap) for i, (nm, cap) in enumerate(CP0.FRAMES))
    out = os.path.join(OUT, "result_%s.json" % cid)
    txt = CP0.BRIEF.format(crit=os.path.join(OUT, "criteria.md"), ref=os.path.join(OUT, "reference_level.png"), a=dirs[0][0], b=dirs[1][0], n=len(CP0.FRAMES),
                           da=dirs[0][1], db=dirs[1][1], caps=caps, out=out, cid=cid)
    txt = txt.replace("同じ JSON を最後の返答にも貼る。", "最後の返答は「done」の 1 語だけにする（JSON を返答に貼らない）。")
    io.open(os.path.join(OUT, "brief_%s.txt" % cid), "w", encoding="utf-8").write(txt)
    amap[cid] = {"first": {"tag": dirs[0][0], "kind": dirs[0][2]}, "second": {"tag": dirs[1][0], "kind": dirs[1][2]}, "out": out}
json.dump(amap, io.open(os.path.join(S, sys.argv[1] + "_assign.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", {c: (a["first"]["kind"], a["second"]["kind"]) for c, a in amap.items()})
