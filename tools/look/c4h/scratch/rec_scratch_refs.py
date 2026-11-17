# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""前のセッションが Temp の scratchpad に置いた物の在否（読むだけ）。
1) transcript の Bash/PowerShell コマンドから scratchpad の下のパスを拾い、今あるかを見る
2) scratchpad の木の在庫（X 群の時間帯に書かれた物・サイズ 0・NUL 末尾・JPEG/PNG の終端）"""
import datetime as dt
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
F = r"C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\563bd7d6-de5a-47b2-bbe2-540a9655bac0.jsonl"
SP = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\563bd7d6-de5a-47b2-bbe2-540a9655bac0\scratchpad"
START = sys.argv[1] if len(sys.argv) > 1 else "2026-11-17T08:40:13"
sid = "563bd7d6-de5a-47b2-bbe2-540a9655bac0"
pat = re.compile(r"563bd7d6-de5a-47b2-bbe2-540a9655bac0[\\/]+scratchpad([\\/][^\s\"'`|;&<>()*?$]*)?")
var_pat = re.compile(r"(\b[A-Z_]{1,12})=[\"']?([^\s\"']*563bd7d6[^\s\"']*)")
refs = {}
vars_seen = {}
for raw in open(F, encoding="utf-8", errors="replace"):
    try:
        o = json.loads(raw)
    except Exception:  # noqa: BLE001
        continue
    ts = o.get("timestamp") or ""
    if ts < START or o.get("type") != "assistant":
        continue
    for c in (o.get("message") or {}).get("content") or []:
        if not isinstance(c, dict) or c.get("type") != "tool_use":
            continue
        cmd = json.dumps(c.get("input", {}), ensure_ascii=False).replace("\\\\", "\\")
        for m in var_pat.finditer(cmd):
            vars_seen[m.group(1)] = m.group(2)
        for m in pat.finditer(cmd):
            tail = (m.group(1) or "").replace("/", "\\").strip("\\")
            tail = tail.rstrip(".,:")
            if tail:
                refs.setdefault(tail, ts)
print("変数で scratchpad を指していたもの:", vars_seen or "なし")
print(f"--- コマンドに直接書かれた scratchpad の下のパス: {len(refs)} 種")
miss = []
for t in sorted(refs):
    p = os.path.join(SP, t)
    ok = os.path.exists(p)
    if not ok:
        miss.append(t)
    print(("   在る " if ok else "🔴 無い ") + t)
print(f"無い: {len(miss)}")

print("--- scratchpad の木（第 2 階層まで・件数・MB・最新）")
groups = {}
recent = []
bad = []
T0 = dt.datetime(2026, 11, 17, 17, 40).timestamp()
for dp, dn, fn in os.walk(SP):
    for f in fn:
        p = os.path.join(dp, f)
        st = os.stat(p)
        rel = os.path.relpath(p, SP)
        key = os.sep.join(rel.split(os.sep)[:2]) if os.sep in rel else rel
        g = groups.setdefault(key, [0, 0, 0.0])
        g[0] += 1
        g[1] += st.st_size
        g[2] = max(g[2], st.st_mtime)
        if st.st_mtime >= T0:
            recent.append((st.st_mtime, st.st_size, rel))
            if st.st_size == 0:
                bad.append((rel, "サイズ 0"))
            else:
                with open(p, "rb") as fh:
                    fh.seek(max(0, st.st_size - 4096))
                    tail = fh.read()
                low = f.lower()
                if low.endswith((".jpg", ".jpeg")) and not tail.endswith(b"\xff\xd9"):
                    bad.append((rel, "JPEG の終端なし"))
                elif low.endswith(".png") and b"IEND" not in tail[-16:]:
                    bad.append((rel, "PNG の終端なし"))
                elif not low.endswith((".jpg", ".jpeg", ".png", ".mp4")) and tail and tail.count(0) == len(tail):
                    bad.append((rel, "末尾 4KB が NUL だけ"))
for k, (n, s, m) in sorted(groups.items(), key=lambda x: x[1][2]):
    print(f"   {dt.datetime.fromtimestamp(m).strftime('%m-%d %H:%M:%S')}  {n:>5} 件 {s / 1e6:10.1f} MB  {k}")
print(f"--- 17:40 以降に書かれた物: {len(recent)} 件 / 壊れの疑い {len(bad)} 件")
for r, w in bad[:40]:
    print("   🔴", r, w)
print("--- 17:40 以降に書かれた物（新しい順 25）")
for m, s, r in sorted(recent, reverse=True)[:25]:
    print(f"   {dt.datetime.fromtimestamp(m).strftime('%H:%M:%S')}  {s:>11}  {r}")
print("END")
