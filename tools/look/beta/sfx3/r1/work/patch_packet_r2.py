# -*- coding: utf-8 -*-
"""批評 第 2 ラウンドの材料の足し（第 1 ラウンドの「材料に無い」）:
  ① sets.md に近い組の r_spec・r_env（長さの比 ≤ 1.25 の組 = C8・R10・H10 の線を批評役が自分で読めるように）+ 当てた ↔ 主射撃 5 つの r_spec
  ② loops.md に「継ぎ目を跨ぐ 400 ms の跳び dB」（L1 の後半 = 第 1 ラウンドは 2 周の流れ全体の最大しか無かった）
  ③ items.md に「小スピーカーの後の大きさ LUFS（段）」（H12 = 180 Hz の高域通過の後のファイルの大きさ）"""
import sys

p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\audio\xgear_sfx_packet3.py"
s = open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    n = s.count(a)
    if n != 1:
        print("MISMATCH", n, repr(a[:80]))
        sys.exit(1)
    s = s.replace(a, b)


rep('''    return {"低音の持続 ms": J3.low_hold_ms(yn, fs), "純音の線の高さの変わり oct": g, "300Hz 下の重心 Hz": J3.low_centroid(yn, fs)}''',
    '''    return {"低音の持続 ms": J3.low_hold_ms(yn, fs), "純音の線の高さの変わり oct": g, "300Hz 下の重心 Hz": J3.low_centroid(yn, fs),
            "小スピーカーの後の大きさ LUFS（段）": J3.hpf_lufs(y, fs)}''')
rep('''    seam = float(abs(y[0] - y[-1]) / (np.mean(np.abs(np.diff(y))) + 1e-12))
    return {''', '''    seam = float(abs(y[0] - y[-1]) / (np.mean(np.abs(np.diff(y))) + 1e-12))
    n4 = int(0.4 * fs)
    sj = abs(20 * math.log10(float(np.sqrt(np.mean(y[-n4:] ** 2))) + 1e-12) - 20 * math.log10(float(np.sqrt(np.mean(y[:n4] ** 2))) + 1e-12))
    return {"継ぎ目を跨ぐ 400ms の跳び dB": sj, ''')
rep('''    return rows


def main():''', '''    # 近い組（基準 v1 C8 の「近すぎる」= r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25・家族の組を除く）= 長さの比 ≤ 1.25 の組の r_spec・r_env
    MP = {n: A1.mel_profile(*Y[n]) for n in Y if n not in J3.LOOPS}
    EV = {n: A1.env600(*Y[n]) for n in Y if n not in J3.LOOPS}

    def lab(n):
        return kind_of(S3.get(n) or S2.get(n) or S1.get(n) or {"label": n})

    def near(x, z):
        rs = float(np.corrcoef(MP[x], MP[z])[0, 1])
        re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
        dx, dz = len(Y[x][0]) / Y[x][1], len(Y[z][0]) / Y[z][1]
        return rs, re_, max(dx, dz) / max(1e-6, min(dx, dz))
    cand = []
    for ns in list(J3.GROUPS.values()) + list(A1.SETS.values()):
        ns = [x for x in ns if x in MP]
        cand += [(ns[i], ns[j]) for i in range(len(ns)) for j in range(i + 1, len(ns))]
    rest = [n for n in MP if n in J3.GROUP_OF]
    core = [n for n in MP if n not in J3.GROUP_OF]
    cand += [(a_, b_) for a_ in rest for b_ in core]
    seen, near_rows = set(), []
    for a_, b_ in cand:
        k = frozenset((a_, b_))
        if a_ == b_ or k in seen or k in A1.FAMILY:
            continue
        seen.add(k)
        rs, re_, dr = near(a_, b_)
        if dr <= 1.25:
            near_rows.append((min(rs / 0.95, re_ / 0.90), lab(a_), lab(b_), rs, re_, dr))
    near_rows.sort(key=lambda r: -r[0])
    nbad = sum(1 for r in near_rows if r[3] >= 0.95 and r[4] >= 0.90)
    rows.append(("近い組（長さの比 ≤ 1.25 の組 %d のうち近いほうから 15・線 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 で近すぎる = %d 組）" % (len(near_rows), nbad),
                 "<br>".join("%s ↔ %s: r_spec %.3f・r_env %.3f・長さの比 %.2f" % (r[1], r[2], r[3], r[4], r[5]) for r in near_rows[:15])))
    if "hit_dealt" in MP:
        rows.append(("H10 当てた ↔ 主射撃 5 つ（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）", "<br>".join("当てた ↔ %s: r_spec %.3f・長さの比 %.2f" % ((lab(n),) + tuple(near("hit_dealt", n)[i] for i in (0, 2))) for n in J2.SHOTS5 if n in MP)))
    return rows


def main():''')
rep('''        L = ["# ループ（%d 個）" % len(rows_l), "", "- 数の意味と線 = CRITERIA3.md §5（L1〜L9）。継ぎ目の比 = 尻 → 頭の跳び ÷ 普段の 1 標本の差。400ms の跳び = 2 周つないだ流れの隣の 400 ms の大きさの差の最大。", "",''',
    '''        L = ["# ループ（%d 個）" % len(rows_l), "", "- 数の意味と線 = CRITERIA3.md §5（L1〜L9）。継ぎ目の比 = 尻 → 頭の跳び ÷ 普段の 1 標本の差。400ms の跳び = 2 周つないだ流れの隣の 400 ms の大きさの差の最大。継ぎ目を跨ぐ 400ms の跳び = 尻の 400 ms と頭の 400 ms の大きさの差（L1 の後半 ≤ 2 dB）。", "",''')
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
