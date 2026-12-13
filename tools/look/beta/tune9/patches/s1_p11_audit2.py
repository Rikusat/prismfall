# -*- coding: utf-8 -*-
# tune9 段 1・網の監査 s1b（net_audit_tune9_s1b.md）の直し:
#   ① U-1: 仮の計器の陰性対照 = xgear.CCHudAuditBad の 16 = 計器の外へ赤い光をはみ出させる（撮る口 13 に NEG の項目 gg_n1・gg_n2）
#   ② L2 の残り: 型 1 で効かない口の試作の警告が 32 個のうち 18 個しか見ていなかった → 残り 14 個を足す
#   ③ L8 の文の乱れ（Pawn.h の説明の位置）④ L6 の残り: xgear.CCScript をチートの口に ⑤ docs/86 N-14 の「1 秒に 1 回」→「1 秒の時点で 1 回」
import io
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))

# ① 計器の陰性対照（HUD）
s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "/ 8 = 置けない Q の揺れに四角の赤い被せを重ねる（枠の八角の外に出る = tune2 の最初の描き方）（監査が落とす事を見せる）\"), ECVF_Cheat);",
           "/ 8 = 置けない Q の揺れに四角の赤い被せを重ねる（枠の八角の外に出る = tune2 の最初の描き方）/ 16 = 仮のブーストの計器（tune9）の外へ赤い光をはみ出させる（監査が落とす事を見せる）\"), ECVF_Cheat);")
s = tp.rep(s, "GlyphBoost(Cx + R * FMath::Cos(A0) + 10.f * U, Cy + R * FMath::Sin(A0) + 8.f * U, H * 0.0065f, FLinearColor(0.80f, 0.90f, 1.f, Ae), 1.6f);",
           "GlyphBoost(Cx + R * FMath::Cos(A0) + 10.f * U, Cy + R * FMath::Sin(A0) + 8.f * U, H * 0.0065f, FLinearColor(0.80f, 0.90f, 1.f, Ae), 1.6f);" + NL
           + T + T + T + T + "if (GXGearCCHudAuditBad & 16) { LTile(Canvas, Cx + R * FMath::Cos(A0) - 14.f * U, Cy - R * FMath::Sin(A0) - 14.f * U, R * (1.f - FMath::Cos(A0)) + 34.f * U, 2.f * R * FMath::Sin(A0) + 28.f * U, FLinearColor(1.f, 0.22f, 0.18f, 0.40f * Ae)); }   // 🔴 監査 s1b U-1 の陰性対照（はみ出し）")
s = tp.rep(s, "H3Text(Canvas, Fx + Fw, Ty + 4.f * U, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Km * 100.f)), FLinearColor(1.f, 1.f, 1.f, Ae), 15.f * U, 2);",
           "H3Text(Canvas, Fx + Fw, Ty + 4.f * U, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Km * 100.f)), FLinearColor(1.f, 1.f, 1.f, Ae), 15.f * U, 2);" + NL
           + T + T + T + T + "if (GXGearCCHudAuditBad & 16) { LTile(Canvas, Tx - 10.f * U, Ty - 22.f * U, Tw + 20.f * U, 55.f * Stb + 32.f * U, FLinearColor(1.f, 0.22f, 0.18f, 0.40f * Ae)); }   // 🔴 監査 s1b U-1 の陰性対照（はみ出し）")
tp.save("XGearCCHUDLook.cpp", s)

# ① 撮る口 13 に NEG の項目
s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, "{ TEXT(\"gg_off2\"), TEXT(\"xgear.CCBoostGaugePos=0\") }, { TEXT(\"gg_p1b\"), TEXT(\"xgear.CCBoostGaugePos=1\") }, { TEXT(\"gg_p2b\"), TEXT(\"xgear.CCBoostGaugePos=2\") } };",
           "{ TEXT(\"gg_off2\"), TEXT(\"xgear.CCBoostGaugePos=0\") }, { TEXT(\"gg_p1b\"), TEXT(\"xgear.CCBoostGaugePos=1\") }, { TEXT(\"gg_p2b\"), TEXT(\"xgear.CCBoostGaugePos=2\") }," + NL
           + T + T + T + T + T + "{ TEXT(\"gg_n1\"), TEXT(\"xgear.CCBoostGaugePos=1;xgear.CCHudAuditBad=16\") }, { TEXT(\"gg_n2\"), TEXT(\"xgear.CCBoostGaugePos=2;xgear.CCHudAuditBad=16\") } };   // 🔴 監査 s1b U-1: 陰性対照 = 計器の外へはみ出させた枚（読む道具が名指しで落とす事を見る）")
