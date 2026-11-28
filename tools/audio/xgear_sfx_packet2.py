# -*- coding: utf-8 -*-
"""音の第 2 段の批評の材料（目隠し）を作る = tools/look/beta/sfx2/<ラウンド>/packet/（批評役に渡す物）+ key.json（渡さない）。

  py -3 -X utf8 tools/audio/xgear_sfx_packet2.py --round r1 --seed 1 [--match-log C:/xgear_tools/meas/sfx_m8.log]
中身（CRITERIA2.md §4）:
  番号つきの音 = 第 2 段の音 37（assets/audio/cc/new2）+ 第 1 段の同じ音 32（assets/audio/cc/new）+ 陰性対照 6（軽くした 2・濁らせた 2・クリップ 2）+ 陽性対照 4（Lumina の録音のまま）
  items.md   番号・音の種類（出来事と連射の速さ = 役の名前は出す・版は出さない）・数（段 = ファイルのまま / 形 = −20 LUFS に揃えた）
  trains.md  連射する音の、役の速さで並べた数
  sets.md    組 P・組 Q（第 1 段の一式 / 第 2 段の一式・どちらがどちらかは書かない）の、音どうしの段（W5・W6・W7）と試合の混ぜ直し（W11・W12）
  sheet_*.png 種類ごとの画（波形・スペクトログラム 30 Hz〜16 kHz・300 Hz より下の 10 ms の流れ）
  CRITERIA2.md・CRITERIA1.md（第 1 段の守りの基準）・events.md（出来事の表）
"""
import argparse
import json
import math
import os
import random
import shutil
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge2 as J  # noqa: E402
import xgear_sfx_render2 as R2  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D1 = os.path.join(ROOT, "assets", "audio", "cc", "new")
D2 = os.path.join(ROOT, "assets", "audio", "cc", "new2")
DR = os.path.join(ROOT, "assets", "audio", "cc", "ref2")
CLASS = {"shot": "主射撃と連射の始め終わり", "hit": "着弾・被弾・撃破", "skill": "スキル", "alt": "右クリック", "ult": "奥の手"}


def kind_of(s):
    r = s.get("rate_hz")
    return "%s%s" % (s["label"], "・連射 %.4g 発/秒" % r if r else "")


def numbers(name, y, fs, rate=None, jitter=None):
    f = W.measure(y, fs, name)
    m = W.measure(J.norm(y, fs), fs, name)
    d = {"長さ ms": f["dur_ms"], "大きさ LUFS": f["lufs"], "最大 dBFS": f["peak_db"], "段 low_db": f["low_db"], "段 punch": f["punch_db"],
         "形 low_db": m["low_db"], "形 sub_db": m["sub_db"], "形 punch": m["punch_db"], "rise ms": m["rise_ms"], "帯の数": m["bands20"], "63Hz 帯": m["oct63_db"], "125Hz 帯": m["oct125_db"],
         "t20 ms": m["t20_ms"], "低音の尾 ms": m["low_t20_ms"], "尾 %": m["tail_pct"], "純音": m["pure"], "下降 oct": m["sweep_oct"], "平らさ": m["flat"],
         "<300Hz %": m["low_pct"], "40-120Hz %": m["sub_pct"], "2-5k %": J.band_pct(y, fs, 2000, 5000), ">5k %": J.band_pct(y, fs, 5000, None), ">2k %": m["bright_pct"],
         "倍音 dB": m["harm_db"], "小スピーカー dB": m["small_drop"], "クリップの標本": int(np.sum(np.abs(y) >= 0.999))}
    tr = None
    if rate:
        j = jitter or {}
        _, T = W.train(y, fs, rate, float(j.get("pitch_pct", 4)), float(j.get("vol_db", 1.0)))
        tr = {"連射の谷 dB": T["train_depth_db"], "谷の底 dBFS": T["train_trough_db"], "連射 − 1 発 LU": T["train_lufs"] - f["lufs"]}
    return d, tr, f


def to_level(y, fs, lufs):
    cur = W.lufs_k(y, fs)
    y = y * 10 ** ((lufs - cur) / 20)
    pk = float(np.abs(y).max())
    return y * min(1.0, 0.89 / pk) if pk > 0.89 else y


def light(y, fs, lufs):
    z = W.band(y, fs, 300, None)[int(0.25 * fs): int(0.25 * fs) + len(y)]
    return to_level(z, fs, lufs)


