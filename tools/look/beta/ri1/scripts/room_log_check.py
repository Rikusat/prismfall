# -*- coding: utf-8 -*-
"""確認部屋の窓のテスト（room_hold.ps1）が写した ue.log が、このランの物かを確かめる（網の監査 9 巡目 気づき 5・10 巡目 気づき 1・2026-12-23）。
  room_hold.ps1 は「起こした後に書かれた一番新しい XGear5*.log」を写す = 別の UE が並んで動くと、別のランのログ（XGear5_2.log）を写しうる。
  確かめ = 3 つ全部（どれか 1 つでも外れたら 🔴）:
    ① 起こす命令: command.txt の uproject より後ろ（地図を含む）と、ue.log の「LogInit: Command Line:」の行の中身が 1 字ずつ同じ
    ② pid: oscap.txt の「start pid=N」の N が、ue.log の UE 自身の pid の行（シェーダーの作業場所「WorkingDirectory/N/」・Niagara の「-N)」・zen の「--owner-pid N」）のどれかに在る
    ③ 時刻: ue.log の最初の「Log file open, 月/日/年 時:分:秒」− oscap.txt の start の時刻 が -2〜+20 秒
  🔴 10 巡目 気づき 1: ① だけでは、同じ命令で起こした別のラン（RUNBOOK の行は窓のテストと 1 字ずつ同じ = room_s2a と room_s2b は命令が同じ）を見分けない = ② と ③ を足した。
  使い方: py -3 -X utf8 room_log_check.py <room_<札> のフォルダ> [--append <oscap.txt>]   → 1 行を出す（✅ / 🔴）。終わりの値 0 / 1。
  --append = 同じ 1 行をそのファイルの末尾へ UTF-8 で足す（pwsh のパイプを通すと字が化けうる = 自分で書く）。
  🔸 UE は Command Line に exe と uproject を書かない（room_s2a〜c の ue.log で見た）= ① で比べるのは uproject より後ろ（地図を含む）。
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

d = sys.argv[1]
APP = sys.argv[sys.argv.index("--append") + 1] if "--append" in sys.argv else ""
KEY = 'XGear5.uproject" '
TAG = "LogInit: Command Line:"
RE_START = re.compile(r"^start pid=(\d+) (\d{2}):(\d{2}):(\d{2})\.(\d{3}) ")
RE_OPEN = re.compile(r"Log file open, \d{2}/\d{2}/\d{2} (\d{2}):(\d{2}):(\d{2})")
WIN = (-2.0, 20.0)   # ログを開いた時刻 − 起こした時刻（秒）の許す幅（room_s2a〜c = -0.1・+0.4・0.0）


def rd(p):
    return io.open(p, encoding="utf-8-sig", errors="replace").read()


bad = []
want = got = ""
pid = ""
pid_where = ""
dt = None
pc, pu, po = os.path.join(d, "command.txt"), os.path.join(d, "ue.log"), os.path.join(d, "oscap.txt")
if not os.path.exists(pc):
    bad.append("command.txt が無い")
else:
    cmd = rd(pc).strip()
    if cmd.count(KEY) != 1:
        bad.append("command.txt に uproject の引数がちょうど 1 つ無い（%d）" % cmd.count(KEY))
    else:
        want = cmd.split(KEY, 1)[1].strip()
st = None
if not os.path.exists(po):
    bad.append("oscap.txt が無い = 起こした pid と時刻が分からない")
else:
    S = [RE_START.match(l) for l in rd(po).splitlines()]
    S = [m for m in S if m]
    if len(S) != 1:
        bad.append("oscap.txt の「start pid=N 時:分:秒.ミリ秒」の行が %d 行（1 行のはず）" % len(S))
    else:
        st = S[0]
        pid = st.group(1)
U = ""
if not os.path.exists(pu):
    bad.append("ue.log が無い")
else:
    U = rd(pu)
    L = [l for l in U.splitlines() if TAG in l]
    if len(L) != 1:
        bad.append("ue.log の「%s」の行が %d 行（1 行のはず）" % (TAG, len(L)))
    else:
        got = L[0].split(TAG, 1)[1].strip()
    if want and got and want != got:
        bad.append("① ue.log の起こす命令が command.txt と違う = 別のランのログを写した疑い ｜ command.txt: %s ｜ ue.log: %s" % (want[-120:], got[-120:]))
    if pid:
        pats = (("シェーダーの作業場所", r"WorkingDirectory/%s/" % pid), ("Niagara", r"-%s\)" % pid), ("zen", r"--owner-pid %s(?![0-9])" % pid))
        hit = [nm for nm, pat in pats if re.search(pat, U)]
        if not hit:
            bad.append("② oscap.txt の pid %s が ue.log の UE の pid の行（WorkingDirectory/N/・-N)・--owner-pid N）のどれにも無い = 別のランのログ" % pid)
        else:
            pid_where = "・".join(hit)
    if st:
        mo = RE_OPEN.search(U)
        if not mo:
            bad.append("③ ue.log に「Log file open, …」の行が無い = 開いた時刻が分からない")
        else:
            s0 = int(st.group(2)) * 3600 + int(st.group(3)) * 60 + int(st.group(4)) + int(st.group(5)) / 1000.0
            s1 = int(mo.group(1)) * 3600 + int(mo.group(2)) * 60 + int(mo.group(3))
            dt = s1 - s0
            if dt < -43200:
                dt += 86400
            elif dt > 43200:
                dt -= 86400
            if not (WIN[0] <= dt <= WIN[1]):
                bad.append("③ ログを開いた時刻 − 起こした時刻 = %+.1f 秒（線 %+.0f〜%+.0f 秒の外）= 別のランのログ" % (dt, WIN[0], WIN[1]))
if bad:
    line = "🔴 ue.log の確かめ（監査 9・10 巡目）: " + " / ".join(bad)
else:
    line = "✅ ue.log の確かめ（監査 9・10 巡目）: ① 起こす命令（uproject より後ろ = 地図を含む %d 字）が command.txt と同じ ② pid %s が ue.log に在る（%s）③ ログを開いた時刻 − 起こした時刻 = %+.1f 秒" % (len(want), pid, pid_where, dt)
print(line)
if APP:
    with io.open(APP, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")
sys.exit(1 if bad else 0)
