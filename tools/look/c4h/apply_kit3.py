# -*- coding: utf-8 -*-
"""C-4H 段 4（資産の役）: 機体の受け入れ・kit の Python への変更を 1 回で当てる / 戻す（前の版 = tools/look/c4h/apply_kit.py と同じ作り）。

  なぜ台本か: tools/c2n/kit/export_ue.py の digest() は kit の .py と assets/ai_processed/cc_kit/*.glb を読む。kit の .py を書き換えた時点で、
  次の `ready --field cc`（--skip-content 無し）が盤面 B の建材を建て直す = 「本物の書き出し」が実装役の知らない間に起きる。
  tools/ue/17_build_cc_basin.py も xgear_cache の入力（スクリプト本体）= 書き換えた時点で次の content が 17 を走らせる。
  → 資産の役は影の写し（scratch）で作って試し、本物へ当てるのは実装役がこの台本を回した時だけ。

  py -3 -X utf8 tools/look/c4h/apply_kit3.py --check            # 何も書かない: 置き換える所が各 1 か所ずつ在るか・当てた後の sha
  py -3 -X utf8 tools/look/c4h/apply_kit3.py                    # 当てる（前のファイルを tools/look/c4h/kit_before3/ へ写してから）
  py -3 -X utf8 tools/look/c4h/apply_kit3.py --revert           # 戻す（kit_before3/ の写しをバイトのまま戻す・新しく作ったファイルは消す）
  py -3 -X utf8 tools/look/c4h/apply_kit3.py --root <別の木>    # 影の写しへ当てる（資産の役の試し）
  py -3 -X utf8 tools/look/c4h/apply_kit3.py --only gear        # 機体の分だけ（patches_gear）/ --only kit = 盤面の分だけ（patches_kit）

  置き換えの中身 = tools/look/c4h/assets3/patches_gear.py（cc_gear_intake.py・17）・patches_kit.py（kit・18）。🔴 C++ は変えない。
"""
import argparse
import hashlib
import importlib.util
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BEFORE = os.path.join(HERE, "kit_before3")
PATCH_DIR = os.path.join(HERE, "assets3")


def _load(name):
    p = os.path.join(PATCH_DIR, name + ".py")
    if not os.path.exists(p):
        return [], []
    spec = importlib.util.spec_from_file_location("c4h3_" + name, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(getattr(mod, "P", [])), list(getattr(mod, "NEW", []))


def _sha(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--only", default="", help="gear / kit（既定 = 両方）")
    a = ap.parse_args()
    groups = [g for g in ("gear", "kit") if not a.only or a.only == g]
    P, NEW = [], []
    for g in groups:
        p_, n_ = _load("patches_" + g)
        P += p_
        NEW += n_
    root = os.path.abspath(a.root)
    real = os.path.normcase(root) == os.path.normcase(REPO)
    bdir = BEFORE if real else os.path.join(root, "_kit_before3")
    if a.revert:
        n = 0
        for rel, _ in P:
            src = os.path.join(bdir, rel.replace("/", "__"))
            if not os.path.exists(src):
                print("[C4H3-KIT] 🔴 戻す写しが無い: %s" % src)
                return 1
            shutil.copyfile(src, os.path.join(root, rel))
            n += 1
        for rel, _txt in NEW:
            p = os.path.join(root, rel)
            if os.path.exists(p):
                os.remove(p)
                n += 1
        print("[C4H3-KIT] 戻した %d ファイル（%s の写しをバイトのまま・新しいファイルは消した）" % (n, bdir))
        return 0
    out, rc = [], 0
    for rel, subs in P:
        path = os.path.join(root, rel)
        raw = open(path, "rb").read()
        crlf = b"\r\n" in raw
        txt = raw.decode("utf-8").replace("\r\n", "\n")
        done = sum(1 for old, new in subs if new in txt)
        if done == len(subs):
            print("[C4H3-KIT] %s: もう当たっている（%d か所とも後の形）= 何もしない" % (rel, len(subs)))
            continue
        for k, (old, new) in enumerate(subs):
            n = txt.count(old)
            if new in txt and n == (1 if old in new else 0):
                continue
            if n != 1:
                print("[C4H3-KIT] 🔴 %s: 置き換え %d の前の形が %d か所（1 か所のはず）= このファイルは土台が違う → 当てない" % (rel, k + 1, n))
                rc = 1
                break
            txt = txt.replace(old, new)
        else:
            new_raw = (txt.replace("\n", "\r\n") if crlf else txt).encode("utf-8")
            out.append((rel, path, raw, new_raw, len(subs)))
    new_out = []
    for rel, body in NEW:
        path = os.path.join(root, rel)
        b = body.encode("utf-8")
        if os.path.exists(path):
            if open(path, "rb").read().replace(b"\r\n", b"\n") == b:
                print("[C4H3-KIT] %s: もう在る（中身が同じ）= 何もしない" % rel)
                continue
            print("[C4H3-KIT] 🔴 %s: 同じ名前の別の中身が在る = 当てない" % rel)
            rc = 1
            continue
        new_out.append((rel, path, b))
    if rc:
        print("[C4H3-KIT] 🔴 1 つでも土台が違えば、どのファイルも書かない")
        return rc
    for rel, path, raw, new_raw, n in out:
        print("[C4H3-KIT] %s: 置き換え %d か所 ｜ sha256（改行をそろえて）%s… → %s…%s" % (rel, n, _sha(raw)[:12], _sha(new_raw)[:12], "（書かない = --check）" if a.check else ""))
        if not a.check:
            os.makedirs(bdir, exist_ok=True)
            bk = os.path.join(bdir, rel.replace("/", "__"))
            if not os.path.exists(bk):
                with open(bk, "wb") as fh:
                    fh.write(raw)
            with open(path, "wb") as fh:
                fh.write(new_raw)
    for rel, path, b in new_out:
        print("[C4H3-KIT] %s: 新しいファイル ｜ sha256 %s…%s" % (rel, _sha(b)[:12], "（書かない = --check）" if a.check else ""))
        if not a.check:
            with open(path, "wb") as fh:
                fh.write(b)
    if not a.check and (out or new_out):
        print("[C4H3-KIT] 当てた %d ファイル + 新しい %d ファイル（前の写し = %s）。戻す = --revert" % (len(out), len(new_out), bdir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
