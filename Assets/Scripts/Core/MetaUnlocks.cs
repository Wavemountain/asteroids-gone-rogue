namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Sidegrade and cosmetic unlocks between runs. Bitmasks only: nothing here
    /// spends a point or raises a perk cap. Unity-free so tests can award,
    /// reject Easy weapon milestones, and pay the start-weapon debt.
    /// </summary>
    public static class MetaUnlocks
    {
        public const int PaintCrimson = 1 << 0;
        public const int PaintViolet = 1 << 1;
        public const int PaintVerdant = 1 << 2;
        public const int PaintChrome = 1 << 3;
        public const int TrailMagenta = 1 << 4;
        public const int TrailWhiteIon = 1 << 5;
        public const int WeaponSpread = 1 << 6;
        public const int WeaponTwin = 1 << 7;
        public const int ShipDart = 1 << 8;
        public const int ShipAnvil = 1 << 9;

        public const int MileWave5 = 1 << 0;
        public const int MileWave10 = 1 << 1;
        public const int MileWave15 = 1 << 2;
        public const int MileWave20 = 1 << 3;
        public const int MileWave35 = 1 << 4;

        public const int Easy = 0;
        public const int Normal = 1;
        public const int Hard = 2;

        /// <summary>Matches <see cref="FireMode"/> ordinals. Bolt is free.</summary>
        public const int BoltMode = 0;

        public const int SpreadMode = 1;
        public const int TwinMode = 3;

        public const int SpreadDebt = 110;
        public const int TwinDebt = 330;
        public const int HardClearWave = 35;

        /// <summary>Same bits as <see cref="AchievementId"/>. Read, never written here.</summary>
        public const int AchHardClear = 4;

        public const int AchExtraLife = 8;
        public const int AchTwinSeek = 256;
        public const int AchDeepOrbit = 512;
        public const int AchFarDrift = 1024;

        public const int NameCount = 10;

        public static bool Has(int mask, int bit)
        {
            return bit != 0 && (mask & bit) == bit;
        }

        public static int DebtFor(int fireMode)
        {
            if (fireMode == SpreadMode)
            {
                return SpreadDebt;
            }

            if (fireMode == TwinMode)
            {
                return TwinDebt;
            }

            return 0;
        }

        public static int ResolvedStart(int selected, int unlockMask)
        {
            if (selected == SpreadMode && Has(unlockMask, WeaponSpread))
            {
                return SpreadMode;
            }

            if (selected == TwinMode && Has(unlockMask, WeaponTwin))
            {
                return TwinMode;
            }

            return BoltMode;
        }

        /// <summary>
        /// Wave-clear credits pay the debt first. The debt is a fixed shop price
        /// with no Legacy discount and no world-percent scaling. Surplus is what
        /// the wallet receives.
        /// </summary>
        public static int PayDebt(ref int debt, int income)
        {
            if (debt < 0)
            {
                debt = 0;
            }

            if (income < 0)
            {
                income = 0;
            }

            if (debt == 0 || income == 0)
            {
                return income;
            }

            if (income < debt)
            {
                debt -= income;
                return 0;
            }

            int surplus = income - debt;
            debt = 0;
            return surplus;
        }

        public static int Rank(int unlockMask, int bossMask)
        {
            if (Has(unlockMask, PaintChrome))
            {
                return 3;
            }

            int bosses = 0;
            for (int world = 1; world <= 7; world++)
            {
                if ((bossMask & (1 << world)) != 0)
                {
                    bosses += 1;
                }
            }

            if (bosses >= 3)
            {
                return 2;
            }

            if (bosses >= 1 || unlockMask != 0)
            {
                return 1;
            }

            return 0;
        }

        public static void NameAt(int index, out int bit, out string key, out string english)
        {
            switch (index)
            {
                case 0:
                    bit = PaintCrimson;
                    key = "meta.paint.crimson";
                    english = "Crimson";
                    return;
                case 1:
                    bit = PaintViolet;
                    key = "meta.paint.violet";
                    english = "Violet";
                    return;
                case 2:
                    bit = PaintVerdant;
                    key = "meta.paint.verdant";
                    english = "Verdant";
                    return;
                case 3:
                    bit = PaintChrome;
                    key = "meta.paint.chrome";
                    english = "Chrome";
                    return;
                case 4:
                    bit = TrailMagenta;
                    key = "meta.trail.magenta";
                    english = "Magenta";
                    return;
                case 5:
                    bit = TrailWhiteIon;
                    key = "meta.trail.white";
                    english = "White Ion";
                    return;
                case 6:
                    bit = WeaponSpread;
                    key = "meta.weapon.spread";
                    english = "Spread";
                    return;
                case 7:
                    bit = WeaponTwin;
                    key = "meta.weapon.twin";
                    english = "Twin Guns";
                    return;
                case 8:
                    bit = ShipDart;
                    key = "meta.ship.dart";
                    english = "Dart";
                    return;
                default:
                    bit = ShipAnvil;
                    key = "meta.ship.anvil";
                    english = "Anvil";
                    return;
            }
        }

        /// <summary>
        /// Awards milestone, boss, and achievement bits. Returns the unlock bits
        /// that flipped on this call. <paramref name="earns"/> is false for a
        /// daily, an assist, or a mutator run: those change nothing.
        /// Weapon bits require Normal or Hard. Chrome is Hard Clear (wave 35).
        /// </summary>
        public static int ApplyWave(
            ref int unlock,
            ref int bosses,
            ref int milestones,
            ref int mirror,
            int achievements,
            int clearedWave,
            int difficulty,
            bool bossWave,
            int layoutWorld,
            bool earns)
        {
            if (achievements < 0)
            {
                achievements = 0;
            }

            mirror = achievements;
            if (!earns)
            {
                return 0;
            }

            int before = unlock;
            if (clearedWave >= 5)
            {
                milestones |= MileWave5;
                unlock |= PaintCrimson;
            }

            if (clearedWave >= 10 && difficulty != Easy)
            {
                milestones |= MileWave10;
                unlock |= WeaponSpread;
            }

            if (clearedWave >= 15)
            {
                milestones |= MileWave15;
            }

            if (clearedWave >= 20 && difficulty != Easy)
            {
                milestones |= MileWave20;
                unlock |= WeaponTwin;
            }

            if (clearedWave >= HardClearWave)
            {
                milestones |= MileWave35;
            }

            if (bossWave && layoutWorld >= 1 && layoutWorld <= 7)
            {
                bosses |= 1 << layoutWorld;
                if (layoutWorld == 2)
                {
                    unlock |= PaintViolet | TrailMagenta;
                }

                if (layoutWorld == 3)
                {
                    unlock |= ShipDart;
                }

                if (layoutWorld == 5)
                {
                    unlock |= ShipAnvil;
                }
            }

            if ((achievements & AchDeepOrbit) != 0)
            {
                unlock |= PaintViolet | TrailMagenta;
            }

            if ((achievements & AchTwinSeek) != 0)
            {
                unlock |= WeaponTwin;
            }

            if ((achievements & AchFarDrift) != 0 || (achievements & AchExtraLife) != 0)
            {
                unlock |= PaintVerdant;
            }

            if ((achievements & AchHardClear) != 0 || (difficulty == Hard && clearedWave >= HardClearWave))
            {
                unlock |= PaintChrome | TrailWhiteIon;
            }

            return unlock & ~before;
        }

        public static bool PaintUnlocked(int unlockMask, int paintId)
        {
            if (paintId == ShopSinkCatalog.PaintCrimson)
            {
                return Has(unlockMask, PaintCrimson);
            }

            if (paintId == ShopSinkCatalog.PaintViolet)
            {
                return Has(unlockMask, PaintViolet);
            }

            if (paintId == ShopSinkCatalog.PaintVerdant)
            {
                return Has(unlockMask, PaintVerdant);
            }

            if (paintId == ShopSinkCatalog.PaintChrome)
            {
                return Has(unlockMask, PaintChrome);
            }

            return false;
        }

        public static bool TrailUnlocked(int unlockMask, int trailId)
        {
            if (trailId == ShopSinkCatalog.TrailMagenta)
            {
                return Has(unlockMask, TrailMagenta);
            }

            if (trailId == ShopSinkCatalog.TrailWhiteIon)
            {
                return Has(unlockMask, TrailWhiteIon);
            }

            return false;
        }

        public static int ResolvedPaint(int selected, int unlockMask, int sinkPaint)
        {
            if (selected >= 0 && PaintUnlocked(unlockMask, selected))
            {
                return selected;
            }

            return sinkPaint;
        }

        public static int ResolvedTrail(int selected, int unlockMask, int sinkTrail)
        {
            if (selected >= 0 && TrailUnlocked(unlockMask, selected))
            {
                return selected;
            }

            return sinkTrail;
        }

        public static bool SelfCheck()
        {
            if (SpreadDebt != 110 || TwinDebt != 330 || DebtFor(BoltMode) != 0)
            {
                return false;
            }

            int unlock = 0;
            int bosses = 0;
            int miles = 0;
            int mirror = 0;
            int easyWave10 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 10, Easy, true, 2, true);
            if (Has(easyWave10, WeaponSpread) || Has(unlock, WeaponSpread) || !Has(unlock, PaintCrimson))
            {
                return false;
            }

            if (!Has(unlock, PaintViolet) || !Has(unlock, TrailMagenta))
            {
                return false;
            }

            int beforeTwin = unlock;
            int easy20 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 20, Easy, true, 4, true);
            if (Has(easy20, WeaponTwin) || Has(unlock, WeaponTwin) || (unlock & ~beforeTwin & WeaponTwin) != 0)
            {
                return false;
            }

            unlock = 0;
            bosses = 0;
            miles = 0;
            int normal10 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 10, Normal, false, 2, true);
            if (!Has(normal10, WeaponSpread) || Has(normal10, WeaponTwin))
            {
                return false;
            }

            int hard10 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 10, Hard, false, 2, true);
            if (hard10 != 0 || !Has(unlock, WeaponSpread))
            {
                return false;
            }

            int normal20 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 20, Normal, false, 4, true);
            if (!Has(normal20, WeaponTwin))
            {
                return false;
            }

            int hard35 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, HardClearWave, Hard, true, 7, true);
            if (!Has(hard35, PaintChrome) || !Has(hard35, TrailWhiteIon))
            {
                return false;
            }

            unlock = 0;
            bosses = 0;
            miles = 0;
            int normal35 = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, HardClearWave, Normal, true, 7, true);
            if (Has(normal35, PaintChrome) || Has(unlock, PaintChrome) || !Has(miles, MileWave35))
            {
                return false;
            }

            unlock = 0;
            bosses = 0;
            int dart = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 15, Easy, true, 3, true);
            if (!Has(dart, ShipDart) || (bosses & (1 << 3)) == 0 || Has(dart, ShipAnvil))
            {
                return false;
            }

            int anvil = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, 0, 25, Easy, true, 5, true);
            if (!Has(anvil, ShipAnvil) || (bosses & (1 << 5)) == 0)
            {
                return false;
            }

            unlock = 0;
            int seek = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, AchTwinSeek, 1, Easy, false, 1, true);
            if (!Has(seek, WeaponTwin))
            {
                return false;
            }

            int frozen = unlock;
            int denied = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, AchHardClear, HardClearWave, Hard, true, 7, false);
            if (denied != 0 || unlock != frozen || !Has(unlock, WeaponTwin))
            {
                return false;
            }

            int again = ApplyWave(ref unlock, ref bosses, ref miles, ref mirror, AchTwinSeek, 1, Easy, false, 1, true);
            if (again != 0)
            {
                return false;
            }

            int debt = SpreadDebt;
            int wallet = PayDebt(ref debt, 80);
            if (debt != 30 || wallet != 0)
            {
                return false;
            }

            wallet = PayDebt(ref debt, 50);
            if (debt != 0 || wallet != 20)
            {
                return false;
            }

            if (ResolvedStart(SpreadMode, 0) != BoltMode)
            {
                return false;
            }

            if (ResolvedStart(SpreadMode, WeaponSpread) != SpreadMode)
            {
                return false;
            }

            if (ResolvedPaint(ShopSinkCatalog.PaintCrimson, 0, -1) != -1)
            {
                return false;
            }

            if (ResolvedPaint(ShopSinkCatalog.PaintCrimson, PaintCrimson, 0) != ShopSinkCatalog.PaintCrimson)
            {
                return false;
            }

            return Rank(PaintChrome, 0) == 3 && Rank(0, 0) == 0;
        }
    }
}
