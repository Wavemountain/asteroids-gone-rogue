using UnityEngine;

namespace AsteroidsGoneRogue
{
    public sealed partial class AudioCues
    {
        private const int LayerVoices = 24;
        private AudioSource[] _layer;
        private float[] _layerUntil;
        private float[] _layerBorn;
        private int[] _layerCat;
        private AudioClip _click;
        private AudioClip _zap1;
        private AudioClip _zap2;
        private AudioClip _laserSmall3;
        private AudioClip _laserSmall4;
        private AudioClip _phaserDown;
        private AudioClip _lowBoom;
        private AudioClip _spaceTrash;
        private AudioClip _forceField;
        private AudioClip _lowDown;
        private float _shotCoolUntil;
        private int _shotSalvos;
        private int _boltPick;
        private int _spreadPick;
        private int _killSPick;
        private float _hitCoolUntil;
        private float _armorCoolUntil;
        private float _killSCool;
        private float _killMCool;
        private float _killLCool;
        private float _ricoCool;
        private float _shieldCool;
        private int _activeWeaponVoices;
        private float _salvoWindowStart;
        private int _salvosInWindow;

        private void EnsureFeelAudio()
        {
            if (_layer != null)
            {
                return;
            }

            _layer = new AudioSource[LayerVoices];
            _layerUntil = new float[LayerVoices];
            _layerBorn = new float[LayerVoices];
            _layerCat = new int[LayerVoices];
            for (int i = 0; i < LayerVoices; i++)
            {
                _layer[i] = CreateSource("FeelLayer" + i, false);
                if (_layer[i] != null)
                {
                    _layer[i].spatialBlend = 0f;
                    _layer[i].playOnAwake = false;
                }
            }

            _click = Resources.Load<AudioClip>("Audio/Sfx/click_002");
            _zap1 = Resources.Load<AudioClip>("Audio/Sfx/zap1");
            _zap2 = Resources.Load<AudioClip>("Audio/Sfx/zap2");
            _laserSmall3 = Resources.Load<AudioClip>("Audio/Sfx/laserSmall_003");
            _laserSmall4 = Resources.Load<AudioClip>("Audio/Sfx/laserSmall_004");
            _phaserDown = Resources.Load<AudioClip>("Audio/Sfx/phaserDown3");
            _lowBoom = Resources.Load<AudioClip>("Audio/Sfx/lowFrequency_explosion_001");
            _spaceTrash = Resources.Load<AudioClip>("Audio/Sfx/spaceTrash1");
            _forceField = Resources.Load<AudioClip>("Audio/Sfx/forceField_001");
            _lowDown = Resources.Load<AudioClip>("Audio/Sfx/lowDown");
            if (_zap1 == null)
            {
                _zap1 = _click;
            }

            if (_zap2 == null)
            {
                _zap2 = _click;
            }
        }

        private void TickFeelLayers()
        {
            if (_layer == null)
            {
                return;
            }

            float now = Time.unscaledTime;
            _activeWeaponVoices = 0;
            for (int i = 0; i < LayerVoices; i++)
            {
                if (_layer[i] == null)
                {
                    continue;
                }

                if (_layerUntil[i] > 0f && now >= _layerUntil[i])
                {
                    if (_layer[i].isPlaying)
                    {
                        _layer[i].Stop();
                    }

                    _layerUntil[i] = 0f;
                }
                else if (_layerUntil[i] > now && _layerUntil[i] - now < 0.02f)
                {
                    _layer[i].volume = Mathf.MoveTowards(_layer[i].volume, 0f, _layer[i].volume);
                }

                if (_layerCat[i] == VoiceRoster.CatWeapon && _layerUntil[i] > now)
                {
                    _activeWeaponVoices++;
                }
            }
        }

