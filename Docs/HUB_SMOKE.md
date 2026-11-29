# Hub-open smoke — Asteroids gone rogue 0.44 steam-slice

Short checklist for Unity Hub / Speltest on `main`. No VR/XR Continue dialog.

## Open

1. Unity Hub → **Add** this folder (`Assets/`, `Packages/`, `ProjectSettings/`).
2. Unity **6000.6.0f1** (Hub may offer a newer 6000.6 patch — fine).
3. Project opens **without Continue** (manifest has no `modules.vr` / `modules.xr`, no Input System, no TMP).
4. Open `Assets/Scenes/Play.unity` (also in File → Build Settings).
5. Press **Play**. Console: `ArtImport: 98/98 Play Mode FBX ready` (`Ship_Dart` and `Ship_Anvil` are in that warmed list with `Ship_Hero`).

## Hangar

- First-flight card on first session (Got it / Start Wave / B).
- Shop left, LOADOUT preview right (diagonal cam, idle spin). WAVE CLEAR strip under the top bar; NEXT WAVE full-width left column; shop 3 columns share cell height. Hint row is screen-bottom only.
- D-pad **and** LS move Start Wave / Continue ↔ hull 4-col ↔ weapons ↔ defense (ghost preview on LOCKED) **and** Easy/Normal/Hard, Settings gear, Credits, Got it. **Down moves down.** Language, mute, music, and SFX live in the Settings panel.
- **A** confirm, **B** back, **Start** pause. Focus-ring on pad-selected shop rows. D-pad is **not** fly (not aliased onto Horizontal).
- HUD plates (`HudPlate` / `HealthRack`) share surface `#0E1520` @ 0.72 + primary header rules. Fail = danger header; wave-clear / win = primary. Abort = danger-tint.
- Settings language chips: inactive desat 40%, selected secondary ring, pad focus-ring.
- HUD: Session highscore + Best. ACHIEVEMENTS ladder under medals.
- Difficulty (Easy/Normal/Hard) + Settings gear + Credits. Language and mute are inside Settings.

## Play

- Wave 1 → 5 is the **World 1 loop**. Clear wave 5 (Brute) → **SECTOR CLEAR** + HIT07, then the run continues. Hard Clear is World 7 wave 35 on Hard. Play continues past that into the loop (wave 36 is World 8).
- Dual-fire: **RT** primary, **LT** utility (independent CD). Empty utility = HUD **empty**, no crash. After wave 1: buy Seeker → hold LT.
- Abort (Esc / Start) if a rock strands. HEALTH rack + lives stay on.
- Death with lives left = respawn + LIFE LOST (session score visible). 0 lives = SHIP LOST + **RETRY · NEW RUN**.
- Extra-life heart: `powerUp7` pickup / `phaserDown3` miss. MissionPlausible mix **0.65**.

## Store F12

Play Mode: **F9** cycles every ShotId (including `06_rail_charge`), **F12** PNG → `Docs/StoreCaptures/out/`. Menu **Asteroids gone rogue → Store Captures** (named poses + Cycle pose). See `Docs/StoreCaptures/README.md`. Capsule amber `#D4A04A`, 3/4 `Ship_Complete`. PNGs are captured at Hub-smoke, not in repo.

Repo checks (no Editor): `python3 Tools/validate_week1_project.py` and `python3 Tools/test_week1_logic.py`. The validator's layer gate (shader ZTest, overlay queue, whitelist, dome depth) is `Tools/layer_gate_check.py`. Capture runs the same rules per scene. See `Docs/0.48/LAYER_GATE.md`.
