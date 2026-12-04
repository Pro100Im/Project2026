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
    public class UnitsPanel : MonoBehaviour
    {
        private const int SlotCount = UnitRoster.SlotCount;
        private const string EmptyClass = "equipment-slot--empty";

        private GameScreen _gameScreen;

        private readonly Button[] _buttons = new Button[SlotCount];
        private readonly Image[] _icons = new Image[SlotCount];
        private readonly Action[] _clicks = new Action[SlotCount];
        // The icon each slot shows; null is the empty frame, which is also how the UXML starts.
        private readonly Sprite[] _shown = new Sprite[SlotCount];

        private IGroup<GameEntity> _slots;
        private readonly List<GameEntity> _slotBuffer = new(4);

        [Inject]
        public void Construct(GameScreen gameScreen)
        {
            _gameScreen = gameScreen;
        }

        private void Start()
        {
            for (var i = 0; i < SlotCount; i++)
            {
                var button = _gameScreen.GetButton($"UnitButton{i + 1}");
                _buttons[i] = button;
                _icons[i] = button.Q<Image>("Icon");

                var slot = i;
                _clicks[i] = () => Spawn(slot);
                button.clickable.clicked += _clicks[i];
            }

            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.UnitSlot);
        }

        private void Update()
        {
            for (var i = 0; i < SlotCount; i++)
                Apply(i);
        }

        private void Apply(int index)
        {
            var icon = _icons[index];

            if (icon == null)
                return;

            Sprite sprite = null;

            if (TryGetSlot(index, out var slot) && slot.isUnitSlotAvailable && slot.hasUnitIcon)
                sprite = slot.unitIcon.Value;

            if (_shown[index] == sprite)
                return;

            _shown[index] = sprite;
            _buttons[index].EnableInClassList(EmptyClass, sprite == null);
            icon.style.backgroundImage = sprite != null
                ? new StyleBackground(sprite)
                : new StyleBackground(StyleKeyword.None);
        }

        private void Spawn(int index)
        {
            if (!TryGetSlot(index, out var slot) || !slot.isUnitSlotAvailable)
                return;

            RequestSpawn(index);
        }

        private bool TryGetSlot(int index, out GameEntity slot)
        {
            slot = null;

            if (_slots == null)
                return false;

            var slots = _slots.GetEntities(_slotBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].unitSlot.Value != index)
                    continue;

                slot = slots[i];
                return true;
            }

            return false;
        }

        private static void RequestSpawn(int slot)
        {
            var entity = CreateGameEntity.Empty();
            entity.AddSpawnSlot(slot);
            entity.isSpawnRequsted = true;
            entity.isPlayer = true;
        }

        private void OnDestroy()
        {
            for (var i = 0; i < _buttons.Length; i++)
            {
                if (_buttons[i] == null || _clicks[i] == null)
                    continue;

                _buttons[i].clickable.clicked -= _clicks[i];
            }
        }
    }
}
