namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 1 shootable fuel cells. Unity-free so spawn, chain delay,
    /// damage, boss cap, and the player margin can be checked without the Editor.
    /// Layout worlds 2–7 stay off, including W4–W7 palette inherits.
    /// </summary>
    public static class ArenaFuelCellRules
    {
        public const int HitPoints = 2;
        public const float ChainDelaySeconds = 0.20f;
        public const float ExplosionRadius = 6.5f;
        public const float PlayerSafeRadius = 5.5f;
        public const int EnemyDamage = 4;
        public const int BossDamageCap = 4;
        public const int AsteroidDamage = 2;
        public const int PlayerDamage = 1;
        public const int MaxPerWave = 3;
        public const int BossWaveCount = 2;
        public const float MinPlayerDistance = 9f;
        public const float MinCellDistance = 10f;
        public const float ArenaRadius = 30f;
        public const float PlaceMaxRadius = 26.5f;
        public const float PlaceMinRadius = 11f;
        public const int PlaceAttempts = 48;
        public const float LaneRadius = 18f;
        public static readonly float[] LaneRadiusFallbacks = { 18f, 20f, 22f, 16f };
        public const float LaneEntryInset = 0.4f;   // EntryFlight.InsideSnap
        public const int MaxLaneCandidates = 16;    // DifficultyCurve.MaxSpawnedEnemies

        public static int LayoutWorld(int worldNumber)
        {
            int number = worldNumber < 1 ? 1 : worldNumber;
            return ((number - 1) % 7) + 1;
        }

        public static bool EnabledForWorld(int worldNumber)
        {
            return LayoutWorld(worldNumber) == 1;
        }

        public static bool EnabledForWave(int waveIndex)
        {
            int wave = waveIndex < 1 ? 1 : waveIndex;
            int world = ((wave - 1) / 5) + 1;
            return EnabledForWorld(world);
        }

        public static bool IsBossWave(int waveIndex)
        {
            int wave = waveIndex < 1 ? 1 : waveIndex;
            return wave >= 5 && (wave % 5) == 0;
        }

        public static int CountForWave(int waveIndex)
        {
            if (!EnabledForWave(waveIndex))
            {
                return 0;
            }

            return IsBossWave(waveIndex) ? BossWaveCount : MaxPerWave;
        }

        public static int HitsToDetonate()
        {
            return HitPoints;
        }

        public static bool DetonatesAfterHits(int hitsTaken)
        {
            return hitsTaken >= HitPoints;
        }

        public static float ChainDelay()
        {
            return ChainDelaySeconds;
        }

        public static bool InBlast(float distance)
        {
            return distance <= ExplosionRadius + 0.0001f;
        }

        public static int EnemyBlastDamage(bool boss)
        {
            int damage = EnemyDamage;
            if (boss && damage > BossDamageCap)
            {
                damage = BossDamageCap;
            }

            if (boss)
            {
                return BossDamageCap;
            }

            return damage;
        }

        public static int AsteroidBlastDamage()
        {
            return AsteroidDamage;
        }

        public static int PlayerBlastDamage(float distance)
        {
            if (distance > PlayerSafeRadius + 0.0001f)
            {
                return 0;
            }

            return PlayerDamage;
        }

        public static bool PlayerNeverInstakill()
        {
            return PlayerDamage <= 1;
        }

        public static int Mix(int wave, int seed, int index, int attempt)
        {
            int hash = wave * 374761393;
            hash += seed * 668265263;
            hash += (index + 1) * 1274126177;
            hash += (attempt + 1) * 1103515245;
            hash ^= hash >> 13;
            hash *= 1274126177;
            hash ^= hash >> 16;
            if (hash < 0)
            {
                hash = -hash;
            }

            return hash;
        }

        public static bool FarFromPlayer(float x, float z, float playerX, float playerZ)
        {
            float dx = x - playerX;
            float dz = z - playerZ;
            return ((dx * dx) + (dz * dz)) + 0.0001f >= MinPlayerDistance * MinPlayerDistance;
        }

        public static bool FarFromCells(float x, float z, float[] placedX, float[] placedZ, int placedCount)
        {
            if (placedX == null || placedZ == null)
            {
                return true;
            }

            int count = placedCount;
            if (count > placedX.Length)
            {
                count = placedX.Length;
            }

            if (count > placedZ.Length)
            {
                count = placedZ.Length;
            }

            float minSq = MinCellDistance * MinCellDistance;
            for (int i = 0; i < count; i++)
            {
                float dx = x - placedX[i];
                float dz = z - placedZ[i];
                if ((dx * dx) + (dz * dz) + 0.0001f < minSq)
                {
                    return false;
                }
            }

            return true;
        }

        public static bool InsideArena(float x, float z)
        {
            float r2 = (x * x) + (z * z);
            return r2 <= PlaceMaxRadius * PlaceMaxRadius + 0.0001f && r2 + 0.0001f >= PlaceMinRadius * PlaceMinRadius;
        }

        public static bool AcceptPlace(
            float x,
            float z,
            float playerX,
            float playerZ,
            float[] placedX,
            float[] placedZ,
            int placedCount)
        {
            return InsideArena(x, z)
                && FarFromPlayer(x, z, playerX, playerZ)
                && FarFromCells(x, z, placedX, placedZ, placedCount);
        }

        public static bool TryPlace(
            int waveIndex,
            int seed,
            int index,
            float playerX,
            float playerZ,
            float[] placedX,
            float[] placedZ,
            int placedCount,
            out float x,
            out float z)
        {
            x = 0f;
            z = 0f;
            if (!EnabledForWave(waveIndex) || index < 0 || index >= CountForWave(waveIndex))
            {
                return false;
            }

            for (int attempt = 0; attempt < PlaceAttempts; attempt++)
            {
                int hash = Mix(waveIndex, seed, index, attempt);
                float turn = (hash % 4096) / 4096f;
                float angle = turn * 6.28318530718f;
                float radial = PlaceMinRadius + (((hash / 4096) % 1000) / 999f) * (PlaceMaxRadius - PlaceMinRadius);
                float cx = (float)System.Math.Cos(angle) * radial;
                float cz = (float)System.Math.Sin(angle) * radial;
                if (AcceptPlace(cx, cz, playerX, playerZ, placedX, placedZ, placedCount))
                {
                    x = cx;
                    z = cz;
                    return true;
                }
            }

            float[] fallbackX = { 18f, -16f, 4f, -20f, 12f };
            float[] fallbackZ = { 8f, 14f, -20f, -6f, 18f };
            for (int i = 0; i < fallbackX.Length; i++)
            {
                int slot = (index + i) % fallbackX.Length;
                if (AcceptPlace(fallbackX[slot], fallbackZ[slot], playerX, playerZ, placedX, placedZ, placedCount))
                {
                    x = fallbackX[slot];
                    z = fallbackZ[slot];
                    return true;
                }
            }

            return false;
        }

        /// <summary>Placerar alla celler för vågen. Returnerar antal placerade (0 = använd inte, anroparen faller tillbaka).</summary>
        public static int PlaceOnLanes(
            int waveIndex,
            float playerX, float playerZ,
            float[] candAngles, int candCount,
            float[] laneX, float[] laneZ, int laneCount,
            float[] outX, float[] outZ)
        {
            if (!EnabledForWave(waveIndex) || candCount == 0 || candAngles == null || outX == null || outZ == null)
            {
                return 0;
            }

            int k = CountForWave(waveIndex);
            if (k < 1)
            {
                return 0;
            }

            if (candCount > candAngles.Length)
            {
                candCount = candAngles.Length;
            }

            if (candCount > MaxLaneCandidates)
            {
                candCount = MaxLaneCandidates;
            }

            float[] unique = new float[MaxLaneCandidates];
            int uniqueCount = 0;
            for (int i = 0; i < candCount; i++)
            {
                float angle = candAngles[i];
                bool duplicate = false;
                for (int u = 0; u < uniqueCount; u++)
                {
                    if (AngleDelta(angle, unique[u]) < 0.001f)
                    {
                        duplicate = true;
                        break;
                    }
                }

                if (duplicate)
                {
                    continue;
                }

                unique[uniqueCount] = angle;
                uniqueCount++;
            }

            if (uniqueCount == 0)
            {
                return 0;
            }

            int pick = k;
            if (pick > uniqueCount)
            {
                pick = uniqueCount;
            }

            if (outX.Length < pick || outZ.Length < pick)
            {
                return 0;
            }

            int lanes = laneCount;
            if (laneX == null || laneZ == null)
            {
                lanes = 0;
            }
            else
            {
                if (lanes > laneX.Length)
                {
                    lanes = laneX.Length;
                }

                if (lanes > laneZ.Length)
                {
                    lanes = laneZ.Length;
                }

                if (lanes < 0)
                {
                    lanes = 0;
                }
            }

            int[] combo = new int[pick];
            int[] best = new int[pick];
            float[] trialX = new float[pick];
            float[] trialZ = new float[pick];
            for (int r = 0; r < LaneRadiusFallbacks.Length; r++)
            {
                float rc = LaneRadiusFallbacks[r];
                int bestScore = -1;
                bool found = false;
                for (int i = 0; i < pick; i++)
                {
                    combo[i] = i;
                }

                while (true)
                {
                    bool accepted = true;
                    for (int p = 0; p < pick; p++)
                    {
                        float angle = unique[combo[p]];
                        trialX[p] = rc * (float)System.Math.Cos(angle);
                        trialZ[p] = rc * (float)System.Math.Sin(angle);
                        if (!AcceptPlace(trialX[p], trialZ[p], playerX, playerZ, trialX, trialZ, p))
                        {
                            accepted = false;
                            break;
                        }
                    }

                    if (accepted)
                    {
                        int score = ScoreLanes(trialX, trialZ, pick, laneX, laneZ, lanes, playerX, playerZ);
                        if (!found || score > bestScore)
                        {
                            bestScore = score;
                            found = true;
                            for (int p = 0; p < pick; p++)
                            {
                                best[p] = combo[p];
                            }
                        }
                    }

                    if (!NextCombination(combo, pick, uniqueCount))
                    {
                        break;
                    }
                }

                if (!found)
                {
                    continue;
                }

                for (int p = 0; p < pick; p++)
                {
                    float angle = unique[best[p]];
                    outX[p] = rc * (float)System.Math.Cos(angle);
                    outZ[p] = rc * (float)System.Math.Sin(angle);
                }

                return pick;
            }

            return 0;
        }

        static float AngleDelta(float a, float b)
        {
            float delta = a - b;
            if (delta < 0f)
            {
                delta = -delta;
            }

            const float tau = 6.28318530718f;
            while (delta > tau)
            {
                delta -= tau;
            }

            if (delta > tau - delta)
            {
                delta = tau - delta;
            }

            return delta;
        }

        static bool NextCombination(int[] combo, int pick, int uniqueCount)
        {
            int i = pick - 1;
            while (i >= 0)
            {
                int maxIndex = uniqueCount - pick + i;
                if (combo[i] < maxIndex)
                {
                    combo[i]++;
                    for (int j = i + 1; j < pick; j++)
                    {
                        combo[j] = combo[j - 1] + 1;
                    }

                    return true;
                }

                i--;
            }

            return false;
        }

        static int ScoreLanes(
            float[] cellX,
            float[] cellZ,
            int cellCount,
            float[] laneX,
            float[] laneZ,
            int laneCount,
            float playerX,
            float playerZ)
        {
            int score = 0;
            for (int i = 0; i < laneCount; i++)
            {
                bool covered = false;
                for (int c = 0; c < cellCount; c++)
                {
                    if (DistanceToSegment(cellX[c], cellZ[c], laneX[i], laneZ[i], playerX, playerZ)
                        <= ExplosionRadius + 0.0001f)
                    {
                        covered = true;
                        break;
                    }
                }

                if (covered)
                {
                    score++;
                }
            }

            return score;
        }

        static float DistanceToSegment(float px, float pz, float ax, float az, float bx, float bz)
        {
            float abx = bx - ax;
            float abz = bz - az;
            float apx = px - ax;
            float apz = pz - az;
            float abLenSq = (abx * abx) + (abz * abz);
            float t = 0f;
            if (abLenSq > 0.0000001f)
            {
                t = ((apx * abx) + (apz * abz)) / abLenSq;
                if (t < 0f)
                {
                    t = 0f;
                }

                if (t > 1f)
                {
                    t = 1f;
                }
            }

            float dx = px - (ax + (t * abx));
            float dz = pz - (az + (t * abz));
            return (float)System.Math.Sqrt((dx * dx) + (dz * dz));
        }

        public static bool SelfCheck()
        {
            if (HitsToDetonate() != 2 || ChainDelay() < 0.199f || ChainDelay() > 0.201f)
            {
                return false;
            }

            if (!InBlast(6.5f) || InBlast(6.51f))
            {
                return false;
            }

            if (PlayerBlastDamage(5.5f) != 1 || PlayerBlastDamage(5.51f) != 0 || PlayerBlastDamage(6.5f) != 0)
            {
                return false;
            }

            if (EnemyBlastDamage(false) != 4 || EnemyBlastDamage(true) != 4 || AsteroidBlastDamage() != 2)
            {
                return false;
            }

            if (CountForWave(1) != 3 || CountForWave(5) != 2 || CountForWave(6) != 0 || CountForWave(11) != 0)
            {
                return false;
            }

            if (!EnabledForWorld(1) || EnabledForWorld(2) || EnabledForWorld(5) || !EnabledForWorld(8))
            {
                return false;
            }

            float[] px = new float[3];
            float[] pz = new float[3];
            int placed = 0;
            for (int i = 0; i < 3; i++)
            {
                float x;
                float z;
                if (!TryPlace(1, 0, i, 0f, 0f, px, pz, placed, out x, out z))
                {
                    return false;
                }

                if (!AcceptPlace(x, z, 0f, 0f, px, pz, placed))
                {
                    return false;
                }

                px[placed] = x;
                pz[placed] = z;
                placed++;
            }

            return placed == 3 && PlayerNeverInstakill();
        }
    }
}
