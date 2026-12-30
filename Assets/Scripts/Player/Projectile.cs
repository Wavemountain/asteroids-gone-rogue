using System.Collections.Generic;
using UnityEngine;

namespace AsteroidsGoneRogue
{
    public sealed class Projectile : MonoBehaviour
    {
        public const float Lifetime = 2.7f;
        public const float SeekerLifetime = 3.6f;
        public const float RicochetLifetime = 3.9f;
        public const float SeekerTurnDegrees = 165f;

        private Vector3 _velocity;
        private int _damage = 1;
        private float _dieAt;
        private bool _pierce;
        private bool _hostile;
        private bool _seeker;
        private int _bounces;
        private EnemyKind _enemyKind = EnemyKind.Mid01;
        private DamageCause _playerCause = DamageCause.EnemyBolt;
        private bool _eliteSource;
        private string _sourceModifier = string.Empty;
        private float _seekerTurn = SeekerTurnDegrees;
        private int _pierceBonus;
        private bool _struck;
        private ShipShooter _railShooter;
        private readonly HashSet<EntityId> _hitIds = new HashSet<EntityId>();
        private ContentFactory _pool;
        private TrailRenderer _trail;
        private int _trailMute;
        private bool _retired;

        public bool Hostile
        {
            get { return _hostile; }
        }

        public void BindPool(ContentFactory pool)
        {
            _pool = pool;
            _trail = GetComponent<TrailRenderer>();
        }

        public void PrepareReuse(Vector3 origin)
        {
            _retired = false;
            SilenceTrail();
            transform.position = origin;
            SilenceTrail();
            gameObject.SetActive(true);
            SilenceTrail();
        }

        /// <summary>
        /// Drop trail points before a park or relaunch teleport. Emitting stays
        /// off for the launch frame and the next one so the renderer cannot
        /// connect the old point to the new one.
        /// </summary>
        public void SilenceTrail()
        {
            if (_trail == null)
            {
                _trail = GetComponent<TrailRenderer>();
            }

            if (_trail == null)
            {
                return;
            }

            float time = _trail.time;
            _trail.emitting = false;
            _trail.time = 0f;
            _trail.Clear();
            _trail.time = time;
            _trail.Clear();
            _trail.emitting = false;
            _trailMute = 2;
        }

        public void Retire()
        {
            if (_retired)
            {
                return;
            }

            _retired = true;
            if (_railShooter != null && !_struck)
            {
                ShipShooter shooter = _railShooter;
                _railShooter = null;
                if (shooter != null)
                {
                    shooter.NotifyRailMiss();
                }
            }
            else
            {
                _railShooter = null;
            }

            SilenceTrail();
            gameObject.SetActive(false);
            if (_pool != null)
            {
                _pool.Reclaim(this);
                return;
            }

            Destroy(gameObject);
        }

        public void Launch(Vector3 direction, float speed, int damage)
        {
            Launch(direction, speed, damage, false);
        }

        public void Launch(Vector3 direction, float speed, int damage, bool pierce)
        {
            Launch(direction, speed, damage, pierce, false, EnemyKind.Mid01);
        }

        public void Launch(
            Vector3 direction,
            float speed,
            int damage,
            bool pierce,
            bool hostile,
            EnemyKind enemyKind)
        {
            Launch(direction, speed, damage, pierce, hostile, enemyKind, false, 0);
        }

        public void Launch(
            Vector3 direction,
            float speed,
            int damage,
            bool pierce,
            bool hostile,
            EnemyKind enemyKind,
            bool seeker,
            int ricochetBounces)
        {
            _velocity = direction.normalized * speed;
            _damage = damage;
            _pierce = pierce;
            _hostile = hostile;
            _seeker = seeker;
            _bounces = ricochetBounces;
            _enemyKind = enemyKind;
            _playerCause = hostile ? DamageCause.EnemyBolt : DamageCause.Unknown;
            _eliteSource = false;
            _sourceModifier = string.Empty;
            _hitIds.Clear();
            float life = Lifetime;
            if (seeker)
            {
                life = SeekerLifetime;
            }
            else if (ricochetBounces > 0)
            {
                life = RicochetLifetime;
            }

            _seekerTurn = SeekerTurnDegrees;
            _pierceBonus = 0;
            _struck = false;
            _railShooter = null;
            _dieAt = Time.time + life;
            transform.rotation = Quaternion.LookRotation(direction.normalized, Vector3.up);
        }

