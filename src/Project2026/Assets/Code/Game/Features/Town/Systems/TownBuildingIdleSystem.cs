using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    /// <summary>
    /// Gives a building the idle loop of its current level; a level without idle frames stays static.
    /// </summary>
    public class TownBuildingIdleSystem : ReactiveSystem<TownEntity>
    {
        public TownBuildingIdleSystem() : base(Contexts.sharedInstance.town) { }

        protected override ICollector<TownEntity> GetTrigger(IContext<TownEntity> context) =>
            context.CreateCollector(TownMatcher.TownBuildingLevel.Added());

        protected override bool Filter(TownEntity entity) =>
            entity.hasTownBuildingLevel && entity.hasTownBuildingConfig;

        protected override void Execute(List<TownEntity> entities)
        {
            for (var i = 0; i < entities.Count; i++)
            {
                var building = entities[i];
                var levels = building.townBuildingConfig.Value.Levels;
                var index = building.townBuildingLevel.Value - 1;
                var data = index >= 0 && index < levels.Length ? levels[index] : null;

                if (data?.IdleFrames is { Length: > 0 })
                    building.ReplaceSpriteLoop(data.IdleFrames, data.IdleFps);
                else if (building.hasSpriteLoop)
                    building.RemoveSpriteLoop();
            }
        }
    }
}