        private void PlayLayeredShot(FireMode mode, bool lance)
        {
            EnsureFeelAudio();
            float now = Time.unscaledTime;
            float cool = ShotCooldown(mode, lance);
            if (now < _shotCoolUntil)
            {
                return;
            }

            _shotCoolUntil = now + cool;
            if (now - _salvoWindowStart > 1f)
            {
                _salvoWindowStart = now;
                _salvosInWindow = 0;
            }

            _salvosInWindow++;
            bool dropTail = _activeWeaponVoices >= 7 || _salvosInWindow > 8;
            bool dropBody = _activeWeaponVoices >= 10;
            float density = dropBody ? 0.80f : 1f;
            float jitter = ShotJitter(mode, lance);
            float j = Random.Range(-jitter, jitter);
            float shipPitch = ShipPitchMul();
            float shipGain = ShipShotScale[ShipAudioId()] * density;

            AudioClip transient;
            AudioClip body;
            AudioClip tail;
            float tPitch;
            float bPitch;
            float sPitch;
            float tVol;
            float bVol;
            float sVol;
            float tMax;
            float bMax;
            float sMax;
            float tDelay;
            float sDelay;
            ShotLayers(
                mode,
                lance,
                out transient,
                out body,
                out tail,
                out tPitch,
                out bPitch,
                out sPitch,
                out tVol,
                out bVol,
                out sVol,
                out tMax,
                out bMax,
                out sMax,
                out tDelay,
                out sDelay);

            PlayLayer(transient, tPitch * shipPitch * (1f + j), tVol * shipGain, tDelay, tMax, VoiceRoster.CatWeapon);
            if (!dropBody)
            {
                PlayLayer(body, bPitch * shipPitch * (1f + j), bVol * shipGain, 0f, bMax, VoiceRoster.CatWeapon);
            }

            if (!dropTail)
            {
                PlayLayer(tail, sPitch * shipPitch * (1f + j), sVol * shipGain, sDelay, sMax, VoiceRoster.CatWeapon);
            }
        }

        public void PlayRicochetBounce(int bounce)
        {
            EnsureFeelAudio();
            float now = Time.unscaledTime;
            if (now < _ricoCool)
            {
                return;
            }

            _ricoCool = now + 0.06f;
            float pitch = bounce >= 2 ? 1.25f : 1.20f;
            pitch *= 1f + Random.Range(-0.04f, 0.04f);
            PlayLayer(_shootRicochet != null ? _shootRicochet : _click, pitch, 0.14f, 0f, 0.10f, VoiceRoster.CatWeapon);
        }

        public void PlayHitLayered(EnemyKind kind, bool asteroid)
        {
            EnsureFeelAudio();
            float now = Time.unscaledTime;
            if (now < _hitCoolUntil)
            {
                return;
            }

            _hitCoolUntil = now + 0.05f;
            if (asteroid)
            {
                PlayLayer(_asteroidSplit, 1.30f, 0.10f, 0f, 0.07f, VoiceRoster.CatHit);
                return;
            }

            float j = Random.Range(-0.04f, 0.04f);
            AudioClip clip = _hitLight != null ? _hitLight : _hit;
            if (_hits != null && _hits.Length > 1 && _hits[1] != null)
            {
                clip = (_boltPick++ & 1) == 0 ? _hits[1] : (_hits.Length > 2 ? _hits[2] : _hits[1]);
            }

            PlayLayer(clip, 1.10f * (1f + j), 0.13f, 0f, 0.06f, VoiceRoster.CatHit);
        }

