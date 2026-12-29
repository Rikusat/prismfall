# -*- coding: utf-8 -*-
"""xgear_forma_check.py — 形 A（サーバー + クライアント）のランで「サーバーで試合が始まった」を見る（監査 β CC だけ 破-1・2026-11-24）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_forma_check.py <net_run の --out の dir> [--need 構え,破甲,衝撃,制圧,パネル,踏んだ,尾,写した,組,当て直し,灯の組]
     --need = そのランが名乗る場面。クライアントの [CC-X6] の行で、名指した見えの数が 0 なら ❌（行が無い時も ❌）= 「器が足りる」だけでは、1 度も描かれていないランが合格する（docs/56 の類型 D・監査 net_audit_vfxr1_look.md「足す行」4）

🔴 なぜ要るか: 形 A のゲート（gate_p3a.sh forma）の ✅ は net_run の rc = 「2 本が生きて繋がった」だけだった。
   専用サーバーが CC のタイトルへ入って試合が始まらなくても rc は 0 = ✅ になった（docs/56 の類型 D = 空振りの合格・gate_forma_repro_front5 で再現）。
行（全部 ✅ で rc 0）:
  1. サーバーのログに [CC-RULE] 試合を始める が 1 行以上
  2. サーバーのログに「[CC] 起動 → CC のタイトル」が 0 行（専用サーバーは画面の段へ入らない）
  3. サーバーのログに [CC-BOT]（bot が動いた）と [CC-HIT]（弾が当たった）が 1 行以上ずつ（試合の規則が動いた証人。前のよいラン forma_p5t = 52 行・98 行）
  4. クライアントの [CC-FX2]「メッシュの効果 …器 n / 上限（満杯で出せなかった k・うち印 m）」の全部の行の最大で、m = 0（VFX の外しの回・網の監査 N-10 = 上限に届いた時に
     状態の印が欠けると、影分身を出した時に本物だけに印が残りうる）。「うち印」の無い古い行は k を m と読む。数えは世界ごとに 0 へ戻る = 最後の行でなく最大。
     行が無い・置いた延べ 0 = 空振り = ❌。🔴 器が 160 を**越えて**いないラン = 印が飾りの線（160）を越えて置かれていない = 試されていない = 🔸 未測定と書く（❌ にはしない。飾りだけでも 160 ちょうどには届く = 監査 5 巡目）。
     「印は同時に最大 p 個・残した席 k」の在る行は p ≤ k も見る（混み方に頼らずに余りが読める）。「列が一杯で捨てた「状態が替わった瞬間」の飾り」も 0
  5. クライアントの [CC-X5]「器が足りない n」の最大が 0（合格した見えの部品の器 = 足りないと、後から来た機体の霜だけが欠ける）。行が無い = 🔸 未測定
陰性対照 = gate_forma_repro_front5（直す前のビルド）= 1・3 が ❌ / 4 = 上限 160 の時のラン gate_forma_s5c_a2（k = 1310）が ❌ になること。
"""
import io
import os
import re
import sys


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    need = [w for w in (sys.argv[sys.argv.index("--need") + 1].split(",") if "--need" in sys.argv and sys.argv.index("--need") + 1 < len(sys.argv) else []) if w]
    NEED = {"構え": r"構え: 弧 (\d+)", "破甲": r"破甲: 割れ目 (\d+)", "衝撃": r"衝撃: 出た \d+・壁 (\d+)", "制圧": r"制圧 2 倍: 弧 (\d+)", "パネル": r"パネル: 出た \d+・装置 (\d+)", "踏んだ": r"・踏んだ (\d+)", "尾": r"｜ 尾 (\d+)", "写した": r"・写した (\d+)", "組": r"｜ 組で見送り (\d+)", "当て直し": r"見えない当て直し (\d+)", "灯の組": r"灯の組で見送り (\d+)"}
    if any(w not in NEED for w in need) or ("--need" in sys.argv and not need):
        print("[FORMA-CHECK] ❌ --need に使える名前 = %s（今 %s）" % ("・".join(NEED), "・".join(need) or "なし"))
        return 2
    p = os.path.join(d, "server.log")
    if not os.path.exists(p):
        print("[FORMA-CHECK] ❌ サーバーのログが無い: %s" % p)
        return 1
    L = io.open(p, encoding="utf-8", errors="replace").read().splitlines()
    ns = sum(1 for l in L if "[CC-RULE] 試合を始める" in l)
    nt = sum(1 for l in L if "[CC] 起動 → CC のタイトル" in l)
    nb = sum(1 for l in L if "[CC-BOT]" in l)
    nh = sum(1 for l in L if "[CC-HIT]" in l)
    R = [(ns >= 1, "サーバーで試合が始まった（[CC-RULE] 試合を始める）", "%d 行" % ns),
         (nt == 0, "専用サーバーは CC のタイトルへ入らない", "%d 行" % nt),
         (nb >= 1 and nh >= 1, "試合の規則が動いた（[CC-BOT] = bot が動いた・[CC-HIT] = 弾が当たった）", "%d 行・%d 行" % (nb, nh))]
    c = os.path.join(d, "client.log")
    CL = io.open(c, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(c) else []
    M = [m for m in (re.search(r"置いた延べ (\d+)・器 (\d+) / (\d+)（満杯で出せなかった (\d+)(?:・うち印 (\d+))?([^）]*)", l) for l in CL) if m]
    name4 = "クライアントの状態の印が、効果の部品の上限で欠けない（N-10）"
    if M:
        ndraw, npool = max(int(m.group(1)) for m in M), max(int(m.group(2)) for m in M)
        nfull, nmark = max(int(m.group(4)) for m in M), max(int(m.group(5) if m.group(5) is not None else m.group(4)) for m in M)
        K = [k for k in (re.search(r"印は同時に最大 (\d+) 個・残した席 (\d+)", l) for l in CL) if k]   # 新しい行（ビルド c22 から）
        pmax, keep = (max(int(k.group(1)) for k in K), min(int(k.group(2)) for k in K)) if K else (-1, -1)
        DR = [int(k.group(1)) for k in (re.search(r"「状態が替わった瞬間」の飾り (\d+)", l) for l in CL) if k]
        ndrop = max(DR) if DR else 0   # 行の無い前のビルドは「（行が無い）」と書く（数えていない 0 を 0 と書かない = 監査 6 巡目）
        R.append((ndraw > 0 and nmark == 0 and ndrop == 0 and pmax <= keep, name4, "%s置いた延べ %d・部品の最大 %d / %s・出せなかった %d（うち印 %d）・印は同時に最大 %s ・列で捨てた瞬間の飾り %s（行 %d）" % (
            "" if npool > 160 else "🔸 未測定（部品が飾りの線 160 を越えていない）= ", ndraw, npool, M[-1].group(3), nfull, nmark, "%d / 席 %d" % (pmax, keep) if K else "（行が無い = 前のビルド）", str(ndrop) if DR else "（行が無い）", len(M))))
    else:
        R.append((False, name4, "計器の行が無い = 空振り（%s）" % c))
    X = [int(m.group(1)) for m in (re.search(r"\[CC-X5\].*器が足りない (\d+)", l) for l in CL) if m]
    R.append((not X or max(X) == 0, "合格した見えの部品の器が足りる（後から来た機体の霜が欠けない）", "器が足りない 最大 %d（行 %d）" % (max(X), len(X)) if X else "🔸 未測定（[CC-X5] の行が無い）"))
    Y = [int(m.group(1)) for m in (re.search(r"\[CC-X6\].*器が足りない (\d+)", l) for l in CL) if m]   # VFX の本作成・1 回目
    R.append((not Y or max(Y) == 0, "本作成 1 回目の見え（防御崩し・衝撃と制圧 2 倍・加速パネル）の部品の器が足りる", "器が足りない 最大 %d（行 %d）" % (max(Y), len(Y)) if Y else "🔸 未測定（[CC-X6] の行が無い）"))
    X6 = [l for l in CL if "[CC-X6] 本作成 1 回目の見え" in l]
    for w in need:
        v = [int(m.group(1)) for m in (re.search(NEED[w], l) for l in X6) if m]
        R.append((bool(v) and max(v) > 0, "名乗った場面「%s」の新しい見えが、クライアントで描かれた" % w, "最大 %d（行 %d）" % (max(v), len(v)) if v else "計器の行が無い = 空振り"))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("❌" if not ok else "🔸" if got.startswith("🔸") else "✅", name, got))
    ng = sum(1 for r in R if not r[0])
    nu = sum(1 for r in R if r[0] and r[2].startswith("🔸"))
    print("[FORMA-CHECK] %s %d / %d 行%s ｜ %s" % ("✅" if ng == 0 else "❌", len(R) - ng - nu, len(R), "（ほか 未測定 %d）" % nu if nu else "", p))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
