# -*- coding: utf-8 -*-
"""tune2: 形 A のクライアントの戻しを、札と証拠で分けて数える（1 本ごとの行 + 組ごとの和）。

  py -3 -X utf8 tools/look/beta/tune2/t2_corr.py <組の名前>=<フォルダ>,<フォルダ>... [...] [--md 出力] [--rows]
  py -3 -X utf8 tools/look/beta/tune2/t2_corr.py --selftest

読む行（クライアントのログ）:
  [CC-NETCAUSE] 戻し t=… seq=… cm=… 札=… err=… rep=… sw=… … v=… replay=… ev=… hitch=ms/秒前 drop=… spd=控え/正解 dz=… prev=… clk=…
  [CC-NETQ] 自機の長いフレーム N: … ms ｜ 予測の時計 … 秒
分け方（上が勝つ）:
  出だし   = 前に合った番号 prev が 0（= 最初の照合）か、番号 seq ≤ 40 で速さ < 1 m/s
  決着     = 札 切り替え で sw の 1 のビット（動けない・降下・麻痺の旗）
  速さ     = 札 切り替え で sw の 2 のビット（速さの倍率）
  切替他   = 札 切り替え の残り
  欠け     = 札 入力の欠け
  接触     = 札 接触 / 外力
  壁       = 札 その他 で、踏み直しの中で進む壁に押し出された刻みが在る（wave= > 0・ビルド C から）
  止まり   = 札 その他 で、直前 HITCH_S 秒の内に 50 ms を越えたフレームが在る か 作らなかった入力が在る
  札なし   = 札 その他 の残り（証拠なし）
頭 = 予測の時計 clk が HEAD_S 秒の内。
"""
import io, os, re, sys

HITCH_S = 6.0   # 陽性対照（fa_h1 = わざと 150 ms 止める × 4）で、止めた後の小さい戻しが 5.67 秒後まで続いた（列の溜めが戻るまで = 台帳 C-352 の「1 窓 5 秒」）= 6 秒
HEAD_S = 10.0
NUM = r"(-?\d+(?:\.\d+)?)"
RE_ROW = re.compile(r"\[CC-NETCAUSE\] 戻し t=" + NUM + r" 機体=(\S+) seq=(\d+) cm=" + NUM + r" 札=(\S+) err=" + NUM + r" yaw=" + NUM
                    + r" rep=(\d+) sw=(\d+) .*? v=" + NUM + r" replay=(\d+) ev=(\d+)(?: hitch=" + NUM + "/" + NUM + r" drop=(-?\d+) spd=" + NUM + "/" + NUM + r" dz=" + NUM + r" prev=(\d+) clk=" + NUM + r"(?: wave=(\d+))?)?")
RE_HITCH = re.compile(r"\[CC-NETQ\] 自機の長いフレーム (\d+): " + NUM + r" ms ｜ 予測の時計 " + NUM)
RE_OWN = re.compile(r"\[CC-NET\] 自機 (\S+) ｜ .*?戻し (\d+) 回（")
RE_DROP = re.compile(r"作らなかった入力 (\d+)")
RE_FIRST = re.compile(r"最初の入力が届いた = 番号 (\d+) ｜ その時: 最後に使った番号 (\d+)")
RE_LATE = re.compile(r"\[CC-NET\] サーバー .*?遅れて届いて捨てた (\d+)")
KINDS = ["出だし", "決着", "速さ", "切替他", "欠け", "接触", "壁", "止まり", "札なし"]


def kind_of(r):
    if r["has_ext"] and r["prev"] == 0:
        return "出だし"
    if r["seq"] <= 40 and r["v"] < 1.0:
        return "出だし"
    if r["tag"] == "切り替え":
        if r["sw"] & 1:
            return "決着"
        if r["sw"] & 2:
            return "速さ"
        return "切替他"
    if r["tag"] == "入力の欠け":
        return "欠け"
    if r["tag"] in ("接触", "外力"):
        return "接触"
    if r.get("wave", 0) > 0:
        return "壁"
    if r["has_ext"] and (r["hitch_age"] <= HITCH_S or r["drop"] > 0):
        return "止まり"
    return "札なし"


