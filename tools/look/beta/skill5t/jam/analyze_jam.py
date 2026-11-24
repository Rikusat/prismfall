# -*- coding: utf-8 -*-
"""ジャマーの原因の切り分け（parse_jam.py の出力を読む）。
   py -3 -X utf8 analyze_jam.py > report.txt"""
import collections
import io
import json
import math
import os
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
HPMAX = [800.0, 1600.0, 1100.0, 1400.0, 1150.0]
RANGE = [110.0, 90.0, 100.0, 120.0, 45.0]
RN = "ADSOJ"
DT = 0.1
WIN = 6.0      # Q・F の窓（分身とミラージュの 6 秒）
PCW = 3.0      # 透明を解いた後の窓


def load(n):
    rows = [json.loads(l) for l in io.open(os.path.join(HERE, "out", n + ".jsonl"), encoding="utf-8") if l.strip()]
    for m in rows:
        m["dig"] = [(t, {int(k): v for k, v in row.items()}) for (t, row) in m["dig"]]   # JSON は鍵を文字にする = 数へ戻す
    return rows


def mean(v):
    return st.mean(v) if v else float("nan")


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def dead_intervals(m, i, tend):
    ds = sorted(t for (t, v, tm, k, w) in m["kill"] if v == i)
    rs = sorted(t for (t, p, tm) in m["resp"] if p == i)
    out = []
    for td in ds:
        tr = next((r for r in rs if r > td), tend)
        out.append((td, tr))
    return out


def cloak_intervals(m, i, tlim):
    ev = sorted([(t, 0, "") for (t, p) in m["cin"] if p == i] + [(t, 1, why) for (t, p, why) in m["cout"] if p == i])
    out = []
    cur = None
    for t, kind, why in ev:
        if t >= tlim:
            break
        if kind == 0:
            if cur is not None:
                out.append((cur, t, "次の入"))
            cur = t
        else:
            if cur is not None:
                out.append((cur, t, why))
                cur = None
    if cur is not None:
        out.append((cur, tlim, "上限で打ち切り"))
    return out


def mark(arr, a, b, val):
    nb = len(arr)
    ia = max(0, int(a / DT))
    ib = min(nb, int(math.ceil(b / DT)))
    for k in range(ia, ib):
        arr[k] = val


