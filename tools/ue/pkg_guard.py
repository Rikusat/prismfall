# -*- coding: utf-8 -*-
r"""梱包を出す所の守り（PKG1・Ric 2026-12-18・docs/78 §5z-53）。

梱包の台本（BuildCookRun を起こす台本の全部）は、起こす前にこの道具へ「UAT に渡す出す所の字そのもの」を渡す。
出す所が「消さない置き場」と同じ・その中・その親のどれかなら rc 6 で断る（台本は起こさずに終わる）。

  使い方: py -3 -X utf8 tools/ue/pkg_guard.py <出す所> [<出す所 2> ...]
          py -3 -X utf8 tools/ue/pkg_guard.py --selftest      （陰性対照 = 消さない置き場をいろいろな書き方で渡して、全部断ること）
  rc: 0 = 通す（正した道を 1 行で出す）/ 6 = 断る / 2 = 使い方の誤り

経緯: 2026-12-18 に LOAD1 の台本を sed で写した時、逆斜線の道が書き換わらず、新しい梱包が C:\xgear_tools\load1\stage へ出た
（tools/look/beta/pkg1/REPORT_pkg1.md §6）。字の型（*load1*）で見る守りは書き方が違うと抜ける = 道を正してから比べる。
"""
import os
import re
import sys

# 消さない置き場（足す時はここに 1 行。理由も書く）
PROTECTED = [
    (r"C:\xgear_tools\load1\stage", "BP185 で不合格だった製品の版（梱包 p8）= ゲートの陰性対照"),
    (r"C:\xgear_tools\pkg1\stage_loose", "p8 の固いリンクの写し（load1\\stage と中身を共有する）"),
    # 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57）: PKG1 の stage と stage_dist は Ric の許しで消した = 守りから外した。代わりに、今の基準の梱包（HUD4j）を足した
    (r"C:\xgear_tools\hud4j\stage", "HUD4j の測る版（丸ごとの梱包・計器つき・部品 v3.3.1）= ゲート (b) の相手・Ric の PC の外へ出さない"),
    (r"C:\xgear_tools\hud4j\stage_dist_full", "HUD4j の配る版（丸ごとの梱包）= Ric が確認部屋で合格した版（BP196）"),
    (r"C:\xgear_tools\hud4j\stage_dist", "HUD4j の配る版（測る版と中身を固いリンクで共有する・旗なしの exe）"),
    (r"C:\xgear_tools\hud4k\stage", "HUD4k の測る版（build_k3 の計器つきの exe + HUD4j の測る版の中身の固いリンク）= Ric の PC の外へ出さない"),
    (r"C:\xgear_tools\hud4k\stage_dist", "HUD4k の配る版（build_k3 の旗なしの exe + 同じ中身の固いリンク）"),
    # 🔴 HUD4l（Ric 2026-12-19・docs/96 §6.7）: Ric の参照画の置き場（リポジトリの外・Ric の PC だけ）。git・outputs・配る版に入れない・CC は消さない・写さない（この版では中の画を開かない）
    (r"C:\xgear_tools\ref_private", "Ric の参照画（docs/96 §6.7・リポジトリの外・Ric の PC だけ）= 消さない・写さない・梱包を出さない"),
    (r"C:\xgear_tools\hud4l\stage", "HUD4l の測る版（build_l2 の計器つきの exe + HUD4j の測る版の中身の固いリンク）= Ric の PC の外へ出さない"),
    (r"C:\xgear_tools\hud4l\stage_dist", "HUD4l の配る版（build_l2 の旗なしの exe + 同じ中身の固いリンク）= 確認部屋で見る製品の版"),
    # 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60）: 丸ごとの梱包の配る版（計器なし・確認部屋で見る BP202〜BP204）と測る版（計器つき = Ric の PC の外へ出さない）
    (r"C:\xgear_tools\dist1\stage_dist", "DIST1 の配る版（丸ごとの梱包・旗なし・閉じた口の字 0）= 確認部屋で見る製品（BP202〜BP204）"),
    (r"C:\xgear_tools\dist1\stage", "DIST1 の測る版（計器つきの exe + 配る版の中身の固いリンク）= Ric の PC の外へ出さない"),
    # 🔴 RI1（Ric 2026-12-19・docs/78 §5z-61）: 配る版から外したデバッグの記号（.pdb）の控え（版ごとのフォルダ・落ちた時の読み解き用）= 配らない・消さない
    (r"C:\xgear_tools\symbols", "配る版から外したデバッグの記号（.pdb）の控え（版ごと = dist1_d4_3300841d など）= 配らない・消さない・梱包を出さない"),
]


