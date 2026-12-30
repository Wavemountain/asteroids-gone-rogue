using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEngine.LowLevel;

namespace AsteroidsGoneRogue.EditorTools
{
    public static partial class LongRunArenaLog
    {
        public const string KindFuelProximity = "fuel_detonate_proximity";
        const float ProximityRadius = 6.5f;

        struct BeforeFuelUpdates { }
        struct AfterFuelUpdates { }

        sealed class WatchedCell
        {
            public ArenaFuelCell Cell;
            public Vector3 Position;
            public bool Logged;
        }

        struct NearbyEnemy
        {
            public int Id;
            public Vector3 Position;
            public bool Boss;
        }

        static readonly List<WatchedCell> WatchedCells = new List<WatchedCell>();
        static readonly Dictionary<int, NearbyEnemy> EnemiesBeforeUpdates = new Dictionary<int, NearbyEnemy>();
        static readonly FieldInfo BossField = typeof(EnemySeeker).GetField("_boss", BindingFlags.Instance | BindingFlags.NonPublic);
        static bool _watchingUpdates;
        static bool _loopInstalled;
        static int _loggedDetonations;
        static int _nearbyEnemyTotal;
        static int _detonationsWithEnemies;
        static int _nearbyBossTotal;
        static void CurrentContext(out float elapsed, out int world, out int wave, out int credits, out int lives)
        {
            elapsed = _lastElapsed;
            if (_clock != null)
            {
                elapsed = _clock();
            }

            world = _lastWorld;
            wave = _lastWave;
            credits = _lastCredits;
            lives = _lastLives;
            GameManager game = GameManager.Live;
            GameSession session = game != null ? game.Session : null;
            if (session != null)
            {
                wave = session.WaveIndex;
                world = WorldCatalog.NumberForWave(wave);
                credits = session.Credits;
                lives = session.Lives;
            }
        }

        static Func<float> _clock;

        public static void SetClock(Func<float> clock)
        {
            _clock = clock;
        }

        static bool PlayerDied(string line)
        {
            int value = HullAfter(line, out bool found);
            return found && value <= 0;
        }

        static int HullAfter(string line, out bool found)
        {
            found = false;
            string[] fields = line.Split(' ');
            for (int i = 0; i < fields.Length; i++)
            {
                if (!fields[i].StartsWith("hull=", StringComparison.Ordinal))
                {
                    continue;
                }

                int arrow = fields[i].IndexOf("->", StringComparison.Ordinal);
                if (arrow < 0)
                {
                    return 0;
                }

                int value;
                found = int.TryParse(fields[i].Substring(arrow + 2), NumberStyles.Integer, CultureInfo.InvariantCulture, out value);
                return value;
            }

            return 0;
        }

        static string DamageLogComparison(bool fuel)
        {
            if (_outDir.Length == 0)
            {
                return "unavailable";
            }

            string path = Path.Combine(_outDir, "damage.log");
            string[] lines;
            try
            {
                lines = File.Exists(path) ? File.ReadAllLines(path) : new string[0];
            }
            catch (IOException)
            {
                return "unavailable";
            }

            string cause = fuel ? "cause=FuelCell" : "cause=PlasmaVent";
            int hits = 0;
            int deaths = 0;
            for (int i = 0; i < lines.Length; i++)
            {
                string line = lines[i];
                if (!line.StartsWith("damage ", StringComparison.Ordinal))
                {
                    continue;
                }

                if (line.IndexOf(" applied=True ", StringComparison.Ordinal) < 0
                    || line.IndexOf(" " + cause + " ", StringComparison.Ordinal) < 0)
                {
                    continue;
                }

                hits += 1;
                if (PlayerDied(line))
                {
                    deaths += 1;
                }
            }

            bool match = fuel
                ? hits == _fuelPlayerHits && deaths == _fuelPlayerDeaths
                : hits == _ventPlayerHits && deaths == _ventPlayerDeaths;
            return hits.ToString(CultureInfo.InvariantCulture) + " player hits, "
                + deaths.ToString(CultureInfo.InvariantCulture) + " player deaths"
                + (match ? " (MATCH)" : " (MISMATCH)");
        }

        static void ResetDetonationLog()
        {
            _loggedDetonations = 0;
            _nearbyEnemyTotal = 0;
            _detonationsWithEnemies = 0;
            _nearbyBossTotal = 0;
            _watchingUpdates = false;
            WatchedCells.Clear();
            EnemiesBeforeUpdates.Clear();
        }

        static void InstallDetonationLoop()
        {
            PlayerLoopSystem loop = UnityEngine.LowLevel.PlayerLoop.GetCurrentPlayerLoop();
            if (_loopInstalled && HasLoopEntry(loop))
            {
                return;
            }

            PlayerLoopSystem cleaned = RemoveLoopEntries(loop);
            bool inserted = false;
            loop = InsertLoopEntries(cleaned, ref inserted);
            if (inserted)
            {
                UnityEngine.LowLevel.PlayerLoop.SetPlayerLoop(loop);
                _loopInstalled = true;
            }
        }

