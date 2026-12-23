using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEngine;
using AsteroidsGoneRogue;

namespace AsteroidsGoneRogue.EditorTools
{
    /// <summary>
    /// Read-only boss observer for the long-run harness.
    /// Polls public HP and private phase, stagger, and attack fields.
    /// It does not write gameplay state, inputs, or boss fields.
    /// </summary>
    public static class LongRunBossLog
    {
        public const string KindSpawn = "boss_spawn";
        public const string KindPhase = "boss_phase";
        public const string KindStaggerStart = "boss_stagger_start";
        public const string KindStaggerEnd = "boss_stagger_end";
        public const string KindHp = "boss_hp";
        public const string KindAttack = "boss_attack";
        public const string KindDeath = "boss_death";
        public const string KindHud = "boss_hud_capture";
        public const string KindSettled = "boss_settled";
        public const float SettledDelay = 0.5f;
        public const string SpecPhase3Order = "R2 A2 G A";
        public const float HpHitGap = 0.10f;
        public const float HpBeat = 1f;
        public const float StaggerLow = 0.80f;
        public const float StaggerHigh = 1.20f;
        public const float StaggerMidSeconds = 0.5f;
        public const float FrameCadence = 2f;
        public const int CadenceCap = 40;

        public struct Note
        {
            public string Kind;
            public string Name;
            public string Extra;
            public string Frame;
        }

        const int SlotCount = 16;
        const int StaggerHist = 6;
        const int PhaseHist = 4;
        const int OrderCap = 4;

        struct BossChecks
        {
            public string Stagger;
            public string Attacks;
            public string Gate;
            public string Order;
        }

        sealed class Watch
        {
            public bool Used;
            public bool Dead;
            public bool Stagger;
            public bool StaggerMidShot;
            public bool StaggerBroke;
            public bool StaggerStopped;
            public bool Settled2Pending;
            public bool Settled3Pending;
            public bool Settled2Done;
            public bool Settled3Done;
            public float Settled2At;
            public float Settled3At;
            public UnityEngine.EntityId Id;
            public string BossId = string.Empty;
            public string Name = string.Empty;
            public string Phase3 = string.Empty;
            public string End = string.Empty;
            public string[] Order = new string[OrderCap];
            public int World;
            public int Wave;
            public int MaxHp = 1;
            public int LastHp;
            public int Phase = -1;
            public int Grade = 1;
            public int LastStep = -1;
            public int StaggerFloor;
            public int StaggerMin;
            public int AttacksInStagger;
            public int Staggers;
            public int Phases;
            public float LastHpAt = -1f;
            public float StaggerStart;
            public float StaggerUntil;
            public float SpawnElapsed;
            public float DeathElapsed = -1f;
            public float[] Dur = new float[StaggerHist];
            public int[] StaggerPhase = new int[StaggerHist];
            public int[] Floor = new int[StaggerHist];
            public int[] Min = new int[StaggerHist];
            public bool[] Stopped = new bool[StaggerHist];
            public bool[] Broke = new bool[StaggerHist];
            public float[] PhaseTime = new float[PhaseHist];
            public int[] PhaseNum = new int[PhaseHist];
            public int[] PhaseHp = new int[PhaseHist];
        }

        static readonly Watch[] Slots = new Watch[SlotCount];
        static readonly List<Watch> Encounters = new List<Watch>();
        static readonly bool[] Seen = new bool[SlotCount];
        static bool _ready;
        static bool _fields;
        static bool _warned;
        static FieldInfo _bossField;
        static FieldInfo _deadField;
        static FieldInfo _phaseField;
        static FieldInfo _staggerField;
        static FieldInfo _stepField;
        static FieldInfo _liveField;
        static FieldInfo _windField;
        static FieldInfo _radialField;
        static FieldInfo _gradeField;
        static int _cadenceWave = -999;
        static float _cadenceAt;
        static int _cadenceIndex;
        static int _barWave = -999;
        static bool _barTaken;
        static bool _absorbed;

        public static void Reset()
        {
            Ensure();
            Encounters.Clear();
            for (int index = 0; index < Slots.Length; index++)
            {
                Slots[index] = new Watch();
                Clear(Slots[index]);
            }

            _cadenceWave = -999;
            _cadenceAt = 0f;
            _cadenceIndex = 0;
            _barWave = -999;
            _barTaken = false;
            _absorbed = false;
        }

        /// <summary>
        /// Play Mode Resume reloads the domain and drops static encounter
        /// state. Rebuild any missing bosses from the full events.jsonl so
        /// ## Bosses still lists fights from before the resume.
        /// </summary>
        public static void AbsorbEvents(string path)
        {
            Ensure();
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

            Watch current = null;
            for (int index = 0; index < lines.Length; index++)
            {
                string line = lines[index];
                if (line == null || line.Length == 0)
                {
                    continue;
                }

                string kind = JsonText(line, "kind");
                if (kind == KindSpawn)
                {
                    Watch spawned = WatchFromSpawn(line);
                    if (FindEncounterIndex(spawned.World, spawned.Wave) >= 0)
                    {
                        // Live poll already owns this fight. Do not replay
                        // events onto it or the phase and attack counts double.
                        current = null;
                        continue;
                    }

                    MergeEncounter(spawned);
                    current = FindEncounterWatch(spawned.World, spawned.Wave);
                    continue;
                }

                if (current == null)
                {
                    continue;
                }

                ApplyEvent(current, kind, line);
                if (kind == KindDeath)
                {
                    current = null;
                }
            }

            BindOpenSlots();
            _absorbed = true;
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

        public static int Poll(Note[] sink, int capacity, int world, int wave, float elapsed, bool combat)
        {
            Ensure();
            Bind();
            bool bossWave = BossRules.IsBossWave(wave);
            if (!bossWave && !AnyOpen())
            {
                return 0;
            }

            int count = 0;
            for (int index = 0; index < Seen.Length; index++)
            {
                Seen[index] = false;
            }

            EnemySeeker[] found = UnityEngine.Object.FindObjectsByType<EnemySeeker>();
            if (found != null)
            {
                for (int index = 0; index < found.Length; index++)
                {
                    EnemySeeker enemy = found[index];
                    if (enemy == null || !IsBossBody(enemy))
                    {
                        continue;
                    }

                    UnityEngine.EntityId id = enemy.GetEntityId();
                    int hpNow = enemy.CurrentHp;
                    bool alive = hpNow > 0 && !ReadBool(_deadField, enemy, false);
                    int slot = FindSlot(id);
                    if (slot < 0)
                    {
                        slot = RebindOpenWave(id, world, wave);
                    }

                    if (slot < 0)
                    {
                        int prior = FindDead(id);
                        if (!alive && (prior >= 0 || ArchivedDead(id)))
                        {
                            if (prior >= 0)
                            {
                                Seen[prior] = true;
                            }

                            continue;
                        }

                        slot = Alloc(id);
                        if (slot < 0)
                        {
                            continue;
                        }

                        count = EmitSpawn(Slots[slot], enemy, world, wave, elapsed, sink, count, capacity);
                    }
                    else if (alive && Slots[slot].Wave != 0 && Slots[slot].Wave != wave)
                    {
                        count = NoteDeath(Slots[slot], elapsed, "gone", Time.time, sink, count, capacity);
                        slot = Alloc(id);
                        if (slot < 0)
                        {
                            continue;
                        }

                        count = EmitSpawn(Slots[slot], enemy, world, wave, elapsed, sink, count, capacity);
                    }

                    Seen[slot] = true;
                    count = UpdateWatch(Slots[slot], enemy, elapsed, sink, count, capacity);
                }
            }

            for (int index = 0; index < Slots.Length; index++)
            {
                Watch watch = Slots[index];
                if (watch == null || !watch.Used || watch.Dead || Seen[index])
                {
                    continue;
                }

                string end = combat || watch.LastHp <= 0 ? "killed" : "gone";
                count = NoteDeath(watch, elapsed, end, Time.time, sink, count, capacity);
            }

            if (combat && bossWave)
            {
                count = NoteCadence(world, wave, sink, count, capacity);
                count = NoteBar(world, wave, sink, count, capacity);
            }

            return count;
        }

        public static string SummaryText()
        {
            Ensure();
            StringBuilder builder = new StringBuilder();
            builder.Append("\n## Bosses\n");
            if (Encounters.Count == 0)
            {
                builder.Append("\nNo boss was observed.\n");
                return builder.ToString();
            }

            builder.Append("\n| # | wave | boss | id | phases | phase 1 order | phase 2 order | phase 3 order | outcome | stagger | attacks | gate | order |\n");
            builder.Append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n");
            int row = 0;
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch == null || !watch.Used)
                {
                    continue;
                }

                row += 1;
                AppendBossRow(builder, row, watch);
            }

            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch == null || !watch.Used)
                {
                    continue;
                }

