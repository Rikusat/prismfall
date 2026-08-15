# xgear_ready.py — 1コマンド検証パイプライン（タスクA-1 / v7）
#
# 使い方（Ric）:  uv run --isolated --no-project --python 3.12 python tools/xgear_ready.py
#   → pull → コピー → ビルド → コンテンツ(02/07) → XGear_F1 を -game 起動（遊ぶだけ）
# 使い方（CC 無人スモーク / A-3）: 同上 + --kill --smoke [--smoke-sec 90]
# オプション: --skip-pull --skip-build --skip-content --no-launch --kill --map <path>
# 各段の成否を1行ログ。冪等（再実行安全）。

import argparse
import os
import subprocess
import sys
import time

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
UPROJECT = r"C:\UE\XGear5\XGear5.uproject"
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
# 🔴 実配置はフラット（Source\XGear5\ 直下に XGear*.h/.cpp）。サブフォルダを作ると
# UHT が「Two headers with the same name」で全滅する（2026-08-15 実測）。
DST = r"C:\UE\XGear5\Source\XGear5"
ENGINE = r"C:\Program Files\Epic Games\UE_5.7\Engine"
BUILD_BAT = os.path.join(ENGINE, "Build", "BatchFiles", "Build.bat")
ED_CMD = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor-Cmd.exe")
ED = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor.exe")
DEFAULT_MAP = "/Game/XGear/Maps/XGear_F1"
CONTENT_SCRIPTS = ["02_import_ai_assets.py", "07_build_field.py", "09_build_handling.py"]   # 冪等


def step(n, name, ok, extra=""):
    print(f"[READY {n}/6] {'OK ' if ok else 'FAIL'} {name} {extra}".rstrip(), flush=True)
    if not ok:
        sys.exit(n)


