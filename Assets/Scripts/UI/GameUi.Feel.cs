using UnityEngine;
using UnityEngine.UI;

namespace AsteroidsGoneRogue
{
    public sealed partial class GameUi
    {
        private Text _settingsShakeIntensityLabel;
        private Text _settingsShakeIntensityValue;
        private Slider _settingsShakeIntensitySlider;
        private Text _settingsHitstopLabel;
        private Text _settingsHitstopValue;
        private Text _settingsFlashLabel;
        private Text _settingsFlashValue;
        private float _bossBarPulseUntil;
        private readonly Image[] _killMarkStroke = new Image[FeelScale.KillMarkerCap * 4];
        private readonly Image[] _killMarkOutline = new Image[FeelScale.KillMarkerCap * 4];
        private readonly Vector3[] _killMarkWorld = new Vector3[FeelScale.KillMarkerCap];
        private readonly float[] _killMarkUntil = new float[FeelScale.KillMarkerCap];
        private readonly Image[] _damagePip = new Image[2];
        private readonly Text[] _damageLabel = new Text[2];
        private readonly float[] _damageUntil = new float[2];
        private readonly DamageCause[] _damageCause = new DamageCause[2];
        private Image _lowHealthRing;

        public void PulseBossBar()
        {
            _bossBarPulseUntil = Time.unscaledTime + 0.16f;
        }

        public void ShowKillMarker(Vector3 world)
        {
            EnsureKillMarkers();
            int slot = -1;
            float oldest = float.MaxValue;
            int oldestSlot = 0;
            for (int i = 0; i < FeelScale.KillMarkerCap; i++)
            {
                if (_killMarkUntil[i] <= Time.unscaledTime)
                {
                    slot = i;
                    break;
                }

                if (_killMarkUntil[i] < oldest)
                {
                    oldest = _killMarkUntil[i];
                    oldestSlot = i;
                }
            }

            if (slot < 0)
            {
                slot = oldestSlot;
            }

            _killMarkWorld[slot] = world;
            _killMarkUntil[slot] = Time.unscaledTime + FeelScale.KillMarkerSeconds;
            PlaceKillMarker(slot, 1f);
        }

        public void ShowDamageSignal(DamageCause cause, Vector3 worldDirection)
        {
            EnsureDamageSignals();
            int slot = 0;
            if (_damageUntil[0] > Time.unscaledTime && _damageCause[0] == cause)
            {
                slot = 0;
            }
            else if (_damageUntil[1] > Time.unscaledTime && _damageCause[1] == cause)
            {
                slot = 1;
            }
            else if (_damageUntil[0] <= Time.unscaledTime)
            {
                slot = 0;
            }
            else if (_damageUntil[1] <= Time.unscaledTime)
            {
                slot = 1;
            }
            else
            {
                slot = _damageUntil[0] <= _damageUntil[1] ? 0 : 1;
            }

            _damageCause[slot] = cause;
            _damageUntil[slot] = Time.unscaledTime + 0.90f;
            if (_damageLabel[slot] != null)
            {
                _damageLabel[slot].text = DamageCauseLabel(cause);
                _damageLabel[slot].enabled = true;
            }

            if (_damagePip[slot] != null)
            {
                _damagePip[slot].enabled = true;
                float angle = 0f;
                if (worldDirection.sqrMagnitude > 0.0001f)
                {
                    angle = Mathf.Atan2(worldDirection.x, worldDirection.z) * Mathf.Rad2Deg;
                }

                _damagePip[slot].rectTransform.localRotation = Quaternion.Euler(0f, 0f, -angle);
            }
        }

        public void SetLowHealthSignal(bool on)
        {
            EnsureDamageSignals();
            if (_lowHealthRing != null)
            {
                _lowHealthRing.enabled = on;
            }
        }

