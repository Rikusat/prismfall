# xgear_econ_check.py — 🔴 v43 §8 経済シミュレーション（docs/43 §8 / 「試合が面白いか」を測る）
#
# 6 分無人ラン ×N を回し、[ECON]/[ECON-PE]/[ECON-RISE]/[SESSION]/[EVENT]/[PRESSURE] から
#   ① スコア分布（最終順位と広がり）
#   ② **先頭交代回数 ≥ 2**（試合に波があるか。t≥20s 以降の [ECON] 10s 刻みで leader が変わった回数）
#   ③ **終盤 90s（t=270）の 1-2 位点差が「XL+金で逆転可能」= ≤360 点**（XL150 + ラストゴールド 210）
#   ④ 幕ごとの PE 構成が表どおりか（幕末 [ECON-PE] と目標比の乖離）
#   ⑤ 浮上所要が §3 の表と一致するか（[ECON-RISE] の 🔴 件数）
#   ⑥ bot 撃ち落とし数 / evo 分布（bot の粒回収の歪み）/ 無圧時間率 / 衝突監査 / ラストゴールド
#
# 使い方:
#   py -3 tools/xgear_econ_check.py --run 5 --label iter2      # ×5 実行 + 解析（各 ≈6.5 分）
#   py -3 tools/xgear_econ_check.py --parse <log1> <log2> ...  # 既存ログの解析のみ
# 🔴 罠: ready は Git Bash からだとパス変換で壊れる引数がある（本ツールは subprocess 直呼びで回避）
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 🔴 docs/13 §14 の構造対策: 読むログを決め打ちにしない（v55 で実際に古いログを読んだ）
import os as _os
try:
    import sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from xgear_livelog import live_log as _live_log
except Exception:   # noqa: BLE001
    _live_log = None
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
OUT_DIR = os.path.join(REPO, "data", "econ_sim")
OVERTURN_PTS = 600.0   # XL(150) + ラストゴールド(XL150×3=450・v44 較正 = 経済拡大への追従)
ACT_END_T = {1: 80, 2: 230, 3: 350}   # 幕末の [ECON-PE] サンプル時刻（10s 刻みの直近）
COMP_TARGET = {1: (0.70, 0.30, 0.00, 0.00), 2: (0.40, 0.40, 0.17, 0.03), 3: (0.20, 0.30, 0.30, 0.20)}


