# LongRun coverage args

Harness-only flags for `AsteroidsGoneRogue.EditorTools.LongRun.Run`. Absent flags keep the previous defaults. Daily and mutators are out of scope. Credits are earned in play. There is no `-testCredits`.

Unity 6000.6, GPU, no `-nographics`. Example prefix:

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile -
```

## Args

| Arg | Values | Default |
| --- | --- | --- |
| `-targetWave` | 1–80 | unset (clock only) |
| `-longRunMinutes` | 1–720 | 30, or 90 when `-targetWave` is set |
| `-seed` | ≥0 | unset |
| `-resumeAfterWorld` | 0–7 | 1 |
| `-resumeAfterMinutes` | 0–720 | 0 |
| `-longRunOut` | path | `Captures/LongRun` |
| `-ship` | `arrow` `dart` `anvil` | unset (keep current ship) |
| `-difficulty` | `easy` `normal` `hard` | unset (existing Normal chooser) |
| `-weapon` | `bolt` `spread` `twin` `pierce` `rail` | unset |
| `-utility` | `none` `seeker` `ricochet` `seeker,ricochet` | `none` |
| `-weaponSchedule` | `off` `wave` `seconds:N` | `off` |
| `-buyPlan` | `buyall` or ordered comma list | unset (legacy 7-item shop) |
| `-boonPlan` | `first` `random` or preference list | `first` (left card) |
| `-longRunProfile` | `[A-Za-z0-9_-]{1,40}` | per-run empty `profile/` dir |
| `-longRunProfileReset` | flag | off; requires `-longRunProfile` |
| `-menuCheck` | `first-run,skip-tutorial,menus,pause,gameover,quit` | unset |
| `-unlockShips` | `dart`, `anvil`, `dart,anvil`, or `all` | unset |

Buy tokens: catalog ids (`Pierce`, `SpreadBolt`, …), `id:mk2`, `doctrine:lance|barrage|hunter`, `HullRepair`, `ShieldRefill`, `ExtraLife`, `Bank`, `Bay:Amber|Steel|Cyan|AmberTrail|StartShield|PickupReach`, `Legacy:credits|discount|shield|hull[:1-3]`.

Boon tokens: `fire`, `move`, `hull`, `credits`, `rail`, `shard`, `resist`, `shield`, `utility`.

## Profile isolation

Live `run_save.json` / `meta_save.json` stay in `persistentDataPath`. The harness copies them to `<run>/backup` and hash-checks the copy before play. `AGR_LONGRUN_PROFILE` redirects `RunSaveStore` to the test profile dir. Live PlayerPrefs are captured to `<run>/backup/prefs.json` and the `prefs-unrestored.txt` marker is written. A named profile lives under `Captures/LongRun/profiles/<name>/` and keeps `prefs.json` plus the redirected save files so Dart/Anvil unlocks carry across runs. Fresh named profiles clear the watched keys after the live backup. At the end the named prefs are snapshotted, then live prefs are restored and verified. If backup or restore cannot be verified, the run fails closed.

## Five coverage runs

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -seed 48048 -targetWave 25 -longRunProfile cov1 -longRunProfileReset -ship arrow -difficulty normal -weapon bolt -utility none -weaponSchedule wave -buyPlan Pierce,doctrine:lance,Rail,OverchargeLance,TwinGuns,NoseHardpoint,NoseUpgrade02,NoseUpgrade03,Overcharger,Pierce:mk2,Rail:mk2,OverchargeLance:mk2,TwinGuns:mk2,NoseHardpoint:mk2,NoseUpgrade02:mk2,NoseUpgrade03:mk2,Overcharger:mk2,Bank -boonPlan fire,hull -resumeAfterWorld 1
```

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -seed 48048 -targetWave 15 -longRunProfile cov1 -ship dart -difficulty easy -weapon spread -utility ricochet -weaponSchedule wave -buyPlan Ricochet,doctrine:barrage,FlakFeed,Storm,RapidFire,EngineUpgrade02,EngineUpgrade03,Afterburner,Ricochet:mk2,FlakFeed:mk2,Storm:mk2,RapidFire:mk2,EngineUpgrade02:mk2,EngineUpgrade03:mk2,Afterburner:mk2,SpreadBolt:mk2,Legacy:credits:1,Legacy:discount:1,Legacy:shield:1,Legacy:hull:1,Bay:StartShield,Bay:PickupReach,Bay:PickupReach -boonPlan shield,credits -resumeAfterWorld 0
```

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -seed 48048 -targetWave 15 -longRunProfile cov1 -ship anvil -difficulty hard -weapon twin -utility seeker,ricochet -weaponSchedule wave -buyPlan ShieldCell,ShieldCell,ShieldMatrix,Seeker,doctrine:hunter,SeekerCadence,TwinSeek,BodyUpgrade01,BodyUpgrade02,ShieldCell:mk2,ShieldMatrix:mk2,Seeker:mk2,SeekerCadence:mk2,TwinSeek:mk2,BodyUpgrade01:mk2,BodyUpgrade02:mk2,TwinGuns:mk2,ShieldRefill,HullRepair,ExtraLife,Bay:Amber,Bay:Steel,Bay:Cyan,Bay:AmberTrail,Legacy:credits:2,Legacy:discount:2,Legacy:shield:2,Legacy:hull:2 -boonPlan utility,rail -resumeAfterWorld 2
```

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -seed 48048 -targetWave 1 -longRunProfile cov4 -longRunProfileReset -difficulty easy -menuCheck first-run,menus,pause -resumeAfterWorld 0
```

```
Unity.exe -batchmode -projectPath . -executeMethod AsteroidsGoneRogue.EditorTools.LongRun.Run -logFile - -seed 48048 -longRunProfile cov5 -longRunProfileReset -difficulty normal -menuCheck skip-tutorial,gameover,quit -resumeAfterWorld 0 -longRunMinutes 8
```

Runs 2 and 3 reuse profile `cov1` so Dart, Anvil, Bay, and Legacy carry over. Real income may leave later buys logged as failed for lack of credits.

## Test-profile ship unlock

`-unlockShips dart,anvil` (also `all`, `dart`, or `anvil`) sets the Dart and/or Anvil bits in the isolated profile `meta_save.json` `UnlockMask` after the live save backup and after `AGR_LONGRUN_PROFILE` points at that profile. It does not grant credits and does not change gameplay rules. Runs 2 and 3 can then start Dart or Anvil directly.

The flag fails closed: if profile isolation is not active, or `AGR_LONGRUN_PROFILE` is not the isolated profile directory, the run refuses, logs `-unlockShips refused`, and exits. It writes only inside the isolated profile directory. Live `run_save.json`, live `meta_save.json`, and PlayerPrefs are not written. The existing live backup and hash check stay in place.