        public void NoteHostileSource(bool bossBolt, bool elite, string modifier)
        {
            if (bossBolt)
            {
                _playerCause = DamageCause.BossBolt;
            }

            _eliteSource = elite;
            _sourceModifier = modifier == null ? string.Empty : modifier;
        }

        public void SetSeekerTurn(float degrees)
        {
            if (degrees > 1f)
            {
                _seekerTurn = degrees;
            }
        }

        public void SetPierceBonusTargets(int count)
        {
            _pierceBonus = count < 0 ? 0 : count;
        }

        public void ArmRailMiss(ShipShooter shooter)
        {
            _railShooter = shooter;
        }

        private void OnDestroy()
        {
            if (_railShooter == null || _struck)
            {
                return;
            }

            ShipShooter shooter = _railShooter;
            _railShooter = null;
            if (shooter != null)
            {
                shooter.NotifyRailMiss();
            }
        }

        private void Update()
        {
            if (_trailMute > 0)
            {
                _trailMute--;
                if (_trailMute == 0 && _trail != null && _trail.time > 0.001f)
                {
                    _trail.emitting = true;
                }
            }

            if (_seeker)
            {
                SteerTowardThreat();
            }

            transform.position += _velocity * Time.deltaTime;
            if (ArenaMechanicsDirector.RingActive
                && ArenaRingRules.InsidePillar(transform.position.x, transform.position.z, 0.2f))
            {
                Retire();
                return;
            }

            if (_bounces > 0)
            {
                BounceOnRim();
            }

            if (Time.time >= _dieAt)
            {
                Retire();
            }
        }

