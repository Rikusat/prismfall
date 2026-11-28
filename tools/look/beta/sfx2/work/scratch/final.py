# -*- coding: utf-8 -*-
"""scratch: picks -> assets/audio/cc/new2_energy (always with --out = never touches new2/ or the manifest) -> judge2 --dir -> c_check dir + C8."""
import os, subprocess, sys, json
SP = os.path.dirname(os.path.abspath(__file__))
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
PART = os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json")
OUT = os.path.join(ROOT, "assets", "audio", "cc", "new2_energy")
env = dict(os.environ, PYTHONWARNINGS="ignore")
py = ["py", "-3", "-X", "utf8"]


def run(cmd, filt=None):
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for ln in ((r.stdout or "") + (r.stderr or "")).splitlines():
        if "Warning" in ln:
            continue
        if filt and not filt(ln):
            continue
        print(ln)
    return r.returncode


if run(py + ["tools/audio/xgear_sfx_render2.py", "--specs", PART, "--out", OUT]):
    sys.exit(1)
JS = os.path.join(SP, "work", "judge_pick.json")
MD = os.path.join(SP, "work", "judge_pick.md")
run(py + ["tools/audio/xgear_sfx_judge2.py", "--specs", PART, "--dir", OUT, "--json", JS, "--md", MD], filt=lambda s: s.startswith("不合格") or s.startswith("| `") or s.startswith("| W"))
J = json.load(open(JS, encoding="utf-8"))
for r in J["rows"]:
    m = r["m"]
    print("%-15s low %5.1f sub %5.1f punch %5.1f t20 %3.0f lowt %3.0f bands %d o63 %3.0f o125 %3.0f harm %4.1f small %4.1f sub%% %2.0f | file low %5.1f punch %5.1f lufs %5.1f" % (
        r["name"], m["low_db"], m["sub_db"], m["punch_db"], m["t20_ms"], m["low_t20_ms"], m["bands20"], m["oct63_db"], m["oct125_db"], m["harm_db"], m["small_drop"], m["sub_pct"],
        m["file_low_db"], m["file_punch_db"], m["file_lufs"]))
run(py + [os.path.join(SP, "c_check.py"), "--mode", "dir", "--dir", OUT, "--c8", "--json", os.path.join(SP, "work", "c_pick.json")])
