# -*- coding: utf-8 -*-
"""tune5 段 2（docs/78 §5z-28「音の処理の重さ（ms）を測る」= tune4 の未測定）: p_cost.sh の出力（UE のログ + csvprofile の表）を読む。読むだけ。

  py -3 -I -X utf8 tools/look/beta/tune5/cost_read.py C:/xgear_tools/tune5/cost_<札> [--skip 10]

  読む物:
    ① 手元のゲームスレッドの音の全部 = XGearSnd/GameMs（HUD の TickSounds = 出来事の拾い + XGearCCSound::Tick の 1 フレームの ms）
    ② 音のスレッド（ミキサーの描き = Audio/AudioMixerRenderThread(1)/RenderAudio と内訳）+ 働き手のスレッドの音（Audio/AllWorkers/*）+ ゲームスレッドのエンジンの音（Exclusive/GameThread/Audio）
    ③ ドローンの向きの部品（源のエフェクト = 左右の時間差・左右の振り）= フレームを XGearSnd/DroneBin（部品つきで鳴っている数）・DroneFly（飛ぶ音の数）で分けて比べる
  時刻 = ログの「Capture started」= 表の 1 行目。表の FrameTime を足して実時間へ（tools/look/beta/board/p_sfx_read.py と同じ）。
  🔴 最初の --skip 秒（既定 10）は数えない = 音の資産を初めて読む 1 フレーム（数百 ms）は別の行に出す。
  証人 = フレーム数・窓の秒・表の時刻の合計とログの終わりのずれ・群ごとのフレーム数（0 件の群は「比べられない」と出す = 空振りの合格にしない）。
"""
import argparse
import csv
import datetime
import glob
import io
import os
import re
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("--skip", type=float, default=10.0)
a = ap.parse_args()
D = a.dir
TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def ts(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, ms * 1000)


t_csv = t_last = t_begin = None
cost_lines = []
for ln in io.open(os.path.join(D, "ue.log"), encoding="utf-8", errors="replace"):
    t = ts(ln)
    if t is None:
        continue
    t_last = t
    if t_csv is None and "LogCsvProfiler" in ln and "Capture started" in ln:
        t_csv = t
    if t_begin is None and "[CC-RULE] 試合を始める" in ln:
        t_begin = t
    if "[CC-SOUND-COST]" in ln:
        cost_lines.append(ln[ln.find("[CC-SOUND-COST]"):].strip())
if t_csv is None:
    print("🔴 Capture started の行が無い")
    sys.exit(1)
C = sorted(glob.glob(os.path.join(D, "*.csv")))[-1]
rows = list(csv.reader(io.open(C, encoding="utf-8", errors="replace")))
H = rows[0]
RT = "Audio/AudioMixerRenderThread(1)/"
WANT = ["FrameTime", "GameThreadTime", "XGearSnd/GameMs", "XGearSnd/DroneFly", "XGearSnd/DroneBin", "XGearSnd/RoleLoops",
        RT + "RenderAudio", RT + "SourceManagerUpdate", RT + "SourceBuffers", RT + "SourceEffectsBuffers", RT + "SourceOutputBuffers",
        RT + "Submixes", RT + "SubmixReverb", RT + "SubmixEQ", RT + "EndpointSubmixes",
        "Audio/AllWorkers/SourceBuffers", "Audio/AllWorkers/SourceEffectsBuffers", "Audio/AllWorkers/SourceOutputBuffers", "Audio/AllWorkers/UpdateSources", "Audio/AllWorkers/InitSources",
        "Exclusive/GameThread/Audio", "Exclusive/AllWorkers/Audio", "Audio/NumActiveSources"]
