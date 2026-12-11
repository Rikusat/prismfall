XGEAR_HUD_chibi_v5 (2026-12-11) - chibi mech portraits that pass THROUGH the diamond frame. Replaces v1-v4 (do not use them).
Ric 2026-12-11 20:59 (starting from v4_final): "do not cut parts - the whole mech is shown. The diamond frame lies over the rear of the mech (frame in front),
  and on the mouth side the frame is seen behind. So the mech looks like it is passing through the frame."

Two layers per role, both 384 x 384 RGBA, drawn at the same position and size:
  XGEAR_HUD_chibi_<role>_base.png  = the WHOLE mech (never cut) over a dark background (#03040b) that fills the diamond. Outside the diamond: only the mech.
  XGEAR_HUD_chibi_<role>_front.png = the front (nose / mouth) half of the mech only. Transparent everywhere else.
Draw order: base -> the team-colour diamond frame line (on the diamond edge) -> front.
  Result: the frame line is drawn over the rear half of the mech and under the front half.
Geometry: the diamond is centred in the 384 canvas, corners at (192,64) (320,192) (192,320) (64,192) = a 256 diamond. The mech may reach the canvas edge (64 px outside the diamond).
Sizing: scale the canvas so that the DIAMOND has the size you want (diamond size = canvas size x 2/3). Leave room for the mech outside the diamond, or let it overlap neighbours; report collisions.
Front side (the split goes through the diamond centre, across this direction, 5 px feather):
  assault  = lower left (nose)
  defender = down (the front spike; the shield wings and the spire are the rear, under the frame). The mech is moved up 42 px (as v4).
  support  = lower left (front blades)
  operator = lower right (nose); the camera head is on the rear side
  jammer   = MIRRORED (faces right) - lower right (nose)
Contrast: saturation x1.22 and an S-curve on brightness; dark background inside the diamond. Scale: the mech's longer side = 1.25 x the diamond width.
Where to show: ally list, own player panel, kill log, ally name plates. Enemy head marks and the respawn-ring mark keep the v5 diamond role marks (the HUD_match_parts v5, not this pack).
ref/: the source sheet, the check image (blue / red frames, 140 / 48 / 34 px on dark and bright pink), the scripts.
