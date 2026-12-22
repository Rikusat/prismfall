# -*- coding: utf-8 -*-
"""RI1 段 2: 技 3 つの新しい見えの重さ（UE なし・ログを読むだけ）→ data/weight_s2.txt（DESIGN_ri1.md §14.12）
  測り方 = 段 1d と同じ（weight_s1d.py）: xgear.CCHudSeq の段ごとの平均（段の頭 3 秒は捨ててある）で、
    B の段（xgear.CCRiLook 15 = 霜・ロックの印・オーバードライブの金の縁と秒・過熱の輪）− 両隣の A の段（0 = 新しい見えを描かない）の平均。
    規則・網・判定は口で変わらない（見えだけ）= 同じランの中の A-B-A。
  ラン（5 対 5・bot あり・手元の自機も bot が動かす = xgear.CCBotPlayer 1・口 7・試合 900 秒・終盤 880 秒 = 終盤に重ねない〔台帳 C-427〕）:
    w0a・w0b = 手元 = アサルト（金の縁と秒・過熱の輪・霜）。a = 捨て段の後 A から / b = B から（順を逆）。
    w2a・w2b = 手元 = サポート（ロックの印・霜）。
    段 28.5 秒・先頭の 3 段は捨てる（走り始めの重さ = 段 1d の wl1w・wl2w と同じ）・末尾に A を 1 つ余分に置く（最後の段は行が出ない）。
  🔴 証人（docs/56 D = 空振りの合格を出さない）: 見えが B の段で本当に描かれ、A の段で描かれていないかを数える。
    段の窓 = 切り替えの行（[CC-HUD-SEQ]）の時刻 + 0.5 秒 〜 段の行（[CC-HUD-SEQ-MS]）の時刻。段の行からの逆算は 0.1 秒ずれうる = 前の段の増えを混ぜない。
    霜・ロックの印 = [CC-X3] 本物の技の見え（10 秒ごと・累計）の、窓の中の最初の行と最後の行の差（= 窓の中だけで増えた分）。
    過熱の輪 = [CC-RI] HUD: 過熱の輪を描いた（描いている時だけ・10 秒に 1 行）の窓の中の行の数。
    金の縁と秒 = 数の行が無い。過熱は手元のオーバードライブの直後（4 秒の後）に来る = 過熱の輪の行が B の段に在れば、金の縁もその段で描かれている（代わりの証人）。
    B の段の証人が全部 0 の見え = 「描かれていない = 重さは未測定」と書く。A の段で増えたら 🔴（口が効いていない）。
  起こし方（1 本 = 1 ジョブ・前景で待つ）:
    py -3 -X utf8 tools/xgear_job.py start shot_<札> --dir C:/xgear_tools/ri1s2 -- bash tools/look/beta/ri1/scripts/s2_shot.sh <札> <秒> "<命令>"
    命令 = py -3 -X utf8 weight_s2.py --cmd <札>（札 = w0a・w0b・w2a・w2b）。秒 = a 520・b 550。
  試し（UE なし）: 環境変数 XGEAR_W2_ROOT（ログの置き場）・XGEAR_W2_OUT（書く表）で作り物の置き場へ向ける。
使い方: py -3 -X utf8 weight_s2.py            … 4 本を読んで表を書く
        py -3 -X utf8 weight_s2.py --cmd w0a  … そのランの命令の 1 行を出す"""
import datetime as dt
import io
import os
import re
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TS = r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]"
PAT = re.compile(TS + r".*\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+) ｜ 33 ms 超 (\d+)")
SW = re.compile(TS + r".*\[CC-HUD-SEQ\] 実秒 ([\d.]+) → (\S+) (\S+)（段 (\d+)）(.*)")
EV = re.compile(TS + r".*(\[CC-EVENT\] t=280|相 = 終盤)")
X3 = re.compile(TS + r".*\[CC-X3\] 本物の技の見え（口 (\d+)）: .*｜ ロックの印のフレーム (\d+) ｜ (?:杭に触れた|場で遅い)機体の霜のフレーム (\d+)")
HEAT = re.compile(TS + r".*\[CC-RI\] HUD: 過熱の輪を描いた（累計 (\d+) フレーム")
OD = re.compile(TS + r".*\[CC-RI\] t=[\d.]+ オーバードライブ \S+（")
FLD = re.compile(TS + r".*\[CC-RI\] t=[\d.]+ スローフィールド \S+（r ")
T = os.environ.get("XGEAR_W2_ROOT", "C:/xgear_tools/ri1s2/")   # 試しの時だけ作り物の置き場へ
SKIP = 3
SEG = 28.5
BASE = ("xgear.CCTeamSize 5, xgear.CCMatchSec 900, xgear.CCEndgameSec 880, xgear.CCRi 7, xgear.CCBotPlayer 1, xgear.CCSkyT 90, "
        "xgear.CCHudSeqVar xgear.CCRiLook, xgear.CCHudSeqSec %.1f" % SEG)
