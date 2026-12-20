# -*- coding: utf-8 -*-
"""RI1 段 1d: 批評に出す画を組む（UE なし）。段 1c の版（xgear.CCRiDemoOld 3）と段 1d の版を、同じランの枚で X / Y の札に（批評役ごとに割り当てを逆に）。
  壁 = 今の形（規則のビット 128 切）と新しい形（xgear.CC5t 175）を、同じランの枚で P / Q の札に。
  版ごとに 3 枚: floor_frozen（昼・赤 = 足元 5 + 16 m 先 4 + 敵チームの色 1 + 足元の拡大 1）/ floor_ctx（夜・赤 と 昼・青）/ heal（昼・赤 7 + 夜 3 + 青 3）。
  壁 = 形ごとに 1 枚（昼・赤 7 m・14 m・22 m・斜め / 夜・赤 10 m・16 m・斜め / 昼・青 10 m・16 m・斜め）。
  敵役 = 段 1d の版と新しい形だけ（+ 節を割った後の壁）。鍵は批評役の読める置き場に書かない。
使い方: py -3 -X utf8 mk_crit5.py <出す dir> <鍵のファイル>"""
import io
import os
import subprocess
import sys

OUT, KEY = sys.argv[1:3]
ROOT = "C:/xgear_tools/ri1s1d"
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "mk_sheet.py")
HQW = "@0.25,0.05,0.95,0.75"      # 回復の弾の窓（機体と印と弾）
ZOOM = "@0.0,0.55,0.5,1.0"         # 足元の拡大（左下 = 床の粒）


def P(d, n, png=False):
    p = "%s/shot_%s/%s%s.png" % (ROOT, d, n, "" if png else "_s_1_start")
    assert os.path.exists(p), p
    return p


def sheet(path, cols, w, items):
    subprocess.run([sys.executable, "-X", "utf8", SHEET, path, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)


def sec(t):
    return "%.2f 秒" % (int(t) / 100.0)


def build(d, ver, is_new):
    o = "" if is_new else "o"
    s, f = ("s", "f") if is_new else ("os", "of")
    items = ["%s 昼・赤 足元 %s=%s" % (ver, sec(t), P("CF", s + t)) for t in ("090", "136", "160", "500", "843")]
    items += ["%s 昼・赤 16 m 先 %s=%s" % (ver, sec(t), P("CF", f + t)) for t in ("136", "160", "500", "843")]
    items += ["%s 昼 敵チームの色 16 m 先 5.00 秒=%s" % (ver, P("CF", ("e" if is_new else "oe") + "500"))]
    items += ["%s 足元の拡大 5.00 秒=%s%s" % (ver, P("CF", s + "500"), ZOOM)]
    sheet("%s/%s_floor_frozen.jpg" % (d, ver), 4, 640, items)
    items = []
    for lab, run in (("夜・赤", "CN"), ("昼・青", "CB")):
        items += ["%s %s 足元 %s=%s" % (ver, lab, sec(t), P(run, s + t)) for t in ("160", "500")]
        items += ["%s %s 16 m 先 5.00 秒=%s" % (ver, lab, P(run, f + "500"))]
    sheet("%s/%s_floor_ctx.jpg" % (d, ver), 3, 640, items)
    h = "h" if is_new else "o"
    items = ["%s 昼・赤 %s=%s%s" % (ver, sec(t), P("H2", h + t), HQW) for t in ("020", "035", "060", "165", "220", "260", "280")]
    items += ["%s 夜・赤 %s=%s%s" % (ver, sec(t), P("CN", h + t), HQW) for t in ("060", "165", "260")]
    items += ["%s 昼・青 %s=%s%s" % (ver, sec(t), P("CB", h + t), HQW) for t in ("035", "165", "260")]
    sheet("%s/%s_heal.jpg" % (d, ver), 4, 560, items)


CROP = {"07": "@0.06,0.05,0.94,0.80", "10": "@0.10,0.05,0.90,0.70", "14": "@0.15,0.05,0.85,0.60", "16": "@0.18,0.08,0.82,0.58", "22": "@0.22,0.12,0.78,0.52", "sd": "@0.05,0.05,0.75,0.60"}


def wall(path, lab, new):
    p = "n" if new else "o"
    items = ["%s 昼・赤 %s=%s%s" % (lab, t, P("wl1", p + k, True), CROP[k]) for k, t in (("07", "7 m"), ("14", "14 m"), ("22", "22 m"), ("sd", "斜め"))]
    for run, cond in (("wl2", "夜・赤"), ("wl3", "昼・青")):
        items += ["%s %s %s=%s%s" % (lab, cond, t, P(run, p + k, True), CROP[k]) for k, t in (("10", "10 m"), ("16", "16 m"), ("sd", "斜め"))]
    sheet(path, 2, 900, items)


key = []
for ci, (x_new, p_new) in enumerate(((True, True), (False, False), (True, False)), 1):
    d = "%s/c%d" % (OUT, ci)
    os.makedirs(d, exist_ok=True)
    build(d, "X", x_new)
    build(d, "Y", not x_new)
    wall(d + "/wall_P.jpg", "P", p_new)
    wall(d + "/wall_Q.jpg", "Q", not p_new)
    key.append("c%d: X = %s・Y = %s ｜ 壁 P = %s・Q = %s" % (ci, "段 1d" if x_new else "段 1c", "段 1c" if x_new else "段 1d", "新しい形" if p_new else "今の形", "今の形" if p_new else "新しい形"))
d = OUT + "/adv"
os.makedirs(d, exist_ok=True)
build(d, "V", True)
wall(d + "/wall_V.jpg", "V", True)
sheet(d + "/V_wall_broken.jpg", 2, 900, ["V 節を 1 枚割った直後 0.1 秒=%s/shot_wl1/nb0.png" % ROOT, "V 割った後 0.4 秒=%s/shot_wl1/nb1.png" % ROOT,
                                        "V 割った後 2 秒=%s/shot_wl1/nb2.png" % ROOT, "V 割った後・正面=%s/shot_wl1/nb3.png" % ROOT])
io.open(KEY, "w", encoding="utf-8").write("\n".join(key) + "\n")
print("\n".join(key))
