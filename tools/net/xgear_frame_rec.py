#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_frame_rec.py — 🔴 LOAD1（Ric 2026-12-17・docs/78 §5z-48）: フレームの時間の計器（XGearCCFrameRec.cpp・起動の引数 -XGearFrameRec=<ファイル>・製品の版でも動く）の CSV を読む。

  py -3 -X utf8 tools/net/xgear_frame_rec.py <csv> [--gate] [--top N]
出す物:
  ① 印の時刻（世界が始まった gs_beginplay_* ・ HUD の最初の描き hud_first_* ・ 自機を動かせる can_move_*）と、起動から自機を動かせるまでの秒
  ② 100 ms を越えたフレームの一覧（画が出る前 / 出た後）・画が出た後 30 秒のいちばん長いフレーム
  ③ いちばん長いフレームの中身 = 同期の読み込み（L の行）の間の時間を、その読み込みへ割り当てて置き場ごとに足す・ゴミ集め・読み込みの外
  --gate = 画が出た後（hud_first）の最初の 30 秒に 100 ms を越えるフレームが 0（線）で ✅ / ❌。印が無い = 🔴"""
import collections
import io
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def group(pk):
    p = pk.split("/")
    if pk.startswith("/Game/XGear/") and len(p) > 4:
        return "/".join(p[:4]) if p[3] not in ("CC",) else "/".join(p[:5])
    return "/".join(p[:3]) if len(p) > 2 else pk


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    gate = "--gate" in sys.argv
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 8
    F, L, G, M, A = [], [], [], {}, []
    ML = []   # 印の全部（時刻の順）
    kind = "?"
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        c = ln.rstrip("\n").split(",")
        if c[0] == "H":
            kind = c[3] if len(c) > 3 else "?"
        elif c[0] == "F" and len(c) >= 4:
            F.append((int(c[1]), float(c[2]), float(c[3]), int(c[4]) if len(c) > 4 else 0))
        elif c[0] == "L" and len(c) >= 3:
            L.append((float(c[1]), c[2]))
        elif c[0] == "G" and len(c) >= 3:
            G.append((float(c[1]), c[2]))
        elif c[0] == "A":
            A.append(float(c[1]))
        elif c[0] == "M" and len(c) >= 3:
            M.setdefault(c[2], float(c[1]))
            ML.append((float(c[1]), c[2]))
    if len(F) < 10:
        print("[FRAME-REC] 🔴 フレームの行が足りない（%d）: %s" % (len(F), path))
        return 1
    # フレーム k の長さ = F[k+1] の dt（次のフレームの始まりの行に、前のフレームの長さが書いてある）
    frames = [(F[k][1], F[k + 1][2], F[k][0]) for k in range(len(F) - 1)]   # (始まりの秒, 長さ ms, 番号)
    def mk(prefix):
        ks = [k for k in M if k.startswith(prefix)]
        return (ks[0], M[ks[0]]) if ks else (None, None)
    gs, hud, mov = mk("gs_beginplay"), mk("hud_first"), mk("can_move")
    print("[FRAME-REC] %s ｜ 版 = %s ｜ フレーム %d・同期の読み込み %d・非同期の流し切り %d・ゴミ集め %d ｜ 記録 %.1f 秒" % (path, kind, len(frames), len(L), len(A), len(G) // 2, F[-1][1]))
    # 🔴 画が出た = HUD の最初の描きを含むフレームの終わり（そのフレームの絵が画面に出る時）。印の時刻そのものだと、最初の描きのフレームの中の読み込みを「画の後」に数える
    # 入る前の世界（起動のマップ = 1 人）が在る時 = クライアントの世界の印を使う。
    # 🔴 世界を読み込むたびに印は取り直される（map_loaded）= 最後に読み込んだ世界（クライアントの世界）の印を使う。入る直前の世界の HUD が付けた hud_first_client は数えない
    maps = [t for t, n in ML if n == "map_loaded"]
    if "join_travel" in M:
        tj = M["join_travel"]
        after = [t for t in maps if t > tj]
        t_map = after[-1] if after else tj
        for want, slot in (("gs_beginplay_client", "gs"), ("hud_first_client", "hud"), ("can_move_client", "mov")):
            c2 = [t for t, n in ML if n == want and t >= t_map]
            v = (want, c2[0]) if c2 else (None, None)
            if slot == "gs":
                gs = v
            elif slot == "hud":
                hud = v
            else:
                mov = v
    elif "hud_first_client" in M:
        hud = ("hud_first_client", M["hud_first_client"])
        if "can_move_client" in M:
            mov = ("can_move_client", M["can_move_client"])
    rev = hud[1]
    if rev is not None:
        own = [f for f in frames if f[0] <= rev < f[0] + f[1] / 1000.0]
        if own:
            rev = own[0][0] + own[0][1] / 1000.0
    # 🔴 直し 4: 入りの暗い画面が在る時 = 画が出た時 = 暗い画面が明け始めた時（cover_off）。最後に読み込んだ世界の物
    t_last_map = max([t for t in maps if ("join_travel" not in M or t > M["join_travel"])] or [0.0])
    covs = [t for t, n in ML if n == "cover_off" and t >= t_last_map]
    cover = bool(covs)
    if covs:
        rev = covs[0]
    lo = [f for f in frames if f[1] > 100.0]
    print("① 印（プロセスの始まりからの秒）: 世界が始まった %s ｜ HUD の最初の描き %s ｜ 自機を動かせる %s" % tuple(("%.2f 秒（%s）" % (v, k)) if k else "🔴 無い" for k, v in (gs, hud, mov)))
    if rev is not None:
        print("   画が出た時（%s）= %.2f 秒" % ("入りの暗い画面が明け始めた" if cover else "HUD の最初の描きのフレームの終わり", rev))
    print("② 100 ms を越えたフレーム %d 個: %s" % (len(lo), " / ".join("%.0f ms（%.2f 秒%s）" % (d, t, "" if rev is None else ("・画の前" if t < rev - 0.001 else "・画の後 +%.2f" % (t - rev))) for t, d, _n in sorted(lo, key=lambda x: -x[1])[:10])))
    after = [f for f in frames if rev is not None and rev - 0.001 <= f[0] <= rev + 30.0]
    if after:
        mx = max(after, key=lambda x: x[1])
        n100 = sum(1 for f in after if f[1] > 100.0)
        srt = sorted(f[1] for f in after)
        print("   画が出た後 30 秒（%d フレーム）: いちばん長い %.1f ms（画の後 +%.2f 秒）・100 ms を越えた %d 個・中央値 %.1f ms・99%% %.1f ms ｜ 100 ms を越えた分の合計 %.2f 秒" % (len(after), mx[1], mx[0] - rev, n100, srt[len(srt) // 2], srt[int(len(srt) * 0.99)], sum(f[1] for f in after if f[1] > 100.0) / 1000.0))
    # 起動のマップの世界（1 人）が先に在った時 = その世界の窓も出す（製品の版は起動の引数で繋げない = 起動のマップ → -XGearJoin で入る）
    if "hud_first_local" in M and hud[0] != "hud_first_local":
        r0 = M["hud_first_local"]
        own = [f for f in frames if f[0] <= r0 < f[0] + f[1] / 1000.0]
        r0 = (own[0][0] + own[0][1] / 1000.0) if own else r0
        c0 = [t for t, n in ML if n == "cover_off" and t < M.get("join_travel", 1e9)]
        if c0:
            r0 = c0[0]
        end = min(M.get("join_travel", r0 + 30.0), r0 + 30.0)
        loc = [f for f in frames if r0 - 0.001 <= f[0] < end]
        if loc:
            ml = max(loc, key=lambda x: x[1])
            print("   起動のマップの世界（1 人・画が出た %.2f 秒 〜 %s %.2f 秒・%d フレーム）: いちばん長い %.1f ms（画の後 +%.2f 秒）・100 ms を越えた %d 個" % (r0, "入る" if "join_travel" in M else "", end, len(loc), ml[1], ml[0] - r0, sum(1 for f in loc if f[1] > 100.0)))
    pe = [(M.get("preload_early_begin"), M.get("preload_early_end"))]
    if pe[0][0] is not None and pe[0][1] is not None:
        print("   画が出る前の先読み（最初の 1 回）: %.2f 〜 %.2f 秒 = %.0f ms" % (pe[0][0], pe[0][1], (pe[0][1] - pe[0][0]) * 1000.0))
    # ③ いちばん長いフレームの中身
    for t0, d, n in sorted(frames, key=lambda x: -x[1])[:2]:
        t1 = t0 + d / 1000.0
        ev = [(t, p) for t, p in L if t0 <= t < t1]
        gc = sum(b[0] - a[0] for a, b in zip(G[0::2], G[1::2]) if t0 <= a[0] < t1)
        acc, per = collections.Counter(), []
        for k, (t, p) in enumerate(ev):
            nx = ev[k + 1][0] if k + 1 < len(ev) else t1
            acc[group(p)] += nx - t
            per.append((nx - t, p))
        head = (ev[0][0] - t0) if ev else d / 1000.0
        print("③ フレーム %d（%.2f 秒から・長さ %.0f ms）: 同期の読み込み %d 個・最初の読み込みの前 %.2f 秒・ゴミ集め %.2f 秒" % (n, t0, d, len(ev), head, gc))
        if ev:
            print("   置き場ごと（読み込みの始まりから次の読み込みの始まりまで）: " + " / ".join("%s %.2f 秒" % (k, v) for k, v in acc.most_common(top)))
            print("   長い読み込み: " + " / ".join("%s %.2f 秒" % (p.split("/")[-1], v) for v, p in sorted(per, reverse=True)[:top]))
    if gate:
        if rev is None or not after:
            print("[FRAME-REC] 🔴 画が出た印（hud_first）が無い = 確かめていない")
            return 1
        ok = n100 == 0
        print("  %s 画が出た後の最初の 30 秒に 100 ms を越えるフレームが 0 ｜ %d 個・いちばん長い %.1f ms" % ("✅" if ok else "❌", n100, mx[1]))
        print("  %s 自機を動かせる印が在る（場面の証人）｜ %s" % ("✅" if mov[0] else "❌", ("起動から %.2f 秒" % mov[1]) if mov[0] else "無い"))
        return 0 if (ok and mov[0]) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
