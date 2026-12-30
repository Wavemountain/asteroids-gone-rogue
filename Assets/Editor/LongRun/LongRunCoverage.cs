using System;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using AsteroidsGoneRogue;

namespace AsteroidsGoneRogue.EditorTools
{
    /// <summary>
    /// Coverage driver for LongRun. Reads game state and presses the same
    /// Confirm, Cancel, Start, d-pad, fire, and utility the player uses.
    /// Does not grant credits, write unlocks, or call purchase APIs.
    /// </summary>
    public static partial class LongRun
    {
        static readonly string[] CoverageBuy = new string[LongRunArgs.BuyCap];
        static int _coverageBuyCount;
        static int _coverageBuyAt;
        static readonly string[] _boonPrefs = new string[LongRunArgs.BoonCap];
        static int _boonPrefCount;
        static readonly string[] _menuSteps = new string[LongRunArgs.MenuCap];
        static int _menuStepCount;
        static int _menuStepAt;
        static int _menuSub;
        static int _walkTries;
        static string _walkWant = string.Empty;
        static int _walkDir;
        static float _railHoldAt = -1f;
        static bool _railHolding;
        static float _weaponAt = -1f;
        static int _weaponWave = -1;
        static int _cycleTries;
        static bool _cycleNoted;
        static int _lifeCauseMatch;
        static int _lifeCauseMiss;
        static int _lifeCauseUnknown;
        static string _pendingBuy = string.Empty;
        static int _pendingPrice;
        static int _pendingBefore;
        static bool _coverageReady;
        static int _firstLangToggles;
        static int _settingsRow;
        static bool _pauseOpened;
        static float _gameOverAt = -1f;
        static bool _quitLogged;

        static bool CoverageActive(LongRunState state)
        {
            return state != null && state.Coverage != 0;
        }

        static void RehydrateCoverage(LongRunState state)
        {
            if (state == null || state.Coverage == 0)
            {
                return;
            }

            if (_coverageBuyCount == 0 && state.BuyPlan.Length > 0)
            {
                string[] items;
                string buyError;
                if (LongRunArgs.ParseBuyPlan(state.BuyPlan, out items, out buyError))
                {
                    _coverageBuyCount = items.Length;
                    for (int index = 0; index < items.Length; index++)
                    {
                        CoverageBuy[index] = items[index];
                    }
                }
            }

            _coverageBuyAt = state.BuyAt;
            if (_menuStepCount == 0 && state.MenuCheck.Length > 0)
            {
                string[] steps;
                string menuError;
                if (LongRunArgs.ParseMenuCheck(state.MenuCheck, out steps, out menuError))
                {
                    _menuStepCount = steps.Length;
                    for (int index = 0; index < steps.Length; index++)
                    {
                        _menuSteps[index] = steps[index];
                    }
                }
            }

            if (_boonPrefCount == 0 && state.BoonPrefs.Length > 0)
            {
                string policy;
                string[] prefs;
                string boonError;
                if (LongRunArgs.ParseBoonPlan(state.BoonPrefs, out policy, out prefs, out boonError))
                {
                    _boonPrefCount = prefs.Length;
                    for (int index = 0; index < prefs.Length; index++)
                    {
                        _boonPrefs[index] = prefs[index];
                    }
                }
            }
        }

        static void ApplyCoverageArgs(LongRunState state, out string error)
        {
            error = string.Empty;
            _coverageBuyCount = 0;
            _coverageBuyAt = 0;
            _boonPrefCount = 0;
            _menuStepCount = 0;
            _menuStepAt = 0;
            _menuSub = 0;
            ResetFirstStart();
            ResetHarnessFixes();
            _walkTries = 0;
            _walkWant = string.Empty;
            _coverageReady = false;
            _lifeCauseMatch = 0;
            _lifeCauseMiss = 0;
            _lifeCauseUnknown = 0;
            _quitLogged = false;
            _cycleNoted = false;

            string shipText;
            if (TryArg("-ship", out shipText))
            {
                int ship;
                if (!LongRunArgs.ParseShip(shipText, out ship))
                {
                    error = "-ship needs arrow, dart, or anvil";
                    return;
                }

                state.ShipWant = ship;
                state.ShipSet = 1;
                state.Coverage = 1;
            }

            string diffText;
            if (TryArg("-difficulty", out diffText))
            {
                int grade;
                if (!LongRunArgs.ParseDifficulty(diffText, out grade))
                {
                    error = "-difficulty needs easy, normal, or hard";
                    return;
                }

                state.DiffWant = grade;
                state.DiffSet = 1;
                state.Coverage = 1;
            }

            string weaponText;
            if (TryArg("-weapon", out weaponText))
            {
                string weapon;
                if (!LongRunArgs.ParseWeapon(weaponText, out weapon))
                {
                    error = "-weapon needs bolt, spread, twin, pierce, or rail";
                    return;
                }

                state.WeaponWant = weapon;
                state.Coverage = 1;
            }

            string utilityText;
            if (TryArg("-utility", out utilityText))
            {
                string utility;
                if (!LongRunArgs.ParseUtility(utilityText, out utility))
                {
                    error = "-utility needs none, seeker, ricochet, or seeker,ricochet";
                    return;
                }

                state.UtilityWant = utility;
                state.Coverage = 1;
            }

            string scheduleText;
            if (TryArg("-weaponSchedule", out scheduleText))
            {
                string kind;
                int seconds;
                if (!LongRunArgs.ParseSchedule(scheduleText, out kind, out seconds))
                {
                    error = "-weaponSchedule needs off, wave, or seconds:N";
                    return;
                }

                state.WeaponSchedule = kind;
                state.WeaponSeconds = seconds;
                state.Coverage = 1;
            }

            string buyText;
            if (TryArg("-buyPlan", out buyText))
            {
                string[] items;
                string buyError;
                if (!LongRunArgs.ParseBuyPlan(buyText, out items, out buyError))
                {
                    error = buyError;
                    return;
                }

                _coverageBuyCount = items.Length;
                for (int index = 0; index < items.Length; index++)
                {
                    CoverageBuy[index] = items[index];
                }

                state.BuyPlan = buyText;
                state.Coverage = 1;
            }

            string boonText;
            if (TryArg("-boonPlan", out boonText))
            {
                string policy;
                string[] prefs;
                string boonError;
                if (!LongRunArgs.ParseBoonPlan(boonText, out policy, out prefs, out boonError))
                {
                    error = boonError;
                    return;
                }

                state.BoonPolicy = policy;
                _boonPrefCount = prefs.Length;
                StringBuilder prefJoin = new StringBuilder();
                for (int index = 0; index < prefs.Length; index++)
                {
                    _boonPrefs[index] = prefs[index];
                    if (index > 0)
                    {
                        prefJoin.Append(',');
                    }

                    prefJoin.Append(prefs[index]);
                }

                state.BoonPrefs = prefJoin.ToString();

                state.Coverage = 1;
            }

            string profileText;
            if (TryArg("-longRunProfile", out profileText))
            {
                if (!LongRunArgs.ProfileNameOk(profileText))
                {
                    error = "-longRunProfile needs a short name of letters, digits, _ or -";
                    return;
                }

                state.ProfileName = profileText;
                state.Coverage = 1;
            }

            if (HasArg("-longRunProfileReset"))
            {
                if (state.ProfileName.Length == 0)
                {
                    error = "-longRunProfileReset needs -longRunProfile <name>";
                    return;
                }

                state.ProfileReset = 1;
            }

            string unlockText;
            if (TryArg("-unlockShips", out unlockText))
            {
                int bits;
                string unlockError;
                if (!LongRunArgs.ParseUnlockShips(unlockText, out bits, out unlockError))
                {
                    error = unlockError;
                    return;
                }

                state.UnlockShipBits = bits;
                state.Coverage = 1;
            }

            string menuText;
            if (TryArg("-menuCheck", out menuText))
            {
                string[] steps;
                string menuError;
                if (!LongRunArgs.ParseMenuCheck(menuText, out steps, out menuError))
                {
                    error = menuError;
                    return;
                }

                _menuStepCount = steps.Length;
                StringBuilder joined = new StringBuilder();
                for (int index = 0; index < steps.Length; index++)
                {
                    _menuSteps[index] = steps[index];
                    if (index > 0)
                    {
                        joined.Append(',');
                    }

                    joined.Append(steps[index]);
                }

                state.MenuCheck = joined.ToString();
                state.Coverage = 1;
            }

            if (state.BoonPolicy.Length == 0)
            {
                state.BoonPolicy = "first";
            }

            if (state.WeaponSchedule.Length == 0)
            {
                state.WeaponSchedule = "off";
            }

            if (state.UtilityWant.Length == 0)
            {
                state.UtilityWant = "none";
            }
        }