        private void TickHitConfirm()
        {
            float now = Time.unscaledTime;
            for (int i = 0; i < FeelScale.KillMarkerCap; i++)
            {
                if (_killMarkUntil[i] <= 0f)
                {
                    continue;
                }

                float remain = _killMarkUntil[i] - now;
                if (remain <= 0f)
                {
                    HideKillMarker(i);
                    continue;
                }

                float u = 1f - (remain / FeelScale.KillMarkerSeconds);
                float scale = SettingsState.ReduceEffectsEnabled ? 1f : (1f + (0.15f * (1f - u)));
                PlaceKillMarker(i, scale);
            }

            for (int i = 0; i < 2; i++)
            {
                bool live = _damageUntil[i] > now;
                if (_damagePip[i] != null)
                {
                    _damagePip[i].enabled = live;
                    if (live)
                    {
                        float fade = (_damageUntil[i] - now) / 0.15f;
                        if (fade > 1f)
                        {
                            fade = 1f;
                        }

                        Color tint = _damagePip[i].color;
                        tint.a = fade;
                        _damagePip[i].color = tint;
                    }
                }

                if (_damageLabel[i] != null)
                {
                    _damageLabel[i].enabled = _damageUntil[i] + 0.30f > now;
                }
            }
        }

        private void EnsureKillMarkers()
        {
            if (_killMarkStroke[0] != null)
            {
                return;
            }

            for (int mark = 0; mark < FeelScale.KillMarkerCap; mark++)
            {
                for (int stroke = 0; stroke < 4; stroke++)
                {
                    int index = (mark * 4) + stroke;
                    _killMarkOutline[index] = MakeStroke("KillMarkOutline" + index, new Color(23f / 255f, 26f / 255f, 32f / 255f, 1f), 12f);
                    _killMarkStroke[index] = MakeStroke("KillMark" + index, new Color(242f / 255f, 242f / 255f, 238f / 255f, 1f), 10f);
                }
            }
        }

        private Image MakeStroke(string name, Color color, float length)
        {
            GameObject go = CreateFill(name, transform, color, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f));
            Image image = go.GetComponent<Image>();
            RectTransform rect = go.GetComponent<RectTransform>();
            rect.sizeDelta = new Vector2(2f, length);
            rect.pivot = new Vector2(0.5f, 0.5f);
            image.enabled = false;
            image.raycastTarget = false;
            RaiseCanvas(go, CanvasOrder.Toast);
            return image;
        }

        private void PlaceKillMarker(int slot, float scale)
        {
            Camera camera = Camera.main;
            Vector2 screen = new Vector2(Screen.width * 0.5f, Screen.height * 0.5f);
            if (camera != null)
            {
                Vector3 projected = camera.WorldToScreenPoint(_killMarkWorld[slot]);
                screen = new Vector2(projected.x, projected.y);
            }

            bool flashOff = SettingsState.FlashLevelValue == FeelScale.FlashOff;
            float[] angles = new float[] { 45f, -45f, 45f, -45f };
            float[] ox = new float[] { -3f, 3f, -3f, 3f };
            float[] oy = new float[] { 3f, 3f, -3f, -3f };
            for (int stroke = 0; stroke < 4; stroke++)
            {
                int index = (slot * 4) + stroke;
                PlaceStroke(_killMarkOutline[index], screen, ox[stroke], oy[stroke], angles[stroke], scale, true);
                PlaceStroke(_killMarkStroke[index], screen, ox[stroke], oy[stroke], angles[stroke], scale, !flashOff);
            }
        }

        private static void PlaceStroke(Image image, Vector2 screen, float ox, float oy, float angle, float scale, bool visible)
        {
            if (image == null)
            {
                return;
            }

            image.enabled = visible;
            RectTransform rect = image.rectTransform;
            float nx = Screen.width > 1 ? screen.x / Screen.width : 0.5f;
            float ny = Screen.height > 1 ? screen.y / Screen.height : 0.5f;
            rect.anchorMin = new Vector2(nx, ny);
            rect.anchorMax = new Vector2(nx, ny);
            rect.anchoredPosition = new Vector2(ox * scale, oy * scale);
            rect.localRotation = Quaternion.Euler(0f, 0f, angle);
            rect.localScale = new Vector3(scale, scale, 1f);
        }

        private void HideKillMarker(int slot)
        {
            _killMarkUntil[slot] = 0f;
            for (int stroke = 0; stroke < 4; stroke++)
            {
                int index = (slot * 4) + stroke;
                if (_killMarkStroke[index] != null)
                {
                    _killMarkStroke[index].enabled = false;
                }

                if (_killMarkOutline[index] != null)
                {
                    _killMarkOutline[index].enabled = false;
                }
            }
        }

