using Code.Game.Features.Audio;
using Code.Game.Features.Exchequer;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerUpgradeSystem : IExecuteSystem
    {
        private readonly GameContext _game;
        private readonly IGroup<GameEntity> _towers;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<GameEntity> _buffer = new(16);

        public TowerUpgradeSystem()
        {
            _game = Contexts.sharedInstance.game;
            _towers = _game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Player,
                    GameMatcher.Tower,
                    GameMatcher.TowerUpgradeRequest,
                    GameMatcher.TowerUpgrade));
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

            for (var i = 0; i < towers.Count; i++)
            {
                var tower = towers[i];
                var index = tower.towerUpgradeRequest.Value;

                tower.RemoveTowerUpgradeRequest();

                if (!_game.isTowerUpgradeUnlocked)
                    continue;

                var upgrades = tower.towerUpgrade.Value;

                if (index < 0 || index >= upgrades.Length)
                    continue;

                if (!exchequer.TrySpendGold(GetPrice(tower, index)))
                    continue;

                var upgrade = upgrades[index];

                for (var j = 0; j < upgrade.Properties.Length; j++)
                    upgrade.Properties[j].Apply(tower);

                AudioRequests.Play(SoundId.TowerUpgrade);
            }
        }

        public static int GetPrice(GameEntity tower, int index) =>
            tower.hasTowerUpgradePrice && index < tower.towerUpgradePrice.Value.Length
                ? tower.towerUpgradePrice.Value[index]
                : 0;
    }
}
