# -*- coding: utf-8 -*-
"""tune9 段 1: 形 A（サーバー + クライアント）の 1 本をまとめる = REPORT_tune9 §4 の線の行。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_net_sum.py <ランの dir> [--ref <スタンドアロンの ue.log>] [--json out.json]

  サーバー（server.log）: 台本 41 の場面ごとの加速の刻みの数・保つ幅・当たりと跳ね返り（t9_scene.py と同じ読み・側 S）
  クライアント（client.log）: 照合（Rep 0）の速さの差 [CC-NETV]・戻し [CC-NETCAUSE]（1 回ごと = 台本の刻みへ直して場面へ割る）・跳んだ数・上り下り B/s（[CC-SKILLV] が在れば）
  🔴 台本の刻み r = 番号 − s0（s0 = クライアントの「台本を始める … 入力の番号 N」の N + 1）。直線 = r 480〜2039・壁の場面 k = 2280 + 840 k（+0〜839）。
"""
import argparse
import io
import json
import os
import re
import statistics
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
CAUSE = re.compile(r"\[CC-NETCAUSE\] 戻し t=([\d.\-]+) 機体=(\S+) seq=(\d+) cm=([\d.]+) 札=(\S+) err=([\d.]+) yaw=([\d.]+) rep=(\d+) sw=(\d+) push=(\d+)/(\d+)/(\d+)")
NETV = re.compile(r"\[CC-NETV\] 自機 \S+ ｜ 照合（Rep 0）(\d+) 回 ｜ 速さの差 m/s: 最大 ([\d.]+)（この窓 ([\d.]+)）・平均 ([\d.]+)・0.05 を越えた (\d+) ｜ 走行の型 (\d)")
NET = re.compile(r"\[CC-NET\] 自機 \S+ ｜ 予測の刻み (\d+).*?照合 (\d+).*?戻し (\d+) 回（平均 ([\d.]+) cm・最大 ([\d.]+) cm・30 cm 超 (\d+)）・踏み直した刻み (\d+)・跳んだ (\d+)")
S0 = re.compile(r"自機の台本を始める \S+ ｜ 予測の刻み (\d+) から・入力の番号 (\d+)")
SKV = re.compile(r"上り (-?\d+) B/s・下り (-?\d+) B/s")
COND = re.compile(r"遅れ 往復 (\d+) ms・揺れ (\d+)・欠け ([\d.]+)%")


def lines(p):
    return io.open(p, encoding="utf-8", errors="replace").read().split("\n") if os.path.exists(p) else []


