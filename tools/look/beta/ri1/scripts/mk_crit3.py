# -*- coding: utf-8 -*-
"""RI1 段 1b: 批評に出す画を組む（UE なし）。段 1 の最後の版（xgear.CCRiDemoOld 1）と段 1b の版を、同じランの枚で X / Y の札に（批評役ごとに割り当てを逆に）。
  版ごとに 4 枚: field_frozen（同じ秒の止めた姿 6）/ field_ctx（チームの色 × 時刻 4・コアの結晶の前 2・実時間 10）/ heal_frozen（同じ秒 10）/ heal_pulse（1 拍 13・色と時刻 4・実時間 4）
  敵役 = 段 1b の版だけ（+ 砕ける所・大きさ 1.5 倍）。鍵は批評役の読める置き場に書かない。
使い方: py -3 -X utf8 mk_crit3.py <出す dir> <鍵のファイル> <置き場 = C:/xgear_tools/ri1s1b> <場 Lf> <弾 Lh> <1 拍 P> <実時間 昼 R> <実時間 夜 R> <鍵 昼青> <鍵 夜青> <鍵 夜赤> <コア 中立> <コア 制圧>"""
import io
import os
import shutil
import subprocess
import sys

OUT, KEY, ROOT, LF, LH, PP, RD, RN, KDB, KNB, KNR, C0, C1 = sys.argv[1:14]
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET, PICK = os.path.join(HERE, "mk_sheet.py"), os.path.join(HERE, "strip_pick.py")
MOCK = "C:/xgear_tools/ri1s1/mock"
HQ = ["020", "045", "080", "110", "150", "200", "240", "260", "285", "320"]
HQW = "@0.25,0.05,0.95,0.75"
PW = "@0.40,0.12,0.80,0.60"


def P(d, n):
    return "%s/shot_%s/%s_s_1_start.png" % (ROOT, d, n)


def sheet(path, cols, w, items):
    subprocess.run([sys.executable, "-X", "utf8", SHEET, path, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)


def pick(d, kind, want):
    r = subprocess.run([sys.executable, "-X", "utf8", PICK, "%s/shot_%s" % (ROOT, d), kind, want], check=True, capture_output=True, text=True, encoding="utf-8").stdout
    out = {}
    for ln in r.splitlines():
        seg, v, w, name, a = ln.split()
        out[(int(seg), float(w))] = (name, float(a))
    return out


def sec(t):
    return "%.2f 秒" % (int(t) / 100.0)


os.makedirs(OUT, exist_ok=True)
SF_ALL = ["010", "030", "043", "057", "073", "100", "150", "500", "817", "843", "870"]
sheet(OUT + "/mock_field.jpg", 4, 480, ["見本 %s=%s/sf%s.png" % (sec(t), MOCK, t) for t in SF_ALL])
sheet(OUT + "/mock_heal.jpg", 4, 480, ["見本 %s=%s/hq%s.png" % (sec(t), MOCK, t) for t in HQ])
WF, WH = "1.0,2.5,5.0,8.3,8.6", "0.3,0.8,1.2,1.5"
pfd, pfn, phd = pick(RD, "f", WF), pick(RN, "f", WF), pick(RD, "h", WH)


def build(d, ver, is_new):
    f, o, seg = ("sf", "fw150", 0) if is_new else ("so", "fo150", 1)
    h, p = ("hq", "pn") if is_new else ("ho", "po")
    sheet("%s/%s_field_frozen.jpg" % (d, ver), 3, 640,
          ["%s %s=%s" % (ver, sec(t), P(LF, f + t)) for t in ("073", "100", "150", "500", "843")] + ["%s 16 m 前 1.50 秒=%s" % (ver, P(LF, o))])
    items = ["%s 昼・赤=%s" % (ver, P(LF, f + "150")), "%s 昼・青=%s" % (ver, P(KDB, f + "150")), "%s 夜・青=%s" % (ver, P(KNB, f + "150")), "%s 夜・赤=%s" % (ver, P(KNR, f + "150")),
             "%s コアの結晶（中立）の前=%s" % (ver, P(C0, f + "150")), "%s コアの結晶（赤が制圧）の前=%s" % (ver, P(C1, f + "150"))]
    for lab, pk, rt in (("昼", pfd, RD), ("夜", pfn, RN)):
        for w in (1.0, 2.5, 5.0, 8.3, 8.6):
            if (seg, w) in pk:
                items.append("%s %s 実時間 %.2f 秒=%s/shot_%s/%s.png" % (ver, lab, pk[(seg, w)][1], ROOT, rt, pk[(seg, w)][0]))
    sheet("%s/%s_field_ctx.jpg" % (d, ver), 4, 480, items)
    sheet("%s/%s_heal_frozen.jpg" % (d, ver), 4, 480, ["%s %s=%s%s" % (ver, sec(t), P(LH, h + t), HQW) for t in HQ])
    items = ["%s 1 拍 %.2f 秒=%s%s" % (ver, 0.60 + 0.05 * i, P(PP, "%s%03d" % (p, round((0.60 + 0.05 * i) * 100))), PW) for i in range(13)]
    items += ["%s 昼・赤 1.50 秒=%s%s" % (ver, P(LH, h + "150"), HQW), "%s 昼・青=%s%s" % (ver, P(KDB, h + "150"), HQW), "%s 夜・青=%s%s" % (ver, P(KNB, h + "150"), HQW), "%s 夜・赤=%s%s" % (ver, P(KNR, h + "150"), HQW)]
    items += ["%s 実時間 %.2f 秒=%s/shot_%s/%s.png%s" % (ver, phd[(seg, w)][1], ROOT, RD, phd[(seg, w)][0], HQW) for w in (0.3, 0.8, 1.2, 1.5) if (seg, w) in phd]
    sheet("%s/%s_heal_pulse.jpg" % (d, ver), 6, 320, items)


keys = []
for c in (1, 2, 3):
    d = "%s/c%d" % (OUT, c)
    os.makedirs(d, exist_ok=True)
    new_is_x = (c % 2 == 0)   # 批評役 1・3 = X が段 1・Y が段 1b / 批評役 2 = X が段 1b・Y が段 1
    keys.append("c%d: X = %s・Y = %s" % (c, "段 1b（今）" if new_is_x else "段 1（前）", "段 1（前）" if new_is_x else "段 1b（今）"))
    build(d, "X", new_is_x)
    build(d, "Y", not new_is_x)
# 敵役 = 段 1b の版だけ（札 V）+ 砕ける所と大きさ 1.5 倍
d = OUT + "/adv"
os.makedirs(d, exist_ok=True)
build(d, "V", True)
sheet(d + "/V_extra.jpg", 4, 480,
      ["V 砕ける 8.30 秒=%s" % P(LF, "fw830"), "V 砕ける 8.43 秒=%s" % P(LF, "fw843"), "V 砕ける 8.55 秒=%s" % P(LF, "fw855"), "V 相手チームの色=%s" % P(LF, "ff150")]
      + ["V 弾 大きさ 1.5 倍 %s=%s%s" % (sec(t), P(LH, "hk" + t), HQW) for t in ("080", "110", "150", "260")])
io.open(KEY, "w", encoding="utf-8").write("\n".join(keys) + "\n")
print("ok", OUT)
