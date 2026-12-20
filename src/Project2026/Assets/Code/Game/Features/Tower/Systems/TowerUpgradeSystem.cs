using Code.Game.Features.Audio;
using Code.Game.Features.Exchequer;
using Code.Game.Features.Research;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerUpgradeSystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly IGroup<GameEntity> _towers;
        private readonly IGroup<GameEntity> _nodes;
        private readonly IGroup<GameEntity> _options;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<GameEntity> _buffer = new(16);
        private readonly List<GameEntity> _nodesBuffer = new(8);
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public TowerUpgradeSystem(IUserProgressService progress)
        {
            _progress = progress;

            var game = Contexts.sharedInstance.game;
            _towers = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Player,
                    GameMatcher.Tower,
                    GameMatcher.TowerUpgradeRequest,
                    GameMatcher.TowerUpgrade));
            _nodes = UnlockNodes(game);
            _options = TowerPrice.Options(game);
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerGoldCapacity));
        }

        public void Execute()
        {
            var towers = _towers.GetEntities(_buffer);

            if (towers.Count == 0)
                return;

            var exchequer = _exchequer.GetSingleEntity();
            var nodes = _nodes.GetEntities(_nodesBuffer);
            var options = _options.GetEntities(_optionsBuffer);

            for (var i = 0; i < towers.Count; i++)
            {
                var tower = towers[i];
                var index = tower.towerUpgradeRequest.Value;

                tower.RemoveTowerUpgradeRequest();

                var upgrades = tower.towerUpgrade.Value;

                if (index < 0 || index >= upgrades.Length)
                    continue;

                var upgrade = upgrades[index];

                if (!TowerUpgradeUnlockQuery.IsUnlocked(upgrade, nodes, _progress))
                    continue;

                var discount = TowerPrice.Discount(TowerPrice.FindOption(tower, options));

                if (!exchequer.TrySpendGold(GetPrice(tower, index, discount)))
                    continue;

                for (var j = 0; j < upgrade.Properties.Length; j++)
                    upgrade.Properties[j].Apply(tower);

                tower.isTowerStatsPending = true;

                AudioRequests.Play(SoundId.TowerUpgrade);
            }
        }

        public static IGroup<GameEntity> UnlockNodes(GameContext game) =>
            game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel,
                    GameMatcher.ResearchTowerUpgradeUnlock));

        public static int GetPrice(GameEntity tower, int index, float discount) =>
            tower.hasTowerUpgradePrice && index < tower.towerUpgradePrice.Value.Length
                ? TowerPrice.Apply(tower.towerUpgradePrice.Value[index], discount)
                : 0;
    }
}
