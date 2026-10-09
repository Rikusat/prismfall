#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_boot_time.py — 🔴 C-1「起動短縮」の計器（v96）。

docs/59 C-1 は 2 つの時間を混ぜていた。本ツールが測るのは **(a) Ric の起動時間**だけ:

    実行 → MATCH 到達

(b) 冷ランのビルド時間（1,463〜2,089s）は**開発時間**であり別物。ここでは測らない。

🔴 設計（docs/56）:
  - 工程は**ログの実時刻**から取る（体感や推測で順序を決めない = 「名指ししてから短縮する」）。
  - **分母を出す**: 取れなかった工程は「欠測」と明示し、合計に黙って混ぜない（C-44 の契約）。
  - **ばらつきを出す**: 1 本で判断しない（複数ランの最小/中央/最大を併記）。
  - ユーザー入力待ち（TITLE でクリックを待つ等）は**短縮の対象外**なので分けて出す。

使い方:
    py -3 tools/xgear_boot_time.py [ログパス ...]
    py -3 tools/xgear_boot_time.py --dir C:/UE/XGear5/Saved/Logs
"""
import argparse
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")

# 工程の境界（最初に一致した行の時刻を使う）。順序はこの配列のとおり。
MARKS = [
    # proc_start は 1 行目「Log file open」から別途入れる（[..] を持たないので正規表現では拾わない）
    ("proc_start", re.compile(r"(?!x)x"), "プロセス開始（ログ生成）"),
    ("engine_init", re.compile(r"LogInit: Display: Game Engine Initialized"), "エンジン初期化 完了"),
    ("loadmap_begin", re.compile(r"LogLoad: LoadMap: "), "マップ読み込み 開始"),
    ("world_up", re.compile(r"LogWorld: Bringing World .* up for play"), "ワールド起動（Actor 配置完了）"),
    ("loadmap_end", re.compile(r"LogLoad: Took .* to LoadMap"), "マップ読み込み 完了"),
    ("title", re.compile(r"\[SHELL\] Boot → TITLE"), "TITLE 表示（最初の対話可能フレーム）"),
    ("mode", re.compile(r"\[SHELL\] TITLE → MODE_SELECT"), "MODE_SELECT へ"),
    ("lobby", re.compile(r"\[SHELL\] MODE_SELECT → LOBBY"), "LOBBY へ（着席開始）"),
    ("gear", re.compile(r"\[SHELL\] LOBBY → GEAR_SELECT"), "GEAR_SELECT へ"),
    ("match", re.compile(r"\[SHELL\] GEAR_SELECT → MATCH"), "MATCH 到達"),
]

# 🔴 ユーザーの操作待ち（短縮の対象外 = Ric がクリックするまでの時間）
INPUT_WAIT = {("title", "mode"), ("mode", "lobby")}


def secs(m):
    return (int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6))
            + int(m.group(7)) / 1000.0)


OPEN = re.compile(r"Log file open, (\d+)/(\d+)/(\d+) (\d{2}):(\d{2}):(\d{2})")
# 🔴 時差の罠: 1 行目「Log file open」は**ローカル時刻**、以降の [..] は **UTC**。
#   そのまま引くと 9 時間ずれる。`Bringing World ... at <ローカル>` が
#   同じ行で両方を持つので、ここから**オフセットを実測**して合わせる（決め打ちしない）。
LOCAL_PAIR = re.compile(r"LogWorld: Bringing World .* at (\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2})")


def parse(path):
    found = {}
    open_local = None
    offset = None
    with io.open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if open_local is None:
                mo = OPEN.search(line)
                if mo:
                    open_local = (int(mo.group(4)) * 3600 + int(mo.group(5)) * 60
                                  + int(mo.group(6)))
            m = TS.match(line)
            if not m:
                continue
            t = secs(m)
            if offset is None:
                mp = LOCAL_PAIR.search(line)
                if mp:
                    loc = (int(mp.group(4)) * 3600 + int(mp.group(5)) * 60 + int(mp.group(6)))
                    offset = loc - int(t)          # UTC → ローカル の実測オフセット
            for key, rx, _ in MARKS:
                if key not in found and rx.search(line):
                    found[key] = t
    # プロセス開始（ローカル時刻 → UTC 系へ戻して他の工程と同じ軸に乗せる）
    if open_local is not None and offset is not None:
        found["proc_start"] = open_local - offset
    # 日跨ぎの補正
    keys = [k for k, _, _ in MARKS if k in found]
    for i in range(1, len(keys)):
        if found[keys[i]] < found[keys[i - 1]]:
            found[keys[i]] += 86400.0
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--dir", default="")
    ap.add_argument("--last", type=int, default=5)
    a = ap.parse_args()
    files = list(a.paths)
    if a.dir:
        files += sorted(glob.glob(os.path.join(a.dir, "*.log")), key=os.path.getmtime)[-a.last:]
    if not files:
        print("[BOOT] 対象ログなし")
        return 2

    runs = []
    for f in files:
        d = parse(f)
        if "title" not in d:
            print("[BOOT] %-18s ⚠ 判定不能（TITLE に到達していない = シェル無しのランか途中終了）"
                  % os.path.basename(f))
            continue
        runs.append((os.path.basename(f), d))
    if not runs:
        print("[BOOT] ⚠ **判定不能** — TITLE まで到達したランが 1 本も無い（分母 0）")
        return 2

    print("=" * 96)
    print("[BOOT] 🔴 (a) Ric の起動時間 = 実行 → MATCH 到達  / 分母 = %d ラン" % len(runs))
    print("=" * 96)

    segs = []
    for i in range(1, len(MARKS)):
        k0, k1 = MARKS[i - 1][0], MARKS[i][0]
        vals = [d[k1] - d[k0] for _, d in runs if k0 in d and k1 in d]
        tag = " ※操作待ち（短縮対象外）" if (k0, k1) in INPUT_WAIT else ""
        if not vals:
            print("  %-34s ⚠ **欠測**（この版のランでは境界が出ていない）%s" % (MARKS[i][2], tag))
            segs.append((MARKS[i][2], None, 0, tag))
            continue
        vals.sort()
        med = vals[len(vals) // 2]
        print("  %-34s 中央 %6.2fs  （最小 %5.2f / 最大 %5.2f / n=%d）%s"
              % (MARKS[i][2], med, vals[0], vals[-1], len(vals), tag))
        segs.append((MARKS[i][2], med, len(vals), tag))

    # 合計（欠測は黙って 0 にしない = 明示する）
    tot = [d["match"] - d["proc_start"] for _, d in runs if "match" in d and "proc_start" in d]
    ttl = [d["title"] - d["proc_start"] for _, d in runs if "title" in d and "proc_start" in d]
    print("-" * 96)
    if ttl:
        ttl.sort()
        print("  🔴 実行 → **TITLE**（ここまでは全自動 = 短縮の主戦場）"
              "  中央 **%.2fs**（%.2f〜%.2f / n=%d）" % (ttl[len(ttl) // 2], ttl[0], ttl[-1], len(ttl)))
    if tot:
        tot.sort()
        print("  🔴 実行 → **MATCH**                                  "
              "  中央 **%.2fs**（%.2f〜%.2f / n=%d）" % (tot[len(tot) // 2], tot[0], tot[-1], len(tot)))
    else:
        print("  ⚠ 実行 → MATCH は **欠測**（MATCH まで到達したランが 0 = 分母なし）")
    print("=" * 96)
    return 0


if __name__ == "__main__":
    sys.exit(main())
