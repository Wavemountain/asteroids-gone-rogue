using System;
using System.Globalization;

namespace AsteroidsGoneRogue.EditorTools
{
    /// <summary>
    /// Coverage-run arguments for LongRun. Absent flags keep the previous
    /// harness defaults. Unknown flags are left alone so Unity's own args pass.
    ///
    /// -ship arrow|dart|anvil
    /// -difficulty easy|normal|hard
    /// -weapon bolt|spread|twin|pierce|rail
    /// -utility none|seeker|ricochet|seeker,ricochet
    /// -weaponSchedule off|wave|seconds:N
    /// -buyPlan buyall|&lt;ordered comma list&gt;
    /// -boonPlan first|random|&lt;ordered preference list&gt;
    /// -longRunProfile &lt;name&gt;
    /// -longRunProfileReset
    /// -menuCheck first-run,skip-tutorial,menus,pause,gameover,quit
    ///
    /// Buy tokens: catalog ids (Pierce), id:mk2, doctrine:lance|barrage|hunter,
    /// HullRepair, ShieldRefill, ExtraLife, Bank, Bay:Amber|Steel|Cyan|AmberTrail|StartShield|PickupReach,
    /// Legacy:credits|discount|shield|hull[:level].
    /// Boon tokens: fire, move, hull, credits, rail, shard, resist, shield, utility.
    /// Real economy only. These flags never grant credits.
    /// </summary>
    public static class LongRunArgs
    {
        public const int BuyCap = 96;
        public const int BoonCap = 9;
        public const int MenuCap = 8;

        public static readonly string[] CatalogIds = new string[]
        {
            "BodyUpgrade01",
            "BodyUpgrade02",
            "NoseHardpoint",
            "NoseUpgrade02",
            "NoseUpgrade03",
            "RapidFire",
            "EngineUpgrade02",
            "EngineUpgrade03",
            "Overcharger",
            "Afterburner",
            "SpreadBolt",
            "Pierce",
            "TwinGuns",
            "Seeker",
            "Ricochet",
            "ShieldCell",
            "ShieldMatrix",
            "Rail",
            "FlakFeed",
            "Storm",
            "OverchargeLance",
            "SeekerCadence",
            "TwinSeek",
        };

        public static bool ProfileNameOk(string name)
        {
            if (string.IsNullOrEmpty(name) || name.Length > 40)
            {
                return false;
            }

            for (int index = 0; index < name.Length; index++)
            {
                char ch = name[index];
                bool ok = (ch >= 'a' && ch <= 'z')
                    || (ch >= 'A' && ch <= 'Z')
                    || (ch >= '0' && ch <= '9')
                    || ch == '_'
                    || ch == '-';
                if (!ok)
                {
                    return false;
                }
            }

            return true;
        }

        public static bool ParseShip(string text, out int ship)
        {
            ship = 0;
            string key = Norm(text);
            if (key == "arrow")
            {
                ship = 0;
                return true;
            }

            if (key == "dart")
            {
                ship = 1;
                return true;
            }

            if (key == "anvil")
            {
                ship = 2;
                return true;
            }

            return false;
        }

        public static bool ParseDifficulty(string text, out int grade)
        {
            grade = 1;
            string key = Norm(text);
            if (key == "easy")
            {
                grade = 0;
                return true;
            }

            if (key == "normal")
            {
                grade = 1;
                return true;
            }

            if (key == "hard")
            {
                grade = 2;
                return true;
            }

            return false;
        }

        public static bool ParseWeapon(string text, out string weapon)
        {
            weapon = string.Empty;
            string key = Norm(text);
            if (key == "bolt" || key == "spread" || key == "twin" || key == "pierce" || key == "rail")
            {
                weapon = key;
                return true;
            }

            return false;
        }

        public static bool ParseUtility(string text, out string utility)
        {
            utility = "none";
            string key = Norm(text);
            if (key.Length == 0 || key == "none")
            {
                utility = "none";
                return true;
            }

            if (key == "seeker" || key == "ricochet" || key == "seeker,ricochet" || key == "ricochet,seeker")
            {
                utility = key;
                return true;
            }

            return false;
        }

