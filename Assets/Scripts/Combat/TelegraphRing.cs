using UnityEngine;

namespace AsteroidsGoneRogue
{
    public enum TelegraphShape
    {
        Ring = 0,
        Wedge = 1,
        Spokes = 2,
        DoubleRing = 3,
        ShrinkRing = 4
    }

    /// <summary>
    /// Short-lived floor ring. Emission fades with alpha so the ring does not pop.
    /// Shape cues (wedge, spokes, double ring) stay readable without colour.
    /// </summary>
    public sealed class TelegraphRing : MonoBehaviour
    {
        Color _color = Color.cyan;
        float _until;
        float _life = 0.55f;
        Transform _mesh;
        Transform _extra;
        Material _mat;
        TelegraphShape _shape = TelegraphShape.Ring;
        bool _rise;
        float _born;

        public void Play(Color color, float seconds)
        {
            Play(color, seconds, TelegraphShape.Ring, Vector3.forward, false);
        }

        public void Play(Color color, float seconds, TelegraphShape shape, Vector3 forward)
        {
            Play(color, seconds, shape, forward, false);
        }

        public void Play(Color color, float seconds, TelegraphShape shape, Vector3 forward, bool rise)
        {
            _color = color;
            _shape = shape;
            _rise = rise;
            _life = Mathf.Max(0.12f, seconds);
            _born = Time.time;
            _until = Time.time + _life;
            if (forward.sqrMagnitude > 0.01f)
            {
                transform.rotation = Quaternion.LookRotation(forward, Vector3.up);
            }

            EnsureMesh();
        }

        void Update()
        {
            if (_mesh == null)
            {
                return;
            }

            float remain = _until - Time.time;
            if (remain <= 0f)
            {
                Destroy(gameObject);
                return;
            }

            float t = 1f - Mathf.Clamp01(remain / _life);
            float alphaGate;
            int pulseScale;
            bool reduce = SettingsState.ReduceEffectsEnabled;
            EffectScale.Telegraph(reduce, t, _life, out alphaGate, out pulseScale);
            if (_rise)
            {
                alphaGate = TelegraphLook.RiseAlpha(t, reduce);
            }

            float scale = pulseScale != 0 ? Mathf.Lerp(0.7f, 3.4f, t) : 1.8f;
            if (_shape == TelegraphShape.ShrinkRing)
            {
                scale = pulseScale != 0 ? Mathf.Lerp(3.4f, 0.85f, t) : 1.8f;
            }

            _mesh.localScale = new Vector3(scale, 0.04f, scale);
            Transform outline = transform.Find("TelegraphOutline");
            if (outline != null)
            {
                outline.localScale = new Vector3(scale * 1.08f, 0.03f, scale * 1.08f);
            }
            if (_extra != null)
            {
                if (_shape == TelegraphShape.DoubleRing)
                {
                    float inner = _rise ? Mathf.Lerp(scale * 0.92f, scale * 0.28f, t) : scale * 0.62f;
                    _extra.localScale = new Vector3(inner, 0.035f, inner);
                }
                else if (_shape == TelegraphShape.Wedge)
                {
                    _extra.localScale = new Vector3(scale * 0.22f, 0.05f, scale * 0.48f);
                    _extra.localPosition = new Vector3(0f, 0.08f, scale * 0.22f);
                }
                else if (_shape == TelegraphShape.Spokes)
                {
                    _extra.localScale = new Vector3(scale, 0.04f, scale);
                }
            }

            if (_mat != null)
            {
                float alpha = alphaGate;
                _mat.color = new Color(_color.r, _color.g, _color.b, alpha);
                _mat.SetColor("_EmissionColor", new Color(_color.r * alpha, _color.g * alpha, _color.b * alpha, 1f));
            }
        }

