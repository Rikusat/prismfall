# -*- coding: utf-8 -*-
"""RI1 段 1: 批評 第 2 ラウンドに出す画を組む（UE なし）。版どうしを同じ批評役の中で比べる = 前のラウンドの今の版（r1）と、今のラウンドの今の版（r2）を X / Y の札で。
  r1 の画 = 前のラウンドの置き場に在る、同じ札の物をそのまま写す（批評役 1・3 = X が r1 / 批評役 2 = Y が r1）。鍵は批評役に渡す置き場に書かない。
使い方: py -3 -X utf8 mk_crit2.py <出す dir> <鍵のファイル> <前のラウンドの dir> <昼の止めた姿 dir> <昼の実時間 dir> <夜の実時間 dir>"""
import io
import os
import shutil
import subprocess
import sys

OUT, KEY, PREV, DAY, RT_D, RT_N = sys.argv[1:7]
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, PICK = os.path.join(HERE, "mk_sheet.py"), os.path.join(HERE, "strip_pick.py")
SF = ["010", "030", "043", "057", "073", "100", "150", "500", "817", "843", "870"]
HQ = ["020", "045", "080", "110", "150", "200", "240", "260", "285", "320"]
HQW = "@0.25,0.05,0.95,0.75"
NAMES = ("field_frozen", "field_live", "heal_frozen", "heal_live")


def sheet(path, cols, w, items):
    subprocess.run([sys.executable, "-X", "utf8", SHEET, path, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)


def sec(t):
    return "%.2f 秒" % (int(t) / 100.0)


def pick(d, kind, want):
    r = subprocess.run([sys.executable, "-X", "utf8", PICK, d, kind, want], check=True, capture_output=True, text=True, encoding="utf-8").stdout
    out = {}
    for ln in r.splitlines():
        seg, v, w, name, a = ln.split()
        out[(int(seg), float(w))] = (name, float(a))
    return out


os.makedirs(OUT, exist_ok=True)
for f in ("mock_field.jpg", "mock_heal.jpg", "CRIT_blind.md"):
    shutil.copy(os.path.join(PREV, f), os.path.join(OUT, f))
pd, pn, ph = pick(RT_D, "f", "0.45,1.0,2.5,5.0,8.3,8.6"), pick(RT_N, "f", "0.45,1.0,2.5,5.0,8.3,8.6"), pick(RT_D, "h", "0.3,0.8,1.2,1.5")
keys = []
for c in (1, 2, 3):
    d = "%s/c%d" % (OUT, c)
    os.makedirs(d, exist_ok=True)
    old = "X" if c != 2 else "Y"      # 前のラウンドの今の版の札（前の置き場の c<N> に、この札で在る）
    if len(sys.argv) > 7 and sys.argv[7] == "flip":   # 前の置き場が第 2 ラウンド以降の物 = 前のラウンドの今の版の札が逆（c1・c3 = Y / c2 = X）
        old = "Y" if c != 2 else "X"
    new = "Y" if old == "X" else "X"
    keys.append("c%d: %s = 前のラウンドの版・%s = 今のラウンドの版" % (c, old, new))
    if c == 2:
        adv_new = new
    for n in NAMES:
        shutil.copy("%s/c%d/%s_%s.jpg" % (PREV, c, old, n), "%s/%s_%s.jpg" % (d, old, n))
    sheet("%s/%s_field_frozen.jpg" % (d, new), 4, 480, ["%s %s=%s/sf%s_s_1_start.png" % (new, sec(t), DAY, t) for t in SF])
    sheet("%s/%s_heal_frozen.jpg" % (d, new), 4, 480, ["%s %s=%s/hq%s_s_1_start.png%s" % (new, sec(t), DAY, t, HQW) for t in HQ])
    items = []
    for lab, pk, rt in (("昼", pd, RT_D), ("夜", pn, RT_N)):
        for w in (0.45, 1.0, 2.5, 5.0, 8.3, 8.6):
            if (0, w) in pk:
                items.append("%s %s 実時間 %.2f 秒=%s/%s.png" % (new, lab, pk[(0, w)][1], rt, pk[(0, w)][0]))
    sheet("%s/%s_field_live.jpg" % (d, new), 4, 480, items)
    sheet("%s/%s_heal_live.jpg" % (d, new), 4, 480, ["%s 昼 実時間 %.2f 秒=%s/%s.png%s" % (new, ph[(0, w)][1], RT_D, ph[(0, w)][0], HQW) for w in (0.3, 0.8, 1.2, 1.5) if (0, w) in ph])
os.makedirs(OUT + "/adv", exist_ok=True)
for n in NAMES:
    shutil.copy("%s/c2/%s_%s.jpg" % (OUT, adv_new, n), "%s/adv/V_%s.jpg" % (OUT, n))   # 敵役 = 今のラウンドの版だけ
io.open(KEY, "w", encoding="utf-8").write("\n".join(keys) + "\n")
print("ok", OUT)
