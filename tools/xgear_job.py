#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_job.py — UE のジョブ（ビルド・ゲート・リグのラン・撮影・梱包）を起こす **1 本の入口**（RI1 段 1・設計書 DESIGN_ri1.md §11 の案 A）。

なぜ要るか: 「UE のジョブは 1 回の呼び出しに 1 本・前景で待つ」の決まりが、HUD4l と DIST1 で 2 版続けて外れた
（閉じる試し 2 本・ループで 3 本・ビルド → exe → 置き場作りの鎖）。覚えているだけでは守れなかった = 道具で断る。

使い方（どれも 1 行）:
  起こす   : py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> [--stage-out <梱包の出す所>] [--by-hand] -- <命令…>
  待つ     : py -3 -X utf8 tools/xgear_job.py wait  <札> --dir <置き場> [秒 = 560]
  起こして待つ（短いジョブ）: … run <札> --dir <置き場> [--sec 560] -- <命令…>
  道具の入口の門（UE を起こす道具の頭で呼ぶ）: py -3 -X utf8 tools/xgear_job.py gate <何を起こすか> [--by-hand]
      Python からは  import xgear_job; xgear_job.gate("ready")   （断る時は sys.exit）
  確かめ   : py -3 -X utf8 tools/xgear_job.py --selftest      （UE は起こさない・偽の命令 9 行）
  誰から   : py -3 -X utf8 tools/xgear_job.py who             （親をたどった並びを出す = 調べる用）

断り方（終了コード）:
  5 = 同じ呼び出しの 2 本目（1 回の呼び出しに 1 本）/ 同じ札の中の 2 つ目の UE の道具
  6 = 包みの印が無い直の起動（道具を直に起こした・Ric が手で起こす時は --by-hand）
  7 = 門（UE・ゲーム・ビルドのプロセスが居る / 空きのメモリ / コミットの余り / C: の空き）
  8 = 同じ札が在る（前の結果を上書きしない）
  9 = 梱包の出す所が「消さない置き場」（tools/ue/pkg_guard.py）
出る物: <置き場>/gj_<札>.txt（命令の出力）・gj_<札>.done（rc）・jobs.txt（始めと終わりの時刻）= 前の包み h4_gj.sh と同じ名前。

「CC の呼び出し」の見分け方: Claude Code が全部の子に渡す環境の値（CLAUDECODE=1・CLAUDE_PID）。無ければ人が手で起こした = 印を見ない（Ric のいつもの 1 行はそのまま動く）。
「同じ呼び出し」の見分け方: 1 回の呼び出し = Claude が直下に作る 1 つの shell。前に **起きた** ジョブの start の時に生きていた直下の shell が、
  まだ 1 つでも生きていれば、同じ呼び出し（か、その呼び出しがまだ終わっていない）= 断る。
  `a && b`・`for` のループ・`;` の鎖・Python の台本からの 2 本は、どれも同じ shell の下 = 断れる。
  門で断られた（起きなかった）start は数えない = 同じ呼び出しで 1 回だけやり直せる。待つ・読む・比べる道具はジョブではない。
  🔴 Windows の「親の並び」は使わない: Git Bash は fork と exec のたびにプロセスを作り直す = 並びが途中で切れる（2026-12-20 に踏んだ = 並びに claude.exe が
     見つからず「手で起こした」と誤って読み、前のゲートの台本の直の起動が通った）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import datetime
import json
import os
import shutil
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:   # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STATE_DIR = os.environ.get("XGEAR_JOB_STATE", r"C:\xgear_tools\jobs")
REAL_STATE = os.path.normcase(os.path.abspath(r"C:\xgear_tools\jobs"))
ENV_TICKET = "XGEAR_JOB_TICKET"
ENV_HAND = "XGEAR_JOB_BY_HAND"
# 居続ける入れ物（呼び出しをまたいで生きている）= 共有していても「同じ呼び出し」と数えない
HOSTS = {"claude.exe", "node.exe", "explorer.exe", "windowsterminal.exe", "openconsole.exe", "conhost.exe", "code.exe", "services.exe", "svchost.exe",
         "wininit.exe", "winlogon.exe", "sihost.exe", "csrss.exe", "smss.exe", "system", "[system process]", "userinit.exe", "taskhostw.exe", "runtimebroker.exe"}