        static bool HasLoopEntry(PlayerLoopSystem loop)
        {
            if (loop.type == typeof(BeforeFuelUpdates))
            {
                return true;
            }

            if (loop.subSystemList != null)
            {
                for (int i = 0; i < loop.subSystemList.Length; i++)
                {
                    if (HasLoopEntry(loop.subSystemList[i]))
                    {
                        return true;
                    }
                }
            }

            return false;
        }

        static void RemoveDetonationLoop()
        {
            if (_loopInstalled)
            {
                PlayerLoopSystem loop = UnityEngine.LowLevel.PlayerLoop.GetCurrentPlayerLoop();
                UnityEngine.LowLevel.PlayerLoop.SetPlayerLoop(RemoveLoopEntries(loop));
                _loopInstalled = false;
            }

            _watchingUpdates = false;
            WatchedCells.Clear();
            EnemiesBeforeUpdates.Clear();
        }

        static PlayerLoopSystem RemoveLoopEntries(PlayerLoopSystem loop)
        {
            if (loop.subSystemList == null)
            {
                return loop;
            }

            List<PlayerLoopSystem> children = new List<PlayerLoopSystem>();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                PlayerLoopSystem child = loop.subSystemList[i];
                if (child.type == typeof(BeforeFuelUpdates) || child.type == typeof(AfterFuelUpdates))
                {
                    continue;
                }

                children.Add(RemoveLoopEntries(child));
            }

            loop.subSystemList = children.ToArray();
            return loop;
        }

        static PlayerLoopSystem InsertLoopEntries(PlayerLoopSystem loop, ref bool inserted)
        {
            if (loop.subSystemList == null)
            {
                return loop;
            }

            List<PlayerLoopSystem> children = new List<PlayerLoopSystem>();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                PlayerLoopSystem child = loop.subSystemList[i];
                if (loop.type == typeof(UnityEngine.PlayerLoop.Update)
                    && child.type == typeof(UnityEngine.PlayerLoop.Update.ScriptRunBehaviourUpdate))
                {
                    children.Add(new PlayerLoopSystem { type = typeof(BeforeFuelUpdates), updateDelegate = BeforeUpdates });
                    children.Add(child);
                    children.Add(new PlayerLoopSystem { type = typeof(AfterFuelUpdates), updateDelegate = AfterUpdates });
                    inserted = true;
                }
                else
                {
                    children.Add(InsertLoopEntries(child, ref inserted));
                }
            }

