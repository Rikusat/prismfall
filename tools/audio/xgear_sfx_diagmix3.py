# -*- coding: utf-8 -*-
"""音の第 3 段 敵対役 3-1・3-3・3-4 の診断（混ぜ直し remix3 と同じ列・同じ混ぜ = 判定の道具は変えない）:
  ① 大事な音の窓（頭 0.5 秒・前触れの着弾前 0.5 秒）ごとに、窓の中の「ほかの音」の力の上位 3 つ（どの音が比を下げたか）
  ② 数えなかった窓（別の大事な音が重なる窓 = W11 の Ric の読み）の数と比
  ③ 可動橋の群れ（橋の知らせ・倒れる・倒れ切る・軋み）と重なった大事な音の窓の比

  py -3 -X utf8 tools/audio/xgear_sfx_diagmix3.py C:/xgear_tools/meas/sfx_m8.log --md <out.md>
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xgear_sfx_remix3 as X3  # noqa: E402
import xgear_sfx_remix2 as R2  # noqa: E402
from xgear_sfx_measure import kweight  # noqa: E402

FS = X3.FS
BRIDGE = ("bridge", "bridge_fall", "bridge_land", "bridge_creak")

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    evs, endg = R2.load_events(a.log)
    m, picked = X3.sky_mix()
    add2 = R2.new_events(evs)
    add3 = X3.new_events3(evs, endg, m, picked)
    ev3, _, _ = R2.apply_rules(sorted(evs + add2 + add3, key=lambda e: e["t"]))
    mix, routine, by_name, contribs, skipped, parts = X3.mixdown3(ev3, endg, X3.Bank3(picked), m, True, bool(m.get("equal_power", True)), duck=0.35)
    n = len(mix)
    # 鳴った音ごとの区間（名前・始め・終わり）= 橋の群れの区間を取るため（parts が無ければ by_name の非ゼロから）
    spans = [(e["name"], s, s + ln) for e, s, ln in contribs]
    # 🔴 by_name は大事な音だけ（いつもの音は routine にまとめて入る）= 名前ごとの中身は parts（名前・始め・波 = 全部の音）から取る
    #    （最初の版は by_name を使い、橋の群れと重なった窓 = 0・窓の中のいつもの音 = 空 と出た = 証人の行 31 個の橋の音で気づいた）
    bridge_on = np.zeros(n, dtype=bool)
    nbr = 0
    for nm, s0, z in parts:
        if nm in BRIDGE:
            bridge_on[s0:min(n, s0 + len(z))] = True
            nbr += 1
    rows = []

    def window(e, w0, w1, label):
        a0 = max(0, w0 - int(0.05 * FS))
        cs = by_name[e["name"]][a0:w1]
        rest = mix[a0:w1] - cs
        sk, rk = kweight(cs, FS)[w0 - a0:], kweight(rest, FS)[w0 - a0:]
        snr = 10 * math.log10(max(float(np.mean(sk ** 2)), 1e-20) / max(float(np.mean(rk ** 2)), 1e-20))
        ls, lr = R2.lowband(cs)[w0 - a0:], R2.lowband(rest)[w0 - a0:]
        snr_low = 10 * math.log10(max(float(np.mean(ls ** 2)), 1e-20) / max(float(np.mean(lr ** 2)), 1e-20))
        other = any(nm != e["name"] and a_ < w1 and b_ > w0 for nm, a_, b_ in spans)
        acc = {}
        for nm, s0, z in parts:
            if s0 >= w1 or s0 + len(z) <= w0 or (nm == e["name"] and s0 == e.get("_s", -1)):
                continue
            a_, b_ = max(w0, s0), min(w1, s0 + len(z))
            seg = z[a_ - s0: b_ - s0]
            if len(seg) > 64:
                acc[nm] = acc.get(nm, 0.0) + float(np.sum(kweight(seg, FS) ** 2))
        tot_rest = float(np.sum(rk ** 2))
        acc["（空と風）"] = max(0.0, tot_rest - sum(acc.values()))
        en = sorted(((v, k) for k, v in acc.items() if v > 0), reverse=True)
        tot = sum(v for v, _ in en)
        top = [(nm, 100 * ev_ / max(tot, 1e-20)) for ev_, nm in en[:3]]
        br = bool(bridge_on[w0:w1].any())
        rows.append({"t": e["t"], "name": label, "snr": snr, "snr_low": snr_low, "other": other, "top": top, "bridge": br})
    for e, s, ln in contribs:
        e["_s"] = s
        window(e, s, min(n, s + int(0.5 * FS)), e["name"])
        if e["name"] == "ray_warn" and ln > int(0.6 * FS):
            w1 = min(n, s + ln)
            window(e, max(s, w1 - int(0.5 * FS)), w1, "ray_warn（着弾の前）")
    L = ["## 混ぜ直しの診断（敵対役 3-1・3-3・3-4・同じ列 = %s）" % os.path.basename(a.log), "",
         "- 証人: 鳴った音 %d 個のうち 橋の群れの音 %d 個（%.0f〜%.0f 秒）・大事な音の窓 %d 個" % (len(parts), nbr, min((s0 / FS for nm, s0, z in parts if nm in BRIDGE), default=0), max((s0 / FS for nm, s0, z in parts if nm in BRIDGE), default=0), len(rows)), ""]
    # ③ 橋の群れ
    br = [r for r in rows if r["bridge"]]
    L += ["### ③ 可動橋の群れ（橋の知らせ・倒れる・倒れ切る・軋み）と重なった大事な音の窓 = %d 個" % len(br), "",
          "| 時刻 秒 | 大事な音 | K 重みの比 dB（線 ≥ +3）| 300 Hz より下の比 dB（線 ≥ 0）| 窓の中のほかの音の上位（K 重みの力の割合）|", "|---:|---|---:|---:|---|"]
    L += ["| %.1f | %s | %+.1f | %+.1f | %s |" % (r["t"], r["name"], r["snr"], r["snr_low"], "・".join("%s %.0f%%" % x for x in r["top"])) for r in br]
    # ② 数えなかった窓
    ex = [r for r in rows if r["other"]]
    L += ["", "### ② 数えなかった窓（別の大事な音が重なる）= %d 個" % len(ex), "",
          "| 時刻 秒 | 大事な音 | K 重みの比 dB | 300 Hz より下の比 dB | 窓の中のほかの音の上位 |", "|---:|---|---:|---:|---|"]
    L += ["| %.1f | %s | %+.1f | %+.1f | %s |" % (r["t"], r["name"], r["snr"], r["snr_low"], "・".join("%s %.0f%%" % x for x in r["top"])) for r in ex]
    # ① 種類ごとに、比を下げた音（窓の上位 1 の名前の数）
    L += ["", "### ① 大事な音の種類ごとの「窓の中でいちばん力のあるほかの音」（数えた窓だけ）", "", "| 大事な音 | 窓 | 比の中央 | いちばん多い上位 1（窓の数）|", "|---|---:|---:|---|"]
    by = {}
    for r in rows:
        if not r["other"]:
            by.setdefault(r["name"], []).append(r)
    for nm, rs in sorted(by.items()):
        cnt = {}
        for r in rs:
            if r["top"]:
                cnt[r["top"][0][0]] = cnt.get(r["top"][0][0], 0) + 1
        topn = sorted(cnt.items(), key=lambda kv: -kv[1])[:3]
        L.append("| %s | %d | %+.1f dB | %s |" % (nm, len(rs), float(np.median([r["snr"] for r in rs])), "・".join("%s %d" % kv for kv in topn)))
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
