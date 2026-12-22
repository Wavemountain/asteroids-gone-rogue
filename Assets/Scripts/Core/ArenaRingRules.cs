namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 3 ring arena: central reactor pillar and four boost zones.
    /// Unity-free clamp, spawn safety, boost speed/thrust, and decay.
    /// </summary>
    public static class ArenaRingRules
    {
        public const float OuterRadius = 30f;
        public const float PillarRadius = 6.5f;
        public const float FreeRingWidth = 23.5f;
        public const int BoostCount = 4;
        public const float BoostOrbit = 18f;
        public const float BoostRadius = 4.5f;
        public const float SpeedBonus = 0.30f;
        public const float ThrustBonus = 0.35f;
        public const float BaseMaxSpeed = 16f;
        public const float BaseThrust = 28f;
        public const float BoostedMaxSpeed = 20.8f;
        public const float BoostedThrust = 37.8f;
        public const float DecaySeconds = 0.8f;
        public const float TailwindMax = 4f;
        public const float PlayerSpawnX = 0f;
        public const float PlayerSpawnZ = 12f;
        public const float SpawnPad = 0.45f;

        public static int LayoutWorld(int worldNumber)
        {
            int number = worldNumber < 1 ? 1 : worldNumber;
            return ((number - 1) % 7) + 1;
        }

        public static bool EnabledForWorld(int worldNumber)
        {
            return LayoutWorld(worldNumber) == 3;
        }

        public static bool EnabledForWave(int waveIndex)
        {
            int wave = waveIndex < 1 ? 1 : waveIndex;
            int world = ((wave - 1) / 5) + 1;
            return EnabledForWorld(world);
        }

        public static float PlanarRadius(float x, float z)
        {
            return (float)System.Math.Sqrt((x * x) + (z * z));
        }

        public static bool InsidePillar(float x, float z, float bodyRadius)
        {
            float need = PillarRadius + (bodyRadius < 0f ? 0f : bodyRadius);
            return PlanarRadius(x, z) + 0.0001f < need;
        }

        public static void ClampOutOfPillar(float x, float z, float bodyRadius, out float ox, out float oz)
        {
            float need = PillarRadius + (bodyRadius < 0f ? 0f : bodyRadius);
            float radius = PlanarRadius(x, z);
            if (radius + 0.0001f >= need)
            {
                ox = x;
                oz = z;
                return;
            }

            if (radius < 0.001f)
            {
                ox = 0f;
                oz = need;
                return;
            }

            float scale = need / radius;
            ox = x * scale;
            oz = z * scale;
        }

        public static bool SpawnSafe(float x, float z, float bodyRadius)
        {
            float need = PillarRadius + (bodyRadius < 0f ? 0f : bodyRadius) + SpawnPad;
            float radius = PlanarRadius(x, z);
            return radius + 0.0001f >= need && radius <= OuterRadius + 0.0001f;
        }

        public static void SafeSpawn(float x, float z, float bodyRadius, out float ox, out float oz)
        {
            float need = PillarRadius + (bodyRadius < 0f ? 0f : bodyRadius) + SpawnPad;
            ClampOutOfPillar(x, z, need - PillarRadius, out ox, out oz);
            float radius = PlanarRadius(ox, oz);
            if (radius > OuterRadius - 1.5f && radius > 0.001f)
            {
                float scale = (OuterRadius - 1.5f) / radius;
                ox *= scale;
                oz *= scale;
                ClampOutOfPillar(ox, oz, need - PillarRadius, out ox, out oz);
            }
        }

        public static void PlayerSpawn(out float x, out float z)
        {
            SafeSpawn(PlayerSpawnX, PlayerSpawnZ, 0.55f, out x, out z);
        }

        public static void BoostCenter(int index, out float x, out float z)
        {
            int slot = index % BoostCount;
            if (slot < 0)
            {
                slot += BoostCount;
            }

            float angle = slot * (6.28318530718f / BoostCount);
            x = (float)System.Math.Cos(angle) * BoostOrbit;
            z = (float)System.Math.Sin(angle) * BoostOrbit;
        }

        public static bool InsideBoost(float x, float z)
        {
            float limit = BoostRadius * BoostRadius;
            for (int i = 0; i < BoostCount; i++)
            {
                float cx;
                float cz;
                BoostCenter(i, out cx, out cz);
                float dx = x - cx;
                float dz = z - cz;
                if ((dx * dx) + (dz * dz) <= limit + 0.0001f)
                {
                    return true;
                }
            }

            return false;
        }

        public static float BoostFactor(bool inside, float secondsSinceExit)
        {
            if (inside)
            {
                return 1f;
            }

            if (secondsSinceExit <= 0f)
            {
                return 1f;
            }

            if (secondsSinceExit >= DecaySeconds)
            {
                return 0f;
            }

            float t = secondsSinceExit / DecaySeconds;
            float smooth = t * t * (3f - (2f * t));
            return 1f - smooth;
        }

        public static float MaxSpeed(float baseSpeed, float factor)
        {
            float f = Clamp01(factor);
            return baseSpeed * (1f + (SpeedBonus * f));
        }

        public static float Thrust(float baseThrust, float factor)
        {
            float f = Clamp01(factor);
            return baseThrust * (1f + (ThrustBonus * f));
        }

        public static float Tailwind(float factor, float steerX, float steerZ, float posX, float posZ)
        {
            float f = Clamp01(factor);
            if (f <= 0f)
            {
                return 0f;
            }

            float steerLen = (float)System.Math.Sqrt((steerX * steerX) + (steerZ * steerZ));
            if (steerLen < 0.05f)
            {
                return 0f;
            }

            float radius = PlanarRadius(posX, posZ);
            if (radius < 0.001f)
            {
                return 0f;
            }

            float tx = -posZ / radius;
            float tz = posX / radius;
            float sx = steerX / steerLen;
            float sz = steerZ / steerLen;
            float align = (sx * tx) + (sz * tz);
            if (align < 0f)
            {
                align = -align;
            }

            if (align < 0.70f)
            {
                return 0f;
            }

            return TailwindMax * f * align;
        }

        public static bool EnemiesUnaffected()
        {
            return true;
        }

        private static float Clamp01(float value)
        {
            if (value < 0f)
            {
                return 0f;
            }

            if (value > 1f)
            {
                return 1f;
            }

            return value;
        }

        public static bool SelfCheck()
        {
            if (PlanarRadius(30f, 0f) < 29.999f || InsidePillar(6.4f, 0f, 0f) != true || InsidePillar(6.6f, 0f, 0f))
            {
                return false;
            }

            float bx;
            float bz;
            BoostCenter(0, out bx, out bz);
            if (PlanarRadius(bx, bz) < 17.999f || PlanarRadius(bx, bz) > 18.001f || !InsideBoost(bx, bz))
            {
                return false;
            }

            if (MaxSpeed(BaseMaxSpeed, 1f) < 20.799f || Thrust(BaseThrust, 1f) < 37.799f || BoostFactor(false, DecaySeconds) != 0f)
            {
                return false;
            }

            if (!EnabledForWorld(3) || EnabledForWorld(1) || EnabledForWorld(7) || !EnabledForWorld(10))
            {
                return false;
            }

            float ox;
            float oz;
            ClampOutOfPillar(0f, 0f, 0.55f, out ox, out oz);
            if (!InsidePillar(0f, 0f, 0.55f) || InsidePillar(ox, oz, 0.55f))
            {
                return false;
            }

            float sx;
            float sz;
            SafeSpawn(1f, 1f, 2.4f, out sx, out sz);
            if (!SpawnSafe(sx, sz, 2.4f))
            {
                return false;
            }

            float px;
            float pz;
            PlayerSpawn(out px, out pz);
            if (!SpawnSafe(px, pz, 0.55f) || InsideBoost(px, pz))
            {
                return false;
            }

            if (MaxSpeed(BaseMaxSpeed, 1f) < 20.79f || MaxSpeed(BaseMaxSpeed, 1f) > 20.81f)
            {
                return false;
            }

            if (Thrust(BaseThrust, 1f) < 37.79f || Thrust(BaseThrust, 1f) > 37.81f)
            {
                return false;
            }

            if (BoostFactor(true, 0f) != 1f || BoostFactor(false, 0.8f) != 0f)
            {
                return false;
            }

            float mid = BoostFactor(false, 0.4f);
            if (mid <= 0.2f || mid >= 0.8f)
            {
                return false;
            }

            BoostCenter(0, out bx, out bz);
            if (!InsideBoost(bx, bz) || InsideBoost(0f, 0f))
            {
                return false;
            }

            float wind = Tailwind(1f, 0f, 1f, 18f, 0f);
            if (wind < 3.9f || wind > 4.01f)
            {
                return false;
            }

            float radialWind = Tailwind(1f, 1f, 0f, 18f, 0f);
            return radialWind == 0f && EnemiesUnaffected();
        }
    }
}
