# -*- coding: utf-8 -*-
"""C-4H 段 8: 影の写しで cc_gear_intake（当て物で FRONT_BY_EYE を当てた物）を回し、出力を独立に照らす（本物は読むだけ）。
   照らす物:
     - 出力の sha256・BIN（網とテクスチャ）が原本の BIN と同じか（回転と原点だけ = conform の約束）
     - ASSAULT・OPERATOR の出力 = 本物の conform 済みとバイト一致（陽性対照: 道具の土台が同じ）
     - 🔴 CC_JAMMER_01 の出力 = 本物の CC_DEFENDER_01_ai.glb（前の機体の conform・d10002698a5e…）とバイト一致 = ジャマーの向きは前のまま（証人）
     - 出力の外接の箱（glTF）・底 Y・UE の中の寸法の見込み（X = glTF X・Y = glTF Z・Z = glTF Y・cm）
   py -3 -B -X utf8 run_gear_shadow8.py <影の dir> [ログの名前]"""
import hashlib
import json
import os
import struct
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
HERE = os.path.dirname(os.path.abspath(__file__))
SH = sys.argv[1]
LOG = sys.argv[2] if len(sys.argv) > 2 else "gear_intake_shadow8.log"
r = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(SH, "tools", "cc_gear_intake.py")], capture_output=True, text=True, encoding="utf-8", errors="replace")
log = (r.stdout or "") + (r.stderr or "")
with open(os.path.join(HERE, LOG), "w", encoding="utf-8") as fh:
    fh.write(log + "\nrc=%d\n" % r.returncode)
print(log)
print("rc=%d" % r.returncode)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None


def chunks(p):
    b = open(p, "rb").read()
    off, js, bn = 12, None, None
    while off < len(b):
        clen, ctype = struct.unpack_from("<II", b, off)
        if ctype == 0x4E4F534A:
            js = json.loads(b[off + 8: off + 8 + clen].decode("utf-8"))
        elif ctype == 0x004E4942:
            bn = b[off + 8: off + 8 + clen]
        off += 8 + clen
    return js, bn


sys.path.insert(0, os.path.join(SH, "tools"))
sys.dont_write_bytecode = True
import cc_gear_intake as GI  # noqa: E402  （影の写しの物 = 当て物を当てた表）
print("影の FRONT_BY_EYE =", GI.FRONT_BY_EYE)
rows = []
real_old_def = os.path.join(REPO, "assets", "ai_processed", "CC_DEFENDER_01_ai.glb")
for k in ("CC_ASSAULT_01", "CC_DEFENDER_01", "CC_JAMMER_01", "CC_OPERATOR_01", "CC_SUPPORT_01"):
    out = os.path.join(SH, "assets", "ai_processed", k + "_ai.glb")
    raw = os.path.join(SH, "assets", "ai_models", "core_conquest", "gears", k[3:] + ".glb")
    real = os.path.join(REPO, "assets", "ai_processed", k + "_ai.glb")
    if not os.path.exists(out):
        rows.append("%s 🔴 出力が無い" % k)
        continue
    js1, bn1 = chunks(out)
    _js0, bn0 = chunks(raw)
    m = GI.measure(out)
    e = m["ext"]
    s1 = sha(out)
    line = "%s 出力 sha256 %s ｜ BIN = 原本の BIN: %s ｜ 外接の箱（glTF）X %.4f・Y %.4f・Z %.4f・底 Y %+.5f ｜ UE の見込み（cm）X %.1f・Y %.1f・Z %.1f ｜ 回転 %s" % (
        k, s1[:16], bn1 == bn0, e[0], e[1], e[2], m["bottom_y"], e[0] * 100, e[2] * 100, e[1] * 100,
        js1.get("extras", {}).get("prismfall_conform", {}).get("rot_y_deg"))
    if k in ("CC_ASSAULT_01", "CC_OPERATOR_01"):
        line += " ｜ 本物の conform（%s）と同じ = %s" % ((sha(real) or "（無い）")[:16], s1 == sha(real))
    if k == "CC_JAMMER_01":
        line += " ｜ 🔴 証人: 本物の CC_DEFENDER_01_ai.glb（前の機体の conform・%s）と同じ = %s" % ((sha(real_old_def) or "（無い）")[:16], s1 == sha(real_old_def))
    if k == "CC_DEFENDER_01":
        line += " ｜ 本物の CC_DEFENDER_01_ai.glb（前の機体）と違う = %s" % (s1 != sha(real_old_def))
    rows.append(line)
with open(os.path.join(HERE, LOG.replace(".log", "_sha.txt")), "w", encoding="utf-8") as fh:
    fh.write("\n".join(rows) + "\n")
print("\n".join(rows))
