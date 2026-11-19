# -*- coding: utf-8 -*-
"""段 4: 上りの通信量。実測（形 A・[CC-SKILLV] の接続の数）= 7.2 KB/s。docs/86 §8 の線 = 4 KB/s・越えたときの決まり = 「前と同じ入力は差分にする」。
   直し: 入力の包み FXGearCCNetInputPack（自前の NetSerialize）
     ・数 5 ビット（17 以上は退ける）・最初の番号（詰めた整数）・番号が続き番なら 1 ビットだけ
     ・入力ごと: 「前の入力と同じ」1 ビット。違うときだけ 前後 8・舵 8・ビット 8 + Bits2（在るときだけ）+ 狙う向き（照準へ舵のビットが立っているときだけ）
       + 撃つ向き（射撃かスキルのビットが立っているときだけ）
     ・省いた欄は、サーバーの刻みが読まない欄（照準へ舵が切なら狙う向きは使わない・撃つ向きは射撃とスキルのときだけ使う）
   口の名前（ServerMove）と確かめ（16 まで・番号は増える方だけ）は前と同じ。"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCNet.h"), [
    ("// 🔴 段 4: 持ち主だけに配るスキルの計器",
     "// 🔴 段 4: 入力の包み（上りの通信量 = docs/86 §8 の線 4 KB/s。実測 7.2 KB/s → 差分の形）。自前の NetSerialize = XGearCCPawn.cpp\n"
     "USTRUCT()\n"
     "struct FXGearCCNetInputPack\n"
     "{\n"
     "	GENERATED_BODY()\n"
     "	TArray<FXGearCCNetInput> Ins;   // 番号の若い順（前の包みの分 + 新しい分）\n"
     "	bool bOver = false;             // 受けた数が 16 を越えていた（退ける）\n"
     "	bool NetSerialize(FArchive& Ar, class UPackageMap* Map, bool& bOutSuccess);\n"
     "};\n"
     "template<> struct TStructOpsTypeTraits<FXGearCCNetInputPack> : public TStructOpsTypeTraitsBase2<FXGearCCNetInputPack>\n"
     "{\n"
     "	enum { WithNetSerializer = true };\n"
     "};\n"
     "\n"
     "// 🔴 段 4: 持ち主だけに配るスキルの計器"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	UFUNCTION(Server, Unreliable) void ServerMove(const TArray<FXGearCCNetInput>& Ins);", "	UFUNCTION(Server, Unreliable) void ServerMove(const FXGearCCNetInputPack& Pack);"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("void AXGearCCPawn::ServerMove_Implementation(const TArray<FXGearCCNetInput>& Ins)\n{\n",
     "// 🔴 段 4: 入力の包みの差分の形（docs/86 §8）。省く欄 = サーバーの刻みが読まない欄だけ\n"
     "namespace\n"
     "{\n"
     "	bool CCNeedAim(const FXGearCCNetInput& I) { return (I.Bits & 8) != 0; }   // 照準へ舵\n"
     "	bool CCNeedDir(const FXGearCCNetInput& I) { return (I.Bits & (16 | 32 | 64 | 128)) != 0 || (I.Bits2 & 1) != 0; }   // 射撃・スキル\n"
     "	bool CCSameForNet(const FXGearCCNetInput& A, const FXGearCCNetInput& B)\n"
     "	{\n"
     "		if (A.Throttle != B.Throttle || A.Steer != B.Steer || A.Bits != B.Bits || A.Bits2 != B.Bits2) { return false; }\n"
     "		if (CCNeedAim(A) && (A.AimYaw != B.AimYaw || A.AimFull != B.AimFull)) { return false; }\n"
     "		if (CCNeedDir(A) && (A.FireYaw != B.FireYaw || A.FirePitch != B.FirePitch)) { return false; }\n"
     "		return true;\n"
     "	}\n"
     "}\n"
     "\n"
     "bool FXGearCCNetInputPack::NetSerialize(FArchive& Ar, UPackageMap* Map, bool& bOutSuccess)\n"
     "{\n"
     "	bOutSuccess = true;\n"
     "	auto Bit = [&Ar](bool& b) { uint8 v = b ? 1 : 0; Ar.SerializeBits(&v, 1); b = (v & 1) != 0; };\n"
     "	uint8 N = uint8(FMath::Min(Ins.Num(), 31));\n"
     "	Ar.SerializeBits(&N, 5);\n"
     "	if (Ar.IsLoading()) { N &= 31; bOver = N > 16; Ins.Reset(); Ins.SetNum(N); }\n"
     "	if (N == 0) { return true; }\n"
     "	uint32 First = Ar.IsSaving() ? Ins[0].Seq : 0;\n"
     "	Ar.SerializeIntPacked(First);\n"
     "	bool bConsec = true;\n"
     "	if (Ar.IsSaving()) { for (int32 i = 0; i < N; ++i) { if (Ins[i].Seq != First + uint32(i)) { bConsec = false; } } }\n"
     "	Bit(bConsec);\n"
     "	for (int32 i = 0; i < N; ++i)\n"
     "	{\n"
     "		FXGearCCNetInput& I = Ins[i];\n"
     "		if (bConsec) { if (Ar.IsLoading()) { I.Seq = First + uint32(i); } }\n"
     "		else { Ar.SerializeIntPacked(I.Seq); }\n"
     "		if (i > 0)\n"
     "		{\n"
     "			bool bSame = Ar.IsSaving() ? CCSameForNet(I, Ins[i - 1]) : false;\n"
     "			Bit(bSame);\n"
     "			if (bSame)\n"
     "			{\n"
     "				if (Ar.IsLoading()) { const uint32 S = I.Seq; I = Ins[i - 1]; I.Seq = S; }\n"
     "				continue;\n"
     "			}\n"
     "		}\n"
     "		Ar << I.Throttle; Ar << I.Steer; Ar << I.Bits;\n"
     "		bool bB2 = I.Bits2 != 0;\n"
     "		Bit(bB2);\n"
     "		if (bB2) { Ar << I.Bits2; } else if (Ar.IsLoading()) { I.Bits2 = 0; }\n"
     "		if (CCNeedAim(I)) { Ar << I.AimYaw; Ar << I.AimFull; } else if (Ar.IsLoading()) { I.AimYaw = 0; I.AimFull = 0; }\n"
     "		if (CCNeedDir(I)) { Ar << I.FireYaw; Ar << I.FirePitch; } else if (Ar.IsLoading()) { I.FireYaw = 0; I.FirePitch = 0; }\n"
     "	}\n"
     "	return !Ar.IsError();\n"
     "}\n"
     "\n"
     "void AXGearCCPawn::ServerMove_Implementation(const FXGearCCNetInputPack& InPack)\n{\n"
     "	const TArray<FXGearCCNetInput>& Ins = InPack.Ins;\n"),
    ("	if (Ins.Num() > 16) { ++NetOver16; return; }", "	if (Ins.Num() > 16 || InPack.bOver) { ++NetOver16; return; }"),
    ("			ServerMove(Pack);\n", "			FXGearCCNetInputPack Wire;\n			Wire.Ins = Pack;\n			ServerMove(Wire);\n"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "差分の形" not in r["checks"]:
        r["checks"] += " ｜ 包みは差分の形（FXGearCCNetInputPack: 数 5 ビット = 17 以上は退ける・「前と同じ」1 ビット・省くのはサーバーの刻みが読まない欄だけ）"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok p50")
