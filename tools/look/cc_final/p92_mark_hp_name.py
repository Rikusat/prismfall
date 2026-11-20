# -*- coding: utf-8 -*-
"""p91 の続き: 印の付いた敵の HP の欄の名前を FXGearCCMark::HP → TargetHP へ。
   名指し = 監査の道具の N-1（サーバーだけが書く値 = 機体の HP は規則のファイルだけ）が XGearCCTeamState.cpp の `M.HP = H` を機体の HP の書き込みと読んだ。
   別の値なので名前で分ける（許すファイルを広げると、器のファイルで機体の HP を書いても見張れなくなる）。"""
import io
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCTeamState.h"), [
    ("	UPROPERTY() int32 HP = -1;         // 🔴 印の付いた敵の HP", "	UPROPERTY() int32 TargetHP = -1;   // 🔴 印の付いた敵の HP"),
])
fix(os.path.join(X, "XGearCCTeamState.cpp"), [
    ("{ if (M.Target == P && Now < M.EndTime) { return M.HP; } }", "{ if (M.Target == P && Now < M.EndTime) { return M.TargetHP; } }"),
    ("		if (M.HP != H) { M.HP = H; }\n", "		if (M.TargetHP != H) { M.TargetHP = H; }\n"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
n = 0
for r in reg["replicated"]:
    if "FXGearCCMark::HP" in r.get("note", ""):
        r["note"] = r["note"].replace("FXGearCCMark::HP", "FXGearCCMark::TargetHP")
        n += 1
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry（書き換えた行 %d）" % n)
print("ok p92")