        public static bool ParseSchedule(string text, out string kind, out int seconds)
        {
            kind = "off";
            seconds = 0;
            string key = Norm(text);
            if (key.Length == 0 || key == "off")
            {
                return true;
            }

            if (key == "wave")
            {
                kind = "wave";
                return true;
            }

            if (key.StartsWith("seconds:", StringComparison.Ordinal))
            {
                int parsed;
                if (!int.TryParse(key.Substring(8), NumberStyles.Integer, CultureInfo.InvariantCulture, out parsed) || parsed < 1 || parsed > 600)
                {
                    return false;
                }

                kind = "seconds";
                seconds = parsed;
                return true;
            }

            return false;
        }

        public static bool ParseBoonPlan(string text, out string policy, out string[] prefs, out string error)
        {
            policy = "first";
            prefs = new string[0];
            error = string.Empty;
            string key = Norm(text);
            if (key.Length == 0 || key == "first")
            {
                policy = "first";
                return true;
            }

            if (key == "random")
            {
                policy = "random";
                return true;
            }

            string[] parts = SplitComma(text);
            if (parts.Length == 0 || parts.Length > BoonCap)
            {
                error = "-boonPlan needs first, random, or 1 to 9 boon names";
                return false;
            }

            string[] cleaned = new string[parts.Length];
            for (int index = 0; index < parts.Length; index++)
            {
                string token = CanonicalBoon(parts[index]);
                if (token.Length == 0)
                {
                    error = "-boonPlan unknown boon " + parts[index];
                    return false;
                }

                cleaned[index] = token;
            }

            policy = "list";
            prefs = cleaned;
            return true;
        }

        public static bool ParseBuyPlan(string text, out string[] items, out string error)
        {
            items = new string[0];
            error = string.Empty;
            string key = Norm(text);
            if (key == "buyall" || key == "buy-all")
            {
                items = BuyAll();
                return true;
            }

            string[] parts = SplitComma(text);
            if (parts.Length == 0)
            {
                error = "-buyPlan needs buyall or a comma list";
                return false;
            }

            if (parts.Length > BuyCap)
            {
                error = "-buyPlan is longer than " + BuyCap.ToString(CultureInfo.InvariantCulture);
                return false;
            }

            string[] cleaned = new string[parts.Length];
            for (int index = 0; index < parts.Length; index++)
            {
                string token = CanonicalBuy(parts[index]);
                if (token.Length == 0)
                {
                    error = "-buyPlan unknown item " + parts[index];
                    return false;
                }

                cleaned[index] = token;
            }

            items = cleaned;
            return true;
        }

        public static bool ParseMenuCheck(string text, out string[] steps, out string error)
        {
            steps = new string[0];
            error = string.Empty;
            string[] parts = SplitComma(text);
            if (parts.Length == 0 || parts.Length > MenuCap)
            {
                error = "-menuCheck needs one or more of first-run,skip-tutorial,menus,pause,gameover,quit";
                return false;
            }

            string[] cleaned = new string[parts.Length];
            for (int index = 0; index < parts.Length; index++)
            {
                string token = CanonicalMenu(parts[index]);
                if (token.Length == 0)
                {
                    error = "-menuCheck unknown step " + parts[index];
                    return false;
                }

                cleaned[index] = token;
            }

            steps = cleaned;
            return true;
        }

        public static string CanonicalBuy(string raw)
        {
            string text = raw == null ? string.Empty : raw.Trim();
            if (text.Length == 0)
            {
                return string.Empty;
            }

            string key = Norm(text);
            if (key == "hullrepair" || key == "hull-repair")
            {
                return "HullRepair";
            }

            if (key == "shieldrefill" || key == "shield-refill")
            {
                return "ShieldRefill";
            }

            if (key == "extralife" || key == "extra-life")
            {
                return "ExtraLife";
            }

            if (key == "bank" || key == "bankcredits")
            {
                return "Bank";
            }

            if (key.StartsWith("doctrine:", StringComparison.Ordinal))
            {
                string path = key.Substring(9);
                if (path == "lance" || path == "barrage" || path == "hunter")
                {
                    return "doctrine:" + path;
                }

                return string.Empty;
            }

            if (key.StartsWith("bay:", StringComparison.Ordinal))
            {
                string bay = CanonicalBay(key.Substring(4));
                return bay.Length == 0 ? string.Empty : "Bay:" + bay;
            }

            if (key.StartsWith("legacy:", StringComparison.Ordinal))
            {
                return CanonicalLegacy(key.Substring(7));
            }

            bool mk2 = false;
            string id = text;
            if (key.EndsWith(":mk2", StringComparison.Ordinal))
            {
                mk2 = true;
                id = text.Substring(0, text.Length - 4);
            }

            string catalog = CanonicalCatalog(id);
            if (catalog.Length == 0)
            {
                return string.Empty;
            }

            return mk2 ? catalog + ":mk2" : catalog;
        }

