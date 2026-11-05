#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_pe_freeze.py — 🔴 v150 §1 / docs/69 §2.6: **PE の演出を凍結する**。

なぜ要るか
----------
PE の見え（マテリアル・emissive・ライト・モーション）は Ric 承認済みである。
CC が PE に触る版が続くので、**意図せぬ変化を機械で止める**。

既存の `xgear_title_freeze.py`（v61 / docs/13 §24）と**同じ機構**を広げたもの。
実績のある器を使い、新しい仕組みを発明しない。

🔴 二重の基準（どちらか外れたら ❌）
-----------------------------------
  ① **基準画との画素差**  … 見えが変わっていないか
  ② **設定値の一致**      … 値が変わっていないか（画に出ない変更も捕まえる）

🔴 ①だけだと「ライトを半分にしてカメラを近づけた」が通る。
🔴 ②だけだと「材を別物に差し替えたが数値は同じ」が通る。

使い方
------
  # 登録（今の見え = 承認画を基準にする）
  py -3 tools/xgear_pe_freeze.py --register
  # 🔴 v201: 何本か撮った中から選んだ枚を基準にする（最後に走ったランの枚を黙って拾わない）
  py -3 tools/xgear_pe_freeze.py --register --from <選んだ枚.png>

🔴 v201 追記（docs/59 C-102 / docs/56 §5.108）: この撮り方の画素の側は、同じ設定の 6 本で
   平均 18.5〜27.8・発光画素 1.59〜4.70% と散る（確認部屋のボタンを順に押すリグが動いている框 = 出来事と構図が毎回違う）。
   1 本の ❌ は「見えが変わった」ではなく「外れた回」のことがある。❌ が出たら 2 本撮り直して読むこと。床 = data/gate_floors.json の pefreeze.*

  # 検査
  py -3 tools/xgear_pe_freeze.py --check

  # 陰性対照（設定を 1 つ変えたら ❌ が出ること）
  py -3 tools/xgear_pe_freeze.py --check --tamper
