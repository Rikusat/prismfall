# -*- coding: utf-8 -*-
"""音の第 3 段の批評のラウンドの表 = 上がり幅を 2 通り + 物差しのぶれを出し、止める判定を出す（基準 v3 §7-5・Ric の判定 ① = 5 回で止める）。

  py -3 -X utf8 tools/audio/xgear_sfx_rounds3.py [--md tools/look/beta/sfx3/rounds.md]
読む物（ラウンドごと = tools/look/beta/sfx3/rN/）: critics_summary.json（by_ver = s3 第 3 段 / s2 第 2 段の口 / pos / ctl）・meta.json・key.json と critic_<役>.md（点の突き合わせ）・
  機械の判定 = そのラウンドの材料の音を読んだ judge3 の json（r1 の材料 = r0/judge3.json・r2 = r1/judge3_after.json …）。
2 通りの上がり幅: 生の平均（第 3 段の音の点）/ 差（第 3 段 − 第 2 段の口の音 = 第 2 段の口の音は毎ラウンド同じ = 物差しの錨）。
物差しのぶれ = 前のラウンドの後に直していない第 3 段の音の点の動き（音は同じ = 点の動きは物差しだけ）。直した音 = 断片の r<N>_fix。
止める: (a) 2 ラウンド続けて両方が横ばい（|動き| < 0.3）/ (b) 割れたらもう 1 ラウンド / (c) ぶれ ≥ 0.3 = 書いて止めて耳で / (d) 第 5 ラウンドで止める。
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(ROOT, "tools", "look", "beta", "sfx3")
FLAT = 0.3
ROW = re.compile(r"^\|\s*(S\d{3})\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|")

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def scores(rn):
    kp = os.path.join(BASE, rn, "key.json")
    if not os.path.isfile(kp):
        return None
    key = json.load(open(kp, encoding="utf-8"))
    per = {}
    for role in "ABC":
        p = os.path.join(BASE, rn, "critic_%s.md" % role)
        if not os.path.isfile(p):
            p = os.path.join(BASE, rn, "out_%s.md" % role)   # 第 3 段の答えの名前（批評役が書いた名前のまま）
        if not os.path.isfile(p):
            return None
        sec = open(p, encoding="utf-8").read().split("## 音ごとの点", 1)[-1].split("\n## ", 1)[0]
        for ln in sec.splitlines():
            m = ROW.match(ln.strip())
            if m and m.group(1) in key and isinstance(key[m.group(1)], dict):
                v = key[m.group(1)]
                if v.get("ver") in ("s2", "s3"):
                    per.setdefault((v["name"], v["ver"]), {})[role] = float(m.group(2))
    return {k: sum(d.values()) / len(d) for k, d in per.items() if len(d) == 3}


def load(rn, prev_rn):
    d = os.path.join(BASE, rn)
    sp, mp = os.path.join(d, "critics_summary.json"), os.path.join(d, "meta.json")
    if not os.path.isfile(sp):
        return None
    S = json.load(open(sp, encoding="utf-8"))
    M = json.load(open(mp, encoding="utf-8")) if os.path.isfile(mp) else {}
    mj = os.path.join(BASE, "r0" if rn == "r1" else prev_rn, "judge3.json" if rn == "r1" else "judge3_after.json")
    mach = int(json.load(open(mj, encoding="utf-8"))["fails"]) if os.path.isfile(mj) else None
    roles = {}
    for r in ("A", "B", "C"):
        v = S.get(r)
        if v:
            bv = v.get("by_ver") or {}
            roles[r] = {"use": bool(v.get("use")), "s3": bv.get("s3"), "s2": bv.get("s2"), "pos": bv.get("pos"), "hit": v.get("hit", []), "n_mine": v.get("n_mine", 0)}
    return {"round": rn, "meta": M, "roles": roles, "machine": mach}


def drift(prev, cur):
    A, B = scores(prev), scores(cur)
    if not A or not B:
        return None
    tag = "%s_fix" % prev
    fixed = set()
    for p in glob.glob(os.path.join(ROOT, "data", "audio", "specs3_parts", "*.json")):
        for s in json.load(open(p, encoding="utf-8"))["sounds"]:
            c = (s.get("cands") or {}).get(s.get("pick") or "", {})
            if s.get(tag) or c.get(tag):   # 🔴 直しの印は音の行か、pick の候補の中（第 1 ラウンドの直しは候補の中に書いた = 前は 64 個とも「直していない」と数えていた）
                fixed.add(s["name"])
    d = [(B[k] - A[k], k[0]) for k in A if k[1] == "s3" and k in B]
    dn = [x for x, n in d if n not in fixed]
    df = [x for x, n in d if n in fixed]
    anc = [B[k] - A[k] for k in A if k[1] == "s2" and k in B]
    m = lambda v: sum(v) / len(v) if v else None  # noqa: E731
    return {"unfixed": m(dn), "n_unfixed": len(dn), "fixed": m(df), "n_fixed": len(df), "anchor": m(anc), "n_anchor": len(anc)}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=os.path.join(BASE, "rounds.md"))
    a = ap.parse_args()
    R, prev_rn = [], None
    for i in range(1, 9):
        rn = "r%d" % i
        x = load(rn, prev_rn)
        if not x:
            break
        R.append(x)
        prev_rn = rn
    if not R:
        print("🔴 集計の済んだラウンドが無い")
        return 1
    f = lambda v: "—" if v is None else "%.2f" % v  # noqa: E731
    sg = lambda v: "—" if v is None else "%+.2f" % v  # noqa: E731
    L = ["# 批評のラウンドの表 — 音の第 3 段", "",
         "- 生の平均 = 第 3 段の音の点（役 3 体の平均）/ 差 = 第 3 段 − 第 2 段の口の音（毎ラウンド同じ音 = 物差しの錨）/ ぶれ = 前の後に直していない第 3 段の音の点の動き（音は同じ）。",
         "- 止める（CRITERIA3 §7-5）: 2 ラウンド続けて両方が横ばい（|動き| < %.1f）/ 割れたらもう 1 ラウンド / ぶれ ≥ %.1f = 書いて止めて耳で / 第 5 ラウンドで止める（Ric の判定 ①）。" % (FLAT, FLAT), "",
         "| ラウンド | 批評役のモデル | 種 | 陰性対照 | 機械の不合格 | 第 3 段 A / B / C → 3 体 | 第 2 段の口 → 3 体 | 差 | 陽性対照 | 生の上がり | 差の上がり | ぶれ（直していない %s）| 直した − 直していない | 横ばい |" % "個",
         "|---|---|---:|---|---:|---|---|---:|---:|---:|---:|---|---:|---|"]
    prev, flat_run, last = None, 0, None
    for x in R:
        M, rl = x["meta"], x["roles"]
        ok = len(rl) == 3 and all(v["use"] for v in rl.values())
        s3, s2, pos = mean([rl[r]["s3"] for r in rl]), mean([rl[r]["s2"] for r in rl]), mean([rl[r]["pos"] for r in rl])
        gap = (s3 - s2) if (s3 is not None and s2 is not None) else None
        d_raw = (s3 - prev["s3"]) if prev and s3 is not None else None
        d_gap = (gap - prev["gap"]) if prev and gap is not None else None
        dr = drift(prev["round"], x["round"]) if prev else None
        flat = None
        if d_raw is not None and d_gap is not None and ok and prev["ok"]:
            flat = abs(d_raw) < FLAT and abs(d_gap) < FLAT
            flat_run = flat_run + 1 if flat else 0
        L.append("| %s | %s | %s | %s | %s | %s → **%s** | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            x["round"], M.get("critic_model", "—"), M.get("seed", "—"),
            "・".join("%s %d/%d%s" % (r, len(rl[r]["hit"]), rl[r]["n_mine"], "" if rl[r]["use"] else "🔴") for r in ("A", "B", "C") if r in rl),
            "—" if x["machine"] is None else x["machine"], " / ".join(f(rl[r]["s3"]) if r in rl else "—" for r in "ABC"), f(s3), f(s2), f(gap), f(pos), sg(d_raw), sg(d_gap),
            "—" if not dr else "%s（%d 個）・錨 %s" % (sg(dr["unfixed"]), dr["n_unfixed"], sg(dr["anchor"])),
            "—" if not dr or dr["fixed"] is None or dr["unfixed"] is None else sg(dr["fixed"] - dr["unfixed"]),
            "—" if flat is None else ("✅ 横ばい" if flat else "✗")))
        last = {"flat": flat, "d_raw": d_raw, "d_gap": d_gap, "drift": dr}
        prev = {"s3": s3, "gap": gap, "ok": ok, "round": x["round"]}
    noise = last["drift"]["unfixed"] if last and last["drift"] and last["drift"]["unfixed"] is not None else None
    anchor = last["drift"]["anchor"] if last and last["drift"] and last["drift"]["anchor"] is not None else None
    if flat_run >= 2:
        verdict = "🔶 止める（2 ラウンド続けて両方が横ばい）→ 敵対役 1 体へ"
    elif (noise is not None and abs(noise) >= FLAT) or (anchor is not None and abs(anchor) >= FLAT):
        verdict = "🔶 止める（物差しのぶれ = 直していない音 %s・錨 %s が線 %.1f より大きい = 上がり幅で決められない）→ 書いて止め、耳で決める・敵対役 1 体へ" % (sg(noise), sg(anchor), FLAT)
    elif len(R) >= 5:
        verdict = "🔶 止める（第 5 ラウンド = Ric の判定 ①）→ 敵対役 1 体へ"
    elif last["flat"] is None:
        verdict = "続ける（前のラウンドが無いか、陰性対照を落とせない役が居る）"
    elif last["flat"]:
        verdict = "続ける（横ばいは 1 ラウンド目）"
    else:
        both = (last["d_raw"] is not None and abs(last["d_raw"]) >= FLAT) and (last["d_gap"] is not None and abs(last["d_gap"]) >= FLAT)
        verdict = "続ける（%s）" % ("2 つとも動いた" if both else "2 つが割れた = もう 1 ラウンド")
    L += ["", "判定: **%s**（続けて横ばい %d ラウンド）" % (verdict, flat_run), ""]
    txt = "\n".join(L) + "\n"
    print(txt)
    open(a.md, "w", encoding="utf-8", newline="\n").write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
