namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Stage 1 arena look table. W1–W3 lock void, floor, grid, fog, stars,
    /// nebula, lights, and prop Body/Accent colours. W4–W7 keep their
    /// WorldRules / WorldLight rows and inherit floor luminance, FloorFade,
    /// and prop palettes: W4→W2, W5→W1, W6→W2 (dark), W7→W3.
    /// Unity-free. The daily roll is not read here.
    /// </summary>
    public struct WorldArenaPaletteRow
    {
        public int World;
        public int SourceWorld;
        public float VoidR;
        public float VoidG;
        public float VoidB;
        public float FloorR;
        public float FloorG;
        public float FloorB;
        public float FloorLitR;
        public float FloorLitG;
        public float FloorLitB;
        public float GridR;
        public float GridG;
        public float GridB;
        public float GridA;
        public float FogR;
        public float FogG;
        public float FogB;
        public float StarR;
        public float StarG;
        public float StarB;
        public float NebulaR;
        public float NebulaG;
        public float NebulaB;
        public float NebulaA;
        public float KeyR;
        public float KeyG;
        public float KeyB;
        public float KeyIntensity;
        public float KeyWarmMix;
        public float DecorKeyR;
        public float DecorKeyG;
        public float DecorKeyB;
        public float DecorKeyIntensity;
        public float RimR;
        public float RimG;
        public float RimB;
        public float RimIntensity;
        public float UnderR;
        public float UnderG;
        public float UnderB;
        public float UnderIntensity;
        public float AmbientR;
        public float AmbientG;
        public float AmbientB;
        public float PropRimR;
        public float PropRimG;
        public float PropRimB;
        public float ShipBlobAlpha;
        public float BossBlobAlpha;
        public float FadeLead;
        public float FadeSpan;
    }

    public static class WorldArenaPalette
    {
        public const float FloorLumaCap = 0.15f;
        public const float FloorMetallic = 0.04f;
        public const float FloorSmoothness = 0.20f;
        public const float NebulaOpacity = 0.28f;
        public const float NebulaInnerOpacity = 0.14f;
        public const float MidParallax = 0.25f;
        public const float MidParallaxReduce = 0.12f;
        public const float MidSpinMax = 2.5f;
        public const float MidLayerYMin = -14f;
        public const float MidLayerYMax = -6f;
        public const float EdgeLumaCap = 0.10f;
        public const float PropRimPower = 3.2f;
        public const float PropRimStrength = 0.55f;
        public const float GridY = -0.06f;
        public const float LipY = -0.04f;
        public const float DustTintR = 42f / 255f;
        public const float DustTintG = 46f / 255f;
        public const float DustTintB = 53f / 255f;
        public const float HazardTelegraphR = 242f / 255f;
        public const float HazardTelegraphG = 236f / 255f;
        public const float HazardTelegraphB = 230f / 255f;
        public const float HazardTelegraphEmit = 0.90f;
        public const float VentWarnR = 230f / 255f;
        public const float VentWarnG = 222f / 255f;
        public const float VentWarnB = 134f / 255f;
        public const float HazardCarmineR = 194f / 255f;
        public const float HazardCarmineG = 69f / 255f;
        public const float HazardCarmineB = 58f / 255f;
        public const float PropAccentW1R = 106f / 255f;
        public const float PropAccentW1G = 168f / 255f;
        public const float PropAccentW1B = 200f / 255f;
        public const float PropAccentW2R = 168f / 255f;
        public const float PropAccentW2G = 178f / 255f;
        public const float PropAccentW2B = 184f / 255f;
        public const float PropAccentW3R = 118f / 255f;
        public const float PropAccentW3G = 158f / 255f;
        public const float PropAccentW3B = 196f / 255f;
        public const float GuardianHullR = 37f / 255f;
        public const float GuardianHullG = 42f / 255f;
        public const float GuardianHullB = 50f / 255f;
        public const float GuardianTrimR = 58f / 255f;
        public const float GuardianTrimG = 66f / 255f;
        public const float GuardianTrimB = 79f / 255f;
        public const float GuardianHullMetallic = 0.55f;
        public const float GuardianHullSmooth = 0.42f;
        public const float GuardianTrimMetallic = 0.62f;
        public const float GuardianTrimSmooth = 0.48f;
        public const float GuardianHullLateR = 30f / 255f;
        public const float GuardianHullLateG = 33f / 255f;
        public const float GuardianHullLateB = 38f / 255f;
        public const float GuardianTrimLateR = 48f / 255f;
        public const float GuardianTrimLateG = 52f / 255f;
        public const float GuardianTrimLateB = 59f / 255f;
        public const float GuardianHullLateMetallic = 0.25f;
        public const float GuardianHullLateSmooth = 0.30f;
        public const float GuardianTrimLateMetallic = 0.25f;
        public const float GuardianTrimLateSmooth = 0.30f;
        public const float GuardianCoreR = 194f / 255f;
        public const float GuardianCoreG = 69f / 255f;
        public const float GuardianCoreB = 58f / 255f;
        public const float GuardianCorePhase2Mul = 1.40f;
        public const float GuardianCorePhase3Mul = 2.00f;
        public const float GuardianHullEmitScale = 0.35f;
        public const float GuardianCorePulseHz = 6f;
        public const float GuardianCorePulseAmp = 0.10f;
        public const float GuardianCoreReduce = 2.00f;
        public const float ShipBlobMul = 1.85f;
        public const float BossBlobMul = 2.15f;
        public const float ShipBlobMin = 0.95f;
        public const float ShipBlobMax = 2.6f;
        public const float BossBlobLift = 0.040f;
        public const int PlayfieldLayer = 0;
        public const int DecorLayer = 9;

        public static readonly string[] PlayfieldAssets =
        {
            "Arena_CoverRock_01",
            "Arena_CoverRock_02",
            "Arena_HazardPylon",
            "Arena_NavBuoy"
        };

        public static readonly string[] EdgeAssets =
        {
            "Edge_Wreck_Hull",
            "Edge_SpokeStub",
            "Edge_MiningRig",
            "Edge_Monolith_Core"
        };

        public static int Fold(int world)
        {
            int number = world < 1 ? 1 : world;
            int index = (number - 1) % 7;
            if (index < 0)
            {
                index += 7;
            }

            return index + 1;
        }

        public static int SourceWorld(int world)
        {
            int layout = Fold(world);
            if (layout == 4 || layout == 6)
            {
                return 2;
            }

            if (layout == 5)
            {
                return 1;
            }

            if (layout == 7)
            {
                return 3;
            }

            if (layout < 1 || layout > 3)
            {
                return 1;
            }

            return layout;
        }

        public static WorldArenaPaletteRow Row(int world)
        {
            int layout = Fold(world);
            int source = SourceWorld(layout);
            WorldArenaPaletteRow row = PaintSource(source);
            row.World = layout;
            row.SourceWorld = source;
            if (layout == 6)
            {
                Darken(ref row.FloorR, ref row.FloorG, ref row.FloorB, 0.92f);
                Darken(ref row.FloorLitR, ref row.FloorLitG, ref row.FloorLitB, 0.92f);
                Darken(ref row.VoidR, ref row.VoidG, ref row.VoidB, 0.94f);
            }

            CapFloor(ref row.FloorR, ref row.FloorG, ref row.FloorB);
            CapFloor(ref row.FloorLitR, ref row.FloorLitG, ref row.FloorLitB);
            return row;
        }

        public static float Luma(float red, float green, float blue)
        {
            return (0.2126f * red) + (0.7152f * green) + (0.0722f * blue);
        }

        public static void CapFloor(ref float red, ref float green, ref float blue)
        {
            float y = Luma(red, green, blue);
            if (y <= FloorLumaCap || y <= 0.0001f)
            {
                return;
            }

            float scale = FloorLumaCap / y;
            red *= scale;
            green *= scale;
            blue *= scale;
        }

        public static bool IsPlayfieldAsset(string assetName)
        {
            return NameIn(PlayfieldAssets, assetName);
        }

        public static bool IsEdgeAsset(string assetName)
        {
            return NameIn(EdgeAssets, assetName);
        }

        public static bool IsArenaSlot(string materialName)
        {
            if (string.IsNullOrEmpty(materialName))
            {
                return false;
            }

            return materialName.IndexOf("Mat_Arena_Body", System.StringComparison.Ordinal) >= 0
                || materialName.IndexOf("Mat_Arena_Accent", System.StringComparison.Ordinal) >= 0;
        }

        public static bool IsAccentSlot(string materialName)
        {
            return !string.IsNullOrEmpty(materialName)
                && materialName.IndexOf("Accent", System.StringComparison.Ordinal) >= 0;
        }

        public static void PropAccentRgb(int world, out float red, out float green, out float blue)
        {
            int source = SourceWorld(world);
            if (source == 2)
            {
                red = PropAccentW2R;
                green = PropAccentW2G;
                blue = PropAccentW2B;
                return;
            }

            if (source == 3)
            {
                red = PropAccentW3R;
                green = PropAccentW3G;
                blue = PropAccentW3B;
                return;
            }

            red = PropAccentW1R;
            green = PropAccentW1G;
            blue = PropAccentW1B;
        }

        public static void PropRgb(
            int world,
            string assetName,
            bool accent,
            out float red,
            out float green,
            out float blue,
            out float metallic,
            out float smoothness,
            out float emit)
        {
            int source = SourceWorld(world);
            metallic = 0.08f;
            smoothness = 0.22f;
            emit = 0f;
            red = 74f / 255f;
            green = 84f / 255f;
            blue = 99f / 255f;
            string key = assetName ?? string.Empty;
            if (key.IndexOf("CoverRock_02", System.StringComparison.Ordinal) >= 0)
            {
                PaintCover2(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("CoverRock", System.StringComparison.Ordinal) >= 0)
            {
                PaintCover1(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("HazardPylon", System.StringComparison.Ordinal) >= 0)
            {
                PaintPylon(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("NavBuoy", System.StringComparison.Ordinal) >= 0)
            {
                PaintBuoy(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("Wreck", System.StringComparison.Ordinal) >= 0)
            {
                PaintWreck(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("SpokeStub", System.StringComparison.Ordinal) >= 0)
            {
                PaintSpoke(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("MiningRig", System.StringComparison.Ordinal) >= 0)
            {
                PaintRig(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }
            else if (key.IndexOf("Monolith", System.StringComparison.Ordinal) >= 0)
            {
                PaintMonolith(source, accent, out red, out green, out blue, out metallic, out smoothness, out emit);
            }

            if (IsEdgeAsset(key) || key.IndexOf("Edge_", System.StringComparison.Ordinal) >= 0)
            {
                CapEdge(ref red, ref green, ref blue);
            }
        }

        public static void GuardianPhase(
            int phase,
            out float rimR,
            out float rimG,
            out float rimB,
            out float rimPower,
            out float rimStrength,
            out float hullEmitR,
            out float hullEmitG,
            out float hullEmitB,
            out float coreEmitR,
            out float coreEmitG,
            out float coreEmitB)
        {
            int clamped = phase;
            if (clamped < 0)
            {
                clamped = 0;
            }

            if (clamped > 2)
            {
                clamped = 2;
            }

            if (clamped == 0)
            {
                rimR = 158f / 255f;
                rimG = 59f / 255f;
                rimB = 54f / 255f;
                rimPower = 3.2f;
                rimStrength = 1.4f;
                hullEmitR = (142f / 255f) * 0.35f;
                hullEmitG = (57f / 255f) * 0.35f;
                hullEmitB = (71f / 255f) * 0.35f;
                coreEmitR = (142f / 255f) * 1.20f;
                coreEmitG = (57f / 255f) * 1.20f;
                coreEmitB = (71f / 255f) * 1.20f;
                return;
            }

            if (clamped == 1)
            {
                rimR = 194f / 255f;
                rimG = 69f / 255f;
                rimB = 58f / 255f;
                rimPower = 3.4f;
                rimStrength = 1.4f;
                // Hull emission stays ×0.35 with the previous phase-2 colour.
                hullEmitR = (194f / 255f) * GuardianHullEmitScale;
                hullEmitG = (69f / 255f) * GuardianHullEmitScale;
                hullEmitB = (58f / 255f) * GuardianHullEmitScale;
                coreEmitR = GuardianCoreR * GuardianCorePhase2Mul;
                coreEmitG = GuardianCoreG * GuardianCorePhase2Mul;
                coreEmitB = GuardianCoreB * GuardianCorePhase2Mul;
                return;
            }

            rimR = 217f / 255f;
            rimG = 58f / 255f;
            rimB = 50f / 255f;
            rimPower = 3.0f;
            rimStrength = 2.0f;
            // Hull emission stays ×0.35 with the previous phase-3 colour.
            hullEmitR = (224f / 255f) * GuardianHullEmitScale;
            hullEmitG = (82f / 255f) * GuardianHullEmitScale;
            hullEmitB = (62f / 255f) * GuardianHullEmitScale;
            coreEmitR = GuardianCoreR * GuardianCorePhase3Mul;
            coreEmitG = GuardianCoreG * GuardianCorePhase3Mul;
            coreEmitB = GuardianCoreB * GuardianCorePhase3Mul;
        }

        public static void GuardianHullPaint(
            int phase,
            out float red,
            out float green,
            out float blue,
            out float metallic,
            out float smoothness)
        {
            if (phase >= 1)
            {
                red = GuardianHullLateR;
                green = GuardianHullLateG;
                blue = GuardianHullLateB;
                metallic = GuardianHullLateMetallic;
                smoothness = GuardianHullLateSmooth;
                return;
            }

            red = GuardianHullR;
            green = GuardianHullG;
            blue = GuardianHullB;
            metallic = GuardianHullMetallic;
            smoothness = GuardianHullSmooth;
        }

        public static void GuardianTrimPaint(
            int phase,
            out float red,
            out float green,
            out float blue,
            out float metallic,
            out float smoothness)
        {
            if (phase >= 1)
            {
                red = GuardianTrimLateR;
                green = GuardianTrimLateG;
                blue = GuardianTrimLateB;
                metallic = GuardianTrimLateMetallic;
                smoothness = GuardianTrimLateSmooth;
                return;
            }

            red = GuardianTrimR;
            green = GuardianTrimG;
            blue = GuardianTrimB;
            metallic = GuardianTrimMetallic;
            smoothness = GuardianTrimSmooth;
        }

        public static float GuardianCorePulse(float time, bool reduce)
        {
            if (reduce)
            {
                return GuardianCoreReduce;
            }

            float wave = (float)System.Math.Sin(time * GuardianCorePulseHz);
            return GuardianCorePhase3Mul * (1f + (GuardianCorePulseAmp * wave));
        }

        public static float MidParallaxScale(bool reduce)
        {
            return reduce ? MidParallaxReduce : MidParallax;
        }

        public static bool SelfCheck()
        {
            WorldArenaPaletteRow w1 = Row(1);
            WorldArenaPaletteRow w2 = Row(2);
            WorldArenaPaletteRow w3 = Row(3);
            if (!Near(w1.FloorR, 23f / 255f) || !Near(w2.FloorR, 34f / 255f) || !Near(w3.FloorB, 44f / 255f))
            {
                return false;
            }

            if (!Near(w1.VoidR, 18f / 255f) || !Near(w2.VoidG, 22f / 255f) || !Near(w3.VoidB, 38f / 255f))
            {
                return false;
            }

            if (Luma(w1.FloorR, w1.FloorG, w1.FloorB) > FloorLumaCap
                || Luma(w2.FloorR, w2.FloorG, w2.FloorB) > FloorLumaCap
                || Luma(w3.FloorR, w3.FloorG, w3.FloorB) > FloorLumaCap)
            {
                return false;
            }

            if (Luma(w1.FloorLitR, w1.FloorLitG, w1.FloorLitB) > FloorLumaCap
                || Luma(w2.FloorLitR, w2.FloorLitG, w2.FloorLitB) > FloorLumaCap
                || Luma(w3.FloorLitR, w3.FloorLitG, w3.FloorLitB) > FloorLumaCap)
            {
                return false;
            }

            if (w2.FloorR <= w2.FloorB + 0.002f && w2.FloorG > w2.FloorR)
            {
                return false;
            }

            if (w1.KeyWarmMix > 0.001f || w2.KeyWarmMix < 0.059f || w2.KeyWarmMix > 0.061f || w3.KeyWarmMix > 0.001f)
            {
                return false;
            }

            if (SourceWorld(4) != 2 || SourceWorld(5) != 1 || SourceWorld(6) != 2 || SourceWorld(7) != 3)
            {
                return false;
            }

            WorldArenaPaletteRow w4 = Row(4);
            WorldArenaPaletteRow w5 = Row(5);
            WorldArenaPaletteRow w6 = Row(6);
            WorldArenaPaletteRow w7 = Row(7);
            if (!Near(w4.FloorR, w2.FloorR) || !Near(w5.FloorG, w1.FloorG) || !Near(w7.FloorB, w3.FloorB))
            {
                return false;
            }

            if (Luma(w4.FloorR, w4.FloorG, w4.FloorB) > FloorLumaCap
                || Luma(w5.FloorR, w5.FloorG, w5.FloorB) > FloorLumaCap
                || Luma(w6.FloorR, w6.FloorG, w6.FloorB) > FloorLumaCap
                || Luma(w7.FloorR, w7.FloorG, w7.FloorB) > FloorLumaCap)
            {
                return false;
            }

            if (!(w6.FloorR < w2.FloorR) || SourceWorld(8) != 1)
            {
                return false;
            }

            if (!Near(w1.GridA, 0.14f) || !Near(w2.GridA, 0.14f) || !Near(w3.GridA, 0.14f))
            {
                return false;
            }

            if (!Near(NebulaOpacity, 0.28f) || !Near(NebulaInnerOpacity, 0.14f))
            {
                return false;
            }

            if (!Near(MidParallax, 0.25f) || !Near(MidParallaxReduce, 0.12f) || MidSpinMax > 2.5f)
            {
                return false;
            }

            float rimR;
            float rimG;
            float rimB;
            float rimPower;
            float rimStrength;
            float hullR;
            float hullG;
            float hullB;
            float coreR;
            float coreG;
            float coreB;
            GuardianPhase(0, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
            if (!Near(rimPower, 3.2f) || !Near(rimStrength, 1.4f) || rimR <= rimB)
            {
                return false;
            }

            GuardianPhase(1, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
            float phase2Power = rimPower;
            float phase2Strength = rimStrength;
            if (!Near(rimPower, 3.4f) || !Near(rimStrength, 1.4f) || !Near(hullR, (194f / 255f) * GuardianHullEmitScale))
            {
                return false;
            }

            GuardianPhase(2, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
            if (!Near(rimStrength, 2.0f) || !(rimStrength > phase2Strength) || !(rimPower < phase2Power) || coreR <= 1.4f || coreR >= 8f)
            {
                return false;
            }

            if (!Near(hullR, (224f / 255f) * GuardianHullEmitScale) || !Near(GuardianHullLateR, 30f / 255f))
            {
                return false;
            }

            if (GuardianCorePulse(0f, true) != GuardianCoreReduce)
            {
                return false;
            }

            float bodyR;
            float bodyG;
            float bodyB;
            float metallic;
            float smoothness;
            float emit;
            PropRgb(1, "Arena_CoverRock_01", false, out bodyR, out bodyG, out bodyB, out metallic, out smoothness, out emit);
            if (Luma(bodyR, bodyG, bodyB) < 0.21f || Luma(bodyR, bodyG, bodyB) > 0.34f)
            {
                return false;
            }

            PropRgb(2, "Edge_Wreck_Hull", false, out bodyR, out bodyG, out bodyB, out metallic, out smoothness, out emit);
            if (Luma(bodyR, bodyG, bodyB) > 0.119f)
            {
                return false;
            }

            if (!IsPlayfieldAsset("Arena_NavBuoy") || !IsEdgeAsset("Edge_Monolith_Core") || IsPlayfieldAsset("Edge_SpokeStub"))
            {
                return false;
            }

            return true;
        }

        private static WorldArenaPaletteRow PaintSource(int source)
        {
            WorldArenaPaletteRow row = new WorldArenaPaletteRow();
            row.NebulaA = NebulaOpacity;
            row.FadeLead = 3f;
            row.FadeSpan = 4f;
            row.ShipBlobAlpha = 0.85f;
            row.BossBlobAlpha = 0.90f;
            if (source == 2)
            {
                Hex(0x1C160F, out row.VoidR, out row.VoidG, out row.VoidB);
                Hex(0x221A12, out row.FloorR, out row.FloorG, out row.FloorB);
                Hex(0x2A2118, out row.FloorLitR, out row.FloorLitG, out row.FloorLitB);
                Hex(0x8C735C, out row.GridR, out row.GridG, out row.GridB);
                row.GridA = 0.14f;
                Hex(0x1E1812, out row.FogR, out row.FogG, out row.FogB);
                Hex(0xC8B8A4, out row.StarR, out row.StarG, out row.StarB);
                Hex(0x4A382C, out row.NebulaR, out row.NebulaG, out row.NebulaB);
                row.NebulaA = 0.24f;
                Hex(0xE6D8C8, out row.KeyR, out row.KeyG, out row.KeyB);
                row.KeyIntensity = 1.08f;
                row.KeyWarmMix = 0.06f;
                Hex(0xC4B4A4, out row.DecorKeyR, out row.DecorKeyG, out row.DecorKeyB);
                row.DecorKeyIntensity = 0.48f;
                Hex(0x8A7564, out row.RimR, out row.RimG, out row.RimB);
                row.RimIntensity = 0.42f;
                Hex(0x6B5848, out row.UnderR, out row.UnderG, out row.UnderB);
                row.UnderIntensity = 1.2f;
                Hex(0x221C16, out row.AmbientR, out row.AmbientG, out row.AmbientB);
                Hex(0x6AA8C8, out row.PropRimR, out row.PropRimG, out row.PropRimB);
                row.ShipBlobAlpha = 0.78f;
                row.BossBlobAlpha = 0.84f;
                row.FadeLead = -12f;
                row.FadeSpan = 20f;
                return row;
            }

            if (source == 3)
            {
                Hex(0x1A1426, out row.VoidR, out row.VoidG, out row.VoidB);
                Hex(0x20182C, out row.FloorR, out row.FloorG, out row.FloorB);
                Hex(0x282038, out row.FloorLitR, out row.FloorLitG, out row.FloorLitB);
                Hex(0x746890, out row.GridR, out row.GridG, out row.GridB);
                row.GridA = 0.14f;
                Hex(0x1C1628, out row.FogR, out row.FogG, out row.FogB);
                Hex(0xC0B4D4, out row.StarR, out row.StarG, out row.StarB);
                Hex(0x3A2E52, out row.NebulaR, out row.NebulaG, out row.NebulaB);
                row.NebulaA = 0.26f;
                Hex(0xE2DDF0, out row.KeyR, out row.KeyG, out row.KeyB);
                row.KeyIntensity = 1.12f;
                row.KeyWarmMix = 0f;
                Hex(0xC0B8D8, out row.DecorKeyR, out row.DecorKeyG, out row.DecorKeyB);
                row.DecorKeyIntensity = 0.52f;
                Hex(0x8A7EAE, out row.RimR, out row.RimG, out row.RimB);
                row.RimIntensity = 0.46f;
                Hex(0x5E5478, out row.UnderR, out row.UnderG, out row.UnderB);
                row.UnderIntensity = 1.3f;
                Hex(0x1C1826, out row.AmbientR, out row.AmbientG, out row.AmbientB);
                Hex(0x769EC4, out row.PropRimR, out row.PropRimG, out row.PropRimB);
                return row;
            }

            Hex(0x121C26, out row.VoidR, out row.VoidG, out row.VoidB);
            Hex(0x17232C, out row.FloorR, out row.FloorG, out row.FloorB);
            Hex(0x1C2A34, out row.FloorLitR, out row.FloorLitG, out row.FloorLitB);
            Hex(0x6A9BB0, out row.GridR, out row.GridG, out row.GridB);
            row.GridA = 0.14f;
            Hex(0x141E28, out row.FogR, out row.FogG, out row.FogB);
            Hex(0xA6C2DC, out row.StarR, out row.StarG, out row.StarB);
            Hex(0x2A455C, out row.NebulaR, out row.NebulaG, out row.NebulaB);
            Hex(0xD7E6F2, out row.KeyR, out row.KeyG, out row.KeyB);
            row.KeyIntensity = 1.15f;
            row.KeyWarmMix = 0f;
            Hex(0xB8CCE0, out row.DecorKeyR, out row.DecorKeyG, out row.DecorKeyB);
            row.DecorKeyIntensity = 0.55f;
            Hex(0x6AA8C8, out row.RimR, out row.RimG, out row.RimB);
            row.RimIntensity = 0.45f;
            Hex(0x5A7D96, out row.UnderR, out row.UnderG, out row.UnderB);
            row.UnderIntensity = 1.4f;
            Hex(0x15202A, out row.AmbientR, out row.AmbientG, out row.AmbientB);
            Hex(0x6AA8C8, out row.PropRimR, out row.PropRimG, out row.PropRimB);
            return row;
        }

        private static void PaintCover1(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.25f : 0.08f;
            smoothness = accent ? 0.35f : 0.22f;
            emit = 0f;
            if (source == 2)
            {
                Hex(accent ? 0x765B4F : 0x544943, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x656A8F : 0x484760, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x64768A : 0x4A5463, out r, out g, out b);
        }

        private static void PaintCover2(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.25f : 0.08f;
            smoothness = accent ? 0.32f : 0.20f;
            emit = 0f;
            if (source == 2)
            {
                Hex(accent ? 0x6F554A : 0x4D433E, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x5E6387 : 0x424159, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x5E7185 : 0x434D5B, out r, out g, out b);
        }

        private static void PaintPylon(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.30f : 0.45f;
            smoothness = accent ? 0.55f : 0.42f;
            emit = accent ? 0.45f : 0f;
            if (source == 2)
            {
                Hex(accent ? 0x7E9DB0 : 0x3E3936, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x789BC4 : 0x36354A, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x6AA8C8 : 0x38424F, out r, out g, out b);
        }

        private static void PaintBuoy(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.20f : 0.40f;
            smoothness = accent ? 0.60f : 0.45f;
            emit = accent ? 0.55f : 0f;
            if (source == 2)
            {
                Hex(accent ? 0xA8B2B8 : 0x443F3B, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x9EA8D4 : 0x3B3A50, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x9AB8CC : 0x3D4754, out r, out g, out b);
        }

        private static void PaintWreck(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.30f : 0.20f;
            smoothness = accent ? 0.24f : 0.18f;
            emit = 0f;
            if (source == 2)
            {
                Hex(accent ? 0x2C2420 : 0x1C1917, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x262538 : 0x181723, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x242D38 : 0x171C24, out r, out g, out b);
        }

        private static void PaintSpoke(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.35f : 0.25f;
            smoothness = accent ? 0.25f : 0.20f;
            emit = 0f;
            if (source == 2)
            {
                Hex(accent ? 0x2F2723 : 0x1E1B19, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x29283C : 0x1A1926, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x27313D : 0x191F28, out r, out g, out b);
        }

        private static void PaintRig(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.30f : 0.22f;
            smoothness = accent ? 0.22f : 0.16f;
            emit = 0f;
            if (source == 2)
            {
                Hex(accent ? 0x2B221E : 0x1A1715, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x242335 : 0x161520, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x222B36 : 0x151A22, out r, out g, out b);
        }

        private static void PaintMonolith(int source, bool accent, out float r, out float g, out float b, out float metallic, out float smoothness, out float emit)
        {
            metallic = accent ? 0.20f : 0.18f;
            smoothness = accent ? 0.35f : 0.22f;
            emit = accent ? 0.22f : 0f;
            if (source == 2)
            {
                Hex(accent ? 0x3B2B26 : 0x191614, out r, out g, out b);
                return;
            }

            if (source == 3)
            {
                Hex(accent ? 0x302F52 : 0x15141E, out r, out g, out b);
                return;
            }

            Hex(accent ? 0x2D4254 : 0x141920, out r, out g, out b);
        }

        private static void CapEdge(ref float red, ref float green, ref float blue)
        {
            float y = Luma(red, green, blue);
            if (y <= 0.119f || y <= 0.0001f)
            {
                return;
            }

            float scale = 0.119f / y;
            red *= scale;
            green *= scale;
            blue *= scale;
        }

        private static void Darken(ref float red, ref float green, ref float blue, float scale)
        {
            red *= scale;
            green *= scale;
            blue *= scale;
        }

        private static void Hex(int hex, out float red, out float green, out float blue)
        {
            red = ((hex >> 16) & 255) / 255f;
            green = ((hex >> 8) & 255) / 255f;
            blue = (hex & 255) / 255f;
        }

        private static bool NameIn(string[] names, string assetName)
        {
            if (names == null || string.IsNullOrEmpty(assetName))
            {
                return false;
            }

            for (int i = 0; i < names.Length; i++)
            {
                if (assetName.IndexOf(names[i], System.StringComparison.Ordinal) >= 0)
                {
                    return true;
                }
            }

            return false;
        }

        private static bool Near(float a, float b)
        {
            float d = a - b;
            if (d < 0f)
            {
                d = -d;
            }

            return d < 0.002f;
        }
    }
}
