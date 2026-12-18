#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""xgear_pkg_probe.py — 🔴 PKG1（Ric 2026-12-18）: 梱包の中身のゲート (b) の「数」= 製品の版の計器の記録（probe.txt）を読む。UE を起こさない。

  py -3 -X utf8 tools/net/xgear_pkg_probe.py <製品の版の probe.txt> [--dev <開発の版の同じ撮り方の probe.txt>] [--gate]
       [--kind shipping|editor]            頭の版の望み（既定 shipping。開発の版の空走りを見る時 = editor）
       [--expect-rejected <N>]             陰性対照 = 「退けた」行（X と S）がちょうど N 個なら ✅（許可表の外の命令をわざと渡したラン）
       [--expect-miss <パッケージの名前>]  陽性対照 = この名前が「製品の版だけ読めなかった」に出て、ほかに 0 個なら ✅（わざと 1 つ外す）

probe.txt = 起動の引数 -XGearProbe=<置き場> の時だけ XGearCCProbe.cpp が書く（製品の版は UE_LOG を持たない = これが「何が読めなかったか」の証人）:
  P|…  頭（shipping / editor・秒・フレーム）   A|<名前>|<所>|<何>  許可表   X|<命令>|<結果>  -XGearExec の命令ごと   S|<口>|<結果>  撮る口 17 の項目で退けた口
  F|<鍵>|<値>  事実   H|<種類>|<数>  読めた数   M|<種類>|<名前>  読めなかった物
見る事:
  1 頭が望みの版（既定 shipping）・フレームが 100 より多い（起きてすぐ落ちていない）
  2 X・S の行に「退けた」「口が無い」「無い」が無い（撮るリグへの命令が全部 許可表を通って届いた）。🔴 許可表の外の命令は置かれない（PKG1 の続き = 網の監査 破-1 の直し）
  3 F の事実: 盤面の配置（layout）・機体の表（gear_table）・書体（font_hud）が在って 🔴 でない。ステージの登録簿（stages）は読んだ時だけ出る（直に試合を始める撮り方では読まない）
  4 機体（F|gear …）: 1 つ以上・「仮の箱」が 0・材が無しでない。--dev が在れば「役割 ｜ 鍵 ｜ メッシュ ｜ 材」の組が開発の版と同じ集合
  5 読めなかった物（M）: 書体（font）が 0。パッケージ（package）は --dev が在れば「製品の版だけに出る名前」が 0（元にも無い「試すだけ」の名前は開発の版にも出る）。
     --dev が無い時は名前を出すだけ（🔴 未測定と書く）
  6 読めた数（H|package）が 100 より多い（場面を通った証人）
  7 揺れの時計（F|bob）= 撮る口 17 が時間を止めた瞬間の値と、そろえたか（記録が在る時だけ出す）