SEQ_A = [0] * SKIP + [0, 15] * 6 + [0] + [0]          # 捨て 3・A B × 6・A・余分の A = 17 段
SEQ_B = [0] * SKIP + [15, 0] * 7 + [0]                # 捨て 3・B A × 7・余分の A = 18 段（最初の B は左の A が捨て段 = 使わない）
RUNS = [("w0a", 0, SEQ_A), ("w0b", 0, SEQ_B), ("w2a", 2, SEQ_A), ("w2b", 2, SEQ_B)]
ROLE = {0: "手元 = アサルト（金の縁・過熱の輪・霜）", 2: "手元 = サポート（ロックの印・霜）"}
OUTP = os.environ.get("XGEAR_W2_OUT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "weight_s2.txt"))


def cmd(tag):
    for t, role, seq in RUNS:
        if t == tag:
            return "%s, xgear.CCRole %d, xgear.CCHudSeq %s" % (BASE, role, ":".join(str(v) for v in seq))
    raise SystemExit("札が違う: %s（w0a・w0b・w2a・w2b）" % tag)


if len(sys.argv) >= 3 and sys.argv[1] == "--cmd":
    print(cmd(sys.argv[2]))
    sys.exit(0)

out = []


def say(s=""):
    print(s)
    out.append(s)


def when(m):
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups()[:7])
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000)


def inside(lst, a, b, li_end):
    # 🔴 12-22（w0a の段 13）: 窓の終わりは段の行の「ログの行の順」で切る。段の行（[CC-HUD-SEQ-MS]）と次の段への切り替えは DrawHUD の頭で出る =
    #    同じフレームの後ろで描いた見えの行（過熱の輪・[CC-X3]）は同じミリ秒でも次の段の物（時刻の ≤ で前の段へ数えていた）
    return [x for x in lst if a <= x[0] <= b and x[-1] < li_end]


bad = []
clean, every, wit = {}, {}, {}
for tag, role, seq in RUNS:
    p = T + "shot_" + tag + "/ue.log"
    if not os.path.exists(p):
        say("== %s %s ｜ 🔴 ログが無い（未測定）" % (tag, ROLE[role]))
        bad.append("%s のログが無い" % tag)
        continue
    rows, got, ev, x3, heat, od, fld = [], [], None, [], [], [], []
    swbad = []
    for li, ln in enumerate(io.open(p, encoding="utf-8", errors="replace")):
        m = PAT.match(ln)
        if m:
            g = m.groups()
            end = when(m)
            rows.append(dict(end=end, start=end - dt.timedelta(seconds=float(g[10]) + 3.0), n=int(g[7]), v=g[8], frame=float(g[11]), gpu=float(g[14]), slow=int(g[15]), li=li))
            continue
        m = SW.match(ln)
        if m:
            got.append((when(m), int(m.group(11)), m.group(10)))
            if "🔴" in m.group(12):
                swbad.append(m.group(12).strip())
            continue
        m = EV.match(ln)
        if m and ev is None:
            ev = when(m)
            continue
        m = X3.match(ln)
        if m:
            x3.append((when(m), int(m.group(9)), int(m.group(10)), li))
            continue
        m = HEAT.match(ln)
        if m:
            heat.append((when(m), int(m.group(8)), li))
            continue
        m = OD.match(ln)
        if m:
            od.append((when(m), li))
            continue
        m = FLD.match(ln)
        if m:
            fld.append((when(m), li))
    say("== %s %s ｜ 段の行 %d・切り替えの行 %d（並び %d 段）｜ 終盤の最初の知らせ %s" % (
        tag, ROLE[role], len(rows), len(got), len(seq), "無し" if ev is None else "在る"))
    if swbad:
        say("   🔴 切り替えの行に 🔴: %s" % swbad[0])
        bad.append("%s の切り替え" % tag)
    if len(got) < len(seq):
        say("   🔴 切り替えの行が並びより少ない（%d < %d）= ランが途中で切れた" % (len(got), len(seq)))
        bad.append("%s の切り替えの数" % tag)
    for t_, idx, val in got:   # 段の並びが命令どおりか（切り替えの行の値 = 並びの値）
        if idx < len(seq) and val != str(seq[idx]):
            say("   🔴 段 %d の値 %s ≠ 並び %s" % (idx, val, seq[idx]))
            bad.append("%s の段 %d の値" % (tag, idx))
    use = [r for r in rows if r["n"] >= SKIP]
    swt = {}
    for t_, idx, val in got:
        swt.setdefault(idx, t_)
    for r in use:
        a, b = swt.get(r["n"], r["start"]) + dt.timedelta(seconds=0.5), r["end"]
        xi = inside(x3, a, b, r["li"])
        frost = (xi[-1][2] - xi[0][2]) if len(xi) >= 2 else None
        lock = (xi[-1][1] - xi[0][1]) if len(xi) >= 2 else None
        r.update(frost=frost, lock=lock, heat=len(inside(heat, a, b, r["li"])), od=len(inside(od, a, b, r["li"])), fld=len(inside(fld, a, b, r["li"])))
    for r in use:
        isb = r["v"] != "0"
        w = wit.setdefault((role, "B" if isb else "A"), dict(frost=0, lock=0, heat=0, segs=0, nox3=0, od=0, fld=0))
        w["segs"] += 1
        w["heat"] += r["heat"]
        w["od"] += r["od"]
        w["fld"] += r["fld"]
        if r["frost"] is None:
            w["nox3"] += 1
        else:
            w["frost"] += r["frost"]
            w["lock"] += r["lock"]
        if not isb and ((r["frost"] or 0) > 0 or (r["lock"] or 0) > 0 or r["heat"] > 0):
            say("   🔴 段 %d（A = 描かない）で見えが増えた: 霜 %s・ロックの印 %s・過熱の輪の行 %d" % (r["n"], r["frost"], r["lock"], r["heat"]))
            bad.append("%s の段 %d で A なのに描いた" % (tag, r["n"]))
    for i, r in enumerate(use):
        if r["v"] == "0":
            continue
        nb = [use[j] for j in (i - 1, i + 1) if 0 <= j < len(use) and use[j]["v"] == "0" and abs(use[j]["n"] - r["n"]) == 1]
        if not nb:
            continue
        d = (r["frame"] - st.mean(x["frame"] for x in nb), r["gpu"] - st.mean(x["gpu"] for x in nb))
        dirty = ev is not None and (r["end"] > ev or any(x["end"] > ev for x in nb))
        ok = len(nb) == 2 and not dirty
        key = ROLE[role]
        every.setdefault(key, []).append(d)
        if ok:
            clean.setdefault(key, []).append(d)
        say("   段 %2d B − 隣の A: frame %+.3f・gpu %+.3f ms ｜ 段の frame %.2f ms・33 ms 超 %d（隣の A %s）｜ 証人: 霜 %s・ロックの印 %s・過熱の輪の行 %d ｜ 場 %d・オーバードライブ %d（全機）%s" % (
            r["n"], d[0], d[1], r["frame"], r["slow"], "・".join(str(x["slow"]) for x in nb),
            "—" if r["frost"] is None else r["frost"], "—" if r["lock"] is None else r["lock"], r["heat"], r["fld"], r["od"],
            "" if ok else " ← 使わない（" + ("終盤に重なる" if dirty else "隣の A が 1 つ") + "）"))


