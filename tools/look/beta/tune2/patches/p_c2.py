# -*- coding: utf-8 -*-
# tune2 ビルド C2: 置けない Q の合図の直し（証人 fa_w1 で、予測が始まる前の押しにも合図が出た）+ 合図の行に理由の欄
#   ・自機を手元で刻んでいない間（予測を始める前の待ち = 他機と同じ扱い）は、確かめを始めない
#   ・合図と押しの行に、その時の運動の欄（地上・動ける・再使用の残り・落とし口・橋の倒れる先）を出す = 証人が理由を名指す
import tp

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "else if (k == 0 && Me->RoleIdx == 2 && bT32s && GsTune && (GsTune->TuneBits() & 128) != 0 && XGearCCCfg::HudDenyFx() != 0)\n",
           "else if (k == 0 && Me->RoleIdx == 2 && bT32s && GsTune && (GsTune->TuneBits() & 128) != 0 && XGearCCCfg::HudDenyFx() != 0 && Me->Move->NetMode != UXGearCCMovement::ECCNetMode::ClientProxy)\n")
s = tp.rep(s, "\t\t\t\tif (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 置けない Q の合図（%s）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d\"), bLocal ? TEXT(\"手元の運動が受けなかった = 落とし口の上・橋の倒れる先・宙\") : TEXT(\"サーバーの規則が退けた\"), PanQPress, PanDenyLocal, PanDenySrv, PanOk); }\n",
           "\t\t\t\tif (PanCueLogged < 60)\n"
           "\t\t\t\t{\n"
           "\t\t\t\t\t++PanCueLogged;\n"
           "\t\t\t\t\tconst FVector Lq = Me->GetActorLocation();\n"
           "\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 置けない Q の合図（%s）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d ｜ 今の欄: 地上 %d（飛行 %d・降下 %d）・動けない %d・麻痺 %d・封印 %d・再使用の残り %.2f 秒・落とし口 %d・橋の倒れる先 %d ｜ 押してから %.2f 秒\"),\n"
           "\t\t\t\t\t       bLocal ? TEXT(\"手元の運動が受けなかった\") : TEXT(\"サーバーの規則が退けた\"), PanQPress, PanDenyLocal, PanDenySrv, PanOk,\n"
           "\t\t\t\t\t       (!Me->Move->bFlying && !Me->Move->bDropping) ? 1 : 0, Me->Move->bFlying ? 1 : 0, Me->Move->bDropping ? 1 : 0, Me->Move->bFrozen ? 1 : 0, Me->Move->bStun ? 1 : 0, Me->Move->bSilence ? 1 : 0, Me->Move->PanCdT,\n"
           "\t\t\t\t\t       XGearCCExt::HatchAt(FVector2D(Lq.X / 100.f, -Lq.Y / 100.f), 0.f), XGearCCExt::InBridgeFall(FVector2D(Lq.X, Lq.Y), 300.f) ? 1 : 0, Now - (PanChkAt - 0.06f));\n"
           "\t\t\t\t}\n")
tp.save(n, s)
tp.commit()
print("p_c2 OK")
