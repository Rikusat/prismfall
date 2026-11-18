# -*- coding: utf-8 -*-
"""C-4H 段 8: 機体の発光とチーム色（青・赤）のぶつかりを、色見本の列（xgear.CCColorRow 2 = 出撃点の前に同じ機体を 4 機・灯 = 青の候補 3 + 赤・止めた姿）で測る。
   前の版の tools/look/c4h/audit/operator_glow.py（OPERATOR の橙）を、状態ごとに役割を替える形へ広げた物。

撮り方（1 本 = 1 ジョブ・同じランの中で役割を替える）= run_color_row.sh:
  状態 A = ASSAULT（対照）/ B1 = DEFENDER（新しい・青の発光）/ B2 = SUPPORT（新しい・黄緑）/ B3 = JAMMER（前のディフェンダー）/ B4 = OPERATOR（参考）/ A2 = ASSAULT（取り直し = 計器の揺れ）
  py -3 -X utf8 color_row_measure.py <枚の dir（XGear5.log と frame_*_cr_*.png）>

🔴 決まり（測る前に書いた）:
  ・数える画素 = 機体の窓の中の「明るく彩度のある画素」（S ≥ 0.35・V ≥ 0.45・トーンマップの後の sRGB）= 前の版と同じ。
  ・帯: 青 180〜260° / 赤 290〜360° と 0〜20°（描かれた赤はピンク寄り = 段 7 の測り）/ 黄緑 60〜150° / 暖色 20〜60°。
  ・ぶつかり = 赤の灯の機体の窓で「青の帯 % ≥ 赤の帯 %」= 赤チームの機体が青く読める。逆（青の灯の機体で赤 ≥ 青）も出す。
  ・対照 = ASSAULT の列（A）・計器の揺れ = A と A2 の差（どの帯も 3 点以内のはず）。
  ・止めた姿 = 軌跡（チーム色の光の筋）が出ない = ぶつかりがいちばん強く出る場面。走る姿は測っていない（未測定）。
  ・🔴 色の見分けの最後は Ric の目（docs/59 C-70 = 機械の合否にしない）。
"""
import colorsys
import glob
import io
import math
import os
import re
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SHIP = re.compile(r"\[CC-COLOR\] 機体 i=(\d+) px=\S+ top=\S+ bot=\S+ view=(\d+)x(\d+) on=\d role=(\d) key=(\S+) rgb=([\d.]+),([\d.]+),([\d.]+) "
                  r"ext_m=([\d.]+),([\d.]+),([\d.]+) w=([-\d.]+),([-\d.]+),([-\d.]+)")
STATE = re.compile(r"\[CC-FRAME\] A/B → (A2?|B\d+): ")
CAM = re.compile(r"\[CC-FRAME\] 框 \d+/\d+ name=cr kind=aerial file=(\S+) ｜ cam map=\(([-\d.]+),([-\d.]+),([-\d.]+)\) yaw=([-\d.]+) pitch=([-\d.]+) fov=([\d.]+) view=(\d+)x(\d+)")
ROLE = {0: "ASSAULT", 1: "DEFENDER", 2: "SUPPORT", 3: "OPERATOR", 4: "JAMMER"}
# 🔴 測った後の直し（名指し）: 1 回目は赤 = 290° 以上（段 7 の状態の色に合わせた帯）= 対照のアサルト・オペレーターの機体そのものの発光（マゼンタ・橙）を赤に数えた
#    → マゼンタ（290〜330°）と赤（330〜20°）を分けた。ぶつかりの決まり = 赤の灯の機体で「青 ≥ 赤（330〜20°）」
BANDS = (("青", lambda h: 180 <= h <= 260), ("紫", lambda h: 260 < h < 290), ("マゼンタ", lambda h: 290 <= h < 330), ("赤", lambda h: h >= 330 or h <= 20),
         ("暖色", lambda h: 20 < h < 60), ("黄緑", lambda h: 60 <= h <= 150))


def project(cam, p):
    x, y, z, yaw, pit, fov, vw, vh = cam
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pit)), math.sin(math.radians(pit))
    f = (cp * cy, cp * sy, sp)
    r = (sy, -cy, 0.0)
    u = (-sp * cy, -sp * sy, cp)
    d = (p[0] - x, p[1] - y, p[2] - z)
    df = sum(a * b for a, b in zip(d, f))
    if df <= 0.01:
        return None
    k = (vw / 2.0) / math.tan(math.radians(fov / 2.0))
    return (vw / 2.0 + k * sum(a * b for a, b in zip(d, r)) / df, vh / 2.0 - k * sum(a * b for a, b in zip(d, u)) / df)


