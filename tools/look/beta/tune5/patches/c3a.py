# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A: 網の監査 c1（tools/look/cc_final/net_audit_tune5_c1.md = 直してから 1・判断できない 2・軽い 9）の直し。
#   直してから 1 = 鏡の旗 GLMirrorNext が、板を隠した時（PartHidden）に消えずに次の板へ漏れる → LPart の頭で読んで消してから戻る判定をする
#   軽い 2 = 「規則・運動・bot は色の決めを読まない」を道具が見張る行（n10_color_in_rules・線 0）+ 陰性対照
#   軽い 6 = 残っていた「A = 青」の決め打ち: xgear.CCHudTeamArt 1 → 相対色の絵（自分 = 青の絵）/ 確認部屋の見本 xgear.CCIsleState 3 = 南西（チーム A の側）を「A の色」で
#   軽い 7 = 古い字（[CC-COLOR] の記録・GameMode.h の注）
#   N-13 の証拠のための口: xgear.CCTeamColor 3 = 確かめ（今すぐランダムを引く・自動のランでも引く）= ランダムの枝を通した数を取る
#   U-1 のための箱: 奥の手の金の縁 = それ自身が入れ物（枠の外へ 3% 出る作り = 箱を記録する）
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

k = tp.load("XGearCCHUDLook.cpp")
a = (T * 2 + "if (!GL || Wd <= 0.f || Hd <= 0.f || PartHidden(Bit)) { return; }" + NL +
     T * 2 + "RectLog(Id, TEXT(\"img\"), X, Y, Wd, Hd);" + NL +
     T * 2 + "if (Grow != 1.f) { X -= Wd * (Grow - 1.f) * 0.5f; Y -= Hd * (Grow - 1.f) * 0.5f; Wd *= Grow; Hd *= Grow; }")
assert k.count(a) == 1, k.count(a)
b = (T * 2 + "const bool bMir = GLMirrorNext; GLMirrorNext = false;   // 🔴 網の監査 c1（直してから）: 旗は頭で読んで消す（板を隠した時に次の板へ漏れた）" + NL + a)
k = k.replace(a, b)
k = tp.rep(k, T * 2 + "const bool bMir = GLMirrorNext; GLMirrorNext = false;" + NL + T * 2 + "FXGearCCHudPlate P; P.Pos = FVector2f(X - (bMir ? (1.f - Box[2]) : Box[0]) * Sx",
           T * 2 + "FXGearCCHudPlate P; P.Pos = FVector2f(X - (bMir ? (1.f - Box[2]) : Box[0]) * Sx")
a = T + "LPlate(Canvas, Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f, FLinearColor(1.f, 0.85f, 0.40f, 0.f), FLinearColor(1.f, 0.85f, 0.40f, 0.35f + 0.65f * PuU), 0.30f);"
k = tp.rep(k, a, T + "RectLog(TEXT(\"ULTEDGE\"), TEXT(\"cont\"), Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f);   // 枠の外へ 3% 出る縁 = それ自身が入れ物（網の監査 c1 U-1）" + NL + T * 4 + a.strip())
tp.save("XGearCCHUDLook.cpp", k)

s = tp.load("XGearCCHUD.cpp")
s = tp.rep(s, "if (GXGearCCHudTeamArt == 1) { return (Team == 0) ? 0 : 1; }   // チームの番号で決める（A = 青の絵・B = 赤の絵）",
           "if (GXGearCCHudTeamArt == 1) { return (Team == LocalTeam) ? 0 : 1; }   // 相対色の絵（自分 = 青の絵・相手 = 赤の絵）= 網の監査 c1 軽い 6: 前の「A = 青の絵」の決め打ちをやめた")
s = tp.rep(s, "1 = チームの番号で決める（A = 青の絵・B = 赤の絵）/ 2 = 確かめの口", "1 = 相対色の絵（自分 = 青の絵・相手 = 赤の絵）/ 2 = 確かめの口")
tp.save("XGearCCHUD.cpp", s)

v = tp.load("XGearCCBoardView.cpp")
v = tp.rep(v, "const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && WorldPos.Y > 0.0);",
           "const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && ((WorldPos.Y > 0.0) == (Local == 0)));   // 3 = 各中州をその側のチームの色（南西 = チーム A の側 = A が青なら青）= 網の監査 c1 軽い 6")
