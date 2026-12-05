# -*- coding: utf-8 -*-
"""VFX を締める回 2: のけぞりの既定 2.0・撃破の音を知らせのコマへ・合図 1 つごとの行・リグ foehp・撮る組の直し"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def rep(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:100])
    return s.replace(a, b)


def edit(rel, pairs):
    p = R + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        s = rep(s, a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("\tfloat GFeelPoseK = 1.f;\n", "\tfloat GFeelPoseK = 2.f;   // 締める回（docs/78 §5z-12 判定 3）: 3 通りを撮って、撮る前に固定した線（tools/look/beta/vfx_m1/controls.md §3）で 2.0 を既定に\n"),
    ("1.0 = 前の回（重い 1 発の山 7°・10 cm・上限 10°・16 cm）/ 1.5 = 中 / 2.0 = 強。", "1.0 = 前の回（重い 1 発の山 7°・10 cm・上限 10°・16 cm）/ 1.5 = 中 / 2.0 = 強（既定）。"),
    ("\tint32 GFeelLog = 0;\n", "\tint32 GFeelLog = 0;\n\tint32 GFeelKillSnd = 1;\n\tFAutoConsoleVariableRef CVarFeelKillSnd(TEXT(\"xgear.CCFeelKillSnd\"), GFeelKillSnd, TEXT(\"CC 撃破の音を鳴らすコマ（C-360）: 1 = 撃破の知らせ（ClientHit）が届いたコマ = 印・数字と同じ（知らせの無い撃破は、数の欄が増えてから 0.10 秒 待って鳴らす）/ 0 = 前のまま（数の欄が増えたコマ）\"));\n"),
    ("\tA.Add(GFrameCounter);\n\tMarkTotal.FindOrAdd(K) += 1;\n",
     "\tA.Add(GFrameCounter);\n\tMarkTotal.FindOrAdd(K) += 1;\n\tif (GFeelLog != 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-MARK] %s %s フレーム %llu\"), Ev, Ch, (unsigned long long)GFrameCounter); }\n"),
    ("void AimLog(const UWorld* W, const FVector& Dir)\n", "bool KillSndAtNotice() { return GFeelKillSnd != 0; }\n\nvoid AimLog(const UWorld* W, const FVector& Dir)\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.h", [
    ("\tvoid AimLog(const UWorld* W, const FVector& Dir);", "\tbool KillSndAtNotice();   // xgear.CCFeelKillSnd（C-360: 撃破の音を知らせのコマで鳴らす）\n\tvoid AimLog(const UWorld* W, const FVector& Dir);"),
])
edit("tools/ue/cpp_src/XGear/XGearCCPawn.h", [
    ("\tuint32 HitSeq = 0;", "\tuint32 KillSeq = 0;   // 締める回（C-360）: 撃破の知らせ（ClientHit の bKill）が届いた回数 = HUD が撃破の音を同じフレームで鳴らす（複製しない）\n\tuint32 HitSeq = 0;"),
])
edit("tools/ue/cpp_src/XGear/XGearCCPawn.cpp", [
    ("\t++SrvHits;\n\t++HitSeq;\n", "\t++SrvHits;\n\t++HitSeq;\n\tif (bKill) { ++KillSeq; }\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCHUD.h", [
    ("\tuint32 SndHitSeq = 0;", "\tuint32 SndKillSeq = 0; float SndKillSeqT = -9.f, SndKillPendT = -1.f; int32 SndKillCredit = 0;   // 締める回（C-360）: 撃破の音 = 撃破の知らせの瞬間（数の欄が先に届いた回は 0.10 秒まで待つ）\n\tuint32 SndHitSeq = 0;"),
])
edit("tools/ue/cpp_src/XGear/XGearCCHUD.cpp", [
    ("\tif (SndPrevKills >= 0 && int32(Me->CCStats.Kills) > SndPrevKills) { Play(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n",
     "\tif (XGearCCFeel::Bits(GetWorld()) != 0 && XGearCCFeel::KillSndAtNotice())\n"
     "\t{\n"
     "\t\t// 締める回（C-360）: 撃破の音 = 撃破の知らせ（ClientHit の bKill）が届いたフレーム = 撃破の印と同じ。数の欄（複製）が先に届いた回は 0.10 秒まで知らせを待つ・知らせの無い撃破（スキル）は 0.10 秒 後に鳴らす\n"
     "\t\tconst int32 KillUp = (SndPrevKills >= 0) ? FMath::Max(0, int32(Me->CCStats.Kills) - SndPrevKills) : 0;\n"
     "\t\tif (Me->KillSeq != SndKillSeq)\n"
     "\t\t{\n"
     "\t\t\tSndKillSeq = Me->KillSeq; SndKillSeqT = Now;\n"
     "\t\t\tif (SndKillPendT >= 0.f) { SndKillPendT = -1.f; } else { ++SndKillCredit; }   // 数の欄が先に届いていた = その撃破 / まだ = 後から届く数の欄 1 つぶんを鳴らさない\n"
     "\t\t\tPlay(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\"));\n"
     "\t\t}\n"
     "\t\tif (KillUp > 0)\n"
     "\t\t{\n"
     "\t\t\tif (SndKillCredit > 0 && Now - SndKillSeqT < 0.60f) { SndKillCredit = FMath::Max(0, SndKillCredit - KillUp); }\n"
     "\t\t\telse if (SndKillPendT < 0.f) { SndKillPendT = Now; }\n"
     "\t\t}\n"
     "\t\tif (SndKillCredit > 0 && Now - SndKillSeqT >= 0.60f) { SndKillCredit = 0; }\n"
     "\t\tif (SndKillPendT >= 0.f && Now - SndKillPendT >= 0.10f) { SndKillPendT = -1.f; Play(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
     "\t}\n"
     "\telse if (SndPrevKills >= 0 && int32(Me->CCStats.Kills) > SndPrevKills) { Play(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCGameMode.cpp", [
    ("\telse if (What == TEXT(\"killfoe\")) {", "\telse if (What.StartsWith(TEXT(\"foehp:\"))) { if (Foe && !Foe->bDead) { Foe->HP = FMath::Clamp(FCString::Atof(*What.Mid(6)), 1.f, Foe->MaxHP); } }   // 締める回（C-360）: 次の本物の 1 発で倒れる（撃破の知らせの道を通す。killfoe は知らせを通らない）\n\telse if (What == TEXT(\"killfoe\")) {"),
])
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ('[("yp", D + "fire:0:foe:0.60", 0.05, "", 4, 6, "90", 12), ("yk", D + "killfoe", 0.02, "", 4, 6, "90", 12), ("yl", D + "killfoe", 0.02, "", 4, 6, "90", 12)]',
     '[("yp", "xgear.CCFeelLog 1|" + D + "fire:0:foe:0.60", 0.05, "", 4, 6, "90", 12)] + [("yk%d" % _i, "xgear.CCFeelLog 1|" + D + "fire:1:foe", 0.06, D + "foehp:100", 4, 6, "90", 12) for _i in range(4)]'),
    ('            prev_kill = "kill" in cmd\n', '            prev_kill = "kill" in cmd or "foehp" in pre   # foehp = 次の本物の 1 発で倒れる\n'),
    ('    ap.add_argument("--fixed", type=int, default=0)', '    ap.add_argument("--ue-args", default="")        # UE の起動の引数に足す（設定のファイルを渡す -XGearSettingsFile=... など。--fixed と一緒に使う）\n    ap.add_argument("--fixed", type=int, default=0)'),
    ('XGEAR_FILM_ARGS="-UseFixedTimeStep -FPS=%d" % a.fixed)', 'XGEAR_FILM_ARGS=("-UseFixedTimeStep -FPS=%d" % a.fixed) + ((" " + a.ue_args) if a.ue_args else ""))'),
    ('for _k in list(LOOKS):\n    LOOKS[_k] += "|xgear.CCFeelPoseK 1.0|xgear.CCFeelLog 0|xgear.CCFeelShake 1"',
     'for _k in list(LOOKS):\n    LOOKS[_k] += "|xgear.CCFeelPoseK %s|xgear.CCFeelLog 0|xgear.CCFeelShake 1" % ("2.0" if _k in ("def3", "m4", "m5", "m6", "m5r", "m4neg", "m5neg", "m6neg") else "1.0")   # 前の版の見え = 前の倍率・今の見え = 今の既定'),
])
print("ok")
