# -*- coding: utf-8 -*-
"""C-4H 段 3 を閉じる: 盤面 B 全段 × 3（build 29）= 11 / 11 × 3 の数を文書へ（REPORT の差し込み・docs/84 §8・RUNBOOK・台帳）。
全部の置換が「ちょうど 1 回」当たることを先に確かめ、1 つでも外れたら何も書かない。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
RP = os.path.join(REPO, "REPORT_C4H_3.txt")
D84 = os.path.join(REPO, "docs", "84_CC_Handling_and_Aim.md")
RB = os.path.join(REPO, "RUNBOOK_Ric.md")
LED = os.path.join(REPO, "docs", "59_Candidate_Ledger.md")

EDITS = {
    RP: [
        ("{RUN3_SUMMARY}", "11 / 11 × 3（落とし口の入り方 45 / 45 × 3・build 29）"),
        ("{RUN3_WEDGES}", "3 回（run1 1・run2 2・run3 0）"),
        ("{RUN3_PAIRS}", "・run3 50 / 53"),
        ("{RUN3_ROW}", "11 / 11"),
        ("{RUN3_FPS}", "90"),
    ],
    D84: [
        ("| 盤面 B の全段（1300 秒）run1 = 45 / 45（挟まり 1 回 → 滑らせて着地）| — |",
         "| 盤面 B の全段（1300 秒）× 3 = 45 / 45 × 3（挟まり 3 回 → 3 回とも滑らせて着地）| — |"),
        ("### 8.7 挟まり（盤面 B の全段で毎回 1 本ほど・🔴 段 3 の追い 2026-11-17）",
         "### 8.7 挟まり（盤面 B の全段の 1 本に 0〜2 回・🔴 段 3 の追い 2026-11-17）"),
        ("- **実例 4 回（同じ形）**: build 25 の段 17 だけのラン（h_final・NE#0 内向き 4 m/s）/ build 27 の全段（時間切れの 1 本・試し 16 SE#1 4 m/s）/ build 28 の全段 run1（試し 39 NE#1 5 m/s = 落とし口の入り方 ❌ 44 / 45）/ build 29 の全段 run1（試し 24 NE#0 3 m/s → 滑らせて着地）。build 26 の段 17 だけのラン（h_final2）は 0 回 = その 45 / 45 は「挟まりが出なかった回」だった。",
         "- **実例（同じ形）**: 滑らせる前 = build 25 の段 17 だけのラン（h_final・試し 25 NE#0 内向き 4 m/s）/ build 27 の全段（時間切れの 1 本・試し 16 SE#1 4 m/s）/ build 28 の全段 run1（試し 39 NE#1 5 m/s = 落とし口の入り方 ❌ 44 / 45）。"
         "滑らせた後 = build 29 の全段 × 3 で 3 回（run1 試し 24 NE#0 3 m/s・run2 試し 15 SE#1 3 m/s と試し 39 NE#1 5 m/s・run3 は 0 回）→ 3 回とも滑って着地。build 26 の段 17 だけのラン（h_final2）は 0 回 = その 45 / 45 は「挟まりが出なかった回」だった。"),
        ("→ 着地の 1 秒後に 7.3m 動いた・沈み 17.5cm（普段どおり）→ 試し 24 ✅。",
         "→ 着地の 1 秒後に 7.3m 動いた・沈み 17.5cm（普段どおり）→ 試し 24 ✅。run2 の 2 回も同じ（口の中心まで 0.68m / 1.54m・降下 2.76 秒 / 2.56 秒で着地 → 試し 15・39 ✅）。"),
        ("時間切れの 1 本 40 / 41・build 28 run1 50 / 52・build 29 run1 50 / 53（どれも ✅）。",
         "時間切れの 1 本 40 / 41・build 28 run1 50 / 52・build 29 run1〜3 50 / 53 × 3（どれも ✅）。"),
        ("build 29 run1 は挟まりが滑って着地した = −0 → 50 / 53 = 本物の着地 50 + 重複 3。",
         "build 29 は挟まりが滑って着地した = −0 → 50 / 53 = 本物の着地 50 + 重複 3（3 本とも）。"),
    ],
    RB: [
        ("（盤面 B の全段のランで毎回 1 本ほど）", "（盤面 B の全段のラン 1 本に 0〜2 回）"),
        ("**閉じるときにこちらでやる事**: 盤面 B の全段を 3 本で取り直す（Ric 2026-11-17）・",
         "**閉じるときにこちらでやる事**: ~~盤面 B の全段を 3 本で取り直す（Ric 2026-11-17）~~ ✅ 11 / 11 × 3（build 29・2026-11-17 = REPORT_C4H_3 §6）・"),
    ],
    LED: [
        ("→ 全段 run1 で 1 回起きて解けた（試し 24）。", "→ 全段 × 3 で 3 回起きて 3 回とも解けた（試し 24・15・39 = 39 は build 28 で ❌ だった試し）。"),
    ],
}

out, bad = {}, []
for path, pairs in EDITS.items():
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            bad.append("%s: %d hits for %r" % (os.path.basename(path), n, old[:60]))
            continue
        s = s.replace(old, new)
    out[path] = (s, crlf)
left = [k for k in ("{RUN3_" ,) if k in out[RP][0]]
if left:
    bad.append("REPORT に差し込みの印が残っている")
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
for path, (s, crlf) in out.items():
    with open(path, "wb") as fh:
        fh.write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("wrote", os.path.relpath(path, REPO), "(CRLF)" if crlf else "(LF)")
print("ok")
