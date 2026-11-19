# ④-1 の 2 段目: 盤面の表（EnsureLayout と読んだ表・機体の資産の表・IsKitBoard）を UXGearCCBoard へ移す。
#   本体は元のファイルから行を切って貼る。GameMode の中の使い方は Brd().X へ（Bd という局所変数が GameMode に在る = 口の名前は Brd）（. -> :: の直後は除く = 機体の同名のメンバを巻き込まない）。
import re, sys
from common import rd, wr, find_line, func_range, sub_code

GM = "XGearCCGameMode.cpp"
text = rd(GM)
if "UXGearCCBoard" in text:
    raise SystemExit("🔴 もう移してある")
lines = text.split("\n")

MOVE = [  # (頭, 転送の行 or None)
    ("void AXGearCCGameMode::EnsureLayout()", None),
    ("bool AXGearCCGameMode::GearYawFix(const FString& Key, float& OutYawFixDeg)", None),
    ("FString AXGearCCGameMode::GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute)",
     "FString AXGearCCGameMode::GearKeyForRole(int32 RoleIdx, bool* bOutSubstitute) { return Brd().GearKeyForRole(RoleIdx, bOutSubstitute); }"),
    ("bool AXGearCCGameMode::IsKitBoard() const",
     "bool AXGearCCGameMode::IsKitBoard() const { return Brd().IsKitBoard(); }"),
]
remove, repl_at, bodies = set(), {}, []
for head, fwd in MOVE:
    i = find_line(lines, head)
    a, b = func_range(lines, i)
    # 関数の後の空行も 1 つ消す（転送を置かない物）
    body = lines[a:b + 1]
    body[0] = body[0].replace("AXGearCCGameMode::", "UXGearCCBoard::", 1)
    bodies.append((a, body))
    rng = set(range(a, b + 1))
    if fwd is None and b + 1 < len(lines) and lines[b + 1].strip() == "":
        rng.add(b + 1)
    remove |= rng
    if fwd:
        repl_at[a] = fwd

# CCDataDir / CCMapShort の定義を Board の 1 か所へ（GameMode の static は転送の 1 行）
i = find_line(lines, "static FString CCDataDir()")
repl_at[i] = "static FString CCDataDir() { return UXGearCCBoard::CCDataDir(); }"
remove.add(i)
i = find_line(lines, "static FString CCMapShort(const UWorld* W)")
a, b = func_range(lines, i)
mapshort_body = lines[a:b + 1]
repl_at[a] = "static FString CCMapShort(const UWorld* W) { return UXGearCCBoard::CCMapShort(W); }"
remove |= set(range(a, b + 1))

out = []
for k, l in enumerate(lines):
    if k in repl_at:
        out.append(repl_at[k])
    if k in remove:
        continue
    out.append(l)
new = "\n".join(out)

TOK = r"(?<![\w.>:])\b(Params|Sites|Spawns|Routes|Frames|Loops|bMirrorY|FallZM|ZoneRM|SpireRM|PlazaRM|WalkMin|WalkMax|bRouteArriveEnd|LayoutFile|bLayoutLoaded|BoundsMin|BoundsMax|EnsureLayout)\b"
new, changed = sub_code(new, TOK, r"Brd().\1")
for ln, a, b in changed:
    print("GM %5d | %s" % (ln, b.strip()[:200]))
print("GameMode.cpp の置き換え %d 行" % len(changed))

# Brd() の定義を Get の後へ
anchor = "AXGearCCGameMode* AXGearCCGameMode::Get(const UWorld* W)\n{\n\treturn W ? Cast<AXGearCCGameMode>(W->GetAuthGameMode()) : nullptr;\n}\n"
if anchor not in new:
    raise SystemExit("🔴 Get の定義が見つからない")
new = new.replace(anchor, anchor + "\nUXGearCCBoard& AXGearCCGameMode::Brd() const\n{\n\t// 🔴 完成フェーズ 段 1 ④-1: 盤面の表は UXGearCCBoard（世界の部品）= GameMode は読むだけ（写しを持たない）\n\tif (!BoardPtr) { BoardPtr = UXGearCCBoard::Get(GetWorld()); }\n\tcheck(BoardPtr);\n\treturn *BoardPtr;\n}\n", 1)
new = new.replace('#include "XGearCCCfg.h"\n', '#include "XGearCCCfg.h"\n#include "XGearCCBoard.h"\n', 1)
wr(GM, new)

# ---- Board.cpp ----
b = []
b.append("// UXGearCCBoard — 盤面の表（完成フェーズ 段 1 ④-1）。本体は AXGearCCGameMode から移した物（数・式・順番・ログの文は変えていない）")
b.append('#include "XGearCCBoard.h"')
b.append('#include "XGearCCExt.h"           // C-2P: 増築の行（bridge・drop・relic・ph）は XGearCCExt が読む')
b.append('#include "XGearCCTuning.h"')
b.append('#include "Engine/World.h"')
b.append('#include "HAL/FileManager.h"')
b.append('#include "Misc/FileHelper.h"')
b.append('#include "Misc/Paths.h"')
b.append("")
b.append("using namespace XGearCC;")
b.append("")
b.append("UXGearCCBoard* UXGearCCBoard::Get(const UWorld* W)")
b.append("{")
b.append("\treturn W ? W->GetSubsystem<UXGearCCBoard>() : nullptr;")
b.append("}")
b.append("")
b.append("FString UXGearCCBoard::CCDataDir() { return FPaths::ProjectContentDir() / TEXT(\"XGear/Data\"); }")
b.append("")
ms = list(mapshort_body)
ms[0] = ms[0].replace("static FString CCMapShort(const UWorld* W)", "FString UXGearCCBoard::CCMapShort(const UWorld* W)", 1)
b.extend(ms)
b.append("")
for _, body in sorted(bodies):
    b.extend(body)   # 本体は 1 字も変えない（CCDataDir / CCMapShort は Board の static が受ける）
    b.append("")
wr("XGearCCBoard.cpp", "\n".join(b))
print("Board.cpp に移した関数 %d" % len(bodies))
