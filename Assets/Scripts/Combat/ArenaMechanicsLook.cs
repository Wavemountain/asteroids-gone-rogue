using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Stage 2 hazard paint. Amber player cue, crimson hazard, steel accent.
    /// Lit Standard so floor marks stay readable without neon bloom.
    /// </summary>
    public static class ArenaMechanicsLook
    {
        public static readonly Color Amber = new Color(0xD4 / 255f, 0xA0 / 255f, 0x4A / 255f, 1f);
        public static readonly Color Crimson = new Color(0xC2 / 255f, 0x45 / 255f, 0x3A / 255f, 1f);
        public static readonly Color Steel = new Color(0x6A / 255f, 0xA8 / 255f, 0xC8 / 255f, 1f);
        public static readonly Color Body = new Color(74f / 255f, 84f / 255f, 99f / 255f, 1f);

        public const float FloorRingAlpha = 0.72f;
        public const float FloorFillAlpha = 0.15f;
        public const float FuelFillAlpha = 0.48f;
        public static readonly Color FuelFill = new Color(0.10f, 0.03f, 0.05f, 1f);

        public static Material MakeFloorRing(string name, Color tint)
        {
            Shader shader = Shader.Find("AGR/FloorRing");
            if (shader == null)
            {
                shader = Shader.Find("Unlit/Transparent");
            }

            if (shader == null)
            {
                shader = Shader.Find("Sprites/Default");
            }

            Material material = new Material(shader);
            material.name = name;
            Color color = tint;
            color.a = 1f;
            material.color = color;
            if (material.HasProperty("_Color"))
            {
                material.SetColor("_Color", color);
            }

            if (material.HasProperty("_FillColor"))
            {
                material.SetColor("_FillColor", color);
            }

            if (material.HasProperty("_RingAlpha"))
            {
                material.SetFloat("_RingAlpha", FloorRingAlpha);
            }

            if (material.HasProperty("_FillAlpha"))
            {
                material.SetFloat("_FillAlpha", FloorFillAlpha);
            }

            if (material.HasProperty("_RingInner"))
            {
                material.SetFloat("_RingInner", 0.86f);
            }

            if (material.HasProperty("_ZWrite"))
            {
                material.SetInt("_ZWrite", 0);
            }

            material.renderQueue = 3000;
            return material;
        }

        public static void PaintFuelFill(Material material)
        {
            if (material == null)
            {
                return;
            }

            if (material.HasProperty("_FillColor"))
            {
                material.SetColor("_FillColor", FuelFill);
            }

            if (material.HasProperty("_FillAlpha"))
            {
                material.SetFloat("_FillAlpha", FuelFillAlpha);
            }
        }

        public static Material MakeLit(string name, Color albedo, Color emit, float emitScale)
        {
            Shader shader = Shader.Find("Standard");
            if (shader == null)
            {
                shader = Shader.Find("Diffuse");
            }

            Material material = new Material(shader);
            material.name = name;
            material.color = albedo;
            if (material.HasProperty("_Metallic"))
            {
                material.SetFloat("_Metallic", 0.08f);
            }

            if (material.HasProperty("_Glossiness"))
            {
                material.SetFloat("_Glossiness", 0.22f);
            }

            if (material.HasProperty("_EmissionColor"))
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", emit * emitScale);
            }

            material.renderQueue = 2450;
            return material;
        }

        public static GameObject Primitive(
            PrimitiveType type,
            string name,
            Transform parent,
            Material material,
            Vector3 localPosition,
            Vector3 localScale,
            Quaternion localRotation)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPosition;
            go.transform.localScale = localScale;
            go.transform.localRotation = localRotation;
            Collider collider = go.GetComponent<Collider>();
            if (collider != null)
            {
                Object.Destroy(collider);
            }

            Renderer renderer = go.GetComponent<Renderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = material;
            }

            return go;
        }
    }
}
