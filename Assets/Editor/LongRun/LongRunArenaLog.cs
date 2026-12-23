using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using AsteroidsGoneRogue;

namespace AsteroidsGoneRogue.EditorTools
{
    /// <summary>
    /// Read-only Arena Lift observer. Counts live fuel cells, vents, boosts,
    /// and the World 3 pillar. Writes events.jsonl and named frames. Does not
    /// move bodies, change health, or spawn anything.
    /// </summary>
    public static class LongRunArenaLog
    {
        public const string KindArt = "arena_art";
        public const string KindShot = "arena_shot";
        public const string KindFuelSpawn = "fuel_spawn";
        public const string KindFuelDetonate = "fuel_detonate";
        public const string KindFuelHit = "fuel_hit";
        public const string KindVentSpawn = "vent_spawn";
        public const string KindVentCycle = "vent_cycle";
        public const string KindVentHit = "vent_hit";
        public const string KindRing = "ring_setup";
        public const string KindBoost = "boost";
        public const string KindSpawn = "ring_spawn";

        public struct Note
        {
            public string Frame;
        }

        static readonly string[] ArtKeys =
        {
            "Arena_CoverRock_01",
            "Arena_CoverRock_02",
            "Arena_HazardPylon",
            "Arena_NavBuoy",
            "Edge_Wreck_Hull",
            "Edge_SpokeStub",
            "Edge_MiningRig",
            "Edge_Monolith_Core",
            "Boss_WorldGuardian",
        };

        static readonly Dictionary<int, int> EnemyHp = new Dictionary<int, int>();
        static readonly Dictionary<int, Vector3> Rocks = new Dictionary<int, Vector3>();
        static readonly List<Vector3> CellAt = new List<Vector3>();
        static readonly int[] VentPhase = new int[ArenaVentRules.PairCount];
        static string _outDir = string.Empty;
        static bool _absorbed;
        static bool _artNoted;
        static int _wave = -1;
        static int _cellsSeen;
        static int _cellsLive;
        static int _fuelSpawned;
        static int _fuelDetonations;
        static int _fuelEnemyHits;
        static int _fuelAsteroidHits;
        static int _fuelPlayerHits;
        static int _fuelPlayerOver;
        static int _ventsSeen;
        static int _ventCycles;
        static int _ventEnemyHits;
        static int _ventBossHits;
        static int _ventPlayerHits;
        static int _ventPlayerOver;
        static int _ventMaxActive;
        static int _boostsSeen;
        static int _boostActivations;
        static float _boostSeconds;
        static int _pillarSpawns;
        static int _pillarInside;
        static bool _pillarActive;
        static float _pillarRadius;
        static float _boostRadius;
        static float _boostOrbit;
        static bool _shotW1;
        static bool _shotW2;
        static bool _shotW3;
        static bool _shotFuel;
        static bool _shotVent;
        static bool _shotRing;
        static bool _boostInside;
        static long _damageBytes;
        static float _waveAge;
        static int _artOk;
        static int _artMissing;

        public static void Reset()
        {
            EnemyHp.Clear();
            Rocks.Clear();
            CellAt.Clear();
            for (int i = 0; i < VentPhase.Length; i++)
            {
                VentPhase[i] = -1;
            }

            _outDir = string.Empty;
            _absorbed = false;
            _artNoted = false;
            _wave = -1;
            _cellsSeen = 0;
            _cellsLive = 0;
            _fuelSpawned = 0;
            _fuelDetonations = 0;
            _fuelEnemyHits = 0;
            _fuelAsteroidHits = 0;
            _fuelPlayerHits = 0;
            _fuelPlayerOver = 0;
            _ventsSeen = 0;
            _ventCycles = 0;
            _ventEnemyHits = 0;
            _ventBossHits = 0;
            _ventPlayerHits = 0;
            _ventPlayerOver = 0;
            _ventMaxActive = 0;
            _boostsSeen = 0;
            _boostActivations = 0;
            _boostSeconds = 0f;
            _pillarSpawns = 0;
            _pillarInside = 0;
            _pillarActive = false;
            _pillarRadius = 0f;
            _boostRadius = 0f;
            _boostOrbit = 0f;
            _shotW1 = false;
            _shotW2 = false;
            _shotW3 = false;
            _shotFuel = false;
            _shotVent = false;
            _shotRing = false;
            _boostInside = false;
            _damageBytes = 0;
            _waveAge = 0f;
            _artOk = 0;
            _artMissing = 0;
        }

