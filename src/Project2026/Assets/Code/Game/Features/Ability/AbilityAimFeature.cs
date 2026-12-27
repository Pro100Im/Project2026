using Code.Game.Features.Ability.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Ability
{
    public class AbilityAimFeature : Feature
    {
        public AbilityAimFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<AbilityGameEndCancelSystem>());
            Add(systemFactory.Create<AbilityTargetingPreviewSystem>());
        }
    }
}