def f(ds):
    return "n=%d ｜ frame %+.3f（%+.3f〜%+.3f）・gpu %+.3f（%+.3f〜%+.3f）ms" % (
        len(ds), st.mean(d[0] for d in ds), min(d[0] for d in ds), max(d[0] for d in ds),
        st.mean(d[1] for d in ds), min(d[1] for d in ds), max(d[1] for d in ds))


say()
say("== 証人（窓の中で描かれた数・B の段の和 / A の段の和）")
for role in (0, 2):
    wb, wa = wit.get((role, "B")), wit.get((role, "A"))
    if not wb:
        say("  %s: 段が無い（未測定）" % ROLE[role])
        continue
    say("  %s: B %d 段 = 霜 %d・ロックの印 %d・過熱の輪の行 %d（場 %d・オーバードライブ %d・[CC-X3] の行が 2 つ無い段 %d）｜ A %d 段 = 霜 %d・ロックの印 %d・過熱の輪の行 %d" % (
        ROLE[role], wb["segs"], wb["frost"], wb["lock"], wb["heat"], wb["fld"], wb["od"], wb["nox3"],
        wa["segs"] if wa else 0, wa["frost"] if wa else 0, wa["lock"] if wa else 0, wa["heat"] if wa else 0))
    names = [("霜", wb["frost"])] + ([("過熱の輪（と金の縁）", wb["heat"])] if role == 0 else [("ロックの印", wb["lock"])])
    for nm, v in names:
        if v <= 0:
            say("    🔸 %s は B の段で描かれていない = その見えの重さは未測定" % nm)
say()
say("== まとめ（B − 隣の A・同じ役の 2 本の和）")
for k in every:
    say("  %-34s 使う段: %s" % (k, f(clean[k]) if k in clean else "n=0（未測定と同じ）"))
    say("  %-34s 全部の段: %s" % ("", f(every[k])))
say()
say("結果: " + ("🔴 " + "・".join(bad) if bad else "✅ 証人の陰性（A の段で描いた 0）と段の並び"))
io.open(OUTP, "w", encoding="utf-8", newline="\n").write("# RI1 段 2 の重さ（weight_s2.py が書いた・手で直さない）\n" + "\n".join(out) + "\n")
print("→ " + OUTP)
sys.exit(1 if bad else 0)
