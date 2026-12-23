# Long run (Speltest)

DO NOT MERGE. This is a test-only Editor harness. It is not a player build, and none of it has been verified by running Unity in this change. Autopilot does not test human fun.

## Command

From the project folder, Unity 6000.6, with a GPU (do not pass `-nographics`).

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -longRunMinutes 3 -seed 48048
```

`-longRunMinutes` defaults to 30 and accepts 1–720. With `-targetWave` and no `-longRunMinutes`, the budget is 90 minutes. `-seed` calls `Random.InitState` before each wave start and does not make the run a daily. `-resumeAfterWorld` defaults to 1. `-resumeAfterMinutes` defaults to 0. `-longRunOut` is an optional parent; each run still writes `Captures\LongRun\<yyyyMMdd-HHmmss>\`.

`-targetWave 10` ends when 10 waves have been cleared through normal transitions (the wave index advances past 10). That result can be PASS before the clock ends. It is not PASS if a diagnostic flag is set.

`-diagnosticInvulnerable` is a labelled diagnostic. The harness does not write hull, shield, or invulnerability. The verdict is `DIAGNOSTIC` (exit 3), never PASS.

`-startWorld N -startWave M -loadout <preset>` marks the run as skipped start. This branch has no start-at-wave control (PR #163 is not included), so the request is recorded and not applied. The verdict says `skipped start` and is `DIAGNOSTIC`, never PASS. A run without those flags says `natural`.

`-menuProbe` is the only path that calls `StartWave` after game over, and only when continue is absent. The level-10 command does not pass it.

The autopilot flies only through the existing move, aim, and fire axes, plus the utility button while a body is inside its keep distance. It sees objects inside the gameplay camera viewport and uses their observed motion. Perception delay is 220 ms. A new stick is held for at least 200 ms. Distances on the stick are surface gaps: center distance on the XZ plane minus the visible collider radius. The play line says `metric=surface` and also logs `center=`. A bolt with only one sample is given 16 m/s along the shooter-to-bolt direction, or toward the ship when no shooter is in view. A closing bolt becomes `evade=sidestep-shot` even inside a shooter standoff, and it outranks contact unless that body will arrive sooner. Contact starts when the surface gap is inside 6 m, or sooner when the observed closing speed would arrive inside 1.05 s. A fast Scout or Swarmling is met with a lateral strafe and fire, not a straight retreat. Standoff is only for Scout, Drone, Gunner, Bomber, Sniper, and a WorldGuardian. Rocks are contact only. Aim uses a threat score, logged as `prio=<type> score=<n> runner=<type>:<n>`. A WorldGuardian outranks asteroids unless an asteroid is an imminent collision. Patrol runs only when the viewport has no body and no incoming shot. It does not write transforms, bodies, health, or credits.

A visible run also appends to `Captures/Preflight/longrun10_latest.log` and a timestamped copy next to it. The summary names that path. For the first 10 seconds of each wave it writes `frames/t<time>_w<wave>_f<frame>.png` (ScreenCapture when a window is open, at most 100 frames) and `motion.txt` with the camera, the ship, and any body that jumps more than 6 m in one frame.

`Cleared waves` on a previous build was the current attempt only. A new run after game over sets the wave index back to 1, so the counter dropped even though the highest wave reached stayed at 9. The summary now prints highest wave reached, waves cleared this attempt, and waves cleared best. The level line says all three. Best cleared is what `-targetWave` compares.

Hangar purchases, Continue, and New run Yes/No are Confirm, Cancel, Start, and d-pad nav through `GamepadInput`, the same reads the hangar already uses. A Confirm that should press the focused button also sends the EventSystem submit, because batch mode cannot toggle the Input Manager `Submit` button. The harness does not call `ConfirmFirstStart`, `TryBuy`, `StartWave`, or `AcceptContinue`.

Game over does not offer Continue. `FailRun` sets `PendingContinue = null` and deletes the run. That is the game's rule, not a missing harness wait. Continue is only for a parked save.

## Level 10 command

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -targetWave 10 -seed 48048
```

## Arena Lift W1–W3 command

One combined verification run through World 3. The summary adds `## Arena Lift` with ArtImport status, fuel-cell, vent, and ring metrics. ArtImport counts unique asset names, so Resume cannot inflate `9 / 9`. Max vents active at once is a time sweep of `vent_cycle` pairs in `phase == 2`. Boost time is the sum of `boost` enter/exit pairs, including decay, and an open interval is closed at wave or run end. W1 reports fuel-cell kills and the share of World 1 enemy kills caused by cells. W2 reports vent kills and the share of World 2 enemy kills caused by vents. W3 reports boost activations, boost seconds, and spawns inside the reactor pillar. Named frames: `arena_w1.png`, `arena_w2.png`, `arena_w3.png`, `fuel_w1.png`, `vent_w2.png`, `ring_w3.png`, plus the existing WorldGuardian phase shots. `fuel_w1.png` is taken while a live fuel ring sits on the floor. WorldGuardian fights also write `boss_w{n}_phase2_settled.png` and `boss_w{n}_phase3_settled.png` about 0.5 s after `boss_stagger_end` for that phase. Waves 7, 9, and 10 write `vent_wavestart_w{wave}_f0.png`, `_f1`, and `_f2` on the first playing frame and about 0.2 s and 0.5 s later. Cell and vent enemy hits and kills are counted from damage at `ApplyBlast` and `TickDamage`. The pilot keeps out of the World 3 reactor (`r = 6.5m`) with move input only.

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -targetWave 15 -seed 48048
```

To watch the same run in a window, omit `-batchmode` and do not pass `-nographics`. The autopilot, logs, and `-targetWave` / `-seed` handling are the same. Unity quits when the summary is written.

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -targetWave 10 -seed 48048
```