"""
import argparse
import glob
import io
import json
import os
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
BASE_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearPEBaseline"
META = os.path.join(BASE_DIR, "pe_freeze.json")
TUNING = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearTuning.h")

# 🔴 凍結する設定値（名前 = XGearTuning.h の定数名）。
#   マテリアル / emissive / ライト lm・半径 / モーション係数 を網羅する。
KEYS = [
    # --- 大 PE の滲み（マテリアル + emissive）
    "BigPeBleedScale", "BigPeBleedGainL", "BigPeBleedGainXL",
    # --- 金色 SENTRY（v144 §2）
    "GoldOpacity", "GoldEmissive", "GoldLightLm", "GoldLightRM", "GoldPct",
    # --- KING_DROP の提灯
    "KingDropBleedGain", "KingDropTintR", "KingDropTintG", "KingDropTintB",
    # --- モーション（v132 / docs/67 §4）
    "CrabHz", "CrabAmpDeg", "IdleHz0", "IdleHz1", "IdleHz2",
]


def read_settings():
    """XGearTuning.h から凍結対象の定数を読む（値の単一真実源）。"""
    try:
        src = io.open(TUNING, encoding="utf-8").read()
    except OSError as e:
        print(f"🔴 Tuning が読めない: {e}")
        return {}
    out = {}
    for k in KEYS:
        m = re.search(r"\b" + re.escape(k) + r"\s*=\s*([-\d.]+)f?\s*;", src)
        if m:
            out[k] = float(m.group(1))
    return out


def stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    px = sorted(im.getdata())
    n = len(px)
    top = px[int(n * 0.998):]
    return {"mean": sum(px) / n,
            "p99": px[int(n * 0.99)],
            "top02": sum(top) / max(1, len(top)),
            "bright": sum(1 for v in px if v >= 200) / n * 100.0}


def newest_shots():
    return sorted(glob.glob(os.path.join(SHOT_DIR, "shot_*.png")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--from", dest="src", nargs="*", default=None,
                    help="v201: --register で基準にする枚（省くと SHOT_DIR の shot_*.png = 最後に走ったラン）")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tamper", action="store_true",
                    help="🔴 陰性対照: 設定を 1 つ変えたことにして ❌ が出るかを見る")
    a = ap.parse_args()

    cur = read_settings()
    if not cur:
        print("🔴 設定が 1 件も読めない — 凍結できない")
        return 1

    if a.register:
        os.makedirs(BASE_DIR, exist_ok=True)
        shots = [os.path.abspath(x) for x in a.src] if a.src else newest_shots()
        if not shots or not all(os.path.exists(x) for x in shots):
            print("🔴 基準にする枚が無い — 登録しない")
            return 1
        # 🔴 v151: **撮影条件を基準に同梱する**。
        #   画はファイル名で突き合わせるので、**別の構図のランで撮った同名の画**と
        #   比べてしまう（v151 で実際に起きた = 「PE の見えが変わった」と誤報）。
        #   → 基準に撮影コマンドを書き、検査時に必ず表示する。
        CAP = ("py -3 tools/xgear_ready.py --skip-content --practice --nomenu --lookdev "
               "--lookdev-sec 32 --shots \"20\" "
               "--exec-extra \"xgear.AutoPilot 0, xgear.IdleFwd 0, xgear.PracticeT 295, xgear.PracTest 3\"")   # 🔴 v200: 前進を止める（候補 3 は同じ枚の平均が 14〜30 と揺れる = 床が閾値を超える。止めれば 18.5〜21.7）
        meta = {"settings": cur, "capture_cmd": CAP, "shots": {}}
        for s in shots:
            b = os.path.basename(s)
            shutil.copy2(s, os.path.join(BASE_DIR, b))
            meta["shots"][b] = stats(s)
            print(f"[PE-FREEZE] 基準画を登録: {b}")
        io.open(META, "w", encoding="utf-8").write(
            json.dumps(meta, ensure_ascii=False, indent=2))
        print(f"[PE-FREEZE] ✅ 凍結しました — 設定 {len(cur)} 件 / 画 {len(meta['shots'])} 枚")
        for k, v in sorted(cur.items()):
            print(f"    {k:22s} = {v}")
        return 0

    # ---- 検査 ----
    if not os.path.exists(META):
        print("🔴 **未凍結**（--register をしていない）= これは合格ではない")
        return 1
    meta = json.loads(io.open(META, encoding="utf-8").read())
    base = meta.get("settings", {})
    if meta.get("capture_cmd"):
        print("[PE-FREEZE] 🔴 **この構図で撮った画と比べます**（違う構図の画は無意味）:")
        print("    " + meta["capture_cmd"])
    if a.tamper:
        # 🔴 陰性対照: 1 つだけ値を動かす（実ファイルは触らない）
        k0 = sorted(cur)[0]
        cur = dict(cur)
        cur[k0] = cur[k0] + 1.0
        print(f"[PE-FREEZE] 🔴 **陰性対照**: {k0} を +1.0 して検査する")

    ng = []
    # ① 設定値
    for k in sorted(set(base) | set(cur)):
        b, c = base.get(k), cur.get(k)
        if b is None:
            ng.append(f"{k}: 基準に無い（新しく足された）")
        elif c is None:
            ng.append(f"{k}: 現物に無い（消された）")
        elif abs(b - c) > 1e-6:
            ng.append(f"{k}: 基準 {b} → 現物 {c}")
    print(f"[PE-FREEZE] ① 設定値: {len(base)} 件を照合 — "
          f"{'✅ 一致' if not ng else '🔴 ' + str(len(ng)) + ' 件が不一致'}")
    for x in ng:
        print(f"    🔴 {x}")

    # ② 画素
    pix_ng = []
    n_cmp = 0
    for b, bs in meta.get("shots", {}).items():
        p = os.path.join(SHOT_DIR, b)
        if not os.path.exists(p):
            continue
        n_cmp += 1
        cs = stats(p)
        for key, tol in (("mean", 0.25), ("bright", 0.35), ("top02", 0.20)):
            bv, cv = bs[key], cs[key]
            d = abs(bv - cv) / max(1e-6, abs(bv))
            if d > tol:
                pix_ng.append(f"{b} {key}: 基準 {bv:.2f} → 現物 {cv:.2f}（{d*100:.0f}% 差）")
    if n_cmp == 0:
        print("[PE-FREEZE] ② 画素: 🔴 **比較できる画が 0 枚**（= 未測定。合格ではない）")
        pix_ng.append("比較画 0 枚")
    else:
        print(f"[PE-FREEZE] ② 画素: {n_cmp} 枚を照合 — "
              f"{'✅ 一致' if not pix_ng else '🔴 ' + str(len(pix_ng)) + ' 件が不一致'}")
    for x in pix_ng:
        print(f"    🔴 {x}")

    ok = not ng and not pix_ng
    print(f"[PE-FREEZE] {'✅ 凍結どおり' if ok else '❌ 凍結から外れた'}"
          f"（① 設定 かつ ② 画素 の両方が条件）")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
