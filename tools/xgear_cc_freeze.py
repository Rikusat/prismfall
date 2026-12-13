#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_freeze.py — 🔴 L-B を閉じる（Ric 2026-11-13・docs/80 §13.13）: CORE CONQUEST の盤面 B の**画素の基準**。

`xgear_pe_freeze.py`（PRISMFALL の PE の凍結）と同じ器を盤面 B へ広げたもの。新しい仕組みは足していない。
Ric が確認部屋で合格を出した見え（R 群・2026-11-13）を基準にし、CC が盤面 B を触る版で意図しない変化を止める。

三つの基準（どれか外れたら ❌）
-------------------------------
  ① 設定値の一致   … XGearTuning.h の `LB`（PF・CC）の定数と既定のビット。画に出にくい変更も捕まえる
  ② 基準画との画素 … 置いたカメラの框（世界は止まっている = CCRig 8）ごとの 平均輝度 / 明るい画素の割合 / 上位 0.2% の平均
  ③ 見えの決まり   … 向きのある絶対の線（基準からの差ではない）:
       暗い東の下限  d3m・d3mR の L* p10 ≥ 37（空・チーム色・自機を除く = docs/80 §13.6）
       白飛びの芯    ≤ 1.75%（8 框の中央値）🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/80 §13.26）: 線 1.5% → 1.75%・自機の後ろから撮る框は自機の窓（主色と同じ窓）を除いて数える
       主色          青〜藍〜紫 ≥ 0.50 かつ 框ごとの（青〜藍〜紫 + 暖色）の中央値 ≥ 0.90（docs/80 §13.11 = 夕暮れの暖色は主色の外に数えない）
                     🔴 Ric 2026-11-18（C-4H 段 7・台帳 C-337）: 和は框ごとに取ってから中央値（前 = 主色の中央値 + 暖色の中央値 = 自機の大きさで揺れた）
                     🔴 Ric 2026-11-19（C-4H 段 8・台帳 C-341）: 自機の後ろから撮る框（配置の種類 chase = d1・d2m・m2・osw）は自機の窓（暗い東と同じ）を除いて数える = 行の全体

🔴 ① だけだと材を別物に差し替えた変化が通る。② だけだと「暗くして露出で戻した」が通る。③ だけだと決まりの内側の変化が通る。

使い方
------
  # 撮る（UE を 1 本走らせる = 1 ジョブ。content もビルドも触らない）
  py -3 tools/xgear_cc_freeze.py --capture
  # 検査（最後に撮った枚 = Saved/Screenshots/XGearAuto。ほかの dir の枚なら --dir・類の色の状態が違うなら --geo）
  py -3 tools/xgear_cc_freeze.py --check
  # 登録（今の見え = Ric の合格の見えを基準にする。🔴 登録は Ric のもの = 合格の後に 1 回）
  py -3 tools/xgear_cc_freeze.py --register [--dir <枚の dir> --state A --geo B]
  # 陰性対照（設定を 1 つ変えたことにして ❌ が出ること）
  py -3 tools/xgear_cc_freeze.py --check --tamper