        void EnsureMesh()
        {
            if (_mesh != null)
            {
                return;
            }

            GameObject ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "RingMesh";
            ring.transform.SetParent(transform, false);
            ring.transform.localPosition = Vector3.zero;
            Collider collider = ring.GetComponent<Collider>();
            if (collider != null)
            {
                Destroy(collider);
            }

            _mesh = ring.transform;
            Renderer renderer = ring.GetComponent<Renderer>();
            Shader shader = Shader.Find("Standard");
            if (shader != null)
            {
                _mat = new Material(shader);
            }
            else
            {
                _mat = new Material(renderer.sharedMaterial);
            }

            _mat.name = "Mat_TelegraphRing";
            _mat.SetFloat("_Mode", 3f);
            _mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            _mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            _mat.SetInt("_ZWrite", 0);
            _mat.EnableKeyword("_ALPHABLEND_ON");
            _mat.EnableKeyword("_EMISSION");
            _mat.renderQueue = TelegraphLook.RenderQueue;
            renderer.sharedMaterial = _mat;
            BuildShape();
            BuildOutline();
        }

        void BuildShape()
        {
            if (_shape == TelegraphShape.DoubleRing)
            {
                _extra = MakePrimitive(PrimitiveType.Cylinder, "DoubleRing", Vector3.zero, new Vector3(0.62f, 0.8f, 0.62f));
            }
            else if (_shape == TelegraphShape.ShrinkRing)
            {
                _extra = MakePrimitive(PrimitiveType.Cube, "TelegraphCharge", new Vector3(0f, 0.08f, 1.1f), new Vector3(0.12f, 0.8f, 1.6f));
            }
            else if (_shape == TelegraphShape.Wedge)
            {
                _extra = MakePrimitive(PrimitiveType.Cube, "AimWedge", new Vector3(0f, 0.08f, 0.35f), new Vector3(0.22f, 1.2f, 0.48f));
            }
            else if (_shape == TelegraphShape.Spokes)
            {
                GameObject hub = new GameObject("Spokes");
                hub.transform.SetParent(transform, false);
                _extra = hub.transform;
                for (int spoke = 0; spoke < 8; spoke++)
                {
                    float angle = spoke * 45f;
                    Quaternion yaw = Quaternion.Euler(0f, angle, 0f);
                    GameObject bar = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    bar.name = "Spoke";
                    bar.transform.SetParent(_extra, false);
                    bar.transform.localRotation = yaw;
                    bar.transform.localPosition = yaw * new Vector3(0f, 0.06f, 0.72f);
                    bar.transform.localScale = new Vector3(0.06f, 0.5f, 0.42f);
                    Collider spokeCollider = bar.GetComponent<Collider>();
                    if (spokeCollider != null)
                    {
                        Destroy(spokeCollider);
                    }

                    Renderer spokeRenderer = bar.GetComponent<Renderer>();
                    if (spokeRenderer != null)
                    {
                        spokeRenderer.sharedMaterial = _mat;
                    }
                }
            }
        }

        Transform MakePrimitive(PrimitiveType kind, string primitiveName, Vector3 localPos, Vector3 localScale)
        {
            GameObject piece = GameObject.CreatePrimitive(kind);
            piece.name = primitiveName;
            piece.transform.SetParent(transform, false);
            piece.transform.localPosition = localPos;
            piece.transform.localScale = localScale;
            Collider pieceCollider = piece.GetComponent<Collider>();
            if (pieceCollider != null)
            {
                Destroy(pieceCollider);
            }

            Renderer pieceRenderer = piece.GetComponent<Renderer>();
            if (pieceRenderer != null)
            {
                pieceRenderer.sharedMaterial = _mat;
            }

            return piece.transform;
        }

        void BuildOutline()
        {
            GameObject outline = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            outline.name = "TelegraphOutline";
            outline.transform.SetParent(transform, false);
            outline.transform.localPosition = new Vector3(0f, -0.01f, 0f);
            outline.transform.localScale = new Vector3(1.08f, 0.03f, 1.08f);
            Collider collider = outline.GetComponent<Collider>();
            if (collider != null)
            {
                Destroy(collider);
            }

            Renderer renderer = outline.GetComponent<Renderer>();
            Shader shader = Shader.Find("Standard");
            if (renderer == null || shader == null)
            {
                return;
            }

            Material mat = new Material(shader);
            mat.name = "Mat_TelegraphOutline";
            Color dark = new Color(0x17 / 255f, 0x1A / 255f, 0x20 / 255f, 0.85f);
            mat.color = dark;
            mat.SetFloat("_Mode", 3f);
            mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            mat.SetInt("_ZWrite", 0);
            mat.EnableKeyword("_ALPHABLEND_ON");
            mat.renderQueue = TelegraphLook.RenderQueue - 1;
            renderer.sharedMaterial = mat;
        }
    }

