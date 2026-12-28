using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    // Resistance is taken off the base damage, before the beam build-up. A beam deals many small hits,
    // so even 1 point of chaos resistance is a large share of a tick.
    public class ChaosDamageCalculateSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly List<GameEntity> _damagesBuffer = new(86);

        public ChaosDamageCalculateSystem()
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

                if (attacker == null || !attacker.hasChaosDamage)
                    continue;

                var target = GetGameEntityById.Get(damage.targetId.Value);

                if (target == null)
                    continue;

                var resistance = target.hasChaosResistance ? target.chaosResistance.Value : 0;

                if (target.hasResistanceBonus)
                    resistance += target.resistanceBonus.Value;

                var damageLeft = attacker.chaosDamage.Value - resistance;

                if (damageLeft <= 0)
                    continue;

                var scale = damage.hasDamageScale ? damage.damageScale.Value : 1f;
                var dealt = Mathf.Max(1, Mathf.RoundToInt(damageLeft * scale));

                damage.ReplaceTotalDamage(damage.totalDamage.Value + dealt);
            }
        }
    }
}
