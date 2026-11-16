# -*- coding: utf-8 -*-
"""C-4H: measure the 5 new raws (read only) + references, with the intake's own measure()."""
import io, json, os, sys
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_intake as KI

NEW = [("far", "CC_MESA_02.glb"), ("halo", "CC_CAUSEWAY_PIER_M01.glb"), ("halo", "CC_CAUSEWAY_PIER_M02.glb"),
       ("halo", "CC_CAUSEWAY_PIER_N01.glb"), ("halo", "CC_CAUSEWAY_PIER_N02.glb")]
REF = [("far", "CC_MESA_01.glb"), ("far", "CC_MESA_03.glb"), ("far", "CC_MESA_04.glb"),
       ("halo", "CC_AQUEDUCT_PIER_02.glb"), ("halo", "CC_AQUEDUCT_PIER_03.glb")]
out = {}
for g, f in NEW + REF:
    p = os.path.join(KI.RAW_ROOT, g, f)
    m = KI.measure(p, g)
    key = os.path.splitext(f)[0].upper()
    out[key] = m
    e = m["ext"]
    lng, sht = max(e[0], e[2]), min(e[0], e[2])
    print("%s | %.1fMB tris %d verts %d mesh %d mat %d img %d (%s) skin %d anim %d" % (key, m["size"] / 1e6, m["tris"], m["verts"], m["meshes"], len(m["mats"]), len(m["imgs"]),
          "/".join("%s:%d" % ((i["mime"] or "?").split("/")[-1], i["bytes"] or 0) for i in m["imgs"]), m["skins"], m["anims"]))
    print("   ext X %.4f Y(up) %.4f Z %.4f | long %s | long/H %.3f short/H %.3f long/short %.3f | mean width/H %.3f" % (e[0], e[1], e[2], m["long_ax"], lng / e[1], sht / e[1], lng / sht, 0.5 * (lng + sht) / e[1]))
    o = m["origin"]
    print("   origin from bottom-centre X %+.4f Y %+.4f Z %+.4f | bottom2%% pts %d X %.3f Z %.3f (%.0f%% x %.0f%% of footprint) tilt %s | axis %+.1f elong %.2f" % (
        o["dx"], o["dy"], o["dz"], m["bottom_n"], m["bottom_x"], m["bottom_z"], 100 * m["bottom_x"] / e[0], 100 * m["bottom_z"] / e[2],
        ("%.1f" % m["bottom_tilt"]) if m["bottom_tilt"] is not None else "-", m["axis_deg"], m["elong"]))
    if m["cue"]:
        print("   cue " + " ".join("%s=%.3f" % kv for kv in m["cue"].items()))
    for mt in m["mats"]:
        print("   mat %s base %s metal %s rough %s emis %s tex %s %s double %s" % (mt["name"], mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"], mt["double"]))
    print("   node0 %s" % json.dumps(m["node0"]))
json.dump(out, io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "measure5.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
