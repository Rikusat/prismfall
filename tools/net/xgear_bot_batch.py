#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_batch.py — 無人の試合の束（完成フェーズ 段 5・docs/90 K2・K4）。

  1 試合 = サーバー 1 本（xgear_net_run.py --server-only・エンジンの固定の刻み）= 試合どうしが混ざらない。
  結果の行（[CC-MATCH] 結果）と、誤射・分身・スキルの計器の行を 1 試合 1 行の JSON にして、残るファイルへ足す:
      tools/look/cc_final/s5/<名前>.jsonl
  🔴 続きから回せる: もう行が在る（種・編成が同じ）試合は飛ばす。--max-min 分を越えたら、次の試合を始めない（1 つのジョブを 20 分ほどに収める）。
  🔴 結果の行が出なかった試合（落ちた・時間の上限）も 1 行に残す（"fail"）= 落ちた試合の数を数えられる。

  🔴 実況（Ric 2026-11-21）: 試合中のサーバーのログを読んで C:/xgear_tools/live/match_live.log へ 1 行ずつ足す（tools/net/xgear_live.py）。
     読むだけ = サーバーへ渡す物は変えない。切る = --no-live。
  使い方:
    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_bot_batch.py --name k4_a --seeds 1-10 --comps 0,1 [--exec "xgear.CCBotLevelA 0, xgear.CCBotLevelB 2"] [--match-sec 480] [--max-min 18]
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xgear_live as LIVE  # noqa: E402  模擬試合の文字の実況（読むだけ）
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(REPO, "tools", "look", "cc_final", "s5")
RE_RES = re.compile(r"\[CC-MATCH\] 結果 (.*?) ｜(.*)$")
SEG_KEYS = ("name", "team", "role", "t0", "t1", "k", "a", "d", "dmg", "heal", "cap", "useq", "usee", "usef", "fly")
BOT_KEYS = ("name", "team", "role", "k", "a", "d", "dmg", "heal", "cap", "stuck", "idle", "alive", "dist", "visit", "nopath", "obj", "useq", "usee", "usef", "fly", "blocked")


