# -*- coding: utf-8 -*-
"""新しい効果音を Lumina SFX で書き出し、大きさを種類ごとに揃えて assets/audio/cc/new/ に置く。

流れ（1 つの音ごと）:
  1. data/audio/cc_sfx_specs.json の design を Lumina の remix.mjs --spec に渡して WAV を書き出す（種は Lumina の既定 = 同じ設計なら同じ音）。
  2. 高域を切る（lpf_hz・耳に刺さる音を避ける）。ループは輪のまま切る（つなぎ目を壊さない）。
  3. 鳴っている所の K 重みの大きさを target_lufs へ合わせる。真の最大が上限（pri 1〜2 = −1 dBTP / ほか −3 dBTP）を越えるなら、上限まで下げて「足りない dB」を書く。
  4. 16 ビットの WAV（44.1 kHz・モノ）で書く。突合の表 data/audio/cc_sfx_manifest.json に sha256・大きさ・設計の sha256・使った録音を書く。
🔴 Node は 22.12 以上を要る。既定 = C:/Program Files/nodejs/node.exe（Ric の指示 = フルパスで呼ぶ・PC の PATH と nvm は触らない）。足りなければ止まる。
🔴 失敗した音を飛ばして続けない（1 つでも失敗 = 終わりのコード 1・表は書かない）。

使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_render.py              全部
  py -3 -X utf8 tools/audio/xgear_sfx_render.py --only a,b   一部（表は前の行を残して書き換える）
  py -3 -X utf8 tools/audio/xgear_sfx_render.py --check      書き出さずに、置いてある WAV を表と突き合わせる
  py -3 -X utf8 tools/audio/xgear_sfx_render.py --listen     聴く用のフォルダ（前 → 新の順の番号つき）も作る
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight, lufs_integrated, resample_poly, SIL  # noqa: E402

DEF_NODE = os.environ.get("XGEAR_NODE", r"C:\Program Files\nodejs\node.exe")
DEF_LUMINA = os.environ.get("XGEAR_LUMINA", os.path.join(os.path.expanduser("~"), ".claude", "skills", "lumina-sfx"))
SPECS = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
MANIFEST = os.path.join(ROOT, "data", "audio", "cc_sfx_manifest.json")
OUT_NEW = os.path.join(ROOT, "assets", "audio", "cc", "new")
OUT_OLD = os.path.join(ROOT, "assets", "audio", "cc", "old")
OUT_LISTEN = os.path.join(ROOT, "assets", "audio", "cc", "listen")



def _imp():
    try:
        return set(json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8")).get("important", []))
    except Exception:
        return set()


IMPORTANT_SET = _imp()   # 大事な音（基準 C7）= 設計の根の一覧（単一の真実源）

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def node_version_ok(node):
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return False, f"起動できない: {e}"
    try:
        major, minor = [int(x) for x in v.lstrip("v").split(".")[:2]]
    except ValueError:
        return False, f"版が読めない: {v}"
    return (major, minor) >= (22, 12), v


def loudness_k(y, fs):
    ab = np.abs(y)
    on = np.nonzero(ab >= SIL)[0]
    if len(on) == 0:
        return None
    seg = kweight(y, fs)[on[0]:on[-1] + 1]
    return -0.691 + 10 * math.log10(max(float(np.mean(seg ** 2)), 1e-20))


def true_peak_db(y):
    return 20 * math.log10(max(float(np.abs(resample_poly(y, 4, 1)).max()), 1e-12))


def limit(y, fs, ceil_db, max_red_db=6.0, release_s=0.06, look_s=0.0015):
    """先読みのリミッター: 真の最大（4 倍で読む）を ceil_db へ。下げるのは最大 max_red_db まで（それ以上は音を潰す = 呼ぶ側が足りない dB として書く）。"""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    c = 10 ** (ceil_db / 20)
    up = np.abs(resample_poly(y, 4, 1))
    env = up[: 4 * len(y)].reshape(-1, 4).max(axis=1)
    need = np.maximum(np.minimum(1.0, c / np.maximum(env, 1e-12)), 10 ** (-max_red_db / 20))
    L = max(1, int(look_s * fs))
    g = minimum_filter1d(need, size=2 * L + 1, mode="nearest")
    a = 1.0 - math.exp(-1.0 / (release_s * fs))
    gs = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):
        cur = min(g[i], cur + (1.0 - cur) * a)
        gs[i] = cur
    gs = uniform_filter1d(gs, size=max(1, int(0.001 * fs)), mode="nearest")   # 1 ms でなめらかに（下げ方の角でプチ音を作らない）
    return y * gs, float(20 * math.log10(max(gs.min(), 1e-12)))


def peaking(f0, gain_db, q, fs):
    """RBJ の山の EQ（gain_db < 0 = 削る）。返り = (b, a)"""
    A = 10 ** (gain_db / 40.0)
    w0 = 2 * math.pi * f0 / fs
    al = math.sin(w0) / (2 * q)
    b = [1 + al * A, -2 * math.cos(w0), 1 - al * A]
    a = [1 + al / A, -2 * math.cos(w0), 1 - al / A]
    return np.array(b) / a[0], np.array(a) / a[0]


def apply_iir(y, b, a, loop):
    from scipy.signal import lfilter
    if loop:
        return lfilter(b, a, np.concatenate([y, y]))[len(y):]   # 輪のまま（つなぎ目を壊さない）
    return lfilter(b, a, y)


def post(y, fs, spec, defaults=None):
    """後の処理: 低域を切る → 高域を切る → 2〜5 kHz の山を削る → 頭を詰める → 大きさを合わせる → 真の最大を守る → 尻を必ず静かに終える。返り = (y, 情報)
    音ごとの post（設計の "post": {...}）と全体の既定（設計の頭の "post_default"）で決める。指定が無い所は前のまま。"""
    release_fix = 0.0
    P = dict(defaults or {})
    P.update(spec.get("post") or {})
    loop = bool(spec.get("loop"))
    if float(P.get("hpf_hz", 0) or 0) > 0:
        sos = butter(2, float(P["hpf_hz"]), btype="high", fs=fs, output="sos")
        y = sosfilt(sos, np.concatenate([y, y]))[len(y):] if loop else sosfilt(sos, y)
    if float(P.get("harsh_cut_db", 0) or 0) > 0:
        b, a = peaking(float(P.get("harsh_hz", 3200)), -float(P["harsh_cut_db"]), float(P.get("harsh_q", 0.9)), fs)
        y = apply_iir(y, b, a, loop)
    if not loop and float(P.get("trim_head_ms", 0) or 0) > 0:
        k = int(float(P["trim_head_ms"]) / 1000 * fs)
        y = y[k:].copy()
        r = max(1, int(0.002 * fs))
        y[:r] *= np.linspace(0, 1, r)
    if P.get("ramp") and not loop:
        # 溜めの音 = 元の大きさの流れを平らにしてから「終わりで最大」の上り坂を掛ける（コードの溜めの終わり = 着弾に向けて大きくなる）
        from scipy.ndimage import uniform_filter1d
        e = np.sqrt(uniform_filter1d(y ** 2, size=max(1, int(0.03 * fs)), mode="nearest")) + 1e-6
        e = np.maximum(e, e.max() * 10 ** (-30 / 20))
        r0 = 10 ** (float(P.get("ramp_start_db", -14.0)) / 20)
        u = np.linspace(0.0, 1.0, len(y))
        ramp = r0 * (1.0 / r0) ** (u ** float(P.get("ramp_curve", 1.0)))   # 対数で上がる（ramp_curve > 1 = 終わりで急）
        if float(P.get("ramp_onset_ms", 0) or 0) > 0:
            # 溜めの頭 = 「始まった」を知らせる一打（頭の ramp_onset_ms をこの大きさで保ち、60 ms で上り坂へ下りる）= 静かな頭だけでは試合の中で埋もれる（C7 ②）
            tt = np.arange(len(y)) / fs * 1000.0
            on_ms = float(P["ramp_onset_ms"])
            on = 10 ** (float(P.get("ramp_onset_db", -5.0)) / 20)
            w = np.clip((on_ms + 60.0 - tt) / 60.0, 0.0, 1.0)
            w = 0.5 - 0.5 * np.cos(np.pi * w)
            ramp = np.maximum(ramp, on * w)
        g = np.minimum(ramp / e * e.max(), 10 ** (24 / 20))
        y = y * g
    if not loop and P.get("shape_db"):
        # 形の手当て = 時刻（ms）ごとの dB を直線でつなぐ（例 [[0, -5], [110, -5], [150, 0]] = 頭を沈めてから山 = 倒された音が直前の被弾を覆わない）
        pts = sorted((float(a_), float(b_)) for a_, b_ in P["shape_db"])
        tt = np.arange(len(y)) / fs * 1000.0
        y = y * 10 ** (np.interp(tt, [a_ for a_, _ in pts], [b_ for _, b_ in pts]) / 20)
    if not loop and float(P.get("declick_ms", 0) or 0) > 0:
        # 中の無音のあとの鳴り始め（真の 0 が 5 ms 以上続いた後に音が戻る所）に短い上り坂 = 2 つ目の打ちの頭のプチ音を作らない（第 3 ラウンドの批評 B = 狙われたの 2 つ目の音）
        k = max(1, int(float(P["declick_ms"]) / 1000 * fs))
        z = np.abs(y) < 10 ** (-90 / 20)
        run = 0
        y = y.copy()
        i = 0
        while i < len(y):
            if z[i]:
                run += 1
            else:
                if run >= int(0.005 * fs):
                    m = min(k, len(y) - i)
                    y[i:i + m] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, m))
                run = 0
            i += 1
    if P.get("exciter"):
        # 倍音を足す（敵対役の指摘 = 250 Hz〜2 kHz に 96〜100% 詰まった「中だけの純音の箱」）= 軽く飽和させた写しの 2 kHz より上だけを、元の音に足す（雑音は足さない）
        E = P["exciter"] if isinstance(P["exciter"], dict) else {}
        pk = float(np.max(np.abs(y))) + 1e-12
        z = np.tanh(float(E.get("drive", 4.0)) * y / pk)
        sos_e = butter(2, float(E.get("hpf_hz", 2000)), btype="high", fs=fs, output="sos")
        z = sosfilt(sos_e, np.concatenate([z, z]))[len(z):] if loop else sosfilt(sos_e, z)
        y = y + float(E.get("gain", 0.2)) * pk * z
    if not loop and float(P.get("fade_in_ms", 0) or 0) > 0:
        # 頭を柔らかく（光とエネルギーの言葉 = 立ち上がり ≥ 15 ms）= 上り半分の余弦
        k = max(1, int(float(P["fade_in_ms"]) / 1000 * fs))
        k = min(k, len(y))
        y = y.copy()
        y[:k] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, k))
    lpf = float(spec.get("lpf_hz", 0) or 0)
    if lpf > 0 and lpf < fs / 2 * 0.95:
        sos = butter(2, lpf, btype="low", fs=fs, output="sos")
        if loop:
            y = sosfilt(sos, np.concatenate([y, y]))[len(y):]   # 輪のまま（2 周目 = 定常）
        else:
            pad = int(0.03 * fs)
            y = sosfilt(sos, np.concatenate([y, np.zeros(pad)]))
            ab = np.abs(y)
            last = np.nonzero(ab >= 10 ** (-70 / 20))[0]
            y = y[: (int(last[-1]) + 1 if len(last) else len(y))]
    if not loop and len(y) > int(0.006 * fs):
        n = int(0.005 * fs)
        y[-n:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, n)))   # 尻を 5 ms で 0 へ（切れ = プチ音を作らない）
    if not loop and float(P.get("release_ms", 0) or 0) > 0:
        # 🔴 大きさを合わせる前に掛ける（後に掛けると短い音が目標より 1.2 LU 下がった = 敵対役のラウンドで見つけた）。尻の消えを長くする（第 4 ラウンドの批評 B = 倍音が明るいまま縦に終わる音）= 最後の release_ms を余弦で 0 へ（release_auto より先・長い方が勝つ）
        m = min(len(y) - 1, int(float(P["release_ms"]) / 1000 * fs))
        y = y.copy()
        y[-m:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, m)))
        release_fix = m / fs
    if not loop and P.get("release_auto", False):
        # 尻の消え方（第 2 ラウンドの批評 B）= 最後の 20 ms がまだ大きい（最大の 10 ms より −30 dB を越える）音は、長さの 15%（40〜150 ms）で余弦の消えを付ける = 数 ms で止めて「切った」に聞こえるのを防ぐ
        h = max(1, int(0.01 * fs))
        nn = len(y) // h
        if nn >= 4:
            emax = float(np.sqrt(np.mean(y[: nn * h].reshape(nn, h) ** 2, axis=1)).max()) + 1e-12
            elast = float(np.sqrt(np.mean(y[-2 * h:] ** 2))) + 1e-12
            if 20 * math.log10(elast / emax) > -30.0:
                m = int(min(0.150, max(min(0.040, 0.30 * len(y) / fs), 0.15 * len(y) / fs)) * fs)   # 短い音（50 ms）では 30% まで = 大半を削らない
                y = y.copy()
                y[-m:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, m)))
                release_fix = m / fs
    if loop and float(P.get("seam_xfade_ms", 0) or 0) > 0:
        # ループのつなぎ目 = 尻の N ms を頭の N ms へ等しい力で重ねて輪を閉じる（長さは N ms 短くなる）
        k = int(float(P["seam_xfade_ms"]) / 1000 * fs)
        if 0 < k < len(y) // 3:
            th = np.linspace(0, np.pi / 2, k)
            head = y[:k] * np.sin(th) + y[-k:] * np.cos(th)
            y = np.concatenate([head, y[k:-k]])
    if loop:
        lk = lufs_integrated(kweight(np.concatenate([y, y]), fs), fs)
    else:
        lk = loudness_k(y, fs)
    if lk is None:
        raise RuntimeError("音が出ていない（-60 dBFS を越える所が無い）")
    tgt = float(spec["target_lufs"])
    gain_db = tgt - lk
    ceil = -1.0 if spec["name"] in IMPORTANT_SET else -3.0   # 基準 C3 = −1 dBTP は大事な音だけ（第 1 ラウンドの批評 B の指摘で直した = 前は大事さ 2 にも −1 を当てていた）
    y0 = y.copy()
    y = y0 * (10 ** (gain_db / 20))
    red = 0.0
    if not loop and true_peak_db(y) > ceil:
        # 上げる → 頭を削る → 測る を繰り返す（削った分だけ下がった大きさを取り戻す・削る深さの上限まで）
        for _it in range(4):
            y, red = limit(y0 * (10 ** (gain_db / 20)), fs, ceil - 0.2, max_red_db=float(P.get("limit_max_db", 6.0)))
            lk_it = loudness_k(y, fs)
            if lk_it is None or abs(lk_it - tgt) < 0.25 or -red >= float(P.get("limit_max_db", 6.0)) - 0.05:
                break
            gain_db += (tgt - lk_it)
    tp = true_peak_db(y)
    short = 0.0
    if tp > ceil:
        short = tp - ceil
        y = y * (10 ** (-short / 20))
    tail_fix = 0.0
    if not loop and P.get("tail_quiet", False):
        # 尻を必ず静かに終える = 最後の 2 ms ≤ −62 dBFS（余韻の形は残す = 必要な分だけ長い山形の消え）
        n2 = max(1, int(0.002 * fs))
        T = 0.02
        while 20 * math.log10(max(float(np.abs(y[-n2:]).max()), 1e-12)) > -62.0 and T <= 0.4 * len(y) / fs:
            m = int(T * fs)
            y[-m:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, m)))
            tail_fix = T
            T *= 1.5
    lk_after = lufs_integrated(kweight(np.concatenate([y, y]), fs), fs) if loop else loudness_k(y, fs)
    info = {"release_s": round(release_fix, 3), "lufs_before": round(lk, 2), "gain_db": round(gain_db, 2), "limit_db": round(red, 2), "peak_short_db": round(short, 2), "tail_fade_s": round(tail_fix, 3), "post": P,
            "lufs_after": round(lk_after, 2) if lk_after is not None else None, "tpeak_db": round(true_peak_db(y), 2), "ceil_db": ceil}
    return y, info


def resolve_design(spec):
    """設計の "$len" / "$windup" / "$main"（= 長さ − 溜め）/ "$pre" / "$rest"（= 長さ − 前打ち）/ "$len*0.5" を、音ごとの len_ms・windup_ms・pre_ms の秒に置き換える（後から長さと溜めを変えられる）。
    pre_ms = 前打ちから本体までの間 = お手本の見えの溜め（光が集まる間）に合わせる（C10）。🔴 windup_ms（コードの溜め = C2 の溜めの決まり）とは別物。"""
    import re
    ln = spec.get("len_ms")
    wu = spec.get("windup_ms", 0) or 0
    pre = spec.get("pre_ms", 0) or 0

    def sub(o):
        if isinstance(o, dict):
            return {k: sub(v) for k, v in o.items()}
        if isinstance(o, list):
            return [sub(x) for x in o]
        if isinstance(o, str) and o.startswith("$"):
            m = re.match(r"^\$(len|windup|main|pre|rest)(?:\*([0-9.]+))?$", o)
            if not m:
                raise RuntimeError(f"差し込みの書き方が違う: {o}")
            if m.group(1) in ("len", "main", "rest") and not ln:
                raise RuntimeError(f"{o} を使うのに len_ms が無い")
            base = {"len": (ln or 0), "windup": wu, "main": (ln or 0) - wu, "pre": pre, "rest": (ln or 0) - pre}[m.group(1)] / 1000.0
            return round(base * float(m.group(2) or 1.0), 4)
        return o
    d = sub(spec["design"])
    # 🔴 途中で終わる層の消え（敵対役の指摘 = 「層の段」8 個・「4 kHz より上の層が途中で縦に切れる」）:
    #   長さ（durationSec）が決まっていて、音の終わりより 50 ms 以上前に終わる層に、終わりの 60 ms（層の長さの 1/3 まで）の消えを付ける。
    #   消え（envelope）の指定がある層・音の最後まで続く層・ループは触らない。設計の "no_auto_fade": true で切れる（試すとき）。
    if ln and not spec.get("loop") and not spec.get("no_auto_fade"):
        total = ln / 1000.0
        for l in d.get("layers", []):
            dur = l.get("durationSec")
            off = float(l.get("offsetSec", 0) or 0)
            if isinstance(dur, (int, float)) and "envelope" not in l and off + float(dur) < total - 0.05 and float(dur) >= 0.03:
                f = min(0.06, float(dur) / 3.0)
                l["envelope"] = [[0.0, 1.0], [round(float(dur) - f, 4), 1.0], [round(float(dur), 4), 0.0]]
    return d


def render_one(spec, node, lumina, tmp):
    name = spec["name"]
    did = "xg-" + name.replace("_", "-")
    design = dict(resolve_design(spec))
    design["id"] = did
    dpath = os.path.join(tmp, did + ".json")
    with open(dpath, "w", encoding="utf-8") as f:
        json.dump(design, f, ensure_ascii=False)
    env = dict(os.environ)
    env["PATH"] = os.path.dirname(node) + os.pathsep + env.get("PATH", "")   # このコマンドの中だけ（PC の PATH は変えない）
    cmd = [node, "--experimental-strip-types", "--disable-warning=ExperimentalWarning", "scripts/remix.mjs",
           "--spec", dpath, "--format", "wav", "--dest", tmp]
    r = subprocess.run(cmd, cwd=lumina, capture_output=True, text=True, encoding="utf-8", env=env, timeout=600)
    line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.strip().startswith("{")), "")
    try:
        res = json.loads(line) if line else {}
    except json.JSONDecodeError:
        res = {}
    if r.returncode != 0 or not res.get("pass"):
        raise RuntimeError(f"Lumina が通らない（終わり {r.returncode}）: {(r.stderr or r.stdout)[-600:]}")
    y, fs = sf.read(res["file"], dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    y, info = post(y, fs, spec, spec.get("_post_default"))
    info.update({"fs": fs, "lumina_sha256": res.get("masterSha256"),
                 "credits": [c.get("title") or c.get("url") or str(c) for c in (res.get("credits") or [])][:8]})
    return y, fs, info, design


def design_sha(spec):
    """書き出しに効く物だけのハッシュ（差し込みを解いた設計 + 後の処理の値）= 変わったら書き出し直しが要る。"""
    key = {"design": resolve_design(spec), "target_lufs": spec["target_lufs"], "lpf_hz": spec.get("lpf_hz", 0),
           "loop": bool(spec.get("loop")), "pri": spec.get("pri"), "post": spec.get("post"), "post_default": spec.get("_post_default")}
    if key["post"] is None and key["post_default"] is None:
        key.pop("post"); key.pop("post_default")   # 前の版の表と同じハッシュ（後の処理を足す前に書き出した物を「古い」と言わない）
    return hashlib.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def write_listen(specs, manifest, first=(), vol=0.8):
    """聴く用 = 1 つのフォルダに 前 → 新 の順の番号つき（エクスプローラーで名前順に聴ける）。
    🔴 大きさは試合と同じ = 新しい音 × 設定の既定の音量 0.8（前の音の WAV は書き出しの時に 0.8 を掛けてある）。
    前の版で別の音を鳴らしていた物（設計の old_as）は、その音 × 倍率を「_1_old_was_<前の名前>」で置く（試合の聴き比べ xgear.CCSoundAB と同じ）。"""
    if os.path.isdir(OUT_LISTEN):
        for f in os.listdir(OUT_LISTEN):
            if f.endswith(".wav"):
                os.remove(os.path.join(OUT_LISTEN, f))
    os.makedirs(OUT_LISTEN, exist_ok=True)
    n = 0
    by = {s["name"]: s for s in specs}
    rest = [s for s in sorted(specs, key=lambda s: (int(s["pri"]), specs.index(s))) if s["name"] not in set(first)]
    order = [by[x] for x in first] + rest   # 聴く順 = 影響度の高い音から（xgear_sfx_cpp.py の listen_order と同じ = 聴き比べ xgear.CCSoundAB・RUNBOOK と同じ）
    for i, s in enumerate(order, 1):
        nm = s["name"]
        old = os.path.join(OUT_OLD, nm + ".wav")
        new = os.path.join(OUT_NEW, nm + ".wav")
        oa = s.get("old_as")
        if os.path.exists(old):
            shutil.copyfile(old, os.path.join(OUT_LISTEN, f"{i:02d}_{nm}_1_old.wav")); n += 1
        elif oa and os.path.exists(os.path.join(OUT_OLD, oa["name"] + ".wav")):
            z, zfs = sf.read(os.path.join(OUT_OLD, oa["name"] + ".wav"), dtype="float64")
            sf.write(os.path.join(OUT_LISTEN, f"{i:02d}_{nm}_1_old_was_{oa['name']}.wav"), np.clip(z * float(oa.get("gain", 1.0)), -1, 1), zfs, subtype="FLOAT"); n += 1
        if os.path.exists(new):
            z, zfs = sf.read(new, dtype="float64")
            sf.write(os.path.join(OUT_LISTEN, f"{i:02d}_{nm}_2_new.wav"), np.clip(z * vol, -1, 1), zfs, subtype="PCM_16"); n += 1
    print(f"[SFX-RENDER] 聴く用のフォルダ {OUT_LISTEN} = {n} 個（番号 = 聴く順・_1_old = 前の音 / _2_new = 新しい音）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default=SPECS)
    ap.add_argument("--node", default=DEF_NODE)
    ap.add_argument("--lumina", default=DEF_LUMINA)
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--listen", action="store_true")
    ap.add_argument("--out", default="", help="試し: 書き出す先（本番の assets/audio/cc/new と表は触らない）")
    ap.add_argument("--specs-override", default="", help="試し: 設計の上書き JSON（{\"post_default\": {...}, \"sounds\": {\"名前\": {...}}}）")
    a = ap.parse_args()
    _sd = json.load(open(a.specs, encoding="utf-8"))
    if a.specs_override:
        _ov = json.load(open(a.specs_override, encoding="utf-8"))
        if "post_default" in _ov:
            _sd["post_default"] = _ov["post_default"]
        for _s in _sd["sounds"]:
            for _k, _v in (_ov.get("sounds", {}).get(_s["name"]) or {}).items():
                _s[_k] = _v
    specs = _sd["sounds"]
    for _s in specs:
        if _sd.get("post_default"):
            _s["_post_default"] = _sd["post_default"]
    names = [s["name"] for s in specs]
    if len(set(names)) != len(names):
        print("🔴 設計に同じ名前が 2 つある"); return 1
    old_man = json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {"sounds": {}}
    if a.check:
        bad = []
        for s in specs:
            e = old_man["sounds"].get(s["name"])
            p = os.path.join(OUT_NEW, s["name"] + ".wav")
            if not e:
                bad.append(f"{s['name']}: 表に無い")
            elif not os.path.exists(p):
                bad.append(f"{s['name']}: WAV が無い")
            elif sha256_file(p) != e["sha256"]:
                bad.append(f"{s['name']}: 中身が表と違う")
            elif e.get("design_sha256") != design_sha(s):
                bad.append(f"{s['name']}: 設計が変わったのに書き出し直していない")
        print(f"[SFX-RENDER] 突合 {len(specs) - len(bad)} / {len(specs)} ✅" if not bad else f"[SFX-RENDER] 🔴 突合 {len(bad)} 件: {bad[:20]}")
        return 0 if not bad else 1
    ok, v = node_version_ok(a.node)
    if not ok:
        print(f"🔴 Node が 22.12 以上でない（{a.node} → {v}）= 止める。入れ替えは Ric（このセッションでは入れ替えない）"); return 2
    if not os.path.isfile(os.path.join(a.lumina, "scripts", "remix.mjs")):
        print(f"🔴 Lumina SFX のスキルが見つからない: {a.lumina}"); return 2
    lum_ver = json.load(open(os.path.join(a.lumina, "package.json"), encoding="utf-8")).get("version")
    only = set(x for x in a.only.split(",") if x)
    todo = [s for s in specs if not only or s["name"] in only]
    if only - set(names):
        print(f"🔴 設計に無い名前: {sorted(only - set(names))}"); return 1
    out_dir = a.out or OUT_NEW
    os.makedirs(out_dir, exist_ok=True)
    man = {"version": 1, "node": v, "lumina": lum_ver, "sounds": dict(old_man.get("sounds", {})) if only else {}}
    fails = []
    with tempfile.TemporaryDirectory(prefix="xg_sfx_") as tmp:
        for s in todo:
            try:
                y, fs, info, design = render_one(s, a.node, a.lumina, tmp)
            except Exception as e:  # noqa: BLE001
                fails.append((s["name"], str(e)))
                print(f"🔴 {s['name']}: {e}")
                continue
            p = os.path.join(out_dir, s["name"] + ".wav")
            sf.write(p, np.clip(y, -1.0, 1.0).astype(np.float32), fs, subtype="PCM_16")
            man["sounds"][s["name"]] = {
                "sha256": sha256_file(p), "bytes": os.path.getsize(p), "len_ms": round(1000 * len(y) / fs, 1),
                "target_lufs": s["target_lufs"], "design_sha256": design_sha(s), "loop": bool(s.get("loop")),
                "cat": s["cat"], "group": s["group"], "pri": s["pri"], "head_ms": s.get("head_ms", 0),
                "windup_ms": s.get("windup_ms", 0), "len_ms_spec": s.get("len_ms"), **info}
            lim = f"・リミッター {info['limit_db']} dB" if info["limit_db"] < -0.05 else ""
            short = f"・🔴 上限で {info['peak_short_db']} dB 足りない" if info["peak_short_db"] > 0.05 else ""
            print(f"  ✅ {s['name']:<16} {man['sounds'][s['name']]['len_ms']:>7.1f} ms  大きさ {info['lufs_before']:>6.1f} → {info['lufs_after']} LUFS（目標 {s['target_lufs']}）  真の最大 {info['tpeak_db']:>5.1f} dBTP{lim}{short}")
    if fails:
        print(f"[SFX-RENDER] 🔴 失敗 {len(fails)} / {len(todo)} = 表は書かない: {[f[0] for f in fails]}")
        return 1
    man["sounds"] = {k: man["sounds"][k] for k in names if k in man["sounds"]}
    if a.out:
        with open(os.path.join(out_dir, "_manifest_trial.json"), "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
        print(f"[SFX-RENDER] 試し = {out_dir}（本番の WAV と表は触っていない）")
        return 0
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    tot = sum(e["bytes"] for e in man["sounds"].values())
    print(f"[SFX-RENDER] ✅ {len(todo)} 個を書き出した・表 {len(man['sounds'])} 行・WAV の合計 {tot / 1024:.0f} KiB（Node {v}・Lumina {lum_ver}）")
    if a.listen:
        write_listen(specs, man, _sd.get("listen_first", []))
    return 0


if __name__ == "__main__":
    sys.exit(main())
