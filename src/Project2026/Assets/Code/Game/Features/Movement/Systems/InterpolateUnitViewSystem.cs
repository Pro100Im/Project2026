using Code.Game.Features.Level;
using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Movement.Systems
{
    /// <summary>
    /// Runs every rendered frame: places unit views between the previous and the current simulation position,
    /// so movement is smooth at any frame rate although the simulation ticks at a fixed step.
    /// The drawing order follows the height of a unit with a dead zone, otherwise neighbours in a crowd that push
    /// each other up and down would flicker. The difference goes into z: the sort axis of Renderer2D counts y + z.
    /// The height is taken at the feet, not at the sprite center: tall and flat units have different view offsets.
    /// </summary>
    public class InterpolateUnitViewSystem : IExecuteSystem
    {
        private const float SortDeadZone = 0.06f;

        // Height above the feet that units are sorted at, the same for all: the sprite center of a regular 1x1 unit,
        // which the towers, trees and houses of the levels are lined up with.
        public const float SortHeight = 0.3f;

        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<GameEntity> _units;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public InterpolateUnitViewSystem(ITimeService timeService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _timeService = timeService;
            _maps = gameContext.GetGroup(GameMatcher.Arena);

            _units = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.SimSlot,
                    GameMatcher.Transform,
                    GameMatcher.WoldPos));
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var arena = map.arena.Value;
            var alpha = Mathf.Clamp01(_timeService.SimulationAlpha);
            var units = _units.GetEntities(LevelBuffers.Fit(_buffer, arena));

            for (var i = 0; i < units.Count; i++)
            {
                var unit = units[i];
                var slot = unit.simSlot.Value;

                if (arena.UnitAlive[slot] == 0)
                    continue;

                var ground = Vector2.LerpUnclamped(arena.UnitPrevPos[slot], arena.UnitPos[slot], alpha);
                var position = ground + arena.UnitViewOffset[slot];
                var height = ground.y + SortHeight;

                var sortY = Mathf.Clamp(arena.UnitSortY[slot], height - SortDeadZone, height + SortDeadZone);
                arena.UnitSortY[slot] = sortY;

                unit.transform.Value.position = new Vector3(position.x, position.y, sortY - position.y);
            }
        }
    }
}
