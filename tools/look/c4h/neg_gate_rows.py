# -*- coding: utf-8 -*-
"""C-4H: ゲートの表に足した行の陰性対照（UE を使わない）。

  控えた本物のログを 1 か所だけ書き換えた写しを作り、ゲートの表（tools/xgear_gate_table.py）を空走りして、
  その行が ❌ か 未測定 になる事を確かめる（書き換えない写し = 陽性対照 = ✅）。
  C-298: 4 つ足した行のうち 1 つ（止まったままの向き変え）が「設計と設計を比べて必ず通る」形だった = 残りも同じ手で確かめる。

  py -3 -X utf8 tools/look/c4h/neg_gate_rows.py <scratch の c4h>
"""
import io, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def table_row(log, mode, title_part):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_gate_table.py"), "--mode", mode, "--log", log, "--n", "1"],
                       cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for l in (r.stdout or "").splitlines():
        if title_part in l:
            v = "✅" if "✅" in l else ("❌" if "❌" in l else ("未測定" if "未測定" in l else "?"))
            return v, l.strip()
    return "行が無い", ""


def tamper(src, dst, fn):
    L = io.open(src, encoding="utf-8", errors="replace").read().splitlines()
    out, n = fn(L)
    io.open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    return n


def sub_first(pat, rep_):
    def f(L):
        done = 0
        out = []
        for l in L:
            if not done and re.search(pat, l):
                l2 = re.sub(pat, rep_, l, count=1)
                done = int(l2 != l)
                out.append(l2)
            else:
                out.append(l)
        return out, done
    return f