ix = {k: H.index(k) for k in WANT if k in H}
miss = [k for k in WANT if k not in H]
acc = 0.0
fr = []      # 数える窓のフレーム
early = []   # 最初の --skip 秒
for r in rows[1:]:
    if len(r) < len(H) - 5:
        continue
    try:
        ft = float(r[ix["FrameTime"]])
    except (ValueError, IndexError):
        continue
    acc += ft
    v = {}
    for k, i in ix.items():
        try:
            v[k] = float(r[i])
        except (ValueError, IndexError):
            v[k] = 0.0
    v["_t"] = acc / 1000.0
    (early if v["_t"] < a.skip else fr).append(v)
drift = (t_last - (t_csv + datetime.timedelta(milliseconds=acc))).total_seconds()
win = (fr[-1]["_t"] - fr[0]["_t"]) if fr else 0.0
print("[COST] 表 = %s ｜ 欄 %d・無い欄 %s" % (os.path.basename(C), len(H), miss or "なし"))
print("[COST] 証人: 数えたフレーム %d（窓 %.1f 秒・始めの %.0f 秒 = %d フレームは別）・表の時刻の合計とログの終わりのずれ %.1f 秒・試合の始め = 表の %.1f 秒" % (
    len(fr), win, a.skip, len(early), drift, (t_begin - t_csv).total_seconds() if t_begin else -1))
if not fr:
    print("🔴 数えるフレームが 0")
    sys.exit(1)


def col(k, rs=None):
    return [x.get(k, 0.0) for x in (rs if rs is not None else fr)]


def q(vs, p):
    s = sorted(vs)
    return s[min(len(s) - 1, int(p * len(s)))]


def row(name, k, rs=None):
    vs = col(k, rs)
    if not vs:
        return "| %s | 0 フレーム | | | | |" % name
    persec = sum(vs) / max(1e-6, (rs[-1]["_t"] - rs[0]["_t"]) if rs else win)
    return "| %s | %.4f | %.4f | %.4f | %.3f | %.1f |" % (name, st.mean(vs), q(vs, 0.5), q(vs, 0.99), max(vs), persec)


print()
print("| 何を（フレームごとの ms）| 平均 | 中央 | 99% | 最大 | 1 秒あたり ms |")
print("|---|---:|---:|---:|---:|---:|")
print(row("フレームの長さ（参考）", "FrameTime"))
print(row("ゲームスレッドの長さ（参考）", "GameThreadTime"))
print(row("① 手元のゲームスレッドの音の全部（今回の口）", "XGearSnd/GameMs"))
print(row("② 音のスレッドの描き（RenderAudio）", RT + "RenderAudio"))
for k, nm in [(RT + "SourceManagerUpdate", "　うち 音源の更新（SourceManagerUpdate）"), (RT + "SourceBuffers", "　　うち 音源の読み（SourceBuffers）"),
              (RT + "SourceEffectsBuffers", "　　うち 音源のエフェクト・こもり（SourceEffectsBuffers）"), (RT + "SourceOutputBuffers", "　　うち 位置と左右（SourceOutputBuffers）"),
              (RT + "Submixes", "　うち 混ぜる段（Submixes）"), (RT + "SubmixReverb", "　　うち 残響（SubmixReverb）"), (RT + "EndpointSubmixes", "　うち 出口（EndpointSubmixes）")]:
    if k in ix:
        print(row(nm, k))
for k, nm in [("Audio/AllWorkers/SourceBuffers", "② 働き手のスレッドの音源の読み"), ("Audio/AllWorkers/SourceEffectsBuffers", "② 働き手のスレッドの音源のエフェクト"),
              ("Audio/AllWorkers/SourceOutputBuffers", "② 働き手のスレッドの位置と左右"), ("Audio/AllWorkers/UpdateSources", "② 音源の更新の命令（働き手）"),
              ("Exclusive/GameThread/Audio", "ゲームスレッドのエンジンの音（参考）"), ("Exclusive/AllWorkers/Audio", "働き手のスレッドのエンジンの音（参考）")]:
    if k in ix:
        print(row(nm, k))
