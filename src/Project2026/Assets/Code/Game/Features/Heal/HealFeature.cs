using Code.Game.Features.Heal.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Heal
{
    /// <summary>Heal casts. Target selection and positioning tick with the simulation in TargetFeature.</summary>
    public class HealFeature : Feature
    {
        public HealFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<HealStartSystem>());
            Add(systemFactory.Create<HealCastEndSystem>());
            // Before HealthFeature: the HP bar picks the new value up on the same frame.
            Add(systemFactory.Create<ApplyHealSystem>());
        }
    }
}
