#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_decoy_check.py — 影分身が敵のクライアントから見分けられない事を確かめる（docs/86 §6 の表の 1 行目・T6 の一部）。2 つの計器を読む:
   ① サーバーの [CC-DECOY-REP]（監査 段 4 波 4 B-1）= 分身が出て 0.3 秒後に、本物と分身の「敵に届く欄」を全部（エンジンの欄も）比べた行。
      名札の欄（同じであるべき）の違い = 0 がゲート。動きの欄（状態の旗・帯・ブーストの旗 = 行動で変わる）の違いは数を出すだけ（R-4 = Ric の判定）。
   ② クライアント（手元 = 敵のチーム）の [CC-SKILLV]（xgear.CCSkillProbe 1）の「敵のジャマーに見える機体 m（欄の種類 k）・敵チーム c」。
      🔴 ② だけでは証拠にならない（比べる欄が 4 つ = 構造上同じ = 監査 波 4 B-1 の指摘）。① と組で読む。

   回し方（bot のジャマー = 形 A の台本 15）:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 40 --lag 100 --jitter 10 \
         --client-exec "xgear.CCSkillProbe 1" --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 15, xgear.CCPreSec 6" --out C:/xgear_tools/t4/decoy_bot
     py -3 -X utf8 tools/net/xgear_decoy_check.py C:/xgear_tools/t4/decoy_bot
   人のジャマー（入った機体 = ジャマー・手元の Q で分身）= ① だけ:
     … --client-exec "xgear.CCSkillProbe 1, xgear.CCNetAutoSkill 1" --server-exec "xgear.CCMatch 1, xgear.CCRole 4, xgear.CCPreSec 6" … → --rep-only
   陰性対照: --server-exec に xgear.CCDecoyTell 1（分身の HP の上限を 1 にする）を足したランは ① が MaxHP を名指しし、② は種類 ≥ 2 の行が出る（--expect-off）。
     直す前のビルドのログ（C:/xgear_tools/t4/pre_decoy_bot・pre_decoy_human）も ① が名指しする（--expect-off --rep-only）。"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_ROW = re.compile(r"\[CC-SKILLV\] t=([-0-9.]+) .*敵チーム (\d+) ｜.*機体 (\d+)・敵のジャマーに見える機体 (\d+)（欄の種類 (\d+)）")
RE_REP = re.compile(r"\[CC-DECOY-REP\] t=([-0-9.]+) 分身 (\S+)（元 (\S+)・(人|bot)・ロール (\d+)）: 比べた欄 名札 (\d+)・動き (\d+)（持ち主だけ・再生だけで除いた (\d+)・.*?）｜ 違う名札の欄 (\d+): (.*?) ｜ 違う動きの欄 (\d+): (.*?)(?: ｜ 速さの倍率 本物 ([0-9.]+)・分身 ([0-9.]+))?$")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    rep_only = "--rep-only" in sys.argv
    made = sum(1 for ln in io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace") if re.search(r"\[CC-SKILL\] t=[-0-9.]+ 影分身 XGear", ln))
    reps = []
    for ln in io.open(os.path.join(d, "server.log"), encoding="utf-8", errors="replace"):
        m = RE_REP.search(ln.rstrip())
        if m:
            g = m.groups()
            reps.append(dict(t=float(g[0]), who=g[3], role=int(g[4]), nid=int(g[5]), nmove=int(g[6]), nskip=int(g[7]), did=int(g[8]), id_names=g[9].strip(), dmove=int(g[10]), move_names=g[11].strip()))
    rows = []
    if not rep_only:
        for ln in io.open(os.path.join(d, "client.log"), encoding="utf-8", errors="replace"):
            m = RE_ROW.search(ln)
            if m:
                rows.append(dict(t=float(m.group(1)), foe=int(m.group(2)), npawn=int(m.group(3)), jam=int(m.group(4)), kinds=int(m.group(5))))
    id_bad = [r for r in reps if r["did"] > 0]
    id_names = sorted(set(n for r in id_bad for n in r["id_names"].split("・") if n and n != "—"))
    mv_names = sorted(set(n for r in reps if r["dmove"] > 0 for n in r["move_names"].split("・") if n and n != "—"))
    with_dec = [r for r in rows if r["jam"] >= 2]
    multi = [r for r in rows if r["kinds"] >= 2]
    foe_max = max((r["foe"] for r in rows), default=-1)
    print("[DECOY-CHECK] %s ｜ サーバー: 影分身を出した %d 回・欄を比べた分身 %d（元 = %s）｜ 手元の行 %d" % (
        d, made, len(reps), "・".join(sorted(set(r["who"] for r in reps))) or "—", len(rows)))
    print("  名札の欄が違った分身 %d（欄 = %s）・動きの欄が違った分身 %d（欄 = %s）" % (len(id_bad), "・".join(id_names) or "—", sum(1 for r in reps if r["dmove"] > 0), "・".join(mv_names) or "—"))
    if "--expect-off" in sys.argv:
        ok_rep = len(id_bad) > 0
        ok_cli = rep_only or len(multi) > 0
        print("[DECOY-CHECK] 陰性対照 %s ① 名札の欄の違いを名指し %s（%s）%s" % (
            "✅" if (ok_rep and ok_cli) else "🔴", "した" if ok_rep else "しなかった", "・".join(id_names) or "—",
            "" if rep_only else (" / ② 欄の種類 ≥ 2 の行 %d" % len(multi))))
        return 0 if (ok_rep and ok_cli) else 1
    R = [
        (len(reps) >= 3, "① 敵に届く欄を全部比べた分身の数 ≥ 3", "%d" % len(reps)),
        (bool(reps) and min(r["nid"] for r in reps) >= 10, "① 比べた名札の欄の数（エンジンの欄を含む）≥ 10 = 比べが空振りしていない（持ち主だけ・再生だけで除いた欄は別に数える）",
         "最小 %d・除いた %s・名札 + 除いた = %s" % (min(r["nid"] for r in reps) if reps else -1, sorted(set(r["nskip"] for r in reps)), sorted(set(r["nid"] + r["nskip"] for r in reps)))),
        (bool(reps) and not id_bad, "① 名札の欄の違い = 0（全部の分身で）", "%d 体（%s）" % (len(id_bad), "・".join(id_names) or "—")),
    ]
    if not rep_only:
        R += [
            (made >= 3, "影分身を出した回数（サーバー）≥ 3", "%d" % made),
            (len(rows) >= 100, "② 手元の行 ≥ 100", "%d" % len(rows)),
            (foe_max == 0, "② 敵の器（味方だけに配る器）は手元に届かない（最大の数 0）", "%d" % foe_max),
            (len(with_dec) >= 20, "② 分身が出ている行（敵のジャマーに見える機体 ≥ 2）≥ 20 = 分身が手元に届いている証人", "%d" % len(with_dec)),
            (bool(with_dec) and not multi, "② 欄の種類が 2 以上の行（見分けられる）= 0", "%d" % len(multi)),
        ]
    for ok, name, got in R:
        print("  %s %s ｜ 実測 %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[DECOY-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
