// XGearPerf — v53 §1a: **性能の帰属**（カテゴリ別 A/B）と**床（最低 fps）の発生条件**
//
// 正典 = docs/52 §1a。「推測で最適化しない」。まず**どこに時間が消えているか**を数字で示す。
//
// なぜ「全ラン平均」でも「窓平均（[PERFW]）」でも足りないか:
//   ① 平均は**床を隠す**（v29 baseline avg 12.7ms なのに Ric 体感「とても重い」= 犯人が平均でない）。
//      → [PERFFLOOR] = 最悪フレームを**発生時の文脈込み**で記録する（何が何体居たときに落ちたか）。
//   ② 窓平均は「重い」とは言えても「**何が**重い」を言えない。
//      → [PERFCAT] = カテゴリを **3s ずつ ON/OFF** して**対にして**比べる。
//        対（ペア）にするのは、シーンが時間とともに変わる（湧きが増える・巣が収斂する）ため —
//        別ランどうしの比較は交絡するが、隣り合う 3s どうしなら差はほぼカテゴリだけになる。
//
// 🔴 これは**計測専用**であり、ゲームの挙動・判定・経済には一切触れない（docs/52 §0a 不可侵）。
//   - 起動は `xgear.PerfCat 1` の明示指定のみ。既定 0 = 何もしない（Ric の実走は一切変わらない）。
//   - カテゴリ OFF は**描画の可視性だけ**を落とす（当たり判定・AI・スコアは不変 = R-3 を崩さない）。
//   - 復帰は**元の可視性を記録して厳密に戻す**（「一律 true で戻す」は、消灯中の軌跡や
//     割れたバルーンのような**本来隠れているもの**を復活させる = 計測が世界を壊す）。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearPerf
{
// 毎 Tick（AXGearGameMode::Tick）から呼ぶ。Section = 区間名（幕 = "開拓"/"群雄"/"王の刻"）。
XGEAR5_API void Tick(UWorld* World, float DeltaSeconds, const TCHAR* Section);

// ラン終了時（[SMOKE] end / EndPlay）に呼ぶ。帰属表・床の一覧・区間別集計を出す。
XGEAR5_API void Report(UWorld* World);

// HUD カテゴリの OFF スロット中だけ true（AXGearHUD::DrawHUD が早期 return するため）
XGEAR5_API bool IsHudSuppressed();

// 🔴 計測器そのものが作ったヒッチを「床」に数えない（v53 実測で踏んだ）。
//   [PERFFLOOR] の上位が **スクリーンショット取得**（FScreenshotRequest = 400ms 級）で
//   埋まっていた。それは**ゲームの床ではなく計器の床**である。
//   呼ぶ場所 = スクショ要求の直後 / 帰属ハーネスが可視性を触った直後。
//   除外件数は必ずレポートに出す（黙って除外すると「床が良くなった」と嘘をつける）。
XGEAR5_API void NoteArtifact(const TCHAR* Why, float SuppressSec = 0.6f);
}

// 🔴 v53 §5: **一括ロールバック**。`xgear.V53 0` で v53 の見え／軽量化の全施策を v52 相当へ戻す。
//   （計測系 [PERFW]/[PERFCAT]/[PERFFLOOR] は観測であって施策ではないので本ゲートの対象外 —
//     観測を消すと「戻した状態が v52 と一致する」ことすら測れなくなる）
XGEAR5_API bool XGearV53();
