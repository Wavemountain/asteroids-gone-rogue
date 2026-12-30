namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Grants 30–60 ms hitstops (80 ms only when flagged as life loss) and
    /// refuses to chain more than 120 ms inside any one-second window.
    /// A new request only extends the current stop; it never queues.
    /// A non-life-loss stop never grows past MaxSeconds from its start,
    /// even when it begins during or right after a life-loss stop.
    /// Reduce effects grants nothing. Unity-free.
    /// The driver applies the freeze with unscaled time and a non-zero scale
    /// so the music hold (timeScale == 0) and fixedDeltaTime stay untouched.
    /// </summary>
    public sealed class HitstopBudget
    {
        public const float MinSeconds = 0.03f;
        public const float MaxSeconds = 0.06f;
        public const float LifeLossMaxSeconds = 0.08f;
        public const float WindowSeconds = 1f;
        public const float CapSeconds = 0.12f;
        public const float OffensiveCapSeconds = 0.075f;
        public const int SlotCount = 8;
        public const float HullSeconds = 0.045f;
        public const float HeavySeconds = 0.06f;
        public const float BossSeconds = 0.06f;
        public const float ShieldBreakSeconds = 0.03f;
        public const float KillMidSeconds = 0.04f;
        public const int PriorityKillSmall = 1;
        public const int PriorityKillMid = 2;
        public const int PriorityKillLarge = 3;
        public const int PriorityBossKill = 4;
        public const int PriorityPlayer = 5;
        public const int PriorityLifeLoss = 6;

        private readonly float[] _stamp = new float[SlotCount];
        private readonly float[] _grant = new float[SlotCount];
        private readonly bool[] _player = new bool[SlotCount];
        private float _until;
        private float _start;
        private bool _lifeLoss;
        private int _priority;
        private bool _pending;
        private float _pendingAsk;
        private bool _pendingLifeLoss;
        private bool _pendingPlayer;
        private int _pendingPriority;
        private float _pendingNow;

        public float ActiveUntil
        {
            get { return _until; }
        }

        public bool Active(float now)
        {
            return now < _until;
        }

        public float UsedInWindow(float now)
        {
            float used = 0f;
            for (int slot = 0; slot < SlotCount; slot++)
            {
                if (_grant[slot] <= 0f)
                {
                    continue;
                }

                if (Age(now, _stamp[slot]) < WindowSeconds)
                {
                    used += _grant[slot];
                }
            }

            return used;
        }

        public float UsedOffensiveInWindow(float now)
        {
            float used = 0f;
            for (int slot = 0; slot < SlotCount; slot++)
            {
                if (_grant[slot] <= 0f || _player[slot])
                {
                    continue;
                }

                if (Age(now, _stamp[slot]) < WindowSeconds)
                {
                    used += _grant[slot];
                }
            }

            return used;
        }

        public float Request(float now, float requested, bool reduce)
        {
            return Request(now, requested, reduce, true, false, false, 0);
        }

        public float Request(float now, float requested, bool reduce, bool hitstopOn)
        {
            return Request(now, requested, reduce, hitstopOn, false, false, 0);
        }

        public float Request(float now, float requested, bool reduce, bool hitstopOn, bool lifeLoss)
        {
            int rank = lifeLoss ? PriorityLifeLoss : 0;
            return Request(now, requested, reduce, hitstopOn, lifeLoss, lifeLoss, rank);
        }

        public float Request(
            float now,
            float requested,
            bool reduce,
            bool hitstopOn,
            bool lifeLoss,
            bool playerDamage,
            int priority)
        {
            if (!hitstopOn || reduce || !EffectScale.AllowsHitstop(reduce) || requested <= 0f)
            {
                return 0f;
            }

            float ask = ClampAsk(requested, lifeLoss);
            bool player = lifeLoss || playerDamage;
            int rank = Rank(priority, lifeLoss, player);
            ExpireWindow(now);

            if (Active(now))
            {
                return Extend(now, ask, lifeLoss, player, rank);
            }

            return Begin(now, ask, lifeLoss, player, rank);
        }

        /// <summary>
        /// Collect a request for this frame. FlushOffers picks one winner.
        /// </summary>
        public void Offer(
            float now,
            float requested,
            bool lifeLoss,
            bool playerDamage,
            int priority)
        {
            if (requested <= 0f)
            {
                return;
            }

            bool player = lifeLoss || playerDamage;
            int rank = Rank(priority, lifeLoss, player);
            if (!_pending
                || rank > _pendingPriority
                || (rank == _pendingPriority && requested > _pendingAsk))
            {
                _pending = true;
                _pendingAsk = requested;
                _pendingLifeLoss = lifeLoss;
                _pendingPlayer = player;
                _pendingPriority = rank;
                _pendingNow = now;
            }
        }

        public float FlushOffers(bool reduce, bool hitstopOn)
        {
            if (!_pending)
            {
                return 0f;
            }

            float granted = Request(
                _pendingNow,
                _pendingAsk,
                reduce,
                hitstopOn,
                _pendingLifeLoss,
                _pendingPlayer,
                _pendingPriority);
            _pending = false;
            _pendingAsk = 0f;
            _pendingLifeLoss = false;
            _pendingPlayer = false;
            _pendingPriority = 0;
            return granted;
        }

        private float Begin(float now, float ask, bool lifeLoss, bool player, int rank)
        {
            float fitted = FitRoom(now, ask, player);
            if (fitted <= 0f)
            {
                return 0f;
            }

            WriteGrant(now, fitted, player);
            _start = now;
            _until = now + fitted;
            _lifeLoss = lifeLoss;
            _priority = rank;
            return fitted;
        }

        private float Extend(float now, float ask, bool lifeLoss, bool player, int rank)
        {
            if (!player && _priority >= PriorityPlayer)
            {
                return 0f;
            }

            float stopCap = MaxSeconds;
            if (lifeLoss || _lifeLoss)
            {
                stopCap = lifeLoss ? LifeLossMaxSeconds : MaxSeconds;
            }

            if (_lifeLoss && lifeLoss)
            {
                stopCap = LifeLossMaxSeconds;
            }

            if (!lifeLoss)
            {
                stopCap = MaxSeconds;
            }

            float desired = _start + ask;
            float hard = _start + stopCap;
            if (desired > hard)
            {
                desired = hard;
            }

            if (desired <= _until + 0.0005f)
            {
                return 0f;
            }

            float extra = desired - _until;
            float fitted = FitRoom(now, extra, player);
            if (fitted <= 0f)
            {
                return 0f;
            }

            WriteGrant(now, fitted, player);
            _until += fitted;
            if (lifeLoss)
            {
                _lifeLoss = true;
            }

            if (rank > _priority)
            {
                _priority = rank;
            }

            return fitted;
        }

        private float FitRoom(float now, float ask, bool player)
        {
            float room = CapSeconds - UsedInWindow(now);
            if (!player)
            {
                float offensiveRoom = OffensiveCapSeconds - UsedOffensiveInWindow(now);
                if (offensiveRoom < room)
                {
                    room = offensiveRoom;
                }
            }

            if (room <= 0.0005f)
            {
                return 0f;
            }

            if (ask <= room)
            {
                return ask;
            }

            if (!player || room < MinSeconds)
            {
                return 0f;
            }

            return room;
        }

        private void WriteGrant(float now, float grant, bool player)
        {
            int open = -1;
            for (int slot = 0; slot < SlotCount; slot++)
            {
                if (_grant[slot] <= 0f)
                {
                    open = slot;
                    break;
                }
            }

            if (open < 0)
            {
                open = 0;
                float oldest = _stamp[0];
                for (int slot = 1; slot < SlotCount; slot++)
                {
                    if (_stamp[slot] < oldest)
                    {
                        oldest = _stamp[slot];
                        open = slot;
                    }
                }
            }

            _stamp[open] = now;
            _grant[open] = grant;
            _player[open] = player;
        }

        private void ExpireWindow(float now)
        {
            for (int slot = 0; slot < SlotCount; slot++)
            {
                if (_grant[slot] <= 0f)
                {
                    continue;
                }

                if (Age(now, _stamp[slot]) >= WindowSeconds)
                {
                    _grant[slot] = 0f;
                    _player[slot] = false;
                }
            }
        }

        private static float ClampAsk(float requested, bool lifeLoss)
        {
            float ask = requested;
            if (ask < MinSeconds)
            {
                ask = MinSeconds;
            }

            float cap = lifeLoss ? LifeLossMaxSeconds : MaxSeconds;
            if (ask > cap)
            {
                ask = cap;
            }

            return ask;
        }

        private static int Rank(int priority, bool lifeLoss, bool player)
        {
            int rank = priority;
            if (player && rank < PriorityPlayer)
            {
                rank = PriorityPlayer;
            }

            if (lifeLoss && rank < PriorityLifeLoss)
            {
                rank = PriorityLifeLoss;
            }

            return rank;
        }

        private static float Age(float now, float stamp)
        {
            float age = now - stamp;
            if (age < 0f)
            {
                age = 0f;
            }

            return age;
        }
    }
}
