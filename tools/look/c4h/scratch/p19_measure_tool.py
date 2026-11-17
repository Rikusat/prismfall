# -*- coding: utf-8 -*-
# C-4H p19: tools/xgear_cc_measure.py が C-4H の行を読めなくなっていた（私の変更で黙って壊れた）のを直す。
#   ① 旋回の点 = 「role=X mode=N t=」（C-4H）も読む。円の当てはめは（役割 × 点）ごと
#   ② 旋回 = 「旋回 role=X 点=Y 定常 … 設計: 速さ … ・半径 R m（横すべり込みの式。横すべり無しの式 = R0 m …）」も読む。判定 = 設計（横すべり込み）±5%（前の書式 = 前のまま ±10%）
#   ③ 最高速 = 「最高速 role=X 点=Y 機動 …」も読む
#   ④ 停止時の舵 = 行に「設計: 止まったままの舵の利き … → 向きの変化 X°」があれば、実測（最初の「向きの変化」）を設計と比べる（±0.5° か 3%）。無ければ前のまま（≤ 0.5° = 止まると曲がれない）
#   前の書式の正規表現は 1 文字も変えない（前のログは前と同じに読む）
import io, os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
P = os.path.join(REPO, "tools", "xgear_cc_measure.py")
s = io.open(P, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep('''    # ---- 停止時の舵 ----
    m = [re.search(r"停止時の舵 " + F + r"s 舵いっぱい・ブレーキ: 向きの変化 " + F + r"° ｜ 舵の利きの最大 " + F + r"°/s ｜ 動いた距離 " + F + "m", l) for l in rig]
    m = [x for x in m if x]
    if m:
        for x in m:
            dy = abs(float(x.group(2)))
            ok = dy <= 0.5
            bad += 0 if ok else 1
            print("  停止時の舵（%ss 舵いっぱい・速さ 0）: 向きの変化 %.3f° ｜ 舵の利きの最大 %s°/s ｜ 動いた距離 %sm → %s"
                  % (x.group(1), dy, x.group(3), x.group(4), "✅ 止まっていると曲がれない" if ok else "🔴 曲がった"))
''', '''    # ---- 停止時の舵 ----
    m = [re.search(r"停止時の舵 " + F + r"s 舵いっぱい・ブレーキ: 向きの変化 " + F + r"° ｜ 舵の利きの最大 " + F + r"°/s ｜ 動いた距離 " + F + "m", l) for l in rig]
    m = [x for x in m if x]
    if m:
        for x in m:
            dy = abs(float(x.group(2)))
            # 🔴 C-4H: 挙動の組 1 以降は止まっていても向きを変えられる（設計の値が同じ行に在る）= 実測を設計と比べる。無い行（前のログ・組 0）は前の決まり
            dsg = re.search(r"設計: 止まったままの舵の利き " + F + r"°/s → 向きの変化 " + F + r"°（挙動の組 (\\d+)）", x.string)
            if dsg and float(dsg.group(2)) > 0.5:
                d = abs(float(dsg.group(2)))
                ok = abs(dy - d) <= max(0.5, 0.03 * d)
                verdict = ("✅ 設計どおり向きを変える（設計 %.3f°・挙動の組 %s）" % (d, dsg.group(3))) if ok else ("🔴 設計 %.3f° と違う" % d)
            else:
                ok = dy <= 0.5
                verdict = "✅ 止まっていると曲がれない" if ok else "🔴 曲がった"
            bad += 0 if ok else 1
            print("  停止時の舵（%ss 舵いっぱい・速さ 0）: 向きの変化 %.3f° ｜ 舵の利きの最大 %s°/s ｜ 動いた距離 %sm → %s"
                  % (x.group(1), dy, x.group(3), x.group(4), verdict))
''')

rep('''    turn = [x for x in turn if x]
    pts = {}
    for l in rig:
        x = re.search(r"旋回の点 role=(\\w+) t=" + F + " x=" + F + " y=" + F, l)
        if x:
            pts.setdefault(x.group(1), []).append((float(x.group(2)), float(x.group(3)), float(x.group(4))))
    if turn:''', '''    turn = [x for x in turn if x]
    pts = {}
    for l in rig:
        x = re.search(r"旋回の点 role=(\\w+) t=" + F + " x=" + F + " y=" + F, l)
        if x:
            pts.setdefault(x.group(1), []).append((float(x.group(2)), float(x.group(3)), float(x.group(4))))
    # 🔴 C-4H: 旋回の点に mode（0 = アイドリング前進 / 1 = 最高速 / 2 = ブースト）が入った。前の正規表現は 1 行も読めず、円の当てはめが黙って消えていた
    MODE_NAME = {"0": "アイドリング前進", "1": "最高速", "2": "ブースト"}
    pts4 = {}
    for l in rig:
        x = re.search(r"旋回の点 role=(\\w+) mode=(\\d) t=" + F + " x=" + F + " y=" + F, l)
        if x:
            pts4.setdefault((x.group(1), MODE_NAME.get(x.group(2), x.group(2))), []).append((float(x.group(3)), float(x.group(4)), float(x.group(5))))
    turn4 = [re.search(r"旋回 role=(\\w+) 点=(\\S+) 定常.*前後の速さ " + F + r" m/s・舵の利き " + F + r"°/s → 半径 v/ω = " + F + r" m ｜ 180° に " + F
                       + r"s ｜ 設計: 速さ " + F + r" m/s・舵の利き " + F + r"°/s・半径 " + F + r" m（横すべり込みの式。横すべり無しの式 = " + F
                       + r" m.*｜ 横すべり " + F + r" m/s ｜ 壁 (\\d+)", l) for l in rig]
    turn4 = [x for x in turn4 if x]
    if turn4:
        print("  旋回（C-4H = 役割 × 点）| 前後の速さ | 舵の利き | 半径 v/ω | 円の当てはめ（点・残差）| 設計（横すべり込み）| 円 ÷ v/ω | 判定（2 通りが 3% で合う・設計 ±5%・壁 0）")
        for x in turn4:
            role, pt = x.group(1), x.group(2)
            v, w, r_vw, t180, _dv, _dw, r_d, _r0, slip = [float(x.group(i)) for i in range(3, 12)]
            P4 = pts4.get((role, pt), [])
            tmax = max((p[0] for p in P4), default=0.0)
            sel = [(p[1], p[2]) for p in P4 if p[0] >= 0.4 * tmax]
            fit = fit_circle(sel)
            fs = ("%.2f m（%d 点・%.2f m）" % (fit[2], len(sel), fit[3])) if fit else "—（点が足りない）"
            ok = abs(r_vw / r_d - 1) <= 0.05 and fit is not None and abs(fit[2] / r_vw - 1) <= 0.03 and x.group(12) == "0"
            bad += 0 if ok else 1
            print("    %-9s %-8s | %6.2f m/s | %6.1f °/s | %6.2f m | %-22s | %6.2f m        | %s | %s"
                  % (role, pt, v, w, r_vw, fs, r_d, ("%.3f" % (fit[2] / r_vw)) if fit else "—", "✅" if ok else "🔴"))
    if turn:''')

rep('''    else:
        print("  旋回: 未測定")
''', '''    elif not turn4:
        print("  旋回: 未測定")
''')

rep('''    vm = [re.search(r"最高速 role=(\\w+) 機動 " + F + r"% → 実効 " + F + r" ｜ 設計 " + F + r" m/s ｜ 実測 " + F + r" m/s.*95% に " + F + r"s ｜ 走った距離 " + F + r"m ｜ 壁 (\\d+)", l) for l in rig]''',
    '''    # 🔴 C-4H: 「最高速 role=X 点=Y 機動 …」（点 = 最高速 / ブースト）も読む。点の語は役割の名前の後ろに付けて出す
    vm = [re.search(r"最高速 role=(\\w+) (?:点=\\S+ )?機動 " + F + r"% → 実効 " + F + r" ｜ 設計 " + F + r" m/s ｜ 実測 " + F + r" m/s.*95% に " + F + r"s ｜ 走った距離 " + F + r"m ｜ 壁 (\\d+)", l) for l in rig]''')

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
