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
    // Shows the equipped ability slots and sends a select request for the clicked one.
    public class SpellsPanel : MonoBehaviour
    {
        private const int SlotCount = AbilityRoster.SlotCount;
        private const string EmptyClass = "hud-slot--empty";
        private const string UnaffordableClass = "hud-slot--unaffordable";
        private const string CooldownClass = "hud-slot--cooldown";
        private const string SelectedClass = "hud-slot--selected";

        private GameScreen _gameScreen;
        private AbilityRoster _roster;
        private VisualElement _root;
        private VisualElement _spellButtons;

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
        private readonly bool[] _selected = new bool[SlotCount];

        private IGroup<GameEntity> _slots;
        // The spell being aimed; it carries the slot it was picked from.
        private IGroup<GameEntity> _targeting;
        private readonly List<GameEntity> _targetingBuffer = new(2);
        private IGroup<MetaEntity> _exchequer;
        private readonly List<GameEntity> _slotBuffer = new(4);

        [Inject]
        public void Construct(GameScreen gameScreen, AbilityRoster roster)
        {
            _gameScreen = gameScreen;
            _roster = roster;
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
                _prices[i] = button.Q<Label>("PriceValue");
                _shownPrice[i] = -1;
                _cooldowns[i] = button.Q<CooldownSweepElement>("Cooldown");

                var slot = i;
                _clicks[i] = () => Select(slot);
                button.clickable.clicked += _clicks[i];
            }

            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.AbilitySlot);
            _targeting = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityTargeting,
                    GameMatcher.AbilitySelectSlot)
                .NoneOf(GameMatcher.Destructed));
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerManaCapacity));
            _root.RegisterCallback<PointerDownEvent>(OnRootPointerDown, TrickleDown.TrickleDown);
        }

        private void Update()
        {
            var exchequer = _exchequer?.GetSingleEntity();

            var selectedSlot = GetSelectedSlot();

            for (var i = 0; i < SlotCount; i++)
                Apply(i, exchequer, selectedSlot);
        }

        // The slot of the spell being aimed, or -1 when nothing is aimed.
        private int GetSelectedSlot()
        {
            if (_targeting == null)
                return -1;

            var targeting = _targeting.GetEntities(_targetingBuffer);

            return targeting.Count > 0 ? targeting[0].abilitySelectSlot.Value : -1;
        }

        private void Apply(int index, MetaEntity exchequer, int selectedSlot)
        {
            var button = _buttons[index];
            var icon = _icons[index];

            if (button == null || icon == null)
                return;

            var selected = index == selectedSlot;

            if (_selected[index] != selected)
            {
                _selected[index] = selected;
                button.EnableInClassList(SelectedClass, selected);
            }

            var available = TryGetSlot(index, out var slot) && slot.isAbilitySlotAvailable;
            var sprite = available && slot.hasAbilityIcon ? slot.abilityIcon.Value : null;

            // The price under the slot; without enough mana it is red and the slot can't be picked.
            var price = available && slot.hasAbilityManaPrice ? slot.abilityManaPrice.Value : 0;

            if (_shownPrice[index] != price && _prices[index] != null)
            {
                _shownPrice[index] = price;
                _prices[index].text = NumberStrings.Get(price);
            }

            var unaffordable = available && !exchequer.CanAffordMana(price);

            if (_unaffordable[index] != unaffordable)
            {
                _unaffordable[index] = unaffordable;
                button.EnableInClassList(UnaffordableClass, unaffordable);
            }

            var recharging = ApplyCooldown(index, available && slot.IsOnCooldown() ? slot.cooldown.Value : 0f);
            var enabled = available && !unaffordable && !recharging;

            if (_enabled[index] != enabled)
            {
                _enabled[index] = enabled;
                button.SetEnabled(enabled);
            }

            if (_shown[index] == sprite)
                return;

            _shown[index] = sprite;
            button.EnableInClassList(EmptyClass, sprite == null);
            icon.style.backgroundImage = sprite != null
                ? new StyleBackground(sprite)
                : new StyleBackground(StyleKeyword.None);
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
