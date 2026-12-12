# -*- coding: utf-8 -*-
# tune8 3 回目: 監査の続き 2 の軽い指摘の直し（どれも出荷の版に無い記録か、説明の文）。
#   1. 証人を固める = 台本の機体が区画の円へ押し戻されたフレームごとに、速度と位置の倍精度のビットを 16 進で出す（[CC-SCRIPT-ZBITS]）。
#      [CC-SCRIPT] の行の桁（0.001 cm・0.0001 m/s）では写らない違い（法線の速さの 1e-7 の桁）を、ビットで比べられるようにする。
#   2. 世界を開き直した時（時計が 0 へ戻った時）に、記録の間引きの控えを初めの値へ。
#   4. xgear.CCProtoAssist の説明の「−1 = 組 = 15」→ 組 0〜5 は 15・組 6〜8 は 7。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCGameMode.cpp")
a = (T * 2 + "if (Sz && Sz->Move && Sz->Move->ZoneHits != ZoneSeen && GetWorld()->GetTimeSeconds() - ZoneLogAt >= 1.0)" + NL)
assert s.count(a) == 1, s.count(a)
b = (T * 2 + "// 🔴 監査の続き 2: 世界を開き直すと時計が 0 へ戻る = 控えを初めの値へ。押し戻されたフレームごとに、速度と位置のビットを出す（外したビルドと同じ刻みどうしで比べる）" + NL
     + T * 2 + "static int32 ZoneBitSeen = 0;" + NL
     + T * 2 + "if (GetWorld()->GetTimeSeconds() < ZoneLogAt) { ZoneSeen = 0; ZoneBitSeen = 0; ZoneLogAt = -10.0; }" + NL
     + T * 2 + "if (Sz && Sz->Move && Sz->Move->ZoneHits != ZoneBitSeen)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "ZoneBitSeen = Sz->Move->ZoneHits;" + NL
     + T * 3 + "const FVector Vz = Sz->Move->Velocity; const FVector Pz = Sz->GetActorLocation();" + NL
     + T * 3 + "const double Dz[4] = { (double)Vz.X, (double)Vz.Y, (double)Pz.X, (double)Pz.Y }; uint64 Hz[4]; FMemory::Memcpy(Hz, Dz, sizeof(Hz));" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-ZBITS] step=%lld hits=%d bits=%016llx %016llx %016llx %016llx\"), Sz->Move->SimSteps, ZoneBitSeen, Hz[0], Hz[1], Hz[2], Hz[3]);" + NL
     + T * 2 + "}" + NL)
s = s.replace(a, b + a)
tp.save("XGearCCGameMode.cpp", s)

s = tp.load("XGearCCPawn.cpp")
a = "CC 試作: 補助のビット（−1 = 組 = 15）"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "CC 試作: 補助のビット（−1 = 組の値 = 組 0〜5 は 15・組 6〜8 は 7）")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r8 ok")