    /// <summary>
    /// Thin Danger line for the sniper and gunner wind-up. Softer than the boss ring.
    /// </summary>
    public sealed class TelegraphLaser : MonoBehaviour
    {
        Transform _mesh;
        Material _mat;
        float _until;
        float _life;
        float _born;
        Color _color = Color.white;

        public void Show(Vector3 from, Vector3 to, Color color, float alpha, float seconds)
        {
            _life = Mathf.Max(0.05f, seconds);
            _born = Time.time;
            _until = _born + _life;
            _color = color;
            EnsureMesh();
            Vector3 delta = to - from;
            delta.y = 0f;
            if (delta.sqrMagnitude < 0.04f)
            {
                delta = Vector3.forward;
            }

            float length = delta.magnitude;
            transform.position = from + delta.normalized * (length * 0.5f);
            transform.rotation = Quaternion.LookRotation(delta.normalized, Vector3.up);
            _length = length;
            Paint(0f);
        }

        float _length = 1f;

        void Update()
        {
            if (Time.time >= _until)
            {
                Destroy(gameObject);
                return;
            }

            float u = _life <= 0.0001f ? 1f : (Time.time - _born) / _life;
            Paint(u);
        }

        void Paint(float u)
        {
            float bright = TelegraphLook.LaserBrightness(u);
            float width = TelegraphLook.LaserThickness(u);
            if (_mesh != null)
            {
                _mesh.localScale = new Vector3(width, 0.02f, _length);
            }

            Transform outline = transform.Find("TelegraphOutline");
            if (outline != null)
            {
                outline.localScale = new Vector3(width + TelegraphLook.OutlinePad, 0.018f, _length);
            }

            if (_mat != null)
            {
                _mat.color = new Color(_color.r, _color.g, _color.b, bright);
                _mat.SetColor("_EmissionColor", new Color(_color.r * bright, _color.g * bright, _color.b * bright, 1f));
            }
        }

        void EnsureMesh()
        {
            if (_mesh != null)
            {
                return;
            }

            GameObject bar = GameObject.CreatePrimitive(PrimitiveType.Cube);
            bar.name = "LaserMesh";
            bar.transform.SetParent(transform, false);
            Collider collider = bar.GetComponent<Collider>();
            if (collider != null)
            {
                Destroy(collider);
            }

            _mesh = bar.transform;
            Renderer renderer = bar.GetComponent<Renderer>();
            Shader shader = Shader.Find("Standard");
            if (shader != null)
            {
                _mat = new Material(shader);
            }
            else if (renderer != null && renderer.sharedMaterial != null)
            {
                _mat = new Material(renderer.sharedMaterial);
            }

            if (_mat == null)
            {
                return;
            }

            _mat.name = "Mat_TelegraphLaser";
            _mat.SetFloat("_Mode", 3f);
            _mat.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            _mat.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            _mat.SetInt("_ZWrite", 0);
            _mat.EnableKeyword("_ALPHABLEND_ON");
            _mat.EnableKeyword("_EMISSION");
            _mat.renderQueue = TelegraphLook.RenderQueue;
            if (renderer != null)
            {
                renderer.sharedMaterial = _mat;
            }

            GameObject outline = GameObject.CreatePrimitive(PrimitiveType.Cube);
            outline.name = "TelegraphOutline";
            outline.transform.SetParent(transform, false);
            outline.transform.localScale = new Vector3(TelegraphLook.LaserWidth + TelegraphLook.OutlinePad, 0.018f, 1f);
            Collider outlineCollider = outline.GetComponent<Collider>();
            if (outlineCollider != null)
            {
                Destroy(outlineCollider);
            }

            Renderer outlineRenderer = outline.GetComponent<Renderer>();
            if (outlineRenderer != null)
            {
                Material dark = new Material(_mat);
                dark.name = "Mat_TelegraphOutline";
                dark.color = new Color(0x17 / 255f, 0x1A / 255f, 0x20 / 255f, 0.9f);
                dark.renderQueue = TelegraphLook.RenderQueue - 1;
                outlineRenderer.sharedMaterial = dark;
            }
        }
    }
}
