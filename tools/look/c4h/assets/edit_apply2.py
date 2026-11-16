# -*- coding: utf-8 -*-
"""edit tools/look/c4h/apply_kit.py: pier assets whose base-colour texture is strongly tinted (per-axis multiplier max/min > CPIER_HUE_RATIO) use the 'table hue x texture luminance' material branch (same branch as the near mesas, contrast 1.0)."""
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\c4h\apply_kit.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")


def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''     \'\'\'        if kind in ("s3_mesa", "s4_mesa"):
\'\'\'),
''', '''     \'\'\'        if kind == "s4_cpier" and A[key].get("tex_mean") and t.get("base"):
            # 🔴 C-4H: 材の色は「テクスチャの平均 → 表の色」の軸ごとの倍率で合わせる。色の偏った暗いテクスチャ（M01 の平均 0.14, 0.08, 0.28 = 倍率の最大 ÷ 最小 2.90・M02 2.18）は、
            #    その倍率が無彩色の所（目地）を緑へ振る = L-C 段 C の CC_MESA_04（2.22）で「濃い青の帯」が出たのと同じ型。倍率の最大 ÷ 最小が CPIER_HUE_RATIO を越える橋脚だけ、
            #    近い台地と同じ枝（表の色相 × テクスチャの輝度・輝度の振れはそのまま = contrast 1.0）にする。N01（1.20）・N02（1.12）はほかの構造物と同じ軸ごとの倍率のまま
            mul_ = [float(t["base"][q_]) / max(1e-4, float(A[key]["tex_mean"][q_])) for q_ in range(3)]
            if max(mul_) / min(mul_) > S2.CPIER_HUE_RATIO:
                amats[key]["far"] = {"contrast": 1.0}
        if kind in ("s3_mesa", "s4_mesa"):
\'\'\'),
''')
rep('''CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
''', '''CPIER_KEEP = ("tb_",)       # 手続きのまま残す箱の名前の頭（可動橋の台の下の塊・軸の塔の足 = 段丘まで「今の橋脚の材」= docs/81 §2-E.1）
CPIER_HUE_RATIO = 2.0       # 材の軸ごとの倍率（表の色 ÷ テクスチャの平均）の最大 ÷ 最小がこれを越える橋脚 = 表の色相 × テクスチャの輝度で描く（export_ue の asset_mats・切る = 大きい数にする）
''')
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
