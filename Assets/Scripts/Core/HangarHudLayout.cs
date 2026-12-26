namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Screen anchors for the hangar ship-status panel and the wave strip.
    /// The HUD placement is <see cref="Hud"/> alone. Move that one rect.
    /// Unity-free so overlap can be tested without the editor.
    /// </summary>
    public static class HangarHudLayout
    {
        public const float PreviewMaxY = 0.468f;

        // HangarInner and the WEAPONS header are hangar-panel local anchors.
        // The header used to end at 0.732, about 3–4 px above the inner top
        // (0.728) at 1080 and 1440. Both the title and the rule under it stay
        // inside the inner wash at 1280x800, 1920x1080, 2560x1440, and 3440x1440.
        public const float HangarInnerMinX = 0.012f;
        public const float HangarInnerMinY = 0.136f;
        public const float LegacyPerkMinX = 0.02f;
        public const float LegacyPerkMinY = 0.092f;
        public const float LegacyPerkMaxY = 0.126f;
        public const float LegacyPerkSpan = 0.23f;
        public const float LegacyPerkStep = 0.245f;
        public const int LegacyPerkCount = 4;
        public const float HangarInnerMaxX = 0.988f;
        public const float HangarInnerMaxY = 0.734f;
        // Shop columns share GameUi.ShopGridTop. The gutter is 0.012 so the
        // bottom row (Ricochet, Shield Refill, the column plates) stays inside
        // this wash by at least ShopInnerMarginPx at every HUD-gate height.
        public const float ShopGridTop = 0.665f;
        public const float ShopCellHeight = 0.094f;
        public const float ShopCellGutter = 0.012f;
        public const float ShopInnerMarginPx = 4f;
        public const float ShopHullMinX = 0.02f;
        public const float ShopHullMaxX = 0.49f;
        public const float ShopWeaponsMinX = 0.51f;
        public const float ShopWeaponsMaxX = 0.735f;
        public const float ShopDefenseMinX = 0.755f;
        public const float ShopDefenseMaxX = 0.98f;
        public const float WeaponsGroupMinX = 0.51f;
        public const float WeaponsGroupMinY = 0.714f;
        public const float WeaponsGroupMaxX = 0.735f;
        public const float WeaponsGroupMaxY = 0.732f;
        public const float WeaponsRuleDrop = 0.008f;
        public const float PanelMinX = 0.014f;
        public const float PanelMinY = 0.080f;
        public const float PanelMaxX = 0.55f;
        public const float PanelMaxY = 0.888f;

        public static readonly ScreenBand Hud = new ScreenBand(0.562f, 0.480f, 0.986f, 0.596f);
        public static readonly ScreenBand Preview = new ScreenBand(0.562f, 0.080f, 0.986f, PreviewMaxY);
        public static readonly ScreenBand Doctrine = new ScreenBand(0.562f, 0.608f, 0.986f, 0.898f);
        public static readonly ScreenBand TopBar = new ScreenBand(0.012f, 0.905f, 0.988f, 0.995f);
        public static readonly ScreenBand Title = new ScreenBand(0.012f, 0.905f, 0.340f, 0.995f);
        public static readonly ScreenBand WorldRow = new ScreenBand(0.490f, 0.906f, 0.735f, 0.948f);
        public static readonly ScreenBand MedalRow = new ScreenBand(0.490f, 0.954f, 0.742f, 0.998f);
        // Top-right hangar chrome. Difficulty keeps the full top-bar height.
        // Settings sits on the upper half of the far-right slot; Unlocks sits
        // under it so SVÅRIGHET, UPPLÅSNINGAR, and INSTÄLLNINGAR never share pixels.
        public static readonly ScreenBand Difficulty = new ScreenBand(0.748f, 0.905f, 0.888f, 0.995f);
        public static readonly ScreenBand SettingsGear = new ScreenBand(0.900f, 0.951f, 0.988f, 0.995f);
        public static readonly ScreenBand MetaEntry = new ScreenBand(0.900f, 0.905f, 0.988f, 0.947f);
        public const float BadgeFont = 14f;
        public const float BadgeLines = 2f;
        public const float TextLineFactor = 1.2f;
        public const float TextSlopPx = 2f;
        public static readonly ScreenBand HangarPanel = new ScreenBand(0.014f, 0.080f, 0.55f, 0.888f);
        // Hangar-only Quit sits under the preview, right of the hangar hint,
        // and mirrors Credits on the left. Wave abort uses a different slot
        // and never shares the screen with this button.
        public static readonly ScreenBand HangarQuit = new ScreenBand(0.872f, 0.040f, 0.986f, 0.076f);
        public static readonly ScreenBand HangarCredits = new ScreenBand(0.014f, 0.040f, 0.128f, 0.076f);
        public static readonly ScreenBand HangarHint = new ScreenBand(0.14f, 0.008f, 0.86f, 0.064f);

        public const float StripMinX = 0.03f;
        public const float StripMinY = 0.14f;
        public const float StripMaxX = 0.68f;
        public const float StripMaxY = 0.62f;
        public const float CardMinX = 0.02f;
        public const float CardMinY = 0.816f;
        public const float CardMaxX = 0.98f;
        public const float CardMaxY = 0.946f;
        public const float TitleMinY = 0.66f;
        public const float TitleMaxY = 0.86f;
        public const float TitleMaxX = 0.70f;
        public const float NewRunMinX = 0.74f;
        public const float NewRunMinY = 0.48f;
        public const float NewRunMaxX = 0.97f;
        public const float NewRunMaxY = 0.64f;
        public const float BoonMinY = 0.801f;
        public const float BoonMaxY = 0.814f;

        public const string PoseClearDone = "c1";
        public const string PoseClearMid = "c2";
        public const string PoseRecordMedal = "c3medal";
        public const string PoseRecordPill = "c3pill";
        public const string PoseDailySv = "c4";
        public const string PoseMax = "c5";
        public const string PoseLives7 = "c5x";
        public const string PoseDanger = "c6";
        public const string PoseRepair = "c7repair";
        public const string PosePoor = "c7poor";
        public const string PoseFailed = "c8";

        public static bool Shows(GamePhase phase)
        {
            return phase == GamePhase.Hangar
                || phase == GamePhase.WaveClear
                || phase == GamePhase.CampaignClear
                || phase == GamePhase.Failed;
        }

        public static bool Separated(ScreenBand left, ScreenBand right)
        {
            return !left.Overlaps(right);
        }

        public static bool HudClearsNeighbours()
        {
            if (!Separated(Hud, Preview))
            {
                return false;
            }

            if (!Separated(Hud, Doctrine))
            {
                return false;
            }

            if (!Separated(Hud, TopBar))
            {
                return false;
            }

            if (!Separated(Hud, Title))
            {
                return false;
            }

            if (!Separated(Hud, WorldRow))
            {
                return false;
            }

            if (!Separated(Hud, MedalRow))
            {
                return false;
            }

            if (!Separated(Hud, HangarPanel))
            {
                return false;
            }

            if (!TopRightControlsClear())
            {
                return false;
            }

            if (!QuitClearsHangarChrome())
            {
                return false;
            }

            return true;
        }

        public static bool QuitClearsHangarChrome()
        {
            if (!Separated(HangarQuit, TopBar) || !Separated(HangarQuit, HangarPanel))
            {
                return false;
            }

            if (!Separated(HangarQuit, Preview) || !Separated(HangarQuit, Hud))
            {
                return false;
            }

            if (!Separated(HangarQuit, HangarHint) || !Separated(HangarQuit, HangarCredits))
            {
                return false;
            }

            if (!Separated(HangarQuit, Doctrine) || !Separated(HangarQuit, Difficulty))
            {
                return false;
            }

            if (!Separated(HangarQuit, SettingsGear) || !Separated(HangarQuit, MetaEntry))
            {
                return false;
            }

            return true;
        }

        public static bool TopRightControlsClear()
        {
            if (!Separated(Difficulty, SettingsGear) || !Separated(Difficulty, MetaEntry))
            {
                return false;
            }

            if (!Separated(SettingsGear, MetaEntry))
            {
                return false;
            }

            if (!Separated(MetaEntry, Doctrine) || !Separated(SettingsGear, Doctrine) || !Separated(Difficulty, Doctrine))
            {
                return false;
            }

            if (!Separated(MetaEntry, MedalRow) || !Separated(Difficulty, MedalRow) || !Separated(SettingsGear, MedalRow))
            {
                return false;
            }

            if (!Separated(MetaEntry, WorldRow) || !Separated(Difficulty, WorldRow))
            {
                return false;
            }

            if (!Separated(MetaEntry, Title) || !Separated(Difficulty, Title))
            {
                return false;
            }

            if (MetaEntry.MaxY >= SettingsGear.MinY)
            {
                return false;
            }

            return true;
        }

        public static ScreenBand Card()
        {
            return HangarPanel.Map(CardMinX, CardMinY, CardMaxX, CardMaxY);
        }

        public static ScreenBand Strip()
        {
            return Card().Map(StripMinX, StripMinY, StripMaxX, StripMaxY);
        }

        public static ScreenBand SummaryTitle()
        {
            return Card().Map(0.03f, TitleMinY, TitleMaxX, TitleMaxY);
        }

        public static ScreenBand NewRun()
        {
            return Card().Map(NewRunMinX, NewRunMinY, NewRunMaxX, NewRunMaxY);
        }

        public static ScreenBand BoonRow()
        {
            return HangarPanel.Map(0.03f, BoonMinY, 0.97f, BoonMaxY);
        }

        public static bool StripClearsCardMates()
        {
            ScreenBand strip = Strip();
            if (!Separated(strip, SummaryTitle()))
            {
                return false;
            }

            if (!Separated(strip, NewRun()))
            {
                return false;
            }

            if (!Separated(strip, BoonRow()))
            {
                return false;
            }

            if (!Separated(Card(), TopBar))
            {
                return false;
            }

            return true;
        }

        public static float PreviewHeightPx(float screenHeight)
        {
            return (PreviewMaxY - Preview.MinY) * screenHeight;
        }

        /// <summary>
        /// WEAPONS title and the rule under it are inside HangarInner.
        /// Overflow in screen pixels is zero at the HUD-gate resolutions.
        /// </summary>
        public static bool LegacyPerksClearInner()
        {
            for (int perk = 0; perk < LegacyPerkCount; perk++)
            {
                float minX = LegacyPerkMinX + (perk * LegacyPerkStep);
                float maxX = minX + LegacyPerkSpan;
                if (minX < HangarInnerMaxX && maxX > HangarInnerMinX && LegacyPerkMinY < HangarInnerMaxY && LegacyPerkMaxY > HangarInnerMinY)
                {
                    return false;
                }
            }

            return LegacyPerkMaxY + 0.004f <= HangarInnerMinY;
        }

        public static bool BadgeTextFits(float screenHeight)
        {
            float band = (MedalRow.MaxY - MedalRow.MinY) * screenHeight;
            float preferred = BadgeLines * BadgeFont * TextLineFactor;
            return preferred <= band + TextSlopPx;
        }

        public static float ShopRowStep
        {
            get { return ShopCellHeight + ShopCellGutter; }
        }

        /// <summary>
        /// Bottom of the five shop rows. Same formula as the column plates.
        /// </summary>
        public static float ShopGridBottom
        {
            get { return ShopGridTop - (4f * ShopRowStep) - ShopCellHeight; }
        }

        /// <summary>
        /// True when the child's top is above HangarInner. Y grows upward.
        /// </summary>
        public static bool ExtendsAboveInnerTop(float childMaxY)
        {
            return childMaxY > HangarInnerMaxY;
        }

        /// <summary>
        /// Hull, weapons, and defense plates plus Ricochet and Shield Refill
        /// sit inside HangarInner. Any child whose top clears the inner top
        /// fails, and every edge keeps ShopInnerMarginPx at the HUD heights.
        /// </summary>
        public static bool ShopColumnsInsideInner()
        {
            if (ExtendsAboveInnerTop(ShopGridTop))
            {
                return false;
            }

            float bottom = ShopGridBottom;
            if (bottom < HangarInnerMinY)
            {
                return false;
            }

            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            float[] heights = { 800f, 1080f, 1440f, 1440f };
            float[] minX = { ShopHullMinX, ShopWeaponsMinX, ShopDefenseMinX, ShopWeaponsMinX, ShopDefenseMinX };
            float[] maxX = { ShopHullMaxX, ShopWeaponsMaxX, ShopDefenseMaxX, ShopWeaponsMaxX, ShopDefenseMaxX };
            for (int res = 0; res < widths.Length; res++)
            {
                for (int child = 0; child < minX.Length; child++)
                {
                    if (!InsideInner(minX[child], bottom, maxX[child], ShopGridTop, widths[res], heights[res], ShopInnerMarginPx))
                    {
                        return false;
                    }
                }
            }

            return true;
        }

        public static bool WeaponsGroupInsideInner()
        {
            if (!Contains(HangarInnerMinX, HangarInnerMinY, HangarInnerMaxX, HangarInnerMaxY, WeaponsGroupMinX, WeaponsGroupMinY, WeaponsGroupMaxX, WeaponsGroupMaxY))
            {
                return false;
            }

            float ruleMinY = WeaponsGroupMinY - WeaponsRuleDrop;
            if (ruleMinY < HangarInnerMinY)
            {
                return false;
            }

            if (!Contains(HangarInnerMinX, HangarInnerMinY, HangarInnerMaxX, HangarInnerMaxY, WeaponsGroupMinX, ruleMinY, WeaponsGroupMaxX, WeaponsGroupMinY))
            {
                return false;
            }

            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            float[] heights = { 800f, 1080f, 1440f, 1440f };
            for (int i = 0; i < widths.Length; i++)
            {
                if (OverflowPx(widths[i], heights[i]) > 0f)
                {
                    return false;
                }
            }

            return true;
        }

        public static float OverflowPx(float screenWidth, float screenHeight)
        {
            float innerMinX;
            float innerMinY;
            float innerMaxX;
            float innerMaxY;
            float groupMinX;
            float groupMinY;
            float groupMaxX;
            float groupMaxY;
            float ruleMinX;
            float ruleMinY;
            float ruleMaxX;
            float ruleMaxY;
            PanelPx(HangarInnerMinX, HangarInnerMinY, HangarInnerMaxX, HangarInnerMaxY, screenWidth, screenHeight, out innerMinX, out innerMinY, out innerMaxX, out innerMaxY);
            PanelPx(WeaponsGroupMinX, WeaponsGroupMinY, WeaponsGroupMaxX, WeaponsGroupMaxY, screenWidth, screenHeight, out groupMinX, out groupMinY, out groupMaxX, out groupMaxY);
            PanelPx(WeaponsGroupMinX, WeaponsGroupMinY - WeaponsRuleDrop, WeaponsGroupMaxX, WeaponsGroupMinY, screenWidth, screenHeight, out ruleMinX, out ruleMinY, out ruleMaxX, out ruleMaxY);
            float over = Edge(groupMinX, innerMinX, false);
            over = Max(over, Edge(groupMinY, innerMinY, false));
            over = Max(over, Edge(groupMaxX, innerMaxX, true));
            over = Max(over, Edge(groupMaxY, innerMaxY, true));
            over = Max(over, Edge(ruleMinX, innerMinX, false));
            over = Max(over, Edge(ruleMinY, innerMinY, false));
            over = Max(over, Edge(ruleMaxX, innerMaxX, true));
            over = Max(over, Edge(ruleMaxY, innerMaxY, true));
            return over;
        }

        private static void PanelPx(float minX, float minY, float maxX, float maxY, float screenWidth, float screenHeight, out float outMinX, out float outMinY, out float outMaxX, out float outMaxY)
        {
            float width = PanelMaxX - PanelMinX;
            float height = PanelMaxY - PanelMinY;
            outMinX = (PanelMinX + (minX * width)) * screenWidth;
            outMinY = (PanelMinY + (minY * height)) * screenHeight;
            outMaxX = (PanelMinX + (maxX * width)) * screenWidth;
            outMaxY = (PanelMinY + (maxY * height)) * screenHeight;
        }

        private static float Edge(float child, float parent, bool high)
        {
            if (high)
            {
                return child - parent;
            }

            return parent - child;
        }

        private static float Max(float left, float right)
        {
            return left > right ? left : right;
        }

        private static bool InsideInner(float childMinX, float childMinY, float childMaxX, float childMaxY, float screenWidth, float screenHeight, float marginPx)
        {
            if (ExtendsAboveInnerTop(childMaxY))
            {
                return false;
            }

            float innerMinX;
            float innerMinY;
            float innerMaxX;
            float innerMaxY;
            float boxMinX;
            float boxMinY;
            float boxMaxX;
            float boxMaxY;
            PanelPx(HangarInnerMinX, HangarInnerMinY, HangarInnerMaxX, HangarInnerMaxY, screenWidth, screenHeight, out innerMinX, out innerMinY, out innerMaxX, out innerMaxY);
            PanelPx(childMinX, childMinY, childMaxX, childMaxY, screenWidth, screenHeight, out boxMinX, out boxMinY, out boxMaxX, out boxMaxY);
            if (boxMaxY > innerMaxY)
            {
                return false;
            }

            if (boxMinX < innerMinX + marginPx)
            {
                return false;
            }

            if (boxMaxX > innerMaxX - marginPx)
            {
                return false;
            }

            if (boxMinY < innerMinY + marginPx)
            {
                return false;
            }

            if (boxMaxY > innerMaxY - marginPx)
            {
                return false;
            }

            return true;
        }

        private static bool Contains(float outerMinX, float outerMinY, float outerMaxX, float outerMaxY, float innerMinX, float innerMinY, float innerMaxX, float innerMaxY)
        {
            return innerMinX >= outerMinX && innerMinY >= outerMinY && innerMaxX <= outerMaxX && innerMaxY <= outerMaxY;
        }
    }

    public struct ScreenBand
    {
        public readonly float MinX;
        public readonly float MinY;
        public readonly float MaxX;
        public readonly float MaxY;

        public ScreenBand(float minX, float minY, float maxX, float maxY)
        {
            MinX = minX;
            MinY = minY;
            MaxX = maxX;
            MaxY = maxY;
        }

        public bool Overlaps(ScreenBand other)
        {
            return MinX < other.MaxX && MaxX > other.MinX && MinY < other.MaxY && MaxY > other.MinY;
        }

        public ScreenBand Map(float minX, float minY, float maxX, float maxY)
        {
            float width = MaxX - MinX;
            float height = MaxY - MinY;
            return new ScreenBand(
                MinX + (minX * width),
                MinY + (minY * height),
                MinX + (maxX * width),
                MinY + (maxY * height));
        }
    }
}
