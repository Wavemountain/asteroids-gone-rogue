namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Player capsule shared by Arrow, Dart, and Anvil. The mesh is checked
    /// against this footprint; it does not grow or shrink the collider.
    /// </summary>
    public static class ShipHitbox
    {
        public const float Radius = 0.55f;
        public const float Height = 3f;
        public const int Direction = 2;

        public const float LengthMinFactor = 0.85f;
        public const float LengthMaxFactor = 1.25f;
        public const float HalfWidthMinFactor = 0.8f;
        public const float HalfWidthMaxFactor = 4f;
        public const float HeightMin = 0.2f;
        public const float HeightMaxFactor = 4f;

        /// <summary>
        /// Same capsule for every hull. Mesh length, width, and height are
        /// the envelope the art must sit in, not per-ship stat inputs.
        /// </summary>
        public static void Derive(
            float meshLength,
            float meshWidth,
            float meshHeight,
            out float radius,
            out float height,
            out int direction)
        {
            radius = Radius;
            height = Height;
            direction = Direction;
            if (meshLength <= 0f || meshWidth <= 0f || meshHeight <= 0f)
            {
                radius = Radius;
                height = Height;
                direction = Direction;
            }
        }

        public static bool WithinMesh(float meshLength, float meshWidth, float meshHeight)
        {
            if (meshLength <= 0f || meshWidth <= 0f || meshHeight <= 0f)
            {
                return false;
            }

            if (meshLength < Height * LengthMinFactor || meshLength > Height * LengthMaxFactor)
            {
                return false;
            }

            float halfWidth = meshWidth * 0.5f;
            if (halfWidth < Radius * HalfWidthMinFactor || halfWidth > Radius * HalfWidthMaxFactor)
            {
                return false;
            }

            if (meshHeight < HeightMin || meshHeight > Radius * HeightMaxFactor)
            {
                return false;
            }

            return true;
        }

        public static bool SelfCheck()
        {
            float radius;
            float height;
            int direction;
            Derive(3.30f, 2.87f, 0.84f, out radius, out height, out direction);
            if (radius != Radius || height != Height || direction != Direction)
            {
                return false;
            }

            Derive(3.31f, 2.16f, 0.77f, out radius, out height, out direction);
            if (radius != Radius || height != Height || direction != Direction)
            {
                return false;
            }

            Derive(3.31f, 3.01f, 1.07f, out radius, out height, out direction);
            if (radius != Radius || height != Height || direction != Direction)
            {
                return false;
            }

            if (!WithinMesh(3.30f, 2.87f, 0.84f) || !WithinMesh(3.31f, 2.16f, 0.77f) || !WithinMesh(3.31f, 3.01f, 1.07f))
            {
                return false;
            }

            if (WithinMesh(0.4f, 2.8f, 0.8f) || WithinMesh(3.3f, 0.2f, 0.8f) || WithinMesh(3.3f, 8f, 0.8f))
            {
                return false;
            }

            return Radius == 0.55f && Height == 3f && Direction == 2;
        }
    }
}
