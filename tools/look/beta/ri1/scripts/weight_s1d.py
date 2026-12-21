# -*- coding: utf-8 -*-
"""RI1 段 1d: 重さのまとめ（UE なし・ログを読むだけ）→ data/weight_s1d.txt
  測り方 = 段 1c の測り直しと同じ: xgear.CCHudSeq の段ごとの平均（段の頭 3 秒は捨ててある）で、B の段（口の値の頭が 0 でない段）− 両隣の A の段（切）の平均。
    順を逆にした 2 本（wp1 ↔ wp2・wl1 ↔ wl2）。段 1c の版（xgear.CCRiDemoOld 3）も同じランの中で測る = 段 1d と段 1c の差は同じランの中で読む。
  🔴 試合の終盤に重ねない = 試合 900 秒・終盤 880 秒（台帳 C-427）。終盤の最初の知らせ（[CC-EVENT] t=280 か 相 = 終盤）より後に掛かる段は使わない。
  🔴 時刻は日付ごと読む（UE のログは UTC = 日本の 09:00 で日付が変わる。時と分だけで数えると、またいだ段の長さが狂う）。
  ラン:
    wp1・wp2 = 材だけ（止めた姿 = 時刻をピンで止める・口 = Pin|T|Old）。Pin 1 = 場 / 2 = 回復の弾。T 5.0 = 続く間・1.5 = 出（杭が飛び出す所）。
    wl1w・wl2w = 粒込み（実時間・口 = Loop|Neg|Old）。Neg 2 = 粒だけ抜く（材と網は残す）。縁どりを消した分（Ric 2026-12-21 05:10）は段 1d の数に含まれている。
    wh1 = いちばん重い場面（5 対 5・bot あり・口 = Loop|Twin）。Twin 1 = 場 2 つ（2 つ目は 30 m 前）+ 回復の弾 2 発。
      wh1 では、B の段に丸ごと入る [PERFW]（30 秒の窓）の最低 fps と、段ごとの 33 ms 超のフレームの数も出す。
    ww1・ww2 = 壁（Q）の新しい形（口 = xgear.CC5t・A = 47 今の形 / B = 175 新しい形・24 秒 × 14〜15 段・自動の技で 12 秒ごとに 1 枚・22 m 先）。
      形は出た時に決まる（AXGearCCWall::bWave）。壁の一生 9.8 秒 + 12 秒ごと = 段の測る窓（頭の 3 秒を捨てた 21 秒）には、その段の値で出た 2 枚だけが入る（前の段の 2 枚目は窓の始まりの約 1.5 秒前に崩れる）。
      ww2 は B を偶数の段へ（順を逆）+ 証人の枚 9 つ（各段の頭の捨てる 3 秒の中・前の段の壁が崩れる約 1.2 秒前 = 47 / 175 が交互に写った = chk_ww2_shapes.jpg）。
  🔴 走り始めの重さ（試しのラン wp1 で見つけた）: 30 秒の窓で 11.8 → 10.0 → 9.4 ms と約 90 秒かけて下がる（引っかかりではない = 33 ms 超は 0）。
    = 先頭の K 段は B にも隣の A にも使わない（wp3・wp4 = 4 段 80 秒 / wl1w・wl2w = 3 段 85.5 秒 / wh1 = 1 段 60 秒）。
    最後の段は次の段へ移らないので行が出ない = 並びの末尾に A を 1 つ余分に置く（最後の B の隣の A が記録されるように）。
    wp1（試し・先頭の捨て段と末尾の A が無い並び）は数に使わない。
使い方: py -3 -X utf8 weight_s1d.py"""
import datetime as dt
import io
import os
import re
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TS = r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]"
PAT = re.compile(TS + r".*\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+) ｜ 33 ms 超 (\d+)")
EV = re.compile(TS + r".*(\[CC-EVENT\] t=280|相 = 終盤)")
PW = re.compile(TS + r".*\[PERFW\] t=(\d+)s frame ([\d.]+)ms（(\d+) fps）game ([\d.]+) / render ([\d.]+) / GPU ([\d.]+) / hitch>33ms (\d+) / >100ms (\d+)")
PF = re.compile(TS + r".*\[PERFFLOOR\] (.*)")
T = "C:/xgear_tools/ri1s1d/"
WP = {"1|5.0|0": "段 1d 場・材だけ 続く間", "1|1.5|0": "段 1d 場・材だけ 出", "1|5.0|3": "段 1c 場・材だけ 続く間", "1|1.5|3": "段 1c 場・材だけ 出",
      "2|1.4|0": "段 1d 弾・材だけ", "2|1.4|3": "段 1c 弾・材だけ"}
WL = {"1|0|0": "段 1d 場・粒込み", "1|2|0": "段 1d 場・粒なし", "1|0|3": "段 1c 場・粒込み"}
WH = {"3|1": "場 2 つ + 弾 2 発", "3|0": "場 1 つ + 弾 1 発"}
WW = {"175": "壁 新しい形（今の形との差）"}
RUNS = [("材だけ", "shot_wp3", WP, 4), ("材だけ", "shot_wp4", WP, 4), ("粒込み", "shot_wl1w", WL, 3), ("粒込み", "shot_wl2w", WL, 3), ("いちばん重い場面", "shot_wh1", WH, 1), ("壁の形", "shot_ww1", WW, 4), ("壁の形", "shot_ww2", WW, 4)]
OUTP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "weight_s1d.txt"))
out = []


