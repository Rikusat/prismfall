#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conform_motion_inplace.py — 移動モーションを **in-place（その場歩き）** に conform する。

🔴 不具合28（2026-08-18）の根治。
------------------------------------------------------------------------------------
症状:  Guardian が「動いて元の場所に戻る」を延々と繰り返す（3 度目の未解決だった）。
真因:  AI 生成の移動クリップ（walk / run）は **前進が Hip ボーンの並進トラックに焼き込まれている**。
       PRISMFALL は位置を C++ が動かす（SetActorLocation）ので、アニメの前進は**二重**になる。
       結果、見た目だけがクリップ 1 周（≒1.9s）で 17.5 m 前へ滑り、ループの先頭で元に戻る。
       アクタ座標は巡回リングを正しく回っているため、**座標のログをいくら見ても見つからない**。
       実測（v15.2 [GRD追跡]）: メッシュ層オフセット最大 **17.6 m** / 静的メッシュ個体は 0.0 m。

原則: **移動クリップは in-place でなければならない。前進はゲームが持ち、アニメは持たない。**

やること: 並進トラックから**線形の累積成分（drift）だけ**を引く。
  v_i' = v_i - (v_last - v_first) * (t_i - t_0) / (t_n - t_0)
  - 周期成分（上下の bob・腰の左右振り）は**残る**（歩容の説得力は失わない）
  - 最終キーが先頭キーと一致する → **ループの継ぎ目も同時に直る**
  - 純粋な減算なのでキー数・レイアウト不変 → GLB のバイナリを**同じ位置に上書き**でき、
    82MB のメッシュを再エンコードしない（= 破損リスクなし・差分は数 KB 相当）

使い方:
  py -3 tools/conform_motion_inplace.py --check           # 検査のみ（CI/常設検査。NG なら exit 1）
  py -3 tools/conform_motion_inplace.py --apply           # in-place 化を適用（.bak を残す）
  py -3 tools/conform_motion_inplace.py --apply --files a.glb b.glb
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import struct
import sys

for _s in (sys.stdout, sys.stderr):   # cp932 コンソールでも 🔴 を落とさない
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DIR = os.path.join(REPO, "assets", "ai_processed", "guardian_motions")

# 体高に対するこの割合を超える正味の水平前進 = 焼き込まれている（XGearTuning.h GRD_InPlaceMaxRatio と同値）
IN_PLACE_MAX_RATIO = 0.08

COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
             5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _die(msg: str) -> "NoReturn":  # noqa: F821
    print("🔴 %s" % msg)
    sys.exit(2)


