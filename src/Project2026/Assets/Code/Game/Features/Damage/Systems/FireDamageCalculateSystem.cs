using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    public class FireDamageCalculateSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly List<GameEntity> _damagesBuffer = new(86);

        public FireDamageCalculateSystem()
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

                // The attacker or the target may be gone while the projectile was in flight.
                if (attacker == null || !attacker.hasFireDamage)
                    continue;

                var target = GetGameEntityById.Get(damage.targetId.Value);

                if (target == null)
                    continue;
                var fireDamage = attacker.fireDamage.Value;

                if (attacker.hasFireDamageBonus)
                    fireDamage += attacker.fireDamageBonus.Value;

                var resistance = target.hasFireResistance ? target.fireResistance.Value : 0;

                if (target.hasResistanceBonus)
                    resistance += target.resistanceBonus.Value;

                // Before the scale: a burn set off by a spell meets the resistance on every tick, as it does when it burns.
                var scale = damage.hasDamageScale ? damage.damageScale.Value : 1f;
                var dealt = Mathf.RoundToInt(Mathf.Max(0, fireDamage - resistance) * scale);
                damage.ReplaceTotalDamage(damage.totalDamage.Value + dealt);
            }
        }
    }
}
