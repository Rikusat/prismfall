# -*- coding: utf-8 -*-
"""xgear_freeze_mon.py — PC ごとのフリーズ・電源断の原因を調べる軽い記録（Ric 2026-12-10）。読むだけ・UE もゲームも変えない。

  py -3 -X utf8 tools/diag/xgear_freeze_mon.py [--out C:/xgear_tools/monitor/<日時>] [--sec 0=止めるまで] [--uelog C:/UE/XGear5/Saved/Logs/XGear5.log]

1 秒ごとに 1 行を mon.csv に書き、行ごとに flush + os.fsync（フリーズしても直前の行までディスクに残る）。止める = 出力のフォルダに stop という名前のファイルを置く。
  取り方（1 秒ごとに子プロセスを起こさない）: Windows の計器（PDH・英語の名前で引く = 日本語の Windows でも同じ）・GlobalMemoryStatusEx・プロセスの一覧（Toolhelp）・
    nvidia-smi は 1 本を起こしたまま（-l 1）・UE のログは末尾を読む（書かない）。
  🔴 取れない物は「取れない」と meta.txt に書く（黙って 0 にしない）。CPU の温度 = この PC では管理者でないと取れない → 代わりに「CPU の出せる速さの割合」（下がる = 熱か電力で絞られた）。
  止まりを見分ける欄: late_ms = 予定の時刻からの遅れ（PC 全体が詰まると伸びる）/ wr_ms = 前の行の書き込み + fsync の時間（C: が詰まると伸びる）。
  events.log = UE のログから拾った行（[CC-SOUND-COST]・[PERFW]・[CC-FLOW]・試合の相・LoadMap・[CC-REP] / [CC-ROLE] の 30 秒・音の途切れ・ジャマーの射撃の音の行）を、拾った壁の時刻つきで。
  procs.log = 10 秒ごとに、作業セットの大きい 6 つと CPU を使った 4 つ。
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import datetime
import os
import re
import subprocess
import sys
import threading
import time

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
pdh = ctypes.WinDLL("pdh")

# ---------------- PDH ----------------
HANDLE = ctypes.c_void_p


class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [("CStatus", wt.DWORD), ("doubleValue", ctypes.c_double)]


pdh.PdhOpenQueryW.argtypes = [wt.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(HANDLE)]
pdh.PdhAddEnglishCounterW.argtypes = [HANDLE, wt.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(HANDLE)]
pdh.PdhCollectQueryData.argtypes = [HANDLE]
pdh.PdhGetFormattedCounterValue.argtypes = [HANDLE, wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.POINTER(PDH_FMT_COUNTERVALUE)]
PDH_FMT_DOUBLE = 0x00000200
PDH_FMT_NOCAP100 = 0x00008000


class Pdh:
    def __init__(self):
        self.q = HANDLE()
        r = pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q))
        if r != 0:
            raise OSError("PdhOpenQuery 0x%08X" % (r & 0xFFFFFFFF))
        self.h = {}
        self.fail = {}

    def add(self, key, path):
        h = HANDLE()
        r = pdh.PdhAddEnglishCounterW(self.q, path, None, ctypes.byref(h))
        if r == 0:
            self.h[key] = h
        else:
            self.fail[key] = "%s = 0x%08X" % (path, r & 0xFFFFFFFF)
        return r == 0

    def collect(self):
        pdh.PdhCollectQueryData(self.q)

    def get(self, key):
        h = self.h.get(key)
        if h is None:
            return None
        v = PDH_FMT_COUNTERVALUE()
        r = pdh.PdhGetFormattedCounterValue(h, PDH_FMT_DOUBLE | PDH_FMT_NOCAP100, None, ctypes.byref(v))
        if r != 0 or v.CStatus not in (0, 1):
            return None
        return v.doubleValue


# ---------------- メモリ ----------------
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD), ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def mem():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    k32.GlobalMemoryStatusEx(ctypes.byref(m))
    mb = 1024.0 * 1024.0
    return m.ullAvailPhys / mb, (m.ullTotalPageFile - m.ullAvailPageFile) / mb, m.ullTotalPageFile / mb


# ---------------- プロセス ----------------
class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_wchar * 260)]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t)]


k32.CreateToolhelp32Snapshot.restype = HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.Process32FirstW.argtypes = [HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.Process32NextW.argtypes = [HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.OpenProcess.restype = HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.CloseHandle.argtypes = [HANDLE]
k32.GetProcessTimes.argtypes = [HANDLE, ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME)]
psapi.GetProcessMemoryInfo.argtypes = [HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wt.DWORD]
k32.GetCurrentProcess.restype = HANDLE
k32.SetPriorityClass.argtypes = [HANDLE, wt.DWORD]


def plist():
    out = []
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == HANDLE(-1).value:
        return out
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        out.append((e.th32ProcessID, e.szExeFile, e.cntThreads))
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return out


def pinfo(pid):
    """(作業セット MB, private MB, CPU の秒) / None"""
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    try:
        pm = PROCESS_MEMORY_COUNTERS_EX()
        pm.cb = ctypes.sizeof(pm)
        if not psapi.GetProcessMemoryInfo(h, ctypes.byref(pm), pm.cb):
            return None
        c, x, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        cpu = 0.0
        if k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(x), ctypes.byref(kt), ctypes.byref(ut)):
            cpu = (((kt.dwHighDateTime << 32) | kt.dwLowDateTime) + ((ut.dwHighDateTime << 32) | ut.dwLowDateTime)) / 1e7
        mb = 1024.0 * 1024.0
        return pm.WorkingSetSize / mb, pm.PrivateUsage / mb, cpu
    finally:
        k32.CloseHandle(h)


# ---------------- GPU（nvidia-smi を 1 本・起こしたまま）----------------
class Gpu:
    Q = "temperature.gpu,utilization.gpu,utilization.memory,power.draw,memory.used,fan.speed,clocks_throttle_reasons.active,pstate"

    def __init__(self):
        self.last = None
        self.t = 0.0
        self.err = ""
        self.p = None
        try:
            self.p = subprocess.Popen(["nvidia-smi", "--query-gpu=" + self.Q, "--format=csv,noheader,nounits", "-l", "1"],
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000)
            threading.Thread(target=self._rd, daemon=True).start()
        except Exception as e:  # noqa: BLE001
            self.err = "nvidia-smi を起こせない: %r" % (e,)

    def _rd(self):
        try:
            for raw in self.p.stdout:
                s = raw.decode("ascii", errors="replace").strip()
                if s:
                    self.last = [x.strip() for x in s.split(",")]
                    self.t = time.time()
        except Exception as e:  # noqa: BLE001
            self.err = "読めない: %r" % (e,)

    def row(self, now):
        if self.last is None or len(self.last) < 8:
            return ["", "", "", "", "", "", "", "", ""]
        return self.last[:8] + ["%.1f" % (now - self.t)]

    def stop(self):
        try:
            if self.p:
                self.p.kill()
        except Exception:  # noqa: BLE001
            pass


# ---------------- UE のログの末尾 ----------------
LINE = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]\[\s*(\d+)\]")
KEEP = re.compile(r"\[CC-SOUND-COST\]|\[PERFW\]|\[CC-FLOW\]|\[CC-RULE\] t=[\d.]+ 相 =|\[CC-RULE\] 試合を始める|LoadMap|\[CC-REP\] |\[CC-REP-MODE\]|\[CC-ROLE\] t=\d+ 口|\[CC-ROLE-MODE\]|Underrun|"
                  r"\[CC-SOUND\] |\[CC-AMB\] コア|メッシュの効果|\[CC-ALT\]|Fatal|Error:|Ensure|D3D|DXGI|out of memory|GPU crash|device removed")
SHOT = re.compile(r"\[CC-SOUND-SHOT\] 自機の弾 = 鳴らす.*役 (\d)")
SWAP = re.compile(r"\[CC-ROLE-EV\] t=[\d.]+ 替えた (shot_\w+|decoy_shot) → \S+ 音量=([\d.]+)")
EV = re.compile(r"\[CC-SOUND-EV\] t=[\d.]+ (shot_\w+) 音量=([\d.]+)")


class UeLog:
    def __init__(self, path):
        self.path = path
        self.pos = None
        self.buf = b""
        self.last_wall = None   # ログの最後の行の時刻（UTC）
        self.prev = None        # (行の時刻, フレームの番号)
        self.fps = None
        self.lines = 0
        self.shot = 0
        self.swap = 0
        self.swap_vol = ""
        self.keep = []

    def poll(self):
        self.lines = 0
        self.shot = 0
        self.swap = 0
        self.swap_vol = ""
        self.keep = []
        self.fps = None
        try:
            sz = os.path.getsize(self.path)
        except OSError:
            return "無い"
        if self.pos is None:
            self.pos = sz            # 起こした時に在った分は読まない
        if sz < self.pos:
            self.pos = 0             # 新しい起動 = ログが作り直された
            self.buf = b""
            self.prev = None
            self.keep.append("（UE のログが作り直された = 新しい起動）")
        if sz == self.pos:
            return ""
        try:
            with open(self.path, "rb") as f:
                f.seek(self.pos)
                data = f.read(min(sz - self.pos, 4 << 20))
            self.pos += len(data)
        except OSError as e:
            return "読めない %r" % (e,)
        self.buf += data
        parts = self.buf.split(b"\n")
        self.buf = parts[-1]
        first = None
        last = None
        for raw in parts[:-1]:
            l = raw.decode("utf-8", errors="replace").rstrip("\r")
            self.lines += 1
            m = LINE.match(l)
            if m:
                y, mo, d, hh, mi, ss, ms, fr = (int(x) for x in m.groups())
                w = datetime.datetime(y, mo, d, hh, mi, ss, ms * 1000, tzinfo=datetime.timezone.utc).timestamp()
                self.last_wall = w
                if first is None:
                    first = (w, fr)
                last = (w, fr)
            if SHOT.search(l):
                self.shot += 1
            ms2 = SWAP.search(l) or EV.search(l)
            if ms2:
                self.swap += 1
                self.swap_vol = ms2.group(2)
            if KEEP.search(l):
                self.keep.append(l[:400])
        # fps の見積もり = 前に読んだ最後の行から今の最後の行までの、フレームの番号の差 ÷ 秒（番号は 1000 で回る = 500 fps を越えると読めない）
        if last is not None:
            ref = self.prev if self.prev is not None else first
            if ref is not None and last[0] - ref[0] >= 0.4:
                self.fps = ((last[1] - ref[1]) % 1000) / (last[0] - ref[0])
            self.prev = last
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--sec", type=float, default=0.0)
    ap.add_argument("--uelog", default=r"C:\UE\XGear5\Saved\Logs\XGear5.log")
    a = ap.parse_args()
    out = a.out or os.path.join(r"C:\xgear_tools\monitor", datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    try:
        k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00008000)   # 通常より上（PC が詰まっても記録を続ける・CPU はほぼ使わない）
    except Exception:  # noqa: BLE001
        pass
    ncpu = os.cpu_count() or 1
    P = Pdh()
    P.add("cpu", r"\Processor(_Total)\% Processor Time")
    for i in range(ncpu):
        P.add("c%d" % i, r"\Processor(%d)\%% Processor Time" % i)
    P.add("perf", r"\Processor Information(_Total)\% Processor Performance")
    P.add("freq", r"\Processor Information(_Total)\% of Maximum Frequency")
    P.add("pgin", r"\Memory\Pages Input/sec")
    P.add("pgout", r"\Memory\Pages Output/sec")
    P.add("pf", r"\Paging File(_Total)\% Usage")
    for dl in ("C", "D"):
        P.add("%s_w" % dl, r"\LogicalDisk(%s:)\Disk Write Bytes/sec" % dl)
        P.add("%s_r" % dl, r"\LogicalDisk(%s:)\Disk Read Bytes/sec" % dl)
        P.add("%s_q" % dl, r"\LogicalDisk(%s:)\Current Disk Queue Length" % dl)
        P.add("%s_lat" % dl, r"\LogicalDisk(%s:)\Avg. Disk sec/Transfer" % dl)
    P.add("tz", r"\Thermal Zone Information(*)\Temperature")
    P.collect()
    time.sleep(1.0)
    P.collect()
    tz_ok = P.get("tz") is not None   # 足せても値が出ない PC がある（計器の実体が 0 個）= 値で確かめる
    G = Gpu()
    U = UeLog(a.uelog)
    cols = ["time", "late_ms", "wr_ms", "cpu_pct", "core_max_pct", "cpu_perf_pct", "cpu_freq_pct", "cpu_temp_c",
            "gpu_temp_c", "gpu_util_pct", "gpu_memutil_pct", "gpu_power_w", "gpu_mem_mb", "gpu_fan_pct", "gpu_throttle", "gpu_pstate", "gpu_age_s",
            "free_phys_mb", "commit_mb", "commit_limit_mb", "pagefile_pct", "pages_in_s", "pages_out_s",
            "C_write_kbs", "C_read_kbs", "C_queue", "C_lat_ms", "D_write_kbs", "D_read_kbs", "D_queue", "D_lat_ms",
            "ue_n", "ue_ws_mb", "ue_private_mb", "ue_cpu_pct", "ue_threads", "ue_log_age_s", "ue_log_lines", "ue_fps_est", "own_shot", "shot_snd", "shot_vol",
            "mon_cpu_pct"]
    with open(os.path.join(out, "meta.txt"), "w", encoding="utf-8") as f:
        f.write("始め %s ｜ 出力 %s ｜ CPU の論理コア %d\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), out, ncpu))
        f.write("取れた計器 %d・取れない計器 %d\n" % (len(P.h), len(P.fail)))
        for k, v in P.fail.items():
            f.write("  取れない: %s（%s）\n" % (k, v))
        f.write("CPU の温度: %s\n" % ("Thermal Zone の計器から（K → ℃）" if tz_ok else "取れない（この PC は管理者でないと出さない / 板が出さない）= 代わりに cpu_perf_pct・cpu_freq_pct（下がる = 絞られた）"))
        f.write("GPU: %s\n" % (G.err or "nvidia-smi -l 1（温度・使用率・電力・メモリ・ファン・絞りの理由・pstate）"))
        f.write("UE の fps: ログのフレームの番号の差から見積もる（番号は 1000 で回る = 500 fps を越えると読めない = タイトルの間は読まない）。正確な 30 秒の値 = events.log の [PERFW]\n")
        f.write("欄: " + ",".join(cols) + "\n")
        f.flush()
        os.fsync(f.fileno())
    fcsv = open(os.path.join(out, "mon.csv"), "w", encoding="utf-8", newline="\n")
    fev = open(os.path.join(out, "events.log"), "w", encoding="utf-8", newline="\n")
    fpr = open(os.path.join(out, "procs.log"), "w", encoding="utf-8", newline="\n")
    fcsv.write(",".join(cols) + "\n")
    fcsv.flush()
    os.fsync(fcsv.fileno())
    t_start = time.time()
    nxt = time.time() + 1.0
    wr_ms = 0.0
    ue_cpu_prev = {}
    all_cpu_prev = {}
    me = os.getpid()
    my_prev = None
    gpid = G.p.pid if G.p else -1
    n = 0
    stop_path = os.path.join(out, "stop")

    def fmt(v, f="%.1f"):
        return "" if v is None else (f % v)

    try:
        while True:
            dly = nxt - time.time()
            if dly > 0:
                time.sleep(dly)
            now = time.time()
            late = (now - nxt) * 1000.0
            nxt += 1.0
            if now - nxt > 5.0:
                nxt = now + 1.0   # 長く止まった後は追いかけない
            n += 1
            row = [datetime.datetime.fromtimestamp(now).strftime("%H:%M:%S.%f")[:-3], "%.0f" % late, "%.1f" % wr_ms]
            try:
                P.collect()
                cores = [P.get("c%d" % i) for i in range(ncpu)]
                cores = [c for c in cores if c is not None]
                tz = P.get("tz")
                row += [fmt(P.get("cpu")), fmt(max(cores) if cores else None), fmt(P.get("perf")), fmt(P.get("freq")), fmt((tz - 273.15) if tz else None)]
            except Exception as e:  # noqa: BLE001
                row += ["err %r" % (e,), "", "", "", ""]
            try:
                row += G.row(now)
            except Exception as e:  # noqa: BLE001
                row += ["err %r" % (e,)] + [""] * 8
            try:
                av, cm, cl = mem()
                row += ["%.0f" % av, "%.0f" % cm, "%.0f" % cl, fmt(P.get("pf")), fmt(P.get("pgin"), "%.0f"), fmt(P.get("pgout"), "%.0f")]
            except Exception as e:  # noqa: BLE001
                row += ["err %r" % (e,)] + [""] * 5
            for dl in ("C", "D"):
                w, r, q, lat = P.get("%s_w" % dl), P.get("%s_r" % dl), P.get("%s_q" % dl), P.get("%s_lat" % dl)
                row += [fmt(w / 1024.0 if w is not None else None, "%.0f"), fmt(r / 1024.0 if r is not None else None, "%.0f"), fmt(q, "%.0f"), fmt(lat * 1000.0 if lat is not None else None, "%.1f")]
            # UE のプロセス（名前が UnrealEditor で始まる物の和）と、自分の重さ
            try:
                procs = plist()
                ue = [(pid, th) for pid, nm, th in procs if nm.lower().startswith("unrealeditor")]
                ws = pv = cpu_d = 0.0
                th_n = 0
                cur = {}
                for pid, th in ue:
                    inf = pinfo(pid)
                    if inf is None:
                        continue
                    ws += inf[0]
                    pv += inf[1]
                    th_n += th
                    cur[pid] = inf[2]
                    if pid in ue_cpu_prev:
                        cpu_d += max(0.0, inf[2] - ue_cpu_prev[pid])
                ue_cpu_prev = cur
                row += [str(len(ue)), "%.0f" % ws if ue else "", "%.0f" % pv if ue else "", "%.1f" % (100.0 * cpu_d / ncpu) if ue else "", str(th_n) if ue else ""]
            except Exception as e:  # noqa: BLE001
                procs = []
                row += ["err %r" % (e,), "", "", "", ""]
            try:
                er = U.poll()
                age = (now - U.last_wall) if U.last_wall else None
                row += [er or fmt(age), str(U.lines), fmt(U.fps, "%.0f"), str(U.shot), str(U.swap), U.swap_vol]
                for l in U.keep:
                    fev.write("%s ｜ %s\n" % (row[0], l))
                if U.keep:
                    fev.flush()
                    os.fsync(fev.fileno())
            except Exception as e:  # noqa: BLE001
                row += ["err %r" % (e,), "", "", "", "", ""]
            try:
                mine = 0.0
                for pid in (me, gpid):
                    inf = pinfo(pid) if pid > 0 else None
                    if inf:
                        mine += inf[2]
                row.append("%.2f" % (100.0 * (mine - my_prev) / ncpu) if my_prev is not None else "")
                my_prev = mine
            except Exception:  # noqa: BLE001
                row.append("")
            # 10 秒ごと: 作業セットの大きい 6 つ・CPU を使った 4 つ
            if n % 10 == 0 and procs:
                try:
                    infos = []
                    cur = {}
                    for pid, nm, _th in procs:
                        inf = pinfo(pid)
                        if inf is None:
                            continue
                        cur[pid] = inf[2]
                        infos.append((nm, inf[0], inf[1], (inf[2] - all_cpu_prev[pid]) if pid in all_cpu_prev else 0.0))
                    all_cpu_prev = cur
                    top_ws = sorted(infos, key=lambda x: -x[1])[:6]
                    top_cpu = sorted(infos, key=lambda x: -x[3])[:4]
                    fpr.write("%s ｜ 作業セット: %s ｜ CPU（この 10 秒・全コアの %%）: %s ｜ 読めたプロセス %d / %d\n" % (
                        row[0], " ".join("%s %.0f" % (x[0], x[1]) for x in top_ws), " ".join("%s %.1f" % (x[0], 100.0 * x[3] / 10.0 / ncpu) for x in top_cpu), len(infos), len(procs)))
                    fpr.flush()
                    os.fsync(fpr.fileno())
                except Exception as e:  # noqa: BLE001
                    fpr.write("%s ｜ err %r\n" % (row[0], e))
            t0 = time.perf_counter()
            fcsv.write(",".join(row) + "\n")
            fcsv.flush()
            os.fsync(fcsv.fileno())
            wr_ms = (time.perf_counter() - t0) * 1000.0
            if os.path.exists(stop_path) or (a.sec > 0 and now - t_start >= a.sec):
                break
    finally:
        G.stop()
        for f in (fcsv, fev, fpr):
            try:
                f.flush()
                os.fsync(f.fileno())
                f.close()
            except Exception:  # noqa: BLE001
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