v = tp.rep(v, "TEXT(\"[CC-COLOR] チーム色: 自分のチーム = %s (%.2f, %.2f, %.2f) / 相手 = 赤 (%.2f, %.2f, %.2f) / コアの灯 = %s\")",
           "TEXT(\"[CC-COLOR] チーム色: 青で描くチーム = %s (%.2f, %.2f, %.2f) / もう一方 = 赤 (%.2f, %.2f, %.2f) / コアの灯 = %s\")")
tp.save("XGearCCBoardView.cpp", v)

gh = tp.load("XGearCCGameMode.h")
gh = tp.rep(gh, "// 自機のチーム（0 = A）。色は相対（自分のチーム = 青）", "// 自機のチーム（0 = A）。色 = 実際のチームの色（青のチームは GameState::BlueTeam・docs/100 §7.1）/ 口 xgear.CCTeamColorAbs 0 = 相対色（自分のチーム = 青）")
tp.save("XGearCCGameMode.h", gh)

m = tp.load("XGearCCGameMode.cpp")
a = T + "else if (GXGearCCTeamColor == 2) { Want = 1 - OwnTeam; How = TEXT(\"自チーム赤に固定\"); }"
m = tp.rep(m, a, a + NL + T + "else if (GXGearCCTeamColor == 3) { const uint64 Cy3 = FPlatformTime::Cycles64(); Want = int32(((Cy3 >> 5) ^ (Cy3 >> 13) ^ (Cy3 >> 23) ^ (Cy3 >> 37)) & 1ull); How = TEXT(\"確かめの口 3 = 今すぐランダムを引いた（半々）\"); }   // 網の監査 c1 N-13: ランダムの枝の証拠を取る口")
m = tp.rep(m, "自動のランは 0 でも自チーム青（前と同じ色）\"));", "自動のランは 0 でも自チーム青（前と同じ色）。3 = 確かめ（口を 3 にした時に今すぐランダムを引く）\"));")
tp.save("XGearCCGameMode.cpp", m)
tp.commit()

# ---- 道具: 規則・運動・bot が色の決めを読んでいないかの見張り ----
base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
P1 = os.path.join(base, "net", "xgear_net_audit.py")
t1 = io.open(P1, encoding="utf-8", newline="").read()
cr = "\r\n" in t1
t1 = t1.replace("\r\n", "\n")
a = '    row("n1_random_any", "N-1", n, w, "CC のコードの乱数（規則に使うならサーバーだけ・種を配る）")\n'
assert t1.count(a) == 1
b = (a +
     '    # 🔴 docs/100 §7.1（網の監査 c1 軽い 2）: チームの色の決め（GameState::BlueTeam と手元の写し）は見えだけ = 規則・運動・bot のファイルが読んだら赤\n'
     '    n, w = count(F, ["XGearCCRules.cpp", "XGearCCSkills.cpp", "XGearCCCombat.cpp", "XGearCCMovement.cpp", "XGearCCBots.cpp", "XGearCCBotBrain.cpp", "XGearCCBotEye.cpp"],\n'
     '                 r"\\bBlueTeam\\b|\\bTeamIsBlue\\(|\\bColorTeam\\(|\\bBoardSwapAB\\(|\\bBlueTeamNow\\(|\\bTeamColorAbs\\(")\n'
     '    row("n10_color_in_rules", "N-1", n, w, "規則・運動・bot のファイルがチームの色の決めを読む所（色は見えだけ = 0 であるべき）")\n')
t1 = t1.replace(a, b)
L1 = t1.split("\n")
hit = [i for i, l in enumerate(L1) if "_T42(AXGearCCPawn* P) { P->DetSerial = 7; }" in l]
assert len(hit) == 1
L1.insert(hit[0] + 1, '            ("n10_color_in_rules", "XGearCCRules.cpp", "\\nstatic bool _T43() { return XGearCCCfg::TeamIsBlue(0, 0); }\\n"),   # 🔴 docs/100 §7.1: 規則が色の決めを読む')
t1 = "\n".join(L1)
io.open(P1, "w", encoding="utf-8", newline="").write(t1.replace("\n", "\r\n") if cr else t1)
REG = os.path.normpath(os.path.join(base, "..", "data", "cc_net_registry.json"))
g = io.open(REG, encoding="utf-8", newline="").read()
a = '"n1_random_any": 0,'
assert g.count(a) == 1 and "n10_color_in_rules" not in g
g = g.replace(a, a + ("\r\n" if "\r\n" in g else "\n") + '  "n10_color_in_rules": 0,')
io.open(REG, "w", encoding="utf-8", newline="").write(g)
print("tool + registry patched")
