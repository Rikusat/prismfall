# -*- coding: utf-8 -*-
"""段 5 の前 ③: 段 1 からの書き残し = XGearCCTuning.h の古い注（C++ を触る版で直す約束の物）。
   🔴 遊びは変えない: 役割の表で遊びが読むのは Mob（速さ = XGearCCCfg.cpp）だけ。Fire / Dur / Sup はどこからも読まれていない（grep で確かめた）= 企画書の % の控え。
   直す物:
     ① 頭の注 = 数の正典は完成フェーズから docs/89（HP・武器・スキル・時計）・docs/86（網）・docs/87（要綱）
     ② 船体の倍率の注「強さの差は C-4 の 4 ロールの調整に入れる」→ docs/89 §13.2（当てやすさの差は HP と速さで埋める・Ric 2026-11-19）
     ③ 役割の表の注 = 読むのは Mob だけ。OPERATOR の Dur 0.90 → 1.40・JAMMER の「仮 = 全部 1.0・C-4 で決める」→ docs/89 §2 の数（火力 85%・耐久 = HP 1,150・速さ = サポートと同じ・支援 130%）
     ④ 挙動の表の JAMMER の注「仮・C-4 で決める」→ サポートと同じ（docs/89 §2 = 速さはサポートと同じ）"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCTuning.h")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


rep("//   正典 = docs/78（受け入れ裁定）・REPORT_C1.txt（設計案・Ric 承認 2026-11-06）・REPORT_C2.txt（本版）。\n",
    "//   正典 = docs/78（受け入れ裁定）・REPORT_C1.txt（設計案・Ric 承認 2026-11-06）・REPORT_C2.txt（本版）。\n"
    "//   🔴 完成フェーズ（2026-11-19〜）の数の正典 = docs/89（ゲームの設計 = HP・武器・スキル・時計）・docs/86（網）・docs/87（要綱）。\n"
    "//      上の REPORT_C1 / C2 は盤面と挙動の由来（数の正典ではない）。数を変えるときは docs/89 の表と一緒に（Ric 2026-11-19「数は全部 CFG で動かせる形のまま」）。\n")
rep("	//   🔴 当たりが小さくなる分の強さの差は直さない（C-4 の 4 ロールの調整に入れる = Ric 2026-11-18）。\n",
    "	//   🔴 当たりが小さくなる分の強さの差は、当たりの箱では埋めない = docs/89 §13.2（Ric 2026-11-19: 弾は見た目どおり当たる・差は HP と速さで埋める = 下の RoleHP）。\n")
rep("	struct FRole { const TCHAR* Key; const TCHAR* Name; float Fire, Dur, Mob, Sup; };\n",
    "	// 🔴 遊びが読むのは Mob（速さ = XGearCCCfg.cpp の機動の圧縮）だけ。Fire / Dur / Sup はどこからも読まれない = 企画書の % の控え（docs/89 §2 の表と同じ数）。\n"
    "	//    HP は RoleHP・火力は Weapons とスキルの表・支援はスキルの数が決める（段 3・段 4）\n"
    "	struct FRole { const TCHAR* Key; const TCHAR* Name; float Fire, Dur, Mob, Sup; };\n")
rep("		{ TEXT(\"OPERATOR\"), TEXT(\"オペレーター\"),  0.90f, 0.90f, 1.20f, 1.40f },\n",
    "		{ TEXT(\"OPERATOR\"), TEXT(\"オペレーター\"),  0.90f, 1.40f, 1.20f, 1.40f },   // 耐久 = HP 1,400（docs/89 §13.2 = 的の広さの分・前 0.90）\n")
old_j = [ln for ln in s.split("\n") if ln.startswith("		// 🔴 C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 5 つ目のロール = 末尾に足す（0〜3 の番号は動かさない）。値は仮")]
if len(old_j) != 1:
    raise SystemExit("PATCH FAIL jammer note %d" % len(old_j))
rep(old_j[0] + "\n		{ TEXT(\"JAMMER\"),   TEXT(\"ジャマー\"),     1.00f, 1.00f, 1.00f, 1.00f },\n",
    "		// 🔴 C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 5 つ目のロール = 末尾に足す（0〜3 の番号は動かさない）。\n"
    "		//    数 = docs/89 §2（段 4 波 4 で決めた）: 火力 85%・耐久 = HP 1,150（§13.2・前 950）・速さ = サポートと同じ（Mob 1.00 = 15.0 / 21.8 m/s）・支援 130%\n"
    "		{ TEXT(\"JAMMER\"),   TEXT(\"ジャマー\"),     0.85f, 1.15f, 1.00f, 1.30f },\n")
rep("		{ 1.00f, 1.00f, 1.00f },   // JAMMER（🔴 C-4H 段 8: 仮 = 基準〔SUPPORT と同じ〕・C-4 で決める）\n",
    "		{ 1.00f, 1.00f, 1.00f },   // JAMMER = SUPPORT と同じ（docs/89 §2 = 速さはサポートと同じ・段 4 波 4）\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p98")
