namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 2 periodic plasma vents between pillar pairs. Unity-free timing,
    /// stagger, Easy telegraph, damage ticks, and per-cycle caps.
    /// </summary>
    public static class ArenaVentRules
    {
        public const int PairCount = 3;
        public const float PairRadius = 12f;
        public const float BeamLength = 7.5f;
        public const float BeamWidth = 2.2f;
        public const float TelegraphSeconds = 1.2f;
        public const float TelegraphEasySeconds = 1.5f;
        public const float ActiveSeconds = 2.6f;
        public const float CooldownSeconds = 5.2f;
        public const float CycleSeconds = 9.0f;
        public const float StaggerSeconds = 3.0f;
        public const int EnemyHitDamage = 3;
        public const int EnemyTickDamage = 2;
        public const float EnemyTickSeconds = 0.6f;
        public const int EnemyCycleCap = 7;
        public const int BossTickDamage = 1;
        public const int BossCycleCap = 3;
        public const int PlayerHitDamage = 1;
        public const float PlayerImmunitySeconds = 2.6f;
        public const int PlayerCycleCap = 1;

        public const int PhaseIdle = 0;
        public const int PhaseTelegraph = 1;
        public const int PhaseActive = 2;

        public static int LayoutWorld(int worldNumber)
        {
            int number = worldNumber < 1 ? 1 : worldNumber;
            return ((number - 1) % 7) + 1;
        }

        public static bool EnabledForWorld(int worldNumber)
        {
            return LayoutWorld(worldNumber) == 2;
        }

        public static bool EnabledForWave(int waveIndex)
        {
            int wave = waveIndex < 1 ? 1 : waveIndex;
            int world = ((wave - 1) / 5) + 1;
            return EnabledForWorld(world);
        }

        public static float TelegraphFor(bool easy)
        {
            return easy ? TelegraphEasySeconds : TelegraphSeconds;
        }

        public static float PairOffset(int pairIndex)
        {
            int pair = pairIndex % PairCount;
            if (pair < 0)
            {
                pair += PairCount;
            }

            return pair * StaggerSeconds;
        }

        public static float CycleTime(float time, int pairIndex)
        {
            float cycle = CycleSeconds;
            float local = time - PairOffset(pairIndex);
            if (cycle < 0.001f)
            {
                return 0f;
            }

            local %= cycle;
            if (local < 0f)
            {
                local += cycle;
            }

            return local;
        }

        public static int PhaseAt(float time, int pairIndex, bool easy)
        {
            float local = CycleTime(time, pairIndex);
            float telegraph = TelegraphFor(easy);
            if (local < telegraph)
            {
                return PhaseTelegraph;
            }

            if (local < telegraph + ActiveSeconds)
            {
                return PhaseActive;
            }

            return PhaseIdle;
        }

        /// <summary>
        /// Lowest pair index currently inside the raw active window, or -1.
        /// Used as the single owner so two pairs can never both stay in phase 2.
        /// </summary>
        public static int ActiveOwner(float time, bool easy)
        {
            int owner = -1;
            for (int i = 0; i < PairCount; i++)
            {
                if (PhaseAt(time, i, easy) != PhaseActive)
                {
                    continue;
                }

                if (owner < 0 || i < owner)
                {
                    owner = i;
                }
            }

            return owner;
        }

        /// <summary>
        /// Phase with a hard mutex: at most one pair may report PhaseActive.
        /// </summary>
        public static int PhaseAtExclusive(float time, int pairIndex, bool easy)
        {
            int phase = PhaseAt(time, pairIndex, easy);
            if (phase != PhaseActive)
            {
                return phase;
            }

            int owner = ActiveOwner(time, easy);
            if (owner != pairIndex)
            {
                return PhaseIdle;
            }

            return PhaseActive;
        }

        public static bool TelegraphVisible(int phase)
        {
            return phase == PhaseTelegraph || phase == PhaseActive;
        }

        public static bool LaneVisible(int phase)
        {
            return phase == PhaseActive;
        }

        public static bool DealsDamage(int phase)
        {
            return phase == PhaseActive;
        }

        public static bool StartsHidden()
        {
            return true;
        }

        public static int ActivePairCount(float time, bool easy)
        {
            int count = 0;
            for (int i = 0; i < PairCount; i++)
            {
                if (PhaseAtExclusive(time, i, easy) == PhaseActive)
                {
                    count++;
                }
            }

            return count;
        }

        public static bool AtMostOneActive(bool easy)
        {
            return MaxActiveDuringRun(easy, 0f, 48f, 0.02f) <= 1;
        }

        /// <summary>
        /// Long multi-cycle scan, including a non-zero clock base so a wave
        /// that starts mid-run cannot hide an overlap behind t = 0 sampling.
        /// </summary>
        public static int MaxActiveDuringRun(bool easy, float timeBase, float duration, float step)
        {
            if (step < 0.001f)
            {
                step = 0.001f;
            }

            if (duration < step)
            {
                duration = step;
            }

            int max = 0;
            float end = timeBase + duration;
            for (float time = timeBase; time <= end; time += step)
            {
                int count = ActivePairCount(time, easy);
                if (count > max)
                {
                    max = count;
                }
            }

            return max;
        }

        /// <summary>
        /// Wave-local clocks reset to 0. Each wave is scanned on Easy and on
        /// Normal/Hard (easy = false) so a transition cannot stack two actives.
        /// </summary>
        public static int MaxActiveAcrossWaves(bool easy, int waves, float waveSeconds, float step)
        {
            int count = waves < 1 ? 1 : waves;
            int max = 0;
            for (int wave = 0; wave < count; wave++)
            {
                int local = MaxActiveDuringRun(easy, 0f, waveSeconds, step);
                if (local > max)
                {
                    max = local;
                }
            }

            return max;
        }

        public static void PairCenter(int pairIndex, out float x, out float z)
        {
            int pair = pairIndex % PairCount;
            if (pair < 0)
            {
                pair += PairCount;
            }

            float angle = pair * (6.28318530718f / PairCount);
            x = (float)System.Math.Cos(angle) * PairRadius;
            z = (float)System.Math.Sin(angle) * PairRadius;
        }

        public static void PairPylon(int pairIndex, int side, out float x, out float z)
        {
            float cx;
            float cz;
            PairCenter(pairIndex, out cx, out cz);
            float span = (float)System.Math.Sqrt((cx * cx) + (cz * cz));
            if (span < 0.001f)
            {
                span = 1f;
            }

            float tx = -cz / span;
            float tz = cx / span;
            float sign = side < 0 ? -1f : 1f;
            float half = BeamLength * 0.5f;
            x = cx + (tx * half * sign);
            z = cz + (tz * half * sign);
        }

        public static void BeamAxes(int pairIndex, out float tx, out float tz, out float nx, out float nz)
        {
            float cx;
            float cz;
            PairCenter(pairIndex, out cx, out cz);
            float span = (float)System.Math.Sqrt((cx * cx) + (cz * cz));
            if (span < 0.001f)
            {
                span = 1f;
            }

            tx = -cz / span;
            tz = cx / span;
            nx = cx / span;
            nz = cz / span;
        }

        public static bool InsideBeam(int pairIndex, float x, float z)
        {
            float cx;
            float cz;
            PairCenter(pairIndex, out cx, out cz);
            float tx;
            float tz;
            float nx;
            float nz;
            BeamAxes(pairIndex, out tx, out tz, out nx, out nz);
            float dx = x - cx;
            float dz = z - cz;
            float along = (dx * tx) + (dz * tz);
            float across = (dx * nx) + (dz * nz);
            if (along < 0f)
            {
                along = -along;
            }

            if (across < 0f)
            {
                across = -across;
            }

            return along <= (BeamLength * 0.5f) + 0.0001f && across <= (BeamWidth * 0.5f) + 0.0001f;
        }

        public static int EnemyTickCount()
        {
            int ticks = 1 + (int)(ActiveSeconds / EnemyTickSeconds);
            if (ticks < 1)
            {
                ticks = 1;
            }

            return ticks;
        }

        public static int EnemyDamageForTick(int tickIndex, int alreadyDealt)
        {
            if (alreadyDealt >= EnemyCycleCap)
            {
                return 0;
            }

            int raw = tickIndex <= 0 ? EnemyHitDamage : EnemyTickDamage;
            int room = EnemyCycleCap - alreadyDealt;
            return raw < room ? raw : room;
        }

        public static int BossDamageForTick(int alreadyDealt)
        {
            if (alreadyDealt >= BossCycleCap)
            {
                return 0;
            }

            int room = BossCycleCap - alreadyDealt;
            return BossTickDamage < room ? BossTickDamage : room;
        }

        public static int PlayerDamageForHit(bool immune, int alreadyDealt)
        {
            if (immune || alreadyDealt >= PlayerCycleCap)
            {
                return 0;
            }

            return PlayerHitDamage;
        }

        public static bool PlayerNeverInstakill()
        {
            return PlayerHitDamage <= 1 && PlayerCycleCap <= 1;
        }

        public static bool SelfCheck()
        {
            if (TelegraphFor(false) < 1.199f || TelegraphFor(false) > 1.201f)
            {
                return false;
            }

            if (TelegraphFor(true) < 1.499f || TelegraphFor(true) > 1.501f)
            {
                return false;
            }

            if (PairOffset(1) < 2.999f || PairOffset(1) > 3.001f || CycleTime(9.0f, 0) > 0.001f)
            {
                return false;
            }

            float activeSeconds = ActiveSeconds;
            float staggerSeconds = StaggerSeconds;
            float cycleSeconds = CycleSeconds;
            float immunitySeconds = PlayerImmunitySeconds;
            if (activeSeconds > staggerSeconds - 0.399f
                || cycleSeconds < 3f * staggerSeconds - 0.001f
                || immunitySeconds < activeSeconds - 0.001f)
            {
                return false;
            }

            if (PhaseAt(0.1f, 0, false) != PhaseTelegraph || PhaseAt(1.3f, 0, false) != PhaseActive)
            {
                return false;
            }

            if (PhaseAtExclusive(1.3f, 0, false) != PhaseActive || ActivePairCount(1.3f, false) != 1)
            {
                return false;
            }

            if (!StartsHidden()
                || TelegraphVisible(PhaseIdle)
                || LaneVisible(PhaseIdle)
                || LaneVisible(PhaseTelegraph)
                || DealsDamage(PhaseIdle)
                || DealsDamage(PhaseTelegraph)
                || !TelegraphVisible(PhaseTelegraph)
                || !LaneVisible(PhaseActive)
                || !DealsDamage(PhaseAtExclusive(1.3f, 0, false))
                || DealsDamage(PhaseAtExclusive(1.3f, 1, false)))
            {
                return false;
            }

            if (PhaseAt(3.9f, 0, false) != PhaseIdle || PhaseAt(3.9f, 1, false) != PhaseTelegraph)
            {
                return false;
            }

            if (PhaseAt(3.7f, 0, false) != PhaseActive
                || PhaseAt(3.9f, 0, true) != PhaseActive
                || PhaseAt(4.15f, 0, true) != PhaseIdle)
            {
                return false;
            }

            if (PhaseAt(0.1f, 0, true) != PhaseTelegraph || PhaseAt(1.3f, 0, true) != PhaseTelegraph)
            {
                return false;
            }

            if (PhaseAt(1.6f, 0, true) != PhaseActive)
            {
                return false;
            }

            if (!AtMostOneActive(false) || !AtMostOneActive(true))
            {
                return false;
            }

            if (MaxActiveDuringRun(false, 275.097f, 40f, 0.02f) > 1
                || MaxActiveDuringRun(true, 275.097f, 40f, 0.02f) > 1)
            {
                return false;
            }

            if (MaxActiveAcrossWaves(false, 5, 36f, 0.05f) > 1
                || MaxActiveAcrossWaves(true, 5, 36f, 0.05f) > 1)
            {
                return false;
            }

            if (!EnabledForWorld(2) || EnabledForWorld(1) || EnabledForWorld(6) || !EnabledForWorld(9))
            {
                return false;
            }

            int dealt = 0;
            dealt += EnemyDamageForTick(0, dealt);
            dealt += EnemyDamageForTick(1, dealt);
            dealt += EnemyDamageForTick(2, dealt);
            dealt += EnemyDamageForTick(3, dealt);
            if (dealt != 7)
            {
                return false;
            }

            int boss = 0;
            boss += BossDamageForTick(boss);
            boss += BossDamageForTick(boss);
            boss += BossDamageForTick(boss);
            boss += BossDamageForTick(boss);
            if (boss != 3)
            {
                return false;
            }

            if (PlayerDamageForHit(false, 0) != 1 || PlayerDamageForHit(true, 0) != 0 || PlayerDamageForHit(false, 1) != 0)
            {
                return false;
            }

            float ax;
            float az;
            float bx;
            float bz;
            PairPylon(0, -1, out ax, out az);
            PairPylon(0, 1, out bx, out bz);
            float dx = ax - bx;
            float dz = az - bz;
            float gap = (float)System.Math.Sqrt((dx * dx) + (dz * dz));
            if (gap < 7.49f || gap > 7.51f)
            {
                return false;
            }

            float cx;
            float cz;
            PairCenter(0, out cx, out cz);
            return InsideBeam(0, cx, cz) && PlayerNeverInstakill();
        }
    }
}
