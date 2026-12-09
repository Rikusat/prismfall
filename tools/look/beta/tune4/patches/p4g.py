# -*- coding: utf-8 -*-
# tune4 同じ種のずれの本当の直し（実験 x1〜x5 で名指した）:
#   原因 = 器のヘッダに足した USTRUCT（FXGearCCKillCall）。USTRUCT は UE のオブジェクトとして起動時に登録される = 後のオブジェクトの通し番号（GetUniqueID）が 1 つずつずれる。
#          試合の計算に通し番号の余りを使う所がある（XGearCCSkills.cpp:776 の `GetUniqueID() % 97`・:1171 の `% 7`）= 番号がずれると試合が変わる。
#          実験 x5 = tune3 のコード + 使わない USTRUCT の定義だけ → 同じ種が同じ所（t=50 秒・機体 0 の HP 508.13 → 464.15）でずれた。x4（USTRUCT なし）は一致。
#   直し = 知らせを USTRUCT にせず、器の平たい欄 4 つにする（UPROPERTY = FProperty は UE のオブジェクトではない = 通し番号を増やさない）。
#          KillCallSeq・KillCallN・KillCallKiller・KillCallOn（同じアクタの同じ回りの配りに載る = 手元は 4 つを同じコマで読む）。
import tp

n = "XGearCCTeamState.h"
s = tp.load(n)
i = s.index("/** 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方だけ）。")
j = s.index("UCLASS()\nclass AXGearCCTeamState : public AInfo")
assert "struct FXGearCCKillCall" in s[i:j]
s = s[:i] + s[j:]
s = tp.rep(s, "\tUPROPERTY(Replicated) FXGearCCKillCall KillCall;        // 🔴 tune4: チームの連続の撃破の知らせ（味方の全員が型を鳴らす・敵のクライアントにはアクタごと届かない）\n",
    "\t// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方の全員が型を鳴らす・敵のクライアントにはアクタごと届かない）。\n"
    "\t//    🔴 USTRUCT にしない = 型を 1 つ足すと UE のオブジェクトの通し番号がずれ、同じ種の試合が変わる（試合の計算に GetUniqueID() の余りを使う所がある = tune4 の実験 x5）\n"
    "\tUPROPERTY(Replicated) uint8 KillCallSeq = 0;                     // 通し番号（撃破のたびに +1・1〜255 を回る・0 = まだ無い）\n"
    "\tUPROPERTY(Replicated) uint8 KillCallN = 0;                       // チームの連続の数（1〜）\n"
    "\tUPROPERTY(Replicated) TObjectPtr<AXGearCCPawn> KillCallKiller;   // 撃破した味方の機体\n"
    "\tUPROPERTY(Replicated) uint8 KillCallOn = 0;                      // サーバーがチームの共有で配っている印（xgear.CCVoKillTeam 1）= 手元はこの印に従う\n")
s = tp.rep(s, "チームの共有の印 KillCall.On の初めの値", "チームの共有の印 KillCallOn の初めの値")
tp.save(n, s)

n = "XGearCCTeamState.cpp"
s = tp.load(n)
s = tp.rep(s, "if (HasAuthority()) { KillCall.On = (XGearCCCfg::VoKillTeam() != 0) ? 1 : 0; }", "if (HasAuthority()) { KillCallOn = (XGearCCCfg::VoKillTeam() != 0) ? 1 : 0; }")
s = tp.rep(s, "\tDOREPLIFETIME(AXGearCCTeamState, KillCall);\n",
           "\tDOREPLIFETIME(AXGearCCTeamState, KillCallSeq);\n\tDOREPLIFETIME(AXGearCCTeamState, KillCallN);\n\tDOREPLIFETIME(AXGearCCTeamState, KillCallKiller);\n\tDOREPLIFETIME(AXGearCCTeamState, KillCallOn);\n")
s = tp.rep(s, "\tKillCall.Seq = uint8(KillCall.Seq + 1); if (KillCall.Seq == 0) { KillCall.Seq = 1; }   // 0 = まだ無い\n",
           "\tKillCallSeq = uint8(KillCallSeq + 1); if (KillCallSeq == 0) { KillCallSeq = 1; }   // 0 = まだ無い\n")
s = tp.rep(s, "\tKillCall.N = uint8(FMath::Clamp(N, 1, 255));\n", "\tKillCallN = uint8(FMath::Clamp(N, 1, 255));\n")
s = tp.rep(s, "\tKillCall.Killer = Killer;\n", "\tKillCallKiller = Killer;\n")
s = tp.rep(s, "if (KillCall.On != V) { KillCall.On = V; ForceNetUpdate(); }", "if (KillCallOn != V) { KillCallOn = V; ForceNetUpdate(); }")
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "KillCall.On", "KillCallOn", cnt=3)
s = tp.rep(s, "KillCall.Seq", "KillCallSeq", cnt=6)
s = tp.rep(s, "KillCall.Killer", "KillCallKiller", cnt=2)
s = tp.rep(s, "KillCall.N", "KillCallN", cnt=1)
assert "KillCall." not in s
tp.save(n, s)
tp.commit()
print("p4g OK")