def scene_of(r):
    if r < 480:
        return "置き直し"
    if r < 2040:
        return "直線"
    if r < 2280:
        return "直線の後"
    k = (r - 2280) // 840
    if k < 12:
        return "壁 %d" % k
    return "終わり"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--ref", default="", help="スタンドアロンの台本 41 の ue.log（側 L）= サーバーの加速の刻みの数と比べる")
    ap.add_argument("--json", default="")
    ap.add_argument("--kind", type=int, default=1, help="期待する走行の型（証人がそろわなければ「未測定」）")
    a = ap.parse_args()
    sv, cl = os.path.join(a.dir, "server.log"), os.path.join(a.dir, "client.log")
    C, Sv = lines(cl), lines(sv)
    meta = " ".join(lines(os.path.join(a.dir, "net_run.txt")))
    if not meta.strip():
        meta = " ".join(lines(a.dir.rstrip("/\\") + ".txt"))
    m = COND.search(meta)
    out = {"dir": a.dir, "lag": int(m.group(1)) if m else None, "jitter": int(m.group(2)) if m else None, "loss": float(m.group(3)) if m else None}
    s0 = None
    for ln in C:
        mm = S0.search(ln)
        if mm:
            s0 = int(mm.group(2)) + 1
    out["s0"] = s0
    # ---- 証人（監査 tune9 s1 の N-13 の 2）: 型が両側で期待どおり・[CC-PARITY] が両側で文字まで同じ ----
    wk_s = [l for l in Sv if "[CC-MOVEKIND] 走行の型 = " in l]
    wk_c = [l for l in C if "自機の予測を始める" in l and "走行の型 " in l]
    wk_v = [l for l in C if "[CC-NETV]" in l]
    par_s = [l.split("[CC-PARITY]", 1)[1].split("｜", 2)[-1].strip() for l in Sv if "[CC-PARITY]" in l]
    par_c = [l.split("[CC-PARITY]", 1)[1].split("｜", 2)[-1].strip() for l in C if "[CC-PARITY]" in l]
    ok_s = bool(wk_s) and all(("走行の型 = %d" % a.kind) in l for l in wk_s)
    ok_c = bool(wk_c) and all(("走行の型 %d" % a.kind) in l for l in wk_c)
    ok_v = bool(wk_v) and all(("走行の型 %d" % a.kind) in l for l in wk_v)
    ok_p = bool(par_s) and bool(par_c) and par_s[-1] == par_c[-1]
    out["witness"] = {"server_kind": ok_s, "client_kind": ok_c, "netv_kind": ok_v, "parity_same": ok_p, "ok": ok_s and ok_c and ok_v and ok_p}
    print("[T9-NET] 証人（型 %d）: サーバー %s・クライアントの予測の始め %s・[CC-NETV] %s・[CC-PARITY] 両側で同じ %s → %s" % (
        a.kind, "✅" if ok_s else "🔴", "✅" if ok_c else "🔴", "✅" if ok_v else "🔴", "✅" if ok_p else "🔴", "そろった" if out["witness"]["ok"] else "🔴 未測定（証人が欠けた）"))
    if s0 is None:
        print("[T9-NET] 🔴 クライアントの台本の始まりの行が無い = 未測定（%s）" % a.dir)
        return 2
    # ---- サーバー: 場面（t9_scene.py）----
    js = os.path.join(a.dir, "t9_scene_S.json")
    r1 = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "t9_scene.py"), sv, "--side", "S", "--s0", str(s0), "--json", js], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r1.stdout.strip().split("\n")[0] if r1.stdout else "[T9-NET] 🔴 t9_scene の出力なし")
    srv = json.load(io.open(js, encoding="utf-8")) if os.path.exists(js) else {}
    out["server"] = {"ramp": srv.get("ramp"), "tot": srv.get("tot")}
    if a.ref:
        jr = os.path.join(a.dir, "t9_scene_ref.json")
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "t9_scene.py"), a.ref, "--side", "L", "--json", jr], capture_output=True, text=True, encoding="utf-8", errors="replace")
        ref = json.load(io.open(jr, encoding="utf-8")) if os.path.exists(jr) else {}
        out["ref_ramp"] = ref.get("ramp")
    # ---- クライアント: 照合・戻し ----
    nv = [NETV.search(l) for l in C]
    nv = [x for x in nv if x]
    if nv:
        g = nv[-1].groups()
        out["netv"] = {"n": int(g[0]), "max": float(g[1]), "mean": float(g[3]), "over": int(g[4]), "kind": int(g[5])}
    nt = [NET.search(l) for l in C]
    nt = [x for x in nt if x]
    if nt:
        g = nt[-1].groups()
        out["net"] = {"steps": int(g[0]), "acks": int(g[1]), "corr": int(g[2]), "corr_mean": float(g[3]), "corr_max": float(g[4]), "corr30": int(g[5]), "snaps": int(g[7])}
    cz = []
    for l in C:
        mm = CAUSE.search(l)
        if mm:
            g = mm.groups()
            seq = int(g[2])
            cz.append({"t": float(g[0]), "seq": seq, "r": seq - s0, "cm": float(g[3]), "cause": g[4], "rep": int(g[7]), "sc": scene_of(seq - s0)})
    out["corr_list"] = cz
    by = {}
    for c in cz:
        d = by.setdefault(c["sc"], {"n": 0, "max": 0.0, "n30": 0, "causes": {}})
        d["n"] += 1
        d["max"] = max(d["max"], c["cm"])
        d["n30"] += 1 if c["cm"] > 30.0 else 0
        d["causes"][c["cause"]] = d["causes"].get(c["cause"], 0) + 1
    out["corr_by_scene"] = by
    ups, dns = [], []
    for l in C:
        if "[CC-SKILLV]" in l:
            mm = SKV.search(l)
            if mm and int(mm.group(1)) >= 0:
                ups.append(int(mm.group(1)))
                dns.append(int(mm.group(2)))
    if ups:
        out["bw"] = {"up_med": statistics.median(ups), "up_max": max(ups), "dn_med": statistics.median(dns), "dn_max": max(dns), "n": len(ups)}
    # ---- 1 行 ----
    rp = (out.get("server") or {}).get("ramp") or {}
    rr = out.get("ref_ramp") or {}
    nv1 = out.get("netv") or {}
    n1 = out.get("net") or {}
    tot = (out.get("server") or {}).get("tot") or {}
    print("[T9-NET] 遅れ %s ms ｜ 加速 サーバー %s 刻み（スタンドアロン %s）・保つ幅 %.4f ｜ 予測と正解の速さの差 最大 %.4f m/s（Rep 0 の照合 %s 回・0.05 超 %s）｜ 戻し %s 回（最大 %.1f cm・30 cm 超 %s）・跳んだ %s ｜ 当たり %s・跳ね返り %s・4 m/s より速いのに跳ね返らない %s・止まった %s%s" % (
        out["lag"], rp.get("steps"), rr.get("steps", "—"), (rp.get("hold_max") or 0) - (rp.get("hold_min") or 0), nv1.get("max", -1), nv1.get("n"), nv1.get("over"),
        n1.get("corr"), n1.get("corr_max", 0), n1.get("corr30"), n1.get("snaps"), tot.get("hits"), tot.get("bounced"), tot.get("nobounce_fast"), tot.get("stop_any"),
        (" ｜ 上り 中央 %d・最大 %d B/s・下り 中央 %d・最大 %d B/s" % (out["bw"]["up_med"], out["bw"]["up_max"], out["bw"]["dn_med"], out["bw"]["dn_max"])) if "bw" in out else ""))
    for k, d in sorted(by.items()):
        print("    戻し %-8s %d 回・最大 %.1f cm・30 cm 超 %d ｜ 札 %s" % (k, d["n"], d["max"], d["n30"], "・".join("%s %d" % kv for kv in sorted(d["causes"].items()))))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
