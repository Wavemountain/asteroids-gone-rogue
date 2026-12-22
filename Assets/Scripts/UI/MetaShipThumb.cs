using UnityEngine;
using UnityEngine.UI;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// One RenderTexture portrait of a catalog hull (Arrow, Dart, or Anvil)
    /// for an unlock tile. The studio sits off the arena on its own layer so
    /// the hangar preview camera cannot see it. A missing FBX leaves the
    /// portrait empty and the tile shows the existing "model missing" line.
    /// </summary>
    public sealed class MetaShipThumb : MonoBehaviour
    {
        public const int PreviewLayer = 10;
        public const int TextureSize = 256;
        public const float ModelSpan = 2.4f;
        public const float SpinDegrees = 14f;
        public const float BandMinX = 0.08f;
        public const float BandMaxX = 0.92f;
        public const float BandMinY = 0.46f;
        public const float BandMaxY = 0.96f;
        // 16:9 fallback: cell 0.13 x 0.12 of a 1920x1080 canvas. The portrait
        // band is wider than it is tall, so a square RawImage is letterboxed
        // in that band and the RenderTexture stays square.
        public const float FallbackSquareMinX = 0.3702f;
        public const float FallbackSquareMaxX = 0.6298f;

        private static readonly Vector3 CameraLocal = new Vector3(0.85f, 1.35f, -3.6f);
        private static readonly Vector3 LookLocal = new Vector3(0f, 0.12f, 0.15f);

        private RawImage _portrait;
        private Camera _camera;
        private RenderTexture _target;
        private Light _key;
        private GameObject _visual;
        private int _shownId = -1;
        private int _slot;
        private int _targetWidth;
        private int _targetHeight;

        public RawImage Portrait
        {
            get { return _portrait; }
        }

        public bool HasModel
        {
            get { return _visual != null; }
        }

        public void SetLive(bool live)
        {
            enabled = live;
            if (live)
            {
                FitPortrait();
                RenderNow();
            }
        }

        public void Bind(RawImage portrait, int slot)
        {
            _portrait = portrait;
            _slot = slot;
            if (_slot < 0)
            {
                _slot = 0;
            }

            transform.position = new Vector3(_slot * 48f, -600f, -800f);
            transform.rotation = Quaternion.identity;
            FitPortrait();
            EnsureRig();
            if (_portrait != null)
            {
                _portrait.texture = _target;
                _portrait.raycastTarget = false;
            }
        }

        /// <summary>
        /// Sizes the RawImage to a square inside the tile portrait band so
        /// the square RenderTexture is not stretched across the wide slot.
        /// </summary>
        public void FitPortrait()
        {
            if (_portrait == null)
            {
                return;
            }

            RectTransform rect = _portrait.rectTransform;
            RectTransform parent = rect.parent as RectTransform;
            float minX = FallbackSquareMinX;
            float maxX = FallbackSquareMaxX;
            float minY = BandMinY;
            float maxY = BandMaxY;
            if (parent != null && parent.rect.width > 1f && parent.rect.height > 1f)
            {
                float cellW = parent.rect.width;
                float cellH = parent.rect.height;
                float bandW = (BandMaxX - BandMinX) * cellW;
                float bandH = (BandMaxY - BandMinY) * cellH;
                float side = bandW < bandH ? bandW : bandH;
                float sideX = side / cellW;
                float sideY = side / cellH;
                float midX = (BandMinX + BandMaxX) * 0.5f;
                float midY = (BandMinY + BandMaxY) * 0.5f;
                minX = midX - (sideX * 0.5f);
                maxX = midX + (sideX * 0.5f);
                minY = midY - (sideY * 0.5f);
                maxY = midY + (sideY * 0.5f);
            }

            rect.anchorMin = new Vector2(minX, minY);
            rect.anchorMax = new Vector2(maxX, maxY);
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            EnsureTarget(TextureSize, TextureSize);
        }

        /// <summary>
        /// Shows <paramref name="shipId"/> via <see cref="ShipCatalog"/>.
        /// Returns false when that hull's FBX cannot be instantiated.
        /// </summary>
        public bool Show(int shipId)
        {
            int id = shipId;
            if (id < ShipCatalog.Arrow || id > ShipCatalog.Anvil)
            {
                id = ShipCatalog.Arrow;
            }

            if (_shownId == id && _visual != null)
            {
                return true;
            }

            ClearVisual();
            _shownId = id;
            EnsureRig();
            string file = ShipCatalog.FileName(id);
            GameObject instance;
            bool present = ArtImport.TryInstantiate(file, transform, null, null, out instance);
            if (!present || instance == null)
            {
                ClearVisual();
                ApplyPortrait(false);
                return false;
            }

            _visual = instance;
            SetLayer(_visual, PreviewLayer);
            Fit(_visual, ModelSpan);
            _visual.transform.localRotation = Quaternion.Euler(10f, -36f, 0f);
            ApplyPortrait(true);
            IsolateFromWorldCameras();
            RenderNow();
            return true;
        }

        private void LateUpdate()
        {
            if (_visual == null)
            {
                return;
            }

            if (!SettingsState.ReduceEffectsEnabled)
            {
                _visual.transform.Rotate(0f, SpinDegrees * Time.unscaledDeltaTime, 0f, Space.Self);
            }

            IsolateFromWorldCameras();
            FitPortrait();
            RenderNow();
        }

        private void OnDestroy()
        {
            ClearVisual();
            if (_camera != null)
            {
                _camera.targetTexture = null;
            }

            if (_target != null)
            {
                _target.Release();
                Destroy(_target);
                _target = null;
            }
        }

        private void EnsureRig()
        {
            if (_camera == null)
            {
                GameObject camObject = new GameObject("MetaShipThumbCamera");
                camObject.transform.SetParent(transform, false);
                camObject.transform.localPosition = CameraLocal;
                camObject.transform.localRotation = Quaternion.LookRotation(LookLocal - CameraLocal);
                _camera = camObject.AddComponent<Camera>();
                _camera.clearFlags = CameraClearFlags.SolidColor;
                _camera.backgroundColor = new Color(0.078f, 0.110f, 0.157f, 1f);
                _camera.fieldOfView = 28f;
                _camera.nearClipPlane = 0.05f;
                _camera.farClipPlane = 24f;
                _camera.cullingMask = 1 << PreviewLayer;
                _camera.allowHDR = false;
                _camera.allowMSAA = false;
                _camera.stereoTargetEye = StereoTargetEyeMask.None;
                _camera.enabled = false;
                SetLayer(camObject, PreviewLayer);
            }

            EnsureTarget(TextureSize, TextureSize);
            _camera.targetTexture = _target;
            if (_portrait != null)
            {
                _portrait.texture = _target;
            }

            if (_key == null)
            {
                GameObject lightObject = new GameObject("MetaShipThumbKey");
                lightObject.transform.SetParent(transform, false);
                lightObject.transform.localRotation = Quaternion.Euler(38f, -28f, 0f);
                _key = lightObject.AddComponent<Light>();
                _key.type = LightType.Directional;
                _key.intensity = 1.2f;
                _key.color = new Color(1f, 0.96f, 0.9f);
                _key.cullingMask = 1 << PreviewLayer;
                _key.shadows = LightShadows.None;
            }
        }

        private void EnsureTarget(int width, int height)
        {
            if (width < 8)
            {
                width = 8;
            }

            if (height < 8)
            {
                height = 8;
            }

            if (_target != null && _targetWidth == width && _targetHeight == height)
            {
                if (_portrait != null)
                {
                    _portrait.texture = _target;
                }

                return;
            }

            if (_camera != null)
            {
                _camera.targetTexture = null;
            }

            if (_target != null)
            {
                _target.Release();
                Destroy(_target);
                _target = null;
            }

            _targetWidth = width;
            _targetHeight = height;
            _target = new RenderTexture(width, height, 16, RenderTextureFormat.ARGB32);
            _target.name = "MetaShipThumbRT" + _slot;
            _target.antiAliasing = 1;
            _target.useMipMap = false;
            _target.Create();
            if (_portrait != null)
            {
                _portrait.texture = _target;
            }
        }

        private void ApplyPortrait(bool visible)
        {
            if (_portrait == null)
            {
                return;
            }

            _portrait.texture = _target;
            _portrait.enabled = visible;
        }

        private void RenderNow()
        {
            if (_camera == null || _target == null || _visual == null)
            {
                return;
            }

            _camera.targetTexture = _target;
            _camera.Render();
        }

        private void ClearVisual()
        {
            if (_visual != null)
            {
                Destroy(_visual);
                _visual = null;
            }
        }

        private void IsolateFromWorldCameras()
        {
            int bit = 1 << PreviewLayer;
            Camera[] cameras = Camera.allCameras;
            for (int index = 0; index < cameras.Length; index++)
            {
                Camera world = cameras[index];
                if (world == null || world == _camera)
                {
                    continue;
                }

                int mask = world.cullingMask;
                if ((mask & bit) == 0)
                {
                    continue;
                }

                world.cullingMask = mask & ~bit;
            }
        }

        private static void Fit(GameObject root, float span)
        {
            if (root == null)
            {
                return;
            }

            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers == null || renderers.Length == 0)
            {
                return;
            }

            Bounds bounds = FirstBounds(renderers);
            float extent = Mathf.Max(bounds.size.x, Mathf.Max(bounds.size.y, bounds.size.z));
            if (extent < 0.0001f)
            {
                return;
            }

            root.transform.localScale = Vector3.one * (span / extent);
            bounds = FirstBounds(renderers);
            Transform parent = root.transform.parent;
            Vector3 origin = parent != null ? parent.position : Vector3.zero;
            root.transform.position += origin - bounds.center;
        }

        private static Bounds FirstBounds(Renderer[] renderers)
        {
            Bounds bounds = new Bounds(Vector3.zero, Vector3.zero);
            bool any = false;
            for (int index = 0; index < renderers.Length; index++)
            {
                Renderer renderer = renderers[index];
                if (renderer == null)
                {
                    continue;
                }

                if (!any)
                {
                    bounds = renderer.bounds;
                    any = true;
                }
                else
                {
                    bounds.Encapsulate(renderer.bounds);
                }
            }

            return bounds;
        }

        private static void SetLayer(GameObject root, int layer)
        {
            if (root == null)
            {
                return;
            }

            root.layer = layer;
            Transform[] children = root.GetComponentsInChildren<Transform>(true);
            for (int index = 0; index < children.Length; index++)
            {
                children[index].gameObject.layer = layer;
            }
        }
    }
}
