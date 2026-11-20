# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-f: 日本語の書体を明示する（1 つは入れる）。
   今 = HUD はエンジンの小さい書体（Roboto）で、日本語はエンジンの暗黙の代わり（DroidSansFallback）で出ていた。
   入れる = CC の HUD の書体を 1 か所（XGearCCCfg::HudFont）にまとめ、欧文 = Roboto-Regular・日本語 = 代わりの書体を明示する:
     ① 置き場 <Project>/Content/XGearFonts/XGearJP.ttf（または .otf）が在ればそれ（後で Noto Sans JP などへ差し替える口・OFL の書体を置く）
     ② 無ければエンジン同梱の DroidSansFallback（Apache License 2.0 = 再配布してよい）
   大きさは前と同じ（エンジンの小さい書体の LegacyFontSize）。🔴 xgear.CCHudFont 0 = 前の形（エンジンの小さい書体）に戻す。"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel, count=1):
    c = s.count(old)
    if c != count:
        raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (rel, count, c, old[:90]))
    return s.replace(old, new)


rel = os.path.join(X, "XGearCCCfg.h")
p, crlf, s = load(rel)
s = rep(s, "	float Volume(int32 Cat);                // 0 = 効果 / 1 = 知らせ（全体 × 種類）\n",
        "	float Volume(int32 Cat);                // 0 = 効果 / 1 = 知らせ（全体 × 種類）\n"
        "	// 🔴 段 6: CC の HUD の書体（欧文 Roboto + 日本語 = 置き場の書体 か エンジン同梱の DroidSansFallback）。xgear.CCHudFont 0 = エンジンの小さい書体\n"
        "	class UFont* HudFont();\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCCfg.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearPlatform.h\"   // 🔴 段 6: 設定の置き場\n",
        "#include \"XGearPlatform.h\"   // 🔴 段 6: 設定の置き場\n#include \"Engine/Engine.h\"\n#include \"Engine/Font.h\"\n#include \"Fonts/CompositeFont.h\"\n#include \"Misc/Paths.h\"\n#include \"HAL/FileManager.h\"\n#include \"UObject/Package.h\"\n", rel)
s = rep(s, "static int32 GXGearCCAim = -1;\n" if "static int32 GXGearCCAim = -1;\n" in s else "int32 GXGearCCAim = -1;\n",
        ("static int32 GXGearCCAim = -1;\n" if "static int32 GXGearCCAim = -1;\n" in s else "int32 GXGearCCAim = -1;\n").replace("\n", "\n", 1)
        + "static int32 GXGearCCHudFont = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudFont(TEXT(\"xgear.CCHudFont\"), GXGearCCHudFont,\n"
        "	TEXT(\"CC 段 6: HUD の書体（1 = 明示 = 欧文 Roboto + 日本語 = Content/XGearFonts/XGearJP.ttf か エンジン同梱の DroidSansFallback / 0 = エンジンの小さい書体 = 前の形）\"));\n", rel)
IMPL = r'''
// ════ 🔴 段 6: CC の HUD の書体 ════
UFont* HudFont()
{
	static UFont* GFont = nullptr;
	static bool bLogged = false;
	UFont* Base = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (GXGearCCHudFont == 0 || !Base) { return Base; }
	if (GFont) { return GFont; }
	const FString Slot = FPaths::ProjectContentDir() / TEXT("XGearFonts");
	FString Jp;
	for (const TCHAR* Nm : { TEXT("XGearJP.ttf"), TEXT("XGearJP.otf") })
	{
		if (IFileManager::Get().FileExists(*(Slot / Nm))) { Jp = Slot / Nm; break; }
	}
	const bool bSlot = !Jp.IsEmpty();
	if (!bSlot) { Jp = FPaths::EngineContentDir() / TEXT("Slate/Fonts/DroidSansFallback.ttf"); }
	const FString Rb = FPaths::EngineContentDir() / TEXT("Slate/Fonts/Roboto-Regular.ttf");
	if (!IFileManager::Get().FileExists(*Jp) || !IFileManager::Get().FileExists(*Rb))
	{
		if (!bLogged) { bLogged = true; UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 書体のファイルが無い（%s / %s）= エンジンの小さい書体のまま"), *Rb, *Jp); }
		return Base;
	}
	UFont* F = NewObject<UFont>(GetTransientPackage(), TEXT("XGearCCHudFont"));
	F->AddToRoot();   // 試合をまたいで使う（GC で消さない）
	F->FontCacheType = EFontCacheType::Runtime;
	F->LegacyFontSize = Base->LegacyFontSize;   // 大きさは前と同じ
	FTypefaceEntry& D = F->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
	D.Name = TEXT("Regular");
	D.Font = FFontData(Rb, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	FTypefaceEntry& Fb = F->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
	Fb.Name = TEXT("Regular");
	Fb.Font = FFontData(Jp, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	GFont = F;
	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] HUD の書体 = 欧文 %s + 日本語 %s（%s）・大きさ %d（エンジンの小さい書体と同じ）"),
	       *FPaths::GetCleanFilename(Rb), *FPaths::GetCleanFilename(Jp), bSlot ? TEXT("置き場 Content/XGearFonts の書体") : TEXT("エンジン同梱 = Apache License 2.0"), F->LegacyFontSize);
	return GFont;
}
'''
s = rep(s, "}   // namespace XGearCCCfg\n", IMPL + "}   // namespace XGearCCCfg\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "	UFont* F = GEngine->GetSmallFont();\n", "	UFont* F = XGearCCCfg::HudFont();   // 🔴 段 6: 書体を明示（日本語 = DroidSansFallback か置き場の書体）\n", rel, count=2)
s = rep(s, "FText::FromString(Ot->NameTag), GEngine->GetSmallFont()", "FText::FromString(Ot->NameTag), XGearCCCfg::HudFont()", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCExt.cpp")
p, crlf, s = load(rel)
s = rep(s, "	UFont* F = GEngine->GetSmallFont();\n", "	UFont* F = XGearCCCfg::HudFont();   // 🔴 段 6: 書体を明示\n", rel)
if "#include \"XGearCCCfg.h\"" not in s:
    s = rep(s, "#include \"XGearCCExt.h\"\n", "#include \"XGearCCExt.h\"\n#include \"XGearCCCfg.h\"\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p110")
