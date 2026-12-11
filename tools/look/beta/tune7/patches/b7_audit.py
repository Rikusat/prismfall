# -*- coding: utf-8 -*-
# tune7 段 B: 網の監査（tools/look/cc_final/net_audit_tune7.md）の「直してから」2 件の直し。
#   破 1（N-14）・破 2（N-10）= 試作の口を入れた親（リッスン）に人が繋いでいる時だけ、親の自機が別の式で動ける・分身が見分けられる。
#   直し: ① この世界に「手元でない PlayerController」が 1 つでも居れば、試作は掛けない（1 行の知らせ）② 口 xgear.CCProto をチートの口（ECVF_Cheat = 出荷の版の ini・コンソールで入れられない）に。
#   + 軽い 4: 透かしの材（xgear.CCHullHole）は倒れている間は外す（破片が透かしの材を写さない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, T + 'TEXT("CC Ric 2026-12-11 操作の試作: 1 = 入（無操作 = 牛歩・W = 加速・Ctrl = ブレーキ〔B は読まない〕・Space = 押している間ずっとブースト〔残量なし・滑る・壁で跳ね返る〕・Shift = 前と同じ）/ 0 = 既定 = 今の操作。人が乗る手元の自機だけ"));',
           T + 'TEXT("CC Ric 2026-12-11 操作の試作: 1 = 入（無操作 = 牛歩・W = 加速・Ctrl = ブレーキ〔B は読まない〕・Space = 押している間ずっとブースト〔残量なし・滑る・壁で跳ね返る〕・Shift = 前と同じ）/ 0 = 既定 = 今の操作。人が乗る手元の自機だけ・繋いできた人が居る時は効かない・出荷の版では入れられない"), ECVF_Cheat);   // 🔴 監査 tune7 破 1: チートの口')
s = tp.rep(s, T + T + "return !P->Move->bBotIn && P->IsLocallyControlled() && P->IsPlayerControlled();",
           T + T + "// 🔴 監査 tune7 破 1・破 2（N-14・N-10）: 繋いできた人（手元でない PlayerController）が 1 人でも居る世界では掛けない = 親だけ別の式で動かない・分身と本体の動きの差を人に配らない" + NL
           + T + T + "if (const UWorld* Wp = P->GetWorld())" + NL
           + T + T + "{" + NL
           + T + T + T + "for (FConstPlayerControllerIterator It = Wp->GetPlayerControllerIterator(); It; ++It)" + NL
           + T + T + T + "{" + NL
           + T + T + T + T + "const APlayerController* Pc = It->Get();" + NL
           + T + T + T + T + "if (Pc && !Pc->IsLocalController())" + NL
           + T + T + T + T + "{" + NL
           + T + T + T + T + T + "static bool bWarnedRemote = false;" + NL
           + T + T + T + T + T + 'if (!bWarnedRemote) { bWarnedRemote = true; UE_LOG(LogTemp, Error, TEXT("[CC-PROTO] 🔴 繋いできた人が居る（手元でない PlayerController）= 操作の試作は効かない（今の操作のまま）。試作は 1 人（bot との試合・確認部屋）の時だけ")); }' + NL
           + T + T + T + T + T + "return false;" + NL
           + T + T + T + T + "}" + NL
           + T + T + T + "}" + NL
           + T + T + "}" + NL
           + T + T + "return !P->Move->bBotIn && P->IsLocallyControlled() && P->IsPlayerControlled();")
s = tp.rep(s, "const bool bHole = (GXGearCCHullHole != 0 || bHoleFix) && !bShipBlack && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();",
           "const bool bHole = (GXGearCCHullHole != 0 || bHoleFix) && !bShipBlack && !bDead && Body && Body->GetStaticMesh() && IsLocallyControlled() && IsPlayerControlled();   // 🔴 監査 tune7 軽い 4: 倒れている間は外す（破片が透かしの材を写さない）")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b7 ok")
