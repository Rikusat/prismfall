# -*- coding: utf-8 -*-
"""p225 — 機体の色分け（xgear.CCFxP1 のビット 4）を既定に入れる = 既定 3 → 7（戻す = xgear.CCFxP1 3）。
   批評（tools/look/beta/vfx/crit/r6_summary.md）= 同じ役の中で 色分けあり が上（合計 +2・+3・V4 敵味方 +2・+3）= 先に書いた線のとおり。
   自機の縁は弱める（批評 = 自機の肩の「平らな水色の面 = 塗りつぶしの跡」・青い縁とマゼンタの翼が割れる）: 縁の濃さ × 0.9 → × 0.55。
   記録の行に、色の殻か縁の光かを書く（証人）。
   py -3 -X utf8 tools/look/cc_final/p225_team_tint_on.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    pg = os.path.join(X, "XGearCCCfg.cpp")
    cg, g = load(pg)
    g = rep(g, "static int32 GXGearCCFxP1 = 3;   // p207: 既定 3（1 ラウンド目の批評 = 前 2〜3 → 今 6・4 人）。戻す = 0",
            "static int32 GXGearCCFxP1 = 7;   // p207: 既定 3（倒れる絵・弾の筋）→ p225: 既定 7（+ 機体の色分け = ビット 4）。戻す = 3（色分けだけ外す）/ 0（P1 の前）", "Cfg")
    g = rep(g, "既定 3 / 0 = P1 の前の見え", "4 = 機体の色分け（色の殻）。既定 7 / 3 = 色分けなし / 0 = P1 の前の見え", "Cfg")
    ph = os.path.join(X, "XGearCCCfg.h")
    chh, h = load(ph)
    h = rep(h, "（xgear.CCFxP1・既定 3・1 倒れる絵 / 2 弾の筋・当たり・砲口 / 4 機体の色分け / 8 スキル = 4 と 8 は予約）",
            "（xgear.CCFxP1・既定 7・1 倒れる絵 / 2 弾の筋・当たり・砲口 / 4 機体の色分け / 8 スキル = 8 は予約）", "Cfg.h")
    pc = os.path.join(X, "XGearCCPawn.cpp")
    cc, c = load(pc)
    c = rep(c, "FMath::Clamp(GXGearCCTintRimOp, 0.f, 1.f) * (bMine ? 0.9f : 1.f));", "FMath::Clamp(GXGearCCTintRimOp, 0.f, 1.f) * (bMine ? 0.55f : 1.f));   // p225: 自機は弱く", "Pawn")
    c = rep(c, "(Rim && bTeamRimOn) ? TEXT(\"付けた\") : TEXT(\"付けない\")", "(Rim && bTeamRimOn) ? (Tint ? TEXT(\"付けた（色の殻）\") : TEXT(\"付けた（重ね描き = Nanite の機体では描かれない）\")) : TEXT(\"付けない\")", "Pawn")
    for p, crlf, body in ((pg, cg, g), (ph, chh, h), (pc, cc, c)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
