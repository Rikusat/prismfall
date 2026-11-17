# -*- coding: utf-8 -*-
"""C-4H 段 4: 影の写しで cc_gear_intake（目の側の表を当てた物）を回し、出力の sha を本物の conform 済みと比べる（本物は読むだけ）。"""
import hashlib, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SH = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SH, "tools", "cc_gear_intake.py")], capture_output=True, text=True, encoding="utf-8", errors="replace")
log = (r.stdout or "") + (r.stderr or "")
open(os.path.join(HERE, "gear_intake_shadow3.log"), "w", encoding="utf-8").write(log + "\nrc=%d\n" % r.returncode)
print(log)
print("rc=%d" % r.returncode)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None


def bin_sha(p):
    import struct, json
    b = open(p, "rb").read()
    off = 12
    while off < len(b):
        clen, ctype = struct.unpack_from("<II", b, off)
        if ctype == 0x004E4942:
            return hashlib.sha256(b[off + 8: off + 8 + clen]).hexdigest()
        off += 8 + clen
    return None


lines = []
for k in ("CC_ASSAULT_01", "CC_DEFENDER_01", "CC_OPERATOR_01"):
    p1 = os.path.join(SH, "assets", "ai_processed", k + "_ai.glb")
    p0 = os.path.join(REPO, "assets", "ai_processed", k + "_ai.glb")
    raw = os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", k[3:] + ".glb")
    s1, s0 = sha(p1), sha(p0)
    lines.append("%s 影の出力 sha256 %s ｜ 本物 %s ｜ 同じ = %s ｜ 出力の BIN = 原本の BIN: %s" % (
        k, (s1 or "-")[:16], (s0 or "（無い）")[:16], s1 == s0, bin_sha(p1) == bin_sha(raw)))
open(os.path.join(HERE, "gear_conform_sha.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
