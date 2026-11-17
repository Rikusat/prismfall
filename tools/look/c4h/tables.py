# -*- coding: utf-8 -*-
"""C-4H: 報告の表を UE のログから作る（数は手で写さない）。

  py -3 -X utf8 tools/look/c4h/tables.py <ログの置き場 = scratch の c4h> > tools/look/c4h/tables.txt
  読むログ（置き場の下の <名前>/XGear5.log）:
    盤面 A の全段  f_a9_r0 / f_a9_r1 / f_a9_r2 / f_a9_r3（無ければ m_a9_r<n>_b0）
    盤面 B        m_r5_r<n>_b<b>（経路）・m_s10_r<n>_b1・m_s13_r<n>_b1（坂・橋）・m_e12_r<n>_b<b>（縁）・m_c15_r<n>_b<b>（コアの内部）
  行が無い物は「未測定」と出す。
"""
import io, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from xgear_cc_measure import fit_circle   # 🔴 旋回半径の独立の測り = 軌跡の点（[CC-RIG] 旋回の点 の x・y）に円を当てはめる（設計の関数を通らない）

F = r'(-?\d+(?:\.\d+)?)'
ROLES = ["ASSAULT", "DEFENDER", "SUPPORT", "OPERATOR"]
SETS = [0, 1, 2, 3]


def rd(d, name):
    p = os.path.join(d, name, "XGear5.log")
    if not os.path.exists(p):
        return None
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines()


