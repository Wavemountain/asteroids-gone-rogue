using System.Collections.Generic;
using UnityEngine;

namespace AsteroidsGoneRogue
{
    public sealed class EnemySeeker : MonoBehaviour, IDamageable, IThreat
    {
        public const int HitPoints = 3;
        public const float Speed = 6.5f;
        public const float TurnDegreesPerSecond = 220f;

        private Transform _target;
        private WaveManager _waves;
        private EnemyKind _kind;
        private int _hp;
        private float _speed;
        private float _turn;
        private bool _dead;
        private bool _training;
        private Rigidbody _body;
        private ContentFactory _factory;
        private MonsterPresence _presence;
        private float _nextShot;
        private float _nextSpawn;
        private float _chargeUntil;
        private float _restUntil;
        private readonly List<EnemySeeker> _minions = new List<EnemySeeker>();
        private int _maxHp = 1;
        private HitRemainder _glassRemainder;
        private int _fireRatePercent = 100;
        private bool _boss;
        private bool _elite;
        private int _bossPattern;
        private float _bossNext;
        private float _radialAt;
        private float _aimedFireAt;
        private Vector3 _aimedDir;
        private bool _aimedWinding;
        private float _bossBaseScale;
        private float _bossCruise;
        private int _phase;
        private int _stepIndex;
        private int _layoutWorld = 1;
        private int _grade = 1;
        private float _staggerUntil;
        private bool _staggerEndShook;
        private bool _phase3Speed;
        private int _liveStep;
        private int _extraBurst;
        private bool _secondWind;
        private float _ringOffset;
        private bool _ringSpin;
        private GameObject _gapMine;
        private bool _gapMineUsed;
        private float _windupUntil;
        private float _boltWindupUntil;
        private Vector3 _boltAim;
        private bool _nestTold;
        private float _harmAt;
        private bool _entering;
        private float _entryFromX;
        private float _entryFromZ;
        private float _entryToX;
        private float _entryToZ;
        private float _entrySeconds;
        private float _entryAge;

        public bool CanHarm
        {
            get { return !_entering && Time.time >= _harmAt; }
        }

        public bool IsEntering
        {
            get { return _entering; }
        }

        public EnemyKind Kind
        {
            get { return _kind; }
        }

        public bool IsBoss
        {
            get { return _boss && !_dead && !_entering; }
        }

        public bool IsElite
        {
            get { return _elite; }
        }

        public int CurrentHp
        {
            get { return _dead ? 0 : _hp; }
        }

        public int MaxHp
        {
            get { return _maxHp < 1 ? 1 : _maxHp; }
        }

        public void Initialize(Transform target, WaveManager waves)
        {
            Initialize(target, waves, EnemyKind.Mid01);
        }

        public void Initialize(Transform target, WaveManager waves, EnemyKind kind)
        {
            _target = target;
            _waves = waves;
            _kind = kind;
            int waveNumber = 1;
            if (waves != null)
            {
                waveNumber = waves.ActiveWave;
                if (WorldCatalog.NumberForWave(waves.ActiveWave) < 1)
                {
                    waveNumber = 1;
                }
            }

            _hp = DifficultyCurve.ScaleHp(EnemyCatalog.HitPoints(kind), waveNumber, DifficultySettings.Current);
            _maxHp = _hp;
            _glassRemainder.Clear();
            _speed = EnemyCatalog.Speed(kind);
            _turn = EnemyCatalog.TurnDegreesPerSecond(kind);
            _fireRatePercent = DifficultyCurve.ForWave(waveNumber).FireRatePercent;
            WaveModifierKind waveMod = waves != null ? waves.Modifier : WaveModifierKind.None;
            if (waveMod == WaveModifierKind.FasterEnemies)
            {
                _speed = _speed * WaveModifier.FasterPercent / 100f;
                _turn = _turn * WaveModifier.FasterPercent / 100f;
                if (EnemyCatalog.FiresBolts(kind))
                {
                    _fireRatePercent = _fireRatePercent * WaveModifier.FasterPercent / 100;
                }
            }
            else if (EnemyCatalog.FiresBolts(kind) && _fireRatePercent > 100)
            {
                _speed = _speed * _fireRatePercent / 100f;
            }

            int worldFire = WorldRules.EnemyFirePercentFor(waveNumber);
            if (worldFire > 100 && EnemyCatalog.FiresBolts(kind))
            {
                _fireRatePercent = _fireRatePercent * worldFire / 100;
            }

            _dead = false;
            _training = false;
            _boss = false;
            _elite = false;
            _bossPattern = 0;
            _bossNext = 0f;
            _radialAt = 0f;
            _aimedFireAt = 0f;
            _aimedWinding = false;
            _bossBaseScale = 1f;
            _body = GetComponent<Rigidbody>();
            _factory = Object.FindAnyObjectByType<ContentFactory>();
            _presence = GetComponent<MonsterPresence>();
            _nextShot = Time.time + LookPolish.SpawnQuietSeconds;
            if (kind == EnemyKind.Sniper || kind == EnemyKind.Gunner)
            {
                _nextShot = Time.time + LookPolish.SpawnQuietSeconds - EnemyCatalog.BoltWindupSeconds;
            }

            _nextSpawn = Time.time + 1.6f;
            _chargeUntil = 0f;
            _restUntil = 0f;
            _windupUntil = 0f;
            _boltWindupUntil = 0f;
            _nestTold = false;
            _harmAt = 0f;
            _entering = false;
        }