def parse_log(path):
    r = {"path": os.path.basename(path), "econ": [], "pe": {}, "rise_ok": 0, "rise_ng": 0,
         "shootdowns": 0, "audit": "?", "audit_gap": -1.0, "lastgold": False,
         "pressure": "?", "final": [], "evo": {}, "captures": 0, "phase_names": []}
    # v44: [ECON] 行に「PE密度(40m) 1位=N 他平均=M」列が挿入された（§2 陰性対照）→ 任意一致で両版を読む
    rx_econ = re.compile(
        r"\[ECON\] t=(\d+) 幕=(\d) 先頭=(\S+) gap12=(\d+) 撃墜\(bot\)=(\d+)"
        r"(?: PE密度\(40m\) 1位=(\d+) 他平均=([0-9.]+))? \| (.*)")
    rx_pe = re.compile(r"\[ECON-PE\] t=(\d+) 幕=(\d) S=(\d+) M=(\d+) L=(\d+) XL=(\d+)")
    rx_rise = re.compile(r"\[ECON-RISE\].*(✅|🔴)")
    rx_audit = re.compile(r"衝突監査 (OK|NG): .*最小間隔 ([0-9.]+)s")
    rx_gold = re.compile(r"ラストゴールド t=")
    rx_press = re.compile(r"無圧時間率: (.*)")
    rx_phase = re.compile(r"\[SESSION\] フェーズ → (\S+)（t=")
    rx_trib = re.compile(r"\[SCORE\] 上納 ([0-9.]+) 点 → (\S+)（")   # v45 §6 みかじめ料の帳簿
    rx_mark = re.compile(r"\[CONTEST\] 奪取権 ")     # v46 §3b: 撃墜 → 8s 優先権の発生
    rx_steal = re.compile(r"\[CONTEST\] 奪取成立 #(\d+)")   # v46 §3b: 権利行使 = ×1.25 の帳簿
    # v49 §3b: 巣の統合と終盤交差（統合後に奪い合い・撃墜の時系列が立ち上がるか）
    rx_merge = re.compile(r"\[NEST\] 🔴 統合完了 t=(\d+)")
    rx_nesc = re.compile(r"\[NEST-ESCAPE\] 総括 (\d)/2 (✅|🔴)")
    rx_burst = re.compile(r"\[NET\] 🔴 バルーン破裂")
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = rx_econ.search(line)
            if m:
                t, act, lead, gap, sd, row = (int(m.group(1)), int(m.group(2)), m.group(3),
                                              float(m.group(4)), int(m.group(5)), m.group(8))
                r["_last_t"] = t
                if m.group(6) is not None:   # v44 陰性対照（1位周辺 PE 密度）
                    r.setdefault("dens", []).append((float(m.group(6)), float(m.group(7))))
                scores = []
                for cell in row.strip(",").split(","):
                    parts = cell.split(":")
                    if len(parts) >= 3:
                        scores.append((parts[0], float(parts[1]), int(parts[2].lstrip("e"))))
                r["econ"].append({"t": t, "act": act, "lead": lead, "gap": gap,
                                  "shoot": sd, "scores": scores})
                r["shootdowns"] = sd
                continue
            m = rx_pe.search(line)
            if m:
                r["pe"][int(m.group(1))] = (int(m.group(2)), int(m.group(3)),
                                            int(m.group(4)), int(m.group(5)), int(m.group(6)))
                continue
            m = rx_rise.search(line)
            if m:
                r["rise_ok" if m.group(1) == "✅" else "rise_ng"] += 1
                continue
            if "浮上完了" in line:
                r["captures"] += 1
            m = rx_audit.search(line)
            if m:
                r["audit"], r["audit_gap"] = m.group(1), float(m.group(2))
            if rx_gold.search(line):
                r["lastgold"] = True
            m = rx_press.search(line)
            if m:
                r["pressure"] = m.group(1).strip()
            m = rx_phase.search(line)
            if m:
                r["phase_names"].append(m.group(1))
            m = rx_trib.search(line)
            if m:
                r.setdefault("tribute", {}).setdefault(m.group(2), 0.0)
                r["tribute"][m.group(2)] += float(m.group(1))
            if rx_mark.search(line):
                r["steal_marks"] = r.get("steal_marks", 0) + 1
            m = rx_merge.search(line)
            if m:
                r["nest_merge_t"] = int(m.group(1))
            m = rx_nesc.search(line)
            if m:
                r["nest_escape"] = f"{m.group(1)}/2{m.group(2)}"
            if rx_burst.search(line):
                key = "bursts_late" if r.get("_last_t", 0) >= 240 else "bursts_early"
                r[key] = r.get(key, 0) + 1
            m = rx_steal.search(line)
            if m:
                r["steals"] = max(r.get("steals", 0), int(m.group(1)))
    if r["econ"]:
        r["final"] = sorted(r["econ"][-1]["scores"], key=lambda x: -x[1])
        r["evo"] = {n: e for n, _, e in r["econ"][-1]["scores"]}
    return r


def lead_changes(r, t_min=20):
    lead = None
    changes = 0
    for e in r["econ"]:
        if e["t"] < t_min or not e["scores"]:
            continue
        top = max(e["scores"], key=lambda x: x[1])
        if top[1] <= 0:
            continue
        if lead is not None and top[0] != lead:
            changes += 1
        lead = top[0]
    return changes


def gap_at(r, t_target=270):
    best = None
    for e in r["econ"]:
        if best is None or abs(e["t"] - t_target) < abs(best["t"] - t_target):
            best = e
    return best["gap"] if best else -1.0


def comp_err(r):
    errs = {}
    for act, t in ACT_END_T.items():
        if t not in r["pe"]:
            cand = [k for k in r["pe"] if abs(k - t) <= 10]
            if not cand:
                continue
            t = min(cand, key=lambda k: abs(k - t))
        _, s, m, l, xl = r["pe"][t]
        total = max(1, s + m + l + xl)
        tgt = COMP_TARGET[act]
        errs[act] = max(abs(s / total - tgt[0]), abs(m / total - tgt[1]),
                        abs(l / total - tgt[2]), abs(xl / total - tgt[3]))
    return errs


