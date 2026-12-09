# -*- coding: utf-8 -*-
# tune4 段 1 の軽さ: HUD がチームの器を毎フレーム アクタの一覧から探していた → 前に見た器がまだ自分のチームの物なら、それを使う（探すのは器が替わった時だけ）
import tp
n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "AXGearCCTeamState* Kts = (XGearCCCfg::VoKillTeam() != 0) ? AXGearCCTeamState::Get(GetWorld(), Me->Team) : nullptr;",
           "AXGearCCTeamState* Kts = (XGearCCCfg::VoKillTeam() == 0) ? nullptr : ((SndKcTs.IsValid() && int32(SndKcTs->Team) == Me->Team) ? SndKcTs.Get() : AXGearCCTeamState::Get(GetWorld(), Me->Team));")
tp.save(n, s)
tp.commit()
print("p4b OK")
