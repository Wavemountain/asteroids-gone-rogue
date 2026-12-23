namespace AsteroidsGoneRogue.EditorTools
{
    /// <summary>
    /// Stick policy for the long-run harness. The harness applies it only by
    /// writing the axes ShipController already reads. Perception numbers, owned
    /// by the caller: samples are 220 ms old (inside the 200–250 ms human
    /// window) and a new stick is held for at least 200 ms.
    /// Kind 0 is a body, 1 is a large body (boss or big rock), 2 is a shot.
        /// Velocity is observed motion, not a private projectile field.
        /// Threats are scored by time-to-closest-approach, not position alone.
        /// Ramming enemies and bolts outrank a slow asteroid. The stick is the
        /// only output: move, aim, fire, and utility. Nothing here writes
        /// health, lives, credits, transforms, velocity, or time scale.
        /// </summary>
        public static class LongRunPilot
        {
        public const int ThreatCap = 48;
        public const float EvadeRadius = 14f;
        public const float Standoff = 8f;
        /// <summary>
        /// Scout, Drone, and Gunner bolts travel at 16 m/s (EnemyCatalog.BoltSpeed)
        /// and live 2.7 s (Projectile.Lifetime), so they fly about 43 m, past the
        /// 30 m arena. A player cannot stand outside that range. 16 m is one
        /// second of flight, longer than the 220 ms reaction plus the 200 ms hold.
        /// Sniper bolts are 22 m/s; 16 m is still 0.73 s of flight.
        /// </summary>
        public const float ShooterStandoff = 16f;
        public const float BossStandoff = 14f;
        /// <summary>Rammers (scouts that body-check, swarmlings, brutes) are kept outside this gap.</summary>
        public const float EnemyStandoff = 10f;
        public const float ShipRadius = 0.7f;
        public const float TelegraphMargin = 1.6f;
        public const float ContactGap = 6f;
        public const float BoltSpeed = 16f;
        public const float ContactHorizon = 1.05f;
        public const float FireRange = 26f;
        public const float FireAlign = 0.55f;
        public const float EdgePush = 8f;
        public const float ReactionSeconds = 0.22f;
        public const float InputHoldSeconds = 0.20f;
        public const int KindBody = 0;
        public const int KindLarge = 1;
        public const int KindShot = 2;
        public const int RoleRock = 0;
        public const int RoleEnemy = 1;
        public const int RoleShooter = 2;
        public const int RoleGuardian = 3;
        public const int RoleTelegraph = 4;
        public const float PillarKeep = 10.2f;

        public struct Threat
        {
            public float X;
            public float Z;
            public float Vx;
            public float Vz;
            public float Radius;
            public int Kind;
            public int Role;
        }

        public struct Stick
        {
            public float MoveX;
            public float MoveY;
            public float AimX;
            public float AimY;
            public bool Fire;
            public bool Utility;
            public string Maneuver;
            public string FireReason;
            public string Prio;
            public float Score;
            public string Runner;
            public float RunnerScore;
            public float StandoffDist;
            public float CenterDist;
            public string Metric;
            public string Reason;
            public string Near;
        }

        public static int RoleOf(string name, int kind)
        {
            if (kind == KindShot || name == null)
            {
                return RoleRock;
            }

            if (name.IndexOf("Telegraph", System.StringComparison.Ordinal) >= 0)
            {
                return RoleTelegraph;
            }

            if (name.IndexOf("WorldGuardian", System.StringComparison.Ordinal) >= 0)
            {
                return RoleGuardian;
            }

            if (name.IndexOf("Scout", System.StringComparison.Ordinal) >= 0
                || name.IndexOf("Drone", System.StringComparison.Ordinal) >= 0
                || name.IndexOf("Gunner", System.StringComparison.Ordinal) >= 0
                || name.IndexOf("Bomber", System.StringComparison.Ordinal) >= 0
                || name.IndexOf("Sniper", System.StringComparison.Ordinal) >= 0)
            {
                return RoleShooter;
            }

            if (name.StartsWith("Enemy", System.StringComparison.Ordinal)
                || name.IndexOf("Brute", System.StringComparison.Ordinal) >= 0
                || name.IndexOf("Swarm", System.StringComparison.Ordinal) >= 0)
            {
                return RoleEnemy;
            }

            return RoleRock;
        }

        public static string TypeName(int role)
        {
            if (role == RoleTelegraph)
            {
                return "telegraph";
            }

            if (role == RoleGuardian)
            {
                return "guardian";
            }

            if (role == RoleShooter)
            {
                return "shooter";
            }

            if (role == RoleEnemy)
            {
                return "enemy";
            }

            return "rock";
        }

        public static void FillBoltVelocity(Threat[] threats, int count, float shipX, float shipZ)
        {
            if (threats == null || count <= 0)
            {
                return;
            }

            int limit = count < threats.Length ? count : threats.Length;
            for (int index = 0; index < limit; index++)
            {
                if (threats[index].Kind != KindShot)
                {
                    continue;
                }

                float speedSq = (threats[index].Vx * threats[index].Vx) + (threats[index].Vz * threats[index].Vz);
                if (speedSq > 0.25f)
                {
                    continue;
                }

                float originX = shipX;
                float originZ = shipZ;
                bool found = false;
                float best = 1000000f;
                for (int body = 0; body < limit; body++)
                {
                    if (threats[body].Kind == KindShot)
                    {
                        continue;
                    }

                    if (threats[body].Role != RoleShooter && threats[body].Role != RoleGuardian)
                    {
                        continue;
                    }

                    float dx = threats[index].X - threats[body].X;
                    float dz = threats[index].Z - threats[body].Z;
                    float distSq = (dx * dx) + (dz * dz);
                    if (distSq < 0.04f || distSq >= best)
                    {
                        continue;
                    }

                    best = distSq;
                    originX = threats[body].X;
                    originZ = threats[body].Z;
                    found = true;
                }

                float dirX = found ? threats[index].X - originX : shipX - threats[index].X;
                float dirZ = found ? threats[index].Z - originZ : shipZ - threats[index].Z;
                float len = (float)System.Math.Sqrt((dirX * dirX) + (dirZ * dirZ));
                if (len < 0.05f)
                {
                    dirX = 0f;
                    dirZ = -1f;
                    len = 1f;
                }

                threats[index].Vx = dirX / len * BoltSpeed;
                threats[index].Vz = dirZ / len * BoltSpeed;
            }
        }

        /// <summary>
        /// Time until the closest approach, the miss distance at that time
        /// (surface, after radii), and closing speed in m/s. Positive closing
        /// means the threat is eating the gap. Ship velocity is the player's
        /// own observed motion.
        /// </summary>
        public static void ClosestApproach(
            float shipX,
            float shipZ,
            float shipVx,
            float shipVz,
            Threat threat,
            out float tca,
            out float miss,
            out float closing)
        {
            float relX = threat.X - shipX;
            float relZ = threat.Z - shipZ;
            float relVx = threat.Vx - shipVx;
            float relVz = threat.Vz - shipVz;
            float distSq = (relX * relX) + (relZ * relZ);
            if (distSq < 0.04f)
            {
                distSq = 0.04f;
            }

            float dist = (float)System.Math.Sqrt(distSq);
            float radii = threat.Radius > 0f ? threat.Radius : 0f;
            if (threat.Kind == KindShot)
            {
                radii += ShipRadius;
            }

            float speedSq = (relVx * relVx) + (relVz * relVz);
            float raw = dist - radii;
            if (raw < 0f)
            {
                raw = 0f;
            }

            if (speedSq < 0.04f)
            {
                tca = raw < 1.2f ? 0.05f : 99f;
                miss = raw;
                closing = 0f;
                return;
            }

            float t = -((relX * relVx) + (relZ * relVz)) / speedSq;
            if (t < 0f)
            {
                t = 0f;
            }

            if (t > 3f)
            {
                t = 3f;
            }

            float sepX = relX + (relVx * t);
            float sepZ = relZ + (relVz * t);
            float sep = (float)System.Math.Sqrt((sepX * sepX) + (sepZ * sepZ)) - radii;
            if (sep < 0f)
            {
                sep = 0f;
            }

            tca = t;
            miss = sep;
            closing = (dist - (sep + radii)) / (t > 0.05f ? t : 0.05f);
            if (closing < 0f)
            {
                closing = 0f;
            }
        }

        static float BandFor(int role)
        {
            if (role == RoleGuardian)
            {
                return BossStandoff;
            }

            if (role == RoleShooter)
            {
                return ShooterStandoff;
            }

            if (role == RoleEnemy)
            {
                return EnemyStandoff;
            }

            if (role == RoleTelegraph)
            {
                return TelegraphMargin;
            }

            return 0f;
        }

        /// <summary>
        /// Rammers and bolts outrank a slow rock. A body that will actually
        /// arrive first still wins over a distant ship of any role.
        /// </summary>
        static float ThreatScore(int role, int kind, float surface, float tca, float miss, bool shotInFlight)
        {
            float score = 8f / (1f + surface);
            if (kind == KindShot)
            {
                score += 64f;
            }
            else if (role == RoleEnemy)
            {
                score += 58f;
            }
            else if (role == RoleShooter)
            {
                score += 50f;
            }
            else if (role == RoleGuardian)
            {
                score += 44f;
            }
            else if (role == RoleTelegraph)
            {
                score += 24f;
            }
            else
            {
                score += 3f;
            }

            bool colliding = tca < 1.25f && miss < 2.4f;
            if (colliding)
            {
                float urgent = (1.25f - tca) * (2.4f - miss);
                if (kind == KindShot || role == RoleEnemy || role == RoleShooter)
                {
                    score += urgent * 36f;
                }
                else if (role == RoleGuardian || role == RoleTelegraph)
                {
                    score += urgent * 22f;
                }
                else
                {
                    score += urgent * 8f;
                }
            }

            if ((role == RoleShooter || role == RoleGuardian) && shotInFlight)
            {
                score += 10f;
            }

            return score;
        }

        static void EscapeAxes(
            float shipX,
            float shipZ,
            float shipVx,
            float shipVz,
            Threat threat,
            float tca,
            out float awayX,
            out float awayZ,
            out float sideX,
            out float sideZ)
        {
            float relX = threat.X - shipX;
            float relZ = threat.Z - shipZ;
            float relVx = threat.Vx - shipVx;
            float relVz = threat.Vz - shipVz;
            float sepX = relX + (relVx * tca);
            float sepZ = relZ + (relVz * tca);
            float sepLen = (float)System.Math.Sqrt((sepX * sepX) + (sepZ * sepZ));
            float awayLen = (float)System.Math.Sqrt((relX * relX) + (relZ * relZ));
            if (awayLen < 0.001f)
            {
                awayLen = 0.001f;
            }

            awayX = -relX / awayLen;
            awayZ = -relZ / awayLen;
            if (sepLen >= 0.2f)
            {
                awayX = -sepX / sepLen;
                awayZ = -sepZ / sepLen;
            }

            float vx = relVx;
            float vz = relVz;
            float speed = (float)System.Math.Sqrt((vx * vx) + (vz * vz));
            if (speed < 0.2f)
            {
                vx = relX;
                vz = relZ;
                speed = awayLen;
            }

            if (speed < 0.05f)
            {
                sideX = -awayZ;
                sideZ = awayX;
                return;
            }

            sideX = vz / speed;
            sideZ = -vx / speed;
        }

        public static Stick Decide(
            float shipX,
            float shipZ,
            float forwardX,
            float forwardZ,
            Threat[] threats,
            int threatCount,
            float distanceToEdge,
            float shotSpeed = 28f,
            float shipVx = 0f,
            float shipVz = 0f)
        {
            if (shotSpeed < 4f)
            {
                shotSpeed = 28f;
            }

            Stick stick = new Stick();
            stick.Maneuver = "hold";
            stick.FireReason = "no-target";
            stick.Prio = "none";
            stick.Runner = "none";
            stick.Reason = "hold";
            stick.Near = "none";
            stick.StandoffDist = -1f;
            stick.CenterDist = -1f;
            stick.Metric = "surface";
            int count = threatCount;
            if (threats == null)
            {
                count = 0;
            }
            else if (count > threats.Length)
            {
                count = threats.Length;
            }

            if (count < 0)
            {
                count = 0;
            }

            FillBoltVelocity(threats, count, shipX, shipZ);
            bool shotInFlight = false;
            for (int shotIndex = 0; shotIndex < count; shotIndex++)
            {
                if (threats[shotIndex].Kind == KindShot)
                {
                    shotInFlight = true;
                    break;
                }
            }

            float nearest = 1000000f;
            float aimX = forwardX;
            float aimZ = forwardZ;
            bool haveAim = (forwardX * forwardX) + (forwardZ * forwardZ) > 0.0001f;
            float evadeX = 0f;
            float evadeZ = 0f;
            bool shotThreat = false;
            bool imminent = false;
            bool bodyThreat = false;
            float closeX = shipX;
            float closeZ = shipZ;
            float closeSurface = 1000000f;
            float closeTtc = 99f;
            float closeClosing = 0f;
            bool closeTouching = false;
            int closeRole = RoleRock;
            float bestScore = -1f;
            float runnerScore = -1f;
            bool anyBody = false;
            float dodgeTti = 99f;
            float shooterX = shipX;
            float shooterZ = shipZ;
            float shooterDist = 1000000f;
            float closeVx = 0f;
            float closeVz = 0f;
            bool haveDodge = false;
            float dodgeVx = 0f;
            float dodgeVz = 1f;
            float dodgeSpeed = 1f;
            float dodgeX = shipX;
            float dodgeZ = shipZ;
            float aimVx = 0f;
            float aimVz = 0f;
            float aimDist = 1f;
            string nearA = string.Empty;
            string nearB = string.Empty;
            string nearC = string.Empty;
            float nearAs = -1f;
            float nearBs = -1f;
            float nearCs = -1f;
            for (int index = 0; index < count; index++)
            {
                Threat threat = threats[index];
                float dx = shipX - threat.X;
                float dz = shipZ - threat.Z;
                float distSq = (dx * dx) + (dz * dz);
                if (distSq < 0.04f)
                {
                    distSq = 0.04f;
                }

                float dist = (float)System.Math.Sqrt(distSq);
                float bodyRadius = threat.Radius > 0f ? threat.Radius : 0f;
                float surface = dist - bodyRadius;
                if (surface < 0f)
                {
                    surface = 0f;
                }

                float reach = ContactGap;
                if (threat.Kind == KindLarge || threat.Role == RoleGuardian)
                {
                    float bodySpeed = (float)System.Math.Sqrt((threat.Vx * threat.Vx) + (threat.Vz * threat.Vz));
                    reach = ContactGap + bodyRadius + (bodySpeed * 0.45f);
                }

                float tca;
                float miss;
                float closingSpeed;
                ClosestApproach(shipX, shipZ, shipVx, shipVz, threat, out tca, out miss, out closingSpeed);
                string typeName = threat.Kind == KindShot ? "shot" : TypeName(threat.Role);
                float listed = ThreatScore(threat.Role, threat.Kind, surface, tca, miss, shotInFlight);
                string piece = typeName
                    + ":" + surface.ToString("0.0")
                    + ":close=" + closingSpeed.ToString("0.0");
                if (listed > nearAs)
                {
                    nearC = nearB;
                    nearCs = nearBs;
                    nearB = nearA;
                    nearBs = nearAs;
                    nearA = piece;
                    nearAs = listed;
                }
                else if (listed > nearBs)
                {
                    nearC = nearB;
                    nearCs = nearBs;
                    nearB = piece;
                    nearBs = listed;
                }
                else if (listed > nearCs)
                {
                    nearC = piece;
                    nearCs = listed;
                }

                if (threat.Kind == KindShot)
                {
                    if (tca < 1.6f && miss < 3.5f && closingSpeed > 0.5f)
                    {
                        shotThreat = true;
                        float tti = tca < 0.02f ? dist / 16f : tca;
                        if (tti < 0.45f)
                        {
                            imminent = true;
                        }

                        if (!haveDodge || tti < dodgeTti)
                        {
                            haveDodge = true;
                            dodgeTti = tti;
                            dodgeVx = threat.Vx;
                            dodgeVz = threat.Vz;
                            dodgeSpeed = (float)System.Math.Sqrt((threat.Vx * threat.Vx) + (threat.Vz * threat.Vz));
                            dodgeX = threat.X;
                            dodgeZ = threat.Z;
                        }
                    }
                }

                if (threat.Kind != KindShot)
                {
                    anyBody = true;
                    bool holdOff = threat.Role == RoleShooter
                        || threat.Role == RoleGuardian
                        || threat.Role == RoleEnemy
                        || threat.Role == RoleTelegraph;
                    bool touching = surface < 1.5f
                        || surface < reach
                        || (closingSpeed > 1f && tca < ContactHorizon)
                        || (threat.Role == RoleTelegraph && surface < TelegraphMargin);
                    float ttc = 99f;
                    if (closingSpeed > 1f && tca < 90f)
                    {
                        ttc = tca;
                    }
                    else if (surface < 1.5f)
                    {
                        ttc = 0.05f;
                    }
                    else if (touching)
                    {
                        ttc = 1.5f;
                    }

                    bool aimable = threat.Role != RoleTelegraph;
                    if (aimable)
                    {
                        float score = ThreatScore(threat.Role, threat.Kind, surface, tca, miss, shotInFlight);
                        if (score > bestScore)
                        {
                            if (bestScore >= 0f)
                            {
                                runnerScore = bestScore;
                                stick.RunnerScore = stick.Score;
                                stick.Runner = stick.Prio;
                            }

                            bestScore = score;
                            nearest = surface;
                            aimX = threat.X - shipX;
                            aimZ = threat.Z - shipZ;
                            aimVx = threat.Vx;
                            aimVz = threat.Vz;
                            aimDist = dist;
                            haveAim = true;
                            stick.Score = score;
                            stick.Prio = typeName;
                        }
                        else if (score > runnerScore)
                        {
                            runnerScore = score;
                            stick.RunnerScore = score;
                            stick.Runner = typeName;
                        }
                    }

                    if (holdOff && threat.Role != RoleRock && (stick.StandoffDist < 0f || surface < stick.StandoffDist))
                    {
                        stick.StandoffDist = surface;
                        stick.CenterDist = dist;
                    }

                    if (threat.Role == RoleShooter && dist < shooterDist)
                    {
                        shooterDist = dist;
                        shooterX = threat.X;
                        shooterZ = threat.Z;
                    }

                    float band = BandFor(threat.Role);
                    bool inBand = band > 0f && surface < band;
                    if (touching || inBand)
                    {
                        bodyThreat = true;
                        bool take = false;
                        if (touching && (!closeTouching || ttc < closeTtc))
                        {
                            take = true;
                        }
                        else if (!touching && !closeTouching && surface < closeSurface)
                        {
                            take = true;
                        }

                        if (take)
                        {
                            closeTouching = touching;
                            closeTtc = touching ? ttc : closeTtc;
                            closeSurface = surface;
                            closeClosing = closingSpeed;
                            closeX = threat.X;
                            closeZ = threat.Z;
                            closeVx = threat.Vx;
                            closeVz = threat.Vz;
                            closeRole = threat.Role;
                        }
                    }
                }

                if (dist < EvadeRadius)
                {
                    float weight = (EvadeRadius - dist) / distSq;
                    if (threat.Kind == KindShot)
                    {
                        weight *= 0.35f;
                    }

                    evadeX += dx * weight;
                    evadeZ += dz * weight;
                }
            }

            bool inContact = closeTouching;
            float moveX = evadeX * 0.25f;
            float moveZ = evadeZ * 0.25f;
            if (bodyThreat)
            {
                Threat closingBody = new Threat();
                closingBody.X = closeX;
                closingBody.Z = closeZ;
                closingBody.Vx = closeVx;
                closingBody.Vz = closeVz;
                closingBody.Radius = 0.5f;
                float escapeT = closeTtc;
                if (escapeT > 1.2f || escapeT < 0f)
                {
                    escapeT = 0.35f;
                }

                float awayX;
                float awayZ;
                float sideX;
                float sideZ;
                EscapeAxes(shipX, shipZ, shipVx, shipVz, closingBody, escapeT, out awayX, out awayZ, out sideX, out sideZ);
                float keepSide = SideScore(sideX, sideZ, shipX, shipZ, distanceToEdge, threats, count, shooterX, shooterZ, shooterDist);
                float flipSide = SideScore(-sideX, -sideZ, shipX, shipZ, distanceToEdge, threats, count, shooterX, shooterZ, shooterDist);
                if (flipSide > keepSide)
                {
                    sideX = -sideX;
                    sideZ = -sideZ;
                }

                float awayWeight = 0.45f;
                float sideWeight = 1.05f;
                if (inContact && closeClosing > 6f)
                {
                    awayWeight = 0.35f;
                    sideWeight = 1.85f;
                }
                else if (inContact)
                {
                    awayWeight = 1.1f;
                    sideWeight = 0.9f;
                }
                else if (closeRole == RoleShooter || closeRole == RoleGuardian || closeRole == RoleEnemy || closeRole == RoleTelegraph)
                {
                    awayWeight = 0.85f;
                    sideWeight = 1.7f;
                }

                moveX += (sideX * sideWeight) + (awayX * awayWeight);
                moveZ += (sideZ * sideWeight) + (awayZ * awayWeight);
            }

            if (haveDodge && dodgeSpeed > 0.1f)
            {
                Threat incoming = new Threat();
                incoming.X = dodgeX;
                incoming.Z = dodgeZ;
                incoming.Vx = dodgeVx;
                incoming.Vz = dodgeVz;
                incoming.Kind = KindShot;
                incoming.Radius = 0.4f;
                float shotAwayX;
                float shotAwayZ;
                float sideX;
                float sideZ;
                EscapeAxes(shipX, shipZ, shipVx, shipVz, incoming, dodgeTti, out shotAwayX, out shotAwayZ, out sideX, out sideZ);
                float keepSide = SideScore(sideX, sideZ, shipX, shipZ, distanceToEdge, threats, count, shooterX, shooterZ, shooterDist);
                float flipSide = SideScore(-sideX, -sideZ, shipX, shipZ, distanceToEdge, threats, count, shooterX, shooterZ, shooterDist);
                if (flipSide > keepSide)
                {
                    sideX = -sideX;
                    sideZ = -sideZ;
                }

                float shotWeight = imminent ? 2.2f : 0.85f;
                moveX += sideX * shotWeight;
                moveZ += sideZ * shotWeight;
            }
            else if (!shotThreat && !inContact && haveAim && nearest < 1000000f && nearest > Standoff)
            {
                float aimLen = (float)System.Math.Sqrt((aimX * aimX) + (aimZ * aimZ));
                if (aimLen > 0.001f)
                {
                    moveX += (aimX / aimLen) * 0.35f;
                    moveZ += (aimZ / aimLen) * 0.35f;
                }
            }

            float originSq = (shipX * shipX) + (shipZ * shipZ);
            if (!anyBody)
            {
                if (originSq > 0.25f)
                {
                    float origin = (float)System.Math.Sqrt(originSq);
                    float outX = shipX / origin;
                    float outZ = shipZ / origin;
                    moveX += -outZ;
                    moveZ += outX;
                    if (distanceToEdge < EdgePush)
                    {
                        float absX = shipX < 0f ? -shipX : shipX;
                        float absZ = shipZ < 0f ? -shipZ : shipZ;
                        bool corner = absX > origin * 0.55f && absZ > origin * 0.55f;
                        float edgeGain = corner ? 2.4f : 1f;
                        moveX -= outX * edgeGain;
                        moveZ -= outZ * edgeGain;
                    }
                }
                else
                {
                    moveX += 1f;
                }

            }
            else if (distanceToEdge < EdgePush && originSq > 0.25f)
            {
                float origin = (float)System.Math.Sqrt(originSq);
                float push = (EdgePush - distanceToEdge) / EdgePush;
                if (push < 1f)
                {
                    push = 1f;
                }

                float absX = shipX < 0f ? -shipX : shipX;
                float absZ = shipZ < 0f ? -shipZ : shipZ;
                bool corner = absX > origin * 0.55f && absZ > origin * 0.55f;
                float edgeGain = corner ? 3.2f : 1.6f;
                moveX -= (shipX / origin) * (edgeGain * push);
                moveZ -= (shipZ / origin) * (edgeGain * push);
            }

            float moveSq = (moveX * moveX) + (moveZ * moveZ);
            if (moveSq < 0.06f)
            {
                if (haveAim)
                {
                    moveX = -aimZ;
                    moveZ = aimX;
                    moveSq = (moveX * moveX) + (moveZ * moveZ);
                }
                else
                {
                    moveX = 1f;
                    moveZ = 0f;
                    moveSq = 1f;
                }
            }

            if (moveSq > 1f)
            {
                float moveLen = (float)System.Math.Sqrt(moveSq);
                moveX /= moveLen;
                moveZ /= moveLen;
            }

            stick.MoveX = moveX;
            stick.MoveY = moveZ;
            if (haveAim && aimDist > 0.2f)
            {
                float leadT = aimDist / shotSpeed;
                if (leadT > 1.2f)
                {
                    leadT = 1.2f;
                }

                aimX += aimVx * leadT;
                aimZ += aimVz * leadT;
            }

            if (haveAim)
            {
                float aimSq = (aimX * aimX) + (aimZ * aimZ);
                if (aimSq > 0.0001f)
                {
                    float aimLen = (float)System.Math.Sqrt(aimSq);
                    stick.AimX = aimX / aimLen;
                    stick.AimY = aimZ / aimLen;
                }
            }

            if (!haveAim)
            {
                stick.AimX = stick.MoveX;
                stick.AimY = stick.MoveY;
            }

            float forwardSq = (forwardX * forwardX) + (forwardZ * forwardZ);
            float align = 1f;
            if (forwardSq > 0.0001f && haveAim)
            {
                float forwardLen = (float)System.Math.Sqrt(forwardSq);
                align = ((forwardX * stick.AimX) + (forwardZ * stick.AimY)) / forwardLen;
            }

            if (nearest > FireRange)
            {
                stick.FireReason = "no-target";
            }
            else if (align < FireAlign)
            {
                stick.FireReason = "align";
            }
            else if (haveDodge && dodgeTti < 0.22f)
            {
                stick.FireReason = "imminent-shot";
            }
            else
            {
                stick.FireReason = "ok";
            }

            stick.Fire = stick.FireReason == "ok";
            stick.Utility = bodyThreat;
            bool shotSooner = haveDodge && dodgeTti < 0.85f && (!inContact || dodgeTti + 0.02f < closeTtc || dodgeTti < 0.35f);
            if (shotSooner)
            {
                stick.Maneuver = "sidestep-shot";
            }
            else if (inContact)
            {
                stick.Maneuver = "contact";
            }
            else if (bodyThreat && (closeRole == RoleShooter || closeRole == RoleGuardian || closeRole == RoleEnemy || closeRole == RoleTelegraph))
            {
                stick.Maneuver = "standoff";
            }
            else if (bodyThreat)
            {
                stick.Maneuver = "sidestep";
            }
            else if (!anyBody)
            {
                stick.Maneuver = "patrol";
                stick.Prio = "patrol";
            }
            else if (haveAim && nearest > Standoff)
            {
                stick.Maneuver = "approach";
            }
            else if (moveSq > 0.06f)
            {
                stick.Maneuver = "space";
            }

            stick.Near = nearA.Length > 0 ? nearA : "none";
            if (nearB.Length > 0)
            {
                stick.Near = stick.Near + ";" + nearB;
            }

            if (nearC.Length > 0)
            {
                stick.Near = stick.Near + ";" + nearC;
            }

            stick.Reason = stick.Maneuver
                + " " + stick.Prio
                + " " + stick.FireReason
                + " tca=" + closeTtc.ToString("0.00");
            return stick;
        }

        static float SideScore(
            float sideX,
            float sideZ,
            float shipX,
            float shipZ,
            float distanceToEdge,
            Threat[] threats,
            int count,
            float shooterX,
            float shooterZ,
            float shooterDist)
        {
            float score = 0f;
            if (shooterDist < 1000000f)
            {
                score += (sideX * (shipX - shooterX)) + (sideZ * (shipZ - shooterZ));
            }

            float radialSq = (shipX * shipX) + (shipZ * shipZ);
            float absX = shipX < 0f ? -shipX : shipX;
            float absZ = shipZ < 0f ? -shipZ : shipZ;
            bool corner = distanceToEdge < (EdgePush * 1.4f)
                && radialSq > 16f
                && (absX * absX) > (radialSq * 0.25f)
                && (absZ * absZ) > (radialSq * 0.25f);
            if (distanceToEdge < EdgePush || corner)
            {
                float outward = (sideX * shipX) + (sideZ * shipZ);
                if (outward > 0f)
                {
                    score -= corner ? 9f : 4f;
                }
            }

            if (threats == null || count <= 0)
            {
                return score;
            }

            float nextX = shipX + (sideX * 4f);
            float nextZ = shipZ + (sideZ * 4f);
            int limit = count < threats.Length ? count : threats.Length;
            for (int index = 0; index < limit; index++)
            {
                Threat threat = threats[index];
                if (threat.Kind == KindShot)
                {
                    continue;
                }

                float nowX = threat.X - shipX;
                float nowZ = threat.Z - shipZ;
                float laterX = threat.X - nextX;
                float laterZ = threat.Z - nextZ;
                float now = (nowX * nowX) + (nowZ * nowZ);
                float later = (laterX * laterX) + (laterZ * laterZ);
                if (later + 0.2f < now)
                {
                    score -= 6f;
                }

                float futureX = threat.X + (threat.Vx * 0.45f);
                float futureZ = threat.Z + (threat.Vz * 0.45f);
                float nowFx = futureX - shipX;
                float nowFz = futureZ - shipZ;
                float laterFx = futureX - nextX;
                float laterFz = futureZ - nextZ;
                float nowFuture = (nowFx * nowFx) + (nowFz * nowFz);
                float laterFuture = (laterFx * laterFx) + (laterFz * laterFz);
                if (laterFuture + 0.2f < nowFuture)
                {
                    score -= 6f;
                }
            }

            return score;
        }

        public static string SelfCheck()
        {
            Threat[] scout = new Threat[1];
            scout[0].X = 0f;
            scout[0].Z = 9f;
            scout[0].Kind = KindBody;
            scout[0].Role = RoleShooter;
            scout[0].Radius = 0.5f;
            Stick standoff = Decide(0f, 0f, 0f, 1f, scout, 1, 30f);
            if (standoff.Maneuver != "standoff" || standoff.Prio != "shooter" || standoff.MoveX > -0.5f && standoff.MoveX < 0.5f)
            {
                return "standoff " + standoff.Maneuver + " " + standoff.Prio;
            }

            Threat[] inside = new Threat[2];
            inside[0].X = 0f;
            inside[0].Z = 10f;
            inside[0].Kind = KindBody;
            inside[0].Role = RoleShooter;
            inside[0].Radius = 0.5f;
            inside[1].X = 0f;
            inside[1].Z = 8f;
            inside[1].Vx = 0f;
            inside[1].Vz = -16f;
            inside[1].Kind = KindShot;
            inside[1].Radius = 0.4f;
            Stick insideShot = Decide(0f, 0f, 0f, 1f, inside, 2, 30f);
            if (insideShot.Maneuver != "sidestep-shot")
            {
                return "shot-inside-standoff " + insideShot.Maneuver;
            }

            Threat[] blend = new Threat[2];
            blend[0].X = 4.4f;
            blend[0].Z = 0f;
            blend[0].Kind = KindBody;
            blend[0].Role = RoleRock;
            blend[0].Radius = 1.2f;
            blend[1].X = 0f;
            blend[1].Z = 8f;
            blend[1].Vx = 0f;
            blend[1].Vz = -16f;
            blend[1].Kind = KindShot;
            blend[1].Radius = 0.4f;
            Stick blended = Decide(0f, 0f, 0f, 1f, blend, 2, 30f);
            if (blended.Maneuver != "sidestep-shot" || blended.MoveX >= 0f)
            {
                return "blend " + blended.Maneuver + " " + blended.MoveX.ToString("0.00");
            }

            Threat[] skin = new Threat[1];
            skin[0].X = 0f;
            skin[0].Z = 7.5f;
            skin[0].Kind = KindBody;
            skin[0].Role = RoleRock;
            skin[0].Radius = 1.6f;
            Stick surface = Decide(0f, 0f, 0f, 1f, skin, 1, 30f);
            if (surface.Maneuver != "contact" || surface.Metric != "surface")
            {
                return "surface " + surface.Maneuver + " " + surface.StandoffDist.ToString("0.00");
            }

            Threat[] large = new Threat[1];
            large[0].X = 0f;
            large[0].Z = 12f;
            large[0].Vz = -8f;
            large[0].Kind = KindLarge;
            large[0].Role = RoleGuardian;
            large[0].Radius = 3f;
            Stick early = Decide(0f, 0f, 0f, 1f, large, 1, 30f);
            if (early.Maneuver != "contact")
            {
                return "large " + early.Maneuver;
            }

            Threat[] farRock = new Threat[1];
            farRock[0].X = 0f;
            farRock[0].Z = 12f;
            farRock[0].Kind = KindBody;
            farRock[0].Role = RoleRock;
            farRock[0].Radius = 0.5f;
            Stick notEarly = Decide(0f, 0f, 0f, 1f, farRock, 1, 30f);
            if (notEarly.Maneuver == "contact")
            {
                return "small-not-early " + notEarly.Maneuver;
            }

            Threat[] shot = new Threat[1];
            shot[0].X = 0f;
            shot[0].Z = 8f;
            shot[0].Vx = 0f;
            shot[0].Vz = -16f;
            shot[0].Kind = KindShot;
            shot[0].Radius = 0.4f;
            Stick dodge = Decide(0f, 0f, 0f, 1f, shot, 1, 30f);
            if (dodge.Maneuver != "sidestep-shot")
            {
                return "sidestep-shot " + dodge.Maneuver + " " + dodge.Prio;
            }

            Threat[] fresh = new Threat[1];
            fresh[0].X = 0f;
            fresh[0].Z = 8f;
            fresh[0].Kind = KindShot;
            fresh[0].Radius = 0.4f;
            Stick firstBolt = Decide(0f, 0f, 0f, 1f, fresh, 1, 30f);
            if (firstBolt.Maneuver != "sidestep-shot")
            {
                return "single-sample " + firstBolt.Maneuver;
            }

            Threat[] brute = new Threat[1];
            brute[0].X = 0f;
            brute[0].Z = 2.1f;
            brute[0].Vz = -6f;
            brute[0].Kind = KindLarge;
            brute[0].Role = RoleEnemy;
            brute[0].Radius = 1.2f;
            Stick contact = Decide(0f, 0f, 0f, 1f, brute, 1, 30f);
            if (contact.Maneuver != "contact" || contact.Prio != "enemy")
            {
                return "contact " + contact.Maneuver + " " + contact.Prio;
            }

            Threat[] fast = new Threat[1];
            fast[0].X = 0f;
            fast[0].Z = 8f;
            fast[0].Vz = -10.5f;
            fast[0].Kind = KindBody;
            fast[0].Role = RoleShooter;
            fast[0].Radius = 0.5f;
            Stick earlyScout = Decide(0f, 0f, 0f, 1f, fast, 1, 30f);
            if (earlyScout.Maneuver != "contact" || !earlyScout.Fire || earlyScout.MoveX > -0.4f && earlyScout.MoveX < 0.4f)
            {
                return "fast-scout " + earlyScout.Maneuver + " fire=" + earlyScout.Fire.ToString() + " x=" + earlyScout.MoveX.ToString("0.00");
            }

            Threat[] rock = new Threat[1];
            rock[0].X = 0f;
            rock[0].Z = 10f;
            rock[0].Kind = KindBody;
            rock[0].Role = RoleRock;
            rock[0].Radius = 0.8f;
            Stick onlyRock = Decide(0f, 0f, 0f, 1f, rock, 1, 30f);
            if (onlyRock.Maneuver == "standoff" || onlyRock.StandoffDist >= 0f)
            {
                return "rock-standoff " + onlyRock.Maneuver + " " + onlyRock.StandoffDist.ToString("0.00");
            }

            Threat[] crowd = new Threat[2];
            crowd[0].X = 12f;
            crowd[0].Z = 0f;
            crowd[0].Kind = KindBody;
            crowd[0].Role = RoleRock;
            crowd[0].Radius = 1f;
            crowd[1].X = 0f;
            crowd[1].Z = 16f;
            crowd[1].Kind = KindLarge;
            crowd[1].Role = RoleGuardian;
            crowd[1].Radius = 2f;
            Stick bossAim = Decide(0f, 0f, 0f, 1f, crowd, 2, 30f);
            if (bossAim.Prio != "guardian" || bossAim.AimY <= bossAim.AimX)
            {
                return "boss-aim " + bossAim.Prio + " " + bossAim.AimX.ToString("0.00") + "," + bossAim.AimY.ToString("0.00");
            }

            Stick patrol = Decide(0f, 0f, 0f, 1f, null, 0, 30f);
            if (patrol.Maneuver != "patrol" || patrol.Prio != "patrol")
            {
                return "patrol " + patrol.Maneuver + " " + patrol.Prio;
            }

            Threat[] ram = new Threat[2];
            ram[0].X = 18f;
            ram[0].Z = 0f;
            ram[0].Kind = KindBody;
            ram[0].Role = RoleRock;
            ram[0].Radius = 1f;
            ram[1].X = 0f;
            ram[1].Z = 9f;
            ram[1].Kind = KindBody;
            ram[1].Role = RoleEnemy;
            ram[1].Radius = 0.6f;
            Stick rammer = Decide(0f, 0f, 0f, 1f, ram, 2, 30f);
            if (rammer.Prio != "enemy" || rammer.Maneuver != "standoff" || rammer.MoveX > -0.4f && rammer.MoveX < 0.4f)
            {
                return "rammer " + rammer.Maneuver + " " + rammer.Prio + " x=" + rammer.MoveX.ToString("0.00");
            }

            Threat[] crossing = new Threat[1];
            crossing[0].X = 6f;
            crossing[0].Z = 0f;
            crossing[0].Vx = -16f;
            crossing[0].Vz = 0f;
            crossing[0].Kind = KindShot;
            crossing[0].Radius = 0.4f;
            Stick lateral = Decide(0f, 0f, 1f, 0f, crossing, 1, 30f);
            if (lateral.Maneuver != "sidestep-shot" || lateral.MoveY > -0.4f && lateral.MoveY < 0.4f)
            {
                return "lateral-shot " + lateral.Maneuver + " y=" + lateral.MoveY.ToString("0.00");
            }

            Threat[] lead = new Threat[1];
            lead[0].X = 10f;
            lead[0].Z = 0f;
            lead[0].Vz = 12f;
            lead[0].Kind = KindBody;
            lead[0].Role = RoleEnemy;
            lead[0].Radius = 0.5f;
            Stick led = Decide(0f, 0f, 1f, 0f, lead, 1, 30f, 20f, 0f, 0f);
            if (led.AimY <= 0.15f)
            {
                return "lead " + led.AimX.ToString("0.00") + "," + led.AimY.ToString("0.00");
            }

            Stick corner = Decide(12f, 12f, 0f, 1f, null, 0, 2f);
            float outward = (corner.MoveX * 12f) + (corner.MoveY * 12f);
            if (corner.Maneuver != "patrol" || outward >= 0f)
            {
                return "corner " + corner.Maneuver + " " + outward.ToString("0.00");
            }

            Stick nearPillar = Decide(0f, 8f, 0f, 1f, null, 0, 30f);
            KeepOutPillar(ref nearPillar, 0f, 8f, true);
            if (nearPillar.Maneuver != "pillar" || nearPillar.MoveY <= 0.2f)
            {
                return "pillar " + nearPillar.Maneuver + " y=" + nearPillar.MoveY.ToString("0.00");
            }

            Stick farPillar = Decide(0f, 14f, 0f, 1f, null, 0, 30f);
            string farManeuver = farPillar.Maneuver;
            KeepOutPillar(ref farPillar, 0f, 14f, true);
            if (farPillar.Maneuver != farManeuver)
            {
                return "pillar-far " + farPillar.Maneuver;
            }

            Stick openField = Decide(0f, 8f, 0f, 1f, null, 0, 30f);
            string openManeuver = openField.Maneuver;
            KeepOutPillar(ref openField, 0f, 8f, false);
            if (openField.Maneuver != openManeuver)
            {
                return "pillar-off " + openField.Maneuver;
            }

            return string.Empty;
        }

        /// <summary>
        /// World 3 keep-out around the central reactor. Uses the observed ship
        /// position and writes only the move stick. Does not write transforms.
        /// </summary>
        public static void KeepOutPillar(ref Stick stick, float shipX, float shipZ, bool ringActive)
        {
            if (!ringActive)
            {
                return;
            }

            float radius = (float)System.Math.Sqrt((shipX * shipX) + (shipZ * shipZ));
            if (radius >= PillarKeep)
            {
                return;
            }

            float outX;
            float outZ;
            if (radius < 0.05f)
            {
                outX = 0f;
                outZ = 1f;
            }
            else
            {
                outX = shipX / radius;
                outZ = shipZ / radius;
            }

            float urgency = (PillarKeep - radius) / 3.5f;
            if (urgency > 1f)
            {
                urgency = 1f;
            }

            if (urgency < 0.25f)
            {
                urgency = 0.25f;
            }

            stick.MoveX = (stick.MoveX * (1f - urgency)) + (outX * (1.15f + urgency));
            stick.MoveY = (stick.MoveY * (1f - urgency)) + (outZ * (1.15f + urgency));
            float moveSq = (stick.MoveX * stick.MoveX) + (stick.MoveY * stick.MoveY);
            if (moveSq > 1f)
            {
                float moveLen = (float)System.Math.Sqrt(moveSq);
                stick.MoveX /= moveLen;
                stick.MoveY /= moveLen;
            }

            stick.Maneuver = "pillar";
        }
    }
}
