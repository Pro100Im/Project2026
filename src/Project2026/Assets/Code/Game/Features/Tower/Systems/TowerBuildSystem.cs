using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerBuildSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _places;
        private readonly IGroup<GameEntity> _options;

        private readonly List<GameEntity> _buffer = new(16);
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public TowerBuildSystem()
        {
            var game = Contexts.sharedInstance.game;

            _places = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Player,
                    GameMatcher.TowerPlace,
                    GameMatcher.TowerBuildRequest));
            _options = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TowerOption,
                    GameMatcher.TowerKind,
                    GameMatcher.TowerOptionConfig,
                    GameMatcher.TowerOptionAvailable));
        }

        public void Execute()
        {
            var places = _places.GetEntities(_buffer);

            if (places.Count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);

            for (var i = 0; i < places.Count; i++)
            {
                var place = places[i];
                var kind = place.towerBuildRequest.Value;

                place.RemoveTowerBuildRequest();

                // A locked tower has no available option: the request is dropped.
                for (var j = 0; j < options.Count; j++)
                {
                    if (options[j].towerKind.Value != kind)
                        continue;

                    var properties = options[j].towerOptionConfig.Value.Properties;

                    for (var k = 0; k < properties.Length; k++)
                        properties[k].Apply(place);

                    break;
                }
            }
        }
    }
}
