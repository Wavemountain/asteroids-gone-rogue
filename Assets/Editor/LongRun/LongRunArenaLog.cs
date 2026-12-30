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
    public static partial class LongRunArenaLog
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

        struct EnemySnap
        {
            public int Hp;
            public Vector3 Pos;
            public bool Boss;
        }

        static readonly Dictionary<int, EnemySnap> EnemyHp = new Dictionary<int, EnemySnap>();
        static readonly Dictionary<int, Vector3> Rocks = new Dictionary<int, Vector3>();
        static readonly List<Vector3> CellAt = new List<Vector3>();
        static readonly int[] VentPhase = new int[ArenaVentRules.PairCount];
        static readonly HashSet<string> ArtOkNames = new HashSet<string>();
        static readonly HashSet<string> ArtMissingNames = new HashSet<string>();
        static readonly HashSet<int> CountedEnemyDeaths = new HashSet<int>();
        static readonly HashSet<int> FuelKillIds = new HashSet<int>();
        static readonly HashSet<int> VentKillIds = new HashSet<int>();
        static readonly List<float> VentCycleT = new List<float>();
        static readonly List<int> VentCycleWave = new List<int>();
        static readonly List<int> VentCyclePair = new List<int>();
        static readonly List<int> VentCyclePhase = new List<int>();
        static readonly List<float> BoostT = new List<float>();
        static readonly List<bool> BoostOn = new List<bool>();
        static string _outDir = string.Empty;
        static bool _absorbed;
        static bool _artNoted;
        static int _wave = -1;
        static int _cellsSeen;
        static int _cellsLive;
        static int _fuelSpawned;
        static int _fuelDetonations;
        static int _fuelEnemyHits;
        static int _fuelEnemyKills;
        static int _fuelAsteroidHits;
        static int _fuelAsteroidDestroyed;
        static int _fuelBossHits;
        static int _fuelPlayerHits;
        static int _fuelPlayerDeaths;
        static int _fuelPlayerOver;
        static int _w1EnemyKills;
        static int _ventsLive;
        static int _ventsSeen;
        static int _ventCycles;
        static int _ventEnemyHits;
        static int _ventEnemyKills;
        static int _ventBossHits;
        static int _ventPlayerHits;
        static int _ventPlayerDeaths;
        static int _ventPlayerOver;
        static int _ventMaxActive;
        static int _w2EnemyKills;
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
        static int _ventStartWave = -1;
        static int _ventStartShot;
        static bool _probeArmed;
        static bool _boostInside;
        static bool _boostActive;
        static float _boostLeftAt = -1f;
        static float _boostOpenedAt = -1f;
        static float _lastElapsed;
        static int _lastWorld;
        static int _lastWave;
        static int _lastCredits;
        static int _lastLives;
        static long _damageBytes;
        static float _waveAge;
        static int _artOk;
        static int _artMissing;

        public static void Reset()
        {
            EnemyHp.Clear();
            Rocks.Clear();
            CellAt.Clear();
            ArtOkNames.Clear();
            ArtMissingNames.Clear();
            CountedEnemyDeaths.Clear();
            FuelKillIds.Clear();
            VentKillIds.Clear();
            VentCycleT.Clear();
            VentCycleWave.Clear();
            VentCyclePair.Clear();
            VentCyclePhase.Clear();
            BoostT.Clear();
            BoostOn.Clear();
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
            _fuelEnemyKills = 0;
            _fuelAsteroidHits = 0;
            _fuelAsteroidDestroyed = 0;
            _fuelBossHits = 0;
            _fuelPlayerHits = 0;
            _fuelPlayerDeaths = 0;
            _fuelPlayerOver = 0;
            _w1EnemyKills = 0;
            _ventsLive = 0;
            _ventsSeen = 0;
            _ventCycles = 0;
            _ventEnemyHits = 0;
            _ventEnemyKills = 0;
            _ventBossHits = 0;
            _ventPlayerHits = 0;
            _ventPlayerDeaths = 0;
            ResetDetonationLog();
            _ventPlayerOver = 0;
            _ventMaxActive = 0;
            _w2EnemyKills = 0;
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
            _ventStartWave = -1;
            _ventStartShot = 0;
            Disarm();
            _boostInside = false;
            _boostActive = false;
            _boostLeftAt = -1f;
            _boostOpenedAt = -1f;
            _lastElapsed = 0f;
            _lastWorld = 0;
            _lastWave = 0;
            _lastCredits = 0;
            _lastLives = 0;
            _damageBytes = 0;
            _waveAge = 0f;
            _artOk = 0;
            _artMissing = 0;
        }

        public static void Bind(string outDir)
        {
            _outDir = outDir ?? string.Empty;
            Arm();
        }

        public static void Arm()
        {
            ArenaHitProbe.Hit = OnArenaHit;
            _probeArmed = true;
            InstallDetonationLoop();
        }

        public static void Disarm()
        {
            if (ArenaHitProbe.Hit == OnArenaHit)
            {
                ArenaHitProbe.Hit = null;
            }

            _probeArmed = false;
            RemoveDetonationLoop();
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

            string dir = _outDir;
            Reset();
            _outDir = dir;
            for (int i = 0; i < lines.Length; i++)
            {
                AbsorbLine(lines[i]);
            }

            RecountArt();
            Arm();
            _ventMaxActive = MaxActiveVentPairs(VentCycleT, VentCycleWave, VentCyclePair, VentCyclePhase);
            float boostSeconds;
            int boostActivations;
            BoostTotals(BoostT, BoostOn, _lastElapsed, out boostActivations, out boostSeconds);
            _boostActivations = boostActivations;
            _boostSeconds = boostSeconds;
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
            _lastElapsed = elapsed;
            _lastWorld = world;
            _lastWave = wave;
            _lastCredits = credits;
            _lastLives = lives;

            if (!combat)
            {
                CloseBoost(elapsed, world, wave, credits, lives);
                NoteEnemyDeaths(elapsed, world, wave, credits, lives);
                return 0;
            }

            if (wave != _wave)
            {
                CloseBoost(elapsed, world, wave, credits, lives);
                NoteEnemyDeaths(elapsed, world, wave, credits, lives);
                _wave = wave;
                _waveAge = 0f;
                _ventStartWave = wave;
                _ventStartShot = 0;
                _cellsLive = 0;
                _ventsLive = 0;
                CellAt.Clear();
                EnemyHp.Clear();
                Rocks.Clear();
                CountedEnemyDeaths.Clear();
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

            if (!_probeArmed)
            {
                Arm();
            }

            ReadDamage(elapsed, world, wave, credits, lives);
            count = NoteFuel(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteVents(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteRing(sink, capacity, count, elapsed, world, wave, credits, lives);
            count = NoteArenaShots(sink, capacity, count, elapsed, world, wave, credits, lives);
            NoteEnemyDeaths(elapsed, world, wave, credits, lives);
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
            AppendDetonationSummary(builder);
            builder.Append("\n- Enemy hits: ");
            builder.Append(_fuelEnemyHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Enemies killed by cells: ");
            builder.Append(_fuelEnemyKills.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Asteroid hits: ");
            builder.Append(_fuelAsteroidHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Asteroids destroyed: ");
            builder.Append(_fuelAsteroidDestroyed.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Boss hits: ");
            builder.Append(_fuelBossHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits: ");
            builder.Append(_fuelPlayerHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player deaths: ");
            builder.Append(_fuelPlayerDeaths.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- damage.log W1 fuel cells: ");
            builder.Append(DamageLogComparison(true));
            builder.Append("\n- W1 enemy kills: ");
            builder.Append(_w1EnemyKills.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Share of W1 enemy kills caused by cells: ");
            builder.Append(Share(_fuelEnemyKills, _w1EnemyKills));
            builder.Append("\n- Player hits over 1 dmg: ");
            builder.Append(_fuelPlayerOver.ToString(CultureInfo.InvariantCulture));
            builder.Append(_fuelPlayerOver == 0 ? " (PASS, 0 env instakills)\n" : " (FAIL)\n");
            builder.Append("- Fuel screenshot: ");
            builder.Append(_shotFuel ? "fuel_w1.png\n" : "missing\n");

            builder.Append("\n### W2 Plasma Vents\n");
            builder.Append("- Pairs spawned: ");
            builder.Append(_ventsSeen.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Vents spawned: ");
            builder.Append(_ventsSeen.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Active cycles observed: ");
            builder.Append(_ventCycles.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Max vents active at once: ");
            builder.Append(_ventMaxActive.ToString(CultureInfo.InvariantCulture));
            builder.Append(_ventMaxActive <= 1 ? " (PASS, <= 1)\n" : " (FAIL)\n");
            builder.Append("- Enemy hits: ");
            builder.Append(_ventEnemyHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Enemies killed by vents: ");
            builder.Append(_ventEnemyKills.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Boss hits: ");
            builder.Append(_ventBossHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player hits: ");
            builder.Append(_ventPlayerHits.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Player deaths: ");
            builder.Append(_ventPlayerDeaths.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- damage.log W2 plasma vents: ");
            builder.Append(DamageLogComparison(false));
            builder.Append("\n- W2 enemy kills: ");
            builder.Append(_w2EnemyKills.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Share of W2 enemy kills caused by vents: ");
            builder.Append(Share(_ventEnemyKills, _w2EnemyKills));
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

        static void NoteArt(float elapsed, int world, int wave, int credits, int lives)
        {
            _artNoted = true;
            for (int i = 0; i < ArtKeys.Length; i++)
            {
                string key = ArtKeys[i];
                GameObject prefab = ArtImport.LoadPrefab(key);
                bool disk = File.Exists(ArtImport.AssetPath(key))
                    || File.Exists("Assets/Resources/Art/Import/" + key + ".fbx");
                bool ok = prefab != null && disk;
                NoteArtName(key, ok);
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

            RecountArt();
        }

        static void NoteArtName(string key, bool ok)
        {
            if (key == null || key.Length == 0)
            {
                return;
            }

            if (ok)
            {
                ArtOkNames.Add(key);
                ArtMissingNames.Remove(key);
            }
            else if (!ArtOkNames.Contains(key))
            {
                ArtMissingNames.Add(key);
            }
        }

        static void RecountArt()
        {
            int ok = 0;
            int missing = 0;
            for (int i = 0; i < ArtKeys.Length; i++)
            {
                string key = ArtKeys[i];
                if (ArtOkNames.Contains(key))
                {
                    ok += 1;
                }
                else
                {
                    missing += 1;
                }
            }

            _artOk = ok;
            _artMissing = missing;
            _artNoted = ArtOkNames.Count > 0 || ArtMissingNames.Count > 0;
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
                WriteEvent(
                    elapsed,
                    KindFuelDetonate,
                    "ArenaFuelCell",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"gone\":" + gone.ToString(CultureInfo.InvariantCulture)
                    + ",\"source\":\"cell\"");
            }

            if (live > 0 && !_shotFuel && _waveAge >= 1.2f && LayoutWorld(world) == 1)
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
            int live = 0;
            bool[] seenPair = new bool[ArenaVentRules.PairCount];
            if (vents != null)
            {
                for (int i = 0; i < vents.Length; i++)
                {
                    if (vents[i] == null)
                    {
                        continue;
                    }

                    int pair = vents[i].PairIndex;
                    if (pair >= 0 && pair < seenPair.Length)
                    {
                        if (!seenPair[pair])
                        {
                            seenPair[pair] = true;
                            live += 1;
                        }
                    }
                    else
                    {
                        live += 1;
                    }
                }
            }

            if (live > 0 && live != _ventsLive && _waveAge < 2.5f)
            {
                _ventsSeen += live;
                WriteEvent(
                    elapsed,
                    KindVentSpawn,
                    "ArenaPlasmaVent",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"count\":" + live.ToString(CultureInfo.InvariantCulture)
                    + ",\"pairs\":" + live.ToString(CultureInfo.InvariantCulture));
            }

            _ventsLive = live;
            count = NoteVentWaveStart(sink, capacity, count, elapsed, world, wave, credits, lives);

            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            float ventTime = ArenaMechanicsDirector.VentTime;
            int active = 0;
            bool telegraphOrActive = false;
            bool[] pairActive = new bool[ArenaVentRules.PairCount];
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
                    int phase = ArenaVentRules.PhaseAtExclusive(ventTime, pair, easy);
                    if (phase == ArenaVentRules.PhaseActive)
                    {
                        if (pair >= 0 && pair < pairActive.Length && !pairActive[pair])
                        {
                            pairActive[pair] = true;
                            active += 1;
                        }

                        telegraphOrActive = true;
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

        static int NoteVentWaveStart(
            Note[] sink,
            int capacity,
            int count,
            float elapsed,
            int world,
            int wave,
            int credits,
            int lives)
        {
            if (LayoutWorld(world) != 2)
            {
                return count;
            }

            if (wave != 7 && wave != 9 && wave != 10)
            {
                return count;
            }

            if (_ventStartWave != wave)
            {
                _ventStartWave = wave;
                _ventStartShot = 0;
            }

            int slot = -1;
            if (_ventStartShot <= 0)
            {
                slot = 0;
            }
            else if (_ventStartShot == 1 && _waveAge >= 0.2f)
            {
                slot = 1;
            }
            else if (_ventStartShot == 2 && _waveAge >= 0.5f)
            {
                slot = 2;
            }

            if (slot < 0)
            {
                return count;
            }

            _ventStartShot = slot + 1;
            string frame = "vent_wavestart_w" + wave.ToString(CultureInfo.InvariantCulture)
                + "_f" + slot.ToString(CultureInfo.InvariantCulture) + ".png";
            bool easy = DifficultySettings.Current == DifficultyGrade.Easy;
            float ventTime = ArenaMechanicsDirector.VentTime;
            string extra = ",\"frame\":\"" + frame + "\""
                + ",\"slot\":" + slot.ToString(CultureInfo.InvariantCulture)
                + ",\"age\":" + _waveAge.ToString("0.000", CultureInfo.InvariantCulture)
                + ",\"p0\":" + ArenaVentRules.PhaseAtExclusive(ventTime, 0, easy).ToString(CultureInfo.InvariantCulture)
                + ",\"p1\":" + ArenaVentRules.PhaseAtExclusive(ventTime, 1, easy).ToString(CultureInfo.InvariantCulture)
                + ",\"p2\":" + ArenaVentRules.PhaseAtExclusive(ventTime, 2, easy).ToString(CultureInfo.InvariantCulture);
            WriteEvent(elapsed, KindShot, frame, world, wave, credits, lives, extra);
            if (sink != null && count < capacity)
            {
                sink[count].Frame = frame;
                count += 1;
            }

            return count;
        }

        static void OnArenaHit(ArenaHitProbe.Sample sample)
        {
            bool cell = sample.Source == ArenaHitProbe.SourceCell;
            bool vent = sample.Source == ArenaHitProbe.SourceVent;
            if (!cell && !vent)
            {
                return;
            }

            string kind = cell ? KindFuelHit : KindVentHit;
            ObserveDetonationHit(sample);
            string name = sample.Target ?? string.Empty;
            if (sample.Target == ArenaHitProbe.TargetEnemy)
            {
                if (cell)
                {
                    _fuelEnemyHits += 1;
                    if (sample.Killed)
                    {
                        _fuelEnemyKills += 1;
                        if (sample.TargetId != 0)
                        {
                            FuelKillIds.Add(sample.TargetId);
                        }
                    }
                }
                else
                {
                    _ventEnemyHits += 1;
                    if (sample.Killed)
                    {
                        _ventEnemyKills += 1;
                        if (sample.TargetId != 0)
                        {
                            VentKillIds.Add(sample.TargetId);
                        }
                    }
                }
            }
            else if (sample.Target == ArenaHitProbe.TargetBoss)
            {
                if (cell)
                {
                    _fuelBossHits += 1;
                }
                else
                {
                    _ventBossHits += 1;
                }
            }
            else if (sample.Target == ArenaHitProbe.TargetAsteroid)
            {
                if (cell)
                {
                    _fuelAsteroidHits += 1;
                    if (sample.Killed)
                    {
                        _fuelAsteroidDestroyed += 1;
                    }
                }
            }
            else if (sample.Target == ArenaHitProbe.TargetPlayer)
            {
                if (cell)
                {
                    _fuelPlayerHits += 1;
                    if (sample.Killed)
                    {
                        _fuelPlayerDeaths += 1;
                    }
                    if (sample.Damage > 1)
                    {
                        _fuelPlayerOver += 1;
                    }
                }
                else
                {
                    _ventPlayerHits += 1;
                    if (sample.Killed)
                    {
                        _ventPlayerDeaths += 1;
                    }
                    if (sample.Damage > 1)
                    {
                        _ventPlayerOver += 1;
                    }
                }
            }

            float eventTime = _lastElapsed;
            int eventWorld = _lastWorld;
            int eventWave = _lastWave;
            int eventCredits = _lastCredits;
            int eventLives = _lastLives;
            if (sample.Target == ArenaHitProbe.TargetPlayer)
            {
                CurrentContext(out eventTime, out eventWorld, out eventWave, out eventCredits, out eventLives);
            }

            WriteEvent(
                eventTime,
                kind,
                name,
                eventWorld,
                eventWave,
                eventCredits,
                eventLives,
                ",\"amount\":" + sample.Damage.ToString(CultureInfo.InvariantCulture)
                + ",\"source\":\"" + (sample.Source ?? string.Empty) + "\""
                + ",\"target\":\"" + name + "\""
                + ",\"killed\":" + (sample.Killed ? "true" : "false")
                + (sample.Killed ? ",\"kill\":true" : string.Empty));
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
            NoteBoost(insideBoost, elapsed, world, wave, credits, lives);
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

            if (_probeArmed)
            {
                return;
            }


            int amount = DamageAmount(line);
            if (fuel)
            {
                _fuelPlayerHits += 1;
                if (PlayerDied(line))
                {
                    _fuelPlayerDeaths += 1;
                }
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
                    ",\"amount\":" + amount.ToString(CultureInfo.InvariantCulture) + ",\"source\":\"" + (fuel ? "cell" : "vent") + "\",\"target\":\"player\",\"killed\":" + (PlayerDied(line) ? "true" : "false"));
            }
            else
            {
                _ventPlayerHits += 1;
                if (PlayerDied(line))
                {
                    _ventPlayerDeaths += 1;
                }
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
                    ",\"amount\":" + amount.ToString(CultureInfo.InvariantCulture) + ",\"source\":\"" + (fuel ? "cell" : "vent") + "\",\"target\":\"player\",\"killed\":" + (PlayerDied(line) ? "true" : "false"));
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

                    EnemySnap snap;
                    snap.Hp = enemies[i].CurrentHp;
                    snap.Pos = enemies[i].transform.position;
                    snap.Boss = enemies[i].IsBoss;
                    EnemyHp[enemies[i].GetEntityId().GetHashCode()] = snap;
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

        static int CountEnemyDrops(List<Vector3> origins, float radius, bool bossOnly)
        {
            int hits = 0;
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            HashSet<int> seen = new HashSet<int>();
            if (enemies != null)
            {
                for (int i = 0; i < enemies.Length; i++)
                {
                    EnemySeeker enemy = enemies[i];
                    if (enemy == null)
                    {
                        continue;
                    }

                    int key = enemy.GetEntityId().GetHashCode();
                    seen.Add(key);
                    EnemySnap before;
                    if (!EnemyHp.TryGetValue(key, out before))
                    {
                        continue;
                    }

                    if (before.Boss != bossOnly)
                    {
                        continue;
                    }

                    if (enemy.CurrentHp < before.Hp && NearAny(origins, enemy.transform.position, radius))
                    {
                        hits += 1;
                    }
                }
            }

            foreach (KeyValuePair<int, EnemySnap> pair in EnemyHp)
            {
                if (seen.Contains(pair.Key) || pair.Value.Boss != bossOnly)
                {
                    continue;
                }

                if (NearAny(origins, pair.Value.Pos, radius))
                {
                    hits += 1;
                }
            }

            return hits;
        }

        static int CountEnemyKills(List<Vector3> origins, float radius, HashSet<int> credited)
        {
            int kills = 0;
            HashSet<int> live = LiveEnemyIds();
            foreach (KeyValuePair<int, EnemySnap> pair in EnemyHp)
            {
                if (pair.Value.Boss || credited.Contains(pair.Key))
                {
                    continue;
                }

                bool gone = !live.Contains(pair.Key);
                bool deadNow = false;
                if (!gone)
                {
                    EnemySeeker enemy = FindEnemy(pair.Key);
                    deadNow = enemy == null || enemy.CurrentHp <= 0;
                }

                if ((gone || deadNow) && pair.Value.Hp > 0 && NearAny(origins, pair.Value.Pos, radius))
                {
                    credited.Add(pair.Key);
                    kills += 1;
                }
            }

            return kills;
        }

        static HashSet<int> LiveEnemyIds()
        {
            HashSet<int> live = new HashSet<int>();
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies == null)
            {
                return live;
            }

            for (int i = 0; i < enemies.Length; i++)
            {
                if (enemies[i] != null && enemies[i].CurrentHp > 0)
                {
                    live.Add(enemies[i].GetEntityId().GetHashCode());
                }
            }

            return live;
        }

        static EnemySeeker FindEnemy(int key)
        {
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (enemies == null)
            {
                return null;
            }

            for (int i = 0; i < enemies.Length; i++)
            {
                if (enemies[i] != null && enemies[i].GetEntityId().GetHashCode() == key)
                {
                    return enemies[i];
                }
            }

            return null;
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

        static void NoteVentHits(int pair, float elapsed, int world, int wave, int credits, int lives)
        {
            EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            HashSet<int> seen = new HashSet<int>();
            if (enemies != null)
            {
                for (int i = 0; i < enemies.Length; i++)
                {
                    EnemySeeker enemy = enemies[i];
                    if (enemy == null)
                    {
                        continue;
                    }

                    int key = enemy.GetEntityId().GetHashCode();
                    seen.Add(key);
                    if (!ArenaVentRules.InsideBeam(pair, enemy.transform.position.x, enemy.transform.position.z))
                    {
                        continue;
                    }

                    EnemySnap before;
                    if (!EnemyHp.TryGetValue(key, out before))
                    {
                        continue;
                    }

                    if (enemy.CurrentHp < before.Hp)
                    {
                        bool boss = enemy.IsBoss || before.Boss;
                        if (boss)
                        {
                            _ventBossHits += 1;
                        }
                        else
                        {
                            _ventEnemyHits += 1;
                        }

                        WriteEvent(
                            elapsed,
                            KindVentHit,
                            boss ? "boss" : "enemy",
                            world,
                            wave,
                            credits,
                            lives,
                            ",\"amount\":" + (before.Hp - enemy.CurrentHp).ToString(CultureInfo.InvariantCulture)
                            + ",\"pair\":" + pair.ToString(CultureInfo.InvariantCulture));
                    }

                    if (!before.Boss && before.Hp > 0 && enemy.CurrentHp <= 0 && VentKillIds.Add(key))
                    {
                        _ventEnemyKills += 1;
                        WriteEvent(
                            elapsed,
                            KindVentHit,
                            "enemy",
                            world,
                            wave,
                            credits,
                            lives,
                            ",\"amount\":0,\"kill\":true,\"pair\":" + pair.ToString(CultureInfo.InvariantCulture));
                    }
                }
            }

            foreach (KeyValuePair<int, EnemySnap> pairSnap in EnemyHp)
            {
                if (seen.Contains(pairSnap.Key) || pairSnap.Value.Boss)
                {
                    continue;
                }

                if (!ArenaVentRules.InsideBeam(pair, pairSnap.Value.Pos.x, pairSnap.Value.Pos.z))
                {
                    continue;
                }

                if (pairSnap.Value.Hp > 0)
                {
                    _ventEnemyHits += 1;
                    WriteEvent(
                        elapsed,
                        KindVentHit,
                        "enemy",
                        world,
                        wave,
                        credits,
                        lives,
                        ",\"amount\":" + pairSnap.Value.Hp.ToString(CultureInfo.InvariantCulture)
                        + ",\"pair\":" + pair.ToString(CultureInfo.InvariantCulture));
                    if (VentKillIds.Add(pairSnap.Key))
                    {
                        _ventEnemyKills += 1;
                        WriteEvent(
                            elapsed,
                            KindVentHit,
                            "enemy",
                            world,
                            wave,
                            credits,
                            lives,
                            ",\"amount\":0,\"kill\":true,\"pair\":" + pair.ToString(CultureInfo.InvariantCulture));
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

            float t = ReadFloat(line, "t");
            if (t > _lastElapsed)
            {
                _lastElapsed = t;
            }

            if (line.IndexOf("\"kind\":\"" + KindArt + "\"", StringComparison.Ordinal) >= 0)
            {
                NoteArtName(ReadString(line, "name"), line.IndexOf("\"ok\":true", StringComparison.Ordinal) >= 0);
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
                _fuelEnemyKills += ReadInt(line, "enemyKills");
                _fuelBossHits += ReadInt(line, "bossHits");
                _fuelAsteroidHits += ReadInt(line, "asteroidHits");
                int destroyed = ReadInt(line, "asteroidDestroyed");
                _fuelAsteroidDestroyed += destroyed > 0 ? destroyed : ReadInt(line, "asteroidHits");
            }
            else if (line.IndexOf("\"kind\":\"" + KindFuelProximity + "\"", StringComparison.Ordinal) >= 0)
            {
                AbsorbDetonation(line);
            }
            else if (line.IndexOf("\"kind\":\"" + KindFuelHit + "\"", StringComparison.Ordinal) >= 0)
            {
                AbsorbFuelHit(line);
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentSpawn + "\"", StringComparison.Ordinal) >= 0)
            {
                int n = ReadInt(line, "pairs");
                if (n <= 0)
                {
                    n = ReadInt(line, "count");
                }

                _ventsSeen += n;
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentCycle + "\"", StringComparison.Ordinal) >= 0)
            {
                int phase = ReadInt(line, "phase");
                if (phase == ArenaVentRules.PhaseActive)
                {
                    _ventCycles += 1;
                }

                VentCycleT.Add(ReadFloat(line, "t"));
                VentCycleWave.Add(ReadInt(line, "wave"));
                VentCyclePair.Add(ReadInt(line, "pair"));
                VentCyclePhase.Add(phase);
            }
            else if (line.IndexOf("\"kind\":\"" + KindVentHit + "\"", StringComparison.Ordinal) >= 0)
            {
                AbsorbVentHit(line);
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
                bool on = line.IndexOf("\"on\":true", StringComparison.Ordinal) >= 0;
                BoostT.Add(ReadFloat(line, "t"));
                BoostOn.Add(on);
                if (on)
                {
                    _boostActivations += 1;
                }
            }
            else if (line.IndexOf("\"kind\":\"enemy_kill\"", StringComparison.Ordinal) >= 0)
            {
                int layout = LayoutWorld(ReadInt(line, "world"));
                if (layout == 1)
                {
                    _w1EnemyKills += 1;
                    if (line.IndexOf("\"by\":\"fuel\"", StringComparison.Ordinal) >= 0)
                    {
                        // Kill credit already comes from fuel_detonate.enemyKills.
                    }
                }
                else if (layout == 2)
                {
                    _w2EnemyKills += 1;
                }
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

        static void NoteBoost(bool inside, float elapsed, int world, int wave, int credits, int lives)
        {
            if (inside)
            {
                _boostLeftAt = -1f;
                if (!_boostActive)
                {
                    _boostActive = true;
                    _boostOpenedAt = elapsed;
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

                _boostSeconds += Time.deltaTime;
                return;
            }

            if (!_boostActive)
            {
                return;
            }

            if (_boostLeftAt < 0f)
            {
                _boostLeftAt = elapsed;
            }

            float sinceExit = elapsed - _boostLeftAt;
            if (sinceExit < ArenaRingRules.DecaySeconds)
            {
                _boostSeconds += Time.deltaTime;
                return;
            }

            CloseBoost(elapsed, world, wave, credits, lives);
        }

        static void CloseBoost(float elapsed, int world, int wave, int credits, int lives)
        {
            if (!_boostActive)
            {
                return;
            }

            if (_boostOpenedAt >= 0f && elapsed > _boostOpenedAt)
            {
                float span = elapsed - _boostOpenedAt;
                if (span > _boostSeconds)
                {
                    _boostSeconds = span;
                }
            }

            _boostActive = false;
            _boostLeftAt = -1f;
            _boostOpenedAt = -1f;
            WriteEvent(
                elapsed,
                KindBoost,
                "ArenaBoostZone",
                world,
                wave,
                credits,
                lives,
                ",\"on\":false");
        }

        static void NoteEnemyDeaths(float elapsed, int world, int wave, int credits, int lives)
        {
            HashSet<int> live = LiveEnemyIds();
            int layout = LayoutWorld(world);
            foreach (KeyValuePair<int, EnemySnap> pair in EnemyHp)
            {
                if (pair.Value.Boss || pair.Value.Hp <= 0 || CountedEnemyDeaths.Contains(pair.Key))
                {
                    continue;
                }

                bool gone = !live.Contains(pair.Key);
                if (!gone)
                {
                    EnemySeeker enemy = FindEnemy(pair.Key);
                    gone = enemy == null || enemy.CurrentHp <= 0;
                }

                if (!gone)
                {
                    continue;
                }

                CountedEnemyDeaths.Add(pair.Key);
                string by = "other";
                if (FuelKillIds.Contains(pair.Key))
                {
                    by = "fuel";
                }
                else if (VentKillIds.Contains(pair.Key))
                {
                    by = "vent";
                }

                if (layout == 1)
                {
                    _w1EnemyKills += 1;
                }
                else if (layout == 2)
                {
                    _w2EnemyKills += 1;
                }

                WriteEvent(
                    elapsed,
                    "enemy_kill",
                    "enemy",
                    world,
                    wave,
                    credits,
                    lives,
                    ",\"by\":\"" + by + "\"");
            }
        }

        public static int MaxActiveVentPairs(
            List<float> times,
            List<int> waves,
            List<int> pairs,
            List<int> phases)
        {
            if (times == null || waves == null || pairs == null || phases == null)
            {
                return 0;
            }

            int n = times.Count;
            if (waves.Count < n)
            {
                n = waves.Count;
            }

            if (pairs.Count < n)
            {
                n = pairs.Count;
            }

            if (phases.Count < n)
            {
                n = phases.Count;
            }

            int[] order = new int[n];
            for (int i = 0; i < n; i++)
            {
                order[i] = i;
            }

            for (int i = 1; i < n; i++)
            {
                int key = order[i];
                int j = i - 1;
                while (j >= 0 && (times[order[j]] > times[key] || (times[order[j]] == times[key] && order[j] > key)))
                {
                    order[j + 1] = order[j];
                    j -= 1;
                }

                order[j + 1] = key;
            }

            bool[] active = new bool[ArenaVentRules.PairCount];
            int wave = int.MinValue;
            int live = 0;
            int max = 0;
            for (int k = 0; k < n; k++)
            {
                int i = order[k];
                if (waves[i] != wave)
                {
                    wave = waves[i];
                    live = 0;
                    for (int p = 0; p < active.Length; p++)
                    {
                        active[p] = false;
                    }
                }

                int pair = pairs[i];
                if (pair < 0 || pair >= active.Length)
                {
                    continue;
                }

                bool now = phases[i] == ArenaVentRules.PhaseActive;
                if (now && !active[pair])
                {
                    active[pair] = true;
                    live += 1;
                }
                else if (!now && active[pair])
                {
                    active[pair] = false;
                    live -= 1;
                }

                if (live > max)
                {
                    max = live;
                }
            }

            return max;
        }

        public static void BoostTotals(
            List<float> times,
            List<bool> ons,
            float closeAt,
            out int activations,
            out float seconds)
        {
            activations = 0;
            seconds = 0f;
            if (times == null || ons == null)
            {
                return;
            }

            int n = times.Count < ons.Count ? times.Count : ons.Count;
            float openAt = -1f;
            float lastT = closeAt;
            for (int i = 0; i < n; i++)
            {
                float t = times[i];
                if (t > lastT)
                {
                    lastT = t;
                }

                if (ons[i])
                {
                    activations += 1;
                    if (openAt < 0f)
                    {
                        openAt = t;
                    }
                }
                else if (openAt >= 0f)
                {
                    if (t > openAt)
                    {
                        seconds += t - openAt;
                    }

                    openAt = -1f;
                }
            }

            float end = closeAt > lastT ? closeAt : lastT;
            if (openAt >= 0f && end > openAt)
            {
                seconds += end - openAt;
            }
        }

        static void AbsorbFuelHit(string line)
        {
            string name = ReadString(line, "name");
            if (name.Length == 0)
            {
                name = ReadString(line, "target");
            }

            bool killed = line.IndexOf("\"kill\":true", StringComparison.Ordinal) >= 0
                || line.IndexOf("\"killed\":true", StringComparison.Ordinal) >= 0;
            int amount = ReadInt(line, "amount");
            if ((name == "player") && killed)
            {
                _fuelPlayerDeaths += 1;
            }
            if (name == "player" || name.Length == 0)
            {
                _fuelPlayerHits += 1;
                if (amount > 1)
                {
                    _fuelPlayerOver += 1;
                }

                return;
            }

            if (name == "boss")
            {
                _fuelBossHits += 1;
                return;
            }

            if (name == "asteroid")
            {
                _fuelAsteroidHits += 1;
                if (killed)
                {
                    _fuelAsteroidDestroyed += 1;
                }

                return;
            }

            _fuelEnemyHits += 1;
            if (killed && amount > 0)
            {
                _fuelEnemyKills += 1;
            }
            else if (killed && amount <= 0)
            {
                _fuelEnemyKills += 1;
                _fuelEnemyHits -= 1;
            }
        }

        static void AbsorbVentHit(string line)
        {
            string name = ReadString(line, "name");
            if (name.Length == 0)
            {
                name = ReadString(line, "target");
            }

            bool killed = line.IndexOf("\"kill\":true", StringComparison.Ordinal) >= 0
                || line.IndexOf("\"killed\":true", StringComparison.Ordinal) >= 0;
            int amount = ReadInt(line, "amount");
            if ((name == "player") && killed)
            {
                _ventPlayerDeaths += 1;
            }
            if (name == "player")
            {
                _ventPlayerHits += 1;
                if (amount > 1)
                {
                    _ventPlayerOver += 1;
                }

                return;
            }

            if (name == "boss")
            {
                _ventBossHits += 1;
                return;
            }

            if (killed && amount <= 0)
            {
                _ventEnemyKills += 1;
                return;
            }

            _ventEnemyHits += 1;
            if (killed)
            {
                _ventEnemyKills += 1;
            }
        }

        static string Share(int part, int whole)
        {
            if (whole <= 0)
            {
                return "0.000";
            }

            float share = (float)part / (float)whole;
            return share.ToString("0.000", CultureInfo.InvariantCulture);
        }

        static string ReadString(string line, string key)
        {
            string token = "\"" + key + "\":\"";
            int at = line.IndexOf(token, StringComparison.Ordinal);
            if (at < 0)
            {
                return string.Empty;
            }

            int start = at + token.Length;
            int stop = line.IndexOf('"', start);
            if (stop < 0)
            {
                return string.Empty;
            }

            return line.Substring(start, stop - start);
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
