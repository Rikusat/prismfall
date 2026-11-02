"""
PRISMFALL v10.2 — 発光マスクの**オフライン生成**（根本課題2 / 採用案D）

  py -3 tools/gen_emissive_mask.py [--keys GM_EVO_01,...] [--preview-only]

彩度キー（ランタイム固定しきい値）は青系機体で分離できなかった（Ric 所見「ただのフィギュア」）。
本ツールは **各機体の BaseColor テクスチャ自身の分布から**発光領域を判定してマスク PNG を焼く:

  chroma = S × V（HSV）… 白い金属ハイライト（S≈0）も暗い装甲（V≈0）も低く、
                          結晶・ジェム（高彩度 かつ 明るい）だけが高くなる指標
  しきい値 = **Otsu 法（機体ごとに自動）** + 被覆率ガード（3〜60% に収まらなければ分位点へ退避）
  出力 = グレースケール PNG（滑らかなランプ付き）+ 目視用プレビュー（原色 / マスク / 合成）

原本・テクスチャは一切書き換えない（新規 PNG を足すだけ = 検品規律に完全非抵触）。
手直しが要る個体は PNG を直接塗れば上書きできる（保守性）。
"""

import io as _io
import json
import os
import struct
import sys

from PIL import Image, ImageChops, ImageOps

sys.stdout.reconfigure(errors="replace")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(REPO, "assets", "ai_processed")
OUT = os.path.join(PROC, "emissive_masks")
PREV = os.path.join(REPO, "assets", "preview", "F1", "emissive_masks")
MAXDIM = 2048
COV_LO, COV_HI = 0.03, 0.60      # 被覆率ガード
RAMP = 18                        # しきい値まわりのソフトランプ（0-255 スケール）
# 🔴 v184: **彩度の床**。chroma = S×V だけだと「明るいが彩度の低い金属」も通る。
#   本ツールの意図は「結晶・ジェム（高彩度**かつ**明るい）だけ」なので、S 側も要求する。
#   実測の根拠（v184 §1 の単離）: マスクを外す（全面発光）と infinity の色相が
#   199 → 355（期待 350・差 4.9）へ一致した = **マスクが選ぶ場所が間違っていた**。
#   = 低彩度の明部を発光させていたため、画面では青白く見えていた。
# 🔴 v184 で **試して戻した**（記録を残す）:
#   彩度の床 SAT_FLOOR=90 を掛けてみたが、infinity の被覆は 25.0% → 23.7% しか動かず
#   **色相は直らなかった**（= 問題の低彩度域は S>90 に居る）。
#   一方で承認済みの 9 機を動かしてしまった（GM_PRISM_01 17.8% → 11.7%）。
#   🔴 目的を達せず承認済みビジュアルを動かす変更は入れない（docs/13 §24）。→ 戻した。
#   次に試すなら「彩度の床」ではなく**色相の一貫性**（家族色から離れた画素を落とす）。


def read_glb(path):
    with open(path, "rb") as fh:
        magic, _v, _t = struct.unpack("<III", fh.read(12))
        assert magic == 0x46546C67
        ln, ct = struct.unpack("<II", fh.read(8))
        assert ct == 0x4E4F534A
        g = json.loads(fh.read(ln).decode("utf-8"))
        blob = b""
        head = fh.read(8)
        if len(head) == 8:
            ln, ct = struct.unpack("<II", head)
            if ct == 0x004E4942:
                blob = fh.read(ln)
        return g, blob


def base_color_image(g, blob):
    """BaseColor テクスチャを PIL で返す（materials[0] の baseColorTexture 優先）"""
    idx = None
    for m in g.get("materials", []):
        bt = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if bt is not None:
            idx = g["textures"][bt["index"]]["source"]
            break
    if idx is None:
        for i, im in enumerate(g.get("images", [])):
            if "color" in (im.get("name") or "").lower():
                idx = i
                break
    if idx is None:
        return None, None
    img = g["images"][idx]
    bv = g["bufferViews"][img["bufferView"]]
    off = bv.get("byteOffset", 0)
    data = blob[off:off + bv["byteLength"]]
    return Image.open(_io.BytesIO(data)).convert("RGB"), (img.get("name") or "tex")


def otsu(hist):
    total = sum(hist) or 1
    sum_all = sum(i * h for i, h in enumerate(hist))
    sum_b = 0.0
    w_b = 0
    best_t, best_var = 0, -1.0
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_all - sum_b) / w_f
        var = w_b * w_f * (m_b - m_f) ** 2
        if var > best_var:
            best_var, best_t = var, t
    return best_t


def percentile_threshold(hist, keep_frac):
    total = sum(hist) or 1
    want = total * (1.0 - keep_frac)
    acc = 0
    for t in range(256):
        acc += hist[t]
        if acc >= want:
            return t
    return 255


