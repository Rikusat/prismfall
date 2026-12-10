# -*- coding: utf-8 -*-
"""xgear_role_net_check.py — ロール別の音（docs/78 §5z-26・tune4 の 2 つ目の追記）の網の証拠（形 A = サーバー + 離れたクライアント）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_role_net_check.py <形 A のランの dir>（server.log・client.log）[--build-after "YYYY-MM-DD HH:MM"] [--want misfire|warn|both] [--neg]

網の監査 tune4 round g の N-13（tools/look/cc_final/net_audit_tune4_g.md）の「要る物」+ round h の軽い物（L-h1・L-h2）:
  ① ランのビルドが直しの後 = ログの始まりの時刻 > --build-after（ビルドの DLL の時刻を渡す）
  ② クライアントの「分身を撃った」の音 = サーバーの `[CC-ROLE-NET] <人の機体>` で「知らせた」が増えた行と、壁の時計（行の頭の時刻）で 0.5 秒の内に 1 対 1 の組になる（数だけでなく組 = 1 つ余計に鳴り 1 つ欠けても通らない）（--want misfire）
  ③ クライアントの「ドローンに狙われた本人」の音 ≥ 1 と、30 秒の行の「札に出ないビット 4 だけ N フレーム」N > 0（--want warn）
  ④ サーバーで音の側の行が 0（`[CC-ROLE] t=… 口`・`ロール別の音の資産を読んだ`・`[CC-ROLE-EV]`・`[CC-ROLE-PERF]`）。証人 = 同じ型がクライアントでは 1 行以上当たる（空振りでない）
  ⑤ 証人: クライアントのロール別の音の資産 35 / 35・サーバーで人の機体の知らせた行が 1 行以上（--want misfire）
陰性対照 --neg = クライアントの「分身を撃った」の行を 1 つ消した写しで ② が 🔴 になるか。🔴 数えるのは、元の ② が合格で、消す行が本当に在った時だけ（監査 h 軽-h1 = 空振りの合格を出さない）。
🔴 サーバーの累計（知らせた・間隔の内・見送った）はプロセスの間ずっと・bot の分も入る = 行ごとに「前の行からどの累計が増えたか」で読む。
見通しの無い割れの陰性対照（壁の向こうの分身 = 見送った・音なし）は、人の機体では 1 台のラン（tools/audio/xgear_role_script.py --gate）で取った。
形 A のサーバーでも bot の見送りの行は出る（監査 h 軽-h3）が、bot の分は聞く手元が無い = 音の側の陰性対照にならない。
"""
import argparse
import datetime
import os
import re
import sys

NET = re.compile(r"\[CC-ROLE-NET\] t=[\d.]+ 分身を割った本人 (\S+): (数えた|見送った).*累計 知らせた (\d+)・間隔の内 (\d+)・見えない割れ方で見送った (\d+)")
WALL = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")
SND = re.compile(r"\[CC-ROLE\] t=\d+ 口|ロール別の音の資産を読んだ|\[CC-ROLE-EV\]|\[CC-ROLE-PERF\]|\[CC-ROLE\] 世界の始めに|\[CC-SOUND\] 世界の始めに|\[CC-SOUND-EV\]|\[CC-SOUND-COST\]|\[CC-AMB\] コアの中の空気|\[CC-REP\]|\[CC-REP-EV\]|\[CC-REP-MODE\]")   # 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）の行もサーバーで 0 / 監査 j L-j2: 世界の始めの証人の行 2 つ（監査 i L-i1・j L-j3）/ 監査 k L-k6: 音の出来事の行（下げた・戻した を含む）


def read(p):
    return open(p, encoding="utf-8", errors="replace").read().splitlines()


def wall(l):
    m = WALL.search(l)
    if not m:
        return None
    y, mo, d, hh, mm, ss, ms = (int(x) for x in m.groups())
    return datetime.datetime(y, mo, d, hh, mm, ss, ms * 1000)


def log_start(lines):
    for l in lines[:5]:
        m = re.search(r"Log file open, (\d\d)/(\d\d)/(\d\d) (\d\d):(\d\d):(\d\d)", l)
        if m:
            mo, d, y, hh, mm, ss = (int(x) for x in m.groups())
            return datetime.datetime(2000 + y, mo, d, hh, mm, ss)
    return None


def is_mis(l):
    return "[CC-ROLE-EV]" in l and "一発" in l and "分身を撃った" in l


