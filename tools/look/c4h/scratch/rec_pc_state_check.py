# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""停電後の状態確認（読むだけ。何も書かない・UE を起動しない・ロックに触らない）。

A. ready の content 工程の SKIP 判定を xgear_cache.explain() で再現する（explain は読むだけ）
B. Content の全 .uasset/.umap の先頭・末尾のパッケージ札（C1 83 2A 9E）・サイズ 0
C. 切れたランの窓（20:29:58〜起動 20:42:12）に UE の木で書かれたファイル
D. 設定 ini（サイズ 0・NUL）
E. cpp_src と UE の Source の一致・DLL の時刻
F. 受領書 JSON の読み取り可否
"""
import ast
import datetime as dt
import glob
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
UE = r"C:\UE\XGear5"
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cache as xc  # noqa: E402

TAG = b"\xC1\x83\x2A\x9E"
T = lambda *a: dt.datetime(*a).timestamp()  # noqa: E731
T_LASTCONTENT = T(2026, 11, 17, 1, 47, 3)
T_COMMIT = T(2026, 11, 17, 16, 57, 23)
T_RUN = T(2026, 11, 17, 20, 29, 58)
T_BOOT = T(2026, 11, 17, 20, 42, 12)


def ts(t):
    return dt.datetime.fromtimestamp(t).strftime("%m-%d %H:%M:%S")


# ------------------------------------------------------------------ A
print("=" * 20, "A. content 工程の SKIP 判定（explain の再現）")
src = open(os.path.join(REPO, "tools", "xgear_ready.py"), encoding="utf-8").read()
lists = {}
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        nm = node.targets[0].id
        if nm in ("CONTENT_SCRIPTS", "F2_CONTENT", "CC_CONTENT"):
            lists[nm] = ast.literal_eval(node.value)
msrc = os.path.join(UE, "Saved", "motion_conform")
mconf_exists = os.path.exists(os.path.join(REPO, "tools", "conform_motion_inplace.py"))
env_hit = {k: os.environ.get(k) for k in xc.ENV_KEYS if os.environ.get(k) is not None}
print("効く環境変数（この shell）:", env_hit or "なし")
for field, nm in (("cc", "CC_CONTENT"), ("f2", "F2_CONTENT"), ("f1", "CONTENT_SCRIPTS")):
    ran = set()
    print(f"--- --field {field}（{nm} = {len(lists[nm])} 本）")
    if mconf_exists:
        ok, why = xc.explain("motion_conform", root=msrc)
        print(f"   {'SKIP' if ok else '実行'}  motion_conform — {why}")
        if not ok:
            ran.add("motion_conform")
    for s in lists[nm]:
        ok, why = xc.explain(s, staged_dir=msrc, ran_this_session=ran)
        print(f"   {'SKIP' if ok else '実行'}  {s} — {why}")
        if not ok:
            ran.add(s)

# ------------------------------------------------------------------ B
print("=" * 20, "B. Content の整合（全ファイル）")
croot = os.path.join(UE, "Content")
n_all = n_pkg = 0
zero, head_bad, tail_bad, after_lc, in_run = [], [], [], [], []
by_ext = {}
for dp, dn, fn in os.walk(croot):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            st = os.stat(p)
        except OSError as e:
            head_bad.append((p, f"stat 不可 {e}"))
            continue
        n_all += 1
        ext = os.path.splitext(f)[1].lower()
        by_ext[ext] = by_ext.get(ext, 0) + 1
        if st.st_size == 0:
            zero.append((p, st.st_mtime))
        if st.st_mtime >= T_LASTCONTENT:
            after_lc.append((p, st.st_mtime, st.st_size))
        if T_RUN <= st.st_mtime < T_BOOT:
            in_run.append((p, st.st_mtime, st.st_size))
        if ext in (".uasset", ".umap"):
            n_pkg += 1
            if st.st_size >= 8:
                with open(p, "rb") as fh:
                    h = fh.read(4)
                    fh.seek(-4, os.SEEK_END)
                    t = fh.read(4)
                if h != TAG:
                    head_bad.append((p, f"先頭 {h.hex()}"))
                if t != TAG:
                    tail_bad.append((p, f"末尾 {t.hex()}  size={st.st_size}  mtime={ts(st.st_mtime)}"))
print(f"全 {n_all} 件 / パッケージ {n_pkg} 件 / 拡張子 {dict(sorted(by_ext.items(), key=lambda x: -x[1]))}")
print(f"サイズ 0: {len(zero)} 件", *[f"\n   {ts(m)}  {os.path.relpath(p, croot)}" for p, m in zero[:30]])
print(f"先頭の札が違う: {len(head_bad)} 件", *[f"\n   {os.path.relpath(p, croot)}  {w}" for p, w in head_bad[:30]])
print(f"末尾の札が違う: {len(tail_bad)} 件", *[f"\n   {os.path.relpath(p, croot)}  {w}" for p, w in tail_bad[:30]])
print(f"最後の content 受領書（11-17 01:47:03）より後に書かれた Content: {len(after_lc)} 件",
      *[f"\n   {ts(m)}  {s:>10}  {os.path.relpath(p, croot)}" for p, m, s in sorted(after_lc, key=lambda x: x[1])[:40]])
print(f"切れたランの窓（20:29:58〜20:42:12）に書かれた Content: {len(in_run)} 件",
      *[f"\n   {ts(m)}  {s:>10}  {os.path.relpath(p, croot)}" for p, m, s in in_run[:40]])

# ------------------------------------------------------------------ C
print("=" * 20, "C. 切れたランの窓に UE の木（Content 以外）で書かれたもの")
win = []
tmp_any = []
for top in os.listdir(UE):
    tp = os.path.join(UE, top)
    if top == "Content" or not os.path.isdir(tp):
        if os.path.isfile(tp):
            st = os.stat(tp)
            if T_RUN <= st.st_mtime < T_BOOT:
                win.append((tp, st.st_mtime, st.st_size))
        continue
    for dp, dn, fn in os.walk(tp):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if f.lower().endswith(".tmp") or f.lower().endswith(".tmp.uasset"):
                tmp_any.append((p, st.st_mtime, st.st_size))
            if T_RUN <= st.st_mtime < T_BOOT:
                win.append((p, st.st_mtime, st.st_size))
groups = {}
for p, m, s in win:
    rel = os.path.relpath(p, UE)
    key = os.sep.join(rel.split(os.sep)[:3])
    g = groups.setdefault(key, [0, 0, 0, 0.0])
    g[0] += 1
    g[1] += s
    g[2] += 1 if s == 0 else 0
    g[3] = max(g[3], m)
for k, (n, s, z, m) in sorted(groups.items()):
    print(f"   {k:<60} {n:>5} 件  {s / 1e6:9.2f} MB  サイズ0={z}  最終 {ts(m)}")
print(f"*.tmp（UE の木・Content 以外）: {len(tmp_any)} 件",
      *[f"\n   {ts(m)}  {s:>10}  {os.path.relpath(p, UE)}" for p, m, s in sorted(tmp_any, key=lambda x: -x[1])[:20]])
gl = os.path.join(os.environ.get("LOCALAPPDATA", ""), "UnrealEngine", "Common", "DerivedDataCache")
if os.path.isdir(gl):
    n = z = 0
    for dp, dn, fn in os.walk(gl):
        for f in fn:
            try:
                st = os.stat(os.path.join(dp, f))
            except OSError:
                continue
            if T_RUN <= st.st_mtime < T_BOOT:
                n += 1
                z += 1 if st.st_size == 0 else 0
    print(f"共有 DDC（{gl}）: 窓に書かれた {n} 件 / うちサイズ 0 = {z}")
else:
    print("共有 DDC: なし")

# ------------------------------------------------------------------ D
print("=" * 20, "D. 設定 ini")
for p in sorted(glob.glob(os.path.join(UE, "Config", "*.ini")) +
                glob.glob(os.path.join(UE, "Saved", "Config", "**", "*.ini"), recursive=True)):
    b = open(p, "rb").read()
    print(f"   {ts(os.path.getmtime(p))}  {len(b):>7}  NUL={b.count(0)}  {os.path.relpath(p, UE)}")

# ------------------------------------------------------------------ E
print("=" * 20, "E. cpp_src ↔ UE の Source / DLL")
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
DST = os.path.join(UE, "Source", "XGear5")
same = diff = miss = 0
dlist = []
newest_dst = 0.0
for f in sorted(os.listdir(SRC)):
    if not f.endswith((".h", ".cpp")):
        continue
    sp, dp_ = os.path.join(SRC, f), os.path.join(DST, f)
    if not os.path.exists(dp_):
        miss += 1
        dlist.append(f + "（UE 側に無い）")
        continue
    newest_dst = max(newest_dst, os.path.getmtime(dp_))
    if open(sp, "rb").read() == open(dp_, "rb").read():
        same += 1
    else:
        diff += 1
        dlist.append(f)
bcs_s, bcs_d = os.path.join(os.path.dirname(SRC), "XGear5.Build.cs"), os.path.join(DST, "XGear5.Build.cs")
bcs = (open(bcs_s, "rb").read() == open(bcs_d, "rb").read()) if os.path.exists(bcs_s) and os.path.exists(bcs_d) else "片側なし"
dll = os.path.join(UE, "Binaries", "Win64", "UnrealEditor-XGear5.dll")
print(f"   一致 {same} / 違う {diff} / UE 側に無い {miss}  {dlist[:10]}  Build.cs 一致={bcs}")
print(f"   UE 側 Source の最終書き込み {ts(newest_dst)} / DLL {ts(os.path.getmtime(dll))}")

# ------------------------------------------------------------------ F
print("=" * 20, "F. 受領書 JSON")
for p in sorted(glob.glob(os.path.join(xc.RECEIPT_DIR, "*.json"))):
    try:
        r = json.load(open(p, encoding="utf-8"))
        st = f"OK schema={r.get('schema')} 成果物 {len(r.get('artifacts') or {})}"
    except Exception as e:  # noqa: BLE001
        st = f"🔴 読めない {e!r}"
    print(f"   {ts(os.path.getmtime(p))}  {os.path.basename(p):<40} {st}")
print("END")
