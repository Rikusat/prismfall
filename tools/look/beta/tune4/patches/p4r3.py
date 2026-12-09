# -*- coding: utf-8 -*-
# tune4 リグの直し 2: 人の機体は動かない = 自陣の安全地帯の中 = CanHarm が偽で 1 機も倒せなかった。
#   リグは撃破の道（Kill = 成績・チームの数・知らせ）を直に通し、当たった知らせ（ClientHit の bKill）を主射撃と同じに送る。
import tp
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "!P->bIsDecoy && P->MaxHP > 0.f && CanHarm(H, P)) { Fo.Add(P); } } }\n\tif (Fo.Num() < Want) { return; }   // 害せる敵がそろうまで待つ\n",
              "!P->bIsDecoy && P->MaxHP > 0.f) { Fo.Add(P); } } }\n\tif (Fo.Num() < Want) { return; }   // 生きている敵がそろうまで待つ\n")
s = tp.rep(s, "\t\tconst float Dm = ApplyDamage(Fo[i], 100000.f, H, TEXT(\"リグ\"));\n\t\tH->ClientHit(Fo[i], Dm, Fo[i]->bDead);\n",
              "\t\tKill(Fo[i], H, TEXT(\"リグ\"));\n\t\tH->ClientHit(Fo[i], 1.f, Fo[i]->bDead);\n")
tp.save(n, s)
tp.commit()
print("p4r3 OK")
