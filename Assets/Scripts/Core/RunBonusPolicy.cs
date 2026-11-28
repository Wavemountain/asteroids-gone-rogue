namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Which run-start perks a seed receives. A positive daily seed is a daily
    /// run: legacy credits, hull, the first-shop discount, the legacy starting
    /// shield, and the sink start-shield stay off. A normal run keeps them.
    /// </summary>
    public static class RunBonusPolicy
    {
        public static bool AppliesLegacy(int dailySeed)
        {
            return dailySeed <= 0;
        }

        public static bool AppliesSinkShield(int dailySeed)
        {
            return dailySeed <= 0;
        }

        /// <summary>Daily runs start on Bolt and take no start-weapon debt.</summary>
        public static bool AppliesStartWeapon(int dailySeed)
        {
            return dailySeed <= 0;
        }

        /// <summary>
        /// Daily, assist, and mutator runs do not earn milestones or boss bits.
        /// Cosmetics already owned still apply.
        /// </summary>
        public static bool EarnsUnlocks(int dailySeed, bool assistUsed, int mutatorMask)
        {
            return dailySeed <= 0 && !assistUsed && mutatorMask == 0;
        }

        /// <summary>Paint, trails, and the chosen hull look stay on, including a daily run.</summary>
        public static bool AppliesShipLook(int dailySeed)
        {
            if (dailySeed > 0)
            {
                return true;
            }

            return true;
        }
    }
}
