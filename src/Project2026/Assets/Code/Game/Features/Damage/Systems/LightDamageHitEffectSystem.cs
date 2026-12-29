using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Damage.Systems
{
    public class LightDamageHitEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;

        private readonly List<GameEntity> _damagesBuffer = new(86);

        public LightDamageHitEffectSystem()
        {
            _damages = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetPoint,
                    GameMatcher.DamageEffectRequest));
        }

        public void Execute()
        {
            var damages = _damages.GetEntities(_damagesBuffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var damage = damages[i];
                var attacker = GetGameEntityById.Get(damage.ownerId.Value);

                // The owner (e.g. a sold tower) may be gone while its projectile was in flight.
                if (attacker == null)
                    continue;

                if (!attacker.hasLightDamageHitEffect)
                    continue;

                var hitEffect = CreateGameEntity.Empty();
                hitEffect.AddSpawnPosition(damage.targetPoint.Value);

                if (damage.hasAreaRadius)
                    hitEffect.AddAreaRadius(damage.areaRadius.Value);

                foreach (var property in attacker.lightDamageHitEffect.Value.Properties)
                    property.Apply(hitEffect);
            }
        }
    }
}
