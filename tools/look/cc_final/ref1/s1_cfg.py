# ④-1 の 1 段目: GameMode の cvar と調整値のアクセサを XGearCCCfg（名前空間）へ移す。
#   本体は元のファイルから行を切って貼る（打ち直さない）。GameMode には同じ名前の転送の 1 行を残す。
import sys
from common import rd, wr, find_line, func_range

GM = "XGearCCGameMode.cpp"
text = rd(GM)
if "XGearCCCfg::" in text:
    raise SystemExit("🔴 もう移してある")
lines = text.split("\n")

CVARS = ["Blue", "MobK", "VMax", "Acc", "Omega0", "IdleFwd", "GlowMul", "HeadMul",
         "Ride", "Hand", "Aim", "AimSensStep", "AimSens", "FreeLookSens", "AimTau", "BoostInf", "RigBoost",
         "FreeLookToggle", "FreeLookReturn", "FreeLookNums", "FreeLookYaw", "FreeLookTau"]

# (GameMode の定義の頭, Cfg での型と名前と引数, 転送の行)
FUNCS = [
    ("bool AXGearCCGameMode::IdleFwdOn()", "bool AXGearCCGameMode::IdleFwdOn() { return XGearCCCfg::IdleFwdOn(); }"),
    ("int32 AXGearCCGameMode::BlueCandIdx() const", "int32 AXGearCCGameMode::BlueCandIdx() const { return XGearCCCfg::BlueCandIdx(); }"),
    ("FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const", "FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const { return XGearCCCfg::TeamColor(Team, PlayerTeam); }"),
    ("float AXGearCCGameMode::GlowMul() const", "float AXGearCCGameMode::GlowMul() const { return XGearCCCfg::GlowMul(); }"),
    ("float AXGearCCGameMode::HeadMul() const", "float AXGearCCGameMode::HeadMul() const { return XGearCCCfg::HeadMul(); }"),
    ("float AXGearCCGameMode::MobilityEff(int32 RoleIdx) const", "float AXGearCCGameMode::MobilityEff(int32 RoleIdx) const { return XGearCCCfg::MobilityEff(RoleIdx); }"),
    ("bool AXGearCCGameMode::RigBoostOn()", "bool AXGearCCGameMode::RigBoostOn() { return XGearCCCfg::RigBoostOn(); }"),
    ("int32 AXGearCCGameMode::FreeLookToggle() const", "int32 AXGearCCGameMode::FreeLookToggle() const { return XGearCCCfg::FreeLookToggle(); }"),
    ("int32 AXGearCCGameMode::FreeLookReturn() const", "int32 AXGearCCGameMode::FreeLookReturn() const { return XGearCCCfg::FreeLookReturn(); }"),
    ("int32 AXGearCCGameMode::FreeLookNums() const", "int32 AXGearCCGameMode::FreeLookNums() const { return XGearCCCfg::FreeLookNums(); }"),
    ("float AXGearCCGameMode::FreeLookYawLimit() const", "float AXGearCCGameMode::FreeLookYawLimit() const { return XGearCCCfg::FreeLookYawLimit(); }"),
    ("float AXGearCCGameMode::FreeLookReturnTau() const", "float AXGearCCGameMode::FreeLookReturnTau() const { return XGearCCCfg::FreeLookReturnTau(); }"),
    ("const FAimSet& AXGearCCGameMode::FreeLookSet() const", "const FAimSet& AXGearCCGameMode::FreeLookSet() const { return XGearCCCfg::FreeLookSet(); }"),
    ("float AXGearCCGameMode::FreeLookSens() const", "float AXGearCCGameMode::FreeLookSens() const { return XGearCCCfg::FreeLookSens(); }"),
    ("float AXGearCCGameMode::FreeLookTau() const", "float AXGearCCGameMode::FreeLookTau() const { return XGearCCCfg::FreeLookTau(); }"),
    ("const TCHAR* AXGearCCGameMode::FreeLookReturnName(int32 R)", "const TCHAR* AXGearCCGameMode::FreeLookReturnName(int32 R) { return XGearCCCfg::FreeLookReturnName(R); }"),
    ("int32 AXGearCCGameMode::HandIdx() const", "int32 AXGearCCGameMode::HandIdx() const { return XGearCCCfg::HandIdx(); }"),
    ("int32 AXGearCCGameMode::AimIdx() const", "int32 AXGearCCGameMode::AimIdx() const { return XGearCCCfg::AimIdx(); }"),
    ("const FHandSet& AXGearCCGameMode::Hand() const", "const FHandSet& AXGearCCGameMode::Hand() const { return XGearCCCfg::Hand(); }"),
    ("const FAimSet& AXGearCCGameMode::Aim() const", "const FAimSet& AXGearCCGameMode::Aim() const { return XGearCCCfg::Aim(); }"),
    ("int32 AXGearCCGameMode::AimSensStep() const", "int32 AXGearCCGameMode::AimSensStep() const { return XGearCCCfg::AimSensStep(); }"),
    ("float AXGearCCGameMode::AimSensDeg() const", "float AXGearCCGameMode::AimSensDeg() const { return XGearCCCfg::AimSensDeg(); }"),
    ("float AXGearCCGameMode::AimTauSec() const", "float AXGearCCGameMode::AimTauSec() const { return XGearCCCfg::AimTauSec(); }"),
    ("float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const", "float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const { return XGearCCCfg::RoleVMax(RoleIdx); }"),
    ("float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const", "float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const { return XGearCCCfg::RoleAcc(RoleIdx); }"),
    ("float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const", "float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const { return XGearCCCfg::RoleOmega0(RoleIdx); }"),
    ("void AXGearCCGameMode::FillMove(int32 RoleIdx, UXGearCCMovement* M) const", "void AXGearCCGameMode::FillMove(int32 RoleIdx, UXGearCCMovement* M) const { XGearCCCfg::FillMove(RoleIdx, M); }"),
]

