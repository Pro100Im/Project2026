using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Which towers can be built: a default one always, the rest once their town building stands.
    public class ResolveTowerAvailabilitySystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public ResolveTowerAvailabilitySystem(IUserProgressService progress)
        {
            _progress = progress;
            _options = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TowerOption,
                    GameMatcher.TowerKind));
        }

        public void Execute()
        {
            var options = _options.GetEntities(_optionsBuffer);

            for (var i = 0; i < options.Count; i++)
            {
                var option = options[i];
                var available = option.isTowerOptionDefault || BuildingReady(option);

                if (option.isTowerOptionAvailable != available)
                    option.isTowerOptionAvailable = available;
            }
        }

        private bool BuildingReady(GameEntity option) =>
            option.hasTowerRequiredBuilding
            && _progress.TryGetBuildingLevel(option.towerRequiredBuilding.Value, out var level)
            && level >= 1;
    }
}
