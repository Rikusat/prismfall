#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_net_run.py — 形 A（docs/86 §1）= 描かないサーバー 1 本 + クライアント 1 本を同じ PC で起こし、決めた秒だけ回して閉じる（1 ジョブ）。

  ・サーバー = UnrealEditor <map> -server -nullrhi（ログ = <out>/server.log）
  ・クライアント = UnrealEditor 127.0.0.1:<port> -game -RenderOffscreen（ログ = <out>/client.log）
  ・遅れ・揺れ・欠け = UE の網の模擬（NetEmulation.PktLag / PktLagVariance / PktLoss）を両側の ExecCmds に入れる。
    🔴 --lag は「往復の遅れ ms」= 各側の PktLag は半分ずつ（docs/86 §12）
  ・RAM = 5 秒おきに 2 本の WorkingSet と Commit（wmic）+ 空きの物理メモリを読む → 最大と最小を出す
  ・終わり方: 秒が来たら両方を閉じる / どちらかが先に消えたら 🔴（落ちた）/ サーバーが聞き始めなければ 🔴

  py -3 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 60 --out <dir> [--lag 100 --jitter 10 --loss 2]
        [--server-exec "a, b"] [--client-exec "a, b"] [--server-only] [--client-vis offscreen|nullrhi]
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_runlock as RL  # noqa: E402

ENGINE = os.environ.get("XGEAR_ENGINE_DIR", r"C:\Program Files\Epic Games\UE_5.7\Engine")
ED = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor.exe")
UPROJECT = os.environ.get("XGEAR_UPROJECT", r"C:\UE\XGear5\XGear5.uproject")


