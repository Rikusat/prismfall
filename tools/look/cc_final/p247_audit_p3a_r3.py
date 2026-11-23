# -*- coding: utf-8 -*-
"""p247 — 監査 β P3a の 3 巡目（net_audit_beta_p3a_r3.md・破っている 0）の「後で」の直し:
   L-3 露出の倍率の変わり目を「控えの差」で拾っていた = 同じフレームで先に別の所が控えを書き換えると、材の表（MPC）への即書きが飛ぶ
       → 材の表へ最後に書いた値を別に控えて比べる
   L-7 文言（xgear.CCFxP1 の注に 16 の位・content 22 の注に v26）
   py -3 -X utf8 tools/look/cc_final/p247_audit_p3a_r3.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("\t\tconst float ExpK0 = GExpKCached;\n"
     "\t\tif (!FMath::IsNearlyEqual(ExpK0, ExpKImpl(W), 1e-3f)) { LastMpc = -100.f; PushTeamColors(W); }\n",
     "\t\tstatic float ExpKPushed = -1.f;   // p247（監査 3 巡目 L-3）: 材の表へ最後に書いた値（控えの差で比べると、先に別の所が控えを書き換えた時に飛ぶ）\n"
     "\t\tconst float ExpKNow = ExpKImpl(W);\n"
     "\t\tif (!FMath::IsNearlyEqual(ExpKPushed, ExpKNow, 1e-3f)) { LastMpc = -100.f; PushTeamColors(W); ExpKPushed = ExpKNow; }\n"),
])
edit(os.path.join(X, "XGearCCCfg.h"), [
    ("/ 4 機体の色分け / 8 スキル = 8 は予約）", "/ 4 機体の色分け / 8 スキル = 8 は予約 / 16 素材つきの版〔爆発のコマ送り・弾の尾・機体の部品〕= 既定は切）"),
])
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v26"   # v24 = ', 'VER = "v26"   # v26 = p246（爆発を濃く短く・Kill3 の粒）/ v24 = '),
])
print("p247 ok")
