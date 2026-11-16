# -*- coding: utf-8 -*-
# C-4H p01: XGearCCTuning.h に挙動の組・エイムの組の表を足す
import io, os, sys
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCTuning.h")
ANCHOR = "\t// ---- 計測リグ ----\n"
assert s.count(ANCHOR) == 1
if "FHandSet" in s:
    print("already applied"); sys.exit(0)
NEW = '''\t// ════ 🔴 C-4H（Ric 2026-11-16・docs/78 §5d・設計 = docs/84）: 挙動の組・エイムの組 ════
\t//   「機敏さが無さすぎる（旋回半径 約 11.6m）。小回りの利く挙動の仕組みに変える。基本速度を上げる + Shift の速度ブースト」。
\t//   向き（前進モデル・回らない・正面がある）は残す。変えるのは数と仕組み。組 0 = C-4H の前（上の表の値そのもの = 同じビルドの中の「前」）。
\t//   切り替え = xgear.CCRide（挙動 + エイムの合成の組）/ xgear.CCHand（挙動だけ）/ xgear.CCAim（エイムだけ）。確認部屋のキー 7 / 8 / 9。
\t//   仕組み（組 1 以降）:
\t//     舵の利き ω = 舵 × ω0 × [StopK + (1 − StopK) × min(1, v / VRef)] × (1 − KV × min(1, v / 最高速)) × ブーストの項 × ブレーキ旋回の項
\t//       StopK > 0 = 止まっていても向きを変えられる（前の作りは 0 = 止まると曲がれない）
\t//       ブーストの項 = 最高速を超えた分に比例して BoostTurnK へ（速いほど大回り = ブーストは直線の道具）
\t//       ブレーキ旋回の項 = ブレーキを踏んでいる間 BrakeTurnK 倍（減速しながら向きを変える）
\t//     ブースト = Shift を押している間、最高速 × BoostVK・加速 × BoostAccK。計器（0〜1）が BoostSec 秒で空・離して BoostRegenDelay 秒後から BoostRegenSec 秒で満。
\t//       空にしたら Shift を離すまで再点火しない。満の BoostMinStart 未満では点火しない。
\t//     最高速を超えた速さ（ブーストの後）は OverBleed m/s² で最高速へ戻る（前の作り = ブレーキの率で落ちる）
\tstruct FHandSet
\t{
\t\tconst TCHAR* Name;
\t\tfloat VMax100, Acc100, BrakeAcc, CoastAcc, OverBleed, RevRatio, IdleFwdK;
\t\tfloat Omega0Deg100, RudderVRef, StopK, RudderKV, RudderLagSec, GripPerSec, BrakeTurnK;
\t\tfloat BoostVK, BoostAccK, BoostTurnK, BoostSec, BoostRegenSec, BoostRegenDelay, BoostMinStart;
\t};
\tinline const FHandSet HandSets[] = {
\t\t//  名前                     最高速 加速 ブレーキ 惰行 戻り  後退   アイドル ｜ ω0    VRef  StopK KV    遅れ   グリップ ブレーキ旋回 ｜ ブースト: 速さ 加速 舵   秒    回復  待ち  点火
\t\t{ TEXT("0 前（C-4H の前）"),  10.0f,  4.f,  6.f, 2.0f,  6.f, 0.35f, 0.55f,   90.f, 3.0f, 0.00f, 0.45f, 0.25f, 3.f, 1.00f,   1.00f, 1.0f, 1.00f, 0.0f, 1.f, 0.0f, 1.00f },
\t\t{ TEXT("1 おだやか"),         12.0f,  8.f, 12.f, 3.0f,  5.f, 0.35f, 0.46f,  135.f, 3.0f, 0.25f, 0.40f, 0.14f, 5.f, 1.00f,   1.30f, 1.6f, 0.85f, 2.5f, 7.f, 1.0f, 0.25f },
\t\t{ TEXT("2 機敏（推し）"),     13.5f, 10.f, 14.f, 3.5f,  5.f, 0.35f, 0.41f,  170.f, 3.0f, 0.45f, 0.35f, 0.10f, 6.f, 1.25f,   1.40f, 1.6f, 0.82f, 2.5f, 6.f, 0.8f, 0.25f },
\t\t{ TEXT("3 鋭い"),             15.0f, 12.f, 16.f, 4.0f,  6.f, 0.35f, 0.37f,  205.f, 2.5f, 0.70f, 0.30f, 0.08f, 7.f, 1.50f,   1.45f, 1.6f, 0.87f, 3.0f, 5.f, 0.6f, 0.25f },
\t};
\tinline int32 HandSetCount() { return UE_ARRAY_COUNT(HandSets); }
\tconstexpr int32 HandDefault = 2;        // 既定 = CC の推し（Ric が確認部屋で選ぶ）
\t// ロールの差（組 1 以降）: 最高速・加速・舵の利きは機動 %（圧縮後）に比例 = 前と同じ。その上に 舵の利き・ブーストの長さ・回復 の差を足す
\t//   ASSAULT = 短く何度も / DEFENDER = 大回り・長く・回復は遅い / SUPPORT = 基準 / OPERATOR = 小回り・回復が速い
\tstruct FHandRole { float OmegaK, BoostSecK, BoostRegenK; };
\tinline const FHandRole HandRoles[] = {
\t\t{ 1.00f, 0.80f, 0.85f },   // ASSAULT
\t\t{ 0.90f, 1.40f, 1.30f },   // DEFENDER
\t\t{ 1.00f, 1.00f, 1.00f },   // SUPPORT
\t\t{ 1.10f, 1.15f, 0.80f },   // OPERATOR
\t};
\t// ブーストの画面側（docs/80 §8.1。🔴 カメラの揺れは無し = Ric 2026-11-13）: 画角とカメラの距離だけ
\tconstexpr float BoostFovDeg   = 8.f;      // ブースト全開で画角 + これ（0.25 秒で開き 0.6 秒で戻る）。xgear.CCBoostFov
\tconstexpr float BoostArmM     = 0.4f;     // ブースト全開でカメラの距離 + これ
\tconstexpr float BoostFovInSec = 0.25f;
\tconstexpr float BoostFovOutSec = 0.6f;

\t// ---- エイムの組（🔴 PRISMFALL のエイムは移植しない = Ric 2026-11-16。CC の仕様を新しく作る・設計 = docs/84 §3）----
\t//   マウスの動いた量 → 照準の角（カーソルは隠す・照準は画面の中心）。画面の位置 → 角 ではない = マウスを止めれば視点が止まる。
\t//   Mode: 0 = 無し（C-4H の前 = カメラは船首の後ろに固定）
\t//         1 = 船首基準（照準の角は船体に対して持つ。船体が回れば視点も回る）
\t//         2 = 保持（マウスを動かすまでは船首に付く。動かしたら照準の向きを世界に対して保つ = 船体が回っても視点は動かない。
\t//                   照準が船首の RelockDeg の内へ戻り、マウスが RelockIdleSec 止まれば船首に付き直す）
\t//         3 = 照準へ舵（船体が照準の向きへ自分で舵を切る。A / D は上乗せ）
\t//   SensDeg = マウスの入力 1（PlayerController::GetInputMouseDelta の 1）あたりの角 °。PitchK = 上下 ÷ 左右。
\t//   FollowTau = 照準の角がマウスに追い付く時定数 s（0 = 遅れなし）。船首に付いている間の船体への追従は CamRotLagSpeed のまま。
\tstruct FAimSet
\t{
\t\tconst TCHAR* Name;
\t\tint32 Mode;
\t\tfloat SensDeg, PitchK, FollowTau, YawLimitDeg, PitchUpDeg, PitchDownDeg, RelockDeg, RelockIdleSec, SteerDeg;
\t};
\tinline const FAimSet AimSets[] = {
\t\t//  名前                         Mode 感度   上下  追従   左右の限り 上   下    付き直す角 止まる秒 舵いっぱいの角
\t\t{ TEXT("0 無し（C-4H の前）"),     0, 0.00f, 0.0f, 0.00f,   0.f,  0.f,  0.f, 0.f, 0.0f,  0.f },
\t\t{ TEXT("1 船首基準・ゆっくり"),    1, 0.10f, 0.7f, 0.08f, 150.f, 50.f, 45.f, 0.f, 0.0f,  0.f },
\t\t{ TEXT("2 保持（推し）"),          2, 0.14f, 0.7f, 0.04f, 150.f, 50.f, 45.f, 6.f, 0.6f,  0.f },
\t\t{ TEXT("3 照準へ舵・速い"),        3, 0.18f, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },
\t};
\tinline int32 AimSetCount() { return UE_ARRAY_COUNT(AimSets); }
\tconstexpr int32 AimDefault = 2;
\tinline const float AimSensSteps[] = { 0.6f, 0.8f, 1.0f, 1.25f, 1.6f };   // 感度の段（確認部屋のキー 0）。組の SensDeg × これ
\tconstexpr int32 AimSensStepDefault = 2;
\tconstexpr float AimArmPitchMaxDeg = 2.f;   // アーム（カメラの位置）が上を向く限り。これより上はカメラだけが見上げる（アームが床へ潜らない）

'''
s = s.replace(ANCHOR, NEW + ANCHOR)
wr(P, s, crlf)
print("ok", len(s))
