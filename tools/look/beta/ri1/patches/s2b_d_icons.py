# -*- coding: utf-8 -*-
"""RI1 段 2b D（e）: 新しい技のアイコン 3 つ（docs/94 §2.26・Rb 合格 2026-12-20）= U56 オーバードライブ・U57 回復の弾・U58 スローフィールド。1 回だけ当てる。
   前の絵（U22・U49・U26）は消さない = xgear.CCRi が切の時は前の絵。使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_d_icons.py"""
import io
import os
import shutil
import sys

SRC = "C:/xgear_tools/incoming/XGEAR_HUD4_skill_icons_ri1/"
DST = "assets/ui/core_conquest/icon_skill/"
for a, b in (("XGEAR_skill_assault_e_overdrive.png", "U56_skill_assault_e_overdrive.png"),
             ("XGEAR_skill_support_q_heal_shot.png", "U57_skill_support_q_heal_shot.png"),
             ("XGEAR_skill_defender_f_slow_field.png", "U58_skill_defender_f_slow_field.png")):
    if not os.path.exists(DST + b):
        shutil.copyfile(SRC + a, DST + b)
        print("置いた", DST + b)


def patch(p, subs):
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for a, b in subs:
        if t.count(a) != 1:
            print("🔴 %s: %d か所: %s" % (p, t.count(a), a[:120]))
            sys.exit(1)
        t = t.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
    print("OK", p)


patch("tools/ui/xgear_ui_prep.py", [
    ("for i in list(range(21, 41)) + list(range(46, 51)):   # スキル 15・特性 5・右クリック 5（= 役の印）\n",
     "for i in list(range(21, 41)) + list(range(46, 51)) + list(range(56, 59)):   # スキル 15・特性 5・右クリック 5（= 役の印）・🔴 RI1 の新しい技 3（U56〜U58・docs/94 §2.26）\n")])
patch("tools/ui/xgear_ui_accept.py", [
    ("for i, n in zip(range(36, 41), [\"アサルトの特性",
     "for i, n in zip(range(56, 59), [\"アサルト E オーバードライブ\", \"サポート Q 回復の弾\", \"ディフェンダー F スローフィールド\"]):   # 🔴 RI1（docs/94 §2.26・xgear.CCRi が入の時の絵）\n"
     "    SPEC[\"U%d\" % i] = (\"icon_skill\", SQ, False, 256, n)\nfor i, n in zip(range(36, 41), [\"アサルトの特性")])
R = "tools/ue/cpp_src/XGear/"
patch(R + "XGearCCFlow.h", [
    ("	const TCHAR* RoleSkillW(const UWorld* W, int32 R, int32 Slot);",
     "	const TCHAR* RoleSkillArtW(const UWorld* W, int32 R, int32 Slot);   // 🔴 RI1 段 2b（docs/94 §2.26）: 口が入の新しい技の絵の番号（U56〜U58）。口が切・ほかの技 = nullptr = 前の絵\n"
     "	const TCHAR* RoleSkillW(const UWorld* W, int32 R, int32 Slot);")])
patch(R + "XGearCCFlow.cpp", [
    ("const TCHAR* XGearCCFlow::RoleTrait(int32 R) {",
     "const TCHAR* XGearCCFlow::RoleSkillArtW(const UWorld* W, int32 R, int32 Slot)   // 条件は RoleSkillW（名前）と同じ = 絵と名前が食い違わない\n"
     "{\n"
     "	const int32 Rb = XGearCCCfg::RiOf(W);\n"
     "	if ((Rb & 1) != 0 && R == 0 && Slot == 1) { return TEXT(\"U56\"); }\n"
     "	if ((Rb & 2) != 0 && R == 2 && Slot == 0 && (XGearCCCfg::TuneOf(W) & 32) != 0) { return TEXT(\"U57\"); }\n"
     "	if ((Rb & 4) != 0 && R == 1 && Slot == 2) { return TEXT(\"U58\"); }\n"
     "	return nullptr;\n"
     "}\n"
     "const TCHAR* XGearCCFlow::RoleTrait(int32 R) {")])
patch(R + "XGearCCHUDLook.cpp", [
    ("				                              TEXT(\"U49\"), TEXT(\"U50\"), TEXT(\"U51\"), TEXT(\"U61\"),",
     "				                              TEXT(\"U49\"), TEXT(\"U50\"), TEXT(\"U51\"), TEXT(\"U56\"), TEXT(\"U57\"), TEXT(\"U58\"), TEXT(\"U61\"),"),
    ("			const FString ArtId = (Ri == 2 && k == 0 && bT32h) ? FString(TEXT(\"U49\")) : FString::Printf(TEXT(\"U%d\"), 21 + Ri * 3 + k);",
     "			const TCHAR* ArtNew = XGearCCFlow::RoleSkillArtW(GetWorld(), Ri, k);   // 🔴 RI1 段 2b（docs/94 §2.26）: 新しい技の絵 U56〜U58（xgear.CCRi が切 = 前の絵）\n"
     "			const FString ArtId = ArtNew ? FString(ArtNew) : (Ri == 2 && k == 0 && bT32h) ? FString(TEXT(\"U49\")) : FString::Printf(TEXT(\"U%d\"), 21 + Ri * 3 + k);"),
    ("			const bool bArt = HasPart(*ArtId);\n",
     "			const bool bArt = HasPart(*ArtId);\n"
     "			{\n"
     "				// 証人: 枠に入れた絵の番号（変わった時だけ・部品が無い = 線の印に落ちた事も書く）\n"
     "				static FString ArtSeen[3];\n"
     "				const FString Seen = ArtId + (bArt ? TEXT(\"\") : TEXT(\"（🔴 部品が無い = 線の印）\"));\n"
     "				if (ArtSeen[k] != Seen) { ArtSeen[k] = Seen; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-PARTS] 技の絵 役 %d の %s = %s ｜ 名前 %s・口 xgear.CCRi %d\"), Ri, k == 0 ? TEXT(\"Q\") : (k == 1 ? TEXT(\"E\") : TEXT(\"F\")), *Seen, XGearCCFlow::RoleSkillW(GetWorld(), Ri, k), XGearCCCfg::RiOf(GetWorld())); }\n"
     "			}\n"),
    ("			const FString Id = (s < 3) ? FString::Printf(TEXT(\"U%d\"), 21 + r * 3 + s) : FString(LookRoleMark(r));\n",
     "			const TCHAR* IdNew = (s < 3) ? XGearCCFlow::RoleSkillArtW(GetWorld(), r, s) : nullptr;   // 🔴 RI1 段 2b: 口が入 = 新しい技の絵\n"
     "			const FString Id = IdNew ? FString(IdNew) : (s < 3) ? FString::Printf(TEXT(\"U%d\"), 21 + r * 3 + s) : FString(LookRoleMark(r));\n"),
])