def mem(pid):
    """(WorkingSet MB, Commit MB) か None（居ない）"""
    try:
        r = subprocess.run(["wmic", "process", "where", "processid=%d" % pid, "get", "PageFileUsage,WorkingSetSize", "/format:csv"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except Exception:  # noqa: BLE001
        return None
    for ln in (r.stdout or "").splitlines():
        p = [x.strip() for x in ln.split(",")]
        if len(p) == 3 and p[1].isdigit() and p[2].isdigit():
            return int(p[2]) / 1048576.0, int(p[1]) / 1024.0
    return None


def free_mb():
    try:
        r = subprocess.run(["wmic", "OS", "get", "FreePhysicalMemory", "/format:csv"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        for ln in (r.stdout or "").splitlines():
            p = [x.strip() for x in ln.split(",")]
            if len(p) == 2 and p[1].isdigit():
                return int(p[1]) / 1024.0
    except Exception:  # noqa: BLE001
        pass
    return float("nan")


def kill(p):
    if p and p.poll() is None:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)


def grep_log(path, pat):
    try:
        with open(path, "rb") as fh:
            return re.search(pat, fh.read().decode("utf-8", errors="replace")) is not None
    except Exception:  # noqa: BLE001
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--sec", type=float, default=60.0, help="クライアントが繋がってから回す秒")
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, default=7787)
    ap.add_argument("--lag", type=float, default=0.0, help="往復の遅れ ms（各側に半分ずつ）")
    ap.add_argument("--jitter", type=float, default=0.0, help="揺れ ms（各側）")
    ap.add_argument("--loss", type=float, default=0.0, help="欠け %%（各側）")
    ap.add_argument("--server-exec", default="")
    ap.add_argument("--client-exec", default="")
    ap.add_argument("--server-only", action="store_true", help="サーバーだけ（bot だけの試合・RAM の内訳）")
    ap.add_argument("--client-vis", default="offscreen", choices=["offscreen", "nullrhi"])
    ap.add_argument("--res", default="1600x900")
    ap.add_argument("--server-args", default="", help="サーバーの追加の引数（空白区切り・例 -UseFixedTimeStep -FPS=60 -FixedSeed = 段 5 の無人の試合）")
    ap.add_argument("--client-args", default="", help="LOAD1: クライアントの追加の引数（空白区切り・例 -XGearFrameRec=C:/xgear_tools/load1/x.csv）")
    ap.add_argument("--client-exe", default="", help="LOAD1: クライアントを別の実行ファイルで起こす（梱包した製品の版 = …/XGear5-Win64-Shipping.exe）。uproject と -game を付けない")
    ap.add_argument("--client2-exec", default=None, help="RI1 段 5a: 2 本目のクライアントを起こす（人が 2 人の形）。値 = その ExecCmds（空の字でも起こす）。ログ = <out>/client2.log")
    ap.add_argument("--client2-args", default="", help="2 本目のクライアントの追加の引数（空白区切り）")
    ap.add_argument("--client2-vis", default="nullrhi", choices=["offscreen", "nullrhi"], help="2 本目の描き方（既定 = 描かない = メモリを食わない）")
    ap.add_argument("--until", default="", help="サーバーのログにこの正規表現が出たら終える（--sec は上限になる）")
    ap.add_argument("--by-hand", action="store_true", help="RI1: 包み（tools/xgear_job.py）を通さずに手で起こす時（Ric）")
    a = ap.parse_args()
    # 🔴 RI1 段 1（DESIGN_ri1 §11）: 包みの門（印の無い直の起動 = rc 6・同じ札の 2 つ目 = rc 5）
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import xgear_job as _xjob
    _xjob.gate("net_run %s" % os.path.basename(a.map), by_hand=a.by_hand)
    os.makedirs(a.out, exist_ok=True)
    # 🔴 ログは ASCII の場所へ（全角の入った場所を絶対パスのログの引数で渡すと 1 行も書かれなかった = 2026-11-19）→ 終わりに <out> へ写す
    LOGD = os.path.join(os.path.dirname(UPROJECT), "Saved", "Logs")
    slog, clog = os.path.join(LOGD, "XGearNet_server.log"), os.path.join(LOGD, "XGearNet_client.log")
    clog2 = os.path.join(LOGD, "XGearNet_client2.log")
    for f in (slog, clog, clog2):
        if os.path.exists(f):
            os.remove(f)
    if RL.ue_running():
        print("[NET-RUN] 🔴 UnrealEditor が動いている = 起こさない（1 本ずつの決まり）")
        return 3
    if not RL.acquire("net_run %s" % os.path.basename(a.map), quiet=True):
        print("[NET-RUN] 🔴 実行の鍵を取れない")
        return 3
    emu = []
    if a.lag > 0:
        emu.append("NetEmulation.PktLag %d" % round(a.lag / 2.0))
    if a.jitter > 0:
        emu.append("NetEmulation.PktLagVariance %d" % round(a.jitter))
    if a.loss > 0:
        emu.append("NetEmulation.PktLoss %g" % a.loss)
    sx = ", ".join([x for x in emu + [a.server_exec] if x])
    cx = ", ".join([x for x in emu + [a.client_exec] if x])
    srv = cli = cli2 = None
    rc = 0
    t_start = time.time()
    peaks = {"srv_ws": 0.0, "srv_cm": 0.0, "cli_ws": 0.0, "cli_cm": 0.0, "free_min": 1e9, "free0": free_mb()}
    try:
        # 🔴 Git Bash は /Game/… を C:/Program Files/Git/Game/… に書き換える（MSYS_NO_PATHCONV=1 を付け忘れた形）= ここで戻す
        a.map = re.sub(r"^[A-Za-z]:/.*?(?=/Game/)", "", a.map.replace("\\", "/"))
        cmd = [ED, UPROJECT, a.map, "-server", "-nullrhi", "-unattended", "-nosplash", "-port=%d" % a.port, "-log=XGearNet_server.log",
               "-XGearNoSavedSettings",   # 🔴 段 6: 自動のランは Ric の保存した設定を読まない
               # 🔴 段 2（docs/86 §3b）: サーバーのエンジンは 60 /s（既定 30）= 1 回に 2 刻み
               "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=60"]
        cmd += [x for x in a.server_args.split() if x]
        if sx:
            cmd.append("-ExecCmds=" + sx)
        srv = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t0 = time.time()
        while time.time() - t0 < 300:
            if srv.poll() is not None:
                print("[NET-RUN] 🔴 サーバーが起動の途中で消えた（rc %s）" % srv.returncode)
                return 2
            if grep_log(slog, r"(NetDriver\S* listening on port|Bringing World .* up for play)"):   # 🔴 「Control listening on port 1985」（トレースの口）を拾わない
                break
            time.sleep(2)
        else:
            print("[NET-RUN] 🔴 サーバーが 300 秒で聞き始めない")
            return 2
        t_listen = time.time() - t0
        print("[NET-RUN] サーバーが聞き始めた（%.0f 秒）" % t_listen, flush=True)
        if not a.server_only:
            w, h = a.res.split("x")
            vis = ["-nullrhi"] if a.client_vis == "nullrhi" else ["-RenderOffscreen", "-ResX=" + w, "-ResY=" + h]
            cmd = [ED, UPROJECT, "127.0.0.1:%d" % a.port, "-game", *vis, "-unattended", "-nosplash", "-log=XGearNet_client.log", "-XGearNoSavedSettings"]
            if a.client_exe:   # 🔴 LOAD1: 梱包した版（製品の版はログが出ない = 計器のファイルで読む）
                cmd = [a.client_exe, "127.0.0.1:%d" % a.port, *vis, "-unattended", "-nosplash", "-XGearNoSavedSettings"]
            cmd += [x for x in a.client_args.split() if x]
            if cx:
                cmd.append("-ExecCmds=" + cx)
            cli = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            t1 = time.time()
            joined = False
            while time.time() - t1 < 300:
                if cli.poll() is not None or srv.poll() is not None:
                    print("[NET-RUN] 🔴 繋がる前にどちらかが消えた（srv %s / cli %s）" % (srv.poll(), cli.poll()))
                    return 2
                if grep_log(slog, r"(Join succeeded|Join request)"):
                    joined = True
                    break
                time.sleep(2)
            print("[NET-RUN] クライアント %s（%.0f 秒）" % ("が入った" if joined else "🔴 が 300 秒で入らない", time.time() - t1), flush=True)
            if not joined:
                rc = 2
            if joined and a.client2_exec is not None:   # RI1 段 5a: 人が 2 人の形（1 本目が入ってから 2 本目を起こす = 入った順が決まる）
                vis2 = ["-nullrhi"] if a.client2_vis == "nullrhi" else ["-RenderOffscreen", "-ResX=" + w, "-ResY=" + h]
                cmd = [ED, UPROJECT, "127.0.0.1:%d" % a.port, "-game", *vis2, "-unattended", "-nosplash", "-log=XGearNet_client2.log", "-XGearNoSavedSettings"]
                cmd += [x for x in a.client2_args.split() if x]
                cx2 = ", ".join([x for x in emu + [a.client2_exec] if x])
                if cx2:
                    cmd.append("-ExecCmds=" + cx2)
                n_join0 = len(re.findall(r"Join succeeded", open(slog, encoding="utf-8", errors="replace").read()))
                cli2 = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                t1 = time.time()
                joined2 = False
                while time.time() - t1 < 300:
                    if cli2.poll() is not None or cli.poll() is not None or srv.poll() is not None:
                        print("[NET-RUN] 🔴 2 本目が繋がる前にどれかが消えた（srv %s / cli %s / cli2 %s）" % (srv.poll(), cli.poll(), cli2.poll()))
                        return 2
                    if len(re.findall(r"Join succeeded", open(slog, encoding="utf-8", errors="replace").read())) > n_join0:
                        joined2 = True
                        break
                    time.sleep(2)
                print("[NET-RUN] 2 本目のクライアント %s（%.0f 秒）" % ("が入った" if joined2 else "🔴 が 300 秒で入らない", time.time() - t1), flush=True)
                if not joined2:
                    rc = 2
        t2 = time.time()
        while time.time() - t2 < a.sec:
            if cli2 and cli2.poll() is not None:
                print("[NET-RUN] 🔴 回している間に 2 本目のクライアントが消えた（%s・%.0f 秒）" % (cli2.poll(), time.time() - t2))
                rc = 2
                break
            if srv.poll() is not None or (cli and cli.poll() is not None):
                print("[NET-RUN] 🔴 回している間にどちらかが消えた（srv %s / cli %s・%.0f 秒）" % (srv.poll(), cli.poll() if cli else "-", time.time() - t2))
                rc = 2
                break
            m = mem(srv.pid)
            if m:
                peaks["srv_ws"], peaks["srv_cm"] = max(peaks["srv_ws"], m[0]), max(peaks["srv_cm"], m[1])
            if cli:
                m = mem(cli.pid)
                if m:
                    peaks["cli_ws"], peaks["cli_cm"] = max(peaks["cli_ws"], m[0]), max(peaks["cli_cm"], m[1])
            if cli2:
                m = mem(cli2.pid)
                if m:
                    peaks["cli2_cm"] = max(peaks.get("cli2_cm", 0.0), m[1])
            peaks["free_min"] = min(peaks["free_min"], free_mb())
            if a.until and grep_log(slog, a.until):
                print("[NET-RUN] 終わりの行が出た（%.0f 秒）" % (time.time() - t2), flush=True)
                break
            time.sleep(2 if a.until else 5)
    finally:
        kill(cli2)
        kill(cli)
        kill(srv)
        time.sleep(2)
        RL.release()
        import shutil
        for src, dst in ((slog, "server.log"), (clog, "client.log"), (clog2, "client2.log")):
            if os.path.exists(src):
                shutil.copy(src, os.path.join(a.out, dst))
    line = ("[NET-RUN] %s ｜ %s・回した %.0f 秒（全体 %.0f 秒）｜ 遅れ 往復 %g ms・揺れ %g・欠け %g%% ｜ RAM 最大: サーバー WS %.0f / Commit %.0f MB・"
            "クライアント WS %.0f / Commit %.0f MB・合計 Commit %.0f MB ｜ 空きの物理メモリ 起動前 %.0f → 最小 %.0f MB" % (
                "✅" if rc == 0 else "🔴", "サーバーだけ" if a.server_only else "サーバー + クライアント", a.sec, time.time() - t_start, a.lag, a.jitter, a.loss,
                peaks["srv_ws"], peaks["srv_cm"], peaks["cli_ws"], peaks["cli_cm"], peaks["srv_cm"] + peaks["cli_cm"], peaks["free0"], peaks["free_min"]))
    if "cli2_cm" in peaks:
        line += " ｜ 2 本目のクライアント Commit 最大 %.0f MB" % peaks["cli2_cm"]
    print(line)
    with open(os.path.join(a.out, "net_run.txt"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