        public void PlayKillLayered(int tier)
        {
            EnsureFeelAudio();
            float now = Time.unscaledTime;
            if (tier <= 0)
            {
                if (now < _killSCool)
                {
                    return;
                }

                _killSCool = now + 0.06f;
                AudioClip death = _swarmDeaths != null && _swarmDeaths.Length > 0
                    ? _swarmDeaths[_killSPick++ % _swarmDeaths.Length]
                    : _enemyDeathLight;
                float j = Random.Range(-0.05f, 0.05f);
                PlayLayer(death, 1.05f * (1f + j), 0.28f, 0f, 0.18f, VoiceRoster.CatDeath);
                PlayLayer(_click, 0.85f * (1f + j), 0.08f, 0f, 0.03f, VoiceRoster.CatDeath);
                return;
            }

            if (tier == 1)
            {
                if (now < _killMCool)
                {
                    return;
                }

                _killMCool = now + 0.08f;
                float j = Random.Range(-0.04f, 0.04f);
                PlayLayer(_hitPunch, 1.00f * (1f + j), 0.12f, 0f, 0.04f, VoiceRoster.CatDeath);
                PlayLayer(_enemyDeathLight != null ? _enemyDeathLight : _enemyDeath, 1.05f * (1f + j), 0.32f, 0f, 0.32f, VoiceRoster.CatDeath);
                return;
            }

            if (now < _killLCool)
            {
                return;
            }

            _killLCool = now + 0.12f;
            float jl = Random.Range(-0.03f, 0.03f);
            PlayLayer(_hitPunch, 0.85f * (1f + jl), 0.16f, 0f, 0.05f, VoiceRoster.CatDeath);
            PlayLayer(_enemyDeath, 0.95f * (1f + jl), 0.40f, 0f, 0.50f, VoiceRoster.CatDeath);
            PlayLayer(_lowBoom != null ? _lowBoom : _railThump, 1.00f * (1f + jl), 0.20f, 0f, 0.55f, VoiceRoster.CatDeath);
        }

        public void PlayAsteroidSplitLayered()
        {
            EnsureFeelAudio();
            float j = Random.Range(-0.05f, 0.05f);
            PlayLayer(_asteroidSplit, 1.10f * (1f + j), 0.25f, 0f, 0.28f, VoiceRoster.CatDeath);
        }

        public void PlayDamageSource(DamageCause cause, bool shieldOnly, bool shieldBroke, bool hullHit)
        {
            EnsureFeelAudio();
            PlayCauseClip(cause);
            if (shieldBroke)
            {
                PlayLayer(_shieldBreak, 1.00f, 0.50f, 0.04f, 0.32f, VoiceRoster.CatTell);
                if (hullHit)
                {
                    PlayLayer(_hit, 0.80f, 0.42f, 0f, 0.20f, VoiceRoster.CatPlayer);
                    PlayLayer(_lowDown, 1.00f, 0.18f, 0f, 0.18f, VoiceRoster.CatPlayer);
                }

                DuckMusic(0.20f, 0.63f);
                return;
            }

            if (shieldOnly)
            {
                float now = Time.unscaledTime;
                if (now >= _shieldCool)
                {
                    _shieldCool = now + 0.08f;
                    PlayLayer(_shieldHit, 1.00f, 0.30f, 0f, 0.16f, VoiceRoster.CatPlayer);
                }

                DuckMusic(0.10f, 0.84f);
                return;
            }

            PlayLayer(_hit, 0.80f, 0.42f, 0f, 0.20f, VoiceRoster.CatPlayer);
            PlayLayer(_lowDown, 1.00f, 0.18f, 0f, 0.18f, VoiceRoster.CatPlayer);
            DuckMusic(0.20f, 0.63f);
        }

        public void PlayLowHealthPulse()
        {
            EnsureFeelAudio();
            PlayLayer(_lowDown, 0.85f, 0.28f, 0f, 0.14f, VoiceRoster.CatTell);
            PlayLayer(_lowDown, 0.80f, 0.20f, 0.18f, 0.14f, VoiceRoster.CatTell);
        }

