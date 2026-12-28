# xgear_ready.py — 1コマンド検証パイプライン（タスクA-1 / v7.1）
#
# 使い方（Ric）:  py -3 tools/xgear_ready.py
#   → pull → コピー → ビルド → コンテンツ(02/07/09) → XGear_F1 を -game 起動（遊ぶだけ）
# 使い方（CC 無人スモーク / A-3）: 同上 + --kill --smoke [--smoke-sec 90]
# 使い方（CC 実光学ルックデブ / 不具合14）: --kill --lookdev
#   → 実 RHI で自動走行 + 指定秒スクリーンショット（+ Guardian 執行演出の強制発火）→ CC が画像を実見
# オプション: --skip-pull --skip-build --skip-content --no-launch --kill --map <path>
#             --lookdev [--shots "8;15;24.6"] [--force-attack 24] [--windowed]
#
# v7.1（不具合13 対応）:
#  - ビルドと 02/07/09 は個別ステップ表示（開始・終了・所要秒・タイムアウト上限を明示）
#  - 実行中は 30 秒ごとにハートビート（UE の再ビルド/シェーダー処理は数分沈黙する = ハングではない）
#  - 異常終了時はログから Error/Fatal を自動抽出して表示
# 各段の成否を1行ログ。冪等（再実行安全）。

import argparse
import atexit
import contextlib
import glob
import json
import os
import subprocess
import sys
import time

# cp932 コンソールで UE ログ中の絵文字を印字すると UnicodeEncodeError で ready 自身が落ちる（v9 実測）
# → エンコーディングは維持しつつ、非対応文字だけ置換する
try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:  # noqa: BLE001
    pass

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
# 🔴 `__file__` を使わない: test_ready_selfcheck.py は本ファイルの前半を `exec` して
#    ラベル生成などを検査する（= `__file__` が無い名前空間で走る）。v53 実装時に実際に踏んだ。
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cache   # noqa: E402  — v53 §3: 省略の三条件を実装した唯一の判定器

UPROJECT = r"C:\UE\XGear5\XGear5.uproject"
from xgear_settings_guard import SettingsGuard   # noqa: E402  C-2R §0: 試験起動は UE の保存設定を変えない（tools は上で path に入っている）
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
# 🔴 実配置はフラット（Source\XGear5\ 直下に XGear*.h/.cpp）。サブフォルダを作ると
# UHT が「Two headers with the same name」で全滅する（2026-08-15 実測）。
DST = r"C:\UE\XGear5\Source\XGear5"
ENGINE = r"C:\Program Files\Epic Games\UE_5.7\Engine"
BUILD_BAT = os.path.join(ENGINE, "Build", "BatchFiles", "Build.bat")
ED_CMD = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor-Cmd.exe")
ED = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor.exe")
# 🔴 v50.1 不具合57: 正典マップ = XGear_F2（docs/25 サーキット・v24-25 方向性確定 §2.0b）。
#   旧既定 XGear_F1（field.glb）は F-2 移行後も既定に残置され、v31 以降の検収指示から
#   `--field f2` が消えたことで**素の ready が旧マップに落ち続けていた**（v50 で Ric が目撃）。
#   既定を正典へ反転。F1 は考古用に --field f1 で明示時のみ（[FEAT] レベル名ゲートが 🔴 を出す）。
DEFAULT_MAP = "/Game/XGear/Maps/XGear_F2"
# v50.1: 旧 F1 列（07_build_field = 隔離済み field.glb）。--field f1 明示時のみ
CONTENT_SCRIPTS = ["02_import_ai_assets.py", "07_build_field.py", "09_build_handling.py",   # 冪等
                   "16_build_look_roughness.py"]   # v201 ③: 材質の roughness の床（F-1 の列でも掛け直す）
F2_MAP = "/Game/XGear/Maps/XGear_F2"
# 🔴 不具合30 の付随調査で判明: **02 が f2 の列に無かった**ため、`--field f2` では
#    `KING_GATE_01`（v19 で KEYS に追加した王の扉）が**永久に取り込まれず、扉が出なかった**。
#    02 は冪等（既存キーは skip）なので列に入れて構わない。
F2_CONTENT = ["02_import_ai_assets.py", "10_build_f2.py", "11_reimport_gears.py",
              "12_import_guardian_motions.py", "13_build_king_gate_mat.py",
              "14_import_ui_thumbs.py",   # v42 §2: 機体選択のヒーロー画像 UI テクスチャ
              # 🔴 v136 / docs/67 §3.2: 頂点色を発光として読むマスター（亜空間の裂け目ほか）
              "15_build_vertex_emissive.py",
              # 🔴 v201 ③ / docs/13 §26.5: 材質の roughness の床（MPC + マスター材へ Lerp + glTF の親の張り替え）。
              #   10 / 11 / 12 の後に置く（挟む相手がそろってから）
              "16_build_look_roughness.py",
              # 🔴 L-A ビット 2（docs/80 §6.3）: LUT の取り込み（CC と共通の資産 /Game/XGear/Look）
              "19_build_look_la.py"]
# 🔴 C-2: CORE CONQUEST の盤面（docs/78・REPORT_C1 §3）。--field cc のときだけ。PRISMFALL の列（F2 / F1）には足さない。
#   02 = 機体（CC_<ROLE>_01）と RELIC_01 の取込 / 17 = 盤面の生成（Warden・Mob を置かない・GameMode = XGearCCGameMode）。
#   17 の入力は tools/cc_layout.py --emit の生成物（data/cc_*.build.json）= content の前に必ず作り直す（下）。
# 🔴 Ric 2026-11-24（指示 7）: 目的 = CORE CONQUEST・ハローベイスンの配布 1 つ = --field cc の既定の盤面はハローベイスン（盤面 A = BasinA は --map で明示）
CC_MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"
CC_CONTENT = ["02_import_ai_assets.py", "17_build_cc_basin.py",
              "20_import_cc_kit.py",   # 🔴 C-2N-D: 盤面の資産（柱・門・橋脚・遮蔽・縁の岩）= CC の列だけ（PRISMFALL の 02 の入力に混ぜない）。18 の前
              "18_build_cc_kit.py",    # C-2N-B: 18 = 設計の道具の盤面
              "19_build_look_la.py",   # L-A ビット 2: LUT（PRISMFALL の列と共通）
              "21_build_cc_view_emissive.py",  # 完成フェーズ 段 4: 見えの器（見せ弾・帯・区画）の材（CC の列だけ）
              "22_build_cc_vfx.py",            # 🔴 段 6 c（docs/92 §6）: Niagara の効果の材と効果（C++ の XGearCCVfxBuild が雛形から組む = ビルドの後に走る）
              "30_build_cc_vfx2.py",           # 🔴 P1 VFX（docs/78 §5z-8）: 新しい効果の材と効果 /Game/XGear/VFX2（22 の後 = 材の表と欠片のメッシュが在ってから・式 = tools/vfx/x1_shaders.py）
              "33_build_cc_vfx5.py",           # 🔴 RI1 VFX の磨き込み（docs/96 §6.16）: 技 4 つの新しい絵・網・材（名前の頭 X5）→ /Game/XGear/VFX2（30 の後 = 絵 T_X2_Noise と材の表が在ってから・30 の資産は作り直さない）
              "34_build_cc_vfx6.py",           # 🔴 VFX の本作成・1 回目（docs/96 §6.25）: 防御崩し・ゲートインパクト・加速パネルの新しい絵・網・材（名前の頭 X6）→ /Game/XGear/VFX2（33 の後 = 絵 T_X2_Noise と網 X5Quad が在ってから・30 と 33 の資産は作り直さない）
              "23_build_cc_ui.py",             # 🔴 段 6 b（docs/92 §8）: HUD の UI 用の材（切り子の板）
              "25_import_cc_ui_parts.py",      # 🔴 β P2（docs/94）: Ric の UI の部品のテクスチャ + 紋章とスキルの枠の材（入力 = tools/ui/xgear_ui_prep.py の生成物）
              "24_build_cc_team_rim.py",       # 🔴 段 7（docs/92 §6.5）: 機体のチームの縁の光の材（重ね描き）
              "27_import_cc_sfx.py",           # 🔴 β 音の作り直し（Ric 2026-11-28）: 新しい効果音の WAV → /Game/XGear/Audio/CC（入力 = tools/audio/xgear_sfx_render.py の生成物）
              "28_import_cc_sfx2.py",          # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個（版つき）の WAV → /Game/XGear/Audio/CC2（入力 = tools/audio/xgear_sfx_render2.py の生成物・第 1 段は上書きしない）
              "29_import_cc_sfx3.py",          # 🔴 音の第 3 段（docs/78 §5z-5）: 残りの音 46 個 + 芯の練り直し（版つき・ループ）の WAV → /Game/XGear/Audio/CC3（入力 = tools/audio/xgear_sfx_render3.py の生成物・前の段は上書きしない）
              "31_import_cc_voice.py",          # 🔴 Ric の音（ElevenLabs・docs/78 §5z-18）: 撃破の声 3・効果音 6・アナウンス 6 の原本 → /Game/XGear/Audio/Voice（入力 = assets/audio/cc/voice + data/audio/cc_voice_manifest.json）
              "32_import_cc_amb.py"]           # 🔴 Ric の環境音（ElevenLabs Sound Effects v3・docs/78 §5z-21）: 7 本 → /Game/XGear/Audio/Amb（入力 = assets/audio/cc/amb + data/audio/cc_amb_manifest.json・場所に置く音は左の ch だけの 1 本）
#            🔴 段 7（K10 の F 軸）: 24_build_cc_team_rim.py（機体のチームの縁の光）は p166 を当てるときに、ここへ足す（まだ一度も走らせていない = 起動を止めないように外してある）
#            F-2（docs/25）+ v10.2 機体再取込 + v11 Guardian モーション
UE_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
# 🔴 C-2: 画面の外の lookdev の解像度（引数で固定・撮れた枚の実寸で確かめる）。
#   引数が無いと Saved/Config/WindowsEditor/GameUserSettings.ini の ResolutionSizeX/Y で走る。
#   実ウィンドウのラン（--windowed = 1280 x 720）はビューポートの寸法をそこへ書く（UE の GameEngine.cpp OnViewportResized → PreExit で保存）
#   = 以後の画面の外のランが全部 1280 x 720 になる。C-2 で 58 本がそうなった（docs/56 §5.120）。
LOOKDEV_RES = (1600, 900)


