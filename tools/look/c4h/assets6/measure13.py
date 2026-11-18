# -*- coding: utf-8 -*-
"""C-4H 段 6（資産の役）: Ric が 2026-11-18 に置いた 13 体 + 前の原本 5 体（影の写し c4h3/shadow = 上書きされる前の E8・E10・E11・E13・E14）を
   読むだけで測る（書かない・conform しない）。道具 = tools/cc_kit_intake.py の measure()（受け入れの道具そのもの）+ 画像の画素の大きさ + 材の口 + sha256。
   出力 = 標準出力（measure13.txt へ）と measure13.json。
   py -3 -X utf8 measure13.py <前の原本の dir（影の bridge/）>"""
import hashlib, io, json, os, sys
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_kit_intake as KI  # noqa: E402
from PIL import Image  # noqa: E402

OLD_DIR = sys.argv[1]
RAW = KI.RAW_ROOT
# 置かれた 13 体（ls で読んだ実名・群）と docs/81 の発注（§2-E.3 / #40〜#43 の節 = 寸法 長 × 短 × 高・三角形の目安・数）
NEW = [
    ("E2", "isle", "CC_RELIC_PLINTH_01", (6.0, 6.0, 2.4), (4000, 8000), 2),
    ("E13", "bridge", "CC_TB_BAR_01", (3.5, 0.8, 1.2), (2000, 4000), 8),
    ("E8", "bridge", "CC_TB_RIB_01", (10.0, 5.0, 2.5), (0, 4000), 68),
    ("E11", "bridge", "CC_TB_BUFFER_01", (6.0, 1.6, 1.6), (3000, 5000), 6),
    ("E14", "bridge", "CC_TB_HATCH_COLLAR_01", (2.0, 2.0, 1.0), (2000, 4000), 16),
    ("E18", "bridge", "CC_TB_PIVOT_01", (5.0, 5.0, 2.0), (3000, 6000), 4),
    ("E19", "bridge", "CC_TB_CABLE_EYE_01", (1.0, 0.6, 1.0), (0, 2000), 8),
    ("E10", "bridge", "CC_TB_SADDLE_01", (10.0, 4.0, 2.1), (3000, 6000), 2),
    ("E16", "bridge", "CC_TB_HEAD_CORBEL_01", (18.0, 3.0, 4.0), (4000, 8000), 2),
    ("#40", "halo", "CC_PIER_BASE_01", (4.0, 4.0, 3.0), (3000, 5000), 2),
    ("#41", "halo", "CC_PIER_SHAFT_01", (3.0, 3.0, 9.0), (4000, 7000), 2),
    ("#42", "halo", "CC_PIER_SHAFT_02", (3.0, 3.0, 9.0), (4000, 7000), 2),
    ("#43", "halo", "CC_PIER_CAPITAL_01", (4.2, 4.2, 3.0), (3000, 5000), 2),
]
OLD = ["CC_TB_BAR_01", "CC_TB_RIB_01", "CC_TB_BUFFER_01", "CC_TB_HATCH_COLLAR_01", "CC_TB_SADDLE_01"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def images(path):
    js, bn, _ = KI.read_glb(path)
    out = []
    for k, im in enumerate(js.get("images", [])):
        bv = js["bufferViews"][im["bufferView"]]
        raw = bn[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        try:
            I = Image.open(io.BytesIO(raw))
            wh, mode = I.size, I.mode
        except Exception as e:  # noqa: BLE001
            wh, mode = None, "?%r" % e
        out.append({"i": k, "mime": im.get("mimeType"), "bytes": bv["byteLength"], "wh": wh, "mode": mode})
    return out, js


def one(label, path, group, order=None):
    m = KI.measure(path, group)
    ims, js = images(path)
    e = m["ext"]
    lng, sht, H = max(e[0], e[2]), min(e[0], e[2]), e[1]
    rec = dict(m, images=ims, exts_used=js.get("extensionsUsed", []), sha256=sha(path), path=path)
    tri_txt = ""
    if order:
        dims, (t_lo, t_hi), cnt = order
        o_long, o_short, o_h = max(dims[0], dims[1]), min(dims[0], dims[1]), dims[2]
        s = o_h / H
        rec["order"] = {"dims": dims, "tris": [t_lo, t_hi], "count": cnt,
                        "ratio_asset": [lng / H, sht / H, lng / sht], "ratio_order": [o_long / o_h, o_short / o_h, o_long / o_short],
                        "err_long_at_h": lng * s / o_long - 1.0, "err_short_at_h": sht * s / o_short - 1.0}
        tri_txt = "（目安 %s〜%s・上限との比 %.2f）" % (format(t_lo, ","), format(t_hi, ","), m["tris"] / t_hi)
    print("%s %s/%s | %.2fMB sha256 %s… | tris %s%s verts %s | mesh %d mat %d img %d skin %d anim %d | extensionsUsed %s" % (
        label, group, os.path.basename(path), m["size"] / 1e6, rec["sha256"][:16], format(m["tris"], ","), tri_txt, format(m["verts"], ","),
        m["meshes"], len(m["mats"]), len(m["imgs"]), m["skins"], m["anims"], js.get("extensionsUsed", [])))
    print("   ext X %.4f × Y(up) %.4f × Z %.4f | 長 %s | 長/高 %.3f・短/高 %.3f・長/短 %.3f | 足跡の主軸 %+.1f°・長/短 %.2f" % (
        e[0], e[1], e[2], m["long_ax"], lng / H, sht / H, lng / sht, m["axis_deg"], m["elong"]))
    if order:
        od = rec["order"]
        print("   発注 %s × %s × %s（長/高 %.3f・短/高 %.3f・長/短 %.3f）・数 %d | 高さで一様に合わせると 長 %+.0f%%・短 %+.0f%%" % (
            od["dims"][0], od["dims"][1], od["dims"][2], od["ratio_order"][0], od["ratio_order"][1], od["ratio_order"][2], od["count"],
            100 * od["err_long_at_h"], 100 * od["err_short_at_h"]))
    o = m["origin"]
    print("   原点 = 底の中心から X %+.4f Y %+.4f Z %+.4f（cc_kit_intake が止まる = |X| か |Z| > 最大の辺の 1%% = %.4f）| 底 2%% の点 %d・X %.3f Z %.3f（%.0f%% × %.0f%%）・底の傾き %s" % (
        o["dx"], o["dy"], o["dz"], 0.01 * max(e), m["bottom_n"], m["bottom_x"], m["bottom_z"], 100 * m["bottom_x"] / e[0], 100 * m["bottom_z"] / e[2],
        ("%.2f°" % m["bottom_tilt"]) if m["bottom_tilt"] is not None else "—"))
    if m["cue"]:
        print("   前の手がかり（halo）: " + " ・ ".join("%s %s" % (k, ("%.3f" % v) if isinstance(v, float) else v) for k, v in m["cue"].items()))
    for mt in m["mats"]:
        print("   材 %s ｜ base %s metal %s rough %s emis %s tex %s %s 両面 %s" % (mt["name"], mt["base"], mt["metal"], mt["rough"], mt["emis"], "+".join(mt["tex"]), mt["alpha"], mt["double"]))
    for im in ims:
        print("   画像 %d %s %s B %s %s" % (im["i"], im["mime"], format(im["bytes"], ","), im["wh"], im["mode"]))
    print("   ルートの変換 %s" % json.dumps(m["node0"]))
    return rec


res = {"new": {}, "old": {}}
print("=== 置かれた 13 体（%s・読むだけ）===" % RAW)
for label, grp, key, dims, tris, cnt in NEW:
    p = os.path.join(RAW, grp, key + ".glb")
    res["new"][key] = dict(one(label, p, grp, (dims, tris, cnt)), label=label, group=grp)
print()
print("=== 前の原本 5 体（上書きされる前 = 影の写し %s・同じ道具）===" % OLD_DIR)
for key in OLD:
    p = os.path.join(OLD_DIR, key + ".glb")
    lab = next(l for l, g, k, d, t, c in NEW if k == key)
    res["old"][key] = dict(one(lab + "（旧）", p, "bridge", None), label=lab, group="bridge")
json.dump(res, io.open(os.path.join(HERE, "measure13.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
