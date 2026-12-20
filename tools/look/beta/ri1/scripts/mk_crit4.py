# -*- coding: utf-8 -*-
"""RI1 段 1c: 批評に出す画を組む（UE なし）。段 1b の版（xgear.CCRiDemoOld 2）と段 1c の版を、同じランの枚で X / Y の札に（批評役ごとに割り当てを逆に）。壁は 口 0 / 口 1 を P / Q の札に。
  版ごとに 4 枚: field_frozen（足元 9 + 16 m 前 4 + 伸び切った杭の拡大 1）/ field_ctx（色 × 時刻 3・コアの結晶の前 2・実時間 昼夜）/ heal_frozen（同じ秒 12）/ heal_pulse（1 拍 13 + 色と時刻 2 + 実時間）
  敵役 = 段 1c の版だけ（+ 1.5 倍・壁の口 1）。鍵は批評役の読める置き場に書かない。
使い方: py -3 -X utf8 mk_crit4.py <出す dir> <鍵のファイル>"""
import io
import os
import subprocess
import sys

OUT, KEY = sys.argv[1:3]
SUF = sys.argv[3] if len(sys.argv) > 3 else ""   # 撮りの札の後ろの字（第 2 ラウンド = r）
ROOT = "C:/xgear_tools/ri1s1c"
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, PICK = os.path.join(HERE, "mk_sheet.py"), os.path.join(HERE, "strip_pick.py")
HQ = ["045", "070", "085", "100", "115", "130", "145", "175", "190", "205", "230", "260"]
HQW = "@0.25,0.05,0.95,0.75"
PW = "@0.30,0.12,0.80,0.62"


def P(d, n):
    p = "%s/shot_%s%s/%s_s_1_start.png" % (ROOT, d, SUF, n)
    assert os.path.exists(p), p
    return p


