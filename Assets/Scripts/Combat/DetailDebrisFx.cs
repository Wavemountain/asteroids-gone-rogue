using System.Collections.Generic;
using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Visual-only authored debris for WorldGuardian death, phase shed, and
    /// player wrecks. No colliders, no damage, no rigidbodies.
    /// Missing models return false so callers keep the previous VFX.
    ///
    /// FBX root convention: Ship_Hero / Ship_Dart / Ship_Anvil, the three
    /// Ship_*_Wreck files, Boss_WorldGuardian, Boss_WorldGuardian_Debris,
    /// Boss_WorldGuardian_Shed, and the cover rocks all import with the FBX
    /// root rotated -90 degrees around X. ArtImport.TryInstantiate keeps that
    /// root rotation, so a live model sits under its parent with
    /// localRotation -90 X. Wreck packs must keep that imported root rotation
    /// (ship.rotation * prefab root). Shed packs parented under the live
    /// Boss_WorldGuardian visual must use localRotation identity, because the
    /// visual already carries the -90 X conversion.
    /// </summary>
    public sealed class DetailDebrisFx : MonoBehaviour
    {
        private static DetailDebrisFx _live;
        private readonly List<Flyer> _flyers = new List<Flyer>();

        public static bool TrySpawnGuardianDeath(Transform boss, int phase)
        {
            try
            {
                return Ensure().SpawnGuardianDeath(boss, phase);
            }
            catch (System.Exception)
            {
                return false;
            }
        }

        public static bool TrySpawnGuardianShed(Transform boss, int enteringPhase)
        {
            try
            {
                return Ensure().SpawnGuardianShed(boss, enteringPhase);
            }
            catch (System.Exception)
            {
                return false;
            }
        }

        public static bool TrySpawnShipWreck(Transform ship)
        {
            try
            {
                return Ensure().SpawnShipWreck(ship);
            }
            catch (System.Exception)
            {
                return false;
            }
        }

        public static void Clear()
        {
            if (_live == null)
            {
                return;
            }

            _live.RetireAll();
        }

        public static int LivePieces()
        {
            if (_live == null)
            {
                return 0;
            }

            return _live.LiveCount();
        }

        private static DetailDebrisFx Ensure()
        {
            if (_live != null)
            {
                return _live;
            }

            GameObject root = new GameObject("DebrisFx");
            _live = root.AddComponent<DetailDebrisFx>();
            return _live;
        }

        private void Awake()
        {
            _live = this;
        }

        private void LateUpdate()
        {
            float now = Time.time;
            int index = 0;
            while (index < _flyers.Count)
            {
                Flyer flyer = _flyers[index];
                if (flyer == null || flyer.Root == null)
                {
                    _flyers.RemoveAt(index);
                    continue;
                }

                float life = flyer.Life;
                if (life < 0.02f)
                {
                    life = 0.02f;
                }

                float age = now - flyer.Born;
                float u = age / life;
                if (u >= 1f)
                {
                    Object.Destroy(flyer.Root);
                    _flyers.RemoveAt(index);
                    continue;
                }

                if (u < 0f)
                {
                    u = 0f;
                }

                flyer.Root.transform.position = flyer.Origin + (flyer.Drift * (flyer.Speed * age));
                Vector3 spin = flyer.Spin * Time.deltaTime;
                flyer.Root.transform.Rotate(spin.x, spin.y, spin.z, Space.Self);
                float fade = 1f - u;
                float scale = flyer.StartScale * (1f - (0.35f * u));
                flyer.Root.transform.localScale = flyer.BaseScale * scale;
                ApplyFade(flyer, fade);
                index++;
            }
        }

        private bool SpawnGuardianDeath(Transform boss, int phase)
        {
            if (boss == null)
            {
                return false;
            }

            GameObject prefab = ArtImport.LoadPrefab(DetailDebrisRules.DebrisAsset);
            if (prefab == null)
            {
                return false;
            }

            Transform visual = FindNamed(boss, WorldGuardianMesh.Root);
            if (visual == null)
            {
                visual = boss;
            }

            // Death debris: host.rotation = visual.rotation already includes
            // the live model's -90 X root. Reparenting each WG_Debris piece
            // with worldPositionStays=false keeps the piece localRotation
            // authored under that same FBX root, and host.localScale =
            // visual.lossyScale matches the live boss mesh scale (boss
            // VisualScale times the fitted visual child).
            GameObject pack = Object.Instantiate(prefab);
            if (pack == null)
            {
                return false;
            }

            pack.name = DetailDebrisRules.DebrisAsset;
            ArtImport.SanitizeImportedVisual(pack);
            StripPhysics(pack);

            int clamped = DetailDebrisRules.ClampPhase(phase);
            int want = DetailDebrisRules.VisibleCount(DetailDebrisRules.DebrisPerPhase, SettingsState.ReduceEffectsEnabled);
            int spawned = 0;
            int index = 0;
            while (index < DetailDebrisRules.DebrisPerPhase && spawned < want && LiveCount() < VfxBudget.DebrisCap)
            {
                string pieceName = DetailDebrisRules.DebrisPieceName(clamped, index);
                Transform piece = FindNamed(pack.transform, pieceName);
                index++;
                if (piece == null)
                {
                    continue;
                }

                GameObject host = new GameObject(DetailDebrisRules.DebrisHostName(clamped, index - 1));
                host.layer = 0;
                host.transform.SetPositionAndRotation(boss.position, visual.rotation);
                host.transform.localScale = visual.lossyScale;
                piece.SetParent(host.transform, false);
                piece.localPosition = Vector3.zero;
                PinLayer(host);
                StripPhysics(host);
                PaintGuardian(host, clamped);
                Vector3 outward = Outward(spawned, host.transform.position, boss.position);
                Launch(host, outward, 7.2f, LookPolish.ExplosionChunkLife(VfxBudget.Large));
                spawned++;
            }

            Object.Destroy(pack);
            return spawned > 0;
        }

        private bool SpawnGuardianShed(Transform boss, int enteringPhase)
        {
            if (boss == null)
            {
                return false;
            }

            int count = DetailDebrisRules.ShedCount(enteringPhase);
            if (count < 1)
            {
                return false;
            }

            GameObject prefab = ArtImport.LoadPrefab(DetailDebrisRules.ShedAsset);
            if (prefab == null)
            {
                return false;
            }

            Transform visual = FindNamed(boss, WorldGuardianMesh.Root);
            if (visual == null)
            {
                visual = boss;
            }

            GameObject pack;
            if (!ArtImport.TryInstantiate(DetailDebrisRules.ShedAsset, visual, null, null, out pack) || pack == null)
            {
                return false;
            }

            pack.name = DetailDebrisRules.ShedAsset;
            // visual already has the imported -90 X root. Keep the shed pack
            // in that space: localPosition zero, localRotation identity,
            // localScale one so the visual's fitted scale still applies.
            pack.transform.localPosition = Vector3.zero;
            pack.transform.localRotation = Quaternion.identity;
            pack.transform.localScale = Vector3.one;
            StripPhysics(pack);
            PaintGuardian(pack, enteringPhase - 1);

            int want = DetailDebrisRules.VisibleCount(count, SettingsState.ReduceEffectsEnabled);
            int spawned = 0;
            int index = 0;
            while (index < count && spawned < want && LiveCount() < VfxBudget.DebrisCap)
            {
                string pieceName = DetailDebrisRules.ShedPieceName(enteringPhase, index);
                Transform piece = FindNamed(pack.transform, pieceName);
                index++;
                if (piece == null)
                {
                    continue;
                }

                GameObject host = new GameObject(DetailDebrisRules.ShedHostName(enteringPhase, index - 1));
                host.layer = 0;
                // Detach after the pack is aligned, so the host keeps the
                // piece world rotation and lossy scale from the live boss.
                host.transform.SetPositionAndRotation(piece.position, piece.rotation);
                host.transform.localScale = piece.lossyScale;
                piece.SetParent(host.transform, true);
                PinLayer(host);
                StripPhysics(host);
                Vector3 outward = Outward(spawned, host.transform.position, boss.position);
                Launch(host, outward, 4.4f, LookPolish.ExplosionChunkLife(VfxBudget.Mid));
                spawned++;
            }

            Object.Destroy(pack);
            return spawned > 0;
        }

        private bool SpawnShipWreck(Transform ship)
        {
            if (ship == null)
            {
                return false;
            }

            string visualName = ShipCatalog.VisualName;
            if (string.IsNullOrEmpty(visualName))
            {
                visualName = ShipCatalog.HeroFile;
            }

            string asset = DetailDebrisRules.WreckAsset(visualName);
            GameObject prefab = ArtImport.LoadPrefab(asset);
            if (prefab == null)
            {
                return false;
            }

            GameObject pack = Object.Instantiate(prefab);
            if (pack == null)
            {
                return false;
            }

            pack.name = asset;
            // Live ship models keep the imported -90 X root under Slots.
            // Compose that root onto the ship pose so wreck offsets land on
            // the live parts instead of standing 90 degrees off.
            Quaternion importedRoot = pack.transform.localRotation;
            pack.transform.SetPositionAndRotation(ship.position, ship.rotation * importedRoot);
            pack.transform.localScale = Vector3.one;
            ArtImport.SanitizeImportedVisual(pack);
            StripPhysics(pack);
            ContentFactory.FitImportedVisual(pack, WeaponSockets.HeroSpanMeters);
            PaintShip(pack);

            int want = DetailDebrisRules.VisibleCount(DetailDebrisRules.WreckPieceCount, SettingsState.ReduceEffectsEnabled);
            int spawned = 0;
            int index = 0;
            while (index < DetailDebrisRules.WreckPieceCount && spawned < want && LiveCount() < VfxBudget.DebrisCap)
            {
                string pieceName = DetailDebrisRules.WreckPieceName(visualName, index);
                Transform piece = FindNamed(pack.transform, pieceName);
                index++;
                if (piece == null)
                {
                    continue;
                }

                GameObject host = new GameObject(DetailDebrisRules.WreckHostName(visualName, index - 1));
                host.layer = 0;
                host.transform.SetPositionAndRotation(piece.position, piece.rotation);
                host.transform.localScale = piece.lossyScale;
                piece.SetParent(host.transform, true);
                PinLayer(host);
                StripPhysics(host);
                Vector3 outward = Outward(spawned, host.transform.position, ship.position);
                Launch(host, outward, 6.4f, LookPolish.ExplosionChunkLife(VfxBudget.Large));
                spawned++;
            }

            Object.Destroy(pack);
            if (spawned < 1)
            {
                return false;
            }

            return true;
        }

        private void Launch(GameObject host, Vector3 drift, float speed, float life)
        {
            if (host == null)
            {
                return;
            }

            CloneFadeMaterials(host);
            Flyer flyer = new Flyer();
            flyer.Root = host;
            flyer.Origin = host.transform.position;
            flyer.Drift = drift;
            flyer.Speed = speed;
            flyer.Life = life < 0.02f ? 0.02f : life;
            flyer.Born = Time.time;
            flyer.StartScale = 1f;
            flyer.BaseScale = host.transform.localScale;
            flyer.Spin = new Vector3(40f + (drift.x * 30f), 70f, 25f + (drift.z * 20f));
            flyer.Materials = host.GetComponentsInChildren<Renderer>(true);
            flyer.BaseColors = CaptureColors(flyer.Materials);
            _flyers.Add(flyer);
        }

        private int LiveCount()
        {
            return _flyers.Count;
        }

        private void RetireAll()
        {
            int index = 0;
            while (index < _flyers.Count)
            {
                Flyer flyer = _flyers[index];
                if (flyer != null && flyer.Root != null)
                {
                    Object.Destroy(flyer.Root);
                }

                index++;
            }

            _flyers.Clear();
        }

        private static Vector3 Outward(int index, Vector3 piece, Vector3 origin)
        {
            Vector3 delta = piece - origin;
            delta.y = 0.15f;
            if (delta.sqrMagnitude < 0.0001f)
            {
                float angle = index * 2.399963f;
                delta = new Vector3(Mathf.Cos(angle), 0.15f, Mathf.Sin(angle));
            }

            return delta.normalized;
        }

        private static void PaintGuardian(GameObject root, int phase)
        {
            ContentFactory factory = Object.FindAnyObjectByType<ContentFactory>();
            if (factory != null)
            {
                factory.PaintGuardianDebris(root, phase);
            }
        }

        private static void PaintShip(GameObject root)
        {
            ContentFactory factory = Object.FindAnyObjectByType<ContentFactory>();
            if (factory != null)
            {
                factory.PaintShipDebris(root);
            }
        }

        private static void PinLayer(GameObject root)
        {
            if (root == null)
            {
                return;
            }

            Transform[] nodes = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < nodes.Length; i++)
            {
                if (nodes[i] != null)
                {
                    nodes[i].gameObject.layer = 0;
                }
            }
        }

        private static void StripPhysics(GameObject root)
        {
            if (root == null)
            {
                return;
            }

            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null)
                {
                    colliders[i].enabled = false;
                    Object.Destroy(colliders[i]);
                }
            }

            Rigidbody[] bodies = root.GetComponentsInChildren<Rigidbody>(true);
            for (int i = 0; i < bodies.Length; i++)
            {
                if (bodies[i] != null)
                {
                    Object.Destroy(bodies[i]);
                }
            }
        }

        private static Transform FindNamed(Transform root, string wanted)
        {
            if (root == null || string.IsNullOrEmpty(wanted))
            {
                return null;
            }

            if (root.name == wanted)
            {
                return root;
            }

            for (int childIndex = 0; childIndex < root.childCount; childIndex++)
            {
                Transform found = FindNamed(root.GetChild(childIndex), wanted);
                if (found != null)
                {
                    return found;
                }
            }

            return null;
        }

        private static void CloneFadeMaterials(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer renderer = renderers[i];
                if (renderer == null)
                {
                    continue;
                }

                Material[] shared = renderer.sharedMaterials;
                if (shared == null || shared.Length == 0)
                {
                    if (renderer.sharedMaterial != null)
                    {
                        renderer.sharedMaterial = new Material(renderer.sharedMaterial);
                    }

                    continue;
                }

                Material[] cloned = new Material[shared.Length];
                for (int m = 0; m < shared.Length; m++)
                {
                    cloned[m] = shared[m] != null ? new Material(shared[m]) : null;
                }

                renderer.sharedMaterials = cloned;
            }
        }

        private static Color[] CaptureColors(Renderer[] renderers)
        {
            if (renderers == null)
            {
                return new Color[0];
            }

            int count = 0;
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null && renderers[i].sharedMaterials != null)
                {
                    count += renderers[i].sharedMaterials.Length;
                }
            }

            Color[] colors = new Color[count];
            int write = 0;
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] == null || renderers[i].sharedMaterials == null)
                {
                    continue;
                }

                Material[] mats = renderers[i].sharedMaterials;
                for (int m = 0; m < mats.Length; m++)
                {
                    colors[write] = mats[m] != null ? mats[m].color : Color.white;
                    write++;
                }
            }

            return colors;
        }

        private static void ApplyFade(Flyer flyer, float fade)
        {
            if (flyer == null || flyer.Materials == null)
            {
                return;
            }

            float shown = fade;
            if (shown < 0f)
            {
                shown = 0f;
            }

            int cursor = 0;
            for (int i = 0; i < flyer.Materials.Length; i++)
            {
                Renderer renderer = flyer.Materials[i];
                if (renderer == null || renderer.sharedMaterials == null)
                {
                    continue;
                }

                Material[] mats = renderer.sharedMaterials;
                for (int m = 0; m < mats.Length; m++)
                {
                    Material material = mats[m];
                    if (material == null)
                    {
                        cursor++;
                        continue;
                    }

                    Color baseColor = Color.white;
                    if (flyer.BaseColors != null && cursor < flyer.BaseColors.Length)
                    {
                        baseColor = flyer.BaseColors[cursor];
                    }

                    Color faded = new Color(baseColor.r * shown, baseColor.g * shown, baseColor.b * shown, shown);
                    material.color = faded;
                    if (material.HasProperty("_EmissionColor"))
                    {
                        material.SetColor("_EmissionColor", faded);
                    }

                    cursor++;
                }
            }
        }

        private sealed class Flyer
        {
            public GameObject Root;
            public Vector3 Origin;
            public Vector3 Drift;
            public Vector3 Spin;
            public Vector3 BaseScale;
            public float Speed;
            public float Life;
            public float Born;
            public float StartScale;
            public Renderer[] Materials;
            public Color[] BaseColors;
        }
    }
}
