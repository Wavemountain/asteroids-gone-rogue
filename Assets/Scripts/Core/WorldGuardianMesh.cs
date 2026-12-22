namespace AsteroidsGoneRogue
{
    /// <summary>
    /// WorldGuardian FBX parts, phase visibility, and the width-fitted capsule.
    /// Unity-free. Raw authoring bbox is 4.36 m (X) × 3.85 m (Y) × 1.63 m (Z).
    /// Weapon pods set the 4.36 m width, so the capsule uses that span even
    /// while phase 1 keeps the pods hidden.
    /// </summary>
    public static class WorldGuardianMesh
    {
        public const string Asset = "Boss_WorldGuardian";
        public const string Root = "Boss_WorldGuardian";
        public const string Hull = "WG_Base_Hull";
        public const string Thrusters = "WG_Thrusters";
        public const string Phase1Armor = "WG_Phase1_Armor";
        public const string Phase12Shroud = "WG_Phase12_CoreShroud";
        public const string Phase2Pods = "WG_Phase2_WeaponPods";
        public const string Phase3Core = "WG_Phase3_CoreExposed";

        public const float RawWidth = 4.36f;
        public const float RawLength = 3.85f;
        public const float RawHeight = 1.63f;
        public const float VisualScale = 1f;
        public const float CapsuleRadius = 2.18f;
        public const float CapsuleHeight = 4.36f;

        public static bool PartActive(int phase, string part)
        {
            if (string.IsNullOrEmpty(part))
            {
                return false;
            }

            if (part == Hull || part == Thrusters || part == Root)
            {
                return true;
            }

            int clamped = phase;
            if (clamped < 0)
            {
                clamped = 0;
            }

            if (clamped > 2)
            {
                clamped = 2;
            }

            if (part == Phase1Armor)
            {
                return clamped <= 0;
            }

            if (part == Phase12Shroud)
            {
                return clamped <= 1;
            }

            if (part == Phase2Pods)
            {
                return clamped >= 1;
            }

            if (part == Phase3Core)
            {
                return clamped >= 2;
            }

            return true;
        }

        public static bool SelfCheck()
        {
            if (!PartActive(0, Hull) || !PartActive(0, Thrusters))
            {
                return false;
            }

            if (!PartActive(0, Phase1Armor) || !PartActive(0, Phase12Shroud))
            {
                return false;
            }

            if (PartActive(0, Phase2Pods) || PartActive(0, Phase3Core))
            {
                return false;
            }

            if (!PartActive(1, Phase2Pods) || !PartActive(1, Phase12Shroud))
            {
                return false;
            }

            if (PartActive(1, Phase1Armor) || PartActive(1, Phase3Core))
            {
                return false;
            }

            if (!PartActive(2, Phase2Pods) || !PartActive(2, Phase3Core))
            {
                return false;
            }

            if (PartActive(2, Phase1Armor) || PartActive(2, Phase12Shroud))
            {
                return false;
            }

            return true;
        }
    }
}
