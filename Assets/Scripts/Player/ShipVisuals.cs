using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Named part slots that share origin (0,0,0) so FBX swaps stay aligned.
    /// </summary>
    public sealed class ShipVisuals : MonoBehaviour
    {
        public Transform BodySlot;
        public Transform NoseSlot;
        public Transform EngineSlot;
        public GameObject DefaultBody;
        public GameObject UpgradedBody;
        public GameObject DefaultNose;
        public GameObject UpgradedNose;
        public GameObject UpgradedNose02;
        public GameObject DefaultEngine;
        public GameObject UpgradedEngine;
        public GameObject UpgradedEngine02;
        public GameObject ShieldBubble;
        public GameObject HullPlates;
        public GameObject SpreadPods;
        public GameObject TwinBarrels;
        public GameObject PierceNeedle;
        public GameObject SeekerRail;
        public GameObject RicochetFacet;
        public GameObject RailHardpoint;
        public GameObject OverchargerGlow;
        public GameObject AfterburnerGlow;
        public Material PreviewGhostMaterial;

        public const float BlinkIntervalSeconds = 0.18f;

        private static readonly int DimColorId = Shader.PropertyToID("_Color");

        private float _recoilUntil;
        private float _recoilStart;
        private float _recoilKick;
        private float _recoilSeconds;
        private Vector3 _bodyRest;
        private Vector3 _noseRest;
        private Vector3 _engineRest;
        private bool _recoilRestCaptured;
        private float _blinkUntil;
        private float _nextToggle;
        private bool _blinkHidden;
        private bool _dimmed;
        private Renderer[] _blinkRenderers;
        private MaterialPropertyBlock _dimBlock;
        private readonly System.Collections.Generic.List<Renderer> _ghosted =
            new System.Collections.Generic.List<Renderer>();
        private readonly System.Collections.Generic.List<Material[]> _ghostRestore =
            new System.Collections.Generic.List<Material[]>();

        public bool IsBlinking
        {
            get { return _blinkUntil > 0f && Time.time < _blinkUntil; }
        }

        /// <summary>
        /// Visual-only kick of the ship model along -forward. Does not touch
        /// the rigidbody, collider, or hitbox.
        /// </summary>
        public void PlayRecoil(float kick, float seconds)
        {
            CaptureRecoilRest();
            _recoilKick = kick;
            _recoilSeconds = seconds > 0.02f ? seconds : 0.02f;
            _recoilStart = Time.unscaledTime;
            _recoilUntil = _recoilStart + _recoilSeconds;
        }

        public void PlayHitBlink(float duration)
        {
            StopHitBlink();
            if (duration <= 0f)
            {
                return;
            }

            _blinkRenderers = GetComponentsInChildren<Renderer>(false);
            _blinkUntil = Time.time + duration;
            _nextToggle = Time.time;
            _blinkHidden = false;
            if (EffectScale.SteadyInvulnDim(SettingsState.ReduceEffectsEnabled))
            {
                ApplyInvulnDim();
                return;
            }

            ToggleBlink();
        }

        public void StopHitBlink()
        {
            _blinkUntil = 0f;
            _nextToggle = 0f;
            _blinkHidden = false;
            ClearInvulnDim();
            SetBlinkRenderersVisible(true);
            _blinkRenderers = null;
        }

        public void ApplyLoadout(LoadoutState loadout)
        {
            ApplyLoadout(loadout, null);
        }

        public void SetPresented(bool visible)
        {
            Renderer[] shown = GetComponentsInChildren<Renderer>(true);
            for (int rendererIndex = 0; rendererIndex < shown.Length; rendererIndex++)
            {
                Renderer piece = shown[rendererIndex];
                if (piece != null)
                {
                    piece.enabled = visible;
                }
            }
        }

        public void ApplyLoadout(LoadoutState loadout, LoadoutState owned)
        {
            SetPresented(true);
            ClearGhost();
            bool bodyUpgrade = loadout != null && loadout.BodyUpgrade01;
            if (DefaultBody != null)
            {
                DefaultBody.SetActive(!bodyUpgrade);
            }

            if (UpgradedBody != null)
            {
                UpgradedBody.SetActive(bodyUpgrade);
            }

            int noseTier = 0;
            if (loadout != null && (loadout.NoseUpgrade03 || loadout.NoseUpgrade02))
            {
                noseTier = 2;
            }
            else if (loadout != null && loadout.NoseHardpoint)
            {
                noseTier = 1;
            }

            SetTier(DefaultNose, UpgradedNose, UpgradedNose02, noseTier);

            int engineTier = 0;
            if (loadout != null && (loadout.EngineUpgrade03 || loadout.EngineUpgrade02))
            {
                engineTier = 2;
            }
            else if (loadout != null && loadout.RapidFire)
            {
                engineTier = 1;
            }

            SetTier(DefaultEngine, UpgradedEngine, UpgradedEngine02, engineTier);
            int doctrineId = 0;
            bool railOwned = false;
            bool twinOwned = false;
            bool pierceOwned = false;
            bool seekerOwned = false;
            if (loadout != null)
            {
                doctrineId = (int)loadout.Doctrine;
                railOwned = loadout.Rail;
                twinOwned = loadout.TwinGuns;
                pierceOwned = loadout.Pierce;
                seekerOwned = loadout.Seeker;
            }

            SetCosmetic(HullPlates, loadout != null && loadout.BodyUpgrade02);
            SetCosmetic(SpreadPods, loadout != null && loadout.SpreadBolt);
            SetCosmetic(TwinBarrels, WeaponSockets.Shown(WeaponSockets.Twin, railOwned, twinOwned, pierceOwned, seekerOwned, doctrineId));
            SetCosmetic(PierceNeedle, WeaponSockets.Shown(WeaponSockets.Pierce, railOwned, twinOwned, pierceOwned, seekerOwned, doctrineId));
            SetCosmetic(SeekerRail, WeaponSockets.Shown(WeaponSockets.Seeker, railOwned, twinOwned, pierceOwned, seekerOwned, doctrineId));
            SetCosmetic(RicochetFacet, loadout != null && loadout.Ricochet);
            SetCosmetic(RailHardpoint, WeaponSockets.Shown(WeaponSockets.Rail, railOwned, twinOwned, pierceOwned, seekerOwned, doctrineId));
            SetCosmetic(OverchargerGlow, loadout != null && loadout.Overcharger);
            SetCosmetic(AfterburnerGlow, loadout != null && loadout.Afterburner);
            bool shieldOn = loadout != null && (loadout.ShieldCharges > 0 || loadout.ShieldMatrix);
            SetShieldVisible(shieldOn);
            if (ShieldBubble != null && loadout != null && loadout.ShieldMatrix)
            {
                ShieldBubble.transform.localScale = new Vector3(2.75f, 2.75f, 2.75f);
            }
            else if (ShieldBubble != null)
            {
                ShieldBubble.transform.localScale = new Vector3(2.4f, 2.4f, 2.4f);
            }

            if (owned != null && loadout != null)
            {
                GhostIfNew(DefaultBody, owned.BodyUpgrade01 && !loadout.BodyUpgrade01);
                GhostIfNew(UpgradedBody, loadout.BodyUpgrade01 && !owned.BodyUpgrade01);
                GhostIfNew(DefaultNose, NoseTier(owned) == 0 && noseTier != 0);
                GhostIfNew(UpgradedNose, noseTier == 1 && NoseTier(owned) != 1);
                GhostIfNew(UpgradedNose02, noseTier == 2 && NoseTier(owned) != 2);
                GhostIfNew(DefaultEngine, EngineTier(owned) == 0 && engineTier != 0);
                GhostIfNew(UpgradedEngine, engineTier == 1 && EngineTier(owned) != 1);
                GhostIfNew(UpgradedEngine02, engineTier == 2 && EngineTier(owned) != 2);
                GhostIfNew(HullPlates, loadout.BodyUpgrade02 && !owned.BodyUpgrade02);
                GhostIfNew(SpreadPods, loadout.SpreadBolt && !owned.SpreadBolt);
                GhostIfNew(TwinBarrels, loadout.TwinGuns && !owned.TwinGuns);
                GhostIfNew(PierceNeedle, loadout.Pierce && !owned.Pierce);
                GhostIfNew(SeekerRail, loadout.Seeker && !owned.Seeker);
                GhostIfNew(RicochetFacet, loadout.Ricochet && !owned.Ricochet);
                GhostIfNew(RailHardpoint, loadout.Rail && !owned.Rail);
                GhostIfNew(OverchargerGlow, loadout.Overcharger && !owned.Overcharger);
                GhostIfNew(AfterburnerGlow, loadout.Afterburner && !owned.Afterburner);
                GhostIfNew(ShieldBubble, shieldOn && owned.ShieldCharges <= 0 && !owned.ShieldMatrix);
            }
        }

        private static int NoseTier(LoadoutState loadout)
        {
            if (loadout.NoseUpgrade03 || loadout.NoseUpgrade02)
            {
                return 2;
            }

            return loadout.NoseHardpoint ? 1 : 0;
        }

        private static int EngineTier(LoadoutState loadout)
        {
            if (loadout.EngineUpgrade03 || loadout.EngineUpgrade02)
            {
                return 2;
            }

            return loadout.RapidFire ? 1 : 0;
        }

        private static void SetCosmetic(GameObject go, bool on)
        {
            if (go != null)
            {
                go.SetActive(on);
            }
        }

        private void GhostIfNew(GameObject go, bool isNew)
        {
            if (!isNew || go == null || !go.activeInHierarchy || PreviewGhostMaterial == null)
            {
                return;
            }

            Renderer[] renderers = go.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer renderer = renderers[i];
                if (renderer == null)
                {
                    continue;
                }

                _ghosted.Add(renderer);
                _ghostRestore.Add(renderer.sharedMaterials);
                Material[] ghosted = new Material[renderer.sharedMaterials.Length];
                for (int m = 0; m < ghosted.Length; m++)
                {
                    ghosted[m] = PreviewGhostMaterial;
                }

                renderer.sharedMaterials = ghosted;
            }
        }

        private void ClearGhost()
        {
            for (int i = 0; i < _ghosted.Count; i++)
            {
                if (_ghosted[i] != null)
                {
                    _ghosted[i].sharedMaterials = _ghostRestore[i];
                }
            }

            _ghosted.Clear();
            _ghostRestore.Clear();
        }

        private static void SetTier(GameObject tier0, GameObject tier1, GameObject tier2, int tier)
        {
            if (tier0 != null)
            {
                tier0.SetActive(tier == 0);
            }

            if (tier1 != null)
            {
                tier1.SetActive(tier == 1);
            }

            if (tier2 != null)
            {
                tier2.SetActive(tier == 2);
            }
        }

        public void SetShieldVisible(bool visible)
        {
            if (ShieldBubble != null)
            {
                ShieldBubble.SetActive(visible);
            }
        }

        private void Update()
        {
            TickRecoil();
            if (_blinkUntil <= 0f)
            {
                return;
            }

            if (Time.time >= _blinkUntil)
            {
                StopHitBlink();
                return;
            }

            if (EffectScale.SteadyInvulnDim(SettingsState.ReduceEffectsEnabled))
            {
                if (_blinkHidden)
                {
                    _blinkHidden = false;
                    SetBlinkRenderersVisible(true);
                }

                if (!_dimmed)
                {
                    ApplyInvulnDim();
                }

                return;
            }

            if (_dimmed)
            {
                ClearInvulnDim();
            }

            if (Time.time >= _nextToggle)
            {
                ToggleBlink();
            }
        }

        private void ApplyInvulnDim()
        {
            if (_blinkRenderers == null)
            {
                return;
            }

            if (_dimBlock == null)
            {
                _dimBlock = new MaterialPropertyBlock();
            }

            float dim = EffectScale.InvulnDim;
            Color tint = new Color(dim, dim, dim, 1f);
            for (int rendererIndex = 0; rendererIndex < _blinkRenderers.Length; rendererIndex++)
            {
                Renderer renderer = _blinkRenderers[rendererIndex];
                if (renderer == null)
                {
                    continue;
                }

                string parentName = string.Empty;
                if (renderer.transform.parent != null)
                {
                    parentName = renderer.transform.parent.name;
                }

                if (!ChargeGlowCompose.ShouldDim(renderer.gameObject.name, parentName))
                {
                    continue;
                }

                renderer.enabled = true;
                _dimBlock.Clear();
                _dimBlock.SetColor(DimColorId, tint);
                renderer.SetPropertyBlock(_dimBlock);
            }

            _dimmed = true;
        }

        private void ClearInvulnDim()
        {
            if (!_dimmed || _blinkRenderers == null)
            {
                _dimmed = false;
                return;
            }

            for (int rendererIndex = 0; rendererIndex < _blinkRenderers.Length; rendererIndex++)
            {
                Renderer renderer = _blinkRenderers[rendererIndex];
                if (renderer == null)
                {
                    continue;
                }

                string parentName = string.Empty;
                if (renderer.transform.parent != null)
                {
                    parentName = renderer.transform.parent.name;
                }

                if (!ChargeGlowCompose.ShouldDim(renderer.gameObject.name, parentName))
                {
                    continue;
                }

                renderer.SetPropertyBlock(null);
            }

            _dimmed = false;
        }

        private void ToggleBlink()
        {
            _blinkHidden = !_blinkHidden;
            SetBlinkRenderersVisible(!_blinkHidden);
            _nextToggle = Time.time + BlinkIntervalSeconds;
        }

        private void SetBlinkRenderersVisible(bool visible)
        {
            if (_blinkRenderers == null)
            {
                return;
            }

            for (int i = 0; i < _blinkRenderers.Length; i++)
            {
                if (_blinkRenderers[i] != null)
                {
                    _blinkRenderers[i].enabled = visible;
                }
            }
        }

        private void CaptureRecoilRest()
        {
            if (_recoilRestCaptured)
            {
                return;
            }

            if (BodySlot != null)
            {
                _bodyRest = BodySlot.localPosition;
            }

            if (NoseSlot != null)
            {
                _noseRest = NoseSlot.localPosition;
            }

            if (EngineSlot != null)
            {
                _engineRest = EngineSlot.localPosition;
            }

            _recoilRestCaptured = true;
        }

        private void TickRecoil()
        {
            if (_recoilUntil <= 0f)
            {
                return;
            }

            float elapsed = Time.unscaledTime - _recoilStart;
            float offset = FeelScale.RecoilOffset(
                _recoilKick,
                _recoilSeconds,
                elapsed,
                SettingsState.ShakeIntensityScale,
                SettingsState.ReduceEffectsEnabled);
            ApplyRecoil(offset);
            if (elapsed >= _recoilSeconds)
            {
                ApplyRecoil(0f);
                _recoilUntil = 0f;
            }
        }

        private void ApplyRecoil(float metres)
        {
            Vector3 kick = new Vector3(0f, 0f, -metres);
            if (BodySlot != null)
            {
                BodySlot.localPosition = _bodyRest + kick;
            }

            if (NoseSlot != null)
            {
                NoseSlot.localPosition = _noseRest + kick;
            }

            if (EngineSlot != null)
            {
                EngineSlot.localPosition = _engineRest + kick;
            }
        }

        private void OnDisable()
        {
            ApplyRecoil(0f);
            _recoilUntil = 0f;
            StopHitBlink();
        }
    }
}
