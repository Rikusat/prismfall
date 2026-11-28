# -*- coding: utf-8 -*-
"""音の第 2 段の批評のラウンドの表 = 上がり幅を 2 通りで出し、止める判定を出す（Ric 2026-11-28 の合図）。

  py -3 -X utf8 tools/audio/xgear_sfx_rounds2.py [--md tools/look/beta/sfx2/rounds.md]
読む物（ラウンドごと = tools/look/beta/sfx2/rN/）:
  critics_summary.json（xgear_sfx_critics.py の出力 = 役ごとの by_ver〔s1 = 第 1 段の音・s2 = 第 2 段の音・pos = 陽性対照・ctl = 陰性対照〕・use = 陰性対照を落とせたか）
  meta.json（種・批評役のモデル・写しの手当て）/ 機械の判定 = そのラウンドの材料の音を読んだ judge2・judge1on2 の json（r1 の材料 = r0/・r2 の材料 = r1/*_after.json …）
2 通りの上がり幅（3 体の平均で読む = 第 1 段の作法・役ごとの数も出す）:
  生の平均  = 第 2 段の音の点の平均（役 3 体の平均）の、前のラウンドからの差
  差        = 「第 2 段の音の平均 − 第 1 段の音の平均」の、前のラウンドからの差（第 1 段の 32 個は毎ラウンド同じ音 = 批評役のモデルや写しが替わった分の物差しのずれを打ち消す錨）
止める（CRITERIA2 §4-6 + Ric の合図）: 2 ラウンド続けて「機械の不合格の減り < 2」かつ「生の平均」と「差」の両方が横ばい。
  🔴 横ばい = 上がりも下がりも 0.3 未満と読む（CC の読み = 線の「上がり < 0.3」に、Ric の「横ばい」を足した。0.3 以上 下がった = 横ばいでない = 回し続けて理由を調べる）。
  2 つが割れた（片方だけ横ばい）= もう 1 ラウンド。陰性対照を落とせなかった役が居るラウンドは、その役を起こし直すまで判定に使わない。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(ROOT, "tools", "look", "beta", "sfx2")
FLAT = 0.3

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

# ラウンドの材料の機械の判定（そのラウンドの批評役が読んだ音 = 直す前の版）
MACHINE = {"r1": ("r0/judge2.json", "r0/judge1on2.json"), "r2": ("r1/judge2_after.json", "r1/judge1on2_after.json"),
           "r3": ("r2/judge2_after.json", "r2/judge1on2_after.json"), "r4": ("r3/judge2_after.json", "r3/judge1on2_after.json"),
           "r5": ("r4/judge2_after.json", "r4/judge1on2_after.json")}


def load(rn):
    d = os.path.join(BASE, rn)
    sp, mp = os.path.join(d, "critics_summary.json"), os.path.join(d, "meta.json")
    if not os.path.isfile(sp):
        return None
    S = json.load(open(sp, encoding="utf-8"))
    M = json.load(open(mp, encoding="utf-8")) if os.path.isfile(mp) else {}
    mach = None
    if rn in MACHINE:
        a, b = (os.path.join(BASE, x) for x in MACHINE[rn])
        if os.path.isfile(a) and os.path.isfile(b):
            mach = int(json.load(open(a, encoding="utf-8"))["fails"]) + int(json.load(open(b, encoding="utf-8"))["fails"])
    roles = {}
    for r in ("A", "B", "C"):
        v = S.get(r)
        if not v:
            continue
        bv = v.get("by_ver") or {}
        roles[r] = {"use": bool(v.get("use")), "s2": bv.get("s2"), "s1": bv.get("s1"), "pos": bv.get("pos"), "miss": v.get("miss", []), "fp": v.get("false_pos", []),
                    "hit": v.get("hit", []), "n_mine": v.get("n_mine", len(v.get("hit", [])) + len(v.get("miss", [])))}
    return {"round": rn, "meta": M, "roles": roles, "machine": mach}


def ruler_free(prev, cur):
    """参考（止める決まりには使わない）= 前のラウンドの採点の後に直した音の点の動き − 直していない音（音は同じ = 物差しのぶれ）の点の動き。
    直した音 = 設計の断片の r<N>_fix（第 2 ラウンドの直しから。第 1 ラウンドの直しは札が無い = 出さない）。"""
    import glob
    try:
        import xgear_sfx_drift2 as D
        A, B = D.scores(prev), D.scores(cur)
    except Exception:  # noqa: BLE001
        return None
    tag = "%s_fix" % prev
    fixed = set()
    for p in glob.glob(os.path.join(ROOT, "data", "audio", "specs2_parts", "*.json")):
        fixed |= {s["name"] for s in json.load(open(p, encoding="utf-8"))["sounds"] if s.get(tag)}
    if not fixed:
        return None
    d = [(B[k][0] - A[k][0], k[0]) for k in A if k[1] == "s2" and k in B]
    df = [x for x, n in d if n in fixed]
    dn = [x for x, n in d if n not in fixed]
    if not df or not dn:
        return None
    return sum(df) / len(df) - sum(dn) / len(dn), len(df), sum(dn) / len(dn)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=os.path.join(BASE, "rounds.md"))
    a = ap.parse_args()
    R = [x for x in (load("r%d" % i) for i in range(1, 9)) if x]
    if not R:
        print("🔴 集計の済んだラウンドが無い")
        return 1
    L = ["# 批評のラウンドの表 — 音の第 2 段", "",
         "- 生の平均 = 第 2 段の音の点の平均（役 3 体の平均）/ 差 = 第 2 段の平均 − 第 1 段の平均（第 1 段の 32 個は毎ラウンド同じ音 = 物差しの錨）。点は 1〜10・陰性対照は平均に入れない・陽性対照は別の列。",
         "- 止める = 2 ラウンド続けて「機械の不合格の減り < 2」かつ「生の平均」と「差」の両方が横ばい（🔴 横ばい = 上がりも下がりも %.1f 未満と読む）。割れたら もう 1 ラウンド（Ric 2026-11-28）。" % FLAT, "",
         "| ラウンド | 批評役のモデル | 写し | 種 | 陰性対照 | 機械の不合格 | 生の平均 A / B / C → 3 体 | 第 1 段 A / B / C → 3 体 | 差 → 3 体 | 陽性対照 → 3 体 | 生の上がり | 差の上がり | 横ばい | 参考: 直した − 直していない（物差しのぶれを消した上がり）|",
         "|---|---|---|---:|---|---:|---|---|---|---|---:|---:|---|---|"]
    prev, flat_run, rows = None, 0, []
    for x in R:
        M, rl = x["meta"], x["roles"]
        ok_ctl = all(v["use"] for v in rl.values()) and len(rl) == 3
        s2 = mean([rl[r]["s2"] for r in rl])
        s1 = mean([rl[r]["s1"] for r in rl])
        pos = mean([rl[r]["pos"] for r in rl])
        gap = (s2 - s1) if (s2 is not None and s1 is not None) else None
        d_raw = (s2 - prev["s2"]) if prev and s2 is not None else None
        d_gap = (gap - prev["gap"]) if prev and gap is not None else None
        d_mach = (prev["mach"] - x["machine"]) if prev and prev["mach"] is not None and x["machine"] is not None else None
        flat = None
        if d_raw is not None and d_gap is not None and ok_ctl and prev["ok"]:
            flat = abs(d_raw) < FLAT and abs(d_gap) < FLAT and (d_mach is None or d_mach < 2)
            flat_run = flat_run + 1 if flat else 0
        f = lambda v: "—" if v is None else "%.2f" % v  # noqa: E731
        sg = lambda v: "—" if v is None else "%+.2f" % v  # noqa: E731
        per = lambda k: " / ".join(f(rl[r][k]) if r in rl else "—" for r in ("A", "B", "C"))  # noqa: E731
        gaps = " / ".join(f((rl[r]["s2"] - rl[r]["s1"]) if r in rl and rl[r]["s2"] is not None and rl[r]["s1"] is not None else None) for r in ("A", "B", "C"))
        rf = ruler_free(prev["round"], x["round"]) if prev else None
        rft = "—" if rf is None else "%+.2f（直した %d 個・直していない音の動き %+.2f）" % rf
        L.append("| %s | %s | %s | %s | %s | %s | %s → **%s** | %s → %s | %s → **%s** | %s | %s | %s | %s | %s |" % (
            x["round"], M.get("critic_model", "—"), "手がかり除く" if M.get("sanitized") else "🔴 手がかり在り", M.get("seed", "—"),
            "・".join("%s %d/%d%s" % (r, len(rl[r]["hit"]), rl[r]["n_mine"], "" if rl[r]["use"] else "🔴") for r in ("A", "B", "C") if r in rl),
            "—" if x["machine"] is None else x["machine"], per("s2"), f(s2), per("s1"), f(s1), gaps, f(gap), f(pos), sg(d_raw), sg(d_gap),
            "—" if flat is None else ("✅ 横ばい" if flat else "✗"), rft))
        rows.append({"round": x["round"], "s2": s2, "s1": s1, "gap": gap, "d_raw": d_raw, "d_gap": d_gap, "flat": flat})
        prev = {"s2": s2, "gap": gap, "mach": x["machine"], "ok": ok_ctl, "round": x["round"]}
    last = rows[-1]
    if flat_run >= 2:
        verdict = "🔶 止める（2 ラウンド続けて両方が横ばい）→ 敵対役 1 体へ"
    elif last["flat"] is None:
        verdict = "続ける（前のラウンドが無いか、陰性対照を落とせない役が居る = 横ばいの判定がまだ出せない）"
    elif last["flat"]:
        verdict = "続ける（横ばいは 1 ラウンド目 = もう 1 ラウンドで止まるかを見る）"
    else:
        both = (last["d_raw"] is not None and abs(last["d_raw"]) >= FLAT) and (last["d_gap"] is not None and abs(last["d_gap"]) >= FLAT)
        verdict = "続ける（%s）" % ("2 つとも動いた" if both else "2 つが割れた = もう 1 ラウンド（Ric）")
    L += ["", "判定: **%s**（続けて横ばい %d ラウンド）" % (verdict, flat_run), ""]
    txt = "\n".join(L) + "\n"
    print(txt)
    open(a.md, "w", encoding="utf-8", newline="\n").write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
