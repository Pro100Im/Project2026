using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    public class TowerMenuSystem : ReactiveSystem<InputEntity>
    {
        private readonly IGroup<MetaEntity> _towerMenu;

        public TowerMenuSystem() : base(Contexts.sharedInstance.input)
        {
            _towerMenu = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.TowerMenu);
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(InputMatcher.EntityInteractIntent.Added());

        protected override bool Filter(InputEntity entity) => entity.isEntityInteractIntent;

        protected override void Execute(List<InputEntity> entities)
        {
            var menuEntity = _towerMenu.GetSingleEntity();

            if (menuEntity == null)
                return;

            for (var i = 0; i < entities.Count; i++)
            {
                var entity = entities[i];

                if (entity.hasTargetId)
                {
                    var targetEntity = GetGameEntityById.Get(entity.targetId.Value);

                    if (targetEntity.isTowerPlace)
                    {
                        if (menuEntity.isTowerOpenUpgradeMenu)
                        {
                            menuEntity.isTowerOpenUpgradeMenu = false;
                            menuEntity.towerMenu.Value.CloseTowerUpgrades();
                        }

                        if (menuEntity.isTowerOpenBuildMenu && menuEntity.targetId.Value == targetEntity.id.Value)
                        {
                            menuEntity.isTowerOpenBuildMenu = false;
                            menuEntity.towerMenu.Value.CloseTowerBuilds();
                        }
                        else
                        {
                            menuEntity.ReplaceTargetId(targetEntity.id.Value);
                            menuEntity.isTowerOpenBuildMenu = true;
                            menuEntity.towerMenu.Value.OpenTowerBuildMenu(entity.screenPointerInput.Value, targetEntity);
                        }
                    }
                    else if (targetEntity.isTower)
                    {
                        if (menuEntity.isTowerOpenBuildMenu)
                        {
                            menuEntity.isTowerOpenBuildMenu = false;
                            menuEntity.towerMenu.Value.CloseTowerBuilds();
                        }

                        if (menuEntity.isTowerOpenUpgradeMenu && menuEntity.targetId.Value == targetEntity.id.Value)
                        {
                            menuEntity.isTowerOpenUpgradeMenu = false;
                            menuEntity.towerMenu.Value.CloseTowerUpgrades();
                        }
                        // A max-level tower keeps TowerUpgrade with an empty array.
                        else if (targetEntity.hasTowerUpgrade && targetEntity.towerUpgrade.Value.Length > 0)
                        {
                            menuEntity.ReplaceTargetId(targetEntity.id.Value);
                            menuEntity.isTowerOpenUpgradeMenu = true;
                            menuEntity.towerMenu.Value.OpenTowerUpgradeMenu(entity.screenPointerInput.Value, targetEntity);
                        }
                        else if (menuEntity.isTowerOpenUpgradeMenu)
                        {
                            menuEntity.towerMenu.Value.CloseTowerUpgrades();
                            menuEntity.isTowerOpenUpgradeMenu = false;
                        }
                    }
                }
                else
                {
                    if (menuEntity.isTowerOpenBuildMenu)
                    {
                        menuEntity.towerMenu.Value.CloseTowerBuilds();
                        menuEntity.isTowerOpenBuildMenu = false;
                    }

                    if (menuEntity.isTowerOpenUpgradeMenu)
                    {
                        menuEntity.towerMenu.Value.CloseTowerUpgrades();
                        menuEntity.isTowerOpenUpgradeMenu = false;
                    }
                }
            }
        }
    }
}
