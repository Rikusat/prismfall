# -*- coding: utf-8 -*-
"""docs/93 P1: 批評役へ渡す置き場を作る（目隠し）。
   py -3 -X utf8 tools/look/beta/vfx/crit_prep.py <出力 dir> <役の名前> <P の見え> <Q の見え> <框:枚の dir> [<框:枚の dir> …]
     例: crit_prep.py C:/xgear_tools/vfx/crit1 c1 now before ra:C:/xgear_tools/vfx/r1_ra2 rb:C:/xgear_tools/vfx/r1_rb2
   作る物: <出力>/<役>/criteria.md（採点の紙だけ）・<役>/P/NN.jpg・<役>/Q/NN.jpg（NN = 場面の通し番号・P と Q で同じ番号 = 同じ瞬間）
   🔴 渡す置き場に、見えの名前・割り当て・対照の言葉を書かない（枚の名前は番号だけ）。割り当ては <出力>/assign_CC_ONLY.txt（批評役に渡さない）へ足す。
   最後に、渡す置き場を grep して「陰性・陽性・対照・前・今・neg・before・now」が 0 件である事を確かめる。"""
import glob
import os
import shutil
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
out, critic, look_p, look_q = sys.argv[1:5]
srcs = [a.split(":", 1) for a in sys.argv[5:]]
here = os.path.dirname(os.path.abspath(__file__))
cdir = os.path.join(out, critic)
if os.path.exists(cdir):
    shutil.rmtree(cdir)
for g in ("P", "Q"):
    os.makedirs(os.path.join(cdir, g))
shutil.copy(os.path.join(here, "criteria.md"), os.path.join(cdir, "criteria.md"))
n = 0
names = []
for fr, d in srcs:
    st = open(os.path.join(d, "states.txt"), encoding="utf-8").read().split(",")
    base_look = look_q if "@" in look_p else look_p   # 場面の並びは、この dir に在る見えから取る
    scenes = [s.split(":")[1] for s in st if s.startswith(base_look.split("@")[0] + ":") and not s.split(":")[1].startswith("wait")]
    if not scenes:
        raise SystemExit("場面が 0（%s に %s の見えが無い）" % (d, base_look))
    for sc in scenes:
        n += 1
        for g, lk in (("P", look_p), ("Q", look_q)):
            # 見えを「名前@枚の dir」と書くと、その見えだけ別の dir から取る（版をまたいで同じ役の中で比べる = 4 ラウンド目）
            lk0, dd = (lk.split("@", 1) + [d])[:2] if "@" in lk else (lk, d)
            dd = dd.replace("{fr}", fr)
            st2 = open(os.path.join(dd, "states.txt"), encoding="utf-8").read().split(",")
            k = st2.index("%s:%s" % (lk0, sc))
            f = glob.glob(os.path.join(dd, "frame_*_%s_B%d.png" % (fr, k)))
            if len(f) != 1:
                raise SystemExit("枚が無い: %s %s %s" % (d, lk, sc))
            Image.open(f[0]).convert("RGB").save(os.path.join(cdir, g, "%02d.jpg" % n), quality=92)
        names.append("%02d=%s/%s" % (n, fr, sc))
with open(os.path.join(out, "assign_CC_ONLY.txt"), "a", encoding="utf-8") as fh:
    fh.write("%s: P=%s Q=%s ｜ %s\n" % (critic, look_p, look_q, " ".join(names)))
# 目隠しの確かめ
bad = []
for root, _d, files in os.walk(cdir):
    for fn in files:
        low = fn.lower()
        if any(w in low for w in ("neg", "before", "now")):
            bad.append(fn)
        if fn.endswith(".md"):
            txt = open(os.path.join(root, fn), encoding="utf-8").read()
            for w in ("陰性", "陽性", "対照", "controls", "割り当て"):
                if w in txt:
                    bad.append("%s: %s" % (fn, w))
print("%s: 場面 %d × 2 組 → %s ｜ 目隠しの確かめ %s" % (critic, n, cdir, "✅ 0 件" if not bad else "🔴 %s" % bad))
sys.exit(1 if bad else 0)