        public static string[] BuyAll()
        {
            string[] bases = CatalogIds;
            string[] mk2 = new string[bases.Length];
            for (int index = 0; index < bases.Length; index++)
            {
                mk2[index] = bases[index] + ":mk2";
            }

            string[] extra = new string[]
            {
                "doctrine:lance",
                "doctrine:barrage",
                "doctrine:hunter",
                "HullRepair",
                "ShieldRefill",
                "ExtraLife",
                "Bank",
                "Bay:StartShield",
                "Bay:PickupReach",
                "Bay:PickupReach",
                "Bay:Amber",
                "Bay:Steel",
                "Bay:Cyan",
                "Bay:AmberTrail",
                "Legacy:credits:1",
                "Legacy:discount:1",
                "Legacy:shield:1",
                "Legacy:hull:1",
            };

            string[] all = new string[bases.Length + mk2.Length + extra.Length];
            int cursor = 0;
            for (int index = 0; index < bases.Length; index++)
            {
                all[cursor] = bases[index];
                cursor += 1;
            }

            all[cursor] = extra[0];
            cursor += 1;
            all[cursor] = extra[1];
            cursor += 1;
            all[cursor] = extra[2];
            cursor += 1;
            for (int index = 0; index < mk2.Length; index++)
            {
                all[cursor] = mk2[index];
                cursor += 1;
            }

            for (int index = 3; index < extra.Length; index++)
            {
                all[cursor] = extra[index];
                cursor += 1;
            }

            return all;
        }

        public static int BoonIdOf(string token)
        {
            string key = CanonicalBoon(token);
            if (key == "move")
            {
                return 1;
            }

            if (key == "hull")
            {
                return 2;
            }

            if (key == "credits")
            {
                return 3;
            }

            if (key == "rail")
            {
                return 4;
            }

            if (key == "shard")
            {
                return 5;
            }

            if (key == "resist")
            {
                return 6;
            }

            if (key == "shield")
            {
                return 7;
            }

            if (key == "utility")
            {
                return 8;
            }

            if (key == "fire")
            {
                return 0;
            }

            return -1;
        }

        public static string CanonicalBoon(string raw)
        {
            string key = Norm(raw);
            if (key == "fire" || key == "firerate" || key == "fire-rate")
            {
                return "fire";
            }

            if (key == "move" || key == "movespeed" || key == "move-speed")
            {
                return "move";
            }

            if (key == "hull" || key == "maxhull")
            {
                return "hull";
            }

            if (key == "credits" || key == "wavecredits")
            {
                return "credits";
            }

            if (key == "rail" || key == "railcharge")
            {
                return "rail";
            }

            if (key == "shard" || key == "extrashard")
            {
                return "shard";
            }

            if (key == "resist" || key == "lessdamage" || key == "damage")
            {
                return "resist";
            }

            if (key == "shield" || key == "waveshield")
            {
                return "shield";
            }

            if (key == "utility" || key == "utilitycooldown")
            {
                return "utility";
            }

            return string.Empty;
        }

        static string CanonicalMenu(string raw)
        {
            string key = Norm(raw);
            if (key == "first-run" || key == "firstrun" || key == "first_run")
            {
                return "first-run";
            }

            if (key == "skip-tutorial" || key == "skiptutorial" || key == "skip_tutorial")
            {
                return "skip-tutorial";
            }

            if (key == "menus" || key == "menu")
            {
                return "menus";
            }

            if (key == "pause")
            {
                return "pause";
            }

            if (key == "gameover" || key == "game-over")
            {
                return "gameover";
            }

            if (key == "quit")
            {
                return "quit";
            }

            return string.Empty;
        }

        static string CanonicalCatalog(string raw)
        {
            string key = Norm(raw);
            for (int index = 0; index < CatalogIds.Length; index++)
            {
                if (Norm(CatalogIds[index]) == key)
                {
                    return CatalogIds[index];
                }
            }

            if (key == "spread")
            {
                return "SpreadBolt";
            }

            if (key == "twin")
            {
                return "TwinGuns";
            }

            if (key == "body" || key == "bodyupgrade")
            {
                return "BodyUpgrade01";
            }

            return string.Empty;
        }