def mud(y, fs, lufs):
    lowz = W.band(y, fs, None, 200)[int(0.25 * fs): int(0.25 * fs) + len(y)]
    k = np.exp(-np.arange(int(0.5 * fs)) / fs / 0.16)
    tail = np.convolve(lowz, k, mode="full")[: len(y) + int(0.4 * fs)] / fs * 40
    z = np.concatenate([R2.shelf(y, 150, 12.0), np.zeros(int(0.4 * fs))]) + 2.0 * tail
    z[-int(0.05 * fs):] *= np.linspace(1, 0, int(0.05 * fs))
    return to_level(z, fs, lufs)


def clip(y, fs, lufs):
    pk = float(np.abs(y).max()) + 1e-12
    return np.clip(y / pk * 10 ** (14 / 20), -1.0, 1.0) * 0.999


def raw_as(src, fs_want, len_ms, lufs):
    y, fs = sf.read(os.path.join(DR, src + ".wav"), dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    on = np.nonzero(np.abs(y) >= np.abs(y).max() * 10 ** (-34 / 20))[0]
    y = y[max(0, int(on[0]) - 60):][: int(len_ms / 1000 * fs)]
    y[-int(0.04 * fs):] *= np.linspace(1, 0, int(0.04 * fs))
    return to_level(y, fs, lufs), fs


def sheet(path, items, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.signal import spectrogram
    n = len(items)
    cols = 4
    rows = int(math.ceil(n / cols))
    fig, axs = plt.subplots(rows * 3, cols, figsize=(cols * 4.2, rows * 4.6), squeeze=False, gridspec_kw={"height_ratios": [1.0, 1.6, 0.9] * rows})
    for a_ in axs.ravel():
        a_.axis("off")
    for i, (sid, kind, y, fs) in enumerate(items):
        r, c = divmod(i, cols)
        t = np.arange(len(y)) / fs * 1000
        a0, a1, a2 = axs[r * 3][c], axs[r * 3 + 1][c], axs[r * 3 + 2][c]
        for a_ in (a0, a1, a2):
            a_.axis("on")
        a0.plot(t, y, lw=0.5, color="#222")
        a0.set_ylim(-1, 1); a0.set_xlim(0, max(t[-1], 100)); a0.set_title("%s  %.0f ms" % (sid, t[-1]), fontsize=9); a0.tick_params(labelsize=6)
        f, tt, S = spectrogram(np.concatenate([y, np.zeros(512)]), fs=fs, nperseg=1024, noverlap=896)
        S = 10 * np.log10(S + 1e-14)
        keep = f >= 30
        a1.pcolormesh(tt * 1000, f[keep], S[keep], vmin=S.max() - 70, vmax=S.max(), shading="auto", cmap="magma")
        a1.set_yscale("log"); a1.set_ylim(30, 16000); a1.set_xlim(0, max(t[-1], 100)); a1.tick_params(labelsize=6)
        a1.axhline(300, color="w", lw=0.4, ls=":")
        pad = int(0.25 * fs)
        low = W.band(y, fs, None, 300)[pad:pad + len(y)]
        fl = 20 * np.log10(np.maximum(W.rms_flow(low, fs, 0.010), 1e-5))
        fa = 20 * np.log10(np.maximum(W.rms_flow(y, fs, 0.010), 1e-5))
        a2.plot(np.arange(len(fa)) * 10, fa, lw=0.8, color="#888", label="all")
        a2.plot(np.arange(len(fl)) * 10, fl, lw=1.0, color="#c22", label="<300Hz")
        a2.set_ylim(-70, 0); a2.set_xlim(0, max(t[-1], 100)); a2.tick_params(labelsize=6)
        if i == 0:
            a2.legend(fontsize=6, loc="upper right")
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)


def fmt(v):
    return "%d" % v if isinstance(v, (int, np.integer)) else ("%.2f" % v if abs(v) < 10 and not float(v).is_integer() else "%.1f" % v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--match-log", default="C:/xgear_tools/meas/sfx_m8.log")
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    D = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json"), encoding="utf-8"))
    base = os.path.join(ROOT, "tools", "look", "beta", "sfx2", a.round)
    pk = os.path.join(base, "packet")
    if os.path.isdir(pk):
        shutil.rmtree(pk)
    os.makedirs(pk)
    items = []   # dict(name, ver, y, fs, kind, group, rate, jitter, control, role, positive)
    for s in D["sounds"]:
        n = s["name"]
        y, fs = J.rd(os.path.join(D2, n + ".wav"))
        items.append(dict(name=n, ver="s2", y=y, fs=fs, kind=kind_of(s), group=s["group"], rate=s.get("rate_hz"), jitter=s.get("jitter")))
        p1 = os.path.join(D1, n + ".wav")
        if os.path.isfile(p1):
            y1, f1 = J.rd(p1)
            items.append(dict(name=n, ver="s1", y=y1, fs=f1, kind=kind_of(s), group=s["group"], rate=s.get("rate_hz"), jitter=s.get("jitter")))
    by = {(i["name"], i["ver"]): i for i in items}

    def ctl(name, fn, tag, role):
        b = by[(name, "s2")]
        tgt = W.lufs_k(b["y"], b["fs"])
        items.append(dict(name=name, ver="ctl", y=fn(b["y"], b["fs"], tgt), fs=b["fs"], kind=b["kind"], group=b["group"], rate=b["rate"], jitter=b["jitter"], control=tag, role=role))
    ctl("shot_assault", light, "軽くした（300 Hz より下を切った）", "A")
    ctl("hit_dealt", light, "軽くした（300 Hz より下を切った）", "A")
    ctl("shot_defender", mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "B")
    ctl("hit_taken", mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "B")
    ctl("shot_operator", clip, "クリップさせた", "B")
    ctl("kill", clip, "クリップさせた", "B")
    for src, as_name, ln in (("marksman-rifle-close-dry-report", "shot_operator", 400), ("mounted-arcade-autocannon-close-dry-report", "shot_defender", 400),
                             ("close-concussion-wave", "hit_taken", 280), ("heavy-metal-door-slam", "kill", 520)):
        b = by[(as_name, "s2")]
        y, fs = raw_as(src, b["fs"], ln, W.lufs_k(b["y"], b["fs"]))
        items.append(dict(name=as_name, ver="pos", y=y, fs=fs, kind=b["kind"], group=b["group"], rate=b["rate"], jitter=b["jitter"], positive=src))
    ids = ["S%03d" % x for x in rnd.sample(range(100, 999), len(items))]
    rnd.shuffle(items)
    key = {}
    cols = None
    rows_i, rows_t = [], []
    for sid, it in zip(ids, items):
        it["id"] = sid
        d, tr, _f = numbers(it["name"], it["y"], it["fs"], it["rate"], it["jitter"])
        # 🔴 設計の層の数・録音の層の数は載せない（番号から版が推せる = 目隠しが破れる。W3 の層は機械の判定が見る）
        cols = cols or list(d.keys())
        rows_i.append((sid, it["kind"], it["group"], d))
        if tr:
            rows_t.append((sid, it["kind"], tr))
        key[sid] = {"name": it["name"], "ver": it["ver"], "control": it.get("control"), "role": it.get("role"), "positive": it.get("positive")}
    rows_i.sort(key=lambda r: (list(CLASS).index(r[2]), r[1], r[0]))
    L = ["# 番号つきの音（%d 個）" % len(items), "", "- 同じ「音の種類」の行が 2〜4 つ在る = 作りの違う版。どれがどの版かは書いていない。",
         "- 「段」= ファイルのまま（試合ではこれに音量 0.8 が掛かる）/「形」= 大きさを −20 LUFS(K) に揃えて測った数（dBFS）。数の意味と線 = CRITERIA2.md §1。", ""]
    for g, gl in CLASS.items():
        rs = [r for r in rows_i if r[2] == g]
        if not rs:
            continue
        L += ["## %s" % gl, "", "| 番号 | 音の種類 | " + " | ".join(cols) + " |", "|---|---|" + "---:|" * len(cols)]
        L += ["| %s | %s | %s |" % (sid, kind, " | ".join(fmt(d[c]) for c in cols)) for sid, kind, _g, d in rs]
        L.append("")
    open(os.path.join(pk, "items.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    tc = ["連射の谷 dB", "谷の底 dBFS", "連射 − 1 発 LU"]
    L = ["# 連射する音（役の速さで並べた・高さと音量の揺らしつき）", "", "- 連射の谷 = 300 Hz より下の 10 ms の流れの「山 − 谷」（大きい = 1 発ずつの山が立つ）/ 連射 − 1 発 = 並べた大きさ − 1 発の大きさ（線 ≤ +3 LU）", "",
         "| 番号 | 音の種類 | " + " | ".join(tc) + " |", "|---|---|---:|---:|---:|"]
    L += ["| %s | %s | %s |" % (sid, kind, " | ".join("%.1f" % tr[c] for c in tc)) for sid, kind, tr in sorted(rows_t, key=lambda r: (r[1], r[0]))]
    open(os.path.join(pk, "trains.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    # 組（第 1 段の一式 / 第 2 段の一式）= 名前を P・Q に
    lab = {"s1": "P", "s2": "Q"} if rnd.random() < 0.5 else {"s1": "Q", "s2": "P"}
    key["_sets"] = {v: k for k, v in lab.items()}
    L = ["# 組 P と組 Q（一式どうしの比べ・どちらが新しいかは書いていない）", ""]
    for ver in ("s1", "s2"):
        M = {}
        for it in items:
            if it["ver"] == ver:
                m, _ = J.judge_one(it["name"], it["y"], it["fs"])
                M[it["name"]] = m
        cr = J.cross_set(M)
        L += ["## 組 %s — 音どうしの段（CRITERIA2 W5・W6・W7）" % lab[ver], "", "| 項目 | 数 |", "|---|---|"] + ["| %s | %s |" % (c[0], c[2]) for c in cr] + [""]
    if a.match_log and os.path.isfile(a.match_log):
        import xgear_sfx_remix2 as X
        evs, endg = X.load_events(a.match_log)
        r1 = X.analyse(evs, endg, X.Bank(1))
        r2 = X.analyse(sorted(evs + X.new_events(evs), key=lambda e: e["t"]), endg, X.Bank(2))
        L += ["## 試合 1 本（8 分・同じ出来事の列）を組ごとの音で混ぜ直した（CRITERIA2 W11・W12）", "",
              "| 測り | 組 %s | 組 %s |" % (lab["s1"], lab["s2"]), "|---|---:|---:|",
              "| 出来事の数 | %d | %d |" % (r1["events"], r2["events"]),
              "| 大事な音の窓で K 重みの比 ≥ +3 dB（別の大事な音が重なる窓を除く）| %d / %d | %d / %d |" % (r1["new_ok"], r1["new_n"], r2["new_ok"], r2["new_n"]),
              "| 同じ窓で 300 Hz より下の比 ≥ 0 dB | %d / %d | %d / %d |" % (r1["low_ok"], r1["new_n"], r2["low_ok"], r2["new_n"]),
              "| 全部の窓で K 重みの比 ≥ +3 dB（参考）| %d / %d | %d / %d |" % (r1["old_ok"], r1["imp"], r2["old_ok"], r2["imp"]),
              "| いつもの音だけの低音の溜まり（300 Hz より下の 3 秒の RMS の最大・dBFS）| %.1f | %.1f |" % (r1["routine_low3_db"], r2["routine_low3_db"]),
              "| 全体の大きさ（400 ms 窓の最大 / 中央・LUFS）| %.1f / %.1f | %.1f / %.1f |" % (r1["mom_max"], r1["mom_median"], r2["mom_max"], r2["mom_median"]),
              "| 混ぜの最大（dBFS・出口の −9 dB の前）| %.1f | %.1f |" % (r1["mix_peak_db"], r2["mix_peak_db"]), ""]
    open(os.path.join(pk, "sets.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    # 出来事の表
    L = ["# 出来事の表（音の種類ごと・鳴らすコードの出来事）", "", "| 音の種類 | 出来事 | 頭 ms | 溜め ms | 前打ち ms | 連射 発/秒 | 距離 近〜遠 m | 同時の数 |", "|---|---|---:|---:|---:|---:|---|---:|"]
    for s in D["sounds"]:
        w = s.get("world") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (s["label"], s.get("event", ""), s.get("head_ms", 0), s.get("windup_ms", 0), s.get("pre_ms", 0), s.get("rate_hz", "—"),
                                                          ("%s〜%s" % (w.get("near_m"), w.get("far_m"))) if w else "自機", s.get("max_conc", "")))
    open(os.path.join(pk, "events.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    shutil.copyfile(os.path.join(ROOT, "tools", "look", "beta", "sfx2", "CRITERIA2.md"), os.path.join(pk, "CRITERIA2.md"))
    shutil.copyfile(os.path.join(ROOT, "tools", "look", "beta", "sfx", "CRITERIA.md"), os.path.join(pk, "CRITERIA1.md"))
    if not a.no_sheets:
        for g, gl in CLASS.items():
            its = sorted([it for it in items if it["group"] == g], key=lambda it: (it["kind"], it["id"]))
            for k in range(0, len(its), 16):
                sheet(os.path.join(pk, "sheet_%s_%d.png" % (g, k // 16 + 1)), [("%s %s" % (it["id"], it["kind"][:14]), it["kind"], it["y"], it["fs"]) for it in its[k:k + 16]], "%s（%d）" % (gl, k // 16 + 1))
    json.dump(key, open(os.path.join(base, "key.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[SFX2-PACKET] %s: 音 %d（第 2 段 %d・第 1 段 %d・陰性対照 %d・陽性対照 %d）→ %s" % (a.round, len(items), sum(1 for i in items if i["ver"] == "s2"), sum(1 for i in items if i["ver"] == "s1"),
                                                                           sum(1 for i in items if i["ver"] == "ctl"), sum(1 for i in items if i["ver"] == "pos"), os.path.relpath(pk, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
