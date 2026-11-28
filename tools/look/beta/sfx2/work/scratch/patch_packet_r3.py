# -*- coding: utf-8 -*-
"""材料に、批評 第 3 ラウンドの役が「無い」と書いた数を足す:
  ① trains.md = 連射の始めと終わりを重ねた谷（UE の鳴らし方どおり・xgear_sfx_burst2.py = 唸り・尾は第 2 段にしか無い音 = 1 行ずつ = 目隠しは変わらない）
  ② items.md  = C9 の重心 Hz・最大の後の力 %（全部の項目・第 1 段の道具 xgear_sfx_analyze.metrics）"""
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/audio/xgear_sfx_packet2.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
reps = [
    ('''import xgear_sfx_analyze as A1  # noqa: E402''',
     '''import xgear_sfx_analyze as A1  # noqa: E402
import xgear_sfx_burst2 as B2  # noqa: E402  連射の始めと終わりを重ねた谷（批評 第 3 ラウンドの役 B「材料に無い」）'''),
    ('''    d["−6 dB まで ms"] = c2["attack_ms"]  # C2 = そこから最大の −6 dB に届くまで
''',
     '''    d["−6 dB まで ms"] = c2["attack_ms"]  # C2 = そこから最大の −6 dB に届くまで
    d["重心 Hz"] = c2["centroid"]               # C9（CRITERIA1）= 結晶 1.2〜5 kHz・石 ≤ 900 Hz（批評 第 3 ラウンドの役 C「材料に無い」）
    d["最大の後の力 %"] = 100.0 * c2["sustain"]  # C9 の光とエネルギー = 立ち上がり ≥ 15 ms か この数 ≥ 60%（E6）
'''),
    ('''    L += ["| %s | %s | %s |" % (sid, kind, " | ".join("%.1f" % tr[c] for c in tc)) for sid, kind, tr in sorted(rows_t, key=lambda r: (r[1], r[0]))]
    open(os.path.join(pk, "trains.md"), "w", encoding="utf-8").write("\\n".join(L) + "\\n")''',
     '''    L += ["| %s | %s | %s |" % (sid, kind, " | ".join("%.1f" % tr[c] for c in tc)) for sid, kind, tr in sorted(rows_t, key=lambda r: (r[1], r[0]))]
    # 連射の始めと終わりを重ねた形（UE の鳴らし方どおり）= 唸り・尾の行の番号に付ける（唸り・尾は第 2 段の音だけ = 1 行ずつ）
    BR = B2.run(D2, 0.04)
    sid_of = {it["name"]: it["id"] for it in items if it["ver"] == "s2"}
    L += ["", "## 連射の始めと終わりを重ねた形（UE の鳴らし方どおり・高さと音量の揺らしつき・種 3 つの最小）", "",
          "- 唸り = 1 発目の弾と同じ刻みに鳴り始める（弾は待たせない）→ 唸りが鳴っている間の弾と弾の谷。線は W8 と同じ（6 発/秒より速い = ≥ 14 dB）。",
          "- 尾 = 最後の弾から 1.6 × 間の後に鳴る → 尾の始まりから d 秒で撃ち直した時の谷（試合では撃ち直しの 1 発目で尾を 40 ms で消す）。", "",
          "| 番号 | 音の種類 | 唸りの間の谷 最小 / 中央 dB | 撃ち直しの谷の最小 d = 0.05 / 0.10 / 0.15 秒 dB |", "|---|---|---|---|"]
    for role in ("assault", "support"):
        r = BR[role]
        sp, tl = sid_of.get("shot_spin_" + role), sid_of.get("shot_tail_" + role)
        kd = {it["name"]: it["kind"] for it in items if it["ver"] == "s2"}
        if sp:
            L.append("| %s | %s | %.1f / %.1f | — |" % (sp, kd["shot_spin_" + role], r["start_spin_min"], r["start_spin_med"]))
        if tl:
            L.append("| %s | %s | — | %s |" % (tl, kd["shot_tail_" + role], " / ".join("%.1f" % r["refire_min"][k] for k in ("0.05", "0.1", "0.15"))))
    open(os.path.join(pk, "trains.md"), "w", encoding="utf-8").write("\\n".join(L) + "\\n")'''),
]
for a, b in reps:
    assert t.count(a) == 1, a[:70]
    t = t.replace(a, b)
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok")
