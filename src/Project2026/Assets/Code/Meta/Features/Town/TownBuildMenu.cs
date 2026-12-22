using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Features.Town;
using Code.Game.StaticData.Configs;
using Cysharp.Threading.Tasks;
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Town
{
    public class TownBuildMenu : MonoBehaviour
    {
        private const string BuiltClass = "build-card--built";
        private const string AvailableClass = "build-card--available";
        private const string UnaffordableClass = "build-card--unaffordable";
        private const string LockedClass = "build-card--locked";
        private const string HiddenClass = "build-card__hidden";
        private const string ColumnClass = "build-column";
        private const string LinkBuiltClass = "build-card__link--built";

        [SerializeField] private TownScreen _townScreen;
        [SerializeField] private VisualTreeAsset _slotTemplate;

        private UIService _uIService;

        private VisualElement _menu;
        private VisualElement _grid;
        private Button _closeButton;

        private readonly Dictionary<BuildingType, List<Slot>> _slots = new(16);

        // One column per building, its levels top to bottom.
        private readonly Dictionary<BuildingType, VisualElement> _columns = new(16);

        // Building types of the grid's columns, in the grid's order.
        private readonly List<int> _columnOrder = new(16);

        private int _visibilityVersion;

        [Inject]
        public void Construct(UIService uIService)
        {
            _uIService = uIService;
        }

        private void Start()
        {
            _menu = _townScreen.GetVisualElement("TownBuildMenu");
            _grid = _townScreen.GetVisualElement("TownBuildGrid");
            _closeButton = _townScreen.GetButton("TownBuildCloseButton");

            _closeButton.clickable.clicked += CloseRequest;

            // The cards fill the window, so it has to scroll by dragging them too.
            _menu.Q<ScrollView>("TownBuildScroll").AddManipulator(new ScrollDragManipulator());

            var types = (BuildingType[])Enum.GetValues(typeof(BuildingType));

            for (var i = 0; i < types.Length; i++)
                _slots[types[i]] = new List<Slot>(4);

            _menu.style.display = DisplayStyle.None;
            _uIService.Hide(_menu).Forget();
        }

        public void Show()
        {
            _visibilityVersion++;

            _menu.style.display = DisplayStyle.Flex;
            _uIService.Show(_menu).Forget();
        }

        public void Hide()
        {
            HideAsync(++_visibilityVersion).Forget();
        }

        /// <param name="missing">Title of the building level to build first; null or empty when nothing is missing.</param>
        public void SetSlot(
            BuildingType type,
            int levelIndex,
            TownBuildingLevelData data,
            TownBuildSlotState state,
            string missing)
        {
            var slot = GetOrCreateSlot(type, levelIndex, data);

            // Rendered on every change of the stock while the menu is open; nothing to do unless the slot changed.
            if (slot.HasState && slot.State == state && slot.Missing == missing)
                return;

            slot.HasState = true;
            slot.State = state;
            slot.Missing = missing;

            var showCost = slot.HasCost
                && (state == TownBuildSlotState.Available || state == TownBuildSlotState.Unaffordable);

            slot.StateLabel.text = string.IsNullOrEmpty(missing)
                ? GetStateText(state)
                : $"NEED {missing.ToUpperInvariant()}";
            slot.StateLabel.EnableInClassList(HiddenClass, showCost);
            slot.CostRow.EnableInClassList(HiddenClass, !showCost);

            slot.Button.EnableInClassList(BuiltClass, state == TownBuildSlotState.Built);
            slot.Button.EnableInClassList(AvailableClass, state == TownBuildSlotState.Available);
            slot.Button.EnableInClassList(UnaffordableClass, state == TownBuildSlotState.Unaffordable);
            slot.Button.EnableInClassList(LockedClass, state == TownBuildSlotState.Locked);
            slot.Button.SetEnabled(state == TownBuildSlotState.Available);
            slot.Link.EnableInClassList(LinkBuiltClass, state == TownBuildSlotState.Built);
        }

        private async UniTaskVoid HideAsync(int version)
        {
            await _uIService.Hide(_menu);

            if (version == _visibilityVersion)
                _menu.style.display = DisplayStyle.None;
        }

        private Slot GetOrCreateSlot(BuildingType type, int levelIndex, TownBuildingLevelData data)
        {
            var slots = _slots[type];

            while (slots.Count <= levelIndex)
                slots.Add(null);

            if (slots[levelIndex] != null)
                return slots[levelIndex];

            var root = _slotTemplate.Instantiate();
            root.pickingMode = PickingMode.Ignore;

            var slot = new Slot(
                root.Q<Button>("Slot"),
                root.Q<Label>("State"),
                root.Q<VisualElement>("Cost"),
                root.Q<VisualElement>("Link"));

            // Icon, title and cost come from the config and never change.
            root.Q<Image>("Icon").sprite = data.Icon;
            root.Q<Label>("Title").text = data.Title.ToUpperInvariant();
            slot.HasCost = FillCost(slot.CostRow, data.Cost);

            slot.Button.clickable.clicked += () => BuildRequest(type);

            // The link comes from the previous level, so the first one has none.
            slot.Link.EnableInClassList(HiddenClass, levelIndex == 0);

            var index = 0;

            for (var i = 0; i < levelIndex; i++)
            {
                if (slots[i] != null)
                    index++;
            }

            GetOrCreateColumn(type).Insert(index, root);

            slots[levelIndex] = slot;
            return slot;
        }

        private VisualElement GetOrCreateColumn(BuildingType type)
        {
            if (_columns.TryGetValue(type, out var column))
                return column;

            column = new VisualElement { pickingMode = PickingMode.Ignore };
            column.AddToClassList(ColumnClass);

            var key = (int)type;
            var index = 0;

            while (index < _columnOrder.Count && _columnOrder[index] < key)
                index++;

            _columnOrder.Insert(index, key);
            _grid.Insert(index, column);

            _columns[type] = column;
            return column;
        }

        private static bool FillCost(VisualElement row, in TownCost cost)
        {
            AddCost(row, cost.Wood, "res-wood");
            AddCost(row, cost.Stone, "res-stone");
            AddCost(row, cost.Crystal, "res-crystal");
            AddCost(row, cost.Knowledge, "res-knowledge");
            AddCost(row, cost.Gold, "res-gold");

            return !cost.IsFree;
        }

        private static void AddCost(VisualElement row, int amount, string iconClass)
        {
            if (amount <= 0)
                return;

            var icon = new VisualElement { pickingMode = PickingMode.Ignore };
            icon.AddToClassList("build-card__cost-icon");
            icon.AddToClassList(iconClass);

            var value = new Label(NumberStrings.Get(amount)) { pickingMode = PickingMode.Ignore };
            value.AddToClassList("commonText");
            value.AddToClassList("build-card__cost-value");

            row.Add(icon);
            row.Add(value);
        }

        private static string GetStateText(TownBuildSlotState state) =>
            state switch
            {
                TownBuildSlotState.Built => "BUILT",
                TownBuildSlotState.Available => "BUILD",
                TownBuildSlotState.Unaffordable => "BUILD",
                _ => "LOCKED"
            };

        private void BuildRequest(BuildingType type)
        {
            var request = CreateInputEntity.Empty();
            request.AddTownBuildRequested(type);
            request.isInput = true;
        }

        private void CloseRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isTownBuildMenuCloseRequested = true;
            request.isInput = true;
        }

        private void OnDestroy()
        {
            if (_closeButton != null)
                _closeButton.clickable.clicked -= CloseRequest;
        }

        private sealed class Slot
        {
            public readonly Button Button;
            public readonly Label StateLabel;
            public readonly VisualElement CostRow;
            public readonly VisualElement Link;

            public bool HasCost;
            public bool HasState;
            public TownBuildSlotState State;
            public string Missing;

            public Slot(Button button, Label stateLabel, VisualElement costRow, VisualElement link)
            {
                Link = link;
                Button = button;
                StateLabel = stateLabel;
                CostRow = costRow;
            }
        }
    }
}
