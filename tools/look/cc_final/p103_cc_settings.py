# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-d: 設定の保存と読み込み（docs/89 §8 = 今ある設定の置き場に項目を足す）
   項目 = 照準の感度・自由アングルの感度・自由アングルの方式（押す / 切り替え）・離したときの戻り方・音量 3 つ（全体 = 前から在る / 効果 / 知らせ）。
   🔴 置き場は前と同じ（XGearPlatform の FXGearSettings・key=value の素のテキスト・後で Steam Cloud へ差し替える抽象の向こう）。
   🔴 自動のラン（ゲート・リグ・網のラン・性能のラン）は Ric の保存した設定を読まない・書かない = 結果が Ric の設定に依らない:
      ランチャーが -XGearNoSavedSettings を付ける → 置き場は Saved/XGearSettings_auto.txt（起動の最初に消す = 既定から始まる）。
      試しのランは -XGearSettingsFile=<path>（こちらが勝つ）。Ric が遊ぶ起動（--lookdev の無い ready）は前と同じ Saved/XGearSettings.txt。
   🔴 当て方: 盤面へ着いた時（GameMode の最初の Tick）と設定の画面で変えた時に、cvar を ECVF_SetByGameSetting で当てる
      = 引数・コンソールで決めた値（SetByConsole）が勝つ。×1.00 は既定に従う（−1）= 確認部屋のキー 0 の段がまた効く。
   + 設定の画面（共有のシェルの画面）にボタンを足す（番号 0〜2 は前のまま・見た目の判断は後）+ 台本 xgear.ShellSettingsTest。"""
import os
import re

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


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


def insert_before_line(s, prefix, block, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix), s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s insert-before expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    i = hits[0].start()
    return s[:i] + block + s[i:]


# ================================================================ 置き場（共有）
rel = os.path.join(X, "XGearPlatform.h")
p, crlf, s = load(rel)
s = rep(s, "	bool bBorderless = true;      // §2d オーバーレイ互換（排他フルスクリーンにしない）\n",
        "	bool bBorderless = true;      // §2d オーバーレイ互換（排他フルスクリーンにしない）\n"
        "	// 🔴 段 6（CORE CONQUEST・docs/89 §8）: 操作と音量。≤ 0 / −1 = 既定（コードの値に従う）\n"
        "	float AimSens = -1.f;         // 照準の感度 °/カウント（xgear.CCAimSens）\n"
        "	float FreeLookSens = -1.f;    // 自由アングルの感度 °/カウント（xgear.CCFreeLookSens）\n"
        "	int32 FreeLookToggle = -1;    // 0 = 押している間 / 1 = 切り替え（xgear.CCFreeLookToggle）\n"
        "	int32 FreeLookReturn = -1;    // 0 = すぐ / 1 = なめらか / 2 = 船体がその向きへ向き直る（xgear.CCFreeLookReturn）\n"
        "	float SfxVolume = 1.f;        // 効果（全体 MasterVolume が掛かる）\n"
        "	float CueVolume = 1.f;        // 知らせ（全体 MasterVolume が掛かる）\n", rel)
s = rep(s, "XGEAR5_API void XGearSaveSettings();\n",
        "XGEAR5_API void XGearSaveSettings();\n"
        "// 🔴 段 6: 自動のラン（ランチャーが -XGearNoSavedSettings を付ける・-XGearSettingsFile= の指定なし）= Ric の保存した設定を読まない・書かない\n"
        "XGEAR5_API bool XGearSettingsAutoRun();\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearPlatform.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"Misc/Paths.h\"\n", "#include \"Misc/Paths.h\"\n#include \"Misc/CommandLine.h\"\n#include \"Misc/Parse.h\"\n#include \"HAL/FileManager.h\"\n", rel)
s = insert_before_line(s, "class FXGearLocalSettingsStore final : public IXGearSettingsStore",
    "// 🔴 段 6: 置き場の決め方（試しのラン = 指定のファイル / 自動のラン = Saved/XGearSettings_auto.txt / Ric = Saved/XGearSettings.txt）\n"
    "static FString XGearSettingsFileOverride()\n"
    "{\n"
    "	FString P;\n"
    "	return (FParse::Value(FCommandLine::Get(), TEXT(\"XGearSettingsFile=\"), P) && !P.IsEmpty()) ? P : FString();\n"
    "}\n"
    "bool XGearSettingsAutoRun() { return FParse::Param(FCommandLine::Get(), TEXT(\"XGearNoSavedSettings\")) && XGearSettingsFileOverride().IsEmpty(); }\n"
    "static FString XGearSettingsAutoPath() { return FPaths::ProjectSavedDir() / TEXT(\"XGearSettings_auto.txt\"); }\n\n", rel)
s = rep(s, "			else if (K == TEXT(\"borderless\")) { Out.bBorderless = (FCString::Atoi(*V) != 0); }\n",
        "			else if (K == TEXT(\"borderless\")) { Out.bBorderless = (FCString::Atoi(*V) != 0); }\n"
        "			else if (K == TEXT(\"aimSens\")) { Out.AimSens = FCString::Atof(*V); }\n"
        "			else if (K == TEXT(\"freeLookSens\")) { Out.FreeLookSens = FCString::Atof(*V); }\n"
        "			else if (K == TEXT(\"freeLookToggle\")) { Out.FreeLookToggle = FCString::Atoi(*V); }\n"
        "			else if (K == TEXT(\"freeLookReturn\")) { Out.FreeLookReturn = FCString::Atoi(*V); }\n"
        "			else if (K == TEXT(\"sfxVolume\")) { Out.SfxVolume = FCString::Atof(*V); }\n"
        "			else if (K == TEXT(\"cueVolume\")) { Out.CueVolume = FCString::Atof(*V); }\n", rel)
s = rep(s, "			+ FString::Printf(TEXT(\"borderless=%d\"), In.bBorderless ? 1 : 0) + NL;\n",
        "			+ FString::Printf(TEXT(\"borderless=%d\"), In.bBorderless ? 1 : 0) + NL\n"
        "			+ FString::Printf(TEXT(\"aimSens=%.4f\"), In.AimSens) + NL\n"
        "			+ FString::Printf(TEXT(\"freeLookSens=%.4f\"), In.FreeLookSens) + NL\n"
        "			+ FString::Printf(TEXT(\"freeLookToggle=%d\"), In.FreeLookToggle) + NL\n"
        "			+ FString::Printf(TEXT(\"freeLookReturn=%d\"), In.FreeLookReturn) + NL\n"
        "			+ FString::Printf(TEXT(\"sfxVolume=%.3f\"), In.SfxVolume) + NL\n"
        "			+ FString::Printf(TEXT(\"cueVolume=%.3f\"), In.CueVolume) + NL;\n", rel)
s = rep(s, "	static FString Path() { return FPaths::ProjectSavedDir() / TEXT(\"XGearSettings.txt\"); }\n",
        "	static FString Path()\n"
        "	{\n"
        "		const FString O = XGearSettingsFileOverride();\n"
        "		if (!O.IsEmpty()) { return O; }\n"
        "		return XGearSettingsAutoRun() ? XGearSettingsAutoPath() : FPaths::ProjectSavedDir() / TEXT(\"XGearSettings.txt\");\n"
        "	}\n", rel)
s = rep(s, "		GSettingsLoaded = true;\n		const bool bOk = GStoreImpl.Load(GSettings);\n",
        "		GSettingsLoaded = true;\n"
        "		if (XGearSettingsAutoRun()) { IFileManager::Get().Delete(*XGearSettingsAutoPath(), false, true, true); }   // 🔴 段 6: 自動のランは既定から始める（前のランの書き残しを読まない）\n"
        "		const bool bOk = GStoreImpl.Load(GSettings);\n", rel)
s = rep(s, "		       GSettings.bBorderless ? 1 : 0);\n	}\n	return GSettings;\n",
        "		       GSettings.bBorderless ? 1 : 0);\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[PLATFORM] 設定（CC・段 6）: 照準 %.4f 自由 %.4f 方式 %d 戻り方 %d 効果 %.2f 知らせ %.2f ｜ %s\"),\n"
        "		       GSettings.AimSens, GSettings.FreeLookSens, GSettings.FreeLookToggle, GSettings.FreeLookReturn, GSettings.SfxVolume, GSettings.CueVolume,\n"
        "		       !XGearSettingsFileOverride().IsEmpty() ? TEXT(\"試しのラン = 指定のファイル\") : (XGearSettingsAutoRun() ? TEXT(\"自動のラン = Ric の設定を読まない\") : TEXT(\"Ric の設定\")));\n"
        "	}\n	return GSettings;\n", rel)
s = rep(s, "		&& Back.bBorderless == Cur.bBorderless;\n",
        "		&& Back.bBorderless == Cur.bBorderless\n"
        "		&& FMath::IsNearlyEqual(Back.AimSens, Cur.AimSens, 0.0001f) && FMath::IsNearlyEqual(Back.FreeLookSens, Cur.FreeLookSens, 0.0001f)\n"
        "		&& Back.FreeLookToggle == Cur.FreeLookToggle && Back.FreeLookReturn == Cur.FreeLookReturn\n"
        "		&& FMath::IsNearlyEqual(Back.SfxVolume, Cur.SfxVolume, 0.001f) && FMath::IsNearlyEqual(Back.CueVolume, Cur.CueVolume, 0.001f);\n", rel)
s = rep(s, "	            \" / 保存先 = %s\"),\n",
        "	            \" CC=%.4f/%.4f/%d/%d/%.2f/%.2f / 保存先 = %s\"),\n", rel)
s = rep(s, "	       *Back.PlayerName, Back.MasterVolume, Back.QualityPreset, Back.bBorderless ? 1 : 0,\n	       *Store.DescribeLocation());\n",
        "	       *Back.PlayerName, Back.MasterVolume, Back.QualityPreset, Back.bBorderless ? 1 : 0,\n"
        "	       Back.AimSens, Back.FreeLookSens, Back.FreeLookToggle, Back.FreeLookReturn, Back.SfxVolume, Back.CueVolume,\n"
        "	       *Store.DescribeLocation());\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ CC の口（当てる・画面の行・ボタン・音量）
rel = os.path.join(X, "XGearCCCfg.h")
p, crlf, s = load(rel)
s = rep(s, "	const TCHAR* FreeLookReturnName(int32 R);\n",
        "	const TCHAR* FreeLookReturnName(int32 R);\n"
        "\n"
        "	// ---- 🔴 段 6: 保存する設定（docs/89 §8。置き場 = XGearPlatform の FXGearSettings）----\n"
        "	void ApplySettings(const TCHAR* Why);   // 保存した設定を手元の cvar へ当てる（自動のランは当てない = ログに残す）\n"
        "	FString SettingsLines();                // 設定の画面の CC の行\n"
        "	void SettingsButton(int32 Which);       // 0 照準− / 1 照準+ / 2 自由− / 3 自由+ / 4 方式 / 5 戻り方 / 6 効果+ / 7 知らせ+\n"
        "	float Volume(int32 Cat);                // 0 = 効果 / 1 = 知らせ（全体 × 種類）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCCfg.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"HAL/IConsoleManager.h\"\n", "#include \"HAL/IConsoleManager.h\"\n#include \"XGearPlatform.h\"   // 🔴 段 6: 設定の置き場\n", rel)
IMPL = r'''
// ════ 🔴 段 6: 保存する設定（docs/89 §8）════
static const float GSensMul[] = { 0.5f, 0.6f, 0.7f, 0.8f, 0.9f, 1.0f, 1.1f, 1.25f, 1.4f, 1.6f, 1.8f, 2.0f };   // 既定（PlayerDefaults）× これ
static constexpr int32 GSensMulOne = 5;
static float StepSens(float Cur, float Def, int32 Dir)
{
	const float M = (Cur > 0.f) ? Cur / Def : 1.f;
	int32 Best = GSensMulOne;
	for (int32 i = 0; i < int32(UE_ARRAY_COUNT(GSensMul)); ++i) { if (FMath::Abs(GSensMul[i] - M) < FMath::Abs(GSensMul[Best] - M)) { Best = i; } }
	const int32 N = FMath::Clamp(Best + Dir, 0, int32(UE_ARRAY_COUNT(GSensMul)) - 1);
	return (N == GSensMulOne) ? -1.f : Def * GSensMul[N];   // ×1.00 = 既定に従う（−1）= 確認部屋のキー 0 の段がまた効く
}
static float StepVol(float V) { return (V >= 0.999f) ? 0.f : FMath::Min(1.f, FMath::RoundToFloat((V + 0.1f) * 10.f) / 10.f); }
static void SetCvF(const TCHAR* Name, float V)
{
	if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		if (FMath::Abs(Cv->GetFloat() - V) > 1e-5f) { Cv->Set(V, ECVF_SetByGameSetting); }   // 引数・コンソールで決めた値（SetByConsole）が勝つ
	}
}
float Volume(int32 Cat)
{
	const FXGearSettings& S = XGearSettings();
	return FMath::Clamp(S.MasterVolume, 0.f, 1.f) * FMath::Clamp(Cat == 1 ? S.CueVolume : S.SfxVolume, 0.f, 1.f);
}
void ApplySettings(const TCHAR* Why)
{
	const FXGearSettings& S = XGearSettings();
	const bool bAuto = XGearSettingsAutoRun();
	if (!bAuto)
	{
		SetCvF(TEXT("xgear.CCAimSens"), S.AimSens > 0.f ? S.AimSens : -1.f);
		SetCvF(TEXT("xgear.CCFreeLookSens"), S.FreeLookSens > 0.f ? S.FreeLookSens : -1.f);
		SetCvF(TEXT("xgear.CCFreeLookToggle"), float(S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : -1));
		SetCvF(TEXT("xgear.CCFreeLookReturn"), float(S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : -1));
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SETTINGS] %s: %s ｜ 保存 = 照準 %.4f・自由 %.4f・方式 %d・戻り方 %d・音量 全体 %.2f / 効果 %.2f / 知らせ %.2f ｜ 効いている値 = 照準 %.4f°/カウント・自由アングル %.4f・方式 %d・戻り方 %d・音量 効果 %.2f / 知らせ %.2f"),
	       Why, bAuto ? TEXT("自動のラン（-XGearNoSavedSettings）= 保存した設定を当てない") : TEXT("保存した設定を当てた"),
	       S.AimSens, S.FreeLookSens, S.FreeLookToggle, S.FreeLookReturn, S.MasterVolume, S.SfxVolume, S.CueVolume,
	       AimSensDeg(), FreeLookSens(), FreeLookToggle(), FreeLookReturn(), Volume(0), Volume(1));
}
FString SettingsLines()
{
	const FXGearSettings& S = XGearSettings();
	const float A = S.AimSens > 0.f ? S.AimSens : PlayerDefaults::AimSensDeg;
	const float F = S.FreeLookSens > 0.f ? S.FreeLookSens : PlayerDefaults::FreeLookSensDeg;
	const int32 T = S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : PlayerDefaults::FreeLookToggle;
	const int32 R = S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : PlayerDefaults::FreeLookReturn;
	return FString::Printf(
		TEXT("CORE CONQUEST\n")
		TEXT("照準の感度        ×%.2f（%.3f°/カウント）\n")
		TEXT("自由アングルの感度 ×%.2f（%.3f°/カウント）\n")
		TEXT("自由アングル      %s ／ 離したとき %s\n")
		TEXT("音量（効果・知らせ）%.0f %% ／ %.0f %%（全体が掛かる）"),
		A / PlayerDefaults::AimSensDeg, A, F / PlayerDefaults::FreeLookSensDeg, F,
		T == 1 ? TEXT("切り替え（Shift）") : TEXT("押している間（Shift）"), FreeLookReturnName(R),
		S.SfxVolume * 100.f, S.CueVolume * 100.f);
}
void SettingsButton(int32 Which)
{
	FXGearSettings& S = XGearSettings();
	switch (Which)
	{
	case 0: S.AimSens = StepSens(S.AimSens, PlayerDefaults::AimSensDeg, -1); break;
	case 1: S.AimSens = StepSens(S.AimSens, PlayerDefaults::AimSensDeg, +1); break;
	case 2: S.FreeLookSens = StepSens(S.FreeLookSens, PlayerDefaults::FreeLookSensDeg, -1); break;
	case 3: S.FreeLookSens = StepSens(S.FreeLookSens, PlayerDefaults::FreeLookSensDeg, +1); break;
	case 4: S.FreeLookToggle = 1 - (S.FreeLookToggle >= 0 ? FMath::Clamp(S.FreeLookToggle, 0, 1) : PlayerDefaults::FreeLookToggle); break;
	case 5: S.FreeLookReturn = ((S.FreeLookReturn >= 0 ? FMath::Clamp(S.FreeLookReturn, 0, 2) : PlayerDefaults::FreeLookReturn) + 1) % 3; break;
	case 6: S.SfxVolume = StepVol(S.SfxVolume); break;
	case 7: S.CueVolume = StepVol(S.CueVolume); break;
	default: return;
	}
	ApplySettings(TEXT("設定の画面で変えた（保存は画面を出るとき）"));
}
'''
s = rep(s, "}   // namespace XGearCCCfg\n", IMPL + "}   // namespace XGearCCCfg\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 設定の画面（共有のシェルの画面）
rel = os.path.join(X, "XGearShellWidgets.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearPlatform.h\"\n", "#include \"XGearPlatform.h\"\n#include \"XGearCCCfg.h\"   // 🔴 段 6: 設定の画面の CC の行とボタン\n", rel)
s = rep(s, "	Body = MkText(TEXT(\"Body\"), 14, kDim);\n	PlaceAt(Body, FVector2D(0.5f, 0.28f), FVector2D(-260, 0), FVector2D(620, 260));\n",
        "	Body = MkText(TEXT(\"Body\"), 14, kDim);\n	PlaceAt(Body, FVector2D(0.5f, 0.20f), FVector2D(-260, 0), FVector2D(620, 300));   // 🔴 段 6: 行が増えた（CC の 5 行）\n", rel)
s = rep(s, "	UButton* V = MkButton(TEXT(\"Vol\"), TEXT(\"音量 +\"), 0, 15);\n"
           "	PlaceAt(V, FVector2D(0.5f, 0.62f), FVector2D(-170, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));\n"
           "	UButton* Q = MkButton(TEXT(\"Qual\"), TEXT(\"画質 切替\"), 1, 15);\n"
           "	PlaceAt(Q, FVector2D(0.5f, 0.62f), FVector2D(0, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));\n"
           "	UButton* B = MkButton(TEXT(\"Back\"), TEXT(\"戻る\"), 2, 15);\n"
           "	PlaceAt(B, FVector2D(0.5f, 0.62f), FVector2D(170, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));\n",
        "	// 🔴 段 6（CORE CONQUEST・docs/89 §8）: 感度・自由アングル・音量 2 つを足す。番号 0〜2 は前のまま（作る順 = 番号の順 = RigClick の添字）。\n"
        "	//   並び・大きさ・色は段 6 の残り（見た目の判断は後）\n"
        "	struct FSB { const TCHAR* Name; const TCHAR* Label; float Row; float Col; };\n"
        "	static const FSB Bs[] = {\n"
        "		{TEXT(\"Vol\"), TEXT(\"全体 +\"), 0, 0}, {TEXT(\"Qual\"), TEXT(\"画質 切替\"), 0, 3}, {TEXT(\"Back\"), TEXT(\"戻る\"), 2, 3},\n"
        "		{TEXT(\"Sfx\"), TEXT(\"効果 +\"), 0, 1}, {TEXT(\"Cue\"), TEXT(\"知らせ +\"), 0, 2},\n"
        "		{TEXT(\"AimDn\"), TEXT(\"照準の感度 −\"), 1, 0}, {TEXT(\"AimUp\"), TEXT(\"照準の感度 +\"), 1, 1},\n"
        "		{TEXT(\"FlDn\"), TEXT(\"自由の感度 −\"), 1, 2}, {TEXT(\"FlUp\"), TEXT(\"自由の感度 +\"), 1, 3},\n"
        "		{TEXT(\"FlTog\"), TEXT(\"自由 押す/切替\"), 2, 0}, {TEXT(\"FlRet\"), TEXT(\"離したとき\"), 2, 1},\n"
        "	};\n"
        "	for (int32 i = 0; i < int32(UE_ARRAY_COUNT(Bs)); ++i)\n"
        "	{\n"
        "		UButton* Bt = MkButton(Bs[i].Name, Bs[i].Label, i, 15);\n"
        "		PlaceAt(Bt, FVector2D(0.5f, 0.62f + 0.06f * Bs[i].Row), FVector2D(-320.f + 160.f * Bs[i].Col, 0), FVector2D(150, 38), FVector2D(0.f, 0.f));\n"
        "	}\n", rel)
s = rep(s, "		TEXT(\"音量              %.0f %%\\n\")\n", "		TEXT(\"音量（全体）      %.0f %%\\n\")\n", rel)
s = rep(s, "		TEXT(\"ウィンドウ        %s（Steam オーバーレイ互換）\\n\\n\")\n",
        "		TEXT(\"ウィンドウ        %s（Steam オーバーレイ互換）\\n\\n%s\\n\\n\")\n", rel)
s = rep(s, "		S.bBorderless ? TEXT(\"ボーダーレス\") : TEXT(\"排他フルスクリーン\"),\n		*XGearSettingsStore().DescribeLocation())));\n",
        "		S.bBorderless ? TEXT(\"ボーダーレス\") : TEXT(\"排他フルスクリーン\"),\n		*XGearCCCfg::SettingsLines(),\n		*XGearSettingsStore().DescribeLocation())));\n", rel)
s = rep(s, "	else if (Idx == 1)\n	{\n		S.QualityPreset = (S.QualityPreset + 1) % 3;\n		RefreshBody();\n	}\n	else if (AXGearShell* Sh = Shell.Get())\n",
        "	else if (Idx == 1)\n	{\n		S.QualityPreset = (S.QualityPreset + 1) % 3;\n		RefreshBody();\n	}\n"
        "	else if (Idx >= 3 && Idx <= 10)\n"
        "	{\n"
        "		// 🔴 段 6: 3 効果+ / 4 知らせ+ / 5 照準− / 6 照準+ / 7 自由− / 8 自由+ / 9 方式 / 10 戻り方\n"
        "		static const int32 Map[8] = { 6, 7, 0, 1, 2, 3, 4, 5 };\n"
        "		XGearCCCfg::SettingsButton(Map[Idx - 3]);\n"
        "		RefreshBody();\n"
        "	}\n"
        "	else if (AXGearShell* Sh = Shell.Get())\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台本（設定の画面を実クリックで回す）
rel = os.path.join(X, "XGearShell.h")
p, crlf, s = load(rel)
s = rep(s, "	int32 CCTestStep = 0;             // 🔴 段 6: xgear.ShellCCTest（CORE CONQUEST の導線の台本）\n",
        "	int32 CCTestStep = 0;             // 🔴 段 6: xgear.ShellCCTest（CORE CONQUEST の導線の台本）\n"
        "	int32 SetTestStep = 0;            // 🔴 段 6: xgear.ShellSettingsTest（設定の保存の台本）\n"
        "	float SetTestT = 0.f;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearShell.cpp")
p, crlf, s = load(rel)
s = rep(s, "static bool GXGearShellCCTestDone = false;\n",
        "static bool GXGearShellCCTestDone = false;\n"
        "static bool GXGearShellSettingsTestDone = false;\n"
        "static float GXGearShellSettingsTest = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearShellSettingsTest(\n"
        "	TEXT(\"xgear.ShellSettingsTest\"), GXGearShellSettingsTest,\n"
        "	TEXT(\"段 6: <秒> に TITLE の SETTINGS → 照準の感度 + ×2・自由の感度 −・方式・戻り方・効果 +・知らせ + → 戻る（= 保存）を実クリック（1 回だけ）。設定の保存の台本\"), ECVF_Cheat);\n", rel)
RIG = r'''	// 🔴 段 6（設定の保存の台本 = 実クリックの経路）: xgear.ShellSettingsTest <秒>（1 回だけ・戻る = 保存）
	if (GXGearShellSettingsTest > 0.f && !GXGearShellSettingsTestDone && GetWorld()->GetTimeSeconds() >= GXGearShellSettingsTest && Screen)
	{
		SetTestT += Dt;
		static const int32 Seq[] = { 6, 6, 7, 9, 10, 3, 4, 2 };
		if (State == EXGearShellState::Title && SetTestStep == 0)
		{
			SetTestStep = 1;
			SetTestT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: TITLE の SETTINGS（ボタン 3 / 全 %d 個）を実クリック（設定の保存の台本）"), Screen->ButtonCount());
			Screen->RigClick(3);
		}
		else if (State == EXGearShellState::Settings && SetTestStep >= 1 && SetTestT >= 0.4f && SetTestStep - 1 < int32(UE_ARRAY_COUNT(Seq)))
		{
			const int32 B = Seq[SetTestStep - 1];
			SetTestT = 0.f;
			++SetTestStep;
			if (B == 2) { GXGearShellSettingsTestDone = true; }
			UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: SETTINGS のボタン %d（全 %d 個）を実クリック"), B, Screen->ButtonCount());
			Screen->RigClick(B);
		}
	}
'''
s = insert_before_line(s, "	// 🔴 段 6（CORE CONQUEST の導線の台本 = 実クリックの経路）", RIG, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 盤面へ着いた時に当てる
rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = insert_before_line(s, "	// 🔴 段 6: 導線の外の入り方（確認部屋・無人のリグ）で着いた",
    "	XGearCCCfg::ApplySettings(TEXT(\"盤面へ着いた\"));   // 🔴 段 6: 保存した設定（感度・自由アングル）を当てる（自動のランは当てない = ログだけ）\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ ランチャー（自動のランは Ric の設定を読まない）
rel = os.path.join("tools", "xgear_ready.py")
p, crlf, s = load(rel)
s = rep(s, "                    help=\"ExecCmds へ追記する任意 CVar（例 'xgear.GuardianOneShot 0'。検証リグ用）\")\n",
        "                    help=\"ExecCmds へ追記する任意 CVar（例 'xgear.GuardianOneShot 0'。検証リグ用）\")\n"
        "    # 🔴 段 6（CORE CONQUEST の設定）: 自動のラン（--lookdev・無人スモーク）は Ric の保存した設定を読まない・書かない（-XGearNoSavedSettings）。\n"
        "    #   試しのランは --settings-file で別のファイルを読み書きする（-XGearSettingsFile=）。Ric が遊ぶ起動は前と同じ Saved/XGearSettings.txt。\n"
        "    ap.add_argument(\"--settings-file\", default=\"\",\n"
        "                    help=\"段 6: 設定の置き場を指定のファイルにする（試しのラン用。無ければ自動のランは Ric の設定を読まない）\")\n", rel)
s = rep(s, "            [ED, UPROJECT, a.map, \"-game\", *vis, \"-unattended\", \"-nosplash\", \"-log\",\n             f\"-ExecCmds={exec_cmds}\"],\n            timeout=a.lookdev_sec + 480, tag=\"lookdev\", step_no=\"6/6\")\n",
        "            [ED, UPROJECT, a.map, \"-game\", *vis, \"-unattended\", \"-nosplash\", \"-log\",\n"
        "             (f\"-XGearSettingsFile={a.settings_file}\" if a.settings_file else \"-XGearNoSavedSettings\"),\n"
        "             f\"-ExecCmds={exec_cmds}\"],\n            timeout=a.lookdev_sec + 480, tag=\"lookdev\", step_no=\"6/6\")\n", rel)
s = rep(s, "            [ED, UPROJECT, a.map, \"-game\", \"-nullrhi\", \"-unattended\", \"-nosplash\", \"-log\",\n             f\"-ExecCmds={exec_cmds}\"],\n",
        "            [ED, UPROJECT, a.map, \"-game\", \"-nullrhi\", \"-unattended\", \"-nosplash\", \"-log\",\n"
        "             (f\"-XGearSettingsFile={a.settings_file}\" if a.settings_file else \"-XGearNoSavedSettings\"),\n"
        "             f\"-ExecCmds={exec_cmds}\"],\n", rel)
s = rep(s, "        launch = [ED, UPROJECT, a.map, \"-game\", \"-windowed\", \"-ResX=1600\", \"-ResY=900\", \"-log\"]\n",
        "        launch = [ED, UPROJECT, a.map, \"-game\", \"-windowed\", \"-ResX=1600\", \"-ResY=900\", \"-log\"]\n"
        "        if a.settings_file:   # 🔴 段 6: 遊ぶ起動は Ric の設定（指定があればそのファイル）\n"
        "            launch.append(f\"-XGearSettingsFile={a.settings_file}\")\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join("tools", "xgear_perf.py")
p, crlf, s = load(rel)
s = rep(s, "               f\"-ResX={rx}\", f\"-ResY={ry}\", \"-unattended\", \"-nosplash\", \"-log\",\n               f\"-ExecCmds={cmds}\"]\n",
        "               f\"-ResX={rx}\", f\"-ResY={ry}\", \"-unattended\", \"-nosplash\", \"-log\",\n"
        "               \"-XGearNoSavedSettings\",   # 🔴 段 6: 自動のランは Ric の保存した設定を読まない\n"
        "               f\"-ExecCmds={cmds}\"]\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join("tools", "net", "xgear_net_run.py")
p, crlf, s = load(rel)
s = rep(s, "        cmd = [ED, UPROJECT, a.map, \"-server\", \"-nullrhi\", \"-unattended\", \"-nosplash\", \"-port=%d\" % a.port, \"-log=XGearNet_server.log\",\n",
        "        cmd = [ED, UPROJECT, a.map, \"-server\", \"-nullrhi\", \"-unattended\", \"-nosplash\", \"-port=%d\" % a.port, \"-log=XGearNet_server.log\",\n"
        "               \"-XGearNoSavedSettings\",   # 🔴 段 6: 自動のランは Ric の保存した設定を読まない\n", rel)
s = rep(s, "            cmd = [ED, UPROJECT, \"127.0.0.1:%d\" % a.port, \"-game\", *vis, \"-unattended\", \"-nosplash\", \"-log=XGearNet_client.log\"]\n",
        "            cmd = [ED, UPROJECT, \"127.0.0.1:%d\" % a.port, \"-game\", *vis, \"-unattended\", \"-nosplash\", \"-log=XGearNet_client.log\", \"-XGearNoSavedSettings\"]\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p103")
