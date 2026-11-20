# xgear_perf.py — 実 RHI の frame 実測ランナー + 版ごとの推移台帳（v30 不具合32 / [PERF] 常設強化）
#
# 目的:
#   ① **実 RHI で計測する**（-nullrhi は計測不能 = v25/v26 の教訓。docs/13 §12.1）
#   ② 計測条件（マップ/解像度/秒数/追加 cvar）を**コマンド 1 本に固定**する
#
# 🔴 v130 §0 裁定（Ric）: **版間比較をやめる。退行の判定は「60fps を割ったか」だけ。**
#   理由 = v129 の実測で、同条件 4 本が **71 / 81 / 86 / 95 fps**（床 **24 fps**）だった。
#   床が 24fps では、版間の差のほとんどが雑音である（docs/59 C-51）。
#   → 履歴の記録は**続ける**（傾向を見る資料として有用）が、
#     **「前版より下がった」を退行と呼ばない**。呼ぶのは **60fps を割ったとき**だけ。
#
#   ③ 結果を `data/perf_history.json` に**版ごとに記録**する（傾向の資料。
#      「積み上げで気づいたら重い」を、版を上げるたびの 1 行で見えるようにする）
#
# 使い方:
#   py -3 tools/xgear_perf.py --run --sec 500 --label v30_baseline          # 全セッション実測
#   py -3 tools/xgear_perf.py --run --sec 150 --extra "xgear.KingTestSec 20" --label king_on
#   py -3 tools/xgear_perf.py --record --label v30                          # 最新ログから台帳へ追記
#   py -3 tools/xgear_perf.py --list                                        # 版ごとの推移
#
# 🔴 罠（実測済み）:
#   - Git Bash 直叩きは `/Game/...` を `C:/Program Files/Git/Game/...` に変換し、
#     「マップが無い」で即終了する（v14 の罠 / 本ツール自身が v30 で踏んで確認）。
#     → subprocess のリスト引数で起動する（ready と同じ経路）。
#   - UE を並行実行するとログが XGear5_2.log に逃げる（docs/13 §14）→ 起動前に必ず確認。

import argparse
import json
import os
import re
import subprocess
import sys
import time

try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:  # noqa: BLE001
    pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPROJECT = r"C:\UE\XGear5\XGear5.uproject"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_settings_guard import SettingsGuard   # noqa: E402  C-2R §0: 試験起動は UE の保存設定を変えない
ED = r"C:\Program Files\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe"
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
HISTORY = os.path.join(REPO, "data", "perf_history.json")
MAPS = {"f1": "/Game/XGear/Maps/XGear_F1", "f2": "/Game/XGear/Maps/XGear_F2"}
HEARTBEAT = 30


def ue_alive():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe"],
                       capture_output=True, text=True)
    r2 = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor-Cmd.exe"],
                        capture_output=True, text=True)
    return "UnrealEditor" in (r.stdout or "") + (r2.stdout or "")