        public void BeginSpawnGrace()
        {
            _harmAt = Time.time + SpawnClearance.SpawnGraceSeconds;
            if (_factory != null)
            {
                Color warn = new Color(LookPolish.EnemyRimR, LookPolish.EnemyRimG, LookPolish.EnemyRimB, 1f);
                _factory.SpawnTelegraphRing(
                    transform.position,
                    warn,
                    LookPolish.SpawnWarningSeconds,
                    TelegraphShape.Ring,
                    transform.forward);
            }
        }

        public void BeginEntry(float angle, float seconds, float playerX, float playerZ)
        {
            ArenaShape shape = ArenaShapeCatalog.Active;
            float body = EnemyCatalog.ColliderRadius(_kind);
            float outsideX;
            float outsideZ;
            float insideX;
            float insideZ;
            float crossX;
            float crossZ;
            EntryFlight.Resolve(shape, angle, body, playerX, playerZ, out outsideX, out outsideZ, out insideX, out insideZ, out crossX, out crossZ);
            _entryFromX = outsideX;
            _entryFromZ = outsideZ;
            _entryToX = insideX;
            _entryToZ = insideZ;
            _entrySeconds = seconds;
            if (_entrySeconds < 0.05f)
            {
                _entrySeconds = 0.05f;
            }

            _entryAge = 0f;
            _entering = true;
            _harmAt = float.PositiveInfinity;
            transform.position = new Vector3(outsideX, transform.position.y, outsideZ);
            if (_body != null)
            {
                _body.position = transform.position;
                if (!_body.isKinematic)
                {
                    _body.linearVelocity = Vector3.zero;
                }
            }

            SetEntryColliders(false);
            Vector3 inward = new Vector3(insideX - outsideX, 0f, insideZ - outsideZ);
            if (inward.sqrMagnitude > 0.01f)
            {
                transform.rotation = Quaternion.LookRotation(inward.normalized, Vector3.up);
            }

            if (_factory != null)
            {
                Color warn = new Color(LookPolish.EnemyRimR, LookPolish.EnemyRimG, LookPolish.EnemyRimB, 1f);
                _factory.SpawnTelegraphRing(
                    new Vector3(crossX, transform.position.y, crossZ),
                    warn,
                    LookPolish.SpawnWarningSeconds,
                    TelegraphShape.Ring,
                    transform.forward);
            }
        }

        public void ConfigureTraining(int hp, float speedScale)
        {
            _training = true;
            if (hp < 1)
            {
                hp = 1;
            }

            _hp = hp;
            _maxHp = hp;
            _glassRemainder.Clear();
            if (speedScale < 0.05f)
            {
                speedScale = 0.05f;
            }

            _speed *= speedScale;
            _turn *= speedScale;
            _nextShot = float.PositiveInfinity;
        }

        public void ConfigureElite(int hp)
        {
            _elite = true;
            if (hp < 1)
            {
                hp = 1;
            }

            _hp = hp;
            _maxHp = hp;
            _glassRemainder.Clear();
        }

        public void ConfigureBoss(int hp)
        {
            _boss = true;
            if (hp < 1)
            {
                hp = 1;
            }

            _hp = hp;
            _maxHp = hp;
            _glassRemainder.Clear();
            _speed *= BossRules.SpeedScale;
            _turn *= 0.85f;
            _bossPattern = 0;
            _radialAt = 0f;
            _aimedFireAt = 0f;
            _aimedWinding = false;
            _bossBaseScale = transform.localScale.x;
            if (_bossBaseScale < 0.01f)
            {
                _bossBaseScale = BossRules.VisualScale;
            }

            _bossNext = Time.time + 1.35f;
            _bossCruise = _speed;
            _phase = 0;
            _stepIndex = 0;
            _layoutWorld = 1;
            if (_waves != null)
            {
                _layoutWorld = WorldCatalog.LayoutForWave(_waves.ActiveWave);
            }

            _grade = 1;
            if (DifficultySettings.Current == DifficultyGrade.Easy)
            {
                _grade = 0;
            }
            else if (DifficultySettings.Current == DifficultyGrade.Hard)
            {
                _grade = 2;
            }

            if (_factory != null)
            {
                _factory.AdoptWorldGuardian(transform);
                _factory.ApplyWorldGuardianPhase(transform, _phase);
            }
        }