def box_of(cam, sh):
    cx, cy_, cz = sh["w"]
    ex, ey, ez = sh["ext"]
    pts = [project(cam, (cx + a * ex, cy_ + b * ey, cz + c * ez)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    pts = [q for q in pts if q]
    return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)) if len(pts) == 8 else None


def stats(im, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)
    n, hs = 0, []
    for r, g, b in im.crop((x0, y0, x1, y1)).getdata():
        n += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if s >= 0.35 and v >= 0.45:
            hs.append(h * 360.0)
    tot = max(1, len(hs))
    return n, len(hs), {k: 100.0 * sum(1 for h in hs if f(h)) / tot for k, f in BANDS}


def main():
    d = sys.argv[1]
    txt = io.open(os.path.join(d, "XGear5.log"), encoding="utf-8", errors="replace").read()
    marks = [(m.start(), m.group(1)) for m in STATE.finditer(txt)]
    # 🔴 取り直しもログでは「A」と書かれる = 2 回目の A を A2 と読む（1 回目は数えていなかった）
    seen_a = 0
    for i_, (pos_, lab_) in enumerate(marks):
        if lab_ == "A":
            seen_a += 1
            if seen_a >= 2:
                marks[i_] = (pos_, "A2")
    if not marks:
        raise SystemExit("🔴 [CC-FRAME] A/B の行が無い")
    out = []

    def P(s=""):
        print(s)
        out.append(s)

    res = {}
    for k, (pos, lab) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(txt)
        seg = txt[pos:end]
        ships = {}
        for m in SHIP.finditer(seg):
            ships[int(m.group(1))] = dict(role=int(m.group(4)), key=m.group(5), rgb=(float(m.group(6)), float(m.group(7)), float(m.group(8))),
                                          ext=(float(m.group(9)), float(m.group(10)), float(m.group(11))), w=(float(m.group(12)), float(m.group(13)), float(m.group(14))))
        cm = CAM.search(seg)
        if not cm or not ships:
            continue
        cam = tuple(float(cm.group(i)) for i in range(2, 8)) + (int(cm.group(8)), int(cm.group(9)))
        fp = os.path.join(d, cm.group(1))
        if not os.path.exists(fp):
            c = glob.glob(os.path.join(d, "frame_*_cr_%s.png" % lab))
            fp = c[0] if c else None
        if not fp:
            continue
        im = Image.open(fp).convert("RGB")
        rows = []
        for i in sorted(ships):
            sh = ships[i]
            b = box_of(cam, sh)
            if not b:
                continue
            n, ns, bd = stats(im, b)
            team = "赤" if sh["rgb"][0] > sh["rgb"][2] else "青"
            rows.append((i, team, sh, n, ns, bd))
        role = rows[0][2]["role"] if rows else -1
        res.setdefault(lab, (role, rows))
    P("## 機体の発光とチーム色（色見本の列 = 止めた姿・同じ灯・同じ距離）")
    P("| 状態 | 役割（資産の鍵）| 機体（灯）| 窓の画素 | 明るく彩度のある画素 | 青 % | 紫 % | マゼンタ % | 赤 % | 暖色 % | 黄緑 % | ぶつかり |")
    for lab in ("A", "B1", "B2", "B3", "B4", "A2"):
        if lab not in res:
            continue
        role, rows = res[lab]
        for (i, team, sh, n, ns, bd) in rows:
            clash = ""
            if team == "赤":
                clash = "🔴 赤の灯なのに青 ≥ 赤（青く読める）" if bd["青"] >= bd["赤"] else "赤が勝つ"
            else:
                clash = "🔴 青の灯なのに赤 ≥ 青" if bd["赤"] >= bd["青"] else "青が勝つ"
            P("| %s | %s（%s）| %d（%s・%.2f,%.2f,%.2f）| %d | %d | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %s |" % (
                lab, ROLE.get(role, role), sh["key"], i, team, sh["rgb"][0], sh["rgb"][1], sh["rgb"][2], n, ns, bd["青"], bd["紫"], bd["マゼンタ"], bd["赤"], bd["暖色"], bd["黄緑"], clash))
    if "A" in res and "A2" in res:
        a, a2 = res["A"][1], res["A2"][1]
        dmax = 0.0
        for (r1, r2) in zip(a, a2):
            for k_ in ("青", "紫", "マゼンタ", "赤", "暖色", "黄緑"):
                dmax = max(dmax, abs(r1[5][k_] - r2[5][k_]))
        P("計器の揺れ（A と A2 = 同じ ASSAULT の列の撮り直し）: 帯の差の最大 %.1f 点 %s" % (dmax, "✅（3 点以内）" if dmax <= 3.0 else "🔴（3 点を越えた = 枚を疑う）"))
    io.open(os.path.join(d, "color_row.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
