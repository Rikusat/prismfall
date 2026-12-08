# -*- coding: utf-8 -*-
"""環境音の原本（Ric・ElevenLabs Sound Effects v3・assets/audio/cc/amb）の受け入れ（UE なし）と、表 data/audio/cc_amb_manifest.json を書く。

   py -3 -I -X utf8 tools/audio/xgear_amb_check.py            # 数を出す
   py -3 -I -X utf8 tools/audio/xgear_amb_check.py --write    # 表（sha256・長さ・相関）を書く

役: bed = 土台（位置なし・ステレオのまま）/ core = コアの中の空気（位置なし・ステレオ）/ place = 場所に置く音（3D・1 本 = 左の ch だけ）。
🔴 左右の相関が低い（0 前後〜負）音は、足して 1 本にすると打ち消して痩せる = 場所に置く音は左の ch だけを使う（mono = "L"）。痩せる量（足した時 − 左だけ）を表に書く。
"""
import hashlib, io, json, os, sys, wave
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(REPO, "assets", "audio", "cc", "amb")
MAN = os.path.join(REPO, "data", "audio", "cc_amb_manifest.json")
WANT = [("XGEAR_amb_A1_sky_bed_1", "bed_day", "bed", "昼の土台（朝・昼・夕焼け）", ""),
        ("XGEAR_amb_A6_night_bed_3", "bed_night", "bed", "夜の土台（5:00〜）", ""),
        ("XGEAR_amb_A4_core_interior_2", "core_a", "core", "コアの中の空気（朝・昼・夕焼け）", ""),
        ("XGEAR_amb_A4_core_interior_3", "core_b", "core", "コアの中の空気（夜）", ""),
        ("XGEAR_amb_A2_edge_updraft_1", "edge", "place", "島の縁と落とし口の吹き上げ", "L"),
        ("XGEAR_amb_A3_bridge_wind_3", "bridge", "place", "可動橋の風", "L"),
        ("XGEAR_amb_A5_crystal_hum_3", "crystal", "place", "サブ拠点の結晶の鳴り", "L")]


def db(x):
    return 20.0 * float(np.log10(max(x, 1e-9)))


def main():
    rows, bad = [], 0
    for name, key, kind, when, mono in WANT:
        p = os.path.join(SRC, name + ".wav")
        if not os.path.isfile(p):
            print("🔴 無い: assets/audio/cc/amb/%s.wav（%s）" % (name, when)); bad += 1; continue
        raw = open(p, "rb").read()
        w = wave.open(p, "rb"); ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64).reshape(-1, ch) / 32768.0; w.close()
        ok = (ch == 2 and sw == 2 and sr == 48000 and len(raw) < 5 * 1024 * 1024)
        L, R = a[:, 0], a[:, -1]
        corr = float(np.corrcoef(L, R)[0, 1])
        r = {"name": name, "key": key, "kind": kind, "when": when, "mono": mono, "file": name + ".wav", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
             "ch": ch, "bits": sw * 8, "sr": sr, "sec": round(n / sr, 2), "peak_db": round(db(np.abs(a).max()), 1), "rms_db": round(db(np.sqrt((a ** 2).mean())), 1),
             "lr_corr": round(corr, 2), "rms_sum_db": round(db(np.sqrt((((L + R) / 2) ** 2).mean())), 1), "rms_left_db": round(db(np.sqrt((L ** 2).mean())), 1),
             "seam_db": round(db(abs(a[0].mean() - a[-1].mean())), 1)}
        rows.append(r)
        print("%s %s ｜ %s・%d Hz / %d bit / %d ch・%.2f 秒・%.2f MB・頂 %.1f・実効 %.1f dBFS・左右の相関 %+.2f・足すと %.1f / 左だけ %.1f dB（痩せ %.1f dB）・つなぎ目 %.1f dBFS" % (
            "✅" if ok else "🔴", name, when, sr, sw * 8, ch, r["sec"], len(raw) / 1e6, r["peak_db"], r["rms_db"], corr, r["rms_sum_db"], r["rms_left_db"], r["rms_left_db"] - r["rms_sum_db"], r["seam_db"]))
        bad += 0 if ok else 1
    if bad:
        print("🔴 受け入れに落ちた %d 件 = 表を書かない" % bad); sys.exit(1)
    if "--write" in sys.argv:
        doc = {"what": "Ric が用意した環境音の原本（7 本・docs/78 §5z-21・Ric 2026-12-09 05:35〜05:41）", "source": "ElevenLabs Sound Effects v3（Ric の有料プラン = 商用に使える）・ループ用",
               "placed": "2026-12-09（Downloads/XGEAR_amb_v1.zip から CC が写した・中身は変えていない）", "dir": "assets/audio/cc/amb", "sounds": rows}
        io.open(MAN, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        print("表を書いた: data/audio/cc_amb_manifest.json（%d 本）" % len(rows))


if __name__ == "__main__":
    main()
