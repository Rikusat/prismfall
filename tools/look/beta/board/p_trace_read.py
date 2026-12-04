# -*- coding: utf-8 -*-
"""素材の回（docs/78 §5z-10）: p_trace.sh の出力（区間ごとのタイマーの表 st_FXP<相>_<番号>.csv）から、相 0（命令 A）↔ 相 1（命令 B）の差を名指す。
   1 フレームあたりの ms = タイマーの合計の秒 ÷ その区間のフレーム数（FEngineLoop::Tick の回数）× 1000。
   出す物: ① 証人（区間の数・フレーム数・1 フレームの時間）② 自分のコードの scope（XG_*）の相ごとの ms ③ 差（B − A）の大きい順（自分だけの時間 Excl）④ いちばん長い 1 回（山）の大きい物。
   最後の区間（閉じていない）と、最初の区間（試合の頭）は数えない。
   py -3 -X utf8 tools/look/beta/board/p_trace_read.py C:/xgear_tools/trace/<札> [<札 2> …] [--top 25]"""
import csv, glob, io, os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TOP = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 25
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--top"]


def load(D):
    reg = {}
    for f in sorted(glob.glob(os.path.join(D, "st_FXP*.csv"))):
        m = re.search(r"st_FXP(\d)_(\d+)\.csv$", f)
        ph, k = int(m.group(1)), int(m.group(2))
        rows = {}
        for r in csv.DictReader(io.open(f, encoding="utf-8", errors="replace")):
            try:
                rows[r["Name"]] = (float(r["Count"]), float(r["Incl"]), float(r["Excl"]), float(r["I.Max"]))
            except (ValueError, KeyError):
                continue
        reg[k] = (ph, rows)
    ks = sorted(reg)
    if len(ks) < 4:
        print("🔴 区間が %d 個しか無い: %s" % (len(ks), D)); return None
    return {k: reg[k] for k in ks[1:-1]}   # 頭と尻を除く


def per_frame(reg):
    """相ごとに、タイマー → [区間ごとの (Incl ms/フレーム, Excl ms/フレーム, いちばん長い 1 回 ms, 回数/フレーム)]"""
    out = {0: {}, 1: {}}
    nfr = {0: [], 1: []}
    for k, (ph, rows) in reg.items():
        fr = rows.get("FEngineLoop::Tick", (0, 0, 0, 0))[0]
        if fr < 50:
            continue
        nfr[ph].append((k, fr, rows["FEngineLoop::Tick"][1] / fr * 1000.0))
        for nm, (cnt, inc, exc, imax) in rows.items():
            out[ph].setdefault(nm, []).append((inc / fr * 1000.0, exc / fr * 1000.0, imax * 1000.0, cnt / fr))
    return out, nfr


def mean(v):
    return sum(v) / len(v) if v else 0.0


ALL = []
for D in args:
    reg = load(D)
    if not reg:
        continue
    pf, nfr = per_frame(reg)
    ALL.append((D, pf, nfr))
    print("== %s" % D)
    for ph in (0, 1):
        print("  証人 相 %d: 区間 %d 個・フレーム %s・1 フレーム %s ms" % (ph, len(nfr[ph]), [int(f) for _, f, _ in nfr[ph]], ["%.2f" % t for _, _, t in nfr[ph]]))

if not ALL:
    sys.exit(1)

# 全部のランをまとめる: タイマーごとに、相ごとの区間の平均
names = set()
for _, pf, _ in ALL:
    names |= set(pf[0]) | set(pf[1])
tab = []
for nm in names:
    a_i, a_e, b_i, b_e, mx_a, mx_b, signs = [], [], [], [], 0.0, 0.0, []
    for _, pf, nfr in ALL:
        na, nb = len(nfr[0]), len(nfr[1])
        va, vb = pf[0].get(nm, []), pf[1].get(nm, [])
        # 出なかった区間は 0 として数える（その相で 1 度も呼ばれなかった）
        ai = sum(x[0] for x in va) / max(na, 1); ae = sum(x[1] for x in va) / max(na, 1)
        bi = sum(x[0] for x in vb) / max(nb, 1); be = sum(x[1] for x in vb) / max(nb, 1)
        a_i.append(ai); a_e.append(ae); b_i.append(bi); b_e.append(be)
        mx_a = max([mx_a] + [x[2] for x in va]); mx_b = max([mx_b] + [x[2] for x in vb])
        signs.append("+" if be - ae > 0.002 else ("-" if be - ae < -0.002 else "0"))
    tab.append((mean(b_e) - mean(a_e), nm, mean(a_e), mean(b_e), mean(a_i), mean(b_i), mx_a, mx_b, "".join(signs)))

print("\n[1] 自分のコードの scope（XG_*）: 1 フレームあたり ms（自分だけ Excl ｜ 中の呼び出しを含む Incl）・ランごとの向き")
print("  %-26s %8s %8s %8s ｜ %8s %8s %8s ｜ %7s %7s ｜ %s" % ("scope", "A.Excl", "B.Excl", "差", "A.Incl", "B.Incl", "差", "A.山", "B.山", "向き"))
for d, nm, ae, be, ai, bi, mxa, mxb, sg in sorted([t for t in tab if t[1].startswith("XG_")], key=lambda t: -(t[5] - t[4])):
    print("  %-26s %8.4f %8.4f %+8.4f ｜ %8.4f %8.4f %+8.4f ｜ %7.2f %7.2f ｜ %s" % (nm, ae, be, d, ai, bi, bi - ai, mxa, mxb, sg))

print("\n[2] 差（B − A）の大きい順 = 自分だけの時間 Excl（ゲームスレッド・1 フレームあたり ms）・上 %d" % TOP)
for d, nm, ae, be, ai, bi, mxa, mxb, sg in sorted(tab, key=lambda t: -t[0])[:TOP]:
    print("  %+8.4f  %-64s A %7.4f  B %7.4f ｜ Incl %+8.4f ｜ 山 A %6.2f B %6.2f ｜ %s" % (d, nm[:64], ae, be, bi - ai, mxa, mxb, sg))
print("\n[3] 差の小さい順（B の方が軽い）・上 8")
for d, nm, ae, be, ai, bi, mxa, mxb, sg in sorted(tab, key=lambda t: t[0])[:8]:
    print("  %+8.4f  %-64s A %7.4f  B %7.4f ｜ %s" % (d, nm[:64], ae, be, sg))
tot_a = mean([t[2] for t in tab]) * len(tab); tot_b = mean([t[3] for t in tab]) * len(tab)
print("\n[4] ゲームスレッドの Excl の合計: A %.3f ms・B %.3f ms・差 %+.3f ms（待ちの時間を含む = フレームの時間とほぼ同じになる）" % (tot_a, tot_b, tot_b - tot_a))
print("\n[5] いちばん長い 1 回（山）が B で 5 ms を越えた物（Incl）")
for d, nm, ae, be, ai, bi, mxa, mxb, sg in sorted(tab, key=lambda t: -t[7])[:14]:
    if mxb >= 5.0:
        print("  B の山 %7.2f ms（A の山 %7.2f）  %s" % (mxb, mxa, nm[:70]))