# 門が見るプロセス（頭の字・小文字）= 1 つでも居れば起こさない
BUSY = ("unrealeditor", "xgear5", "shadercompileworker", "unrealbuildtool", "automationtool", "unrealpak", "crashreportclient")
MEM_FREE_MB, COMMIT_LEFT_MB, DISK_GB = 4500.0, 9000.0, 15.0   # tune8 の線（空き・コミット）+ Ric の 15 GB の線

TH32CS_SNAPPROCESS = 0x2
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", wt.LONG), ("dwFlags", wt.DWORD), ("szExeFile", wt.WCHAR * 260)]


class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def _k32():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
    k.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k.OpenProcess.restype = wt.HANDLE
    k.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k.GetProcessTimes.argtypes = [wt.HANDLE] + [ctypes.POINTER(wt.FILETIME)] * 4
    k.CloseHandle.argtypes = [wt.HANDLE]
    return k


def snapshot():
    """pid → (親の pid, exe の名前〔小文字〕)"""
    k = _k32()
    h = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    out = {}
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
    ok = k.Process32FirstW(h, ctypes.byref(e))
    while ok:
        out[int(e.th32ProcessID)] = (int(e.th32ParentProcessID), e.szExeFile.lower())
        ok = k.Process32NextW(h, ctypes.byref(e))
    k.CloseHandle(h)
    return out


def ctime_of(pid):
    """起動の時刻（100 ns の数）。開けなければ 0"""
    k = _k32()
    h = k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return 0
    c, e, kk, u = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    ok = k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kk), ctypes.byref(u))
    k.CloseHandle(h)
    return ((c.dwHighDateTime << 32) | c.dwLowDateTime) if ok else 0


def chain(pid=None, snap=None):
    """自分の親をたどった並び [(pid, 起動の時刻, 名前)…]（自分は含めない・親が自分より後に起きていたら pid の使い回し = 止める）"""
    snap = snap or snapshot()
    pid = os.getpid() if pid is None else pid
    out = []
    cur, cur_t = pid, ctime_of(pid)
    for _ in range(40):
        if cur not in snap:
            break
        par = snap[cur][0]
        if par <= 0 or par not in snap:
            break
        pt = ctime_of(par)
        if pt and cur_t and pt > cur_t:
            break
        out.append((par, pt, snap[par][1]))
        cur, cur_t = par, pt
    return out


SHELLS = ("bash.exe", "sh.exe", "pwsh.exe", "powershell.exe", "cmd.exe")


def cc_root():
    """CC の呼び出しなら Claude の pid（確かめの間は確かめの台本の pid）。人が手で起こしたなら 0"""
    if _is_test() and os.environ.get("XGEAR_JOB_TEST_ROOT"):
        return int(os.environ["XGEAR_JOB_TEST_ROOT"])
    if os.environ.get("CLAUDECODE") == "1" or os.environ.get("CLAUDE_PID"):
        try:
            return int(os.environ.get("CLAUDE_PID", "0")) or -1
        except ValueError:
            return -1
    return 0


def call_shells(root):
    """Claude（root）の直下の shell = 今 走っている呼び出し [(pid, 起動の時刻, 名前)…]。root が分からない時（-1）は、名前が claude.exe の全部のプロセスの直下を数える"""
    out = []
    snap = snapshot()
    roots = {root} if root > 0 else set(p for p, (_pp, n) in snap.items() if n == "claude.exe")
    for p, (pp, n) in snap.items():
        if n in SHELLS and pp in roots:
            t = ctime_of(p)
            if t:
                out.append((p, t, n))
    return out


def alive(pid, t):
    return bool(t) and ctime_of(pid) == t


def now_s():
    return datetime.datetime.now().strftime("%H:%M:%S")


def _state_path():
    return os.path.join(STATE_DIR, "last_start.json")


def _is_test():
    return os.path.normcase(os.path.abspath(STATE_DIR)) != REAL_STATE


