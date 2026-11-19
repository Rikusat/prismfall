#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_guard.py — CORE CONQUEST で PRISMFALL の規則（docs/78 §3.0 の ③）が走っていないことを、ログから確かめる。

  py -3 tools/xgear_cc_guard.py --cc <CC のランの UE ログ> --f2 <F-2（PRISMFALL）のランの UE ログ> [--write]

  作り（REPORT_C1 §2.2 の案 → C-2 で実装）:
    ① クラス  基底の GameMode が両方のモードで出す [CLASS-CENSUS]（クラス名が XGear で始まるアクタの個数）を読む。
              CC のログに出てよいクラスは許可表（下の CC_CLASSES）だけ。それ以外が 1 体でも居れば 🔴。
    ② タグ    LogTemp の行頭の [タグ] を数える。CC が出してよいタグは許可表（下の CC_TAGS）だけ。
              「PRISMFALL の規則のタグ」は手で書かない: F-2 のログに出たタグから許可表を引いた残り = それが CC で 0 行であること。
    ③ 自転    [SPIN-CHK]（胴体が箱に対して回った量）が CC で 0°・F-2 で 0° でないこと。
  🔴 陰性対照 = F-2 のログ。同じ計器が F-2 で 0 でないことが、CC の 0 が「数えていない」でないことの証人（docs/56）。
     F-2 のログが無い / F-2 でも 0 の行は「証人なし」と書く（合格にしない）。
  --write で、引き算で出たタグの表を data/guard_tags_cc.txt に書く（CC のゲート表が、F-2 のログ無しで同じ検査を回すため）。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAGS_FILE = os.path.join(REPO, "data", "guard_tags_cc.txt")

# CC のマップに居てよい XGear* のアクタ（これ以外は ③ の持ち込み）
CC_CLASSES = {"XGearCCTeamState", "XGearCCDrone", "XGearCCWall", "XGearCCGameMode", "XGearCCPawn", "XGearCCHUD", "XGearShell",
              # 🔴 完成フェーズ 段 1（docs/86 §2）: 規則の器と手元の見えの置き場（CC のクラス = 名前が XGearCC で始まる物を 1 つずつ足す）
              "XGearCCGameState", "XGearCCPlayerState", "XGearCCPlayerController", "XGearCCBoardView",
              "XGearCCCombatView"}   # 段 3: 見せ弾（手元だけ）
# CC のランが出してよいタグ（CC 自身 + 全モード共通の計器・シェル・世界の見え）
#   🔴 L-A（2026-11-08）: [LA]・[LA-*] = 参照動画の見えの層（docs/80 = 全モード共通の世界の見え = LOOK- と同じ類）。PRISMFALL の規則のタグではない
#      （足す前のゲートで ❌「許可表の外のタグ: LA×1, LA-C168×1, LA-MAT×1, LA-SKY×1, LA-TRAIL×…」= 新盤面の全段の 1 本目）
CC_TAGS_EXACT = {"CC", "CLASS-CENSUS", "SPIN-CHK", "SMOKE", "SHELL", "STAGE-LIST", "STAGE-SELECT", "PRAC-STAGE",
                 "PRAC-LIGHT", "PRACTICE", "HUD-PX", "VFX", "PLATFORM", "SETTINGS", "LA", "LB", "LC", "GTPROBE"}
