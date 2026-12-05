using Code.Game.Common.Entity;
using Code.Game.Input.Service;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Hotkeys.Systems
{
    // Keyboard shortcuts of the battle HUD. Each key creates the same request its button does.
    public class HudHotkeySystem : IExecuteSystem
    {
        private readonly IInputService _inputService;
        private readonly IGroup<GameEntity> _sessions;
        private readonly IGroup<GameEntity> _unitSlots;
        private readonly IGroup<GameEntity> _abilitySlots;
        private readonly List<GameEntity> _slotBuffer = new(4);

        public HudHotkeySystem(IInputService inputService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _inputService = inputService;
            _sessions = gameContext.GetGroup(GameMatcher.GameSession);
            _unitSlots = gameContext.GetGroup(GameMatcher.UnitSlot);
            _abilitySlots = gameContext.GetGroup(GameMatcher.AbilitySlot);
        }

        public void Execute()
        {
            var session = _sessions.GetSingleEntity();

            if (session == null || session.isForcedPause)
                return;

            if (_inputService.WasPauseClicked())
            {
                var request = CreateInputEntity.Empty();
                request.isPauseRequested = true;
                request.isInput = true;
            }

            // The pause window is open: only the pause key answers.
            if (session.isPause)
                return;

            if (_inputService.WasSpeedPressed())
            {
                var request = CreateInputEntity.Empty();
                request.isGameSpeedToggleRequested = true;
                request.isInput = true;
            }

            if (_inputService.WasStartWavePressed())
                CreateGameEntity.Empty().isWaveStartRequsted = true;

            for (var slot = 0; slot < UnitRoster.SlotCount; slot++)
            {
                if (!_inputService.WasUnitSlotPressed(slot) || !IsUnitSlotAvailable(slot))
                    continue;

                var request = CreateGameEntity.Empty();
                request.AddSpawnSlot(slot);
                request.isSpawnRequsted = true;
                request.isPlayer = true;
            }

            for (var slot = 0; slot < AbilityRoster.SlotCount; slot++)
            {
                if (!_inputService.WasAbilitySlotPressed(slot) || !IsAbilitySlotAvailable(slot))
                    continue;

                var request = CreateGameEntity.Empty();
                request.AddAbilitySelectSlot(slot);
                request.isAbilitySelectRequest = true;
            }
        }

        private bool IsUnitSlotAvailable(int index)
        {
            var slots = _unitSlots.GetEntities(_slotBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].unitSlot.Value == index)
                    return slots[i].isUnitSlotAvailable;
            }

            return false;
        }

        private bool IsAbilitySlotAvailable(int index)
        {
            var slots = _abilitySlots.GetEntities(_slotBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].abilitySlot.Value == index)
                    return slots[i].isAbilitySlotAvailable;
            }

            return false;
        }
    }
}