From an open Editor, the menu `Tools/LongRun/Run L10 Visual` enters Play mode on `Play.unity` with target wave 10 and seed 48048. It exits Play mode at the end and leaves the Editor open with the summary on disk. It does not change `timeScale` and it does not hide the gameplay camera.

Diagnostic commands, not balance runs:

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -diagnosticInvulnerable -longRunMinutes 3 -seed 48048
```

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -startWorld 1 -startWave 10 -loadout starter -longRunMinutes 3 -seed 48048
```

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -menuProbe -longRunMinutes 3 -seed 48048
```

## OK line

A successful attach logs exactly one line of this form:

```
LongRun death recorder recording ok attempt=1 isPlaying=True frameCount=<n> sceneLoaded=True
```

`attempt=1` is the first real attach. `frameCount` is at least 10 frames after play mode began. Waiting for play mode, a loaded scene, `GameSession`, and those frames does not spend an attempt. That wait is bounded by `BootLimitSeconds` (45) and faults as `play not ready`. There must be no `budget-exhausted` line after this OK line.

## Abort and fault strings

Each of these is logged as `LongRun FAIL: ...` and copied to `summary.md` `Fault` when the run ends.

| String | Meaning |
| --- | --- |
| `play not ready` | Still waiting for play mode, a loaded scene, `GameSession`, or 10 frames after play began when the 45 s boot limit expires. No attach was attempted. |
| `LongRun recorder diag component null` | Cached recorder reference is missing. Logged once. |
| `LongRun recorder diag destroyed (Unity-null but C# ref alive)` | The cached Unity object was destroyed. |
| `LongRun recorder diag Recording=false` | The recorder exists but `OnEnable` has not marked it recording, even after a disable/enable. |
| `LongRun recorder diag host object changed` | The recorder's game object is not the cached host. |
| `LongRun recorder diag active scene changed` | The active scene name changed. Re-arm does not spend an attempt. |
| `LongRun recorder diag domain reload occurred` | The static generation counter reset while the saved generation did not. Re-arm does not spend an attempt. |
| `play mode did not start` | Editor play mode never became active within 45 s. |
| `GameSession missing` | Play mode is up, but `GameManager` or `GameSession` is still missing after 45 s. |
| `found=null attempt=<n> isPlaying=<bool> frameCount=<n> sceneLoaded=<bool>` | No host object could be created for the recorder. |
| `found-not-recording attempt=...` | A recorder exists, re-enable did not set `Recording`, or the new component is not recording. |
| `addcomponent-null attempt=...` | `AddComponent<LongRunDeathLog>()` returned null. |
| `addcomponent-exception:<message> attempt=...` | `AddComponent` threw. |
| `budget-exhausted attempt=<n> ...` | Two failed attach attempts were already recorded. `ProbeTries` is reset only at `Run` start. |
| `continue offer missing` | Save/quit/resume reloaded without a continue offer. |
| `diagnostics failed` | A life was lost and no `death-*.txt` was written, or a native error came from this harness. |
| `state file missing` | The harness state file disappeared. Exit 1. |
| `-backup <path> is required` | `RestorePrefs` was started without `-backup`. |
| `unrestored PlayerPrefs marker` | `Captures\LongRun\prefs-unrestored.txt` still exists, so `Run` refuses to start. |
| `PlayerPrefs restore mismatch` | `RestorePrefs` re-read did not match the backup. |
| `a long run is already active` | A second `Run` started while one is in progress. |
| `watchdog 60s` | A menu or hangar made no phase, credit, or focus progress for 60 s. |
| `watchdog no-combat-progress` | Playing for 90 s with no wave change, enemy or asteroid count change, or hull or shield change. Ship movement alone does not count. |
| `hangar input repeated without a phase change` | Confirm did not leave the hangar. `hangar-input.txt` lists the focus path. Start is pressed before this failure. A `credits` event records every credit change and the focused control. |
| `continue offer missing after game over` | The game-over continue step waited out its 20 s timeout. |

A resume field mismatch is also stored in `Fault` and logged as a resume `FAIL`. A save or prefs hash mismatch sets `Fault` from the hash detail. A tick exception stores the exception text.

## Output files

`<run>\summary.md` — verdict, times, world, wave, purchases, deaths, resume, save and prefs result, frametime, native error counts, progression (`natural` or `skipped start`), and `Fault`.

`<run>\summary.json` and `<run>\summary.txt` — the same verdict plus one row per sub-goal: `watchdog`, `level-10`, `life-loss`, `invulnerable`, `skipped-start`, `resume`, `game-over-continue`, `new-run`, `purchases`, `prefs`. Each row is `PASS`, `FAIL`, `INCOMPLETE`, or `DIAGNOSTIC`, and a reason. `DIAGNOSTIC` is never a balance PASS.

`<run>\life-loss.txt` — one line per life loss: nearest threat, distance, whether that threat was in the delayed perception buffer, maneuver, projectile name, and observed speed.

`<run>\log-tail.txt` — last 64 KB of `events.jsonl`, written when the 60 s watchdog trips. Repeated error lines are dropped for 2 s. `events.jsonl` stops growing at 20 MB.

`<run>\events.jsonl` — transitions, purchases, credits, lives, errors, and boss observations. Boss kinds are `boss_spawn` (name, max HP), `boss_phase` (phase, HP%), `boss_stagger_start`, `boss_stagger_end` (duration), `boss_hp` (hp, HP%, at most 10 per second and about once a second), `boss_attack` (attack id and name, phase, `during_stagger`), and `boss_death` (fight duration). The harness reads boss fields. It does not write them.

`<run>\summary.md` — verdict block, then one section per boss (`## Bosses`): spawn time, phase-change time and HP%, stagger durations, attacks started during stagger, whether HP stopped at the gate (phase 2 clamps to 20% HP, phase 3 clamps to 1 HP), phase 3 attack order (`R2 A2 G A` on Normal and Hard), death time, fight duration, and a PASS/FAIL line for stagger length, attacks in stagger, the HP gate, and phase order. Written at the end of the run next to `events.jsonl`.

`<run>\shots\` — PNG at each transition and error, cap 200. World cameras only. `boss_hp` does not take one of these shots.

`<run>\frames\` — glance frames for the first 10 seconds of each wave, plus boss-wave frames: `boss_w<world>_phase<n>.png` at each phase change, `boss_w<world>_stagger_mid.png` about 0.5 s into the stagger, `boss_w<world>_bar_phases.png` once the boss bar and its phase ticks are visible, and `boss_w<world>_cadence_<nn>.png` every 2 seconds.

`<run>\profile\` — the only directory `RunSaveStore` writes during the run.

`<run>\backup\manifest.txt` — SHA-256 of the live save files from before play (`ABSENT` if missing).

`<run>\backup\prefs.json` — full watched key set, including keys that were absent, plus `count` and `checksum`. One JSON array. A missing `]` or `}`, or trailing garbage, is rejected before any prefs write.

`<run>\backup\prefs-verify.txt` — `MATCH` or `MISMATCH` per key, then `RESULT MATCH` or `RESULT MISMATCH`.

`<run>\death-NN.txt` — last 100 physics steps and at most 8 threats, written on each life loss.

`<run>\damage.log` — each damage attempt with `t`, `frame`, `step`, and `wave`.

`<run>\waves.txt` — build summary and a `Random.state` digest that does not draw.

`Captures\LongRun\prefs-unrestored.txt` — crash marker. It holds the absolute path of `prefs.json`. It is removed only when every key is `MATCH`.

## RestorePrefs

Do not start another long run while the marker exists. From the project folder, pass the path inside the marker:

```
"C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe" -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.RestorePrefs -logFile - -backup Captures\LongRun\<yyyyMMdd-HHmmss>\backup\prefs.json
```

Exit 0 and `RESULT MATCH` means the keys match the backup and the marker was removed. Exit 1 leaves the marker in place and does not treat the restore as done. Do not copy `<run>\profile` back over Wagge's saves. Compare the live `run_save.json` and `meta_save.json` files with `backup\manifest.txt`.

## Verdict

Exit `0` PASS, `1` FAIL, `2` INCOMPLETE, `3` DIAGNOSTIC. The log line is `LongRun verdict=PASS|FAIL|INCOMPLETE|DIAGNOSTIC`.

A `-targetWave` run can PASS when that many waves are cleared, the resume and prefs checks pass, and no diagnostic flag is set. The 30 minute clock rule still applies when `-targetWave` is omitted. An early death is INCOMPLETE, never PASS. A diagnostics failure or a watchdog is FAIL. Invulnerable mode and skipped start are DIAGNOSTIC, never PASS.

PASS requires the time budget, wave at least 2, no early game over, a completed resume with matching fields, untouched live save hashes, and a prefs `MATCH`. An early death is INCOMPLETE, never PASS. A diagnostics failure is FAIL.

Frame samples use `realtimeSinceStartup` while the phase is Playing. `Playing seconds` and `Frame sum seconds` are both seconds. Avg, p95, p99, and max are milliseconds. A frames/s line is the batchmode player loop, not display FPS.

None of this has been executed in Unity for this document update.
