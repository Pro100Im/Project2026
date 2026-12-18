using Code.Game.Common.Entity;
using Code.Game.Features.Exchequer;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Tells the open tower menu which choices are locked and which the player can't afford.
    public class TowerMenuRenderSystem : IExecuteSystem
    {
        private readonly GameContext _game;
        private readonly IGroup<MetaEntity> _towerMenus;
        private readonly IGroup<MetaEntity> _exchequer;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public TowerMenuRenderSystem()
        {
            _game = Contexts.sharedInstance.game;
            _towerMenus = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.TowerMenu);
            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerGoldCapacity));
            _options = _game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TowerOption,
                    GameMatcher.TowerKind));
        }

        public void Execute()
        {
            var menuEntity = _towerMenus.GetSingleEntity();

            if (menuEntity == null)
                return;

            var view = menuEntity.towerMenu.Value;
            var exchequer = _exchequer.GetSingleEntity();

            if (menuEntity.isTowerOpenBuildMenu)
            {
                var options = _options.GetEntities(_optionsBuffer);

                for (var i = 0; i < options.Count; i++)
                {
                    var option = options[i];
                    var price = option.hasTowerBuildPrice ? option.towerBuildPrice.Value : 0;

                    view.SetBuildOption(option.towerKind.Value, option.isTowerOptionAvailable, exchequer.CanAffordGold(price));
                }
            }

            if (menuEntity.isTowerOpenUpgradeMenu && menuEntity.hasTargetId)
            {
                var tower = GetGameEntityById.Get(menuEntity.targetId.Value);

                if (tower == null)
                    return;

                view.SetUpgradeState(
                    _game.isTowerUpgradeUnlocked,
                    exchequer.CanAffordGold(TowerUpgradeSystem.GetPrice(tower, 0)),
                    exchequer.CanAffordGold(TowerUpgradeSystem.GetPrice(tower, 1)));
            }
        }
    }
}
