## 直し 1 の UE の確かめ（s3_cap1 = ビルド s3_build4・盤面 B・試合 180 秒・終盤 90 秒・bot・xgear.CCSoundLog 1）

- 経路が通った行 = `[CC-SOUND-CAP]`（持ち主が替わるたびに 1 行・どの音を鳴らしたか）。自分 = チーム 0。
- 🔴 自分の側 → 中立（0 → −1）= **cap_lost** 3 回（コア 1・サブ 2）/ 相手の側 → 中立（1 → −1）= **cap_neutral** 2 回 / 中立 → 相手（−1 → 1）= cap_lost / 中立 → 自分（−1 → 0）= cap_taken。
- 試合の終わり: 第 3 段の資産 64 / 64・第 3 段の資産で鳴らした数 723・前の段へ落ちた数 0。

```
[CC-SOUND-CAP] サブ 0 持ち主 -1 → 0（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_taken
[CC-SOUND-CAP] サブ 1 持ち主 -1 → 1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] コア 持ち主 -1 → 1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] コア 持ち主 1 → -1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_neutral
[CC-SOUND-CAP] コア 持ち主 -1 → 0（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_taken
[CC-SOUND-CAP] サブ 0 持ち主 0 → -1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] サブ 0 持ち主 -1 → 1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] コア 持ち主 0 → -1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] コア 持ち主 -1 → 1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] サブ 1 持ち主 1 → -1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_neutral
[CC-SOUND-CAP] サブ 1 持ち主 -1 → 0（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_taken
[CC-SOUND-CAP] サブ 1 持ち主 0 → -1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND-CAP] サブ 1 持ち主 -1 → 1（自分 0・口 xgear.CCSfxCapNeutral 1）= cap_lost
[CC-SOUND] 試合の終わり: 第 3 段（口 xgear.CCSfxSet 3）: 資産 64 / 64（版つき 16 / 16・読んだ 32.7 ms・読んだ）｜ 第 3 段の資産で鳴らした数 723（種類 33 / 64）・前の段へ落ちた数 0・版ごと a=402 b=167 c=154
[CC-SOUND] 試合の終わり: 第 3 段の音ごと｜ shot_assault=240 hit_dealt=109 hit_taken=56 kill=4 killed=4 crystal_break=33 stunned=3 sealed=1 impact=4 ray_warn=3 ray_land=3 boost=46 cap_tick=19 cap_taken=3 cap_lost=8 endgame_warn=1 bridge=1 countdown
```
