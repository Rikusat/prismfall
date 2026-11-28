# -*- coding: utf-8 -*-
"""音の第 2 段の批評の材料（目隠し）を作る = tools/look/beta/sfx2/<ラウンド>/packet/（批評役に渡す物）+ key.json（渡さない）。

  py -3 -X utf8 tools/audio/xgear_sfx_packet2.py --round r1 --seed 1 [--match-log C:/xgear_tools/meas/sfx_m8.log]
中身（CRITERIA2.md §4）:
  番号つきの音 = 第 2 段の音 37（assets/audio/cc/new2）+ 第 1 段の同じ音 32（assets/audio/cc/new）+ 陰性対照 6（軽くした 2・濁らせた 2・クリップ 2）+ 陽性対照 4（Lumina の録音のまま）
  items.md   番号・音の種類（出来事と連射の速さ = 役の名前は出す・版は出さない）・数（段 = ファイルのまま / 形 = −20 LUFS に揃えた）
  trains.md  連射する音の、役の速さで並べた数
  sets.md    組 P・組 Q（第 1 段の一式 / 第 2 段の一式・どちらがどちらかは書かない）の、音どうしの段（W5・W6・W7）と試合の混ぜ直し（W11・W12）
  sheet_*.png 種類ごとの画（波形・スペクトログラム・10 ms の大きさの流れ = 第 1 段の道具の画・番号は items.md と同じ）
  CRITERIA2.md・CRITERIA1.md（第 1 段の守りの基準）・CRITIC_BRIEF.md（手引き）= 🔴 批評役の写し（既定）= 線は全部残し、第 1 段の数の参考の列・やり方の節・敵対役の節を外す（--no-sanitize = 元のまま）
  events.md（出来事の表）/ 鍵 = --key-out（リポジトリの外）・meta.json = 種と批評役のモデル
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
import xgear_sfx_analyze as A1  # noqa: E402
import xgear_sfx_burst2 as B2  # noqa: E402  連射の始めと終わりを重ねた谷（批評 第 3 ラウンドの役 B「材料に無い」）  第 1 段の C2（頭の無音・−6 dB まで）= 批評 第 2 ラウンドの役 B 12 は材料にこの数が無くて別の数（rise）で読んだ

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
    c2 = A1.metrics(y, fs)
    d["頭の無音 ms"] = c2["lead_ms"]     # C2（CRITERIA1）= 最初に −60 dBFS を越えるまで
    d["−6 dB まで ms"] = c2["attack_ms"]  # C2 = そこから最大の −6 dB に届くまで
    d["重心 Hz"] = c2["centroid"]               # C9（CRITERIA1）= 結晶 1.2〜5 kHz・石 ≤ 900 Hz（批評 第 3 ラウンドの役 C「材料に無い」）
    d["最大の後の力 %"] = 100.0 * c2["sustain"]  # C9 の光とエネルギー = 立ち上がり ≥ 15 ms か この数 ≥ 60%（E6）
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
    """種類ごとの画 = 第 1 段の道具の画（xgear_sfx_analyze.sheet = 波形・スペクトログラム・10 ms の大きさの流れ・PIL）。matplotlib はこの PC に無い。"""
    import xgear_sfx_analyze as A
    A.sheet([(y, fs, sid, sub) for sid, sub, y, fs in items], path, cols=3)


def fmt(v):
    return "%d" % v if isinstance(v, (int, np.integer)) else ("%.2f" % v if abs(v) < 10 and not float(v).is_integer() else "%.1f" % v)


def _table(lines, header):
    """header の行から始まる表のセル（区切りの行を含む）を返す。表の終わり = 「|」で始まらない行"""
    i = lines.index(header)
    rows = []
    while i < len(lines) and lines[i].startswith("|"):
        rows.append(lines[i].split("|")[1:-1])
        i += 1
    return rows


def _drop_col(lines, header, ncols, drop):
    """header の表から drop 番目（0 始まり）の列を外した行の list と、外した後に残るべきセル（元の表から作る）を返す"""
    i = lines.index(header)
    out = list(lines[:i])
    want = []
    while i < len(lines) and lines[i].startswith("|"):
        parts = lines[i].split("|")
        assert len(parts) == ncols + 2, ("表の列の数が違う", i, len(parts), lines[i][:80])
        kept = [c for k, c in enumerate(parts[1:-1]) if k != drop]
        want.append(kept)
        out.append("|" + "|".join(kept) + "|")
        i += 1
    return out + lines[i:], want


def critic_criteria2(text):
    """CRITERIA2.md の批評役の写し。🔴 線は 1 つも変えない（§0〜§3 の線の列は残し、外した後に同じかを確かめる）。外す物:
       ① 第 1 段の音の数の参考（W の表の「第 1 段 → 陽性対照」の列・W1 の表の「第 1 段」の列・大きさの段の表の「第 1 段」の列・その前の文）= 版を見分ける手がかり（r1 で批評役 B が組を分けるのに使った）
       ② 線の決め方の文（第 1 段の数の出どころ）③ §4 批評のやり方（対照の作り方・止め方 = CC だけが読む）④ §5 合格の線（全体の止め方 = CC だけ）"""
    t = text.replace("\r\n", "\n")
    L = t.split("\n")
    # ②
    L = [l for l in L if not l.startswith("- 線の決め方 = 陽性対照")]
    # ① の前の文
    L = [l.replace("「形」= −20 LUFS(K) に揃えた数。参考 = 第 1 段の主射撃 → 陽性対照の幅。", "「形」= −20 LUFS(K) に揃えた数。") for l in L]
    L, w1 = _drop_col(L, "| # | 項目 | 測り方 | 合格の線 | 第 1 段 → 陽性対照 |", 5, 4)
    L, w2 = _drop_col(L, "| 音 | low_db ≥ | sub_db ≥ | 第 1 段 |", 4, 3)
    L, w3 = _drop_col(L, "| 音 | 第 1 段 | 第 2 段 |", 3, 1)
    j = L.index("| 音 | 第 2 段 |")
    L[j] = "| 音 | 目標（ファイル・LUFS(K)）|"
    w3[0] = [" 音 ", " 目標（ファイル・LUFS(K)）"]
    # ③ ④ = 「## 4.」から終わりまで
    k = next(n for n, l in enumerate(L) if l.startswith("## 4. 批評のやり方"))
    L = L[:k] + ["（§4 批評のやり方・§5 合格の線 = 進め方の文 = この写しには入れていない。採点の線は §0〜§3 が全部）", ""]
    out = "\n".join(L)
    # 🔴 線が変わっていない事を、書いた写しを読み直して「元の文」と比べて確かめる（残るべき列は元の文から直接作る = 途中の手順の書き換えも捕まえる）
    O = out.split("\n")
    orig = text.replace("\r\n", "\n").split("\n")
    H = [("| # | 項目 | 測り方 | 合格の線 | 第 1 段 → 陽性対照 |", "| # | 項目 | 測り方 | 合格の線 |", 4),
         ("| 音 | low_db ≥ | sub_db ≥ | 第 1 段 |", "| 音 | low_db ≥ | sub_db ≥ |", 3),
         ("| 音 | 第 1 段 | 第 2 段 |", "| 音 | 目標（ファイル・LUFS(K)）|", 1)]
    for ho, hn, drop in H:
        want = [[c for k, c in enumerate(r) if k != drop] for r in _table(orig, ho)]
        if drop == 1:
            want[0] = [" 音 ", " 目標（ファイル・LUFS(K)）"]
        assert _table(O, hn) == want, ("線の表が変わった", hn)
    n_w = sum(1 for r in _table(orig, H[0][0]) if r[0].strip().startswith("W"))
    assert n_w == 12 == sum(1 for r in _table(O, H[0][1]) if r[0].strip().startswith("W")), "W1〜W12 の行の数が違う"

    def _no_tables(lines, headers):
        res, i = [], 0
        while i < len(lines):
            if lines[i] in headers:
                while i < len(lines) and lines[i].startswith("|"):
                    i += 1
                continue
            res.append(lines[i])
            i += 1
        return res
    ko = next(n for n, l in enumerate(orig) if l.startswith("## 4. 批評のやり方"))
    kn = next(n for n, l in enumerate(O) if l.startswith("（§4 批評のやり方"))
    A_ = [l.replace("「形」= −20 LUFS(K) に揃えた数。参考 = 第 1 段の主射撃 → 陽性対照の幅。", "「形」= −20 LUFS(K) に揃えた数。")
          for l in _no_tables(orig[:ko], {h[0] for h in H}) if not l.startswith("- 線の決め方 = 陽性対照")]
    B_ = _no_tables(O[:kn], {h[1] for h in H})
    assert A_ == B_, ("表の外の行が変わった", next((x, y) for x, y in zip(A_ + [""], B_ + [""]) if x != y))
    for bad in ("第 1 段 → 陽性対照", "| 第 1 段 |", "−21.8 / −38.5", "−42.9 / −55.2", "diag/s1_norm", "陰性対照（番号の中に混ぜる）", "3 体の役ごとの平均 ≥ 7.0"):
        assert bad not in out, ("写しに残った", bad)
    for must in ("| `shot_defender` | −13 | −18 |", "| W1 | 低音の量（形）|", "## 3. 第 1 段の基準とぶつかる所（先に書く例外）", "| E8 |"):
        assert must in out, ("写しから消えた", must)
    return out


def critic_criteria1(text):
    """第 1 段の CRITERIA.md の批評役の写し = 頭の注と §1（C1〜C10・C9 の表）だけ。§0 材料（第 1 段の時の材料）・§2 批評のやり方（第 1 段の対照の作り方）・§3 合格の線と同点の決め方 = CC だけ"""
    t = text.replace("\r\n", "\n")
    L = t.split("\n")
    a = next(n for n, l in enumerate(L) if l.startswith("## 0. 材料"))
    b = next(n for n, l in enumerate(L) if l.startswith("## 1. 基準"))
    c = next(n for n, l in enumerate(L) if l.startswith("## 2. 批評のやり方"))
    out = "\n".join(L[:a] + L[b:c] + ["（第 1 段の §0 材料・§2 批評のやり方・§3 合格の線 = この写しには入れていない。線は §1 が全部）", ""])
    for must in ("| C1 | 長さ |", "| C10 |", "### C9 の言葉と数の印"):
        assert must in out, ("写しから消えた", must)
    assert "陰性対照" not in out, "写しに対照の作り方が残った"
    return out


def critic_brief(text):
    """CRITIC_BRIEF.md の批評役の写し = 敵対役の節（「組の新しい方 = 重く作ったはずの方」）を外す。敵対役には元のまま渡す"""
    t = text.replace("\r\n", "\n")
    k = t.index("\n---\n\n## 敵対役")
    out = t[:k].rstrip("\n") + "\n"
    assert "新しい方" not in out and "重く作ったはず" not in out, "写しに版の手がかりが残った"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--key-out", default="", help="🔴 鍵の置き場（リポジトリの外・批評役の作業の場所の外）。空 = <ラウンド>/key.json（第 1 ラウンドまでの作り）")
    ap.add_argument("--critic-model", default="", help="このラウンドを採点する批評役のモデル（meta.json に残す = 報告に書く）")
    ap.add_argument("--no-sanitize", action="store_true", help="基準と手引きを元のまま写す（第 1 ラウンドと同じ = 版の手がかりが残る）")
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
    ctl("shot_assault", light, "軽くした（300 Hz より下を切った）", "AC")
    ctl("hit_dealt", light, "軽くした（300 Hz より下を切った）", "AC")
    ctl("shot_defender", mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "BC")
    ctl("hit_taken", mud, "濁らせた（低い棚 +12 dB・低音の尾 400 ms）", "BC")
    ctl("shot_operator", clip, "クリップさせた", "BC")
    ctl("kill", clip, "クリップさせた", "BC")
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
    # 連射の始めと終わりを重ねた形（UE の鳴らし方どおり）= 唸り・尾の行の番号に付ける（唸り・尾は第 2 段の音だけ = 1 行ずつ）
    BR = B2.run(D2, 0.04)
    sid_of = {it["name"]: it["id"] for it in items if it["ver"] == "s2"}
    L += ["", "## 連射の始めと終わりを重ねた形（UE の鳴らし方どおり・高さと音量の揺らしつき・種 3 つの最小）", "",
          "- 唸り = 1 発目の弾と同じ刻みに鳴り始める（弾は待たせない）→ 唸りが鳴っている間の弾と弾の谷。線は W8 と同じ（6 発/秒より速い = ≥ 14 dB）。",
          "- 尾 = 最後の弾から 1.6 × 間の後に鳴る → 尾の始まりから d 秒で撃ち直した時の谷（試合では撃ち直しの 1 発目で尾を 40 ms で消す）。", "",
          "| 番号 | 音の種類 | 唸りの間の谷 最小 / 中央 dB | 撃ち直しの谷の最小 d = 0.05 / 0.10 / 0.15 秒 dB |", "|---|---|---|---|"]
    for role in ("assault", "support"):
        r = BR[role]
        sp, tl = sid_of.get("shot_spin_" + role), sid_of.get("shot_tail_" + role)
        kd = {it["name"]: it["kind"] for it in items if it["ver"] == "s2"}
        if sp:
            L.append("| %s | %s | %.1f / %.1f | — |" % (sp, kd["shot_spin_" + role], r["start_spin_min"], r["start_spin_med"]))
        if tl:
            L.append("| %s | %s | — | %s |" % (tl, kd["shot_tail_" + role], " / ".join("%.1f" % r["refire_min"][k] for k in ("0.05", "0.1", "0.15"))))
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
        r2 = X.analyse(sorted(evs + X.new_events(evs), key=lambda e: e["t"]), endg, X.Bank(2), duck=0.35)   # 第 2 段の口の下げる量（xgear.CCSfxDuck2）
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
    src2 = os.path.join(ROOT, "tools", "look", "beta", "sfx2", "CRITERIA2.md")
    src1 = os.path.join(ROOT, "tools", "look", "beta", "sfx", "CRITERIA.md")
    srcb = os.path.join(ROOT, "tools", "look", "beta", "sfx2", "CRITIC_BRIEF.md")
    if a.no_sanitize:
        shutil.copyfile(src2, os.path.join(pk, "CRITERIA2.md"))
        shutil.copyfile(src1, os.path.join(pk, "CRITERIA1.md"))
        shutil.copyfile(srcb, os.path.join(pk, "CRITIC_BRIEF.md"))
    else:
        open(os.path.join(pk, "CRITERIA2.md"), "w", encoding="utf-8", newline="\n").write(critic_criteria2(open(src2, encoding="utf-8").read()))
        open(os.path.join(pk, "CRITERIA1.md"), "w", encoding="utf-8", newline="\n").write(critic_criteria1(open(src1, encoding="utf-8").read()))
        open(os.path.join(pk, "CRITIC_BRIEF.md"), "w", encoding="utf-8", newline="\n").write(critic_brief(open(srcb, encoding="utf-8").read()))
    if not a.no_sheets:
        for g, gl in CLASS.items():
            its = sorted([it for it in items if it["group"] == g], key=lambda it: (it["kind"], it["id"]))
            for k in range(0, len(its), 12):
                sheet(os.path.join(pk, "sheet_%s_%d.png" % (g, k // 12 + 1)),
                      [(it["id"], "%.0f ms  low<300Hz %.1f dBFS  rate %s" % (1000.0 * len(it["y"]) / it["fs"], W.measure(J.norm(it["y"], it["fs"]), it["fs"])["low_db"], it["rate"] or "-"), it["y"], it["fs"]) for it in its[k:k + 12]], "")
    kp = a.key_out or os.path.join(base, "key.json")
    if a.key_out:
        assert not os.path.abspath(kp).lower().startswith(os.path.abspath(ROOT).lower()), "🔴 鍵をリポジトリの中に置かない（--key-out はリポジトリの外）"
        os.makedirs(os.path.dirname(kp), exist_ok=True)
        if os.path.exists(os.path.join(base, "key.json")):
            os.remove(os.path.join(base, "key.json"))   # 前の作りの鍵（同じラウンドの名の古い種）を残さない
    json.dump(key, open(kp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import datetime as _dt
    json.dump({"round": a.round, "seed": a.seed, "critic_model": a.critic_model or "（書いていない）", "made": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
               "key_out": "リポジトリの外（ラウンドの採点が全部終わった後に <ラウンド>/key.json へ写してコミット）" if a.key_out else "<ラウンド>/key.json",
               "sanitized": (not a.no_sanitize), "items": len(items),
               "note": "sanitized = 批評役の写しから第 1 段の数の参考の列・やり方の節・敵対役の節を外した（線は §0〜§3 が全部・1 文字も変えていない）"},
              open(os.path.join(base, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[SFX2-PACKET] %s: 音 %d（第 2 段 %d・第 1 段 %d・陰性対照 %d・陽性対照 %d）→ %s" % (a.round, len(items), sum(1 for i in items if i["ver"] == "s2"), sum(1 for i in items if i["ver"] == "s1"),
                                                                           sum(1 for i in items if i["ver"] == "ctl"), sum(1 for i in items if i["ver"] == "pos"), os.path.relpath(pk, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