def a9(d, n):
    for nm in ("f_a9_r%d" % n, "m_a9_r%d_b0" % n):
        L = rd(d, nm)
        if L and any("[CC-RIG] 全段" in l for l in L):
            return L, nm
    return None, ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = sys.argv[1]
    A = {n: a9(d, n) for n in SETS}
    print("# C-4H の表（ログから）\n")
    print("読んだログ（盤面 A の全段）: " + " / ".join("組 %d = %s" % (n, A[n][1] or "未測定") for n in SETS) + "\n")

    # ---- 1. 組の名前と式の数 ----
    print("## 1. 組（[CC-HAND] の行）")
    for n in SETS:
        L = A[n][0]
        if not L:
            print("組 %d: 未測定" % n); continue
        m = [l for l in L if "[CC-HAND] 起動" in l]
        if m:
            print("- " + m[0].split("[CC-HAND] 起動 ｜ ", 1)[1])
        e = [l for l in L if "[CC-HAND] エイム" in l]
        if e:
            print("  - " + e[0].split("[CC-HAND] ", 1)[1])
    print()

    # ---- 2. 旋回半径 ----
    print("## 2. 旋回半径 m（実測 = 合計の速さ ÷ 舵の利き・後ろ 6 割の平均 ｜ 式 = 横すべり込み ｜ 円 = 軌跡の点に当てはめた円 = 独立の測り）\n")
    PT = ["アイドリング前進", "最高速", "ブースト"]
    turn = {}
    for n in SETS:
        L = A[n][0] or []
        for l in L:
            x = re.search(r"旋回 role=(\w+) 点=(\S+) .*舵の利き " + F + r"°/s → 半径 v/ω = " + F + r" m ｜ 180° に " + F + r"s ｜ 設計: 速さ " + F + r" m/s・舵の利き " + F + r"°/s・半径 " + F + r" m（横すべり込みの式。横すべり無しの式 = " + F + r" m.*壁 (\d+) 回", l)
            if x:
                turn[(n, x.group(1), x.group(2))] = dict(w=float(x.group(3)), r=float(x.group(4)), t180=float(x.group(5)), v=float(x.group(6)), rd=float(x.group(8)), r0=float(x.group(9)), wall=int(x.group(10)))
    MODE = {"0": "アイドリング前進", "1": "最高速", "2": "ブースト"}
    for n in SETS:
        P4 = {}
        for l in (A[n][0] or []):
            x = re.search(r"旋回の点 role=(\w+) mode=(\d) t=" + F + " x=" + F + " y=" + F, l)
            if x:
                P4.setdefault((x.group(1), MODE[x.group(2)]), []).append((float(x.group(3)), float(x.group(4)), float(x.group(5))))
        for (role, pt), P in P4.items():
            tmax = max(p[0] for p in P)
            fit = fit_circle([(p[1], p[2]) for p in P if p[0] >= 0.4 * tmax])
            if (n, role, pt) in turn and fit:
                turn[(n, role, pt)]["circ"] = fit[2]
    for pt in PT:
        print("### %s" % pt)
        print("| 組 | " + " | ".join("%s 速さ m/s・実測 / 式（差）・180° 秒・円" % r[:1] for r in ROLES) + " |")
        print("|---|" + "---|" * 4)
        for n in SETS:
            cells = []
            for r in ROLES:
                t = turn.get((n, r, pt))
                cells.append("%.1f・%.2f / %.2f（%+.1f%%）・%.2f・円 %s" % (t["v"], t["r"], t["rd"], (t["r"] / t["rd"] - 1) * 100, t["t180"], ("%.2f" % t["circ"]) if "circ" in t else "—") if t else ("—" if (n == 0 and pt == "ブースト") else "未測定"))
            print("| %d | " % n + " | ".join(cells) + " |")
        print()
    walls = sum(t["wall"] for t in turn.values())
    print("旋回の間の壁: 計 %d 回（%d 行）\n" % (walls, len(turn)))
    cr = [t["circ"] / t["r"] for t in turn.values() if "circ" in t]
    print(("円 ÷ 実測（v/ω）: %d 行・%.3f〜%.3f（軌跡の位置の列から測る = 設計の関数を通らない測りと 2 通りで合う）\n" % (len(cr), min(cr), max(cr))) if cr else "円: 🔴 旋回の点が読めない\n")

    # ---- 3. 最高速・加速・止まったままの舵 ----
    print("## 3. 最高速 m/s（実測 = 0.5 秒の移動距離の最大 ｜ 設計）・95% までの秒\n")
    print("| 組 | " + " | ".join("%s 最高速 実測 / 設計（95%% 秒）・ブースト 実測 / 設計" % r[:1] for r in ROLES) + " |")
    print("|---|" + "---|" * 4)
    for n in SETS:
        L = A[n][0] or []
        vm = {}
        for l in L:
            x = re.search(r"最高速 role=(\w+) 点=(\S+) .*設計 " + F + r" m/s ｜ 実測 " + F + r" m/s.*95% に " + F + r"s", l)
            if x:
                vm[(x.group(1), x.group(2))] = (float(x.group(3)), float(x.group(4)), float(x.group(5)))
        cells = []
        for r in ROLES:
            c, b = vm.get((r, "最高速")), vm.get((r, "ブースト"))
            cells.append((("%.2f / %.2f（%.2f）" % (c[1], c[0], c[2])) if c else "未測定") + "・" + (("%.2f / %.2f" % (b[1], b[0])) if b else "—"))
        print("| %d | " % n + " | ".join(cells) + " |")
    print()
    print("止まったまま舵いっぱい（ブレーキ・3 秒）:")
    for n in SETS:
        L = A[n][0] or []
        for l in L:
            x = re.search(r"停止時の舵 .*向きの変化 " + F + r"° ｜ 舵の利きの最大 " + F + r"°/s .*設計: 止まったままの舵の利き " + F + r"°/s → 向きの変化 " + F + "°", l)
            if x:
                print("- 組 %d: 向きの変化 %s°（式 %s°）・舵の利き %s °/s（式 %s）" % (n, x.group(1), x.group(4), x.group(2), x.group(3)))
    print()

    # ---- 4. ブーストの計器 ----
    print("## 4. ブーストの計器（段 16・押し続けて切れるまで / 切れてから満になるまで 秒: 実測 / 設計）\n")
    print("| 組 | " + " | ".join("%s 切れるまで・満になるまで" % r[:1] for r in ROLES) + " | 判定 |")
    print("|---|" + "---|" * 5)
    for n in SETS:
        L = A[n][0] or []
        e, f = {}, {}
        for l in L:
            x = re.search(r"\[CC-BOOST-RIG\] \S+ 役割 (\w+): 押し続けて切れるまで " + F + r" 秒（設計 " + F + " 秒", l)
            if x: e[x.group(1)] = (x.group(2), x.group(3))
            x = re.search(r"\[CC-BOOST-RIG\] \S+ 役割 (\w+): 切れてから満になるまで " + F + r" 秒（設計 = 待ち " + F + r" \+ 回復 " + F + " = " + F + " 秒", l)
            if x: f[x.group(1)] = (x.group(2), x.group(5))
        v = [l for l in L if "[CC-BOOST-RIG] 判定" in l]
        if not e:
            print("| %d | " % n + " | ".join(["—" if n == 0 else "未測定"] * 4) + " | %s |" % ("ブースト無し" if n == 0 else "未測定")); continue
        print("| %d | " % n + " | ".join(("%s / %s・%s / %s" % (e[r] + f[r])) if r in e and r in f else "未測定" for r in ROLES) + " | %s |" % (v[-1].split("判定 ", 1)[1][:28] if v else "未測定"))
    print()

    # ---- 5. 到達（盤面 B）----
    print("## 5. 到達の秒（盤面 B・役割 ASSAULT・止まった所から）: 青 / 赤\n")
    cols = [(0, 0), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)]
    R = {}
    order = []
    for (n, b) in cols:
        L = rd(d, "m_r5_r%d_b%d" % (n, b)) or []
        for l in L:
            x = re.search(r"到達 route=(\w+) team=(\w): (\S+) " + F + r"s ｜ 道のり " + F + r"m ｜ 平均 " + F + r" m/s ｜ 壁 (\d+) 回", l)
            if x:
                R[(n, b, x.group(1), x.group(2))] = (x.group(3), float(x.group(4)), float(x.group(5)), int(x.group(7)))
                if x.group(1) not in order: order.append(x.group(1))
    print("| 経路 | " + " | ".join("組 %d%s" % (n, "・ブースト" if b else "") for n, b in cols) + " |")
    print("|---|" + "---|" * len(cols))
    for rt in order:
        cells = []
        for (n, b) in cols:
            a, bb = R.get((n, b, rt, "A")), R.get((n, b, rt, "B"))
            cells.append(("%.2f / %.2f%s" % (a[1], bb[1], "" if (a[0] == "✅" and bb[0] == "✅") else " 🔴")) if a and bb else "未測定")
        print("| %s | " % rt + " | ".join(cells) + " |")
    print()
    print("壁に当たった回数（青 / 赤・0 でない経路だけ）:")
    for (n, b) in cols:
        w = ["%s %d / %d" % (rt, R[(n, b, rt, "A")][3], R[(n, b, rt, "B")][3]) for rt in order if (n, b, rt, "A") in R and (n, b, rt, "B") in R and (R[(n, b, rt, "A")][3] or R[(n, b, rt, "B")][3])]
        print("- 組 %d%s: %s" % (n, "・ブースト" if b else "", "・".join(w) if w else "0"))
    print()
    # 定石の秒
    print("### 中州の定石の秒（上の表からの足し算）")
    print("| 列 | コアへ直行 center | 自陣のサブ経由 sub_own + sub_core | 回り道の差 | コア → 相手のサブ core_sub_enemy | 往復 |")
    print("|---|---|---|---|---|---|")
    for (n, b) in cols:
        g = lambda rt: R.get((n, b, rt, "A"))
        if g("center") and g("sub_own") and g("sub_core") and g("core_sub_enemy"):
            via = g("sub_own")[1] + g("sub_core")[1]
            print("| 組 %d%s | %.2f | %.2f + %.2f = %.2f | +%.2f | %.2f | %.2f |" % (n, "・ブースト" if b else "", g("center")[1], g("sub_own")[1], g("sub_core")[1], via, via - g("center")[1], g("core_sub_enemy")[1], 2 * g("core_sub_enemy")[1]))
        else:
            print("| 組 %d%s | 未測定 |" % (n, "・ブースト" if b else ""))
    print()

    # ---- 6. 坂・橋・コアの内部・縁 ----
    print("## 6. 坂の周回・橋の周回・コアの内部・縁（盤面 B・10 機）\n")
    print("| ラン | 総括 |")
    print("|---|---|")
    for n in SETS:
        for kind, nm in (("坂 1 回目・ブースト", "m_s10_r%d_b1" % n), ("橋 2 回目・ブースト", "m_s13_r%d_b1" % n)):
            L = rd(d, nm)
            if not L:
                continue
            x = None
            for l in L:
                y = re.search(r"総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回.*落下 (\d+) 回・区間が進まない (\d+) 回.*周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回.*最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s.*継ぎ目の超過 最大 ([-\d.]+)cm・2cm 超 (\d+) フレーム", l)
                if y: x = y
            dr = [re.search(r"落差 ([\d.]+)m を ([\d.]+) 秒", l) for l in L if "[CC-DROP] 降下 " in l]
            dr = [q for q in dr if q]
            bs = [re.search(r"点火 (\d+) 回・計 ([\d.]+) 秒", l) for l in L if "[CC-BOOST] 坂の周回" in l]
            bs = [q for q in bs if q]
            if x:
                print("| 組 %d %s | stall %s・落下 %s・進まない %s ｜ 周回 最少 %s / 平均 %s ｜ 最高速 %s・下位 10%% %s m/s ｜ 継ぎ目 %scm（2cm 超 %s）%s%s |" % (
                    n, kind, x.group(3), x.group(4), x.group(5), x.group(6), x.group(7), x.group(8), x.group(9), x.group(10), x.group(11),
                    (" ｜ 降下 %d 回・落差 %s〜%s m・%s〜%s 秒" % (len(dr), min(q.group(1) for q in dr), max(q.group(1) for q in dr), min(q.group(2) for q in dr), max(q.group(2) for q in dr))) if dr else "",
                    (" ｜ 点火 %s 回・%s 秒" % bs[-1].groups()) if bs else ""))
            else:
                print("| 組 %d %s | 🔴 総括の行が無い |" % (n, kind))
        for b in (0, 1):
            L = rd(d, "m_c15_r%d_b%d" % (n, b))
            if not L:
                continue
            for l in L:
                y = re.search(r"\[CC-CORE\] 総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回（\d+ 機）・落下 (\d+) 回・区間が進まない (\d+) 回（\d+ 機）｜ 周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回 ｜ 壁 (\d+) 回 ｜ 最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s・最低 ([-\d.]+) m/s（標本 \d+）｜ 旋回半径 平均 ([\d.]+)m / 最小 ([\d.]+)m", l)
                if y:
                    print("| 組 %d コアの内部%s | stall %s・落下 %s・進まない %s ｜ 周回 最少 %s / 平均 %s ｜ 壁 %s 回 ｜ 最高速 %s・下位 10%% %s m/s ｜ 旋回半径 最小 %s m |" % (
                        n, "・ブースト" if b else "", y.group(3), y.group(4), y.group(5), y.group(6), y.group(7), y.group(8), y.group(9), y.group(10), y.group(13)))
    print()
    print("### 縁（外環の落下止め・全開・舵なし）: 当たる前の速さ m/s → 1 秒の内に保った割合 %")
    print("| ラン | 外縁 10° / 20° / 30° / 45° / 60° | 内縁 | 落下 |")
    print("|---|---|---|---|")
    for n in SETS:
        for b in (0, 1):
            L = rd(d, "m_e12_r%d_b%d" % (n, b))
            if not L:
                continue
            rows = {}
            fall = "?"
            for l in L:
                m = re.search(r"\[CC-EDGE\] 機体 (\S+) ｜ (外縁|内縁) へ\s*(\d+)°.*当たる前 (-?[\d.]+) → 1 秒の内の最小 (-?[\d.]+) m/s（保った割合 (-?\d+)%）", l)
                if m:
                    rows.setdefault(m.group(2), {})[int(m.group(3))] = ("届かず" if "届かなかった" in l else "%s → %s%%" % (m.group(4), m.group(6)))
                m = re.search(r"\[CC-EDGE\] 総括 .*落下 (\d+) 回", l)
                if m: fall = m.group(1)
            fmt = lambda k: " / ".join(rows.get(k, {}).get(a, "—") for a in (10, 20, 30, 45, 60))
            print("| 組 %d%s | %s | %s | %s |" % (n, "・ブースト" if b else "", fmt("外縁"), fmt("内縁"), fall))
    print()

    # ---- 7. キー・エイム ----
    print("## 7. 実キーの経路・エイムのリグ（盤面 A の全段）\n")
    for n in SETS:
        L = A[n][0] or []
        k = [l.split("[CC-KEY-RIG] ", 1)[1][:80] for l in L if "[CC-KEY-RIG] 判定" in l]
        a = [l.split("[CC-AIM-RIG] ", 1)[1][:90] for l in L if "[CC-AIM-RIG] 判定" in l]
        print("- 組 %d: キー = %s ｜ エイム = %s" % (n, k[-1] if k else "未測定", a[-1] if a else "未測定"))
    print()
    print("### エイムの行（組ごと）")
    for n in SETS[1:]:
        L = A[n][0] or []
        print("組 %d:" % n)
        for l in L:
            if "[CC-AIM-RIG] ✅" in l or "[CC-AIM-RIG] 🔴" in l:
                print("  - " + l.split("[CC-AIM-RIG] ", 1)[1])
    print()


main()
