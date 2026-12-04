using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Meta.Features.Game
{
    // Shows the equipped ability slots and sends a select request for the clicked one.
    public class SpellsPanel : MonoBehaviour
    {
        private const int SlotCount = AbilityRoster.SlotCount;
        private const string EmptyClass = "equipment-slot--empty";

        private GameScreen _gameScreen;
        private VisualElement _root;
        private VisualElement _spellButtons;

        private readonly Button[] _buttons = new Button[SlotCount];
        private readonly Image[] _icons = new Image[SlotCount];
        private readonly Action[] _clicks = new Action[SlotCount];
        // The icon each slot shows; null is the empty frame, which is also how the UXML starts.
        private readonly Sprite[] _shown = new Sprite[SlotCount];
        private readonly bool[] _enabled = new bool[SlotCount];

        private IGroup<GameEntity> _slots;
        private readonly List<GameEntity> _slotBuffer = new(4);

        [Inject]
        public void Construct(GameScreen gameScreen)
        {
            _gameScreen = gameScreen;
        }

        private void Start()
        {
            _root = _gameScreen.GetRoot();
            _spellButtons = _gameScreen.GetVisualElement("SpellButtons");

            for (var i = 0; i < SlotCount; i++)
            {
                var button = _gameScreen.GetButton($"SpellButton{i + 1}");
                _buttons[i] = button;
                _icons[i] = button.Q<Image>("Icon");
                _enabled[i] = true;

                var slot = i;
                _clicks[i] = () => Select(slot);
                button.clickable.clicked += _clicks[i];
            }

            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.AbilitySlot);
            _root.RegisterCallback<PointerDownEvent>(OnRootPointerDown, TrickleDown.TrickleDown);
        }

        private void Update()
        {
            for (var i = 0; i < SlotCount; i++)
                Apply(i);
        }

        private void Apply(int index)
        {
            var button = _buttons[index];
            var icon = _icons[index];

            if (button == null || icon == null)
                return;

            var available = TryGetSlot(index, out var slot) && slot.isAbilitySlotAvailable;
            var sprite = available && slot.hasAbilityIcon ? slot.abilityIcon.Value : null;

            if (_enabled[index] != available)
            {
                _enabled[index] = available;
                button.SetEnabled(available);
            }

            if (_shown[index] == sprite)
                return;

            _shown[index] = sprite;
            button.EnableInClassList(EmptyClass, sprite == null);
            icon.style.backgroundImage = sprite != null
                ? new StyleBackground(sprite)
                : new StyleBackground(StyleKeyword.None);
        }

        private void Select(int index)
        {
            if (!TryGetSlot(index, out var slot) || !slot.isAbilitySlotAvailable)
                return;

            var request = CreateGameEntity.Empty();
            request.AddAbilitySelectSlot(index);
            request.isAbilitySelectRequest = true;
        }

        private bool TryGetSlot(int index, out GameEntity slot)
        {
            slot = null;

            if (_slots == null)
                return false;

            var slots = _slots.GetEntities(_slotBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].abilitySlot.Value != index)
                    continue;

                slot = slots[i];
                return true;
            }

            return false;
        }

        private void OnRootPointerDown(PointerDownEvent evt)
        {
            var element = evt.target as VisualElement;

            if (element == null)
                return;

            var button = element as Button ?? element.GetFirstAncestorOfType<Button>();

            if (button == null)
                return;

            if (_spellButtons != null && _spellButtons.Contains(button))
                return;

            var request = CreateGameEntity.Empty();
            request.isAbilityCancelRequest = true;
        }

        private void OnDestroy()
        {
            for (var i = 0; i < _buttons.Length; i++)
            {
                if (_buttons[i] == null || _clicks[i] == null)
                    continue;

                _buttons[i].clickable.clicked -= _clicks[i];
            }

            if (_root != null)
                _root.UnregisterCallback<PointerDownEvent>(OnRootPointerDown, TrickleDown.TrickleDown);
        }
    }
}