tp.save("XGearCCGameMode.cpp", s)

# ② L2 の残り（口の試作 32 個を全部見る）
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "|| GXGearCCProtoLift >= 0.f || GXGearCCProtoMode >= 0 || GXGearCCProtoBoostFx != 1;",
           "|| GXGearCCProtoLift >= 0.f || GXGearCCProtoMode >= 0 || GXGearCCProtoBoostFx != 1" + NL
           + T + T + T + "|| GXGearCCProtoThrust >= 0.f || GXGearCCProtoBoostK >= 0.f || GXGearCCProtoBrakeK >= 0.f || GXGearCCProtoReturnK >= 0.f || GXGearCCProtoTurnK >= 0.f || GXGearCCProtoCoast >= 0.f || GXGearCCProtoFbBase >= 0.f" + NL
           + T + T + T + "|| GXGearCCProtoFbGain >= 0.f || GXGearCCProtoBaseAcc >= 0.f || GXGearCCProtoPulseSec >= 0.f || GXGearCCProtoPulseK >= 0.f || GXGearCCProtoOverDec >= 0.f || GXGearCCProtoBounceAlways >= 0 || GXGearCCProtoZoneBounce >= 0;   // 🔴 監査 s1b L2 の残り: 口の試作 32 個を全部見る（前は 18 個 = 残りは替えても黙って効かなかった）")
tp.save("XGearCCPawn.cpp", s)

# ③ L8 の文の乱れ（説明を元の行へ）
s = tp.load("XGearCCPawn.h")
s = tp.rep(s, "int32 T9SeenHit = 0, T9SeenBounce = 0;" + NL + T + "float T9KindWaitS = 0.f; bool bT9KindWarned = false;   // 🔴 tune9 段 1（監査 s1 L8）: 予測の門が走行の型を待った秒   // 🔴 tune9 段 1 の道具 ②（診断だけ）: [CC-HIT] / [CC-BOUNCE] を出した所までの通し番号",
           "int32 T9SeenHit = 0, T9SeenBounce = 0;   // 🔴 tune9 段 1 の道具 ②（診断だけ）: [CC-HIT] / [CC-BOUNCE] を出した所までの通し番号" + NL + T + "float T9KindWaitS = 0.f; bool bT9KindWarned = false;   // 🔴 tune9 段 1（監査 s1 L8）: 予測の門が走行の型を待った秒")
tp.save("XGearCCPawn.h", s)

# ④ L6 の残り（台本の口をチートの口に）
s = tp.load("XGearCCSimStat.cpp")
s = tp.rep(s, "600 刻みごとに [CC-SCRIPT]（位置・向き）。既定 0\"));",
           "600 刻みごとに [CC-SCRIPT]（位置・向き）。既定 0\"), ECVF_Cheat);   // 🔴 tune9 段 1（監査 s1b L6 の残り）: 診断の台本 = チートの口（出荷の版では置けない）")
tp.save("XGearCCSimStat.cpp", s)
tp.commit()

# ⑤ docs/86 の文
p = os.path.join(REPO, "docs", "86_CC_Network_Design.md")
raw = io.open(p, encoding="utf-8", newline="").read()
a = "世界の時刻 1 秒に 1 回"
assert raw.count(a) == 1, raw.count(a)
raw = raw.replace(a, "世界の時刻 1 秒の時点で 1 回")
io.open(p, "w", encoding="utf-8", newline="").write(raw)
print("docs/86 ok")