#   L-B（2026-11-12）: [LB]・[LB-*] = 盤面 B の描画と質感の層（docs/82 = L-A と同じ類・PRISMFALL の規則のタグではない）
#      （足す前のゲートで ❌「許可表の外のタグ: LB×1, LB-ATMOS×1, LB-CRYSTAL×1, LB-GEM×2, LB-LIGHTS×1, LB-MAT×1, LB-MPC×1, LB-SHADOW×1, LB-STAGE2×2」= 新盤面の全段の 1 本目）
#   L-C 段 C（2026-11-15）: [LC] = 軽くするための描画の設定の読み戻し（全モード共通の世界の見え）・[GTPROBE]・[GTPROBE-*] = ゲームスレッドの計測の口（xgear.GTProbe 1 のときだけ出る計器）。PRISMFALL の規則のタグではない
#      （足す前のゲートで ❌「許可表の外のタグ: LC×1」= 新盤面の全段の 1 本目・2026-11-15）
CC_TAGS_PREFIX = ("CC-", "LOOK-", "PERF", "VIS-", "LA-", "LB-", "GTPROBE-")
# [SHOT] は 2 つの意味を持つ: 計測のハーネスの自動スクリーンショット（全モード共通）と、PRISMFALL のショット（弾）。中身で分ける
SHOT_HARNESS = re.compile(r"\[SHOT\] (armed|t=)")

TAG_RE = re.compile(r"LogTemp: (?:Warning: |Error: |Display: )?\[([^\]\s]{1,28})\]")
CENSUS_RE = re.compile(r"\[CLASS-CENSUS\] t=(\d+)s map=(\S+) gm=(\S+) ｜ .*?｜ (.*)$")
SPIN_RE = re.compile(r"\[SPIN-CHK\].*機体 (\d+) 機 ｜ .*自機 (-?[\d.]+)° / 全機の最大 (-?[\d.]+)° / 1° を超えた機体 (\d+) 機")

# Ric の指定（C-2）: 王・PE・執行・自転・バルーン・EVO が 1 件も生まれない。クラス名とタグの正規表現で組にする
GROUPS = [
    ("王（蓋・宝珠・冠持ち・ルナ）", r"^XGearKing|^XGearCrownbearer|^XGearLunaMater", r"KING|^LID|GATE|^EYE|LUNA|CROWN|RIFT"),
    ("PE", r"^XGearMob$", r"^PE$|^PE-|MOB|NEST|^ECO|SPAWN-ECON|^APE"),
    ("執行（ガーディアン）", r"^XGearWarden$", r"^B3$|EXEC|^GRD|WARDEN|^KILL"),
    ("バルーン・捕獲（ドローン・ネット）", r"CaptureDrone|CaptureNet", r"BALLOON|DRONE|^NET"),
    ("EVO", r"^$", r"^EVO"),
    ("PRISMFALL の機体（回転体）", r"^XGearPawn$", r"^CLASH|^RPM|^GEARAXIS|^STALL"),
]


def tag_allowed(tag, line):
    if tag == "SHOT":
        return bool(SHOT_HARNESS.search(line))
    return tag in CC_TAGS_EXACT or tag.startswith(CC_TAGS_PREFIX)


