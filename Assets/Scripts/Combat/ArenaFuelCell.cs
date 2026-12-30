using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 1 fuel cell. Two hits detonate. Nearby cells chain after 0.20 s.
    /// </summary>
    public sealed class ArenaFuelCell : MonoBehaviour, IDamageable
    {
        private int _hp = ArenaFuelCellRules.HitPoints;
        private bool _dead;
        private bool _armed;
        private float _detonateAt;
        private MeshRenderer[] _renderers;
        private MaterialPropertyBlock _block;
        private Transform _warn;

        public bool Live
        {
            get { return !_dead; }
        }

        public void Bind(Transform warn)
        {
            _warn = warn;
            _renderers = GetComponentsInChildren<MeshRenderer>();
            _block = new MaterialPropertyBlock();
            Paint(false);
        }

        public void ApplyDamage(int amount)
        {
            if (_dead || amount <= 0)
            {
                return;
            }

            _hp -= amount;
            Paint(true);
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayHit();
            }

            if (_hp > 0)
            {
                return;
            }

            Arm(0f);
        }

        public void Arm(float delay)
        {
            if (_dead || _armed)
            {
                return;
            }

            _armed = true;
            _detonateAt = Time.time + (delay < 0f ? 0f : delay);
        }

        private void Update()
        {
            if (_dead)
            {
                return;
            }

            if (_warn != null)
            {
                float pulse = 0.92f + (0.08f * Mathf.Sin(Time.time * 4.2f));
                _warn.localScale = new Vector3(
                    ArenaFuelCellRules.ExplosionRadius * 2f * pulse,
                    ArenaFuelCellRules.ExplosionRadius * 2f * pulse,
                    1f);
            }

            if (_armed && Time.time >= _detonateAt)
            {
                Detonate();
            }
        }

        private void Detonate()
        {
            if (_dead)
            {
                return;
            }

            _dead = true;
            Vector3 origin = transform.position;
            ArenaMechanicsDirector.NotifyCellDetonated(this, origin);
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayExplosion();
            }

            VfxKit.Explode(origin, VfxBudget.Large, SettingsState.ReduceEffectsEnabled);
            PostStack.BeginWaveBloom();
            Destroy(gameObject);
        }

        private void Paint(bool hit)
        {
            if (_renderers == null || _block == null)
            {
                return;
            }

            Color emit = hit ? ArenaMechanicsLook.WarmWhite : ArenaMechanicsLook.Crimson;
            for (int i = 0; i < _renderers.Length; i++)
            {
                if (_renderers[i] == null)
                {
                    continue;
                }

                if (_warn != null && _renderers[i].transform == _warn)
                {
                    continue;
                }

                _renderers[i].GetPropertyBlock(_block);
                _block.SetColor("_EmissionColor", emit * (hit ? 0.85f : 0.45f));
                _renderers[i].SetPropertyBlock(_block);
            }
        }
    }
}