def png_size(path):
    """PNG の実寸（IHDR の幅・高さ）。PIL に依らない。読めなければ (0, 0)。"""
    import struct
    try:
        with open(path, "rb") as fh:
            head = fh.read(24)
    except OSError:
        return (0, 0)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    return struct.unpack(">II", head[16:24])
STAGE_DIR = r"C:\UE\XGear5\Saved\cc_content"
AI_CONTENT_DIR = r"C:\UE\XGear5\Content\XGear\AI"   # 不具合23: 冷スタート検証で使う
HEARTBEAT_SEC = 30

# 不具合14 ルックデブ既定値: ForceAttack(24s) → windup 24〜25.2 → 叩きつけ 25.2 → 執行確認 25.2〜27.2
LOOKDEV_SMOKE_SEC = 45
LOOKDEV_SHOTS = "8;15;24.6;25.5;26.5;30;40"
LOOKDEV_FORCE_ATTACK = 24.0

_DURATIONS = []   # (label, sec) — 最後に一覧を出す
# 🔴 v53 §1b: 起動の帰属。工程別の所要秒を **必ず** 出す（以前は --no-launch 等の早期 return で
#    サマリ行が一度も出ず、「どこに時間が消えているか」を誰も見られなかった）。atexit で担保する。
_TIMINGS = {}     # label -> {"sec": float, "note": str}
_T_START = time.time()
_READY_JSON = r"C:\UE\XGear5\Saved\cc_content\ready_timings.json"


def mark(label, sec, note=""):
    _TIMINGS[label] = {"sec": round(float(sec), 2), "note": note}


def _emit_timings():
    if not _TIMINGS:
        return
    total = time.time() - _T_START
    rows = sorted(_TIMINGS.items(), key=lambda kv: -kv[1]["sec"])
    print("[READY] ---- 工程別の所要秒（v53 §1b 起動の帰属）----", flush=True)
    for k, v in rows:
        share = (v["sec"] / total * 100.0) if total > 0 else 0.0
        print(f"[READY]   {v['sec']:7.1f}s ({share:4.1f}%) {k}"
              + (f"  — {v['note']}" if v["note"] else ""), flush=True)
    print(f"[READY]   {total:7.1f}s (100.0%) 合計", flush=True)
    try:
        os.makedirs(os.path.dirname(_READY_JSON), exist_ok=True)
        with open(_READY_JSON, "w", encoding="utf-8") as f:
            json.dump({"total_sec": round(total, 2), "steps": _TIMINGS,
                       "argv": sys.argv[1:]}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


atexit.register(_emit_timings)


def sub_step_label(i, n, step=5, total=6):
    """content の副ステップ番号（5a/6, 5b/6 …）を**本数から算出**する。

    🔴 不具合30（2026-08-19）: ここは `'abc'[i]` という **3 文字のハードコード**で、
       content スクリプトが 4 本になった瞬間に IndexError で ready 全体が落ちた。
       **不具合26（SetState のステート名 9 要素固定配列に 10 番目を足して ACCESS_VIOLATION）
       と完全に同型**。同型事故が横展開されていなかったので、ここで単一真実源にする。
       → 本数に依存しない: a..z を超えたら a1, b1 … と桁を足す（何本でも壊れない）。
    """
    if n <= 1:
        return f"{step}/{total}"
    q, r = divmod(i, 26)
    return f"{step}{chr(ord('a') + r)}{'' if q == 0 else q}/{total}"


def step(n, name, ok, extra=""):
    print(f"[READY {n}/6] {'OK ' if ok else 'FAIL'} {name} {extra}".rstrip(), flush=True)
    if not ok:
        sys.exit(int(str(n)[0]))


def run(cmd, timeout=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd,
                       encoding="utf-8", errors="replace")
    return r


def extract_errors(text, limit=40):
    """UE 出力から Error/Fatal 級の行を抽出（不具合13: 異常終了時の自動抽出）

    🔴 不具合23（2026-08-17）: Python 例外の 2 行目以降は "Error:" 接頭辞が付かないため、
       旧キーでは**トレースバックが 1 行目だけ**しか出なかった（Ric「例外の中身が分からない」）。
       → Traceback / File "..." / RuntimeError 等の継続行も拾い、上限も 20→40 に上げる。
    """
    keys = ("LogPython: Error", "Fatal error", "Fatal:", ": Error:", "Assertion failed",
            "例外", "🔴", "error C", "error LNK", "ERROR:",
            "Traceback (most recent call last)", 'File "', "RuntimeError", "TypeError",
            "AttributeError", "AssetCheck")
    # 🔴 v141: **常時出る雑音を除く**。
    #   `LogAutomationTest: Error: Condition failed` は editor commandlet の
    #   engine 初期化中に**毎回 8 件**出る（実測: 8/8 ラン・うち 5 ランは成功）。
    #   成否と無相関なのに、失敗時はこれだけが抽出されるため
    #   「スクリプト内の assert が 8 回落ちた」と**誤読させた**（v141 の実害）。
    #   = 抽出器が**容疑者を 1 人も挙げられないときに、通行人を並べていた**。
    NOISE = ("LogAutomationTest: Error: Condition failed",)
    lines = [l for l in text.splitlines() if not any(n in l for n in NOISE)]
    hits = [l.strip() for l in lines if any(k in l for k in keys)]
    if not hits:
        hits = ["(Error 級の行なし — 失敗の理由は上の『🔴 真因』行を見てください。"
                "engine 初期化の常時雑音は除外しています = v141)"]
    return hits[:limit]


def _tail_line(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 4096))
            lines = [l for l in f.read().decode("utf-8", errors="replace").splitlines() if l.strip()]
        return lines[-1][-100:] if lines else "(出力なし)"
    except OSError:
        return "(読取不可)"


def run_streamed(cmd, timeout, tag, step_no, cwd=None):
    """不具合13: 長時間プロセスをハートビート付きで実行。戻り = (rc, 全出力, 所要秒)。
    🔴 C-2R §0: UE（ED / ED_CMD）を起動するときは、UE の保存設定（GameUserSettings.ini）を起動の前後で守る
    （試験起動が書き換えたら元へ戻す・[SETTINGS-GUARD] を 1 行）。Ric の普段の起動（launch）はここを通らない。
    UE の再ビルド/シェーダーコンパイルは数分無出力になるため、経過秒と直近行を定期表示して
    「ハングに見える沈黙」を潰す。タイムアウト超過は kill して FAIL 扱い。"""
    t0 = time.time()
    cap = os.path.join(STAGE_DIR, f"ready_{tag.replace('.', '_')}.out.log")
    os.makedirs(STAGE_DIR, exist_ok=True)
    guard = SettingsGuard(tag) if (cmd and cmd[0] in (ED, ED_CMD)) else contextlib.nullcontext()
    with guard, open(cap, "w", encoding="utf-8", errors="replace") as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=cwd)
        next_beat = HEARTBEAT_SEC
        while True:
            rc = p.poll()
            el = time.time() - t0
            if rc is not None:
                break
            if el >= timeout:
                p.kill()
                print(f"[READY {step_no}] TIMEOUT {tag} {int(el)}s（上限 {timeout}s）→ 強制終了", flush=True)
                rc = -9
                p.wait()
                break
            if el >= next_beat:
                next_beat += HEARTBEAT_SEC
                print(f"[READY {step_no}] … {tag} 実行中 {int(el)}s / 上限 {timeout}s"
                      f"（沈黙してもハングではない。直近: {_tail_line(cap)}）", flush=True)
            time.sleep(1)
    with open(cap, encoding="utf-8", errors="replace") as f:
        text = f.read()
    dur = time.time() - t0
    _DURATIONS.append((tag, dur))
    mark(tag, dur)
    return rc, text, dur