        public static void Bind(string outDir)
        {
            _outDir = outDir ?? string.Empty;
        }

        public static void AbsorbEventsOnce(string path)
        {
            if (_absorbed)
            {
                return;
            }

            AbsorbEvents(path);
            _absorbed = true;
        }

        public static void AbsorbEvents(string path)
        {
            if (path == null || path.Length == 0 || !File.Exists(path))
            {
                return;
            }

            string[] lines;
            try
            {
                lines = File.ReadAllLines(path);
            }
            catch (IOException)
            {
                return;
            }

            ResetCountersKeepArt();
            for (int i = 0; i < lines.Length; i++)
            {
                AbsorbLine(lines[i]);
            }
        }

        public static int Poll(
            Note[] sink,
            int capacity,
            int world,
            int wave,
            float elapsed,
            bool combat,
            int credits,
            int lives)
        {
            int count = 0;
            if (!combat)
            {
                return 0;
            }

            if (wave != _wave)
            {
                _wave = wave;
                _waveAge = 0f;
                _cellsLive = 0;
                CellAt.Clear();
                EnemyHp.Clear();
                Rocks.Clear();
                for (int i = 0; i < VentPhase.Length; i++)
                {
                    VentPhase[i] = -1;
                }
            }
            else
            {
                _waveAge += Time.deltaTime;
            }

            if (!_artNoted)
            {
                NoteArt(elapsed, world, wave, credits, lives);
            }

            ReadDamage(elapsed, world, wave, credits, lives);
            count = NoteFuel(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteVents(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteRing(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteArenaShots(sink, capacity, count, elapsed, world, wave, credits, lives);
            SnapshotBodies();
            return count;
        }

        public static string SummaryText()
        {
            StringBuilder builder = new StringBuilder();
            builder.Append("\n## Arena Lift\n");
            builder.Append("\n### ArtImport\n");
            builder.Append("- Arena FBX + Boss_WorldGuardian loaded: ");
            builder.Append(_artOk.ToString(CultureInfo.InvariantCulture));
            builder.Append(" / ");
            builder.Append(ArtKeys.Length.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Missing or fallback imports: ");
            builder.Append(_artMissing.ToString(CultureInfo.InvariantCulture));
            builder.Append(_artMissing == 0 && _artOk == ArtKeys.Length ? " (PASS)\n" : " (FAIL)\n");

            builder.Append("\n### W1 Fuel Cells\n");
            builder.Append("- Cells spawned: ");
            builder.Append(_fuelSpawned.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Detonations: ");
            builder.Append(_fuelDetonations.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Enemy hits: ");
            builder.Append(_fuelEnemyHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Asteroid hits: ");
            builder.Append(_fuelAsteroidHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits: ");
            builder.Append(_fuelPlayerHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits over 1 dmg: ");
            builder.Append(_fuelPlayerOver.ToString(CultureInfo.InvariantCulture));
            builder.Append(_fuelPlayerOver == 0 ? " (PASS, 0 env instakills)\n" : " (FAIL)\n");
            builder.Append("- Fuel screenshot: ");
            builder.Append(_shotFuel ? "fuel_w1.png\n" : "missing\n");

            builder.Append("\n### W2 Plasma Vents\n");
            builder.Append("- Vents spawned: ");
            builder.Append(_ventsSeen.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Active cycles observed: ");
            builder.Append(_ventCycles.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Max vents active at once: ");
            builder.Append(_ventMaxActive.ToString(CultureInfo.InvariantCulture));
            builder.Append(_ventMaxActive <= 1 ? " (PASS, <= 1)\n" : " (FAIL)\n");
            builder.Append("- Enemy hits: ");
            builder.Append(_ventEnemyHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Boss hits: ");
            builder.Append(_ventBossHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits: ");
            builder.Append(_ventPlayerHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits over 1 dmg: ");
            builder.Append(_ventPlayerOver.ToString(CultureInfo.InvariantCulture));
            builder.Append(_ventPlayerOver == 0 ? " (PASS, 0 env instakills)\n" : " (FAIL)\n");
            builder.Append("- Vent screenshot: ");
            builder.Append(_shotVent ? "vent_w2.png\n" : "missing\n");

            builder.Append("\n### W3 Ring Arena\n");
            builder.Append("- Central reactor pillar active: ");
            builder.Append(_pillarActive ? "yes" : "no");
            builder.Append(" r=");
            builder.Append(_pillarRadius.ToString("0.0", CultureInfo.InvariantCulture));
            builder.Append("m\n- Boost zones: ");
            builder.Append(_boostsSeen.ToString(CultureInfo.InvariantCulture));
            builder.Append(" r=");
            builder.Append(_boostRadius.ToString("0.0", CultureInfo.InvariantCulture));
            builder.Append("m at orbit ");
            builder.Append(_boostOrbit.ToString("0.0", CultureInfo.InvariantCulture));
            builder.Append("m\n- Player boost activations: ");
            builder.Append(_boostActivations.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player boost time s: ");
            builder.Append(_boostSeconds.ToString("0.00", CultureInfo.InvariantCulture));
            builder.Append("\n- Spawns inside reactor pillar: ");
            builder.Append(_pillarInside.ToString(CultureInfo.InvariantCulture));
            builder.Append(_pillarInside == 0 ? " (PASS)\n" : " (FAIL)\n");
            builder.Append("- Ring screenshot: ");
            builder.Append(_shotRing ? "ring_w3.png\n" : "missing\n");

            builder.Append("\n### Arena screenshots\n");
            builder.Append("- World 1: ");
            builder.Append(_shotW1 ? "arena_w1.png\n" : "missing\n");
            builder.Append("- World 2: ");
            builder.Append(_shotW2 ? "arena_w2.png\n" : "missing\n");
            builder.Append("- World 3: ");
            builder.Append(_shotW3 ? "arena_w3.png\n" : "missing\n");
            return builder.ToString();
        }

        static void ResetCountersKeepArt()
        {
            string dir = _outDir;
            bool art = _artNoted;
            int ok = _artOk;
            int missing = _artMissing;
            Reset();
            _outDir = dir;
            _artNoted = art;
            _artOk = ok;
            _artMissing = missing;
        }

        static void NoteArt(float elapsed, int world, int wave, int credits, int lives)
        {
            _artNoted = true;
            _artOk = 0;
            _artMissing = 0;
            for (int i = 0; i < ArtKeys.Length; i++)
            {
                string key = ArtKeys[i];
                GameObject prefab = ArtImport.LoadPrefab(key);
                bool disk = File.Exists(ArtImport.AssetPath(key))
                    || File.Exists("Assets/Resources/Art/Import/" + key + ".fbx");
                bool ok = prefab != null && disk;
                if (ok)
                {
                    _artOk += 1;
                }
                else
                {
                    _artMissing += 1;
                }

                WriteEvent(
                    elapsed,
                    KindArt,
                    key,
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"ok\":" + (ok ? "true" : "false")
                    + ",\"loaded\":" + (prefab != null ? "true" : "false")
                    + ",\"disk\":" + (disk ? "true" : "false"));
            }
        }

        static int NoteFuel(
            Note[] sink,
            int capacity,
            int count,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            ArenaFuelCell[] cells = UnityEngine.Object.FindObjectsByType<ArenaFuelCell>();
            int live = 0;
            List<Vector3> now = new List<Vector3>();
            if (cells != null)
            {
                for (int i = 0; i < cells.Length; i++)
                {
                    if (cells[i] == null || !cells[i].Live)
                    {
                        continue;
                    }

                    live += 1;
                    now.Add(cells[i].transform.position);
                }
            }

            if (live > _cellsSeen)
            {
                _cellsSeen = live;
            }

            if (live > 0 && live != _cellsLive && _waveAge < 2.5f)
            {
                _fuelSpawned += live;
                WriteEvent(
                    elapsed,
                    KindFuelSpawn,
                    "ArenaFuelCell",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"count\":" + live.ToString(CultureInfo.InvariantCulture));
            }

            if (_cellsLive > live)
            {
                int gone = _cellsLive - live;
                _fuelDetonations += gone;
                int enemyHits = CountEnemyDrops(CellAt, ArenaFuelCellRules.ExplosionRadius);
                int asteroidHits = CountRockDrops(CellAt, ArenaFuelCellRules.ExplosionRadius);
                _fuelEnemyHits += enemyHits;
                _fuelAsteroidHits += asteroidHits;
                WriteEvent(
                    elapsed,
                    KindFuelDetonate,
                    "ArenaFuelCell",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"gone\":" + gone.ToString(CultureInfo.InvariantCulture)
                    + ",\"enemyHits\":" + enemyHits.ToString(CultureInfo.InvariantCulture)
                    + ",\"asteroidHits\":" + asteroidHits.ToString(CultureInfo.InvariantCulture));
                if (!_shotFuel)
                {
                    _shotFuel = true;
                    count = Offer(sink, capacity, count, "fuel_w1.png", elapsed, world, wave, credits, lives);
                }
            }
            else if (live > 0 && !_shotFuel && _waveAge >= 1.2f && LayoutWorld(world) == 1)
            {
                _shotFuel = true;
                count = Offer(sink, capacity, count, "fuel_w1.png", elapsed, world, wave, credits, lives);
            }

            _cellsLive = live;
            CellAt.Clear();
            CellAt.AddRange(now);
            return count;
        }

        static int NoteVents(
            Note[] sink,
            int capacity,
            int count,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            ArenaPlasmaVent[] vents = UnityEngine.Object.FindObjectsByType<ArenaPlasmaVent>();
            int live = vents == null ? 0 : vents.Length;
            if (live > _ventsSeen)
            {
                _ventsSeen = live;
                WriteEvent(
                    elapsed,
                    KindVentSpawn,
                    "ArenaPlasmaVent",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"count\":" + live.ToString(CultureInfo.InvariantCulture));
            }

            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            int active = 0;
            bool telegraphOrActive = false;
            if (vents != null)
            {
                for (int i = 0; i < vents.Length; i++)
                {
                    ArenaPlasmaVent vent = vents[i];
                    if (vent == null)
                    {
                        continue;
                    }

                    int pair = vent.PairIndex;
                    int phase = ArenaVentRules.PhaseAt(Time.time, pair, easy);
                    if (phase == ArenaVentRules.PhaseActive)
                    {
                        active += 1;
                        telegraphOrActive = true;
                        NoteVentHits(pair);
                    }
                    else if (phase == ArenaVentRules.PhaseTelegraph)
                    {
                        telegraphOrActive = true;
                    }

                    if (pair >= 0 && pair < VentPhase.Length && VentPhase[pair] != phase)
                    {
                        if (phase == ArenaVentRules.PhaseActive)
                        {
                            _ventCycles += 1;
                        }

                        VentPhase[pair] = phase;
                        WriteEvent(
                            elapsed,
                            KindVentCycle,
                            "ArenaPlasmaVent",
                            world,
                            wave,
                            credits,
                            lives,
                            ",\"pair\":" + pair.ToString(CultureInfo.InvariantCulture)
                            + ",\"phase\":" + phase.ToString(CultureInfo.InvariantCulture));
                    }
                }
            }

            if (active > _ventMaxActive)
            {
                _ventMaxActive = active;
            }

            if (telegraphOrActive && !_shotVent && LayoutWorld(world) == 2)
            {
                _shotVent = true;
                count = Offer(sink, capacity, count, "vent_w2.png", elapsed, world, wave, credits, lives);
            }

            return count;
        }

        static int NoteRing(
            Note[] sink,
            int capacity,
            int count,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            ArenaReactorPillar[] pillars = UnityEngine.Object.FindObjectsByType<ArenaReactorPillar>();
            ArenaBoostZone[] boosts = UnityEngine.Object.FindObjectsByType<ArenaBoostZone>();
            int boostCount = boosts == null ? 0 : boosts.Length;
            bool pillar = pillars != null && pillars.Length > 0;
            if (pillar)
            {
                _pillarActive = true;
                _pillarRadius = ArenaRingRules.PillarRadius;
            }

            if (boostCount > _boostsSeen)
            {
                _boostsSeen = boostCount;
                _boostRadius = ArenaRingRules.BoostRadius;
                _boostOrbit = ArenaRingRules.BoostOrbit;
                WriteEvent(
                    elapsed,
                    KindRing,
                    "ArenaReactorPillar",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"pillar\":" + (pillar ? "true" : "false")
                    + ",\"pillarR\":" + ArenaRingRules.PillarRadius.ToString("0.0", CultureInfo.InvariantCulture)
                    + ",\"boosts\":" + boostCount.ToString(CultureInfo.InvariantCulture)
                    + ",\"boostR\":" + ArenaRingRules.BoostRadius.ToString("0.0", CultureInfo.InvariantCulture)
                    + ",\"orbit\":" + ArenaRingRules.BoostOrbit.ToString("0.0", CultureInfo.InvariantCulture));
            }

            if (LayoutWorld(world) == 3 && _waveAge >= 0.4f && _waveAge < 1.2f)
            {
                int inside = CountSpawnsInPillar();
                _pillarSpawns += 1;
                _pillarInside += inside;
                WriteEvent(
                    elapsed,
                    KindSpawn,
                    "ArenaReactorPillar",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"inside\":" + inside.ToString(CultureInfo.InvariantCulture));
            }

            GameObject player = GameObject.FindGameObjectWithTag(GameTags.Player);
            bool insideBoost = player != null
                && ArenaRingRules.EnabledForWorld(world)
                && ArenaRingRules.InsideBoost(player.transform.position.x, player.transform.position.z);
            if (insideBoost)
            {
                _boostSeconds += Time.deltaTime;
                if (!_boostInside)
                {
                    _boostActivations += 1;
                    WriteEvent(
                        elapsed,
                        KindBoost,
                        "ArenaBoostZone",
                        world,
                        wave,
                        credits,
                        lives,
                        ",\"on\":true");
                }
            }

            _boostInside = insideBoost;

            if (pillar && boostCount >= 4 && !_shotRing && _waveAge >= 1.0f && LayoutWorld(world) == 3)
            {
                _shotRing = true;
                count = Offer(sink, capacity, count, "ring_w3.png", elapsed, world, wave, credits, lives);
            }

            return count;
        }

        static int NoteArenaShots(
            Note[] sink,
            int capacity,
            int count,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            if (_waveAge < 1.6f)
            {
                return count;
            }

            int layout = LayoutWorld(world);
            if (layout == 1 && !_shotW1 && (wave == 1 || wave == 2 || wave % 5 == 1 || wave % 5 == 2))
            {
                _shotW1 = true;
                count = Offer(sink, capacity, count, "arena_w1.png", elapsed, world, wave, credits, lives);
            }
            else if (layout == 2 && !_shotW2)
            {
                _shotW2 = true;
                count = Offer(sink, capacity, count, "arena_w2.png", elapsed, world, wave, credits, lives);
            }
            else if (layout == 3 && !_shotW3)
            {
                _shotW3 = true;
                count = Offer(sink, capacity, count, "arena_w3.png", elapsed, world, wave, credits, lives);
            }

            return count;
        }

        static int Offer(
            Note[] sink,
            int capacity,
            int count,
            string frame,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            WriteEvent(
                elapsed,
                KindShot,
                frame,
                world,
                wave,
                credits,
                lives,
                ",\"frame\":\"" + frame + "\"");
            if (sink != null && count < capacity)
            {
                sink[count].Frame = frame;
                count += 1;
            }

            return count;
        }

        static void ReadDamage(float elapsed, int world, int wave, int credits, int lives)
        {
            if (_outDir.Length == 0)
            {
                return;
            }

            string path = Path.Combine(_outDir, "damage.log");
            if (!File.Exists(path))
            {
                return;
            }

            string[] lines;
            try
            {
                lines = File.ReadAllLines(path);
            }
            catch (IOException)
            {
                return;
            }

            long seen = 0;
            for (int i = 0; i < lines.Length; i++)
            {
                seen += 1;
                if (seen <= _damageBytes)
                {
                    continue;
                }

                NoteDamageLine(lines[i], elapsed, world, wave, credits, lives);
            }

            _damageBytes = seen;
        }

        static void NoteDamageLine(string line, float elapsed, int world, int wave, int credits, int lives)
        {
            if (line == null || line.IndexOf("applied=True", StringComparison.Ordinal) < 0)
            {
                return;
            }

            bool fuel = line.IndexOf("cause=FuelCell", StringComparison.Ordinal) >= 0;
            bool vent = line.IndexOf("cause=PlasmaVent", StringComparison.Ordinal) >= 0;
            if (!fuel && !vent)
            {
                return;
            }

            int amount = DamageAmount(line);
            if (fuel)
            {
                _fuelPlayerHits += 1;
                if (amount > 1)
                {
                    _fuelPlayerOver += 1;
                }

                WriteEvent(
                    elapsed,
                    KindFuelHit,
                    "player",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"amount\":" + amount.ToString(CultureInfo.InvariantCulture));
            }
            else
            {
                _ventPlayerHits += 1;
                if (amount > 1)
                {
                    _ventPlayerOver += 1;
                }

                WriteEvent(
                    elapsed,
                    KindVentHit,
                    "player",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"amount\":" + amount.ToString(CultureInfo.InvariantCulture));
            }
        }

        static int DamageAmount(string line)
        {
            int hull = Delta(line, "hull=");
            int shield = Delta(line, "shield=");
            int amount = hull + shield;
            return amount < 0 ? 0 : amount;
        }

        static int Delta(string line, string key)
        {
            int at = line.IndexOf(key, StringComparison.Ordinal);
            if (at < 0)
            {
                return 0;
            }

            int start = at + key.Length;
            int arrow = line.IndexOf("->", start, StringComparison.Ordinal);
            if (arrow < 0)
            {
                return 0;
            }

            int before;
            int after;
            if (!int.TryParse(line.Substring(start, arrow - start), NumberStyles.Integer, CultureInfo.InvariantCulture, out before))
            {
                return 0;
            }

            int end = arrow + 2;
            int stop = end;
            while (stop < line.Length && line[stop] >= '0' && line[stop] <= '9')
            {
                stop += 1;
            }

            if (!int.TryParse(line.Substring(end, stop - end), NumberStyles.Integer, CultureInfo.InvariantCulture, out after))
            {
                return 0;
            }

            int lost = before - after;
            return lost < 0 ? 0 : lost;
        }

        static void SnapshotBodies()
        {
            EnemyHp.Clear();
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies != null)
            {
                for (int i = 0; i < enemies.Length; i++)
                {
                    if (enemies[i] == null)
                    {
                        continue;
                    }

                    EnemyHp[enemies[i].GetEntityId().GetHashCode()] = enemies[i].CurrentHp;
                }
            }

            Rocks.Clear();
            Asteroid[] rocks = UnityEngine.Object.FindObjectsByType<Asteroid>();
            if (rocks != null)
            {
                for (int i = 0; i < rocks.Length; i++)
                {
                    if (rocks[i] == null)
                    {
                        continue;
                    }

                    Rocks[rocks[i].GetEntityId().GetHashCode()] = rocks[i].transform.position;
                }
            }
        }

        static int CountEnemyDrops(List<Vector3> origins, float radius)
        {
            int hits = 0;
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies == null)
            {
                return 0;
            }

            for (int i = 0; i < enemies.Length; i++)
            {
                EnemySeeker enemy = enemies[i];
                if (enemy == null)
                {
                    continue;
                }

                int key = enemy.GetEntityId().GetHashCode();
                int before;
                if (!EnemyHp.TryGetValue(key, out before))
                {
                    continue;
                }

                if (enemy.CurrentHp < before && NearAny(origins, enemy.transform.position, radius))
                {
                    hits += 1;
                }
            }

            return hits;
        }

        static int CountRockDrops(List<Vector3> origins, float radius)
        {
            int hits = 0;
            Dictionary<int, Vector3> now = new Dictionary<int, Vector3>();
            Asteroid[] rocks = UnityEngine.Object.FindObjectsByType<Asteroid>();
            if (rocks != null)
            {
                for (int i = 0; i < rocks.Length; i++)
                {
                    if (rocks[i] == null)
                    {
                        continue;
                    }

                    now[rocks[i].GetEntityId().GetHashCode()] = rocks[i].transform.position;
                }
            }

            foreach (KeyValuePair<int, Vector3> pair in Rocks)
            {
                if (!now.ContainsKey(pair.Key) && NearAny(origins, pair.Value, radius))
                {
                    hits += 1;
                }
            }

            return hits;
        }

        static void NoteVentHits(int pair)
        {
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies == null)
            {
                return;
            }

            for (int i = 0; i < enemies.Length; i++)
            {
                EnemySeeker enemy = enemies[i];
                if (enemy == null)
                {
                    continue;
                }

                if (!ArenaVentRules.InsideBeam(pair, enemy.transform.position.x, enemy.transform.position.z))
                {
                    continue;
                }

                int key = enemy.GetEntityId().GetHashCode();
                int before;
                if (!EnemyHp.TryGetValue(key, out before))
                {
                    continue;
                }

                if (enemy.CurrentHp < before)
                {
                    if (enemy.IsBoss)
                    {
                        _ventBossHits += 1;
                    }
                    else
                    {
                        _ventEnemyHits += 1;
                    }
                }
            }
        }

        static int CountSpawnsInPillar()
        {
            int inside = 0;
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies != null)
            {
                for (int i = 0; i < enemies.Length; i++)
                {
                    if (enemies[i] == null)
                    {
                        continue;
                    }

                    Vector3 at = enemies[i].transform.position;
                    if (ArenaRingRules.InsidePillar(at.x, at.z, 0.4f))
                    {
                        inside += 1;
                    }
                }
            }

            Asteroid[] rocks = UnityEngine.Object.FindObjectsByType<Asteroid>();
            if (rocks != null)
            {
                for (int i = 0; i < rocks.Length; i++)
                {
                    if (rocks[i] == null)
                    {
                        continue;
                    }

                    Vector3 at = rocks[i].transform.position;
                    if (ArenaRingRules.InsidePillar(at.x, at.z, 0.4f))
                    {
                        inside += 1;
                    }
                }
            }

            return inside;
        }

        static bool NearAny(List<Vector3> origins, Vector3 at, float radius)
        {
            float limit = radius * radius;
            for (int i = 0; i < origins.Count; i++)
            {
                float dx = origins[i].x - at.x;
                float dz = origins[i].z - at.z;
                if ((dx * dx) + (dz * dz) <= limit)
                {
                    return true;
                }
            }

            return false;
        }

        static int LayoutWorld(int world)
        {
            return ArenaRingRules.LayoutWorld(world);
        }

        static void AbsorbLine(string line)
        {
            if (line == null || line.Length == 0)
            {
                return;
            }

            if (line.IndexOf("\"kind\":\"" + KindArt + "\"", StringComparison.Ordinal) >= 0)
            {
                if (line.IndexOf("\"ok\":true", StringComparison.Ordinal) >= 0)
                {
                    _artOk += 1;
                }
                else
                {
                    _artMissing += 1;
                }

                _artNoted = true;
            }
            else if (line.IndexOf("\"kind\":\"" + KindFuelSpawn + "\"", StringComparison.Ordinal) >= 0)
            {
                _fuelSpawned += ReadInt(line, "count");
            }
            else if (line.IndexOf("\"kind\":\"" + KindFuelDetonate + "\"", StringComparison.Ordinal) >= 0)
            {
                _fuelDetonations += ReadInt(line, "gone");
                _fuelEnemyHits += ReadInt(line, "enemyHits");
                _fuelAsteroidHits += ReadInt(line, "asteroidHits");
            }
            else if (line.IndexOf("\"kind\":\"" + KindFuelHit + "\"", StringComparison.Ordinal) >= 0)
            {
                _fuelPlayerHits += 1;
                if (ReadInt(line, "amount") > 1)
                {
                    _fuelPlayerOver += 1;
                }
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentSpawn + "\"", StringComparison.Ordinal) >= 0)
            {
                int n = ReadInt(line, "count");
                if (n > _ventsSeen)
                {
                    _ventsSeen = n;
                }
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentCycle + "\"", StringComparison.Ordinal) >= 0)
            {
                if (ReadInt(line, "phase") == ArenaVentRules.PhaseActive)
                {
                    _ventCycles += 1;
                }
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentHit + "\"", StringComparison.Ordinal) >= 0)
            {
                if (line.IndexOf("\"name\":\"player\"", StringComparison.Ordinal) >= 0)
                {
                    _ventPlayerHits += 1;
                    if (ReadInt(line, "amount") > 1)
                    {
                        _ventPlayerOver += 1;
                    }
                }
                else if (line.IndexOf("\"name\":\"boss\"", StringComparison.Ordinal) >= 0)
                {
                    _ventBossHits += 1;
                }
                else
                {
                    _ventEnemyHits += 1;
                }
            }
            else if (line.IndexOf("\"kind\":\"" + KindRing + "\"", StringComparison.Ordinal) >= 0)
            {
                _pillarActive = line.IndexOf("\"pillar\":true", StringComparison.Ordinal) >= 0;
                _pillarRadius = ReadFloat(line, "pillarR");
                _boostsSeen = ReadInt(line, "boosts");
                _boostRadius = ReadFloat(line, "boostR");
                _boostOrbit = ReadFloat(line, "orbit");
            }
            else if (line.IndexOf("\"kind\":\"" + KindBoost + "\"", StringComparison.Ordinal) >= 0)
            {
                _boostActivations += 1;
            }
            else if (line.IndexOf("\"kind\":\"" + KindSpawn + "\"", StringComparison.Ordinal) >= 0)
            {
                _pillarInside += ReadInt(line, "inside");
            }
            else if (line.IndexOf("\"kind\":\"" + KindShot + "\"", StringComparison.Ordinal) >= 0)
            {
                if (line.IndexOf("arena_w1.png", StringComparison.Ordinal) >= 0)
                {
                    _shotW1 = true;
                }
                else if (line.IndexOf("arena_w2.png", StringComparison.Ordinal) >= 0)
                {
                    _shotW2 = true;
                }
                else if (line.IndexOf("arena_w3.png", StringComparison.Ordinal) >= 0)
                {
                    _shotW3 = true;
                }
                else if (line.IndexOf("fuel_w1.png", StringComparison.Ordinal) >= 0)
                {
                    _shotFuel = true;
                }
                else if (line.IndexOf("vent_w2.png", StringComparison.Ordinal) >= 0)
                {
                    _shotVent = true;
                }
                else if (line.IndexOf("ring_w3.png", StringComparison.Ordinal) >= 0)
                {
                    _shotRing = true;
                }
            }
        }

        static int ReadInt(string line, string key)
        {
            string token = "\"" + key + "\":";
            int at = line.IndexOf(token, StringComparison.Ordinal);
            if (at < 0)
            {
                return 0;
            }

            int start = at + token.Length;
            int stop = start;
            if (stop < line.Length && line[stop] == '-')
            {
                stop += 1;
            }

            while (stop < line.Length && line[stop] >= '0' && line[stop] <= '9')
            {
                stop += 1;
            }

            int value;
            if (!int.TryParse(line.Substring(start, stop - start), NumberStyles.Integer, CultureInfo.InvariantCulture, out value))
            {
                return 0;
            }

            return value;
        }

        static float ReadFloat(string line, string key)
        {
            string token = "\"" + key + "\":";
            int at = line.IndexOf(token, StringComparison.Ordinal);
            if (at < 0)
            {
                return 0f;
            }

            int start = at + token.Length;
            int stop = start;
            while (stop < line.Length && ((line[stop] >= '0' && line[stop] <= '9') || line[stop] == '.' || line[stop] == '-'))
            {
                stop += 1;
            }

            float value;
            if (!float.TryParse(line.Substring(start, stop - start), NumberStyles.Float, CultureInfo.InvariantCulture, out value))
            {
                return 0f;
            }

            return value;
        }

        static void WriteEvent(
            float elapsed,
            string kind,
            string name,
            int world,
            int wave,
            int credits,
            int lives,
            string extra)
        {
            if (_outDir.Length == 0)
            {
                return;
            }

            StringBuilder builder = new StringBuilder();
            builder.Append("{\"t\":");
            builder.Append(elapsed.ToString("0.000", CultureInfo.InvariantCulture));
            builder.Append(",\"kind\":\"");
            builder.Append(kind);
            builder.Append("\",\"name\":\"");
            builder.Append(name ?? string.Empty);
            builder.Append("\",\"world\":");
            builder.Append(world.ToString(CultureInfo.InvariantCulture));
            builder.Append(",\"wave\":");
            builder.Append(wave.ToString(CultureInfo.InvariantCulture));
            builder.Append(",\"credits\":");
            builder.Append(credits.ToString(CultureInfo.InvariantCulture));
            builder.Append(",\"lives\":");
            builder.Append(lives.ToString(CultureInfo.InvariantCulture));
            builder.Append(",\"shot\":\"\"");
            if (!string.IsNullOrEmpty(extra))
            {
                builder.Append(extra);
            }

            builder.Append("}\n");
            try
            {
                File.AppendAllText(Path.Combine(_outDir, "events.jsonl"), builder.ToString());
            }
            catch (IOException)
            {
            }
        }
    }
}
