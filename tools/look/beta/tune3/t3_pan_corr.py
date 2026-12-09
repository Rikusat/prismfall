# -*- coding: utf-8 -*-
"""tune3 段 1（監査 tune3_b 判-2）: 形 A のクライアントの戻しを、サーバーが自機の加速パネルを置いた時刻の前後で数える（旗 128 の有無に依らない）。
   時刻合わせ = 両方のログの行の頭の時刻（同じ PC）。窓 = 置いた時刻の −0.2〜+1.5 秒。読み方は回す前に書いた（STATE [T3-6]）。
   py -3 -X utf8 tools/look/beta/tune3/t3_pan_corr.py <組>=<フォルダ>,<フォルダ>… [...]"""
import datetime, io, os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(l):
    m = TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)


def read(d):
    corr, me = [], None
    for ln in io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
        if "[CC-NETCAUSE] 戻し" not in ln:
            continue
        t = ts(ln)
        m = re.search(r"機体=(\S+) .*?cm=([0-9.]+) 札=(\S+) .*?sw=(\d+)", ln)
        if t and m:
            corr.append((t, float(m.group(2)), m.group(3), int(m.group(4)))); me = m.group(1)
    wit = ""
    for ln in io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-TUNE\] 自機 (\S+) の加速パネル.*?踏んだ (\d+) 回.*?速さを上げた (\d+) 回", ln)
        if m:
            me = me or m.group(1); wit = "%s / %s" % (m.group(2), m.group(3))
    place = []
    me = None   # 🔴 機体の名前はプロセスごとに違う（手元の XGearCCPawn_0 ≠ サーバーの名前）= サーバーの側の名前は「[CC-NETQ] サーバー <名前>」（手元の持ち主が居る機体だけに出る行）から取る
    for ln in io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-NETQ\] サーバー (\S+) ｜", ln)
        if m:
            me = m.group(1)
        m = re.search(r"加速パネル (\S+)（盤面", ln)
        t = ts(ln)
        if m and t:
            place.append((t, m.group(1)))
    return corr, me, place, wit


print("| 組 | ラン | 自機 | 自機が置いた数（全機）| 戻し 全部 | うち置いた時刻の −0.2〜+1.5 秒の内 | その最大 cm | その札と旗 | 置いた数あたり | 手元の証人（踏んだ / 速さを上げた）|")
print("|---|---|---|---:|---:|---:|---:|---|---:|---|")
for a in sys.argv[1:]:
    g, ds = a.split("=", 1)
    tot_p = tot_n = 0
    for d in ds.split(","):
        corr, me, place, wit = read(d)
        if me is None:
            # 戻しが 0 本のラン = 自機の名前が分からない → 置いた数が一番多い機体（サポートは 1 チームに 1 機・手元は Q を押し続ける）
            cnt = {}
            for _, p in place:
                cnt[p] = cnt.get(p, 0) + 1
            me = max(cnt, key=cnt.get) if cnt else "?"
            me_note = me + "（推し = 置いた数が最多）"
        else:
            me_note = me
        mine = [t for t, p in place if p == me]
        near = [c for c in corr if any(-0.2 <= (c[0] - t).total_seconds() <= 1.5 for t in mine)]
        tot_p += len(mine); tot_n += len(near)
        print("| %s | %s | %s | %d（%d）| %d | %d | %s | %s | %.3f | %s |" % (g, os.path.basename(d), me_note, len(mine), len(place), len(corr), len(near),
              ("%.1f" % max(c[1] for c in near)) if near else "-", " ".join("%s/%d" % (c[2], c[3]) for c in near) or "-", len(near) / max(len(mine), 1), wit or "行が無い（前のビルド）"))
    print("| **%s 和** | | | %d | | %d | | | %.3f | |" % (g, tot_p, tot_n, tot_n / max(tot_p, 1)))
