# -*- coding: utf-8 -*-
"""C-4H 段 7: 試しの書き出し（前の版 assets6/try_export6.py の写し）（名前 halo_p・配置ファイルの写しは試しの dir・XGEAR_UE_DIR も試しの dir）。本物の配置ファイルと UE の生成物には触れない。
   前の版 tools/look/c4h/assets3/try_export.py の写し（--hide-tb を外した = 今の版は影の cc_kit をそのまま使う）。
   py -3 -X utf8 try_export7.py <影の根> <試しの dir>"""
import io, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SH, TRY = sys.argv[1], sys.argv[2]
os.makedirs(TRY, exist_ok=True)
lay = os.path.join(TRY, "cc_halo_p.txt")
txt = io.open(os.path.join(SH, "data", "cc_halo_b.txt"), encoding="utf-8").read()
assert txt.count("param | name | halo_b") == 1
io.open(lay, "w", encoding="utf-8", newline="").write(txt.replace("param | name | halo_b", "param | name | halo_p"))
ue = os.path.join(TRY, "ue")
os.makedirs(ue, exist_ok=True)
env = dict(os.environ, XGEAR_UE_DIR=ue)
t0 = time.time()
r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SH, "tools", "c2n", "kit", "export_ue.py"), "--layout", lay, "--build"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
log = (r.stdout or "") + (r.stderr or "")
io.open(os.path.join(TRY, "export.log"), "w", encoding="utf-8").write(log)
io.open(os.path.join(TRY, "rc.txt"), "w").write("%d\n" % r.returncode)
print("rc=%d ・ %.0f 秒 ・ log %s" % (r.returncode, time.time() - t0, os.path.join(TRY, "export.log")))
for ln in log.splitlines():
    if any(t in ln for t in ("[S5", "[S6", "[SUBTREE", "[CRYS2", "🔴", "Traceback", "Error", "[CC-KIT] halo_p", "[CC-KIT] 🔴 C-4H 段 7", "[CC-SLOT]", "類 PXA")):
        print("  " + ln[:400])
