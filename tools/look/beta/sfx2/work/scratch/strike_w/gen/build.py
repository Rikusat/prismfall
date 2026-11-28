# -*- coding: utf-8 -*-
# 断片を書く: py -3 -X utf8 build.py  →  data/audio/specs2_parts/strike.json
import importlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ORDER = ["rush", "armor_break", "wall_push", "crystal_grow", "canopy", "jam_pulse", "decoy_out", "impact", "anchor_field", "ray_land"]
out = []
try:
    import picks
    PK = picks.PICKS
except ImportError:
    PK = {}
for n in ORDER:
    if os.path.isfile(os.path.join(HERE, "s_%s.py" % n)):
        s = importlib.import_module("s_" + n).SOUND
        if n in PK:
            s["pick"], s["pick_why"], s["open"] = PK[n]
        out.append(s)
dst = os.path.join(os.getcwd(), "data", "audio", "specs2_parts", "strike.json")
doc = "音の第 2 段・群 strike（打つ・押す・生える技 7 + 打つ奥の手 3）= 設計の断片。候補 A・B・C と pick。出来事と時刻（len_ms・pre_ms・溜め）は第 1 段の行のまま。報告 = tools/look/beta/sfx2/parts/strike.md"
json.dump({"doc": doc, "sounds": out}, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", dst, len(out))