def say(s=""):
    print(s)
    out.append(s)


def when(m):
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups()[:7])
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000)


def is_a(v):
    return v.split("|")[0] in ("0", "0.0", "47")   # 47 = 壁の今の形（ww1・ww2 の A）


clean, every = {}, {}
for kind, run, names, skip in RUNS:
    p = T + run + "/ue.log"
    if not os.path.exists(p):
        say("== %s %s ｜ 🔴 ログが無い（未測定）" % (kind, run))
        continue
    rows, ev, pw, pf = [], None, [], []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = PAT.match(ln)
        if m:
            g = m.groups()
            end = when(m)
            span = float(g[10]) + 3.0
            if int(g[7]) >= skip:
                rows.append(dict(end=end, start=end - dt.timedelta(seconds=span), n=int(g[7]), v=g[8], frame=float(g[11]), gpu=float(g[14]), slow=int(g[15])))
            continue
        m = EV.match(ln)
        if m and ev is None:
            ev = when(m)
            continue
        m = PW.match(ln)
        if m:
            g = m.groups()
            pw.append(dict(end=when(m), t=int(g[7]), ms=float(g[8]), fps=int(g[9]), h33=int(g[13]), h100=int(g[14])))
            continue
        m = PF.match(ln)
        if m:
            pf.append(m.group(8))
    say("== %s %s ｜ 使う段 %d（先頭の %d 段は捨てた）｜ 終盤の最初の知らせ %s" % (kind, run, len(rows), skip, "無し" if ev is None else "= 段 %s の途中" % next((r["n"] for r in rows if r["end"] > ev), "最後の後")))
    for i, r in enumerate(rows):
        if is_a(r["v"]):
            continue
        nb = [rows[j] for j in (i - 1, i + 1) if 0 <= j < len(rows) and is_a(rows[j]["v"])]
        if not nb:
            continue
        d = (r["frame"] - st.mean(x["frame"] for x in nb), r["gpu"] - st.mean(x["gpu"] for x in nb))
        dirty = ev is not None and (r["end"] > ev or any(x["end"] > ev for x in nb))
        ok = len(nb) == 2 and not dirty
        k = (kind, names.get(r["v"], r["v"]))
        every.setdefault(k, []).append(d)
        if ok:
            clean.setdefault(k, []).append(d)
        extra = ""
        if run == "shot_wh1":
            inw = [w for w in pw if w["end"] - dt.timedelta(seconds=30) >= r["start"] and w["end"] <= r["end"]]
            aw = [w for x in nb for w in pw if w["end"] - dt.timedelta(seconds=30) >= x["start"] and w["end"] <= x["end"]]
            extra = " ｜ 段の frame %.2f ms・33 ms 超 %d（隣の A %s）｜ 丸ごと入る 30 秒の窓 %d 個・最低 %s fps（隣の A の窓 %s）" % (
                r["frame"], r["slow"], "・".join(str(x["slow"]) for x in nb), len(inw),
                min((w["fps"] for w in inw), default="—"), "最低 %d fps" % min(w["fps"] for w in aw) if aw else "無し")
        say("   段 %2d %-20s frame %+.3f・gpu %+.3f ms %s%s" % (r["n"], names.get(r["v"], r["v"]), d[0], d[1],
            "" if ok else "← 使わない（" + ("終盤に重なる" if dirty else "") + ("・" if dirty and len(nb) < 2 else "") + ("隣の A が 1 つ" if len(nb) < 2 else "") + "）", extra))
    if run == "shot_wh1":
        say("   [PERFW] の窓 %d 個 ｜ 最低 %s fps ｜ [PERFFLOOR] の最後の行: %s" % (len(pw), min((w["fps"] for w in pw), default="—"), pf[-1] if pf else "無し"))


def f(ds):
    return "n=%d ｜ frame %+.2f（%+.2f〜%+.2f）・gpu %+.2f（%+.2f〜%+.2f）ms" % (
        len(ds), st.mean(d[0] for d in ds), min(d[0] for d in ds), max(d[0] for d in ds),
        st.mean(d[1] for d in ds), min(d[1] for d in ds), max(d[1] for d in ds))


say()
say("== まとめ（B − 隣の A・2 本の和）")
for k in every:
    say("  %-10s %-20s 汚れを除く: %s" % (k[0], k[1], f(clean[k]) if k in clean else "n=0（未測定と同じ）"))
    say("  %-10s %-20s 全部の段 : %s" % ("", "", f(every[k])))
io.open(OUTP, "w", encoding="utf-8", newline="\n").write("# RI1 段 1d の重さ（weight_s1d.py が書いた・手で直さない）\n" + "\n".join(out) + "\n")
print("→ " + OUTP)