def sheet(path, cols, w, items):
    subprocess.run([sys.executable, "-X", "utf8", SHEET, path, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)


def pick(d, kind, want):
    r = subprocess.run([sys.executable, "-X", "utf8", PICK, "%s/shot_%s%s" % (ROOT, d, SUF), kind, want], check=True, capture_output=True, text=True, encoding="utf-8").stdout
    out = {}
    for ln in r.splitlines():
        seg, v, w, name, a = ln.split()
        out[(int(seg), float(w))] = (name, float(a))
    return out


def sec(t):
    return "%.2f 秒" % (int(t) / 100.0)


WF, WH = "0.9,1.3,1.5,2.5,5.0,8.3,8.6", "0.3,0.8,1.2,1.5"
pfd, pfn, phd, phn = pick("R1", "f", WF), pick("R2", "f", WF), pick("R1", "h", WH), pick("R2", "h", WH)


def build(d, ver, is_new):
    f, o, seg = ("sf", "fw", 0) if is_new else ("so", "fo", 1)
    h, p = ("hq", "pn") if is_new else ("ho", "po")
    items = ["%s 足元 %s=%s" % (ver, sec(t), P("FC", f + t)) for t in ("060", "090", "110", "128", "145", "160", "200", "500", "843")]
    items += ["%s 16 m 前 %s=%s" % (ver, sec(t), P("FC", o + t)) for t in ("136", "160", "500", "843")]
    items += ["%s 伸び切った杭の拡大 2.00 秒=%s@0.5,0.25,1.0,0.60" % (ver, P("FC", f + "200"))]
    sheet("%s/%s_field_frozen.jpg" % (d, ver), 4, 640, items)
    items = ["%s 昼・赤 1.60 秒=%s" % (ver, P("FC", f + "160")), "%s 昼・青 1.60 秒=%s" % (ver, P("Kdb", f + "160")), "%s 夜・赤 1.60 秒=%s" % (ver, P("Knr", f + "160")),
             "%s コアの結晶（中立）の前=%s" % (ver, P("C0", f + "160")), "%s コアの結晶（赤が制圧）の前=%s" % (ver, P("C1", f + "160"))]
    for lab, pk, rt in (("昼", pfd, "R1"), ("夜", pfn, "R2")):
        for w in (0.9, 1.3, 1.5, 2.5, 5.0, 8.3, 8.6):
            if (seg, w) in pk:
                items.append("%s %s 実時間 %.2f 秒=%s/shot_%s%s/%s.png" % (ver, lab, pk[(seg, w)][1], ROOT, rt, SUF, pk[(seg, w)][0]))
    sheet("%s/%s_field_ctx.jpg" % (d, ver), 4, 640, items)
    sheet("%s/%s_heal_frozen.jpg" % (d, ver), 4, 640, ["%s %s=%s%s" % (ver, sec(t), P("HC", h + t), HQW) for t in HQ])
    items = ["%s 撃って %.2f 秒=%s%s" % (ver, 0.60 + 0.05 * i, P("P2" if not SUF else "P", "%s%03d" % (p, 60 + 5 * i)), PW) for i in range(13)]
    items += ["%s 昼・青=%s%s" % (ver, P("Kdb", h + "130"), HQW), "%s 夜・赤=%s%s" % (ver, P("Knr", h + "130"), HQW)]
    for lab, pk, rt in (("昼", phd, "R1"), ("夜", phn, "R2")):
        for w in (0.3, 0.8, 1.2, 1.5):
            if (seg, w) in pk:
                items.append("%s %s 実時間 %.2f 秒=%s/shot_%s%s/%s.png%s" % (ver, lab, pk[(seg, w)][1], ROOT, rt, SUF, pk[(seg, w)][0], HQW))
    sheet("%s/%s_heal_pulse.jpg" % (d, ver), 5, 520, items)


def wall(path, a, b):
    w0, w1 = "%s/shot_w1/m_006.png" % ROOT, "%s/shot_w1/m_008.png" % ROOT
    m = {"0": w0, "1": w1}
    sheet(path, 2, 960, ["P 全体=%s" % m[a], "Q 全体=%s" % m[b], "P 壁の拡大=%s@0.36,0.27,0.64,0.48" % m[a], "Q 壁の拡大=%s@0.36,0.27,0.64,0.48" % m[b]])


key = []
for ci, (x_new, wa) in enumerate((((True, "1"), (False, "0"), (True, "0")) if SUF else ((False, "0"), (True, "1"), (False, "0"))), 1):
    d = "%s/c%d" % (OUT, ci)
    os.makedirs(d, exist_ok=True)
    build(d, "X", x_new)
    build(d, "Y", not x_new)
    wall(d + "/wall_PQ.jpg", wa, "1" if wa == "0" else "0")
    key.append("c%d: X = %s・Y = %s ｜ 壁 P = 口 %s・Q = 口 %s" % (ci, "段 1c" if x_new else "段 1b", "段 1b" if x_new else "段 1c", wa, "1" if wa == "0" else "0"))
d = OUT + "/adv"
os.makedirs(d, exist_ok=True)
build(d, "V", True)
sheet(d + "/V_extra.jpg", 4, 640, ["V 1.5 倍 %s=%s%s" % (sec(t), P("HC", "hk" + t), HQW) for t in ("100", "130", "205")]
      + ["V 壁（Q）全体=%s/shot_w1/m_008.png" % ROOT, "V 壁（Q）の拡大=%s/shot_w1/m_008.png@0.36,0.27,0.64,0.48" % ROOT,
         "V 予告の拡大 1.10 秒=%s@0.0,0.30,0.5,0.62" % P("FC", "sf110")])
io.open(KEY, "w", encoding="utf-8").write("\n".join(key) + "\n")
print("\n".join(key))
print("実時間の拾い: 場 昼 %d・夜 %d ｜ 弾 昼 %d・夜 %d" % (len(pfd), len(pfn), len(phd), len(phn)))
