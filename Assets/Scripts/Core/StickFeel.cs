using System;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Radial stick shaping and the turn-rate ramp. Unity-free so the
    /// logic gate can execute the same numbers the ship reads.
    /// Keyboard digital axes at magnitude 1 stay at full output.
    /// </summary>
    public static class StickFeel
    {
        public const float InnerDead = 0.22f;
        public const float OuterDead = 0.95f;
        public const float MoveExponent = 1.3f;
        public const float TurnRampSeconds = 0.05f;

        public static float Magnitude(float x, float y)
        {
            return (float)Math.Sqrt((x * (double)x) + (y * (double)y));
        }

        /// <summary>
        /// Inner dead zone, outer dead zone, then the move curve.
        /// Applied to stick length, never per axis.
        /// </summary>
        public static float MoveMagnitude(float rawMagnitude)
        {
            float shaped = Rescale(rawMagnitude);
            if (shaped <= 0f)
            {
                return 0f;
            }

            return (float)Math.Pow(shaped, MoveExponent);
        }

        public static float AimMagnitude(float rawMagnitude)
        {
            if (rawMagnitude <= InnerDead)
            {
                return 0f;
            }

            return 1f;
        }

        public static bool AimActive(float rawMagnitude)
        {
            return rawMagnitude > InnerDead;
        }

        public static void ShapeMove(float x, float y, out float outX, out float outY)
        {
            Shape(x, y, true, out outX, out outY);
        }

        public static void ShapeAim(float x, float y, out float outX, out float outY)
        {
            Shape(x, y, false, out outX, out outY);
        }

        public static float ClampTurnRate(float rate, float maxRate)
        {
            float cap = maxRate;
            if (cap < 0f)
            {
                cap = -cap;
            }

            if (rate > cap)
            {
                return cap;
            }

            if (rate < -cap)
            {
                return -cap;
            }

            return rate;
        }

        /// <summary>
        /// Critically damped approach with a 0.05 s time constant.
        /// Caller still clamps the result to the turn-speed cap.
        /// </summary>
        public static float ApproachTurnRate(float current, float target, float dt, ref float velocity)
        {
            float step = dt;
            if (step < 0f)
            {
                step = 0f;
            }

            float smooth = TurnRampSeconds;
            if (smooth < 0.0001f)
            {
                velocity = 0f;
                return target;
            }

            float omega = 2f / smooth;
            float x = omega * step;
            float exp = 1f / (1f + x + (0.48f * x * x) + (0.235f * x * x * x));
            float change = current - target;
            float temp = (velocity + (omega * change)) * step;
            velocity = (velocity - (omega * temp)) * exp;
            return target + ((change + temp) * exp);
        }

        public static bool SelfCheck()
        {
            if (MoveMagnitude(0.22f) != 0f || MoveMagnitude(0.10f) != 0f || MoveMagnitude(0f) != 0f)
            {
                return false;
            }

            if (MoveMagnitude(0.95f) < 0.999f || MoveMagnitude(1f) < 0.999f)
            {
                return false;
            }

            float diag = Magnitude(0.7f, 0.7f);
            float axis = diag;
            float movedDiagX;
            float movedDiagY;
            float movedAxisX;
            float movedAxisY;
            ShapeMove(0.7f, 0.7f, out movedDiagX, out movedDiagY);
            ShapeMove(axis, 0f, out movedAxisX, out movedAxisY);
            float diagOut = Magnitude(movedDiagX, movedDiagY);
            float axisOut = Magnitude(movedAxisX, movedAxisY);
            if (Abs(diagOut - axisOut) > 0.0001f)
            {
                return false;
            }

            float previous = -1f;
            int sample = 0;
            while (sample <= 20)
            {
                float raw = sample / 20f;
                float moved = MoveMagnitude(raw);
                if (moved + 0.00001f < previous)
                {
                    return false;
                }

                previous = moved;
                sample++;
            }

            float aimX;
            float aimY;
            ShapeAim(0.7f, 0.7f, out aimX, out aimY);
            float aimMag = Magnitude(0.7f, 0.7f);
            if (Abs(aimX - (0.7f / aimMag)) > 0.0001f || Abs(aimY - (0.7f / aimMag)) > 0.0001f)
            {
                return false;
            }

            if (AimActive(0.22f) || !AimActive(0.23f) || AimMagnitude(0.22f) != 0f)
            {
                return false;
            }

            float movedMidX;
            float movedMidY;
            float aimedMidX;
            float aimedMidY;
            ShapeMove(0.5f, 0f, out movedMidX, out movedMidY);
            ShapeAim(0.5f, 0f, out aimedMidX, out aimedMidY);
            float moveMag = Magnitude(movedMidX, movedMidY);
            float aimOnly = Magnitude(aimedMidX, aimedMidY);
            if (Abs(aimOnly - 1f) > 0.0001f || moveMag >= aimOnly - 0.0001f)
            {
                return false;
            }

            float ramp = TurnRampSeconds;
            if (ramp < 0.049f || ramp > 0.051f)
            {
                return false;
            }

            if (ClampTurnRate(600f, 480f) != 480f || ClampTurnRate(-600f, 480f) != -480f)
            {
                return false;
            }

            return InnerDead == 0.22f && OuterDead == 0.95f && MoveExponent == 1.3f;
        }

        private static float Rescale(float rawMagnitude)
        {
            float magnitude = rawMagnitude;
            if (magnitude < 0f)
            {
                magnitude = -magnitude;
            }

            if (magnitude <= InnerDead)
            {
                return 0f;
            }

            if (magnitude >= OuterDead)
            {
                return 1f;
            }

            float span = OuterDead - InnerDead;
            float scaled = (magnitude - InnerDead) / span;
            if (scaled < 0f)
            {
                return 0f;
            }

            if (scaled > 1f)
            {
                return 1f;
            }

            return scaled;
        }

        private static void Shape(float x, float y, bool curve, out float outX, out float outY)
        {
            float magnitude = Magnitude(x, y);
            float shaped = curve ? MoveMagnitude(magnitude) : AimMagnitude(magnitude);
            if (shaped <= 0f || magnitude <= 0.000001f)
            {
                outX = 0f;
                outY = 0f;
                return;
            }

            outX = (x / magnitude) * shaped;
            outY = (y / magnitude) * shaped;
        }

        private static float Abs(float value)
        {
            return value < 0f ? -value : value;
        }
    }
}