        private void EnsureDamageSignals()
        {
            if (_damagePip[0] != null)
            {
                return;
            }

            Font body = UiFonts.Body();
            for (int i = 0; i < 2; i++)
            {
                GameObject pip = CreateFill(
                    "DamagePip" + i,
                    transform,
                    new Color(194f / 255f, 69f / 255f, 58f / 255f, 1f),
                    new Vector2(0.5f, 0.5f),
                    new Vector2(0.5f, 0.5f));
                _damagePip[i] = pip.GetComponent<Image>();
                RectTransform rect = pip.GetComponent<RectTransform>();
                rect.sizeDelta = new Vector2(28f, 28f);
                rect.anchoredPosition = new Vector2(0f, 90f);
                _damagePip[i].enabled = false;
                RaiseCanvas(pip, CanvasOrder.Toast);

                _damageLabel[i] = CreateText(
                    "DamageLabel" + i,
                    transform,
                    body,
                    20,
                    TextAnchor.MiddleCenter,
                    FontStyle.Bold);
                _damageLabel[i].color = new Color(242f / 255f, 242f / 255f, 238f / 255f, 1f);
                _damageLabel[i].enabled = false;
                Stretch(_damageLabel[i].rectTransform, new Vector2(0.30f, 0.18f + (i * 0.04f)), new Vector2(0.70f, 0.22f + (i * 0.04f)));
            }

            GameObject ring = CreateFill(
                "LowHealthRing",
                transform,
                new Color(194f / 255f, 69f / 255f, 58f / 255f, 0.20f),
                new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f));
            _lowHealthRing = ring.GetComponent<Image>();
            RectTransform ringRect = ring.GetComponent<RectTransform>();
            ringRect.sizeDelta = new Vector2(72f, 72f);
            _lowHealthRing.enabled = false;
            RaiseCanvas(ring, CanvasOrder.Toast);
        }

        private static string DamageCauseLabel(DamageCause cause)
        {
            if (cause == DamageCause.EnemyBolt)
            {
                return Loc.T("hit.enemy_bolt", "Enemy bolt");
            }

            if (cause == DamageCause.BossBolt)
            {
                return Loc.T("hit.boss_bolt", "Boss bolt");
            }

            if (cause == DamageCause.EnemyContact)
            {
                return Loc.T("hit.enemy_contact", "Enemy contact");
            }

            if (cause == DamageCause.AsteroidCollision)
            {
                return Loc.T("hit.asteroid", "Asteroid");
            }

            if (cause == DamageCause.FuelCell)
            {
                return Loc.T("hit.fuel_cell", "Fuel cell");
            }

            if (cause == DamageCause.PlasmaVent)
            {
                return Loc.T("hit.plasma_vent", "Plasma vent");
            }

            if (cause == DamageCause.HazardContact)
            {
                return Loc.T("hit.hazard", "Hazard");
            }

            return Loc.T("hit.unknown", "Damage");
        }

        private Color BossBarColor()
        {
            if (Time.unscaledTime >= _bossBarPulseUntil)
            {
                return UiTheme.Danger;
            }

            float remain = (_bossBarPulseUntil - Time.unscaledTime) / 0.16f;
            if (remain < 0f)
            {
                remain = 0f;
            }

            if (remain > 1f)
            {
                remain = 1f;
            }

            return Color.Lerp(UiTheme.Danger, Color.white, 0.35f * remain);
        }

        private void BuildSettingsShakeIntensityRow(int rowIndex, Font body, float y0, float y1)
        {
            Button row = CreateButton(
                "SettingsShakeIntensity",
                _settingsRows,
                body,
                new Vector2(SettingsMeasure.RowMinX, y0),
                new Vector2(SettingsMeasure.RowMaxX, y1));
            _settingsRowButtons[rowIndex] = row;
            UiTheme.ApplyButton(row, false, false, false);

            _settingsShakeIntensityLabel = row.GetComponentInChildren<Text>();
            _settingsShakeIntensityLabel.fontSize = UiTheme.BodyMin;
            _settingsShakeIntensityLabel.alignment = TextAnchor.MiddleLeft;
            _settingsShakeIntensityLabel.fontStyle = FontStyle.Bold;
            _settingsShakeIntensityLabel.color = UiTheme.Accent;
            _settingsShakeIntensityLabel.raycastTarget = false;
            Stretch(_settingsShakeIntensityLabel.rectTransform, new Vector2(0.04f, 0.08f), new Vector2(0.36f, 0.92f));

            EnsureSettings();
            float initial = _settings != null ? _settings.ShakeIntensity : FeelScale.IntensityDefault;
            _settingsShakeIntensitySlider = CreateSlider(
                "SettingsShakeIntensitySlider",
                row.transform,
                new Vector2(SettingsMeasure.SliderMinX, 0.18f),
                new Vector2(SettingsMeasure.SliderMaxX, 0.82f),
                initial,
                OnSettingsShakeIntensity);
            _settingsShakeIntensitySlider.minValue = FeelScale.IntensityMin;
            _settingsShakeIntensitySlider.maxValue = FeelScale.IntensityMax;
            _settingsShakeIntensitySlider.value = SettingsRows.ClampShakeIntensity(initial);

            _settingsShakeIntensityValue = CreateText(
                "SettingsShakeIntensityValue",
                row.transform,
                body,
                UiTheme.BodyMin,
                TextAnchor.MiddleRight,
                FontStyle.Bold);
            Stretch(_settingsShakeIntensityValue.rectTransform, new Vector2(0.84f, 0.12f), new Vector2(0.98f, 0.88f));
            _settingsShakeIntensityValue.color = UiTheme.Primary;
            _settingsShakeIntensityValue.raycastTarget = false;
            RefreshSettingsShakeIntensity();
        }

        private void BuildSettingsHitstopRow(int rowIndex, Font body, float y0, float y1)
        {
            Button row = CreateButton(
                "SettingsHitstop",
                _settingsRows,
                body,
                new Vector2(SettingsMeasure.RowMinX, y0),
                new Vector2(SettingsMeasure.RowMaxX, y1));
            _settingsRowButtons[rowIndex] = row;
            BindSettingsClick(row, rowIndex, ToggleSettingsHitstop);
            UiTheme.ApplyButton(row, false, false, false);

            _settingsHitstopLabel = row.GetComponentInChildren<Text>();
            _settingsHitstopLabel.fontSize = UiTheme.BodyMin;
            _settingsHitstopLabel.alignment = TextAnchor.MiddleLeft;
            _settingsHitstopLabel.fontStyle = FontStyle.Bold;
            _settingsHitstopLabel.color = UiTheme.Accent;
            _settingsHitstopLabel.raycastTarget = false;
            Stretch(_settingsHitstopLabel.rectTransform, new Vector2(0.04f, 0.08f), new Vector2(0.62f, 0.92f));

            _settingsHitstopValue = CreateText(
                "SettingsHitstopValue",
                row.transform,
                body,
                UiTheme.BodyMin,
                TextAnchor.MiddleRight,
                FontStyle.Bold);
            Stretch(_settingsHitstopValue.rectTransform, new Vector2(0.64f, 0.12f), new Vector2(0.96f, 0.88f));
            _settingsHitstopValue.color = UiTheme.Primary;
            _settingsHitstopValue.raycastTarget = false;
            RefreshSettingsHitstop();
        }

        private void BuildSettingsFlashRow(int rowIndex, Font body, float y0, float y1)
        {
            Button row = CreateButton(
                "SettingsFlash",
                _settingsRows,
                body,
                new Vector2(SettingsMeasure.RowMinX, y0),
                new Vector2(SettingsMeasure.RowMaxX, y1));
            _settingsRowButtons[rowIndex] = row;
            BindSettingsClick(row, rowIndex, ActivateSettingsFlash);
            UiTheme.ApplyButton(row, false, false, false);

            _settingsFlashLabel = row.GetComponentInChildren<Text>();
            _settingsFlashLabel.fontSize = UiTheme.BodyMin;
            _settingsFlashLabel.alignment = TextAnchor.MiddleLeft;
            _settingsFlashLabel.fontStyle = FontStyle.Bold;
            _settingsFlashLabel.color = UiTheme.Accent;
            _settingsFlashLabel.raycastTarget = false;
            Stretch(_settingsFlashLabel.rectTransform, new Vector2(0.04f, 0.08f), new Vector2(0.62f, 0.92f));

            _settingsFlashValue = CreateText(
                "SettingsFlashValue",
                row.transform,
                body,
                UiTheme.BodyMin,
                TextAnchor.MiddleRight,
                FontStyle.Bold);
            Stretch(_settingsFlashValue.rectTransform, new Vector2(0.64f, 0.12f), new Vector2(0.96f, 0.88f));
            _settingsFlashValue.color = UiTheme.Primary;
            _settingsFlashValue.raycastTarget = false;
            RefreshSettingsFlash();
        }

        private void OnSettingsShakeIntensity(float value)
        {
            EnsureSettings();
            _settings.ShakeIntensity = SettingsRows.ClampShakeIntensity(value);
            _settings.Save();
            RefreshSettingsShakeIntensity();
        }

        private void StepSettingsShakeIntensity(int direction)
        {
            EnsureSettings();
            _settings.ShakeIntensity = SettingsRows.StepShakeIntensity(_settings.ShakeIntensity, direction);
            _settings.Save();
            if (_settingsShakeIntensitySlider != null)
            {
                _settingsShakeIntensitySlider.value = _settings.ShakeIntensity;
            }

            RefreshSettingsShakeIntensity();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayUiClick();
            }
        }

        private void ToggleSettingsHitstop()
        {
            EnsureSettings();
            _settings.Hitstop = !_settings.Hitstop;
            _settings.Save();
            RefreshSettingsHitstop();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayUiClick();
            }
        }

        private void StepSettingsFlash(int direction)
        {
            EnsureSettings();
            _settings.FlashLevel = SettingsRows.StepFlashLevel(_settings.FlashLevel, direction);
            _settings.Save();
            RefreshSettingsFlash();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayUiClick();
            }
        }

        private void ActivateSettingsFlash()
        {
            EnsureSettings();
            int next = _settings.FlashLevel + 1;
            if (next > FeelScale.FlashOff)
            {
                next = FeelScale.FlashFull;
            }

            _settings.FlashLevel = next;
            _settings.Save();
            RefreshSettingsFlash();
            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayUiClick();
            }
        }

        private void RefreshSettingsFeel()
        {
            RefreshSettingsShakeIntensity();
            RefreshSettingsHitstop();
            RefreshSettingsFlash();
        }

        private void RefreshSettingsShakeIntensity()
        {
            if (_settingsShakeIntensityLabel != null)
            {
                _settingsShakeIntensityLabel.text = Loc.T("ui.settings.shake_intensity", "Shake intensity");
            }

            if (_settingsShakeIntensityValue == null)
            {
                return;
            }

            float scale = _settings != null ? _settings.ShakeIntensity : FeelScale.IntensityDefault;
            int percent = (int)System.Math.Round(scale * 100.0);
            _settingsShakeIntensityValue.text = percent.ToString() + "%";
        }

        private void RefreshSettingsHitstop()
        {
            if (_settingsHitstopLabel != null)
            {
                _settingsHitstopLabel.text = Loc.T("ui.settings.hitstop", "Hitstop");
            }

            if (_settingsHitstopValue == null)
            {
                return;
            }

            bool enabled = _settings == null || _settings.Hitstop;
            _settingsHitstopValue.text = enabled
                ? Loc.T("ui.settings.on", "On")
                : Loc.T("ui.settings.off", "Off");
        }

        private void RefreshSettingsFlash()
        {
            if (_settingsFlashLabel != null)
            {
                _settingsFlashLabel.text = Loc.T("ui.settings.flash", "Flash");
            }

            if (_settingsFlashValue == null)
            {
                return;
            }

            int level = _settings != null ? _settings.FlashLevel : FeelScale.FlashFull;
            string key = "ui.settings.flash.full";
            string fallback = "Full";
            if (level == FeelScale.FlashHalf)
            {
                key = "ui.settings.flash.half";
                fallback = "Half";
            }
            else if (level == FeelScale.FlashOff)
            {
                key = "ui.settings.flash.off";
                fallback = "Off";
            }

            _settingsFlashValue.text = Loc.T(key, fallback);
        }
    }
}
