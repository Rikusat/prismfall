# -*- coding: utf-8 -*-
"""xgear_forma_check.py — 形 A（サーバー + クライアント）のランで「サーバーで試合が始まった」を見る（監査 β CC だけ 破-1・2026-11-24）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_forma_check.py <net_run の --out の dir>

🔴 なぜ要るか: 形 A のゲート（gate_p3a.sh forma）の ✅ は net_run の rc = 「2 本が生きて繋がった」だけだった。
   専用サーバーが CC のタイトルへ入って試合が始まらなくても rc は 0 = ✅ になった（docs/56 の類型 D = 空振りの合格・gate_forma_repro_front5 で再現）。
行（全部 ✅ で rc 0）:
  1. サーバーのログに [CC-RULE] 試合を始める が 1 行以上
  2. サーバーのログに「[CC] 起動 → CC のタイトル」が 0 行（専用サーバーは画面の段へ入らない）
  3. サーバーのログに [CC-BOT]（bot が動いた）と [CC-HIT]（弾が当たった）が 1 行以上ずつ（試合の規則が動いた証人。前のよいラン forma_p5t = 52 行・98 行）
  4. クライアントの [CC-FX2]「メッシュの効果 …器 n / 上限（満杯で出せなかった k・うち印 m）」の全部の行の最大で、m = 0（VFX の外しの回・網の監査 N-10 = 上限に届いた時に
     状態の印が欠けると、影分身を出した時に本物だけに印が残りうる）。「うち印」の無い古い行は k を m と読む。数えは世界ごとに 0 へ戻る = 最後の行でなく最大。
     行が無い・置いた延べ 0 = 空振り = ❌。器が 160（前の上限）に届いていないラン = 試されていない = 🔸 未測定と書く（❌ にはしない）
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
    M = [m for m in (re.search(r"置いた延べ (\d+)・器 (\d+) / (\d+)（満杯で出せなかった (\d+)(?:・うち印 (\d+))?([^）]*)", l) for l in (io.open(c, encoding="utf-8", errors="replace") if os.path.exists(c) else [])) if m]
    name4 = "クライアントの状態の印が、効果の部品の上限で欠けない（N-10）"
    if M:
        ndraw, npool = max(int(m.group(1)) for m in M), max(int(m.group(2)) for m in M)
        nfull, nmark = max(int(m.group(4)) for m in M), max(int(m.group(5) if m.group(5) is not None else m.group(4)) for m in M)
        R.append((ndraw > 0 and nmark == 0, name4, "%s置いた延べ %d・部品の最大 %d / %s・出せなかった %d（うち印 %d）%s（行 %d）" % (
            "" if npool >= 160 else "🔸 未測定（混み方が前の上限 160 に届いていない）= ", ndraw, npool, M[-1].group(3), nfull, nmark, M[-1].group(6), len(M))))
    else:
        R.append((False, name4, "計器の行が無い = 空振り（%s）" % c))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("❌" if not ok else "🔸" if got.startswith("🔸") else "✅", name, got))
    ng = sum(1 for r in R if not r[0])
    nu = sum(1 for r in R if r[0] and r[2].startswith("🔸"))
    print("[FORMA-CHECK] %s %d / %d 行%s ｜ %s" % ("✅" if ng == 0 else "❌", len(R) - ng - nu, len(R), "（ほか 未測定 %d）" % nu if nu else "", p))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
