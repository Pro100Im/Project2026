using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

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

                var target = GetGameEntityById.Get(damage.targetId.Value);

                if (target == null)
                    continue;

                var resistance = target.hasLightningResistance ? target.lightningResistance.Value : 0;

                if (target.hasResistanceBonus)
                    resistance += target.resistanceBonus.Value;

                // Before the scale: the far links of a chain lose the same share as the first one.
                var scale = damage.hasDamageScale ? damage.damageScale.Value : 1f;
                var dealt = Mathf.RoundToInt(Mathf.Max(0, attacker.lightningDamage.Value - resistance) * scale);

                damage.ReplaceTotalDamage(damage.totalDamage.Value + dealt);
            }
        }
    }
}