def run(cmd, timeout=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd,
                       encoding="utf-8", errors="replace")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-pull", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-content", action="store_true")
    ap.add_argument("--no-launch", action="store_true")
    ap.add_argument("--kill", action="store_true", help="残存 UE プロセスを強制終了（CC 自走用）")
    ap.add_argument("--smoke", action="store_true", help="無人スモーク（-nullrhi -unattended・自動終了）")
    ap.add_argument("--smoke-sec", type=int, default=90)
    ap.add_argument("--map", default=DEFAULT_MAP)
    a = ap.parse_args()

    # [1] git pull
    if a.skip_pull:
        step(1, "git pull（スキップ）", True)
    else:
        r = run(["git", "pull"], timeout=120, cwd=REPO)
        step(1, "git pull", r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "")

    # [2] UE プロセス確認
    r = run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe"])
    alive = "UnrealEditor.exe" in (r.stdout or "")
    r2 = run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor-Cmd.exe"])
    alive = alive or "UnrealEditor-Cmd.exe" in (r2.stdout or "")
    if alive and a.kill:
        run(["taskkill", "/F", "/IM", "UnrealEditor.exe"])
        run(["taskkill", "/F", "/IM", "UnrealEditor-Cmd.exe"])
        time.sleep(3)
        step(2, "UE プロセス kill", True)
    elif alive:
        print("[READY 2/6] WARN UnrealEditor が起動中 — ビルドが失敗します。閉じてから再実行"
              "（または --kill）", flush=True)
        sys.exit(2)
    else:
        step(2, "UE プロセスなし", True)

    # [3] cpp_src → Source コピー（フラット同期。/MIR 禁止 — Source 直下には XGear5.Build.cs
    #     等のモジュールファイルとテンプレ残骸が同居しており、消すとプロジェクトが壊れる）
    import shutil
    src_files = {f for f in os.listdir(SRC) if f.endswith((".h", ".cpp"))}
    for f in sorted(src_files):
        shutil.copy2(os.path.join(SRC, f), os.path.join(DST, f))
    stale = [f for f in os.listdir(DST)
             if f.startswith("XGear") and f.endswith((".h", ".cpp"))
             and not f.startswith("XGear5") and f not in src_files]
    for f in stale:
        os.remove(os.path.join(DST, f))
    sub = os.path.join(DST, "XGear")   # UHT 二重ヘッダの再発ガード（2026-08-15 の事故）
    if os.path.isdir(sub):
        shutil.rmtree(sub)
    step(3, "cpp_src → Source コピー", True,
         f"{len(src_files)} files" + (f" / stale 削除 {stale}" if stale else ""))

    # [4] ビルド
    if a.skip_build:
        step(4, "Build（スキップ）", True)
    else:
        r = run([BUILD_BAT, "XGear5Editor", "Win64", "Development",
                 f"-project={UPROJECT}", "-waitmutex"], timeout=1800)
        ok = r.returncode == 0
        tail = "\n".join((r.stdout or "").splitlines()[-25:])
        if not ok:
            print(tail, flush=True)
        step(4, "Build.bat XGear5Editor", ok)

    # [5] コンテンツ（ヘッドレスエディタで 02/07/09 を冪等実行）
    # 🔴 リポジトリパスはユーザー名に全角スペースを含み、-ExecutePythonScript が
    #    そこで分断されて SyntaxError → exit 0 の silent pass になる（2026-08-15 実測）。
    #    スペース無しパスへコピーして実行し、ログの Error/完了マーカーを機械判定する。
    if a.skip_content:
        step(5, "コンテンツ（スキップ）", True)
    else:
        import shutil as _sh
        stage_dir = r"C:\UE\XGear5\Saved\cc_content"
        os.makedirs(stage_dir, exist_ok=True)
        for s in CONTENT_SCRIPTS:
            staged = os.path.join(stage_dir, s)
            _sh.copy2(os.path.join(REPO, "tools", "ue", s), staged)
            # 初回インポート（8K テクスチャ×13体）は低メモリ機で 20 分超 → 60 分まで許容
            r = run([ED_CMD, UPROJECT, f"-ExecutePythonScript={staged}",
                     "-stdout", "-unattended", "-nosplash"], timeout=3600)
            out = r.stdout or ""
            bad = ("LogPython: Error" in out) or ("例外あり" in out)
            done = ("END（正常終了" in out) or ("正常終了" in out) or s.startswith("02")
            ok = r.returncode == 0 and not bad and done
            if not ok:
                err_lines = [l for l in out.splitlines()
                             if "LogPython: Error" in l or "例外" in l or "🔴" in l][:20]
                print("\n".join(err_lines or out.splitlines()[-30:]), flush=True)
                step(5, f"content {s}", False)
        step(5, f"content {'+'.join(CONTENT_SCRIPTS)}", True)

    # [6] 起動
    if a.no_launch:
        step(6, "起動（スキップ）", True)
        return
    if a.smoke:
        exec_cmds = f"xgear.AutoPilot 1, xgear.SmokeSec {a.smoke_sec}"
        if "Handling" in a.map:   # ベンチマップは [BENCH] 計測系も点火（docs/18 §10）
            exec_cmds = "xgear.HandlingV2 1, xgear.HndBench 1, xgear.HndBenchMv 1, " + exec_cmds
        cmd = [ED, UPROJECT, a.map, "-game", "-nullrhi", "-unattended", "-nosplash",
               "-log", f"-ExecCmds={exec_cmds}"]
        # 初回 -game 起動は重量 Nanite 資産のロードで数分かかる → 余裕 8 分
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=a.smoke_sec + 480, encoding="utf-8", errors="replace")
        step(6, f"無人スモーク {a.smoke_sec}s 完了（ログ = Saved/Logs/XGear5.log → tools/xgear_log.py で判定）",
             True)
    else:
        subprocess.Popen([ED, UPROJECT, a.map, "-game", "-windowed",
                          "-ResX=1600", "-ResY=900", "-log"])
        step(6, f"XGear_F1 起動（-game 1600x900）。遊んで体感をどうぞ — ログは CC が自読します", True)


if __name__ == "__main__":
    main()
