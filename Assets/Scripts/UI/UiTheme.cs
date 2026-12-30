using UnityEngine;
using UnityEngine.UI;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// Locked Atmos UI tokens and shared chrome. Anti-epa, retro-modern AAA.
    /// Kenney Future headers 28–46, Kenney Future Narrow body 14–22 — never Arial.
    /// </summary>
    public static class UiTheme
    {
        public const string VoidHex = "#070B12";
        public const string SurfaceHex = "#0E1520";
        public const string Surface2Hex = "#141C28";
        public const string PrimaryHex = "#D4A04A";
        public const string SecondaryHex = "#6AA8C8";
        public const string AccentHex = "#C8CED6";
        public const string DangerHex = "#C2453A";
        /// <summary>
        /// Carmine lifted toward white so Danger labels keep ≥4.5:1 on Surface
        /// and Surface2. The token itself stays the style-guide hex.
        /// </summary>
        public const float DangerInkLift = 0.22f;
        public const string DisabledHex = "#3A4450";
        public const string FocusHex = "#E8C878";

        public const float SurfaceAlpha = 0.72f;
        public const float PanelAlpha = 0.96f;
        public const float DisabledAlpha = 0.45f;
        public const float FocusFillAlpha = 0.08f;
        public const float HoverBright = 0.10f;
        public const float PressedDark = 0.12f;
        public const float InactiveDesat = 0.40f;
        public const float FocusRingPx = 2f;
        public const int HeaderMin = 28;
        public const int HeaderMax = 46;
        public const int BodyMin = 14;
        public const int BodyMax = 22;
        public const int ShopHullSize = 14;
        public const int ShopNameSize = 18;
        public const int DoctrineCardSize = 16;
        public const int ShopHeaderSize = 16;
        public const float ShopLineSpacing = 1.1f;
        public const string ShopLockedTextHex = "#A8B2BC";
        public const string ShopPoorTextHex = "#F0C8A8";
        public const string ShopLockedPlateHex = "#3A4450";
        /// <summary>
        /// Floor for the bottom hint, first-hangar card, and first-wave coach.
        /// Steam Deck and other narrow widths (Screen.width &lt;= 1280) use 18;
        /// wider screens keep the previous 16px hint size. BodyMin stays 14.
        /// </summary>
        public const int HintMin = 18;
        public const int TypeDisplay = 44;
        public const int TypeTitle = 28;
        public const int TypeBody = 18;
        public const int TypeCaption = 14;
        public const float DisplayLine = 1.0f;
        public const float TitleLine = 1.05f;
        public const float BodyLine = 1.15f;
        public const float CaptionLine = 1.1f;
        public const float DisplayTracking = 0.02f;
        public const float CaptionTracking = 0.06f;
        public const int Space1 = UiMotion.Space1;
        public const int Space2 = UiMotion.Space2;
        public const int Space3 = UiMotion.Space3;
        public const int Space4 = UiMotion.Space4;
        public const int Space5 = UiMotion.Space5;
        public const int Space6 = UiMotion.Space6;
        public const int Space7 = UiMotion.Space7;
        public const float MotionFast = UiMotion.Fast;
        public const float MotionBase = UiMotion.Base;
        public const float MotionSlow = UiMotion.Slow;
        public const float MotionExit = UiMotion.Exit;
        public const int DoctrineBadge = 18;
        public const int PanelPadMin = 16;
        public const int PanelPadMax = 24;
        public const int ButtonPadMin = 8;
        public const int ButtonPadMax = 12;
        public const string OwnedCheck = " +";

        public static readonly Color Void = Parse(VoidHex);
        public static readonly Color Surface = Parse(SurfaceHex);
        public static readonly Color Surface2 = Parse(Surface2Hex);
        public static readonly Color Primary = Parse(PrimaryHex);
        public static readonly Color Secondary = Parse(SecondaryHex);
        public static readonly Color Accent = Parse(AccentHex);
        public static readonly Color Danger = Parse(DangerHex);
        public static Color DangerInk
        {
            get { return Brighten(Danger, DangerInkLift); }
        }
        public static readonly Color DisabledRgb = Parse(DisabledHex);
        public static readonly Color Focus = Parse(FocusHex);
        public static readonly Color ShopLockedText = Parse(ShopLockedTextHex);
        public static readonly Color ShopPoorText = Parse(ShopPoorTextHex);
        public static readonly Color ShopLockedPlate = Parse(ShopLockedPlateHex);

        public static Color Disabled
        {
            get { return WithAlpha(DisabledRgb, DisabledAlpha); }
        }

        public static Color HudPlate
        {
            get
            {
                return new Color(
                    LookPolish.FadeR,
                    LookPolish.FadeG,
                    LookPolish.FadeB,
                    LookPolish.HudPanelAlpha);
            }
        }

        public static Color PanelPlate
        {
            get { return WithAlpha(Surface, PanelAlpha); }
        }

        public static Color InnerWash
        {
            get { return WithAlpha(Surface2, 0.42f); }
        }

        public static Color HeaderWash
        {
            get { return WithAlpha(Primary, 0.22f); }
        }

        public static Color HeaderRule
        {
            get { return WithAlpha(Primary, 0.88f); }
        }

        public static Color DangerHeader
        {
            get { return WithAlpha(Danger, 0.42f); }
        }

        public static Color DangerTint
        {
            get { return WithAlpha(Danger, 0.82f); }
        }

        public static Color FocusFill
        {
            get { return WithAlpha(Primary, FocusFillAlpha); }
        }

        public static Color PrimaryCta
        {
            get { return Darken(Primary, 0.18f); }
        }

        public static Color ShopIdle
        {
            get { return WithAlpha(Surface2, 0.94f); }
        }

        public static Color ShopOwned
        {
            get { return WithAlpha(Secondary, 0.22f); }
        }

        public static Color ShopLocked
        {
            get { return WithAlpha(ShopLockedPlate, 0.92f); }
        }

        /// <summary>
        /// Soft-lock chrome: danger plate washed with secondary so an off-path
        /// row reads as penalized, not as a normal buy.
        /// </summary>
        public static Color OffPathTint
        {
            get { return Color.Lerp(DangerTint, WithAlpha(Secondary, 0.72f), 0.45f); }
        }

        /// <summary>
        /// Opaque white footer ink. The hangar layer gate compares this stem
        /// with the wave-1 crop; 80 is the hard one-pixel edge. Reduce does
        /// not retint it.
        /// </summary>
        public const float FooterHintAlpha = 1f;
        public const float HintContrastMin = 80f;

        public static Color FooterHint
        {
            get { return new Color(1f, 1f, 1f, FooterHintAlpha); }
        }

        public static float FooterHintLuma()
        {
            Color ink = FooterHint;
            float luma = (0.2126f * ink.r) + (0.7152f * ink.g) + (0.0722f * ink.b);
            return luma * 255f * ink.a;
        }

        public static bool FooterHintReadable()
        {
            return FooterHint.a >= FooterHintAlpha && FooterHintLuma() >= HintContrastMin;
        }

        /// <summary>
        /// Vertex colour times every CanvasGroup on the glyph and its parents.
        /// A 0.55 group or a non-white writer fails the opaque-white bar.
        /// </summary>
        public static Color EffectiveFooterInk(Color vertex, float groupAlpha)
        {
            float alpha = vertex.a * groupAlpha;
            if (alpha < 0f)
            {
                alpha = 0f;
            }

            if (alpha > 1f)
            {
                alpha = 1f;
            }

            return new Color(vertex.r, vertex.g, vertex.b, alpha);
        }

        public static float InkLuma(Color ink)
        {
            return ((0.2126f * ink.r) + (0.7152f * ink.g) + (0.0722f * ink.b)) * 255f * ink.a;
        }

        public static bool EffectiveFooterHolds(Color vertex, float groupAlpha)
        {
            bool white = vertex.r >= 0.99f && vertex.g >= 0.99f && vertex.b >= 0.99f;
            Color ink = EffectiveFooterInk(vertex, groupAlpha);
            return white && ink.a >= FooterHintAlpha - 0.001f && InkLuma(ink) >= HintContrastMin;
        }

        /// <summary>
        /// Hint/footer size. 18 at Steam Deck 1280x800 and any narrower width;
        /// otherwise the previous 16px footer size.
        /// </summary>
        public static int HintSize(int screenWidth)
        {
            if (screenWidth <= 1280)
            {
                return HintMin;
            }

            return 16;
        }

        public static Color Parse(string hex)
        {
            Color color;
            if (!ColorUtility.TryParseHtmlString(hex, out color))
            {
                color = Color.magenta;
            }

            return color;
        }

        public static Color WithAlpha(Color color, float alpha)
        {
            color.a = alpha;
            return color;
        }

        public static Color Brighten(Color color, float amount)
        {
            return Color.Lerp(color, Color.white, amount);
        }

        public static Color Darken(Color color, float amount)
        {
            return Color.Lerp(color, Color.black, amount);
        }

        public static Color Desaturate(Color color, float amount)
        {
            float grey = color.grayscale;
            return Color.Lerp(color, new Color(grey, grey, grey, color.a), amount);
        }

        public static ColorBlock MenuButtonColors()
        {
            ColorBlock colors = ColorBlock.defaultColorBlock;
            colors.normalColor = Color.white;
            colors.highlightedColor = Brighten(Color.white, HoverBright);
            colors.pressedColor = Darken(Color.white, PressedDark);
            colors.selectedColor = Color.Lerp(Color.white, Primary, FocusFillAlpha);
            colors.disabledColor = Disabled;
            colors.colorMultiplier = 1f;
            colors.fadeDuration = MotionFast;
            return colors;
        }

        /// <summary>
        /// Shop plates paint their own state colour. A ColorBlock tint would
        /// multiply that plate (hover and selection are two tiles at once) and
        /// the disabled alpha would turn a light fill into the label colour.
        /// </summary>
        public static ColorBlock ShopButtonColors()
        {
            ColorBlock colors = ColorBlock.defaultColorBlock;
            colors.normalColor = Color.white;
            colors.highlightedColor = Color.white;
            colors.pressedColor = Color.white;
            colors.selectedColor = Color.white;
            colors.disabledColor = Color.white;
            colors.colorMultiplier = 1f;
            colors.fadeDuration = 0f;
            return colors;
        }

        /// <summary>
        /// Shared panel template: surface plate, header wash, amber rule, optional
        /// title + footer hint. List content is parented by the caller.
        /// </summary>
        public static GameObject BuildPanel(
            string name,
            Transform parent,
            Vector2 min,
            Vector2 max,
            float headerMinY)
        {
            return BuildPanel(name, parent, min, max, headerMinY, HeaderWash, HeaderRule, PanelPlate);
        }

        public static GameObject BuildPanel(
            string name,
            Transform parent,
            Vector2 min,
            Vector2 max,
            float headerMinY,
            Color header,
            Color rule,
            Color plate)
        {
            GameObject go = Fill(name, parent, plate, min, max);
            Fill(name + "Header", go.transform, header, new Vector2(0f, headerMinY), Vector2.one);
            float ruleMin = headerMinY - 0.008f;
            if (ruleMin < 0f)
            {
                ruleMin = 0f;
            }

            Fill(name + "Rule", go.transform, rule, new Vector2(0.04f, ruleMin), new Vector2(0.96f, headerMinY));
            return go;
        }

        public static GameObject Fill(string name, Transform parent, Color color, Vector2 min, Vector2 max)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent, false);
            Image image = go.AddComponent<Image>();
            image.color = color;
            image.raycastTarget = false;
            Stretch(go.GetComponent<RectTransform>(), min, max);
            return go;
        }

        public static void Stretch(RectTransform rect, Vector2 min, Vector2 max)
        {
            rect.anchorMin = min;
            rect.anchorMax = max;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }

        public static void ApplyButton(Button button, bool primaryCta, bool danger, bool shop)
        {
            if (button == null)
            {
                return;
            }

            button.colors = shop ? ShopButtonColors() : MenuButtonColors();
            Navigation nav = button.navigation;
            nav.mode = Navigation.Mode.None;
            button.navigation = nav;
            Image plate = button.targetGraphic as Image;
            if (plate != null)
            {
                if (danger)
                {
                    plate.color = DangerTint;
                }
                else if (primaryCta)
                {
                    plate.color = PrimaryCta;
                }
                else if (shop)
                {
                    plate.color = ShopTileChrome.Fill(ShopTileState.Normal);
                }
                else
                {
                    plate.color = Surface2;
                }

                if (shop)
                {
                    plate.canvasRenderer.SetColor(Color.white);
                }
            }

            EnsureFocusFill(button.gameObject);
            Outline ring = EnsureRing(button.gameObject);
            ring.effectColor = shop ? WithAlpha(Secondary, 0.92f) : Color.clear;
            ring.enabled = shop;
        }

        public static Outline EnsureRing(GameObject go)
        {
            Outline ring = go.GetComponent<Outline>();
            if (ring == null)
            {
                ring = go.AddComponent<Outline>();
            }

            ring.effectDistance = new Vector2(FocusRingPx, -FocusRingPx);
            ring.useGraphicAlpha = false;
            return ring;
        }

        public static Image EnsureFocusFill(GameObject go)
        {
            Transform existing = go.transform.Find("FocusFill");
            if (existing != null)
            {
                return existing.GetComponent<Image>();
            }

            GameObject fill = new GameObject("FocusFill");
            fill.transform.SetParent(go.transform, false);
            fill.transform.SetAsFirstSibling();
            Image image = fill.AddComponent<Image>();
            image.color = FocusFill;
            image.raycastTarget = false;
            Stretch(fill.GetComponent<RectTransform>(), Vector2.zero, Vector2.one);
            fill.SetActive(false);
            return image;
        }

        public static void SetPadFocus(GameObject go, bool focused, bool shop)
        {
            if (go == null)
            {
                return;
            }

            Outline ring = EnsureRing(go);
            ring.effectDistance = new Vector2(FocusRingPx, -FocusRingPx);
            if (focused)
            {
                ring.effectColor = Focus;
                ring.enabled = true;
            }
            else if (shop)
            {
                ring.effectColor = WithAlpha(Secondary, 0.92f);
                ring.enabled = true;
            }
            else
            {
                ring.effectColor = Color.clear;
                ring.enabled = false;
            }

            Image fill = EnsureFocusFill(go);
            if (fill != null)
            {
                fill.color = FocusFill;
                fill.gameObject.SetActive(focused);
            }
        }

        public static void PaintShopPlate(Image plate, Text label, bool owned, bool locked, bool tooPoor)
        {
            ApplyShopState(plate, label, ShopTileChrome.FromFlags(owned, locked, tooPoor));
        }

        public static void ApplyShopState(Image plate, Text label, ShopTileState state)
        {
            ApplyShopHex(plate, label, ShopTileChrome.FillHex(state), ShopTileChrome.TextHex(state));
        }

        public static void ApplyShopHex(Image plate, Text label, string fillHex, string textHex)
        {
            if (plate != null)
            {
                Color fill = Parse(fillHex);
                fill.a = 1f;
                plate.color = fill;
                plate.canvasRenderer.SetColor(Color.white);
            }

            if (label == null)
            {
                return;
            }

            Color text = Parse(textHex);
            text.a = 1f;
            label.color = text;
            label.enabled = true;
        }

        /// <summary>
        /// Focus wash stays behind the label. Refresh does not spawn another one.
        /// </summary>
        public static void PlaceShopFocus(GameObject go, Text label, bool focused)
        {
            SetPadFocus(go, focused, true);
            if (label == null)
            {
                return;
            }

            label.transform.SetAsLastSibling();
            label.enabled = true;
        }

        public static float EaseOut(float t)
        {
            return UiMotion.EaseOut(t);
        }

        public static float EaseIn(float t)
        {
            return UiMotion.EaseIn(t);
        }

        public static float EaseInOut(float t)
        {
            return UiMotion.EaseInOut(t);
        }

        public static float ChannelLuminance(float channel)
        {
            if (channel <= 0.04045f)
            {
                return channel / 12.92f;
            }

            return Mathf.Pow((channel + 0.055f) / 1.055f, 2.4f);
        }

        public static float RelativeLuminance(Color color)
        {
            return (0.2126f * ChannelLuminance(color.r))
                + (0.7152f * ChannelLuminance(color.g))
                + (0.0722f * ChannelLuminance(color.b));
        }

        public static float ContrastRatio(Color text, Color background)
        {
            float textLum = RelativeLuminance(text);
            float backgroundLum = RelativeLuminance(background);
            float lighter = textLum > backgroundLum ? textLum : backgroundLum;
            float darker = textLum > backgroundLum ? backgroundLum : textLum;
            return (lighter + 0.05f) / (darker + 0.05f);
        }

        public static void PaintOffPathCue(Image plate, Text label)
        {
            ApplyShopState(plate, label, ShopTileState.OffPath);
        }

        public static void PaintLanguageChip(Image bezel, bool selected, bool focused)
        {
            if (bezel == null)
            {
                return;
            }

            Outline ring = EnsureRing(bezel.gameObject);
            if (focused)
            {
                ring.effectColor = Focus;
                ring.enabled = true;
            }
            else if (selected)
            {
                ring.effectColor = Secondary;
                ring.enabled = true;
            }
            else
            {
                ring.effectColor = Color.clear;
                ring.enabled = false;
            }

            bezel.color = selected
                ? WithAlpha(Secondary, 0.72f)
                : WithAlpha(Surface2, 0.55f);

            Image fill = EnsureFocusFill(bezel.gameObject);
            fill.gameObject.SetActive(focused);

            CanvasGroup group = bezel.GetComponent<CanvasGroup>();
            if (group == null)
            {
                group = bezel.gameObject.AddComponent<CanvasGroup>();
                group.blocksRaycasts = true;
                group.interactable = true;
            }

            group.alpha = selected || focused ? 1f : (1f - InactiveDesat);
        }
    }
}