def fail_with_log(step_no, tag, text):
    errs = extract_errors(text)
    print(f"[READY {step_no}] ---- {tag} の Error/Fatal 抽出（最大20行） ----", flush=True)
    for l in (errs or text.splitlines()[-30:]):
        print("  " + l, flush=True)
    if not errs and os.path.exists(UE_LOG):
        with open(UE_LOG, encoding="utf-8", errors="replace") as f:
            errs2 = extract_errors(f.read())
        if errs2:
            print(f"[READY {step_no}] ---- {UE_LOG} からの抽出 ----", flush=True)
            for l in errs2:
                print("  " + l, flush=True)
    step(step_no, tag, False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-pull", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--skip-content", action="store_true")
    ap.add_argument("--fresh-motions", action="store_true",
                    help="不具合23: Guardian のスケルタル資産（Content/XGear/AI/SEN_*/skel）を"
                         "削除してから content を回す = **初回実行の経路**を検証する。"
                         "CC は既存資産の上で再実行しがちで、初回だけ落ちる欠陥を見逃す")
    # 🔴 v53 §3b: 逃げ道。**必ず全工程を実行できる**こと（既存の冷ラン規約は不変）。
    ap.add_argument("--force", action="store_true",
                    help="v53 §3: 受領書を無視して content を全部走らせる（省略なし）")
    ap.add_argument("--cold", action="store_true",
                    help="v53 §3: 冷ラン = --force + --fresh-motions + 受領書全消し。"
                         "**短縮の対象外**（規約10 は不変 = 冷ランは毎回すべて焼く）")
    ap.add_argument("--content", default="",
                    help="実行するコンテンツスクリプトの部分一致フィルタ（例 '07' / '07,09'。空 = 全部）")
    ap.add_argument("--no-launch", action="store_true")
    ap.add_argument("--kill", action="store_true", help="残存 UE プロセスを強制終了（CC 自走用）")
    ap.add_argument("--smoke", action="store_true", help="無人スモーク（-nullrhi -unattended・自動終了）")
    ap.add_argument("--smoke-sec", type=int, default=90)
    ap.add_argument("--lookdev", action="store_true",
                    help="実 RHI の無人ラン + 自動スクリーンショット（不具合14: CC が明度・演出を実見）")
    ap.add_argument("--shots", default=LOOKDEV_SHOTS, help="スクショ秒（セミコロン区切り）")
    ap.add_argument("--force-attack", type=float, default=LOOKDEV_FORCE_ATTACK,
                    help="Guardian 執行演出の強制発火秒（0=無効）")
    ap.add_argument("--hold-at", default="",
                    help="配置検品ホールド '実秒;x_m;y_m;yaw_deg;hold秒'（xgear.HoldAt へ）")
    ap.add_argument("--para-test", type=float, default=0.0,
                    help="v13: この秒数で自機に寄生を付け、徘徊機体へ接触させる（移転の証明用）")
    ap.add_argument("--stealth-test", type=float, default=0.0,
                    help="v14 A-1: この実秒で自機の消灯走行を強制発動（[STEALTH] の機械証明）")
    ap.add_argument("--upset-test", type=float, default=0.0,
                    help="v14 D-2: この実秒で格上を作り自機と衝突させる（[SCORE] UPSET の機械証明）")
    ap.add_argument("--sim-proxy-regression", action="store_true",
                    help="不具合27 の陰性対照: 機体を初期プロキシのままにして退行検知を検査する")
    ap.add_argument("--blackout-test", type=float, default=0.0,
                    help="v14 C-1: この実秒で停電を発火（8 分待たずに [BLACKOUT] を出す）")
    ap.add_argument("--chase-test", type=float, default=0.0,
                    help="v11.2: この秒数で自機を Guardian の正面 45m に置く（run の再生証明用）")
    ap.add_argument("--rear-test", type=float, default=0.0,
                    help="v11.2: この秒数で自機を Guardian の真後ろ 12m に置く（背後知覚の検証治具）")
    ap.add_argument("--respawn-test", type=int, default=0,
                    help=">0 = N 回連続リスポーン検収リグ（xgear.RespawnTest へ）")
    # 🔴 v54 §0b: 開発フローの保護。Ric は検証のたびに ready を走らせるので、
    #    **毎回 4 画面をクリックさせない**。--nomenu でシェルを飛ばして直接試合へ。
    ap.add_argument("--nomenu", action="store_true",
                    help="v54 §0b: シェル（TITLE/MODE/LOBBY）を飛ばして直接試合へ（xgear.Shell 0）")
    ap.add_argument("--shell", action="store_true",
                    help="v54: 無人ラン（--smoke/--lookdev）でも**シェルを有効**にする"
                         "（既定は無効 = v53 までの検証リグを一切壊さないため）")
    ap.add_argument("--practice", action="store_true",
                    help="v123/docs66: 確認部屋の無人検証。TITLE の PRACTICE を**実クリック**で入り"
                         "（xgear.PracEntryTest）、7 種のボタンを順に押す（xgear.PracTest）。v196: PRACTICE → ステージ選択画面 → 先頭のステージを実クリック（xgear.StageEntryTest）。"
                         "--lookdev と併用（実 RHI = HUD が描かれる）")
    ap.add_argument("--practice-t", type=float, default=0.0,
                    help="v123/docs66 §3: 確認部屋のライティング時刻[s]（0=幕1の暗さ / 120,300 で漸増）")
    ap.add_argument("--spark-test", type=float, default=0.0,
                    help="v53 §4: この実秒から火花 6 種を眼前に整列して 1.5s ごとに再発火"
                         "（xgear.SparkTest。--exec-extra 'xgear.V53 0' と組で before/after）")
    ap.add_argument("--lookdev-sec", type=int, default=LOOKDEV_SMOKE_SEC,
                    help="lookdev の実行秒（既定 45）")
    ap.add_argument("--windowed", action="store_true", help="lookdev を可視ウィンドウで（既定 offscreen）")
    ap.add_argument("--map", default=DEFAULT_MAP)
    # 🔴 Ric 2026-11-24（指示 7）: 既定 = cc（CORE CONQUEST・ハローベイスン = 引数なしの起動は CC のタイトルから）。PRISMFALL は --field f2 で明示（切り離した = 消していない）
    ap.add_argument("--field", default="cc", choices=["f1", "f2", "cc"],
                    help="cc = CORE CONQUEST・ハローベイスン（XGear_CCK_HaloB・既定・2026-11-24〜）/ "
                         "f2 = PRISMFALL の XGear_F2（docs/25 サーキット。コンテンツ = 10_build_f2）/ 盤面 A = --field cc --map /Game/XGear/Maps/XGear_CC_BasinA")
    ap.add_argument("--tower-bot", action="store_true",
                    help="lookdev/smoke に xgear.APMode 3（塔登坂ボット = docs/25 §6e）を点火")
    ap.add_argument("--lap-bot", action="store_true",
                    help="lookdev/smoke に xgear.APMode 4（ラップ実走 = docs/25 §8 第二段判定）を点火")
    ap.add_argument("--spawn-ring", type=float, default=0.0,
                    help=">0 = xgear.SpawnRingM（F-2 リング道上スポーン等）")
    ap.add_argument("--bot-noise", action="store_true",
                    help="xgear.BotNoise 1 = 乱数変針ボット（人間近似 b / docs/25 §8d 二種検証）")
    ap.add_argument("--bot-repeat", type=int, default=0,
                    help=">0 = xgear.BotRepeat（塔登坂を N 回繰り返す = 5/5 検収）")
    ap.add_argument("--exec-extra", default="",
                    help="ExecCmds へ追記する任意 CVar（例 'xgear.GuardianOneShot 0'。検証リグ用）")
    # 🔴 段 6（CORE CONQUEST の設定）: 自動のラン（--lookdev・無人スモーク）は Ric の保存した設定を読まない・書かない（-XGearNoSavedSettings）。
    #   試しのランは --settings-file で別のファイルを読み書きする（-XGearSettingsFile=）。Ric が遊ぶ起動は前と同じ Saved/XGearSettings.txt。
    ap.add_argument("--settings-file", default="",
                    help="段 6: 設定の置き場を指定のファイルにする（試しのラン用。無ければ自動のランは Ric の設定を読まない）")
    ap.add_argument("--by-hand", action="store_true",
                    help="🔴 RI1: 包み（tools/xgear_job.py）を通さずに手で起こす時（Ric）。CC は付けない = 包みから起こす")
    a = ap.parse_args()
    # 🔴 RI1 段 1（DESIGN_ri1 §11）: UE のジョブは包み tools/xgear_job.py から 1 回の呼び出しに 1 本。印の無い直の起動は断る（rc 6）・同じ札の 2 つ目も断る（rc 5）
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xgear_job as _xjob
    _xjob.gate("ready " + " ".join(sys.argv[1:])[:80], by_hand=a.by_hand)

    # 🔴 v55.1: **同時実行の禁止**（docs/13 §23）。
    #   CC の背景検証と Ric の手元 ready が重なって UE が 2 つ走り、
    #   Content のアセットが掴まれて `create_asset -> None` と umap 保存失敗を起こした。
    #   壊れ方が原因を指さない（スタックはマテリアル生成を指す）ので、**構造で禁じる**。
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from xgear_runlock import acquire as _lock_acquire, release as _lock_release
    # 🔴 v145 §4: CC が回しているときは印に "cc" を立てる（環境変数で渡す）。
    #   Ric 側の ready は、握っているのが CC だと**名指しで**分かる。
    _what = ("CC: " if os.environ.get("XGEAR_RUN_BY") == "cc" else "") + (
        "ready " + " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "ready")
    if not _lock_acquire(_what):
        sys.exit(3)
    import atexit
    atexit.register(_lock_release)

    # 🔴 v53 §3b: 冷ランは短縮しない。--cold は「全部焼く」の単一入口（言い忘れの余地を無くす）
    if a.cold:
        a.force = True
        a.fresh_motions = True
        n_inv = xgear_cache.invalidate()
        print(f"[READY] --cold: 受領書を {n_inv} 件削除 → 全工程を実行（短縮の対象外 = 規約10）",
              flush=True)
    if a.field == "f2" and a.map == DEFAULT_MAP:
        a.map = F2_MAP   # 既定 = F2 なので恒等（明示 --map があれば尊重）
    if a.field == "f1" and a.map == DEFAULT_MAP:
        a.map = "/Game/XGear/Maps/XGear_F1"   # 考古用（[FEAT] レベル名ゲートが 🔴 を出す）
    if a.field == "cc" and a.map == DEFAULT_MAP:
        a.map = CC_MAP                         # CORE CONQUEST のハローベイスン（2026-11-24〜・前 = 盤面 A）

    # [1] git pull — 🔴 v32 恒久修正:「ローカルが正なのに古いリモートへ巻き戻す」事故の構造防止。
    #     未 push のローカルコミット / 未コミットの変更がある状態で pull を回すと、
    #     ローカルの新版が退避（auto-stash / merge）されたり、古いリモートの状態が
    #     「最新」として検収される。ローカルが先行しているときは pull をスキップして警告のみ
    #     （リモートへの同期は **push が済んでから** の ready が自然に行う）。
    if a.skip_pull:
        step(1, "git pull（スキップ）", True)
    else:
        _dirty = run(["git", "status", "--porcelain"], timeout=30, cwd=REPO)
        _ahead = run(["git", "rev-list", "--count", "@{u}..HEAD"], timeout=30, cwd=REPO)
        try:
            _n_ahead = int((_ahead.stdout or "").strip())
        except ValueError:
            _n_ahead = -1   # upstream 不明等 = 判定不能 → 安全側（pull しない）
        if (_dirty.stdout or "").strip():
            step(1, "git pull（スキップ = 未コミットの変更あり）", True,
                 "⚠ ローカルの作業を pull で退避させない — コミットするか手動で pull すること")
        elif _n_ahead != 0:
            step(1, "git pull（スキップ = ローカルが正）", True,
                 "⚠ 未 push コミット %s 件 — 古いリモートへ巻き戻さない（push 後の ready で同期）"
                 % (_n_ahead if _n_ahead > 0 else "判定不能"))
        else:
            r = run(["git", "pull"], timeout=120, cwd=REPO)
            step(1, "git pull", r.returncode == 0,
                 (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "")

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

    # 🔴 入口の自己検査を**毎回**回す（v25）。以前は「思い出したら回す」だったので、
    #    不具合30（ready が落ちる）も BuildTag の陳腐化も**誰も走らせないまま**すり抜けた。
    #    数秒で終わる（UE に触らない）。落ちたら**ビルドさせない** = 嘘の版で検収させない。
    _t_sc = time.time()
    _sc = run([sys.executable, os.path.join(REPO, "tools", "test_ready_selfcheck.py")],
              timeout=120, cwd=REPO)
    mark("selfcheck", time.time() - _t_sc)
    if _sc.returncode != 0:
        for _l in (_sc.stdout or "").splitlines():
            print("  " + _l, flush=True)
        step(3, "入口の自己検査（test_ready_selfcheck.py）", False)
        sys.exit(2)
    # 🔴 成功も 1 行出す。**黙って通る検査は「回っていない検査」と区別が付かない**
    print("[READY 3/6] 入口の自己検査 OK（ラベル生成 / content 列 / 固定長 / BuildTag の陳腐化）",
          flush=True)

    # ══════ 🔴 v190 §3: EVO の絶対規則（docs/73 §4「1 色につき 3 機」）をここで回す ══════
    #   **これが v190 で見つかった穴の本体**:
    #     規則を検査する道具（tools/xgear_evo_registry.py）は v170 から在り、
    #     yellow_baloon が未登録のときちゃんと rc=1 を返していた。
    #     🔴 **しかしどこからも呼ばれていなかった**（grep で呼び出し 0 件）。
    #     だから v189 の「全 8 ゲート 100%」には最初から入っていなかった。
    #   = 「ゲートが甘かった」のではなく「**ゲートが回っていなかった**」。
    #   → ready に組み込み、判定行をゲート表が読む（docs/56 §5.15）。
    #   🔴 落としてもビルドは止めない（資産の受け入れ待ちは正常な途中状態なので、
    #      止めると Ric が開発できなくなる）。**ゲート表で ❌ として出す。**
    _t_er = time.time()
    _er = run([sys.executable, os.path.join(REPO, "tools", "xgear_evo_registry.py")],
              timeout=120, cwd=REPO)
    mark("evo_rule", time.time() - _t_er)
    _bad = [l for l in (_er.stdout or "").splitlines() if "🔴 **違反" in l]
    print("[EVO-REG] 判定 %s ｜ %s"
          % ("✅ 違反 0 色" if _er.returncode == 0 else "🔴 違反あり",
             (_bad[0].strip() if _bad else "—")), flush=True)
    for _l in (_er.stdout or "").splitlines():
        if _l.startswith("  ") and ("登録" in _l or "採用 **" in _l):
            print("  " + _l.strip(), flush=True)

    # 🔴 v26: バイナリ台帳の突合（Ric 裁定 2026-08-20 = バイナリは git に入れない / docs/13 §16）。
    #    glb は git に無いので、**在ることを誰も保証しない**状態になった。
    #    しかも 02_import は glb が無いと「MISSING」と言って続行する設計なので、
    #    ここで止めないと**全機がプロキシのまま**の版が出来上がる（= 不具合27 と同じ絵）。
    #    1.3 秒で終わる（bytes + 先頭/末尾 1MiB）。落ちたら**ビルドさせない**。
    if not a.skip_content:
        _t_lg = time.time()
        _lg = run([sys.executable, os.path.join(REPO, "tools", "asset_ledger.py"), "--check"],
                  timeout=300, cwd=REPO)
        mark("asset_ledger --check", time.time() - _t_lg)
        for _l in (_lg.stdout or "").splitlines():
            print("  " + _l, flush=True)
        if _lg.returncode != 0:
            # 🔴 ヒントは step() より**前**に出す。step() は ok=False で自分が sys.exit する
            #    ので、後ろに書いた行は一度も表示されない（= 親切のつもりの死んだコード）。
            print("  → 資産は git に入っていない（Ric 裁定 2026-08-20 / docs/13 §16）。"
                  "復旧手順 = docs/13 §16.3", flush=True)
            print("  → `git clean -x` 系は使わないこと（追跡外の 4.5 GB が消える / docs/13 §16.5）",
                  flush=True)
            step(3, "バイナリ台帳の突合（asset_ledger.py --check）", False)

    # 🔴 β 音の作り直し（Ric 2026-11-28）: 音の名前の表（C++ の生成物）が設計と合うか + 効果音の WAV が表と合うか。
    #    WAV は git に入っていない（.gitignore・Lumina の束の再配布の禁止）= 無ければ新しい環境で黙って前の音になる → ここで止める。
    _t_sx = time.time()
    _sx = run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "audio", "xgear_sfx_cpp.py"), "--check"], timeout=120, cwd=REPO)
    for _l in (_sx.stdout or "").splitlines():
        print("  " + _l, flush=True)
    if _sx.returncode != 0:
        print("  → 音の名前の表（XGearCCSoundGen.h）を作り直す = py -3 -X utf8 tools/audio/xgear_sfx_cpp.py", flush=True)
        step(3, "音の名前の表（xgear_sfx_cpp.py --check）", False)
    if not a.skip_content:
        _sw = run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "audio", "xgear_sfx_render.py"), "--check"], timeout=300, cwd=REPO)
        for _l in (_sw.stdout or "").splitlines():
            print("  " + _l, flush=True)
        if _sw.returncode != 0:
            print("  → 効果音の WAV は git に入っていない（β 音の作り直し・.gitignore）。作り直す = py -3 -X utf8 tools/audio/xgear_sfx_render.py"
                  "（Node 22.12 以上 = C:\Program Files\nodejs\node.exe・Lumina SFX のスキルが要る）", flush=True)
            step(3, "効果音の WAV の突合（xgear_sfx_render.py --check）", False)
        # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個（版つき）の WAV が設計・表と合うか。無いまま content を回すと 28 が止まる
        #    + 新しい環境で黙って第 1 段の音になる（口 2 は無い音を第 1 段で鳴らす）→ ここで止める。
        _sw2 = run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "audio", "xgear_sfx_render2.py"), "--check"], timeout=300, cwd=REPO)
        for _l in ((_sw2.stdout or "").splitlines() + (_sw2.stderr or "").splitlines()[-6:]):
            print("  " + _l, flush=True)
        if _sw2.returncode != 0:
            print("  → 音の第 2 段の WAV（assets/audio/cc/new2・git に入っていない）が設計・表（data/audio/cc_sfx_manifest2.json）と合わない。"
                  "書き出す = py -3 -X utf8 tools/audio/xgear_sfx_render2.py（設計 = data/audio/specs2_parts → xgear_sfx_merge2.py）", flush=True)
            step(3, "音の第 2 段の WAV の突合（xgear_sfx_render2.py --check）", False)
        # 🔴 音の第 3 段（docs/78 §5z-5）: pick の在る音の WAV が設計・表と合うか（pick がまだ無い音は数に出すだけ = 29 も取り込まない）
        _sw3 = run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "audio", "xgear_sfx_render3.py"), "--check"], timeout=300, cwd=REPO)
        for _l in ((_sw3.stdout or "").splitlines() + (_sw3.stderr or "").splitlines()[-6:]):
            print("  " + _l, flush=True)
        if _sw3.returncode != 0:
            print("  → 音の第 3 段の WAV（assets/audio/cc/new3・git に入っていない）が設計・表（data/audio/cc_sfx_manifest3.json）と合わない。"
                  "書き出す = py -3 -X utf8 tools/audio/xgear_sfx_render3.py（設計 = data/audio/specs3_parts → xgear_sfx_merge3.py）", flush=True)
            step(3, "音の第 3 段の WAV の突合（xgear_sfx_render3.py --check）", False)
    mark("sfx_check", time.time() - _t_sx)

    # [3] cpp_src → Source コピー（フラット同期。/MIR 禁止 — Source 直下には XGear5.Build.cs
    #     等のモジュールファイルとテンプレ残骸が同居しており、消すとプロジェクトが壊れる）
    import shutil

    # 🔴 v31 で実測した罠（不具合34）: copy2 は**ソース（リポジトリ）の mtime を保存**する。
    #    git checkout の古い mtime が UE 側へ伝播すると、UBT が「オブジェクトの方が新しい」と
    #    誤判定して**再コンパイルしない**。実害 = v30 の [PERFW] 計測器が今日のバイナリから
    #    黙って消えていた（ソースには在るのに DLL の文字列走査で 0 件 = silent pass の実例）。
    #    → **内容が変わったファイルだけ copyfile（mtime = 今）**。同一内容は触らない
    #    （全ファイル毎回 mtime 更新だと毎回フルビルドになる — 6〜12s の差分ビルドを維持）。
    def _sync(sp, dp):
        try:
            with open(sp, "rb") as fs, open(dp, "rb") as fd:
                if fs.read() == fd.read():
                    return False
        except OSError:
            pass
        shutil.copyfile(sp, dp)   # mtime = 現在 → UBT が必ず再コンパイルする
        return True

    src_files = {f for f in os.listdir(SRC) if f.endswith((".h", ".cpp"))}
    # v13: XGear5.Build.cs もリポジトリ管理下に置いて同期する（モジュール依存の追加を
    #      リポジトリ側で再現できるようにする = 以前は UE 側にしか無く再現性の穴だった）
    _bcs = os.path.join(os.path.dirname(SRC), "XGear5.Build.cs")
    if os.path.exists(_bcs):
        _sync(_bcs, os.path.join(DST, "XGear5.Build.cs"))
    n_changed = 0
    for f in sorted(src_files):
        n_changed += 1 if _sync(os.path.join(SRC, f), os.path.join(DST, f)) else 0
    stale = [f for f in os.listdir(DST)
             if f.startswith("XGear") and f.endswith((".h", ".cpp"))
             and not f.startswith("XGear5") and f not in src_files]
    for f in stale:
        os.remove(os.path.join(DST, f))
    sub = os.path.join(DST, "XGear")   # UHT 二重ヘッダの再発ガード（2026-08-15 の事故）
    if os.path.isdir(sub):
        shutil.rmtree(sub)
    step(3, "cpp_src → Source コピー", True,
         f"{len(src_files)} files（変更 {n_changed}）" + (f" / stale 削除 {stale}" if stale else ""))

    # 🔴 docs/78 §5k-1（Ric 2026-11-20）: 日本語の書体の置き場 = assets/fonts/NotoSansJP-Regular.ttf（+ OFL.txt）。
    #   在れば中身が違うときだけ <UE>/Content/XGearFonts/XGearJP.ttf・OFL.txt へ写す（HUD の書体の差し替えの口が読む）。
    #   無ければ名指しして既定（エンジン同梱の DroidSansFallback）のまま = 黙って飛ばさない。
    _font_src = os.path.join(REPO, "assets", "fonts", "NotoSansJP-Regular.ttf")
    _font_dir = os.path.join(os.path.dirname(UPROJECT), "Content", "XGearFonts")
    if os.path.exists(_font_src):
        os.makedirs(_font_dir, exist_ok=True)
        _fc = _sync(_font_src, os.path.join(_font_dir, "XGearJP.ttf"))
        _ofl = os.path.join(REPO, "assets", "fonts", "OFL.txt")
        if os.path.exists(_ofl):
            _sync(_ofl, os.path.join(_font_dir, "OFL.txt"))
        print(f"[READY 3/6] OK  書体 NotoSansJP-Regular.ttf → Content/XGearFonts/XGearJP.ttf（{'写した' if _fc else '同じ'}）"
              f"{'' if os.path.exists(_ofl) else ' 🔴 OFL.txt が無い = 使用条件の文面を同梱できない（assets/fonts/OFL.txt を置く）'}", flush=True)
    else:
        _stale = [f for f in ("XGearJP.ttf", "XGearJP.otf", "OFL.txt") if os.path.exists(os.path.join(_font_dir, f))]
        for f in _stale:   # 元が無いのに写しが残ると HUD がそれを読み続ける = 写しは消す（元はリポジトリの assets/fonts）
            os.remove(os.path.join(_font_dir, f))
        print("[READY 3/6] --  書体: assets/fonts/NotoSansJP-Regular.ttf は無い = HUD の日本語はエンジン同梱の DroidSansFallback のまま（docs/78 §5k-1 = Ric の配置待ち）"
              + (f"・前の写し {_stale} を消した" if _stale else ""), flush=True)

    # 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 名札の細い書体 = assets/fonts/NotoSansJP-Light.ttf → <UE>/Content/XGearFonts/XGearJPLight.ttf（中身が違うときだけ写す）。
    #   無ければ 🔴 で名指し（名札は Regular の書体へ落ちる = C++ も [CC-FONT] 🔴 を 1 回出す）・前の写しは消す = 黙って飛ばさない
    _font_l = os.path.join(REPO, "assets", "fonts", "NotoSansJP-Light.ttf")
    if os.path.exists(_font_l):
        os.makedirs(_font_dir, exist_ok=True)
        _fl = _sync(_font_l, os.path.join(_font_dir, "XGearJPLight.ttf"))
        print(f"[READY 3/6] OK  書体 NotoSansJP-Light.ttf → Content/XGearFonts/XGearJPLight.ttf（{'写した' if _fl else '同じ'}）= 名札の細い書体", flush=True)
    else:
        _stale_l = os.path.join(_font_dir, "XGearJPLight.ttf")
        if os.path.exists(_stale_l):
            os.remove(_stale_l)
        print("[READY 3/6] 🔴  書体: assets/fonts/NotoSansJP-Light.ttf は無い = 名札は Regular の書体のまま（docs/78 §5p-3・置いたら台帳も py -3 tools/asset_ledger.py --update）", flush=True)

    # 🔴 β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の候補（Google Fonts の OFL・族ごと）= assets/fonts/cand/<族>/*.ttf → <UE>/Content/XGearFonts/cand/<ファイル>（中身が違うときだけ写す）。
    #   OFL.txt は族ごとに <ファイル名の族>_OFL.txt として同じ所へ（出荷の同梱）。元に無い写しは消す = 黙って古い書体を読まない
    _cand_src = os.path.join(REPO, "assets", "fonts", "cand")
    _cand_dst = os.path.join(_font_dir, "cand")
    if os.path.isdir(_cand_src):
        os.makedirs(_cand_dst, exist_ok=True)
        _want, _nw = set(), 0
        for _fam in sorted(os.listdir(_cand_src)):
            _fd = os.path.join(_cand_src, _fam)
            if not os.path.isdir(_fd):
                continue
            for _fn in sorted(os.listdir(_fd)):
                if _fn.lower().endswith((".ttf", ".otf")):
                    _want.add(_fn)
                    _nw += 1 if _sync(os.path.join(_fd, _fn), os.path.join(_cand_dst, _fn)) else 0
                elif _fn == "OFL.txt":
                    _want.add(_fam + "_OFL.txt")
                    _sync(os.path.join(_fd, _fn), os.path.join(_cand_dst, _fam + "_OFL.txt"))
        for _old in os.listdir(_cand_dst):
            if _old not in _want:
                os.remove(os.path.join(_cand_dst, _old))
        print(f"[READY 3/6] OK  書体の候補 {sum(1 for f in _want if not f.endswith('.txt'))} 本 → Content/XGearFonts/cand（写した {_nw}）", flush=True)

    # v27 TURF: レジストリ（data/turf_balls.txt）を Content/XGear/Data へ配る（docs/31 §5）。
    # guardian_motions.txt は 12 スクリプトが運ぶが、TURF は取り込みスクリプトを持たないので
    # ready が運ぶ（= 「表に 1 行足して ready」で反映される）。
    _gorb_src = os.path.join(REPO, "data", "turf_balls.txt")
    if os.path.exists(_gorb_src):
        _gorb_dst = os.path.join(os.path.dirname(UPROJECT), "Content", "XGear", "Data")
        os.makedirs(_gorb_dst, exist_ok=True)
        shutil.copy2(_gorb_src, os.path.join(_gorb_dst, "turf_balls.txt"))
        print("[READY 3/6] OK  turf_balls.txt → Content/XGear/Data（TURF レジストリ）", flush=True)

    # v34 BLADE: 弾体レジストリ（data/blade_shots.txt）も同方式で配る（docs/34 §1b）
    # v35: capture_nets.txt（電磁ネット = docs/36 §2）/ evo_combat.txt（スケーリング = §5）も同方式
    # v37: net_balls.txt（三球ボーラスの球 = docs/37 §1a 改訂）
    # v39: capture_drones.txt（捕獲ドローン = docs/39 §2）
    # v40: gear_profiles.txt（機体トレードオフ = docs/40 §2）
    # v52: active_pe.txt（活性 PE = docs/51 §2b。**1 行足して ready** で新個体が登場する経路）
    for _reg in ("blade_shots.txt", "capture_nets.txt", "evo_combat.txt", "net_balls.txt",
                 "capture_drones.txt", "gear_profiles.txt", "active_pe.txt",
                 "stages.txt",      # 🔴 v165 §2: 過去ステージの登録簿
                 "f1_landmarks.txt",  # 🔴 v198 §2: F-1 の尖塔（tools/f1_landmarks.py の生成物 / xgear.F1Towers が読む）
                 "f1_cc_routes.txt",  # 🔴 v199 §3: 実機リグ xgear.F1RouteWalk の経路（tools/f1_cc_layout.py の生成物）
                 "evo_models.txt",  # 🔴 v173: EVO 候補の登録簿（チェンジボタンが読む）
                 # 🔴 v181: モデルの**出所台帳**（INSPECT が「何を見ているか」を出す）。
                 #   登録簿から `tools/xgear_model_provenance.py` が作り直す生成物。
                 "model_provenance.txt"):
        _reg_src = os.path.join(REPO, "data", _reg)
        if os.path.exists(_reg_src):
            _reg_dst = os.path.join(os.path.dirname(UPROJECT), "Content", "XGear", "Data")
            os.makedirs(_reg_dst, exist_ok=True)
            shutil.copy2(_reg_src, os.path.join(_reg_dst, _reg))
            print(f"[READY 3/6] OK  {_reg} → Content/XGear/Data（v35 レジストリ）", flush=True)

    # 🔴 C-2: CORE CONQUEST の盤面の配置（data/cc_*.txt = 真実源）も Content/XGear/Data へ配る（XGearCCGameMode が読む）。
    #   🔴 data/cc_*.txt は**盤面の配置ファイルだけ**の名前。生成物や記録を cc_ で始めない（guard_tags_cc.txt・gate_runs_cc.txt）。
    #      cc_guard_tags.txt を置いたら、ここが配置として配り cc_layout が「知らない種別」で落ちた（C-2）= 落ちるのが正しい
    #   生成物（*.build.json・*.gen.txt）は配らない。件数を書かない = 盤面を足したら配置ファイルを置くだけ。
    for _cc in sorted(glob.glob(os.path.join(REPO, "data", "cc_*.txt"))):
        if _cc.endswith(".gen.txt"):
            continue
        _reg_dst = os.path.join(os.path.dirname(UPROJECT), "Content", "XGear", "Data")
        os.makedirs(_reg_dst, exist_ok=True)
        shutil.copy2(_cc, os.path.join(_reg_dst, os.path.basename(_cc)))
        print(f"[READY 3/6] OK  {os.path.basename(_cc)} → Content/XGear/Data（CORE CONQUEST の盤面の配置）", flush=True)

    # [4] ビルド（不具合13: ハートビート + 所要秒。初回や UHT 変更時は数分〜十数分沈黙する）
    if a.skip_build:
        step(4, "Build（スキップ）", True)
    else:
        print("[READY 4/6] 開始 Build.bat XGear5Editor（上限 1800s / 30s ごとに生存表示）", flush=True)
        rc, text, dur = run_streamed(
            [BUILD_BAT, "XGear5Editor", "Win64", "Development", f"-project={UPROJECT}", "-waitmutex"],
            timeout=1800, tag="Build", step_no="4/6")
        if rc != 0:
            fail_with_log("4/6", "Build.bat XGear5Editor", text)
        step(4, "Build.bat XGear5Editor", True, f"({dur:.0f}s)")

    # [5] コンテンツ（ヘッドレスエディタで 02/07/09 を1本ずつ実行 — 不具合13: 細分化 5a/5b/5c）
    # 🔴 リポジトリパスはユーザー名に全角スペースを含み、-ExecutePythonScript が
    #    そこで分断されて SyntaxError → exit 0 の silent pass になる（2026-08-15 実測）。
    #    スペース無しパスへコピーして実行し、ログの Error/完了マーカーを機械判定する。
    if a.fresh_motions:
        # 🔴 不具合23 の再発防止: 「2 回目以降は通るが初回が落ちる」を CC 自身が踏めるようにする
        import shutil as _sh0
        gone = []
        for d in glob.glob(os.path.join(AI_CONTENT_DIR, "SEN_*", "skel")):
            _sh0.rmtree(d, ignore_errors=True)
            gone.append(os.path.basename(os.path.dirname(d)))
        print(f"[READY 5/6] 冷スタート: skel を削除 {gone or '(対象なし)'}"
              f" → 初回インポート経路を検証します", flush=True)
    if a.skip_content:
        step(5, "コンテンツ（スキップ）", True)
    else:
        import shutil as _sh
        os.makedirs(STAGE_DIR, exist_ok=True)
        # 🔴 不具合28（2026-08-18）: Guardian のモーションは **UE へ入る手前で in-place 化**する。
        #    AI 生成クリップは前進が Hip ボーンに焼き込まれており（walk 体高比 144.7% / run 282.6%）、
        #    位置を C++ が動かす本作では二重前進 = 「動いて元の場所に戻る」になる（実測 17.6m の往復）。
        #    リポジトリの原本（82MB×5）は触らず、Saved 配下へ conform 済みの複製を作って読ませる。
        # 🔴 v57 §5: ルナ・マータの受領物を **Guardian の取込規約へ正規化**してから conform する。
        #   受領物は `luna_mater/rig/<素体>.glb` と `luna_mater/swim/swim.glb` で、
        #   Guardian の `rig/<モーション>/` とは構造が違う（docs/57 §5）。
        #   luna_intake は**パス名ではなくアニメの有無**で素体/モーションを判定するので、
        #   両構造に当たり、追加モーションは**置くだけ**で載る（コード変更不要）。
        #   原本は無加工（読むだけ）。
        # v58.1: luna_intake を rig_intake（内容判定の汎用版・Luna + Hellhound + 以後の全個体）へ
        _luna = os.path.join(REPO, "tools", "rig_intake.py")
        if os.path.exists(_luna):
            _rl = run([sys.executable, _luna], timeout=300)
            for _l in (_rl.stdout or "").splitlines():
                if "🔴" in _l or "完了" in _l:
                    print("  " + _l, flush=True)
            if _rl.returncode != 0:
                fail_with_log("5/6", "luna intake", (_rl.stdout or "") + (_rl.stderr or ""))

        mconf = os.path.join(REPO, "tools", "conform_motion_inplace.py")
        msrc = os.path.join(os.path.dirname(UPROJECT), "Saved", "motion_conform")
        # 🔴 v53 §3: 省略は「三条件」を満たす場合だけ。理由は必ず印字する（silent skip 禁止）。
        _ran = set()
        _skip_reason_force = ("--cold（冷ランは短縮対象外）" if a.cold
                              else "--force（受領書を無視）" if a.force else "")
        if os.path.exists(mconf):
            _t0 = time.time()
            _ok, _why = ((False, _skip_reason_force) if a.force else
                         xgear_cache.explain("motion_conform", root=msrc))
            if _ok:
                print(f"[READY 5/6] SKIP モーション in-place conform — {_why}", flush=True)
                mark("motion_conform(skip)", 0.0, _why)
            else:
                print(f"[READY 5/6] 実行 モーション in-place conform — 理由: {_why}", flush=True)
                r_m = run([sys.executable, mconf, "--out", msrc], timeout=900)
                _d = time.time() - _t0
                mark("motion_conform", _d)
                # 🔴 v53: conform の出力は成功時に捨てていたが、**是正した事実**（大小文字ズレの
                #   除去など）はここでしか見えない。成功でも 🔴 行だけは必ず上げる。
                for _l in (r_m.stdout or "").splitlines():
                    if "🔴" in _l:
                        print("  " + _l, flush=True)
                print(f"[READY 5/6] {'OK ' if r_m.returncode == 0 else '🔴 '}モーション in-place conform "
                      f"({_d:.0f}s) → {msrc}", flush=True)
                if r_m.returncode != 0:
                    fail_with_log("5/6", "motion conform", (r_m.stdout or "") + (r_m.stderr or ""))
                _ran.add("motion_conform")
            os.environ["XG_MOTION_SRC"] = msrc
        # 🔴 v115: **発光マスクの生成を工程に入れる**（それまで手動の前提だった）。
        #   `11_reimport_gears.py` のヘッダは「前提: gen_emissive_mask.py を実行済み」と
        #   書いてあるだけで、**誰も実行を強制していなかった**。
        #   その結果 GEAR_08 は mask 無しで MIC が作られ、
        #   **親材の既定（= GM_EVO_01 のマスク）を着たまま**出荷されていた。
        #   = docs/13 §16.5「無ければスキップして続行を書かない」の同類（黙って甘くなる経路）。
        #   純 Python（PIL）なので UE 不要。11 より前に必ず走らせる。
        if a.field == "f2" and (not a.content or "11" in a.content or "mask" in a.content):
            _t0 = time.time()
            r_em = subprocess.run([sys.executable, os.path.join(REPO, "tools", "gen_emissive_mask.py")],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            _last = [l for l in (r_em.stdout or "").splitlines() if l.strip()]
            print(f"[READY 5/6] 発光マスク生成 — {_last[-1] if _last else 'rc=%d' % r_em.returncode}",
                  flush=True)
            if r_em.returncode != 0:
                fail_with_log("5/6", "gen_emissive_mask", (r_em.stdout or "") + (r_em.stderr or ""))
            mark("gen_emissive_mask.py", time.time() - _t0, "機体の発光マスク（11 の前提）")

        # ══════ 🔴 v197 §1b: F-1 の建材（平坦版 field）を UE の前に生成する（純 Python・一方向工程）══════
        #   07_build_field.py は平坦版が無ければ**止まる**（黙って原本へ落ちない）。だからここで必ず作る。
        #   同じ入力・同じ成果物なら --if-needed が SKIP する（理由を印字 = silent skip 禁止）。
        if a.field == "f1" and (not a.content or "07" in a.content or "field" in a.content):
            _t0 = time.time()
            r_fl = subprocess.run([sys.executable, os.path.join(REPO, "tools", "f1_flatten_field.py"),
                                   "--y0", "0", "--if-needed"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            _last = [l for l in (r_fl.stdout or "").splitlines() if l.strip()]
            print(f"[READY 5/6] F-1 平坦版 field 生成 — {_last[-1] if _last else 'rc=%d' % r_fl.returncode}",
                  flush=True)
            if r_fl.returncode != 0:
                fail_with_log("5/6", "f1_flatten_field", (r_fl.stdout or "") + (r_fl.stderr or ""))
            mark("f1_flatten_field.py", time.time() - _t0, "F-1 の建材（07 の前提・v197 §1b）")
        # ══════ 🔴 C-2: CORE CONQUEST の盤面の建材（生成物の JSON）を UE の前に作る（純 Python・一方向工程）══════
        #   配置ファイルとツールの内容が同じなら --if-needed が SKIP する（理由を印字）。検査に落ちたら止める。
        if a.field == "cc":
            # 🔴 C-2N-D: 盤面の資産の受け入れ（UE を使わない・回転と原点だけの conform）を毎回確かめる。
            #   原本（Ric 配置）が差し替わったら conform し直す = 20 の入力（cc_kit/*.glb）が変わり 20 → 18 が走る。同じなら SKIP（理由を印字）
            _t0 = time.time()
            r_ki = subprocess.run([sys.executable, os.path.join(REPO, "tools", "cc_kit_intake.py"), "--if-needed", "--quiet"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            for _l in (r_ki.stdout or "").splitlines():
                if _l.strip():
                    print("  " + _l, flush=True)
            if r_ki.returncode != 0:
                fail_with_log("5/6", "cc_kit_intake", (r_ki.stdout or "") + (r_ki.stderr or ""))
            mark("cc_kit_intake.py", time.time() - _t0, "CORE CONQUEST の盤面の資産の受け入れ（20 の前提）")
            for _cc in sorted(glob.glob(os.path.join(REPO, "data", "cc_*.txt"))):
                if _cc.endswith(".gen.txt"):
                    continue
                _t0 = time.time()
                r_cc = subprocess.run([sys.executable, os.path.join(REPO, "tools", "cc_layout.py"), _cc,
                                       "--emit", "--if-needed"],
                                      capture_output=True, text=True, encoding="utf-8", errors="replace")
                for _l in (r_cc.stdout or "").splitlines():
                    if _l.strip():
                        print("  " + _l, flush=True)
                if r_cc.returncode != 0:
                    fail_with_log("5/6", "cc_layout", (r_cc.stdout or "") + (r_cc.stderr or ""))
                mark("cc_layout.py", time.time() - _t0, "CORE CONQUEST の盤面の建材（17 の前提）")
            # 🔴 β P2（docs/94）: Ric の UI の部品を UE に入れる形へ整える（原本の内容ハッシュが前と同じ部品は書かない = 理由を印字）= 25 の入力
            _t0 = time.time()
            r_ui = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "ui", "xgear_ui_prep.py")],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            for _l in (r_ui.stdout or "").splitlines():
                if _l.strip():
                    print("  " + _l, flush=True)
            if r_ui.returncode != 0:
                fail_with_log("5/6", "xgear_ui_prep", (r_ui.stdout or "") + (r_ui.stderr or ""))
            mark("xgear_ui_prep.py", time.time() - _t0, "CORE CONQUEST の HUD の部品（25 の前提）")
        wanted = [w.strip() for w in a.content.split(",") if w.strip()]
        base_scripts = (F2_CONTENT if a.field == "f2" else
                        CC_CONTENT if a.field == "cc" else CONTENT_SCRIPTS)
        scripts = [s for s in base_scripts
                   if not wanted or any(w in s for w in wanted)]
        for i, s in enumerate(scripts):
            sub_no = sub_step_label(i, len(scripts))
            staged = os.path.join(STAGE_DIR, s)
            _sh.copy2(os.path.join(REPO, "tools", "ue", s), staged)
            # ---- v53 §3a: ①内容ハッシュ ②成果物の実読検査 ③理由の印字 -----------------
            _ok, _why = ((False, _skip_reason_force) if a.force else
                         xgear_cache.explain(s, staged_dir=msrc, ran_this_session=_ran))
            if _ok:
                print(f"[READY {sub_no}] SKIP {s} — {_why}", flush=True)
                mark(s + "(skip)", 0.0, _why)
                continue
            print(f"[READY {sub_no}] 実行 {s} — 理由: {_why}", flush=True)
            # 初回インポート（8K テクスチャ×13体）は低メモリ機で 20 分超 → 60 分まで許容
            note = "（初回は UE 再ビルド/シェーダーで数分〜数十分沈黙します）" if i == 0 else ""
            print(f"[READY {sub_no}] 開始 {s}（上限 3600s / 30s ごとに生存表示）{note}", flush=True)
            rc, out, dur = run_streamed(
                [ED_CMD, UPROJECT, f"-ExecutePythonScript={staged}", "-stdout", "-unattended", "-nosplash"],
                timeout=3600, tag=s, step_no=sub_no)
            bad = ("LogPython: Error" in out) or ("例外あり" in out)
            done = ("END（正常終了" in out) or ("正常終了" in out) or s.startswith("02")
            # 🔴 不具合23 実測: 資産を削除→再取り込みした回だけ、**スクリプト完走後の
            #    エディタ終了時**に UE が ACCESS_VIOLATION で落ちる（RenderCore・シャットダウン中）。
            #    作業は保存まで終わっているので、Python 側が無事なら「記録して継続」とする。
            #    （script のエラー・例外・未完走は従来どおり FAIL = ゲートは緩めない）
            if rc != 0 and done and not bad:
                crash = next((l.strip() for l in out.splitlines()
                              if "Critical error" in l or "Unhandled Exception" in l), "(詳細なし)")
                print(f"[READY {sub_no}] ⚠ {s} は完走したが終了時に UE がクラッシュ: {crash}"
                      f" → 資産は保存済みのため継続（不具合23 の既知事象）", flush=True)
                rc = 0
            if rc != 0 or bad or not done:
                # 🔴 v141: **なぜ落ちたか**を先に言う。
                #   v141 の実障害は「スクリプトは成功したが `正常終了` を出していない」
                #   だったのに、ログ抽出が engine 初期化中の `LogAutomationTest: Error:
                #   Condition failed`（無関係・8 件）だけを見せたため、
                #   **スクリプト内の assert が落ちたように見えた**（誤帰属）。
                if rc == 0 and not bad and not done:
                    print(f"[READY {sub_no}] 🔴 真因 = **完走の宣言が無い**: {s} は"
                          f" rc=0・LogPython: Error なしで終わったが、出力に「正常終了」が"
                          f"ありません。\n"
                          f"           → スクリプト末尾に `正常終了` を含む行を出すこと"
                          f"（この行が無い工程は**成功しても必ず FAIL**になります）。\n"
                          f"           ⚠ 下の Error 抽出は engine 初期化中の雑音を拾うことが"
                          f"あります。真因はこの行です。", flush=True)
                elif bad:
                    print(f"[READY {sub_no}] 🔴 真因 = **スクリプトが例外/エラーを出した**"
                          f"（LogPython: Error）。下の抽出を見てください。", flush=True)
                else:
                    print(f"[READY {sub_no}] 🔴 真因 = **プロセスが rc={rc} で終了**。",
                          flush=True)
                fail_with_log(sub_no, f"content {s}", out)
            print(f"[READY {sub_no}] OK  {s} ({dur:.0f}s)", flush=True)
            _ran.add(s)
        # ---- v53 §3: 受領書は **実際に走ったものだけ** 書く（走っていない工程の受領書を
        #      他工程の副作用で書き換えると、「上書きされた成果物を誰も直さない」経路ができる）
        for s in sorted(_ran):
            _root = msrc if s == "motion_conform" else xgear_cache.CONTENT
            _ok2, _msg = xgear_cache.write_receipt(s, staged_dir=msrc, root=_root)
            print(f"[READY 5/6] {'受領書' if _ok2 else '⚠ 受領書なし'} {s} — {_msg}", flush=True)
        step(5, f"content {'+'.join(scripts) if scripts else '(フィルタ該当なし)'}", True,
             "/ " + " ".join(f"{t}={d:.0f}s" for t, d in _DURATIONS if t.endswith(".py")))

    # [6] 起動
    if a.no_launch:
        step(6, "起動（スキップ）", True)
        return
    if a.lookdev:
        # 不具合14: 実 RHI の無人ラン + 自動スクショ + （既定で）Guardian 執行演出の強制発火。
        # 古いスクショは判定を汚すため先に消す。
        os.makedirs(SHOT_DIR, exist_ok=True)
        for old in glob.glob(os.path.join(SHOT_DIR, "*.png")):
            os.remove(old)
        exec_cmds = (f"xgear.AutoPilot 1, xgear.SmokeSec {a.lookdev_sec}, "
                     f"xgear.ShotSec {a.shots}")
        # 🔴 v54: 無人ランは**既定でシェルを飛ばす**。そうしないと v53 までに積み上げた
        #    30 以上の検証（bench/econ/glow/版間/床）が全部タイトル画面で止まる。
        # 🔴 v123: --practice は TITLE から実クリックで入るので**シェルが要る**。
        #   ここで一本化する（後から xgear.Shell 1 を足して打ち消す形にしない）。
        if not a.shell and not a.practice:
            exec_cmds += ", xgear.Shell 0"
        if a.tower_bot:
            exec_cmds += ", xgear.APMode 3"
        if a.lap_bot:
            exec_cmds += ", xgear.APMode 4"
        if a.spawn_ring > 0:
            exec_cmds += f", xgear.SpawnRingM {a.spawn_ring}"
        if a.bot_noise:
            exec_cmds += ", xgear.BotNoise 1"
        if a.rear_test > 0:
            exec_cmds += f", xgear.RearTest {a.rear_test}"
        if a.chase_test > 0:
            exec_cmds += f", xgear.ChaseTest {a.chase_test}"
        if a.para_test > 0:
            exec_cmds += f", xgear.ParaTest {a.para_test}"
        if a.stealth_test > 0:
            exec_cmds += f", xgear.StealthTest {a.stealth_test}"
        if a.upset_test > 0:
            exec_cmds += f", xgear.UpsetTest {a.upset_test}"
        if a.blackout_test > 0:
            exec_cmds += f", xgear.BlackoutTest {a.blackout_test}"
        if a.sim_proxy_regression:
            exec_cmds += ", xgear.SimulateProxyRegression 1"
        if a.bot_repeat > 0:
            exec_cmds += f", xgear.BotRepeat {a.bot_repeat}"
        if a.force_attack > 0:
            exec_cmds += f", xgear.ForceAttackSec {a.force_attack}"
        if a.hold_at:
            exec_cmds += f", xgear.HoldAt {a.hold_at}"
        if a.respawn_test > 0:
            exec_cmds += f", xgear.RespawnTest {a.respawn_test}"
        if a.spark_test > 0:
            exec_cmds += f", xgear.SparkTest {a.spark_test}"
        if a.practice:
            # 🔴 入室 t=6s → ボタン掃引 t=12s（入室と的の配置が済んでから押す）。
            #   🔴 AutoPilot 0 = 自機を止める。動かすと的の環が框から外れ、
            #      「発動したのに写っていない」になる（docs/13 §15.5 = 画角の幾何）。
            # 🔴 v196 §2: PRACTICE → **ステージ選択画面**（門）→ 先頭のステージ（F2 = 現在のマップ = 再読込なし）を
            #   t=8 に実クリックして入室 → t=12 からボタン掃引（従来どおり）。入室の観測量 = [PRAC-STAGE] 入室 <name>。
            exec_cmds += ", xgear.AutoPilot 0, xgear.PracEntryTest 6, xgear.StageEntryTest 8, xgear.PracTest 12"
            exec_cmds += f", xgear.PracticeT {a.practice_t:.1f}"
        # 🔴 v124: `--exec-extra` は**最後**に置く。-ExecCmds は後勝ちなので、
        #   利用者が明示した値（例 xgear.AutoPilot 1）が既定を上書きできる。
        #   以前は先頭にあり、--practice の AutoPilot 0 に**黙って潰されていた**。
        if a.exec_extra:
            exec_cmds += f", {a.exec_extra}"
        # 🔴 C-2: 画面の外のランは解像度を引数で渡す（保存設定に依らない）。実ウィンドウは従来どおり 1280 x 720
        # tune7: 画面の外のランの解像度を環境変数で替えられる（XGEAR_LOOKDEV_RES=2560x1440・無ければ 1600 × 900 = 前のまま）
        _lres = LOOKDEV_RES
        if os.environ.get("XGEAR_LOOKDEV_RES"):
            _lres = tuple(int(v) for v in os.environ["XGEAR_LOOKDEV_RES"].lower().split("x"))
            print(f"[READY] 解像度を環境変数で替えた: {_lres[0]} x {_lres[1]}")
        vis = (["-windowed", "-ResX=1280", "-ResY=720"] if a.windowed
               else ["-RenderOffscreen", f"-ResX={_lres[0]}", f"-ResY={_lres[1]}"])
        # 🔴 β 橋と撮影（紹介映像の UE 撮影・docs/95）: 撮影のラン（tools/film/film_run.py が XGEAR_FILM=1 で呼ぶ）= 解像度と起動の引数を環境変数で足す。
        #    試合のラン・ゲートは環境変数を持たない = 前と同じ引数。枚の検査（XGearAuto の枚数・実寸）は撮影の道具が自分の出力で見る（ここでは見ない）
        _film = os.environ.get("XGEAR_FILM") == "1"
        if _film:
            _fw, _fh = (int(x) for x in os.environ.get("XGEAR_FILM_RES", "1920x1080").split("x"))
            vis = ["-RenderOffscreen", f"-ResX={_fw}", f"-ResY={_fh}"] + os.environ.get("XGEAR_FILM_ARGS", "-UseFixedTimeStep -FPS=24").split()
            print(f"[READY 6/6] 撮影のラン（XGEAR_FILM=1）: {' '.join(vis)}", flush=True)
        print(f"[READY 6/6] 開始 lookdev（実 RHI / shots={a.shots} / forceAttack={a.force_attack}s"
              f" / smoke {a.lookdev_sec}s / 上限 {a.lookdev_sec + 480}s）", flush=True)
        rc, text, dur = run_streamed(
            [ED, UPROJECT, a.map, "-game", *vis, "-unattended", "-nosplash", "-log",
             (f"-XGearSettingsFile={a.settings_file}" if a.settings_file else "-XGearNoSavedSettings"),
             f"-ExecCmds={exec_cmds}"],
            timeout=a.lookdev_sec + 480, tag="lookdev", step_no="6/6")
        shots = sorted(glob.glob(os.path.join(SHOT_DIR, "*.png")))
        # 🔴 L-A（2026-11-07）で踏んだ silent pass: lookdev の途中で UE が落ちた（ACCESS_VIOLATION）のに
        #    「OK lookdev 完了 スクショ 125 枚」と出た = 落ちる前の枚だけで計器が回り、後半の框が欠けたことに気づけない。
        #    無人スモークと同じく Critical error を見る（lookdev の標準出力は空 = UE のログ本体を読む・このランのログであることを mtime で確かめる）
        _lt = text
        try:
            if os.path.getmtime(UE_LOG) >= time.time() - dur - 5.0:
                with open(UE_LOG, encoding="utf-8", errors="replace") as _fh:
                    _lt = _lt + _fh.read()
        except OSError:
            pass
        if "=== Critical error:" in _lt:
            fail_with_log("6/6", "lookdev（Critical error = UE が落ちた。枚は落ちる前の %d 枚だけ = 後半の框が欠ける。"
                                 "Saved/Crashes の CrashContext のコールスタックを見よ）" % len(shots), _lt[-20000:])
        if _film:
            step(6, f"lookdev（撮影のラン）完了 ({dur:.0f}s)", True)
            return
        if not shots:
            fail_with_log("6/6", "lookdev（スクショ 0 枚 — RHI/ShotSec を確認）", text)
        # 🔴 C-2: 解像度は「引数に書いた」ではなく、撮れた枚の実寸で確かめる。違えば落とす（黙って別の解像度で測らない）
        _res = sorted({png_size(p) for p in shots})
        if not a.windowed and _res != [_lres]:
            fail_with_log("6/6", "lookdev（スクリーンショットの実寸 %s が %d x %d ではない = 解像度を固定できていない）"
                          % (_res, LOOKDEV_RES[0], LOOKDEV_RES[1]), text)
        print("[READY 6/6] 解像度 %s（スクリーンショットの実寸・%s）"
              % (" / ".join("%d x %d" % r for r in _res), "実ウィンドウ" if a.windowed else "画面の外 = 引数で固定"), flush=True)
        step(6, f"lookdev 完了 ({dur:.0f}s) スクショ {len(shots)} 枚", True)
        for p in shots:
            print("  [SHOT] " + p, flush=True)
        # 🔴 C-44（v90 / Ric 承認）: **落ちた構図の PNG を次のランで上書きしない**。
        #   v89 で `--discs` が 1 度だけ 🔴 を出したが、次のランで PNG が消え **box を同定できなかった**。
        #   ラン単位のフォルダへ複製して残す（検査は従来どおり SHOT_DIR を見る = 既存の呼び出しは不変）。
        try:
            import shutil as _sh
            _arc = os.path.join(SHOT_DIR, "_archive", time.strftime("%Y%m%d_%H%M%S"))
            os.makedirs(_arc, exist_ok=True)
            for p in shots:
                _sh.copy2(p, os.path.join(_arc, os.path.basename(p)))
            # 🔴 v110: **ログも一緒に退避する**。C-44 でスクショだけを残したが、
            #   v110 で「落ちた画の正体をログで裏付けられない」= **片側しか残していなかった**
            #   ことが露見した（docs/56 §3-M = 集合の両側）。画とログは**対で**初めて同定できる。
            try:
                _lg = UE_LOG
                if os.path.exists(_lg):
                    _sh.copy2(_lg, os.path.join(_arc, "XGear5.log"))
            except Exception:   # noqa: BLE001
                pass
            print(f"  [SHOT-ARCHIVE] {len(shots)} 枚 + ログを退避 → {_arc}", flush=True)
            # ══════ 🔴 v144 裁定: **退避画を捨てない** ══════
            #   v143 §4 で「金色 SENTRY の画」を探したとき、退避は **6 日分しか無かった**
            #   （40 ラン = 当時 10/24 以降）。Ric の記憶にある見えはそれより前で、
            #   🔴 **探す対象が既に消えていた**。
            #   → 保持を **40 → 400 ラン**へ。スクショ 1 枚 ≈ 0.6MB・ログ ≈ 2MB なので
            #     400 ラン ≈ 1GB 程度。**記憶しか残っていない状態を作らない方が高くつかない。**
            _all = sorted(glob.glob(os.path.join(SHOT_DIR, "_archive", "*")))
            _KEEP = 400
            _drop = _all[:-_KEEP]
            for _old in _drop:
                _sh.rmtree(_old, ignore_errors=True)
            if _drop:
                print(f"  [SHOT-ARCHIVE] 保持 {_KEEP} ラン / 破棄 {len(_drop)} ラン", flush=True)
            else:
                print(f"  [SHOT-ARCHIVE] 保持 {len(_all)}/{_KEEP} ラン（破棄なし）", flush=True)
        except Exception as _e:   # noqa: BLE001
            print(f"  [SHOT-ARCHIVE] 🔴 退避に失敗: {_e}", flush=True)
    elif a.smoke:
        exec_cmds = f"xgear.AutoPilot 1, xgear.SmokeSec {a.smoke_sec}"
        if not a.shell:
            exec_cmds += ", xgear.Shell 0"   # v54: 無人ランは既定でシェルを飛ばす
        if a.tower_bot:
            exec_cmds += ", xgear.APMode 3"
        if a.lap_bot:
            exec_cmds += ", xgear.APMode 4"
        if a.spawn_ring > 0:
            exec_cmds += f", xgear.SpawnRingM {a.spawn_ring}"
        if "Handling" in a.map:   # ベンチマップは [BENCH] 計測系も点火（docs/18 §10）
            exec_cmds = "xgear.HandlingV2 1, xgear.HndBench 1, xgear.HndBenchMv 1, " + exec_cmds
        # 🔴 v27: --exec-extra は lookdev 分岐にしか配線されておらず、smoke のリグ cvar が
        #    **全部黙って無視されていた**（DashEscapeTest を渡したのに [DASH] dash=0 で発覚）。
        #    silent pass の典型 = 「渡したつもりのスイッチが効いていない」。smoke でも通す。
        if a.exec_extra:
            exec_cmds += f", {a.exec_extra}"
        # 初回 -game 起動は重量 Nanite 資産のロードで数分かかる → 余裕 8 分
        print(f"[READY 6/6] 開始 無人スモーク {a.smoke_sec}s（上限 {a.smoke_sec + 480}s）", flush=True)
        rc, text, dur = run_streamed(
            [ED, UPROJECT, a.map, "-game", "-nullrhi", "-unattended", "-nosplash", "-log",
             (f"-XGearSettingsFile={a.settings_file}" if a.settings_file else "-XGearNoSavedSettings"),
             f"-ExecCmds={exec_cmds}"],
            timeout=a.smoke_sec + 480, tag="smoke", step_no="6/6")
        # 🔴 silent pass 対策その2（不具合39 で実際に踏んだ）: クラッシュしてもプロセスは
        #    「秒数ゲートを越えてから」死ぬことがある（86s/100s で Critical error を OK 判定した）。
        #    完走秒数とクラッシュ検知は独立に見る。
        if "=== Critical error:" in text:
            fail_with_log("6/6", "無人スモーク（Critical error = クラッシュ検知。"
                                 "ログ末尾のコールスタックを見よ）", text)
        # 🔴 silent pass 対策（v14 で実際に踏んだ）: プロセスが 0 で終わっても、
        #    **要求した秒数を走っていなければ完走ではない**。実例 = マップパスが
        #    Git Bash に変換されて（/Game/... → C:/Program Files/Git/Game/...）
        #    「マップが無い」で 8 秒で終了したのに OK と表示された。
        if dur < a.smoke_sec * 0.5:
            fail_with_log("6/6", f"無人スモーク（要求 {a.smoke_sec}s に対し {dur:.0f}s で終了 "
                                 f"= 完走していない。マップパス/起動引数を疑う）", text)
        step(6, f"無人スモーク {a.smoke_sec}s 完了 ({dur:.0f}s)"
                f"（ログ = Saved/Logs/XGear5.log → tools/xgear_log.py で判定）", True)
    else:
        # v54 §0b: --nomenu = シェルを飛ばして直接試合（Ric の日常の検証パス）
        # 🔴 v62-17 §1（恒久ゲート）: **Ric が古い版を実走してしまう経路を塞ぐ。**
        #   起動直前に「実行バイナリの時刻」と「HEAD コミットの時刻」を比べ、古ければ 🔴 を出す。
        #   由来 = v62-16 の 3 機能が実走で見えず、まず「何版が動いていたか」から
        #   調べ直す羽目になった。以後は**起動時に分かる**ようにする。
        try:
            import datetime as _dt
            _dll = os.path.join(os.path.dirname(UPROJECT), "Binaries", "Win64",
                                "UnrealEditor-XGear5.dll")
            _bt = os.path.getmtime(_dll) if os.path.exists(_dll) else 0.0
            _ht = float(subprocess.run(["git", "log", "-1", "--format=%ct"], cwd=REPO,
                                       capture_output=True, text=True).stdout.strip() or 0)
            _fmt = lambda t: _dt.datetime.fromtimestamp(t).strftime("%m-%d %H:%M:%S") if t else "?"
            if _bt and _ht and _bt < _ht - 60:
                print(f"[READY] 🔴 **実行バイナリが HEAD より古い** "
                      f"(dll {_fmt(_bt)} < HEAD {_fmt(_ht)}) — "
                      f"この起動では最新の変更が**動いていない可能性がある**。"
                      f"--skip-build を外して再実行すること", flush=True)
            else:
                print(f"[READY] 版の同一性 ✅ dll {_fmt(_bt)} / HEAD {_fmt(_ht)}", flush=True)
        except Exception as _e:   # noqa: BLE001
            print(f"[READY] ⚠ 版の同一性を判定できなかった（{_e}）= 合格にしない", flush=True)
        launch = [ED, UPROJECT, a.map, "-game", "-windowed", "-ResX=1600", "-ResY=900", "-log"]
        if a.settings_file:   # 🔴 段 6: 遊ぶ起動は Ric の設定（指定があればそのファイル）
            launch.append(f"-XGearSettingsFile={a.settings_file}")
        # 🔴 v161 §1: **この分岐は --exec-extra を黙って捨てていた**（lookdev / smoke に
        #   しか配線されていなかった）。受け取った旗を黙って無視する経路は docs/13 §12 の
        #   silent skip そのもので、実害が出た: v161 で `xgear.KingBossNow` を渡したのに
        #   一度も適用されず、王の刻を前倒しできずに 1 ラン 8 分を無駄にした。
        #   → ここでも繋ぐ。繋げない状況になったら**黙らず止める**。
        # 🔴 tune9 段 1（網の監査 tune9 s1 の問い 2 (c)）: 設定のファイルを付けた遊ぶ起動は -XGearSettingsFile= を持つ = 走行の型の自動の見分けが「道具のラン = 型 0」になる
        #   → 遊ぶ起動では型 1（既定）を口で明示する（--exec-extra の xgear.CCMoveKind が後に来れば、そちらが勝つ）
        _ex = (["xgear.CCMoveKind 1"] if a.settings_file else []) + ([
            "xgear.Shell 0"] if a.nomenu else []) + ([a.exec_extra] if a.exec_extra else [])
        if _ex:
            launch.append("-ExecCmds=" + ", ".join(_ex))
            if a.exec_extra:
                print(f"[READY] --exec-extra を配線: {a.exec_extra}", flush=True)
        subprocess.Popen(launch)
        step(6, f"{a.map.rsplit(chr(47),1)[-1]} 起動（-game 1600x900{' / シェル飛ばし' if a.nomenu else ' / タイトルから'}）。"
                f"遊んで体感をどうぞ — ログは CC が自読します", True)

    if _DURATIONS:
        print("[READY] 所要秒: " + " / ".join(f"{t}={d:.0f}s" for t, d in _DURATIONS), flush=True)


if __name__ == "__main__":
    main()
