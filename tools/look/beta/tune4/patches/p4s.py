# -*- coding: utf-8 -*-
# 監査 j（tools/look/cc_final/net_audit_tune4_j.md）の直し。1 回だけ当てる台本（🔴 最初に p4r.py の名前で書いて前の回の台本を上書きした = git から戻し、この名前へ移した）
#   L-j3（網の外・前から・推し = Ric が試合の後に聴く前に直す）: 世界が替わると世界の時計は 0 から = 音の本体の静的な時刻が前の世界の値のまま残った
#         再現（直す前・t4_3c・台本 scripts/role_Lj3.txt・ラン C:/xgear_tools/tune4/role_Lj3pre）= 世界 2 の被弾の音 0 回（同じ原因で鳴らさなかった被弾 10 回 = 前の世界の
#         近い奥の手の時刻）・1 回目の F で下げた音が 12 秒後の 2 回目の F まで戻らなかった（下げた数 3 = 前の世界の窓の終わりまで下げたまま）・各音の最初の 1 発が × 0.6
#         → SetSink で消す（大事な音の下げの窓・近い奥の手・放電の尾・音ごとの最後の時刻）+ 消す前の値を証人の行 + 下げた・戻した時の行 / 世界の出来事の 30 秒の行の時刻も消す
#   L-j1（任意のコード）: F の秒の物差しを表の値とサーバーの数の口（xgear.CC5tP MirageSec=）の短い方へ（手元の口では短くしかできない = N-10 の向き）
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, rep, ins_after, sub_line

n = "XGearCCSound.cpp"
s = load(n)
s = ins_after(s, "GSndShotLastT = -99.0; GSndBurstN = 0; GSndBurstRole = -1;", [
    "// 🔴 tune4 監査 j L-j3: 世界の時計は世界ごとに 0 から = 前の世界の時刻を持ち越さない（大事な音の下げの窓・近い奥の手〔同じ原因の被弾〕・放電の尾・音ごとの最後の時刻）。消す前の値 = 証人の行",
    "if (GDuckUntil > -0.5 || GLastNearUlt > -98.0 || GTailStartT > -98.0)",
    "{",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SOUND] 世界の始めに前の世界の時刻を消した: 下げの窓の終わり %.1f・近い奥の手 %.1f・放電の尾 %.1f\"), GDuckUntil, GLastNearUlt, GTailStartT);",
    "}",
    "GDuckUntil = -1.0; GLastNearUlt = -99.0; GTailStartT = -99.0;",
    "for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; }",
])
s = sub_line(s, "++GDucks;", "++GDucks;",
             "++GDucks; if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SOUND-EV] t=%.3f 大事な音（%s）でほか全部を下げた（窓の終わり %.2f）\"), Now, T.Name, GDuckUntil); }   // 監査 j L-j3 の証人")
s = sub_line(s, "if (S->bDuckPushed && Now >= GDuckUntil && S->DuckMix) { UGameplayStatics::PopSoundMixModifier(W, S->DuckMix); S->bDuckPushed = false; }",
             "S->bDuckPushed = false; }",
             "S->bDuckPushed = false; if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SOUND-EV] t=%.3f 下げを戻した（窓の終わり %.2f）\"), Now, GDuckUntil); } }")
save(n, s)

n = "XGearCCSoundWorld.cpp"
s = load(n)
s = sub_line(s, "GMirageCool = -99.0; GLastNow = -1.0; bGFirst = true;", "bGFirst = true;",
             "bGFirst = true; GWorldLogT = -99.0;   // 監査 j L-j3: 30 秒の行の時刻も世界ごとに")
save(n, s)

n = "XGearCCSoundRole.cpp"
s = load(n)
s = rep(s, "if (bCloak && !bMe && Pr.CloakKind == 1 && Now - Pr.CloakT >= double(XGearCC::Alt::MirageSec) + 0.3)\n",
        "const double MirS = (bCloak && !bMe && Pr.CloakKind == 1) ? FMath::Min(double(XGearCC::Alt::MirageSec), double(XGearCCCfg::AltP(TEXT(\"MirageSec\"), XGearCC::Alt::MirageSec))) : 0.0;   // 監査 j L-j1: サーバーの数の口で F を短くした時も合わせる（手元の口では短くしかできない）\n"
        + "\t\tif (bCloak && !bMe && Pr.CloakKind == 1 && Now - Pr.CloakT >= MirS + 0.3)\n")
s = rep(s, "F の %.1f 秒 + 0.3 を過ぎても透明が続いた）\"), Now, *P->GetName(), Now - Pr.CloakT, XGearCC::Alt::MirageSec);",
        "F の %.1f 秒 + 0.3 を過ぎても透明が続いた）\"), Now, *P->GetName(), Now - Pr.CloakT, MirS);")
save(n, s)
commit()
