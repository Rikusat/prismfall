# -*- coding: utf-8 -*-
"""p240 — 監査 β P3a の 2 巡目（tools/look/cc_final/net_audit_beta_p3a_r2.md・破っている 0）の「後で」の直し:
   L-1 見通しの無い敵を名指す行（味方の影の理由の行・10 秒の集計）を、試しの口 xgear.CCAllySilWhy（Cheat・既定 0）の内へ
   L-3 対象の側にも「設定が届いた後」: 影を付ける機体・「手前の味方」に数える機体は ConfigSerial > 0 の時だけ味方として読む（届く前は敵と同じ門へ）
   L-5 文言（xgear.CCFxP1 の説明に 16 の位・content 22 の注）/ L-6 添字（RoleIdx が負なら部品の残骸へ入らない）
   py -3 -X utf8 tools/look/cc_final/p240_audit_p3a_r2.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b, n in pairs:
        if s.count(a) != n:
            raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("static int32 GXGearCCAllySilFoeLos = 1;\n",
     "static int32 GXGearCCAllySilFoeLos = 1;\n"
     "// p240（監査 β P3a 2 巡目 L-1）: 理由の行（見通しの無い敵の名前が出る）と 10 秒の集計は、この口が 1 の時だけ出す（Cheat・既定 0 = 配る版のログに敵の名前を残さない）\n"
     "static int32 GXGearCCAllySilWhy = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCAllySilWhy(TEXT(\"xgear.CCAllySilWhy\"), GXGearCCAllySilWhy,\n"
     "\tTEXT(\"CC p240: 味方の影を出さなかった理由の行と 10 秒の集計を出す（1）/ 出さない（0 = 既定）。試しの口\"), ECVF_Cheat);\n", 1),
    ("MeP->ConfigSerial > 0 && MeP != this && Team == Lt &&", "MeP->ConfigSerial > 0 && ConfigSerial > 0 && MeP != this && Team == Lt &&", 1),
    ("\t\t\tif (Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }\n",
     "\t\t\tif (Q->ConfigSerial > 0 && Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }   // p240（L-3）: 設定が届く前の機体は味方と読まない（敵と同じ門へ）\n", 1),
    ("if (SilWhyLogN < 40 && ", "if (GXGearCCAllySilWhy != 0 && SilWhyLogN < 40 && ", 2),
    ("\t\tif (SilLogT > 0.0)\n\t\t{\n\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影を出さなかった理由",
     "\t\tif (SilLogT > 0.0 && GXGearCCAllySilWhy != 0)\n\t\t{\n\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影を出さなかった理由", 1),
    ("\t\tif (GXGearCCSilRectPass > 0) {", "\t\tif (GXGearCCSilRectPass > 0 && GXGearCCAllySilWhy != 0) {", 1),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("Victim->Body->GetStaticMesh() && PartRoleFirst.IsValidIndex(Victim->RoleIdx + 1))",
     "Victim->Body->GetStaticMesh() && Victim->RoleIdx >= 0 && PartRoleFirst.IsValidIndex(Victim->RoleIdx + 1))", 1),
])
edit(os.path.join(X, "XGearCCCfg.cpp"), [
    ("ビット 8 = スキルごとの効果はまだ無い）",
     "ビット 8 = スキルごとの効果はまだ無い・16 = 素材つきの版〔爆発のコマ送りの絵・弾の尾の絵・機体の部品の残骸〕= 既定は切）", 1),
])
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v25"   # v23 = ', 'VER = "v25"   # v24 = p235（発光 × MPC.ExpK）/ v25 = p236・p237（素材 = 絵 2・部品 35 + Boom・TracerS2 の材）/ v23 = ', 1),
])
print("p240 ok")
