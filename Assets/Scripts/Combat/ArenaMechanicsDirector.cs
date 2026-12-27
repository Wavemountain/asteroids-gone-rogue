using System.Collections.Generic;
using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Spawns and clears World 1–3 playable mechanics. Worlds 4–7 stay empty
    /// even when they inherit a Stage 1 palette from W1–W3.
    /// </summary>
    public sealed class ArenaMechanicsDirector : MonoBehaviour
    {
        private static ArenaMechanicsDirector _live;
        private readonly List<ArenaFuelCell> _cells = new List<ArenaFuelCell>();
        private Transform _root;
        private int _layout;
        private int _wave = 1;
        private float _ventElapsed;
        private Material _cellBody;
        private Material _cellAccent;
        private Material _warnMat;
        private Material _pylonBody;
        private Material _pylonAccent;
        private Material _ventTelegraph;
        private Material _ventLane;
        private Material _pillarBody;
        private Material _pillarAccent;
        private Material _boostMat;
        private Material _buoyBody;
        private Material _buoyAccent;

        public static int ActiveLayout
        {
            get { return _live != null ? _live._layout : 0; }
        }

        /// <summary>
        /// Wave-local vent clock. All pairs share this so stagger cannot drift
        /// per vent, and a wave transition restarts the schedule at 0.
        /// </summary>
        public static float VentTime
        {
            get { return _live != null ? _live._ventElapsed : 0f; }
        }

        public static bool RingActive
        {
            get { return _live != null && ArenaRingRules.EnabledForWorld(_live._layout); }
        }

        public static ArenaMechanicsDirector Ensure()
        {
            if (_live != null)
            {
                return _live;
            }

            GameObject go = new GameObject("ArenaMechanics");
            _live = go.AddComponent<ArenaMechanicsDirector>();
            return _live;
        }

        public static void Clear()
        {
            if (_live != null)
            {
                _live.ClearRoot();
                _live._layout = 0;
                _live._cells.Clear();
            }
        }

        public static void BeginWave(int waveIndex, Transform player, ContentFactory factory)
        {
            ArenaMechanicsDirector director = Ensure();
            director.Build(waveIndex, player, factory);
        }

        public static void PlacePlayer(Transform ship, int waveIndex)
        {
            if (ship == null)
            {
                return;
            }

            int world = WorldCatalog.NumberForWave(waveIndex);
            if (!ArenaRingRules.EnabledForWorld(world))
            {
                return;
            }

            float x;
            float z;
            ArenaRingRules.PlayerSpawn(out x, out z);
            Vector3 pos = ship.position;
            pos.x = x;
            pos.z = z;
            pos.y = ShipController.PlayHeight;
            ship.position = pos;
            Rigidbody body = ship.GetComponent<Rigidbody>();
            if (body != null)
            {
                body.position = pos;
            }
        }

        public static void PushOut(Transform body, float bodyRadius)
        {
            if (body == null || !RingActive)
            {
                return;
            }

            float ox;
            float oz;
            ArenaRingRules.ClampOutOfPillar(body.position.x, body.position.z, bodyRadius, out ox, out oz);
            if (ox == body.position.x && oz == body.position.z)
            {
                return;
            }

            Vector3 pos = body.position;
            pos.x = ox;
            pos.z = oz;
            body.position = pos;
            Rigidbody rb = body.GetComponent<Rigidbody>();
            if (rb != null)
            {
                rb.position = pos;
                Vector3 vel = rb.linearVelocity;
                Vector3 radial = new Vector3(ox, 0f, oz);
                if (radial.sqrMagnitude > 0.001f)
                {
                    radial.Normalize();
                    float inward = Vector3.Dot(vel, -radial);
                    if (inward > 0f)
                    {
                        vel += radial * inward;
                        vel.y = 0f;
                        if (!rb.isKinematic)
                        {
                            rb.linearVelocity = vel;
                        }
                    }
                }
            }
        }

        public static Vector3 SafePoint(Vector3 point, float bodyRadius)
        {
            if (!RingActive && !ArenaRingRules.EnabledForWorld(ActiveLayout))
            {
                GameManager game = GameManager.Live;
                int wave = game != null && game.Session != null ? game.Session.WaveIndex : 1;
                if (!ArenaRingRules.EnabledForWave(wave))
                {
                    return point;
                }
            }

            if (!RingActive)
            {
                GameManager game = GameManager.Live;
                int wave = game != null && game.Session != null ? game.Session.WaveIndex : 1;
                if (!ArenaRingRules.EnabledForWave(wave))
                {
                    return point;
                }
            }

            float ox;
            float oz;
            ArenaRingRules.SafeSpawn(point.x, point.z, bodyRadius, out ox, out oz);
            return new Vector3(ox, point.y, oz);
        }

        public static void NotifyCellDetonated(ArenaFuelCell cell, Vector3 origin)
        {
            if (_live == null)
            {
                return;
            }

            _live.ApplyBlast(origin);
            _live._cells.Remove(cell);
        }

        private void Awake()
        {
            _live = this;
        }

        private void Update()
        {
            if (_root != null && ArenaVentRules.EnabledForWorld(_layout))
            {
                _ventElapsed += Time.deltaTime;
            }
        }

        private void OnDestroy()
        {
            if (_live == this)
            {
                _live = null;
            }
        }

        private void Build(int waveIndex, Transform player, ContentFactory factory)
        {
            _wave = waveIndex < 1 ? 1 : waveIndex;
            int world = WorldCatalog.NumberForWave(_wave);
            _layout = WorldCatalog.LayoutNumber(world);
            ClearRoot();
            _cells.Clear();
            _ventElapsed = 0f;
            if (!ArenaFuelCellRules.EnabledForWorld(_layout)
                && !ArenaVentRules.EnabledForWorld(_layout)
                && !ArenaRingRules.EnabledForWorld(_layout))
            {
                return;
            }

            EnsureMaterials();
            GameObject root = new GameObject("ArenaMechanicsRoot");
            Transform arena = factory != null ? factory.transform : transform;
            GameObject arenaRoot = GameObject.Find("Arena_Blockout");
            if (arenaRoot != null)
            {
                arena = arenaRoot.transform;
            }

            root.transform.SetParent(arena, false);
            _root = root.transform;
            if (ArenaFuelCellRules.EnabledForWorld(_layout))
            {
                SpawnFuelCells(player);
            }
            else if (ArenaVentRules.EnabledForWorld(_layout))
            {
                SpawnVents();
            }
            else if (ArenaRingRules.EnabledForWorld(_layout))
            {
                SpawnRing();
            }

            DecorDepthClamp.KeepGameplay(root);
            DecorDepthClamp.ClampTop(root, DecorDepthRules.MaxDecorTop);
        }

        private void SpawnFuelCells(Transform player)
        {
            int count = ArenaFuelCellRules.CountForWave(_wave);
            float playerX = player != null ? player.position.x : 0f;
            float playerZ = player != null ? player.position.z : 0f;
            float[] placedX = new float[ArenaFuelCellRules.MaxPerWave];
            float[] placedZ = new float[ArenaFuelCellRules.MaxPerWave];
            int placed = 0;
            int seed = RunRng.ActiveDailySeed;

            bool bossWave = BossRules.IsBossWave(_wave);
            bool eliteWave = WaveModifier.IsElite(_wave);
            int extras = DifficultyCurve.ForWave(_wave).ExtraEnemies + DifficultySettings.ExtraEnemyCount;
            int reserved = (bossWave ? 1 : 0) + (eliteWave ? 1 : 0);
            int budget = DifficultyCurve.MaxSpawnedEnemies - reserved;
            if (budget < 1)
            {
                budget = 1;
            }

            float ringPhase = (float)SpawnLayout.PhaseRadians(RunRng.ActiveDailySeed, _wave);
            EnemyKind[] roster = WaveRoster.FitEliteBossRoster(WaveManager.RosterForWave(_wave), _wave, extras);
            float[] candAngles = new float[ArenaFuelCellRules.MaxLaneCandidates];
            float[] laneX = new float[ArenaFuelCellRules.MaxLaneCandidates];
            float[] laneZ = new float[ArenaFuelCellRules.MaxLaneCandidates];
            int candCount = 0;
            int laneCount = 0;
            int spawned = 0;
            ArenaShape shape = ArenaShapeCatalog.ForWorld(1);
            int rosterLength = roster != null ? roster.Length : 0;
            for (int rosterIndex = 0; rosterIndex < rosterLength; rosterIndex++)
            {
                if (spawned >= budget)
                {
                    break;
                }

                if (!WaveRoster.IncludeInSpawn(roster[rosterIndex], _wave))
                {
                    continue;
                }

                float rosterAngle = _wave * 0.55f
                    + (Mathf.PI * 2f * spawned) / Mathf.Max(1, rosterLength)
                    + 1.1f
                    + ringPhase;
                if (candCount < candAngles.Length)
                {
                    candAngles[candCount] = rosterAngle;
                    candCount++;
                }

                AddLaneEntry(shape, rosterAngle, laneX, laneZ, ref laneCount);
                spawned++;
            }

            for (int extraIndex = 0; extraIndex < extras; extraIndex++)
            {
                if (spawned >= budget)
                {
                    break;
                }

                float extraAngle = _wave * 0.31f + 2.4f + extraIndex * 0.9f + ringPhase;
                AddLaneEntry(shape, extraAngle, laneX, laneZ, ref laneCount);
                spawned++;
            }

            float[] laneOutX = new float[ArenaFuelCellRules.MaxPerWave];
            float[] laneOutZ = new float[ArenaFuelCellRules.MaxPerWave];
            int lanePlaced = ArenaFuelCellRules.PlaceOnLanes(
                _wave,
                playerX,
                playerZ,
                candAngles,
                candCount,
                laneX,
                laneZ,
                laneCount,
                laneOutX,
                laneOutZ);
            if (lanePlaced > 0)
            {
                for (int i = 0; i < lanePlaced; i++)
                {
                    SpawnOneCell(new Vector3(laneOutX[i], 0f, laneOutZ[i]));
                }

                return;
            }

            for (int i = 0; i < count; i++)
            {
                float x;
                float z;
                if (!ArenaFuelCellRules.TryPlace(_wave, seed, i, playerX, playerZ, placedX, placedZ, placed, out x, out z))
                {
                    continue;
                }

                placedX[placed] = x;
                placedZ[placed] = z;
                placed++;
                SpawnOneCell(new Vector3(x, 0f, z));
            }
        }

        private static void AddLaneEntry(ArenaShape shape, float angle, float[] laneX, float[] laneZ, ref int laneCount)
        {
            if (shape == null || laneX == null || laneZ == null || laneCount >= laneX.Length || laneCount >= laneZ.Length)
            {
                return;
            }

            float radius = shape.RadiusAt(angle) - ArenaFuelCellRules.LaneEntryInset;
            laneX[laneCount] = radius * Mathf.Cos(angle);
            laneZ[laneCount] = radius * Mathf.Sin(angle);
            laneCount++;
        }

        private void SpawnOneCell(Vector3 position)
        {
            GameObject root = new GameObject("ArenaFuelCell");
            root.transform.SetParent(_root, false);
            root.transform.position = position;
            GameObject visual;
            if (!ArtImport.TryInstantiate("Hangar_FuelCell", root.transform, RemapCell, _cellBody, out visual))
            {
                ArenaMechanicsLook.Primitive(
                    PrimitiveType.Cylinder,
                    "ArenaFuelCellBody",
                    root.transform,
                    _cellBody,
                    new Vector3(0f, 0.45f, 0f),
                    new Vector3(0.7f, 0.45f, 0.7f),
                    Quaternion.identity);
            }
            else
            {
                visual.transform.localPosition = Vector3.zero;
                visual.transform.localScale = Vector3.one * 0.85f;
            }

            GameObject warn = ArenaMechanicsLook.Primitive(
                PrimitiveType.Quad,
                "TelegraphFuelRing",
                root.transform,
                _warnMat,
                new Vector3(0f, 0.02f, 0f),
                new Vector3(ArenaFuelCellRules.ExplosionRadius * 2f, ArenaFuelCellRules.ExplosionRadius * 2f, 1f),
                Quaternion.Euler(90f, 0f, 0f));
            SphereCollider hit = root.AddComponent<SphereCollider>();
            hit.isTrigger = true;
            hit.radius = 0.85f;
            hit.center = new Vector3(0f, 0.45f, 0f);
            Rigidbody body = root.AddComponent<Rigidbody>();
            body.useGravity = false;
            body.isKinematic = true;
            ArenaFuelCell cell = root.AddComponent<ArenaFuelCell>();
            cell.Bind(warn.transform);
            _cells.Add(cell);
        }

        private void SpawnVents()
        {
            for (int pair = 0; pair < ArenaVentRules.PairCount; pair++)
            {
                float ax;
                float az;
                float bx;
                float bz;
                ArenaVentRules.PairPylon(pair, -1, out ax, out az);
                ArenaVentRules.PairPylon(pair, 1, out bx, out bz);
                PlacePylon(new Vector3(ax, DecorDepthRules.FloorTop, az), pair, 0);
                PlacePylon(new Vector3(bx, DecorDepthRules.FloorTop, bz), pair, 1);

                float cx;
                float cz;
                ArenaVentRules.PairCenter(pair, out cx, out cz);
                float tx;
                float tz;
                float nx;
                float nz;
                ArenaVentRules.BeamAxes(pair, out tx, out tz, out nx, out nz);
                float yaw = Mathf.Atan2(tx, tz) * Mathf.Rad2Deg;
                GameObject ventRoot = new GameObject("ArenaPlasmaVent");
                ventRoot.transform.SetParent(_root, false);
                ventRoot.transform.position = new Vector3(cx, 0f, cz);
                ventRoot.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                Material telegraphMat = ArenaMechanicsLook.MakeLit(
                    "Mat_Arena_VentTelegraph_" + pair,
                    ArenaMechanicsLook.Amber,
                    ArenaMechanicsLook.Amber,
                    0.55f);
                Material laneMat = ArenaMechanicsLook.MakeLit(
                    "Mat_Arena_VentLane_" + pair,
                    ArenaMechanicsLook.Crimson,
                    ArenaMechanicsLook.Crimson,
                    0.75f);
                GameObject telegraph = ArenaMechanicsLook.Primitive(
                    PrimitiveType.Cube,
                    "TelegraphVentLane",
                    ventRoot.transform,
                    telegraphMat,
                    new Vector3(0f, 0.025f, 0f),
                    new Vector3(ArenaVentRules.BeamWidth, 0.03f, ArenaVentRules.BeamLength),
                    Quaternion.identity);
                GameObject lane = ArenaMechanicsLook.Primitive(
                    PrimitiveType.Cube,
                    "ArenaPlasmaLane",
                    ventRoot.transform,
                    laneMat,
                    new Vector3(0f, 0.18f, 0f),
                    new Vector3(ArenaVentRules.BeamWidth * 0.55f, 0.28f, ArenaVentRules.BeamLength),
                    Quaternion.identity);
                telegraph.SetActive(false);
                lane.SetActive(false);
                ArenaPlasmaVent vent = ventRoot.AddComponent<ArenaPlasmaVent>();
                vent.PairIndex = pair;
                vent.Bind(telegraph.transform, lane.transform, telegraphMat, laneMat);
            }
        }

        private void PlacePylon(Vector3 position, int pair, int side)
        {
            GameObject slot = new GameObject("Arena_HazardPylon");
            slot.transform.SetParent(_root, false);
            slot.transform.position = position;
            GameObject instance;
            if (!ArtImport.TryInstantiate("Arena_HazardPylon", slot.transform, RemapPylon, _pylonBody, out instance))
            {
                ArenaMechanicsLook.Primitive(
                    PrimitiveType.Cylinder,
                    "ArenaVentPylon",
                    slot.transform,
                    _pylonBody,
                    new Vector3(0f, 0.45f, 0f),
                    new Vector3(0.7f, 0.45f, 0.7f),
                    Quaternion.identity);
            }
        }

        private void SpawnRing()
        {
            GameObject pillar = new GameObject("ArenaReactorPillar");
            pillar.transform.SetParent(_root, false);
            pillar.transform.position = Vector3.zero;
            ArenaMechanicsLook.Primitive(
                PrimitiveType.Cylinder,
                "ArenaReactorCore",
                pillar.transform,
                _pillarBody,
                new Vector3(0f, 0.48f, 0f),
                new Vector3(ArenaRingRules.PillarRadius * 2f, 0.48f, ArenaRingRules.PillarRadius * 2f),
                Quaternion.identity);
            ArenaMechanicsLook.Primitive(
                PrimitiveType.Cylinder,
                "ArenaReactorRim",
                pillar.transform,
                _pillarAccent,
                new Vector3(0f, 0.06f, 0f),
                new Vector3((ArenaRingRules.PillarRadius * 2f) + 0.35f, 0.04f, (ArenaRingRules.PillarRadius * 2f) + 0.35f),
                Quaternion.identity);
            CapsuleCollider block = pillar.AddComponent<CapsuleCollider>();
            block.radius = ArenaRingRules.PillarRadius;
            block.height = 2.2f;
            block.center = new Vector3(0f, 0.5f, 0f);
            Rigidbody body = pillar.AddComponent<Rigidbody>();
            body.useGravity = false;
            body.isKinematic = true;
            body.constraints = RigidbodyConstraints.FreezeAll;
            pillar.AddComponent<ArenaReactorPillar>();

            for (int i = 0; i < ArenaRingRules.BoostCount; i++)
            {
                float x;
                float z;
                ArenaRingRules.BoostCenter(i, out x, out z);
                GameObject zone = new GameObject("ArenaBoostZone");
                zone.transform.SetParent(_root, false);
                zone.transform.position = new Vector3(x, 0f, z);
                GameObject mark = ArenaMechanicsLook.Primitive(
                    PrimitiveType.Quad,
                    "ArenaBoostMark",
                    zone.transform,
                    _boostMat,
                    new Vector3(0f, 0.02f, 0f),
                    new Vector3(ArenaRingRules.BoostRadius * 2f, ArenaRingRules.BoostRadius * 2f, 1f),
                    Quaternion.Euler(90f, 0f, 0f));
                GameObject buoy;
                if (!ArtImport.TryInstantiate("Arena_NavBuoy", zone.transform, RemapBuoy, _buoyBody, out buoy))
                {
                    ArenaMechanicsLook.Primitive(
                        PrimitiveType.Cylinder,
                        "ArenaBoostBuoy",
                        zone.transform,
                        _buoyAccent,
                        new Vector3(0f, 0.4f, 0f),
                        new Vector3(0.45f, 0.4f, 0.45f),
                        Quaternion.identity);
                }

                ArenaBoostZone boost = zone.AddComponent<ArenaBoostZone>();
                boost.Index = i;
                boost.Bind(mark.transform);
            }
        }

        private void ApplyBlast(Vector3 origin)
        {
            Collider[] hits = Physics.OverlapSphere(origin, ArenaFuelCellRules.ExplosionRadius);
            HashSet<int> seen = new HashSet<int>();
            for (int i = 0; i < hits.Length; i++)
            {
                Collider hit = hits[i];
                if (hit == null)
                {
                    continue;
                }

                EnemySeeker enemy = hit.GetComponentInParent<EnemySeeker>();
                if (enemy != null)
                {
                    int key = enemy.GetHashCode();
                    if (seen.Add(key))
                    {
                        float dist = Planar(origin, enemy.transform.position);
                        if (ArenaFuelCellRules.InBlast(dist))
                        {
                            int hpBefore = enemy.CurrentHp;
                            bool boss = enemy.IsBoss;
                            int targetId = ArenaHitProbe.BodyId(enemy);
                            enemy.ApplyDamage(ArenaFuelCellRules.EnemyBlastDamage(boss));
                            ArenaHitProbe.AfterEnemy(ArenaHitProbe.SourceCell, enemy, hpBefore, boss, targetId);
                        }
                    }

                    continue;
                }

                Asteroid rock = hit.GetComponentInParent<Asteroid>();
                if (rock != null)
                {
                    int key = rock.GetHashCode();
                    if (seen.Add(key) && ArenaFuelCellRules.InBlast(Planar(origin, rock.transform.position)))
                    {
                        int hitsBefore = rock.HitsRemaining;
                        int targetId = ArenaHitProbe.BodyId(rock);
                        rock.ApplyDamage(ArenaFuelCellRules.AsteroidBlastDamage());
                        ArenaHitProbe.AfterAsteroid(ArenaHitProbe.SourceCell, rock, hitsBefore, targetId);
                    }

                    continue;
                }

                ShipHealth ship = hit.GetComponentInParent<ShipHealth>();
                if (ship != null)
                {
                    int key = ship.GetHashCode();
                    if (seen.Add(key))
                    {
                        int damage = ArenaFuelCellRules.PlayerBlastDamage(Planar(origin, ship.transform.position));
                        if (damage > 0)
                        {
                            int hpBefore = ship.Hull + ship.Shield;
                            int targetId = ArenaHitProbe.BodyId(ship);
                            CombatJuice.NoteHitDirection(origin - ship.transform.position);
                            ship.ApplyDamage(damage, DamageCause.FuelCell);
                            ArenaHitProbe.AfterPlayer(ArenaHitProbe.SourceCell, ship, hpBefore, targetId);
                        }
                    }

                    continue;
                }

                ArenaFuelCell other = hit.GetComponentInParent<ArenaFuelCell>();
                if (other != null && other.Live)
                {
                    int key = other.GetHashCode();
                    if (seen.Add(key) && ArenaFuelCellRules.InBlast(Planar(origin, other.transform.position)))
                    {
                        other.Arm(ArenaFuelCellRules.ChainDelay());
                    }
                }
            }

            GameObject player = GameObject.FindGameObjectWithTag(GameTags.Player);
            if (player != null)
            {
                ShipHealth health = player.GetComponent<ShipHealth>();
                if (health != null && seen.Add(health.GetHashCode()))
                {
                    int damage = ArenaFuelCellRules.PlayerBlastDamage(Planar(origin, player.transform.position));
                    if (damage > 0)
                    {
                        int hpBefore = health.Hull + health.Shield;
                        int targetId = ArenaHitProbe.BodyId(health);
                        health.ApplyDamage(damage, DamageCause.FuelCell);
                        ArenaHitProbe.AfterPlayer(ArenaHitProbe.SourceCell, health, hpBefore, targetId);
                    }
                }
            }

            for (int i = _cells.Count - 1; i >= 0; i--)
            {
                ArenaFuelCell other = _cells[i];
                if (other == null || !other.Live)
                {
                    continue;
                }

                if (ArenaFuelCellRules.InBlast(Planar(origin, other.transform.position)))
                {
                    other.Arm(ArenaFuelCellRules.ChainDelay());
                }
            }
        }

        private static void HideVentBeams(Transform root)
        {
            if (root == null)
            {
                return;
            }

            Transform[] nodes = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < nodes.Length; i++)
            {
                Transform node = nodes[i];
                if (node == null)
                {
                    continue;
                }

                if (node.name == "TelegraphVentLane" || node.name == "ArenaPlasmaLane")
                {
                    node.gameObject.SetActive(false);
                }
            }
        }

        private void ClearRoot()
        {
            if (_root != null)
            {
                HideVentBeams(_root);
                _root.gameObject.SetActive(false);
                Destroy(_root.gameObject);
                _root = null;
            }

            _ventElapsed = 0f;
        }

        private void EnsureMaterials()
        {
            if (_cellBody != null)
            {
                return;
            }

            _cellBody = ArenaMechanicsLook.MakeLit("Mat_Arena_FuelCell", ArenaMechanicsLook.Body, ArenaMechanicsLook.Amber, 0.25f);
            _cellAccent = ArenaMechanicsLook.MakeLit("Mat_Arena_FuelCellAccent", ArenaMechanicsLook.Amber, ArenaMechanicsLook.Amber, 0.40f);
            _warnMat = ArenaMechanicsLook.MakeFloorRing("Mat_Arena_FuelWarn", ArenaMechanicsLook.Crimson);
            ArenaMechanicsLook.PaintFuelFill(_warnMat);
            _pylonBody = ArenaMechanicsLook.MakeLit("Mat_Arena_VentPylon", ArenaMechanicsLook.Body, ArenaMechanicsLook.Steel, 0.18f);
            _pylonAccent = ArenaMechanicsLook.MakeLit("Mat_Arena_VentPylonAccent", ArenaMechanicsLook.Steel, ArenaMechanicsLook.Steel, 0.28f);
            _ventTelegraph = ArenaMechanicsLook.MakeLit("Mat_Arena_VentTelegraph", ArenaMechanicsLook.Amber, ArenaMechanicsLook.Amber, 0.55f);
            _ventLane = ArenaMechanicsLook.MakeLit("Mat_Arena_VentLane", ArenaMechanicsLook.Crimson, ArenaMechanicsLook.Crimson, 0.75f);
            _pillarBody = ArenaMechanicsLook.MakeLit("Mat_Arena_Reactor", ArenaMechanicsLook.Body, ArenaMechanicsLook.Steel, 0.22f);
            _pillarAccent = ArenaMechanicsLook.MakeLit("Mat_Arena_ReactorAccent", ArenaMechanicsLook.Steel, ArenaMechanicsLook.Amber, 0.30f);
            _boostMat = ArenaMechanicsLook.MakeFloorRing("Mat_Arena_Boost", ArenaMechanicsLook.Steel);
            _buoyBody = ArenaMechanicsLook.MakeLit("Mat_Arena_BoostBuoy", ArenaMechanicsLook.Body, ArenaMechanicsLook.Steel, 0.18f);
            _buoyAccent = ArenaMechanicsLook.MakeLit("Mat_Arena_BoostBuoyAccent", ArenaMechanicsLook.Amber, ArenaMechanicsLook.Amber, 0.35f);
        }

        private Material RemapCell(string meshName, Material imported)
        {
            if (WorldArenaPalette.IsAccentSlot(meshName))
            {
                return _cellAccent;
            }

            return _cellBody;
        }

        private Material RemapPylon(string meshName, Material imported)
        {
            if (WorldArenaPalette.IsAccentSlot(meshName))
            {
                return _pylonAccent;
            }

            return _pylonBody;
        }

        private Material RemapBuoy(string meshName, Material imported)
        {
            if (WorldArenaPalette.IsAccentSlot(meshName))
            {
                return _buoyAccent;
            }

            return _buoyBody;
        }

        private static float Planar(Vector3 a, Vector3 b)
        {
            float dx = a.x - b.x;
            float dz = a.z - b.z;
            return Mathf.Sqrt((dx * dx) + (dz * dz));
        }
    }
}
