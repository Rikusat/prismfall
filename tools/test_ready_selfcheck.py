#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_ready_selfcheck.py — **ready 自身**の無人テスト（不具合30 の再発防止 / v21.1）

🔴 なぜ要るか:
   `xgear_ready.py` は**すべての実行の入口**である。ここが落ちると、ビルドも検証も
   ルックデブも一切できない。実際に不具合30 では content が 4 本目に増えた瞬間に
   `'abc'[i]` の IndexError で **ready 全体が停止**し、扉の検証まで巻き添えで止まった。

   → **入口そのものを検証する。** UE を起動しないので数秒で終わる。

検査（docs/13 §12 の 4 条件）:
  ① 陰性対照: 壊れた実装（3 文字ハードコード）を与えると**落ちること**を確認する
  ② 偽陽性なし: 実際の呼び出し形（enumerate の i と len）だけを試す
  ③ 上限・下限: 1 本〜60 本（26 を跨ぐ桁上がりを含む）
  ④ 感度: 本数を変えるとラベルが実際に変わること

  py -3 tools/test_ready_selfcheck.py
"""
from __future__ import annotations

import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READY = os.path.join(REPO, "tools", "xgear_ready.py")


def load_ready_ns():
    """main() より前（定数と関数群）だけを実行して名前空間を得る。UE には触れない。"""
    src = io.open(READY, encoding="utf-8").read()
    ns = {"__name__": "ready_under_test"}
    exec(src[:src.index("def main(")], ns)   # noqa: S102
    return ns, src


def main():
    ns, src = load_ready_ns()
    fails = []

    # ---- ① ラベル生成が本数に依存しないこと（不具合30 の本体）----
    f = ns.get("sub_step_label")
    if not callable(f):
        print("🔴 sub_step_label が無い（ラベル生成が関数化されていない）")
        return 1
    seen_counts = (1, 2, 3, 4, 5, 26, 27, 52, 60)
    for n in seen_counts:
        labels = []
        for i in range(n):
            try:
                labels.append(f(i, n))
            except Exception as e:  # noqa: BLE001
                fails.append(f"N={n} i={i} で例外: {e!r}")
                break
        else:
            if len(set(labels)) != n:
                fails.append(f"N={n}: ラベルが重複している（{n} 本に対し {len(set(labels))} 種）")
    print(f"[READY-TEST] ラベル生成 1〜60 本: {'✅ 全て一意で例外なし' if not fails else '🔴'}")

    # ---- ② content の列と実ファイルが一致すること（列に書いたのに無い = 実行時に落ちる）----
    for key in ("CONTENT_SCRIPTS", "F2_CONTENT", "CC_CONTENT"):
        for s in ns.get(key, []):
            if not os.path.exists(os.path.join(REPO, "tools", "ue", s)):
                fails.append(f"{key} の {s} が tools/ue に無い")
    print(f"[READY-TEST] content の列 ↔ 実ファイル: "
          f"{'✅ 一致' if not any('tools/ue に無い' in x for x in fails) else '🔴 欠落あり'}")

    # ---- ③ 固定長ハードコードが復活していないこと（同型事故の再発検知）----
    # 🔴 初版は正規表現で走査したが、**このファイル自身の説明文（`'abc'[i]` と書いた箇所）を
    #    誤検出**した（docs/13 §12 ② 偽陽性を出さない、に自分で違反）。
    #    → **AST で「実際のコード上の添字」だけ**を見る。文字列やコメントは対象外になる。
    import ast
    bad = []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Constant)                 and isinstance(node.value.value, str):
            bad.append(repr(node.value.value))
    if bad:
        fails.append(f"固定長文字列の index 参照が復活している: {bad}")
    print(f"[READY-TEST] 固定長ハードコードの再発: {'✅ なし' if not bad else '🔴 ' + str(bad)}")

    # ---- ④ 陰性対照: 壊れた実装は**落ちること**を確認（検査が異常を検出できる証明）----
    def broken(i, n, step=5, total=6):
        return f"{step}{'abc'[i]}/{total}"
    try:
        broken(3, 4)
        print("[READY-TEST] 陰性対照: 🔴 壊れた実装が落ちない = テストが異常を検出できていない")
        fails.append("陰性対照が機能していない")
    except IndexError:
        print("[READY-TEST] 陰性対照: ✅ 壊れた実装（'abc'[i]）は IndexError で落ちる "
              "= 本テストは不具合30 を検出できる")

    # ---- ⑤ BuildTag の陳腐化検知（🔴 v17 で一度直したのに v25 で**また止まっていた**）----
    # 画面右下の build tag は「検収の生命線」= Ric が何を見ているかの唯一の手がかり。
    # v17 で「v14 のまま」を直し「版を上げたら BuildTag も上げる」と手順に書いたが、
    # **手順は守られなかった**（不具合30 と同型 = 記録は横展開の代わりにならない / docs/13 §13）。
    # → 人の規律に頼るのをやめ、**機械が落とす**。PROGRESS_F1.md の最新 vNN と突き合わせる。
    tun = io.open(os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearTuning.h"),
                  encoding="utf-8").read()
    mt = re.search(r'BuildTag\s*=\s*TEXT\("XGear cpp v(\d+)', tun)
    prog = io.open(os.path.join(REPO, "PROGRESS_F1.md"), encoding="utf-8").read()
    vers = [int(x) for x in re.findall(r'^##\s*v(\d+)', prog, re.M)]
    if not mt:
        fails.append("XGearTuning.h の BuildTag が `XGear cpp vNN` 形式で読めない")
    elif not vers:
        fails.append("PROGRESS_F1.md に `## vNN` の節が無く、最新版を判定できない")
    else:
        tag_v, prog_v = int(mt.group(1)), max(vers)
        print("[READY-TEST] BuildTag の陳腐化: %s"
              % ("✅ v%d = PROGRESS 最新 v%d" % (tag_v, prog_v) if tag_v == prog_v
                 else "🔴 v%d（PROGRESS の最新は v%d）" % (tag_v, prog_v)))
        if tag_v != prog_v:
            fails.append("BuildTag が v%d のまま（PROGRESS の最新は v%d）"
                         " — 画面の build tag が嘘をつく" % (tag_v, prog_v))
        # 陰性対照: 版を 1 つずらした文字列を与えれば必ず落ちること（検出力の証明）
        probe = tun.replace("XGear cpp v%d" % tag_v, "XGear cpp v%d" % (tag_v - 1), 1)
        pv = int(re.search(r'BuildTag\s*=\s*TEXT\("XGear cpp v(\d+)', probe).group(1))
        if pv == prog_v:
            fails.append("陰性対照が機能していない（版をずらしても一致してしまう）")
        else:
            print("[READY-TEST] 陰性対照(BuildTag): ✅ 版を 1 つずらすと不一致を検出する")

    # ---- ⑥ v53 §3: 省略キャッシュの宣言表（不具合34/52 を三度掘らないための入口検査）----
    # 🔴 「変更 → 必ず走る」を守るには、まず**宣言表そのもの**が健全である必要がある。
    #    宣言に無いスクリプト・成果物 0 件・非決定的ダイジェストは、すべて silent skip の芽。
    sys.path.insert(0, os.path.join(REPO, "tools"))
    try:
        import xgear_cache as _xc
        miss_in = [s for s in ns.get("F2_CONTENT", []) if s not in _xc.INPUTS]
        miss_art = [s for s in ns.get("F2_CONTENT", []) if s not in _xc.ARTIFACTS]
        if miss_in:
            fails.append(f"xgear_cache.INPUTS に宣言の無い content: {miss_in}"
                         "（宣言漏れ = その工程の入力変更を検知できない）")
        if miss_art:
            fails.append(f"xgear_cache.ARTIFACTS に宣言の無い content: {miss_art}"
                         "（宣言漏れ = 成果物検査が効かない）")
        # 陰性対照: 存在しない入力を混ぜたらダイジェストが必ず変わること（検出力の証明）
        d0, _ = _xc.input_digest("14_import_ui_thumbs.py")
        _old = _xc.INPUTS["14_import_ui_thumbs.py"]
        _xc.INPUTS["14_import_ui_thumbs.py"] = _old + ["data/*.txt"]
        d1, _ = _xc.input_digest("14_import_ui_thumbs.py")
        _xc.INPUTS["14_import_ui_thumbs.py"] = _old
        if d0 == d1:
            fails.append("陰性対照(cache): 入力集合を変えてもダイジェストが変わらない")
        else:
            print("[READY-TEST] 省略キャッシュ: ✅ 宣言表 OK / 陰性対照 = 入力が変われば "
                  "ダイジェストも変わる（内容ハッシュが効いている）")
    except Exception as e:  # noqa: BLE001
        fails.append(f"xgear_cache の読込に失敗: {e!r}")

    # ---- 🔴 v141 ③ content 工程は**完走を宣言する**こと（起動が止まった本体）----
    #   xgear_ready は `done = ("正常終了" in out)` で完走を判定している。
    #   この行を出さない工程は、**成功しても必ず FAIL** になる（成否と無関係に落ちる）。
    #   v141 実障害: 15_build_vertex_emissive.py にこの行が無く、Ric 環境で起動不能。
    #   CC 側は受領書キャッシュで SKIP され続けたため一度も露見しなかった（§3-V）。
    #   🔴 20 分走ってから落ちるのではなく、**UE に触る前に名指しで止める**。
    _no_sentinel = []
    for s in ns.get("F2_CONTENT", []):
        if s.startswith("02"):
            continue   # 02 は runner 側で完走判定を免除されている（冪等な取込）
        _p = os.path.join(REPO, "tools", "ue", s)
        try:
            with open(_p, encoding="utf-8") as _f:
                _src = _f.read()
        except Exception:   # noqa: BLE001
            continue   # 実ファイルの有無は ② が見る
        # 🔴 v141: **コメントを数えない**。
        #   最初はファイル全文に部分一致させていたが、陰性対照（宣言を消す）で
        #   **落ちなかった** — この工程を説明する**コメントの中の語**に当たっていた。
        #   = 「在る」ではなく「**出している**」を測る必要がある
        #     （docs/56 類型B の静的版 / 検査自身が別物を測っていた）。
        _emit = []
        for _ln in _src.splitlines():
            _s2 = _ln.strip()
            if _s2.startswith("#"):
                continue                       # 行コメントは除外
            if "正常終了" not in _s2:
                continue
            #   ⚠ 出力関数名を列挙しない（`unreal.log`/`print` に限ると、
            #     ローカルの `log()` 包みを使う 13 を**偽陽性**で落とした）。
            #     → **呼び出しの形**（丸括弧つき）であれば出力とみなす。
            if "(" in _s2:
                # 🔴 v141 真因: `unreal.log`（Display）は**ログファイルには出るが
                #   stdout には出ない**。runner は stdout を見るので、この形だと
                #   宣言していても `done` が永久に偽になる（= 成功しても FAIL）。
                #   → **宣言として数えない**（log_warning / log_error / print / 包み は可）。
                if "unreal.log(" in _s2:
                    continue
                _emit.append(_s2)              # **stdout に届く**出力だけ数える
        if not _emit:
            _no_sentinel.append(s)
    for s in _no_sentinel:
        fails.append(f"{s} に完走の宣言（「正常終了」を含む行）が無い "
                     f"→ この工程は成功しても必ず FAIL する")
    print(f"[READY-TEST] content 工程の完走宣言: "
          f"{'✅ 全工程が宣言を持つ' if not _no_sentinel else '🔴 ' + ', '.join(_no_sentinel)}")

    if fails:
        print("\n🔴 FAIL:")
        for x in fails:
            print("  - " + x)
        return 1
    print("\n✅ ready 自己検査 ALL PASS（入口が壊れていない）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