def report(runs, label):
    print("=" * 100)
    print(f"[ECON-SIM] v43 §8 経済シミュレーション 解析 — {len(runs)} ラン / ラベル「{label}」")
    lc_all, ot_all = [], []
    for i, r in enumerate(runs):
        lc = lead_changes(r)
        g = gap_at(r)
        ot = 0 <= g <= OVERTURN_PTS
        lc_all.append(lc)
        ot_all.append(ot)
        fin = " / ".join(f"{n}:{s:.0f}" for n, s, _ in r["final"][:4])
        evo = ",".join(f"e{e}" for _, e in sorted(r["evo"].items()))
        ce = comp_err(r)
        ce_s = " ".join(f"幕{a}:{e * 100:.0f}%" for a, e in ce.items())
        print(f"  ラン{i + 1}: 先頭交代 {lc} 回 / gap@270s {g:.0f} 点"
              f"（逆転{'可' if ot else '不可'} ≤{OVERTURN_PTS:.0f}）/ 捕獲完了 {r['captures']}"
              f" / bot撃墜 {r['shootdowns']} / 浮上表 ✅{r['rise_ok']} 🔴{r['rise_ng']}"
              f" / 構成乖離 {ce_s} / 金 {'✓' if r['lastgold'] else '✗'}"
              f" / 監査 {r['audit']}({r['audit_gap']:.0f}s)")
        dens = r.get("dens", [])
        d1 = sum(d[0] for d in dens) / len(dens) if dens else -1
        dr = sum(d[1] for d in dens) / len(dens) if dens else -1
        trib = r.get("tribute", {})
        top1 = r["final"][0] if r["final"] else ("-", 1.0, 0)
        t1_trib = trib.get(top1[0], 0.0)
        t1_ratio = t1_trib / top1[1] * 100 if top1[1] > 0 else 0.0
        print(f"        上位: {fin} / evo: {evo} / 無圧: {r['pressure']}"
              f" / PE密度 1位 {d1:.1f} vs 他 {dr:.1f}（陰性対照: 同分布が期待）"
              f" / 上納総額 {sum(trib.values()):.0f}・1位の縄張り収入比率 {t1_ratio:.1f}%（独走装置でない ≤20% が目安）"
              f" / 奪取権 {r.get('steal_marks', 0)} 回 → 奪取成立 {r.get('steals', 0)} 回"
              f"（v46 §3b: 撃墜→強奪の動線が回っているか）")
        # v49 §3b: 統合と終盤交差（撃墜の前後分布 = カオスが終盤に立ち上がる幾何の検収）
        print(f"        巣統合 t={r.get('nest_merge_t', '-')}s / 脱出検算 {r.get('nest_escape', '-')}"
              f" / 撃墜 統合前 {r.get('bursts_early', 0)} → 統合後 {r.get('bursts_late', 0)} 回"
              f"（v49 §3b: 統合巣で交差が濃くなるか）")
    n = len(runs)
    lc_avg = sum(lc_all) / max(1, n)
    ot_rate = sum(ot_all) / max(1, n) * 100
    lc_pass = sum(1 for x in lc_all if x >= 2)
    steal_avg = sum(r.get("steals", 0) for r in runs) / max(1, n)
    print("-" * 100)
    print(f"[ECON-SIM] 集計: 先頭交代 平均 {lc_avg:.1f} 回（≥2 のラン {lc_pass}/{n}）"
          f" / 終盤 90s 逆転可能率 {ot_rate:.0f}% / 奪取成立 平均 {steal_avg:.1f} 回/試合（目安 ≥1）")
    # 🔴 v56 横展開監査: **自分で「目安 ≥1」と印字している指標を、判定に入れていなかった。**
    #   実際 v56 で 奪取成立 0.0 回のまま「✅ 合格」を返した（= 類型 D の空振り合格）。
    #   奪い合い（docs/46 §3）は経済の柱の 1 つなので、0 なら緑にしてはいけない。
    #   ただし「波と逆転」の合否とは別の軸なので、**別々に出して両方を判定に含める**。
    wave_ok = lc_avg >= 2.0 and ot_rate >= 60.0
    steal_ok = steal_avg >= 1.0
    ok = wave_ok and steal_ok
    print(f"[ECON-SIM] 判定: 波と逆転 {'✅' if wave_ok else '🔴'}"
          f" / 奪い合い {'✅' if steal_ok else '🔴 奪取成立が目安 ≥1 に届いていない'}"
          f" → {'✅ 合格' if ok else '🔴 未達 — §2/§3 の数値を反復すること'}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, default=0, help="この本数だけ 6 分無人ランを回して解析")
    ap.add_argument("--label", default="econ")
    # v55 §3: 同一ビルドで A/B するための追加 cvar（例: "xgear.ShieldHits 2"）
    ap.add_argument("--extra", default="", help="追加の cvar を exec-extra に足す")
    ap.add_argument("--sec", type=int, default=375, help="1 ランの秒数（総枠 360 + 余白）")
    ap.add_argument("--parse", nargs="*", default=[], help="既存ログの解析のみ")
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    logs = list(a.parse)
    if a.run > 0:
        for i in range(a.run):
            print(f"[ECON-SIM] ラン {i + 1}/{a.run} 開始（{a.sec}s ≈ {a.sec / 60:.1f} 分）", flush=True)
            t0 = time.time()
            # 🔴 iter3 run2 実測: UE が t=21s で**ハードハング**（ログ凍結・非決定）することがある。
            #   timeout を捕捉して UE を掃除し、そのランは「不成立」として**続行**する（全滅させない）。
            # 🔴 Windows パイプ継承の罠（実測）: capture_output だと ready を timeout で殺しても
            #   孫プロセス UE が stdout ハンドルを握り続け、communicate() が**永遠に**戻らない。
            #   → 出力は捨てる（DEVNULL）= timeout がパイプ待ちなしで機能する。
            rc_code = -1
            try:
                rc = subprocess.run(
                    [sys.executable, os.path.join(REPO, "tools", "xgear_ready.py"),
                     # 🔴 --kill を付ける（v55 で踏んだ）: 残存 UE があると ready は
                     #   「起動中 → ビルドを中止」で **rc=2 を返して 3 秒で終わる**。
                     #   econ はラン後に taskkill するのに**ラン前に掃除していなかった**ので、
                     #   前ランの残骸や終了不能プロセスが 1 つあるだけで全ランが空振りし、
                     #   しかも「奪取 0 回」という**もっともらしい 0** が出て気づきにくい。
                     "--kill",
                     "--smoke", f"--smoke-sec={a.sec}", "--skip-build", "--skip-content",
                     # v43 §8 較正③: プレイヤー機も agent 脳（7 機対称 = 計器を揃える）
                     "--exec-extra=xgear.EconSim 1" + (", " + a.extra if a.extra else "")],
                    cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=a.sec + 240)
                rc_code = rc.returncode
            except subprocess.TimeoutExpired:
                print(f"[ECON-SIM] 🔴 ラン {i + 1} タイムアウト（UE ハングの疑い）→ 掃除して続行", flush=True)
            subprocess.run(["taskkill", "/F", "/IM", "UnrealEditor.exe"],
                           capture_output=True, timeout=30)
            time.sleep(3)
            dst = os.path.join(OUT_DIR, f"{a.label}_run{i + 1}.log")
            # 🔴 ランごとに**そのとき書かれたログ**を採る（決め打ちだと前ランを複製する）
            src_log = _live_log(quiet=True) if _live_log else UE_LOG
            shutil.copy2(src_log, dst)
            # ハング/不完全ラン（[SMOKE] end なし）は解析対象から外す（黙って混ぜない）
            with open(dst, encoding="utf-8", errors="replace") as _f:
                _done = "[SMOKE] end" in _f.read()
            if _done:
                logs.append(dst)
            else:
                print(f"[ECON-SIM] 🔴 ラン {i + 1} は不完全（[SMOKE] end なし）→ 解析から除外: {dst}",
                      flush=True)
            print(f"[ECON-SIM] ラン {i + 1} 完了 rc={rc_code}（{time.time() - t0:.0f}s）→ {dst}",
                  flush=True)
    if not logs:
        cached = sorted(glob.glob(os.path.join(OUT_DIR, f"{a.label}_run*.log")))
        logs = cached
    if not logs:
        print("🔴 解析対象なし（--run N か --parse <logs>）")
        return 1
    runs = [parse_log(p) for p in logs]
    return 0 if report(runs, a.label) else 2


if __name__ == "__main__":
    raise SystemExit(main())