def parse_log(path=UE_LOG):
    """実測ログから [PERF] 系を抽出する。実 RHI でない場合は valid=False（合否を出さない）。"""
    out = {"valid": False, "why": "", "windows": []}
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        out["why"] = f"ログが読めない: {e}"
        return out
    if "nullrhi" in text[:20000].lower():
        out["why"] = "-nullrhi = 描画していない（計測不能）"
        return out
    m = re.search(r'Command Line:.*?-ResX=(\d+).*?-ResY=(\d+)', text)
    out["res"] = f"{m.group(1)}x{m.group(2)}" if m else "(既定)"
    m = re.search(r'XGear cpp (v[\d.]+)', text)
    out["build"] = m.group(1) if m else "?"
    m = re.search(r'Command Line: (/Game/\S+)', text)
    out["map"] = (m.group(1).rsplit("/", 1)[-1]) if m else "?"
    # v30 [PERFW] 30s 窓（無ければ旧版バイナリ = final のみ）
    for w in re.finditer(
            r'\[PERFW\] t=(\d+)s frame ([\d.]+)ms.*?game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+)'
            r'(?: / hitch>33ms (\d+) / >100ms (\d+))?',
            text):
        out["windows"].append({"t": int(w.group(1)), "ms": float(w.group(2)),
                               "game": float(w.group(3)), "render": float(w.group(4)),
                               "gpu": float(w.group(5)),
                               "h33": int(w.group(6) or 0), "h100": int(w.group(7) or 0)})
    m = re.search(r'\[PERF\] avg frame ([\d.]+)ms（([\d.]+) fps 相当 / (\d+) フレーム）', text)
    if m:
        out["avg_ms"], out["fps"], out["frames"] = float(m.group(1)), float(m.group(2)), int(m.group(3))
    m = re.search(r'\[PERF\] steady avg\（t>=(\d+)s\）([\d.]+)ms', text)
    if m:
        out["steady_ms"] = float(m.group(2))
    m = re.search(r'\[PERF2\] game ([\d.]+)ms / render ([\d.]+)ms / GPU ([\d.]+)ms → \*\*(\S+?) 律速\*\*',
                  text)
    if m:
        out["game_ms"], out["render_ms"], out["gpu_ms"] = (float(m.group(1)), float(m.group(2)),
                                                           float(m.group(3)))
        out["bottleneck"] = m.group(4)
    m = re.search(r'NaNResets: (\d+)', text)
    out["nan"] = int(m.group(1)) if m else None
    if "avg_ms" not in out:
        out["why"] = "[PERF] 最終行が無い（SmokeSec 未完走か旧版）。同じログの他タグを確認すること"
        return out
    # steady が無い旧版は窓から補完（窓も無ければ avg のみ）
    if "steady_ms" not in out and out["windows"]:
        st = [w["ms"] for w in out["windows"] if w["t"] >= 60]
        if st:
            out["steady_ms"] = round(sum(st) / len(st), 1)
    out["valid"] = True
    return out


def show(r, label=""):
    if not r["valid"]:
        print(f"[PERF-RUN] 🔴 計測不能: {r['why']}")
        return
    steady = f" / steady(t>=60s) {r['steady_ms']:.1f}ms" if "steady_ms" in r else ""
    print(f"[PERF-RUN] {label} {r.get('build', '?')} {r.get('map', '?')} {r.get('res', '?')}: "
          f"avg {r['avg_ms']:.1f}ms（{r['fps']:.0f}fps）{steady}")
    if "game_ms" in r:
        print(f"[PERF-RUN]   [PERF2] game {r['game_ms']:.1f} / render {r['render_ms']:.1f} / "
              f"GPU {r['gpu_ms']:.1f} → **{r.get('bottleneck', '?')} 律速** / NaN {r.get('nan')}")
    for w in r["windows"]:
        print(f"[PERF-RUN]   [PERFW] t={w['t']:>3}s {w['ms']:5.1f}ms  "
              f"(game {w['game']:.1f} / render {w['render']:.1f} / gpu {w['gpu']:.1f})"
              f"  hitch33={w.get('h33', 0)} hitch100={w.get('h100', 0)}")


