using Code.Game.Features.Research.Systems;
using Code.Game.Features.Town.Citizens.Systems;
using Code.Game.Features.Town.Systems;
using Code.Game.Features.Town.Workers.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Town
{
    public class TownFeature : Feature
    {
        public TownFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<TownProgressLoadSystem>());
            Add(systemFactory.Create<TownResearchSpawnSystem>());
            Add(systemFactory.Create<TownResearchLayoutSystem>());
            Add(systemFactory.Create<TownResearchMenuToggleSystem>());
            Add(systemFactory.Create<TownBuildMenuToggleSystem>());
            Add(systemFactory.Create<TownEquipmentMenuToggleSystem>());
            Add(systemFactory.Create<TownBestiaryMenuToggleSystem>());
            Add(systemFactory.Create<TownBestiaryPageSystem>());
            Add(systemFactory.Create<TownBestiaryDetailsSystem>());
            Add(systemFactory.Create<TownEquipmentSlotSelectSystem>());
            Add(systemFactory.Create<TownEquipmentAssignSystem>());
            Add(systemFactory.Create<TownEquipmentAbilityAssignSystem>());
            Add(systemFactory.Create<TownBuildSystem>());
            Add(systemFactory.Create<TownBuildMenuOpenSystem>());
            Add(systemFactory.Create<TownEquipmentMenuOpenSystem>());
            Add(systemFactory.Create<TownBestiaryMenuOpenSystem>());
            Add(systemFactory.Create<TownBuildingViewSystem>());
            Add(systemFactory.Create<TownWalkMapBuildSystem>());
            Add(systemFactory.Create<TownCitizenSpawnSystem>());
            Add(systemFactory.Create<TownCitizenDecisionSystem>());
            Add(systemFactory.Create<TownCitizenMoveSystem>());
            Add(systemFactory.Create<TownCitizenAnimationSystem>());
            Add(systemFactory.Create<TownWorkerSpawnSystem>());
            Add(systemFactory.Create<TownWorkerMoveSystem>());
            Add(systemFactory.Create<TownWorkerAnimationSystem>());
            Add(systemFactory.Create<TownBuildingShakeSystem>());
            Add(systemFactory.Create<TownBuildingIdleSystem>());
            Add(systemFactory.Create<TownSpriteLoopSystem>());
            Add(systemFactory.Create<TownRestIdleAssignSystem>());
            Add(systemFactory.Create<TownRestIdleSystem>());
            Add(systemFactory.Create<TownBuildEffectSystem>());
            Add(systemFactory.Create<TownBuildMenuRenderSystem>());
            Add(systemFactory.Create<TownProductionLevelSystem>());
            Add(systemFactory.Create<TownProductionTickSystem>());
            Add(systemFactory.Create<TownResearchPurchaseSystem>());
            Add(systemFactory.Create<TownResearchStateSystem>());
            Add(systemFactory.Create<TownResearchAggregateSystem>());
            Add(systemFactory.Create<TownGoldBonusSystem>());
            Add(systemFactory.Create<TownResearchMenuOpenSystem>());
            Add(systemFactory.Create<TownResearchMenuRenderSystem>());
            Add(systemFactory.Create<TownEquipmentMenuRenderSystem>());
            Add(systemFactory.Create<TownBestiaryMenuRenderSystem>());
            Add(systemFactory.Create<TownBestiaryDetailsRenderSystem>());
            Add(systemFactory.Create<TownResourceStockSystem>());
            Add(systemFactory.Create<TownResourceGainViewSystem>());
        }
    }
}
