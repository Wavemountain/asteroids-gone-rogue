namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Telegraph readability. Lead times stay on the combat rules.
    /// This file only shapes brightness, thickness, blink, and contrast.
    /// Unity-free.
    /// </summary>
    public static class TelegraphLook
    {
        public const float LaserBrightStart = 0.40f;
        public const float LaserBrightEnd = 1.00f;
        public const float LaserWidth = 0.35f;
        public const float LaserWidthEnd = 0.45f;
        public const float LaserWidenFrom = 0.70f;
        public const float MinVisibleSeconds = 0.25f;
        public const int RenderQueue = 3200;
        public const int VentBlinkCount = 3;
        public const float FuelPulse = 0.08f;
        public const float FuelChainPulseHz = 14f;
        public const float FuelIdlePulseHz = 4.2f;
        public const int FuelTickCount = 4;
        public const float OutlinePad = 0.04f;
        public const float BoltLeadSeconds = 0.25f;
        public const float BruteLeadSeconds = 0.45f;
        public const int AimedLeadMs = 400;
        public const int AimedLeadLayout6Ms = 500;
        public const int RadialLeadMs = 800;
        public const int RadialLeadLayout6Ms = 1000;
        public const int RadialPhase3LeadMs = 600;
        public const float VentLeadSeconds = 1.2f;
        public const float VentLeadEasySeconds = 1.5f;
        public const float FuelChainSeconds = 0.20f;
        public const float SpawnLeadSeconds = 0.6f;

        public static float LaserBrightness(float u)
        {
            float t = Clamp01(u);
            return LaserBrightStart + ((LaserBrightEnd - LaserBrightStart) * t);
        }

        public static float LaserThickness(float u)
        {
            float t = Clamp01(u);
            if (t < LaserWidenFrom)
            {
                return LaserWidth;
            }

            float w = (t - LaserWidenFrom) / (1f - LaserWidenFrom);
            return LaserWidth + ((LaserWidthEnd - LaserWidth) * w);
        }

        public static float RiseAlpha(float u, bool reduce)
        {
            float t = Clamp01(u);
            if (reduce)
            {
                return 0.45f + (0.40f * t);
            }

            return 0.40f + (0.55f * t);
        }

        public static float VentBrightness(float u, bool reduce)
        {
            float t = Clamp01(u);
            if (reduce)
            {
                return 0.35f + (0.45f * t);
            }

            float cycle = t * VentBlinkCount;
            int step = (int)cycle;
            if (step >= VentBlinkCount)
            {
                step = VentBlinkCount - 1;
            }

            float local = cycle - step;
            if (local < 0.5f)
            {
                return 0.85f;
            }

            return 0.28f;
        }

        public static float FuelPulseScale(float time, bool chained, bool reduce)
        {
            if (reduce)
            {
                return 1f;
            }

            float hz = chained ? FuelChainPulseHz : FuelIdlePulseHz;
            float sine = (float)System.Math.Sin(time * hz);
            return 1f + (FuelPulse * sine);
        }

        public static bool LeadTimesUnchanged()
        {
            float bolt = BoltLeadSeconds;
            float brute = BruteLeadSeconds;
            int aimed = AimedLeadMs;
            int aimed6 = AimedLeadLayout6Ms;
            int radial = RadialLeadMs;
            int radial6 = RadialLeadLayout6Ms;
            int phase3 = RadialPhase3LeadMs;
            float vent = VentLeadSeconds;
            float ventEasy = VentLeadEasySeconds;
            float chain = FuelChainSeconds;
            float spawn = SpawnLeadSeconds;
            float visible = MinVisibleSeconds;
            if (bolt < 0.249f || bolt > 0.251f)
            {
                return false;
            }

            if (brute < 0.449f || brute > 0.451f)
            {
                return false;
            }

            if (aimed != 400 || aimed6 != 500)
            {
                return false;
            }

            if (radial != 800 || radial6 != 1000 || phase3 != 600)
            {
                return false;
            }

            if (vent < 1.199f || vent > 1.201f)
            {
                return false;
            }

            if (ventEasy < 1.499f || ventEasy > 1.501f)
            {
                return false;
            }

            if (chain < 0.199f || chain > 0.201f)
            {
                return false;
            }

            if (spawn < 0.599f || spawn > 0.601f)
            {
                return false;
            }

            return visible <= bolt;
        }

        public static bool SelfCheck()
        {
            if (LaserBrightness(0f) < 0.399f || LaserBrightness(0f) > 0.401f)
            {
                return false;
            }

            if (LaserBrightness(1f) < 0.999f || LaserThickness(0.69f) != LaserWidth)
            {
                return false;
            }

            if (LaserThickness(1f) < 0.449f || LaserThickness(1f) > 0.451f)
            {
                return false;
            }

            if (VentBrightness(0.1f, true) >= VentBrightness(0.9f, true))
            {
                return false;
            }

            if (FuelPulseScale(0.2f, true, true) != 1f)
            {
                return false;
            }

            int ticks = FuelTickCount;
            int queue = RenderQueue;
            if (ticks != 4 || queue <= 3000 || queue >= 4000)
            {
                return false;
            }

            return LeadTimesUnchanged();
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
    }
}
