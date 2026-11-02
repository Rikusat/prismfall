# -*- coding: utf-8 -*-
"""v181: モデルの**出所台帳**を作る（INSPECT コンソールが読む / docs/68 §0b）。

  Ric: 「そもそも参照先フォルダパスから呼び出しているかもわからない」

  → 画面に「**何を見ているか**」を出せるようにする。そのための単一真実源。
     登録簿（data/evo_models.txt）の各行について:
       キー / 原本のフルパス / 原本の sha256 / 取込用 glb のパスと sha256 /
       tris / verts / バウンズ
     を 1 つの JSON にまとめる。

  🔴 真実源を二重に持たない（docs/56 §5.28）。
     **登録簿が唯一の真実**で、ここはそれを引いて測るだけ。
     行を足す/消すのは登録簿であり、この台帳は毎回作り直す。
  🔴 sha256 は原本（assets/ai_models/…）と取込用（assets/ai_processed/…）の**両方**を持つ。
     前者 = Ric が置いたファイルの同一性 / 後者 = 実際に UE へ入った中身の同一性。
     conform（回転のみ）で BIN は不変なので、原本と取込用で**メッシュは一致する**。

  使い方:
    py -3 tools/xgear_model_provenance.py            # data/model_provenance.json を作る
    py -3 tools/xgear_model_provenance.py --check    # 作らずに差分だけ見る
"""
from __future__ import annotations

import argparse
import hashlib
import io as _io
import json
import os
import struct
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(REPO, "data", "evo_models.txt")
PROC = os.path.join(REPO, "assets", "ai_processed")
MODELS = os.path.join(REPO, "assets", "ai_models")
# 🔴 出力はプロジェクト慣例の**パイプ区切りテキスト**（evo_models.txt・stages.txt と同じ）。
#   JSON にすると UE 側で Json モジュールの依存が増える（実際にリンクで落ちた）。
#   在る形式に合わせる = §5.32。人が読めて diff も効く。
OUT = os.path.join(REPO, "data", "model_provenance.txt")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def glb_geom(path):
    """glb の JSON チャンクから tris / verts / バウンズを読む（Blender 不要）。"""
    with open(path, "rb") as f:
        d = f.read()
    if len(d) < 12:
        return None
    magic, _ver, length = struct.unpack("<III", d[:12])
    if magic != 0x46546C67:
        return None
    off, js = 12, None
    while off < length:
        clen, ctype = struct.unpack("<II", d[off:off + 8])
        if ctype == 0x4E4F534A:
            js = json.loads(d[off + 8:off + 8 + clen].decode("utf-8"))
        off += 8 + clen
        off += (4 - off % 4) % 4
    if not js:
        return None
    tris = verts = 0
    mn = [1e30] * 3
    mx = [-1e30] * 3
    for me in js.get("meshes", []):
        for pr in me.get("primitives", []):
            if "indices" in pr:
                tris += js["accessors"][pr["indices"]]["count"] // 3
            pa = js["accessors"][pr["attributes"]["POSITION"]]
            verts += pa["count"]
            for i in range(3):
                if "min" in pa:
                    mn[i] = min(mn[i], pa["min"][i])
                if "max" in pa:
                    mx[i] = max(mx[i], pa["max"][i])
    span = [round(mx[i] - mn[i], 4) if mx[i] > -1e29 else 0.0 for i in range(3)]
    return dict(tris=tris, verts=verts, span=span)


def find_source(fname):
    """原本（assets/ai_models/** ）のフルパスを探す。見つからなければ None。"""
    for root, _dirs, files in os.walk(MODELS):
        if fname in files:
            return os.path.relpath(os.path.join(root, fname), REPO).replace("\\", "/")
    return None


