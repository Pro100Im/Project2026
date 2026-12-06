using Code.Game.Features.Heal.Systems;
using Code.Game.Features.Target.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Target
{
    public class TargetFeature : Feature
    {
        public TargetFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<ReleaseSurroundSlotSystem>());

            // Heal target first: a healer with someone to heal gives up its combat target.
            Add(systemFactory.Create<SelectHealTargetSystem>());
            Add(systemFactory.Create<SelectCombatTargetSystem>());
            Add(systemFactory.Create<HealerPositionSystem>());
            Add(systemFactory.Create<AssignSurroundSlotSystem>());
            Add(systemFactory.Create<RepositionRangedSurroundSlotSystem>());

            Add(systemFactory.Create<UpdateCastleThreatSystem>());
            Add(systemFactory.Create<AssignRallyToCastleSystem>());
            Add(systemFactory.Create<AssignRallySurroundSlotSystem>());
            Add(systemFactory.Create<DefensePatrolSystem>());
        }
    }
}
