namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Pure mapping for authored boss debris, phase shed, ship wrecks, and
    /// cover-rock v2 keys. Unity-free so the box tests can check the rules.
    /// Phase ordinals match <see cref="BossPhase"/> (One = 0).
    /// </summary>
    public static class DetailDebrisRules
    {
        public const string DebrisAsset = "Boss_WorldGuardian_Debris";
        public const string ShedAsset = "Boss_WorldGuardian_Shed";
        public const string CoverRock01 = "Arena_CoverRock_01";
        public const string CoverRock02 = "Arena_CoverRock_02";
        public const string CoverRock01V2 = "Arena_CoverRock_01_v2";
        public const string CoverRock02V2 = "Arena_CoverRock_02_v2";
        public const string ArrowWreck = "Ship_Arrow_Wreck";
        public const string DartWreck = "Ship_Dart_Wreck";
        public const string AnvilWreck = "Ship_Anvil_Wreck";

        public const int PhaseCount = 3;
        public const int DebrisPerPhase = 6;
        public const int ShedPlateCount = 4;
        public const int ShedShroudCount = 6;
        public const int WreckPieceCount = 5;

        /// <summary>
        /// Imported FBX roots for the ships, wrecks, WorldGuardian, debris,
        /// shed, and cover rocks sit at -90 degrees around X.
        /// </summary>
        public const float FbxRootPitchX = -90f;

        public static bool NearFbxRootPitch(float pitchX)
        {
            float delta = pitchX - FbxRootPitchX;
            if (delta < 0f)
            {
                delta = -delta;
            }

            return delta < 0.05f;
        }

        /// <summary>
        /// A wreck pack keeps the imported root rotation and composes it onto
        /// the ship pose. Shed packs parented under the live guardian visual
        /// use identity local rotation because that visual already carries
        /// the -90 X conversion.
        /// </summary>
        public static bool WreckKeepsImportedRootRotation()
        {
            return true;
        }

        public static bool ShedUsesIdentityLocalRotation()
        {
            return true;
        }

        public static bool DeathDebrisUsesVisualPose()
        {
            return true;
        }

        public static int ClampPhase(int phase)
        {
            if (phase < 0)
            {
                return 0;
            }

            if (phase > 2)
            {
                return 2;
            }

            return phase;
        }

        public static string DebrisPieceName(int phase, int index)
        {
            int clamped = ClampPhase(phase);
            int slot = index;
            if (slot < 0)
            {
                slot = 0;
            }

            if (slot >= DebrisPerPhase)
            {
                slot = DebrisPerPhase - 1;
            }

            return "WG_Debris_P" + (clamped + 1) + "_0" + (slot + 1);
        }

        public static string DebrisHostName(int phase, int index)
        {
            return "Debris_" + DebrisPieceName(phase, index);
        }

        public static int ShedCount(int enteringPhase)
        {
            if (enteringPhase == 1)
            {
                return ShedPlateCount;
            }

            if (enteringPhase == 2)
            {
                return ShedShroudCount;
            }

            return 0;
        }

        public static string ShedPieceName(int enteringPhase, int index)
        {
            int slot = index;
            if (slot < 0)
            {
                slot = 0;
            }

            if (enteringPhase == 1)
            {
                if (slot >= ShedPlateCount)
                {
                    slot = ShedPlateCount - 1;
                }

                return "WG_Shed_P1_Plate_0" + (slot + 1);
            }

            if (enteringPhase == 2)
            {
                if (slot >= ShedShroudCount)
                {
                    slot = ShedShroudCount - 1;
                }

                return "WG_Shed_P2_Shroud_0" + (slot + 1);
            }

            return string.Empty;
        }

        public static string ShedHostName(int enteringPhase, int index)
        {
            string piece = ShedPieceName(enteringPhase, index);
            if (string.IsNullOrEmpty(piece))
            {
                return "Debris_Shed";
            }

            return "Debris_" + piece;
        }

        public static string WreckAsset(string visualName)
        {
            if (visualName == "Ship_Dart")
            {
                return DartWreck;
            }

            if (visualName == "Ship_Anvil")
            {
                return AnvilWreck;
            }

            return ArrowWreck;
        }

        public static string WreckShipKey(string visualName)
        {
            if (visualName == "Ship_Dart")
            {
                return "Dart";
            }

            if (visualName == "Ship_Anvil")
            {
                return "Anvil";
            }

            return "Arrow";
        }

        public static string WreckPieceName(string visualName, int index)
        {
            string ship = WreckShipKey(visualName);
            int slot = index;
            if (slot < 0)
            {
                slot = 0;
            }

            if (slot >= WreckPieceCount)
            {
                slot = WreckPieceCount - 1;
            }

            if (slot == 0)
            {
                return "Wreck_" + ship + "_Nose";
            }

            if (slot == 1)
            {
                return "Wreck_" + ship + "_Hull";
            }

            if (slot == 2)
            {
                return "Wreck_" + ship + "_Wing_L";
            }

            if (slot == 3)
            {
                return "Wreck_" + ship + "_Wing_R";
            }

            return "Wreck_" + ship + "_Engine";
        }

        public static string WreckHostName(string visualName, int index)
        {
            return "Debris_" + WreckPieceName(visualName, index);
        }

        public static string CoverRockVisual(string assetName)
        {
            if (assetName == CoverRock01 || assetName == CoverRock01V2)
            {
                return CoverRock01V2;
            }

            if (assetName == CoverRock02 || assetName == CoverRock02V2)
            {
                return CoverRock02V2;
            }

            return assetName;
        }

        public static int VisibleCount(int full, bool reduce)
        {
            return VfxBudget.ScaledCount(full, reduce);
        }

        public static bool SelfCheck()
        {
            if (DebrisPieceName(0, 0) != "WG_Debris_P1_01" || DebrisPieceName(0, 5) != "WG_Debris_P1_06")
            {
                return false;
            }

            if (DebrisPieceName(1, 0) != "WG_Debris_P2_01" || DebrisPieceName(2, 5) != "WG_Debris_P3_06")
            {
                return false;
            }

            if (DebrisHostName(2, 0) != "Debris_WG_Debris_P3_01")
            {
                return false;
            }

            if (ShedCount(1) != 4 || ShedCount(2) != 6 || ShedCount(0) != 0)
            {
                return false;
            }

            if (ShedPieceName(1, 0) != "WG_Shed_P1_Plate_01" || ShedPieceName(1, 3) != "WG_Shed_P1_Plate_04")
            {
                return false;
            }

            if (ShedPieceName(2, 0) != "WG_Shed_P2_Shroud_01" || ShedPieceName(2, 5) != "WG_Shed_P2_Shroud_06")
            {
                return false;
            }

            if (WreckAsset("Ship_Hero") != ArrowWreck || WreckAsset("Ship_Dart") != DartWreck)
            {
                return false;
            }

            if (WreckAsset("Ship_Anvil") != AnvilWreck || WreckAsset(null) != ArrowWreck)
            {
                return false;
            }

            if (WreckPieceName("Ship_Hero", 0) != "Wreck_Arrow_Nose")
            {
                return false;
            }

            if (WreckPieceName("Ship_Dart", 4) != "Wreck_Dart_Engine")
            {
                return false;
            }

            if (WreckPieceName("Ship_Anvil", 2) != "Wreck_Anvil_Wing_L")
            {
                return false;
            }

            if (CoverRockVisual(CoverRock01) != CoverRock01V2 || CoverRockVisual(CoverRock02) != CoverRock02V2)
            {
                return false;
            }

            if (VisibleCount(6, false) != 6)
            {
                return false;
            }

            if (VisibleCount(6, true) >= 6 || VisibleCount(6, true) < 1)
            {
                return false;
            }

            if (!NearFbxRootPitch(-90f) || !NearFbxRootPitch(-89.96f) || NearFbxRootPitch(0f))
            {
                return false;
            }

            if (!WreckKeepsImportedRootRotation() || !ShedUsesIdentityLocalRotation() || !DeathDebrisUsesVisualPose())
            {
                return false;
            }

            return true;
        }
    }
}
