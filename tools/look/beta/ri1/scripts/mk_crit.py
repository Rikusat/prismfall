# -*- coding: utf-8 -*-
"""RI1 段 1: 批評に出す画を組む（UE なし）。今の版と対照を X / Y の札で（批評役ごとに割り当てを変える）。割り当ての鍵は批評役に渡す置き場に書かない。
使い方: py -3 -X utf8 mk_crit.py <出す dir> <鍵を書くファイル> <昼の止めた姿 dir> <昼の実時間 dir> <夜の実時間 dir> <批評役の数>"""
import io
import os
import subprocess
import sys

OUT, KEY, DAY, RT_D, RT_N, NC = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6])
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "mk_sheet.py")
PICK = os.path.join(HERE, "strip_pick.py")
MOCK = "C:/xgear_tools/ri1s1/mock"
SF = ["010", "030", "043", "057", "073", "100", "150", "500", "817", "843", "870"]
HQ = ["020", "045", "080", "110", "150", "200", "240", "260", "285", "320"]
HQW = "@0.25,0.05,0.95,0.75"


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
# 見本（ディレクター作）= 共通
sheet(OUT + "/mock_field.jpg", 4, 480, ["見本 %s=%s/sf%s.png" % (sec(t), MOCK, t) for t in SF])
sheet(OUT + "/mock_heal.jpg", 4, 480, ["見本 %s=%s/hq%s.png" % (sec(t), MOCK, t) for t in HQ])
WF, WH = "0.45,1.0,2.5,5.0,8.3,8.6", "0.3,0.8,1.2,1.5"
pd, pn, ph = pick(RT_D, "f", WF), pick(RT_N, "f", WF), pick(RT_D, "h", WH)
keys = []
for c in range(1, NC + 1):
    d = "%s/c%d" % (OUT, c)
    os.makedirs(d, exist_ok=True)
    now_is_x = (c % 2 == 1)   # 奇数の批評役 = 今の版が X / 偶数 = 今の版が Y
    keys.append("c%d: X = %s・Y = %s" % (c, "今の版" if now_is_x else "対照", "対照" if now_is_x else "今の版"))
    for ver, is_now in (("X", now_is_x), ("Y", not now_is_x)):
        fp, hp, seg = ("sf", "hq", 0) if is_now else ("nf", "nq", 3)
        sheet("%s/%s_field_frozen.jpg" % (d, ver), 4, 480, ["%s %s=%s/%s%s_s_1_start.png" % (ver, sec(t), DAY, fp, t) for t in SF])
        sheet("%s/%s_heal_frozen.jpg" % (d, ver), 4, 480, ["%s %s=%s/%s%s_s_1_start.png%s" % (ver, sec(t), DAY, hp, t, HQW) for t in HQ])
        items = []
        for lab, pk, rt in (("昼", pd, RT_D), ("夜", pn, RT_N)):
            for w in (0.45, 1.0, 2.5, 5.0, 8.3, 8.6):
                if (seg, w) in pk:
                    items.append("%s %s 実時間 %.2f 秒=%s/%s.png" % (ver, lab, pk[(seg, w)][1], rt, pk[(seg, w)][0]))
        sheet("%s/%s_field_live.jpg" % (d, ver), 4, 480, items)
        items = ["%s 昼 実時間 %.2f 秒=%s/%s.png%s" % (ver, ph[(seg, w)][1], RT_D, ph[(seg, w)][0], HQW) for w in (0.3, 0.8, 1.2, 1.5) if (seg, w) in ph]
        sheet("%s/%s_heal_live.jpg" % (d, ver), 4, 480, items)
io.open(KEY, "w", encoding="utf-8").write("\n".join(keys) + "\n")
print("ok", OUT, len(keys))
