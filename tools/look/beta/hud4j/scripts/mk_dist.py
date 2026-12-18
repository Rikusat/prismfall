# -*- coding: utf-8 -*-
"""PKG1: 配る版（計器なし）の置き場を作る = 測る版の梱包（中身 = pak・ucas・utoc・エンジンの部品）を固いリンクで写し、exe だけ「旗なしで建てた exe」に替える。
  ディスクは exe の分（約 0.15 GB）だけ増える（C: の空きの線のため。BuildCookRun を旗なしでもう 1 回通す形は +2.4 GB）。
  使い方: py -3 -X utf8 mk_dist.py <測る版の置き場> <配る版の置き場（新しい名前）> <旗なしで建てた exe>"""
import os
import shutil
import subprocess
import sys

src, dst, exe = [os.path.abspath(a) for a in sys.argv[1:4]]
guard = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Users")
rc = subprocess.run([sys.executable, "-X", "utf8", r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\pkg_guard.py", dst]).returncode
if rc != 0:
    sys.exit(6)
if os.path.exists(dst):
    print("🔴 置き場が在る = 別の名前で: %s" % dst)
    sys.exit(8)
n_link, n_exe, size = 0, 0, 0
for r, _d, fs in os.walk(src):
    rel = os.path.relpath(r, src)
    os.makedirs(os.path.join(dst, rel), exist_ok=True)
    for f in fs:
        a, b = os.path.join(r, f), os.path.join(dst, rel, f)
        if f.lower() == "xgear5-win64-shipping.exe":
            shutil.copy2(exe, b)
            n_exe += 1
            size += os.path.getsize(b)
        else:
            os.link(a, b)
            n_link += 1
print("[MK-DIST] %s → %s ｜ 固いリンク %d 個・exe の差し替え %d 個（%.2f GB）｜ exe = %s" % (src, dst, n_link, n_exe, size / 2 ** 30, exe))
sys.exit(0 if n_exe == 1 else 1)