        static string NamedProfileDir(string name)
        {
            return Path.GetFullPath(Path.Combine(Directory.GetCurrentDirectory(), "Captures", "LongRun", "profiles", name));
        }

        static void PrepareNamedProfile(LongRunState state)
        {
            if (state.ProfileName.Length == 0)
            {
                return;
            }

            string named = NamedProfileDir(state.ProfileName);
            if (!LongRunSaveGuard.ProfileIsIsolated(state.Live, named))
            {
                throw new IOException("named test profile is not isolated from " + state.Live);
            }

            if (state.ProfileReset != 0 && Directory.Exists(named))
            {
                Directory.Delete(named, true);
            }

            Directory.CreateDirectory(named);
            state.Profile = named;
            string prefsSnap = Path.Combine(named, "prefs.json");
            if (File.Exists(prefsSnap))
            {
                string detail;
                if (!LongRunPrefs.ApplySnapshot(prefsSnap, out detail))
                {
                    throw new IOException("test profile prefs apply failed: " + detail);
                }
            }
            else
            {
                LongRunPrefs.ClearWatched();
            }
        }

        static void PersistNamedProfile(LongRunState state)
        {
            if (state == null || state.ProfileName.Length == 0 || state.Profile.Length == 0)
            {
                return;
            }

            Directory.CreateDirectory(state.Profile);
            LongRunPrefs.CaptureSnapshot(Path.Combine(state.Profile, "prefs.json"));
        }

        static LoadoutState LoadoutOf()
        {
            PlayerLoadout loadout = UnityEngine.Object.FindAnyObjectByType<PlayerLoadout>();
            return loadout != null ? loadout.State : null;
        }

        static ShipController ShipOf()
        {
            return UnityEngine.Object.FindAnyObjectByType<ShipController>();
        }

        static bool CoverageMenu(LongRunState state, GameManager game, GameSession session)
        {
            if (!CoverageActive(state) || game == null || session == null)
            {
                return false;
            }

            SyncCoverageFirstStart(state, game.ShowDifficultyChooser);
            if (Time.realtimeSinceStartup - _menuPulseAt < 0.35f)
            {
                return true;
            }

            if (state.MenuCheck.Length > 0 && DriveMenuCheck(state, game, session))
            {
                return true;
            }

            if (game.ShowDifficultyChooser)
            {
                return DriveFirstStart(state, game, session);
            }

            if (game.BoonChoiceOpen)
            {
                return DriveBoon(state, game, session);
            }

            if (game.TutorialActive)
            {
                return false;
            }

            if (session.Phase != GamePhase.Hangar && session.Phase != GamePhase.WaveClear && session.Phase != GamePhase.Failed)
            {
                return false;
            }

            if (DriveMetaChoice(state, game, session))
            {
                return true;
            }

            if (state.DiffSet != 0 && DriveHangarDifficulty(state, game, session))
            {
                return true;
            }

            if (_coverageBuyCount > 0 && DriveBuyPlan(state, game, session))
            {
                return true;
            }

            if (DriveWeaponEquip(state, game, session))
            {
                return true;
            }

            return false;
        }

