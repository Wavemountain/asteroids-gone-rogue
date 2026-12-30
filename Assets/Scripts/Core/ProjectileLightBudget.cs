namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Point-light budget for rail shots, heavy kills, and pierce shots
    /// (Docs/0.48/02_lighting_rim_key.md §3). Other shots stay unlit.
    /// Unity-free. The daily roll is not read here.
    /// </summary>
    public struct ProjectileLightSlot
    {
        public int Kind;
        public float Until;
        public int ColorId;
    }

    public static class ProjectileLightBudget
    {
        public const int PoolSize = 4;
        public const int MaxFull = 4;
        public const int KindNone = 0;
        public const int KindPierce = 1;
        public const int KindKill = 2;
        public const int KindRail = 3;
        public const int KindExplodeMid = 4;

        public const float RailIntensity = 2.0f;
        public const float RailRange = 4f;
        public const float RailSeconds = 0.12f;
        public const float KillIntensity = 2.5f;
        public const float KillRange = 6f;
        public const float KillSeconds = 0.18f;
        public const float ExplodeMidIntensity = 1.4f;
        public const float ExplodeMidRange = 4f;
        public const float ExplodeMidSeconds = 0.12f;
        public const int ExplosionLightCap = 2;
        public const float ExplosionLightHeight = 0.8f;
        public const float PierceIntensity = 1.2f;
        public const float PierceRange = 3f;
        public const float PierceSeconds = 2.4f;

        public static int ActiveCap(bool reduce, int pixelLightCount)
        {
            int cap = MaxFull;
            if (reduce)
            {
                cap = EffectScale.ProjectileLightMaxReduced;
            }

            if (pixelLightCount <= 0)
            {
                return 0;
            }

            if (pixelLightCount < cap)
            {
                return pixelLightCount;
            }

            return cap;
        }

        public static float IntensityFor(int kind, bool reduce)
        {
            float value = 0f;
            if (kind == KindRail)
            {
                value = RailIntensity;
            }
            else if (kind == KindKill)
            {
                value = KillIntensity;
            }
            else if (kind == KindPierce)
            {
                value = PierceIntensity;
            }
            else if (kind == KindExplodeMid)
            {
                value = ExplodeMidIntensity;
            }

            if (reduce)
            {
                value *= EffectScale.ProjectileLightMul;
            }

            return value;
        }

        public static bool IsExplosionLight(int kind)
        {
            return kind == KindKill || kind == KindExplodeMid;
        }

        public static bool AllowsExplosionLight(bool reduce, int flashLevel)
        {
            if (reduce)
            {
                return false;
            }

            return FeelScale.FlashScale(flashLevel) > 0f;
        }

        public static float ExplosionIntensity(int kind, bool reduce, int flashLevel)
        {
            if (!AllowsExplosionLight(reduce, flashLevel))
            {
                return 0f;
            }

            return IntensityFor(kind, false) * FeelScale.FlashScale(flashLevel);
        }

        public static float DecayIntensity(float start, float age, float seconds)
        {
            if (start <= 0f || seconds <= 0.0001f)
            {
                return 0f;
            }

            float u = age / seconds;
            if (u < 0f)
            {
                u = 0f;
            }

            if (u >= 1f)
            {
                return 0f;
            }

            float remain = 1f - u;
            return start * remain * remain;
        }

        public static int LiveExplosionLights(ProjectileLightSlot[] slots, int cap, float now)
        {
            if (slots == null || cap <= 0)
            {
                return 0;
            }

            int limit = cap;
            if (limit > slots.Length)
            {
                limit = slots.Length;
            }

            int live = 0;
            int index = 0;
            while (index < limit)
            {
                if (IsExplosionLight(slots[index].Kind) && slots[index].Until > now)
                {
                    live++;
                }

                index++;
            }

            return live;
        }

        public static float RangeFor(int kind)
        {
            if (kind == KindRail)
            {
                return RailRange;
            }

            if (kind == KindKill)
            {
                return KillRange;
            }

            if (kind == KindPierce)
            {
                return PierceRange;
            }

            if (kind == KindExplodeMid)
            {
                return ExplodeMidRange;
            }

            return 0f;
        }

        public static float SecondsFor(int kind)
        {
            if (kind == KindRail)
            {
                return RailSeconds;
            }

            if (kind == KindKill)
            {
                return KillSeconds;
            }

            if (kind == KindPierce)
            {
                return PierceSeconds;
            }

            if (kind == KindExplodeMid)
            {
                return ExplodeMidSeconds;
            }

            return 0f;
        }

        public static int Priority(int kind)
        {
            if (kind == KindRail)
            {
                return 3;
            }

            if (kind == KindKill || kind == KindExplodeMid)
            {
                return 2;
            }

            if (kind == KindPierce)
            {
                return 1;
            }

            return 0;
        }

        /// <summary>
        /// Take a free slot under <paramref name="cap"/>, or steal the lowest
        /// priority slot when the new kind outranks it. Returns -1 when full
        /// of equal or higher lights. No random selection.
        /// </summary>
        public static int TryAcquire(ProjectileLightSlot[] slots, int cap, int kind, float now, float seconds, int colorId)
        {
            if (slots == null || kind == KindNone || cap <= 0)
            {
                return -1;
            }

            if (IsExplosionLight(kind) && LiveExplosionLights(slots, cap, now) >= ExplosionLightCap)
            {
                if (kind != KindKill)
                {
                    return -1;
                }

                int replace = OldestKind(slots, cap, KindExplodeMid, now);
                if (replace < 0)
                {
                    return -1;
                }

                ProjectileLightSlot swap = slots[replace];
                swap.Kind = kind;
                swap.Until = now + seconds;
                swap.ColorId = colorId;
                slots[replace] = swap;
                return replace;
            }

            if (seconds < 0f)
            {
                seconds = 0f;
            }

            int limit = cap;
            if (limit > slots.Length)
            {
                limit = slots.Length;
            }

            if (limit > PoolSize)
            {
                limit = PoolSize;
            }

            int free = -1;
            int steal = -1;
            int stealPriority = 99;
            float stealUntil = 0f;
            int index = 0;
            while (index < limit)
            {
                bool expired = slots[index].Kind == KindNone || slots[index].Until <= now;
                if (expired)
                {
                    if (free < 0)
                    {
                        free = index;
                    }
                }
                else if (Priority(kind) > Priority(slots[index].Kind))
                {
                    int pri = Priority(slots[index].Kind);
                    if (pri < stealPriority || (pri == stealPriority && slots[index].Until < stealUntil))
                    {
                        steal = index;
                        stealPriority = pri;
                        stealUntil = slots[index].Until;
                    }
                }

                index++;
            }

            int chosen = free >= 0 ? free : steal;
            if (chosen < 0)
            {
                return -1;
            }

            ProjectileLightSlot slot = slots[chosen];
            slot.Kind = kind;
            slot.Until = now + seconds;
            slot.ColorId = colorId;
            slots[chosen] = slot;
            return chosen;
        }

        public static int LiveCount(ProjectileLightSlot[] slots, int cap, float now)
        {
            if (slots == null || cap <= 0)
            {
                return 0;
            }

            int limit = cap;
            if (limit > slots.Length)
            {
                limit = slots.Length;
            }

            int live = 0;
            int index = 0;
            while (index < limit)
            {
                if (slots[index].Kind != KindNone && slots[index].Until > now)
                {
                    live++;
                }

                index++;
            }

            return live;
        }

        public static bool SelfCheck()
        {
            if (Bad(PoolSize != 4 || MaxFull != 4 || EffectScale.ProjectileLightMaxReduced != 2))
            {
                return false;
            }

            if (Bad(EffectScale.ProjectileLightMul != 0.5f))
            {
                return false;
            }

            if (ActiveCap(false, 6) != 4 || ActiveCap(true, 6) != 2 || ActiveCap(false, 3) != 3)
            {
                return false;
            }

            if (ActiveCap(false, 0) != 0 || ActiveCap(true, 1) != 1 || ActiveCap(true, 8) != 2)
            {
                return false;
            }

            if (IntensityFor(KindRail, false) != RailIntensity || IntensityFor(KindRail, true) != 1f)
            {
                return false;
            }

            if (IntensityFor(KindKill, true) != KillIntensity * 0.5f || RangeFor(KindPierce) != PierceRange)
            {
                return false;
            }

            float midIntensity = ExplodeMidIntensity;
            float midRange = ExplodeMidRange;
            float midSeconds = ExplodeMidSeconds;
            if (midIntensity < 1.399f || midIntensity > 1.401f || midRange < 3.999f || midRange > 4.001f || midSeconds < 0.119f || midSeconds > 0.121f)
            {
                return false;
            }

            float killIntensity = KillIntensity;
            float killRange = KillRange;
            float killSeconds = KillSeconds;
            int lightCap = ExplosionLightCap;
            if (killIntensity < 2.499f || killIntensity > 2.501f || killRange < 5.999f || killRange > 6.001f || killSeconds < 0.179f || killSeconds > 0.181f || lightCap != 2)
            {
                return false;
            }

            if (AllowsExplosionLight(true, FeelScale.FlashFull) || AllowsExplosionLight(false, FeelScale.FlashOff))
            {
                return false;
            }

            if (ExplosionIntensity(KindExplodeMid, false, FeelScale.FlashHalf) != ExplodeMidIntensity * 0.5f)
            {
                return false;
            }

            if (DecayIntensity(2f, 0f, 0.12f) != 2f || DecayIntensity(2f, 0.12f, 0.12f) != 0f)
            {
                return false;
            }

            if (Priority(KindRail) <= Priority(KindKill) || Priority(KindKill) <= Priority(KindPierce))
            {
                return false;
            }

            ProjectileLightSlot[] slots = new ProjectileLightSlot[PoolSize];
            int guard = 0;
            while (guard < PoolSize)
            {
                int taken = TryAcquire(slots, 4, KindPierce, 0f, PierceSeconds, EmissionTargets.Primary);
                if (taken != guard)
                {
                    return false;
                }

                guard++;
            }

            if (TryAcquire(slots, 4, KindPierce, 0.1f, PierceSeconds, EmissionTargets.Primary) >= 0)
            {
                return false;
            }

            if (LiveCount(slots, 4, 0.1f) != 4)
            {
                return false;
            }

            int stolen = TryAcquire(slots, 4, KindRail, 0.2f, RailSeconds, EmissionTargets.Primary);
            if (stolen < 0 || slots[stolen].Kind != KindRail)
            {
                return false;
            }

            if (LiveCount(slots, 4, 0.2f) != 4)
            {
                return false;
            }

            ProjectileLightSlot[] reduced = new ProjectileLightSlot[PoolSize];
            int first = TryAcquire(reduced, ActiveCap(true, 6), KindKill, 1f, KillSeconds, EmissionTargets.Danger);
            int second = TryAcquire(reduced, ActiveCap(true, 6), KindPierce, 1f, PierceSeconds, EmissionTargets.Primary);
            int third = TryAcquire(reduced, ActiveCap(true, 6), KindRail, 1f, RailSeconds, EmissionTargets.Primary);
            if (first < 0 || second < 0 || third < 0 || reduced[third].Kind != KindRail)
            {
                return false;
            }

            if (third == first)
            {
                return false;
            }

            if (LiveCount(reduced, 2, 1f) != 2 || LiveCount(reduced, 0, 1f) != 0)
            {
                return false;
            }

            if (TryAcquire(null, 4, KindRail, 0f, RailSeconds, EmissionTargets.Primary) != -1)
            {
                return false;
            }

            ProjectileLightSlot[] booms = new ProjectileLightSlot[PoolSize];
            int boomA = TryAcquire(booms, 4, KindExplodeMid, 2f, ExplodeMidSeconds, EmissionTargets.Danger);
            int boomB = TryAcquire(booms, 4, KindKill, 2f, KillSeconds, EmissionTargets.Danger);
            int boomC = TryAcquire(booms, 4, KindExplodeMid, 2.01f, ExplodeMidSeconds, EmissionTargets.Danger);
            if (boomA < 0 || boomB < 0 || boomC >= 0 || LiveExplosionLights(booms, 4, 2.01f) != 2)
            {
                return false;
            }

            int boomL = TryAcquire(booms, 4, KindKill, 2.02f, KillSeconds, EmissionTargets.Danger);
            if (boomL < 0 || LiveExplosionLights(booms, 4, 2.02f) != 2)
            {
                return false;
            }

            return true;
        }

        private static int OldestKind(ProjectileLightSlot[] slots, int cap, int kind, float now)
        {
            int limit = cap;
            if (limit > slots.Length)
            {
                limit = slots.Length;
            }

            int chosen = -1;
            float until = 0f;
            int index = 0;
            while (index < limit)
            {
                if (slots[index].Kind == kind && slots[index].Until > now)
                {
                    if (chosen < 0 || slots[index].Until < until)
                    {
                        chosen = index;
                        until = slots[index].Until;
                    }
                }

                index++;
            }

            return chosen;
        }

        private static bool Bad(bool failed)
        {
            return failed;
        }
    }
}
