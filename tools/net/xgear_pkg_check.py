#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""xgear_pkg_check.py — 🔴 PKG1（Ric 2026-12-17 決定・2026-12-18 依頼）: **梱包の中身のゲート (a)** = 梱包に要る物の一覧と、梱包の中身を照合する。UE を起こさない（UnrealPak の一覧だけ・数秒）。

  py -3 -X utf8 tools/net/xgear_pkg_check.py --stage <stage の Windows の置き場> [--rec <開発の版の計器の CSV> ...] [--gate]

梱包の中身 = stage の Paks の中の一覧（UnrealPak <pak> -List と -ListContainer=<utoc>）。🔴 Saved/Cooked ではない（LOAD1 の xgear_cook_check.py は焼いた物の置き場を見ていた
  = 梱包に入ったかは見ていなかった。生のファイルは焼いた物の置き場に元から出ない）。

要る物の一覧（どれも梱包の設定の ini からは作らない = 設定と独立）:
  A 生のファイル     = C++ が FPaths::ProjectContentDir() / … で読む物（.txt・.ttf。資産ではない = Cook されない・既定では梱包に入らない）。
                      名前 = その 1 個 / 置き場 = 元の置き場の中の全部（写し）。エンジンの物（EngineContentDir）も同じ。
  B 資産（コードの字）= CC の C++（XGearCC*・XGearShell・XGearPlatform）の "/Game/…" の字。
                      名前そのまま = その資産 / 置き場 = 元の置き場の中の全部 / 書式つき（%s・%d）= 型に合う元の資産と置き場の全部。
                      型が広すぎる物（/Game/XGear/AI/%s）= 機体の表 cc_gears.gen.txt の鍵で開く。型に合う元の資産が 0 = 🔴（黙って通さない）。
  C 資産（走らせた証人）= 開発の版のクライアントの計器（-XGearFrameRec=）の読み込みの行（L）。元に在る名前だけ。
  D マップ           = DefaultEngine.ini の GameDefaultMap（起動のマップ）。
  E この PC だけの道  = CC の C++ の "C:/…" の字（ほかの PC で読めない）= 1 つでも ❌。CC でない C++ の分は数と場所だけ出す。
