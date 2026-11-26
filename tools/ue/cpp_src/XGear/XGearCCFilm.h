// XGearCCFilm — 紹介映像（序章）の UE 撮影の口（docs/95・F2・Ric 2026-11-27）。🔴 撮影用 = 試合の動きと設定には触れない。
//   口 xgear.CCFilm <撮影の台本のファイル>（ECVF_Cheat = 出荷の版では入らない）が空の間は 1 行も走らない（Tick の頭で返る）。
//   台本 = tools/film/shots/<カット>.txt（カメラの道・長さ・その撮影の間だけ流す命令・隠す類）。出力 = 台本の out（Saved/FilmShots/<カット>/<名前>_0000.png …）。
//   固定の刻み（起動の引数 -UseFixedTimeStep -FPS=24）で 1 フレーム = 1 枚（描画の速さに依らない）。動画にするのは外の道具（tools/film/film_run.py → ffmpeg）。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearCCFilm
{
	void Tick(UWorld* W, float Dt);   // AXGearCCGameMode::Tick の盤面の見えを配った後から呼ぶ
}
