using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// One World 2 vent lane. Telegraph, then an active plasma strip.
    /// Damage caps live in <see cref="ArenaVentRules"/>.
    /// </summary>
    public sealed class ArenaPlasmaVent : MonoBehaviour
    {
        public int PairIndex;
        private Transform _telegraph;
        private Transform _lane;
        private Renderer _telegraphRenderer;
        private Renderer _laneRenderer;
        private Material _telegraphMat;
        private Material _laneMat;
        private bool _marksReady;
        private int _phase = ArenaVentRules.PhaseIdle;
        private float _cycleDealtPlayer;
        private float _playerImmuneUntil;
        private int _cycleStamp = -1;
        private readonly System.Collections.Generic.Dictionary<EnemySeeker, int> _enemyDealt =
            new System.Collections.Generic.Dictionary<EnemySeeker, int>();
        private readonly System.Collections.Generic.Dictionary<EnemySeeker, float> _enemyNext =
            new System.Collections.Generic.Dictionary<EnemySeeker, float>();

        public void Bind(Transform telegraph, Transform lane, Material telegraphMat, Material laneMat)
        {
            _telegraph = telegraph;
            _lane = lane;
            _telegraphMat = telegraphMat;
            _laneMat = laneMat;
            if (_telegraph != null)
            {
                _telegraphRenderer = _telegraph.GetComponent<Renderer>();
            }

            if (_lane != null)
            {
                _laneRenderer = _lane.GetComponent<Renderer>();
            }

            HideBeams();
            EnsureMarks();
        }

        private void OnEnable()
        {
            HideBeams();
        }

        private void OnDisable()
        {
            HideBeams();
        }

        private void Update()
        {
            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            float time = ArenaMechanicsDirector.VentTime;
            int phase = ArenaVentRules.PhaseAtExclusive(time, PairIndex, easy);
            int stamp = Mathf.FloorToInt((time - ArenaVentRules.PairOffset(PairIndex)) / ArenaVentRules.CycleSeconds);
            if (stamp != _cycleStamp)
            {
                _cycleStamp = stamp;
                _cycleDealtPlayer = 0f;
                _enemyDealt.Clear();
                _enemyNext.Clear();
            }

            if (phase != _phase)
            {
                if (phase == ArenaVentRules.PhaseTelegraph && AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayHazardActivate();
                }

                if (phase == ArenaVentRules.PhaseActive && AudioCues.Instance != null)
                {
                    AudioCues.Instance.PlayHazardHit();
                }

                _phase = phase;
            }

            Paint(phase);
            if (ArenaVentRules.DealsDamage(phase)
                && phase == ArenaVentRules.PhaseAtExclusive(time, PairIndex, easy))
            {
                TickDamage();
            }
        }

        private void HideBeams()
        {
            if (_telegraph != null)
            {
                _telegraph.gameObject.SetActive(false);
            }

            if (_lane != null)
            {
                _lane.gameObject.SetActive(false);
            }

            SetMarksVisible(false);
        }

        private void Paint(int phase)
        {
            bool telegraph = ArenaVentRules.TelegraphVisible(phase);
            bool active = ArenaVentRules.LaneVisible(phase);
            if (_telegraph != null)
            {
                _telegraph.gameObject.SetActive(telegraph);
            }

            if (_lane != null)
            {
                _lane.gameObject.SetActive(active);
            }

            SetMarksVisible(telegraph);

            if (_telegraphRenderer != null && _telegraphMat != null)
            {
                Color color = active ? ArenaMechanicsLook.Crimson : ArenaMechanicsLook.VentWarn;
                float bright = active ? 0.70f : TelegraphBright();
                _telegraphMat.color = color;
                _telegraphMat.SetColor("_EmissionColor", color * bright);
                _telegraphMat.renderQueue = TelegraphLook.RenderQueue;
            }

            if (_laneRenderer != null && _laneMat != null)
            {
                _laneMat.color = ArenaMechanicsLook.Crimson;
                _laneMat.SetColor("_EmissionColor", ArenaMechanicsLook.Crimson * 0.80f);
            }
        }

        private float TelegraphBright()
        {
            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            float local = ArenaVentRules.CycleTime(ArenaMechanicsDirector.VentTime, PairIndex);
            float span = ArenaVentRules.TelegraphFor(easy);
            float u = span <= 0.0001f ? 1f : local / span;
            return TelegraphLook.VentBrightness(u, SettingsState.ReduceEffectsEnabled);
        }

        private void EnsureMarks()
        {
            if (_marksReady || _telegraph == null)
            {
                return;
            }

            _marksReady = true;
            Material hatch = _telegraphMat;
            int stripe = 0;
            while (stripe < 6)
            {
                GameObject bar = GameObject.CreatePrimitive(PrimitiveType.Cube);
                bar.name = "TelegraphHatch";
                bar.transform.SetParent(transform, false);
                float along = -3.0f + (stripe * 1.2f);
                bar.transform.localPosition = new Vector3(0f, 0.04f, along);
                bar.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);
                bar.transform.localScale = new Vector3(2.0f, 0.03f, 0.08f);
                Collider collider = bar.GetComponent<Collider>();
                if (collider != null)
                {
                    Destroy(collider);
                }

                Renderer renderer = bar.GetComponent<Renderer>();
                if (renderer != null && hatch != null)
                {
                    renderer.sharedMaterial = hatch;
                }

                stripe++;
            }

            int arrow = 0;
            while (arrow < 3)
            {
                GameObject mark = GameObject.CreatePrimitive(PrimitiveType.Cube);
                mark.name = "TelegraphArrow";
                mark.transform.SetParent(transform, false);
                mark.transform.localPosition = new Vector3(0f, 0.05f, -2.2f + (arrow * 2.2f));
                mark.transform.localScale = new Vector3(0.28f, 0.03f, 0.55f);
                Collider collider = mark.GetComponent<Collider>();
                if (collider != null)
                {
                    Destroy(collider);
                }

                Renderer renderer = mark.GetComponent<Renderer>();
                if (renderer != null && hatch != null)
                {
                    renderer.sharedMaterial = hatch;
                }

                arrow++;
            }
        }

        private void SetMarksVisible(bool visible)
        {
            int index = 0;
            while (index < transform.childCount)
            {
                Transform child = transform.GetChild(index);
                if (child != null && (child.name == "TelegraphHatch" || child.name == "TelegraphArrow"))
                {
                    child.gameObject.SetActive(visible);
                }

                index++;
            }
        }

        private void TickDamage()
        {
            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            int phase = ArenaVentRules.PhaseAtExclusive(ArenaMechanicsDirector.VentTime, PairIndex, easy);
            if (!ArenaVentRules.DealsDamage(phase))
            {
                return;
            }

            GameObject player = GameObject.FindGameObjectWithTag(GameTags.Player);
            if (player != null && ArenaVentRules.InsideBeam(PairIndex, player.transform.position.x, player.transform.position.z))
            {
                bool immune = Time.time < _playerImmuneUntil;
                int damage = ArenaVentRules.PlayerDamageForHit(immune, (int)_cycleDealtPlayer);
                if (damage > 0)
                {
                    ShipHealth health = player.GetComponent<ShipHealth>();
                    if (health != null)
                    {
                        CombatJuice.NoteHitDirection(transform.position - player.transform.position);
                        health.ApplyDamage(damage, DamageCause.PlasmaVent);
                        _cycleDealtPlayer += damage;
                        _playerImmuneUntil = Time.time + ArenaVentRules.PlayerImmunitySeconds;
                    }
                }
            }

            GameObject[] enemies = GameObject.FindGameObjectsWithTag(GameTags.Enemy);
            for (int i = 0; i < enemies.Length; i++)
            {
                GameObject enemy = enemies[i];
                if (enemy == null)
                {
                    continue;
                }

                if (!ArenaVentRules.InsideBeam(PairIndex, enemy.transform.position.x, enemy.transform.position.z))
                {
                    continue;
                }

                EnemySeeker seeker = enemy.GetComponent<EnemySeeker>();
                if (seeker == null || seeker.IsEntering)
                {
                    continue;
                }

                int dealt;
                if (!_enemyDealt.TryGetValue(seeker, out dealt))
                {
                    dealt = 0;
                }

                float next;
                if (!_enemyNext.TryGetValue(seeker, out next))
                {
                    next = 0f;
                }

                if (Time.time < next)
                {
                    continue;
                }

                int tickIndex = dealt <= 0 ? 0 : 1;
                int damage = seeker.IsBoss
                    ? ArenaVentRules.BossDamageForTick(dealt)
                    : ArenaVentRules.EnemyDamageForTick(tickIndex, dealt);
                if (damage <= 0)
                {
                    continue;
                }

                int hpBefore = seeker.CurrentHp;
                bool boss = seeker.IsBoss;
                int targetId = ArenaHitProbe.BodyId(seeker);
                seeker.ApplyDamage(damage);
                ArenaHitProbe.AfterEnemy(ArenaHitProbe.SourceVent, seeker, hpBefore, boss, targetId);
                _enemyDealt[seeker] = dealt + damage;
                _enemyNext[seeker] = Time.time + ArenaVentRules.EnemyTickSeconds;
            }
        }
    }
}