                AppendBoss(builder, watch);
            }

            return builder.ToString();
        }

        /// <summary>
        /// FAIL only when an observed boss check failed.
        /// INCOMPLETE must not turn the overall result into FAIL.
        /// </summary>
        public static string ApplyVerdict(string verdict)
        {
            if (verdict == null || verdict.Length == 0)
            {
                verdict = "INCOMPLETE";
            }

            if (BossResult() != "FAIL")
            {
                return verdict;
            }

            if (verdict == "DIAGNOSTIC")
            {
                return verdict;
            }

            return "FAIL";
        }

        public static string BossResult()
        {
            Ensure();
            bool any = false;
            bool failed = false;
            bool incomplete = false;
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch == null || !watch.Used)
                {
                    continue;
                }

                any = true;
                BossChecks marks = Evaluate(watch);
                if (marks.Stagger == "FAIL" || marks.Attacks == "FAIL" || marks.Gate == "FAIL" || marks.Order == "FAIL")
                {
                    failed = true;
                }
                else if (marks.Stagger == "INCOMPLETE" || marks.Attacks == "INCOMPLETE" || marks.Gate == "INCOMPLETE" || marks.Order == "INCOMPLETE")
                {
                    incomplete = true;
                }
            }

            if (!any || incomplete)
            {
                if (failed)
                {
                    return "FAIL";
                }

                return "INCOMPLETE";
            }

            if (failed)
            {
                return "FAIL";
            }

            return "PASS";
        }

        public static bool OrderMatches(string observed, string expected)
        {
            if (observed == null || expected == null || expected.Length == 0)
            {
                return false;
            }

            if (observed.Length < expected.Length)
            {
                return false;
            }

            if (string.CompareOrdinal(observed, 0, expected, 0, expected.Length) != 0)
            {
                return false;
            }

            if (observed.Length == expected.Length)
            {
                return true;
            }

            return observed[expected.Length] == ' ';
        }

        static Watch WatchFromSpawn(string line)
        {
            Watch watch = new Watch();
            Clear(watch);
            watch.Used = true;
            watch.Name = JsonText(line, "name");
            if (watch.Name.Length == 0)
            {
                watch.Name = JsonText(line, "boss");
            }

            if (watch.Name.Length == 0)
            {
                watch.Name = "WorldGuardian";
            }

            watch.World = JsonInt(line, "world", 1);
            if (watch.World < 1)
            {
                watch.World = 1;
            }

            watch.Wave = JsonInt(line, "wave", 0);
            watch.MaxHp = JsonInt(line, "maxHp", 1);
            if (watch.MaxHp < 1)
            {
                watch.MaxHp = 1;
            }

            watch.LastHp = watch.MaxHp;
            watch.Grade = JsonInt(line, "grade", 1);
            watch.SpawnElapsed = JsonFloat(line, "t", 0f);
            watch.BossId = "w" + watch.World.ToString(CultureInfo.InvariantCulture)
                + "-wave" + watch.Wave.ToString(CultureInfo.InvariantCulture);
            watch.Phase = 0;
            return watch;
        }

        static void ApplyEvent(Watch watch, string kind, string line)
        {
            if (watch == null || kind == null)
            {
                return;
            }

            if (kind == KindPhase)
            {
                int display = JsonInt(line, "phase", 0);
                int hp = JsonInt(line, "hp", watch.LastHp);
                float elapsed = JsonFloat(line, "t", watch.SpawnElapsed);
                if (display > 0)
                {
                    watch.Phase = display - 1;
                    if (watch.Phases < PhaseHist)
                    {
                        watch.PhaseTime[watch.Phases] = elapsed;
                        watch.PhaseNum[watch.Phases] = display;
                        watch.PhaseHp[watch.Phases] = hp;
                    }

                    watch.Phases += 1;
                }

                watch.LastHp = hp;
                return;
            }

            if (kind == KindStaggerStart)
            {
                watch.Stagger = true;
                watch.StaggerFloor = JsonInt(line, "floor", watch.StaggerFloor);
                watch.StaggerMin = JsonInt(line, "hp", watch.LastHp);
                watch.StaggerStopped = watch.StaggerMin <= watch.StaggerFloor;
                watch.StaggerBroke = watch.StaggerMin < watch.StaggerFloor;
                return;
            }

            if (kind == KindStaggerEnd)
            {
                float duration = JsonFloat(line, "duration", 0f);
                int display = JsonInt(line, "phase", watch.Phase + 1);
                int floor = JsonInt(line, "floor", watch.StaggerFloor);
                int minHp = JsonInt(line, "minHp", watch.StaggerMin);
                bool stopped = JsonText(line, "stopped") == "true";
                bool held = JsonText(line, "held") == "true";
                if (watch.Staggers < StaggerHist)
                {
                    int slot = watch.Staggers;
                    watch.Dur[slot] = duration;
                    watch.StaggerPhase[slot] = display;
                    watch.Floor[slot] = floor;
                    watch.Min[slot] = minHp;
                    watch.Stopped[slot] = stopped;
                    watch.Broke[slot] = !held;
                }

                watch.Staggers += 1;
                watch.Stagger = false;
                return;
            }

            if (kind == KindHp)
            {
                watch.LastHp = JsonInt(line, "hp", watch.LastHp);
                return;
            }

            if (kind == KindAttack)
            {
                int display = JsonInt(line, "phase", watch.Phase + 1);
                string attack = JsonText(line, "attack");
                if (attack.Length > 0)
                {
                    RememberAttack(watch, display, attack);
                }

                if (JsonText(line, "during_stagger") == "true")
                {
                    watch.AttacksInStagger += 1;
                }

                return;
            }

            if (kind == KindDeath)
            {
                watch.Dead = true;
                watch.DeathElapsed = JsonFloat(line, "t", watch.SpawnElapsed);
                watch.End = JsonText(line, "end");
                if (watch.End.Length == 0)
                {
                    watch.End = "killed";
                }
            }
        }

        static void MergeEncounter(Watch incoming)
        {
            if (incoming == null || !incoming.Used)
            {
                return;
            }

            int existing = FindEncounterIndex(incoming.World, incoming.Wave);
            if (existing >= 0)
            {
                Watch live = Encounters[existing];
                if (live != null && live.Dead && !incoming.Dead)
                {
                    return;
                }

                if (live != null && !live.Dead && incoming.Dead)
                {
                    Encounters[existing] = incoming;
                }

                return;
            }

            int at = Encounters.Count;
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch != null && watch.Wave > incoming.Wave)
                {
                    at = index;
                    break;
                }
            }

            Encounters.Insert(at, incoming);
        }

        static int FindEncounterIndex(int world, int wave)
        {
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch != null && watch.Used && watch.World == world && watch.Wave == wave)
                {
                    return index;
                }
            }

            return -1;
        }

        static Watch FindEncounterWatch(int world, int wave)
        {
            int index = FindEncounterIndex(world, wave);
            if (index < 0)
            {
                return null;
            }

            return Encounters[index];
        }

        static void BindOpenSlots()
        {
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch == null || !watch.Used || watch.Dead)
                {
                    continue;
                }

                bool bound = false;
                for (int slot = 0; slot < Slots.Length; slot++)
                {
                    if (Slots[slot] == watch)
                    {
                        bound = true;
                        break;
                    }
                }

                if (bound)
                {
                    continue;
                }

                int free = FreeSlot();
                if (free >= 0)
                {
                    Slots[free] = watch;
                }
            }
        }

        static int RebindOpenWave(UnityEngine.EntityId id, int world, int wave)
        {
            for (int index = 0; index < Slots.Length; index++)
            {
                Watch watch = Slots[index];
                if (watch == null || !watch.Used || watch.Dead)
                {
                    continue;
                }

                if (watch.World == world && watch.Wave == wave)
                {
                    watch.Id = id;
                    watch.BossId = id.ToString();
                    return index;
                }
            }

            Watch open = FindEncounterWatch(world, wave);
            if (open == null || open.Dead)
            {
                return -1;
            }

            int free = FreeSlot();
            if (free < 0)
            {
                return -1;
            }

            open.Id = id;
            open.BossId = id.ToString();
            Slots[free] = open;
            return free;
        }

        static string JsonText(string line, string key)
        {
            if (line == null || key == null)
            {
                return string.Empty;
            }

            string token = "\"" + key + "\":\"";
            int at = line.IndexOf(token, System.StringComparison.Ordinal);
            if (at < 0)
            {
                token = "\"" + key + "\":";
                at = line.IndexOf(token, System.StringComparison.Ordinal);
                if (at < 0)
                {
                    return string.Empty;
                }

                int raw = at + token.Length;
                int end = raw;
                while (end < line.Length && line[end] != ',' && line[end] != '}')
                {
                    end += 1;
                }

                return line.Substring(raw, end - raw).Trim().Trim('"');
            }

            int start = at + token.Length;
            int close = line.IndexOf('"', start);
            if (close < 0)
            {
                return string.Empty;
            }

            return line.Substring(start, close - start);
        }

        static int JsonInt(string line, string key, int fallback)
        {
            string raw = JsonText(line, key);
            int value;
            if (raw.Length == 0 || !int.TryParse(raw, NumberStyles.Integer, CultureInfo.InvariantCulture, out value))
            {
                return fallback;
            }

            return value;
        }

        static float JsonFloat(string line, string key, float fallback)
        {
            string raw = JsonText(line, key);
            float value;
            if (raw.Length == 0 || !float.TryParse(raw, NumberStyles.Float, CultureInfo.InvariantCulture, out value))
            {
                return fallback;
            }

            return value;
        }

        static void Ensure()
        {
            if (_ready)
            {
                return;
            }

            _ready = true;
            for (int index = 0; index < Slots.Length; index++)
            {
                Slots[index] = new Watch();
            }
        }

        static void Bind()
        {
            if (_fields)
            {
                return;
            }

            _fields = true;
            BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
            System.Type body = typeof(EnemySeeker);
            _bossField = body.GetField("_boss", flags);
            _deadField = body.GetField("_dead", flags);
            _phaseField = body.GetField("_phase", flags);
            _staggerField = body.GetField("_staggerUntil", flags);
            _stepField = body.GetField("_stepIndex", flags);
            _liveField = body.GetField("_liveStep", flags);
            _windField = body.GetField("_aimedWinding", flags);
            _radialField = body.GetField("_radialAt", flags);
            _gradeField = body.GetField("_grade", flags);
            if (_bossField == null && !_warned)
            {
                _warned = true;
                Debug.LogWarning("LongRun boss log: EnemySeeker boss fields missing");
            }
        }

        static bool AnyOpen()
        {
            for (int index = 0; index < Slots.Length; index++)
            {
                if (Slots[index] != null && Slots[index].Used && !Slots[index].Dead)
                {
                    return true;
                }
            }

            return false;
        }

        static int FindSlot(UnityEngine.EntityId id)
        {
            for (int index = 0; index < Slots.Length; index++)
            {
                if (Slots[index] != null && Slots[index].Used && !Slots[index].Dead && Slots[index].Id.Equals(id))
                {
                    return index;
                }
            }

            return -1;
        }

        static int FindDead(UnityEngine.EntityId id)
        {
            for (int index = 0; index < Slots.Length; index++)
            {
                if (Slots[index] != null && Slots[index].Used && Slots[index].Dead && Slots[index].Id.Equals(id))
                {
                    return index;
                }
            }

            return -1;
        }

        static bool ArchivedDead(UnityEngine.EntityId id)
        {
            for (int index = 0; index < Encounters.Count; index++)
            {
                Watch watch = Encounters[index];
                if (watch != null && watch.Used && watch.Dead && watch.Id.Equals(id))
                {
                    return true;
                }
            }

            return false;
        }

        static int Alloc(UnityEngine.EntityId id)
        {
            int slot = FreeSlot();
            if (slot < 0)
            {
                return -1;
            }

            Watch created = new Watch();
            Clear(created);
            created.Used = true;
            created.Id = id;
            created.BossId = id.ToString();
            Slots[slot] = created;
            Encounters.Add(created);
            return slot;
        }

        static int FreeSlot()
        {
            int dead = -1;
            for (int index = 0; index < Slots.Length; index++)
            {
                Watch watch = Slots[index];
                if (watch == null || !watch.Used)
                {
                    return index;
                }

                if (dead < 0 && watch.Dead)
                {
                    dead = index;
                }
            }

            return dead;
        }

        static void Clear(Watch watch)
        {
            watch.Used = false;
            watch.Dead = false;
            watch.Stagger = false;
            watch.StaggerMidShot = false;
            watch.StaggerBroke = false;
            watch.StaggerStopped = false;
            watch.Settled2Pending = false;
            watch.Settled3Pending = false;
            watch.Settled2Done = false;
            watch.Settled3Done = false;
            watch.Settled2At = -1f;
            watch.Settled3At = -1f;
            watch.BossId = string.Empty;
            watch.Name = string.Empty;
            watch.Phase3 = string.Empty;
            watch.End = string.Empty;
            if (watch.Order == null)
            {
                watch.Order = new string[OrderCap];
            }

            for (int order = 0; order < watch.Order.Length; order++)
            {
                watch.Order[order] = string.Empty;
            }
            watch.World = 0;
            watch.Wave = 0;
            watch.MaxHp = 1;
            watch.LastHp = 0;
            watch.Phase = -1;
            watch.Grade = 1;
            watch.LastStep = -1;
            watch.StaggerFloor = 0;
            watch.StaggerMin = 0;
            watch.AttacksInStagger = 0;
            watch.Staggers = 0;
            watch.Phases = 0;
            watch.LastHpAt = -1f;
            watch.StaggerStart = 0f;
            watch.StaggerUntil = 0f;
            watch.SpawnElapsed = 0f;
            watch.DeathElapsed = -1f;
            for (int index = 0; index < StaggerHist; index++)
            {
                watch.Dur[index] = 0f;
                watch.StaggerPhase[index] = 0;
                watch.Floor[index] = 0;
                watch.Min[index] = 0;
                watch.Stopped[index] = false;
                watch.Broke[index] = false;
            }

            for (int index = 0; index < PhaseHist; index++)
            {
                watch.PhaseTime[index] = 0f;
                watch.PhaseNum[index] = 0;
                watch.PhaseHp[index] = 0;
            }
        }

        static bool IsBossBody(EnemySeeker enemy)
        {
            if (_bossField == null)
            {
                return enemy.IsBoss || enemy.name == "WorldGuardian";
            }

            object raw = _bossField.GetValue(enemy);
            if (raw is bool)
            {
                return (bool)raw;
            }

            return false;
        }

        static bool ReadBool(FieldInfo field, EnemySeeker enemy, bool fallback)
        {
            if (field == null || enemy == null)
            {
                return fallback;
            }

            object raw = field.GetValue(enemy);
            if (raw is bool)
            {
                return (bool)raw;
            }

            return fallback;
        }

        static int ReadInt(FieldInfo field, EnemySeeker enemy, int fallback)
        {
            if (field == null || enemy == null)
            {
                return fallback;
            }

            object raw = field.GetValue(enemy);
            if (raw is int)
            {
                return (int)raw;
            }

            return fallback;
        }

        static float ReadFloat(FieldInfo field, EnemySeeker enemy, float fallback)
        {
            if (field == null || enemy == null)
            {
                return fallback;
            }

            object raw = field.GetValue(enemy);
            if (raw is float)
            {
                return (float)raw;
            }

            return fallback;
        }

        static int EmitSpawn(Watch watch, EnemySeeker enemy, int world, int wave, float elapsed, Note[] sink, int count, int capacity)
        {
            watch.Name = enemy.name == null ? "boss" : enemy.name;
            watch.World = world < 1 ? 1 : world;
            watch.Wave = wave;
            int maxHp = enemy.MaxHp;
            if (maxHp < 1)
            {
                maxHp = 1;
            }

            watch.MaxHp = maxHp;
            watch.LastHp = enemy.CurrentHp;
            watch.SpawnElapsed = elapsed;
            watch.Grade = ReadInt(_gradeField, enemy, 1);
            string extra = ",\"boss\":\"" + Json(watch.Name) + "\",\"maxHp\":" + maxHp.ToString(CultureInfo.InvariantCulture)
                + ",\"grade\":" + watch.Grade.ToString(CultureInfo.InvariantCulture);
            return Push(sink, count, capacity, KindSpawn, watch.Name, extra, string.Empty);
        }

        static int UpdateWatch(Watch watch, EnemySeeker enemy, float elapsed, Note[] sink, int count, int capacity)
        {
            if (watch.Dead || enemy == null)
            {
                return count;
            }

            int maxHp = enemy.MaxHp;
            if (maxHp < 1)
            {
                maxHp = 1;
            }

            watch.MaxHp = maxHp;
            int hp = enemy.CurrentHp;
            watch.Grade = ReadInt(_gradeField, enemy, watch.Grade);
            int phase = ReadInt(_phaseField, enemy, 0);
            float until = ReadFloat(_staggerField, enemy, 0f);
            bool dead = ReadBool(_deadField, enemy, false) || hp <= 0;
            float now = Time.time;
            count = NotePhase(watch, phase, hp, elapsed, sink, count, capacity);
            count = NoteStagger(watch, phase, hp, until, now, sink, count, capacity);
            count = NoteSettled(watch, now, elapsed, dead, sink, count, capacity);
            count = NoteHp(watch, hp, now, sink, count, capacity);
            if (!dead)
            {
                count = NoteAttack(watch, enemy, phase, until, now, sink, count, capacity);
            }
            else
            {
                count = NoteDeath(watch, elapsed, "killed", now, sink, count, capacity);
            }

            return count;
        }

        static int NotePhase(Watch watch, int phase, int hp, float elapsed, Note[] sink, int count, int capacity)
        {
            if (phase < 0)
            {
                phase = 0;
            }

            if (watch.Phase < 0)
            {
                watch.Phase = phase;
                return PushHud(watch, phase, sink, count, capacity);
            }

            if (phase <= watch.Phase)
            {
                return count;
            }

            watch.Phase = phase;
            watch.LastStep = -1;
            int display = phase + 1;
            if (watch.Phases < PhaseHist)
            {
                watch.PhaseTime[watch.Phases] = elapsed;
                watch.PhaseNum[watch.Phases] = display;
                watch.PhaseHp[watch.Phases] = hp;
            }

            watch.Phases += 1;
            string extra = ",\"phase\":" + display.ToString(CultureInfo.InvariantCulture)
                + ",\"hp\":" + hp.ToString(CultureInfo.InvariantCulture)
                + ",\"hpPercent\":" + Pct(hp, watch.MaxHp);
            string frame = WorldFile(watch.World, "phase" + display.ToString(CultureInfo.InvariantCulture));
            count = Push(sink, count, capacity, KindPhase, watch.Name, extra, frame);
            return PushHud(watch, phase, sink, count, capacity);
        }

        static int PushHud(Watch watch, int phase, Note[] sink, int count, int capacity)
        {
            int display = phase + 1;
            if (display < 1)
            {
                display = 1;
            }

            string file = HudFile(watch.Wave, display);
            string extra = ",\"phase\":" + display.ToString(CultureInfo.InvariantCulture)
                + ",\"file\":\"" + file + "\"";
            return Push(sink, count, capacity, KindHud, watch.Name, extra, file);
        }

        static string HudFile(int wave, int phase)
        {
            int safeWave = wave;
            if (safeWave < 1)
            {
                safeWave = 1;
            }

            int safePhase = phase;
            if (safePhase < 1)
            {
                safePhase = 1;
            }

            return "boss_hud_" + safeWave.ToString(CultureInfo.InvariantCulture)
                + "_" + safePhase.ToString(CultureInfo.InvariantCulture) + ".png";
        }

        static int NoteStagger(Watch watch, int phase, int hp, float until, float now, Note[] sink, int count, int capacity)
        {
            bool gate = BossPhases.GateActive(now, until);
            if (gate && !watch.Stagger)
            {
                int display = phase + 1;
                int floor = GateFloor(phase, watch.MaxHp);
                watch.Stagger = true;
                watch.StaggerStart = now;
                watch.StaggerUntil = until;
                watch.StaggerMidShot = false;
                watch.StaggerFloor = floor;
                watch.StaggerMin = hp;
                watch.StaggerBroke = hp < floor;
                watch.StaggerStopped = hp <= floor;
                watch.LastStep = -1;
                string extra = ",\"phase\":" + display.ToString(CultureInfo.InvariantCulture)
                    + ",\"floor\":" + floor.ToString(CultureInfo.InvariantCulture)
                    + ",\"hp\":" + hp.ToString(CultureInfo.InvariantCulture);
                count = Push(sink, count, capacity, KindStaggerStart, watch.Name, extra, string.Empty);
            }

            if (watch.Stagger && !BossPhases.GateActive(now, watch.StaggerUntil))
            {
                return CloseStagger(watch, now, sink, count, capacity);
            }

            if (!watch.Stagger)
            {
                return count;
            }

            if (hp < watch.StaggerMin)
            {
                watch.StaggerMin = hp;
            }

            if (hp < watch.StaggerFloor)
            {
                watch.StaggerBroke = true;
            }

            if (hp <= watch.StaggerFloor)
            {
                watch.StaggerStopped = true;
            }

            if (!watch.StaggerMidShot && watch.StaggerUntil > 0f && now >= watch.StaggerUntil - StaggerMidSeconds)
            {
                watch.StaggerMidShot = true;
                int display = watch.Phase + 1;
                string tail = watch.Staggers == 0
                    ? "stagger_mid"
                    : "phase" + display.ToString(CultureInfo.InvariantCulture) + "_stagger_mid";
                count = Push(sink, count, capacity, string.Empty, watch.Name, string.Empty, WorldFile(watch.World, tail));
            }

            return count;
        }

        static int CloseStagger(Watch watch, float now, Note[] sink, int count, int capacity)
        {
            float duration = now - watch.StaggerStart;
            if (duration < 0f)
            {
                duration = 0f;
            }

            int display = watch.Phase + 1;
            bool held = !watch.StaggerBroke && watch.StaggerMin >= watch.StaggerFloor;
            if (watch.Staggers < StaggerHist)
            {
                int slot = watch.Staggers;
                watch.Dur[slot] = duration;
                watch.StaggerPhase[slot] = display;
                watch.Floor[slot] = watch.StaggerFloor;
                watch.Min[slot] = watch.StaggerMin;
                watch.Stopped[slot] = watch.StaggerStopped;
                watch.Broke[slot] = watch.StaggerBroke;
            }

            watch.Staggers += 1;
            watch.Stagger = false;
            if (display == 2)
            {
                watch.Settled2Pending = true;
                watch.Settled2Done = false;
                watch.Settled2At = now;
            }
            else if (display == 3)
            {
                watch.Settled3Pending = true;
                watch.Settled3Done = false;
                watch.Settled3At = now;
            }

            string extra = ",\"phase\":" + display.ToString(CultureInfo.InvariantCulture)
                + ",\"duration\":" + duration.ToString("0.000", CultureInfo.InvariantCulture)
                + ",\"floor\":" + watch.StaggerFloor.ToString(CultureInfo.InvariantCulture)
                + ",\"minHp\":" + watch.StaggerMin.ToString(CultureInfo.InvariantCulture)
                + ",\"stopped\":" + Bool(watch.StaggerStopped)
                + ",\"held\":" + Bool(held);
            return Push(sink, count, capacity, KindStaggerEnd, watch.Name, extra, string.Empty);
        }

        static int NoteSettled(Watch watch, float now, float elapsed, bool dead, Note[] sink, int count, int capacity)
        {
            count = TrySettled(watch, 2, now, elapsed, dead, sink, count, capacity);
            count = TrySettled(watch, 3, now, elapsed, dead, sink, count, capacity);
            return count;
        }

        static int TrySettled(Watch watch, int phase, float now, float elapsed, bool dead, Note[] sink, int count, int capacity)
        {
            bool pending = phase == 2 ? watch.Settled2Pending : watch.Settled3Pending;
            bool done = phase == 2 ? watch.Settled2Done : watch.Settled3Done;
            float endedAt = phase == 2 ? watch.Settled2At : watch.Settled3At;
            if (!pending || done)
            {
                return count;
            }

            float since = now - endedAt;
            if (since < 0f)
            {
                since = 0f;
            }

            if (dead)
            {
                if (phase == 2)
                {
                    watch.Settled2Pending = false;
                    watch.Settled2Done = true;
                }
                else
                {
                    watch.Settled3Pending = false;
                    watch.Settled3Done = true;
                }

                string skip = ",\"phase\":" + phase.ToString(CultureInfo.InvariantCulture)
                    + ",\"sinceStaggerEnd\":" + since.ToString("0.000", CultureInfo.InvariantCulture)
                    + ",\"skipped\":true,\"reason\":\"boss died\"";
                return Push(sink, count, capacity, KindSettled, watch.Name, skip, string.Empty);
            }

            if (since < SettledDelay)
            {
                return count;
            }

            if (phase == 2)
            {
                watch.Settled2Pending = false;
                watch.Settled2Done = true;
            }
            else
            {
                watch.Settled3Pending = false;
                watch.Settled3Done = true;
            }

            string extra = ",\"phase\":" + phase.ToString(CultureInfo.InvariantCulture)
                + ",\"sinceStaggerEnd\":" + since.ToString("0.000", CultureInfo.InvariantCulture)
                + ",\"t\":" + elapsed.ToString("0.000", CultureInfo.InvariantCulture);
            string tail = phase == 2 ? "phase2_settled" : "phase3_settled";
            string frame = WorldFile(watch.World, tail);
            return Push(sink, count, capacity, KindSettled, watch.Name, extra, frame);
        }

        static int NoteHp(Watch watch, int hp, float now, Note[] sink, int count, int capacity)
        {
            bool hit = hp != watch.LastHp;
            bool dueHit = hit && (watch.LastHpAt < 0f || now - watch.LastHpAt >= HpHitGap);
            bool dueBeat = watch.LastHpAt < 0f || now - watch.LastHpAt >= HpBeat;
            watch.LastHp = hp;
            if (!dueHit && !dueBeat)
            {
                return count;
            }

            watch.LastHpAt = now;
            string extra = ",\"hp\":" + hp.ToString(CultureInfo.InvariantCulture)
                + ",\"hpPercent\":" + Pct(hp, watch.MaxHp);
            return Push(sink, count, capacity, KindHp, watch.Name, extra, string.Empty);
        }

        static int NoteAttack(Watch watch, EnemySeeker enemy, int phase, float until, float now, Note[] sink, int count, int capacity)
        {
            bool winding = ReadBool(_windField, enemy, false);
            float radial = ReadFloat(_radialField, enemy, 0f);
            if (!winding && radial <= 0f)
            {
                return count;
            }

            int stepIndex = ReadInt(_stepField, enemy, -1);
            if (stepIndex == watch.LastStep)
            {
                return count;
            }

            watch.LastStep = stepIndex;
            int live = ReadInt(_liveField, enemy, 0);
            int display = phase + 1;
            bool during = BossPhases.GateActive(now, until);
            if (during)
            {
                watch.AttacksInStagger += 1;
            }

            string attack = AttackName(live);
            RememberAttack(watch, display, attack);

            string extra = ",\"attack\":\"" + attack + "\",\"attackId\":" + live.ToString(CultureInfo.InvariantCulture)
                + ",\"phase\":" + display.ToString(CultureInfo.InvariantCulture)
                + ",\"during_stagger\":" + Bool(during);
            return Push(sink, count, capacity, KindAttack, watch.Name, extra, string.Empty);
        }

        static int NoteDeath(Watch watch, float elapsed, string end, float now, Note[] sink, int count, int capacity)
        {
            if (watch.Dead)
            {
                return count;
            }

            if (watch.Stagger)
            {
                count = CloseStagger(watch, now, sink, count, capacity);
            }

            count = NoteSettled(watch, now, elapsed, true, sink, count, capacity);
            watch.Dead = true;
            watch.DeathElapsed = elapsed;
            watch.End = end;
            float fight = elapsed - watch.SpawnElapsed;
            if (fight < 0f)
            {
                fight = 0f;
            }

            string extra = ",\"fight\":" + fight.ToString("0.000", CultureInfo.InvariantCulture)
                + ",\"end\":\"" + end + "\"";
            return Push(sink, count, capacity, KindDeath, watch.Name, extra, string.Empty);
        }

        static int NoteCadence(int world, int wave, Note[] sink, int count, int capacity)
        {
            if (_cadenceWave != wave)
            {
                _cadenceWave = wave;
                _cadenceAt = 0f;
                _cadenceIndex = 0;
            }

            if (_cadenceIndex >= CadenceCap || Time.time < _cadenceAt)
            {
                return count;
            }

            _cadenceIndex += 1;
            _cadenceAt = Time.time + FrameCadence;
            string tail = "cadence_" + _cadenceIndex.ToString("00", CultureInfo.InvariantCulture);
            return Push(sink, count, capacity, string.Empty, string.Empty, string.Empty, WorldFile(world, tail));
        }

        static int NoteBar(int world, int wave, Note[] sink, int count, int capacity)
        {
            if (_barWave != wave)
            {
                _barWave = wave;
                _barTaken = false;
            }

            if (_barTaken || !BarVisible())
            {
                return count;
            }

            _barTaken = true;
            return Push(sink, count, capacity, string.Empty, string.Empty, string.Empty, WorldFile(world, "bar_phases"));
        }

        static bool BarVisible()
        {
            GameObject bar = GameObject.Find("BossBar");
            if (bar == null || !bar.activeInHierarchy)
            {
                return false;
            }

            GameObject tick50 = GameObject.Find("BossTick50");
            GameObject tick20 = GameObject.Find("BossTick20");
            if (tick50 == null || tick20 == null)
            {
                return false;
            }

            return tick50.activeInHierarchy && tick20.activeInHierarchy;
        }

        static int GateFloor(int phase, int maxHp)
        {
            if (phase >= (int)BossPhase.Three)
            {
                return 1;
            }

            return BossPhases.ThresholdHp(maxHp, BossPhase.Three);
        }

        static string AttackName(int step)
        {
            if (step == BossWorldTwist.StepRadial2)
            {
                return "R2";
            }

            if (step == BossWorldTwist.StepAimed2)
            {
                return "A2";
            }

            if (step == BossWorldTwist.StepGap)
            {
                return "G";
            }

            if (step == BossWorldTwist.StepAimed)
            {
                return "A";
            }

            if (step == BossWorldTwist.StepRadial)
            {
                return "R";
            }

            if (step == BossWorldTwist.StepFan)
            {
                return "F";
            }

            if (step == BossWorldTwist.StepRadialRot)
            {
                return "RR";
            }

            return "S" + step.ToString(CultureInfo.InvariantCulture);
        }

        static string ExpectedOrder(int grade)
        {
            if (grade > 0)
            {
                return SpecPhase3Order;
            }

            int length = BossWorldTwist.PatternLength(2, 0);
            StringBuilder builder = new StringBuilder();
            for (int index = 0; index < length; index++)
            {
                if (index > 0)
                {
                    builder.Append(' ');
                }

                builder.Append(AttackName(BossWorldTwist.PatternStep(2, 0, index)));
            }

            return builder.ToString();
        }

        static void AppendBossRow(StringBuilder builder, int number, Watch watch)
        {
            BossChecks marks = Evaluate(watch);
            builder.Append("| ");
            builder.Append(number.ToString(CultureInfo.InvariantCulture));
            builder.Append(" | ");
            builder.Append(watch.Wave.ToString(CultureInfo.InvariantCulture));
            builder.Append(" | ");
            builder.Append(Cell(watch.Name));
            builder.Append(" | ");
            builder.Append(Cell(watch.BossId));
            builder.Append(" | ");
            builder.Append(PhasesReached(watch).ToString(CultureInfo.InvariantCulture));
            builder.Append(" | ");
            builder.Append(Cell(OrderText(watch, 1)));
            builder.Append(" | ");
            builder.Append(Cell(OrderText(watch, 2)));
            builder.Append(" | ");
            builder.Append(Cell(OrderText(watch, 3)));
            builder.Append(" | ");
            builder.Append(Cell(Outcome(watch)));
            builder.Append(" | ");
            builder.Append(marks.Stagger);
            builder.Append(" | ");
            builder.Append(marks.Attacks);
            builder.Append(" | ");
            builder.Append(marks.Gate);
            builder.Append(" | ");
            builder.Append(marks.Order);
            builder.Append(" |\n");
        }

        static void AppendBoss(StringBuilder builder, Watch watch)
        {
            builder.Append("\n### ");
            builder.Append(watch.Name);
            builder.Append(" id ");
            builder.Append(watch.BossId.Length == 0 ? "none" : watch.BossId);
            builder.Append(" world ");
            builder.Append(watch.World.ToString(CultureInfo.InvariantCulture));
            builder.Append(" wave ");
            builder.Append(watch.Wave.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n\n- Spawn time: ");
            builder.Append(watch.SpawnElapsed.ToString("0.000", CultureInfo.InvariantCulture));
            int phaseCount = watch.Phases;
            if (phaseCount > PhaseHist)
            {
                phaseCount = PhaseHist;
            }

            for (int index = 0; index < phaseCount; index++)
            {
                builder.Append("\n- Phase ");
                builder.Append(watch.PhaseNum[index].ToString(CultureInfo.InvariantCulture));
                builder.Append(" at ");
                builder.Append(watch.PhaseTime[index].ToString("0.000", CultureInfo.InvariantCulture));
                builder.Append(" hp ");
                builder.Append(Pct(watch.PhaseHp[index], watch.MaxHp));
                builder.Append("% (");
                builder.Append(watch.PhaseHp[index].ToString(CultureInfo.InvariantCulture));
                builder.Append('/');
                builder.Append(watch.MaxHp.ToString(CultureInfo.InvariantCulture));
                builder.Append(')');
            }

            int staggerCount = watch.Staggers;
            if (staggerCount > StaggerHist)
            {
                staggerCount = StaggerHist;
            }

            for (int index = 0; index < staggerCount; index++)
            {
                builder.Append("\n- Stagger ");
                builder.Append((index + 1).ToString(CultureInfo.InvariantCulture));
                builder.Append(" phase ");
                builder.Append(watch.StaggerPhase[index].ToString(CultureInfo.InvariantCulture));
                builder.Append(" duration ");
                builder.Append(watch.Dur[index].ToString("0.000", CultureInfo.InvariantCulture));
                builder.Append(" s floor ");
                builder.Append(watch.Floor[index].ToString(CultureInfo.InvariantCulture));
                builder.Append(" hp min ");
                builder.Append(watch.Min[index].ToString(CultureInfo.InvariantCulture));
                builder.Append(" stopped ");
                builder.Append(watch.Stopped[index] ? "yes" : "no");
                builder.Append(" held ");
                builder.Append(watch.Broke[index] || watch.Min[index] < watch.Floor[index] ? "no" : "yes");
            }

            if (watch.Stagger)
            {
                builder.Append("\n- Stagger open phase ");
                builder.Append((watch.Phase + 1).ToString(CultureInfo.InvariantCulture));
                builder.Append(" floor ");
                builder.Append(watch.StaggerFloor.ToString(CultureInfo.InvariantCulture));
                builder.Append(" hp min ");
                builder.Append(watch.StaggerMin.ToString(CultureInfo.InvariantCulture));
                builder.Append(" stopped ");
                builder.Append(watch.StaggerStopped ? "yes" : "no");
            }

            builder.Append("\n- Phases reached: ");
            builder.Append(PhasesReached(watch).ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Outcome: ");
            builder.Append(Outcome(watch));
            builder.Append("\n- HP gate rule: phase 2 clamps to 20% HP, phase 3 clamps to 1 HP");
            builder.Append("\n- Attacks started during stagger: ");
            builder.Append(watch.AttacksInStagger.ToString(CultureInfo.InvariantCulture));
            builder.Append("\n- Phase 1 attack order: ");
            builder.Append(OrderText(watch, 1));
            builder.Append("\n- Phase 2 attack order: ");
            builder.Append(OrderText(watch, 2));
            builder.Append("\n- Phase 3 attack order: ");
            builder.Append(watch.Phase3.Length == 0 ? "none" : watch.Phase3);
            builder.Append("\n- Spec phase 3 order: ");
            builder.Append(SpecPhase3Order);
            builder.Append("\n- Death time: ");
            if (watch.DeathElapsed < 0f)
            {
                builder.Append("not observed");
                builder.Append("\n- Fight duration: not observed");
            }
            else
            {
                builder.Append(watch.DeathElapsed.ToString("0.000", CultureInfo.InvariantCulture));
                float fight = watch.DeathElapsed - watch.SpawnElapsed;
                if (fight < 0f)
                {
                    fight = 0f;
                }

                builder.Append("\n- Fight duration: ");
                builder.Append(fight.ToString("0.000", CultureInfo.InvariantCulture));
                builder.Append(" end ");
                builder.Append(watch.End);
            }

            BossChecks marks = Evaluate(watch);
            if (marks.Stagger == "INCOMPLETE")
            {
                builder.Append("\n- INCOMPLETE stagger ≈ 1.0 s");
            }
            else if (marks.Stagger == "FAIL")
            {
                builder.Append("\n- FAIL stagger ≈ 1.0 s");
            }
            else
            {
                builder.Append("\n- PASS stagger ≈ 1.0 s");
            }

            if (marks.Attacks == "INCOMPLETE")
            {
                builder.Append("\n- INCOMPLETE 0 attacks in stagger");
            }
            else if (marks.Attacks == "FAIL")
            {
                builder.Append("\n- FAIL 0 attacks in stagger");
            }
            else
            {
                builder.Append("\n- PASS 0 attacks in stagger");
            }

            if (marks.Gate == "INCOMPLETE")
            {
                builder.Append("\n- INCOMPLETE HP gate held");
            }
            else if (marks.Gate == "FAIL")
            {
                builder.Append("\n- FAIL HP gate held");
            }
            else
            {
                builder.Append("\n- PASS HP gate held");
            }

            if (marks.Order == "INCOMPLETE")
            {
                builder.Append("\n- INCOMPLETE phase order correct");
            }
            else if (marks.Order == "FAIL")
            {
                builder.Append("\n- FAIL phase order correct");
            }
            else
            {
                builder.Append("\n- PASS phase order correct");
            }

            builder.Append("\n");
        }

        static BossChecks Evaluate(Watch watch)
        {
            BossChecks marks = new BossChecks();
            int closed = watch.Staggers;
            bool overflow = closed > StaggerHist;
            if (overflow)
            {
                closed = StaggerHist;
            }

            bool staggerSeen = watch.Staggers > 0;
            bool durationOk = staggerSeen && !overflow;
            for (int index = 0; index < closed; index++)
            {
                if (watch.Dur[index] < StaggerLow || watch.Dur[index] > StaggerHigh)
                {
                    durationOk = false;
                }
            }

            marks.Stagger = Mark(staggerSeen, durationOk);
            bool attackSeen = watch.Staggers > 0 || watch.Stagger;
            marks.Attacks = Mark(attackSeen, watch.AttacksInStagger == 0);
            bool gateSeen = attackSeen;
            bool gateOk = gateSeen && !overflow;
            for (int index = 0; index < closed; index++)
            {
                if (watch.Broke[index] || watch.Min[index] < watch.Floor[index])
                {
                    gateOk = false;
                }
            }

            if (watch.Stagger && (watch.StaggerBroke || watch.StaggerMin < watch.StaggerFloor))
            {
                gateOk = false;
            }

            marks.Gate = Mark(gateSeen, gateOk);
            marks.Order = PhaseOrderMark(watch);
            return marks;
        }

        static string Mark(bool observed, bool ok)
        {
            if (!observed)
            {
                return "INCOMPLETE";
            }

            if (!ok)
            {
                return "FAIL";
            }

            return "PASS";
        }

        static string PhaseOrderMark(Watch watch)
        {
            if (!Phase3OrderObserved(watch))
            {
                return "INCOMPLETE";
            }

            if (!OrderMatches(watch.Phase3, ExpectedOrder(watch.Grade)))
            {
                return "FAIL";
            }

            return "PASS";
        }

        static bool Phase3OrderObserved(Watch watch)
        {
            if (watch == null || watch.Phase < (int)BossPhase.Three)
            {
                return false;
            }

            string expected = ExpectedOrder(watch.Grade);
            int need = TokenCount(expected);
            if (need < 1)
            {
                return false;
            }

            return TokenCount(watch.Phase3) >= need;
        }

        static int TokenCount(string text)
        {
            if (text == null || text.Length == 0)
            {
                return 0;
            }

            int count = 1;
            for (int index = 0; index < text.Length; index++)
            {
                if (text[index] == ' ')
                {
                    count += 1;
                }
            }

            return count;
        }

        static void RememberAttack(Watch watch, int display, string attack)
        {
            if (watch.Order == null)
            {
                watch.Order = new string[OrderCap];
            }

            int slot = display;
            if (slot < 1)
            {
                slot = 1;
            }

            if (slot > 3)
            {
                slot = 3;
            }

            if (slot >= watch.Order.Length)
            {
                return;
            }

            if (watch.Order[slot] == null)
            {
                watch.Order[slot] = string.Empty;
            }

            if (watch.Order[slot].Length >= 120)
            {
                return;
            }

            if (watch.Order[slot].Length > 0)
            {
                watch.Order[slot] = watch.Order[slot] + " ";
            }

            watch.Order[slot] = watch.Order[slot] + attack;
            if (slot >= 3)
            {
                watch.Phase3 = watch.Order[slot];
            }
        }

        static int PhasesReached(Watch watch)
        {
            int reached = 0;
            if (watch.Phase >= 0)
            {
                reached = watch.Phase + 1;
            }

            int count = watch.Phases;
            if (count > PhaseHist)
            {
                count = PhaseHist;
            }

            for (int index = 0; index < count; index++)
            {
                if (watch.PhaseNum[index] > reached)
                {
                    reached = watch.PhaseNum[index];
                }
            }

            return reached;
        }

        static string OrderText(Watch watch, int display)
        {
            if (watch == null || watch.Order == null || display < 0 || display >= watch.Order.Length)
            {
                return "none";
            }

            string text = watch.Order[display];
            if (text == null || text.Length == 0)
            {
                return "none";
            }

            return text;
        }

        static string Outcome(Watch watch)
        {
            if (watch.End != null && watch.End.Length > 0)
            {
                return watch.End;
            }

            return "run ended";
        }

        static string Cell(string value)
        {
            if (value == null || value.Length == 0)
            {
                return "none";
            }

            return value.Replace("|", "/").Replace("\r", " ").Replace("\n", " ");
        }

        static int Push(Note[] sink, int count, int capacity, string kind, string name, string extra, string frame)
        {
            if (sink == null || count >= capacity || count < 0)
            {
                return count;
            }

            sink[count].Kind = kind ?? string.Empty;
            sink[count].Name = name ?? string.Empty;
            sink[count].Extra = extra ?? string.Empty;
            sink[count].Frame = frame ?? string.Empty;
            return count + 1;
        }

        static string WorldFile(int world, string tail)
        {
            int safe = world;
            if (safe < 1)
            {
                safe = 1;
            }

            if (safe > 999)
            {
                safe = 999;
            }

            return "boss_w" + safe.ToString(CultureInfo.InvariantCulture) + "_" + tail + ".png";
        }

        static string Pct(int hp, int maxHp)
        {
            int safe = maxHp < 1 ? 1 : maxHp;
            float percent = (hp * 100f) / safe;
            return percent.ToString("0.0", CultureInfo.InvariantCulture);
        }

        static string Bool(bool value)
        {
            return value ? "true" : "false";
        }

        static string Json(string value)
        {
            if (value == null || value.Length == 0)
            {
                return string.Empty;
            }

            return value.Replace("\\", string.Empty).Replace("\"", string.Empty);
        }
    }
}
