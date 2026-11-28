# -*- coding: utf-8 -*-
"""Lumina SFX の目録の音を、後の処理なしでそのまま WAV に書き出す（陽性対照・素材の下見・層の材料）。

  py -3 -X utf8 tools/audio/xgear_sfx_raw.py --dest <dir> id1 id2 …        目録の id をそのまま（1 層・マクロなし）
  py -3 -X utf8 tools/audio/xgear_sfx_raw.py --dest <dir> --spec a.json …  設計の JSON（{"id": …, "layers": […]}）をそのまま
  🔴 Node = C:/Program Files/nodejs/node.exe（v24）をこのコマンドの中だけ PATH の先頭へ（PC の PATH・nvm は触らない）。
  🔴 書き出した WAV は git に入れない（LICENSE = 音の束を配らない）。--dest は assets/audio/cc/ の下か作業場所。
  返り = 1 行ずつ「id 長さ 最大 dBFS」。1 つでも失敗 = 終わりのコード 1。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xgear_sfx_render import DEF_LUMINA, DEF_NODE, node_version_ok  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def render_design(design, node=DEF_NODE, lumina=DEF_LUMINA, tmp=None):
    """設計 1 つ → (波 float64 モノ, fs, Lumina の結果)。失敗 = RuntimeError"""
    own = tmp is None
    tmp = tmp or tempfile.mkdtemp(prefix="xg_raw_")
    try:
        dpath = os.path.join(tmp, design["id"] + ".json")
        with open(dpath, "w", encoding="utf-8") as f:
            json.dump(design, f, ensure_ascii=False)
        env = dict(os.environ)
        env["PATH"] = os.path.dirname(node) + os.pathsep + env.get("PATH", "")
        cmd = [node, "--experimental-strip-types", "--disable-warning=ExperimentalWarning", "scripts/remix.mjs", "--spec", dpath, "--format", "wav", "--dest", tmp]
        r = subprocess.run(cmd, cwd=lumina, capture_output=True, text=True, encoding="utf-8", env=env, timeout=600)
        line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.strip().startswith("{")), "")
        try:
            res = json.loads(line) if line else {}
        except json.JSONDecodeError:
            res = {}
        if r.returncode != 0 or not res.get("file"):
            raise RuntimeError("Lumina が通らない（終わり %d）: %s" % (r.returncode, (r.stderr or r.stdout)[-400:]))
        y, fs = sf.read(res["file"], dtype="float64", always_2d=True)
        return y.mean(axis=1), fs, res
    finally:
        if own:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--spec", action="append", default=[])
    a = ap.parse_args()
    ok, v = node_version_ok(DEF_NODE)
    if not ok:
        print("🔴 Node が 22.12 に足りない: %s" % v)
        return 1
    os.makedirs(a.dest, exist_ok=True)
    designs = [{"id": "raw-" + i, "layers": [{"id": i}], "_out": i} for i in a.ids]
    for p in a.spec:
        d = json.load(open(p, encoding="utf-8"))
        d["_out"] = d.get("id") or os.path.splitext(os.path.basename(p))[0]
        designs.append(d)
    bad = 0
    for d in designs:
        out = d.pop("_out")
        try:
            y, fs, res = render_design(d)
        except Exception as e:  # noqa: BLE001
            print("🔴 %s: %s" % (out, e))
            bad += 1
            continue
        sf.write(os.path.join(a.dest, out + ".wav"), y, fs, subtype="FLOAT")
        print("%s %.0f ms 最大 %.1f dBFS%s" % (out, 1000.0 * len(y) / fs, 20 * np.log10(max(float(np.abs(y).max()), 1e-12)), "" if res.get("pass") else "（Lumina の QA 不通過）"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
