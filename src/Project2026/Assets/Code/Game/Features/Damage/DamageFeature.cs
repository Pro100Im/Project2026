using Code.Game.Features.Damage.Systems;
using Code.Game.Features.FloatingText.Systems;
using Code.Game.Features.PassiveBlock;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Damage
{
    public class DamageFeature : Feature
    {
        public DamageFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<PhysicalDamageCalculateSystem>());
            Add(systemFactory.Create<FrostDamageCalculateSystem>());
            Add(systemFactory.Create<FireDamageCalculateSystem>());
            Add(systemFactory.Create<LightningDamageCalculateSystem>());
            Add(systemFactory.Create<ChaosDamageCalculateSystem>());
            Add(systemFactory.Create<LightDamageCalculateSystem>());
            Add(systemFactory.Create<TowerDamageBonusSystem>());
            Add(systemFactory.Create<ShockDamageSystem>());

            Add(systemFactory.Create<PassiveBlockFeature>());
            Add(systemFactory.Create<CountsHitsDamageSystem>());

            Add(systemFactory.Create<PhysicalDamageHitEffectSystem>());
            Add(systemFactory.Create<FrostDamageHitEffectSystem>());
            Add(systemFactory.Create<FireDamageHitEffectSystem>());
            Add(systemFactory.Create<LightDamageHitEffectSystem>());

            Add(systemFactory.Create<CreateDamageFloatingTextSystem>());
            Add(systemFactory.Create<ApplyDamageSystem>());
        }
    }
}
