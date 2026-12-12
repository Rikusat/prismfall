# -*- coding: utf-8 -*-
# tune8 の続き（Ric 2026-12-12 15:07 の追記 1）:「カメラの上げ幅 A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m を既定に焼く。H の切り替えだけ残す。」
#   = ロールごとの上げ幅をコードの値に固定する。組を選ぶ口 xgear.CCCamUpSet・ロールごとの口 xgear.CCRoleCamUp・測る口 xgear.CCCamUpAll と、
#     xgear.CCOpFix の「1 = オペレーターとジャマーだけ上げる」を外す。残すのは H（= xgear.CCCamViewLow・前の視点 = 上げない）だけ。
#   自機を透かす（xgear.CCOpFix 3 / xgear.CCHullHole）はカメラの上げ幅とは別の物 = 触らない。
#   戻し方 = このコミットを git revert（値そのものは前の既定 xgear.CCCamUpSet 1 と同じ = 既定の見えは変わらない）。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCPawn.cpp")
lines = s.split(NL)
# 1. xgear.CCOpFix の説明（1 は効かなくなる）
i = tp._idx(lines, "TEXT(\"CC Ric 2026-12-11: オペレーターとジャマーの「照準と自機の重なり」の対策を選ぶ。")
lines[i] = (T + "TEXT(\"CC Ric 2026-12-11: オペレーターとジャマーの「照準と自機の重なり」の対策。3 = 照準の近くだけ自機を透かす / 4 = 3 と同じ / 0・1 = 透かさない（既定 0）。"
            "🔴 tune8 2026-12-12: カメラの上げ幅は全ロールの既定に焼いた（A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m・H で前の視点）= 1（オペレーターとジャマーだけ上げる）は効かない。細かい数 = xgear.CCHullHole*\"));")
# 2. ロールごとの口（xgear.CCRoleCamUp）と組の口（xgear.CCCamUpSet）・測る口（xgear.CCCamUpAll）を外し、上げ幅の関数を焼いた値にする
a = tp._idx(lines, "static FString GXGearCCRoleCamUp;")
b = tp._idx(lines, "static float RoleCamUpFromCvar(int32 R)")
# b の関数の終わり = 次の行から最初の "}"（行の頭）
e = next(k for k in range(b, len(lines)) if lines[k] == "}")
keep_viewlow = [l for l in lines[a:e + 1] if "GXGearCCCamViewLow" in l and ("static int32" in l or "CVarXGearCCCamViewLow" in l)]
assert len(keep_viewlow) == 2, keep_viewlow
k0 = tp._idx(lines, "static FAutoConsoleVariableRef CVarXGearCCCamViewLow(")
help_line = lines[k0 + 1]
assert "TEXT(\"CC Ric 2026-12-12: 1 = 前の視点" in help_line, help_line
new = [
    "// 🔴 tune8（Ric 2026-12-12 15:07「カメラの上げ幅 A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m を既定に焼く。H の切り替えだけ残す」）",
    "//    = 上げ幅はコードの値（組を選ぶ口 xgear.CCCamUpSet・ロールごとの口 xgear.CCRoleCamUp・測る口 xgear.CCCamUpAll は外した）。残すのは H = xgear.CCCamViewLow だけ",
    "//    値の出どころ: O・J = Ric が tune7 で見た値・A・D・S = 枚で測って、照準の下の端から船体の上端までの空きをジャマーの +58 画素（900p）にそろえた値（tools/look/beta/tune8/scripts/t8_cam_gap.py）",
    "static int32 GXGearCCCamViewLow = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCCamViewLow(TEXT(\"xgear.CCCamViewLow\"), GXGearCCCamViewLow,",
    help_line,
    "static float RoleCamUpM(int32 R)",
    "{",
    T + "static const float Baked[5] = { 0.15f, 0.35f, 0.30f, 0.40f, 0.20f };   // アサルト・ディフェンダー・サポート・オペレーター・ジャマー（m）",
    T + "if (GXGearCCCamViewLow != 0) { return 0.f; }                         // H = 前の視点（上げない）",
    T + "return (R >= 0 && R < 5) ? Baked[R] : 0.f;",
    "}",
]
# a の前の行のコメント（tune7 段 A-7 対策 ① の口の説明 2 行）も、外した口の説明 = 書き換える
c0 = tp._idx(lines, "// 🔴 tune7 段 A-7 対策 ①（Ric 2026-12-11）: ロールごとにカメラの注視点を上げる口 = \"A:D:S:O:J\"")
assert c0 < a
lines[a:e + 1] = new
lines[c0] = "// 🔴 tune7 段 A-7 対策 ①（Ric 2026-12-11）: ロールごとにカメラの注視点を上げる（tune8 2026-12-12 に全ロールの既定へ焼いた = 下の RoleCamUpM）。自機が画面の下へ下がり、照準（画面の真ん中）が船体から外れる。"
s = NL.join(lines)
# 3. 呼ぶ所 3 つ
n = s.count("RoleCamUpFromCvar(")
assert n == 3, n
s = s.replace("RoleCamUpFromCvar(", "RoleCamUpM(")
assert "GXGearCCCamUpSet" not in s and "GXGearCCCamUpAll" not in s and "GXGearCCRoleCamUp" not in s
s = tp.sub_line(s, "const float RoleUpM = RoleCamUpM(FMath::Clamp(RoleIdx, 0, RoleCount() - 1));", "// 🔴 tune7 対策 ①: ロールごとの持ち上げ（口が空 = 0 = 前と同じ値）",
                "// 🔴 tune7 対策 ① → tune8 で既定に焼いた: ロールごとの持ち上げ（H = 0）")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r10 ok")