def norm(p):
    """MSYS の /c/… も C:/… も逆斜線も .. も大文字小文字も、同じ 1 つの形に正す"""
    p = p.strip().strip('"').strip("'")
    m = re.match(r"^/([a-zA-Z])(/.*)?$", p)          # /c/xgear_tools/… （MSYS）
    if m:
        p = m.group(1).upper() + ":" + (m.group(2) or "/")
    p = p.replace("/", "\\")
    p = os.path.realpath(os.path.abspath(p))           # .. と記号のリンク・接ぎ木を解く
    return os.path.normcase(p).rstrip("\\")


def check(p):
    n = norm(p)
    for q, why in PROTECTED:
        qn = norm(q)
        if n == qn:
            return False, n, "消さない置き場そのもの = %s（%s）" % (q, why)
        if n.startswith(qn + "\\"):
            return False, n, "消さない置き場の中 = %s（%s）" % (q, why)
        if qn.startswith(n + "\\"):
            return False, n, "消さない置き場の親 = %s を含む（%s）" % (q, why)
    return True, n, ""


def selftest():
    bad = [
        r"C:\xgear_tools\load1\stage", "C:/xgear_tools/load1/stage", "/c/xgear_tools/load1/stage",
        r"c:\XGEAR_TOOLS\LOAD1\STAGE", r"C:\xgear_tools\load1\stage\\", r"C:\xgear_tools\pkg1\..\load1\stage",
        r"C:\xgear_tools\load1\stage\Windows", r"C:\xgear_tools\load1", r"C:\xgear_tools", "C:\\",
        r"C:\xgear_tools\pkg1\stage_loose", "/c/xgear_tools/pkg1/stage_loose/Windows", '"C:\\xgear_tools\\load1\\stage"',
        r"C:\xgear_tools\pkg1",
        r"C:\xgear_tools\hud4k\stage", "/c/xgear_tools/hud4k/stage_dist/Windows", r"C:\xgear_tools\hud4k",
        r"C:\xgear_tools\hud4j\stage", "/c/xgear_tools/hud4j/stage/Windows", r"C:\xgear_tools\hud4j\stage_dist", "C:/xgear_tools/hud4j/STAGE_DIST_FULL/", r"C:\xgear_tools\hud4j",
        r"C:\xgear_tools\ref_private", "/c/xgear_tools/ref_private/", r"c:\XGEAR_TOOLS\Ref_Private\sub", r"C:\xgear_tools\hud4l\..\ref_private",
        r"C:\xgear_tools\hud4l\stage", "/c/xgear_tools/hud4l/stage_dist/Windows", r"C:\xgear_tools\hud4l",
        r"C:\xgear_tools\dist1\stage_dist", "/c/xgear_tools/dist1/stage/Windows", r"C:\xgear_tools\dist1",
        r"C:\xgear_tools\symbols", "/c/xgear_tools/symbols/dist1_d4_3300841d", r"c:\XGEAR_TOOLS\Symbols\x",
    ]
    good = [r"C:\xgear_tools\hud4i\stage", r"C:\xgear_tools\hud4i\stage_dist", r"C:\xgear_tools\pkg1\stage", r"C:\xgear_tools\pkg1\stage_dist", r"C:\xgear_tools\hud4k\stage2", r"C:\xgear_tools\hud4l\stage2", r"C:\xgear_tools\hud4j\stage2", r"C:\xgear_tools\pkg1\stage2", r"C:\xgear_tools\pkg1\stage_dist2", r"C:\xgear_tools\pkg_ship",
            r"C:\UE\XGear5\Saved\StagedBuilds", r"C:\xgear_tools\load1\stage2", r"C:\xgear_tools\pkg1\stage_loose2", r"C:\xgear_tools\ref_private2", r"C:\xgear_tools\hud4l\stage_x",
            r"C:\xgear_tools\dist1\stage2", r"C:\xgear_tools\symbols2", r"C:\xgear_tools\ri1\stage_dist"]
    ng = 0
    for b in bad:
        ok, n, why = check(b)
        print("%s 断るはず %-48s → %s" % ("✅" if not ok else "🔴", b, "断った（" + why + "）" if not ok else "通した"))
        ng += 1 if ok else 0
    for g in good:
        ok, n, why = check(g)
        print("%s 通すはず %-48s → %s" % ("✅" if ok else "🔴", g, "通した " + n if ok else "断った（" + why + "）"))
        ng += 0 if ok else 1
    print("[PKG-GUARD] selftest: 断るはず %d・通すはず %d・外れ %d" % (len(bad), len(good), ng))
    return 1 if ng else 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if sys.argv[1] == "--selftest":
        return selftest()
    rc = 0
    for p in sys.argv[1:]:
        ok, n, why = check(p)
        if ok:
            print("[PKG-GUARD] ✅ 出す所 = %s（消さない置き場 %d 個のどれでもない）" % (n, len(PROTECTED)))
        else:
            print("[PKG-GUARD] 🔴 起こさない: 出す所 %s は %s" % (p, why))
            rc = 6
    return rc


if __name__ == "__main__":
    sys.exit(main())
