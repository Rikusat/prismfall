# -*- coding: utf-8 -*-
"""段 4（Ric 2026-11-17）: 落とし口の入り方の行の陰性対照 = 合格した本物のログを書き換えて ❌ になることを見せる。
args: 合格したログ（[CC-HATCH-RIG] 判定 ✅ 45 / 45）・出力 dir
各変種でゲート表（--mode cck）を回し、行「落とし口の入り方」の判定と理由を並べる。書き換えは行の中の 1 か所だけ（他の行は同じ）。"""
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

summ = [i for i, l in enumerate(L) if "[CC-HATCH-RIG] 判定 " in l]
trial = [i for i, l in enumerate(L) if re.search(r"\[CC-HATCH-RIG\] ✅ 試し \d+/45", l)]
assert summ and trial, "合格したログではない（判定 / 試しの行が無い）"
s_i = summ[-1]
assert "判定 ✅ 落とし口の入り方 45 / 45 試し（未測定 0" in L[s_i], L[s_i][:120]
t_i = trial[len(trial) // 2]   # 真ん中の試しを 1 本だけ落とす
code = re.search(r"（(\w+)）", L[t_i]).group(1)


def variant(name, edit, note):
    M = list(L)
    edit(M)
    p = os.path.join(outdir, "neg_%s.log" % name)
    io.open(p, "w", encoding="utf-8", newline="").write("".join(M))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", "cck", "--log", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    row = [l for l in (r.stdout or "").splitlines() if "落とし口の入り方" in l]
    v = re.sub(r"\s+", " ", row[0]).strip() if row else "（行が出ない）rc=%d %s" % (r.returncode, (r.stderr or "")[-200:])
    after = v.split("決定論的", 1)[1].strip() if "決定論的" in v else ""
    tok = after.split()[0] if after else "?"
    mark = "✅" if tok == "✅" else ("❌" if tok == "❌" else ("🔴 未測定" if after.startswith("🔴 未測定") else "?"))
    print("%-10s 期待 %-8s → %-8s ｜ %s" % (name, note, mark, v[:230]))
    return mark


res = {}
res["V0_none"] = variant("V0_none", lambda M: None, "✅（陽性）")
res["V1_trial"] = variant("V1_trial", lambda M: M.__setitem__(t_i, M[t_i].replace("✅ 試し", "🔴 試し", 1).replace("着地した", "🔴 7 秒で着地も縁へ戻りもしない = 引っ掛かった", 1)), "❌")
res["V2_summary"] = variant("V2_summary", lambda M: M.__setitem__(s_i, M[s_i].replace("判定 ✅ 落とし口の入り方 45 / 45", "判定 🔴 落とし口の入り方 44 / 45", 1)), "❌")


def drop_code(M):
    for i in [i for i, l in enumerate(M) if re.search(r"\[CC-HATCH-RIG\] (✅|🔴|⚪) 試し", l) and ("（%s）" % code) in l]:
        M[i] = ""


res["V3_witness"] = variant("V3_witness", drop_code, "❌")
res["V4_unmeasured"] = variant("V4_unmeasured", lambda M: M.__setitem__(s_i, M[s_i].replace("（未測定 0", "（未測定 1", 1)), "❌")
res["V5_nosummary"] = variant("V5_nosummary", lambda M: M.__setitem__(s_i, ""), "未測定")
print("落とした試し = 行 %d（%s）・判定の行 = 行 %d" % (t_i + 1, code, s_i + 1))
ok = (res["V0_none"] == "✅" and res["V1_trial"] == "❌" and res["V2_summary"] == "❌" and res["V3_witness"] == "❌"
      and res["V4_unmeasured"] == "❌" and res["V5_nosummary"] == "🔴 未測定")
print("陰性対照", "✅ 6 / 6 が期待どおり" if ok else "🔴 期待と違う変種あり")
