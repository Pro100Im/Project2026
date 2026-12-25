using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Target.Systems
{
    public class AssignSurroundSlotSystem : IExecuteSystem
    {
        private readonly TargetService _targetService;

        private readonly IGroup<GameEntity> _units;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public AssignSurroundSlotSystem(TargetService targetService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _targetService = targetService;

            _units = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.GridMovement,
                    GameMatcher.CurrentCell,
                    GameMatcher.Transform,
                    GameMatcher.Id,
                    GameMatcher.Team,
                    GameMatcher.Range,
                    GameMatcher.UnitSize,
                    GameMatcher.MovementAvailable,
                    GameMatcher.TargetId)
                .NoneOf(
                    GameMatcher.SurroundSlot,
                    GameMatcher.Dead));

            _maps = gameContext.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null)
                return;

            var arena = mapEntity.arena.Value;
            var units = _units.GetEntities(LevelBuffers.Fit(_buffer, arena));

            for (var i = 0; i < units.Count; i++)
            {
                var unit = units[i];
                var targetId = unit.targetId.Value;
                var target = GetGameEntityById.Get(targetId);

                if (target == null
                    || target.isDead
                    || !target.hasCurrentCell
                    || !target.isTargetable
                    || target.team.Value == unit.team.Value)
                    continue;

                TargetService.GetFootprint(target, out var minX, out var minY, out var maxX, out var maxY);

                if (!_targetService.TryPickSurroundSlot(
                        unit.currentCell.Value,
                        target,
                        minX,
                        minY,
                        maxX,
                        maxY,
                        unit.range.Value,
                        unit.unitSize.Value,
                        unit.id.Value,
                        arena,
                        out var slot,
                        unit.isRangeAttack,
                        holdFirePosition: unit.isRangeAttack,
                        shooter: unit.isRangeAttack ? unit : null))
                    continue;

                arena.ClaimSurround(slot, unit.id.Value);
                unit.AddSurroundSlot(slot);
                unit.AddSurroundTargetId(targetId);
            }
        }
    }
}
