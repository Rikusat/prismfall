# -*- coding: utf-8 -*-
"""p230 — 撮るリグ（xgear.CCVfxDo・Cheat = 出荷の版では閉じる口）に、名札と味方の影の枚のための置き方を足す:
     ally:<前 m>:<右 m> / foe:<前 m>:<右 m> = 機体を自機の前・右へ（place と同じ道）
     wall:<前 m>[:<寿命 秒>]              = 自機の前に結晶の壁（正対・幅 14 m・高さ 5 m = WorldStatic = 名札と影の「壁越し」の物差しが見る物）
   試合の規則・複製は変えない（壁は製品のスキルの壁と同じアクタ・規則の時計で固まる / 崩れる）。
   py -3 -X utf8 tools/look/cc_final/p230_rig_nameplate.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:100]))
    s = s.replace(a, b)


rep("#include \"XGearCCCombatView.h\"   // docs/93 P1: 撮るリグ（見せ弾の口）\n",
    "#include \"XGearCCCombatView.h\"   // docs/93 P1: 撮るリグ（見せ弾の口）\n#include \"XGearCCWall.h\"         // p230: 撮るリグの結晶の壁（名札・味方の影の枚）\n")
rep("\tif (What == TEXT(\"place\")) { Put(Foe, GXGearCCVfxRigDistM, -3.5f); Put(Ally, GXGearCCVfxRigDistM, 5.f); }\n",
    "\tif (What == TEXT(\"place\")) { Put(Foe, GXGearCCVfxRigDistM, -3.5f); Put(Ally, GXGearCCVfxRigDistM, 5.f); }\n"
    "\telse if (What.StartsWith(TEXT(\"ally:\")) || What.StartsWith(TEXT(\"foe:\")))\n"
    "\t{\n"
    "\t\t// p230: 機体を自機の前 F m・右 R m へ（例 ally:14:0）= 名札と味方の影の枚\n"
    "\t\tTArray<FString> Fd;\n"
    "\t\tWhat.ParseIntoArray(Fd, TEXT(\":\"), true);\n"
    "\t\tif (Fd.Num() >= 3) { Put(What.StartsWith(TEXT(\"ally:\")) ? Ally : Foe, FCString::Atof(*Fd[1]), FCString::Atof(*Fd[2])); }\n"
    "\t}\n"
    "\telse if (What.StartsWith(TEXT(\"wall:\")))\n"
    "\t{\n"
    "\t\t// p230: 自機の前 D m に結晶の壁（自機に正対・幅 14 m・高さ 5 m・WorldStatic）。寿命 = 3 つ目の値（秒・既定 90）\n"
    "\t\tTArray<FString> Fd;\n"
    "\t\tWhat.ParseIntoArray(Fd, TEXT(\":\"), true);\n"
    "\t\tconst float Dm = (Fd.Num() >= 2) ? FCString::Atof(*Fd[1]) : 9.f;\n"
    "\t\tconst float Life = (Fd.Num() >= 3) ? FCString::Atof(*Fd[2]) : 90.f;\n"
    "\t\tconst FVector C0 = Me->GetActorLocation() + Fw * (Dm * M2Cm);\n"
    "\t\tFCollisionObjectQueryParams ObjW;\n"
    "\t\tObjW.AddObjectTypesToQuery(ECC_WorldStatic);\n"
    "\t\tFHitResult Hw;\n"
    "\t\tconst bool bFloor = GetWorld()->LineTraceSingleByObjectType(Hw, C0 + FVector(0.f, 0.f, 600.f), C0 - FVector(0.f, 0.f, 1500.f), ObjW, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCVfxRigWall), false));\n"
    "\t\tif (bFloor && Rules)\n"
    "\t\t{\n"
    "\t\t\tFActorSpawnParameters SPw;\n"
    "\t\t\tSPw.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
    "\t\t\tif (AXGearCCWall* Wl = GetWorld()->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), Hw.ImpactPoint, FRotator(0.f, Me->GetActorRotation().Yaw, 0.f), SPw))\n"
    "\t\t\t{\n"
    "\t\t\t\tconst AXGearCCGameState* GSw = AXGearCCGameState::Get(GetWorld());   // 規則の時計 = 配られた試合の状態の時計\n"
    "\t\t\t\tconst float Solid = (GSw ? GSw->Now() : 0.f) + 0.05f;\n"
    "\t\t\t\tWl->ServerInit(Me->Team, Solid, Solid + Life, 31);\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ: 自機の前 %.1f m に結晶の壁（幅 14 m・高さ 5 m・寿命 %.0f 秒）\"), Dm, Life);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\telse { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 リグ wall: 床が無い（%d）か規則が無い（%d）\"), bFloor ? 1 : 0, Rules ? 1 : 0); }\n"
    "\t}\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p230 ok")
