# -*- coding: utf-8 -*-
"""DIST1（監査 net_audit_dist1b の注文）: net_close.ps1 の置き場のサーバーの log を読む。
  入り（Login / Join / [CC-ROLE] の入ってきた人）・往復（[CC-REW] の「測った遅れ（エンジンの ping）」）・[CC-NET-REJECT]・
  閉じる合図（net_close.txt の UTC）の後の切断の行（UNetConnection::Close・Logout・TIMED OUT・ConnectionLost 等）と、合図からの秒。
  使い方: py -3 -X utf8 nc_check.py <置き場> [<置き場> ...]"""
import re, sys, os, datetime

TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(ln):
    m = TS.match(ln)
    if not m:
        return None
    g = [int(x) for x in m.groups()]
    return datetime.datetime(g[0], g[1], g[2], g[3], g[4], g[5], g[6] * 1000)


for d in sys.argv[1:]:
    print("== %s" % d)
    nc = open(os.path.join(d, "net_close.txt"), encoding="utf-8-sig", errors="replace").read()
    m = re.search(r"close (\d\d):(\d\d):(\d\d)\.(\d{3}).*?（UTC (\d\d):(\d\d):(\d\d)\.(\d{3})）", nc)
    srvp = os.path.join(d, "server.log")
    if not os.path.exists(srvp):
        print("  🔴 server.log が無い")
        continue
    lines = open(srvp, encoding="utf-8", errors="replace").read().splitlines()
    day = None
    for ln in lines:
        t = ts(ln)
        if t:
            day = t.date()
            break
    tclose = None
    if m and day:
        tclose = datetime.datetime.combine(day, datetime.time(int(m.group(5)), int(m.group(6)), int(m.group(7)), int(m.group(8)) * 1000))
    print("  閉じる合図（UTC）:", tclose.time() if tclose else "（無い = 閉じていない）", "｜", " ".join(re.findall(r"(✅[^\r\n]*|🔴[^\r\n]*)", nc))[:160])
    def show(pat, lab, lim=4):
        hits = [ln for ln in lines if re.search(pat, ln)]
        print("  %s: %d 行" % (lab, len(hits)))
        for h in hits[:lim]:
            print("     " + h[:230])
        return hits
    show(r"Login request|Join request|Join succeeded", "入り（Login / Join）")
    show(r"\[CC-ROLE\].*PLAYER|\[CC-JOIN\]|入ってきた", "CC の入ってきた人の行", 3)
    rew = show(r"\[CC-REW\]", "往復（[CC-REW]）", 3)
    pings = [float(x) for h in rew for x in re.findall(r"エンジンの ping）([0-9.]+) ms", h)]
    if pings:
        print("     → 測った遅れ（エンジンの ping）: %s ms" % ", ".join("%.0f" % p for p in pings))
    show(r"\[CC-NET-REJECT\]", "[CC-NET-REJECT]", 2)
    # 切断の行（合図の後）
    pat = r"UNetConnection::Close|Logout|TIMED OUT|ConnectionLost|NetworkFailure|ConnectionTimeout|CleanUp|Close: |closed the connection|NMT_|DestroyNamedNetDriver"
    after = []
    before = []
    for ln in lines:
        if re.search(pat, ln):
            t = ts(ln)
            if tclose and t and t >= tclose - datetime.timedelta(seconds=1):
                after.append((t, ln))
            else:
                before.append(ln)
    print("  合図より前（試合の間）の切断に関わる行: %d" % len(before))
    for ln in before[:3]:
        print("     " + ln[:200])
    print("  合図の後の切断に関わる行: %d" % len(after))
    for t, ln in after[:8]:
        dt = (t - tclose).total_seconds() if tclose else float("nan")
        print("     +%.3f 秒 ｜ %s" % (dt, ln[:200]))
    to = [ln for ln in lines if "TIMED OUT" in ln.upper() or "ConnectionTimeout" in ln]
    print("  時間切れの行（TIMED OUT / ConnectionTimeout）: %d" % len(to))
