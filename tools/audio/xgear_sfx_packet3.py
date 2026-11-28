# -*- coding: utf-8 -*-
"""音の第 3 段の批評の材料（目隠し）= tools/look/beta/sfx3/<ラウンド>/packet/（批評役に渡す物）+ 鍵（リポジトリの外・渡さない）。

  py -3 -X utf8 tools/audio/xgear_sfx_packet3.py --round r1 --seed 101 --key-out C:/xgear_tools/sfx3_keys/r1_key.json --critic-model "Opus 5.5"
中身（CRITERIA3.md §7）:
  番号つきの音 = 第 3 段の音（設計に pick の在る音 = assets/audio/cc/new3）+ 第 2 段の口で鳴る同じ音（芯 = new2・残り = 第 1 段 new）+ 陰性対照 9 + 陽性対照
  items.md（一発の数 = 第 2 段の材料の数 + v3 の数）・loops.md（ループの数）・trains.md（連打・連射・上限の速さ・弾と当ての重ね）・
  sets.md（組 P・組 Q = 第 2 段の口の一式 / 第 3 段の口の一式 = どちらがどちらかは書かない）・events.md・sheet_*.png（群ごと・ループは頭の 8 秒）
  CRITERIA3.md・CRITERIA2.md・CRITERIA1.md・CRITIC_BRIEF.md = 🔴 批評役の写し（線は全部残し、今の音の数の列・やり方の節・敵対役の節を外す）
  鍵 = --key-out（リポジトリの外）・meta.json = 種と批評役のモデル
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
import xgear_sfx_judge2 as J2  # noqa: E402
import xgear_sfx_judge3 as J3  # noqa: E402
import xgear_sfx_packet2 as P2  # noqa: E402
import xgear_sfx_analyze as A1  # noqa: E402
import xgear_sfx_remix2 as X2  # noqa: E402
import xgear_sfx_remix3 as X3  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

AUD = os.path.join(ROOT, "assets", "audio", "cc")
D1, D2, D3 = os.path.join(AUD, "new"), os.path.join(AUD, "new2"), os.path.join(AUD, "new3")
REF = [os.path.join(AUD, "ref2"), os.path.join(AUD, "ref3")]
CLASS = [("芯の主射撃と着弾", {"shot", "hit"}), ("芯の技・右クリック・奥の手", {"skill", "alt", "ult"}), ("石と橋", {"石と橋"}), ("拠点", {"拠点"}), ("試合の知らせ", {"知らせ"}),
         ("自機の状態", {"状態"}), ("切と移動", {"切と移動"}), ("結晶と灯", {"結晶", "灯", "環境の粒"}), ("HUD", {"HUD"}), ("ループ", {"ループ"})]


def cls_of(name, spec):
    g = J3.GROUP_OF.get(name)
    if name == "lantern_loop":
        return "ループ"
    if g:
        return {"灯": "結晶と灯", "結晶": "結晶と灯", "環境の粒": "結晶と灯", "石と橋": "石と橋", "拠点": "拠点", "知らせ": "試合の知らせ", "状態": "自機の状態",
                "切と移動": "切と移動", "HUD": "HUD", "ループ": "ループ"}[g]
    grp = spec.get("group")
    return "芯の主射撃と着弾" if grp in ("shot", "hit") else "芯の技・右クリック・奥の手"


def kind_of(s):
    r = s.get("rate_hz")
    return "%s%s" % (s.get("label", s["name"]), "・連射 %.4g 回/秒" % r if r else "")


def mouth2_path(name, S2, S1):
    if name in S2:
        return os.path.join(D2, name + ".wav")
    if name in S1:
        return os.path.join(D1, name + ".wav")
    return None


def v3_numbers(y, fs):
    yn = J2.norm(y, fs)
    g, _, _ = J3.glide(y, fs)
    return {"低音の持続 ms": J3.low_hold_ms(yn, fs), "純音の線の高さの変わり oct": g, "300Hz 下の重心 Hz": J3.low_centroid(yn, fs),
            "小スピーカーの後の大きさ LUFS（段）": J3.hpf_lufs(y, fs)}


def loop_numbers(y, fs):
    an = J3.amb_numbers(y, fs)
    seam = float(abs(y[0] - y[-1]) / (np.mean(np.abs(np.diff(y))) + 1e-12))
    n4 = int(0.4 * fs)
    sj = abs(20 * math.log10(float(np.sqrt(np.mean(y[-n4:] ** 2))) + 1e-12) - 20 * math.log10(float(np.sqrt(np.mean(y[:n4] ** 2))) + 1e-12))
    return {"継ぎ目を跨ぐ 400ms の跳び dB": sj, "長さ 秒": an["dur_s"], "大きさ LUFS（輪）": an["lufs_loop"], "400ms の揺れ dB": an["st_std"], "400ms の跳び dB（継ぎ目込み）": an["step400"],
            "目立つ粒 回/分": an["salient_min"], "<250Hz %": an["low250"], "2-5k %": an["k25"], ">5k %": an["hi5"], "継ぎ目の比": seam}


def seam_click(y, fs, lufs):
    z = y.copy()
    pk = float(np.abs(z).max())
    z[-3:] = np.array([0.5, -0.6, 0.7]) * pk   # 輪の継ぎ目にプチ音
    return z


def step_jump(y, fs, lufs):
    z = y.copy()
    z[len(z) // 2:] *= 2.0   # 途中から +6 dB
    return P2.to_level(z, fs, lufs)


def long_tail(y, fs, lufs):
    n = int(1.5 * fs)
    t = np.arange(n) / fs
    tail = np.random.default_rng(3).standard_normal(n) * np.exp(-t / 0.5) * float(np.abs(y).max()) * 0.12
    return P2.to_level(np.concatenate([y, tail]), fs, lufs)


def raw_as3(src, fs_want, len_ms, lufs):
    p = next((os.path.join(d, src + ".wav") for d in REF if os.path.isfile(os.path.join(d, src + ".wav"))), None)
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    on = np.nonzero(np.abs(y) >= np.abs(y).max() * 10 ** (-34 / 20))[0]
    y = y[max(0, int(on[0]) - 60):][: int(len_ms / 1000 * fs)]
    y[-int(0.04 * fs):] *= np.linspace(1, 0, int(0.04 * fs))
    return P2.to_level(y, fs, lufs), fs


def set_paths(mouth, S1, S2, S3, picked):
    out = {}
    for n in list(S2) + [x for x in S1 if x not in S2] + [x for x in J3.NEW4]:
        if mouth == 3 and n in picked and os.path.isfile(os.path.join(D3, n + ".wav")):
            out[n] = os.path.join(D3, n + ".wav")
        else:
            p = mouth2_path(n, S2, S1)
            if p and os.path.isfile(p):
                out[n] = p
    return out


def set_numbers(paths, S1, S2, S3, mouth):
    """組ごとの音どうしの数（判定はしない = 数だけ）"""
    Y = {n: J3.rd(p) for n, p in paths.items()}
    M = {}
    for n in S2:
        if n in Y:
            y, fs = Y[n]
            m = W.measure(J2.norm(y, fs), fs, n)
            f = W.measure(y, fs, n)
            m["file_low_db"], m["file_punch_db"], m["file_lufs"] = f["low_db"], f["punch_db"], f["lufs"]
            M[n] = m
    rows = [(c[0], c[2]) for c in J2.cross_set(M)]
    sh = J2.SHOTS5
    if all(n in M for n in sh):
        rows.append(("H9 形の sub（40〜120 Hz）", "・".join("%s %.1f" % (n.replace("shot_", ""), M[n]["sub_db"]) for n in sh)))
        rows.append(("H9 40〜120 Hz の割合 %", "・".join("%s %.1f" % (n.replace("shot_", ""), M[n]["sub_pct"]) for n in sh)))
        lc = {n: J3.low_centroid(J2.norm(*Y[n]), Y[n][1]) for n in sh + ["decoy_shot"] if n in Y}
        rows.append(("H13 300 Hz より下の重心 Hz", "・".join("%s %.0f" % (n.replace("shot_", ""), v) for n, v in lc.items())))
        E = {n: J3.head_env(J2.norm(*Y[n]), Y[n][1]) for n in sh}
        mx = max(float(np.corrcoef(E[a][:min(len(E[a]), len(E[b]))], E[b][:min(len(E[a]), len(E[b]))])[0, 1]) for i, a in enumerate(sh) for b in sh[i + 1:])
        rows.append(("H13 頭の 60 ms の包絡の相関の最大", "%.3f" % mx))
        hs = [M[n]["harm_db"] for n in sh]
        rows.append(("H13 主射撃 5 つの倍音の幅 dB", "%.2f" % (max(hs) - min(hs))))
    MA = {n: A1.metrics(Y[n][0], Y[n][1], bool((S3.get(n) or S2.get(n) or S1.get(n) or {}).get("loop"))) for n in Y}
    def cen(n):
        return MA[n]["centroid"] if n in MA else float("nan")
    rows.append(("R8 重心 決める / 戻る Hz", "%.0f / %.0f" % (cen("confirm"), cen("ui_back"))))
    rows.append(("R8 重心 勝ち / 引き分け / 負け Hz", "%.0f / %.0f / %.0f" % (cen("win"), cen("draw"), cen("lose"))))
    if "win" in MA and "lose" in MA:
        rows.append(("R8 250 Hz より下 勝ち / 負け %", "%.0f / %.0f" % (100 * MA["win"]["lo"], 100 * MA["lose"]["lo"])))
    for on, off in (("barrier_on", "barrier_off"), ("scope_in", "scope_out"), ("cloak_on", "cloak_off"), ("fly_up", "fly_down")):
        rows.append(("R8 重心 入り / 切（%s）Hz" % on.split("_")[0], "%.0f / %.0f" % (cen(on), cen(off))))
    beds = [n for n in J3.SKY if n in Y]
    if len(beds) == 4:
        BP = {n: A1.mel_profile(*Y[n]) for n in beds}
        rows.append(("L7 4 つの空の平均のスペクトルの相関（朝昼・朝夕・朝夜・昼夕・昼夜・夕夜）", "・".join("%.4f" % float(np.corrcoef(BP[beds[i]], BP[beds[j]])[0, 1]) for i in range(4) for j in range(i + 1, 4))))
        P = {}
        for n in beds + (["amb_wind"] if "amb_wind" in Y else []):
            lu = A1.lufs_integrated(A1.kweight(np.concatenate([Y[n][0], Y[n][0]]), Y[n][1]), Y[n][1])
            P[n] = 10 ** ((lu + 0.691) / 10)
        s3 = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json"), encoding="utf-8"))
        wk = (s3.get("sky_mix") or {}).get("wind_keys") or [[0, 0.0], [300, 0.0]]
        ep = (mouth == 3) and bool((s3.get("sky_mix") or {}).get("equal_power", True))
        dev, rate, step = J3.sky_judge(P, ep, wk if mouth == 3 else [[0, 0.0], [300, 0.0]])
        rows.append(("L8 空の時刻の重ね替え（試合の速さ）= 線からの外れ dB・変わる速さ dB/秒・400 ms の跳び dB", "%.2f・%.3f・%.2f" % (dev, rate, step)))
    # 近い組（基準 v1 C8 の「近すぎる」= r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25・家族の組を除く）= 長さの比 ≤ 1.25 の組の r_spec・r_env
    MP = {n: A1.mel_profile(*Y[n]) for n in Y if n not in J3.LOOPS}
    EV = {n: A1.env600(*Y[n]) for n in Y if n not in J3.LOOPS}

    def lab(n):
        return kind_of(S3.get(n) or S2.get(n) or S1.get(n) or {"label": n})

    def near(x, z):
        rs = float(np.corrcoef(MP[x], MP[z])[0, 1])
        re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
        dx, dz = len(Y[x][0]) / Y[x][1], len(Y[z][0]) / Y[z][1]
        return rs, re_, max(dx, dz) / max(1e-6, min(dx, dz))
    cand = []
    for ns in list(J3.GROUPS.values()) + list(A1.SETS.values()):
        ns = [x for x in ns if x in MP]
        cand += [(ns[i], ns[j]) for i in range(len(ns)) for j in range(i + 1, len(ns))]
    rest = [n for n in MP if n in J3.GROUP_OF]
    core = [n for n in MP if n not in J3.GROUP_OF]
    cand += [(a_, b_) for a_ in rest for b_ in core]
    seen, near_rows = set(), []
    for a_, b_ in cand:
        k = frozenset((a_, b_))
        if a_ == b_ or k in seen or k in A1.FAMILY:
            continue
        seen.add(k)
        rs, re_, dr = near(a_, b_)
        if dr <= 1.25:
            near_rows.append((min(rs / 0.95, re_ / 0.90), lab(a_), lab(b_), rs, re_, dr))
    near_rows.sort(key=lambda r: -r[0])
    nbad = sum(1 for r in near_rows if r[3] >= 0.95 and r[4] >= 0.90)
    rows.append(("近い組（長さの比 ≤ 1.25 の組 %d のうち近いほうから 15・線 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 で近すぎる = %d 組）" % (len(near_rows), nbad),
                 "<br>".join("%s ↔ %s: r_spec %.3f・r_env %.3f・長さの比 %.2f" % (r[1], r[2], r[3], r[4], r[5]) for r in near_rows[:15])))
    if "hit_dealt" in MP:
        rows.append(("H10 当てた ↔ 主射撃 5 つ（線 = r_spec ≤ 0.90 か 長さの比 ≥ 1.25）", "<br>".join("当てた ↔ %s: r_spec %.3f・長さの比 %.2f" % ((lab(n),) + tuple(near("hit_dealt", n)[i] for i in (0, 2))) for n in J2.SHOTS5 if n in MP)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--key-out", required=True, help="🔴 鍵の置き場（リポジトリの外・批評役の作業の場所の外）")
    ap.add_argument("--critic-model", default="")
    ap.add_argument("--match-log", default="C:/xgear_tools/meas/sfx_m8.log")
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()
    assert not os.path.abspath(a.key_out).lower().startswith(os.path.abspath(ROOT).lower()), "🔴 鍵をリポジトリの中に置かない"
    rnd = random.Random(a.seed)
    _s1, S1, S2, S3, s3 = J3.spec_of()
    picked = [n for n in s3.get("listen_first", []) if n in S3 and S3[n].get("pick") and S3[n]["pick"] in (S3[n].get("cands") or {}) and os.path.isfile(os.path.join(D3, n + ".wav"))]
    base = os.path.join(ROOT, "tools", "look", "beta", "sfx3", a.round)
    pk = os.path.join(base, "packet")
    if os.path.isdir(pk):
        shutil.rmtree(pk)
    os.makedirs(pk)
    items = []
    for n in picked:
        s = S3[n]
        loop = bool(s.get("loop"))
        y, fs = J3.rd(os.path.join(D3, n + ".wav"))
        items.append(dict(name=n, ver="s3", y=y, fs=fs, kind=kind_of(s), cls=cls_of(n, s), rate=s.get("rate_hz"), jitter=s.get("jitter"), loop=loop))
        p2 = mouth2_path(n, S2, S1)
        if p2 and os.path.isfile(p2):
            y2, f2 = J3.rd(p2)
            items.append(dict(name=n, ver="s2", y=y2, fs=f2, kind=kind_of(s), cls=cls_of(n, s), rate=s.get("rate_hz"), jitter=s.get("jitter"), loop=loop))
    by = {(i["name"], i["ver"]): i for i in items}

    def ctl(name, fn, tag, role):
        b = by.get((name, "s3"))
        if not b:
            return False
        tgt = W.lufs_k(b["y"], b["fs"]) if not b["loop"] else A1.lufs_integrated(A1.kweight(np.concatenate([b["y"], b["y"]]), b["fs"]), b["fs"])
        items.append(dict(name=name, ver="ctl", y=fn(b["y"], b["fs"], tgt), fs=b["fs"], kind=b["kind"], cls=b["cls"], rate=b["rate"], jitter=b["jitter"], loop=b["loop"], control=tag, role=role))
        return True

    def first(names, fn, tag, role):
        for n in names:
            if ctl(n, fn, tag, role):
                return

    first(["bridge_land", "bridge_fall", "match_end"], P2.light, "軽くした（300 Hz より下を切った）", "AC")
    first(["cap_lost", "cap_taken", "lose"], P2.light, "軽くした（300 Hz より下を切った）", "AC")
    first(["cap_taken", "countdown", "respawn"], P2.mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "BC")
    first(["stunned", "sealed", "armor_broken"], P2.mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "BC")
    first(["win", "overtime", "draw"], P2.clip, "クリップさせた", "BC")
    first(["ui_open", "confirm", "ui_back"], P2.clip, "クリップさせた", "BC")
    first(["amb_day", "amb_morning"], seam_click, "ループの継ぎ目にプチ音", "BC")
    first(["amb_night", "amb_sunset"], step_jump, "ループの途中で +6 dB の段の跳び", "BC")
    first(["confirm", "ui_tick", "ui_move"], long_tail, "HUD の尾を 1.5 秒延ばした", "BC")
    for src, as_name, ln in (("masonry-dust-blast", "bridge_land", 1100), ("menu-confirm-spring-detent", "confirm", 170), ("score-relay-objective-secured", "cap_taken", 240),
                             ("mounted-arcade-autocannon-close-dry-report", "shot_defender", 400), ("energy-shield-block", "ult_ready", 520)):
        b = by.get((as_name, "s3")) or by.get((as_name, "s2"))
        if not b:
            continue
        y, fs = raw_as3(src, b["fs"], ln, W.lufs_k(b["y"], b["fs"]))
        items.append(dict(name=as_name, ver="pos", y=y, fs=fs, kind=b["kind"], cls=b["cls"], rate=b["rate"], jitter=b["jitter"], loop=False, positive=src))
    ids = ["S%03d" % x for x in rnd.sample(range(100, 999), len(items))]
    rnd.shuffle(items)
    key = {}
    rows_i, rows_l, rows_t = [], [], []
    cols = None
    for sid, it in zip(ids, items):
        it["id"] = sid
        key[sid] = {"name": it["name"], "ver": it["ver"], "control": it.get("control"), "role": it.get("role"), "positive": it.get("positive")}
        if it["loop"]:
            rows_l.append((sid, it["kind"], loop_numbers(it["y"], it["fs"])))
            continue
        rate = it["rate"] if it["name"] in J2.LINES else None
        d, tr, _f = P2.numbers(it["name"], it["y"], it["fs"], rate, it["jitter"])
        d.update(v3_numbers(it["y"], it["fs"]))
        cols = cols or list(d.keys())
        rows_i.append((sid, it["kind"], it["cls"], d))
        if tr:
            rows_t.append((sid, it["kind"], "%.4g 発/秒" % rate, tr["連射の谷 dB"], tr["連射 − 1 発 LU"]))
        r6 = J3.R6.get(it["name"])
        if r6 is not None:
            rr, gains = (5.0, [20 * math.log10(max(0.05, (60.0 - dd) / 40.0)) for dd in np.random.default_rng(5).uniform(20, 60, 16)]) if r6 == "bridges" else (float(r6), None)
            dep, glu, hk = J3.train_full(it["y"], it["fs"], rr, gains_db=gains)
            rows_t.append((sid, it["kind"], "%.3g 回/秒（全帯の谷）" % rr, dep, glu))
        if it["name"] in ("hit_taken", "hit_dealt"):
            # 🔴 H7 (a) の谷 = 300 Hz より下（基準の定義・判定の道具 judge3.train_pairs と同じ）。第 1 ラウンドの材料は全帯の谷を載せていた（批評役 B が線 14 に当てて読んだ = 材料の誤り）
            rr = 12.5 if it["name"] == "hit_taken" else 16.7
            dep, glu = J3.train_pairs([(it["y"], (0.0, 0.0), [0.0] + [-3.0] * 63)], it["fs"], rr)
            rows_t.append((sid, it["kind"], "上限 %.3g 発/秒（速い連打 −3 dB・300 Hz より下の谷）" % rr, dep, glu))
    rows_i.sort(key=lambda r: ([c[0] for c in CLASS].index(r[2]), r[1], r[0]))
    L = ["# 番号つきの音（一発 %d 個・ループは loops.md）" % len(rows_i), "", "- 同じ「音の種類」の行が 1〜4 つ在る = 作りの違う版。どれがどの版かは書いていない。",
         "- 「段」= ファイルのまま（試合ではこれに音量 0.8 が掛かる）/「形」= 大きさを −20 LUFS(K) に揃えて測った数（dBFS）。数の意味と線 = CRITERIA3.md（v2 = CRITERIA2.md・v1 = CRITERIA1.md）。",
         "- 低音の持続 = 300 Hz より下の 10 ms の RMS が最大 −10 dB の内に居る間（H1）/ 純音の線の高さの変わり = 純音っぽさ ≥ 0.5 の線の頭から尻への高さの変わり（H8・上がりも下がりも）/ 300Hz 下の重心 = 40〜300 Hz の重心（H13）。", ""]
    for g, _ in CLASS:
        rs = [r for r in rows_i if r[2] == g]
        if not rs:
            continue
        L += ["## %s" % g, "", "| 番号 | 音の種類 | " + " | ".join(cols) + " |", "|---|---|" + "---:|" * len(cols)]
        L += ["| %s | %s | %s |" % (sid, kind, " | ".join(P2.fmt(d[c]) for c in cols)) for sid, kind, _g, d in rs]
        L.append("")
    open(os.path.join(pk, "items.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    if rows_l:
        lc = list(rows_l[0][2].keys())
        L = ["# ループ（%d 個）" % len(rows_l), "", "- 数の意味と線 = CRITERIA3.md §5（L1〜L9）。継ぎ目の比 = 尻 → 頭の跳び ÷ 普段の 1 標本の差。400ms の跳び = 2 周つないだ流れの隣の 400 ms の大きさの差の最大。継ぎ目を跨ぐ 400ms の跳び = 尻の 400 ms と頭の 400 ms の大きさの差（L1 の後半 ≤ 2 dB）。", "",
             "| 番号 | 音の種類 | " + " | ".join(lc) + " |", "|---|---|" + "---:|" * len(lc)]
        L += ["| %s | %s | %s |" % (sid, kind, " | ".join("%.2f" % d[c] for c in lc)) for sid, kind, d in sorted(rows_l, key=lambda r: (r[1], r[0]))]
        open(os.path.join(pk, "loops.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    L = ["# 連打・連射（その速さで並べた・高さと音量の揺らしつき）", "", "- 「発/秒」= 300 Hz より下の 10 ms の流れの谷（W8）/「回/秒（全帯の谷）」= 全帯の 10 ms の流れの谷（R6）/「上限 … 300 Hz より下の谷」= 試合で起きうるいちばん速い連打（H7 (a)・速い連打は −3 dB・谷は 300 Hz より下 = H7 の定義）。連射 − 1 発 = 並べた大きさ − 1 発（線 ≤ +3 LU）。H7 (b)（弾と当たりの重ね）= sets.md。", "",
         "| 番号 | 音の種類 | 速さ | 谷 dB | 並べた − 1 発 LU |", "|---|---|---|---:|---:|"]
    L += ["| %s | %s | %s | %.1f | %+.1f |" % r for r in sorted(rows_t, key=lambda r: (r[1], r[0], r[2]))]
    open(os.path.join(pk, "trains.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    lab = {"s2": "P", "s3": "Q"} if rnd.random() < 0.5 else {"s2": "Q", "s3": "P"}
    key["_sets"] = {v: k for k, v in lab.items()}
    L = ["# 組 P と組 Q（一式どうしの比べ・どちらが新しいかは書いていない）", ""]
    for ver, mouth in (("s2", 2), ("s3", 3)):
        rows = set_numbers(set_paths(mouth, S1, S2, S3, set(picked)), S1, S2, S3, mouth)
        L += ["## 組 %s — 音どうしの数" % lab[ver], "", "| 項目 | 数 |", "|---|---|"] + ["| %s | %s |" % r for r in rows] + [""]
    if a.match_log and os.path.isfile(a.match_log):
        evs, endg = X2.load_events(a.match_log)
        m, pick_set = X3.sky_mix()
        add2 = X2.new_events(evs)
        ev2, _, _ = X2.apply_rules(sorted(evs + add2, key=lambda e: e["t"]))
        add3 = X3.new_events3(evs, endg, m, pick_set)
        ev3, _, _ = X2.apply_rules(sorted(evs + add2 + add3, key=lambda e: e["t"]))
        rr = {"s2": X3.analyse3(ev2, endg, X2.Bank(2), m, 2, duck=0.35), "s3": X3.analyse3(ev3, endg, X3.Bank3(pick_set), m, 3, duck=0.35)}
        order = sorted(rr, key=lambda v: lab[v])
        L += ["## 試合 1 本（8 分・同じ出来事の列）を組ごとの音で混ぜ直した（W11・W12・H3・H4）", "", "| 測り | %s |" % " | ".join("組 %s" % lab[v] for v in order), "|---|" + "---:|" * len(order)]
        L.append("| 出来事の数 | %s |" % " | ".join("%d" % rr[v]["events"] for v in order))
        L.append("| 大事な音の窓で K 重みの比 ≥ +3 dB（別の大事な音が重なる窓を除く）| %s |" % " | ".join("%d / %d" % (rr[v]["new_ok"], rr[v]["new_n"]) for v in order))
        L.append("| 同じ窓で 300 Hz より下の比 ≥ 0 dB | %s |" % " | ".join("%d / %d" % (rr[v]["low_ok"], rr[v]["new_n"]) for v in order))
        L.append("| いつもの音だけの低音の溜まり（3 秒の RMS の最大・dBFS）| %s |" % " | ".join("%.1f" % rr[v]["routine_low3_db"] for v in order))
        L.append("| 全体の 300 Hz より下の 50 ms の RMS の 99 パーセンタイル（大事な音の窓の外・dBFS）| %s |" % " | ".join("%.1f" % rr[v]["h3_p99_db"] for v in order))
        L.append("| 混ぜの最大（dBFS・出口の −9 dB の前）| %s |" % " | ".join("%.1f" % rr[v]["mix_peak_db"] for v in order))
        names = sorted(set(k for v in order for k in rr[v]["by_type"]))
        L += ["", "大事な音の種類ごと（通った / 数えた・比の中央）:", "", "| 大事な音 | %s |" % " | ".join("組 %s" % lab[v] for v in order), "|---|" + "---|" * len(order)]
        for nm in names:
            L.append("| %s | %s |" % (nm, " | ".join(("%d / %d・%+.1f dB" % (rr[v]["by_type"][nm]["ok"], rr[v]["by_type"][nm]["n"], rr[v]["by_type"][nm]["median"])) if nm in rr[v]["by_type"] else "—" for v in order)))
        L.append("")
    open(os.path.join(pk, "sets.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    L = ["# 出来事の表（音の種類ごと・鳴らすコードの出来事）", "", "| 音の種類 | 出来事 | 頭 ms | 溜め ms | 連打 回/秒 | 距離 近〜遠 m | 同時の数 | ループ |", "|---|---|---:|---:|---:|---|---:|---|"]
    for n in picked:
        s = S3[n]
        w = s.get("world") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (s.get("label", n), s.get("event", ""), s.get("head_ms", 0), s.get("windup_ms", 0), s.get("rate_hz", "—"),
                                                            ("%s〜%s" % (w.get("near_m"), w.get("far_m"))) if w else "自機", s.get("max_conc", ""), "ループ" if s.get("loop") else ""))
    open(os.path.join(pk, "events.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    open(os.path.join(pk, "CRITERIA3.md"), "w", encoding="utf-8", newline="\n").write(critic_criteria3(open(os.path.join(ROOT, "tools", "look", "beta", "sfx3", "CRITERIA3.md"), encoding="utf-8").read()))
    open(os.path.join(pk, "CRITERIA2.md"), "w", encoding="utf-8", newline="\n").write(P2.critic_criteria2(open(os.path.join(ROOT, "tools", "look", "beta", "sfx2", "CRITERIA2.md"), encoding="utf-8").read()))
    open(os.path.join(pk, "CRITERIA1.md"), "w", encoding="utf-8", newline="\n").write(P2.critic_criteria1(open(os.path.join(ROOT, "tools", "look", "beta", "sfx", "CRITERIA.md"), encoding="utf-8").read()))
    open(os.path.join(pk, "CRITIC_BRIEF.md"), "w", encoding="utf-8", newline="\n").write(P2.critic_brief(open(os.path.join(ROOT, "tools", "look", "beta", "sfx3", "CRITIC_BRIEF3.md"), encoding="utf-8").read()))
    if not a.no_sheets:
        for g, _ in CLASS:
            its = sorted([it for it in items if it["cls"] == g], key=lambda it: (it["kind"], it["id"]))
            for k in range(0, len(its), 12):
                pan = []
                for it in its[k:k + 12]:
                    y = it["y"][: int(3.0 * it["fs"])] if it["loop"] else it["y"]   # 画の窓は 3 秒（第 1 段の画の道具）
                    sub = ("loop  first 3.0 s of %.0f s" % (len(it["y"]) / it["fs"]) if it["loop"] else "%.0f ms  low<300Hz %.1f dBFS" % (1000.0 * len(it["y"]) / it["fs"], W.measure(J2.norm(it["y"], it["fs"]), it["fs"])["low_db"]))
                    pan.append((it["id"], sub, y, it["fs"]))
                P2.sheet(os.path.join(pk, "sheet_%d_%d.png" % ([c[0] for c in CLASS].index(g) + 1, k // 12 + 1)), pan, "")
    os.makedirs(os.path.dirname(os.path.abspath(a.key_out)), exist_ok=True)
    json.dump(key, open(a.key_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import datetime as _dt
    json.dump({"round": a.round, "seed": a.seed, "critic_model": a.critic_model or "（書いていない）", "made": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
               "key_out": "リポジトリの外（ラウンドの採点が全部終わった後に <ラウンド>/key.json へ写してコミット）", "items": len(items),
               "sheet_groups": {str(i + 1): c[0] for i, c in enumerate(CLASS)}},
              open(os.path.join(base, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[SFX3-PACKET] %s: 音 %d（第 3 段 %d・第 2 段の口 %d・陰性対照 %d・陽性対照 %d）→ %s" % (a.round, len(items), sum(1 for i in items if i["ver"] == "s3"), sum(1 for i in items if i["ver"] == "s2"),
                                                                             sum(1 for i in items if i["ver"] == "ctl"), sum(1 for i in items if i["ver"] == "pos"), os.path.relpath(pk, ROOT)))
    return 0


def critic_criteria3(text):
    """CRITERIA3.md の批評役の写し。🔴 線は 1 つも変えない。外す物 = 今の音の数（§2 の「今」の列・§4・§5 の「第 1 段 → 陽性対照」の列・§3 の「今 0.42」）・線の決め方の文・§7〜§9（やり方・合格・違い = CC だけ）"""
    t = text.replace("\r\n", "\n")
    Lx = t.split("\n")
    Lx = [l for l in Lx if not l.startswith("- 線の決め方 = 陽性対照") and not l.startswith("数の元 = 第 2 段の芯の音")]
    Lx = [("「形」= −20 LUFS(K) に揃えた数。" if l.startswith("「形」= −20 LUFS(K) に揃えた数。数の元 = 第 1 段") else l) for l in Lx]
    Lx, _ = P2._drop_col(Lx, "| # | 穴（敵対役）| 測り方 | 合格の線 | 今（第 2 段）|", 5, 4)
    for _k in range(2):
        Lx, _ = P2._drop_col(Lx, "| # | 項目 | 合格の線 | 第 1 段 → 陽性対照 |", 4, 3)
    Lx = [l.replace("H8 の純音 ≤ 0.40 も掛かる（今 0.42 ✗）。", "H8 の純音 ≤ 0.40 も掛かる。") for l in Lx]
    k = next(n for n, l in enumerate(Lx) if l.startswith("## 7. 批評のやり方"))
    out = "\n".join(Lx[:k] + ["（§7 批評のやり方・§8 合格の線・§9 前の版との違い = 進め方の文 = この写しには入れていない。採点の線は §0〜§6 が全部）", ""])
    O = out.split("\n")
    orig = t.split("\n")
    # 線の列が変わっていない事を確かめる（元の表から作った物と写しの表が同じ）
    want = [[c for i, c in enumerate(r) if i != 4] for r in P2._table(orig, "| # | 穴（敵対役）| 測り方 | 合格の線 | 今（第 2 段）|")]
    assert P2._table(O, "| # | 穴（敵対役）| 測り方 | 合格の線 |") == want, "穴の線の表が変わった"
    for bad in ("今（第 2 段）", "第 1 段 → 陽性対照", "今 0.42", "0.9986", "diag3.json の core2）"):
        assert bad not in out, ("写しに残った", bad)
    for must in ("| H1 |", "| H13 |", "| R1 |", "| R10 |", "| L1 |", "| L9 |", "## 3. C9 をスタンビームとドローンへ", "| F4 |"):
        assert must in out, ("写しから消えた", must)
    return out


if __name__ == "__main__":
    sys.exit(main())