def read(path):
    classes, tags, spin, n = {}, {}, None, 0
    maps = set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            n += 1
            m = CENSUS_RE.search(ln)
            if m:
                maps.add("%s/%s" % (m.group(2), m.group(3)))
                for part in m.group(4).strip().split(" / "):
                    q = part.strip().rsplit(" ", 1)
                    if len(q) == 2 and q[1].isdigit():
                        classes[q[0]] = max(classes.get(q[0], 0), int(q[1]))
            m = SPIN_RE.search(ln)
            if m:
                spin = (int(m.group(1)), float(m.group(2)), float(m.group(3)), int(m.group(4)))
            m = TAG_RE.search(ln)
            if m:
                t = m.group(1)
                d = tags.setdefault(t, [0, 0])     # [許可表に入る行, 入らない行]
                d[0 if tag_allowed(t, ln) else 1] += 1
    return {"classes": classes, "tags": tags, "spin": spin, "lines": n, "maps": sorted(maps), "path": path}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cc", required=True)
    ap.add_argument("--f2", default="")
    ap.add_argument("--write", action="store_true", help="引き算で出たタグの表を data/guard_tags_cc.txt に書く")
    a = ap.parse_args()
    cc = read(a.cc)
    f2 = read(a.f2) if a.f2 else None
    bad, nowit = 0, 0
    W = 112
    print("=" * W)
    print("[CC-GUARD] CC のログ: %s（%d 行・%s）" % (a.cc, cc["lines"], ", ".join(cc["maps"]) or "🔴 [CLASS-CENSUS] 無し"))
    print("[CC-GUARD] 陰性対照（F-2）: %s" % ("%s（%d 行・%s）" % (a.f2, f2["lines"], ", ".join(f2["maps"])) if f2 else "🔴 無し = 証人なし"))
    if not cc["classes"]:
        print("🔴 CC のログに [CLASS-CENSUS] が無い = 測っていない")
        return 2
    if "XGearCCGameMode" not in cc["classes"]:
        print("🔴 CC のログの GameMode が XGearCCGameMode でない = CORE CONQUEST のランではない")
        return 2

    # ---- ① クラス ----
    print("-" * W)
    print("① クラス（XGear で始まるアクタの個数。許可表 = %s）" % " / ".join(sorted(CC_CLASSES)))
    allc = sorted(set(cc["classes"]) | set(f2["classes"] if f2 else {}))
    print("   %-26s | F-2（陰性対照）| CC | 判定" % "クラス")
    viol = []
    for c in allc:
        nf = f2["classes"].get(c, 0) if f2 else None
        nc = cc["classes"].get(c, 0)
        ok = (nc == 0) or (c in CC_CLASSES)
        if not ok:
            viol.append(c)
        print("   %-26s | %-14s | %2d | %s" % (c, "—" if nf is None else nf, nc,
                                               ("許可表" if c in CC_CLASSES else "✅ 0 体") if ok else "🔴 CC に居る"))
    f2_other = sum(v for k, v in (f2["classes"].items() if f2 else []) if k not in CC_CLASSES)
    print("   → CC: 許可表の外のクラス %d 種 %s ｜ F-2: 許可表の外のアクタ %s 体 %s"
          % (len(viol), "✅" if not viol else "🔴 " + ", ".join(viol),
             f2_other if f2 else "—", "（証人あり = この計器は PRISMFALL のクラスを数えられる）" if f2_other else "🔴 証人なし"))
    bad += len(viol)
    nowit += 0 if f2_other else 1

    # ---- ② タグ ----
    print("-" * W)
    cc_out = {t: v[1] for t, v in cc["tags"].items() if v[1] > 0}
    print("② タグ（LogTemp の行頭の [タグ]）: CC のログ %d 種 ｜ うち許可表の外 %d 種 %s"
          % (len(cc["tags"]), len(cc_out), "✅" if not cc_out else "🔴 " + ", ".join("%s×%d" % kv for kv in sorted(cc_out.items()))))
    bad += len(cc_out)
    rule = {}
    if f2:
        rule = {t: v[1] for t, v in f2["tags"].items() if v[1] > 0}
        tot_f2 = sum(rule.values())
        hit = {t: cc["tags"][t][1] for t in rule if t in cc["tags"] and cc["tags"][t][1] > 0}
        print("   PRISMFALL の規則のタグ = F-2 のログのタグ %d 種 − 許可表 = **%d 種・%d 行**（引き算の結果。手で書いていない）"
              % (len(f2["tags"]), len(rule), tot_f2))
        top = sorted(rule.items(), key=lambda kv: -kv[1])
        print("   多い順: " + " / ".join("%s %d" % kv for kv in top[:24]) + (" / …（残り %d 種）" % (len(top) - 24) if len(top) > 24 else ""))
        print("   → その %d 種が CC のログに出た行数: **%d 行** %s"
              % (len(rule), sum(hit.values()), "✅" if not hit else "🔴 " + ", ".join("%s×%d" % kv for kv in hit.items())))
        nowit += 0 if tot_f2 else 1
    else:
        print("   🔴 F-2 のログが無い = PRISMFALL の規則のタグの表を作れない（証人なし）")
        nowit += 1

    # ---- Ric の指定の 6 組 ----
    print("-" * W)
    print("③ 組ごと（C-2 の指定: 王・PE・執行・自転・バルーン・EVO が 1 件も生まれない）")
    print("   %-34s | F-2: クラスの体数 / タグの行数 | CC: クラス / タグ | 判定" % "組")
    for name, cre, tre in GROUPS:
        def tot(d):
            ncl = sum(v for k, v in d["classes"].items() if cre != "^$" and re.search(cre, k))
            ntg = sum(v[0] + v[1] for k, v in d["tags"].items() if re.search(tre, k) and not k.startswith(CC_TAGS_PREFIX) and k not in CC_TAGS_EXACT)
            return ncl, ntg
        c1, c2 = tot(cc)
        f1, f2n = tot(f2) if f2 else (None, None)
        ok = (c1 == 0 and c2 == 0)
        wit = f2 is not None and (f1 + f2n) > 0
        bad += 0 if ok else 1
        nowit += 0 if wit else 1
        print("   %-34s | %-30s | %4d / %-4d      | %s%s"
              % (name, "—" if f2 is None else "%d / %d" % (f1, f2n), c1, c2, "✅ 0" if ok else "🔴 CC に在る",
                 "" if wit else " ｜ 🔴 証人なし（F-2 でも 0 = この長さのランでは生まれていない）"))
    sc, sf = cc["spin"], (f2["spin"] if f2 else None)
    if sc:
        ok = sc[2] <= 0.5
        wit = sf is not None and sf[2] > 1.0
        bad += 0 if ok else 1
        nowit += 0 if wit else 1
        print("   %-34s | %-30s | 最大 %.1f°（%d 機）| %s%s"
              % ("自転（胴体が箱に対して回った量）", "—" if not sf else "最大 %.1f°（%d 機中 %d 機が 1° 超）" % (sf[2], sf[0], sf[3]),
                 sc[2], sc[0], "✅ 0°" if ok else "🔴 回っている", "" if wit else " ｜ 🔴 証人なし"))
    else:
        print("   自転: 🔴 CC のログに [SPIN-CHK] が無い = 測っていない（11 秒より短いラン）")
        bad += 1

    if a.write and f2 and rule:
        with open(TAGS_FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# data/guard_tags_cc.txt — PRISMFALL の規則のタグ（CORE CONQUEST のログに 0 行であるべきもの）。🔴 生成物・手で直さない\n")
            fh.write("#   作り方: py -3 tools/xgear_cc_guard.py --cc <CC のログ> --f2 <F-2 のログ> --write\n")
            fh.write("#   = F-2（PRISMFALL）のランのログに出た LogTemp のタグから、CC が出してよいタグ（tools/xgear_cc_guard.py の許可表）を引いた残り。\n")
            fh.write("#   右の数 = その F-2 のランでの行数（証人 = この表のタグは実際に出る）。CC のゲート表（xgear_gate_table.py --mode cc）が読む。\n")
            fh.write("# source | %s | %s | %d 種 %d 行\n" % (os.path.basename(a.f2), time.strftime("%Y-%m-%d %H:%M"), len(rule), sum(rule.values())))
            for t, v in sorted(rule.items()):
                fh.write("%s|%d\n" % (t, v))
        print("-" * W)
        print("   → %s に %d 種を書いた" % (os.path.relpath(TAGS_FILE, REPO).replace(os.sep, "/"), len(rule)))
    print("-" * W)
    print("[CC-GUARD] %s%s" % ("✅ CC に PRISMFALL の規則のクラス・タグ・自転は 0" if bad == 0 else "🔴 CC に在る %d 件" % bad,
                              "" if nowit == 0 else " ｜ 🔴 証人なし %d 件（合格にしない = F-2 のランを長くするか、その規則を起こして取り直す）" % nowit))
    print("=" * W)
    return 0 if (bad == 0 and nowit == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
