using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerOptionSpawnSystem : IInitializeSystem
    {
        private readonly TowerRoster _roster;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _buffer = new(4);

        public TowerOptionSpawnSystem(TowerRoster roster)
        {
            _roster = roster;
            _options = Contexts.sharedInstance.game.GetGroup(GameMatcher.TowerOption);
        }

        public void Initialize()
        {
            if (_roster == null || _options.GetEntities(_buffer).Count > 0)
                return;

            for (var i = 0; i < _roster.Count; i++)
            {
                var entry = _roster.Get(i);

                if (entry == null || entry.Kind == TowerKind.None || entry.Config == null)
                    continue;

                var option = CreateGameEntity.Empty();
                option.isTowerOption = true;
                option.AddTowerKind(entry.Kind);
                option.AddTowerOptionConfig(entry.Config);
                option.AddTowerBuildPrice(entry.BuildPrice);
                option.AddTowerRequiredBuilding(entry.RequiredBuilding);
                option.isTowerOptionDefault = entry.UnlockedByDefault;
            }
        }
    }
}
