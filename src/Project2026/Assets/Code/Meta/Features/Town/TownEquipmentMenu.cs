using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Features.Town;
using Code.Game.StaticData.Configs;
using Cysharp.Threading.Tasks;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Town
{
    // Passive view: three unit slots, three magic slots and a picker note that appears to the left of the panel.
    // Which slot is selected lives in ECS (TownEquipmentSelectedSlot); this class only renders it and sends requests.
    public class TownEquipmentMenu : MonoBehaviour
    {
        private const string RowClass = "equipment-row";
        private const string UnitClass = "equipment-slot--unit";
        private const string MagicClass = "equipment-slot--magic";
        private const string EmptyClass = "equipment-slot--empty";
        private const string SelectedClass = "equipment-slot--selected";
        private const string PickerOpenClass = "equipment-stage--picker-open";

        [SerializeField] private TownScreen _townScreen;

        private UIService _uIService;

        private VisualElement _menu;
        private VisualElement _stage;
        private Label _pickerTitle;
        private ScrollView _pickerList;
        private VisualElement _pickerRows;
        private Button _closeButton;

        private readonly Slot[] _unitSlots = new Slot[UnitRoster.SlotCount];
        private readonly Slot[] _abilitySlots = new Slot[AbilityRoster.SlotCount];
        private readonly List<Slot> _cells = new(8);
        private readonly List<int> _cellIds = new(8);

        private bool _pickerOpen;
        private EquipmentSection _section;
        private int _selectedSlot = -1;
        private EquipmentSection _pickerSection;
        private string _pickerTitleSource;
        private int _visibilityVersion;

        [Inject]
        public void Construct(UIService uIService)
        {
            _uIService = uIService;
        }

        private void Start()
        {
            _menu = _townScreen.GetVisualElement("TownEquipmentMenu");
            _stage = _townScreen.GetVisualElement("EquipmentStage");
            _pickerTitle = _townScreen.GetLabel("EquipmentPickerTitle");
            _pickerList = _menu.Q<ScrollView>("EquipmentPickerList");
            _pickerList.AddManipulator(new ScrollDragManipulator());
            _pickerRows = _pickerList.Q<VisualElement>("EquipmentPickerRows");
            _closeButton = _townScreen.GetButton("TownEquipmentCloseButton");

            for (var i = 0; i < _unitSlots.Length; i++)
                _unitSlots[i] = BindSlot($"EquipmentSlot{i}", EquipmentSection.Units, i);

            for (var i = 0; i < _abilitySlots.Length; i++)
                _abilitySlots[i] = BindSlot($"AbilitySlot{i}", EquipmentSection.Abilities, i);

            _closeButton.clickable.clicked += CloseRequest;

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
            SetSelection(false, default, -1);
            HideAsync(++_visibilityVersion).Forget();
        }

        public void SetUnitSlot(int index, Sprite icon, string title, bool assigned)
        {
            if (index < 0 || index >= _unitSlots.Length || _unitSlots[index] == null)
                return;

            _unitSlots[index].Set(icon, title, assigned);
        }

        public void SetAbilitySlot(int index, Sprite icon, string title, bool assigned)
        {
            if (index < 0 || index >= _abilitySlots.Length || _abilitySlots[index] == null)
                return;

            _abilitySlots[index].Set(icon, title, assigned);
        }

        public void SetSelection(bool open, EquipmentSection section, int slot)
        {
            if (_stage == null)
                return;

            if (_pickerOpen == open && (!open || (_section == section && _selectedSlot == slot)))
                return;

            // Another list starts from its top; another slot of the same section keeps the position.
            if (open && (!_pickerOpen || _section != section))
                _pickerList.scrollOffset = Vector2.zero;

            _pickerOpen = open;
            _section = section;
            _selectedSlot = open ? slot : -1;

            _stage.EnableInClassList(PickerOpenClass, open);

            for (var i = 0; i < _unitSlots.Length; i++)
                _unitSlots[i]?.Button.EnableInClassList(SelectedClass, open && section == EquipmentSection.Units && i == slot);

            for (var i = 0; i < _abilitySlots.Length; i++)
                _abilitySlots[i]?.Button.EnableInClassList(SelectedClass, open && section == EquipmentSection.Abilities && i == slot);
        }

        // The first cell is always "empty" (takes the item off the slot), the choices follow it.
        public void SetPicker(EquipmentSection section, string title, string emptyTitle, List<EquipmentChoice> choices)
        {
            if (_pickerList == null)
                return;

            if (!ReferenceEquals(_pickerTitleSource, title))
            {
                _pickerTitleSource = title;
                _pickerTitle.text = title?.ToUpperInvariant();
            }

            var count = choices.Count + 1;
            var sectionChanged = _pickerSection != section || _cells.Count == 0;
            _pickerSection = section;

            while (_cells.Count < count)
            {
                _cells.Add(CreateCell(_cells.Count));
                sectionChanged = true;
            }

            _cellIds.Clear();

            for (var i = 0; i < _cells.Count; i++)
            {
                var cell = _cells[i];
                var visible = i < count;
                cell.SetVisible(visible);

                if (sectionChanged)
                {
                    cell.Button.EnableInClassList(UnitClass, section == EquipmentSection.Units);
                    cell.Button.EnableInClassList(MagicClass, section == EquipmentSection.Abilities);
                }

                if (!visible)
                    continue;

                if (i == 0)
                {
                    cell.Set(null, emptyTitle, false);
                    continue;
                }

                var choice = choices[i - 1];
                _cellIds.Add(choice.Id);
                cell.Set(choice.Icon, choice.Title, true);
            }
        }

        private Slot BindSlot(string name, EquipmentSection section, int index)
        {
            var button = _townScreen.GetButton(name);
            button.clickable.clicked += () => SelectRequest(section, index);
            return new Slot(button, button.Q<Image>("Icon"), button.Q<Label>("Title"));
        }

        private Slot CreateCell(int index)
        {
            var button = new Button();
            button.AddToClassList("plain-btn");
            button.AddToClassList(RowClass);

            var chrome = new VisualElement { pickingMode = PickingMode.Ignore };
            chrome.AddToClassList("chrome");

            var icon = new Image { name = "Icon", pickingMode = PickingMode.Ignore };
            icon.AddToClassList("equipment-row__icon");

            var title = new Label { name = "Title", pickingMode = PickingMode.Ignore };
            title.AddToClassList("paperText");
            title.AddToClassList("equipment-row__title");

            button.Add(chrome);
            button.Add(icon);
            button.Add(title);
            button.clickable.clicked += () => Pick(index);
            _pickerRows.Add(button);

            return new Slot(button, icon, title);
        }

        private void Pick(int cell)
        {
            if (!_pickerOpen || _selectedSlot < 0)
                return;

            var request = CreateInputEntity.Empty();

            if (cell == 0)
            {
                if (_section == EquipmentSection.Units)
                    request.AddTownEquipmentClearRequested(_selectedSlot);
                else
                    request.AddTownEquipmentAbilityClearRequested(_selectedSlot);
            }
            else
            {
                var id = _cellIds[cell - 1];

                if (_section == EquipmentSection.Units)
                    request.AddTownEquipmentAssignRequested(_selectedSlot, (UnitKind)id);
                else
                    request.AddTownEquipmentAbilityAssignRequested(_selectedSlot, (AbilityKind)id);
            }

            request.isInput = true;
        }

        private static void SelectRequest(EquipmentSection section, int slot)
        {
            var request = CreateInputEntity.Empty();
            request.AddTownEquipmentSlotSelectRequested(section, slot);
            request.isInput = true;
        }

        private void CloseRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isTownEquipmentMenuCloseRequested = true;
            request.isInput = true;
        }

        private async UniTaskVoid HideAsync(int version)
        {
            await _uIService.Hide(_menu);

            if (version == _visibilityVersion)
                _menu.style.display = DisplayStyle.None;
        }

        private void OnDestroy()
        {
            if (_closeButton != null)
                _closeButton.clickable.clicked -= CloseRequest;
        }

        public readonly struct EquipmentChoice
        {
            public EquipmentChoice(int id, Sprite icon, string title)
            {
                Id = id;
                Icon = icon;
                Title = title;
            }

            // UnitKind or AbilityKind, depending on the section the picker is opened for.
            public int Id { get; }
            public Sprite Icon { get; }
            public string Title { get; }
        }

        private sealed class Slot
        {
            public readonly Button Button;

            private readonly Image _icon;
            private readonly Label _title;
            private Sprite _sprite;
            private string _text;
            private bool _assigned;
            private bool _visible = true;
            private bool _initialized;

            public Slot(Button button, Image icon, Label title)
            {
                Button = button;
                _icon = icon;
                _title = title;
            }

            public void Set(Sprite sprite, string text, bool assigned)
            {
                if (_initialized && _sprite == sprite && _text == text && _assigned == assigned)
                    return;

                _initialized = true;
                _sprite = sprite;
                _text = text;
                _assigned = assigned;

                _icon.sprite = sprite;
                _title.text = text?.ToUpperInvariant();
                Button.EnableInClassList(EmptyClass, !assigned);
            }

            public void SetVisible(bool visible)
            {
                if (_visible == visible)
                    return;

                _visible = visible;
                Button.style.display = visible ? DisplayStyle.Flex : DisplayStyle.None;
            }
        }
    }
}
