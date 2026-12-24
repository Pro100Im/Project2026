using Code.Game.Features.Attack.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Attack
{
    public class AttackFeature : Feature
    {
        public AttackFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<UpdateCombatAimSystem>());
            Add(systemFactory.Create<AttackStartSystem>());
            Add(systemFactory.Create<MeleeAttackEndSystem>());
            Add(systemFactory.Create<RangeAttackEndSystem>());
            Add(systemFactory.Create<BeamSystem>());
            Add(systemFactory.Create<BeamRenderSystem>());
            Add(systemFactory.Create<AttackActionCompleteSystem>());
            Add(systemFactory.Create<RangeAttackHitSystem>());
            Add(systemFactory.Create<RangeAreaAttackHitSystem>());
        }
    }
}
