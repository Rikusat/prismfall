# -*- coding: utf-8 -*-
"""C-4H 段 6: 降下の行（cck_fall）の「内部の段差への着地 = ⚪ 保留」の決まりの陰性対照。
合格した本物のログ（⚪ の着地と「内部の床へ戻った」が在る）を 1 か所だけ書き換えて、ゲートが ❌ になることを見せる。
  py -3 -X utf8 tools/look/c4h/c4h6/neg_fall_pend.py <合格したログ> <出力 dir>
変種:
  V0 書き換えない = ✅
  V1 最初の「内部の床へ戻った」を消す = 保留が閉じない = ❌
  V2 最初の「内部の床へ戻った」を「🔴 内部の床へ戻らない」に替える = 閉じ込め = ❌
  V3 最初の「内部の段差から降りる」の落ち始めを「🔴 落とし口の外」に替える = ❌（段差の帯の外から落ちた）
  V4 最初の ⚪ の着地の ⚪ を 🔴 に替える = ❌（内部の床の外）
  V5 最初の「内部の床へ戻った」の機体の名前を別の機体に替える = 対が機体ごと = ❌
  V6 最初の ⚪ の着地の直後でログを切る = ランの終わりの 8 秒の内 = 保留のまま終わった = ✅（不合格にしない・落ちている途中と同じ）
"""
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
pend = [i for i, l in enumerate(L) if "[CC-FALL] 着地 " in l and "⚪" in l]
ret = [i for i, l in enumerate(L) if "[CC-FALL] 内部の床へ戻った" in l]
step = [i for i, l in enumerate(L) if "[CC-FALL] 落ち始め" in l and "内部の段差から降りる" in l]
print("⚪ の着地 %d・内部の床へ戻った %d・内部の段差から降りる %d" % (len(pend), len(ret), len(step)))
assert pend and ret, "⚪ の着地と「内部の床へ戻った」の無いログ = この陰性対照は回せない"


def variant(name, edit, want):
    M = list(L)
    M = edit(M) or M
    p = os.path.join(outdir, "negpend_%s.log" % name)
    io.open(p, "w", encoding="utf-8", newline="").write("".join(M))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", "cck", "--log", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    row = [l for l in (r.stdout or "").splitlines() if "降下は落とし口から" in l]
    v = re.sub(r"\s+", " ", row[0]).strip() if row else "（行が出ない）rc=%d %s" % (r.returncode, (r.stderr or "")[-200:])
    after = v.split("決定論的", 1)[1].strip() if "決定論的" in v else ""
    tok = after.split()[0] if after else "?"
    mark = tok if tok in ("✅", "❌") else ("🔴 未測定" if after.startswith("🔴 未測定") else "?")
    tail = v.split("｜", 1)[1] if "｜" in v else v
    print("%-16s 期待 %-3s → %-3s ｜ %s" % (name, want, mark, tail[-230:]))
    return mark == want


def sub_at(i, a, b):
    def f(M):
        assert a in M[i], (a, M[i][:120])
        M[i] = M[i].replace(a, b, 1)
    return f


def rename_who(i):
    def f(M):
        m = re.search(r"内部の床へ戻った (\S+)", M[i])
        who = m.group(1)
        other = "XGearCCPawn_99" if who != "XGearCCPawn_99" else "XGearCCPawn_98"
        M[i] = M[i].replace("内部の床へ戻った " + who, "内部の床へ戻った " + other, 1)
    return f


res = []
res.append(variant("V0_none", lambda M: None, "✅"))
res.append(variant("V1_drop_return", lambda M: M.__setitem__(ret[0], ""), "❌"))
res.append(variant("V2_return_to_no", sub_at(ret[0], "[CC-FALL] 内部の床へ戻った", "[CC-FALL] 🔴 内部の床へ戻らない"), "❌"))
if step:
    res.append(variant("V3_step_to_out", sub_at(step[0], "内部の段差から降りる（遮蔽の上・結晶の輪の根元）", "🔴 落とし口の外"), "❌"))
else:
    print("V3_step_to_out   （内部の段差から降りる落ち始めが無い = 回さない）")
res.append(variant("V4_pend_to_red", sub_at(pend[0], "⚪", "🔴"), "❌"))
res.append(variant("V5_other_pawn", rename_who(ret[0]), "❌"))
res.append(variant("V6_cut_pending", lambda M: M[:pend[0] + 1], "✅"))
print("陰性対照", "✅ %d / %d が期待どおり" % (sum(res), len(res)) if all(res) else "🔴 期待と違う変種あり（%d / %d）" % (sum(res), len(res)))
