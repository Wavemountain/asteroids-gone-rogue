namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Combat HUD column. Width is capped in pixels so 1280..3440 leave the
    /// arena readable. Menu plates stay on <c>UiTheme.SurfaceAlpha</c>.
    /// </summary>
    public static class PlayHudLayout
    {
        public const float PlayHudAlpha = 0.40f;
        public const float MaxWidthPx = 420f;
        public const float Left = 0.012f;
        public const float NarrowCap = 0.28f;
        public const float TextInset = 0.012f;
        public const float TextTail = 0.008f;

        public const float StatusMinY = 0.705f;
        public const float StatusMaxY = 0.888f;
        // Health sits just above the bottom hint row. The rack is tall enough
        // that the HEALTH, SHIELD, and HULL labels do not meet.
        public const float HealthMinY = 0.050f;
        // Taller than the old 0.082 rack so HÄLSA / SKÖLD / SKROV labels
        // have a gap. Boss keeps its 0.040 height and stays above the rack.
        public const float HealthMaxY = 0.168f;
        public const float BossMinY = 0.176f;
        public const float BossMaxY = 0.216f;
        // Inside the BossHp row. The name band stays above the track
        // (CreateBarRow track top is RackBarTop - 0.04) by a fixed gap, so
        // the title cannot cover the bar or the phase ticks on that track.
        public const float BossNameMinY = 0.54f;
        // Name keeps the left band. Count starts after a gap so 4-digit HP
        // such as 1200 / 2430 stays on one line at the 1920 HUD bar width.
        public const float BossNameMaxX = 0.56f;
        public const float BossCountMinX = 0.58f;
        public const float BossLabelMaxY = 0.96f;
        // Fractions of the health rack. Title is HEALTH. The two bar rows
        // are SHIELD then HULL. Label glyphs stay off the neighbouring row.
        public const float RackTitleMinY = 0.80f;
        public const float RackTitleMaxY = 0.98f;
        public const float RackShieldMinY = 0.46f;
        public const float RackShieldMaxY = 0.74f;
        public const float RackHullMinY = 0.04f;
        public const float RackHullMaxY = 0.40f;
        // Inside a bar row: label owns the top, the track stays under it.
        public const float RackBarLabelMin = 0.46f;
        public const float RackBarTop = 0.40f;
        // Tools panel and doctrine badge are the 62ee6bf rects.
        public const float UtilityMinX = 0.74f;
        public const float UtilityMinY = 0.085f;
        public const float UtilityMaxX = 0.985f;
        public const float UtilityMaxY = 0.205f;
        public const float DoctrineMinX = 0.74f;
        public const float DoctrineMinY = 0.21f;
        public const float DoctrineMaxX = 0.985f;
        public const float DoctrineMaxY = 0.255f;
        // Combat hint is its own bottom row, left of the abort slot.
        // 0.034 leaves 0.016 under HealthMinY: 12.8 px at 800, 17.3 at 1080, 23.0 at 1440.
        // Hangar footer is GameUi.HangarHintMinY–HangarHintMaxY, under the ship preview.
        public const float PlayHintMinX = 0.04f;
        public const float PlayHintMinY = 0.006f;
        public const float PlayHintMaxX = 0.72f;
        public const float PlayHintMaxY = 0.034f;
        // Abort/Hangar ghost is the 62ee6bf slot: under the tools panel, right of the hint.
        public const float AbortMinX = 0.74f;
        public const float AbortMinY = 0.012f;
        public const float AbortMaxX = 0.985f;
        public const float AbortMaxY = 0.072f;
        // Hud is the amber score. HudCaption is the wave line under it.
        // 0.012 of height is 9.6 px at 800, 13.0 px at 1080, 17.3 px at 1440.
        public const float CaptionMinY = 0.946f;
        public const float CaptionMaxY = 0.964f;
        public const float ScoreMinY = 0.970f;
        public const float ScoreMaxY = 0.998f;
        // In-play world / elite / medal flash. Left HUD column under WorldWave
        // (WorldWave bottom is CaptionMinY - 0.008 - 0.032 = 0.906). Right stays
        // left of HangarHudLayout.MedalRow.MinX (0.490) so 16:9 and 21:9 keep
        // the banner off the arena and the medal ticker.
        public const float WorldFlashMinX = Left;
        public const float WorldFlashMaxX = 0.28f;
        public const float WorldFlashMinY = 0.720f;
        public const float WorldFlashMaxY = 0.892f;
        public const float WorldWaveGap = 0.008f;
        public const float WorldWaveHeight = 0.032f;
        public const float MedalRowMinX = 0.490f;
        // Centred death-cause line. Under the ship, above the lower HUD
        // (doctrine 0.255, tutorial banner 0.30) and below wave-clear 0.64.
        // Wide enough for fail.killed and fail.last_hits at 28 px.
        public const float DeathCauseMinX = 0.08f;
        public const float DeathCauseMaxX = 0.92f;
        public const float DeathCauseMinY = 0.318f;
        public const float DeathCauseMaxY = 0.410f;
        public const int DeathCauseFont = 28;
        public const float DeathCauseSeconds = 2.5f;
        public const float DeathCauseLines = 2f;
        public const float TutorialBannerMinX = 0.16f;
        public const float TutorialBannerMinY = 0.18f;
        public const float TutorialBannerMaxX = 0.62f;
        public const float TutorialBannerMaxY = 0.30f;
        public const float WaveClearScoreMinY = 0.64f;

        // First-run play prompt card (Pause with …). The old 0.02–0.14 plate
        // sat on the health rack. This band stays above the boss bar and the
        // tutorial banner, and below the in-play world flash.
        public const float PauseHintMinX = 0.28f;
        public const float PauseHintMinY = 0.418f;
        public const float PauseHintMaxX = 0.72f;
        public const float PauseHintMaxY = 0.538f;

        public static float ColumnMaxX(float screenWidth)
        {
            float width = screenWidth;
            if (width < 1f)
            {
                width = 1920f;
            }

            float span = MaxWidthPx / width;
            if (span > NarrowCap)
            {
                span = NarrowCap;
            }

            float maxX = Left + span;
            if (maxX > 0.96f)
            {
                maxX = 0.96f;
            }

            return maxX;
        }

        public static float TextMaxX(float screenWidth)
        {
            float maxX = ColumnMaxX(screenWidth) - TextTail;
            float minText = Left + TextInset;
            if (maxX < minText)
            {
                return minText;
            }

            return maxX;
        }

        public static void AbortRect(float screenWidth, float screenHeight, out float minX, out float minY, out float maxX, out float maxY)
        {
            // Normalised anchors, so 1280x800 and 3440x1440 share this slot.
            minX = AbortMinX;
            minY = AbortMinY;
            maxX = AbortMaxX;
            maxY = AbortMaxY;
        }

        public static int ScoreSize(float screenHeight, int designSize)
        {
            float band = (ScoreMaxY - ScoreMinY) * screenHeight;
            float room = band + HangarHudLayout.TextSlopPx;
            int size = (int)(room / HangarHudLayout.TextLineFactor);
            if (size > designSize)
            {
                size = designSize;
            }

            if (size < 18)
            {
                size = 18;
            }

            return size;
        }

        public static bool ScoreGlyphFits(float screenHeight, int designSize)
        {
            int size = ScoreSize(screenHeight, designSize);
            float band = (ScoreMaxY - ScoreMinY) * screenHeight;
            float preferred = size * HangarHudLayout.TextLineFactor;
            return preferred <= band + HangarHudLayout.TextSlopPx;
        }

        public static bool SelfCheck()
        {
            if (!ScoreGlyphFits(800f, 28) || !ScoreGlyphFits(1080f, 28) || !ScoreGlyphFits(1440f, 28))
            {
                return false;
            }

            if (!Stacked(PlayHintMaxY, HealthMinY) || !Stacked(PlayHintMaxY, DoctrineMinY))
            {
                return false;
            }

            if (!Stacked(AbortMaxY, UtilityMinY) || !Stacked(UtilityMaxY, DoctrineMinY) || !Stacked(HealthMaxY, BossMinY))
            {
                return false;
            }

            if (!ScoreClearsCaption())
            {
                return false;
            }

            if (!WorldFlashClearsHud())
            {
                return false;
            }

            if (!DeathCauseGlyphFits(800f) || !DeathCauseGlyphFits(1080f) || !DeathCauseGlyphFits(1440f))
            {
                return false;
            }

            if (!DeathCauseClearsHud())
            {
                return false;
            }

            if (!PauseHintClearsHud())
            {
                return false;
            }

            if (!StatusLabelsClear())
            {
                return false;
            }

            if (!BossNameClearsTrack())
            {
                return false;
            }

            if (!BossCountFitsBar())
            {
                return false;
            }

            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            float[] heights = { 800f, 1080f, 1440f };
            for (int widthIndex = 0; widthIndex < widths.Length; widthIndex++)
            {
                for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
                {
                    if (!RowClear(widths[widthIndex], heights[heightIndex]))
                    {
                        return false;
                    }
                }
            }

            return true;
        }

        private static bool RowClear(float screenWidth, float screenHeight)
        {
            float hintMinX = PlayHintMinX;
            float hintMinY = PlayHintMinY;
            float hintMaxX = PlayHintMaxX;
            float hintMaxY = PlayHintMaxY;
            float abortMinX;
            float abortMinY;
            float abortMaxX;
            float abortMaxY;
            AbortRect(screenWidth, screenHeight, out abortMinX, out abortMinY, out abortMaxX, out abortMaxY);
            float barMin;
            float barMax;
            BarX(screenWidth, out barMin, out barMax);
            if (Overlaps(hintMinX, hintMinY, hintMaxX, hintMaxY, barMin, HealthMinY, barMax, HealthMaxY))
            {
                return false;
            }

            if (Overlaps(hintMinX, hintMinY, hintMaxX, hintMaxY, barMin, BossMinY, barMax, BossMaxY))
            {
                return false;
            }

            if (Overlaps(hintMinX, hintMinY, hintMaxX, hintMaxY, UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY))
            {
                return false;
            }

            if (Overlaps(hintMinX, hintMinY, hintMaxX, hintMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            if (Overlaps(hintMinX, hintMinY, hintMaxX, hintMaxY, abortMinX, abortMinY, abortMaxX, abortMaxY))
            {
                return false;
            }

            if (Overlaps(abortMinX, abortMinY, abortMaxX, abortMaxY, UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY))
            {
                return false;
            }

            if (Overlaps(abortMinX, abortMinY, abortMaxX, abortMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            if (Overlaps(abortMinX, abortMinY, abortMaxX, abortMaxY, barMin, HealthMinY, barMax, HealthMaxY))
            {
                return false;
            }

            if (Overlaps(barMin, HealthMinY, barMax, HealthMaxY, barMin, BossMinY, barMax, BossMaxY))
            {
                return false;
            }

            if (Overlaps(UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            return true;
        }

        public static bool BossNameClearsTrack()
        {
            float trackTop = RackBarTop - 0.04f;
            if (!(BossNameMinY > trackTop) || !(BossNameMaxX < BossCountMinX))
            {
                return false;
            }

            float labelMax = BossLabelMaxY;
            if (!(labelMax < 1f) || !(labelMax > BossNameMinY))
            {
                return false;
            }

            // Boss row is y 0.06..0.94 of the 0.040-tall panel. The gap must
            // stay at least 4 px at the heights the rest of the HUD checks.
            float row = 0.94f - 0.06f;
            float panel = BossMaxY - BossMinY;
            float[] heights = { 800f, 1080f, 1440f };
            for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
            {
                float gap = (BossNameMinY - trackTop) * row * panel * heights[heightIndex];
                if (gap < 4f)
                {
                    return false;
                }
            }

            return true;
        }

        public static bool BossCountFitsBar()
        {
            float countMin = BossCountMinX;
            float nameMax = BossNameMaxX;
            // 1920 bar is BarMaxPx 280. Inner row is 0.92 of that. Four-digit
            // HP "9999 / 9999" at HudLabel 14 needs about 93 px on the digit face.
            float row = 280f * 0.92f;
            float countWidth = (1f - countMin) * row;
            float nameWidth = nameMax * row;
            return countMin > nameMax && countMin < 1f && countWidth >= 100f && nameWidth >= 140f;
        }

        private static bool StatusLabelsClear()
        {
            if (!Stacked(RackHullMaxY, RackShieldMinY) || !Stacked(RackShieldMaxY, RackTitleMinY))
            {
                return false;
            }

            if (!Stacked(RackBarTop, RackBarLabelMin))
            {
                return false;
            }

            float shieldSpan = RackShieldMaxY - RackShieldMinY;
            float shieldLabelBottom = RackShieldMinY + (RackBarLabelMin * shieldSpan);
            float hullLabelTop = RackHullMaxY;
            if (!Stacked(hullLabelTop, shieldLabelBottom))
            {
                return false;
            }

            float rack = HealthMaxY - HealthMinY;
            float[] heights = { 800f, 1080f, 1440f };
            for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
            {
                float px = rack * heights[heightIndex];
                float titleGap = (RackTitleMinY - RackShieldMaxY) * px;
                float rowGap = (shieldLabelBottom - hullLabelTop) * px;
                if (titleGap < 4f || rowGap < 4f)
                {
                    return false;
                }
            }

            return true;
        }

        private static bool ScoreClearsCaption()
        {
            if (!Stacked(CaptionMinY, CaptionMaxY) || !Stacked(CaptionMaxY, ScoreMinY) || !Stacked(ScoreMinY, ScoreMaxY))
            {
                return false;
            }

            float[] heights = { 800f, 1080f, 1440f };
            for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
            {
                float gap = (ScoreMinY - CaptionMaxY) * heights[heightIndex];
                if (gap < 4f)
                {
                    return false;
                }
            }

            return true;
        }

        public static float WorldWaveBottomY()
        {
            return CaptionMinY - WorldWaveGap - WorldWaveHeight;
        }

        public static bool WorldFlashClearsHud()
        {
            if (!InsideUnit(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY))
            {
                return false;
            }

            float worldWaveBottom = WorldWaveBottomY();
            if (!Stacked(WorldFlashMaxY, worldWaveBottom) || !GapAtLeast(worldWaveBottom, WorldFlashMaxY, 0.014f))
            {
                return false;
            }

            if (!Stacked(WorldFlashMaxX, MedalRowMinX) || !Stacked(WorldFlashMaxX, HangarHudLayout.MedalRow.MinX))
            {
                return false;
            }

            if (!Stacked(HangarHudLayout.MedalRow.MaxX, HangarHudLayout.RightColumnMinX))
            {
                return false;
            }

            if (!Stacked(WorldFlashMaxY, HangarHudLayout.MedalRow.MinY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, Left, CaptionMinY, NarrowCap, CaptionMaxY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, Left, ScoreMinY, NarrowCap, ScoreMaxY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, PlayHintMinX, PlayHintMinY, PlayHintMaxX, PlayHintMaxY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, AbortMinX, AbortMinY, AbortMaxX, AbortMaxY))
            {
                return false;
            }

            // StatusMinY/StatusMaxY are unused leftovers and share this Y span.
            // Live combat bands are the ones placed by GameUi.
            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            for (int widthIndex = 0; widthIndex < widths.Length; widthIndex++)
            {
                float barMin;
                float barMax;
                BarX(widths[widthIndex], out barMin, out barMax);
                if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, barMin, HealthMinY, barMax, HealthMaxY))
                {
                    return false;
                }

                if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, barMin, BossMinY, barMax, BossMaxY))
                {
                    return false;
                }

                float column = ColumnMaxX(widths[widthIndex]);
                if (Overlaps(WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY, Left, HealthMinY, column, HealthMaxY))
                {
                    return false;
                }
            }

            return true;
        }

        public static bool DeathCauseGlyphFits(float screenHeight)
        {
            float band = (DeathCauseMaxY - DeathCauseMinY) * screenHeight;
            float preferred = DeathCauseLines * DeathCauseFont * HangarHudLayout.TextLineFactor;
            return preferred <= band + HangarHudLayout.TextSlopPx;
        }

        public static bool DeathCauseClearsHud()
        {
            if (!InsideUnit(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY))
            {
                return false;
            }

            if (!Stacked(DoctrineMaxY, DeathCauseMinY) || !Stacked(TutorialBannerMaxY, DeathCauseMinY))
            {
                return false;
            }

            if (!Stacked(DeathCauseMaxY, WaveClearScoreMinY) || !Stacked(DeathCauseMaxY, WorldFlashMinY))
            {
                return false;
            }

            if (!Stacked(BossMaxY, DeathCauseMinY) || !Stacked(HealthMaxY, DeathCauseMinY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, MedalRowMinX, HangarHudLayout.MedalRow.MinY, HangarHudLayout.MedalRow.MaxX, HangarHudLayout.MedalRow.MaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, HangarHudLayout.MedalRow.MinX, HangarHudLayout.MedalRow.MinY, HangarHudLayout.MedalRow.MaxX, HangarHudLayout.MedalRow.MaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, Left, CaptionMinY, NarrowCap, CaptionMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, Left, ScoreMinY, NarrowCap, ScoreMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, PlayHintMinX, PlayHintMinY, PlayHintMaxX, PlayHintMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, AbortMinX, AbortMinY, AbortMaxX, AbortMaxY))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, TutorialBannerMinX, TutorialBannerMinY, TutorialBannerMaxX, TutorialBannerMaxY))
            {
                return false;
            }

            float worldWaveBottom = WorldWaveBottomY();
            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, Left, worldWaveBottom, HangarHudLayout.WorldWaveMaxX, CaptionMinY - WorldWaveGap))
            {
                return false;
            }

            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            float[] heights = { 800f, 1080f, 1440f };
            for (int widthIndex = 0; widthIndex < widths.Length; widthIndex++)
            {
                float barMin;
                float barMax;
                BarX(widths[widthIndex], out barMin, out barMax);
                if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, barMin, HealthMinY, barMax, HealthMaxY))
                {
                    return false;
                }

                if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, barMin, BossMinY, barMax, BossMaxY))
                {
                    return false;
                }

                float column = ColumnMaxX(widths[widthIndex]);
                if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, Left, HealthMinY, column, HealthMaxY))
                {
                    return false;
                }
            }

            for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
            {
                if (!DeathCauseGlyphFits(heights[heightIndex]))
                {
                    return false;
                }

                float gapAboveHud = (DeathCauseMinY - DoctrineMaxY) * heights[heightIndex];
                float gapBelowWave = (WaveClearScoreMinY - DeathCauseMaxY) * heights[heightIndex];
                if (gapAboveHud < 4f || gapBelowWave < 4f)
                {
                    return false;
                }
            }

            if (!DeathCauseGlyphFits(1080f) || !DeathCauseGlyphFits(1440f))
            {
                return false;
            }

            if (Overlaps(DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY, PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY))
            {
                return false;
            }

            return true;
        }

        public static bool PauseHintClearsHud()
        {
            if (!InsideUnit(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY))
            {
                return false;
            }

            if (!Stacked(HealthMaxY, PauseHintMinY) || !Stacked(BossMaxY, PauseHintMinY))
            {
                return false;
            }

            if (!Stacked(PlayHintMaxY, PauseHintMinY) || !Stacked(AbortMaxY, PauseHintMinY))
            {
                return false;
            }

            // GameUi tutorial banner is 0.16–0.62 × 0.18–0.30.
            if (!Stacked(0.30f, PauseHintMinY) || !Stacked(PauseHintMaxY, WorldFlashMinY))
            {
                return false;
            }

            if (!Stacked(PauseHintMaxX, AbortMinX) || !Stacked(PauseHintMaxX, UtilityMinX))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, PlayHintMinX, PlayHintMinY, PlayHintMaxX, PlayHintMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, UtilityMinX, UtilityMinY, UtilityMaxX, UtilityMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, DoctrineMinX, DoctrineMinY, DoctrineMaxX, DoctrineMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, AbortMinX, AbortMinY, AbortMaxX, AbortMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, WorldFlashMinX, WorldFlashMinY, WorldFlashMaxX, WorldFlashMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, 0.16f, 0.18f, 0.62f, 0.30f))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, Left, CaptionMinY, NarrowCap, CaptionMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, Left, ScoreMinY, NarrowCap, ScoreMaxY))
            {
                return false;
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, MedalRowMinX, HangarHudLayout.MedalRow.MinY, HangarHudLayout.MedalRow.MaxX, HangarHudLayout.MedalRow.MaxY))
            {
                return false;
            }

            float worldWaveBottom = WorldWaveBottomY();
            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, Left, worldWaveBottom, HangarHudLayout.WorldWaveMaxX, CaptionMinY - WorldWaveGap))
            {
                return false;
            }

            // 16:9 and 21:9 are the coverage shots. 1280 and 2560 keep the
            // same normalised band honest on the other HUD-gate widths.
            float[] widths = { 1280f, 1920f, 2560f, 3440f };
            float[] heights = { 1080f, 1440f };
            for (int widthIndex = 0; widthIndex < widths.Length; widthIndex++)
            {
                float barMin;
                float barMax;
                BarX(widths[widthIndex], out barMin, out barMax);
                if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, barMin, HealthMinY, barMax, HealthMaxY))
                {
                    return false;
                }

                if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, barMin, BossMinY, barMax, BossMaxY))
                {
                    return false;
                }

                float column = ColumnMaxX(widths[widthIndex]);
                if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, Left, HealthMinY, column, HealthMaxY))
                {
                    return false;
                }
            }

            for (int heightIndex = 0; heightIndex < heights.Length; heightIndex++)
            {
                float gapAboveBoss = (PauseHintMinY - BossMaxY) * heights[heightIndex];
                float gapAboveHealth = (PauseHintMinY - HealthMaxY) * heights[heightIndex];
                float gapBelowFlash = (WorldFlashMinY - PauseHintMaxY) * heights[heightIndex];
                if (gapAboveBoss < 4f || gapAboveHealth < 4f || gapBelowFlash < 4f)
                {
                    return false;
                }
            }

            if (Overlaps(PauseHintMinX, PauseHintMinY, PauseHintMaxX, PauseHintMaxY, DeathCauseMinX, DeathCauseMinY, DeathCauseMaxX, DeathCauseMaxY))
            {
                return false;
            }

            return true;
        }

        private static void BarX(float screenWidth, out float minX, out float maxX)
        {
            float span = 280f / screenWidth;
            if (span > 0.46f)
            {
                span = 0.46f;
            }

            minX = 0.5f - (span * 0.5f);
            maxX = 0.5f + (span * 0.5f);
        }

        private static bool Stacked(float lowerMax, float upperMin)
        {
            return lowerMax < upperMin;
        }

        private static bool InsideUnit(float minX, float minY, float maxX, float maxY)
        {
            return minX >= 0f && minY >= 0f && maxX <= 1f && maxY <= 1f && minX < maxX && minY < maxY;
        }

        private static bool GapAtLeast(float upper, float lower, float minGap)
        {
            return (upper - lower) + 0.0001f >= minGap;
        }

        private static bool Overlaps(
            float aMinX,
            float aMinY,
            float aMaxX,
            float aMaxY,
            float bMinX,
            float bMinY,
            float bMaxX,
            float bMaxY)
        {
            return aMinX < bMaxX && aMaxX > bMinX && aMinY < bMaxY && aMaxY > bMinY;
        }
    }
}
