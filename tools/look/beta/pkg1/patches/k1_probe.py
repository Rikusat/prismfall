# -*- coding: utf-8 -*-
"""PKG1 計器 1: 製品の版でも動く計器 XGearCCProbe（-XGearProbe=<置き場> の時だけ）の差し込み。新しいファイル XGearCCProbe.h / .cpp は別に置いた。
  ① 見本の口 HudMock() = 製品の版では計器の時だけ通す（前 = 製品の版はいつも 0）
  ② 事実の記録: 盤面の配置のファイル・機体の表・ステージの登録簿・入口（シェル・導線の段）・書体・機体ごとのメッシュと材
  どれも計器が切なら何もしない（Fact / Miss は頭で戻る）。試合の計算・複製・サーバーには触らない。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before  # noqa: E402

# ---- XGearCCCfg.cpp ----
P = load("XGearCCCfg.cpp")
P = rep(P, '#include "XGearCCCfg.h"\n', '#include "XGearCCCfg.h"\n#include "XGearCCProbe.h"   // PKG1（計器）\n')
P = rep(P, "#if UE_BUILD_SHIPPING\n\treturn 0;\n#else\n\treturn GXGearCCHudMock;\n#endif\n",
        "#if UE_BUILD_SHIPPING\n\treturn XGearCCProbe::On() ? GXGearCCHudMock : 0;   // 🔴 PKG1: 製品の版 = 計器（-XGearProbe=）の時だけ見本の場面を通す（引数なし = 前と同じ 0）\n#else\n\treturn GXGearCCHudMock;\n#endif\n")
P = ins_after(P, "GFont = F;", ['XGearCCProbe::Fact(TEXT("font_hud"), FString::Printf(TEXT("欧文 %s + 日本語 %s（%s）"), *FPaths::GetCleanFilename(Rb), *FPaths::GetCleanFilename(Jp), bSlot ? TEXT("置き場 Content/XGearFonts") : TEXT("🔴 エンジン同梱 = 置き場の書体が無い")));'])
P = ins_before(P, "[CC-FONT] 🔴 書体のファイルが無い（%s / %s）= エンジンの小さい書体のまま", ['XGearCCProbe::Miss(TEXT("font"), Jp);'])
P = ins_before(P, "[CC-FONT] 🔴 名札の細い書体が無い", ['XGearCCProbe::Miss(TEXT("font"), bJp ? RbL : JpL);'])
P = ins_before(P, "[CC-FONT] 🔴 字の種類 5（日本語の太字）の書体が無い", ['XGearCCProbe::Miss(TEXT("font"), J5);'])
P = ins_before(P, "[CC-FONT] 🔴 書体の組 %d の字 %d が無い", ['XGearCCProbe::Miss(TEXT("font"), FString::Printf(TEXT("%s / %s"), *L, *J));'])
save("XGearCCCfg.cpp", P)

# ---- XGearCCBoard.cpp ----
P = load("XGearCCBoard.cpp")
P = rep(P, '#include "XGearCCBoard.h"\n', '#include "XGearCCBoard.h"\n#include "XGearCCProbe.h"   // PKG1（計器）\n')
P = ins_before(P, "if (LayoutFile.IsEmpty())", [
    'XGearCCProbe::Fact(TEXT("layout"), FString::Printf(TEXT("%s ｜ 出撃点 %d・拠点 %d・経路 %d"), LayoutFile.IsEmpty() ? TEXT("🔴 無い") : *LayoutFile, Spawns.Num(), Sites.Num(), Routes.Num()));'])
P = ins_before(P, "if (const float* V = GearYawFixMap.Find(Key))", [
    'XGearCCProbe::Fact(TEXT("gear_table"), GearKeysHave.Num() > 0 ? FString::Printf(TEXT("cc_gears.gen.txt ｜ 鍵 %d 個"), GearKeysHave.Num()) : FString(TEXT("🔴 無い（鍵 0 個）")));'])
save("XGearCCBoard.cpp", P)

# ---- XGearShell.cpp ----
P = load("XGearShell.cpp")
P = rep(P, '#include "XGearShell.h"\n', '#include "XGearShell.h"\n#include "XGearCCProbe.h"   // PKG1（計器）\n')
P = ins_after(P, "[STAGE-LIST] 登録簿を読んだ", ['XGearCCProbe::Fact(TEXT("stages"), Rows.Num() > 0 ? FString::Printf(TEXT("stages.txt ｜ %d 件"), Rows.Num()) : FString(TEXT("🔴 無い（0 件）")));'])
save("XGearShell.cpp", P)

# ---- XGearCCGameMode.cpp ----
P = load("XGearCCGameMode.cpp")
P = rep(P, '#include "XGearShell.h"           // 確認部屋の入口・Esc（部品）\n', '#include "XGearShell.h"           // 確認部屋の入口・Esc（部品）\n#include "XGearCCProbe.h"         // PKG1（計器）\n')
P = ins_before(P, "// ---- 自機 ----", [
    'XGearCCProbe::Fact(TEXT("entry"), FString::Printf(TEXT("盤面 %s ｜ シェル %s ｜ 導線の段 %s ｜ 出撃点 %d"), *CCMapShort(GetWorld()), ShellActor ? TEXT("有り") : TEXT("無し"), XGearCCFlow::StageName(XGearCCFlow::Stage()), Brd().Spawns.Num()));'])
save("XGearCCGameMode.cpp", P)

# ---- XGearCCPawn.cpp ----
P = load("XGearCCPawn.cpp")
P = rep(P, '#include "XGearCCFrameRec.h"   // LOAD1（計器）\n', '#include "XGearCCFrameRec.h"   // LOAD1（計器）\n#include "XGearCCProbe.h"      // PKG1（計器）\n')
P = ins_before(P, "if (!M && bQuietIfMissing)", [
    "if (XGearCCProbe::On())",
    "{",
    "\t// PKG1（計器）: 機体ごとのメッシュと材（製品の版で仮の箱・既定の材になっていないかの証人）",
    "\tUMaterialInterface* M0 = Body ? Body->GetMaterial(0) : nullptr;",
    '\tXGearCCProbe::Fact(*FString::Printf(TEXT("gear %s"), *GetName()), FString::Printf(TEXT("役割 %s ｜ 鍵 %s ｜ メッシュ %s ｜ 材 0 = %s"), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,',
    '\t\tM ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), M0 ? *M0->GetName() : TEXT("(無し)")));',
    "}"])
save("XGearCCPawn.cpp", P)
commit()
print("OK k1 probe")
