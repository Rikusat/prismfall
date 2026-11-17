# -*- coding: utf-8 -*-
"""C-4H 段 4（Ric 2026-11-17 の判定 5）: 降下の行（cck_fall）の「対」の検査の陰性対照 = 合格した本物のログを書き換えて ❌ になることを見せる。
args: 合格したログ（落ち始め = 着地・重複 0）・出力 dir
書き換えは 1 か所だけ（他の行は同じ）。"""
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
L = io.open(src, encoding="utf-8", errors="replace").read().splitlines(keepends=True)
lands = [i for i, l in enumerate(L) if "[CC-FALL] 着地 " in l]
starts = [i for i, l in enumerate(L) if "[CC-FALL] 落ち始め" in l]
assert lands and starts and len(lands) == len(starts), "合格したログではない（落ち始めと着地の数が違う）"
mid = lands[len(lands) // 2]
last_s, last_l = starts[-1], lands[-1]


def variant(name, edit, want):
    M = list(L)
    M = edit(M) or M
    p = os.path.join(outdir, "negfall_%s.log" % name)
    io.open(p, "w", encoding="utf-8", newline="").write("".join(M))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", "cck", "--log", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    row = [l for l in (r.stdout or "").splitlines() if "降下は落とし口から" in l]
    v = re.sub(r"\s+", " ", row[0]).strip() if row else "（行が出ない）rc=%d %s" % (r.returncode, (r.stderr or "")[-200:])
    after = v.split("決定論的", 1)[1].strip() if "決定論的" in v else ""
    tok = after.split()[0] if after else "?"
    mark = tok if tok in ("✅", "❌") else ("🔴 未測定" if after.startswith("🔴 未測定") else "?")
    tail = v.split("｜", 1)[1] if "｜" in v else v
    print("%-14s 期待 %-3s → %-3s ｜ %s" % (name, want, mark, tail[:200]))
    return mark == want


res = []
res.append(variant("V0_none", lambda M: None, "✅"))
res.append(variant("V1_drop_land", lambda M: M.__setitem__(mid, ""), "❌"))
res.append(variant("V2_dup_land", lambda M: M.insert(mid + 1, M[mid]), "❌"))
res.append(variant("V3_drop_last_land", lambda M: M.__setitem__(last_l, ""), "❌"))
# 最後の落ち始めの直後でログを切る = 落ちている途中でランが終わった（不合格にしない）。終わりの時刻 = 最後の落ち始めの行
res.append(variant("V4_cut_inflight", lambda M: M[:last_s + 1], "✅"))
print("落とした着地 = 行 %d・最後の落ち始め = 行 %d・最後の着地 = 行 %d" % (mid + 1, last_s + 1, last_l + 1))
print("陰性対照", "✅ %d / %d が期待どおり" % (sum(res), len(res)) if all(res) else "🔴 期待と違う変種あり（%d / %d）" % (sum(res), len(res)))
