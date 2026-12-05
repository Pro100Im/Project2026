using Code.Game.Features.Research;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Which towers can be built and whether they can be upgraded: research and town buildings decide.
    public class ResolveTowerAvailabilitySystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly TowerRoster _roster;
        private readonly GameContext _game;
        private readonly IGroup<GameEntity> _nodes;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _nodesBuffer = new(8);
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public ResolveTowerAvailabilitySystem(IUserProgressService progress, TowerRoster roster)
        {
            _progress = progress;
            _roster = roster;
            _game = Contexts.sharedInstance.game;

            _nodes = _game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel,
                    GameMatcher.ResearchTowerUnlock));
            _options = _game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TowerOption,
                    GameMatcher.TowerKind));
        }

        public void Execute()
        {
            if (_roster == null)
                return;

            var nodes = _nodes.GetEntities(_nodesBuffer);
            var options = _options.GetEntities(_optionsBuffer);

            for (var i = 0; i < options.Count; i++)
            {
                var option = options[i];

                option.isTowerOptionAvailable = option.isTowerOptionDefault
                    || TowerUnlockQuery.IsReady(option.towerKind.Value, nodes, _progress);
            }

            _game.isTowerUpgradeUnlocked =
                _progress.TryGetBuildingLevel(_roster.UpgradeRequiredBuilding, out var level)
                && level >= _roster.UpgradeRequiredBuildingLevel;
        }
    }
}
