using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Citizens.Systems
{
    /// <summary>Draws citizens: place, side and the frame of what they are doing, out of step with each other.</summary>
    public class TownCitizenAnimationSystem : IExecuteSystem
    {
        private const float PhaseStep = 0.37f;

        private readonly TownCitizensConfig _config;
        private readonly ITimeService _timeService;

        private readonly IGroup<TownEntity> _citizens;
        private readonly List<TownEntity> _citizensBuffer = new(16);

        private float _time;

        public TownCitizenAnimationSystem(TownCitizensConfig config, ITimeService timeService)
        {
            _config = config;
            _timeService = timeService;

            _citizens = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownCitizen,
                    TownMatcher.TownCitizenView));
        }

        public void Execute()
        {
            _time += _timeService.TownDeltaTime;

            var citizens = _citizens.GetEntities(_citizensBuffer);

            for (var i = 0; i < citizens.Count; i++)
            {
                var citizen = citizens[i];
                var view = citizen.townCitizenView.Value;
                var animation = GetAnimation(citizen);
                var frames = animation.GetFrames(citizen.townCitizenLook.Value);

                view.SetPosition(citizen.townCitizenPosition.Value);

                if (frames.Length == 0)
                    continue;

                var phase = citizen.creationIndex * PhaseStep % 1f;
                var index = (int)((_time * animation.Fps) + (phase * frames.Length));

                view.SetFrame(frames[index % frames.Length], citizen.isTownCitizenFacingLeft);
            }
        }

        private TownCitizenAnimation GetAnimation(TownEntity citizen) => citizen.townCitizenState.Value switch
        {
            TownCitizenState.Walk => citizen.hasTownCitizenRepairSpot ? _config.WalkToRepair : _config.Walk,
            TownCitizenState.Repair => _config.Repair,
            _ => _config.Idle
        };
    }
}