def read_registry():
    """🔴 登録簿が唯一の真実。採用行（そのまま）と候補行（`#` 付き）の両方を読む。
    C++ 側 `XGearEvoCands()` と**同じ規則**で解釈すること（規則を 2 つ持たない）。"""
    rows = []
    if not os.path.exists(REG):
        return rows
    for line in _io.open(REG, encoding="utf-8", errors="replace"):
        s = line.strip()
        cand = s.startswith("#") and "|" in s
        if cand:
            s = s[1:].strip()
        elif not s or s.startswith("#"):
            continue
        f = s.split("|")
        if len(f) < 3 or not f[2].strip().endswith(".glb"):
            continue
        rows.append(dict(color=f[0].strip(), stage=int(f[1].strip() or 0),
                         file=f[2].strip(), note=(f[3].strip() if len(f) > 3 else ""),
                         adopted=not cand))
    return rows


def key_of(fname):
    """C++ `ApplyEvoModel` と**同じ**キー導出（ここを違えると台帳が別物を指す）。"""
    return os.path.splitext(fname)[0].upper().replace("-", "_")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    rows = read_registry()
    out = {"_meta": {"source": "data/evo_models.txt",
                     "note": "🔴 登録簿が唯一の真実。本ファイルは毎回作り直す（手で編集しない）"},
           "entries": {}}
    print("=" * 108)
    print("[PROVENANCE] モデルの出所台帳（登録簿 %d 行）" % len(rows))
    print("-" * 108)
    print("  %-18s %-10s %-24s %-9s %-8s %s"
          % ("キー", "採用/候補", "原本 sha(先頭12)", "tris", "取込", "原本のパス"))
    nmiss = 0
    for r in rows:
        k = key_of(r["file"])
        src = find_source(r["file"])
        proc = os.path.join(PROC, k + "_ai.glb")
        has_proc = os.path.exists(proc)
        e = dict(registry_file=r["file"], color=r["color"], stage=r["stage"],
                 adopted=r["adopted"], note=r["note"],
                 source=src, source_sha256=(sha256_of(os.path.join(REPO, src)) if src else None),
                 processed=("assets/ai_processed/%s_ai.glb" % k) if has_proc else None,
                 processed_sha256=(sha256_of(proc) if has_proc else None),
                 uasset_path=("/Game/XGear/AI/%s" % k))
        g = glb_geom(proc) if has_proc else (glb_geom(os.path.join(REPO, src)) if src else None)
        if g:
            e.update(g)
        if not src:
            nmiss += 1
        out["entries"][k] = e
        print("  %-18s %-10s %-24s %-9s %-8s %s"
              % (k, "採用" if r["adopted"] else "候補",
                 (e["source_sha256"] or "—")[:12], e.get("tris", "—"),
                 "済" if has_proc else "未取込", src or "🔴 原本が見つからない"))
    print("-" * 108)
    print("[PROVENANCE] %d 件 / 取込済み %d / 未取込 %d / 🔴 原本不明 %d"
          % (len(rows),
             sum(1 for v in out["entries"].values() if v["processed"]),
             sum(1 for v in out["entries"].values() if not v["processed"]),
             nmiss))
    if a.check:
        print("  （--check: 書き出していない）")
        return 0
    with _io.open(OUT, "w", encoding="utf-8") as f:
        f.write("# data/model_provenance.txt — 🔴 v181: モデルの出所台帳"
                "（**生成物・手で編集しない**）\n")
        f.write("#   真実源 = data/evo_models.txt。"
                "`py -3 tools/xgear_model_provenance.py` が作り直す。\n")
        f.write("# KEY|file|adopted|stage|tris|verts|source_sha256"
                "|processed_sha256|source|processed|uasset|spanx|spany|spanz\n")
        for k in sorted(out["entries"]):
            e = out["entries"][k]
            sp = e.get("span", [0.0, 0.0, 0.0])
            f.write("|".join([
                k, e["registry_file"], "1" if e["adopted"] else "0", str(e["stage"]),
                str(e.get("tris", 0)), str(e.get("verts", 0)),
                e["source_sha256"] or "-", e["processed_sha256"] or "-",
                e["source"] or "-", e["processed"] or "-", e["uasset_path"],
                "%.4f" % sp[0], "%.4f" % sp[1], "%.4f" % sp[2]]) + "\n")
    print("  → %s" % os.path.relpath(OUT, REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main())
