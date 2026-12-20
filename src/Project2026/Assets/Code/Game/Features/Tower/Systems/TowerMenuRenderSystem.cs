using Code.Game.Common.Entity;
using Code.Game.Features.Exchequer;
using Code.Game.Features.Research;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Tells the open tower menu which choices are locked, what they cost and which the player can't afford.
    public class TowerMenuRenderSystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly IGroup<MetaEntity> _towerMenus;
        private readonly IGroup<MetaEntity> _exchequer;
        private readonly IGroup<GameEntity> _options;
        private readonly IGroup<GameEntity> _nodes;
        private readonly List<GameEntity> _optionsBuffer = new(4);
        private readonly List<GameEntity> _nodesBuffer = new(8);

        public TowerMenuRenderSystem(IUserProgressService progress)
        {
            _progress = progress;

            var game = Contexts.sharedInstance.game;
            _towerMenus = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.TowerMenu);
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerGoldCapacity));
            _options = TowerPrice.Options(game);
            _nodes = TowerUpgradeSystem.UnlockNodes(game);
        }

        public void Execute()
        {
            var menuEntity = _towerMenus.GetSingleEntity();

            if (menuEntity == null)
                return;

            var view = menuEntity.towerMenu.Value;
            var exchequer = _exchequer.GetSingleEntity();
            var options = _options.GetEntities(_optionsBuffer);

            if (menuEntity.isTowerOpenBuildMenu)
            {
                for (var i = 0; i < options.Count; i++)
                {
                    var option = options[i];
                    var price = TowerPrice.Apply(option.hasTowerBuildPrice ? option.towerBuildPrice.Value : 0, TowerPrice.Discount(option));

                    view.SetBuildOption(option.towerKind.Value, option.isTowerOptionAvailable, exchequer.CanAffordGold(price), price);
                }
            }

            if (menuEntity.isTowerOpenUpgradeMenu && menuEntity.hasTargetId)
            {
                var tower = GetGameEntityById.Get(menuEntity.targetId.Value);

                if (tower == null || !tower.hasTowerUpgrade)
                    return;

                var nodes = _nodes.GetEntities(_nodesBuffer);
                var discount = TowerPrice.Discount(TowerPrice.FindOption(tower, options));
                var upgrades = tower.towerUpgrade.Value;
                var price1 = TowerUpgradeSystem.GetPrice(tower, 0, discount);
                var price2 = TowerUpgradeSystem.GetPrice(tower, 1, discount);

                view.SetUpgradeState(
                    upgrades.Length > 0 && TowerUpgradeUnlockQuery.IsUnlocked(upgrades[0], nodes, _progress),
                    upgrades.Length > 1 && TowerUpgradeUnlockQuery.IsUnlocked(upgrades[1], nodes, _progress),
                    price1,
                    price2,
                    exchequer.CanAffordGold(price1),
                    exchequer.CanAffordGold(price2));
            }
        }
    }
}