        private void PlayCauseClip(DamageCause cause)
        {
            if (cause == DamageCause.EnemyBolt)
            {
                PlayLayer(_shootSpread != null ? _spreadShots != null && _spreadShots.Length > 2 ? _spreadShots[2] : _shootSpread : _shoot, 0.85f, 0.42f, 0f, 0.13f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.BossBolt)
            {
                PlayLayer(_railShot, 0.65f, 0.48f, 0f, 0.30f, VoiceRoster.CatTell);
                PlayLayer(_hit, 0.70f, 0.20f, 0f, 0.18f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.EnemyContact)
            {
                PlayLayer(_hitPunch, 0.75f, 0.48f, 0f, 0.18f, VoiceRoster.CatTell);
                PlayLayer(_hitPunch, 0.90f, 0.25f, 0.09f, 0.18f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.AsteroidCollision)
            {
                PlayLayer(_asteroidSplit, 0.80f, 0.45f, 0f, 0.26f, VoiceRoster.CatTell);
                PlayLayer(_spaceTrash, 1.00f, 0.18f, 0f, 0.18f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.FuelCell)
            {
                PlayLayer(_bruteDeathLayer, 1.00f, 0.48f, 0f, 0.42f, VoiceRoster.CatTell);
                PlayLayer(_enemyDeath, 1.15f, 0.20f, 0f, 0.22f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.PlasmaVent)
            {
                PlayLayer(_deathWhoosh, 0.75f, 0.40f, 0f, 0.36f, VoiceRoster.CatTell);
                PlayLayer(_forceField, 0.70f, 0.22f, 0f, 0.28f, VoiceRoster.CatTell);
                return;
            }

            if (cause == DamageCause.HazardContact)
            {
                PlayLayer(_zap1, 0.70f, 0.38f, 0f, 0.10f, VoiceRoster.CatTell);
                PlayLayer(_zap1, 0.75f, 0.28f, 0.12f, 0.10f, VoiceRoster.CatTell);
                return;
            }

            PlayLayer(_hitLight != null ? _hitLight : _hit, 1.00f, 0.35f, 0f, 0.15f, VoiceRoster.CatTell);
        }

        private void ShotLayers(
            FireMode mode,
            bool lance,
            out AudioClip transient,
            out AudioClip body,
            out AudioClip tail,
            out float tPitch,
            out float bPitch,
            out float sPitch,
            out float tVol,
            out float bVol,
            out float sVol,
            out float tMax,
            out float bMax,
            out float sMax,
            out float tDelay,
            out float sDelay)
        {
            transient = _click;
            body = _shoot;
            tail = _laserSmall4;
            tPitch = 1.20f;
            bPitch = 1.00f;
            sPitch = 0.90f;
            tVol = 0.08f;
            bVol = 0.30f;
            sVol = 0.06f;
            tMax = 0.035f;
            bMax = 0.14f;
            sMax = 0.10f;
            tDelay = 0f;
            sDelay = 0.035f;
            if (mode == FireMode.Spread)
            {
                body = NextSpread();
                tail = _asteroidSplit;
                tPitch = 0.95f;
                bPitch = 0.95f;
                sPitch = 1.25f;
                tVol = 0.10f;
                bVol = 0.36f;
                sVol = 0.08f;
                tMax = 0.040f;
                bMax = 0.18f;
                sMax = 0.14f;
                sDelay = 0.025f;
                return;
            }

            if (mode == FireMode.Pierce && lance)
            {
                transient = _zap2;
                body = _shootPierce;
                tail = _phaserDown;
                tPitch = 1.05f;
                bPitch = 0.98f;
                sPitch = 1.05f;
                tVol = 0.12f;
                bVol = 0.34f;
                sVol = 0.09f;
                tMax = 0.045f;
                bMax = 0.22f;
                sMax = 0.20f;
                sDelay = 0.050f;
                return;
            }

            if (mode == FireMode.Pierce)
            {
                transient = _zap1;
                body = _shootPierce;
                tail = _phaserDown;
                tPitch = 1.15f;
                bPitch = 1.10f;
                sPitch = 1.20f;
                tVol = 0.10f;
                bVol = 0.32f;
                sVol = 0.07f;
                tMax = 0.045f;
                bMax = 0.20f;
                sMax = 0.18f;
                sDelay = 0.050f;
                return;
            }

            if (mode == FireMode.Twin)
            {
                body = _shootTwin;
                tail = _laserSmall3;
                tPitch = 1.10f;
                bPitch = 1.05f;
                sPitch = 0.98f;
                tVol = 0.07f;
                bVol = 0.27f;
                sVol = 0.15f;
                tMax = 0.030f;
                bMax = 0.13f;
                sMax = 0.12f;
                sDelay = 0.028f;
                return;
            }

            if (mode == FireMode.Seeker)
            {
                body = _shootSeeker;
                tail = _deathWhoosh;
                tPitch = 1.00f;
                bPitch = 1.00f;
                sPitch = 1.20f;
                tVol = 0.08f;
                bVol = 0.27f;
                sVol = 0.12f;
                tMax = 0.035f;
                bMax = 0.18f;
                sMax = 0.22f;
                sDelay = 0.040f;
                return;
            }

            if (mode == FireMode.Ricochet)
            {
                body = _shootRicochet;
                tail = _spreadShots != null && _spreadShots.Length > 1 ? _spreadShots[1] : _shootSpread;
                tPitch = 1.25f;
                bPitch = 1.00f;
                sPitch = 1.15f;
                tVol = 0.08f;
                bVol = 0.28f;
                sVol = 0.07f;
                tMax = 0.030f;
                bMax = 0.17f;
                sMax = 0.11f;
                sDelay = 0.040f;
                return;
            }

            if (mode == FireMode.Rail)
            {
                transient = _zap2;
                body = _railShot;
                tail = _lowBoom != null ? _lowBoom : _railThump;
                tPitch = 0.90f;
                bPitch = 0.92f;
                sPitch = 1.10f;
                tVol = 0.14f;
                bVol = 0.42f;
                sVol = 0.18f;
                tMax = 0.055f;
                bMax = 0.30f;
                sMax = 0.38f;
                sDelay = 0.015f;
                return;
            }

            body = NextBolt();
        }

        private AudioClip NextBolt()
        {
            if (_boltShots == null || _boltShots.Length == 0)
            {
                return _shoot;
            }

            int index = _boltPick % _boltShots.Length;
            _boltPick++;
            AudioClip clip = _boltShots[index];
            return clip != null ? clip : _shoot;
        }

        private AudioClip NextSpread()
        {
            if (_spreadShots == null || _spreadShots.Length == 0)
            {
                return _shootSpread;
            }

            int index = _spreadPick % _spreadShots.Length;
            _spreadPick++;
            AudioClip clip = _spreadShots[index];
            return clip != null ? clip : _shootSpread;
        }

        private static float ShotCooldown(FireMode mode, bool lance)
        {
            if (mode == FireMode.Rail)
            {
                return 0.15f;
            }

            if (mode == FireMode.Seeker)
            {
                return 0.09f;
            }

            if (mode == FireMode.Spread || mode == FireMode.Ricochet)
            {
                return 0.07f;
            }

            if (mode == FireMode.Pierce || lance)
            {
                return 0.065f;
            }

            if (mode == FireMode.Twin)
            {
                return 0.05f;
            }

            return 0.045f;
        }

        private static float ShotJitter(FireMode mode, bool lance)
        {
            if (mode == FireMode.Rail || lance)
            {
                return 0.02f;
            }

            if (mode == FireMode.Pierce)
            {
                return 0.025f;
            }

            if (mode == FireMode.Spread || mode == FireMode.Seeker || mode == FireMode.Ricochet)
            {
                return 0.04f;
            }

            return 0.03f;
        }

        private void PlayLayer(AudioClip clip, float pitch, float volume, float delay, float maxSeconds, int category)
        {
            if (clip == null || _muted || _layer == null)
            {
                return;
            }

            int slot = -1;
            float now = Time.unscaledTime;
            for (int i = 0; i < LayerVoices; i++)
            {
                if (_layer[i] != null && _layerUntil[i] <= now)
                {
                    slot = i;
                    break;
                }
            }

            if (slot < 0)
            {
                slot = 0;
                float oldest = _layerBorn[0];
                for (int i = 1; i < LayerVoices; i++)
                {
                    if (_layerBorn[i] < oldest)
                    {
                        oldest = _layerBorn[i];
                        slot = i;
                    }
                }
            }

            AudioSource source = _layer[slot];
            if (source == null)
            {
                return;
            }

            float shaped = ClampShotPitch(pitch);
            float gain = volume * SfxGain();
            if (gain > 1f)
            {
                gain = 1f;
            }

            source.Stop();
            source.clip = clip;
            source.pitch = shaped;
            source.volume = gain;
            source.loop = false;
            if (delay <= 0.0001f)
            {
                source.Play();
            }
            else
            {
                source.PlayDelayed(delay);
            }

            _layerBorn[slot] = now;
            _layerUntil[slot] = now + delay + Mathf.Max(0.02f, maxSeconds);
            _layerCat[slot] = category;
        }
    }
}
