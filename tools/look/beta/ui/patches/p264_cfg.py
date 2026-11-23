# -*- coding: utf-8 -*-
# p264: 見え 4 を既定に・書体の組が HudFont / HudFontLight にも効く（見え 4 のとき）
import os

X = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:80])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCCfg.cpp"), [
("""static int32 GXGearCCHudLook = 3;   // 🔴 β P2（Ric 2026-11-23・docs/94）: 部品の見えを既定に（推し・戻す = xgear.CCHudLook 2）
static FAutoConsoleVariableRef CVarXGearCCHudLook(TEXT("xgear.CCHudLook"), GXGearCCHudLook,
	TEXT("CC: 試合の HUD の見え（3 = 既定 = 部品の見え〔β P2・docs/94 = Ric の UI の部品〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え = 定位置だけ）"));""",
 """static int32 GXGearCCHudLook = 4;   // 🔴 β P2（Ric 2026-11-24・docs/78 §5u）: ガラスの見えを既定に（推し・戻す = xgear.CCHudLook 3 = 部品の見え / 2 = 前の UMG の見え）
static FAutoConsoleVariableRef CVarXGearCCHudLook(TEXT("xgear.CCHudLook"), GXGearCCHudLook,
	TEXT("CC: 試合の HUD の見え（4 = 既定 = ガラスの見え〔§5u = 上の部品はガラスの板・言葉は印と色・書体の組 xgear.CCHudFontSet〕/ 3 = 部品の見え〔docs/94〕/ 2 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え）"));"""),
("""UFont* HudFont()
{
	static UFont* GFont = nullptr;""", """// 前の書体（Roboto + 日本語の置き場の書体）= 見え 3 まで・書体の組 0・候補の書体が無いときの落ち先
static UFont* HudFontBase()
{
	static UFont* GFont = nullptr;"""),
("""UFont* HudFontLight()
{
	static UFont* GFontL = nullptr;
	static bool bTriedL = false;
	UFont* Reg = HudFont();""", """static UFont* HudFontLightBase()
{
	static UFont* GFontL = nullptr;
	static bool bTriedL = false;
	UFont* Reg = HudFontBase();"""),
("""	if (Set == 0) { return Face == 1 ? HudFontLight() : HudFont(); }
	static UFont* GSet[4][3] = {};
	static bool bTried[4][3] = {};
	if (GSet[Set][Face]) { return GSet[Set][Face]; }
	UFont* Fallback = Face == 1 ? HudFontLight() : HudFont();""", """	if (Set == 0) { return Face == 1 ? HudFontLightBase() : HudFontBase(); }
	static UFont* GSet[4][3] = {};
	static bool bTried[4][3] = {};
	if (GSet[Set][Face]) { return GSet[Set][Face]; }
	UFont* Fallback = Face == 1 ? HudFontLightBase() : HudFontBase();"""),
("""	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 書体の組 %d・字 %d（0 字 / 1 名札 / 2 数字）= 欧字 %s + 日本語 %s"), Set, Face, Lat[Set][Face], *FPaths::GetCleanFilename(J));
	return F;
}""", """	UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 書体の組 %d・字 %d（0 字 / 1 名札 / 2 数字）= 欧字 %s + 日本語 %s"), Set, Face, Lat[Set][Face], *FPaths::GetCleanFilename(J));
	return F;
}
// 🔴 β P2（§5u-2）: 見え 4 のときは、画面に直に描く字（導線の画面・得点表）も書体の組で描く = 前の書体（Noto Sans JP + Roboto）を画面から外す
UFont* HudFont()
{
	if (GXGearCCHudFont != 0 && HudLook() >= 4 && HudFontSet() > 0) { return HudFontOfSet(HudFontSet(), 0); }
	return HudFontBase();
}
UFont* HudFontLight()
{
	if (GXGearCCHudFont != 0 && HudLook() >= 4 && HudFontSet() > 0) { return HudFontOfSet(HudFontSet(), 1); }
	return HudFontLightBase();
}"""),
])
edit(os.path.join(X, "XGearCCCfg.h"), [
("""	// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の組（見え 4 の HUD だけが使う）= xgear.CCHudFontSet（1 A・2 B・3 C・0 = 前の書体）。""",
 """	// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-2）: 書体の組（見え 4 のとき HUD の字はすべてこれ = HudFont / HudFontLight もこれを返す）= xgear.CCHudFontSet（1 A・2 B・3 C・0 = 前の書体）。"""),
])
print("ok")
