using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using UnityEngine;

namespace Code.Game.Features.Ability
{
    /// <summary>What a spell does to a unit it hits; shared by the cast and the jumps of a chain.</summary>
    public static class AbilityHitHelper
    {
        /// <param name="cast">A spell deals its own damage, the chain of a tower (it has an OwnerId) that of the tower.</param>
        /// <param name="damageScale">Multiplies the damage of the spell.</param>
        public static void Hit(GameEntity cast, GameEntity target, float damageScale = 1f)
        {
            if (cast.hasLightningDamage || cast.hasFireDamage || cast.hasOwnerId)
                RequestDamage(cast, target, damageScale);

            RequestEffectCheck(cast, target);
        }

        public static void SpawnEffect(EntityConfig config, Vector2 point, float worldRadius)
        {
            if (config == null)
                return;

            var effect = CreateGameEntity.Empty();

            effect.AddSpawnPosition(point);
            effect.AddAreaRadius(worldRadius);

            foreach (var property in config.Properties)
                property.Apply(effect);
        }

        private static void RequestDamage(GameEntity cast, GameEntity target, float damageScale)
        {
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(cast.hasOwnerId ? cast.ownerId.Value : cast.id.Value);
            damage.AddTargetId(target.id.Value);
            damage.AddTargetPoint(target.woldPos.Value);
            damage.AddTotalDamage(0);
            damage.AddDamageScale(damageScale);
            damage.isDamageRequest = true;
        }

        private static void RequestEffectCheck(GameEntity cast, GameEntity target)
        {
            var request = CreateGameEntity.Empty();

            request.AddOwnerId(cast.id.Value);
            request.AddTargetId(target.id.Value);
            request.AddTargetPoint(target.woldPos.Value);
            request.isEffectCheckRequest = true;
        }
    }
}