🔴 元にも無い名前（「在れば使う」の試し）は欠けではない = 数だけ出す。
--gate = A〜E の欠けが 0 で rc 0。空振りの守り: 梱包の一覧が 1000 行より少ない / コードの字が 30 個より少ない / 生のファイルの読み口が 0 = 🔴 rc 1。
陰性対照 = BP185 で失敗した stage（C:\xgear_tools\load1\stage\Windows）= ❌ が出る事（REPORT_pkg1.md §2）。
"""
import argparse
import collections
import glob
import io
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CPP = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
PROJ = "C:/UE/XGear5"
SRC = PROJ + "/Content"
ENG = "C:/Program Files/Epic Games/UE_5.7/Engine"
UNREALPAK = ENG + "/Binaries/Win64/UnrealPak.exe"
CC_FILE = re.compile(r"^(XGearCC.*|XGearShell|XGearPlatform)\.(cpp|h)$")
BROAD = {"/Game", "/Game/XGear", "/Game/XGear/AI", "/Game/XGear/Maps"}   # 置き場ごとの写しにしない（広すぎる）= 下の決まりで開く
# 配らない物（Ric 2026-11-24 指示 7 = CORE CONQUEST・ハローベイスンだけを配る）。CC と PRISMFALL が同じ C++（XGearShell.cpp）に居る字 = 名前で除き、除いた数を出す（黙って除かない）
NOT_SHIPPED = [
    ("/Game/XGear/AI/SEN_CORE_KEEPER/", "PRISMFALL のタイトルの横切り（XGearShell.cpp・CC の入口 xgear.CCFront 1 は PRISMFALL のタイトルを通らない）"),
    ("/Game/XGear/Maps/XGear_F2", "PRISMFALL の正典マップ（XGearShell.cpp・配る版の Cook のマップはハローベイスンだけ）"),
]


# 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60 の 3c〜3e・台帳 C-395・C-408）: 配る版（旗 XGEAR_WITH_PROBE = 0）から外した字。
#   (字, 種類, 測る版に在るはずか)。開発の版だけの口（#if !UE_BUILD_SHIPPING）は製品の版のどちらにも無いはず。
DIST_CLOSED = [
    ("xgear.LA", "閉じた口", 1), ("xgear.LAParam", "閉じた口", 1), ("xgear.LASeq", "閉じた口", 1), ("xgear.LASeqSec", "閉じた口", 1),
    ("xgear.LASeqStart", "閉じた口", 1), ("xgear.LAClient", "閉じた口", 1), ("xgear.HighQuality", "閉じた口", 1),
    ("xgear.CCShotJitter", "閉じた口", 1), ("xgear.CCShotJitterDF", "閉じた口", 1), ("xgear.CCFxSet", "閉じた口", 1),
    ("xgear.CCLookDump", "外した計器", 1),
    ("xgear.CCProxyMotion", "閉じた口", 1),
    # 🔴 RI1 段 1: VFX の刷新の見えの組の口（配る版 = 0 に固定）と、見えだけを出す口（開発の版だけ）
    ("xgear.CCFxRi", "閉じた口", 1), ("xgear.CCWallThin", "閉じた口", 1),   # RI1 段 1c: 壁の白い筋の口
    ("xgear.CCFxPlain", "閉じた口", 1), ("xgear.CCFxPool", "閉じた口", 1), ("xgear.CCFxPoolKeep", "閉じた口", 1),   # VFX の外しの回: 仮の見え・効果の部品の上限と、印のために残す席
    ("xgear.CCFxR1", "閉じた口", 1), ("xgear.CCPanelAll", "閉じた口", 1), ("xgear.CCFxR1Skip", "外した計器", 1),   # VFX の本作成・1 回目: 新しい見え・だれでも踏める加速パネル / 描かない層（計器）
    ("xgear.CCRiDemo", "開発の版だけ", 0), ("xgear.CCRiDemoPin", "開発の版だけ", 0), ("xgear.CCRiDemoT", "開発の版だけ", 0), ("xgear.CCRiDemoLoop", "開発の版だけ", 0), ("xgear.CCRiDemoNeg", "開発の版だけ", 0), ("xgear.CCRiDemoFoe", "開発の版だけ", 0), ("xgear.CCRiDemoFwd", "開発の版だけ", 0), ("xgear.CCRiDemoFx", "開発の版だけ", 0), ("xgear.CCRiDemoOld", "開発の版だけ", 0), ("xgear.CCRiDemoAt", "開発の版だけ", 0), ("xgear.CCRiHealK", "開発の版だけ", 0),
    ("xgear.CCKillTest", "開発の版だけ", 0), ("xgear.CCKillTestFrom", "開発の版だけ", 0), ("xgear.CCKillTestNear", "開発の版だけ", 0),
    ("-XGearFrameRec=", "外した計器", 1), ("XGearExitSample", "外した計器", 1), ("XGearCvarWitness=", "外した計器", 1), ("XGearCvarWitnessLate=", "外した計器", 1),
    ("-XGearJoinAt=", "外した引数", 1), ("-XGearEntryCover=", "外した引数", 1), ("-XGearPreloadEarly=", "外した引数", 1),
    ("XGearNoSavedSettings", "外した引数", 1), ("XGearSettingsFile=", "外した引数", 1), ("XGearColorRoll", "外した引数", 1),
]
DIST_KEPT = ["-XGearJoin=", "XGearSlowExit"]   # 配る版にも残す字（同じ exe の中の陽性対照）


def run_list(args, out):
    with io.open(out, "w", encoding="utf-8", errors="replace") as fh:
        subprocess.run([UNREALPAK] + args, stdout=fh, stderr=subprocess.STDOUT, check=False)


def list_stage(stage, work):
    paks = stage + "/XGear5/Content/Paks"
    pak_files, io_pkgs, n_lines = set(), set(), 0
    os.makedirs(work, exist_ok=True)
    for p in sorted(glob.glob(paks + "/*.pak")):
        st = os.stat(p)
        out = os.path.join(work, "pak_%s_%d_%d.txt" % (os.path.basename(p), st.st_size, int(st.st_mtime)))
        if not os.path.exists(out):
            run_list([p.replace("/", "\\"), "-List"], out)
        for ln in io.open(out, encoding="utf-8", errors="replace"):
            m = re.search(r'Display: "([^"]+)" offset:', ln)
            if m:
                pak_files.add(m.group(1).lower())
                n_lines += 1
    for p in sorted(glob.glob(paks + "/*.utoc")):
        st = os.stat(p)
        out = os.path.join(work, "utoc_%s_%d_%d.csv" % (os.path.basename(p), st.st_size, int(st.st_mtime)))
        if not os.path.exists(out):
            run_list(["-ListContainer=" + p.replace("/", "\\"), "-csv=" + out.replace("/", "\\")], out + ".log")
        if not os.path.exists(out):
            continue
        for ln in io.open(out, encoding="utf-8", errors="replace"):
            c = [x.strip() for x in ln.split(",")]
            if len(c) > 4 and c[4].startswith("../../../"):
                f = c[4][len("../../../"):]
                n_lines += 1
                m = re.match(r"XGear5/Content/(.+)\.(uasset|umap)$", f)
                if m:
                    io_pkgs.add(("/Game/" + m.group(1)).lower())
                pak_files.add(f.lower())
    return pak_files, io_pkgs, n_lines


def src_index():
    """元の Content の資産（/Game/… の名前）と置き場。"""
    pk, dirs = {}, set()
    for root, _d, files in os.walk(SRC):
        rel = root.replace("\\", "/")[len(SRC):]
        dirs.add(("/Game" + rel).lower())
        for f in files:
            if f.endswith(".uasset") or f.endswith(".umap"):
                name = "/Game" + rel + "/" + f.rsplit(".", 1)[0]
                pk[name.lower()] = name
    return pk, dirs


def under(pk, d):
    d = d.lower().rstrip("/") + "/"
    return [v for k, v in pk.items() if k.startswith(d)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--rec", nargs="*", default=[])
    ap.add_argument("--work", default="C:/xgear_tools/pkg1/pkg_check")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--loaded", nargs="*", default=[], help="開発の版の計器の packages.txt（読んだ /Game のパッケージの一覧）= 全部が梱包に在るか（C2）")
    ap.add_argument("--want-probe", type=int, default=-1, help="exe の中の計器の字: 0 = 無いはず（配る版）/ 1 = 在るはず（測る版）/ -1 = 見るだけ")
    ap.add_argument("--show", type=int, default=6, help="欠けの例を出す数")
    a = ap.parse_args()
    stage = a.stage.replace("\\", "/").rstrip("/")
    pak_files, io_pkgs, n_list = list_stage(stage, a.work)
    pk, dirs = src_index()
    print("[PKG-CHECK] 梱包 = %s ｜ 一覧 %d 行（資産 %d・そのほか %d）｜ 元の Content の資産 %d" % (stage, n_list, len(io_pkgs), len(pak_files) - len(io_pkgs), len(pk)))
    bad = 0
    red = []

    # ---- A 生のファイル ----
    raw_need = collections.OrderedDict()   # 梱包の中の道（小文字）→ (元のファイル, 読む所)
    n_raw_sites = 0
    for p in sorted(glob.glob(CPP + "/*.cpp") + glob.glob(CPP + "/*.h")):
        bn = os.path.basename(p)
        for i, ln in enumerate(io.open(p, encoding="utf-8", errors="replace"), 1):
            if ln.lstrip().startswith("//"):
                continue
            for kind, root_src, root_pak in (("ProjectContentDir", SRC, "xgear5/content"), ("EngineContentDir", ENG + "/Content", "engine/content")):
                for m in re.finditer(kind + r"\(\)((?:\s*/\s*TEXT\(\"[^\"]*\"\))+)", ln):
                    rel = "/".join(re.findall(r'TEXT\("([^"]*)"\)', m.group(1)))
                    n_raw_sites += 1
                    full = root_src + "/" + rel
                    where = "%s:%d" % (bn, i)
                    if os.path.isdir(full):
                        for r2, _d2, f2 in os.walk(full):
                            for f in f2:
                                if f.endswith(".uasset") or f.endswith(".umap"):
                                    continue
                                rr = (r2.replace("\\", "/") + "/" + f)[len(root_src) + 1:]
                                raw_need.setdefault((root_pak + "/" + rr).lower(), (rr, where))
                    elif os.path.isfile(full):
                        raw_need.setdefault((root_pak + "/" + rel).lower(), (rel, where))
                    # 元にも無い = 「在れば使う」の試し（欠けではない）
    miss = [(v[0], v[1]) for k, v in raw_need.items() if k not in pak_files]
    g = collections.Counter(os.path.dirname(m[0]) for m in miss)
    print("  %s A 生のファイル（C++ が Content の下から直に読む物）: 読み口 %d か所・要る %d 個・梱包に無い = %d 個" % ("✅" if not miss else "❌", n_raw_sites, len(raw_need), len(miss)))
    for d, n in g.most_common():
        ex = [os.path.basename(m[0]) for m in miss if os.path.dirname(m[0]) == d][:a.show]
        wh = sorted(set(m[1] for m in miss if os.path.dirname(m[0]) == d))[:3]
        print("       Content/%s %d 個 ｜ 例 %s ｜ 読む所 %s" % (d, n, " / ".join(ex), " ".join(wh)))
    bad += len(miss)
    if n_raw_sites == 0:
        red.append("生のファイルの読み口が 0（C++ の置き場が違う？）")

    # ---- B コードの字 ----
    lits = collections.OrderedDict()
    n_other = 0
    for p in sorted(glob.glob(CPP + "/*.cpp") + glob.glob(CPP + "/*.h")):
        bn = os.path.basename(p)
        cc = bool(CC_FILE.match(bn))
        for i, ln in enumerate(io.open(p, encoding="utf-8", errors="replace"), 1):
            if ln.lstrip().startswith("//"):
                continue
            for s in re.findall(r'TEXT\("(/Game/[^"]*)"\)', ln):
                if cc:
                    lits.setdefault(s, "%s:%d" % (bn, i))
                else:
                    n_other += 1
    gear_keys = []
    gf = SRC + "/XGear/Data/cc_gears.gen.txt"
    if os.path.exists(gf):
        for ln in io.open(gf, encoding="utf-8", errors="replace"):
            ln = ln.strip()
            if ln and not ln.startswith("#") and "|" in ln:
                gear_keys.append(ln.split("|")[0].strip())
    need = collections.OrderedDict()   # /Game 名（小文字）→ (名前, 理由)
    zero, tried = [], 0

    def add(name, why):
        need.setdefault(name.lower(), (name, why))

    for s, where in lits.items():
        base = s.split(".")[0] if "%" not in s else s
        if "%" not in s:
            b = base.rstrip("/")
            if b.lower() in pk:
                add(pk[b.lower()], "字 " + where)
            elif b.lower() in dirs:
                if b in BROAD:
                    continue
                for v in under(pk, b):
                    add(v, "置き場の字 %s（%s）" % (b, where))
            else:
                tried += 1   # 元にも無い
            continue
        # 書式つき: 型 → 正規表現（資産の名前と置き場の両方に当てる）
        pat = base
        if "." in pat.rsplit("/", 1)[-1]:
            pat = pat.rsplit(".", 1)[0] if pat.rsplit("/", 1)[-1].count(".") else pat
        d0 = pat[:pat.index("%")].rsplit("/", 1)[0]
        if pat == "/Game/XGear/AI/%s":
            hit = 0
            for k in gear_keys:
                for v in under(pk, "/Game/XGear/AI/" + k):
                    add(v, "機体の表の鍵 %s（%s）" % (k, where))
                    hit += 1
            if hit == 0:
                zero.append((s, where, "機体の表 cc_gears.gen.txt の鍵 %d 個に合う元の資産が無い" % len(gear_keys)))
            continue
        rx = re.escape(pat).replace("%s", r"[^/.]+").replace("%d", r"\d+").replace(r"%02d", r"\d+")
        rx = re.sub(r"%\\?[0-9.]*[a-z]", r"[^/.]+", rx)
        cre = re.compile("^" + rx + "$", re.I)
        hit = 0
        for k, v in pk.items():
            if k.startswith(d0.lower() + "/") and cre.match(v):
                add(v, "型 %s（%s）" % (s, where))
                hit += 1
        for dd in dirs:
            if dd.startswith(d0.lower() + "/") and cre.match(dd):
                for v in under(pk, dd):
                    add(v, "型の置き場 %s（%s）" % (s, where))
                    hit += 1
        if hit == 0:
            zero.append((s, where, "型に合う元の資産が 0"))
    for k in gear_keys:   # 機体の表の鍵（字が無くても要る）
        for v in under(pk, "/Game/XGear/AI/" + k):
            add(v, "機体の表の鍵 %s" % k)
    skipped = collections.Counter()
    for k in list(need.keys()):
        for pre, why in NOT_SHIPPED:
            if k.startswith(pre.lower()):
                skipped[pre + " = " + why] += 1
                del need[k]
                break
    missb = [v for k, v in need.items() if k not in io_pkgs]
    print("  %s B 資産（CC の C++ の字 %d 個 + 機体の表の鍵 %d 個 → 要る資産 %d 個）: 梱包に無い = %d 個 ｜ 元にも無い字（試すだけ）%d 個 ｜ CC でない C++ の字 %d 個（配らない = 見ない）"
          % ("✅" if not missb and not zero else "❌", len(lits), len(gear_keys), len(need), len(missb), tried, n_other))
    gb = collections.Counter("/".join(v[0].split("/")[:5]) for v in missb)
    for d, n in gb.most_common(12):
        ex = [v[0].rsplit("/", 1)[-1] for v in missb if "/".join(v[0].split("/")[:5]) == d][:a.show]
        why = [v[1] for v in missb if "/".join(v[0].split("/")[:5]) == d][0]
        print("       %s %d 個 ｜ 例 %s ｜ 元 = %s" % (d, n, " / ".join(ex), why))
    for s, where, why in zero:
        print("       🔴 %s（%s）= %s" % (s, where, why))
    for k2, n2 in skipped.items():
        print("       除いた（配らない物）%d 個: %s" % (n2, k2))
    bad += len(missb) + len(zero)
    if len(lits) < 30:
        red.append("コードの字が少ない（%d）" % len(lits))

    # ---- B2 CC の名前でない C++（共用のファイル）の字 ----
    #   🔴 PKG1 の続き（2026-12-18）: 前 = 「CC でない C++ の字」は数えるだけ = XGearLookLA.cpp が読む色の LUT（/Game/XGear/Look/T_LA_LUT_CC）の欠けを見落とした。
    #   そのまま書かれた字（書式つきでない物）で、元に在って梱包に無い物を全部出す。配らない物 = PRISMFALL の AI の資産（機体の表の鍵と RELIC_01 の外）と NOT_SHIPPED = 名前で除いて数を出す
    oth = collections.OrderedDict()
    for p in sorted(glob.glob(CPP + "/*.cpp") + glob.glob(CPP + "/*.h")):
        bn = os.path.basename(p)
        if CC_FILE.match(bn):
            continue
        for i, ln in enumerate(io.open(p, encoding="utf-8", errors="replace"), 1):
            if ln.lstrip().startswith("//"):
                continue
            for s2 in re.findall(r'"(/Game/[A-Za-z0-9_/.\-]+)"', ln):
                b2 = (s2.rsplit(".", 1)[0] if "." in s2.rsplit("/", 1)[-1] else s2).rstrip("/").lower()
                if b2 in pk and b2 not in io_pkgs:
                    oth.setdefault(b2, (pk[b2], "%s:%d" % (bn, i)))
    keep_ai = {k.lower() for k in gear_keys} | {"relic_01"}
    pf_skip, missb2 = collections.Counter(), []
    for b2, (nm, where) in oth.items():
        m2 = re.match(r"^/game/xgear/ai/([^/]+)/", b2)
        if (m2 and m2.group(1) not in keep_ai) or any(b2.startswith(pre.lower()) for pre, _w in NOT_SHIPPED):
            pf_skip[where.split(":")[0]] += 1
        else:
            missb2.append((nm, where))
    print("  %s B2 資産（CC の名前でない C++ にそのまま書かれた字・元に在る物）: 梱包に無い = %d 個 ｜ 配らない物として除いた %d 個（PRISMFALL の AI の資産 = 機体の表の鍵と RELIC_01 の外: %s）"
          % ("✅" if not missb2 else "❌", len(missb2), sum(pf_skip.values()), " ・ ".join("%s %d" % (k2, n2) for k2, n2 in sorted(pf_skip.items()))))
    for nm, where in missb2[:12]:
        print("       %s ｜ 読む所 %s" % (nm, where))
    bad += len(missb2)

    # ---- C 走らせた証人 ----
    seen = set()
    for path in a.rec:
        for ln in io.open(path, encoding="utf-8", errors="replace"):
            c = ln.rstrip("\n").split(",")
            if c[0] == "L" and len(c) >= 3 and c[2].startswith("/Game/"):
                seen.add(c[2])
    if a.rec:
        missc = sorted(s for s in seen if s.lower() in pk and s.lower() not in io_pkgs)
        nosrc = sum(1 for s in seen if s.lower() not in pk)
        print("  %s C 資産（走らせた証人 = 開発の版の計器の CSV %d 本・読んだ /Game の名前 %d 個）: 梱包に無い = %d 個 ｜ 元にも無い %d 個" % ("✅" if not missc and len(seen) >= 100 else "❌", len(a.rec), len(seen), len(missc), nosrc))
        gc = collections.Counter("/".join(s.split("/")[:5]) for s in missc)
        for d, n in gc.most_common(12):
            print("       %s %d 個 ｜ 例 %s" % (d, n, " / ".join([s.rsplit("/", 1)[-1] for s in missc if "/".join(s.split("/")[:5]) == d][:a.show])))
        bad += len(missc)
        if len(seen) < 100:
            red.append("証人の読んだ名前が少ない（%d）= 場面が無い" % len(seen))
    else:
        print("  — C 資産（走らせた証人）: CSV を渡していない = 見ていない（--rec）")

    # ---- C2 開発の版が実際に読んだパッケージ（計器の packages.txt）----
    if a.loaded:
        got = set()
        for path in a.loaded:
            for ln in io.open(path, encoding="utf-8", errors="replace"):
                ln = ln.strip()
                if ln.startswith("/Game/"):
                    got.add(ln)
        skip2, miss2, nosrc = collections.Counter(), [], 0
        for nm in sorted(got):
            k3 = nm.lower()
            if k3 in io_pkgs:
                continue
            if k3 not in pk:
                nosrc += 1   # 元の Content に無い名前（実行の時に作ったパッケージ）
                continue
            hitn = [pre for pre, _w in NOT_SHIPPED if k3.startswith(pre.lower())]
            if hitn:
                skip2[hitn[0]] += 1
            else:
                miss2.append(nm)
        print("  %s C2 資産（開発の版が実際に読んだパッケージ = 計器の一覧 %d 本・/Game の名前 %d 個）: 梱包に無い = %d 個 ｜ 元の Content に無い名前 %d 個 ｜ 配らない物として除いた %d 個"
              % ("✅" if not miss2 else "❌", len(a.loaded), len(got), len(miss2), nosrc, sum(skip2.values())))
        for nm in miss2[:16]:
            print("       %s" % nm)
        bad += len(miss2)
        if len(got) < 500:
            red.append("読んだパッケージの一覧が少ない（%d）" % len(got))
    else:
        print("  —  C2 開発の版が実際に読んだパッケージ（--loaded）= 渡していない = 未測定")

    # ---- F exe の中の計器の字 ----
    exes = glob.glob(stage + "/*/Binaries/Win64/*-Shipping.exe") + glob.glob(stage + "/*/Binaries/Win64/XGear5.exe")
    if exes:
        blob = open(exes[0], "rb").read()
        has = {w: (w.encode("utf-16-le") in blob) for w in ("-XGearProbe=", "-XGearExec=", "xgear.ProbeLoad")}
        n_has = sum(1 for v in has.values() if v)
        txt = " ・ ".join("%s %s" % (w, "在る" if v else "無い") for w, v in has.items())
        if a.want_probe == 0:
            okf = n_has == 0
            print("  %s F 計器の字（配る版 = 無いはず）: %s ｜ %s" % ("✅" if okf else "❌", txt, os.path.basename(exes[0])))
            bad += 0 if okf else 1
        elif a.want_probe == 1:
            okf = n_has == len(has)
            print("  %s F 計器の字（測る版 = 在るはず）: %s ｜ %s ｜ 🔴 この exe は Ric の PC の外へ出さない" % ("✅" if okf else "❌", txt, os.path.basename(exes[0])))
            bad += 0 if okf else 1
        else:
            print("  —  F 計器の字: %s ｜ %s（望み --want-probe を渡していない = 見るだけ）" % (txt, os.path.basename(exes[0])))
        # ---- F2（DIST1・Ric 2026-12-19 §5z-60 の 3c〜3e）: 配る版で閉じた口・外した計器と起動の引数の字の数 ----
        #   数え方 = UTF-16 の「字そのもの」（名前の後ろが 0 = TEXT("名前") の字。ほかの字の中の言及は数えない = 部分の数は参考に出す）。
        #   陽性対照 = 同じ exe の中の「配る版にも残す字」（-XGearJoin=・XGearSlowExit）が 1 以上 = 数え方が働いている。
        rows = []
        for w, kind, want_meas in DIST_CLOSED:
            u = w.encode("utf-16-le")
            rows.append((w, kind, want_meas, blob.count(u + b"\x00\x00"), blob.count(u)))
        kept = [(w, blob.count(w.encode("utf-16-le") + b"\x00\x00")) for w in DIST_KEPT]
        okk = all(n >= 1 for _w, n in kept)
        ktxt = " ・ ".join("%s %d" % (w, n) for w, n in kept)
        present = ["%s %d" % (w, ex) for w, _k, _m, ex, _s in rows if ex > 0]
        if a.want_probe == 0:
            ok2 = not present and okk
            print("  %s F2 配る版で閉じた口・外した計器と引数の字（字そのもの）: %d 種のうち在る物 %d 種%s ｜ 残す字（陽性対照）: %s"
                  % ("✅" if ok2 else "❌", len(rows), len(present), ("（%s）" % " ・ ".join(present)) if present else "", ktxt))
            bad += 0 if ok2 else 1
        elif a.want_probe == 1:
            wrong = ["%s %d（望み %s）" % (w, ex, "在る" if m else "無い") for w, _k, m, ex, _s in rows if (ex > 0) != bool(m)]
            ok2 = not wrong and okk
            print("  %s F2 測る版の口と引数の字（字そのもの）: 在るはずの %d 種・無いはずの %d 種（開発の版だけの口）のうち望みと違う物 %d 種%s ｜ 残す字: %s"
                  % ("✅" if ok2 else "❌", sum(1 for r in rows if r[2]), sum(1 for r in rows if not r[2]), len(wrong), ("（%s）" % " ・ ".join(wrong)) if wrong else "", ktxt))
            bad += 0 if ok2 else 1
        else:
            print("  —  F2 閉じた口・外した引数の字: 在る物 %d 種（%s）｜ 残す字: %s（望み --want-probe を渡していない = 見るだけ）" % (len(present), " ・ ".join(present), ktxt))
        for w, kind, _m, ex, sub in rows:
            print("       %-24s %-14s 字そのもの %d ｜ 部分 %d" % (w, kind, ex, sub))
    else:
        print("  🔴 F exe が見つからない（%s/*/Binaries/Win64）" % stage)
        bad += 1

    # ---- G（RI1・Ric 2026-12-19 docs/78 §5z-61）: 配る置き場のデバッグの記号（.pdb）----
    #   配る版 = 0 個のはず（配ると中の作りが読みやすくなる = 手元の C:/xgear_tools/symbols/ に版ごとに控える）。
    #   測る版・見るだけの時 = 数だけ出す（測る版は Ric の PC の外へ出さない物 = 在ってよい）。数え方 = 置き場の下の全部の階の *.pdb（道を決め打ちしない）。
    pdbs = sorted(os.path.join(r, f).replace("\\", "/") for r, _d, fs in os.walk(stage) for f in fs if f.lower().endswith(".pdb"))
    ptxt = ("（%s）" % " ・ ".join("%s %.0f MB" % (p[len(stage) + 1:], os.path.getsize(p) / 1048576.0) for p in pdbs[:4])) if pdbs else ""
    # 🔴 RI1 段 1（docs/100 §12.1）: 記号の一覧の字（Manifest_DebugFiles_*.txt = .pdb の名前の並び）も配らない = 同じ行で数える
    mans = sorted(os.path.join(r, f).replace("\\", "/") for r, _d, fs in os.walk(stage) for f in fs if f.lower().startswith("manifest_debugfiles") and f.lower().endswith(".txt"))
    mtxt = ("（%s）" % " ・ ".join(p[len(stage) + 1:] for p in mans[:4])) if mans else ""
    if a.want_probe == 0:
        okg = not pdbs and not mans
        print("  %s G デバッグの記号（配る版 = *.pdb 0 個・記号の一覧の字 Manifest_DebugFiles*.txt 0 個のはず）: *.pdb %d 個%s ｜ 一覧の字 %d 個%s" % ("✅" if okg else "❌", len(pdbs), ptxt, len(mans), mtxt))
        bad += len(pdbs) + len(mans)
    else:
        print("  —  G デバッグの記号: *.pdb %d 個%s ｜ 一覧の字 %d 個%s（配る版でない = 見るだけ）" % (len(pdbs), ptxt, len(mans), mtxt))

    # ---- D マップ ----
    gm = None
    for ln in io.open(PROJ + "/Config/DefaultEngine.ini", encoding="utf-8-sig", errors="replace"):
        m = re.match(r"GameDefaultMap=([^.\s]+)", ln)
        if m:
            gm = m.group(1)
    okd = bool(gm) and gm.lower() in io_pkgs
    print("  %s D 起動のマップ %s: 梱包に%s" % ("✅" if okd else "❌", gm, "在る" if okd else "無い"))
    bad += 0 if okd else 1

    # ---- E この PC だけの道 ----
    abs_cc, abs_other = [], []
    for p in sorted(glob.glob(CPP + "/*.cpp") + glob.glob(CPP + "/*.h")):
        bn = os.path.basename(p)
        for i, ln in enumerate(io.open(p, encoding="utf-8", errors="replace"), 1):
            if ln.lstrip().startswith("//"):
                continue
            for s in re.findall(r'TEXT\("([A-Za-z]:[/\\][^"]*)"\)', ln):
                (abs_cc if CC_FILE.match(bn) else abs_other).append("%s:%d %s" % (bn, i, s))
    print("  %s E この PC だけの道（C++ の \"C:/…\" の字）: CC の C++ = %d 個 ｜ CC でない C++ = %d 個%s" % ("✅" if not abs_cc else "❌", len(abs_cc), len(abs_other), ("（%s）" % " ・ ".join(abs_other[:3])) if abs_other else ""))
    for s in abs_cc[:a.show]:
        print("       " + s)
    bad += len(abs_cc)

    if n_list < 1000:
        red.append("梱包の一覧が少ない（%d 行）= 一覧が取れていない" % n_list)
    for r in red:
        print("[PKG-CHECK] 🔴 %s" % r)
    print("[PKG-CHECK] %s 欠けの合計 = %d 個%s" % ("✅" if bad == 0 and not red else "❌", bad, "" if a.rec else " ｜ 🔴 証人の CSV なし = C は未測定"))
    if not a.gate:
        return 0
    return 0 if (bad == 0 and not red) else 1


if __name__ == "__main__":
    sys.exit(main())
