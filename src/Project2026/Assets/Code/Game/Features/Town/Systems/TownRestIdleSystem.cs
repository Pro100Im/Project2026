using Code.Game.Common.Random;
using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    /// <summary>
    /// Plays the rare idle animations: a long random pause on the static sprite, then the frames once.
    /// </summary>
    public class TownRestIdleSystem : IExecuteSystem
    {
        private readonly ITimeService _time;
        private readonly IRandomService _random;

        private readonly IGroup<TownEntity> _buildings;
        private readonly List<TownEntity> _buildingsBuffer = new(16);

        public TownRestIdleSystem(ITimeService time, IRandomService random)
        {
            _time = time;
            _random = random;

            _buildings = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownRestIdleViews,
                    TownMatcher.TownBuildingConfig,
                    TownMatcher.TownView));
        }

        public void Execute()
        {
            var deltaTime = _time.TownDeltaTime;
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];
                var idles = building.townBuildingConfig.Value.RestIdles;
                var view = building.townView.Value;
                var states = building.townRestIdleViews.Value;

                for (var v = 0; v < states.Length; v++)
                {
                    ref var state = ref states[v];

                    if (state.Idle < 0)
                        continue;

                    state.Time += deltaTime;

                    if (state.Time < 0f)
                        continue;

                    var idle = idles[state.Idle];
                    var frame = (int)(state.Time * idle.Fps);

                    if (frame == state.Frame)
                        continue;

                    if (frame < idle.Frames.Length)
                    {
                        state.Frame = frame;
                        view.SetFrame(v, idle.Frames[frame]);
                        continue;
                    }

                    state.Frame = -1;
                    state.Time = -_random.GetGlobalRandom(idle.PauseMin, idle.PauseMax);
                    view.SetFrame(v, view.GetRest(v));
                }
            }
        }
    }
}
