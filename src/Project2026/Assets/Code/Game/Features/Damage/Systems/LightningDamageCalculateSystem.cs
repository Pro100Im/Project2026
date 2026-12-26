using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Damage.Systems
{
    public class LightningDamageCalculateSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly List<GameEntity> _damagesBuffer = new(86);

        public LightningDamageCalculateSystem()
        {
            _damages = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TotalDamage,
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.DamageRequest));
        }

        public void Execute()
        {
            var damages = _damages.GetEntities(_damagesBuffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var damage = damages[i];
                var attacker = GetGameEntityById.Get(damage.ownerId.Value);

                if (attacker == null || !attacker.hasLightningDamage)
                    continue;

                damage.ReplaceTotalDamage(damage.totalDamage.Value + attacker.lightningDamage.Value);
            }
        }
    }
}