def gen(key, path):
    g, blob = read_glb(path)
    base, tname = base_color_image(g, blob)
    if base is None:
        print("%-14s 🔴 BaseColor テクスチャなし → 要人手" % key)
        return None
    if max(base.size) > MAXDIM:
        base = base.resize((min(base.width, MAXDIM), min(base.height, MAXDIM)), Image.BILINEAR)
    hsv = base.convert("HSV")
    _h, s, v = hsv.split()
    chroma = ImageChops.multiply(s, v)          # = S×V/255（C 実装）
    hist = chroma.histogram()
    t = otsu(hist)
    how = "Otsu"
    cov = sum(hist[max(0, t):]) / (sum(hist) or 1)
    if not (COV_LO <= cov <= COV_HI):
        t = percentile_threshold(hist, 0.22)     # 退避: 上位 22%
        how = "分位点22%（Otsu 被覆 %.0f%% が帯外）" % (cov * 100)
        cov = sum(hist[max(0, t):]) / (sum(hist) or 1)
    t0, t1 = max(0, t - RAMP), min(255, t + RAMP)
    lut = [0 if i <= t0 else (255 if i >= t1 else int((i - t0) / max(1, t1 - t0) * 255))
           for i in range(256)]
    mask = chroma.point(lut).convert("L")
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    mp = os.path.join(OUT, f"{key}_emask.png")
    mask.save(mp)
    # プレビュー（原色 / マスク / 合成）
    tw = 300
    r = tw / base.width
    b_s = base.resize((tw, int(base.height * r)), Image.BILINEAR)
    m_s = mask.resize(b_s.size, Image.BILINEAR)
    tint = Image.merge("RGB", (m_s.point(lambda p: p // 4), m_s, m_s))
    comp = ImageChops.add(Image.blend(b_s, Image.new("RGB", b_s.size, (0, 0, 0)), 0.55), tint)
    strip = Image.new("RGB", (tw * 3 + 16, b_s.height), (10, 8, 16))
    strip.paste(b_s, (0, 0))
    strip.paste(ImageOps.colorize(m_s, (8, 6, 14), (255, 255, 255)), (tw + 8, 0))
    strip.paste(comp, (tw * 2 + 16, 0))
    strip.save(os.path.join(PREV, f"{key}_maskprev.png"))
    print("%-14s tex=%-10s %dx%d  しきい値=%3d(%s)  発光被覆=%.1f%%" %
          (key, (tname or "")[:10], base.width, base.height, t, how, cov * 100))
    return dict(key=key, cov=cov, thr=t, how=how)


def main():
    keys = None
    if "--keys" in sys.argv:
        keys = sys.argv[sys.argv.index("--keys") + 1].split(",")
    # 🔴 v115: **v111 §2 と同型の真因がここにも残っていた。**
    #   v111 は `11_reimport_gears.py` の `startswith("GM_")` だけを直したが、
    #   **同じ前方一致が 3 箇所**にあり、片側しか潰していなかった（docs/56 §3-M）。
    #   その結果 GEAR_08 は**自分のマスクを持たず**、MIC の EmissiveMask が未設定のまま
    #   **親材の既定（= GM_EVO_01 のマスク）を継承**していた。
    #   🔴 他機のマスクを着ている状態であり、潜在不具合である。
    #   🔴 v182: **4 度目**（v111 / v115 / v119 / v182）。前方一致をここに書くのをやめ、
    #     判定を `tools/xgear_gear_keys.py` の 1 本へ寄せた。
    #     新しい家族（LEVIATHAN* / INFINITY*_SLP / DISASTAR*_SLP）は命名が違うので
    #     前方一致から漏れ、**自分のマスクを持たず他機のマスクを着ていた**
    #     （= Ric 実走「infinity / disastar が leviathan と同じ光」の正体）。
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xgear_gear_keys as _gk
    _keys, _skipped = _gk.gear_keys(verbose=True)
    files = ["%s_ai.glb" % k for k in _keys]
    print("=" * 92)
    print("[EMASK] 発光マスク生成（案D: BaseColor の chroma=S×V を Otsu で機体別に分離）")
    res = []
    for f in files:
        key = f.replace("_ai.glb", "")
        if keys and key not in keys:
            continue
        res.append(gen(key, os.path.join(PROC, f)))
    ok = [r for r in res if r]
    print("-" * 92)
    print("[EMASK] %d/%d 生成（被覆 %.0f〜%.0f%%）→ %s" %
          (len(ok), len(res), min(r["cov"] for r in ok) * 100 if ok else 0,
           max(r["cov"] for r in ok) * 100 if ok else 0, OUT))


if __name__ == "__main__":
    main()
