using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace AsteroidsGoneRogue
{
    public sealed partial class GameUi
    {
        private GameObject _metaRoot;
        private Button _metaEntry;
        private Text _metaEntryLabel;
        private Text _metaHeader;
        private Text _metaMissing;
        private Text _metaHint;
        private Button[] _metaCells;
        private Text[] _metaCellLabels;
        private MetaShipThumb[] _shipThumbs;
        private Text[] _shipMissing;
        private bool _metaOpen;
        private int _metaFocus;
        private int _metaOpenedFrame = -1;
        private bool _metaHeld;
        private float _metaRepeatAt;

        private void BuildMetaUnlocks(Font display, Font body)
        {
            _metaEntry = CreateButton(
                "MetaEntry",
                transform,
                body,
                MetaEntryMin,
                MetaEntryMax);
            _metaEntryLabel = _metaEntry.GetComponentInChildren<Text>();
            _metaEntryLabel.fontSize = 16;
            _metaEntryLabel.resizeTextForBestFit = true;
            _metaEntryLabel.resizeTextMinSize = 10;
            _metaEntryLabel.resizeTextMaxSize = 16;
            _metaEntryLabel.horizontalOverflow = HorizontalWrapMode.Overflow;
            _metaEntryLabel.verticalOverflow = VerticalWrapMode.Truncate;
            _metaEntry.onClick.AddListener(OpenMetaUnlocks);
            UiTheme.ApplyButton(_metaEntry, false, false, false);

            GameObject canvasGo = new GameObject("MetaUnlockCanvas");
            UseUiLayer(canvasGo);
            Canvas canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.overrideSorting = true;
            canvas.sortingOrder = CanvasOrder.Overlay;
            CanvasScaler scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(ShopGridLayout.RefWidth, ShopGridLayout.RefHeight);
            scaler.matchWidthOrHeight = ShopGridLayout.Match;
            canvasGo.AddComponent<GraphicRaycaster>();
            _metaRoot = canvasGo;

            CreateFill(
                "MetaPlate",
                canvasGo.transform,
                UiTheme.Surface,
                new Vector2(0.18f, 0.12f),
                new Vector2(0.82f, 0.88f));
            _metaHeader = CreateText("MetaHeader", canvasGo.transform, display, 22, TextAnchor.MiddleLeft, FontStyle.Bold);
            Stretch(_metaHeader.rectTransform, new Vector2(0.22f, 0.78f), new Vector2(0.70f, 0.86f));
            _metaHeader.color = UiTheme.Primary;
            _metaMissing = CreateText("MetaMissing", canvasGo.transform, body, 16, TextAnchor.MiddleRight, FontStyle.Bold);
            Stretch(_metaMissing.rectTransform, new Vector2(0.48f, 0.78f), new Vector2(0.78f, 0.86f));
            _metaMissing.color = UiTheme.DangerInk;
            _metaHint = CreateText("MetaHint", canvasGo.transform, body, 14, TextAnchor.MiddleLeft, FontStyle.Normal);
            Stretch(_metaHint.rectTransform, new Vector2(0.22f, 0.14f), new Vector2(0.78f, 0.20f));
            _metaHint.color = UiTheme.FooterHint;

            _metaCells = new Button[HangarPadNav.MetaCellCount];
            _metaCellLabels = new Text[HangarPadNav.MetaCellCount];
            for (int index = 0; index < HangarPadNav.MetaCellCount; index++)
            {
                int x;
                int y;
                HangarPadNav.MetaCellCoord(index, out x, out y);
                float minX = 0.22f + (x * 0.14f);
                float maxX = minX + 0.13f;
                float maxY = 0.74f - ((3 - y) * 0.14f);
                float minY = maxY - 0.12f;
                int captured = index;
                Button cell = CreateButton("MetaCell" + index, canvasGo.transform, body, new Vector2(minX, minY), new Vector2(maxX, maxY));
                Text label = cell.GetComponentInChildren<Text>();
                label.fontSize = 14;
                label.horizontalOverflow = HorizontalWrapMode.Wrap;
                label.verticalOverflow = VerticalWrapMode.Truncate;
                cell.onClick.AddListener(() => OnMetaCell(captured));
                _metaCells[index] = cell;
                _metaCellLabels[index] = label;
                if (index < ShipCatalog.Count)
                {
                    Stretch(label.rectTransform, new Vector2(0.04f, 0.02f), new Vector2(0.96f, 0.42f));
                    label.fontSize = 12;
                    label.resizeTextForBestFit = true;
                    label.resizeTextMinSize = 9;
                    label.resizeTextMaxSize = 13;
                    label.alignment = TextAnchor.MiddleCenter;
                    label.horizontalOverflow = HorizontalWrapMode.Wrap;
                    label.verticalOverflow = VerticalWrapMode.Truncate;
                }
            }

            _shipThumbs = new MetaShipThumb[ShipCatalog.Count];
            _shipMissing = new Text[ShipCatalog.Count];
            for (int ship = 0; ship < ShipCatalog.Count; ship++)
            {
                Button shipCell = _metaCells[ship];
                GameObject viewGo = new GameObject("ShipThumb");
                viewGo.transform.SetParent(shipCell.transform, false);
                RawImage raw = viewGo.AddComponent<RawImage>();
                raw.raycastTarget = false;
                raw.color = Color.white;
                Stretch(
                    raw.rectTransform,
                    new Vector2(MetaShipThumb.FallbackSquareMinX, MetaShipThumb.BandMinY),
                    new Vector2(MetaShipThumb.FallbackSquareMaxX, MetaShipThumb.BandMaxY));
                Text missing = CreateText(
                    "ShipMissing",
                    shipCell.transform,
                    body,
                    12,
                    TextAnchor.MiddleCenter,
                    FontStyle.Bold);
                Stretch(missing.rectTransform, new Vector2(0.06f, 0.46f), new Vector2(0.94f, 0.94f));
                missing.color = UiTheme.DangerInk;
                missing.raycastTarget = false;
                missing.horizontalOverflow = HorizontalWrapMode.Wrap;
                missing.verticalOverflow = VerticalWrapMode.Truncate;
                missing.gameObject.SetActive(false);
                _shipMissing[ship] = missing;
                GameObject rigGo = new GameObject("MetaShipThumb" + ship);
                MetaShipThumb thumb = rigGo.AddComponent<MetaShipThumb>();
                thumb.Bind(raw, ship);
                thumb.SetLive(false);
                _shipThumbs[ship] = thumb;
            }

            _metaRoot.SetActive(false);
            RefreshMetaUnlocks();
        }

        private void SetShipThumbsLive(bool live)
        {
            if (_shipThumbs == null)
            {
                return;
            }

            for (int index = 0; index < _shipThumbs.Length; index++)
            {
                if (_shipThumbs[index] != null)
                {
                    _shipThumbs[index].SetLive(live);
                }
            }
        }

        private bool MetaUnlocksOpen()
        {
            return _metaOpen;
        }

        private Button MetaButtonForSlot(int slot)
        {
            if (slot == HangarPadNav.MetaEntrySlot)
            {
                return ButtonIfActive(_metaEntry);
            }

            return null;
        }

        private void OpenMetaUnlocks()
        {
            if (_metaRoot == null || _session == null || _session.Phase == GamePhase.Playing)
            {
                return;
            }

            if (_sinkOpen)
            {
                CloseSinkShop();
            }

            _metaOpen = true;
            _metaOpenedFrame = Time.frameCount;
            _metaFocus = 0;
            _metaRoot.SetActive(true);
            SetShipThumbsLive(true);
            FitShipThumbs();
            RefreshMetaUnlocks();
            FocusMetaCell(_metaFocus);
        }

        private void CloseMetaUnlocks()
        {
            _metaOpen = false;
            _metaHeld = false;
            SetShipThumbsLive(false);
            if (_metaRoot != null)
            {
                _metaRoot.SetActive(false);
            }
        }

        private void TickMetaUnlocks()
        {
            if (!_metaOpen)
            {
                return;
            }

            if (GamepadInput.CancelPressed() || GamepadInput.PausePressed())
            {
                CloseMetaUnlocks();
                return;
            }

            Vector2 nav = GamepadInput.UiNavCombined();
            int dx = HangarPadNav.DominantStep(nav.x, nav.y, HangarPadNav.Flick);
            int dy = HangarPadNav.DominantStepY(nav.x, nav.y, HangarPadNav.Flick);
            if (dx != 0 || dy != 0)
            {
                float now = Time.unscaledTime;
                if (!_metaHeld || now >= _metaRepeatAt)
                {
                    _metaFocus = HangarPadNav.MetaGridStep(_metaFocus, dx, dy);
                    _metaRepeatAt = now + (_metaHeld ? HangarPadNav.RepeatNextSeconds : HangarPadNav.RepeatFirstSeconds);
                    _metaHeld = true;
                    FocusMetaCell(_metaFocus);
                    PlayMenuHover();
                }
            }
            else
            {
                _metaHeld = false;
            }

            if (GamepadInput.ConfirmPressed() && _metaOpenedFrame != Time.frameCount)
            {
                OnMetaCell(_metaFocus);
            }
        }

        private void FocusMetaCell(int index)
        {
            if (_metaCells == null || index < 0 || index >= _metaCells.Length)
            {
                return;
            }

            Button cell = _metaCells[index];
            EventSystem es = EventSystem.current;
            if (es != null && cell != null)
            {
                es.SetSelectedGameObject(cell.gameObject);
            }

            RefreshMetaUnlocks();
        }

        private void OnMetaCell(int index)
        {
            if (_game == null)
            {
                return;
            }

            if (index == 3)
            {
                CloseMetaUnlocks();
                return;
            }

            if (index == 0)
            {
                _game.TrySelectShip(ShipCatalog.Arrow);
            }
            else if (index == 1)
            {
                _game.TrySelectShip(ShipCatalog.Dart);
            }
            else if (index == 2)
            {
                _game.TrySelectShip(ShipCatalog.Anvil);
            }
            else if (index == 4)
            {
                _game.TrySelectStartWeapon(MetaUnlocks.BoltMode);
            }
            else if (index == 5)
            {
                _game.TrySelectStartWeapon(MetaUnlocks.SpreadMode);
            }
            else if (index == 6)
            {
                _game.TrySelectStartWeapon(MetaUnlocks.TwinMode);
            }
            else if (index == 7)
            {
                _game.TrySelectPaint(ShopSinkCatalog.PaintCrimson);
            }
            else if (index == 8)
            {
                _game.TrySelectPaint(ShopSinkCatalog.PaintViolet);
            }
            else if (index == 9)
            {
                _game.TrySelectPaint(ShopSinkCatalog.PaintVerdant);
            }
            else if (index == 10)
            {
                _game.TrySelectPaint(ShopSinkCatalog.PaintChrome);
            }
            else if (index == 11)
            {
                _game.TrySelectTrail(ShopSinkCatalog.TrailMagenta);
            }
            else if (index == 12)
            {
                _game.TrySelectTrail(ShopSinkCatalog.TrailWhiteIon);
            }

            RefreshMetaUnlocks();
        }

        private void RefreshMetaUnlocks()
        {
            bool playing = _session != null && _session.Phase == GamePhase.Playing;
            if (playing && _metaOpen)
            {
                CloseMetaUnlocks();
            }

            if (_metaEntry != null)
            {
                _metaEntry.gameObject.SetActive(!playing && !_metaOpen);
            }

            if (_metaEntryLabel != null)
            {
                _metaEntryLabel.text = Loc.T("meta.tab", "Unlocks");
            }

            if (_metaRoot == null || _game == null || _game.Meta == null)
            {
                return;
            }

            MetaData meta = _game.Meta;
            int unlock = meta.UnlockMask;
            if (_metaHeader != null)
            {
                string rank = RunSummary.CallsignLine(MetaUnlocks.Rank(unlock, meta.BossKillMask));
                _metaHeader.text = Loc.T("meta.title", "Unlocks") + "  ·  " + rank;
            }

            if (_metaMissing != null)
            {
                bool showMissing = _game.ShipModelMissing && meta.ShipVariant != ShipCatalog.Arrow;
                _metaMissing.text = showMissing ? Loc.T("meta.missing", "Model missing") : string.Empty;
            }

            if (_metaHint != null)
            {
                _metaHint.text = Loc.T("meta.hint", "{confirm} select  ·  {cancel} back");
            }

            PaintMetaCell(0, Loc.T("meta.ship.arrow", "Arrow"), true, meta.ShipVariant == ShipCatalog.Arrow, string.Empty);
            PaintMetaCell(1, Loc.T("meta.ship.dart", "Dart"), MetaUnlocks.Has(unlock, MetaUnlocks.ShipDart), meta.ShipVariant == ShipCatalog.Dart, Loc.T("meta.need.boss3", "Defeat the guardian in world 3"));
            PaintMetaCell(2, Loc.T("meta.ship.anvil", "Anvil"), MetaUnlocks.Has(unlock, MetaUnlocks.ShipAnvil), meta.ShipVariant == ShipCatalog.Anvil, Loc.T("meta.need.boss5", "Defeat the guardian in world 5"));
            PaintMetaCell(3, Loc.T("meta.close", "Close"), true, _metaFocus == 3, string.Empty);
            PaintMetaCell(4, Loc.T("meta.weapon.bolt", "Bolt"), true, meta.StartWeapon == MetaUnlocks.BoltMode, string.Empty);
            PaintMetaCell(5, Loc.T("meta.weapon.spread", "Spread"), MetaUnlocks.Has(unlock, MetaUnlocks.WeaponSpread), meta.StartWeapon == MetaUnlocks.SpreadMode, Loc.T("meta.need.wave10", "Reach wave 10 on Normal or Hard"));
            PaintMetaCell(6, Loc.T("meta.weapon.twin", "Twin Guns"), MetaUnlocks.Has(unlock, MetaUnlocks.WeaponTwin), meta.StartWeapon == MetaUnlocks.TwinMode, Loc.T("meta.need.wave20", "Reach wave 20 on Normal or Hard, or Twin Seek"));
            PaintMetaCell(7, Loc.T("meta.paint.crimson", "Crimson"), MetaUnlocks.Has(unlock, MetaUnlocks.PaintCrimson), meta.SelectedPaint == ShopSinkCatalog.PaintCrimson, Loc.T("meta.need.wave5", "Reach wave 5"));
            PaintMetaCell(8, Loc.T("meta.paint.violet", "Violet"), MetaUnlocks.Has(unlock, MetaUnlocks.PaintViolet), meta.SelectedPaint == ShopSinkCatalog.PaintViolet, Loc.T("meta.need.violet", "Deep Orbit or the world 2 guardian"));
            PaintMetaCell(9, Loc.T("meta.paint.verdant", "Verdant"), MetaUnlocks.Has(unlock, MetaUnlocks.PaintVerdant), meta.SelectedPaint == ShopSinkCatalog.PaintVerdant, Loc.T("meta.need.verdant", "Far Drift or an extra-life streak"));
            PaintMetaCell(10, Loc.T("meta.paint.chrome", "Chrome"), MetaUnlocks.Has(unlock, MetaUnlocks.PaintChrome), meta.SelectedPaint == ShopSinkCatalog.PaintChrome, Loc.T("meta.need.chrome", "Clear wave 35 on Hard"));
            PaintMetaCell(11, Loc.T("meta.trail.magenta", "Magenta"), MetaUnlocks.Has(unlock, MetaUnlocks.TrailMagenta), meta.SelectedTrail == ShopSinkCatalog.TrailMagenta, Loc.T("meta.need.violet", "Deep Orbit or the world 2 guardian"));
            PaintMetaCell(12, Loc.T("meta.trail.white", "White Ion"), MetaUnlocks.Has(unlock, MetaUnlocks.TrailWhiteIon), meta.SelectedTrail == ShopSinkCatalog.TrailWhiteIon, Loc.T("meta.need.chrome", "Clear wave 35 on Hard"));
            RefreshShipThumbs();
        }

        private void FitShipThumbs()
        {
            if (_shipThumbs == null)
            {
                return;
            }

            for (int index = 0; index < _shipThumbs.Length; index++)
            {
                if (_shipThumbs[index] != null)
                {
                    _shipThumbs[index].FitPortrait();
                }
            }
        }

        private void RefreshShipThumbs()
        {
            FitShipThumbs();
            PresentShipThumb(0, ShipCatalog.Arrow);
            PresentShipThumb(1, ShipCatalog.Dart);
            PresentShipThumb(2, ShipCatalog.Anvil);
        }

        private void PresentShipThumb(int index, int shipId)
        {
            if (_shipThumbs == null || index < 0 || index >= _shipThumbs.Length)
            {
                return;
            }

            MetaShipThumb thumb = _shipThumbs[index];
            bool shown = thumb != null && thumb.Show(shipId);
            if (thumb != null && thumb.Portrait != null)
            {
                thumb.Portrait.enabled = shown;
            }

            if (_shipMissing == null || index >= _shipMissing.Length || _shipMissing[index] == null)
            {
                return;
            }

            _shipMissing[index].text = Loc.T("meta.missing", "Model missing");
            _shipMissing[index].gameObject.SetActive(!shown);
        }

        private void PaintMetaCell(int index, string title, bool open, bool equipped, string lockedLine)
        {
            if (_metaCells == null || index < 0 || index >= _metaCells.Length)
            {
                return;
            }

            Button cell = _metaCells[index];
            Text label = _metaCellLabels[index];
            if (cell == null || label == null)
            {
                return;
            }

            bool focused = _metaOpen && _metaFocus == index;
            ShopTileState state = ShopTileState.Normal;
            if (!open)
            {
                state = ShopTileState.Locked;
            }
            else if (equipped || focused)
            {
                state = ShopTileState.Equipped;
            }

            Image plate = cell.targetGraphic as Image;
            if (plate != null)
            {
                plate.color = ShopTileChrome.Fill(state);
            }

            label.color = ShopTileChrome.Text(state);
            if (open || string.IsNullOrEmpty(lockedLine))
            {
                label.text = title;
            }
            else
            {
                // Locked wing tiles keep the ship name and the requirement
                // on the label band under the portrait (0.02–0.42).
                label.text = title + "\n" + lockedLine;
            }

            cell.interactable = open || index == 3;
            UiTheme.PlaceShopFocus(cell.gameObject, label, focused || (open && equipped));
        }

        private string AppendMetaSummary(string stats)
        {
            if (_game == null)
            {
                return stats;
            }

            string unlock = RunSummary.UnlockLine(_game.PendingUnlockBits);
            string debt = RunSummary.DebtLine(_game.StartWeaponDebt);
            if (!string.IsNullOrEmpty(unlock))
            {
                stats += "  ·  " + unlock;
            }

            if (!string.IsNullOrEmpty(debt))
            {
                stats += "  ·  " + debt;
            }

            return stats;
        }
    }
}
