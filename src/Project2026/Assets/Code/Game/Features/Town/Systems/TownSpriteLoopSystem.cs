using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    /// <summary>
    /// Loops the frames of SpriteLoop on the building's view. Buildings are out of step with each other.
    /// </summary>
    public class TownSpriteLoopSystem : IExecuteSystem
    {
        private const float PhaseStep = 0.37f;

        private readonly ITimeService _timeService;

        private readonly IGroup<TownEntity> _buildings;
        private readonly List<TownEntity> _buildingsBuffer = new(16);

        private float _time;

        public TownSpriteLoopSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _buildings = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.SpriteLoop,
                    TownMatcher.TownView));
        }

        public void Execute()
        {
            _time += _timeService.TownDeltaTime;

            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];
                var loop = building.spriteLoop;
                var frames = loop.Frames;

                // Town entities have no Id, the creation index only spreads the phases.
                var phase = building.creationIndex * PhaseStep % 1f;
                var index = (int)((_time * loop.Fps) + (phase * frames.Length));

                building.townView.Value.SetFrame(frames[index % frames.Length]);
            }
        }
    }
}
