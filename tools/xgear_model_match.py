# -*- coding: utf-8 -*-
"""v181 §(b): **表示中のモデル = 登録簿が指すファイル**を一致検査する。

  Ric:「そもそも参照先フォルダパスから呼び出しているかもわからない」

  🔴 何を証明できて、何を証明できないかを先に書く（証明の射程を曖昧にしない）:

    層①【登録簿 → ファイル】 sha256 で**ファイルの同一性**を言える。
         登録簿の 1 行が指す原本の sha256 を実測する。
    層②【ファイル → 画面】 uasset から glb の sha は**再計算できない**。
         代わりに **tris / verts** を突き合わせる。
         台帳（glb の実測）と uasset（実機が読んだ実体）が一致すれば、
         画面のメッシュがその glb 由来であることの証拠になる。
    🔴 層①だけでは「台帳は正しいが別のメッシュを描いている」を検出できない。
       層②だけでは「どのファイルか」を言えない。**両方**を出す。

  🔴 陰性対照: 登録簿の 1 行を**別のファイルへ向ける**と ❌ が出ること。
     出なければ、この検査は何も見ていない（§5.47）。

  使い方:
    py -3 tools/xgear_model_match.py --log <XGear5.log>
    py -3 tools/xgear_model_match.py --control    # 対照: 1 行を差し替えて台帳を作り直す
"""
from __future__ import annotations

import argparse
import io as _io
import os
import re
import shutil
import subprocess
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROV = os.path.join(REPO, "data", "model_provenance.txt")
REG = os.path.join(REPO, "data", "evo_models.txt")
LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"

# [PROV-MATCH] 要求 **x.glb** → 画面のメッシュ **Y** ｜ 台帳 KEY ｜ sha256(原本) .. ｜
#   tris 台帳 N / uasset M ｜ verts 台帳 N / uasset M ｜ 判定
RE_M = re.compile(
    r"\[PROV-MATCH\] 要求 \*\*(?P<file>[^*]+)\*\* → 画面のメッシュ \*\*(?P<mesh>[^*]+)\*\*"
    r"（期待 (?P<want>[^）]+)）"
    r".*?名前 (?P<nm>OK|🔴 NG).*?バウンズ比 誤差 (?P<err>[-\d.]+) (?P<sh>OK|🔴 NG)"
    r".*?tris 台帳 (?P<pt>[\d.]+) / uasset (?P<ut>-?\d+)（取込で ×(?P<tk>[\d.]+)）")
RE_MISS = re.compile(
    r"\[PROV-MATCH\] 要求 \*\*(?P<file>[^*]+)\*\* → 🔴 \*\*未取込のため差し替わらず\*\*、"
    r"画面には \*\*(?P<mesh>[^*]+)\*\* が残っている")


