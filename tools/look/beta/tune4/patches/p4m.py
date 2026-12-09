# -*- coding: utf-8 -*-
# tune4 の 2 つ目の追記: 網の監査 g の N-13 の陰性対照のための撮るリグの口 `popdecoy`（出荷の版に無い）= 一番近い敵の分身を自機の名義で割る（規則の道 = ApplyDamage → PopDecoy の見通しの門）
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, ins_after  # noqa: E402

n = "XGearCCGameMode.cpp"
s = load(n)
s = ins_after(s, 'else if (What == TEXT("killfoe")) { if (Rules && Foe && !Foe->bDead) { Rules->ApplyDamage(Foe, 99999.f, Me, TEXT("リグ")); } }', [
    "#if !UE_BUILD_SHIPPING",
    'else if (What == TEXT("popdecoy"))',
    "{",
    "\t// 🔴 tune4 の 2 つ目の追記（網の監査 g の N-13 の陰性対照）: 一番近い敵の分身を自機の名義で割る（規則の道 = ApplyDamage → PopDecoy の見通しの門 = 壁の向こうなら見送る）",
    "\tAXGearCCPawn* Best = nullptr; float Bd = 1e12f;",
    "\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { AXGearCCPawn* D = *It; if (D && D->bIsDecoy && !D->bDead && !D->IsActorBeingDestroyed() && D->Team != Me->Team) { const float Dd = float(FVector::DistSquared(D->GetActorLocation(), Me->GetActorLocation())); if (Dd < Bd) { Bd = Dd; Best = D; } } }",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ popdecoy: %s（%.1f m）\"), Best ? *Best->GetName() : TEXT(\"分身が無い\"), Best ? FMath::Sqrt(Bd) / 100.f : -1.f);",
    "\tif (Rules && Best) { Rules->ApplyDamage(Best, 50.f, Me, TEXT(\"リグ\")); }",
    "}",
    "#endif",
], rel=-1)
save(n, s)
commit()
