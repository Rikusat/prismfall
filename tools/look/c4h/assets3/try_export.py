# -*- coding: utf-8 -*-
"""C-4H 段 4: 試しの書き出し（名前 halo_p・配置ファイルの写しは scratch・XGEAR_UE_DIR も scratch）。本物の配置ファイルと UE の生成物には触れない。
   py -3 -X utf8 try_export.py <影の根> <試しの dir> [--hide-tb]
     --hide-tb = 影の cc_kit から CC_TB_* の conform を一時的に外して書き出す（陽性対照 = 本物と同じ物を作るか）"""
import io, os, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SH, TRY = sys.argv[1], sys.argv[2]
hide = "--hide-tb" in sys.argv
os.makedirs(TRY, exist_ok=True)
lay = os.path.join(TRY, "cc_halo_p.txt")
txt = io.open(os.path.join(SH, "data", "cc_halo_b.txt"), encoding="utf-8").read()
assert txt.count("param | name | halo_b") == 1
io.open(lay, "w", encoding="utf-8", newline="").write(txt.replace("param | name | halo_b", "param | name | halo_p"))
ue = os.path.join(TRY, "ue")
os.makedirs(ue, exist_ok=True)
cdir = os.path.join(SH, "assets", "ai_processed", "cc_kit")
aside = os.path.join(TRY, "_tb_aside")
moved = []
if hide:
    os.makedirs(aside, exist_ok=True)
    for f in os.listdir(cdir):
        if f.startswith("CC_TB_"):
            shutil.move(os.path.join(cdir, f), os.path.join(aside, f))
            moved.append(f)
print("外した CC_TB_* の conform: %d" % len(moved))
env = dict(os.environ, XGEAR_UE_DIR=ue)
t0 = time.time()
try:
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SH, "tools", "c2n", "kit", "export_ue.py"), "--layout", lay, "--build"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
finally:
    for f in moved:
        shutil.move(os.path.join(aside, f), os.path.join(cdir, f))
log = (r.stdout or "") + (r.stderr or "")
io.open(os.path.join(TRY, "export.log"), "w", encoding="utf-8").write(log)
io.open(os.path.join(TRY, "rc.txt"), "w").write("%d\n" % r.returncode)
print("rc=%d ・ %.0f 秒 ・ log %s" % (r.returncode, time.time() - t0, os.path.join(TRY, "export.log")))
for ln in log.splitlines():
    if any(t in ln for t in ("[S5", "🔴", "Traceback", "Error", "[CC-KIT] halo_p", "[CC-SLOT]", "類 PXA")):
        print("  " + ln[:400])