def drop(pat):
    def f(L):
        out = [l for l in L if not re.search(pat, l)]
        return out, len(L) - len(out)
    return f


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    S = sys.argv[1]
    # 🔴 C-4H 段 2: 段 2 の最終ビルドのゲートのログ（盤面 A の全段の 3 本目・盤面 B の全段の 1 本目 = gate1.sh の後に控えた物）
    A = os.path.join(S, "guard2", "cc_run3.log")
    C = os.path.join(S, "guard2", "cck_run1.log")
    D = os.path.join(S, "neg")
    os.makedirs(D, exist_ok=True)
    cases = [
        # (札, 元のログ, mode, 行の題の一部, 書き換え, 期待)
        ("舵: 書き換えなし（陽性対照）", A, "cc", "舵（停止時", None, "✅"),
        ("舵: 旋回半径の実測を 1 行 31% ずらす", A, "cc", "舵（停止時", sub_first(r"(旋回 role=ASSAULT 点=最高速 .*半径 v/ω = )[\d.]+( m)", r"\g<1>9.00\2"), "❌"),
        ("舵: 止まったままの向き変えの実測を −300° に", A, "cc", "舵（停止時", sub_first(r"(停止時の舵 .*?向きの変化 )-?[\d.]+°", r"\g<1>-300.000°"), "❌"),
        ("最高速: 書き換えなし（陽性対照）", A, "cc", "役割ごとの最高速", None, "✅"),
        ("最高速: 実測を 1 行 13% 上げる", A, "cc", "役割ごとの最高速", sub_first(r"(最高速 role=ASSAULT 点=最高速 .*実測 )[\d.]+( m/s)", r"\g<1>19.000\2"), "❌"),
        ("エイム: 書き換えなし（陽性対照）", A, "cc", "エイム（合成", None, "✅"),
        ("エイム: ✅ の行を 1 つ 🔴 に", A, "cc", "エイム（合成", sub_first(r"\[CC-AIM-RIG\] ✅", "[CC-AIM-RIG] 🔴"), "❌"),
        ("エイム: 判定の数を 10 / 11 に", A, "cc", "エイム（合成", sub_first(r"(\[CC-AIM-RIG\] 判定 ✅ エイム )\d+( / \d+ 段)", r"\g<1>10\2"), "❌"),
        ("エイム: 判定の行を消す", A, "cc", "エイム（合成", drop(r"\[CC-AIM-RIG\] 判定"), "未測定"),
        ("エイム: 自由アングルの切り替え式の行を消す（段 2）", A, "cc", "エイム（合成", drop(r"\[CC-AIM-RIG\] .*切り替え式"), "❌"),
        ("エイム: 照準へ舵の芯の行を 1 つ消す（段 2）", A, "cc", "エイム（合成", drop(r"\[CC-AIM-RIG\] .*照準へ舵の芯（挙動の組 3.*・左 へ"), "❌"),
        ("実キー: 書き換えなし（陽性対照）", A, "cc", "実キーの経路", None, "✅"),
        ("実キー: 自由アングルの行を 🔴 に（段 2）", A, "cc", "実キーの経路", sub_first(r"\[CC-KEY-RIG\] ✅ 自由アングル = ", "[CC-KEY-RIG] 🔴 自由アングル = "), "❌"),
        ("実キー: ブレーキ（B）の行を全部消す（段 2）", A, "cc", "実キーの経路", drop(r"\[CC-KEY-RIG\] ✅ ブレーキ（B）"), "❌"),
        ("実キー: T の行を消す（段 2）", A, "cc", "実キーの経路", drop(r"\[CC-KEY-RIG\] ✅ 自由アングルの方式（T）"), "❌"),
        ("ブーストの計器: 書き換えなし（陽性対照）", A, "cc", "ブーストの計器", None, "✅"),
        ("ブーストの計器: ✅ の行を 1 つ 🔴 に", A, "cc", "ブーストの計器", sub_first(r"\[CC-BOOST-RIG\] ✅", "[CC-BOOST-RIG] 🔴"), "❌"),
        ("ブーストの計器: 判定の数を 15 / 16 に", A, "cc", "ブーストの計器", sub_first(r"(\[CC-BOOST-RIG\] 判定 ✅ ブーストの計器 )\d+( / \d+ 行)", r"\g<1>15\2"), "❌"),
        ("ブーストの計器: 判定の行を消す", A, "cc", "ブーストの計器", drop(r"\[CC-BOOST-RIG\] 判定"), "未測定"),
        ("コアの内部: 書き換えなし（陽性対照）", C, "cck", "コアの内部", None, "✅"),
        ("コアの内部: stall を 1 回に", C, "cck", "コアの内部", sub_first(r"(\[CC-CORE\] 総括 .*?｜ stall )0 回（0 機）", r"\g<1>1 回（1 機）"), "❌"),
        ("コアの内部: 周回の最少を 0.50 回に", C, "cck", "コアの内部", sub_first(r"(\[CC-CORE\] 総括 .*?周回 最少 )[\d.]+( 回)", r"\g<1>0.50\2"), "❌"),
        ("コアの内部: 落下を 1 回に", C, "cck", "コアの内部", sub_first(r"(\[CC-CORE\] 総括 .*?・落下 )0( 回)", r"\g<1>1\2"), "❌"),
        ("コアの内部: 総括の行を消す", C, "cck", "コアの内部", drop(r"\[CC-CORE\] 総括"), "未測定"),
    ]
    bad = 0
    for i, (name, src, mode, title, fn, want) in enumerate(cases):
        log = src
        nrep = "—"
        if fn is not None:
            log = os.path.join(D, "neg_%02d.log" % i)
            nrep = tamper(src, log, fn)
            if nrep == 0:
                print("🔴 %s: 書き換える行が見つからない（陰性対照になっていない）" % name)
                bad += 1
                continue
        got, line = table_row(log, mode, title)
        ok = (got == want)
        bad += 0 if ok else 1
        print("%s %-34s 期待 %-4s → %-4s（書き換え %s 行）" % ("✅" if ok else "🔴", name, want, got, nrep))
    print("[NEG-ROWS] %s %d / %d" % ("✅ 全部 期待どおり" if bad == 0 else "🔴 期待と違う", len(cases) - bad, len(cases)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