na = col("Audio/NumActiveSources")
print("| 鳴っている音源の数（Audio/NumActiveSources）| %.1f | %.0f | %.0f | %.0f | — |" % (st.mean(na), q(na, 0.5), q(na, 0.99), max(na)))
ea = col("XGearSnd/GameMs", early)
if ea:
    print()
    print("[COST] 始めの %.0f 秒（%d フレーム）: 手元の音の全部 最大 %.1f ms（音の資産を初めて読むフレーム）・平均 %.3f ms" % (a.skip, len(early), max(ea), st.mean(ea)))

# ③ ドローンの向きの部品
g_bin = [x for x in fr if x.get("XGearSnd/DroneBin", 0) >= 1]
g_raw = [x for x in fr if x.get("XGearSnd/DroneFly", 0) >= 1 and x.get("XGearSnd/DroneBin", 0) < 1]
g_none = [x for x in fr if x.get("XGearSnd/DroneFly", 0) < 1]
print()
print("[COST] ③ ドローンの向きの部品: フレームの群 = 部品つきで飛ぶ音あり %d・部品なしで飛ぶ音あり %d・飛ぶ音なし %d" % (len(g_bin), len(g_raw), len(g_none)))
print("| 群 | フレーム | 飛ぶ音の数 平均 | 部品つき 平均 | 音源の数 平均 | 源のエフェクト ms 平均（描き + 働き手）| 描き 全部 ms 平均 |")
print("|---|---:|---:|---:|---:|---:|---:|")
EFF = [RT + "SourceEffectsBuffers", "Audio/AllWorkers/SourceEffectsBuffers"]
res = {}
for nm, g in (("部品つき", g_bin), ("部品なし", g_raw), ("飛ぶ音なし", g_none)):
    if not g:
        print("| %s | 0 | — | — | — | 比べられない（0 フレーム）| — |" % nm)
        continue
    eff = [sum(x.get(k, 0.0) for k in EFF) for x in g]
    rend = col(RT + "RenderAudio", g)
    res[nm] = (st.mean(eff), st.mean(col("XGearSnd/DroneBin", g)), st.mean(col("Audio/NumActiveSources", g)), st.mean(rend))
    print("| %s | %d | %.2f | %.2f | %.1f | %.4f | %.4f |" % (nm, len(g), st.mean(col("XGearSnd/DroneFly", g)), st.mean(col("XGearSnd/DroneBin", g)), st.mean(col("Audio/NumActiveSources", g)), st.mean(eff), st.mean(rend)))
if "部品つき" in res and "部品なし" in res and res["部品つき"][1] > 0:
    d_eff = res["部品つき"][0] - res["部品なし"][0]
    d_rend = res["部品つき"][3] - res["部品なし"][3]
    print("[COST] ③ 部品つき − 部品なし（飛ぶ音がある時どうし）: 源のエフェクト %+.4f ms / フレーム・描き 全部 %+.4f ms / フレーム ｜ 部品 1 つあたり（源のエフェクト）%+.4f ms（音源の数の差 %+.1f = 混ざり物の差に注意）" % (
        d_eff, d_rend, d_eff / res["部品つき"][1], res["部品つき"][2] - res["部品なし"][2]))
else:
    print("[COST] ③ 🔴 比べられない（どちらかの群が 0 フレーム）")
print()
print("[COST] ログの 30 秒の行（同じ口の窓ごと）: %d 行" % len(cost_lines))
for l in cost_lines:
    m = re.search(r"窓 ([0-9.]+) 秒・(\d+) フレーム）= 平均 ([0-9.]+) ms・中央 ([0-9.]+)・99% ([0-9.]+)・最大 ([0-9.]+) ms", l)
    if m:
        print("  窓 %s 秒 %s フレーム: 平均 %s・中央 %s・99%% %s・最大 %s ms" % m.groups())
    elif "この世界" in l:
        print("  " + l[:200])