        public void ApplyDamage(int amount)
        {
            if (_dead || amount <= 0 || _entering)
            {
                return;
            }

            amount = MutatorRules.ScaleDamage(amount, MutatorRuntime.Mask, ref _glassRemainder.Value);
            if (_boss)
            {
                ApplyBossDamage(amount);
            }
            else
            {
                _hp -= amount;
            }

            if (_hp > 0)
            {
                CombatJuice.ThreatDamaged(transform, false);
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayHit(_kind);
                }

                return;
            }

            _dead = true;
            if (_boss)
            {
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayBossFinale(transform.position);
                }

                CombatJuice.BossKill(transform.position);
                DetailDebrisFx.TrySpawnGuardianDeath(transform, _phase);
            }
            else
            {
                CombatJuice.ThreatDamaged(transform, true);
            }

            if (_factory != null)
            {
                _factory.SpawnVfx("Vfx_Explosion_Lowpoly", transform.position, 0.45f);
                if (!_training)
                {
                    _factory.MaybeDropPickup(transform.position);
                    _factory.MaybeDropExtraLife(transform.position, _kind);
                }
            }

            if (_gapMine != null)
            {
                Destroy(_gapMine);
                _gapMine = null;
            }

            if (_waves != null)
            {
                _waves.NotifyDestroyed(this, EnemyCatalog.Score(_kind));
            }

            if (!_boss && AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayEnemyDeath(_kind);
            }

