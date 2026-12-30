using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Brief renderer tint via MaterialPropertyBlock. The block that was on the
    /// renderer before the flash is restored, so per-enemy emission survives.
    /// A new flash never snapshots a still-visible flash tint, a longer flash
    /// is not shortened by a later hit, and a phase swap recaptures the dressed
    /// look so WorldGuardian does not stay near white after stagger.
    /// </summary>
    public sealed class MeshHitFlash : MonoBehaviour
    {
        public const float Duration = 0.09f;
        public const float PopSeconds = 0.09f;
        public const float PopPeak = 1.06f;

        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");
        private static readonly Color FlashColor = new Color(1f, 0.96f, 0.92f, 1f);
        private static readonly Color FlashEmission = new Color(1.15f, 1.1f, 1.02f, 1f);
        private static int _activeEnemyFlashes;

        private float _until;
        private float _started;
        private float _seconds;
        private float _lastStart = -999f;
        private bool _counted;
        private Renderer[] _renderers;
        private MaterialPropertyBlock[] _saved;
        private Color[] _baseColor;
        private Color[] _baseEmission;
        private Color _tint = FlashColor;
        private Color _emission = FlashEmission;
        private float _blend = 0.65f;
        private float _boost = 0.80f;
        private MaterialPropertyBlock _flashBlock;
        private Vector3 _baseScale;
        private bool _scaleCaptured;
        private bool _popping;
        private float _popStart;

        public static void Play(Transform target)
        {
            Play(target, FlashColor, Duration);
        }

        public static void Play(Transform target, Color tint, float seconds)
        {
            if (target == null)
            {
                return;
            }

            if (FeelScale.FlashScale(SettingsState.FlashLevelValue) <= 0f)
            {
                return;
            }

            MeshHitFlash flash = target.GetComponent<MeshHitFlash>();
            if (flash == null)
            {
                flash = target.gameObject.AddComponent<MeshHitFlash>();
            }

            flash.Begin(tint, seconds);
        }

        public static void Pop(Transform target)
        {
            if (target == null || SettingsState.ReduceEffectsEnabled)
            {
                return;
            }

            MeshHitFlash flash = target.GetComponent<MeshHitFlash>();
            if (flash == null)
            {
                flash = target.gameObject.AddComponent<MeshHitFlash>();
            }

            flash.BeginPop();
        }

        /// <summary>
        /// Call after materials or active phase parts change. Clears a leftover
        /// flash tint so the dressed look is what gets captured next.
        /// </summary>
        public static bool IsFlashing(Transform target)
        {
            if (target == null)
            {
                return false;
            }

            MeshHitFlash flash = target.GetComponent<MeshHitFlash>();
            return flash != null && flash._until > Time.unscaledTime;
        }

        public static void SyncLook(Transform target)
        {
            if (target == null)
            {
                return;
            }

            MeshHitFlash flash = target.GetComponent<MeshHitFlash>();
            if (flash != null)
            {
                flash.RebindAfterLookChange();
                return;
            }

            ClearBlocks(target);
        }

        public static void ClearBlocks(Transform target)
        {
            if (target == null)
            {
                return;
            }

            Renderer[] renderers = target.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                {
                    renderers[i].SetPropertyBlock(null);
                }
            }
        }

        public void Begin(Color tint, float seconds)
        {
            RestoreIfExpired();
            float now = Time.unscaledTime;
            bool flashing = _until > now;
            if (flashing)
            {
                return;
            }

            if (now - _lastStart < FeelScale.FlashObjectGap)
            {
                return;
            }

            bool playerOrBoss = IsPlayerOrBoss();
            if (!playerOrBoss && _activeEnemyFlashes >= FeelScale.FlashObjectCap)
            {
                return;
            }

            Renderer[] next = GetComponentsInChildren<Renderer>(true);
            bool reduce = SettingsState.ReduceEffectsEnabled;
            float flashScale = FeelScale.FlashScale(SettingsState.FlashLevelValue);
            if (flashScale <= 0f)
            {
                return;
            }

            seconds = EffectScale.MeshSeconds(reduce, seconds);
            bool listChanged = !SameRenderers(_renderers, next);
            _tint = tint;
            _tint.a *= flashScale;
            _emission = tint * EffectScale.MeshEmission(reduce) * flashScale;
            _blend = 0.65f * flashScale;
            _boost = 0.80f * flashScale;
            if (tint.r > 0.7f && tint.g > 0.75f && tint.b > 0.8f && tint.r < 0.85f)
            {
                _blend = 0.50f * flashScale;
                _boost = 0.60f * flashScale;
            }

            if (flashing && listChanged)
            {
                Apply(false);
                _renderers = next;
                Capture();
            }
            else if (!flashing)
            {
                _renderers = next;
                Capture();
            }
            else
            {
                _renderers = next;
            }

            float until = now + seconds;
            if (until > _until)
            {
                _until = until;
            }

            _started = now;
            _seconds = seconds;
            _lastStart = now;
            if (!playerOrBoss && !_counted)
            {
                _activeEnemyFlashes++;
                _counted = true;
            }

            Apply(true);
        }

        public void RebindAfterLookChange()
        {
            bool flashing = _until > Time.unscaledTime;
            if (flashing)
            {
                Apply(false);
            }

            ClearBlocks(transform);
            _renderers = GetComponentsInChildren<Renderer>(true);
            Capture();
            if (flashing)
            {
                Apply(true);
            }
            else
            {
                _until = 0f;
            }
        }

        private void LateUpdate()
        {
            if (_until > 0f && Time.unscaledTime >= _until)
            {
                Apply(false);
                _until = 0f;
                ReleaseCount();
            }
            else if (_until > Time.unscaledTime)
            {
                Apply(true);
            }

            TickPop();
        }

        public void BeginPop()
        {
            if (!_scaleCaptured)
            {
                _baseScale = transform.localScale;
                _scaleCaptured = true;
            }

            _popping = true;
            _popStart = Time.unscaledTime;
        }

        private void TickPop()
        {
            if (!_popping)
            {
                return;
            }

            float t = (Time.unscaledTime - _popStart) / PopSeconds;
            if (t >= 1f)
            {
                transform.localScale = _baseScale;
                _popping = false;
                return;
            }

            float shaped = t < 0.5f ? t / 0.5f : (1f - t) / 0.5f;
            float mul = 1f + ((PopPeak - 1f) * shaped);
            transform.localScale = _baseScale * mul;
        }

        private void OnDisable()
        {
            Apply(false);
            _until = 0f;
            ReleaseCount();
            if (_popping && _scaleCaptured)
            {
                transform.localScale = _baseScale;
            }

            _popping = false;
        }

        private void RestoreIfExpired()
        {
            if (_until > 0f && Time.unscaledTime >= _until)
            {
                Apply(false);
                _until = 0f;
                ReleaseCount();
            }
        }

        private void Capture()
        {
            if (_renderers == null)
            {
                return;
            }

            _saved = new MaterialPropertyBlock[_renderers.Length];
            _baseColor = new Color[_renderers.Length];
            _baseEmission = new Color[_renderers.Length];
            for (int i = 0; i < _renderers.Length; i++)
            {
                MaterialPropertyBlock saved = new MaterialPropertyBlock();
                Color albedo = Color.white;
                Color emit = Color.black;
                if (_renderers[i] != null)
                {
                    _renderers[i].GetPropertyBlock(saved);
                    Material shared = _renderers[i].sharedMaterial;
                    if (shared != null)
                    {
                        if (shared.HasProperty(ColorId))
                        {
                            albedo = shared.GetColor(ColorId);
                        }

                        if (shared.HasProperty(EmissionId))
                        {
                            emit = shared.GetColor(EmissionId);
                        }
                    }
                }

                _saved[i] = saved;
                _baseColor[i] = albedo;
                _baseEmission[i] = emit;
            }
        }

        private void Apply(bool flashing)
        {
            if (_renderers == null)
            {
                return;
            }

            if (flashing && _flashBlock == null)
            {
                _flashBlock = new MaterialPropertyBlock();
            }

            float envelope = 1f;
            if (flashing && _seconds > 0.0001f)
            {
                float u = (Time.unscaledTime - _started) / _seconds;
                if (u < 0f)
                {
                    u = 0f;
                }

                if (u > 1f)
                {
                    u = 1f;
                }

                envelope = u <= 0f ? 1f : (1f - u) * (1f - u);
            }

            for (int i = 0; i < _renderers.Length; i++)
            {
                if (_renderers[i] == null)
                {
                    continue;
                }

                if (flashing)
                {
                    Color baseAlbedo = Color.white;
                    Color baseEmit = Color.black;
                    if (_baseColor != null && i < _baseColor.Length)
                    {
                        baseAlbedo = _baseColor[i];
                    }

                    if (_baseEmission != null && i < _baseEmission.Length)
                    {
                        baseEmit = _baseEmission[i];
                    }

                    Color albedo = Color.Lerp(baseAlbedo, _tint, _blend * envelope);
                    Color emit = AddColor(baseEmit, ScaleColor(_emission, _boost * envelope));
                    _flashBlock.Clear();
                    if (_saved != null && i < _saved.Length && _saved[i] != null)
                    {
                        _renderers[i].GetPropertyBlock(_flashBlock);
                    }

                    _flashBlock.SetColor(ColorId, albedo);
                    _flashBlock.SetColor(EmissionId, emit);
                    _renderers[i].SetPropertyBlock(_flashBlock);
                }
                else if (BossHull())
                {
                    // Drop any _Color override so the dressed gunmetal material shows.
                    _renderers[i].SetPropertyBlock(null);
                }
                else if (_saved != null && i < _saved.Length && _saved[i] != null)
                {
                    _renderers[i].SetPropertyBlock(_saved[i]);
                }
                else
                {
                    _renderers[i].SetPropertyBlock(null);
                }
            }
        }

        private static Color ScaleColor(Color color, float scale)
        {
            return new Color(color.r * scale, color.g * scale, color.b * scale, color.a);
        }

        private static Color AddColor(Color left, Color right)
        {
            return new Color(left.r + right.r, left.g + right.g, left.b + right.b, left.a);
        }

        private bool BossHull()
        {
            EnemySeeker seeker = GetComponent<EnemySeeker>();
            return seeker != null && seeker.IsBoss;
        }

        private bool IsPlayerOrBoss()
        {
            if (GetComponent<ShipHealth>() != null)
            {
                return true;
            }

            return BossHull();
        }

        private void ReleaseCount()
        {
            if (!_counted)
            {
                return;
            }

            _counted = false;
            if (_activeEnemyFlashes > 0)
            {
                _activeEnemyFlashes--;
            }
        }

        private static bool SameRenderers(Renderer[] left, Renderer[] right)
        {
            if (left == right)
            {
                return true;
            }

            if (left == null || right == null || left.Length != right.Length)
            {
                return false;
            }

            for (int i = 0; i < left.Length; i++)
            {
                if (left[i] != right[i])
                {
                    return false;
                }
            }

            return true;
        }
    }
}
