using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.NightLight.Systems
{
    /// <summary>Ages the light flashes (hits) and puts out the ones that have faded.</summary>
    public class LightFlashSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _flashes;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public LightFlashSystem(ITimeService timeService)
        {
            _timeService = timeService;
            _flashes = Contexts.sharedInstance.game.GetGroup(GameMatcher.LightFlash);
        }

        public void Execute()
        {
            var flashes = _flashes.GetEntities(_buffer);
            var deltaTime = _timeService.GameDeltaTime;

            for (var i = 0; i < flashes.Count; i++)
            {
                var entity = flashes[i];
                var flash = entity.lightFlash;

                flash.Age += deltaTime;

                if (flash.Age < flash.Duration)
                    continue;

                entity.RemoveLightFlash();

                if (entity.hasLightSource)
                    entity.RemoveLightSource();
            }
        }
    }
}
