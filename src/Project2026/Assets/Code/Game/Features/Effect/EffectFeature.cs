using Code.Game.Features.Effect.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Effect
{
    public class EffectFeature : Feature
    {
        public EffectFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<ApplyChillEffectSystem>());
            // Before the new burns: the end of an old one takes the mark off the unit.
            Add(systemFactory.Create<CombustionEffectEndSystem>());
            Add(systemFactory.Create<ApplyCombustionEffectSystem>());
            Add(systemFactory.Create<ApplyFreezeEffectSystem>());
            Add(systemFactory.Create<ApplyBlindEffectSystem>());
            Add(systemFactory.Create<ShockEffectEndSystem>());
            Add(systemFactory.Create<ApplyShockEffectSystem>());
            Add(systemFactory.Create<MicroStunEffectEndSystem>());
            Add(systemFactory.Create<ApplyMicroStunEffectSystem>());
            Add(systemFactory.Create<PolymorphEffectEndSystem>());
            Add(systemFactory.Create<ApplyPolymorphEffectSystem>());
            Add(systemFactory.Create<EffectCheckRequestCleanupSystem>());

            Add(systemFactory.Create<ChillEffectEndSystem>());
            Add(systemFactory.Create<DurationViewSystem>());
            Add(systemFactory.Create<FreezeEffectEndSystem>());
            Add(systemFactory.Create<BlindEffectEndSystem>());
        }
    }
}
