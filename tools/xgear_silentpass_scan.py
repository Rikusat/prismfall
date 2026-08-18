"""xgear_silentpass_scan.py — silent pass 型の罠を機械的に洗い出す（v13 タスク3）

不具合24/25/26 で判明した「黙って通る」型の欠陥を、既存コードへ横展開して検査する。

  py -3 tools/xgear_silentpass_scan.py

検査する型:
  A) **skip が資産の欠陥を温存する**  — `does_asset_exist(...)` で早期 return しているのに
     その後の「状態を正す処理」を通っていない（不具合24/25 と同型）
  B) **LoadObject の戻り値だけで判定** — null チェックのみで、描画資源・bounds・
     コンパイル状態を見ていない（不具合25 = 透明な Guardian と同型）
  C) **常時デバッグ描画**             — DrawDebug* が DebugHud トグルの外（CLAUDE.md §8）

⚠ 検出は「要検討」であって欠陥の断定ではない。**一件ずつ判断する**こと。
"""

import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPP = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
PY = os.path.join(REPO, "tools", "ue")

FIXERS = ("set_editor_property", "save_asset", "save_loaded_asset", "nanite", "used_with")
CHECKERS = ("IsCompiling", "GetResourceForRendering", "GetBounds", "GetNaniteSettings",
            "LogRenderState", "GetPlayLength", "GetSkeleton", "Reject")


def scan_py():
    out = []
    for f in sorted(os.listdir(PY)):
        if not f.endswith(".py"):
            continue
        src = io.open(os.path.join(PY, f), encoding="utf-8").read().splitlines()
        for i, l in enumerate(src):
            if "does_asset_exist" not in l:
                continue
            window = "".join(src[i:i + 8])
            if "return" not in window:
                continue
            fixed = any(k in window for k in FIXERS)
            out.append((f, i + 1, l.strip()[:70], "修正あり" if fixed else "🔴 素通り"))
    return out


def scan_cpp():
    load_only, debug = [], []
    for f in sorted(os.listdir(CPP)):
        if not f.endswith(".cpp"):
            continue
        src = io.open(os.path.join(CPP, f), encoding="utf-8").read().splitlines()
        for i, l in enumerate(src):
            if "LoadObject<" in l:
                window = "\n".join(src[i:i + 16])
                checked = any(k in window for k in CHECKERS)
                load_only.append((f, i + 1, l.strip()[:66], "検査あり" if checked else "🔴 戻り値のみ"))
            if "DrawDebug" in l and not l.strip().startswith("//") and "#include" not in l:
                window = "\n".join(src[max(0, i - 12):i])
                debug.append((f, i + 1, "gate あり" if "DebugHudEnabled" in window else "🔴 gate なし"))
    return load_only, debug


def main():
    print("=" * 98)
    py_hits = scan_py()
    print("[SCAN] A) skip が資産の状態を直さない箇所（UE スクリプト）")
    for f, ln, s, v in py_hits:
        print("   %-30s:%-5d %-10s %s" % (f, ln, v, s))

    lo, dbg = scan_cpp()
    print("-" * 98)
    print("[SCAN] B) LoadObject の戻り値のみで判定している箇所（C++）")
    for f, ln, s, v in lo:
        print("   %-26s:%-5d %-12s %s" % (f, ln, v, s))
    print("-" * 98)
    print("[SCAN] C) DrawDebug の gate 検査（CLAUDE.md §8 = 常時描画の禁止）")
    for f, ln, v in dbg:
        print("   %-26s:%-5d %s" % (f, ln, v))

    ng = (len([1 for *_, v in py_hits if "🔴" in v])
          + len([1 for *_, v in lo if "🔴" in v])
          + len([1 for *_, v in dbg if "🔴" in v]))
    print("=" * 98)
    print("[SCAN] 要検討 %d 件（検出 = 断定ではない。一件ずつ判断する）" % ng)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
