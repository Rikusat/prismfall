# -*- coding: utf-8 -*-
"""第 2 段の音を、第 1 段の守りの基準（tools/look/beta/sfx/CRITERIA.md の C1〜C5・C8・C9・C10）で読む。
   測りと線 = 第 1 段の道具（xgear_sfx_analyze.py の metrics・judge・mel_profile・env600）をそのまま呼ぶ。🔴 線は変えない。
   第 2 段の例外（CRITERIA2.md §3 = 作る前に書いた物）だけを当てる:
     E1（C1 の長さ）: 遅い主射撃（ディフェンダー・オペレーター・ジャマー・分身の弾）≤ 420 ms / 連射する主射撃（アサルト・サポート）≤ 200 ms /
                     hit_dealt・hit_surface ≤ 240 ms / hit_taken ≤ 300 ms / 撃破（kill）≤ 550 ms。下の端は第 1 段のまま
     E2（C3 の目標）: 第 2 段の設計の target_lufs
     E4（C10 の長さ）: 遅い主射撃は お手本の 3.0 倍（420 ms）まで。山の位置の線は残す
     E5（C2）: 溜めの唸り（shot_spin_*）は「溜めのある音」の枝で読む（設計の windup_ms = 音の長さ・山か終わりが ± 50 ms）= 立ち上がり ≤ 30 ms の線は当てない。頭の無音 ≤ 5 ms は残す
   第 2 段で初めて鳴る音: 面の着弾 = 着弾の組（お手本 = hit）/ 溜めの唸り・放電の尾 = C1・C10 の対象外（出来事の表に長さを書いた・W4 が尾を縛る）。C2 の頭の無音・C3・C4・C5 は当てる。
   C6（連打）= W8 が同じ測りで見る（judge2）/ C7 = remix2（W11）。

  py -3 -X utf8 tools/audio/xgear_sfx_judge1on2.py [--dir assets/audio/cc/new2] [--md out.md] [--json out.json]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_analyze as A  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SPECS2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
E1_MAX = {"shot_defender": 420, "shot_operator": 420, "shot_jammer": 420, "decoy_shot": 420, "shot_assault": 200, "shot_support": 200,
          "hit_dealt": 240, "hit_surface": 240, "hit_taken": 300, "kill": 550}
E4_SLOW = {"shot_defender", "shot_operator", "shot_jammer", "decoy_shot"}
NEW_NOLEN = {"shot_spin_assault", "shot_spin_support", "shot_tail_assault", "shot_tail_support"}
SETS = dict(A.SETS)
SETS["着弾 2"] = ["hit_dealt", "hit_surface"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(ROOT, "assets", "audio", "cc", "new2"))
    ap.add_argument("--specs", default=SPECS2)
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    D = json.load(open(a.specs, encoding="utf-8"))
    RL, RLmap = A.load_reflook()
    RLmap = dict(RLmap)
    RLmap["hit_surface"] = "hit"
    rows, Y, nf, exc = [], {}, 0, []
    for s in D["sounds"]:
        n = s["name"]
        y, fs = A.load(os.path.join(a.dir, n + ".wav"))
        Y[n] = (y, fs)
        m = A.metrics(y, fs)
        look = RL["looks"].get(RLmap.get(n)) if n not in NEW_NOLEN else None
        s1 = dict(s)
        s1.setdefault("cat", 0)
        F = A.judge(n, s1, m, look)
        # 例外
        if n in E1_MAX:
            lo = A.CLASS_RANGE[A.c1_class(s1)][0] * 0.9 if n not in ("kill",) else 0
            keep = []
            for r in F["C1"]:
                if r.startswith("長さ") and lo <= m["audible_ms"] <= E1_MAX[n]:
                    exc.append((n, "E1", "長さ %.0f ms（第 1 段の目安の外・E1 の ≤ %d の内）" % (m["audible_ms"], E1_MAX[n])))
                else:
                    keep.append(r)
            F["C1"] = keep
        if n in NEW_NOLEN:
            if F["C1"]:
                exc.append((n, "新しい音", "C1 の長さの組に無い（%.0f ms・W4 が尾を縛る）" % m["audible_ms"]))
            F["C1"] = [r for r in F["C1"] if not r.startswith("長さ")]
        if n in E4_SLOW and look:
            keep = []
            for r in F["C10"]:
                if r.startswith("長さ") and m["audible_ms"] <= 3.0 * look["total_ms"] and m["audible_ms"] >= 0.6 * look["total_ms"]:
                    exc.append((n, "E4", "長さ %.0f ms = お手本 %d ms の %.2f 倍（E4 の ≤ 3.0 倍の内）" % (m["audible_ms"], look["total_ms"], m["audible_ms"] / look["total_ms"])))
                else:
                    keep.append(r)
            F["C10"] = keep
        bad = [(k, r) for k, v in F.items() for r in v]
        nf += len(bad)
        rows.append((n, m, bad))
    MP = {n: A.mel_profile(*Y[n]) for n in Y}
    EV = {n: A.env600(*Y[n]) for n in Y}
    c8, near = [], []
    for sname, names in SETS.items():
        ns = [x for x in names if x in Y]
        for i in range(len(ns)):
            for j in range(i + 1, len(ns)):
                x, z = ns[i], ns[j]
                rs = float(np.corrcoef(MP[x], MP[z])[0, 1])
                re_ = float(np.corrcoef(EV[x], EV[z])[0, 1])
                dx, dz = len(Y[x][0]) / Y[x][1], len(Y[z][0]) / Y[z][1]
                dr = max(dx, dz) / max(1e-6, min(dx, dz))
                bad = rs >= 0.95 and re_ >= 0.90 and dr <= 1.25 and frozenset((x, z)) not in A.FAMILY
                near.append((sname, x, z, rs, re_, dr, bad))
                if bad:
                    c8.append((sname, x, z, rs, re_, dr))
    nf += len(c8)
    L = ["## 第 2 段の音を第 1 段の守りの基準で読む（C1〜C5・C8・C9・C10・例外 E1・E2・E4 つき）", "", "不合格 **%d**（音ごと %d + C8 の近すぎる組 %d）・例外で通した %d 行" % (nf, nf - len(c8), len(c8), len(exc)), "",
         "| 音 | 不合格 | 落ちた項目 |", "|---|---:|---|"]
    for n, m, bad in rows:
        L.append("| `%s` | %d | %s |" % (n, len(bad), " ／ ".join("%s: %s" % b for b in bad) or "—"))
    L += ["", "C8（近すぎる組 = r_spec ≥ 0.95 かつ r_env ≥ 0.90 かつ 長さの比 ≤ 1.25）: %d 組。近い順の上位:" % len(c8), ""]
    for sname, x, z, rs, re_, dr, bad in sorted(near, key=lambda t: -(min(t[3] / 0.95, t[4] / 0.90)))[:10]:
        L.append("- %s: `%s` ↔ `%s` r_spec %.3f・r_env %.3f・長さの比 %.2f%s" % (sname, x, z, rs, re_, dr, " 🔴" if bad else ""))
    L += ["", "例外で通した行（CRITERIA2 §3 = 作る前に書いた物）:", ""] + ["- `%s` %s: %s" % e for e in exc]
    imp = set(D.get("important") or A.IMPORTANT)   # 群の断片（important が無い）でも動く = 第 1 段の設計の一覧
    lv = {s["name"]: float(s["target_lufs"]) for s in D["sounds"]}
    grp = {s["name"]: s.get("group") for s in D["sounds"]}
    routine = [n for n in lv if n not in imp and n not in A.ULT and (grp[n] in ("shot", "skill", "alt") or n in ("hit_dealt", "hit_surface"))]   # C7 ① = 発砲・当てた・技（撃破の知らせは第 1 段でも数えていない）
    c7 = min(lv[n] for n in lv if n in imp) - max(lv[n] for n in routine)
    L += ["", "C7 ①（大事な音はいつもの音より +3 LU 以上・目標の段）: 大事な音の最小 %.1f − いつもの音の最大 %.1f = %+.1f LU %s" % (
        min(lv[n] for n in lv if n in imp), max(lv[n] for n in routine), c7, "✅" if c7 >= 3.0 else "❌")]
    if c7 < 3.0:
        nf += 1
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        json.dump({"fails": nf, "rows": [{"name": n, "bad": bad, "m": {k: v for k, v in m.items() if isinstance(v, (int, float))}} for n, m, bad in rows], "c8": c8, "exceptions": exc},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if nf == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
