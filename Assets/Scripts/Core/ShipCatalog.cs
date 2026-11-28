namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Three player hulls. Arrow is the shipped <c>Ship_Hero</c>. Dart and Anvil
    /// share Arrow's stats; a missing FBX forces the Arrow mesh so the run never
    /// falls through to a cube. Unity-free.
    /// </summary>
    public static class ShipCatalog
    {
        public const int Arrow = 0;
        public const int Dart = 1;
        public const int Anvil = 2;
        public const int Count = 3;
        public const string HeroFile = "Ship_Hero";

        public static int RequestedId { get; private set; }

        public static string VisualName { get; private set; } = HeroFile;

        public static bool ModelMissing { get; private set; }

        public static int ResolveId(int id, int unlockMask)
        {
            if (id == Dart && MetaUnlocks.Has(unlockMask, MetaUnlocks.ShipDart))
            {
                return Dart;
            }

            if (id == Anvil && MetaUnlocks.Has(unlockMask, MetaUnlocks.ShipAnvil))
            {
                return Anvil;
            }

            return Arrow;
        }

        public static string FileName(int id)
        {
            if (id == Dart)
            {
                return "Ship_Dart";
            }

            if (id == Anvil)
            {
                return "Ship_Anvil";
            }

            return HeroFile;
        }

        /// <summary>
        /// Invalid ids collapse to Arrow (0). A variant whose visual is absent
        /// reports <see cref="HeroFile"/> so the importer never builds a primitive.
        /// </summary>
        public static string TryVisualName(int id, bool visualPresent)
        {
            int resolved = id;
            if (resolved < Arrow || resolved > Anvil)
            {
                resolved = Arrow;
            }

            if (resolved != Arrow && !visualPresent)
            {
                return HeroFile;
            }

            return FileName(resolved);
        }

        public static void Prepare(int variant, int unlockMask, bool prefabExists)
        {
            int id = ResolveId(variant, unlockMask);
            RequestedId = id;
            string file = FileName(id);
            if (id != Arrow && !prefabExists)
            {
                ModelMissing = true;
                VisualName = HeroFile;
                return;
            }

            ModelMissing = false;
            VisualName = file;
        }

        public static void NoteMissing()
        {
            ModelMissing = true;
            VisualName = HeroFile;
        }

        public static bool SelfCheck()
        {
            if (ResolveId(-1, ~0) != Arrow || ResolveId(9, ~0) != Arrow)
            {
                return false;
            }

            if (ResolveId(Dart, 0) != Arrow || ResolveId(Anvil, 0) != Arrow)
            {
                return false;
            }

            if (ResolveId(Dart, MetaUnlocks.ShipDart) != Dart)
            {
                return false;
            }

            if (TryVisualName(Dart, false) != HeroFile || TryVisualName(Anvil, false) != HeroFile)
            {
                return false;
            }

            if (TryVisualName(Dart, true) != "Ship_Dart" || TryVisualName(Anvil, true) != "Ship_Anvil")
            {
                return false;
            }

            if (TryVisualName(99, true) != HeroFile || FileName(Arrow) != HeroFile)
            {
                return false;
            }

            Prepare(Dart, MetaUnlocks.ShipDart, false);
            return ModelMissing && VisualName == HeroFile && RequestedId == Dart;
        }
    }
}
