using UnityEngine;
using UnityEngine.UI;

namespace AsteroidsGoneRogue
{
    public sealed partial class GameUi
    {
        private Image _bossTick50;
        private Image _bossTick20;
        private float _bossPhaseBlinkUntil;

        public void AnnounceBossPhase(int phase)
        {
            _bossPhaseBlinkUntil = Time.unscaledTime + 0.35f;
            if (_world == null)
            {
                return;
            }

            _eliteBanner = phase >= 3
                ? Loc.T("ui.boss.phase3", "PHASE 3")
                : Loc.T("ui.boss.phase2", "PHASE 2");
            _medalBeat = string.Empty;
            _worldFlashUntil = Time.unscaledTime + 1.2f;
            _world.horizontalOverflow = HorizontalWrapMode.Wrap;
            _world.verticalOverflow = VerticalWrapMode.Overflow;
            Stretch(_world.rectTransform, new Vector2(0.34f, 0.74f), new Vector2(0.66f, 0.90f));
            _world.text = _eliteBanner;
        }

        private void RefreshBossPhaseMarks()
        {
            EnsureBossTicks();
            if (_bossFill == null)
            {
                return;
            }

            if (Time.unscaledTime < _bossPhaseBlinkUntil)
            {
                _bossFill.color = Color.Lerp(UiTheme.Danger, Color.white, 0.45f);
            }
        }

        private void FitBossName()
        {
            Text label = _bossLabel;
            if (label == null)
            {
                return;
            }

            Stretch(
                label.rectTransform,
                new Vector2(0f, PlayHudLayout.BossNameMinY),
                new Vector2(PlayHudLayout.BossNameMaxX, PlayHudLayout.BossLabelMaxY));
            label.alignment = TextAnchor.MiddleLeft;
            // One line. Overflow disables word wrap; best fit shrinks long names
            // (VÄRLDSVÄKTARE, WORLD GUARDIAN) into the band above the track.
            label.horizontalOverflow = HorizontalWrapMode.Overflow;
            label.verticalOverflow = VerticalWrapMode.Truncate;
            label.resizeTextMinSize = 8;
            int size = (int)PremiumLook.HudLabel;
            label.fontSize = size;
            label.resizeTextForBestFit = false;
            RectTransform rect = label.rectTransform;
            float width = rect.rect.width;
            float height = rect.rect.height;
            if (width > 1f && height > 1f)
            {
                int floor = label.resizeTextMinSize;
                while (size > floor && (label.preferredWidth > width || label.preferredHeight > height))
                {
                    size -= 1;
                    label.fontSize = size;
                }
            }

            label.resizeTextMaxSize = size;
            label.resizeTextForBestFit = true;
        }

        private void PlaceBossCount()
        {
            if (_bossCount == null)
            {
                return;
            }

            Stretch(
                _bossCount.rectTransform,
                new Vector2(PlayHudLayout.BossCountMinX, PlayHudLayout.BossNameMinY),
                new Vector2(1f, PlayHudLayout.BossLabelMaxY));
            _bossCount.alignment = TextAnchor.MiddleRight;
            // Legacy UI Text: Overflow is the no-wrap mode. TMP NoWrap is unused here.
            _bossCount.horizontalOverflow = HorizontalWrapMode.Overflow;
            _bossCount.verticalOverflow = VerticalWrapMode.Truncate;
            FitBossCount();
        }

        private void FitBossCount()
        {
            Text count = _bossCount;
            if (count == null)
            {
                return;
            }

            count.resizeTextMinSize = 8;
            int size = (int)PremiumLook.HudLabel;
            count.fontSize = size;
            count.resizeTextForBestFit = false;
            RectTransform rect = count.rectTransform;
            float width = rect.rect.width;
            float height = rect.rect.height;
            if (width > 1f && height > 1f)
            {
                int floor = count.resizeTextMinSize;
                while (size > floor && (count.preferredWidth > width || count.preferredHeight > height))
                {
                    size -= 1;
                    count.fontSize = size;
                }
            }

            count.resizeTextMaxSize = size;
            count.resizeTextForBestFit = true;
        }

        private void EnsureBossTicks()
        {
            if (_bossFill == null || _bossTick50 != null)
            {
                return;
            }

            Transform track = _bossFill.transform.parent;
            if (track == null)
            {
                return;
            }

            _bossTick50 = CreateBossTick(track, "BossTick50", 0.50f);
            _bossTick20 = CreateBossTick(track, "BossTick20", 0.20f);
        }

        private Image CreateBossTick(Transform parent, string name, float hpFraction)
        {
            GameObject tick = new GameObject(name);
            tick.transform.SetParent(parent, false);
            Image image = tick.AddComponent<Image>();
            image.color = new Color(1f, 0.96f, 0.9f, 0.9f);
            image.raycastTarget = false;
            RectTransform rect = image.rectTransform;
            // Ticks live on the HP track only, under the name band.
            float x = Mathf.Clamp01(hpFraction);
            rect.anchorMin = new Vector2(x, 0f);
            rect.anchorMax = new Vector2(Mathf.Min(1f, x + 0.012f), 1f);
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            return image;
        }
    }
}