def load_glb(path):
    with open(path, "rb") as f:
        data = bytearray(f.read())
    magic, _ver, length = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:
        _die("GLB ではない: %s" % path)
    off, js, bin_off, bin_len = 12, None, None, 0
    while off < length:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        if ctype == 0x4E4F534A:
            js = json.loads(bytes(data[off + 8:off + 8 + clen]).decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_off, bin_len = off + 8, clen
        off += 8 + clen
        off += (4 - off % 4) % 4
    if js is None or bin_off is None:
        _die("JSON/BIN チャンクが見つからない: %s" % path)
    return data, js, bin_off, bin_len


def acc_layout(js, idx):
    """accessor のバイト配置を返す。in-place 上書きできる形かをここで厳格に検査する。"""
    acc = js["accessors"][idx]
    if acc.get("sparse"):
        _die("sparse accessor は未対応（accessor %d）" % idx)
    fmt, size = COMPONENT[acc["componentType"]]
    ncomp = NCOMP[acc["type"]]
    bv = js["bufferViews"][acc["bufferView"]]
    if bv.get("buffer", 0) != 0:
        _die("外部バッファ参照は未対応（accessor %d）" % idx)
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or (ncomp * size)
    return acc, fmt, size, ncomp, base, stride


def read_acc(data, bin_off, js, idx):
    acc, fmt, size, ncomp, base, stride = acc_layout(js, idx)
    out = []
    for i in range(acc["count"]):
        out.append(list(struct.unpack_from("<" + fmt * ncomp, data, bin_off + base + i * stride)))
    return out


def write_acc(data, bin_off, js, idx, values):
    acc, fmt, size, ncomp, base, stride = acc_layout(js, idx)
    if acc["componentType"] != 5126:
        _die("float 以外の並進トラックは書き戻さない（accessor %d）" % idx)
    for i, v in enumerate(values):
        struct.pack_into("<" + fmt * ncomp, data, bin_off + base + i * stride, *v)
    # min/max があれば整合させる（glTF 検証を通すため）
    if "min" in acc and "max" in acc:
        acc["min"] = [min(v[k] for v in values) for k in range(ncomp)]
        acc["max"] = [max(v[k] for v in values) for k in range(ncomp)]


def model_height(js, data, bin_off):
    """POSITION accessor の min/max から素体の最大寸法を得る（体高の代用）。"""
    span = 0.0
    for m in js.get("meshes", []):
        for p in m.get("primitives", []):
            ai = p.get("attributes", {}).get("POSITION")
            if ai is None:
                continue
            acc = js["accessors"][ai]
            if "min" in acc and "max" in acc:
                span = max(span, max(hi - lo for lo, hi in zip(acc["min"], acc["max"])))
    return span or 1.0


def analyze(path):
    """(結果リスト, glb 実体) を返す。結果 = 1 並進チャネルの計測。"""
    data, js, bin_off, bin_len = load_glb(path)
    h = model_height(js, data, bin_off)
    names = [nd.get("name", "node%d" % i) for i, nd in enumerate(js.get("nodes", []))]
    rows = []
    for ai, anim in enumerate(js.get("animations", [])):
        for ch in anim["channels"]:
            if ch["target"]["path"] != "translation":
                continue
            smp = anim["samplers"][ch["sampler"]]
            if smp.get("interpolation") == "CUBICSPLINE":
                # 接線が混ざるので値の並びが 3 倍。今回の資産には無い（出たら停止して報告）
                _die("CUBICSPLINE の並進トラックは未対応（%s）" % path)
            times = [t[0] for t in read_acc(data, bin_off, js, smp["input"])]
            vals = read_acc(data, bin_off, js, smp["output"])
            if len(vals) < 2:
                continue
            drift = [vals[-1][k] - vals[0][k] for k in range(3)]
            mag = math.sqrt(sum(d * d for d in drift))
            rows.append(dict(anim=ai, node=ch["target"]["node"], name=names[ch["target"]["node"]],
                             out=smp["output"], times=times, vals=vals,
                             drift=drift, mag=mag, ratio=mag / h))
    return rows, (data, js, bin_off, h, bin_len)


ANCHOR_MAX_RATIO = 0.01   # バインドとの基準ズレの許容（体高比）


def report(path, rows, h):
    bad = [r for r in rows
           if r["ratio"] > IN_PLACE_MAX_RATIO or r.get("anchor_off", 0.0) > ANCHOR_MAX_RATIO]
    print("== %s（素体寸法 %.3f）" % (os.path.basename(path), h))
    if not rows:
        print("   並進トラックなし → 対象外")
        return bad
    for r in sorted(rows, key=lambda x: -x["mag"])[:4]:
        ao = r.get("anchor_off", 0.0)
        mark = ("🔴 焼き込みあり" if r["ratio"] > IN_PLACE_MAX_RATIO
                else ("🔴 基準ズレ" if ao > ANCHOR_MAX_RATIO else "OK"))
        print("   %-14s 正味前進 %.4f（体高比 %.1f%%）基準ズレ %.1f%% %s"
              % (r["name"], r["mag"], r["ratio"] * 100, ao * 100, mark))
    return bad


def bind_translation(rig_path, node_name):
    """素体 glb（アニメ無し）のノード TRS = バインドポーズ。全クリップの共通アンカーに使う。

    🔴 これが無いとクリップ間で腰の基準がズレる: 実測で run の Hip 初期キーは walk より
    Y に 0.51 ずれており（= 12.1 倍スケールで 6.2m）、drift を抜くだけだと
    **walk↔run の切替で体が 6m 跳ぶ**という別のバグを作ってしまう。
    """
    if not os.path.exists(rig_path):
        return None
    _data, js, _bo, _bl = load_glb(rig_path)
    if js.get("animations"):
        return None   # アニメ入り = バインドとは限らない → アンカーに使わない
    for nd in js.get("nodes", []):
        if nd.get("name") == node_name and "translation" in nd:
            return list(nd["translation"])
    return None


def rig_for(path):
    """同じディレクトリの <KEY>_rig.glb を探す。
    ⚠ モーション id に `_` が入る（look_around）ため **rsplit("_",1) でキーを切ってはいけない**。
       実際にこれで look_around だけアンカー処理から漏れ、2.4m のポップが残った（実測）。
    """
    d = os.path.dirname(path)
    stem = os.path.basename(path)[:-4]
    best = None
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if not f.endswith("_rig.glb"):
            continue
        key = f[:-len("_rig.glb")]
        if stem.startswith(key + "_") and (best is None or len(key) > len(best[0])):
            best = (key, os.path.join(d, f))
    return best[1] if best else os.path.join(d, "__no_rig__.glb")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=DEFAULT_DIR)
    ap.add_argument("--files", nargs="*", default=None)
    ap.add_argument("--apply", action="store_true", help="in-place 化を書き戻す（既定は検査のみ）")
    ap.add_argument("--out", default="", help="書き戻し先ディレクトリ（指定時は原本を触らない）")
    ap.add_argument("--no-backup", action="store_true")
    a = ap.parse_args()

    files = a.files or sorted(os.path.join(a.dir, f) for f in os.listdir(a.dir)
                              if f.lower().endswith(".glb")) if os.path.isdir(a.dir) or a.files else []
    if not files:
        _die("対象 glb が無い: %s" % a.dir)

    # --out: 原本を一切触らずステージングへ conform する（= リポジトリに 82MB の blob を積まない）
    if a.out:
        a.apply = True
        os.makedirs(a.out, exist_ok=True)
        # 🔴 v53 実測（Guardian が 1 体まるごと消えた事故）:
        #   Windows は大小文字を区別しないが **既存ファイルの名前を保持する**。
        #   ステージングに過去の別表記（`sen_core_keeper_rig.glb`）が残っていると、
        #   `shutil.copy2` で中身は上書きされるのに **名前は古い小文字のまま**になる。
        #   取り込み側（12_import_guardian_motions）は `<KEY>_rig.glb` を**大小含めて**
        #   照合するため、素体が見つからず**その個体の全モーションが黙って skip** される
        #   → 冷ラン（skel 削除 → 再取込）で SEN_CORE_KEEPER の skel 7 資産が消滅した。
        #   → コピー前に**大小違いの同名ファイルを除去**し、原本と同じ表記を必ず作る。
        #   → コピー後に**実体の表記を読み戻して照合**する（直したつもりを信じない）。
        have = {}
        for f in os.listdir(a.out):
            have.setdefault(f.lower(), []).append(f)
        n_case = 0
        staged = []
        for p in files:
            want = os.path.basename(p)
            for existing in have.get(want.lower(), []):
                if existing != want:
                    os.remove(os.path.join(a.out, existing))
                    n_case += 1
                    print("🔴 ステージングの大小文字ズレを是正: %s → %s" % (existing, want))
            q = os.path.join(a.out, want)
            if not (os.path.exists(q) and os.path.getsize(q) == os.path.getsize(p)
                    and os.path.getmtime(q) >= os.path.getmtime(p)):
                shutil.copy2(p, q)
            actual = next((f for f in os.listdir(a.out) if f.lower() == want.lower()), None)
            if actual != want:
                _die("ステージング名が原本と一致しない（大小文字）: 原本 %s / 実体 %s" % (want, actual))
            staged.append(q)
        files = staged
        print("ステージングへ複製: %s（原本は不変 / 大小是正 %d 件）\n" % (a.out, n_case))

    n_bad = 0
    for p in files:
        rows, (data, js, bin_off, h, bin_len) = analyze(p)
        rig0 = rig_for(p)
        # 🔴 drift が無いクリップも**バインドとの基準ズレ**があれば直す。
        #    実測: look_around だけ無処理のままにしたら、walk（バインドへ寄せた）との間に
        #    0.172 単位 = **2.4m のポップ**が残った（切替のたびに体が飛ぶ = 別の往復を作った）。
        #    「直すものと直さないものを混ぜると、その差分が新しいバグになる」
        for r in rows:
            b = bind_translation(rig0, r["name"])
            r["anchor_off"] = (math.dist(r["vals"][0], b) / h) if b else 0.0
        bad = report(p, rows, h)
        if not bad:
            continue
        n_bad += len(bad)
        if not a.apply:
            continue
        rig = rig0   # 全クリップ共通のアンカー = 素体 glb（<KEY>_rig.glb）のバインド位置
        for r in bad:
            t0, t1 = r["times"][0], r["times"][-1]
            span = (t1 - t0) or 1.0
            fixed = []
            for t, v in zip(r["times"], r["vals"]):
                k = (t - t0) / span
                fixed.append([v[j] - r["drift"][j] * k for j in range(3)])
            anchor = bind_translation(rig, r["name"])
            if anchor:
                # 先頭キーをバインド位置へ揃える（クリップ間で腰の基準を一致させる）
                shift = [anchor[j] - fixed[0][j] for j in range(3)]
                if max(abs(s) for s in shift) > 1e-6:
                    print("   ↳ %s をバインド位置へアンカー: ずれ (%.3f,%.3f,%.3f) を吸収"
                          % (r["name"], shift[0], shift[1], shift[2]))
                    fixed = [[v[j] + shift[j] for j in range(3)] for v in fixed]
            write_acc(data, bin_off, js, r["out"], fixed)
            after = math.sqrt(sum((fixed[-1][j] - fixed[0][j]) ** 2 for j in range(3)))
            # 周期成分（歩容）が残っていることも数値で示す = 「消しすぎていない」ことの証拠
            swing = max(math.dist(fixed[i], fixed[0]) for i in range(len(fixed)))
            print("   → %s を in-place 化: 正味前進 %.4f → %.6f / 歩容の振れは %.4f 残存"
                  % (r["name"], r["mag"], after, swing))
        if not a.no_backup:
            bak = p + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(p, bak)
                print("   （原本を保存: %s）" % os.path.basename(bak))
        # JSON チャンクは min/max を書き換えた可能性があるので**丸ごと組み直す**
        js_bytes = json.dumps(js, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        js_bytes += b" " * ((4 - len(js_bytes) % 4) % 4)
        bin_bytes = bytes(data[bin_off:bin_off + bin_len])   # BIN チャンクは長さで切る（末尾任せにしない）
        pad = (4 - len(bin_bytes) % 4) % 4
        bin_bytes += b"\x00" * pad
        total = 12 + 8 + len(js_bytes) + 8 + len(bin_bytes)
        with open(p, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total))
            f.write(struct.pack("<II", len(js_bytes), 0x4E4F534A))
            f.write(js_bytes)
            f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
            f.write(bin_bytes)
        # 書き戻しの自己検証（silent pass 防止 = CLAUDE.md §6）
        rows2, _ = analyze(p)
        still = [r for r in rows2 if r["ratio"] > IN_PLACE_MAX_RATIO]
        if still:
            _die("書き戻し後もまだ焼き込みが残っている: %s" % [r["name"] for r in still])
        print("   ✅ 再読込で検証: 焼き込み 0 件")

    if not a.apply and n_bad:
        print("\n🔴 FAIL: %d チャネルに前進が焼き込まれている（--apply で in-place 化）" % n_bad)
        return 1
    print("\n✅ 全クリップ in-place（移動はゲームが持つ / アニメは持たない）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
