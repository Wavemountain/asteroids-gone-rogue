using System;
using UnityEngine;

namespace AsteroidsGoneRogue
{
    public sealed class GameManager : MonoBehaviour
    {
        private GameSession _session;
        private PlayerLoadout _loadout;
        private WaveManager _waves;
        private HangarShop _shop;
        private GameUi _ui;
        private ContentFactory _factory;
        private ShipController _ship;
        private HangarShipPreview _hangarPreview;
        private FollowCamera _follow;
        private readonly HitstopBudget _hitstop = new HitstopBudget();
        private readonly TransitionTimeline _feel = new TransitionTimeline();
        private float _deathArmElapsed;
        private int _deathArming;
        private bool _pendingDeathStructured;
        private string _pendingDeathText = string.Empty;
        private DamageCause _pendingDeathCause = DamageCause.Unknown;
        private EnemyKind _pendingDeathKind = EnemyKind.Mid01;
        private bool _keepDailyOnReset;
        private int _grantedStartShield;
        private int _grantedStartCredits;
        private int _startWeaponDebt;

        public static GameManager Live { get; private set; }

        public GameSession Session
        {
            get { return _session; }
        }

        public event Action StateChanged;

        public bool LastRunWasNewBest { get; private set; }

        public LocalBest Best { get; private set; }

        public LocalBest SessionBest { get; private set; }

        public HangarPersist Persist { get; private set; }

        public SinkProfileData Sinks { get; private set; }

        public AchievementPersist Achievements { get; private set; }

        public MetaData Meta { get; private set; }

        public RunSaveData PendingContinue { get; private set; }

        public int ActiveRunId { get; private set; }

        public int ActiveDailySeed { get; private set; }

        public int ActiveDailyDate { get; private set; }

        public int ActiveMutatorMask { get; private set; }

        public int StartWeaponDebt
        {
            get { return _startWeaponDebt; }
        }

        public int PendingUnlockBits { get; private set; }

        public bool ShipModelMissing
        {
            get { return ShipCatalog.ModelMissing; }
        }

        public bool WaveTimeBest { get; private set; }

        public bool WaveComboBest { get; private set; }

        private const string WaveBestSecondsKey = "agr.wave.bestSeconds";
        private const string WaveBestComboKey = "agr.wave.bestCombo";
        private float _waveBestSeconds;
        private int _waveBestCombo;

        public DailyBoardData Daily { get; private set; }

        public ShipHealth PlayerHealth
        {
            get { return _ship != null ? _ship.Health : null; }
        }

        private readonly BoonRun _boonRun = new BoonRun();
        private int _boonChosenFrame = -1;

        public BoonRun Boons
        {
            get { return _boonRun; }
        }

        public bool BoonChoiceOpen
        {
            get { return _boonRun != null && _boonRun.Pending; }
        }

        private bool _runLaunched;

        private bool _legacyApplied;

        private readonly TutorialRun _tutorial = new TutorialRun();

        private bool _skipTutorialRedirect;

        private float _tutorialEmptySeconds;

        private int _tutorialLives = DifficultySettings.NormalStartLives;

        private int _tutorialStreak;

        public bool TutorialActive
        {
            get { return _tutorial != null && _tutorial.Active; }
        }

        public int TutorialPrompt
        {
            get { return _tutorial != null ? _tutorial.Prompt : 0; }
        }

        public bool TutorialPending
        {
            get { return FirstRunRules.TutorialPending(Meta); }
        }

        public bool ShowDifficultyChooser
        {
            get
            {
                if (HasContinueOffer)
                {
                    return false;
                }

                int chosenFlag = Meta != null ? Meta.DifficultyChosen : 0;
                bool prefsPresent = DifficultySettings.HasSavedChoice();
                bool hasProgress = FirstRunRules.HasRunOrHighscore(Meta);
                if (!hasProgress && Best != null && Best.HasRecord)
                {
                    hasProgress = true;
                }

                return FirstRunRules.ShowDifficultyChooser(chosenFlag, prefsPresent, hasProgress);
            }
        }

        public bool HasContinueOffer
        {
            get { return PendingContinue != null; }
        }

        public bool LegacyShopOpen
        {
            get
            {
                GamePhase phase = _session != null ? _session.Phase : GamePhase.Hangar;
                return LegacyProgress.ShopVisible(phase, HasContinueOffer, _runLaunched);
            }
        }

        public void Initialize(
            GameSession session,
            PlayerLoadout loadout,
            WaveManager waves,
            HangarShop shop,
            GameUi ui,
            ContentFactory factory,
            ShipController ship)
        {
            Live = this;
            _session = session;
            _loadout = loadout;
            _waves = waves;
            _shop = shop;
            _ui = ui;
            _factory = factory;
            _ship = ship;
            _hangarPreview = ship != null ? ship.GetComponent<HangarShipPreview>() : null;
            _follow = UnityEngine.Object.FindAnyObjectByType<FollowCamera>();
            Best = LocalBest.Load();
            SessionBest = new LocalBest();
            Persist = HangarPersist.Load();
            Sinks = SinkProfileStore.Load();
            SinkRuntime.Apply(Sinks);
            Daily = DailyBoardStore.Load();
            Achievements = AchievementPersist.Load();
            Meta = RunSaveStore.LoadMeta();
            FoldMetaHistory();
            RunSaveData loaded;
            if (RunSaveStore.TryLoadRun(out loaded))
            {
                PendingContinue = loaded;
            }

            LastRunWasNewBest = false;
            _waveBestSeconds = PlayerPrefs.GetFloat(WaveBestSecondsKey, 0f);
            _waveBestCombo = PlayerPrefs.GetInt(WaveBestComboKey, 0);
        }

        public void PresentDailyForCapture(int packed, int seed)
        {
            ActiveDailyDate = packed;
            ActiveDailySeed = seed;
        }

        public void EnterHangar()
        {
            DifficultySettings.EnsureLoaded();
            if (PendingContinue != null && RunSaveCodec.AbandonedWaveEndsRun(PendingContinue))
            {
                ConcludeAbandonedLastLife(PendingContinue);
                return;
            }

            if (_session.Lives <= 0)
            {
                ResetFullRun();
            }
            else if (PendingContinue == null)
            {
                EnsureRunId();
                ApplyLegacyToNewRun();
            }
            else
            {
                _startWeaponDebt = PendingContinue.StartWeaponDebt;
            }

            _session.ReturnToHangar();
            _ship.SetInputEnabled(false);
            _ship.ResetForWave(_loadout.State);
            SyncShipChoice();
            _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            PushPreviewFittings(_loadout != null ? _loadout.State : null);
            RaiseStateChanged();
        }

        private void PushPreviewFittings(LoadoutState state)
        {
            if (_hangarPreview == null)
            {
                return;
            }

            int upgradeMask = state != null ? RunSaveCodec.PackUpgrades(state) : 0;
            int mk2Mask = state != null ? state.Mk2Mask : 0;
            int paintId;
            int trailId;
            ResolveCosmeticIds(out paintId, out trailId);
            _hangarPreview.SetFittings(upgradeMask, mk2Mask, paintId, trailId);
        }

        public void SetDifficulty(DifficultyGrade grade)
        {
            DifficultySettings.SetGrade(grade);
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            FirstRunRules.MarkDifficultyChosen(Meta);
            RunSaveStore.TrySaveMeta(Meta);
            if (_session != null && _session.Phase != GamePhase.Playing)
            {
                _session.ResetLives(DifficultySettings.StartLives);
            }

            if (_ship != null && _session != null && _session.Phase != GamePhase.Playing)
            {
                _ship.ResetForWave(_loadout.State);
                _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            }

            RaiseStateChanged();
        }

        public void PreviewUpgrade(UpgradeId id)
        {
            if (_session == null || _session.Phase == GamePhase.Playing || _loadout == null)
            {
                return;
            }

            LoadoutState preview = _loadout.State.WithPreview(id);
            _factory.ApplyLoadoutVisuals(_ship, preview, _loadout.State);
            if (_hangarPreview != null)
            {
                _hangarPreview.SetInteractionHold(true);
                PushPreviewFittings(preview);
                _hangarPreview.NotifyVisualsChanged();
            }
        }

        public void ClearUpgradePreview()
        {
            if (_ship == null || _loadout == null)
            {
                return;
            }

            _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            if (_hangarPreview != null)
            {
                _hangarPreview.SetInteractionHold(false);
                PushPreviewFittings(_loadout.State);
                _hangarPreview.NotifyVisualsChanged();
            }
        }

        public bool TryBuySink(int sinkId)
        {
            if (_session == null || !_session.ShopOpen)
            {
                return false;
            }

            if (Sinks == null)
            {
                Sinks = SinkProfileCodec.Fresh();
            }

            SinkProfileData next;
            int price;
            if (!SinkRules.TryPurchase(Sinks, sinkId, _session.Credits, out next, out price))
            {
                return false;
            }

            if (price > 0 && !_session.TrySpend(price))
            {
                return false;
            }

            Sinks = next;
            SinkProfileStore.Save(Sinks);
            if (Meta != null && ShopSinkCatalog.IsPaint(sinkId))
            {
                Meta.SelectedPaint = -1;
                RunSaveStore.TrySaveMeta(Meta);
            }

            if (Meta != null && ShopSinkCatalog.IsTrail(sinkId))
            {
                Meta.SelectedTrail = -1;
                RunSaveStore.TrySaveMeta(Meta);
            }

            SinkRuntime.Apply(Sinks);
            ApplyMetaCosmetics();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayHangarPurchase();
            }

            NotifyLoadoutChanged();
            return true;
        }

        public bool TryGrantExtraLife()
        {
            if (TutorialActive)
            {
                return false;
            }

            if (_session == null || !_session.TryGainLife())
            {
                return false;
            }

#if UNITY_EDITOR
            LongRunTrace.Life("extra-life-grant", _session.Lives - 1, _session.Lives);
#endif
            _session.NoteExtraLife();
            if (AchievementCatalog.ShouldUnlockExtraLifeStreak(_session.ExtraLifeStreak))
            {
                TryUnlockAchievement(AchievementId.ExtraLifeStreak);
            }

            RaiseStateChanged();
            return true;
        }

