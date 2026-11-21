# -*- coding: utf-8 -*-
"""p163 — 束の道具（tools/net/xgear_bot_batch.py）に模擬試合の文字の実況（tools/net/xgear_live.py）を組み込む。
   🔴 読むだけ: サーバーへ渡す引数・コンソールの変数は 1 文字も変えない（実況は Python の側でログを読むだけ）。
   切る = --no-live。
   py -3 -X utf8 tools/look/cc_final/p163_live_batch.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "net", "xgear_bot_batch.py")


def rep(s, a, b):
    if s.count(a) != 1:
        raise SystemExit("🔴 錨が %d 個: %s" % (s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "xgear_live" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "  使い方:\n    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_bot_batch.py",
            "  🔴 実況（Ric 2026-11-21）: 試合中のサーバーのログを読んで C:/xgear_tools/live/match_live.log へ 1 行ずつ足す（tools/net/xgear_live.py）。\n"
            "     読むだけ = サーバーへ渡す物は変えない。切る = --no-live。\n"
            "  使い方:\n    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_bot_batch.py")
    s = rep(s, "HERE = os.path.dirname(os.path.abspath(__file__))\n",
            "HERE = os.path.dirname(os.path.abspath(__file__))\n"
            "sys.path.insert(0, HERE)\n"
            "import xgear_live as LIVE  # noqa: E402  模擬試合の文字の実況（読むだけ）\n")
    s = rep(s, "    ap.add_argument(\"--log-root\", default=\"C:/xgear_tools/s5/batch\")\n",
            "    ap.add_argument(\"--log-root\", default=\"C:/xgear_tools/s5/batch\")\n"
            "    ap.add_argument(\"--no-live\", action=\"store_true\", help=\"実況（C:/xgear_tools/live/match_live.log）を書かない\")\n")
    s = rep(s, "    t0 = time.time()\n    n_run = 0\n",
            "    t0 = time.time()\n    n_run = 0\n"
            "    live = None if a.no_live else LIVE.LiveOut()\n"
            "    n_total = len(done) + len(todo)\n"
            "    if live:\n"
            "        live.rotate_if_big()\n"
            "        live.lines(LIVE.batch_begin_lines(a.name, len(done), len(todo), a.exec_extra, a.seeds, a.comps, a.max_min))\n")
    s = rep(s, "        env = dict(os.environ, MSYS_NO_PATHCONV=\"1\")\n        t1 = time.time()\n        r = subprocess.run(cmd, capture_output=True, text=True, encoding=\"utf-8\", errors=\"replace\", env=env)\n        wall = time.time() - t1\n",
            "        env = dict(os.environ, MSYS_NO_PATHCONV=\"1\")\n"
            "        tail = None\n"
            "        tag = \"%s %d/%d\" % (a.name, len(done) + n_run + 1, n_total)\n"
            "        if live:\n"
            "            live.lines(LIVE.match_begin_lines(tag, seed, comp, a.exec_extra))\n"
            "            try:\n"
            "                os.remove(LIVE.SERVER_LOG)   # 前の試合のログを追わない（net_run も消す。先に消して、追う物を新しいログだけにする）\n"
            "            except OSError:\n"
            "                pass\n"
            "            tail = LIVE.Tail(LIVE.SERVER_LOG, LIVE.Match(tag, a.match_sec), live)\n"
            "            tail.start()\n"
            "        t1 = time.time()\n"
            "        r = subprocess.run(cmd, capture_output=True, text=True, encoding=\"utf-8\", errors=\"replace\", env=env)\n"
            "        wall = time.time() - t1\n"
            "        if tail:\n"
            "            tail.stop()\n")
    s = rep(s, "        with io.open(out, \"a\", encoding=\"utf-8\", newline=\"\\n\") as fh:\n            fh.write(json.dumps(row, ensure_ascii=False) + \"\\n\")\n        n_run += 1\n",
            "        with io.open(out, \"a\", encoding=\"utf-8\", newline=\"\\n\") as fh:\n            fh.write(json.dumps(row, ensure_ascii=False) + \"\\n\")\n        n_run += 1\n"
            "        if live:\n"
            "            live.lines(LIVE.match_end_lines(tag, rec, row))\n")
    s = rep(s, "    print(\"[BOT-BATCH] %s: 回した %d 試合・%.1f 分 → %s\" % (a.name, n_run, (time.time() - t0) / 60.0, out), flush=True)\n",
            "    print(\"[BOT-BATCH] %s: 回した %d 試合・%.1f 分 → %s\" % (a.name, n_run, (time.time() - t0) / 60.0, out), flush=True)\n"
            "    if live:\n"
            "        live.lines(LIVE.summary_lines(a.name, out, n_run))\n")
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(P))
    return 0


if __name__ == "__main__":
    sys.exit(main())
