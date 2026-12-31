using Code.Game.Features.Ability.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Ability
{
    public class AbilityFeature : Feature
    {
        public AbilityFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<AbilityCancelSystem>());
            Add(systemFactory.Create<ResolveAbilitySlotLoadoutSystem>());
            Add(systemFactory.Create<HydrateAbilitySelectRequestSystem>());
            Add(systemFactory.Create<AbilitySelectSystem>());
            Add(systemFactory.Create<AbilityCastRequestSystem>());
            Add(systemFactory.Create<AbilityDelaySystem>());
            Add(systemFactory.Create<AbilityBarrierCastSystem>());
            Add(systemFactory.Create<AbilityIgniteSystem>());
            Add(systemFactory.Create<AbilityCastSystem>());
            Add(systemFactory.Create<AbilityChainSystem>());
            Add(systemFactory.Create<ChainArcRenderSystem>());
        }
    }
}
