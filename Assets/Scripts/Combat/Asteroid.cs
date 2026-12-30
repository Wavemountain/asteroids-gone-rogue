using UnityEngine;

namespace AsteroidsGoneRogue
{
    public enum AsteroidSize
    {
        Large,
        Small
    }

    public sealed class Asteroid : MonoBehaviour, IDamageable, IThreat
    {
        public const int LargeHits = 2;
        public const int SmallHits = 1;
        public const int ShardsOnSplit = 3;

        private AsteroidSize _size;
        private int _hits;
        private WaveManager _waves;
        private ContentFactory _factory;
        private bool _dead;
        private Rigidbody _body;

        public AsteroidSize Size
        {
            get { return _size; }
        }

        public int HitsRemaining
        {
            get { return _dead ? 0 : _hits; }
        }

        public void Initialize(AsteroidSize size, WaveManager waves, ContentFactory factory, Vector3 drift)
        {
            _size = size;
            _waves = waves;
            _factory = factory;
            int rockHits = size == AsteroidSize.Large ? LargeHits : SmallHits;
            _hits = MutatorRules.ScaleRockHits(rockHits, MutatorRuntime.Mask);
            if (waves != null && waves.Modifier == WaveModifierKind.ShieldedAsteroids)
            {
                _hits += size == AsteroidSize.Large
                    ? WaveModifier.ShieldedLargeBonus
                    : WaveModifier.ShieldedSmallBonus;
            }
            _dead = false;

            _body = GetComponent<Rigidbody>();
            if (_body != null && !_body.isKinematic)
            {
                drift.y = 0f;
                _body.linearVelocity = drift;
                _body.angularVelocity = Random.insideUnitSphere * 1.6f;
            }

            KeepInPlay();
        }

        private void FixedUpdate()
        {
            if (_dead)
            {
                return;
            }

            KeepInPlay();
            float radius = _size == AsteroidSize.Large ? 2.4f : 0.9f;
            ArenaMechanicsDirector.PushOut(transform, radius);
        }

        private void LateUpdate()
        {
            ContactBlob.Attach(transform);
            if (_dead)
            {
                return;
            }

            ClampToPlayPlane();
        }

        public void KeepInPlay()
        {
            ClampToPlayPlane();
            WrapIfOutsideArena();
        }

        public void ClampToPlayPlane()
        {
            Vector3 pos = _body != null ? _body.position : transform.position;
            float y = ArenaWrap.ClampY(pos.y);
            bool moved = Mathf.Abs(pos.y - y) > 0.01f;
            pos.y = y;
            if (_body != null)
            {
                Vector3 vel = _body.linearVelocity;
                if (Mathf.Abs(vel.y) > 0.001f)
                {
                    vel.y = 0f;
                    if (!_body.isKinematic)
                    {
                        _body.linearVelocity = vel;
                    }

                    moved = true;
                }

                if (moved || ArenaWrap.IsInvalidY(pos.y))
                {
                    _body.position = pos;
                }
            }
            else if (moved)
            {
                transform.position = pos;
            }
        }

        public void WrapIfOutsideArena()
        {
            Vector3 pos = _body != null ? _body.position : transform.position;
            if (ArenaWrap.IsInvalidXz(pos.x, pos.z))
            {
                ClampToPlayPlane();
                return;
            }

            Vector3 vel = _body != null ? _body.linearVelocity : Vector3.zero;
            float ox;
            float oz;
            float ovx;
            float ovz;
            if (!ArenaEdge.TryReflect(
                ArenaShapeCatalog.Active,
                pos.x,
                pos.z,
                vel.x,
                vel.z,
                out ox,
                out oz,
                out ovx,
                out ovz))
            {
                ClampToPlayPlane();
                return;
            }

            Vector3 wrapped = new Vector3(ox, ArenaWrap.PlayY, oz);
            if (_body != null)
            {
                _body.position = wrapped;
                vel.x = ovx;
                vel.y = 0f;
                vel.z = ovz;
                if (!_body.isKinematic)
                {
                    _body.linearVelocity = vel;
                }
            }

            transform.position = wrapped;
        }

        public void ApplyDamage(int amount)
        {
            if (_dead || amount <= 0)
            {
                return;
            }

            _hits -= amount;
            if (_hits > 0)
            {
                CombatJuice.ThreatDamaged(transform, false);
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayHitLayered(EnemyKind.Mid01, true);
                }

                return;
            }

            Die();
        }

        public void Despawn()
        {
            if (this != null)
            {
                Destroy(gameObject);
            }
        }

        private void Die()
        {
            _dead = true;
            int score = _size == AsteroidSize.Large ? ScoreValues.LargeAsteroid : ScoreValues.SmallAsteroid;

            if (_size == AsteroidSize.Large && _factory != null && _waves != null)
            {
                int extraSplits = MutatorRules.ExtraSplits(MutatorRuntime.Mask);
                int shardCount = ShardsOnSplit + BoonHooks.ExtraShards + extraSplits;
                if (shardCount < ShardsOnSplit)
                {
                    shardCount = ShardsOnSplit;
                }

                for (int shardIndex = 0; shardIndex < shardCount; shardIndex++)
                {
                    float shardAngle = (Mathf.PI * 2f * shardIndex) / shardCount + Random.Range(-0.2f, 0.2f);
                    Vector3 shardOffset = new Vector3(Mathf.Cos(shardAngle), 0f, Mathf.Sin(shardAngle)) * 1.1f;
                    Vector3 shardDrift = shardOffset.normalized * Random.Range(3.5f, 6.5f);
                    Asteroid shard = _factory.CreateSmallAsteroid(transform.position + shardOffset, shardDrift, _waves);
                    _waves.Register(shard);
                }
            }

            CombatJuice.ThreatDamaged(transform, true);
            if (_factory != null)
            {
                _factory.SpawnVfx("Vfx_Explosion_Lowpoly", transform.position, 0.45f);
            }

            if (_waves != null)
            {
                _waves.NotifyDestroyed(this, score);
            }

            if (AudioCues.Instance != null)
            {
                if (_size == AsteroidSize.Large)
                {
                    AudioCues.Instance.PlayAsteroidSplit();
                }
                else
                {
                    AudioCues.Instance.PlayKillLayered(0);
                }
            }

            Destroy(gameObject);
        }
    }
}