def read_run(d):
    cl = os.path.join(d, "client.log")
    sv = os.path.join(d, "server.log")
    out = {"dir": d, "rows": [], "hitch": [], "total": None, "drop": 0, "first": None, "ok": os.path.exists(cl)}
    if not out["ok"]:
        return out
    for ln in io.open(cl, encoding="utf-8", errors="replace"):
        m = RE_ROW.search(ln)
        if m:
            g = m.groups()
            r = {"t": float(g[0]), "seq": int(g[2]), "cm": float(g[3]), "tag": g[4], "err": float(g[5]), "rep": int(g[7]), "sw": int(g[8]), "v": float(g[9]),
                 "has_ext": g[12] is not None}
            if r["has_ext"]:
                r.update({"hitch_ms": float(g[12]), "hitch_age": float(g[13]), "drop": int(g[14]), "spd_m": float(g[15]), "spd_s": float(g[16]), "dz": float(g[17]), "prev": int(g[18]), "clk": float(g[19]), "wave": int(g[20]) if g[20] is not None else 0})
            else:
                r.update({"hitch_ms": 0.0, "hitch_age": 99.0, "drop": 0, "spd_m": 1.0, "spd_s": 1.0, "dz": 0.0, "prev": -1, "clk": -1.0})
            r["kind"] = kind_of(r)
            out["rows"].append(r)
            continue
        m = RE_HITCH.search(ln)
        if m:
            out["hitch"].append((float(m.group(2)), float(m.group(3))))
            continue
        m = RE_OWN.search(ln)
        if m:
            out["total"] = int(m.group(2))
            d2 = RE_DROP.search(ln)
        if "[CC-NETQ] 自機" in ln:
            d2 = RE_DROP.search(ln)
            if d2:
                out["drop"] = int(d2.group(1))
    if os.path.exists(sv):
        for ln in io.open(sv, encoding="utf-8", errors="replace"):
            m = RE_FIRST.search(ln)
            if m and out["first"] is None:
                out["first"] = (int(m.group(1)), int(m.group(2)))
    return out


def summarize(run):
    c = {k: 0 for k in KINDS}
    cm = {k: 0.0 for k in KINDS}
    mx = 0.0
    head = 0
    for r in run["rows"]:
        c[r["kind"]] += 1
        cm[r["kind"]] += r["cm"]
        mx = max(mx, r["cm"])
        if r["has_ext"] and r["clk"] <= HEAD_S:
            head += 1
    return c, cm, mx, head


def table(groups, rows=False):
    L = []
    L.append("| 組 | ラン | 戻し | " + " | ".join(KINDS) + " | 最大 cm | 頭 %d 秒の内 | 長いフレーム（頭 / 全部）| 作らなかった入力 | 最初の入力の時の番号 |" % int(HEAD_S))
    L.append("|---|---|---:|" + "---:|" * len(KINDS) + "---:|---:|---|---:|---|")
    for gname, runs in groups:
        tot = {k: 0 for k in KINDS}
        totcm = {k: 0.0 for k in KINDS}
        n = 0
        alln = 0
        for run in runs:
            if not run["ok"]:
                L.append("| %s | %s | 🔴 ログが無い |" % (gname, os.path.basename(run["dir"])))
                continue
            c, cm, mx, head = summarize(run)
            n += 1
            nrow = len(run["rows"])
            alln += nrow
            for k in KINDS:
                tot[k] += c[k]
                totcm[k] += cm[k]
            hh = sum(1 for (_, t) in run["hitch"] if t <= HEAD_S)
            chk = "" if (run["total"] is None or run["total"] == nrow) else " 🔴 集計 %s" % run["total"]
            L.append("| %s | %s | %d%s | %s | %.1f | %d | %d / %d | %d | %s |" % (gname, os.path.basename(run["dir"]), nrow, chk, " | ".join(str(c[k]) for k in KINDS), mx, head,
                                                                         hh, len(run["hitch"]), run["drop"], ("%d → %d" % (run["first"][0], run["first"][1])) if run["first"] else "—"))
        if n:
            L.append("| **%s 和（%d 本）** | | **%d** | %s | | | | | |" % (gname, n, alln, " | ".join("**%d**（%.0f）" % (tot[k], totcm[k]) for k in KINDS)))
    if rows:
        L.append("")
        for gname, runs in groups:
            for run in runs:
                for r in run["rows"]:
                    L.append("- %s %s: clk=%.2f seq=%d %s（札 %s・sw %d・rep %d）%.1f cm err=%.1f v=%.1f ｜ 長いフレーム %.0f ms・%.2f 秒前・作らなかった入力 %d ｜ 倍率 %.2f / %.2f dz=%.1f"
                             % (gname, os.path.basename(run["dir"]), r["clk"], r["seq"], r["kind"], r["tag"], r["sw"], r["rep"], r["cm"], r["err"], r["v"], r["hitch_ms"], r["hitch_age"], r["drop"], r["spd_m"], r["spd_s"], r["dz"]))
    return "\n".join(L)


