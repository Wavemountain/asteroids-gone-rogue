using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace AsteroidsGoneRogue.EditorTools
{
    public static partial class LongRun
    {
        const int BuyNavCap = 40;
        const int BuyConfirmCap = 2;
        static readonly List<string> _buyDeferred = new List<string>();
        static string _buyRun = null;
        static bool _buyNewVisit = true;
        static string _buyTrack = string.Empty;
        static int _buyNav;
        static int _buyConfirms;
        static int _buyMissing;
        static int _buyOpenConfirms;
        static int _pendingLegacyLevel;

        static void ResetHarnessFixes()
        {
            _buyDeferred.Clear();
            _buyRun = null;
            _buyNewVisit = true;
            ClearBuyAttempt();
            _launchPhase = string.Empty;
            ResetLaunch();
            _sawTutorial = false;
            _launchPostTutorialPending = false;
            _launchStartFromFrame = -1;
            _quitProbe = 0;
            _stopShotRequested = false;
            _buyCloseTries = 0;
            _buyNoPath = 0;
            SessionState.EraseString("LongRun.BuyDeferred");
            SessionState.EraseString("LongRun.KillerState");
            _capturedKills.Clear();
            _killerConsumed = 0;
            _deathRun = null;
            ResetMenuEnd();
        }

        static void ClearBuyAttempt()
        {
            _buyTrack = string.Empty;
            _buyNav = 0;
            _buyConfirms = 0;
            _buyMissing = 0;
            _buyOpenConfirms = 0;
        }

        static void SaveBuyDeferred(LongRunState state)
        {
            SessionState.SetString("LongRun.BuyDeferred", state.OutDir + "\n" + string.Join(",", _buyDeferred.ToArray()));
        }

        static void SyncBuyPlan(LongRunState state)
        {
            if (_buyRun == state.OutDir)
            {
                return;
            }

            _buyRun = state.OutDir;
            _buyDeferred.Clear();
            string saved = SessionState.GetString("LongRun.BuyDeferred", string.Empty);
            int split = saved.IndexOf('\n');
            if (split >= 0 && saved.Substring(0, split) == state.OutDir && split + 1 < saved.Length)
            {
                _buyDeferred.AddRange(saved.Substring(split + 1).Split(','));
            }

            _buyNewVisit = true;
            ClearBuyAttempt();
        }

        static void BeginBuyVisit(LongRunState state)
        {
            SyncBuyPlan(state);
            if (!_buyNewVisit || _awaitingBuy)
            {
                return;
            }

            _buyNewVisit = false;
            ClearBuyAttempt();
            if (_buyDeferred.Count == 0)
            {
                return;
            }

            List<string> next = new List<string>(_buyDeferred);
            for (int i = _coverageBuyAt; i < _coverageBuyCount; i++)
            {
                next.Add(CoverageBuy[i]);
            }

            // Preserve original plan order would be ideal, but deferred items
            // were encountered before the remaining items, so this keeps it.
            for (int i = 0; i < CoverageBuy.Length; i++)
            {
                CoverageBuy[i] = i < next.Count ? next[i] : null;
            }

            _coverageBuyCount = next.Count;
            _coverageBuyAt = 0;
            state.BuyAt = 0;
            _buyDeferred.Clear();
            SaveBuyDeferred(state);
        }

        static void AdvanceBuy(LongRunState state)
        {
            _coverageBuyAt += 1;
            state.BuyAt = _coverageBuyAt;
            ClearBuyAttempt();
            _walkWant = string.Empty;
            _walkTries = 0;
            _buyNoPath = 0;
        }

        static string BuySkipCategory(string detail)
        {
            if (detail == "not enough legacy points" || detail == "not enough credits")
            {
                return "unaffordable";
            }

            if (detail == "unknown item" || detail == "shop item not present" || detail == "navigation limit"
                || detail == "no d-pad path" || detail == "confirm limit")
            {
                return "unreachable";
            }

            return "locked";
        }

        static bool BuySkipRetryable(string detail)
        {
            return detail != "unknown item" && detail != "bay cap reached" && detail != "legacy maxed";
        }

        static void SkipBuy(LongRunState state, GameSession session, string item, int price, string detail)
        {
            string category = BuySkipCategory(detail);
            bool retry = BuySkipRetryable(detail);
            if (retry)
            {
                _buyDeferred.Add(item);
                SaveBuyDeferred(state);
            }

            LogPurchaseSkip(state, session, item, price, category, detail, retry);
            AdvanceBuy(state);
        }

        // Returns "" when active and interactable, otherwise a description.
        static string BuyControlProblem(string name)
        {
            GameObject go = GameObject.Find(name);
            if (go == null || !go.activeInHierarchy)
            {
                return "shop item not present";
            }

            UnityEngine.UI.Selectable selectable = go.GetComponent<UnityEngine.UI.Selectable>();
            if (selectable != null && !selectable.IsInteractable())
            {
                return "shop control disabled";
            }

            return string.Empty;
        }

        static void StartBuyConfirm(GameSession session, GameManager game, string item, int price)
        {
            _pendingBuy = item;
            _pendingPrice = price;
            _pendingBefore = session.Credits;
            _buyBefore = session.Credits;
            _pendingLegacyLevel = -1;
            if (item.StartsWith("Legacy:", StringComparison.Ordinal) && game != null && game.Meta != null)
            {
                _pendingLegacyLevel = LegacyProgress.Level(game.Meta, LegacyPerkOf(item));
            }

            _awaitingBuy = true;
            _buyConfirms += 1;
            TapMenu(0, 0, true, false, false);
        }

        static string HangarSlotName(int slot)
        {
            if (slot == HangarPadNav.PrimarySlot) return "Primary";
            int shop;
            if (HangarPadNav.TryShopIndex(slot, out shop)) return "Buy_" + ShopCatalog.Items[shop].Id;
            if (slot == HangarPadNav.CreditsSlot) return "OpenCredits";
            if (slot == HangarPadNav.EasySlot) return "DiffEasy";
            if (slot == HangarPadNav.NormalSlot) return "DiffNormal";
            if (slot == HangarPadNav.HardSlot) return "DiffHard";
            if (slot == HangarPadNav.GotItSlot || slot == HangarPadNav.TutorialSkipSlot) return "DismissHint";
            if (slot == HangarPadNav.BarrageSlot) return "DoctrineBarrage";
            if (slot == HangarPadNav.LanceSlot) return "DoctrineLance";
            if (slot == HangarPadNav.HunterSlot) return "DoctrineHunter";
            if (slot == HangarPadNav.SettingsSlot) return "SettingsGear";
            if (slot == HangarPadNav.NewRunSlot) return "NewRun";
            if (slot >= HangarPadNav.LegacySlot0 && slot < HangarPadNav.LegacySlot0 + HangarPadNav.LegacyPerkSlots)
                return "LegacyPerk" + (slot - HangarPadNav.LegacySlot0).ToString(CultureInfo.InvariantCulture);
            if (slot == HangarPadNav.HullRepairSlot) return "Buy_HullRepair";
            if (slot == HangarPadNav.ExtraLifeSlot) return "Buy_ExtraLife";
            if (slot == HangarPadNav.ShieldRefillSlot) return "Buy_ShieldRefill";
            if (slot == HangarPadNav.BankSlot) return "Buy_Bank";
            if (slot == HangarPadNav.SinkSlot) return "SinkBay";
            if (slot == HangarPadNav.MetaEntrySlot) return "MetaEntry";
            return string.Empty;
        }

        static readonly int[] NavX = new int[] { 0, 1, 0, -1 };
        static readonly int[] NavY = new int[] { -1, 0, 1, 0 };

        // Input directions: the game inverts vertical stick input for its grid.
        static int FindHangarDirection(string focus, string want, bool[] mask)
        {
            int count = HangarPadNav.SlotCount;
            int from = -1;
            int target = -1;
            for (int i = 0; i < count; i++)
            {
                string name = HangarSlotName(i);
                if (name.Length == 0) continue;
                if (name == focus && (from < 0 || mask[i])) from = i;
                if (name == want && (target < 0 || mask[i])) target = i;
            }

            if (from < 0 || target < 0)
            {
                return from < 0 && target >= 0 ? -2 : -1;
            }

            if (from == target) return -3;
            if (!mask[target]) return -1;

            int[] first = new int[count];
            for (int i = 0; i < count; i++) first[i] = -1;
            bool[] seen = new bool[count];
            Queue<int> queue = new Queue<int>();
            queue.Enqueue(from);
            seen[from] = true;
            while (queue.Count > 0)
            {
                int current = queue.Dequeue();
                for (int d = 0; d < 4; d++)
                {
                    int next = HangarPadNav.StepSelectable(current, NavX[d], -NavY[d], mask);
                    if (next < 0 || next >= count || seen[next]) continue;
                    seen[next] = true;
                    first[next] = current == from ? d : first[current];
                    if (next == target || HangarSlotName(next) == want)
                    {
                        return first[next];
                    }

                    queue.Enqueue(next);
                }
            }

            return -1;
        }

        static bool[] ReadHangarMask()
        {
            bool[] mask = new bool[HangarPadNav.SlotCount];
            for (int i = 0; i < mask.Length; i++)
            {
                if (i == HangarPadNav.GotItSlot || i == HangarPadNav.DoctrineHintSlot
                    || HangarPadNav.IsFirstStartSlot(i))
                {
                    continue;
                }

                string name = HangarSlotName(i);
                mask[i] = name.Length > 0 && BuyControlProblem(name).Length == 0;
            }

            HangarPadNav.ForcePrimarySelectable(mask);
            return mask;
        }

        static bool DirectedWalk(LongRunState state, GameSession session, string focus, string want)
        {
            GameManager game = GameManager.Live;
            if (!CoverageActive(state) || game == null || game.ShowDifficultyChooser
                || PanelActive("SinkShopCanvas") || PanelActive("MetaUnlockCanvas") || PanelActive("SettingsRoot"))
            {
                return false;
            }

            bool known = false;
            for (int i = 0; i < HangarPadNav.SlotCount; i++)
            {
                if (HangarSlotName(i) == want && want.Length > 0)
                {
                    known = true;
                    break;
                }
            }

            if (!known) return false;
            int direction = FindHangarDirection(focus, want, ReadHangarMask());
            if (direction == -2)
            {
                TapMenu(0, 0, false, true, false);
                NoteHangar(state, session, "coverage-walk-reset", focus, HangarControl(focus), want, false);
                return true;
            }

            if (direction < 0) return false;
            TapMenu(NavX[direction], NavY[direction], false, false, false);
            NoteHangar(state, session, "coverage-walk", focus, HangarControl(focus), want, false);
            return true;
        }

        const int LaunchConfirmCap = 2;
        const int LaunchFallbackCycles = 3;
        static string _launchPhase = string.Empty;
        static int _launchConfirms;
        static int _launchStage;
        static int _launchCycles;
        static int _launchWait;
        static int _launchHintCancels;
        static bool _launchPostTutorialPending;
        static bool _sawTutorial;
        static int _launchStartFromFrame = -1;
        static string _launchStartPhase = string.Empty;

        static void ResetLaunch()
        {
            _launchConfirms = 0;
            _launchStage = 0;
            _launchCycles = 0;
            _launchWait = 0;
            _launchHintCancels = 0;
        }

        // Returns the next input: confirm, cancel, start, away, refocus, or fail.
        static string NextLaunchAction(bool primaryUsable)
        {
            if (_launchStage == 0)
            {
                if (_launchConfirms < LaunchConfirmCap && primaryUsable && !_launchPostTutorialPending)
                {
                    _launchConfirms += 1;
                    return "confirm";
                }

                if (_launchPostTutorialPending || !primaryUsable)
                {
                    // Use the hangar Start shortcut, which worked after the
                    // tutorial in the recorded run and does not depend on
                    // the Primary button accepting a UI submit.
                    _launchPostTutorialPending = false;
                    _launchConfirms = LaunchConfirmCap;
                    return "start";
                }

                _launchStage = 1;
            }

            if (_launchStage == 1)
            {
                _launchStage = 2;
                return "cancel";
            }

            if (_launchStage == 2)
            {
                _launchStage = 3;
                return "start";
            }

            _launchCycles += 1;
            if (_launchCycles >= LaunchFallbackCycles)
            {
                return "fail";
            }

            _launchStage = 4;
            return "away";
        }

        static void HoldCoverageStart(string phase)
        {
            TapMenu(0, 0, false, false, true);
            _launchStartFromFrame = Time.frameCount;
            _launchStartPhase = phase;
        }

        static void TickCoverageStart()
        {
            if (_launchStartFromFrame < 0) return;
            GameManager game = GameManager.Live;
            if (game == null || game.Session == null
                || PhaseName(game.Session.Phase) != _launchStartPhase
                || Time.frameCount > _launchStartFromFrame + 1
                || Time.realtimeSinceStartup - _menuPulseAt > 0.30f)
            {
                _launchStartFromFrame = -1;
                return;
            }

            GamepadInput.SetEditorPump(true, 0f, 0f, 0f, 0f, false);
            GamepadInput.SetEditorMenu(0, 0, false, false, true);
        }

        static bool CoverageHangarOverlays(LongRunState state, GameManager game, GameSession session, string focus)
        {
            if (!CoverageActive(state)) return false;
            string[] overlays = new string[] { "RunSetupCanvas", "SinkShopCanvas", "MetaUnlockCanvas", "EndCreditsRoot" };
            for (int i = 0; i < overlays.Length; i++)
            {
                if (PanelActive(overlays[i]))
                {
                    TapMenu(0, 0, false, true, false);
                    NoteHangar(state, session, "coverage-close-overlay", focus, HangarControl(focus), overlays[i], false);
                    return true;
                }
            }

            if (_launchHintCancels < 1 && (PanelActive("FirstHangarHint") || PanelActive("DoctrineIntro")))
            {
                _launchHintCancels += 1;
                TapMenu(0, 0, false, true, false);
                NoteHangar(state, session, "coverage-dismiss-hint", focus, HangarControl(focus), "hangar-hint", false);
                return true;
            }

            return false;
        }

        static void DriveCoverageLaunch(LongRunState state, GameManager game, GameSession session, string focusName, string control, string panels)
        {
            bool usable = !game.MenuInputBlocked() && BuyControlProblem("Primary").Length == 0;
            if (!usable && _launchWait < 4)
            {
                _launchWait += 1;
                NoteHangar(state, session, "coverage-wait-primary", focusName, control, panels, false);
                return;
            }

            string action = NextLaunchAction(usable);
            bool fallback = _launchStage > 0;
            if (action == "fail")
            {
                state.HarnessFault = 1;
                state.Fault = "hangar launch fallback exhausted";
                state.Phase = "stop";
                state.ExitAsked = 0;
                Save(state);
                Debug.LogError("LongRun FAIL: hangar launch fallback exhausted");
                return;
            }

            bool hit = false;
            string log = "continue-reachable";
            if (action == "confirm")
            {
                Seed(state);
                hit = TapMenu(0, 0, true, false, false);
            }
            else if (action == "cancel")
            {
                TapMenu(0, 0, false, true, false);
                log = "backoff-cancel";
            }
            else if (action == "start")
            {
                Seed(state);
                HoldCoverageStart(PhaseName(session.Phase));
                log = "start-exit";
            }
            else if (action == "away")
            {
                TapMenu(0, -1, false, false, false);
                log = "backoff-nav";
            }

            if (action == "confirm" || action == "start")
            {
                _hangarRepeats += 1;
                state.ContinueChecks += 1;
                if (session.Credits == 0 && state.ContinueChecks == 1)
                {
                    LogEvent(state, "transition", "zero-credits", WorldOf(session), session.WaveIndex, 0, session.Lives,
                        ",\"reachable\":true,\"input\":\"" + (action == "start" ? "start" : "confirm") + "\"");
                }
            }

            NoteHangar(state, session, log, focusName, control, panels, hit);
            if (fallback)
            {
                NotePilotDecision(state, session, "stall primary-confirm-repeated focus=" + focusName + " panels=" + panels
                    + " fallback=" + action + " primaryUsable=" + usable);
            }
        }

        static bool CoverageLaunchAway(LongRunState state, GameSession session, string focusName, string control, string panels)
        {
            if (!CoverageActive(state) || _launchStage != 4 || focusName == "Primary") return false;
            // Return to Next Wave with d-pad input; Start and Cancel remain reserved.
            int direction = FindHangarDirection(focusName, "Primary", ReadHangarMask());
            if (direction >= 0)
            {
                TapMenu(NavX[direction], NavY[direction], false, false, false);
            }
            else
            {
                TapMenu(0, 0, false, true, false);
            }

            NoteHangar(state, session, "coverage-refocus", focusName, control, panels, false);
            return true;
        }


        static string VisualFocus(string[] names)
        {
            for (int i = 0; i < names.Length; i++)
            {
                GameObject go = GameObject.Find(names[i]);
                if (go == null || !go.activeInHierarchy) continue;
                Transform fill = go.transform.Find("FocusFill");
                if (fill != null && fill.gameObject.activeSelf) return names[i];
            }

            return "null";
        }

        static string PauseFocusName()
        {
            string visual = VisualFocus(new string[] { "PauseResume", "PauseSettings", "PauseAbort", "PauseQuit" });
            return visual != "null" ? visual : FocusName();
        }

        static string ConfirmFocusName()
        {
            string visual = VisualFocus(new string[] { "ConfirmYes", "ConfirmNo" });
            return visual != "null" ? visual : FocusName();
        }

        static void ConfirmVisual(string name)
        {
            // Pause and confirmation dialogs clear the EventSystem selection.
            // Send one player Confirm; the game routes it to its highlighted control.
            if (FocusName() == name)
            {
                TapMenu(0, 0, true, false, false);
            }
            else
            {
                PulseMenu(0, 0, true, false, false, false);
                _startHold = 0;
            }
        }


        static int _menuEndMode; // 0 idle/running, 1 capturing gameover, 2 capturing quit
        static float _menuEndCaptureAt = -1f;
        static bool _menuEndWantPass;
        static string _menuEndDetail = string.Empty;
        static string _menuEndStep = string.Empty;
        static int _quitActions;
        static string _quitPath = string.Empty;
        static float _quitStartedAt = -1f;
        static bool _quitAbortSent;
        static float _stopShotAt = -1f;

        static void ResetMenuEnd()
        {
            _menuEndMode = 0;
            _menuEndCaptureAt = -1f;
            _menuEndWantPass = false;
            _menuEndDetail = string.Empty;
            _menuEndStep = string.Empty;
            _quitActions = 0;
            _quitPath = string.Empty;
            _quitStartedAt = -1f;
            _quitAbortSent = false;
            _stopShotAt = -1f;
        }

        static string[] MenuLines(LongRunState state)
        {
            string path = Path.Combine(state.OutDir, "menu_test.txt");
            return File.Exists(path) ? File.ReadAllLines(path) : new string[0];
        }

        static bool MenuResultLogged(string[] lines, string step)
        {
            for (int i = 0; i < lines.Length; i++)
            {
                string line = lines[i];
                string body;
                if (line.StartsWith("PASS ", StringComparison.Ordinal)) body = line.Substring(5);
                else if (line.StartsWith("FAIL ", StringComparison.Ordinal)) body = line.Substring(5);
                else continue;

                int space = body.IndexOf(' ');
                string name = space < 0 ? body : body.Substring(0, space);
                if (name == step) return true;
                if (step == "quit" && (name == "quit-no")) return true;
            }

            return false;
        }

        static void StopAfterMenu(LongRunState state)
        {
            state.Phase = "stop";
            state.ExitAsked = 0;
            Save(state);
        }

        static string TerminalShot(string step)
        {
            return step == "gameover" ? "menu_gameover.png" : "menu_quit_focus.png";
        }

        // Starts or waits for a UI screenshot. Returns true when finished.
        static bool FinishMenuCapture(LongRunState state, string file, out bool ok)
        {
            ok = false;
            string path = Path.Combine(state.OutDir, "frames", file);
            if (_menuEndCaptureAt < 0f) _menuEndCaptureAt = Time.realtimeSinceStartup;

            if (_uiShot != null)
            {
                if (!_uiShot.Finished)
                {
                    if (Time.realtimeSinceStartup - _menuEndCaptureAt < 3f) return false;
                    DestroyUiShot();
                    return true;
                }

                if (_uiShot.FilePath == path)
                {
                    ok = _uiShot.Ok && File.Exists(path);
                    DestroyUiShot();
                    return true;
                }

                DestroyUiShot();
            }

            if (Time.realtimeSinceStartup - _menuEndCaptureAt >= 3f) return true;
            if (!EditorApplication.isPlaying) return true;
            if (!BeginUiShot(path)) return true;
            return false;
        }

        static void BeginMenuCapture(string step, bool pass, string detail)
        {
            _menuEndMode = step == "gameover" ? 1 : 2;
            _menuEndStep = step;
            _menuEndWantPass = pass;
            _menuEndDetail = detail;
            _menuEndCaptureAt = -1f;
        }

        static bool CompleteMenuCapture(LongRunState state)
        {
            bool ok;
            string file = _menuEndWantPass ? TerminalShot(_menuEndStep) : "menu_" + _menuEndStep + "_fail.png";
            if (!FinishMenuCapture(state, file, out ok)) return false;
            bool pass = _menuEndWantPass && ok;
            string detail = _menuEndDetail;
            if (!ok && _menuEndWantPass) detail += " reason=screenshot not saved";
            NoteMenuStep(state, _menuEndStep, pass, detail + " screenshot=" + (ok ? "frames/" + file : "none"));
            _menuEndMode = 0;
            _menuEndCaptureAt = -1f;
            _menuStepAt += 1;
            state.ProgressUtc = DateTime.UtcNow.Ticks;
            return true;
        }

        // Called when the game itself enters Failed. Returns true if the menu
        // test takes over from the normal continue/new-run checks.
        static bool BeginTerminalMenu(LongRunState state)
        {
            if (!CoverageActive(state) || state.MenuCheck.Length == 0) return false;
            int target = -1;
            for (int i = _menuStepAt; i < _menuStepCount; i++)
            {
                if (_menuSteps[i] == "gameover" || _menuSteps[i] == "quit")
                {
                    target = i;
                    break;
                }
            }

            if (target < 0) return false;
            for (int i = _menuStepAt; i < target; i++)
            {
                string earlier = _menuSteps[i];
                if (!MenuResultLogged(MenuLines(state), earlier))
                {
                    NoteMenuStep(state, earlier, false, "reason=game over before this step completed");
                }
            }

            _menuStepAt = target;
            _menuSub = 0;
            state.Phase = "menuEnd";
            state.ExitAsked = 0;
            state.ProgressUtc = DateTime.UtcNow.Ticks;
            Save(state);
            return true;
        }

        static void TickTerminalMenu(LongRunState state, GameManager game, GameSession session)
        {
            GamepadInput.SetEditorPump(true, 0f, 0f, 0f, 0f, false);
            if (Elapsed(state) >= state.Minutes * 60.0)
            {
                StopAfterMenu(state);
                return;
            }

            if (_menuEndMode != 0)
            {
                if (CompleteMenuCapture(state)) EndTerminalStep(state, session);
                Save(state);
                return;
            }

            if (_menuStepAt >= _menuStepCount)
            {
                StopAfterMenu(state);
                return;
            }

            string step = _menuSteps[_menuStepAt];
            if (step != "gameover" && step != "quit")
            {
                StopAfterMenu(state);
                return;
            }

            if (Time.realtimeSinceStartup - _menuPulseAt < 0.35f) return;

            // Give a newly shown game-over card a moment to become visible.
            if (step == "gameover" && Since(state.StepUtc) < 1.0) return;

            if (step == "gameover") DriveGameOverCheck(state, game, session);
            else DriveQuitCheck(state, session);
            Save(state);
        }

        static void EndTerminalStep(LongRunState state, GameSession session)
        {
            if (_menuStepAt < _menuStepCount && _menuSteps[_menuStepAt] == "quit")
            {
                state.Phase = "menuEnd";
                return;
            }

            if (state.Phase == "menuEnd")
            {
                StopAfterMenu(state);
            }
        }

        static void TrackQuitFocus(string focus)
        {
            if (_quitPath.Length == 0)
            {
                _quitPath = focus;
                return;
            }

            int last = _quitPath.LastIndexOf('>');
            string previous = last < 0 ? _quitPath : _quitPath.Substring(last + 1);
            if (previous != focus && _quitPath.Length < 400) _quitPath += ">" + focus;
        }


        static readonly Queue<string> _capturedKills = new Queue<string>();
        static int _killerConsumed;
        static string _deathRun = null;

        static string DamageField(string line, string name)
        {
            string key = " " + name + "=";
            int at = line.IndexOf(key, StringComparison.Ordinal);
            if (at < 0) return string.Empty;
            at += key.Length;
            int end = line.IndexOf(' ', at);
            return end < 0 ? line.Substring(at) : line.Substring(at, end - at);
        }

        static bool ParseLethalDamage(string line, out DamageHit hit)
        {
            hit = new DamageHit();
            if (string.IsNullOrEmpty(line) || !line.StartsWith("damage ", StringComparison.Ordinal)) return false;
            int hullAt = line.LastIndexOf(" hull=", StringComparison.Ordinal);
            if (hullAt < 0) return false;

            string prefix = line.Substring(0, hullAt);
            if (DamageField(prefix, "applied") != "True") return false;
            string hull = DamageField(line.Substring(hullAt), "hull");
            int arrow = hull.IndexOf("->", StringComparison.Ordinal);
            if (arrow < 0) return false;
            int before;
            int after;
            if (!int.TryParse(hull.Substring(0, arrow), NumberStyles.Integer, CultureInfo.InvariantCulture, out before)
                || !int.TryParse(hull.Substring(arrow + 2), NumberStyles.Integer, CultureInfo.InvariantCulture, out after))
            {
                return false;
            }

            if (before <= 0 || after > 0) return false;
            DamageCause cause;
            EnemyKind kind;
            if (!Enum.TryParse(DamageField(prefix, "cause"), out cause)
                || !Enum.TryParse(DamageField(prefix, "kind"), out kind))
            {
                return false;
            }

            int modifierAt = prefix.IndexOf(" modifier=", StringComparison.Ordinal);
            hit.Cause = cause;
            hit.Kind = kind;
            hit.HullLost = before - after;
            hit.Elite = DamageField(prefix, "elite") == "True";
            hit.Modifier = modifierAt >= 0 ? prefix.Substring(modifierAt + 10) : string.Empty;
            int wave;
            int.TryParse(DamageField(prefix, "wave"), NumberStyles.Integer, CultureInfo.InvariantCulture, out wave);
            hit.Wave = wave;
            return true;
        }

        static void SaveKillerState()
        {
            if (_deathRun == null) return;
            SessionState.SetString("LongRun.KillerState", _deathRun + "\n"
                + _killerConsumed.ToString(CultureInfo.InvariantCulture) + "\n"
                + string.Join("\n", _capturedKills.ToArray()));
        }

        static void SyncKillerState(string dir)
        {
            if (_deathRun == dir) return;
            // Capture can occur before the first NoteLife; keep captures made
            // for this directory.
            bool hadCaptures = _deathRun == null && _capturedKills.Count > 0;
            _deathRun = dir;
            if (hadCaptures)
            {
                SaveKillerState();
                return;
            }

            _capturedKills.Clear();
            _killerConsumed = 0;
            string saved = SessionState.GetString("LongRun.KillerState", string.Empty);
            string[] parts = saved.Split('\n');
            if (parts.Length >= 2 && parts[0] == dir)
            {
                int.TryParse(parts[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out _killerConsumed);
                for (int i = 2; i < parts.Length; i++)
                {
                    if (parts[i].Length > 0) _capturedKills.Enqueue(parts[i]);
                }
            }
        }

        static void CaptureDamageTrace(string line)
        {
            LongRunDeathLog.Append(line);
            DamageHit hit;
            if (!ParseLethalDamage(line, out hit)) return;
            GameManager game = GameManager.Live;
            if (game != null && game.TutorialActive) return;
            string dir = SessionState.GetString("LongRun.Out", string.Empty);
            if (dir.Length == 0) return;
            SyncKillerState(dir);
            _capturedKills.Enqueue(line);
            SaveKillerState();
        }

        static bool FallbackLethalDamage(string[] lines, int consumed, out DamageHit hit, out int total)
        {
            hit = new DamageHit();
            total = 0;
            bool found = false;
            for (int i = 0; i < lines.Length; i++)
            {
                DamageHit candidate;
                if (!ParseLethalDamage(lines[i], out candidate)) continue;
                total += 1;
                hit = candidate;
                found = true;
            }

            if (!found || total <= consumed)
            {
                hit = new DamageHit();
                return false;
            }

            return true;
        }

        static int CountLethalDamage(string[] lines)
        {
            int count = 0;
            for (int i = 0; i < lines.Length; i++)
            {
                DamageHit hit;
                if (ParseLethalDamage(lines[i], out hit)) count++;
            }

            return count;
        }


        static bool FinalizeMenuChecks(LongRunState state)
        {
            if (!CoverageActive(state) || string.IsNullOrEmpty(state.MenuCheck) || string.IsNullOrEmpty(state.OutDir))
            {
                return true;
            }

            string[] requested = state.MenuCheck.Split(',');
            string[] lines = MenuLines(state);
            List<string> missing = new List<string>();
            for (int i = 0; i < requested.Length; i++)
            {
                string step = requested[i];
                if ((step == "gameover" || step == "quit") && !missing.Contains(step) && !MenuResultLogged(lines, step))
                {
                    missing.Add(step);
                }
            }

            bool pendingShot = _uiShot != null;
            if (missing.Count == 0 && !pendingShot)
            {
                return true;
            }

            if (_stopShotAt < 0f) _stopShotAt = Time.realtimeSinceStartup;
            bool timedOut = Time.realtimeSinceStartup - _stopShotAt >= 3f;
            if (_uiShot != null && !_uiShot.Finished && !timedOut)
            {
                return false;
            }

            string shot = "none";
            if (missing.Count > 0)
            {
                string path = Path.Combine(state.OutDir, "frames", "menu_stopped.png");
                if (_uiShot != null && _uiShot.FilePath != path)
                {
                    DestroyUiShot();
                }

                if (_uiShot == null && !timedOut && EditorApplication.isPlaying && !_stopShotRequested)
                {
                    _stopShotRequested = true;
                    if (BeginUiShot(path)) return false;
                }

                if (_uiShot != null && _uiShot.FilePath == path && _uiShot.Finished && _uiShot.Ok && File.Exists(path))
                {
                    shot = "frames/menu_stopped.png";
                }

                string reason = !string.IsNullOrEmpty(state.Fault) ? state.Fault
                    : (Elapsed(state) >= state.Minutes * 60.0 ? "time limit reached" : "run stopped before this step");
                reason = reason.Replace("\r", " ").Replace("\n", " ");
                for (int i = 0; i < missing.Count; i++)
                {
                    NoteMenuStep(state, missing[i], false, "reason=not reached: " + reason + " screenshot=" + shot);
                }
            }

            DestroyUiShot();
            return true;
        }

        static bool _stopShotRequested;
    }
}