def same_call():
    """前に起きた start の時に生きていた「Claude の直下の shell」が、まだ生きているか → (真偽, 文)"""
    try:
        last = json.load(open(_state_path(), encoding="utf-8"))
    except Exception:   # noqa: BLE001
        return False, ""
    for p, t, n in last.get("shells", []):
        if alive(p, t):
            return True, "%s（pid %d）= 前のジョブ「%s」（%s）を起こした呼び出しが、まだ生きている" % (n, p, last.get("tag", "?"), last.get("when", "?"))
    return False, ""


def gates():
    """門 = [(名前, 通ったか, 値)…]"""
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    free_mb, left_mb = m.ullAvailPhys / 1048576.0, m.ullAvailPageFile / 1048576.0
    disk_gb = shutil.disk_usage("C:/").free / 1073741824.0
    busy = sorted(set(n for _p, (_pp, n) in snapshot().items() if n.startswith(BUSY)))
    if os.environ.get("XGEAR_JOB_TEST_NOGATE") and _is_test():   # 確かめの間だけ: この PC の今の状態（UE が開いている・メモリ）で確かめが落ちないよう、本物の 4 行を通す
        busy, free_mb, left_mb, disk_gb = [], 1e9, 1e9, 1e9
    rows = [("UE・ゲーム・ビルドのプロセス 0 個", not busy, " ・ ".join(busy) if busy else "0 個"),
            ("空きの物理メモリ ≥ %.0f MB" % MEM_FREE_MB, free_mb >= MEM_FREE_MB, "%.0f MB" % free_mb),
            ("コミットの余り ≥ %.0f MB" % COMMIT_LEFT_MB, left_mb >= COMMIT_LEFT_MB, "%.0f MB" % left_mb),
            ("C: の空き ≥ %.0f GB" % DISK_GB, disk_gb >= DISK_GB, "%.1f GB" % disk_gb)]
    try:   # 前のジョブの走らせ役がまだ生きている = 起こさない（ビルドは dotnet.exe・cl.exe・link.exe の名前で走る = 上の名前の行では見えない）
        run = json.load(open(os.path.join(STATE_DIR, "running.json"), encoding="utf-8"))
        if alive(int(run.get("pid", 0)), int(run.get("t", 0))):
            rows.append(("前のジョブが終わっている", False, "札 %s がまだ走っている（%s から）" % (run.get("tag"), run.get("when"))))
    except Exception:   # noqa: BLE001
        pass
    if os.environ.get("XGEAR_JOB_TEST_GATE") and _is_test():   # 確かめの間だけ: 門を 1 回だけ落とす（印のファイルが在れば落として消す）
        f = os.environ["XGEAR_JOB_TEST_GATE"]
        if os.path.exists(f):
            os.remove(f)
            rows.append(("（確かめ）門を 1 回落とす", False, "落とした"))
    return rows


def _split(argv):
    if "--" not in argv:
        return argv, []
    i = argv.index("--")
    return argv[:i], argv[i + 1:]


def _opt(args, name, default=None, flag=False):
    if name in args:
        i = args.index(name)
        if flag:
            del args[i]
            return True
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return False if flag else default


