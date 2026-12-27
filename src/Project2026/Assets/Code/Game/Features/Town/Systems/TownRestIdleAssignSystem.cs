using Code.Game.Common.Random;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Systems
{
    /// <summary>
    /// Gives every sprite of a building its rare idle animation when the building changes its level.
    /// Goes after TownBuildingViewSystem, which sets the static sprites of the level.
    /// </summary>
    public class TownRestIdleAssignSystem : ReactiveSystem<TownEntity>
    {
        private readonly IRandomService _random;

        public TownRestIdleAssignSystem(IRandomService random) : base(Contexts.sharedInstance.town)
        {
            _random = random;
        }

        protected override ICollector<TownEntity> GetTrigger(IContext<TownEntity> context) =>
            context.CreateCollector(TownMatcher.TownBuildingLevel.Added());

        protected override bool Filter(TownEntity entity) =>
            entity.hasTownRestIdleViews && entity.hasTownView && entity.hasTownBuildingConfig;

        protected override void Execute(List<TownEntity> entities)
        {
            for (var i = 0; i < entities.Count; i++)
            {
                var building = entities[i];
                var idles = building.townBuildingConfig.Value.RestIdles;
                var view = building.townView.Value;
                var states = building.townRestIdleViews.Value;

                for (var v = 0; v < states.Length; v++)
                {
                    var idle = Find(idles, view.GetRest(v));

                    // The first pause starts from zero, so the town is not still for long after it opens.
                    states[v] = new TownRestIdleView
                    {
                        Idle = idle,
                        Frame = -1,
                        Time = idle >= 0 ? -_random.GetGlobalRandom(0f, idles[idle].PauseMax) : 0f
                    };
                }
            }
        }

        private static int Find(TownRestIdle[] idles, Sprite rest)
        {
            for (var i = 0; i < idles.Length; i++)
            {
                if (idles[i].Rest == rest && idles[i].Frames.Length > 0)
                    return i;
            }

            return -1;
        }
    }
}
