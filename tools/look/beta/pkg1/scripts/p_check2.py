# -*- coding: utf-8 -*-
"""PKG1: 梱包の中身のゲート (a) xgear_pkg_check.py に 3 つ足す。
  B2 = CC の名前でない C++（共用のファイル）の字（例 XGearLookLA.cpp の色の LUT）も梱包の一覧と照合する（前 = 数えるだけで見ていなかった = LUT の欠けを見落とした）
  C2 = 開発の版が実際に読んだパッケージの一覧（計器の packages.txt）が全部 梱包に在るか（--loaded）
  F  = exe の中の計器の字（-XGearProbe= / -XGearExec=）が、望み（--want-probe 0 = 配る版 / 1 = 測る版）どおりか"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/net/xgear_pkg_check.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def R(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


R('    ap.add_argument("--gate", action="store_true")\n',
  '    ap.add_argument("--gate", action="store_true")\n'
  '    ap.add_argument("--loaded", nargs="*", default=[], help="開発の版の計器の packages.txt（読んだ /Game のパッケージの一覧）= 全部が梱包に在るか（C2）")\n'
  '    ap.add_argument("--want-probe", type=int, default=-1, help="exe の中の計器の字: 0 = 無いはず（配る版）/ 1 = 在るはず（測る版）/ -1 = 見るだけ")\n')

R("    # ---- C 走らせた証人 ----\n",
  r'''    # ---- B2 CC の名前でない C++（共用のファイル）の字 ----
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
''')

R("    # ---- D 起動のマップ ----\n" if "    # ---- D 起動のマップ ----\n" in s else "    # ---- D", r'''    # ---- C2 開発の版が実際に読んだパッケージ（計器の packages.txt）----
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
    else:
        print("  🔴 F exe が見つからない（%s/*/Binaries/Win64）" % stage)
        bad += 1

''' + ("    # ---- D 起動のマップ ----\n" if "    # ---- D 起動のマップ ----\n" in s else "    # ---- D"))
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
