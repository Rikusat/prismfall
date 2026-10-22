# -*- coding: utf-8 -*-
"""xgear_data.py — 🔴 v124 / docs/56 §4: **値は名前で引く**（文の体裁に依存しない）。

対になる C++ 側は `tools/ue/cpp_src/XGear/XGearData.h`。

由来（3 版の実害）:
    v117 正規表現が半角スペース 1 個を取り違えて全件を捨てた
    v122 「太字の内側に単位がある」を 2 回取り違えた
    v123 列番号を 1 つずらして、実ログに出ていた陽性を FAIL と報告しかけた
→ 3 件とも「**人向けの文から値を拾っていた**」ことが原因。
   docs/56 §4「3 版続けて同じ型を踏んだら構造を変える」を適用した。

読む行の形（これだけ）:
    [XGDATA] <tag> k=v k=v k="文字列"

使い方:
    from xgear_data import read
    recs = read("XGear5.log", "gear.size")      # → [{'key': 'GEAR_09', 'w': 0.647, ...}, ...]
"""
import io
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

# 🔴 行の構造は**これ 1 本**。ここが変わるときは C++ の FRec::Emit も同時に変わる
#   （2 箇所で持つが、**同じファイル名で相互参照**してあるので片方だけ古くならない）。
LINE = re.compile(r"\[XGDATA\]\s+(\S+)\s*(.*)$")
PAIR = re.compile(r'(\w+)=("(?:[^"]*)"|\S+)')


def _val(s):
    """型は値の形から決める（スキーマを別に持たない = 2 箇所で持たない）。"""
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1]
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        return s


def read(path, tag=None):
    """ログから [XGDATA] 行を辞書の配列で返す。tag を渡すとその tag だけ。

    🔴 **捨てた行は必ず数えて返す**（docs/56 §3-D の予防）。
       黙って 0 件にすると「データが取れなかった」で終わってしまう。
    """
    out, seen_tags, bad = [], {}, 0
    try:
        T = io.open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("⚠ 読めないログ: %s (%s)" % (path, e))
        return out
    for ln in T.splitlines():
        m = LINE.search(ln)
        if not m:
            continue
        t, body = m.group(1), m.group(2)
        seen_tags[t] = seen_tags.get(t, 0) + 1
        if tag is not None and t != tag:
            continue
        d = {k: _val(v) for k, v in PAIR.findall(body)}
        if not d:
            bad += 1
            continue
        d["_tag"] = t
        out.append(d)
    if tag is not None and not out:
        # 🔴 「0 件でした」で終わらせない。**何が在ったか**を見せる
        print("⚠ [XGDATA] tag=%s は 0 件。ログに在った tag = %s"
              % (tag, ", ".join("%s(%d)" % kv for kv in sorted(seen_tags.items())) or "(なし)"))
    if bad:
        print("⚠ [XGDATA] 値が 1 つも取れない行 %d 件（書式の破れ）" % bad)
    return out


def tags(path):
    """ログに在る tag の一覧と件数。"""
    seen = {}
    try:
        T = io.open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return seen
    for ln in T.splitlines():
        m = LINE.search(ln)
        if m:
            seen[m.group(1)] = seen.get(m.group(1), 0) + 1
    return seen


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    p = sys.argv[1]
    if len(sys.argv) >= 3:
        for r in read(p, sys.argv[2]):
            print(r)
    else:
        print("[XGDATA] ログに在る tag:")
        for k, v in sorted(tags(p).items()):
            print("   %-24s %d 件" % (k, v))