cvar_blocks = []   # (元の行の並び, 移す文)
remove = set()
for nm in CVARS:
    import re
    hits = [i for i, l in enumerate(lines) if re.match(r"static (int32|float) GXGearCC%s = " % nm, l)]
    if len(hits) != 1:
        raise SystemExit("🔴 cvar %s の宣言が %d 個" % (nm, len(hits)))
    i = hits[0]
    if not lines[i + 1].startswith("static FAutoConsoleVariableRef CVarXGearCC%s(" % nm):
        raise SystemExit("🔴 cvar %s の次の行が登録でない: %r" % (nm, lines[i + 1]))
    j = i + 1
    while not lines[j].rstrip().endswith("));"):
        j += 1
    blk = lines[i:j + 1]
    blk[0] = blk[0][len("static "):]          # 他のファイルから extern で読む = 内部結合をやめる
    cvar_blocks.append((i, blk))
    remove.update(range(i, j + 1))

func_blocks = []
repl_at = {}
for head, fwd in FUNCS:
    i = find_line(lines, head)
    a, b = func_range(lines, i)
    body = lines[a:b + 1]
    body[0] = body[0].replace("AXGearCCGameMode::", "", 1)
    import re
    body[0] = re.sub(r"\)\s*const(\s*\{|\s*$)", r")\1", body[0], count=1)
    func_blocks.append((a, body))
    remove.update(range(a, b + 1))
    repl_at[a] = fwd

out = []
for k, l in enumerate(lines):
    if k in repl_at:
        out.append(repl_at[k])
    if k in remove:
        continue
    out.append(l)
# 定義の 1 か所: cvar の宣言の部が消えた所に、どこへ行ったかの 1 行を残す
new = "\n".join(out)
anchor = "// ════ CFG（-1 = XGearCCTuning の値）════\n"
if anchor not in new:
    raise SystemExit("🔴 CFG の見出しが無い")
new = new.replace(anchor, anchor + "//   🔴 完成フェーズ 段 1 ④-1: 挙動の組・エイム・機体の灯の cvar とアクセサは XGearCCCfg.cpp へ移した（GameMode の同じ名前の関数は転送）\n", 1)
new = new.replace('#include "XGearCCGameMode.h"\n', '#include "XGearCCGameMode.h"\n#include "XGearCCCfg.h"\n', 1)
wr(GM, new)

cfg = []
cfg.append("// XGearCCCfg — cvar から決まる設定と調整値の口（完成フェーズ 段 1 ④-1・docs/86 §2）。")
cfg.append("//   GameMode から中身をそのまま移した（数・式・cvar の名前と既定・説明の文は変えていない）。世界にも GameMode にも依らない")
cfg.append("//   = クライアントの機体・HUD もここを読む。設定を書く側（確認部屋のキー・表の印字）は GameMode に残る。")
cfg.append('#include "XGearCCCfg.h"')
cfg.append('#include "XGearCCMovement.h"')
cfg.append('#include "XGearCCPawn.h"')
cfg.append('#include "Engine/World.h"')
cfg.append('#include "GameFramework/PlayerController.h"')
cfg.append('#include "HAL/IConsoleManager.h"')
cfg.append("")
cfg.append("using namespace XGearCC;")
cfg.append("")
cfg.append("// ════ CFG（-1 = XGearCCTuning の値）════")
for _, blk in sorted(cvar_blocks):
    cfg.extend(blk)
cfg.append("")
cfg.append("namespace XGearCCCfg")
cfg.append("{")
for _, body in sorted(func_blocks):
    if body[0].startswith("FLinearColor TeamColor(int32 Team)"):
        body = [b.replace("FLinearColor TeamColor(int32 Team)", "FLinearColor TeamColor(int32 Team, int32 LocalTeam)", 1)
                 .replace("(Team == PlayerTeam)", "(Team == LocalTeam)") for b in body]
        if not any("(Team == LocalTeam)" in b for b in body):
            raise SystemExit("🔴 TeamColor の比べの式が見つからない")
    cfg.extend(body)
cfg.append("")
cfg.append("int32 LocalTeam(const UWorld* W)")
cfg.append("{")
cfg.append("\t// 手元の自機のチーム = 最初のローカルのプレイヤーコントローラーの機体の Team。居なければ 0（描かないサーバーの世界 = 手元のコントローラーが居ない）")
cfg.append("\tif (!W) { return 0; }")
cfg.append("\tfor (FConstPlayerControllerIterator It = W->GetPlayerControllerIterator(); It; ++It)")
cfg.append("\t{")
cfg.append("\t\tconst APlayerController* PC = It->Get();")
cfg.append("\t\tif (PC && PC->IsLocalController())")
cfg.append("\t\t{")
cfg.append("\t\t\tconst AXGearCCPawn* P = Cast<AXGearCCPawn>(PC->GetPawn());")
cfg.append("\t\t\treturn P ? P->Team : 0;")
cfg.append("\t\t}")
cfg.append("\t}")
cfg.append("\treturn 0;")
cfg.append("}")
cfg.append("}   // namespace XGearCCCfg")
cfg.append("")
wr("XGearCCCfg.cpp", "\n".join(cfg))

# GameMode.cpp がまだ読む・書く cvar を数えて印字（extern に出す物の確かめ）
import re
left = sorted({m for m in re.findall(r"\bGXGearCC(\w+)\b", new) if m in CVARS})
print("GameMode.cpp がまだ触る移した cvar:", left)
print("移した cvar %d・関数 %d" % (len(cvar_blocks), len(func_blocks)))