            loop.subSystemList = children.ToArray();
            return loop;
        }

        static void BeforeUpdates()
        {
            _watchingUpdates = false;
            WatchedCells.Clear();
            EnemiesBeforeUpdates.Clear();
            if (!_probeArmed || _outDir.Length == 0 || !Application.isPlaying)
            {
                return;
            }

            try
            {
                if (!ArenaFuelCellRules.EnabledForWorld(ArenaMechanicsDirector.ActiveLayout))
                {
                    return;
                }

                ArenaFuelCell[] cells = UnityEngine.Object.FindObjectsByType<ArenaFuelCell>();
                for (int i = 0; i < cells.Length; i++)
                {
                    ArenaFuelCell cell = cells[i];
                    if (cell != null && cell.Live)
                    {
                        WatchedCell watched = new WatchedCell();
                        watched.Cell = cell;
                        watched.Position = cell.transform.position;
                        WatchedCells.Add(watched);
                    }
                }

                if (WatchedCells.Count == 0)
                {
                    return;
                }

                EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
                for (int i = 0; i < enemies.Length; i++)
                {
                    if (IsLiveEnemy(enemies[i]))
                    {
                        NearbyEnemy snap = SnapshotEnemy(enemies[i]);
                        EnemiesBeforeUpdates[snap.Id] = snap;
                    }
                }

                _watchingUpdates = true;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("LongRun detonation observer: " + ex.Message);
            }
        }

        static void AfterUpdates()
        {
            if (_watchingUpdates)
            {
                ObserveDetonations(default(ArenaHitProbe.Sample), false);
            }

            _watchingUpdates = false;
            WatchedCells.Clear();
            EnemiesBeforeUpdates.Clear();
        }

        static void ObserveDetonationHit(ArenaHitProbe.Sample sample)
        {
            if (_watchingUpdates && sample.Source == ArenaHitProbe.SourceCell)
            {
                ObserveDetonations(sample, true);
            }
        }

        static bool IsLiveEnemy(EnemySeeker enemy)
        {
            return enemy != null && enemy.CurrentHp > 0 && enemy.gameObject.activeInHierarchy;
        }

        static NearbyEnemy SnapshotEnemy(EnemySeeker enemy)
        {
            NearbyEnemy snap;
            snap.Id = ArenaHitProbe.BodyId(enemy);
            snap.Position = enemy.transform.position;
            snap.Boss = BossField != null ? (bool)BossField.GetValue(enemy) : enemy.IsBoss;
            return snap;
        }

        static float PlanarDistance(Vector3 a, Vector3 b)
        {
            float dx = a.x - b.x;
            float dz = a.z - b.z;
            return (float)Math.Sqrt((dx * dx) + (dz * dz));
        }

        static void ObserveDetonations(ArenaHitProbe.Sample sample, bool duringHit)
        {
            try
            {
                for (int i = 0; i < WatchedCells.Count; i++)
                {
                    WatchedCell watched = WatchedCells[i];
                    if (watched.Logged || ReferenceEquals(watched.Cell, null))
                    {
                        continue;
                    }

                    // Only Detonate sets Live to false. Wave cleanup merely destroys the cell.
                    if (watched.Cell.Live)
                    {
                        continue;
                    }

                    watched.Logged = true;
                    Vector3 origin = watched.Cell != null ? watched.Cell.transform.position : watched.Position;
                    Dictionary<int, NearbyEnemy> nearby = new Dictionary<int, NearbyEnemy>();
                    EnemySeeker[] enemies = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
                    for (int e = 0; e < enemies.Length; e++)
                    {
                        if (IsLiveEnemy(enemies[e]))
                        {
                            NearbyEnemy snap = SnapshotEnemy(enemies[e]);
                            nearby[snap.Id] = snap;
                        }
                    }

                    // The first hit callback occurs after applying damage to its target.
                    // Include that target if this blast killed it.
                    if (duringHit && sample.Killed
                        && (sample.Target == ArenaHitProbe.TargetEnemy || sample.Target == ArenaHitProbe.TargetBoss))
                    {
                        NearbyEnemy killed;
                        if (EnemiesBeforeUpdates.TryGetValue(sample.TargetId, out killed) && !nearby.ContainsKey(sample.TargetId))
                        {
                            nearby.Add(sample.TargetId, killed);
                        }
                    }

                    int count = 0;
                    int bosses = 0;
                    foreach (NearbyEnemy enemy in nearby.Values)
                    {
                        if (PlanarDistance(origin, enemy.Position) <= ProximityRadius)
                        {
                            if (enemy.Boss)
                            {
                                bosses += 1;
                            }
                            else
                            {
                                count += 1;
                            }
                        }
                    }

                    float elapsed;
                    int world;
                    int wave;
                    int credits;
                    int lives;
                    CurrentContext(out elapsed, out world, out wave, out credits, out lives);
                    if (ArenaFuelCellRules.LayoutWorld(world) != 1)
                    {
                        world = 1;
                        wave = _lastWave;
                    }

                    CountDetonation(count, bosses);
                    WriteEvent(
                        elapsed,
                        KindFuelProximity,
                        "ArenaFuelCell",
                        world,
                        wave,
                        credits,
                        lives,
                        ",\"cellPosition\":{\"x\":" + origin.x.ToString("0.###", CultureInfo.InvariantCulture)
                        + ",\"y\":" + origin.y.ToString("0.###", CultureInfo.InvariantCulture)
                        + ",\"z\":" + origin.z.ToString("0.###", CultureInfo.InvariantCulture) + "}"
                        + ",\"enemiesWithin6_5m\":" + count.ToString(CultureInfo.InvariantCulture)
                        + ",\"bossesWithin6_5m\":" + bosses.ToString(CultureInfo.InvariantCulture)
                        + ",\"capture\":\"" + (duringHit ? "blast-hit" : "update-end") + "\"");
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning("LongRun detonation observer: " + ex.Message);
            }
        }

        static void CountDetonation(int enemies, int bosses)
        {
            _loggedDetonations += 1;
            _nearbyEnemyTotal += enemies;
            _nearbyBossTotal += bosses;
            if (enemies >= 1)
            {
                _detonationsWithEnemies += 1;
            }
        }

        static void AbsorbDetonation(string line)
        {
            CountDetonation(ReadInt(line, "enemiesWithin6_5m"), ReadInt(line, "bossesWithin6_5m"));
        }

        static void AppendDetonationSummary(StringBuilder builder)
        {
            builder.Append("\n- Detonations with proximity log: ");
            builder.Append(_loggedDetonations.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Total enemies within 6.5 m at detonation: ");
            builder.Append(_nearbyEnemyTotal.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Detonations with >=1 enemy within 6.5 m: ");
            builder.Append(_detonationsWithEnemies.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Mean enemies within 6.5 m per detonation: ");
            builder.Append(Share(_nearbyEnemyTotal, _loggedDetonations));
            builder.Append("\n- Total bosses within 6.5 m at detonation: ");
            builder.Append(_nearbyBossTotal.ToString(CultureInfo.InvariantCulture));
        }
    }
}