def record(r, label, extra=""):
    hist = []
    if os.path.exists(HISTORY):
        try:
            hist = json.load(open(HISTORY, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            hist = []
    e = {"label": label, "build": r.get("build"), "map": r.get("map"), "res": r.get("res"),
         "avg_ms": r.get("avg_ms"), "steady_ms": r.get("steady_ms"),
         "game_ms": r.get("game_ms"), "render_ms": r.get("render_ms"), "gpu_ms": r.get("gpu_ms"),
         "bottleneck": r.get("bottleneck"), "nan": r.get("nan"), "frames": r.get("frames"),
         "extra": extra, "when": time.strftime("%Y-%m-%d %H:%M")}
    hist.append(e)
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(hist, open(HISTORY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[PERF-RUN] 台帳へ追記: {HISTORY}（{len(hist)} 件）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="実 RHI 計測ランを 1 本実行して解析")
    ap.add_argument("--record", action="store_true", help="結果を data/perf_history.json へ追記")
    ap.add_argument("--list", action="store_true", help="台帳の推移を表示")
    ap.add_argument("--parse", default="", help="既存ログを解析するだけ（パス省略時 = 最新）")
    ap.add_argument("--sec", type=int, default=150)
    ap.add_argument("--map", default="f2", choices=["f1", "f2"])
    ap.add_argument("--res", default="1600x900", help="Ric 実走と同条件が既定（版間比較の固定条件）")
    ap.add_argument("--extra", default="", help="追加 ExecCmds（例 'xgear.KingTestSec 20'）")
    ap.add_argument("--label", default="")
    ap.add_argument("--kill", action="store_true", help="残存 UE を強制終了してから実行")
    a = ap.parse_args()

    if a.list:
        if not os.path.exists(HISTORY):
            print("（台帳なし）")
            return 0
        for e in json.load(open(HISTORY, encoding="utf-8")):
            st = f"{e['steady_ms']:.1f}" if e.get("steady_ms") else "  - "
            print(f"{e['when']}  {e.get('build', '?'):6} {e['label']:<22} avg {e['avg_ms']:5.1f}ms "
                  f"steady {st}ms  g/r/G {e.get('game_ms', 0):.1f}/{e.get('render_ms', 0):.1f}/"
                  f"{e.get('gpu_ms', 0):.1f}  {e.get('map', '')}@{e.get('res', '')} {e.get('extra', '')}")
        return 0

    if a.parse or (not a.run and not a.record):
        r = parse_log(a.parse or UE_LOG)
        show(r, a.label)
        if a.record and r["valid"]:
            record(r, a.label or "manual", a.extra)
        return 0 if r["valid"] else 1

    if a.run:
        if ue_alive():
            if not a.kill:
                print("[PERF-RUN] 🔴 UnrealEditor が起動中 — ログが XGear5_2.log に逃げて計測が壊れる"
                      "（docs/13 §14）。閉じるか --kill を付けること")
                return 2
            subprocess.run(["taskkill", "/F", "/IM", "UnrealEditor.exe"], capture_output=True)
            subprocess.run(["taskkill", "/F", "/IM", "UnrealEditor-Cmd.exe"], capture_output=True)
            time.sleep(3)
        rx, ry = a.res.lower().split("x")
        cmds = f"xgear.AutoPilot 1, xgear.SmokeSec {a.sec}"
        if a.extra:
            cmds += f", {a.extra}"
        cmd = [ED, UPROJECT, MAPS[a.map], "-game", "-RenderOffscreen",
               f"-ResX={rx}", f"-ResY={ry}", "-unattended", "-nosplash", "-log",
               "-XGearNoSavedSettings",   # 🔴 段 6: 自動のランは Ric の保存した設定を読まない
               f"-ExecCmds={cmds}"]
        print(f"[PERF-RUN] 開始 {a.label or '(no label)'}: {a.map} {a.res} {a.sec}s"
              f" extra='{a.extra}'（上限 {a.sec + 480}s）")
        t0 = time.time()
        # 🔴 C-2R §0: 試験起動は UE の保存設定（GameUserSettings.ini）を変えない（終了後に違えば戻す）
        _guard = SettingsGuard("perf")
        _guard.__enter__()
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        next_beat = HEARTBEAT
        while True:
            rc = p.poll()
            el = time.time() - t0
            if rc is not None:
                break
            if el > a.sec + 480:
                p.kill()
                print(f"[PERF-RUN] 🔴 TIMEOUT {int(el)}s → 強制終了")
                p.wait()
                _guard.__exit__(None, None, None)
                return 3
            if el >= next_beat:
                next_beat += HEARTBEAT
                print(f"[PERF-RUN] … 実行中 {int(el)}s（起動 + {a.sec}s 計測）", flush=True)
            time.sleep(2)
        _guard.__exit__(None, None, None)
        dur = time.time() - t0
        # 🔴 v14 の silent pass 対策: 要求秒数を走っていなければ完走ではない
        if dur < a.sec * 0.5:
            print(f"[PERF-RUN] 🔴 {dur:.0f}s で終了（要求 {a.sec}s）= 完走していない。"
                  f"マップパス/引数/ログ末尾を確認")
            return 4
        print(f"[PERF-RUN] 完走 {dur:.0f}s → 解析")
        r = parse_log(UE_LOG)
        show(r, a.label)
        if not r["valid"]:
            return 1
        if a.record:
            record(r, a.label or "run", a.extra)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