        public void NotifyPlayerHit()
        {
            if (_session == null || _session.Phase != GamePhase.Playing)
            {
                return;
            }

            if (_session.Wave != null && !TutorialActive)
            {
                _session.Wave.BreakCombo();
            }

            _session.MarkWaveHit();
            PersistWaveVitals();
        }

        public void NoteWaveDamage(int shieldLost, int hullLost)
        {
            if (TutorialActive || _session == null || _session.Phase != GamePhase.Playing || _session.Wave == null)
            {
                return;
            }

            _session.Wave.NoteDamage(shieldLost, hullLost);
        }

        /// <summary>
        /// Editor stop and a real quit do not pass through the hangar writer.
        /// Refresh the in-progress snapshot so Continue keeps the hull and
        /// shield the ship actually has, not the full bar from wave start.
        /// </summary>
        private void OnApplicationQuit()
        {
            PersistWaveVitals();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.ReleaseMusicLowPass();
            }
        }

        public bool TryChooseBoon(int index)
        {
            if (_boonRun == null || Time.frameCount == _boonChosenFrame)
            {
                return false;
            }

            if (!_boonRun.TryChoose(index))
            {
                return false;
            }

            _boonChosenFrame = Time.frameCount;
            BoonHooks.Sync(_boonRun);
            RaiseStateChanged();
            return true;
        }

        public void StartWave()
        {
            bool fromRetry = _skipTutorialRedirect;
            _skipTutorialRedirect = false;
            if (!_session.CanStartWave)
            {
                return;
            }

            if (!fromRetry && ShowDifficultyChooser)
            {
                return;
            }

            if (!fromRetry && _session.Phase == GamePhase.Hangar && TutorialPending)
            {
                StartTutorial();
                return;
            }

            if (BoonChoiceOpen)
            {
                return;
            }

            bool retrying = _session.Phase == GamePhase.Failed;
            if (GameSession.PrimaryRestartsRun(_session.Phase))
            {
                ResetFullRun();
                if (_ship != null)
                {
                    _ship.SetInputEnabled(false);
                    _ship.ResetForWave(_loadout.State);
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }

                RaiseStateChanged();
                return;
            }

            if (_hangarPreview != null)
            {
                _hangarPreview.SetActive(false);
            }

            _runLaunched = true;
            EnsureRunId();
            _session.BeginWave();
            RememberDailyPlay();
            _session.MarkWaveStarted();
            BindGameplaySeed();
            _ship.ResetForWave(_loadout.State, false, true);
            ApplyWaveFairness();
            _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            _ship.SetInputEnabled(true);
            int world = ContentFactory.WorldIndexForWave(_session.WaveIndex);
            TryAwardWorldMedal(world);
            if (AchievementCatalog.ShouldUnlockDeepOrbit(_session.WaveIndex))
            {
                TryUnlockAchievement(AchievementId.DeepOrbit);
            }

            if (_factory != null)
            {
                _factory.SetHangarDressingVisible(false);
            }

            _waves.SpawnWave(_session.WaveIndex);
            bool eliteWave = WaveModifier.IsElite(_session.WaveIndex);
            if (eliteWave && _ui != null)
            {
                _ui.AnnounceEliteWave(_session.WaveIndex);
            }
            else
            {
                string beat = MedalCatalog.WorldEntryBeat(world);
                if (!string.IsNullOrEmpty(beat) && _ui != null)
                {
                    _ui.AnnounceMedalBeat(beat, MedalCatalog.WorldEntryFlashSeconds(world));
                }
            }

            if (!retrying && eliteWave && AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayEliteSting();
            }

            RaiseStateChanged();
            WriteWaveProgress();
        }

        public void ContinueFromResults()
        {
            if (_session.Phase == GamePhase.WaveClear || _session.Phase == GamePhase.Failed)
            {
                _session.ReturnToHangar();
                _ship.SetInputEnabled(false);
                PreserveShip(true);
                RaiseStateChanged();
            }
        }

        public void AbortWave()
        {
            if (TutorialActive)
            {
                SkipTutorial();
                return;
            }

            if (_session == null || _session.Phase != GamePhase.Playing)
            {
                return;
            }

            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
            }

            if (_waves != null)
            {
                _waves.DespawnAll();
            }

            _session.AbortToHangar();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayAbortWhoosh();
            }

            if (_ship != null)
            {
                PreserveShip(true);
            }

            RaiseStateChanged();
        }

        public void NotifySoftLockAbort()
        {
            if (TutorialActive)
            {
                int threatsLeft = _waves != null ? _waves.RemainingThreats : 0;
                if (FirstRunRules.ShouldFinishEmptyTutorial(threatsLeft, TutorialPrompt, _tutorialEmptySeconds))
                {
                    FinishTutorial();
                    return;
                }

                if (threatsLeft <= 0)
                {
                    return;
                }

                SoftResetTutorialShip();
                return;
            }

            AbortWave();
        }

        public void SetSoftLockHint(bool stranded)
        {
            if (_ui != null)
            {
                _ui.SetAbortUrgent(stranded);
            }
        }

        public void AddBonusScore(int amount)
        {
            if (TutorialActive)
            {
                return;
            }

            if (_session == null || _session.Phase != GamePhase.Playing || amount <= 0)
            {
                return;
            }

            int scaledBonus = MutatorRules.ScaleScore(amount, ActiveMutatorMask);
            _session.AddScore(scaledBonus);
            RaiseStateChanged();
        }

        public void NotifyThreatDestroyed(int scoreValue)
        {
            if (_session.Phase != GamePhase.Playing)
            {
                return;
            }

            if (!TutorialActive)
            {
                int scaledThreat = MutatorRules.ScaleScore(scoreValue, ActiveMutatorMask);
                _session.AddScore(scaledThreat);
                if (_session.Wave != null)
                {
                    _session.Wave.NoteKill();
                }
            }

            if (_waves.RemainingThreats <= 0)
            {
                if (TutorialActive)
                {
                    FinishTutorial();
                }
                else if (_ship != null && _ship.Health != null && _ship.Health.Hull <= 0)
                {
                    RaiseStateChanged();
                }
                else
                {
                    BeginWaveClear();
                }
            }
            else
            {
                RaiseStateChanged();
            }
        }

        public void NoteTutorialPickup()
        {
            if (_tutorial == null || !TutorialActive)
            {
                return;
            }

            _tutorial.NotePickup();
        }

        public void TickTutorial(bool moved, bool fired)
        {
            if (_tutorial == null || !TutorialActive)
            {
                return;
            }

            int before = _tutorial.Prompt;
            if (moved)
            {
                _tutorial.NoteMove();
            }

            if (_tutorial.Prompt == before && fired)
            {
                _tutorial.NoteFire();
            }

            if (_tutorial.Prompt == before && _waves != null)
            {
                _tutorial.NoteThreats(_waves.RemainingThreats);
            }

            int threatsLeft = _waves != null ? _waves.RemainingThreats : 0;
            float delta = Time.unscaledDeltaTime;
            _tutorialEmptySeconds = FirstRunRules.NextEmptySeconds(_tutorialEmptySeconds, threatsLeft, delta);
            if (FirstRunRules.ShouldFinishEmptyTutorial(threatsLeft, _tutorial.Prompt, _tutorialEmptySeconds))
            {
                FinishTutorial();
            }
        }

        public void SkipTutorial()
        {
            if (TutorialActive)
            {
                FinishTutorial();
                return;
            }

            if (!TutorialPending)
            {
                return;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            FirstRunRules.MarkTutorialDone(Meta);
            RunSaveStore.TrySaveMeta(Meta);
            RaiseStateChanged();
        }

        /// <summary>
        /// Close the first-start card. Stores the highlighted grade, or Normal
        /// when the player never moved off the default, and skips the guided wave.
        /// </summary>
        public void SkipFirstStart(DifficultyGrade grade)
        {
            DifficultyGrade stored = FirstRunRules.GradeOnFirstSkip(true, grade);
            if (TutorialActive)
            {
                SetDifficulty(stored);
                FinishTutorial();
                return;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            FirstRunRules.MarkTutorialDone(Meta);
            SetDifficulty(stored);
            if (_session != null && _session.Phase != GamePhase.Playing)
            {
                _session.ReturnToHangar();
            }

            RaiseStateChanged();
        }

        public void ConfirmFirstStart(DifficultyGrade grade)
        {
            if (_session != null && _session.Phase == GamePhase.Playing)
            {
                return;
            }

            SetDifficulty(grade);
            if (TutorialPending)
            {
                StartTutorial();
                return;
            }

            StartWave();
        }

        public bool DailyRetryBlocked()
        {
            if (ActiveDailySeed <= 0 || !DailySeed.DateLooksValid(ActiveDailyDate))
            {
                return false;
            }

            int year;
            int month;
            int day;
            int hour;
            int minute;
            int second;
            DailySeed.UtcNow(out year, out month, out day, out hour, out minute, out second);
            return !DailyWindow.Allows(DailyPlayedStore.Read(), DailySeed.PackDate(year, month, day));
        }

        public void OneMoreTry()
        {
            if (ActiveDailySeed > 0 && DailySeed.DateLooksValid(ActiveDailyDate))
            {
                int year;
                int month;
                int day;
                int hour;
                int minute;
                int second;
                DailySeed.UtcNow(out year, out month, out day, out hour, out minute, out second);
                if (DailyWindow.Allows(DailyPlayedStore.Read(), DailySeed.PackDate(year, month, day)))
                {
                    BeginRetry(true, year, month, day, ActiveMutatorMask);
                }

                return;
            }

            BeginRetry(false, 0, 0, 0, ActiveMutatorMask);
        }

        public void OneMoreTryDaily(int year, int month, int day)
        {
            BeginRetry(true, year, month, day, ActiveMutatorMask);
        }

        public void BeginRetry(bool daily, int year, int month, int day, int mutatorMask)
        {
            if (_session == null || !FirstRunRules.OneMoreTryIsPrimary(_session.Phase))
            {
                return;
            }

            if (daily && !DailyWindow.Allows(DailyPlayedStore.Read(), DailySeed.PackDate(year, month, day)))
            {
                return;
            }

            DifficultyGrade keptGrade = DifficultySettings.Current;
            _skipTutorialRedirect = true;
            if (daily)
            {
                StampDaily(year, month, day);
                _keepDailyOnReset = true;
            }
            else
            {
                ActiveDailySeed = 0;
                ActiveDailyDate = 0;
            }

            ResetFullRun();
            ApplyMutators(mutatorMask, daily);

            if (DifficultySettings.Current != keptGrade)
            {
                DifficultySettings.SetGrade(keptGrade);
            }

            StartWave();
            if (_ui != null)
            {
                _ui.FlashRetry();
            }
        }

        public void ApplyMutators(int mask)
        {
            ApplyMutators(mask, false);
        }

        /// <summary>
        /// A daily start drops Glass Cannon. A normal start keeps Sanitize only.
        /// </summary>
        public void ApplyMutators(int mask, bool dailyRun)
        {
            int clean = dailyRun
                ? MutatorRules.ForDailySeed(mask, 1)
                : MutatorRules.Sanitize(mask);
            ActiveMutatorMask = clean;
            MutatorRuntime.Set(ActiveMutatorMask);
        }

        public void NotifyPlayerDestroyed()
        {
            NotifyPlayerDestroyed("Unknown cause");
        }

        public void NotifyPlayerDestroyed(string cause)
        {
            if (!BeginPlayerDeath())
            {
                return;
            }

            if (TryRespawnAfterLifeLoss())
            {
                return;
            }

            if (!BeginFinalDeath(cause, false, DamageCause.Unknown, EnemyKind.Mid01))
            {
                FailRun(cause, false, DamageCause.Unknown, EnemyKind.Mid01);
            }
        }

        public void NotifyPlayerDestroyed(DamageCause cause, EnemyKind kind)
        {
            if (!BeginPlayerDeath())
            {
                return;
            }

            if (TryRespawnAfterLifeLoss())
            {
                return;
            }

            if (!BeginFinalDeath(null, true, cause, kind))
            {
                FailRun(null, true, cause, kind);
            }
        }

        private bool BeginPlayerDeath()
        {
            if (_session == null || _session.Phase != GamePhase.Playing)
            {
                return false;
            }

            if (TutorialActive)
            {
                SoftResetTutorialShip();
                return false;
            }

            return true;
        }

        private void SoftResetTutorialShip()
        {
            if (_ship == null)
            {
                return;
            }

            LoadoutState shipLoadout = _loadout != null ? _loadout.State : null;
            _ship.ResetForWave(shipLoadout);
            if (_factory != null)
            {
                _factory.ApplyLoadoutVisuals(_ship, shipLoadout);
            }

            if (_ship.Health != null)
            {
                _ship.Health.GrantRespawnIFrames();
            }

            _ship.SetInputEnabled(true);
        }

        private void StartTutorial()
        {
            if (_session == null || !_session.CanStartWave || _waves == null)
            {
                return;
            }

            if (_hangarPreview != null)
            {
                _hangarPreview.SetActive(false);
            }

            if (_tutorial != null)
            {
                _tutorial.Begin();
            }

            _tutorialLives = _session.Lives;
            _tutorialStreak = _session.ExtraLifeStreak;
            _tutorialEmptySeconds = 0f;
            _session.BeginWave();
            if (_ship != null)
            {
                LoadoutState shipLoadout = _loadout != null ? _loadout.State : null;
                _ship.ResetForWave(shipLoadout);
                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, shipLoadout);
                }

                _ship.SetInputEnabled(true);
            }

            if (_factory != null)
            {
                _factory.SetHangarDressingVisible(false);
            }

            _waves.SpawnTutorial();
            RaiseStateChanged();
        }

        private void FinishTutorial()
        {
            if (_waves != null)
            {
                _waves.DespawnAll();
            }

            if (_tutorial != null)
            {
                _tutorial.Clear();
            }

            _tutorialEmptySeconds = 0f;
            if (_session != null)
            {
                _session.FinishTutorialToHangar();
                int keptLives = FirstRunRules.LivesAfterTutorial(_tutorialLives);
                _session.RestoreAfterTutorial(keptLives, _tutorialStreak);
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            FirstRunRules.MarkTutorialDone(Meta);
            RunSaveStore.TrySaveMeta(Meta);
            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
                LoadoutState shipLoadout = _loadout != null ? _loadout.State : null;
                _ship.ResetForWave(shipLoadout);
                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, shipLoadout);
                }

                if (_ship.Shooter != null)
                {
                    _ship.Shooter.ClearRapidBoost();
                }
            }

            RaiseStateChanged();
        }

        public void NoteAssistUsed()
        {
            if (_session != null)
            {
                _session.NoteAssist();
            }
        }

        private void ApplyWaveFairness()
        {
            if (SettingsState.AssistEnabled)
            {
                NoteAssistUsed();
            }

            if (_ship == null || _ship.Health == null)
            {
                return;
            }

            ArenaHazard.SetListener(_ship.transform);
            SpikeProximityWatch watch = GetComponent<SpikeProximityWatch>();
            if (watch == null)
            {
                watch = gameObject.AddComponent<SpikeProximityWatch>();
            }

            watch.Bind(_ship.transform, _ship.Health);
            if (SettingsState.AssistEnabled)
            {
                int raised = AssistRules.BonusShieldAtWaveStart(
                    _ship.Health.Shield,
                    _ship.Health.MaxShield,
                    true);
                _ship.Health.SetShield(raised);
            }

            _ship.Health.GrantWaveImmunity();
        }

        private void RememberShipDeath()
        {
            string card = string.Empty;
            if (_ship != null && _ship.Health != null)
            {
                card = _ship.Health.Hits.CardText();
            }

            if (_session != null)
            {
                _session.RememberDeathCard(card);
            }
        }

        private bool TryRespawnAfterLifeLoss()
        {
            if (_session == null || !_session.TryLoseLife())
            {
                return false;
            }

            RememberShipDeath();
            _session.NoteLifeLost();
            if (_ship != null)
            {
                _ship.ResetForWave(_loadout.State);
                _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                if (_ship.Health != null)
                {
                    _ship.Health.GrantRespawnIFrames();
                }

                _ship.SetInputEnabled(true);
            }

            // The wave-start file still has the old life count. Refresh the
            // in-progress snapshot (same writer as hull and shield) after the
            // respawn so a quit keeps the lives the ship actually has.
            WriteWaveProgress();

            RequestHitstop(FeelScale.LifeLossHitstop, true);

            if (_ui != null)
            {
                _ui.AnnounceLifeLost(_session.Lives, _session.DeathCard);
            }

            RaiseStateChanged();
            return true;
        }

        public void RequestHitstop(float seconds)
        {
            RequestHitstop(seconds, false, false, 0);
        }

        public void RequestHitstop(float seconds, bool lifeLoss)
        {
            RequestHitstop(seconds, lifeLoss, lifeLoss, lifeLoss ? HitstopBudget.PriorityLifeLoss : 0);
        }

        public void RequestHitstop(float seconds, bool lifeLoss, bool playerDamage, int priority)
        {
            if (_session == null || _session.Phase != GamePhase.Playing)
            {
                return;
            }

            if (_feel.Kind == TransitionKind.Death)
            {
                return;
            }

            _hitstop.Request(
                Time.unscaledTime,
                seconds,
                SettingsState.ReduceEffectsEnabled,
                SettingsState.HitstopEnabled,
                lifeLoss,
                playerDamage,
                priority);
        }

        public void HoldFeelInput()
        {
            if (_feel.Kind == TransitionKind.None || _feel.Committed || _ship == null)
            {
                return;
            }

            _ship.SetInputPaused(true);
        }

        private void NoteWaveClock(float unscaledDelta, bool paused)
        {
            if (paused || TutorialActive || _session == null || _session.Phase != GamePhase.Playing)
            {
                return;
            }

            if (_session.Wave == null || _session.Wave.Frozen)
            {
                return;
            }

            if (unscaledDelta <= 0f)
            {
                return;
            }

            _session.Wave.AddTime(unscaledDelta);
        }

        public void TickFeel(float unscaledDelta, bool held, bool paused)
        {
            NoteWaveClock(unscaledDelta, paused);
            if (_deathArming != 0)
            {
                if (paused)
                {
                    return;
                }

                float step = unscaledDelta;
                if (step < 0f)
                {
                    step = 0f;
                }

                if (step > 0.05f)
                {
                    step = 0.05f;
                }

                _deathArmElapsed += step;
                if (_deathArmElapsed < PremiumLook.DeathHitstopSeconds)
                {
                    return;
                }

                ReleaseDeathArm();
            }

            if (_feel.Kind == TransitionKind.None)
            {
                return;
            }

            bool reduce = SettingsState.ReduceEffectsEnabled;
            if (_session == null || (_session.Phase != GamePhase.Playing && !_feel.Committed))
            {
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.ReleaseMusicLowPass();
                }

                _feel.Clear();
                return;
            }

            _feel.Advance(unscaledDelta, held, reduce, paused);
            if (_feel.ShatterDue(reduce))
            {
                ShatterShip();
                _feel.MarkShatter();
            }

            if (_feel.ReadyToCommit(reduce))
            {
                if (_feel.Kind == TransitionKind.Death)
                {
                    FailRun(_pendingDeathText, _pendingDeathStructured, _pendingDeathCause, _pendingDeathKind);
                }
                else if (_feel.Kind == TransitionKind.WaveClear)
                {
                    CompleteWave();
                }

                _feel.MarkCommitted();
            }

            if (_feel.InputOpen(reduce) && !_feel.BlocksInput(reduce))
            {
                _feel.Clear();
            }
        }

        public void CopyCardMotion(out float alpha, out float slide)
        {
            bool reduce = SettingsState.ReduceEffectsEnabled;
            alpha = _feel.CardAlpha(reduce);
            slide = _feel.CardSlide(reduce);
        }

        public bool CardMotionActive()
        {
            return _feel.Kind != TransitionKind.None && _feel.Committed;
        }

        public bool MenuInputBlocked()
        {
            if (_deathArming != 0)
            {
                return true;
            }

            return _feel.BlocksInput(SettingsState.ReduceEffectsEnabled);
        }

        public bool DeathArming
        {
            get { return _deathArming != 0; }
        }

        public float DeathArmU
        {
            get
            {
                float hitstop = PremiumLook.DeathHitstopSeconds;
                if (hitstop <= 0.0001f)
                {
                    return 1f;
                }

                return _deathArmElapsed / hitstop;
            }
        }

        public float FeelTimeScale(float pauseScale)
        {
            bool reduce = SettingsState.ReduceEffectsEnabled;
            bool hitstop = _hitstop.Active(Time.unscaledTime) || _deathArming != 0;
            return FeelClock.Compose(pauseScale, hitstop, _feel.TimeScale(reduce));
        }

        /// <summary>
        /// Capture pins the death shot at mid slow-mo. The live path reaches
        /// the same pose after the unscaled hitstop, so the pin finishes the arm first.
        /// </summary>
        public void CapturePinDeath()
        {
            if (_deathArming != 0)
            {
                _deathArmElapsed = PremiumLook.DeathHitstopSeconds;
                ReleaseDeathArm();
            }

            VfxKit.PresentFresh(0.40f);
            float flash = 0f;
            if (_ui != null)
            {
                flash = _ui.ShowPinnedDeathFlash();
            }

            PostStack.NoteDeathFlash(flash);
        }

        public void CaptureWaveClear()
        {
            if (_session == null)
            {
                return;
            }

            if (_feel.Kind == TransitionKind.None)
            {
                BeginWaveClear();
            }

            _feel.Elapsed = TransitionTimeline.WaveBreathSeconds * 0.5f;
            PostStack.PinWaveBloom();
            VfxKit.PresentFresh(0.42f);
            if (_ui != null)
            {
                _ui.ShowWaveClearHint();
            }
        }

        /// <summary>
        /// True during the wave-clear breath, before the session phase flips.
        /// Capture pins that breath and still reads GamePhase.Playing.
        /// </summary>
        public bool WaveClearPose()
        {
            return _feel.Kind == TransitionKind.WaveClear;
        }

        private bool BeginFinalDeath(string cause, bool structured, DamageCause failCause, EnemyKind kind)
        {
            if (_feel.Kind != TransitionKind.None)
            {
                return false;
            }

            _pendingDeathText = cause == null ? string.Empty : cause;
            _pendingDeathStructured = structured;
            _pendingDeathCause = failCause;
            _pendingDeathKind = kind;
            if (_ship != null)
            {
                _ship.SetInputPaused(true);
            }

            _deathArmElapsed = 0f;
            _deathArming = 1;
            return true;
        }

        private void ReleaseDeathArm()
        {
            _deathArming = 0;
            ShatterShip();
            _feel.Begin(TransitionKind.Death);
            _feel.MarkShatter();
            PostStack.BeginDeathVignette();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayDeathWhoosh();
            }
        }

        private void BeginWaveClear()
        {
            if (_feel.Kind != TransitionKind.None)
            {
                return;
            }

            if (_ship != null)
            {
                _ship.SetInputPaused(true);
            }

            if (_session != null && _session.Wave != null)
            {
                _session.Wave.Freeze();
            }

            _feel.Begin(TransitionKind.WaveClear);
            PostStack.BeginWaveBloom();
            if (_ship != null)
            {
                Vector3 origin = _ship.transform.position;
                bool reduce = SettingsState.ReduceEffectsEnabled;
                VfxKit.Shock(origin, 0.45f, 7.5f, PremiumLook.WaveBloomSeconds, reduce);
                int bonus = MutatorRules.ScaleScore(ScoreValues.WaveClearBonus, ActiveMutatorMask);
                if (_ui != null && _session != null)
                {
                    _ui.ShowWaveClearBanner(_session.Score, _session.Score + bonus);
                }
            }
        }

        private void ShatterShip()
        {
            if (_ship == null)
            {
                return;
            }

            Vector3 position = _ship.transform.position;
            JuiceBurst.KillBloom(position, true);
            VfxKit.Explode(position, VfxBudget.Large, SettingsState.ReduceEffectsEnabled);
            int pieces = 5;
            for (int piece = 0; piece < pieces; piece++)
            {
                float angle = (6.2831853f * piece) / pieces;
                float px = position.x + ((float)System.Math.Cos(angle) * 0.85f);
                float pz = position.z + ((float)System.Math.Sin(angle) * 0.85f);
                JuiceBurst.ColoredBloom(new Vector3(px, position.y, pz), UiTheme.Primary, 0.36f, 0.12f, 0.7f);
            }

            if (_factory != null)
            {
                _factory.SpawnVfx("Vfx_Explosion_Lowpoly", position, 0.6f);
            }

            if (_ship.Visuals != null)
            {
                _ship.Visuals.SetPresented(false);
            }

            VfxKit.ClearHullPuff();
        }

        private void FailRun(string cause, bool structured, DamageCause failCause, EnemyKind kind)
        {
            if (TutorialActive || !FirstRunRules.CanFailRun(TutorialActive))
            {
                return;
            }

            int remaining = _waves != null ? _waves.RemainingThreats : 0;
            RememberShipDeath();
            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
            }

            if (_waves != null)
            {
                _waves.DespawnAll();
            }

            if (structured)
            {
                _session.FailWave(failCause, kind, remaining);
            }
            else
            {
                _session.FailWave(cause, remaining);
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayWaveFail();
            }

            RecordBest(_session.WaveIndex);
            AwardLegacy(true);
            PendingContinue = null;
            RunSaveStore.DeleteRun();
            ClearBoons();
            RaiseStateChanged();
        }

        public void AcceptContinue()
        {
            if (PendingContinue == null || _session == null || _loadout == null || _loadout.State == null)
            {
                return;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            Meta.TutorialDone = FirstRunRules.TutorialFlagAfterContinue();
            FirstRunRules.MarkDifficultyChosen(Meta);
            RunSaveData data = PendingContinue;
            if (RunSaveCodec.AbandonedWaveEndsRun(data))
            {
                ConcludeAbandonedLastLife(data);
                return;
            }

            PendingContinue = null;
            ActiveRunId = data.RunId;
            if (data.DailySeed > 0 && DailySeed.DateLooksValid(data.DailyDate))
            {
                ActiveDailySeed = data.DailySeed;
                ActiveDailyDate = data.DailyDate;
            }
            else
            {
                ActiveDailySeed = 0;
                ActiveDailyDate = 0;
            }

            // The save already holds this run's shields and credits. Do not grant start bonuses again.
            _grantedStartShield = 0;
            _grantedStartCredits = 0;

            ApplyMutators(data.MutatorMask, ActiveDailySeed > 0);
            _runLaunched = true;
            _legacyApplied = true;
            DifficultyGrade grade = DifficultyGrade.Normal;
            if (data.Difficulty == (int)DifficultyGrade.Easy)
            {
                grade = DifficultyGrade.Easy;
            }
            else if (data.Difficulty == (int)DifficultyGrade.Hard)
            {
                grade = DifficultyGrade.Hard;
            }

            DifficultySettings.SetGrade(grade);
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            int metaBank = LegacyProgress.BankedCount(Meta, data.RunId);
            int mergedBank = LegacyProgress.MergedBanked(data.BankedLegacy, metaBank);
            data.BankedLegacy = mergedBank;
            LegacyProgress.RememberBanked(Meta, data.RunId, mergedBank);
            RunSaveStore.TrySaveMeta(Meta);
            _session.ReadContinue(0, 0, data.BankedLegacy, data.ExtraLifeWorld);
            RunSaveCodec.ApplyAbandonedWave(data);
            _loadout.State.RestoreSnapshot(
                data.UpgradeMask,
                data.Shield,
                data.Doctrine,
                data.PrimaryMode,
                data.UtilityMode,
                data.HasUtility,
                data.LegacyHull,
                data.FirstDiscount,
                data.FirstDiscountUsed);
            _session.RestoreHangar(
                data.WaveIndex,
                data.Score,
                data.Credits,
                data.Lives,
                data.LastResolvedWave,
                data.LastRunScore,
                data.LastCreditsAwarded,
                data.ExtraLifeStreak);
            _session.ReadContinue(data.WaveInProgress, data.LivesAtWaveStart, data.BankedLegacy, data.ExtraLifeWorld);
            if (data.AssistUsed != 0)
            {
                _session.NoteAssist();
            }
            _loadout.State.SetMk2Mask(data.Mk2Mask);
            _startWeaponDebt = data.StartWeaponDebt;
            _boonRun.ReadSave(data.BoonLevels, data.BoonPending, data.BoonOffer);
            BoonHooks.Sync(_boonRun);
            BindGameplaySeed();
            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
                bool refillVitals = data.HullNow < 0;
                _ship.ResetForWave(_loadout.State, refillVitals, false);
                if (!refillVitals && _ship.Health != null)
                {
                    _ship.Health.SetHull(data.HullNow);
                    if (data.ShieldNow >= 0)
                    {
                        _ship.Health.SetShield(data.ShieldNow);
                    }
                }

                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }
            }

            RaiseStateChanged();
        }

        /// <summary>
        /// Mid-wave quit on the last life ends the run. Legacy is awarded once
        /// for this run id and the save is deleted. Continue is not offered.
        /// </summary>
        private void ConcludeAbandonedLastLife(RunSaveData doomedSave)
        {
            PendingContinue = null;
            if (doomedSave == null || _session == null)
            {
                RunSaveStore.DeleteRun();
                return;
            }

            ActiveRunId = doomedSave.RunId;
            _runLaunched = true;
            if (_loadout != null && _loadout.State != null)
            {
                _loadout.State.RestoreSnapshot(
                    doomedSave.UpgradeMask,
                    doomedSave.Shield,
                    doomedSave.Doctrine,
                    doomedSave.PrimaryMode,
                    doomedSave.UtilityMode,
                    doomedSave.HasUtility,
                    doomedSave.LegacyHull,
                    doomedSave.FirstDiscount,
                    doomedSave.FirstDiscountUsed);
                _loadout.State.SetMk2Mask(doomedSave.Mk2Mask);
            }

            _session.RestoreHangar(
                doomedSave.WaveIndex,
                doomedSave.Score,
                doomedSave.Credits,
                doomedSave.Lives,
                doomedSave.LastResolvedWave,
                doomedSave.LastRunScore,
                doomedSave.LastCreditsAwarded,
                doomedSave.ExtraLifeStreak);
            _session.ReadContinue(0, 0, doomedSave.BankedLegacy, doomedSave.ExtraLifeWorld);
            _session.FailAbandonedRun();
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            int closedWorlds;
            int closedHighest;
            LegacyProgress.ProgressOf(doomedSave.WaveIndex, true, out closedWorlds, out closedHighest);
            LegacyProgress.TryAward(Meta, doomedSave.RunId, closedWorlds, closedHighest);
            if (closedHighest > 0 && doomedSave.DailySeed == 0 && doomedSave.MutatorMask == 0)
            {
                int closedWorldNumber = WorldCatalog.NumberForWave(closedHighest);
                LegacyProgress.TryRecordBest(Meta, doomedSave.Difficulty, doomedSave.Score, closedHighest, closedWorldNumber);
            }
            else if (closedHighest > 0 && doomedSave.AssistUsed == 0 && doomedSave.MutatorMask == 0)
            {
                RememberDaily(doomedSave.DailyDate, doomedSave.Score, closedHighest);
            }

            RunSaveStore.TrySaveMeta(Meta);
            RunSaveStore.DeleteRun();
            ClearBoons();
            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
                _ship.ResetForWave(_loadout.State);
                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }
            }

            RaiseStateChanged();
        }

        public void AbandonSavedRun()
        {
            RunSaveData pending = PendingContinue;
            if (pending != null)
            {
                int worldsCleared;
                int highestWave;
                LegacyProgress.ProgressOf(pending.WaveIndex, false, out worldsCleared, out highestWave);
                if (Meta == null)
                {
                    Meta = MetaData.Fresh();
                }

                LegacyProgress.TryAward(Meta, pending.RunId, worldsCleared, highestWave);
                if (highestWave > 0 && pending.DailySeed == 0 && pending.MutatorMask == 0)
                {
                    int worldNumber = WorldCatalog.NumberForWave(highestWave);
                    LegacyProgress.TryRecordBest(Meta, pending.Difficulty, pending.Score, highestWave, worldNumber);
                }
                else if (highestWave > 0 && pending.AssistUsed == 0 && pending.MutatorMask == 0)
                {
                    RememberDaily(pending.DailyDate, pending.Score, highestWave);
                }

                RunSaveStore.TrySaveMeta(Meta);
            }

            PendingContinue = null;
            RunSaveStore.DeleteRun();
            ResetFullRun();
            if (_ship != null)
            {
                _ship.SetInputEnabled(false);
                _ship.ResetForWave(_loadout.State);
                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }
            }

            RaiseStateChanged();
        }

        public void AbandonForDaily(int year, int month, int day)
        {
            AbandonSavedRun();
            ApplyDailyClock(year, month, day);
        }

        public void ApplyDailyClock(int year, int month, int day)
        {
            if (!DailyWindow.Allows(DailyPlayedStore.Read(), DailySeed.PackDate(year, month, day)))
            {
                return;
            }

            StampDaily(year, month, day);
            BindGameplaySeed();
            ResyncStartShield();
            RaiseStateChanged();
        }

        public void ClearDailyStamp()
        {
            ActiveDailySeed = 0;
            ActiveDailyDate = 0;
            BindGameplaySeed();
            ResyncStartShield();
            RaiseStateChanged();
        }

        private void StampDaily(int year, int month, int day)
        {
            int packed = DailySeed.PackDate(year, month, day);
            int seed = DailySeed.ForDate(year, month, day);
            if (packed == 0 || seed == 0)
            {
                ActiveDailySeed = 0;
                ActiveDailyDate = 0;
                return;
            }

            ActiveDailyDate = packed;
            ActiveDailySeed = seed;
        }

        private void RememberDailyPlay()
        {
            if (ActiveDailySeed > 0 && DailySeed.DateLooksValid(ActiveDailyDate))
            {
                DailyPlayedStore.Commit(ActiveDailyDate);
            }
        }

        public bool TryBuyLegacy(int perk)
        {
            if (Meta == null || !LegacyShopOpen)
            {
                return false;
            }

            if (!LegacyProgress.TryBuy(Meta, perk))
            {
                return false;
            }

            RunSaveStore.TrySaveMeta(Meta);
            if (FreshEnoughToReinit())
            {
                ReapplyLegacy();
            }

            RaiseStateChanged();
            return true;
        }

        private void ResetFullRun()
        {
            bool keepDaily = _keepDailyOnReset;
            _keepDailyOnReset = false;
            int keptSeed = 0;
            int keptDate = 0;
            if (keepDaily && ActiveDailySeed > 0)
            {
                keptSeed = ActiveDailySeed;
                keptDate = ActiveDailyDate;
            }

            _runLaunched = false;
            _legacyApplied = false;
            _startWeaponDebt = 0;
            PendingUnlockBits = 0;
            ActiveRunId = 0;
            ActiveDailySeed = keptSeed;
            ActiveDailyDate = keptDate;
            ActiveMutatorMask = 0;
            MutatorRuntime.Clear();
            if (_loadout != null && _loadout.State != null)
            {
                _loadout.State.Reset();
            }

            if (_session != null)
            {
                _session.ResetRun();
            }

            ClearBoons();
            BoonHooks.ResetRunCounters();
            EnsureRunId();
            BindGameplaySeed();
            ApplyLegacyToNewRun();
        }

        public void GrantBankedLegacy()
        {
            if (_session == null)
            {
                return;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            EnsureRunId();
            int recorded = LegacyProgress.BankedCount(Meta, ActiveRunId);
            int gained = LegacyProgress.BankGrant(recorded, _session.BankedLegacy);
            if (gained <= 0)
            {
                return;
            }

            Meta.LegacyPoints += gained;
        }

        public bool TryBuyHullRepair()
        {
            if (!ServiceShopOpen() || _ship == null || _ship.Health == null)
            {
                return false;
            }

            if (_ship.Health.Hull >= _ship.Health.MaxHull || _ship.Health.Hull <= 0)
            {
                return false;
            }

            int repairPrice = ShopPrices.ApplyWorld(ShopPrices.HullRepairCost, ShopWorld());
            if (!_session.TrySpend(repairPrice))
            {
                return false;
            }

            _ship.Health.RefillHull();
            PlayServicePurchase();
            NotifyLoadoutChanged();
            return true;
        }

        public bool TryBuyShieldRefill()
        {
            if (!ServiceShopOpen() || _ship == null || _ship.Health == null)
            {
                return false;
            }

            if (_ship.Health.MaxShield <= 0 || _ship.Health.Shield >= _ship.Health.MaxShield)
            {
                return false;
            }

            int refillPrice = ShopPrices.ApplyWorld(ShopPrices.ShieldRefillCost, ShopWorld());
            if (!_session.TrySpend(refillPrice))
            {
                return false;
            }

            _ship.Health.RefillShield();
            PlayServicePurchase();
            NotifyLoadoutChanged();
            return true;
        }

        public bool TryBuyExtraLife()
        {
            if (!ServiceShopOpen())
            {
                return false;
            }

            int lifePrice = ShopPrices.ApplyWorld(ShopPrices.ExtraLifeCost, ShopWorld());
            if (_session.Credits < lifePrice || !_session.CanBuyExtraLife(ShopWorld()))
            {
                return false;
            }

            if (!_session.TrySpend(lifePrice))
            {
                return false;
            }

            if (!_session.TryBuyExtraLife(ShopWorld()))
            {
                _session.GrantCredits(lifePrice);
                return false;
            }

            PlayServicePurchase();
            NotifyLoadoutChanged();
            return true;
        }

        public bool TryBankCredits()
        {
            if (!ServiceShopOpen())
            {
                return false;
            }

            if (!_session.TryBankCredits())
            {
                return false;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            EnsureRunId();
            GrantBankedLegacy();
            LegacyProgress.RememberBanked(Meta, ActiveRunId, _session.BankedLegacy);
            RunSaveStore.TrySaveMeta(Meta);
            PlayServicePurchase();
            NotifyLoadoutChanged();
            return true;
        }

        private bool ServiceShopOpen()
        {
            return _session != null && _session.ShopOpen && _loadout != null;
        }

        private int ShopWorld()
        {
            int wave = _session != null ? _session.WaveIndex : 1;
            return WorldCatalog.NumberForWave(wave);
        }

        private static void PlayServicePurchase()
        {
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayHangarPurchase();
            }
        }

        private void PreserveShip(bool mend)
        {
            if (_ship == null || _loadout == null)
            {
                return;
            }

            _ship.ResetForWave(_loadout.State, false, false);
            if (mend)
            {
                MendBetweenWorlds();
            }

            if (_factory != null)
            {
                _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            }
        }

        private void MendBetweenWorlds()
        {
            if (_ship == null || _ship.Health == null || Meta == null)
            {
                return;
            }

            int hullLevel = LegacyProgress.Level(Meta, LegacyProgress.HullPerk);
            int mended = LegacyProgress.MendHull(_ship.Health.Hull, _ship.Health.MaxHull, hullLevel);
            _ship.Health.SetHull(mended);
        }

        private void ApplyShieldDuration()
        {
            if (_ship == null || _ship.Health == null || Meta == null)
            {
                return;
            }

            int shieldLevel = LegacyProgress.Level(Meta, LegacyProgress.ShieldPerk);
            _ship.Health.SetIFramePercent(LegacyProgress.ShieldDurationPercent(shieldLevel));
        }

        /// <summary>
        /// A missing or destroyed ship must not replace the live snapshot with
        /// the "full" sentinel (-1). Death deletes the save on its own path.
        /// </summary>
        private void PersistWaveVitals()
        {
            if (_ship == null || _ship.Health == null || _ship.Health.Hull < 1)
            {
                return;
            }

            WriteWaveProgress();
        }

        private void WriteWaveProgress()
        {
            if (TutorialActive)
            {
                return;
            }

            if (_session == null || !_session.WaveInProgress || _loadout == null || _loadout.State == null)
            {
                return;
            }

            if (PendingContinue != null)
            {
                return;
            }

            EnsureRunId();
            string waveStamp = System.DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ", System.Globalization.CultureInfo.InvariantCulture);
            int waveHull;
            int waveShield;
            ReadShipVitals(out waveHull, out waveShield);
            RunSaveData waveData = RunSaveCodec.Capture(_session, _loadout.State, (int)DifficultySettings.Current, ActiveRunId, waveStamp, _boonRun, waveHull, waveShield, ActiveDailySeed, ActiveDailyDate, ActiveMutatorMask, _startWeaponDebt);
            if (!RunSaveCodec.IsValid(waveData))
            {
                return;
            }

            RunSaveStore.TrySaveRun(waveData);
        }

        public void NotifyLoadoutChanged()
        {
            if (_ship != null)
            {
                _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                if (_session.Phase == GamePhase.Playing)
                {
                    _ship.ResetForWave(_loadout.State, false, false);
                }
                else if (_ship.Health != null)
                {
                    _ship.Health.ResetForWave(_loadout.State, false, false);
                }

                if (_ship.Shooter != null)
                {
                    _ship.Shooter.SyncFromLoadout();
                }

                if (_hangarPreview != null)
                {
                    PushPreviewFittings(_loadout != null ? _loadout.State : null);
                    _hangarPreview.NotifyVisualsChanged();
                }
            }

            TryUnlockCapstones();
            RaiseStateChanged();
        }

        private void TryUnlockCapstones()
        {
            if (_loadout == null || _loadout.State == null)
            {
                return;
            }

            LoadoutState state = _loadout.State;
            TryCapstone(UpgradeId.Storm, state.Storm);
            TryCapstone(UpgradeId.OverchargeLance, state.OverchargeLance);
            TryCapstone(UpgradeId.TwinSeek, state.TwinSeek);
        }

        private void TryCapstone(UpgradeId upgrade, bool owned)
        {
            if (!AchievementCatalog.ShouldUnlockCapstone(upgrade, owned))
            {
                return;
            }

            AchievementId id;
            if (AchievementCatalog.TryCapstoneAchievement(upgrade, out id))
            {
                TryUnlockAchievement(id);
            }
        }

        public void RefreshHud()
        {
            if (_ui != null)
            {
                _ui.RequestRefresh();
            }
        }

        private void CompleteWave()
        {
            if (TutorialActive)
            {
                FinishTutorial();
                return;
            }

            int clearedWave = _session.WaveIndex;
            bool noHit = _session != null && !_session.WaveTookHit;
            _ship.SetInputEnabled(false);
            _waves.DespawnAll();
            int clearCredits = DifficultyCurve.ScaleCredits(DifficultySettings.WaveClearCredits, clearedWave);
            clearCredits = BoonHooks.ScaleCredits(clearCredits);
            clearCredits = MutatorRules.ScaleCredits(clearCredits, ActiveMutatorMask);
            clearCredits = MetaUnlocks.PayDebt(ref _startWeaponDebt, clearCredits);
            int clearBonus = MutatorRules.ScaleScore(ScoreValues.WaveClearBonus, ActiveMutatorMask);
            _session.CompleteWave(clearBonus, clearCredits);
            if (_session.Wave != null)
            {
                _session.Wave.SetCredits(clearCredits);
                _session.Wave.Freeze();
                WaveMark mark = WaveStats.Judge(
                    _session.Wave.Seconds,
                    _session.Wave.BestCombo,
                    _waveBestSeconds,
                    _waveBestCombo);
                WaveTimeBest = mark.TimeBest;
                WaveComboBest = mark.ComboBest;
                if (mark.TimeBest)
                {
                    _waveBestSeconds = _session.Wave.Seconds;
                    PlayerPrefs.SetFloat(WaveBestSecondsKey, _waveBestSeconds);
                }

                if (mark.ComboBest)
                {
                    _waveBestCombo = _session.Wave.BestCombo;
                    PlayerPrefs.SetInt(WaveBestComboKey, _waveBestCombo);
                }
            }

            OfferBoonChoice(clearedWave);

            RecordBest(clearedWave);
            TryUnlockWaveAchievements(clearedWave, noHit);
            TryGrantMetaUnlocks(clearedWave);
            MedalId waveMedal;
            bool awardedMedal = MedalCatalog.TryForClearedWave(clearedWave, out waveMedal)
                && TryAwardMedal(waveMedal);
            if (AudioCues.Instance != null)
            {
                if (awardedMedal && waveMedal == MedalId.FarDrift)
                {
                    AudioCues.Instance.PlayFarDriftAward();
                }
                else
                {
                    AudioCues.Instance.PlayWaveClear();
                }
            }

            RaiseStateChanged();
        }

        private void TryUnlockWaveAchievements(int clearedWave, bool noHit)
        {
            if (AchievementCatalog.ShouldUnlockFirstClear(clearedWave))
            {
                TryUnlockAchievement(AchievementId.FirstClear);
            }

            if (AchievementCatalog.ShouldUnlockNoHit(noHit))
            {
                TryUnlockAchievement(AchievementId.NoHitWave);
            }

            if (AchievementCatalog.ShouldUnlockHardClear(clearedWave, DifficultySettings.Current)
                && (_session == null || AssistRules.CountsForBoard(_session.AssistUsed)))
            {
                TryUnlockAchievement(AchievementId.HardClear);
            }

            if (AchievementCatalog.ShouldUnlockDeepOrbit(clearedWave))
            {
                TryUnlockAchievement(AchievementId.DeepOrbit);
            }

            if (AchievementCatalog.ShouldUnlockFarDrift(clearedWave))
            {
                TryUnlockAchievement(AchievementId.FarDrift);
            }
        }

        public void NotifyDoctrinePicked(DoctrineId id)
        {
            if (!AchievementCatalog.ShouldUnlockDoctrine(id))
            {
                return;
            }

            TryUnlockAchievement(AchievementId.Doctrine);
        }

        public void NotifyRailCharged(float heldSeconds)
        {
            if (!AchievementCatalog.ShouldUnlockRailCharge(heldSeconds))
            {
                return;
            }

            TryUnlockAchievement(AchievementId.RailCharge);
        }

        private bool TryUnlockAchievement(AchievementId id)
        {
            if (Achievements == null)
            {
                Achievements = AchievementPersist.Load();
            }

            if (!Achievements.TryUnlock(id))
            {
                return false;
            }

            Achievements.Save();
            if (_ui != null)
            {
                _ui.AnnounceAchievement(id);
            }

            return true;
        }

        private bool TryAwardWaveMedal(int clearedWave)
        {
            MedalId medal;
            if (!MedalCatalog.TryForClearedWave(clearedWave, out medal))
            {
                return false;
            }

            return TryAwardMedal(medal);
        }

        private bool TryAwardWorldMedal(int world)
        {
            MedalId medal;
            if (!MedalCatalog.TryForWorldEntry(world, out medal))
            {
                return false;
            }

            return TryAwardMedal(medal);
        }

        private bool TryAwardMedal(MedalId medal)
        {
            if (Persist == null)
            {
                Persist = HangarPersist.Load();
            }

            if (!Persist.TryAward(medal))
            {
                return false;
            }

            Persist.Save();
            return true;
        }

        private void RecordBest(int wave)
        {
            if (TutorialActive || !FirstRunRules.CountsForHighscore(TutorialActive))
            {
                return;
            }

            if (_session != null && !AssistRules.CountsForBoard(_session.AssistUsed))
            {
                return;
            }

            if (ActiveDailySeed != 0)
            {
                if (SessionBest == null)
                {
                    SessionBest = new LocalBest();
                }

                int dailyWorld = WorldCatalog.NumberForWave(wave);
                SessionBest.TryRecord(_session.Score, wave, dailyWorld);
                if (Daily == null)
                {
                    Daily = DailyBoardStore.Load();
                }

                if (ActiveMutatorMask == 0)
                {
                    LastRunWasNewBest = DailyBoardRules.TrySubmit(Daily, ActiveDailyDate, _session.Score, wave, false);
                    if (LastRunWasNewBest)
                    {
                        DailyBoardStore.Save(Daily);
                    }
                }

                return;
            }

            if (ActiveMutatorMask != 0)
            {
                if (SessionBest == null)
                {
                    SessionBest = new LocalBest();
                }

                int mutatorWorld = WorldCatalog.NumberForWave(wave);
                SessionBest.TryRecord(_session.Score, wave, mutatorWorld);
                return;
            }

            if (Best == null)
            {
                Best = LocalBest.Load();
            }

            int world = WorldCatalog.NumberForWave(wave);
            if (SessionBest == null)
            {
                SessionBest = new LocalBest();
            }

            SessionBest.TryRecord(_session.Score, wave, world);
            LastRunWasNewBest = Best.TryRecord(_session.Score, wave, world);
            if (LastRunWasNewBest)
            {
                Best.Save();
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            if (LegacyProgress.TryRecordBest(Meta, (int)DifficultySettings.Current, _session.Score, wave, world))
            {
                RunSaveStore.TrySaveMeta(Meta);
            }
        }

        private void EnsureRunId()
        {
            if (ActiveRunId > 0)
            {
                return;
            }

            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            ActiveRunId = LegacyProgress.TakeRunId(Meta);
            RunSaveStore.TrySaveMeta(Meta);
        }

        private void BindGameplaySeed()
        {
            if (ActiveDailySeed > 0)
            {
                BoonHooks.RunSeed = ActiveDailySeed;
                RunRng.SetDaily(ActiveDailySeed);
                return;
            }

            BoonHooks.RunSeed = ActiveRunId > 0 ? ActiveRunId : 1;
            RunRng.Clear();
        }

        private void RememberDaily(int date, int score, int wave)
        {
            if (Daily == null)
            {
                Daily = DailyBoardStore.Load();
            }

            if (DailyBoardRules.TrySubmit(Daily, date, score, wave, false))
            {
                DailyBoardStore.Save(Daily);
            }
        }

        private void FoldMetaHistory()
        {
            if (Meta == null)
            {
                return;
            }

            int achievements = Achievements != null ? Achievements.Mask : 0;
            ApplyMetaWave(0, EasyGrade(), false, 1, achievements, true);
            FoldBestWave(Meta.BestWave0, 0);
            FoldBestWave(Meta.BestWave1, 1);
            FoldBestWave(Meta.BestWave2, 2);
        }

        private void FoldBestWave(int bestWave, int difficulty)
        {
            if (bestWave < 5 || Meta == null)
            {
                return;
            }

            int[] marks = { 5, 10, 15, 20, 35 };
            for (int index = 0; index < marks.Length; index++)
            {
                int wave = marks[index];
                if (bestWave < wave)
                {
                    continue;
                }

                int layout = WorldCatalog.LayoutForWave(wave);
                bool boss = BossRules.IsBossWave(wave);
                ApplyMetaWave(wave, difficulty, boss, layout, Achievements != null ? Achievements.Mask : 0, true);
            }
        }

        private void TryGrantMetaUnlocks(int clearedWave)
        {
            if (Meta == null)
            {
                return;
            }

            bool assist = _session != null && _session.AssistUsed;
            bool earns = RunBonusPolicy.EarnsUnlocks(ActiveDailySeed, assist, ActiveMutatorMask);
            int achievements = Achievements != null ? Achievements.Mask : 0;
            int layout = WorldCatalog.LayoutForWave(clearedWave);
            bool boss = BossRules.IsBossWave(clearedWave);
            int gained = ApplyMetaWave(clearedWave, (int)DifficultySettings.Current, boss, layout, achievements, earns);
            if (gained != 0)
            {
                PendingUnlockBits = gained;
                RunSaveStore.TrySaveMeta(Meta);
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayMetaUnlock();
                }
            }
        }

        private int ApplyMetaWave(int clearedWave, int difficulty, bool bossWave, int layoutWorld, int achievements, bool earns)
        {
            int unlock = Meta.UnlockMask;
            int bosses = Meta.BossKillMask;
            int miles = Meta.MilestoneMask;
            int mirror = Meta.AchievementMirror;
            int gained = MetaUnlocks.ApplyWave(
                ref unlock,
                ref bosses,
                ref miles,
                ref mirror,
                achievements,
                clearedWave,
                difficulty,
                bossWave,
                layoutWorld,
                earns);
            Meta.UnlockMask = unlock;
            Meta.BossKillMask = bosses;
            Meta.MilestoneMask = miles;
            Meta.AchievementMirror = mirror;
            return gained;
        }

        private static int EasyGrade()
        {
            return (int)DifficultyGrade.Easy;
        }

        private void EquipStartWeapon(LoadoutState state)
        {
            if (state == null || Meta == null)
            {
                return;
            }

            if (!RunBonusPolicy.AppliesStartWeapon(ActiveDailySeed) || TutorialActive || FirstRunRules.TutorialPending(Meta))
            {
                return;
            }

            int mode = MetaUnlocks.ResolvedStart(Meta.StartWeapon, Meta.UnlockMask);
            if (mode == MetaUnlocks.SpreadMode)
            {
                state.Apply(UpgradeId.SpreadBolt);
                state.AutoEquipAfterPurchase(UpgradeId.SpreadBolt);
                _startWeaponDebt = MetaUnlocks.SpreadDebt;
                return;
            }

            if (mode == MetaUnlocks.TwinMode)
            {
                state.Apply(UpgradeId.TwinGuns);
                state.AutoEquipAfterPurchase(UpgradeId.TwinGuns);
                _startWeaponDebt = MetaUnlocks.TwinDebt;
            }
        }

        private void ResolveCosmeticIds(out int paintId, out int trailId)
        {
            int sinkPaint = Sinks != null ? Sinks.Paint : -1;
            int sinkTrail = Sinks != null ? Sinks.Trail : -1;
            int selectedPaint = Meta != null ? Meta.SelectedPaint : -1;
            int selectedTrail = Meta != null ? Meta.SelectedTrail : -1;
            int unlock = Meta != null ? Meta.UnlockMask : 0;
            if (!RunBonusPolicy.AppliesShipLook(ActiveDailySeed))
            {
                paintId = sinkPaint;
                trailId = sinkTrail;
                return;
            }

            paintId = MetaUnlocks.ResolvedPaint(selectedPaint, unlock, sinkPaint);
            trailId = MetaUnlocks.ResolvedTrail(selectedTrail, unlock, sinkTrail);
            SinkRuntime.PaintId = paintId;
            SinkRuntime.TrailId = trailId;
        }

        private void ApplyMetaCosmetics()
        {
            int paintId;
            int trailId;
            ResolveCosmeticIds(out paintId, out trailId);
        }

        private void SyncShipChoice()
        {
            int variant = Meta != null ? Meta.ShipVariant : 0;
            int unlock = Meta != null ? Meta.UnlockMask : 0;
            if (!RunBonusPolicy.AppliesShipLook(ActiveDailySeed))
            {
                variant = ShipCatalog.Arrow;
            }

            int resolved = ShipCatalog.ResolveId(variant, unlock);
            string file = ShipCatalog.FileName(resolved);
            bool present = resolved == ShipCatalog.Arrow || ArtImport.LoadPrefab(file) != null;
            ShipCatalog.Prepare(variant, unlock, present);
            if (_factory != null && _ship != null)
            {
                _factory.RefreshShipVariant(_ship.transform);
                if (_loadout != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }
            }
        }

        public bool TrySelectShip(int id)
        {
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            int resolved = ShipCatalog.ResolveId(id, Meta.UnlockMask);
            if (id != ShipCatalog.Arrow && resolved != id)
            {
                return false;
            }

            Meta.ShipVariant = resolved;
            RunSaveStore.TrySaveMeta(Meta);
            SyncShipChoice();
            PushPreviewFittings(_loadout != null ? _loadout.State : null);
            RaiseStateChanged();
            return true;
        }

        public bool TrySelectPaint(int paintId)
        {
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            if (!MetaUnlocks.PaintUnlocked(Meta.UnlockMask, paintId))
            {
                return false;
            }

            Meta.SelectedPaint = paintId;
            RunSaveStore.TrySaveMeta(Meta);
            ApplyMetaCosmetics();
            PushPreviewFittings(_loadout != null ? _loadout.State : null);
            RaiseStateChanged();
            return true;
        }

        public bool TrySelectTrail(int trailId)
        {
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            if (!MetaUnlocks.TrailUnlocked(Meta.UnlockMask, trailId))
            {
                return false;
            }

            Meta.SelectedTrail = trailId;
            RunSaveStore.TrySaveMeta(Meta);
            ApplyMetaCosmetics();
            PushPreviewFittings(_loadout != null ? _loadout.State : null);
            RaiseStateChanged();
            return true;
        }

        public bool TrySelectStartWeapon(int fireMode)
        {
            if (Meta == null)
            {
                Meta = MetaData.Fresh();
            }

            int resolved = fireMode == MetaUnlocks.BoltMode
                ? MetaUnlocks.BoltMode
                : MetaUnlocks.ResolvedStart(fireMode, Meta.UnlockMask);
            if (fireMode != MetaUnlocks.BoltMode && resolved != fireMode)
            {
                return false;
            }

            Meta.StartWeapon = resolved;
            RunSaveStore.TrySaveMeta(Meta);
            RaiseStateChanged();
            return true;
        }

        private void ApplyLegacyToNewRun()
        {
            if (_legacyApplied || Meta == null || _session == null || _loadout == null || _loadout.State == null)
            {
                return;
            }

            _legacyApplied = true;
            _startWeaponDebt = 0;
            bool legacy = RunBonusPolicy.AppliesLegacy(ActiveDailySeed);
            int bonusCredits = 0;
            if (legacy)
            {
                bonusCredits = LegacyProgress.StartingCredits(Meta);
            }

            if (bonusCredits > 0)
            {
                _session.GrantCredits(bonusCredits);
            }

            _grantedStartCredits = bonusCredits;
            LoadoutState state = _loadout.State;
            _grantedStartShield = GrantStartShield(state);
            int hullBonus = 0;
            int discountPercent = 0;
            if (legacy)
            {
                hullBonus = LegacyProgress.HullBonus(Meta);
                discountPercent = LegacyProgress.DiscountPercent(Meta);
            }

            state.SetLegacyBonuses(hullBonus, discountPercent);
            EquipStartWeapon(state);
        }

        private int GrantStartShield(LoadoutState state)
        {
            int legacyShield = 0;
            if (Meta != null && RunBonusPolicy.AppliesLegacy(ActiveDailySeed))
            {
                legacyShield = LegacyProgress.StartingShield(Meta);
            }

            int sinkShield = 0;
            if (RunBonusPolicy.AppliesSinkShield(ActiveDailySeed))
            {
                sinkShield = SinkRules.StartingShieldBonus(Sinks);
            }

            int bonusShield = SinkRules.RunStartShield(legacyShield, sinkShield, ActiveDailySeed > 0);
            int shieldIndex = 0;
            while (shieldIndex < bonusShield && state != null && state.CanApply(UpgradeId.ShieldCell))
            {
                state.Apply(UpgradeId.ShieldCell);
                shieldIndex += 1;
            }

            return shieldIndex;
        }

        /// <summary>
        /// Daily is a brand-new player: default loadout, no purchases, no
        /// doctrine, no discount, no credits, no legacy rank bonuses.
        /// Mutators chosen for this start stay; Glass was already dropped.
        /// </summary>
        private void ApplyCleanDailyRun()
        {
            _runLaunched = false;
            _legacyApplied = false;
            _grantedStartShield = 0;
            _grantedStartCredits = 0;
            if (_loadout != null && _loadout.State != null)
            {
                _loadout.State.Reset();
            }

            if (_session != null)
            {
                int keptLives = _session.Lives;
                _session.ResetRun();
                _session.ResetLives(keptLives);
            }

            ApplyLegacyToNewRun();
            RefreshPendingShip();
        }

        private void ResyncStartShield()
        {
            if (_loadout == null || _loadout.State == null || _session == null)
            {
                return;
            }

            if (ActiveDailySeed > 0
                && _session.Phase != GamePhase.Playing
                && _session.WaveIndex <= 1
                && _session.Score <= 0)
            {
                ApplyCleanDailyRun();
                return;
            }

            if (_runLaunched)
            {
                return;
            }

            if (!_legacyApplied)
            {
                ApplyLegacyToNewRun();
                RefreshPendingShip();
                return;
            }

            LoadoutState state = _loadout.State;
            int keptShield = state.ShieldCharges - _grantedStartShield;
            if (keptShield < 0)
            {
                keptShield = 0;
            }

            state.SetShieldCharges(keptShield);
            _grantedStartShield = GrantStartShield(state);

            bool legacy = Meta != null && RunBonusPolicy.AppliesLegacy(ActiveDailySeed);
            int bonusCredits = 0;
            if (legacy)
            {
                bonusCredits = LegacyProgress.StartingCredits(Meta);
            }

            // Same bonus already on the ledger: leave spent credits spent.
            // A changed bonus strips only the unspent remainder of the old grant.
            if (bonusCredits != _grantedStartCredits)
            {
                int keptCredits = _session.Credits - _grantedStartCredits;
                if (keptCredits < 0)
                {
                    keptCredits = 0;
                }

                int removeCredits = _session.Credits - keptCredits;
                if (removeCredits > 0)
                {
                    _session.TrySpend(removeCredits);
                }

                if (bonusCredits > 0)
                {
                    _session.GrantCredits(bonusCredits);
                }

                _grantedStartCredits = bonusCredits;
            }

            bool discountUsed = state.FirstDiscountUsed;
            int hullBonus = 0;
            int discountPercent = 0;
            if (legacy)
            {
                hullBonus = LegacyProgress.HullBonus(Meta);
                discountPercent = LegacyProgress.DiscountPercent(Meta);
            }

            state.SetLegacyBonuses(hullBonus, discountPercent);
            if (discountUsed && state.FirstDiscountPercent > 0)
            {
                state.ConsumeFirstDiscount();
            }

            RefreshPendingShip();
        }

        private void RefreshPendingShip()
        {
            if (_ship == null || _loadout == null)
            {
                return;
            }

            _ship.ResetForWave(_loadout.State);
            if (_factory != null)
            {
                _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
            }
        }

        private void AwardLegacy(bool diedOnWave)
        {
            if (TutorialActive || !FirstRunRules.CountsForLegacy(TutorialActive))
            {
                return;
            }

            if (Meta == null || _session == null || ActiveRunId < 1)
            {
                return;
            }

            int worldsCleared;
            int highestWave;
            LegacyProgress.ProgressOf(_session.WaveIndex, diedOnWave, out worldsCleared, out highestWave);
            if (LegacyProgress.TryAward(Meta, ActiveRunId, worldsCleared, highestWave) >= 0)
            {
                RunSaveStore.TrySaveMeta(Meta);
            }
        }

        private bool FreshEnoughToReinit()
        {
            if (_runLaunched || PendingContinue != null || _session == null || _loadout == null || _loadout.State == null)
            {
                return false;
            }

            if (_session.Phase != GamePhase.Hangar || _session.WaveIndex > 1 || _session.Score > 0)
            {
                return false;
            }

            LoadoutState state = _loadout.State;
            if (state.FirstDiscountUsed)
            {
                return false;
            }

            if (RunSaveCodec.PackUpgrades(state) != 0)
            {
                return false;
            }

            int allowedShield = 0;
            if (Meta != null && RunBonusPolicy.AppliesLegacy(ActiveDailySeed))
            {
                allowedShield += LegacyProgress.StartingShield(Meta);
            }

            if (RunBonusPolicy.AppliesSinkShield(ActiveDailySeed))
            {
                allowedShield += SinkRules.StartingShieldBonus(Sinks);
            }

            if (state.ShieldCharges > allowedShield)
            {
                return false;
            }

            return true;
        }

        private void ReapplyLegacy()
        {
            _legacyApplied = false;
            if (_loadout != null && _loadout.State != null)
            {
                _loadout.State.Reset();
            }

            if (_session != null)
            {
                int keptLives = _session.Lives;
                _session.ResetRun();
                _session.ResetLives(keptLives);
            }

            ApplyLegacyToNewRun();
            if (_ship != null && _loadout != null)
            {
                _ship.ResetForWave(_loadout.State);
                if (_factory != null)
                {
                    _factory.ApplyLoadoutVisuals(_ship, _loadout.State);
                }
            }
        }

        private void MaybeWriteRun()
        {
            if (TutorialActive)
            {
                return;
            }

            if (_session == null || _loadout == null || _loadout.State == null || PendingContinue != null)
            {
                return;
            }

            if (!RunSaveCodec.ShouldWrite(_session.Phase))
            {
                return;
            }

            bool purchased = _loadout.State != null && _loadout.State.HasPurchase();
            if (!GameSession.HasRunProgress(_session.WaveIndex, _session.Score, _session.Credits, purchased))
            {
                return;
            }

            EnsureRunId();
            string stamp = System.DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ", System.Globalization.CultureInfo.InvariantCulture);
            int savedHull;
            int savedShield;
            ReadShipVitals(out savedHull, out savedShield);
            RunSaveData data = RunSaveCodec.Capture(_session, _loadout.State, (int)DifficultySettings.Current, ActiveRunId, stamp, _boonRun, savedHull, savedShield, ActiveDailySeed, ActiveDailyDate, ActiveMutatorMask, _startWeaponDebt);
            if (!RunSaveCodec.IsValid(data))
            {
                return;
            }

            RunSaveStore.TrySaveRun(data);
        }

        private void ReadShipVitals(out int hullNow, out int shieldNow)
        {
            hullNow = -1;
            shieldNow = -1;
            if (_ship == null || _ship.Health == null || _ship.Health.Hull < 1)
            {
                return;
            }

            hullNow = _ship.Health.Hull;
            shieldNow = _ship.Health.Shield < 0 ? 0 : _ship.Health.Shield;
        }

        private GamePhase _raisedPhase = GamePhase.Hangar;

        private void RaiseStateChanged()
        {
            GamePhase previous = _raisedPhase;
            _raisedPhase = _session != null ? _session.Phase : GamePhase.Hangar;
            bool hangarReturn = _session != null
                && _session.Phase == GamePhase.Hangar
                && previous != GamePhase.Hangar;
            if (hangarReturn && AudioCues.Instance != null)
            {
                AudioCues.Instance.ArmHangarReturn();
            }

            if (StateChanged != null)
            {
                StateChanged();
            }

            if (_ui != null)
            {
                if (hangarReturn)
                {
                    _ui.BeginHangarReturn();
                }

                _ui.RequestRefresh();
            }

            ApplyShieldDuration();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.SyncMusicToPhase(_session.Phase, _session.WaveIndex);
            }

            if (_factory != null)
            {
                _factory.SetHangarDressingVisible(_session.Phase != GamePhase.Playing);
            }

            bool hangar = _session.Phase != GamePhase.Playing;
            if (_hangarPreview != null)
            {
                _hangarPreview.SetActive(hangar);
            }

            if (_ui != null)
            {
                _ui.EnsureHangarPreview(_ship);
            }

            if (_follow == null)
            {
                _follow = UnityEngine.Object.FindAnyObjectByType<FollowCamera>();
            }

            if (_follow != null)
            {
                _follow.SetHangarFraming(hangar);
            }

            MaybeWriteRun();
        }

        private void OfferBoonChoice(int clearedWave)
        {
            if (!CampaignCap.IsWorldBoundary(clearedWave) || _boonRun == null)
            {
                return;
            }

            EnsureRunId();
            int clearedWorld = WorldCatalog.NumberForWave(clearedWave);
            int offerSeed = ActiveDailySeed > 0 ? ActiveDailySeed : ActiveRunId;
            int[] offer = BoonCatalog.Draw(offerSeed, clearedWorld, _boonRun.Levels);
            if (offer.Length < BoonCatalog.OfferCount)
            {
                return;
            }

            _boonRun.SetPending(offer);
        }

        private void ClearBoons()
        {
            if (_boonRun != null)
            {
                _boonRun.Clear();
            }

            BoonHooks.Reset();
        }
    }
}