def cmd_start(argv, quiet=False):
    args, cmd = _split(argv)
    d = _opt(args, "--dir")
    stage_out = _opt(args, "--stage-out")
    by_hand = _opt(args, "--by-hand", flag=True)
    if len(args) != 1 or not d or not cmd:
        print("使い方: xgear_job.py start <札> --dir <置き場> [--stage-out <出す所>] [--by-hand] -- <命令…>")
        return 2
    tag = args[0]
    d = os.path.abspath(d)
    os.makedirs(d, exist_ok=True)
    os.makedirs(os.path.join(STATE_DIR, "tickets"), exist_ok=True)
    txt, done = os.path.join(d, "gj_%s.txt" % tag), os.path.join(d, "gj_%s.done" % tag)
    if os.path.exists(txt) or os.path.exists(done):
        print("[JOB] 🔴 rc=8 札 %s は在る = 別の札で（前の結果を上書きしない）" % tag)
        return 8
    root = cc_root()
    if not by_hand and root != 0:
        same, why = same_call()
        if same:
            print("[JOB] 🔴 rc=5 起こさない: 1 回の呼び出しに 1 本。%s" % why)
            return 5
    # 梱包の出す所の守り（--stage-out と、命令の中の -stagingdirectory=）
    outs = [stage_out] if stage_out else []
    outs += [a.split("=", 1)[1] for a in cmd if a.lower().startswith("-stagingdirectory=")]
    if outs:
        sys.path.insert(0, os.path.join(HERE, "ue"))
        import pkg_guard   # noqa: E402
        for o in outs:
            ok, n, why = pkg_guard.check(o)
            if not ok:
                print("[JOB] 🔴 rc=9 起こさない: 出す所 %s は %s" % (o, why))
                return 9
    rows = gates()
    line = " ・ ".join("%s %s = %s" % ("✅" if r[1] else "🔴", r[0], r[2]) for r in rows)
    with open(os.path.join(STATE_DIR, "gate.log"), "a", encoding="utf-8") as f:
        f.write("%s %s %s ｜ %s\n" % (datetime.datetime.now().strftime("%m-%d %H:%M:%S"), tag, "✅" if all(r[1] for r in rows) else "🔴", line))
    if not all(r[1] for r in rows):
        print("[JOB] 🔴 rc=7 起こさない（門）: %s" % line)
        return 7
    ticket = os.path.join(STATE_DIR, "tickets", "%s_%d.json" % (tag, int(time.time() * 1000)))
    json.dump({"tag": tag, "dir": d, "cmd": cmd, "when": now_s(), "consumer": None, "by_hand": bool(by_hand)}, open(ticket, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"tag": tag, "when": now_s(), "shells": call_shells(root) if root != 0 else []}, open(_state_path(), "w", encoding="utf-8"), ensure_ascii=False)
    open(txt, "w", encoding="utf-8").write("[JOB] %s 門 ✅ %s\n" % (now_s(), line))
    flags = 0x00000200 | 0x08000000   # 新しいプロセスの組 + 窓を出さない（呼び出しが終わっても走り続ける）
    subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), "_run", ticket], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True, cwd=REPO)
    if not quiet:
        print("[JOB] ✅ 起こした: 札 %s ｜ 出力 %s ｜ 待つ = py -3 -X utf8 tools/xgear_job.py wait %s --dir %s" % (tag, txt, tag, d))
    return 0


def cmd_runner(ticket):
    t = json.load(open(ticket, encoding="utf-8"))
    d, tag = t["dir"], t["tag"]
    txt, done = os.path.join(d, "gj_%s.txt" % tag), os.path.join(d, "gj_%s.done" % tag)
    env = dict(os.environ)
    env[ENV_TICKET] = ticket
    runf = os.path.join(STATE_DIR, "running.json")
    json.dump({"pid": os.getpid(), "t": ctime_of(os.getpid()), "tag": tag, "when": now_s()}, open(runf, "w", encoding="utf-8"), ensure_ascii=False)
    with open(os.path.join(d, "jobs.txt"), "a", encoding="utf-8") as f:
        f.write("gj_%s %s\n" % (tag, now_s()))
    rc = 99
    try:
        with open(txt, "ab") as out:
            cmd = list(t["cmd"])
            if cmd and cmd[0].lower() in ("bash", "bash.exe", "sh"):   # 🔴 Windows は名前だけの bash を System32 の WSL の bash に当てる = Git Bash の道を名指す（2026-12-20 に踏んだ = rc 1・UE は起きていない）
                cmd[0] = _bash()
            rc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env, cwd=REPO).returncode
    except Exception as ex:   # noqa: BLE001
        with open(txt, "a", encoding="utf-8") as out:
            out.write("\n[JOB] 🔴 命令を起こせなかった: %r\n" % (ex,))
    with open(os.path.join(d, "jobs.txt"), "a", encoding="utf-8") as f:
        f.write("gj_%s end %s\n" % (tag, now_s()))
    open(done, "w", encoding="utf-8").write("rc=%d %s\n" % (rc, now_s()))
    try:
        os.remove(runf)
    except Exception:   # noqa: BLE001
        pass
    return rc


def cmd_wait(argv):
    d = _opt(argv, "--dir")
    if not argv or not d:
        print("使い方: xgear_job.py wait <札> --dir <置き場> [秒]")
        return 2
    tag = argv[0]
    sec = argv[1] if len(argv) > 1 else "560"
    d = os.path.abspath(d)
    return subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "look", "beta", "wait_job.py"), os.path.join(d, "gj_%s.done" % tag).replace("\\", "/"),
                           os.path.join(d, "gj_%s.txt" % tag).replace("\\", "/"), sec]).returncode