床（同じ撮り方を繰り返したときの揺れ）と許容 = data/gate_floors.json の ccfreeze.*
"""
import argparse
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools", "look"))
import lb_gap as G  # noqa: E402

SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
BASE_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearCCBaseline"
META = os.path.join(BASE_DIR, "cc_freeze.json")
TUNING = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearTuning.h")
MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"

# 撮る框（置いたカメラ = 動かない）。d3m / d3mR = 暗い東（下限）・AER = 白飛びと主色を読む 8 框（L-B 段 0 からの組 = REPORT_LB_1〜3 の数と同じ組）
FRAMES = ["v3", "va", "vd", "vf", "d1", "d2m", "m2", "osw", "xcr", "xhp", "xcv", "xrc", "xcp", "xck", "d3m", "d3mR",
          # 🔴 C-2P を閉じる（Ric 2026-11-16）: 増築の框 = 中州・可動橋・くり抜いたコア（上から 2 つ）+ 機体の後ろから 4 つ（コアの内部・中州・コアの入口・外環の縁）。② の画素だけに使う（③ の決まりの組 AER・EAST は前のまま）。
          #    外した 1 = xcc（コアの山の寄り = くり抜いた後は結晶の中に入る）。橋のたもとの框 p_br_head は立った葉の中に入るので使わない
          "xisl", "xbrE", "xcore", "xcoreT", "p_core_in", "p_isle_in", "p_core_front", "p_edge_out"]
AER = ["vf", "va", "vd", "d1", "d2m", "m2", "osw", "xcv"]
# 🔴 C-4H 段 8（Ric 2026-11-19 AC ④）: 自機の窓（暗い東の行と同じ）を掛ける框 = 配置ファイルの frame 行の種類 chase（決め打ちしない）
WIN_ROW0, WIN_COL0, WIN_COL1 = 0.62, 0.25, 0.75
NEG_SHIFT = 0.0   # --neg-main = 180（陰性対照 = 色相を回すと主色の帯が空になる）


def frame_kinds():
    """data/cc_halo_b.txt の frame 行 → {名前: 種類}（aerial / chase）"""
    out = {}
    for ln in open(os.path.join(REPO, "data", "cc_halo_b.txt"), encoding="utf-8"):
        f = [x.strip() for x in ln.split("|")]
        if len(f) >= 3 and f[0] == "frame":
            out[f[1]] = f[2]
    return out
EAST = ["d3m", "d3mR"]
# 足した框（18 の rig の一覧に無い物）= 名前/類/x/y/z/yaw/pitch/fov
XF = ("xcr/aerial/-38/-166/1.5/221/4/60~xcc/aerial/-30/-30/-3/45/14/70~xhp/aerial/-35.57/-97.73/1.8/70/6/80~xcv/aerial/-7/-158/1.8/60/-5/70"
      "~xrc/aerial/-205/-120/22/212/-9/62~xcp/aerial/-20/-42/-4.3/131/-6/75~xck/aerial/52/-98/2/221/-6/60~va/aerial/-190/-190/24/45/-6/75"
      "~vd/aerial/0/-250/28/90/-6/80~vf/aerial/-150/-260/20/60/-5/80"
      "~xisl/aerial/-260/-200/70/36.2/-21.4/70~xbrE/aerial/300/-260/120/137.5/-17/70~xcore/aerial/0/-110/75/90/-36/70~xcoreT/aerial/0/0/140/90/-89.9/60")
# A = 既定へ戻す一覧（🔴 前の状態が残ると次の框が汚れる = xgear.GearShadow を入れ忘れて 1 本を捨てた・docs/59 C-232）
CMD_A = ("ShowFlag.Bloom 2|ShowFlag.Fog 2|ShowFlag.Atmosphere 2|ShowFlag.Tonemapper 2|ShowFlag.PostProcessing 2|ShowFlag.EyeAdaptation 2|ShowFlag.AntiAliasing 2"
         "|ShowFlag.AmbientOcclusion 2|ShowFlag.ScreenSpaceReflections 2|xgear.CCKitFog -1|xgear.CCKitMark -|xgear.CCKitGeom 0|xgear.CCMarkState 0|xgear.CCCoreLook -1"
         "|xgear.LA 511|xgear.LAParam -|xgear.LB -1|xgear.LBParam -|xgear.CCKitAsset -1|xgear.CCKitMoss -|xgear.CCCrystalLook -1|xgear.CCCrystalSort -1|xgear.CCCrystalDup 0"
         "|xgear.CCKitSDF -1|xgear.CCKitSun -1|xgear.CCKitSky -1|xgear.CCKitSunRGB -|xgear.CCKitEV -99|xgear.CCKitVSM -1|xgear.CCKitDFAO -1"
         "|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|xgear.GearShadow 0|xgear.LC -1"
         # 🔴 C-2P: 増築の cvar（橋 = 立った姿・仮の形の印 = 出す・レリック = 2 = 止めた姿。回って上下する物が框に入ると撮るたびに画が動く）
         "|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 0|xgear.CCRoleHullK -1:-1:-1:-1:-1|xgear.CCRoleCamK -1:-1:-1:-1:-1"
         # 🔴 C-4H 段 7（Ric 2026-11-18 = サブ拠点は結晶）: レリックの既定 = 0（置かない）・結晶の樹 = −1（既定の段）・中州の状態の色の見本 = 0（中立）・体へ配る = 1（既定）
         "|xgear.CCSubTree -1|xgear.CCIsleState 0|xgear.CCIsleBody 1"
         # 🔴 C-4H 段 4: 可動橋の腕と索（既定 3）→ 段 5: 葉の道の面 = 床の材（既定 15）+ ASSAULT の船体の倍率（既定 = 表の値）
         "|xgear.CCBridgeLook 15|xgear.CCAssaultHullK -1"
         # 🔴 tune8（Ric 2026-12-12 15:07 の追記 5）: 撮る道具を今の口に合わせて固定 = 空の時刻（昼 = 90 秒に固定・框のリグは時計を止めない = −1 だと框ごとに時刻が混ざる・
         #    前の基準〔2026-11-19〕は空の流れの前 = 昼の見えで撮っていた・昼は雲の量 0）・時刻の固定を邪魔する口・終盤の暗闇・コアの輪・カメラの上げ幅の既定（H = 前の視点を切る）
         "|xgear.CCSkyT 90|xgear.CCNight 1|xgear.CCNightT -1|xgear.CCMorning 0"
         "|xgear.CCDark 1|xgear.CCDarkNow 0|xgear.CCDarkLevel 1|xgear.CCDarkLamp 1|xgear.CCDarkBolt 1|xgear.CCDarkRigFast 0"
         "|xgear.CCCoreRing 1|xgear.CCRingRed 0|xgear.CCRingSplit 0|xgear.CCGlowHold -1|xgear.CCCamViewLow 0"
         # 🔴 tune9 段 1（Ric 2026-12-13 09:35・docs/78 §5z-35）: コアの近くの漂う琥珀の粒（場の息づかい Fd_Mote）= 既定 0（出さない）を固定。--coremote 1 = 消す前の見え
         "|xgear.CCCoreMote 0")
# B = 類の色（形だけ・後処理なし）= 空・チーム色・床を型抜きするための枚
CMD_GEO = ("ShowFlag.Bloom 0|ShowFlag.Fog 0|ShowFlag.Atmosphere 0|ShowFlag.Tonemapper 0|ShowFlag.PostProcessing 0|ShowFlag.EyeAdaptation 0|ShowFlag.AntiAliasing 0"
           "|xgear.CCKitFog 0|xgear.LA 0|xgear.CCKitGeom 1")
CAPTURE_SEC = 360

# 許容（基準からの比の差）。床 = data/gate_floors.json の ccfreeze.*（同じ既定を 2 ラン × 2 回 = 4 枚ずつ: 平均 0.19%・明るい画素 1.5%・上位 0.2% 0.05%）
TOL = (("mean", 0.02), ("bright", 0.10), ("top02", 0.02))
# 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/80 §13.26）: 白飛びの芯の線 1.5% → 1.75%（数え方 = 自機の窓を除く・下の rules()）
P10_MIN, CORE_MAX, MAIN3_MIN, MAIN_WARM_MIN = 37.0, 0.0175, 0.50, 0.90


def capture_cmd(kitasset=None, hullk=None, relic=None, subtree=None, skyt=None, coremote=None):
    # 🔴 C-4H: --kitasset <マスク> = 資産のマスクを渡して撮る（組み込み前に戻した状態 = 8351991 が、登録済みの基準と一致する事を確かめる口）。既定 = -1 = 建てた既定
    cmd_a = CMD_A if kitasset is None else CMD_A.replace("xgear.CCKitAsset -1", "xgear.CCKitAsset %d" % kitasset)
    assert kitasset is None or cmd_a != CMD_A
    # 🔴 C-4H 段 5: --hullk <倍率> = ASSAULT の船体の倍率を渡して撮る（1 = 縮める前 = 自機の後ろから撮る框 p_* を前の基準と比べるとき）
    if hullk is not None:
        c2 = cmd_a.replace("xgear.CCAssaultHullK -1", "xgear.CCAssaultHullK %g" % hullk)
        assert c2 != cmd_a
        cmd_a = c2
    # 🔴 C-4H 段 7: --relic / --subtree = 戻しの検査の口（前の見え = --subtree 0 --relic 2 = 2026-11-18 に登録した基準〔build 49〕と同じ状態）
    if relic is not None:
        c2 = cmd_a.replace("xgear.CCRelic 0", "xgear.CCRelic %d" % relic)
        assert relic == 0 or c2 != cmd_a
        cmd_a = c2
    if subtree is not None:
        c2 = cmd_a.replace("xgear.CCSubTree -1", "xgear.CCSubTree %d" % subtree)
        assert subtree == -1 or c2 != cmd_a
        cmd_a = c2
    # 🔴 tune8 追記 5: --skyt <秒> = 撮る空の時刻を替える（既定 90 = 昼・基準の比べは同じ時刻どうしで）
    if skyt is not None:
        c2 = cmd_a.replace("xgear.CCSkyT 90", "xgear.CCSkyT %g" % skyt)
        assert skyt == 90 or c2 != cmd_a
        cmd_a = c2
    # 🔴 tune9 段 1（docs/78 §5z-35）: --coremote 1 = コアの近くの漂う粒を出す（消す前の見え・登録はしない）
    if coremote is not None:
        c2 = cmd_a.replace("xgear.CCCoreMote 0", "xgear.CCCoreMote %d" % coremote)
        assert coremote == 0 or c2 != cmd_a
        cmd_a = c2
    extra = ("xgear.CCMoteLog 1, xgear.CCSkyT %g, xgear.CCHud 0, xgear.CCFrameABSettle 2.5, xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8"
             % (90 if skyt is None else skyt, XF, ":".join(FRAMES), cmd_a, CMD_GEO))
    return [sys.executable, os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", MAP, "--skip-content", "--skip-build",
            "--lookdev", "--kill", "--lookdev-sec", str(CAPTURE_SEC), "--shots", "2", "--force-attack", "0", "--exec-extra", extra]


def read_settings():
    """XGearTuning.h の namespace LB（PF・CC）の定数と既定のビット。"""
    try:
        src = io.open(TUNING, encoding="utf-8").read()
    except OSError as e:
        print("🔴 Tuning が読めない: %s" % e)
        return {}
    a = src.find("namespace LB")
    if a < 0:
        return {}
    b = src.find("\n}", a)
    blk = src[a:b]
    out = {}
    ns = ""
    for line in blk.splitlines():
        m = re.match(r"\s*namespace (\w+)", line)
        if m:
            ns = m.group(1)
            continue
        m = re.match(r"\s*constexpr float (\w+)\s*=\s*(-?[\d.]+)f?\s*;", line)
        if m:
            out["%s.%s" % (ns, m.group(1))] = float(m.group(2))
            continue
        m = re.match(r"\s*constexpr int32 (\w+)\s*=\s*([^;]+);", line)
        if m:
            expr = m.group(2)
            for k, v in list(out.items()):
                if k.startswith("int."):
                    expr = re.sub(r"\b%s\b" % re.escape(k[4:]), str(int(v)), expr)
            if re.fullmatch(r"[\d+\s]+", expr):
                out["int.%s" % m.group(1)] = float(sum(int(x) for x in expr.split("+")))
    return out


def frame_path(d, name, state):
    c = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, state)))
    c = [q for q in c if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (name, state)]   # 🔴 Windows の glob は大文字小文字を分けない（va と vA）
    return c[0] if len(c) == 1 else None


def stats(path):
    a = np.asarray(Image.open(path).convert("L")).astype(np.float32).ravel()
    a.sort()
    n = a.size
    return {"mean": float(a.mean()), "top02": float(a[int(n * 0.998):].mean()), "bright": float((a >= 200).mean() * 100.0)}


def hue_stats(rgb, m, shift=0.0):
    c = rgb.astype(np.float32) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    dd = mx - mn
    h = np.zeros_like(mx)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nz = dd > 1e-6
    rm = nz & (mx == r)
    gm = nz & (mx == g) & ~rm
    bm = nz & ~rm & ~gm
    h[rm] = (60 * ((g[rm] - b[rm]) / dd[rm])) % 360
    h[gm] = 60 * ((b[gm] - r[gm]) / dd[gm]) + 120
    h[bm] = 60 * ((r[bm] - g[bm]) / dd[bm]) + 240
    s = np.where(mx > 1e-6, dd / np.maximum(mx, 1e-6), 0)
    w, hh = s[m], (h[m] + shift) % 360
    tot = max(1e-6, float(w.sum()))
    return float(w[(hh >= 195) & (hh <= 320)].sum() / tot), float(w[(hh < 60) | (hh > 330)].sum() / tot)


def rules(d, state, geo):
    """③ 見えの決まり（tools/look/lb_gap.py = L-B 段 0 からの同じ計器）。枚が足りなければ None（= 未測定）。"""
    idx = {c: i + 1 for i, c in enumerate(G.GEOM_ORDER)}
    team = [idx[c] for c in ("BASE_A", "BASE_B", "GLOW_A", "GLOW_B")]
    out = {}
    for n in EAST:
        p, ip = frame_path(d, n, state), frame_path(d, n, geo)
        if not p or not ip:
            out["p10_" + n] = None
            continue
        rgb, _valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        L, _ = G.lstar(rgb)
        keep = (cm != 0) & ~np.isin(cm, team)
        keep[int(0.62 * L.shape[0]):, int(0.25 * L.shape[1]):int(0.75 * L.shape[1])] = False   # 自機
        out["p10_" + n] = float(np.percentile(L[keep], 10))
    core, core0, hs, hs0 = [], [], [], []
    kinds = frame_kinds()
    chase = [n for n in AER if kinds.get(n) == "chase"]
    out["aer_chase"] = chase
    for n in AER:
        p, ip = frame_path(d, n, state), frame_path(d, n, geo)
        if not p or not ip:
            continue
        rgb, valid = G.load(p)
        cm = G.class_map(ip, (rgb.shape[1], rgb.shape[0]))
        sky = cm == 0
        core0.append(G.metrics(rgb, valid, sky, None).get("E1_core_area", float("nan")))   # 参考 = 窓なし（tune9 段 0 までの数え方）
        if n in chase:
            # 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/80 §13.26）: 白飛びの芯も自機の窓（主色と同じ窓）を除く = 窓の画素は芯にも面にも数えない
            #    （類の色の枚 B に自機が元の見えで写り、後ろの床や岩の類に数えられていた = 芯の 24〜45% が自機の光る縁・tools/look/beta/tune9/img/core_marks_noon.jpg）
            sky = sky.copy()
            sky[int(WIN_ROW0 * sky.shape[0]):, int(WIN_COL0 * sky.shape[1]):int(WIN_COL1 * sky.shape[1])] = True
        core.append(G.metrics(rgb, valid, sky, None).get("E1_core_area", float("nan")))
        mh = cm != 0
        hs0.append(hue_stats(rgb, mh, NEG_SHIFT))   # 参考 = 窓なし（前の数え方）
        if n in chase:
            # 🔴 C-4H 段 8（Ric 2026-11-19 AC ④）: 自機の窓（暗い東の行と同じ）を除く
            mh = mh.copy()
            mh[int(WIN_ROW0 * mh.shape[0]):, int(WIN_COL0 * mh.shape[1]):int(WIN_COL1 * mh.shape[1])] = False
        hs.append(hue_stats(rgb, mh, NEG_SHIFT))
    out["aer_n"] = len(core)
    out["white_core"] = float(np.median(core)) if core else None
    out["white_core_nowin"] = float(np.median(core0)) if core0 else None   # 参考 = 窓なし（tune9 段 0 までの数え方）
    out["white_core_fr"] = {n: (float(c), float(c0)) for n, c, c0 in zip([q for q in AER if frame_path(d, q, state) and frame_path(d, q, geo)], core, core0)}
    out["main3"] = float(np.median([h[0] for h in hs])) if hs else None
    out["warm"] = float(np.median([h[1] for h in hs])) if hs else None
    out["sum_fr"] = float(np.median([h[0] + h[1] for h in hs])) if hs else None   # 🔴 C-4H 段 7（Ric 2026-11-18）: 框ごとの（主色 + 暖色）の中央値
    out["main3_nowin"] = float(np.median([h[0] for h in hs0])) if hs0 else None   # 参考 = 窓なし（段 7 までの数え方）
    return out


def rule_lines(r):
    """(名前, 値の文字列, 合否 / None = 未測定)"""
    res = []
    for n in EAST:
        v = r.get("p10_" + n)
        res.append(("暗い東の下限 %s の L* p10 ≥ %.0f" % (n, P10_MIN), "未測定" if v is None else "%.1f" % v, None if v is None else v >= P10_MIN))
    v = r.get("white_core")
    v0 = r.get("white_core_nowin")
    res.append(("白飛びの芯 ≤ %.2f%%（%d 框の中央値・自機の後ろからの框 %s は自機の窓を除く）" % (CORE_MAX * 100, r.get("aer_n", 0), "・".join(r.get("aer_chase") or [])),
                "未測定" if v is None else "%.2f%%（参考: 窓なしの前の数え方 %s）" % (v * 100, "—" if v0 is None else "%.2f%%" % (v0 * 100)), None if v is None else v <= CORE_MAX))
    m, w, sf = r.get("main3"), r.get("warm"), r.get("sum_fr")
    ok = None if (m is None or sf is None) else (m >= MAIN3_MIN and sf >= MAIN_WARM_MIN)
    nw = r.get("main3_nowin")
    res.append(("主色 ≥ %.2f かつ 框ごとの（主色 + 暖色）の中央値 ≥ %.2f（自機の後ろからの框 %s は自機の窓を除く）" % (MAIN3_MIN, MAIN_WARM_MIN, "・".join(r.get("aer_chase") or [])),
                "未測定" if (m is None or sf is None) else "%.3f / %.3f（参考: 窓なしの主色 %s・中央値の和 %.3f）" % (m, sf, "%.3f" % nw if nw is not None else "—", m + w), ok))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", action="store_true", help="UE を 1 本走らせて框を撮る（1 ジョブ）")
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tamper", action="store_true", help="陰性対照: 設定を 1 つ変えたことにして ❌ が出るか")
    ap.add_argument("--dir", default=SHOT_DIR)
    ap.add_argument("--state", default="A", help="見えの状態の札（既定 A）")
    ap.add_argument("--geo", default="B", help="類の色の状態の札（--capture で撮った枚 = B。状態を並べたランの枚なら B1…B6 のどれか）")
    ap.add_argument("--json", default="")
    ap.add_argument("--kitasset", type=int, default=None, help="--capture: xgear.CCKitAsset のマスクを渡して撮る（既定 = -1 = 建てた既定。8351991 = C-4H の資産の組み込み前）")
    ap.add_argument("--neg-main", action="store_true", help="陰性対照: AER の色相を 180° 回して ③ の主色の行を数える（❌ になるはず・登録はしない）")
    ap.add_argument("--relic", type=int, default=None, help="--capture: xgear.CCRelic（C-4H 段 7・既定 0 = 置かない / 2 = 止めた姿 = 前の見え）")
    ap.add_argument("--subtree", type=int, default=None, help="--capture: xgear.CCSubTree（C-4H 段 7・既定 −1 = 既定の段 / 0 = 樹なし = 前の見え）")
    ap.add_argument("--skyt", type=float, default=None, help="--capture: 撮る空の時刻 秒（既定 90 = 昼・tune8 追記 5）")
    ap.add_argument("--hullk", type=float, default=None, help="--capture: xgear.CCAssaultHullK（C-4H 段 5・1 = 縮める前の ASSAULT）")
    ap.add_argument("--coremote", type=int, default=None, help="--capture: xgear.CCCoreMote（tune9 段 1・既定 0 = コアの近くの漂う粒を出さない / 1 = 消す前の見え）")
    a = ap.parse_args()
    if a.coremote not in (None, 0) and a.register:
        sys.exit("[CC-FREEZE] 🔴 --coremote 1（消す前の見え）では登録しない")
    if a.neg_main:
        # 🔴 C-4H 段 8: 陰性対照 = 色相を 180° 回す（主色の帯が空になる = ③ の主色の行が ❌ になるはず）。登録はさせない
        global NEG_SHIFT
        NEG_SHIFT = 180.0
        if a.register:
            sys.exit("[CC-FREEZE] 🔴 --neg-main（陰性対照）では登録しない")

    if a.capture:
        for p in glob.glob(os.path.join(SHOT_DIR, "frame_*.png")):
            os.remove(p)   # 前のランの枚を黙って拾わない
        env = dict(os.environ, XGEAR_RUN_BY="cc")
        rc = subprocess.call(capture_cmd(a.kitasset, a.hullk, a.relic, a.subtree, a.skyt, a.coremote), cwd=REPO, env=env)   # 🔴 C-4H 段 7: --relic / --subtree
        n = len(glob.glob(os.path.join(SHOT_DIR, "frame_*_%s.png" % a.state)))
        print("[CC-FREEZE] 撮影 exit=%d ・状態 %s の枚 %d / %d" % (rc, a.state, n, len(FRAMES)))
        return 0 if (rc == 0 and n == len(FRAMES)) else 1

    cur = read_settings()
    if not cur:
        print("🔴 設定が 1 件も読めない — 凍結できない")
        return 1
    have = {n: frame_path(a.dir, n, a.state) for n in FRAMES}
    have = {n: p for n, p in have.items() if p}

    if a.register:
        if len(have) != len(FRAMES):
            print("🔴 基準にする枚が足りない（%d / %d）— 登録しない: 無い = %s" % (len(have), len(FRAMES), ", ".join(n for n in FRAMES if n not in have)))
            return 1
        r = rules(a.dir, a.state, a.geo)
        bad = [x for x in rule_lines(r) if x[2] is not True]
        if bad:
            print("🔴 見えの決まりを満たしていない枚は基準にしない:")
            for name, val, ok in bad:
                print("    %s = %s %s" % (name, val, "未測定" if ok is None else "❌"))
            return 1
        prev = json.loads(io.open(META, encoding="utf-8").read()) if os.path.exists(META) else None
        os.makedirs(BASE_DIR, exist_ok=True)
        meta = {"settings": cur, "capture_cmd": "py -3 tools/xgear_cc_freeze.py --capture（= " + " ".join(capture_cmd()[1:11]) + " … --exec-extra は capture_cmd() の中）",
                "state": a.state, "shots": {}, "rules": r}
        for n, p in have.items():
            shutil.copy2(p, os.path.join(BASE_DIR, n + ".png"))
            meta["shots"][n] = stats(p)
        io.open(META, "w", encoding="utf-8").write(json.dumps(meta, ensure_ascii=False, indent=2))
        print("[CC-FREEZE] ✅ 凍結しました — 設定 %d 件 / 画 %d 枚 / 決まり %d 行（前の基準 = %s）" % (len(cur), len(meta["shots"]), len(rule_lines(r)), "あり" if prev else "無し = 初めての登録"))
        for name, val, _ok in rule_lines(r):
            print("    %s = %s" % (name, val))
        if a.json:
            io.open(a.json, "w", encoding="utf-8").write(json.dumps(meta, ensure_ascii=False, indent=1))
        return 0

    # ---- 検査 ----
    if not os.path.exists(META):
        print("🔴 **未凍結**（--register をしていない）= これは合格ではない")
        return 1
    meta = json.loads(io.open(META, encoding="utf-8").read())
    base = meta.get("settings", {})
    print("[CC-FREEZE] 🔴 この撮り方の枚と比べます（違う構図の枚は無意味）: %s" % meta.get("capture_cmd", "?"))
    if a.tamper:
        k0 = sorted(cur)[0]
        cur = dict(cur)
        cur[k0] = cur[k0] + 1.0
        print("[CC-FREEZE] 🔴 **陰性対照**: %s を +1.0 して検査する" % k0)
    ng = []
    for k in sorted(set(base) | set(cur)):
        b, c = base.get(k), cur.get(k)
        if b is None:
            ng.append("%s: 基準に無い（新しく足された）" % k)
        elif c is None:
            ng.append("%s: 現物に無い（消された）" % k)
        elif abs(b - c) > 1e-6:
            ng.append("%s: 基準 %s → 現物 %s" % (k, b, c))
    print("[CC-FREEZE] ① 設定値: %d 件を照合 — %s" % (len(base), "✅ 一致" if not ng else "🔴 %d 件が不一致" % len(ng)))
    for x in ng:
        print("    🔴 " + x)

    pix_ng, n_cmp, worst = [], 0, {k: 0.0 for k, _ in TOL}
    for n, bs in meta.get("shots", {}).items():
        p = have.get(n)
        if not p:
            continue
        n_cmp += 1
        cs = stats(p)
        for key, tol in TOL:
            bv, cv = bs[key], cs[key]
            d = abs(bv - cv) / max(1e-6, abs(bv)) if key != "bright" else abs(bv - cv) / max(0.5, abs(bv))   # 明るい画素は 0.5% を分母の下限に（0 に近い框で比が暴れない）
            worst[key] = max(worst[key], d)
            if d > tol:
                pix_ng.append("%s %s: 基準 %.2f → 現物 %.2f（%.0f%% 差・許容 %.0f%%）" % (n, key, bv, cv, d * 100, tol * 100))
    if n_cmp != len(meta.get("shots", {})):
        pix_ng.append("比較できた枚 %d / %d（足りない = 未測定。合格ではない）" % (n_cmp, len(meta.get("shots", {}))))
    print("[CC-FREEZE] ② 画素: %d 枚を照合 — %s ｜ いちばん大きい差 = 平均 %.1f%%・明るい画素 %.1f%%・上位 0.2%% %.1f%%" % (
        n_cmp, "✅ 一致" if not pix_ng else "🔴 %d 件が不一致" % len(pix_ng), worst["mean"] * 100, worst["bright"] * 100, worst["top02"] * 100))
    for x in pix_ng:
        print("    🔴 " + x)

    r = rules(a.dir, a.state, a.geo)
    rl = rule_lines(r)
    rule_ng = [x for x in rl if x[2] is not True]
    print("[CC-FREEZE] ③ 見えの決まり: %d 行 — %s" % (len(rl), "✅" if not rule_ng else "🔴 %d 行" % len(rule_ng)))
    br = meta.get("rules", {})
    for (name, val, ok), (_n2, bval, _ok2) in zip(rl, rule_lines(br)):
        print("    %s %s = %s（基準 %s）" % ("✅" if ok else ("🔴 未測定" if ok is None else "🔴"), name, val, bval))

    ok = not ng and not pix_ng and not rule_ng
    print("[CC-FREEZE] %s（① 設定 かつ ② 画素 かつ ③ 決まり）" % ("✅ 凍結どおり" if ok else "❌ 凍結から外れた"))
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps({"ok": ok, "settings_ng": ng, "pixel_ng": pix_ng, "worst": worst, "rules": r}, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
