using Code.Game.Common.Entity;
using Code.Game.Features.Barrier;
using Code.Game.Features.Level;
using Code.Game.Features.Movement.Systems;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Grows the crystals of a wall spell, one entity per cell of <see cref="BarrierLine"/>. The cast itself is
    /// finished by AbilityCastSystem, which runs next.
    /// </summary>
    public class AbilityBarrierCastSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _casts;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _castsBuffer = new(8);
        private readonly List<int> _cells = new(BarrierLine.MaxLength);

        public AbilityBarrierCastSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _casts = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityCastRequest,
                    GameMatcher.AbilityBarrier,
                    GameMatcher.TargetPoint)
                .NoneOf(GameMatcher.Destructed));

            _maps = gameContext.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var casts = _casts.GetEntities(_castsBuffer);

            for (var i = 0; i < casts.Count; i++)
            {
                var barrier = casts[i].abilityBarrier;

                BarrierLine.Collect(arena, casts[i].targetPoint.Value, barrier.Length, _cells);

                for (var j = 0; j < _cells.Count; j++)
                    Spawn(arena, barrier.Config, _cells[j]);
            }
        }

        private static void Spawn(LevelArena arena, StaticData.Configs.EntityConfig config, int cell)
        {
            var entity = CreateGameEntity.Empty();
            var center = arena.CellCenter(cell);

            // Depth of a unit standing in the middle of the cell, so the crystal sorts with the units.
            entity.AddSpawnPosition(new Vector3(center.x, center.y, InterpolateUnitViewSystem.SortHeight));
            entity.AddCurrentCell(arena.CellOf(cell));

            foreach (var property in config.Properties)
                property.Apply(entity);
        }
    }
}