def gate(what="ue", by_hand=False, caller_pid=None, do_exit=True):
    """UE を起こす道具の頭で呼ぶ門。包みの印が無い直の起動 = 6・同じ札の中の 2 つ目の道具 = 5。通れば 0。
    1 つの札で起こせる UE の道具は 1 つ（その道具の子は通す = 包みの中の入れ子）。"""
    def bye(rc, msg):
        print("[JOB] 🔴 rc=%d %s" % (rc, msg), flush=True)
        if do_exit:
            sys.exit(rc)
        return rc
    if by_hand or os.environ.get(ENV_HAND) == "1":
        os.environ[ENV_HAND] = "1"   # 子の道具にも伝える
        print("[JOB] 門: --by-hand（手で起こした）= 包みの印を見ない ｜ %s" % what, flush=True)
        return 0
    ticket = os.environ.get(ENV_TICKET, "")
    if not ticket or not os.path.exists(ticket):
        # 人が手で起こした時（Claude Code の環境の値が無い）= --by-hand と同じに通す = Ric のいつもの 1 行がそのまま動く。
        #   CC の呼び出しは、Claude Code が全部の子に CLAUDECODE=1 と CLAUDE_PID を渡す = ここを通らない（親の並び・端末の判定は使わない = 上の注）
        if cc_root() == 0 and not os.environ.get("XGEAR_JOB_NO_AUTOHAND"):
            os.environ[ENV_HAND] = "1"
            print("[JOB] 門: 手で起こした（Claude Code の外）= 包みの印を見ない ｜ %s" % what, flush=True)
            return 0
        return bye(6, "起こさない: 包みの印が無い直の起動（%s）。py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- <命令…> から起こす（Ric が手で起こす時は --by-hand）" % what)
    t = json.load(open(ticket, encoding="utf-8"))
    me = os.getpid() if caller_pid is None else caller_pid
    me_t = ctime_of(me)
    c = t.get("consumer")
    if not c:
        t["consumer"] = {"pid": me, "t": me_t, "what": what, "when": now_s()}
        json.dump(t, open(ticket, "w", encoding="utf-8"), ensure_ascii=False)
        return 0
    if (c["pid"], c["t"]) == (me, me_t) or alive(c["pid"], c["t"]):
        return 0   # 使い手（最初に門を通った道具か台本）がまだ生きている = その 1 本の中の入れ子
    return bye(5, "起こさない: 札 %s はもう UE の道具を 1 つ起こした（%s・%s）= 1 つの札に 1 本。次のジョブは別の呼び出しで、別の札で（%s）" % (t.get("tag"), c.get("what"), c.get("when"), what))


def cmd_gate(argv):
    """shell の台本から呼ぶ門。--owner <台本の Windows の pid> を渡すと、その台本が札の使い手になる（台本が生きている間、その子の道具は通る）。
    Git Bash では `--owner "$(cat /proc/$$/winpid)"`。渡さない時 = 呼んだプロセスの親（すぐ消える事がある = 入れ子の道具は 2 つ目から断られる）"""
    by_hand = _opt(argv, "--by-hand", flag=True)
    owner = _opt(argv, "--owner")
    what = argv[0] if argv else "ue"
    par = None
    if owner and str(owner).strip().isdigit():
        par = int(str(owner).strip())
    else:
        for p, _t, n in chain():
            if n not in ("py.exe", "python.exe", "pythonw.exe"):
                par = p
                break
    return gate(what, by_hand=by_hand, caller_pid=par, do_exit=False)