            Destroy(gameObject);
        }

        public void Despawn()
        {
            if (this != null)
            {
                Destroy(gameObject);
            }
        }

        private void LateUpdate()
        {
            ContactBlob.Attach(transform);
        }

        private void FixedUpdate()
        {
            if (_dead || _target == null || _body == null)
            {
                return;
            }

            if (_entering)
            {
                TickEntry();
                return;
            }

            Vector3 toPlayer = _target.position - transform.position;
            toPlayer.y = 0f;
            if (toPlayer.sqrMagnitude < 0.01f)
            {
                if (_boss)
                {
                    TickBoss(transform.forward);
                }

                if (_kind == EnemyKind.Swarm)
                {
                    TelegraphNest();
                    TrySpawnMinion();
                }

                return;
            }

            Vector3 dir = toPlayer.normalized;
            float speed = _speed;
            float turn = _turn;
            if (_boss)
            {
                TickBoss(dir);
            }
            else if (_kind == EnemyKind.Brute)
            {
                TuneBrute(toPlayer.magnitude, ref speed, ref turn);
            }

            Vector3 pos = transform.position;
            float edge = ArenaShapeCatalog.Active.DistanceToEdge(pos.x, pos.z);
            if (edge < ArenaEdge.WarningBand)
            {
                float nx;
                float nz;
                ArenaShapeCatalog.Active.EdgeNormal(pos.x, pos.z, out nx, out nz);
                Vector3 inward = new Vector3(-nx, 0f, -nz);
                dir = (dir + (inward * 1.5f)).normalized;
            }

            Quaternion look = Quaternion.LookRotation(dir, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(
                transform.rotation,
                look,
                turn * Time.fixedDeltaTime);
            if (!_body.isKinematic)
            {
                _body.linearVelocity = dir * speed;
            }
            if (_kind == EnemyKind.Swarm)
            {
                TelegraphNest();
                TrySpawnMinion();
            }
            else
            {
                TryFireBolt(dir);
            }

            float ox;
            float oz;
            float ovx;
            float ovz;
            Vector3 vel = _body.linearVelocity;
            ArenaEdge.Push(
                ArenaShapeCatalog.Active,
                transform.position.x,
                transform.position.z,
                vel.x,
                vel.z,
                ArenaEdge.EnemyAccel,
                Time.fixedDeltaTime,
                out ox,
                out oz,
                out ovx,
                out ovz);
            transform.position = new Vector3(ox, transform.position.y, oz);
            _body.position = transform.position;
            vel.x = ovx;
            vel.y = 0f;
            vel.z = ovz;
            if (!_body.isKinematic)
            {
                _body.linearVelocity = vel;
            }

            ArenaMechanicsDirector.PushOut(transform, 1.1f);
        }

        private void TickEntry()
        {
            _entryAge += Time.fixedDeltaTime;
            float along = _entryAge / _entrySeconds;
            if (along >= 1f)
            {
                transform.position = new Vector3(_entryToX, transform.position.y, _entryToZ);
                if (_body != null)
                {
                    _body.position = transform.position;
                    if (!_body.isKinematic)
                    {
                        _body.linearVelocity = Vector3.zero;
                    }
                }

                EndEntry();
                return;
            }

            if (along < 0f)
            {
                along = 0f;
            }

            float x = _entryFromX + ((_entryToX - _entryFromX) * along);
            float z = _entryFromZ + ((_entryToZ - _entryFromZ) * along);
            transform.position = new Vector3(x, transform.position.y, z);
            ArenaMechanicsDirector.PushOut(transform, 1.1f);
            if (_body != null)
            {
                _body.position = transform.position;
                if (!_body.isKinematic)
                {
                    _body.linearVelocity = Vector3.zero;
                }
            }
        }

        private void EndEntry()
        {
            _entering = false;
            SetEntryColliders(true);
            float ready = Time.time + EntryFlight.GraceSeconds;
            _harmAt = ready;
            if (!_training)
            {
                _nextShot = ready;
                _nextSpawn = ready;
            }

            if (_boss)
            {
                _bossNext = ready;
            }
        }

        /// <summary>
        /// 0 at rest, 1 at the end of a windup. The mesh telegraph multiplies
        /// this into emission only, so the warm-white albedo stays put.
        /// </summary>
        public float TelegraphRamp()
        {
            float now = Time.time;
            float ramp = WindupRamp(now, _windupUntil, EnemyCatalog.BruteWindupSeconds);
            float bolt = WindupRamp(now, _boltWindupUntil, EnemyCatalog.BoltWindupSeconds);
            if (bolt > ramp)
            {
                ramp = bolt;
            }

            return ramp;
        }

        private static float WindupRamp(float now, float until, float span)
        {
            if (until <= now)
            {
                return 0f;
            }

            if (span < 0.05f)
            {
                span = 0.05f;
            }

            float ramp = 1f - ((until - now) / span);
            if (ramp < 0f)
            {
                return 0f;
            }

            if (ramp > 1f)
            {
                return 1f;
            }

            return ramp;
        }

        private void SetEntryColliders(bool enabled)
        {
            Collider[] colliders = GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null)
                {
                    colliders[i].enabled = enabled;
                }
            }
        }

        private void TuneBrute(float distance, ref float speed, ref float turn)
        {
            float now = Time.time;
            if (now < _chargeUntil)
            {
                speed = EnemyCatalog.BruteChargeSpeed;
                turn = EnemyCatalog.BruteChargeTurn;
                if (_presence != null)
                {
                    _presence.SetCharging(true);
                }

                return;
            }

            if (_windupUntil > 0f && now < _windupUntil)
            {
                speed = 0f;
                turn = 480f;
                if (_presence != null)
                {
                    _presence.SetCharging(true);
                }

                return;
            }

            if (_windupUntil > 0f && now >= _windupUntil)
            {
                _windupUntil = 0f;
                _chargeUntil = now + EnemyCatalog.BruteChargeSeconds;
                _restUntil = _chargeUntil + EnemyCatalog.BruteRestSeconds;
                speed = EnemyCatalog.BruteChargeSpeed;
                turn = EnemyCatalog.BruteChargeTurn;
                if (_presence != null)
                {
                    _presence.SetCharging(true);
                }

                return;
            }

            if (_presence != null)
            {
                _presence.SetCharging(false);
            }

            if (now < _restUntil)
            {
                speed = _speed * 0.45f;
                return;
            }

            if (distance < EnemyCatalog.BruteChargeRange && distance > 2.2f)
            {
                _windupUntil = now + EnemyCatalog.BruteWindupSeconds;
                speed = 0f;
                turn = 480f;
                if (_presence != null)
                {
                    _presence.SetCharging(true);
                }

                if (_factory != null)
                {
                    _factory.SpawnTelegraphRing(
                        transform.position,
                        UiTheme.Danger,
                        EnemyCatalog.BruteWindupSeconds,
                        TelegraphShape.ShrinkRing,
                        transform.forward,
                        true);
                }

                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayBruteTell();
                }
            }
        }

        private void TelegraphNest()
        {
            if (_kind != EnemyKind.Swarm || _presence == null)
            {
                return;
            }

            if (Time.time > _nextSpawn - 0.7f && Time.time < _nextSpawn)
            {
                _presence.PulseNest();
                if (!_nestTold)
                {
                    _nestTold = true;
                    if (_factory != null)
                    {
                        _factory.SpawnTelegraphRing(
                            transform.position,
                            UiTheme.Secondary,
                            0.7f,
                            TelegraphShape.DoubleRing,
                            transform.forward);
                    }

                    if (AudioCues.Instance != null)
                    {
                        AudioCues.Instance.PlayNestTell();
                    }
                }
            }
        }

        private void TrySpawnMinion()
        {
            if (_kind != EnemyKind.Swarm || _factory == null || _waves == null)
            {
                return;
            }

            PruneMinions();
            if (_minions.Count >= EnemyCatalog.NestMaxMinions || Time.time < _nextSpawn)
            {
                return;
            }

            _nextSpawn = Time.time + EnemyCatalog.NestSpawnSeconds;
            _nestTold = false;
            float angle = Random.Range(0f, Mathf.PI * 2f);
            Vector3 pos = transform.position + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * 1.6f;
            pos.y = 0f;
            ArenaShape nestShape = ArenaShapeCatalog.Active;
            if (nestShape.DistanceToEdge(pos.x, pos.z) < 1.5f)
            {
                float nestX;
                float nestZ;
                nestShape.ClosestPoint(pos.x, pos.z, out nestX, out nestZ);
                float nestNx;
                float nestNz;
                nestShape.EdgeNormal(pos.x, pos.z, out nestNx, out nestNz);
                pos.x = nestX - (nestNx * 1.5f);
                pos.z = nestZ - (nestNz * 1.5f);
            }

            if (_target != null)
            {
                pos = SpawnClearance.Place(pos, _target.position, 0f);
            }

            if (_presence != null)
            {
                _presence.PulseNest();
            }

            _factory.SpawnTelegraphRing(pos, UiTheme.Secondary, 0.55f, TelegraphShape.Ring, transform.forward);
            EnemySeeker minion = _factory.CreateEnemy(pos, _target, _waves, EnemyCatalog.VisualName(EnemyKind.Swarmling));
            if (minion != null)
            {
                _minions.Add(minion);
                _waves.Register(minion);
            }
        }

        private void PruneMinions()
        {
            for (int i = _minions.Count - 1; i >= 0; i--)
            {
                if (_minions[i] == null)
                {
                    _minions.RemoveAt(i);
                }
            }
        }

        private void TryFireBolt(Vector3 toPlayerDir)
        {
            if (!EnemyCatalog.FiresBolts(_kind) || _factory == null || !CanHarm)
            {
                return;
            }

            if (_boltWindupUntil > 0f)
            {
                if (Time.time < _boltWindupUntil)
                {
                    return;
                }

                _boltWindupUntil = 0f;
                FireBolt(_boltAim.sqrMagnitude > 0.01f ? _boltAim : toPlayerDir);
                return;
            }

            if (Time.time < _nextShot)
            {
                return;
            }

            if (Vector3.Dot(transform.forward, toPlayerDir) < 0.62f)
            {
                return;
            }

            float cooldown = EnemyCatalog.FireCooldown(_kind);
            cooldown = MutatorRules.ScaleFireCooldown(cooldown, MutatorRuntime.Mask);
            int firePercent = _fireRatePercent < 100 ? 100 : _fireRatePercent;
            cooldown = cooldown * 100f / firePercent;
            bool aimedGun = _kind == EnemyKind.Sniper || _kind == EnemyKind.Gunner;
            if (aimedGun)
            {
                float windup = EnemyCatalog.BoltWindupSeconds;
                if (windup > cooldown)
                {
                    windup = cooldown;
                }

                _boltAim = toPlayerDir;
                _boltWindupUntil = Time.time + windup;
                _nextShot = _boltWindupUntil + (cooldown - windup);
                Vector3 aimDir = _boltAim.sqrMagnitude > 0.01f ? _boltAim : transform.forward;
                float telegraphX;
                float telegraphZ;
                BoltTelegraph.End(
                    transform.position.x,
                    transform.position.z,
                    aimDir.x,
                    aimDir.z,
                    18f,
                    out telegraphX,
                    out telegraphZ);
                Vector3 far = new Vector3(telegraphX, transform.position.y, telegraphZ);
                _factory.SpawnTelegraphLaser(transform.position, far, UiTheme.Danger, 0.35f, windup);
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayGunnerTell();
                }

                return;
            }

            _nextShot = Time.time + cooldown;
            FireBolt(transform.forward);
        }

        private void FireBolt(Vector3 direction)
        {
            int boltDamage = 1;
            if (_waves != null)
            {
                boltDamage = DifficultyCurve.ScaleOutgoingDamage(1, _waves.ActiveWave);
            }

            Vector3 aim = direction.sqrMagnitude > 0.01f ? direction.normalized : transform.forward;
            Vector3 origin = transform.position + aim * 1.15f;
            Projectile shot = _factory.SpawnEnemyProjectile(origin, aim, EnemyCatalog.BoltSpeed(_kind), boltDamage, _kind, _boss);
            NoteShot(shot);
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayEnemyShoot();
            }
        }

        private void NoteShot(Projectile shot)
        {
            if (shot == null)
            {
                return;
            }

            int waveNumber = _waves != null ? _waves.ActiveWave : 1;
            string eliteName = _elite ? WaveModifier.NameForWave(waveNumber) : string.Empty;
            shot.NoteHostileSource(_boss, _elite, eliteName);
        }

        private void ApplyBossDamage(int amount)
        {
            int next = _hp - amount;
            if (next < 0)
            {
                next = 0;
            }

            bool gate = BossPhases.GateActive(Time.time, _staggerUntil);
            if (gate)
            {
                int floor = _phase >= (int)BossPhase.Three
                    ? 1
                    : BossPhases.ThresholdHp(_maxHp, BossPhase.Three);
                _hp = BossPhases.GateHp(next, floor, true);
                return;
            }

            BossPhase dest = BossPhases.PhaseForHp(next, _maxHp);
            if ((int)dest > _phase)
            {
                int entering = _phase + 1;
                if (entering > (int)BossPhase.Three)
                {
                    entering = (int)BossPhase.Three;
                }

                int floor = entering >= (int)BossPhase.Three
                    ? 1
                    : BossPhases.ThresholdHp(_maxHp, BossPhase.Three);
                if (next < floor)
                {
                    next = floor;
                }

                _hp = next;
                BeginStagger(entering);
                return;
            }

            _hp = next;
        }

        private void BeginStagger(int entering)
        {
            _phase = entering;
            if (_factory != null)
            {
                _factory.ApplyWorldGuardianPhase(transform, _phase);
            }

            DetailDebrisFx.TrySpawnGuardianShed(transform, entering);

            _stepIndex = 0;
            _extraBurst = 0;
            _secondWind = false;
            _aimedWinding = false;
            _radialAt = 0f;
            _staggerEndShook = false;
            transform.localScale = Vector3.one * _bossBaseScale;
            float stagger = BossRules.StaggerSeconds;
            _staggerUntil = Time.time + stagger;
            _bossNext = _staggerUntil;
            if (entering >= (int)BossPhase.Three && !_phase3Speed)
            {
                _phase3Speed = true;
                _speed = _bossCruise * BossRules.Phase3SpeedMul;
            }

            Color color = entering >= (int)BossPhase.Three ? UiTheme.Danger : UiTheme.Focus;
            if (_factory != null)
            {
                _factory.SpawnTelegraphRing(
                    transform.position,
                    color,
                    stagger,
                    TelegraphShape.DoubleRing,
                    transform.forward);
            }

            if (!SettingsState.ReduceEffectsEnabled)
            {
                MeshHitFlash.Play(transform, color, stagger);
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayBossPhaseTell(entering >= (int)BossPhase.Three);
            }

            CombatJuice.BossPhaseChange(transform.position, transform.forward);
            if (GameUi.Instance != null)
            {
                GameUi.Instance.AnnounceBossPhase(entering + 1);
            }
        }

        private void TickBoss(Vector3 toPlayerDir)
        {
            if (_factory == null || !CanHarm)
            {
                return;
            }

            float now = Time.time;
            if (BossPhases.GateActive(now, _staggerUntil))
            {
                if (!SettingsState.ReduceEffectsEnabled)
                {
                    float u = (_staggerUntil - now) / BossRules.StaggerSeconds;
                    if (u < 0f)
                    {
                        u = 0f;
                    }

                    float pulse = 1f + (0.20f * Mathf.Sin(u * Mathf.PI));
                    transform.localScale = Vector3.one * (_bossBaseScale * pulse);
                }

                return;
            }

            if (_staggerUntil > 0f && !_staggerEndShook)
            {
                _staggerEndShook = true;
                transform.localScale = Vector3.one * _bossBaseScale;
                CombatJuice.ShakeWorld(0.08f, transform.position);
            }

            if (_radialAt > 0f)
            {
                if (now < _radialAt)
                {
                    return;
                }

                FireRadialRing();
                if (_extraBurst > 0)
                {
                    _extraBurst--;
                    _ringOffset += BossWorldTwist.RotateRadians;
                    _radialAt = now + BossRules.RadialPairSeconds;
                    return;
                }

                _radialAt = 0f;
                FinishBossStep(now);
                return;
            }

            if (_aimedWinding)
            {
                float wind = BossWorldTwist.LeadMs(_layoutWorld, _liveStep) / 1000f;
                float elapsed = wind <= 0.0001f ? 1f : 1f - ((_aimedFireAt - now) / wind);
                if (elapsed < 0f)
                {
                    elapsed = 0f;
                }

                if (elapsed > 1f)
                {
                    elapsed = 1f;
                }

                float pulse = EffectScale.ScalePulse(
                    SettingsState.ReduceEffectsEnabled,
                    1f + 0.12f * Mathf.Sin(elapsed * Mathf.PI));
                transform.localScale = Vector3.one * (_bossBaseScale * pulse);
                if (now < _aimedFireAt)
                {
                    return;
                }

                _aimedWinding = false;
                transform.localScale = Vector3.one * _bossBaseScale;
                FireAimedBurst(_aimedDir);
                if (_extraBurst > 0)
                {
                    _extraBurst--;
                    _secondWind = true;
                    _bossNext = now + BossRules.AimedPairSeconds;
                    return;
                }

                FinishBossStep(now);
                return;
            }

            if (_phase >= (int)BossPhase.Three && !SettingsState.ReduceEffectsEnabled && now < _bossNext)
            {
                float idle = 1f + (0.06f * Mathf.Sin(now * 6f));
                transform.localScale = Vector3.one * (_bossBaseScale * idle);
            }

            if (_boss && _factory != null)
            {
                _factory.TickWorldGuardianLook(transform, _phase);
            }

            if (now < _bossNext)
            {
                return;
            }

            if (_secondWind)
            {
                _secondWind = false;
                Vector3 relock = toPlayerDir.sqrMagnitude > 0.01f ? toPlayerDir.normalized : transform.forward;
                BeginAimed(relock, now);
                return;
            }

            int step = BossWorldTwist.PatternStep(_phase, _grade, _stepIndex);
            _liveStep = step;
            if (step == BossWorldTwist.StepAimed
                || step == BossWorldTwist.StepFan
                || step == BossWorldTwist.StepAimed2)
            {
                Vector3 locked = AimDirection(toPlayerDir, step);
                if (step == BossWorldTwist.StepAimed2)
                {
                    _extraBurst = 1;
                }

                BeginAimed(locked, now);
                return;
            }

            BeginRadial(step, now);
        }

        private Vector3 AimDirection(Vector3 toPlayerDir, int step)
        {
            Vector3 locked = toPlayerDir.sqrMagnitude > 0.01f ? toPlayerDir.normalized : transform.forward;
            if (!BossWorldTwist.ShowsTrenchLaser(_layoutWorld) || _target == null)
            {
                return locked;
            }

            if (!BossWorldTwist.FarDriftInTrench(_target.position.x))
            {
                return locked;
            }

            float dz = _target.position.z - transform.position.z;
            if (dz < 0f)
            {
                return new Vector3(0f, 0f, -1f);
            }

            return new Vector3(0f, 0f, 1f);
        }

        private void BeginAimed(Vector3 locked, float now)
        {
            _aimedDir = locked.sqrMagnitude > 0.01f ? locked.normalized : transform.forward;
            float wind = BossWorldTwist.LeadMs(_layoutWorld, _liveStep) / 1000f;
            _aimedFireAt = now + wind;
            _aimedWinding = true;
            Vector3 windOrigin = transform.position + _aimedDir * 2.4f;
            _factory.SpawnTelegraphRing(
                windOrigin,
                UiTheme.Focus,
                wind,
                TelegraphShape.Wedge,
                _aimedDir,
                true);
            if (BossWorldTwist.ShowsTrenchLaser(_layoutWorld))
            {
                Vector3 from = transform.position;
                Vector3 to = from + (_aimedDir * 18f);
                _factory.SpawnTelegraphLaser(from, to, UiTheme.Focus, 0.45f, wind);
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayBossAimedTell();
            }
        }

        private void BeginRadial(int step, float now)
        {
            float lead = BossWorldTwist.LeadMs(_layoutWorld, step) / 1000f;
            _ringOffset = BossWorldTwist.AlignRadians(_layoutWorld);
            if (step == BossWorldTwist.StepRadialRot && _ringSpin)
            {
                _ringOffset += BossWorldTwist.RotateRadians;
            }

            if (step == BossWorldTwist.StepRadialRot || step == BossWorldTwist.StepRadial)
            {
                _ringSpin = !_ringSpin;
            }

            _extraBurst = step == BossWorldTwist.StepRadial2 ? 1 : 0;
            Vector3 spokeAim = new Vector3(Mathf.Cos(_ringOffset), 0f, Mathf.Sin(_ringOffset));
            if (step == BossWorldTwist.StepGap)
            {
                _factory.SpawnTelegraphRing(
                    transform.position,
                    UiTheme.Danger,
                    lead,
                    TelegraphShape.DoubleRing,
                    spokeAim,
                    true);
            }
            else
            {
                _factory.SpawnTelegraphRing(
                    transform.position,
                    UiTheme.Danger,
                    lead,
                    TelegraphShape.DoubleRing,
                    step == BossWorldTwist.StepRadial ? transform.forward : spokeAim,
                    true);
                _factory.SpawnTelegraphRing(
                    transform.position,
                    UiTheme.Danger,
                    lead,
                    TelegraphShape.Spokes,
                    step == BossWorldTwist.StepRadial ? transform.forward : spokeAim,
                    true);
            }
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayBossRadialTell();
            }

            _radialAt = now + lead;
        }

        private void FinishBossStep(float now)
        {
            int gapMs = BossWorldTwist.GapMs(_layoutWorld, _phase, _grade, _liveStep);
            _bossNext = now + (gapMs / 1000f);
            _stepIndex++;
            _bossPattern = _stepIndex % 2;
            MaybeArmGapMine();
        }

        private void MaybeArmGapMine()
        {
            if (_gapMineUsed || _liveStep != BossWorldTwist.StepGap)
            {
                return;
            }

            if (!BossWorldTwist.ArmsGapMine(_layoutWorld, _phase))
            {
                return;
            }

            _gapMineUsed = true;
            float angle = _ringOffset + ((Mathf.PI * 2f * BossWorldTwist.GapSpokeIndex(_layoutWorld)) / 8f);
            Vector3 at = transform.position + new Vector3(Mathf.Cos(angle) * BossWorldTwist.MineRadius, 0f, Mathf.Sin(angle) * BossWorldTwist.MineRadius);
            _factory.SpawnTelegraphRing(at, UiTheme.Danger, 0.4f, TelegraphShape.Ring, Vector3.forward);
            _gapMine = _factory.SpawnBossGapMine(at);
        }

        private void FireAimedBurst(Vector3 toPlayerDir)
        {
            int burstDamage = BossBoltDamage();
            float burstSpeed = EnemyCatalog.BoltSpeed(EnemyKind.Gunner);
            int count = 3;
            if (_liveStep == BossWorldTwist.StepFan)
            {
                count = 5;
            }

            bool cross = BossWorldTwist.NormalizeLayout(_layoutWorld) == 5;
            float aim = Mathf.Atan2(toPlayerDir.z, toPlayerDir.x);
            for (int shot = 0; shot < count; shot++)
            {
                float yaw = (shot - 1) * 14f;
                if (count == 5)
                {
                    yaw = (shot - 2) * 14f;
                }

                Vector3 shotDir;
                if (cross && count == 3)
                {
                    int slot = NearestCorridor(aim) + (shot - 1);
                    float degrees = BossWorldTwist.CorridorDegrees(slot);
                    float rad = degrees * Mathf.Deg2Rad;
                    shotDir = new Vector3(Mathf.Cos(rad), 0f, Mathf.Sin(rad));
                }
                else if (cross && count == 5 && (shot == 0 || shot == 4))
                {
                    int side = shot == 0 ? -1 : 1;
                    float degrees = BossWorldTwist.CorridorDegrees(NearestCorridor(aim) + side);
                    float rad = degrees * Mathf.Deg2Rad;
                    shotDir = new Vector3(Mathf.Cos(rad), 0f, Mathf.Sin(rad));
                }
                else
                {
                    shotDir = Quaternion.Euler(0f, yaw, 0f) * toPlayerDir;
                }

                if (shotDir.sqrMagnitude < 0.01f)
                {
                    shotDir = transform.forward;
                }

                Vector3 burstOrigin = transform.position + shotDir.normalized * 1.8f;
                Projectile burstShot = _factory.SpawnEnemyProjectile(burstOrigin, shotDir.normalized, burstSpeed, burstDamage, _kind, _boss);
                NoteShot(burstShot);
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayEnemyShoot();
            }
        }

        private static int NearestCorridor(float aimRadians)
        {
            float degrees = aimRadians * Mathf.Rad2Deg;
            int best = 0;
            float bestGap = 999f;
            for (int slot = 0; slot < 4; slot++)
            {
                float corridor = BossWorldTwist.CorridorDegrees(slot);
                float gap = degrees - corridor;
                while (gap > 180f)
                {
                    gap -= 360f;
                }

                while (gap < -180f)
                {
                    gap += 360f;
                }

                if (gap < 0f)
                {
                    gap = -gap;
                }

                if (gap < bestGap)
                {
                    bestGap = gap;
                    best = slot;
                }
            }

            return best;
        }

        private void FireRadialRing()
        {
            int ringDamage = BossBoltDamage();
            float ringSpeed = EnemyCatalog.BoltSpeed(EnemyKind.Gunner) * 0.85f;
            int ringCount = BossRules.RadialCount;
            int omitA = -1;
            int omitB = -1;
            if (_liveStep == BossWorldTwist.StepGap)
            {
                omitA = BossWorldTwist.GapSpokeIndex(_layoutWorld);
                if (BossWorldTwist.GapCount(_layoutWorld, _phase, _grade) > 1)
                {
                    omitB = (omitA + 1) % ringCount;
                }
            }

            for (int spoke = 0; spoke < ringCount; spoke++)
            {
                if (spoke == omitA || spoke == omitB)
                {
                    continue;
                }

                float spokeAngle = ((Mathf.PI * 2f * spoke) / ringCount) + _ringOffset;
                Vector3 spokeDir = new Vector3(Mathf.Cos(spokeAngle), 0f, Mathf.Sin(spokeAngle));
                Vector3 ringOrigin = transform.position + spokeDir * 2.2f;
                Projectile ringShot = _factory.SpawnEnemyProjectile(ringOrigin, spokeDir, ringSpeed, ringDamage, _kind, _boss);
                NoteShot(ringShot);
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayEnemyShoot();
            }
        }

        private int BossBoltDamage()
        {
            int waveNumber = _waves != null ? _waves.ActiveWave : 1;
            return DifficultyCurve.ScaleOutgoingDamage(BossRules.BoltDamage, waveNumber);
        }
    }
}
