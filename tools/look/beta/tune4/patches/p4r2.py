# -*- coding: utf-8 -*-
# tune4 リグの直し: 1 回目は「倒した 0 機」だった（試合の 8 秒 = 敵が守られている）= 害せる敵（CanHarm）が要る数そろうまで待つ
import tp
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\tconst int32 Want = (RigKill2Step == 0) ? 2 : 1;\n\t++RigKill2Step;\n", "\tconst int32 Want = (RigKill2Step == 0) ? 2 : 1;\n")
s = tp.rep(s, "if (P->Team != H->Team && !P->bDead && P->MaxHP > 0.f) { Fo.Add(P); } } }\n\tconst FVector Hp = H->GetActorLocation();\n",
              "if (P->Team != H->Team && !P->bDead && !P->bIsDecoy && P->MaxHP > 0.f && CanHarm(H, P)) { Fo.Add(P); } } }\n"
              "\tif (Fo.Num() < Want) { return; }   // 害せる敵がそろうまで待つ\n"
              "\t++RigKill2Step;\n"
              "\tconst FVector Hp = H->GetActorLocation();\n")
s = tp.rep(s, "\tif (T < Sec + (RigKill2Step == 1 ? 1.5f : 0.f)) { return; }\n", "\tstatic float T1 = 0.f;\n\tif (T < ((RigKill2Step == 1) ? T1 + 1.5f : Sec)) { return; }\n")
s = tp.rep(s, "\tint32 Done = 0;\n\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n", "\tif (RigKill2Step == 1) { T1 = T; }\n\tint32 Done = 0;\n\tfor (int32 i = 0; i < Want && i < Fo.Num(); ++i)\n")
s = tp.rep(s, "\tif (!H) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-RIG] t=%.2f xgear.CCRigKill2: 人の機体が無い\"), T); return; }\n", "\tif (!H) { return; }\n")
tp.save(n, s)
tp.commit()
print("p4r2 OK")
