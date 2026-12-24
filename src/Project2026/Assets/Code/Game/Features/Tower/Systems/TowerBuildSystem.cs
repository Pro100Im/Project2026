using Code.Game.Features.Audio;
using Code.Game.Features.Exchequer;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerBuildSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _places;
        private readonly IGroup<GameEntity> _options;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<GameEntity> _buffer = new(16);
        private readonly List<GameEntity> _optionsBuffer = new(8);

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
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerGoldCapacity));
        }

        public void Execute()
        {
            var places = _places.GetEntities(_buffer);

            if (places.Count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);
            var exchequer = _exchequer.GetSingleEntity();

            for (var i = 0; i < places.Count; i++)
            {
                var place = places[i];
                var kind = place.towerBuildRequest.Value;

                place.RemoveTowerBuildRequest();

                // A locked tower has no available option, an unaffordable one fails TrySpend: the request is dropped.
                for (var j = 0; j < options.Count; j++)
                {
                    var option = options[j];

                    if (option.towerKind.Value != kind)
                        continue;

                    var price = TowerPrice.Apply(option.hasTowerBuildPrice ? option.towerBuildPrice.Value : 0, TowerPrice.Discount(option));

                    if (!exchequer.TrySpendGold(price))
                        break;

                    var properties = option.towerOptionConfig.Value.Properties;

                    for (var k = 0; k < properties.Length; k++)
                        properties[k].Apply(place);

                    if (place.hasTowerKind)
                        place.ReplaceTowerKind(kind);
                    else
                        place.AddTowerKind(kind);

                    place.isTowerStatsPending = true;

                    AudioRequests.Play(SoundId.TowerBuild);

                    break;
                }
            }
        }
    }
}