def selftest():
    base = "[CC-NETCAUSE] 戻し t=1.00 機体=P_0 seq=%d cm=%.1f 札=%s err=6.0 yaw=0.10 rep=%d sw=%d push=0/0/0 gap=99999/99999 others=0 ext=0.00/0.00 v=%.1f replay=14 ev=0 hitch=%.0f/%.2f drop=%d spd=1.00/1.00 dz=0.0 prev=%d clk=%.2f"
    cases = [((30, 57.5, "入力の欠け", 255, 0, 0.0, 400, 0.5, 0, 0, 2.0), "出だし"),
             ((300, 20.0, "切り替え", 0, 1, 20.0, 0, 99, 0, 280, 50.0), "決着"),
             ((300, 20.0, "切り替え", 0, 2, 20.0, 0, 99, 0, 280, 50.0), "速さ"),
             ((300, 20.0, "入力の欠け", 3, 0, 20.0, 0, 99, 0, 280, 50.0), "欠け"),
             ((300, 20.0, "接触", 0, 0, 20.0, 0, 99, 0, 280, 50.0), "接触"),
             ((300, 6.0, "その他", 0, 0, 20.0, 62, 0.40, 0, 280, 50.0), "止まり"),
             ((300, 6.0, "その他", 0, 0, 20.0, 62, 9.0, 3, 280, 50.0), "止まり"),
             ((300, 6.0, "その他", 0, 0, 20.0, 62, 9.0, 0, 280, 50.0), "札なし")]
    wv = RE_ROW.search((base % (300, 700.0, "その他", 0, 0, 3.0, 0, 99, 0, 280, 50.0)) + " wave=5")
    okw = wv is not None and wv.group(21) == "5" and kind_of({"seq": 300, "tag": "その他", "sw": 0, "v": 3.0, "has_ext": True, "hitch_age": 99.0, "drop": 0, "prev": 280, "wave": 5}) == "壁"
    print("%s 進む壁の証拠つきの行 → 壁" % ("✅" if okw else "🔴"))
    bad = 0 if okw else 1
    for args, want in cases:
        m = RE_ROW.search(base % args)
        g = m.groups()
        r = {"seq": int(g[2]), "tag": g[4], "sw": int(g[8]), "v": float(g[9]), "has_ext": True, "hitch_age": float(g[13]), "drop": int(g[14]), "prev": int(g[18])}
        got = kind_of(r)
        ok = got == want
        bad += 0 if ok else 1
        print("%s %s → %s（期待 %s）" % ("✅" if ok else "🔴", args[2], got, want))
    # 陰性対照: 後ろの欄が無い前の書式の行 = 証拠なし = 「止まり」にしない
    old = "[CC-NETCAUSE] 戻し t=1.00 機体=P_0 seq=300 cm=6.0 札=その他 err=6.0 yaw=0.10 rep=0 sw=0 push=0/0/0 gap=99999/99999 others=0 ext=0.00/0.00 v=20.0 replay=14 ev=0"
    m = RE_ROW.search(old)
    ok = m is not None and m.group(13) is None
    bad += 0 if ok else 1
    print("%s 前の書式の行は読めて、証拠の欄は空" % ("✅" if ok else "🔴"))
    print("selftest %s" % ("OK" if bad == 0 else "NG %d" % bad))
    return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())
    md = None
    rows = "--rows" in a
    if "--md" in a:
        md = a[a.index("--md") + 1]
    groups = []
    for x in a:
        if "=" in x and not x.startswith("--"):
            name, ds = x.split("=", 1)
            groups.append((name, [read_run(d) for d in ds.split(",") if d]))
    t = table(groups, rows)
    print(t)
    if md:
        io.open(md, "w", encoding="utf-8").write(t + "\n")


if __name__ == "__main__":
    main()