def check(srv, cli, a, drop_one=False):
    rows = []
    dropped = 0

    def row(ok, what, key=""):
        rows.append((ok, what, key))

    if drop_one:
        idx = [i for i, l in enumerate(cli) if is_mis(l)]
        if idx:
            cli = cli[:idx[0]] + cli[idx[0] + 1:]
            dropped = 1
    if a.build_after:
        st = log_start(srv)
        ba = datetime.datetime.strptime(a.build_after, "%Y-%m-%d %H:%M")
        row(st is not None and st > ba, "① ランの始まり %s > ビルド %s" % (st, ba))
    human = None
    for l in srv:
        m = re.search(r"\[CC-NET\] 入ってきた持ち主の機体を置いた (XGearCCPawn_\d+)", l)
        if m:
            human = m.group(1)
    row(human is not None, "人の機体（サーバーの名）= %s" % human)
    told_t, cdn, skip = [], 0, 0
    prev = None
    for l in srv:
        m = NET.search(l)
        if not m:
            continue
        who, n_told, n_cd, n_skip = m.group(1), int(m.group(3)), int(m.group(4)), int(m.group(5))
        if prev is None:
            d = (1 if m.group(2) == "数えた" and n_told >= 1 and n_cd == 0 else 0, 0, 1 if m.group(2) == "見送った" else 0)
        else:
            d = (n_told - prev[0], n_cd - prev[1], n_skip - prev[2])
        prev = (n_told, n_cd, n_skip)
        if who == human:
            if d[0] > 0:
                told_t.append(wall(l))
            cdn += 1 if d[1] > 0 else 0
            skip += 1 if d[2] > 0 else 0
    mis_t = [wall(l) for l in cli if is_mis(l)]
    warn = [l for l in cli if "[CC-ROLE-EV]" in l and "一発" in l and "狙われた本人" in l]
    bit4 = 0
    for l in cli:
        m = re.search(r"札に出ないビット 4 だけ (\d+) フレーム", l)
        if m:
            bit4 = max(bit4, int(m.group(1)))
    # 🔴 tune5: 前の線は「35 / 35」（右クリックの 9 本を足す前の数）の固定の字 = tune4 の 3 つ目の追記から 44 / 44 で 🔴 のままだった → 読んだ数 = 在るはずの数（欠け 0）・在るはずの数 ≥ 35（前の証拠 fa_role_mis・fa_role_warn2 のビルドは 35）
    ld = [re.search(r"ロール別の音の資産を読んだ: (\d+) / (\d+)", l) for l in cli]
    ld = [(int(m.group(1)), int(m.group(2))) for m in ld if m]
    row(bool(ld) and all(x == y and y >= 35 for x, y in ld), "⑤ クライアントのロール別の音の資産 %s（読んだ = 在るはずの数 = 欠け 0・前の証拠のビルドは 35・右クリックの追記の後は 44）" % (" / ".join("%d / %d" % p for p in ld[:3]) if ld else "行なし"))
    if a.want in ("misfire", "both"):
        row(len(told_t) >= 1, "⑤ サーバーで人の機体の「知らせた」%d・間隔の内 %d・見送った %d" % (len(told_t), cdn, skip))
        # 壁の時計で組にする（サーバーの知らせた時刻 → 0.5 秒の内のクライアントの音・1 対 1）
        used = [False] * len(mis_t)
        pairs, lags = 0, []
        for ts in told_t:
            if ts is None:
                continue
            for j, tc in enumerate(mis_t):
                if used[j] or tc is None:
                    continue
                dt = (tc - ts).total_seconds()
                if 0.0 <= dt <= 0.5:
                    used[j] = True
                    pairs += 1
                    lags.append(int(dt * 1000))
                    break
        ok2 = len(told_t) >= 1 and pairs == len(told_t) == len(mis_t)
        row(ok2, "② クライアントの「分身を撃った」の音 %d・サーバーが知らせた %d・壁の時計 0.5 秒の内の組 %d（遅れ %s ms）" % (len(mis_t), len(told_t), pairs, lags), "2")
    if a.want in ("warn", "both"):
        row(len(warn) >= 1, "③ クライアントの「ドローンに狙われた本人」の音 %d 回" % len(warn))
        row(bit4 > 0, "③ 札に出ないビット 4 だけのフレーム %d" % bit4)
    snd = [l for l in srv if SND.search(l)]
    wit = [l for l in cli if SND.search(l)]
    row(len(snd) == 0 and len(wit) >= 1, "④ サーバーの音の側の行 %d（0 であるべき）・同じ型のクライアントの行 %d（証人 = 1 以上）" % (len(snd), len(wit)))
    return rows, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--build-after", default="")
    ap.add_argument("--want", default="both", choices=["misfire", "warn", "both"])
    ap.add_argument("--neg", action="store_true")
    a = ap.parse_args()
    srv = read(os.path.join(a.dir, "server.log"))
    cli = read(os.path.join(a.dir, "client.log"))
    rows, _d = check(srv, cli, a)
    bad = 0
    for ok, what, _k in rows:
        print("  %s %s" % ("✅" if ok else "🔴", what))
        bad += 0 if ok else 1
    print("[ROLE-NET] %s %d / %d" % ("✅" if bad == 0 else "🔴", len(rows) - bad, len(rows)))
    rc = 0 if bad == 0 else 1
    if a.neg and a.want in ("misfire", "both"):
        base_ok = any(ok for ok, _w, k in rows if k == "2")
        nrows, dropped = check(srv, cli, a, drop_one=True)
        fell = any((not ok) for ok, _w, k in nrows if k == "2")
        hit = base_ok and dropped == 1 and fell
        why = ("元の ② が合格・1 行消した・写しで ② が 🔴 = 数えを本当に比べている" if hit else
               "🔴 空振り（元の ② %s・消した行 %d・写しの ② %s）= 道具を信じない" % ("合格" if base_ok else "不合格", dropped, "🔴" if fell else "合格"))
        print("[ROLE-NET] 陰性対照（クライアントの「分身を撃った」を 1 行消した写し）: %s %s" % ("✅" if hit else "🔴", why))
        rc = rc or (0 if hit else 1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
