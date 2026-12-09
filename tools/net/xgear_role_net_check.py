# -*- coding: utf-8 -*-
"""xgear_role_net_check.py — ロール別の音（docs/78 §5z-26・tune4 の 2 つ目の追記）の網の証拠（形 A = サーバー + 離れたクライアント）。UE なし・数秒。

  py -3 -X utf8 tools/net/xgear_role_net_check.py <形 A のランの dir>（server.log・client.log）[--build-after "YYYY-MM-DD HH:MM"] [--want misfire|warn|both] [--neg]

網の監査 tune4 round g の N-13（tools/look/cc_final/net_audit_tune4_g.md）の「要る物」:
  ① ランのビルドが直しの後 = ログの始まりの時刻 > --build-after（ビルドの DLL の時刻を渡す）
  ② クライアントの「分身を撃った」の音の数 = サーバーの `[CC-ROLE-NET] <人の機体>` で「知らせた」が増えた行の数（間隔の内・見送ったは除く）（--want misfire）
  ③ クライアントの「ドローンに狙われた本人」の音 ≥ 1 と、30 秒の行の「札に出ないビット 4 だけ N フレーム」N > 0（--want warn）
  ④ サーバーで音の側の行が 0（`[CC-ROLE] t=… 口`・`ロール別の音の資産を読んだ`・`[CC-ROLE-EV]`・`[CC-ROLE-PERF]`）
  ⑤ 証人: クライアントのロール別の音の資産 35 / 35・サーバーで人の機体の知らせた行が 1 行以上（--want misfire）
陰性対照 --neg = クライアントの「分身を撃った」の行を 1 つ消した写しで ② が 🔴 になるか（道具が数えを本当に比べているか）。
🔴 サーバーの累計（知らせた・間隔の内・見送った）はプロセスの間ずっと・bot の分も入る = 行ごとに「前の行からどの累計が増えたか」で読む。
見通しの無い割れの陰性対照（壁の向こうの分身 = 見送った・音なし）は 1 台のラン（tools/audio/xgear_role_script.py --gate）で取った = 形 A の bot の試合では起こせない場面。
"""
import argparse
import datetime
import os
import re
import sys

NET = re.compile(r"\[CC-ROLE-NET\] t=[\d.]+ 分身を割った本人 (\S+): (数えた|見送った).*累計 知らせた (\d+)・間隔の内 (\d+)・見えない割れ方で見送った (\d+)")


def read(p):
    return open(p, encoding="utf-8", errors="replace").read().splitlines()


def log_start(lines):
    for l in lines[:5]:
        m = re.search(r"Log file open, (\d\d)/(\d\d)/(\d\d) (\d\d):(\d\d):(\d\d)", l)
        if m:
            mo, d, y, hh, mm, ss = (int(x) for x in m.groups())
            return datetime.datetime(2000 + y, mo, d, hh, mm, ss)
    return None


def check(srv, cli, a, neg=False):
    rows = []

    def row(ok, what):
        rows.append((ok, what))

    if neg:
        idx = [i for i, l in enumerate(cli) if "[CC-ROLE-EV]" in l and "一発" in l and "分身を撃った" in l]
        if idx:
            cli = cli[:idx[0]] + cli[idx[0] + 1:]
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
    told = cdn = skip = 0
    prev = None
    for l in srv:
        m = NET.search(l)
        if not m:
            continue
        who, n_told, n_cd, n_skip = m.group(1), int(m.group(3)), int(m.group(4)), int(m.group(5))
        if prev is None:
            # 最初の行 = どれかが 1 から始まる（プロセスの最初の割れ）か、前のランの続き = 前の値が分からない → この行の種類は文と累計の差 1 で決める
            d = (1 if m.group(2) == "数えた" and n_told >= 1 and n_cd == 0 else 0, 0, 1 if m.group(2) == "見送った" else 0)
        else:
            d = (n_told - prev[0], n_cd - prev[1], n_skip - prev[2])
        prev = (n_told, n_cd, n_skip)
        if who == human:
            told += 1 if d[0] > 0 else 0
            cdn += 1 if d[1] > 0 else 0
            skip += 1 if d[2] > 0 else 0
    mis = [l for l in cli if "[CC-ROLE-EV]" in l and "一発" in l and "分身を撃った" in l]
    warn = [l for l in cli if "[CC-ROLE-EV]" in l and "一発" in l and "狙われた本人" in l]
    bit4 = 0
    for l in cli:
        m = re.search(r"札に出ないビット 4 だけ (\d+) フレーム", l)
        if m:
            bit4 = max(bit4, int(m.group(1)))
    row(any("ロール別の音の資産を読んだ: 35 / 35" in l for l in cli), "⑤ クライアントのロール別の音の資産 35 / 35")
    if a.want in ("misfire", "both"):
        row(told >= 1, "⑤ サーバーで人の機体の「知らせた」%d・間隔の内 %d・見送った %d" % (told, cdn, skip))
        row(len(mis) == told and told >= 1, "② クライアントの「分身を撃った」の音 %d = サーバーが知らせた数 %d" % (len(mis), told))
    if a.want in ("warn", "both"):
        row(len(warn) >= 1, "③ クライアントの「ドローンに狙われた本人」の音 %d 回" % len(warn))
        row(bit4 > 0, "③ 札に出ないビット 4 だけのフレーム %d" % bit4)
    snd = [l for l in srv if re.search(r"\[CC-ROLE\] t=\d+ 口|ロール別の音の資産を読んだ|\[CC-ROLE-EV\]|\[CC-ROLE-PERF\]", l)]
    row(len(snd) == 0, "④ サーバーの音の側の行 %d（0 であるべき）" % len(snd))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--build-after", default="")
    ap.add_argument("--want", default="both", choices=["misfire", "warn", "both"])
    ap.add_argument("--neg", action="store_true")
    a = ap.parse_args()
    srv = read(os.path.join(a.dir, "server.log"))
    cli = read(os.path.join(a.dir, "client.log"))
    rows = check(srv, cli, a)
    bad = 0
    for ok, what in rows:
        print("  %s %s" % ("✅" if ok else "🔴", what))
        bad += 0 if ok else 1
    print("[ROLE-NET] %s %d / %d" % ("✅" if bad == 0 else "🔴", len(rows) - bad, len(rows)))
    rc = 0 if bad == 0 else 1
    if a.neg and a.want in ("misfire", "both"):
        nrows = check(srv, cli, a, neg=True)
        hit = any((not ok) and what.startswith("② ") for ok, what in nrows)
        print("[ROLE-NET] 陰性対照（クライアントの「分身を撃った」を 1 行消した写し）: %s" % ("✅ ② が 🔴 になった = 数えを本当に比べている" if hit else "🔴 ② が落ちない = 道具を信じない"))
        rc = rc or (0 if hit else 1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