def main():
    batches = ["k5t_b272", "k5t_on2", "k5t_on3", "k5t_on4"]
    data = {b: load(b) for b in batches}
    R = {}
    for b in batches:
        rows = data[b]
        agg = collections.defaultdict(lambda: collections.defaultdict(float))
        lists = collections.defaultdict(list)
        for m in rows:
            res = m["res"]
            bots = res["bots"]
            tend = float(res["t"])
            nb = int(tend / DT) + 1
            tlim = m["alt_cap_t"] if m["alt_cap_t"] else tend
            names = {bt["name"]: i for i, bt in enumerate(bots)}
            jam = [i for i, bt in enumerate(bots) if bt["role"] == 4]
            # ---- 成績（結果の行）----
            for i, bt in enumerate(bots):
                r = bt["role"]
                a = agg["role%d" % r]
                a["n"] += 1
                for k in ("k", "a", "d", "dmg", "heal", "cap", "alive", "stuck", "idle", "blocked", "useq", "usee", "usef"):
                    a[k] += bt.get(k, 0)
                for oi, s in enumerate(bt["obj"]):
                    a["obj%d" % oi] += s
            # ---- 生きている刻み ----
            alive = {}
            for i in range(len(bots)):
                arr = [True] * nb
                for (td, tr) in dead_intervals(m, i, tend):
                    mark(arr, td, tr, False)
                alive[i] = arr
            # ---- ジャマー: 窓の分類（F > 透明 > 透明の後 > Q > 基）----
            hit_by = collections.defaultdict(list)   # attacker idx → t
            hit_on = collections.defaultdict(list)   # victim idx → t
            for (t, vn, an) in m["hit"]:
                if an in names:
                    hit_by[names[an]].append(t)
                if vn in names:
                    hit_on[names[vn]].append(t)
            for i in jam:
                cat = ["B"] * nb
                fts = [x[0] for x in m["f"] if x[1] == i] + [x[0] for x in m["fold"] if x[1] == i]
                qts = [x[0] for x in m["q"] if x[1] == i]
                cis = cloak_intervals(m, i, tlim)
                for t in qts:
                    mark(cat, t, t + WIN, "Q")
                for (a0, a1, why) in cis:
                    mark(cat, a1, a1 + PCW, "PC")
                for (a0, a1, why) in cis:
                    mark(cat, a0, a1, "C")
                for t in fts:
                    mark(cat, t, t + WIN, "F")
                klim = int(tlim / DT)
                for k in range(nb):
                    if not alive[i][k]:
                        continue
                    c = cat[k] if k < klim else "X"
                    agg["jamcat"]["sec_" + c] += DT
                for (t, v, tm, kk, w) in m["kill"]:
                    if kk == i:
                        k = min(nb - 1, int(t / DT))
                        c = cat[k] if k < klim else "X"
                        agg["jamcat"]["kill_" + c] += 1
                    if v == i:
                        k = max(0, min(nb - 1, int((t - 0.05) / DT)))
                        c = cat[k] if k < klim else "X"
                        agg["jamcat"]["death_" + c] += 1
                        kr = bots[kk]["role"] if 0 <= kk < len(bots) else -1
                        agg["jam_killer_role"][str(kr)] += 1
                for t in hit_by[i]:
                    k = min(nb - 1, int(t / DT))
                    c = cat[k] if k < klim else "X"
                    agg["jamcat"]["hitby_" + c] += 1
                for t in hit_on[i]:
                    k = min(nb - 1, int(t / DT))
                    c = cat[k] if k < klim else "X"
                    agg["jamcat"]["hiton_" + c] += 1
                # 透明の長さと終わり方
                for (a0, a1, why) in cis:
                    lists["cloak_len"].append(a1 - a0)
                    agg["cloak_end"][why] += 1
                agg["jam"]["cloak_sec_lim"] += sum(a1 - a0 for (a0, a1, why) in cis)
                agg["jam"]["alive_sec_lim"] += sum(DT for k in range(min(nb, klim)) if alive[i][k])
                agg["jam"]["n"] += 1
                # ミラージュの窓に重なる右クリックの透明
                for t in fts:
                    if t + WIN <= tlim:
                        ov = sum(max(0.0, min(a1, t + WIN) - max(a0, t)) for (a0, a1, why) in cis)
                        lists["mirage_overlap"].append(ov / WIN)
                        lists["mirage_cin_in"].append(sum(1 for (a0, a1, why) in cis if t <= a0 < t + WIN))
                for t in qts:
                    if t + WIN <= tlim:
                        ov = sum(max(0.0, min(a1, t + WIN) - max(a0, t)) for (a0, a1, why) in cis)
                        lists["q_overlap"].append(ov / WIN)
            # ---- E の封印の数 ----
            for x in m["e"]:
                agg["pulseN"][str(min(x[2], 3))] += 1
            # ---- 分身の行く末 ----
            for x in m["q"]:
                agg["clone"]["spawn_q"] += x[2]
            for x in m["f"]:
                agg["clone"]["spawn_f"] += x[2]
            for x in m["fold"]:
                agg["clone"]["spawn_fold"] += x[2]
            for (t, own, by) in m["pop"]:
                fts = [y[0] for y in m["f"] if y[1] == own]
                inF = any(f <= t < f + WIN for f in fts)
                agg["clone"]["pop_f" if inF else "pop_q"] += 1
                br = bots[by]["role"] if 0 <= by < len(bots) else -1
                agg["pop_by_role"][str(br)] += 1
            for (t, why) in m["exp"]:
                agg["clone"]["exp_" + why] += 1
            if m["x5t"]:
                agg["x5t"]["n"] += 1
                for k, v in zip(("cin", "csec", "chit", "cfire", "cshot", "chits", "cdmg", "mirage"), m["x5t"]):
                    agg["x5t"][k] += v
                agg["x5t"]["jam_dmg"] += sum(bots[i]["dmg"] for i in jam)
                if len(jam) == 1:
                    lists["clone_share_1jam"].append(m["x5t"][6] / max(1.0, bots[jam[0]]["dmg"]))
            if m["jobs"]:
                agg["jobs"]["popped"] += m["jobs"][0]
                agg["jobs"]["spawned"] += m["jobs"][1]
                agg["jobs"]["marks"] += m["jobs"][2]
            if m["eye"]:
                for k, v in zip(("dseen", "dshot", "rseen", "rshot"), m["eye"]):
                    agg["eye"][k] += v
            # ---- 他の役の技の後の撃破（6 秒）----
            oth = collections.defaultdict(list)
            for (rl, sk, t, p) in m["other"]:
                oth[(p, sk)].append(t)
            for i in jam:
                oth[(i, "Q")] += [x[0] for x in m["q"] if x[1] == i]
                oth[(i, "E")] += [x[0] for x in m["e"] if x[1] == i]
                oth[(i, "F")] += [x[0] for x in m["f"] + m["fold"] if x[1] == i]
            for i, bt in enumerate(bots):
                r = bt["role"]
                kills = [t for (t, v, tm, kk, w) in m["kill"] if kk == i]
                deaths = [t for (t, v, tm, kk, w) in m["kill"] if v == i]
                for sk in ("Q", "E", "F"):
                    ts = oth.get((i, sk), [])
                    if not ts and not (r == 0 and sk == "Q"):
                        pass
                    win = [False] * nb
                    for t in ts:
                        mark(win, t, t + WIN, True)
                    a = agg["conv_%d_%s" % (r, sk)]
                    a["uses"] += len(ts)
                    a["bots"] += 1
                    for k in range(nb):
                        if alive[i][k]:
                            a["sec_in" if win[k] else "sec_out"] += DT
                    for t in kills:
                        a["k_in" if win[min(nb - 1, int(t / DT))] else "k_out"] += 1
                    for t in deaths:
                        a["d_in" if win[max(0, min(nb - 1, int((t - 0.05) / DT)))] else "d_out"] += 1
            # ---- 10 秒ごとの標本（位置と HP）----
            for (td, row) in m["dig"]:
                if td > tend:
                    continue
                kd = min(nb - 1, int(td / DT))
                for i, bt in enumerate(bots):
                    if i not in row or row[i][4]:
                        continue
                    x, y, z, hp, dd = row[i]
                    r = bt["role"]
                    ds = []
                    for j, bj in enumerate(bots):
                        if bj["team"] == bt["team"] or j not in row or row[j][4]:
                            continue
                        xj, yj, zj, hpj, ddj = row[j]
                        ds.append(math.sqrt((x - xj) ** 2 + (y - yj) ** 2 + (z - zj) ** 2))
                    if not ds:
                        continue
                    near = min(ds)
                    a = agg["tick%d" % r]
                    a["n"] += 1
                    a["in_range"] += near <= RANGE[r]
                    a["le25"] += near <= 25.0
                    a["le45"] += near <= 45.0
                    a["le90"] += near <= 90.0
                    a["hp_lt45"] += (hp / HPMAX[r]) < 0.45
                    lists["near%d_%s" % (r, b)].append(near)
                    if r == 4 and td < tlim:
                        cis = cloak_intervals(m, i, tlim)
                        cl = any(a0 <= td < a1 for (a0, a1, why) in cis)
                        fts = [q[0] for q in m["f"] + m["fold"] if q[1] == i]
                        inF = any(f <= td < f + WIN for f in fts)
                        hk = hp / HPMAX[4]
                        aj = agg["jtick"]
                        aj["n"] += 1
                        aj["cloak"] += cl
                        aj["inF"] += inF
                        aj["le45"] += near <= 45.0
                        aj["cloak_le45"] += cl and near <= 45.0
                        aj["cloak_hplt45"] += cl and hk < 0.45
                        aj["cloak_hplt45_le45"] += cl and hk < 0.45 and near <= 45.0
                        aj["hplt45"] += hk < 0.45
                        aj["hplt45_le45"] += hk < 0.45 and near <= 45.0
                        aj["cloak_hpge45"] += cl and hk >= 0.45
                        aj["cloak_hpge45_gt45"] += cl and hk >= 0.45 and near > 45.0
            # ---- 使った瞬間の標本（±0.5 秒に 10 秒ごとの行がある物だけ）----
            digs = m["dig"]

            def at(t, i):
                best = None
                for (td, row) in digs:
                    if abs(td - t) <= 0.5 and i in row and not row[i][4]:
                        best = (td, row)
                        break
                if not best:
                    return None
                td, row = best
                x, y, z, hp, dd = row[i]
                ds = [math.sqrt((x - row[j][0]) ** 2 + (y - row[j][1]) ** 2 + (z - row[j][2]) ** 2) for j, bj in enumerate(bots) if bj["team"] != bots[i]["team"] and j in row and not row[j][4]]
                return (hp / HPMAX[bots[i]["role"]], min(ds) if ds else 1e9)
            for lab, evs in (("Q", [(x[0], x[1]) for x in m["q"]]), ("E", [(x[0], x[1]) for x in m["e"]]), ("F", [(x[0], x[1]) for x in m["f"] + m["fold"]]), ("C", m["cin"])):
                for (t, i) in evs:
                    if i >= len(bots) or bots[i]["role"] != 4:
                        continue
                    s = at(t, i)
                    if s:
                        lists["ev_%s" % lab].append(s)
        R[b] = (agg, lists)
    # ===== 出力 =====
    for b in batches:
        agg, lists = R[b]
        print("=" * 20, b, "=" * 20)
        print("[成績] 役ごとの平均（bot 1 体 1 試合）")
        for r in range(5):
            a = agg["role%d" % r]
            n = a["n"]
            if not n:
                continue
            ob = [a["obj%d" % k] / n for k in range(7)]
            print("  %s n=%d 撃破 %.2f アシスト %.2f 被撃破 %.2f ダメージ %.0f 回復 %.0f 制圧 %.0f 生存 %.0f 秒 Q %.1f E %.1f F %.1f | 目的の秒 コア %.0f 守る %.0f 自サブ %.0f 敵サブ %.0f 付く %.0f 退く %.0f 橋 %.0f | 動けない %.1f 待ち %.1f 壁で足止め %.1f" % (
                RN[r], n, a["k"] / n, a["a"] / n, a["d"] / n, a["dmg"] / n, a["heal"] / n, a["cap"] / n, a["alive"] / n, a["useq"] / n, a["usee"] / n, a["usef"] / n, *ob, a["stuck"] / n, a["idle"] / n, a["blocked"] / n))
        print("[距離] 10 秒ごとの標本: いちばん近い敵（3D・見通しは記録に無い）")
        for r in range(5):
            a = agg["tick%d" % r]
            n = a["n"]
            if not n:
                continue
            nl = sorted(lists["near%d_%s" % (r, b)])
            med = nl[len(nl) // 2] if nl else float("nan")
            rr = agg["role%d" % r]
            dmg = rr["dmg"]
            alive_s = rr["alive"]
            sin = a["in_range"] / n
            print("  %s 標本 %d・自分の射程 %.0f m の内に敵 %.0f%%・25 m の内 %.0f%%・45 m の内 %.0f%%・90 m の内 %.0f%%・中央 %.0f m・HP 45%% 未満 %.0f%% ｜ 射程の内の 1 秒あたりのダメージ %.1f（ダメージ ÷（生存 × 射程の内の割合））" % (
                RN[r], n, RANGE[r], 100 * sin, pct(a["le25"], n), pct(a["le45"], n), pct(a["le90"], n), med, pct(a["hp_lt45"], n), dmg / max(1.0, alive_s * sin)))
        aj = agg["jtick"]
        if aj["n"]:
            n = aj["n"]
            print("[ジャマーの標本] %d: 透明 %.1f%%・ミラージュの窓 %.1f%%・45 m の内に敵 %.1f%%・HP 45%% 未満 %.1f%%・HP<45%% かつ 45 m の内に敵 %.1f%%" % (n, pct(aj["cloak"], n), pct(aj["inF"], n), pct(aj["le45"], n), pct(aj["hplt45"], n), pct(aj["hplt45_le45"], n)))
            print("   透明の標本 %d のうち: 45 m の内に敵 %d・HP<45%% %d（そのうち 45 m の内に敵 %d）・HP≥45%% %d（そのうち敵が 45 m より遠い %d）" % (aj["cloak"], aj["cloak_le45"], aj["cloak_hplt45"], aj["cloak_hplt45_le45"], aj["cloak_hpge45"], aj["cloak_hpge45_gt45"]))
            print("   HP<45%% の標本 %d のうち 透明 %d（%.0f%%）・HP<45%% かつ 45 m の内に敵 %d のうち 透明 %d" % (aj["hplt45"], aj["cloak_hplt45"], pct(aj["cloak_hplt45"], aj["hplt45"]), aj["hplt45_le45"], aj["cloak_hplt45_le45"]))
        jc = agg["jamcat"]
        if jc:
            print("[ジャマーの窓]（上限の前まで・生きている秒）F = ミラージュ 6 秒 / C = 右クリックの透明 / PC = 透明の後 3 秒 / Q = 影分身の 6 秒 / B = それ以外 / X = 上限の後")
            tot_s = sum(v for k, v in jc.items() if k.startswith("sec_"))
            for c in ("F", "C", "PC", "Q", "B", "X"):
                s = jc.get("sec_" + c, 0.0)
                k = jc.get("kill_" + c, 0)
                d = jc.get("death_" + c, 0)
                hb = jc.get("hitby_" + c, 0)
                ho = jc.get("hiton_" + c, 0)
                print("  %-2s 秒 %7.0f（%4.1f%%）撃破 %4d（100 秒あたり %.2f）被撃破 %4d（100 秒あたり %.2f）｜ 当たりの標本 与 %4d（100 秒 %.1f）受 %4d（100 秒 %.1f）" % (
                    c, s, pct(s, tot_s), k, 100 * k / max(1, s), d, 100 * d / max(1, s), hb, 100 * hb / max(1, s), ho, 100 * ho / max(1, s)))
            print("  ジャマーを倒した役:", dict(agg["jam_killer_role"]))
        if agg["jam"]["n"]:
            print("[透明] 1 体 1 試合（上限の前まで）: 透明 %.1f 秒 / 生存 %.1f 秒 = %.1f%%" % (agg["jam"]["cloak_sec_lim"] / agg["jam"]["n"], agg["jam"]["alive_sec_lim"] / agg["jam"]["n"], pct(agg["jam"]["cloak_sec_lim"], agg["jam"]["alive_sec_lim"])))
        if lists["cloak_len"]:
            cl = sorted(lists["cloak_len"])
            print("  透明の長さ: 回 %d・中央 %.2f 秒・平均 %.2f・90%% 点 %.2f・最大 %.2f ｜ 終わり方 %s" % (len(cl), cl[len(cl) // 2], mean(cl), cl[int(len(cl) * 0.9)], cl[-1], dict(agg["cloak_end"])))
        if lists["mirage_overlap"]:
            mo = lists["mirage_overlap"]
            print("[ミラージュ × 右クリック] ミラージュ %d 回: 6 秒の窓のうち右クリックの透明が重なった割合 平均 %.0f%%・0 の回 %d・50%% 以上の回 %d・窓の中で透明を入れた回数 平均 %.2f" % (len(mo), 100 * mean(mo), sum(1 for v in mo if v == 0), sum(1 for v in mo if v >= 0.5), mean(lists["mirage_cin_in"])))
        if lists["q_overlap"]:
            qo = lists["q_overlap"]
            print("[影分身 × 右クリック] Q %d 回: 6 秒の窓に透明が重なった割合 平均 %.0f%%・50%% 以上の回 %d" % (len(qo), 100 * mean(qo), sum(1 for v in qo if v >= 0.5)))
        print("[E] 封印した敵の数（0 / 1 / 2 / 3 以上）:", dict(agg["pulseN"]))
        print("[分身]", dict(agg["clone"]), "｜ 割った役:", dict(agg["pop_by_role"]))
        if agg["x5t"]["n"]:
            x = agg["x5t"]
            print("[CC-5T 合計] 試合 %d・透明 入 %d 回 %d 秒・被弾で解けた %d・撃って解けた %d ｜ 分身の弾 %d 粒・当たった %d（%.1f%%）・ダメージ %d ｜ ミラージュ %d ｜ ジャマーのダメージの合計 %d → 分身の弾の割合 %.1f%%" % (
                x["n"], x["cin"], x["csec"], x["chit"], x["cfire"], x["cshot"], x["chits"], pct(x["chits"], x["cshot"]), x["cdmg"], x["mirage"], x["jam_dmg"], pct(x["cdmg"], x["jam_dmg"])))
            if lists["clone_share_1jam"]:
                print("  ジャマー 1 体の試合の分身の弾の割合: n %d・平均 %.1f%%" % (len(lists["clone_share_1jam"]), 100 * mean(lists["clone_share_1jam"])))
        print("[CC-JOBS 合計]", dict(agg["jobs"]), "[CC-BOT-EYE 合計]", dict(agg["eye"]),
              "分身を狙って撃った割合 %.1f%% / 本物 %.1f%%" % (pct(agg["eye"]["dshot"], agg["eye"]["dseen"]), pct(agg["eye"]["rshot"], agg["eye"]["rseen"])))
        print("[技の後 6 秒の撃破と被撃破]（窓の内 / 外の 100 秒あたり・使った 1 回あたりの撃破）")
        for r in range(5):
            for sk in ("Q", "E", "F"):
                a = agg["conv_%d_%s" % (r, sk)]
                if not a or not a["uses"]:
                    continue
                kin = 100 * a["k_in"] / max(1, a["sec_in"])
                kout = 100 * a["k_out"] / max(1, a["sec_out"])
                din = 100 * a["d_in"] / max(1, a["sec_in"])
                dout = 100 * a["d_out"] / max(1, a["sec_out"])
                print("  %s %s: 使った %d（1 体 %.1f）・撃破 内 %.2f / 外 %.2f（倍 %.2f）・1 回あたり %.3f ｜ 被撃破 内 %.2f / 外 %.2f（倍 %.2f）" % (
                    RN[r], sk, a["uses"], a["uses"] / a["bots"], kin, kout, kin / kout if kout else float("nan"), a["k_in"] / a["uses"], din, dout, din / dout if dout else float("nan")))
        for lab in ("Q", "E", "F", "C"):
            ev = lists["ev_%s" % lab]
            if ev:
                hk = [e[0] for e in ev]
                nr = [e[1] for e in ev]
                print("[使った瞬間] %s 標本 %d: HP 中央 %.0f%%・HP<45%% %.0f%%・いちばん近い敵 中央 %.0f m・25 m の内 %.0f%%・45 m の内 %.0f%%・45〜90 m %.0f%%・90 m より遠い %.0f%%" % (
                    lab, len(ev), 100 * sorted(hk)[len(hk) // 2], pct(sum(1 for v in hk if v < 0.45), len(hk)), sorted(nr)[len(nr) // 2], pct(sum(1 for v in nr if v <= 25), len(nr)),
                    pct(sum(1 for v in nr if v <= 45), len(nr)), pct(sum(1 for v in nr if 45 < v <= 90), len(nr)), pct(sum(1 for v in nr if v > 90), len(nr))))
    # ===== 同じ種と編成の対（ジャマー 1 体ずつ）=====
    def keyed(b):
        out = {}
        for m in data[b]:
            for bt in m["res"]["bots"]:
                if bt["role"] == 4:
                    out[(m["seed"], m["comp"], bt["team"])] = bt
        return out
    for (x, y) in (("k5t_b272", "k5t_on3"), ("k5t_on2", "k5t_on3"), ("k5t_b272", "k5t_on2")):
        kx, ky = keyed(x), keyed(y)
        ks = sorted(set(kx) & set(ky))
        dd = [ky[k]["dmg"] - kx[k]["dmg"] for k in ks]
        dk = [ky[k]["k"] - kx[k]["k"] for k in ks]
        dx = [kx[k]["dmg"] for k in ks]
        dy = [ky[k]["dmg"] for k in ks]
        print("[対] %s → %s: ジャマー %d 体・ダメージ %.0f → %.0f（差の平均 %+.0f・差の SD %.0f・SE %.0f）・撃破の差の平均 %+.2f（SD %.2f）" % (
            x, y, len(ks), mean(dx), mean(dy), mean(dd), st.pstdev(dd) if len(dd) > 1 else 0, (st.stdev(dd) / math.sqrt(len(dd))) if len(dd) > 1 else 0, mean(dk), st.pstdev(dk) if len(dk) > 1 else 0))
    # 束ごとのジャマーのダメージのばらつき（1 体 1 試合）
    for b in batches:
        v = [bt["dmg"] for m in data[b] for bt in m["res"]["bots"] if bt["role"] == 4]
        k = [bt["k"] for m in data[b] for bt in m["res"]["bots"] if bt["role"] == 4]
        print("[ばらつき] %s ジャマー %d 体: ダメージ 平均 %.0f・SD %.0f・SE %.0f ｜ 撃破 平均 %.2f・SD %.2f" % (b, len(v), mean(v), st.stdev(v), st.stdev(v) / math.sqrt(len(v)), mean(k), st.stdev(k)))


if __name__ == "__main__":
    main()
