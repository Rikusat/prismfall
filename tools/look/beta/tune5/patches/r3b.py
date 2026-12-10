# -*- coding: utf-8 -*-
# docs/78 §5z-29: 網の監査 f1（tools/look/cc_final/net_audit_tune5_f1.md = 破り 0・直してから 0・軽い 6・判断できない 2）の軽い物の直し。
#   L-f3 = 番号を振った証人の行 [CC-DET]（試合の始め・後から入った機体）/ L-f4 = 衛星攻撃の対象ごとの発数の鍵も DetSerial へ（振っていない機体は通し番号のまま）
#   L-f5 = 上限の間に t.MaxFPS が変えられていたら戻さない / L-f6 = 台帳の行の陰性対照 _T42・導線のゲートの行は「試合へ入った回数 = 試合へ戻した回数」
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL = tp.NL
r = tp.load("XGearCCRules.cpp")
r = tp.ins_before(r, "[CC-RULE] 試合を始める ｜ 機体 %d", [
    "{",
    "	// 🔴 C-381（網の監査 f1 L-f3）: 番号を振った証人（番号=名前/名札/チーム/役）= 同じプロセスの 2 試合目でも同じ並びかを見る",
    "	FString Dl;",
    "	for (const FHome& Hd : Homes) { if (const AXGearCCPawn* Hp = Hd.P.Get()) { Dl += FString::Printf(TEXT(\" %d=%s/%s/%s/%d\"), Hp->DetSerial, *Hp->GetName(), *Hp->NameTag, Hp->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"), int32(Hp->RoleIdx)); } }",
    "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DET] 試合の始めの番号（%d 機）:%s\"), Homes.Num(), *Dl);",
    "}",
])
r = tp.ins_before(r, "[CC-RULE] t=%.2f 後から入った機体を載せた %s", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-DET] 後から入った機体の番号: %d=%s/%s\"), P->DetSerial, *P->GetName(), *P->NameTag);",
])
tp.save("XGearCCRules.cpp", r)

s = tp.load("XGearCCSkills.cpp")
s = tp.rep(s, "int32& Cn = B.PerTarget.FindOrAdd(T->GetUniqueID());",
           "int32& Cn = B.PerTarget.FindOrAdd((GXGearCCDetSerial != 0 && T->DetSerial != 0) ? uint32(T->DetSerial) : T->GetUniqueID());   // 🔴 C-381（監査 f1 L-f4）: 鍵も試合の番号（通し番号は GC の後で使い回される）")
tp.save("XGearCCSkills.cpp", s)

c = tp.load("XGearCCFlow.cpp")
a = ("		Cv->SetWithCurrentPriority(GMenuFpsPrev);" + NL +
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] fps の上限: 戻した %.0f（%s へ = 試合の中・導線の外は上限を付けない）→ 効いている t.MaxFPS %.0f\"), GMenuFpsPrev, StageName(GStage), Cv->GetFloat());")
b = ("		// 🔴 網の監査 f1 L-f5: 上限の間に t.MaxFPS が変えられていたら（コンソールなど）、その値を潰さない" + NL +
     "		if (FMath::Abs(Cv->GetFloat() - GMenuFpsSet) < 0.01f)" + NL +
     "		{" + NL +
     "			Cv->SetWithCurrentPriority(GMenuFpsPrev);" + NL +
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] fps の上限: 戻した %.0f（%s へ = 試合の中・導線の外は上限を付けない）→ 効いている t.MaxFPS %.0f\"), GMenuFpsPrev, StageName(GStage), Cv->GetFloat());" + NL +
     "		}" + NL +
     "		else { UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] fps の上限: 外した（%s へ・上限の間に t.MaxFPS が %.0f へ変えられていた = 触らない）\"), StageName(GStage), Cv->GetFloat()); }")
c = tp.rep(c, a, b)
tp.save("XGearCCFlow.cpp", c)

base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
# 網の道具の陰性対照
P1 = os.path.join(base, "net", "xgear_net_audit.py")
t1 = io.open(P1, encoding="utf-8", newline="").read()
cr1 = "\r\n" in t1
t1 = t1.replace("\r\n", "\n")
L1 = t1.split(chr(10))
hit = [i for i, l in enumerate(L1) if "_T21(AXGearCCPawn* P) { P->HitFrom.Serial = 0; }" in l]
assert len(hit) == 1, len(hit)
L1.insert(hit[0] + 1, L1[hit[0]].replace("_T21", "_T42").replace("P->HitFrom.Serial = 0;", "P->DetSerial = 7;").split("#")[0].rstrip() + "   # 🔴 C-381（監査 f1 L-f6）: 同じ種の番号を手元のファイルが書く")
t1 = chr(10).join(L1)
# 導線のゲートの行
P2 = os.path.join(base, "net", "xgear_flow_check.py")
t2 = io.open(P2, encoding="utf-8", newline="").read()
cr2 = "\r\n" in t2
t2 = t2.replace("\r\n", "\n")
a2 = "        fok = bool(fon) and bool(fof) and all(m.group(1) == m.group(4) for m in fon) and all(m.group(1) == m.group(2) for m in fof) and all(m.group(1) == fon[0].group(3) for m in fof)\n"
assert t2.count(a2) == 1
b2 = ("        # 監査 f1 L-f6: 試合へ入った回数（ロール選択 → 試合）= 「試合 へ」戻した回数（1 回でも戻し損ねたら落ちる）\n"
      "        n_in = len([l for l in lines if \"[CC-FLOW] ロール選択 → 試合\" in l])\n"
      "        n_back = len([l for l in lines if re.search(r\"\[CC-FLOW\] fps の上限: 戻した \d+（試合 へ\", l)])\n"
      + a2.rstrip("\n") + " and n_in >= 1 and n_in == n_back\n")
t2 = t2.replace(a2, b2)
a3 = '("付けた %d 回（%s）・戻した %d 回（効いている t.MaxFPS %s）" % (len(fon), fon[0].group(1), len(fof), fof[0].group(2)))'
assert t2.count(a3) == 1
t2 = t2.replace(a3, '("付けた %d 回（%s）・戻した %d 回（効いている t.MaxFPS %s）・試合へ入った %d 回 = 試合へ戻した %d 回" % (len(fon), fon[0].group(1), len(fof), fof[0].group(2), n_in, n_back))')
tp.commit()
io.open(P1, "w", encoding="utf-8", newline="").write(t1.replace("\n", "\r\n") if cr1 else t1)
io.open(P2, "w", encoding="utf-8", newline="").write(t2.replace("\n", "\r\n") if cr2 else t2)
print("tools patched")