        static string CanonicalBay(string raw)
        {
            string key = Norm(raw);
            if (key == "amber" || key == "amberhull")
            {
                return "Amber";
            }

            if (key == "steel" || key == "steelhull")
            {
                return "Steel";
            }

            if (key == "cyan" || key == "cyantrail")
            {
                return "Cyan";
            }

            if (key == "ambertrail")
            {
                return "AmberTrail";
            }

            if (key == "startshield" || key == "shield")
            {
                return "StartShield";
            }

            if (key == "pickupreach" || key == "reach")
            {
                return "PickupReach";
            }

            return string.Empty;
        }

        static string CanonicalLegacy(string raw)
        {
            string key = Norm(raw);
            string perk = key;
            string level = "1";
            int split = key.LastIndexOf(':');
            if (split > 0)
            {
                perk = key.Substring(0, split);
                level = key.Substring(split + 1);
            }

            int parsed;
            if (!int.TryParse(level, NumberStyles.Integer, CultureInfo.InvariantCulture, out parsed) || parsed < 1 || parsed > 3)
            {
                return string.Empty;
            }

            if (perk == "credits" || perk == "credit" || perk == "startcredits" || perk == "0")
            {
                return "Legacy:credits:" + parsed.ToString(CultureInfo.InvariantCulture);
            }

            if (perk == "discount" || perk == "1")
            {
                return "Legacy:discount:" + parsed.ToString(CultureInfo.InvariantCulture);
            }

            if (perk == "shield" || perk == "2")
            {
                return "Legacy:shield:" + parsed.ToString(CultureInfo.InvariantCulture);
            }

            if (perk == "hull" || perk == "3")
            {
                return "Legacy:hull:" + parsed.ToString(CultureInfo.InvariantCulture);
            }

            return string.Empty;
        }

        static string[] SplitComma(string text)
        {
            if (string.IsNullOrEmpty(text))
            {
                return new string[0];
            }

            string[] raw = text.Split(new char[] { ',' }, StringSplitOptions.None);
            int count = 0;
            for (int index = 0; index < raw.Length; index++)
            {
                if (raw[index] != null && raw[index].Trim().Length > 0)
                {
                    count += 1;
                }
            }

            string[] parts = new string[count];
            int cursor = 0;
            for (int index = 0; index < raw.Length; index++)
            {
                if (raw[index] == null)
                {
                    continue;
                }

                string piece = raw[index].Trim();
                if (piece.Length == 0)
                {
                    continue;
                }

                parts[cursor] = piece;
                cursor += 1;
            }

            return parts;
        }

        static string Norm(string text)
        {
            if (string.IsNullOrEmpty(text))
            {
                return string.Empty;
            }

            return text.Trim().ToLowerInvariant();
        }
    
        public const int UnlockDartBit = 1 << 8;
        public const int UnlockAnvilBit = 1 << 9;

        /// <summary>
        /// -unlockShips dart,anvil or all. Returns the UnlockMask bits to set.
        /// </summary>
        public static bool ParseUnlockShips(string text, out int bits, out string error)
        {
            bits = 0;
            error = string.Empty;
            if (string.IsNullOrEmpty(text))
            {
                error = "-unlockShips needs dart, anvil, or all";
                return false;
            }

            string[] parts = text.Split(',');
            for (int i = 0; i < parts.Length; i++)
            {
                string part = parts[i].Trim().ToLowerInvariant();
                if (part.Length == 0)
                {
                    error = "-unlockShips has an empty ship name";
                    return false;
                }

                if (part == "all")
                {
                    bits |= UnlockDartBit | UnlockAnvilBit;
                    continue;
                }

                if (part == "dart")
                {
                    bits |= UnlockDartBit;
                    continue;
                }

                if (part == "anvil")
                {
                    bits |= UnlockAnvilBit;
                    continue;
                }

                error = "-unlockShips accepts dart, anvil, or all";
                return false;
            }

            if (bits == 0)
            {
                error = "-unlockShips needs dart, anvil, or all";
                return false;
            }

            return true;
        }

        public static bool UnlockProfileAllowed(bool isolated, string envProfile, string profileDir)
        {
            if (!isolated)
            {
                return false;
            }

            if (string.IsNullOrEmpty(envProfile) || string.IsNullOrEmpty(profileDir))
            {
                return false;
            }

            return string.Equals(envProfile, profileDir, StringComparison.Ordinal);
        }

}
}