        static bool DriveWeaponEquip(LongRunState state, GameManager game, GameSession session)
        {
            LoadoutState loadout = LoadoutOf();
            if (loadout == null || state.WeaponWant.Length == 0)
            {
                return false;
            }

            FireMode want = FireMode.Bolt;
            UpgradeId id = UpgradeId.Pierce;
            bool primary = true;
            if (state.WeaponWant == "spread")
            {
                want = FireMode.Spread;
                id = UpgradeId.SpreadBolt;
            }
            else if (state.WeaponWant == "twin")
            {
                want = FireMode.Twin;
                id = UpgradeId.TwinGuns;
            }
            else if (state.WeaponWant == "pierce")
            {
                want = FireMode.Pierce;
                id = UpgradeId.Pierce;
            }
            else if (state.WeaponWant == "rail")
            {
                want = FireMode.Rail;
                id = UpgradeId.Rail;
            }
            else
            {
                primary = state.WeaponWant == "bolt";
            }

            if (primary && loadout.OwnsMode(want) && loadout.ResolvedPrimary() != want)
            {
                string focusWant = want == FireMode.Bolt ? "Buy_Pierce" : "Buy_" + id;
                if (want == FireMode.Bolt)
                {
                    return false;
                }

                if (FocusName() != focusWant)
                {
                    WalkTo(state, session, focusWant);
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                return true;
            }

            if (state.UtilityWant.IndexOf("seeker", StringComparison.Ordinal) >= 0 && loadout.Owns(UpgradeId.Seeker) && (!loadout.HasUtility || loadout.UtilityMode != FireMode.Seeker))
            {
                if (FocusName() != "Buy_Seeker")
                {
                    WalkTo(state, session, "Buy_Seeker");
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                return true;
            }

            if (state.UtilityWant.IndexOf("ricochet", StringComparison.Ordinal) >= 0
                && state.UtilityWant.IndexOf("seeker", StringComparison.Ordinal) < 0
                && loadout.Owns(UpgradeId.Ricochet)
                && (!loadout.HasUtility || loadout.UtilityMode != FireMode.Ricochet))
            {
                if (FocusName() != "Buy_Ricochet")
                {
                    WalkTo(state, session, "Buy_Ricochet");
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                return true;
            }

            return false;
        }

        static bool DriveFirstStart(LongRunState state, GameManager game, GameSession session)
        {
            string focus = FocusName();
            bool skip = HasMenuStep("skip-tutorial") && !HasMenuStep("first-run");
            string wantDiff = "FirstNormal";
            if (state.DiffSet != 0)
            {
                if (state.DiffWant == 0)
                {
                    wantDiff = "FirstEasy";
                }
                else if (state.DiffWant == 2)
                {
                    wantDiff = "FirstHard";
                }
            }

            if (HasMenuStep("first-run") && _firstLangToggles < 2)
            {
                if (focus != "FirstLang")
                {
                    ActFirstStart(state, game, session, focus, "FirstLang", wantDiff);
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                ClearFirstStartStall();
                _firstLangToggles += 1;
                NoteMenuStep(state, "first-run-lang-" + _firstLangToggles.ToString(CultureInfo.InvariantCulture), true, "toggled EN/SV");
                ShotMenu(state, "menu_first_lang_" + _firstLangToggles.ToString(CultureInfo.InvariantCulture) + ".png");
                return true;
            }

            if (HasMenuStep("first-run") && _menuSub == 0)
            {
                if (focus != "FirstSettings")
                {
                    ActFirstStart(state, game, session, focus, "FirstSettings", wantDiff);
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                ClearFirstStartStall();
                _menuSub = 1;
                return true;
            }

            if (HasMenuStep("first-run") && _menuSub == 1)
            {
                if (PanelActive("SettingsRoot"))
                {
                    TapMenu(0, 0, false, true, false);
                    return true;
                }

                NoteMenuStep(state, "first-run-settings", true, "opened and closed Settings");
                ShotMenu(state, "menu_first_settings.png");
                _menuSub = 2;
                return true;
            }

            return ActFirstStart(state, game, session, focus, FirstStartTarget(wantDiff, _firstDiffPicked, skip), wantDiff);
        }

        // FIRST-START-HELPERS-BEGIN
        const int FirstStallTicks = 4;
        static readonly string[] FirstNames = { "FirstEasy", "FirstNormal", "FirstHard", "FirstGo", "FirstSkip", "FirstLang", "FirstSettings" };
        // Right, left, up, down.
        static readonly int[] FirstNavX = { 1, -1, 0, 0 };
        static readonly int[] FirstNavY = { 0, 0, 1, -1 };
        static bool _firstDiffPicked;
        static string _firstLastFocus = string.Empty;
        static string _firstLastTarget = string.Empty;
        static int _firstSameTicks;
        static int _firstLastDir = -1;
        static string _firstRunOut = string.Empty;

        static string FirstStartTarget(string wantDiff, bool picked, bool skip)
        {
            if (!picked)
            {
                return wantDiff;
            }

            return skip ? "FirstSkip" : "FirstGo";
        }

        static void ClearFirstStartStall()
        {
            _firstLastFocus = string.Empty;
            _firstLastTarget = string.Empty;
            _firstSameTicks = 0;
            _firstLastDir = -1;
        }

        static void ResetFirstStart()
        {
            _firstDiffPicked = false;
            ClearFirstStartStall();
        }

        static void SyncCoverageFirstStart(LongRunState state, bool open)
        {
            if (!open || state.OutDir != _firstRunOut)
            {
                ResetFirstStart();
                _firstRunOut = state.OutDir;
            }
        }

        static int FirstSlot(string name)
        {
            switch (name)
            {
                case "FirstEasy": return HangarPadNav.FirstEasySlot;
                case "FirstNormal": return HangarPadNav.FirstNormalSlot;
                case "FirstHard": return HangarPadNav.FirstHardSlot;
                case "FirstGo": return HangarPadNav.FirstGoSlot;
                case "FirstSkip": return HangarPadNav.FirstSkipSlot;
                case "FirstLang": return HangarPadNav.FirstLangSlot;
                case "FirstSettings": return HangarPadNav.FirstSettingsSlot;
                default: return -1;
            }
        }

        static string FirstName(int slot)
        {
            for (int i = 0; i < FirstNames.Length; i++)
            {
                if (FirstSlot(FirstNames[i]) == slot)
                {
                    return FirstNames[i];
                }
            }

            return string.Empty;
        }

        static bool[] FirstStartMask(bool skipAvailable)
        {
            bool[] mask = new bool[HangarPadNav.SlotCount];
            for (int i = 0; i < FirstNames.Length; i++)
            {
                mask[FirstSlot(FirstNames[i])] = true;
            }

            mask[HangarPadNav.FirstSkipSlot] = skipAvailable;
            return mask;
        }

        // Moving focus onto a difficulty button selects that difficulty.
        static bool FirstSafeSlot(string name, string wantDiff, bool preserve)
        {
            if (!preserve)
            {
                return true;
            }

            if (name == "FirstEasy" || name == "FirstNormal" || name == "FirstHard")
            {
                return name == wantDiff;
            }

            return true;
        }

        static int FirstStartDirection(string focus, string target, string wantDiff, bool preserve, bool skipAvailable)
        {
            int start = FirstSlot(focus);
            int goal = FirstSlot(target);
            if (start < 0)
            {
                // Any d-pad direction returns off-card focus to the card.
                return 0;
            }

            if (goal < 0 || start == goal)
            {
                return -1;
            }

            bool[] mask = FirstStartMask(skipAvailable);
            int[] queue = new int[HangarPadNav.SlotCount];
            int[] first = new int[HangarPadNav.SlotCount];
            bool[] seen = new bool[HangarPadNav.SlotCount];
            int headIndex = 0;
            int tailIndex = 0;
            queue[tailIndex++] = start;
            seen[start] = true;
            while (headIndex < tailIndex)
            {
                int current = queue[headIndex++];
                for (int dir = 0; dir < 4; dir++)
                {
                    int next = HangarPadNav.StepOverlay(current, FirstNavX[dir], FirstNavY[dir], mask);
                    if (next < 0 || next >= mask.Length || seen[next] || !mask[next])
                    {
                        continue;
                    }

                    if (!FirstSafeSlot(FirstName(next), wantDiff, preserve))
                    {
                        continue;
                    }

                    seen[next] = true;
                    first[next] = current == start ? dir : first[current];
                    if (next == goal)
                    {
                        return first[next];
                    }

                    queue[tailIndex++] = next;
                }
            }

            return -1;
        }

        static int FirstStartRecoveryDirection(string focus, string wantDiff, bool preserve, bool skipAvailable, int previous)
        {
            int slot = FirstSlot(focus);
            bool[] mask = FirstStartMask(skipAvailable);
            for (int offset = 1; offset <= 4; offset++)
            {
                int dir = (previous + 4 + offset) % 4;
                if (slot < 0)
                {
                    return dir;
                }

                int next = HangarPadNav.StepOverlay(slot, FirstNavX[dir], FirstNavY[dir], mask);
                if (next != slot && FirstSafeSlot(FirstName(next), wantDiff, preserve))
                {
                    return dir;
                }
            }

            return (previous + 5) % 4;
        }

        // True only when the requested final Go/Skip button received Confirm.
        static bool ActFirstStart(LongRunState state, GameManager game, GameSession session, string focus, string target, string wantDiff)
        {
            if (_firstLastFocus == focus && _firstLastTarget == target)
            {
                _firstSameTicks += 1;
            }
            else
            {
                _firstSameTicks = 0;
            }

            _firstLastFocus = focus;
            _firstLastTarget = target;
            bool preserve = _firstDiffPicked;
            int dir;
            if (_firstSameTicks >= FirstStallTicks)
            {
                dir = FirstStartRecoveryDirection(focus, wantDiff, preserve, game.TutorialPending, _firstLastDir);
                bool moved = TapMenu(FirstNavX[dir], FirstNavY[dir], false, false, false);
                string detail = "first-start stall focus=" + focus + " target=" + target
                    + " ticks=" + _firstSameTicks.ToString(CultureInfo.InvariantCulture)
                    + " nav=" + FirstNavX[dir].ToString(CultureInfo.InvariantCulture)
                    + "," + FirstNavY[dir].ToString(CultureInfo.InvariantCulture);
                Debug.Log("LongRun " + detail);
                NoteHangar(state, session, "coverage-first-stall", focus, HangarControl(focus), target, moved);
                _firstLastDir = dir;
                // Give the alternate direction time to move the focus.
                _firstSameTicks = 0;
                return false;
            }

            if (focus == target)
            {
                bool hit = TapMenu(0, 0, true, false, false);
                NoteHangar(state, session, "coverage-first-confirm", focus, HangarControl(focus), target, hit);
                if (!_firstDiffPicked && target == wantDiff)
                {
                    _firstDiffPicked = true;
                    ClearFirstStartStall();
                }

                return target == "FirstGo" || target == "FirstSkip";
            }

            dir = FirstStartDirection(focus, target, wantDiff, preserve, game.TutorialPending);
            if (dir < 0)
            {
                dir = FirstStartRecoveryDirection(focus, wantDiff, preserve, game.TutorialPending, _firstLastDir);
            }

            bool navHit = TapMenu(FirstNavX[dir], FirstNavY[dir], false, false, false);
            _firstLastDir = dir;
            NoteHangar(state, session, "coverage-walk", focus, HangarControl(focus), target, navHit);
            return false;
        }
        // FIRST-START-HELPERS-END

        static bool DriveHangarDifficulty(LongRunState state, GameManager game, GameSession session)
        {
            if (DifficultySettings.Current == GradeOf(state.DiffWant))
            {
                return false;
            }

            string want = "DiffNormal";
            if (state.DiffWant == 0)
            {
                want = "DiffEasy";
            }
            else if (state.DiffWant == 2)
            {
                want = "DiffHard";
            }

            string focus = FocusName();
            if (focus != want)
            {
                WalkTo(state, session, want);
                return true;
            }

            TapMenu(0, 0, true, false, false);
            LogEvent(state, "transition", "difficulty", WorldOf(session), WaveOf(session), session.Credits, session.Lives, ",\"choice\":\"" + want + "\",\"input\":\"confirm\"");
            return true;
        }

        static DifficultyGrade GradeOf(int grade)
        {
            if (grade == 0)
            {
                return DifficultyGrade.Easy;
            }

            if (grade == 2)
            {
                return DifficultyGrade.Hard;
            }

            return DifficultyGrade.Normal;
        }

        static bool DriveMetaChoice(LongRunState state, GameManager game, GameSession session)
        {
            bool needShip = state.ShipSet != 0 && game.Meta != null && game.Meta.ShipVariant != state.ShipWant;
            int wantStart = StartModeOf(state.WeaponWant);
            bool needStart = wantStart >= 0 && game.Meta != null && game.Meta.StartWeapon != wantStart;
            if (!needShip && !needStart && !PanelActive("MetaUnlockCanvas"))
            {
                return false;
            }

            if (needShip && state.ShipWant != 0 && game.Meta != null)
            {
                int bit = state.ShipWant == 1 ? MetaUnlocks.ShipDart : MetaUnlocks.ShipAnvil;
                if (!MetaUnlocks.Has(game.Meta.UnlockMask, bit))
                {
                    state.HarnessFault = 1;
                    state.Fault = "requested ship is locked";
                    state.Phase = "stop";
                    Debug.LogError("LongRun FAIL: requested ship is locked");
                    return true;
                }
            }

            if (needStart && wantStart == MetaUnlocks.SpreadMode && game.Meta != null && !MetaUnlocks.Has(game.Meta.UnlockMask, MetaUnlocks.WeaponSpread))
            {
                needStart = false;
            }

            if (needStart && wantStart == MetaUnlocks.TwinMode && game.Meta != null && !MetaUnlocks.Has(game.Meta.UnlockMask, MetaUnlocks.WeaponTwin))
            {
                needStart = false;
            }

            if (!needShip && !needStart)
            {
                if (PanelActive("MetaUnlockCanvas"))
                {
                    TapMenu(0, 0, false, true, false);
                    return true;
                }

                return false;
            }

            if (!PanelActive("MetaUnlockCanvas"))
            {
                if (FocusName() != "MetaEntry")
                {
                    WalkTo(state, session, "MetaEntry");
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                return true;
            }

            int cell = 0;
            if (needShip)
            {
                cell = state.ShipWant;
            }
            else if (wantStart == MetaUnlocks.SpreadMode)
            {
                cell = 5;
            }
            else if (wantStart == MetaUnlocks.TwinMode)
            {
                cell = 6;
            }
            else
            {
                cell = 4;
            }

            string want = "MetaCell" + cell.ToString(CultureInfo.InvariantCulture);
            if (FocusName() != want)
            {
                WalkMeta(state, session, cell);
                return true;
            }

            TapMenu(0, 0, true, false, false);
            return true;
        }

        static int StartModeOf(string weapon)
        {
            if (weapon == "spread")
            {
                return MetaUnlocks.SpreadMode;
            }

            if (weapon == "twin")
            {
                return MetaUnlocks.TwinMode;
            }

            if (weapon == "bolt")
            {
                return MetaUnlocks.BoltMode;
            }

            return -1;
        }

        static bool DriveBoon(LongRunState state, GameManager game, GameSession session)
        {
            if (state.Settle < 8)
            {
                return true;
            }

            int pick = ChooseBoonSlot(state, game);
            string want = "BoonCard" + pick.ToString(CultureInfo.InvariantCulture);
            string focus = FocusName();
            if (focus != want)
            {
                int current = 0;
                if (focus.StartsWith("BoonCard", StringComparison.Ordinal))
                {
                    int.TryParse(focus.Substring(8), NumberStyles.Integer, CultureInfo.InvariantCulture, out current);
                }

                int nav = pick > current ? 1 : -1;
                TapMenu(nav, 0, false, false, false);
                return true;
            }

            int offer = -1;
            if (game.Boons != null)
            {
                offer = game.Boons.OfferAt(pick);
            }

            bool hit = PulseMenu(0, 0, true, false, false, false);
            NoteBoon(state, session, "confirm-policy", focus, OpenPanels(game), hit, offer);
            _boonOffer = offer;
            return true;
        }

        static int ChooseBoonSlot(LongRunState state, GameManager game)
        {
            if (game.Boons == null)
            {
                return 0;
            }

            if (state.BoonPolicy == "random")
            {
                int seed = state.Seed < 0 ? 48048 : state.Seed;
                int slot = seed + state.BoonWave + 3;
                if (slot < 0)
                {
                    slot = -slot;
                }

                return slot % 3;
            }

            if (state.BoonPolicy == "list")
            {
                for (int pref = 0; pref < _boonPrefCount; pref++)
                {
                    int want = LongRunArgs.BoonIdOf(_boonPrefs[pref]);
                    for (int slot = 0; slot < 3; slot++)
                    {
                        if (game.Boons.OfferAt(slot) == want)
                        {
                            return slot;
                        }
                    }
                }
            }

            return 0;
        }

        static bool DriveBuyPlan(LongRunState state, GameManager game, GameSession session)
        {
            SyncBuyPlan(state);
            if (_awaitingBuy && _pendingBuy.Length > 0)
            {
                int after = session.Credits;
                bool spent = after < _pendingBefore;
                if (_pendingLegacyLevel >= 0 && game.Meta != null)
                {
                    spent = LegacyProgress.Level(game.Meta, LegacyPerkOf(_pendingBuy)) > _pendingLegacyLevel;
                }

                string bought = _pendingBuy;
                int boughtPrice = _pendingPrice;
                _awaitingBuy = false;
                _pendingBuy = string.Empty;
                _buyBefore = 0;
                if (spent)
                {
                    LogPurchase(state, session, bought, boughtPrice, _pendingBefore, after, true, "ok");
                    NotePurchase(state, session, bought, _pendingBefore);
                    AdvanceBuy(state);
                }

                // A rejected confirmation is re-evaluated on the next pulse,
                // with the same per-item confirmation cap.
                return true;
            }

            BeginBuyVisit(state);
            SkipOwnedOrBlocked(state, game, session);
            if (_coverageBuyAt >= _coverageBuyCount)
            {
                if (PanelActive("SinkShopCanvas") || PanelActive("MetaUnlockCanvas"))
                {
                    _buyCloseTries += 1;
                    if (_buyCloseTries <= 4)
                    {
                        TapMenu(0, 0, false, true, false);
                        return true;
                    }
                }

                return false;
            }

            _buyCloseTries = 0;
            string item = CoverageBuy[_coverageBuyAt];
            string key = _coverageBuyAt.ToString(CultureInfo.InvariantCulture) + ":" + item;
            if (_buyTrack != key)
            {
                ClearBuyAttempt();
                _buyTrack = key;
            }

            string reasonSkip;
            int price;
            if (!CanAttemptBuy(state, game, session, item, out price, out reasonSkip))
            {
                SkipBuy(state, session, item, price, reasonSkip);
                return true;
            }

            bool legacy = item.StartsWith("Legacy:", StringComparison.Ordinal);
            if (!legacy && session.Credits < price)
            {
                SkipBuy(state, session, item, price, "not enough credits");
                return true;
            }

            string focusWant = FocusForBuy(item);
            bool bay = item.StartsWith("Bay:", StringComparison.Ordinal);
            if (GameSession.ShopLockedForPhase(session.Phase))
            {
                SkipBuy(state, session, item, price, "shop locked in this phase");
                return true;
            }

            if (_buyConfirms >= BuyConfirmCap)
            {
                SkipBuy(state, session, item, price, "confirm limit");
                return true;
            }

            if (_buyNav >= BuyNavCap)
            {
                SkipBuy(state, session, item, price, "navigation limit");
                return true;
            }

            if (!bay && PanelActive("SinkShopCanvas"))
            {
                _buyNav += 1;
                TapMenu(0, 0, false, true, false);
                return true;
            }

            string control = focusWant;
            if (bay)
            {
                control = PanelActive("SinkShopCanvas")
                    ? "SinkTile" + SinkIdOf(item).ToString(CultureInfo.InvariantCulture)
                    : "SinkBay";
            }

            string problem = BuyControlProblem(control);
            if (problem.Length > 0)
            {
                _buyMissing += 1;
                if (_buyMissing >= 3)
                {
                    SkipBuy(state, session, item, price, problem);
                }

                return true;
            }

            _buyMissing = 0;
            if (bay)
            {
                _buyNav += 1;
                if (!PanelActive("SinkShopCanvas"))
                {
                    if (FocusName() == "SinkBay")
                    {
                        if (_buyOpenConfirms >= BuyConfirmCap)
                        {
                            SkipBuy(state, session, item, price, "confirm limit");
                            return true;
                        }

                        _buyOpenConfirms += 1;
                    }
                }

                return DriveBayBuy(state, session, item, price);
            }

            if (FocusName() != focusWant)
            {
                _buyNav += 1;
                if (!game.ShowDifficultyChooser && !PanelActive("MetaUnlockCanvas") && !PanelActive("SettingsRoot"))
                {
                    int direction = FindHangarDirection(FocusName(), focusWant, ReadHangarMask());
                    if (direction == -1)
                    {
                        _buyNoPath += 1;
                        if (_buyNoPath >= 3)
                        {
                            _buyNoPath = 0;
                            SkipBuy(state, session, item, price, "no d-pad path");
                        }

                        return true;
                    }
                }

                _buyNoPath = 0;
                WalkTo(state, session, focusWant);
                return true;
            }

            StartBuyConfirm(session, game, item, price);
            return true;
        }

        static int _buyCloseTries;
        static int _buyNoPath;

        static void SkipOwnedOrBlocked(LongRunState state, GameManager game, GameSession session)
        {
            LoadoutState loadout = LoadoutOf();
            while (_coverageBuyAt < _coverageBuyCount)
            {
                string item = CoverageBuy[_coverageBuyAt];
                if (AlreadyHave(game, session, loadout, item))
                {
                    LogPurchase(state, session, item, 0, session.Credits, session.Credits, false, "already owned");
                    _coverageBuyAt += 1;
                    state.BuyAt = _coverageBuyAt;
                    continue;
                }

                break;
            }
        }

        static bool AlreadyHave(GameManager game, GameSession session, LoadoutState loadout, string item)
        {
            if (item.StartsWith("doctrine:", StringComparison.Ordinal))
            {
                return loadout != null && loadout.Doctrine != DoctrineId.None;
            }

            if (item.EndsWith(":mk2", StringComparison.Ordinal) && loadout != null)
            {
                UpgradeId id;
                if (TryUpgrade(item.Substring(0, item.Length - 4), out id))
                {
                    return loadout.OwnsMk2(id);
                }
            }

            if (loadout != null)
            {
                UpgradeId id;
                if (TryUpgrade(item, out id))
                {
                    return loadout.Owns(id) && id != UpgradeId.ShieldCell;
                }
            }

            if (item.StartsWith("Bay:", StringComparison.Ordinal) && game != null && game.Sinks != null)
            {
                int sink = SinkIdOf(item);
                if (sink == ShopSinkCatalog.StartShield)
                {
                    return game.Sinks.ShieldRank >= ShopSinkCatalog.ShieldCap;
                }

                if (sink == ShopSinkCatalog.PickupReach)
                {
                    return false;
                }

                return SinkProfileCodec.Owns(game.Sinks, sink);
            }

            if (item.StartsWith("Legacy:", StringComparison.Ordinal) && game != null && game.Meta != null)
            {
                int perk = LegacyPerkOf(item);
                int want = LegacyLevelOf(item);
                return LegacyProgress.Level(game.Meta, perk) >= want;
            }

            return false;
        }

        static bool CanAttemptBuy(LongRunState state, GameManager game, GameSession session, string item, out int price, out string reason)
        {
            price = 0;
            reason = string.Empty;
            LoadoutState loadout = LoadoutOf();
            int world = WorldOf(session);
            if (item.StartsWith("doctrine:", StringComparison.Ordinal))
            {
                DoctrineId id = DoctrineOf(item);
                price = loadout != null ? loadout.DoctrinePickCost(id) : 0;
                if (!DoctrineRules.HangarUnlocked(session.WaveIndex))
                {
                    reason = "doctrine locked until wave 2";
                    return false;
                }

                if (loadout == null || !loadout.CanPickDoctrine(id))
                {
                    reason = "doctrine gate not met";
                    return false;
                }

                return true;
            }

            if (item == "HullRepair")
            {
                price = ShopPrices.ApplyWorld(ShopPrices.HullRepairCost, world);
                ShipController ship = ShipOf();
                if (ship == null || ship.Health == null || ship.Health.Hull <= 0 || ship.Health.Hull >= ship.Health.MaxHull)
                {
                    reason = "hull not damaged";
                    return false;
                }

                return true;
            }

            if (item == "ShieldRefill")
            {
                price = ShopPrices.ApplyWorld(ShopPrices.ShieldRefillCost, world);
                ShipController ship = ShipOf();
                if (ship == null || ship.Health == null || ship.Health.MaxShield <= 0 || ship.Health.Shield >= ship.Health.MaxShield)
                {
                    reason = "shield not refillable";
                    return false;
                }

                return true;
            }

            if (item == "ExtraLife")
            {
                price = ShopPrices.ApplyWorld(ShopPrices.ExtraLifeCost, world);
                if (!session.CanBuyExtraLife(world))
                {
                    reason = "extra life unavailable";
                    return false;
                }

                return true;
            }

            if (item == "Bank")
            {
                price = ShopPrices.BankCreditsPerPoint;
                if (!session.CanBankCredits())
                {
                    reason = "bank unavailable";
                    return false;
                }

                return true;
            }

            if (item.StartsWith("Bay:", StringComparison.Ordinal))
            {
                int sink = SinkIdOf(item);
                int rank = 0;
                if (game.Sinks != null)
                {
                    if (sink == ShopSinkCatalog.StartShield)
                    {
                        rank = game.Sinks.ShieldRank;
                    }
                    else if (sink == ShopSinkCatalog.PickupReach)
                    {
                        rank = game.Sinks.ReachRank;
                    }
                }

                price = ShopSinkCatalog.Price(sink, rank);
                if (price <= 0)
                {
                    reason = "bay cap reached";
                    return false;
                }

                return true;
            }

            if (item.StartsWith("Legacy:", StringComparison.Ordinal))
            {
                if (game.Meta == null || !game.LegacyShopOpen)
                {
                    reason = "legacy shop closed";
                    return false;
                }

                int perk = LegacyPerkOf(item);
                int level = LegacyProgress.Level(game.Meta, perk);
                price = LegacyProgress.CostToRaise(level);
                if (price <= 0)
                {
                    reason = "legacy maxed";
                    return false;
                }

                if (game.Meta.LegacyPoints < price)
                {
                    reason = "not enough legacy points";
                    return false;
                }

                return true;
            }

            bool mk2 = item.EndsWith(":mk2", StringComparison.Ordinal);
            string idName = mk2 ? item.Substring(0, item.Length - 4) : item;
            UpgradeId upgrade;
            if (!TryUpgrade(idName, out upgrade) || loadout == null)
            {
                reason = "unknown item";
                return false;
            }

            ShopItem shopItem = FindShopItem(upgrade);
            if (mk2)
            {
                if (!loadout.Owns(upgrade))
                {
                    reason = "base upgrade missing";
                    return false;
                }

                if (!loadout.CanBuyMk2(upgrade))
                {
                    reason = "mk2 unavailable";
                    return false;
                }

                price = shopItem != null ? loadout.Mk2Price(shopItem, world) : 0;
                return true;
            }

            if (!loadout.CanApply(upgrade))
            {
                reason = "prerequisite missing";
                return false;
            }

            price = shopItem != null ? loadout.EffectiveCost(shopItem, world) : 0;
            return true;
        }

        static bool DriveBayBuy(LongRunState state, GameSession session, string item, int price)
        {
            if (!PanelActive("SinkShopCanvas"))
            {
                if (FocusName() != "SinkBay")
                {
                    WalkTo(state, session, "SinkBay");
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                return true;
            }

            int sink = SinkIdOf(item);
            string want = "SinkTile" + sink.ToString(CultureInfo.InvariantCulture);
            if (FocusName() != want)
            {
                WalkSink(state, session, sink);
                return true;
            }

            StartBuyConfirm(session, GameManager.Live, item, price);
            _buyNav -= 1;
            return true;
        }

        static string FocusForBuy(string item)
        {
            if (item == "HullRepair")
            {
                return "Buy_HullRepair";
            }

            if (item == "ShieldRefill")
            {
                return "Buy_ShieldRefill";
            }

            if (item == "ExtraLife")
            {
                return "Buy_ExtraLife";
            }

            if (item == "Bank")
            {
                return "Buy_Bank";
            }

            if (item.StartsWith("doctrine:", StringComparison.Ordinal))
            {
                if (item == "doctrine:barrage")
                {
                    return "DoctrineBarrage";
                }

                if (item == "doctrine:hunter")
                {
                    return "DoctrineHunter";
                }

                return "DoctrineLance";
            }

            if (item.StartsWith("Legacy:", StringComparison.Ordinal))
            {
                return "LegacyPerk" + LegacyPerkOf(item).ToString(CultureInfo.InvariantCulture);
            }

            string id = item.EndsWith(":mk2", StringComparison.Ordinal) ? item.Substring(0, item.Length - 4) : item;
            return "Buy_" + id;
        }

        static void WalkTo(LongRunState state, GameSession session, string want)
        {
            string focus = FocusName();
            if (_walkWant != want)
            {
                _walkWant = want;
                _walkTries = 0;
                _walkDir = 0;
            }

            if (DirectedWalk(state, session, focus, want))
            {
                return;
            }

            _walkTries += 1;
            if (_walkTries > 48)
            {
                TapMenu(0, 0, false, true, false);
                _walkTries = 0;
                NoteHangar(state, session, "coverage-walk-reset", focus, HangarControl(focus), "none", false);
                return;
            }

            int step = _walkDir % 4;
            _walkDir += 1;
            int navX = 0;
            int navY = 0;
            if (step == 0)
            {
                navY = -1;
            }
            else if (step == 1)
            {
                navX = 1;
            }
            else if (step == 2)
            {
                navY = 1;
            }
            else
            {
                navX = -1;
            }

            TapMenu(navX, navY, false, false, false);
            NoteHangar(state, session, "coverage-walk", focus, HangarControl(focus), want, false);
        }

        static void WalkMeta(LongRunState state, GameSession session, int cell)
        {
            string focus = FocusName();
            int current = 0;
            if (focus.StartsWith("MetaCell", StringComparison.Ordinal))
            {
                int.TryParse(focus.Substring(8), NumberStyles.Integer, CultureInfo.InvariantCulture, out current);
            }

            int cx;
            int cy;
            int tx;
            int ty;
            HangarPadNav.MetaCellCoord(current, out cx, out cy);
            HangarPadNav.MetaCellCoord(cell, out tx, out ty);
            int navX = tx == cx ? 0 : (tx > cx ? 1 : -1);
            int navY = 0;
            if (navX == 0)
            {
                navY = ty == cy ? 0 : (ty > cy ? 1 : -1);
            }

            if (navX == 0 && navY == 0)
            {
                navX = 1;
            }

            TapMenu(navX, navY, false, false, false);
        }

        static void WalkSink(LongRunState state, GameSession session, int sink)
        {
            string focus = FocusName();
            int current = 0;
            if (focus.StartsWith("SinkTile", StringComparison.Ordinal))
            {
                int.TryParse(focus.Substring(8), NumberStyles.Integer, CultureInfo.InvariantCulture, out current);
            }

            int navX = sink == current ? 0 : (sink > current ? 1 : -1);
            if (navX == 0)
            {
                navX = 1;
            }

            TapMenu(navX, 0, false, false, false);
        }

        static void LogPurchase(LongRunState state, GameSession session, string item, int price, int before, int after, bool ok, string reason)
        {
            string line = "{\"item\":\"" + Json(item)
                + "\",\"price\":" + price.ToString(CultureInfo.InvariantCulture)
                + ",\"creditsBefore\":" + before.ToString(CultureInfo.InvariantCulture)
                + ",\"creditsAfter\":" + after.ToString(CultureInfo.InvariantCulture)
                + ",\"ok\":" + (ok ? "true" : "false")
                + ",\"reason\":\"" + Json(reason)
                + "\",\"wave\":" + session.WaveIndex.ToString(CultureInfo.InvariantCulture)
                + "}";
            File.AppendAllText(Path.Combine(state.OutDir, "purchases.jsonl"), line + "\n");
            LogEvent(state, "purchase-plan", item, WorldOf(session), session.WaveIndex, after, session.Lives, ",\"ok\":" + (ok ? "true" : "false") + ",\"reason\":\"" + Json(reason) + "\"");
        }

        static void LogPurchaseSkip(LongRunState state, GameSession session, string item, int price, string category, string detail, bool retry)
        {
            string reason = "skip reason=" + category;
            string credits = session.Credits.ToString(CultureInfo.InvariantCulture);
            char q = (char)34;
            string line = "{" + q + "item" + q + ":" + q + Json(item) + q
                + "," + q + "price" + q + ":" + price.ToString(CultureInfo.InvariantCulture)
                + "," + q + "creditsBefore" + q + ":" + credits
                + "," + q + "creditsAfter" + q + ":" + credits
                + "," + q + "ok" + q + ":false"
                + "," + q + "action" + q + ":" + q + "skip" + q
                + "," + q + "reason" + q + ":" + q + reason + q
                + "," + q + "detail" + q + ":" + q + Json(detail) + q
                + "," + q + "retry" + q + ":" + (retry ? "true" : "false")
                + "," + q + "wave" + q + ":" + session.WaveIndex.ToString(CultureInfo.InvariantCulture)
                + "}";
            File.AppendAllText(Path.Combine(state.OutDir, "purchases.jsonl"), line + Environment.NewLine);
            string extra = "," + q + "ok" + q + ":false," + q + "reason" + q + ":" + q + reason + q
                + "," + q + "detail" + q + ":" + q + Json(detail) + q;
            LogEvent(state, "purchase-plan", item, WorldOf(session), session.WaveIndex, session.Credits, session.Lives, extra);
        }

        static void CoverageSteer(LongRunState state, ref LongRunPilot.Stick stick)
        {
            if (!CoverageActive(state))
            {
                return;
            }

            if (PanelActive("PauseRoot") || PanelActive("ConfirmRoot"))
            {
                stick.Fire = false;
                stick.Utility = false;
                stick.MoveX = 0f;
                stick.MoveY = 0f;
                return;
            }

            if (HasMenuStep("gameover") && _menuStepAt < _menuStepCount && _menuSteps[_menuStepAt] == "gameover")
            {
                stick.Fire = false;
                stick.Utility = false;
                stick.MoveX = 0f;
                stick.MoveY = 0f;
                return;
            }

            ShipController ship = ShipOf();
            LoadoutState loadout = LoadoutOf();
            FireMode mode = ship != null && ship.Shooter != null ? ship.Shooter.Mode : FireMode.Bolt;
            if (mode == FireMode.Rail && stick.Fire)
            {
                float now = Time.realtimeSinceStartup;
                if (!_railHolding)
                {
                    _railHolding = true;
                    _railHoldAt = now;
                }

                if (now - _railHoldAt < 0.60f)
                {
                    stick.Fire = true;
                }
                else
                {
                    stick.Fire = false;
                    _railHolding = false;
                }
            }
            else
            {
                _railHolding = false;
            }

            if (loadout != null && loadout.HasUtility && state.UtilityWant != "none")
            {
                stick.Utility = true;
            }

            if (state.WeaponWant == "rail" || state.WeaponSchedule != "off")
            {
                NoteCycleGap(state);
            }
        }

        static void NoteCycleGap(LongRunState state)
        {
            if (_cycleNoted)
            {
                return;
            }

            _cycleNoted = true;
            File.AppendAllText(
                Path.Combine(state.OutDir, "weapon-schedule.txt"),
                "cycle=unwired reason=GamepadInput.CyclePressed has no editor pump; hangar Confirm on an owned weapon still equips it\n");
        }

        static bool CoveragePlayMenus(LongRunState state, GameManager game, GameSession session)
        {
            if (!CoverageActive(state) || state.MenuCheck.Length == 0)
            {
                return false;
            }

            if (session.Phase != GamePhase.Playing)
            {
                return false;
            }

            if (_menuStepAt >= _menuStepCount)
            {
                return false;
            }

            string step = _menuSteps[_menuStepAt];
            if (step != "pause" && step != "menus")
            {
                return false;
            }

            if (Time.realtimeSinceStartup - _menuPulseAt < 0.35f)
            {
                return true;
            }

            return DrivePauseCheck(state, game, session);
        }

        static bool DriveMenuCheck(LongRunState state, GameManager game, GameSession session)
        {
            if (_menuStepAt >= _menuStepCount)
            {
                return false;
            }

            string step = _menuSteps[_menuStepAt];
            if (step == "first-run" || step == "skip-tutorial")
            {
                if (game.ShowDifficultyChooser)
                {
                    if (step == "skip-tutorial")
                    {
                        string focus = FocusName();
                        string wantDiff = "FirstNormal";
                        if (state.DiffSet != 0)
                        {
                            wantDiff = state.DiffWant == 0 ? "FirstEasy" : (state.DiffWant == 2 ? "FirstHard" : "FirstNormal");
                        }
                        else
                        {
                            // Without a requested difficulty, keep the modal's default (Normal).
                            _firstDiffPicked = true;
                        }

                        string target = FirstStartTarget(wantDiff, _firstDiffPicked, true);
                        if (ActFirstStart(state, game, session, focus, target, wantDiff))
                        {
                            NoteMenuStep(state, "skip-tutorial", true, "FirstSkip");
                            ShotMenu(state, "menu_skip_tutorial.png");
                            _menuStepAt += 1;
                        }

                        return true;
                    }

                    return false;
                }

                if (step == "first-run" && game.TutorialActive)
                {
                    return false;
                }

                if (step == "first-run" && !game.TutorialPending && !game.TutorialActive && !game.ShowDifficultyChooser)
                {
                    NoteMenuStep(state, "first-run", true, "tutorial finished");
                    ShotMenu(state, "menu_first_run_done.png");
                    _menuStepAt += 1;
                    _menuSub = 0;
                    return true;
                }

                if (step == "skip-tutorial" && !game.ShowDifficultyChooser)
                {
                    _menuStepAt += 1;
                    return true;
                }
            }

            if (step == "menus")
            {
                return DriveSettingsSweep(state, session);
            }

            if (step == "gameover")
            {
                return DriveGameOverCheck(state, game, session);
            }

            if (step == "quit")
            {
                return DriveQuitCheck(state, session);
            }

            return false;
        }

        static bool DriveSettingsSweep(LongRunState state, GameSession session)
        {
            if (!PanelActive("SettingsRoot"))
            {
                if (FocusName() != "SettingsGear")
                {
                    WalkTo(state, session, "SettingsGear");
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                ShotMenu(state, "menu_settings_open.png");
                return true;
            }

            if (_settingsRow < SettingsRows.Count)
            {
                SettingsRowId id = SettingsRows.Order[_settingsRow];
                if (SettingsRows.Role(id) == SettingsRowRole.Section)
                {
                    _settingsRow += 1;
                    return true;
                }

                TapMenu(0, -1, false, false, false);
                if (id == SettingsRowId.Language || id == SettingsRowId.Mute || id == SettingsRowId.ScreenShake)
                {
                    TapMenu(0, 0, true, false, false);
                }

                _settingsRow += 1;
                return true;
            }

            TapMenu(0, 0, false, true, false);
            NoteMenuStep(state, "menus", true, "settings rows visited");
            ShotMenu(state, "menu_settings_done.png");
            _menuStepAt += 1;
            _settingsRow = 0;
            return true;
        }

        static bool DrivePauseCheck(LongRunState state, GameManager game, GameSession session)
        {
            if (!PanelActive("PauseRoot"))
            {
                TapMenu(0, 0, false, false, true);
                ShotMenu(state, "menu_pause_open.png");
                _pauseOpened = true;
                _menuSub = 0;
                return true;
            }

            if (_menuSub == 0)
            {
                if (PauseFocusName() != "PauseResume")
                {
                    TapMenu(0, -1, false, false, false);
                    return true;
                }

                ConfirmVisual("PauseResume");
                NoteMenuStep(state, "pause-resume", true, "Resume");
                ShotMenu(state, "menu_pause_resume.png");
                _menuSub = 1;
                return true;
            }

            if (_menuSub == 1)
            {
                TapMenu(0, 0, false, false, true);
                _menuSub = 2;
                return true;
            }

            if (_menuSub == 2)
            {
                if (PauseFocusName() != "PauseSettings")
                {
                    TapMenu(0, -1, false, false, false);
                    return true;
                }

                ConfirmVisual("PauseSettings");
                _menuSub = 3;
                return true;
            }

            if (_menuSub == 3)
            {
                if (PanelActive("SettingsRoot"))
                {
                    TapMenu(0, 0, false, true, false);
                    return true;
                }

                NoteMenuStep(state, "pause-settings", true, "Settings and back");
                ShotMenu(state, "menu_pause_settings.png");
                _menuSub = 4;
                return true;
            }

            if (_menuSub == 4)
            {
                if (!PanelActive("PauseRoot"))
                {
                    TapMenu(0, 0, false, false, true);
                    return true;
                }

                if (PauseFocusName() != "PauseAbort")
                {
                    TapMenu(0, -1, false, false, false);
                    return true;
                }

                ConfirmVisual("PauseAbort");
                _menuSub = 5;
                return true;
            }

            if (_menuSub == 5)
            {
                if (ConfirmFocusName() != "ConfirmYes" && PanelActive("ConfirmRoot"))
                {
                    TapMenu(-1, 0, false, false, false);
                    return true;
                }

                TapMenu(0, 0, true, false, false);
                NoteMenuStep(state, "pause-abort", true, "Abort to Hangar confirm");
                ShotMenu(state, "menu_pause_abort.png");
                _menuSub = 0;
                _menuStepAt += 1;
                return true;
            }

            return true;
        }

        static bool DriveGameOverCheck(LongRunState state, GameManager game, GameSession session)
        {
            if (_menuEndMode != 0)
            {
                return true;
            }

            if (session.Phase != GamePhase.Failed)
            {
                return false;
            }

            _gameOverAt = Time.realtimeSinceStartup;
            BeginMenuCapture("gameover", true, "failed screen wave=" + session.WaveIndex.ToString(CultureInfo.InvariantCulture)
                + " lives=" + session.Lives.ToString(CultureInfo.InvariantCulture));
            state.Phase = "menuEnd";
            return true;
        }

        static bool DriveQuitCheck(LongRunState state, GameSession session)
        {
            if (_quitLogged)
            {
                return false;
            }

            if (_menuEndMode != 0)
            {
                return true;
            }

            if (_quitStartedAt < 0f)
            {
                _quitStartedAt = Time.realtimeSinceStartup;
            }

            string focus = FocusName();
            TrackQuitFocus(focus);
            if (focus == "HangarQuit")
            {
                BeginMenuCapture("quit", true, "HangarQuit focused; confirm dialog is pause-only; Application.Quit is not invoked; path=" + _quitPath);
                File.AppendAllText(
                    Path.Combine(state.OutDir, "menu_test.txt"),
                    "PASS quit-no editor-log Quit focused; Application.Quit is not invoked; path=" + _quitPath + Environment.NewLine);
                _quitLogged = true;
                state.Phase = "menuEnd";
                return true;
            }

            if (_quitActions >= 30 || Time.realtimeSinceStartup - _quitStartedAt > 40f)
            {
                FailQuit(state, "HangarQuit not reached within the navigation limit");
                return true;
            }

            _quitActions += 1;
            if (PanelActive("ConfirmRoot"))
            {
                // Only the abort dialog opened by this check may be confirmed.
                if (_quitAbortSent)
                {
                    if (ConfirmFocusName() != "ConfirmYes")
                    {
                        TapMenu(-1, 0, false, false, false);
                    }
                    else
                    {
                        ConfirmVisual("ConfirmYes");
                    }
                }
                else
                {
                    TapMenu(0, 0, false, true, false);
                }

                state.Phase = "menuEnd";
                return true;
            }

            if (session.Phase == GamePhase.Playing)
            {
                state.Phase = "menuEnd";
                if (_quitAbortSent)
                {
                    return true;
                }

                if (!PanelActive("PauseRoot"))
                {
                    TapMenu(0, 0, false, false, true);
                }
                else if (PauseFocusName() != "PauseAbort")
                {
                    TapMenu(0, -1, false, false, false);
                }
                else
                {
                    ConfirmVisual("PauseAbort");
                    _quitAbortSent = true;
                }

                TrackQuitFocus(PauseFocusName());
                return true;
            }

            if (PanelActive("SettingsRoot") || PanelActive("SinkShopCanvas") || PanelActive("MetaUnlockCanvas") || PanelActive("EndCreditsRoot"))
            {
                TapMenu(0, 0, false, true, false);
                return true;
            }

            GameObject quit = GameObject.Find("HangarQuit");
            if (quit == null || !quit.activeInHierarchy)
            {
                if (_quitActions >= 3)
                {
                    FailQuit(state, "HangarQuit is not visible");
                }

                return true;
            }

            if (focus == "null" || FindHangarDirection(focus, "Primary", ReadHangarMask()) == -2)
            {
                TapMenu(0, 0, false, true, false);
                return true;
            }

            int direction = FindHangarDirection(focus, "HangarQuit", ReadHangarMask());
            if (direction >= 0)
            {
                TapMenu(NavX[direction], NavY[direction], false, false, false);
                return true;
            }

            // HangarQuit is visible but absent from the game's d-pad graph.
            // Probe each direction once to detect any navigation the graph misses.
            if (_quitProbe < 4)
            {
                int d = _quitProbe++;
                TapMenu(NavX[d], NavY[d], false, false, false);
                return true;
            }

            // From the game-over screen, retry and abort back to the hangar so
            // the pause menu's Quit control can also be inspected without confirming.
            BeginMenuCapture("quit", false, "reason=HangarQuit has no d-pad path; phase=" + PhaseName(session.Phase)
                + " path=" + _quitPath);
            _quitLogged = true;
            state.Phase = "menuEnd";
            return true;
        }

        static int _quitProbe;

        static void FailQuit(LongRunState state, string reason)
        {
            _quitLogged = true;
            BeginMenuCapture("quit", false, "reason=" + reason + " path=" + _quitPath);
            state.Phase = "menuEnd";
        }

        static bool HasMenuStep(string step)
        {
            for (int index = 0; index < _menuStepCount; index++)
            {
                if (_menuSteps[index] == step)
                {
                    return true;
                }
            }

            return false;
        }

        static void NoteMenuStep(LongRunState state, string step, bool pass, string detail)
        {
            string line = (pass ? "PASS " : "FAIL ") + step + " " + detail;
            File.AppendAllText(Path.Combine(state.OutDir, "menu_test.txt"), line + "\n");
        }

        static void ShotMenu(LongRunState state, string file)
        {
            string path = Path.Combine(state.OutDir, "frames", file);
            if (_uiShot != null && _uiShot.Finished)
            {
                DestroyUiShot();
            }

            BeginUiShot(path);
        }

        static void NoteLifeCause(LongRunState state, out string killer, out string cause, out string kind)
        {
            killer = "unknown";
            cause = "Unknown";
            kind = "none";
            SyncKillerState(state.OutDir);
            string path = Path.Combine(state.OutDir, "damage.log");
            string[] lines = File.Exists(path) ? File.ReadAllLines(path) : new string[0];
            DamageHit hit = new DamageHit();
            bool found = false;
            string captured = null;
            while (_capturedKills.Count > 0 && captured == null)
            {
                string candidate = _capturedKills.Dequeue();
                if (ParseLethalDamage(candidate, out hit))
                {
                    captured = candidate;
                    found = true;
                }
            }

            if (found)
            {
                // Later queued hits, if any, must remain available.
                int total = CountLethalDamage(lines);
                int remaining = _capturedKills.Count;
                _killerConsumed = total - remaining;
                if (_killerConsumed < 0) _killerConsumed = 0;
            }
            else
            {
                ShipController ship = ShipOf();
                int total;
                if (FallbackLethalDamage(lines, _killerConsumed, out hit, out total))
                {
                    found = true;
                    _killerConsumed = total;
                }
                else if (ship != null && ship.Health != null && ship.Health.Hits != null
                    && ship.Health.Hits.TryKiller(out hit))
                {
                    found = true;
                }
            }

            SaveKillerState();
            if (!found)
            {
                _lifeCauseUnknown += 1;
                return;
            }

            cause = hit.Cause.ToString();
            kind = hit.Kind.ToString();
            killer = DamageCauseText.SourceLabel(hit.Cause, hit.Kind, hit.Elite, hit.Modifier);
            if (DamageLogHasKiller(state, cause, kind))
            {
                _lifeCauseMatch += 1;
            }
            else
            {
                _lifeCauseMiss += 1;
            }
        }

        static bool DamageLogHasKiller(LongRunState state, string cause, string kind)
        {
            string path = Path.Combine(state.OutDir, "damage.log");
            if (!File.Exists(path))
            {
                return false;
            }

            string[] lines = File.ReadAllLines(path);
            for (int index = lines.Length - 1; index >= 0; index--)
            {
                string line = lines[index];
                if (line.IndexOf(" applied=True ", StringComparison.Ordinal) < 0)
                {
                    continue;
                }

                if (line.IndexOf(" cause=" + cause + " ", StringComparison.Ordinal) >= 0
                    && line.IndexOf(" kind=" + kind + " ", StringComparison.Ordinal) >= 0)
                {
                    return true;
                }
            }

            return false;
        }

        static string LifeCauseSummary()
        {
            int total = _lifeCauseMatch + _lifeCauseMiss + _lifeCauseUnknown;
            return "death-cause match=" + _lifeCauseMatch.ToString(CultureInfo.InvariantCulture)
                + " miss=" + _lifeCauseMiss.ToString(CultureInfo.InvariantCulture)
                + " unknown=" + _lifeCauseUnknown.ToString(CultureInfo.InvariantCulture)
                + " total=" + total.ToString(CultureInfo.InvariantCulture);
        }

        static string PurchaseSummary(LongRunState state)
        {
            string path = Path.Combine(state.OutDir, "purchases.jsonl");
            if (!File.Exists(path))
            {
                return "no purchases.jsonl";
            }

            string[] lines = File.ReadAllLines(path);
            int ok = 0;
            int fail = 0;
            for (int index = 0; index < lines.Length; index++)
            {
                if (lines[index].IndexOf("\"ok\":true", StringComparison.Ordinal) >= 0)
                {
                    ok += 1;
                }
                else if (lines[index].Length > 0)
                {
                    fail += 1;
                }
            }

            return "ok=" + ok.ToString(CultureInfo.InvariantCulture) + " fail=" + fail.ToString(CultureInfo.InvariantCulture);
        }

        static bool TryUpgrade(string name, out UpgradeId id)
        {
            return Enum.TryParse(name, out id);
        }

        static ShopItem FindShopItem(UpgradeId id)
        {
            ShopItem[] items = ShopCatalog.Items;
            for (int index = 0; index < items.Length; index++)
            {
                if (items[index] != null && items[index].Id == id)
                {
                    return items[index];
                }
            }

            return null;
        }

        static DoctrineId DoctrineOf(string item)
        {
            if (item == "doctrine:barrage")
            {
                return DoctrineId.Barrage;
            }

            if (item == "doctrine:hunter")
            {
                return DoctrineId.Hunter;
            }

            return DoctrineId.Lance;
        }

        static int SinkIdOf(string item)
        {
            if (item == "Bay:Steel")
            {
                return ShopSinkCatalog.PaintSteel;
            }

            if (item == "Bay:Cyan")
            {
                return ShopSinkCatalog.TrailCyan;
            }

            if (item == "Bay:AmberTrail")
            {
                return ShopSinkCatalog.TrailAmber;
            }

            if (item == "Bay:StartShield")
            {
                return ShopSinkCatalog.StartShield;
            }

            if (item == "Bay:PickupReach")
            {
                return ShopSinkCatalog.PickupReach;
            }

            return ShopSinkCatalog.PaintAmber;
        }

        static int LegacyPerkOf(string item)
        {
            if (item.IndexOf("discount", StringComparison.Ordinal) >= 0)
            {
                return LegacyProgress.DiscountPerk;
            }

            if (item.IndexOf("shield", StringComparison.Ordinal) >= 0)
            {
                return LegacyProgress.ShieldPerk;
            }

            if (item.IndexOf("hull", StringComparison.Ordinal) >= 0)
            {
                return LegacyProgress.HullPerk;
            }

            return LegacyProgress.CreditsPerk;
        }

        static int LegacyLevelOf(string item)
        {
            int split = item.LastIndexOf(':');
            int level;
            if (split > 0 && int.TryParse(item.Substring(split + 1), NumberStyles.Integer, CultureInfo.InvariantCulture, out level))
            {
                return level;
            }

            return 1;
        }
    }
}