陰性対照 = BP185 で失敗した stage と、計器の無い版（配る版）は計器の口が無い exe = probe.txt が出ない（🔴 ファイルが無い = rc 1）。
"""
import io
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BAD_WORDS = ("退けた", "表の外", "口が無い", "無い（口でも命令でもない")


def read(p):
    d = {"P": [], "A": [], "X": [], "S": [], "F": {}, "H": {}, "M": {}}
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        c = ln.rstrip("\n").split("|")
        if c[0] == "P":
            d["P"] = c
        elif c[0] == "A" and len(c) >= 4:
            d["A"].append((c[1], c[2], "|".join(c[3:])))
        elif c[0] in ("X", "S") and len(c) >= 3:
            d[c[0]].append((c[1], "|".join(c[2:])))
        elif c[0] == "F" and len(c) >= 3:
            d["F"][c[1]] = "|".join(c[2:])
        elif c[0] == "H" and len(c) >= 3:
            d["H"][c[1]] = int(c[2])
        elif c[0] == "M" and len(c) >= 3:
            d["M"].setdefault(c[1], []).append("|".join(c[2:]))
    return d


def opt(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def main():
    vals = [opt(n) for n in ("--dev", "--kind", "--expect-rejected", "--expect-miss", "--pak-csv")]
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in vals]
    gate = "--gate" in sys.argv
    dev_p, want_kind, exp_rej, exp_miss, pak_csv = vals
    in_pak = None
    if pak_csv:
        in_pak = set()
        for ln in io.open(pak_csv, encoding="utf-8", errors="replace"):
            i = ln.find("/Content/")
            if i >= 0:
                in_pak.add("/game/" + ln[i + 9:].split(",")[0].rsplit(".", 1)[0].lower())
    want_kind = want_kind or "shipping"
    if not args:
        print(__doc__)
        return 2
    p = args[0]
    if not os.path.exists(p):
        print("[PKG-PROBE] 🔴 probe.txt が無い: %s（計器の口が無い exe か、起きていない）" % p)
        return 1
    s = read(p)
    dev = read(dev_p) if dev_p else None
    rows, ok = [], True

    def row(good, txt):
        nonlocal ok
        ok &= bool(good)
        rows.append("  %s %s" % ("✅" if good else "❌", txt))

    kind = s["P"][3] if len(s["P"]) > 3 else "?"
    frame = 0
    for c in s["P"]:
        if c.startswith("frame="):
            frame = int(c.split("=")[1])
    row(kind == want_kind and frame > 100, "1 頭 = %s・フレーム %d（望み %s・起きてすぐ落ちていない）" % (kind, frame, want_kind))
    badx = [c for c, r in s["X"] if any(w in r for w in BAD_WORDS)]
    bads = [c for c, r in s["S"] if any(w in r for w in BAD_WORDS)]
    nrej = len(badx) + len(bads)
    if exp_rej is not None:
        row(nrej == int(exp_rej), "2 陰性対照: 退けた行 %d 個（望み %s）= %s" % (nrej, exp_rej, " ・ ".join((badx + ["項目 " + b for b in bads])[:12])))
    else:
        row(nrej == 0 and len(s["X"]) > 0, "2 命令 %d 個・退けた %d 個（-XGearExec %d・撮る口 17 の項目 %d）%s ｜ 許可表 %d 行" % (
            len(s["X"]), nrej, len(badx), len(bads), ("（%s）" % " ・ ".join((badx + bads)[:5])) if nrej else "", len(s["A"])))
    for k, nm in (("layout", "盤面の配置"), ("gear_table", "機体の表"), ("font_hud", "HUD の書体")):
        v = s["F"].get(k)
        row(v is not None and "🔴" not in v, "3 %s = %s" % (nm, v if v is not None else "（記録が無い）"))
    if "stages" in s["F"]:
        row("🔴" not in s["F"]["stages"], "3 ステージの登録簿 = %s" % s["F"]["stages"])
    else:
        rows.append("  —  3 ステージの登録簿 = この撮り方では読んでいない（直に試合を始めた）= 未測定")
    gears = sorted(set(v for k, v in s["F"].items() if k.startswith("gear ")))
    nbox = sum(1 for g in gears if "仮の箱" in g or "(無し)" in g)
    row(len(gears) > 0 and nbox == 0, "4 機体の組 %d 種（仮の箱・材なし %d）: %s" % (len(gears), nbox, " ／ ".join(g.replace("役割 ", "").replace(" ｜ ", "・") for g in gears)[:400]))
    if dev:
        dg_all = sorted(set(v for k, v in dev["F"].items() if k.startswith("gear ")))
        dg = [g for g in dg_all if "仮の箱" not in g]   # 開発の版の最初の瞬間の仮の箱（メッシュの用意が間に合わない間・後で本物に替わる）は除く
        row(gears == dg, "4 機体の組が開発の版と同じ集合（開発の版 %d 種%s）%s" % (len(dg), ("・ほかに最初の瞬間の仮の箱 %d 行 = 除いた" % (len(dg_all) - len(dg))) if len(dg_all) != len(dg) else "", "" if gears == dg else " ｜ 違い: %s" % " ／ ".join(sorted(set(gears) ^ set(dg)))[:300]))
    mf = s["M"].get("font", [])
    row(not mf, "5 読めなかった書体 %d 個%s" % (len(mf), ("（%s）" % " ・ ".join(os.path.basename(x) for x in mf[:4])) if mf else ""))
    mp = s["M"].get("package", [])
    if dev:
        only = sorted(set(mp) - set(dev["M"].get("package", [])))
        if exp_miss is not None:
            row(only == [exp_miss], "5 陽性対照: 製品の版だけ読めなかったパッケージ = %d 個（%s）・望み = %s の 1 個だけ" % (len(only), " ・ ".join(only[:5]), exp_miss))
        else:
            row(not only, "5 読めなかったパッケージ: 製品の版 %d 個・開発の版 %d 個 → 製品の版だけ = %d 個%s" % (len(mp), len(dev["M"].get("package", [])), len(only), ("（%s）" % " ・ ".join(only[:5])) if only else ""))
    else:
        rows.append("  —  5 読めなかったパッケージ %d 個%s = 🔴 開発の版の記録（--dev）なし = 欠けか「試すだけ」かは未測定" % (len(mp), ("（%s）" % " ・ ".join(mp[:5])) if mp else ""))
    # 5b 読んだパッケージの一覧（probe.txt の横の packages.txt）: 開発の版が読んで、製品の版が読んでいない物 = 欠け（LoadObject で頼んだ「梱包に無い物」は M の行に出ない = こちらで見る）
    pk_s, pk_d = os.path.join(os.path.dirname(p), "packages.txt"), (os.path.join(os.path.dirname(dev_p), "packages.txt") if dev_p else None)
    if dev_p and os.path.exists(pk_s) and os.path.exists(pk_d):
        ls = set(x.strip() for x in io.open(pk_s, encoding="utf-8", errors="replace") if x.startswith("/Game/"))
        ld = set(x.strip() for x in io.open(pk_d, encoding="utf-8", errors="replace") if x.startswith("/Game/"))
        only_d = sorted(ld - ls)
        if exp_miss is not None:
            row(only_d == [exp_miss], "5b 陽性対照: 開発の版が読んで製品の版が読んでいないパッケージ = %d 個（%s）・望み = %s の 1 個だけ ｜ 一覧 開発 %d・製品 %d" % (len(only_d), " ・ ".join(only_d[:5]), exp_miss, len(ld), len(ls)))
        else:
            if in_pak is not None:
                gap = [n for n in only_d if n.lower() not in in_pak]
                lazy = [n for n in only_d if n.lower() in in_pak]
                row(not gap and len(ls) > 500, "5b 開発の版が読んで製品の版が読んでいないパッケージ = %d 個 → 梱包に無い（欠け）= %d 個%s ｜ 梱包に在る（この回は製品の版が頼まなかった）= %d 個%s ｜ 一覧 開発 %d・製品 %d" % (
                    len(only_d), len(gap), ("（%s）" % " ・ ".join(gap[:6])) if gap else "", len(lazy), ("（%s）" % " ・ ".join(x.rsplit("/", 1)[-1] for x in lazy[:6])) if lazy else "", len(ld), len(ls)))
            else:
                row(not only_d and len(ls) > 500, "5b 開発の版が読んで製品の版が読んでいないパッケージ = %d 個%s ｜ 一覧 開発 %d・製品 %d（製品の版だけ %d）" % (
                    len(only_d), ("（%s）" % " ・ ".join(only_d[:6])) if only_d else "", len(ld), len(ls), len(ls - ld)))
    else:
        rows.append("  —  5b 読んだパッケージの一覧（packages.txt）の比べ = 🔴 %s = 未測定" % ("開発の版の記録（--dev）なし" if not dev_p else "一覧のファイルが無い"))
    hp = s["H"].get("package", 0)
    row(hp > 100, "6 読めたパッケージ %d 個（場面を通った証人）" % hp)
    if "bob" in s["F"]:
        rows.append("  —  7 %s" % s["F"]["bob"])
    print("[PKG-PROBE] %s%s" % (p, (" ｜ 開発の版 = %s" % dev_p) if dev_p else ""))
    print("\n".join(rows))
    print("[PKG-PROBE] %s" % ("✅ 記録に欠けが無い" if ok else "❌ 欠けが在る"))
    return (0 if ok else 1) if gate else 0


if __name__ == "__main__":
    sys.exit(main())