        private void SteerTowardThreat()
        {
            Transform target = NearestThreat();
            if (target == null)
            {
                return;
            }

            Vector3 to = target.position - transform.position;
            to.y = 0f;
            if (to.sqrMagnitude < 0.04f)
            {
                return;
            }

            Vector3 desired = to.normalized * _velocity.magnitude;
            Quaternion look = Quaternion.LookRotation(desired, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(
                transform.rotation,
                look,
                _seekerTurn * Time.deltaTime);
            _velocity = transform.forward * _velocity.magnitude;
        }

        private Transform NearestThreat()
        {
            Transform best = null;
            float bestDist = float.MaxValue;
            ConsiderTag(GameTags.Enemy, ref best, ref bestDist);
            ConsiderTag(GameTags.Asteroid, ref best, ref bestDist);
            return best;
        }

        private void ConsiderTag(string tag, ref Transform best, ref float bestDist)
        {
            GameObject[] tagged = GameObject.FindGameObjectsWithTag(tag);
            Vector3 here = transform.position;
            for (int i = 0; i < tagged.Length; i++)
            {
                GameObject go = tagged[i];
                if (go == null)
                {
                    continue;
                }

                EnemySeeker entering = go.GetComponent<EnemySeeker>();
                if (entering != null && entering.IsEntering)
                {
                    continue;
                }

                Vector3 delta = go.transform.position - here;
                delta.y = 0f;
                float sqr = delta.sqrMagnitude;
                if (sqr < 0.16f || sqr >= bestDist)
                {
                    continue;
                }

                bestDist = sqr;
                best = go.transform;
            }
        }

        private void BounceOnRim()
        {
            ArenaShape shape = ArenaShapeCatalog.Active;
            Vector3 pos = transform.position;
            float distance = shape.DistanceToEdge(pos.x, pos.z);
            if (distance >= ArenaEdge.BounceBand)
            {
                return;
            }

            float nx;
            float nz;
            shape.EdgeNormal(pos.x, pos.z, out nx, out nz);
            Vector3 normal = new Vector3(nx, 0f, nz);
            _velocity = Vector3.Reflect(_velocity, normal);
            float cx;
            float cz;
            shape.ClosestPoint(pos.x, pos.z, out cx, out cz);
            transform.position = new Vector3(cx - (nx * ArenaEdge.BounceInside), pos.y, cz - (nz * ArenaEdge.BounceInside));
            if (_velocity.sqrMagnitude > 0.01f)
            {
                transform.rotation = Quaternion.LookRotation(_velocity.normalized, Vector3.up);
            }

            _bounces--;
            if (!_hostile && AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayRicochetBounce(2 - _bounces);
            }
        }

        private void OnTriggerEnter(Collider other)
        {
            if (other.CompareTag(GameTags.Projectile))
            {
                return;
            }

            if (_hostile)
            {
                if (!other.CompareTag(GameTags.Player))
                {
                    return;
                }
            }
            else if (other.CompareTag(GameTags.Player))
            {
                return;
            }

            IDamageable damageable = other.GetComponentInParent<IDamageable>();
            if (damageable == null)
            {
                return;
            }

            MonoBehaviour target = damageable as MonoBehaviour;
            EntityId id = target != null ? target.GetEntityId() : other.GetEntityId();
            if (!_hitIds.Add(id))
            {
                return;
            }

            _struck = true;
            ShipHealth health = damageable as ShipHealth;
            if (health != null)
            {
                CombatJuice.NoteHitDirection(transform.position - health.transform.position);
                health.ApplyDamage(_damage, _playerCause, _enemyKind, _eliteSource, _sourceModifier);
            }
            else
            {
                damageable.ApplyDamage(_damage);
            }

            if (_pierce && _pierceBonus > 0)
            {
                _pierceBonus--;
                DamageExtraTarget(other.transform.position);
            }

            if (!_pierce)
            {
                Destroy(gameObject);
            }
        }

        private void DamageExtraTarget(Vector3 from)
        {
            Collider[] hits = Physics.OverlapSphere(from, 4.5f);
            float best = float.MaxValue;
            IDamageable chosen = null;
            for (int i = 0; i < hits.Length; i++)
            {
                Collider hit = hits[i];
                if (hit == null)
                {
                    continue;
                }

                IDamageable damageable = hit.GetComponentInParent<IDamageable>();
                if (damageable == null)
                {
                    continue;
                }

                EnemySeeker entering = hit.GetComponentInParent<EnemySeeker>();
                if (entering != null && entering.IsEntering)
                {
                    continue;
                }

                if (_hostile)
                {
                    if (!hit.CompareTag(GameTags.Player) && damageable as ShipHealth == null)
                    {
                        continue;
                    }
                }
                else if (hit.CompareTag(GameTags.Player) || damageable as ShipHealth != null)
                {
                    continue;
                }

                MonoBehaviour target = damageable as MonoBehaviour;
                EntityId id = target != null ? target.GetEntityId() : hit.GetEntityId();
                if (_hitIds.Contains(id))
                {
                    continue;
                }

                Vector3 delta = hit.transform.position - from;
                delta.y = 0f;
                if (delta.sqrMagnitude >= best)
                {
                    continue;
                }

                best = delta.sqrMagnitude;
                chosen = damageable;
            }

            if (chosen == null)
            {
                return;
            }

            MonoBehaviour chosenBehaviour = chosen as MonoBehaviour;
            if (chosenBehaviour != null)
            {
                _hitIds.Add(chosenBehaviour.GetEntityId());
            }

            ShipHealth health = chosen as ShipHealth;
            if (health != null)
            {
                CombatJuice.NoteHitDirection(transform.position - health.transform.position);
                health.ApplyDamage(_damage, _playerCause, _enemyKind, _eliteSource, _sourceModifier);
            }
            else
            {
                chosen.ApplyDamage(_damage);
            }
        }
    }
}
