using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Optional arena-hit callback. Null in normal play. The long-run harness
    /// arms it so cell and vent damage can be counted at the source.
    /// </summary>
    public static class ArenaHitProbe
    {
        public const string SourceCell = "cell";
        public const string SourceVent = "vent";
        public const string TargetEnemy = "enemy";
        public const string TargetBoss = "boss";
        public const string TargetAsteroid = "asteroid";
        public const string TargetPlayer = "player";

        public struct Sample
        {
            public string Source;
            public string Target;
            public int Damage;
            public bool Killed;
            public int TargetId;
        }

        public static System.Action<Sample> Hit;

        public static bool Armed
        {
            get { return Hit != null; }
        }

        public static int BodyId(Object body)
        {
            if (body == null)
            {
                return 0;
            }

            return body.GetEntityId().GetHashCode();
        }

        public static void AfterEnemy(string source, EnemySeeker enemy, int hpBefore, bool boss, int targetId)
        {
            if (Hit == null)
            {
                return;
            }

            bool gone = enemy == null;
            int hpAfter = gone ? 0 : enemy.CurrentHp;
            Note(source, boss ? TargetBoss : TargetEnemy, hpBefore, hpAfter, gone, targetId);
        }

        public static void AfterAsteroid(string source, Asteroid rock, int hitsBefore, int targetId)
        {
            if (Hit == null)
            {
                return;
            }

            bool gone = rock == null;
            int hitsAfter = gone ? 0 : rock.HitsRemaining;
            Note(source, TargetAsteroid, hitsBefore, hitsAfter, gone, targetId);
        }

        // Recorded by ShipHealth immediately after damage is applied, before
        // death handling respawns the player and restores hull and shield.
        public static void PlayerDamage(DamageCause cause, ShipHealth health, int hullBefore, int shieldBefore, int hullAfter, int shieldAfter)
        {
            if (Hit == null)
            {
                return;
            }

            string source;
            if (cause == DamageCause.FuelCell)
            {
                source = SourceCell;
            }
            else if (cause == DamageCause.PlasmaVent)
            {
                source = SourceVent;
            }
            else
            {
                return;
            }

            int hullLost = hullBefore - (hullAfter < 0 ? 0 : hullAfter);
            int shieldLost = shieldBefore - shieldAfter;
            Sample sample;
            sample.Source = source;
            sample.Target = TargetPlayer;
            sample.Damage = (hullLost > 0 ? hullLost : 0) + (shieldLost > 0 ? shieldLost : 0);
            sample.Killed = hullBefore > 0 && hullAfter <= 0;
            sample.TargetId = BodyId(health);
            Hit(sample);
        }

        static void Note(string source, string target, int before, int after, bool gone, int targetId)
        {
            int applied = before - after;
            if (applied < 0)
            {
                applied = 0;
            }

            bool killed = before > 0 && (after <= 0 || gone);
            if (applied <= 0 && !killed)
            {
                return;
            }

            Sample sample;
            sample.Source = source ?? string.Empty;
            sample.Target = target ?? string.Empty;
            sample.Damage = applied;
            sample.Killed = killed;
            sample.TargetId = targetId;
            Hit(sample);
        }
    }
}
