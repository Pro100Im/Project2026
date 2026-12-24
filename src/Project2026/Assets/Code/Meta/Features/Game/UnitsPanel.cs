using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Game.Features.Cooldown;
using Code.Game.Features.Exchequer;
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
        private const string EmptyClass = "hud-slot--empty";
        private const string UnaffordableClass = "hud-slot--unaffordable";
        private const string CooldownClass = "hud-slot--cooldown";

        private GameScreen _gameScreen;
        private UnitRoster _roster;

        private readonly Button[] _buttons = new Button[SlotCount];
        private readonly Image[] _icons = new Image[SlotCount];
        private readonly Action[] _clicks = new Action[SlotCount];
        // The icon each slot shows; null is the empty frame, which is also how the UXML starts.
        private readonly Sprite[] _shown = new Sprite[SlotCount];
        private readonly Label[] _prices = new Label[SlotCount];
        private readonly int[] _shownPrice = new int[SlotCount];
        private readonly bool[] _unaffordable = new bool[SlotCount];
        private readonly CooldownSweepElement[] _cooldowns = new CooldownSweepElement[SlotCount];
        private readonly bool[] _recharging = new bool[SlotCount];
        private readonly bool[] _enabled = new bool[SlotCount];

        private IGroup<GameEntity> _slots;
        private IGroup<MetaEntity> _exchequer;
        private readonly List<GameEntity> _slotBuffer = new(4);

        [Inject]
        public void Construct(GameScreen gameScreen, UnitRoster roster)
        {
            _gameScreen = gameScreen;
            _roster = roster;
        }

        private void Start()
        {
            for (var i = 0; i < SlotCount; i++)
            {
                var button = _gameScreen.GetButton($"UnitButton{i + 1}");
                _buttons[i] = button;
                _icons[i] = button.Q<Image>("Icon");
                _prices[i] = button.Q<Label>("PriceValue");
                _shownPrice[i] = -1;
                _cooldowns[i] = button.Q<CooldownSweepElement>("Cooldown");
                _enabled[i] = true;

                var slot = i;
                _clicks[i] = () => Spawn(slot);
                button.clickable.clicked += _clicks[i];
            }

            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.UnitSlot);
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerMealCapacity));
        }

        private void Update()
        {
            var exchequer = _exchequer?.GetSingleEntity();

            for (var i = 0; i < SlotCount; i++)
            {
                Apply(i);
                ApplyState(i, exchequer);
            }
        }

        // The price under the slot; without enough meal it is red and the slot can't be clicked, like a spell without mana.
        // A recharging slot can't be clicked either. The spawn system makes the same checks for the hotkeys.
        private void ApplyState(int index, MetaEntity exchequer)
        {
            var price = TryGetSlot(index, out var slot) && slot.hasUnitSlotPrice ? slot.unitSlotPrice.Value : 0;

            if (_shownPrice[index] != price && _prices[index] != null)
            {
                _shownPrice[index] = price;
                _prices[index].text = NumberStrings.Get(price);
            }

            var unaffordable = !exchequer.CanAffordMeal(price);

            if (_unaffordable[index] != unaffordable)
            {
                _unaffordable[index] = unaffordable;
                _buttons[index].EnableInClassList(UnaffordableClass, unaffordable);
            }

            var left = slot != null && slot.isUnitSlotAvailable && slot.IsOnCooldown() ? slot.cooldown.Value : 0f;
            var recharging = ApplyCooldown(index, left);
            var enabled = !unaffordable && !recharging;

            if (_enabled[index] == enabled)
                return;

            _enabled[index] = enabled;
            _buttons[index].SetEnabled(enabled);
        }

        // Turns the dark sweep over the slot. True while the slot recharges.
        private bool ApplyCooldown(int index, float left)
        {
            var recharging = left > 0f;

            if (_recharging[index] != recharging)
            {
                _recharging[index] = recharging;
                _buttons[index].EnableInClassList(CooldownClass, recharging);
            }

            var full = _roster.SlotCooldown;
            _cooldowns[index]?.SetLeft(recharging && full > 0f ? left / full : 0f);

            return recharging;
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
