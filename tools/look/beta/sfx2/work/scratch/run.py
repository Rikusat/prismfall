# -*- coding: utf-8 -*-
"""scratch runner: gen -> render2 --cands -> judge2 --cands -> c_check. usage: run.py [names] [--c8] [--nogen]
Never calls render2 without --cands/--out (so new2/ and the manifest are never touched)."""
import os, subprocess, sys
SP = os.path.dirname(os.path.abspath(__file__))
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
PART = os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = [a for a in sys.argv[1:] if a.startswith("--")]
only = ["--only", args[0]] if args else []
env = dict(os.environ, PYTHONWARNINGS="ignore")


def run(cmd, filt=None):
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    for ln in out.splitlines():
        if "Warning" in ln:
            continue
        if filt and not filt(ln):
            continue
        print(ln)
    return r.returncode


py = ["py", "-3", "-X", "utf8"]
if "--nogen" not in flags:
    if run(py + [os.path.join(SP, "gen_energy.py")]):
        sys.exit(1)
if run(py + ["tools/audio/xgear_sfx_render2.py", "--specs", PART, "--cands"] + only):
    sys.exit(1)
JS = os.path.join(SP, "work", "judge_cands.json")
run(py + ["tools/audio/xgear_sfx_judge2.py", "--specs", PART, "--cands", "--json", JS] + only, filt=lambda s: s.startswith("不合格"))
import json
J = json.load(open(JS, encoding="utf-8"))
for r in J["rows"]:
    m = r["m"]
    bad = [x[0] for x in r["res"] if not x[1]]
    print("%-18s W low %5.1f sub %5.1f bands %d o63 %3.0f o125 %3.0f harm %5.1f small %4.1f sub%% %2.0f 2-5k %2.0f >5k %2.0f t20 %3.0f lowt %3.0f punch %5.1f | %s" % (
        r["name"], m["low_db"], m["sub_db"], m["bands20"], m["oct63_db"], m["oct125_db"], m["harm_db"], m["small_drop"], m["sub_pct"], m["harsh_pct"], m["high_pct"], m["t20_ms"], m["low_t20_ms"], m["punch_db"], "・".join(bad) or "ok"))
run(py + [os.path.join(SP, "c_check.py"), "--mode", "cands", "--json", os.path.join(SP, "work", "c_cands.json")] + only + (["--c8"] if "--c8" in flags else []))
