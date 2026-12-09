# -*- coding: utf-8 -*-
# tune4 同じ種のずれの直し（t4f_j・t4f_j2 = xgear.CCTune 127 の種 1 が z_det_j と t=50 秒の行で違う・2 本で再現 = 作りの差）。
#   足した行は試合の値を変えない（数えるだけ・リグは口 0 で戻る）= /fp:fast の演算の並びの差を疑う（覚え書き fpfast-det-identity）。
#   直し = 前の関数の形を tune3 のまま残し、足す物は別の関数へ出す:
#     ① 規則のクラスに足した欄を、クラスの途中（TeamSt の直後）から末尾へ移す = 前からある欄の位置を tune3 に戻す
#     ② Begin の戻しの 2 行を消す（規則は世界ごとに作り直される = 初めの値と同じ働き = 監査 tune4_b 判-4 の読み）
#     ③ Tick から RigKill2Tick の行を抜き、出荷で消える囲いの中の RigCapTick の頭へ（Tick を tune3 の形に）
#     ④ TickSkills の頭の 1 行（印 On を毎刻み書く）を抜く（TickSkills を tune3 の形に）→ 印は器ができた時（BeginPlay・器の別のファイル）と撃破のたび（TeamKillCall）に書く
#     ⑤ TeamKillCall・RigKill2Tick に FORCENOINLINE（撃破の関数 Kill は呼び出し 1 つだけが tune3 との差）
import tp

# ① 欄をクラスの末尾へ
n = "XGearCCRules.h"
s = tp.load(n)
blk_start = s.index("\t// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破（サーバーだけ）。")
blk_end = s.index("\tvoid RigKill2Tick();   // 試しの口 xgear.CCRigKill2\n")
blk = s[blk_start:blk_end]
assert "int32 TeamKillN[2]" in blk and "RigLateTgt" in blk and "void " not in blk
s = s[:blk_start] + s[blk_end:]
tail = "\tfloat Now() const;\n};"
assert s.count(tail) == 1
s = s.replace(tail, "\tfloat Now() const;\n"
              "\t// 🔴 tune4: 足した欄はクラスの末尾に置く（前からある欄の位置を変えない = 同じ種の一致・/fp:fast の覚え書き）\n" + blk + "};")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
# ② Begin の戻し
s = tp.del_line(s, "for (int32 t = 0; t < 2; ++t) { TeamKillN[t] = 0; TeamKillLastT[t] = -1.e9f; TeamKillMaxN[t] = 0;")
s = tp.del_line(s, "RigKill2Step = 0;")   # Begin の 1 行（Rules.cpp に 1 つだけ = tp が確かめる）。当てた時の文は同じ意味の回りくどい形だった（2026-12-09 に読みやすく直した）
# ③ Tick から抜いて RigCapTick の頭へ
s = tp.del_line(s, "RigKill2Tick();    // tune4: 試しの口（出荷の版では何もしない）")
s = tp.rep(s, "void UXGearCCRules::RigCapTick(float Dt)\n{\n#if !UE_BUILD_SHIPPING\n",
           "void UXGearCCRules::RigCapTick(float Dt)\n{\n#if !UE_BUILD_SHIPPING\n"
           "\tRigKill2Tick();   // tune4: 試しの口 xgear.CCRigKill2（Tick には足さない = 同じ種の一致を守る。出荷の版では呼ばない）\n")
# ⑤ FORCENOINLINE
s = tp.rep(s, "\nvoid UXGearCCRules::RigKill2Tick()\n", "\nFORCENOINLINE void UXGearCCRules::RigKill2Tick()\n")
s = tp.rep(s, "\nvoid UXGearCCRules::TeamKillCall(AXGearCCPawn* From)\n", "\nFORCENOINLINE void UXGearCCRules::TeamKillCall(AXGearCCPawn* From)\n")
# ④ の後半: 撃破のたびに印を書き直す（サーバーの口が試合中に替わった時も、次の撃破から合う）
s = tp.rep(s, "\tif (XGearCCCfg::VoKillTeam() == 0) { return; }   // 前の形 = 知らせを配らない（手元が本人の数で鳴らす）\n\tif (AXGearCCTeamState* Ts = TeamSt[T].Get()) { Ts->ServerKillCall(From, N); }\n",
           "\tAXGearCCTeamState* Ts = TeamSt[T].Get();\n"
           "\tif (Ts) { Ts->ServerKillCallOn(XGearCCCfg::VoKillTeam() != 0); }   // 印 = 器ができた時（BeginPlay）と撃破のたび（TickSkills の毎刻みには足さない）\n"
           "\tif (XGearCCCfg::VoKillTeam() == 0) { return; }   // 前の形 = 知らせを配らない（手元が本人の数で鳴らす）\n"
           "\tif (Ts) { Ts->ServerKillCall(From, N); }\n")
tp.save(n, s)

# ④ TickSkills の頭の 1 行
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.del_line(s, "for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerKillCallOn(XGearCCCfg::VoKillTeam() != 0); } }")
tp.save(n, s)

# 器: BeginPlay で印の初めの値
n = "XGearCCTeamState.h"
s = tp.load(n)
s = tp.ins_after(s, "virtual bool IsNetRelevantFor(const AActor* RealViewer, const AActor* ViewTarget, const FVector& SrcLocation) const override;",
                 ["virtual void BeginPlay() override;   // 🔴 tune4: サーバー = チームの共有の印 KillCall.On の初めの値（規則の毎刻みには足さない）"])
tp.save(n, s)
n = "XGearCCTeamState.cpp"
s = tp.load(n)
s = tp.rep(s, "#include \"HAL/IConsoleManager.h\"\n", "#include \"HAL/IConsoleManager.h\"\n#include \"XGearCCCfg.h\"\n")
s = tp.rep(s, "void AXGearCCTeamState::GetLifetimeReplicatedProps(",
           "void AXGearCCTeamState::BeginPlay()\n"
           "{\n"
           "\tSuper::BeginPlay();\n"
           "\t// 🔴 tune4（docs/78 §5z-24）: チームの共有の印の初めの値 = サーバーの口 xgear.CCVoKillTeam。撃破のたびに規則（TeamKillCall）が読み直す\n"
           "\tif (HasAuthority()) { KillCall.On = (XGearCCCfg::VoKillTeam() != 0) ? 1 : 0; }\n"
           "}\n\n"
           "void AXGearCCTeamState::GetLifetimeReplicatedProps(")
tp.save(n, s)
tp.commit()
print("p4f OK")