def parse_seeds(s):
    out = []
    for part in s.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def parse_log(path):
    rec = {}
    extra = {}
    if not os.path.exists(path):
        return None, extra
    for l in io.open(path, encoding="utf-8", errors="replace"):
        m = RE_RES.search(l)
        if m:
            for tok in m.group(1).split():
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    try:
                        rec[k] = float(v) if "." in v else int(v)
                    except ValueError:
                        rec[k] = v
            bots = []
            for tok in m.group(2).split():
                if tok.startswith("bot="):
                    f = tok[4:].split(",")
                    b = {}
                    for i, key in enumerate(BOT_KEYS):
                        if i >= len(f):
                            break
                        if key == "name":
                            b[key] = f[i]
                        elif key == "obj":
                            b[key] = [float(x) for x in f[i].split("/")]
                        else:
                            b[key] = float(f[i]) if "." in f[i] else int(f[i])
                    bots.append(b)
            rec["bots"] = bots
        if "[CC-BOT-SEG]" in l and "｜" in l:
            # 段 7（Ric 2026-11-21）: ロールごとの区間（乗り換えた試合で、数を乗っていたロールに付ける）
            segs = []
            for tok in l.split("｜", 1)[1].split():
                if tok.startswith("seg="):
                    f = tok[4:].split(",")
                    if len(f) >= len(SEG_KEYS):
                        sg = {"name": f[0]}
                        for i, key in enumerate(SEG_KEYS[1:], 1):
                            sg[key] = float(f[i]) if "." in f[i] else int(f[i])
                        segs.append(sg)
            extra["segs"] = segs
        for tag, key in (("[CC-FF] ", "ff"), ("[CC-BOT] 終わり", "bot_end"), ("[CC-BOT-EYE]", "eye"), ("[CC-BOT-SKILL]", "skills"), ("[CC-BOT-ROLE]", "roleswap"), ("[CC-SIDE]", "side"), ("[CC-RULE7]", "rule7"), ("[CC-JOBS]", "jobs"), ("[CC-5T]", "alt5t")):   # 🔴 docs/78 §5t の計器
            if tag in l and ("試合の終わり" in l or key != "ff"):
                extra[key] = l[l.index(tag):].strip()[:1500]
        # 🔴 docs/78 §5z-17 段 4: 機体とスキルの調整の計器（試合の終わりの [CC-TUNE] の全部の行・bot の行）
        if "[CC-TUNE] " in l and "試合の終わり" in l:
            extra.setdefault("tune", []).append(l[l.index("[CC-TUNE] "):].strip()[:900])
        if "[CC-BOT-TUNE]" in l:
            extra["bot_tune"] = l[l.index("[CC-BOT-TUNE]"):].strip()[:400]
    return (rec if rec else None), extra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--seeds", default="1-10")
    ap.add_argument("--comps", default="0,1")
    ap.add_argument("--exec", default="", dest="exec_extra")
    ap.add_argument("--match-sec", type=int, default=480)
    ap.add_argument("--endgame-sec", type=int, default=-1)
    ap.add_argument("--max-min", type=float, default=18.0)
    ap.add_argument("--cap-sec", type=float, default=420.0, help="1 試合の実時間の上限（越えたら落ちたと数える）")
    ap.add_argument("--map", default="/Game/XGear/Maps/XGear_CCK_HaloB")
    ap.add_argument("--log-root", default="C:/xgear_tools/s5/batch")
    ap.add_argument("--no-live", action="store_true", help="実況（C:/xgear_tools/live/match_live.log）を書かない")
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, a.name + ".jsonl")
    done = set()
    if os.path.exists(out):
        for l in io.open(out, encoding="utf-8"):
            try:
                r = json.loads(l)
                done.add((r["seed_arg"], r["comp_arg"]))
            except Exception:  # noqa: BLE001
                pass
    todo = [(s, c) for s in parse_seeds(a.seeds) for c in [int(x) for x in a.comps.split(",")] if (s, c) not in done]
    print("[BOT-BATCH] %s: もう在る %d・残り %d（上限 %.0f 分）" % (a.name, len(done), len(todo), a.max_min), flush=True)
    t0 = time.time()
    n_run = 0
    live = None if a.no_live else LIVE.LiveOut()
    n_total = len(done) + len(todo)
    if live:
        live.rotate_if_big()
        live.lines(LIVE.batch_begin_lines(a.name, len(done), len(todo), a.exec_extra, a.seeds, a.comps, a.max_min))
    for (seed, comp) in todo:
        if (time.time() - t0) / 60.0 >= a.max_min:
            print("[BOT-BATCH] 上限の分を越えた = ここで止める（残り %d は次のジョブで）" % (len(todo) - n_run), flush=True)
            break
        d = "%s/%s/s%03d_c%d" % (a.log_root, a.name, seed, comp)
        ex = "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotFill 1, xgear.CCDigest 1, xgear.CCBotSeed %d, xgear.CCBotComp %d, xgear.CCMatchSec %d" % (seed, comp, a.match_sec)
        if a.endgame_sec >= 0:
            ex += ", xgear.CCEndgameSec %d" % a.endgame_sec
        if a.exec_extra:
            ex += ", " + a.exec_extra
        cmd = [sys.executable, "-X", "utf8", os.path.join(HERE, "xgear_net_run.py"), "--map", a.map, "--sec", str(a.cap_sec), "--server-only",
               "--server-args", "-UseFixedTimeStep -FPS=60 -FixedSeed", "--until", r"\[CC-MATCH\] 結果", "--server-exec", ex, "--out", d]
        env = dict(os.environ, MSYS_NO_PATHCONV="1")
        tail = None
        tag = "%s %d/%d" % (a.name, len(done) + n_run + 1, n_total)
        if live:
            live.lines(LIVE.match_begin_lines(tag, seed, comp, a.exec_extra))
            try:
                os.remove(LIVE.SERVER_LOG)   # 前の試合のログを追わない（net_run も消す。先に消して、追う物を新しいログだけにする）
            except OSError:
                pass
            tail = LIVE.Tail(LIVE.SERVER_LOG, LIVE.Match(tag, a.match_sec), live)
            tail.start()
        t1 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        wall = time.time() - t1
        if tail:
            tail.stop()
        rec, extra = parse_log(os.path.join(d, "server.log"))
        row = {"seed_arg": seed, "comp_arg": comp, "wall_sec": round(wall, 1), "exec": a.exec_extra, "match_sec": a.match_sec}
        if rec is None:
            row["fail"] = "結果の行が無い（net_run rc %s）" % r.returncode
            tail = (r.stdout or "").strip().splitlines()[-2:]
            row["net_run"] = " / ".join(tail)[:300]
        else:
            row.update(rec)
            row.update(extra)
        with io.open(out, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        n_run += 1
        if live:
            live.lines(LIVE.match_end_lines(tag, rec, row))
        if rec is None:
            print("  🔴 種 %d 編成 %d: %s（%.0f 秒）" % (seed, comp, row["fail"], wall), flush=True)
        else:
            print("  種 %d 編成 %d: 勝ち %s・%.0f 対 %.0f・%s・撃破 %d / %d（%.0f 秒）" % (
                seed, comp, {0: "A", 1: "B"}.get(rec.get("winner"), "引き分け"), rec.get("scoreA", 0), rec.get("scoreB", 0), rec.get("why", "?"),
                rec.get("killsA", 0), rec.get("killsB", 0), wall), flush=True)
    print("[BOT-BATCH] %s: 回した %d 試合・%.1f 分 → %s" % (a.name, n_run, (time.time() - t0) / 60.0, out), flush=True)
    if live:
        live.lines(LIVE.summary_lines(a.name, out, n_run))
    return 0


if __name__ == "__main__":
    sys.exit(main())
