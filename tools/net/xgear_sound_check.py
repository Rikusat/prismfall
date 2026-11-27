#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_sound_check.py — 仮の音（docs/89 §9・段 6 ④-e）を 3 本のランで確かめる。
   ① 試し（--test）= xgear.CCSoundTest 1: 名前の表 33 を順に鳴らす → 33 / 33 を鳴らした・33 の波形を生成した（オーディオスレッドで振幅 > 0.001）・受け口なし 0
   ② 試合（--match）= 導線の台本（xgear.ShellCCTest + xgear.CCFlowRig 2）: 状態の変わり目で鳴る = 自機の弾・スキル（Q）・秒読み・終盤の予告・橋・勝ち / 負け・画面の決定
   ③ 陰性対照（--neg-run）= 台本 20 + xgear.CCSoundLog 1: 他の機体の弾が撃たれても、弾の音は鳴らない（自機の弾 0 のラン）
   🔴 2026-11-24（Ric の指示 7〜9）: 下の T1 / ② は前の入口（PRISMFALL のタイトル → モード選択 → CORE CONQUEST）の台本 = `--field f2` を明示した
      （xgear_ready.py の既定がハローベイスン + CC のタイトルになった = 明示しないと CC のタイトルが起動して台本の口〔xgear.ShellSettingsTest・ShellCCTest〕が押されない）。
      CC の入口の設定の画面は導線のゲート（tools/net/xgear_flow_check.py の「設定」の段）が見る。前の入口のゲートは回すのを止めた（tools/look/beta/board/GATES.md）。
   回し方:
     ① SHOTS="2" bash tools/look/cc_final/run_meas.sh snd1 40 "xgear.CCSoundTest 1"
     ② MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 130 --shots 2 --force-attack 0 \
            --exec-extra "xgear.ShellCCTest 5, xgear.CCFlowRig 2, xgear.CCMatchSec 90, xgear.CCEndgameSec 60"   → flow4.log
     ③ SHOTS="2" bash tools/look/cc_final/run_meas.sh snd20 24 "xgear.CCMatch 1, xgear.CCRuleTest 20, xgear.CCPreSec 4, xgear.CCSoundLog 1"
     py -3 -X utf8 tools/net/xgear_sound_check.py --test snd1.log --match flow4.log --neg-run snd20.log
   陰性対照（道具）: --neg = ③ のログの「他の機体の弾」の 1 行を「自機の弾」に書き換えた写し（鳴らした行は足さない）で ❌ になる事を確かめる。"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

RE_CNT = re.compile(r"\[CC-SOUND\] (.+?): 鳴らした 合計 (\d+)（種類 (\d+) / (\d+)）・波形を生成した種類 (\d+)・差し替えで鳴らした (\d+)・受け口なし (\d+)(?:・他の機体の弾（鳴らさない）(\d+))? ｜(.*)$")


def rd(path):
    return io.open(path, encoding="utf-8", errors="replace").read().splitlines()


def counts(lines, why):
    ms = [RE_CNT.search(l) for l in lines]
    ms = [m for m in ms if m and m.group(1).startswith(why)]
    if not ms:
        return None
    m = ms[-1]
    per = dict((k, int(v)) for k, v in re.findall(r"(\w+)=(\d+)", m.group(9)))
    return {"tot": int(m.group(2)), "kinds": int(m.group(3)), "all": int(m.group(4)), "gen": int(m.group(5)), "asset": int(m.group(6)),
            "nosink": int(m.group(7)), "other": int(m.group(8) or 0), "per": per}


def neg_rows(lines):
    mine = sum(1 for l in lines if "[CC-SOUND-SHOT] 自機の弾" in l)
    other = sum(1 for l in lines if "[CC-SOUND-SHOT] 他の機体の弾" in l)
    snd = sum(1 for l in lines if re.search(r"\[CC-SOUND\] shot_\w+（", l))
    return mine, other, snd


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def main():
    R = []
    if "--neg" in sys.argv:
        L = rd(arg("--neg-run"))
        i = next((k for k, l in enumerate(L) if "[CC-SOUND-SHOT] 他の機体の弾" in l), None)
        if i is None:
            print("[SOUND-CHECK] 陰性対照 🔴 書き換える行が無い")
            return 1
        L[i] = L[i].replace("他の機体の弾 = 鳴らさない", "自機の弾 = 鳴らす")
        mine, other, snd = neg_rows(L)
        ok = not (snd == mine)
        print("[SOUND-CHECK] 陰性対照（他の機体の弾の 1 行を自機の弾に書き換えた写し）%s ｜ 自機の弾 %d・弾の音 %d" % ("✅ 名指しした" if ok else "🔴 見逃した", mine, snd))
        return 0 if ok else 1
    if arg("--test"):
        c = counts(rd(arg("--test")), "試し")
        n = sum(1 for l in rd(arg("--test")) if "[CC-SOUND-TEST]" in l)
        A = c["all"] if c else 33   # 🔴 β 音の作り直し（2026-11-28）: 前の音 = 33 / 新しい音 = 一発の音の数（ループを除く）= 行の中の数を読む
        R.append((n == A, "① 試しで名前の表を順に鳴らした", "%d / %d 行" % (n, A)))
        R.append((c is not None and c["kinds"] == c["all"] == A, "① 鳴らした種類 = 名前の表の全部", "未測定" if c is None else "%d / %d" % (c["kinds"], c["all"])))
        R.append((c is not None and c["gen"] == A, "① 波形を生成した種類（前 = 合成の振幅 > 0.001 / 新 = 資産で鳴らした）= 全部", "未測定" if c is None else "%d" % c["gen"]))
        R.append((c is not None and c["nosink"] == 0, "① 受け口なし = 0", "未測定" if c is None else "%d" % c["nosink"]))
    if arg("--match"):
        c = counts(rd(arg("--match")), "試合の終わり")
        per = c["per"] if c else {}
        need = [("shot_operator", 1, "自機の弾（台本の左クリック）"), ("scan", 1, "自機のスキル（台本の Q = リコンスキャン）"), ("countdown", 5, "秒読み"),
                ("endgame_warn", 1, "終盤の予告"), ("bridge", 1, "橋"), ("confirm", 1, "画面の決定（ロールを選んだ）")]
        for k, lo, name in need:
            R.append((per.get(k, 0) >= lo, "② 試合で鳴った: %s" % name, "%s=%d（≥ %d）" % (k, per.get(k, 0), lo)))
        R.append((per.get("win", 0) + per.get("lose", 0) == 1, "② 試合の終わりに 勝ち / 負け のどちらか 1 回", "win=%d lose=%d" % (per.get("win", 0), per.get("lose", 0))))
        R.append((c is not None and c["gen"] == c["kinds"], "② 鳴らした種類の全部が波形になった", "未測定" if c is None else "%d / %d" % (c["gen"], c["kinds"])))
    if arg("--neg-run"):
        mine, other, snd = neg_rows(rd(arg("--neg-run")))
        R.append((other >= 1, "③ 証人: 他の機体が撃った（台本 20）", "%d 発" % other))
        R.append((mine == 0 and snd == 0, "③ 陰性対照: 他の機体の弾では弾の音が鳴らない", "自機の弾 %d・弾の音 %d" % (mine, snd)))
    for ok, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[SOUND-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if (ng == 0 and R) else 1


if __name__ == "__main__":
    sys.exit(main())