# ════ 確かめ（UE は起こさない・偽の命令）════
def selftest():
    import tempfile
    tmp = tempfile.mkdtemp(prefix="xgear_job_selftest_")
    st, d = os.path.join(tmp, "state"), os.path.join(tmp, "out")
    env = dict(os.environ)
    env.pop(ENV_TICKET, None)
    env.pop(ENV_HAND, None)
    env["XGEAR_JOB_STATE"] = st
    env["XGEAR_JOB_TEST_ROOT"] = str(os.getpid())
    me = [sys.executable, "-X", "utf8", os.path.abspath(__file__)]
    fake = [sys.executable, "-c", "import time; time.sleep(0.3)"]
    n_ok = 0

    def start(tag, extra_env=None, tail=None):
        e = dict(env)
        e.update(extra_env or {})
        r = subprocess.run(me + ["start", tag, "--dir", d, "--"] + (tail or fake), env=e, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode

    def row(n, name, want, got):
        nonlocal n_ok
        ok = want == got
        n_ok += 1 if ok else 0
        print("  %s %d %s: 望み rc=%s・出た rc=%s" % ("✅" if ok else "❌", n, name, want, got))

    def settle():
        time.sleep(1.2)

    # 門の本物の行（UE が居る・メモリ）で確かめが落ちないよう、確かめの間はプロセスとメモリの門を通す = 門の値は 6 行目だけが落とす
    env["XGEAR_JOB_TEST_NOGATE"] = "1"
    # ① 1 本 = 通る
    row(1, "1 本 = 通る", 0, start("a1"))
    settle()
    # ② && の 2 本目 = 断る（1 つの shell の下で 2 本）
    sh = "%s start b1 --dir %s -- %s && %s start b2 --dir %s -- %s" % (_q(me), _q([d]), _q(fake), _q(me), _q([d]), _q(fake))
    r = subprocess.run([_bash(), "-c", sh], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    row(2, "&& の 2 本目 = 断る（1 本目は通る）", (5, True), (r.returncode, os.path.exists(os.path.join(d, "gj_b1.txt")) and not os.path.exists(os.path.join(d, "gj_b2.txt"))))
    settle()
    # ③ ループの 2 本目 = 断る
    sh = "for i in 1 2 3; do %s start c$i --dir %s -- %s; echo rc$i=$?; done" % (_q(me), _q([d]), _q(fake))
    r = subprocess.run([_bash(), "-c", sh], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\d+)$", r.stdout, flags=8))
    row(3, "ループの 2 本目と 3 本目 = 断る", (0, 5, 5), got)
    settle()
    # ④ 別の呼び出しの 2 本目 = 通る（別々の shell から 1 本ずつ = 前の shell はもう居ない）
    r1 = subprocess.run([_bash(), "-c", "%s start d1 --dir %s -- %s" % (_q(me), _q([d]), _q(fake))], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    settle()
    r2 = subprocess.run([_bash(), "-c", "%s start d2 --dir %s -- %s" % (_q(me), _q([d]), _q(fake))], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    row(4, "別の呼び出しの 2 本目 = 通る", (0, 0), (r1.returncode, r2.returncode))
    settle()
    # ⑤ 印なしの直の起動 = 断る（包みを通さずに道具の門を呼ぶ）/ 陽性対照 = 包みの中から呼ぶと通る・同じ札の 2 つ目の道具は断る
    r = subprocess.run(me + ["gate", "selftest-direct"], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    r3 = start("e1", tail=[_bash(), "-c", "bash -c '%s gate t1'; echo g1=$? > %s/e_gate.txt; bash -c '%s gate t2'; echo g2=$? >> %s/e_gate.txt" % (_q(me), _q([d]), _q(me), _q([d]))])
    time.sleep(4.0)
    try:
        eg = open(os.path.join(d, "e_gate.txt"), encoding="utf-8").read().split()
    except Exception:   # noqa: BLE001
        eg = []
    row(5, "印なしの直の起動 = 断る ｜ 包みの中の 1 つ目の道具 = 通る・2 つ目 = 断る", (6, 0, ["g1=0", "g2=5"]), (r.returncode, r3, eg))
    settle()
    # ⑥ メモリの門で断られた後の 1 回 = 通る（同じ shell の中で: 1 本目は門で落ちる → 2 本目は通る → 3 本目は「同じ呼び出しの 2 本目」で断る）
    flag = os.path.join(tmp, "drop_gate_once")
    open(flag, "w").write("1")
    e6 = dict(env)
    e6["XGEAR_JOB_TEST_GATE"] = flag
    sh = "for i in 1 2 3; do %s start f$i --dir %s -- %s; echo rc$i=$?; done" % (_q(me), _q([d]), _q(fake))
    r = subprocess.run([_bash(), "-c", sh], env=e6, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\d+)$", r.stdout, flags=8))
    row(6, "門で断られた後の 1 回 = 通る（その次は断る）", (7, 0, 5), got)
    time.sleep(1.5)
    # ⑦ 台本のファイルの中からの直の起動 = 断る（Git Bash は台本を起こす時に fork と exec でプロセスを作り直す = Windows の親の並びが切れる形・2026-12-20 に踏んだ）
    scr = os.path.join(tmp, "direct.sh")
    open(scr, "w", encoding="utf-8", newline="\n").write("#!/usr/bin/env bash\n%s gate in-script --owner \"$(cat /proc/$$/winpid)\" || exit $?\necho passed\n" % _q(me))
    e7 = dict(env)
    e7["CLAUDECODE"] = "1"
    r = subprocess.run([_bash(), "-c", "bash %s; echo rc1=$?" % _q([scr])], env=e7, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\d+)$", r.stdout, flags=8))
    row(7, "台本のファイルの中からの直の起動 = 断る", ((6,), False), (got, "passed" in r.stdout))
    # ⑧ 人が手で起こした（Claude Code の環境の値が無い）= 通る
    e8 = dict(env)
    for k in ("CLAUDECODE", "CLAUDE_PID", "XGEAR_JOB_TEST_ROOT"):
        e8.pop(k, None)
    r = subprocess.run([_bash(), "-c", "bash %s; echo rc1=$?" % _q([scr])], env=e8, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\d+)$", r.stdout, flags=8))
    row(8, "人が手で起こした（Claude Code の環境の値が無い）= 通る", ((0,), True), (got, "passed" in r.stdout))
    # ⑨ 包みの中の台本が札の使い手（--owner）= その台本の中の道具は 2 つとも通る
    scr9 = os.path.join(tmp, "owner.sh")
    open(scr9, "w", encoding="utf-8", newline="\n").write(
        "#!/usr/bin/env bash\n%s gate owner-script --owner \"$(cat /proc/$$/winpid)\" || exit $?\n%s gate tool1; echo h1=$? > %s/h_gate.txt\n%s gate tool2; echo h2=$? >> %s/h_gate.txt\n"
        % (_q(me), _q(me), _q([d]), _q(me), _q([d])))
    time.sleep(1.2)
    r9 = start("h1", extra_env={"CLAUDECODE": "1"}, tail=[_bash(), scr9.replace("\\", "/")])
    time.sleep(5.0)
    try:
        hg = open(os.path.join(d, "h_gate.txt"), encoding="utf-8").read().split()
    except Exception:   # noqa: BLE001
        hg = []
    row(9, "包みの中の台本が札の使い手 = 中の道具は 2 つとも通る", (0, ["h1=0", "h2=0"]), (r9, hg))
    print("[JOB-SELFTEST] %s %d / 9 行 ｜ 置き場 %s" % ("✅" if n_ok == 9 else "❌", n_ok, tmp))
    return 0 if n_ok == 9 else 1


def _bash():
    for c in (r"C:\Program Files\Git\usr\bin\bash.exe", r"C:\Program Files\Git\bin\bash.exe"):
        if os.path.exists(c):
            return c
    return "bash"


def _q(parts):
    """bash の 1 行に入れる字（逆斜線を斜線へ・空白は引用符）"""
    return " ".join("'%s'" % str(p).replace("\\", "/") for p in parts)


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    if a[0] == "--selftest":
        return selftest()
    if a[0] == "who":
        for p, t, n in chain():
            print("  %-22s pid %-7d 起動 %d%s" % (n, p, t, "  （居続ける入れ物）" if n in HOSTS else ""))
        return 0
    if a[0] == "start":
        return cmd_start(a[1:])
    if a[0] == "_run":
        return cmd_runner(a[1])
    if a[0] == "wait":
        return cmd_wait(a[1:])
    if a[0] == "run":
        args, cmd = _split(a[1:])
        sec = _opt(args, "--sec", "560")
        d = None
        if "--dir" in args:
            d = args[args.index("--dir") + 1]
        rc = cmd_start(args + ["--"] + cmd)
        if rc != 0:
            return rc
        time.sleep(1.0)
        return cmd_wait([args[0], "--dir", d, sec])
    if a[0] == "gate":
        return cmd_gate(a[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