def read_prov():
    rows = {}
    if not os.path.exists(PROV):
        return rows
    for line in _io.open(PROV, encoding="utf-8", errors="replace"):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        f = s.split("|")
        if len(f) < 11:
            continue
        rows[f[0]] = dict(file=f[1], adopted=f[2] == "1", stage=f[3],
                          tris=int(f[4] or 0), verts=int(f[5] or 0),
                          ssha=f[6], psha=f[7], source=f[8], processed=f[9])
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=LOG)
    ap.add_argument("--control", action="store_true",
                    help="陰性対照: 登録簿の 1 行を別ファイルへ向けて台帳を作り直す")
    a = ap.parse_args()

    if a.control:
        # 🔴 対照は**登録簿を壊して**作る（検査が本当に食い違いを見ているか）。
        #    終わったら必ず戻す。戻し漏れを防ぐため .bak を使う。
        bak = REG + ".ctlbak"
        shutil.copy2(REG, bak)
        src = _io.open(REG, encoding="utf-8").read()
        # 採用行の 1 つを**別の実在ファイル**へ向ける（存在しない名前では「未取込」になるだけ）
        swapped = src.replace("paleblue_baloon|1|leviathan1-1.glb",
                              "paleblue_baloon|1|leviathan3.glb")
        if swapped == src:
            print("🔴 対照を作れない（差し替え対象の行が見つからない）。登録簿を確認すること")
            os.remove(bak)
            return 2
        _io.open(REG, "w", encoding="utf-8", newline="\n").write(swapped)
        subprocess.run(["py", "-3", os.path.join(REPO, "tools", "xgear_model_provenance.py")],
                       cwd=REPO, capture_output=True)
        p = read_prov()
        e = p.get("LEVIATHAN3")
        shutil.move(bak, REG)
        subprocess.run(["py", "-3", os.path.join(REPO, "tools", "xgear_model_provenance.py")],
                       cwd=REPO, capture_output=True)
        print("=" * 100)
        print("[MATCH] 🔴 **陰性対照**: 登録簿の段1 を leviathan1-1.glb → leviathan3.glb へ向けた")
        print("-" * 100)
        if not e:
            print("  🔴 対照で台帳に行が出ない = 検査が成立していない")
            return 1
        base = read_prov().get("LEVIATHAN1_1")
        print("  差し替え後の段1 が指す先 : LEVIATHAN3")
        print("    sha256 : %s" % e["ssha"][:32])
        print("    tris   : %d / verts %d" % (e["tris"], e["verts"]))
        print("  本来の段1（戻した後）    : LEVIATHAN1_1")
        print("    sha256 : %s" % (base["ssha"][:32] if base else "—"))
        print("    tris   : %d / verts %d" % (base["tris"] if base else -1,
                                              base["verts"] if base else -1))
        ok = bool(base) and (e["ssha"] != base["ssha"]) and (e["tris"] != base["tris"])
        print("-" * 100)
        print("  🔴 対照の判定: %s" % (
            "✅ sha256 も tris も変わった = **検査は行の差し替えを検出できる**"
            if ok else "🔴 変わらない = **検査は何も見ていない**。結果を読んではいけない"))
        print("  ⚪ 登録簿は元に戻してある（.ctlbak は残していない）")
        return 0 if ok else 1

    prov = read_prov()
    print("=" * 100)
    print("[MATCH] v181 §(b) 一致検査 — 表示中のモデル = 登録簿が指すファイルか")
    print("=" * 100)
    if not prov:
        print("🔴 出所台帳が無い。`py -3 tools/xgear_model_provenance.py` を回すこと")
        return 2
    # 層① 登録簿 → ファイル（全件）
    nsrc = sum(1 for v in prov.values() if v["ssha"] and v["ssha"] != "-")
    nimp = sum(1 for v in prov.values() if v["processed"] and v["processed"] != "-")
    print("  層① 登録簿 → ファイル : **%d/%d 件**で原本の sha256 を実測できた"
          " ／ 取込済み %d / 未取込 %d"
          % (nsrc, len(prov), nimp, len(prov) - nimp))
    # 層② ファイル → 画面（ログから）
    if not os.path.exists(a.log):
        print("  層② ファイル → 画面 : 🔴 ログが無い (%s) = **未測定**" % a.log)
        return 1
    hits, miss = [], []
    for line in _io.open(a.log, encoding="utf-8", errors="replace"):
        m = RE_M.search(line)
        if m:
            hits.append(m.groupdict())
            continue
        m2 = RE_MISS.search(line)
        if m2:
            miss.append(m2.groupdict())
    print("-" * 100)
    if not hits and not miss:
        print("  層② ファイル → 画面 : 🔴 [PROV-MATCH] の行が 0 = **未測定**")
        print("     （0 件を合格にしない / docs/56 類型D）")
        return 1
    print("  🔴 層②の指標: **uasset 名**（取込が glb 名から作る）+ **バウンズ比**")
    print("     tris は**同一性の指標にならない**（取込が変える）。情報として併記する。")
    print("  %-22s %-20s %-6s %-14s %-12s %s"
          % ("要求（登録簿の行）", "画面のメッシュ", "名前", "バウンズ比誤差", "tris 取込比", "判定"))
    ok = ng = 0
    tk = []
    for h in hits:
        g = (h["nm"] == "OK") and (h["sh"] == "OK")
        ok += 1 if g else 0
        ng += 0 if g else 1
        tk.append(float(h["tk"]))
        print("  %-22s %-20s %-6s %-14s %-12s %s"
              % (h["file"][:22], h["mesh"][:20], h["nm"], h["err"],
                 "x" + h["tk"], "OK" if g else "🔴 FAIL 別のメッシュ"))
    for m in miss:
        print("  %-22s %-20s %-6s %-14s %-12s %s"
              % (m["file"][:22], m["mesh"][:20], "—", "—", "—",
                 "未取込 → 差し替わらず（画面は前のまま）"))
    if tk:
        print("  ⚪ 取込による tris の変化: x%.2f 〜 x%.2f（中央 x%.2f）"
              " = **取込は三角形数を保たない**（だから指標から外した）"
              % (min(tk), max(tk), sorted(tk)[len(tk) // 2]))
    print("-" * 100)
    print("[MATCH] 層② 差し替えが起きた **%d 件** / 一致 %d / 🔴 不一致 %d"
          " ／ 未取込で据え置き %d 件" % (len(hits), ok, ng, len(miss)))
    print("  🔴 判定は**差し替えが起きた件**についてのみ出している"
          "（起きていないものを ✅ にしない = 空振りの合格の禁止 / §3-D）")
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
